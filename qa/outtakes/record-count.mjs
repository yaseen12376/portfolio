/**
 * The footage of outtake "count" (dev only): the store on the page with him
 * wagging two fingers over its counting line, frame by frame on a paused
 * clock. The wag is the act's own frames 127 to 142, which loop.
 * usage: node qa/outtakes/record-count.mjs <out dir> [only the first frame: still]
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright';

const [out, only] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const FPS = 24;
const run = (a, b, s = 1) => Array.from({ length: Math.ceil((b - a) / s) }, (_, i) => a + i * s);
export const FRAMES = [...run(88, 143), ...run(127, 143), ...Array.from({ length: 5 }, () => run(127, 143, 2)).flat(), ...run(143, 196)];

const browser = await chromium.launch({ args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
await ctx.clock.install();
await ctx.addInitScript(() => localStorage.setItem('motion', 'full'));
const page = await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
page.on('pageerror', (e) => console.log('page error', e.message));
await page.goto('http://localhost:3000/', { waitUntil: 'load' });
await page.waitForTimeout(1500);
await page.addStyleTag({ content: '.d3-labels, .stage-copy, .stage .chapters, body > header, header, .cameo-bubble, .stage [class*="chap"], .stage [class*="hud"] { opacity: 0 !important; }' });
await page.evaluate(() => window.scrollTo({ top: document.querySelector('#work-stages .stage').getBoundingClientRect().top + scrollY, behavior: 'instant' }));
await page.waitForFunction(() => document.querySelector('#work-stages .stage.has-cameo') && window.__cameos.work.loaded('act'), null, { timeout: 60000 });
await page.evaluate(() => {
  const slot = [...window.__three.slots].find((s) => s.media === document.querySelector('#work-stages .stage .media'));
  slot.chapters.holdTour(true);
  slot.chapters.go('line');
  slot.controller.giant.cue('start'); // the line lights up
});
await page.waitForTimeout(4000); // the camera over to it
await ctx.clock.pauseAt((await page.evaluate(() => Date.now())) + 400);
const scroll = await page.evaluate(() => scrollY);
let ms = 0;
for (let i = 0; i < (only ? 1 : FRAMES.length); i++) {
  const next = Math.round(((i + 1) * 1000) / FPS);
  await page.evaluate((k) => window.__cameos.work.pose('act', k), FRAMES[i]);
  await ctx.clock.runFor(next - ms);
  ms = next;
  await page.evaluate((k) => window.__cameos.work.pose('act', k), FRAMES[i]);
  const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95, clip: { x: 0, y: scroll, width: 1440, height: 900, scale: 2 } });
  writeFileSync(`${out}/f_${String(i).padStart(4, '0')}.jpg`, Buffer.from(data, 'base64'));
}
writeFileSync(`${out}/frames.json`, JSON.stringify(FRAMES));
console.log(FRAMES.length, 'frames');
await browser.close();
