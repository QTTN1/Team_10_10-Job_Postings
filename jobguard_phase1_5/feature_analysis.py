
from pathlib import Path
import polars as pl

# Load the prepared structured dataset
path = Path(__file__).parent / "output/clean/internships_training.parquet"
df = pl.read_parquet(path)

target = "is_fake_posting"

features = [
    "payment_required",
    "registration_fee",
    "grammatical_errors",
    "verification_status",
    "unrealistic_salary_flag",
    "urgency_score",
    "phishing_language_score",
    "trust_signal_score",
    "fraud_score"
]

print("STRUCTURED FEATURE ANALYSIS")
print("Total records:", df.height)

# Compare feature averages for real and fake postings
print("\nFeature averages by fraud label:")

summary = (
    df.group_by(target)
    .agg([pl.col(col).mean() for col in features])
    .sort(target)
)

print(summary.transpose(
    include_header=True,
    column_names=["Real", "Fake"]
))

# Calculate correlations with the target
print("\nCorrelation with fraud label:")

for feature in features:
    correlation = df.select(
        pl.corr(feature, target)
    ).item()

    print(f"{feature:30s}: {correlation:.4f}")

# Investigate the relationship between fraud score and labels
print("\nFraud score distribution by label:")

score_summary = (
    df.group_by(target)
    .agg(
        pl.col("fraud_score").min().alias("min"),
        pl.col("fraud_score").mean().alias("mean"),
        pl.col("fraud_score").median().alias("median"),
        pl.col("fraud_score").max().alias("max")
    )
    .sort(target)
)

print(score_summary)

# Check whether each binary feature is associated with fraud
binary_features = [
    "payment_required",
    "verification_status",
    "unrealistic_salary_flag"
]

for feature in binary_features:

    print(f"\nFraud rate by {feature}:")

    result = (
        df.group_by(feature)
        .agg(
            pl.len().alias("records"),
            pl.col(target).mean().alias("fraud_rate")
        )
        .sort(feature)
    )

    print(result)
