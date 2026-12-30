// Dev helper: node scripts/shot.mjs out-dir "name|section or js|w|h|wait" ...
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright'); // global install: NODE_PATH=$(npm root -g)
const [out, ...jobs] = process.argv.slice(2); const base = process.env.URL ?? 'http://localhost:5199/';
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
let page, size = '';
for (const j of jobs) {
  const [name, js, w_, h_, wait_] = j.split('|'); const w = w_ || '1440', h = h_ || '810', wait = wait_ || '2500';
  if (size !== w + h) { await page?.close(); page = await b.newPage({ viewport: { width: +w, height: +h }, hasTouch: +w < 900, isMobile: +w < 900, deviceScaleFactor: 1 }); size = w + h; page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/GPU stall|swiftshader/i.test(m.text()) && console.log(m.type(), m.text().slice(0, 400))); page.on('pageerror', (e) => console.log('PAGEERR', e.stack?.slice(0, 600)));
    await page.goto(base + (process.env.Q ?? '?debug')); await page.waitForSelector('.loader.done', { state: 'attached', timeout: 90000 }); await page.waitForTimeout(5000); }
  if (js) { const r = await page.evaluate(js); if (r !== undefined && r !== null) console.log(name, JSON.stringify(r)); } await page.waitForTimeout(+wait); await page.screenshot({ path: `${out}/${name}.png`, timeout: 90000 }); console.log('ok', name);
}
await b.close();
