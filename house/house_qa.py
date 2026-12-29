#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
house_qa.py - version 1.1 (2026-12-29)
v1.1: roof-slope check measured a level-mark triangle instead of the roof; fixed.
Quality-control checks on house_sheets.dxf.  Everything is read back from the
DXF file (geometry, XDATA, header variables, paper-space sheets); nothing is
imported from house_plans.py.  Prints PASS / FAIL per item.

CONCEPT DESIGN ONLY - NOT FOR PERMIT, NOT FOR CONSTRUCTION.
"""
import math, os, re, sys, datetime
import ezdxf
from shapely.geometry import box, Polygon, Point, LineString
from shapely.ops import unary_union

VERSION = "1.1"
HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "house_sheets.dxf")
APP = "HOUSE"
doc = ezdxf.readfile(F)
msp = doc.modelspace()
R = []          # (id, text, ok, detail)


def chk(text, ok, detail=""):
    R.append((len(R) + 1, text, bool(ok), detail))


def xd(e):
    if not e.has_xdata(APP):
        return {}
    return dict(t.value.split("=", 1) for t in e.get_xdata(APP) if t.code == 1000)


H = {k[2:]: float(v) if re.fullmatch(r"-?\d+(\.\d+)?", v) else v
     for k, v in doc.header.custom_vars.properties if k.startswith("H_")}
ORG = {"G": (H["O_GX"], H["O_GY"]), "U": (H["O_UX"], H["O_UY"])}
flo = lambda x: "U" if x > 2000 else "G"
loc = lambda p, fl: (p[0] - ORG[fl][0], p[1] - ORG[fl][1])

walls, rooms, doors, wins, arcs, tags, stairs = [], [], [], [], {}, {}, {}
for e in msp:
    d = xd(e)
    k = d.get("kind")
    if k == "wall":
        d["box"] = box(*(float(d[c]) for c in ("x0", "y0", "x1", "y1")))
        walls.append(d)
    elif k == "room":
        fl = d["floor"]
        d["poly"] = Polygon([loc(p, fl) for p in e.get_points("xy")])
        rooms.append(d)
    elif k in ("door", "window"):
        d["box"] = box(*(float(d[c]) for c in ("x0", "y0", "x1", "y1")))
        pts = e.get_points("xy")
        d["drawn"] = Polygon([loc(p, d["floor"]) for p in pts])
        for c in ("width", "height", "sill"):
            d[c] = float(d[c])
        (doors if k == "door" else wins).append(d)
    elif k == "swing":
        arcs[d["tag"]] = e
    elif k == "tag":
        tags.setdefault(d["tag"], []).append(e)
    elif k == "stair":
        stairs[d["floor"]] = (d, e)
opens = doors + wins
FL = ("G", "U")
W = {fl: [w for w in walls if w["floor"] == fl] for fl in FL}
RM = {fl: [r for r in rooms if r["floor"] == fl] for fl in FL}
wall_union = {fl: unary_union([w["box"] for w in W[fl]]) for fl in FL}
foot = {fl: box(*wall_union[fl].bounds) for fl in FL}
room = lambda fl, n: next(r for r in RM[fl] if r["name"] == n)
thick = lambda w: min(w["box"].bounds[2] - w["box"].bounds[0], w["box"].bounds[3] - w["box"].bounds[1])


def min_width(poly, lo=40, hi=400, step=5):
    best = lo
    for w in range(lo, hi + 1, step):
        er = poly.buffer(-(w / 2 - 0.05), join_style=2)
        back = er.buffer(w / 2 - 0.05, join_style=2)
        if er.is_empty or back.area < poly.area * 0.995:
            break
        best = w
    return best


def sector(tag):
    a = arcs[tag]
    fl = next(d["floor"] for d in doors if d["tag"] == tag)
    c = loc((a.dxf.center.x, a.dxf.center.y), fl)
    s, e_ = a.dxf.start_angle, a.dxf.end_angle
    if e_ < s:
        e_ += 360
    pts = [c] + [(c[0] + a.dxf.radius * math.cos(math.radians(t)), c[1] + a.dxf.radius * math.sin(math.radians(t)))
                 for t in [s + (e_ - s) * i / 16 for i in range(17)]]
    return Polygon(pts)


# ----------------------------------------------------------------- layers
for L in ("WALLS", "DOORS", "WINDOWS", "ROOM-NAMES", "DIMENSIONS"):
    n = len(msp.query(f'*[layer=="{L}"]'))
    chk(f"Layer {L} exists and holds entities", L in doc.layers and n > 0, f"{n} entities")
for L in ("ELEV_FRONT", "ELEV_REAR", "ELEV_LEFT", "ELEV_RIGHT"):
    n = len(msp.query(f'*[layer=="{L}"]'))
    chk(f"Elevation layer {L} exists and holds entities", L in doc.layers and n > 0, f"{n} entities")
n = len(msp.query('*[layer=="SECTIONS"]'))
chk("Layer SECTIONS exists and holds entities", n > 0, f"{n} entities")
bad = [e.dxftype() for e in msp.query('*[layer=="WALLS"]') if not (e.dxftype() == "LWPOLYLINE" and e.closed)]
chk("All wall outlines are closed polylines", not bad, f"{len(bad)} open/other")

# ------------------------------------------------------------------ walls
ov = []
for fl in FL:
    for i, a in enumerate(W[fl]):
        for b in W[fl][i + 1:]:
            if a["box"].intersection(b["box"]).area > 0.01:
                ov.append((fl, a["box"].bounds, b["box"].bounds))
chk("No two walls overlap", not ov, f"{len(ov)} overlapping pairs")
t = sorted({thick(w) for w in walls if w["type"] == "ext"})
chk("Exterior walls drawn 25 cm thick (drawing instruction)", t == [25], f"found {t}")
t = sorted({thick(w) for w in walls if w["type"] == "int"})
chk("Interior walls drawn 10 cm thick", t == [10], f"found {t}")
t = sorted({thick(w) for w in walls if w["type"] == "mamad"})
chk("Mamad walls 30 cm thick (rule 6)", t == [30], f"found {t}")
iso = [w for fl in FL for w in W[fl] if not any(o is not w and o["box"].distance(w["box"]) < 0.01 for o in W[fl])]
chk("Every wall touches at least one other wall", not iso, f"{len(iso)} isolated")
gG, gU = foot["G"].area / 1e4, foot["U"].area / 1e4
chk("Ground floor gross area = 120 m2", abs(gG - 120) < 0.5, f"{gG:.1f}")
chk("Upper floor gross area = 100 m2", abs(gU - 100) < 0.5, f"{gU:.1f}")
chk("Total gross area = 220 m2", abs(gG + gU - 220) < 1, f"{gG + gU:.1f}")
chk("Upper floor footprint lies within ground floor footprint", foot["G"].buffer(0.1).contains(foot["U"]))
gaps = {fl: foot[fl].exterior.difference(wall_union[fl].buffer(0.1)).length for fl in FL}
chk("Exterior envelope is closed on both floors", all(g < 0.5 for g in gaps.values()), f"gap length {gaps}")

# ------------------------------------------------------------------ rooms
ov = [(a["name"], b["name"]) for fl in FL for i, a in enumerate(RM[fl]) for b in RM[fl][i + 1:]
      if a["poly"].intersection(b["poly"]).area > 1]
chk("No two rooms overlap", not ov, str(ov))
ov = [r["name"] for r in rooms if r["poly"].intersection(wall_union[r["floor"]]).area > 1]
chk("No room boundary runs through a wall", not ov, str(ov))
labels = []
for t in msp.query('TEXT[layer=="ROOM-NAMES"]'):
    p = t.get_placement()[1]
    fl = flo(p.x)
    labels.append((fl, loc((p.x, p.y), fl), t.dxf.text))
miss, wrong, outside = [], [], []
for r in rooms:
    inside = [l for l in labels if l[0] == r["floor"] and r["poly"].contains(Point(l[1]))]
    names = [l for l in inside if l[2] == r["name"]]
    areas = [l for l in inside if l[2].endswith("m2")]
    if len(names) != 1 or len(areas) != 1:
        miss.append(r["name"])
    elif abs(float(areas[0][2].split()[0]) - r["poly"].area / 1e4) > 0.06:
        wrong.append(r["name"])
chk("Every room has its name and its area inside the room", not miss, f"missing: {miss}")
chk("Area text of every room equals the measured polygon area", not wrong and not miss, f"wrong: {wrong}")
chk("Number of room labels = 2 x number of rooms", len(labels) == 2 * len(rooms), f"{len(labels)} labels, {len(rooms)} rooms")
encl = [r for r in rooms if r["rkind"] in ("room", "wet", "bed")]
nodoor = [r["name"] for r in encl if not any(d["floor"] == r["floor"] and d["box"].buffer(2).intersects(r["poly"]) for d in doors)]
chk("Every enclosed room has a door", not nodoor, str(nodoor))
# reachability from the entrance
reach = {}
for fl in FL:
    adj = {r["name"]: set() for r in RM[fl]}
    for i, a in enumerate(RM[fl]):
        for b in RM[fl][i + 1:]:
            if a["poly"].intersection(b["poly"]).length >= 80:
                adj[a["name"]].add(b["name"]); adj[b["name"]].add(a["name"])
    for d in doors:
        if d["floor"] == fl:
            t_ = [r["name"] for r in RM[fl] if d["box"].buffer(2).intersects(r["poly"])]
            for a in t_:
                adj[a] |= set(t_) - {a}
    seen, todo = set(), ["ENTRANCE FOYER" if fl == "G" else "STAIRS"]
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.add(n); todo += list(adj[n])
    reach[fl] = set(adj) - seen
chk("Every room is reachable from the entrance / the stairs", not reach["G"] and not reach["U"], str(reach))
beds = [r for r in rooms if r["rkind"] == "bed"]
chk("There are exactly 4 bedrooms plus a separate mamad", len(beds) == 4 and any(r["name"] == "MAMAD" for r in rooms), f"{len(beds)} bedrooms")
nowin = [r["name"] for r in beds if not any(w["room"] == r["name"] and w["floor"] == r["floor"] for w in wins)]
chk("Every bedroom has a window", not nowin, str(nowin))
small = [(r["name"], round(r["poly"].area / 1e4, 2)) for r in beds if r["poly"].area / 1e4 < 12]
chk("Every bedroom is at least 12 m2 (rule 7)", not small, str(small))
bw = {r["name"]: min(r["poly"].bounds[2] - r["poly"].bounds[0], r["poly"].bounds[3] - r["poly"].bounds[1]) for r in beds}
chk("Every bedroom is at least 300 cm wide (rule 7)", min(bw.values()) >= 300, str(bw))
chk("Master bedroom is at least 360 cm wide (rule 7)", bw["MASTER BEDROOM"] >= 360, f"{bw['MASTER BEDROOM']:.0f}")
mm = room("G", "MAMAD")
mb = mm["poly"].bounds
chk("Mamad net area = 12 m2 and not below 9 m2 (rule 6)", abs(mm["poly"].area / 1e4 - 12) < 0.05, f"{mm['poly'].area / 1e4:.2f}")
chk("Mamad smallest inside dimension >= 300 cm (rule 6)", min(mb[2] - mb[0], mb[3] - mb[1]) >= 300, f"{min(mb[2] - mb[0], mb[3] - mb[1]):.0f}")
mw = [w for w in walls if w["type"] == "mamad"]
internal = [w for w in mw if w["box"].intersection(foot["G"].exterior.buffer(0.1)).area < 1]
chk("Mamad has at least one wall inside the house (rule 6)", len(internal) >= 1, f"{len(internal)} internal walls")
w = [x for x in wins if x["room"] == "MAMAD"]
chk("Mamad window is 100 x 100 cm (rule 6)", len(w) == 1 and w[0]["width"] == 100 and w[0]["height"] == 100)
d = [x for x in doors if x["room"] == "MAMAD"]
chk("Mamad door is 80 x 200 cm (rule 2)", len(d) == 1 and d[0]["width"] == 80 and d[0]["height"] == 200)
circ = {r["name"]: min_width(r["poly"]) for r in rooms if r["rkind"] == "circ"}
chk("Corridor / hall clear width >= 90 cm", min(circ.values()) >= 90, str(circ))
chk("Corridor / hall clear width >= 110 cm (rule 1)", min(circ.values()) >= 110, str(circ))
wet = {r["name"]: min_width(r["poly"]) for r in rooms if r["rkind"] == "wet"}
chk("Every wet room is at least 160 cm wide (rule 9)", min(wet.values()) >= 160, str(wet))
gw = unary_union([r["poly"] for r in RM["G"] if r["rkind"] == "wet" or r["name"] in ("KITCHEN", "PANTRY")])
ns = [r["name"] for r in RM["U"] if r["rkind"] == "wet" and r["poly"].intersection(gw).area < 1e4]
chk("Upper bathrooms sit above ground-floor wet rooms (rule 9)", not ns, str(ns))
glaz = lambda r: sum(w["width"] * w["height"] for w in wins if w["room"] == r["name"] and w["floor"] == r["floor"]) / r["poly"].area
hab = [r for r in rooms if r["rkind"] == "bed" or r["name"] in ("LIVING ROOM", "DINING", "KITCHEN")]
low = [(r["name"], f"{glaz(r):.1%}") for r in hab if glaz(r) < 0.12]
chk("Window area >= 12 % of floor area in living rooms and bedrooms (rule 10)", not low, str(low))
chk("Mamad window area >= 12 % of floor area (rule 10)", glaz(mm) >= 0.12,
    f"{glaz(mm):.1%} - rule 6 fixes the window at 100x100, rule 10 asks 12 %: the two rules conflict")
low = [(r["name"], f"{glaz(r):.1%}") for r in hab + [mm] if glaz(r) < 0.08]
chk("Window area >= 8 % of floor area in every habitable room", not low, str(low))
net = {fl: sum(r["poly"].area for r in RM[fl]) / 1e4 for fl in FL}
chk("Net area per floor within 10 % of the requirements (100 / 83 m2)",
    abs(net["G"] / 100 - 1) <= 0.10 and abs(net["U"] / 83 - 1) <= 0.10, f"G {net['G']:.1f}, U {net['U']:.1f}")
dev = [(r["name"], round(r["poly"].area / 1e4, 1), float(r["doc_area"])) for r in rooms
       if abs(r["poly"].area / 1e4 - float(r["doc_area"])) > max(1.0, 0.2 * float(r["doc_area"]))]
chk("Every room within 20 % (or 1 m2) of its area in the requirements", not dev, f"(room, drawn, required): {dev}")

# ------------------------------------------------------------------ doors
chk("Every door has an opening arc", all(d["tag"] in arcs for d in doors), f"{len(arcs)} arcs / {len(doors)} doors")
bad = [d["tag"] for d in doors if d["tag"] in arcs and abs(arcs[d["tag"]].dxf.radius - d["width"]) > 0.1]
chk("Arc radius equals the door width", not bad, str(bad))
bad = [d["tag"] for d in doors if d["tag"] in arcs and abs((arcs[d["tag"]].dxf.end_angle - arcs[d["tag"]].dxf.start_angle) % 360 - 90) > 0.5]
chk("Every door arc sweeps 90 degrees", not bad, str(bad))


def drawn_len(o):
    b = o["drawn"].bounds
    return (b[2] - b[0]) if o["orient"] == "h" else (b[3] - b[1])


bad = [d["tag"] for d in doors if abs(drawn_len(d) - d["width"]) > 0.1]
chk("Drawn door opening length equals the tagged door width", not bad, str(bad))
sched = {"DOOR": {}, "WINDOW": {}}
if "A-06" in doc.layouts.names():
    for t in doc.layout("A-06").query("TEXT"):
        c = xd(t)
        if c.get("kind") == "cell" and int(c["row"]) > 0:
            sched[c["table"]].setdefault(int(c["row"]), {})[int(c["col"])] = t.dxf.text
srow = lambda tab: {r[0]: r for r in sched[tab].values()}
sd, sw = srow("DOOR"), srow("WINDOW")
bad = [d["tag"] for d in doors if d["tag"] not in sd or float(sd[d["tag"]][1]) != d["width"]]
chk("Door widths in the plans match the door schedule", not bad, str(bad))
bad = [d["tag"] for d in doors if d["tag"] not in sd or float(sd[d["tag"]][2]) != d["height"] or sd[d["tag"]][4] != d["room"]]
chk("Door heights and rooms match the door schedule", not bad, str(bad))
chk("Door schedule has one row per door", len(sd) == len(doors), f"{len(sd)} rows / {len(doors)} doors")
bad = [d["tag"] for d in doors if not d["side"] and d["room"] != "MAMAD" and (d["width"], d["height"]) != (90, 210)]
chk("Interior doors are 90 x 210 cm (rule 2)", not bad, str(bad))
ent = [d for d in doors if d["side"]]
chk("One entrance door, 110 x 220 cm, in an exterior wall (rule 2)",
    len(ent) == 1 and (ent[0]["width"], ent[0]["height"]) == (110, 220)
    and ent[0]["box"].intersects(foot["G"].exterior))
bad = [o["tag"] for o in opens if not any(w["floor"] == o["floor"] and w["box"].buffer(0.01).contains(o["box"]) for w in walls)]
chk("Every door and window sits inside one wall, across its full thickness", not bad, str(bad))
sec = {d["tag"]: sector(d["tag"]) for d in doors if d["tag"] in arcs}
cl = [(a["tag"], b["tag"]) for i, a in enumerate(doors) for b in doors[i + 1:]
      if a["floor"] == b["floor"] and sec[a["tag"]].intersection(sec[b["tag"]]).area > 1]
chk("No two door swings collide", not cl, str(cl))
bad = [d["tag"] for d in doors if sec[d["tag"]].intersection(wall_union[d["floor"]]).area > 5]
chk("No door swing hits a wall", not bad, str(bad))
bad = [(l[2], d["tag"]) for l in labels for d in doors if d["floor"] == l[0] and sec[d["tag"]].contains(Point(l[1]))]
chk("No room label sits inside a door swing", not bad, str(bad))
exp = [f"D{i:02d}" for i in range(1, len(doors) + 1)]
chk("Door marks are unique and consecutive", sorted(d["tag"] for d in doors) == exp)

# ---------------------------------------------------------------- windows
bad = [w["tag"] for w in wins if not w["box"].intersects(foot[w["floor"]].exterior)]
chk("Every window is in an exterior wall", not bad, str(bad))
bad = [w["tag"] for w in wins if abs(drawn_len(w) - w["width"]) > 0.1]
chk("Drawn window length equals the tagged window width", not bad, str(bad))
bad = [w["tag"] for w in wins if w["tag"] not in sw or [float(sw[w["tag"]][k]) for k in (1, 2, 3)] != [w["width"], w["height"], w["sill"]]]
chk("Window width, height and sill match the window schedule", not bad, str(bad))
chk("Window schedule has one row per window", len(sw) == len(wins), f"{len(sw)} rows / {len(wins)} windows")
bad = [(w["tag"], w["sill"]) for w in wins if w["floor"] == "U" and w["sill"] < 105]
chk("Upper-floor window sills are at least 105 cm (rule 10)", not bad, str(bad))
bad = [w["tag"] for w in opens if w["sill"] + w["height"] > (H["H_GF"] if w["floor"] == "G" else H["H_UF"]) - 20]
chk("Every opening leaves at least 20 cm of wall for a lintel", not bad, str(bad))
v = [w for w in wins if w["side"] == "rear" and w["floor"] == "G" and w["room"] == "LIVING ROOM"]
chk("Living-room vitrine faces the garden, >= 400 wide and 240 high (rule 10)",
    any(w["width"] >= 400 and w["height"] >= 240 for w in v), str([(w["width"], w["height"]) for w in v]))
bad = [(a["tag"], b["tag"]) for i, a in enumerate(opens) for b in opens[i + 1:]
       if a["floor"] == b["floor"] and a["box"].distance(b["box"]) < 10]
chk("Openings in the same wall are at least 10 cm apart", not bad, str(bad))
bad = []
for o in opens:
    host = next((w for w in walls if w["floor"] == o["floor"] and w["box"].buffer(0.01).contains(o["box"])), None)
    if host:
        hb, ob = host["box"].bounds, o["box"].bounds
        j = min(ob[0] - hb[0], hb[2] - ob[2]) if o["orient"] == "h" else min(ob[1] - hb[1], hb[3] - ob[3])
        if j < 10:
            bad.append((o["tag"], round(j)))
chk("Every opening keeps a jamb of at least 10 cm to the wall end", not bad, str(bad))
exp = [f"W{i:02d}" for i in range(1, len(wins) + 1)]
chk("Window marks are unique and consecutive", sorted(w["tag"] for w in wins) == exp)
# facade alignment: an upper opening that overlaps (or nearly) a ground opening must share its axis
mis = []
for side in ("front", "rear", "left", "right"):
    rng = lambda o: (o["box"].bounds[0], o["box"].bounds[2]) if o["orient"] == "h" else (o["box"].bounds[1], o["box"].bounds[3])
    g = [o for o in opens if o["side"] == side and o["floor"] == "G"]
    u = [o for o in opens if o["side"] == side and o["floor"] == "U"]
    for a in u:
        for b in g:
            (a0, a1), (b0, b1) = rng(a), rng(b)
            off = (a0 + a1) / 2 - (b0 + b1) / 2
            if min(a1, b1) - max(a0, b0) > -50 and abs(off) > 1:
                mis.append(f"{side}: {a['tag']} over {b['tag']} axis offset {off:+.0f} cm")
chk("Upper-floor openings are aligned with the ground-floor openings below them", not mis, "; ".join(mis))

# ------------------------------------------------------------------- tags
bad = [o["tag"] for o in opens if len(tags.get(o["tag"], [])) != 1]
chk("Every door and window has exactly one mark bubble in the plans", not bad, str(bad))
bad = []
for o in opens:
    for c in tags.get(o["tag"], []):
        p = loc((c.dxf.center.x, c.dxf.center.y), o["floor"])
        if o["box"].distance(Point(p)) > 60:
            bad.append(o["tag"])
chk("Every mark bubble is within 60 cm of its opening", not bad, str(bad))
bad = [o["tag"] for o in opens for c in tags.get(o["tag"], [])
       if Point(loc((c.dxf.center.x, c.dxf.center.y), o["floor"])).buffer(c.dxf.radius).intersection(wall_union[o["floor"]]).area > 1]
chk("No mark bubble is drawn on top of a wall", not bad, str(bad))

# ------------------------------------------------------------- dimensions
pd = {fl: {"front": [], "rear": [], "left": [], "right": []} for fl in FL}
offwall, wrongval = [], []
for dm in msp.query('DIMENSION[layer=="DIMENSIONS"]'):
    p2, p3 = dm.dxf.defpoint2, dm.dxf.defpoint3
    if p2.y < -1500:
        continue                      # dimensions that belong to the sections
    fl = flo(p2.x)
    a, b = loc((p2.x, p2.y), fl), loc((p3.x, p3.y), fl)
    x0, y0, x1, y1 = foot[fl].bounds
    side = None
    if abs(a[1] - y0) < 0.01 and abs(b[1] - y0) < 0.01: side = "front"
    elif abs(a[1] - y1) < 0.01 and abs(b[1] - y1) < 0.01: side = "rear"
    elif abs(a[0] - x0) < 0.01 and abs(b[0] - x0) < 0.01: side = "left"
    elif abs(a[0] - x1) < 0.01 and abs(b[0] - x1) < 0.01: side = "right"
    if side is None or not foot[fl].exterior.buffer(0.01).contains(LineString([a, b])):
        offwall.append((fl, a, b)); continue
    lo_, hi_ = sorted((a[0], b[0]) if side in ("front", "rear") else (a[1], b[1]))
    pd[fl][side].append((lo_, hi_))
    if abs(dm.get_measurement() - (hi_ - lo_)) > 0.01:
        wrongval.append((fl, side, lo_, hi_))
chk("All plan dimension lines touch the outer face of an exterior wall", not offwall, f"{len(offwall)} off the walls")
chk("Each dimension starts and ends on the same wall face", not offwall)
chk("Dimensions exist on all four sides of both plans", all(len(pd[fl][s]) >= 2 for fl in FL for s in pd[fl]),
    str({fl: {s: len(v) for s, v in pd[fl].items()} for fl in FL}))
chk("Measured value of every dimension equals the drawn distance", not wrongval, str(wrongval))
bad = []
for fl in FL:
    x0, y0, x1, y1 = foot[fl].bounds
    for s, lst in pd[fl].items():
        L = (x1 - x0) if s in ("front", "rear") else (y1 - y0)
        overall = [d for d in lst if abs(d[1] - d[0] - L) < 0.01]
        chain = sorted(d for d in lst if d not in overall[:1])
        cont = all(abs(a[1] - b[0]) < 0.01 for a, b in zip(chain, chain[1:]))
        if len(overall) < 1 or abs(sum(b - a for a, b in chain) - L) > 0.01 or not cont:
            bad.append((fl, s))
chk("Each dimension chain is continuous and adds up to the overall dimension", not bad, str(bad))
bad = []
for fl in FL:
    for s, lst in pd[fl].items():
        pts = {round(v) for d in lst for v in d}
        need = set()
        for o in opens:
            if o["floor"] == fl and o["side"] == s:
                b = o["box"].bounds
                need |= {round(b[0]), round(b[2])} if o["orient"] == "h" else {round(b[1]), round(b[3])}
        if not need <= pts:
            bad.append((fl, s, sorted(need - pts)))
chk("Every exterior opening edge is picked up by a dimension", not bad, str(bad))

# ------------------------------------------------------------------ stairs
chk("Riser height does not exceed 17.5 cm", H["RISER"] <= 17.5, f"{H['RISER']:.2f}")
chk("Riser height equals 17 cm (rule 3)", abs(H["RISER"] - 17) < 0.01,
    f"{H['RISER']:.2f} - 20 risers over a 320 floor-to-floor (2.80 wall + 0.40 slab as instructed) give 16.0")
chk("Risers x riser height = floor-to-floor height", abs(H["N_RISERS"] * H["RISER"] - H["F2F"]) < 0.01, f"{H['N_RISERS'] * H['RISER']:.1f} / {H['F2F']:.0f}")
chk("Number of risers = 20 (rule 3)", H["N_RISERS"] == 20)
chk("Tread = 29 cm and not below 26 cm (rule 3)", H["TREAD"] == 29)
c = 2 * H["RISER"] + H["TREAD"]
chk("Comfort formula 2R + T between 60 and 65 cm", 60 <= c <= 65, f"{c:.1f}")
chk("Stair width 100 cm, landing at least as deep as the width (rule 3)", H["STAIR_W"] == 100 and H["LANDING"] >= H["STAIR_W"])
chk("Stair railing height 105 cm (rule 3)", H["RAIL_H"] == 105)
cnt = {}
for fl in FL:
    s = room(fl, "STAIRS")["poly"]
    cnt[fl] = sum(1 for l in msp.query('LINE[layer=="STAIRS"]') if flo(l.dxf.start.x) == fl
                  and abs(l.dxf.start.y - l.dxf.end.y) < 0.01 and s.buffer(1).contains(Point(loc((l.dxf.start.x, l.dxf.start.y), fl))))
chk("Plans show 20 riser lines per floor (2 flights x 10)", all(v == 20 for v in cnt.values()), str(cnt))
chk("Stair well is in the same place on both floors", room("G", "STAIRS")["poly"].equals(room("U", "STAIRS")["poly"]))
nums = sorted(int(t.dxf.text) for t in msp.query('TEXT[layer=="SECTIONS"]') if t.dxf.text.isdigit())
chk("Section A-A numbers the steps 1 to 20", nums == list(range(1, 21)), str(nums))
well = room("G", "STAIRS")["poly"].bounds
need = H["LANDING"] + (H["N_RISERS"] / 2 - 1) * H["TREAD"]
chk("Stair well is long enough for landing + 9 treads per flight", well[3] - well[1] >= need - 0.01, f"{well[3] - well[1]:.0f} / {need:.0f}")

# ------------------------------------------------------ heights, elevations
chk("Floor-to-floor = ground wall height + slab", H["F2F"] == H["H_GF"] + H["T_SLAB"], f"{H['F2F']:.0f}")
chk("Storey heights follow rule 4 (3.00 m ground, 2.80 m upper)", H["H_GF"] == 300 and H["H_UF"] == 280,
    f"drawn {H['H_GF'] / 100:.2f} / {H['H_UF'] / 100:.2f} as instructed for the sections")
chk("Exterior wall thickness follows rule 5 (30 cm)", H["T_EXT"] == 30, f"drawn {H['T_EXT']:.0f} as instructed for the plans")
chk("Ridge does not exceed +9.00 m (requirements document)", H["RIDGE_TOP"] <= 900,
    f"top of tiles {H['RIDGE_TOP'] / 100:+.2f}, structure {H['RIDGE_STRUCT'] / 100:+.2f} with the 34 degree roof")
best = None
for e in msp.query('LWPOLYLINE[layer=="ELEV_LEFT"]'):
    p = e.get_points("xy")
    if len(p) < 6:
        continue                      # v1.1: skip level-mark triangles, measure the roof outline only
    i = max(range(len(p)), key=lambda k: p[k][1])
    if best is None or p[i][1] > best[0]:
        q = p[i - 1]
        best = (p[i][1], math.degrees(math.atan2(p[i][1] - q[1], abs(p[i][0] - q[0]))))
chk("Roof slope measured on the left elevation = 34 degrees", best and abs(best[1] - 34) < 0.2, f"{best[1]:.1f}")
chk("Covered parking clear height >= 220 cm", H["CAR_CLEAR"] >= 220, f"{H['CAR_CLEAR']:.0f}")
bad = []
for side in ("front", "rear", "left", "right"):
    t = sorted(x.dxf.text for x in msp.query(f'TEXT[layer=="ELEV_{side.upper()}"]') if re.fullmatch(r"[DW]\d\d", x.dxf.text))
    if t != sorted(o["tag"] for o in opens if o["side"] == side):
        bad.append(side)
chk("Each elevation shows exactly the openings of that side of the plans", not bad, str(bad))
bad = []
for side in ("front", "rear", "left", "right"):
    t = " ".join(x.dxf.text for x in msp.query(f'TEXT[layer=="ELEV_{side.upper()}"]'))
    if not all(k in t for k in ("+-0.00", f"{H['F2F'] / 100:+.2f}", f"{H['RIDGE_TOP'] / 100:+.2f}")):
        bad.append(side)
chk("Each elevation marks the floor levels and the ridge level in metres", not bad, str(bad))
bad = []
ys = {"ELEV_FRONT": None}
for o in opens:
    if not o["side"]:
        continue
    L = "ELEV_" + o["side"].upper()
    lab = next((x for x in msp.query(f'TEXT[layer=="{L}"]') if x.dxf.text == o["tag"]), None)
    base = min(v[1] for e in msp.query(f'LWPOLYLINE[layer=="{L}"]') if e.dxf.get("lineweight", 0) == 70 for v in e.get_points("xy"))
    z_expected = base - H["GRADE"] + (0 if o["floor"] == "G" else H["F2F"]) + o["sill"] + o["height"] + 9
    if lab is None or abs(lab.get_placement()[1].y - z_expected) > 0.5:
        bad.append(o["tag"])
chk("Openings in the elevations sit at sill + height taken from the plans", not bad, str(bad))
st = " ".join(x.dxf.text for x in msp.query('TEXT[layer=="SECTIONS"]'))
chk("Sections carry a level chain with every level", all(f"{v / 100:+.2f}" in st or (v == 0 and "+-0.00" in st)
    for v in (H["FOUND"], H["GRADE"], 0, H["H_GF"], H["F2F"], H["EAVE"], H["RIDGE_STRUCT"])))

# ------------------------------------------------------------------ sheets
names = [n for n in doc.layouts.names() if n != "Model"]
chk("Exactly six sheets A-01 .. A-06", sorted(names) == [f"A-0{i}" for i in range(1, 7)], str(sorted(names)))
tb_bad, date_bad, disc_bad, vp_out, vp_ov, vp_scale, size_bad, cross = [], [], [], [], [], [], [], []
today = "29.12.2026"
for n in names:
    lay = doc.layout(n)
    if (round(lay.dxf.paper_width), round(lay.dxf.paper_height)) != (841, 594):
        size_bad.append(n)
    tb = {xd(t)["field"]: t.dxf.text for t in lay.query("TEXT") if xd(t).get("kind") == "titleblock"}
    if not all(tb.get(k) for k in ("PROJECT", "SHEET No.", "SCALE", "DATE")) or n not in tb.get("SHEET No.", ""):
        tb_bad.append(n)
    if tb.get("DATE") != today:
        date_bad.append(n)
    if not any(xd(t).get("kind") == "disclaimer" and "NOT FOR CONSTRUCTION" in t.dxf.text for t in lay.query("TEXT")):
        disc_bad.append(n)
    vx = [l.dxf.start.x for l in lay.query("LINE") if abs(l.dxf.start.x - l.dxf.end.x) < 0.01 and l.dxf.start.y < 80 and l.dxf.end.y < 80]
    for t in lay.query("TEXT"):
        p = t.get_placement()[1]
        if p.y < 72:
            x_end = p.x + 0.75 * t.dxf.height * len(t.dxf.text)
            if any(p.x < v < x_end for v in vx) or x_end > 831:
                cross.append((n, t.dxf.text[:25]))
    vps = [v for v in lay.query("VIEWPORT") if xd(v).get("kind") == "viewport"]
    bx = [box(v.dxf.center.x - v.dxf.width / 2, v.dxf.center.y - v.dxf.height / 2,
              v.dxf.center.x + v.dxf.width / 2, v.dxf.center.y + v.dxf.height / 2) for v in vps]
    frame = box(10, 72, 831, 584)
    if any(not frame.buffer(0.01).contains(b) for b in bx):
        vp_out.append(n)
    if any(a.intersection(b).area > 0.01 for i, a in enumerate(bx) for b in bx[i + 1:]):
        vp_ov.append(n)
    for v in vps:
        if abs(v.dxf.view_height / v.dxf.height * 10 - 50) > 0.01 or tb.get("SCALE") != "1:50":
            vp_scale.append(n)
chk("Every sheet is A1 landscape (841 x 594 mm)", not size_bad, str(size_bad))
chk("Every sheet has project name, sheet number, scale and date in the title block", not tb_bad, str(tb_bad))
chk("Title-block date is today's date (29.12.2026)", not date_bad, str(date_bad))
chk("Every sheet carries the 'concept only' note", not disc_bad, str(disc_bad))
chk("Title-block texts stay inside their cells", not cross, str(cross))
chk("Every drawing viewport lies inside the sheet frame, above the title block", not vp_out, str(vp_out))
chk("Viewports on a sheet do not overlap", not vp_ov, str(vp_ov))
chk("Every viewport is at the stated scale 1:50", not vp_scale, str(sorted(set(vp_scale))))
nvp = sum(len([v for v in doc.layout(n).query("VIEWPORT") if xd(v).get("kind") == "viewport"]) for n in names)
chk("The sheets hold 8 drawings: 2 plans, 4 elevations, 2 sections", nvp == 8, f"{nvp}")
chk("Version number is stored in the file", bool(H.get("VERSION")), f"v{H.get('VERSION')}")

# ------------------------------------------------------------------ report
fails = [r for r in R if not r[2]]
out = [f"QA REPORT - house_qa.py v{VERSION} - file {os.path.basename(F)} (drawing v{H.get('VERSION')})",
       "CONCEPT DESIGN ONLY - NOT FOR PERMIT, NOT FOR CONSTRUCTION", ""]
for i, t, ok, d in R:
    out.append(f"{i:3d}  {'PASS' if ok else 'FAIL'}  {t}" + (f"   [{d}]" if d and (not ok or len(d) < 60) else ""))
out += ["", f"TOTAL {len(R)} checks: {len(R) - len(fails)} passed, {len(fails)} failed"]
print("\n".join(out))
rep = os.path.join(HERE, "qa_report.txt")
if "--save" in sys.argv:
    rep = os.path.join(HERE, sys.argv[sys.argv.index("--save") + 1])
open(rep, "w").write("\n".join(out) + "\n")
