/**
 * A film of Experience on the real page (dev server), for review:
 *
 *   node scripts/qa/experience-film.mjs [--url http://localhost:3000] [--out build/qa/experience] [--w 1440] [--h 900] [--fps 30] [--name experience] [--part 1/3]
 *
 * As about-film.mjs: the page's clock is held and stepped 1 / fps at a time. You
 * scroll there and on to the next role, point at him, cross the line, and scroll to
 * the last one. With --part only those of the pictures are kept (as png
 * files in <out>/<name>_frames): run the parts side by side, then --join.
 */
import { spawnSync } from 'node:child_process';
import { mkdir } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { ROOT, args, ensureOut, launch, watchConsole } from './lib.mjs';

const opts = args();
const [W, H, FPS] = [Number(opts.w ?? 1440), Number(opts.h ?? 900), Number(opts.fps ?? 30)];
const out = opts.out ? resolve(ROOT, opts.out) : await ensureOut('experience');
const name = opts.name ?? 'experience';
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
await page.waitForFunction(() => !!window.__experience, null, { timeout: 40000 });
await page.waitForTimeout(800);
const near = () => page.evaluate(() => { const t = document.querySelector('#experience').getBoundingClientRect().top + scrollY; window.scrollTo({ top: t - innerHeight * 0.75, behavior: 'instant' }); return t; });
for (let i = 0, was = 0, same = 0; i < 40 && same < 4; i++) { const now = await near(); same = now === was ? same + 1 : 0; was = now; await page.waitForTimeout(350); }
await page.waitForFunction(() => { const c = window.__experience; return c.him?.frames.got.has('toasts') && c.rooms.every((i) => i.complete && i.naturalWidth); }, null, { timeout: 60000 });
await page.waitForTimeout(800);
await page.evaluate(() => {
  const p = document.createElement('div');
  p.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4.5 2.5v17.2l4.6-4.4 3.1 7 3-1.3-3.1-6.9h6.4z" fill="#fff" stroke="#09090b" stroke-width="1.3" stroke-linejoin="round"/></svg>';
  p.style.cssText = 'position:fixed;left:-5px;top:-3px;z-index:2147483647;pointer-events:none';
  document.body.append(p);
  const seen = new WeakSet();
  const raf = () => new Promise((r) => requestAnimationFrame(r));
  const c = window.__experience;
  c.manual = true;
  c.him.gaps = [];
  // (on the swinging line, a picture that isn't there gives way to the one most like it: how unlike is that?)
  const like = c.him.like.bind(c.him);
  window.__far = [];
  c.him.like = (s, turn) => { const f = like(s, turn); window.__meant = c.him.pick(s, turn); const { turns, force } = c.him.M.sets.rides; const at = (r, t) => [r * Math.cos(2 * Math.PI * t), r * Math.sin(2 * Math.PI * t)]; const [x, y] = at(s, turn); const [u, v] = f?.set === 'rides' ? at(f.i / turns / force, (f.i % turns) / turns) : [0, 0]; window.__far.push([Math.round(window.__clock.at), +s.toFixed(3), +Math.hypot(u - x, v - y).toFixed(3), c.him.pick(s, turn).n, f?.n]); return f; };
  window.__hold();
  window.__step = async (ms, x, y, scroll) => {
    // (counted from where the section is now: what is above it may still have grown)
    const top = () => document.querySelector('#experience').getBoundingClientRect().top + scrollY;
    for (let k = 0; k < 2; k++) window.scrollTo({ top: top() + scroll, behavior: 'instant' });
    p.style.transform = `translate(${x}px, ${y}px)`;
    window.__clock.at += ms;
    for (const n of document.getAnimations()) {
      if (!seen.has(n)) seen.add(n), n.pause();
      else n.currentTime = (n.currentTime ?? 0) + ms;
    }
    // (his next pictures first: nothing is ever late)
    c.him.ask();
    await c.him.frames.all(c.him.wants.slice(0, 16));
    window.__meant = null;
    c.step(ms / 1000);
    // (a film has the time to wait for it; how often a visitor's computer has not is for live-smooth.mjs)
    if (window.__meant) { await c.him.frames.all([window.__meant.n]); c.him.frame = window.__meant; c.him.draw(); }
    await raf();
    await raf();
    const f = c.him.frame;
    return [Math.round(top() - scrollY), f?.set, f?.i, +c.x.toFixed(3), c.role, c.him.stalls];
  };
});
const soft = (t) => { const x = Math.min(1, Math.max(0, t)); return x * x * x * (10 - 15 * x + 6 * x * x); };
const me = await page.evaluate(() => { const s = document.querySelector('.xl-stage').getBoundingClientRect(); const r = document.querySelector('.xl-me').getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2 - s.top]; });
const wire = await page.evaluate(() => window.__experience.Y);
// where the pointer is, by seconds: [s, x, y]; and the page, in screens from where the section fills it
const way = [[0, 0.56 * W, 0.72 * H], [2.2, 0.5 * W, 0.66 * H], [6.4, 0.48 * W, 0.68 * H], [8.0, me[0] - 20, me[1] + 40], [9.2, me[0] - 20, me[1] + 40], [10.8, 0.66 * W, 0.3 * H], [17.6, 0.44 * W, wire - 90], [18.2, 0.42 * W, wire + 70], [19.4, 0.5 * W, 0.7 * H], [26, 0.52 * W, 0.74 * H]];
const page_ = [[0, -0.75], [1.6, 0], [4.3, 0], [5.2, 0.92], [20.0, 0.92], [20.8, 1.64], [22.6, 1.64], [23.4, 2.4], [26, 2.4]];
const END = 25.6;
const along = (list, t) => { const i = Math.max(1, list.findIndex((w) => w[0] >= t)); const [a, b] = [list[i - 1], list[i]]; return a[1] + (b[1] - a[1]) * soft((t - a[0]) / (b[0] - a[0])); };
const at = (t) => { const i = Math.max(1, way.findIndex((w) => w[0] >= t)); const [a, b] = [way[i - 1], way[i]]; const k = soft((t - a[0]) / (b[0] - a[0])); return [a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k]; };
const N = Math.round(END * FPS);
const [part, parts] = String(opts.part ?? '1/1').split('/').map(Number);
const mine = [Math.floor(((part - 1) * N) / parts), Math.floor((part * N) / parts)];
const cdp = await context.newCDPSession(page);
const notes = [];
for (let i = 0; i < mine[1]; i++) {
  const t = i / FPS;
  const [x, y] = at(t);
  await page.mouse.move(x, y);
  const s = await page.evaluate(([ms, x, y, scroll]) => window.__step(ms, x, y, scroll), [1000 / FPS, x, y, H * along(page_, t)]);
  notes.push([i, ...s]);
  if (i < mine[0] || opts.dry) continue;
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true });
  await (await import('node:fs/promises')).writeFile(join(dir, `f_${String(i + 1).padStart(4, '0')}.png`), Buffer.from(data, 'base64'));
}
const far = await page.evaluate(() => window.__far);
if (far.length) console.log('of', far.length, 'given way: most unlike', Math.max(...far.map((f) => f[2])), 'half of them under', far.map((f) => f[2]).sort((a, b) => a - b)[far.length >> 1], JSON.stringify(far.filter((_, i) => i % Math.ceil(far.length / 14) === 0)));
console.log('PART', part, mine, 'sets', notes.filter((n, i) => !i || n[2] !== notes[i - 1][2]).map((n) => `${n[0]} ${n[2]}`).join(', '), '| late', notes.at(-1)[6] - notes[0][6], '| most', Math.max(...notes.map((n) => Math.abs(n[4]))), log.length ? log.slice(0, 4) : 'no errors');
await browser.close();
