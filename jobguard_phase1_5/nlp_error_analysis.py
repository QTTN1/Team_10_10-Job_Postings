
from pathlib import Path
import pandas as pd

# File paths
output = Path(__file__).parent / "output"

data_path = output / "clean/nlp_training.parquet"
model_path = output / "models/nlp"
reports = output / "reports"

reports.mkdir(parents=True, exist_ok=True)

# Load original cleaned job descriptions
jobs = pd.read_parquet(
    data_path,
    columns=["posting_id", "description_clean"]
)

models = ["tfidf_logistic", "tfidf_mlp"]

for model in models:

    print("\n" + "=" * 60)
    print(model.upper())
    print("=" * 60)

    # Load saved test predictions
    predictions = pd.read_csv(
        model_path / f"{model}_test_predictions.csv"
    )

    # Match predictions with job descriptions
    df = predictions.merge(
        jobs,
        on="posting_id",
        how="left",
        validate="one_to_one"
    )

    if df["description_clean"].isna().any():
        raise ValueError("Some descriptions could not be matched.")

    # False positives: real jobs classified as fake
    false_positives = df[
        (df["fraud_label"] == 0)
        & (df["predicted_label"] == 1)
    ].sort_values("score", ascending=False)

    # False negatives: fake jobs classified as real
    false_negatives = df[
        (df["fraud_label"] == 1)
        & (df["predicted_label"] == 0)
    ].sort_values("score")

    print("False positives:", len(false_positives))
    print("False negatives:", len(false_negatives))

    # Save misclassified postings
    false_positives.to_csv(
        reports / f"{model}_false_positives.csv",
        index=False
    )

    false_negatives.to_csv(
        reports / f"{model}_false_negatives.csv",
        index=False
    )

    # Display examples of model errors
    print("\nFALSE POSITIVE EXAMPLES")

    for _, row in false_positives.head(3).iterrows():

        print(f"\nFraud score: {row['score']:.4f}")
        print(row["description_clean"][:500])

    print("\nFALSE NEGATIVE EXAMPLES")

    for _, row in false_negatives.head(3).iterrows():

        print(f"\nFraud score: {row['score']:.4f}")
        print(row["description_clean"][:500])

print("\nNLP error analysis completed.")
