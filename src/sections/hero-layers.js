/**
 * The Hero, in layers. From far to near, each of its own in the stage:
 *
 *   1  the room       canvas, one picture per scroll step
 *   2  his name       live text: it stands between the room and him; what is said on
 *                     the way stands in the room itself (class Words)
 *   3  him            canvas, on nothing, with the plinth he stands on
 *   4  what is in front of him: a sheet of glass, a camera on a pole
 *   5  the copy, the buttons, the numbers
 *
 * The three canvases always show the same place of the scroll, so nothing ever
 * slips between them. Between two steps each shows what lies between its two
 * pictures (src/character/sheet.js): a scroll that runs out would otherwise tick
 * to its end, up to 45 px at a time. He comes to rest on a whole step. Of him and
 * of what is in front only the parts that hold something are unpacked and sent
 * to the graphics card. At rest, at
 * the top and at the end, they drift against each other with the pointer: far
 * things a little with it, near things against it, him not at all.
 *
 * At the first and the last step he follows the pointer: his head and eyes
 * are drawn for the cells of a grid (acts/hero_look.py), and every look between
 * them is made from the four around it (hero-him.js), so he turns without steps.
 * He blinks, and he breathes. Once a visit, at the end, he waves hello; click him
 * there and his glasses slip (acts/hero_more.py): short clips that start and end
 * on that same step.
 *
 * The opening plays by itself, once, when the page is opened at the top: he is
 * deep in thought and finds you. The room stands still meanwhile, so that part
 * is pictures of him alone.
 *
 * Left alone for long he nods off, and comes to when you do something. Drag the
 * browser window about and the layers lag behind it, each by its depth, as if the
 * room had weight; shake it, and his glasses slip. And hidden: what a detector
 * sees of him (hero-detector.js).
 *
 * Until the first of it is here the stage shows a poster, his first step with
 * its layers together (index.html). Phones and tablets get smaller pictures,
 * phones every other step of the scroll: 21 steps are kept unpacked, and at
 * full size those are half a gigabyte. Before any of these comes a small set of
 * the whole scroll (640 px, under 3 MB): on a slow line he goes with the scroll
 * all the same, and gets sharp as the real ones arrive.
 */
import '../styles/hero-layers.css';
import { asset } from '../core/asset.js';
import { isCoarsePointer } from '../core/device.js';
import { gsap, ScrollTrigger, EASE } from '../core/motion.js';
import { on as onSignal, emit } from '../core/signals.js';
import { getLenis, scrollTo } from '../core/smooth-scroll.js';
import { brain } from '../character/brain.js';
import { addSpot } from '../character/spots.js';
import { Carry } from '../character/carry.js';
import { PART, halfFirst } from '../character/clip-parts.js';
import { Pics } from '../character/pics.js';
import { cut } from '../character/cut.js';
import { Pane } from '../character/sheet.js';
import { Ways } from '../character/ways.js';
import { initDetector } from './hero-detector.js';
import { Him } from './hero-him.js';
import { Looker, picture, GHOST, WAIT } from './him-looks.js';

const DIR = '/him/hero';
const SCROLL_VH = { high: 3.4, mid: 2.6, phone: 1.6 };
const RADIUS = 10; // decoded steps kept each side of the one on show
const SMALL = 1280; // how wide the pictures for phones and tablets are (anim/pack_hero_small.py)
const FILES = 4; // files of pictures on their way at a time (and up to three more, where the visitor waits for them)
const FOLLOW = 95; // ms he comes after the scroll by
const FAST = 0.7; // steps a picture: from here on only the nearer of the two is moved, not both mixed (one goes to the graphics card, not two)
const SHARPEN = 260; // ms the real picture takes to come in over the small one
const AT_ONCE = Math.max(2, Math.min(4, (navigator.hardwareConcurrency || 4) >> 1)); // steps, three pictures each. (More of them at a time came out more slowly, all in all.)
const isPhone = () => matchMedia('(max-width: 599.98px)').matches;

// His opening waits for the preloader's curtain (src/main.js tells when it is up).
let up;
const curtain = new Promise((r) => (up = r));
export const curtainUp = () => up();

/** Lets go of a step's layers. */
const drop = (layers) => layers.flat().forEach((p) => p.pic?.close());

const soft = (t) => ((t = Math.max(0, Math.min(1, t))), t * t * (3 - 2 * t));

/** The three canvases, at one place of the scroll. */
class Layers {
  /** small: the pictures for phones and tablets. half: every other step of the scroll, where it is short. */
  constructor(canvases, info, { small, half }) {
    this.small = small;
    this.half = half;
    this.pics = new Pics(small ? `${DIR}/small` : DIR);
    this.firsts = new Pics(DIR); // the small set (tiny/)
    this.ways = new Ways(info.between, DIR);
    this.place = []; // a step of the scroll -> where its picture is in the row
    (small ? halfFirst(info.count - info.opening) : Array.from({ length: info.count - info.opening }, (_, k) => k)).forEach((k, i) => (this.place[k] = i));
    this.c = canvases;
    this.info = info;
    const again = () => (this.said = {});
    this.said = {}; // what the room and the front show
    this.room = new Pane(canvases.set, info.width, (info.width * 9) / 16, again, { alpha: false });
    this.near = new Pane(canvases.front, info.width, (info.width * 9) / 16, again);
    this.bare = new Set(info.bare); // steps with nothing in front of him
    this.blobs = new Map();
    this.sets = new Map(); // step -> {set, him, front}, decoded: of each its parts, { x, y, w, h, pic }
    this.minis = new Map(); // the same from the small set, where the real one isn't here yet
    this.busy = new Set();
    this.wrong = new Set(); // steps that can't be unpacked
    this.index = 0;
    this.dir = 1;
    this.shown = null; // the step on show, or the nearer of the two he is between
    this.at = null; // and the exact place
    this.on = null; // the pictures it is made of (pick)
    this.gone = false;
    this.reach = RADIUS;
    this.speed = 0; // of the scroll, in steps a picture of the page
    this.took = 40; // ms a step takes to be unpacked, as of late
    this.every = 1; // so many steps from one that is unpacked to the next
    this.raw = false; // pictures as bytes (cut.js): only WebGL can do with them
  }

  /** Far from the window only the step on show is kept decoded (each is some 13 MB, and there are up to 21); the rest comes back as it nears. */
  rest(away) {
    this.reach = away ? 0 : RADIUS;
    [this.speed, this.every] = [0, 1];
    this.pump();
  }

  /** The pictures a step is made of, as [row, number]. The opening's steps share the room of its last one. */
  parts(i) {
    const { opening } = this.info;
    const n = 1 + this.place[Math.max(i - opening, 0)];
    return { set: `set ${n}`, him: `him ${i < opening ? i + 1 : opening + n}`, ...(this.bare.has(Math.max(i, opening) + 1) ? {} : { front: `front ${n}` }) };
  }

  /** And of the small set, which has the scroll only. */
  mini(i) {
    const n = 1 + i - this.info.opening;
    return n < 1 ? null : { set: `tiny/set ${n}`, him: `tiny/him ${n}`, ...(this.bare.has(i + 1) ? {} : { front: `tiny/front ${n}` }) };
  }

  /** Is this one of the steps that are shown? (The first of the scroll is, and so is its last.) */
  has(i) {
    const k = i - this.info.opening;
    return !this.half || k <= 0 || k % 2 === 1;
  }

  /** Pictures on their way. They are kept, and once the scroll is being followed (fill) unpacked as they come, where they are near. */
  async take(pictures, priority) {
    await Promise.all(
      pictures.map(async (u) => {
        const [row, n] = u.split(' ');
        const b = await (row.startsWith('tiny/') ? this.firsts : this.pics).get(row, Number(n), priority).catch((e) => void (this.why = e));
        if (!b || this.gone) return;
        this.blobs.set(u, b);
        if (this.next) this.pump();
      })
    );
  }

  /** All the pictures of some steps at once. */
  async load(from, to) {
    const all = new Set();
    for (let i = from; i < to; i++) if (this.has(i)) Object.values(this.parts(i)).forEach((u) => all.add(u));
    await this.take([...all], 'high');
    if (!this.blobs.size && !this.gone) throw this.why; // (the poster stays)
    this.pump();
  }

  /**
   * The rest of the scroll, a few files at a time: whenever there is room for one, the nearest to where the visitor is by then. All at once
   * they would share the line, and on a slow one what the visitor is looking at came with the last of them. The small set goes ahead of the
   * real pictures, four times as far.
   */
  async fill() {
    const files = new Map(); // row and file -> its pictures, and the steps that show them
    for (let i = this.info.opening; i < this.info.count; i++) {
      if (!this.has(i)) continue;
      for (const u of [...Object.values(this.mini(i)), ...Object.values(this.parts(i))]) {
        if (this.blobs.has(u)) continue;
        const [row, n] = u.split(' ');
        const key = `${row} ${Math.floor((n - 1) / PART)}`;
        if (!files.has(key)) files.set(key, { pictures: [], steps: [] });
        files.get(key).pictures.push(u);
        files.get(key).steps.push(i);
      }
    }
    // How far off a file is: what lies behind counts for more, few go back.
    const off = ({ steps }) => Math.min(...steps.map((i) => (i - this.index) * this.dir).map((d) => (d < 0 ? -3 * d : d)));
    const turn = (key, far) => (key.startsWith('tiny/') ? far / 4 : far + 12);
    await new Promise((done) => {
      let under = 0; // way
      this.next = () => {
        while (files.size && !this.gone) {
          const [key, far] = [...files].map(([k, f]) => [k, off(f)]).reduce((a, b) => (turn(...b) < turn(...a) ? b : a));
          const wanted = !far && this.reach > 0; // it is what should be on show
          if (under >= (wanted ? FILES + 3 : FILES)) return;
          const { pictures } = files.get(key);
          files.delete(key);
          under++;
          this.take(pictures, wanted ? 'high' : 'low').then(() => (under--, this.next()));
        }
        if (!under || this.gone) done();
      };
      this.next();
    });
    if (!this.blobs.size && !this.gone) throw this.why;
    this.pump();
  }

  /** The visitor has scrolled on before the opening could play: it won't, and what only it shows needn't come. What is far from here by now comes later (fill). */
  skip() {
    const { opening } = this.info;
    for (let p = 0; (p + 1) * PART <= opening; p++) this.pics.stop('him', p);
    if (this.index > opening + 2 * PART) for (const [row, p] of [['set', 0], ['front', 0], ['him', Math.floor(opening / PART)], ['him', Math.floor(opening / PART) + 1]]) this.pics.stop(row, p);
  }

  /** The next step in that direction that is shown (step: a whole number). */
  next_(step, dir) {
    return this.has(step) ? step : step + dir;
  }

  /** Is there any picture of this place? (He only sets out for where there is one.) */
  can(pos) {
    const i = this.next_(Math.round(pos), -1);
    return [this.parts(i), this.mini(i)].some((p) => p && Object.values(p).every((u) => this.blobs.has(u)));
  }

  /** One step only, from files of its own: with reduced motion that is all there is. */
  async still(i) {
    await Promise.all(Object.entries(this.parts(i)).map(async ([k, u]) => {
      const r = await fetch(asset(`${this.pics.dir}/still/${k}.webp`), { priority: 'high' });
      if (!r.ok) throw new Error(`${k}: ${r.status}`);
      this.blobs.set(u, await r.blob());
    }));
    this.pump();
  }

  /** The picture of layer k at step i, unpacked: the parts of it that hold something (all of it, where nobody has looked). */
  async open(k, i, blob, mini = false) {
    const { width: W, opening, filled } = this.info;
    const at = filled?.[k]?.[k === 'him' ? i : Math.max(i - opening, 0)];
    if (!at || mini) return (await cut(blob, null, this.raw)).map((pic) => ({ x: 0, y: 0, w: W, h: (W * 9) / 16, pic }));
    const s = this.small ? SMALL / W : 1;
    const parts = Array.from({ length: at.length / 4 }, (_, n) => at.slice(4 * n, 4 * n + 4));
    return (await cut(blob, parts.map((p) => p.map((v) => v * s)), this.raw)).map((pic, n) => {
      const [x, y, w, h] = parts[n];
      return { x, y, w, h, pic };
    });
  }

  /**
   * How quickly the scroll goes. Is it more than this computer unpacks in that time, only every second step is, or every fourth, and those
   * between are drawn from it (pick): all of them would come too late, and he would stand still and jump.
   */
  pace(speed) {
    this.speed += (speed - this.speed) * 0.25;
    if (this.half) return; // (there it is every second one anyway)
    const need = (this.speed * this.took) / (AT_ONCE * 16.7);
    const every = need > 1.6 ? 4 : need > 0.8 ? Math.max(this.every, 2) : need > 0.4 ? Math.min(this.every, 2) : 1;
    if (every === this.every) return;
    this.every = every;
    this.pump();
  }

  pump() {
    if (this.gone) return;
    for (const [i, s] of this.sets) {
      if (Math.abs(i - this.index) <= this.reach) continue;
      drop(Object.values(s));
      this.sets.delete(i);
    }
    for (const [i, s] of this.minis) {
      if (Math.abs(i - this.index) <= this.reach) continue;
      drop(Object.values(s));
      this.minis.delete(i);
    }
    for (let s = 0; s <= this.reach && this.busy.size < AT_ONCE; s++) {
      for (const i of s ? [this.index + s * this.dir, this.index - s * this.dir] : [this.index]) {
        if (i < 0 || i >= this.info.count || i % this.every || this.sets.has(i) || this.busy.has(i) || this.wrong.has(i)) continue;
        let p = Object.entries(this.parts(i));
        const mini = !p.every(([, u]) => this.blobs.has(u));
        if (mini) p = Object.entries(this.mini(i) ?? {});
        if (mini && (!p.length || this.minis.has(i) || !p.every(([, u]) => this.blobs.has(u)))) continue;
        this.busy.add(i);
        const asked = performance.now();
        Promise.all(p.map(([k, u]) => this.open(k, i, this.blobs.get(u), mini))).then((b) => {
          this.busy.delete(i);
          if (!mini) this.took += (performance.now() - asked - this.took) * 0.1;
          if (this.gone || Math.abs(i - this.index) > this.reach) drop(b);
          else (mini ? this.minis : this.sets).set(i, { mini, ...Object.fromEntries(p.map(([k], j) => [k, b[j]])) });
          this.came?.();
          this.pump();
        }).catch((e) => {
          // One that can't be unpacked is left out, and its neighbours stand in for it.
          this.busy.delete(i);
          this.wrong.add(i);
          console.warn('[hero-layers]', i, e);
          this.pump();
        });
        if (this.busy.size >= AT_ONCE) break;
      }
    }
  }

  go(i, dir = 1) {
    if (!this.has(i)) i--;
    if (i === this.index) return;
    this.dir = dir || 1;
    this.index = i;
    this.pump();
    this.next?.();
  }

  /**
   * The pictures for a place of the scroll: { i, j, a, b, along, share }: on the way from step i to step j, or on a step (a alone); or for
   * what comes nearest to it. fast: there is no time to send both.
   */
  pick(pos, fast) {
    let i = Math.floor(pos);
    if (!this.has(i)) i--;
    let j = i + 1;
    if (!this.has(j)) j++;
    const along = j < this.info.count ? (pos - i) / (j - i) : 0;
    const best = (n) => this.sets.get(n) ?? this.minis.get(n);
    if (along > 0) {
      const [a, b] = [best(i), best(j)];
      if ((a || b) && this.ways.maps.set && this.ways.maps.him && this.ways.maps.front) {
        let share = soft((along - 0.2) / 0.6);
        if (!a || !b) share = a ? 0 : 1;
        else if (a.mini !== b.mini) share = a.mini ? 1 : 0; // (the sharp one)
        else if (fast) share = along < 0.5 ? 0 : 1;
        return { i, j, a: a ?? {}, b: b ?? {}, along, share };
      }
      // Neither (pace): from the one before or after them.
      if (this.every > 2 && i > this.info.opening && j < this.info.count - 1 && this.ways.maps.set && this.ways.maps.him && this.ways.maps.front) {
        const [c, d] = [this.sets.get(i - 1), this.sets.get(j + 1)];
        if (c && (!d || along < 0.5)) return { i: i - 1, j, a: c, b: {}, along: (1 + along) / 2, share: 0 };
        if (d) return { i, j: j + 1, a: {}, b: d, along: along / 2, share: 1 };
      }
    }
    const near = along < 0.5 ? i : j;
    for (const [from, to] of [[this.sets, fast ? 2 : 0], [this.minis, 0], [this.sets, RADIUS], [this.minis, RADIUS]]) {
      for (let d = 0; d <= to; d++) for (const n of [near - d * this.dir, near + d * this.dir]) if (from.has(n)) return { i: n, j: n, a: from.get(n), along: 0, share: 0 };
    }
    return null;
  }

  /** How layer k is made of them: what Sheet.mix wants, or null where one picture is shown as it is. */
  by(k) {
    const { i, j, b, along, share } = this.on;
    if (!b) return null;
    if (i === j) return { ...this.ways.still, along, share };
    return { ...this.ways.get(k, i, j, this.info.width), along, share };
  }

  /** Shows a place of the scroll, in steps and parts of one: the room and what is in front of him; he is drawn by class Him. True when it is another than before. */
  draw(pos, fast) {
    let on = this.pick(pos, fast);
    if (!on) return false;
    const now = performance.now();
    if (!on.b) {
      // On a step: the real picture comes in over the small one.
      if (on.a.mini) this.dim = { i: on.i, a: on.a, from: 0 };
      else if (this.dim?.i !== on.i || !this.minis.has(on.i) || !this.ways.still) this.dim = null;
      else {
        this.dim.from ||= now;
        const share = soft((now - this.dim.from) / SHARPEN);
        if (share < 1) on = { ...on, a: this.dim.a, b: on.a, share };
        else this.dim = null;
      }
    } else this.dim = null;
    const key = `${on.i} ${on.j} ${on.along.toFixed(4)} ${on.share.toFixed(3)} ${on.a.mini} ${on.b?.mini}`;
    const fresh = key !== this.key || !!this.wide || !this.said.set;
    if (!fresh) return false;
    let sized = false;
    if (this.wide) for (const c of [this.c.set, this.c.him, this.c.front]) if (c.width !== this.wide) [c.width, c.height, sized] = [this.wide, Math.round((this.wide * 9) / 16), true];
    if (this.wide) this.said = {};
    this.wide = 0;
    [this.key, this.on] = [key, on];
    const still = this.parts(on.i).set === this.parts(on.j).set && !on.a.mini && !on.b?.mini; // (the opening's room is one picture)
    for (const [k, pane] of [['set', this.room], ['front', this.near]]) {
      const said = still ? this.parts(on.i).set : key;
      if (this.said[k] === said) continue;
      this.said[k] = said;
      const from = (still ? (on.a[k] ? on.a : on.b ?? on.a) : on.a)[k] ?? [];
      pane.draw(from, on.b?.[k] ?? [], still ? null : this.by(k));
    }
    this.at = on.i + on.along * (on.j - on.i);
    this.shown = on.along < 0.5 ? on.i : on.j;
    if (sized) this.said = {}; // (all of it once more with the page's next picture: WebKit, at least as it runs on Windows, loses what is drawn in the same moment as a canvas gets its size, and what stands still is drawn only once)
    return true;
  }

  /** A canvas that gets a new size is empty: so it gets it with the next picture (draw), which may still be on its way. */
  resize() {
    // (The picture is wider than a phone's window: as many pixels as it has.)
    this.wide = this.small ? SMALL : Math.max(960, Math.min(this.info.width, Math.round(innerWidth * (devicePixelRatio || 1))));
  }

  dispose() {
    this.gone = true;
    for (const all of [this.sets, this.minis]) {
      all.forEach((s) => drop(Object.values(s)));
      all.clear();
    }
    this.blobs.clear();
    this.room.dispose();
    this.near.dispose();
    this.ways.dispose();
  }
}

/**
 * What is said on the way. Each word has its place in the room, behind him or
 * beside him, and is seen by the same camera as the picture of that step: it
 * turns with the room, and he passes in front of it.
 *
 * x: to the picture's right, y: away from us (he stands at 0), z: above the
 * floor, size: of the letters, all in the room's units (he is 1.27 tall).
 * over: it stands on the left edge of that word.
 */
const SAID = [
  {
    from: 0.32, to: 0.452,
    words: [
      { text: 'Computer', x: -0.165, y: 0.42, z: 0.86, size: 0.312, end: true },
      { text: 'vision', x: 0.165, y: 0.42, z: 0.86, size: 0.312, wait: 0.016 },
      { text: 'that leaves\nthe notebook.', x: 0.315, y: 0.16, z: 0.665, size: 0.1, wait: 0.042, small: true },
    ],
  },
  {
    from: 0.472, to: 0.578,
    words: [
      { text: 'cameras.', x: -0.185, y: 0.42, z: 0.86, size: 0.285, end: true },
      { text: 'Real', over: 'cameras.', y: 0.42, z: 1.09, size: 0.105, small: true },
      { text: 'buildings.', x: 0.245, y: 0.42, z: 0.585, size: 0.285, wait: 0.02 },
      { text: 'Real', over: 'buildings.', y: 0.42, z: 0.815, size: 0.105, wait: 0.02, small: true },
      { text: 'All day.', x: -0.34, y: -0.10, z: 0.41, size: 0.15, wait: 0.042, end: true },
    ],
  },
];
const LENS = 50 / 24; // focal length by the picture's height

class Words {
  constructor(home, canvas, info) {
    this.canvas = canvas;
    this.cam = info.cam;
    this.box = Object.assign(document.createElement('div'), { className: 'hl-words' });
    this.box.setAttribute('aria-hidden', 'true');
    this.all = SAID.flatMap((s) =>
      s.words.map((w) => {
        const el = Object.assign(document.createElement('span'), { className: `hl-word${w.small ? ' is-small' : ''}${w.end ? ' is-end' : ''}`, textContent: w.text });
        this.box.append(el);
        return Object.assign({}, w, { el, from: s.from + (w.wait ?? 0), to: s.to + (w.wait ?? 0) * 0.4, back: 0, aside: 0 });
      })
    );
    home.append(this.box);
  }

  /** Every word as the camera sees it at step i, or between two. */
  place(i) {
    const [from, to] = [this.cam?.[Math.floor(i)], this.cam?.[Math.ceil(i)]];
    if (!from || !to) return;
    const c = from.map((v, k) => v + (to[k] - v) * (i % 1));
    const { offsetWidth: W, offsetHeight: H } = this.canvas;
    const wide = Math.max(W, (H * 16) / 9);
    const f = LENS * ((wide * 9) / 16);
    const fit = Math.max(0.5, Math.min(1, W / H / 1.58)); // a narrower window shows less of the room to either side
    const [ex, ey, ez, ax, ay, az] = c;
    const d = Math.hypot(ax - ex, ay - ey, az - ez);
    const fw = [(ax - ex) / d, (ay - ey) / d, (az - ez) / d];
    const r = Math.hypot(fw[0], fw[1]);
    const rx = [fw[1] / r, -fw[0] / r, 0];
    const up = [rx[1] * fw[2], -rx[0] * fw[2], rx[0] * fw[1] - rx[1] * fw[0]];
    const see = (x, y, z) => [x * rx[0] + y * rx[1], -(x * up[0] + y * up[1] + z * up[2]), x * fw[0] + y * fw[1] + z * fw[2]];
    for (const w of this.all) {
      if (w.el.style.visibility === 'hidden') continue;
      const px = this.measure(w, f);
      const k = (w.size * fit) / px.font;
      const on = w.over && this.all.find((v) => v.text === w.over);
      const x = on ? on.x - (on.end ? (this.measure(on, f).width * on.size * fit) / this.measure(on, f).font : 0) + 0.012 : w.x;
      const o = see(x + w.aside - ex, w.y + w.back - ey, (on ? on.z + (w.z - on.z) * fit : w.z) - ez);
      const a = see(k, 0, 0);
      const b = see(0, 0, -k);
      const col = (v) => [(f * v[0] + (W / 2) * v[2]) / o[2], (f * v[1] + (H / 2) * v[2]) / o[2], 0, v[2] / o[2]].map((n) => n.toFixed(6)).join();
      w.el.style.transform = `matrix3d(${col(a)},${col(b)},0,0,1,0,${col(o)}) translate(${w.end ? -px.width : 0}px, ${-px.base}px)`;
    }
  }

  /** Set at about the size it is seen, so the letters stay sharp. */
  measure(w, f) {
    this.sizes ??= new Map();
    if (this.sizes.has(w)) return this.sizes.get(w);
    const font = Math.round((f * w.size) / 3.6);
    w.el.style.fontSize = `${font}px`;
    const px = { font, width: w.el.offsetWidth, base: font * 0.78 };
    this.sizes.set(w, px);
    return px;
  }

  resize() {
    this.sizes = null;
  }

  dispose() {
    this.box.remove();
  }
}

export function initHeroLayers({ tier, reduced }) {
  const section = document.querySelector('#hero');
  const stage = section.querySelector('.hero-stage');
  const poster = section.querySelector('.hero-poster'); // his first step, whole: there until the layers are
  poster.hidden = false;
  const small = isPhone() || (tier !== 'high' && !reduced); // which pictures
  if (tier === 'low') reduced = true; // a slow line, or a small machine: one still picture

  // The layers, his name between them.
  const make = (k) => Object.assign(document.createElement('canvas'), { className: `hl hl-${k}` });
  const canvases = { set: make('set'), him: make('him'), front: make('front') };
  Object.values(canvases).forEach((c) => c.setAttribute('aria-hidden', 'true'));
  const name = section.querySelector('.hl-name');
  const title = name.querySelector('.hero-title');
  const shade = section.querySelector('.hl-shade');
  const content = section.querySelector('.hero-content');
  shade.before(canvases.set);
  name.after(canvases.him, canvases.front);

  const statements = gsap.utils.toArray('#hero .hero-statement');
  const outro = section.querySelector('.hero-outro');
  const said = outro.innerHTML;
  outro.innerHTML = outro.textContent.trim().split(/\s+/).map((w) => `<span>${w}</span>`).join(' ');
  const progress = section.querySelector('.hero-progress');
  const bar = gsap.quickSetter(progress.querySelector('i'), 'scaleX');
  let layers = null;
  let looker = null;
  let words = null;
  let opening = null;
  let tl = null;
  let goal = null; // where the scroll is, in steps and parts of one
  let pos = null; // and where he is: he comes after it (follow)
  let way = 1; // the scroll's direction
  let talk = null; // the words in the room, bound to where he is, not to the softened scroll
  let gone = false;
  let covered = 0;
  let stirred = 0;

  // ── the pointer: far things go a little with it, near things against it ──
  const want = { x: 0, y: 0 };
  const now = { x: 0, y: 0 };
  let rest = 1;
  let seen = -1e9; // when the pointer last moved
  let arrived = 0; // when he came to rest at the end
  let greeted = false; // he waves once a visit
  let over = ''; // the cursor over him there
  let place = ''; // where he last came to rest
  let left = 0; // when the scroll began to take him from there
  let breath = 0; // how much of his breathing shows
  let him = null; // draws him (hero-him.js)
  let drawn = ''; // and what it drew last
  let ghost = null; // his last picture in a clip cut short
  let faded = 0; // and since when it dissolves
  const here = { x: 0, y: 0 };
  let detector = null; // hero-detector.js
  let carry = null; // the window dragged about
  let deep = 0; // how much deeper he breathes asleep
  const onMove = (e) => {
    if (e.pointerType === 'touch') return;
    seen = performance.now();
    here.x = e.clientX;
    here.y = e.clientY;
    want.x = (e.clientX / innerWidth) * 2 - 1;
    want.y = (e.clientY / innerHeight) * 2 - 1;
  };
  const depth = [
    [canvases.set, 16, 7, 1.03],
    [name, 8, 3.5, 1],
    [canvases.front, -26, -11, 1.05],
  ];
  /**
   * Where the scroll wants him, in steps. He never ends between two pictures: where the scroll will come to rest is known (Lenis), so all of
   * his way is that little bit longer, or shorter, and he isn't seen to go on, or back, once it has. A finger's own scroll says nothing
   * about its end: there he goes to the next step as soon as it is still.
   */
  const wanted = (now_) => {
    if (goal === null || opening || !tl) return null;
    const { start, end } = tl.scrollTrigger;
    const { opening: first, count } = layers.info;
    const lim = (v) => Math.max(first, Math.min(count - 1, v));
    const lenis = getLenis();
    if ((!lenis || lenis.isScrolling === 'native') && now_ - scrolled < 90) return goal;
    const till = lim(first + (((lenis?.targetScroll ?? scrollY) - start) / (end - start)) * (count - 1 - first));
    return lim(goal + lim(layers.next_(way > 0 ? Math.ceil(till - 0.3) : Math.floor(till + 0.3), way)) - till);
  };
  /** He comes after it, softly. -> how fast, in steps a picture */
  const follow = (aim, ms) => {
    if (!layers.can(aim) && layers.shown !== null) return 0; // (he waits where he is, and then goes there in one movement)
    const was = pos;
    let by = (aim - pos) * (1 - Math.exp(-Math.min(ms, 60) / FOLLOW));
    if (pos < layers.info.opening) by = Math.min(by, 0.15 * ms); // (out of the opening: quick, but he is seen to look up)
    pos = Math.abs(aim - pos - by) < 0.006 ? aim : pos + by;
    layers.go(Math.round(pos), Math.sign(aim - was) || way);
    return (Math.abs(pos - was) * 16.7) / Math.max(ms, 8);
  };
  let scrolled = 0; // when the scroll last went on
  let told = null; // where the words were placed last
  const drift = (_, ms) => {
    const soft = 1 - Math.exp(-Math.min(ms, 60) / 190);
    now.x += (want.x * rest - now.x) * soft;
    now.y += (want.y * rest - now.y) * soft;
    const now_ = performance.now();
    let [lx, ly] = [0, 0];
    if (!reduced) {
      const c = (carry ??= new Carry()).update(Math.min(ms, 60) / 1000, screenX, screenY, now_);
      if (c.moving) [lx, ly] = carry.body.at(-1).part.lag.map((v) => Math.tanh(v / 260) * rest); // (his head's, on a stiffer neck: it swings past once, softly)
      if (c.shaken) shaken(now_);
    }
    if (!reduced) for (const [el, dx, dy, z] of depth) el.style.transform = `translate3d(${(now.x * dx + lx * dx * 1.5).toFixed(2)}px, ${(now.y * dy + ly * dy * 2.2).toFixed(2)}px, 0) scale(${z})`;
    if (!layers) return;
    const aim = wanted(now_);
    if (aim !== null) pos ??= aim;
    const away = aim === null ? 0 : Math.abs(aim - pos);
    let hold = false;
    if (looker && !reduced && away && looker.place(layers.at)) {
      // the scroll moves on: first he looks straight ahead again, as its next picture has him
      left ||= now_;
      hold = !looker.home && !looker.act && now_ - left < WAIT && away < 9;
      if (looker.act && !hold) {
        // cut short in a wave: that picture dissolves over the steps that follow
        ghost = looker.acting(now_);
        faded = now_;
      }
    } else left = 0;
    const speed = aim === null || hold || !away ? 0 : follow(aim, ms);
    layers.pace(speed);
    const fresh = layers.draw(pos ?? layers.index, speed > FAST);
    const there = layers.at;
    if (there === null) return;
    if (told !== there) {
      told = there;
      talk?.progress(Math.max(0, (there - layers.info.opening) / (layers.info.count - 1 - layers.info.opening)));
    }
    words?.place(there);
    const { look = null, clip = null } = !looker || reduced || opening ? {} : at(there, now_, ms, away);
    const key = `${look ? `${look.x.toFixed(4)} ${look.y.toFixed(4)} ${look.hand.x.toFixed(4)} ${look.hand.y.toFixed(4)} ${look.lid}` : ''} ${clip ? `${clip.f} ${clip.mix.toFixed(2)}` : ''}`;
    const looked = him.seen;
    if (!fresh && key === drawn && !looked) return;
    drawn = looked ? '' : key; // (after a detector's look, once more without)
    const { a, b } = layers.on;
    him.draw(a.him ?? null, look, clip?.pic ? clip : null, b?.him ?? null, layers.by('him'));
    if (covered) return;
    // Only now, with a picture up, may the poster go: whoever has scrolled on meanwhile waits for the pictures of that place.
    stage.classList.add('is-ready');
    covered = setTimeout(() => (poster.hidden = true), 900); // (they have come in over it by then)
  };
  /** Where the picture lies in the window: x, y of its corner, and the size of one of its pixels. */
  const lies = () => {
    const b = canvases.him.getBoundingClientRect();
    const { width: W } = layers.info;
    const s = Math.max(b.width / W, (b.height * 16) / 9 / W);
    const pos = getComputedStyle(canvases.him).objectPosition.split(' ').map((v) => parseFloat(v) / 100);
    return { b, s, x: b.left + (b.width - W * s) * pos[0], y: b.top + (b.height - ((W * 9) / 16) * s) * pos[1] };
  };
  const shaken = (now_) => {
    if (place === 'end') looker?.play('slip', now_);
    emit('window:shake');
  };
  /** Where he rests he follows the pointer, waves, is startled: what is laid over step i for that. away: how far off the scroll is by now. */
  const at = (i, now_, ms, away) => {
    looker.near(i);
    const k = looker.place(i);
    // he breathes where he rests, and holds it as he moves off
    breath += ((k && !left ? 1 : 0) - breath) * (1 - Math.exp(-Math.min(ms, 60) / (k && !left ? 500 : 70)));
    deep += ((looker.asleep ? 1 : 0) - deep) * (1 - Math.exp(-Math.min(ms, 60) / 1400));
    canvases.him.style.transform = breath < 0.01 ? '' : `scale(1, ${(1 + (0.0021 + 0.0012 * deep) * breath * Math.sin((now_ / 3700) * 2 * Math.PI)).toFixed(5)})`;
    if (!k) {
      Object.assign(looker, { act: null, asked: null });
      place = '';
      arrived = 0;
      if (over) stage.style.cursor = over = '';
      const go = (now_ - faded) / GHOST;
      if (!faded || !ghost || go >= 1) return (faded = 0), {};
      return { clip: { ...ghost, mix: 1 - go } };
    }
    if (k !== place) {
      place = k;
      looker.rest(now_, 1500, 2600);
    }
    faded = 0;
    // where you are, seen from between his eyes; after a while with no pointer, he looks at you
    const [l, t, w, h] = layers.info.look.places[k].eyes;
    const { s, x: left_, y: top_ } = lies();
    const ex = left_ + (l + w / 2) * s;
    const ey = top_ + (t + h / 2) * s;
    const lim = (v) => Math.max(-1, Math.min(1, v));
    const to = now_ - seen < 6000 ? { x: lim(((here.x - ex) / innerWidth) * 1.9), y: lim(((here.y - ey) / innerHeight) * 1.7) } : null;
    if (k === 'end') {
      arrived ||= now_;
      if (!left && !greeted && !detector?.on && now_ - arrived > 650 && looker.play('wave', now_)) greeted = true;
      // a hand over him, where a click startles him
      const box = layers.info.look.places.end.move;
      const px = (here.x - left_) / s;
      const py = (here.y - top_) / s;
      const on = looker.clips.slip && px > box[0] && px < box[0] + box[2] && py > box[1] ? 'pointer' : '';
      if (on) brain.engage(); // (a pointer over him is him being noticed back)
      if (on !== over) stage.style.cursor = over = on;
    }
    canvases.him.style.transformOrigin = k === 'end' ? '50% 90%' : '50% 104%';
    return looker.turn(k, to, now_, ms, !!left, away);
  };
  const onClick = (e) => {
    if (e.target.closest('a, button')) return;
    here.x = e.clientX;
    here.y = e.clientY;
    if (over || isPhone()) looker?.play('slip', performance.now());
  };
  window.addEventListener('pointermove', onMove, { passive: true });
  stage.addEventListener('click', onClick);
  // Out of sight he rests: nothing is drawn, no wave is spent on no one, and his looks are let go of (they are decoded again as he comes near).
  let awake = false;
  const wake = (on) => {
    if (on === awake) return;
    awake = on;
    if (on) return void gsap.ticker.add(drift);
    gsap.ticker.remove(drift);
    if (!looker) return;
    Object.assign(looker, { act: null, asked: null });
    looker.near(-Infinity);
    [place, drawn, arrived, left, faded] = ['', '', 0, 0, 0];
  };
  wake(true);
  const came = () => !covered && !awake && drift(0, 16); // (out of sight the first picture is put up all the same: he is there when they come back)
  const sight = new IntersectionObserver((es, _, e = es.at(-1)) => wake(e.isIntersecting), { rootMargin: '10% 0px' });
  sight.observe(stage);
  let far = false;
  const nearby = new IntersectionObserver((es, _, e = es.at(-1)) => ((far = !e.isIntersecting), layers?.rest(far)), { rootMargin: '100% 0px' });
  nearby.observe(stage);

  // For whatever puts a bubble by his head, or asks whether a click was on him (src/character/spots.js).
  const one = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
  const offSpot = addSpot('hero', {
    frame: 'half a minute',
    spot() {
      const k = !reduced && !gone && awake && place && !left && !opening && !looker?.act ? place : null;
      if (!k || (isPhone() && k === 'top')) return null;
      const { s, x, y } = lies();
      const [l, t, w, h] = layers.info.look.places[k].eyes;
      const r = stage.getBoundingClientRect();
      if (r.bottom < innerHeight * 0.4) return null;
      const at = isPhone() ? { x: l + w / 2, y: t - h * 1.1, side: 'above' } : { x: l + w * (k === 'top' ? 1.02 : 0.97), y: t + h * (k === 'top' ? 0.3 : 0.25), side: 'right' };
      return { host: stage, side: at.side, x: x + at.x * s - r.left, y: y + at.y * s - r.top };
    },
    hit(px, py) {
      const him_ = awake && place && layers?.sets.get(layers.shown)?.him;
      if (!him_) return false;
      const { s, x, y } = lies();
      const [u, v] = [(px - x) / s, (py - y) / s];
      const [l, , w] = layers.info.look.places[place].move;
      if (u < l || u > l + w || v < 0 || v > (layers.info.width * 9) / 16) return false;
      const p = him_.find((p) => u >= p.x && u < p.x + p.w && v >= p.y && v < p.y + p.h);
      if (!p) return false;
      const q = p.pic.width / p.w;
      if (p.pic.data) return p.pic.data[4 * (Math.floor((v - p.y) * q) * p.pic.width + Math.floor((u - p.x) * q)) + 3] > 200;
      one.clearRect(0, 0, 1, 1);
      one.drawImage(p.pic, (u - p.x) * q, (v - p.y) * q, 1, 1, 0, 0, 1, 1);
      return one.getImageData(0, 0, 1, 1).data[3] > 200;
    },
  });
  // Left alone he gets drowsy, then nods off (src/core/signals.js says when).
  const doze = (n) => () => looker?.doze(n, performance.now());
  const offIdle = [onSignal('idle:start', doze(1)), onSignal('idle:long', doze(2)), onSignal('idle:end', doze(0))];

  // His name ends just behind his hair, wherever the window puts it: the last letter tucked in, all of them readable.
  const fit = () => {
    if (!layers) return;
    title.style.fontSize = '';
    if (isPhone()) return;
    const line = title.querySelector('.hero-line, .hero-name-line') ?? title;
    const r = document.createRange();
    r.selectNodeContents(line);
    const size = parseFloat(getComputedStyle(title).fontSize);
    const wide = r.getBoundingClientRect().width / size;
    const b = canvases.him.parentElement.getBoundingClientRect();
    const w = Math.max(b.width, (b.height * 16) / 9);
    const hair = b.left + (b.width - w) / 2 + layers.info.hair * w;
    const left = name.getBoundingClientRect().left + parseFloat(getComputedStyle(title).left);
    title.style.fontSize = `${Math.min(size, (hair - left + w * 0.019) / wide).toFixed(1)}px`;
  };
  const onResize = () => {
    layers?.resize();
    words?.resize();
    fit();
  };
  // The stage's own size, not the window's: while it is pinned it keeps the old one until ScrollTrigger has measured again.
  const sized = new ResizeObserver(onResize);
  sized.observe(stage);

  // How far he is scrolled through: room under the stage, which stays where it is meanwhile (position: sticky). Not ScrollTrigger's pin:
  // the page would get that height only once his pictures are there, and whoever has gone on to a section below would be pushed off it.
  const long = () => innerHeight * (isPhone() ? SCROLL_VH.phone : SCROLL_VH[tier] ?? 3.4);
  const room = Object.assign(document.createElement('div'), { className: 'hl-room' });
  const fitRoom = () => (room.style.height = `${long()}px`);
  if (!reduced) {
    fitRoom();
    section.append(room);
    stage.classList.add('is-held');
    ScrollTrigger.addEventListener('refreshInit', fitRoom);
  }
  // As he leaves by the top, the floor he stands on goes into the dark under it: it would be cut off in a straight line.
  const dark = Object.assign(document.createElement('div'), { className: 'hl-dark' });
  dark.setAttribute('aria-hidden', 'true');
  stage.append(dark);
  const leaving = gsap.fromTo(dark, { opacity: 0 }, { opacity: 1, ease: 'none', scrollTrigger: { trigger: section, start: 'bottom bottom', end: 'bottom 78%', scrub: true } });

  let leave = null; // listens for whoever scrolls on before the opening
  /** Without his pictures the stage is its poster and the words on it, and nothing to scroll through. */
  const failed = (err) => {
    if (gone) return;
    tl?.scrollTrigger?.kill();
    tl?.progress(0).kill();
    tl = null;
    room.remove();
    emit('hero:files');
    console.warn('[hero-layers]', err);
    ScrollTrigger.refresh();
  };
  fetch(asset(`${DIR}/hero.json`))
    .then((r) => r.json())
    .then(async (info) => {
      if (gone) return;
      layers = new Layers(canvases, info, { small, half: isPhone() });
      layers.came = came;
      layers.rest(far);
      him = new Him(canvases.him, info);
      him.onback = () => (drawn = 'again');
      layers.raw = !!(him.gl && layers.room.gl && layers.near.gl);
      onResize();
      if (!reduced) for (const k of ['him', 'set', 'front']) layers.ways.load(k, k === 'him' ? 'high' : 'low').catch(() => {}); // (without them he goes a picture at a time)
      document.fonts?.ready.then(fit);
      const first = info.opening;
      const last = info.count - 1;
      const step = (p) => first + Math.round(p * (last - first));
      const away = () => scrollY > 0.004 * long(); // (as far as ends the opening, below)
      let atTop = scrollY < 8 && !reduced;
      if (reduced) layers.index = first;
      else if (!atTop) layers.go(step(Math.min(scrollY / long(), 1)));
      if (import.meta.env.DEV) window.__hero = { layers, info, him, get looker() { return looker; }, get tl() { return tl; }, get pos() { return pos; }, set pos(v) { [goal, pos] = [null, v]; layers.go(Math.round(v)); } }; // (set: he stays there until the next scroll)
      if (reduced) await layers.still(first);
      else if (atTop) {
        // The opening needs all of its pictures. Whoever scrolls on before they are here goes without it, and gets those of that place instead.
        const all = layers.load(0, first + 1).then(() => true);
        atTop = await Promise.race([all, new Promise((r) => {
          leave = () => away() && r(false);
          addEventListener('scroll', leave, { passive: true });
        })]);
        removeEventListener('scroll', leave);
        if (!atTop) {
          all.catch(() => {}); // (fill says it, if nothing comes at all)
          layers.skip();
        }
      }
      if (gone) return;
      detector = initDetector({
        stage,
        scene: {
          him,
          canvas: canvases.him,
          place: () => (layers.shown !== null && stage.getBoundingClientRect().bottom > innerHeight * 0.5 && Object.keys(info.look.places).find((k) => info.look.places[k].step === layers.at)) || null,
          ready: () => !gone && !opening && !left && !looker?.act && !looker?.asked,
          go() {
            const st = tl?.scrollTrigger;
            scrollTo(st && scrollY > (st.start + st.end) / 2 ? st.end - 1 : 0);
          },
          see(x, y, z) {
            const [ex, ey, ez, ax, ay, az] = info.cam[layers.shown];
            const d = Math.hypot(ax - ex, ay - ey, az - ez);
            const fw = [(ax - ex) / d, (ay - ey) / d, (az - ez) / d];
            const r = Math.hypot(fw[0], fw[1]);
            const rx = [fw[1] / r, -fw[0] / r, 0];
            const up_ = [rx[1] * fw[2], -rx[0] * fw[2], rx[0] * fw[1] - rx[1] * fw[0]];
            const q = [x - ex, y - ey, z - ez];
            const dot = (a) => q[0] * a[0] + q[1] * a[1] + q[2] * a[2];
            const far = dot(fw);
            const H = (info.width * 9) / 16;
            const at_ = lies();
            const home_ = stage.getBoundingClientRect();
            return { x: at_.x - home_.left + (info.width / 2 + (LENS * H * dot(rx)) / far) * at_.s, y: at_.y - home_.top + (H / 2 - (LENS * H * dot(up_)) / far) * at_.s, z: far };
          },
          async mask(k) {
            if (k === 'end') him.masks.end ??= await picture(await (await fetch(asset(`${DIR}/seen_end.webp`))).blob()); // (his plinth is in that picture too)
          },
        },
      });
      if (import.meta.env.DEV) window.__hero.detector = detector;
      if (reduced) return void emit('hero:files'); // one still picture, and nothing more to fetch
      layers.fill().then(async () => {
        if (gone || !info.look) return;
        emit('hero:files'); // (whoever waits its turn may load now: src/three/gate.js)
        const l = new Looker(info, him, { dir: DIR, pics: layers.pics, ahead: isCoarsePointer() });
        for (const k of Object.keys(info.look.places)) {
          await l.load(k);
          if (gone) return;
          looker = l;
        }
        await looker.loadClips();
      }, failed); // (a look or a clip that doesn't come is only missed)
      if (atTop) {
        const o = { i: 0 };
        opening = gsap.to(o, { i: first, duration: first / 30, ease: 'none', delay: 0.35, paused: true, onUpdate: () => layers.go(Math.round((pos = o.i))), onComplete: () => (opening = null) });
        curtain.then(() => {
          if (import.meta.env.DEV) window.__heroOpens?.();
          opening?.play();
        });
      }

      // ── the scroll ──
      const moving = () => {
        stage.classList.add('is-moving'); // (what moves, as layers of its own: hero-layers.css)
        clearTimeout(stirred);
        stirred = setTimeout(() => stage.classList.remove('is-moving'), 180);
      };
      tl = gsap.timeline({
        onUpdate: moving,
        scrollTrigger: {
          trigger: section,
          start: 'top top',
          end: () => '+=' + long(),
          invalidateOnRefresh: true,
          refreshPriority: 1,
          scrub: 0.5,
          onUpdate: (self) => {
            const p = self.progress;
            if (p > 0.004 && opening) opening = void opening.kill();
            way = self.direction || way;
            scrolled = performance.now();
            if (!opening) {
              pos ??= layers.shown ?? layers.index; // (from wherever the opening was: he goes on from there)
              goal = first + p * (last - first);
              if (!awake) layers.go(Math.round((pos = goal)), way);
            }
            bar(p);
            rest = Math.max(1 - p / 0.06, (p - 0.93) / 0.07, 0);
          },
        },
      });
      const drift = isPhone() ? 12 : 36; // (px a line goes on while it is read: on a phone no further than the margin)
      const soft = isPhone() ? () => ({}) : (px) => ({ filter: `blur(${px}px)` });
      // His name leaves as the lens starts round him: far words slower than near ones.
      tl.to(title, { x: () => -innerWidth * 0.10, autoAlpha: 0, duration: 0.17, ease: 'power1.in' }, 0.05)
        .to(section.querySelector('.hero-copy'), { x: () => -innerWidth * 0.16, duration: 0.12, ease: 'power1.in' }, 0.04)
        // (Their frame, not the lines themselves: those belong to the intro, which may still be running.)
        .to(content, { autoAlpha: 0, duration: 0.11, ease: 'power1.in' }, 0.04)
        .to(shade, { autoAlpha: 0, duration: 0.2, ease: 'none' }, 0.06)
        .fromTo(progress, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.04 }, 0.06)
        .to(progress, { autoAlpha: 0, duration: 0.04 }, 0.92);
      // A phone shows a narrow strip of the picture: it goes with him to the middle.
      if (isPhone()) tl.fromTo(Object.values(canvases), { objectPosition: '62% 40%' }, { objectPosition: '49% 40%', duration: 0.4, ease: 'none' }, 0.08);
      if (!isPhone() && info.cam) {
        // They come forward to their place as the lens comes round, and leave to either side, the near ones faster.
        words = new Words(section.querySelector('.hero-statements'), canvases.him, info);
        talk = gsap.timeline({ paused: true }).set({}, {}, 1);
        for (const w of words.all) {
          talk.fromTo(w.el, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.04, ease: 'power1.out' }, w.from)
            .fromTo(w, { back: 0.55 }, { back: 0, duration: 0.075, ease: EASE.out, immediateRender: false }, w.from)
            .to(w.el, { autoAlpha: 0, duration: 0.03, ease: 'power1.in' }, w.to)
            .fromTo(w, { aside: 0 }, { aside: Math.sign(w.x ?? words.all.find((v) => v.text === w.over).x) * (w.small && !w.over ? 0.42 : 0.3), duration: 0.03, ease: 'power1.in', immediateRender: false }, w.to);
        }
        gsap.set(statements, { autoAlpha: 0 });
      } else statements.forEach((el, i) => {
        const at = [0.33, 0.47][i] ?? 0.47;
        tl.fromTo(el, { autoAlpha: 0, x: 90, ...soft(10) }, { autoAlpha: 1, x: 0, ...soft(0), duration: 0.045, ease: EASE.out }, at)
          .to(el, { x: -drift, duration: 0.06, ease: 'none' }, at + 0.045)
          .to(el, { autoAlpha: 0, x: -3 * drift, ...soft(10), duration: 0.04, ease: EASE.in }, at + 0.1);
      });
      tl.fromTo(outro, { autoAlpha: 0, y: 40 }, { autoAlpha: 1, y: 0, duration: 0.07, ease: EASE.out }, 0.87).set({}, {}, 1);
      ScrollTrigger.refresh();
      if (!opening) {
        goal = pos = step(tl.scrollTrigger.progress);
        layers.go(goal);
      }
    })
    .catch(failed);

  // Statements and the hand-over stand behind him too.
  const wordsHome = [section.querySelector('.hero-statements'), outro].map((el) => [el, el.nextSibling]);
  canvases.him.before(...wordsHome.map(([el]) => el));

  return {
    destroy() {
      gone = true;
      ScrollTrigger.removeEventListener('refreshInit', fitRoom);
      leaving.scrollTrigger?.kill(); // (gsap.matchMedia may have been here first)
      leaving.kill();
      dark.remove();
      room.remove();
      stage.classList.remove('is-held');
      opening?.kill();
      tl?.scrollTrigger?.kill();
      tl?.kill();
      talk?.kill();
      sight.disconnect();
      nearby.disconnect();
      wake(false);
      offSpot();
      offIdle.forEach((f) => f());
      detector?.dispose();
      window.removeEventListener('pointermove', onMove);
      stage.removeEventListener('click', onClick);
      stage.style.cursor = '';
      sized.disconnect();
      removeEventListener('scroll', leave);
      layers?.dispose();
      words?.dispose();
      looker?.dispose();
      him?.dispose();
      clearTimeout(covered);
      clearTimeout(stirred);
      wordsHome.forEach(([el, next]) => stage.insertBefore(el, next?.parentElement === stage ? next : null));
      outro.innerHTML = said;
      Object.values(canvases).forEach((el) => el.remove());
      title.style.fontSize = '';
      gsap.set([title, content, section.querySelector('.hero-copy'), ...statements, outro], { clearProps: 'all' });
      stage.classList.remove('is-ready', 'is-moving');
    },
  };
}

/** Entrance animation for the hero copy, played once on load. */
export function playHeroIntro({ reduced }) {
  const lines = gsap.utils.toArray('#hero .hero-name-line');
  const items = gsap.utils.toArray('#hero .reveal-hero');
  if (reduced) {
    gsap.set([...lines, ...items], { clearProps: 'all', autoAlpha: 1, y: 0 });
    document.documentElement.classList.add('intro-done');
    return;
  }
  // fromTo, not from: the .js CSS guard pre-hides these, and gsap.from() would
  // read that hidden state as the animation's END value.
  //
  // No clearProps either, for the same reason: clearing the inline transform
  // would hand control back to the CSS guard and snap the name off-screen
  // again. The guard is switched off with .intro-done once we're done.
  const tl = gsap.timeline({
    delay: 0.15,
    onComplete: () => document.documentElement.classList.add('intro-done'),
  });
  // `y: 0` is not redundant: GSAP parses the CSS translateY(110%) guard into an
  // internal pixel `y`, and animating only yPercent would leave that offset
  // behind for good.
  tl.fromTo(
    lines,
    { yPercent: 115, y: 0 },
    { yPercent: 0, y: 0, duration: 1.05, ease: EASE.expo, stagger: 0.08 },
    0
  ).fromTo(
    items,
    { autoAlpha: 0, y: 26 },
    { autoAlpha: 1, y: 0, duration: 0.8, ease: EASE.out, stagger: 0.07 },
    0.25
  );
  return tl;
}
