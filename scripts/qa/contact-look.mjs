/**
 * The new Contact on the real page (dev server), as pictures:
 *
 *   node scripts/qa/contact-look.mjs --sizes 1440x900,1920x1080 [--at rest,act:153,act:158,open,form] [--out build/qa/contact] [--level reduced|off] [--touch] [--pack <dir>]
 *
 * The page's clock is not held: he is put into the picture that is asked for. --pack: pictures of him from somewhere else (pack_contact.py --out).
 */
import { mkdir } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { ROOT, args, ensureOut, launch, watchConsole } from './lib.mjs';

const opts = args();
const out = opts.out ? resolve(ROOT, opts.out) : await ensureOut('contact');
await mkdir(out, { recursive: true });
const { browser } = await launch();
for (const size of String(opts.sizes ?? '1440x900').split(',')) {
  const [width, height] = size.split('x').map(Number);
  const phone = !!opts.touch || width < 600;
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: Number(opts.dpr ?? 1), hasTouch: phone, isMobile: phone, reducedMotion: opts.level === 'reduced' ? 'reduce' : 'no-preference' });
  if (opts.pack) await context.route(/\/assets\/character\/contact\//, (r) => r.fulfill({ path: join(resolve(ROOT, opts.pack), new URL(r.request().url()).pathname.split('/').pop()) }));
  const page = await context.newPage();
  if (opts.level === 'off') await page.addInitScript((k) => localStorage.setItem(k, 'off'), 'motion');
  const log = watchConsole(page);
  await page.goto(`${opts.url}/`);
  await page.waitForFunction(() => !!window.__contact, null, { timeout: 30000 });
  const there = () => page.evaluate(() => { const r = document.querySelector('.ct-stage').getBoundingClientRect(); if (Math.abs(r.top) > 1) window.scrollTo({ top: r.top + scrollY, behavior: 'instant' }); return Math.round(r.top); });
  // (what is above goes on growing while it loads: stay on it until it stands still)
  for (let i = 0, still = 0; i < 60 && still < 5; i++) still = Math.abs(await there()) <= 1 ? still + 1 : 0, await page.waitForTimeout(350);
  const live = await page.evaluate(() => window.__contact.is === 'live');
  if (live) await page.waitForFunction(() => window.__contact.him?.frames.got.has('act') && window.__contact.sheet && window.__contact.him.alpha > 0.99, null, { timeout: 40000 }).catch(() => console.log('  not ready'));
  await page.waitForTimeout(1500);
  for (const at of String(opts.at ?? 'rest').split(',')) {
    const [what, n] = at.split(':');
    if (what === 'act') await page.evaluate(async (i) => {
      const c = window.__contact;
      const h = c.him;
      c.manual = h.manual = true;
      const s = 'act_' + String(i).padStart(3, '0');
      await h.frames.all([s]);
      Object.assign(h, { frame: { n: s, set: 'act', i, fps: 30 }, script: { what: 'brings', f: [] }, alpha: 1 });
      h.all.drawn = null;
      h.draw();
      c.stage.classList.add('is-taken');
      if (i > c.M.sheet.frame) {
        c.ensure();
        if (!c.box.open) c.open(true);
        c.sheet.e = 0;
        c.sheet.step((i - c.M.sheet.frame) / 30);
        if (c.sheet.e >= 1) c.landed();
      }
    }, Number(n));
    if (what === 'open') await page.evaluate(() => { const c = window.__contact; c.ensure(); c.open(); });
    if (what === 'form') await page.evaluate(() => document.querySelector('#form-submit').click());
    await page.waitForTimeout(what === 'act' ? 350 : 1100);
    await page.screenshot({ path: join(out, `${width}x${height}_${at.replace(':', '')}${opts.level ? `_${opts.level}` : ''}.png`), fullPage: false });
  }
  if (phone) {
    await page.evaluate(() => window.__contact.box?.close());
    await page.evaluate(() => scrollBy({ top: innerHeight * 0.85, behavior: 'instant' }));
    await page.waitForTimeout(900);
    await page.screenshot({ path: join(out, `${width}x${height}_under.png`) });
  }
  const m = await page.evaluate(() => { const b = (s) => { const r = document.querySelector(s)?.getBoundingClientRect(); return r && [r.left, r.top, r.right, r.bottom].map(Math.round).join(' '); }; return { stage: b('.ct-stage'), title: b('.contact-title'), copy: b('.ct-copy'), card: b('.form-wrap'), him: b('.ct-him'), paper: b('.ct-paper'), wide: document.documentElement.scrollWidth }; });
  console.log(size, JSON.stringify(m), log.length ? log.slice(0, 4) : '');
  await context.close();
}
await browser.close();
