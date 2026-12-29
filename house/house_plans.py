#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
house_plans.py  -  version 1.1  (2026-12-29)
  v1.1: fixes after QA run 1 - facade alignment (W03, W05, W12, W13), sheet viewports
        inside the frame, title-block text inside its cell.  v1.0 is kept in ./versions
Concept design of a 2-storey, 220 sqm modern-rustic house.  ezdxf based.

CONCEPT DESIGN ONLY - NOT FOR PERMIT, NOT FOR CONSTRUCTION.

Stages (all cumulative, one model space, units = cm):
  1  floor plans (ground + upper)          -> house_plans.dxf
  2  four exterior elevations                (same file)
  3  two sections (A-A stairs+living, B-B carport)
  4  re-read the DXF, build door/window schedules, tag bubbles,
     six A1 sheets                          -> house_sheets.dxf
PNG previews are written to ./png
"""
import math
import os
import sys
import datetime
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from shapely.geometry import box, Polygon
from shapely.ops import unary_union

VERSION = "1.1"
PROJECT = "MODERN RUSTIC HOUSE 220 sqm"
DATE = "29.12.2026"
HERE = os.path.dirname(os.path.abspath(__file__))
PNG = os.path.join(HERE, "png")
APP = "HOUSE"

# --------------------------------------------------------------------------
# PARAMETERS (cm).  Source: requirements doc v1.0 + 10 rules, overridden where
# the owner gave explicit drawing instructions (marked OVERRIDE).
# --------------------------------------------------------------------------
T_EXT = 25          # OVERRIDE (rule 5 says 30)
T_INT = 10
T_MAMAD = 30        # rule 6
H_GF = 280          # OVERRIDE (rule 4 says 300)
H_UF = 260          # OVERRIDE (rule 4 says 280)
T_SLAB = 40         # rule 4 (slab incl. flooring)
F2F = H_GF + T_SLAB                 # 320
N_RISERS = 20       # rule 3
RISER = F2F / N_RISERS              # 16.0 (rule 3 says 17 -> conflict)
TREAD = 29          # rule 3
STAIR_W = 100       # rule 3
LANDING = 100       # rule 3
RAIL_H = 105        # rule 3
GRADE = -30         # ground level relative to +-0.00
FOUND = -110        # bottom of strip footings
EAVE = F2F + H_UF                   # 580 wall plate
PITCH = 34.0        # OVERRIDE (doc says 30 %)
TAN = math.tan(math.radians(PITCH))
ROOF_T = 20         # roof build-up, perpendicular
ROOF_V = ROOF_T / math.cos(math.radians(PITCH))   # vertical offset
OVERHANG = 40
GW, GD = 1000, 1200  # ground floor footprint
UW, UD = 1000, 1000  # upper floor footprint
RIDGE_STRUCT = EAVE + (UD / 2) * TAN
RIDGE_TOP = RIDGE_STRUCT + ROOF_V
PARAPET = F2F + 30
CAR = dict(x0=1000, x1=1550, y0=0, y1=550, clear=240, beam=25)
CAR_UNDER = GRADE + CAR["clear"]          # 210
CAR_TOP = CAR_UNDER + CAR["beam"]         # 235
PORCH = dict(x0=300, x1=600, y0=-150, col=20, col_h=250)
PORCH_TOP = PORCH["col_h"] + 150 * TAN    # at the wall

ST = dict(x0=765, x1=975, y0=25, y1=386)   # stair well (both floors)
ST_YL = ST["y0"] + LANDING                 # 125 end of landing

# origins in model space
O_G = (0, 0)
O_U = (3000, 0)
O_EL = {"front": (0, -2600), "rear": (2700, -2600),
        "left": (5300, -2600), "right": (7900, -2600)}
O_SA = (0, -5000)
O_SB = (2700, -5000)

# ------------------------------- walls ------------------------------------
WALLS = {
    "G": [
        ("ext", (360, 0, 1000, 25)), ("ext", (0, 1175, 1000, 1200)),
        ("ext", (0, 460, 25, 1175)), ("ext", (975, 25, 1000, 1175)),
        ("mamad", (0, 0, 360, 30)), ("mamad", (0, 430, 360, 460)),
        ("mamad", (0, 30, 30, 430)), ("mamad", (330, 30, 360, 430)),
        ("int", (535, 25, 545, 450)), ("int", (535, 450, 765, 460)),
        ("int", (545, 215, 755, 225)), ("int", (755, 25, 765, 450)),
        ("int", (805, 975, 815, 1175)), ("int", (815, 975, 975, 985)),
    ],
    "U": [
        ("ext", (0, 0, 1000, 25)), ("ext", (0, 975, 1000, 1000)),
        ("ext", (0, 25, 25, 975)), ("ext", (975, 25, 1000, 975)),
        ("int", (385, 25, 395, 455)), ("int", (525, 25, 535, 285)),
        ("int", (395, 285, 755, 295)), ("int", (25, 455, 765, 465)),
        ("int", (755, 25, 765, 455)), ("int", (25, 575, 975, 585)),
        ("int", (335, 585, 345, 975)), ("int", (655, 585, 665, 975)),
    ],
}


def R(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# name, polygon, kind (room=enclosed, open=open plan, circ=circulation,
# bed=bedroom, wet, stair), doc area
ROOMS = {
    "G": [
        ("MAMAD", R(30, 30, 330, 430), "room", 12),
        ("ENTRANCE FOYER", R(360, 25, 535, 460), "circ", 5),
        ("GUEST BATH", R(545, 25, 755, 215), "wet", 4),
        ("LAUNDRY", R(545, 225, 755, 450), "wet", 4),
        ("STAIRS", R(765, 25, 975, 386), "stair", 8),
        ("PASSAGE", [(675, 460), (765, 460), (765, 386), (975, 386),
                     (975, 560), (675, 560)], "open", 5),
        ("DINING", R(25, 460, 675, 700), "open", 14),
        ("LIVING ROOM", R(25, 700, 675, 1175), "open", 30),
        ("KITCHEN", [(675, 560), (975, 560), (975, 975), (805, 975),
                     (805, 1175), (675, 1175)], "open", 15),
        ("PANTRY", R(815, 985, 975, 1175), "room", 3),
    ],
    "U": [
        ("MASTER BEDROOM", R(25, 25, 385, 455), "bed", 15),
        ("WALK-IN CLOSET", R(395, 25, 525, 285), "room", 4),
        ("MASTER BATH", R(535, 25, 755, 285), "wet", 6),
        ("KIDS BATH", R(395, 295, 755, 455), "wet", 5),
        ("STAIRS", R(765, 25, 975, 386), "stair", 8),
        ("HALL + FAMILY", [(25, 465), (765, 465), (765, 386), (975, 386),
                           (975, 575), (25, 575)], "circ", 9),
        ("BEDROOM 2", R(25, 585, 335, 975), "bed", 12),
        ("BEDROOM 3", R(345, 585, 655, 975), "bed", 12),
        ("BEDROOM 4", R(665, 585, 975, 975), "bed", 12),
    ],
}

# tag, floor, rect, orient(h=wall along x / v=along y), hinge(lo/hi),
# swing(+1/-1 along the perpendicular axis), w, h, type, room, exterior side
DOORS = [
    ("D01", "G", (395, 0, 505, 25), "h", "lo", +1, 110, 220, "Entrance, single leaf", "ENTRANCE FOYER", "front"),
    ("D02", "G", (330, 250, 360, 330), "v", "lo", +1, 80, 200, "Mamad blast door, steel", "MAMAD", None),
    ("D03", "G", (535, 60, 545, 150), "v", "hi", +1, 90, 210, "Interior swing", "GUEST BATH", None),
    ("D04", "G", (535, 290, 545, 380), "v", "lo", +1, 90, 210, "Interior swing", "LAUNDRY", None),
    ("D05", "G", (850, 975, 940, 985), "h", "lo", -1, 90, 210, "Interior swing", "PANTRY", None),
    ("D06", "U", (280, 455, 370, 465), "h", "hi", -1, 90, 210, "Interior swing", "MASTER BEDROOM", None),
    ("D07", "U", (385, 100, 395, 190), "v", "lo", -1, 90, 210, "Interior swing", "WALK-IN CLOSET", None),
    ("D08", "U", (525, 150, 535, 240), "v", "lo", +1, 90, 210, "Interior swing", "MASTER BATH", None),
    ("D09", "U", (600, 455, 690, 465), "h", "lo", -1, 90, 210, "Interior swing", "KIDS BATH", None),
    ("D10", "U", (230, 575, 320, 585), "h", "hi", +1, 90, 210, "Interior swing", "BEDROOM 2", None),
    ("D11", "U", (360, 575, 450, 585), "h", "lo", +1, 90, 210, "Interior swing", "BEDROOM 3", None),
    ("D12", "U", (680, 575, 770, 585), "h", "lo", +1, 90, 210, "Interior swing", "BEDROOM 4", None),
]
# tag, floor, rect, orient, w, h, sill, type, room, side
WINDOWS = [
    ("W01", "G", (130, 0, 230, 30), "h", 100, 100, 100, "Mamad blast window", "MAMAD", "front"),
    ("W02", "G", (620, 0, 680, 25), "h", 60, 60, 150, "Tilt, frosted", "GUEST BATH", "front"),
    ("W03", "G", (0, 475, 25, 565), "v", 90, 215, 0, "French window, fixed + tilt", "DINING", "left"),
    ("W04", "G", (0, 850, 25, 1050), "v", 200, 120, 100, "Sliding", "LIVING ROOM", "left"),
    ("W05", "G", (255, 1175, 655, 1200), "h", 400, 240, 0, "Sliding vitrine (glazed door)", "LIVING ROOM", "rear"),
    ("W06", "G", (975, 640, 1000, 820), "v", 180, 105, 105, "Sliding", "KITCHEN", "right"),
    ("W07", "U", (80, 0, 280, 25), "h", 200, 110, 105, "Sliding", "MASTER BEDROOM", "front"),
    ("W08", "U", (620, 0, 680, 25), "h", 60, 60, 150, "Tilt, frosted", "MASTER BATH", "front"),
    ("W09", "U", (820, 0, 920, 25), "h", 100, 100, 105, "Fixed", "STAIRS", "front"),
    ("W10", "U", (0, 480, 25, 560), "v", 80, 110, 105, "Casement", "HALL + FAMILY", "left"),
    ("W11", "U", (975, 430, 1000, 530), "v", 100, 110, 105, "Casement", "HALL + FAMILY", "right"),
    ("W12", "U", (50, 975, 200, 1000), "h", 150, 110, 105, "Sliding", "BEDROOM 2", "rear"),
    ("W13", "U", (380, 975, 530, 1000), "h", 150, 110, 105, "Sliding", "BEDROOM 3", "rear"),
    ("W14", "U", (745, 975, 895, 1000), "h", 150, 110, 105, "Sliding", "BEDROOM 4", "rear"),
]
LABEL_AT = {   # label positions moved clear of door swings / stair treads
    ("G", "STAIRS"): (870, 75), ("U", "STAIRS"): (870, 75), ("G", "KITCHEN"): (780, 760),
    ("G", "PASSAGE"): (825, 510), ("U", "HALL + FAMILY"): (430, 520), ("G", "ENTRANCE FOYER"): (448, 405),
    ("G", "LAUNDRY"): (665, 420), ("G", "GUEST BATH"): (665, 185), ("U", "WALK-IN CLOSET"): (460, 250),
    ("U", "MASTER BATH"): (655, 90), ("U", "KIDS BATH"): (490, 375),
}
SEC_A = dict(x1=900, x2=440, yj=520)     # jogged, looking west
SEC_B = dict(y=260)                      # looking north

THICK, THIN = 50, 13


def area(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] -
                   poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))) / 2 / 1e4


def xd(e, **kw):
    e.set_xdata(APP, [(1000, f"{k}={v}") for k, v in kw.items()])


def get_xd(e):
    if not e.has_xdata(APP):
        return None
    return dict(t.value.split("=", 1) for t in e.get_xdata(APP) if t.code == 1000)


# --------------------------------------------------------------------------
def new_doc():
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.CM
    doc.appids.new(APP)
    for name, color, lw in [
        ("WALLS", 7, 50), ("DOORS", 3, 18), ("WINDOWS", 5, 18),
        ("ROOM-NAMES", 7, 13), ("DIMENSIONS", 1, 13), ("STAIRS", 8, 13),
        ("SITE", 8, 13), ("TAGS", 6, 13), ("SECTIONS", 7, 13),
        ("ELEV_FRONT", 7, 18), ("ELEV_REAR", 7, 18), ("ELEV_LEFT", 7, 18),
        ("ELEV_RIGHT", 7, 18), ("TITLES", 7, 18), ("SHEET", 7, 25),
        ("VIEWPORTS", 9, 0), ("QA-WALL-RECTS", 9, 0), ("QA-ROOM-BOUNDS", 9, 0),
    ]:
        doc.layers.add(name, color=color, lineweight=lw)
    for n in ("QA-WALL-RECTS", "QA-ROOM-BOUNDS"):   # data layers, not plotted
        doc.layers.get(n).off()
        doc.layers.get(n).dxf.plot = 0
    doc.styles.add("ARCH", font="arial.ttf")
    ds = doc.dimstyles.new("ARCH")
    ds.dxf.dimtxt = 11
    ds.dxf.dimasz = 6
    ds.dxf.dimtsz = 5
    ds.dxf.dimexo = 4
    ds.dxf.dimexe = 6
    ds.dxf.dimgap = 3
    ds.dxf.dimtad = 1
    ds.dxf.dimdec = 0
    ds.dxf.dimtxsty = "ARCH"
    params = dict(VERSION=VERSION, T_EXT=T_EXT, T_INT=T_INT, T_MAMAD=T_MAMAD,
                  H_GF=H_GF, H_UF=H_UF, T_SLAB=T_SLAB, F2F=F2F,
                  N_RISERS=N_RISERS, RISER=RISER, TREAD=TREAD, STAIR_W=STAIR_W,
                  LANDING=LANDING, RAIL_H=RAIL_H, PITCH=PITCH, EAVE=EAVE,
                  RIDGE_STRUCT=round(RIDGE_STRUCT, 1), RIDGE_TOP=round(RIDGE_TOP, 1),
                  GRADE=GRADE, FOUND=FOUND, CAR_CLEAR=CAR["clear"],
                  O_GX=O_G[0], O_GY=O_G[1], O_UX=O_U[0], O_UY=O_U[1])
    for k, v in params.items():
        doc.header.custom_vars.append("H_" + k, str(v))
    return doc


def text(sp, s, p, h, layer, align=TA.MIDDLE_CENTER, rot=0):
    t = sp.add_text(s, height=h, dxfattribs={"layer": layer, "style": "ARCH", "rotation": rot})
    t.set_placement(p, align=align)
    return t


def pl(sp, pts, layer, close=False, lw=None, lt=None):
    a = {"layer": layer}
    if lw is not None:
        a["lineweight"] = lw
    if lt:
        a["linetype"] = lt
    return sp.add_lwpolyline(pts, close=close, dxfattribs=a)


def dim(sp, p1, p2, base, angle):
    d = sp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, dimstyle="ARCH",
                          dxfattribs={"layer": "DIMENSIONS"})
    d.render()


# ============================ STAGE 1: PLANS ==============================
def draw_plan(msp, fl, o):
    ox, oy = o
    P = lambda x, y: (ox + x, oy + y)
    W, D = (GW, GD) if fl == "G" else (UW, UD)
    openings = [d for d in DOORS if d[1] == fl] + [w for w in WINDOWS if w[1] == fl]
    # walls: union of rects minus openings
    for typ, r in WALLS[fl]:
        e = pl(msp, [P(*q) for q in R(*r)], "QA-WALL-RECTS", close=True)
        xd(e, kind="wall", floor=fl, type=typ, x0=r[0], y0=r[1], x1=r[2], y1=r[3])
    solid = unary_union([box(*r) for _, r in WALLS[fl]])
    solid = solid.difference(unary_union([box(*op[2]) for op in openings]))
    geoms = solid.geoms if hasattr(solid, "geoms") else [solid]
    for g in geoms:
        for ring in [g.exterior] + list(g.interiors):
            pl(msp, [P(x, y) for x, y in list(ring.coords)[:-1]], "WALLS", close=True)
    # doors
    for tag, _, r, ori, hinge, sw, w, h, typ, room, side in [d for d in DOORS if d[1] == fl]:
        x0, y0, x1, y1 = r
        e = pl(msp, [P(*q) for q in R(*r)], "DOORS", close=True)
        xd(e, kind="door", tag=tag, floor=fl, width=w, height=h, sill=0, type=typ,
           room=room, side=side or "", orient=ori, x0=x0, y0=y0, x1=x1, y1=y1, swing=sw)
        if ori == "h":
            face = y1 if sw > 0 else y0
            hx = x0 if hinge == "lo" else x1
            cx = x1 if hinge == "lo" else x0
            c, open_pt, closed_pt = (hx, face), (hx, face + sw * w), (cx, face)
        else:
            face = x1 if sw > 0 else x0
            hy = y0 if hinge == "lo" else y1
            cy = y1 if hinge == "lo" else y0
            c, open_pt, closed_pt = (face, hy), (face + sw * w, hy), (face, cy)
        msp.add_line(P(*c), P(*open_pt), dxfattribs={"layer": "DOORS"})
        a1 = math.degrees(math.atan2(closed_pt[1] - c[1], closed_pt[0] - c[0])) % 360
        a2 = math.degrees(math.atan2(open_pt[1] - c[1], open_pt[0] - c[0])) % 360
        if abs((a2 - a1) % 360 - 90) > 1:
            a1, a2 = a2, a1
        arc = msp.add_arc(P(*c), w, a1, a2, dxfattribs={"layer": "DOORS"})
        xd(arc, kind="swing", tag=tag)
    # windows
    for tag, _, r, ori, w, h, sill, typ, room, side in [x for x in WINDOWS if x[1] == fl]:
        x0, y0, x1, y1 = r
        e = pl(msp, [P(*q) for q in R(*r)], "WINDOWS", close=True)
        xd(e, kind="window", tag=tag, floor=fl, width=w, height=h, sill=sill, type=typ,
           room=room, side=side, orient=ori, x0=x0, y0=y0, x1=x1, y1=y1)
        if ori == "h":
            m = (y0 + y1) / 2
            msp.add_line(P(x0, m), P(x1, m), dxfattribs={"layer": "WINDOWS"})
        else:
            m = (x0 + x1) / 2
            msp.add_line(P(m, y0), P(m, y1), dxfattribs={"layer": "WINDOWS"})
    # rooms: name + area in the centre
    for name, poly, kind, doc_a in ROOMS[fl]:
        a = area(poly)
        e = pl(msp, [P(*q) for q in poly], "QA-ROOM-BOUNDS", close=True)
        xd(e, kind="room", floor=fl, name=name, rkind=kind, area=f"{a:.2f}", doc_area=doc_a)
        c = Polygon(poly).representative_point()
        cx, cy = c.x, c.y
        cx, cy = LABEL_AT.get((fl, name), (cx, cy))
        wroom = Polygon(poly).bounds[2] - Polygon(poly).bounds[0]
        if name == "KITCHEN":
            wroom = 300
        h = max(7, min(16, wroom * 0.85 / (0.62 * len(name))))
        text(msp, name, P(cx, cy + h * 0.8), h, "ROOM-NAMES")
        text(msp, f"{a:.1f} m2", P(cx, cy - h * 0.8), h * 0.8, "ROOM-NAMES")
    # stairs
    for xa, xb in ((ST["x0"], ST["x0"] + STAIR_W), (ST["x1"] - STAIR_W, ST["x1"])):
        for i in range(N_RISERS // 2):
            y = ST_YL + TREAD * i
            msp.add_line(P(xa, y), P(xb, y), dxfattribs={"layer": "STAIRS"})
    e = pl(msp, [P(ST["x0"] + STAIR_W, ST_YL), P(ST["x1"] - STAIR_W, ST_YL),
                 P(ST["x1"] - STAIR_W, ST["y1"]), P(ST["x0"] + STAIR_W, ST["y1"])],
           "STAIRS", close=True)
    xd(e, kind="stair", floor=fl, risers=N_RISERS, riser=RISER, tread=TREAD,
       width=STAIR_W, landing=LANDING, rail=RAIL_H, f2f=F2F)
    xm = ST["x0"] + STAIR_W / 2
    if fl == "G":
        msp.add_line(P(xm, ST["y1"] - 10), P(xm, ST_YL + 30), dxfattribs={"layer": "STAIRS"})
        pl(msp, [P(xm - 8, ST_YL + 45), P(xm, ST_YL + 30), P(xm + 8, ST_YL + 45)], "STAIRS")
        text(msp, "UP 20R x 16.0", P(xm + 14, 250), 8, "STAIRS", rot=90)
    else:
        xm2 = ST["x1"] - STAIR_W / 2
        msp.add_line(P(xm2, ST["y1"] - 10), P(xm2, ST_YL + 30), dxfattribs={"layer": "STAIRS"})
        pl(msp, [P(xm2 - 8, ST_YL + 45), P(xm2, ST_YL + 30), P(xm2 + 8, ST_YL + 45)], "STAIRS")
        text(msp, "DN", P(xm2 + 14, 250), 8, "STAIRS", rot=90)
        pl(msp, [P(ST["x0"], ST["y1"]), P(ST["x0"] + STAIR_W + 10, ST["y1"])], "STAIRS", lw=35)
        text(msp, "RAIL 105", P(ST["x0"] + 55, ST["y1"] + 10), 7, "STAIRS")
    # site elements
    if fl == "G":
        c = CAR
        pl(msp, [P(*q) for q in R(c["x0"], c["y0"], c["x1"] + 10, c["y1"] + 10)][1:] , "SITE", lt="DASHED")
        pl(msp, [P(c["x0"], c["y0"] - 10), P(c["x1"] + 10, c["y0"] - 10), P(c["x1"] + 10, c["y0"])], "SITE", lt="DASHED")
        for py in (c["y0"], c["y1"] - 15):
            pl(msp, [P(*q) for q in R(c["x1"] - 15, py, c["x1"], py + 15)], "SITE", close=True, lw=35)
        msp.add_line(P(1275, 0), P(1275, 550), dxfattribs={"layer": "SITE", "linetype": "DASHED"})
        text(msp, "COVERED PARKING - 2 CARS", P(1275, 330), 12, "SITE")
        text(msp, "550 x 550 = 30.3 m2, clear h 240", P(1275, 305), 9, "SITE")
        p = PORCH
        pl(msp, [P(p["x0"], 0), P(p["x0"], p["y0"]), P(p["x1"], p["y0"]), P(p["x1"], 0)], "SITE")
        for px in (p["x0"], p["x1"] - p["col"]):
            pl(msp, [P(*q) for q in R(px, p["y0"], px + p["col"], p["y0"] + p["col"])], "SITE", close=True, lw=35)
        pl(msp, [P(p["x0"] - 15, 0), P(p["x0"] - 15, p["y0"] - 15), P(p["x1"] + 15, p["y0"] - 15),
                 P(p["x1"] + 15, 0)], "SITE", lt="DASHED")
        text(msp, "FRONT PORCH", P(450, -110), 10, "SITE")
        pl(msp, [P(0, 1000), P(1000, 1000)], "SITE", lt="DASHED")
        text(msp, "line of upper floor above", P(330, 1012), 8, "SITE")
        # section cut lines
        a = SEC_A
        pl(msp, [P(a["x1"], -360), P(a["x1"], a["yj"]), P(a["x2"], a["yj"]), P(a["x2"], 1420)],
           "SECTIONS", lt="DASHDOT", lw=35)
        text(msp, "A", P(a["x1"] - 22, -350), 22, "SECTIONS")
        text(msp, "A", P(a["x2"] - 22, 1405), 22, "SECTIONS")
        pl(msp, [P(-330, SEC_B["y"]), P(1700, SEC_B["y"])], "SECTIONS", lt="DASHDOT", lw=35)
        text(msp, "B", P(-320, SEC_B["y"] + 22), 22, "SECTIONS")
        text(msp, "B", P(1690, SEC_B["y"] + 22), 22, "SECTIONS")
    else:
        pl(msp, [P(-OVERHANG, -OVERHANG), P(UW + OVERHANG, -OVERHANG), P(UW + OVERHANG, UD + OVERHANG),
                 P(-OVERHANG, UD + OVERHANG)], "SITE", close=True, lt="DASHED")
        pl(msp, [P(-OVERHANG, UD / 2), P(UW + OVERHANG, UD / 2)], "SITE", lt="DASHDOT")
        text(msp, "ridge above", P(120, UD / 2 + 8), 8, "SITE")
    # dimensions on all four sides: openings chain + overall
    sides = {
        "front": ("h", 0, -1, 260 if fl == "G" else 110),
        "rear": ("h", D, +1, 110),
        "left": ("v", 0, -1, 110),
        "right": ("v", W, +1, 680 if fl == "G" else 110),
    }
    for side, (ori, face, sgn, off) in sides.items():
        L = W if ori == "h" else D
        pts = {0, L}
        for op in openings:
            if op[-1] == side:
                r = op[2]
                pts |= {r[0], r[2]} if ori == "h" else {r[1], r[3]}
        pts = sorted(pts)
        for a, b in zip(pts, pts[1:]):
            if ori == "h":
                dim(msp, P(a, face), P(b, face), P(a, face + sgn * off), 0)
            else:
                dim(msp, P(face, a), P(face, b), P(face + sgn * off, a), 90)
        if ori == "h":
            dim(msp, P(0, face), P(L, face), P(0, face + sgn * (off + 70)), 0)
        else:
            dim(msp, P(face, 0), P(face, L), P(face + sgn * (off + 70), 0), 90)
    title = "GROUND FLOOR PLAN" if fl == "G" else "UPPER FLOOR PLAN"
    gross = W * D / 1e4
    text(msp, f"{title}   1:50", P(W / 2, -430), 28, "TITLES")
    text(msp, f"gross {gross:.0f} m2  -  FFL {'+-0.00' if fl == 'G' else '+%.2f' % (F2F / 100)}"
              f"  -  concept v{VERSION}", P(W / 2, -475), 14, "TITLES")


# ========================== STAGE 2: ELEVATIONS ===========================
def umap(view):
    return {"front": lambda x, y: x, "rear": lambda x, y: GW - x,
            "left": lambda x, y: GD - y, "right": lambda x, y: y}[view]


def level_mark(msp, o, u, z, label, layer):
    ox, oy = o
    msp.add_line((ox + u, oy + z), (ox + u + 90, oy + z), dxfattribs={"layer": layer})
    pl(msp, [(ox + u + 30, oy + z), (ox + u + 22, oy + z + 12), (ox + u + 38, oy + z + 12)], layer, close=True)
    text(msp, label, (ox + u + 45, oy + z + 14), 12, layer, align=TA.BOTTOM_LEFT)


def lvl(z):
    return ("+-0.00" if abs(z) < 1e-6 else f"{z / 100:+.2f}")


def openings_on(side):
    """Read position, size and sill of every opening on one facade from the plan data."""
    out = []
    for d in DOORS:
        if d[10] == side:
            out.append((d[0], d[1], d[2], d[3], d[6], d[7], 0, "door"))
    for w in WINDOWS:
        if w[9] == side:
            out.append((w[0], w[1], w[2], w[3], w[4], w[5], w[6], "window"))
    return out


def cut_line(u0, u1, holes):
    segs = [(u0, u1)]
    for a, b in holes:
        nxt = []
        for s0, s1 in segs:
            if b <= s0 or a >= s1:
                nxt.append((s0, s1))
            else:
                if a > s0:
                    nxt.append((s0, a))
                if b < s1:
                    nxt.append((b, s1))
        segs = nxt
    return segs


def draw_elevation(msp, view):
    layer = "ELEV_" + view.upper()
    ox, oy = O_EL[view]
    um = umap(view)
    P = lambda u, z: (ox + u, oy + z)
    rect = lambda u0, z0, u1, z1, **k: pl(msp, [P(u0, z0), P(u1, z0), P(u1, z1), P(u0, z1)], layer, close=True, **k)
    ops = openings_on(view)
    rects = []
    for tag, fl, r, ori, w, h, sill, kind in ops:
        z0 = (0 if fl == "G" else F2F) + sill
        ua, ub = sorted((um(r[0], r[1]), um(r[2], r[3])))
        rects.append((tag, ua, z0, ub, z0 + h, kind, fl))
    if view in ("front", "rear"):
        lo, hi = 0, GW
        if view == "front":
            rect(0, GRADE, GW, EAVE)
            msp.add_line(P(0, F2F), P(GW, F2F), dxfattribs={"layer": layer, "lineweight": THIN, "linetype": "DASHED"})
        else:
            rect(0, GRADE, GW, PARAPET)
            rect(0, PARAPET, GW, EAVE, lw=THIN)
            text(msp, "upper floor wall set back 200", P(500, PARAPET + 22), 9, layer)
        ev = EAVE - OVERHANG * TAN
        rect(-OVERHANG, ev, GW + OVERHANG, RIDGE_TOP, lw=35)
        msp.add_line(P(-OVERHANG, ev + ROOF_V), P(GW + OVERHANG, ev + ROOF_V), dxfattribs={"layer": layer})
        z = ev + ROOF_V + 33
        while z < RIDGE_TOP - 5:
            msp.add_line(P(-OVERHANG, z), P(GW + OVERHANG, z), dxfattribs={"layer": layer, "lineweight": 5})
            z += 33
        text(msp, f"tiled roof {PITCH:.0f} deg", P(500, (ev + RIDGE_TOP) / 2), 12, layer)
        # carport
        c0, c1 = sorted((um(CAR["x0"], 0), um(CAR["x1"] + 10, 0)))
        rect(c0, CAR_UNDER, c1, CAR_TOP, lw=35)
        pa, pb = sorted((um(CAR["x1"] - 15, 0), um(CAR["x1"], 0)))
        rect(pa, GRADE, pb, CAR_UNDER)
        text(msp, "covered parking", P((c0 + c1) / 2, CAR_TOP + 14), 10, layer)
        if view == "front":
            p = PORCH
            rect(p["x0"], GRADE, p["x1"], 0, lw=THIN)
            for px in (p["x0"], p["x1"] - p["col"]):
                rect(px, 0, px + p["col"], p["col_h"], lw=35)
            rect(p["x0"] - 15, p["col_h"] - 10, p["x1"] + 15, PORCH_TOP, lw=35)
            msp.add_line(P(p["x0"] - 15, p["col_h"]), P(p["x1"] + 15, p["col_h"]), dxfattribs={"layer": layer})
            text(msp, "porch columns 20x20", P(450, PORCH_TOP + 12), 9, layer)
        glo, ghi = min(lo, c0) - 100, max(hi, c1) + 100
    else:
        y2u = lambda y: um(0, y)
        under = lambda y: EAVE + min(y, UD - y) * TAN
        body = [(0, GRADE), (0, EAVE), (UD / 2, RIDGE_STRUCT), (UD, EAVE), (UD, PARAPET),
                (GD, PARAPET), (GD, GRADE)]
        pl(msp, [P(y2u(y), z) for y, z in body], layer, close=True)
        msp.add_line(P(y2u(0), F2F), P(y2u(UD), F2F), dxfattribs={"layer": layer, "lineweight": THIN, "linetype": "DASHED"})
        msp.add_line(P(y2u(0), EAVE), P(y2u(UD), EAVE), dxfattribs={"layer": layer, "lineweight": THIN})
        top = [(-OVERHANG, under(-OVERHANG) + ROOF_V), (UD / 2, RIDGE_TOP), (UD + OVERHANG, under(UD + OVERHANG) + ROOF_V)]
        bot = [(-OVERHANG, under(-OVERHANG)), (UD / 2, RIDGE_STRUCT), (UD + OVERHANG, under(UD + OVERHANG))]
        pl(msp, [P(y2u(y), z) for y, z in top + bot[::-1]], layer, close=True, lw=35)
        text(msp, f"{PITCH:.0f} deg", P(y2u(250), under(250) - 40), 11, layer)
        text(msp, "flat roof + parapet", P(y2u(1100), PARAPET + 12), 8, layer)
        p = PORCH
        ua, ub = sorted((y2u(p["y0"]), y2u(p["y0"] + p["col"])))
        rect(ua, 0, ub, p["col_h"], lw=35)
        ua, ub = sorted((y2u(p["y0"]), y2u(0)))
        rect(ua, GRADE, ub, 0, lw=THIN)
        pr = [(p["y0"] - 15, p["col_h"] - 10), (0, PORCH_TOP - 10), (0, PORCH_TOP), (p["y0"] - 15, p["col_h"])]
        pl(msp, [P(y2u(y), z) for y, z in pr], layer, close=True, lw=35)
        lo, hi = 0, GD
        glo, ghi = (-100, GD + 250) if view == "left" else (-250, GD + 100)
        if view == "right":
            rect(y2u(CAR["y0"] - 10), CAR_UNDER, y2u(CAR["y1"] + 10), CAR_TOP, lw=35)
            for py in (CAR["y0"], CAR["y1"] - 15):
                rect(y2u(py), GRADE, y2u(py + 15), CAR_UNDER)
            text(msp, "covered parking (in front of wall)", P(y2u(275), CAR_TOP + 14), 10, layer)
    # openings (taken from the plan, never typed in twice)
    for tag, ua, z0, ub, z1, kind, fl in rects:
        rect(ua, z0, ub, z1, lw=35)
        rect(ua + 5, z0 + 5, ub - 5, z1 - 5, lw=THIN)
        if kind == "window" and ub - ua >= 150:
            n = 4 if ub - ua >= 400 else 2
            for i in range(1, n):
                u = ua + (ub - ua) * i / n
                msp.add_line(P(u, z0 + 5), P(u, z1 - 5), dxfattribs={"layer": layer, "lineweight": THIN})
        text(msp, tag, P((ua + ub) / 2, z1 + 9), 8, layer)
    # stone cladding courses on the plinth, broken at openings
    for z in (0, 30, 60, 90):
        holes = [(ua, ub) for _, ua, z0, ub, z1, _, _ in rects if z0 <= z <= z1]
        if view == "front":
            holes += [(PORCH["x0"], PORCH["x1"])] if z <= 0 else \
                     [(PORCH["x0"], PORCH["x0"] + 20), (PORCH["x1"] - 20, PORCH["x1"])]
        for a, b in cut_line(lo, hi, holes):
            msp.add_line(P(a, z), P(b, z), dxfattribs={"layer": layer, "lineweight": THIN})
    text(msp, "stone cladding to +0.90 / plaster above", P((lo + hi) / 2 + 180, 104), 8, layer)
    # ground line + foundation line
    pl(msp, [P(glo, GRADE), P(ghi, GRADE)], layer, lw=70)
    pl(msp, [P(lo - 20, FOUND), P(hi + 20, FOUND)], layer, lt="DASHED")
    text(msp, "foundation line", P(hi - 80, FOUND - 14), 9, layer)
    # levels
    um0 = glo - 130
    for z, lab in [(FOUND, "found."), (GRADE, "GL"), (0, "GF FFL"), (F2F, "UF FFL"), (EAVE, "eaves"),
                   (RIDGE_TOP, "ridge")]:
        level_mark(msp, (ox, oy), um0, z, f"{lvl(z)} {lab}", layer)
    text(msp, f"{view.upper()} ELEVATION   1:50", P((lo + hi) / 2, FOUND - 80), 26, layer)


def alignment_report():
    """Per facade: an upper-floor opening that overlaps a ground-floor opening (or passes within
    50 cm of it) must share its vertical axis.  Same criterion as house_qa.py."""
    rows = []
    for side in ("front", "rear", "left", "right"):
        ops = openings_on(side)
        rng = lambda o: (o[2][0], o[2][2]) if o[3] == "h" else (o[2][1], o[2][3])
        g = [o for o in ops if o[1] == "G"]
        for o in [o for o in ops if o[1] == "U"]:
            a0, a1 = rng(o)
            near = [q for q in g if min(a1, rng(q)[1]) - max(a0, rng(q)[0]) > -50]
            if not near:
                rows.append((side, o[0], None, None, "no ground-floor opening below - free"))
            for q in near:
                off = (a0 + a1) / 2 - sum(rng(q)) / 2
                rows.append((side, o[0], q[0], off,
                             "ALIGNED" if abs(off) < 1 else f"NOT ALIGNED, axis offset {off:+.0f} cm"))
    return rows


# ============================ STAGE 3: SECTIONS ===========================
def footing(msp, P, a, b):
    c = (a + b) / 2
    pl(msp, [P(c - 30, FOUND), P(c + 30, FOUND), P(c + 30, FOUND + 40), P(c - 30, FOUND + 40)], "SECTIONS", close=True, lw=THICK)
    pl(msp, [P(a, FOUND + 40), P(a, -20), P(b, -20), P(b, FOUND + 40)], "SECTIONS", lw=THICK)


def level_chain(msp, o, u, levels):
    ox, oy = o
    for (z1, _), (z2, _) in zip(levels, levels[1:]):
        dim(msp, (ox + u + 60, oy + z1), (ox + u + 60, oy + z2), (ox + u, oy + z1), 90)
    for z, lab in levels:
        msp.add_line((ox + u - 15, oy + z), (ox + u + 75, oy + z), dxfattribs={"layer": "SECTIONS", "lineweight": THIN})
        text(msp, f"{lvl(z)} {lab}", (ox + u - 22, oy + z), 10, "SECTIONS", align=TA.MIDDLE_RIGHT)


LEVELS = [(FOUND, "foundation"), (GRADE, "ground"), (0, "GF floor"), (H_GF, "GF wall top"),
          (F2F, "UF floor"), (EAVE, "UF wall top"), (RIDGE_STRUCT, "ridge struct.")]


def draw_section_a(msp):
    ox, oy = O_SA
    P = lambda u, z: (ox + u, oy + z)
    K = lambda pts, close=True: pl(msp, [P(*q) for q in pts], "SECTIONS", close=close, lw=THICK)
    N = lambda pts, close=False, lt=None: pl(msp, [P(*q) for q in pts], "SECTIONS", close=close, lw=THIN, lt=lt)
    box_ = lambda u0, z0, u1, z1: [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
    yj = SEC_A["yj"]
    # ground, footings, slab on grade
    pl(msp, [P(-150, GRADE), P(0, GRADE)], "SECTIONS", lw=THICK)
    pl(msp, [P(GD, GRADE), P(GD + 60, GRADE)], "SECTIONS", lw=THICK)
    footing(msp, P, 0, T_EXT)
    footing(msp, P, GD - T_EXT, GD)
    K(box_(0, -20, GD, 0))
    # ground floor walls
    K(box_(0, 0, T_EXT, H_GF))                                 # front wall at x=900 (solid)
    v = next(w for w in WINDOWS if w[0] == "W05")              # vitrine cut at x=440
    assert v[2][0] < SEC_A["x2"] < v[2][2]
    K(box_(GD - T_EXT, v[6] + v[5], GD, H_GF))                 # lintel over vitrine
    N([(GD - T_EXT / 2, 0), (GD - T_EXT / 2, v[5])])           # glass
    N(box_(GD - T_EXT, 0, GD, v[5]), close=True)
    # first floor slab (open over the stair well) and flat roof strip
    K(box_(0, H_GF, T_EXT, F2F))
    K(box_(ST["y1"], H_GF, GD, F2F))
    K(box_(GD - T_EXT, F2F, GD, PARAPET))
    text(msp, "flat roof", P(1090, F2F + 12), 8, "SECTIONS")
    # upper floor walls
    w9 = next(w for w in WINDOWS if w[0] == "W09")
    assert w9[2][0] < SEC_A["x1"] < w9[2][2]
    K(box_(0, F2F, T_EXT, F2F + w9[6]))
    K(box_(0, F2F + w9[6] + w9[5], T_EXT, EAVE))
    N(box_(0, F2F + w9[6], T_EXT, F2F + w9[6] + w9[5]), close=True)
    d11 = next(d for d in DOORS if d[0] == "D11")
    assert d11[2][0] < SEC_A["x2"] < d11[2][2]
    K(box_(575, F2F + d11[7], 585, EAVE))                      # lintel over bedroom 3 door
    N(box_(575, F2F, 585, F2F + d11[7]), close=True)
    w13 = next(w for w in WINDOWS if w[0] == "W13")
    assert w13[2][0] < SEC_A["x2"] < w13[2][2]
    K(box_(UD - T_EXT, F2F, UD, F2F + w13[6]))
    K(box_(UD - T_EXT, F2F + w13[6] + w13[5], UD, EAVE))
    N(box_(UD - T_EXT, F2F + w13[6], UD, F2F + w13[6] + w13[5]), close=True)
    # ceiling + roof
    N([(T_EXT, EAVE), (UD - T_EXT, EAVE)])
    text(msp, "ceiling / truss bottom chord", P(300, EAVE + 10), 8, "SECTIONS")
    under = lambda y: EAVE + min(y, UD - y) * TAN
    K([(-OVERHANG, under(-OVERHANG)), (UD / 2, RIDGE_STRUCT), (UD + OVERHANG, under(UD + OVERHANG))], close=False)
    N([(-OVERHANG, under(-OVERHANG) + ROOF_V), (UD / 2, RIDGE_TOP), (UD + OVERHANG, under(UD + OVERHANG) + ROOF_V)])
    N([(UD / 2, EAVE), (UD / 2, RIDGE_STRUCT)])
    text(msp, f"roof structure line, {PITCH:.0f} deg", P(250, under(250) - 45), 10, "SECTIONS")
    text(msp, f"top of tiles {lvl(RIDGE_TOP)}", P(UD / 2 + 150, RIDGE_TOP + 10), 9, "SECTIONS")
    # stairs: flight 2 (risers 11-20) is cut, flight 1 (risers 1-10) is seen beyond
    half = N_RISERS // 2
    zl = half * RISER
    prof = [(ST_YL, zl)]
    for i in range(half):
        y = ST_YL + TREAD * i
        prof += [(y, zl + RISER * (i + 1))]
        if i < half - 1:
            prof += [(y + TREAD, zl + RISER * (i + 1))]
    prof2 = prof + [(ST["y1"], F2F - T_SLAB + 12), (ST_YL, zl - 15)]
    K(prof2)
    K(box_(ST["y0"], zl - 15, ST_YL, zl))                      # landing
    beyond = [(ST["y1"], 0)]
    for i in range(half):
        y = ST["y1"] - TREAD * i
        beyond += [(y, RISER * (i + 1))]
        if i < half - 1:
            beyond += [(y - TREAD, RISER * (i + 1))]
    N(beyond)
    for i in range(half):
        text(msp, str(i + 1), P(ST["y1"] - TREAD * i - TREAD / 2, RISER * (i + 1) + 5), 5.5, "SECTIONS")
        text(msp, str(half + i + 1), P(ST_YL + TREAD * i + TREAD / 2, zl + RISER * (i + 1) + 5), 5.5, "SECTIONS")
    N([(ST_YL, zl + RISER + RAIL_H), (ST["y1"], F2F + RAIL_H), (ST["y1"] + 0, F2F)])
    N([(ST["y1"], RISER + RAIL_H), (ST_YL, zl + RAIL_H)], lt="DASHED")
    text(msp, f"{N_RISERS} risers x {RISER:.1f} = {F2F}", P(215, F2F + 150), 9, "SECTIONS")
    text(msp, f"tread {TREAD}, width {STAIR_W}, rail {RAIL_H}", P(215, F2F + 136), 8, "SECTIONS")
    # seen beyond (thin): windows in the left wall behind the dining/living part
    for tg in ("W03", "W04"):
        w = next(q for q in WINDOWS if q[0] == tg)
        a, b = max(w[2][1], yj), w[2][3]
        N(box_(a, w[6], b, w[6] + w[5]), close=True)
        text(msp, tg + " beyond", P((a + b) / 2, w[6] + w[5] / 2), 7, "SECTIONS")
    N([(yj, -60), (yj, RIDGE_TOP + 40)], lt="DASHDOT")
    text(msp, "section jog: x=900 | x=440", P(yj, RIDGE_TOP + 52), 8, "SECTIONS")
    for s, u, z in [("STAIRS", 75, 60), ("DINING", 610, 60), ("LIVING ROOM", 930, 60),
                    ("HALL", 450, F2F + 130), ("BEDROOM 3", 780, F2F + 130), ("stair void", 200, F2F + 200)]:
        text(msp, s, P(u, z), 12, "SECTIONS")
    level_chain(msp, (ox, oy), -330, LEVELS)
    text(msp, "SECTION A-A  (stairs + living room, looking west)   1:50", P(GD / 2, FOUND - 80), 26, "SECTIONS")


def draw_section_b(msp):
    ox, oy = O_SB
    yc = SEC_B["y"]
    P = lambda u, z: (ox + u, oy + z)
    K = lambda pts, close=True: pl(msp, [P(*q) for q in pts], "SECTIONS", close=close, lw=THICK)
    N = lambda pts, close=False, lt=None: pl(msp, [P(*q) for q in pts], "SECTIONS", close=close, lw=THIN, lt=lt)
    box_ = lambda u0, z0, u1, z1: [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
    pl(msp, [P(-150, GRADE), P(0, GRADE)], "SECTIONS", lw=THICK)
    K(box_(CAR["x0"], GRADE - 12, CAR["x1"] + 150, GRADE))     # carport paving
    K(box_(0, -20, GW, 0))
    # walls cut by the plane y = yc, taken from the wall table
    for fl, zb, zt in (("G", 0, H_GF), ("U", F2F, EAVE)):
        for typ, (x0, y0, x1, y1) in WALLS[fl]:
            if not (y0 <= yc <= y1) or (x1 - x0) > 60:
                continue
            door = next((d for d in DOORS if d[1] == fl and d[3] == "v" and d[2][0] == x0
                         and d[2][1] < yc < d[2][3]), None)
            if door:
                K(box_(x0, zb + door[7], x1, zt))
                N(box_(x0, zb, x1, zb + door[7]), close=True)
                text(msp, door[0], P((x0 + x1) / 2 + 26, zb + 100), 8, "SECTIONS")
            else:
                K(box_(x0, zb, x1, zt))
            if fl == "G":
                footing(msp, P, x0, x1)
    zs = EAVE + yc * TAN                                       # roof structure level at the cut
    K(box_(0, EAVE, T_EXT, zs))                                # gable walls up to the roof
    K(box_(UW - T_EXT, EAVE, UW, zs))
    K(box_(0, H_GF, ST["x0"], F2F))                            # slab, open over the stair well
    K(box_(ST["x1"], H_GF, GW, F2F))
    # stairs cut across both flights
    n1 = math.ceil((ST["y1"] - yc) / TREAD)                    # risers climbed on flight 1 at the cut
    n2 = math.ceil((yc - ST_YL) / TREAD)
    z1 = n1 * RISER
    z2 = (N_RISERS // 2 + n2) * RISER
    K(box_(ST["x0"], z1 - 15, ST["x0"] + STAIR_W, z1))
    K(box_(ST["x1"] - STAIR_W, z2 - 15, ST["x1"], z2))
    for i in range(1, n1):
        N([(ST["x0"], i * RISER), (ST["x0"] + STAIR_W, i * RISER)])
    for i in range(N_RISERS // 2 + n2 + 1, N_RISERS + 1):
        N([(ST["x1"] - STAIR_W, i * RISER), (ST["x1"], i * RISER)])
    text(msp, f"flight 1, riser {n1}", P(ST["x0"] + 50, z1 + 10), 6.5, "SECTIONS")
    text(msp, f"flight 2, riser {N_RISERS // 2 + n2}", P(ST["x1"] - 50, z2 + 10), 6.5, "SECTIONS")
    # ceiling and roof: the plane is parallel to the ridge
    N([(T_EXT, EAVE), (UW - T_EXT, EAVE)])
    K([(-OVERHANG, zs), (UW + OVERHANG, zs)], close=False)
    N(box_(-OVERHANG, zs + ROOF_V, UW + OVERHANG, RIDGE_TOP), close=True)
    N([(-OVERHANG, RIDGE_STRUCT), (UW + OVERHANG, RIDGE_STRUCT)], lt="DASHED")
    text(msp, f"roof structure line at cut, {PITCH:.0f} deg slope rises to ridge beyond", P(500, zs - 14), 9, "SECTIONS")
    # carport
    K(box_(CAR["x0"], CAR_UNDER, CAR["x1"] + 10, CAR_TOP))
    N(box_(CAR["x1"] - 15, GRADE, CAR["x1"], CAR_UNDER), close=True)
    dim(msp, P(CAR["x1"] + 90, GRADE), P(CAR["x1"] + 90, CAR_UNDER), P(CAR["x1"] + 60, GRADE), 90)
    dim(msp, P(CAR["x0"], GRADE - 12), P(CAR["x1"], GRADE - 12), P(CAR["x0"], GRADE - 70), 0)
    for s, u, z in [("MAMAD", 180, 140), ("FOYER", 448, 140), ("LAUNDRY", 650, 140), ("STAIRS", 870, 140),
                    ("COVERED PARKING", 1275, 90), ("MASTER BEDROOM", 205, F2F + 130),
                    ("WALK-IN", 460, F2F + 130), ("MASTER BATH", 645, F2F + 130), ("void", 870, F2F + 130)]:
        text(msp, s, P(u, z), 11 if len(s) < 12 else 9, "SECTIONS")
    level_chain(msp, (ox, oy), -330, LEVELS)
    text(msp, "SECTION B-B  (carport, looking north)   1:50", P(775, FOUND - 80), 26, "SECTIONS")


# ======================= STAGE 4: SCHEDULES + SHEETS ======================
def read_openings(doc):
    """Read every door and window back from the DXF (XDATA on DOORS / WINDOWS layers)."""
    doors, wins = [], []
    for e in doc.modelspace().query('LWPOLYLINE[layer=="DOORS" | layer=="WINDOWS"]'):
        d = get_xd(e)
        if not d:
            continue
        (doors if d["kind"] == "door" else wins).append(d)
    return sorted(doors, key=lambda d: d["tag"]), sorted(wins, key=lambda d: d["tag"])


def add_tags(doc, doors, wins):
    msp = doc.modelspace()
    for d in doors + wins:
        ox, oy = O_G if d["floor"] == "G" else O_U
        x0, y0, x1, y1 = (float(d[k]) for k in ("x0", "y0", "x1", "y1"))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if d["kind"] == "door":
            s = -int(d["swing"])
            off = 26
        else:
            s = {"front": -1, "left": -1, "rear": 1, "right": 1}[d["side"]]
            off = 36
        if d["orient"] == "h":
            cy = (y1 if s > 0 else y0) + s * off
        else:
            cx = (x1 if s > 0 else x0) + s * off
        c = msp.add_circle((ox + cx, oy + cy), 15, dxfattribs={"layer": "TAGS"})
        xd(c, kind="tag", tag=d["tag"])
        text(msp, d["tag"], (ox + cx, oy + cy), 8.5, "TAGS")


def table(lay, x, y, title, heads, widths, rows, rh=9):
    text(lay, title, (x, y + 6), 6, "SHEET", align=TA.BOTTOM_LEFT)
    W = sum(widths)
    n = len(rows) + 1
    for i in range(n + 1):
        lay.add_line((x, y - i * rh), (x + W, y - i * rh), dxfattribs={"layer": "SHEET"})
    cx = x
    for w in widths + [0]:
        lay.add_line((cx, y), (cx, y - n * rh), dxfattribs={"layer": "SHEET"})
        cx += w
    for r, row in enumerate([heads] + rows):
        cx = x
        for c, (val, w) in enumerate(zip(row, widths)):
            t = text(lay, str(val), (cx + 3, y - r * rh - rh / 2), 3.5 if r else 3.8, "SHEET", align=TA.MIDDLE_LEFT)
            xd(t, kind="cell", table=title.split()[0], row=r, col=c)
            cx += w


def sheet(doc, no, title, scale, views):
    """views: list of (model x0, y0, x1, y1).  A1 landscape, mm."""
    lay = doc.layouts.new(no)
    lay.page_setup(size=(841, 594), margins=(0, 0, 0, 0), units="mm")
    W, H = 841, 594
    pl(lay, [(10, 10), (W - 10, 10), (W - 10, H - 10), (10, H - 10)], "SHEET", close=True, lw=70)
    # title block
    tb = 62
    lay.add_line((10, 10 + tb), (W - 10, 10 + tb), dxfattribs={"layer": "SHEET", "lineweight": 50})
    for x in (330, 560, 680, 760):
        lay.add_line((x, 10), (x, 10 + tb), dxfattribs={"layer": "SHEET"})
    cells = [(20, "PROJECT", PROJECT, 9), (340, "SHEET TITLE", title, 7), (570, "SHEET No.", f"{no}  ({no[-1]} of 6)", 7),
             (690, "SCALE", scale, 8), (770, "DATE", DATE, 7)]
    for x, lab, val, h in cells:
        text(lay, lab, (x, 62), 3, "SHEET", align=TA.MIDDLE_LEFT)
        t = text(lay, val, (x, 44), h, "SHEET", align=TA.MIDDLE_LEFT)
        xd(t, kind="titleblock", field=lab)
    text(lay, f"script house_plans.py v{VERSION}  |  drawing units cm  |  levels in m",
         (340, 24), 3.2, "SHEET", align=TA.MIDDLE_LEFT)
    t = text(lay, "CONCEPT DESIGN ONLY - NOT FOR PERMIT - NOT FOR CONSTRUCTION",
             (20, 24), 5, "SHEET", align=TA.MIDDLE_LEFT)
    xd(t, kind="disclaimer")
    if views:
        s = 10.0 / int(scale.split(":")[1])           # paper mm per model cm
        total = sum((v[2] - v[0]) * s for v in views)
        gap = (W - 20 - total) / (len(views) + 1)
        x = 10 + gap
        for v in views:
            w, h = (v[2] - v[0]) * s, (v[3] - v[1]) * s
            cy = 10 + tb + (H - 20 - tb) / 2
            vp = lay.add_viewport(center=(x + w / 2, cy), size=(w, h),
                                  view_center_point=((v[0] + v[2]) / 2, (v[1] + v[3]) / 2),
                                  view_height=v[3] - v[1])
            vp.dxf.layer = "VIEWPORTS"
            xd(vp, kind="viewport", scale=scale, w=round(w, 1), h=round(h, 1))
            x += w + gap
    return lay


def elev_box(view):
    ox, oy = O_EL[view]
    a, b = {"front": (-260, 1700), "rear": (-820, 1120), "left": (-260, 1480), "right": (-410, 1330)}[view]
    return (ox + a, oy - 230, ox + b, oy + 1010)


SHEETS = [
    ("A-01", "GROUND FLOOR PLAN", "1:50", [(-420, -520, 1900, 1520)]),
    ("A-02", "UPPER FLOOR PLAN", "1:50", [(3000 - 330, -520, 3000 + 1330, 1260)]),
    ("A-03", "ELEVATIONS - FRONT, REAR", "1:50", [elev_box("front"), elev_box("rear")]),
    ("A-04", "ELEVATIONS - LEFT, RIGHT", "1:50", [elev_box("left"), elev_box("right")]),
    ("A-05", "SECTIONS A-A, B-B", "1:50", [(O_SA[0] - 500, O_SA[1] - 230, O_SA[0] + 1270, O_SA[1] + 1010),
                                            (O_SB[0] - 500, O_SB[1] - 230, O_SB[0] + 1720, O_SB[1] + 1010)]),
    ("A-06", "DOOR AND WINDOW SCHEDULES", "NTS", []),
]


def build_sheets(doc, doors, wins):
    for no, title, scale, views in SHEETS:
        lay = sheet(doc, no, title, scale, views)
        if no == "A-06":
            fl = {"G": "ground", "U": "upper"}
            table(lay, 40, 520, "DOOR SCHEDULE (read from the DXF)",
                  ["Mark", "Width cm", "Height cm", "Type", "Room", "Floor"], [28, 32, 32, 90, 75, 30],
                  [[d["tag"], d["width"], d["height"], d["type"], d["room"], fl[d["floor"]]] for d in doors])
            table(lay, 400, 520, "WINDOW SCHEDULE (read from the DXF)",
                  ["Mark", "Width cm", "Height cm", "Sill cm", "Type", "Room", "Floor"], [28, 32, 32, 28, 105, 75, 30],
                  [[w["tag"], w["width"], w["height"], w["sill"], w["type"], w["room"], fl[w["floor"]]] for w in wins])
            text(lay, "Sizes are structural opening sizes. Sill height is measured from the finished floor of the same storey.",
                 (40, 110), 4, "SHEET", align=TA.MIDDLE_LEFT)
    if "Layout1" in doc.layouts.names():
        doc.layouts.delete("Layout1")


# ================================ RENDER ==================================
def render(doc, path, layout=None, bbox=None, width_in=20, dpi=110):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, ColorPolicy
    lay = doc.layout(layout) if layout else doc.modelspace()
    fig = plt.figure()
    ax = fig.add_axes([0, 0, 1, 1])
    ctx = RenderContext(doc)
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.BLACK,
                        lineweight_scaling=1.6, min_lineweight=0.12)
    Frontend(ctx, MatplotlibBackend(ax), config=cfg).draw_layout(lay, finalize=True)
    if bbox:
        ax.set_xlim(bbox[0], bbox[2])
        ax.set_ylim(bbox[1], bbox[3])
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    fig.set_size_inches(width_in, width_in * (y1 - y0) / (x1 - x0))
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
    return path


# ================================= MAIN ===================================
def build_model():
    doc = new_doc()
    msp = doc.modelspace()
    draw_plan(msp, "G", O_G)
    draw_plan(msp, "U", O_U)
    for v in ("front", "rear", "left", "right"):
        draw_elevation(msp, v)
    draw_section_a(msp)
    draw_section_b(msp)
    return doc


def main():
    os.makedirs(PNG, exist_ok=True)
    doc = build_model()
    f1 = os.path.join(HERE, "house_plans.dxf")
    doc.saveas(f1)
    # stage 4 works on the file that was just written, not on the in-memory tables
    doc2 = ezdxf.readfile(f1)
    doors, wins = read_openings(doc2)
    add_tags(doc2, doors, wins)
    build_sheets(doc2, doors, wins)
    f2 = os.path.join(HERE, "house_sheets.dxf")
    doc2.saveas(f2)
    if "--no-png" not in sys.argv:
        render(doc2, os.path.join(PNG, "01_floor_plans.png"), bbox=(-450, -520, 4400, 1520), width_in=30)
        eb = [elev_box(v) for v in ("front", "rear", "left", "right")]
        render(doc2, os.path.join(PNG, "02_elevations.png"),
               bbox=(min(b[0] for b in eb), eb[0][1], max(b[2] for b in eb), eb[0][3]), width_in=44, dpi=90)
        render(doc2, os.path.join(PNG, "03_sections.png"),
               bbox=(O_SA[0] - 500, O_SA[1] - 230, O_SB[0] + 1720, O_SA[1] + 1010), width_in=30)
        for no, *_ in SHEETS:
            render(doc2, os.path.join(PNG, f"sheet_{no}.png"), layout=no, width_in=16.8, dpi=100)
    print(f"house_plans.py v{VERSION}")
    print(f"saved {f1}\nsaved {f2}")
    print(f"riser {RISER:.1f} cm x {N_RISERS}, floor-to-floor {F2F}, eaves {lvl(EAVE)}, "
          f"ridge structure {lvl(RIDGE_STRUCT)}, top of tiles {lvl(RIDGE_TOP)}")
    for fl in "GU":
        print(f"net area floor {fl}: {sum(area(r[1]) for r in ROOMS[fl]):.1f} m2")
        for name, poly, kind, da in ROOMS[fl]:
            print(f"   {name:16s} {area(poly):6.2f}  (doc {da})")
    print("ALIGNMENT OF OPENINGS (upper floor axis vs ground floor axis, per facade)")
    for side, a, b, off, msg in alignment_report():
        print(f"   {side:6s} {a} {'vs ' + b if b else '':7s} {msg}")
    print(f"doors read from DXF: {len(doors)}, windows read from DXF: {len(wins)}")


if __name__ == "__main__":
    main()
