/** The new Hero rests out of sight and comes back as he was: he looks about, and waves only where he is seen.   node scripts/qa/hero-rest.mjs <dir for the pictures> */
import { join } from 'node:path';
import { args, launch } from './lib.mjs';

const o = args();
const { browser, context } = await launch({ discrete: true });
const page = await context.newPage();
await page.setViewportSize({ width: 1440, height: 900 });
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 300)));
page.on('console', (m) => m.type() === 'warning' && /layers|cameo/.test(m.text()) && console.log('WARN', m.text().slice(0, 200)));
await page.addInitScript(() => { const was = WebGL2RenderingContext.prototype.drawArrays; window.__n = 0; WebGL2RenderingContext.prototype.drawArrays = function (...a) { if (this.canvas?.className?.includes?.('hl-him')) window.__n += 1; return was.apply(this, a); }; });
await page.goto(`${o.url}/`, { waitUntil: 'load' });
await page.waitForFunction(() => Object.keys(window.__hero?.looker?.clips ?? {}).length > 1, null, { timeout: 60000 });
const say = async (what, ms = 1000) => {
  const a = await page.evaluate(() => window.__n);
  await page.waitForTimeout(ms);
  const r = await page.evaluate(() => { const { looker: l, layers } = window.__hero; return { n: window.__n, step: layers.shown, looks: Object.entries(l.crops).map(([k, v]) => `${k} ${v.filter(Boolean).length}`).join(', ') || 'none', at: `${l.at.x.toFixed(2)} ${l.at.y.toFixed(2)}`, act: l.act ? Object.entries(l.clips).find(([, c]) => c === l.act.clip)?.[0] : '-' }; });
  console.log(`${what.padEnd(40)} step ${r.step}; drawn ${r.n - a} times in ${ms} ms; looks decoded: ${r.looks}; looks to ${r.at}; clip ${r.act}`);
};
const go = async (y, ms = 900) => { await page.evaluate((y) => window.__portfolio.lenis.scrollTo(y, { immediate: true, force: true }), y); await page.waitForTimeout(ms); };
const end = await page.evaluate(() => { const s = document.querySelector('#hero').parentElement.matches('.pin-spacer') ? document.querySelector('#hero').parentElement : document.querySelector('#hero'); return s.getBoundingClientRect().bottom + scrollY - innerHeight; });
await page.mouse.move(300, 300); await page.waitForTimeout(1500);
await page.mouse.move(1300, 700, { steps: 20 });
await say('at the top, pointer right');
await go(end + 2600); await say('past him at once, far below');
await page.mouse.move(400, 500, { steps: 30 }); await say('below, pointer moving', 600);
await go(end, 500); await say('back at his last step', 700);
await say('...and a second later (he waves)', 900);
await page.screenshot({ path: join(String(o._[0]), 'rest_end.png') });
await page.waitForTimeout(4000);
await page.mouse.move(1250, 250, { steps: 20 }); await say('after the wave, pointer right');
await go(end + 2600); await say('below again');
await go(0, 1500); await page.mouse.move(200, 600, { steps: 20 }); await say('back at the top, pointer left');
await page.screenshot({ path: join(String(o._[0]), 'rest_top.png') });
await browser.close();
