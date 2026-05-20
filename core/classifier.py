"""
classifier.py
-------------
Responsible for:
  - Training a Naive-Bayes text classifier with TF-IDF features
  - Automated hyperparameter search (RandomizedSearchCV on alpha)
  - Evaluation reporting: accuracy, balanced accuracy, precision, confusion matrix
  - Saving the confusion-matrix plot to disk
  - Returning a pipeline fitted on the full dataset for downstream prediction

All ML decisions are intentionally documented inline so the module
doubles as readable project documentation.
"""

import matplotlib
matplotlib.use('Agg')   # headless backend – safe in subprocesses and CI
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split, RandomizedSearchCV
from sklearn.pipeline import Pipeline
from sklearn.naive_bayes import MultinomialNB
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    classification_report,
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    confusion_matrix,
    ConfusionMatrixDisplay,
)
from scipy.stats import loguniform

from utils.constants import TFIDF_PARAMS


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_naive_bayes(texts: list[str], labels: list[str]):
    """
    Train an optimised Naive-Bayes classifier on the provided corpus.

    Strategy
    --------
    * TF-IDF vectorisation with pre-tuned parameters (max_df, min_df,
      ngram_range, sublinear_tf) – tuned offline via RandomizedSearchCV
      to save runtime on every execution.
    * A fast RandomizedSearchCV over MultinomialNB's ``alpha`` (Laplace
      smoothing) is the only live search; 5 iterations × 3-fold CV is
      a practical balance between tuning quality and wall-clock time.
    * After evaluation the model is re-fitted on the *full* dataset so
      every document is represented in the final predictions.

    Parameters
    ----------
    texts  : list of cleaned document strings
    labels : list of ground-truth category names (folder names)

    Returns
    -------
    Fitted sklearn Pipeline (TfidfVectorizer → MultinomialNB)
    """

    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels,
        test_size=0.2,
        random_state=42,
        stratify=labels,
    )

    pipeline = Pipeline([
        ('vect', TfidfVectorizer(**TFIDF_PARAMS)),
        ('clf',  MultinomialNB()),
    ])

    search = RandomizedSearchCV(
        estimator          = pipeline,
        param_distributions= {'clf__alpha': loguniform(1e-2, 5.0)},
        n_iter             = 5,
        cv                 = 3,
        scoring            = 'balanced_accuracy',
        random_state       = 42,
        n_jobs             = -1,
    )

    print("Searching for optimal hyperparameters...")
    search.fit(X_train, y_train)
    best_pipeline = search.best_estimator_
    print(f"Best Parameters Found: {search.best_params_}\n")

    # --- Evaluation ---------------------------------------------------------
    print("--- MODEL PERFORMANCE ---")
    predictions      = best_pipeline.predict(X_test)
    accuracy         = accuracy_score(y_test, predictions)
    balanced_acc     = balanced_accuracy_score(y_test, predictions)
    precision        = precision_score(y_test, predictions, average='macro', zero_division=0)

    print(classification_report(y_test, predictions, zero_division=0))
    print(f"Accuracy         : {round(100 * accuracy,     2)} %")
    print(f"Balanced Accuracy: {round(100 * balanced_acc, 2)} %")
    print(f"Precision (macro): {round(100 * precision,    2)} %")

    _save_confusion_matrix(confusion_matrix(y_test, predictions), best_pipeline.classes_)

    # --- Final fit on full dataset ------------------------------------------
    print("\nTraining final model on full dataset...")
    best_pipeline.fit(texts, labels)
    return best_pipeline


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _save_confusion_matrix(cm, class_labels, path: str = "naive_bayes_confusion_matrix.png"):
    try:
        fig, ax = plt.subplots(figsize=(8, 6))
        disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=class_labels)
        disp.plot(cmap=plt.cm.Blues, values_format='d', ax=ax)
        plt.title("Optimised Naive Bayes – Confusion Matrix")
        plt.savefig(path, dpi=300, bbox_inches='tight')
        plt.close(fig)
        print(f"\nConfusion matrix saved → '{path}'")
    except Exception as err:
        print(f"\nWarning: could not save confusion matrix: {err}")
