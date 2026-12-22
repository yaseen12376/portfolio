/**
 * The live hero bench (qa/hero-live.html). Dev only.
 *
 * window.heroQA:
 *   set(which)                      'top' | 'end'
 *   still(name, {w, h, live})       the rest pose (or a live moment) composited
 *                                   over the plate, posted to the receiver
 *   record(name, {seconds, fps, w, h, script, win, seen})
 *                                   steps the motion at a fixed 1/fps (so the
 *                                   video shows the motion, not the capture's
 *                                   hiccups), posts every frame as JPEG
 *   calibrate({w, h})               matches the figure's brightness to the
 *                                   Cycles frame (light gain)
 *   timing(seconds, {w, h})         real frame times at the display's rate
 */
import { minJerk } from './springs.js';
import { Pacer } from './pacer.js';
import { LIGHT, Stage } from './stage.js';
import { HeroRenderer } from './render.js';
import { LiveHero } from './live.js';
import { loadHero } from './character.js';
import { STRAND } from './strands.js';
import { EYE } from './materials.js';

const RECEIVER = 'http://localhost:3999/save?name=';
const qs = new URLSearchParams(location.search);
const hud = document.getElementById('hud');
const gl = document.getElementById('gl');
const plate = document.getElementById('plate');
const cycles = document.getElementById('cycles');
const say = (s) => {
  hud.textContent = s;
  console.log('[hero-qa]', s);
};

const CYCLES = { top: '/_source-frames/blender/hero_hero/f_0001.png', end: '/_source-frames/blender/hero_hero/f_0180.png' };
const loadImg = (src) =>
  new Promise((res, rej) => {
    const im = new Image();
    im.onload = () => res(im);
    im.onerror = () => rej(new Error('image ' + src));
    im.src = src;
  });

const ch = await loadHero('/hero/live/');
const hr = await new HeroRenderer(gl).init();
hr.samples = Number(qs.get('spp')) || 16;
const renderer = hr.renderer;
const stage = new Stage(ch.meta, ch);
const hero = new LiveHero(ch, stage);
const imgs = {};
let size = [1280, 720];
let running = true;

function resize(w, h) {
  size = [w, h];
  hr.setSize(w, h);
}

async function set(which) {
  hero.set(which);
  plate.src = `/hero/live/plate_${which}.png`;
  cycles.src = CYCLES[which];
  imgs.plate = await loadImg(plate.src);
  await hr.setPlate(plate.src);
  imgs.cycles = await loadImg(cycles.src).catch(() => loadImg(`/hero/desktop/f_${which === 'top' ? '0000' : '0179'}.webp`));
  cycles.src = imgs.cycles.src;
  say(`${which}: ${hr.backend}, ${hr.samples} spp, ${Object.keys(ch.morphs).length} morphs, bones ${Object.keys(ch.bones).length}, gain ${LIGHT.gain.toFixed(3)}`);
}

// ---------------------------------------------------------- interactive
const pane = document.getElementById('livepane');
pane.addEventListener('pointermove', (e) => {
  const r = pane.getBoundingClientRect();
  hero.pointer(((e.clientX - r.left) / r.width) * size[0], ((e.clientY - r.top) / r.height) * size[1], size[0], size[1]);
});
pane.addEventListener('pointerleave', () => hero.leave());
pane.addEventListener('click', () => hero.play('startle'));
addEventListener('keydown', (e) => {
  if (e.key === 'w') hero.play('wave');
});

const pacer = new Pacer();
function loop(now) {
  const dt = pacer.tick(now);
  if (running && dt) {
    hero.update(dt);
    stage.render(hr);
  }
  requestAnimationFrame(loop);
}

// ---------------------------------------------------------- capture
let cursor = null;
function composite(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d');
  g.drawImage(gl, 0, 0, w, h); // the plate is in the canvas already
  if (cursor) {
    const [x, y] = cursor;
    const s = h / 720;
    g.save();
    g.translate(x, y);
    g.scale(s, s);
    g.beginPath();
    g.moveTo(0, 0);
    g.lineTo(0, 17);
    g.lineTo(4.5, 13);
    g.lineTo(7.5, 20);
    g.lineTo(10, 19);
    g.lineTo(7, 12);
    g.lineTo(12.5, 12);
    g.closePath();
    g.fillStyle = '#fff';
    g.strokeStyle = '#000';
    g.lineWidth = 1.2;
    g.fill();
    g.stroke();
    g.restore();
  }
  return c;
}

const post = (name, blob) => fetch(RECEIVER + encodeURIComponent(name), { method: 'POST', body: blob });
const toBlob = (c, type = 'image/jpeg', q = 0.93) => new Promise((r) => c.toBlob(r, type, q));

async function still(name, { w = 2560, h = 1440, live = false, t = 0, linear = false } = {}) {
  running = false;
  resize(w, h);
  hero.frozen = !live;
  if (live) for (let i = 0; i < Math.round(t * 60); i++) hero.update(1 / 60);
  else hero.update(0);
  stage.render(hr, { settle: true });
  cursor = null;
  const c = composite(w, h);
  await post(name + '.png', await toBlob(c, 'image/png'));
  // The live figure's coverage, for masks and diffs.
  const cov = await hr.coverage();
  const m = document.createElement('canvas');
  m.width = w;
  m.height = h;
  const mg = m.getContext('2d');
  const id = mg.createImageData(w, h);
  for (let i = 0; i < w * h; i++) id.data.set([cov[i], cov[i], cov[i], 255], i * 4);
  mg.putImageData(id, 0, 0);
  await post(name + '_alpha.png', await toBlob(m, 'image/png'));
  // The figure's linear light (rgb, coverage; float32, top row first), to
  // set against Cycles' EXR passes.
  if (linear) await post(`${name}_lin_${w}x${h}.f32`, new Blob([await hr.linear()]));
  hero.frozen = false;
  running = true;
  return name;
}

/** The pointer's path over a run, around his head: offsets in canvas widths. */
export function demoScript(which) {
  const R = which === 'top' ? 0.22 : 0.18;
  const keys = [
    // t, [dx, dy] (or null: the pointer leaves), how to get there
    [0, [0, 0]],
    [2.0, [0, 0]],
    [4.5, [0.3, -0.12], 'glide'],
    [5.3, [0.3, -0.12]],
    [5.3, [-0.34, 0.06], 'jump'],
    [7.0, [-0.34, 0.06]],
    [7.0, 'circle'],
    [10.6, 'circle-end'],
    [10.6, [0.12, 0.2], 'jump'],
    [11.8, [0.12, 0.2]],
    [11.8, null],
  ];
  return (t) => {
    if (t >= 11.8) return null;
    if (t >= 7.0 && t < 10.6) {
      const u = minJerk((t - 7) / 3.6);
      const a = Math.PI + u * Math.PI * 2;
      // A loop from the left point round past his face and back (pursuit).
      return [-0.34 + R * (1 + Math.cos(a)), 0.06 * (1 - u) + 0.6 * R * Math.sin(a)];
    }
    let prev = keys[0];
    for (const k of keys) {
      if (k[0] > t) {
        if (k[2] === 'glide' && Array.isArray(prev[1]) && Array.isArray(k[1])) {
          const u = minJerk((t - prev[0]) / (k[0] - prev[0]));
          return [prev[1][0] + (k[1][0] - prev[1][0]) * u, prev[1][1] + (k[1][1] - prev[1][1]) * u];
        }
        return Array.isArray(prev[1]) ? prev[1] : [0, 0];
      }
      prev = k;
    }
    return Array.isArray(prev[1]) ? prev[1] : null;
  };
}

async function record(name, { seconds = 16, fps = 60, w = 1280, h = 720, script = null, events = [], win = null, seen = null } = {}) {
  running = false;
  resize(w, h);
  const path = script ?? demoScript(hero.which);
  const hx = ((hero.headScreen.x + 1) / 2) * w;
  const hy = ((1 - hero.headScreen.y) / 2) * h;
  const N = Math.round(seconds * fps);
  const inflight = new Set();
  const ev = [...events].sort((a, b) => a[0] - b[0]);
  const t0 = performance.now();
  for (let i = 0; i < N; i++) {
    const t = i / fps;
    while (ev.length && ev[0][0] <= t) hero.play(ev.shift()[1]);
    const p = path(t);
    if (p) {
      cursor = [hx + p[0] * w, hy + p[1] * w];
      hero.pointer(cursor[0], cursor[1], w, h);
    } else {
      cursor = null;
      hero.leave();
    }
    if (win) hero.window = win(t); // the browser window's place, dragged about
    hero.update(1 / fps);
    if (seen) {
      hr.seen = seen(t); // the detector's view, which only the page's own pass draws
      stage.renderTemporal(hr, { per: hr.samples });
    } else stage.render(hr);
    const blob = await toBlob(composite(w, h));
    const pr = post(`${name}_${String(i).padStart(5, '0')}.jpg`, blob).finally(() => inflight.delete(pr));
    inflight.add(pr);
    if (inflight.size >= 8) await Promise.race(inflight);
    if (i % 60 === 0) say(`recording ${name}: ${i}/${N}`);
  }
  await Promise.all(inflight);
  cursor = null;
  hr.seen = null;
  running = true;
  say(`recorded ${name}: ${N} frames in ${((performance.now() - t0) / 1000).toFixed(1)}s`);
  return N;
}

function lumaMean(img, mask, w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d');
  g.drawImage(img, 0, 0, w, h);
  const d = g.getImageData(0, 0, w, h).data;
  const lin = (v) => {
    v /= 255;
    return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  };
  let s = 0;
  let n = 0;
  for (let i = 0; i < w * h; i++) {
    if (mask[i] < 250) continue;
    s += 0.2126 * lin(d[i * 4]) + 0.7152 * lin(d[i * 4 + 1]) + 0.0722 * lin(d[i * 4 + 2]);
    n++;
  }
  return s / Math.max(n, 1);
}

async function calibrate({ w = 640, h = 360, iters = 7 } = {}) {
  running = false;
  resize(w, h);
  hero.frozen = true;
  const out = [];
  for (let it = 0; it < iters; it++) {
    stage.set(hero.which);
    hero.update(0);
    stage.render(hr);
    const shot = composite(w, h);
    const mask = await hr.coverage();
    const live = lumaMean(shot, mask, w, h);
    const cyc = lumaMean(imgs.cycles, mask, w, h);
    const r = cyc / live;
    out.push({ gain: LIGHT.gain, live, cyc, r });
    if (Math.abs(r - 1) < 0.015) break;
    LIGHT.gain *= r; // the figure's brightness is about linear in the gain
    (ch.baked ? LIGHT.bakedGains : LIGHT.gains)[hero.which] = LIGHT.gain;
  }
  hero.frozen = false;
  stage.set(hero.which);
  running = true;
  say(`calibrated ${hero.which}: gain ${LIGHT.gain.toFixed(4)}`);
  return out;
}

async function timing(seconds = 5, { w = 1920, h = 1080 } = {}) {
  resize(w, h);
  running = false;
  const times = [];
  const end = performance.now() + seconds * 1000;
  while (performance.now() < end) {
    hero.update(1 / 60);
    times.push(await hr.gpuTime(() => stage.render(hr)));
  }
  running = true;
  times.sort((a, b) => a - b);
  const mean = times.reduce((a, b) => a + b, 0) / times.length;
  return {
    backend: hr.backend,
    spp: hr.samples,
    size: [w, h],
    frames: times.length,
    meanMs: +mean.toFixed(2),
    p95Ms: +times[Math.floor(times.length * 0.95)].toFixed(2),
    maxMs: +times[times.length - 1].toFixed(2),
    fps: +(1000 / mean).toFixed(1),
  };
}

window.heroQA = { pacer, set, still, record, calibrate, timing, hero, ch, stage, LIGHT, STRAND, EYE, resize, renderer, hr };
await set(qs.get('which') || 'top');
resize(Number(qs.get('w')) || 1280, Number(qs.get('h')) || 720);
requestAnimationFrame(loop);
