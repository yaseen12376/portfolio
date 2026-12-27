"""His jeans, cut again: the same points, moved onto a drawn line. An easy curve from the sweater's band over the hip, a full thigh, a real
taper to the knee, a seat behind, a lower rise; then the folds of worn denim, and where its seams and stitching run.

  python jeans.py        writes P/anim/jeans.npz (v: as modelled, base: without folds, and the distances the denim is drawn by)"""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *

FILE = os.path.join(D, 'P', 'anim', 'jeans.npz')
MID, RISE = -0.0055, 0.022      # the middle of the hips in his stance; how much lower the crotch sits than before

# The cut, by height: the outer and inner line of each leg, seen from the front, and the front and back line, seen from the side.
Z = [0.225, 0.205, 0.180, 0.150, 0.120, 0.090, 0.060, 0.030, 0.000, -0.030, -0.060, -0.090, -0.120, -0.150, -0.185]
CUT = {
    'L': dict(out=[.0800, .0835, .0878, .0915, .0938, .0946, .0944, .0939, .0935, .0932, .0940, .0953, .0965, .0975, .0985],
              ins=[MID, MID, MID, MID, -.0035, .0022, .0088, .0152, .0210, .0245, .0262, .0276, .0290, .0302, .0315],
              fro=[-.1040, -.1020, -.1000, -.1005, -.1025, -.1040, -.1040, -.1025, -.0990, -.0930, -.0872, -.0826, -.0790, -.0760, -.0730],
              bak=[.0270, .0300, .0355, .0350, .0220, .0100, .0010, -.0070, -.0125, -.0120, -.0070, -.0025, .0000, .0015, .0030]),
    'R': dict(out=[-.0945, -.0970, -.1000, -.1022, -.1032, -.1034, -.1028, -.1016, -.1005, -.0988, -.0975, -.0965, -.0957, -.0948, -.0940],
              ins=[MID, MID, MID, MID, -.0082, -.0125, -.0174, -.0222, -.0264, -.0285, -.0288, -.0284, -.0280, -.0276, -.0272],
              fro=[-.1040, -.1015, -.0985, -.0960, -.0930, -.0890, -.0840, -.0780, -.0720, -.0665, -.0618, -.0580, -.0550, -.0525, -.0505],
              bak=[.0270, .0300, .0360, .0365, .0270, .0205, .0160, .0118, .0090, .0110, .0165, .0210, .0235, .0250, .0260])}


def edges(q):
    e = np.unique(np.sort(np.concatenate([q[:, [k, (k + 1) % 4]] for k in range(4)]), 1), axis=0); return e[e[:, 0] != e[:, 1]]


def eased(v, e, times, lam=0.5, hold=None):
    a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]); deg = np.maximum(np.bincount(a, minlength=len(v)), 1)[:, None]; k = lam if hold is None else lam * (1 - hold)[:, None]
    for _ in range(times):
        v = v + k * (np.stack([np.bincount(a, v[b, c], len(v)) for c in range(v.shape[1])], 1) / deg - v)
    return v


def ring(v, q, times):
    """The open edges (hems, waist) evened along themselves."""
    a = np.concatenate([np.sort(q[:, [k, (k + 1) % 4]], 1) for k in range(4)]); u, c = np.unique(a, axis=0, return_counts=True); e = u[(c == 1) & (u[:, 0] != u[:, 1])]; r = np.unique(e); w = eased(v, e, times); out = v.copy(); out[r] = w[r]; return out


def out_of(v, q):
    n = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]]); m = np.zeros_like(v)
    for k in range(4):
        for c in range(3):
            m[:, c] += np.bincount(q[:, k], n[:, c], len(v))
    return unit(m)


def reach(v, left, at):
    """How far each leg goes now, by height: outer, inner, front, back."""
    r = {}
    for s, m in (('L', left), ('R', ~left)):
        P = v[m]; g = 1 if s == 'L' else -1; rows = []
        for z in at:
            k = P[np.abs(P[:, 2] - z) < 0.0045]; x = k[:, 0] * g; rows.append([x.max() * g, x.min() * g, k[:, 1].min(), k[:, 1].max()])
        r[s] = gaussian_filter1d(np.array(rows), 1.2, axis=0, mode='nearest')
    return r


def cut(v, q, left):
    """The jeans on their new line, without folds."""
    e = edges(q); n = np.bincount(e.ravel(), minlength=len(v)); rim = n < 4; hold = rim.astype(float); v = eased(ring(v, q, 30), e, 40, 0.5, hold)      # the old folds out
    c = np.exp(-(np.abs(v[:, 0] - MID) / 0.022) ** 1.5); v[:, 2] -= RISE * c * ss(0.215, 0.150, v[:, 2]) * ss(0.045, 0.125, v[:, 2])      # the rise
    at = np.linspace(-0.185, 0.225, 83); now = reach(v, left, at); z = np.clip(v[:, 2], at[0], at[-1]); new = v.copy(); Y = {}; f = lambda s, k: gaussian_filter1d(np.interp(at, Z[::-1], CUT[s][k][::-1]), 2.5, mode='nearest')
    for s, m in (('L', left), ('R', ~left)):
        o, i, fr, bk = (np.interp(z, at, now[s][:, k]) for k in range(4)); O, I_, FR, BK = (np.interp(z, at, f(s, k)) for k in ('out', 'ins', 'fro', 'bak')); t = (v[:, 0] - i) / (o - i); new[:, 0] = np.where(m, I_ + t * (O - I_), new[:, 0]); Y[s] = FR + (v[:, 1] - fr) / (bk - fr) * (BK - FR)
    k = 0.5 + 0.5 * np.sign(v[:, 0] - MID) * ss(0, 0.030, np.abs(v[:, 0] - MID)); k = np.where(v[:, 2] > 0.110, k, left.astype(float)); new[:, 1] = Y['L'] * k + Y['R'] * (1 - k); up = ss(0.225, 0.255, v[:, 2])[:, None]; new = new * (1 - up) + v * up
    return eased(ring(new, q, 6), e, 6, 0.5, hold)


def crease(x, w, amp):
    """A ridge with a hollow under it: round above, tighter below."""
    y = np.where(x > 0, x / (1.25 * w), x / (0.75 * w)); return amp * (np.exp(-y ** 2) - 0.75 * np.exp(-((x + 1.55 * w) / (0.72 * w)) ** 2))


def folds(v, left, cz):
    """How the denim has taken his shape: fans from the crotch, the pull across the thigh, the smile under the seat, the knees, and the break on the shoe."""
    d = np.zeros(len(v)); x, y, z = v.T; low = v[:, 2].min(); at = np.array(Z); rng = np.random.default_rng(5)
    for s, m in (('L', left), ('R', ~left)):
        g = 1 if s == 'L' else -1; k = lambda n: np.interp(z, at[::-1], CUT[s][n][::-1]); cx, cy = (k('out') + k('ins')) / 2, (k('fro') + k('bak')) / 2; a = np.degrees(np.arctan2((x - cx) * g / np.abs(k('out') - k('ins')), -(y - cy) / (k('bak') - k('fro')))); D_ = np.zeros(len(v)); soft = 1.25 if s == 'L' else 0.85      # his left knee is the bent one
        X, H = (x - MID) * g, z - cz; front = ss(0.10, -0.30, (y - cy) / (k('bak') - k('fro'))); back = 1 - front
        # from the crotch, up and out over the front of the hip: the lines a hip makes when it bends
        for ang, ln, am, w, bow in ((58, 0.080, .0030, .0062, 0.6), (34, 0.094, .0044, .0066, 1.0), (12, 0.088, .0046, .0064, 1.3), (-14, 0.070, .0030, .0060, 1.2)):
            ang += {'L': 3, 'R': -4}[s]; c_, s_ = np.cos(np.radians(ang)), np.sin(np.radians(ang)); u, t = X * c_ + H * s_, H * c_ - X * s_; t = t + bow * 1.6 * u ** 2 - 0.004; D_ += front * ss(0.006, 0.030, u) * ss(ln, ln * 0.45, u) * crease(t, w, am)
        # the pull from the outside of the hip to the inside of the knee
        h = np.clip((z + 0.01) / 0.15, 0, 1); D_ += crease((a - (-46 + 88 * h)) / 90 * 0.045 * -1, 0.0105, 0.0030) * ss(0, 0.25, h) * ss(1, 0.65, h) * ss(100, 70, np.abs(a))
        # under the seat
        for dz, am in ((0.0, .0042), (-0.017, .0026)):
            D_ += back * crease(z - (cz - 0.006 + dz + 0.30 * np.maximum(X - 0.030, 0) ** 1.0 * 0.5), 0.0070, am) * ss(0.004, 0.020, X) * ss(0.088, 0.055, X)
        b = np.minimum(np.abs(a - 180), np.abs(a + 180)) * np.sign(a); kz = -0.012
        # behind the knee, and the slack above and below it in front
        for dh, am, wd, sh in ((.030, .0018, 55, 22), (.004, .0044, 82, -8), (-.024, .0030, 60, 18)):
            D_ += soft * crease(z - (kz + dh + 0.00016 * b * np.sign(sh) + 0.024 * (np.abs(b - sh) / 80) ** 2), 0.0088, am) * ss(wd + 25, wd * 0.35, np.abs(b - sh))
        for dh, am, tilt in ((.030, .0022, .00018), (-.030, .0026, -.00016), (-.050, .0015, .00014)):
            D_ += soft * crease(z - (kz + dh + tilt * a), 0.0080, am) * ss(80, 25, np.abs(a + (20 if dh > 0 else -14)))
        # the break: the cloth is a little long, and sets itself down on the shoe
        lg = 1 if s == 'L' else -1
        for h0, am, w, tilt, mid, wd in ((.030, .0058, .0074, .00006, 0, 130), (.053, .0040, .0072, .00022 * lg, 25 * lg, 105), (.078, .0028, .0074, -.00020 * lg, -30 * lg, 95), (.106, .0014, .0080, .00016 * lg, 20 * lg, 80)):
            D_ += crease(z - (low + h0 + 0.012 * (np.abs(a) / 90) ** 1.4 + tilt * a), w, am) * ss(wd, wd * 0.4, np.abs(a - mid))
        d = np.where(m, D_, d)
    wob = sum(rng.normal(0, 1) * np.sin(v @ (rng.normal(0, 1, 3) * [44, 44, 17]) + rng.uniform(0, 6.28)) for _ in range(9)) / 3
    return d + 0.0010 * wob * ss(0.20, 0.13, z) * ss(low, low + 0.03, z)


def to_line(P, L_):
    """Signed distance in a plane from points P to a drawn line L_ (left of its way: plus), and how far along it."""
    a, b = L_[:-1], L_[1:]; ab = b - a; t = np.clip(((P[:, None] - a) * ab).sum(-1) / (ab * ab).sum(-1), 0, 1); c = a + t[..., None] * ab; r = P[:, None] - c; d = np.linalg.norm(r, axis=-1); k = d.argmin(1); i = np.arange(len(P)); s = np.sign(ab[k, 0] * r[i, k, 1] - ab[k, 1] * r[i, k, 0]); return d[i, k] * np.where(s == 0, 1, s)


def round_leg(v, left):
    """Where a point is on its leg: the way round (0 in front, 90 outside, 180 behind, -90 inside), and the leg's radius there."""
    z = v[:, 2]; at = np.array(Z)[::-1]; o, i, f, b = (np.where(left, np.interp(z, at, CUT['L'][k][::-1]), np.interp(z, at, CUT['R'][k][::-1])) for k in ('out', 'ins', 'fro', 'bak')); w = np.abs(o - i)
    return np.degrees(np.arctan2((v[:, 0] - (o + i) / 2) * np.where(left, 1, -1) / w, -(v[:, 1] - (f + b) / 2) / (b - f))), 0.25 * (w + b - f)


def on_cloth(v, a, side, way, z):
    """Points on the cloth from their way round (degrees) and height."""
    P = np.stack([a[side] * 0.00096, v[side][:, 2]], 1); w = np.exp(-0.5 * ((P[None] - np.stack([way * 0.00096, z], 1)[:, None]) ** 2).sum(-1) / 0.0026 ** 2) + 1e-14; return gaussian_filter1d((w[..., None] * v[side][None]).sum(1) / w.sum(1, keepdims=True), 1.0, axis=0, mode='nearest')


def off_curve(v, flat, C, F_):
    """Distance in space from a line C on the cloth; its sign from the same line F_ laid flat."""
    a, ab = C[:-1], np.diff(C, axis=0); r = v[:, None] - a; t = np.clip((r * ab).sum(-1) / (ab * ab).sum(-1), 0, 1); return np.linalg.norm(r - t[..., None] * ab, axis=-1).min(1) * np.sign(to_line(flat, F_) + 1e-12)


def seams(v, q, rest, left, cz):
    """Distances from the seams, for the denim to draw them by. Each is measured smoothly past where it is used; `rear` says what is front and what is back."""
    n = len(v); e = np.concatenate([edges(q), q[:, [0, 2]], q[:, [1, 3]]]); w = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); G = coo_matrix((np.concatenate([w, w]), (np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]))), (n, n)).tocsr(); mid = np.nonzero(np.abs(rest[:, 0]) < 0.0015)[0]
    m = np.minimum(dijkstra(G, indices=mid, min_only=True), 0.09) * np.where(left, 1, -1); z = v[:, 2]; a, r = round_leg(v, left); out = dict(mid=m); t = np.linspace(0, 1, 30)
    J_ = np.concatenate([[[0.0215, 0.30], [0.0215, cz + 0.046]], np.stack([0.0215 * np.cos(t[1:] * np.pi / 2) ** 0.62, cz + 0.046 - 0.026 * np.sin(t[1:] * np.pi / 2) ** 0.85], 1)]); out['fly'] = to_line(np.stack([m, z], 1), J_)
    flat = np.stack([a * 0.00096, z], 1); pk = np.full(n, 0.09)
    for s, k in (('L', left), ('R', ~left)):      # the front pockets: from the waist, a little out from the middle, round to the side seam
        way, hz = 30 + 78 * t ** 1.25, 0.222 - 0.066 * t ** 1.9; C = on_cloth(v, a, k, way, hz); out['pocket' + s] = C[t < 0.86]; pk[k] = off_curve(v[k], flat[k], C, np.stack([way * 0.00096, hz], 1))
    out['pocket'] = -pk; y0 = np.empty(n)
    for k in (left, ~left):
        h = np.linspace(-0.24, 0.29, 90); y0[k] = np.interp(z[k], h, on_cloth(v, a, k, np.full(90, 99.0), h)[:, 1])
    out['rear'] = v[:, 1] - y0; out['yoke'] = z - (0.176 + 0.22 * np.abs(v[:, 0] - MID)); bp = np.full(n, 0.09)
    for sg, k in ((1, left), (-1, ~left)):      # back pockets: five corners, a little lower at the side
        c = np.array([MID + sg * 0.0470, 0.143]); s_ = np.array([[-.0225, .026], [.0225, .029], [.0205, -.017], [.0, -.0275], [-.0205, -.018], [-.0225, .026]]) * [sg, 1] + c; p = v[k][:, [0, 2]]; a_, b_ = s_[:-1], s_[1:]; up = (a_[:, 1] > p[:, 1:2]) != (b_[:, 1] > p[:, 1:2]); cross = up & (p[:, :1] < (b_[:, 0] - a_[:, 0]) * (p[:, 1:2] - a_[:, 1]) / (b_[:, 1] - a_[:, 1] + 1e-12) + a_[:, 0]); bp[k] = np.abs(to_line(p, s_)) * np.where(cross.sum(1) % 2 == 1, 1, -1)      # (plus: inside the pocket)
    out['back'] = bp
    # the side seam a little behind the hip bone, the inner seam well behind: from in front a leg shows neither. (The sine of the way round has no jump; the cosine tells the seam from the line opposite.)
    for k, a0 in (('outs', 99), ('inns', -122)):
        out[k] = r * np.sin(np.radians(a - a0)); out[k + 'on'] = np.cos(np.radians(a - a0)) - (0 if k == 'outs' else 3.0 * ss(cz - 0.012, cz + 0.004, z))
    return out


def on_shoes(v, q, left, room=0.0048):
    """The hem set down on the shoe: whole patches of cloth move out together until none of it is inside, then the edge is evened."""
    from stage import Look
    look = Look(Rig()); low = v[:, 2].min(); e = edges(q); new = v.copy(); worst = []
    for s, k in (('L', left), ('R', ~left)):
        near = [n for n in look.parts if n.startswith('upper' + s) or n.startswith('lace' + s)]; P = np.concatenate([look.parts[n]['v'] for n in near]); N = np.concatenate([out_of(look.parts[n]['v'], look.parts[n]['q']) for n in near]); c = P[P[:, 2] > np.quantile(P[:, 2], 0.6)].mean(0); o = ((N[:, :2] * (P - c)[:, :2]).sum(1) > 0.25 * np.linalg.norm((P - c)[:, :2], axis=1)) | ((N[:, 2] > 0.3) & (P[:, 1] < c[1] - 0.025)); P, N = P[o], N[o]; tree = cKDTree(P); i = np.nonzero(k & (v[:, 2] < low + 0.075))[0]
        for it in range(24):
            d, j = tree.query(new[i], k=6); a = 1 / np.maximum(d, 1e-4) ** 2; a /= a.sum(1, keepdims=True); n = unit(np.einsum('pk,pkc->pc', a, N[j])); side = new[i] - c; side[:, 2] = 0; n = unit(n * [1, 1, 0.35] + 0.35 * unit(side)); sd = (a * np.einsum('pkc,pkc->pk', new[i][:, None] - P[j], N[j])).sum(1); push = np.zeros_like(v); g = np.where(d[:, 0] < 0.02, np.clip(room - sd, 0, 0.004), 0); push[i] = n * g[:, None]
            if it == 0 or g.max() < 2e-4:
                worst.append(round(float(np.max(room - sd[d[:, 0] < 0.02])), 4))
            far = eased(push, e, 12); size = lambda x: np.linalg.norm(x, axis=1)[:, None]; new = new + np.where(size(far) > size(push) * 0.6, far * 1.3, 0.6 * push + 0.4 * far)
            m = (ss(low + 0.040, low + 0.012, new[:, 2]) * k)[:, None]; new = ring(new * (1 - m) + eased(new, e, 1, 0.5) * m, q, 2)
    for _ in range(14):      # where that left a fold sharper than denim makes
        N = out_of(new, q); m = eased(N, e, 1, 1.0); t = 1 - np.linalg.norm(m, axis=1); t = np.maximum(t, eased(t[:, None], e, 2, 1.0)[:, 0] * 1.5); new = new + (0.6 * ss(0.03, 0.14, t) * ss(low + 0.10, low + 0.07, new[:, 2]))[:, None] * (eased(new, e, 1, 1.0) - new)
    print('HEM inside the shoe before by', worst); return ring(new, q, 4)


def make():
    z = np.load(os.path.join(D, 'P', 'anim', 'puppet.npz')); info = Rig().info['trousers']; M = np.array(info['matrix']); v = z['trousers/v'].astype(float) @ M[:3, :3].T + M[:3, 3]; li, ls_ = z['trousers/li'], z['trousers/ls']; tr = np.load(os.path.join(D, 'P', 'trousers.npz')); rest = tr['rest'].astype(float); q = tr['li'].reshape(-1, 4); left = rest[:, 0] > 0
    b = cut(v, q, left); b[:, 2] += 0.030 * ss(0.208, 0.226, b[:, 2])      # (the top reaches well up under the sweater)
    mid = np.abs(rest[:, 0]) < 0.0015; cz = b[mid][:, 2].min(); d = folds(b, left, cz); w = b + out_of(b, q) * d[:, None]; e = edges(q); w = on_shoes(ring(eased(w, e, 1, 0.35), q, 3), q, left)
    np.savez(FILE, v=w.astype(np.float32), base=b.astype(np.float32), ridge=d.astype(np.float32), crotch=cz, **{k: x.astype(np.float32) for k, x in seams(w, q, rest, left, cz).items()}); print('JEANS crotch at %.3f, folds %.4f..%.4f' % (cz, d.min(), d.max()))


if __name__ == '__main__':
    make()
