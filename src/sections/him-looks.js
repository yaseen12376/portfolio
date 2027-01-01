/**
 * He looks at you: his head and eyes follow the pointer wherever he comes to rest
 * (the Hero's first and last step, About once the word is level), he blinks, and
 * short clips play from there. hero-him.js draws what is decided here; the pictures
 * are the cells of a grid (anim/acts/hero_look.py, about_look.py).
 */
import { asset } from '../core/asset.js';
import { readMaps } from './hero-him.js';

export const picture = (blob) => createImageBitmap(blob, { premultiplyAlpha: 'premultiply' });

const BLINK = [[0, 1], [26, 2], [50, 3], [104, 2], [138, 1], [178, 0]]; // ms since it began, how far the lids are down (3: shut)
const BLINKS = BLINK.at(-1)[0];
const HEAVY = 2.4; // so much slower when he is drowsy
const NOD = [[0, 1], [380, 2], [760, 1], [1050, 2], [1500, 3]]; // his lids as he nods off: they catch themselves once
export const between = (a, b) => a + Math.random() * (b - a);
const CLIP_IN = 90; // ms from where he was looking into a clip
const FOLLOW = 7.5; // how quickly he turns to you (a spring without a bounce, per second)
const HAND = 9; // and his hand with his chin: a little after it
const BACK = 18; // and back to the middle before he moves on
const HURRY = 2; // the quicker for every step the scroll is ahead of him by then
export const WAIT = 240; // ms the scroll waits for that at most
export const GHOST = 130; // ms to dissolve out of a clip that was cut short
const NEAR = 40; // steps from a place where his looks are kept decoded
const TURNS = 4; // how many of them are unpacked at once

/**
 * His head and eyes, in the places where he rests (info.look). dir: where the section's files are; pics: its pictures
 * (src/character/pics.js). ahead: with no pointer to follow he looks at you, and only those looks are fetched.
 */
export class Looker {
  constructor(info, him, { dir, pics, ahead = false }) {
    this.info = info;
    this.dir = dir;
    this.pics = pics;
    this.only = ahead ? (i) => i % info.look.gx === info.look.gx >> 1 : () => true;
    this.him = him;
    this.at = { x: 0, y: 0 };
    this.v = { x: 0, y: 0 };
    this.hand = { x: 0, y: 0 }; // where the hand on his chin has come to
    this.pull = { x: 0, y: 0 };
    this.arms = {}; // place -> the picture of that hand, where it is one of its own
    this.came = -1e9;
    this.blink = -1e9;
    this.next = performance.now() + 1500;
    this.blobs = {}; // place -> the grid's pictures
    this.crops = {}; // the same, decoded, while he is near that place
    this.clips = {}; // name -> { count, move, blobs, pics }
    this.act = null; // { clip, t } while one plays
    this.asked = null; // the clip that starts once he has looked back to the middle
    this.tired = 0; // 1: drowsy, 2: asleep
    this.slept = 0; // since when
  }

  /** Nobody has been doing anything for a while (n: 1, then 2), or somebody is again (0). */
  doze(n, t) {
    if (n === this.tired) return;
    if (n === 2) this.slept = t;
    if (!n && this.asleep) [this.blink, this.next] = [t - 50, t + 420]; // his eyes open as after a blink, and he blinks once more
    this.tired = n;
  }

  get asleep() {
    return this.tired === 2;
  }

  async loadClips() {
    for (const [name, c] of Object.entries(this.info.look.clips ?? {})) {
      const blobs = await Promise.all(Array.from({ length: c.count }, (_, i) => this.pics.get(name, i + 1))).catch(() => null);
      if (!blobs) continue;
      this.clips[name] = { ...c, blobs, pics: new Map() };
      this.ahead(this.clips[name], 0);
    }
  }

  /** Decodes a clip's next pictures, and lets go of those played. */
  ahead(clip, f) {
    for (const [i, p] of clip.pics) if (i < f - 1 && i > 7) clip.pics.delete(i), p?.close?.();
    for (let i = f; i < Math.min(f + 10, clip.count); i++) {
      if (clip.pics.has(i)) continue;
      clip.pics.set(i, null);
      picture(clip.blobs[i]).then((b) => clip.pics.set(i, b));
    }
  }

  play(name, t) {
    const clip = this.clips[name];
    if (!clip?.pics.get(0) || this.act || this.asked) return false;
    this.asked = { clip, t };
    return true;
  }

  rest(t, soon, late) {
    Object.assign(this, { act: null, asked: null, at: { x: 0, y: 0 }, v: { x: 0, y: 0 }, hand: { x: 0, y: 0 }, pull: { x: 0, y: 0 }, blink: -1e9, came: t, next: t + between(soon, late) });
  }

  /** Is he looking straight ahead, as the scroll's own picture has him? */
  get home() {
    return !this.act && !this.asleep && Math.hypot(this.at.x, this.at.y) < 0.08 && Math.hypot(this.hand.x, this.hand.y) < 0.08 && performance.now() - this.blink > BLINKS;
  }

  async load(k) {
    const { gx, gy, lids, places } = this.info.look;
    const list = Array(gx * gy * lids).fill(null);
    const get = async (_, i) => {
      if (this.only(i)) list[i] = await this.pics.get('look', places[k].first + i + 1).catch(() => null);
    };
    const { arm, flow } = places[k];
    const hand = arm && fetch(asset(`${this.dir}/look/arm_${k}.webp`)).then((r) => (r.ok ? r.blob() : Promise.reject(r.status))).then(picture);
    // (without that hand he would have none: then he keeps still there)
    const [maps, his] = await Promise.all([readMaps(asset(`${this.dir}/look/flow_${k}.webp`), gx * gy + (arm ? 1 : 0), flow), hand, ...list.map(get)]);
    if (arm) this.arms[k] = his;
    this.him.map(k, maps);
    this.blobs[k] = list;
  }

  /** His looks are decoded as the scroll comes near their place, and let go of when it is far. */
  near(i) {
    for (const [k, blobs] of Object.entries(this.blobs)) {
      const on = Math.abs(i - this.info.look.places[k].step) < NEAR;
      if (on && !this.crops[k]) this.unpack(k, blobs);
      else if (!on && this.crops[k]) {
        this.crops[k].forEach((p) => p?.close());
        delete this.crops[k];
      }
    }
  }

  /** From straight ahead, where he begins, outwards, and his lids last. (All 180 at once took the processor from the page as it scrolled.) */
  unpack(k, blobs) {
    const { gx, gy } = this.info.look;
    const list = (this.crops[k] = Array(blobs.length).fill(null));
    const all = gx * gy;
    const off = (n) => Math.hypot((n % gx) - (gx >> 1), Math.floor((n % all) / gx) - (gy >> 1)) + 100 * Math.floor(n / all);
    const queue = [...blobs.keys()].filter((n) => blobs[n]).sort((a, b) => off(a) - off(b));
    const next = async () => {
      while (queue.length && this.crops[k] === list) {
        const n = queue.shift();
        const p = await picture(blobs[n]).catch(() => null);
        if (this.crops[k] === list) list[n] = p;
        else p?.close();
      }
    };
    for (let n = 0; n < TURNS; n++) next();
  }

  /** The place he is in at step i, if he can look about there. */
  place(i) {
    const p = this.info.look.places;
    return Object.keys(p).find((k) => p[k].step === i);
  }

  /** The clip's picture for this moment. */
  acting(t) {
    const { clip, t: began } = this.act;
    let f = Math.floor(((t - began) / 1000) * clip.fps);
    if (f >= clip.count) {
      this.rest(t, 1200, 2600);
      this.ahead(clip, 0);
      return null;
    }
    this.ahead(clip, f);
    while (f > 0 && !clip.pics.get(f)) f--;
    return { pic: clip.pics.get(f), move: clip.move, mix: Math.min((t - began) / CLIP_IN, 1), f };
  }

  /** What to draw over the step where he rests in place k, looking at `to` (-1..1 each way; null: at you). */
  turn(k, to, now, ms, leaving = false, behind = 0) {
    const crops = this.crops[k];
    if (k !== 'end') this.act = this.asked = null;
    if (!crops?.[(crops.length / this.info.look.lids) >> 1]) return {};
    if (this.asked && (this.home || now - this.asked.t > WAIT)) [this.act, this.asked] = [{ clip: this.asked.clip, t: now }, null];
    const clip = this.act && this.acting(now);
    if (clip) return { clip, look: clip.mix < 1 ? { place: k, ...this.at, crops, arm: this.arms[k], hand: this.hand, lid: 0 } : null };
    const back = leaving || this.asked; // straight ahead again, and no new blink
    const nod = this.asleep && !leaving; // his head sinks a little
    const want = nod ? { x: this.at.x * 0.6, y: 0.62 } : (!back && now - this.came > 220 && to) || { x: 0, y: 0 };
    const far = Math.hypot(want.x - this.at.x, want.y - this.at.y);
    const w = back ? BACK + HURRY * behind : nod ? 1.1 : FOLLOW;
    const s = Math.min(ms, 50) / 1000;
    const go = (at, v, to, how) => {
      const e = Math.exp(-how * s);
      for (const a of ['x', 'y']) {
        const d = at[a] - to[a];
        const g = (v[a] + how * d) * s;
        v[a] = (v[a] - how * g) * e;
        at[a] = Math.max(-1, Math.min(1, to[a] + (d + g) * e));
      }
    };
    go(this.at, this.v, want, w);
    go(this.hand, this.pull, this.at, Math.max(HAND, back ? 2 * w : 0));
    if (!back && (now > this.next || (far > 0.9 && now - this.blink > 1400 && this.next - now < 2600))) [this.blink, this.next] = [now, now + between(2600, 5200)];
    const b = (now - this.blink) / (this.tired === 1 && !back ? HEAVY : 1);
    const at = (list, u) => list.reduce((a, [t, l]) => (u >= t ? l : a), 0);
    const down = nod ? at(NOD, now - this.slept) : b > BLINKS ? 0 : at(BLINK, b);
    return { look: { place: k, ...this.at, crops, arm: this.arms[k], hand: this.hand, lid: Math.round((down / 3) * (this.info.look.lids - 1)) } };
  }

  dispose() {
    Object.values(this.crops).flat().forEach((c) => c?.close());
    Object.values(this.clips).forEach((c) => c.pics.forEach((p) => p?.close()));
    Object.values(this.arms).forEach((p) => p?.close());
    this.crops = this.clips = this.blobs = this.arms = {};
  }
}
