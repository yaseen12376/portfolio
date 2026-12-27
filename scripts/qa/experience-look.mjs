/**
 * The new Experience on the real page (dev server), as pictures:
 *
 *   node scripts/qa/experience-look.mjs --sizes 1440x900,1536x730 [--at rest,role:1,toast:128,swing:0.6:0.25,pass:0.5,end] [--out build/qa/experience] [--level reduced|off] [--touch] [--dpr 2] [--pack <dir>]
 *
 * It also says what the section measures: is it live, how large an em is, and how much of the screen the longest role leaves.
 */
import { mkdir } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { ROOT, args, ensureOut, launch, watchConsole } from './lib.mjs';

const opts = args();
const out = opts.out ? resolve(ROOT, opts.out) : await ensureOut('experience');
await mkdir(out, { recursive: true });
const { browser } = await launch();
for (const size of String(opts.sizes ?? '1440x900').split(',')) {
  const [width, height] = size.split('x').map(Number);
  const phone = !!opts.touch || width < 600;
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: Number(opts.dpr ?? 1), hasTouch: phone, isMobile: phone, reducedMotion: opts.level === 'reduced' ? 'reduce' : 'no-preference' });
  if (opts.pack) await context.route(/\/assets\/character\/experience\//, (r) => r.fulfill({ path: join(resolve(ROOT, opts.pack), new URL(r.request().url()).pathname.split('/').pop()) }));
  const page = await context.newPage();
  if (opts.level === 'off') await page.addInitScript((k) => localStorage.setItem(k, 'off'), 'motion');
  const log = watchConsole(page);
  await page.goto(`${opts.url}/`);
  await page.waitForFunction(() => !!window.__experience, null, { timeout: 30000 });
  const there = (into = 0) => page.evaluate((k) => { const r = document.querySelector('#experience').getBoundingClientRect(); window.scrollTo({ top: r.top + scrollY + k * innerHeight, behavior: 'instant' }); }, into);
  // The page above moves while it loads: there again and again, until he is there too and it has stood still for a second.
  const where = () => page.evaluate(() => Math.round(document.querySelector('#experience').getBoundingClientRect().top));
  const ready = () => page.evaluate(() => { const e = window.__experience; return e.rooms.every((i) => i.complete && i.naturalWidth) && (e.is === 'live' ? !!e.him?.frames.got.has('toasts') && e.him.alpha > 0.99 : !!e.root?.querySelector('img')?.naturalWidth); });
  const settle = async (into = 0) => { for (let i = 0, still = 0; i < 80 && still < 4; i++) { const off = await where() + into * height; if (Math.abs(off) > 2) { await there(into); still = 0; } else still = (await ready()) ? still + 1 : 0; await page.waitForTimeout(250); } };
  // So many seconds of it at 60 pictures a second, however slow this browser draws.
  const run = (s) => page.evaluate(async (n) => { const e = window.__experience; if (e.is !== 'live') return; e.manual = true; for (let i = 0; i < n; i++) { e.step(1 / 60); if (i % 6 === 0) await new Promise((r) => setTimeout(r, 12)); } e.manual = false; }, Math.round(s * 60));
  await settle();
  if (!(await ready())) console.log('  not ready');
  const say = await page.evaluate(() => {
    const e = window.__experience;
    const rows = e.rows.map((r) => { const b = [...r.querySelectorAll('.tl-point, .tl-side')].map((q) => q.getBoundingClientRect().bottom); return Math.round(Math.max(...b)); });
    return { is: e.is, em: Math.round(e.em * 10) / 10, type: getComputedStyle(e.roles).fontSize, line: Math.round(e.Y), row: Math.round(e.wide), tall: Math.max(...e.rows.map((r) => r.offsetHeight)), ends: Math.max(...rows), page: innerHeight, section: e.section.offsetHeight, wide: document.documentElement.scrollWidth };
  });
  console.log(size, JSON.stringify(say));
  for (const at of String(opts.at ?? 'rest').split(',')) {
    const [what, a, b] = at.split(':');
    if (what === 'role') { await settle(0.72 * (Number(a) + 0.3)); await run(3); }
    if (what === 'end') { await settle(3.4); await run(2); }
    if (what === 'down') { await settle(Number(a)); await run(Number(b || 2)); }
    if (['toast', 'swing', 'pass'].includes(what)) {
      await page.evaluate(async ([what, a, b]) => {
        const e = window.__experience;
        const h = e.him;
        e.manual = h.manual = true;
        h.alpha = 1;
        const show = async (n, set, i) => { await h.frames.all([n]); h.frame = { n, set, i, fps: 30 }; h.all.drawn = null; h.draw(); };
        if (what === 'toast') { const n = `toasts_${String(a).padStart(3, '0')}`; await show(n, 'toasts', Number(a)); const [x, y, fog] = h.mug; e.steam.canvas.style.transform = `translate(${x - 0.55}em, ${y - 1.42}em)`; e.steam.step(0.01, 1 - 0.85 * fog); }
        if (what === 'swing') { const f = h.pick(Number(a), Number(b)); e.x = Number(a) * Math.cos(2 * Math.PI * Number(b)); await show(f.n, f.set, f.i); e.lined = null; e.draw(); }
        if (what === 'pass') { e.pass.x = Number(a); e.draw(); }
      }, [what, a, b]);
      await page.waitForTimeout(250);
    }
    await page.screenshot({ path: join(out, `${size}_${at.replaceAll(':', '-')}${opts.level ? `_${opts.level}` : ''}.png`), fullPage: false });
    if (['toast', 'swing', 'pass'].includes(what)) await page.evaluate(() => { const e = window.__experience; e.manual = e.him.manual = false; });
  }
  if (opts.long) { const el = await page.$('#experience'); await el.screenshot({ path: join(out, `${size}_long${opts.level ? `_${opts.level}` : ''}.png`) }); }
  console.log('  ', log.errors?.length ? log.errors.slice(0, 4) : 'no errors');
  await context.close();
}
await browser.close();
