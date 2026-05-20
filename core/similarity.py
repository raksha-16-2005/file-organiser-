"""
similarity.py
-------------
Responsible for:
  - Vectorising documents within a single category (TF-IDF)
  - Dimensionality reduction via Truncated SVD
  - Optimal-k selection using the Calinski-Harabasz index
  - MiniBatchKMeans clustering at the chosen k
  - LDA-based topic naming for each discovered cluster
  - Saving the optimisation curve plot to disk
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.decomposition import TruncatedSVD, LatentDirichletAllocation
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import calinski_harabasz_score

from utils.constants import K_RANGE


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def cluster_and_label(texts: list, cat_name: str) -> tuple:
    """
    Cluster documents within one category and assign LDA-derived names.

    Returns
    -------
    (names_dict, cluster_labels_array, diagnostics_dict)
    """
    fallback_labels      = np.zeros(len(texts), dtype=int)
    fallback_diagnostics = {'k_values': [], 'ch_scores': [], 'best_k': 1}
    fallback_names       = {0: f"{cat_name.upper()}_DOCS"}

    if len(texts) < 5:
        print(f"   - Skipping clustering (insufficient data: {len(texts)} docs)")
        return fallback_names, fallback_labels, fallback_diagnostics

    print(f"--- Clustering category '{cat_name}' ---")

    # 1. TF-IDF — try progressively looser settings until we get features
    tfidf_matrix = None
    for min_df in (max(2, len(texts) // 8), 2, 1):
        try:
            vec = TfidfVectorizer(
                stop_words   = 'english',
                max_df       = 0.95,
                min_df       = min_df,
                max_features = 10_000,
                token_pattern= r'\b[a-z]{3,}\b',
                ngram_range  = (1, 2),
                use_idf      = True,
                sublinear_tf = True,
            )
            mat = vec.fit_transform(texts)
            if mat.shape[1] >= 3:
                tfidf_matrix = mat
                break
        except ValueError:
            continue

    if tfidf_matrix is None or tfidf_matrix.shape[1] < 3:
        print(f"   - Skipping clustering (too few unique terms)")
        return fallback_names, fallback_labels, fallback_diagnostics

    # 2. Dimensionality reduction
    n_comp     = min(50, tfidf_matrix.shape[1] - 1, len(texts) - 1)
    svd_matrix = TruncatedSVD(n_components=max(1, n_comp), random_state=42).fit_transform(tfidf_matrix)

    # 3. K optimisation — k must be strictly less than n_samples
    safe_k_range = [k for k in K_RANGE if k < len(texts)]
    if not safe_k_range:
        print(f"   - Skipping clustering (corpus too small for k-range)")
        return fallback_names, fallback_labels, fallback_diagnostics

    k_values, ch_scores = [], []
    best_k, best_score, best_labels = safe_k_range[0], -1, None

    for k in safe_k_range:
        mbk    = MiniBatchKMeans(n_clusters=k, batch_size=2048, max_iter=30, random_state=42)
        labels = mbk.fit_predict(svd_matrix)
        score  = calinski_harabasz_score(svd_matrix, labels)
        k_values.append(k)
        ch_scores.append(score)
        if score > best_score:
            best_score, best_k, best_labels = score, k, labels

    # 4. LDA naming
    names = _name_clusters(texts, best_labels, best_k, cat_name)

    diagnostics = {'k_values': k_values, 'ch_scores': ch_scores, 'best_k': best_k}
    return names, best_labels, diagnostics


def find_similar_files(files: list) -> dict:
    """Lightweight filename-similarity grouping using difflib."""
    import difflib
    similarity_map = {}
    names = [str(f) for f in files]
    for i, name in enumerate(names):
        others  = names[:i] + names[i+1:]
        matches = difflib.get_close_matches(name, others, n=1, cutoff=0.7)
        if matches:
            similarity_map[files[i]] = matches[0]
    return similarity_map


# ─────────────────────────────────────────────────────────────────────────────
# Plotting
# ─────────────────────────────────────────────────────────────────────────────

def plot_cluster_optimization(diagnostics: dict, category_name: str = "Category"):
    """Save a Calinski-Harabasz optimisation curve for one category."""
    k_values  = diagnostics.get('k_values', [])
    ch_scores = diagnostics.get('ch_scores', [])
    best_k    = diagnostics.get('best_k', 1)

    if not k_values:
        return

    fig = plt.figure(figsize=(8, 4.5), dpi=100)
    plt.plot(k_values, ch_scores, marker='o', color='#1f77b4',
             linewidth=2, markersize=6, label='Calinski-Harabasz Score')
    plt.axvline(x=best_k, color='#d62728', linestyle='--', linewidth=1.5,
                label=f'Optimal k={best_k}')
    plt.title(f'Cluster Optimisation — {category_name}', fontsize=12, fontweight='bold', pad=12)
    plt.xlabel('Number of Clusters (k)', fontsize=10)
    plt.ylabel('Score (higher = better separation)', fontsize=10)
    plt.xticks(k_values)
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.legend(loc='upper right', frameon=True, facecolor='white', edgecolor='none')
    plt.tight_layout()

    safe = str(category_name).replace(' ', '_').replace('/', '_')
    path = f"optimization_curve_{safe}.png"
    plt.savefig(path, bbox_inches='tight')
    plt.close(fig)
    print(f"   Optimisation curve saved → '{path}'")


# ─────────────────────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────────────────────

def _name_clusters(texts: list, labels: np.ndarray, n_clusters: int, cat_name: str) -> dict:
    """Assign an LDA-derived name string to each cluster index."""
    names = {}
    for i in range(n_clusters):
        idx           = np.where(labels == i)[0]
        cluster_texts = [texts[j] for j in idx]
        try:
            cv  = CountVectorizer(stop_words='english', max_features=20,
                                  token_pattern=r'\b[a-z]{4,}\b', min_df=1)
            dtm = cv.fit_transform(cluster_texts)
            if dtm.shape[1] < 1:
                raise ValueError("no features")
            n_topics = min(3, dtm.shape[1])
            lda = LatentDirichletAllocation(
                n_components   = n_topics,
                random_state   = 42,
                max_iter       = 7,
                learning_method= 'online',
                n_jobs         = -1,
            )
            lda.fit(dtm)
            feature_names = cv.get_feature_names_out()
            top_words = [feature_names[t.argsort()[-1]] for t in lda.components_]
            unique    = list(dict.fromkeys(w.upper() for w in top_words))
            names[i]  = "_".join(unique)
        except Exception:
            names[i] = f"GROUP_{i + 1}"
    return names
