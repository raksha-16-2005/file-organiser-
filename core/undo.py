"""
undo.py
-------
Records every file move made by the organiser to a JSON log,
and provides a one-command rollback that reverses them in LIFO order.

Move log format  (undo_history.json)
-------------------------------------
[
  {"src": "/original/path/file.pdf", "dst": "/organised/path/file.pdf", "ts": "2024-06-01T12:00:00"},
  ...
]

Usage
-----
    from core.undo import UndoManager

    undo = UndoManager()          # loads existing history if present
    undo.record(src, dst)         # call after each successful move
    undo.save()                   # flush to disk

    undo.undo_last_operation()    # reverse everything from the last run
"""

import json
import shutil
import pathlib
from datetime import datetime

DEFAULT_LOG = pathlib.Path("undo_history.json")


class UndoManager:
    """Persistent move-history manager."""

    def __init__(self, log_path: pathlib.Path = DEFAULT_LOG):
        self.log_path = log_path
        self._history: list[dict] = self._load()
        self._session_start_idx = len(self._history)   # marks where this run begins

    # ------------------------------------------------------------------
    # Recording
    # ------------------------------------------------------------------

    def record(self, src: pathlib.Path, dst: pathlib.Path) -> None:
        """Append one move record to the in-memory history."""
        self._history.append({
            "src": str(src),
            "dst": str(dst),
            "ts" : datetime.now().isoformat(timespec="seconds"),
        })

    def save(self) -> None:
        """Persist the current history to disk."""
        with self.log_path.open("w", encoding="utf-8") as fh:
            json.dump(self._history, fh, indent=2)
        print(f"  Move history saved → '{self.log_path}'  ({len(self._history)} total records)")

    # ------------------------------------------------------------------
    # Rollback
    # ------------------------------------------------------------------

    def undo_last_operation(self) -> int:
        """
        Reverse every move made in the *current session* (since instantiation).

        Files are moved back in reverse order (LIFO).
        Returns the number of files successfully restored.
        """
        session_moves = self._history[self._session_start_idx:]
        if not session_moves:
            print("  Nothing to undo — no moves recorded this session.")
            return 0

        restored = 0
        for record in reversed(session_moves):
            src = pathlib.Path(record["src"])
            dst = pathlib.Path(record["dst"])
            try:
                if dst.exists():
                    dst.rename(src)
                    restored += 1
                    print(f"  Restored: {dst.name} → {src.parent}")
                else:
                    print(f"  Warning: destination missing, skipping: {dst}")
            except Exception as err:
                print(f"  Error restoring {dst.name}: {err}")

        # Trim session records from history and persist
        self._history = self._history[:self._session_start_idx]
        self.save()
        print(f"\n  Undo complete — {restored} file(s) restored.")
        return restored

    def undo_all(self) -> int:
        """Reverse *all* recorded moves across all sessions."""
        self._session_start_idx = 0
        return self.undo_last_operation()

    # ------------------------------------------------------------------
    # Info
    # ------------------------------------------------------------------

    def summary(self) -> dict:
        return {
            "total_moves"  : len(self._history),
            "session_moves": len(self._history) - self._session_start_idx,
            "log_path"     : str(self.log_path),
        }

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _load(self) -> list[dict]:
        if self.log_path.exists():
            try:
                with self.log_path.open(encoding="utf-8") as fh:
                    data = json.load(fh)
                    return data if isinstance(data, list) else []
            except (json.JSONDecodeError, OSError):
                return []
        return []
