import json
import numpy as np
import pytest

from jobguard_phase1_5 import rag


class FakeEncoder:
    """Deterministic test double; no real model weights or network."""
    def encode(self, texts, **kwargs):
        return np.asarray([[1, 0] if 'fee' in t else [0, 1] for t in texts], dtype=float)


def rows():
    return [dict(posting_id=f'nlp:{i}', description_clean=text, fraudulent=label, title='Test')
            for i, (text, label) in enumerate([('pay fee before starting', 1), ('software engineer', 0),
                                                ('request fee for application', 1), ('accounting role', 0)])]


def splits():
    return [dict(posting_id=f'nlp:{i}', split=s) for i, s in enumerate(['train', 'train', 'validation', 'test'])]


def test_training_only():
    r = rag.attach_splits(rows(), splits())
    assert {e['posting_id'] for e in rag.corpus(r)} == {'nlp:0', 'nlp:1'}


def test_split_mismatch():
    with pytest.raises(ValueError):
        rag.attach_splits(rows(), splits()[:-1])


def test_duplicate_leakage():
    r = rows()
    r[2]['description_clean'] = r[0]['description_clean']
    with pytest.raises(ValueError, match='crosses split'):
        rag.attach_splits(r, splits())


def test_retrieve_distinct_and_ranked():
    passages = rag.corpus(rag.attach_splits(rows(), splits()))
    passages.append({**passages[0], 'chunk': 1})
    v = rag.encode([p['text'] for p in passages], FakeEncoder())
    found = rag.retrieve('fee', v, passages, k=5, model=FakeEncoder())
    assert [p['posting_id'] for p in found] == ['nlp:0', 'nlp:1']
    assert found[0]['similarity'] == pytest.approx(1)
    assert len(rag.retrieve('fee', v, passages, model=FakeEncoder(), exclude_id='nlp:0')) == 1


def test_index_persistence_and_stale(tmp_path, monkeypatch):
    paths = rag.inputs(tmp_path)
    for p in paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('test')
    monkeypatch.setattr(rag, 'joined_rows', lambda out: rag.attach_splits(rows(), splits()))
    manifest = rag.build_index(tmp_path, FakeEncoder())
    vectors, passages, loaded = rag.load_index(tmp_path)
    assert manifest == loaded and vectors.shape == (2, 2) and len(passages) == 2
    paths[1].write_text('changed')
    with pytest.raises(ValueError, match='stale'):
        rag.load_index(tmp_path)


def test_quote_checks():
    src = {'E1': 'pay fee before starting'}
    raw = json.dumps({'observations': [{'source': 'E1', 'quote': 'pay fee before starting', 'interpretation': 'Historical example only.'}]})
    assert len(rag.validate_observations(raw, src)) == 1
    with pytest.raises(ValueError):
        rag.validate_observations(raw.replace('E1', 'E99'), src)
    with pytest.raises(ValueError):
        rag.validate_observations(raw.replace('pay fee', 'invented'), src)


def test_llm_fallback_and_success():
    p = {'nlp': {'score': .8, 'threshold': .6, 'flagged': True}, 'structured': None}
    e = [dict(evidence_id='E1', text='pay fee before starting', historical_label=1, similarity=.9)]
    raw = json.dumps({'observations': [{'source': 'E1', 'quote': 'pay fee before starting', 'interpretation': 'Historical example only.'}, {'source': 'INPUT', 'quote': 'application fee requested', 'interpretation': 'Check whether an upfront payment is requested.'}]})
    assert rag.explain_results('application fee requested', {}, p, e, generator=lambda _: raw)['mode'] == 'rag'
    assert rag.explain_results('fee', {}, p, e, generator=lambda _: 'bad')['mode'] == 'deterministic'
    assert rag.explain_results('fee', {}, p, e, generate=False)['mode'] == 'deterministic'


def test_extended_adapter(tmp_path):
    import joblib
    import pandas as pd
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from jobguard_phase1_5.modeling import NUM, CAT
    fields = NUM + CAT + rag.EXTRA
    nums = NUM + rag.EXTRA
    records = [{**{f: float(i % 2) for f in nums}, **{f: 'a' for f in CAT}} for i in range(8)]
    model = make_pipeline(ColumnTransformer([('num', 'passthrough', nums), ('cat', OneHotEncoder(handle_unknown='ignore'), CAT)]), LogisticRegression())
    model.fit(pd.DataFrame(records), [i % 2 for i in range(8)])
    d = tmp_path / 'experiments/extended/models/structured'
    d.mkdir(parents=True)
    (d / 'metrics.json').write_text('{"selected_model":"logistic"}')
    joblib.dump({'model': model, 'features': fields, 'threshold': .6}, d / 'logistic.joblib')
    result = rag.predict_extended(records[0], tmp_path)
    assert result['available'] and result['variant'] == 'extended'
    missing = dict(records[0]); missing.pop('payment_required')
    assert rag.predict_extended(missing, tmp_path)['missing_fields'] == ['payment_required']
    invalid = dict(records[0], stipend='NaN')
    assert rag.predict_extended(invalid, tmp_path)['invalid_fields'] == ['stipend']
    # Structured-only does not load an NLP index or call an NLP classifier.
    result = rag.assess_job(record=records[0], out=tmp_path, generate=False)
    assert result['predictions']['nlp'] is None and not result['evidence']


def test_both_pipeline_routes(monkeypatch):
    import jobguard_phase1_5.predict as predict
    nlp = {'branch': 'nlp', 'score': .7, 'threshold': .6, 'flagged': True}
    structured = {'branch': 'structured', 'available': False, 'missing_fields': ['payment_required']}
    monkeypatch.setattr(predict, 'predict_nlp', lambda text, out: nlp)
    monkeypatch.setattr(rag, 'predict_extended', lambda record, out: structured)
    monkeypatch.setattr(rag, 'load_index', lambda out: (None, None, None))
    monkeypatch.setattr(rag, 'retrieve', lambda *a, **k: [])
    result = rag.assess_job('job description', {}, generate=False)
    assert result['predictions'] == {'nlp': nlp, 'structured': structured}
    assert rag.assess_job('job description', generate=False)['predictions']['structured'] is None
    with pytest.raises(ValueError):
        rag.assess_job(' ')


def test_successful_combined_explanation():
    from jobguard_phase1_5.modeling import NUM, CAT
    record = {**{f: 1 for f in NUM + rag.EXTRA}, **{f: 'example' for f in CAT}}
    nlp = {'score': .8, 'threshold': .6, 'flagged': True}
    structured = {'available': True, 'score': .2, 'threshold': .59, 'flagged': False}
    evidence = [dict(evidence_id='E1', text='pay fee before starting', historical_label=1, similarity=.8)]
    obs = [dict(source='INPUT', quote='application fee requested', interpretation='Verify the request.'),
           dict(source='STRUCTURED', quote='payment_required: 1', interpretation='A payment field was supplied.'),
           dict(source='E1', quote='pay fee before starting', interpretation='Historical text only.')]
    result = rag.explain_results('application fee requested', record, {'nlp': nlp, 'structured': structured}, evidence,
                                 generator=lambda _: json.dumps({'observations': obs}))
    assert result['mode'] == 'rag' and '0.800' in result['summary'] and '0.200' in result['summary']
    missing = rag.explain_results('application fee requested', record, {'nlp': nlp, 'structured': structured}, evidence,
                                  generator=lambda _: json.dumps({'observations': obs[:2]}))
    assert missing['mode'] == 'deterministic'
