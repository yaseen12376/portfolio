/**
 * Someone in a model is pointed at, or pressed.
 *
 * Pointed at, they have the one full label. Pressed, they stop, turn to
 * whoever looks in from above and wave, and go on with what they were at
 * (Crowd.greet(): their task waits); the label stays with them a while.
 * One for all three models of Work, and their case studies.
 *
 * A figure that only stands (Construct Safe's, on the scaffold) has no place
 * in the crowd: `{ fig, base }`, turned and brought back from here.
 */
import { Vector3 } from 'three';

import { GREET } from './agents.js';

const SHOWN = 5; // s their label stays after the press
const TURN = 7; // how fast a standing figure turns (1/s)
const SOFT = 9; // how fast a label comes and goes (1/s)

const near = (from, to) => Math.atan2(Math.sin(to - from), Math.cos(to - from));

export class Hello {
  /** @param {{ slot: object, crowd: import('./agents.js').Crowd, busy?: (who) => boolean }} o  busy: not now (he is handing them something) */
  constructor({ slot, crowd, busy = () => false }) {
    Object.assign(this, { slot, crowd, busy });
    this.over = null;
    this.met = null;
    this.left = 0;
    this.standing = new Map(); // figure -> { left, was, clip }
    this.shown = new Map();
    this.step = 0;
  }

  /** The pointer is over `hit` (or nothing). */
  point(hit) {
    this.over = hit?.object?.userData.agent ?? null;
  }

  /** Whoever has the label just now, or null. */
  get who() {
    if (this.over?.visible) return this.over;
    return this.left > 0 && this.met?.visible ? this.met : null;
  }

  press(who) {
    if (!who?.visible || this.busy(who)) return false;
    const eye = this.slot.camera?.getWorldPosition(new Vector3());
    if (!eye) return false;
    this.met = who;
    this.left = SHOWN;
    const wave = { R: 'wave', L: 'wave_l' }[who.fig.freeHand] ?? null;
    if (who.pos) return this.crowd.greet(who, eye, wave);
    if (!wave || this.standing.has(who)) return false;
    const at = who.fig.root.position;
    this.standing.set(who, { left: GREET.wave, was: who.fig.root.rotation.y, clip: who.fig.clip, yaw: Math.atan2(eye.x - at.x, eye.z - at.z) });
    who.fig.play(wave, 0.35);
    return true;
  }

  /** How far `key` is lit, 0..1, on its way to `want`: once a frame. */
  soft(key, want) {
    const x = this.shown.get(key) ?? 0;
    const next = Math.abs(want - x) < 0.01 ? want : x + (want - x) * this.step;
    if (next) this.shown.set(key, next);
    else this.shown.delete(key);
    return next;
  }

  update(dt) {
    this.step = 1 - Math.exp(-SOFT * dt);
    this.left = Math.max(0, this.left - dt);
    for (const [who, g] of this.standing) {
      const root = who.fig.root;
      g.left -= dt;
      if (g.left <= 0 && g.clip) {
        who.fig.play(g.clip, 0.4);
        g.clip = null;
      }
      const to = near(root.rotation.y, g.left > 0 ? g.yaw : g.was);
      root.rotation.y += to * (1 - Math.exp(-TURN * dt));
      if (g.left <= 0 && Math.abs(to) < 0.01) {
        root.rotation.y = g.was;
        this.standing.delete(who);
      }
    }
  }
}
