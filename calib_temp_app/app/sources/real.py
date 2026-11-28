"""Placeholders for the real machine sources.

Fill these in once the details are known:
- Event source: where calibration runs are logged (folder, file pattern,
  line format, timestamp format and timezone).
- Temperature PC: address, protocol (share / HTTP / DB / CSV), sample period,
  channel naming, and its clock source (NTP?).
- ACQ (10.0.10.1): API / protocol for current camera temperatures.

Until then they raise SourceError, which the UI shows as "source offline"
instead of crashing.
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from ..models import CalibrationEvent, TemperatureSample
from .base import EventSource, LiveCameraSource, SourceError, TemperatureHistorySource


class LogFolderEventSource(EventSource):
    def __init__(self, cfg: dict):
        self.cfg = cfg

    def last_event(self, calibration: str) -> Optional[CalibrationEvent]:
        raise SourceError("LogFolderEventSource not implemented yet: log format unknown")


class TemperaturePcHistory(TemperatureHistorySource):
    def __init__(self, cfg: dict):
        self.cfg = cfg

    def samples(self, start: datetime, end: datetime) -> List[TemperatureSample]:
        raise SourceError(f"TemperaturePcHistory not implemented yet (host {self.cfg.get('host')})")


class AcqLiveCameras(LiveCameraSource):
    def __init__(self, cfg: dict):
        self.cfg = cfg

    def current(self) -> Dict[str, float]:
        raise SourceError(f"AcqLiveCameras not implemented yet (host {self.cfg.get('host', '10.0.10.1')})")
