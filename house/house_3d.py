#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
house_3d.py - version 1.1 (2026-12-29)
v1.1: furniture, stair railings / void guard, floor finishes, procedural textures in the
      viewer, textured GLB exported from the viewer.  v1.0 is kept in ./versions
3D massing model of the concept house.  All geometry is derived from the
tables in house_plans.py (walls, openings, heights, roof) - no dimension is
typed in twice.  Outputs:
  3d/house_3d.glb, 3d/house_3d.obj   (metres, Z up in OBJ / Y up in GLB)
  3d/index.html                       interactive viewer (three.js)

CONCEPT DESIGN ONLY - NOT FOR PERMIT, NOT FOR CONSTRUCTION.
"""
import json, os
import numpy as np
import trimesh
from shapely.geometry import Polygon
import house_plans as hp

VERSION = "1.1"
OUT = os.path.join(hp.HERE, "3d")
os.makedirs(OUT, exist_ok=True)
boxes, prisms = [], []          # cm, plan x / plan y / z up


def B(x0, y0, z0, x1, y1, z1, mat, grp, f=0):
    if x1 - x0 > 0.01 and y1 - y0 > 0.01 and z1 - z0 > 0.01:
        boxes.append(dict(b=[x0, y0, z0, x1, y1, z1], m=mat, g=grp, f=f))


def PR(profile_yz, x0, x1, mat, grp, f=0):
    prisms.append(dict(p=[[round(y, 2), round(z, 2)] for y, z in profile_yz], x=[x0, x1], m=mat, g=grp, f=f))


FLOORS = {"G": (0, hp.H_GF, "ground"), "U": (hp.F2F, hp.EAVE, "upper")}
STONE_TOP = 90

# ---- walls with openings cut out -----------------------------------------
for fl, (zb, zt, grp) in FLOORS.items():
    ops = [(d[0], d[2], 0, d[7], "door") for d in hp.DOORS if d[1] == fl] + \
          [(w[0], w[2], w[6], w[5], "window") for w in hp.WINDOWS if w[1] == fl]
    for typ, (x0, y0, x1, y1) in hp.WALLS[fl]:
        along_x = (x1 - x0) >= (y1 - y0)
        ext = typ in ("ext", "mamad") and (x0 == 0 or y0 == 0 or x1 == (hp.GW if fl == "G" else hp.UW)
                                           or y1 == (hp.GD if fl == "G" else hp.UD))
        mat = "plaster" if ext else "interior"
        hosted = sorted([o for o in ops if x0 <= o[1][0] and o[1][2] <= x1 and y0 <= o[1][1] and o[1][3] <= y1],
                        key=lambda o: o[1][0] if along_x else o[1][1])
        base = hp.GRADE if (ext and fl == "G") else zb

        def solid(a, b, za, zc):
            (B(a, y0, za, b, y1, zc, mat, grp) if along_x else B(x0, a, za, x1, b, zc, mat, grp))
            if ext and fl == "G" and za < STONE_TOP:      # 3 cm stone veneer on the outside face, up to +0.90
                zs, v = min(zc, STONE_TOP), 3
                if along_x and y0 == 0:
                    B(a, -v, za, b, 0, zs, "stone", grp)
                elif along_x and y1 == hp.GD:
                    B(a, y1, za, b, y1 + v, zs, "stone", grp)
                elif not along_x and x0 == 0:
                    B(-v, a, za, 0, b, zs, "stone", grp)
                elif not along_x and x1 == hp.GW:
                    B(x1, a, za, x1 + v, b, zs, "stone", grp)

        cur = x0 if along_x else y0
        for tag, r, sill, h, kind in hosted:
            a, b = (r[0], r[2]) if along_x else (r[1], r[3])
            solid(cur, a, base, zt)
            solid(a, b, base, zb + sill)                   # below the sill (and down to grade)
            solid(a, b, zb + sill + h, zt)                 # lintel
            if kind == "window" or tag == "D01":
                m = "glass" if kind == "window" else "door"
                mid = ((y0 + y1) / 2, (x0 + x1) / 2)
                (B(a, mid[0] - 2, zb + sill, b, mid[0] + 2, zb + sill + h, m, grp) if along_x
                 else B(mid[1] - 2, a, zb + sill, mid[1] + 2, b, zb + sill + h, m, grp))
            cur = b
        solid(cur, x1 if along_x else y1, base, zt)

# ---- slabs ---------------------------------------------------------------
s = hp.ST
B(0, 0, -20, hp.GW, hp.GD, 0, "slab", "ground")
B(0, 0, hp.H_GF, hp.GW, s["y0"], hp.F2F, "slab", "upper")                     # first floor slab around the stair well
B(0, s["y0"], hp.H_GF, s["x0"], s["y1"], hp.F2F, "slab", "upper")
B(s["x1"], s["y0"], hp.H_GF, hp.GW, s["y1"], hp.F2F, "slab", "upper")
B(0, s["y1"], hp.H_GF, hp.GW, hp.GD, hp.F2F, "slab", "upper")
for r in ((0, hp.GD - hp.T_EXT, hp.GW, hp.GD), (0, hp.UD, hp.T_EXT, hp.GD - hp.T_EXT),
          (hp.GW - hp.T_EXT, hp.UD, hp.GW, hp.GD - hp.T_EXT)):                 # parapet of the flat roof strip
    B(r[0], r[1], hp.F2F, r[2], r[3], hp.PARAPET, "plaster", "upper")
B(hp.T_EXT, hp.T_EXT, hp.EAVE - 4, hp.UW - hp.T_EXT, hp.UD - hp.T_EXT, hp.EAVE, "slab", "roof")   # ceiling

# ---- roof: 34 degree gable, ridge parallel to the front -------------------
under = lambda y: hp.EAVE + min(y, hp.UD - y) * hp.TAN
o = hp.OVERHANG
top = [(-o, under(-o) + hp.ROOF_V), (hp.UD / 2, hp.RIDGE_TOP), (hp.UD + o, under(hp.UD + o) + hp.ROOF_V)]
bot = [(-o, under(-o)), (hp.UD / 2, hp.RIDGE_STRUCT), (hp.UD + o, under(hp.UD + o))]
PR(top + bot[::-1], -o, hp.UW + o, "roof", "roof")
for xa in (0, hp.UW - hp.T_EXT):                                               # gable walls
    PR([(0, hp.EAVE), (hp.UD, hp.EAVE), (hp.UD / 2, hp.RIDGE_STRUCT)], xa, xa + hp.T_EXT, "plaster", "roof")

# ---- stairs --------------------------------------------------------------
half = hp.N_RISERS // 2
for i in range(half - 1):
    h1 = hp.RISER * (i + 1)
    B(s["x0"], s["y1"] - hp.TREAD * (i + 1), h1 - hp.RISER, s["x0"] + hp.STAIR_W, s["y1"] - hp.TREAD * i, h1, "stair", "ground")
    h2 = hp.RISER * (half + i + 1)
    B(s["x1"] - hp.STAIR_W, hp.ST_YL + hp.TREAD * i, h2 - hp.RISER, s["x1"], hp.ST_YL + hp.TREAD * (i + 1), h2, "stair", "ground")
B(s["x0"], s["y0"], half * hp.RISER - 15, s["x1"], hp.ST_YL, half * hp.RISER, "stair", "ground")

# ---- carport, porch, site ------------------------------------------------
c = hp.CAR
B(c["x0"], c["y0"] - 10, hp.CAR_UNDER, c["x1"] + 10, c["y1"] + 10, hp.CAR_TOP, "wood", "site")
for py in (c["y0"], c["y1"] - 15):
    B(c["x1"] - 15, py, hp.GRADE, c["x1"], py + 15, hp.CAR_UNDER, "steel", "site")
B(c["x0"], c["y0"] - 10, hp.GRADE - 5, c["x1"] + 60, c["y1"] + 10, hp.GRADE + 1, "paving", "site")
p = hp.PORCH
B(p["x0"], p["y0"], hp.GRADE, p["x1"], 0, 0, "paving", "site")
for px in (p["x0"], p["x1"] - p["col"]):
    B(px, p["y0"], 0, px + p["col"], p["y0"] + p["col"], p["col_h"], "wood", "site")
PR([(p["y0"] - 15, p["col_h"] - 10), (0, hp.PORCH_TOP - 10), (0, hp.PORCH_TOP), (p["y0"] - 15, p["col_h"])],
   p["x0"] - 15, p["x1"] + 15, "roof", "site")
B(-500, -700, hp.GRADE - 10, 2100, 1700, hp.GRADE, "grass", "site")


# ---- floor finishes ------------------------------------------------------
B(hp.T_EXT, hp.T_EXT, 0, hp.GW - hp.T_EXT, hp.GD - hp.T_EXT, 1, "floor_tile", "ground")
B(hp.T_EXT, hp.T_EXT, hp.F2F, hp.UW - hp.T_EXT, s["y0"], hp.F2F + 1, "floor_wood", "upper")
B(hp.T_EXT, s["y0"], hp.F2F, s["x0"], s["y1"], hp.F2F + 1, "floor_wood", "upper")
B(hp.T_EXT, s["y1"], hp.F2F, hp.UW - hp.T_EXT, hp.UD - hp.T_EXT, hp.F2F + 1, "floor_wood", "upper")
for fl, name in (("G", "GUEST BATH"), ("G", "LAUNDRY"), ("U", "MASTER BATH"), ("U", "KIDS BATH")):
    x0, y0, x1, y1 = Polygon(next(r[1] for r in hp.ROOMS[fl] if r[0] == name)).bounds
    zb = FLOORS[fl][0]
    B(x0, y0, zb + 1, x1, y1, zb + 1.6, "floor_wet", FLOORS[fl][2])

# ---- railings (rule 3: 105 cm) -------------------------------------------
xi = s["x0"] + hp.STAIR_W                    # inner edge of flight 1
zl = half * hp.RISER
R1, R2 = hp.RISER, hp.RAIL_H
PR([(s["y1"], R1), (hp.ST_YL, zl), (hp.ST_YL, zl + R2 - 5), (s["y1"], R1 + R2 - 5)], xi + 1, xi + 2.5, "glass", "ground")
PR([(s["y1"], R1 + R2 - 5), (hp.ST_YL, zl + R2 - 5), (hp.ST_YL, zl + R2), (s["y1"], R1 + R2)], xi - 1, xi + 4, "wood", "ground")
PR([(hp.ST_YL, zl + R1), (s["y1"], hp.F2F), (s["y1"], hp.F2F + R2 - 5), (hp.ST_YL, zl + R1 + R2 - 5)], xi + 7.5, xi + 9, "glass", "ground")
PR([(hp.ST_YL, zl + R1 + R2 - 5), (s["y1"], hp.F2F + R2 - 5), (s["y1"], hp.F2F + R2), (hp.ST_YL, zl + R1 + R2)], xi + 6, xi + 11, "wood", "ground")
B(s["x0"], s["y1"] - 2, hp.F2F, xi + 10, s["y1"], hp.F2F + R2 - 5, "glass", "upper")       # guard at the stair void
B(s["x0"], s["y1"] - 4, hp.F2F + R2 - 5, xi + 10, s["y1"] + 1, hp.F2F + R2, "wood", "upper")

# ---- furniture -----------------------------------------------------------
FURN = []        # (floor, name, x0, y0, x1, y1, z0, z1) footprints for the clash check


def F(fl, name, x0, y0, x1, y1, h, mat, z0=0, check=True):
    zb, _, grp = FLOORS[fl] if fl in FLOORS else (hp.GRADE, 0, "site")
    zb += 1 if fl in FLOORS else 0
    B(x0, y0, zb + z0, x1, y1, zb + z0 + h, mat, grp, f=1)
    if check and fl in FLOORS:
        FURN.append((fl, name, x0, y0, x1, y1, z0, z0 + h))


def table(fl, name, x0, y0, x1, y1, h=75, mat="wood"):
    F(fl, name, x0, y0, x1, y1, 5, mat, z0=h - 5)
    for lx in (x0 + 4, x1 - 9):
        for ly in (y0 + 4, y1 - 9):
            F(fl, name, lx, ly, lx + 5, ly + 5, h - 5, mat, check=False)


def chair(fl, x0, y0, back, mat="fabric_dark"):          # 45 x 45, back = "S" or "N" side
    F(fl, "chair", x0, y0, x0 + 45, y0 + 45, 6, mat, z0=40)
    for lx in (x0 + 2, x0 + 39):
        for ly in (y0 + 2, y0 + 39):
            F(fl, "chair", lx, ly, lx + 4, ly + 4, 40, "wood", check=False)
    yb = y0 if back == "S" else y0 + 40
    F(fl, "chair", x0, yb, x0 + 45, yb + 5, 44, mat, z0=46, check=False)


def counter(fl, name, x0, y0, x1, y1):
    F(fl, name, x0, y0, x1, y1, 86, "cabinet")
    F(fl, name, x0 - 1, y0 - 1, x1 + 1, y1 + 1, 4, "counter", z0=86, check=False)


def toilet(fl, x0, y0):
    F(fl, "toilet", x0, y0, x0 + 40, y0 + 18, 78, "white")
    F(fl, "toilet", x0 + 2, y0 + 18, x0 + 38, y0 + 65, 40, "white")


def bed(fl, name, x0, y0, x1, y1, head):                 # head = "W" (x0 side) or "N" (y1 side)
    F(fl, name, x0, y0, x1, y1, 25, "wood")
    F(fl, name, x0 + 3, y0 + 3, x1 - 3, y1 - 3, 22, "linen", z0=25, check=False)
    if head == "W":
        F(fl, name, x0 - 5, y0, x0, y1, 110, "wood", check=False)
        F(fl, name, x0 + 8, y0 + 12, x0 + 50, y1 - 12, 10, "white", z0=47, check=False)
    else:
        F(fl, name, x0, y1, x1, y1 + 5, 110, "wood", check=False)
        F(fl, name, x0 + 15, y1 - 50, x1 - 15, y1 - 8, 10, "white", z0=47, check=False)


# living room
F("G", "rug", 150, 800, 500, 1100, 1, "rug", check=False)
F("G", "sofa", 30, 820, 125, 1080, 42, "fabric")
F("G", "sofa", 30, 820, 52, 1080, 40, "fabric", z0=42, check=False)
F("G", "sofa", 52, 820, 125, 840, 22, "fabric", z0=42, check=False)
F("G", "sofa", 52, 1060, 125, 1080, 22, "fabric", z0=42, check=False)
table("G", "coffee table", 220, 900, 330, 1000, h=40)
F("G", "armchair", 250, 730, 340, 815, 42, "fabric")
F("G", "armchair", 250, 730, 340, 750, 40, "fabric", z0=42, check=False)
F("G", "tv unit", 520, 830, 560, 1070, 50, "wood")
F("G", "tv", 536, 870, 541, 1030, 90, "dark", z0=60, check=False)
# dining: table 100 x 220, six chairs
table("G", "dining table", 240, 530, 460, 630)
for cx in (258, 328, 398):
    chair("G", cx, 482, "S")
    chair("G", cx, 633, "N")
# kitchen (rule 8: island 100 x 240, counter depth 60, height 90, aisle 120)
counter("G", "kitchen counter", 915, 570, 975, 880)   # stops clear of the pantry door swing (D05)
counter("G", "kitchen island", 695, 640, 795, 880)
F("G", "upper cabinets", 940, 570, 975, 635, 70, "cabinet", z0=150, check=False)
F("G", "upper cabinets", 940, 825, 975, 880, 70, "cabinet", z0=150, check=False)
F("G", "fridge", 685, 1100, 760, 1170, 200, "steel_light")
for sy in (665, 742, 819):
    F("G", "stool", 652, sy, 688, sy + 36, 5, "wood", z0=62)
    F("G", "stool", 667, sy + 15, 673, sy + 21, 62, "dark", check=False)
F("G", "pantry shelves", 935, 990, 975, 1170, 200, "wood")
# foyer, mamad (study / guest room)
F("G", "console", 362, 60, 392, 180, 80, "wood")
table("G", "desk", 35, 80, 95, 240)
chair("G", 105, 137, "N")
F("G", "sofa bed", 100, 340, 300, 425, 42, "fabric")
F("G", "sofa bed", 100, 405, 300, 425, 38, "fabric", z0=42, check=False)
F("G", "bookcase", 35, 300, 70, 420, 180, "wood")
# guest bath, laundry
toilet("G", 645, 30)
F("G", "sink", 550, 160, 600, 210, 85, "white")
F("G", "shower", 665, 95, 755, 215, 5, "white")
F("G", "shower", 665, 95, 667, 215, 195, "glass", z0=5, check=False)
F("G", "shower", 667, 95, 755, 97, 195, "glass", z0=5, check=False)
F("G", "washer", 690, 235, 750, 295, 85, "white")
F("G", "dryer", 690, 300, 750, 360, 85, "white")
counter("G", "laundry counter", 690, 365, 750, 445)
# master suite
bed("U", "master bed", 35, 150, 235, 330, "W")
F("U", "nightstand", 30, 100, 75, 142, 50, "wood")
F("U", "nightstand", 30, 338, 75, 380, 50, "wood")
F("U", "dresser", 340, 215, 380, 345, 80, "wood")
F("U", "closet shelves", 400, 30, 520, 85, 220, "wood")
F("U", "closet shelves", 485, 30, 520, 85, 1, "wood", check=False)
counter("U", "vanity", 545, 30, 665, 80)
toilet("U", 705, 30)
F("U", "shower", 665, 165, 755, 285, 5, "white")
F("U", "shower", 665, 165, 667, 285, 195, "glass", z0=5, check=False)
F("U", "shower", 667, 165, 755, 167, 195, "glass", z0=5, check=False)
# kids bath
F("U", "bathtub", 400, 300, 570, 370, 55, "white")
toilet("U", 705, 300)
F("U", "sink", 400, 400, 480, 450, 85, "white")
# bedrooms 2-4: bed 120 x 200, wardrobe 60 x 240 (rule 7), desk under the window
for x0 in (25, 345, 665):
    bed("U", "bed", x0 + 5, 755, x0 + 125, 955, "N")
    F("U", "wardrobe", x0 + 245, 690, x0 + 305, 930, 220, "wood")
    table("U", "desk", x0 + 140, 915, x0 + 235, 968)
    chair("U", x0 + 165, 862, "S")
# two cars under the carport
for cx, m in ((1035, "car_a"), (1305, "car_b")):
    F("S", "car", cx, 70, cx + 180, 520, 55, m, z0=25)
    F("S", "car", cx + 12, 200, cx + 168, 420, 55, "dark", z0=80)
    for wx in (cx - 2, cx + 162):
        for wy in (110, 400):
            F("S", "car", wx, wy, wx + 20, wy + 62, 62, "dark")

# ---- furniture clash check (walls, door swings, other furniture) ---------
from shapely.geometry import box as sbox
from shapely.ops import unary_union
import math
clash = []
for fl in "GU":
    wallu = unary_union([sbox(*r) for _, r in hp.WALLS[fl]])
    secs = []
    for d in (d for d in hp.DOORS if d[1] == fl):
        tag, _, r, ori, hinge, sw, w = d[:7]
        if ori == "h":
            c = (r[0] if hinge == "lo" else r[2], r[3] if sw > 0 else r[1])
            a0 = 0 if hinge == "lo" else 180
            a1 = 90 * sw
        else:
            c = (r[2] if sw > 0 else r[0], r[1] if hinge == "lo" else r[3])
            a0 = 90 if hinge == "lo" else -90
            a1 = 0 if sw > 0 else 180
        d_ = ((a1 - a0 + 180) % 360) - 180
        pts = [c] + [(c[0] + w * math.cos(math.radians(a0 + d_ * i / 12)), c[1] + w * math.sin(math.radians(a0 + d_ * i / 12)))
                     for i in range(13)]
        secs.append((tag, Polygon(pts)))
    items = [f for f in FURN if f[0] == fl]
    inside = sbox(hp.T_EXT, hp.T_EXT, (hp.GW if fl == "G" else hp.UW) - hp.T_EXT, (hp.GD if fl == "G" else hp.UD) - hp.T_EXT)
    for i, a in enumerate(items):
        fa = sbox(*a[2:6])
        if not inside.buffer(0.01).contains(fa):
            clash.append(f"{fl} {a[1]} is outside the floor")
        if fa.intersection(wallu).area > 1:
            clash.append(f"{fl} {a[1]} runs into a wall")
        for tag, sec in secs:
            if fa.intersection(sec).area > 1:
                clash.append(f"{fl} {a[1]} blocks the swing of {tag}")
        for b in items[i + 1:]:
            if fa.intersection(sbox(*b[2:6])).area > 1 and a[6] < b[7] and b[6] < a[7]:
                clash.append(f"{fl} {a[1]} overlaps {b[1]}")
isl = next(f for f in FURN if f[1] == "kitchen island")
cnt = next(f for f in FURN if f[1] == "kitchen counter")
aisle = cnt[2] - isl[4]

# ---- export OBJ (metres, colours only); the textured GLB is exported from the viewer ----
COL = dict(plaster=[236, 229, 214], stone=[168, 152, 128], interior=[245, 243, 238], slab=[200, 200, 198],
           roof=[66, 70, 76], glass=[150, 200, 225], door=[92, 64, 44], stair=[190, 160, 120], wood=[150, 108, 66],
           steel=[40, 40, 44], paving=[150, 150, 150], grass=[126, 160, 104], floor_tile=[214, 208, 196],
           floor_wood=[176, 136, 92], floor_wet=[196, 208, 212], fabric=[150, 146, 138], fabric_dark=[84, 92, 100],
           rug=[186, 170, 150], cabinet=[232, 230, 224], counter=[58, 58, 62], white=[246, 246, 244],
           linen=[238, 234, 226], dark=[34, 36, 40], steel_light=[188, 192, 196], car_a=[150, 40, 36], car_b=[52, 74, 110])
meshes = []
for b in boxes:
    x0, y0, z0, x1, y1, z1 = [v / 100 for v in b["b"]]
    m = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
    m.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    m.visual.face_colors = COL[b["m"]] + [130 if b["m"] == "glass" else 255]
    meshes.append(m)
for q in prisms:
    poly = Polygon([(y / 100, z / 100) for y, z in q["p"]])
    m = trimesh.creation.extrude_polygon(poly, (q["x"][1] - q["x"][0]) / 100)   # local: X=y, Y=z, Z=extrusion
    T = np.array([[0, 0, 1, q["x"][0] / 100], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
    m.apply_transform(T)
    m.visual.face_colors = COL[q["m"]] + [255]
    meshes.append(m)
model = trimesh.util.concatenate(meshes)
model.export(os.path.join(OUT, "house_3d.obj"))

scene = dict(version=VERSION, plans_version=hp.VERSION, colors=COL, boxes=boxes, prisms=prisms,
             info=dict(ridge=round(hp.RIDGE_TOP / 100, 2), eave=hp.EAVE / 100, f2f=hp.F2F / 100, pitch=hp.PITCH))
tpl = open(os.path.join(hp.HERE, "viewer_template.html"), encoding="utf-8").read()
html = tpl.replace("/*SCENE*/null", json.dumps(scene, separators=(",", ":"))).replace("{{V}}", VERSION)
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)
ext = model.bounds[1] - model.bounds[0]
print(f"house_3d.py v{VERSION}: {len(boxes)} boxes, {len(prisms)} prisms, {len(model.faces)} faces")
print(f"furniture pieces checked: {len(FURN)}, clashes: {len(clash)}")
for c_ in clash:
    print("   CLASH:", c_)
print(f"kitchen: island {isl[4] - isl[2]:.0f} x {isl[5] - isl[3]:.0f}, counter depth {cnt[4] - cnt[2]:.0f}, aisle {aisle:.0f} cm (rule 8: 100 x 240, 60, 120)")
print(f"watertight parts: {sum(m.is_watertight for m in meshes)}/{len(meshes)}")
b = trimesh.util.concatenate([m for m, s_ in zip(meshes, boxes + prisms) if s_['g'] != 'site']).bounds
print(f"building bounds (m): x {b[0][0]:.2f}..{b[1][0]:.2f}, y {b[0][1]:.2f}..{b[1][1]:.2f}, z {b[0][2]:.2f}..{b[1][2]:.2f}")
