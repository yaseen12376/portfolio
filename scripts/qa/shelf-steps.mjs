/**
 * He walks as far as his feet do: between any two jars beside each other his
 * way over the page is his own, stretched or pressed by no more than 2%, at
 * ten sizes of window. More, and his feet slide on the floor (a whole walk
 * once took him a third of its way: he stood closer to three of the jars
 * than to the rest).
 *
 *   node scripts/qa/shelf-steps.mjs [--url http://localhost:3000] [--pack <a packed shelf>]
 *
 * --pack: one that isn't on the site yet (pack_shelf.py --to, cut into seconds), taken from the disk.
 * It needs the page's hook to him (window.__cameos: a development build).
 */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

import { args, launch } from './lib.mjs';

const { url, pack } = args();
const SIZES = [[1024, 768], [1180, 820], [1280, 720], [1366, 768], [1440, 900], [1478, 786], [1536, 742], [1680, 1050], [1920, 1080], [2560, 1300]];
const LIMIT = 0.02;

const { browser } = await launch({ gpu: true });
const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
if (pack) {
  await page.route('**/him/shelf/**', (r) => {
    const file = join(pack, new URL(r.request().url()).pathname.split('/him/shelf/')[1]);
    return existsSync(file) ? r.fulfill({ body: readFileSync(file), contentType: file.endsWith('.json') ? 'application/json' : 'application/octet-stream' }) : r.continue();
  });
}
await page.goto(`${url}/`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__portfolio?.lenis && document.getElementById('work-shelf'), null, { timeout: 30000 });
await page.evaluate(() => window.__portfolio.lenis.scrollTo('#work-shelf', { immediate: true, force: true }));
await page.waitForFunction(() => window.__cameos?.shelf?.rows?.length, null, { timeout: 30000, polling: 200 });

let bad = 0;
for (const [width, height] of SIZES) {
  await page.setViewportSize({ width, height });
  await page.waitForTimeout(600);
  const ways = await page.evaluate(() => {
    const s = window.__cameos.shelf;
    const out = [];
    s.rows.forEach((row, n) => {
      const xs = [...new Set(row.jars.map((j) => Math.round(j.x)))].sort((a, b) => a - b);
      for (let i = 1; i < xs.length; i++) {
        for (const [a, b] of [[xs[i - 1], xs[i]], [xs[i], xs[i - 1]]]) {
          const go = s.M.sets[b > a ? 'goR' : 'goL'];
          const { f } = s.way(a, b, { row: n, oy0: row.jars[0].oy, oy1: row.jars[0].oy });
          out.push({ row: n + 1, to: b > a ? 'right' : 'left', k: Math.abs(f[go.n - 1].x - a) / (Math.abs(go.x.at(-1)) * s.u) });
        }
      }
    });
    return out;
  });
  const off = ways.filter((w) => !(Math.abs(w.k - 1) <= LIMIT));
  bad += off.length || !ways.length ? 1 : 0;
  console.log(`${off.length || !ways.length ? 'FAIL' : 'ok  '} ${width}x${height}: ${ways.length} ways, his steps ${ways.map((w) => w.k.toFixed(2)).join(' ')} of their length${off.length ? ` (row ${[...new Set(off.map((w) => w.row))].join(', ')})` : ''}`);
}
await browser.close();
console.log(bad ? `${bad} FAILED` : `${SIZES.length}/${SIZES.length} passed`);
process.exit(bad ? 1 : 0);
