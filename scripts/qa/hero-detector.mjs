/** The new Hero's hidden detector view, his nap and his bubbles:   node scripts/qa/hero-detector.mjs <dir for the pictures> [--size 1440x900] [--only top,end,nap,shake] */
import { mkdir } from 'node:fs/promises';
import { join } from 'node:path';
import { args, launch } from './lib.mjs';

const o = args();
const out = process.argv[2];
const [width, height] = (o.size ?? '1440x900').split('x').map(Number);
const only = (o.only ?? 'top,end,nap,shake').split(',');
// (A timeline of GSAP's has a then(): handed to the test, it would be waited for.)
await mkdir(out, { recursive: true });
const { browser } = await launch();
const page = await (await browser.newContext({ viewport: { width, height } })).newPage();
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 300)));
page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/GPU stall|swiftshader/i.test(m.text()) && console.log(m.type(), m.text().slice(0, 200)));
await page.goto(`${o.url}/`);
await page.waitForFunction(() => window.__hero?.looker?.clips?.slip && !document.querySelector('#preloader'), null, { timeout: 90000 });
const shot = (n) => page.screenshot({ path: join(out, `${width}_${n}.png`) });
const word = async () => { for (const k of 'yaseen') await page.keyboard.press(k); };
const state = () => page.evaluate(() => ({ on: window.__hero.detector.on, seen: window.__hero.him.seen, shown: window.__hero.layers.shown, bubble: document.querySelector('.cameo-bubble')?.innerText ?? null }));
const look = async (n) => {
  await word();
  await page.waitForFunction(() => !!window.__hero.detector.tl, null, { timeout: 20000 });
  for (const [k, t] of [['1_scan', 0.62], ['2_seen', 3.2], ['3_out', 6.35]]) {
    await page.evaluate((t) => void window.__hero.detector.tl.pause().time(t), t);
    await page.waitForTimeout(1300);
    await shot(`${n}_${k}`);
    console.log(n, k, JSON.stringify(await state()));
  }
  await page.evaluate(() => void window.__hero.detector.tl.play());
  await page.waitForFunction(() => !window.__hero.detector.on, null, { timeout: 25000 });
  await page.waitForTimeout(500);
  await shot(`${n}_4_after`);
};
if (only.includes('top')) await look('top');
if (only.includes('end')) {
  await page.evaluate(() => { const t = window.__hero.tl.scrollTrigger; window.scrollTo({ top: t.end - 1, behavior: 'instant' }); });
  await page.waitForFunction(() => window.__hero.layers.shown === window.__hero.info.count - 1, null, { timeout: 15000 });
  // He waves first: past that (a software renderer takes its time over it).
  await page.waitForFunction(() => window.__hero.looker.act, null, { timeout: 30000 }).catch(() => console.log('no wave'));
  await page.waitForFunction(() => !window.__hero.looker.act && !window.__hero.looker.asked, null, { timeout: 60000 });
  await look('end');
}
if (only.includes('nap')) {
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
  await page.waitForFunction(() => window.__hero.layers.shown === window.__hero.info.opening, null, { timeout: 15000 });
  await page.waitForTimeout(900);
  await page.evaluate(() => window.__hero.looker.doze(2, performance.now()));
  await page.waitForTimeout(3600);
  await shot('nap_1_asleep');
  await page.evaluate(() => window.__hero.looker.doze(0, performance.now()));
  await page.waitForTimeout(1500);
  await shot('nap_2_awake');
}
if (only.includes('shake')) {
  await page.evaluate(() => { let x = 0; const t0 = performance.now(); Object.defineProperty(window, 'screenX', { get: () => (x = 160 * Math.sin((performance.now() - t0) / 60)) * (performance.now() - t0 < 1500 ? 1 : 0), configurable: true }); });
  await page.waitForTimeout(700);
  await shot('shake_1');
  await page.waitForTimeout(1800);
  await shot('shake_2');
  console.log('shake', JSON.stringify(await state()));
}
await browser.close();
