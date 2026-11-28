"""Simulated sources so the whole pipeline and UI run without a machine."""
from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from ..models import CalibrationDef, CalibrationEvent, TemperatureSample
from .base import EventSource, LiveCameraSource, TemperatureHistorySource


def _now() -> datetime:
    return datetime.now().astimezone()


def _temp(channel: str, t: datetime) -> float:
    """Integer degrees like the real log: daily cycle + slow drift per channel."""
    idx = sum(ord(c) for c in channel) % 5
    hours = t.timestamp() / 3600.0
    v = 55.0 + idx + 2.0 * math.sin(2 * math.pi * (hours + idx * 3) / 24.0) \
        + 1.5 * math.sin(2 * math.pi * hours / (24.0 * 9))
    return float(round(v))


class MockEventSource(EventSource):
    # (camera folder, family, lens, age in hours). The 2D entries only demonstrate
    # a second channel without a temperature source.
    CALS = [("CTS_GEN_9", "MicronToRow", "x2.5", 50), ("CTS_GEN_9", "MicronToRow", "x4.9", 75),
            ("CTS_GEN_9", "MicronToRow", "x10", 140), ("CTS_GEN_9", "MicronToRow", "x20", 0.005),
            ("CTS_GEN_9", "MicronToRow", "x50", 330),
            ("CTS_GEN_9", "Intensity Matching", "x4.9", 30), ("CTS_GEN_9", "Intensity Matching", "x10", 260),
            ("2D_SIM", "SimFamily", "x4.9", 12)]

    def __init__(self, channels: List[str]):
        now = _now().replace(microsecond=0)
        self.defs = []
        self.times = {}
        from .falcon import channel_of
        for camera, kind, lens, age in self.CALS:
            group = channel_of(camera)
            d = CalibrationDef(key=f"SIM/{camera}/{lens}/{kind}", label=f"{lens} · {kind}",
                               camera=camera, channels=tuple(channels) if group == "CTS" else (),
                               path=f"mock://{camera}/Calibration/{lens}/{kind}/file",
                               lens=lens, kind=kind, machine="SIM", group=group)
            self.defs.append(d)
            self.times[d.key] = now - timedelta(hours=age)

    def discover(self) -> List[CalibrationDef]:
        return list(self.defs)

    def last_event(self, cal: CalibrationDef) -> Optional[CalibrationEvent]:
        t = self.times.get(cal.key)
        return CalibrationEvent(cal.key, t, cal.path) if t else None


class MockTemperatureHistory(TemperatureHistorySource):
    """Samples every 30 s; data newer than lag_s is not available yet."""
    name = "ACQ log (sim)"

    def __init__(self, channels: List[str], period_s: int = 30, lag_s: int = 90):
        self.channels, self.period_s, self.lag_s = channels, period_s, lag_s

    def samples(self, start: datetime, end: datetime) -> List[TemperatureSample]:
        end = min(end, _now() - timedelta(seconds=self.lag_s))
        out: List[TemperatureSample] = []
        t = (int(start.timestamp()) // self.period_s + 1) * self.period_s
        while t <= end.timestamp():
            ts = datetime.fromtimestamp(t, start.tzinfo)
            out += [TemperatureSample(ch, ts, _temp(ch, ts)) for ch in self.channels]
            t += self.period_s
        return out


class MockLiveCameras(LiveCameraSource):
    name = "ACQ log (sim)"

    def __init__(self, channels: List[str]):
        self.channels = channels

    def current(self) -> Dict[str, TemperatureSample]:
        now = _now().replace(microsecond=0) - timedelta(seconds=12)
        return {ch: TemperatureSample(ch, now, _temp(ch, now)) for ch in self.channels}
