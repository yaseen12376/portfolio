/**
 * Hero-alive overlays -> public/hero/alive/.
 *
 * While the scroll rests on the hero's first or last frame, the page
 * (src/sections/hero-alive.js) draws small crops over that frame on the same
 * canvas: his eyes following the cursor and blinking on the face, and on the
 * full figure the head turning, a wave and a startle. build_hero.py renders
 * every overlay cell as a region of the hero frame with one thing changed
 * (clips.py, the hero-alive section), with the frame's own seed and samples,
 * so pixels the change doesn't touch come out as they are in the frame.
 * This script turns those renders into what the page loads:
 *
 *   1. A mask per set: where any of its cells differ from the frame under it
 *      (the hero frame, or for the end blinks the head turn they blink in),
 *      grown a little, feathered, and faded out at the region's edge. A
 *      region render's denoiser sees only the region, so its last few pixels
 *      differ from the frame even where nothing changed; the fade keeps them
 *      out, and keeping each crop to what moved keeps its own compression
 *      from showing as a patch on the frame's.
 *   2. Every crop pasted back into its full frame and the whole frame resized
 *      to the tier as encode-frames.mjs resizes the hero (sharp's default
 *      lanczos3, fit cover), then the rect cut out. A crop resized on its own
 *      would be sampled differently at its edges.
 *   3. One small opaque WebP per cell, and the set's mask once, as the alpha
 *      of a lossless mask.webp: the page draws each cell through it. (As
 *      every cell's own alpha, the same mask was over half of every file.)
 *      Not an atlas: the browser then owns decoding and sizes its cache to
 *      memory pressure (the reason frame-sequence.js uses <img>), where a
 *      4000 px atlas would sit decoded whole, ~30 MB for the eyes alone.
 *
 * Rects are multiples of 8 render pixels, so they are whole pixels at the
 * tiers' 3/4 and 1/2 scales and a crop lands exactly on its frame.
 *
 *   node scripts/encode-alive.mjs [--src dir] [--base dir] [--out dir]
 *        [--step 2] [--quality 85,78] [--debug dir]
 *
 * --src holds one folder per overlay clip (<clip>_hero, with cells.json and
 * f_####.png); --base the hero frames they sit on (f_0001.png, f_0180.png).
 * The wave and the startle ship every rendered drawing, 24 a second. --step 2
 * ships them on twos instead (12 a second), the old default; the user rejected
 * that as stepping next to the live face. --debug writes each mask and a
 * before/after strip.
 */
import sharp from 'sharp';
import { readFile, writeFile, mkdir, rm, readdir, stat } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { join } from 'node:path';

const arg = (k, d) => {
  const i = process.argv.indexOf(k);
  return i > 0 ? process.argv[i + 1] : d;
};
const SRC = arg('--src', '_source-frames/blender');
const BASE = arg('--base', join(SRC, 'hero_hero'));
const OUT = arg('--out', 'public/hero/alive');
const URL_BASE = arg('--url', '/' + OUT.replace(/\\/g, '/').replace(/^public\//, ''));
const STEP = Number(arg('--step', 1));
const DEBUG = arg('--debug', null);
const CONCURRENCY = 6;

// --quality D,M overrides the WebP quality per tier (desktop, mobile).
const [QD, QM] = String(arg('--quality', '85,78')).split(',').map(Number);
const TIERS = [
  { name: 'desktop', width: 1920, height: 1080, quality: QD },
  { name: 'mobile', width: 1280, height: 720, quality: QM },
];

// Render pixels. A difference under NOISE (0-255, on a 3x3 average) is
// sampling noise, not a change; the mask reaches GROW past what moved and
// fades over FEATHER; nothing within EDGE of the region's border is used.
const NOISE = 6;
const GROW = 6;
const FEATHER = 8;
const EDGE = 12;

// Masks: which cells say where a set may differ from what's under it.
//   ref 'neutral': the clip's own cell that changes nothing (cells.json
//   base_cell). It matches the hero frame inside the crop, but its edge
//   pixels were denoised without what lies outside the crop, as every
//   cell's were, so comparing with it finds only what a cell changed. (The
//   hero frame differs from every crop along the edges by up to 30 levels.)
//   ref 'head': the end set's head cell with the same turn (the end blinks
//   are drawn over the head crop, not the frame).
const MASKS = {
  top: { clip: 'alive_top', cells: () => true, ref: 'neutral' },
  head: { clip: 'alive_end', cells: (c) => c.set === 'head', ref: 'neutral' },
  end_blink: { clip: 'alive_end', cells: (c) => c.set === 'blink', ref: 'head', sub: 'blink' },
  wave: { clip: 'alive_wave', cells: () => true, ref: 'neutral' },
  surprise: { clip: 'alive_surprise', cells: () => true, ref: 'neutral' },
};

// What ships. A clip's first cell and its last few are the frame itself.
const onSteps = (last) => (c, i) => i >= 1 && i <= last && (i - 1) % STEP === 0;
const SETS = [
  { name: 'top_gaze', mask: 'top', pick: (c) => c.set === 'gaze' },
  { name: 'top_blink', mask: 'top', pick: (c) => c.set === 'blink' },
  { name: 'end_head', mask: 'head', pick: (c) => c.set === 'head' },
  { name: 'end_blink', mask: 'end_blink', pick: (c) => c.set === 'blink' },
  { name: 'end_wave', mask: 'wave', pick: onSteps(63), fps: 24 / STEP },
  { name: 'end_surprise', mask: 'surprise', pick: onSteps(26), fps: 24 / STEP },
];

const CREDIT = 'Hair: Vincent Freelance, Realtime male Fashion Hair collection 07 (CC BY 4.0)';

// ------------------------------------------------------------------ images
async function rgba(file) {
  const { data, info } = await sharp(file).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  return { data, w: info.width, h: info.height };
}

/** Rect [x, y, w, h] of img as its own RGBA buffer. */
function cut(img, [x, y, w, h]) {
  const out = Buffer.alloc(w * h * 4);
  for (let r = 0; r < h; r++) img.data.copy(out, r * w * 4, ((y + r) * img.w + x) * 4, ((y + r) * img.w + x + w) * 4);
  return { data: out, w, h };
}

/** img with patch written at (x, y), as a new buffer. */
function paste(img, patch, x, y) {
  const out = Buffer.from(img.data);
  for (let r = 0; r < patch.h; r++)
    patch.data.copy(out, ((y + r) * img.w + x) * 4, r * patch.w * 4, (r + 1) * patch.w * 4);
  return { data: out, w: img.w, h: img.h };
}

// --------------------------------------------------------------- the mask
function boxBlur(src, w, h, r) {
  const tmp = new Float32Array(w * h);
  const out = new Float32Array(w * h);
  const n = 2 * r + 1;
  for (let y = 0; y < h; y++) {
    let s = 0;
    for (let k = -r; k <= r; k++) s += src[y * w + Math.min(w - 1, Math.max(0, k))];
    for (let x = 0; x < w; x++) {
      tmp[y * w + x] = s / n;
      s += src[y * w + Math.min(w - 1, x + r + 1)] - src[y * w + Math.max(0, x - r)];
    }
  }
  for (let x = 0; x < w; x++) {
    let s = 0;
    for (let k = -r; k <= r; k++) s += tmp[Math.min(h - 1, Math.max(0, k)) * w + x];
    for (let y = 0; y < h; y++) {
      out[y * w + x] = s / n;
      s += tmp[Math.min(h - 1, y + r + 1) * w + x] - tmp[Math.max(0, y - r) * w + x];
    }
  }
  return out;
}

function dilate(src, w, h, r) {
  const tmp = new Float32Array(w * h);
  const out = new Float32Array(w * h);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      let m = 0;
      for (let k = Math.max(0, x - r); k <= Math.min(w - 1, x + r) && !m; k++) m = src[y * w + k];
      tmp[y * w + x] = m;
    }
  for (let x = 0; x < w; x++)
    for (let y = 0; y < h; y++) {
      let m = 0;
      for (let k = Math.max(0, y - r); k <= Math.min(h - 1, y + r) && !m; k++) m = tmp[k * w + x];
      out[y * w + x] = m;
    }
  return out;
}

/**
 * Alpha (0-1, w*h) from pairs of same-size crops [cell, ref]: 1 over every
 * pixel any cell changes, feathered, 0 near the border. Also reports how
 * much change reaches each border band, which means the region is too
 * small on that side (a crop can't fix what it doesn't hold).
 * open: the sides that lie on the frame's own edge. Those need no band or
 * fade: the whole frame was denoised with that same edge, and there is
 * nothing beyond it to blend into.
 */
function buildMask(pairs, w, h, open = {}) {
  const diff = new Float32Array(w * h);
  for (const [a, b] of pairs)
    for (let i = 0, p = 0; i < w * h; i++, p += 4) {
      const d = Math.max(
        Math.abs(a.data[p] - b.data[p]),
        Math.abs(a.data[p + 1] - b.data[p + 1]),
        Math.abs(a.data[p + 2] - b.data[p + 2])
      );
      if (d > diff[i]) diff[i] = d;
    }
  const avg = boxBlur(diff, w, h, 1);
  const moved = new Float32Array(w * h);
  const band = { left: 0, right: 0, top: 0, bottom: 0 };
  let count = 0;
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      if (avg[i] <= NOISE) continue;
      // The outermost pixels differ from the denoiser's edge alone; only
      // change found just inside them counts against the region.
      if (x < EDGE && !open.left) band.left++;
      else if (x >= w - EDGE && !open.right) band.right++;
      else if (y < EDGE && !open.top) band.top++;
      else if (y >= h - EDGE && !open.bottom) band.bottom++;
      else {
        moved[i] = 1;
        count++;
      }
    }
  let a = boxBlur(boxBlur(dilate(moved, w, h, GROW + FEATHER), w, h, FEATHER >> 1), w, h, FEATHER >> 1);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const d = Math.min(
        open.left ? Infinity : x,
        open.top ? Infinity : y,
        open.right ? Infinity : w - 1 - x,
        open.bottom ? Infinity : h - 1 - y
      );
      const fade = Math.min(1, Math.max(0, (d - EDGE / 2) / (EDGE / 2)));
      a[y * w + x] = Math.min(1, a[y * w + x] * 1.02) * fade;
    }
  let maxDiff = 0;
  for (let i = 0; i < w * h; i++) if (diff[i] > maxDiff) maxDiff = diff[i];
  return { alpha: a, coverage: count / (w * h), band, maxDiff };
}

async function alphaAt(mask, w, h, tw, th) {
  const g = Buffer.alloc(w * h);
  for (let i = 0; i < w * h; i++) g[i] = Math.round(mask.alpha[i] * 255);
  // extractChannel: sharp writes a 1-channel image back out as 3 channels,
  // which joinChannel would then read at three times the row width.
  return sharp(g, { raw: { width: w, height: h, channels: 1 } })
    .resize(tw, th, { kernel: 'mitchell' })
    .extractChannel(0)
    .raw()
    .toBuffer();
}

// ------------------------------------------------------------------ main
async function mapLimit(items, limit, fn) {
  let next = 0;
  const run = async () => {
    while (next < items.length) {
      const i = next++;
      await fn(items[i], i);
    }
  };
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, run));
}

const scaled = (rect, s) => {
  const r = rect.map((v) => v * s);
  if (r.some((v) => Math.abs(v - Math.round(v)) > 1e-6))
    throw new Error(`rect ${rect} isn't whole pixels at scale ${s}: keep regions to multiples of 8`);
  return r.map(Math.round);
};

async function loadClip(clip) {
  const dir = join(SRC, `${clip}_hero`);
  if (!existsSync(join(dir, 'cells.json'))) throw new Error(`${dir}/cells.json missing: render the ${clip} clip first`);
  const meta = JSON.parse(await readFile(join(dir, 'cells.json'), 'utf8'));
  const files = meta.cells.map((_, i) => join(dir, `f_${String(i + 1).padStart(4, '0')}.png`));
  const missing = files.filter((f) => !existsSync(f));
  if (missing.length) throw new Error(`${clip}: ${missing.length} of ${files.length} cells not rendered (first ${missing[0]})`);
  const base = await rgba(join(BASE, `f_${String(meta.base + 1).padStart(4, '0')}.png`));
  if (base.w !== meta.res[0] || base.h !== meta.res[1])
    throw new Error(`${clip}: base frame is ${base.w}x${base.h}, cells.json says ${meta.res}`);
  const crops = [];
  await mapLimit(files, CONCURRENCY, async (f, i) => {
    crops[i] = await rgba(f);
    const [, , rw, rh] = meta.region;
    if (crops[i].w !== rw || crops[i].h !== rh) throw new Error(`${f} is ${crops[i].w}x${crops[i].h}, region is ${rw}x${rh}`);
  });
  return { meta, base, crops };
}

async function main() {
  const clips = {};
  for (const m of Object.values(MASKS)) if (!clips[m.clip]) clips[m.clip] = await loadClip(m.clip);

  // Masks, in render pixels of each mask's rect.
  const masks = {};
  for (const [name, m] of Object.entries(MASKS)) {
    const { meta, base, crops } = clips[m.clip];
    const region = meta.region;
    const rect = m.sub ? meta.sub[m.sub] : region;
    const local = [rect[0] - region[0], rect[1] - region[1], rect[2], rect[3]];
    const headOf = (c) => meta.cells.findIndex((h) => h.set === 'head' && h.hx === c.hx && h.hy === c.hy);
    const neutral = m.ref === 'neutral' && Number.isInteger(meta.base_cell) ? cut(crops[meta.base_cell], local) : null;
    const pairs = [];
    meta.cells.forEach((c, i) => {
      if (!m.cells(c, i)) return;
      const ref = m.ref === 'head' ? cut(crops[headOf(c)], local) : neutral ?? cut(base, rect);
      pairs.push([cut(crops[i], local), ref]);
    });
    const [W, H] = meta.res;
    const open = { left: rect[0] === 0, top: rect[1] === 0, right: rect[0] + rect[2] === W, bottom: rect[1] + rect[3] === H };
    masks[name] = { rect, ...buildMask(pairs, rect[2], rect[3], open) };
    const { coverage, band, maxDiff } = masks[name];
    const tight = Object.entries(band).filter(([, n]) => n > rect[2] * 0.02);
    console.log(
      `  mask ${name.padEnd(10)} ${rect[2]}x${rect[3]} moved ${(coverage * 100).toFixed(1)}%  max diff ${maxDiff}` +
        (tight.length ? `  ! change reaches the ${tight.map(([k, n]) => `${k} (${n} px)`).join(', ')} edge: widen the region` : '')
    );
    if (DEBUG) {
      await mkdir(DEBUG, { recursive: true });
      const g = Buffer.alloc(rect[2] * rect[3]);
      masks[name].alpha.forEach((v, i) => (g[i] = Math.round(v * 255)));
      await sharp(g, { raw: { width: rect[2], height: rect[3], channels: 1 } }).png().toFile(join(DEBUG, `mask_${name}.png`));
    }
  }

  await rm(OUT, { recursive: true, force: true });
  const manifest = {
    version: 1,
    credit: CREDIT,
    tiers: Object.fromEntries(TIERS.map((t) => [t.name, { width: t.width, height: t.height, dir: `${URL_BASE}/${t.name}` }])),
    sets: {},
  };

  for (const set of SETS) {
    const m = MASKS[set.mask];
    const { meta, base, crops } = clips[m.clip];
    const picked = meta.cells.map((c, i) => [c, i]).filter(([c, i]) => set.pick(c, i));
    const rect = masks[set.mask].rect;
    const entry = {
      // The source frame it sits on (1-based, as manifest.tiers[*].frames),
      // and which end of the sequence that is, for manifests without frames.
      frame: meta.base + 1,
      at: meta.base === 0 ? 'first' : 'last',
      count: picked.length,
      rect: {},
      anchors: meta.anchors,
      cells: picked.map(([c]) => c),
      mask: 'mask.webp',
      ...(set.fps ? { fps: set.fps } : {}),
      ...(set.mask === 'end_blink' ? { over: 'end_head' } : {}),
    };
    let bytes = {};
    for (const tier of TIERS) {
      const s = tier.width / meta.res[0];
      const tr = scaled(rect, s);
      entry.rect[tier.name] = tr;
      const alpha = await alphaAt(masks[set.mask], rect[2], rect[3], tr[2], tr[3]);
      const dir = join(OUT, tier.name, set.name);
      await mkdir(dir, { recursive: true });
      await sharp(Buffer.alloc(tr[2] * tr[3] * 3), { raw: { width: tr[2], height: tr[3], channels: 3 } })
        .joinChannel(alpha, { raw: { width: tr[2], height: tr[3], channels: 1 } })
        .webp({ lossless: true, effort: 6 })
        .toFile(join(dir, 'mask.webp'));
      await mapLimit(picked, CONCURRENCY, async ([, i], k) => {
        // The cell's whole render goes back into the frame (for a sub set,
        // the head turn it belongs to comes with it), then the frame is
        // resized as the hero's frames are, and the rect cut from that.
        const full = paste(base, crops[i], meta.region[0], meta.region[1]);
        const rgb = await sharp(full.data, { raw: { width: full.w, height: full.h, channels: 4 } })
          .resize(tier.width, tier.height, { fit: 'cover' })
          .extract({ left: tr[0], top: tr[1], width: tr[2], height: tr[3] })
          .removeAlpha()
          .raw()
          .toBuffer();
        await sharp(rgb, { raw: { width: tr[2], height: tr[3], channels: 3 } })
          .webp({ quality: tier.quality, effort: 5, smartSubsample: true })
          .toFile(join(dir, `c_${String(k).padStart(3, '0')}.webp`));
      });
      const files = await readdir(dir);
      bytes[tier.name] = (await Promise.all(files.map((f) => stat(join(dir, f)).then((x) => x.size)))).reduce((a, b) => a + b, 0);
    }
    entry.bytes = bytes;
    manifest.sets[set.name] = entry;
    console.log(
      `  ${set.name.padEnd(13)} ${String(picked.length).padStart(3)} cells  desktop ${(bytes.desktop / 1024).toFixed(0)} KB  mobile ${(bytes.mobile / 1024).toFixed(0)} KB`
    );
  }

  await writeFile(join(OUT, 'manifest.json'), JSON.stringify(manifest, null, 1));
  const total = Object.values(manifest.sets).reduce((a, s) => a + s.bytes.desktop, 0);
  console.log(`  wrote ${OUT}/manifest.json  (desktop ${(total / 1048576).toFixed(2)} MB in all)`);
}

main().catch((err) => {
  console.error(err.message || err);
  process.exit(1);
});
