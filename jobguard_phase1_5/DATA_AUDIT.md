# Input metadata audit — uploaded Parquet files

The following metadata was read from the actual seven uploaded Parquet file footers; row-level values were not accessible in this runtime.

| File | Rows | Columns |
|---|---:|---:|
| company_details.parquet | 1,002,000 | 9 |
| recruiters.parquet | 1,002,000 | 7 |
| postings.parquet | 1,002,000 | 9 |
| fraud_signals.parquet | 1,002,000 | 16 |
| internships.parquet | 1,000,000 | 33 |
| jobs.parquet | 2,000 | 5 |
| nlp_job_postings.parquet | 17,878 | 21 |

All four legacy feature tables contain `posting_id`; actual uniqueness and relationship validity are not established by metadata alone. The uploaded `fraud_signals` lacks both `is_fake_posting` and `fraud_score` despite the README description. The internship source contains both, and the small jobs source contains `label`. The NLP source has `job_id`, `description`, `description_clean`, `description_length`, `word_count`, and `fraudulent`. The four legacy feature tables lack source provenance. The new implementation reconstructs a canonical posting table from source records and does not infer legacy ID-to-label mapping from row order across separate tables. The original four feature tables are audited, not overwritten.
