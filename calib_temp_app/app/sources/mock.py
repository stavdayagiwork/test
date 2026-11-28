"""Simulated sources so the whole pipeline and UI run without a machine."""
from __future__ import annotations

import math
import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from ..models import CalibrationEvent, TemperatureSample
from .base import EventSource, LiveCameraSource, TemperatureHistorySource


def _now() -> datetime:
    return datetime.now().astimezone()


def _temp(channel: str, t: datetime) -> float:
    """Smooth, deterministic per-channel curve: daily cycle + slow drift."""
    # "CAM 2" and "CH2" share a curve so camera vs channel deltas are realistic.
    digits = "".join(ch for ch in channel if ch.isdigit())
    idx = int(digits) % 7 if digits else sum(ord(c) for c in channel) % 7
    hours = t.timestamp() / 3600.0
    base = 23.0 + idx * 0.35
    daily = 0.8 * math.sin(2 * math.pi * (hours + idx * 3) / 24.0)
    slow = 0.6 * math.sin(2 * math.pi * hours / (24.0 * 9))
    return round(base + daily + slow, 2)


class MockEventSource(EventSource):
    """Each calibration ran at a fixed age; one ran 'just now' so the
    pending -> resolved path (temperature PC lag) is exercised."""

    def __init__(self, calibrations: List[str]):
        now = _now().replace(microsecond=0)
        ages_h = [50, 75, 140, 200, 0.005, 330]
        self._events = {}
        for i, name in enumerate(calibrations):
            age = ages_h[i % len(ages_h)]
            self._events[name] = CalibrationEvent(
                calibration=name,
                time=now - timedelta(hours=age),
                source=f"mock://calib_logs/{name.replace(' ', '_')}.log",
            )

    def last_event(self, calibration: str) -> Optional[CalibrationEvent]:
        return self._events.get(calibration)


class MockTemperatureHistory(TemperatureHistorySource):
    """Samples every 10 s; data newer than `lag_s` is not available yet,
    imitating a temperature PC that writes its log with a delay."""

    def __init__(self, channels: List[str], period_s: int = 10, lag_s: int = 90):
        self.channels = channels
        self.period_s = period_s
        self.lag_s = lag_s

    def samples(self, start: datetime, end: datetime) -> List[TemperatureSample]:
        limit = _now() - timedelta(seconds=self.lag_s)
        end = min(end, limit)
        out: List[TemperatureSample] = []
        if end < start:
            return out
        t0 = int(start.timestamp()) // self.period_s * self.period_s + self.period_s
        t = t0
        tz = start.tzinfo
        while t <= end.timestamp():
            ts = datetime.fromtimestamp(t, tz)
            for ch in self.channels:
                out.append(TemperatureSample(ch, ts, _temp(ch, ts)))
            t += self.period_s
        return out


class MockLiveCameras(LiveCameraSource):
    def __init__(self, channels: List[str]):
        self.channels = channels

    def current(self) -> Dict[str, float]:
        now = _now()
        return {ch: round(_temp(ch, now) + random.uniform(-0.03, 0.03), 2) for ch in self.channels}
