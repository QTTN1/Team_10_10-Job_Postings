# Team-10-10---Job-Postings

Team members (role): Tiye Ngachoko (app development), Laura Perkins (data cleaning and ingestion), Masoma Shoayb (machine learning), Ciera Simon (machine learning)

## Project Overview

This project creates a web application where users can input job postings to determine if it is likely to be fraudulent or not.

To achieve this, a Kaggle dataset of job postings with fraudulent marked, was was used to train a RAG LLM.

***add more stuff here about what we are doing***

## Project Breakdown

### Infrastructure: Docker and Supabase

- **Storage:** hosted Supabase (Postgres, with pgvector enabled for embeddings). All column names are lowercase.
- **Docker:** `docker-compose.yml` runs the FastAPI service (`api`) and a one-off Supabase check (`check-db`). There is no database container, since Supabase is hosted.
- **Config:** copy `.env.example` to `.env` and add the Supabase connection string. `.env` is git-ignored
- **Run it:** `docker compose run --rm check-db` to test the connection, `docker compose up --build` to start the API (`/health`, `/health/db`).

Full setup steps are in [SETUP.md](SETUP.md).

### Raw Data

The raw data was obtained from [Kaggle](https://www.kaggle.com/datasets/aiexplorer77/internship-scam-detection-dataset) and then stored on Supabase.

The data was then separated into 4 separate tables (*Company details*, *Recruiter details*, *Posting details*, and *Sentiment scores*)  to promote querying by category.

#### Table 1: Company details

This contains all columns pertaining to company details

- `industry`
- `location`
- `company_name`
- `company_size`
- `company_age`
- `linkedin_presence`
- `website_available`
- `dmoain_age_months`

#### Table 2: Recruiter details

This table contains the company's name and indicators of online presence

- `company_name`
- `recruiter_experience_years`
- `recruiter_email_type`
- `suspicious_email_domain`
- `recruiter_response_time_hours`
- `social_media_presence` (recruiter social media presence)

#### Table 3: Posting details

- `posting_date`
- `internship_title`
- `employment_type`
- `work_mode`
- `industry`
- `company_name`
- `stipend` (I will probably change this name to something more intuitive later)
- `job_description_length`

#### Table 4: Sentiment scores

- `posting_date`
- `internship_title`
- `company_name`
- `verification_status`
- `unrealistic_salary_flag`
- `payment_required`
- `registration_fee`
- `grammatical_errors`
- `vague_description_score`
- `urgency_score`
- `keyword_spam_score`
- `fake_certificate_offer`
- `emotional_manipulation_score`
- `phishing_language_score`
- `trust_signal_score`
- `fraud_score`
- `is_fake_posting`

  To Do List

JobGuard — Remaining Team Responsibilities
1. — RAG and ML integration
- [ ] Generate sentence embeddings using Sentence Transformers.
- [ ] Implement vector storage and similarity search.
- [ ] Retrieve relevant historical job postings.
- [ ] Integrate a free LLM for evidence-grounded explanations.
- [ ] Connect RAG with the existing NLP classifier.
- [ ] Integrate the extended structured model.
- [ ] Test RAG retrieval and explanation quality.
- [ ] Write the ML, NLP and RAG sections of the report.
2.  — Database and storage
- [ ] Resolve Supabase connection and storage limitations.
- [ ] Connect the Python pipeline to the existing database.
- [ ] Verify primary keys, relationships and data integrity.
- [ ] Establish storage for new postings and predictions, subject to capacity.
- [ ] Verify the existing SQL queries.
- [ ] Finalize the ERD.
- [ ] Write the data and database sections of the report.

3- FastAPI and React Application

- [ ] Develop the NLP prediction API endpoint for job description analysis.
- [ ] Develop the structured ML prediction API endpoint for company, recruiter and fraud-related attributes.
- [ ] Develop the RAG explanation endpoint for evidence-grounded explanations.
- [ ] Connect the selected trained models from both the structured ML and NLP pipelines to FastAPI.
- [ ] Connect the RAG retrieval and explanation pipeline to FastAPI.
- [ ] Create a job description submission interface.
- [ ] Create an optional structured information submission form.
- [ ] Display separate structured and NLP fraud risk scores, classification results, retrieved evidence and explanations.
- [ ] Handle missing structured information without generating unsupported predictions.
- [ ] Implement input validation and error handling.
- [ ] Test frontend and backend communication.
- [ ] Test the complete user workflow from job posting submission to prediction and explanation.
- [ ] Write the application development section of the report.

**Expected deliverable:** A functional web application that integrates both prediction pipelines and RAG, allowing users to assess potentially fraudulent job postings and receive evidence-grounded explanations.

**Dependencies:** Selected trained model artifacts, prediction functions, RAG implementation and agreed API input/output formats. Application development can begin before RAG is completed.
4. — Airflow orchestration
- [ ] Set up Airflow.
- [ ] Create a DAG using the existing Python pipeline.
- [ ] Automate public job data ingestion.
- [ ] Automate data cleaning, transformation and validation.
- [ ] Automate predictions on newly collected postings.
- [ ] Configure scheduling, task dependencies, retries and logging.
- [ ] Demonstrate a successful DAG execution.
- [ ] Create the workflow diagram.
- [ ] Write the orchestration section of the report.
5. — Docker, CI/CD and testing
- [ ] Review and extend the existing Dockerfile.
- [ ] Configure Docker Compose for the required services.
- [ ] Ensure consistent dependencies across environments.
- [ ] Configure GitHub Actions for automated testing.
- [ ] Run and expand the existing pytest tests.
- [ ] Implement end-to-end integration tests.
- [ ] Verify that the application runs in the containerized environment.
- [ ] Document installation and execution instructions.
- [ ] Write the infrastructure and testing sections of the report.

## Airflow Orchestration

The `jobguard_phase1_5` pipeline is orchestrated with **Apache Airflow 3.4**, This Airflow schedules the pipeline, runs tasks in dependency order, retries failures, and keeps a log for every task.

![mermaid diagram](docs/images/airflow/00_workflow_diagram.png)

### Architecture

Airflow is run in Docker, with it's own `docker-compose.airflow.yaml` file. This keeps it separate from the app's `docker-compose.yml`. The custon `airflow.Dockerfile` image installs the requirements to ensure reproducability with the same scikit-learn version

We use `LocalExecutor` instead of `CeleryExecutor` to reduce space, as `Celery` uses more than is required for this project.

![daily execution](docs/images/airflow/07_graph_daily.png)

**`jobguard_daily`** runs daily (`@daily`, midnight UTC). Failed tasks retry twice, 5 minutes apart.

| Task | What it does |
|---|---|
| `ingest` | Pulls 25 postings each from the Cloudflare and GitLab Greenhouse job boards into `output/raw_public/` |
| `prepare_public` | Cleans and standardizes only the new public postings → `output/clean/public_jobs.parquet` |
| `validate` | Stops the run if there are no rows, required columns are missing, more than 10% of descriptions are empty, or a source is unknown |
| `check_models` | Stops the run if no trained NLP model exists |
| `predict` | Scores each posting with the selected NLP model → `output/predictions/public_job_predictions.csv` |
| `db_plan` | Writes a Supabase upload plan (row counts, payload size) without changing the database |
| `db_load` | Uploads postings and predictions to the `jobguard_phase15` schema. **Disabled** (see below) |

**`jobguard_train`** has no schedule and runs only when triggered manually.

| Task | What it does |
|---|---|
| `prepare_full` | Rebuilds all training tables from the historical datasets (~1M rows) |
| `train_structured`, `train_nlp`, `train_extended` | Train the baseline structured, NLP and extended structured models, in parallel |
| `evaluate` | Builds comparison metrics and figures for all six models |

Scoring and training are separate DAGs so the daily run stays fast (about 40 seconds) and a slow or failed training run can't block it.

### Setup

Prerequisites: Docker Desktop (with WSL 2 on Windows), with at least 4 GB of memory allocated to Docker.

1. Copy `.env.example` to `.env` and fill in `DATABASE_URL`. `AIRFLOW_UID=50000` is already set.
2. Train the models once, so `jobguard_phase1_5/output/models/` exists. Either follow the steps in `jobguard_phase1_5/README.md`, or trigger the `jobguard_train` DAG after step 4.
3. Initialize Airflow (first time only):
   ```bash
   docker compose -f docker-compose.airflow.yaml up airflow-init
   ```
4. Start Airflow:
   ```bash
   docker compose -f docker-compose.airflow.yaml up -d --build
   ```
5. Open <http://localhost:8080> and log in with `airflow` / `airflow`.
6. DAGs start paused. Switch `jobguard_daily` on to start its schedule, or click **Trigger** to run it now.

Airflow uses its own compose file, `docker-compose.airflow.yaml`, and its own image, `airflow.Dockerfile`, which installs `jobguard_phase1_5/requirements.txt` so saved models load with the same library versions. The app's `docker-compose.yml` is separate. Airflow's internal state is stored in a local Postgres container, not in Supabase.

### Useful commands

```bash
# Check that both DAGs load without errors
docker compose -f docker-compose.airflow.yaml exec airflow-scheduler airflow dags list-import-errors
docker compose -f docker-compose.airflow.yaml exec airflow-scheduler airflow dags list

# Run a DAG once from the terminal
docker compose -f docker-compose.airflow.yaml exec airflow-scheduler airflow dags test jobguard_daily

# Stop Airflow (add -v to also delete Airflow's run history)
docker compose -f docker-compose.airflow.yaml down
```

> **Git Bash on Windows:** put `MSYS_NO_PATHCONV=1` in front of any `docker compose ... exec` command that includes a Linux path (for example `/opt/airflow/...`). Otherwise Git Bash rewrites the path to `C:/Program Files/Git/...`.

### Database writes

`db_load` is skipped unless the Airflow Variable `jobguard_allow_db_write` is set to `true` (Admin → Variables). Even when it's enabled, the package's own limits still apply: no upload if the database is at least 300 MiB, a rollback if it reaches 350 MiB after loading, and a cap of 10,000 postings. Database writes should only be enabled with team approval. Automatic writes are currently disabled due to storage limitations on Supabase. All run results are saved locally in `docs/results/airflow/`.


### Reliability

- **Retries:** transient API or network failures are retried automatically (2 retries, 5 minutes apart).
- **Gates:** `validate` and `check_models` stop the run before anything is scored or loaded.
- **Idempotency:** each ingest writes a new timestamped snapshot, and database writes are upserts keyed on `posting_id` and `(posting_id, model)`, so re-running is safe.
- **Logging:** each task logs row counts and reports, which you can see in the Airflow UI.

### Execution evidence

| Screenshot | Shows |
|---|---|
| [Successful daily runs](docs/images/airflow/01-grid_successful_runs.png) | All tasks succeed; `db_load` skipped while writes are off |
| [Ingest log](docs/images/airflow/02_ingest_log.png) | 25 postings collected from each source |
| [Predict log](docs/images/airflow/03_predict_log.png) | 53 postings scored, 0 flagged |
| [Retries](docs/images/airflow/04_check_models_failure.png) | `check_models` tried 3 times, 5 minutes apart |
| [Failure log](docs/images/airflow/05_check_models_failure_log.png) | `FileNotFoundError: No NLP model - run the jobguard_train DAG first` |
| [Failed run](docs/images/airflow/06_grid_failed_run.png) | Tasks after the failure did not run (Upstream Failed) |
| [Daily DAG graph](docs/images/airflow/07_graph_daily.png) | Task dependencies |
| [Missing dependency](docs/images/airflow/08_missing_dependency.png) | First training run failed at `evaluate` until `train_extended` was added |
| [Training run](docs/images/airflow/09_grid_train.png) | Successful `jobguard_train` run |

### Limitations

- Only two public job boards, with 25 postings each per run.
- Public postings have no fraud labels, so their scores show the pipeline working, not model accuracy.
- No automatic retraining or failure alerts.
- LocalExecutor runs everything on one machine, which suits development rather than production.
- Automatic Supabase writes are disabled due to the storage limit. The FastAPI app loads the trained NLP model directly from `jobguard_phase1_5/output/models/`, so predictions don't depend on the database.