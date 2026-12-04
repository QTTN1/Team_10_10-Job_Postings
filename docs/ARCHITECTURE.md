# JobGuard architecture

> How the pieces fit

```mermaid
flowchart LR
    user([User]) --> site[React site<br/>paste a job description]
    site -->|POST /predict/nlp| api[FastAPI]
    api --> model[NLP model<br/>joblib artifact]
    model --> api
    api -->|score, threshold, flag, warning| site

    subgraph Docker["One container (Dockerfile, stage web)"]
        site
        api
        model
    end

    airflow[Airflow DAGs<br/>Laura] -->|ingest + clean| db[(Supabase Postgres)]
    db -.->|training data| train[Model training<br/>Masoma, Ciera]
    train -.->|saves model files| model
    rag[RAG / similar postings<br/>TODO] -.-> api
    db -.-> rag
```

Solid lines run when a user checks a listing. Dotted lines happen offline or are still planned.

## Running it

| Goal                                           | Command                                                                                                   |
| ---------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| Whole site and API in one container            | `docker build -t jobguard .` then `docker run --rm -p 8000:8000 jobguard`, open http://localhost:8000 |
| Local development (API and hot-reloading site) | `docker compose up --build`, open http://localhost:3000                                                 |
| Check the Supabase connection                  | `docker compose run --rm check-db`                                                                      |
| Real model instead of sample results           | build with `--build-arg VITE_USE_MOCK=false` (needs the model files, **TODO**)                    |

The Dockerfile has three stages: `frontend-build` compiles the React site, `api` is the API alone
(used by `docker compose`), and `web` adds the built site so a host needs only one service.
`api/app.py` mounts the built site after the API routes, so `/predict/*` and `/health*` always win.

## Undercurrents of data engineering

**Security.** Secrets live in a git-ignored `.env`; `.env.example` shows the variable names only.
`.dockerignore` keeps `.env`, `.git` and local data out of the image. The database uses
Supabase's session pooler connection string. The browser never sees database credentials, since
only the API talks to the database.

**Data management.** Ingested postings are cleaned and stored in Supabase Postgres (Laura's
pipeline). The free plan's 500 MB limit forced a decision to keep a hash-based sample of the
tables rather than pay for storage. **TODO:** state the final row counts after the trim, if it is run.

**DataOps.** GitHub Actions runs the frontend tests and build, the API test, and a Docker build
with a health check on every push and pull request. Work happens on branches and merges through
pull requests.

**Data architecture.** Hosted Postgres (no database container), a stateless API, and model
files loaded from disk at request time. The prediction path does not depend on the database,
so the demo works even if Supabase is paused.

**Orchestration.** Airflow DAGs handle ingestion (Laura). **TODO:** describe the DAG schedule and
how it connects to `docker-compose` once the compose include is added.

**Software engineering.** The frontend has unit tests for the response normalizer
(`node --test`); the API has a smoke test (`pytest tests`). The frontend is accessible by design:
contrast-checked palette, keyboard focus handling, a reduce-motion control, and verdicts that do
not rely on color alone.

## Known limits

- Scores are model scores against a threshold, not calibrated probabilities.
- Extra text around the description (title, company name, page header) can change the score
  noticeably, so the site asks users to paste only the description.
- The structured-fields model is not part of the main flow.
