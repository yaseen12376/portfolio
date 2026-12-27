/**
 * A film of Hero on the real page (dev server), for review:
 *
 *   node scripts/qa/hero-film.mjs [--url http://localhost:3000] [--out build/qa/hero] [--w 1440] [--h 900] [--fps 30] [--only open,look,scroll,end] [--stills]
 *
 * The page's clock is held and stepped 1 / fps at a time, so the film runs at
 * the page's own speed however long a picture takes: the opening by itself,
 * the pointer about him, the whole scroll, the pointer about him at the end.
 * With --stills: only pictures at a few points of the scroll.
 */
import { spawn } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { ROOT, args, ensureOut, launch, watchConsole } from './lib.mjs';

const opts = args();
const [W, H, FPS] = [Number(opts.w ?? 1440), Number(opts.h ?? 900), Number(opts.fps ?? 30)];
const out = opts.out ? resolve(ROOT, opts.out) : await ensureOut('hero');
await mkdir(out, { recursive: true });
const only = String(opts.only ?? 'open,look,scroll,end').split(',');
const url = opts.url ?? 'http://localhost:3000';

const { browser } = await launch({ discrete: false });
const context = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: Number(opts.dpr ?? 1), ...(W < 600 ? { isMobile: true, hasTouch: true } : {}) });
const page = await context.newPage();
const log = watchConsole(page);
await page.addInitScript(() => {
  const real = { now: performance.now.bind(performance), date: Date.now.bind(Date) };
  const c = (window.__clock = { held: false, at: 0, zero: 0 });
  performance.now = () => (c.held ? c.at : real.now());
  Date.now = () => (c.held ? c.zero + c.at : real.date());
  window.__heroOpens = () => {
    if (window.__noHold) return;
    Object.assign(c, { at: real.now(), zero: real.date() - real.now(), held: true });
    document.getAnimations().forEach((a) => a.pause());
  };
});
if (opts.stills) await page.addInitScript(() => (window.__noHold = true));
await page.goto(`${url}/`);

if (opts.stills) {
  await page.waitForFunction(() => window.__hero?.tl && (!window.__hero.info.look || window.__hero.looker?.clips.slip), null, { timeout: 120000 });
  await page.waitForTimeout(3500);
  for (const p of String(opts.stills === true ? '0,0.06,0.12,0.18,0.25,0.38,0.52,0.66,0.76,0.9,1' : opts.stills).split(',').map(Number)) {
    await page.evaluate((p) => window.scrollTo(0, (window.__hero.tl.scrollTrigger.end - 1) * p), p);
    await page.waitForTimeout(1100);
    await page.screenshot({ path: join(out, `still_${W}_${String(Math.round(p * 100)).padStart(3, '0')}.png`) });
  }
  console.log('STILLS', out, log.length ? log : 'no errors');
  await browser.close();
  process.exit();
}

await page.waitForFunction(() => window.__clock.held, null, { timeout: 60000 });
const file = join(out, `hero_${W}x${H}.mp4`);
const enc = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', 'pipe:0', '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', file], { stdio: ['pipe', 'ignore', 'inherit'] });
const cdp = await context.newCDPSession(page);
await page.evaluate(() => {
  const p = document.createElement('div');
  p.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4.5 2.5v17.2l4.6-4.4 3.1 7 3-1.3-3.1-6.9h6.4z" fill="#fff" stroke="#09090b" stroke-width="1.3" stroke-linejoin="round"/></svg>';
  p.style.cssText = 'position:fixed;left:-5px;top:-3px;z-index:2147483647;pointer-events:none;opacity:0';
  document.body.append(p);
  const seen = new WeakSet();
  const raf = () => new Promise((r) => requestAnimationFrame(r));
  window.__step = async (ms, x, y, shown, scroll) => {
    if (scroll != null) window.scrollTo(0, scroll);
    if (shown) window.dispatchEvent(new PointerEvent('pointermove', { clientX: x, clientY: y, pointerType: 'mouse' }));
    p.style.opacity = shown ? 1 : 0;
    p.style.transform = `translate(${x}px, ${y}px)`;
    window.__clock.at += ms;
    for (const a of document.getAnimations()) {
      if (!seen.has(a)) seen.add(a), a.pause();
      else a.currentTime = (a.currentTime ?? 0) + ms;
    }
    await raf();
    await raf();
    const l = window.__hero.layers;
    for (let i = 0; i < 200 && l.shown !== l.index; i++) await raf();
    return [l.shown, l.index];
  };
});
let frames = 0;
let late = 0;
const mouse = { x: W * 0.62, y: H * 0.86, on: false };
const step = async (scroll = null) => {
  const [a, b] = await page.evaluate((v) => window.__step(...v), [1000 / FPS, mouse.x, mouse.y, mouse.on, scroll]);
  late += a !== b;
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95, optimizeForSpeed: true });
  const buf = Buffer.from(data, 'base64');
  if (!enc.stdin.write(buf)) await new Promise((r) => enc.stdin.once('drain', r));
  frames++;
};
const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - (2 - 2 * x) ** 3 / 2);
const wait = async (s) => { for (let i = 0; i < s * FPS; i++) await step(); };
const glide = async (x, y, s) => {
  const from = { ...mouse };
  for (let i = 1, n = Math.round(s * FPS); i <= n; i++) {
    const k = ease(i / n);
    Object.assign(mouse, { x: from.x + (x * W - from.x) * k, y: from.y + (y * H - from.y) * k });
    await step();
  }
};
const loaded = () => page.waitForFunction(() => !window.__hero.info.look || window.__hero.looker?.clips.slip, null, { timeout: 120000, polling: 200 });
if (only.includes('open')) await wait(2.9);
await loaded();
if (only.includes('look')) {
  mouse.on = true;
  await wait(0.3);
  await glide(0.2, 0.3, 0.9);
  await wait(0.5);
  await glide(0.93, 0.4, 1.0);
  await wait(0.4);
  await glide(0.5, 0.93, 0.8);
  await wait(0.4);
  mouse.on = false;
}
const end = await page.evaluate(() => window.__hero.tl.scrollTrigger.end - 1);
if (only.includes('scroll')) {
  const secs = Number(opts.secs ?? 9);
  const n = secs * FPS;
  for (let i = 1; i <= n; i++) {
    const x = i / n; // up to speed in the first tenth, steady, and slowly to rest
    const k = x < 0.1 ? 5 * x * x : x > 0.9 ? 0.9 - 5 * (1 - x) ** 2 : x - 0.05;
    await step((end * k) / 0.9);
  }
  await wait(0.7);
} else await page.evaluate((y) => window.scrollTo(0, y), only.includes('end') ? end : 0);
if (only.includes('end')) {
  await wait(3.9); // he waves by himself
  mouse.on = true;
  Object.assign(mouse, { x: W * 0.62, y: H * 0.8 });
  await wait(0.3);
  await glide(0.12, 0.35, 0.9);
  await wait(0.5);
  await glide(0.9, 0.25, 1.0);
  await wait(0.5);
  await glide(0.515, 0.6, 0.8);
  await wait(0.5);
  await page.evaluate(([x, y]) => document.elementFromPoint(x, y).dispatchEvent(new MouseEvent('click', { clientX: x, clientY: y, bubbles: true })), [mouse.x, mouse.y]);
  await wait(4.4); // his glasses slip
}
if (only.includes('away')) {
  // the hard hand-overs: he looks far aside as the scroll begins, both ways, and it cuts his wave short
  const go = async (a, b, secs) => { for (let i = 1; i <= secs * FPS; i++) { const x = i / (secs * FPS); await step(end * (a + (b - a) * x * x * (3 - 2 * x))); } };
  await page.evaluate(() => window.scrollTo(0, 0));
  await wait(1.2);
  mouse.on = true;
  Object.assign(mouse, { x: W * 0.05, y: H * 0.2 });
  await wait(1.0);
  await go(0, 0.12, 1.0);
  await go(0.12, 0, 1.0);
  await wait(0.6);
  await go(0, 1, 4);
  await wait(2.0);
  await go(1, 0.88, 1.0);
}
enc.stdin.end();
await new Promise((r) => enc.on('close', r));
await writeFile(join(out, 'film.json'), JSON.stringify({ frames, late, errors: log }));
console.log('FILM', file, frames, 'pictures;', late, 'where the wanted step was not on screen;', log.length ? log : 'no errors');
await browser.close();
