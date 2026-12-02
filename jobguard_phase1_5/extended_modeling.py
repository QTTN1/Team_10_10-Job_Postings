
from pathlib import Path
import pandas as pd
import polars as pl
import numpy as np

from . import modeling
from .common import write_json


# File paths
output = Path(__file__).parent / "output"
data_path = output / "clean/internships_training.parquet"
baseline_path = output / "models/structured/splits.csv"

experiment_path = output / "experiments/extended"

# Additional features for this experiment
extra_features = [
    "payment_required",
    "registration_fee",
    "grammatical_errors",
    "verification_status"
]


def main():

    # Reproduce the original sample
    df = pl.read_parquet(data_path)

    df = df.sample(
        n=100000,
        seed=modeling.SEED,
        shuffle=True
    ).to_pandas()

    y = df["is_fake_posting"].to_numpy(dtype=int)

    # Keep the original duplicate groups
    baseline_features = modeling.structured_input(df)

    groups = pd.util.hash_pandas_object(
        baseline_features,
        index=False
    ).astype(str).to_numpy()

    # Reproduce and verify the original data splits
    train, val, test = modeling.group_splits(y, groups)

    new_splits = pd.DataFrame({
        "posting_id": df["posting_id"],
        "split": ""
    })

    new_splits.loc[train, "split"] = "train"
    new_splits.loc[val, "split"] = "validation"
    new_splits.loc[test, "split"] = "test"

    original_splits = pd.read_csv(baseline_path)

    comparison = original_splits.merge(
        new_splits,
        on="posting_id",
        suffixes=("_original", "_new"),
        validate="one_to_one"
    )

    if len(comparison) != len(original_splits):
        raise ValueError("The sampled records do not match.")

    if not (
        comparison["split_original"]
        == comparison["split_new"]
    ).all():
        raise ValueError("The data splits do not match.")

    print("Original data splits verified.")

    # Extend the numeric feature list for this experiment only
    modeling.NUM = modeling.NUM + extra_features

    x = modeling.structured_input(df)

    print("\nEXTENDED STRUCTURED MODELING")
    print("Records:", len(df))
    print("Total features:", len(x.columns))
    print("Additional features:", extra_features)

    # Train the same two model architectures
    models = modeling.structured_models()

    report = modeling.evaluate_models(
        branch="structured",
        x=x,
        y=y,
        groups=groups,
        ids=df["posting_id"].to_numpy(),
        models=models,
        out=experiment_path
    )

    # Document this experiment
    report["experiment"] = "Extended structured features"
    report["sample_rows"] = len(df)
    report["features"] = modeling.NUM + modeling.CAT
    report["additional_features"] = extra_features
    report["excluded"] = [
        "fraud_score",
        "trust_signal_score",
        "unrealistic_salary_flag"
    ]

    report["limitation"] = (
        "Exploratory experiment. Feature and label generation "
        "have not been independently verified."
    )

    write_json(
        experiment_path / "models/structured/metrics.json",
        report
    )

    print("\nSelected model:", report["selected_model"])

    # Compare the models
    for name, result in report["models"].items():

        print(f"\n{name.upper()}")

        for metric in [
            "precision",
            "recall",
            "f1",
            "roc_auc",
            "average_precision",
            "accuracy"
        ]:
            value = result["test"][metric]
            print(f"{metric}: {value:.4f}")


if __name__ == "__main__":
    main()
