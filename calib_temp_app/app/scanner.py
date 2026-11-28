"""Background workers.

Scanner: for every configured calibration, find its last run; if that run is
not stored yet, look up the temperature PC sample nearest to the event time
(within +/- match_window_s) and persist it. If the temperature PC has no
sample yet (it may log with a delay), the item stays pending and is retried on
the next scan, until give_up_after_h.

LivePoller: reads current camera temperatures from the ACQ.
"""
from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from .models import CalibrationRecord, PendingItem, TemperatureSample, record_key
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
        self.pending: Dict[str, PendingItem] = {}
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
        pending: Dict[str, PendingItem] = {}
        last_events: Dict[str, Optional[str]] = {}

        for cal in self.cfg["calibrations"]:
            name, ch = cal["name"], cal["temp_channel"]
            try:
                ev = self.events.last_event(name)
            except SourceError as e:
                errors[self.events.name] = str(e)
                pending[name] = PendingItem(name, ch, None, "event source offline")
                continue
            if ev is None:
                last_events[name] = None
                continue
            ev_iso = _iso(ev.time)
            last_events[name] = ev_iso
            if self.store.has(record_key(name, ev_iso, ch)):
                continue
            try:
                samples = self.temps.samples(ev.time - timedelta(seconds=window),
                                             ev.time + timedelta(seconds=window))
            except SourceError as e:
                errors[self.temps.name] = str(e)
                pending[name] = PendingItem(name, ch, ev_iso, "temperature PC offline")
                continue
            hit = nearest(samples, ch, ev.time, window)
            if hit is None:
                age = datetime.now().astimezone() - ev.time
                reason = (f"no temperature sample within ±{window:.0f} s (gave up)"
                          if age > give_up else "waiting for temperature PC data")
                pending[name] = PendingItem(name, ch, ev_iso, reason)
                continue
            snapshot = {}
            for other in sorted({s.channel for s in samples}):
                o = nearest(samples, other, ev.time, window)
                if o is not None:
                    snapshot[other] = o.value_c
            rec = CalibrationRecord(
                calibration=name,
                channel=ch,
                event_time=ev_iso,
                temp_c=hit.value_c,
                sample_time=_iso(hit.time),
                sample_offset_s=round((hit.time - ev.time).total_seconds(), 1),
                event_source=ev.source,
                temp_source=self.temps.name,
                all_channels_c=snapshot,
            )
            if self.store.add(rec):
                written += 1
                log.info("stored %s %s @ %s = %.2f C", name, ch, ev_iso, hit.value_c)

        with self._lock:
            self.pending = pending
            self.last_events = last_events
            self.source_errors = errors
            self.last_scan = _iso(datetime.now().astimezone())
        return written

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "pending": dict(self.pending),
                "last_events": dict(self.last_events),
                "errors": dict(self.source_errors),
                "last_scan": self.last_scan,
            }


class LivePoller:
    def __init__(self, live: LiveCameraSource):
        self.live = live
        self.values: Dict[str, float] = {}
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
                self.error = str(e)   # keep last values but mark stale via 'updated'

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
