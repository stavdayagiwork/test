// Detail sheet for the marked region. Maps to a future <DetailSheet> component.
import { CATALOG, EVIDENCE, SOURCES } from '../data/catalog.js';
import { ACTIONS, ACTIONS_SOURCE } from '../data/actions.js';
import { SIDE_HE, sourcesFor, referralsFrom } from '../logic.js';

const esc = (s) => String(s).replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
const badge = (ev) => `<span class="badge ev-${EVIDENCE[ev].level}">${EVIDENCE[ev].he}</span>`;
const sourceLine = (key, page) => {
  const s = SOURCES[key];
  const where = page ? `, עמ׳ ${page}` : '';
  const status = s.status === 'verified' ? '' : ' <span class="pending">(ממתין לאימות)</span>';
  return `<p class="cite">מקור: ${esc(s.he)}${where}${status}</p>`;
};
const exList = (xs) => `<ul>${xs.map((e) => `<li>${esc(e.he)} <span class="en-inline">${esc(e.en)}</span></li>`).join('')}</ul>`;

export function renderSheet(state) {
  if (!state.pain) {
    return `<div class="empty">
      <h2>איפה כואב?</h2>
      <p>הקש על האזור בגוף, או חפש שריר לפי שם. המערכת תציג מקורות אפשריים לכאב, את העצב הרלוונטי ותרגילי מתיחה וחיזוק.</p>
    </div>`;
  }
  const { id, side } = state.pain;
  const c = CATALOG[id];
  const parts = [];

  parts.push(`<header class="sheet-head">
    <div><h2>${esc(c.he)} <small>${SIDE_HE[side]}</small></h2><p class="en">${esc(c.en)}</p></div>
    <button class="ghost" data-action="clear" aria-label="נקה סימון">נקה</button>
  </header>`);

  if (state.nearby.length) {
    parts.push(`<div class="nearby"><span>אולי התכוונת ל:</span>${state.nearby
      .map((n) => `<button class="chip" data-action="mark" data-id="${n.id}" data-side="${n.side}">${esc(CATALOG[n.id].he)}</button>`)
      .join('')}</div>`);
  }

  // Possible sources: the "treat elsewhere" core.
  const sources = sourcesFor(state.pain);
  if (sources.length) {
    parts.push(`<section class="block">
      <h3>מקורות אפשריים לכאב כאן</h3>
      <ul class="sources">${sources.map((s) => `<li>
        <div><b>${esc(CATALOG[s.id].he)}</b> <small>${SIDE_HE[s.side]}</small> ${badge(s.evidence)}</div>
        <button class="primary" data-action="show-source" data-id="${s.id}" data-side="${s.side}">הצג מקור</button>
      </li>`).join('')}</ul>
      ${sourceLine('trp')}
    </section>`);
  } else if (c.kind === 'zone') {
    parts.push(`<section class="block"><h3>מקורות אפשריים</h3><p class="muted">טרם הוזנו נתונים לאזור הזה.</p></section>`);
  }

  if (c.kind === 'muscle') {
    const act = ACTIONS[id];
    parts.push(`<section class="block">
      <h3>עצבוב ${badge(c.evidence)}</h3>
      <p class="nerve">${esc(c.nerve)} · שורשים ${esc(c.roots)}</p>
      ${c.note ? `<p class="note">${esc(c.note)}</p>` : ''}
      ${sourceLine(c.source, c.page)}
    </section>`);

    if (act?.tight) {
      parts.push(`<section class="block">
        <h3>כשהשריר מקוצר באופן כרוני</h3>
        <p>${esc(act.tight)}</p>
        <p class="cite">לפי ${esc(SOURCES[ACTIONS_SOURCE].he)}, עמ׳ ${c.page}. עמדת הספר, לא ממצא מדורג.</p>
      </section>`);
    }

    const out = referralsFrom(id);
    if (out.length) {
      parts.push(`<section class="block">
        <h3>השריר הזה עשוי לשלוח כאב אל ${badge(out[0].evidence)}</h3>
        <p>${out.flatMap((r) => r.zones).map((z) => esc(CATALOG[z].he)).join(', ')}</p>
        ${sourceLine('trp')}
      </section>`);
    }

    parts.push(`<section class="block">
      <h3>תרגילים</h3>
      ${act ? `<div class="actions">
        <div><h4>מתיחה</h4>${exList(act.stretch)}</div>
        <div><h4>חיזוק</h4>${exList(act.strengthen)}</div>
      </div>
      <p class="cite">שמות התרגילים לפי ${esc(SOURCES[ACTIONS_SOURCE].he)}, עמ׳ ${c.page}. הספר לא מציין מינון.</p>`
      : `<p class="muted">טרם הוזנו תרגילים לשריר הזה.</p>`}
    </section>`);
  }
  return parts.join('');
}
