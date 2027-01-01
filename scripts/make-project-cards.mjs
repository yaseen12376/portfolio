/**
 * The picture a shared case study shows (1200 x 630): its model in the hall, its name and what it is.
 * vite.config.js names it in the page at /work/<id>/. (The home page's own: scripts/make-share-card.mjs.)
 *
 *   node scripts/make-project-cards.mjs [ids...]      public/og/<id>.jpg
 */
import { mkdir } from 'node:fs/promises';
import { join } from 'node:path';

import sharp from 'sharp';

import { projects } from '../src/data/projects.js';
import { ROOT } from './lib/blender.mjs';
import { studio } from './lib/jar-film.mjs';

const [W, H] = [1200, 630];
const OUT = join(ROOT, 'public', 'og');
const ids = process.argv.slice(2);
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');

const CSS = `
  * { margin: 0; box-sizing: border-box; }
  body { position: relative; width: ${W}px; height: ${H}px; overflow: hidden; background: #0a0716; color: #f4f2fb; font-family: 'Geist Variable'; }
  .room { position: absolute; width: 1700px; left: -130px; top: -150px; }
  .shade { position: absolute; inset: 0; background: linear-gradient(90deg, rgb(7 5 16 / 0.93) 8%, rgb(7 5 16 / 0.8) 36%, rgb(7 5 16 / 0.06) 66%), linear-gradient(0deg, rgb(7 5 16 / 0.5), transparent 34%); }
  .glow { position: absolute; left: 560px; top: 410px; width: 660px; height: 210px; background: radial-gradient(closest-side, rgb(0 0 0 / 0.72), rgb(0 0 0 / 0.35) 55%, transparent); }
  .model { position: absolute; }
  .model.is-diorama { width: 748px; left: 474px; top: -62px; }
  .model.is-jar { width: 626px; left: 578px; top: -8px; }
  .is-jar + .text .rest { max-width: 520px; }
  .text { position: absolute; left: 56px; top: 0; bottom: 0; width: 520px; display: flex; flex-direction: column; justify-content: center; padding-bottom: 34px; }
  .kind { color: #b9a4ff; font: 500 21px/1 'Geist Mono Variable'; margin-bottom: 20px; }
  h1 { font: 700 var(--size)/0.96 'Big Shoulders Display Variable'; letter-spacing: -0.01em; text-wrap: balance; }
  .rest { margin-top: 10px; color: #c9c3de; font: 600 34px/1.06 'Big Shoulders Display Variable'; }
  .what { margin-top: 24px; max-width: 440px; color: #e6e3f2; font-size: 27px; line-height: 1.36; text-wrap: pretty; }
  .who { position: absolute; left: 56px; bottom: 40px; color: #c9c3de; font-size: 21px; font-weight: 500; }`;

const card = (p) => {
  const [head, ...rest] = p.title.split(':');
  const diorama = p.scene3d?.still;
  const src = diorama ? p.poster.replace('poster.webp', 'stage-sq.webp') : `/pieces/${p.piece.id}/poster-1080.webp`;
  // (As large as its length and its model's room let it be.)
  const size = head.length > 34 ? 62 : head.length > 20 ? 78 : head.length > 11 ? (diorama ? 84 : 92) : 112;
  return `<img class="room" src="/him/work/room/back.webp"><img class="room" src="/him/work/room/mid.webp"><div class="shade"></div><div class="glow"></div>
    <img class="model ${diorama ? 'is-diorama' : 'is-jar'}" src="${src}">
    <div class="text" style="--size: ${size}px"><p class="kind">${esc(p.kind)}</p><h1>${esc(head)}</h1>${rest.length ? `<p class="rest">${esc(rest.join(':').trim())}</p>` : ''}<p class="what">${esc(p.blurb ?? p.short)}</p></div>
    <p class="who">Sheik Ahmed Yaseen</p>`;
};

await mkdir(OUT, { recursive: true });
await studio(async (_, __, blank) => {
  const page = await blank({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
  await page.evaluate(() => Promise.all(['geist', 'geist-mono', 'big-shoulders-display'].map((f) => import(`/node_modules/@fontsource-variable/${f}/index.css`))));
  await page.addStyleTag({ content: CSS });
  for (const p of projects.filter((p) => !ids.length || ids.includes(p.id))) {
    await page.evaluate(async (html) => {
      document.body.innerHTML = html;
      await Promise.all([...document.images].map((i) => i.decode()));
      await Promise.all(['700 20px "Big Shoulders Display Variable"', '600 20px "Big Shoulders Display Variable"', '500 20px "Geist Mono Variable"', '400 20px "Geist Variable"'].map((f) => document.fonts.load(f)));
      await new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok)));
    }, card(p));
    const { size } = await sharp(await page.screenshot()).resize(W, H, { kernel: 'lanczos3' }).jpeg({ quality: 86, chromaSubsampling: '4:4:4', mozjpeg: true }).toFile(join(OUT, `${p.id}.jpg`));
    console.log(p.id.padEnd(20), Math.round(size / 1024), 'KB');
  }
});
