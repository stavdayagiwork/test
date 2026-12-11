// Browser smoke test. Usage: node tests/smoke.cjs  (serves the repo on :4173)
const { spawn } = require('child_process');
const path = require('path');
const { chromium } = require('playwright');

// Tap a point that truly belongs to the region (bbox centre can fall on a neighbour with real anatomy).
async function tap(page, sel) {
  const pt = await page.evaluate((sel) => {
    const el = document.querySelector(sel); if (!el) return null;
    const b = el.getBoundingClientRect();
    for (let i = 1; i < 24; i++) for (let j = 1; j < 24; j++) {
      const x = b.left + b.width * i / 24, y = b.top + b.height * j / 24;
      if (document.elementFromPoint(x, y) === el) return { x, y };
    }
    return null;
  }, sel);
  if (!pt) throw new Error('no tappable point for ' + sel);
  await page.mouse.click(pt.x, pt.y);
}

const ROOT = path.join(__dirname, '..');
const OUT = process.env.SHOTS || path.join(ROOT, 'tests', 'shots');
const PORT = 4173;

(async () => {
  const server = spawn('python3', ['-m', 'http.server', String(PORT)], { cwd: ROOT, stdio: 'ignore' });
  await new Promise((r) => setTimeout(r, 800));
  const browser = await chromium.launch();
  const fails = [];
  const check = (ok, msg) => { console.log(`${ok ? 'PASS' : 'FAIL'} ${msg}`); if (!ok) fails.push(msg); };
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
    await page.goto(`http://localhost:${PORT}/`);
    await page.waitForSelector('#figure .region');
    require('fs').mkdirSync(OUT, { recursive: true });
    await page.screenshot({ path: `${OUT}/1-start.png`, fullPage: true });

    // Mark pain at the patient's right temple (front view).
    await tap(page, '#figure .region[data-id="temple"][data-side="R"]');
    check(await page.isVisible('text=מקורות אפשריים לכאב כאן'), 'sheet lists possible sources for temple');
    check(await page.locator('.region.is-pain[data-id="temple"][data-side="R"]').count() === 1, 'temple R marked as pain');
    check(await page.locator('.region.is-source[data-id="trap-upper"][data-side="R"]').count() === 1, 'trap-upper R highlighted as source');
    await page.screenshot({ path: `${OUT}/2-temple.png`, fullPage: true });

    // Cross-view flow: front-shoulder (deltoid R) -> infraspinatus on the back.
    await tap(page, '#figure .region[data-id="deltoid"][data-side="R"]');
    await page.click('button[data-action="show-source"][data-id="infraspinatus"]');
    check(await page.getAttribute('button[data-view="back"]', 'aria-pressed') === 'true', 'switched to back view');
    check(await page.locator('.region.is-focus[data-id="infraspinatus"][data-side="R"]').count() === 1, 'infraspinatus R focused on back');
    const box = await page.locator('.region[data-id="infraspinatus"][data-side="R"]').boundingBox();
    const fig = await page.locator('svg.figure').boundingBox();
    check(box.x > fig.x + fig.width / 2, 'right-side source is on screen right in back view');
    await page.screenshot({ path: `${OUT}/3-source-back.png`, fullPage: true });

    // Pain region not drawn in the source's view: the pain reference must stay visible.
    await page.click('button[data-view="front"]');
    await tap(page, '#figure .region[data-id="biceps"][data-side="R"]');
    await page.click('button[data-action="show-source"][data-id="infraspinatus"]');
    check(await page.getAttribute('button[data-view="back"]', 'aria-pressed') === 'true', 'biceps -> infraspinatus switches to back');
    check(await page.isVisible('#pain-ref >> text=דו-ראשי'), 'pain reference visible when pain region is not drawn');
    await page.screenshot({ path: `${OUT}/4-pain-ref.png` });
    await page.click('#pain-ref button');
    check(await page.locator('.region.is-pain[data-id="biceps"][data-side="R"]').count() === 1, 'return to pain restores the mark');

    // Search.
    await page.fill('#search', 'deltoid');
    check(await page.locator('#results button').count() === 2, 'search returns both sides');

    // Keyboard access (gluteus medius is drawn on the back only).
    await page.click('button[data-view="back"]');
    await page.focus('#figure .region[data-id="gluteus-medius"][data-side="L"]');
    await page.keyboard.press('Enter');
    check(await page.isVisible('text=Superior gluteal'), 'keyboard Enter marks a region');
    check(await page.evaluate(() => document.activeElement?.dataset?.id) === 'gluteus-medius', 'keyboard focus kept after re-render');

    check(errors.length === 0, `no console errors ${errors.join(' | ')}`);
  } finally {
    await browser.close();
    server.kill();
  }
  process.exit(fails.length ? 1 : 0);
})();
