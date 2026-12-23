/**
 * The head hair as strands, as Cycles draws it: each strand a ribbon of its
 * true width, turned about its own axis to face the eye (Cycles' 'thick'
 * curves are round; a camera-facing ribbon has the same silhouette). The
 * strands are realtime.py's export of the haircut (a share of them, each
 * resampled), at rest in glTF axes; they ride the head bone.
 *
 * Drawn as one instanced mesh: an instance per strand, a ladder of
 * 2 x points vertices, its points read from a storage buffer by
 * instanceIndex. Thin strands are left thin: the renderer's accumulated
 * samples (16 jittered passes of 4x MSAA) average their partial coverage,
 * so the hair's edge is soft the way the frame's is.
 *
 * Shaded with a strand model fitted to Cycles' Principled Hair (Chiang):
 * absorption from the same melanin, redness and per-strand randomness,
 * three lobes (R, the white glint; TT, light through the strand, lit from
 * behind; TRT, the warm second glint) with Chiang's longitudinal widths,
 * and the azimuthal fits of Karis (Physically Based Hair Shading in Unreal,
 * 2016). What a path tracer adds by bouncing light between strands is a
 * soft term in the hair's own colour (STRAND.scatter), set against the
 * Cycles frame.
 *
 * Self-shadowing, from every light: a shadow map can't hold strands thinner
 * than its texels (each one blacks out a texel; everything behind it goes
 * dark), so the hair is splatted into a density grid (projected strand area
 * per volume, for all of Cycles' strands), and once per stop a compute pass
 * marches from every strand point toward each light, through the hair and
 * past a sphere fitted to the scalp: the light that gets through,
 * exp(-optical depth), per point and light. The strands stay out of the
 * shadow map (the skin's light is baked, its hair shadow with it); they
 * still receive it (the head and body shading them from the key).
 */
import {
  BufferAttribute,
  ClampToEdgeWrapping,
  Data3DTexture,
  DataUtils,
  DoubleSide,
  HalfFloatType,
  LinearFilter,
  InstancedBufferGeometry,
  LightingModel,
  Matrix4,
  Mesh,
  MeshStandardNodeMaterial,
  RedFormat,
  StorageBufferAttribute,
  Vector3,
} from 'three/webgpu';
import {
  Break,
  Fn,
  If,
  Loop,
  abs,
  any,
  asin,
  attribute,
  cameraPosition,
  clamp,
  cos,
  cross,
  dot,
  exp,
  float,
  hash,
  instanceIndex,
  int,
  inverseSqrt,
  length,
  log,
  max,
  min,
  mix,
  modelViewMatrix,
  modelWorldMatrixInverse,
  normalWorld,
  normalize,
  positionViewDirection,
  positionWorld,
  pow,
  select,
  sqrt,
  storage,
  texture3D,
  uniform,
  uniformArray,
  varying,
  vec2,
  vec3,
  vec4,
} from 'three/tsl';
import { samplePass } from './render.js';
import { bytes } from './quiet.js';

export const STRAND = {
  // Share of the exported strands drawn (load time; ?strands=0.5).
  keep: 1,
  // Widening for the strands not drawn: Cycles has `of` strands, we draw
  // `count * keep`; each drawn strand is widened by (of / drawn) ^ widenPow.
  // 1 keeps the hair's total projected area (Cycles' coverage); 0 keeps
  // true widths. Set against Cycles (frame 1): 1.
  widenPow: 1,
  // Between-strand scattering, in the hair's own colour (set against
  // Cycles, frame 1: more lifts the mass to ginger).
  scatter: uniform(0.3),
  // Overall gain on the strand lobes (1 = Chiang's energy).
  spec: uniform(1.0),
  // Width on top of the coverage widening (live tuning).
  widen: uniform(1.0),
  // Share of the light the hair blocks that still arrives, scattered
  // forward and tinted by the hair (set against Cycles, both stops).
  forward: uniform(0.75),
  // Gain on R alone (the white glint off the cuticle) from the cool lights
  // (every one but the key), over spec, on the head hair. Set against Cycles (top stop, four
  // patches of head hair): at 1 the live hair ran a saturated red, red/green
  // 4-5 where Cycles' is 2.5-2.8, its blue half Cycles'; what it lacked was
  // the fill's and rim's white sheen (the sum of the patches' colour errors
  // 73 at 1, 38 at 2, 34.5 at 2.5, 40 at 3). On the key too it lit the
  // dark side up, which Cycles keeps dark.
  specR: uniform(2.5),
  // Gain on the ambient (bounce) light the strands take: the live scene has
  // no stage bounce (Cycles' purple wall lights the crown from behind).
  ambient: uniform(1.0),
  // Optical depth scale (1: strands opaque, light through the gaps only;
  // set against Cycles, frame 1: 2, the drawn mass lets too much through).
  density: uniform(2.0),
  // Strands drawn per sample: 1 / split of them, a different share each
  // sample (sample i draws every split-th strand from i mod split), widened
  // by split ^ widenPow; the averaged samples hold every strand, softened.
  // Load time (?split=); cost ~ 1 / split.
  split: 4,
  // A set this small (the lashes) is drawn whole every sample, at true
  // width: split, each lash would be a quarter-strength ghost four wide.
  splitAbove: 2000,
  // Dense facial hair (moustache, goatee: tens of thousands of hairs in a
  // small patch) splits finer; the head hair keeps `split`, its single
  // strands softened visibly at 8.
  denseAbove: 30000,
  denseSplit: 8,
  grid: 112, // cells along the hair's longest side
  steps: 64, // march steps toward each light
  // While he moves, the transmittance is redone for 1 / shares of the
  // strands a frame (every shares-th strand, so no region lags): the whole
  // hair in `shares` frames. A still gets a full pass (stage.render settle).
  shares: 12,
  // The head hair's shadow on the skin, live (hairOnSkin): march steps
  // through the grid toward the key, and the key's share of the skin's
  // baked light where it faces the key (key over the rest: Cycles' key is
  // ~1.2x the fill on the front of the face).
  skinSteps: 24,
  skinKey: uniform(1.3),
  // Facial hair: a light's share where it is at cos -0.1 .. 0.25 to the
  // skin the hair grows from (below: behind the face).
  skinEdge: [-0.1, 0.25],
};

// The lights the transmittance is kept for, by name; any other is unshadowed.
const SHADED = ['key', 'fill', 'rim'];

const SQRT_2PI = Math.sqrt(2 * Math.PI);
const IOR = 1.55;
const F0 = ((1 - IOR) / (1 + IOR)) ** 2;
const TILT = 0.035; // rad: the cuticle scales' tilt (Cycles' default offset, 2 degrees)

/** Chiang's longitudinal width (std, radians) from Cycles' Roughness. */
const longWidth = (b) => b.mul(0.726).add(b.mul(b).mul(0.812)).add(pow(b, 20).mul(3.7));

const fresnel = (c) => float(F0).add(float(1 - F0).mul(pow(float(1).sub(c).clamp(), 5)));

const gauss = (B, x) => exp(x.mul(x).div(B.mul(B)).mul(-0.5)).div(B.mul(SQRT_2PI));

/**
 * The strand BSDF times the cosine (what a light's colour is multiplied by)
 * for light from L, seen from the eye; T along the strand (root to tip),
 * sigma the absorption per unit radius, s the longitudinal width.
 */
function strandBSDF(T, L, sigma, s, scatterColor, rGain = 1) {
  const V = positionViewDirection;
  const N = T.negate(); // toward the root: the scales point tipward
  const sinL = clamp(dot(N, L), -1, 1);
  const sinV = clamp(dot(N, V), -1, 1);
  const cosD = cos(abs(asin(sinV).sub(asin(sinL))).mul(0.5)).max(0.05);
  const Lp = L.sub(N.mul(sinL));
  const Vp = V.sub(N.mul(sinV));
  const cosPhi = dot(Lp, Vp).mul(inverseSqrt(dot(Lp, Lp).mul(dot(Vp, Vp)).add(1e-4)));
  const cosHalfPhi = sqrt(cosPhi.mul(0.5).add(0.5).clamp());
  const sum = sinL.add(sinV);
  const nP = float(1.19).div(cosD).add(cosD.mul(0.36));
  const a = float(1).div(nP);

  // R: reflected off the cuticle, white.
  const R = gauss(s, sum.add(2 * TILT))
    .mul(cosHalfPhi.mul(0.25))
    .mul(fresnel(sqrt(dot(L, V).mul(0.5).add(0.5).clamp())));

  // TT: through the strand, coloured by one pass through it.
  const h = cosHalfPhi.mul(a.mul(float(0.6).sub(cosPhi.mul(0.8))).add(1));
  const fTT = fresnel(cosD.mul(sqrt(float(1).sub(h.mul(h)).clamp())));
  const pathTT = sqrt(float(1).sub(h.mul(a).pow(2)).clamp()).mul(2).div(cosD);
  const TT = gauss(s.mul(0.5), sum.sub(TILT))
    .mul(exp(cosPhi.mul(-3.65).sub(3.98)))
    .mul(float(1).sub(fTT).pow(2))
    .mul(exp(sigma.mul(pathTT).negate()));

  // TRT: in, off the far wall, out: coloured twice, shifted toward the tip.
  const fTRT = fresnel(cosD.mul(0.5));
  const pathTRT = sqrt(float(1).sub(a.mul(0.866).pow(2)).clamp()).mul(4).div(cosD);
  const TRT = gauss(s.mul(2), sum.sub(4 * TILT))
    .mul(exp(cosPhi.mul(17).sub(16.78)))
    .mul(float(1).sub(fTRT).pow(2).mul(fTRT))
    .mul(exp(sigma.mul(pathTRT).negate()));

  // Light passed on from strand to strand: soft, in the hair's colour,
  // brightest facing the light, some of it wrapping round (Kajiya-Kay).
  const kk = float(1).sub(abs(dot(N, L)));
  const fake = normalize(V.sub(N.mul(dot(V, N))));
  const wrap = dot(fake, L).add(1).mul(0.25).clamp();
  const multi = scatterColor.mul(mix(wrap, kk, 0.33)).mul(STRAND.scatter.div(Math.PI));

  return vec3(R.mul(rGain)).add(TT).add(TRT).mul(STRAND.spec).add(multi);
}

class StrandLightingModel extends LightingModel {
  constructor(s) {
    super();
    this.s = s;
  }

  direct({ lightDirection, lightColor, lightNode, reflectedLight }) {
    const { T, sigma, width, scatterColor, trans, skin, rGain: coolGain } = this.s;
    const k = SHADED.indexOf(lightNode?.light?.name);
    // Light the hair in front blocks is not lost: it scatters forward
    // through the mass and comes out in the hair's own colour (the global
    // multiple scattering of dual-scattering hair models).
    const T0 = k >= 0 ? trans[['x', 'y', 'z'][k]] : float(1);
    let through = T0.add(T0.oneMinus().mul(STRAND.forward).mul(scatterColor));
    // Light the face blocks is: a facial hair sees only the lights in front
    // of the skin it grows from (soft, as the face curves away and the
    // hairs stand off it). Only the key's shadow map holds the face.
    if (skin) {
      const [e0, e1] = STRAND.skinEdge;
      through = through.mul(clamp(dot(skin, lightDirection).sub(e0).div(e1 - e0), 0, 1));
    }
    const rGain = lightNode?.light?.name === 'key' ? 1 : coolGain;
    reflectedLight.directSpecular.addAssign(strandBSDF(T, lightDirection, sigma, width, scatterColor, rGain).mul(lightColor).mul(through));
  }

  indirect(builder) {
    const { irradiance, reflectedLight } = builder.context;
    const { scatterColor, trans } = this.s;
    reflectedLight.indirectDiffuse.addAssign(irradiance.mul(scatterColor).mul(STRAND.scatter.mul(STRAND.ambient).div(Math.PI)).mul(trans.w));
  }
}

class StrandNodeMaterial extends MeshStandardNodeMaterial {
  setupLightingModel() {
    return new StrandLightingModel(this.strand);
  }
}

/** Fetch and decode realtime.py's strands file (export_strands). */
export async function loadStrands(base, info) {
  const buf = await bytes(base + info.file);
  const n = info.count;
  const P = info.points;
  const q = new Uint16Array(buf, 0, n * P * 3);
  const rq = new Uint16Array(buf, n * P * 3 * 2, n * P);
  const keep = Math.min(1, Math.max(0.01, STRAND.keep));
  const step = 1 / keep;
  const pick = [];
  for (let f = 0; f < n; f += step) pick.push(Math.floor(f));
  const m = pick.length;
  const lo = info.min;
  const span = info.max.map((v, k) => (v - lo[k]) / 65535);
  const rs = info.radius_max / 65535;
  const data = new Float32Array(m * P * 4);
  for (let j = 0; j < m; j++) {
    const c = pick[j];
    for (let i = 0; i < P; i++) {
      const src = c * P + i;
      const dst = (j * P + i) * 4;
      data[dst] = lo[0] + q[src * 3] * span[0];
      data[dst + 1] = lo[1] + q[src * 3 + 1] * span[1];
      data[dst + 2] = lo[2] + q[src * 3 + 2] * span[2];
      data[dst + 3] = rq[src] * rs;
    }
  }
  const widen = Math.pow(info.of / m, STRAND.widenPow);
  // Only the head hair has a skull behind it to fit; the facial hair lies on
  // the face, the skin under it fitted to its roots (skinNormals).
  const head = /asset/.test(info.file);
  // Facial hair rides the face channels: per strand and channel the offset
  // of its root (strands_*_fx.bin, channel-major vec3), kept strands only;
  // a lash, on a turning lid, per point too (fx.per_point).
  let fx = null;
  const channels = info.fx?.channels ?? [];
  const per = !!info.fx?.per_point;
  if (info.fx) {
    const raw = new Float32Array(await bytes(base + info.fx.file));
    const R = per ? P : 1;
    fx = new Float32Array(channels.length * m * R * 4);
    for (let c = 0; c < channels.length; c++) {
      for (let j = 0; j < m; j++) {
        for (let r = 0; r < R; r++) {
          const src = ((c * n + pick[j]) * R + r) * 3;
          const dst = ((c * m + j) * R + r) * 4;
          fx[dst] = raw[src];
          fx[dst + 1] = raw[src + 1];
          fx[dst + 2] = raw[src + 2];
        }
      }
    }
  }
  // The skin each facial hair grows from: exported (lashes: away from the
  // eyeball), else fitted to the roots.
  let skin = null;
  if (info.skin) {
    const raw = new Float32Array(await bytes(base + info.skin.file));
    skin = new Float32Array(m * 4);
    for (let j = 0; j < m; j++) skin.set([raw[pick[j] * 3], raw[pick[j] * 3 + 1], raw[pick[j] * 3 + 2], 1], j * 4);
  } else if (!head) {
    skin = skinNormals(data, m, P);
  }
  return {
    info, data, count: m, points: P, widen, fx, channels, fxPerPoint: per, skin,
    grid: densityGrid(q, rq, info, n, P),
    scalp: head ? scalpSphere(q, info, n, P) : null,
  };
}

/**
 * The skin under each facial hair: the plane its roots lie in, near it
 * (the roots' least spread, a 0.08 neighbourhood), facing the way the hairs
 * leave it. Only the key's shadow map holds the face; the fill and the rim
 * (behind him) would light the brows and moustache straight through it,
 * their lobes red-brown where Cycles has them near-black. A light behind
 * that plane is behind the face (shading()). vec4 per strand.
 */
function skinNormals(data, m, P) {
  const R = 0.08;
  // Anchors: up to ~1500 roots, each with its fit; every strand takes them
  // near it, weighted.
  const stride = Math.max(1, Math.ceil(m / 1500));
  const root = (j, o) => data[j * P * 4 + o];
  const cell = (x) => Math.floor(x / R);
  const key = (x, y, z) => `${x},${y},${z}`;
  const grid = new Map();
  const anchors = [];
  for (let j = 0; j < m; j += stride) {
    anchors.push(j);
    const k = key(cell(root(j, 0)), cell(root(j, 1)), cell(root(j, 2)));
    if (!grid.has(k)) grid.set(k, []);
    grid.get(k).push(j);
  }
  const near = (x, y, z, fn) => {
    const cx = cell(x), cy = cell(y), cz = cell(z);
    for (let a = -1; a <= 1; a++)
      for (let b = -1; b <= 1; b++)
        for (let c = -1; c <= 1; c++) {
          const list = grid.get(key(cx + a, cy + b, cz + c));
          if (!list) continue;
          for (const j of list) {
            const d = Math.hypot(root(j, 0) - x, root(j, 1) - y, root(j, 2) - z);
            if (d < R) fn(j, d);
          }
        }
  };
  const fit = new Map();
  for (const j of anchors) {
    const x = root(j, 0), y = root(j, 1), z = root(j, 2);
    const nb = [];
    near(x, y, z, (k) => nb.push(k));
    const mu = [0, 0, 0];
    for (const k of nb) for (let o = 0; o < 3; o++) mu[o] += root(k, o) / nb.length;
    const C = [0, 0, 0, 0, 0, 0]; // xx xy xz yy yz zz
    let up = [0, 0, 0]; // the hairs' first steps, summed: away from the skin
    for (const k of nb) {
      const d = [0, 1, 2].map((o) => root(k, o) - mu[o]);
      C[0] += d[0] * d[0]; C[1] += d[0] * d[1]; C[2] += d[0] * d[2];
      C[3] += d[1] * d[1]; C[4] += d[1] * d[2]; C[5] += d[2] * d[2];
      for (let o = 0; o < 3; o++) up[o] += data[(k * P + 1) * 4 + o] - root(k, o);
    }
    const n = leastAxis(C);
    let s = n[0] * up[0] + n[1] * up[1] + n[2] * up[2];
    // Hairs combed flat leave no clear side: then away from the head's
    // vertical axis (the facial hair is all on the front).
    if (Math.abs(s) < 1e-6 * nb.length) s = n[0] * x + n[2] * z;
    fit.set(j, s < 0 ? n.map((v) => -v) : n);
  }
  // Blended once per 0.02 cell (the fits change slowly), from the first
  // root in it: 124k goatee strands would otherwise take seconds.
  const fine = new Map();
  const blend = (x, y, z) => {
    const acc = [0, 0, 0];
    near(x, y, z, (k, d) => {
      const w = (1 - d / R) ** 2;
      const n = fit.get(k);
      for (let o = 0; o < 3; o++) acc[o] += n[o] * w;
    });
    const l = Math.hypot(...acc);
    return l > 1e-9 ? acc.map((v) => v / l) : [0, 0, 1];
  };
  const out = new Float32Array(m * 4);
  for (let j = 0; j < m; j++) {
    const x = root(j, 0), y = root(j, 1), z = root(j, 2);
    const k = key(Math.floor(x * 4 / R), Math.floor(y * 4 / R), Math.floor(z * 4 / R));
    if (!fine.has(k)) fine.set(k, blend(x, y, z));
    out.set(fine.get(k), j * 4);
  }
  return out;
}

/** The eigenvector of a symmetric 3x3 (xx xy xz yy yz zz) with the least eigenvalue (Jacobi). */
function leastAxis(c) {
  const A = [[c[0], c[1], c[2]], [c[1], c[3], c[4]], [c[2], c[4], c[5]]];
  const V = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  for (let sweep = 0; sweep < 12; sweep++) {
    for (const [p, q] of [[0, 1], [0, 2], [1, 2]]) {
      if (Math.abs(A[p][q]) < 1e-14) continue;
      const th = 0.5 * Math.atan2(2 * A[p][q], A[q][q] - A[p][p]);
      const cs = Math.cos(th), sn = Math.sin(th);
      for (let k = 0; k < 3; k++) {
        const akp = A[k][p], akq = A[k][q];
        A[k][p] = cs * akp - sn * akq;
        A[k][q] = sn * akp + cs * akq;
      }
      for (let k = 0; k < 3; k++) {
        const apk = A[p][k], aqk = A[q][k];
        A[p][k] = cs * apk - sn * aqk;
        A[q][k] = sn * apk + cs * aqk;
      }
      for (let k = 0; k < 3; k++) {
        const vkp = V[k][p], vkq = V[k][q];
        V[k][p] = cs * vkp - sn * vkq;
        V[k][q] = sn * vkp + cs * vkq;
      }
    }
  }
  let i = 0;
  if (A[1][1] < A[i][i]) i = 1;
  if (A[2][2] < A[i][i]) i = 2;
  return [V[0][i], V[1][i], V[2][i]];
}

/**
 * Every exported strand (scaled up to Cycles' count) splatted into a grid:
 * per cell, the strands' projected area per volume (diameter x length x
 * pi/4, the mean over directions), i.e. the hair's extinction per unit
 * length. Two empty cells of padding round it.
 */
function densityGrid(q, rq, info, n, P) {
  const lo = info.min;
  const size = info.max.map((v, k) => v - lo[k]);
  const span = size.map((v) => v / 65535);
  const rs = info.radius_max / 65535;
  const vs = Math.max(...size) / (STRAND.grid - 4);
  const dims = size.map((v) => Math.ceil(v / vs) + 4);
  const origin = lo.map((v) => v - 2 * vs);
  const [X, Y, Z] = dims;
  const g = new Float32Array(X * Y * Z);
  const w0 = ((info.of / n) * (Math.PI / 4)) / (vs * vs * vs);
  const pt = (k, o) => lo[o] + q[k * 3 + o] * span[o];
  for (let c = 0; c < n; c++) {
    for (let i = 0; i < P - 1; i++) {
      const a = c * P + i;
      const b = a + 1;
      const dx = pt(b, 0) - pt(a, 0);
      const dy = pt(b, 1) - pt(a, 1);
      const dz = pt(b, 2) - pt(a, 2);
      const w = (rq[a] + rq[b]) * rs * Math.hypot(dx, dy, dz) * w0; // diameter = r_a + r_b
      // Trilinear splat at the segment's middle.
      const gx = ((pt(a, 0) + dx / 2 - origin[0]) / vs) - 0.5;
      const gy = ((pt(a, 1) + dy / 2 - origin[1]) / vs) - 0.5;
      const gz = ((pt(a, 2) + dz / 2 - origin[2]) / vs) - 0.5;
      const x0 = Math.floor(gx);
      const y0 = Math.floor(gy);
      const z0 = Math.floor(gz);
      const fx = gx - x0;
      const fy = gy - y0;
      const fz = gz - z0;
      for (let k = 0; k < 8; k++) {
        const x = x0 + (k & 1);
        const y = y0 + ((k >> 1) & 1);
        const z = z0 + (k >> 2);
        if (x < 0 || y < 0 || z < 0 || x >= X || y >= Y || z >= Z) continue;
        const f = (k & 1 ? fx : 1 - fx) * ((k >> 1) & 1 ? fy : 1 - fy) * (k >> 2 ? fz : 1 - fz);
        g[x + X * (y + Y * z)] += w * f;
      }
    }
  }
  const half = new Uint16Array(g.length);
  for (let k = 0; k < g.length; k++) half[k] = DataUtils.toHalfFloat(Math.min(g[k], 60000));
  const tex = new Data3DTexture(half, X, Y, Z);
  tex.format = RedFormat;
  tex.type = HalfFloatType;
  tex.minFilter = tex.magFilter = LinearFilter;
  tex.wrapS = tex.wrapT = tex.wrapR = ClampToEdgeWrapping;
  tex.unpackAlignment = 1;
  tex.needsUpdate = true;
  return { tex, origin, extent: dims.map((d) => d * vs), vs };
}

/** A sphere through the roots (least squares): the skull, for the lights it hides. */
function scalpSphere(q, info, n, P) {
  const lo = info.min;
  const span = info.max.map((v, k) => (v - lo[k]) / 65535);
  // |p|^2 = 2 c.p + (r^2 - |c|^2): linear in (c, k); normal equations.
  const A = Array.from({ length: 4 }, () => new Float64Array(4));
  const B = new Float64Array(4);
  const step = Math.max(1, Math.floor(n / 20000));
  for (let c = 0; c < n; c += step) {
    const k = c * P;
    const p = [0, 1, 2].map((o) => lo[o] + q[k * 3 + o] * span[o]);
    const row = [2 * p[0], 2 * p[1], 2 * p[2], 1];
    const rhs = p[0] * p[0] + p[1] * p[1] + p[2] * p[2];
    for (let i = 0; i < 4; i++) {
      B[i] += row[i] * rhs;
      for (let j = 0; j < 4; j++) A[i][j] += row[i] * row[j];
    }
  }
  // Gaussian elimination.
  for (let i = 0; i < 4; i++) {
    let piv = i;
    for (let r = i + 1; r < 4; r++) if (Math.abs(A[r][i]) > Math.abs(A[piv][i])) piv = r;
    [A[i], A[piv]] = [A[piv], A[i]];
    [B[i], B[piv]] = [B[piv], B[i]];
    for (let r = i + 1; r < 4; r++) {
      const f = A[r][i] / A[i][i];
      for (let j = i; j < 4; j++) A[r][j] -= f * A[i][j];
      B[r] -= f * B[i];
    }
  }
  const x = new Float64Array(4);
  for (let i = 3; i >= 0; i--) {
    let v = B[i];
    for (let j = i + 1; j < 4; j++) v -= A[i][j] * x[j];
    x[i] = v / A[i][i];
  }
  const c = new Vector3(x[0], x[1], x[2]);
  return { centre: c, radius: Math.sqrt(Math.max(1e-6, x[3] + c.lengthSq())) };
}

/**
 * The strands as a mesh in rest space (glTF axes, the root's frame at
 * rest); the caller hangs it on the head bone with the bone's rest
 * transform undone.
 */
export function strandMesh(s) {
  const { count: n, points: P, info } = s;
  const mat = info.material ?? {};

  // The ladder: vertex k is point k >> 1, side +-1.
  const g = new InstancedBufferGeometry();
  const tpl = new Float32Array(P * 2 * 3);
  for (let i = 0; i < P; i++) {
    tpl[i * 6] = i;
    tpl[i * 6 + 1] = -1;
    tpl[i * 6 + 3] = i;
    tpl[i * 6 + 4] = 1;
  }
  const idx = [];
  for (let i = 0; i < P - 1; i++) {
    const a = 2 * i;
    idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
  }
  g.setAttribute('position', new BufferAttribute(tpl, 3));
  g.setAttribute('normal', new BufferAttribute(new Float32Array(P * 2 * 3).fill(0).map((_, k) => (k % 3 === 2 ? 1 : 0)), 3));
  g.setIndex(idx);
  const k = n <= STRAND.splitAbove ? 1
    : !s.scalp && n > STRAND.denseAbove ? Math.max(1, Math.round(STRAND.denseSplit))
      : Math.max(1, Math.round(STRAND.split));
  g.instanceCount = Math.ceil(n / k);

  const ptsAttr = new StorageBufferAttribute(s.data, 4);
  const pts = storage(ptsAttr, 'vec4', n * P).toReadOnly();
  // Light through the hair to each point: key, fill, rim, and from above
  // (the ambient), refreshed by shade() once per stop.
  const transAttr = new StorageBufferAttribute(new Float32Array(n * P * 4).fill(1), 4);
  const trans = storage(transAttr, 'vec4', n * P).toReadOnly();
  const tp = attribute('position', 'vec3');
  const i = int(tp.x);
  // This sample's share of the strands (render.js sets samplePass).
  const sIdx = int(instanceIndex).mul(k).add(int(samplePass.mod(k)));
  const live = sIdx.lessThan(n);
  const first = min(sIdx, n - 1).mul(P);
  const p = pts.element(first.add(i));
  const ia = max(i.sub(1), 0);
  const ib = min(i.add(1), P - 1);
  const pa = pts.element(first.add(ia));
  const pb = pts.element(first.add(ib));
  let T = normalize(pb.xyz.sub(pa.xyz));
  // The face channels (setFace): a facial hair moves as its root does; a
  // lash turns with its lid, each point its own offset, so its direction
  // turns too.
  let at = p.xyz;
  let faceWeights = null;
  if (s.fx) {
    const C = s.channels.length;
    const per = s.fxPerPoint;
    const fxs = storage(new StorageBufferAttribute(s.fx, 4), 'vec4', C * n * (per ? P : 1)).toReadOnly();
    faceWeights = uniformArray(new Array(C).fill(0), 'float');
    const si = min(sIdx, n - 1);
    const offAt = (pt) => Fn(() => {
      const acc = vec3(0).toVar();
      Loop(C, ({ i: c }) => {
        const row = int(c).mul(n).add(si);
        acc.addAssign(fxs.element(per ? row.mul(P).add(pt) : row).xyz.mul(faceWeights.element(c)));
      });
      return acc;
    })();
    at = p.xyz.add(offAt(i));
    if (per) T = normalize(pb.xyz.add(offAt(ib)).sub(pa.xyz.add(offAt(ia))));
  }
  // The head hair's swing (setSwing): each strand pushed along the scalp, by
  // the square of how far along it a point is from its root, so the fringe
  // and the long layers move and the crown hardly does. Sideways only over
  // the head, and outwards on the trailing side, never into it. At zero the
  // points and directions are exactly the styled ones.
  const swing = s.scalp ? uniform(new Vector3()) : null;
  if (swing) {
    const root = pts.element(first).xyz;
    const out = normalize(p.xyz.sub(vec3(s.scalp.centre.x, s.scalp.centre.y, s.scalp.centre.z)));
    const away = dot(out, swing);
    const push = swing.sub(out.mul(away)).add(out.mul(max(away, 0).mul(0.7))).mul(hash(sIdx).mul(0.5).add(0.75)).mul(s.scalp.radius);
    const reach = (q) => {
      const d = q.sub(root);
      return min(dot(d, d).div(s.scalp.radius ** 2), 1.2);
    };
    at = p.xyz.add(push.mul(reach(p.xyz)));
    T = normalize(pb.xyz.sub(pa.xyz).add(push.mul(reach(pb.xyz).sub(reach(pa.xyz)))));
  }
  const eye = modelWorldMatrixInverse.mul(vec4(cameraPosition, 1)).xyz;
  const toEye = normalize(eye.sub(at));
  const side = cross(T, toEye);
  const sideN = side.div(max(length(side), 1e-6));
  const w = select(live, p.w.mul(s.widen * Math.pow(k, STRAND.widenPow)).mul(STRAND.widen), float(0));
  const ribbon = at.add(sideN.mul(w.mul(tp.y)));

  // Per strand: its pigment (Cycles' melanin, root to tip, each strand
  // varied as Cycles varies it) and roughness, worked out per vertex.
  const v = float(i).div(P - 1);
  const r1 = hash(sIdx);
  const r2 = hash(sIdx.add(7919));
  const melRoot = mat.melanin_root ?? mat.melanin ?? 0.85;
  const melTip = mat.melanin_tip ?? melRoot;
  const red = mat.melanin_redness ?? 0.3;
  const mel = mix(float(melRoot), float(melTip), v).mul(r1.sub(0.5).mul(2 * (mat.random_color ?? 0)).add(1));
  const qty = log(max(float(1).sub(mel), 1e-4)).negate();
  const sigmaV = vec3(0.506, 0.841, 1.653)
    .mul(qty.mul(1 - red))
    .add(vec3(0.343, 0.733, 1.924).mul(qty.mul(red)));
  const beta = float(mat.roughness ?? 0.35).mul(r2.sub(0.5).mul(2 * (mat.random_roughness ?? 0)).add(1));
  // The colour a thick mass of these strands settles to (Chiang's fit,
  // inverted, at the radial roughness), its square root for the bounce.
  const bn = mat.radial_roughness ?? 0.3;
  const P5 = 5.969 - 0.215 * bn + 2.532 * bn ** 2 - 10.73 * bn ** 3 + 5.574 * bn ** 4 + 0.245 * bn ** 5;
  const massColor = exp(sqrt(sigmaV).mul(-P5));

  const m = new StrandNodeMaterial({ side: DoubleSide });
  m.name = 'strands';
  m.positionNode = ribbon;
  m.normalNode = positionViewDirection;
  // Centroid sampled: 4x MSAA shades a pixel once, at its centre, which for
  // a ribbon a pixel wide (or a hair a few pixels long) lies well off the
  // triangle; the strand's values extrapolated there ran away (a white
  // pixel where a 3 mm brow hair caught the fill).
  const sv = (node, name) => varying(node, name).setInterpolation('perspective', 'centroid');
  m.strand = {
    trans: sv(trans.element(first.add(i)), 'vStrandTrans'),
    T: normalize(sv(modelViewMatrix.mul(vec4(T, 0)).xyz, 'vStrandT')),
    sigma: sv(sigmaV, 'vStrandSigma'),
    width: sv(longWidth(beta), 'vStrandWidth'),
    scatterColor: sv(sqrt(massColor), 'vStrandMass'),
    // The cool lights' extra white glint: the head hair's (facial hair,
    // set against Cycles on its own, matches at 1).
    rGain: s.scalp ? STRAND.specR : 1,
    // Facial hair: the skin under it (skinNormals), in view space.
    skin: s.skin
      ? normalize(sv(modelViewMatrix.mul(vec4(
        storage(new StorageBufferAttribute(s.skin, 4), 'vec4', n).toReadOnly().element(min(sIdx, n - 1)).xyz, 0)).xyz, 'vStrandSkin'))
      : null,
  };

  const mesh = new Mesh(g, m);
  mesh.name = 'strands_' + info.file;
  mesh.frustumCulled = false;
  mesh.castShadow = false;
  mesh.receiveShadow = true;
  const shade = shading(s, ptsAttr, transAttr);
  // The head hair also shadows the skin, live (the skin's materials take
  // userData.skinShadow; character.js).
  const skin = s.scalp ? hairOnSkin(s) : null;
  mesh.userData.skinShadow = skin?.nodes ?? null;
  /** The stop's reference: the pose Cycles baked (live.js set). */
  mesh.userData.reference = (lights) => skin?.reference(mesh, lights);
  /** Every frame: the lights where the hair is now; full: the whole hair's transmittance. */
  mesh.userData.light = (renderer, lights, full) => {
    skin?.track(mesh, lights);
    return shade(renderer, mesh, lights, full);
  };
  mesh.userData.setFace = faceWeights
    ? (face) => s.channels.forEach((name, c) => (faceWeights.array[c] = face[name] ?? 0))
    : null;
  mesh.userData.setSwing = swing
    ? (v) => {
        if (!v.lengthSq?.()) return swing.value.set(0, 0, 0);
        const l = v.length();
        mesh.updateWorldMatrix(true, false);
        return swing.value.copy(v).transformDirection(mesh.matrixWorld.clone().invert()).multiplyScalar(l);
      }
    : null;
  // No depth prepass: the strands are geometry-bound (a prepass doubles the
  // ribbons, 320 ms vs 196 at the top stop on an RTX 3050 Ti), and shading
  // the overdraw costs less than drawing them twice.
  return mesh;
}

/**
 * The compute pass behind the transmittance: for every strand point, the
 * light that reaches it through the hair from each of SHADED and from
 * straight above (the ambient). Returns run(renderer, mesh, lights).
 */
function shading(s, ptsAttr, transAttr) {
  const N = s.count * s.points;
  const { tex, origin, extent, vs } = s.grid;
  const pts = storage(ptsAttr, 'vec4', N).toReadOnly();
  const out = storage(transAttr, 'vec4', N);
  const lightPos = SHADED.map(() => uniform(new Vector3(0, 1e3, 0)));
  const up = uniform(new Vector3(0, 1, 0));
  const o = vec3(...origin);
  const ext = vec3(...extent);
  const dmax = Math.hypot(...extent);
  const step = dmax / STRAND.steps;
  const sc = s.scalp;
  const centre = sc ? vec3(sc.centre.x, sc.centre.y, sc.centre.z) : null;
  const r2 = sc ? (sc.radius * 0.97) ** 2 : 0;

  const through = (p, dir) => {
    const tau = float(0).toVar();
    Loop(STRAND.steps, ({ i }) => {
      // Start a cell and a half out: a point's own cell isn't in its way.
      const x = p.add(dir.mul(float(i).mul(step).add(vs * 1.5)));
      // Out of the grid there is no more hair to come (its rim is empty cells):
      // most rays leave it long before the last step.
      const u = x.sub(o).div(ext).toVar();
      If(any(u.lessThan(vec3(0))).or(any(u.greaterThan(vec3(1)))), () => { Break(); });
      tau.addAssign(texture3D(tex, u, 0).r);
    });
    const T = exp(tau.mul(step).mul(STRAND.density).negate());
    if (!centre) return T;
    // The skull: a ray toward the light that enters the sphere is blocked.
    const oc = p.sub(centre);
    const b = dot(oc, dir);
    const c = dot(oc, oc).sub(r2);
    const hits = b.lessThan(0).and(b.mul(b).sub(c).greaterThan(0)).and(c.greaterThan(0));
    return select(hits, float(0), T);
  };

  const point = (idx) => {
    const p = pts.element(idx).xyz;
    const t = lightPos.map((L) => through(p, normalize(L.sub(p))));
    out.element(idx).assign(vec4(t[0], t[1], t[2], through(p, up)));
  };
  const full = Fn(() => {
    If(instanceIndex.lessThan(N), () => point(instanceIndex));
  })().compute(N);
  // One share: every K-th strand from `share`.
  const n = s.count;
  const P = s.points;
  const K = STRAND.shares;
  const share = uniform(0, 'uint');
  const part = Fn(() => {
    const strand = instanceIndex.div(P).mul(K).add(share);
    If(strand.lessThan(n), () => point(strand.mul(P).add(instanceIndex.mod(P))));
  })().compute(Math.ceil(n / K) * P);

  const _v = new Vector3();
  const last = new Vector3(1e9, 0, 0);
  let next = 0;
  let stale = 0; // shares still to redo at the lights' latest place
  return (renderer, mesh, lights, whole) => {
    mesh.updateWorldMatrix(true, false);
    const inv = mesh.matrixWorld.clone().invert();
    SHADED.forEach((name, k) => {
      const l = lights.find((x) => x.name === name && x.visible);
      lightPos[k].value.copy(l ? l.getWorldPosition(_v).applyMatrix4(inv) : _v.set(0, 1e4, 0));
    });
    up.value.set(0, 1, 0).transformDirection(inv);
    // Moved: a ~0.05 degree turn of the head moves the key 0.01 in hair space.
    if (lightPos[0].value.distanceTo(last) > 0.01) {
      last.copy(lightPos[0].value);
      stale = K;
    }
    if (whole) {
      stale = 0;
      return renderer.computeAsync(full);
    }
    if (stale > 0) {
      share.value = next;
      next = (next + 1) % K;
      stale--;
      renderer.compute(part);
    }
    return null;
  };
}

/**
 * The head hair's shadow on the skin, live. The skin's light is Cycles'
 * bake, the hair's shadow in it as the hair lay toward the key in the
 * stop's pose; as he turns his head the light comes from elsewhere. A skin
 * point marches through the hair's density grid toward the key as it is now
 * and as it was in the bake (both in the hair's space, where the skin under
 * the hair barely moves), and the material trades the one for the other:
 *   diffuse * (1 + k T_now) / (1 + k T_bake), k the key's share where the
 *   skin faces it; the key's highlight by T_now - T_bake on its baked shadow.
 * In the stop's pose the two agree and the bake is untouched.
 */
function hairOnSkin(s) {
  const { tex, origin, extent } = s.grid;
  const o = vec3(...origin);
  const ext = vec3(...extent);
  const hi = o.add(ext);
  const toHair = uniform(new Matrix4());
  const keyNow = uniform(new Vector3(0, 1e3, 0));
  const keyRef = uniform(new Vector3(0, 1e3, 0));
  const keyWorld = uniform(new Vector3(0, 1e3, 0));
  const moved = uniform(0);
  const S = STRAND.skinSteps;

  const march = (p, L) => {
    const dir = normalize(L.sub(p));
    // The ray's span inside the grid's box (slabs).
    const inv = vec3(1).div(select(abs(dir).lessThan(vec3(1e-6)), vec3(1e-6), dir));
    const ta = o.sub(p).mul(inv);
    const tb = hi.sub(p).mul(inv);
    const t0 = max(max(max(min(ta.x, tb.x), min(ta.y, tb.y)), min(ta.z, tb.z)), 0);
    const t1 = min(min(max(ta.x, tb.x), max(ta.y, tb.y)), max(ta.z, tb.z));
    const tau = float(0).toVar();
    If(t1.greaterThan(t0), () => {
      const dt = t1.sub(t0).div(S);
      Loop(S, ({ i }) => {
        const x = p.add(dir.mul(t0.add(dt.mul(float(i).add(0.5)))));
        tau.addAssign(texture3D(tex, x.sub(o).div(ext), 0).r.mul(dt));
      });
    });
    return exp(tau.mul(STRAND.density).negate());
  };

  // (T now, T in the bake), once per fragment however often it's read.
  const T = Fn(() => {
    const r = vec2(1, 1).toVar();
    If(moved.greaterThan(0.5), () => {
      const p = toHair.mul(vec4(positionWorld, 1)).xyz;
      r.assign(vec2(march(p, keyNow), march(p, keyRef)));
    });
    return r;
  })().toVar('hairOnSkin');
  const facing = max(dot(normalWorld, normalize(keyWorld.sub(positionWorld))), 0);
  const k = STRAND.skinKey.mul(facing);
  const nodes = {
    diffuse: k.mul(T.x).add(1).div(k.mul(T.y).add(1)),
    delta: T.x.sub(T.y),
  };

  const _v = new Vector3();
  const keyOf = (lights) => lights.find((x) => x.name === 'key' && x.visible);
  return {
    nodes,
    reference(mesh, lights) {
      const l = keyOf(lights);
      if (!l) return;
      mesh.updateWorldMatrix(true, false);
      keyRef.value.copy(l.getWorldPosition(_v)).applyMatrix4(mesh.matrixWorld.clone().invert());
    },
    track(mesh, lights) {
      const l = keyOf(lights);
      if (!l) {
        moved.value = 0;
        return;
      }
      mesh.updateWorldMatrix(true, false);
      toHair.value.copy(mesh.matrixWorld).invert();
      l.getWorldPosition(keyWorld.value);
      keyNow.value.copy(keyWorld.value).applyMatrix4(toHair.value);
      moved.value = keyNow.value.distanceTo(keyRef.value) > 1e-3 ? 1 : 0;
    },
  };
}

/** Hang mesh (rest space of root) on bone so it follows the bone's motion. */
export function attachToBone(mesh, root, bone) {
  root.updateMatrixWorld(true);
  const rest = new Matrix4().copy(root.matrixWorld).invert().multiply(bone.matrixWorld);
  mesh.matrixAutoUpdate = false;
  mesh.matrix.copy(rest.invert());
  bone.add(mesh);
  mesh.updateMatrixWorld(true);
}
