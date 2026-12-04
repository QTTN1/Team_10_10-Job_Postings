from datetime import datetime, timedelta
from pathlib import Path
import logging, os

from airflow.sdk import (
    dag,
    task,
    Variable,
)  # Airflow 3 (2.x: airflow.decorators / airflow.models)
from airflow.sdk.exceptions import AirflowSkipException

log = logging.getLogger(__name__)
ROOT = Path(os.environ["JOBGUARD_ROOT"])
OUT = ROOT / "jobguard_phase1_5" / "output"


@dag(
    dag_id="jobguard_daily",
    schedule="@daily",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["jobguard"],
)
def jobguard_daily():

    @task
    def ingest():
        from jobguard_phase1_5.ingestion import collect

        report = collect(OUT, limit=25)  # raises if a source fails -> retry
        log.info("Ingested: %s", report["success"])

    @task
    def prepare_public():
        from jobguard_phase1_5.preparation import prepare_public

        n = prepare_public(OUT)
        log.info("Prepared %d public postings", n)

    @task
    def check_models():
        if not (OUT / "models" / "nlp" / "metrics.json").exists():
            raise FileNotFoundError("No NLP model - run the jobguard_train DAG first")

    @task
    def predict():
        from jobguard_phase1_5.public_predictions import score_public

        df = score_public(OUT)
        log.info(
            "Scored %d, flagged %d",
            (df.status == "scored").sum(),
            df.predicted_label.sum(),
        )

    @task
    def db_plan():
        from jobguard_phase1_5.supabase_storage import plan_upload

        log.info("Upload plan: %s", plan_upload(OUT, public_only=True))

    @task
    def db_load():
        if Variable.get("jobguard_allow_db_write", default="false") != "true":
            raise AirflowSkipException(
                "DB writes disabled (set Variable jobguard_allow_db_write=true)"
            )
        from jobguard_phase1_5.supabase_storage import upload

        log.info("Upload: %s", upload(ROOT, OUT, allow_write=True, public_only=True))

    @task
    def validate():
        import json
        import polars as pl

        df = pl.read_parquet(OUT / "clean" / "public_jobs.parquet")
        sources = {
            s["source_id"]
            for s in json.loads(
                (ROOT / "jobguard_phase1_5" / "sources.json").read_text()
            )
        }

        problems = []
        if df.height == 0:
            problems.append("no rows")
        missing = {"posting_id", "source_id", "title", "description_clean"} - set(
            df.columns
        )
        if missing:
            problems.append(f"missing columns: {sorted(missing)}")
        else:
            empty_share = (
                df["description_clean"].fill_null("").str.len_chars() == 0
            ).mean()
            if empty_share > 0.10:
                problems.append(f"{empty_share:.0%} empty descriptions")
            unknown = set(df["source_id"].unique()) - sources
            if unknown:
                problems.append(f"unknown sources: {sorted(unknown)}")

        if problems:
            raise ValueError("Validation failed: " + "; ".join(problems))
        log.info(
            "Validation passed: %d rows from %s",
            df.height,
            sorted(df["source_id"].unique()),
        )

    i, p, v, m, s = ingest(), prepare_public(), validate(), check_models(), predict()
    i >> p >> v >> s
    m >> s
    s >> db_plan() >> db_load()


jobguard_daily()
