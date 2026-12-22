/**
 * The live hero's motion, every frame, layered:
 *
 *   base     the rest pose of this scroll stop ('top' | 'end'), or a clip
 *            (wave, startle) played from its 24 fps frames with cubic
 *            interpolation at the display's rate
 *   gaze     attention -> eyes (saccades, pursuit) -> a head goal, shared
 *            out over spine, chest, neck and head by springs, the head
 *            quickest and the trunk last (overlap), the eyes aimed at the
 *            point itself so they hold it while the head comes round
 *   idle     breathing, weight shift, sway, hanging arms
 *   carry    the browser window dragged about: he lags and swings (carry.js)
 *   face     the stop's expression (or the clip's), blinks, the upper lid
 *            riding with the eyes (lid-eye coupling)
 *
 * Gaze angles are measured from looking at the camera (the viewer): at
 * rest, with the pointer on his face, he is exactly the Cycles frame.
 *
 * Who decides where he looks: on the bench, Attention (the pointer, else
 * you, with glances); on the site, the behaviour layer
 * (src/character/brain.js) through drive(), which also sets how much the
 * head joins, a floor for the lids (drowsy, asleep) and the blink rate.
 */
import { Quaternion, Vector3 } from 'three';

import { Carry } from './carry.js';
import { BONES } from './character.js';
import { Attention, Blinker, Gaze } from './gaze.js';
import { Idle } from './idle.js';
import { Spring, clamp, drift } from './springs.js';

const DEG = Math.PI / 180;
const ZERO = [0, 0, 0];

// How a stop frames him: in the close-up a small turn is a big move on
// screen, so the eyes do more of the work.
const STOPS = {
  top: { gaze: { headShare: [0.32, 0.22], headMax: [9, 6], eyeMax: [30, 20] }, reach: 26, idle: 0.8 },
  end: { gaze: { headShare: [0.55, 0.35], headMax: [30, 16], eyeMax: [30, 20] }, reach: 34, idle: 1 },
};
// The head's goal comes in steps (the eyes jump, the head is told where
// they went); two short smoothing stages before the springs ease each turn
// in instead of starting it at full acceleration. The eyes still lead.
const HEAD_EASE = 0.05; // s, each stage
// Hanging arms: pendulums on the trunk (hand world angle springs after the
// shoulder's), so they trail a turn, swing past and settle. Hz, damping,
// and how much of the trunk's lag shows at the hand.
const ARM = { f: 0.85, z: 0.3, gain: 0.6 };
// An eyebrow flash, now and then, when his attention jumps somewhere new.
const BROW = { minJump: 14, p: 0.4, amp: 0.3, attack: 0.12, hold: 0.28, release: 0.6, gap: 2.5 };
const smooth = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));

const SHARE = [
  ['head', 0.4, 1.7, 0.86],
  ['neck', 0.3, 1.35, 0.9],
  ['chest', 0.18, 0.95, 0.95],
  ['spine', 0.12, 0.75, 1],
];

const angles = (v) => [Math.atan2(v.x, v.z) / DEG, Math.atan2(v.y, Math.hypot(v.x, v.z)) / DEG];
const fromAngles = (a, out) => {
  const y = a[0] * DEG;
  const p = a[1] * DEG;
  return out.set(Math.cos(p) * Math.sin(y), Math.sin(p), Math.cos(p) * Math.cos(y));
};

function catmull(p0, p1, p2, p3, t) {
  const t2 = t * t;
  const t3 = t2 * t;
  return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
}

/** A clip's state at time t (seconds), cubic between its frames. */
function sampleClip(clip, t) {
  const F = clip.frames;
  const x = clamp(t * clip.fps, 0, F.length - 1);
  const i = Math.min(Math.floor(x), F.length - 2);
  const u = x - i;
  const a = F[Math.max(0, i - 1)];
  const b = F[i];
  const c = F[i + 1];
  const d = F[Math.min(F.length - 1, i + 2)];
  const pose = {};
  for (const k of new Set([...Object.keys(b.pose), ...Object.keys(c.pose)])) {
    const g = (f) => f.pose[k] ?? ZERO;
    pose[k] = [0, 1, 2].map((j) => catmull(g(a)[j], g(b)[j], g(c)[j], g(d)[j], u));
  }
  const face = {};
  for (const k of new Set([...Object.keys(b.face), ...Object.keys(c.face)])) {
    const g = (f) => f.face[k] ?? 0;
    face[k] = catmull(g(a), g(b), g(c), g(d), u);
  }
  const s = (f, j) => f.squint[j];
  return {
    pose,
    face,
    blink: clamp(catmull(a.blink, b.blink, c.blink, d.blink, u), 0, 1),
    squint: [0, 1].map((j) => catmull(s(a, j), s(b, j), s(c, j), s(d, j), u)),
    hand_R: (u < 0.5 ? b : c).hand_R,
    done: x >= F.length - 1,
  };
}

export class LiveHero {
  constructor(character, stage) {
    this.ch = character;
    this.stage = stage;
    this.attention = new Attention();
    this.blinker = new Blinker();
    this.clip = null;
    this._v = new Vector3();
    this._w = new Vector3();
    this.gazePoint = new Vector3();
    this.eyes = [0, 0];
    this.frozen = false; // QA stills: the rest pose exactly, no life
    this.driven = false; // drive() decides the target, not Attention
    this.target = null; // [yaw, pitch] off the camera, or null: you
    this.headScale = 1;
    this.lidFloor = 0;
    this.window = null; // [x, y] the browser window's place, from whoever draws him
    this.shaken = false; // it was just shaken
    this.t = 0;
  }

  /**
   * Steer him from outside (the site). target: [yaw, pitch] degrees off the
   * camera, or null to look at you; head: how much the head joins (0-1);
   * lid: the lowest the upper lids sit (0 open, 1 shut); every: blink gap
   * scale (Infinity: none); blink: 1 a blink now, 2 a double.
   */
  drive({ target = null, head = 1, lid = 0, every = 1, blink = 0 } = {}) {
    this.driven = true;
    this.target = target;
    this.headScale = clamp(head, 0, 1);
    this.lidFloor = clamp(lid, 0, 1);
    this.blinker.every = every;
    if (blink) {
      this.blinker.trigger(1);
      if (blink === 2) this.blinker.queue = 1;
    }
  }

  /** Back to the frame's pose with nothing in motion (after a handoff). */
  resetMotion() {
    const stop = this.stop;
    this.gaze = new Gaze(stop.gaze);
    this.idle = new Idle({ scale: stop.idle });
    this.springs = SHARE.map(([bone, w, f, z]) => ({ bone, w, yaw: new Spring(f, z, 0), pitch: new Spring(f, z, 0) }));
    this.headEase = [
      [0, 0],
      [0, 0],
    ];
    this.armWorld = new Spring(ARM.f, ARM.z, 0);
    this.carry = new Carry();
    this.ch.setHairSwing?.(ZERO);
    this.browT = 99;
    this.browGap = 99;
    this.clip = null;
  }

  /** How far the head is turned from the frame's pose, in degrees (the
   * springs' shares add up to the whole turn, in degrees). */
  get headOff() {
    let y = 0;
    let p = 0;
    for (const s of this.springs ?? []) {
      y += s.yaw.y;
      p += s.pitch.y;
    }
    return Math.max(Math.abs(y), Math.abs(p));
  }

  set(which) {
    this.which = which;
    const stop = STOPS[which];
    this.stop = stop;
    this.stage.set(which);
    this.rest = this.ch.clips.rest[which];
    this.resetMotion();
    // The reference: the head as the frame has it, the eyes' midpoint, and
    // where the camera is from there.
    this._pose(this.rest.pose, null);
    this.ch.root.updateMatrixWorld(true);
    this.stage.reference?.();
    this.F = this.ch.bone('head').getWorldQuaternion(new Quaternion());
    this.Finv = this.F.clone().invert();
    this.eye0 = this.ch.eyeMid(new Vector3());
    const cam = this.stage.camera;
    this.camPos = cam.position.clone();
    this.D = this.camPos.distanceTo(this.eye0);
    this.Tcam = angles(this._v.copy(this.camPos).sub(this.eye0).applyQuaternion(this.Finv));
    this.camRight = new Vector3(1, 0, 0).applyQuaternion(cam.quaternion);
    this.camUp = new Vector3(0, 1, 0).applyQuaternion(cam.quaternion);
    this.headScreen = this.eye0.clone().project(cam); // NDC
    this.eyesRest = this.ch.aimEyes(this.camPos, stop.gaze.eyeMax);
    this.update(0);
  }

  /** A point of the frame (px from its top-left, of a w x h frame) as the
   * gaze angle [yaw, pitch] off the camera that looks at it. */
  angleAt(x, y, w, h) {
    const hx = ((this.headScreen.x + 1) / 2) * w;
    const hy = ((1 - this.headScreen.y) / 2) * h;
    const nx = (x - hx) / (w / 2);
    const ny = -(y - hy) / (w / 2);
    const k = this.D * Math.tan(this.stop.reach * DEG);
    const P = this._w.copy(this.camPos).addScaledVector(this.camRight, nx * k).addScaledVector(this.camUp, ny * k);
    const A = angles(this._v.copy(P).sub(this.eye0).applyQuaternion(this.Finv));
    return [A[0] - this.Tcam[0], A[1] - this.Tcam[1]];
  }

  /** The pointer, in the canvas: px from its top-left, and its size. */
  pointer(x, y, w, h) {
    this.attention.setPointer(this.angleAt(x, y, w, h));
  }

  leave() {
    this.attention.leave();
  }

  play(name) {
    const clip = this.ch.clips.clips[name];
    if (!clip || this.which !== 'end') return;
    this.clip = { name, data: clip, t: 0 };
    if (name === 'startle') this.blinker.trigger(1);
  }

  _pose(base, add) {
    for (const b of BONES) {
      const a = add?.[b];
      this.ch.applyBone(b, base[b] ?? ZERO, a ?? ZERO);
    }
  }

  update(dt) {
    dt = Math.min(dt, 1 / 20);
    const ch = this.ch;

    // Base: the stop's pose, or the clip.
    let base = this.rest;
    if (this.clip) {
      this.clip.t += dt;
      const s = sampleClip(this.clip.data, this.clip.t);
      base = s;
      if (s.done) this.clip = null;
    }

    if (this.frozen) {
      this._pose(base.pose, null);
      ch.root.updateMatrixWorld(true);
      this.gazePoint.copy(this.camPos);
      this.eyes = ch.aimEyes(this.gazePoint, this.stop.gaze.eyeMax);
      ch.setFace(base.face, base.blink, base.squint);
      ch.setHand(base.hand_R ?? 'fist');
      return;
    }

    // Gaze: where to look, the eyes' jump or glide there, the head's goal.
    this.t += dt;
    let T;
    if (this.driven) {
      // Looking at you isn't frozen either: a slow drift of a fraction of a degree.
      const d = [0.35 * drift(this.t * 0.25, 3), 0.25 * drift(this.t * 0.25, 7)];
      T = this.target ? [this.target[0], this.target[1]] : d;
    } else {
      T = this.attention.update(dt);
    }
    if (this.clip) T = [0, 0]; // he looks at you while he waves or startles
    this.gaze.headScale = this.driven ? this.headScale : 1;
    const { gaze, head } = this.gaze.update(Math.max(dt, 1e-4), T);
    const jump = this.gaze.launched;
    if (jump > 18) this.blinker.trigger(0.55);
    this.browT += dt;
    this.browGap += dt;
    if (jump > BROW.minJump && this.browGap > BROW.gap && !this.clip && Math.random() < BROW.p) {
      this.browT = 0;
      this.browGap = 0;
    }

    const ke = 1 - Math.exp(-dt / HEAD_EASE);
    const [e1, e2] = this.headEase;
    for (let j = 0; j < 2; j++) {
      e1[j] += (head[j] - e1[j]) * ke;
      e2[j] += (e1[j] - e2[j]) * ke;
    }

    const add = {};
    const put = (b, v) => {
      const o = (add[b] ??= [0, 0, 0]);
      o[0] += v[0];
      o[1] += v[1];
      o[2] += v[2];
    };
    let trunk = 0;
    for (const s of this.springs) {
      const y = s.yaw.update(dt, s.w * e2[0]);
      const p = s.pitch.update(dt, s.w * e2[1]);
      // +Y turns him toward +X (screen right), -X lifts the chin.
      put(s.bone, [-p, y, 0]);
      if (s.bone === 'chest' || s.bone === 'spine') trunk += y;
    }
    // Turning toward +X takes his left shoulder back and his right one
    // forward; the hands stay behind a moment, so the left swings forward
    // relative to him and the right back (+X on an upper arm swings the
    // hand forward, both sides).
    const lag = this.armWorld.update(dt, trunk) - trunk;
    put('upper_arm.L', [-ARM.gain * lag, 0, 0]);
    put('upper_arm.R', [ARM.gain * lag, 0, 0]);
    const idle = this.idle.update(dt);
    for (const b in idle) put(b, idle[b]);

    // The window moved: he's carried along a moment late, the hair later.
    const c = this.window ? this.carry.update(dt, ...this.window) : null;
    this.shaken = !!c?.shaken;
    this.swing = c?.hair ?? ZERO;
    if (c?.moving) for (const b in c.add) put(b, c.add[b]);
    if (c?.jolt) this.blinker.trigger(0.9);
    if (c?.shaken) this.browT = this.browGap = 0;
    this.ch.setHairSwing?.(this._v.set(0, 0, 0).addScaledVector(this.camRight, this.swing[0]).addScaledVector(this.camUp, this.swing[1]));

    this._pose(base.pose, add);
    ch.root.updateMatrixWorld(true);

    // The eyes: on the point itself, wherever the head has got to.
    fromAngles([this.Tcam[0] + gaze[0], this.Tcam[1] + gaze[1]], this._v).applyQuaternion(this.F);
    this.gazePoint.copy(this.eye0).addScaledVector(this._v, this.D);
    this.eyes = ch.aimEyes(this.gazePoint, this.stop.gaze.eyeMax);

    // Lids: the frame's own lid, lower looking down, higher looking up
    // (clips.py _lid), and the blink over it.
    const lid = clamp(base.blink - 0.011 * (this.eyes[1] - this.eyesRest[1]), 0, 1);
    const b = Math.max(lid, this.blinker.update(dt), this.driven ? this.lidFloor : 0);
    let face = base.face;
    const bt = this.browT;
    const env =
      bt < BROW.attack
        ? smooth(bt / BROW.attack)
        : bt < BROW.attack + BROW.hold
          ? 1
          : 1 - smooth((bt - BROW.attack - BROW.hold) / BROW.release);
    if (env > 0) {
      face = { ...face };
      for (const k of ['brow_up_L', 'brow_up_R']) face[k] = (face[k] ?? 0) + BROW.amp * env;
    }
    ch.setFace(face, b, base.squint);
    ch.setHand(base.hand_R ?? 'fist');
    this.lid = b; // for whoever measures how fast he's moving (face.js)
    this.brow = env;
  }
}
