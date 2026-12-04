# Demo guide: FastAPI, React and Supabase

Plain-language notes for explaining the parts of JobGuard in a demo. Not meant to be exhaustive.

## The one-sentence version

A person pastes a job description into a React page; the page sends it to a FastAPI server; the
server runs the models and returns scores, similar past postings and an explanation; the page
shows them as a report.

## Demo order (about 5 minutes)

1. Show the site and paste the example listing.
2. While the waiting screen runs, explain what is happening (the request goes to FastAPI).
3. Show the report: two kinds of information (model scores, then evidence and explanation).
4. Open http://localhost:8000/docs to show FastAPI's automatic documentation.
5. Show `python -m scripts.smoke_test` passing, then the green checks on GitHub.
6. Mention Supabase and what is deliberately not written to it.

## React (the front end)

- **What it is:** a JavaScript library for building pages out of small components. Each
  component is a function that returns what to show and reacts to state changes.
- **Our structure:** `App.jsx` holds the state machine (idle, loading, done, error). Three
  components do the work: `PostingForm` (input), `LoadingStage` (waiting screen), and
  `ResultPanel` (report). `api.js` is the only file that talks to the server.
- **Vite:** the build tool and dev server. In development it also forwards `/assess`,
  `/predict` and `/health` calls to the API, which avoids browser cross-origin (CORS) errors.
- **Why the design choices:** large buttons and high-contrast colors; a "Reduce motion"
  button and respect for the system setting; verdicts show words and an icon, not only color;
  focus moves to the result so keyboard and screen reader users land on it.
- **Demo mode:** unless `VITE_USE_MOCK=false`, the page returns a sample result so the interface
  can be shown without the models. Docker builds set it to false.
- **Tests:** 28 unit tests (`npm test`) cover how server responses are handled, error messages,
  and the structured-input rules (empty fields are never turned into zero).
- **Likely questions:**
  - *Why React and not plain HTML?* The result page changes with the response (two model
    branches, optional evidence), which components handle cleanly. It is also what the proposal
    named.
  - *Where do the scores come from?* The browser never runs a model; it only displays what the
    API returns.

## FastAPI (the back end)

- **What it is:** a Python web framework. Each function decorated with `@app.post(...)` becomes
  an endpoint, and Pydantic classes describe the JSON it accepts.
- **Endpoints (`api/main.py`):**
  - `POST /assess`: the main one. Takes a description and/or a structured record, returns
    `predictions` (nlp and structured scored independently), `evidence`, `explanation`, `warning`.
  - `POST /predict/nlp` and `POST /predict/structured`: one model each.
  - `GET /health`: is the server up. `GET /health/db`: can it reach Supabase.
- **Errors on purpose:** 400 for blank or invalid input, 422 when required fields are missing
  (Pydantic), 503 when model files or the search index are not found.
- **Automatic docs:** `/docs` lists every endpoint and lets you try it. This is a good live demo.
- **`api/app.py`:** imports the same app and also serves the built React site, so one container
  can serve everything. API routes are matched first.
- **Models are loaded from disk** (`jobguard_phase1_5/output/`), mounted read-only in Docker.
  Inference never needs the database.
- **Likely questions:**
  - *Why two prediction branches instead of one score?* They are trained on different datasets
    with different inputs, so their scores are not comparable and are never averaged.
  - *What if the LLM is not running?* The explanation falls back to a plain summary and the
    report labels it as such.

## Supabase (your part)

- **What it is:** hosted PostgreSQL with a web dashboard. We use it only as a database; the
  connection is a standard Postgres connection string.
- **What you set up:** the project and region, the Session pooler connection string (used
  because the direct host is IPv6-only), the git-ignored `.env` with `DATABASE_URL`,
  `.env.example` with names only, `database/connection.py` (one helper that opens a connection),
  `scripts/check_supabase.py` (lists tables and row counts), and the `check-db` Docker service.
- **What is in it:** four historical tables (`postings`, `company_details`, `recruiters`,
  `fraud_signals`), about 1,002,000 rows each, linked by `posting_id`. The links are observed
  matches, not declared foreign keys.
- **Size limit:** the free plan allows 500 MB and the database is over it (about 520 MB measured
  on Dec 3). So automatic writes are **off**; new postings, predictions and models are stored
  locally. A trim script was prepared but needs group approval before anyone runs it (confirm whether it was run before the demo).
- **Where it is used:** read-only analytics and audits, plus the Airflow upload plan. The live
  assessment path does not touch the database, so the demo works even if Supabase is paused.
- **Likely questions:**
  - *Why not store predictions in Supabase?* The size limit; the policy is documented in the
    README.
  - *Why the pooler string?* The direct database host does not work from IPv4-only networks.
  - *Is the password safe?* It is only in `.env`, which is git-ignored and excluded from Docker
    images.
- **Show if asked:** `docker compose run --rm check-db` prints the connection and table counts.

## Docker and CI in one breath

`docker compose up` starts three services: the API, the React dev server, and Ollama (the local
LLM). Model files are mounted from the host because they are generated and git-ignored.
GitHub Actions runs the tests on every push and builds the one-container image.

## Honest limits to say out loud

Scores are model scores, not probabilities; retrieved labels are dataset annotations; text outside
the description (like the title) can shift the score; and the structured model needs all 18 fields.
