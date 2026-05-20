"""
constants.py
------------
Shared constants, regex patterns, and configuration used across the project.
"""

import re

# ---------------------------------------------------------------------------
# Text-cleaning patterns
# ---------------------------------------------------------------------------

# Matches common email / arxiv metadata header lines that pollute text corpora
METADATA_PATTERN = re.compile(
    r'^(?:message-id|date|from|to|subject|mime-version|content-type|'
    r'content-transfer-encoding|x-from|x-to|x-cc|x-bcc|x-folder|'
    r'x-origin|x-filename|arxiv|doi|journal|abstract|isbn|issn):\s*.*$',
    re.IGNORECASE
)

# Strips everything that is not a plain letter or whitespace
CLEAN_WORD_PATTERN = re.compile(r'[^a-zA-Z\s]')

# Domain-specific stop-words to remove after general cleaning
EXCLUDED_WORDS = {'enron', 'com', 'http', 'www', 'arxiv'}

# ---------------------------------------------------------------------------
# File-type groups
# ---------------------------------------------------------------------------

TEXT_EXTENSIONS      = {'.txt', '.py', '.cpp', '.tex', '.eml', '.csv'}
PDF_EXTENSIONS       = {'.pdf'}
IMAGE_EXTENSIONS     = {'.jpg', '.jpeg', '.png', '.tif', '.tiff'}

# All extensions we actively process (anything else is skipped)
SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | PDF_EXTENSIONS | IMAGE_EXTENSIONS

# ---------------------------------------------------------------------------
# NLP / clustering hyper-parameters (edit here to tune globally)
# ---------------------------------------------------------------------------

TFIDF_PARAMS = dict(
    stop_words   = 'english',
    max_df       = 0.7,
    min_df       = 2,
    max_features = 10_000,
    token_pattern= r'\b[a-z]{3,}\b',
    ngram_range  = (1, 2),
    use_idf      = True,
    sublinear_tf = True,
)

CLUSTER_TFIDF_PARAMS = {
    **TFIDF_PARAMS,
    "min_df": 10,   # stricter for within-category clustering
}

MAX_WORDS_PER_DOC = 2_000   # hard cap to eliminate length bias
MAX_PDF_PAGES     = 3       # only first N pages extracted from PDFs
K_RANGE           = range(3, 20)   # cluster counts evaluated during optimisation

# ---------------------------------------------------------------------------
# Tesseract binary search paths (macOS / Linux common locations)
# ---------------------------------------------------------------------------

TESSERACT_PATHS = [
    '/opt/homebrew/bin/tesseract',   # Apple Silicon Homebrew
    '/usr/local/bin/tesseract',      # Intel Homebrew / standard Linux
    '/opt/local/bin/tesseract',      # MacPorts
]
