# JobGuard — Data Engineering and ML Pipeline (Phases 1–5)

JobGuard assesses job postings for potential fraud using structured machine learning and natural language processing. This package extends the existing team repository in `jobguard_phase1_5/`, preserving original datasets and teammate scripts. It supports public ingestion, Polars preparation, hybrid storage, SQL analytics, model training and local inference. Generated outputs are stored in `jobguard_phase1_5/output/` by default and excluded from Git.

## Verification status (December 3, 2026)

| Component | Status |
|---|---|
| Historical preparation | Completed: 1,000,000 internships, 2,000 small job records, 17,879 NLP records |
| Public ingestion | Completed: 25 Cloudflare and 25 GitLab postings |
| Canonical posting table | 1,019,929 records in the recorded preparation run |
| Structured and NLP model training | Completed and evaluated locally |
| Supabase connection and read-only SQL | Verified |
| Proposed relational schema | Tested locally; not cloud-deployed |
| Automated package tests | 24 passed, 2 MLP smoke-test warnings |
| Latest public batch validation | 50 postings, 50 predictions, all IDs matched |
| RAG, Airflow, API/frontend and final end-to-end tests | Pending integration or verification |

The two test warnings concern batch-size clipping and a two-iteration MLP smoke test. They are not failed tests. Local public records have unknown fraud labels, so prediction ID coverage does not measure model accuracy.

## Installation on Mac

Run from the repository root. Reuse an existing working virtual environment if available. The recorded run used Python 3.9; Python 3.11 or 3.12 is recommended for new environments, subject to dependency compatibility.

```bash
python3 --version
python3 -m venv .venv-jobguard
source .venv-jobguard/bin/activate
python -m pip install -r jobguard_phase1_5/requirements.txt
python -m pytest -q jobguard_phase1_5/tests jobguard_phase1_5/db_tests
```

Create the environment and install dependencies only if setting up a new environment. The commands below assume an activated environment. Historical raw files are not bundled with this package; use the existing repository inputs and the documented fallback paths. Keep the virtual environment and generated outputs out of version control.

## Run one phase at a time

All commands below run from the repository root. Each is rerunnable; historical output tables are rebuilt, and publicly ingested records are deduplicated by source-qualified IDs. Historical CSV files are preferred if present; otherwise the existing Parquet files are used. This preserves existing inputs.

### Phase 1: New public job ingestion

```bash
python -m jobguard_phase1_5 ingest --limit 25
```

No registration or API key is required. The two default sources are configurable in `sources.json`. Public API documentation: [Greenhouse Job Board API](https://docs.greenhouse.io/job-board.html), [Lever Postings API](https://github.com/lever/postings-api). Review employers' terms and applicable dataset licenses before redistribution. This reads only public job postings; do not scrape private accounts, collect applicants' information or submit applications. The command saves complete returned JSON snapshots before transformation, then retains up to 25 valid records per source. If any board fails, review `output/reports/ingestion.json` and change the board or retry. No new public job is assumed legitimate or fraudulent: unknown labels remain absent in the canonical label table.

### Phase 2: Data preparation and quality

```bash
python -m jobguard_phase1_5 prepare
```

Input lookup order (relative to the repo root): `data/raw/fake_internship_detection_dataset.csv` or `data/raw/internship_scams.zip`, `data/raw/Fake_Job_Posting_Detection_Dataset.csv`, `data/raw/fake_job_postings.csv`. If absent, reads the corresponding Parquet in `data/clean/` or the root. Use `--root /path/to/data-folder` to read the supplied Parquet files in a standalone folder. Raw sources are not overwritten.

The structured workflow uses Polars to generate source-qualified records and separate structured feature tables; labels are preserved separately. The text workflow cleans actual description text, validates binary labels, removes empty descriptions, and computes character and word counts. Public postings are added to the same canonical posting table, with text stored separately. Historical and public labels remain distinct; the public postings are not used as training examples. Existing four legacy feature tables are audited for unique/non-null IDs and referential consistency without assuming their IDs map to the historical source rows. `output/reports/quality.json` contains input hashes, null counts, label distributions, and key checks. Original feature tables are retained unchanged. The new feature tables cover only the internship source; the two-thousand-row job source and NLP source appear in the canonical table and label table, not the internship feature tables. Historical structured inputs have no verified source ID; source-qualified IDs use immutable snapshot row positions and are stable only while row ordering/input content is unchanged. Raw file checksums document the input version.

### Phase 3: Supabase connection, storage and ERD

JobGuard uses hybrid storage. The existing Supabase PostgreSQL database supports relational storage and live SQL analysis; local files support both ML pipelines and public job inference.

| Component | Storage |
|---|---|
| Existing relational data | Supabase: `public.postings`, `public.company_details`, `public.recruiters`, `public.fraud_signals` |
| Raw public API snapshots | `output/raw_public/` (JSON) |
| Canonical data and model training | `output/clean/` (Parquet) |
| Trained models | `output/models/` and `output/experiments/extended/` (Joblib) |
| Latest public predictions | `output/predictions/public_job_predictions.csv` |
| Quality checks and analytics | `output/reports/` (JSON) |
| RAG retrieval index | Local vector storage planned; not deployed |

**Current storage policy:** use the shared Supabase database for read-only analysis. Cloud writes remain disabled for this workflow. Local inference does not require Supabase.

#### Secure connection

1. Select the existing team project in [Supabase Dashboard](https://supabase.com/dashboard). Verify its plan and usage; do not create a new project or change billing.
2. Reuse the authorized Session pooler URI (port 5432). Ensure `.env` is ignored with `git check-ignore .env` before saving credentials.
3. Configure `DATABASE_URL` or `JOBGUARD_SUPABASE_DSN` in `.env` (`JOBGUARD_SUPABASE_DSN` takes precedence). Use the database password, not an API key. URL-encode special password characters.
4. Set `JOBGUARD_SSLROOTCERT` to the absolute path of the trusted SSL CA certificate if required. Keep TLS certificate verification enabled. Never commit credentials or reset the shared password.

```bash
python -m jobguard_phase1_5 db-check
```

The December 3, 2026 run connected successfully with TLS verification and reported PostgreSQL 17.12, database size 519.59 MiB, and `under_upload_size_guard: false`. The proposed `jobguard_phase15` schema did not exist on Supabase. SQL size is not equivalent to dashboard billing usage.

#### Relational integrity and schema validation

The existing four tables have `bigint` posting IDs, with no declared primary or foreign keys found. Read-only checks found no null IDs, duplicate IDs, orphan rows or missing child rows in the inspected tables. This establishes observed one-to-one posting-level coverage, not database-enforced relationships. There is no verified crosswalk between these legacy IDs and the new source-qualified IDs.

The proposed schema in `schema.sql` was created and tested in an isolated PostgreSQL 17 Docker container. Valid inserts, primary key enforcement, foreign key enforcement, binary label constraints and null-ID rejection all passed; the transaction was rolled back. Reproduce these checks using `sql/local_constraint_tests.sql` and the instructions in `DATABASE_SETUP.md`.

The proposed schema is **not deployed to Supabase**. No shared tables were modified during this review.

#### Optional upload planning (no cloud writes)

```bash
python -m jobguard_phase1_5 db-plan --sample-per-source 1000 --public-limit 500
```

The existing planner prepares a bounded local payload. It is not required for model inference. The guarded upload implementation remains available for future approved use, with a 300 MiB pre-load guard, 350 MiB post-load guard, 8 MiB payload cap and 10,000 cumulative posting cap. These are application limits, not billing guarantees. The current database exceeds the pre-load guard: do not run `database --allow-write`. A future deployment requires team approval, verified capacity and integration testing.

See [Database setup](DATABASE_SETUP.md), [Database report](DATABASE_REPORT.md), [Current and proposed ERDs](ERD_DATABASE_REVIEW.md) and [Schema SQL](schema.sql).

### Phase 4: SQL and Polars analysis

Run full local analysis:

```bash
python -m jobguard_phase1_5 analyze
```

For live SQL, use the existing `public` tables and read-only queries in `sql/analytical_queries.sql`, `sql/database_audit.sql`, `sql/schema_validation.sql` and `sql/live_database_review.sql`, selecting queries appropriate to the live schema. Live employment-type, industry and payment-required summaries were successfully executed. The payment-required summary returned 900,095 zero values, 99,905 one values and 2,000 nulls. Employment-type and payment summaries each covered 1,002,000 rows. Payment-required signals are not fraud labels.

The optional `python -m jobguard_phase1_5.database_review live` performs a combined audit; that query timed out in the SQL Editor, so live verification was completed using separate read-only checks instead. Do not treat the combined audit as a successful run. The original `python -m jobguard_phase1_5 sql` command targets the undeployed `jobguard_phase15` schema and is not the live analytics path for the current project.

Local Polars results are saved in `output/reports/polars_analysis.json`. Do not pool historical labels across datasets without verifying their definitions.

### Phase 5: Structured and NLP models

```bash
python -m jobguard_phase1_5 train-structured --max-structured-rows 100000
python -m jobguard_phase1_5 train-nlp
```

Structured experiments: Logistic Regression and Random Forest on the labeled internship dataset. CPU-friendly default is a deterministic 100k-row sample, not all one million rows; use `--max-structured-rows 0` if memory/time allow. The baseline excludes `fraud_score`, engineered fraud flags/scores, target and identity fields. The separate extended structured experiment adds payment_required, registration_fee, grammatical_errors and verification_status while excluding `fraud_score` and ambiguous engineered scores. Feature availability and target-generation mechanism still require verification; synthetic or derived labels can yield misleading scores even without explicit leakage.

NLP experiments: TF-IDF + Logistic Regression and TF-IDF + feed-forward neural network (MLP). Uses the labeled NLP source only. The MLP is a true neural network but not a transformer/LSTM; it avoids external models and downloads. The baseline uses class weighting, the MLP oversamples only training examples after fitting TF-IDF on the original training set. Both branches use stratified group train/validation/test folds, group exact duplicate descriptions or identical selected structured features, choose threshold using validation F1 and select the model using validation average precision. Test metrics include average precision (stepwise PR summary), ROC-AUC, precision, recall, F1, accuracy, Brier score, and confusion matrix. Models within each branch share splits. Exact grouping does not eliminate near-duplicate or company-level leakage. Test data are held out but no external public fraud labels exist for real-world evaluation. Scores are not calibrated real-world probabilities. Never use predicted labels as ground truth.

#### Evaluated model results

Models were trained and evaluated locally on held-out historical data. Model selection uses validation average precision (AP), not test performance. Selected-model test results (rounded):

| Pipeline | Selected model | AP | ROC-AUC | F1 | Accuracy |
|---|---|---:|---:|---:|---:|
| Structured baseline | Logistic Regression | 0.458 | 0.726 | 0.471 | 0.694 |
| Structured extended | Logistic Regression | 0.651 | 0.830 | 0.592 | 0.812 |
| NLP | TF-IDF + Logistic Regression | 0.766 | 0.926 | 0.722 | 0.975 |

The extended structured experiment is separate from the baseline inference path; integration of extended features into the application must be verified. See `results/metrics/` for recorded model results and `results/figures/` for evaluation plots.

Generated artifacts:

```
output/models/structured/{logistic,random_forest}.joblib
output/models/nlp/{tfidf_logistic,tfidf_mlp}.joblib
output/models/<branch>/metrics.json
output/models/<branch>/splits.csv
output/models/<branch>/<model>_test_predictions.csv
```

The extended experiment writes separate artifacts under `output/experiments/extended/models/structured/`. Artifact files include preprocessing and classifier, version and threshold. Load only trusted locally generated joblib files. Check convergence warnings and performance before relying on artifacts.

### Local inference (ready for later API integration)

```bash
python -m jobguard_phase1_5 predict-nlp --text "Applicants must pay a registration fee before starting."
```

`predict.py` also provides `predict_structured(record, out)`. It returns the missing-field list instead of inventing structured inputs. Later FastAPI can import these functions. Existing API is not changed, and RAG, Airflow and frontend are not implemented in this package. No OpenAI/Gemini APIs are called. For combined results, do not average model scores without validating a method.

### Public job batch predictions and storage validation

```bash
python -m jobguard_phase1_5.public_predictions
python -m jobguard_phase1_5.database_review local
```

The December 3 local storage review verified 50 public postings and 50 prediction records from Cloudflare and GitLab, with all posting IDs matching. Public ground-truth fraud labels remain unknown. The review records file checksums in `output/reports/local_storage_review.json`; it verifies ID coverage, not accuracy or content/model-version alignment. The CSV is the latest batch, not a historical prediction ledger.

### Run the workflow from one command (after checking individual stages)

```bash
python -m jobguard_phase1_5 all --limit 25
```

The `all` command runs local preparation, upload planning, analysis and model training, and does not connect to or write to Supabase; use the read-only live SQL workflow separately; do not run the cloud upload command under the current storage policy. For offline reruns with previously collected snapshots, use `all --offline`. Offline mode does not satisfy the new-data ingestion requirement unless real snapshots already exist. This entrypoint sequences tasks but is not an Airflow DAG; phase 7 orchestration remains required.

## Airflow and remaining integration

The intended daily DAG collects new public postings, prepares the public subset, scores descriptions with the trained NLP model, and validates/stores the latest local batch. Public prediction must not depend on cloud writes. Optional live read-only SQL audits should run separately. Manual training should regenerate both model pipelines; coordinate artifact paths and prevent overlapping writers. Airflow changes are under development on a separate team branch and require integration testing. The proposed predictions table and public-only upload path are not verified or deployed.

RAG (local sentence embeddings and retrieval with grounded explanations), FastAPI prediction endpoints, frontend, Docker Compose integration and CI remain to be integrated or verified. The current package does not establish an end-to-end application deployment. No paid model API is required by the existing ML pipeline. Local vector retrieval is the intended alternative to hosted pgvector; confirm this design against the course requirements.

## Security and reproducibility

Keep `.env`, credentials, virtual environments, generated output and large raw data out of Git. Review dataset licenses before redistribution. Use server-side credentials only and load trusted Joblib artifacts. Preserve raw snapshots and quality reports for reproducibility. Dependencies are version ranges rather than a locked environment. Scores are not calibrated real-world fraud probabilities; public predictions are not verified fraud labels.

See the database report and ERD for observed live relationships, proposed constraints and storage limitations. The root team README, existing datasets and teammate scripts remain separate from this package documentation.
