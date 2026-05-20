"""
main.py
-------
Entry point for the AI Smart File Organiser.

Usage
-----
  python main.py <source_folder> <destination_folder> [--copy] [--no-undo] [--undo]

  source_folder      : directory whose immediate sub-folders are the
                       pre-labelled categories (used as ML training labels)
  destination_folder : where the organised hierarchy will be written

Flags
-----
  --copy      Make physical copies instead of symlinks (safe for external drives)
  --no-undo   Skip undo-log recording (faster for large runs)
  --undo      Reverse the LAST run instead of organising (reads undo_history.json)

Example
-------
  python main.py "my_documents" "Organised_Output"
  python main.py "my_documents" "Organised_Output" --copy
  python main.py --undo

Pipeline
--------
  1. Duplicate detection   (core/duplicates.py)
  2. Scan & extract text   (core/scanner.py)
  3. EDA plots             (core/eda.py)
  4. Train classifier      (core/classifier.py)
  5. Cluster within cats   (core/similarity.py)
  6. Organise files        (core/organizer.py)
  7. Save undo log         (core/undo.py)
"""

import sys
import shutil
import pathlib
import argparse

from core.scanner      import scan_folder
from core.eda          import run_eda, print_processing_check
from core.classifier   import run_naive_bayes
from core.similarity   import cluster_and_label, plot_cluster_optimization
from core.organizer    import build_category_clusters, organize_files
from core.duplicates   import find_duplicates, report_duplicates, get_duplicate_stats
from core.undo         import UndoManager


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _header(step: int, total: int, msg: str) -> None:
    bar = "─" * 55
    print(f"\n{bar}")
    print(f"  [{step}/{total}]  {msg}")
    print(bar)


# ──────────────────────────────────────────────────────────────────────────────
# Core pipeline
# ──────────────────────────────────────────────────────────────────────────────

def run(src: str, dest: str, use_symlinks: bool = True, record_undo: bool = True) -> None:
    src  = pathlib.Path(src).resolve()
    dest = pathlib.Path(dest).resolve()
    temp = src.parent / "TEMP_PROC"

    if not src.exists():
        print(f"Error: source folder '{src}' does not exist.")
        sys.exit(1)

    # Clean up any previous temp directory
    if temp.exists():
        shutil.rmtree(temp)
    temp.mkdir()

    TOTAL_STEPS = 7

    # ── 1. Duplicate detection ─────────────────────────────────────────────
    _header(1, TOTAL_STEPS, "Detecting duplicate files…")
    all_files = [f for f in src.rglob("*") if f.is_file() and not f.name.startswith(".")]
    dup_groups = find_duplicates(all_files)
    report_duplicates(dup_groups)
    stats = get_duplicate_stats(dup_groups)
    print(f"  Redundant files : {stats['redundant_file_count']}")
    print(f"  Wasted space    : {stats['wasted_mb']} MB")

    # ── 2. Scan & extract text ─────────────────────────────────────────────
    _header(2, TOTAL_STEPS, "Scanning source folder and extracting text…")
    results = scan_folder(src, temp)

    if not results:
        print("  No processable files found. Exiting.")
        shutil.rmtree(temp)
        return

    proc_files, orig_files, file_types, text_flags, texts = zip(*results)
    labels = [pathlib.Path(f).parent.name for f in orig_files]
    print(f"  Files processed : {len(results)}")

    # ── 3. EDA ────────────────────────────────────────────────────────────
    _header(3, TOTAL_STEPS, "Exploratory data analysis…")
    print_processing_check(list(texts), list(file_types))
    run_eda(labels, list(file_types), list(texts))

    # ── 4. Train classifier ────────────────────────────────────────────────
    _header(4, TOTAL_STEPS, "Training Naive Bayes classifier…")
    clf   = run_naive_bayes(list(texts), labels)
    preds = clf.predict(list(texts))

    # ── 5. Cluster within categories ───────────────────────────────────────
    _header(5, TOTAL_STEPS, "Clustering documents within each category…")
    cat_clusters = build_category_clusters(
        preds      = preds,
        texts      = texts,
        cluster_fn = cluster_and_label,
        plot_fn    = plot_cluster_optimization,
        skip_cats  = {"personal"},
    )

    # ── 6. Organise files ─────────────────────────────────────────────────
    _header(6, TOTAL_STEPS, "Writing organised hierarchy…")
    undo = UndoManager() if record_undo else None

    placed = organize_files(
        orig_files   = orig_files,
        preds        = preds,
        cat_clusters = cat_clusters,
        file_types   = file_types,
        text_flags   = text_flags,
        dest         = dest,
        use_symlinks = use_symlinks,
        undo_manager = undo,
    )

    # ── 7. Save undo log ──────────────────────────────────────────────────
    _header(7, TOTAL_STEPS, "Saving undo log…")
    if undo:
        undo.save()
        print(f"  Run 'python main.py --undo' to reverse this operation.")
    else:
        print("  Undo logging skipped (--no-undo flag set).")

    # Cleanup
    shutil.rmtree(temp)

    print(f"\n{'═'*55}")
    print(f"  ✓  Done!  {placed} files organised under:")
    print(f"     {dest}")
    print(f"  Hierarchy: Category → Year → Topic")
    print(f"{'═'*55}\n")


# ──────────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        prog        = "smart-file-organiser",
        description = "AI-powered file organiser — classifies and clusters your documents automatically.",
    )
    parser.add_argument("source",      nargs="?", help="Source folder (sub-folders = categories)")
    parser.add_argument("destination", nargs="?", help="Destination folder for organised output")
    parser.add_argument("--copy",    action="store_true", help="Copy files instead of symlinking")
    parser.add_argument("--no-undo", action="store_true", help="Skip undo-log recording")
    parser.add_argument("--undo",    action="store_true", help="Reverse the last organisation run")

    args = parser.parse_args()

    if args.undo:
        undo = UndoManager()
        print(f"Undoing last session ({undo.summary()['session_moves']} moves)…")
        undo.undo_last_operation()
        return

    if not args.source or not args.destination:
        parser.print_help()
        sys.exit(1)

    run(
        src          = args.source,
        dest         = args.destination,
        use_symlinks = not args.copy,
        record_undo  = not args.no_undo,
    )


if __name__ == "__main__":
    main()
