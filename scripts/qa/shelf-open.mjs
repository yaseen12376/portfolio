/**
 * A case study opened while he is on his way along the jars, with one further on just pointed at: the page must live on.
 * (Behind an open case study the shelf has no size. Until 2026-12-27 he then reckoned with endless steps, and the tab died.)
 *
 *   node scripts/qa/shelf-open.mjs [--tries 3] [--slow 6]
 *
 * --slow: on a processor that many times as slow. The step that must not come between "no size" and "out of sight" comes there.
 */
import { args, launch } from './lib.mjs';

const o = args();
const { browser, context } = await launch();
let bad = 0;
for (const q of o.q ? [o.q] : ['']) {
  const page = await context.newPage();
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${o.url}/?${q}`);
  const cdp = await context.newCDPSession(page);
  // (No answer may only mean slow: then it is asked which line it is in, three times.)
  const lines = [];
  await cdp.send('Debugger.enable');
  cdp.on('Debugger.paused', (e) => {
    lines.push(e.callFrames.slice(0, 3).map((f) => `${f.functionName || '(nameless)'}:${f.location.lineNumber + 1}`).join(' < '));
    cdp.send('Debugger.resume').catch(() => {});
  });
  const where = async () => {
    for (let k = 0; k < 3; k++) cdp.send('Debugger.pause').catch(() => {}), await new Promise((r) => setTimeout(r, 400));
    return lines.join(' | ');
  };
  await page.waitForTimeout(2000);
  await page.evaluate(() => document.querySelector('#work-shelf').scrollIntoView({ block: 'start', behavior: 'instant' }));
  await page.waitForFunction(() => !!window.__cameos?.shelf?.rows?.length, null, { timeout: 40000, polling: 200 });
  const row = await page.evaluate(() => { const s = window.__cameos.shelf; const r = s.rows.findIndex((x) => x.jars.length > 2); scrollTo(0, s.shelf.getBoundingClientRect().top + scrollY + s.rows[r].bottom - innerHeight * 0.75); return s.rows[r].jars.map((j) => j.id); });
  await page.waitForTimeout(3500);
  const spot = (id) => page.evaluate((id) => { const b = document.querySelector(`#work-shelf .media[data-id="${id}"]`).getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; }, id);
  const alive = () => Promise.race([page.evaluate(() => 1).catch(() => 0), new Promise((r) => setTimeout(r, 4000, 0))]);
  const his = () => page.evaluate(() => { const s = window.__cameos.shelf; return { u: Math.round(s.u), walking: !!s.script?.stops, before: s.script?.stops ? s.i <= s.script.stops : null, want: s.want }; });
  // To the last, there; then to the first, and its case study opened on his way to the left.
  const tries = [];
  let ok = true;
  for (let k = 0; k < +(o.tries ?? 3) && ok; k++) {
    await page.mouse.move(...(await spot(row.at(-1))));
    await page.waitForTimeout(k ? 3500 : 5000);
    await page.mouse.move(...(await spot(row[0])), { steps: 4 });
    await page.waitForFunction(() => { const s = window.__cameos.shelf.script; return !!s?.stops && s.d < 0; }, null, { timeout: 5000, polling: 30 }).catch(() => {});
    await page.waitForTimeout(150);
    tries.push(await his());
    if (o.slow) await cdp.send('Emulation.setCPUThrottlingRate', { rate: +o.slow });
    await page.mouse.down();
    await page.mouse.up();
    await page.waitForTimeout(1500);
    ok = !!(await alive());
    if (!ok) console.log(`     no answer for 4 s; it is in: ${await where()}`), (ok = !!(await alive()));
    if (!ok) break;
    if (o.slow) await cdp.send('Emulation.setCPUThrottlingRate', { rate: 1 });
    await page.keyboard.press('Escape');
    await page.waitForTimeout(1200);
  }
  const at = tries.at(-1);
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${q}: a case study opened on his way · ${tries.length} times, ${tries.filter((t) => t.before).length} of them walking${ok ? '' : `; then the page was dead (${JSON.stringify(at)})`}`);
  bad += !ok;
  if (!ok) break;
  await page.close();
}
await Promise.race([browser.close(), new Promise((r) => setTimeout(r, 3000))]);
process.exit(bad ? 1 : 0);
