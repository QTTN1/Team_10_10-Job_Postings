


import pandas as pd

# Project data directory
DATA_DIR = "data/clean"

files = [
    "internships",
    "postings",
    "company_details",
    "recruiters",
    "fraud_signals",
]


def inspect_dataset(name):
    """Inspect the structure and quality of a Parquet dataset."""

    path = f"{DATA_DIR}/{name}.parquet"
    df = pd.read_parquet(path)

    print("\n" + "=" * 60)
    print(f"DATASET: {name.upper()}")
    print("=" * 60)

    print("Shape:", df.shape)

    print("\nColumn data types:")
    print(df.dtypes.to_string())

    print("\nTotal missing values:", df.isna().sum().sum())

    if "posting_id" in df.columns:
        print("\nUnique posting IDs:", df["posting_id"].nunique())
        print("Duplicate posting IDs:", df["posting_id"].duplicated().sum())

    return df


def inspect_internship_target(df):
    """Inspect the target variable and potential leakage."""

    print("\n" + "=" * 60)
    print("INTERNSHIP TARGET ANALYSIS")
    print("=" * 60)

    print("\nFake vs. real postings:")
    print(df["is_fake_posting"].value_counts(dropna=False))

    print("\nTarget percentages:")
    print(
        (df["is_fake_posting"].value_counts(normalize=True, dropna=False) * 100)
        .round(2)
    )

    print("\nFraud score by target:")
    print(df.groupby("is_fake_posting")["fraud_score"].describe())

    print("\nSample recruiter and verification values:")
    columns = [
        "recruiter_email_type",
        "suspicious_email_domain",
        "verification_status",
    ]

    print(df[columns].head(10).to_string(index=False))


def main():
    datasets = {}

    # Inspect all datasets
    for name in files:
        datasets[name] = inspect_dataset(name)

    # Inspect internship classification target
    inspect_internship_target(datasets["internships"])


if __name__ == "__main__":
    main()
