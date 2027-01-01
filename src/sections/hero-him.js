/**
 * Him, in the new Hero (src/sections/hero-layers.js): one canvas that draws
 *
 *   the step      the scroll's own picture of him, whole;
 *   his look      over it, his head turned anywhere: he was drawn for the cells of
 *                 a grid only, but for each cell a small map says how every point
 *                 of him moves towards the next one (anim/flow.py). So the four
 *                 cells around a look are each moved to it, and then mixed: no
 *                 steps, and nothing seen double;
 *   his hand      where it rests on his chin (pack_arm.py): one picture of his
 *                 forearm over that, moved and never mixed, so that it glides;
 *   a clip        over that, while he waves or his glasses slip;
 *   seen          what is drawn by then, as a detector has it (hero-detector.js): he
 *                 tinted, with a line round him, and what he stands on grey.
 *
 * Without WebGL 2 the nearest cell has to do.
 */
import { looks } from '../character/cut.js';
import { Sheet } from '../character/sheet.js';

const QUAD = `#version 300 es
uniform vec4 box; // on the canvas, 0..1 from the top left: left, top, right, bottom
out vec2 v;
void main() {
  v = vec2(gl_VertexID & 1, gl_VertexID >> 1);
  vec2 p = mix(box.xy, box.zw, v);
  gl_Position = vec4(p.x * 2.0 - 1.0, 1.0 - p.y * 2.0, 0.0, 1.0);
}`;

const PLAIN = `#version 300 es
precision highp float;
uniform sampler2D pic;
in vec2 v;
out vec4 o;
void main() { o = texture(pic, v); }`;

const each = (f) => [0, 1, 2, 3].map(f).join('\n');
const LOOK = `#version 300 es
precision highp float;
precision highp sampler2DArray;
uniform sampler2D cell[4];
uniform sampler2D lid[4];
uniform sampler2DArray flow; // towards the next cell right (xy) and down (zw), in parts of the crop's width
uniform vec4 at[4]; // which cell, how much of it, and how far the look is from it
uniform vec4 eyes; // where the lids go in the crop
uniform vec3 size; // the crop in pixels, and the most a map can say
uniform bool blink;
uniform sampler2D arm; // his forearm, where it is a picture of its own
uniform vec4 armIn; // where that lies in the crop: left, top, right, bottom
uniform vec4 armAt; // its map, how far it goes across and down, and whether there is one
in vec2 v;
out vec4 o;

vec2 moved(vec2 p, vec4 a) {
  vec4 f = (texture(flow, vec3(p, a.x)) * 255.0 - 128.0) / 127.0 * size.z;
  return (f.xy * a.z + f.zw * a.w) * vec2(1.0, size.x / size.y);
}

// Catmull-Rom in nine reads: a picture moved by part of a pixel stays sharp
vec4 sharp(sampler2D s, vec2 p, vec2 n) {
  vec2 x = p * n, c = floor(x - 0.5) + 0.5, f = x - c;
  vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f);
  vec2 w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f), w = w1 + w2;
  vec2 a = (c - 1.0) / n, b = (c + w2 / w) / n, d = (c + 2.0) / n;
  vec4 r = texture(s, vec2(b.x, b.y)) * w.x * w.y
    + (texture(s, vec2(b.x, a.y)) * w0.y + texture(s, vec2(b.x, d.y)) * w3.y) * w.x
    + (texture(s, vec2(a.x, b.y)) * w0.x + texture(s, vec2(d.x, b.y)) * w3.x) * w.y
    + (texture(s, a) * w0.x + texture(s, vec2(d.x, a.y)) * w3.x) * w0.y
    + (texture(s, vec2(a.x, d.y)) * w0.x + texture(s, d) * w3.x) * w3.y;
  r = clamp(r, 0.0, 1.0);
  return vec4(min(r.rgb, r.a), r.a);
}

void main() {
  o = vec4(0.0);
${each((i) => `  if (at[${i}].y > 0.0) {
    vec2 p = v - moved(v - moved(v, at[${i}]), at[${i}]);
    vec2 e = (p - eyes.xy) / (eyes.zw - eyes.xy);
    bool on = blink && all(greaterThan(e, vec2(0.0))) && all(lessThan(e, vec2(1.0)));
    o += at[${i}].y * (on ? sharp(lid[${i}], e, size.xy * (eyes.zw - eyes.xy)) : sharp(cell[${i}], p, size.xy));
  }`)}
  if (armAt.w > 0.0) {
    vec2 p = (v - moved(v - moved(v, armAt), armAt) - armIn.xy) / (armIn.zw - armIn.xy);
    if (all(greaterThan(p, vec2(0.0))) && all(lessThan(p, vec2(1.0)))) {
      vec4 a = sharp(arm, p, size.xy * (armIn.zw - armIn.xy));
      o = a + o * (1.0 - a.a);
    }
  }
}`;

// As far as the scan has come: what is him in a colour of its own, with a smooth line round it. The line is where the
// picture's own coverage, a little blurred so single hairs don't count, passes one half: it fits him whatever he does.
const SEEN = `#version 300 es
precision highp float;
uniform sampler2D pic; // the canvas as drawn (its own way up), with its smaller copies
uniform sampler2D mask; // which of it is him, where there is more than him
uniform vec2 band; // from, to: 0..1 of the canvas from the top
uniform vec2 size;
uniform bool masked;
in vec2 v;
out vec4 o;
float him(vec2 p, float soft) {
  float a = textureLod(pic, vec2(p.x, 1.0 - p.y), soft).a;
  return masked ? a * textureLod(mask, p, soft).a : a;
}
void main() {
  o = texture(pic, vec2(v.x, 1.0 - v.y));
  if (v.y < band.x || v.y > band.y) return;
  vec2 d = 1.5 / size;
  float a = him(v, 0.0), s = him(v, 2.6);
  vec2 g = vec2(him(v + vec2(d.x, 0.0), 2.6) - him(v - vec2(d.x, 0.0), 2.6), him(v + vec2(0.0, d.y), 2.6) - him(v - vec2(0.0, d.y), 2.6)) / 3.0;
  float wide = size.y / 900.0; // of the line, half of it, in pixels
  float line = (1.0 - smoothstep(wide - 0.6, wide + 0.6, abs(s - 0.5) / max(length(g), 0.012))) * step(0.03, s);
  float grey = dot(o.rgb, vec3(0.299, 0.587, 0.114));
  vec3 his = mix(vec3(grey), vec3(0.024, 0.80, 0.61) * (0.35 + 0.9 * grey) * o.a, 0.62);
  o.rgb = mix(vec3(grey * 0.62), his, a / max(o.a, 0.004) * step(0.004, o.a));
  o = mix(o, vec4(0.533, 1.0, 0.882, 1.0), line * 0.95);
}`;

const KEEP = 40; // pictures kept on the graphics card

export class Him {
  constructor(canvas, info) {
    this.canvas = canvas;
    this.info = info;
    this.flows = {};
    this.masks = {}; // place -> which of its picture is him, where that is not all of it
    this.seen = null; // { from, to, place } while a detector looks
    this.gl = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: 'high-performance' });
    if (!this.gl) this.flat = canvas.getContext('2d');
    else this.begin();
    this.lost = (e) => e.preventDefault();
    this.back = () => {
      this.begin();
      for (const [k, f] of Object.entries(this.flows)) this.map(k, f);
      this.onback?.();
    };
    canvas.addEventListener('webglcontextlost', this.lost);
    canvas.addEventListener('webglcontextrestored', this.back);
  }

  begin() {
    const { gl } = this;
    this.pics = new Map();
    this.maps = {};
    this.base = null;
    this.sheet = new Sheet(gl, this.info.width, this.tall);
    const make = (src) => {
      const p = gl.createProgram();
      for (const [type, text] of [[gl.VERTEX_SHADER, QUAD], [gl.FRAGMENT_SHADER, src]]) {
        const s = gl.createShader(type);
        gl.shaderSource(s, text);
        gl.compileShader(s);
        gl.attachShader(p, s);
      }
      gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p) || gl.getAttachedShaders(p).map((s) => gl.getShaderInfoLog(s)).join('\n'));
      const u = {};
      for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) {
        const { name } = gl.getActiveUniform(p, i);
        u[name.replace('[0]', '')] = gl.getUniformLocation(p, name);
      }
      return { p, u };
    };
    this.plain = make(PLAIN);
    this.looks = make(LOOK);
    this.sight = make(SEEN);
    this.copy = null;
    gl.bindVertexArray(gl.createVertexArray());
    gl.useProgram(this.looks.p);
    gl.uniform1iv(this.looks.u.cell, [0, 1, 2, 3]);
    gl.uniform1iv(this.looks.u.lid, [4, 5, 6, 7]);
    gl.uniform1i(this.looks.u.flow, 8);
    gl.uniform1i(this.looks.u.arm, 9);
  }

  /** How high the picture is, in the units of info.width. */
  get tall() {
    return this.info.height ?? (this.info.width * 9) / 16;
  }

  /** A step's picture as a list of parts (src/character/sheet.js): it may come whole. */
  parts(base) {
    return Array.isArray(base) ? base : [{ x: 0, y: 0, w: this.info.width, h: this.tall, pic: base }];
  }

  /** A place's maps: { width, height, data } with one layer after the other, and the most they say. */
  map(place, f) {
    this.flows[place] = f;
    const { gl } = this;
    if (!gl) return;
    const t = gl.createTexture();
    gl.activeTexture(gl.TEXTURE8);
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
    gl.texImage3D(gl.TEXTURE_2D_ARRAY, 0, gl.RGBA8, f.width, f.height, f.count, 0, gl.RGBA, gl.UNSIGNED_BYTE, f.data);
    this.soft(gl.TEXTURE_2D_ARRAY);
    this.maps[place] = t;
  }

  soft(kind) {
    const { gl } = this;
    for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(kind, k, gl.LINEAR);
    for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(kind, k, gl.CLAMP_TO_EDGE);
  }

  /** Binds a picture, sending it to the graphics card if it is not there yet. */
  bind(unit, pic) {
    const { gl, pics } = this;
    gl.activeTexture(gl.TEXTURE0 + unit);
    let t = pics.get(pic);
    if (t) pics.delete(pic);
    else {
      t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, pic);
      this.soft(gl.TEXTURE_2D);
    }
    gl.bindTexture(gl.TEXTURE_2D, t);
    pics.set(pic, t);
    if (pics.size > KEEP) {
      const [old, gone] = pics.entries().next().value;
      gl.deleteTexture(gone);
      pics.delete(old);
    }
  }

  box(prog, [x, y, w, h]) {
    const W = this.info.width;
    const H = this.tall;
    this.gl.uniform4f(prog.u.box, x / W, y / H, (x + w) / W, (y + h) / H);
  }

  quad() {
    this.gl.drawArrays(this.gl.TRIANGLE_STRIP, 0, 4);
  }

  /**
   * base: the step's picture, or the parts of it that hold something. look: { place, x, y (-1..1), crops, lid, arm, hand } or null.
   * clip: { pic, move, mix } or null. by, to: on the way from that picture to another (src/character/sheet.js), and nothing over it.
   */
  draw(base, look, clip, to = null, by = null) {
    if (!base && !this.base) return;
    if (this.flat) return this.drawFlat(by?.share >= 0.5 ? to : base, look, clip);
    const { gl, plain, looks } = this;
    if (gl.isContextLost()) return;
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    if (by) {
      this.whole = this.parts((this.base = by.share >= 0.5 ? to : base));
      this.sheet.mix(base, to, by);
    } else {
      if (base && base !== this.base) this.whole = this.parts((this.base = base));
      this.sheet.draw((this.whole ??= this.parts(this.base)));
    }
    if (look) this.drawLook(looks, look);
    if (clip) {
      gl.useProgram(plain.p);
      this.bind(0, clip.pic);
      this.box(plain, clip.move);
      gl.enable(gl.BLEND); // put in its place, not laid over it
      gl.blendColor(0, 0, 0, clip.mix);
      gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE_MINUS_CONSTANT_ALPHA);
      this.quad();
    }
    if (this.seen) this.drawSeen(this.sight, this.seen);
  }

  drawSeen({ p, u }, { from, to, place }) {
    const { gl, canvas, masks } = this;
    const small = (t, first) => {
      gl.generateMipmap(gl.TEXTURE_2D);
      if (!first) return;
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    };
    gl.disable(gl.BLEND);
    gl.useProgram(p);
    const mask = masks[place];
    if (mask) {
      const known = this.pics.has(mask);
      this.bind(1, mask);
      if (!known) small(mask, true);
    }
    gl.activeTexture(gl.TEXTURE0);
    const first = !this.copy;
    this.copy ??= gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.copy);
    if (first) this.soft(gl.TEXTURE_2D);
    gl.copyTexImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 0, 0, canvas.width, canvas.height, 0);
    small(this.copy, first);
    gl.uniform1i(u.pic, 0);
    gl.uniform1i(u.mask, mask ? 1 : 0);
    gl.uniform1i(u.masked, mask ? 1 : 0);
    gl.uniform2f(u.band, from, to);
    gl.uniform2f(u.size, canvas.width, canvas.height);
    gl.uniform4f(u.box, 0, 0, 1, 1);
    this.quad();
  }

  drawLook({ p, u }, { place, x, y, crops, lid, arm, hand }) {
    const { gl, info, maps } = this;
    const { gx, gy, places } = info.look;
    const { move, eyes } = places[place];
    if (!maps[place]) return;
    const ease = (t) => ((t = Math.min(Math.max((t - 0.15) / 0.7, 0), 1)), t * t * (3 - 2 * t));
    const c = ((x + 1) / 2) * (gx - 1);
    const r = ((y + 1) / 2) * (gy - 1);
    const i = Math.min(Math.floor(c), gx - 2);
    const j = Math.min(Math.floor(r), gy - 2);
    const a = ease(c - i);
    const b = ease(r - j);
    let around = [[0, 0, (1 - a) * (1 - b)], [1, 0, a * (1 - b)], [0, 1, (1 - a) * b], [1, 1, a * b]].map(([k, l, w]) => ({ n: (j + l) * gx + i + k, w, dx: c - i - k, dy: r - j - l }));
    around = around.filter((k) => k.w > 0.001 && crops[k.n]);
    const all = around.reduce((s, k) => s + k.w, 0);
    if (!all) return;
    const shut = lid && around.every((k) => crops[gx * gy * lid + k.n]);
    gl.useProgram(p);
    const at = new Float32Array(16);
    around.forEach((k, m) => at.set([k.n, k.w / all, k.dx, k.dy], m * 4));
    for (let m = 0; m < 4; m++) {
      const k = around[m] ?? around[0];
      this.bind(m, crops[k.n]);
      this.bind(4 + m, shut ? crops[gx * gy * lid + k.n] : crops[k.n]);
    }
    gl.activeTexture(gl.TEXTURE8);
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, maps[place]);
    gl.uniform4fv(u.at, at);
    gl.uniform4f(u.eyes, (eyes[0] - move[0]) / move[2], (eyes[1] - move[1]) / move[3], (eyes[0] + eyes[2] - move[0]) / move[2], (eyes[1] + eyes[3] - move[1]) / move[3]);
    gl.uniform3f(u.size, move[2], move[3], this.flows[place].most);
    gl.uniform1i(u.blink, shut ? 1 : 0);
    if (arm) {
      const [l, t, w, h] = places[place].arm;
      this.bind(9, arm);
      gl.uniform4f(u.armIn, l / move[2], t / move[3], (l + w) / move[2], (t + h) / move[3]);
      gl.uniform4f(u.armAt, gx * gy, hand.x, hand.y, 1);
    } else gl.uniform4f(u.armAt, 0, 0, 0, 0);
    this.box({ u }, move);
    this.quad();
  }

  drawFlat(base, look, clip) {
    const { flat: g, canvas, info } = this;
    const { width: w, height: h } = canvas;
    if (base) this.base = base;
    const parts = this.parts(this.base);
    if (!parts.every(({ pic }) => pic.width)) return; // let go of meanwhile: what is on the canvas stays
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, w, h);
    g.scale(w / info.width, w / info.width);
    for (const p of parts) g.drawImage(p.pic, p.x, p.y, p.w, p.h);
    if (look) {
      const { gx, gy, places } = info.look;
      const { move, eyes } = places[look.place];
      const n = Math.round(((look.y + 1) / 2) * (gy - 1)) * gx + Math.round(((look.x + 1) / 2) * (gx - 1));
      const shut = look.lid && look.crops[gx * gy * look.lid + n];
      for (const [pic, r] of [[look.crops[n], move], [shut, eyes]]) {
        if (!pic) continue;
        g.clearRect(...r);
        g.drawImage(pic, ...r);
      }
      const { arm } = places[look.place];
      if (look.arm) g.drawImage(look.arm, move[0] + arm[0], move[1] + arm[1], arm[2], arm[3]);
    }
    if (clip && clip.mix > 0.5) {
      g.clearRect(...clip.move);
      g.drawImage(clip.pic, ...clip.move);
    }
  }

  dispose() {
    this.canvas.removeEventListener('webglcontextlost', this.lost);
    this.canvas.removeEventListener('webglcontextrestored', this.back);
    this.gl?.getExtension('WEBGL_lose_context')?.loseContext();
  }
}

/** The maps of a look, `count` of them, one layer after the other; most: how far they go. */
export async function readMaps(url, count, most) {
  const { width, height, data } = await looks(await (await fetch(url)).blob());
  return { width, height: height / count, count, data, most };
}
