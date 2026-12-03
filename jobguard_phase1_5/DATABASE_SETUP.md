# Database and storage setup

Run from the repository root in the existing virtual environment. The shared Supabase database is read-only for this workflow; no new cloud schema or uploads are required.

## Connection

Confirm `git check-ignore .env` returns `.env`. In that file set the authorized Session pooler URI (port 5432) using `DATABASE_URL` or `JOBGUARD_SUPABASE_DSN` (the latter takes precedence). Replace the password placeholder without brackets and URL-encode special characters. Download the trusted SSL CA certificate from the Supabase dashboard and set `JOBGUARD_SSLROOTCERT` to its absolute local path. Do not commit credentials or disable TLS verification. Do not reset the shared password.

```bash
python -m jobguard_phase1_5 db-check
python -m jobguard_phase1_5.database_review local
python -m pytest -q jobguard_phase1_5/tests jobguard_phase1_5/db_tests
```

The local review reads public_jobs.parquet and public_job_predictions.csv and writes output/reports/local_storage_review.json. The optional live audit (`python -m jobguard_phase1_5.database_review live`) reads the existing public tables; its combined query may time out. In that case execute the individual checks in sql/live_database_review.sql separately in read-only transactions. Existing analytical_queries.sql, database_audit.sql and schema_validation.sql are retained. Do not run `database --allow-write` while capacity is unresolved.

## Reproduce local schema tests

Use a fresh isolated container, not the shared database. The password below is a disposable local test password.

```bash
docker run -d --name jobguard-db-test -e POSTGRES_PASSWORD=local_test_password -e POSTGRES_DB=jobguard_test postgres:17
docker exec jobguard-db-test pg_isready -U postgres -d jobguard_test
```

Wait until ready, then run:

```bash
docker exec jobguard-db-test psql -U postgres -d jobguard_test -v ON_ERROR_STOP=1 -c "CREATE ROLE anon; CREATE ROLE authenticated;"
docker exec -i jobguard-db-test psql -U postgres -d jobguard_test -v ON_ERROR_STOP=1 < jobguard_phase1_5/schema.sql
docker exec -i jobguard-db-test psql -U postgres -d jobguard_test -v ON_ERROR_STOP=1 < jobguard_phase1_5/sql/local_constraint_tests.sql
docker rm -f -v jobguard-db-test
```

## Airflow integration contract

Daily ingestion, public-only preparation and NLP scoring should use local JSON, Parquet and CSV outputs. Validate matching IDs after scoring. Cloud writes stay disabled; optional read-only audit must not block local prediction. Manual training supports both pipelines, including the extended structured model. Coordinate shared artifact paths, avoid overlapping writers and retain source snapshots. The public-only upload path and proposed predictions table on the Airflow branch require integration tests before any future deployment. No verified live upload is claimed.
