/**
 * Packs the live face's files for the build (vite.config.js livePack), from
 * what Blender wrote into public/hero/live. The other half, and why:
 * src/hero-live/packed.js. Every file is unpacked again here and has to be
 * the same to the last byte, or the build stops.
 *
 * Left out, for the page never shows them: the hair cards (each has its
 * strands, strands.js, which hide them) and the open hands (only the wave
 * opens one, and on the page the wave is a rendered clip).
 */
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { promisify } from 'node:util';
import { constants, deflateRaw } from 'node:zlib';
import sharp from 'sharp';

import { PLANES, RAW, RGBE, SHORTS, STEPS, STRANDS, fold, guess, packedName, unpack } from '../../src/hero-live/packed.js';

const deflater = promisify(deflateRaw);
const deflate = (b, strategy, level = 9) => deflater(b, { level, memLevel: 9, strategy });
const { Z_DEFAULT_STRATEGY, Z_FILTERED } = constants;

// ------------------------------------------------------------ each way of storing

const planes = (b, stride, steps) => {
  const n = b.length / stride;
  const out = new Uint8Array(b.length);
  for (let s = 0, k = 0; s < stride; s++) for (let i = 0, o = s, v = 0; i < n; i++, o += stride) { out[k++] = steps ? b[o] - v : b[o]; v = b[o]; }
  return out;
};
const short = (b, i) => b[2 * i] | (b[2 * i + 1] << 8);
/** Folded numbers, the high bytes before the low ones. */
const halves = (n, each) => {
  const out = new Uint8Array(2 * n);
  let k = 0;
  each((v) => { const f = fold(v & 65535); out[k] = f >> 8; out[n + k++] = f & 255; });
  return out;
};
const shorts = (b, numbers) => halves(b.length / 2, (put) => {
  const items = b.length / 2 / numbers;
  for (let c = 0; c < numbers; c++) for (let i = 0, v = 0; i < items; i++) { const x = short(b, i * numbers + c); put(x - v); v = x; }
});
const strands = (b, points, by) => halves(b.length / 2, (put) => {
  const hair = points * 3;
  const hairs = b.length / 2 / hair;
  for (let p = 0; p < points; p++) for (let c = 0; c < 3; c++) for (let i = 0, o = p * 3 + c, last = 0; i < hairs; i++, o += hair) {
    const x = short(b, o);
    const v = p > 1 ? x - 2 * short(b, o - 3) + short(b, o - 6) : p ? x - short(b, o - 3) : x;
    put(by ? v - last : v);
    last = v;
  }
});
const rgbe = (b, w, h) => {
  const out = new Uint8Array(b.length);
  let k = 0;
  for (const c of [1, 0, 2, 3]) {
    const plane = new Uint8Array(w * h);
    for (let i = 0; i < w * h; i++) plane[i] = c === 0 || c === 2 ? b[4 * i + c] - b[4 * i + 1] : b[4 * i + c];
    for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) out[k++] = plane[i] - guess(x ? plane[i - 1] : 0, y ? plane[i - w] : 0, x && y ? plane[i - w - 1] : 0);
  }
  return out;
};

/** The shortest of some ways to store `b`: [[how, bytes, ...shape], the bytes to deflate]. */
async function shortest(b, ways) {
  const all = [[[RAW, b.length], b], ...ways];
  // (Which one is shortest shows at a quick level too.)
  const sizes = await Promise.all(all.map(async (w) => (await deflate(w[1], Z_DEFAULT_STRATEGY, 3)).length));
  return all[sizes.indexOf(Math.min(...sizes))];
}

async function put(parts) {
  const head = Buffer.from(JSON.stringify({ parts: parts.map(([p]) => p) }));
  const size = Buffer.alloc(4);
  size.writeUInt32LE(head.length);
  const body = Buffer.concat(parts.map(([, b]) => b));
  const [a, b] = await Promise.all([deflate(body, Z_DEFAULT_STRATEGY), deflate(body, Z_FILTERED)]);
  return Buffer.concat([size, head, a.length <= b.length ? a : b]);
}

// ------------------------------------------------------------ each kind of file

function light(b) {
  const at = b.indexOf('\n', b.indexOf('\n\n') + 2) + 1;
  const [, h, w] = /-Y (\d+) \+X (\d+)\n$/.exec(b.subarray(0, at).toString('latin1')).map(Number);
  if (b.length - at !== 4 * w * h) throw new Error('a light map that is not plain RGBE');
  return [[[RAW, at], b.subarray(0, at)], [[RGBE, b.length - at, w, h], rgbe(b.subarray(at), w, h)]];
}

function hair(b, { count, points }) {
  const at = count * points * 6;
  const radius = b.subarray(at);
  return Promise.all([
    shortest(b.subarray(0, at), [0, 1].map((by) => [[STRANDS, at, points, by], strands(b.subarray(0, at), points, by)])),
    shortest(radius, [[[PLANES, radius.length, 2 * points], planes(radius, 2 * points)], [[SHORTS, radius.length, points], shorts(radius, points)]]),
  ]);
}

const floats = (b, numbers) => Promise.all([shortest(b, [[[PLANES, b.length, 4 * numbers], planes(b, 4 * numbers)], [[STEPS, b.length, 4 * numbers], planes(b, 4 * numbers, true)]])]);

const BYTES = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
const NUMBERS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };

/** hero.glb without the meshes `out` says no to: everything that only they used goes, the rest stays as it was. */
function without(glb, out) {
  const size = glb.readUInt32LE(12);
  const g = JSON.parse(glb.subarray(20, 20 + size));
  const bin = glb.subarray(28 + size);
  for (const n of g.nodes) if (n.mesh !== undefined && out(n.name)) { delete n.mesh; delete n.skin; n.gone = true; }
  const gone = new Set(g.nodes.flatMap((n, i) => (n.gone && !n.children?.length ? [i] : [])));
  for (const list of [...g.nodes, ...g.scenes.map((s) => ({ get children() { return s.nodes; }, set children(v) { s.nodes = v; } }))]) {
    if (!list.children?.some((c) => gone.has(c))) continue;
    list.children = list.children.filter((c) => !gone.has(c));
    if (!list.children.length) delete list.children;
  }
  for (const n of g.nodes) delete n.gone;
  // Keep what is used, in its order, under its new number.
  const keep = (key, used) => {
    const to = new Map();
    g[key] = (g[key] ?? []).filter((_, i) => used.has(i) && to.set(i, to.size));
    return (i) => to.get(i);
  };
  const all = (f) => { const s = new Set(); f((i) => i !== undefined && s.add(i)); return s; };
  const mesh = keep('meshes', all((add) => g.nodes.forEach((n) => add(n.mesh))));
  for (const n of g.nodes) if (n.mesh !== undefined) n.mesh = mesh(n.mesh);
  const prims = g.meshes.flatMap((m) => m.primitives);
  const material = keep('materials', all((add) => prims.forEach((p) => add(p.material))));
  for (const p of prims) if (p.material !== undefined) p.material = material(p.material);
  const slots = [];
  (function find(o) { for (const [k, v] of Object.entries(o)) if (v && typeof v === 'object') { if (/Texture$/.test(k) && 'index' in v) slots.push(v); find(v); } })(g.materials);
  const texture = keep('textures', all((add) => slots.forEach((s) => add(s.index))));
  for (const s of slots) s.index = texture(s.index);
  const sources = g.textures.flatMap((t) => [t, ...Object.values(t.extensions ?? {})]).filter((s) => s.source !== undefined);
  const image = keep('images', all((add) => sources.forEach((s) => add(s.source))));
  for (const s of sources) s.source = image(s.source);
  const sets = [...prims.flatMap((p) => [p.attributes, ...(p.targets ?? [])])];
  const accessor = keep('accessors', all((add) => {
    prims.forEach((p) => add(p.indices));
    sets.forEach((s) => Object.values(s).forEach(add));
    (g.skins ?? []).forEach((s) => add(s.inverseBindMatrices));
    (g.animations ?? []).forEach((a) => a.samplers.forEach((s) => (add(s.input), add(s.output))));
  }));
  for (const p of prims) if (p.indices !== undefined) p.indices = accessor(p.indices);
  for (const s of sets) for (const k in s) s[k] = accessor(s[k]);
  for (const s of g.skins ?? []) if (s.inverseBindMatrices !== undefined) s.inverseBindMatrices = accessor(s.inverseBindMatrices);
  for (const a of g.animations ?? []) for (const s of a.samplers) { s.input = accessor(s.input); s.output = accessor(s.output); }
  const holds = [...g.images, ...g.accessors, ...g.accessors.flatMap((a) => (a.sparse ? [a.sparse.indices, a.sparse.values] : []))].filter((h) => h.bufferView !== undefined);
  const old = g.bufferViews;
  const view = keep('bufferViews', all((add) => holds.forEach((h) => add(h.bufferView))));
  for (const h of holds) h.bufferView = view(h.bufferView);
  if (old.some((v) => v.extensions || v.buffer)) throw new Error('hero.glb is laid out in a way this does not know');
  const pieces = [];
  let at = 0;
  for (const v of g.bufferViews) {
    const from = v.byteOffset ?? 0;
    const b = bin.subarray(from, from + v.byteLength);
    const fill = Buffer.alloc(-v.byteLength & 3);
    v.byteOffset = at;
    pieces.push(b, fill);
    at += b.length + fill.length;
  }
  g.buffers = [{ byteLength: at }];
  let json = Buffer.from(JSON.stringify(g));
  json = Buffer.concat([json, Buffer.alloc(-json.length & 3, ' ')]);
  const word = (...v) => { const b = Buffer.alloc(4 * v.length); v.forEach((x, i) => b.writeUInt32LE(x, 4 * i)); return b; };
  return Buffer.concat([word(0x46546c67, 2, 28 + json.length + at, json.length, 0x4e4f534a), json, word(at, 0x004e4942), ...pieces]);
}

/** A model: each run of numbers by its own kind; the pictures in it as they are. */
function model(glb) {
  const size = glb.readUInt32LE(12);
  const g = JSON.parse(glb.subarray(20, 20 + size));
  const start = 28 + size;
  const stride = new Map();
  for (const a of g.accessors) {
    if (a.bufferView !== undefined) stride.set(a.bufferView, g.bufferViews[a.bufferView].byteStride ?? BYTES[a.componentType] * NUMBERS[a.type]);
    if (a.sparse) { stride.set(a.sparse.indices.bufferView, BYTES[a.sparse.indices.componentType]); stride.set(a.sparse.values.bufferView, BYTES[a.componentType] * NUMBERS[a.type]); }
  }
  const parts = [[[RAW, start], glb.subarray(0, start)]];
  let at = start;
  for (const [i, v] of g.bufferViews.entries()) {
    const from = start + v.byteOffset;
    if (from > at) parts.push([[RAW, from - at], glb.subarray(at, from)]);
    const b = glb.subarray(from, from + v.byteLength);
    const s = stride.get(i);
    parts.push(s > 1 && b.length % s === 0 ? shortest(b, [[[PLANES, b.length, s], planes(b, s)], [[STEPS, b.length, s], planes(b, s, true)]]) : [[RAW, b.length], b]);
    at = from + v.byteLength;
  }
  if (at < glb.length) parts.push([[RAW, glb.length - at], glb.subarray(at)]);
  return Promise.all(parts);
}

// ------------------------------------------------------------ all of them

/** Changes when this file or its other half does: in the links, beside the version of the files themselves. */
export const packVersion = () => ['./live-pack.mjs', '../../src/hero-live/packed.js']
  .reduce((h, f) => h.update(readFileSync(new URL(f, import.meta.url))), createHash('sha256')).digest('hex').slice(0, 8);

/**
 * The page's files, packed: [name in public/hero/live, Buffer, bytes before].
 * @param {string} dir public/hero/live
 */
export async function packLive(dir) {
  const read = (f) => readFileSync(join(dir, f));
  const meta = JSON.parse(read('hero.json'));
  const drawn = new Set(Object.values(meta.strands).map((s) => s.file.replace(/^strands_|\.bin$/g, ''))); // (as character.js _strands pairs them)
  const unseen = (name) => { const p = meta.parts[name]; return !!p && (drawn.has(p.from) || (p.hidden && /hand_open/.test(name))); };
  const site = { ...meta, parts: Object.fromEntries(Object.entries(meta.parts).filter(([name]) => !unseen(name))) };
  const jobs = [
    ['hero.json', () => Buffer.from(JSON.stringify(site))],
    ...['clips.json', 'agx_punchy.json'].map((f) => [f, () => read(f)]),
    ['hero.glb', () => without(read('hero.glb'), unseen), model],
    ['agx_punchy.bin', () => read('agx_punchy.bin'), (b) => Promise.all([shortest(b, [[[SHORTS, b.length, 4], shorts(b, 4)]])])],
  ];
  for (const s of Object.values(meta.strands)) {
    // (After the points comes a random byte a hair, which nothing reads.)
    jobs.push([s.file, () => read(s.file).subarray(0, s.count * s.points * 8), (b) => hair(b, s)]);
    for (const f of [s.fx, s.skin]) if (f) jobs.push([f.file, () => read(f.file), (b) => floats(b, 3)]);
  }
  const eyes = Object.values(meta.eyes ?? {});
  const lights = [...Object.values(site.parts), ...eyes].flatMap((p) => Object.values(p.light ?? {}));
  for (const f of new Set(lights)) jobs.push([f, () => read(f), light]);
  const pictures = [...Object.values(site.parts).flatMap((p) => [p.ao, p.hair_shadow]), ...eyes.flatMap((e) => [e.color, e.lid]), 'plate_top.png', 'plate_end.png'];
  for (const f of new Set(pictures.filter(Boolean))) jobs.push([f, () => read(f), null]);

  return Promise.all(jobs.map(async ([name, source, how]) => {
    const b = source();
    const as = packedName(`/${name}`).slice(1);
    if (how === undefined) return [as, b, b.length];
    if (how) {
      const out = await put(await how(b));
      const back = Buffer.from(await unpack(new Uint8Array(out).buffer));
      if (!back.equals(b)) throw new Error(`${name}: not the same after unpacking`);
      return [as, out, b.length];
    }
    const pixels = (file) => sharp(file).removeAlpha().toColourspace('srgb').raw().toBuffer();
    const { isOpaque } = await sharp(b).stats();
    if (!isOpaque) throw new Error(`${name}: a picture with see-through parts`);
    const out = await sharp(b).removeAlpha().webp({ lossless: true, effort: 5 }).toBuffer();
    if (!(await pixels(out)).equals(await pixels(b))) throw new Error(`${name}: not the same picture`);
    return [as, out, b.length];
  }));
}
