
import numpy as np
from scipy.sparse import issparse, hstack, csr_matrix


# Logistic Regression

def predict_probability(features, weights):
    scores = np.clip(features @ weights, -500, 500)
    return 1 / (1 + np.exp(-scores))


def gradient_descent_step(
    features, labels, weights, learning_rate,
    regularization=None, reg_strength=0
):
    predictions = predict_probability(features, weights)

    gradient = np.asarray(
        features.T @ (predictions - labels)
    ).ravel() / features.shape[0]

    if regularization == "l1":
        penalty = reg_strength * np.sign(weights)
    elif regularization == "l2":
        penalty = reg_strength * weights
    else:
        penalty = np.zeros_like(weights)

    penalty[0] = 0  # Do not penalize intercept
    gradient += penalty

    return weights - learning_rate * gradient


def binary_cross_entropy(features, labels, weights):
    probabilities = predict_probability(features, weights)
    probabilities = np.clip(probabilities, 1e-12, 1 - 1e-12)

    loss = -np.mean(
        labels * np.log(probabilities)
        + (1 - labels) * np.log(1 - probabilities)
    )

    return loss


def train_logistic_regression(
    features, labels, learning_rate=0.01,
    reg_strength=0.1, regularization="l2",
    max_iter=400, tol=1e-6
):
    labels = np.asarray(labels).ravel()

    if issparse(features):
        intercept = csr_matrix(np.ones((features.shape[0], 1)))
        features_with_intercept = hstack(
            [intercept, features], format="csr"
        )
    else:
        features_with_intercept = np.column_stack(
            [np.ones(features.shape[0]), features]
        )

    weights = np.zeros(features_with_intercept.shape[1])

    loss_history = [
        binary_cross_entropy(features_with_intercept, labels, weights)
    ]

    for iteration in range(max_iter):
        weights = gradient_descent_step(
            features_with_intercept,
            labels,
            weights,
            learning_rate,
            regularization,
            reg_strength
        )

        current_loss = binary_cross_entropy(
            features_with_intercept, labels, weights
        )
        loss_history.append(current_loss)

        if abs(loss_history[-2] - current_loss) < tol:
            break

    return weights, loss_history


# Multinomial Naive Bayes

def predict_naive_bayes(
    train_features, train_labels, test_features,
    smoothing=1
):
    train_labels = np.asarray(train_labels).astype(int).ravel()

    fraudulent_posts = train_features[train_labels == 1]
    legitimate_posts = train_features[train_labels == 0]

    if fraudulent_posts.shape[0] == 0 or legitimate_posts.shape[0] == 0:
        raise ValueError("Training data must contain both classes.")

    fraudulent_prior = np.log(
        fraudulent_posts.shape[0] / train_features.shape[0]
    )
    legitimate_prior = np.log(
        legitimate_posts.shape[0] / train_features.shape[0]
    )

    num_features = train_features.shape[1]

    fraudulent_counts = np.asarray(fraudulent_posts.sum(axis=0)).ravel()
    legitimate_counts = np.asarray(legitimate_posts.sum(axis=0)).ravel()

    fraudulent_likelihood = np.log(
        (fraudulent_counts + smoothing) /
        (fraudulent_counts.sum() + smoothing * num_features)
    )

    legitimate_likelihood = np.log(
        (legitimate_counts + smoothing) /
        (legitimate_counts.sum() + smoothing * num_features)
    )

    fraudulent_scores = (
        fraudulent_prior + test_features @ fraudulent_likelihood
    )
    legitimate_scores = (
        legitimate_prior + test_features @ legitimate_likelihood
    )

    return np.asarray(
        fraudulent_scores > legitimate_scores
    ).astype(int).ravel()
