import json
import math
import os
from pathlib import Path
from .common import read_json, write_json

SCHEMA = "jobguard_phase15"
HISTORICAL = ("internships", "jobs", "nlp")
MIB = 1024**2
START_MAX = 300 * MIB
END_MAX = 350 * MIB
MAX_POSTINGS = 10000
MAX_PAYLOAD = 8 * MIB
TABLES = {
    "data_sources": (
        "source_id",
        "source_kind",
        "source_uri",
        "input_sha256",
        "loaded_at",
    ),
    "postings": (
        "posting_id",
        "source_id",
        "external_id",
        "title",
        "company_name",
        "location",
        "employment_type",
        "industry",
        "source_url",
        "source_updated_at",
        "ingested_at",
    ),
    "posting_labels": ("posting_id", "fraud_label", "label_source"),
    "posting_text": (
        "posting_id",
        "description",
        "description_clean",
        "description_length",
        "word_count",
    ),
    "company_features": (
        "posting_id",
        "company_size",
        "company_age",
        "linkedin_presence",
        "website_available",
        "domain_age_months",
    ),
    "recruiter_features": (
        "posting_id",
        "recruiter_email_type",
        "recruiter_experience_years",
        "suspicious_email_domain",
        "recruiter_response_time_hours",
        "social_media_presence",
    ),
    "structured_posting_features": (
        "posting_id",
        "posting_date",
        "employment_type",
        "work_mode",
        "stipend",
        "job_description_length",
    ),
    "fraud_features": (
        "posting_id",
        "verification_status",
        "unrealistic_salary_flag",
        "payment_required",
        "registration_fee",
        "grammatical_errors",
        "vague_description_score",
        "urgency_score",
        "keyword_spam_score",
        "fake_certificate_offer",
        "emotional_manipulation_score",
        "phishing_language_score",
        "trust_signal_score",
    ),
}
NUMERIC = (
    set(TABLES["company_features"][2:])
    | set(TABLES["recruiter_features"][2:])
    | {"stipend", "job_description_length"}
    | set(TABLES["fraud_features"][1:])
)


def connect(root):
    from dotenv import load_dotenv
    import psycopg
    from psycopg.conninfo import conninfo_to_dict

    load_dotenv(Path(root) / ".env", override=False)
    dsn = os.getenv("JOBGUARD_SUPABASE_DSN") or os.getenv("DATABASE_URL")
    if not dsn:
        raise RuntimeError(
            "Set JOBGUARD_SUPABASE_DSN or DATABASE_URL in the git-ignored root .env file (see README)."
        )
    try:
        options = conninfo_to_dict(dsn)
        host = options.get("host", "")
        if (
            not (host.endswith(".supabase.co") or host.endswith(".pooler.supabase.com"))
            or "," in host
        ):
            raise ValueError(
                "Use a direct Supabase or shared session-pooler PostgreSQL URI."
            )
        if options.get("port", "5432") != "5432":
            raise ValueError(
                "Use the session pooler (port 5432), not transaction pooler."
            )
        # Prefer certificate-verified TLS. libpq's system CA trust supports the hosted pooler.
        return psycopg.connect(
            dsn,
            sslmode="verify-full",
            sslrootcert=os.getenv("JOBGUARD_SSLROOTCERT", "system"),
            connect_timeout=10,
            application_name="jobguard_phase15",
            options="-c statement_timeout=120000 -c lock_timeout=10000",
        )
    except Exception as exc:
        # Avoid printing credentials embedded in a malformed URI or driver error.
        raise RuntimeError(
            f"Supabase connection failed ({type(exc).__name__}). Check URI, password, network and TLS CA; see README."
        ) from None


def db_bytes(cur):
    cur.execute("SELECT pg_database_size(current_database())")
    return int(cur.fetchone()[0])


def preflight(root):
    with connect(root) as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            cur.execute(
                "SELECT current_database(), current_user, current_setting('server_version'), has_database_privilege(current_database(),'CREATE')"
            )
            db, role, version, create = cur.fetchone()
            size = db_bytes(cur)
            cur.execute(
                "SELECT nspname FROM pg_namespace WHERE nspname = %s", (SCHEMA,)
            )
            exists = cur.fetchone() is not None
            cur.execute(
                "SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema IN ('public', %s) ORDER BY 1,2",
                (SCHEMA,),
            )
            tables = [{"schema": s, "table": t} for s, t in cur.fetchall()]
    return {
        "database": db,
        "server_version": version,
        "database_mib": round(size / MIB, 2),
        "can_create_schema": create,
        "our_schema_exists": exists,
        "under_upload_size_guard": size < START_MAX,
        "tables": tables,
        "billing_note": "Verify the organization is on Free and usage is within limits in the Supabase dashboard. SQL size is not billing usage.",
    }


def select_postings(frame, sample_per_source=1000, public_limit=500):
    """Deterministic, source-specific sample. Historical IDs stable for fixed snapshot."""
    import polars as pl

    if not 1 <= sample_per_source <= 2000 or not 1 <= public_limit <= 500:
        raise ValueError("Historical sample 1–2000 per source; public maximum 500.")
    parts = []
    for sid in HISTORICAL:
        part = frame.filter(pl.col("source_id") == sid).sort("posting_id")
        if part.height > sample_per_source:
            part = part.sample(n=sample_per_source, seed=42).sort("posting_id")
        parts.append(part)
    public = (
        frame.filter(~pl.col("source_id").is_in(HISTORICAL))
        .sort(["ingested_at", "posting_id"], descending=[True, False])
        .head(public_limit)
    )
    parts.append(public)
    return pl.concat(parts).sort("posting_id")


def sanitize(table, row):
    values = []
    for col in TABLES[table]:
        value = row.get(col)
        if isinstance(value, float) and not math.isfinite(value):
            value = None
        if table == "posting_text" and col in ("description", "description_clean"):
            # Historical full descriptions stay local; cloud stores lengths only.
            if row["posting_id"].startswith(("internships:", "jobs:", "nlp:")):
                value = None
            elif value is not None:
                value = str(value)[:4000]
        if value is not None and col in NUMERIC:
            try:
                value = float(value)
                value = value if math.isfinite(value) else None
            except (ValueError, TypeError):
                value = None
        elif isinstance(value, str):
            value = value.replace("\x00", "")
        values.append(value)
    return tuple(values)


def make_public_payload(out, public_limit=500):
    """Daily upload: only newly collected public postings from prepare_public()."""
    import polars as pl
    from .preparation import POST_FIELDS, strings, text_table
    from .common import now

    if not 1 <= public_limit <= 500:
        raise ValueError("Public maximum 500.")
    public = (
        pl.read_parquet(Path(out) / "clean" / "public_jobs.parquet")
        .sort(["ingested_at", "posting_id"], descending=[True, False])
        .head(public_limit)
    )
    posts = strings(public, {**POST_FIELDS, "title": "title"})
    texts = text_table(public)
    sources = [
        {
            "source_id": sid,
            "source_kind": "public_job_board",
            "source_uri": public.filter(pl.col("source_id") == sid)["source_url"][0],
            "input_sha256": None,
            "loaded_at": now(),
        }
        for sid in sorted(public["source_id"].unique().to_list())
    ]
    data = {table: [] for table in TABLES}
    data["data_sources"] = [sanitize("data_sources", r) for r in sources]
    data["postings"] = [sanitize("postings", r) for r in posts.iter_rows(named=True)]
    data["posting_text"] = [
        sanitize("posting_text", r) for r in texts.iter_rows(named=True)
    ]

    ids = [row[0] for row in data["postings"]]
    size = len(json.dumps(data, default=str, allow_nan=False).encode())
    if size > MAX_PAYLOAD:
        raise ValueError("Payload exceeds 8 MiB; lower public_limit.")
    plan = {
        "mode": "public_only",
        "source_file": "clean/public_jobs.parquet",
        "rows": {t: len(v) for t, v in data.items() if v},
        "predictions": len(prediction_rows(out, ids)),
        "payload_mib": round(size / MIB, 3),
        "public_limit": public_limit,
        "note": "Daily upload of newly collected public postings only. Descriptions capped at 4000 characters.",
    }
    return data, plan


def make_payload(out, sample_per_source=1000, public_limit=500, public_only=False):
    if public_only:
        return make_public_payload(out, public_limit)
    import polars as pl

    clean = Path(out) / "clean"
    manifest = read_json(clean / "sources.json")
    selected = select_postings(
        pl.read_parquet(clean / "postings.parquet"), sample_per_source, public_limit
    )
    ids = selected.select("posting_id")
    sources = set(selected["source_id"].to_list())
    data = {
        "data_sources": [
            sanitize("data_sources", r) for r in manifest if r["source_id"] in sources
        ],
        "postings": [sanitize("postings", r) for r in selected.iter_rows(named=True)],
    }
    if len(data["data_sources"]) != len(sources):
        raise ValueError("Source manifest incomplete or duplicated.")
    for table in TABLES:
        if table in data:
            continue
        rows = (
            pl.scan_parquet(clean / f"{table}.parquet")
            .join(ids.lazy(), on="posting_id", how="semi")
            .collect()
        )
        data[table] = [sanitize(table, r) for r in rows.iter_rows(named=True)]
    size = len(json.dumps(data, default=str, allow_nan=False).encode())
    if size > MAX_PAYLOAD:
        raise ValueError(
            "Payload exceeds 8 MiB; lower --sample-per-source or --public-limit."
        )
    plan = {
        "rows": {t: len(v) for t, v in data.items()},
        "payload_mib": round(size / MIB, 3),
        "historical_sample_per_source": sample_per_source,
        "public_limit": public_limit,
        "historical_full_text_uploaded": False,
        "full_training_data": "Local Parquet; unaffected",
        "note": "Historical sample statistics are not full-population SQL results. Public descriptions capped at 4000 characters.",
    }
    return data, plan


def plan_upload(out, sample_per_source=1000, public_limit=500, public_only=False):
    _, plan = make_payload(
        out, sample_per_source, public_limit, public_only=public_only
    )
    write_json(Path(out) / "reports" / "supabase_upload_plan.json", plan)
    return plan


def init_schema(cur):
    cur.execute("SELECT to_regnamespace(%s)", (SCHEMA,))
    if cur.fetchone()[0] is None:
        cur.execute(Path(__file__).with_name("schema.sql").read_text(), prepare=False)
    else:
        cur.execute("SELECT to_regclass(%s)", (SCHEMA + ".package_version",))
        if cur.fetchone()[0] is None:
            raise RuntimeError(
                "Schema already exists but is not managed by this package. No changes made."
            )
        cur.execute(f"SELECT version FROM {SCHEMA}.package_version")
        if cur.fetchall() != [(1,)]:
            raise RuntimeError("Unknown schema version; no changes made.")
        cur.execute(PREDICTIONS_DDL, prepare=False)


def upsert(cur, table, rows):
    if not rows:
        return
    cols = TABLES[table]
    key = cols[0]
    stmt = (
        f'INSERT INTO {SCHEMA}.{table} ({", ".join(cols)}) VALUES ({", ".join(["%s"]*len(cols))}) ON CONFLICT ({key}) DO UPDATE SET '
        + ", ".join(f"{c}=EXCLUDED.{c}" for c in cols[1:])
    )
    cur.executemany(stmt, rows)


PREDICTIONS_DDL = f"""
CREATE TABLE IF NOT EXISTS {SCHEMA}.predictions (
  posting_id   TEXT REFERENCES {SCHEMA}.postings(posting_id),
  model        TEXT NOT NULL,
  fraud_score  DOUBLE PRECISION NOT NULL,
  threshold    DOUBLE PRECISION NOT NULL,
  flagged      BOOLEAN NOT NULL,
  scored_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (posting_id, model)
);
REVOKE ALL ON {SCHEMA}.predictions FROM PUBLIC, anon, authenticated;
"""


def prediction_rows(out, posting_ids):
    import pandas as pd

    path = Path(out) / "predictions" / "public_job_predictions.csv"
    if not path.exists():
        return []
    df = pd.read_csv(path)
    df = df[(df["status"] == "scored") & df["posting_id"].isin(posting_ids)]
    return [
        (
            r.posting_id,
            r.model,
            float(r.fraud_score),
            float(r.threshold),
            bool(r.predicted_label),
        )
        for r in df.itertuples()
    ]


def upsert_predictions(cur, rows):
    if not rows:
        return
    cur.executemany(
        f"INSERT INTO {SCHEMA}.predictions (posting_id, model, fraud_score, threshold, flagged) "
        "VALUES (%s, %s, %s, %s, %s) "
        "ON CONFLICT (posting_id, model) DO UPDATE SET "
        "fraud_score = EXCLUDED.fraud_score, threshold = EXCLUDED.threshold, "
        "flagged = EXCLUDED.flagged, scored_at = now()",
        rows,
    )


def upload(
    root,
    out,
    sample_per_source=1000,
    public_limit=500,
    allow_write=False,
    public_only=False,
):
    if not allow_write:
        raise RuntimeError(
            "No database changes: review upload plan, verify Free plan, then add --allow-write."
        )
    data, plan = make_payload(
        out, sample_per_source, public_limit, public_only=public_only
    )
    with connect(root) as conn:
        with conn.cursor() as cur:
            # Serialize package loads; other team workloads are not locked.
            cur.execute("SELECT pg_advisory_xact_lock(81501261)")
            if db_bytes(cur) >= START_MAX:
                raise RuntimeError(
                    "Database >= 300 MiB; no upload. Review usage with team."
                )
            init_schema(cur)
            cur.execute(f"SELECT source_id,input_sha256 FROM {SCHEMA}.data_sources")
            prior = dict(cur.fetchall())
            for row in data["data_sources"]:
                if row[0] in HISTORICAL and row[0] in prior and prior[row[0]] != row[3]:
                    raise RuntimeError(
                        f"Historical input changed for {row[0]}; refuses to overwrite snapshot IDs. Coordinate version migration with team."
                    )
            cur.execute(f"SELECT count(*) FROM {SCHEMA}.postings")
            old_count = cur.fetchone()[0]
            ids = [row[0] for row in data["postings"]]
            cur.execute(
                f"SELECT count(*) FROM {SCHEMA}.postings WHERE posting_id=ANY(%s)",
                (ids,),
            )
            if old_count + len(ids) - cur.fetchone()[0] > MAX_POSTINGS:
                raise RuntimeError("10,000 cumulative posting cap reached. No upload.")
            for table in TABLES:
                upsert(cur, table, data[table])
            upsert_predictions(cur, prediction_rows(out, ids))
            size = db_bytes(cur)
            if size >= END_MAX:
                raise RuntimeError(
                    "Post-load size >= 350 MiB; transaction rolled back."
                )
            counts = {}
            for table in TABLES:
                cur.execute(f"SELECT count(*) FROM {SCHEMA}.{table}")
                counts[table] = cur.fetchone()[0]
            cur.execute(f"SELECT count(*) FROM {SCHEMA}.predictions")
            counts["predictions"] = cur.fetchone()[0]
    result = {
        **plan,
        "database_mib_after": round(size / MIB, 2),
        "database_table_counts": counts,
        "schema": SCHEMA,
        "committed": True,
    }
    write_json(Path(out) / "reports" / "supabase_upload.json", result)
    return result


def query_database(root, out):
    reports = {}
    with connect(root) as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            for i, sql in enumerate(
                Path(__file__).with_name("queries.sql").read_text().split(";"), 1
            ):
                if not sql.strip():
                    continue
                cur.execute(sql)
                cols = [d.name for d in cur.description]
                reports[f"query_{i}"] = [dict(zip(cols, row)) for row in cur.fetchall()]
    write_json(Path(out) / "reports" / "sql_results.json", reports)
    return reports
