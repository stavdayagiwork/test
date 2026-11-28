"""Append-only JSON Lines store for calibration temperature records.

Design choices:
- One JSON object per line, appended and fsync'ed. A crash can at worst leave a
  truncated last line, which the loader skips (and reports) instead of failing.
- Records are never modified or deleted by the app. A key (calibration, event
  time, channel) makes re-scans idempotent.
- The store is the single source of truth for historic temperatures; it does
  not depend on the source logs still existing.
"""
from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime
from typing import Dict, List, Optional

from .models import CalibrationRecord

log = logging.getLogger(__name__)


class RecordStore:
    def __init__(self, path: str):
        self.path = path
        self._lock = threading.Lock()
        self._records: Dict[str, CalibrationRecord] = {}
        self.corrupt_lines = 0
        d = os.path.dirname(os.path.abspath(path))
        os.makedirs(d, exist_ok=True)
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.path):
            return
        with open(self.path, "r", encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = CalibrationRecord.from_dict(json.loads(line))
                except (ValueError, TypeError) as e:
                    self.corrupt_lines += 1
                    log.warning("store %s line %d unreadable, skipped: %s", self.path, n, e)
                    continue
                self._records.setdefault(rec.key, rec)  # first write wins

    def has(self, key: str) -> bool:
        with self._lock:
            return key in self._records

    def add(self, rec: CalibrationRecord) -> bool:
        """Append a record. Returns False if a record with the same key exists."""
        with self._lock:
            if rec.key in self._records:
                return False
            if not rec.written_at:
                rec.written_at = datetime.now().astimezone().isoformat(timespec="seconds")
            line = json.dumps(rec.to_dict(), ensure_ascii=False, sort_keys=True)
            with open(self.path, "a", encoding="utf-8", newline="\n") as f:
                # Guard against a previous crash that left no trailing newline.
                if f.tell() > 0 and not self._ends_with_newline():
                    f.write("\n")
                f.write(line + "\n")
                f.flush()
                os.fsync(f.fileno())
            self._records[rec.key] = rec
            return True

    def _ends_with_newline(self) -> bool:
        with open(self.path, "rb") as f:
            f.seek(-1, os.SEEK_END)
            return f.read(1) == b"\n"

    def all(self) -> List[CalibrationRecord]:
        with self._lock:
            return list(self._records.values())

    def latest(self, calibration: str, channel: str) -> Optional[CalibrationRecord]:
        with self._lock:
            cands = [r for r in self._records.values()
                     if r.calibration == calibration and r.channel == channel]
        if not cands:
            return None
        return max(cands, key=lambda r: datetime.fromisoformat(r.event_time))

    def history(self, calibration: str, channel: str) -> List[CalibrationRecord]:
        with self._lock:
            cands = [r for r in self._records.values()
                     if r.calibration == calibration and r.channel == channel]
        return sorted(cands, key=lambda r: datetime.fromisoformat(r.event_time), reverse=True)
