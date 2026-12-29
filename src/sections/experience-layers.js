/**
 * Experience, in layers.
 *
 * The hall of the other sections, once more, and it stays while you scroll. From
 * far to near:
 *
 *   1  the hall        a far picture and a near one
 *   2  "Experience"    live text, as large as the room
 *   3  the line        the timeline; it runs on off the right of the screen
 *   4  the roles       they hang under it and go by, one at a time
 *   5  him             he sits on the line with his mug, and reads along
 *   6  before the lens  the lit edge of a sheet of glass, a camera that watches him, out of focus
 *
 * Scroll on and the next role comes along the line. It gets there by itself: you
 * only say which, so two are never left half way. The line lags when the roles
 * set off and swings on when they stop, and he with it: his back takes it up, his
 * shins trail, the mug stays level. (The pictures for that are not played but
 * looked up, by where in its swing the line is and how strongly it swings.)
 *
 * Point at him and he raises his mug to you, drinks, and his glasses steam up;
 * left alone he does it now and then. Cross the line and it quivers.
 *
 * The size of it all follows from the words: the room above the line is what the
 * longest role leaves of the screen. Where that is too little, on phones and touch,
 * and with less motion or none, he is a still on the line and the roles are a list.
 *
 * His pictures: scripts/blender/character/anim/pack_exp.py. All in em of the stage
 * (100 px at 1440 x 900) from where he sits.
 */
import '../styles/experience-layers.css';
import { FrameParts, manifest } from '../character/frames.js';
import { asset } from '../core/asset.js';
import { isCoarsePointer } from '../core/device.js';
import { NEAR, ahead } from '../core/line.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { addSpot } from '../character/spots.js';
import { gsap, ScrollTrigger } from '../core/motion.js';
import { scrollTo } from '../core/smooth-scroll.js';
import { dawn } from './hall-dawn.js';
import { HimClips, askAll, clamp, kitOf, smooth, three } from './him-clips.js';
import { StageLight } from './stage-light.js';

const BASE = '/him/experience/';
const HALL = '/him/about/room';
const WIDE = '(min-width: 1100px)';
const SAYS = [0.30, 0.145]; // where his bubbles point, of his picture: by his hair, on the free side
const ROOM = { over: 4.3, least: 54, most: 150, wide: 0.0694, pad: 30 }; // em the scene needs above the line; px an em is, at least, at most, and of the screen's width; px left under the words
const TYPE = [18, 17, 16.5, 16, 15.5, 15, 14.5, 14]; // px the roles may be set in
const LINE = 66; // times that, a role is wide at its best
const HANG = 0.11; // em the line hangs under him
const PER = 0.72; // of a screen's height to scroll from one role to the next
const LAST = 0.5; // and what the last one stays
const BEHIND = 0.22; // em past his seat where the next role waits (its knot is behind him)
const LEAN = 0.05; // of that, how far a role has set off before it goes
// The line with him on it: how quick (rad/s) and soft; what a role passing (a role/s^2) and the page (a screen/s^2) do to it; em it goes at full swing.
const SWING = { w: 2 * Math.PI * 1.25, z: 0.15, roles: -7.5, page: 1.7, most: 34, far: 0.19 };
const STRING = { w: 2 * Math.PI * 3.9, waves: 6, damp: [1.1, 0.6], most: 14 };
const PASS = { ease: 0.13, w: 5.4 }; // a role on its way: s it takes to set off, and then how quick
const ALONE = [15, 24]; // s till he raises it by himself
const el = (tag, cls, html = '') => Object.assign(document.createElement(tag), { className: cls, innerHTML: html });
const between = (a, b) => a + Math.random() * (b - a);

/** A role on its way to the front, dt seconds on. */
function slide(p, to, dt) {
  const h = dt / 4;
  for (let i = 0; i < 4 && h; i++) {
    p.a += (to - p.a) * (1 - Math.exp(-h / PASS.ease));
    p.v += (PASS.w * PASS.w * (p.a - p.x) - 2 * PASS.w * p.v) * h;
    p.x += p.v * h;
  }
}

/** What pulls at the line meanwhile: the roles as they set off and stop, and the page itself. */
function pull(line, passing, scrolls, dt) {
  const was = line.pace;
  line.pace += (SWING.roles * clamp(passing, -4, 4) + SWING.page * scrolls - line.pace) * (1 - Math.exp(-dt / 0.045));
  return clamp((line.pace - was) / dt, -SWING.most, SWING.most);
}

/** And how it gives, h seconds on. */
function give(line, push, h) {
  const { w, z } = SWING;
  line.v += (push - w * w * line.x * (1 + 1.6 * line.x * line.x) - 2 * z * w * line.v) * h;
  line.x += line.v * h;
}

/** Him on the line. */
class OnTheLine extends HimClips {
  constructor(kit, room) {
    super(kit, 'line');
    Object.assign(this, { room, loop: 'reads', want: false, shown: 0, riding: false, grip: 0, alone: between(8, 12), since: 9 });
    this.near.root.remove(); // (nothing of him is before the words)
    this.kit.here.add(this);
  }

  get layers() {
    return [this.all];
  }

  get busy() {
    return this.want || this.script?.what === 'toasts';
  }

  get able() {
    return !!this.frame && this.frames.got.has('toasts');
  }

  decide() {
    if (!this.want || !this.able || this.riding) return null;
    this.want = false;
    return {
      what: 'toasts',
      f: this.run('toasts', 0, this.M.sets.toasts.n - 1),
      end: () => Object.assign(this, { alone: between(...ALONE), since: 0 }),
    };
  }

  /** The picture for the line's swing: s, how strong (0..1); turn, where in it (0 lowest .. 1). */
  pick(s, turn, off = 0) {
    const { turns, force, n } = this.M.sets.rides;
    const round = clamp(Math.round(s * force - turn) + off, 0, force);
    const strong = (round + turn) / force;
    if (!off && s < Math.abs(strong - s)) return this.run('reads', 0, 0)[0]; // (as good as still)
    const i = Math.min(n - 1, turns * round + (Math.round(turn * turns) % turns));
    return this.run('rides', i, i)[0];
  }

  /** Of the pictures that are there, the one most like it. */
  like(s, turn) {
    const { turns, force } = this.M.sets.rides;
    const at = (r, t) => [r * Math.cos(2 * Math.PI * t), r * Math.sin(2 * Math.PI * t)];
    const [x, y] = at(s, turn);
    let [best, least] = [null, Infinity];
    for (const n of this.frames.open.keys()) {
      const [set, k] = n.split('_');
      const i = Number(k);
      if (set !== 'rides' && n !== 'reads_000') continue;
      const [u, v] = set === 'rides' ? at(i / turns / force, (i % turns) / turns) : [0, 0];
      const far = Math.hypot(u - x, v - y);
      if (far < least) [best, least] = [[set, i], far];
    }
    return best && this.run(best[0], best[1], best[1])[0];
  }

  advance(dt) {
    const { s, turn } = this.room.swinging();
    this.since += dt;
    if (this.riding) {
      // He lets it take him, and sits still again when it does, or when he has something to do.
      this.grip = clamp(this.grip + (this.want ? -dt / 0.3 : dt / 0.22), 0, 1);
      const felt = s * this.grip;
      if (felt < 0.03 && (this.want || s < 0.03)) {
        Object.assign(this, { riding: false, grip: 0, idle: 0 });
        return super.advance(dt);
      }
      const f = this.pick(felt, turn);
      if (this.ready(f.n)) this.frame = f;
      else this.stalls++, (this.frame = this.like(felt, turn) ?? this.frame);
      return this.ask();
    }
    if (!this.script && !this.want && s > 0.05 && this.frame && this.frames.got.has('rides')) {
      // From wherever he is in his reading, back to how he sits, the short way.
      const start = () => Object.assign(this, { riding: true, grip: 0, idle: 0 });
      if (this.frame.set === this.loop && this.frame.i) Object.assign(this, { script: { what: 'settles', f: this.nearest(this.frame), end: start }, i: 0, acc: 0 });
      else start();
    }
    if (!this.busy && !this.riding && this.room.there && (this.alone -= dt) < 0) this.asked();
    super.advance(dt);
  }

  /** Someone points at him. */
  asked() {
    if (!this.busy && this.able) this.want = true;
  }

  /** On the swinging line the pictures of that come first: where it will be over the next half second. */
  ask() {
    if (!this.riding) return super.ask();
    const names = [this.frame.n, ...this.swings(), ...[0, 1, 2, 3].map((i) => `reads_${three(i)}`), ...this.first()];
    this.wants = [...new Set(names)].filter((n) => this.frames.has(n));
    askAll(this.kit);
  }

  ahead() {
    return [...(this.script?.what === 'settles' || this.room.lively ? this.swings() : []), ...this.first()];
  }

  /** And, for the very next ones, a little stronger or weaker: the page may pull at it till then. */
  swings() {
    const next = this.room.coming();
    const list = next.map(([s, t]) => this.pick(s, t).n);
    return [...list.slice(0, 4), ...next.slice(0, 4).flatMap(([s, t]) => [1, -1].map((off) => this.pick(s, t, off).n)), ...list.slice(4)];
  }

  /** The first of his answer, so it comes at once. */
  first() {
    return this.busy || !this.frames.got.has('toasts') ? [] : [0, 1, 2, 3, 4, 5].map((i) => `toasts_${three(i)}`);
  }

  /** Where the mug's rim is (em), and how white his glasses are. */
  get mug() {
    const { set, i } = this.frame;
    const { mug, fog } = this.M.sets[set];
    return [...mug[i], fog?.[i] ?? 0];
  }

  step(real) {
    const dt = this.even(real);
    this.advance(dt);
    if (this.frame) this.shown += dt;
    this.alpha = smooth(0, 0.55, this.shown);
    this.draw();
    return dt;
  }
}

/** What rises from the mug: three wisps, each a row of soft round puffs. */
class Steam {
  constructor() {
    this.canvas = el('canvas', 'xl-steam');
    this.canvas.setAttribute('aria-hidden', 'true');
    this.ctx = this.canvas.getContext('2d');
    const puff = (this.puff = document.createElement('canvas'));
    puff.width = puff.height = 48;
    const c = puff.getContext('2d');
    const g = c.createRadialGradient(24, 24, 0, 24, 24, 24);
    for (const [at, a] of [[0, 0.5], [0.35, 0.28], [0.7, 0.07], [1, 0]]) g.addColorStop(at, `rgb(240 236 255 / ${a})`);
    c.fillStyle = g;
    c.fillRect(0, 0, 48, 48);
    this.t = 0;
  }

  /** px: how large an em is on the screen's own pixels. */
  size(px) {
    this.px = px;
    [this.canvas.width, this.canvas.height] = [Math.round(1.1 * px), Math.round(1.5 * px)];
  }

  step(dt, much) {
    const { ctx, px, canvas } = this;
    this.t += dt;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (much < 0.02) return;
    for (let k = 0; k < 3; k++) {
      for (let i = 0; i < 16; i++) {
        const life = (this.t * 0.21 + i / 16 + k * 0.021) % 1;
        const x = 0.55 + (k - 1) * 0.1 + (0.02 + 0.13 * life) * Math.sin(5.2 * life - this.t * 1.15 + k * 2.1);
        const r = (0.06 + 0.13 * life) * px;
        ctx.globalAlpha = much * 0.46 * Math.sin(Math.PI * Math.min(1, life * 1.12 + 0.06)) ** 1.4 * (0.75 + 0.25 * Math.sin(this.t * 0.9 + k * 2.4));
        ctx.drawImage(this.puff, x * px - r, (1.42 - 1.25 * life) * px - r, 2 * r, 2 * r);
      }
    }
  }
}

class Room {
  constructor(section) {
    this.section = section;
    this.mq = matchMedia(WIDE);
    this.want = { x: 0, y: 0 };
    this.at = { x: 0, y: 0 };
    this.build();
    this.set();
    const change = () => {
      cancelAnimationFrame(this.later);
      this.later = requestAnimationFrame(() => this.set());
    };
    new ResizeObserver(() => (innerWidth !== this.W || innerHeight !== this.H) && change()).observe(document.documentElement);
    addEventListener('resize', change);
    onMotionChange(change);
    document.fonts?.ready.then(change); // (the words' size decides everything's)
    new IntersectionObserver((es, _, e = es.at(-1)) => {
      this.near = e.isIntersecting;
      if (this.near) this.bring();
    }, { rootMargin: NEAR }).observe(this.stage);
    ahead(() => this.first());
    new IntersectionObserver((es, _, e = es.at(-1)) => this.show(e.isIntersecting), { rootMargin: '-1px 0px' }).observe(this.stage); // (not while it only touches the window's edge, as it does from the next section)
    addEventListener('pointermove', (e) => {
      if (e.pointerType === 'touch') return;
      this.want = { x: (e.clientX / innerWidth) * 2 - 1, y: (e.clientY / innerHeight) * 2 - 1 };
      if (this.on && this.is === 'live') this.crossed(e.clientX, e.clientY, performance.now());
    }, { passive: true });
    addSpot('experience', {
      frame: 'fourteen seconds',
      spot: () => (this.on && this.is === 'live' && this.there && this.him && !this.him.script ? this.him.spot(this.stage, SAYS[0], SAYS[1], 'left') : null),
      hit: (x, y) => !!this.on && !!this.him?.hit(x, y),
    });
    if (import.meta.env.DEV) window.__experience = this;
  }

  /** The page's own words, in the room. */
  build() {
    const { section } = this;
    const q = (s) => section.querySelector(s);
    section.classList.add('is-layered');
    const img = (k) => `<img class="xl-room is-${k}" data-src="${HALL}/${k}.webp" alt="" decoding="async" fetchpriority="high">`;
    this.stage = el('div', 'xl-stage', `<div class="xl-hall" aria-hidden="true">${img('back')}${img('mid')}</div><div class="xl-shade" aria-hidden="true"></div>`);
    this.rooms = [...this.stage.querySelectorAll('.xl-room')];
    dawn(this.stage.firstChild);
    this.light = new StageLight('experience');
    this.words = el('div', 'xl-words');
    this.title = q('.section-title');
    const mask = el('div', 'xl-mask');
    mask.append(this.title);
    this.words.append(q('.eyebrow'), mask);
    this.svg = el('div', 'xl-line', '<svg aria-hidden="true"><path/><path/><path/></svg>').firstChild;
    this.svg.classList.add('xl-line');
    this.paths = [...this.svg.querySelectorAll('path')];
    this.list = q('#experience-timeline');
    this.rows = [...this.list.querySelectorAll('.tl-row')];
    this.roles = el('div', 'xl-roles');
    this.roles.append(this.list);
    this.knots = this.rows.map(() => el('i', 'xl-knot'));
    this.seat = el('div', 'xl-seat');
    this.stage.append(this.light.beam, this.words, this.svg, ...this.knots, this.roles, this.seat, this.light.near);
    q('.container').remove();
    section.append(this.stage);
    // A role that is reached with the keyboard comes to the front.
    this.list.addEventListener('focusin', (e) => {
      const i = this.rows.indexOf(e.target.closest('.tl-row'));
      if (this.is === 'live' && i >= 0 && i !== this.role) this.go(i);
    });
  }

  /** 'live', or 'still': on narrow, low or touch screens, and for whoever wants less motion, or none. */
  choose() {
    return motionLevel() === 'full' && this.mq.matches && !isCoarsePointer() && this.fit() ? 'live' : 'still';
  }

  /** As large as the words under it allow. False: too small to be worth it. */
  fit() {
    const { stage, section } = this;
    section.classList.add('is-live');
    const [W, H] = [stage.clientWidth, innerHeight];
    const top = clamp(W * ROOM.wide, ROOM.least, ROOM.most);
    const at = (type) => {
      let em = top;
      section.style.setProperty('--type', `${type}px`);
      for (let k = 0; k < 5; k++) {
        section.style.setProperty('--xl', `${em}px`);
        this.wide = this.seat.offsetLeft - 2.15 * em - this.words.offsetLeft;
        section.style.setProperty('--row', `${this.wide}px`);
        this.long = Math.max(...this.rows.map((r) => r.offsetHeight));
        const next = Math.min(top, (H - ROOM.pad - this.long) / (ROOM.over + HANG));
        if (Math.abs(next - em) < 0.25) break;
        em = Math.max(next, 30);
      }
      return em;
    };
    // He and the words each want to be large: the size at which neither gives up more than the other.
    let best = [0, TYPE[0]];
    for (const type of TYPE) {
      const em = at(type);
      const fair = Math.min(em / top, type / clamp(this.wide / LINE, TYPE.at(-1), TYPE[0]));
      if (fair > best[0] + 0.004) best = [fair, type];
    }
    const em = at(best[1]);
    const { long } = this;
    if (em < ROOM.least) return false;
    this.em = em;
    // What room is left goes to both sides of it.
    this.Y = ROOM.over * em + Math.min(0.42 * (H - ROOM.pad - long - (ROOM.over + HANG) * em), 1.1 * em);
    section.style.setProperty('--line', `${this.Y}px`);
    // The word reaches him: a little wider set where the screen is low, smaller where it is narrow.
    const { title } = this;
    title.style.cssText = '';
    const room = this.seat.offsetLeft - 0.25 * em - this.words.offsetLeft;
    const size = parseFloat(getComputedStyle(title).fontSize);
    const range = document.createRange();
    range.selectNodeContents(title);
    const has = range.getBoundingClientRect().width;
    const n = title.textContent.trim().length;
    if (has > room) title.style.fontSize = `${(size * room) / has}px`;
    else title.style.letterSpacing = `${(-0.012 + Math.min(0.035, (room - has) / n / size)).toFixed(4)}em`;
    this.apart = this.seat.offsetLeft + BEHIND * em - this.words.offsetLeft;
    return true;
  }

  /** Everything as this screen and this visitor need it. */
  set() {
    const { section } = this;
    // (Behind an open case study nothing here has a size: it is set as it comes back.)
    if (!section.offsetWidth) return void (this.W = 0);
    [this.W, this.H] = [innerWidth, innerHeight];
    const was = this.is;
    const is = (this.is = this.choose());
    section.classList.toggle('is-live', is === 'live');
    if (is === 'live') {
      section.style.setProperty('--travel', `${((this.rows.length - 1) * PER + LAST) * 100}svh`);
      this.wire = [this.words.offsetLeft, this.seat.offsetLeft];
      if (was !== 'live') Object.assign(this, { role: null, x: 0, v: 0, pace: 0, top: null, pass: { a: 0, x: 0, v: 0 }, strings: Array.from({ length: STRING.waves }, () => [0, 0]) });
    } else {
      for (const k of ['--xl', '--row', '--type', '--line', '--travel']) section.style.removeProperty(k);
      this.title.style.cssText = '';
      for (const e of [...this.rows, ...this.knots, ...this.rooms, this.words, this.seat]) e.style.cssText = '';
    }
    if (is !== was) {
      // As a list the roles stand under the room, in the page's own column.
      if (is === 'live') this.stage.insertBefore(this.roles, this.seat);
      else this.stage.after(this.roles);
      this.leave();
      if (this.near) this.bring();
      if (was) ScrollTrigger.refresh();
    }
    if (is === 'live') this.him && this.steam.size(this.em * Math.min(2, devicePixelRatio));
    this.lined = null;
    this.place(0);
  }

  /** All there is of him here. */
  async whole() {
    const M = (this.M = await manifest(BASE));
    return (this.kit ??= kitOf(M, new FrameParts(M, BASE, this.stage)));
  }

  /** What it is first seen with: the hall, and him. */
  async first() {
    this.rooms.forEach((i) => (i.src ||= asset(i.dataset.src)));
    if (this.mq.matches) this.light.load();
    if (this.mode === 'still') return void (new Image().src = asset(`${BASE}still.webp`));
    await (await this.whole()).parts.lead('reads');
  }

  /** Him and the hall, once the page gets near. */
  async bring() {
    const mode = this.is;
    if (this.root || this.bringing === mode) return;
    this.bringing = mode;
    try {
      this.first().catch(() => {}); // (what is wrong is said below)
      const { parts } = await this.whole();
      if (this.is !== mode) return;
      if (mode === 'still') {
        const root = el('div', '');
        root.append(Object.assign(new Image(), { src: asset(`${BASE}still.webp`), alt: '', decoding: 'async' }));
        root.setAttribute('aria-hidden', 'true');
        return this.put(root);
      }
      const him = (this.him = Object.assign(new OnTheLine(this.kit, this), { sure: false }));
      this.put(him.all.root);
      this.steam = new Steam();
      this.steam.size(this.em * Math.min(2, devicePixelRatio));
      this.me = Object.assign(el('button', 'xl-me'), { type: 'button' });
      this.me.setAttribute('aria-label', 'Have him raise his mug to you');
      this.me.addEventListener('pointerenter', (e) => e.pointerType === 'mouse' && this.him?.since > 4 && this.him.asked());
      this.me.addEventListener('click', () => this.him?.asked());
      this.seat.append(this.steam.canvas, this.me);
      await parts.begin('reads');
      him.sure = true;
      if (this.is === mode) await Promise.all(['rides', 'toasts'].map((k) => parts.fetch(k)));
    } catch (e) {
      console.warn('[experience-layers]', e);
      if (this.him && !this.him.sure) this.leave(); // (whoever comes back later asks again)
    } finally {
      if (this.bringing === mode) this.bringing = null;
    }
  }

  put(root) {
    const [x, y, w, h] = this.M.views.line.box;
    root.className = 'xl-him';
    root.style.cssText = `left:${x}em;top:${y}em;width:${w}em;height:${h}em`;
    this.seat.append(root);
    this.root = root;
  }

  leave() {
    this.him?.leave();
    this.seat.replaceChildren();
    Object.assign(this, { him: null, root: null, steam: null, me: null });
  }

  // ------------------------------------------------------------- each frame
  show(on) {
    if (on === this.on) return;
    this.on = on;
    cancelAnimationFrame(this.raf);
    if (on) {
      let last = performance.now();
      const tick = (now) => {
        this.raf = requestAnimationFrame(tick);
        const dt = (now - last) / 1000;
        last = now;
        if (dt > 0 && !this.manual) this.step(dt);
      };
      this.top = null;
      this.raf = requestAnimationFrame(tick);
    } else if (this.him) {
      this.him.wants = [];
      askAll(this.kit);
    }
  }

  step(dt) {
    if (this.is !== 'live') return;
    const s = this.him?.step(dt) ?? Math.min(dt, 0.05);
    const k = 1 - Math.exp(-Math.min(dt, 0.06) / 0.19);
    for (const a of ['x', 'y']) this.at[a] += (this.want[a] - this.at[a]) * k;
    this.place(s);
    if (!this.him?.frame || !s) return;
    const [x, y, fog] = this.him.mug;
    this.steam.canvas.style.transform = `translate(${x - 0.55}em, ${y - 1.42}em)`;
    this.steam.step(s, this.him.alpha * (1 - 0.85 * fog));
  }

  /** Where the page is, which role that asks for, and all that follows from it. */
  place(dt) {
    if (this.is !== 'live') return;
    const { top } = this.section.getBoundingClientRect();
    const into = clamp(-top / this.H, 0, (this.rows.length - 1) * PER + LAST) / PER;
    const role = Math.min(this.rows.length - 1, Math.floor(into));
    this.there = top < 0.3 * this.H && top > -this.H * ((this.rows.length - 1) * PER + LAST + 0.3);
    const to = role + (role < this.rows.length - 1 ? LEAN * smooth(0.6, 1, into - role) : 0);
    if (this.role === null || (dt && !this.on)) this.pass = { a: to, x: to, v: 0 }; // (arrived by a link: it is simply there)
    if (role !== this.role) this.front(role);
    this.to = to;
    slide(this.pass, to, dt);
    if (dt) this.swing(dt, top);
    this.draw();
  }

  /** The role at the front: the others can't be clicked. */
  front(role) {
    this.role = role;
    this.rows.forEach((r, i) => r.classList.toggle('is-front', i === role));
  }

  /** To a role, as if by scrolling. */
  go(i) {
    scrollTo(this.section.getBoundingClientRect().top + scrollY + (i + 0.3) * PER * this.H);
  }

  // ------------------------------------------------------------- the line
  swing(dt, top) {
    const moved = this.top === null ? 0 : (this.top - top) / this.H / dt;
    this.top = top;
    this.scrolls = Math.abs(moved) > 14 ? 0 : moved; // (not when a link takes it somewhere)
    const n = 6;
    const h = dt / n;
    const push = pull(this, this.pass.v, this.scrolls, dt);
    for (let i = 0; i < n; i++) {
      give(this, push, h);
      this.strings.forEach((q, j) => {
        const W = STRING.w * (j + 1);
        q[1] += (-W * W * q[0] - 2 * (STRING.damp[0] + STRING.damp[1] * (j + 1)) * q[1]) * h;
        q[0] += q[1] * h;
      });
    }
  }

  get lively() {
    return Math.hypot(this.x, this.v / SWING.w) > 0.03;
  }

  /** How strongly it swings (0..1), and where in it it is: 0 lowest, 0.5 highest. */
  swinging(x = this.x, v = this.v) {
    const turn = Math.atan2(-v / SWING.w, x) / (2 * Math.PI);
    return { s: Math.min(1, Math.hypot(x, v / SWING.w)), turn: (turn + 1) % 1 };
  }

  /** The same over the next half second: the role on its way goes on, and the page comes to rest. */
  coming() {
    const list = [];
    const line = { x: this.x, v: this.v, pace: this.pace };
    const pass = { ...this.pass };
    const grip = this.him.grip;
    for (let k = 1; k <= 15; k++) {
      slide(pass, this.to, 1 / 30);
      const push = pull(line, pass.v, this.scrolls * 0.75 ** k, 1 / 30);
      for (let i = 0; i < 6; i++) give(line, push, 1 / 180);
      const { s, turn } = this.swinging(line.x, line.v);
      list.push([s * Math.min(1, grip + k / 30 / 0.22), turn]);
    }
    return list;
  }

  /** px from the stage's top, at x; still: as it hangs when nothing moves. */
  y(x, still = false) {
    const seat = this.wire[1];
    const deep = (HANG + (still ? 0 : SWING.far * this.x)) * this.em;
    const far = this.W + 2.6 * this.em;
    const along = x < seat ? x / seat : (far - x) / (far - seat);
    const near = 1 - Math.min(1, Math.abs(x - seat) / (0.9 * this.em)); // (round where he sits)
    let y = this.Y + deep * (along - 0.06 * near * near);
    if (!still && this.rings && x < seat) y += this.strings.reduce((s, [h], j) => s + h * Math.sin((j + 1) * Math.PI * along), 0);
    return y;
  }

  /** The pointer is there now (ms): from one side of the line to the other, it plucks it. */
  crossed(x, y, now) {
    const was = this.pointer;
    y -= this.stage.getBoundingClientRect().top;
    this.pointer = { x, y, now };
    const end = this.wire[1] - 0.9 * this.em;
    if (!was || now - was.now > 120 || x > end || x < 4 || (was.y - this.y(was.x)) * (y - this.y(x)) >= 0) return;
    const v = ((y - was.y) / Math.max(4, now - was.now)) * 1000;
    if (Math.abs(v) < 90) return;
    const h = clamp(v * 0.012, -STRING.most, STRING.most);
    const p = clamp(x / this.wire[1], 0.06, 0.94);
    this.strings.forEach((q, i) => {
      const k = i + 1;
      q[0] += ((2 * h) / (k * k * Math.PI * Math.PI * p * (1 - p))) * Math.sin(k * Math.PI * p);
    });
    this.v += h * p * 0.12; // he feels it, more the nearer it was
  }

  draw() {
    const { em, pass, at } = this;
    const move = (e, x, y) => (e.style.transform = `translate3d(${x.toFixed(2)}px, ${y.toFixed(2)}px, 0)`);
    move(this.rooms[0], at.x * 15 - pass.x * 0.7 * em, at.y * 5);
    move(this.rooms[1], at.x * 8 - pass.x * 1.12 * em, at.y * 3);
    // (what is near swings aside while the roles go by, and the page's own scrolling moves it most)
    this.light.move(at, clamp(-pass.v * 0.34, -0.9, 0.9) * em, clamp((this.top ?? 0) / this.H, -0.12, 1) * 0.9 * em);
    move(this.words, at.x * 4, 0);
    move(this.seat, 0, this.y(this.wire[1]));
    this.rings = this.strings.some(([h, v]) => Math.abs(h) > 0.05 || Math.abs(v) > 1);
    const left = this.wire[0];
    this.rows.forEach((r, i) => {
      const x = left + (i - pass.x) * this.apart;
      const alpha = clamp(1 - (left - x) / (6.4 * em), 0, 1);
      const out = x > this.wire[1] || alpha <= 0;
      if (!out || r.out !== out) {
        move(r, x, this.y(clamp(x, 0, this.W), true));
        r.style.opacity = alpha.toFixed(3);
      }
      r.out = out;
      const k = this.knots[i];
      const gone = x > this.W + 20 || alpha <= 0;
      if (!gone) move(k, x + 0.05 * em, this.y(clamp(x + 0.05 * em, 0, this.W)));
      k.style.opacity = gone ? 0 : alpha.toFixed(3);
    });
    const key = `${this.x.toFixed(3)}|${this.W}|${this.Y}|${em}`;
    if (!this.rings && key === this.lined) return;
    this.lined = this.rings ? null : key;
    let d = '';
    const by = this.rings ? 9 : 24;
    for (let x = -by; x < this.W + by; x += by) d += `${d ? 'L' : 'M'}${x} ${this.y(x).toFixed(2)}`;
    d += `L${this.W + by} ${this.y(this.W + by).toFixed(2)}`;
    this.paths.forEach((p) => p.setAttribute('d', d));
  }

  /** The word rises from behind the line. */
  enter() {
    if (motionLevel() !== 'full') return;
    gsap.from(this.title, { yPercent: 104, duration: 1.25, ease: 'expo.out', clearProps: 'transform', scrollTrigger: { trigger: this.section, start: 'top 45%', once: true } });
  }
}

export function initExperienceLayers() {
  const section = document.querySelector('#experience');
  if (section?.querySelector('.tl-row')) new Room(section).enter();
}
