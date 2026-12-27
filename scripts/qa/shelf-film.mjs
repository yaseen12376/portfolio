/**
 * Pictures or a film of the jars on the real page (dev server), for review:
 *
 *   node scripts/qa/shelf-film.mjs <out.mp4 | folder> --do <what,...> [--w 1440] [--h 900] [--fps 30] [--dpr 1] [--y 0.5] [--pack <dir>] [--box]
 *
 *   row:N         the row N (0...) at the screen's height --y; he comes in when he's due
 *   to:<id>       the pointer on that jar (the real one: it turns), till he has done what he does there
 *   off           the pointer off the jars, and he lets go
 *   wait:S        S seconds more
 *   at:<id>:F     no film: he stands at frame F of what he does there, at once (F < its n: on his way in)
 *   shot:<name>   a picture of the page as it is now (<folder>/<name>.png)
 *
 * As case-film.mjs: the page's clock is held and stepped 1 / fps at a time, so nothing is late however long a picture takes.
 */
import { spawn } from 'node:child_process';
import { mkdir } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { launch, ROOT } from './lib.mjs';

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const has = (k) => process.argv.includes('--' + k);
const [W, H, FPS, DPR, Y] = [+arg('w', 1440), +arg('h', 900), +arg('fps', 30), +arg('dpr', 1), +arg('y', 0.5)];
const out = resolve(process.argv[2]);
const film = out.endsWith('.mp4');
if (!film) await mkdir(out, { recursive: true });
const { browser } = await launch({ gpu: false });
const c = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DPR });
if (has('pack')) await c.route(/\/assets\/character\/shelf\//, (r) => r.fulfill({ path: join(resolve(ROOT, arg('pack')), new URL(r.request().url()).pathname.split('/assets/character/shelf/')[1]) }));
const page = await c.newPage();
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 300)));
page.on('console', (m) => m.type() === 'warning' && /cameo|layers/.test(m.text()) && console.log('WARN', m.text().slice(0, 300)));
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
await page.evaluate(() => document.querySelector('#work-shelf').scrollIntoView({ block: 'start', behavior: 'instant' }));
await page.waitForFunction(() => window.__cameos?.shelf?.rows?.length, null, { timeout: 60000, polling: 200 });
const toRow = (n) => page.evaluate(([n, y]) => {
  const s = window.__cameos.shelf;
  const r = s.rows[n];
  const top = s.shelf.getBoundingClientRect().top + scrollY + r.bottom - r.jars[0].w / 2 - innerHeight * y;
  window.__portfolio?.lenis ? window.__portfolio.lenis.scrollTo(top, { immediate: true, force: true }) : scrollTo({ top, behavior: 'instant' });
}, [n, Y]);
await page.evaluate(async () => {
  const him = window.__cameos.shelf;
  him.manual = true;
  him.stop();
  const seen = new WeakSet();
  const raf = () => new Promise((r) => requestAnimationFrame(r));
  // Their loops, loaded beforehand and never left to play by themselves: the page says when, __step how far.
  const loops = [...him.jars.values()].map((j) => j.m.querySelector('video')).filter(Boolean);
  const { playMedia } = await import('/src/sections/projects.js');
  await Promise.all(loops.map((v) => new Promise((r) => {
    v.play = () => Promise.reject(); // (only its sources, for now)
    v.addEventListener('loadeddata', r, { once: true }); setTimeout(r, 15000); v.preload = 'auto'; playMedia(v.closest('.media'));
  })));
  for (const v of loops) Object.assign(v, { __on: false, __at: 0, play: () => ((v.__on = true), Promise.resolve()), pause: () => { v.__on = false; } });
  window.__loops = loops.map((v) => v.readyState);
  window.__step = async (ms) => {
    window.__clock.at += ms;
    for (const n of document.getAnimations()) if (!seen.has(n)) seen.add(n), n.pause(); else n.currentTime = (n.currentTime ?? 0) + ms;
    // The jars turn by the same clock.
    for (const v of loops) {
      if (!v.__on) continue;
      v.__at = (v.__at + ms / 1000) % v.duration;
      await new Promise((r) => { v.addEventListener('seeked', r, { once: true }); setTimeout(r, 400); v.currentTime = v.__at; });
    }
    him.step(ms / 1000);
    for (let w = 0; w < 300 && him.frame && !him.frames.ready(him.frame.n); w++) him.frames.ask([him.frame.n]), await new Promise((r) => setTimeout(r, 10));
    him.draw();
    await raf();
    return [him.script?.what ?? '-', him.act ?? '-', him.gone ? 'gone' : `${him.row}/${Math.round(him.x)}`, him.frame?.n ?? '-'];
  };
});
// (Rows come in as they are scrolled to: let them all, before the clock is held.)
const rows = await page.evaluate(() => window.__cameos.shelf.rows.map((r) => r.jars.map((j) => j.id)));
console.log(rows.map((r) => r.join(' ')).join(' | '), '| loops ready', await page.evaluate(() => `${window.__loops.filter((x) => x > 1).length}/${window.__loops.length}`));
for (let k = 0; k < rows.length; k++) await toRow(k), await page.waitForTimeout(700);
await page.waitForTimeout(900);
const vf = arg('crop', '') ? ['-vf', `crop=${arg('crop').split(',').slice(2).join(':')}:${arg('crop').split(',').slice(0, 2).join(':')}`] : [];
const enc = film && spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', 'pipe:0', ...vf, '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
const cdp = await c.newCDPSession(page);
let n = 0;
const t0 = Date.now();
const diary = [];
let held = false;
const step = async () => {
  if (!held) await page.evaluate(() => window.__hold()), (held = true);
  const s = await page.evaluate((ms) => window.__step(ms), 1000 / FPS);
  if (s[0] !== diary.at(-1)?.[1] || s[1] !== diary.at(-1)?.[2]) diary.push([+(n / FPS).toFixed(2), ...s]);
  if (film) {
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95, optimizeForSpeed: true });
    if (!enc.stdin.write(Buffer.from(data, 'base64'))) await new Promise((r) => enc.stdin.once('drain', r));
  }
  n += 1;
  return s;
};
const until = async (ok, most) => { for (let k = 0; k < most * FPS; k++) if (ok(await step(), k)) return true; console.log('NOT IN TIME', most); return false; };
const jar = (id) => page.evaluate((id) => { const s = window.__cameos.shelf; const j = s.jars.get(id); const r = s.shelf.getBoundingClientRect(); return [r.left + j.cx, r.top + j.cy + j.w * 0.1]; }, id);
for (const what of arg('do', 'row:0,shot:rest').split(',')) {
  const [w, a, b] = what.split(':');
  if (w === 'row') { await toRow(+a); await page.waitForTimeout(100); }
  if (w === 'wait') await until((_, k) => k >= a * FPS, +a + 1);
  if (w === 'come') await until((s) => s[2] !== 'gone' && s[0] === '-', 20);
  if (w === 'to') { const p = await jar(a); await page.mouse.move(p[0], p[1]); await page.waitForTimeout(350); let did = false; await until((s) => ((did ||= s[0] === 'do'), did && s[0] === '-'), 22); }
  if (w === 'off') { await page.mouse.move(W / 2, 30); await until((s) => s[0] === '-' && s[1] === '-', 8); }
  if (w === 'at') await page.evaluate(async ([id, f]) => {
    const s = window.__cameos.shelf;
    const j = s.jars.get(id);
    await s.frames.fetch(id);
    s.reset();
    s.point();
    Object.assign(s, { gone: false, row: j.row, x: j.x, oy: j.oy, face: j.a.side, want: id, act: id, times: 1, since: 0 });
    s.over_ = { id, since: -9 };
    const n = f < j.a.n ? `${id}.in_${String(f).padStart(2, '0')}` : f - j.a.n ? `${id}.do_${String(Math.min(f - j.a.n, j.a.do - 1)).padStart(2, '0')}` : `${id}.in_${j.a.n}`;
    s.frame = { n, x: s.x, oy: s.oy, y: 0, fps: 30 };
    s.script = { what: 'held', f: Array.from({ length: 999 }, () => s.frame), end() {} };
    s.i = 0;
    s.mind = () => {};
    s.layers?.rows.forEach((r) => (r.now = r.old = null));
    for (let k = 0; k < 60; k++) s.step(1 / 30);
    for (let w = 0; w < 300 && !s.frames.ready(n); w++) s.frames.ask([n]), await new Promise((r) => setTimeout(r, 10));
    s.draw();
    delete s.mind;
  }, [a, +b]);
  if (w === 'shot') { await page.waitForTimeout(120); await page.screenshot({ path: join(film ? resolve(out, '..') : out, `${a}.png`) }); }
}
if (film) enc.stdin.end(), await new Promise((r) => enc.on('close', r));
console.log(`${n} frames, ${((Date.now() - t0) / 1000 / Math.max(1, n)).toFixed(2)} s each;`, diary.map((d) => d.join(' ')).join(' | '));
await browser.close();
