from __future__ import annotations

import json
import os

DEFAULTS = {
    "store_path": "data/calibration_temps.jsonl",
    "scan_interval_s": 60,
    "live_interval_s": 10,
    "live_stale_s": 600,
    "tolerance_c": 1.0,
    "match_window_s": 300,
    "give_up_after_h": 24,
    "channels": ["Master", "Slave"],
    "http_host": "127.0.0.1",
    "http_port": 8765,
}


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8-sig") as f:
        cfg = json.load(f)
    merged = dict(DEFAULTS)
    merged.update(cfg)
    base = os.path.dirname(os.path.abspath(path))
    if not os.path.isabs(merged["store_path"]):
        merged["store_path"] = os.path.join(base, merged["store_path"])
    _validate(merged)
    return merged


def _validate(cfg: dict) -> None:
    src = cfg.get("sources", {})
    for k in ("calibrations", "temperature"):
        if k not in src or "type" not in src[k]:
            raise ValueError(f"config: sources.{k}.type missing")
    if src["calibrations"]["type"] != "mock" and not src["calibrations"].get("root"):
        raise ValueError("config: sources.calibrations.root missing")
    if src["temperature"]["type"] != "mock" and not src["temperature"].get("dir"):
        raise ValueError("config: sources.temperature.dir missing")
    if not cfg["channels"]:
        raise ValueError("config: channels must not be empty")
    if cfg["match_window_s"] <= 0 or cfg["tolerance_c"] <= 0:
        raise ValueError("config: match_window_s and tolerance_c must be > 0")
