"""Print what the structured form fields look like in the internship dataset.

Used to build sensible dropdowns and ranges. Read-only. Run from the repo root (Git Bash):

    MSYS_NO_PATHCONV=1 docker compose run --rm --no-deps -T -v "$(pwd)/data:/app/data:ro" api python - < scripts/field_values.py
"""
import polars as pl

df = pl.read_parquet("data/clean/internships.parquet")
print(f"rows: {df.height:,}\n")

CATEGORICAL = ["employment_type", "work_mode", "industry", "company_size", "recruiter_email_type"]
NUMERIC = ["registration_fee", "grammatical_errors", "job_description_length", "stipend", "company_age",
           "domain_age_months", "recruiter_experience_years", "recruiter_response_time_hours"]
BINARY = ["payment_required", "verification_status", "website_available", "linkedin_presence",
          "social_media_presence"]
LABEL = "is_fake_posting"

for col in CATEGORICAL:
    if col not in df.columns:
        print(f"[{col}] not in dataset\n")
        continue
    print(f"[{col}] distinct={df[col].n_unique()}, missing={df[col].null_count():,}")
    for value, n in df[col].value_counts(sort=True).head(15).iter_rows():
        print(f"   {value!r}: {n:,}")
    print()

for col in NUMERIC:
    if col not in df.columns:
        print(f"[{col}] not in dataset\n")
        continue
    s = df[col].cast(pl.Float64, strict=False)
    q = [s.quantile(p) for p in (0.0, 0.25, 0.5, 0.75, 0.95, 1.0)]
    print(f"[{col}] missing={s.null_count():,} distinct={s.n_unique()}")
    print("   min/25%/median/75%/95%/max: " + " / ".join("-" if v is None else f"{v:g}" for v in q))
    if s.n_unique() <= 12:
        print("   values: " + ", ".join(f"{v:g}: {n:,}" for v, n in s.drop_nulls().value_counts(sort=True).sort(col).iter_rows()))
    print()

for col in BINARY:
    if col not in df.columns:
        print(f"[{col}] not in dataset\n")
        continue
    line = f"[{col}] values: " + ", ".join(f"{v}: {n:,}" for v, n in df[col].value_counts(sort=True).iter_rows())
    print(line)
    if LABEL in df.columns:
        rates = (df.group_by(col).agg(pl.col(LABEL).cast(pl.Float64, strict=False).mean().alias("fake_rate"))
                   .sort(col).iter_rows())
        print("   share labelled fake by value: " + ", ".join(f"{v}: {r:.1%}" for v, r in rates if r is not None))
    print()
