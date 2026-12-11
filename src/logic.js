// Pure logic, no DOM. Tested by tests/data.test.js.
import { VIEWS } from './geometry/index.js';
import { CATALOG } from './data/catalog.js';
import { REFERRALS } from './data/referrals.js';
import { FIGURE_WIDTH } from './geometry/build.js';

export const SIDE_HE = { R: 'ימין', L: 'שמאל', C: 'מרכז' };

export function viewsFor(id) {
  return Object.keys(VIEWS).filter((v) => VIEWS[v].regions.some((r) => r.id === id));
}

export function hasRegion(view, id, side) {
  return VIEWS[view].regions.some((r) => r.id === id && r.side === side);
}

// Prefer staying in the current view; otherwise the first view that draws it.
export function pickView(id, current) {
  const vs = viewsFor(id);
  return vs.includes(current) ? current : vs[0];
}

// Which side of the SCREEN a region instance lands on ('left' | 'right' | 'center').
export function screenHalf(region) {
  const xs = [...region.d.matchAll(/-?\d+(\.\d+)?/g)].map((x) => Number(x[0])).filter((_, i) => i % 2 === 0);
  const mean = xs.reduce((a, b) => a + b, 0) / xs.length;
  const x = region.mirrored ? FIGURE_WIDTH - mean : mean;
  if (Math.abs(x - FIGURE_WIDTH / 2) < 4) return 'center';
  return x < FIGURE_WIDTH / 2 ? 'left' : 'right';
}

// Sources that may refer pain to the marked region {id, side}.
// A midline target (side 'C') can be fed from either side.
export function sourcesFor(target) {
  const out = [];
  for (const r of REFERRALS) {
    if (!r.zones.includes(target.id)) continue;
    const sides = target.side === 'C' ? ['R', 'L'] : [target.side];
    for (const side of sides) out.push({ id: r.source, side, evidence: r.evidence, ref: r.source_ref });
  }
  return out;
}

// Where a source muscle may send pain.
export function referralsFrom(id) {
  return REFERRALS.filter((r) => r.source === id);
}

export function searchRegions(query) {
  const q = query.trim().toLowerCase();
  if (!q) return [];
  return Object.entries(CATALOG)
    .filter(([id, c]) => c.he.includes(q) || c.en.toLowerCase().includes(q) || id.includes(q))
    .map(([id]) => id);
}

export function sidesFor(id) {
  const s = new Set();
  for (const v of Object.values(VIEWS)) for (const r of v.regions) if (r.id === id) s.add(r.side);
  return ['R', 'L', 'C'].filter((x) => s.has(x));
}
