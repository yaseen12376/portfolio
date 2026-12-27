/** Does Experience do what it should (dev server)?  node scripts/qa/experience-check.mjs   (keyboard, pointing at him, scrolling fast, the string, resizing, less motion) */
import { args, launch, watchConsole } from './lib.mjs';

const opts = args();
const { browser } = await launch();
const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await context.newPage();
const log = watchConsole(page);
await page.goto(`${opts.url}/`);
await page.waitForFunction(() => !!window.__experience, null, { timeout: 30000 });
const say = (what, ok, more = '') => console.log(ok ? 'ok  ' : 'BAD ', what, more);
const to = (into) => page.evaluate((k) => { const r = document.querySelector('#experience').getBoundingClientRect(); scrollTo({ top: r.top + scrollY + k * innerHeight, behavior: 'instant' }); return Math.abs(r.top + k * innerHeight); }, into);
for (let i = 0, still = 0; i < 80 && still < 4; i++) { still = (await to(0)) < 2 && (await page.evaluate(() => !!window.__experience.him?.frames.got.has('toasts'))) ? still + 1 : 0; await page.waitForTimeout(250); }
await page.evaluate(() => {
  const e = window.__experience;
  e.manual = true;
  /** So many seconds at 60 a second; scroll: screens a second. What he was seen in, and how far things went. */
  window.__run = async (s, { scroll = 0, until } = {}) => {
    const seen = []; let most = 0; let jump = 0; let was = null; let stalls = e.him?.stalls ?? 0;
    for (let i = 0; i < s * 60; i++) {
      if (scroll) scrollTo({ top: scrollY + (scroll * innerHeight) / 60, behavior: 'instant' });
      if (e.him) { e.him.ask(); await e.him.frames.all(e.him.wants.slice(0, 16)); }
      e.step(1 / 60);
      if (i % 8 === 0) await new Promise((r) => setTimeout(r, 0));
      const f = e.him?.frame; if (!f) continue;
      const k = e.him.script?.what === 'settles' ? 'settles' : f.set; if (seen.at(-1) !== k) seen.push(k);
      most = Math.max(most, Math.hypot(e.x, e.v / 7.85)); const y = e.y(e.wire[1]); if (was !== null) jump = Math.max(jump, Math.abs(y - was)); was = y;
      if (until && eval(until)) break;
    }
    return { seen: seen.join(' > '), most: +most.toFixed(2), jump: +jump.toFixed(1), role: e.role, at: +e.pass.x.toFixed(2), stalls: e.him ? e.him.stalls - stalls : null };
  };
});
const run = (s, o) => page.evaluate(([s, o]) => window.__run(s, o), [s, o]);
let r = await run(1.5);
say('he reads', r.seen.endsWith('reads'), JSON.stringify(r));
r = await run(0.8, { scroll: 1 }); r = await run(3.5);
say('the next role comes, and he swings', r.role === 1 && Math.abs(r.at - 1) < 0.03 && r.seen.includes('rides') && r.seen.endsWith('reads'), JSON.stringify(r));
r = await run(0.45, { scroll: 6 }); const fast = r; r = await run(5);
say('fast through the rest', r.role === 3 && Math.max(fast.most, r.most) < 1.12 && Math.max(fast.jump, r.jump) < 12, `${JSON.stringify(fast)} ${JSON.stringify(r)}`);
await to(2.4); await run(1);
const me = await page.evaluate(() => { const b = document.querySelector('.xl-me').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2, document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2)?.className]; });
await page.mouse.move(700, 700); await page.mouse.move(me[0], me[1], { steps: 4 });
r = await run(11);
say('pointed at, he raises his mug', me[2] === 'xl-me' && /toasts > reads$/.test(r.seen), JSON.stringify(r));
r = await run(3); say('and only once', !r.seen.includes('toasts'), r.seen);
await page.mouse.move(500, 380); await run(0.05); await page.mouse.move(500, 480); const rings = await page.evaluate(() => { const e = window.__experience; return Math.max(...e.strings.map(([h]) => Math.abs(h))); });
say('the line is plucked', rings > 1 && rings < 20, rings.toFixed(1)); await run(4);
// the keyboard: from the last role's end back to the first link of the second
await page.evaluate(() => document.querySelectorAll('.xl-roles .tl-row')[1].querySelector('a').focus());
await page.waitForTimeout(2500); r = await run(4);
say('a link reached with the keyboard comes to the front', r.role === 1 && Math.abs(r.at - 1) < 0.03, JSON.stringify(r));
const clicks = await page.evaluate(() => { const a = document.activeElement; const b = a.getBoundingClientRect(); return document.elementFromPoint(b.x + 10, b.y + b.height / 2)?.closest('a') === a; });
say('and can be clicked', clicks);
await page.setViewportSize({ width: 800, height: 1000 }); await page.waitForTimeout(900);
let is = await page.evaluate(() => [window.__experience.is, document.documentElement.scrollWidth, !!document.querySelector('.xl-him img'), document.querySelectorAll('.xl-roles .tl-row')[2].getBoundingClientRect().height > 100]); say('narrow: a list', is[0] === 'still' && is[1] === 800 && is[2] && is[3], JSON.stringify(is));
await page.setViewportSize({ width: 1440, height: 900 }); await page.waitForTimeout(1500); await to(0); await page.waitForTimeout(600); r = await run(2);
is = await page.evaluate(() => [window.__experience.is, !!window.__experience.him]); say('wide again', is[0] === 'live' && is[1] && r.seen.endsWith('reads'), JSON.stringify([is, r]));
await page.emulateMedia({ reducedMotion: 'reduce' }); await page.waitForTimeout(1200);
is = await page.evaluate(() => [window.__experience.is, !!document.querySelector('.xl-him img'), document.querySelector('#experience').offsetHeight]); say('less motion: a list', is[0] === 'still' && is[1], JSON.stringify(is));
console.log(log.length ? log.slice(0, 6) : 'no errors');
await browser.close();
