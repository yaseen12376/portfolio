/**
 * The Retail store's stage on the real page (dev server), as pictures:
 *
 *   node scripts/qa/work-look.mjs [--sizes 1440x900,1920x950] [--at rest,act:128] [--out build/qa/work] [--level reduced|off] [--pack <dir>]
 *
 * act:n shows picture n of the act over the store as it stands, n:23 the store with 23 counted in; it says what the page logged.
 */
import { mkdir } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { ROOT, args, ensureOut, launch, watchConsole } from './lib.mjs';

const opts = args();
const out = opts.out ? resolve(ROOT, opts.out) : await ensureOut('work');
await mkdir(out, { recursive: true });
const { browser } = await launch();
await Promise.all(String(opts.sizes ?? '1440x900').split(',').map(async (size) => {
  const [width, height] = size.split('x').map(Number);
  const phone = width < 600;
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: Number(opts.dpr ?? 1), hasTouch: phone, isMobile: phone, reducedMotion: opts.level === 'reduced' ? 'reduce' : 'no-preference' });
  if (opts.pack) await context.route(/\/assets\/character\/work\//, (r) => r.fulfill({ path: join(resolve(ROOT, opts.pack), new URL(r.request().url()).pathname.split('/assets/character/work/')[1]) }));
  const page = await context.newPage();
  if (opts.level === 'off') await page.addInitScript(() => localStorage.setItem('motion', 'off'));
  const log = watchConsole(page);
  await page.goto(`${opts.url}/`);
  await page.waitForSelector('#work-stages .stage', { state: 'attached', timeout: 60000 });
  const there = () => page.evaluate(() => { const r = document.querySelector('#work-stages .stage').getBoundingClientRect(); if (Math.abs(r.top) > 1) window.scrollTo({ top: r.top + scrollY, behavior: 'instant' }); return Math.round(r.top); });
  let live = false;
  for (let i = 0, still = 0; i < 160 && !(live && still > 4); i++) {
    still = (await there()) === 0 ? still + 1 : 0;
    live = await page.evaluate(() => !!document.querySelector('#work-stages .stage .media.is-3d-live, #work-stages .stage .media[data-3d="live"]'));
    await page.waitForTimeout(400);
  }
  await page.waitForTimeout(1500);
  console.log(size, 'live', live, JSON.stringify(await page.evaluate(() => { const s = document.querySelector('#work-stages .stage'); return { cls: s.className, d3: s.querySelector('.media').dataset['3d'], media: s.querySelector('.media').getBoundingClientRect().toJSON(), n: s.querySelector('.wl-digits')?.textContent }; })));
  for (const at of String(opts.at ?? 'rest').split(',')) {
    const [what, k] = at.split(':');
    if (what === 'act') await page.evaluate(async (n) => { const P = window.__cameos.work; P.stop(); await P.pose('act', n); }, Number(k));
    if (what === 'n') await page.evaluate((n) => { [...window.__three.slots].map((s) => s.controller?.giant).forEach((g) => g && Object.defineProperty(g, 'entries', { configurable: true, get: () => n })); }, Number(k));
    await page.waitForTimeout(what === 'n' ? 2500 : 300);
    await page.screenshot({ path: join(out, `${size}_${at.replaceAll(':', '-')}${opts.level ? `_${opts.level}` : ''}.png`) });
  }
  if (log.length) console.log(size, log.slice(0, 6));
  await context.close();
}));
await browser.close();
