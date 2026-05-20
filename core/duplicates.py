"""
duplicates.py
-------------
Finds exact-duplicate files using SHA-256 content hashing.
Files with identical hashes are guaranteed to have identical bytes —
no false positives, regardless of filename.

Usage
-----
    from core.duplicates import find_duplicates, report_duplicates

    groups = find_duplicates([pathlib.Path("a.pdf"), pathlib.Path("b.pdf"), ...])
    report_duplicates(groups)
"""

import hashlib
import pathlib
from collections import defaultdict


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def find_duplicates(files: list[pathlib.Path], chunk_size: int = 65_536) -> dict[str, list[pathlib.Path]]:
    """
    Group files by SHA-256 hash.

    Parameters
    ----------
    files      : list of Path objects to inspect
    chunk_size : bytes read per iteration (default 64 KB)

    Returns
    -------
    Dict mapping hash → list of Paths that share that hash.
    Only groups with 2+ files are included (i.e. actual duplicates).
    """
    hash_map: dict[str, list[pathlib.Path]] = defaultdict(list)

    for file in files:
        try:
            digest = _sha256(file, chunk_size)
            hash_map[digest].append(file)
        except (OSError, PermissionError):
            pass  # skip unreadable files silently

    return {h: paths for h, paths in hash_map.items() if len(paths) > 1}


def report_duplicates(groups: dict[str, list[pathlib.Path]]) -> None:
    """Print a human-readable duplicate report to stdout."""
    if not groups:
        print("No duplicate files found.")
        return

    total_dupes = sum(len(v) - 1 for v in groups.values())
    print(f"\n{'='*55}")
    print(f"  DUPLICATE REPORT  —  {len(groups)} group(s), {total_dupes} redundant file(s)")
    print(f"{'='*55}")
    for i, (digest, paths) in enumerate(groups.items(), 1):
        size_kb = paths[0].stat().st_size / 1024
        print(f"\n  Group {i}  [{size_kb:.1f} KB each]  hash: {digest[:12]}…")
        for p in paths:
            print(f"    {p}")
    print()


def get_duplicate_stats(groups: dict[str, list[pathlib.Path]]) -> dict:
    """Return a summary dict for embedding in larger reports."""
    total_redundant = sum(len(v) - 1 for v in groups.values())
    wasted_bytes    = sum((len(v) - 1) * v[0].stat().st_size for v in groups.values())
    return {
        "duplicate_groups"     : len(groups),
        "redundant_file_count" : total_redundant,
        "wasted_bytes"         : wasted_bytes,
        "wasted_mb"            : round(wasted_bytes / 1_048_576, 2),
    }


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _sha256(file: pathlib.Path, chunk_size: int) -> str:
    h = hashlib.sha256()
    with file.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()
