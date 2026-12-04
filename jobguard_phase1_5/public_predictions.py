from pathlib import Path
import pandas as pd

from .predict import predict_nlp

DEFAULT_OUTPUT = Path(__file__).parent / "output"


def score_public(out=DEFAULT_OUTPUT):
    # File paths
    output = Path(out)

    data_path = output / "clean/public_jobs.parquet"
    prediction_path = output / "predictions"

    prediction_path.mkdir(parents=True, exist_ok=True)

    # Load newly collected job postings
    jobs = pd.read_parquet(data_path)

    results = []

    print("PUBLIC JOB POSTING PREDICTIONS")
    print("Total postings:", len(jobs))

    # Generate a prediction for each job posting
    for _, row in jobs.iterrows():

        result = {
            "posting_id": row["posting_id"],
            "source": row["source_id"],
            "company": row["company_name"],
            "title": row["title"],
            "source_url": row["source_url"],
            "actual_label": row["fraud_label"],
        }

        try:
            prediction = predict_nlp(row["description"], output)

            result.update(
                {
                    "model": prediction["model"],
                    "fraud_score": prediction["score"],
                    "threshold": prediction["threshold"],
                    "predicted_label": int(prediction["flagged"]),
                    "status": "scored",
                }
            )

        except ValueError:
            result["status"] = "invalid description"

        results.append(result)

    # Convert predictions to a dataframe
    predictions = pd.DataFrame(results)

    # Save prediction results
    predictions.to_csv(prediction_path / "public_job_predictions.csv", index=False)

    # Summarize successful predictions
    scored = predictions[predictions["status"] == "scored"]

    print("\nPREDICTION SUMMARY")
    print("Total postings:", len(predictions))
    print("Successfully scored:", len(scored))
    print("Flagged:", (scored["predicted_label"] == 1).sum())
    print("Not flagged:", (scored["predicted_label"] == 0).sum())

    # Summarize predictions by source
    print("\nPredictions by source:")

    summary = scored.groupby("source").agg(
        total_postings=("posting_id", "count"),
        flagged=("predicted_label", "sum"),
        mean_score=("fraud_score", "mean"),
    )

    print(summary)

    # Show postings with the highest predicted scores
    print("\nTOP 10 HIGHEST FRAUD SCORES")

    top_jobs = scored.sort_values("fraud_score", ascending=False).head(10)

    print(
        top_jobs[["company", "title", "fraud_score", "predicted_label"]].to_string(
            index=False
        )
    )

    print("\nPredictions saved successfully.")
    print("Actual fraud labels remain unknown.")

    return predictions


if __name__ == "__main__":
    score_public()
