/**
 * Whoever stands over the works (src/sections/work-cameo.js): he lets a slip
 * with a figure he has made up fall on the answer the model is writing, and it
 * rides along to the checks, where it is found out and sent back.
 *
 * The slip in his fingers is in his pictures; from the frame he lets go it is
 * the works' own. Where it was then, and how long he waits for the checks, is
 * in the pictures' manifest (`learn`), so neither can drift from the other.
 *
 *   start     the act begins: the answer being written waits for him
 *   lean      he leans over
 *   drop      he lets go (what it says is told once it lies there: a tag would hide it falling)
 *   caught    the numbers check: not a figure of the calculator's
 *   home, end
 *   cancel    cut short (the page was resized, the context lost)
 *
 * The check is the works' own, and what follows it too: the answer goes back
 * to the model once, told what was wrong, and comes again without the figure.
 */
import { CanvasTexture, Matrix4, Mesh, MeshBasicMaterial, PlaneGeometry, Quaternion, SRGBColorSpace, Vector3 } from 'three';

const FALL = 0.62; // s from his fingers to the belt
const SIZE = [0.6, 0.32]; // m (the paper he holds: scripts/blender/character/anim/held.py)
const LINGER = 4; // s the last note stays after the act
const OVER = 0.085; // m the slip lies over the belt, on the answer

const smooth = (x) => x * x * (3 - 2 * x);

/** The figure as he wrote it: made up in a hurry, in red. */
function paper(text) {
  const c = document.createElement('canvas');
  c.width = 480;
  c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#f6efdc';
  g.fillRect(0, 0, c.width, c.height);
  g.fillStyle = '#b3261e';
  g.font = '700 92px "Segoe Print", "Bradley Hand", cursive';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(text, 240, 124, 430);
  g.fillRect(70, 186, 340, 6);
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

/**
 * @param o.figure  the figure he made up, as text
 * @param o.belt    the works' belt: writing(), force(), finish(req), at(s), start, numbers, top, drive(req, s), reject(req), free(req), rush
 */
export function mindGiant({ scene, figure, belt, checked, event }) {
  const map = paper(figure);
  const slip = new Mesh(new PlaneGeometry(...SIZE, 8, 1), new MeshBasicMaterial({ map, side: 2, transparent: true }));
  slip.visible = false;
  scene.add(slip);

  const g = { on: false, note: '', tone: 'turq', req: null, t: -1, ride: 1.9, from: new Vector3(), q0: new Quaternion(), state: '', ending: 0, wanted: false, quiet: 0 };
  const flat = new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), -Math.PI / 2);
  const roll = new Quaternion();
  const ahead = new Vector3(0, 0, 1);
  const at = new Vector3();
  const listeners = new Set();

  const say = (note, tone = 'turq') => Object.assign(g, { note, tone });
  function reset() {
    if (g.req) belt.free(g.req);
    belt.rush = 1;
    slip.visible = false;
    Object.assign(g, { on: false, req: null, t: -1, state: '', ending: 0, wanted: false });
    say('');
  }

  const cues = {
    start() {
      reset();
      g.on = true;
      g.state = 'waits';
    },
    lean() {
      g.req ??= belt.force();
      belt.rush = 1;
    },
    drop() {
      g.req ??= belt.force();
      belt.finish(g.req);
      g.t = 0;
      g.state = 'falls';
      slip.visible = true;
      slip.material.opacity = 1;
      slip.material.color.set('#ffffff');
      slip.scale.setScalar(1);
    },
    caught() {
      if (!g.req) return;
      belt.reject(g.req);
      g.state = 'back';
      g.t = 0;
      slip.material.color.set('#ff9d94');
      event(`${figure} isn’t one of the calculator’s figures: sent back`);
      say(`${figure} · not in the calculations`, 'red');
    },
    home: () => say('sent back to the model, once', 'red'),
    end: () => (g.ending = LINGER),
    cancel: reset,
  };

  return {
    get on() {
      return g.on;
    },
    /** He stands over it: the made-up figure is his to try. */
    attended: false,
    /** What the stage shows (src/sections/work-layers.js). */
    get number() {
      return checked();
    },
    get quiet() {
      return g.quiet;
    },
    /** From his pictures' manifest: where the slip was as he let go of it, and when it is caught. */
    learn({ fps, act }) {
      if (!act?.drop) return;
      const when = (name) => Number(Object.entries(act.events).find(([, n]) => n === name)?.[0]) / fps;
      g.ride = when('caught') - when('drop');
      g.from.fromArray(act.drop.at);
      // (his paper: x along the writing, z up it, y away from who reads it; a plane's: x, y, and z towards them)
      const [x, y, z] = act.drop.axes.map((a) => new Vector3(...a));
      g.q0.setFromRotationMatrix(new Matrix4().makeBasis(x, z, y.negate()));
    },
    /** He is about to play: as soon as an answer is being written, for him to spoil. */
    expect: () => (g.wanted = true),
    cue: (name) => (name === 'start' || g.on) && cues[name]?.(),
    onCross(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
    update(dt) {
      g.quiet = Math.min(1, Math.max(0, g.quiet + (g.on && !g.ending ? dt : -dt) / 0.4));
      if (g.wanted) {
        belt.rush = 2.5;
        if (belt.writing()) {
          g.wanted = false;
          belt.rush = 1;
          for (const fn of listeners) fn();
        }
      }
      if (!g.on) return;
      if (g.ending && (g.ending -= dt) <= 0) return reset();
      if (g.state === 'waits') {
        g.req ??= belt.writing();
        belt.rush = g.req ? 1 : 3;
        if (g.req) belt.wait(g.req);
        return;
      }
      if (!g.req || g.t < 0) return;
      g.t += dt;
      if (g.state === 'falls') {
        // Down on the answer like paper, one swing on the way; then along with it to the check.
        const k = Math.min(1, g.t / FALL);
        if (k === 1 && !g.note) say(`${figure} · made up`, 'amber');
        const go = smooth(Math.min(1, Math.max(0, (g.t - FALL * 0.8) / (g.ride - FALL * 0.8))));
        belt.drive(g.req, belt.start + (belt.numbers - belt.start) * go);
        const p = belt.at(g.req.s);
        const swing = Math.sin(k * Math.PI * 1.5) * (1 - k);
        at.set(p.x, belt.top + OVER, p.z);
        slip.position.lerpVectors(g.from, at, k * k * (2.2 - 1.2 * k));
        slip.position.x += 0.12 * swing;
        slip.quaternion.slerpQuaternions(g.q0, flat, smooth(k)).multiply(roll.setFromAxisAngle(ahead, 0.35 * swing));
      } else if (g.state === 'back') {
        // Back to the model with it, and off.
        const p = belt.at(g.req.s);
        slip.position.set(p.x, belt.top + OVER, p.z);
        slip.material.opacity = 1 - smooth(Math.min(1, Math.max(0, (g.t - 0.9) / 0.5)));
        if (slip.material.opacity <= 0) {
          slip.visible = false;
          g.state = 'gone';
        }
      }
    },
    /** What is said of the slip, and where, or null. */
    get note() {
      if (!g.note || !g.req) return null;
      const p = belt.at(g.req.s);
      return { text: g.note, tone: g.tone, x: p.x, z: p.z };
    },
    dispose() {
      slip.removeFromParent();
      slip.geometry.dispose();
      slip.material.dispose();
      map.dispose();
    },
  };
}
