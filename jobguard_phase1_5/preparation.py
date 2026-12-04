from pathlib import Path
import zipfile, tempfile
import polars as pl
from .common import clean_text, file_sha256, now, write_json
from .ingestion import public_rows

LEGACY = ("company_details", "recruiters", "postings", "fraud_signals")
HISTORICAL = {
    "internships": (
        "fake_internship_detection_dataset.csv",
        "internship_scams.zip",
        "https://www.kaggle.com/datasets/aiexplorer77/internship-scam-detection-dataset",
    ),
    "jobs": (
        "Fake_Job_Posting_Detection_Dataset.csv",
        None,
        "Historical structured job dataset; verify original citation in team documentation",
    ),
    "nlp": (
        "fake_job_postings.csv",
        None,
        "https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction",
    ),
}


def read_input(root, name):
    root = Path(root)
    raw, archive, uri = HISTORICAL[name]
    p = root / "data" / "raw" / raw
    if p.exists():
        df = pl.read_csv(p, infer_schema_length=10000)
        chosen = p
        kind = "raw_csv"
    elif archive and (p := root / "data" / "raw" / archive).exists():
        with zipfile.ZipFile(p) as z, tempfile.TemporaryDirectory() as tmp:
            matches = [n for n in z.namelist() if Path(n).name == raw]
            if len(matches) != 1:
                raise ValueError(f"Expected one {raw} inside {p}")
            target = Path(tmp) / raw
            with z.open(matches[0]) as source, target.open("wb") as dest:
                import shutil

                shutil.copyfileobj(source, dest)
            df = pl.read_csv(target, infer_schema_length=10000)
        chosen = p
        kind = "raw_zip"
    else:
        base = "nlp_job_postings" if name == "nlp" else name
        chosen = root / "data" / "clean" / f"{base}.parquet"
        if not chosen.exists():
            chosen = root / f"{base}.parquet"
        if not chosen.exists():
            raise FileNotFoundError(f"Missing raw or clean input for {name}: {chosen}")
        df = pl.read_parquet(chosen)
        kind = "existing_parquet"
    df = df.rename({c: c.strip().lower() for c in df.columns})
    return df, {
        "source_id": name,
        "source_kind": kind,
        "source_uri": uri,
        "input_sha256": file_sha256(chosen),
        "loaded_at": now(),
        "input_path": str(chosen),
    }


def require(df, cols):
    missing = set(cols) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")


def binary(df, col):
    require(df, [col])
    v = df[col].cast(pl.Float64, strict=False)
    if v.null_count() or not v.is_in([0.0, 1.0]).all():
        raise ValueError(f"{col} contains missing/non-binary values")
    return df.with_columns(pl.col(col).cast(pl.Int8))


def strings(df, mapping):
    return df.select(
        [
            (
                pl.col(v).cast(pl.String, strict=False).alias(k)
                if v in df.columns
                else pl.lit(None, dtype=pl.String).alias(k)
            )
            for k, v in mapping.items()
        ]
    )


POST_FIELDS = {
    "posting_id": "posting_id",
    "source_id": "source_id",
    "external_id": "external_id",
    "title": "job_title",
    "company_name": "company_name",
    "location": "location",
    "employment_type": "employment_type",
    "industry": "industry",
    "source_url": "source_url",
    "source_updated_at": "source_updated_at",
    "ingested_at": "ingested_at",
}
FEATURES = {
    "company_features": [
        "industry",
        "location",
        "company_name",
        "company_size",
        "company_age",
        "linkedin_presence",
        "website_available",
        "domain_age_months",
    ],
    "recruiter_features": [
        "recruiter_experience_years",
        "recruiter_email_type",
        "suspicious_email_domain",
        "recruiter_response_time_hours",
        "social_media_presence",
    ],
    "structured_posting_features": [
        "posting_date",
        "employment_type",
        "work_mode",
        "stipend",
        "job_description_length",
    ],
    "fraud_features": [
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
    ],
}


def tag_structured(df, source, label, loaded_at):
    if "internship_title" in df.columns and "job_title" not in df.columns:
        df = df.rename({"internship_title": "job_title"})

    # Standardize textual fraud labels for the jobs dataset
    if source == "jobs" and df[label].dtype == pl.String:
        df = df.with_columns(
            pl.col(label)
            .str.strip_chars()
            .str.to_lowercase()
            .replace({"real": "0", "fake": "1"})
            .alias(label)
        )

    df = binary(df, label)
    require(df, ["job_title"])
    # No verified source IDs in these two files. IDs identify snapshot row positions.
    # Stable for identical input/order; a changed historical input is a new dataset version.
    df = (
        df.with_row_index("_row")
        .with_columns(
            pl.col("_row").cast(pl.String).alias("external_id"),
            pl.lit(source).alias("source_id"),
            pl.lit(loaded_at).alias("ingested_at"),
        )
        .with_columns(
            pl.concat_str(["source_id", "external_id"], separator=":").alias(
                "posting_id"
            )
        )
        .drop("_row")
    )
    return df


def labels(df, col):
    return df.select(
        "posting_id",
        pl.col(col).cast(pl.Int8).alias("fraud_label"),
        pl.col("source_id").alias("label_source"),
    )


def prepare_nlp(df, loaded_at):
    df = binary(df, "fraudulent")
    require(df, ["job_id", "title", "description"])
    if df["job_id"].null_count() or df["job_id"].n_unique() != df.height:
        raise ValueError("NLP job_id must be unique/non-null")
    df = df.with_columns(
        pl.col("description")
        .map_elements(clean_text, return_dtype=pl.String, skip_nulls=False)
        .alias("description_clean")
    ).filter(pl.col("description_clean").str.len_chars() > 0)
    df = df.with_columns(
        pl.col("description_clean").str.len_chars().alias("description_length"),
        pl.col("description_clean").str.split(" ").list.len().alias("word_count"),
        pl.col("job_id").cast(pl.String).alias("external_id"),
        pl.lit("nlp").alias("source_id"),
        pl.lit(loaded_at).alias("ingested_at"),
    ).with_columns(
        pl.concat_str(["source_id", "external_id"], separator=":").alias("posting_id")
    )
    return df


def text_table(df):
    return df.select(
        "posting_id",
        pl.col("description").cast(pl.String),
        "description_clean",
        pl.col("description_length").cast(pl.Int64),
        pl.col("word_count").cast(pl.Int64),
    )


def audit_legacy(root):
    result = {}
    ids = {}
    for name in LEGACY:
        p = Path(root) / "data" / "clean" / f"{name}.parquet"
        if not p.exists():
            p = Path(root) / f"{name}.parquet"
        if not p.exists():
            result[name] = {"status": "missing"}
            continue
        q = pl.scan_parquet(p)
        schema = q.collect_schema()
        if "posting_id" not in schema:
            raise ValueError(f"{name}: no posting_id")
        summary = (
            q.select(
                pl.len().alias("rows"),
                pl.col("posting_id").n_unique().alias("unique_ids"),
                pl.col("posting_id").null_count().alias("null_ids"),
            )
            .collect()
            .row(0, named=True)
        )
        summary["columns"] = schema.names()
        summary["valid_key"] = (
            summary["rows"] == summary["unique_ids"] and summary["null_ids"] == 0
        )
        result[name] = summary
        ids[name] = q.select("posting_id")
    if "postings" in ids:
        for name, q in ids.items():
            if name != "postings":
                result[name]["unmatched_ids"] = (
                    q.join(ids["postings"], on="posting_id", how="anti")
                    .select(pl.len())
                    .collect()
                    .item()
                )
                result[name]["missing_posting_ids"] = (
                    ids["postings"]
                    .join(q, on="posting_id", how="anti")
                    .select(pl.len())
                    .collect()
                    .item()
                )
    return result


def prepare(root, out):
    root = Path(root)
    out = Path(out)
    dest = out / "clean"
    dest.mkdir(parents=True, exist_ok=True)
    manifests = []
    post = []
    labs = []
    texts = []
    input_quality = {}
    for name, label in [("internships", "is_fake_posting"), ("jobs", "label")]:
        df, meta = read_input(root, name)
        manifests.append(meta)
        input_quality[name] = {
            "rows": df.height,
            "null_counts": df.null_count().row(0, named=True),
            "columns": df.columns,
        }
        df = tag_structured(df, name, label, meta["loaded_at"])
        df.write_parquet(dest / f"{name}_training.parquet")
        post.append(strings(df, POST_FIELDS))
        labs.append(labels(df, label))
        if name == "internships":
            for table, cols in FEATURES.items():
                require(df, cols)
                df.select("posting_id", *cols).write_parquet(dest / f"{table}.parquet")
        del df
    df, meta = read_input(root, "nlp")
    manifests.append(meta)
    input_quality["nlp"] = {
        "rows": df.height,
        "null_counts": df.null_count().row(0, named=True),
        "columns": df.columns,
    }
    df = prepare_nlp(df, meta["loaded_at"])
    df.write_parquet(dest / "nlp_training.parquet")
    post.append(strings(df, {**POST_FIELDS, "title": "title"}))
    labs.append(labels(df, "fraudulent"))
    texts.append(text_table(df))
    del df
    rows = public_rows(out)
    if rows:
        public = pl.DataFrame(rows, infer_schema_length=None).with_columns(
            pl.col("description_clean").str.len_chars().alias("description_length"),
            pl.when(pl.col("description_clean").str.len_chars() > 0)
            .then(pl.col("description_clean").str.split(" ").list.len())
            .otherwise(0)
            .alias("word_count"),
        )
        post.append(strings(public, {**POST_FIELDS, "title": "title"}))
        texts.append(text_table(public))
        public.write_parquet(dest / "public_jobs.parquet")
        for sid in sorted({r["source_id"] for r in rows}):
            example = next(r for r in rows if r["source_id"] == sid)
            manifests.append(
                {
                    "source_id": sid,
                    "source_kind": "public_job_board",
                    "source_uri": example["source_url"],
                    "input_sha256": None,
                    "loaded_at": now(),
                }
            )
    else:
        # Never silently pretend the public ingestion requirement has been met.
        print(
            "WARNING: no public job snapshots. Run ingest on the Mac to complete phase 1."
        )
        (dest / "public_jobs.parquet").unlink(missing_ok=True)
    p = pl.concat(post)
    l = pl.concat(labs)
    t = pl.concat(texts)
    for name, df in [("postings", p), ("posting_labels", l), ("posting_text", t)]:
        if df["posting_id"].null_count() or df["posting_id"].n_unique() != df.height:
            raise ValueError(f"{name}: invalid posting ID")
        if (
            name != "postings"
            and df.select("posting_id")
            .join(p.select("posting_id"), on="posting_id", how="anti")
            .height
        ):
            raise ValueError(f"{name}: orphan IDs")
        df.write_parquet(dest / f"{name}.parquet")
    report = {
        "rows": {
            name: df.height
            for name, df in [
                ("postings", p),
                ("posting_labels", l),
                ("posting_text", t),
            ]
        },
        "public_rows": len(rows),
        "input_quality": input_quality,
        "sources": manifests,
        "legacy_audit": audit_legacy(root),
        "label_counts": l.group_by("label_source", "fraud_label")
        .len()
        .sort("label_source", "fraud_label")
        .to_dicts(),
    }
    write_json(out / "reports" / "quality.json", report)
    write_json(dest / "sources.json", manifests)
    return report


def prepare_public(out):
    out = Path(out)
    dest = out / "clean"
    dest.mkdir(parents=True, exist_ok=True)

    rows = public_rows(out)
    if not rows:
        # Never silently pretend the public ingestion requirement has been met.
        (dest / "public_jobs.parquet").unlink(missing_ok=True)
        raise ValueError("No public job snapshots found - run ingest first.")

    public = pl.DataFrame(rows, infer_schema_length=None).with_columns(
        pl.col("description_clean").str.len_chars().alias("description_length"),
        pl.when(pl.col("description_clean").str.len_chars() > 0)
        .then(pl.col("description_clean").str.split(" ").list.len())
        .otherwise(0)
        .alias("word_count"),
    )

    if (
        public["posting_id"].null_count()
        or public["posting_id"].n_unique() != public.height
    ):
        raise ValueError("public_jobs: invalid posting ID")

    public.write_parquet(dest / "public_jobs.parquet")

    write_json(
        out / "reports" / "public_quality.json",
        {
            "public_rows": public.height,
            "sources": sorted(public["source_id"].unique().to_list()),
            "prepared_at": now(),
        },
    )
    return public.height
