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
 * A part is { x, y, w, h, pic }: where it lies in the picture, and its pixels
 * (an ImageBitmap; it may have fewer pixels than its place is wide).
 */

const QUAD = `#version 300 es
uniform vec4 box; // in the picture, 0..1 from the top left: left, top, right, bottom
out vec2 v;
void main() {
  v = mix(box.xy, box.zw, vec2(gl_VertexID & 1, gl_VertexID >> 1));
  gl_Position = vec4(v.x * 2.0 - 1.0, 1.0 - v.y * 2.0, 0.0, 1.0);
}`;

const SHOW = `#version 300 es
precision highp float;
uniform sampler2D pic;
uniform vec4 within; // the middle of the part's outermost pixels: beyond it lies what an earlier picture left
in vec2 v;
out vec4 o;
void main() { o = texture(pic, clamp(v, within.xy, within.zw)); }`;

/** The picture on the graphics card, in someone's WebGL 2. */
export class Sheet {
  /** w, h: the picture's size, in the units its parts are given in. */
  constructor(gl, w, h) {
    Object.assign(this, { gl, w, h, parts: [], texture: null });
    const p = (this.program = gl.createProgram());
    for (const [type, text] of [[gl.VERTEX_SHADER, QUAD], [gl.FRAGMENT_SHADER, SHOW]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, text);
      gl.compileShader(s);
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p) || 'sheet: no program');
    this.box = gl.getUniformLocation(p, 'box');
    this.within = gl.getUniformLocation(p, 'within');
  }

  /** The next picture: its parts are sent, each to its own place. */
  put(parts) {
    const { gl } = this;
    this.parts = parts;
    if (!parts.length) return;
    gl.activeTexture(gl.TEXTURE0);
    if (!this.texture) {
      this.fine = parts[0].pic.width / parts[0].w;
      this.texture = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, this.texture);
      gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, Math.round(this.w * this.fine), Math.round(this.h * this.fine));
      for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR);
      for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
    } else gl.bindTexture(gl.TEXTURE_2D, this.texture);
    for (const { x, y, pic } of parts) gl.texSubImage2D(gl.TEXTURE_2D, 0, Math.round(x * this.fine), Math.round(y * this.fine), gl.RGBA, gl.UNSIGNED_BYTE, pic);
  }

  /** Over the whole canvas, which is empty before. */
  draw() {
    const { gl, w: W, h: H } = this;
    gl.disable(gl.BLEND);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    if (!this.parts.length) return;
    gl.useProgram(this.program);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    const half = 0.5 / this.fine;
    for (const { x, y, w, h } of this.parts) {
      gl.uniform4f(this.box, x / W, y / H, (x + w) / W, (y + h) / H);
      gl.uniform4f(this.within, (x + half) / W, (y + half) / H, (x + w - half) / W, (y + h - half) / H);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
  }
}

/** A canvas that shows such pictures and nothing else. Without WebGL 2 it draws them on the processor. */
export class Pane {
  /** onback: the graphics card was lost and is here again: the picture is wanted once more. */
  constructor(canvas, w, h, onback) {
    Object.assign(this, { canvas, w, h });
    this.gl = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: 'high-performance' });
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

  draw(parts) {
    const { gl, flat, canvas } = this;
    if (flat) {
      const s = canvas.width / this.w;
      flat.clearRect(0, 0, canvas.width, canvas.height);
      for (const { x, y, w, h, pic } of parts) flat.drawImage(pic, x * s, y * s, w * s, h * s);
      return;
    }
    if (gl.isContextLost()) return;
    gl.viewport(0, 0, canvas.width, canvas.height);
    this.sheet.put(parts);
    this.sheet.draw();
  }

  dispose() {
    if (!this.gl) return;
    this.canvas.removeEventListener('webglcontextlost', this.lost);
    this.canvas.removeEventListener('webglcontextrestored', this.back);
    this.gl.getExtension('WEBGL_lose_context')?.loseContext();
  }
}
