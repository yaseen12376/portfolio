/**
 * Case studies opened from the shelf and closed again, with the window made
 * narrower and wider in between: what does the page do behind them, and as it
 * comes back? Names the line it is stuck in, should it stop answering.
 *
 *   node scripts/qa/case-close.mjs [--rounds 5] [--ids athletevision,attendance] [--stay 1500] [--live]
 *
 * --live: waits for the jar to be live in 3D, and has its glass taken off, before it is closed.
 */
import { JAR, args, launch } from './lib.mjs';

const o = args();
const { browser, context } = await launch();
const page = await context.newPage();
await page.setViewportSize({ width: 1440, height: 900 });
const errors = new Map();
const bad = (t) => errors.set(t, (errors.get(t) ?? 0) + 1);
page.on('pageerror', (e) => bad(e.message.slice(0, 160)));
page.on('console', (m) => m.type() === 'error' && bad(m.text().slice(0, 160)));
page.on('crash', () => (console.log('FAIL the tab crashed'), process.exit(2)));
const cdp = await context.newCDPSession(page);
await cdp.send('Debugger.enable');
let stuck = 0;
cdp.on('Debugger.paused', (e) => {
  console.log('     busy in', e.callFrames.slice(0, 8).map((f) => `${f.functionName || '(nameless)'}:${f.location.lineNumber + 1}`).join(' < '));
  cdp.send('Debugger.resume').catch(() => {});
});
setInterval(async () => {
  const answer = page.evaluate(() => 1).catch(() => 1);
  if (await Promise.race([answer, new Promise((ok) => setTimeout(ok, 700, 0))])) return void (stuck = 0);
  if (++stuck < 6) cdp.send('Debugger.pause').catch(() => {});
  else console.log('FAIL the tab hangs'), process.exit(2);
}, 800).unref();
const heap = () => page.evaluate(() => Math.round(performance.memory.usedJSHeapSize / 1048576));

await page.goto(`${o.url}/?3d=force${o.q ? `&${o.q}` : ''}`);
await page.waitForFunction(() => window.__portfolio?.lenis, null, { timeout: 15000 });
await page.waitForTimeout(1500);
const ids = String(o.ids ?? 'athletevision,attendance').split(',');
const stay = Number(o.stay ?? 1500);
for (let n = 0; n < Number(o.rounds ?? 5); n++) {
  const id = ids[n % ids.length];
  const link = `#work-shelf .piece:has(.media[data-id="${id}"]) .plate-title a`;
  await page.evaluate((s) => window.__portfolio.lenis.scrollTo(document.querySelector(s), { immediate: true, force: true, offset: -450 }), link);
  await page.waitForTimeout(700 + 500 * n); // (he is somewhere else each time)
  await page.click(link);
  await page.waitForFunction(() => document.body.classList.contains('detail-open'), null, { timeout: 8000 });
  await page.waitForTimeout(stay);
  if (o.live) {
    await page.waitForFunction((s) => document.querySelector(s)?.dataset['3d'] === 'live', JAR, { timeout: 40000 });
    await page.waitForTimeout(1500);
    await page.click('#project-detail .pd-act[data-act="lift"]');
    await page.waitForTimeout(n % 2 ? 2500 : 9500); // (on his way with it, or standing with it)
  }
  await page.setViewportSize({ width: 1060, height: 900 });
  await page.waitForTimeout(700);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.waitForTimeout(700);
  const inside = await heap();
  await page.keyboard.press('Escape');
  await page.waitForFunction(() => !document.body.classList.contains('detail-open'), null, { timeout: 8000 });
  await page.waitForTimeout(2500);
  console.log(`${id}: closed; script memory ${inside} MB, then ${await heap()} MB`);
}
console.log(errors.size ? [...errors].map(([t, n]) => `FAIL ${n} x ${t}`).join('\n') : 'ok   no errors');
await browser.close();
