"""Read-only database review and validation of existing local storage."""
import argparse
import json
import math
from pathlib import Path
from .common import file_sha256, now, write_json

TABLES = {"postings", "company_details", "recruiters", "fraud_signals"}
SQL = Path(__file__).parent / "sql" / "live_database_review.sql"
DEFAULT_OUT = Path(__file__).parent / "output"


def check_integrity(report):
    """Separate observed data integrity from database-enforced constraints."""
    keys = report["key_checks"]
    relations = report["relationship_checks"]
    complete = (
        len(keys) == 4 and {r["table_name"] for r in keys} == TABLES
        and len(relations) == 3
        and {r["child_table"] for r in relations} == TABLES - {"postings"}
    )
    return {
        "all_four_tables_checked": complete,
        "unique_nonnull_ids": complete and all(
            r["null_ids"] == 0 and r["duplicate_nonnull_rows"] == 0 for r in keys
        ),
        "complete_one_to_one_coverage": complete and all(
            r["null_ids"] == 0 and r["duplicate_nonnull_rows"] == 0 and r["rows"] > 0
            for r in keys
        ) and all(r["orphan_child_rows"] == 0 and r["parent_rows_without_child"] == 0
                  for r in relations),
        "declared_primary_keys": [r for r in report["constraints"] if r["constraint_type"] == "p"],
        "declared_foreign_keys": [r for r in report["constraints"] if r["constraint_type"] == "f"],
    }


def review_database(root, out, connector=None):
    # Reuse the team's existing secure DSN/TLS helper. No new secret handling.
    if connector is None:
        from .supabase_storage import connect
        connector = connect
    with connector(root) as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            # Explicitly check read-only status before running the full audit.
            cur.execute("SHOW transaction_read_only")
            if cur.fetchone()[0] != "on":
                raise RuntimeError("Read-only transaction was not established")
            cur.execute(SQL.read_text(encoding="utf-8"))
            report = cur.fetchone()[0]
    report["integrity_summary"] = check_integrity(report)
    report["storage_decision"] = "No cloud writes; use existing local storage. Check dashboard quota separately."
    write_json(Path(out) / "reports" / "live_database_review.json", report)
    return report


def validate_prediction_rows(postings, predictions):
    """Check latest-batch coverage without equating predictions to true labels."""
    if not postings or not predictions:
        raise ValueError("Expected nonempty public postings and predictions")
    ids = [r["posting_id"] for r in postings]
    pred_ids = [r["posting_id"] for r in predictions]
    if any(not isinstance(i, str) or not i.strip() for i in ids + pred_ids):
        raise ValueError("Missing or invalid posting_id")
    if len(set(ids)) != len(ids) or len(set(pred_ids)) != len(pred_ids):
        raise ValueError("Duplicate posting_id in latest batch")
    if set(ids) != set(pred_ids):
        raise ValueError("Prediction IDs do not match public postings; rerun existing public_predictions module")
    sources = {r["posting_id"]: r["source_id"] for r in postings}
    if any(r.get("fraud_label") is not None for r in postings):
        raise ValueError("Public postings must retain unknown labels in this batch")
    for row in predictions:
        if row.get("source_id") is not None and row["source_id"] != sources[row["posting_id"]]:
            raise ValueError("Prediction source mismatch")
        score = float(row.get("fraud_score", row.get("score")))
        if not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError("Invalid model score")
        if row.get("threshold") is not None:
            threshold = float(row["threshold"])
            if not math.isfinite(threshold) or not 0 <= threshold <= 1:
                raise ValueError("Invalid decision threshold")
            flag = row.get("flagged", row.get("predicted_label"))
            if flag is not None:
                value = str(flag).lower()
                if value not in {"true", "false", "1", "0"}:
                    raise ValueError("Invalid prediction flag")
                if (value in {"true", "1"}) != (score >= threshold):
                    raise ValueError("Prediction flag disagrees with threshold")
    return {"public_rows": len(ids), "prediction_rows": len(pred_ids),
            "all_ids_match": True, "public_labels": "unknown", "sources": sorted(set(sources.values()))}


def review_local(out):
    import polars as pl
    out = Path(out)
    jobs = out / "clean" / "public_jobs.parquet"
    pred = out / "predictions" / "public_job_predictions.csv"
    # Read existing files, do not create another copy of the dataset.
    public_rows = pl.read_parquet(jobs).select("posting_id", "source_id", "fraud_label").to_dicts()
    predictions = pl.read_csv(pred).to_dicts()
    report = validate_prediction_rows(public_rows, predictions)
    report.update({"checked_at": now(), "storage": "local Parquet + CSV",
                   "artifacts": [{"path": str(p.relative_to(out)), "sha256": file_sha256(p),
                                  "bytes": p.stat().st_size} for p in (jobs, pred)],
                   "limitation": "Checks ID coverage, not prediction accuracy or matching content/model versions."})
    write_json(out / "reports" / "local_storage_review.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["live", "local"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    if args.mode == "live":
        report = review_database(args.root, args.out)
    else:
        report = review_local(args.out)
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
