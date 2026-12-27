/**
 * The tab's icon: his face, out of the Hero's own pictures on the real page (dev server).
 *
 *   node scripts/make-tab-faces.mjs [--out build/assets/character/tab] [--big <dir>: also as they are, before they are made small]
 *
 *   awake  looking at you    aside  off to one side (you left the tab)    drowsy  lids half down    asleep  shut
 */
import { mkdir } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import sharp from 'sharp';

import { ROOT, args, launch } from './qa/lib.mjs';

const o = args();
const out = resolve(ROOT, o.out ?? 'build/assets/character/tab');
const N = 64;
// His glasses are what he is known by: they fill it from side to side.
const BOX = { up: 1.14, down: 1.16 }; // from the middle of his glasses, of how high they are: his hair to under his mouth (his hand stays out of it)
const FACES = { awake: { x: 0, y: 0, lid: 0 }, aside: { x: 1, y: 0.05, lid: 0 }, drowsy: { x: 0, y: 0.3, lid: 2 }, asleep: { x: 0, y: 0.45, lid: 3 } };

await mkdir(out, { recursive: true });
if (o.big) await mkdir(resolve(ROOT, o.big), { recursive: true });
const { browser } = await launch();
const page = await (await browser.newContext({ viewport: { width: 1920, height: 1080 } })).newPage();
await page.goto(`${o.url}/`);
await page.waitForFunction(() => !!window.__hero?.looker?.crops.top?.every(Boolean) && !document.querySelector('#preloader'), null, { timeout: 120000 });
const eyes = await page.evaluate(() => window.__hero.layers.info.look.places.top.eyes);
for (const [name, look] of Object.entries(FACES)) {
  const png = await page.evaluate(([l]) => {
    const { him, looker, layers } = window.__hero;
    him.draw(layers.sets.get(60).him, { place: 'top', x: l.x, y: l.y, crops: looker.crops.top, lid: l.lid }, null);
    return him.canvas.toDataURL('image/png').split(',')[1]; // (in the same breath: the canvas doesn't keep what is drawn)
  }, [look]);
  const pic = sharp(Buffer.from(png, 'base64'));
  const { width } = await pic.metadata();
  const s = width / 1920;
  const [x, y, w, h] = eyes.map((v) => v * s);
  const side = Math.round(h * (BOX.up + BOX.down));
  const at = { left: Math.round(x + w / 2 - side / 2), top: Math.round(y + h / 2 - h * BOX.up), width: side, height: side };
  // Lit for a dark hall; on a strip of tabs it needs the lift.
  const face = await sharp({ create: { width: side, height: side, channels: 3, background: '#4a3486' } })
    .composite([{ input: await pic.extract(at).png().toBuffer() }]).png().toBuffer();
  if (o.big) await sharp(face).toFile(resolve(ROOT, o.big, `${name}.png`));
  const mask = Buffer.from(`<svg width="${N}" height="${N}"><rect width="${N}" height="${N}" rx="${N * 0.24}" fill="#fff"/></svg>`);
  const small = await sharp(face).resize(N, N, { kernel: 'lanczos3' }).linear(1.27, 5).modulate({ saturation: 1.1 }).toBuffer();
  const { size } = await sharp(small).ensureAlpha().composite([{ input: mask, blend: 'dest-in' }]).png({ compressionLevel: 9 }).toFile(join(out, `${name}.png`));
  console.log(name, size, 'bytes');
}
await browser.close();
