# JobGuard database and storage ERD

## Live Supabase schema — observed relationships, not enforced

```mermaid
erDiagram
    POSTINGS ||--|| COMPANY_DETAILS : "observed posting_id"
    POSTINGS ||--|| RECRUITERS : "observed posting_id"
    POSTINGS ||--|| FRAUD_SIGNALS : "observed posting_id"
    POSTINGS {
        bigint posting_id "nullable candidate key"
        string employment_type
    }
    COMPANY_DETAILS {
        bigint posting_id "nullable logical reference"
        string industry
    }
    RECRUITERS {
        bigint posting_id "nullable logical reference"
    }
    FRAUD_SIGNALS {
        bigint posting_id "nullable logical reference"
        number payment_required
    }
```

Selected fields only. Observed zero nulls, duplicates, orphans and missing children support one-to-one coverage; no declared PK/FK/unique constraints were returned. These are not guaranteed future cardinalities. No schema migration was performed.

## Local storage — both pipelines

```mermaid
erDiagram
    LOCAL_POSTINGS ||--o| POSTING_TEXT : posting_id
    LOCAL_POSTINGS ||--o| POSTING_LABELS : posting_id
    LOCAL_POSTINGS ||--o| COMPANY_FEATURES : posting_id
    LOCAL_POSTINGS ||--o| RECRUITER_FEATURES : posting_id
    LOCAL_POSTINGS ||--o| STRUCTURED_POSTING_FEATURES : posting_id
    LOCAL_POSTINGS ||--o| FRAUD_FEATURES : posting_id
    PUBLIC_JOBS ||--o| PUBLIC_PREDICTIONS : "latest batch"
    PUBLIC_PREDICTIONS {
        string posting_id
        string model
        float fraud_score
        float threshold
        int predicted_label
        string status
    }
```

Logical file relationships, not database constraints. Canonical metadata, text, labels and feature tables are Parquet files under output/clean. Public_jobs.parquet is a public-source subset; the daily incremental workflow may update it separately. Public predictions are stored in output/predictions/public_job_predictions.csv. Structured and NLP training datasets are internships_training.parquet and nlp_training.parquet; model artifacts are stored separately. RAG vector storage is planned, not deployed. Do not join legacy bigint IDs to source-qualified IDs by row order.

## Proposed schema — locally tested, not cloud-deployed

```mermaid
erDiagram
    DATA_SOURCES ||--o{ POSTINGS : source_id
    POSTINGS ||--o| POSTING_LABELS : posting_id
    POSTINGS ||--o| POSTING_TEXT : posting_id
    POSTINGS ||--o| COMPANY_FEATURES : posting_id
    POSTINGS ||--o| RECRUITER_FEATURES : posting_id
    POSTINGS ||--o| STRUCTURED_POSTING_FEATURES : posting_id
    POSTINGS ||--o| FRAUD_FEATURES : posting_id
    DATA_SOURCES {
        string source_id PK
    }
    POSTINGS {
        string posting_id PK
        string source_id FK
        string external_id
    }
    POSTING_LABELS {
        string posting_id PK, FK
        int fraud_label
    }
```

The existing schema.sql defines enforced keys and a binary label check; local PostgreSQL tests passed. The proposed Airflow predictions table would add a one-to-many relationship from postings to predictions keyed by posting_id and model. It is not part of the tested current branch schema and is not deployed. The cloud upload guard remains closed.
