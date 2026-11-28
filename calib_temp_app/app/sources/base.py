"""Adapter interfaces between the scanner/UI and the machine."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Optional

from ..models import CalibrationDef, CalibrationEvent, TemperatureSample


class SourceError(Exception):
    """A source is unreachable or returned unusable data."""


class EventSource(ABC):
    """Knows which calibrations exist and when each last ran."""

    name = "calibrations"

    @abstractmethod
    def discover(self) -> List[CalibrationDef]:
        """Calibrations currently present. Raise SourceError on I/O failure."""

    @abstractmethod
    def last_event(self, cal: CalibrationDef) -> Optional[CalibrationEvent]:
        """Most recent run, or None if never seen. Raise SourceError on I/O failure."""


class TemperatureHistorySource(ABC):
    """Historic temperature samples per channel."""

    name = "temperature"

    @abstractmethod
    def samples(self, start: datetime, end: datetime) -> List[TemperatureSample]:
        """All samples (all channels) with start <= time <= end. Raise SourceError on failure."""


class LiveCameraSource(ABC):
    """Most recent camera temperature per channel."""

    name = "live"

    @abstractmethod
    def current(self) -> Dict[str, TemperatureSample]:
        """{channel: latest sample}. Raise SourceError on failure."""
