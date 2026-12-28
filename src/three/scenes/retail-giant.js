/**
 * The store's giant visitor: the page's Work act (src/sections/work-cameo.js),
 * where two of his fingers walk in over the counting line as a tiny person and
 * dance on it, and the store's own counter counts them.
 *
 * He is a picture over the diorama, so the store cannot measure his fingers.
 * The frames they cross on were found by running both counters over the
 * finished motion (anim/export_work_act.py), and the page passes each on as
 * the frame plays:
 *
 *   start        the act begins: the line and its counts show in any chapter
 *   curtain      the line rises into a curtain of light; whoever is near looks up
 *   naive        his fingers changed side: a line with no hysteresis counts again
 *   in, out      the real counter's crossings: 12 cm clear of the line
 *   look         he looks from the count to you
 *   curtain_off, home, end
 *   cancel       cut short (the page was resized, the context lost)
 *
 * The counts are the store's own: in and out go on its entries and exits (he
 * leaves as many inside as he found), the naive ones on its naive count.
 */
import { CustomBlending, DoubleSide, Mesh, OneFactor, OneMinusSrcAlphaFactor, PlaneGeometry, ShaderMaterial } from 'three';

import { OVERLAY_LAYER } from '../overlays/lines.js';

const HIGH = 2; // m: the curtain's height
const RISE = 0.5; // s
const FALL = 0.55;
const PULSE = 0.21; // s: a crossing's flash, up and down again
const FACE = [3.65, 5.25, -3.45]; // where his face is while he plays, store metres
const LINGER = 4; // s the last note stays after the act
const ONE = 2; // s after 'home' that he holds up one finger: the count is still his

// Someone near the door, once the hand comes in: a look up, away, and up
// again, and the nearest points him out.
const TAKE = [[0, 0.55, true], [0.55, 1.05, false], [1.05, 4.2, true]];

const smooth = (x) => x * x * (3 - 2 * x);

export function giantVisitor({ scene, store, line, event, emit, people, time, expect, pointOut }) {
  const geometry = new PlaneGeometry(1, 1);
  const material = new ShaderMaterial({
    uniforms: { glow: { value: 0 }, len: { value: 1 } },
    vertexShader: 'varying vec2 u; void main() { u = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    // Brightest at the floor and along both sides. (Always behind him: tinting
    // his fingers where it is in front looked like a mark on the skin.)
    fragmentShader: `
      uniform float glow; uniform float len; varying vec2 u;
      void main() {
        float edge = clamp(1.0 - min(u.x, 1.0 - u.x) * len / 0.05, 0.0, 1.0);
        float q = min(1.0, (0.16 + 0.30 * pow(1.0 - u.y, 1.5) + 0.45 * edge) * glow);
        gl_FragColor = vec4(vec3(0.0, 1.45, 0.97) * q, min(1.0, 1.15 * q));
      }`,
    transparent: true,
    depthWrite: false,
    side: DoubleSide,
    toneMapped: false,
    blending: CustomBlending,
    blendSrc: OneFactor,
    blendDst: OneMinusSrcAlphaFactor,
  });
  const curtain = new Mesh(geometry, material);
  curtain.layers.set(OVERLAY_LAYER);
  curtain.renderOrder = 3;
  curtain.visible = false;
  scene.add(curtain);

  const g = { on: false, inside: false, naive: 0, note: '', noteFor: 0, then: '', up: false, tells: 0, level: 0, pulse: 0, ending: 0, quiet: 0 };
  const listeners = new Set();
  let last = null; // the last shopper over the line: { dir, t }

  const say = (note, secs = Infinity, then = '') => Object.assign(g, { note, noteFor: secs, then });

  function count(dir) {
    const into = dir === 'in';
    g.inside = into;
    if (into) {
      store.entries++;
      store.bucket++;
    } else store.exits++;
    event(`${into ? 'entry' : 'exit'} · giant visitor`);
    emit('line', `${store.entries}/${store.exits}`);
  }

  function nearby() {
    const [x, z] = [(line.a[0] + line.b[0]) / 2, (line.a[1] + line.b[1]) / 2];
    const bearing = (p) => Math.atan2(FACE[0] - p.pos.x, FACE[2] - p.pos.y) - p.heading;
    return people
      .filter((p) => p.visible && Math.hypot(p.pos.x - x, p.pos.y - z) < 3.4 && Math.cos(bearing(p)) > 0.25)
      .sort((p, q) => Math.hypot(p.pos.x - x, p.pos.y - z) - Math.hypot(q.pos.x - x, q.pos.y - z))
      .slice(0, 2);
  }

  function reset() {
    Object.assign(g, { on: false, inside: false, naive: 0, up: false, tells: 0, level: 0, pulse: 0, ending: 0 });
    say('');
    curtain.visible = false;
  }

  const cues = {
    start() {
      reset();
      g.on = true;
      // whoever just crossed is what he notices
      if (last && time() - last.t < 1.5) say(`+1 ${last.dir}`, 1.6);
    },
    curtain() {
      g.up = true;
      nearby().forEach((p, i) => {
        const t0 = time() + i * 0.35; // not as one
        let pointed = i > 0;
        p.gaze = (t) => {
          const k = t - t0;
          if (!pointed && k >= TAKE[2][0]) {
            pointed = true;
            pointOut(p, [FACE[0], FACE[2]]);
          }
          if (k > TAKE.at(-1)[1]) p.gaze = null;
          return TAKE.some(([a, b, up]) => up && k >= a && k < b) ? FACE : null;
        };
      });
    },
    naive() {
      store.naive++;
      g.naive++;
      g.pulse = 1;
    },
    in() {
      count('in');
      say('+1 giant visitor', 0.9, 'giant visitor');
    },
    look: () => say('counted once'),
    out() {
      count('out');
      g.naive = 0;
      say('+1 out', 1.2);
    },
    curtain_off: () => Object.assign(g, { up: false, tells: Infinity }),
    home() {
      g.tells = ONE;
      say('giant · counted once');
    },
    end: () => (g.ending = LINGER),
    cancel() {
      if (g.inside) count('out');
      reset();
    },
  };

  return {
    get on() {
      return g.on;
    },
    get inside() {
      return g.inside;
    },
    /** He stands over it: shoppers wait outside while his hand is in the doorway (the count must stand still while he tries to fool it). */
    attended: false,
    /** His hand is in the doorway, or he's telling the count: nobody comes in just now. */
    get inTheWay() {
      return this.attended && (g.up || g.tells > 0);
    },
    /** The store's own count of who came in. */
    get entries() {
      return store.entries;
    },
    /** ... which is what the stage shows (src/sections/work-layers.js). */
    get number() {
      return store.entries;
    },
    /** 0..1: how far the marks on everyone else are faded out, so his count reads. */
    get quiet() {
      return g.quiet;
    },
    /** He is about to play: the store gets someone over the line soon, for him to notice. */
    expect,
    cue: (name) => (name === 'start' || g.on) && cues[name]?.(),
    /** fn('in' | 'out'): a shopper crossed the line. */
    onCross(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
    /** The scene counted a shopper. */
    crossed(dir) {
      last = { dir, t: time() };
      if (g.on && !g.inside && !g.note) say(`+1 ${dir}`, 1.1);
      for (const fn of listeners) fn(dir);
    },
    update(dt) {
      g.tells = Math.max(0, g.tells - dt);
      g.quiet = Math.min(1, Math.max(0, g.quiet + (g.on && !g.ending ? dt : -dt) / 0.4));
      if (!g.on) return;
      if ((g.noteFor -= dt) <= 0) say(g.then);
      if (g.ending && (g.ending -= dt) <= 0) return reset();
      g.level = Math.min(1, Math.max(0, g.level + (g.up ? dt / RISE : -dt / FALL)));
      g.pulse = Math.max(0, g.pulse - dt / (2 * PULSE));
      curtain.visible = g.level > 0;
      if (!curtain.visible) return;
      const [ax, az] = line.a;
      const [bx, bz] = line.b;
      const len = Math.hypot(bx - ax, bz - az);
      curtain.position.set((ax + bx) / 2, HIGH / 2, (az + bz) / 2);
      curtain.scale.set(len, HIGH, 1);
      curtain.rotation.y = Math.atan2(az - bz, bx - ax);
      material.uniforms.len.value = len;
      material.uniforms.glow.value = smooth(g.level) * (1 + 0.6 * (1 - Math.abs(2 * g.pulse - 1)) * (g.pulse > 0));
    },
    /** Beside the line's own label. */
    draw(labels) {
      if (g.note) labels.set('giant', { text: g.note, tone: 'turq', at: [0, 0, 0], beside: ['line', 0] });
      if (g.naive) labels.set('giant_naive', { text: `naive count ${g.naive}`, tone: 'amber', at: [0, 0, 0], beside: ['line', 1] });
    },
    dispose() {
      curtain.removeFromParent();
      geometry.dispose();
      material.dispose();
    },
  };
}
