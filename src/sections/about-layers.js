/**
 * About, in layers.
 *
 * "I build the whole system, not just the model." The word "system," slips off
 * its line, and the system goes with it: five sheets of glass (the cameras, the
 * model, tracking, the API, the dashboard) drift out of line until nothing on
 * them can be read. He sizes the word up, lifts it, checks it for level and
 * gives it the last degree with one finger; the sheets slide into one another
 * and run: the store's own entrance, with every person found, followed, sent on
 * and counted.
 *
 * From far to near:
 *
 *   1  the hall        a far picture and a near one (anim/about_room.py), and the
 *                      same far one with a light over the sheets, faded in
 *   2  the sheets      in 3D (class System), with their reflection in the floor
 *   3  him             all of him, behind the words (hero-him.js draws him)
 *   4  the headline    live text; "system," turns on its nail
 *   5  his hands       what of him is nearer than the letters, over them
 *   6  the proofs      four sheets in front; each lights its part of the system
 *
 * One clock for all of it: the picture of him on show says how far the word is
 * turned (its `tilt`), and the sheets follow the word, each on a spring of its
 * own, so the word never leaves his hands and the glass moves like glass.
 *
 * He does it once, by himself, when you get there; after that he looks about,
 * and if you knock the word (a click) he puts it back. Phones, touch and reduced
 * motion get the end of it as a still; with motion off he is not there.
 *
 * Everything is placed in em of the headline from its top left corner, as in
 * scripts/blender/character/anim/acts/about_set.py.
 */
import '../styles/about-layers.css';
import { asset } from '../core/asset.js';
import { gsap } from '../core/motion.js';
import { isCoarsePointer } from '../core/device.js';
import { NEAR, ahead, inLine } from '../core/line.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { PART } from '../character/clip-parts.js';
import { Pics } from '../character/pics.js';
import { addSpot } from '../character/spots.js';
import { Him } from './hero-him.js';
import { Looker } from './him-looks.js';

const DIR = '/him/about';
const WIDE = '(min-width: 900px)';
const FLOOR = 4.25; // em: the floor under the words, from the headline's top
const AHEAD = 12; // pictures of him decoded before they are due
const SLIP = 600; // ms after he is there that the word slips
const SIZE_UP = 1700; // ms at least that he looks at it like that before he begins
const SWING = { damp: 4.2, turn: 2 * Math.PI * 1.35 }; // on its nail: past it once, and still
const el = (tag, cls, html = '') => Object.assign(document.createElement(tag), { className: cls, innerHTML: html });
const clamp = (v, a = -1, b = 1) => Math.max(a, Math.min(b, v));
const between = (a, b) => a + Math.random() * (b - a);

/**
 * The sheets, from the back one to the front one. out: where a sheet has gone when
 * the word hangs at its worst (em right, down, towards you; degrees turned in the
 * picture, and about the upright). w, z: its spring, how quick and how soft.
 */
const SHEETS = [
  { key: 'cameras', name: 'cameras', out: [-0.10, 0.10, -0.6, -6, -12], w: 5.2, z: 0.62, at: 0 },
  { key: 'model', name: 'the model', out: [0.70, -0.66, -2.4, 7, 12], w: 6.4, z: 0.55, at: 21 },
  { key: 'tracking', name: 'tracking', out: [-0.42, -0.46, 0.3, 5, -24], w: 7.2, z: 0.5, at: 46 },
  { key: 'api', name: 'API', out: [0.62, 0.34, -0.4, -7, 4], w: 6.0, z: 0.58, at: 69 },
  { key: 'dashboard', name: 'dashboard', out: [-0.10, 0.40, 0.9, 7, -14], w: 5.6, z: 0.6, at: 80 },
];
const GAP = 0.085; // em between two sheets that stand in line
const STEP = [-0.045, 0.036]; // and how far each one's edge shows past the last
const TURN = -17; // degrees: how the whole of it stands to us

/** The five sheets: where they are, and what runs on them. */
class System {
  constructor(home) {
    this.home = home;
    this.box = el('div', 'al-depth');
    this.box.setAttribute('aria-hidden', 'true');
    this.group = el('div', 'al-system');
    this.box.append(this.group);
    home.append(this.box);
    this.sheets = SHEETS.map((s, i) => {
      const sheet = el('div', `al-sheet is-${s.key}`);
      const inner = el('div', 'al-in');
      const back = `translate(${-(i - 2) * STEP[0]}em, ${-(i - 2) * STEP[1]}em)`; // the edges are set apart, what is on them is not
      inner.style.transform = back;
      const name = el('span', 'al-name', s.name);
      name.style.left = `${s.at}%`;
      name.style.setProperty('--n', i);
      // (its place is said in the stack's em, the type is its own)
      name.style.translate = `calc(var(--al) * var(--k, 1) * ${-(i - 2) * STEP[0]}) calc(var(--al) * var(--k, 1) * ${-(i - 2) * STEP[1]})`;
      sheet.append(inner, name);
      this.group.append(sheet);
      return { ...s, i, sheet, inner, label: name, x: 0, v: 0, up: 0, uv: 0 };
    });
    const on = (key) => this.sheets.find((s) => s.key === key).inner;
    this.film = el('video', 'al-film');
    // (The WebM is unpacked by the browser, not by the graphics chip, whose decoder holds up every picture for 0.1 s when it is shut down: pack_about.py.)
    this.kind = this.film.canPlayType('video/webm; codecs="vp9"') ? 'webm' : 'mp4';
    Object.assign(this.film, { muted: true, playsInline: true, loop: true, preload: 'auto', disablePictureInPicture: true });
    on('cameras').prepend(this.film, el('span', 'al-cam', '<i></i>cam 01 · entrance'));
    this.draw = Object.fromEntries(['model', 'tracking'].map((k) => {
      const c = el('canvas', 'al-draw');
      on(k).prepend(c);
      return [k, c.getContext('2d')];
    }));
    this.feed = el('ol', 'al-feed');
    on('api').prepend(this.feed);
    this.bars = Array.from({ length: 14 }, () => el('i', ''));
    const board = el('div', 'al-board', '<p><b>0</b><span>in view now</span></p><p><b>0</b><span>came in</span></p><div class="al-bars"></div>');
    board.querySelector('.al-bars').append(...this.bars);
    [this.now, this.came] = board.querySelectorAll('b');
    on('dashboard').prepend(board);
    this.mirror = el('canvas', 'al-mirror');
    [this.mirror.width, this.mirror.height] = [108, 120];
    this.group.append(this.mirror);
    this.whole = null;
    this.entered = 0;
    this.counts = [];
    this.shown = -1;
    this.lit = null; // the part a proof has asked for
  }

  /** The recording it runs on, and who is where in it. */
  bring() {
    this.asked ??= Promise.all([
      // (its picture first; the film waits for its turn with him: a browser would leave it till last)
      Object.assign(new Image(), { fetchPriority: 'high', src: (this.film.poster = asset(`${DIR}/cam.webp`)) }),
      fetch(asset(`${DIR}/cam.json`)).then((r) => r.json()).then((d) => (this.data = d)),
      inLine(this.home, (priority, signal) => fetch(asset(`${DIR}/cam.${this.kind}`), { priority, signal }).then((r) => (r.ok ? r.blob() : Promise.reject(new Error(`cam: ${r.status}`)))), { first: true }).then((film) => {
        this.film.src = URL.createObjectURL(film);
        this.play();
      }),
    ]).catch((e) => {
      this.asked = null;
      console.warn('[about-layers]', e);
    });
  }

  /** Runs, or stands still and dark. */
  run(on) {
    if (on === this.whole) return;
    this.whole = on;
    this.box.classList.toggle('is-whole', on);
    // (A live feed: it goes on from the picture it stopped at, and what was counted stays counted.)
    if (on) this.play();
    else this.film.pause();
  }

  play() {
    if (this.whole && !this.still) this.film.play().catch(() => {});
  }

  /** Straight away as it is when the word hangs at this angle. */
  set(spread) {
    for (const s of this.sheets) Object.assign(s, { x: spread, v: 0 });
  }

  /** spread: 0 in line .. 1 as far out as it goes. look: the pointer, -1..1. */
  step(s, spread, look, t) {
    let far = 0;
    let lift = 0; // a part that is asked for comes forward with all that is in front of it, so no sheet ever passes through another,
    let over = 0; // and what is in front of it fades
    for (const m of this.sheets) {
      for (let n = 0; n < 2; n++) { // two small steps: a stiff spring stays calm on a slow screen
        m.v += (-m.w * m.w * (m.x - spread) - 2 * m.z * m.w * m.v) * (s / 2);
        m.x += m.v * (s / 2);
      }
      const want = this.lit === m.key ? 1 : 0;
      m.uv += (-90 * (m.up - want) - 15 * m.uv) * s;
      m.up += m.uv * s;
      far = Math.max(far, Math.abs(m.x) + Math.abs(m.v) * 0.12);
      lift += m.up * 0.6;
      this.place(m, t, lift);
      m.inner.style.opacity = over > 0.002 ? (1 - 0.96 * clamp(over, 0, 1)).toFixed(3) : '';
      over += m.up;
    }
    this.group.style.transform = `rotateY(${(TURN + look.x * 3.2).toFixed(3)}deg) rotateX(${(-look.y * 2).toFixed(3)}deg)`;
    if (spread === 0 && far < 0.035) this.run(true);
    else if (spread > 0.12) this.run(false);
  }

  place(m, t, lift) {
    const [x, y, z, r, ry] = m.out;
    const k = m.x;
    const n = m.i - 2;
    const float = Math.min(Math.abs(k), 1) * 0.05; // out of line they hang free
    const fx = float * Math.sin(t / 1900 + m.i * 2.1);
    const fy = float * Math.sin(t / 1500 + m.i * 1.3);
    m.label.classList.toggle('is-in', Math.abs(k) < 0.05 && Math.abs(m.v) < 0.5); // its name comes up as it clicks into place
    m.sheet.style.transform = `translate3d(${(x * k + n * STEP[0] + fx - m.up * 0.16).toFixed(4)}em, ${(y * k + n * STEP[1] + fy - m.up * 0.05).toFixed(4)}em, ${(z * k + n * GAP + lift).toFixed(4)}em) rotateZ(${(r * k).toFixed(3)}deg) rotateY(${(ry * k).toFixed(3)}deg)`;
  }

  /** What each sheet makes of the picture that is on. */
  tick() {
    const { data } = this;
    if (!data) return;
    const i = Math.floor(this.film.currentTime * data.fps + 0.01) % data.count;
    if (i === this.shown && this.size === this.sheets[0].sheet.offsetWidth) return;
    const jump = i !== this.shown + 1;
    this.shown = i;
    this.people(i);
    if (!this.whole) return;
    if (this.film.readyState > 1) this.mirror.getContext('2d').drawImage(this.film, 0, 0, this.mirror.width, this.mirror.height);
    for (const [f, id, way] of data.events) {
      if (f !== i && !(jump && f < i && f > i - 6)) continue;
      if (way > 0) this.came.textContent = String(++this.entered);
      const card = el('li', '', `<span>POST /events</span><code>{ "track": ${id},<br>&nbsp;&nbsp;"event": "${way > 0 ? 'entered' : 'left'}",<br>&nbsp;&nbsp;"camera": "entrance" }</code>`);
      this.feed.prepend(card);
      while (this.feed.children.length > 1) this.feed.lastChild.remove();
    }
    const n = data.people[i].length;
    this.now.textContent = String(n);
    if (i % 5 === 0 || jump) {
      this.counts.push(n);
      const last = this.counts.slice(-this.bars.length);
      this.bars.forEach((b, k) => {
        const v = last[k - (this.bars.length - last.length)];
        b.style.transform = `scaleY(${v == null ? 0.03 : 0.08 + 0.92 * Math.min(v / 7, 1)})`;
        b.className = k === this.bars.length - 1 ? 'is-now' : '';
      });
    }
  }

  people(i) {
    const { data } = this;
    const css = (this.size = this.sheets[0].sheet.offsetWidth);
    if (!css) return;
    const W = Math.round(css * Math.min((devicePixelRatio || 1) * 1.25, 2));
    const H = Math.round((W * data.h) / data.w);
    const u = W / 430; // the sketch's own px
    for (const g of Object.values(this.draw)) {
      if (g.canvas.width !== W) [g.canvas.width, g.canvas.height] = [W, H];
      g.clearRect(0, 0, W, H);
      Object.assign(g, { lineCap: 'round', lineJoin: 'round' });
      g.font = `500 ${11.5 * u}px "Geist Mono Variable", ui-monospace, monospace`;
    }
    const { model: a, tracking: b } = this.draw;
    for (const [id, x0, y0, x1, y1, fx, fy] of data.people[i]) {
      const [x, y, r, d] = [x0 * W, y0 * H, x1 * W, y1 * H];
      const c = Math.min(r - x, d - y) * 0.24;
      const cut = (e, v) => e > v * 0.012 && e < v * 0.988; // a corner off the picture is not drawn
      a.strokeStyle = '#7ef0c9';
      a.lineWidth = 2 * u;
      a.beginPath();
      for (const [px, py, sx, sy] of [[x, y, 1, 1], [r, y, -1, 1], [r, d, -1, -1], [x, d, 1, -1]]) {
        if (!cut(px, W) || !cut(py, H)) continue;
        a.moveTo(px + sx * c, py);
        a.lineTo(px, py);
        a.lineTo(px, py + sy * c);
      }
      a.stroke();
      if (r - x > 44 * u && y > 22 * u) {
        a.fillStyle = '#7ef0c9';
        a.fillText('person', Math.max(x, 4 * u), y - 7 * u);
      }
      // where they came from: a dot for every other picture of the last three seconds
      b.fillStyle = '#c3b1ff';
      for (let k = 2; k < 46 && i - k >= 0; k += 2) {
        const p = data.people[i - k].find((q) => q[0] === id);
        if (!p) break;
        b.globalAlpha = 0.9 * (1 - k / 48);
        b.beginPath();
        b.arc(p[5] * W, p[6] * H, 1.9 * u, 0, 7);
        b.fill();
      }
      b.globalAlpha = 1;
      if (fy > 0.985 || fx < 0.03 || fx > 0.97 || d - y < 60 * u) continue;
      const tag = `ID ${id}`;
      const w = b.measureText(tag).width + 13 * u;
      b.beginPath();
      b.roundRect(fx * W - w / 2, fy * H + 5 * u, w, 18 * u, 9 * u);
      b.fill();
      b.fillStyle = '#170d38';
      b.fillText(tag, fx * W - w / 2 + 6.5 * u, fy * H + 18 * u);
    }
  }

  dispose() {
    this.film.pause();
    this.film.removeAttribute('src');
    this.film.load();
    this.box.remove();
  }
}

/** His pictures: fetched whole, decoded a few ahead of the one that is on. */
class Reel {
  /** files: where his pictures come from (Pics). */
  constructor(info, files) {
    Object.assign(this, { info, files });
    this.blobs = new Map(); // piece -> [{ him, over }]
    this.pics = new Map(); // "piece/frame" -> { him, over } decoded
  }

  async load(piece, from = 0, to = this.info.pieces[piece].count) {
    const { count, over } = this.info.pieces[piece];
    if (!this.blobs.has(piece)) this.blobs.set(piece, Array(count).fill(null));
    const list = this.blobs.get(piece);
    const before = new Map(over.map((i, n) => [i, n + 1])); // (what of him is in front of the word: only where something is)
    let next = from;
    await Promise.all(Array.from({ length: 2 * PART }, async () => {
      while (next < to && !this.gone) {
        const i = next++;
        if (list[i]) continue;
        const [him, front] = await Promise.all([this.files.get(`him/${piece}`, i + 1), before.has(i) ? this.files.get(`over/${piece}`, before.get(i)) : null]);
        list[i] = { him, over: front };
      }
    }));
  }

  /** Its last picture only, from a file of its own: for whoever gets a still. */
  async still(piece, end) {
    const r = await fetch(asset(`${DIR}/still.webp`));
    if (!r.ok) throw new Error(`still: ${r.status}`);
    this.blobs.set(piece, Object.assign(Array(end + 1).fill(null), { [end]: { him: await r.blob(), over: null } }));
  }

  /** Can it play? All of it is here, or at least its first n pictures: the rest arrives faster than he moves. */
  ready(piece, n = Infinity) {
    return !!this.blobs.get(piece)?.slice(0, n).every(Boolean);
  }

  /** The picture, if it is decoded; it and those after it are asked for. want: [[piece, frame], …] in the order they come. */
  get(want) {
    const keep = new Set(want.map(([p, i]) => `${p}/${i}`));
    for (const [k, v] of this.pics) if (!keep.has(k)) this.pics.delete(k), [v?.him, v?.over].forEach((b) => b?.close());
    for (const [p, i] of want) {
      const k = `${p}/${i}`;
      const b = this.blobs.get(p)?.[i];
      if (this.pics.has(k) || !b) continue;
      this.pics.set(k, null);
      Promise.all([b.him, b.over].map((x) => x && createImageBitmap(x, { premultiplyAlpha: 'premultiply' }))).then(([him, over]) => {
        if (this.gone || !this.pics.has(k)) [him, over].forEach((x) => x?.close());
        else this.pics.set(k, { him, over });
      });
    }
    return this.pics.get(`${want[0][0]}/${want[0][1]}`);
  }

  dispose() {
    this.gone = true;
    this.pics.forEach((v) => [v?.him, v?.over].forEach((b) => b?.close()));
    this.pics.clear();
    this.blobs.clear();
  }
}

class About {
  constructor(section) {
    this.section = section;
    this.mq = matchMedia(WIDE);
    this.want = { x: 0, y: 0 };
    this.at = { x: 0, y: 0 };
    this.build();
    const change = () => this.near && this.mode !== this.is && this.set();
    this.mq.addEventListener('change', change);
    onMotionChange(change);
    // Nothing is fetched for a visitor who never gets this far.
    const io = new IntersectionObserver((es, _, e = es.at(-1)) => {
      if (!e.isIntersecting) return;
      io.disconnect();
      this.near = true;
      this.stage.classList.add('is-near');
      this.set();
    }, { rootMargin: NEAR });
    io.observe(this.stage);
    this.files = new Pics(DIR, this.stage);
    ahead(() => this.first());
    new IntersectionObserver((es, _, e = es.at(-1)) => this.show(e.isIntersecting), { rootMargin: '10% 0px' }).observe(this.stage);
    addEventListener('pointermove', (e) => {
      if (e.pointerType === 'touch') return;
      this.want = { x: (e.clientX / innerWidth) * 2 - 1, y: (e.clientY / innerHeight) * 2 - 1 };
      this.here = { x: e.clientX, y: e.clientY };
      this.seen = performance.now();
    }, { passive: true });
    this.head.addEventListener('click', (e) => e.target.closest('.ab-word') && this.knock());
    addSpot('about', { frame: 'half a minute', spot: () => this.spot(), hit: (x, y) => this.on && this.phase === 'rest' && this.hit(x, y) });
    if (import.meta.env.DEV) window.__about = this;
  }

  /** 'live', 'still' or null (he isn't here). */
  get mode() {
    const level = motionLevel();
    if (level === 'off') return null;
    return level === 'full' && this.mq.matches && !isCoarsePointer() ? 'live' : 'still';
  }

  /** The page's own words, lifted into the room. */
  build() {
    const { section } = this;
    section.classList.add('is-layered');
    this.stage = el('div', 'al-stage');
    const img = (k) => `<img class="al-room is-${k}" data-src="${DIR}/room/${k}.webp" alt="" aria-hidden="true" fetchpriority="high">`;
    this.stage.innerHTML = `<div class="al-hall" aria-hidden="true">${img('back')}${img('lit')}${img('mid')}</div><div class="al-shade" aria-hidden="true"></div>`;
    this.rooms = Object.fromEntries(['back', 'lit', 'mid'].map((k) => [k, this.stage.querySelector(`.is-${k}`)]));
    this.system = new System(this.stage);
    this.head = section.querySelector('.ab-head');
    this.title = this.head.querySelector('.section-title');
    const words = el('div', 'al-words');
    words.append(section.querySelector('.eyebrow'), this.head);
    this.stage.append(words);
    this.front = el('div', 'al-front');
    this.grid = section.querySelector('#proof-grid');
    this.front.append(this.grid);
    section.prepend(this.stage, this.front);
    const part = { '6 cams': 'cameras', '2.4×': 'model', 'Client software': 'api', 'Top contributor': 'model' };
    this.proofs = new Map([...this.grid.children].map((p) => {
      const said = p.querySelector('.proof-value, .proof-word');
      return [p, part[said.dataset.value ?? said.textContent.trim()] ?? 'dashboard'];
    }));
    const over = (p) => (this.system.lit = p && this.system.whole ? this.proofs.get(p) : null);
    this.grid.addEventListener('pointerover', (e) => e.pointerType === 'mouse' && over(e.target.closest('.proof')));
    this.grid.addEventListener('pointerleave', () => over(null));
    this.grid.addEventListener('focusin', (e) => over(e.target.closest('.proof')));
    this.grid.addEventListener('focusout', () => over(null));
  }

  /** What it is first seen with: the hall, the system and him. */
  async first() {
    Object.values(this.rooms).forEach((i) => (i.src ||= asset(i.dataset.src)));
    this.system.bring();
    if (this.mode === 'still') return void (new Image().src = asset(`${DIR}/still.webp`));
    if (!this.mode) return;
    const { over } = (await this.whole()).pieces.about_think;
    await Promise.all([this.files.get('him/about_think', 1, 'high'), over.length && this.files.get('over/about_think', 1, 'high')]);
  }

  /** What there is of him here. */
  whole() {
    this.told ??= fetch(asset(`${DIR}/about.json`), { priority: 'high' }).then((r) => r.json());
    this.told.catch(() => (this.told = null)); // (whoever comes later asks again)
    return this.told;
  }

  async set() {
    this.leave();
    const mode = (this.is = this.mode);
    this.first().catch(() => {}); // (what is wrong is said below)
    this.system.still = mode !== 'live';
    if (mode !== 'live') {
      this.tilt(0);
      this.system.set(0);
      this.system.step(0, 0, { x: 0, y: 0 }, 0);
      this.system.whole = null;
      this.poster();
    }
    if (!mode) return;
    try {
      this.info = await this.whole();
      if (this.is !== mode) return;
      this.arrive(mode);
      const { reel } = this;
      const end = this.info.pieces.about.count - 1;
      if (mode === 'still') {
        await reel.still('about', end);
        const pic = async () => { for (let k = 0; k < 200 && !reel.gone; k++) { const p = reel.get([['about', end]]); if (p) return p; await new Promise((r) => setTimeout(r, 30)); } };
        const p = await pic();
        if (p && this.reel === reel) this.paint(p, end), this.stage.classList.add('has-him');
        return;
      }
      await reel.load('about_think', 0, 1); // (he is there with his first picture, and moves once a second of them is here)
      this.piece = 'about_think';
      this.clock = 0;
      this.phase = 'wait';
      reel.load('about_think').then(() => reel.load('about')).then(() => reel.load('about_again')).then(() => reel.load('about_glance')).then(() => this.looks(reel)).catch((e) => reel.gone || console.warn('[about-layers]', e));
    } catch (e) {
      console.warn('[about-layers]', e);
    }
  }

  /** One still picture of the running system. */
  poster() {
    const go = () => {
      const { system } = this;
      if (!system.data || !system.film.src) return setTimeout(go, 60);
      system.box.classList.add('is-whole');
      system.whole = true;
      const { people, events, fps } = system.data;
      const at = 100; // the picture, and what had been counted by then
      Object.assign(system, { entered: events.filter(([f, , way]) => f < at && way > 0).length, counts: people.slice(0, at).filter((_, i) => i % 5 === 0).map((p) => p.length) });
      system.came.textContent = String(system.entered);
      const t = at / fps;
      system.film.addEventListener('seeked', () => system.tick(), { once: true });
      system.film.currentTime = t;
    };
    this.stage.classList.add('is-lit');
    go();
  }

  arrive(mode) {
    const { size, over, box, px } = this.info;
    const [w, h] = size;
    const make = (cls, width) => {
      const c = Object.assign(el('canvas', `al-him ${cls}`), { width, height: h });
      c.setAttribute('aria-hidden', 'true');
      Object.assign(c.style, { left: `${box[0]}em`, top: `${box[1]}em`, width: `${width / px}em`, height: `${h / px}em` });
      return c;
    };
    this.under = make('is-under', w);
    this.over = make('is-over', over);
    this.head.prepend(this.under); // (his shadow and his reflection in the floor are in his pictures)
    this.head.append(this.over);
    this.under.style.transformOrigin = this.over.style.transformOrigin = `50% ${((FLOOR - box[1]) / (box[3] - box[1])) * 100}%`;
    this.him = new Him(this.under, { width: w, height: h, look: this.info.look });
    this.him.onback = () => (this.shown = null);
    this.pen = this.over.getContext('2d');
    this.reel = new Reel(this.info, this.files);
    this.stage.classList.toggle('is-live', mode === 'live');
  }

  show(on) {
    if (on === this.on) return;
    this.on = on;
    if (on) {
      gsap.ticker.add((this.beat = (_, ms) => this.tick(ms)));
      this.system.play();
    } else {
      gsap.ticker.remove(this.beat);
      this.system.film.pause();
    }
  }

  // ------------------------------------------------------- the word
  /** Degrees clockwise on its nail. */
  tilt(deg) {
    if (deg === this.deg) return;
    this.deg = deg;
    this.head.classList.toggle('is-tilted', deg !== 0);
    this.head.style.setProperty('--tilt', `${deg.toFixed(3)}deg`);
  }

  get risen() {
    return motionLevel() !== 'full' || this.title.classList.contains('is-risen');
  }

  // ------------------------------------------------------- each frame
  tick(ms) {
    const now = performance.now();
    const s = Math.min(ms, 50) / 1000;
    const soft = 1 - Math.exp(-Math.min(ms, 60) / 190);
    const live = this.is === 'live';
    for (const a of ['x', 'y']) this.at[a] += ((live ? this.want[a] : 0) - this.at[a]) * soft;
    const r = this.stage.getBoundingClientRect();
    const p = live ? clamp((r.top + r.height / 2 - innerHeight / 2) / innerHeight, -1.2, 1.2) : 0; // 0: the stage is in the middle of the window
    this.drift(p);
    if (!live || !this.piece) return; // (his first pictures are still on their way)
    this.act(ms, now, r);
    const most = this.info.pieces.about.tilt[0];
    this.system.step(s, this.deg / most, this.at, now);
    this.system.tick();
    this.stage.classList.toggle('is-lit', !!this.system.whole);
  }

  /** Far things lag behind the page and go a little with the pointer; near things run ahead of it, against the pointer. */
  drift(p) {
    const { x, y } = this.at;
    const set = (e, dx, dy, k) => (e.style.transform = `translate3d(${(x * dx).toFixed(2)}px, ${(y * dy - p * k).toFixed(2)}px, 0)`);
    set(this.rooms.back, 15, 5, 70);
    set(this.rooms.lit, 15, 5, 70);
    set(this.rooms.mid, 8, 3, 34);
    set(this.system.box, -5, -2, -16);
    set(this.front, -12, -5, -46);
  }

  /** Which picture of him is on, and the word with it. */
  act(ms, now, r) {
    const { pieces } = this.info;
    const in_ = !document.hidden && r.top < innerHeight * 0.32 && r.bottom > innerHeight * 0.62;
    if (this.phase === 'wait') {
      // It slips once he is there and you are; then he thinks it over, and begins.
      if (!this.slipped && in_ && this.risen && this.stage.classList.contains('has-him')) {
        this.looked = (this.looked ?? 0) + ms;
        if (this.looked > SLIP) this.slipped = now;
      }
      if (this.slipped) {
        const t = (now - this.slipped) / 1000;
        const to = pieces.about.tilt[0];
        this.tilt(t > 1.6 ? to : to * (1 - Math.exp(-SWING.damp * t) * (Math.cos(SWING.turn * t) + (SWING.damp / SWING.turn) * Math.sin(SWING.turn * t))));
      } else this.tilt(0);
    }
    if (this.phase === 'rest') {
      if (!this.asked && now > this.nextLook && in_ && this.reel.ready('about_glance') && !this.moving(now)) this.asked = 'about_glance';
      // (a clip starts as he stands there looking at you: first his head comes back to that)
      if (this.asked && (!this.looker || this.looker.home)) this.begin(this.asked), (this.asked = null);
    }
    const { count, fps } = pieces[this.piece];
    let f = Math.floor(this.clock * fps + 0.002);
    if (f >= count) {
      this.clock -= count / fps;
      f = Math.floor(this.clock * fps + 0.002);
      if (this.phase === 'wait') {
        if (this.slipped && now - this.slipped > SIZE_UP && this.reel.ready('about', 150) && in_) [this.piece, this.phase] = ['about', 'act'];
      } else this.rest(now);
    }
    if (this.phase === 'rest') [this.piece, f] = ['about', pieces.about.count - 1];
    const pic = this.reel.get(this.coming(f));
    if (pic) {
      if (this.phase !== 'rest' && (this.phase !== 'wait' || this.reel.ready(this.piece, PART))) this.clock += Math.min(ms, 100) / 1000;
      if (this.phase !== 'wait') this.tilt(this.phase === 'rest' ? 0 : pieces[this.piece].tilt?.[f] ?? 0);
      const look = this.phase === 'rest' ? this.looker?.turn('rest', this.towards(now), now, ms, !!this.asked).look : null;
      this.paint(pic, f, now, ms, look);
      this.stage.classList.add('has-him');
    }
  }

  moving(now) {
    return now - (this.seen ?? -1e9) < 2500;
  }

  rest(now) {
    Object.assign(this, { phase: 'rest', clock: 0, nextLook: now + between(9000, 16000) });
    this.looker?.rest(now, 1200, 2600);
  }

  /** What he looks at (-1..1 each way from between his eyes): the part a proof lights up, or your pointer; null: you. */
  towards(now) {
    if (this.system.lit) return { x: 0.8, y: 0.05 };
    if (!this.here || now - this.seen > 6000) return null;
    const { eyes } = this.info.look.places.rest;
    const b = this.under.getBoundingClientRect();
    const s = b.width / this.under.width;
    return { x: clamp(((this.here.x - b.left - (eyes[0] + eyes[2] / 2) * s) / innerWidth) * 1.9), y: clamp(((this.here.y - b.top - (eyes[1] + eyes[3] / 2) * s) / innerHeight) * 1.7) };
  }

  begin(piece) {
    Object.assign(this, { piece, phase: 'clip', clock: 0 });
  }

  /** The pictures from f on: over the piece's end, those that follow it. */
  coming(f) {
    const { pieces } = this.info;
    const list = [];
    let [p, i] = [this.piece, f];
    for (let n = 0; n < AHEAD; n++) {
      list.push([p, i++]);
      if (i < pieces[p].count) continue;
      if (this.phase === 'wait') [p, i] = [p === 'about_think' && this.slipped ? 'about' : 'about_think', 0];
      else [p, i] = ['about', pieces.about.count - 1];
      if (this.phase === 'rest') break;
    }
    // At rest, the start of what may come next.
    if (this.phase === 'rest') for (const q of ['about_again', 'about_glance']) for (let k = 0; k < 4; k++) list.push([q, k]);
    return list.filter(([q, k], n, all) => all.findIndex(([a, b]) => a === q && b === k) === n);
  }

  paint(pic, f, now = 0, ms = 0, look = null) {
    const key = `${this.piece} ${f}${look ? ` ${look.x.toFixed(4)} ${look.y.toFixed(4)} ${look.lid}` : ''}`;
    const breathes = this.phase === 'rest';
    this.breath = (this.breath ?? 0) + ((breathes ? 1 : 0) - (this.breath ?? 0)) * (1 - Math.exp(-ms / (breathes ? 500 : 60)));
    this.under.style.transform = this.breath < 0.01 ? '' : `scale(1, ${(1 + 0.0022 * this.breath * Math.sin((now / 3700) * 2 * Math.PI)).toFixed(5)})`;
    if (key === this.shown) return;
    this.shown = key;
    this.him.draw(pic.him, look, null);
    this.pen.clearRect(0, 0, this.over.width, this.over.height);
    if (pic.over) this.pen.drawImage(pic.over, 0, 0);
  }

  /** His head turned to you, as in the Hero: once those pictures are there. */
  async looks(reel) {
    if (!this.info.look || reel.gone) return;
    const l = new Looker(this.info, this.him, { dir: DIR, pics: reel.files });
    await l.load('rest');
    if (reel.gone) return l.dispose();
    l.near(this.info.look.places.rest.step);
    l.rest(performance.now(), 1200, 2600);
    this.looker = l;
  }

  /** For a bubble, while he stands there: over his hair. */
  spot() {
    if (!this.on || this.phase !== 'rest' || !this.looker) return null;
    const { eyes } = this.info.look.places.rest;
    const b = this.under.getBoundingClientRect();
    const h = this.stage.getBoundingClientRect();
    const s = b.width / this.under.width;
    const y = b.top + (eyes[1] - eyes[3] * 1.05) * s;
    return y < 0 || y > innerHeight ? null : { host: this.stage, side: 'above', x: b.left + (eyes[0] + eyes[2] / 2) * s - h.left, y: y - h.top };
  }

  /** Is this point of the window on him? The step he rests in has an alpha to ask. */
  hit(x, y) {
    const b = this.under.getBoundingClientRect();
    const s = b.width / this.under.width;
    const [u, v] = [(x - b.left) / s, (y - b.top) / s];
    const pic = this.him?.base;
    if (!pic?.width || u < 0 || v < 0 || u >= this.under.width || v >= this.under.height) return false;
    const g = (this.one ??= Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true }));
    g.clearRect(0, 0, 1, 1);
    g.drawImage(pic, u, v, 1, 1, 0, 0, 1, 1);
    return g.getImageData(0, 0, 1, 1).data[3] > 200;
  }

  /** You knocked it. */
  knock() {
    if (this.is === 'live' && this.phase === 'rest' && this.reel.ready('about_again')) this.asked = 'about_again';
  }

  leave() {
    this.reel?.dispose();
    this.looker?.dispose();
    this.him?.dispose();
    [this.under, this.over].forEach((e) => e?.remove());
    Object.assign(this, { reel: null, him: null, looker: null, shown: null, piece: null, phase: null, slipped: 0, looked: 0, asked: null });
    this.stage.classList.remove('has-him', 'is-live', 'is-lit');
    this.system.run(false);
  }
}

export function initAboutLayers() {
  const section = document.querySelector('#about');
  if (section?.querySelector('.ab-head')) new About(section);
}
