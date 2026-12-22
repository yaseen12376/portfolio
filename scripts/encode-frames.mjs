/**
 * Re-encode the hero image sequence for the web.
 *
 * Two sources (pick with `--source`, default `blender`):
 *
 *   blender   _source-frames/blender/hero_hero/ - 180 PNG frames, 2560x1440,
 *             rendered by scripts/blender/hero/build_hero.py (--clip hero).
 *             The clip was authored one frame per shipped desktop frame, so
 *             the desktop tier takes every frame and the text choreography in
 *             hero.js (keyed to scroll progress) lines up as before. Unlike the
 *             original, its tail is NOT static: the camera pushes in and he
 *             smiles over frames 133-180, so only the phone tier thins, and
 *             only the slow opening on his face.
 *
 *   original  _source-frames/frames_lossless_webp/ - the original video's 276
 *             lossless 3840x2160 frames. Measured mean absolute greyscale delta
 *             between consecutive frames:
 *                 frames   1- 48   0.67 - 0.85   slow drift
 *                 frames  49-132   1.00 - 2.35   the action (box opens, camera move)
 *                 frames 133-276   0.17 - 0.37   effectively static, grain only
 *             so it keeps every frame through the action and thins the tail 3x.
 *
 * Outputs two resolution tiers plus a ladder. Only ONE tier is downloaded,
 * chosen at runtime from innerWidth * devicePixelRatio so the canvas is never
 * upscaled (upscaling was the cause of the visible softness in the first cut):
 *   desktop  1920x1080  - the ceiling; 1:1 on a maximised window
 *   mobile   1280x720   - phones and tablets
 *   ladder    960x540   - every 4th frame, decoded once and kept, so a fast
 *                         scroll always has *something* sharp enough to draw
 * manifest.json lists, per tier, which source frame each file came from
 * (`frames`, 1-based), so anything drawn over a hero frame (hero-alive.js)
 * can find the matching frame on any tier.
 *
 * Run: npm run encode:frames [-- --source original]
 */
import sharp from 'sharp';
import { readdir, mkdir, writeFile, stat, rm } from 'node:fs/promises';
import { join } from 'node:path';

const OUT = 'public/hero';
const CONCURRENCY = 8;

/** Keep-every-Nth, by source frame range (1-indexed, inclusive). */
const SOURCES = {
  blender: {
    dir: '_source-frames/blender/hero_hero',
    ext: '.png',
    // A partial render must never replace the shipped hero.
    expect: 180,
    plans: {
      full: [{ from: 1, to: 180, every: 1 }],
      phone: [
        { from: 1, to: 48, every: 2 },
        { from: 49, to: 180, every: 1 },
      ],
    },
  },
  original: {
    dir: '_source-frames/frames_lossless_webp',
    ext: '.webp',
    expect: 276,
    plans: {
      // Every frame through the drift AND the action - thinning the head made
      // the opening feel stepped. Only the genuinely static tail is decimated.
      full: [
        { from: 1, to: 132, every: 1 },
        { from: 133, to: 276, every: 3 },
      ],
      phone: [
        { from: 1, to: 48, every: 2 },
        { from: 49, to: 132, every: 1 },
        { from: 133, to: 276, every: 4 },
      ],
    },
  },
};

const argSource = process.argv.indexOf('--source');
const SOURCE_NAME = argSource > 0 ? process.argv[argSource + 1] : 'blender';
const SOURCE = SOURCES[SOURCE_NAME];
if (!SOURCE) throw new Error(`Unknown --source ${SOURCE_NAME} (have: ${Object.keys(SOURCES).join(', ')})`);
const SRC = SOURCE.dir;

/**
 * Two resolution tiers; only ONE is ever downloaded.
 *
 * 1920x1080 is the deliberate ceiling. A 2560x1440 tier was measured at 27 ms
 * per decode against 15 ms at 1080p, and 180 frames of it can never stay in the
 * browser's decode cache, so every pass through the hero re-decodes and the
 * scrub drops to ~20fps. 1080p is 1:1 on a maximised window on most displays
 * and comfortably decodable. (The Blender source is rendered at 1440p anyway:
 * downscaling it is a free supersample, which keeps hair strands clean.)
 */
const TIERS = [
  { name: 'desktop', width: 1920, height: 1080, quality: 85, plan: SOURCE.plans.full },
  { name: 'mobile', width: 1280, height: 720, quality: 78, plan: SOURCE.plans.phone },
];

// The ladder is what a fast scroll actually looks at, so it can't be tiny.
// 960x540 upscaled to a 1080p stage is soft but clearly readable; 480x270 was
// not, and that was a real part of the "quality dropped" complaint.
const LADDER = { name: 'ladder', width: 960, height: 540, quality: 72, every: 4 };

/** Returns [{ file, n }] with n the 1-based source frame number. */
function selectFrames(all, plan) {
  const picked = [];
  for (const { from, to, every } of plan) {
    for (let i = from; i <= Math.min(to, all.length); i += every) picked.push({ file: all[i - 1], n: i });
  }
  return picked;
}

async function mapLimit(items, limit, fn) {
  let cursor = 0;
  await Promise.all(
    Array.from({ length: Math.min(limit, items.length) }, async () => {
      while (cursor < items.length) {
        const i = cursor++;
        await fn(items[i], i);
      }
    })
  );
}

async function dirSize(dir) {
  const files = await readdir(dir);
  const sizes = await Promise.all(files.map((f) => stat(join(dir, f)).then((s) => s.size)));
  return { count: files.length, bytes: sizes.reduce((a, b) => a + b, 0) };
}

const mb = (b) => (b / 1048576).toFixed(2) + ' MB';

async function encodeSet(sources, { name, width, height, quality }) {
  const outDir = join(OUT, name);
  await rm(outDir, { recursive: true, force: true });
  await mkdir(outDir, { recursive: true });

  const t0 = Date.now();
  let done = 0;
  await mapLimit(sources, CONCURRENCY, async ({ file }, i) => {
    await sharp(join(SRC, file))
      .resize(width, height, { fit: 'cover' })
      .webp({ quality, effort: 5, smartSubsample: true, alphaQuality: 100 })
      .toFile(join(outDir, `f_${String(i).padStart(4, '0')}.webp`));
    done++;
    if (done % 40 === 0 || done === sources.length) {
      process.stdout.write(`\r  ${name}: ${done}/${sources.length}   `);
    }
  });

  const { count, bytes } = await dirSize(outDir);
  console.log(
    `\r  ${name.padEnd(8)} ${String(count).padStart(3)} frames @ ${width}x${height} q${quality}` +
      ` -> ${mb(bytes)} (avg ${(bytes / count / 1024).toFixed(1)} KB) in ${((Date.now() - t0) / 1000).toFixed(1)}s`
  );
  return { count, bytes };
}

async function main() {
  const all = (await readdir(SRC)).filter((f) => f.endsWith(SOURCE.ext)).sort();
  if (all.length !== SOURCE.expect) {
    throw new Error(`Expected ${SOURCE.expect} frames in ${SRC}, found ${all.length}: is the render finished?`);
  }
  console.log(`Source (${SOURCE_NAME}): ${all.length} frames in ${SRC}\n`);

  const manifest = { source: SOURCE_NAME, tiers: {} };
  let total = 0;
  let desktopSources = [];

  for (const tier of TIERS) {
    const sources = selectFrames(all, tier.plan);
    if (tier.name === 'desktop') desktopSources = sources;
    const { count, bytes } = await encodeSet(sources, tier);
    total += bytes;
    manifest.tiers[tier.name] = {
      dir: `/hero/${tier.name}`,
      count,
      width: tier.width,
      height: tier.height,
      bytes,
      frames: sources.map((x) => x.n),
    };
  }

  // Ladder: every 4th desktop frame at low resolution. Held in memory for the
  // whole session so getDrawable() can always fall back to something within
  // +/-2 frames instead of leaving a stale image on screen.
  const ladderSources = desktopSources.filter((_, i) => i % LADDER.every === 0);
  const { count: lCount, bytes: lBytes } = await encodeSet(ladderSources, LADDER);
  total += lBytes;
  manifest.ladder = {
    dir: `/hero/${LADDER.name}`,
    count: lCount,
    every: LADDER.every,
    width: LADDER.width,
    height: LADDER.height,
    bytes: lBytes,
    frames: ladderSources.map((x) => x.n),
  };

  const poster = await sharp(join(SRC, all[0]))
    .resize(1920, 1080, { fit: 'cover' })
    .webp({ quality: 84, effort: 6 })
    .toBuffer();
  await writeFile(join(OUT, 'poster.webp'), poster);
  total += poster.length;
  manifest.poster = '/hero/poster.webp';
  console.log(`  poster     1 frame  @ 1920x1080 q84 -> ${(poster.length / 1024).toFixed(1)} KB`);

  await writeFile(join(OUT, 'manifest.json'), JSON.stringify(manifest, null, 2));
  console.log(`\n  Total hero payload: ${mb(total)}  (was 487 MB)\n`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
