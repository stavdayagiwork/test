"""Entry point: python run.py [--config config.json] [--no-browser]"""
from __future__ import annotations

import argparse
import logging
import os
import shutil
import sys
import threading
import webbrowser

FROZEN = getattr(sys, "frozen", False)
# HERE: where config.json and data/ live (next to the EXE when frozen).
# BUNDLE: where bundled read-only files live (PyInstaller unpack dir when frozen).
HERE = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
BUNDLE = getattr(sys, "_MEIPASS", HERE)
sys.path.insert(0, BUNDLE)

from app.config import load_config  # noqa: E402
from app.scanner import LivePoller, Scanner, run_periodic  # noqa: E402
from app.server import serve  # noqa: E402
from app.sources import build_sources  # noqa: E402
from app.store import RecordStore  # noqa: E402


def _already_running(cfg: dict) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((cfg["http_host"], int(cfg["http_port"]))) == 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(HERE, "config.json"))
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.config):
        example = os.path.join(BUNDLE, "config.example.json")
        if not os.path.exists(example):
            sys.exit(f"Config not found: {args.config}")
        shutil.copyfile(example, args.config)
        print(f"Created {args.config} from example (simulated sources). Edit it and restart.")
    cfg = load_config(args.config)
    url = f"http://{cfg['http_host']}:{cfg['http_port']}/"
    if _already_running(cfg):
        # Second launch (e.g. double-click twice): show the running instance and exit.
        print(f"Already running at {url}")
        if not args.no_browser:
            webbrowser.open(url)
        return

    log_path = os.path.join(os.path.dirname(cfg["store_path"]), "app.log")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[logging.FileHandler(log_path, encoding="utf-8"), logging.StreamHandler()])

    store = RecordStore(cfg["store_path"])
    events, temps, live_src = build_sources(cfg)
    scanner = Scanner(cfg, store, events, temps)
    live = LivePoller(live_src)
    scan_lock = threading.Lock()

    def locked_scan():
        with scan_lock:
            scanner.scan_once()

    stop = threading.Event()
    run_periodic(locked_scan, cfg["scan_interval_s"], stop, "scanner")
    run_periodic(live.poll_once, cfg["live_interval_s"], stop, "live")

    httpd = serve(cfg, store, scanner, live, scan_lock)
    logging.info("Serving %s  store=%s", url, cfg["store_path"])
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        httpd.server_close()


if __name__ == "__main__":
    main()
