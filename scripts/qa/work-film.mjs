/**
 * A film of the Retail store's stage on the real page (dev server), for review:
 *
 *   node scripts/qa/work-film.mjs [--out build/qa/work] [--w 1440] [--h 900] [--fps 30] [--name work] [--part 1/3] [--secs 26]
 *   node scripts/qa/work-film.mjs --join 1 [...]
 *
 * The page's clock is held from the moment the store is live and stepped 1 / fps at a time, the store's own frames with it (its engine
 * takes them one by one: hold(), frame()), so every part sees the same shoppers. The pointer comes to him, he looks up; the store
 * turns to "Line counting", someone is counted, and he tests it. Frames of other parts are played and not drawn.
 */
import { spawnSync } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { ROOT, args, ensureOut, launch, watchConsole } from './lib.mjs';

const opts = args();
const [W, H, FPS] = [Number(opts.w ?? 1440), Number(opts.h ?? 900), Number(opts.fps ?? 30)];
const out = opts.out ? resolve(ROOT, opts.out) : await ensureOut('work');
const name = opts.name ?? 'work';
const dir = join(out, `${name}_frames`);
await mkdir(dir, { recursive: true });
if (opts.join) {
  const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', join(dir, 'f_%04d.png'), '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', join(out, `${name}_${W}x${H}.mp4`)], { encoding: 'utf8' });
  console.log(r.status === 0 ? `film ${join(out, `${name}_${W}x${H}.mp4`)}` : r.stderr);
  process.exit(r.status);
}

const { browser } = await launch();
const context = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const page = await context.newPage();
const log = watchConsole(page);
await page.addInitScript(() => {
  const real = { now: performance.now.bind(performance), date: Date.now.bind(Date), raf: window.requestAnimationFrame.bind(window), set: window.setTimeout.bind(window), clear: window.clearTimeout.bind(window) };
  const c = (window.__clock = { held: false, at: 0, zero: 0, real, due: new Map(), id: 1e9 });
  performance.now = () => (c.held ? c.at : real.now());
  Date.now = () => (c.held ? c.zero + c.at : real.date());
  window.requestAnimationFrame = (f) => real.raf((ts) => f(c.held ? c.at : ts));
  // (a wait of the page's is on its own clock; the shortest are only turns taken)
  window.setTimeout = (f, ms = 0, ...a) => (c.held && ms >= 30 ? (c.due.set(++c.id, { at: c.at + ms, f: () => f(...a) }), c.id) : real.set(f, ms, ...a));
  window.clearTimeout = (id) => (c.due.delete(id) ? undefined : real.clear(id));
  let three;
  Object.defineProperty(window, '__three', { configurable: true, get: () => three, set(v) { three = v; v.hold(true); } });
});
await page.goto(`${opts.url}/`);
await page.waitForSelector('#work-stages .stage', { state: 'attached', timeout: 60000 });
const there = () => page.evaluate(() => { const r = document.querySelector('#work-stages .stage').getBoundingClientRect(); if (Math.abs(r.top) > 1) window.scrollTo({ top: r.top + scrollY, behavior: 'instant' }); return Math.round(r.top); });
for (let i = 0, still = 0, live = false; i < 200 && !(live && still > 5); i++) {
  still = (await there()) === 0 ? still + 1 : 0;
  live = await page.evaluate(() => !!document.querySelector('#work-stages .stage .media.is-3d-live') && !!window.__cameos?.work?.loaded?.('act') && !!window.__cameos.work.loaded('you') && !!window.__cameos.work.loaded('floor'));
  await page.waitForTimeout(400);
}
const warm = await page.evaluate(async () => {
  const c = window.__clock;
  Object.assign(c, { at: c.real.now(), zero: c.real.date() - c.real.now(), held: true });
  const p = document.createElement('div');
  p.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4.5 2.5v17.2l4.6-4.4 3.1 7 3-1.3-3.1-6.9h6.4z" fill="#fff" stroke="#09090b" stroke-width="1.3" stroke-linejoin="round"/></svg>';
  p.style.cssText = 'position:fixed;left:-5px;top:-3px;z-index:2147483647;pointer-events:none';
  document.body.append(p);
  const seen = new WeakSet();
  const raf = () => new Promise((r) => c.real.raf(r));
  const E = window.__three;
  const P = window.__cameos.work;
  const slot = [...E.slots].find((s) => s.media === document.querySelector('#work-stages .stage .media'));
  window.__slot = slot;
  const draw = E.draw.bind(E);
  E.draw = (s) => (window.__see ? draw(s) : undefined);
  // The store has been open a while, and is on its first chapter.
  slot.chapters.holdTour(true);
  for (let i = 0; i < 30 * 30; i++) { E.frame(1 / 30); if (i % 60 === 0) await raf(); }
  slot.chapters.holdTour(false);
  while (slot.chapters.left > 2.8 && slot.chapters.current.id === 'detect') E.frame(1 / 30);
  P.seek('floor', 0);
  P.play();
  window.__step = async (ms, x, y, see) => {
    window.__see = see;
    p.style.transform = `translate(${x}px, ${y}px)`;
    // (his next pictures first: nothing is ever late)
    for (let k = 0; k < 200 && P.decoding.size; k++) await new Promise((r) => c.real.set(r, 4));
    c.at += ms;
    for (const [id, d] of [...c.due].sort((a, b) => a[1].at - b[1].at)) if (d.at <= c.at && c.due.delete(id)) d.f();
    for (const n of document.getAnimations()) {
      if (!seen.has(n)) seen.add(n), n.pause();
      else n.currentTime = (n.currentTime ?? 0) + ms;
    }
    E.frame(ms / 1000);
    await raf();
    await raf();
    return [P.cur.clip, P.cur.k, slot.chapters.current.id, slot.controller.giant.entries, P.stats.stalls, +slot.chapters.left.toFixed(2)];
  };
  return { left: slot.chapters.left, n: slot.controller.giant.entries };
});
const b = await page.evaluate(() => { const r = document.querySelector('.wk-him').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; });
console.log('part', opts.part ?? '1/1', JSON.stringify(warm), 'him', b.map(Math.round).join(' '));
const him = [b[0] + 0.52 * b[2], b[1] + 0.42 * b[3]];
const soft = (t) => { const x = Math.min(1, Math.max(0, t)); return x * x * x * (10 - 15 * x + 6 * x * x); };
// where the pointer is, by seconds: [s, x, y]
const way = [[0, 0.41 * W, 0.62 * H], [0.8, 0.41 * W, 0.62 * H], [2.0, him[0], him[1]], [4.0, him[0], him[1]], [5.4, 0.42 * W, 0.7 * H], [90, 0.42 * W, 0.7 * H]];
const at = (t) => { const i = Math.max(1, way.findIndex((w) => w[0] >= t)); const [p, q] = [way[i - 1], way[i]]; const k = soft((t - p[0]) / (q[0] - p[0])); return [p[1] + (q[1] - p[1]) * k, p[2] + (q[2] - p[2]) * k]; };
const N = Math.round(Number(opts.secs ?? 26) * FPS);
const [part, parts] = String(opts.part ?? '1/1').split('/').map(Number);
const mine = [Math.floor(((part - 1) * N) / parts), Math.floor((part * N) / parts)];
const cdp = await context.newCDPSession(page);
const notes = [];
const t0 = Date.now();
for (let i = 0; i < mine[1]; i++) {
  const [x, y] = at(i / FPS);
  await page.mouse.move(x, y);
  const on = i >= mine[0] - 1;
  notes.push([i, ...(await page.evaluate(([ms, x, y, see]) => window.__step(ms, x, y, see), [1000 / FPS, x, y, on]))]);
  if (i < mine[0]) {
    // (drawn now and then on the way as well: a layer that changes while nothing is drawn stays as it was)
    if (i % 12 === 0 || notes[i][4] !== notes[i - 1]?.[4]) await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 10, optimizeForSpeed: true });
    continue;
  }
  // (what changed while nothing was drawn is drawn anew before the first picture)
  if (i === mine[0]) await page.evaluate(async () => { const s = document.querySelector('#work-stages .stage').style; s.visibility = 'hidden'; await new Promise((r) => window.__clock.real.raf(() => window.__clock.real.raf(r))); s.visibility = ''; await new Promise((r) => window.__clock.real.raf(() => window.__clock.real.raf(r))); });
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true });
  await writeFile(join(dir, `f_${String(i + 1).padStart(4, '0')}.png`), Buffer.from(data, 'base64'));
}
const turns = (k) => notes.filter((n, i) => !i || n[k] !== notes[i - 1][k]).map((n) => `${n[0]} ${n[k]}`).join(', ');
console.log('PART', part, mine, `${((Date.now() - t0) / 1000).toFixed(0)} s`, '| plays', turns(1), '| store on', turns(3), '| counted', turns(4), '| late', notes.at(-1)[5] - notes[0][5], log.length ? log.slice(0, 5) : '');
await browser.close();
