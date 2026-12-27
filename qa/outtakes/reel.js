/**
 * His outtakes (dev only): cut together here, and filmed picture by picture by
 *
 *   node scripts/build-outtakes.mjs
 *
 *   boom    he waves; the microphone is in it, and he sees it
 *   nap     he waits for "action", and nods off; the slate's clap wakes him
 *   count   his finger on the counting line, with a counter that has no fix
 *   steam   he drinks, and his glasses steam up: he can't see the slate
 *   sheet   the résumé, dealt like a card: at the lens
 *
 * Footage: the real page, by ./record.mjs (build/assets/character/outtakes/). The slates and the microphone are drawn here, as in
 * reel.js. The voice behind the camera is in CUES: subtitles, shown by the page as text, not burnt in. 30 pictures a second, as he moves.
 */
import '@fontsource-variable/geist';
import '@fontsource-variable/geist-mono';
import '@fontsource-variable/big-shoulders-display';

const W = 1280;
const H = 720;
export const FPS = 30;
const c = document.getElementById('c');
const g = c.getContext('2d');
g.imageSmoothingQuality = 'high';
const SRC = '/build/assets/character/outtakes/';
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
    if (cache.size > 40) cache.delete(cache.keys().next().value);
  }
  return cache.get(src);
}
/** Picture f of a take, through a window [middle x, middle y, how wide] on its 2560x1440; jolt: how hard the camera was knocked. */
async function take(name, f, [x, y, w], jolt = 0, at = f) {
  const im = await img(`${name}/f_${pad(Math.max(1, f + 1))}.jpg`);
  const h = (w * H) / W;
  const k = jolt * w * 0.008;
  const X = clamp(x - w / 2 + k * Math.sin(at * 2.4), 0, 2560 - w);
  const Y = clamp(y - h / 2 + k * Math.cos(at * 2.1), 0, 1440 - h);
  g.drawImage(im, X, Y, w, h, 0, 0, W, H);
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
const CLAP = 12;
function opening(f, scene, take) {
  if (f > 34) return;
  const [hx, hy] = hand(f, take, 2);
  const open = f < CLAP - 4 ? 24 : 24 * (1 - in2((f - (CLAP - 4)) / 4));
  const away = in2((f - 21) / 12);
  slate({ scene, take, x: 640 + hx, y: 270 + hy + away * 620 + (f === CLAP ? 5 : f === CLAP + 1 ? -2 : 0), rot: -2.5 + away * 7, s: 1.08, open, blur: away * 5 });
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

// ------------------------------------------------------------- the takes
const SHOTS = [
  {
    id: 'boom',
    n: 200,
    cues: [[106, 138, 'The mic’s in the shot.'], [150, 194, 'Cut. Lovely wave, though.']],
    async draw(f) {
      await take('boom', f, [1330, 470, 1230]);
      const inn = out3((f - 58) / 20);
      const bob = Math.exp(-Math.max(0, f - 78) / 12) * Math.sin(Math.max(0, f - 70) * 0.4) * 10;
      const gone = in2((f - 144) / 12);
      if (f > 58 && gone < 1) {
        const [hx, hy] = hand(f, 5, 2.2);
        boomMic(400 + hx - (1 - inn) * 90 - gone * 260, 104 + hy + bob - (1 - inn) * 330 - gone * 420, 8 - (1 - inn) * 16 - gone * 20);
      }
      opening(f, 'Hero', 4);
    },
  },
  {
    id: 'nap',
    n: 252,
    cues: [[10, 38, 'Action.'], [68, 100, '…Action?'], [116, 148, 'Is he asleep?'], [190, 236, 'Good morning.']],
    async draw(f) {
      const at = 168; // the clap
      const jolt = f >= at ? Math.exp(-(f - at) / 4) : 0;
      await take('nap', f, [1500, 620, 1560 - 80 * smooth(f / 252)], jolt);
      // (quietly, so as not to wake him)
      const inn = smooth((f - 122) / 28);
      const away = in2((f - 196) / 15);
      if (f < 122 || away >= 1) return;
      const [hx, hy] = hand(f, 7, 2.4);
      const open = f < at - 4 ? 10 + 18 * smooth((f - 142) / 14) : 28 * (1 - in2((f - (at - 4)) / 4));
      slate({ scene: 'Hero', take: 7, x: 1092 + hx + (1 - inn) * 120 + away * 60, y: 318 + (1 - inn) * 460 + hy + away * 520 + (f === at ? 6 : f === at + 1 ? -3 : 0), rot: 4 + (1 - inn) * 8 + away * 6, s: 0.84, open: Math.max(0, open), blur: away * 4 });
    },
  },
  {
    id: 'count',
    n: 230,
    cues: [[46, 80, 'That’s one visitor.'], [140, 172, 'Still one.'], [186, 226, 'We’ll fix it in the code.']],
    async draw(f) {
      await take('count', f, [1560, 575, 1900 - 90 * smooth(f / 230)]);
      opening(f, 'Work', 12);
    },
  },
  {
    id: 'steam',
    n: 232,
    cues: [[80, 104, 'Action.'], [116, 146, 'Can he see us?'], [192, 226, 'There he is.']],
    async draw(f) {
      const at = 76; // clapped right in front of him
      await take('steam', f, [2060, 330, 1000]);
      const inn = out3((f - 52) / 18);
      const away = in2((f - 146) / 14);
      if (f >= 52 && away < 1) {
        const [hx, hy] = hand(f, 9, 2.2);
        const open = f < at - 4 ? 26 : 26 * (1 - in2((f - (at - 4)) / 4));
        slate({ scene: 'Experience', take: 3, x: 330 + hx - (1 - inn) * 200 - away * 60, y: 330 + (1 - inn) * 470 + hy + away * 500 + (f === at ? 6 : f === at + 1 ? -3 : 0), rot: -5 - (1 - inn) * 8 - away * 6, s: 0.8, open, blur: away * 4 });
      }
    },
  },
  {
    id: 'sheet',
    n: 180,
    cues: [[82, 112, 'That’s the lens.'], [132, 174, 'Did we get that?']],
    async draw(f) {
      const jolt = f >= HIT ? Math.exp(-(f - HIT) / 4) : 0;
      await take('sheet', f, [1230, 830, 1800], jolt);
      opening(f, 'Contact', 2);
    },
  },
  {
    id: 'end',
    n: 90,
    cues: [],
    card: true,
    async draw(f) {
      g.fillStyle = '#0a0a0c';
      g.fillRect(0, 0, W, H);
      g.globalAlpha = smooth((f - 5) / 12) * (1 - smooth((f - 82) / 7));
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
const HIT = 68; // the sheet is on the lens (record.mjs says when)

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

/** The still before it plays: his room, with nobody there yet (he stands just above it on the page), and the slate says what this is. */
export async function poster() {
  g.setTransform(1, 0, 0, 1, 0, 0);
  const im = new Image();
  im.src = '/build/assets/character/hero/set/f_0240.webp';
  await im.decode();
  const k = im.naturalWidth / 1280;
  g.drawImage(im, 160 * k, 60 * k, 960 * k, 540 * k, 0, 0, W, H);
  // (to the right: the page's button is at the bottom left)
  slate({ scene: 'Outtakes', take: '1–12', x: 850, y: 270, rot: -2.5, s: 1.08, open: 24 });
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
