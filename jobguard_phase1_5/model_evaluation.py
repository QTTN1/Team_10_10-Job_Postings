
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.metrics import (
    roc_curve,
    roc_auc_score,
    precision_recall_curve,
    average_precision_score,
    ConfusionMatrixDisplay
)

# Input and output directories
output = Path(__file__).parent / "output"

baseline = output / "models/structured"
extended = output / "experiments/extended/models/structured"
nlp = output / "models/nlp"

figures = output / "figures"
figures.mkdir(parents=True, exist_ok=True)


# Load saved test predictions
structured_models = {
    "Baseline Logistic Regression": pd.read_csv(
        baseline / "logistic_test_predictions.csv"
    ),
    "Baseline Random Forest": pd.read_csv(
        baseline / "random_forest_test_predictions.csv"
    ),
    "Extended Logistic Regression": pd.read_csv(
        extended / "logistic_test_predictions.csv"
    ),
    "Extended Random Forest": pd.read_csv(
        extended / "random_forest_test_predictions.csv"
    )
}

nlp_models = {
    "TF-IDF + Logistic Regression": pd.read_csv(
        nlp / "tfidf_logistic_test_predictions.csv"
    ),
    "TF-IDF + MLP": pd.read_csv(
        nlp / "tfidf_mlp_test_predictions.csv"
    )
}


# 1. ROC curves
def plot_roc(models, branch):

    plt.figure(figsize=(8, 6))

    for name, df in models.items():

        y = df["fraud_label"]
        scores = df["score"]

        fpr, tpr, _ = roc_curve(y, scores)
        auc = roc_auc_score(y, scores)

        plt.plot(
            fpr, tpr,
            label=f"{name} (AUC = {auc:.3f})"
        )

    plt.plot([0, 1], [0, 1], "--", color="gray",
             label="Random classifier")

    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title(f"{branch.title()} Models - ROC Curves")
    plt.legend(loc="lower right")
    plt.grid(alpha=0.2)
    plt.tight_layout()

    plt.savefig(
        figures / f"{branch}_roc_curves.png",
        dpi=300
    )

    plt.close()


# 2. Precision-recall curves
def plot_precision_recall(models, branch):

    plt.figure(figsize=(8, 6))

    for name, df in models.items():

        y = df["fraud_label"]
        scores = df["score"]

        precision, recall, _ = precision_recall_curve(
            y, scores
        )

        ap = average_precision_score(y, scores)

        plt.plot(
            recall, precision,
            label=f"{name} (AP = {ap:.3f})"
        )

    # Fraud prevalence is the no-skill baseline
    first_model = next(iter(models.values()))
    fraud_rate = first_model["fraud_label"].mean()

    plt.axhline(
        fraud_rate,
        linestyle="--",
        color="gray",
        label=f"Baseline = {fraud_rate:.3f}"
    )

    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title(f"{branch.title()} Models - Precision-Recall Curves")
    plt.legend()
    plt.grid(alpha=0.2)
    plt.tight_layout()

    plt.savefig(
        figures / f"{branch}_precision_recall.png",
        dpi=300
    )

    plt.close()


# 3. Confusion matrices
def plot_confusion_matrices(models, branch):

    for name, df in models.items():

        fig, ax = plt.subplots(figsize=(6, 5))

        ConfusionMatrixDisplay.from_predictions(
            df["fraud_label"],
            df["predicted_label"],
            labels=[0, 1],
            display_labels=["Legitimate", "Fraudulent"],
            cmap="Blues",
            colorbar=False,
            ax=ax
        )

        ax.set_title(name)

        filename = name.lower().replace(" ", "_")
        filename = filename.replace("+", "plus")

        plt.tight_layout()

        plt.savefig(
            figures / f"{branch}_{filename}_confusion.png",
            dpi=300
        )

        plt.close()


# Run evaluation for both pipelines
def main():

    print("Generating structured model visualizations...")

    plot_roc(structured_models, "structured")
    plot_precision_recall(structured_models, "structured")
    plot_confusion_matrices(structured_models, "structured")

    print("Generating NLP model visualizations...")

    plot_roc(nlp_models, "nlp")
    plot_precision_recall(nlp_models, "nlp")
    plot_confusion_matrices(nlp_models, "nlp")

    print("\nEvaluation complete.")
    print("Figures saved to:", figures)

    for file in sorted(figures.glob("*.png")):
        print(file.name)


if __name__ == "__main__":
    main()
