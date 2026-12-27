/**
 * A case study's opening, in layers.
 *
 * He and the jar stand in the hall of the Hero and About, with the project's
 * name in it, as large as the room. From far to near:
 *
 *   1  the hall     a far picture and a near one
 *   2  the name     live text, parted where he stands so that no letter is lost
 *   3  him          all of him
 *   4  the jar      live and see-through (src/three/scenes/piece.js, slot opts.clear)
 *   5  his hands    what of him is nearer than the jar, over it
 *   6  the words
 *
 *   present  the first one you open in a visit: he pushes his glasses up, leans
 *            in to look at the piece himself, and opens a hand to it
 *   lift     "Lift the glass": one hand on the ball on its top, one on its side;
 *            he sets it down beside him and rests a hand on it; and puts it back
 *   next     at the page's end, once a visit: he steps out of the arrow's way
 *   lost     an address that isn't there, an empty jar: he taps on it, walks
 *            round behind it, looks in from the other side, shows you, comes
 *            back, and has the closest match for you
 *
 * He is pictures (scripts/blender/character/anim/pack_case.py); the glass is the
 * jar's own and goes where his hand is in each of them (the manifest has where).
 * For the two to be one thing they have to change in the same frame of the
 * screen, so the jar's own loop moves him (step), then asks him where it is (has).
 *
 * With a mouse, at full motion, on a wide screen. Nothing here takes the pointer.
 */
import '../styles/case-room.css';
import { asset } from '../core/asset.js';
import { gsap } from '../core/motion.js';
import { isCoarsePointer } from '../core/device.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { FrameParts } from '../character/frames.js';
import { esc } from '../core/util.js';
import { FPS, HimClips, askAll, clamp, kitOf, smooth } from './him-clips.js';

const BASE = '/him/case/';
const HALL = '/him/case/room';
const WIDE = '(min-width: 1080px)';

/** How much further off the jar is seen from with him beside it. */
export const PULL = 1.3255;

const SOON = 0.9; // s he stands there before he presents it
const SETTLE = 0.7; // s he stands by the arrow before he shows you on
const CLEARS = 18; // frames, from where he lifts the glass off its base, in which it stops bending what is in it
const SEEN = { present: 'case-presented', next: 'case-next' }; // once a visit
const LEAST = 360; // px: a smaller box than this and he would be a toy

/**
 * What stands in the room, a line at a time; | is where he is. (A name of one
 * word parts between two letters, as it does behind anyone who stands before it.)
 */
const NAMES = {
  // (Wide models, without a jar and without him.)
  'retail-analytics': ['Retail Analytics Platform'],
  constructsafe: ['ConstructSafe'],
  finmind: ['FinMind'],
  'claims-workbench': ['Property Claim|Review', '& Settlement|Workbench'],
  athletevision: ['Athlete|Vision'],
  neernaadi: ['Neer|Naadi'],
  'mission-builder-3d': ['Mission', 'Builder|3D'],
  courier: ['Courier', 'Management|System'],
  attendance: ['Automated', 'Attendance|System'],
  'indoor-tracking': ['Indoor', 'Tracking|System'],
  observex: ['Observe|X'],
  'kps-cleano': ['KPS|Clean-O'],
  adraf: ['ADR|AF'],
  airdraw: ['Air|Draw'],
  notfound: ['This one’s|empty.'],
};

/** The same, getting faster, and then every other one: he hurries, he doesn't jump. */
const quicker = (list, from = FPS) => list.filter((_, k) => k < 12 || k % 2 === 0 || k === list.length - 1).map((q, k) => ({ ...q, fps: Math.min(1.7 * FPS, from + 3 * k) }));
const once = (key) => {
  try {
    return sessionStorage.getItem(key) !== '1';
  } catch {
    return !once[key];
  }
};
const did = (key) => {
  once[key] = true;
  try {
    sessionStorage.setItem(key, '1');
  } catch {
    /* (kept for this page only) */
  }
};

export const caseCameoWanted = () => motionLevel() === 'full' && !isCoarsePointer() && matchMedia(WIDE).matches;

// What there is to show, fetched once: { M, parts }, or null when it can't be had.
let store = null;
let got = null;
export function loadCaseCameo() {
  if (!caseCameoWanted()) return Promise.resolve(null);
  return (store ??= fetch(asset(`${BASE}manifest.json`))
    .then((r) => {
      if (!r.ok || !/json/.test(r.headers.get('content-type') ?? '')) throw new Error(`manifest: ${r.status}`);
      return r.json();
    })
    .then((M) => (got = kitOf(M, new FrameParts(M, BASE))))
    .catch((e) => {
      console.warn('[case-him]', e);
      return null;
    }));
}

// ------------------------------------------------------------- the room
/** The hall and the name in it, for the case study of p; '' where he and it aren't wanted. */
export function roomMarkup(p) {
  const name = NAMES[p.id];
  if (!name || !got || !caseCameoWanted()) return '';
  const line = (l) => `<span class="cr-line">${l.split('|').map((s) => `<span class="cr-part">${esc(s)}</span>`).join('')}</span>`;
  const img = (k) => `<img class="cr-hall is-${k}" src="${asset(`${HALL}/${k}.webp`)}" alt="" decoding="async">`;
  // (The jar's still and its loop are on the page's black: what is black in them is let through.)
  return `
    <div class="cr-room" aria-hidden="true">${img('back')}${img('mid')}<div class="cr-shade${got.M.clay ? ' is-clay' : ''}"></div></div>
    <div class="cr-name" aria-hidden="true">${name.map(line).join('')}</div>
    <svg class="cr-key" width="0" height="0" aria-hidden="true"><filter id="cr-key" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB"><feColorMatrix values="1 0 0 0 -0.035  0 1 0 0 -0.035  0 0 1 0 -0.043  3 3 3 0 -0.36"/></filter></svg>`;
}

/** The headline: all of it is read out; what the name in the room doesn't say stands under it. */
export function titleMarkup(p) {
  const [, rest] = p.title.split(/:\s*/);
  return `<h1 class="pd-title cr-title${rest ? '' : ' is-said'}" tabindex="-1">${rest ? `<span class="cr-said">${esc(p.title.split(':')[0])}: </span>${esc(rest)}` : `<span class="cr-said">${esc(p.title)}</span>`}</h1>`;
}

/** The hall and the name come in: its parts from behind him, to either side. */
export function enterRoom(el) {
  const room = el.querySelector('.cr-room');
  if (!room) return;
  gsap.from(room, { autoAlpha: 0, duration: 0.9, ease: 'power1.out' });
  el.querySelectorAll('.cr-line').forEach((line, i) => {
    const parts = [...line.children];
    parts.forEach((q, k) => gsap.from(q, { xPercent: parts.length > 1 ? (k ? -9 : 9) : 0, yPercent: parts.length > 1 ? 0 : 16, opacity: 0, duration: 1.1, delay: 0.08 + 0.09 * i, ease: 'expo.out', clearProps: 'transform,opacity' }));
  });
}

// -------------------------------------------------------- beside the jar
const jarView = (lost) => (lost ? 'lost' : 'jar');

class ByTheJar extends HimClips {
  constructor(figure, cameo) {
    super(got, jarView(cameo.lost));
    this.lost = cameo.lost;
    this.shows = cameo.lost ? 'lost' : 'present';
    this.asks = new Promise((ok) => (this.wanted = ok));
    for (const e of ['pointerenter', 'focusin']) figure.addEventListener(e, this.wanted, { once: true });
    Object.assign(this, { figure, cameo, loop: 'stands', want: false, holds: false, t: 0, shown: 0, slot: null, away: false, inView: true });
    const { box } = this.view;
    for (const { root } of this.layers) root.style.cssText = `left:${100 * box[0]}%;top:${100 * box[1]}%;width:${100 * box[2]}%;height:${100 * box[3]}%`;
    figure.prepend(this.all.root);
    figure.append(this.near.root);
    this.lift = this.M.sets.lift;
    this.kit.here.add(this);
    this.io = new IntersectionObserver(([e]) => (this.inView = e.isIntersecting));
    this.io.observe(figure);
    this.load();
    let last = performance.now();
    const tick = (now) => {
      this.raf = requestAnimationFrame(tick);
      const dt = (now - last) / 1000;
      last = now;
      // (Once the jar is live its own loop moves him: the two must change together.)
      if (this.slot || this.manual || dt <= 0 || !this.inView) return;
      this.step(dt);
    };
    this.raf = requestAnimationFrame(tick);
  }

  async load() {
    try {
      await this.frames.fetch('stands');
      const first = this.untold;
      if (first) await this.frames.fetch(this.shows);
      // (Few stay to lift the glass off nothing: that waits till he has shown them, or for a pointer on the jar.)
      if (this.lost) {
        await this.asks;
        if (!this.kit.here.has(this)) return;
      }
      await this.frames.fetch('lift');
      if (!first) this.frames.fetch(this.shows).catch(() => {});
    } catch (e) {
      console.warn('[case-him]', e);
    }
  }

  has_(part) {
    return this.frames.got.has(part);
  }

  /** What he shows by himself is still to be shown: a piece, once a visit; an empty jar, each time. */
  get untold() {
    return this.lost ? !this.cameo.told : once(SEEN.present);
  }

  attach(slot) {
    if (!slot.controller?.setHands) return;
    this.slot = slot;
    this.home = null;
    slot.controller.setHands({ take: (on) => this.asked(on), step: (dt) => this.step(dt), has: () => this.has() });
  }

  // ------------------------------------------------------------ the glass
  /** Asked to take it off, or to put it back. Yes, if he's there to. */
  asked(on) {
    if (this.away || !this.frame || this.alpha < 0.5) return false;
    if (on ? !this.has_('lift') : !this.holds && !this.want) return false;
    this.want = on;
    const s = this.script;
    const f = this.frame;
    if (s?.what === 'show' && on) {
      // He's wanted: he goes back to where he stood, the shorter way, and comes.
      if (f.set === this.shows) this.now({ what: 'coming', f: this.nearest(f) });
    } else if (f.set !== 'lift') return true;
    else if (s?.what === 'off' && !on) {
      // Not touched yet: never mind, then. Else it is set down first, and goes up again from there.
      if (f.i < this.lift.moves[0]) this.now({ what: 'never mind', f: quicker(this.run('lift', f.i, 0).slice(1)) });
      else if (f.i > this.lift.at.down) this.now({ ...s, f: quicker(this.run('lift', f.i, this.lift.at.take).slice(1)) });
    } else if (s?.what === 'back' && on && f.i > this.lift.moves[1]) this.now({ ...s, f: quicker(this.run('lift', f.i, this.lift.n - 1).slice(1)) });
    return true;
  }

  now(script) {
    this.script = script;
    this.i = 0;
  }

  decide() {
    const { at, n } = this.lift;
    if (this.want && !this.holds) return { what: 'off', f: this.run('lift', 1, at.take), end: () => this.hold(true) };
    if (!this.want && this.holds) return { what: 'back', f: this.run('lift', at.take + 1, n - 1), end: () => this.hold(false) };
    if (!this.holds && this.due()) {
      if (this.lost) this.cameo.told = true;
      else did(SEEN.present);
      return { what: 'show', own: true, f: this.run(this.shows, 1, this.M.sets[this.shows].n - 1), end: this.wanted };
    }
    return null;
  }

  hold(yes) {
    this.holds = yes;
    this.loop = yes ? 'holds' : 'stands';
    this.idle = 0;
  }

  due() {
    return this.shown > SOON && !this.want && this.alpha > 0.98 && !this.still && (this.slot ? !this.slot.controller.lifted : this.shown > 3.5) && this.has_(this.shows) && this.untold;
  }

  /** Which frame of 'lift' the glass is as in. */
  get at() {
    return this.frame?.set === 'lift' ? this.frame.i : this.holds ? this.lift.at.take : 0;
  }

  /** Where he has it (piece.js setHands). */
  has() {
    const i = this.at;
    const { moves: [m0, m1], clear: [c0, c1], glass } = this.lift;
    const off = i >= m0 && i <= m1;
    const q = glass[i];
    return {
      m: [q[0], q[1], q[2], 0, q[3], q[4], q[5], 0, q[6], q[7], q[8], 0, q[9], q[10], q[11], 1],
      x: i <= c0 ? clamp((i - m0) / (c0 - m0), 0, 1) : i < c1 ? 1 : clamp((m1 - i) / (m1 - c1), 0, 1),
      // (Gone while it goes straight up, before he tips it: of what a tipped glass bends, the frame holds only scraps.)
      bend: i <= c0 ? 1 - smooth(m0, m0 + CLEARS, i) : i < c1 ? 0 : smooth(m1 - CLEARS, m1, i),
      own: true, // (its light is always its own: his pictures have none of it)
      wall: true, // (nor any of the glass: it goes on mirroring the room once it bends nothing any more)
      alpha: off || this.holds ? this.alpha : 1, // (off its base it comes and goes with him)
      done: !this.want && !off && !this.holds,
    };
  }

  // ------------------------------------------------------------- each frame
  step(real) {
    const dt = this.even(real);
    this.t += dt;
    const rig = this.slot?.rig;
    // He's in the picture while it is of the two of them.
    let seen = 1;
    if (rig) {
      const busy = this.script && (this.script.what === 'off' ? this.at < this.lift.at.down : this.script.what === 'back' && this.at <= this.lift.moves[1]);
      rig.setHeld(!!busy);
      const off = Math.max(Math.abs(1 - rig.zoom.x), 0.6 * Math.hypot(...rig.focus.map((s, i) => s.x - rig.home.target.getComponent(i))));
      seen = busy && !this.away ? 1 : (1 - smooth(0.03, 0.2, off)) * (1 - smooth(0.04, 0.11, Math.abs(rig.pitch.x)));
    }
    // (Full screen is of the jar alone.)
    if (rig && document.fullscreenElement) seen = 0;
    if (seen === 0 && !this.away) {
      this.away = true;
      this.script = null;
      rig.setHeld(false);
      this.slot.controller.handOver(false);
    }
    if (this.away) {
      const c = this.slot.controller;
      if (!seen || !c.settled) {
        this.alpha = 0;
        this.draw();
        return;
      }
      // Back in the picture: as the glass is now.
      const off = c.lifted && this.has_('lift');
      this.want = off;
      this.hold(off);
      this.frame = null;
      this.away = false;
      if (off) c.handOver(true);
    }
    this.advance(dt);
    if (this.frame) this.shown += dt;
    this.alpha = seen * smooth(0, 0.55, this.shown);
    if (rig) this.follow(rig);
    this.draw();
  }

  /** The view moves in: he stays where he stands beside the jar. */
  follow(rig) {
    const { w, h } = this.slot.css;
    if (!w) return;
    const P = rig.camera.position.constructor;
    const on = (cam) => this.M.foot.map((p) => {
      const v = new P(...p).project(cam);
      return [((v.x + 1) / 2) * w, ((1 - v.y) / 2) * h];
    });
    if (this.home?.w !== w || this.home?.h !== h) {
      const cam = rig.camera.clone();
      cam.position.copy(rig.home.target).addScaledVector(rig.dir, rig.home.distance);
      cam.lookAt(rig.home.target);
      cam.updateMatrixWorld(true);
      this.home = { w, h, p: on(cam) };
    }
    rig.camera.updateMatrixWorld();
    const [a, b] = on(rig.camera);
    const [a0, b0] = this.home.p;
    const s = Math.hypot(b[0] - a[0], b[1] - a[1]) / Math.hypot(b0[0] - a0[0], b0[1] - a0[1]);
    const box = this.view.box;
    const x = a[0] - s * a0[0] + (s - 1) * box[0] * w;
    const y = a[1] - s * a0[1] + (s - 1) * box[1] * h;
    const move = Math.abs(x) + Math.abs(y) + 400 * Math.abs(s - 1) < 0.12 ? '' : `translate(${x.toFixed(2)}px, ${y.toFixed(2)}px) scale(${s.toFixed(5)})`;
    for (const { root } of this.layers) root.style.transform = move;
  }

  ahead() {
    // The first frames of what he may be asked for next: he sets off at once.
    const s = this.script;
    if (s && this.i < s.f.length - 14) return [];
    const { take } = this.lift.at;
    const first = (s ? s.what === 'off' : this.holds) ? this.run('lift', take + 1, take + 6) : this.run('lift', 1, 6);
    if (!s && this.untold) first.push(...this.run(this.shows, 1, 6));
    return first.map((f) => f.n);
  }

  leave() {
    cancelAnimationFrame(this.raf);
    this.io.disconnect();
    if (this.slot?.live) {
      this.slot.rig.setHeld(false);
      this.slot.controller.setHands(null);
    }
    this.slot = null;
    super.leave();
  }
}

// ------------------------------------------------------- at the page's end
class ByTheArrow extends HimClips {
  constructor(card) {
    super(got, 'arrow');
    Object.assign(this, { card, loop: once(SEEN.next) ? 'waits' : 'aside', shown: 0, full: 0 });
    const { root } = this.all;
    [root.style.width, root.style.height] = this.view.box.slice(2).map((v) => `${v}px`);
    card.append(root);
    this.place();
    this.kit.here.add(this);
    this.io = new IntersectionObserver(([e]) => {
      this.full = e.isIntersecting ? e.intersectionRatio : 0;
      if (this.full) this.come();
      if (this.full && this.fits) this.play();
      else this.stop();
    }, { threshold: [0, 0.2, 0.6, 0.95, 1], rootMargin: '0px' });
    this.io.observe(card);
    this.nearby = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return;
      this.nearby.disconnect();
      this.come();
    }, { rootMargin: '100% 0px' });
    this.nearby.observe(card);
  }

  come() {
    if (this.near_) return;
    this.near_ = true;
    this.frames.fetch('next').catch((x) => console.warn('[case-him]', x));
  }

  /** In front of the card, the arrow at his side, if the title leaves him the room. */
  place() {
    this.card.classList.add('has-him'); // (the arrow leaves him his place at the card's end)
    const r = this.card.getBoundingClientRect();
    const arrow = this.card.querySelector('.btn-icon').getBoundingClientRect();
    const title = document.createRange();
    title.selectNodeContents(this.card.querySelector('.pd-next-title'));
    const { box } = this.view;
    const { root } = this.all;
    const x = arrow.left + arrow.width / 2 + box[0];
    this.fits = title.getBoundingClientRect().right + 20 < x;
    root.style.left = `${x - r.left - this.card.clientLeft}px`;
    root.style.top = `${arrow.top + arrow.height / 2 - r.top - this.card.clientTop + box[1]}px`;
    this.card.style.setProperty('--feet', `${arrow.top + arrow.height / 2 - r.top + box[1] + box[3] - (this.view.down || 0) - 20}px`);
    this.card.style.setProperty('--arrow', `${arrow.left + arrow.width / 2 - r.left}px`);
    root.style.display = this.fits ? '' : 'none';
    this.card.classList.toggle('has-him', this.fits);
  }

  decide() {
    if (this.shown < SETTLE || this.full < 0.95 || !once(SEEN.next) || !this.frames.got.has('next')) return null;
    did(SEEN.next);
    return { what: 'next', f: this.run('next', 1, this.M.sets.next.n - 1), end: () => (this.loop = 'aside') };
  }

  ahead() {
    if (this.script) return this.i > this.script.f.length - 14 ? this.run('aside', 0, 5).map((f) => f.n) : [];
    return once(SEEN.next) ? this.run('next', 1, 6).map((f) => f.n) : [];
  }

  step(real) {
    const dt = this.even(real);
    this.advance(dt);
    if (this.frame) this.shown += dt;
    this.alpha = smooth(0, 0.5, this.shown);
    this.draw();
  }

  play() {
    if (this.raf || this.manual) return;
    let last = performance.now();
    const tick = (now) => {
      this.raf = requestAnimationFrame(tick);
      const dt = (now - last) / 1000;
      last = now;
      if (dt > 0) this.step(dt);
    };
    this.raf = requestAnimationFrame(tick);
  }

  stop() {
    cancelAnimationFrame(this.raf);
    this.raf = 0;
    this.wants = [];
    askAll(this.kit);
  }

  leave() {
    this.stop();
    this.io.disconnect();
    this.nearby.disconnect();
    this.card.classList.remove('has-him');
    super.leave();
  }
}

// ------------------------------------------------------------- on the page
/**
 * Him on one case study's page (its markup is in place), or null where he
 * isn't wanted or there's nothing to show. `jar`: it has a live jar to stand by;
 * `lost`: there's nothing in it.
 */
export function caseCameo(el, { jar, lost = false }) {
  return got && caseCameoWanted() ? new CaseCameo(el, jar, lost) : null;
}

class CaseCameo {
  constructor(el, jar, lost) {
    this.el = el;
    this.lost = lost;
    this.told = false;
    this.name = el.querySelector('.cr-name');
    this.figure = jar && this.name ? el.querySelector('.pd-piece') : null;
    this.card = el.querySelector('.pd-next');
    this.held = false;
    this.off = new AbortController();
    const again = () => this.set();
    addEventListener('resize', again, { signal: this.off.signal });
    document.addEventListener('fullscreenchange', () => this.view(), { signal: this.off.signal });
    this.unsubscribe = onMotionChange(again);
    document.fonts?.ready.then(() => !this.off.signal.aborted && this.set());
    this.set();
  }

  /** The jar stands in a room of the page's. */
  get clear() {
    return !!this.by;
  }

  /** How far out of the jar's box the glass goes that he sets down beside him, and a nearer view of the model (parts of it). */
  get reach() {
    return this.by && !this.by.lost ? { left: 0.45, top: 0.25 } : null;
  }

  /** Whether the jar is seen from further off, for him. */
  get pull() {
    return this.by && !document.fullscreenElement ? PULL : 1;
  }

  set() {
    const wanted = caseCameoWanted();
    const fits = wanted && this.figure && this.fit();
    const alone = wanted && this.name && !this.figure && this.wide();
    if (fits && !this.by) {
      this.by = new ByTheJar(this.figure, this);
      this.by.still = this.held;
      if (this.slot) this.attach(this.slot);
    } else if (!fits && this.by) {
      const { by } = this;
      this.by = null;
      this.view();
      by.leave();
    }
    if (!fits && !alone) this.unset();
    this.el.classList.toggle('has-room', !!(fits || alone));
    this.el.classList.toggle('is-wide', !!alone);
    if (wanted && this.card && !this.end) this.end = new ByTheArrow(this.card);
    else if (!wanted && this.end) this.end = this.end.leave();
    this.end?.place();
    window.__cameos = { ...window.__cameos, caseJar: this.by, caseNext: this.end, case: this };
  }

  /** No room for him (any more): the page's own layout, with nothing of this one's left on it. */
  unset() {
    const drop = (node, ...names) => names.forEach((k) => node?.style.removeProperty(k));
    drop(this.figure, 'width', 'left', 'top', '--cr-foot');
    drop(this.name, 'font-size', 'top');
    drop(this.el.querySelector('.pd-head'), '--cr-words', '--cr-column', '--cr-height');
  }

  /** The jar in the polished floor: its own still, upside down under it. */
  mirror() {
    const still = this.figure.querySelector('.media-piece > img');
    const src = still?.currentSrc || still?.src;
    if (!src || this.el.querySelector('.cr-mirror')) return;
    const img = Object.assign(new Image(), { className: 'cr-mirror', alt: '', src });
    img.setAttribute('aria-hidden', 'true');
    this.el.querySelector('.cr-room')?.after(img);
  }

  /**
   * Where all of it stands: he and the jar on the floor, as large as the window
   * lets them be, and the name behind them, as large as he leaves it room to be.
   */
  fit() {
    const { figure, el, lost } = this;
    const { views, body, floor } = got.M;
    const { reach } = views[jarView(lost)];
    el.classList.add('has-room');
    const vw = document.documentElement.clientWidth;
    const vh = innerHeight;
    const head = figure.closest('.pd-head');
    const page = el.getBoundingClientRect().top;
    const top = head.getBoundingClientRect().top - page;
    const { left: L, right: R } = head.getBoundingClientRect();
    const nav = document.querySelector('.nav-island')?.getBoundingClientRect().bottom ?? 62;
    // He: his hair under the header, his shoes with the picture's buttons and the explorer's edge still in the window.
    const tall = floor - body[0][0]; // (in parts of the jar's box, as all of these)
    const under = lost ? 96 : 215;
    // (On a wide window he and the jar move out into the free part of it; the words keep a column to be read in.)
    const out = 0.55 * Math.max(0, vw - R - 130);
    // (Round the empty jar he goes to its other side as well: to the right, that is how far.)
    const far = lost ? views.lost.box[0] + views.lost.box[2] - 0.5 : 0;
    const P = Math.min(Math.max(Math.min((vh - under - nav - 48) / tall, 0.36 * vw), Math.min((vh - 96 - nav - 20) / tall, 430)), (R - L + out - 28 - 440) / (0.4 - reach), far ? (vw - 8 - L - 28 - 400) / (far - reach) : Infinity);
    if (!(P >= LEAST)) return false;
    const hair = Math.max(nav + 20, Math.min(nav + 48, vh - under - tall * P));
    const feet = hair + tall * P;
    // The jar's middle: a hand's breadth inside the page's edge on the right.
    const mid = Math.min(R - 0.4 * P + out, vw - 0.52 * P, far ? vw - 8 - far * P : Infinity);
    const box = [mid - P / 2, feet - floor * P];
    const x = (v) => box[0] + v * P;
    const y = (v) => box[1] + v * P;

    // The name: how far he covers it, line by line, says how large it can be.
    const lines = [...this.name.children];
    const wide = lines.map((l) => [...l.children].map((q) => ((q.style.position = 'absolute'), q.getBoundingClientRect().width / parseFloat(getComputedStyle(q).fontSize))));
    const right = Math.min(vw - 0.08 * P, R + 0.14 * P + out);
    const cover = (y0, y1) => body.filter(([v]) => y(v) >= y0 && y(v) <= y1).reduce(([a, b], [, l, r]) => [Math.min(a, x(l)), Math.max(b, x(r))], [1e9, -1e9]);
    const start = hair + 0.105 * P;
    const [CAP, NEXT] = [0.79, 0.88]; // em: a capital, a line
    let em = (lines.length > 1 ? 0.33 : 0.56) * P;
    let gaps = [];
    let over = 0; // what he may hide of a letter
    for (let n = 0; n < 40; n++) {
      over = Math.min(0.055 * P, 0.15 * em);
      gaps = lines.map((_, i) => cover(start + i * NEXT * em, start + (i * NEXT + CAP) * em));
      const fits = wide.every(([a, b], i) => (b == null ? L + a * em <= gaps[i][0] + 0.2 * over : a * em <= gaps[i][0] + over - L && b * em <= right - gaps[i][1] + over));
      if (fits) break;
      em *= 0.975;
    }
    this.name.style.cssText = `font-size:${em.toFixed(2)}px;top:${start.toFixed(1)}px`;
    // (Its lines begin together.)
    const begin = Math.max(L, Math.min(...wide.map(([a, b], i) => (b == null ? gaps[i][0] + 0.2 * over - a * em : gaps[i][0] + over - a * em))));
    lines.forEach((l, i) => {
      const [a, b] = l.children;
      const [w] = wide[i];
      l.style.top = `${i * NEXT * em}px`;
      a.style.left = `${b ? Math.max(L, gaps[i][0] + over - w * em) : begin}px`;
      if (b) b.style.left = `${gaps[i][1] - over}px`;
    });
    const end = start + ((lines.length - 1) * NEXT + CAP) * em;

    const put = (node, o) => Object.entries(o).forEach(([k, v]) => node.style.setProperty(k, typeof v === 'number' ? `${v.toFixed(2)}px` : v));
    put(el, { '--cr-p': P, '--cr-feet': feet, '--cr-him': x(views.jar.stands), '--cr-mid': mid, '--cr-floor': feet + 92, '--cr-box-x': box[0], '--cr-box-y': box[1] });
    this.mirror();
    put(head, { '--cr-words': end + 0.066 * P - top, '--cr-column': Math.min(mid + reach * P - 28 - L, 620), '--cr-height': feet + (lost ? 88 : 96) - top });
    put(figure, { width: P, left: box[0] - L, top: box[1] - top, '--cr-foot': floor * P });
    return true;
  }

  /** A wide model's: the name from side to side, the words on the hall's floor under it, and then the model. */
  wide() {
    const { el, name } = this;
    el.classList.add('has-room', 'is-wide');
    const head = el.querySelector('.pd-head');
    const page = el.getBoundingClientRect().top;
    const { left: L, right: R, top } = head.getBoundingClientRect();
    const part = name.querySelector('.cr-part');
    const start = Math.max((document.querySelector('.nav-island')?.getBoundingClientRect().bottom ?? 62) + 108, top - page + 26);
    const em = Math.min((el.querySelector('.pd-hero-media').getBoundingClientRect().right - L) / (part.getBoundingClientRect().width / parseFloat(getComputedStyle(part).fontSize)), 0.27 * innerHeight);
    name.style.cssText = `font-size:${em.toFixed(2)}px;top:${start.toFixed(1)}px`;
    part.style.left = `${L}px`;
    head.style.setProperty('--cr-words', `${start + 0.79 * em + 34 - (top - page)}px`);
    const low = head.getBoundingClientRect().bottom - page;
    const [vw, mid] = [document.documentElement.clientWidth, (L + R) / 2];
    const P = Math.max(0.66 * low, (vw - mid) / 1.88, mid / 3.08); // (the hall's picture goes that far to either side)
    for (const [k, v] of Object.entries({ '--cr-p': P, '--cr-feet': low - 20, '--cr-him': mid, '--cr-mid': mid, '--cr-box-y': low - 20 - got.M.floor * P, '--cr-floor': low + 70 })) el.style.setProperty(k, `${v.toFixed(1)}px`);
    return true;
  }

  /** The jar's camera, as far off as it should be. */
  view() {
    const { slot } = this;
    if (slot?.live) slot.rig.setPull(this.pull);
  }

  attach(slot) {
    this.slot = slot;
    this.view();
    this.by?.attach(slot);
  }

  /** Pause: he stands still too. */
  hold(on) {
    this.held = on;
    if (this.by) this.by.still = on;
  }

  /** The jar is still on its way to its place: he's there when it is. */
  late(s) {
    if (this.by) this.by.shown = -s;
  }

  destroy() {
    this.off.abort();
    this.unsubscribe();
    this.by?.leave();
    this.end?.leave();
    this.by = this.end = this.slot = null;
    this.el.classList.remove('has-room', 'is-wide');
  }
}
