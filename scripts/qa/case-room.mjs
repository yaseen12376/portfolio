/**
 * The new case studies' first screen (dev server), a project at a
 * time on one sheet, with the jar's still in place of the live one:
 *
 *   node scripts/qa/case-room.mjs <out.jpg> [--w 1440] [--h 900] [--ids a,b] [--at 1500] [--cols 3] [--scale 0.5] [--phone] [--reduced]
 */
import sharp from 'sharp';

import { launch } from './lib.mjs';

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const [W, H, cols, sc] = [+arg('w', 1440), +arg('h', 900), +arg('cols', 3), +arg('scale', 0.5)];
const ids = arg('ids', 'constructsafe,finmind,claims-workbench,athletevision,neernaadi,mission-builder-3d,courier,attendance,indoor-tracking,observex,kps-cleano,adraf,airdraw').split(',');
const { browser } = await launch({ gpu: false });
const has = (k) => process.argv.includes('--' + k);
const c = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1, ...(has('phone') && { isMobile: true, hasTouch: true }), ...(has('reduced') && { reducedMotion: 'reduce' }) });
await c.addInitScript(() => { try { sessionStorage.setItem('case-presented', '1'); } catch {} });
await c.route(/\/live\/|\/loop-/, (r) => r.abort());
const page = await c.newPage(); page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 300))); page.on('console', (m) => m.type() === 'error' && !/ERR_FAILED/.test(m.text()) && console.log('CONSOLE', m.text().slice(0, 200)));
const shots = [];
for (const id of ids) {
  await page.goto(`http://localhost:3000/project/${id}/`, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => window.__cameos?.caseJar?.frame || document.querySelector('.is-wide'), null, { timeout: has('phone') || has('reduced') ? 1500 : 12000 }).catch(() => console.log(id, 'no him'));
  await page.waitForTimeout(+arg('at', 1500));
  shots.push(await sharp(await page.screenshot()).resize(Math.round(W * sc)).toBuffer());
}
const [w, h] = [Math.round(W * sc), Math.round(H * sc)];
await sharp({ create: { width: cols * (w + 6), height: Math.ceil(shots.length / cols) * (h + 6), channels: 3, background: '#666' } }).composite(shots.map((input, i) => ({ input, left: (i % cols) * (w + 6), top: Math.floor(i / cols) * (h + 6) }))).jpeg({ quality: 86 }).toFile(process.argv[2]);
await browser.close();
