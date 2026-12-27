/**
 * A film of a case study on the real page (dev server), for review:
 *
 *   node scripts/qa/case-film.mjs <out.mp4> [--id athletevision] [--do show,lift,rest,back,end] [--w 1440] [--h 900] [--fps 30] [--still] [--crop x,y,w,h]
 *
 *   show   he presents it (on a wrong address: finds it empty)      next   the card at the page's end
 *   lift   the glass off, down beside him      rest   a moment of it      back   the glass on again      end   a moment more
 *   close  a chapter that looks closer (--chapter 3)      far   the first one again
 *
 * As about-film.mjs: the page's clock is held and stepped 1 / fps at a time, the live jar with it, so nothing is late however long
 * a picture takes. --still: the jar's still instead of the live one (no lift). QA_SOFTWARE_GL=1 draws the jar without the graphics card.
 */
import { spawn } from 'node:child_process';

import { launch } from './lib.mjs';

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const [W, H, FPS, still] = [+arg('w', 1440), +arg('h', 900), +arg('fps', 30), process.argv.includes('--still')];
const todo = arg('do', 'show,lift,rest,back,end').split(',');
const { browser } = await launch({ gpu: !still });
const c = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
if (still) await c.route(/\/live\/|\/loop-/, (r) => r.abort());
const page = await c.newPage();
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 300)));
page.on('crash', () => { console.log('CRASH'); process.exit(1); });
await page.addInitScript(() => {
  const real = { now: performance.now.bind(performance), date: Date.now.bind(Date) };
  const k = (window.__clock = { held: false, at: 0, zero: 0 });
  performance.now = () => (k.held ? k.at : real.now());
  Date.now = () => (k.held ? k.zero + k.at : real.date());
  window.__hold = () => { Object.assign(k, { at: real.now(), zero: real.date() - real.now(), held: true }); document.getAnimations().forEach((a) => a.pause()); };
});
await page.goto(`http://localhost:3000/project/${arg('id', 'athletevision')}/`, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__cameos?.caseJar?.frame, null, { timeout: 40000 });
if (!still) await page.waitForFunction(() => window.__cameos.caseJar.slot && document.querySelector('.is-3d-live'), null, { timeout: 180000, polling: 100 });
await page.evaluate(async (still) => {
  const him = window.__cameos.caseJar;
  if (still) him.manual = false, cancelAnimationFrame(him.raf);
  else window.__three.hold(true), window.__three.setQuality(0), (window.__three.setQuality = () => {}); // (its best, however slowly it comes)
  await Promise.all([him.shows, ...(still ? [] : ['lift'])].map((k) => him.frames.fetch(k)));
  const seen = new WeakSet();
  const raf = () => new Promise((r) => requestAnimationFrame(r));
  window.__step = async (ms, end) => {
    window.__clock.at += ms;
    for (const n of document.getAnimations()) if (!seen.has(n)) seen.add(n), n.pause(); else n.currentTime = (n.currentTime ?? 0) + ms;
    const a = end ? window.__cameos.caseNext : window.__cameos.caseJar;
    const next = () => (a.script ? a.script.f[Math.min(a.i, a.script.f.length - 1)]?.n : a.frame?.n) ?? `${a.loop}_000`;
    for (let w = 0; w < 200 && !a.ready(next()); w++) a.ask?.(), await new Promise((r) => setTimeout(r, 10));
    if (end) a.full = 1, a.step(ms / 1000);
    else if (still) a.step(ms / 1000);
    else window.__three.step(1, ms / 1000);
    await raf();
    return [a.script?.what ?? '-', a.loop, a.frame?.n, a.holds ? 1 : 0, a.stalls ?? 0];
  };
  window.__hold();
}, still);
const crop = arg('crop', '');
const enc = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', 'pipe:0', '-vf', `${crop ? `crop=${crop.split(',').slice(2).join(':')}:${crop.split(',').slice(0, 2).join(':')},` : ''}scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p`, '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', process.argv[2]], { stdio: ['pipe', 'inherit', 'inherit'] });
const cdp = await c.newCDPSession(page);
let n = 0;
const t0 = Date.now();
const diary = [];
const step = async (end) => {
  const s = await page.evaluate(([ms, e]) => window.__step(ms, e), [1000 / FPS, end]);
  if (s[0] !== diary.at(-1)?.[1] || s[1] !== diary.at(-1)?.[2]) diary.push([+(n / FPS).toFixed(2), ...s]);
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95, optimizeForSpeed: true });
  if (!enc.stdin.write(Buffer.from(data, 'base64'))) await new Promise((r) => enc.stdin.once('drain', r));
  n += 1;
  return s;
};
const until = async (ok, most, end) => { for (let k = 0; k < most * FPS; k++) if (ok(await step(end), k)) return; };
const press = (label) => page.evaluate((l) => { const b = [...document.querySelectorAll('button')].find((q) => q.textContent.includes(l)); b?.click(); return !!b; }, label);
const few = +arg('few', 0); // (a try: this many frames of each)
for (const what of todo) {
  let shown = false;
  if (few) { if (what === 'lift') console.log('pressed', await press('Lift the glass')); await until((_, k) => k >= few, 60, what === 'next'); continue; }
  if (what === 'show') await until((s) => ((shown ||= s[0] === 'show'), shown && s[0] === '-'), 24);
  if (what === 'lift') console.log('pressed', await press('Lift the glass')), await until((s) => s[3] === 1, 14);
  if (what === 'back') console.log('pressed', await press('Lift the glass')), await until((s) => ((shown ||= s[0] === 'back'), shown && s[0] === '-'), 14);
  if (what === 'close' || what === 'far') console.log('pressed', await page.evaluate((n) => { const b = [...document.querySelectorAll('.pd-explorer button')].filter((q) => /^0\d/.test(q.textContent.trim()))[n]; b?.click(); return b?.textContent.trim(); }, what === 'far' ? 0 : +arg('chapter', 3) - 1)), await until((_, k) => k > 2.6 * FPS, 4);
  if (what === 'rest' || what === 'end') await until((_, k) => k > 1.6 * FPS, 4);
  if (what === 'next') {
    await page.evaluate(async () => { const a = window.__cameos.caseNext; a.stop(); a.play = () => {}; await Promise.all(['waits', 'next'].map((k) => a.frames.fetch(k))); document.querySelector('.pd-next').scrollIntoView({ block: 'center', behavior: 'instant' }); });
    await until((_, k) => k > 9.5 * FPS, 12, true);
  }
}
enc.stdin.end();
await new Promise((r) => enc.on('close', r));
console.log(`${n} frames, ${((Date.now() - t0) / 1000 / n).toFixed(2)} s each;`, diary.map((d) => d.join(' ')).join(' | '));
await browser.close();
