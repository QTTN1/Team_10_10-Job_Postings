


from pathlib import Path
import joblib
import pandas as pd
import matplotlib.pyplot as plt

# File paths
output = Path(__file__).parent / "output"

model_path = (
    output / "experiments/extended/models/structured/logistic.joblib"
)

figures = output / "figures"
figures.mkdir(parents=True, exist_ok=True)

# Load the trained model
artifact = joblib.load(model_path)
model = artifact["model"]

# Extract feature names and coefficients
preprocessor = model.named_steps["features"]
classifier = model.named_steps["classifier"]

feature_names = preprocessor.get_feature_names_out()
coefficients = classifier.coef_[0]

# Create a feature importance dataframe
importance = pd.DataFrame({
    "feature": feature_names,
    "coefficient": coefficients
})

# Clean feature names
importance["feature"] = (
    importance["feature"]
    .str.replace("numeric__", "", regex=False)
    .str.replace("categorical__", "", regex=False)
)

importance["absolute_coefficient"] = (
    importance["coefficient"].abs()
)

# Rank features by coefficient magnitude
importance = importance.sort_values(
    "absolute_coefficient",
    ascending=False
)

print("TOP 20 STRUCTURED MODEL FEATURES")
print(importance.head(20).to_string(index=False))

# Save numerical results
importance.to_csv(
    output / "reports/structured_feature_importance.csv",
    index=False
)

# Select top 20 features for visualization
top_features = importance.head(20).sort_values(
    "coefficient"
)

# Positive and negative associations
colors = [
    "indianred" if value > 0 else "steelblue"
    for value in top_features["coefficient"]
]

# Generate visualization
plt.figure(figsize=(10, 8))

plt.barh(
    top_features["feature"],
    top_features["coefficient"],
    color=colors
)

plt.axvline(0, color="black", linewidth=0.8)

plt.xlabel("Logistic Regression Coefficient")
plt.ylabel("Feature")
plt.title("Extended Logistic Regression - Top 20 Features")

plt.tight_layout()

plt.savefig(
    figures / "structured_feature_importance.png",
    dpi=300
)

plt.close()

print("\nFeature importance analysis completed.")
