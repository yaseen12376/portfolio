/**
 * A film of a Work stage on the real page (dev server), for review (--stage 0 the store, 1 Construct Safe, 2 FinMind):
 *
 *   node scripts/qa/work-film.mjs [--out build/qa/work] [--w 1440] [--h 900] [--fps 30] [--name work] [--part 1/3] [--secs 26] [--stage 0]
 *   node scripts/qa/work-film.mjs --join 1 [...]
 *
 * The page's clock is held from the moment the store is live and stepped 1 / fps at a time, the store's own frames with it (its engine
 * takes them one by one: hold(), frame()), so every part sees the same shoppers. The pointer comes to him, he looks up; it goes to
 * the model, then presses the plate of his act (the store's: "Line counting", and he tests the count), and at last another plate. Frames of other parts are played, not drawn.
 */
import { spawnSync } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { ROOT, args, ensureOut, launch, watchConsole } from './lib.mjs';

const opts = args();
const [W, H, FPS] = [Number(opts.w ?? 1440), Number(opts.h ?? 900), Number(opts.fps ?? 30)];
const out = opts.out ? resolve(ROOT, opts.out) : await ensureOut('work');
const name = opts.name ?? 'work';
const I = Number(opts.stage ?? 0);
const [WHO, HIS] = [['work', 'line'], ['site', 'ppe'], ['mind', 'safety']][I];
const STAGE = `#work-stages .stage:nth-child(${I + 1} of .stage)`;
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
const there = () => page.evaluate((stage) => { const r = document.querySelector(stage).getBoundingClientRect(); if (Math.abs(r.top) > 1) window.scrollTo({ top: r.top + scrollY, behavior: 'instant' }); return Math.round(r.top); }, STAGE);
for (let i = 0, still = 0, live = false; i < 200 && !(live && still > 5); i++) {
  still = (await there()) === 0 ? still + 1 : 0;
  live = await page.evaluate(([stage, who]) => { const his = window.__cameos?.[who]; return !!document.querySelector(`${stage} .media.is-3d-live`) && ['act', 'you', 'floor'].every((c) => his?.loaded?.(c)); }, [STAGE, WHO]);
  await page.waitForTimeout(400);
}
const warm = await page.evaluate(async ([stage, who]) => {
  const c = window.__clock;
  Object.assign(c, { at: c.real.now(), zero: c.real.date() - c.real.now(), held: true });
  const p = document.createElement('div');
  p.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4.5 2.5v17.2l4.6-4.4 3.1 7 3-1.3-3.1-6.9h6.4z" fill="#fff" stroke="#09090b" stroke-width="1.3" stroke-linejoin="round"/></svg>';
  p.style.cssText = 'position:fixed;left:-5px;top:-3px;z-index:2147483647;pointer-events:none';
  document.body.append(p);
  const seen = new WeakSet();
  const raf = () => new Promise((r) => c.real.raf(r));
  const E = window.__three;
  const P = window.__cameos[who];
  const slot = [...E.slots].find((s) => s.media === document.querySelector(`${stage} .media`));
  window.__slot = slot;
  const draw = E.draw.bind(E);
  E.draw = (s) => (window.__see ? draw(s) : undefined);
  const count = () => slot.controller.giant.entries ?? slot.controller.giant.number;
  // The model has been running a while, and is on its first chapter.
  slot.chapters.holdTour(true);
  for (let i = 0; i < 30 * 30; i++) { E.frame(1 / 30); if (i % 60 === 0) await raf(); }
  slot.chapters.holdTour(false);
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
    return [P.cur.clip, P.cur.k, slot.chapters.current.id, count(), P.stats.stalls, +slot.chapters.left.toFixed(2)];
  };
  return { left: slot.chapters.left, n: count() };
}, [STAGE, WHO]);
const b = await page.evaluate((stage) => { const r = document.querySelector(`${stage} .wk-him`).getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }, STAGE);
console.log('part', opts.part ?? '1/1', JSON.stringify(warm), 'him', b.map(Math.round).join(' '));
const him = [b[0] + 0.52 * b[2], b[1] + 0.42 * b[3]];
const soft = (t) => { const x = Math.min(1, Math.max(0, t)); return x * x * x * (10 - 15 * x + 6 * x * x); };
// where the pointer is, by seconds: [s, x, y]
const plates = await page.evaluate(([stage, his]) => {
  const all = [...document.querySelectorAll(`${stage} .tour-step[data-chapter]`)];
  const pick = [all.find((e) => e.dataset.chapter === his), all.filter((e) => e.dataset.chapter !== his).at(-1)];
  return pick.map((e) => { const r = e.getBoundingClientRect(); return [r.left + 0.6 * r.width, r.top + 0.55 * r.height]; });
}, [STAGE, HIS]);
const X = (k) => (I === 1 ? 1 - k : k) * W; // (Construct Safe is laid out the other way round)
const PRESSES = [7.6, 22.4].map((s) => Math.round(s * FPS));
const way = [[0, X(0.41), 0.62 * H], [0.6, X(0.41), 0.62 * H], [1.7, him[0], him[1]], [3.4, him[0], him[1]], [4.6, X(0.6), 0.6 * H], [6.4, X(0.63), 0.61 * H], [7.4, ...plates[0]], [8.1, ...plates[0]], [9.2, X(0.43), 0.8 * H], [21.0, X(0.43), 0.8 * H], [22.2, ...plates[1]], [90, ...plates[1]]];
const at = (t) => { const i = Math.max(1, way.findIndex((w) => w[0] >= t)); const [p, q] = [way[i - 1], way[i]]; const k = soft((t - p[0]) / (q[0] - p[0])); return [p[1] + (q[1] - p[1]) * k, p[2] + (q[2] - p[2]) * k]; };
const N = Math.round(Number(opts.secs ?? 26.5) * FPS);
const [part, parts] = String(opts.part ?? '1/1').split('/').map(Number);
const mine = [Math.floor(((part - 1) * N) / parts), Math.floor((part * N) / parts)];
const cdp = await context.newCDPSession(page);
const notes = [];
const t0 = Date.now();
for (let i = 0; i < mine[1]; i++) {
  const [x, y] = at(i / FPS);
  await page.mouse.move(x, y);
  if (PRESSES.includes(i)) await page.mouse.click(x, y);
  const on = i >= mine[0] - 1;
  notes.push([i, ...(await page.evaluate(([ms, x, y, see]) => window.__step(ms, x, y, see), [1000 / FPS, x, y, on]))]);
  if (i < mine[0]) {
    // (drawn now and then on the way as well: a layer that changes while nothing is drawn stays as it was)
    if (i % 12 === 0 || notes[i][4] !== notes[i - 1]?.[4]) await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 10, optimizeForSpeed: true });
    continue;
  }
  // (what changed while nothing was drawn is drawn anew before the first picture)
  if (i === mine[0]) await page.evaluate(async (stage) => { const s = document.querySelector(stage).style; s.visibility = 'hidden'; await new Promise((r) => window.__clock.real.raf(() => window.__clock.real.raf(r))); s.visibility = ''; await new Promise((r) => window.__clock.real.raf(() => window.__clock.real.raf(r))); }, STAGE);
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true });
  await writeFile(join(dir, `f_${String(i + 1).padStart(4, '0')}.png`), Buffer.from(data, 'base64'));
}
const turns = (k) => notes.filter((n, i) => !i || n[k] !== notes[i - 1][k]).map((n) => `${n[0]} ${n[k]}`).join(', ');
console.log('PART', part, mine, `${((Date.now() - t0) / 1000).toFixed(0)} s`, '| plays', turns(1), '| store on', turns(3), '| counted', turns(4), '| late', notes.at(-1)[5] - notes[0][5], log.length ? log.slice(0, 5) : '');
await browser.close();
