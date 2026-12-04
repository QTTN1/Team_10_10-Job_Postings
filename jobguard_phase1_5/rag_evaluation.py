"""Small reproducible held-out RAG review; no training and no database writes."""
import argparse
import csv
import json
import random
from pathlib import Path

from .rag import (DEFAULT_OUT, joined_rows, load_index, retrieve, explain_results,
                  predict_extended, extended_artifact, sha)


def evaluate(out, split='validation', per_class=10, generate_count=0, k=5):
    from .predict import predict_nlp
    rows = joined_rows(out)
    vectors, passages, manifest = load_index(out)
    train_ids = {r['posting_id'] for r in rows if r['split'] == 'train'}
    if {r['posting_id'] for r in passages} != train_ids:
        raise ValueError('Index does not cover exactly the training posting IDs')
    # Fixed seed; sample each class separately to make minority-class inspection possible.
    rng = random.Random(42)
    sample = []
    for label in (0, 1):
        candidates = [r for r in rows if r['split'] == split and r['label'] == label]
        if not candidates:
            raise ValueError(f'No {split} records for class {label}')
        sample.extend(rng.sample(candidates, min(per_class, len(candidates))))
    rng.shuffle(sample)
    results = []
    for i, row in enumerate(sample):
        evidence = retrieve(row['text'], vectors, passages, k=k, exclude_id=row['posting_id'])
        if not evidence or any(r['posting_id'] not in train_ids for r in evidence):
            raise ValueError('Retrieval failed training-only evidence check')
        result = {'posting_id': row['posting_id'], 'historical_label': row['label'],
                  'description_clean': row['text'], 'evidence': evidence,
                  'same_label_fraction': sum(r['historical_label'] == row['label'] for r in evidence) / len(evidence)}
        if i < generate_count:
            prediction = predict_nlp(row['text'], out)
            result['prediction'] = prediction
            result['explanation'] = explain_results(row['text'], {}, {'nlp': prediction, 'structured': None}, evidence)
        results.append(result)
    generated = [r for r in results if 'explanation' in r]
    summary = {'split': split, 'seed': 42, 'sample_size': len(results), 'k': k,
               'class_counts': {str(c): sum(r['historical_label'] == c for r in results) for c in (0, 1)},
               'training_only_evidence': True, 'index_manifest': manifest,
               'mean_top1_similarity': sum(r['evidence'][0]['similarity'] for r in results) / len(results),
               'mean_same_label_fraction': sum(r['same_label_fraction'] for r in results) / len(results),
               'llm_attempts': len(generated),
               'llm_quote_validated': sum(r['explanation']['mode'] == 'rag' for r in generated),
               'limitations': 'Class agreement is a diagnostic, not retrieval relevance or fraud accuracy. Quote checks do not prove explanation correctness. Manual review required.'}
    dest = Path(out) / 'rag'
    (dest / f'{split}_evaluation.json').write_text(json.dumps({'summary': summary, 'cases': results}, indent=2, ensure_ascii=False))
    with (dest / f'{split}_manual_review.csv').open('w', newline='', encoding='utf-8') as f:
        fields = ['posting_id', 'query_label', 'query', 'evidence_id', 'historical_id', 'historical_label', 'similarity', 'passage', 'relevant_0_or_1', 'interpretations', 'grounded_0_or_1', 'notes']
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in results:
            for e in r['evidence']:
                writer.writerow({'posting_id': r['posting_id'], 'query_label': r['historical_label'], 'query': r['description_clean'],
                                 'evidence_id': e['evidence_id'], 'historical_id': e['posting_id'], 'historical_label': e['historical_label'],
                                 'similarity': e['similarity'], 'passage': e['text'],
                                 'interpretations': json.dumps([x for x in r.get('explanation', {}).get('observations', []) if x['source'] == e['evidence_id']])})
    return summary


def structured_smoke(out):
    """Real artifact inference on one complete historical structured record, not an accuracy test."""
    import polars as pl
    _, _, fields, _ = extended_artifact(out)
    df = pl.scan_parquet(Path(out) / 'clean/internships_training.parquet').select(fields).drop_nulls().limit(50).collect()
    for row in df.to_dicts():
        result = predict_extended(row, out)
        if result['available']:
            explanation = explain_results('', row, {'nlp': None, 'structured': result}, [], generate=False)
            return {'prediction': result, 'structured_only_explanation': explanation,
                    'note': 'One existing complete historical row, no text join, not a performance estimate.'}
    raise ValueError('No complete valid structured smoke-test row found')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=DEFAULT_OUT)
    p.add_argument('--split', choices=['validation', 'test'], default='validation')
    p.add_argument('--per-class', type=int, default=10)
    p.add_argument('--generate', type=int, default=0)
    p.add_argument('--k', type=int, default=5)
    p.add_argument('--structured-smoke', action='store_true')
    a = p.parse_args()
    if not 1 <= a.per_class <= 100 or not 0 <= a.generate <= 2*a.per_class or not 1 <= a.k <= 10:
        p.error('Invalid sample size, generation count or k')
    result = structured_smoke(a.out) if a.structured_smoke else evaluate(a.out, a.split, a.per_class, a.generate, a.k)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
