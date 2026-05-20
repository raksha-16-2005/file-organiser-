"""
install.py
----------
One-click installer for the AI Smart File Organiser.
Run once before the first launch:

    python install.py

What it does
------------
  1. Checks Python version (3.10+ required)
  2. Checks / installs pip
  3. Installs all Python packages from requirements.txt
  4. Checks for Tesseract OCR binary and offers install guidance
  5. Verifies all core imports succeed
  6. Creates the platform launcher script (run_app.command / run_app.bat)
  7. Prints a clear success / error summary
"""

import sys
import os
import subprocess
import platform
import pathlib
import importlib

ROOT = pathlib.Path(__file__).resolve().parent

REQUIRED_PY = (3, 10)

PACKAGES = [
    ("scikit-learn",  "sklearn"),
    ("scipy",         "scipy"),
    ("numpy",         "numpy"),
    ("pypdfium2",     "pypdfium2"),
    ("pytesseract",   "pytesseract"),
    ("Pillow",        "PIL"),
    ("pandas",        "pandas"),
    ("matplotlib",    "matplotlib"),
]

TESSERACT_PATHS = {
    "darwin":  ["/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"],
    "win32":   [r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"],
    "linux":   ["/usr/bin/tesseract", "/usr/local/bin/tesseract"],
}

# ─────────────────────────────────────────────────────────────────────────────

def _green(s): return f"\033[92m{s}\033[0m"
def _red(s):   return f"\033[91m{s}\033[0m"
def _yellow(s):return f"\033[93m{s}\033[0m"
def _bold(s):  return f"\033[1m{s}\033[0m"


def _hr(): print("─" * 56)


def _check_python():
    _hr()
    print(_bold("  [1/5]  Checking Python version…"))
    v = sys.version_info
    if v < REQUIRED_PY:
        print(_red(f"  ✗  Python {v.major}.{v.minor} found — "
                   f"{REQUIRED_PY[0]}.{REQUIRED_PY[1]}+ required."))
        print("  Please install a newer Python from https://www.python.org/downloads/")
        sys.exit(1)
    print(_green(f"  ✓  Python {v.major}.{v.minor}.{v.micro}"))


def _install_packages():
    _hr()
    print(_bold("  [2/5]  Installing Python packages…"))
    pip = [sys.executable, "-m", "pip", "install", "--upgrade", "--quiet"]
    req = ROOT / "requirements.txt"
    result = subprocess.run(
        pip + ["-r", str(req)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(_red("  ✗  pip install failed:"))
        print(result.stderr[-1500:])
        sys.exit(1)
    print(_green("  ✓  All packages installed"))


def _verify_imports():
    _hr()
    print(_bold("  [3/5]  Verifying imports…"))
    failed = []
    for pip_name, import_name in PACKAGES:
        try:
            importlib.import_module(import_name)
            print(_green(f"  ✓  {pip_name}"))
        except ImportError:
            print(_red(f"  ✗  {pip_name}"))
            failed.append(pip_name)
    if failed:
        print(_red(f"\n  Some packages failed to import: {', '.join(failed)}"))
        print("  Try running:  pip install " + " ".join(failed))
        sys.exit(1)


def _check_tesseract():
    _hr()
    print(_bold("  [4/5]  Checking Tesseract OCR…"))
    plat = sys.platform
    paths = TESSERACT_PATHS.get(plat, TESSERACT_PATHS["linux"])
    found = next((p for p in paths if pathlib.Path(p).exists()), None)

    if found:
        print(_green(f"  ✓  Tesseract found: {found}"))
        return

    # Try PATH
    try:
        subprocess.run(["tesseract", "--version"],
                       capture_output=True, check=True)
        print(_green("  ✓  Tesseract found on PATH"))
        return
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass

    print(_yellow("  ⚠  Tesseract not found — OCR on images will be skipped."))
    if plat == "darwin":
        print("     Install with Homebrew:  brew install tesseract")
    elif plat == "win32":
        print("     Download from:  https://github.com/UB-Mannheim/tesseract/wiki")
    else:
        print("     Install with:  sudo apt install tesseract-ocr")
    print("     (PDF and text files work fine without Tesseract.)\n")


def _create_launcher():
    _hr()
    print(_bold("  [5/5]  Creating launcher…"))
    plat = sys.platform

    if plat in ("darwin", "linux"):
        launcher = ROOT / "run_app.command"
        launcher.write_text(
            f'#!/bin/bash\ncd "$(dirname "$0")"\n"{sys.executable}" ui/app.py\n'
        )
        launcher.chmod(0o755)
        print(_green(f"  ✓  Launcher created: {launcher.name}"))
        print("     Double-click it in Finder / Files to launch the app.")
    else:
        launcher = ROOT / "run_app.bat"
        launcher.write_text(
            f'@echo off\ncd /d "%~dp0"\n"{sys.executable}" ui\\app.py\npause\n'
        )
        print(_green(f"  ✓  Launcher created: {launcher.name}"))
        print("     Double-click it in Explorer to launch the app.")


# ─────────────────────────────────────────────────────────────────────────────

def main():
    print()
    print(_bold("  AI Smart File Organiser — Installer"))
    _hr()

    _check_python()
    _install_packages()
    _verify_imports()
    _check_tesseract()
    _create_launcher()

    _hr()
    print()
    print(_green(_bold("  ✓  Installation complete!")))
    print()
    if sys.platform in ("darwin", "linux"):
        print("  → Double-click  run_app.command  to start the app.")
    else:
        print("  → Double-click  run_app.bat  to start the app.")
    print()
    _hr()
    print()


if __name__ == "__main__":
    main()
