// Browser tests for the calculator page. Usage: node tests/ui.test.js <path-to-html> [path-to-xlsx.full.min.js]
// Needs Playwright. The Excel library is served from the optional local copy; without it the Excel checks are skipped.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const file = path.resolve(process.argv[2]); const xlsxLib = process.argv[3];
let pass = 0, fail = 0; const ok = (n, c, info) => { if (c) pass++; else { fail++; console.log('FAIL', n, info === undefined ? '' : JSON.stringify(info)); } };
(async () => {
  const b = await chromium.launch(); const errors = [];
  const open = async (w, init) => {
    const ctx = await b.newContext({ viewport: { width: w || 412, height: 900 }, acceptDownloads: true });
    if (init) await ctx.addInitScript(init);
    const p = await ctx.newPage(); p.on('pageerror', e => errors.push(e.message));
    await p.route('**/xlsx.full.min.js', r => xlsxLib ? r.fulfill({ body: fs.readFileSync(xlsxLib), contentType: 'text/javascript' }) : r.abort());
    await p.goto('file://' + file); await p.waitForTimeout(300); return p;
  };
  const T = (p, id) => p.textContent('#' + id); const clean = s => s.replace(/[\u2066\u2069]/g, '');
  // every visible number on the page must be a real number
  const badText = p => p.evaluate(() => { const t = document.querySelector('main').innerText; const m = t.match(/NaN|undefined|Infinity|∞|null|\[object/g); return m ? m.join(',') : ''; });
  const sideScroll = p => p.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1);

  let p = await open();
  ok('default result matches the original app', clean(await T(p, 'rEnd')) === '₪90,573,315');
  ok('no sideways page scroll at 412px', !(await sideScroll(p)));

  // --- hostile and extreme inputs
  const cases = [['initial', ''], ['initial', 'abc'], ['initial', '-500'], ['initial', '1e9'], ['initial', '999999999999999999'], ['rate', ''], ['rate', '0'], ['rate', '-3'], ['rate', '5000'], ['rate', '1,5'],
    ['duration', ''], ['duration', '0'], ['duration', '0.4'], ['duration', '-2'], ['duration', '5000'], ['duration', '35'], ['taxRate', '900'], ['inflRate', '-4'], ['inflRate', 'x']];
  await p.check('#taxOn'); await p.check('#inflOn'); await p.check('#incomeMode');
  for (const [id, v] of cases) { await p.fill('#' + id, v); const bt = await badText(p); ok('input ' + id + '=' + JSON.stringify(v) + ' keeps the page sane', bt === '', bt); }
  for (const cf of ['1', '12', '6', '3', '2', 'daily']) for (const yt of ['360', '365', 'leap']) for (const rp of ['annual', 'weekly', 'daily']) {
    await p.selectOption('#compFreq', cf); await p.selectOption('#yearType', yt); await p.selectOption('#ratePeriod', rp);
    await p.fill('#rate', rp === 'annual' ? '10' : '0.05'); const bt = await badText(p); if (bt) ok('combo ' + [cf, yt, rp], false, bt);
  }
  pass++;
  await p.selectOption('#ratePeriod', 'annual'); await p.selectOption('#compFreq', '1'); await p.fill('#rate', '5000'); await p.fill('#duration', '100');
  ok('astronomic results stay inside the page', !(await sideScroll(p)) && (await badText(p)) === '', clean(await T(p, 'rEnd')));
  await p.selectOption('#durUnit', 'm'); await p.fill('#duration', '7'); ok('duration in months, short', (await badText(p)) === '');
  for (const v of ['m', 'y']) { await p.click('[data-cv="' + v + '"]'); await p.click('[data-tv="' + v + '"]'); ok('view ' + v + ' with 7 months', (await badText(p)) === ''); }
  await p.fill('#duration', '0'); ok('zero duration: chart and table survive', (await badText(p)) === '' && (await p.$$eval('#chart path', l => l.length)) > 0);
  await p.click('#reset'); ok('reset restores the default result', clean(await T(p, 'rEnd')) === '₪90,573,315');

  // --- thousands separators while typing
  await p.fill('#initial', ''); await p.type('#initial', '600000');
  ok('separators appear while typing', (await p.inputValue('#initial')) === '600,000' && clean(await T(p, 'rEnd')) === '₪90,573,315');
  await p.press('#initial', 'Home'); await p.press('#initial', 'ArrowRight'); await p.type('#initial', '5');
  ok('typing in the middle keeps the caret in place', (await p.inputValue('#initial')) === '6,500,000' && (await p.$eval('#initial', e => e.selectionStart)) === 3);
  await p.press('#initial', 'Backspace'); ok('deleting re-groups', (await p.inputValue('#initial')) === '600,000');
  await p.fill('#deposits-0-value', ''); await p.type('#deposits-0-value', '1234567.5'); ok('amount fields in rows and decimals', (await p.inputValue('#deposits-0-value')) === '1,234,567.5');
  await p.fill('#rate', '12345'); ok('non-amount fields are not grouped', (await p.inputValue('#rate')) === '12345');
  await p.click('#reset');
  // --- chart zoom
  const ticks = () => p.$$eval('#chart text[text-anchor=middle]', l => l.slice(0, -1).map(t => +t.textContent));
  const yTop = () => p.$$eval('#chart text[text-anchor=end]', l => l[l.length - 1].textContent);
  const top1 = await yTop(); await p.click('#zIn'); await p.click('#zIn');
  let tk = await ticks();
  ok('zoom x4 shows a quarter of the period around the middle', (await T(p, 'zLvl')) === '×4' && tk[0] >= 13 && tk[tk.length - 1] <= 22 && !(await p.$eval('#zPan', e => e.hidden)), tk);
  ok('y axis rescales to the visible part', (await yTop()) !== top1);
  await p.$eval('#zPan', e => { e.value = 0; e.dispatchEvent(new Event('input', { bubbles: true })); }); tk = await ticks();
  ok('panning to the start', tk[0] === 0 && tk[tk.length - 1] <= 9, tk);
  await p.$eval('#zPan', e => { e.value = 1000; e.dispatchEvent(new Event('input', { bubbles: true })); }); tk = await ticks();
  ok('panning to the end', tk[tk.length - 1] >= 34 && tk[0] >= 26, tk);
  const cb = await p.locator('#chart').boundingBox(); await p.mouse.move(cb.x + 70, cb.y + 100);
  const tt = await p.textContent('#tip b'); ok('readout reads from the visible window', /2[6-9]/.test(tt), tt);
  const tb1 = await p.locator('#tip').boundingBox(); await p.mouse.move(cb.x + cb.width - 30, cb.y + 60); const tb2 = await p.locator('#tip').boundingBox();
  ok('readout stays fixed above the chart while the pointer moves', tb1.x === tb2.x && tb1.y === tb2.y && tb1.height === tb2.height && tb2.y + tb2.height <= cb.y + 1, [tb1, tb2, cb.y]);
  await p.mouse.move(5, 5); ok('readout falls back to the end of the shown range', /35/.test(await p.textContent('#tip b')));
  for (let k = 0; k < 6; k++) if (!(await p.$eval('#zIn', e => e.disabled))) await p.click('#zIn');
  ok('zoom stops at a sensible maximum', (await p.$eval('#zIn', e => e.disabled)) && (await badText(p)) === '' && (await p.$$eval('#chart path', l => l.length)) >= 3, await T(p, 'zLvl'));
  await p.click('[data-cv="m"]'); ok('changing the chart view resets the zoom', (await T(p, 'zLvl')) === '×1');
  await p.click('#zIn'); await p.fill('#duration', '1'); ok('zoom is clamped when the period shrinks', (await badText(p)) === '' && (await p.$$eval('#chart path', l => l.length)) >= 3);
  await p.click('#zReset'); ok('reset zoom', (await T(p, 'zLvl')) === '×1' && (await p.$eval('#zPan', e => e.hidden)));
  await p.click('#reset'); await p.click('[data-cv="y"]');
  // --- readout: each label sits exactly above its amount
  const edges = () => p.$$eval('#tip .rd-c', l => l.map(c => { const k = c.querySelector('.k').getBoundingClientRect(), v = c.querySelector('.num').getBoundingClientRect(); return document.documentElement.dir === 'rtl' ? Math.abs(k.right - v.right) : Math.abs(k.left - v.left); }));
  ok('readout labels line up with their amounts (Hebrew)', (await edges()).every(d => d < 1), await edges());
  await p.click('#langBtn'); ok('readout labels line up with their amounts (English)', (await edges()).every(d => d < 1), await edges()); await p.click('#langBtn');
  // --- age option
  ok('age is hidden by default', !/גיל \d/.test(await p.innerText('#tbody')) && !/גיל/.test(await p.textContent('#tip b')));
  await p.fill('#age', '40'); await p.check('#ageOn');
  ok('age in the table: end of year 1 is 41, year 35 is 75', /שנה 1 · גיל 41/.test(await p.innerText('#tbody tr:first-child')) && /שנה 35 · גיל 75/.test(await p.innerText('#tbody tr:last-child')));
  ok('age in the chart readout and on the axis', /שנה 35 · גיל 75/.test(await p.textContent('#tip b')) && (await p.$$eval('#chart text.age', l => l.map(x => x.textContent).join())).startsWith('40,'));
  await p.click('[data-tv="m"]'); ok('age in the monthly table: month 11 is still 40, month 12 is 41', / 11 · גיל 40/.test(await p.innerText('#tbody tr:nth-child(11)')) && / 12 · גיל 41/.test(await p.innerText('#tbody tr:nth-child(12)')));
  await p.click('[data-tv="y"]'); await p.check('#deposits-0-limit'); await p.fill('#deposits-0-from', '61'); await p.fill('#deposits-0-to', '240');
  const bub = async () => { const g = async sel => { const h = await p.$eval('#deps ' + sel, e => e.hidden ? null : e.textContent + '@' + Math.round(e.getBoundingClientRect().left + e.getBoundingClientRect().width / 2)); return h; }; return [await g('.rb.a'), await g('.rb.b')]; };
  let bu = await bub();
  ok('age bubbles on the bar: start of month 61 is 45, end of month 240 is 60', /גיל 45@/.test(bu[0]) && /גיל 60@/.test(bu[1]), bu);
  const thumbX = (v, max, bb) => bb.x + bb.width - 12 - (v - 1) / (max - 1) * (bb.width - 24);   // right-to-left bar
  const rb = await p.locator('#deposits-0-fromR').boundingBox();
  ok('bubbles sit over their handles', Math.abs(+bu[0].split('@')[1] - thumbX(61, 420, rb)) < 3 && Math.abs(+bu[1].split('@')[1] - thumbX(240, 420, rb)) < 3, [bu, thumbX(61, 420, rb), thumbX(240, 420, rb)]);
  await p.fill('#deposits-0-to', '70'); bu = await bub(); ok('close handles share one bubble', /גיל 45@/.test(bu[0]) && bu[1] === null, bu);
  await p.fill('#age', '50'); bu = await bub(); ok('bubbles follow a change of age', /גיל 55@/.test(bu[0]), bu);
  await p.uncheck('#ageOn'); bu = await bub(); ok('bubbles hide when the age option is off', bu[0] === null && bu[1] === null); await p.check('#ageOn');
  await p.click('#addWd'); await p.check('#withdrawals-0-limit'); ok('withdrawals get bubbles too', (await p.$$eval('#wds .rb:not([hidden])', l => l.length)) >= 1 && !(await sideScroll(p)));
  await p.fill('#age', 'abc'); ok('bad age input keeps the page sane', (await badText(p)) === '');
  await p.click('#reset');
  // --- range bar
  await p.check('#deposits-0-limit');
  await p.fill('#deposits-0-from', '50'); await p.fill('#deposits-0-to', '10');
  const dur = await p.textContent('.rdur'), endInv = clean(await T(p, 'rDep'));
  ok('inverted range: no deposits counted and the caption does not claim a period', endInv === '₪2,940,000' && !/1 |חודש אחד/.test(dur.replace(/.*:/, '')), { dur, endInv });
  await p.fill('#deposits-0-from', '1'); await p.fill('#deposits-0-to', '420');
  await p.fill('#duration', '40');
  ok('a full-period range follows a longer duration', clean(await T(p, 'rDep')) === '₪' + (21500 * 480).toLocaleString('en-US'), await T(p, 'rDep'));
  await p.fill('#duration', '10'); ok('range bar max follows a shorter duration', (await p.getAttribute('#deposits-0-toR', 'max')) === '120' && (await badText(p)) === '');
  ok('bar ends are labelled, start on the side of the first month', /1$/.test(await p.textContent('.rs')) && /120$/.test(await p.textContent('.re'))
    && await p.evaluate(() => { const f = document.querySelector('#deposits-0-fromR'); f.value = 1; const r = document.querySelector('.rs').getBoundingClientRect(), e = document.querySelector('.re').getBoundingClientRect(); return document.documentElement.dir === 'rtl' ? r.left > e.left : r.left < e.left; }));
  await p.click('#deps [data-res="y"]'); ok('year resolution: bar max in years', (await p.getAttribute('#deposits-0-toR', 'max')) === '10');
  await p.fill('#deposits-0-to', '99'); ok('typed year beyond the end is clamped', clean(await T(p, 'rDep')) === '₪' + (21500 * 120).toLocaleString('en-US'));
  await p.click('#reset');

  // --- flows: add, remove, names with markup, withdrawals bigger than the balance
  await p.click('#addDep'); await p.fill('#deposits-2-name', '<img src=x onerror=window.__xss=1>"\'&');
  await p.click('#addWd'); await p.fill('#withdrawals-0-name', '</td><script>window.__xss=1</script>'); await p.fill('#withdrawals-0-value', '99999999999');
  await p.click('#langBtn'); await p.click('#langBtn');
  ok('names with markup are shown as text, not run', !(await p.evaluate(() => window.__xss)) && (await p.inputValue('#deposits-2-name')).startsWith('<img'));
  ok('oversized withdrawal is clipped and warned', !(await p.$eval('#warn', e => e.hidden)) && (await badText(p)) === '');
  for (let k = 0; k < 3; k++) await p.click('#deps [data-act="del"]');
  ok('all deposits removed: page still sane', (await p.$$eval('#deps .flow', l => l.length)) === 0 && (await badText(p)) === '');
  await p.click('#reset');

  // --- language round trip and layout at phone widths
  await p.click('tr.yr'); await p.click('#langBtn');
  const heLeft = await p.evaluate(() => { const o = []; const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n; while ((n = tw.nextNode())) if (/[א-ת]/.test(n.nodeValue) && n.parentElement.tagName !== 'SCRIPT' && n.parentElement.id !== 'langBtn') o.push(n.nodeValue.trim()); return o; });
  ok('English mode leaves no Hebrew text', heLeft.length === 0, heLeft);
  ok('English mode: left to right', (await p.getAttribute('html', 'dir')) === 'ltr' && !(await sideScroll(p)));
  await p.click('#langBtn'); ok('back to Hebrew, same result', clean(await T(p, 'rEnd')) === '₪90,573,315' && (await T(p, 'h-in')) === 'נתונים');
  for (const w of [320, 360]) { const q = await open(w); await q.check('#taxOn'); await q.check('#inflOn'); await q.check('#incomeMode'); await q.check('#deposits-0-limit'); ok('no sideways page scroll at ' + w + 'px', !(await sideScroll(q))); await q.close(); }

  // --- deposits and withdrawals sections are told apart by tint
  const bg = id => p.$eval(id, e => getComputedStyle(e).backgroundColor);
  ok('deposits, withdrawals and other sections have three different backgrounds', new Set([await bg('#sec-dep'), await bg('#sec-wd'), await bg('#sec-in')]).size === 3, [await bg('#sec-dep'), await bg('#sec-wd'), await bg('#sec-in')]);
  // --- the whole header strip of a section folds it
  { const col = id => p.$eval(id, e => e.classList.contains('collapsed'));
    const strip = async id => { await p.locator(id + ' .sechead').first().scrollIntoViewIfNeeded(); const bb = await p.locator(id + ' .sechead').first().boundingBox(); await p.mouse.click(bb.x + bb.width / 2, bb.y + bb.height / 2); };
    await strip('#sec-in'); ok('a click on the empty part of the header strip collapses the section', await col('#sec-in'));
    await strip('#sec-in'); ok('a second click on the strip opens it', !(await col('#sec-in')));
    await strip('#sec-res'); ok('works on a section whose header is only a title', await col('#sec-res')); await strip('#sec-res');
    const n = (await p.$$('#deps .flow')).length; await p.click('#addDep');
    ok('a button inside the strip does its own job and does not fold', (await p.$$('#deps .flow')).length === n + 1 && !(await col('#sec-dep')));
    await p.click('#deps .flow >> nth=' + n + ' >> [data-act=del]');
    await p.click('#sec-in [data-mv="1"]'); ok('the move arrows do not fold', !(await col('#sec-in'))); await p.click('#sec-in [data-mv="-1"]');
    ok('no side scroll after the header change', !(await sideScroll(p))); }
  // --- each deposit / withdrawal card folds on its own
  { const before = clean(await T(p, 'rEnd')); const h0 = await p.$eval('#deps .flow', e => e.getBoundingClientRect().height);
    await p.click('#deps .flow >> nth=0 >> .ft');
    const h1 = await p.$eval('#deps .flow', e => e.getBoundingClientRect().height);
    ok('a deposit card folds to one short row', h1 < 50 && h1 < h0 / 2, [h0, h1]);
    ok('the folded card shows its amount and frequency', /14,500/.test(await p.innerText('#deps .flow >> nth=0')) && /חודשית/.test(await p.innerText('#deps .flow >> nth=0')));
    ok('only that card folds, and the result does not change', (await p.$$('#deps .flow.min')).length === 1 && clean(await T(p, 'rEnd')) === before);
    ok('no side scroll with a folded card', !(await sideScroll(p)));
    await p.reload(); await p.waitForTimeout(300); ok('the folded card stays folded after reopening', (await p.$$('#deps .flow.min')).length === 1);
    await p.click('#deps .flow >> nth=0 >> .ft'); ok('a second click opens the card', (await p.$$('#deps .flow.min')).length === 0 && await p.isVisible('#deposits-0-value'));
    await p.check('#deposits-0-limit'); await p.click('#deps .flow >> nth=0 >> .ft');
    ok('a folded card with a month range shows only its title row', (await p.$eval('#deps .flow', e => e.getBoundingClientRect().height)) < 50 && !(await p.isVisible('#deps .flow >> nth=0 >> .seg')));
    await p.click('#deps .flow >> nth=0 >> .ft'); await p.uncheck('#deposits-0-limit');
    await p.click('#addWd'); await p.click('#wds .ft'); ok('withdrawal cards fold too', (await p.$$('#wds .flow.min')).length === 1); await p.click('#wds [data-act=del]'); }
  // --- text size
  { const fsz = () => p.$eval('#initial', e => e.getBoundingClientRect().height); const h100 = await fsz();
    ok('text size starts at 100%', (await T(p, 'fsLvl')) === '100%');
    await p.click('#fsUp'); await p.click('#fsUp'); const h130 = await fsz();
    ok('A+ twice gives 130% and larger fields', (await T(p, 'fsLvl')) === '130%' && h130 > h100 * 1.25, [h100, h130]);
    ok('no side scroll at 130%', !(await sideScroll(p)));
    const cb = await p.locator('#chart').boundingBox(); await p.locator('#chart').scrollIntoViewIfNeeded(); const cb2 = await p.locator('#chart').boundingBox();
    await p.mouse.move(cb2.x + cb2.width - 4, cb2.y + cb2.height / 2); ok('chart pointer still maps to the right point when scaled', /שנה 35/.test(await p.textContent('#tip b')), await p.textContent('#tip b'));
    await p.mouse.move(cb2.x + cb2.width * 0.55, cb2.y + cb2.height / 2); const mid = +(await p.textContent('#tip b')).replace(/[^\d.]/g, ''); ok('the middle of the scaled chart is a middle year', mid > 12 && mid < 24, mid);
    await p.reload(); await p.waitForTimeout(300); ok('text size is remembered', (await T(p, 'fsLvl')) === '130%');
    await p.click('#fsUp'); ok('150% is the top step', (await T(p, 'fsLvl')) === '150%' && await p.isDisabled('#fsUp') && !(await sideScroll(p)));
    for (let i = 0; i < 4; i++) await p.click('#fsDown'); ok('85% is the bottom step', (await T(p, 'fsLvl')) === '85%' && await p.isDisabled('#fsDown') && !(await sideScroll(p)));
    await p.click('#fsUp'); ok('back to 100% restores the original size', Math.abs((await fsz()) - h100) < 0.5); }
  // --- compact layout
  ok('explanations are folded by default', (await p.$$eval('.opt .note', l => l.filter(n => !n.hidden).length)) === 0);
  await p.click('#sec-in button.info >> nth=0'); ok('the i button opens its explanation', (await p.$$eval('.opt .note', l => l.filter(n => !n.hidden).length)) === 1); await p.click('#sec-in button.info >> nth=0');
  { const vp = p.viewportSize(); await p.setViewportSize({width: 360, height: 800});
    const cols = await p.$eval('#sec-in .grid', g => getComputedStyle(g).gridTemplateColumns.split(' ').length);
    ok('two fields per row on a 360px phone', cols === 2, cols);
    const hIn = await p.$eval('#sec-in', e => e.getBoundingClientRect().height); ok('the inputs section fits in one phone screen', hIn < 520, hIn);
    await p.setViewportSize({width: 1300, height: 900});
    const xs = await p.$$eval('main>section', l => [...new Set(l.map(e => Math.round(e.getBoundingClientRect().left)))]);
    ok('sections sit in two columns on a wide screen', xs.length >= 2, xs); ok('no side scroll on a wide screen', !(await sideScroll(p)));
    await p.setViewportSize(vp); }
  // --- sections
  await p.click('#sec-in .ttl h2'); ok('a click on the section title collapses it', await p.$eval('#sec-in', e => e.classList.contains('collapsed')));
  await p.click('#sec-in .ttl h2'); ok('a second click on the title opens it again', !(await p.$eval('#sec-in', e => e.classList.contains('collapsed'))));
  await p.click('#colAll');
  ok('collapse all: every header still visible', await p.$$eval('main>section', l => l.every(s => s.querySelector('h2').offsetHeight > 0 && s.offsetHeight < 90)));
  await p.click('#expAll'); ok('expand all', (await p.$$eval('section.collapsed', l => l.length)) === 0 && (await p.$eval('#chart', e => e.clientWidth)) > 200);
  const before = await p.$$eval('main>section', l => l.map(s => s.id).join());
  await p.click('#sec-tb [data-mv="-1"]'); await p.click('#sec-tb [data-mv="1"]');
  ok('move up then down returns to the same order', before === await p.$$eval('main>section', l => l.map(s => s.id).join()));

  // --- saved configurations and broken stored data
  await p.fill('#initial', '123456'); await p.fill('#cfgName', 'A'); await p.click('#cfgSave'); await p.click('#reset');
  await p.selectOption('#cfgList', 'A'); await p.click('#cfgLoad'); ok('saved configuration loads back', (await p.inputValue('#initial')) === '123,456');
  const bad = path.join(require('os').tmpdir(), 'bad-cfg.json');
  for (const [n, body] of [['not json', '{oops'], ['wrong shape', '{"configs":5}'], ['empty', '{"configs":{}}'], ['array', '[1,2]']]) {
    fs.writeFileSync(bad, body); await p.setInputFiles('#cfgImport', bad); await p.waitForTimeout(150);
    ok('import rejects ' + n, /תקין|valid/.test(await T(p, 'cfgMsg')), await T(p, 'cfgMsg'));
  }
  fs.writeFileSync(bad, JSON.stringify({ configs: { evil: { initial: 'x', rate: {}, duration: 1e9, deposits: [null, { value: -5, freq: '7', from: 'a' }, 'str'], withdrawals: 'no', compFreq: 'weird' }, '__proto__': { initial: 1 } } }));
  await p.setInputFiles('#cfgImport', bad); await p.waitForTimeout(150); await p.selectOption('#cfgList', 'evil'); await p.click('#cfgLoad');
  ok('a damaged configuration is repaired on load', (await badText(p)) === '' && errors.length === 0, errors);
  await p.close();
  for (const [n, v] of [['garbage', '"{{{"'], ['wrong types', JSON.stringify(JSON.stringify({ initial: 'q', deposits: 5, withdrawals: null, duration: 'z', compFreq: 9 }))], ['old version without new fields', JSON.stringify(JSON.stringify({ initial: 1000, rate: 5, duration: 2, durUnit: 'y', deposits: [{ freq: '1', timing: 'begin', value: 100 }] }))]]) {
    const q = await open(412, 'try{localStorage.setItem("compound-calc-state-v1",' + v + ');localStorage.setItem("compound-calc-layout-v1","[[");localStorage.setItem("compound-calc-prefs-v1","7")}catch(e){}');
    ok('stored state: ' + n + ' does not break the page', (await badText(q)) === '' && (await q.$$eval('#chart path', l => l.length)) > 0, await q.$eval('main', m => m.innerText.slice(0, 80)));
    await q.close();
  }

  // --- Excel
  if (xlsxLib) {
    p = await open(); await p.check('#taxOn'); await p.click('#addWd');
    const [d] = await Promise.all([p.waitForEvent('download'), p.click('#xlsx')]); const out = path.join(require('os').tmpdir(), 'calc-test.xlsx'); await d.saveAs(out);
    const X = require(path.resolve(xlsxLib)); const wb = X.read(fs.readFileSync(out));
    ok('Excel: four sheets', wb.SheetNames.length === 4, wb.SheetNames);
    const rows = X.utils.sheet_to_json(wb.Sheets[wb.SheetNames[2]], { header: 1 });
    ok('Excel: one row per year and numeric cells', rows.length === 36 && typeof rows[35][5] === 'number' && rows.every(r => r.every(c => c === c)));
    await p.close();
  } else console.log('Excel checks skipped (no local library given)');

  // --- account storage: a fake of the host's private store, kept apart from the page's own browser storage
  const fake = `window.claude = { use: async n => n === 'user' ? { id: async () => 'u1' } : n === 'db' ? { doc: path => ({
      get: async () => { const v = localStorage.getItem('__fake:' + path); return { exists: v !== null, data: () => JSON.parse(v), metadata: { fromCache: false } }; },
      set: async d => { window.__sets = (window.__sets || 0) + 1; localStorage.setItem('__fake:' + path, JSON.stringify(d)); } }) } : null };`;
  const forget = pg => pg.evaluate(() => { for (const k of Object.keys(localStorage)) if (!k.startsWith('__fake:')) localStorage.setItem(k, ''); });   // the browser lost its own copy
  p = await open(412, fake); await p.waitForTimeout(300);
  ok('account storage: status shown, nothing written on load', /נשמר בחשבון/.test(await T(p, 'syncMsg')) && !(await p.evaluate(() => window.__sets)));
  await p.fill('#initial', '123456'); await p.fill('#age', '44'); await p.check('#ageOn'); await p.click('#addWd'); await p.click('#sec-wd .ttl h2'); await p.selectOption('#skin', 'plum');
  await p.fill('#cfgName', 'תרחיש א'); await p.click('#cfgSave'); await p.waitForTimeout(1800);
  ok('account storage: changes are written, in few writes', (await p.evaluate(() => window.__sets)) >= 1 && (await p.evaluate(() => window.__sets)) <= 3, await p.evaluate(() => window.__sets));
  await forget(p); await p.reload(); await p.waitForTimeout(500);
  ok('account storage: inputs come back after the browser storage is lost', (await p.inputValue('#initial')) === '123,456' && (await p.inputValue('#age')) === '44' && await p.isChecked('#ageOn') && (await p.$$('#wds .flow')).length === 1);
  ok('account storage: layout, colour style and saved configurations come back', await p.$eval('#sec-wd', e => e.classList.contains('collapsed')) && (await p.getAttribute('html', 'data-skin')) === 'plum' && /תרחיש א/.test(await p.innerText('#cfgList')));
  ok('account storage: loading does not write back', !(await p.evaluate(() => window.__sets)) && (await badText(p)) === '');
  await p.evaluate(() => localStorage.setItem('__fake:data/users/u1/calc', JSON.stringify({ state: '{"initial":"x","deposits":7,"__proto__":{"a":1}}', configs: '[1]', layout: '{"order":[5,"nope"]}', prefs: '"zz"' })));
  await p.reload(); await p.waitForTimeout(500); ok('account storage: a damaged stored document does not break the page', (await badText(p)) === '' && (await p.$$('main>section')).length >= 7);
  await p.close();
  p = await open(412, `window.claude = { use: async n => n === 'user' ? { id: async () => 'u1' } : n === 'db' ? { doc: () => ({ get: async () => { throw new Error('offline'); }, set: async () => { throw new Error('offline'); } }) } : null };`);
  await p.fill('#initial', '5000'); ok('account storage: a failing store falls back to the browser and the page keeps working', /בדפדפן/.test(await T(p, 'syncMsg')) && clean(await T(p, 'rEnd')).startsWith('₪'));
  await p.close();

  // --- v1.17.0 fixes found by the review
  p = await open();
  ok('tax and real-value tiles are hidden while the options are off', !(await p.isVisible('#tTax')) && !(await p.isVisible('#tNet')) && !(await p.isVisible('#tReal')));
  await p.check('#taxOn'); ok('tax tiles appear with the option', await p.isVisible('#tTax') && await p.isVisible('#tNet') && !(await p.isVisible('#tReal'))); await p.uncheck('#taxOn');
  await p.fill('#rate', '2,5'); ok('a decimal comma in the rate is read as 2.5', (await T(p, 'rEff')) === '2.500%', await T(p, 'rEff'));
  await p.fill('#rate', '10'); await p.fill('#taxRate', '900'); await p.locator('#taxRate').blur(); ok('a clamped value is written back to the field', (await p.inputValue('#taxRate')) === '100'); await p.fill('#taxRate', '25');
  await p.fill('#initial', '1234'); await p.locator('#initial').blur(); await p.locator('#initial').focus(); await p.evaluate(() => document.getElementById('initial').setSelectionRange(1, 1));
  await p.keyboard.press('Delete'); ok('Delete steps over the thousands separator', (await p.inputValue('#initial')) === '134', await p.inputValue('#initial'));
  await p.fill('#initial', '\u0661\u0662\u0663\u0664'); ok('Arabic-Indic digits are accepted', (await p.inputValue('#initial')) === '1,234', await p.inputValue('#initial'));
  // caret at the start of a number
  await p.fill('#duration', '60'); { const bb = await p.locator('#duration').boundingBox(); await p.mouse.click(bb.x + 6, bb.y + bb.height / 2); }
  ok('a tap that lands before the number moves the caret to its end', (await p.$eval('#duration', e => e.selectionStart)) === 2);
  await p.keyboard.press('Backspace'); ok('Backspace then deletes the last digit', (await p.inputValue('#duration')) === '6');
  await p.fill('#duration', '60'); await p.locator('#duration').focus(); await p.keyboard.press('Home'); await p.keyboard.press('Backspace');
  ok('Backspace with the caret at the very start deletes the first digit', (await p.inputValue('#duration')) === '0', await p.inputValue('#duration'));
  await p.fill('#initial', '600000'); await p.locator('#initial').focus(); await p.keyboard.press('Home'); await p.keyboard.press('Backspace'); await p.keyboard.press('Backspace');
  ok('the same in an amount field with separators', (await p.inputValue('#initial')) === '0,000', await p.inputValue('#initial'));
  await p.fill('#deposits-0-name', 'abc'); await p.locator('#deposits-0-name').focus(); await p.keyboard.press('Home'); await p.keyboard.press('Backspace'); ok('name fields keep the normal behaviour', (await p.inputValue('#deposits-0-name')) === 'abc');
  await p.fill('#deposits-0-name', ''); await p.fill('#duration', '35');
  // one definition of "total invested", also with withdrawals larger than the balance
  await p.fill('#initial', '600000'); await p.click('#addWd'); await p.fill('#withdrawals-0-value', '100000'); await p.waitForTimeout(100);
  const tipTxt = clean(await p.innerText('#tip'));
  ok('chart readout: total invested equals the results tile and is not negative', tipTxt.includes(clean(await T(p, 'rInv'))) && !/-/.test(tipTxt.replace(/ - /g, ' ')), tipTxt);
  ok('source table total uses the same invested figure', clean(await p.innerText('#srcBody tr:last-child')).includes(clean(await T(p, 'rInv'))));
  // undo for remove and for reset; reset leaves the folding alone
  await p.click('#wds [data-act=del]'); ok('removing a card offers undo', await p.isVisible('#undo') && (await p.$$('#wds .flow')).length === 0);
  await p.click('#undoBtn'); ok('undo brings the card back with its amount', (await p.$$('#wds .flow')).length === 1 && (await p.inputValue('#withdrawals-0-value')) === '100,000' && !(await p.isVisible('#undo')));
  await p.click('#sec-wd .ttl h2'); await p.fill('#initial', '5'); await p.click('#reset');
  ok('reset restores the defaults and keeps the folding', clean(await T(p, 'rEnd')) === '₪90,573,315' && await p.$eval('#sec-wd', e => e.classList.contains('collapsed')));
  await p.click('#sec-wd .ttl h2'); ok('one click opens the folded section after a reset', !(await p.$eval('#sec-wd', e => e.classList.contains('collapsed'))));
  await p.click('#undoBtn'); ok('undo after reset restores the inputs', (await p.inputValue('#initial')) === '5' && (await p.$$('#wds .flow')).length === 1);
  // range number fields show what is stored
  await p.click('#reset'); await p.check('#deposits-0-limit'); await p.fill('#deposits-0-to', '10'); await p.fill('#deposits-0-from', '50');
  ok('an inverted range keeps the typed end value in its field', (await p.inputValue('#deposits-0-to')) === '10' && /ריק/.test(await p.innerText('#deps .flow >> nth=0')));
  await p.fill('#deposits-0-from', '1'); await p.fill('#deposits-0-to', '999'); await p.locator('#deposits-0-to').blur(); ok('an end past the period is shown as the last month after leaving the field', (await p.inputValue('#deposits-0-to')) === '420', await p.inputValue('#deposits-0-to'));
  // configurations: reserved names
  await p.fill('#cfgName', '__proto__'); await p.click('#cfgSave'); ok('a reserved configuration name is refused with a message', /אינו זמין/.test(await T(p, 'cfgMsg')));
  await p.fill('#cfgName', 'toString'); await p.click('#cfgSave'); ok('an ordinary-looking name is saved as new', /נשמר/.test(await T(p, 'cfgMsg')), await T(p, 'cfgMsg'));
  await p.close();
  if (xlsxLib) {
    p = await open(); const X = require(path.resolve(xlsxLib)); const os = require('os');
    const grab = async () => { const [d] = await Promise.all([p.waitForEvent('download'), p.click('#xlsx')]); const out = path.join(os.tmpdir(), 'calc-test2.xlsx'); await d.saveAs(out); const wb = X.read(fs.readFileSync(out)); return n => X.utils.sheet_to_json(wb.Sheets[wb.SheetNames[n]], { header: 1 }); };
    let sh = await grab(); ok('Excel: no tax or real-value columns while the options are off', sh(2)[0].length === 9, sh(2)[0].length);
    ok('Excel: the source sheet ends with a total row', sh(1)[sh(1).length - 1][3] === 9630000, sh(1)[sh(1).length - 1]);
    await p.check('#taxOn'); await p.check('#inflOn'); await p.fill('#duration', '2.5'); sh = await grab();
    ok('Excel: tax and real-value columns with the options on', sh(2)[0].length === 12, sh(2)[0].length);
    ok('Excel: a partial last year is labelled', /6/.test(String(sh(2)[3][0])) && sh(2).length === 4, sh(2)[3][0]);
    await p.close();
  }
  // --- v1.18.0 fixes from the review
  { const c2 = await b.newContext({ viewport: { width: 360, height: 740 }, hasTouch: true }); const q = await c2.newPage(); q.on('pageerror', e => errors.push(e.message));
    await q.route('**/xlsx.full.min.js', r => r.abort()); await q.goto('file://' + file); await q.waitForTimeout(300);
    const tipH = () => q.$eval('#tip', e => Math.round(e.getBoundingClientRect().height)); const h0 = await tipH();
    await q.locator('#chart').scrollIntoViewIfNeeded(); const cb = await q.locator('#chart').boundingBox(); await q.touchscreen.tap(cb.x + cb.width * 0.5, cb.y + cb.height / 2); await q.waitForTimeout(100);
    ok('a tapped chart point stays selected after the finger lifts', /נקודה נבחרת/.test(await q.innerText('#tip')) && !/שנה 35/.test(await q.textContent('#tip b')), await q.innerText('#tip'));
    ok('the readout keeps its height when a point is picked', (await tipH()) === h0, [h0, await tipH()]);
    await q.click('#zIn'); ok('zooming clears the picked point', !/נקודה נבחרת/.test(await q.innerText('#tip')));
    await q.click('[data-tv="m"]'); const box = await q.locator('#sec-tb .tbl').boundingBox();
    ok('the monthly table scrolls inside its own box', box.height <= 740 * 0.7 + 2 && (await q.evaluate(() => document.documentElement.scrollHeight)) < 6000, box.height);
    await q.$eval('#sec-tb .tbl', e => { e.scrollTop = 4000; }); await q.waitForTimeout(100);
    const thTop = await q.$eval('#sec-tb th:nth-child(2)', e => e.getBoundingClientRect().top), boxTop = (await q.locator('#sec-tb .tbl').boundingBox()).y;
    ok('the table header stays in view while scrolling', Math.abs(thTop - boxTop) < 3, [thTop, boxTop]);
    await q.$eval('#sec-tb .tbl', e => { e.scrollLeft = document.dir === 'rtl' ? -300 : 300; }); await q.waitForTimeout(100);
    const cell = await q.locator('#tbody tr:nth-child(200) td:nth-child(2)').boundingBox(), bx2 = await q.locator('#sec-tb .tbl').boundingBox();
    ok('the period column stays visible when scrolling sideways', cell.x >= bx2.x - 1 && cell.x + cell.width <= bx2.x + bx2.width + 1, [cell, bx2]);
    await q.click('[data-tv="y"]'); await q.locator('#tbody tr.yr >> nth=0').scrollIntoViewIfNeeded(); await q.click('#tbody tr.yr >> nth=0 >> .togb'); const cu = await q.locator('.cumIn').boundingBox(), bx3 = await q.locator('#sec-tb .tbl').boundingBox();
    ok('the cumulative line of an opened year fits the visible width', cu.width <= bx3.width + 1 && cu.x >= bx3.x - 1, [cu.width, bx3.width]);
    const sizes = await q.$$eval('.ttl button', l => l.map(e => { const r = e.getBoundingClientRect(); return Math.min(r.width, r.height); }).filter(v => v > 0));
    ok('header buttons are at least 34px', sizes.every(v => v >= 33.5), Math.min(...sizes));
    await q.fill('#deposits-0-name', 'שם ארוך מאוד מאוד מאוד מאוד של הפקדה חודשית'); await q.click('#deps .ft >> nth=0');
    ok('a folded card with a long name still shows the amount', await q.$eval('#deps .flow .fa', e => { const r = e.getBoundingClientRect(), pr = e.closest('.ft').getBoundingClientRect(); return r.width > 60 && r.left >= pr.left - 1 && r.right <= pr.right + 1; }));
    ok('no side scroll on the phone after all that', !(await q.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1)));
    await c2.close(); }
  p = await open(1100);
  await p.locator('#tbody tr.yr >> nth=0 >> .togb').focus(); await p.keyboard.press('Enter');
  ok('a year row opens from the keyboard and keeps focus', (await p.$$('#tbody tr.sub')).length === 12 && await p.evaluate(() => document.activeElement.classList.contains('togb')));
  await p.locator('#deposits-0-limit').focus(); await p.keyboard.press('Space'); ok('focus stays on the range checkbox after ticking it', await p.evaluate(() => document.activeElement.id === 'deposits-0-limit') && await p.isChecked('#deposits-0-limit'));
  await p.locator('#deps [data-res=y] >> nth=0').focus(); await p.keyboard.press('Enter'); ok('focus stays on the years/months switch', await p.evaluate(() => document.activeElement.dataset.res === 'y'));
  { const bb = await p.locator('#sec-ch .seg').first().boundingBox(); const col0 = await p.$eval('#sec-ch', e => e.classList.contains('collapsed')); await p.mouse.click(bb.x + bb.width / 2, bb.y + 1);
    ok('a click on the edge of the view switch does not fold the section', (await p.$eval('#sec-ch', e => e.classList.contains('collapsed'))) === col0); }
  await p.fill('#duration', '1'); await p.selectOption('#durUnit', 'm'); ok('a one-month run is titled by its month', /חודש 1/.test(await p.textContent('#tip b')), await p.textContent('#tip b'));
  ok('the collapse-all button is spelled correctly', (await T(p, 'colAll')) === 'כווץ הכל');
  await p.close();
  // --- the save status never moves anything, at any width, text size or language
  for (const w of [320, 360, 412, 800, 1300]) {
    p = await open(w); const snap = () => p.$$eval('header h1, .tools > *, main > section', l => l.map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(Math.round).join(':'); }).join());
    let same = true;
    for (const pre of [null, 'fsUp', 'langBtn']) { if (pre) await p.click('#' + pre);
      await p.evaluate(() => cloudSet('local')); const base = await snap();
      for (const st of ['load', 'busy', 'ok', 'err']) { await p.evaluate(x => cloudSet(x), st); if ((await snap()) !== base) same = false; } }
    ok('save status text does not move the page at ' + w + 'px', same); await p.close();
  }
  // --- years are the default unit of the range
  p = await open(1100); await p.check('#deposits-0-limit');
  ok('a range opens in years by default', (await p.getAttribute('#deps [data-res=y] >> nth=0', 'aria-pressed')) === 'true' && /משנה מספר/.test(await p.innerText('#deps .flow >> nth=0')));
  await p.click('#addWd'); await p.check('#withdrawals-0-limit'); ok('also in a new withdrawal', (await p.getAttribute('#wds [data-res=y]', 'aria-pressed')) === 'true');
  await p.evaluate(() => { const s = JSON.parse(localStorage.getItem('compound-calc-state-v1')); delete s.deposits[0].res; s.deposits[0].limit = true; s.deposits[0].from = 3; s.deposits[0].to = 20; localStorage.setItem('compound-calc-state-v1', JSON.stringify(s)); });
  await p.reload(); await p.waitForTimeout(300);
  ok('an older saved range that is not whole years stays in months', (await p.getAttribute('#deps [data-res=m] >> nth=0', 'aria-pressed')) === 'true' && (await p.inputValue('#deposits-0-from')) === '3');
  await p.close();
  // --- API
  p = await open(1100); const C = (f, ...a) => p.evaluate(([f, a]) => { try { return { v: calc.run({ cmd: f, args: a }) }; } catch (e) { return { err: e.message }; } }, [f, a]);
  ok('api: no API section on screen, and the version matches', (await p.$('#sec-api')) === null && (await p.$('#apiIn')) === null && (await C('version')).v === await T(p, 'verTop'));
  ok('api: result() equals the screen', Math.round((await C('result')).v.final) === 90573315);
  { const r = await C('simulate', { rate: 5 }); ok('api: simulate does not touch the screen', r.v.summary.final < 40e6 && (await p.inputValue('#rate')) === '10' && /90,573,315/.test(await T(p, 'rEnd')), r.v && r.v.summary.final); }
  await C('set', { rate: 7, duration: 20 }); ok('api: set changes the inputs and the result', (await p.inputValue('#rate')) === '7' && (await p.inputValue('#duration')) === '20' && Math.round((await C('result')).v.final) === Math.round(await p.evaluate(() => result.end)));
  ok('api: an unknown name is refused, nothing changes', /unknown name ratee/.test((await C('set', { ratee: 3 })).err) && (await p.inputValue('#rate')) === '7');
  ok('api: values are clamped like typed ones', (await C('set', { taxRate: 500 })).v.taxRate === 100);
  { const i = (await C('addDeposit', { name: 'bonus', value: 5000, freq: '12', from: 13, to: 60 })).v; const g = (await C('get')).v.deposits[i];
    ok('api: addDeposit adds a card with a range', i === 2 && g.limit === true && g.from === 13 && g.to === 60 && (await p.$$('#deps .flow')).length === 3, g); }
  ok('api: updateFlow and removeFlow', (await C('updateFlow', 'deposits', 2, { value: 6000 })).v.value === 6000 && (await C('removeFlow', 'deposits', 2)).v === 2 && /no item at index 9/.test((await C('removeFlow', 'deposits', 9)).err));
  { const r = (await C('rows', 'y')).v, m = (await C('rows', 'm')).v; ok('api: rows by year and by month', r.length === 20 && m.length === 240 && Math.abs(r[19].end - m[239].end) < 1e-6 && r[0].year === 1 && m[0].month === 1, [r.length, m.length]); }
  { const r = (await C('sweep', 'rate', [4, 6, 8])).v; ok('api: sweep gives one result per value, rising with the rate', r.length === 3 && r[0].final < r[1].final && r[1].final < r[2].final && r[2].value === 8 && (await p.inputValue('#rate')) === '7'); }
  { const r = (await C('solve', { key: 'rate', target: 20e6 })).v; ok('api: solve finds the rate for a target balance', r.found && Math.abs(r.reached - 20e6) < 5 && r.value > 0 && r.value < 100, r);
    ok('api: solve reports an unreachable target', (await C('solve', { key: 'rate', target: 1, max: 5 })).v.found === false); }
  ok('api: configurations', (await C('configs.save', 'api-a')).v.overwritten === false && (await C('configs.list')).v.includes('api-a') && (await C('set', { rate: 1 })).v.rate === 1 && (await C('configs.load', 'api-a')).v.rate === 7 && !(await C('configs.remove', 'api-a')).v.includes('api-a'));
  { const u = (await C('ui.set', { lang: 'en', textSize: 1.15, collapsed: { 'sec-wd': true }, chartView: 'm' })).v;
    ok('api: ui.set changes language, text size, folding and chart view', u.lang === 'en' && u.textSize === 1.15 && u.collapsed['sec-wd'] === true && u.chartView === 'm' && (await p.getAttribute('html', 'lang')) === 'en' && await p.$eval('#sec-wd', e => e.classList.contains('collapsed')));
    ok('api: ui.set refuses a wrong value', /lang must be/.test((await C('ui.set', { lang: 'fr' })).err)); await C('ui.set', { lang: 'he', textSize: 1, collapsed: { 'sec-wd': false }, chartView: 'y' }); }
  ok('api: change events', await p.evaluate(() => { let n = 0, last; const off = calc.on('change', s => { n++; last = s; }); calc.set({ rate: 3 }); off(); calc.set({ rate: 4 }); return n === 1 && last.final > 0; }));
  ok('api: run refuses unknown and internal commands', /unknown command/.test((await C('_add')).err) && /unknown command/.test((await C('constructor')).err) && /unknown command/.test((await C('configs.nope')).err));
  await C('reset'); ok('api: reset returns to the defaults', Math.round((await C('result')).v.final) === 90573315);
  await p.close();
  // --- several amounts in one card
  p = await open(1100); const fin = async () => Math.round(await p.evaluate(() => result.end));
  await p.click('#deps .flow >> nth=0 >> .padd'); ok('another amount: the first row holds the old amount, focus on the new one', (await p.inputValue('#deposits-0-part0')) === '14,500' && await p.evaluate(() => document.activeElement.id === 'deposits-0-part1') && (await fin()) === 90573315);
  await p.fill('#deposits-0-part0', '10000'); await p.fill('#deposits-0-part1', '4500'); await p.fill('#deposits-0-note1', 'של עדן');
  ok('amounts add up to the same result, under the same terms', (await T(p, 'deposits-0-value')) === '₪14,500' && (await fin()) === 90573315 && (await p.evaluate(() => state.deposits[0].value)) === 14500);
  await p.fill('#deposits-0-part1', '5500'); ok('a changed amount changes the total live and keeps focus', (await T(p, 'deposits-0-value')) === '₪15,500' && await p.evaluate(() => document.activeElement.id === 'deposits-0-part1') && (await fin()) > 90573315);
  await p.reload(); await p.waitForTimeout(300); ok('amounts and notes survive a reload', (await p.inputValue('#deposits-0-note1')) === 'של עדן' && (await p.inputValue('#deposits-0-part1')) === '5,500');
  await p.click('#deps .flow >> nth=0 >> .ft'); ok('a folded card shows the total', /15,500/.test(await p.innerText('#deps .flow >> nth=0')) && !(await p.isVisible('#deposits-0-part0'))); await p.click('#deps .flow >> nth=0 >> .ft');
  await p.click('#deps .flow >> nth=0 >> .pdel >> nth=1'); ok('removing down to one amount without a note brings the plain field back', (await p.inputValue('#deposits-0-value')) === '10,000' && (await p.$('#deposits-0-part0')) === null);
  await p.click('#addWd'); await p.click('#wds .padd'); await p.fill('#withdrawals-0-part1', '250'); ok('works for withdrawals too', (await p.evaluate(() => state.withdrawals[0].value)) === 1250);
  ok('api: parts set the value', (await p.evaluate(() => { const i = calc.addDeposit({ parts: [{ value: 100, note: 'a' }, { value: 250 }] }); return calc.get().deposits[i].value; })) === 350);
  ok('no side scroll at 320 with several amounts', await (async () => { await p.setViewportSize({ width: 320, height: 700 }); await p.waitForTimeout(150); return !(await p.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1)); })());
  await p.close();
  // --- a deposit's own rate
  p = await open(1100); const fin2 = async () => Math.round(await p.evaluate(() => result.end));
  ok('a deposit shows the general rate until it is changed', (await p.inputValue('#deposits-0-rate')) === '10' && /לפי הנתונים/.test(await p.innerText('#deps .flow >> nth=0')) && (await fin2()) === 90573315);
  await p.fill('#rate', '8'); ok('it follows a change of the general rate', (await p.inputValue('#deposits-0-rate')) === '8' && (await p.inputValue('#deposits-1-rate')) === '8');
  const all8 = await fin2(); await p.fill('#deposits-0-rate', '5'); const mixed = await fin2();
  ok('a rate set in the deposit lowers only that deposit', mixed < all8 && /נקבעה כאן/.test(await p.innerText('#deps .flow >> nth=0')) && (await p.evaluate(() => state.deposits[0].rate)) === 5 && (await p.evaluate(() => state.deposits[1].rate)) === null);
  await p.fill('#rate', '10'); ok('a deposit with its own rate no longer follows the general one', (await p.inputValue('#deposits-0-rate')) === '5' && (await p.inputValue('#deposits-1-rate')) === '10');
  ok('the result equals the sum of separate runs', Math.abs((await fin2()) - Math.round(await p.evaluate(() => { const a = calc.simulate({ deposits: [{ value: 7000 }] }).summary.final, b = calc.simulate({ initial: 0, rate: 5, deposits: [{ value: 14500 }] }).summary.final; return a + b; }))) <= 1);
  await p.reload(); await p.waitForTimeout(300); ok('the own rate survives a reload', (await p.inputValue('#deposits-0-rate')) === '5');
  await p.click('#deps .flow >> nth=0 >> .ft'); ok('a folded card shows its own rate', /5%/.test(await p.innerText('#deps .flow >> nth=0'))); await p.click('#deps .flow >> nth=0 >> .ft');
  await p.fill('#deposits-0-rate', ''); await p.locator('#rate').focus(); ok('emptying the field returns to the general rate', (await p.inputValue('#deposits-0-rate')) === '10' && (await p.evaluate(() => state.deposits[0].rate)) === null && (await fin2()) === 90573315);
  await p.fill('#deposits-0-rate', '6'); await p.fill('#deposits-0-rate', '10'); await p.locator('#duration').focus();
  ok('typing the general rate in the deposit links it back', (await p.evaluate(() => state.deposits[0].rate)) === null && /לפי הנתונים/.test(await p.innerText('#deps .flow >> nth=0')));
  await p.fill('#rate', '9'); ok('and it follows the general rate again', (await p.inputValue('#deposits-0-rate')) === '9'); await p.fill('#rate', '10');
  await p.click('#addWd'); ok('withdrawals have no rate field', (await p.$('#withdrawals-0-rate')) === null);
  ok('api: rate on a deposit', (await p.evaluate(() => { const i = calc.addDeposit({ value: 100, rate: 3 }); return calc.get().deposits[i].rate; })) === 3);
  await p.close();
  // --- switching a deposit or withdrawal off
  p = await open(1100); const fin3 = async () => Math.round(await p.evaluate(() => result.end));
  ok('cards are counted by default', await p.isChecked('#deposits-0-on') && await p.isChecked('#deposits-1-on') && (await fin3()) === 90573315);
  await p.uncheck('#deposits-1-on'); const one = await fin3();
  ok('an unticked deposit is left out, the numbers stay in the card', one === Math.round(await p.evaluate(() => calc.simulate({ deposits: [{ value: 14500 }] }).summary.final)) && (await p.inputValue('#deposits-1-value')) === '7,000' && await p.$eval('#deps .flow >> nth=1', e => e.classList.contains('off')) && await p.isVisible('#deps .flow >> nth=1 >> .offtag'));
  ok('the totals follow', /6,090,000/.test(await T(p, 'rDep')) && /לא בחישוב/.test(await T(p, 'srcBody')));
  await p.reload(); await p.waitForTimeout(300); ok('the off state survives a reload', !(await p.isChecked('#deposits-1-on')) && (await fin3()) === one);
  await p.click('#deps .flow >> nth=1 >> .ft'); ok('a folded card keeps its checkbox', await p.isVisible('#deposits-1-on')); await p.check('#deposits-1-on');
  ok('ticking it again restores the result', (await fin3()) === 90573315 && !(await p.$eval('#deps .flow >> nth=1', e => e.classList.contains('off'))));
  await p.click('#addWd'); const withWd = await fin3(); await p.uncheck('#withdrawals-0-on'); ok('the same for a withdrawal', withWd < 90573315 && (await fin3()) === 90573315 && /₪0/.test(await T(p, 'rWd')));
  ok('api: off', (await p.evaluate(() => { calc.updateFlow('deposits', 0, { off: true }); return calc.get().deposits[0].off; })) === true && !(await p.isChecked('#deposits-0-on')));
  ok('no side scroll at 320 with the checkbox', await (async () => { await p.setViewportSize({ width: 320, height: 700 }); await p.waitForTimeout(150); return !(await p.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1)); })());
  await p.close();
  // account storage races
  const slow = (ms, extra) => `window.claude = { use: async n => n === 'user' ? { id: async () => 'u1' } : n === 'db' ? { doc: path => ({
      get: async () => { await new Promise(r => setTimeout(r, ${ms})); const v = localStorage.getItem('__fake:' + path); return { exists: v !== null, data: () => JSON.parse(v), metadata: { fromCache: false } }; },
      set: async d => { window.__sets = (window.__sets || 0) + 1; ${extra || ''} localStorage.setItem('__fake:' + path, JSON.stringify(d)); } }) } : null };`;
  const docKey = '__fake:data/users/u1/calc';
  const seed = `localStorage.setItem('${docKey}', JSON.stringify({ v: 1, at: 1000, state: JSON.stringify({ initial: 777777, rate: 10, duration: 35 }), configs: JSON.stringify({ important: { initial: 42 } }), layout: '{"order":[],"collapsed":{}}', prefs: '{"lang":"he","skin":""}' }));`;
  p = await open(412, slow(900) + `if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1'); ${seed} }`);
  ok('account storage: shows loading while the stored data are on their way', /טוען/.test(await T(p, 'syncMsg')));
  const barPos = () => p.$$eval('.tools > *:not(#syncMsg), #sec-in', l => l.map(e => { const r = e.getBoundingClientRect(); return Math.round(r.left) + ':' + Math.round(r.top + scrollY); }).join());
  const posLoading = await barPos();
  await p.click('[data-tv="m"]'); await p.click('#sec-wd .ttl h2'); await p.waitForTimeout(2600);
  ok('the toolbar and the sections do not move when the save status text changes', !/טוען/.test(await T(p, 'syncMsg')) && (await barPos()) === posLoading);
  ok('account storage: a click during loading does not wipe the stored data', (await p.inputValue('#initial')) === '777,777' && /important/.test(await p.innerText('#cfgList')));
  ok('account storage: the stored document still holds the data', /777777/.test(await p.evaluate(k => localStorage.getItem(k), docKey)) && /important/.test(await p.evaluate(k => localStorage.getItem(k), docKey)));
  // a newer local edit survives a quick reload
  await p.fill('#initial', '111111'); await p.waitForTimeout(1700); await p.fill('#initial', '222222'); await p.waitForTimeout(150); await p.reload(); await p.waitForTimeout(1500);
  ok('account storage: an edit made just before a reload is kept', (await p.inputValue('#initial')) === '222,222', await p.inputValue('#initial'));
  await p.waitForTimeout(1500); ok('account storage: and it reaches the account', /222222/.test(await p.evaluate(k => localStorage.getItem(k), docKey)));
  await p.close();
  // configurations from both sides are merged (a fresh page, seeded before any script runs, so the check does not depend on timing)
  p = await open(412, slow(200) + `if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded', '1');
    localStorage.setItem('${docKey}', JSON.stringify({ v: 1, at: Date.now() + 60000, state: JSON.stringify({ initial: 5, rate: 10, duration: 35 }), configs: JSON.stringify({ remote: { initial: 9 } }), layout: '{"order":[],"collapsed":{}}', prefs: '{"lang":"he","skin":""}' }));
    localStorage.setItem('compound-calc-configs-v1', JSON.stringify({ localOnly: { initial: 3 } })); }`);
  await p.waitForTimeout(900); const lst = await p.innerText('#cfgList');
  ok('account storage: saved configurations from both sides are kept', /remote/.test(lst) && /localOnly/.test(lst), lst);
  await p.close();
  // a failed write is retried
  p = await open(412, slow(0, `if (window.__sets === 1) throw new Error('offline');`)); await p.waitForTimeout(200);
  await p.fill('#initial', '4321'); await p.waitForTimeout(1600); ok('account storage: a failed write is reported', /נכשלה/.test(await T(p, 'syncMsg')), await T(p, 'syncMsg'));
  await p.waitForTimeout(3400); ok('account storage: and retried without another edit', (await p.evaluate(() => window.__sets)) === 2 && /נשמר בחשבון/.test(await T(p, 'syncMsg')), await T(p, 'syncMsg'));
  await p.close();

  ok('no script errors during the whole run', errors.length === 0, errors.slice(0, 5));
  await b.close(); console.log('ui: ' + pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);
})().catch(e => { console.log('TEST CRASH', e.message.split('\n')[0]); process.exit(1); });
