/**
 * The finished look of a case study before all of it is rendered: the real page
 * at one picture of an act, with that picture's finished version (lay_case.py)
 * laid where the clay one is. The live jar, the hall and the name are the page's.
 *
 *   node scripts/qa/case-look.mjs <laid dir> <out dir> <set:picture[:project]> ... [--w 1440] [--h 900] [--dpr 1.5]      e.g. lift:200:athletevision lost:232:atendance
 */
import { mkdir, readFile } from 'node:fs/promises';

import { launch } from './lib.mjs';

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const [laid, out, ...rest] = process.argv.slice(2);
const todo = rest.filter((a) => /^\w+:\d+/.test(a)).map((a) => a.split(':'));
const info = JSON.parse(await readFile(`${laid}/case_box.json`, 'utf8'));
await mkdir(out, { recursive: true });
const { browser } = await launch({ gpu: true });
const c = await browser.newContext({ viewport: { width: +arg('w', 1440), height: +arg('h', 900) }, deviceScaleFactor: +arg('dpr', 1.5) });
for (const [set, nr, id = 'athletevision'] of todo) {
  const page = await c.newPage();
  page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 200)));
  page.on('crash', () => { console.log('CRASH', set, nr); process.exit(1); });
  if (set === 'next') await page.route(/\/live\/|\/loop-/, (r) => r.abort()); // (the page's end: no jar in it)
  await page.goto(`http://localhost:3000/project/${id}/`, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction((end) => (end ? window.__cameos?.caseNext : window.__cameos?.caseJar?.slot && document.querySelector('.is-3d-live')), set === 'next', { timeout: 60000, polling: 100 });
  const pic = async (k) => { try { return `data:image/png;base64,${(await readFile(`${laid}/${k}/${set}_${nr.padStart(4, '0')}.png`)).toString('base64')}`; } catch { return null; } };
  const [him, over] = [await pic('him'), await pic('over')];
  if (set === 'next') await page.evaluate(() => document.querySelector('.pd-next').scrollIntoView({ block: 'end', behavior: 'instant' }));
  const at = await page.evaluate(async ({ set, n, him, over, down }) => {
    const a = set === 'next' ? window.__cameos.caseNext : window.__cameos.caseJar;
    const end = set === 'next';
    if (!end) window.__three.hold(true), window.__three.setQuality(0);
    else a.stop(), (a.play = () => {});
    await Promise.all([...new Set([a.shows ?? 'waits', set])].map((k) => a.frames.fetch(k)));
    if (set === 'lift') [...document.querySelectorAll('button')].find((q) => q.textContent.includes('Lift the glass')).click();
    const name = `${set}_${String(n - 1).padStart(3, '0')}`;
    for (let i = 0; i < 900 && a.frame?.n !== name; i++) {
      const next = () => (a.script ? a.script.f[Math.min(a.i, a.script.f.length - 1)]?.n : a.frame?.n) ?? `${a.loop}_000`;
      for (let w = 0; w < 200 && !a.ready(next()); w++) a.ask?.(), await new Promise((r) => setTimeout(r, 5));
      if (end) (a.full = 1), a.step(1 / 30);
      else window.__three.step(1, 1 / 30);
    }
    a.layers.forEach(({ root }, i) => {
      const src = i ? over : him;
      const box = a.view.box;
      root.style.overflow = 'visible';
      [...root.children].forEach((q) => (q.style.visibility = 'hidden'));
      if (!src) return;
      const img = new Image();
      img.src = src;
      const tall = root.getBoundingClientRect().height;
      img.style.cssText = `position:absolute;left:0;top:0;width:100%;height:${tall * down}px;max-width:none`;
      root.append(img);
    });
    document.querySelector('.cr-shade')?.classList.remove('is-clay');
    await new Promise((r) => setTimeout(r, 400));
    return [a.frame?.n, a.layers.length];
  }, { set, n: +nr, him, over, down: 1 + info.down / (info.box[{ lost: 'lost', next: 'arrow' }[set] ?? 'jar'][3] - info.box[{ lost: 'lost', next: 'arrow' }[set] ?? 'jar'][1] - info.down) });
  // (The page grows as its pictures come: there again.)
  if (set === 'next') for (let i = 0; i < 4; i++) await page.evaluate(() => document.querySelector('.pd-next').scrollIntoView({ block: 'center', behavior: 'instant' })), await page.waitForTimeout(350);
  await page.screenshot({ path: `${out}/${set}_${nr}.png` });
  console.log(set, nr, id, at.join(' '));
  await page.close();
}
await browser.close();
