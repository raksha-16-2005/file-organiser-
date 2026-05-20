"""
ui/app.py
---------
Desktop GUI for the AI Smart File Organiser.
Built with Tkinter (built into Python — no extra install required).

Double-click the launcher script (run_app.command / run_app.bat) to start,
or run directly:  python ui/app.py
"""

import sys
import os
import pathlib
import threading
import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ── Ensure repo root is on the path so core/* imports work ────────────────────
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


# ─────────────────────────────────────────────────────────────────────────────
# Colour palette  (macOS-inspired dark theme)
# ─────────────────────────────────────────────────────────────────────────────
BG         = "#1e1e2e"   # window background
PANEL      = "#2a2a3e"   # card / panel background
BORDER     = "#3a3a50"   # subtle border
FG         = "#cdd6f4"   # primary text
FG_DIM     = "#888aaa"   # secondary / placeholder text
ACCENT     = "#7c6ff7"   # purple accent (buttons, progress)
ACCENT_HOV = "#9a94ff"   # hover
SUCCESS    = "#a6e3a1"   # green log text
INFO       = "#89b4fa"   # blue log text
WARNING    = "#fab387"   # orange
ERROR      = "#f38ba8"   # red
TITLE_BAR  = "#16161e"

FONT       = ("SF Pro Display", 13) if sys.platform == "darwin" else ("Segoe UI", 11)
FONT_MONO  = ("SF Mono", 11)        if sys.platform == "darwin" else ("Consolas", 10)
FONT_SMALL = (FONT[0], FONT[1] - 1)
FONT_TITLE = (FONT[0], FONT[1] + 1, "bold")


# ─────────────────────────────────────────────────────────────────────────────
# Helper widgets
# ─────────────────────────────────────────────────────────────────────────────

class FolderRow(tk.Frame):
    """Label + Entry + Browse button row."""

    def __init__(self, parent, label: str, placeholder: str = "", **kw):
        super().__init__(parent, bg=PANEL, **kw)
        self._placeholder = placeholder

        tk.Label(self, text=label, bg=PANEL, fg=FG_DIM, font=FONT_SMALL,
                 anchor="w").pack(fill="x", padx=2, pady=(6, 2))

        row = tk.Frame(self, bg=PANEL)
        row.pack(fill="x")

        self.var = tk.StringVar()
        self._entry = tk.Entry(
            row, textvariable=self.var,
            bg="#252535", fg=FG, insertbackground=FG,
            relief="flat", font=FONT,
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=ACCENT,
        )
        self._entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self._show_placeholder()
        self._entry.bind("<FocusIn>",  self._on_focus_in)
        self._entry.bind("<FocusOut>", self._on_focus_out)

        btn = tk.Button(
            row, text="⌂  Browse",
            bg=PANEL, fg=FG, activebackground=BORDER, activeforeground=FG,
            relief="flat", font=FONT_SMALL, cursor="hand2",
            highlightthickness=1, highlightbackground=BORDER,
            padx=12, pady=6,
            command=self._browse,
        )
        btn.pack(side="right")
        btn.bind("<Enter>", lambda e: btn.config(bg=BORDER))
        btn.bind("<Leave>", lambda e: btn.config(bg=PANEL))

    def _show_placeholder(self):
        if not self.var.get() and self._placeholder:
            self._entry.config(fg=FG_DIM)
            self._entry.insert(0, self._placeholder)

    def _on_focus_in(self, _):
        if self._entry.get() == self._placeholder:
            self._entry.delete(0, "end")
            self._entry.config(fg=FG)

    def _on_focus_out(self, _):
        if not self._entry.get():
            self._show_placeholder()

    def _browse(self):
        path = filedialog.askdirectory(title="Select folder")
        if path:
            self.var.set(path)
            self._entry.config(fg=FG)

    @property
    def path(self) -> str:
        v = self.var.get()
        return "" if v == self._placeholder else v


class CheckCard(tk.Frame):
    """A checkbox inside a card tile."""

    def __init__(self, parent, label: str, sublabel: str = "", **kw):
        super().__init__(parent, bg=PANEL,
                         highlightthickness=1, highlightbackground=BORDER, **kw)
        self.var = tk.BooleanVar(value=True)

        inner = tk.Frame(self, bg=PANEL)
        inner.pack(fill="both", expand=True, padx=14, pady=10)

        top = tk.Frame(inner, bg=PANEL)
        top.pack(fill="x")

        # Custom checkbox
        self._cb = tk.Checkbutton(
            top, variable=self.var,
            bg=PANEL, fg=FG, selectcolor=ACCENT,
            activebackground=PANEL, activeforeground=FG,
            relief="flat", cursor="hand2",
        )
        self._cb.pack(side="left")
        tk.Label(top, text=label, bg=PANEL, fg=FG, font=FONT).pack(side="left")

        if sublabel:
            tk.Label(inner, text=sublabel, bg=PANEL, fg=FG_DIM,
                     font=FONT_SMALL).pack(anchor="w", padx=4)


class LogBox(tk.Frame):
    """Scrollable terminal-style log panel."""

    TAG_MAP = {
        "✓": SUCCESS,
        "→": INFO,
        "⚠": WARNING,
        "✗": ERROR,
    }

    def __init__(self, parent, **kw):
        super().__init__(parent, bg=PANEL,
                         highlightthickness=1, highlightbackground=BORDER, **kw)

        self._text = tk.Text(
            self, bg="#111120", fg=FG,
            font=FONT_MONO, relief="flat",
            state="disabled", wrap="word",
            padx=10, pady=8,
        )
        scroll = ttk.Scrollbar(self, command=self._text.yview)
        self._text.config(yscrollcommand=scroll.set)

        scroll.pack(side="right", fill="y")
        self._text.pack(fill="both", expand=True)

        for sym, col in self.TAG_MAP.items():
            self._text.tag_config(sym, foreground=col)

    def append(self, line: str):
        self._text.config(state="normal")
        tag = next((sym for sym in self.TAG_MAP if line.lstrip().startswith(sym)), None)
        self._text.insert("end", line + "\n", tag or "")
        self._text.see("end")
        self._text.config(state="disabled")

    def clear(self):
        self._text.config(state="normal")
        self._text.delete("1.0", "end")
        self._text.config(state="disabled")


# ─────────────────────────────────────────────────────────────────────────────
# Main App Window
# ─────────────────────────────────────────────────────────────────────────────

class App(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("AI File Organiser")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.minsize(640, 700)
        self._center(720, 800)

        self._q: queue.Queue = queue.Queue()
        self._running = False

        self._build_title_bar()
        self._build_body()
        self._poll_queue()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _center(self, w, h):
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build_title_bar(self):
        bar = tk.Frame(self, bg=TITLE_BAR, height=44)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        # Traffic-light dots
        dots = tk.Frame(bar, bg=TITLE_BAR)
        dots.pack(side="left", padx=14)
        for col in ("#ff5f56", "#ffbd2e", "#27c93f"):
            tk.Label(dots, bg=col, width=2, relief="flat").pack(
                side="left", padx=3, pady=14)

        tk.Label(bar, text="AI File Organiser",
                 bg=TITLE_BAR, fg=FG, font=FONT_TITLE).pack(side="left", padx=6)

    def _build_body(self):
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=16)

        # ── Folder paths ──────────────────────────────────────────────────
        path_card = tk.Frame(body, bg=PANEL,
                             highlightthickness=1, highlightbackground=BORDER)
        path_card.pack(fill="x", pady=(0, 12))
        inner = tk.Frame(path_card, bg=PANEL)
        inner.pack(fill="x", padx=16, pady=12)

        self._src_row = FolderRow(
            inner, "Source folder (contains your sub-category folders)",
            placeholder="/Users/you/Documents/my_files")
        self._src_row.pack(fill="x", pady=(0, 8))

        self._dst_row = FolderRow(
            inner, "Output folder",
            placeholder="/Users/you/Desktop/Organised_Output")
        self._dst_row.pack(fill="x")

        # ── Options row ───────────────────────────────────────────────────
        opts = tk.Frame(body, bg=BG)
        opts.pack(fill="x", pady=(0, 12))

        self._copy_card  = CheckCard(opts, " Copy files",      "Safe for external drives")
        self._dupe_card  = CheckCard(opts, " Detect duplicates", "Show duplicate report")
        self._undo_card  = CheckCard(opts, " Save undo log",    "Reverse anytime")

        for card in (self._copy_card, self._dupe_card, self._undo_card):
            card.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self._undo_card.pack_configure(padx=0)

        # ── Organise button ───────────────────────────────────────────────
        self._run_btn = tk.Button(
            body, text="▷  Organise files",
            bg=ACCENT, fg="white", activebackground=ACCENT_HOV, activeforeground="white",
            relief="flat", font=FONT_TITLE, cursor="hand2",
            padx=20, pady=12,
            command=self._start_run,
        )
        self._run_btn.pack(fill="x", pady=(0, 12))
        self._run_btn.bind("<Enter>", lambda e: self._run_btn.config(bg=ACCENT_HOV))
        self._run_btn.bind("<Leave>", lambda e: self._run_btn.config(
            bg=ACCENT if not self._running else "#555"))

        # ── Progress ──────────────────────────────────────────────────────
        prog_frame = tk.Frame(body, bg=PANEL,
                              highlightthickness=1, highlightbackground=BORDER)
        prog_frame.pack(fill="x", pady=(0, 12))
        prog_inner = tk.Frame(prog_frame, bg=PANEL)
        prog_inner.pack(fill="x", padx=16, pady=12)

        top = tk.Frame(prog_inner, bg=PANEL)
        top.pack(fill="x")
        self._status_lbl = tk.Label(
            top, text="Ready", bg=PANEL, fg=FG_DIM, font=FONT, anchor="w")
        self._status_lbl.pack(side="left", fill="x", expand=True)
        self._pct_lbl = tk.Label(top, text="", bg=PANEL, fg=FG_DIM, font=FONT_SMALL)
        self._pct_lbl.pack(side="right")

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Accent.Horizontal.TProgressbar",
                        troughcolor=BORDER, background=ACCENT,
                        borderwidth=0, relief="flat")
        self._progress = ttk.Progressbar(
            prog_inner, style="Accent.Horizontal.TProgressbar",
            mode="determinate", maximum=7, value=0)
        self._progress.pack(fill="x", pady=(6, 0))

        # ── Log box ───────────────────────────────────────────────────────
        self._log = LogBox(body)
        self._log.pack(fill="both", expand=True, pady=(0, 12))

        # ── Bottom row ────────────────────────────────────────────────────
        btm = tk.Frame(body, bg=BG)
        btm.pack(fill="x")

        self._undo_btn = tk.Button(
            btm, text="↩  Undo last run",
            bg=PANEL, fg=FG, activebackground=BORDER, activeforeground=FG,
            relief="flat", font=FONT, cursor="hand2",
            padx=16, pady=9,
            command=self._do_undo,
            highlightthickness=1, highlightbackground=BORDER,
        )
        self._undo_btn.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._undo_btn.bind("<Enter>", lambda e: self._undo_btn.config(bg=BORDER))
        self._undo_btn.bind("<Leave>", lambda e: self._undo_btn.config(bg=PANEL))

        self._open_btn = tk.Button(
            btm, text="⌂  Open output folder",
            bg=PANEL, fg=FG, activebackground=BORDER, activeforeground=FG,
            relief="flat", font=FONT, cursor="hand2",
            padx=16, pady=9,
            command=self._open_output,
            highlightthickness=1, highlightbackground=BORDER,
        )
        self._open_btn.pack(side="right", fill="x", expand=True)
        self._open_btn.bind("<Enter>", lambda e: self._open_btn.config(bg=BORDER))
        self._open_btn.bind("<Leave>", lambda e: self._open_btn.config(bg=PANEL))

    # ── Queue polling (thread-safe UI updates) ────────────────────────────────

    def _poll_queue(self):
        try:
            while True:
                msg = self._q.get_nowait()
                kind = msg.get("kind")

                if kind == "log":
                    self._log.append(msg["text"])

                elif kind == "status":
                    step = msg.get("step", 0)
                    total = msg.get("total", 7)
                    label = msg.get("label", "")
                    pct = int(step / total * 100) if total else 0
                    self._status_lbl.config(text=f"[{step}/{total}] {label}")
                    self._pct_lbl.config(text=f"{pct}%")
                    self._progress.config(value=step)

                elif kind == "done":
                    self._running = False
                    self._run_btn.config(
                        text="▷  Organise files", state="normal", bg=ACCENT)
                    self._status_lbl.config(text=msg.get("label", "Done"), fg=SUCCESS)
                    self._pct_lbl.config(text="100%")
                    self._progress.config(value=7)

                elif kind == "error":
                    self._running = False
                    self._run_btn.config(
                        text="▷  Organise files", state="normal", bg=ACCENT)
                    self._status_lbl.config(
                        text="Error — see log for details", fg=ERROR)
                    self._log.append(f"✗ {msg['text']}")

        except queue.Empty:
            pass
        finally:
            self.after(100, self._poll_queue)

    # ── Actions ───────────────────────────────────────────────────────────────

    def _start_run(self):
        if self._running:
            return

        src = self._src_row.path.strip()
        dst = self._dst_row.path.strip()

        if not src:
            messagebox.showerror("Missing path", "Please select a source folder.")
            return
        if not dst:
            messagebox.showerror("Missing path", "Please select an output folder.")
            return
        if not pathlib.Path(src).exists():
            messagebox.showerror("Not found",
                                 f"Source folder does not exist:\n{src}")
            return

        self._running = True
        self._log.clear()
        self._run_btn.config(text="Running…", state="disabled", bg="#555")
        self._status_lbl.config(text="Starting…", fg=FG_DIM)
        self._pct_lbl.config(text="0%")
        self._progress.config(value=0)

        use_copy  = self._copy_card.var.get()
        do_dupes  = self._dupe_card.var.get()
        do_undo   = self._undo_card.var.get()

        t = threading.Thread(
            target=self._worker,
            args=(src, dst, use_copy, do_dupes, do_undo),
            daemon=True,
        )
        t.start()

    def _worker(self, src, dst, use_copy, do_dupes, do_undo):
        """Runs the full pipeline in a background thread; sends updates via queue."""
        import io
        import sys as _sys

        q = self._q

        # Redirect stdout so all print() calls appear in the log box
        class QWriter(io.TextIOBase):
            def write(self_inner, text):
                stripped = text.rstrip("\n")
                if stripped:
                    q.put({"kind": "log", "text": stripped})
                return len(text)

        old_stdout = _sys.stdout
        _sys.stdout = QWriter()

        STEPS = [
            (1, "Detecting duplicates…"),
            (2, "Scanning & extracting text…"),
            (3, "Exploratory data analysis…"),
            (4, "Training classifier…"),
            (5, "Clustering documents…"),
            (6, "Writing file hierarchy…"),
            (7, "Saving undo log…"),
        ]

        try:
            import pathlib as _pl
            import shutil

            from core.scanner    import scan_folder
            from core.eda        import run_eda, print_processing_check
            from core.classifier import run_naive_bayes
            from core.similarity import cluster_and_label, plot_cluster_optimization
            from core.organizer  import build_category_clusters, organize_files
            from core.duplicates import find_duplicates, report_duplicates, get_duplicate_stats
            from core.undo       import UndoManager

            src_p  = _pl.Path(src).resolve()
            dst_p  = _pl.Path(dst).resolve()
            temp   = src_p.parent / "TEMP_PROC"

            if temp.exists():
                shutil.rmtree(temp)
            temp.mkdir()

            TOTAL = 7

            # Step 1 – duplicates
            q.put({"kind": "status", "step": 1, "total": TOTAL, "label": STEPS[0][1]})
            all_files = [f for f in src_p.rglob("*") if f.is_file() and not f.name.startswith(".")]
            if do_dupes:
                dup_groups = find_duplicates(all_files)
                report_duplicates(dup_groups)
                stats = get_duplicate_stats(dup_groups)
                q.put({"kind": "log",
                       "text": f"✓ Duplicates checked — {stats['redundant_file_count']} found, "
                               f"{stats['wasted_mb']} MB wasted"})
            else:
                q.put({"kind": "log", "text": "→ Duplicate detection skipped"})

            # Step 2 – scan
            q.put({"kind": "status", "step": 2, "total": TOTAL, "label": STEPS[1][1]})
            results = scan_folder(src_p, temp)
            if not results:
                shutil.rmtree(temp)
                q.put({"kind": "error", "text": "No processable files found in source folder."})
                return
            proc_files, orig_files, file_types, text_flags, texts = zip(*results)
            labels = [_pl.Path(f).parent.name for f in orig_files]
            q.put({"kind": "log", "text": f"✓ {len(results)} files scanned and extracted"})

            # Step 3 – EDA
            q.put({"kind": "status", "step": 3, "total": TOTAL, "label": STEPS[2][1]})
            print_processing_check(list(texts), list(file_types))
            run_eda(labels, list(file_types), list(texts))
            q.put({"kind": "log", "text": "✓ EDA plots saved"})

            # Step 4 – classifier
            q.put({"kind": "status", "step": 4, "total": TOTAL, "label": STEPS[3][1]})
            q.put({"kind": "log", "text": "→ Training Naive Bayes classifier…"})
            clf   = run_naive_bayes(list(texts), labels)
            preds = clf.predict(list(texts))
            q.put({"kind": "log", "text": "✓ Classifier trained"})

            # Step 5 – clustering
            q.put({"kind": "status", "step": 5, "total": TOTAL, "label": STEPS[4][1]})
            cat_clusters = build_category_clusters(
                preds=preds, texts=texts,
                cluster_fn=cluster_and_label,
                plot_fn=plot_cluster_optimization,
                skip_cats={"personal"},
            )
            q.put({"kind": "log", "text": "✓ Clustering complete"})

            # Step 6 – organise
            q.put({"kind": "status", "step": 6, "total": TOTAL, "label": STEPS[5][1]})
            undo_mgr = UndoManager() if do_undo else None
            placed = organize_files(
                orig_files=orig_files, preds=preds,
                cat_clusters=cat_clusters, file_types=file_types,
                text_flags=text_flags, dest=dst_p,
                use_symlinks=not use_copy,
                undo_manager=undo_mgr,
            )
            q.put({"kind": "log", "text": f"✓ {placed} files organised → {dst_p}"})

            # Step 7 – undo log
            q.put({"kind": "status", "step": 7, "total": TOTAL, "label": STEPS[6][1]})
            if undo_mgr:
                undo_mgr.save()
                q.put({"kind": "log", "text": "✓ Undo log saved"})

            shutil.rmtree(temp)
            q.put({"kind": "done", "label": f"Done — {placed} files organised"})

        except Exception as exc:
            import traceback
            q.put({"kind": "error", "text": str(exc)})
            q.put({"kind": "log",   "text": traceback.format_exc()})
        finally:
            _sys.stdout = old_stdout

    def _do_undo(self):
        from core.undo import UndoManager
        undo = UndoManager()
        summary = undo.summary()
        if summary["total_moves"] == 0:
            messagebox.showinfo("Nothing to undo", "No undo history found.")
            return
        if messagebox.askyesno(
            "Undo last run",
            f"This will reverse {summary['total_moves']} file move(s).\nContinue?"
        ):
            self._log.clear()
            self._log.append("→ Undoing last run…")
            undo.undo_last_operation()
            self._log.append("✓ Undo complete")

    def _open_output(self):
        dst = self._dst_row.path.strip()
        if not dst or not pathlib.Path(dst).exists():
            messagebox.showinfo("Not found",
                                "Output folder doesn't exist yet — run the organiser first.")
            return
        import subprocess
        if sys.platform == "darwin":
            subprocess.Popen(["open", dst])
        elif sys.platform == "win32":
            os.startfile(dst)
        else:
            subprocess.Popen(["xdg-open", dst])


# ─────────────────────────────────────────────────────────────────────────────

def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
