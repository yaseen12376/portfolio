/**
 * The relief and finish of the models' surfaces, from their scans
 * (build/assets, scripts/fetch-assets.mjs) into pictures the page can carry
 * (src/three/finish.js): one grey sheet, a row to each scan and three squares
 * to a row: how the surface leans along the picture, how it leans up it, and
 * its tone (a plain finish's light and dark) or its roughness (a photo's).
 * Grey, because a WebP halves the detail of anything it holds in colour.
 *
 * Each square is brought to the same strength, so that the numbers in
 * scripts/blender/finishes.json mean the same for every scan.
 */
import { createHash } from 'node:crypto';
import { existsSync } from 'node:fs';
import { mkdir, readFile, readdir, unlink, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

import sharp from 'sharp';

/** How far from the middle the squares go, in parts of one: slopes of a tangent 0.2 on average, tones of 15 %. */
const SPREAD = 0.2;

async function grid(file, px, grey) {
  const img = sharp(file).resize(px, px, { fit: 'fill', kernel: 'lanczos3' }).removeAlpha();
  const { data, info } = await (grey ? img.greyscale() : img.toColourspace('srgb')).raw().toBuffer({ resolveWithObject: true });
  return { data, n: info.channels };
}

/** One scan's three squares, px by px each. */
async function squares({ normal, third }, px) {
  const n = await grid(normal, px, false);
  const t = third ? await grid(third, px, true) : null;
  const count = px * px;
  const a = new Float32Array(count);
  const b = new Float32Array(count);
  let sum = 0;
  let ma = 0;
  let mb = 0;
  for (let i = 0; i < count; i++) {
    const x = n.data[i * n.n] / 127.5 - 1;
    const y = n.data[i * n.n + 1] / 127.5 - 1;
    const z = Math.max(0.2, n.data[i * n.n + 2] / 127.5 - 1);
    ma += a[i] = x / z;
    mb += b[i] = y / z;
  }
  ma /= count;
  mb /= count;
  for (let i = 0; i < count; i++) sum += (a[i] -= ma) ** 2 + (b[i] -= mb) ** 2;
  const gain = SPREAD / Math.max(1e-4, Math.sqrt(sum / count / 2));
  const c = new Float32Array(count);
  if (t) {
    let mean = 0;
    for (let i = 0; i < count; i++) mean += t.data[i * t.n];
    mean /= count;
    let dev = 0;
    for (let i = 0; i < count; i++) dev += (c[i] = t.data[i * t.n] / mean - 1) ** 2;
    const g = SPREAD / Math.max(1e-3, Math.sqrt(dev / count));
    for (let i = 0; i < count; i++) c[i] *= g;
  }
  const byte = (v) => Math.round(127.5 + 127.5 * Math.max(-1, Math.min(1, v)));
  return [a.map((v) => v * gain), b.map((v) => v * gain), c].map((s) => Uint8Array.from(s, byte));
}

async function sheet(scans, px, quality) {
  const W = px * 3;
  const out = Buffer.alloc(W * px * scans.length, 128);
  const all = await Promise.all(scans.map((s) => squares(s, px)));
  all.forEach((three, row) =>
    three.forEach((sq, k) => {
      for (let y = 0; y < px; y++) out.set(sq.subarray(y * px, (y + 1) * px), (row * px + y) * W + k * px);
    })
  );
  return sharp(out, { raw: { width: W, height: px * scans.length, channels: 1 } }).webp({ quality, effort: 6 }).toBuffer();
}

/** The finishes' sheet, shared by every model and named by its content; what the page needs to know of it. */
export async function finishPack(ROOT) {
  const spec = JSON.parse(await readFile(join(ROOT, 'scripts/blender/finishes.json'), 'utf8'));
  const assets = join(ROOT, 'build', 'assets');
  const { materials } = JSON.parse(await readFile(join(assets, 'manifest.json'), 'utf8'));
  const scans = [...new Set(Object.values(spec.finishes).map((f) => f.scan).filter(Boolean))];
  const bytes = await sheet(scans.map((id) => ({ normal: join(assets, materials[id].maps.NormalGL), third: join(assets, materials[id].maps.Color) })), spec.px, 48);
  const dir = join(ROOT, 'public', '3d', '_shared');
  const file = `finish-${createHash('sha1').update(bytes).digest('hex').slice(0, 10)}.webp`;
  await mkdir(dir, { recursive: true });
  if (!existsSync(join(dir, file))) await writeFile(join(dir, file), bytes);
  return {
    bytes: bytes.length,
    entry: {
      file: `/3d/_shared/${file}`,
      px: spec.px,
      rows: scans.length,
      // [row (-1: smooth), metres to a repeat, relief, tone, roughness, shine, metal, glow], by the number a surface carries.
      list: Object.values(spec.finishes).map((f) => [f.scan ? scans.indexOf(f.scan) : -1, f.size ?? 1, f.relief ?? 0, f.tone ?? 0, f.rough ?? 1, f.shine ?? 0, f.metal ?? 0, f.glow ?? 0]),
    },
  };
}

/** The sheets of earlier builds that no model asks for any more: gone. */
export async function dropOldPacks(ROOT) {
  const pub = join(ROOT, 'public', '3d');
  const used = new Set();
  for (const d of await readdir(pub, { withFileTypes: true })) {
    const f = join(pub, d.name, 'scene.json');
    if (d.isDirectory() && existsSync(f)) used.add(JSON.parse(await readFile(f, 'utf8')).finish?.file?.split('/').pop());
  }
  for (const f of await readdir(join(pub, '_shared'))) if (/^finish-[0-9a-f]{10}\.webp$/.test(f) && !used.has(f)) await unlink(join(pub, '_shared', f));
}

/** The relief of one model's photo textures, a row each; `materials` gets what goes with them. Null without any. */
export async function reliefPack(ROOT, materials, to) {
  const spec = JSON.parse(await readFile(join(ROOT, 'scripts/blender/finishes.json'), 'utf8'));
  const assets = join(ROOT, 'build', 'assets');
  const { textures } = JSON.parse(await readFile(join(assets, 'manifest.json'), 'utf8'));
  const rows = [];
  for (const [name, m] of Object.entries(materials)) {
    const id = name.replace(/^tiled_/, '').replace(/_\d+$/, '');
    const look = spec.tiles[id];
    if (!look || !textures[id]?.normal) continue;
    if (!rows.includes(id)) rows.push(id);
    m.relief = [rows.indexOf(id), look.relief, look.shine];
  }
  if (!rows.length) return null;
  const bytes = await sheet(rows.map((id) => ({ normal: join(assets, textures[id].normal), third: textures[id].rough ? join(assets, textures[id].rough) : null })), spec.px, 50);
  await writeFile(to, bytes);
  return { bytes: bytes.length, entry: { file: 'relief.webp', px: spec.px, rows: rows.length } };
}
