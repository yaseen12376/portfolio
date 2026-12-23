/**
 * What a strands file (realtime.py export_strands) has to be worked into
 * before it can be drawn: its points as floats, how dense the hair is in
 * space, the skin under it. Arithmetic only, half a second of it for all of
 * him, so it runs in the worker (unpack.worker.js) and not on the page's thread.
 */
import { DataUtils } from 'three/src/extras/DataUtils.js';

/** files: { strands, fx, skin }, as they were written; share: STRAND.keep; cells: STRAND.grid. */
export function workHair(files, info, { share, cells }) {
  const buf = files.strands;
  const n = info.count;
  const P = info.points;
  const q = new Uint16Array(buf, 0, n * P * 3);
  const rq = new Uint16Array(buf, n * P * 3 * 2, n * P);
  const keep = Math.min(1, Math.max(0.01, share));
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
    const raw = new Float32Array(files.fx);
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
    const raw = new Float32Array(files.skin);
    skin = new Float32Array(m * 4);
    for (let j = 0; j < m; j++) skin.set([raw[pick[j] * 3], raw[pick[j] * 3 + 1], raw[pick[j] * 3 + 2], 1], j * 4);
  } else if (!head) {
    skin = skinNormals(data, m, P);
  }
  return { data, count: m, fx, channels, fxPerPoint: per, skin, grid: densityGrid(q, rq, info, n, P, cells), scalp: head ? scalpSphere(q, info, n, P) : null };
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
function densityGrid(q, rq, info, n, P, cells) {
  const lo = info.min;
  const size = info.max.map((v, k) => v - lo[k]);
  const span = size.map((v) => v / 65535);
  const rs = info.radius_max / 65535;
  const vs = Math.max(...size) / (cells - 4);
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
  return { half, dims, origin, extent: dims.map((d) => d * vs), vs };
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
  const c = [x[0], x[1], x[2]];
  return { centre: c, radius: Math.sqrt(Math.max(1e-6, x[3] + (c[0] * c[0] + c[1] * c[1] + c[2] * c[2]))) };
}
