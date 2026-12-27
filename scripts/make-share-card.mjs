/**
 * The picture a shared link shows (1200 x 630): the Hero itself, from the real page (dev server), with his name, what he does, and nothing to click.
 *
 *   node scripts/make-share-card.mjs [--out public/og-image.jpg]
 */
import { mkdir } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';

import sharp from 'sharp';

import { ROOT, args, launch } from './qa/lib.mjs';

const o = args();
const out = resolve(ROOT, o.out ?? 'public/og-image.jpg');
const [W, H] = [1200, 630];
await mkdir(dirname(out), { recursive: true });
const { browser } = await launch();
const page = await (await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 2 })).newPage();
await page.goto(`${o.url}/`);
await page.waitForFunction(() => window.__hero?.layers?.shown === 60 && !!window.__hero.looker && !document.querySelector('#preloader'), null, { timeout: 120000 });
await page.waitForTimeout(1500);
// A card is shown at half its size or less: his name, one line that can still be read there, and him.
await page.addStyleTag({ content: `
  header, nav, .hero-ctas, .hero-figures, .hero-meta, .cameo-bubble, [class*="skip"] { display: none !important; }
  .hero-copy { left: 48px !important; top: 372px !important; bottom: auto !important; width: 520px !important; max-width: none !important; position: absolute !important; }
  .hero-sub { font-size: 30px !important; line-height: 1.34 !important; max-width: none !important; color: #e6e3f2 !important; text-wrap: balance; }` });
await page.evaluate(() => { const p = document.querySelector('.hero-sub'); p.innerHTML = p.textContent.trim().replace(/^(.*?engineer\.) /, '$1<br>'); });
await page.waitForTimeout(600);
const big = await page.screenshot();
await sharp(big).resize(W, H, { kernel: 'lanczos3' }).jpeg({ quality: 90, chromaSubsampling: '4:4:4', mozjpeg: true }).toFile(out);
await browser.close();
