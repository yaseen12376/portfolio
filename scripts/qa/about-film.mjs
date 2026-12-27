/**
 * A film of About on the real page (dev server), for review:
 *
 *   node scripts/qa/about-film.mjs [--url http://localhost:3000] [--out build/qa/about] [--w 1440] [--h 900] [--fps 30] [--only act,look,knock,leave] [--name about]
 *
 * As hero-film.mjs: the page's clock is held and stepped 1 / fps at a time, the
 * store's film with it, so nothing is late however long a picture takes. You
 * scroll there, he does it by himself, the pointer goes about him and over the
 * proofs, the word is knocked, and the page moves on.
 */
import { spawn } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { ROOT, args, ensureOut, launch, watchConsole } from './lib.mjs';

const opts = args();
const [W, H, FPS] = [Number(opts.w ?? 1440), Number(opts.h ?? 900), Number(opts.fps ?? 30)];
const out = opts.out ? resolve(ROOT, opts.out) : await ensureOut('about');
await mkdir(out, { recursive: true });
const only = String(opts.only ?? 'act,look,knock,leave').split(',');

const { browser } = await launch({ discrete: false });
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
await page.goto(`${opts.url ?? 'http://localhost:3000'}/`);
// (!!: a timeline has a "then", and would be waited for to its end)
await page.waitForFunction(() => !!window.__about && !!window.__hero?.tl, null, { timeout: 60000 });
await page.waitForTimeout(800);
// Near enough that it loads, too far to be seen.
const before = async () => page.evaluate(() => { const t = document.querySelector('.al-stage').getBoundingClientRect().top + scrollY; window.scrollTo(0, t - innerHeight * 1.25); return t; });
let top = 0;
for (let i = 0; i < 6; i++) { top = await before(); await page.waitForTimeout(350); }
await page.waitForFunction(() => { const a = window.__about; return a.reel?.ready('about') && a.reel.ready('about_again') && a.reel.ready('about_glance') && (!a.info.look || a.looker?.crops.rest?.every(Boolean)) && a.system.data; }, null, { timeout: 120000, polling: 250 });

const file = join(out, `${opts.name ?? 'about'}_${W}x${H}.mp4`);
const enc = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', 'pipe:0', '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', file], { stdio: ['pipe', 'ignore', 'inherit'] });
const cdp = await context.newCDPSession(page);
await page.evaluate(() => {
  const p = document.createElement('div');
  p.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4.5 2.5v17.2l4.6-4.4 3.1 7 3-1.3-3.1-6.9h6.4z" fill="#fff" stroke="#09090b" stroke-width="1.3" stroke-linejoin="round"/></svg>';
  p.style.cssText = 'position:fixed;left:-5px;top:-3px;z-index:2147483647;pointer-events:none;opacity:0';
  document.body.append(p);
  const seen = new WeakSet();
  const raf = () => new Promise((r) => requestAnimationFrame(r));
  const { film, data } = window.__about.system;
  film.play = () => Promise.resolve();
  film.pause();
  let ran = 0;
  window.__step = async (ms, x, y, shown, scroll) => {
    const a = window.__about;
    if (scroll != null) window.scrollTo(0, scroll);
    p.style.opacity = shown ? 1 : 0;
    p.style.transform = `translate(${x}px, ${y}px)`;
    window.__clock.at += ms;
    for (const n of document.getAnimations()) {
      if (!seen.has(n)) seen.add(n), n.pause();
      else n.currentTime = (n.currentTime ?? 0) + ms;
    }
    if (a.system.whole) {
      ran += ms / 1000;
      const to = ran % (data.count / data.fps);
      await new Promise((r) => { film.addEventListener('seeked', r, { once: true }); film.currentTime = to; setTimeout(r, 400); });
    }
    await raf();
    await raf();
    for (let i = 0; i < 200 && a.reel && [...a.reel.pics.values()].some((v) => !v); i++) await raf();
    return [a.phase, a.piece, +a.clock.toFixed(2), +(a.deg ?? 0).toFixed(2)];
  };
  window.__hold();
});
let frames = 0;
const diary = [];
const mouse = { x: W * 0.5, y: H * 0.9, on: false };
const step = async (scroll = null) => {
  if (mouse.on) await page.mouse.move(mouse.x, mouse.y);
  const s = await page.evaluate((v) => window.__step(...v), [1000 / FPS, mouse.x, mouse.y, mouse.on, scroll]);
  if (s[0] !== diary.at(-1)?.[1] || s[1] !== diary.at(-1)?.[2]) diary.push([+(frames / FPS).toFixed(2), ...s]);
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95, optimizeForSpeed: true });
  if (!enc.stdin.write(Buffer.from(data, 'base64'))) await new Promise((r) => enc.stdin.once('drain', r));
  frames++;
  return s;
};
const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - (2 - 2 * x) ** 3 / 2);
const wait = async (s) => { for (let i = 0; i < s * FPS; i++) await step(); };
const until = async (phase, most) => { for (let i = 0; i < most * FPS; i++) if ((await step())[0] === phase) return; log.push(`never came to ${phase}`); };
const glide = async (x, y, s) => {
  const from = { ...mouse };
  for (let i = 1, n = Math.round(s * FPS); i <= n; i++) {
    const k = ease(i / n);
    Object.assign(mouse, { x: from.x + (x - from.x) * k, y: from.y + (y - from.y) * k });
    await step();
  }
};
const spot = (sel, n = 0, dx = 0.5, dy = 0.5) => page.evaluate(([s, i, a, b]) => { const r = document.querySelectorAll(s)[i].getBoundingClientRect(); return [r.left + r.width * a, r.top + r.height * b]; }, [sel, n, dx, dy]);
const scroll = async (from, to, secs) => { for (let i = 1, n = secs * FPS; i <= n; i++) await step(from + (to - from) * ease(i / n)); };

await scroll(top - H * 1.02, top, 1.7);
await until('act', 12);
await until('rest', 20);
await wait(1.4);
if (only.includes('look')) {
  mouse.on = true;
  await wait(0.3);
  await glide(W * 0.16, H * 0.3, 1.1);
  await wait(0.5);
  await glide(W * 0.9, H * 0.22, 1.2);
  await wait(0.5);
  for (const i of [1, 0, 2]) {
    await glide(...(await spot('.al-front .proof', i, 0.5, 0.45)), 0.8);
    await wait(0.9);
  }
}
if (only.includes('knock')) {
  mouse.on = true;
  await glide(...(await spot('.ab-word', 0, 0.62, 0.55)), 0.9);
  await wait(0.3);
  await page.mouse.click(mouse.x, mouse.y);
  await until('clip', 3);
  await glide(W * 0.4, H * 0.7, 0.8);
  await until('rest', 8);
  await wait(1.0);
}
mouse.on = false;
if (only.includes('leave')) await scroll(top, top + H * 0.62, 1.8), await wait(0.5);
enc.stdin.end();
await new Promise((r) => enc.on('close', r));
await writeFile(join(out, 'film.json'), JSON.stringify({ frames, diary, errors: log }));
console.log('FILM', file, frames, 'pictures;', JSON.stringify(diary), log.length ? log : 'no errors');
await browser.close();
