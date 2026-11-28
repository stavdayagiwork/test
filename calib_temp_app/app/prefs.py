"""Per-user UI preferences (hidden lenses), stored next to the data store.

A lens is hidden "as of" its last calibration time. When the calibration file
changes (a newer run), the lens is no longer hidden: it reappears by itself.
Kept separate from the record store, which stays append-only facts.
"""
from __future__ import annotations

import json
import logging
import os
import threading
from typing import Dict, Optional

log = logging.getLogger(__name__)


class Prefs:
    def __init__(self, path: str):
        self.path = path
        self._lock = threading.Lock()
        self.hidden: Dict[str, Optional[str]] = {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.hidden = dict(data.get("hidden", {}))
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as e:
            log.warning("prefs %s unreadable, starting empty: %s", path, e)

    def _save(self) -> None:
        tmp = self.path + ".tmp"
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"hidden": self.hidden}, f, indent=1, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)       # atomic on Windows and POSIX

    def hide(self, key: str, last_event: Optional[str]) -> None:
        with self._lock:
            self.hidden[key] = last_event
            self._save()

    def unhide(self, key: str) -> None:
        with self._lock:
            if self.hidden.pop(key, "missing") != "missing":
                self._save()

    def is_hidden(self, key: str, last_event: Optional[str]) -> bool:
        """Hidden only while the calibration has not changed since it was hidden."""
        with self._lock:
            if key not in self.hidden:
                return False
            if self.hidden[key] == last_event:
                return True
            # Calibration changed since it was hidden: show it again, forget the hide.
            self.hidden.pop(key, None)
            try:
                self._save()
            except OSError as e:
                log.warning("could not save prefs: %s", e)
            return False
