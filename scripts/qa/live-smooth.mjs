/**
 * How smoothly the jars and the Toolkit run live: in real time, with a real pointer (the films are stepped, so they
 * cannot say). Only with no Blender running.   node scripts/qa/live-smooth.mjs [--discrete] [--w 1440] [--h 900] [--rows 0,1 (or none)] [--only jars|toolkit] [--at '#contact,#experience'] [--jars 1] [--css 'rules'] [--block regexp] [--old hero,about] [--init script.js] [--trace file.json]
 * For each part: the time between pictures on screen (median, 95th, 99th, the longest), how many took over 25 and
 * 50 ms, our own work in one of them, long tasks, and the late ones: his picture was due and not yet there.
 */
import { args, launch, gpuName } from './lib.mjs';

const o = args();
const others = String(o.at ?? '').split(',').filter(Boolean);
const W = +(o.w ?? 1440), H = +(o.h ?? 900);
const { browser, context } = await launch({ discrete: !!o.discrete });
const page = await context.newPage();
await page.setViewportSize({ width: W, height: H });
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 200)));
// (A section as it was: its new file says nothing, and src/main.js takes the old one.)
for (const k of String(o.old ?? '').split(',').filter(Boolean)) await page.route(new RegExp(`/src/sections/${k}-layers\\.js`), (r) => r.fulfill({ contentType: 'text/javascript', body: 'export const curtainUp = () => {};' }));
if (o.init) await page.addInitScript({ path: String(o.init) });
if (o.block) await page.route(new RegExp(String(o.block)), (r) => r.abort());
await page.goto(`${o.url}/?${o.q ?? ''}`, { waitUntil: 'load' });
if (o.css) await page.addStyleTag({ content: String(o.css) });
if (!o.quiet) console.log(await gpuName(page), `${W}x${H}`, o.q ?? '');
await page.waitForTimeout(1500);
await page.evaluate(() => performance.setResourceTimingBufferSize(5000));
if (!others.length) await page.evaluate(() => document.querySelector('#work-shelf').scrollIntoView({ block: 'start', behavior: 'instant' })); // (they load as one comes near)
if (!others.length) await page.waitForFunction(() => window.__cameos?.shelf?.rows?.length, null, { timeout: 60000, polling: 200 });

const watch = (name) => page.evaluate((name) => {
  const him = window.__cameos?.[name] ?? { __timed: true };
  const t = (window.__t = { gaps: [], work: [], long: [], late: 0, drawn: 0, on: true, stops: [], from: performance.now() });
  if (!him.__timed) {
    him.__timed = true;
    for (const k of ['step', 'draw']) {
      const was = him[k];
      him[k] = function (...a) { const s = performance.now(); const r = was.apply(this, a); (window.__t.one ??= 0), (window.__t.one += performance.now() - s); if (k === 'draw') { const n = this.frame?.n; window.__t.drawn += 1; if (n && this.frames.ready && !this.frames.ready(n)) window.__t.late += 1; window.__t.work.push(window.__t.one); window.__t.one = 0; } return r; };
    }
  }
  t.seen = new PerformanceObserver((l) => l.getEntries().forEach((e) => t.long.push(Math.round(e.duration))));
  t.seen.observe({ entryTypes: ['longtask'] });
  let last = 0;
  const tick = (now) => { if (last) t.gaps.push(now - last), now - last > 45 && (performance.mark(`stop ${Math.round(now - last)}`), t.stops.push(`${Math.round(now - last)} ms {${[...new Set(document.getAnimations().filter((a) => a.playState === 'running').map((a) => `${a.transitionProperty ?? a.animationName ?? '?'}@${String(a.effect?.target?.className?.baseVal ?? a.effect?.target?.className).slice(0, 26)}${a.effect?.pseudoElement ?? ''}`))].slice(0, 9).join(', ')}} at ${((now - t.from) / 1000).toFixed(1)} s (${him.script?.what ?? him.mode ?? '-'} ${him.act ?? ''} ${him.frame?.n ?? him.last ?? ''}; loaded just then: ${performance.getEntriesByType('resource').filter((r) => r.responseEnd > last - 60 && r.responseEnd < now + 5).map((r) => r.name.split('/').slice(-2).join('/').slice(0, 40)).slice(0, 4).join(' ') || 'nothing'})${window.__gl ? ` GL ${window.__gl(now - last + 120)}` : ''}`)); last = now; if (t.on) requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
}, name);
const tell = async (what) => {
  const r = await page.evaluate(() => {
    const t = window.__t; t.on = false; t.seen.disconnect();
    const q = (a, p) => { const s = [...a].sort((x, y) => x - y); return +(s[Math.min(s.length - 1, Math.floor(s.length * p))] ?? 0).toFixed(1); };
    return { n: t.gaps.length, mid: q(t.gaps, 0.5), p95: q(t.gaps, 0.95), p99: q(t.gaps, 0.99), max: q(t.gaps, 1), over25: t.gaps.filter((g) => g > 25).length, over50: t.gaps.filter((g) => g > 50).length, work: q(t.work, 0.5), work99: q(t.work, 0.99), long: t.long.length, longest: Math.max(0, ...t.long), late: t.late, drawn: t.drawn, stops: t.stops };
  });
  console.log(`${what.padEnd(26)} ${r.n} pictures; between them ${r.mid} / 95% ${r.p95} / 99% ${r.p99} / most ${r.max} ms; over 25 ms: ${r.over25}, over 50: ${r.over50}; our work ${r.work} (99% ${r.work99}); long tasks ${r.long} (${r.longest} ms); late ${r.late}/${r.drawn}`);
  r.stops.forEach((x) => console.log('    stop:', x));
};
const glide = async (a, b, s) => { const m = Math.round(s * 60); for (let k = 1; k <= m; k++) { const u = k / m, e = u * u * (3 - 2 * u); await page.mouse.move(a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e); await page.waitForTimeout(12); } return b; };

if (o.trace) await browser.startTracing(page, { path: String(o.trace), screenshots: false, categories: ['toplevel', 'cc', 'gpu', 'viz', 'blink', 'media', 'devtools.timeline', 'disabled-by-default-devtools.timeline', 'disabled-by-default-gpu.service', 'disabled-by-default-skia.gpu', 'disabled-by-default-skia.gpu.cache', 'disabled-by-default-skia.shaders', 'blink.user_timing'] });
// The jars: each row scrolled to, and the pointer from one jar to the next.
const rows = others.length ? [] : await page.evaluate(() => window.__cameos.shelf.rows.map((r) => r.jars.map((j) => j.id)));
let at = [W / 2, 60];
await page.mouse.move(...at);
for (const [n, ids] of rows.entries()) {
  if (o.rows && !String(o.rows).split(',').includes(String(n))) continue;
  await page.evaluate(([n]) => { const s = window.__cameos.shelf, r = s.rows[n]; const top = s.shelf.getBoundingClientRect().top + scrollY + r.bottom - r.jars[0].w / 2 - innerHeight * 0.62; window.__portfolio?.lenis ? window.__portfolio.lenis.scrollTo(top, { duration: 1.2, force: true }) : scrollTo({ top }); }, [n]);
  await watch('shelf');
  await page.waitForTimeout(5500);
  await tell(`jars, row ${n + 1}: he comes`);
  await watch('shelf');
  for (const id of ids.slice(0, +(o.jars ?? 9))) {
    const p = await page.evaluate((id) => { const s = window.__cameos.shelf, j = s.jars.get(id), r = s.shelf.getBoundingClientRect(); return [r.left + j.cx, r.top + j.cy + j.w * 0.1]; }, id);
    at = await glide(at, p, 0.7);
    await page.waitForTimeout(4200);
  }
  await tell(`jars, row ${n + 1}: ${ids.length} jars`);
  at = await glide(at, [W / 2, 60], 0.3);
}
for (const q of others) {
  await page.evaluate((q) => { const y = document.querySelector(q).getBoundingClientRect().top + scrollY; const l = window.__portfolio?.lenis; if (l) l.scrollTo(y, { duration: 1.2, force: true }); else document.querySelector(`nav a[href$="${q}"]`).click(); }, q); // (a build has no handle: by its menu, then)
  await watch(q);
  await page.waitForTimeout(6000);
  await tell(`${q}: he comes`);
  await watch(q);
  for (const [x, y] of [[0.75, 0.35], [0.3, 0.5], [0.85, 0.6], [0.55, 0.3], [0.45, 0.88], [0.6, 0.5]]) { at = await glide(at, [W * x, H * y], 0.8); await page.waitForTimeout(700); }
  await tell(`${q}: pointer about`);
  if (/experience/.test(q)) {
    await watch(q);
    for (let k = 0; k < 24; k++) await page.mouse.wheel(0, 100), await page.waitForTimeout(k % 8 === 7 ? 1500 : 60);
    await tell(`${q}: scrolled through`);
  }
}
if (!others.length && (!o.only || o.only === 'toolkit')) {
// The Toolkit: scrolled to, then the pointer over its tools.
await page.evaluate(() => document.querySelector('#skills').scrollIntoView({ block: 'start' }));
await page.waitForFunction(() => window.__cameos?.toolkit, null, { timeout: 30000, polling: 200 });
await watch('toolkit');
await page.waitForTimeout(5000);
await tell('Toolkit: he comes');
await watch('toolkit');
for (const [x, y] of [[0.3, 0.4], [0.7, 0.35], [0.55, 0.7], [0.2, 0.65], [0.85, 0.6], [0.5, 0.45]]) { at = await glide(at, [W * x, H * y], 0.8); await page.waitForTimeout(1500); }
await tell('Toolkit: pointer about');
}
if (o.trace) await browser.stopTracing();
await browser.close();
