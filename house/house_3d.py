#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
house_3d.py - version 1.0 (2026-12-29)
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

VERSION = "1.0"
OUT = os.path.join(hp.HERE, "3d")
os.makedirs(OUT, exist_ok=True)
boxes, prisms = [], []          # cm, plan x / plan y / z up


def B(x0, y0, z0, x1, y1, z1, mat, grp):
    if x1 - x0 > 0.01 and y1 - y0 > 0.01 and z1 - z0 > 0.01:
        boxes.append(dict(b=[x0, y0, z0, x1, y1, z1], m=mat, g=grp))


def PR(profile_yz, x0, x1, mat, grp):
    prisms.append(dict(p=[[round(y, 2), round(z, 2)] for y, z in profile_yz], x=[x0, x1], m=mat, g=grp))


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
            if ext and fl == "G" and za < STONE_TOP:      # stone plinth below +0.90
                zs = min(zc, STONE_TOP)
                (B(a, y0, za, b, y1, zs, "stone", grp) if along_x else B(x0, a, za, x1, b, zs, "stone", grp))
                za = zs
            (B(a, y0, za, b, y1, zc, mat, grp) if along_x else B(x0, a, za, x1, b, zc, mat, grp))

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

# ---- export GLB / OBJ (metres) -------------------------------------------
COL = dict(plaster=[236, 229, 214], stone=[168, 152, 128], interior=[245, 243, 238], slab=[200, 200, 198],
           roof=[66, 70, 76], glass=[150, 200, 225], door=[92, 64, 44], stair=[190, 160, 120], wood=[150, 108, 66],
           steel=[40, 40, 44], paving=[150, 150, 150], grass=[126, 160, 104])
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
yup = model.copy()
yup.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
yup.export(os.path.join(OUT, "house_3d.glb"))

scene = dict(version=VERSION, plans_version=hp.VERSION, colors=COL, boxes=boxes, prisms=prisms,
             info=dict(ridge=round(hp.RIDGE_TOP / 100, 2), eave=hp.EAVE / 100, f2f=hp.F2F / 100, pitch=hp.PITCH))
tpl = open(os.path.join(hp.HERE, "viewer_template.html"), encoding="utf-8").read()
html = tpl.replace("/*SCENE*/null", json.dumps(scene, separators=(",", ":"))).replace("{{V}}", VERSION)
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)
ext = model.bounds[1] - model.bounds[0]
print(f"house_3d.py v{VERSION}: {len(boxes)} boxes, {len(prisms)} prisms, {len(model.faces)} faces")
print(f"watertight parts: {sum(m.is_watertight for m in meshes)}/{len(meshes)}")
b = trimesh.util.concatenate([m for m, s_ in zip(meshes, boxes + prisms) if s_['g'] != 'site']).bounds
print(f"building bounds (m): x {b[0][0]:.2f}..{b[1][0]:.2f}, y {b[0][1]:.2f}..{b[1][1]:.2f}, z {b[0][2]:.2f}..{b[1][2]:.2f}")
