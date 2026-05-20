"""
scanner.py
----------
Responsible for:
  - Walking the source directory and collecting files
  - Extracting raw text from each supported file type
      * Plain text / code / CSV  → direct read
      * PDF                      → pypdfium2 (fast, first N pages only)
      * Images                   → pytesseract OCR with rotation correction
  - Cleaning and normalising the extracted text
  - Returning structured records ready for the ML pipeline

The heavy lifting runs inside `process_file_task`, which is designed to be
called from a `ProcessPoolExecutor` (picklable – no lambdas, no closures).
"""

import os
import re
import pathlib
from concurrent.futures import ProcessPoolExecutor

import pytesseract

from utils.constants import (
    METADATA_PATTERN,
    CLEAN_WORD_PATTERN,
    EXCLUDED_WORDS,
    TEXT_EXTENSIONS,
    PDF_EXTENSIONS,
    IMAGE_EXTENSIONS,
    MAX_WORDS_PER_DOC,
    MAX_PDF_PAGES,
    TESSERACT_PATHS,
)

# ---------------------------------------------------------------------------
# Tesseract setup (find binary once at import time)
# ---------------------------------------------------------------------------

for _path in TESSERACT_PATHS:
    if os.path.exists(_path):
        pytesseract.pytesseract.tesseract_cmd = _path
        break


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _clean_text(raw_text: str) -> str:
    """Lower-case, strip non-alpha chars, remove excluded/short words, cap length."""
    cleaned = " ".join(raw_text.lower().split())
    cleaned = CLEAN_WORD_PATTERN.sub(' ', cleaned)
    words = [
        w for w in cleaned.split()
        if w not in EXCLUDED_WORDS and len(w) > 2
    ]
    return " ".join(words[:MAX_WORDS_PER_DOC])


def _extract_text_file(file: pathlib.Path) -> str:
    text = file.read_text(encoding='utf-8', errors='ignore')
    clean_lines = [
        line for line in text.splitlines()
        if not METADATA_PATTERN.match(line)
    ]
    return " ".join(clean_lines)


def _extract_pdf(file: pathlib.Path) -> str:
    import pypdfium2 as pdfium
    doc = None
    try:
        doc = pdfium.PdfDocument(str(file))
        segments = []
        for i, page in enumerate(doc):
            if i >= MAX_PDF_PAGES:
                break
            text_page = page.get_textpage()
            page_text = text_page.get_text_range()
            if page_text:
                segments.append(page_text)
        return " ".join(segments)
    finally:
        if doc is not None:
            doc.close()


def _extract_image(file: pathlib.Path) -> str:
    """OCR an image; falls back to the literal string 'image' if no text found."""
    from PIL import Image

    FALLBACK = "image"
    JUNK_CHARS = {'¶', 'ÿ', 'Ø', 'Æ', '¿'}
    custom_config = r'--oem 1 --psm 3'

    try:
        with Image.open(file) as img:
            # First attempt – no rotation
            try:
                extracted = pytesseract.image_to_string(img, config=custom_config)
            except Exception:
                return FALLBACK

            has_junk = len(extracted.strip()) < 20 and any(c in extracted for c in JUNK_CHARS)

            if not extracted.strip() or has_junk:
                # Try rotation correction
                try:
                    osd = pytesseract.image_to_osd(img)
                    rotation = int(re.search(r'Rotate:\s*(\d+)', osd).group(1))
                    if rotation != 0:
                        rotated = img.rotate(360 - rotation, expand=True)
                        extracted = pytesseract.image_to_string(rotated, config=custom_config)
                except Exception:
                    pass

            if extracted.strip() and not any(c in extracted for c in JUNK_CHARS):
                return extracted

    except Exception:
        pass

    return FALLBACK


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def process_file_task(args: tuple):
    """
    Extract and clean text from a single file.

    Parameters
    ----------
    args : (file_path_str, target_folder_str)

    Returns
    -------
    (dest_path, orig_path, file_type, has_text, clean_text)
    or None if the file should be skipped.
    """
    file_str, target_folder = args
    file = pathlib.Path(file_str)

    if file.name.startswith('.'):
        return None

    file_type = file.suffix.lower()
    raw_text = ""

    try:
        if file_type in TEXT_EXTENSIONS:
            raw_text = _extract_text_file(file)
        elif file_type in PDF_EXTENSIONS:
            raw_text = _extract_pdf(file)
        elif file_type in IMAGE_EXTENSIONS:
            raw_text = _extract_image(file)
        else:
            return None   # unsupported type – silently skip
    except Exception:
        return None

    full_text = _clean_text(raw_text)
    dest_file = pathlib.Path(target_folder) / file.name
    return (str(dest_file), str(file), file_type, True, full_text)


def scan_folder(src: pathlib.Path, temp: pathlib.Path) -> list:
    """
    Walk *src*, build parallel-processing task list, execute via ProcessPoolExecutor.

    Parameters
    ----------
    src  : root folder to scan (must contain per-category sub-directories)
    temp : temporary staging directory (created by caller)

    Returns
    -------
    List of (dest_path, orig_path, file_type, has_text, clean_text) tuples.
    """
    tasks = []
    for subdir in [x for x in src.iterdir() if x.is_dir()]:
        (temp / subdir.name).mkdir(exist_ok=True)
        tasks.extend(
            [(str(f), str(temp / subdir.name))
             for f in subdir.iterdir() if f.is_file()]
        )

    with ProcessPoolExecutor() as executor:
        results = [r for r in executor.map(process_file_task, tasks) if r is not None]

    return results


def get_file_metadata(file: pathlib.Path) -> dict:
    """Return basic metadata dict for a single file."""
    stat = file.stat()
    return {
        'name'      : file.name,
        'extension' : file.suffix.lower(),
        'size_bytes': stat.st_size,
        'modified'  : stat.st_mtime,
    }
