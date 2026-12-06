# JobGuard — Job Posting Fraud Risk Assessment

[Video Link](https://www.youtube.com/watch?v=UoI2bEYcjW4)

**Data Engineering and Machine Learning | Duke University, Master of Interdisciplinary Data Science | Fall 2026**

JobGuard is a data engineering and machine learning application that helps job seekers assess potentially fraudulent job and internship advertisements. It combines multi-source data ingestion, data quality validation, structured machine learning, natural language processing (NLP), and retrieval-augmented generation (RAG) in an interactive web application.

Users can submit a job description, structured information about a posting, or both. JobGuard returns independent model risk scores when the required inputs are available, retrieves similar historical postings, and provides an evidence-grounded explanation and suggested verification steps. It does not certify that a posting is legitimate or fraudulent.

The integrated project is maintained on the `main` branch of [QTTN1/Team_10_10-Job_Postings](https://github.com/QTTN1/Team_10_10-Job_Postings).

## Team

| Member | Primary project role |
| --- | --- |
| Tiye Ngachoko | Application development |
| Laura Perkins | Data cleaning and ingestion; database and orchestration work |
| Masoma Shoayb | Machine learning; data pipeline, RAG and application integration |
| Ciera Simon | Machine learning; additional NLP classifiers and prediction API |

These roles describe primary responsibilities; the final system integrates contributions across the team. Individual contributions are preserved in the Git commit history.

## Contents

- [System architecture](#system-architecture)
- [Data sources](#data-sources)
- [Data engineering and quality](#data-engineering-and-quality)
- [Database and storage](#database-and-storage)
- [Machine learning and NLP](#machine-learning-and-nlp)
- [Retrieval-augmented generation](#retrieval-augmented-generation)
- [FastAPI and React application](#fastapi-and-react-application)
- [Installation and quick start](#installation-and-quick-start)
- [Running with Docker](#running-with-docker)
- [Reproducing the data and model pipeline](#reproducing-the-data-and-model-pipeline)
- [Airflow orchestration](#airflow-orchestration)
- [Testing and CI/CD](#testing-and-cicd)
- [Repository structure and documentation](#repository-structure-and-documentation)
- [Limitations and reproducibility](#limitations-and-reproducibility)

## System architecture

```mermaid
flowchart TD
    DB[Existing Supabase PostgreSQL tables] --> SQL[Read-only SQL analytics]
    A[Historical internship and small job datasets] --> C[Polars preparation and validation]
    B[Historical labeled job descriptions] --> C
    P[Greenhouse public job boards] --> I[JSON snapshots]
    AF[Airflow daily DAG] --> I
    I --> C
    C --> D[Canonical Parquet tables and separate labels]
    D --> Q[Polars analytics and local reports]
    D --> S[Structured training: internship records]
    D --> N[NLP training: labeled descriptions]
    D --> BP[Public posting batch predictions]
    S --> SM[Selected extended logistic regression artifact]
    N --> R[Training-only text passages]
    N --> NM[Selected TF-IDF logistic regression artifact]
    R --> V[MiniLM embeddings and local NumPy index]
    BP --> PL[Local CSV and guarded upload plan]
    SM --> API[FastAPI assessment]
    V --> API
    NM --> API
    U[React submission form] --> API
    NM --> BP
    AF --> BP
    API --> L[Local Ollama Qwen2.5 explanation and validation]
    L --> O[Independent scores, historical evidence and explanation]
    O --> U
```

The structured and NLP classifiers are separate pipelines, trained on different sources and feature sets. Their scores are not averaged or combined into a single probability. The historical retrieval index supports explanations, not classifier training on validation or test examples. Supabase is used for existing relational data and read-only analytics; live inference does not require a database connection.

The application and orchestration stacks run separately. See [architecture notes](docs/ARCHITECTURE.md) and the [Airflow workflow diagram](docs/images/airflow/00_workflow_diagram.png).

### Technology stack

| Layer | Tools |
| --- | --- |
| Ingestion | Python, public Greenhouse Job Board API, CSV/ZIP, JSON |
| Transformation and storage | Polars, pandas, PyArrow, Parquet |
| Relational database | PostgreSQL / hosted Supabase, SQL, psycopg |
| Classification | scikit-learn, NumPy, Joblib, TF-IDF |
| Semantic retrieval | Sentence Transformers, all-MiniLM-L6-v2, NumPy cosine similarity |
| Explanation generation | Ollama, Qwen2.5:3b, validated citations and deterministic fallback |
| Orchestration | Apache Airflow 3.4, LocalExecutor, local PostgreSQL metadata database |
| API and UI | FastAPI, Pydantic, Uvicorn, React, Vite |
| Infrastructure and tests | Docker, Docker Compose, GitHub Actions, pytest, frontend unit tests |

## Data sources

| Source | Recorded input / prepared count | Purpose |
| --- | ---: | --- |
| [Internship Scam Detection Dataset](https://www.kaggle.com/datasets/aiexplorer77/internship-scam-detection-dataset) | 1,000,000 | Structured features and fraud labels |
| Small Fake Job Posting Detection Dataset (`Fake_Job_Posting_Detection_Dataset.csv`) | 2,000 | Historical structured records and labels; retained separately from internship training |
| [Real or Fake: Fake Job Posting Prediction](https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction) | 17,880 raw; 17,879 canonical | NLP classification and historical retrieval |
| Cloudflare public Greenhouse board | 25 in initial run | New, unlabeled public postings |
| GitLab public Greenhouse board | 25 in initial run | New, unlabeled public postings |

The recorded canonical preparation run produced **1,019,929 postings**. Counts of public postings vary over time. The legacy `nlp_job_postings.parquet` has 17,878 rows; the newer canonical preparation has its own cleaning logic and produced 17,879 records when run with the raw NLP CSV. Using a legacy Parquet fallback may produce different counts and artifacts.

Fraud labels remain source-specific:

| Historical dataset | Non-fraud / real | Fraud / fake | Fraud share |
| --- | ---: | ---: | ---: |
| Internships | 778,042 | 221,958 | 22.20% |
| Small job dataset | 1,503 | 497 | 24.85% |
| Canonical NLP | 17,014 | 865 | 4.84% |

Public job postings have **unknown** fraud labels and are not added to supervised training or treated as verified legitimate examples. Ingestion uses public GET requests, with source configuration in [`sources.json`](jobguard_phase1_5/sources.json). See the [Greenhouse API documentation](https://docs.greenhouse.io/job-board.html). The small dataset's original source/license should be confirmed from the team's raw-data notes before redistribution.

## Data engineering and quality

The original team data-cleaning scripts and seven cleaned Parquet files in `data/clean/` are retained. The integrated pipeline in `jobguard_phase1_5/` creates a separate canonical representation without overwriting the original inputs.

1. Ingest public posting data and save timestamped raw JSON snapshots.
2. Normalize column names, data types, text and label representations using source-specific transformations.
3. Assign source-qualified posting identifiers (for example, `internships:<row>`, `nlp:<job_id>` and `greenhouse_gitlab:<id>`).
4. Separate posting metadata, text, labels, company features, recruiter features and fraud-related features.
5. Validate row counts, missing values, uniqueness, referential consistency, binary labels and source provenance. Record input hashes and quality summaries.
6. Save normalized data as Parquet for analytics, training, retrieval and batch predictions.

The new structured feature tables contain internship records. The small historical job dataset is retained in canonical posting/label tables rather than forced into the internship feature schema. The NLP pipeline uses cleaned text, description length and word counts, with its own source labels. Raw inputs and the historical legacy feature tables remain unchanged. Source-qualified identifiers based on row positions are stable only for the same input snapshot and row ordering.

Recorded initial public batch: 50 postings, 50 predictions, all posting IDs matched. This checks processing coverage, not fraud prediction accuracy.

See [data audit](jobguard_phase1_5/DATA_AUDIT.md), [quality report](jobguard_phase1_5/results/reports/quality.json), [ingestion report](jobguard_phase1_5/results/reports/ingestion.json) and [Polars analysis](jobguard_phase1_5/results/reports/polars_analysis.json).

## Database and storage

JobGuard uses a hybrid storage design to retain the team's relational database work without exceeding the shared cloud database's storage limits.

| Data | Location |
| --- | --- |
| Existing relational tables | Supabase PostgreSQL: `public.postings`, `public.company_details`, `public.recruiters`, `public.fraud_signals` |
| Original cleaned data | `data/clean/*.parquet` |
| Public raw snapshots | `jobguard_phase1_5/output/raw_public/` |
| Canonical data and labels | `jobguard_phase1_5/output/clean/` |
| Trained models | `jobguard_phase1_5/output/models/` and `output/experiments/extended/` |
| Vector index | `jobguard_phase1_5/output/rag/index.npz` |
| Latest public predictions | `jobguard_phase1_5/output/predictions/public_job_predictions.csv` |
| Quality and analytics reports | `jobguard_phase1_5/output/reports/` |

### Existing relational database and ERD

Each of the four legacy Supabase tables contained 1,002,000 records. Read-only checks found no null or duplicate posting IDs, orphan records or missing child rows. The inspected `posting_id` columns were `bigint` and did not have declared primary/foreign-key constraints. The relationships are observed one-to-one posting-level coverage, not enforced database constraints. No verified mapping exists between legacy IDs and the newer source-qualified IDs.

```mermaid
erDiagram
    POSTINGS ||--|| COMPANY_DETAILS : "observed posting_id match"
    POSTINGS ||--|| RECRUITERS : "observed posting_id match"
    POSTINGS ||--|| FRAUD_SIGNALS : "observed posting_id match"
    POSTINGS {
        bigint posting_id
    }
    COMPANY_DETAILS {
        bigint posting_id
    }
    RECRUITERS {
        bigint posting_id
    }
    FRAUD_SIGNALS {
        bigint posting_id
    }
```

The proposed canonical schema in [`schema.sql`](jobguard_phase1_5/schema.sql) was tested in an isolated PostgreSQL 17 container. Valid inserts, duplicate-key rejection, foreign-key enforcement, binary-label constraints and null-ID rejection passed. The test transaction was rolled back. This schema, including the planned predictions storage path, is **not deployed to the shared Supabase database**.

### Connection and storage policy

The December 3, 2026 read-only connection reported PostgreSQL 17.12, approximately 519.59 MiB database size, and `under_upload_size_guard: false`. Database SQL size is not identical to dashboard billing usage. The existing database exceeds the project's conservative upload guard. Consequently:

- Keep automatic Supabase writes disabled (`jobguard_allow_db_write` must remain false in Airflow).
- Store new postings, predictions, trained models and embeddings locally.
- Do not run the legacy upload script or the pipeline's `database --allow-write` command against the shared database.
- Do not delete existing tables, change billing, reset shared credentials or expose the proposed schema to the public Data API.

For authorized read-only database access, copy `.env.example` to `.env` only if `.env` does not already exist. Verify `git check-ignore .env`, then configure `DATABASE_URL` or `JOBGUARD_SUPABASE_DSN` using the existing team's authorized PostgreSQL connection string. Use the session pooler if needed; keep TLS verification enabled. Configure `JOBGUARD_SSLROOTCERT` with the trusted CA path if required. Never include credentials in Git, the frontend or documentation.

```bash
python -m jobguard_phase1_5 db-check
```

Read-only SQL summaries for employment type, industry and payment-required status were executed against the live legacy tables. Payment-required counts were 900,095 zero, 99,905 one and 2,000 null. The consolidated live audit timed out, so these checks were performed separately. Queries targeting the proposed `jobguard_phase15` schema cannot be run against the existing cloud database until that schema is deployed.

See [database setup](jobguard_phase1_5/DATABASE_SETUP.md), [database report](jobguard_phase1_5/DATABASE_REPORT.md), [ERD review](jobguard_phase1_5/ERD_DATABASE_REVIEW.md), [live SQL](jobguard_phase1_5/sql/live_database_review.sql) and [local constraint tests](jobguard_phase1_5/sql/local_constraint_tests.sql).

## Machine learning and NLP

### Structured fraud detection

The structured experiments use a reproducible 100,000-row sample of the labeled internship source, with Logistic Regression and Random Forest. The baseline uses 14 features, and the extended experiment uses 18 features by adding payment required, registration fee, grammatical errors and verification status. Numeric features are preprocessed and categorical features encoded within the fitted pipeline. Explicit target/identity columns, `fraud_score` and ambiguous engineered fraud scores are excluded to reduce leakage risk.

The extended model uses these 13 numerical and 5 categorical inputs:

| Numerical | Categorical |
| --- | --- |
| `company_age`, `linkedin_presence`, `website_available`, `domain_age_months`, `stipend`, `job_description_length`, `recruiter_experience_years`, `recruiter_response_time_hours`, `social_media_presence`, `payment_required`, `registration_fee`, `grammatical_errors`, `verification_status` | `employment_type`, `work_mode`, `industry`, `company_size`, `recruiter_email_type` |

Use the feature definitions and units of the training source. Unknown values must not be invented or treated as zero. In the application, the structured classifier requires all 18 usable inputs; partial details can be included in the explanation without producing a structured risk score.

### NLP fraud detection

The text classifier uses the labeled NLP dataset only. TF-IDF represents cleaned descriptions using unigrams and bigrams. The evaluated experiments include class-weighted Logistic Regression and a feed-forward multilayer perceptron (MLP), with oversampling applied only to the MLP's training examples. Additional Multinomial Naive Bayes and calibrated Linear SVM implementations are included in the merged training code; the recorded evaluation below predates their addition and does not report results for them.

### Evaluation methodology and results

Both pipelines use stratified group splits with seed 42, keeping identical selected feature vectors or exact cleaned descriptions in the same split. Preprocessing is fitted on training data. Thresholds are selected using validation F1; model selection uses validation average precision (AP), not the held-out test set. The NLP split contains 10,989 training, 3,482 validation and 3,408 test postings in the recorded run. The structured sample is split approximately 60/20/20.

Recorded held-out test metrics for the selected models (rounded):

| Pipeline | Selected classifier | AP | ROC-AUC | Precision | Recall | F1 | Accuracy |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Structured baseline | Logistic Regression | 0.458 | 0.726 | 0.383 | 0.614 | 0.471 | 0.694 |
| **Structured extended** | **Logistic Regression** | **0.651** | **0.830** | **0.572** | **0.613** | **0.592** | **0.812** |
| **NLP** | **TF-IDF + Logistic Regression** | **0.766** | **0.926** | **0.762** | **0.686** | **0.722** | **0.975** |

The extended structured classifier and TF-IDF Logistic Regression are the selected application models. The recorded flag thresholds are approximately 0.593 and 0.601 respectively. Although the MLP achieved a higher test F1 (0.749), the deployed NLP model was selected using validation AP. Model scores and thresholds are not calibrated real-world fraud probabilities; high accuracy alone is not sufficient on imbalanced data.

Full results: [structured baseline](jobguard_phase1_5/results/metrics/structured_baseline.json), [structured extended](jobguard_phase1_5/results/metrics/structured_extended.json), [NLP metrics](jobguard_phase1_5/results/metrics/nlp_metrics.json), [evaluation figures](jobguard_phase1_5/results/figures/), and [structured feature importance](jobguard_phase1_5/results/reports/structured_feature_importance.csv).

![NLP precision-recall curves](jobguard_phase1_5/results/figures/nlp_precision_recall.png)

![Structured precision-recall curves](jobguard_phase1_5/results/figures/structured_precision_recall.png)

## Retrieval-augmented generation

The RAG pipeline adds historical evidence and an explanation layer without changing either classifier's prediction. It uses `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional embeddings) and a local NumPy vector index instead of hosted pgvector, avoiding additional cloud storage and paid model APIs.

- Only the NLP training split is indexed: 10,989 historical postings and 26,115 passages in the recorded index.
- Descriptions are chunked into 100-word passages with 20-word overlap; embeddings are normalized and compared using cosine similarity.
- Retrieval returns up to five examples by default, limits results to one passage per historical posting and removes exact duplicate passages.
- Local Qwen2.5:3b (Ollama) receives the available model results and evidence. The explanation pipeline validates source IDs and exact quotations. It reconstructs selected quotations from source text rather than trusting the model to reproduce them.
- If the local LLM is unavailable or the response fails validation, the application returns a deterministic evidence-grounded explanation. A validated quote does not guarantee that its interpretation is correct.

The index stores data and split hashes, which are checked when it loads. Rebuild it whenever the NLP training corpus or splits change.

### Recorded retrieval evaluation

An initial validation-only experiment used 20 held-out descriptions (10 per class), top-5 retrieval and a training-only evidence index. Mean top-1 cosine similarity was 0.795; mean retrieved same-label fraction was 0.650. These are retrieval diagnostics, not fraud classification accuracy or human-judged relevance. The earlier LLM evaluation attempted four generations, with zero passing the quotation validator. Citation selection was subsequently improved; updated live generation acceptance and qualitative explanation quality remain to be verified. The application supports fallback explanations rather than presenting unverified output as validated.

See [RAG setup](jobguard_phase1_5/RAG_SETUP.md), [RAG report](jobguard_phase1_5/RAG_REPORT.md), and [`rag_evaluation.py`](jobguard_phase1_5/rag_evaluation.py).

## FastAPI and React application

The React frontend submits user inputs to FastAPI. It presents independent available scores, model thresholds, classifications, evidence passages, explanation mode and verification guidance. A browser print action can save the assessment as a PDF.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | API availability (not artifact readiness) |
| GET | `/health/db` | Optional database connectivity check |
| POST | `/predict/nlp` | Description classifier |
| POST | `/predict/structured` | Extended structured classifier |
| POST | `/assess` | Unified assessment with independent predictions, retrieval and explanation |

The `/assess` endpoint serves the RAG explanation functionality; there is no separate RAG-only HTTP route required by the frontend. Interactive API schemas are available at `http://127.0.0.1:8000/docs`.

Supported workflows:

- **Text only:** NLP score and historical retrieval; no structured score.
- **Structured only:** structured score if complete, otherwise limited explanation; no text retrieval without text.
- **Text plus structured information:** NLP score, structured score if complete, retrieval and explanation. Partial attributes do not become fabricated values.

The API validates inputs and returns errors for invalid requests or missing required artifacts. The frontend handles unavailable predictions and API errors. Real mode must be enabled (`VITE_USE_MOCK=false`) for an actual model assessment.

Example API request after the application is running:

```bash
curl -X POST http://127.0.0.1:8000/assess \
  -H 'Content-Type: application/json' \
  -d '{"description":"Applicants must pay a registration fee before receiving an employment contract."}'
```

The response is a risk assessment, not a verified fraud determination. Historical examples are other postings and cannot establish the authenticity of a submitted job.

## Installation and quick start

### Prerequisites

- Git and Python 3.11 recommended for fresh native environments (Docker and CI use Python 3.11; previous native experiments used Python 3.9).
- Node.js 20 and npm for the frontend (the CI environment uses Node 20).
- Docker Desktop with Compose v2 for containerized runs; use a current Compose version supporting optional `env_file` entries. Allow at least 4 GB for Airflow and additional memory/disk for the ML and Ollama services.
- Ollama for native local explanation generation; [installation](https://ollama.com/download). Internet access is needed initially for dependency, encoder, container and LLM downloads.
- The saved inference artifacts, or the historical inputs required to rebuild them. A Supabase account is **not** required for local inference.

### 1. Clone and install dependencies

on mac:
```bash
git clone https://github.com/QTTN1/Team_10_10-Job_Postings.git
cd Team_10_10-Job_Postings
python3.11 -m venv .venv-jobguard
source .venv-jobguard/bin/activate
python -m pip install -r requirements.txt
python -m pip check
(cd frontend && npm ci)
```
on Windows (Git Bash):
```bash
git clone https://github.com/QTTN1/Team_10_10-Job_Postings.git
cd Team_10_10-Job_Postings
py -3.11 -m venv .venv-jobguard
source .venv-jobguard/Scripts/activate
python -m pip install -r requirements.txt
python -m pip check
(cd frontend && npm ci)
```

on Windows (PowerShell):
```powershell
git clone https://github.com/QTTN1/Team_10_10-Job_Postings.git
cd Team_10_10-Job_Postings
py -3.11 -m venv .venv-jobguard
.\.venv-jobguard\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
Push-Location frontend; npm ci; Pop-Location
```

 Existing collaborators should reuse their working environment and repository instead of cloning or installing everything again. Keep virtual environments, `.env` files and caches out of Git.

### 2. Obtain and verify inference artifacts (no retraining required)

The repository contains source code, cleaned datasets and recorded metrics; generated `jobguard_phase1_5/output/` artifacts are ignored by Git. The following matching files are required for the complete application:

```text
jobguard_phase1_5/output/
├── models/nlp/
│   ├── tfidf_logistic.joblib
│   ├── metrics.json
│   └── splits.csv
├── experiments/extended/models/structured/
│   ├── logistic.joblib
│   └── metrics.json
├── clean/nlp_training.parquet
└── rag/index.npz
```

A local `jobguard_inference_artifacts.tar.gz` bundle was prepared by the team for handoff. It is not included in Git and no public download is currently documented. Request the matching archive from the team through an approved course handoff, subject to dataset redistribution permissions. Alternatively, follow the [reproduction steps](#reproducing-the-data-and-model-pipeline) below. Only extract trusted archives and load trusted Joblib files.

For a fresh checkout with no existing output artifacts (replace the archive path with the actual location):

```bash
mkdir -p jobguard_phase1_5/output
tar -tzf /path/to/jobguard_inference_artifacts.tar.gz
tar -xzf /path/to/jobguard_inference_artifacts.tar.gz -C jobguard_phase1_5/output
python -m jobguard_phase1_5.rag check
python -m jobguard_phase1_5.rag fields
```

Do not overwrite a working output directory without backing it up. The archived models, text corpus, split file and vector index must come from the same compatible run. `rag check` validates the index, not every aspect of runtime readiness.

### 3. Start Ollama (native execution)

Start the installed Ollama app/service. If it is not already running, use a separate terminal for `ollama serve`. Then run:

```bash
ollama pull qwen2.5:3b
ollama list
curl http://127.0.0.1:11434/api/tags
```
in Powershell
```
ollama pull qwen2.5:3b
ollama list
curl.exe http://127.0.0.1:11434/api/tags
```

The default local Ollama address is `http://127.0.0.1:11434`. No paid API key is required. The first text assessment may also download the embedding encoder. If the LLM is unavailable, the explanation falls back to deterministic output.

### 4. Start the API and frontend

Terminal 1 — from the repository root, with the Python environment active:

```bash
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Terminal 2 — from the repository root:

```bash
cd frontend
VITE_USE_MOCK=false VITE_PROXY_TARGET=http://127.0.0.1:8000 npm run dev
```

The last command uses POSIX shell syntax; on PowerShell set `$env:VITE_USE_MOCK='false'` and `$env:VITE_PROXY_TARGET='http://127.0.0.1:8000'` before `npm run dev`.

Open [JobGuard](http://localhost:3000) and [API docs](http://127.0.0.1:8000/docs). Check `curl http://127.0.0.1:8000/health`. Keep both terminals running during the demo. Stop the services with Ctrl+C.

### 5. Optional database configuration

Local assessment does not require database credentials. For authorized cloud SQL analysis only, follow the [connection instructions above](#connection-and-storage-policy) and [database setup guide](jobguard_phase1_5/DATABASE_SETUP.md). Keep all writes disabled.

## Running with Docker

Use the application `docker-compose.yml`, not the separate Airflow Compose file. Place the matching inference files in `jobguard_phase1_5/output/` first; the app uses a read-only artifact mount. If running native services on ports 8000 or 3000, stop them before starting Compose.

```bash
docker compose config --quiet
docker compose up -d ollama
docker compose exec ollama ollama pull qwen2.5:3b
docker compose up --build -d
docker compose ps
curl http://localhost:8000/health
```

Open `http://localhost:3000` and submit a real assessment. Compose connects the API to the private Ollama service and frontend to the API. Persistent volumes cache the local LLM and embedding downloads; artifact files are mounted from the host. The application services are intended for local development, not public production access.

Inspect logs and stop the services with:

```bash
docker compose logs --tail=100 api frontend ollama
docker compose down
```

The root multi-stage `Dockerfile` also supports a single-container build that serves the compiled frontend through FastAPI. CI builds this image and checks HTTP health and frontend mounting. The image build excludes local inference outputs, so an image/health smoke test alone does not establish prediction readiness. Full Compose-based assessment with real artifacts and Ollama is part of final runtime verification.

## Reproducing the data and model pipeline

Use this section when reproducing results from source, **not when a working matching artifact bundle is already available**. These commands write generated output; back up existing outputs and stop inference/Airflow tasks before rebuilding models or the index. Run from the repository root with the Python environment active.

### Historical data inputs

| Expected raw input | Existing Parquet fallback |
| --- | --- |
| `data/raw/fake_internship_detection_dataset.csv` or `data/raw/internship_scams.zip` | `data/clean/internships.parquet` |
| `data/raw/Fake_Job_Posting_Detection_Dataset.csv` | `data/clean/jobs.parquet` |
| `data/raw/fake_job_postings.csv` | `data/clean/nlp_job_postings.parquet` |

Use the original raw inputs for the closest reproduction of the recorded results. Download the NLP CSV from the linked dataset if needed. Do not overwrite the original team's data. The legacy fallback is supported but may change prepared counts, splits and downstream metrics. Review the dataset licenses and preserve input hashes. The small dataset's original source URL is not confirmed here.

### Ingestion, preparation and analytics

```bash
python -m jobguard_phase1_5 ingest --limit 25
python -m jobguard_phase1_5 prepare
python -m jobguard_phase1_5 analyze
```

Optional local upload planning (does not write to Supabase):

```bash
python -m jobguard_phase1_5 db-plan --sample-per-source 1000 --public-limit 500
```

### Model training and evaluation

```bash
python -m jobguard_phase1_5 train-structured --max-structured-rows 100000
python -m jobguard_phase1_5 train-nlp
python -m jobguard_phase1_5.extended_modeling
python -m jobguard_phase1_5.model_evaluation
```

The extended-model and comparison entry points correspond to the manual training workflow; check `dags/jobguard_train.py` for its current invocations before rebuilding. That DAG runs all three training tasks and evaluation. The current NLP trainer also includes additional classifiers, so a new training run may select a different model than the recorded application artifacts. Treat the recorded metrics as a fixed experimental snapshot, not guaranteed rerun results.

### Build and test the RAG index after training

```bash
python -m jobguard_phase1_5.rag build
python -m jobguard_phase1_5.rag check
python -m jobguard_phase1_5.rag assess --text 'Applicants must pay a registration fee before starting.' --no-llm
```

The no-LLM option tests retrieval and deterministic explanations independently of Ollama. To evaluate local generation, start Ollama and run:

```bash
python -m jobguard_phase1_5.rag_evaluation --per-class 10 --generate 4
```

Review `jobguard_phase1_5/output/rag/validation_evaluation.json` and inspect example explanations for grounding. The evaluation does not establish production accuracy or comprehensive factual correctness.

### Batch predictions

```bash
python -m jobguard_phase1_5.public_predictions
python -m jobguard_phase1_5.database_review local
```

See the [pipeline guide](jobguard_phase1_5/README.md) for detailed preparation and analytics commands. Some of its earlier phase-status statements predate final integration; the root README describes the merged implementation. Do not run the `all` or manual training workflow simply to launch the application.

## Airflow orchestration

The `jobguard_phase1_5` pipeline is orchestrated with **Apache Airflow 3.4**. Airflow schedules the pipeline, runs tasks in dependency order, retries failures and maintains task logs. The orchestration stack uses its own `docker-compose.airflow.yaml` and custom `airflow.Dockerfile`; this keeps it separate from the app Compose stack. LocalExecutor is used instead of CeleryExecutor to avoid unnecessary service overhead. Airflow metadata is stored in its own local PostgreSQL container, not Supabase.

![Airflow workflow](docs/images/airflow/00_workflow_diagram.png)

### Daily ingestion and inference — `jobguard_daily`

Runs `@daily` (midnight UTC), with two retries at five-minute intervals. The workflow is designed to score new public postings without retraining the classifiers.

| Task | Operation |
| --- | --- |
| `ingest` | Collect up to 25 postings from each of the Cloudflare and GitLab Greenhouse boards; save JSON snapshots |
| `prepare_public` | Clean and standardize new public records into `output/clean/public_jobs.parquet` |
| `validate` | Reject empty batches, missing required columns, unknown sources or more than 10% empty descriptions |
| `check_models` | Check trained NLP model metadata before prediction |
| `predict` | Score the prepared public batch; write `output/predictions/public_job_predictions.csv` |
| `db_plan` | Prepare a local public-only Supabase upload plan with counts and payload size |
| `db_load` | Optional guarded load of postings and predictions; **currently disabled** |

![Daily DAG graph](docs/images/airflow/07_graph_daily.png)

### Manual training — `jobguard_train`

Runs only when triggered manually. `prepare_full` rebuilds the historical tables; `train_structured`, `train_nlp` and `train_extended` run in parallel; `evaluate` generates comparison metrics and figures. The recorded workflow separates training from routine scoring to keep daily execution fast (about 40 seconds in the documented run).

**Artifact coordination:** the training DAG does not rebuild the RAG index. Do not run it concurrently with live inference or daily prediction against the same artifact directory. After intentional retraining, rebuild/check the index and verify selected models before serving requests again.

### Setup and commands

Prerequisites: Docker Desktop with at least 4 GB of allocated memory, compatible Compose, and the prepared inputs/models if running the daily DAG. Copy `.env.example` to `.env` only if needed, preserving existing credentials and the configured `AIRFLOW_UID` (the example uses `50000`). Supply `DATABASE_URL` only through authorized local configuration when needed for optional database tasks. Database writes stay disabled. On Linux, ensure the configured UID can write mounted output directories.

```bash
docker compose -f docker-compose.airflow.yaml up airflow-init
docker compose -f docker-compose.airflow.yaml up -d --build
```

Open [Airflow](http://localhost:8080), log in with the local development credentials (`airflow` / `airflow` as documented by the team), and unpause `jobguard_daily` for scheduled runs or trigger it manually. Do not expose this development login publicly. Do not trigger `jobguard_train` during a demo if the saved model bundle is already working.

```bash
# Inspect DAG loading and import errors
docker compose -f docker-compose.airflow.yaml exec airflow-scheduler airflow dags list-import-errors
docker compose -f docker-compose.airflow.yaml exec airflow-scheduler airflow dags list
# Optional one-off daily run (updates local public outputs)
docker compose -f docker-compose.airflow.yaml exec airflow-scheduler airflow dags test jobguard_daily
# Stop without deleting metadata volumes
docker compose -f docker-compose.airflow.yaml down
```

On Git Bash for Windows, use `MSYS_NO_PATHCONV=1` before commands containing Linux container paths if Git Bash attempts to translate them.

### Reliability, database writes and evidence

The validation and model checks gate downstream tasks. Failed tasks retry automatically, and logs expose processing counts and errors. Raw snapshots are timestamped. The optional database path uses guarded upserts keyed by posting ID (and model for predictions); it is not enabled or deployed in the current shared database. Application limits include the 300 MiB pre-load guard, 350 MiB post-load guard, 8 MiB payload limit and 10,000 cumulative posting cap. These are not billing guarantees. Keep the Airflow Variable `jobguard_allow_db_write` false.

| Recorded execution evidence | Description |
| --- | --- |
| [Successful daily runs](docs/images/airflow/01-grid_successful_runs.png) | Daily tasks completed; database load skipped |
| [Ingestion log](docs/images/airflow/02_ingest_log.png) | 25 postings collected from each source in the documented ingestion run |
| [Prediction log](docs/images/airflow/03_predict_log.png) | 53 postings scored, none flagged, in the documented prediction run |
| [Retries](docs/images/airflow/04_check_models_failure.png) | Three model-check attempts including retries |
| [Failure log](docs/images/airflow/05_check_models_failure_log.png) | Missing NLP artifact detected |
| [Failed run](docs/images/airflow/06_grid_failed_run.png) | Downstream tasks blocked after upstream failure |
| [Daily graph](docs/images/airflow/07_graph_daily.png) | Task dependencies |
| [Missing dependency](docs/images/airflow/08_missing_dependency.png) | Earlier evaluation failure before extended training task was added |
| [Training run](docs/images/airflow/09_grid_train.png) | Successful manual training workflow |

Reports and snapshots of execution results: [`docs/results/airflow/`](docs/results/airflow/). The recorded 53-posting Airflow prediction batch is separate from the initial 50-posting pipeline verification; neither batch has ground-truth fraud labels. Airflow limitations include two public boards, no automatic retraining or alerting, and single-machine execution. See [Airflow guide](docs/airflow.md).

## Testing and CI/CD

### Automated tests

From the repository root, with the Python environment active:

```bash
python -m pytest -q tests jobguard_phase1_5/tests jobguard_phase1_5/db_tests jobguard_phase1_5/rag_tests
(cd frontend && npm test)
(cd frontend && npm run build)
```

Recorded local test results before the final integration merge:

| Suite | Result |
| --- | --- |
| Python API, pipeline, database and RAG tests | 45 passed, 1 skipped |
| Frontend tests | 28 passed |
| Total passing tests | 73 |

The Python run also reported two expected MLP smoke-test warnings (batch-size clipping and a deliberately short training run). Tests cover ingestion and transformation checks, database guard/constraint logic, API responses, retrieval and explanation validation, frontend normalization, and handling of incomplete structured inputs. These automated tests are not a substitute for running the application with its real artifacts and live Ollama service.

### GitHub Actions

[CI workflow](.github/workflows/ci.yml) runs backend tests, frontend tests/build, and a Docker image smoke test. The Docker check starts the built image, checks `/health`, and verifies that the frontend is mounted. See [Actions](https://github.com/QTTN1/Team_10_10-Job_Postings/actions) for the actual current run status. Push checks for API, frontend and Docker passed during integration; the complete final post-merge results should be confirmed from Actions.

### Final integrated acceptance checks

Use the real application mode and the saved selected artifacts. For both native and Docker execution, confirm that the service starts, a real `/assess` request succeeds and the UI renders the returned results.

| Scenario | Expected behavior |
| --- | --- |
| Job description only | NLP score, independent threshold, historical retrieval, explanation |
| Description plus a few known structured fields | NLP score; no structured score; partial details acknowledged |
| Complete structured input only | Structured score; no fabricated description or text retrieval |
| Description plus all required structured fields | Both independent model scores, evidence and explanation |
| Blank or invalid input | Validation error; no unsupported prediction |
| LLM unavailable or invalid response | Clearly identified deterministic fallback |
| LLM available | Validated citation-based generation when accepted; otherwise fallback |
| Print assessment | Browser print/save-as-PDF dialog |
| Daily Airflow DAG | Public records prepared and scored; cloud load skipped |

Record actual outcomes, screenshots, CI status and the updated RAG evaluation with the final submission. Do not label the full containerized inference path or generation quality verified solely because source files or CI smoke tests exist.

## Repository structure and documentation

```text
Team_10_10-Job_Postings/
├── .github/workflows/ci.yml     # GitHub Actions
├── api/                        # FastAPI and static frontend mount
├── data/raw/                   # Historical raw inputs (availability varies)
├── data/clean/                 # Original cleaned Parquet datasets
├── database/                   # Database connection helpers
├── dags/                       # Daily and manual training Airflow DAGs
├── docs/                       # Architecture, Airflow evidence and results
├── frontend/                   # React/Vite application and tests
├── jobguard_phase1_5/          # Integrated data, ML, RAG and SQL pipeline
│   ├── results/                # Recorded metrics, figures and reports
│   ├── sql/                    # SQL analysis and validation scripts
│   ├── tests/                  # Pipeline tests
│   ├── db_tests/               # Database tests
│   ├── rag_tests/              # Retrieval and explanation tests
│   └── output/                 # Generated local artifacts (ignored by Git)
├── python/                     # Original team data preparation scripts
├── scripts/                    # Connection checks
├── tests/                      # API and web tests
├── Dockerfile
├── docker-compose.yml
├── airflow.Dockerfile
├── docker-compose.airflow.yaml
├── requirements.txt
├── SETUP.md
└── README.md
```

| Documentation | Purpose |
| --- | --- |
| [Setup](SETUP.md) | Existing setup notes; use this README for integrated real-model setup |
| [Architecture](docs/ARCHITECTURE.md) | Application architecture notes |
| [Pipeline](jobguard_phase1_5/README.md) | Detailed data and model workflow |
| [Database setup](jobguard_phase1_5/DATABASE_SETUP.md) | Authorized connection and constraint testing |
| [Database report](jobguard_phase1_5/DATABASE_REPORT.md) | Live and local database verification |
| [ERD review](jobguard_phase1_5/ERD_DATABASE_REVIEW.md) | Existing and proposed relational design |
| [RAG setup](jobguard_phase1_5/RAG_SETUP.md) | Local encoder, vector index and Ollama setup |
| [RAG report](jobguard_phase1_5/RAG_REPORT.md) | Retrieval evaluation and explanation methodology |
| [Airflow](docs/airflow.md) | DAG setup, operations and evidence |
| [Frontend](frontend/frontend.md) | Existing frontend development notes |

Earlier component guides may contain phase-specific or mock-mode instructions; the integrated real-model workflow in this README takes precedence for the final demo.

## Limitations and reproducibility

- **Data validity:** historical datasets differ in label definitions, time period and feature availability. Structured labels may reflect synthetic or derived patterns; exclude explicit leakage features but do not assume leakage has been eliminated. Exact-group splitting does not prevent company-level or near-duplicate leakage.
- **Model scope:** both classifiers require appropriate inputs and were evaluated on historical held-out data. Scores are not calibrated real-world fraud probabilities. Public postings are unlabeled, and external generalization is not established. Users should verify employers independently.
- **Explanation scope:** historical similarity does not prove fraud. Citation validation checks source/quotation integrity, not the factual correctness of every generated interpretation. Updated local generation evaluation remains pending. A small local LLM may be slow or fall back to deterministic output.
- **Storage:** the existing Supabase database exceeds the application upload guard. Local Parquet and NumPy storage are the implemented alternative; the proposed cloud schema and prediction writes remain undeployed.
- **Reproducibility:** generated Joblib artifacts and the index are not in Git. Provide the matching archive through an authorized handoff or rebuild from the documented source data. Input versions, model selection and library versions can alter results. The environment is not fully locked; use the provided requirements and frontend lockfile, and preserve resolved dependency versions for the final run.
- **Deployment:** the application is a local development/demo system, not a publicly deployed production fraud detection service. Full Compose inference and final post-merge CI should be verified. Review dependency security warnings and protect secrets before any broader deployment.
- **Operational scope:** only two public boards are configured. Training is manual and does not automatically refresh RAG. Do not run shared-output training and inference concurrently. The latest CSV is not a historical prediction ledger.
- **Ethics and security:** do not submit sensitive personal data, collect applicant records, expose database credentials, or load untrusted serialized models. Review source licenses and employer terms before sharing raw texts, derived datasets or the artifact bundle. Do not use JobGuard as the sole basis for accusing a person or organization of fraud.

### Implementation status

The intended integration branches were merged into `main` and the tracked-file diff against the final integration branch was empty on December 4, 2026. The code includes the data engineering, both ML branches, RAG, web application, Airflow, Docker and CI components. Recorded evaluation, database integrity checks, Airflow execution evidence and local automated tests are included or referenced above.

Final handoff requires confirming real-artifact availability for a fresh checkout, recording final end-to-end runtime checks, reviewing the updated RAG evaluation and confirming post-merge CI. No additional cloud writes or paid services are required for the local demonstration.
