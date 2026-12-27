/**
 * The new case study's end, where he shows you on to the next one (
 * dev server): a sheet of moments of it, at the pace the clock below gives.
 *
 *   node scripts/qa/case-end.mjs <out.jpg> [--id athletevision] [--w 1440] [--h 900] [--times 0.3,1.2,2,3,4,5.5]
 */
import sharp from 'sharp';

import { launch } from './lib.mjs';

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const [W, H] = [+arg('w', 1440), +arg('h', 900)];
const times = arg('times', '0.3,1.2,2,3,4,5.5').split(',').map(Number);
const { browser } = await launch({ gpu: false });
const c = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
await c.route(/\/live\/|\/loop-/, (r) => r.abort());
const page = await c.newPage();
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 300)));
await page.goto(`http://localhost:3000/project/${arg('id', 'athletevision')}/`, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__cameos?.caseNext, null, { timeout: 15000 });
// (By hand: his own clock stands still, and is given each moment.)
await page.evaluate(async () => {
  const n = window.__cameos.caseNext;
  n.stop();
  n.play = () => {};
  await Promise.all(['waits', 'next'].map((k) => n.frames.fetch(k)));
  document.querySelector('.pd-next').scrollIntoView({ block: 'center' });
});
await page.waitForTimeout(900);
let t = 0;
const shots = [];
for (const to of times) {
  await page.evaluate(async (steps) => {
    const n = window.__cameos.caseNext;
    for (let k = 0; k < steps; k++) {
      const next = () => (n.script ? n.script.f[n.i]?.n : n.frame?.n) ?? `${n.loop}_000`;
      for (let w = 0; w < 100 && !n.ready(next()); w++) n.ask(), await new Promise((r) => setTimeout(r, 10));
      n.full = 1;
      n.step(1 / 60);
    }
  }, Math.round((to - t) * 60));
  t = to;
  shots.push(await sharp(await page.screenshot()).resize(W / 2).toBuffer());
}
console.log(await page.evaluate(() => { const n = window.__cameos.caseNext; return JSON.stringify({ fits: n.fits, loop: n.loop, frame: n.frame?.n, stalls: n.stalls }); }));
const cols = 3;
await sharp({ create: { width: cols * (W / 2 + 6), height: Math.ceil(shots.length / cols) * (H / 2 + 6), channels: 3, background: '#666' } }).composite(shots.map((input, i) => ({ input, left: (i % cols) * (W / 2 + 6), top: Math.floor(i / cols) * (H / 2 + 6) }))).jpeg({ quality: 86 }).toFile(process.argv[2]);
await browser.close();
