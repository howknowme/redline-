// Interaction checks in a real browser. Usage: node scripts/check.mjs [ui] [switch] [fallback] [sizes]
// Needs a running site: URL=http://localhost:4173/ (vite preview) or the dev server. Playwright may be installed globally (NODE_PATH).
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const URL_ = process.env.URL ?? 'http://localhost:4173/'; const groups = process.argv.slice(2); const want = (g) => !groups.length || groups.includes(g);
const models = Object.keys(JSON.parse(readFileSync(new URL('../src/data/models.json', import.meta.url), 'utf8')));
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
let bad = 0; const ok = (n, v, extra = '') => { if (!v) bad++; console.log(v ? 'PASS' : 'FAIL', n, extra); };
async function open(q, o = {}) {
  const c = await b.newContext({ viewport: { width: 1280, height: 720 }, acceptDownloads: true, ...o }); const p = await c.newPage(); p.errs = []; p.setDefaultTimeout(30000);
  p.on('console', (m) => m.type() === 'error' && p.errs.push(m.text().slice(0, 200))); p.on('pageerror', (e) => p.errs.push(String(e).slice(0, 200)));
  await p.goto(URL_ + q); if (!/nogl/.test(q)) await p.waitForSelector('.loader.done', { state: 'attached', timeout: 90000 }); return p;
}
const click = (p, sel) => p.locator(sel).first().evaluate((e) => e.click()); // software GL is too slow for hit-testing under animation
const text = (p, sel) => p.locator(sel).first().innerText();
const to = (p, id) => p.evaluate((i) => { const e = document.getElementById(i); scrollTo(0, e.getBoundingClientRect().top + scrollY + 4); }, id);

if (want('ui')) {
  const p = await open('?debug&lite'); await to(p, 'configure'); await p.waitForTimeout(1500);
  await click(p, '.cfg-p .sw button:nth-child(3), .cfg-p fieldset button:nth-of-type(3)'); await click(p, '.tabs button:nth-child(2)'); await click(p, '.cfg-p .seg button:nth-child(2)'); await click(p, '.cfg-p .lnk:nth-child(1)');
  const saved = await p.evaluate(() => JSON.stringify(Object.values(localStorage))); ok('build saved to localStorage', /mesh/.test(saved));
  await click(p, '.cfg-p .lnk:nth-child(2)'); await p.waitForTimeout(400); const link = await p.evaluate(() => location.href); ok('share link', /car=.*build=.*mesh/.test(link));
  const [d] = await Promise.all([p.waitForEvent('download', { timeout: 40000 }), click(p, '.cfg-p .lnk:nth-child(3)')]); ok('screenshot download', /^veloce-.*\.png$/.test(d.suggestedFilename()), d.suggestedFilename());
  for (const [n, a, z] of [[1, 'Open Doors', 'Close Doors'], [2, 'Open Hood', 'Close Hood'], [3, 'Lights Off', 'Lights On']]) { const s = `.cfg-b button:nth-child(${n})`; const t0 = await text(p, s); await click(p, s); await p.waitForTimeout(150); ok(`toggle ${a}`, t0 === a && (await text(p, s)) === z); }
  await to(p, 'map'); await p.waitForTimeout(600); await p.locator('.filters select').nth(1).selectOption({ index: 1 }); await p.waitForTimeout(200); ok('map filter', (await p.locator('.pt.out').count()) > 0); await click(p, '.filters .lnk'); await click(p, '.pt'); await p.waitForTimeout(300); ok('map side panel', (await p.locator('.card-side dl').count()) === 1);
  await to(p, 'collection'); await click(p, '.ccard:nth-child(1) .acts button:nth-child(2)'); await click(p, '.ccard:nth-child(5) .acts button:nth-child(2)'); await p.waitForTimeout(200); await click(p, '#collection header button'); await p.waitForTimeout(500); ok('compare dialog', await p.locator('dialog.cmp[open] table').count() === 1); await click(p, 'dialog.cmp .x');
  await click(p, '.ccard:nth-child(1) .acts button:nth-child(1)'); ok('favourite stored', /favs/.test(await p.evaluate(() => JSON.stringify(localStorage)))); ok('no console errors', !p.errs.length, p.errs.join(' | ')); await p.context().close();
  const r = await open(new URL(link).search + '&debug&lite'); await to(r, 'configure'); await r.waitForTimeout(800); await click(r, '.tabs button:nth-child(2)'); await r.waitForTimeout(200); ok('share link restores wheels', (await r.locator('.cfg-p .seg button').nth(1).getAttribute('aria-pressed')) === 'true'); await r.context().close();
}
if (want('switch')) {
  const p = await open('?debug&lite'); let heap = [];
  for (const id of [...models.filter((m) => m !== 'porsche-911-gt3-rs'), 'porsche-911-gt3-rs']) {
    const before = await text(p, '.hero-l h1'); await p.evaluate((i) => [...document.querySelectorAll('.hero-r .grid button')].find((e) => e.querySelector('img')?.src.includes(`/${i}.side`)).click(), id);
    await p.waitForFunction((i) => performance.getEntriesByType('resource').some((r) => r.name.includes(`models/${i}.lod1`)), id); await p.waitForTimeout(3500); const after = await text(p, '.hero-l h1'); ok(`switch to ${id}`, before !== after && !p.errs.length, after.replace(/\s+/g, ' ')); heap.push(await p.evaluate(() => Math.round((performance.memory?.usedJSHeapSize ?? 0) / 1e6)));
  }
  console.log('heap MB', heap.join(' ')); ok('no console errors', !p.errs.length, p.errs.join(' | '));
}
if (want('fallback')) {
  const p = await open('?nogl'); await p.waitForTimeout(1500); ok('no-WebGL: page usable', (await p.locator('.hero-l h1').count()) === 1 && (await p.locator('canvas.stage, .stage canvas').count()) === 0); const im = await p.evaluate(() => [...document.images].filter((i) => i.complete && i.src && !i.naturalWidth).map((i) => i.src)); ok('no broken images', !im.length, im.join(' ')); ok('hero render shown', await p.evaluate(() => [...document.images].some((i) => /\.hero\.webp/.test(i.src) && i.naturalWidth > 0)));
  const r = await open('?debug&lite', { reducedMotion: 'reduce' }); await r.waitForTimeout(500); await click(r, '.hero-l .row button:nth-child(2)'); await r.waitForTimeout(800); ok('reduced motion: instant jump', await r.evaluate(() => scrollY > innerHeight)); ok('no console errors', !r.errs.length, r.errs.join(' | '));
  const x = await open('?car=ferrari-sf90-stradale&debug&lite'); ok('car without model falls back', !!(await text(x, '.hero-l h1')) && !x.errs.length, x.errs.join('|'));
}
if (want('sizes')) for (const [w, h] of [[360, 740], [768, 1024], [1920, 1080], [2560, 1080]]) {
  const p = await open('?nogl', { viewport: { width: w, height: h }, hasTouch: w < 900, isMobile: w < 900 }); await p.waitForTimeout(600); const o = await p.evaluate(() => { const W = document.documentElement.clientWidth; const strip = (e) => { for (let q = e.parentElement; q; q = q.parentElement) if (/auto|scroll/.test(getComputedStyle(q).overflowX) && q.scrollWidth > q.clientWidth) return true; return false; }; const out = [...document.querySelectorAll('[data-ui] button, [data-ui] h1, [data-ui] h2')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && !strip(e) && !e.closest('.track, .field, .card-side, dialog') && (r.right > W + 2 || r.left < -2); }).map((e) => e.textContent.slice(0, 30)); return { over: document.documentElement.scrollWidth - W, out }; });
  ok(`${w}x${h}: no horizontal overflow`, o.over <= 1 && !o.out.length, JSON.stringify(o)); await p.context().close();
}
await b.close(); console.log(bad ? `${bad} FAILED` : 'ALL PASS'); process.exit(bad ? 1 : 0);
