/**
 * A big see-through picture, drawn again and again (the Hero's steps), of
 * which only the parts that hold something go to the graphics card.
 *
 * He fills a third of his picture, and what passes in front of him a fifth.
 * Nothing costs as much to send as something, 8 MB a picture at 1920 x 1080,
 * and a computer without a graphics card of its own sends it through the same
 * memory everything else is using: on those the Hero's scroll dropped
 * pictures. Where the parts are is measured when the pictures are published
 * (scripts/lib/filled.mjs); each has a rim of nothing, so what is drawn is the
 * same as from the whole picture.
 *
 * It can also draw what lies between two such pictures. Where every point of
 * the first goes on the way to the second was worked out beforehand (a small
 * map, scripts/hero_between.py): both are moved to where their points are by
 * then, and mixed. So a scroll that runs out does so in the smallest steps,
 * not a picture at a time.
 *
 * A part is { x, y, w, h, pic }: where it lies in the picture, and its pixels
 * (an ImageBitmap, or a Raw of cut.js; it may have fewer pixels than its place is wide).
 */

const QUAD = `#version 300 es
uniform vec4 box; // in the picture, 0..1 from the top left: left, top, right, bottom
out vec2 v;
void main() {
  v = mix(box.xy, box.zw, vec2(gl_VertexID & 1, gl_VertexID >> 1));
  gl_Position = vec4(v.x * 2.0 - 1.0, 1.0 - v.y * 2.0, 0.0, 1.0);
}`;

/** What a dot is, by the order its bytes came in (Raw, cut.js): [red and blue change places, there are no holes]. */
const RIGHT = `vec4 right(vec4 c, bvec2 how) { if (how.x) c = c.bgra; if (how.y) c.a = 1.0; return c; }`;
const how = (order = '') => [+order.startsWith('B'), +order.endsWith('X')];

const SHOW = `#version 300 es
precision highp float;
uniform bvec2 how;
uniform sampler2D pic;
uniform vec4 within; // the middle of the part's outermost pixels: beyond it lies what an earlier picture left
in vec2 v;
out vec4 o;
${RIGHT}
void main() { o = right(texture(pic, clamp(v, within.xy, within.zw)), how); }`;

const MOST = 4; // parts a picture may have, to be moved (scripts/lib/filled.mjs makes three at most)
const BETWEEN = `#version 300 es
precision highp float;
uniform sampler2D from;
uniform sampler2D to;
uniform sampler2D map; // where each point of \`from\` is in \`to\`: 128 where it stays, 255 as far as it says
uniform vec2 most; // that far, in parts of the picture
uniform float along; // how much of the way
uniform float share; // how much of \`to\` is seen
uniform vec4 inFrom[${MOST}]; // the parts' outermost pixels
uniform vec4 inTo[${MOST}];
uniform bvec2 howFrom;
uniform bvec2 howTo;
in vec2 v;
out vec4 o;
${RIGHT}
vec2 goes(vec2 p) { return (texture(map, p).rg * 255.0 - 128.0) / 127.0 * most; }
vec4 seen(sampler2D s, vec4 parts[${MOST}], vec2 p, bvec2 how) {
  for (int i = 0; i < ${MOST}; i++) if (all(greaterThanEqual(p, parts[i].xy)) && all(lessThanEqual(p, parts[i].zw))) return right(texture(s, p), how);
  return vec4(0.0);
}
void main() {
  vec2 a = v - along * goes(v);
  a = v - along * goes(a);
  vec2 way = goes(a);
  a = v - along * way;
  o = vec4(0.0);
  if (share < 1.0) o += (1.0 - share) * seen(from, inFrom, a, howFrom);
  if (share > 0.0) o += share * seen(to, inTo, a + way, howTo);
}`;

/** The picture on the graphics card, in someone's WebGL 2. */
export class Sheet {
  /** w, h: the picture's size, in the units its parts are given in. */
  constructor(gl, w, h) {
    Object.assign(this, { gl, w, h, slots: [], map: null });
    this.whole = this.program(SHOW);
    this.warp = this.program(BETWEEN); // (made while the first picture is up: whoever asks for its uniforms waits till it is)
    this.whole.sure();
  }

  program(text) {
    const { gl } = this;
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, QUAD], [gl.FRAGMENT_SHADER, text]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    let made = false;
    const sure = () => {
      if (!made && !gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p) || 'sheet: no program');
      made = true;
    };
    return new Proxy({ p, sure }, { get: (o, k) => (k in o ? o[k] : (sure(), (o[k] = gl.getUniformLocation(p, k)))) });
  }

  texture(w, h, kind) {
    const { gl } = this;
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texStorage2D(gl.TEXTURE_2D, 1, kind, w, h);
    for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR);
    for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
    return t;
  }

  /** A picture is sent, each part to its own place, unless it is there: two are kept. other: the one that has to stay. -> its slot */
  put(parts, other = null) {
    const { gl, slots } = this;
    const has = slots.find((s) => s.parts === parts);
    if (has) return has;
    const slot = slots.length < 2 ? (slots[slots.length] = {}) : slots.find((s) => s.parts !== other && s !== this.last) ?? slots.find((s) => s.parts !== other);
    slot.parts = parts;
    if (!parts.length) return slot;
    gl.activeTexture(gl.TEXTURE0);
    const fine = Math.round((parts[0].pic.width / parts[0].w) * 12) / 12; // (a small first picture has fewer pixels than the real one)
    slot.fine = fine;
    slot.how = how(parts[0].pic.order);
    slot.sizes ??= {};
    if (!slot.sizes[fine]) slot.sizes[fine] = this.texture(Math.round(this.w * fine), Math.round(this.h * fine), gl.RGBA8);
    else gl.bindTexture(gl.TEXTURE_2D, slot.sizes[fine]);
    slot.texture = slot.sizes[fine];
    for (const { x, y, pic } of parts) {
      const at = [gl.TEXTURE_2D, 0, Math.round(x * fine), Math.round(y * fine)];
      if (pic.data) gl.texSubImage2D(...at, pic.width, pic.height, gl.RGBA, gl.UNSIGNED_BYTE, pic.data);
      else if (pic.data === undefined) gl.texSubImage2D(...at, gl.RGBA, gl.UNSIGNED_BYTE, pic); // (null: a Raw let go of)
    }
    return slot;
  }

  /** A part's outermost pixels, their middles: beyond lies what an earlier picture left. (Not where the picture itself ends: that goes on.) */
  within({ x, y, w, h }, { fine }, on = false) {
    const { w: W, h: H } = this;
    const half = 0.5 / fine;
    const end = (at, all, v, far) => (on && Math.abs(at - all) < 1 ? far : v);
    return [end(x, 0, (x + half) / W, -9), end(y, 0, (y + half) / H, -9), end(x + w, W, (x + w - half) / W, 9), end(y + h, H, (y + h - half) / H, 9)];
  }

  /**
   * On the way from picture a to picture b. by: { map (gx * gy * 2 bytes), gx, gy, most (in the picture's units), along, share };
   * share 0 or 1: only one of them is seen (the other may not be here yet).
   */
  mix(a, b, by) {
    const { gl, w: W, h: H } = this;
    gl.disable(gl.BLEND);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    const one = by.share < 1 && this.put(a, b);
    const two = by.share > 0 && this.put(b, a);
    const from = one?.texture ? one : two;
    const to = two?.texture ? two : one;
    this.last = by.share < 0.5 ? one || two : two || one;
    const parts = [...(one ? a : []), ...(two ? b : [])];
    if (!parts.length) return;
    const u = this.warp;
    gl.useProgram(u.p);
    gl.activeTexture(gl.TEXTURE2);
    this.map ??= this.texture(by.gx, by.gy, gl.RG8);
    gl.bindTexture(gl.TEXTURE_2D, this.map);
    if (this.said !== by.map) {
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, by.gx, by.gy, gl.RG, gl.UNSIGNED_BYTE, (this.said = by.map));
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
    }
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, to.texture);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, from.texture);
    gl.uniform1i(u.from, 0);
    gl.uniform1i(u.to, 1);
    gl.uniform1i(u.map, 2);
    gl.uniform2f(u.most, by.most / W, by.most / H);
    gl.uniform1f(u.along, by.along);
    gl.uniform1f(u.share, by.share);
    gl.uniform2i(u.howFrom, ...from.how);
    gl.uniform2i(u.howTo, ...to.how);
    const all = (list, slot) => new Float32Array(Array.from({ length: MOST }, (_, i) => (slot && list[i] ? this.within(list[i], slot, true) : [9, 9, -9, -9])).flat());
    gl.uniform4fv(u.inFrom, all(a, one));
    gl.uniform4fv(u.inTo, all(b, two));
    // As far as either can get to.
    const far = by.most;
    const lim = (v) => Math.max(0, Math.min(1, v));
    gl.uniform4f(u.box, lim((Math.min(...parts.map((q) => q.x)) - far) / W), lim((Math.min(...parts.map((q) => q.y)) - far) / H), lim((Math.max(...parts.map((q) => q.x + q.w)) + far) / W), lim((Math.max(...parts.map((q) => q.y + q.h)) + far) / H));
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  /** A picture as it is, over the whole canvas, which is empty before. */
  draw(parts) {
    const { gl, w: W, h: H } = this;
    gl.disable(gl.BLEND);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    if (!parts.length) return;
    const slot = (this.last = this.put(parts));
    const u = this.whole;
    gl.useProgram(u.p);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, slot.texture);
    gl.uniform2i(u.how, ...slot.how);
    for (const q of parts) {
      gl.uniform4f(u.box, q.x / W, q.y / H, (q.x + q.w) / W, (q.y + q.h) / H);
      gl.uniform4f(u.within, ...this.within(q, slot));
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
  }
}

/** A canvas that shows such pictures and nothing else. Without WebGL 2 it draws them on the processor. */
export class Pane {
  /** onback: the graphics card was lost and is here again: the picture is wanted once more. */
  constructor(canvas, w, h, onback, { alpha = true } = {}) {
    Object.assign(this, { canvas, w, h });
    this.gl = canvas.getContext('webgl2', { alpha, premultipliedAlpha: true, antialias: false, powerPreference: 'high-performance' });
    if (!this.gl) return void (this.flat = canvas.getContext('2d', { willReadFrequently: true }));
    const begin = () => {
      this.gl.bindVertexArray(this.gl.createVertexArray());
      this.sheet = new Sheet(this.gl, w, h);
    };
    begin();
    this.lost = (e) => e.preventDefault();
    this.back = () => (begin(), onback());
    canvas.addEventListener('webglcontextlost', this.lost);
    canvas.addEventListener('webglcontextrestored', this.back);
  }

  /** by: on the way to another picture (`to`), as Sheet.mix has it. */
  draw(parts, to = null, by = null) {
    const { gl, flat, canvas } = this;
    if (flat) {
      if (by) parts = by.share >= 0.5 ? to : parts;
      const s = canvas.width / this.w;
      flat.clearRect(0, 0, canvas.width, canvas.height);
      for (const { x, y, w, h, pic } of parts) flat.drawImage(pic, x * s, y * s, w * s, h * s);
      return;
    }
    if (gl.isContextLost()) return;
    gl.viewport(0, 0, canvas.width, canvas.height);
    if (by) this.sheet.mix(parts, to, by);
    else this.sheet.draw(parts);
  }

  dispose() {
    if (!this.gl) return;
    this.canvas.removeEventListener('webglcontextlost', this.lost);
    this.canvas.removeEventListener('webglcontextrestored', this.back);
    this.gl.getExtension('WEBGL_lose_context')?.loseContext();
  }
}
