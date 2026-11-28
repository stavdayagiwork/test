"""Native desktop window (tkinter). No network port, no browser.

Layout: a side list of calibration families (e.g. MicronToRow). Hovering a
family shows all its lenses on the right as compact rows: delta from the
calibration temperature, per-channel tolerance bars, and a "Same conditions
as calibration" indicator when every channel is within tolerance.

No flicker: widgets are created once and then updated in place. Rebuilds
happen only when the set of families or lenses changes. Background threads
(scanner, live poller) never touch tkinter; the UI pulls a fresh view model
from app.state on a timer.
"""
from __future__ import annotations

import logging
import os
import threading
import tkinter as tk
from collections import OrderedDict
from datetime import datetime
from tkinter import font as tkfont
from tkinter import ttk

from .prefs import Prefs
from .scanner import LivePoller, Scanner
from .state import build_state, history
from .store import RecordStore

log = logging.getLogger(__name__)

BG = "#000000"
PANEL = "#060a0d"
PANEL_HI = "#0b1520"
LINE = "#17314f"
INK = "#ffffff"
MUTED = "#989998"
GREEN = "#007668"
HL = "#d1e9b9"
WARN_BG = "#1f1600"
WARN_FG = "#f0c060"
PILL = {"in": ("#a7d47c", "#000000"), "out": ("#2c6791", "#ffffff"), "wait": ("#d0d0d0", "#000000")}
SPECTRUM = [(0.0, "#b7e391"), (0.17, "#58c993"), (0.46, "#256262"), (1.0, "#122f51")]
REFRESH_MS = 2000
SAME = "Same conditions as calibration"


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
    widget.bind(seq, fn, add="+")
    for ch in widget.winfo_children():
        bind_tree(ch, seq, fn)


def set_text(widget, text, **kw):
    """configure only when something changed (avoids needless redraws)."""
    cur = {"text": widget.cget("text")}
    for k in kw:
        cur[k] = widget.cget(k)
    new = {"text": text, **kw}
    if cur != new:
        widget.configure(**new)


def category_of(it):
    return f"{it['group']}|{it['camera']}|{it['kind']}"


CHANNEL_ORDER = ["CCS", "2D", "Color Verification", "CTS", "IR", "TDI"]


def pill_for(it):
    """(kind, text) for a lens."""
    head = next((c for c in it["channels"] if c["channel"] == it["headline"]), None)
    st = it["status"]
    if st == "in_band":
        return "in", SAME
    if st == "out_band":
        if head:
            return "out", f"Not at calibration conditions · {'cool' if head['delta_c'] > 0 else 'heat'} {f_t(abs(head['delta_c']))} °C"
        return "out", "Not at calibration conditions"
    return "wait", {"pending": "Waiting for temperature log", "stale_live": "Live reading is stale",
                    "no_temp_source": "No temperature source for this channel yet",
                    "no_live": "No live data", "never_run": "Calibration file not found"}[st]


# ---------------------------------------------------------------- bar

class DeltaBar(tk.Canvas):
    """Spectrum track, tolerance capsule around the calibrated value,
    tick at the calibrated value, white disc at the live value."""

    def __init__(self, parent, **kw):
        super().__init__(parent, height=24, bg=PANEL, highlightthickness=0, **kw)
        self.vals = None
        self._drawn = None
        self.bind("<Configure>", lambda e: self.draw(force=True))

    def set(self, cal, live, tol):
        self.vals = None if cal is None or live is None else (cal, live, tol)
        self.draw()

    def draw(self, force=False):
        w = max(self.winfo_width(), 50)
        key = (self.vals, w)
        if not force and key == self._drawn:
            return
        self._drawn = key
        self.delete("all")
        if self.vals is None:
            return
        cal, live, tol = self.vals
        lo = int(min(cal - tol, live)) - 2
        hi = int(max(cal + tol, live)) + 3
        x = lambda v: 10 + (v - lo) / (hi - lo) * (w - 20)  # noqa: E731
        n = 48
        for i in range(n):
            x0, x1 = 10 + i * (w - 20) / n, 10 + (i + 1) * (w - 20) / n
            self.create_line(x0, 12, x1 + 1, 12, fill=_lerp_color(SPECTRUM, i / (n - 1)), width=4)
        bx0, bx1 = x(cal - tol), x(cal + tol)
        r = 8
        self.create_arc(bx0, 4, bx0 + 2 * r, 20, start=90, extent=180, style="arc", outline=HL)
        self.create_arc(bx1 - 2 * r, 4, bx1, 20, start=-90, extent=180, style="arc", outline=HL)
        self.create_line(bx0 + r, 4, bx1 - r, 4, fill=HL)
        self.create_line(bx0 + r, 20, bx1 - r, 20, fill=HL)
        cx = x(cal)
        self.create_line(cx, 1, cx, 23, fill=HL, width=2)
        lx = x(live)
        self.create_oval(lx - 8, 4, lx + 8, 20, fill=INK, outline=INK)


# ---------------------------------------------------------------- family tile (side list)

class FamilyTile(tk.Frame):
    def __init__(self, parent, app, cat_key, F):
        super().__init__(parent, bg=PANEL, highlightthickness=1, highlightbackground=LINE,
                         padx=16, pady=12, cursor="hand2")
        self.app, self.key = app, cat_key
        top = tk.Frame(self, bg=PANEL)
        top.pack(fill="x")
        self.dot = tk.Label(top, text="●", font=F["body"], fg=MUTED, bg=PANEL)
        self.dot.pack(side="left")
        self.name = tk.Label(top, text="", font=F["h"], fg=INK, bg=PANEL)
        self.name.pack(side="left", padx=(6, 0))
        self.count = tk.Label(top, text="", font=F["small_b"], fg=MUTED, bg=PANEL)
        self.count.pack(side="right")
        self.summary = tk.Label(self, text="", font=F["small"], fg=MUTED, bg=PANEL, anchor="w", justify="left")
        self.summary.pack(fill="x", pady=(4, 0))
        self.bar = tk.Canvas(self, height=6, bg=PANEL, highlightthickness=0)
        self.bar.pack(fill="x", pady=(8, 0))
        self._bar_key = None
        bind_tree(self, "<Enter>", lambda e: app.select(self.key))
        bind_tree(self, "<Button-1>", lambda e: app.select(self.key))

    def update_from(self, kind, camera, items, n_hidden, selected):
        n = len(items)
        same = sum(1 for i in items if i["status"] == "in_band")
        out = sum(1 for i in items if i["status"] == "out_band")
        other = n - same - out
        set_text(self.name, kind)
        set_text(self.count, f"{n} lens{'es' if n != 1 else ''}" + (f"  (+{n_hidden} hidden)" if n_hidden else ""))
        no_src = n > 0 and all(i["status"] == "no_temp_source" for i in items)
        parts = (["no temperature source yet"] if no_src else
                 [f"{same}/{n} at calibration conditions"] if n else ["all lenses hidden"])
        if out:
            parts.append(f"{out} not")
        if other and not no_src:
            parts.append(f"{other} pending / no data")
        set_text(self.summary, camera + "\n" + " · ".join(parts))
        dot = MUTED if n == 0 else GREEN if same == n else "#2c6791" if out else MUTED
        set_text(self.dot, "●", fg=dot)
        bg = PANEL_HI if selected else PANEL
        border = HL if selected else LINE
        if self.cget("bg") != bg or self.cget("highlightbackground") != border:
            self.configure(bg=bg, highlightbackground=border)
            for w in (self, *self.winfo_children()):
                for ch in (w, *w.winfo_children()):
                    try:
                        ch.configure(bg=bg)
                    except tk.TclError:
                        pass
        key = (same, out, other, self.bar.winfo_width(), bg)
        if key != self._bar_key:
            self._bar_key = key
            self.bar.delete("all")
            w = max(self.bar.winfo_width(), 50)
            x = 0
            for cnt, col in ((same, "#a7d47c"), (out, "#2c6791"), (other, "#3a3f44")):
                if cnt:
                    x1 = x + w * cnt / n
                    self.bar.create_rectangle(x, 0, x1, 6, fill=col, outline="")
                    x = x1


# ---------------------------------------------------------------- lens row (right panel)

class LensRow(tk.Frame):
    def __init__(self, parent, app, item, F):
        super().__init__(parent, bg=PANEL, highlightthickness=1, highlightbackground=LINE,
                         padx=20, pady=14, cursor="hand2")
        self.app, self.key, self.F = app, item["key"], F
        # line 1: lens | delta | (spacer) | status pill + last run
        self.grid_columnconfigure(2, weight=1)
        self.lens = tk.Label(self, text="", font=F["lens"], fg=INK, bg=PANEL, width=6, anchor="w")
        self.lens.grid(row=0, column=0, sticky="w")
        dbox = tk.Frame(self, bg=PANEL)
        dbox.grid(row=0, column=1, sticky="w")
        self.delta = tk.Label(dbox, text="", font=F["big"], fg=INK, bg=PANEL, anchor="w")
        self.delta.pack(side="left")
        self.delta_tag = tk.Label(dbox, text="", font=F["small_b"], fg=HL, bg=PANEL, anchor="w")
        self.delta_tag.pack(side="left", padx=(8, 0), anchor="s", pady=(0, 10))
        right = tk.Frame(self, bg=PANEL)
        right.grid(row=0, column=3, sticky="e")
        self.pill = tk.Label(right, text="", font=F["bold"], padx=14, pady=6)
        self.pill.pack(anchor="e")
        self.last = tk.Label(right, text="", font=F["small_b"], fg=MUTED, bg=PANEL)
        self.last.pack(anchor="e", pady=(6, 0))
        # line 2: one line per channel across the full width: name | text | bar
        chans = tk.Frame(self, bg=PANEL)
        chans.grid(row=1, column=0, columnspan=4, sticky="we", pady=(8, 0))
        chans.grid_columnconfigure(2, weight=1, minsize=160)
        self.ch = {}
        for i, c in enumerate(item["channels"]):
            tk.Label(chans, text=c["channel"], font=F["small_b"], fg=MUTED, bg=PANEL, width=7,
                     anchor="w").grid(row=i, column=0, sticky="w")
            txt = tk.Label(chans, text="", font=F["body"], fg=INK, bg=PANEL, anchor="w", width=46)
            txt.grid(row=i, column=1, sticky="w", padx=(0, 12))
            bar = DeltaBar(chans)
            bar.grid(row=i, column=2, sticky="we", pady=2)
            self.ch[c["channel"]] = (txt, bar)
        self.note = tk.Label(self, text="", font=F["small_b"], fg=WARN_FG, bg=PANEL, justify="left", anchor="w")
        self.note.grid(row=2, column=0, columnspan=4, sticky="w")
        bind_tree(self, "<Button-1>", lambda e: app.open_detail_key(self.key))
        # Created after bind_tree so clicking it does not also open the detail view.
        self.hide_btn = tk.Button(right, text="Hide", font=F["small_b"], fg=MUTED, bg=PANEL,
                                  activebackground=LINE, activeforeground=INK, relief="flat",
                                  padx=10, pady=2, cursor="hand2", bd=0,
                                  command=lambda: app.toggle_hidden(self.key))
        self.hide_btn.pack(anchor="e", pady=(6, 0))

    def update_from(self, it, tol, hidden=False):
        set_text(self.hide_btn, "Unhide" if hidden else "Hide")
        set_text(self.lens, it["lens"] or it["label"], fg=MUTED if hidden else INK)
        head = next((c for c in it["channels"] if c["channel"] == it["headline"]), None)
        if head:
            set_text(self.delta, sgn(head["delta_c"]) + "°", fg=INK)
            set_text(self.delta_tag, "Δ " + head["channel"])
        else:
            set_text(self.delta, "–", fg=MUTED)
            set_text(self.delta_tag, "")
        for c in it["channels"]:
            if c["channel"] not in self.ch:
                continue
            txt, bar = self.ch[c["channel"]]
            r = c["record"]
            if r and c["live_c"] is not None:
                s, col = (f"Calibrated {f_t(r['temp_c'])} °C  ·  live {f_t(c['live_c'])} °C  ·  "
                          f"Δ {sgn(c['delta_c'])}"), INK
            elif r:
                s, col = f"Calibrated {f_t(r['temp_c'])} °C  ·  live unavailable", INK
            elif c["pending"]:
                s, col = c["pending"]["reason"], MUTED
            else:
                s, col = "no record", MUTED
            set_text(txt, s, fg=col)
            bar.set(r["temp_c"] if r else None, c["live_c"], tol)
        kind, text = pill_for(it)
        bg, fg = PILL[kind]
        set_text(self.pill, text, bg=bg, fg=fg)
        set_text(self.last, "Last run  " + fmt_time(it["last_event"]))
        notes = []
        for c in it["channels"]:
            if c["status"] == "stale_live":
                notes.append(f"{c['channel']} live reading {fmt_age(c['live_age_s'])}")
            if c["newer_run_pending"]:
                notes.append("newer run waiting for temperature")
        set_text(self.note, "\n".join(dict.fromkeys(notes)))
        border = GREEN if it["status"] == "in_band" else LINE
        if self.cget("highlightbackground") != border:
            self.configure(highlightbackground=border)


# ---------------------------------------------------------------- app

class App:
    def __init__(self, root: tk.Tk, cfg: dict, store: RecordStore, scanner: Scanner,
                 live: LivePoller, scan_lock: threading.Lock):
        self.root, self.cfg, self.store, self.scanner, self.live = root, cfg, store, scanner, live
        self.scan_lock = scan_lock
        self.state = None
        self._scan_thread = None
        self.tiles: "OrderedDict[str, FamilyTile]" = OrderedDict()
        self.rows: "OrderedDict[str, LensRow]" = OrderedDict()
        self.selected = None
        self._rows_for = None
        self._banner_msgs = None
        self._chip_sig = None
        self.show_hidden = False
        self.prefs = Prefs(os.path.join(os.path.dirname(cfg["store_path"]), "ui_prefs.json"))
        fam = pick_family(root)
        self.F = {
            "brand": (fam, 15, "bold"), "title": (fam, 26), "lens": (fam, 24), "big": (fam, 34),
            "h": (fam, 13, "bold"), "h2": (fam, 20), "body": (fam, 11), "bold": (fam, 11, "bold"),
            "small": (fam, 9), "small_b": (fam, 9, "bold"),
        }
        root.title("Return to Calibration")
        root.configure(bg=BG)
        root.minsize(1100, 640)
        self._build()
        self._tick()

    # layout ------------------------------------------------------------
    def _build(self):
        F = self.F
        head = tk.Frame(self.root, bg=BG, padx=32, pady=18)
        head.pack(fill="x")
        tk.Label(head, text="CAMTEK", font=F["brand"], fg=INK, bg=BG).pack(side="left")
        tk.Label(head, text="   Return", font=F["title"], fg=GREEN, bg=BG, padx=0).pack(side="left")
        tk.Label(head, text=" to Calibration", font=F["title"], fg=INK, bg=BG, padx=0).pack(side="left")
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
        body.pack(fill="both", expand=True, padx=32, pady=(4, 0))

        side = tk.Frame(body, bg=BG, width=330)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="CHANNELS", font=F["small_b"], fg=MUTED, bg=BG, anchor="w").pack(fill="x", pady=(0, 8))
        self.side_canvas = tk.Canvas(side, bg=BG, highlightthickness=0)
        self.side_canvas.pack(fill="both", expand=True)
        self.side_list = tk.Frame(self.side_canvas, bg=BG)
        self._side_win = self.side_canvas.create_window(0, 0, window=self.side_list, anchor="nw")
        self.side_list.bind("<Configure>", lambda e: self.side_canvas.configure(scrollregion=self.side_canvas.bbox("all")))
        self.side_canvas.bind("<Configure>", lambda e: self.side_canvas.itemconfigure(self._side_win, width=e.width))
        self.section_lbls = []

        main = tk.Frame(body, bg=BG)
        main.pack(side="left", fill="both", expand=True, padx=(24, 0))
        mhead = tk.Frame(main, bg=BG)
        mhead.pack(fill="x", pady=(0, 10))
        self.fam_title = tk.Label(mhead, text="", font=F["h2"], fg=INK, bg=BG)
        self.fam_title.pack(side="left")
        self.fam_summary = tk.Label(mhead, text="", font=F["bold"], bg=BG, fg=MUTED)
        self.fam_summary.pack(side="left", padx=(16, 0))
        self.show_hidden_btn = tk.Button(mhead, text="", font=F["small_b"], fg=INK, bg=LINE,
                                         activebackground="#2c6791", activeforeground=INK, relief="flat",
                                         padx=12, pady=4, cursor="hand2", command=self.toggle_show_hidden)
        self.show_hidden_btn.pack(side="right")

        wrap = tk.Frame(main, bg=BG)
        wrap.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.list = tk.Frame(self.canvas, bg=BG)
        self._list_win = self.canvas.create_window(0, 0, window=self.list, anchor="nw")
        self.list.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._list_win, width=e.width - 12))
        self.root.bind_all("<MouseWheel>", self._on_wheel)

        foot = tk.Frame(self.root, bg=BG, padx=32, pady=12)
        foot.pack(fill="x")
        self.store_lbl = tk.Label(foot, text="", font=F["small"], fg=MUTED, bg=BG, anchor="w")
        self.store_lbl.pack(side="left")
        self.time_lbl = tk.Label(foot, text="", font=F["small"], fg=MUTED, bg=BG, anchor="e")
        self.time_lbl.pack(side="right")

    def _on_wheel(self, e):
        w = self.root.winfo_containing(e.x_root, e.y_root)
        target = self.canvas
        while w is not None:
            if w is self.side_canvas:
                target = self.side_canvas
                break
            w = getattr(w, "master", None)
        target.yview_scroll(int(-e.delta / 120), "units")

    # data --------------------------------------------------------------
    def _tick(self):
        self.root.after(REFRESH_MS, self._tick)
        self.refresh()

    def refresh(self):
        try:
            self.state = build_state(self.cfg, self.store, self.scanner, self.live)
            self._render()
        except Exception:
            log.exception("refresh failed")
        if self._scan_thread is not None and not self._scan_thread.is_alive():
            self._scan_thread = None
            self.scan_btn.configure(state="normal", text="Scan now")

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

    def select(self, cat_key):
        if cat_key != self.selected:
            self.selected = cat_key
            self._render()

    def groups(self):
        g: "OrderedDict[str, list]" = OrderedDict()
        for it in self.state["items"]:
            g.setdefault(category_of(it), []).append(it)
        return g

    def is_hidden(self, it):
        return self.prefs.is_hidden(it["key"], it["last_event"])

    def toggle_hidden(self, key):
        it = next((i for i in self.state["items"] if i["key"] == key), None)
        if it is None:
            return
        try:
            if self.is_hidden(it):
                self.prefs.unhide(key)
            else:
                self.prefs.hide(key, it["last_event"])
        except OSError as e:
            log.warning("could not save hidden lenses: %s", e)
        self._render()

    def toggle_show_hidden(self):
        self.show_hidden = not self.show_hidden
        self._render()

    # render (in place) -------------------------------------------------
    def _render(self):
        st, F = self.state, self.F
        set_text(self.machine_lbl, ", ".join(st["machines"]))
        self._render_chips()
        self._render_banners()

        groups = self.groups()
        if set(groups) != set(self.tiles):          # order differs on purpose (channel order)
            for t in (*self.tiles.values(), *self.section_lbls):
                t.destroy()
            self.tiles, self.section_lbls = OrderedDict(), []
            # One section per machine channel, known channels first in fixed order.
            by_ch = OrderedDict()
            for k, its in groups.items():
                by_ch.setdefault(its[0]["group"], []).append(k)
            order = sorted(by_ch, key=lambda g: (CHANNEL_ORDER.index(g) if g in CHANNEL_ORDER else 99, g))
            for g in order:
                lbl = tk.Label(self.side_list, text=g, font=F["h"], fg=HL, bg=BG, anchor="w")
                lbl.pack(fill="x", pady=(6, 6))
                self.section_lbls.append(lbl)
                for k in by_ch[g]:
                    t = FamilyTile(self.side_list, self, k, F)
                    t.pack(fill="x", pady=(0, 8))
                    self.tiles[k] = t
        if self.selected not in groups:
            # Prefer the first family that has temperature data.
            with_temp = [k for k in self.tiles if any(i["channels"] for i in groups[k])]
            self.selected = (with_temp or list(self.tiles) or [None])[0]
        hidden = {it["key"] for it in st["items"] if self.is_hidden(it)}
        for k, all_items in groups.items():
            vis = [i for i in all_items if i["key"] not in hidden]
            self.tiles[k].update_from(all_items[0]["kind"], all_items[0]["camera"], vis,
                                      len(all_items) - len(vis), k == self.selected)

        all_items = groups.get(self.selected, [])
        vis = [i for i in all_items if i["key"] not in hidden]
        n_hid = len(all_items) - len(vis)
        shown = all_items if self.show_hidden else vis
        sig = [(i["key"], i["key"] in hidden) for i in shown]
        if (self.selected, sig) != self._rows_for:
            self._rows_for = (self.selected, sig)
            for r in self.rows.values():
                r.destroy()
            self.rows = OrderedDict((i["key"], LensRow(self.list, self, i, F)) for i in shown)
            for r in self.rows.values():
                r.pack(fill="x", pady=(0, 10))
            self.canvas.yview_moveto(0)
        tol = st["tolerance_c"]
        for it in shown:
            self.rows[it["key"]].update_from(it, tol, hidden=it["key"] in hidden)

        if self.show_hidden:
            set_text(self.show_hidden_btn, f"Hide hidden ({n_hid})", state="normal")
        else:
            set_text(self.show_hidden_btn, f"Show hidden ({n_hid})", state="normal" if n_hid else "disabled")

        if all_items:
            set_text(self.fam_title, f"{all_items[0]['group']}  ·  {all_items[0]['kind']}  ·  {all_items[0]['camera']}")
            same = sum(1 for i in vis if i["status"] == "in_band")
            if not vis:
                set_text(self.fam_summary, "All lenses in this family are hidden", fg=MUTED)
            elif all(i["status"] == "no_temp_source" for i in vis):
                set_text(self.fam_summary, "No temperature source for this channel yet", fg=MUTED)
            elif same == len(vis):
                set_text(self.fam_summary, f"All {len(vis)} lenses: {SAME}", fg=HL)
            else:
                set_text(self.fam_summary, f"{same} of {len(vis)} lenses at calibration conditions", fg=MUTED)
        else:
            set_text(self.fam_title, "No calibrations found")
            set_text(self.fam_summary, "", fg=MUTED)

        ages = [v["age_s"] for v in st["live"].values()]
        set_text(self.store_lbl, f"{st['store']['records']} records in {st['store']['path']}  ·  "
                                 "stored values do not depend on source files")
        set_text(self.time_lbl, f"Last scan {fmt_time(st['last_scan'])}  ·  "
                                f"live log line {fmt_age(max(ages) if ages else None)}")

    def _render_chips(self):
        st, F = self.state, self.F
        sim = lambda k: st["sources"].get(k) == "mock"  # noqa: E731
        cal_err = st["errors"].get("calibrations")
        tmp_err = st["errors"].get("ACQ log") or st["errors"].get("live")
        order = list(self.cfg.get("channels", []))
        live_items = sorted(st["live"].items(), key=lambda kv: (order.index(kv[0]) if kv[0] in order else 99, kv[0]))
        live_txt = " · ".join(f"{k} {f_t(v['value_c'])} °C" for k, v in live_items) or "-"
        chips = [
            (f"Tolerance ±{f_t(st['tolerance_c'])} °C", None),
            ("Calibration files" + (" (sim)" if sim("calibrations") else ""),
             "err" if cal_err else "sim" if sim("calibrations") else "ok"),
            ("ACQ log" + (" (sim)" if sim("temperature") else ""),
             "err" if tmp_err else "sim" if sim("temperature") else "ok"),
            ("CTS live: " + live_txt, None),
        ]
        kinds = [k for _, k in chips]
        if kinds != self._chip_sig:          # structure changed: build once
            self._chip_sig = kinds
            for w in self.chips.winfo_children():
                w.destroy()
            self._chip_widgets = []
            for _, kind in chips:
                f = tk.Frame(self.chips, bg=BG, highlightthickness=1,
                             highlightbackground="#8a5a00" if kind == "err" else LINE)
                f.pack(side="left", padx=4)
                if kind:
                    col = {"ok": GREEN, "sim": MUTED, "err": "#f0a020"}[kind]
                    tk.Label(f, text="●", font=F["small"], fg=col, bg=BG).pack(side="left", padx=(10, 0))
                lbl = tk.Label(f, text="", font=F["small_b"], fg=INK, bg=BG, padx=10, pady=6)
                lbl.pack(side="left")
                self._chip_widgets.append(lbl)
        for (text, _), lbl in zip(chips, self._chip_widgets):
            set_text(lbl, text)

    def _render_banners(self):
        st, F = self.state, self.F
        msgs = [f"{k}: {v}" for k, v in st["errors"].items()]
        ages = [v["age_s"] for v in st["live"].values()]
        if ages and max(ages) < -30:
            msgs.append("Latest ACQ log line is in the future: the ACQ clock is ahead of this PC. "
                        "Matched temperatures may be wrong. Check time sync (NTP).")
        if st["store"]["corrupt_lines"]:
            msgs.append(f"Store has {st['store']['corrupt_lines']} unreadable line(s); skipped. See app.log.")
        if not st["items"] and not st["errors"]:
            msgs.append("No calibration files found yet. Check sources.calibrations in config.json.")
        if msgs == self._banner_msgs:
            return
        self._banner_msgs = msgs
        for w in self.banners.winfo_children():
            w.destroy()
        for m in msgs:
            tk.Label(self.banners, text=m, font=F["body"], fg=WARN_FG, bg=WARN_BG, anchor="w",
                     justify="left", wraplength=1400, padx=12, pady=8).pack(fill="x", pady=(0, 6))

    # detail ------------------------------------------------------------
    def open_detail_key(self, key):
        it = next((i for i in self.state["items"] if i["key"] == key), None)
        return self.open_detail(it) if it else None

    def open_detail(self, it):
        F = self.F
        win = tk.Toplevel(self.root, bg=PANEL)
        win.title(f"{it['label']} · {it['camera']}")
        win.transient(self.root)
        win.geometry("+%d+%d" % (self.root.winfo_rootx() + 120, self.root.winfo_rooty() + 120))
        pad = tk.Frame(win, bg=PANEL, padx=28, pady=22)
        pad.pack(fill="both", expand=True)
        tk.Label(pad, text=f"{it['label']} · {it['camera']}", font=F["h"], fg=INK, bg=PANEL).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        kind, text = pill_for(it)
        bg, fg = PILL[kind]
        tk.Label(pad, text=text, font=F["bold"], bg=bg, fg=fg, padx=14, pady=6).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 12))
        rows = [("Calibration file", it["path"]), ("Last run (file time)", fmt_time(it["last_event"]))]
        for c in it["channels"]:
            r = c["record"]
            if r:
                off = r["sample_offset_s"]
                rows.append((f"{c['channel']} at run",
                             f"{f_t(r['temp_c'])} °C  ·  log line {fmt_time(r['sample_time'])} ({'+' if off >= 0 else ''}{off} s)"))
        rows.append(("Live", "  ·  ".join(f"{c['channel']} {f_t(c['live_c'])} °C ({fmt_age(c['live_age_s'])})"
                                             for c in it["channels"])))
        for i, (k, v) in enumerate(rows, start=2):
            tk.Label(pad, text=k, font=F["body"], fg=MUTED, bg=PANEL, anchor="nw").grid(row=i, column=0, sticky="nw", padx=(0, 18), pady=2)
            tk.Label(pad, text=v, font=F["body"], fg=INK, bg=PANEL, anchor="w", justify="left",
                     wraplength=640).grid(row=i, column=1, sticky="w", pady=2)

        hist = history(self.store, it["key"])
        n = len(rows) + 2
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
