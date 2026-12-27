/**
 * The résumé's first page as a picture: what is printed on the sheet that lies
 * on Contact's floor, and what the page throws at you before the real one is there.
 *
 *   node scripts/qa/contact-print.mjs [--url http://localhost:3000] [--scale 2]
 *
 * Writes build/3d/character/P/contact_clay/print.png. Run it again when the résumé changes.
 */
import { mkdir } from 'node:fs/promises';
import { join } from 'node:path';

import { ROOT, args, launch } from './lib.mjs';

const opts = args();
const dir = join(ROOT, 'build', '3d', 'character', 'P', 'contact_clay');
await mkdir(dir, { recursive: true });
const { browser } = await launch({ gpu: false });
const page = await (await browser.newContext({ viewport: { width: 900, height: 1200 }, deviceScaleFactor: Number(opts.scale ?? 2) })).newPage();
await page.goto(`${opts.url}/resume/?embed`);
await page.evaluate(() => window.__resume.ready);
const sheet = page.locator('.sheet').first();
console.log(await sheet.boundingBox());
await sheet.screenshot({ path: join(dir, 'print.png') });
await browser.close();
