"""Background workers.

Scanner: discover calibrations, read each one's last run, and for every
channel not yet stored for that run, take the temperature sample nearest to
the run time (within +/- match_window_s) and persist it. If the log has no
sample yet the item stays pending and is retried on the next scan, until
give_up_after_h.

LivePoller: latest camera temperature per channel.
"""
from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from .models import CalibrationDef, CalibrationRecord, PendingItem, TemperatureSample, record_key
from .sources import EventSource, LiveCameraSource, SourceError, TemperatureHistorySource
from .store import RecordStore

log = logging.getLogger(__name__)


def _iso(t: datetime) -> str:
    return t.isoformat(timespec="seconds")


def nearest(samples: List[TemperatureSample], channel: str, t: datetime,
            window_s: float) -> Optional[TemperatureSample]:
    best, best_d = None, None
    for s in samples:
        if s.channel != channel:
            continue
        d = abs((s.time - t).total_seconds())
        if d <= window_s and (best_d is None or d < best_d):
            best, best_d = s, d
    return best


class Scanner:
    def __init__(self, cfg: dict, store: RecordStore, events: EventSource,
                 temps: TemperatureHistorySource):
        self.cfg = cfg
        self.store = store
        self.events = events
        self.temps = temps
        self.defs: List[CalibrationDef] = []
        self.pending: Dict[Tuple[str, str], PendingItem] = {}
        self.last_events: Dict[str, Optional[str]] = {}
        self.source_errors: Dict[str, str] = {}
        self.last_scan: Optional[str] = None
        self._lock = threading.Lock()

    def scan_once(self) -> int:
        """Returns number of new records written."""
        written = 0
        window = float(self.cfg["match_window_s"])
        give_up = timedelta(hours=float(self.cfg["give_up_after_h"]))
        errors: Dict[str, str] = {}
        pending: Dict[Tuple[str, str], PendingItem] = {}
        last_events: Dict[str, Optional[str]] = {}

        try:
            defs = self.events.discover()
        except SourceError as e:
            errors[self.events.name] = str(e)
            defs = self.defs            # keep showing what we knew

        for cal in defs:
            try:
                ev = self.events.last_event(cal)
            except SourceError as e:
                errors[self.events.name] = str(e)
                continue
            if ev is None:
                last_events[cal.key] = None
                continue
            ev_iso = _iso(ev.time)
            last_events[cal.key] = ev_iso
            missing = [ch for ch in cal.channels if not self.store.has(record_key(cal.key, ev_iso, ch))]
            if not missing:
                continue
            try:
                samples = self.temps.samples(ev.time - timedelta(seconds=window),
                                             ev.time + timedelta(seconds=window))
            except SourceError as e:
                errors[self.temps.name] = str(e)
                for ch in missing:
                    pending[(cal.key, ch)] = PendingItem(cal.key, ch, ev_iso, "temperature log offline")
                continue
            snapshot = {}
            for other in sorted({s.channel for s in samples}):
                o = nearest(samples, other, ev.time, window)
                if o is not None:
                    snapshot[other] = o.value_c
            for ch in missing:
                hit = nearest(samples, ch, ev.time, window)
                if hit is None:
                    age = datetime.now().astimezone() - ev.time
                    reason = (f"no {ch} temperature within ±{window:.0f} s (gave up)"
                              if age > give_up else "waiting for temperature log")
                    pending[(cal.key, ch)] = PendingItem(cal.key, ch, ev_iso, reason)
                    continue
                rec = CalibrationRecord(
                    calibration=cal.key, channel=ch, event_time=ev_iso, temp_c=hit.value_c,
                    sample_time=_iso(hit.time),
                    sample_offset_s=round((hit.time - ev.time).total_seconds(), 1),
                    event_source=ev.source, temp_source=self.temps.name, all_channels_c=snapshot,
                )
                if self.store.add(rec):
                    written += 1
                    log.info("stored %s %s @ %s = %.1f C", cal.key, ch, ev_iso, hit.value_c)

        with self._lock:
            self.defs = defs
            self.pending = pending
            self.last_events = last_events
            self.source_errors = errors
            self.last_scan = _iso(datetime.now().astimezone())
        return written

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "defs": list(self.defs),
                "pending": dict(self.pending),
                "last_events": dict(self.last_events),
                "errors": dict(self.source_errors),
                "last_scan": self.last_scan,
            }


class LivePoller:
    def __init__(self, live: LiveCameraSource):
        self.live = live
        self.values: Dict[str, TemperatureSample] = {}
        self.updated: Optional[str] = None
        self.error: Optional[str] = None
        self._lock = threading.Lock()

    def poll_once(self) -> None:
        try:
            v = self.live.current()
            with self._lock:
                self.values, self.error = v, None
                self.updated = _iso(datetime.now().astimezone())
        except SourceError as e:
            with self._lock:
                self.error = str(e)   # keep last values; staleness shown by sample age

    def snapshot(self) -> dict:
        with self._lock:
            return {"values": dict(self.values), "updated": self.updated, "error": self.error}


def run_periodic(fn, interval_s: float, stop: threading.Event, name: str) -> threading.Thread:
    def loop():
        while not stop.is_set():
            try:
                fn()
            except Exception:  # never let a worker die silently
                log.exception("%s failed", name)
            stop.wait(interval_s)
    t = threading.Thread(target=loop, name=name, daemon=True)
    t.start()
    return t
