
import pandas as pd

# Load the new job postings dataset
file_path = "data/raw/fake_job_postings.csv"
df = pd.read_csv(file_path)

# 1. Dataset dimensions
print("\n========== DATASET OVERVIEW ==========")
print("Number of rows:", df.shape[0])
print("Number of columns:", df.shape[1])

# 2. Column names and data types
print("\n========== COLUMN DATA TYPES ==========")
print(df.dtypes)

# 3. Missing values
print("\n========== MISSING VALUES ==========")
print(df.isnull().sum())

# 4. Fraud label distribution
print("\n========== FRAUD LABEL DISTRIBUTION ==========")
print(df["fraudulent"].value_counts())

print("\n========== FRAUD LABEL PERCENTAGES ==========")
print(df["fraudulent"].value_counts(normalize=True) * 100)

# 5. Job description examples
print("\n========== JOB DESCRIPTION EXAMPLES ==========")

for i, description in enumerate(df["description"].dropna().head(3), 1):
    print(f"\nExample {i}:")
    print(description[:500])

# 6. Check text column lengths
print("\n========== TEXT LENGTH SUMMARY ==========")

for column in ["title", "company_profile", "description", "requirements", "benefits"]:
    if column in df.columns:
        lengths = df[column].fillna("").astype(str).str.len()
        print(f"\n{column}:")
        print(lengths.describe())

print("\n========== INSPECTION COMPLETE ==========")
