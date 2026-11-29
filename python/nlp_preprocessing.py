

import re
import html
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# 1. Define file paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = PROJECT_ROOT / "data" / "raw" / "fake_job_postings.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "clean" / "nlp_job_postings.parquet"


# --------------------------------------------------
# 2. Load dataset
# --------------------------------------------------

print("Loading job postings dataset...")

df = pd.read_csv(INPUT_FILE)

print("Original dataset shape:", df.shape)


# --------------------------------------------------
# 3. Check required columns
# --------------------------------------------------

required_columns = ["description", "fraudulent"]

for column in required_columns:
    if column not in df.columns:
        raise ValueError(f"Required column is missing: {column}")


# --------------------------------------------------
# 4. Handle missing descriptions
# --------------------------------------------------

print("\nMissing descriptions before cleaning:")
print(df["description"].isna().sum())

# Remove rows where the description is missing
df = df.dropna(subset=["description"]).copy()

# Convert descriptions to strings
df["description"] = df["description"].astype(str)


# --------------------------------------------------
# 5. Clean job description text
# --------------------------------------------------

def clean_text(text):
    """
    Clean job description text by:
    - Decoding HTML entities
    - Removing HTML tags
    - Removing URLs
    - Converting text to lowercase
    - Removing extra whitespace
    """

    text = html.unescape(text)

    # Remove HTML tags
    text = re.sub(r"<[^>]+>", " ", text)

    # Remove URLs
    text = re.sub(r"http\S+|www\.\S+", " ", text)

    # Convert to lowercase
    text = text.lower()

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text


df["description_clean"] = df["description"].apply(clean_text)


# --------------------------------------------------
# 6. Remove empty descriptions
# --------------------------------------------------

empty_descriptions = (df["description_clean"] == "").sum()

print("\nEmpty descriptions after cleaning:", empty_descriptions)

df = df[df["description_clean"] != ""].copy()


# --------------------------------------------------
# 7. Preserve fraud labels
# --------------------------------------------------

df["fraudulent"] = df["fraudulent"].astype(int)


# --------------------------------------------------
# 8. Create text length feature
# --------------------------------------------------

df["description_length"] = df["description_clean"].str.len()

df["word_count"] = (
    df["description_clean"].str.split().str.len()
)


# --------------------------------------------------
# 9. Save processed dataset
# --------------------------------------------------

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

df.to_parquet(OUTPUT_FILE, index=False)


# --------------------------------------------------
# 10. Print preprocessing results
# --------------------------------------------------

print("\n========== PREPROCESSING RESULTS ==========")

print("Final dataset shape:", df.shape)

print("\nFraud label distribution:")
print(df["fraudulent"].value_counts())

print("\nFraud label percentages:")
print(df["fraudulent"].value_counts(normalize=True) * 100)

print("\nDescription length summary:")
print(df["description_length"].describe())

print("\nWord count summary:")
print(df["word_count"].describe())

print("\nCleaned description example:")
print(df["description_clean"].iloc[0][:500])

print("\nProcessed dataset saved to:")
print(OUTPUT_FILE)

print("\n========== PREPROCESSING COMPLETE ==========")
