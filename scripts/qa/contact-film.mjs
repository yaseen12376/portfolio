/**
 * A film of Contact on the real page (dev server), for review:
 *
 *   node scripts/qa/contact-film.mjs [--url http://localhost:3000] [--out build/qa/contact] [--w 1440] [--h 900] [--fps 30] [--name contact] [--part 1/3]
 *
 * As about-film.mjs: the page's clock is held and stepped 1 / fps at a time. You
 * scroll there, look about, tap the sheet; he brings it, you read, close it, and
 * a new one lies there. With --part only those of the pictures are kept (as png
 * files in <out>/<name>_frames): run the parts side by side, then --join.
 */
import { spawnSync } from 'node:child_process';
import { mkdir } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { ROOT, args, ensureOut, launch, watchConsole } from './lib.mjs';

const opts = args();
const [W, H, FPS] = [Number(opts.w ?? 1440), Number(opts.h ?? 900), Number(opts.fps ?? 30)];
const out = opts.out ? resolve(ROOT, opts.out) : await ensureOut('contact');
const name = opts.name ?? 'contact';
const dir = join(out, `${name}_frames`);
await mkdir(dir, { recursive: true });
if (opts.join) {
  const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', join(dir, 'f_%04d.png'), '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', join(out, `${name}_${W}x${H}.mp4`)], { encoding: 'utf8' });
  console.log(r.status === 0 ? `film ${join(out, `${name}_${W}x${H}.mp4`)}` : r.stderr);
  process.exit(r.status);
}

const { browser } = await launch();
const context = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: Number(opts.dpr ?? 1) });
const page = await context.newPage();
const log = watchConsole(page);
await page.addInitScript(() => {
  const real = { now: performance.now.bind(performance), date: Date.now.bind(Date) };
  const c = (window.__clock = { held: false, at: 0, zero: 0 });
  performance.now = () => (c.held ? c.at : real.now());
  Date.now = () => (c.held ? c.zero + c.at : real.date());
  window.__hold = () => {
    Object.assign(c, { at: real.now(), zero: real.date() - real.now(), held: true });
    document.getAnimations().forEach((a) => a.pause());
  };
});
await page.goto(`${opts.url}/`);
await page.waitForFunction(() => !!window.__contact, null, { timeout: 40000 });
await page.waitForTimeout(800);
const near = () => page.evaluate(() => { const t = document.querySelector('.ct-stage').getBoundingClientRect().top + scrollY; window.scrollTo({ top: t - innerHeight * 0.75, behavior: 'instant' }); return t; });
for (let i = 0, was = 0, same = 0; i < 40 && same < 4; i++) { const now = await near(); same = now === was ? same + 1 : 0; was = now; await page.waitForTimeout(350); }
await page.waitForFunction(() => { const c = window.__contact; return c.him?.frames.got.has('act') && c.sheet && c.box?.classList.contains('is-loaded'); }, null, { timeout: 60000 });
await page.waitForTimeout(800);
await page.evaluate(() => {
  const p = document.createElement('div');
  p.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4.5 2.5v17.2l4.6-4.4 3.1 7 3-1.3-3.1-6.9h6.4z" fill="#fff" stroke="#09090b" stroke-width="1.3" stroke-linejoin="round"/></svg>';
  p.style.cssText = 'position:fixed;left:-5px;top:-3px;z-index:2147483647;pointer-events:none';
  document.body.append(p);
  const seen = new WeakSet();
  const raf = () => new Promise((r) => requestAnimationFrame(r));
  const c = window.__contact;
  c.manual = c.him.manual = true;
  window.__hold();
  const later = window.setTimeout;
  window.setTimeout = (f, ms, ...a) => (ms === 290 ? 0 : later(f, ms, ...a));
  window.__step = async (ms, x, y, scroll) => {
    // (an open dialog is over everything: the pointer goes in with it)
    const home = c.box.open ? c.box : document.body;
    if (p.parentNode !== home) home.append(p);
    // (counted from where the section is now: what is above it may still have grown)
    const top = () => document.querySelector('.ct-stage').getBoundingClientRect().top + scrollY;
    for (let k = 0; k < 2; k++) window.scrollTo({ top: top() + scroll, behavior: 'instant' });
    p.style.transform = `translate(${x}px, ${y}px)`;
    window.__clock.at += ms;
    for (const n of document.getAnimations()) {
      if (!seen.has(n)) seen.add(n), n.pause();
      else n.currentTime = (n.currentTime ?? 0) + ms;
    }
    // (his next pictures first: nothing is ever late)
    c.him.ask();
    await c.him.frames.all(c.him.wants.slice(0, 6));
    c.step(ms / 1000);
    await raf();
    await raf();
    const f = c.him.frame;
    return [Math.round(top() - scrollY), f?.set, f?.i, c.flying ? +c.sheet.e.toFixed(3) : null, c.box.open];
  };
});
const soft = (t) => { const x = Math.min(1, Math.max(0, t)); return x * x * x * (10 - 15 * x + 6 * x * x); };
const paper = await page.evaluate(() => { const s = document.querySelector('.ct-stage').getBoundingClientRect(); const r = document.querySelector('.ct-paper').getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2 - s.top]; });
// where the pointer is, by seconds: [s, x, y]
const way = [[0, 0.62 * W, 0.7 * H], [1.6, 0.5 * W, 0.45 * H], [3.0, 0.3 * W, 0.62 * H], [4.3, paper[0] + 8, paper[1]], [5.0, paper[0] + 8, paper[1]], [6.4, 0.22 * W, 0.9 * H], [12.2, 0.22 * W, 0.9 * H], [13.4, 0, 0], [15.4, 0, 0]];
const [TAP, SHUT, END] = [4.6, 13.7, 15.4];
const close = await page.evaluate(() => { const b = document.querySelector('.ct-close').getBoundingClientRect(); return [(b.left + b.right) / 2, (b.top + b.bottom) / 2]; });
for (const k of [7, 8]) [way[k][1], way[k][2]] = close;
const at = (t) => { const i = Math.max(1, way.findIndex((w) => w[0] >= t)); const [a, b] = [way[i - 1], way[i]]; const k = soft((t - a[0]) / (b[0] - a[0])); return [a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k]; };
const N = Math.round(END * FPS);
const [part, parts] = String(opts.part ?? '1/1').split('/').map(Number);
const mine = [Math.floor(((part - 1) * N) / parts), Math.floor((part * N) / parts)];
const cdp = await context.newCDPSession(page);
const notes = [];
let left = null;
for (let i = 0; i < mine[1]; i++) {
  const t = i / FPS;
  const [x, y] = at(t);
  await page.mouse.move(x, y);
  if (i === Math.round(TAP * FPS)) await page.mouse.down(), await page.mouse.up();
  if (i === Math.round(SHUT * FPS)) await page.mouse.down(), await page.mouse.up(), (left = i);
  // (what waits for the page's own timer goes by the film's clock)
  if (left !== null && i === left + Math.round(0.29 * FPS)) await page.evaluate(() => window.__contact.box.close());
  const s = await page.evaluate(([ms, x, y, scroll]) => window.__step(ms, x, y, scroll), [1000 / FPS, x, y, -H * 0.75 * (1 - soft(t / 1.7))]);
  notes.push([i, ...s]);
  if (i < mine[0]) continue;
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true });
  await (await import('node:fs/promises')).writeFile(join(dir, `f_${String(i + 1).padStart(4, '0')}.png`), Buffer.from(data, 'base64'));
}
console.log('PART', part, mine, 'section off by', Math.max(...notes.slice(60).map((n) => Math.abs(n[1]))), 'px; throw at', notes.find((n) => n[4] !== null)?.[0], 'open at', notes.find((n) => n[5])?.[0], log.length ? log.slice(0, 4) : 'no errors');
await browser.close();
