/**
 * The thrown résumé: from the shape it has as it leaves his fingers to a flat page
 * in front of you. He is pictures; the sheet is his only up to that moment
 * (flight.json, anim/page_contact.py: where it is, how it is turned and bent, how
 * fast it goes). From there it is drawn here, in the same camera, so nothing jumps.
 *
 * It keeps its speed at first and is slowed by the air, comes at you, turns its
 * face to you and straightens, and lies still exactly on the rectangle it is given.
 */
const FLY = 0.84; // s it is in the air
const PAPER = 0.283; // its length, in his measure

const VERTEX = `#version 300 es
in vec4 at; // on the screen (-1..1) by how far away it is, and that
in vec2 uv;
in vec3 n;
out vec2 v;
out vec3 face;
void main() { v = uv; face = n; gl_Position = vec4(at.xy, 0.0, at.w); }`;
const FRAGMENT = `#version 300 es
precision highp float;
uniform sampler2D print;
uniform vec3 glow;
in vec2 v;
in vec3 face;
out vec4 o;
void main() {
  vec3 n = normalize(face) * (gl_FrontFacing ? 1.0 : -1.0);
  float key = max(dot(n, normalize(vec3(-0.75, 0.65, 0.85))), 0.0);
  float flat_ = 0.85 / length(vec3(0.75, 0.65, 0.85)); // what a page that faces you gets of it
  float lit = clamp(0.56 + 0.44 * key / flat_, 0.0, 1.06);
  vec3 ink = gl_FrontFacing ? texture(print, v).rgb : vec3(0.93);
  o = vec4(min(pow(pow(ink, vec3(2.2)) * lit * glow, vec3(1.0 / 2.2)), 1.0), 1.0);
}`;

const soft = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * t * (10 - 15 * t + 6 * t * t);
};

export class Sheet {
  /** info: flight.json; f: the camera (px to one em, times its length); mid: its middle, em from the card's foot; print: the page's picture. */
  constructor(info, view, print) {
    const { grid: [w, h], size, bent } = info;
    Object.assign(this, { info, view, e: null, w, h });
    this.canvas = Object.assign(document.createElement('canvas'), { className: 'ct-fly' });
    this.canvas.setAttribute('aria-hidden', 'true');
    const gl = (this.gl = this.canvas.getContext('webgl2', { alpha: true, antialias: true, premultipliedAlpha: true }));
    if (!gl) return;
    // (from its foot up, as it was bent: a row of w points after the other)
    this.flat = Float32Array.from({ length: w * h * 3 }, (_, i) => [((((i / 3) | 0) % w) / (w - 1) - 0.5) * size[0], (((i / 3 / w) | 0) / (h - 1) - 0.5) * size[1], 0][i % 3]);
    this.bent = Float32Array.from(bent);
    const R = info.turn; // columns: along its width, up its length, out of its face
    const cos = Math.min(1, Math.max(-1, (R[0][0] + R[1][1] + R[2][2] - 1) / 2));
    const axis = [R[2][1] - R[1][2], R[0][2] - R[2][0], R[1][0] - R[0][1]];
    const long = Math.hypot(...axis) || 1;
    this.turn = { by: Math.acos(cos), axis: axis.map((x) => x / long) };
    this.begin(print);
  }

  begin(print) {
    const { gl, w, h } = this;
    const p = gl.createProgram();
    for (const [type, text] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, text);
      gl.compileShader(s);
      gl.attachShader(p, s);
    }
    ['at', 'uv', 'n'].forEach((n, i) => gl.bindAttribLocation(p, i, n));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    gl.useProgram(p);
    this.glow = gl.getUniformLocation(p, 'glow');
    gl.bindVertexArray(gl.createVertexArray());
    const buffer = (i, n, data) => {
      const b = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, b);
      gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW);
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, n, gl.FLOAT, false, 0, 0);
      return b;
    };
    const uv = Float32Array.from({ length: w * h * 2 }, (_, i) => (i % 2 ? 1 - ((i / 2 / w) | 0) / (h - 1) : (((i / 2) | 0) % w) / (w - 1)));
    this.at = new Float32Array(w * h * 4);
    this.n = new Float32Array(w * h * 3);
    this.pts = new Float32Array(w * h * 3);
    this.buffers = [buffer(0, 4, this.at), buffer(2, 3, this.n)];
    buffer(1, 2, uv);
    const tri = [];
    for (let j = 0; j < h - 1; j++) for (let i = 0; i < w - 1; i++) {
      const a = j * w + i;
      tri.push(a, a + 1, a + w, a + 1, a + w + 1, a + w);
    }
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, Uint16Array.from(tri), gl.STATIC_DRAW);
    this.count = tri.length;
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, print);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
    const more = gl.getExtension('EXT_texture_filter_anisotropic');
    if (more) gl.texParameteri(gl.TEXTURE_2D, more.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(more.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
  }

  /** foot: the foot of the card's left edge on the screen, px; em: px; to: where it is to lie (a rectangle), px. */
  throw_(foot, em, to) {
    const { info, view } = this;
    Object.assign(this, {
      e: 0,
      f: view.f * em,
      mid: [foot[0] + view.mid[0] * em, foot[1] + view.mid[1] * em],
      from: [foot[0] + info.at[0] * em, foot[1] + info.at[1] * em],
      v: info.speed.map((x) => x * em * FLY * 0.55),
      to: [to.left + to.width / 2, to.top + to.height / 2],
      near: (view.f * em * PAPER) / to.height,
    });
  }

  /** s seconds on; true once it lies there. */
  step(s) {
    this.e = Math.min(1, this.e + s / FLY);
    this.draw();
    return this.e >= 1;
  }

  /** Where every point of it is, by how far it has come. */
  place() {
    const { e, f, mid, from, to, v, near, info, turn, flat, bent, at, n, pts, w, h } = this;
    const W = innerWidth;
    const H = innerHeight;
    const a = 2 * e ** 3 - 3 * e ** 2 + 1;
    const b = e ** 3 - 2 * e ** 2 + e;
    const x = from[0] * a + v[0] * b + to[0] * (1 - a);
    const y = from[1] * a + v[1] * b + to[1] * (1 - a);
    const far = Math.exp(Math.log(info.away) + (Math.log(near) - Math.log(info.away)) * soft(0.02, 1, e));
    const X = ((x - mid[0]) / f) * far;
    const Y = -((y - mid[1]) / f) * far;
    const curl = Math.exp(-5 * e) * (1 - e);
    // what is left of its turn, about the one axis
    const t = turn.by * (1 - e) ** 2.2;
    const [ax, ay, az] = turn.axis;
    const [c, s] = [Math.cos(t), Math.sin(t)];
    const k = 1 - c;
    const R = [c + ax * ax * k, ax * ay * k - az * s, ax * az * k + ay * s, ay * ax * k + az * s, c + ay * ay * k, ay * az * k - ax * s, az * ax * k - ay * s, az * ay * k + ax * s, c + az * az * k];
    for (let i = 0; i < w * h; i++) {
      const p = flat[3 * i] + bent[3 * i] * curl;
      const q = flat[3 * i + 1] + bent[3 * i + 1] * curl;
      const r = flat[3 * i + 2] + bent[3 * i + 2] * curl;
      pts[3 * i] = X + R[0] * p + R[1] * q + R[2] * r;
      pts[3 * i + 1] = Y + R[3] * p + R[4] * q + R[5] * r;
      const z = far - (R[6] * p + R[7] * q + R[8] * r);
      pts[3 * i + 2] = -z;
      // (times how far away it is: the graphics card divides by it, and so the print lies right on a sheet seen from the side)
      at[4 * i] = ((mid[0] / W) * 2 - 1) * z + (pts[3 * i] * f * 2) / W;
      at[4 * i + 1] = (1 - (mid[1] / H) * 2) * z + (pts[3 * i + 1] * f * 2) / H;
      at[4 * i + 3] = z;
    }
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      const g = (p, q) => 3 * (Math.min(h - 1, Math.max(0, q)) * w + Math.min(w - 1, Math.max(0, p)));
      const [l, r, d, u] = [g(i - 1, j), g(i + 1, j), g(i, j - 1), g(i, j + 1)];
      const A = [0, 1, 2].map((m) => pts[r + m] - pts[l + m]);
      const B = [0, 1, 2].map((m) => pts[u + m] - pts[d + m]);
      n.set([A[1] * B[2] - A[2] * B[1], A[2] * B[0] - A[0] * B[2], A[0] * B[1] - A[1] * B[0]], 3 * (j * w + i));
    }
  }

  draw() {
    const { gl } = this;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const [W, H] = [Math.round(innerWidth * dpr), Math.round(innerHeight * dpr)];
    if (this.canvas.width !== W || this.canvas.height !== H) [this.canvas.width, this.canvas.height] = [W, H];
    this.place();
    gl.viewport(0, 0, W, H);
    gl.clear(gl.COLOR_BUFFER_BIT);
    [this.at, this.n].forEach((data, i) => {
      gl.bindBuffer(gl.ARRAY_BUFFER, this.buffers[i]);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, data);
    });
    // (in the hall's light, as he held it; by the time it is there, as white as the page)
    const his = 1 - soft(0, 0.5, this.e);
    gl.uniform3fv(this.glow, (this.info.glow ?? [1, 1, 1]).map((g) => 1 + (g - 1) * his));
    gl.drawElements(gl.TRIANGLES, this.count, gl.UNSIGNED_SHORT, 0);
  }

  clear() {
    const { gl } = this;
    this.e = null;
    gl.clear(gl.COLOR_BUFFER_BIT);
  }

  dispose() {
    this.canvas.remove();
    this.gl?.getExtension('WEBGL_lose_context')?.loseContext();
  }
}
