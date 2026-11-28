"""Native desktop window (tkinter). No network port, no browser.

Design concept 3, "Return to Calibration": dark ground, one card per lens,
large delta from the calibration temperature, per-channel tolerance bars.
Background threads (scanner, live poller) never touch tkinter; the UI pulls
a fresh view model from app.state on a timer.
"""
from __future__ import annotations

import json
import logging
import threading
import tkinter as tk
from datetime import datetime
from tkinter import font as tkfont
from tkinter import ttk

from .scanner import LivePoller, Scanner
from .state import build_state, history
from .store import RecordStore

log = logging.getLogger(__name__)

BG = "#000000"
PANEL = "#060a0d"
LINE = "#17314f"
INK = "#ffffff"
MUTED = "#989998"
GREEN = "#007668"
HL = "#d1e9b9"
WARN_BG = "#1f1600"
WARN_FG = "#f0c060"
PILL = {
    "in": ("#a7d47c", "#000000"),
    "out": ("#2c6791", "#ffffff"),
    "wait": ("#d0d0d0", "#000000"),
}
SPECTRUM = [(0.0, "#b7e391"), (0.17, "#58c993"), (0.46, "#256262"), (1.0, "#122f51")]
CARD_W = 440
REFRESH_MS = 2000


# ---------------------------------------------------------------- helpers

def f_t(v):
    if v is None:
        return "-"
    return str(int(v)) if float(v).is_integer() else f"{v:.1f}"


def sgn(v):
    return ("+" if v > 0 else "−" if v < 0 else "±") + f_t(abs(v))


def fmt_time(iso):
    if not iso:
        return "-"
    return datetime.fromisoformat(iso).strftime("%d %b %Y  %H:%M:%S")


def fmt_age(s):
    if s is None:
        return "-"
    if s < 0:
        return f"{-s} s in the future (clock skew?)"
    if s < 120:
        return f"{s} s ago"
    if s < 7200:
        return f"{round(s / 60)} min ago"
    return f"{round(s / 3600)} h ago"


def _lerp_color(stops, t):
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            k = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            a = [int(c0[i:i + 2], 16) for i in (1, 3, 5)]
            b = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
            return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(a, b))
    return stops[-1][1]


def pick_family(root):
    fams = set(tkfont.families(root))
    for f in ("Open Sans", "Segoe UI", "Arial"):
        if f in fams:
            return f
    return "TkDefaultFont"


def bind_tree(widget, seq, fn):
    widget.bind(seq, fn)
    for ch in widget.winfo_children():
        bind_tree(ch, seq, fn)


# ---------------------------------------------------------------- bar

class DeltaBar(tk.Canvas):
    """Spectrum track, tolerance capsule around the calibrated value,
    tick at the calibrated value, white disc at the live value."""

    def __init__(self, parent, cal, live, tol, **kw):
        super().__init__(parent, height=26, bg=PANEL, highlightthickness=0, **kw)
        self.cal, self.live, self.tol = cal, live, tol
        self.bind("<Configure>", lambda e: self.draw())

    def draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 50)
        lo = int(min(self.cal - self.tol, self.live)) - 2
        hi = int(max(self.cal + self.tol, self.live)) + 3
        x = lambda v: 10 + (v - lo) / (hi - lo) * (w - 20)  # noqa: E731
        n = 60
        for i in range(n):
            x0, x1 = 10 + i * (w - 20) / n, 10 + (i + 1) * (w - 20) / n
            self.create_line(x0, 13, x1 + 1, 13, fill=_lerp_color(SPECTRUM, i / (n - 1)), width=4)
        bx0, bx1 = x(self.cal - self.tol), x(self.cal + self.tol)
        r = 9
        self.create_arc(bx0, 4, bx0 + 2 * r, 22, start=90, extent=180, style="arc", outline=HL)
        self.create_arc(bx1 - 2 * r, 4, bx1, 22, start=-90, extent=180, style="arc", outline=HL)
        self.create_line(bx0 + r, 4, bx1 - r, 4, fill=HL)
        self.create_line(bx0 + r, 22, bx1 - r, 22, fill=HL)
        cx = x(self.cal)
        self.create_line(cx, 1, cx, 25, fill=HL, width=2)
        lx = x(self.live)
        self.create_oval(lx - 9, 4, lx + 9, 22, fill=INK, outline=INK)


# ---------------------------------------------------------------- app

class App:
    def __init__(self, root: tk.Tk, cfg: dict, store: RecordStore, scanner: Scanner,
                 live: LivePoller, scan_lock: threading.Lock):
        self.root, self.cfg, self.store, self.scanner, self.live = root, cfg, store, scanner, live
        self.scan_lock = scan_lock
        self.state = None
        self._sig = None
        self._scan_thread = None
        self.cards = []
        fam = pick_family(root)
        self.F = {
            "brand": (fam, 15, "bold"), "title": (fam, 26), "title_b": (fam, 26),
            "lens": (fam, 28), "big": (fam, 52), "unit": (fam, 18), "h": (fam, 13, "bold"),
            "body": (fam, 11), "bold": (fam, 11, "bold"), "small": (fam, 9), "small_b": (fam, 9, "bold"),
        }
        root.title("Return to Calibration")
        root.configure(bg=BG)
        root.minsize(980, 640)
        self._build()
        self.refresh()

    # layout ------------------------------------------------------------
    def _build(self):
        F = self.F
        head = tk.Frame(self.root, bg=BG, padx=32, pady=18)
        head.pack(fill="x")
        tk.Label(head, text="CAMTEK", font=F["brand"], fg=INK, bg=BG).pack(side="left")
        tk.Label(head, text="   Return", font=F["title"], fg=GREEN, bg=BG).pack(side="left")
        tk.Label(head, text=" to Calibration", font=F["title"], fg=INK, bg=BG).pack(side="left")
        self.machine_lbl = tk.Label(head, text="", font=F["body"], fg=MUTED, bg=BG)
        self.machine_lbl.pack(side="left", padx=(16, 0))

        self.scan_btn = tk.Button(head, text="Scan now", font=F["bold"], fg=INK, bg=GREEN,
                                  activebackground="#0a8f7f", activeforeground=INK, relief="flat",
                                  padx=20, pady=8, cursor="hand2", command=self.scan_now)
        self.scan_btn.pack(side="right")
        chip_row = tk.Frame(self.root, bg=BG, padx=28)
        chip_row.pack(fill="x", pady=(0, 10))
        self.chips = tk.Frame(chip_row, bg=BG)
        self.chips.pack(side="left")

        self.banners = tk.Frame(self.root, bg=BG, padx=32)
        self.banners.pack(fill="x")

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=(32, 16), pady=(8, 0))
        self.canvas = tk.Canvas(body, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.grid = tk.Frame(self.canvas, bg=BG)
        self._grid_win = self.canvas.create_window(0, 0, window=self.grid, anchor="nw")
        self.grid.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._on_resize)
        self.root.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-e.delta / 120), "units"))
        self._cols = 0

        foot = tk.Frame(self.root, bg=BG, padx=32, pady=12)
        foot.pack(fill="x")
        self.store_lbl = tk.Label(foot, text="", font=F["small"], fg=MUTED, bg=BG, anchor="w")
        self.store_lbl.pack(side="left")
        self.time_lbl = tk.Label(foot, text="", font=F["small"], fg=MUTED, bg=BG, anchor="e")
        self.time_lbl.pack(side="right")

    def _on_resize(self, e):
        self.canvas.itemconfigure(self._grid_win, width=e.width)
        cols = max(1, e.width // CARD_W)
        if cols != self._cols:
            self._cols = cols
            self._place_cards()

    def _place_cards(self):
        cols = max(1, self._cols)
        for c in range(6):
            self.grid.grid_columnconfigure(c, weight=1 if c < cols else 0, uniform="col" if c < cols else "")
        for i, card in enumerate(self.cards):
            card.grid(row=i // cols, column=i % cols, sticky="nsew", padx=(0, 16), pady=(0, 16))

    # data --------------------------------------------------------------
    def refresh(self):
        try:
            self.state = build_state(self.cfg, self.store, self.scanner, self.live)
            self._render()
        except Exception:
            log.exception("refresh failed")
        if self._scan_thread is not None and not self._scan_thread.is_alive():
            self._scan_thread = None
            self.scan_btn.configure(state="normal", text="Scan now")
        self.root.after(REFRESH_MS, self.refresh)

    def scan_now(self):
        if self._scan_thread is not None:
            return
        self.scan_btn.configure(state="disabled", text="Scanning…")

        def work():
            with self.scan_lock:
                self.scanner.scan_once()
            self.live.poll_once()
        self._scan_thread = threading.Thread(target=work, daemon=True)
        self._scan_thread.start()

    # render ------------------------------------------------------------
    def _render(self):
        st, F = self.state, self.F
        self.machine_lbl.configure(text=", ".join(st["machines"]))

        for w in self.chips.winfo_children():
            w.destroy()
        self._chip(f"Tolerance ±{f_t(st['tolerance_c'])} °C", None)
        cal_err = st["errors"].get("calibrations")
        tmp_err = st["errors"].get("ACQ log") or st["errors"].get("live")
        sim = lambda k: st["sources"].get(k) == "mock"  # noqa: E731
        self._chip("Calibration files" + (" (sim)" if sim("calibrations") else ""),
                   "err" if cal_err else "sim" if sim("calibrations") else "ok")
        self._chip("ACQ log" + (" (sim)" if sim("temperature") else ""),
                   "err" if tmp_err else "sim" if sim("temperature") else "ok")
        live_txt = " · ".join(f"{k} {f_t(v['value_c'])} °C" for k, v in st["live"].items()) or "-"
        self._chip("Live: " + live_txt, None)

        for w in self.banners.winfo_children():
            w.destroy()
        msgs = [f"{k}: {v}" for k, v in st["errors"].items()]
        ages = [v["age_s"] for v in st["live"].values()]
        if ages and max(ages) < -30:
            msgs.append(f"Latest ACQ log line is {-max(ages)} s in the future: the ACQ clock is ahead of this PC. "
                        "Matched temperatures may be wrong. Check time sync (NTP).")
        if st["store"]["corrupt_lines"]:
            msgs.append(f"Store has {st['store']['corrupt_lines']} unreadable line(s); skipped. See app.log.")
        if not st["items"] and not st["errors"]:
            msgs.append("No calibration files found yet. Check sources.calibrations in config.json.")
        for m in msgs:
            tk.Label(self.banners, text=m, font=F["body"], fg=WARN_FG, bg=WARN_BG, anchor="w",
                     justify="left", wraplength=1400, padx=12, pady=8).pack(fill="x", pady=(0, 6))

        sig = json.dumps(st["items"], sort_keys=True, default=str)
        if sig != self._sig:
            self._sig = sig
            for c in self.cards:
                c.destroy()
            self.cards = [self._card(it) for it in st["items"]]
            self._place_cards()

        self.store_lbl.configure(text=f"{st['store']['records']} records in {st['store']['path']}  ·  "
                                      "stored values do not depend on source files")
        self.time_lbl.configure(text=f"Last scan {fmt_time(st['last_scan'])}  ·  "
                                     f"live log line {fmt_age(max(ages) if ages else None)}")

    def _chip(self, text, kind):
        F = self.F
        f = tk.Frame(self.chips, bg=BG, highlightthickness=1,
                     highlightbackground="#8a5a00" if kind == "err" else LINE)
        f.pack(side="left", padx=4)
        if kind:
            col = {"ok": GREEN, "sim": MUTED, "err": "#f0a020"}[kind]
            tk.Label(f, text="●", font=F["small"], fg=col, bg=BG).pack(side="left", padx=(10, 0))
        tk.Label(f, text=text, font=F["small_b"], fg=INK, bg=BG, padx=10, pady=6).pack(side="left")

    def _card(self, it):
        F, tol = self.F, self.state["tolerance_c"]
        border = GREEN if it["status"] == "in_band" else LINE
        card = tk.Frame(self.grid, bg=PANEL, highlightthickness=1, highlightbackground=border,
                        padx=22, pady=18, cursor="hand2")

        top = tk.Frame(card, bg=PANEL)
        top.pack(fill="x")
        tk.Label(top, text=it["lens"] or it["label"], font=F["lens"], fg=INK, bg=PANEL).pack(side="left")
        tk.Label(top, text=f"{it['kind']}\n{it['camera']}", font=F["small_b"], fg=MUTED, bg=PANEL,
                 justify="right").pack(side="right")

        head = next((c for c in it["channels"] if c["channel"] == it["headline"]), None)
        big = tk.Frame(card, bg=PANEL)
        big.pack(fill="x", pady=(6, 8))
        if head:
            tk.Label(big, text=sgn(head["delta_c"]), font=F["big"], fg=INK, bg=PANEL).pack(side="left")
            tk.Label(big, text=" °C", font=F["unit"], fg=INK, bg=PANEL).pack(side="left", anchor="s", pady=(0, 14))
            tk.Label(big, text="  " + head["channel"], font=F["small_b"], fg=HL, bg=PANEL).pack(side="left", anchor="s", pady=(0, 16))
        else:
            txt = {"pending": "Pending", "never_run": "No record"}.get(it["status"], "No live data")
            tk.Label(big, text=txt, font=F["unit"], fg=MUTED, bg=PANEL).pack(side="left", pady=12)

        for c in it["channels"]:
            self._chan_row(card, c, tol)

        pill_kind, pill_txt = {
            "in_band": ("in", "In band · conditions match"),
            "out_band": ("out", (f"Out of band · {'cool' if head and head['delta_c'] > 0 else 'heat'} "
                                 f"{f_t(abs(head['delta_c']))} °C") if head else "Out of band"),
            "pending": ("wait", "Waiting for temperature log"),
            "stale_live": ("wait", "Live reading is stale"),
            "no_live": ("wait", "No live data"),
            "never_run": ("wait", "Calibration file not found"),
        }[it["status"]]
        bg, fg = PILL[pill_kind]
        tk.Label(card, text=pill_txt, font=F["bold"], bg=bg, fg=fg, padx=14, pady=6).pack(anchor="w", pady=(10, 6))
        tk.Label(card, text="Last run  " + fmt_time(it["last_event"]), font=F["small_b"], fg=MUTED, bg=PANEL).pack(anchor="w")

        bind_tree(card, "<Button-1>", lambda e, it=it: self.open_detail(it))
        return card

    def _chan_row(self, card, c, tol):
        F = self.F
        row = tk.Frame(card, bg=PANEL)
        row.pack(fill="x", pady=(4, 0))
        tk.Label(row, text=c["channel"], width=7, anchor="w", font=F["small_b"], fg=MUTED, bg=PANEL).pack(side="left")
        r = c["record"]
        if r and c["live_c"] is not None:
            txt = f"Calibrated {f_t(r['temp_c'])} °C  ·  live {f_t(c['live_c'])} °C  ·  Δ {sgn(c['delta_c'])}"
            col = INK
        elif r:
            txt, col = f"Calibrated {f_t(r['temp_c'])} °C  ·  live unavailable", INK
        elif c["pending"]:
            txt, col = c["pending"]["reason"], MUTED
        else:
            txt, col = "no record", MUTED
        tk.Label(row, text=txt, font=F["body"], fg=col, bg=PANEL, anchor="w").pack(side="left", fill="x")
        if r and c["live_c"] is not None:
            DeltaBar(card, r["temp_c"], c["live_c"], tol).pack(fill="x", padx=(62, 0), pady=(2, 2))
        if c["status"] == "stale_live":
            tk.Label(card, text="live reading " + fmt_age(c["live_age_s"]), font=F["small_b"], fg=WARN_FG,
                     bg=PANEL).pack(anchor="w", padx=(62, 0))
        if c["newer_run_pending"]:
            tk.Label(card, text="newer run waiting: " + c["pending"]["reason"], font=F["small_b"], fg=HL,
                     bg=PANEL).pack(anchor="w", padx=(62, 0))

    # detail ------------------------------------------------------------
    def open_detail(self, it):
        F = self.F
        win = tk.Toplevel(self.root, bg=PANEL)
        win.title(f"{it['label']} · {it['camera']}")
        win.transient(self.root)
        win.geometry("+%d+%d" % (self.root.winfo_rootx() + 120, self.root.winfo_rooty() + 120))
        pad = tk.Frame(win, bg=PANEL, padx=28, pady=22)
        pad.pack(fill="both", expand=True)
        tk.Label(pad, text=f"{it['label']} · {it['camera']}", font=F["h"], fg=INK, bg=PANEL).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        rows = [("Calibration file", it["path"]), ("Last run (file time)", fmt_time(it["last_event"]))]
        for c in it["channels"]:
            r = c["record"]
            if r:
                off = r["sample_offset_s"]
                rows.append((f"{c['channel']} at run",
                             f"{f_t(r['temp_c'])} °C  ·  log line {fmt_time(r['sample_time'])} ({'+' if off >= 0 else ''}{off} s)"))
        rows.append(("Live", "  ·  ".join(f"{c['channel']} {f_t(c['live_c'])} °C ({fmt_age(c['live_age_s'])})"
                                             for c in it["channels"])))
        for i, (k, v) in enumerate(rows, start=1):
            tk.Label(pad, text=k, font=F["body"], fg=MUTED, bg=PANEL, anchor="nw").grid(row=i, column=0, sticky="nw", padx=(0, 18), pady=2)
            tk.Label(pad, text=v, font=F["body"], fg=INK, bg=PANEL, anchor="w", justify="left",
                     wraplength=640).grid(row=i, column=1, sticky="w", pady=2)

        hist = history(self.store, it["key"])
        n = len(rows) + 1
        tk.Label(pad, text="Stored history", font=F["h"], fg=INK, bg=PANEL).grid(row=n, column=0, columnspan=2, sticky="w", pady=(16, 6))
        style = ttk.Style(win)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Dark.Treeview", background=PANEL, fieldbackground=PANEL, foreground=INK,
                        rowheight=26, font=F["body"], borderwidth=0)
        style.configure("Dark.Treeview.Heading", background=GREEN, foreground=INK, font=F["body"], relief="flat")
        style.map("Dark.Treeview.Heading", background=[("active", GREEN)])
        cols = ("run", "channel", "temp", "offset", "stored")
        tv = ttk.Treeview(pad, columns=cols, show="headings", height=min(max(len(hist), 2), 10), style="Dark.Treeview")
        for col, title, w in zip(cols, ("Run", "Channel", "Temp", "Log offset", "Stored"), (190, 90, 80, 100, 190)):
            tv.heading(col, text=title, anchor="w")
            tv.column(col, width=w, anchor="w")
        for h in hist:
            off = h["sample_offset_s"]
            tv.insert("", "end", values=(fmt_time(h["event_time"]), h["channel"], f"{f_t(h['temp_c'])} °C",
                                         f"{'+' if off >= 0 else ''}{off} s", fmt_time(h["written_at"])))
        tv.grid(row=n + 1, column=0, columnspan=2, sticky="we")
        tk.Button(pad, text="Close", font=F["bold"], fg=INK, bg=LINE, relief="flat", padx=18, pady=6,
                  activebackground="#2c6791", activeforeground=INK, command=win.destroy).grid(
            row=n + 2, column=1, sticky="e", pady=(14, 0))
        win.bind("<Escape>", lambda e: win.destroy())
        return win
