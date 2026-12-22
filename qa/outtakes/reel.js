/**
 * The outtakes in the footer, cut together here (dev only) and filmed frame
 * by frame into public/outtakes/ by scripts/build-outtakes.mjs.
 *
 *   boom    the wave (Cycles, alive_wave_hero), and the microphone in it
 *   nap     he falls asleep waiting; the slate's clap wakes him
 *   count   his fingers on the counting line, with a counter that has no fix
 *   sheet   the résumé (Cycles, contact_act_hero) thrown at you: at the lens
 *
 * Footage: _source-frames/ (not in git). Live takes: ./takes.js on the hero
 * bench; the store: ./record-count.mjs. The slates, the microphone, the
 * counter and the sheet are drawn here. The voice behind the camera is in
 * CUES: subtitles (VTT), shown by the page as text, not burnt in.
 */
import '@fontsource-variable/geist';
import '@fontsource-variable/geist-mono';
import '@fontsource-variable/big-shoulders-display';

const W = 1280;
const H = 720;
export const FPS = 24;
const c = document.getElementById('c');
const screen = c.getContext('2d');
let g = screen; // what is being drawn on
const SRC = '/_source-frames/';
const pad = (n, w = 4) => String(n).padStart(w, '0');
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const mix = (a, b, t) => a + (b - a) * t;
const smooth = (u) => ((u = clamp(u)), u * u * (3 - 2 * u));
const out3 = (u) => 1 - (1 - clamp(u)) ** 3;
const in2 = (u) => clamp(u) ** 2;

const cache = new Map();
function img(src) {
  if (!cache.has(src)) {
    const im = new Image();
    im.src = SRC + src;
    cache.set(src, im.decode().then(() => im));
    if (cache.size > 90) cache.delete(cache.keys().next().value);
  }
  return cache.get(src);
}

// A number that is the same every time the reel is cut.
const rnd = (i) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
// Held by a person: a slow wander of a pixel or two.
const hand = (f, s, a = 1) => [a * (Math.sin(f * 0.11 + s) + 0.6 * Math.sin(f * 0.27 + s * 3)), a * (Math.sin(f * 0.13 + s * 2) + 0.6 * Math.sin(f * 0.23 + s))];

// ------------------------------------------------------------- the slate
const INK = '#ece8ff';
function stripes(w, h, n, lean) {
  g.save();
  g.beginPath();
  g.roundRect(0, 0, w, h, 5);
  g.clip();
  g.fillStyle = '#121016';
  g.fillRect(0, 0, w, h);
  g.fillStyle = INK;
  const step = w / n;
  for (let i = -1; i < n + 1; i++) {
    g.beginPath();
    g.moveTo(i * step * 1 + (lean > 0 ? 0 : h * 0.7), 0);
    g.lineTo(i * step + step / 2 + (lean > 0 ? 0 : h * 0.7), 0);
    g.lineTo(i * step + step / 2 + (lean > 0 ? h * 0.7 : 0), h);
    g.lineTo(i * step + (lean > 0 ? h * 0.7 : 0), h);
    g.fill();
  }
  // a little light along the top edge, dark below
  const sh = g.createLinearGradient(0, 0, 0, h);
  sh.addColorStop(0, 'rgb(255 255 255 / 0.16)');
  sh.addColorStop(0.2, 'rgb(0 0 0 / 0)');
  sh.addColorStop(1, 'rgb(0 0 0 / 0.34)');
  g.fillStyle = sh;
  g.fillRect(0, 0, w, h);
  g.restore();
}

/** x, y: the board's top centre; open: the stick's angle in degrees. */
function slate({ scene, take, x, y, rot = 0, s = 1, open = 0, blur = 0 }) {
  const w = 560;
  const bh = 360;
  const sh = 50;
  g.save();
  if (blur) g.filter = `blur(${blur}px)`;
  g.translate(x, y);
  g.rotate((rot * Math.PI) / 180);
  g.scale(s, s);
  g.translate(-w / 2, 0);
  g.shadowColor = 'rgb(0 0 0 / 0.55)';
  g.shadowBlur = 50;
  g.shadowOffsetY = 18;
  const bg = g.createLinearGradient(0, 0, w * 0.5, bh);
  bg.addColorStop(0, '#24202e');
  bg.addColorStop(1, '#131118');
  g.fillStyle = bg;
  g.beginPath();
  g.roundRect(0, 0, w, bh + sh, 12);
  g.fill();
  g.shadowColor = 'transparent';
  // the fixed stick, and the one that claps, on its hinge at the left
  g.save();
  g.translate(0, 0);
  stripes(w, sh, 7, 1);
  g.restore();
  g.save();
  g.translate(16, -4);
  g.rotate((-open * Math.PI) / 180);
  g.translate(-16, -sh + 2);
  stripes(w, sh, 7, -1);
  g.fillStyle = '#b9b3cc';
  g.beginPath();
  g.arc(18, sh - 12, 5, 0, 7);
  g.fill();
  g.restore();

  g.strokeStyle = 'rgb(236 232 255 / 0.5)';
  g.lineWidth = 2;
  const line = (...p) => {
    g.beginPath();
    g.moveTo(p[0], p[1]);
    g.lineTo(p[2], p[3]);
    g.stroke();
  };
  const top = sh + 14;
  line(24, top + 78, w - 24, top + 78);
  line(24, top + 222, w - 24, top + 222);
  line(w * 0.62, top + 78, w * 0.62, top + 222);
  g.fillStyle = INK;
  g.textBaseline = 'alphabetic';
  g.font = '800 62px "Big Shoulders Display Variable"';
  g.fillText('ONE TAKE', 28, top + 60);
  const label = (t, lx, ly) => {
    g.font = '500 20px "Geist Variable"';
    g.fillStyle = 'rgb(236 232 255 / 0.62)';
    g.fillText(t, lx, ly);
    g.fillStyle = INK;
  };
  label('Scene', 28, top + 106);
  g.font = '800 104px "Big Shoulders Display Variable"';
  const fit = Math.min(1, 292 / g.measureText(scene).width);
  g.font = `800 ${Math.round(104 * fit)}px "Big Shoulders Display Variable"`;
  g.fillText(scene, 26, top + 202);
  label('Take', w * 0.62 + 20, top + 106);
  g.font = '800 104px "Big Shoulders Display Variable"';
  g.fillText(String(take), w * 0.62 + 18, top + 202);
  label('Director', 28, top + 252);
  g.font = '600 30px "Geist Variable"';
  g.fillText('S. A. Yaseen', 28, top + 288);
  label('Camera', w * 0.62 + 20, top + 252);
  g.font = '600 30px "Geist Variable"';
  g.fillText('6', w * 0.62 + 20, top + 288);
  g.restore();
}

/** The usual start of a take: the slate in front, its clap, and away. */
const CLAP = 10;
function opening(f, scene, take) {
  if (f > 27) return 0;
  const [hx, hy] = hand(f, take, 2);
  const open = f < CLAP - 3 ? 24 : 24 * (1 - in2((f - (CLAP - 3)) / 3));
  const away = in2((f - 17) / 9);
  slate({ scene, take, x: 640 + hx, y: 270 + hy + away * 620 + (f === CLAP ? 5 : f === CLAP + 1 ? -2 : 0), rot: -2.5 + away * 7, s: 1.08, open, blur: away * 5 });
  return f;
}

// -------------------------------------------------------- the microphone
// A furry windshield ("dead cat") on a pole: many short hairs, always the same.
let cat = null;
function microphone() {
  if (cat) return cat;
  const m = document.createElement('canvas');
  m.width = 460;
  m.height = 250;
  const q = m.getContext('2d');
  q.lineCap = 'round';
  const L = 270;
  const R = 52;
  for (let i = 0; i < 9500; i++) {
    const u = rnd(i);
    const v = rnd(i + 9999.5) * 2 - 1; // across, front face
    const end = Math.min(1, Math.sqrt(1 - Math.max(0, Math.abs(u - 0.5) * 2 - 0.62) ** 2 / 0.1444 || 0));
    const px = 95 + u * L;
    const py = 125 + v * R * (Number.isNaN(end) ? 0 : end);
    const len = 13 + 13 * rnd(i + 3.3);
    const a = Math.PI * 0.5 + (rnd(i + 7.7) - 0.5) * 1.5 + (u - 0.5) * 1.6;
    const lit = clamp(0.5 - v * 0.75 + (rnd(i + 5.1) - 0.5) * 0.5);
    const edge = clamp((Math.abs(v) - 0.62) / 0.38);
    // key light from above, a violet rim below from the set
    const base = [mix(22, 112, lit), mix(21, 108, lit), mix(27, 122, lit)];
    const rim = v > 0 ? [94, 72, 168] : [186, 182, 208];
    const k = edge * 0.6;
    q.strokeStyle = `rgb(${base.map((b, j) => Math.round(mix(b, rim[j], k))).join(' ')} / 0.85)`;
    q.lineWidth = 1 + rnd(i + 1.7) * 1.1;
    q.beginPath();
    q.moveTo(px, py);
    q.quadraticCurveTo(px + Math.cos(a) * len * 0.6, py + Math.sin(a) * len * 0.5, px + Math.cos(a) * len, py + Math.sin(a) * len + 4);
    q.stroke();
  }
  return (cat = m);
}
/** x, y: the middle of the microphone; it hangs from a pole off to the top left. */
function boomMic(x, y, rot) {
  g.save();
  g.filter = 'blur(1.6px)';
  g.translate(x, y);
  g.rotate((rot * Math.PI) / 180);
  // the pole, from behind the fur
  const p = g.createLinearGradient(0, -9, 0, 9);
  p.addColorStop(0, '#6b6580');
  p.addColorStop(0.35, '#2a2733');
  p.addColorStop(1, '#0d0c11');
  g.save();
  g.translate(-105, -4);
  g.rotate((16 * Math.PI) / 180);
  g.fillStyle = p;
  g.fillRect(-900, -8, 905, 16);
  g.fillStyle = '#17151d';
  g.fillRect(-70, -13, 58, 26);
  g.restore();
  g.drawImage(microphone(), -230, -125);
  g.restore();
}

// ------------------------------------------------------------- the sheet
let page = null;
function paper() {
  if (page) return page;
  const m = document.createElement('canvas');
  m.width = 850;
  m.height = 1202;
  const q = m.getContext('2d');
  q.fillStyle = '#f2f0f6';
  q.fillRect(0, 0, 850, 1202);
  q.fillStyle = '#17141f';
  q.font = '800 92px "Big Shoulders Display Variable"';
  q.fillText('Sheik Ahmed Yaseen', 70, 150);
  q.fillStyle = '#6d55c8';
  q.font = '600 30px "Geist Variable"';
  q.fillText('AI & Computer Vision Engineer', 72, 202);
  // the rest of it, as anyone sees a page coming at them
  let y = 270;
  for (let s = 0; s < 5; s++) {
    q.fillStyle = '#2b2638';
    q.fillRect(72, y, 150 + 70 * rnd(s + 2), 16);
    q.fillStyle = 'rgb(43 38 56 / 0.15)';
    q.fillRect(72, y + 28, 706, 2);
    y += 52;
    for (let l = 0; l < 4; l++) {
      q.fillStyle = 'rgb(43 38 56 / 0.4)';
      q.fillRect(72, y, 560 + 146 * rnd(s * 9 + l), 9);
      y += 26;
    }
    y += 26;
  }
  return (page = m);
}

/** The page over four corners (tl, tr, br, bl), bent by `bend`, as a mesh. */
function sheetOn(q, bend = 0, shade = 1, alpha = 1) {
  const im = paper();
  const N = 10;
  const at = (u, v) => {
    const x = mix(mix(q[0][0], q[1][0], u), mix(q[3][0], q[2][0], u), v);
    const y = mix(mix(q[0][1], q[1][1], u), mix(q[3][1], q[2][1], u), v);
    const b = bend * Math.sin(v * Math.PI * 1.3 + u * 1.1);
    return [x + b * 0.35, y + b];
  };
  g.save();
  g.globalAlpha = alpha;
  for (let j = 0; j < N; j++) {
    for (let i = 0; i < N; i++) {
      const [u0, v0, u1, v1] = [i / N, j / N, (i + 1) / N, (j + 1) / N];
      const P = [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)];
      const S = [[u0, v0], [u1, v0], [u1, v1], [u0, v1]].map(([u, v]) => [u * im.width, v * im.height]);
      for (const [a, b, d] of [[0, 1, 2], [0, 2, 3]]) {
        const [p0, p1, p2] = [P[a], P[b], P[d]];
        const [s0, s1, s2] = [S[a], S[b], S[d]];
        const den = (s1[0] - s0[0]) * (s2[1] - s0[1]) - (s2[0] - s0[0]) * (s1[1] - s0[1]);
        const m11 = ((p1[0] - p0[0]) * (s2[1] - s0[1]) - (p2[0] - p0[0]) * (s1[1] - s0[1])) / den;
        const m12 = ((p1[1] - p0[1]) * (s2[1] - s0[1]) - (p2[1] - p0[1]) * (s1[1] - s0[1])) / den;
        const m21 = ((p2[0] - p0[0]) * (s1[0] - s0[0]) - (p1[0] - p0[0]) * (s2[0] - s0[0])) / den;
        const m22 = ((p2[1] - p0[1]) * (s1[0] - s0[0]) - (p1[1] - p0[1]) * (s2[0] - s0[0])) / den;
        g.save();
        // a hair over the edge, so the seams between triangles don't show
        const cx = (p0[0] + p1[0] + p2[0]) / 3;
        const cy = (p0[1] + p1[1] + p2[1]) / 3;
        const grow = ([px, py]) => {
          const l = Math.hypot(px - cx, py - cy) || 1;
          return [px + ((px - cx) / l) * 0.9, py + ((py - cy) / l) * 0.9];
        };
        g.beginPath();
        g.moveTo(...grow(p0));
        g.lineTo(...grow(p1));
        g.lineTo(...grow(p2));
        g.closePath();
        g.clip();
        g.transform(m11, m12, m21, m22, p0[0] - m11 * s0[0] - m21 * s0[1], p0[1] - m12 * s0[0] - m22 * s0[1]);
        g.drawImage(im, 0, 0);
        g.restore();
      }
    }
  }
  if (shade < 1) {
    g.fillStyle = `rgb(20 14 40 / ${1 - shade})`;
    g.beginPath();
    [at(0, 0), at(0.5, 0), at(1, 0), at(1, 0.5), at(1, 1), at(0.5, 1), at(0, 1), at(0, 0.5)].forEach((p, i) => (i ? g.lineTo(...p) : g.moveTo(...p)));
    g.fill();
  }
  g.restore();
}

/** The mean of n drawings over what is on the canvas; paint gets 0 to 1. */
function shutter(n, paint) {
  const layer = () => Object.assign(document.createElement('canvas'), { width: W, height: H });
  const under = layer();
  under.getContext('2d').drawImage(c, 0, 0);
  const one = layer();
  for (let i = 0; i < n; i++) {
    g = one.getContext('2d');
    g.drawImage(under, 0, 0);
    paint((i + 0.5) / n);
    g = screen;
    g.globalAlpha = 1 / (i + 1);
    g.drawImage(one, 0, 0);
  }
  g.globalAlpha = 1;
}

// --------------------------------------------------------------- the set
function cover(im, x, y, w) {
  g.drawImage(im, x, y, w, (w * H) / W, 0, 0, W, H);
}
async function wave(k) {
  const [bg, im] = await Promise.all([img('blender/hero_hero/f_0180.png'), img(`blender/alive_wave_hero/f_${pad(k)}.png`)]);
  const [x, y] = [620, 250]; // a 1280x720 window on the 2560x1440 frame
  const s = bg.naturalWidth / 2560;
  g.drawImage(bg, x * s, y * s, W * s, H * s, 0, 0, W, H);
  g.drawImage(im, 784 - x, 376 - y);
}

// the contact section's own stage: the violet glow, the floor, the card he leans on
const CT = { x: -70, y: 22, s: 1.2 };
async function contact(k) {
  const im = await img(`blender/contact_act_hero/f_${pad(k)}.png`);
  const sky = g.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0, '#120f1e');
  sky.addColorStop(1, '#1b1532');
  g.fillStyle = sky;
  g.fillRect(0, 0, W, H);
  const glow = g.createRadialGradient(640, 330, 0, 640, 330, 640);
  glow.addColorStop(0, 'rgb(124 98 220 / 0.36)');
  glow.addColorStop(0.55, 'rgb(124 98 220 / 0.1)');
  glow.addColorStop(1, 'rgb(124 98 220 / 0)');
  g.fillStyle = glow;
  g.fillRect(0, 0, W, H);
  const X = (869 - CT.x) * CT.s;
  g.fillStyle = 'rgb(16 14 24 / 0.82)';
  g.strokeStyle = 'rgb(255 255 255 / 0.13)';
  g.lineWidth = 1.5;
  g.beginPath();
  g.roundRect(X, (33 - CT.y) * CT.s, 500, 1100, 28);
  g.fill();
  g.stroke();
  g.save();
  g.translate(-CT.x * CT.s, -CT.y * CT.s);
  g.scale(CT.s, CT.s);
  g.drawImage(im, 0, 0);
  g.restore();
}

// What a counting line with no fix makes of him.
let counts = null;
let footage = null;
async function counter() {
  if (counts) return;
  footage = await (await fetch(`${SRC}outtakes/count/frames.json`)).json();
  const CROSS = [98, 123, 130, 138];
  const STEPS = [1, 1, 1, 1, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144];
  let n = 0;
  let j = 0;
  let prev = footage[0];
  counts = footage.map((k) => {
    if (k < 146 && CROSS.some((x) => (k > prev ? prev < x && k >= x : false))) n += STEPS[j++] ?? 0;
    prev = k;
    return n;
  });
}

// ------------------------------------------------------------- the takes
const SHOTS = [
  {
    id: 'boom',
    n: 158,
    cues: [[86, 112, 'The mic’s in the shot.'], [122, 156, 'Cut. Lovely wave, though.']],
    async draw(f) {
      const k = Math.max(0, f - 14);
      if (k < 57) await wave(6 + k);
      else cover(await img(`outtakes/boom/f_${pad(Math.min(86, k - 57))}.jpg`), 620, 250, 1280);
      const inn = out3((f - 46) / 16);
      const bob = Math.exp(-Math.max(0, f - 62) / 10) * Math.sin(Math.max(0, f - 56) * 0.5) * 10;
      const gone = in2((f - 114) / 9);
      if (f > 46 && gone < 1) {
        const [hx, hy] = hand(f, 5, 2.2);
        boomMic(440 + hx - (1 - inn) * 90 - gone * 260, 96 + hy + bob - (1 - inn) * 330 - gone * 420, 8 - (1 - inn) * 16 - gone * 20);
      }
      opening(f, 'Hero', 4);
    },
  },
  {
    id: 'nap',
    n: 198,
    cues: [[8, 30, 'Action.'], [54, 80, '…Action?'], [92, 118, 'Is he asleep?'], [150, 186, 'Good morning.']],
    async draw(f) {
      const at = 134; // the clap: takes.js CLAP, 5.6 s
      const push = 1 + 0.05 * smooth(f / 198);
      const jolt = f >= at ? Math.exp(-(f - at) / 3) : 0;
      g.save();
      g.translate(640 + jolt * 9 * Math.sin(f * 2.4), 300 + jolt * 12 * Math.cos(f * 2.1));
      g.scale(push + jolt * 0.012, push + jolt * 0.012);
      g.translate(-640, -300);
      g.drawImage(await img(`outtakes/nap/f_${pad(f)}.jpg`), 0, 0, W, H);
      g.restore();
      // quietly, so as not to wake him
      const inn = smooth((f - 98) / 22);
      const away = in2((f - 150) / 12);
      if (f < 98 || away >= 1) return;
      const [hx, hy] = hand(f, 7, 2.4);
      const open = f < at - 3 ? 10 + 18 * smooth((f - 112) / 12) : 28 * (1 - in2((f - (at - 3)) / 3));
      // by his ear, where he can't miss it and nor can you
      slate({ scene: 'Hero', take: 7, x: 1046 + hx + (1 - inn) * 120 + away * 60, y: 318 + (1 - inn) * 460 + hy + away * 520 + (f === at ? 6 : f === at + 1 ? -3 : 0), rot: 4 + (1 - inn) * 8 + away * 6, s: 0.84, open: Math.max(0, open), blur: away * 4 });
    },
  },
  {
    id: 'count',
    n: 176,
    cues: [[58, 86, 'That’s one visitor.'], [108, 134, 'Still one.'], [146, 174, 'We’ll fix it in the code.']],
    async draw(f) {
      await counter();
      const i = clamp(f - 12, 0, footage.length - 1);
      const im = await img(`outtakes/count/f_${pad(i)}.jpg`);
      const w = 1520; // of the 2880x1800 page
      g.drawImage(im, 1315, 92, w, (w * H) / W, 0, 0, W, H);
      const n = counts[i];
      let since = 0;
      while (i - since > 0 && counts[i - since - 1] === n) since++;
      const was = counts[Math.max(0, i - since - 1)];
      const now = Math.round(mix(was, n, smooth((since + 1) / 4)));
      const pop = Math.exp(-since / 3) * (n > 0 ? 1 : 0);
      g.save();
      g.textBaseline = 'alphabetic';
      g.shadowColor = 'rgb(0 0 0 / 0.6)';
      g.shadowBlur = 18;
      g.fillStyle = 'rgb(237 237 238 / 0.74)';
      g.font = '500 30px "Geist Variable"';
      g.fillText('Visitors today', 72, 128);
      g.translate(70, 262);
      g.scale(1 + pop * 0.06, 1 + pop * 0.06);
      g.fillStyle = `rgb(${[0, 1, 2].map((j) => Math.round(mix([237, 237, 238][j], [94, 234, 212][j], pop))).join(' ')})`;
      g.font = '800 150px "Big Shoulders Display Variable"';
      g.fillText(String(now), 0, 0);
      g.restore();
      opening(f, 'Work', 12);
    },
  },
  {
    id: 'sheet',
    n: 138,
    cues: [[66, 92, 'That’s the lens.'], [104, 136, 'Did we get that?']],
    async draw(f) {
      const GO = 50; // the sheet leaves his hand (the act's frame 88)
      const HIT = GO + 8;
      const k = f < 14 ? 52 : f <= GO ? 52 + (f - 14) : f < 90 ? Math.min(96, 88 + (f - GO)) : Math.min(174, 96 + (f - 90));
      const jolt = f >= HIT ? Math.exp(-(f - HIT) / 3) : 0;
      g.save();
      g.translate(jolt * 12 * Math.sin(f * 2.3), jolt * 10 * Math.cos(f * 2));
      await contact(k);
      g.restore();
      if (f > GO) {
        const P = [[210.2, 519.2], [197.2, 498], [90.7, 467.6], [108.2, 465.8]].map(([x, y]) => [(x - CT.x) * CT.s, (y - CT.y) * CT.s]);
        // on the glass: bigger than the frame, not quite straight
        const T = (dy, rot) =>
          [[-760, -980], [760, -980], [760, 1170], [-760, 1170]].map(([x, y]) => {
            const a = (rot * Math.PI) / 180;
            return [650 + x * Math.cos(a) - y * Math.sin(a), 330 + x * Math.sin(a) + y * Math.cos(a) + dy];
          });
        // its corners in the render run bl, br, tr, tl for the page's
        const from = [P[3], P[2], P[1], P[0]];
        if (f < HIT) {
          // It crosses the room in a third of a second: the shutter's blur is
          // the mean of 28 moments of the half frame it is open.
          const to = T(0, -7);
          shutter(28, (s) => {
            const u = clamp((f - GO - 0.5 + s * 0.5) / 8) ** 2.6;
            sheetOn(from.map((p, i) => [mix(p[0], to[i][0], u), mix(p[1], to[i][1], u)]), mix(8, 70, u) * Math.sin((f + s * 0.5) * 1.7));
          });
        } else {
          // It sticks, thinks about it, peels off and goes.
          const slip = 26 * smooth((f - HIT - 8) / 14) + 1500 * in2((f - 82) / 17);
          const rot = -7 - 2 * smooth((f - HIT - 8) / 14) - 13 * in2((f - 82) / 17);
          const q = T(slip, rot);
          if (slip < 1480) {
            g.save();
            g.filter = `blur(${f < 82 ? 2.5 : 4}px)`;
            sheetOn(q, 14 * jolt + 26 * in2((f - 82) / 17), 0.8);
            g.restore();
          }
        }
      }
      opening(f, 'Contact', 2);
    },
  },
  {
    id: 'end',
    n: 72,
    cues: [],
    card: true,
    async draw(f) {
      g.fillStyle = '#0a0a0c';
      g.fillRect(0, 0, W, H);
      g.globalAlpha = smooth((f - 4) / 10) * (1 - smooth((f - 66) / 6));
      g.fillStyle = '#ededee';
      g.textAlign = 'center';
      g.font = '800 92px "Big Shoulders Display Variable"';
      g.fillText('Nobody was counted twice', 640, 350);
      g.fillText('in the making of this page.', 640, 446);
      g.textAlign = 'left';
      g.globalAlpha = 1;
    },
  },
];

export const N = SHOTS.reduce((a, s) => a + s.n, 0);
let t0 = 0;
export const STARTS = Object.fromEntries(SHOTS.map((s) => [s.id, (t0 += s.n) - s.n]));
/** The voice behind the camera: [from, to, text], seconds in the reel. */
export const CUES = SHOTS.flatMap((s) => s.cues.map(([a, b, text]) => [(STARTS[s.id] + a) / FPS, (STARTS[s.id] + b) / FPS, text]));

/** The set monitor's own marks: the corners, the light, the clock. */
function monitor(i) {
  g.save();
  g.strokeStyle = 'rgb(237 237 238 / 0.5)';
  g.lineWidth = 2;
  for (const [x, y, a, b] of [[28, 28, 1, 1], [W - 28, 28, -1, 1], [28, H - 28, 1, -1], [W - 28, H - 28, -1, -1]]) {
    g.beginPath();
    g.moveTo(x + a * 30, y);
    g.lineTo(x, y);
    g.lineTo(x, y + b * 30);
    g.stroke();
  }
  g.font = '500 22px "Geist Mono Variable"';
  g.textAlign = 'right';
  g.textBaseline = 'alphabetic';
  g.fillStyle = 'rgb(237 237 238 / 0.8)';
  g.shadowColor = 'rgb(0 0 0 / 0.8)';
  g.shadowBlur = 8;
  const s = Math.floor(i / FPS);
  g.fillText(`00:${pad(s, 2)}:${pad(i % FPS, 2)}`, W - 52, 66);
  if (i % FPS < 14) {
    g.fillStyle = '#fb4d5f';
    g.beginPath();
    g.arc(W - 196, 59, 7, 0, 7);
    g.fill();
  }
  g.restore();
}

export async function draw(i) {
  let f = i;
  const s = SHOTS.find((x) => (f < x.n ? true : ((f -= x.n), false)));
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.filter = 'none';
  g.globalAlpha = 1;
  g.clearRect(0, 0, W, H);
  await s.draw(f);
  if (!s.card) monitor(i);
}

/** The still before it plays: its first frame, but nobody there yet (he is
 * standing just above it on the page) and the slate says what this is. */
export async function poster() {
  g.setTransform(1, 0, 0, 1, 0, 0);
  const bg = await loadPlate();
  const s = bg.naturalWidth / 2560;
  g.drawImage(bg, 620 * s, 250 * s, W * s, H * s, 0, 0, W, H);
  // (to the right: the page's button is at the bottom left)
  slate({ scene: 'Outtakes', take: '1–12', x: 850, y: 270, rot: -2.5, s: 1.08, open: 24 });
}
async function loadPlate() {
  const im = new Image();
  im.src = '/hero/live/plate_end.png';
  await im.decode();
  return im;
}

await Promise.all(['800 92px "Big Shoulders Display Variable"', '600 30px "Geist Variable"', '500 22px "Geist Mono Variable"'].map((f) => document.fonts.load(f, 'Aa0')));
window.reel = { N, FPS, CUES, STARTS, draw, poster, c };
const at = document.getElementById('at');
at.max = N - 1;
at.value = new URLSearchParams(location.search).get('f') ?? 0;
const show = async () => {
  await draw(+at.value);
  document.getElementById('say').textContent = `${at.value} / ${N}`;
};
at.addEventListener('input', show);
await show();
