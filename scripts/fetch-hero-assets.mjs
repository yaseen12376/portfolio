/**
 * Download the CC0 maps the Blender hero (scripts/blender/hero/) is shaded
 * with, into build/assets/hero/ (git-ignored), checked against Poly Haven's
 * md5s, and record what was fetched in build/assets/hero/manifest.json.
 *
 * Unlike scripts/fetch-assets.mjs, which only needs diffuse colour for the
 * baked dioramas, the hero is rendered in Cycles up close, so it takes the
 * normal and roughness maps too. Colour is mostly set in the shader (the
 * velvet is recoloured purple, the fleece maroon), so the diffuse maps are
 * used as variation masks, not as colour.
 *
 *   node scripts/fetch-hero-assets.mjs [--force]
 */
import { createHash } from 'node:crypto';
import { existsSync } from 'node:fs';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';

const ROOT = resolve(import.meta.dirname, '..');
const OUT = resolve(ROOT, 'build', 'assets', 'hero');
const force = process.argv.includes('--force');
const UA = { 'User-Agent': 'portfolio-asset-fetch' };
const RES = '2k';

/** Poly Haven texture id -> which maps the hero uses, and what for. */
const TEXTURES = {
  velour_velvet: { maps: ['Diffuse', 'nor_gl', 'Rough'], use: 'box lining (recoloured violet)' },
  knitted_fleece: { maps: ['Diffuse', 'nor_gl', 'Rough'], use: 'turtleneck sweater (recoloured maroon)' },
  bi_stretch: { maps: ['Diffuse', 'nor_gl', 'Rough'], use: 'trousers (recoloured charcoal)' },
  brown_leather: { maps: ['nor_gl', 'Rough'], use: 'shoe leather grain' },
};
const HDRIS = { studio_small_09: 'reflections in the metal and lacquer' };

const api = async (p) => {
  const r = await fetch(`https://api.polyhaven.com/${p}`, { headers: UA });
  if (!r.ok) throw new Error(`${p}: ${r.status}`);
  return r.json();
};
const md5 = (b) => createHash('md5').update(b).digest('hex');

async function get(file, path) {
  let buf = existsSync(path) && !force ? await readFile(path) : null;
  if (buf && md5(buf) === file.md5) return { buf, cached: true };
  const r = await fetch(file.url, { headers: UA });
  if (!r.ok) throw new Error(`${file.url}: ${r.status}`);
  buf = Buffer.from(await r.arrayBuffer());
  if (md5(buf) !== file.md5) throw new Error(`${path}: md5 mismatch`);
  await mkdir(dirname(path), { recursive: true });
  await writeFile(path, buf);
  return { buf, cached: false };
}

const manifest = { source: 'Poly Haven', license: 'CC0', res: RES, textures: {}, hdris: {} };

for (const [id, { maps, use }] of Object.entries(TEXTURES)) {
  const [files, info] = await Promise.all([api(`files/${id}`), api(`info/${id}`)]);
  const entry = {
    use,
    name: info.name,
    authors: Object.keys(info.authors ?? {}),
    // Real-world size of one tile, in metres: the shaders scale by it.
    size: (info.dimensions ?? [1000, 1000]).map((mm) => +(mm / 1000).toFixed(4)),
    page: `https://polyhaven.com/a/${id}`,
    maps: {},
  };
  for (const map of maps) {
    const f = files[map]?.[RES]?.jpg;
    if (!f) throw new Error(`${id}: no ${RES} ${map} jpg`);
    const rel = `${id}/${id}_${map}_${RES}.jpg`;
    const { buf, cached } = await get(f, resolve(OUT, rel));
    console.log(`${cached ? 'cached ' : 'fetched'} ${rel} (${(buf.length / 1024).toFixed(0)} KB)`);
    entry.maps[map] = rel;
  }
  manifest.textures[id] = entry;
}

for (const [id, use] of Object.entries(HDRIS)) {
  const [files, info] = await Promise.all([api(`files/${id}`), api(`info/${id}`)]);
  const f = files.hdri?.[RES]?.hdr;
  if (!f) throw new Error(`${id}: no ${RES} hdr`);
  const rel = `${id}/${id}_${RES}.hdr`;
  const { buf, cached } = await get(f, resolve(OUT, rel));
  console.log(`${cached ? 'cached ' : 'fetched'} ${rel} (${(buf.length / 1048576).toFixed(1)} MB)`);
  manifest.hdris[id] = { use, name: info.name, authors: Object.keys(info.authors ?? {}), page: `https://polyhaven.com/a/${id}`, file: rel };
}

await writeFile(resolve(OUT, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
console.log(`wrote ${resolve(OUT, 'manifest.json')}`);
