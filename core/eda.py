"""
eda.py
------
Exploratory-data-analysis utilities.
Generates and saves plots that characterise the corpus before training.

Plots produced
--------------
  class_distribution.png       – bar chart of document counts per category
  text_lengths_by_type.png     – horizontal bar of average word count by extension
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd


def run_eda(labels: list[str], file_types: list[str], texts: list[str]) -> None:
    """
    Build a summary DataFrame and save two diagnostic plots.

    Parameters
    ----------
    labels     : ground-truth category name for each document
    file_types : file extension for each document  (e.g. '.pdf')
    texts      : cleaned text strings (used only for word-count stats)
    """
    df = pd.DataFrame({
        'Label'   : labels,
        'FileType': file_types,
        'Length'  : [len(t.split()) for t in texts],
    })

    # --- Class-balance bar chart -------------------------------------------
    fig, ax = plt.subplots(figsize=(6, 4))
    df['Label'].value_counts().plot(kind='bar', color=['#4C72B0', '#55A868'], ax=ax)
    ax.set_title('Dataset Class Balance')
    ax.set_xlabel('Category')
    ax.set_ylabel('Number of Files')
    ax.set_xticklabels(ax.get_xticklabels(), rotation=0)
    fig.tight_layout()
    fig.savefig('class_distribution.png')
    plt.close(fig)

    # --- Word-count by file type -------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 4))
    avg = df.groupby('FileType')['Length'].mean().sort_values()
    avg.plot(kind='barh', color='#C44E52', ax=ax)
    ax.set_title('Average Word Count by File Extension')
    ax.set_xlabel('Average Word Count')
    ax.set_ylabel('File Type')
    fig.tight_layout()
    fig.savefig('text_lengths_by_type.png')
    plt.close(fig)

    print("EDA complete → 'class_distribution.png', 'text_lengths_by_type.png'")


def print_processing_check(texts: list[str], file_types: list[str]) -> None:
    """Print a one-sample-per-type quality check to stdout."""
    seen = set()
    for text, ftype in zip(texts, file_types):
        if ftype in seen:
            continue
        seen.add(ftype)
        print(f"=== PROCESSING CHECK: {ftype} ===")
        print(f"  Characters: {len(text)}")
        print(f"  Sample    : {text[:400]}")
        print("-" * 50)
