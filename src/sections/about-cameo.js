/**
 * About: he sets "system," straight.
 *
 * The headline says he builds the whole system. Its word "system," slips off
 * its line and hangs on one nail; he sizes it up, lifts it level, dusts off
 * his hands and leans on it.
 *
 * ── How he is drawn ─────────────────────────────────────────────────────
 * The word is the page's own text, at all times. Each frame of him was
 * rendered twice (scripts/blender/hero/build_hero.py front_pass): all of him,
 * which goes under the headline, and what of him is nearer than the letters,
 * with his shadow on them, which goes over it. So his fingers close round
 * live text. Both are packed in one picture (scripts/encode_cameo_about.py),
 * and the word is turned as that picture is drawn (onFrame): the three never
 * come apart.
 * He is placed in em from the word's origin (style.css .ab-head: --word-x,
 * --word-y), so nothing is measured and he stays on the word at any width.
 *
 * ── What he does ────────────────────────────────────────────────────────
 * Short moves on two shared poses (scripts/blender/hero/anim/solve_about_idle.py),
 * chained by the player (src/character/clip-player.js `bouts`):
 *   before   think  a hand on his chin, reading along the word, a look at you
 *            tilt   his head over one way, then the other
 *   after    easy   his weight on the word, a foot tapping
 *            pat    he pats the "m" twice: that's holding
 *            check  one eye shut along the line, pleased
 *            cards  over at the four proofs and back to you
 * The act goes from the one pose to the other, once a visit: by itself when
 * he has been in view a moment, inside the visit's limits (brain.js
 * `delight`), or when he or the word is clicked. After it a click gets a pat,
 * and a proof looked at gets his look.
 *
 * ── Where he only leans ─────────────────────────────────────────────────
 * Phones, touch, reduced motion: the word starts straight and he leans on
 * it, one still. Motion off: he isn't here. The word is never crooked unless
 * he is there to straighten it.
 */
import { asset } from '../core/asset.js';
import { isCoarsePointer } from '../core/device.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { brain } from '../character/brain.js';
import { addSpot } from '../character/spots.js';
import { ClipPlayer } from '../character/clip-player.js';

const BASE = '/about-cameo/';
const WIDE = '(min-width: 900px)';
const ACT = 'about-act';

// Seconds before a move may come again by itself.
const REST = { tilt: 8, pat: 24, check: 26, cards: 20 };
const SLIP = 450; // ms after he is there that the word slips
const LOOK = 2600; // and then he sizes it up at least this long before the act
const ASK = 500; // how often he asks whether he may start

// The word swinging down on its nail: from rest, past it once, and still.
const SWING = { s: 1.5, damp: 4.2, turn: 2 * Math.PI * 1.35 };

export function initAboutCameo() {
  const head = document.querySelector('.ab-head');
  if (head) new AboutCameo(head).start();
}

class AboutCameo {
  constructor(head) {
    this.head = head;
    this.title = head.querySelector('.section-title');
    this.mq = matchMedia(WIDE);
    this.did = {}; // when each move was last done (s)
  }

  /** 'live', 'still' or null (he isn't here). */
  get mode() {
    const level = motionLevel();
    if (level === 'off') return null;
    return level === 'full' && this.mq.matches && !isCoarsePointer() ? 'live' : 'still';
  }

  start() {
    const change = () => this.mode !== this.is && this.set();
    this.mq.addEventListener('change', change);
    onMotionChange(change);
    // Nothing is fetched for a visitor who never gets this far.
    const io = new IntersectionObserver(
      ([e]) => {
        if (!e.isIntersecting) return;
        io.disconnect();
        this.near = true;
        this.set();
      },
      { rootMargin: '150% 0px' },
    );
    io.observe(this.head);
    this.head.addEventListener('click', (e) => e.target.closest('.ab-word') && this.ask());
    document.querySelector('#proof-grid')?.addEventListener('pointerover', (e) => {
      if (e.pointerType === 'mouse' && e.target.closest('.proof')) this.react('cards');
    });
    addSpot('about', { frame: 'a minute', spot: () => this.spot(), hit: (x, y) => this.hit(x, y) });
  }

  /** Take his place in the mode the page is in now, from the start. */
  async set() {
    if (!this.near) return;
    this.leave();
    const mode = (this.is = this.mode);
    if (!mode) return;
    try {
      this.M ||= await fetch(asset(`${BASE}manifest.json`)).then((r) => {
        if (!r.ok) throw new Error(`manifest: ${r.status}`);
        return r.json();
      });
      if (this.is !== mode || this.player) return; // changed meanwhile
      this.build(mode);
      const { player } = this;
      await Promise.all([player.poster(), this.risen()]);
      if (this.player !== player) return;
      this.head.classList.add('has-him');
      this.head.classList.toggle('is-live', mode === 'live');
      if (mode === 'live') this.arrive();
    } catch (err) {
      console.warn('[about-cameo]', err);
      this.leave();
    }
  }

  build(mode) {
    const { M } = this;
    const layer = (over, box, w, h) => {
      const el = document.createElement('div');
      el.className = `ab-fig${over ? ' is-over' : ''}`;
      el.setAttribute('aria-hidden', 'true');
      place(el, box);
      const canvas = el.appendChild(document.createElement('canvas'));
      canvas.width = w;
      canvas.height = h;
      this.head.append(el);
      return { el, canvas };
    };
    const under = layer(false, M.box, ...M.size);
    const over = layer(true, M.over.box, M.over.at[2], M.over.at[3]);
    this.figs = [under.el, over.el];

    // Done already this visit (a reload): he is leaning on it.
    this.done = mode === 'still' || !brain.mayDelight(ACT, { asked: true });
    const first = this.done ? 'easy' : 'think';
    const order = this.done ? ['easy', 'pat', 'cards', 'check'] : ['think', 'act', 'easy', 'tilt', 'pat', 'cards', 'check'];
    this.player = new ClipPlayer({
      base: BASE,
      canvas: under.canvas,
      over: { canvas: over.canvas, at: M.over.at },
      fps: M.fps,
      clips: { ...Object.fromEntries(Object.entries(M.bouts).map(([b, { n }]) => [b, { n }])), act: { n: M.act.n } },
      fetch: mode === 'live' ? order.map((c) => [c, 0]) : [],
      pin: mode === 'live' && !this.done ? [['act', 0, 8]] : [],
      onEvent: (name, clip) => clip === 'act' && name === 'end' && this.ended(),
      onFrame: (clip, k) => clip === 'act' && this.tilt(M.act.word[k]),
    });
    if (import.meta.env.DEV) (window.__cameos ||= {}).about = this.player;
    this.player.hold = mode === 'still';
    this.player.bouts(first, {
      pick: (b) => this.pick(b),
      entry: Object.fromEntries(Object.entries(M.bouts).map(([b, { entry }]) => [b, entry])),
    });
    this.player.watch(this.head);
    if (mode === 'live') this.him = this.button();
  }

  // The headline has come up (core/motion.js): until then its lines are masked.
  risen() {
    if (motionLevel() !== 'full' || this.title.classList.contains('is-risen')) return Promise.resolve();
    return new Promise((r) => this.title.addEventListener('risen', r, { once: true }));
  }

  // ------------------------------------------------------- the word
  /** Degrees clockwise on its nail. At 0 it has no transform: it is set like the rest. */
  tilt(deg) {
    this.deg = deg;
    this.head.classList.toggle('is-tilted', deg !== 0);
    this.head.style.setProperty('--tilt', `${deg}deg`);
  }

  // It slips off its line as he looks at it.
  slip() {
    const to = this.M.act.word[0];
    const t0 = performance.now();
    const { s, damp, turn } = SWING;
    const step = (now) => {
      const t = Math.max(0, now - t0) / 1000;
      const on = t < s;
      this.tilt(on ? to * (1 - Math.exp(-damp * t) * (Math.cos(turn * t) + (damp / turn) * Math.sin(turn * t))) : to);
      this.swing = on ? requestAnimationFrame(step) : 0;
      if (!on) this.hung = true;
    };
    this.swing = requestAnimationFrame(step);
  }

  // ------------------------------------------------------- the act
  arrive() {
    if (this.done) return;
    let looked = 0;
    this.timer = setInterval(() => {
      if (!this.inSight || this.player.off) return;
      looked += ASK;
      if (!this.hung) {
        if (looked > SLIP && !this.swing) this.slip();
        return;
      }
      if (looked >= SLIP + LOOK && this.ready && brain.delight(ACT)) this.act();
    }, ASK);
  }

  get ready() {
    return this.hung && !this.acting && !this.done && this.player.loaded('act');
  }

  /** Him and the word, on the screen. */
  get inSight() {
    const r = this.figs[0].getBoundingClientRect();
    return !document.hidden && r.top >= -0.1 * r.height && r.top + r.height * 0.85 <= innerHeight;
  }

  // Clicked, he or the word: the act if it is still to come, then a pat.
  ask() {
    if (this.is !== 'live' || !this.him || this.acting) return;
    if (this.done) return this.react('pat', 2);
    if (!this.ready) return;
    brain.delight(ACT, { asked: true });
    this.act();
  }

  act() {
    this.acting = true;
    clearInterval(this.timer);
    this.him.setAttribute('aria-disabled', 'true');
    this.player.swap('act', { then: { clip: 'easy', k: 0 } });
  }

  ended() {
    this.acting = false;
    this.done = true;
    this.tilt(0);
    this.did.pat = this.did.check = now();
    this.him?.removeAttribute('aria-disabled');
    this.him?.setAttribute('aria-label', 'Watch him pat the headline');
  }

  // ------------------------------------------------------- what he does next
  can(b, rest = REST[b]) {
    return now() - (this.did[b] ?? -Infinity) > rest;
  }

  take(b) {
    this.did[b] = now();
    return b;
  }

  // Asked by the player about a second before the move that's on ends.
  pick(b) {
    if (!this.done && !this.acting) return b === 'think' && this.can('tilt') ? this.take('tilt') : 'think';
    if (b !== 'easy') return 'easy'; // a quiet one between any two
    const next = ['check', 'cards', 'pat'].filter((m) => this.can(m));
    return next.length ? this.take(next[Math.floor(Math.random() * next.length)]) : 'easy';
  }

  // The visitor did something he answers with a move of his own.
  react(b, rest) {
    if (this.is !== 'live' || !this.player || !this.done || this.acting || !this.can(b, rest)) return;
    if (this.player.loaded(b)) this.player.swap(this.take(b));
  }

  // --------------------------------------------------- for what he says
  /** Above his head, while he only idles. */
  spot() {
    if (!this.him || this.acting || !this.head.classList.contains('has-him')) return null;
    const b = this.him.getBoundingClientRect();
    if (b.bottom < 0 || b.top > innerHeight) return null;
    const h = this.head.getBoundingClientRect();
    return { host: this.head, x: b.left - h.left + 0.5 * b.width, y: b.top - h.top, side: 'above' };
  }

  hit(x, y) {
    const b = this.him?.getBoundingClientRect();
    return !!b && x >= b.left && x <= b.right && y >= b.top && y <= b.bottom;
  }

  // The button over him: beside the word, so that stays text to select.
  button() {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'ab-him';
    b.setAttribute('aria-label', this.done ? 'Watch him pat the headline' : 'Watch him set the headline straight');
    const [x, y, w, h] = this.M.box;
    const left = 3.05; // em: past the comma
    place(b, [left, y + h * 0.04, x + w - left - 0.35, h * 0.92]);
    b.addEventListener('click', () => this.ask());
    this.head.append(b);
    return b;
  }

  // Off the page: another mode, motion off, or he failed to load.
  leave() {
    clearInterval(this.timer);
    cancelAnimationFrame(this.swing);
    this.swing = 0;
    this.hung = this.acting = false;
    this.tilt(0);
    this.head.classList.remove('has-him', 'is-live');
    this.player?.destroy();
    this.player = null;
    this.figs?.forEach((el) => el.remove());
    this.him?.remove();
    this.him = null;
  }
}

/** A box in em from the word's origin. */
const place = (el, [x, y, w, h]) => {
  el.style.left = `calc(var(--word-x) + ${x}em)`;
  el.style.top = `calc(var(--word-y) + ${y}em)`;
  el.style.width = `${w}em`;
  el.style.height = `${h}em`;
};

const now = () => performance.now() / 1000;
