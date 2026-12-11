import { test } from 'node:test';
import assert from 'node:assert/strict';
import { VIEWS } from '../src/geometry/index.js';
import { CATALOG, EVIDENCE, SOURCES } from '../src/data/catalog.js';
import { REFERRALS } from '../src/data/referrals.js';
import { ACTIONS } from '../src/data/actions.js';
import { screenHalf, sourcesFor, viewsFor, pickView, searchRegions } from '../src/logic.js';

const allRegions = Object.values(VIEWS).flatMap((v) => v.regions.map((r) => ({ ...r, view: v.view })));

test('every drawn region exists in the catalog', () => {
  for (const r of allRegions) assert.ok(CATALOG[r.id], `${r.view}: ${r.id} missing from catalog`);
});

test('every catalog entry is drawn in at least one view', () => {
  for (const id of Object.keys(CATALOG)) assert.ok(viewsFor(id).length > 0, `${id} not drawn`);
});

test('no duplicate region instance within a view', () => {
  for (const v of Object.values(VIEWS)) {
    const keys = v.regions.map((r) => `${r.id}:${r.side}`);
    assert.equal(new Set(keys).size, keys.length, `duplicates in ${v.view}`);
  }
});

test('muscles carry innervation, valid evidence and a known source', () => {
  for (const [id, c] of Object.entries(CATALOG)) {
    if (c.kind !== 'muscle') continue;
    assert.ok(c.nerve && c.roots, `${id} lacks nerve/roots`);
    assert.ok(EVIDENCE[c.evidence], `${id} bad evidence`);
    assert.ok(SOURCES[c.source], `${id} bad source`);
  }
});

test('referrals: source is a drawn muscle, zones exist, evidence and source valid', () => {
  for (const r of REFERRALS) {
    assert.equal(CATALOG[r.source]?.kind, 'muscle', `${r.source} is not a muscle`);
    assert.ok(viewsFor(r.source).length, `${r.source} not drawn`);
    for (const z of r.zones) assert.ok(CATALOG[z] && viewsFor(z).length, `zone ${z} missing`);
    assert.ok(EVIDENCE[r.evidence] && SOURCES[r.source_ref]);
    assert.notEqual(r.evidence, 'anatomy', 'referral patterns must not be graded as established anatomy');
  }
});

test('actions only for known muscles', () => {
  for (const id of Object.keys(ACTIONS)) assert.equal(CATALOG[id]?.kind, 'muscle', id);
});

// Side convention: front view shows patient's RIGHT on screen LEFT; back view on screen RIGHT.
test('anatomical side maps to the correct screen half in each view', () => {
  for (const v of Object.values(VIEWS)) {
    for (const r of v.regions) {
      const half = screenHalf(r);
      if (r.side === 'C') { assert.equal(half, 'center', `${v.view} ${r.id} midline`); continue; }
      const expected = v.view === 'front' ? (r.side === 'R' ? 'left' : 'right') : (r.side === 'R' ? 'right' : 'left');
      assert.equal(half, expected, `${v.view} ${r.id}:${r.side} on ${half}`);
    }
  }
});

test('sources keep the side of the pain, midline pain draws from both sides', () => {
  assert.deepEqual(sourcesFor({ id: 'temple', side: 'R' }).map((s) => `${s.id}:${s.side}`), ['trap-upper:R', 'scm:R']);
  const occ = sourcesFor({ id: 'occiput', side: 'C' }).map((s) => `${s.id}:${s.side}`);
  assert.ok(occ.includes('trap-upper:R') && occ.includes('trap-upper:L'));
});

test('cross-view flow: front-shoulder pain points to infraspinatus, which is only on the back', () => {
  const s = sourcesFor({ id: 'deltoid', side: 'R' });
  assert.ok(s.some((x) => x.id === 'infraspinatus' && x.side === 'R'));
  assert.equal(pickView('infraspinatus', 'front'), 'back');
  assert.equal(pickView('trap-upper', 'front'), 'front');
});

test('search matches Hebrew and English', () => {
  assert.ok(searchRegions('טרפזיוס').includes('trap-upper'));
  assert.ok(searchRegions('Deltoid').includes('deltoid'));
  assert.deepEqual(searchRegions('  '), []);
});
