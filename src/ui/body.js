// Renders one geometry view as SVG markup. Maps 1:1 to a future <BodyFigure> component.
import { MIRROR } from '../geometry/build.js';
import { CATALOG } from '../data/catalog.js';
import { SIDE_HE } from '../logic.js';

const same = (a, r) => a && a.id === r.id && a.side === r.side;

export function renderBody(geom, state) {
  const regions = geom.regions.map((r) => {
    const c = CATALOG[r.id];
    const cls = ['region', c.kind];
    if (r.deep) cls.push('deep');
    if (same(state.pain, r)) cls.push('is-pain');
    if (state.sources.some((s) => same(s, r))) cls.push('is-source');
    if (same(state.focus, r)) cls.push('is-focus');
    const label = `${c.he}${r.deep ? ' (שכבה עמוקה)' : ''}, ${SIDE_HE[r.side]}`;
    const t = r.mirrored ? ` transform="${MIRROR}"` : '';
    return `<path class="${cls.join(' ')}" d="${r.d}"${t} data-id="${r.id}" data-side="${r.side}" tabindex="0" role="button" aria-label="${label}" aria-pressed="${same(state.pain, r)}"/>`;
  });
  const labelSide = geom.view === 'front'
    ? ['ימין', 'שמאל'] // front view: patient's right is on the screen's left
    : ['שמאל', 'ימין'];
  return `<svg class="figure" viewBox="${geom.viewBox}" role="group" aria-label="גוף, מבט ${geom.view === 'front' ? 'קדמי' : 'אחורי'}">
  <g class="skin" aria-hidden="true">${geom.skin.join('')}</g>
  <g class="regions">${regions.join('')}</g>
  <text class="side-tag" x="4" y="14" aria-hidden="true">${labelSide[0]}</text>
  <text class="side-tag" x="196" y="14" text-anchor="end" aria-hidden="true">${labelSide[1]}</text>
</svg>`;
}
