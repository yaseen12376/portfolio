/**
 * The live hero's renderer, built to look like Cycles' camera rather than a
 * game's: each displayed frame is the average of N renders (samples), as a
 * path tracer's pixel is, and each sample is drawn through
 *
 *  - a point of the pixel, taken from Cycles' own pixel filter (Blackman-
 *    Harris, 1.5 px wide, importance-sampled in x and y apart, as Cycles'
 *    filter table does), so edges and hair soften exactly as in the frames;
 *  - a point of the lens: the camera moves across its aperture (radius =
 *    focal length / 2 f-stop) and the view shifts so the focus plane stays
 *    put. Everything off that plane blurs by its true circle of confusion:
 *    the frames' depth of field (f/0.8 on the close-up), not an
 *    approximation of it.
 *
 * The samples add up in linear HDR: colour premultiplied by the figure's
 * coverage, alpha its transmittance (1 - coverage). Transmittance, because
 * alpha to coverage stores the fragment's alpha in the samples it covers: a
 * lash at 0.6 over the skin would read as 60% figure and let the plate
 * through. So every figure material writes alpha 0 by its blend state
 * (figureBlending), the clear writes 1, and coverage picks the samples. Then: Blender's own view transform (AgX, look 'AgX -
 * Punchy', baked to a 3D LUT on AgX's log2 shaper by agx_lut.py) and, in
 * display values, the figure over the plate (its frame rendered without
 * him), as the page draws it.
 *
 * The sample pattern is the same every frame, so a still pose is a still
 * image: no shimmer.
 *
 * Anything on LAYER_SPLATS (the Gaussian-splat hair) is not drawn in every
 * sample: half a million translucent splats sixteen times a frame cost more
 * than the rest of him together. It is drawn `splatPasses` times a frame
 * instead, each into a layer of its own (colour premultiplied, alpha its
 * transmittance) through that group's first sample's camera, tested against
 * the figure's depth from the same camera so the head hides the hair behind
 * it. Each sample of the group then takes the layer as it is accumulated:
 * colour + transmittance x sample. That is linear in the sample, so it is
 * the same as drawing the hair into each sample through the group's camera;
 * what fewer passes give up is only depth of field on the hair (passes lens
 * points instead of samples). splatPasses = samples is exact.
 *
 * `seen` is the machine view (src/character/seen.js): the same frame as a
 * detector's mask would show it. It needs the frame in a texture first (to
 * find the mask's edge), so it has passes of its own, made the first time
 * it is asked for; a frame without it is drawn exactly as before.
 */
import {
  AdditiveBlending,
  CustomBlending,
  Data3DTexture,
  DataTexture,
  HalfFloatType,
  LinearFilter,
  LinearSRGBColorSpace,
  NoColorSpace,
  NoToneMapping,
  NodeMaterial,
  NoBlending,
  OneFactor,
  PCFShadowMap,
  ZeroFactor,
  QuadMesh,
  RenderTarget,
  TextureLoader,
  Vector2,
  Vector3,
  WebGPURenderer,
} from 'three/webgpu';
import {
  Fn,
  abs,
  add,
  clamp,
  dot,
  float,
  interleavedGradientNoise,
  log2,
  max,
  min,
  mix,
  reference,
  renderGroup,
  screenCoordinate,
  select,
  smoothstep,
  texture,
  texture3D,
  uniform,
  uv,
  vec2,
  vec3,
  vec4,
  vogelDiskSample,
} from 'three/tsl';
import { bytes, quiet } from './quiet.js';

// ------------------------------------------------------------ sampling

// Ring frames the temporal output pass reads itself (render.js _ring).
const RING_DIRECT = 12;

/** Objects on this layer are drawn as a per-frame layer (see the header). */
export const LAYER_SPLATS = 1;

function halton(i, b) {
  let f = 1;
  let r = 0;
  while (i > 0) {
    f /= b;
    r += f * (i % b);
    i = Math.floor(i / b);
  }
  return r;
}

/** Inverse CDF of Cycles' Blackman-Harris filter over [-w/2, w/2]. */
function filterTable(width = 1.5, n = 2048) {
  const cdf = new Float64Array(n + 1);
  for (let i = 0; i < n; i++) {
    const v = (2 * Math.PI * (i + 0.5)) / n;
    const w = 0.35875 - 0.48829 * Math.cos(v) + 0.14128 * Math.cos(2 * v) - 0.01168 * Math.cos(3 * v);
    cdf[i + 1] = cdf[i] + w;
  }
  for (let i = 0; i <= n; i++) cdf[i] /= cdf[n];
  return (u) => {
    let lo = 0;
    let hi = n;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (cdf[mid] <= u) lo = mid;
      else hi = mid;
    }
    const t = (u - cdf[lo]) / Math.max(cdf[hi] - cdf[lo], 1e-12);
    return ((lo + t) / n - 0.5) * width;
  };
}

/** Shirley-Chiu concentric map of the unit square onto the unit disk. */
function disk(u, v) {
  const a = 2 * u - 1;
  const b = 2 * v - 1;
  if (a === 0 && b === 0) return [0, 0];
  let r;
  let phi;
  if (Math.abs(a) > Math.abs(b)) {
    r = a;
    phi = (Math.PI / 4) * (b / a);
  } else {
    r = b;
    phi = Math.PI / 2 - (Math.PI / 4) * (a / b);
  }
  return [r * Math.cos(phi), r * Math.sin(phi)];
}

function gcd(a, b) {
  return b ? gcd(b, a % b) : a;
}

/**
 * N samples: pixel offsets (px, Halton 2,3 through the filter), lens and
 * light points (unit disk). Lens and light each take a Fibonacci lattice,
 * the light's visited in a shuffled order so the two don't move together.
 * (Halton in high bases puts its first points on a line: at 16 samples a
 * catchlight came out as a row of dots.)
 */
export function samplePattern(n, filterWidth = 1.5) {
  const inv = filterTable(filterWidth);
  const phi = (Math.sqrt(5) - 1) / 2;
  const fib = (i, rot) => disk(((i + 0.5) / n + rot) % 1, (i * phi + 0.5 * rot) % 1);
  let stride = Math.max(1, Math.round(n * 0.382));
  while (gcd(stride, n) !== 1) stride++;
  const out = [];
  for (let i = 0; i < n; i++) {
    const k = i + 1; // skip the all-zero first Halton point
    out.push({
      px: [inv(halton(k, 2)), inv(halton(k, 3))],
      lens: fib(i, 0.0),
      light: fib((i * stride + 1) % n, 0.27),
    });
  }
  return out;
}

function halfToFloat(h) {
  const s = h & 0x8000 ? -1 : 1;
  const e = (h >> 10) & 0x1f;
  const f = h & 0x3ff;
  if (e === 0) return s * 2 ** -14 * (f / 1024);
  if (e === 31) return f ? NaN : s * Infinity;
  return s * 2 ** (e - 15) * (1 + f / 1024);
}

// ------------------------------------------------------------ LUT

export async function loadViewLUT(url = '/hero/live/agx_punchy') {
  const [meta, buf] = await Promise.all([
    quiet(url + '.json').then((r) => r.json()),
    bytes(url + '.bin'),
  ]);
  const n = meta.size;
  const t = new Data3DTexture(new Uint16Array(buf), n, n, n);
  t.type = HalfFloatType;
  t.minFilter = t.magFilter = LinearFilter;
  t.colorSpace = NoColorSpace;
  t.unpackAlignment = 1;
  t.generateMipmaps = false;
  t.needsUpdate = true;
  return { texture: t, ...meta };
}

// ------------------------------------------------------------ shadows

/** The sample being drawn: turns the shadow taps so the samples' taps differ. */
export const samplePass = uniform(0);

/**
 * three's PCF (5 taps on a disk turned by the pixel's noise), turned again
 * by the golden angle each sample: the same pixel in 16 samples sees 128
 * different taps, so the map's stairs average away instead of hatching.
 */
export const accumShadowFilter = Fn(({ depthTexture, shadowCoord, shadow, depthLayer }) => {
  const depthCompare = (uv, compare) => {
    let depth = texture(depthTexture, uv);
    if (depthTexture.isArrayTexture) depth = depth.depth(depthLayer);
    return depth.compare(compare);
  };
  const mapSize = reference('mapSize', 'vec2', shadow).setGroup(renderGroup);
  const radius = reference('radius', 'float', shadow).setGroup(renderGroup);
  const r = radius.div(mapSize.x);
  const phi = interleavedGradientNoise(screenCoordinate.xy).add(samplePass.mul(0.381966)).mul(6.28318530718);
  const taps = [];
  for (let i = 0; i < 8; i++) taps.push(depthCompare(shadowCoord.xy.add(vogelDiskSample(i, 8, phi).mul(r)), shadowCoord.z));
  return add(...taps).mul(1 / 8);
});

// ------------------------------------------------------------ renderer

/**
 * The blend state that makes a material write transmittance 0 where it
 * covers (see above): colour replaced (or added, for additive layers like
 * the cornea, which leave the transmittance as it is).
 */
export function figureBlending(m) {
  if (!m || m.colorWrite === false || m.isShadowMaterial) return; // the floor catcher stays off: the plates carry his shadow
  if (m.userData?.ownBlending) return; // splats.js: a true alpha blend, set there
  const additive = m.blending === AdditiveBlending;
  m.blending = CustomBlending;
  m.blendSrc = OneFactor;
  m.blendDst = additive ? OneFactor : ZeroFactor;
  m.blendSrcAlpha = ZeroFactor;
  m.blendDstAlpha = additive ? OneFactor : ZeroFactor;
  m.premultipliedAlpha = false;
  m.needsUpdate = true;
}

const _right = new Vector3();
const _up = new Vector3();
const _fwd = new Vector3();
const _pos = new Vector3();

// The machine view's colour: the store's detection boxes'.
const SEEN = { fill: vec3(0.024, 0.84, 0.627), line: vec3(0.53, 1, 0.88), px: 1.6, glow: 0.1 }; // px: the edge's half width; glow: behind the scan line, of the height

export class HeroRenderer {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new WebGPURenderer({ canvas, antialias: false, alpha: false });
    this.renderer.toneMapping = NoToneMapping;
    // The output pass writes display values itself (the LUT); no conversion.
    this.renderer.outputColorSpace = LinearSRGBColorSpace;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    this.samples = 16;
    this.msaa = 4;
    this.filterWidth = 1.5;
    this.dof = true;
    this.splatPasses = 4; // lens points the splat hair is drawn through, a frame
    this.width = 1280;
    this.height = 720;
    this.exposure = uniform(1);
    this.count = uniform(1);
    this._pattern = null;
    this.seen = null; // [from, to]: the machine view between these heights of the frame (0 top, 1 bottom)
  }

  async init({ lut } = {}) {
    await this.renderer.init();
    this.lut = lut ?? (await loadViewLUT());
    this._makeTargets();
    this._makePasses();
    return this;
  }

  get backend() {
    return this.renderer.backend.isWebGPUBackend ? 'webgpu' : 'webgl2';
  }

  setSize(w, h) {
    this.width = w;
    this.height = h;
    this.renderer.setPixelRatio(1);
    this.renderer.setSize(w, h, false);
    this.sampleRT?.setSize(w, h);
    this.accumRT?.setSize(w, h);
    if (this._layerReal) this.layerRT.setSize(w, h);
    for (const rt of this.ring ?? []) rt.setSize(w, h);
    this._sumRT?.setSize(w, h);
    this._dropSeen(); // made again at the new size
    this._since = 0;
  }

  setPlate(url) {
    return new TextureLoader().loadAsync(url).then((t) => {
      t.colorSpace = NoColorSpace; // display values, composited as they are
      t.flipY = false; // the quad's uv runs top-down on WebGPU
      t.minFilter = t.magFilter = LinearFilter;
      t.generateMipmaps = false;
      this.plate.value = t;
      this._plateTex?.dispose();
      this._plateTex = t;
      return t;
    });
  }

  _makeTargets() {
    this.sampleRT = new RenderTarget(this.width, this.height, { type: HalfFloatType, samples: this.msaa, depthBuffer: true });
    this.accumRT = new RenderTarget(this.width, this.height, { type: HalfFloatType, depthBuffer: false });
    // The splat layer's target (an MSAA frame and its depth): made when a
    // splat is first drawn; until then a 1 x 1 stand-in for the pass to read.
    this.layerRT = new RenderTarget(1, 1, { type: HalfFloatType });
    this._layerReal = false;
  }

  _layerTarget() {
    if (this._layerReal) return;
    this._layerReal = true;
    this.layerRT.dispose();
    this.layerRT = new RenderTarget(this.width, this.height, { type: HalfFloatType, samples: this.msaa, depthBuffer: true });
    this._layerTex.value = this.layerRT.texture;
  }

  _makePasses() {
    // Accumulate: add each sample (premultiplied), under the splat layer
    // when there is one (colour + transmittance x sample; none: 0 + 1 x).
    const acc = new NodeMaterial();
    this.useLayer = uniform(0);
    const S = texture(this.sampleRT.texture, uv());
    this._layerTex = texture(this.layerRT.texture, uv());
    const L = mix(vec4(0, 0, 0, 1), this._layerTex, this.useLayer);
    acc.colorNode = vec4(L.rgb.add(L.a.mul(S.rgb)), L.a.mul(S.a));
    acc.blending = CustomBlending;
    acc.blendSrc = acc.blendDst = acc.blendSrcAlpha = acc.blendDstAlpha = OneFactor;
    acc.depthTest = acc.depthWrite = false;
    this._accQuad = new QuadMesh(acc);

    // Output: mean, un-premultiply, Blender's view transform, over the plate.
    const blank = new DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); // until setPlate
    blank.needsUpdate = true;
    this.plate = texture(blank, uv());
    const out = new NodeMaterial();
    out.colorNode = this._post(texture(this.accumRT.texture, uv()).div(this.count));
    out.depthTest = out.depthWrite = false;
    this._outQuad = new QuadMesh(out);
  }

  /** The mean sample c (premultiplied, alpha = transmittance) as the page
   * shows it: un-premultiplied, Blender's view transform, over the plate. */
  _post(c) {
    const { lo, hi, size } = this.lut;
    const a = clamp(float(1).sub(c.a), 0, 1);
    const rgb = c.rgb.div(max(a, 1e-4)).mul(this.exposure);
    const sh = clamp(log2(max(rgb, vec3(2 ** lo))).sub(lo).div(hi - lo), 0, 1);
    const uvw = sh.mul(1 - 1 / size).add(0.5 / size);
    const disp = texture3D(this.lut.texture, uvw).rgb;
    return vec4(mix(this.plate.rgb, disp, a), float(1));
  }

  /** The figure's coverage (0..255 per pixel, top row first) from the last frame. */
  async coverage() {
    const W = this.width;
    const H = this.height;
    const px = await this.renderer.readRenderTargetPixelsAsync(this.accumRT, 0, 0, W, H);
    const n = this.count.value;
    const half = px instanceof Uint16Array;
    const out = new Uint8Array(W * H);
    // WebGL's render targets come back bottom row first, WebGPU's top first.
    const flip = !this.renderer.backend.isWebGPUBackend;
    for (let y = 0; y < H; y++) {
      const src = (flip ? H - 1 - y : y) * W;
      for (let x = 0; x < W; x++) {
        const v = px[(src + x) * 4 + 3];
        const a = 1 - (half ? halfToFloat(v) : v) / n;
        out[y * W + x] = Math.max(0, Math.min(255, Math.round(a * 255)));
      }
    }
    return out;
  }

  /**
   * The last frame's figure in linear light (un-premultiplied, exposure
   * applied, before the view transform) and its coverage: Float32Array of
   * W*H*4 (r, g, b, coverage), top row first. For setting against Cycles'
   * EXR passes (realtime.py light_passes).
   */
  async linear() {
    const W = this.width;
    const H = this.height;
    const px = await this.renderer.readRenderTargetPixelsAsync(this.accumRT, 0, 0, W, H);
    const n = this.count.value;
    const half = px instanceof Uint16Array;
    const f = (v) => (half ? halfToFloat(v) : v) / n;
    const e = this.exposure.value;
    const out = new Float32Array(W * H * 4);
    const flip = !this.renderer.backend.isWebGPUBackend;
    for (let y = 0; y < H; y++) {
      const src = (flip ? H - 1 - y : y) * W;
      for (let x = 0; x < W; x++) {
        const i = (src + x) * 4;
        const a = Math.min(1, Math.max(0, 1 - f(px[i + 3])));
        const o = (y * W + x) * 4;
        for (let c = 0; c < 3; c++) out[o + c] = a > 1e-4 ? (f(px[i + c]) / a) * e : 0;
        out[o + 3] = a;
      }
    }
    return out;
  }

  /** Wall time of fn() until the GPU has finished it (ms). */
  async gpuTime(fn) {
    const dev = this.renderer.backend.device;
    if (dev) await dev.queue.onSubmittedWorkDone();
    const t0 = performance.now();
    fn();
    if (dev) await dev.queue.onSubmittedWorkDone();
    return performance.now() - t0;
  }

  /** Camera basis and the lens: aperture radius and focus distance (scene units). */
  _lens(camera, cam) {
    camera.updateMatrixWorld(true);
    const e = camera.matrixWorld.elements;
    _right.set(e[0], e[1], e[2]).normalize();
    _up.set(e[4], e[5], e[6]).normalize();
    _fwd.set(-e[8], -e[9], -e[10]).normalize();
    if (!this.dof || !cam?.dof) return { r: 0, S: 1 };
    const S = Math.max(0.01, _pos.fromArray(cam.focus).sub(camera.position).dot(_fwd));
    const r = cam.lens / 1000 / (2 * cam.fstop);
    return { r, S };
  }

  /**
   * One displayed frame of `scene` through `camera` (cam: hero.json's camera
   * entry: lens, fstop, focus, dof): all `samples` at once. Shadows are
   * drawn once per sample.
   */
  render(scene, camera, cam, opts = {}) {
    const R = this.renderer;
    const n = this.samples;
    R.setClearColor(0x000000, 0);
    R.setRenderTarget(this.accumRT);
    R.clear();
    this._begin(scene, camera, cam, opts);
    this._draw(0, n, this.accumRT);
    this._end();
    this.count.value = n;
    R.setClearColor(0x000000, 0);
    R.setRenderTarget(null);
    this._outQuad.render(R);
  }

  /**
   * One displayed frame drawn `per` samples at a time (the site: a whole
   * frame's 16 would hold the GPU for ~100 ms, and the page's own frames
   * wait behind it). Each frame draws the next `per` samples of the
   * pattern into a slot of a ring of samples / per frames; what is shown
   * is the mean of the newest `window` of them. While he holds still the
   * ring holds every sample of the pattern once, and the picture is
   * render()'s exactly, unchanging. When something moves, the caller asks
   * for a shorter window (fewer, newer frames: sharp, a little grainier)
   * and it grows back a frame at a time; frames older than a short window
   * never come back into it.
   */
  renderTemporal(scene, camera, cam, opts = {}, { per = 2, window = Infinity } = {}) {
    const R = this.renderer;
    const n = this.samples;
    const F = Math.max(1, Math.ceil(n / per));
    this._ring(F);
    const slot = this._frame % F;
    const from = (this._frame * per) % n;
    R.setClearColor(0x000000, 0);
    R.setRenderTarget(this.ring[slot]);
    R.clear();
    this._begin(scene, camera, cam, opts);
    this._draw(from, from + per, this.ring[slot]);
    this._end();
    this._since = Math.max(1, Math.min(this._since + 1, F, Math.floor(window)));
    for (let j = 0; j < F; j++) {
      const age = (slot - j + F) % F;
      this._weights[j].value = age < this._since ? 1 / (per * this._since) : 0;
    }
    this._frame++;
    R.setClearColor(0x000000, 0);
    if (this._sumPass) {
      R.setRenderTarget(this._sumRT);
      this._sumPass.render(R);
    }
    if (this.seen) return this._drawSeen();
    R.setRenderTarget(null);
    this._outTemporal.render(R);
  }

  /**
   * Everything renderTemporal's first frame would have to make, made ready
   * before it, a piece at a time (`turn`: until the page has a moment). All at
   * once it is over a second of the browser's graphics process, and the
   * page's own pictures wait behind it, wherever the visitor has scrolled to.
   *
   * Each part's program is built on a side thread. Its shadow's can't be
   * (three.js builds those when it draws them), nor the passes that average
   * the frames, so those are drawn once, one at a time, where nobody sees it.
   */
  async prepare(scene, camera, cam, opts, { per, turn }) {
    const R = this.renderer;
    const at = async (rt, fn) => {
      await turn();
      R.setRenderTarget(rt);
      await fn();
    };
    this._ring(Math.max(1, Math.ceil(this.samples / per)));
    this._begin(scene, camera, cam, opts);
    this._end();
    const parts = [];
    scene.traverseVisible((o) => o.isMesh && o.layers.test(camera.layers) && parts.push(o));
    for (const o of parts) await at(this.sampleRT, () => R.compileAsync(o, camera, scene));
    for (const o of parts) o.visible = false;
    try {
      for (const o of parts) {
        if (!o.castShadow) continue;
        o.visible = true;
        await at(this.sampleRT, () => {
          for (const l of opts.shadows) l.shadow.needsUpdate = true;
          R._nodes.nodeFrame.update();
          R.render(scene, camera);
        });
        o.visible = false;
      }
    } finally {
      for (const o of parts) o.visible = true;
    }
    await at(this.ring[0], () => this._accQuad.render(R));
    if (this._sumPass) await at(this._sumRT, () => this._sumPass.render(R));
    await at(null, () => this._outTemporal.render(R));
  }

  /** The last frames' mean as the machine sees it, between this.seen's
   * heights: the picture grey and dark, his coverage filled with the class's
   * colour over his own light and shade, and a line round its edge. */
  _drawSeen() {
    const R = this.renderer;
    if (!this._seen) {
      const rt = new RenderTarget(this.width, this.height, { type: HalfFloatType, depthBuffer: false });
      const keep = new NodeMaterial();
      keep.colorNode = this._meanNode;
      keep.blending = NoBlending;
      keep.depthTest = keep.depthWrite = false;
      const from = uniform(0);
      const to = uniform(0);
      const px = uniform(new Vector2(1 / this.width, 1 / this.height));
      const at = (dx, dy) => texture(rt.texture, uv().add(vec2(dx, dy).mul(px)));
      const c = at(0, 0);
      const cover = (t) => clamp(float(1).sub(t.a), 0, 1);
      const a = cover(c);
      const ring = [];
      for (let i = 0; i < 12; i++) ring.push(cover(at(Math.cos((i * Math.PI) / 6) * SEEN.px, Math.sin((i * Math.PI) / 6) * SEEN.px)));
      const edge = smoothstep(0.25, 0.75, ring.reduce((m, t) => max(m, t))).sub(smoothstep(0.25, 0.75, ring.reduce((m, t) => min(m, t))));
      const shown = this._post(c).rgb;
      const grey = dot(shown, vec3(0.2126, 0.7152, 0.0722));
      const figure = mix(vec3(grey.mul(1.15)), SEEN.fill.mul(grey.mul(1.1).add(0.3)), 0.72);
      const view = mix(mix(vec3(grey).mul(vec3(0.46, 0.5, 0.56)), figure, a), SEEN.line, edge.mul(0.95));
      const m = new NodeMaterial();
      const y = uv().y;
      // The scan line is drawn here too, or it would run ahead of its mask
      // by the frame or two the GPU is behind the page.
      const scan = (at) => {
        const up = at.sub(y);
        return smoothstep(0, px.y.mul(1.2), px.y.mul(2.2).sub(abs(up))).mul(0.95)
          .max(select(up.greaterThan(0), smoothstep(SEEN.glow, 0, up).mul(0.3), float(0)));
      };
      const lined = (c3, at) => mix(c3, SEEN.line, scan(at).mul(select(at.greaterThan(0.001).and(at.lessThan(0.999)), float(1), float(0))));
      const both = select(y.greaterThanEqual(from).and(y.lessThan(to)), view, shown);
      m.colorNode = vec4(lined(lined(both, from), to), 1);
      m.depthTest = m.depthWrite = false;
      this._seen = { rt, keep: new QuadMesh(keep), view: new QuadMesh(m), from, to, px };
    }
    const S = this._seen;
    [S.from.value, S.to.value] = this.seen;
    R.setRenderTarget(S.rt);
    S.keep.render(R);
    R.setRenderTarget(null);
    S.view.render(R);
  }

  _dropSeen() {
    const S = this._seen;
    if (!S) return;
    S.rt.dispose();
    S.keep.material.dispose();
    S.view.material.dispose();
    this._seen = null;
  }

  /** Forget the frames behind renderTemporal (a resize, a stop change). */
  resetHistory() {
    this._since = 0;
  }

  /**
   * The ring of frames for renderTemporal, and the pass that averages it.
   * A shader stage may sample 16 textures (WebGPU's default limit), and the
   * output pass also reads the view LUT and the plate: past RING_DIRECT
   * frames, a pre-pass adds the oldest slots into sumRT first.
   */
  _ring(F) {
    if (this.ring?.length === F) return;
    for (const rt of this.ring ?? []) rt.dispose();
    this._sumRT?.dispose();
    this._sumRT = null;
    this._sumPass?.material.dispose();
    this._sumPass = null;
    const rt = () => new RenderTarget(this.width, this.height, { type: HalfFloatType, depthBuffer: false });
    this.ring = Array.from({ length: F }, rt);
    this._weights = this.ring.map(() => uniform(0));
    const add = (c, j) => c.add(texture(this.ring[j].texture, uv()).mul(this._weights[j]));
    const pre = Math.max(0, F - RING_DIRECT);
    let c = vec4(0);
    if (pre) {
      this._sumRT = rt();
      let p = vec4(0);
      for (let j = 0; j < pre; j++) p = add(p, j);
      const m = new NodeMaterial();
      m.colorNode = p;
      m.blending = NoBlending;
      m.depthTest = m.depthWrite = false;
      this._sumPass = new QuadMesh(m);
      c = texture(this._sumRT.texture, uv());
    }
    for (let j = pre; j < F; j++) c = add(c, j);
    this._meanNode = c;
    this._dropSeen();
    this._outTemporal?.material.dispose();
    const out = new NodeMaterial();
    out.colorNode = this._post(c);
    out.depthTest = out.depthWrite = false;
    this._outTemporal = new QuadMesh(out);
    this._frame = 0;
    this._since = 0;
  }

  /** Set up one frame's samples: the pattern, the lens, the lights' panels. */
  _begin(scene, camera, cam, { shadows = [], lights = null } = {}) {
    const R = this.renderer;
    const n = this.samples;
    if (!this._pattern || this._pattern.length !== n || this._patternW !== this.filterWidth) {
      this._pattern = samplePattern(n, this.filterWidth);
      this._patternW = this.filterWidth;
    }
    const { r, S } = this._lens(camera, cam);
    // The frame's size at the focus distance: a lens step of d moves the
    // focus plane's image by d over that, which the view shift undoes.
    const tanV = Math.tan((camera.fov * Math.PI) / 360);
    const Hf = 2 * S * tanV;
    const Wf = Hf * camera.aspect;

    for (const l of shadows) {
      l.shadow.autoUpdate = false;
      if (l.shadow.filterNode !== accumShadowFilter) {
        l.shadow.filterNode = accumShadowFilter;
        l.shadow.needsUpdate = true;
      }
    }
    // Each light spread over its panel (userData.radius), one point a
    // sample; the panel faces its target, so the target moves with it.
    const spread = (lights ?? []).filter((l) => l.visible && l.userData.radius > 0).map((l, j) => {
      const d = l.target.position.clone().sub(l.position).normalize();
      const a = Math.abs(d.y) < 0.9 ? new Vector3(0, 1, 0) : new Vector3(1, 0, 0);
      const u = new Vector3().crossVectors(d, a).normalize();
      const v = new Vector3().crossVectors(d, u);
      // Each light its own rotation of the pattern, so they don't move together.
      const rot = (j * 0.618034) % 1;
      return { l, p: l.position.clone(), t: l.target.position.clone(), u, v, r: l.userData.radius, rot };
    });
    // Each sample's share of its panel, as an angle seen from the figure
    // (materials.js: the cornea reflects it as a disk).
    const centre = _pos.fromArray(cam?.focus ?? [0, 0, 0]);
    for (const l of lights ?? []) l.userData.beta = 0;
    for (const L of spread) L.l.userData.beta = L.r / Math.sqrt(n) / Math.max(0.1, L.p.distanceTo(centre));

    if (!scene.userData.figureBlending) {
      scene.traverse((o) => o.isMesh && figureBlending(o.material));
      scene.userData.figureBlending = true;
    }
    let splats = false;
    scene.traverseVisible((o) => {
      if (o.layers.isEnabled(LAYER_SPLATS)) splats = true;
    });
    const passes = splats ? Math.max(1, Math.min(n, Math.round(this.splatPasses))) : 0;
    if (passes) this._layerTarget();
    this.useLayer.value = passes ? 1 : 0;
    camera.layers.set(0);
    R.setClearColor(0x000000, 1); // transmittance 1: nothing in front of the plate
    this._f = { scene, camera, shadows, spread, passes, r, Wf, Hf, base: camera.position.clone(), n };
  }

  /** Samples [from, to) of the pattern (wrapping), added into `target`. */
  _draw(from, to, target) {
    const R = this.renderer;
    const { scene, camera, shadows, spread, passes, r, Wf, Hf, base, n } = this._f;
    const W = this.width;
    const H = this.height;
    for (let k = from; k < to; k++) {
      const i = k % n;
      const s = this._pattern[i];
      const lx = s.lens[0] * r;
      const ly = s.lens[1] * r;
      camera.position.copy(base).addScaledVector(_right, lx).addScaledVector(_up, ly);
      camera.setViewOffset(W, H, s.px[0] - (lx / Wf) * W, s.px[1] + (ly / Hf) * H, W, H);
      camera.updateMatrixWorld(true);
      for (const L of spread) {
        // Each light the pattern turned its own way.
        const c = Math.cos(L.rot * 2 * Math.PI);
        const sn = Math.sin(L.rot * 2 * Math.PI);
        const dx = c * s.light[0] - sn * s.light[1];
        const dy = sn * s.light[0] + c * s.light[1];
        const off = L.u.clone().multiplyScalar(dx * L.r).addScaledVector(L.v, dy * L.r);
        L.l.position.copy(L.p).add(off);
        L.l.target.position.copy(L.t).add(off);
        L.l.updateMatrixWorld(true);
        L.l.target.updateMatrixWorld(true);
      }
      for (const l of shadows) l.shadow.needsUpdate = true;
      samplePass.value = i;
      // three r186 draws a shadow map once per node frame, and only its own
      // animation loop advances the frame (render() doesn't): advance it so
      // each sample's light gets its own map.
      R._nodes.nodeFrame.update();
      // The splat layer for this group of samples, through this sample's camera.
      if (passes && (k === from || Math.floor((i * passes) / n) !== Math.floor(((i - 1) * passes) / n))) this._splatLayer(scene, camera);
      R.setRenderTarget(this.sampleRT);
      R.clear();
      R.render(scene, camera);
      R.setRenderTarget(target);
      R.autoClear = false;
      this._accQuad.render(R);
      R.autoClear = true;
    }
  }

  /** Put the lights and the camera back where the frame has them. */
  _end() {
    const { camera, spread, base } = this._f;
    for (const L of spread) {
      L.l.position.copy(L.p);
      L.l.target.position.copy(L.t);
      L.l.updateMatrixWorld(true);
      L.l.target.updateMatrixWorld(true);
    }
    camera.position.copy(base);
    camera.clearViewOffset();
    camera.updateMatrixWorld(true);
    this._f = null;
  }

  /** The splat hair alone, over the figure's depth, into layerRT. */
  _splatLayer(scene, camera) {
    const R = this.renderer;
    R.setRenderTarget(this.layerRT);
    R.clear(); // colour (0, 0, 0, 1): nothing yet, all light through
    R.autoClear = false;
    R.render(scene, camera); // the figure, for its depth
    R.clear(true, false, false); // its colour gone, its depth kept
    camera.layers.set(LAYER_SPLATS);
    R.render(scene, camera);
    camera.layers.set(0);
    R.autoClear = true;
  }
}
