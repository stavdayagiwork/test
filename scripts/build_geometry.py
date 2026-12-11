#!/usr/bin/env python3
"""Generate the app's 2D front/back body geometry from the OrganUI muscles-3d model.

Source model: BodyParts3D 3.0, (c) The Database Center for Life Science (DBCLS),
CC BY-SA 2.1 Japan, as adapted by OrganUI (github.com/organui/muscles-3d,
public/models/muscles.glb). The generated files are adaptations of that model
and are distributed under CC BY-SA 2.1 Japan (see docs/MODEL_ATTRIBUTION.md).

What this script does (and nothing else): orthographic projection of every
muscle mesh to a front (+Z) and back (-Z) view with a z-buffer, tracing the
visible outline of each muscle, splitting paired muscles into the patient's
right/left at the body midline, splitting trapezius into upper vs middle/lower
fibres at the top of infraspinatus (a scapular-spine proxy), and simplifying
the outlines (Douglas-Peucker). No anatomy is drawn by hand.

Usage: python3 scripts/build_geometry.py path/to/muscles.glb
Requires: numpy, Pillow.
"""
import json, struct, sys, os
import numpy as np
from PIL import Image, ImageFilter

GLB = sys.argv[1] if len(sys.argv) > 1 else 'muscles.glb'
OUT = os.path.join(os.path.dirname(__file__), '..', 'src', 'geometry')
H, W = 1760, 800             # render resolution
VB_W, VB_H = 200, 440         # app viewBox
K = VB_H / H                  # render px -> viewBox units
MIN_AREA = 60                 # render px; smaller fragments are dropped
EPS_REGION, EPS_BASE = 1.2, 2.0  # simplification tolerance in render px

# catalog id -> model structures. Side: 'pair' split at midline, 'C' midline/unsplit.
MAP = {
    'temple': (['temporalis', 'temporoparietalis'], 'pair'),
    'forehead': (['frontalis'], 'C'),
    'occiput': (['occipitalis'], 'C'),
    'scm': (['sternocleidomastoid'], 'pair'),
    'trap-upper': (['trapezius'], 'pair'),        # split by height below
    'trap-midlower': (['trapezius'], 'pair'),
    'levator-scapulae': (['levator-scapulae'], 'pair'),
    'deltoid': (['deltoid'], 'pair'),
    'infraspinatus': (['infraspinatus'], 'pair'),
    'teres-major': (['teres-major'], 'pair'),
    'latissimus': (['latissimus-dorsi'], 'pair'),
    'pec-major': (['pectoralis-major'], 'pair'),
    'serratus-anterior': (['serratus-anterior'], 'pair'),
    'biceps': (['biceps-brachii'], 'pair'),
    'triceps': (['triceps-brachii'], 'pair'),
    'forearm-flexors': (['flexor-carpi-radialis', 'flexor-carpi-ulnaris', 'palmaris-longus',
                         'pronator-teres', 'flexor-digitorum-superficialis'], 'pair'),
    'forearm-extensors': (['extensor-carpi-radialis-longus', 'extensor-carpi-radialis-brevis',
                           'extensor-digitorum', 'extensor-digiti-minimi', 'extensor-carpi-ulnaris'], 'pair'),
    'rectus-abdominis': (['rectus-abdominis'], 'pair'),
    'ext-oblique': (['external-oblique'], 'pair'),
    'erector-spinae': (['iliocostalis', 'longissimus', 'spinalis'], 'pair'),
    'gluteus-medius': (['gluteus-medius'], 'pair'),
    'gluteus-maximus': (['gluteus-maximus'], 'pair'),
    'tfl': (['tensor-fasciae-latae'], 'pair'),
    'quadriceps': (['rectus-femoris', 'vastus-lateralis', 'vastus-medialis', 'vastus-intermedius'], 'pair'),
    'adductors': (['adductor-longus', 'adductor-magnus', 'adductor-brevis'], 'pair'),
    'hamstrings': (['biceps-femoris', 'semitendinosus', 'semimembranosus'], 'pair'),
    'tibialis-anterior': (['tibialis-anterior'], 'pair'),
    'gastrocnemius': (['gastrocnemius'], 'pair'),
    'soleus': (['soleus'], 'pair'),
}


# Muscles hidden under a superficial one in a view but clinically important there: drawn from their
# own footprint, flagged deep (UI shows a dashed outline). Exclusions: anterior muscles that only
# peek through at the midline in the back view.
# Thin strips that fragment at 3px closing (front upper trapezius ridge).
CLOSE_K = {'trap-upper': 9}
# Thin subcutaneous sheets drawn as if transparent: what lies under them is shown instead.
TRANSPARENT = ['platysma']
DEEP = {'back': ['levator-scapulae']}
EXCLUDE = {'back': ['rectus-abdominis']}
OVERLAY = {'front': {'rectus-abdominis': ['external-oblique', 'internal-oblique', 'transversus-abdominis', 'linea-alba', 'pyramidalis']}}


def load(path):
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + jl])
    bin0 = 20 + jl + 8

    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        dt = np.dtype({5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']])
        n = {'SCALAR': 1, 'VEC3': 3}[a['type']]
        off = bin0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = v.get('byteStride') or dt.itemsize * n
        arr = np.ndarray((a['count'], n), dt, b, off, (stride, dt.itemsize)).copy()
        return arr if n > 1 else arr[:, 0]

    meshes = []
    for node in j['nodes']:
        assert 'rotation' not in node and 'matrix' not in node
        p = j['meshes'][node['mesh']]['primitives'][0]
        P = acc(p['attributes']['POSITION']).astype(float)
        if 'scale' in node: P = P * node['scale']
        if 'translation' in node: P = P + node['translation']
        meshes.append({'name': node['name'], 'P': P, 'I': acc(p['indices']).reshape(-1, 3).astype(np.int64)})
    return meshes


def rasterize(meshes, view, ymax, scale, cx):
    """z-buffered label image by adaptive triangle subdivision (all triangles < ~0.7 px)."""
    zbuf = np.full(H * W, -np.inf); lab = np.full(H * W, -1, np.int32)
    for k, m in enumerate(meshes):
        P = m['P']
        x = (P[:, 0] - cx) * scale; z = P[:, 2]
        if view == 'back': x, z = -x, -z
        V = np.stack([x + W / 2, (ymax - P[:, 1]) * scale + 20, z], 1)
        T = V[m['I']]                                   # (n,3,3)
        while len(T):
            e = np.max(np.stack([np.hypot(*(T[:, a, :2] - T[:, b, :2]).T) for a, b in ((0, 1), (1, 2), (2, 0))]), 0)
            small = e < 0.7
            S = T[small]
            pts = np.concatenate([S.reshape(-1, 3), S.mean(1)])
            xi = pts[:, 0].astype(int); yi = pts[:, 1].astype(int)
            ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
            idx = yi[ok] * W + xi[ok]; zz = pts[ok, 2]
            o = np.argsort(zz, kind='stable'); idx, zz = idx[o], zz[o]
            better = zz > zbuf[idx]
            # last write wins for duplicate indices -> highest z among sorted
            zbuf[idx[better]] = zz[better]; lab[idx[better]] = k
            B = T[~small]
            if not len(B): break
            a, b_, c = B[:, 0], B[:, 1], B[:, 2]
            ab, bc, ca = (a + b_) / 2, (b_ + c) / 2, (c + a) / 2
            T = np.concatenate([np.stack(t, 1) for t in ((a, ab, ca), (ab, b_, bc), (ca, bc, c), (ab, bc, ca))])
    return lab.reshape(H, W)


def close(mask, k=3):
    im = Image.fromarray((mask * 255).astype(np.uint8))
    im = im.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k))
    return np.array(im) > 127


def components(mask):
    """4-connected components; returns list of boolean masks."""
    seen = np.zeros_like(mask); out = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]: continue
        stack = [(y0, x0)]; seen[y0, x0] = True; pix = []
        while stack:
            y, x = stack.pop(); pix.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; stack.append((ny, nx))
        if len(pix) >= MIN_AREA:
            c = np.zeros_like(mask); py, px = zip(*pix); c[py, px] = True; out.append(c)
    return out


def outer_loop(mask):
    """Trace the outer boundary of one component along pixel edges (CCW loop of corner points)."""
    m = np.pad(mask, 1)
    # directed edges with the filled pixel on the left
    edges = {}
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        if not m[y - 1, x]: edges[(x, y)] = (x + 1, y)          # top edge, left->right... filled below
        if not m[y + 1, x]: edges[(x + 1, y + 1)] = (x, y + 1)
        if not m[y, x - 1]: edges[(x, y + 1)] = (x, y)
        if not m[y, x + 1]: edges[(x + 1, y)] = (x + 1, y + 1)
    # pick the loop that contains the top-left-most corner (outer boundary)
    start = min(edges, key=lambda p: (p[1], p[0]))
    loop = [start]; cur = edges[start]
    while cur != start and len(loop) < 200000:
        loop.append(cur); cur = edges[cur]
    return np.array(loop, float) - 1


def dp(pts, eps):
    """Douglas-Peucker on a closed loop."""
    if len(pts) < 4: return pts
    keep = np.zeros(len(pts), bool); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1: continue
        a, b = pts[i], pts[j]; seg = pts[i + 1:j]
        u = b - a; v = seg - a
        d = np.abs(u[0] * v[:, 1] - u[1] * v[:, 0]) / (np.hypot(*u) or 1)
        k = int(np.argmax(d))
        if d[k] > eps:
            keep[i + 1 + k] = True; stack += [(i, i + 1 + k), (i + 1 + k, j)]
    return pts[keep]


def to_path(mask, eps, k=3):
    parts = []
    for comp in components(close(mask, k)):
        loop = dp(outer_loop(comp), eps) * K
        if len(loop) < 3: continue
        parts.append('M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in loop) + ' Z')
    return ' '.join(parts)


def main():
    meshes = load(GLB)
    names = [m['name'] for m in meshes]
    idx = {n: i for i, n in enumerate(names)}
    A = np.vstack([m['P'] for m in meshes])
    ymin, ymax = A[:, 1].min(), A[:, 1].max()
    scale = (H - 40) / (ymax - ymin)
    midx = meshes[idx['linea-alba']]['P'][:, 0].mean()       # body midline
    infra_top = meshes[idx['infraspinatus']]['P'][:, 1].max()  # scapular-spine proxy
    split_row = (ymax - infra_top) * scale + 20
    mapped = {n for ids, _ in MAP.values() for n in ids}
    used_by = {}
    for rid, (ids, _) in MAP.items():
        for n in ids: used_by.setdefault(n, rid)
    report = {}

    for view in ('front', 'back'):
        cache = os.environ.get('GEOM_CACHE') and f"{os.environ['GEOM_CACHE']}/{view}.npy"
        if cache and os.path.exists(cache):
            lab = np.load(cache)
        else:
            lab = rasterize(meshes, view, ymax, scale, midx)
            if cache: np.save(cache, lab)
        tp = np.isin(lab, [idx[n] for n in TRANSPARENT if n in idx])
        if tp.any():
            ys, xs = np.nonzero(tp)
            cand = []
            for k, m in enumerate(meshes):
                if m['name'] in TRANSPARENT: continue
                sy = (ymax - m['P'][:, 1]) * scale + 20
                if sy.max() >= ys.min() and sy.min() <= ys.max(): cand.append(k)
            sub = rasterize([meshes[k] for k in cand], view, ymax, scale, midx)
            under = np.where(sub >= 0, np.array(cand + [-1])[sub], -1)
            lab = np.where(tp, under, lab)
        # BodyParts3D's external-oblique mesh includes its aponeurosis (anterior rectus sheath),
        # which hides rectus abdominis entirely in the front view. Re-expose RA where only
        # abdominal-wall sheets cover it; structures truly in front (pectoralis major) stay.
        for under, sheets in OVERLAY.get(view, {}).items():
            foot = rasterize([meshes[idx[under]]], view, ymax, scale, midx) == 0
            cover = np.isin(lab, [idx[n] for n in sheets])
            lab = np.where(foot & cover, idx[under], lab)
        cols = np.arange(W)[None, :].repeat(H, 0); rows = np.arange(H)[:, None].repeat(W, 1)
        screen_left = cols < W / 2
        # front view: patient's RIGHT is on the screen's left; back view: patient's LEFT
        side_of = lambda left: np.where(left, 'R' if view == 'front' else 'L', 'L' if view == 'front' else 'R')
        side_img = side_of(screen_left)

        skin = to_path(lab >= 0, EPS_BASE)
        base = []
        for k, n in enumerate(names):
            if n in mapped: continue
            mk = lab == k
            if mk.sum() < MIN_AREA: continue
            d = to_path(mk, EPS_BASE)
            if d: base.append(d)

        regions = []
        for rid, (ids, kind) in MAP.items():
            if rid in EXCLUDE.get(view, []) or rid in DEEP.get(view, []): continue
            mk = np.isin(lab, [idx[n] for n in ids])
            if rid == 'trap-upper': mk &= rows < split_row
            if rid == 'trap-midlower': mk &= rows >= split_row
            sides = ['C'] if kind == 'C' else ['R', 'L']
            for side in sides:
                sm = mk if side == 'C' else (mk & (side_img == side))
                area = int(sm.sum())
                report[f'{view}:{rid}:{side}'] = area
                if area < MIN_AREA * 2: continue
                d = to_path(sm, EPS_REGION, CLOSE_K.get(rid, 3))
                if d: regions.append({'id': rid, 'side': side, 'd': d, 'mirrored': False})
        for rid in DEEP.get(view, []):
            ids, kind = MAP[rid]
            foot = np.zeros((H, W), bool)
            for n in ids: foot |= rasterize([meshes[idx[n]]], view, ymax, scale, midx) == 0
            for side in (['C'] if kind == 'C' else ['R', 'L']):
                sm = foot if side == 'C' else (foot & (side_img == side))
                report[f'{view}:{rid}:{side}:deep'] = int(sm.sum())
                d = to_path(sm, EPS_REGION)
                if d: regions.append({'id': rid, 'side': side, 'd': d, 'mirrored': False, 'deep': True})

        js = [
            '// GENERATED by scripts/build_geometry.py - do not edit by hand.',
            '// Derived from BodyParts3D 3.0, (c) DBCLS, CC BY-SA 2.1 Japan, via OrganUI muscles-3d.',
            '// This file is an adaptation of that model and is licensed CC BY-SA 2.1 Japan.',
            '// See docs/MODEL_ATTRIBUTION.md.',
            f'const skin = {json.dumps(["<path class=\"silhouette\" d=\"" + skin + "\"/>"] + ["<path class=\"base\" d=\"" + d + "\"/>" for d in base])};',
            f'const regions = {json.dumps(regions)};',
            f"export default {{ view: '{view}', viewBox: '0 0 {VB_W} {VB_H}', skin, regions }};",
            '',
        ]
        open(os.path.join(OUT, f'{view}.js'), 'w').write('\n'.join(js))
        print(view, 'regions', len(regions), 'base', len(base), 'bytes', sum(map(len, js)))
    json.dump(report, open(os.path.join(os.path.dirname(__file__), 'geometry_report.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
