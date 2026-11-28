from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Dict, Optional


@dataclass(frozen=True)
class CalibrationEvent:
    """One occurrence of a calibration, as reported by the event source."""
    calibration: str
    time: datetime              # timezone-aware
    source: str                 # file / log line the event was read from (provenance only)


@dataclass(frozen=True)
class TemperatureSample:
    channel: str
    time: datetime              # timezone-aware, clock of the temperature PC
    value_c: float


@dataclass
class CalibrationRecord:
    """Persisted fact: temperature of a channel at the time a calibration ran.

    Once written it is never re-derived from the original files, so deleting
    those files has no effect on it.
    """
    calibration: str
    channel: str
    event_time: str             # ISO 8601 with offset
    temp_c: float
    sample_time: str            # ISO 8601 of the matched temperature sample
    sample_offset_s: float      # sample_time - event_time, seconds (signed)
    event_source: str
    temp_source: str
    all_channels_c: Dict[str, float] = field(default_factory=dict)
    written_at: str = ""
    schema: int = 1

    @property
    def key(self) -> str:
        return record_key(self.calibration, self.event_time, self.channel)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "CalibrationRecord":
        known = {k: d[k] for k in cls.__dataclass_fields__ if k in d}
        return cls(**known)


def record_key(calibration: str, event_time: str, channel: str) -> str:
    return f"{calibration}|{event_time}|{channel}"


@dataclass
class PendingItem:
    calibration: str
    channel: str
    event_time: Optional[str]
    reason: str


@dataclass(frozen=True)
class CalibrationDef:
    """A calibration the app tracks, discovered from disk or config."""
    key: str                    # unique id, e.g. "CTS_GEN_9/x4.9/MicronToRow"
    label: str                  # display, e.g. "x4.9 · MicronToRow"
    camera: str                 # e.g. "CTS_GEN_9"
    channels: tuple             # temperature channels to capture, e.g. ("Master", "Slave")
    path: str = ""              # calibration file (event source specific)
    lens: str = ""
    kind: str = ""
    machine: str = ""
    group: str = ""             # machine channel, e.g. "CTS", "2D", "IR" (from the camera folder)
