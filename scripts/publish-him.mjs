/**
 * Puts the character's pictures where the site takes them from: public/him/.
 *
 *   node scripts/publish-him.mjs [hero about …]      (all of them, or these)
 *
 * The packers (scripts/blender/character/anim/pack_*.py,
 * make-tab-faces.mjs) write to build/assets/character/, which is not in the
 * repository. Most of it goes over as it is. Rows of single pictures (the
 * Hero, About, his looks) go a second to a file (src/character/clip-parts.js):
 * one download each would be some 2,400 of them a visit. The page reads them
 * with src/character/pics.js.
 */
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { filled } from './lib/filled.mjs';
import { PART, halfFirst, pack, partName } from '../src/character/clip-parts.js';

const FROM = resolve('build/assets/character');
const TO = resolve('public/him');

const copy = (from, to) => {
  mkdirSync(dirname(join(TO, to)), { recursive: true });
  cpSync(join(FROM, from), join(TO, to), { recursive: true });
};

/** Pictures (paths under FROM, in their order) -> <to>/p24_00.bin … */
function row(files, to) {
  if (!files.length) throw new Error(`${to}: no pictures`);
  mkdirSync(join(TO, to), { recursive: true });
  for (let p = 0; p * PART < files.length; p++) {
    writeFileSync(join(TO, to, partName(p)), Buffer.concat(pack(files.slice(p * PART, (p + 1) * PART).map((f) => readFileSync(join(FROM, f))))));
  }
}

/** The pictures of a folder that are called name_0001.webp and on (from 1, none missing unless `gaps`). */
function pictures(dir, name = 'f', { first = 1, gaps = false } = {}) {
  const files = readdirSync(join(FROM, dir)).filter((f) => new RegExp(`^${name}_\\d{4}\\.webp$`).test(f)).sort();
  if (!gaps) files.forEach((f, i) => {
    if (Number(f.slice(-9, -5)) !== first + i) throw new Error(`${dir}: ${name} ${first + i} is missing`);
  });
  return files.map((f) => `${dir}/${f}`);
}

/** Where each picture of a row holds something, in all its sizes (rows: the same pictures, the largest first). */
async function parts(...rows) {
  const out = [];
  const next = async () => {
    while (out.length < rows[0].length) {
      const i = out.push(null) - 1;
      out[i] = await filled(rows.map((r) => join(FROM, r[i])));
    }
  };
  await Promise.all(Array.from({ length: 6 }, next));
  return out;
}

const SECTIONS = {
  async hero() {
    const info = JSON.parse(readFileSync(join(FROM, 'hero/hero.json'), 'utf8'));
    const { opening, count, look } = info;
    const layer = (k, size) => pictures(`hero/${size}${k}`, 'f', { first: k === 'him' ? 1 : opening + 1 });
    // The room at half its width, where that is all there is to see (anim/pack_hero_small.py).
    const least = (f) => (existsSync(join(FROM, f.replace('hero/', 'hero/half/'))) ? f.replace('hero/', 'hero/half/') : f);
    for (const size of ['', 'small/']) {
      const [him, set, front] = ['him', 'set', 'front'].map((k) => layer(k, size));
      const order = size ? halfFirst(count - opening) : set.map((_, i) => i);
      row([...him.slice(0, opening), ...order.map((k) => him[opening + k])], `hero/${size}him`);
      row(order.map((k) => (size ? set[k] : least(set[k]))), `hero/${size}set`);
      row(order.map((k) => front[k]), `hero/${size}front`);
      for (const k of ['look', ...Object.keys(look.clips)]) row(pictures(`hero/${size}${k}`), `hero/${size}${k}`);
      // Where he comes to rest, on its own: with reduced motion that is all there is.
      Object.entries({ him: him[opening], set: set[0], front: front[0] }).forEach(([k, f]) => copy(f, `hero/${size}still/${k}.webp`));
    }
    for (const k of ['him', 'set', 'front']) row(pictures(`hero/tiny/${k}`, 'f', { first: opening + 1 }), `hero/tiny/${k}`);
    for (const [k, p] of Object.entries(look.places)) for (const f of p.arm ? ['flow', 'arm'] : ['flow']) copy(`hero/look/${f}_${k}.webp`, `hero/look/${f}_${k}.webp`);
    for (const f of ['seen_end.webp', 'poster.webp']) copy(`hero/${f}`, `hero/${f}`);
    // The room fills its picture; he and what is in front of him are mostly nothing, and that is not worth sending to the graphics card.
    // How its layers go from one step to the next (scripts/hero_between.py).
    for (const k of ['set', 'him', 'front']) copy(`hero/between_${k}.webp`, `hero/between_${k}.webp`);
    const between = JSON.parse(readFileSync(join(FROM, 'hero/between.json'), 'utf8'));
    const [him, front] = await Promise.all(['him', 'front'].map((k) => parts(layer(k, ''), layer(k, 'small/'))));
    writeFileSync(join(TO, 'hero/hero.json'), JSON.stringify({ ...info, filled: { him, front }, between }));
  },
  about() {
    const { pieces, look } = JSON.parse(readFileSync(join(FROM, 'about/about.json'), 'utf8'));
    for (const [k, { count, over }] of Object.entries(pieces)) {
      const him = pictures('about/him', k);
      if (him.length !== count) throw new Error(`about: ${him.length} of ${count} pictures of ${k}`);
      row(him, `about/him/${k}`);
      if (over.length) row(over.map((i) => `about/over/${k}_${String(i + 1).padStart(4, '0')}.webp`), `about/over/${k}`); // (only where something of him is in front of the word)
      if (k === 'about') copy(him.at(-1), 'about/still.webp');
    }
    row(pictures('about/look'), 'about/look');
    for (const k of Object.keys(look.places)) copy(`about/look/flow_${k}.webp`, `about/look/flow_${k}.webp`);
    for (const f of ['about.json', 'cam.json', 'cam.mp4', 'cam.webm', 'cam.webp', 'room']) copy(`about/${f}`, `about/${f}`);
  },
  toolkit() {
    for (const f of readdirSync(join(FROM, 'toolkit')).filter((f) => f !== 'look')) copy(`toolkit/${f}`, `toolkit/${f}`);
    row(pictures('toolkit/look'), 'toolkit/look');
    for (const f of ['flow_ready.webp', 'ready.webp']) copy(`toolkit/look/${f}`, `toolkit/look/${f}`);
  },
  shelf() {
    // (glass/: what the old films of the jars let through of him. They are live now, and see-through.)
    for (const f of readdirSync(join(FROM, 'shelf')).filter((f) => f !== 'glass')) copy(`shelf/${f}`, `shelf/${f}`);
  },
  ...Object.fromEntries(['case', 'contact', 'experience', 'stage', 'tab', 'work', 'work-constructsafe', 'work-finmind'].map((k) => [k, () => copy(k, k)])),
};

const asked = process.argv.slice(2);
for (const k of asked.length ? asked : Object.keys(SECTIONS)) {
  if (!SECTIONS[k]) throw new Error(`no such section: ${k}`);
  if (!existsSync(join(FROM, k))) throw new Error(`nothing to publish in ${join(FROM, k)}`);
  rmSync(join(TO, k), { recursive: true, force: true });
  await SECTIONS[k]();
  let [n, size, most] = [0, 0, 0];
  for (const f of readdirSync(join(TO, k), { recursive: true, withFileTypes: true })) {
    if (!f.isFile()) continue;
    const s = statSync(join(f.parentPath, f.name)).size;
    [n, size, most] = [n + 1, size + s, Math.max(most, s)];
  }
  console.log(`${k.padEnd(11)} ${String(n).padStart(4)} files ${(size / 1e6).toFixed(1).padStart(6)} MB, the largest ${(most / 1e6).toFixed(1)} MB`);
  if (most > 95e6) throw new Error('GitHub takes no file over 100 MB');
}
