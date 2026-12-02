# JobGuard — Current Database Architecture

## Supabase PostgreSQL

The existing database contains four structured tables
with intended logical relationships through posting_id.

## Entity Relationship Diagram

```mermaid
erDiagram
    POSTINGS ||--o| COMPANY_DETAILS : logical_relationship
    POSTINGS ||--o| RECRUITERS : logical_relationship
    POSTINGS ||--o| FRAUD_SIGNALS : logical_relationship

    POSTINGS {
        string posting_id
    }

    COMPANY_DETAILS {
        string posting_id
        string industry
        string company_name
    }

    RECRUITERS {
        string posting_id
        string recruiter_email_type
    }

    FRAUD_SIGNALS {
        string posting_id
    }
```

## Data Integrity

- Relationships are logical, not database-enforced.
- No primary, foreign or unique constraints were found.
- Cardinalities and field types require verification.
- Validation queries are in sql/schema_validation.sql.

## Hybrid Storage Architecture

### Supabase

- Company details
- Recruiter details
- Posting details
- Fraud signals
- SQL analysis

### Local Parquet

- Structured training datasets
- NLP training dataset
- Fraud classification labels
- Newly collected public postings
- Transformed datasets

## Storage Efficiency

Existing Supabase tables are reused to avoid duplication.

Additional uploads are deferred because the database
exceeds its free storage allowance.

Structured and NLP datasets remain independent because
they do not share verified common identifiers.
