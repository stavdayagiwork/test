// Engine tests for the compound interest calculator. Usage: node tests/engine.test.js <path-to-html>
const fs = require('fs');
const file = process.argv[2]; if (!file) { console.error('usage: node engine.test.js <html>'); process.exit(2); }
const src = fs.readFileSync(file, 'utf8').split('/*ENGINE-START*/')[1].split('/*ENGINE-END*/')[0];
const E = new Function(src + '; return {simulate, byYear, afterTax, VERSION};')();
let pass = 0, fail = 0;
function ok(name, cond, info){ if (cond) pass++; else { fail++; console.log('FAIL', name, info === undefined ? '' : JSON.stringify(info)); } }
function near(name, a, b, tol){ ok(name, Math.abs(a - b) <= (tol === undefined ? 1e-6 * Math.max(1, Math.abs(b)) : tol), {got:a, want:b}); }
const base = o => Object.assign({initial:0, rate:10, ratePeriod:'annual', duration:10, durUnit:'y', yearType:'360', compFreq:'12', deposits:[], withdrawals:[]}, o);
const dep = o => Object.assign({freq:'1', timing:'begin', value:100, limit:false, from:1, to:1200}, o);
const S = (o, y) => E.simulate(base(o), y || 2026);

// 1. reference values from the original app (screenshots)
let r = S({initial:600000, duration:35, deposits:[dep({value:14500}), dep({value:7000})]});
near('app: ending balance', Math.round(r.end), 90573315, 0);
near('app: total invested', r.invested, 9630000, 0);
ok('app: yearly balances', JSON.stringify(E.byYear(r.rows).slice(0,7).map(y => Math.round(y.end))) === '[931975,1297148,1698837,2140696,2626741,3161390,3749504]');
near('app: effective rate', r.effRate, 0.10);

// 2. closed forms
near('annual compounding, lump sum', S({initial:1000, duration:7}).end, 1000 * Math.pow(1.1, 7));
near('monthly compounding, lump sum', S({initial:1000, compFreq:'1', duration:7}).end, 1000 * Math.pow(1 + 0.1/12, 84));
near('quarterly compounding', S({initial:1000, compFreq:'3', duration:5}).end, 1000 * Math.pow(1.025, 20));
near('semiannual compounding', S({initial:1000, compFreq:'6', duration:5}).end, 1000 * Math.pow(1.05, 10));
near('bimonthly compounding', S({initial:1000, compFreq:'2', duration:5}).end, 1000 * Math.pow(1 + 0.1/6, 30));
near('daily compounding, 360', S({initial:1000, compFreq:'daily', duration:3}).end, 1000 * Math.pow(1 + 0.1/360, 1080));
near('daily compounding, 365', S({initial:1000, compFreq:'daily', yearType:'365', duration:3}).end, 1000 * Math.pow(1 + 0.1/365, 1095));
near('365-day year, annual: one year of interest equals the rate', S({initial:1000, yearType:'365', duration:1}).end, 1100);
near('leap year: a full year still equals the rate', S({initial:1000, yearType:'leap', duration:1}, 2028).end, 1100);
near('monthly rate 1% = 12% nominal', S({initial:1000, rate:1, ratePeriod:'monthly', compFreq:'1', duration:1}).end, 1000 * Math.pow(1.01, 12));
near('quarterly rate', S({initial:1000, rate:2, ratePeriod:'quarterly', compFreq:'3', duration:1}).end, 1000 * Math.pow(1.02, 4));
near('daily rate, 360', S({initial:1000, rate:0.01, ratePeriod:'daily', duration:1}).end, 1000 * 1.036);
near('zero rate', S({initial:1000, rate:0, deposits:[dep({})], duration:2}).end, 1000 + 2400);
// annuity due / ordinary annuity with monthly compounding
const i = 0.1/12, n = 120;
near('monthly deposits at beginning (annuity due)', S({compFreq:'1', deposits:[dep({})]}).end, 100 * (Math.pow(1+i, n) - 1) / i * (1+i));
near('monthly deposits at end (ordinary annuity)', S({compFreq:'1', deposits:[dep({timing:'end'})]}).end, 100 * (Math.pow(1+i, n) - 1) / i);
near('annual deposits at beginning', S({deposits:[dep({freq:'12'})]}).end, 100 * (Math.pow(1.1, 10) - 1) / 0.1 * 1.1);
near('annual deposits at end', S({deposits:[dep({freq:'12', timing:'end'})]}).end, 100 * (Math.pow(1.1, 10) - 1) / 0.1);

// 3. deposit counting and ranges
ok('monthly count', S({deposits:[dep({})]}).totDep === 12000);
ok('quarterly count', S({deposits:[dep({freq:'3'})]}).totDep === 4000);
ok('bimonthly count', S({deposits:[dep({freq:'2'})]}).totDep === 6000);
ok('semiannual count', S({deposits:[dep({freq:'6', timing:'end'})]}).totDep === 2000);
ok('range 13..24 gives 12 deposits', S({deposits:[dep({limit:true, from:13, to:24})]}).totDep === 1200);
ok('range of one month', S({deposits:[dep({limit:true, from:5, to:5})]}).totDep === 100);
ok('inverted range gives none', S({deposits:[dep({limit:true, from:9, to:3})]}).totDep === 0);
ok('range past the end gives none', S({deposits:[dep({limit:true, from:500, to:600})]}).totDep === 0);
ok('zero or negative amounts are ignored', S({deposits:[dep({value:0}), dep({value:-5})]}).totDep === 0);

// 4. duration handling
ok('duration in months', S({durUnit:'m', duration:30}).rows.length === 30);
ok('fractional years', S({duration:2.5}).rows.length === 30);
ok('zero duration', S({initial:500, duration:0}).end === 500 && S({duration:0}).rows.length === 0);
ok('duration is capped at 1200 months', S({duration:500}).rows.length === 1200);
near('partial last period is credited', S({initial:1000, durUnit:'m', duration:18}).end, 1000 * 1.1 * 1.05);

// 5. accounting identities, on a mixed scenario
r = S({initial:5000, compFreq:'3', yearType:'leap', duration:9.25, deposits:[dep({value:700}), dep({freq:'12', timing:'end', value:3000, limit:true, from:13, to:80})],
       withdrawals:[dep({freq:'6', value:900, timing:'end'}), dep({value:50, limit:true, from:40, to:90})]});
near('identity: end = initial + deposits - withdrawals + interest', r.end, 5000 + r.totDep - r.totWd + r.totInt);
ok('rows chain: each start equals previous end', r.rows.every((x, k) => k === 0 ? x.start === 5000 : x.start === r.rows[k-1].end));
ok('row identity', r.rows.every(x => Math.abs(x.start + x.dep - x.wd + x.interest - x.end) < 1e-6));
const ys = E.byYear(r.rows);
near('years: deposits add up', ys.reduce((a, y) => a + y.dep, 0), r.totDep);
near('years: interest adds up', ys.reduce((a, y) => a + y.interest, 0), r.totInt);
ok('years: last partial year present', ys.length === 10 && ys[9].months.length === 3);
ok('no negative balances', r.rows.every(x => x.end >= 0));
ok('all values finite', r.rows.every(x => Object.values(x).every(Number.isFinite)));

// 6. withdrawals larger than the balance are clipped
r = S({initial:1000, rate:0, duration:1, withdrawals:[dep({value:400})]});
ok('clipping: flag set', r.clipped === true);
ok('clipping: balance stops at zero', r.end === 0 && r.totWd === 1000);
ok('no clipping when affordable', S({initial:100000, withdrawals:[dep({value:10})]}).clipped === false);

// 7. linearity: sources simulated separately add up to the whole (no withdrawals)
const A = S({initial:1000, duration:20}), B = S({duration:20, deposits:[dep({value:250})]}), C = S({duration:20, deposits:[dep({freq:'12', timing:'end', value:999})]});
near('linearity of sources', S({initial:1000, duration:20, deposits:[dep({value:250}), dep({freq:'12', timing:'end', value:999})]}).end, A.end + B.end + C.end);

// 8. tax and inflation
const T = (o, opt) => { const p = base(o); return E.afterTax(E.simulate(p, 2026), p, Object.assign({taxOn:false, taxRate:25, inflOn:false, inflRate:2}, opt)); };
r = T({initial:1000}, {});
// --- v1.17.0: a limited flow runs its cycle from the first month of its range
ok('annual deposit limited to months 2..12 fires once, in month 2', S({duration:3, deposits:[dep({freq:'12', limit:true, from:2, to:12})]}).totDep === 100 && S({duration:3, deposits:[dep({freq:'12', limit:true, from:2, to:12})]}).rows[1].dep === 100);
ok('annual end-of-period deposit limited to 13..23 gives none (the period is 12 months long)', S({duration:3, deposits:[dep({freq:'12', timing:'end', limit:true, from:13, to:23})]}).totDep === 0);
ok('annual end-of-period deposit limited to 13..24 fires in month 24', S({duration:3, deposits:[dep({freq:'12', timing:'end', limit:true, from:13, to:24})]}).rows[23].dep === 100);
{ const q = S({duration:3, deposits:[dep({freq:'3', limit:true, from:2, to:13})]}); ok('quarterly from month 2 fires in months 2, 5, 8, 11', q.totDep === 400 && [2, 5, 8, 11].every(m => q.rows[m - 1].dep === 100), q.totDep); }
ok('whole-year ranges are unchanged by the anchoring', S({duration:5, deposits:[dep({freq:'12', limit:true, from:13, to:36})]}).totDep === 200);
// --- a per-day rate is used as entered in a leap year
{ const q = S({initial:1000, rate:0.03, ratePeriod:'daily', compFreq:'daily', yearType:'leap', duration:1, deposits:[]}, 2028); near('daily rate in a 366-day year', q.end, 1000 * Math.pow(1.0003, 366), 1e-9); }
// --- tax: flows at the beginning of the month come before that month's indexation
{ const o = {taxOn:true, taxRate:25, inflOn:true, inflRate:2};
  const a1 = T({initial:1000, rate:10, duration:10, deposits:[]}, o), b1 = T({initial:0, rate:10, duration:10, deposits:[dep({value:1000, limit:true, from:1, to:1})]}, o);
  near('a deposit at the beginning of month 1 is taxed like the same initial sum', b1.taxEnd, a1.taxEnd, 1e-9);
  const c1 = T({initial:1000, rate:12, compFreq:'1', duration:1, deposits:[], withdrawals:[dep({value:500, limit:true, from:1, to:1})]}, {taxOn:true, taxRate:25, inflOn:false, inflRate:0});
  ok('a withdrawal at the very start, before any gain, is not taxed', c1.taxPaid === 0, c1.taxPaid); }
ok('tax off, inflation off: net = real = end', r.net === r.end && r.real === r.end && r.taxEnd === 0);
r = T({initial:1000, deposits:[dep({})]}, {taxOn:true});
near('nominal tax = 25% of gain', r.taxEnd, 0.25 * (r.end - r.invested));
near('net = end - tax', r.net, r.end - r.taxEnd);
r = T({initial:1000}, {inflOn:true});
near('real value deflates by (1+i)^years', r.real, r.end / Math.pow(1.02, 10));
r = T({initial:1000}, {taxOn:true, inflOn:true});
near('tax on real gain: basis indexed', r.taxEnd, 0.25 * (r.end - 1000 * Math.pow(1.02, 10)));
r = T({initial:1000, rate:1}, {taxOn:true, inflOn:true});
ok('no tax when the real gain is negative', r.taxEnd === 0);
r = T({initial:1000, rate:0, duration:1, withdrawals:[dep({value:10})]}, {taxOn:true});
ok('no gain, no tax on withdrawals', r.taxPaid === 0 && r.taxEnd === 0);
r = T({initial:10000, duration:10, withdrawals:[dep({freq:'12', timing:'end', value:500})]}, {taxOn:true});
ok('tax on withdrawals is positive and below 25% of them', r.taxPaid > 0 && r.taxPaid < 0.25 * r.totWd);
near('total tax = 25% of total gain (withdrawn gain + remaining gain)', r.taxPaid + r.taxEnd, 0.25 * (r.end + r.totWd - 10000), 1e-6);
r = T({initial:0, duration:0}, {taxOn:true, inflOn:true});
ok('empty run is finite', [r.net, r.real, r.taxEnd, r.taxPaid].every(Number.isFinite));

// 9. randomised identities
let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const pick = a => a[Math.floor(rnd() * a.length)];
let bad = 0;
for (let k = 0; k < 400; k++){
  const mk = () => dep({freq:pick(['1','2','3','6','12']), timing:pick(['begin','end']), value:Math.round(rnd()*5000), limit:rnd() < .5, from:1+Math.floor(rnd()*200), to:1+Math.floor(rnd()*400)});
  const p = base({initial:Math.round(rnd()*1e5), rate:rnd()*20, ratePeriod:pick(['annual','semi','quarterly','monthly','weekly','daily']), duration:Math.round(rnd()*400), durUnit:'m',
    yearType:pick(['360','365','leap']), compFreq:pick(['1','2','3','6','12','daily']), deposits:[mk(), mk()], withdrawals:rnd() < .6 ? [mk()] : []});
  if (p.ratePeriod !== 'annual') p.rate /= 50;
  const x = E.afterTax(E.simulate(p, 2020 + k % 9), p, {taxOn:true, taxRate:25, inflOn:rnd() < .5, inflRate:3});
  const fin = x.rows.every(q => Object.values(q).every(Number.isFinite)) && [x.end, x.net, x.real, x.effRate].every(Number.isFinite);
  const idn = Math.abs(x.end - (p.initial + x.totDep - x.totWd + x.totInt)) <= 1e-6 * Math.max(1, x.end);
  const sane = x.end >= -1e-9 && x.net <= x.end + 1e-9 && x.taxEnd >= 0 && x.taxPaid >= 0 && x.rows.every(q => q.end >= -1e-9 && q.net <= q.end + 1e-9);
  if (!(fin && idn && sane)) { bad++; if (bad < 4) console.log('FAIL random case', k, {fin, idn, sane}, JSON.stringify(p)); }
}
ok('400 random scenarios keep the identities', bad === 0, {bad});

// a deposit with a rate of its own
{ const two = [dep({value:14500}), dep({value:7000})], A = S({initial:600000, duration:35, deposits:two});
  near('own rate equal to the general rate changes nothing', S({initial:600000, duration:35, deposits:[dep({value:14500, rate:10}), dep({value:7000})]}).end, A.end);
  ok('rate null or empty follows the general rate exactly', S({initial:600000, duration:35, deposits:[dep({value:14500, rate:null}), dep({value:7000, rate:''})]}).end === A.end);
  near('a lone deposit at its own rate equals a run at that general rate', S({rate:10, deposits:[dep({rate:5})]}).end, S({rate:5, deposits:[dep({})]}).end);
  const mix = S({initial:1000, rate:10, duration:20, deposits:[dep({value:300, rate:4}), dep({value:200, rate:7, freq:'12', timing:'end'})]});
  near('mixed rates equal the sum of separate runs', mix.end, S({initial:1000, rate:10, duration:20}).end + S({rate:4, duration:20, deposits:[dep({value:300})]}).end + S({rate:7, duration:20, deposits:[dep({value:200, freq:'12', timing:'end'})]}).end);
  near('mixed rates with daily compounding', S({initial:1000, compFreq:'daily', yearType:'365', deposits:[dep({rate:3})]}).end, S({initial:1000, compFreq:'daily', yearType:'365'}).end + S({rate:3, compFreq:'daily', yearType:'365', deposits:[dep({})]}).end);
  const w = S({initial:5000, rate:10, duration:15, deposits:[dep({value:400, rate:3})], withdrawals:[dep({value:250, timing:'end'})]});
  near('with withdrawals the balance identity holds', w.end, 5000 + w.totDep - w.totWd + w.totInt);
  ok('withdrawals come from all pots in proportion, never below zero', w.rows.every(q => q.end >= -1e-9) && w.end < S({initial:5000, rate:10, duration:15, deposits:[dep({value:400, rate:3})]}).end);
  const c = S({initial:100, duration:2, deposits:[dep({value:10, rate:2})], withdrawals:[dep({value:1e9})]}); ok('an oversized withdrawal empties every pot', c.clipped && Math.abs(c.end) < 1e-6); }

// a deposit or withdrawal switched off
{ const A = S({initial:1000, deposits:[dep({value:50})], withdrawals:[dep({value:20})]});
  ok('an off deposit is left out', S({initial:1000, deposits:[dep({value:50}), dep({value:999, off:true})], withdrawals:[dep({value:20})]}).end === A.end);
  ok('an off withdrawal is left out', S({initial:1000, deposits:[dep({value:50})], withdrawals:[dep({value:20}), dep({value:5, off:true})]}).end === A.end);
  ok('an off deposit with its own rate is left out', S({initial:1000, deposits:[dep({value:50}), dep({value:999, rate:3, off:true})], withdrawals:[dep({value:20})]}).end === A.end);
  ok('off:false counts', S({initial:1000, deposits:[dep({value:50, off:false})], withdrawals:[dep({value:20})]}).end === A.end); }

console.log(E.VERSION + ' engine: ' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
