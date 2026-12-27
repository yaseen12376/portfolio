/** Does anything draw that no one can see? At each section, for a second, with the pointer moving: every canvas that is drawn on while it is out of the window.   node scripts/qa/unseen.mjs */
import { args, launch } from './lib.mjs';

const o = args();
const { browser, context } = await launch({ discrete: true });
const page = await context.newPage();
await page.setViewportSize({ width: 1440, height: 900 });
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 300)));
await page.addInitScript(() => {
  const n = (window.__drawn = new Map());
  const wrap = (P, ks) => ks.forEach((k) => { const was = P[k]; P[k] = function (...a) { if (this.canvas instanceof HTMLCanvasElement) n.set(this.canvas, (n.get(this.canvas) ?? 0) + 1); return was.apply(this, a); }; });
  wrap(CanvasRenderingContext2D.prototype, ['drawImage', 'clearRect', 'fillRect', 'fillText']);
  wrap(WebGL2RenderingContext.prototype, ['drawArrays', 'drawElements', 'drawElementsInstanced', 'clear']);
});
await page.goto(`${o.url}/?${o.q ?? ''}`, { waitUntil: 'load' });
await page.waitForTimeout(6000);
for (const at of ['#hero', '#work', '#work-shelf', '#about', '#skills', '#experience', '#contact', '#hero']) {
  if (!(await page.$(at))) { console.log(at, 'is not there'); continue; }
  await page.evaluate((q) => { const y = document.querySelector(q).getBoundingClientRect().top + scrollY + 40; window.__portfolio.lenis.scrollTo(y, { immediate: true, force: true }); }, at);
  await page.waitForTimeout(6500);
  await page.evaluate(() => window.__drawn.clear());
  for (let k = 0; k < 40; k++) await page.mouse.move(500 + 10 * k, 420 + 5 * (k % 20)), await page.waitForTimeout(20);
  const r = await page.evaluate(() => [...window.__drawn].map(([c, n]) => { const b = c.getBoundingClientRect(); const s = c.isConnected && getComputedStyle(c); const seen = c.isConnected && b.bottom > 0 && b.top < innerHeight && b.width > 0; return [c.className || c.id || (c.isConnected ? 'canvas' : `loose ${c.width}x${c.height}`), n, seen ? (s.visibility === 'hidden' ? 'hidden' : 'seen') : c.isConnected ? 'OUT OF SIGHT' : 'loose']; }));
  const by = {}; for (const [c, n, w] of r) ((by[w] ??= {})[c] = (by[w][c] ?? 0) + n);
  console.log(at.padEnd(12), JSON.stringify(by));
}
await browser.close();
