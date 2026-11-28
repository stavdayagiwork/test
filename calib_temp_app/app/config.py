from __future__ import annotations

import json
import os

DEFAULTS = {
    "store_path": "data/calibration_temps.jsonl",
    "scan_interval_s": 60,
    "live_interval_s": 5,
    "tolerance_c": 0.5,
    "match_window_s": 30,
    "give_up_after_h": 24,
    "http_host": "127.0.0.1",
    "http_port": 8765,
}


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    merged = dict(DEFAULTS)
    merged.update(cfg)
    base = os.path.dirname(os.path.abspath(path))
    if not os.path.isabs(merged["store_path"]):
        merged["store_path"] = os.path.join(base, merged["store_path"])
    _validate(merged)
    return merged


def _validate(cfg: dict) -> None:
    if not cfg.get("calibrations"):
        raise ValueError("config: 'calibrations' must list at least one calibration")
    names = set()
    for c in cfg["calibrations"]:
        for k in ("name", "camera", "temp_channel"):
            if not c.get(k):
                raise ValueError(f"config: calibration entry {c!r} missing '{k}'")
        if c["name"] in names:
            raise ValueError(f"config: duplicate calibration name {c['name']!r}")
        names.add(c["name"])
    for k in ("events", "temperature_pc", "acq"):
        if k not in cfg.get("sources", {}):
            raise ValueError(f"config: sources.{k} missing")
    if cfg["match_window_s"] <= 0 or cfg["tolerance_c"] <= 0:
        raise ValueError("config: match_window_s and tolerance_c must be > 0")
