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


def build_state(cfg: dict, store: RecordStore, scanner: Scanner, live: LivePoller) -> dict:
    sc = scanner.snapshot()
    lv = live.snapshot()
    tol = float(cfg["tolerance_c"])
    items = []
    for cal in cfg["calibrations"]:
        name, cam, ch = cal["name"], cal["camera"], cal["temp_channel"]
        rec = store.latest(name, ch)
        live_c = lv["values"].get(cam)
        pend = sc["pending"].get(name)
        delta = round(live_c - rec.temp_c, 2) if (rec and live_c is not None) else None
        if rec is None and pend is None:
            status = "never_run" if sc["last_events"].get(name, "x") is None else "unknown"
        elif rec is None:
            status = "pending"
        elif delta is None:
            status = "no_live"
        else:
            status = "in_band" if abs(delta) <= tol else "out_band"
        items.append({
            "calibration": name,
            "camera": cam,
            "temp_channel": ch,
            "status": status,
            "record": rec.to_dict() if rec else None,
            "live_c": live_c,
            "delta_c": delta,
            "pending": pend.__dict__ if pend else None,
            "newer_run_pending": bool(pend and rec and pend.event_time and
                                      datetime.fromisoformat(pend.event_time) > datetime.fromisoformat(rec.event_time)),
        })
    return {
        "now": datetime.now().astimezone().isoformat(timespec="seconds"),
        "machine_id": cfg.get("machine_id", ""),
        "tolerance_c": tol,
        "acq_host": cfg["sources"]["acq"].get("host", "10.0.10.1"),
        "sources": {
            "events": cfg["sources"]["events"]["type"],
            "temperature_pc": cfg["sources"]["temperature_pc"]["type"],
            "acq": cfg["sources"]["acq"]["type"],
        },
        "errors": {**sc["errors"], **({"acq": lv["error"]} if lv["error"] else {})},
        "last_scan": sc["last_scan"],
        "live_updated": lv["updated"],
        "live": lv["values"],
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
                cal = (q.get("calibration") or [""])[0]
                c = next((c for c in cfg["calibrations"] if c["name"] == cal), None)
                if not c:
                    return self._json({"error": "unknown calibration"}, 404)
                return self._json([r.to_dict() for r in store.history(cal, c["temp_channel"])])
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
    httpd = ThreadingHTTPServer((cfg["http_host"], int(cfg["http_port"])),
                                make_handler(cfg, store, scanner, live, scan_lock))
    return httpd
