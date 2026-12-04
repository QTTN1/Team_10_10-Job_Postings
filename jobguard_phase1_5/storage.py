



from pathlib import Path
from .common import write_json

def polars_analysis(out):
    import polars as pl
    out=Path(out); p=pl.scan_parquet(out/'clean'/'postings.parquet'); l=pl.scan_parquet(out/'clean'/'posting_labels.parquet'); n=pl.scan_parquet(out/'clean'/'nlp_training.parquet')
    report={'source_counts':p.group_by('source_id').agg(pl.len().alias('records'),pl.col('location').null_count().alias('missing_location')).collect().to_dicts(),'fraud_by_source':l.group_by('label_source').agg(pl.len().alias('labeled'),pl.col('fraud_label').mean().alias('fraud_rate')).collect().to_dicts(),'nlp_text_stats':n.group_by('fraudulent').agg(pl.len().alias('count'),pl.col('word_count').mean().alias('mean_words'),pl.col('word_count').median().alias('median_words')).collect().to_dicts()}
    write_json(out/'reports'/'polars_analysis.json',report); return report
