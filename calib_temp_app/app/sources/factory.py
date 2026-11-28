from __future__ import annotations

from typing import Tuple

from .base import EventSource, LiveCameraSource, TemperatureHistorySource
from . import falcon, mock


def build_sources(cfg: dict) -> Tuple[EventSource, TemperatureHistorySource, LiveCameraSource]:
    channels = list(cfg["channels"])           # temperature channels of the CTS log
    temp_map = cfg.get("temperature_channels") or {"CTS": channels}
    s = cfg["sources"]

    if s["calibrations"]["type"] == "mock":
        ev: EventSource = mock.MockEventSource(channels)
    else:
        ev = falcon.CalibFileEventSource(s["calibrations"], temp_map)

    if s["temperature"]["type"] == "mock":
        th: TemperatureHistorySource = mock.MockTemperatureHistory(channels, lag_s=s["temperature"].get("mock_lag_s", 90))
        lv: LiveCameraSource = mock.MockLiveCameras(channels)
    else:
        reader = falcon.CtsLogReader(s["temperature"])
        th, lv = falcon.CtsLogHistory(reader), falcon.CtsLogLive(reader)
    return ev, th, lv
