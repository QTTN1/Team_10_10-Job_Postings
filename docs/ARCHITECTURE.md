# JobGuard architecture

JobGuard checks a pasted job description (and, optionally, known employer details) and returns
model scores, similar historical postings and a short explanation. Scores are model outputs
against a threshold, not proof of fraud.

## How the pieces fit

```mermaid
flowchart LR
    user([User]) --> site[React site<br/>paste description, optional details]
    site -->|POST /assess| api[FastAPI]
    api --> nlp[NLP model<br/>TF-IDF + logistic regression]
    api --> struct[Extended structured model<br/>only if all 18 fields are given]
    api --> rag[Retrieval index<br/>similar historical postings]
    rag --> llm[Ollama, local LLM<br/>explanation with quote checks]
    api -->|scores, evidence, explanation| site

    airflow[Airflow DAGs] -->|ingest public postings| files[(Local files<br/>Parquet and model artifacts)]
    files -.->|train| nlp
    files -.->|build index| rag
    db[(Supabase Postgres<br/>historical tables, read-only)] -.->|analytics and audits| files
```

Solid lines happen when a user submits a listing. Dotted lines are offline work.

## Components

| Part | What it does | Where |
| --- | --- | --- |
| React site | Form, waiting screen, result report (Vite, plain CSS, accessible by design) | `frontend/` |
| FastAPI | `/assess`, `/predict/nlp`, `/predict/structured`, `/health`, `/health/db` | `api/main.py` |
| One-container server | Serves the built site and the API on one address | `api/app.py` |
| Models and retrieval | Training, prediction, search index, explanation | `jobguard_phase1_5/` |
| Airflow | Daily public-posting ingestion and manual training DAG | `dags/`, `docker-compose.airflow.yaml` |
| Supabase | Hosted Postgres with the four historical tables; read-only in the app | `database/`, `scripts/check_supabase.py` |
| Docker | `Dockerfile` (3 stages) and `docker-compose.yml` (api, frontend, ollama) | repo root |
| CI | Frontend tests and build, Python tests, Docker build and health check | `.github/workflows/ci.yml` |

## Running it

| Goal | Command |
| --- | --- |
| Full app (needs the model bundle in `jobguard_phase1_5/output/`) | `docker compose up -d ollama`, `docker compose exec ollama ollama pull qwen2.5:3b`, `docker compose up --build -d`, open http://localhost:3000 |
| Check a running stack end to end | `python -m scripts.smoke_test` |
| Check the Supabase connection | `docker compose run --rm check-db` |
| Frontend only, with sample results | `cd frontend`, `npm ci`, `npm run dev` (demo mode is on unless `VITE_USE_MOCK=false`) |
| Frontend tests / Python tests | `cd frontend && npm test` / `python -m pytest tests` |

The `Dockerfile` has three stages: `frontend-build` compiles the site, `api` is the API alone (used
by compose), and `web` adds the built site to the API so one container serves everything. The
`web` image does not contain model files, so on its own it passes health checks but cannot predict.

## Undercurrents of data engineering

**Security.** Secrets live in a git-ignored `.env`; `.env.example` lists names only. `.dockerignore`
keeps `.env`, `.git`, local data and model files out of images. Only the API talks to the
database, so the browser never sees credentials. Inference needs no database connection. The
Supabase connection uses the session pooler string.

**Data management.** Historical data sits in four Supabase tables (about 1 million rows each).
The shared database is over the free plan's size guard, so automatic writes are disabled and new
postings, predictions and models are stored locally instead. Public postings have unknown labels
and are never used as training examples.

**DataOps.** GitHub Actions runs on every push and pull request: frontend tests and build, Python
tests, and a Docker build that starts the container and checks `/health` and the page. A smoke
test script checks a running stack end to end.

**Data architecture.** Hosted Postgres for historical data, Parquet files for preparation and
training, joblib artifacts for models, and a NumPy vector index for retrieval. The API is
stateless and reads artifacts from a read-only mount.

**Orchestration.** Airflow runs a daily DAG (ingest, prepare, validate, predict, gated database
load) and a manually triggered training DAG that writes the model artifacts.

**Software engineering.** Pydantic validates API input, errors return clear status codes (400
invalid input, 503 missing artifacts), the frontend has unit tests for response handling, and
the site is built for accessibility: contrast-checked colors, keyboard focus handling, a
reduce-motion control, and verdicts that never rely on color alone.

## Known limits

- Scores are model scores, not calibrated probabilities.
- Retrieved historical labels are dataset annotations, not facts about the submitted employer.
- Extra text around the description (title, company name, header) can shift the NLP score.
- The structured model needs all 18 fields; otherwise only the text model scores the listing.
- The explanation falls back to a plain summary when the local LLM is unavailable or fails its
  quote checks. The report says which mode was used.
