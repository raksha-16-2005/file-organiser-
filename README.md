# AI Smart File Organiser

Automatically classifies, clusters, and organises your files using a Naive Bayes ML pipeline.

## Quick Start (non-technical users)

**Step 1 — Run the installer once:**
```
python install.py
```
This installs all dependencies and creates a launcher script.

**Step 2 — Launch the app:**
- **macOS / Linux:** Double-click `run_app.command`
- **Windows:** Double-click `run_app.bat`

That's it. A GUI window will open.

---

## GUI Usage

1. **Source folder** — select the folder whose sub-folders are your categories  
   (e.g. `my_files/` containing `work/`, `personal/`, `research/`)
2. **Output folder** — where the organised hierarchy will be written
3. Tick options:
   - **Copy files** — copies instead of symlinking (safe for external drives)
   - **Detect duplicates** — shows a duplicate report before organising
   - **Save undo log** — lets you reverse the operation later
4. Click **Organise files** and watch the progress log
5. Use **Undo last run** to reverse if needed

---

## CLI Usage

```bash
# Basic run (symlinks)
python main.py "my_documents" "Organised_Output"

# Copy mode (for external drives)
python main.py "my_documents" "Organised_Output" --copy

# Undo the last run
python main.py --undo
```

---

## Pipeline Steps

| Step | What happens |
|------|-------------|
| 1 | Duplicate detection — finds identical files by hash |
| 2 | Scan & extract text — PDF, images (OCR), plain text |
| 3 | EDA — generates distribution plots |
| 4 | Train Naive Bayes classifier on your category sub-folders |
| 5 | Cluster documents within each category |
| 6 | Write organised hierarchy: `Category / Year / Topic` |
| 7 | Save undo log for rollback |

---

## Requirements

- Python 3.10+
- Tesseract OCR (optional — for image files only)
  - macOS: `brew install tesseract`
  - Windows: https://github.com/UB-Mannheim/tesseract/wiki
  - Linux: `sudo apt install tesseract-ocr`

All Python dependencies are installed automatically by `install.py`.
