/**
 * Download what the new character is built from into build/assets/character/
 * (git-ignored), and record source, license and size in manifest.json there.
 * Everything is CC0. Poly Haven files are checked against its md5s; the
 * Blender Studio bundle has no published checksum, so its exact size is.
 *
 *   node scripts/blender/character/fetch.mjs [--force]
 */
import { createHash } from 'node:crypto';
import { existsSync } from 'node:fs';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';

const OUT = resolve(import.meta.dirname, '..', '..', '..', 'build', 'assets', 'character');
const force = process.argv.includes('--force');
const UA = { 'User-Agent': 'asset-fetch' };
const MAPS = ['Diffuse', 'nor_gl', 'Rough', 'Displacement'];

const TEXTURES = {
  knitted_fleece: 'turtleneck sweater',
  caban: 'wool jacket',
  poly_wool_herringbone: 'trousers',
  brown_leather: 'shoes',
};
const HDRIS = { photo_studio_loft_hall: 'neutral studio light' };
const BUNDLE = {
  file: 'bundle/human-base-meshes-bundle-v1.4.1.zip',
  url: 'https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip',
  size: 50643039,
};

const api = async (p) => {
  const r = await fetch(`https://api.polyhaven.com/${p}`, { headers: UA });
  if (!r.ok) throw new Error(`${p}: ${r.status}`);
  return r.json();
};
const md5 = (b) => createHash('md5').update(b).digest('hex');

async function get(rel, url, check) {
  const path = resolve(OUT, rel);
  if (existsSync(path) && !force && check(await readFile(path))) return console.log('have', rel);
  const r = await fetch(url, { headers: UA });
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const b = Buffer.from(await r.arrayBuffer());
  if (!check(b)) throw new Error(`${rel}: does not match its published checksum or size`);
  await mkdir(dirname(path), { recursive: true });
  await writeFile(path, b);
  console.log('got ', rel, `${(b.length / 1e6).toFixed(1)} MB`);
}

const manifest = { license: 'CC0', files: [] };
const jobs = [get(BUNDLE.file, BUNDLE.url, (b) => b.length === BUNDLE.size)];
manifest.files.push({ name: 'Human Base Meshes v1.4.1', by: 'Blender Studio', use: 'heads, bodies, hands, eyes', ...BUNDLE });
for (const [id, use] of Object.entries(TEXTURES)) {
  const f = await api(`files/${id}`);
  const info = await api(`info/${id}`);
  for (const m of MAPS) {
    const e = f[m]?.['4k']?.jpg;
    if (e) jobs.push(get(`${id}/${id}_${m}_4k.jpg`, e.url, (b) => md5(b) === e.md5));
  }
  manifest.files.push({ name: id, by: Object.keys(info.authors ?? {}), use, page: `https://polyhaven.com/a/${id}`, dimensions_mm: info.dimensions });
}
for (const [id, use] of Object.entries(HDRIS)) {
  const e = (await api(`files/${id}`)).hdri['4k'].hdr;
  jobs.push(get(`${id}/${id}_4k.hdr`, e.url, (b) => md5(b) === e.md5));
  manifest.files.push({ name: id, use, page: `https://polyhaven.com/a/${id}` });
}
await Promise.all(jobs);
await writeFile(resolve(OUT, 'manifest.json'), JSON.stringify(manifest, null, 2));
