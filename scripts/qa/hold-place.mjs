/**
 * Whether the page keeps its place while what is above it loads (dev server):
 *
 *   node scripts/qa/hold-place.mjs [--to contact] [--size 1440x900] [--secs 20] [--way hash|click] [--late 6]
 *
 * It opens the page on a section, or clicks its link as soon as there is one, and says whenever the section moves on the screen without
 * anyone scrolling, and which of the sections above has grown. --late holds the Hero back so many seconds: the worst case, it comes when
 * the visitor has long been somewhere else.
 */
import { args, launch } from './lib.mjs';

const opts = args();
const [width, height] = String(opts.size ?? '1440x900').split('x').map(Number);
const to = opts.to ?? 'contact';
const way = opts.way ?? 'hash';
const { browser } = await launch();
const page = await (await browser.newContext({ viewport: { width, height } })).newPage();
if (opts.late) await page.route(/hero\/hero\.json|hero\.json/, async (r) => { await new Promise((f) => setTimeout(f, 1000 * Number(opts.late))); await r.continue(); });
await page.goto(`${opts.url}/${way === 'hash' ? `#${to}` : ''}`);
await page.waitForSelector(`#${to}`, { state: 'attached', timeout: 60000 });
if (way === 'click') await page.waitForFunction(() => !document.querySelector('#preloader'), null, { timeout: 60000 }), await page.click(`header a[href$="#${to}"], nav a[href$="#${to}"]`);
const t0 = Date.now();
let was = '';
let moved = 0;
while (Date.now() - t0 < 1000 * Number(opts.secs ?? 20)) {
  const now = await page.evaluate((id) => ({ top: Math.round(document.getElementById(id).getBoundingClientRect().top), y: Math.round(scrollY), high: Object.fromEntries([...document.querySelectorAll('main > section, main section[id], #projects > *, #work-stages > *, #work-stages > * > *')].map((s, i) => [s.id || `${i}.${(typeof s.className === 'string' ? s.className : s.tagName).slice(0, 22)}`, Math.round(s.offsetHeight ?? 0)])) }), to);
  const s = JSON.stringify(now);
  if (s !== was) {
    const before = was && JSON.parse(was);
    const grown = before ? Object.entries(now.high).filter(([k, v]) => before.high[k] !== v).map(([k, v]) => `${k} ${before.high[k]} > ${v}`).join(', ') : JSON.stringify(now.high);
    console.log(((Date.now() - t0) / 1000).toFixed(1), 's  top', now.top, ' scroll', now.y, ' ', grown);
    if (before && Math.abs(before.top) < 3) moved = Math.max(moved, Math.abs(now.top)); // (it was there, and is no more)
    was = s;
  }
  await page.waitForTimeout(150);
}
console.log(moved > 40 || Math.abs(JSON.parse(was).top) > 40 ? `MOVED: ${to} is ${JSON.parse(was).top} px from the top at the end` : 'kept its place');
await browser.close();
