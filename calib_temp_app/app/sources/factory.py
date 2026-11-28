from __future__ import annotations

from typing import Tuple

from .base import EventSource, LiveCameraSource, TemperatureHistorySource
from . import mock, real


def build_sources(cfg: dict) -> Tuple[EventSource, TemperatureHistorySource, LiveCameraSource]:
    cals = [c["name"] for c in cfg["calibrations"]]
    temp_channels = sorted({c["temp_channel"] for c in cfg["calibrations"]} | set(cfg.get("temp_channels", [])))
    cam_channels = sorted({c["camera"] for c in cfg["calibrations"]} | set(cfg.get("cameras", [])))
    s = cfg["sources"]

    ev = mock.MockEventSource(cals) if s["events"]["type"] == "mock" else real.LogFolderEventSource(s["events"])
    th = (mock.MockTemperatureHistory(temp_channels, lag_s=s["temperature_pc"].get("mock_lag_s", 90))
          if s["temperature_pc"]["type"] == "mock" else real.TemperaturePcHistory(s["temperature_pc"]))
    lv = mock.MockLiveCameras(cam_channels) if s["acq"]["type"] == "mock" else real.AcqLiveCameras(s["acq"])
    return ev, th, lv
