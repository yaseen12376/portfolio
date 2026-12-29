/**
 * Work: he stands over a model like the architect over his, a hand on its roof,
 * and watches it run. Three models have him (work-stands.js), each in a pose and
 * with an act of its own; what follows is told of the first, the Retail store.
 *
 * ── How he is drawn ─────────────────────────────────────────────────────
 * Pre-rendered on a transparent film from the diorama's own view
 * (scripts/blender/character/anim/acts/work.py), the store standing in the render
 * as a shadow catcher: what the building hides of him is already cut away,
 * and his shadow on its roof is in the picture. He, the store and the hall
 * have one camera (scenes/retail-stand.json), and it stays where it is. The
 * chapters still play their overlays; the close-ups and turning it by hand are
 * in the case study.
 *
 * ── What he does ────────────────────────────────────────────────────────
 * Three moves that all start and end on one frame, chained by the shared
 * player (src/character/clip-player.js `bouts`), so the idle never comes round
 * as a loop:
 *   floor   his eyes hop between the shoppers; what he does between the rest
 *   door    he follows someone in over the counting line: "Line counting"
 *   you     he glances up at you: a while after the store appears, now and
 *           then after that, and when the pointer comes to him
 * A chapter's own move cuts in as the store turns to it; the others only
 * where they fit before the next one.
 *
 * ── The act: counted by his own system ──────────────────────────────────
 * He puts one fingertip over the counting line, is counted, and moves it to
 * and fro to fool it. A line with no hysteresis counts it again and again; the
 * store's counts it once. Once a visit by itself, when the store turns to
 * "Line counting": he waits for a shopper to cross, so what he notices has
 * just happened. Any time he is clicked (a real button over him).
 * The frames his finger crosses on are in the manifest (`events`); each is
 * passed to the store as it plays (scenes/retail-giant.js), which does the
 * counting and shows it. The tour waits until he is done.
 *
 * Desktop only. Until the diorama is live he stands over its still picture,
 * which was taken from the same view (only where it will come by itself), and
 * looks at it and at you; what he does with it waits for the live one.
 * Reduced motion: he stands there without moving, and the act is told in five
 * stills. Motion off: he isn't here, and the diorama isn't either.
 */
import { isCoarsePointer } from '../core/device.js';
import { NEAR, ahead } from '../core/line.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { brain } from '../character/brain.js';
import { addSpot } from '../character/spots.js';
import { ClipPlayer } from '../character/clip-player.js';
import { manifest } from '../character/frames.js';
import { STAND } from './work-stands.js';

// Seconds before a move may come again by itself.
const REST = { you: 20, door: 16 };
const GREET = 5; // the first glance up: not before he has been here this long
const SPILL = 1.1; // a move may run this far into the next chapter
const CROSS = 6; // the act waits this long for a shopper to cross the line, then starts anyway
const ASKED = 2; // (and this long when the visitor pressed the plate: something has to come of it)
const SETTLED = 2500; // ms he has stood there before he takes up a chapter that was on when he came
const STILL = 1500; // ms each still of the act is held (reduced motion)

/**
 * @param on  its stand (work-stands.js)
 * @param soon  the live model comes by itself: until then he stands over its picture
 * @returns {{ live(slot), pause(on), destroy() } | null}
 */
export function initWorkCameo(stage, media, on, { soon = false } = {}) {
  if (isCoarsePointer() || motionLevel() === 'off') return null;
  const cameo = new WorkCameo(stage, media, on, soon);
  cameo.ready = cameo.load().catch((err) => {
    console.warn('[work-cameo]', err);
    cameo.destroy();
  });
  return cameo;
}

class WorkCameo {
  constructor(stage, media, on, soon) {
    this.stage = stage;
    this.media = media;
    this.on = on;
    this.soon = soon;
    this.delight = `${on.name}-act`;
    this.abort = new AbortController();
    this.mq = STAND;
    this.did = {}; // when each move was last done (s)
  }

  async load() {
    const M = await manifest(this.on.him);
    if (this.abort.signal.aborted) return;
    this.M = M;
    this.fig = document.createElement('div');
    this.fig.className = 'wk-fig';
    this.fig.setAttribute('aria-hidden', 'true');
    // His box on the diorama's own, in fractions of it: it scales with it.
    // The act's is bigger (he reaches over the store): the canvas holds both.
    const parts = [M, M.act].filter(Boolean);
    const side = [M.size[0] / M.box[2], M.size[1] / M.box[3]]; // the diorama's box, in the frames' pixels
    const low = (i) => Math.min(...parts.map((p) => p.box[i]));
    const high = (i) => Math.max(...parts.map((p) => p.box[i] + p.box[i + 2]));
    const box = [low(0), low(1), high(0) - low(0), high(1) - low(1)];
    const at = (p) => [Math.round((p.box[0] - box[0]) * side[0]), Math.round((p.box[1] - box[1]) * side[1])];
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(box[2] * side[0]);
    canvas.height = Math.round(box[3] * side[1]);
    this.fig.append(canvas);
    place(this.fig, box);
    // Inside the diorama's box, between its picture and its labels (a label
    // beside the building is read over his leg). He rises above the box, so
    // it stops clipping while he is here (style.css).
    this.media.append(this.fig);

    const clips = Object.fromEntries(Object.entries(M.bouts).map(([b, { n }]) => [b, { n, at: at(M) }]));
    if (M.act) clips.act = { n: M.act.n, at: at(M.act), events: M.act.events };
    this.him = M.act ? this.button(M.box) : null;
    this.player = new ClipPlayer({
      base: this.on.him,
      canvas,
      el: this.stage,
      fps: M.fps,
      clips,
      // in the order he's likely to need them
      fetch: ['floor', 'you', 'door', 'act'].filter((b) => clips[b]).map((b) => [b, 0]),
      pin: M.act ? [['act', 0, 8]] : [],
      onEvent: (name, clip) => {
        if (clip !== 'act') return;
        if (name === 'end') this.ended();
        else this.store?.cue(name === 'cut' ? 'start' : name);
      },
    });
    if (import.meta.env.DEV) (window.__cameos ||= {})[this.on.name] = this.player;
    this.player.bouts('floor', {
      pick: (b) => this.pick(b),
      entry: Object.fromEntries(Object.entries(M.bouts).map(([b, { entry }]) => [b, entry])),
    });
    const sig = { signal: this.abort.signal };
    this.media.parentElement.addEventListener('pointermove', (e) => this.near(e), sig);
    this.mq.addEventListener('change', () => (this.attend(), this.apply()), sig);
    this.offMotion = onMotionChange(() => this.apply());
    this.offSpot = addSpot(this.on.name, { frame: 'fourteen seconds', spot: () => this.spot(), hit: (x, y) => this.hit(x, y) });
    ahead(() => this.player && this.soon && this.mq.matches && Promise.all([this.come(), this.player.part('floor', 0)]));
    this.attend();
  }

  /** His pictures come as the stage comes near, but only where he will be seen: not where the live one waits to be asked for, nor in a window he has no room in. */
  attend() {
    if (this.watching || !this.player || !(this.slot || this.soon) || !this.mq.matches) return;
    this.watching = true;
    this.player.watch(this.stage);
    const io = new IntersectionObserver((es, _, e = es.at(-1)) => {
      if (!e.isIntersecting) return;
      io.disconnect();
      this.come();
    }, { rootMargin: NEAR });
    io.observe(this.stage);
    this.abort.signal.addEventListener('abort', () => io.disconnect());
  }

  /** His first picture, and he is there. */
  come() {
    return (this.there ??= this.player.poster().then(() => this.apply(), (e) => {
      this.there = null;
      console.warn('[work-cameo]', e);
    }));
  }

  /** The store is live (again, after a lost context): he takes his place on it. */
  async live(slot) {
    if (this.slot) this.leave(); // (over its picture he is in his place already)
    this.slot = slot;
    await this.ready;
    if (!this.player || this.slot !== slot || this.abort.signal.aborted) return;
    this.offChapters = slot.chapters?.on((type, data) => {
      if (type === 'chapter') this.chapter(data.id, data.picked);
      // (The plate of his act, lit already, and pressed.)
      if (type === 'again' && data.id === this.on.act) this.asked();
    });
    if (this.store) {
      this.store.attended = true;
      this.store.learn?.(this.M);
    }
    this.offCross = this.store?.onCross(() => this.waiting && this.begin());
    this.attend();
    if (this.mq.matches) await this.come();
    this.apply();
    if (this.stage.classList.contains('has-cameo')) this.takeUp();
  }

  get welcome() {
    return (this.slot ? !!this.slot.rig : this.soon) && this.mq.matches && motionLevel() !== 'off';
  }

  // In his place or not; moving, still or paused.
  apply() {
    const P = this.player;
    if (!P || !(this.slot || this.soon)) return;
    const here = this.welcome;
    if (!here || (this.acting && this.player.hold !== (motionLevel() === 'reduced'))) this.quit();
    this.slot?.rig?.setHeld(here);
    P.hold = motionLevel() === 'reduced';
    P.off = !here || !!this.paused;
    if (P.hold && !this.acting) P.seek('floor', 0);
    if (P.off) P.stop();
    else P.play();
    if (!here) this.shown(false);
    else this.settle();
  }

  /** The view he was drawn for is there: the live one with its camera at home, till then its picture. */
  get set() {
    if (this.slot) return this.slot.live && this.slot.rig.atHome;
    const img = this.media.querySelector('picture > img');
    return !!img?.complete && img.naturalWidth > 0;
  }

  // He comes in once there is what he was drawn over.
  settle() {
    cancelAnimationFrame(this.wait);
    const look = () => {
      if (!this.welcome) return;
      if (!this.set) {
        this.wait = requestAnimationFrame(look);
        return;
      }
      if (!this.stage.classList.contains('has-cameo')) {
        this.since = now();
        this.shown(true);
      }
    };
    look();
  }

  shown(on) {
    this.stage.classList.toggle('has-cameo', on);
    if (this.him) this.him.hidden = !on || !this.store;
    clearTimeout(this.opening);
    if (on) this.takeUp();
  }

  takeUp() {
    if (this.him) this.him.hidden = !this.store;
    clearTimeout(this.opening);
    if (this.store) this.opening = setTimeout(() => this.open(), SETTLED);
  }

  /** A stage that opens on his own chapter: that came before he did. He takes it up once he is seen there, and has his pictures. */
  open() {
    if (this.acting || this.waiting || this.player.hold || this.slot?.chapters?.current?.id !== this.on.act) return;
    if (this.mayAct && this.inSight) this.chapter(this.on.act);
    else this.opening = setTimeout(() => this.open(), 1000);
  }

  /** The stage's Pause button: the store stops, and so does he. */
  pause(on) {
    this.paused = on;
    if (on) this.awaitCross(false);
    this.apply();
  }

  // ------------------------------------------------------- what he does next
  can(b) {
    return now() - (this.did[b] ?? -Infinity) > REST[b];
  }

  take(b) {
    this.did[b] = now();
    return b;
  }

  // The store turned to a chapter: its move, from the next frame that allows it.
  chapter(id, picked) {
    this.due = this.on.moves[id];
    if (this.acting) return;
    this.awaitCross(false);
    if (id === this.on.act && this.mayAct && this.inSight && brain.mayDelight(this.delight, { asked: picked })) {
      this.picked = picked;
      this.awaitCross(true);
      return;
    }
    if (this.due && this.here) this.player.swap(this.take(this.due));
  }

  // --------------------------------------------------- for what he says
  /** The air beside his head, while he only leans. */
  spot() {
    if (!this.him || this.him.hidden || this.acting || !this.stage.classList.contains('has-cameo')) return null;
    const b = this.him.getBoundingClientRect();
    const m = this.media.getBoundingClientRect();
    if (b.bottom < 0 || b.top > innerHeight) return null;
    const side = this.on.flipped ? 'right' : 'left'; // (the free one)
    return { host: this.media, x: b.left - m.left + (this.on.flipped ? 0.82 : 0.18) * b.width, y: b.top - m.top + 0.34 * b.height, side };
  }

  hit(x, y) {
    const b = this.him?.getBoundingClientRect();
    return !!b && x >= b.left && x <= b.right && y >= b.top && y <= b.bottom;
  }

  // ------------------------------------------------------- the act
  get store() {
    return this.slot?.controller?.giant;
  }

  get mayAct() {
    return !!this.him && this.here && !this.acting && !!this.store && this.player.loaded('act');
  }

  /** All of him on the screen, and the door he reaches to. */
  get inSight() {
    const r = this.fig.getBoundingClientRect();
    return !document.hidden && r.top >= -0.1 * r.height && r.top + r.height * 0.75 <= innerHeight;
  }

  // The button over him: his head and arms as he leans, not the building under them.
  button([x, y, w, h]) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'wk-him';
    b.hidden = true;
    b.setAttribute('aria-label', this.on.ask);
    place(b, [x + w * 0.1, y + h * 0.08, w * 0.82, h * 0.52]);
    b.addEventListener('click', (e) => {
      e.stopPropagation(); // the diorama around him opens the case study
      this.asked();
    });
    this.media.append(b);
    return b;
  }

  /** Pressed, he or the plate he stands on: he does it, however often. */
  asked() {
    if (this.acting || !this.store || this.paused || !this.stage.classList.contains('has-cameo')) return;
    brain.delight(this.delight, { asked: true, repeat: true });
    this.act();
  }

  // "Line counting" opened: he starts when someone crosses, or soon.
  awaitCross(on) {
    clearTimeout(this.waiting);
    this.waiting = on ? setTimeout(() => this.begin(), (this.picked ? ASKED : CROSS) * 1000) : 0;
    if (on) {
      this.slot.chapters?.holdTour(true);
      this.store.expect();
    } else if (!this.acting) this.slot?.chapters?.holdTour(false);
  }

  begin() {
    if (this.mayAct && this.inSight && brain.delight(this.delight, { asked: this.picked })) this.act();
    else this.awaitCross(false);
  }

  act() {
    if (this.acting) return;
    this.acting = true;
    this.awaitCross(false);
    const ch = this.slot.chapters;
    ch?.holdTour(true);
    if (ch?.current?.id !== this.on.act) ch?.go(this.on.act);
    this.him.setAttribute('aria-disabled', 'true');
    if (this.player.hold) this.stills();
    else this.player.swap('act', { then: { clip: 'floor', k: 0 } });
  }

  ended() {
    this.store?.cue('end');
    this.rest();
    this.did.you = this.did.door = now(); // he has just done both
  }

  // Cut short: the page was resized, motion turned down, the store reloaded.
  quit() {
    this.awaitCross(false);
    if (!this.acting) return;
    this.store?.cue('cancel');
    this.rest();
    this.player?.seek('floor', 0);
  }

  rest() {
    this.acting = false;
    this.slot?.chapters?.holdTour(false);
    this.him?.removeAttribute('aria-disabled');
  }

  // Reduced motion: five frames of it, the counts changing with each.
  async stills() {
    const { events, stills } = this.M.act;
    const run = (this.telling = {});
    const on = () => this.telling === run && this.acting && this.player;
    this.store?.cue('start');
    let k0 = 0;
    for (const k of stills) {
      await this.player.pose('act', k);
      if (!on()) return;
      for (const [f, name] of Object.entries(events)) if (f >= k0 && f <= k) this.store?.cue(name);
      k0 = k + 1;
      await new Promise((r) => setTimeout(r, STILL));
      if (!on()) return;
    }
    this.player.seek('floor', 0);
    this.ended();
  }

  get here() {
    return this.stage.classList.contains('has-cameo') && !this.player.hold && !this.player.off;
  }

  // Asked by the player about a second before the move that's on ends.
  pick(b) {
    if (!this.here) return 'floor';
    const { fps, bouts } = this.M;
    const { clip, k } = this.player.cur;
    const ends = clip === b ? (bouts[b].n - k) / fps : 0;
    const room = (this.slot?.chapters?.left ?? Infinity) - ends + SPILL;
    const fits = (m) => bouts[m].n / fps <= room;
    if (now() - this.since + ends > GREET && this.can('you') && fits('you')) return this.take('you');
    if (b !== 'floor') return 'floor'; // a quiet one between any two
    // The store stays on a chapter (someone is looking at it): its move again.
    if (this.due && this.can(this.due) && fits(this.due)) return this.take(this.due);
    return 'floor';
  }

  // The pointer comes to him: he looks up.
  near(e) {
    if (e.pointerType !== 'mouse' || !this.here || !this.can('you')) return;
    const r = (this.him ?? this.fig).getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) return;
    this.player.swap(this.take('you'));
  }

  leave() {
    cancelAnimationFrame(this.wait);
    clearTimeout(this.opening);
    this.quit();
    this.offChapters?.();
    this.offCross?.();
    this.offChapters = this.offCross = null;
    this.shown(false);
  }

  destroy() {
    this.abort.abort();
    this.leave();
    this.slot?.rig?.setHeld(false);
    this.offMotion?.();
    this.offSpot?.();
    this.player?.destroy();
    this.player = null;
    this.fig?.remove();
    this.him?.remove();
  }
}

const place = (el, box) => {
  const [left, top, width, height] = box.map((v) => `${(v * 100).toFixed(4)}%`);
  Object.assign(el.style, { left, top, width, height });
};

const now = () => performance.now() / 1000;
