"""Entry point.

    CalibTemp.exe                             normal start (desktop window)
    CalibTemp.exe --config config.mock.json   simulated data
    CalibTemp.exe --selftest OUTDIR           render once, write result + screenshots, exit (CI)
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import sys
import threading

FROZEN = getattr(sys, "frozen", False)
# HERE: where config.json and data/ live (next to the EXE when frozen).
# BUNDLE: where bundled read-only files live (PyInstaller unpack dir when frozen).
HERE = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
BUNDLE = getattr(sys, "_MEIPASS", HERE)
sys.path.insert(0, BUNDLE)

from app.config import load_config  # noqa: E402
from app.scanner import LivePoller, Scanner, run_periodic  # noqa: E402
from app.sources import build_sources  # noqa: E402
from app.store import RecordStore  # noqa: E402
from app import single_instance  # noqa: E402


def _dpi_aware():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


def _message(title, text):
    try:
        import tkinter as tk
        from tkinter import messagebox
        r = tk.Tk()
        r.withdraw()
        messagebox.showinfo(title, text)
        r.destroy()
    except Exception:
        print(f"{title}: {text}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(HERE, "config.json"))
    ap.add_argument("--selftest", metavar="OUTDIR")
    args = ap.parse_args()

    if not os.path.exists(args.config):
        example = os.path.join(BUNDLE, "config.example.json")
        if not os.path.exists(example):
            _message("CalibTemp", f"Config not found: {args.config}")
            return 1
        shutil.copyfile(example, args.config)
    cfg = load_config(args.config)

    log_path = os.path.join(os.path.dirname(cfg["store_path"]), "app.log")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    handlers = [logging.FileHandler(log_path, encoding="utf-8")]
    if sys.stderr is not None:  # windowed EXE has no console
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=handlers)

    if not args.selftest and not single_instance.acquire():
        _message("CalibTemp", "CalibTemp is already running.")
        return 0

    store = RecordStore(cfg["store_path"])
    events, temps, live_src = build_sources(cfg)
    scanner = Scanner(cfg, store, events, temps)
    live = LivePoller(live_src)
    scan_lock = threading.Lock()

    _dpi_aware()
    if args.selftest:
        return selftest(args.selftest, cfg, store, scanner, live, scan_lock)

    import tkinter as tk
    from app.gui import App

    def locked_scan():
        with scan_lock:
            scanner.scan_once()

    stop = threading.Event()
    run_periodic(locked_scan, cfg["scan_interval_s"], stop, "scanner")
    run_periodic(live.poll_once, cfg["live_interval_s"], stop, "live")

    root = tk.Tk()
    root.geometry("1500x940")
    try:
        root.state("zoomed")  # maximized on Windows
    except tk.TclError:
        pass
    App(root, cfg, store, scanner, live, scan_lock)

    def on_close():
        stop.set()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", on_close)
    logging.info("UI started; store=%s", cfg["store_path"])
    root.mainloop()
    return 0


def selftest(outdir, cfg, store, scanner, live, scan_lock) -> int:
    """Run one scan, render the real window, open a detail view, save screenshots."""
    import tkinter as tk
    from app.gui import App
    os.makedirs(outdir, exist_ok=True)
    scanner.scan_once()
    live.poll_once()
    root = tk.Tk()
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{min(1500, sw)}x{min(940, sh - 40)}+0+0")
    app = App(root, cfg, store, scanner, live, scan_lock)
    for _ in range(20):
        root.update()
    groups = app.groups()
    sel = groups.get(app.selected, [])
    # Flicker regression: a refresh with unchanged data must not recreate widgets.
    before = [str(w) for w in (*app.tiles.values(), *app.rows.values(), *app.chips.winfo_children())]
    app.refresh()
    app.refresh()
    after = [str(w) for w in (*app.tiles.values(), *app.rows.values(), *app.chips.winfo_children())]
    result = {"items": len(app.state["items"]), "families": len(app.tiles), "rows": len(app.rows),
              "selected_family_lenses": len(sel), "rebuilt_on_refresh": before != after,
              "records": app.state["store"]["records"], "errors": app.state["errors"], "screenshots": []}

    def grab(widget, name):
        try:
            from PIL import ImageGrab
            widget.update()
            x, y = widget.winfo_rootx(), widget.winfo_rooty()
            img = ImageGrab.grab(bbox=(x, y, x + widget.winfo_width(), y + widget.winfo_height()))
            img.save(os.path.join(outdir, name))
            result["screenshots"].append(name)
        except Exception as e:  # screenshot is best effort
            result.setdefault("screenshot_errors", []).append(repr(e))

    root.lift()
    root.attributes("-topmost", True)
    for _ in range(10):
        root.update()
    grab(root, "ui-main.png")
    if app.state["items"]:
        win = app.open_detail(app.state["items"][0])
        win.attributes("-topmost", True)
        for _ in range(10):
            win.update()
        grab(win, "ui-detail.png")
    root.destroy()
    with open(os.path.join(outdir, "selftest.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    print(json.dumps(result))
    ok = (result["items"] > 0 and result["families"] == len(groups) and result["rows"] == len(sel)
          and not result["rebuilt_on_refresh"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
