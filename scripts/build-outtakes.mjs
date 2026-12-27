/**
 * Films the outtakes (qa/outtakes/reel.js) into public/outtakes/:
 *   reel.mp4     1280x720, 24 fps, silent
 *   reel.vtt     the voice behind the camera
 *   poster.webp  the still before it plays
 *
 * Needs the dev server, ffmpeg, and the footage: qa/outtakes/record.mjs films it off the page into build/assets/character/outtakes/.
 * usage: node scripts/build-outtakes.mjs [--sheet out.jpg: every 12th frame, on one sheet] [--poster: the still alone]
 */
import { spawn } from 'node:child_process';
import { mkdirSync, statSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright';
import sharp from 'sharp';

const OUT = 'public/outtakes';
const still = process.argv.includes('--poster'); // only the still
const sheet = process.argv.includes('--sheet') ? process.argv[process.argv.indexOf('--sheet') + 1] : null;

const browser = await chromium.launch({ args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1300, height: 800 } });
page.on('pageerror', (e) => console.error('page error', e.message));
await page.goto('http://localhost:3000/qa/outtakes/index.html', { waitUntil: 'load' });
await page.waitForFunction(() => window.reel, null, { timeout: 60000 });
const { N, FPS, CUES, STARTS } = await page.evaluate(() => ({ N: reel.N, FPS: reel.FPS, CUES: reel.CUES, STARTS: reel.STARTS }));
const shot = async (i) => Buffer.from(await page.evaluate(async (k) => (await reel.draw(k), reel.c.toDataURL('image/png').split(',')[1]), i), 'base64');

async function poster() {
  const png = await page.evaluate(async () => (await reel.poster(), reel.c.toDataURL('image/png').split(',')[1]));
  await sharp(Buffer.from(png, 'base64')).webp({ quality: 80 }).toFile(`${OUT}/poster.webp`);
}

if (sheet) {
  const tiles = [];
  for (let i = 0; i < N; i += 12) tiles.push(await sharp(await shot(i)).resize(316).toBuffer());
  const rows = Math.ceil(tiles.length / 6);
  await sharp({ create: { width: 6 * 320, height: rows * 182, channels: 3, background: '#333' } })
    .composite(tiles.map((input, i) => ({ input, left: (i % 6) * 320, top: Math.floor(i / 6) * 182 })))
    .jpeg({ quality: 88 })
    .toFile(sheet);
  console.log('sheet', tiles.length, 'of', N, JSON.stringify(STARTS));
} else if (still) {
  await poster();
} else {
  mkdirSync(OUT, { recursive: true });
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-', '-c:v', 'libx264', '-preset', 'veryslow', '-crf', '24', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-x264-params', 'aq-mode=3:keyint=72', '-movflags', '+faststart', '-an', `${OUT}/reel.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0; i < N; i++) {
    if (!ff.stdin.write(await shot(i))) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % 100 === 0) console.log(i, '/', N);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  const ts = (t) => `00:${String(Math.floor(t / 60)).padStart(2, '0')}:${(t % 60).toFixed(3).padStart(6, '0')}`;
  writeFileSync(`${OUT}/reel.vtt`, `WEBVTT\n\n${CUES.map(([a, b, t]) => `${ts(a)} --> ${ts(b)}\n${t}\n`).join('\n')}`);
  await poster();
  for (const f of ['reel.mp4', 'reel.vtt', 'poster.webp']) console.log(f, Math.round(statSync(`${OUT}/${f}`).size / 1000), 'kB');
  console.log((N / FPS).toFixed(1), 's');
}
await browser.close();
