// App controller: state + events. Maps to a future <App> with useState.
import { VIEWS } from './geometry/index.js';
import { CATALOG } from './data/catalog.js';
import { renderBody } from './ui/body.js';
import { renderSheet } from './ui/sheet.js';
import { SIDE_HE, pickView, sourcesFor, searchRegions, sidesFor, hasRegion } from './logic.js';

const NEARBY_PX = 14;

const state = {
  view: 'front',
  pain: null, // {id, side}
  sources: [], // [{id, side}] highlighted on the figure
  focus: null, // source the user asked to see
  nearby: [], // small regions close to the tap point
  query: '',
};

const $ = (s) => document.querySelector(s);

function setState(patch) {
  Object.assign(state, patch);
  render();
}

function mark(id, side, nearby = []) {
  const sources = sourcesFor({ id, side });
  setState({ pain: { id, side }, sources, focus: null, nearby, view: pickView(id, state.view) });
}

function render() {
  // Remember keyboard focus on a region: re-rendering replaces the nodes.
  const f = document.activeElement?.closest?.('#figure .region');
  const keep = f ? `#figure .region[data-id="${f.dataset.id}"][data-side="${f.dataset.side}"]` : null;

  $('#figure').innerHTML = renderBody(VIEWS[state.view], state);
  if (keep) $(keep)?.focus();

  // The pain mark must stay visible when the current view does not draw it
  // (e.g. biceps pain while showing infraspinatus on the back).
  const ref = $('#pain-ref');
  const p = state.pain;
  if (p && !hasRegion(state.view, p.id, p.side)) {
    const back = pickView(p.id, state.view);
    ref.innerHTML = `<span>הכאב שסימנת: <b>${CATALOG[p.id].he} ${SIDE_HE[p.side]}</b> (מבט ${back === 'front' ? 'קדמי' : 'אחורי'})</span><button class="chip" data-view="${back}">חזור לכאב</button>`;
    ref.hidden = false;
  } else {
    ref.hidden = true;
    ref.innerHTML = '';
  }
  $('#sheet').innerHTML = renderSheet(state);
  for (const b of document.querySelectorAll('[data-view]')) b.setAttribute('aria-pressed', String(b.dataset.view === state.view));
  $('#view-hint').textContent = state.view === 'front'
    ? 'מבט קדמי: צד ימין של הגוף מוצג בצד שמאל של המסך'
    : 'מבט אחורי: צד ימין של הגוף מוצג בצד ימין של המסך';
  renderSearch();
}

function renderSearch() {
  const ids = searchRegions(state.query).slice(0, 6);
  $('#results').innerHTML = ids.flatMap((id) => sidesFor(id).map((side) =>
    `<li><button class="chip" data-action="mark" data-id="${id}" data-side="${side}">${CATALOG[id].he} · ${SIDE_HE[side]}</button></li>`)).join('');
}

// Regions whose on-screen box is within NEARBY_PX of the tap, other than the hit one.
function nearbyRegions(x, y, hit) {
  const out = [];
  for (const el of document.querySelectorAll('#figure .region')) {
    if (el === hit) continue;
    const r = el.getBoundingClientRect();
    const dx = Math.max(r.left - x, 0, x - r.right);
    const dy = Math.max(r.top - y, 0, y - r.bottom);
    if (Math.hypot(dx, dy) <= NEARBY_PX) out.push({ id: el.dataset.id, side: el.dataset.side });
  }
  return out.slice(0, 3);
}

$('#figure').addEventListener('click', (e) => {
  const el = e.target.closest('.region');
  if (!el) return;
  mark(el.dataset.id, el.dataset.side, nearbyRegions(e.clientX, e.clientY, el));
});

$('#figure').addEventListener('keydown', (e) => {
  const el = e.target.closest('.region');
  if (!el || (e.key !== 'Enter' && e.key !== ' ')) return;
  e.preventDefault();
  mark(el.dataset.id, el.dataset.side);
});

document.addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (!b) return;
  if (b.dataset.view) return setState({ view: b.dataset.view });
  const { action, id, side } = b.dataset;
  if (action === 'clear') return setState({ pain: null, sources: [], focus: null, nearby: [] });
  if (action === 'mark') { setState({ query: '' }); $('#search').value = ''; return mark(id, side); }
  if (action === 'show-source') {
    // Switch to a view that draws the source, keep the pain mark, focus the source.
    setState({ view: pickView(id, state.view), focus: { id, side } });
    $('#figure').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
});

$('#search').addEventListener('input', (e) => { state.query = e.target.value; renderSearch(); });

render();

// Not inside an embedding frame (e.g. the claude.ai viewer refuses service workers).
if ('serviceWorker' in navigator && location.protocol.startsWith('http') && window.top === window) {
  navigator.serviceWorker.register('./sw.js').catch(() => {});
}
