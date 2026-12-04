# Data engineering and database management

## Data and storage design

JobGuard integrates three historical datasets and two Greenhouse public job-board sources (Cloudflare and GitLab). Raw public responses are saved as timestamped JSON snapshots; Polars standardizes data into Parquet metadata, text, labels and structured feature tables. The completed preparation run contained 1,000,000 internship records, 2,000 small-job records, 17,879 NLP records and 50 public postings (1,019,929 total). Public fraud labels are unknown. Source-qualified IDs separate incompatible sources; positional historical IDs depend on input snapshot ordering. No verified crosswalk connects these IDs to legacy numeric IDs.

Existing Supabase PostgreSQL tables support relational SQL analytics. Structured and NLP training use local Parquet; selected model artifacts use Joblib. Public batch predictions use CSV. Local vector storage is planned for RAG, subject to course approval of the deviation from pgvector. Neither inference pipeline requires cloud writes. The latest prediction CSV is not a historical ledger; model-version/content alignment is not fully verified.

## Live verification — December 3, 2026

Python connected successfully using certificate-verified TLS to PostgreSQL 17.12. SQL database size was 519.59 MiB, above the 300 MiB upload guard. Earlier dashboard usage was reported as approximately 560 MB against a 500 MB allocation; SQL size is not billing usage. No new schema exists in Supabase. Keep uploads disabled.

All four public tables (postings, company_details, recruiters, fraud_signals) have nullable bigint posting_id columns. Catalog inspection returned no primary, foreign or unique constraints. Earlier user-reported null, duplicate and child-to-parent orphan checks were all zero; live Python reverse coverage checks returned zero missing children for each feature table. These support observed one-to-one relationships, not enforced constraints. Feature tables are posting-level, not independent company/recruiter entities.

### Live SQL analytics

| Employment type (normalized for reporting only) | Count |
|---|---:|
| Part-Time | 251191 |
| Internship | 250529 |
| Contract | 250169 |
| Full-Time | 250111 |
| Total | 1002000 |

Raw capitalization variants were retained in the database. Industry counts: AI 111803; EdTech 111417; Healthcare 111357; FinTech 111025; E-Commerce 111016; Marketing 111005; Gaming 110967; Cybersecurity 110878; Software 110532; unknown 2000. Payment required: no 900095, yes 99905, unknown 2000. Missing values are consistent with the smaller source's limited schema, not verified via a source crosswalk. Fraud signals are not ground-truth labels.

## Local verification and relational design

The existing proposed jobguard_phase15 schema was created successfully in isolated PostgreSQL 17 via Docker. Valid inserts succeeded; duplicate primary keys, orphan foreign keys, invalid binary labels and null primary keys were rejected. The transaction rolled back. The earlier database unit test run reported 12 passes; local storage validation was reported successful after adapting the score column to fraud_score. Full final regression testing remains pending. The combined live audit previously timed out; individual checks succeeded instead. The Airflow branch's proposed predictions table was not included in the local constraint test.

## Integration and limitations

Airflow should retain local daily outputs and keep cloud writes disabled. Public postings are scored with NLP; structured inference requires actual structured features. The manual training workflow should support both pipelines. The app should load selected artifacts and local retrieval index without requiring Supabase for inference. Airflow and application integration remain to be verified. No cloud writes, deletes, migrations or new indexes were performed. Future deployment requires capacity, team approval and migration testing. The hybrid design and local vector alternative should be confirmed against course requirements.
