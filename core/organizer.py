"""
organizer.py
------------
Responsible for:
  - Translating ML predictions + cluster assignments into a folder hierarchy
  - Creating the destination directory tree  (Category / Year / Topic)
  - Placing files via symlinks (default, non-destructive) or hard copy
  - Recording every move to an UndoManager for optional rollback

Hierarchy produced
------------------
<dest>/
  <category>/
    <year_last_modified>/
      <topic_cluster>/
        file.pdf
        ...
"""

import os
import shutil
import pathlib
import numpy as np
from datetime import datetime
from typing import Optional



def _unique_target(folder: pathlib.Path, name: str) -> pathlib.Path:
    """Return a non-colliding target path, appending _2 _3 … as needed."""
    target = folder / name
    if not target.exists():
        return target
    stem   = pathlib.Path(name).stem
    suffix = pathlib.Path(name).suffix
    counter = 2
    while True:
        candidate = folder / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1

def organize_files(
    orig_files   : tuple,
    preds        : np.ndarray,
    cat_clusters : dict,
    file_types   : tuple,
    text_flags   : tuple,
    dest         : pathlib.Path,
    use_symlinks : bool = True,
    undo_manager = None,   # optional UndoManager instance
) -> int:
    """
    Create the output directory tree and place each file into it.

    Parameters
    ----------
    orig_files    : sequence of original absolute file-path strings
    preds         : category prediction for each file (same order)
    cat_clusters  : {category: (names_dict, cluster_labels_array)}
    file_types    : file extension for each file
    text_flags    : whether text was successfully extracted for each file
    dest          : root of the output directory
    use_symlinks  : True  → os.symlink (fast, non-destructive)
                    False → shutil.copy2 (actual copy)
    undo_manager  : optional UndoManager; records each successful move

    Returns
    -------
    Number of files successfully placed.
    """
    from utils.constants import IMAGE_EXTENSIONS

    placed = 0
    for i, orig_str in enumerate(orig_files):
        orig = pathlib.Path(orig_str)
        year = str(datetime.fromtimestamp(orig.stat().st_mtime).year)
        cat  = preds[i]

        # Determine topic sub-folder within the category
        if not text_flags[i] and file_types[i] in IMAGE_EXTENSIONS:
            sub = "IMAGES"
        else:
            names, c_labels = cat_clusters[cat]
            cat_indices     = list(np.where(preds == cat)[0])
            label_idx       = c_labels[cat_indices.index(i)]
            sub             = names.get(label_idx) or "GENERAL"

        final_path = dest / cat / year / sub
        final_path.mkdir(parents=True, exist_ok=True)

        target = _unique_target(final_path, orig.name)
        try:
            if use_symlinks:
                os.symlink(orig, target)
            else:
                shutil.copy2(orig, target)

            if undo_manager is not None:
                undo_manager.record(orig, target)

            placed += 1
        except Exception as err:
            print(f"  Warning: could not place {orig.name} → {err}")

    return placed


def move_file(src: pathlib.Path, dst: pathlib.Path) -> bool:
    """
    Move a single file from *src* to *dst*.
    Creates parent directories as needed.
    Returns True on success, False otherwise.
    """
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        return True
    except Exception as err:
        print(f"  Error moving {src.name}: {err}")
        return False


def build_category_clusters(
    preds      : np.ndarray,
    texts      : tuple,
    cluster_fn,
    plot_fn    = None,
    skip_cats  : Optional[set] = None,
) -> dict:
    """
    Run clustering for each predicted category and collect results.

    Parameters
    ----------
    preds      : array of category predictions (one per document)
    texts      : sequence of cleaned document strings
    cluster_fn : callable (texts, cat_name) → (names, labels, diagnostics)
    plot_fn    : optional callable (diagnostics, cat_name) → None
    skip_cats  : category names to skip clustering for
                 (e.g. 'personal' — images all share the token "image")

    Returns
    -------
    {category_name: (names_dict, cluster_labels_array)}
    """
    skip_cats    = skip_cats or set()
    cat_clusters = {}

    for cat in set(preds):
        idx            = np.where(preds == cat)[0]
        category_texts = [texts[i] for i in idx]

        if cat in skip_cats:
            print(f"  Skipping clustering for '{cat}' (in skip list).")
            names       = {0: "IMAGES"}
            best_labels = np.zeros(len(category_texts), dtype=int)
        else:
            print(f"  Processing category '{cat}'…")
            names, best_labels, diagnostics = cluster_fn(category_texts, cat)
            if plot_fn is not None:
                plot_fn(diagnostics, category_name=cat)

        cat_clusters[cat] = (names, best_labels)

    return cat_clusters
