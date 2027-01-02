/**
 * Shared helpers for the diorama QA scripts: a Chromium with a real GPU, the
 * bench page, a case study's live jar, and image maths (CIE76 colour
 * difference on downscaled frames).
 *
 * The scripts expect the dev server running (npm run dev) and take
 * --url http://localhost:3000 to point elsewhere.
 */
import { readFileSync } from 'node:fs';
import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';

import { chromium } from 'playwright';
import sharp from 'sharp';

import { projects } from '../../src/data/chapters.js';

export const ROOT = resolve(import.meta.dirname, '..', '..');
export const OUT = resolve(ROOT, 'build', 'qa');

export function args() {
  const a = process.argv.slice(2);
  const opts = { _: [] };
  for (let i = 0; i < a.length; i++) {
    if (a[i].startsWith('--')) {
      const k = a[i].slice(2);
      opts[k] = a[i + 1] && !a[i + 1].startsWith('--') ? a[++i] : true;
    } else opts._.push(a[i]);
  }
  opts.url ??= 'http://localhost:3000';
  return opts;
}

/**
 * Headless Chromium on the real GPU: ANGLE on D3D11 on Windows (without
 * these flags it falls back to SwiftShader: correct pixels, useless
 * timings), the platform's own GPU elsewhere (a Mac's Metal).
 *
 * On Linux (a cloud container, usually with no GPU) it asks for SwiftShader
 * outright, so WebGL2 works; frame timings there mean nothing.
 * QA_SOFTWARE_GL=1 or 0 says which, on any machine. QA_CHROMIUM points at a
 * browser binary when the installed one doesn't match the Playwright version.
 */
export const SOFTWARE_GL = process.env.QA_SOFTWARE_GL ? process.env.QA_SOFTWARE_GL === '1' : process.platform === 'linux';

export async function launch({ gpu = true, discrete = false, uncapped = false } = {}) {
  // discrete: the laptop's discrete GPU (headless Chromium otherwise takes the
  // integrated one). uncapped: no vsync or frame-rate cap, so frame times
  // measure the work rather than the display's 60 Hz.
  const extra = [...(discrete ? ['--force_high_performance_gpu'] : []), ...(uncapped ? ['--disable-gpu-vsync', '--disable-frame-rate-limit'] : [])];
  const flags = SOFTWARE_GL
    ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', ...extra]
    : [...(process.platform === 'win32' ? ['--use-angle=d3d11'] : []), '--ignore-gpu-blocklist', '--enable-gpu-rasterization', ...extra];
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.QA_CHROMIUM || undefined,
    args: gpu ? flags : [],
  });
  const context = await browser.newContext({ deviceScaleFactor: 1, viewport: { width: 1920, height: 1080 } });
  return { browser, context };
}

export async function gpuName(page) {
  return page.evaluate(() => {
    const gl = document.createElement('canvas').getContext('webgl2');
    const ext = gl?.getExtension('WEBGL_debug_renderer_info');
    return ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : 'unknown';
  });
}

/**
 * What a headless browser without WebGPU warns of when the hero's live face
 * asks for it (the page then keeps its pictures of him): Chromium's own line,
 * three.js's, and the site's (hero-alive.js, on the dev server only). These
 * three and as warnings; anything else still counts, a live face that is off
 * for any other reason too.
 */
const NO_WEBGPU = [
  /^Failed to create device:\s/,
  /^THREE\.WebGPURenderer: WebGPU is not available, running under WebGL2 backend\.$/,
  /^\[hero-alive\] live face off: no WebGPU backend$/,
];

/** Collect console errors and warnings for a page (ANGLE's X4122, SwiftShader lacking parallel shader compiles, and a browser without WebGPU are benign). */
export function watchConsole(page) {
  const log = [];
  page.on('console', (m) => {
    if (!['error', 'warning'].includes(m.type())) return;
    const text = m.text();
    if (/X4122|GPU stall due to ReadPixels|Automatic fallback to software WebGL|KHR_parallel_shader_compile/.test(text)) return;
    if (m.type() === 'warning' && NO_WEBGPU.some((re) => re.test(text))) return;
    log.push(`${m.type()}: ${text}`);
  });
  page.on('pageerror', (e) => log.push(`pageerror: ${e.message}`));
  return log;
}

/** Open the bench for one scene and wait until it has drawn. */
export async function bench(page, base, id, { w = 1920, h = 1080, still = false, nopost = false, seed = null, context = null } = {}) {
  await page.setViewportSize({ width: Math.max(w, 320), height: Math.max(h, 240) });
  const q = new URLSearchParams({ id, w: String(w), h: String(h), '3d': 'force' });
  if (seed != null) q.set('seed', String(seed));
  if (context) q.set('context', context);
  if (still) q.set('still', '');
  if (nopost) q.set('nopost', '');
  await page.goto(`${base}/qa/3d.html?${q}`);
  const info = await page.evaluate(() => window.qa.ready);
  return info;
}

export async function framePNG(page) {
  const url = await page.evaluate(() => window.qa.png());
  return Buffer.from(url.split(',')[1], 'base64');
}

/**
 * Whether an address is part of what a diorama or a live jar costs: its scene
 * files and the three.js code. Not the gate and its clock (plain code, part of
 * the entry by design), not where each model stands (a few numbers the page's
 * layout needs, part of the entry too) and not the posters, the stills everyone gets.
 */
export function is3d(url) {
  const path = new URL(url).pathname;
  if (/\/src\/three\/((gate|pace)\.js|scenes\/[a-z]+-stand\.json)$|\/(poster[^/]*|stage(-sq)?)\.webp$/.test(path)) return false;
  // (Built, each scene's controller is a chunk named after it, with the shared kit's.)
  return /\/3d\/|\/pieces\/[^/]+\/live\/|[/.]three[./@-]|\/src\/three\/|\/assets\/(three|slot|base|floor|kit|util|cctv|staff|spread|director|alerts|living|party|retail|constructsafe|finmind|kps-cleano|courier|attendance|indoor-tracking|observex|adraf|airdraw|piece|room-sheen|_default|_calibration)[-.]/.test(path);
}

/**
 * Until project `id`'s case study is open: its picture is on the page, and the
 * address ends in the project's id (whatever comes before it). False if it
 * never is.
 */
export const caseOpen = (page, id, timeout = 5000) =>
  page
    .waitForFunction(
      (pid) =>
        document.body.classList.contains('detail-open') &&
        document.querySelector('#project-detail .pd-hero-media .media')?.dataset.id === pid &&
        (location.pathname + location.hash).replace(/\/$/, '').endsWith(`/${pid}`),
      id,
      { timeout }
    )
    .then(() => true)
    .catch(() => false);

export async function ensureOut(...parts) {
  const dir = resolve(OUT, ...parts);
  await mkdir(dir, { recursive: true });
  return dir;
}

// ---------------------------------------------------------------- live jars

/** A case study's jar: its box, the poster and loop in it, and the canvas once live. */
export const JAR = '#project-detail .media-piece';

/** The projects whose jar turns in 3D in their case study: the live files built (src/data/pieces.json) and its parts written. */
export function liveJarIds() {
  const built = JSON.parse(readFileSync(resolve(ROOT, 'src', 'data', 'pieces.json'), 'utf8'));
  return projects.filter((p) => !p.scene3d && p.piece?.chapters?.length && built[p.piece.id]?.live).map((p) => p.id);
}

/** Open a project's case study and wait for its jar to go live (on a computer it does so by itself). */
export async function openJar(page, base, id, { timeout = 90000 } = {}) {
  await page.goto(`${base}/?3d=force&qa#/project/${id}`);
  await page.waitForFunction((s) => document.querySelector(s)?.dataset['3d'] === 'live', JAR, { timeout });
  await page.evaluate((s) => document.querySelector(s).scrollIntoView({ block: 'center' }), JAR);
}

/**
 * Run fn(slot, arg, engine) in the page, on the jar's slot. fn travels as
 * source, so it can use nothing from around it here: pass what it needs as arg.
 */
export const onJar = (page, fn, arg = null) =>
  page.evaluate(
    ([src, a, sel]) => {
      const m = document.querySelector(sel);
      const slot = m && [...window.__three.slots].find((x) => x.media === m);
      return new Function(`return (${src})`)()(slot, a, window.__three);
    },
    [String(fn), arg, JAR]
  );

/**
 * The jar as the poster shows it: held (it neither turns by itself nor plays
 * the model's motion), at turn 0 and clip time 0, the glass down, and only
 * its canvas showing (no feathered edge, dots, hint, caption or Pause, and
 * not the still under it), at the engine's best quality step.
 * Returns { png: the box as a PNG, poster: the same with its still in the
 * canvas's place, stepped: the step the engine had taken itself to (0: none),
 * quality: the step at the shot }.
 */
export async function jarAtPoster(page) {
  await page.mouse.move(2, 2); // the view leans toward a pointer resting on it
  await onJar(page, (slot) => {
    const whole = slot.chapters?.list[0];
    if (whole && slot.chapters.current !== whole) slot.chapters.go(whole.id);
    slot.reset();
    slot.controller.hold(true);
  });
  // Until it stands still (a pose set while it still turns back to the
  // front, or coasts, is carried on from) with the glass down, and the view
  // is home.
  await page.waitForFunction(
    (s) => {
      const m = document.querySelector(s);
      const st = [...window.__three.slots].find((x) => x.media === m)?.controller?.state();
      return !!st && (st.mode === 'rest' || st.mode === 'idle') && Math.abs(st.speed) < 0.05 && st.lift < 1e-3;
    },
    JAR,
    { timeout: 15000 }
  );
  await page.waitForTimeout(800);
  await page.addStyleTag({
    content: `${JAR}::after { display: none !important; }
      ${JAR} > :not(canvas.media-3d), #project-detail .pd-hold { visibility: hidden !important; }`,
  });
  // At quality 0, as the poster is, with the page's own loop held from here
  // to the shot (engine.js hold(), step()). A slower GPU steps down by itself
  // while the jar loads (the Intel UHD to 2, five to eight seconds in), and a
  // shot before the step and one after differ: AirDraw's tone 1.88 at 0 and
  // 1.24 at 2 (build/qa/parityrepeat.mjs), so a run's score hung on where
  // the shot fell. Its frames are drawn here instead, as many as the page
  // drew in the 400 ms this used to wait.
  const stepped = await onJar(page, (slot, _a, engine) => {
    const q = engine.quality;
    engine.hold(true);
    if (q) engine.setQuality(0);
    slot.controller.resume({ turn: 0, time: 0 });
    engine.step(24);
    return q;
  });
  const png = await page.locator(JAR).screenshot();
  const quality = await page.evaluate(() => window.__three?.quality ?? 0);
  await page.addStyleTag({ content: `${JAR} > canvas.media-3d.media-3d.media-3d { visibility: hidden !important; } ${JAR} > img:not(.a.b.c) { visibility: visible !important; opacity: 1 !important; transition: none !important; }` });
  const poster = await page.locator(JAR).screenshot();
  await page.evaluate(() => window.__three.hold(false));
  return { png, poster, stepped, quality };
}

// ---------------------------------------------------------------- image maths

const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const f = (t) => (t > 216 / 24389 ? Math.cbrt(t) : (841 / 108) * t + 4 / 29);

function lab(r, g, b) {
  const R = lin(r / 255);
  const G = lin(g / 255);
  const B = lin(b / 255);
  const X = (0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047;
  const Y = 0.2126 * R + 0.7152 * G + 0.0722 * B;
  const Z = (0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883;
  const fy = f(Y);
  return [116 * fy - 16, 500 * (f(X) - fy), 200 * (fy - f(Z))];
}

/** Raw RGB of an image at w x h (flattened on the site background). */
export async function rgb(input, w, h) {
  const { data } = await sharp(input).flatten({ background: '#09090b' }).resize(w, h, { fit: 'fill' }).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  return data;
}

/**
 * Mean CIE76 difference between two images, over the pixels where either is
 * not background (so the empty backdrop does not flatter the score), plus a
 * per-pixel difference image and each image's mean Lab.
 */
export async function compare(a, b, { w = 480, h = 270 } = {}) {
  const [A, B] = await Promise.all([rgb(a, w, h), rgb(b, w, h)]);
  const diff = Buffer.alloc(w * h * 3);
  let sum = 0;
  let n = 0;
  const meanA = [0, 0, 0];
  const meanB = [0, 0, 0];
  for (let i = 0; i < w * h; i++) {
    const la = lab(A[i * 3], A[i * 3 + 1], A[i * 3 + 2]);
    const lb = lab(B[i * 3], B[i * 3 + 1], B[i * 3 + 2]);
    const d = Math.hypot(la[0] - lb[0], la[1] - lb[1], la[2] - lb[2]);
    const v = Math.min(255, d * 8);
    diff[i * 3] = v;
    diff[i * 3 + 1] = v * 0.4;
    diff[i * 3 + 2] = 255 - v;
    if (la[0] > 12 || lb[0] > 12) {
      sum += d;
      n++;
      for (let k = 0; k < 3; k++) {
        meanA[k] += la[k];
        meanB[k] += lb[k];
      }
    }
  }
  const avg = (m) => m.map((x) => +(x / Math.max(1, n)).toFixed(1));
  return {
    deltaE: +(sum / Math.max(1, n)).toFixed(2),
    coverage: +(n / (w * h)).toFixed(3),
    labA: avg(meanA),
    labB: avg(meanB),
    diff: await sharp(diff, { raw: { width: w, height: h, channels: 3 } }).png().toBuffer(),
  };
}

/** Lay images side by side (each resized to w x h) with captions. */
export async function board(items, { w = 640, h = 360 } = {}) {
  const pad = 12;
  const cap = 22;
  const W = items.length * (w + pad) + pad;
  const H = h + cap + pad * 2;
  const tiles = await Promise.all(
    items.map(async ({ img, label }, i) => {
      const buf = await sharp(img).flatten({ background: '#09090b' }).resize(w, h, { fit: 'contain', background: '#09090b' }).png().toBuffer();
      const text = Buffer.from(
        `<svg width="${w}" height="${cap}"><text x="0" y="15" fill="#a1a1aa" font-family="monospace" font-size="13">${label.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</text></svg>`
      );
      const x = pad + i * (w + pad);
      return [
        { input: text, left: x, top: pad },
        { input: buf, left: x, top: pad + cap },
      ];
    })
  );
  return sharp({ create: { width: W, height: H, channels: 3, background: '#18181b' } })
    .composite(tiles.flat())
    .png()
    .toBuffer();
}
