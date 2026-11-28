"""Adapter interfaces. Real implementations plug in here once the log formats,
the temperature PC address/protocol and the ACQ API are known."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Optional

from ..models import CalibrationEvent, TemperatureSample


class SourceError(Exception):
    """A source is unreachable or returned unusable data."""


class EventSource(ABC):
    """Answers: when did calibration X last run?"""

    name = "events"

    @abstractmethod
    def last_event(self, calibration: str) -> Optional[CalibrationEvent]:
        """Most recent occurrence, or None if never seen. Raise SourceError on I/O failure."""


class TemperatureHistorySource(ABC):
    """The dedicated temperature PC: historic samples per channel."""

    name = "temperature-pc"

    @abstractmethod
    def samples(self, start: datetime, end: datetime) -> List[TemperatureSample]:
        """All samples (all channels) with start <= time <= end. Raise SourceError on failure."""


class LiveCameraSource(ABC):
    """ACQ at 10.0.10.1: current camera temperatures."""

    name = "acq"

    @abstractmethod
    def current(self) -> Dict[str, float]:
        """{camera_channel: temp_c}. Raise SourceError on failure."""
