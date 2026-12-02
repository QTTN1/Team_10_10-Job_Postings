
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.sparse import hstack, csr_matrix
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.metrics import average_precision_score
from models import train_logistic_regression, predict_probability, predict_naive_bayes
from evaluate import evaluate_classification

# load cleaned job descriptions
root = Path(__file__).resolve().parents[1]
df = pd.read_parquet(root/"data/clean/nlp_job_postings.parquet")
df = df[["description_clean","fraudulent"]].dropna()
df = df[df["description_clean"].str.strip()!=""]

# check for conflicting labels
conflicts = df.groupby("description_clean")["fraudulent"].nunique()
print("conflicting descriptions:",(conflicts>1).sum())

# remove duplicate descriptions
df = df.drop_duplicates(subset="description_clean")
print("dataset size:",df.shape)
print("class distribution:")
print(df["fraudulent"].value_counts())

texts = df["description_clean"]
labels = df["fraudulent"].astype(int)

# split before fitting the vectorizers
train_texts, test_texts, train_labels, test_labels = train_test_split(
    texts,labels,test_size=0.2,random_state=42,stratify=labels
)

# word count features
count_vectorizer = CountVectorizer(max_features=3000,min_df=3,stop_words="english")
train_counts = count_vectorizer.fit_transform(train_texts)
test_counts = count_vectorizer.transform(test_texts)

# custom logistic regression
weights, losses = train_logistic_regression(train_counts,train_labels.to_numpy())
test_intercept = csr_matrix(np.ones((test_counts.shape[0],1)))
test_with_intercept = hstack([test_intercept,test_counts],format="csr")
lr_probabilities = predict_probability(test_with_intercept,weights)
lr_predictions = (lr_probabilities>=0.5).astype(int)

# custom naive bayes
nb_predictions = predict_naive_bayes(
    train_counts,train_labels.to_numpy(),test_counts
)

# tf-idf features
tfidf = TfidfVectorizer(max_features=5000,min_df=3,stop_words="english")
train_tfidf = tfidf.fit_transform(train_texts)
test_tfidf = tfidf.transform(test_texts)

# balanced logistic regression
balanced_lr = LogisticRegression(
    class_weight="balanced",max_iter=1000,random_state=42
)
balanced_lr.fit(train_tfidf,train_labels)
balanced_predictions = balanced_lr.predict(test_tfidf)
balanced_probabilities = balanced_lr.predict_proba(test_tfidf)[:,1]

# linear svm
svm = LinearSVC(class_weight="balanced",max_iter=5000,random_state=42)
svm.fit(train_tfidf,train_labels)
svm_predictions = svm.predict(test_tfidf)
svm_scores = svm.decision_function(test_tfidf)

# compare models
results = pd.DataFrame({
    "logistic regression":evaluate_classification(test_labels,lr_predictions),
    "naive bayes":evaluate_classification(test_labels,nb_predictions),
    "balanced logistic regression":evaluate_classification(test_labels,balanced_predictions),
    "linear svm":evaluate_classification(test_labels,svm_predictions)
}).T

# average precision uses probabilities or decision scores, not class labels
results["average_precision"] = [
    average_precision_score(test_labels,lr_probabilities),
    np.nan,
    average_precision_score(test_labels,balanced_probabilities),
    average_precision_score(test_labels,svm_scores)
]

print("\nmodel comparison:")
print(results.round(4).to_string())
print("\nlogistic regression iterations:",len(losses)-1)
print("final training loss:",round(losses[-1],4))

# save results
output = root/"ml/results"
output.mkdir(parents=True,exist_ok=True)
results.to_csv(output/"model_comparison.csv")
print("\nresults saved to:",output/"model_comparison.csv")