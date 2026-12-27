/**
 * Pictures or a film of Toolkit on the real page (dev server), for review:
 *
 *   node scripts/qa/toolkit-film.mjs <out.mp4 | folder> --do <what,...> [--w 1440] [--h 900] [--fps 30] [--dpr 1] [--pack <dir>] [--top 0]
 *
 *   come          he walks in, till he stands
 *   to:<tool>     the pointer goes to that tool (a part of its name), and stays till the glass is on it
 *   pt:X:Y[:S]    the pointer goes to X, Y (parts of the screen), in S seconds
 *   off           the pointer leaves the page
 *   wait:S        S seconds more
 *   shot:<name>   a picture of the page as it is now (<folder>/<name>.png)
 *
 * As shelf-film.mjs: the page's clock is held and stepped 1 / fps at a time. --top: px between the section's top and the screen's.
 */
import { spawn } from 'node:child_process';
import { mkdir } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { launch, ROOT } from './lib.mjs';

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const has = (k) => process.argv.includes('--' + k);
const [W, H, FPS, DPR] = [+arg('w', 1440), +arg('h', 900), +arg('fps', 30), +arg('dpr', 1)];
const out = resolve(process.argv[2]);
const film = out.endsWith('.mp4');
if (!film) await mkdir(out, { recursive: true });
const { browser } = await launch({ gpu: false });
const c = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DPR });
if (has('pack')) await c.route(/\/assets\/character\/toolkit\//, (r) => r.fulfill({ path: join(resolve(ROOT, arg('pack')), new URL(r.request().url()).pathname.split('/assets/character/toolkit/')[1]) }));
const page = await c.newPage();
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 300)));
page.on('console', (m) => ['warning', 'error'].includes(m.type()) && /cameo|layers|hero-him/.test(m.text()) && console.log('WARN', m.text().slice(0, 300)));
page.on('crash', () => { console.log('CRASH'); process.exit(1); });
await page.addInitScript(() => {
  const real = { now: performance.now.bind(performance), date: Date.now.bind(Date) };
  const k = (window.__clock = { held: false, at: 0, zero: 0 });
  performance.now = () => (k.held ? k.at : real.now());
  Date.now = () => (k.held ? k.zero + k.at : real.date());
  window.__hold = () => { Object.assign(k, { at: real.now(), zero: real.date() - real.now(), held: true }); document.getAnimations().forEach((a) => a.pause()); };
});
await page.goto(`http://localhost:3000/`, { waitUntil: 'load' });
await page.waitForTimeout(1500);
const there = (n = 0) => page.evaluate(([top, n]) => {
  const y = document.querySelector('#skills').getBoundingClientRect().top + scrollY + top + n;
  window.__portfolio?.lenis ? window.__portfolio.lenis.scrollTo(y, { immediate: true, force: true }) : scrollTo({ top: y, behavior: 'instant' });
}, [+arg('top', 0), n]);
await there(-300);
await page.waitForFunction(() => window.__cameos?.toolkit?.frames, null, { timeout: 60000, polling: 200 });
await there();
await page.waitForTimeout(900);
await there();
await page.waitForFunction(() => !window.__cameos.toolkit.base.includes('/build/') || window.__cameos.toolkit.him, null, { timeout: 60000, polling: 200 });
await page.evaluate(() => {
  const him = window.__cameos.toolkit;
  him.manual = true;
  him.stop();
  him.reset();
  const seen = new WeakSet();
  const raf = () => new Promise((r) => requestAnimationFrame(r));
  const arrow = document.createElement('div');
  arrow.innerHTML = '<svg width="22" height="26" viewBox="0 0 22 26"><path d="M2 1.5v19.2l4.9-4.5 3.2 7.6 3.4-1.5-3.2-7.4h6.6z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  arrow.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;visibility:hidden';
  document.body.append(arrow);
  addEventListener('pointermove', (e) => { arrow.style.visibility = ''; arrow.style.transform = `translate(${e.clientX}px, ${e.clientY}px)`; });
  window.__off = () => { arrow.style.visibility = 'hidden'; him.pointer = null; };
  window.__step = async (ms) => {
    window.__clock.at += ms;
    for (const n of document.getAnimations()) if (!seen.has(n)) seen.add(n), n.pause(); else n.currentTime = (n.currentTime ?? 0) + ms;
    him.step(ms / 1000);
    for (let w = 0; w < 300 && him.shown && !him.frames.ready(him.shown); w++) him.frames.ask([him.shown], 1), await new Promise((r) => setTimeout(r, 10));
    him.draw();
    him.room?.draw();
    await raf();
    return [him.kind, him.shown, Math.round(him.x), him.on, him.clicks, +him.q.x.toFixed(1), !!(him.walk || him.act)];
  };
});
const enc = film && spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', 'pipe:0', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
const cdp = await c.newCDPSession(page);
let n = 0;
let held = false;
const t0 = Date.now();
const diary = [];
const step = async () => {
  if (!held) await page.evaluate(() => window.__hold()), (held = true);
  const s = await page.evaluate((ms) => window.__step(ms), 1000 / FPS);
  if (s[0] !== diary.at(-1)?.[1]) diary.push([+(n / FPS).toFixed(2), ...s]);
  if (film) {
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95, optimizeForSpeed: true });
    if (!enc.stdin.write(Buffer.from(data, 'base64'))) await new Promise((r) => enc.stdin.once('drain', r));
  }
  n += 1;
  return s;
};
const until = async (ok, most) => { for (let k = 0; k < most * FPS; k++) if (ok(await step(), k)) return true; console.log('NOT IN TIME', most, JSON.stringify(diary.at(-1))); return false; };
let at = [W * 0.5, H * 0.35];
const go = async (x, y, s) => {
  const [a, b] = at;
  const m = Math.max(1, Math.round((s ?? 0.25 + Math.hypot(x - a, y - b) / 1500) * FPS));
  for (let k = 1; k <= m; k++) { const u = k / m; const e = u * u * u * (10 - 15 * u + 6 * u * u); await page.mouse.move(a + (x - a) * e, b + (y - b) * e); await step(); }
  at = [x, y];
};
for (const what of arg('do', 'come,shot:ready').split(',')) {
  const [w, a, b, s] = what.split(':');
  if (w === 'come') await until((s, k) => k > 10 && s[0] === 'look', 12);
  if (w === 'wait') await until((_, k) => k + 1 >= a * FPS, +a + 1);
  if (w === 'pt') await go(a * W, b * H, s && +s);
  if (w === 'off') await page.evaluate(() => window.__off());
  if (w === 'to') {
    const p = await page.evaluate((a) => { const t = [...document.querySelectorAll('#skills-grid > .tool-group .tool')].find((t) => t.dataset.name.toLowerCase().includes(a.toLowerCase())); const r = t.getBoundingClientRect(); return [r.left + r.width * 0.55, r.top + r.height * 0.62]; }, a);
    await go(...p);
    await until((s) => s[3], 9);
  }
  if (w === 'shot') await page.screenshot({ path: join(out, a + '.png') });
}
if (enc) { enc.stdin.end(); await new Promise((r) => enc.on('close', r)); }
console.log(`${n} pictures in ${Math.round((Date.now() - t0) / 1000)} s`, diary.map((d) => d.slice(0, 3).join(' ')).join(' | '));
await browser.close();
