/** The new Hero's stage stays in place while it is scrolled through, to the pixel, also after the window has changed its size:   node scripts/qa/hero-holds.mjs <dir for the pictures> */
import { mkdir } from 'node:fs/promises';
import { join } from 'node:path';
import { args, launch } from './lib.mjs';

const o = args();
const out = process.argv[2];
await mkdir(out, { recursive: true });
const { browser } = await launch();
const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 200)));
await page.goto(`${o.url}/`);
await page.waitForFunction(() => window.__hero?.tl?.scrollTrigger && !document.querySelector('#preloader'), null, { timeout: 45000 });
const walk = async (name, shots) => {
  const long = await page.evaluate(() => document.querySelector('.hl-room').offsetHeight);
  const off = [];
  for (let k = 0; k <= 20; k++) {
    await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), Math.round((long * k) / 20));
    await page.waitForTimeout(shots.includes(k) ? 1100 : 60);
    off.push(await page.evaluate(() => document.querySelector('.hero-stage').getBoundingClientRect().top));
    if (shots.includes(k)) await page.screenshot({ path: join(out, `${name}_${String(k * 5).padStart(3, '0')}.png`) });
  }
  const end = await page.evaluate(() => { const t = window.__hero.tl.scrollTrigger; return { start: t.start, end: t.end, progress: +t.progress.toFixed(3), next: Math.round(document.querySelector('#hero').getBoundingClientRect().bottom) }; });
  console.log(name, 'long', long, 'off by at most', Math.max(...off.map(Math.abs)), 'px', JSON.stringify(end));
};
await walk('1440', [0, 7, 10, 20]);
await page.setViewportSize({ width: 1280, height: 720 });
await page.waitForTimeout(900);
await walk('1280', [10]);
await browser.close();
