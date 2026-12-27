/**
 * How much memory the page takes on the way through it, and whether its tab lives: the browser's processes, by kind, after each section.
 *
 *   node scripts/qa/memory.mjs [--rounds 2] [--3d force] [--discrete]
 *   node scripts/qa/memory.mjs --cases neernaadi,courier,observex [--stay 4000]   opened and closed, one after the other
 */
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';

import { args, launch } from './lib.mjs';

const o = args();
const run = promisify(execFile);
const { browser, context } = await launch({ discrete: !!o.discrete });
const page = await context.newPage();
await page.setViewportSize({ width: 1440, height: 900 });
let dead = false;
page.on('crash', () => ((dead = true), console.log('THE TAB CRASHED')));
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 160)));
const cdp = await browser.newBrowserCDPSession();
const mem = async () => {
  const { processInfo } = await cdp.send('SystemInfo.getProcessInfo');
  const kind = new Map(processInfo.filter((p) => ['renderer', 'GPU'].includes(p.type)).map((p) => [p.id, p.type]));
  const { stdout } = await run('powershell', ['-NoProfile', '-Command', `Get-Process -Id ${[...kind.keys()].join(',')} -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Id) $($_.PrivateMemorySize64)" }; (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory`]);
  const lines = stdout.trim().split(/\r?\n/);
  const sum = {};
  for (const l of lines.slice(0, -1)) { const [id, b] = l.split(' '); sum[kind.get(+id)] = Math.max(sum[kind.get(+id)] ?? 0, +b / 1e6); }
  return `page ${Math.round(sum.renderer ?? 0)} MB, graphics ${Math.round(sum.GPU ?? 0)} MB, free in the computer ${Math.round(+lines.at(-1) / 1e3)} MB`;
};
await page.goto(`${o.url}/?${[o['3d'] && `3d=${o['3d']}`, o.q].filter(Boolean).join('&')}`);
await page.waitForTimeout(3000);
console.log(`== ${o.q ?? "today's page"}`.padEnd(24), await mem());
const js = async () => (dead ? 0 : Promise.race([page.evaluate(() => Math.round(performance.memory.usedJSHeapSize / 1e6)).catch(() => 0), new Promise((r) => setTimeout(r, 4000, 0))]));
const cases = String(o.cases ?? '').split(',').filter(Boolean);
if (cases.length) {
  await page.evaluate(() => document.querySelector('#work-shelf').scrollIntoView({ block: 'start', behavior: 'instant' }));
  await page.waitForTimeout(4000);
  console.log('at the shelf'.padEnd(26), await mem(), `| scripts ${await js()} MB`);
}
for (let n = 0; n < +(o.rounds ?? 1) && cases.length; n++) for (const id of cases) {
  if (dead) break;
  const link = page.locator(`#work-shelf .piece:has(.media[data-id="${id}"]) .plate-title a`);
  await link.click({ timeout: 9000 }).catch((e) => console.log(id, e.message.split('\n')[0]));
  await page.waitForTimeout(+(o.stay ?? 4000));
  const open = await mem();
  await page.keyboard.press('Escape');
  await page.waitForTimeout(1800);
  console.log(`${n + 1} ${id}`.padEnd(26), 'open:', open, ' closed:', await mem(), `| scripts ${await js()} MB`);
}
for (let n = 0; n < +(o.rounds ?? 1) && !dead && !cases.length; n++) {
  for (const s of ['#hero', '#work-stages', '#work-stages .stage:nth-of-type(2)', '#work-stages .stage:nth-of-type(3)', '#work-shelf', '#about', '#skills', '#experience', '#contact']) {
    if (dead) break;
    const ok = await Promise.race([
      page.evaluate((s) => { const e = document.querySelector(s); if (!e) return false; const y = e.getBoundingClientRect().top + scrollY; window.__portfolio.lenis.scrollTo(y, { duration: 1.2, force: true }); return true; }, s).catch(() => false),
      new Promise((r) => setTimeout(r, 8000, 'stuck')),
    ]);
    await page.waitForTimeout(5500).catch(() => {});
    console.log(`${n + 1} ${s}`.padEnd(40), ok === true ? '' : `(${ok})`, await mem(), `| scripts ${await js()} MB`);
  }
}
await browser.close().catch(() => {});
process.exit(0);
