"""Local HTTP server: JSON API + static UI. Standard library only."""
from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .scanner import LivePoller, Scanner
from .store import RecordStore

log = logging.getLogger(__name__)
STATIC = os.path.join(os.path.dirname(__file__), "static")

# Worst first: drives the card's overall status.
_RANK = {"out_band": 0, "pending": 1, "stale_live": 2, "no_live": 3, "in_band": 4, "never_run": 5}


def _channel_state(cfg, store, cal, ch, live_vals, pend_map, now):
    tol = float(cfg["tolerance_c"])
    rec = store.latest(cal.key, ch)
    s = live_vals.get(ch)
    live_c = s.value_c if s else None
    live_age = round((now - s.time).total_seconds()) if s else None
    pend = pend_map.get((cal.key, ch))
    delta = round(live_c - rec.temp_c, 2) if (rec and live_c is not None) else None
    if rec is None:
        status = "pending" if pend else "never_run"
    elif live_c is None:
        status = "no_live"
    elif live_age is not None and live_age > cfg["live_stale_s"]:
        status = "stale_live"
    else:
        status = "in_band" if abs(delta) <= tol else "out_band"
    newer = bool(pend and rec and pend.event_time and
                 datetime.fromisoformat(pend.event_time) > datetime.fromisoformat(rec.event_time))
    return {
        "channel": ch, "status": status, "record": rec.to_dict() if rec else None,
        "live_c": live_c, "live_time": s.time.isoformat(timespec="seconds") if s else None,
        "live_age_s": live_age, "delta_c": delta,
        "pending": pend.__dict__ if pend else None, "newer_run_pending": newer,
    }


def build_state(cfg: dict, store: RecordStore, scanner: Scanner, live: LivePoller) -> dict:
    sc = scanner.snapshot()
    lv = live.snapshot()
    now = datetime.now().astimezone()
    items = []
    for cal in sc["defs"]:
        chans = [_channel_state(cfg, store, cal, ch, lv["values"], sc["pending"], now) for ch in cal.channels]
        worst = min(chans, key=lambda c: _RANK[c["status"]])
        with_delta = [c for c in chans if c["delta_c"] is not None]
        head = max(with_delta, key=lambda c: abs(c["delta_c"])) if with_delta else None
        items.append({
            "key": cal.key, "label": cal.label, "camera": cal.camera, "lens": cal.lens,
            "kind": cal.kind, "machine": cal.machine, "path": cal.path,
            "last_event": sc["last_events"].get(cal.key),
            "status": worst["status"], "headline": head["channel"] if head else None,
            "channels": chans,
        })
    machines = sorted({c.machine for c in sc["defs"] if c.machine})
    live_vals = {k: {"value_c": v.value_c, "time": v.time.isoformat(timespec="seconds"),
                     "age_s": round((now - v.time).total_seconds())} for k, v in lv["values"].items()}
    return {
        "now": now.isoformat(timespec="seconds"),
        "machines": machines,
        "tolerance_c": float(cfg["tolerance_c"]),
        "live_stale_s": cfg["live_stale_s"],
        "sources": {k: v["type"] for k, v in cfg["sources"].items()},
        "temperature_dir": cfg["sources"]["temperature"].get("dir", ""),
        "errors": {**sc["errors"], **({"live": lv["error"]} if lv["error"] else {})},
        "last_scan": sc["last_scan"],
        "live_updated": lv["updated"],
        "live": live_vals,
        "store": {"path": store.path, "records": len(store.all()), "corrupt_lines": store.corrupt_lines},
        "items": items,
    }


def make_handler(cfg, store, scanner, live, scan_lock: threading.Lock):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            log.debug("http " + fmt, *args)

        def _json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/api/state":
                return self._json(build_state(cfg, store, scanner, live))
            if u.path == "/api/history":
                q = parse_qs(u.query)
                key = (q.get("key") or [""])[0]
                recs = [r for r in store.all() if r.calibration == key]
                recs.sort(key=lambda r: (datetime.fromisoformat(r.event_time), r.channel), reverse=True)
                return self._json([r.to_dict() for r in recs])
            if u.path in ("/", "/index.html"):
                return self._file("index.html", "text/html; charset=utf-8")
            self._json({"error": "not found"}, 404)

        def do_POST(self):
            if urlparse(self.path).path == "/api/scan":
                if not scan_lock.acquire(blocking=False):
                    return self._json({"written": 0, "busy": True})
                try:
                    n = scanner.scan_once()
                finally:
                    scan_lock.release()
                live.poll_once()
                return self._json({"written": n})
            self._json({"error": "not found"}, 404)

        def _file(self, name, ctype):
            with open(os.path.join(STATIC, name), "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler


def serve(cfg, store, scanner, live, scan_lock) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((cfg["http_host"], int(cfg["http_port"])),
                               make_handler(cfg, store, scanner, live, scan_lock))
