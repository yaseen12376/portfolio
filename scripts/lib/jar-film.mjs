/**
 * A jar's stills and its film, taken from the live jar itself (src/three/scenes/piece.js): what a visitor sees first, and what is
 * drawn over it once it is live, are the same picture.
 *
 *   poster-1080.webp, poster-720.webp   it stands there, on nothing: what the page has behind it is seen through its glass
 *   loop-720.webm, loop-720.mp4         one turn, on the page's colour, for those it isn't live for (phones): 12 s at 60 frames
 *                                       a second, twice round its own motion (LOOP s)
 */
import { spawn } from 'node:child_process';
import { join } from 'node:path';

import { chromium } from 'playwright';
import sharp from 'sharp';
import { createServer } from 'vite';

import { ROOT } from './blender.mjs';

export const FPS = 60;
export const SECS = 12;
const PAGE = '#09090b';
const CRF = { vp9: 38, h264: 23 };

/** Lets fn have a page of a browser that draws, with this checkout behind it: a jar's, or any the bench can show. */
export async function studio(fn) {
  const server = await createServer({ root: ROOT, server: { port: 0, host: '127.0.0.1', hmr: false, watch: null }, logLevel: 'error', clearScreen: false });
  await server.listen();
  const url = `http://127.0.0.1:${server.httpServer.address().port}`;
  const args = ['--ignore-gpu-blocklist', '--force_high_performance_gpu', ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : [])];
  const browser = await chromium.launch({ channel: process.platform === 'win32' ? 'chrome' : undefined, headless: true, args });
  try {
    // The bench (src/three/qa.js) with what is asked of it, w x h large.
    const bench = async (query, w, h) => {
      const page = await (await browser.newContext({ viewport: { width: w + 120, height: h + 20 }, deviceScaleFactor: 1 })).newPage();
      page.on('pageerror', (e) => console.log(`  ${query}: ${e.message}`));
      await page.goto(`${url}/qa/3d.html?${query}&3d=force`);
      await page.evaluate(() => window.qa.ready);
      return page;
    };
    // An empty page of this checkout's, to import its modules in.
    const blank = async (size = { deviceScaleFactor: 1 }) => {
      const page = await (await browser.newContext(size)).newPage();
      await page.goto(`${url}/robots.txt`);
      return page;
    };
    return await fn((id, v, size) => bench(`piece=${id}&v=${v}&w=${size}&h=${size}`, size, size), bench, blank);
  } finally {
    await browser.close();
    await server.close();
  }
}

const shot = async (page, a, t, on) => Buffer.from(await page.evaluate(([a, t, on]) => window.qa.jarAt(a, t, on), [a, t, on]), 'base64');

/** Its two stills. */
export async function stills(open, id, v, out) {
  const page = await open(id, v, 1080);
  const png = await shot(page, 0, 0, null);
  await page.context().close();
  const webp = (size, quality) => sharp(png).resize(size, size, { kernel: 'lanczos3' }).webp({ quality, alphaQuality: 100, effort: 6 }).toFile(join(out, `poster-${size}.webp`));
  await webp(1080, 88);
  await webp(720, 86);
}

/** Its turn. */
export async function film(open, id, v, out) {
  const page = await open(id, v, 720);
  const n = FPS * SECS;
  // (Its colours are described on the frames, and it is BT.709 in limited range, which every browser decodes alike: the page's colour comes out as it is.)
  const look = 'scale=720:720:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=iec61966-2-1:range=tv';
  const p = spawn('ffmpeg', [
    '-hide_banner', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-c:v', 'png', '-framerate', String(FPS), '-i', '-',
    '-filter_complex', `[0:v]${look},split[a][b]`,
    '-map', '[a]', '-c:v', 'libvpx-vp9', '-crf', String(CRF.vp9), '-b:v', '0', '-row-mt', '1', '-tile-columns', '1', '-deadline', 'good', '-cpu-used', '3', '-g', String(n), '-an', join(out, 'loop-720.webm'),
    '-map', '[b]', '-c:v', 'libx264', '-crf', String(CRF.h264), '-preset', 'slow', '-profile:v', 'high', '-x264-params', 'aq-mode=3', '-g', '240', '-movflags', '+faststart', '-an', join(out, 'loop-720.mp4'),
  ], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((ok, no) => p.on('error', no).on('close', (code) => (code ? no(new Error(`ffmpeg: ${code}`)) : ok())));
  for (let k = 0; k < n; k++) {
    const png = await shot(page, (k / n) * 2 * Math.PI, k / FPS, PAGE);
    if (!p.stdin.write(png)) await Promise.race([new Promise((r) => p.stdin.once('drain', r)), done]);
  }
  p.stdin.end();
  await page.context().close();
  await done;
  return n;
}
