"""The resume in his hand: a sheet of stiff paper that lies on the floor, is taken by a corner, read, and thrown.

  python paper.py <A>/contact_act.npz      writes <A>/contact_act_sheet.npz: v (a frame each, its points), q (its cells), uv, held (first, last frame in his hand)

It is held only where his fingers are (corner, and how the hand is turned); the rest follows by its own stiffness, weight, and the air. What is front, on the
floor: the way he would read it from where he kneels."""
import os
import sys

import numba as nb
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts.moves import *

WIDE, TALL, NX, NY = 0.200, 0.283, 15, 21
LIMBS = (('thigh.L', 'shin.L', 0.058), ('shin.L', 'foot.L', 0.050), ('thigh.R', 'shin.R', 0.058), ('shin.R', 'foot.R', 0.050), ('foot.L', 'toe.L', 0.036), ('foot.R', 'toe.R', 0.036), ('pelvis', 'chest', 0.094), ('uparm.L', 'loarm.L', 0.042), ('loarm.L', 'hand.L', 0.036))      # what of him it can meet: from, to, how thick
AT = np.array([WIDE - 0.022, -TALL / 2 + 0.030])          # where on it his fingers are: (from its left edge, up from its middle)
LIES = -15.0                                             # how it is turned on the floor, from straight before him: clear of his shoe
CURL = 60.0                                              # how far its right edge has curled up, in degrees
GRAV, AIR, SUB = 7.1, 5.0, 40                            # (one unit of him is 1.38 m)


@nb.njit(cache=True)
def run(x, v, limbs, wide, pin, a, b, rest, soft, frames, fl, h, sub, cells, out):
    lam = np.zeros(len(a))
    for f in range(1, len(frames)):
        for s in range(sub):
            w = (s + 1) / sub; n = np.zeros_like(x)
            for c in cells:
                i, j, k, l = c[0], c[1], c[2], c[3]; ax, ay, az = x[k, 0] - x[i, 0], x[k, 1] - x[i, 1], x[k, 2] - x[i, 2]; bx, by, bz = x[l, 0] - x[j, 0], x[l, 1] - x[j, 1], x[l, 2] - x[j, 2]; nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
                for o in c:
                    n[o, 0] += nx; n[o, 1] += ny; n[o, 2] += nz
            old = x.copy()
            for i in range(len(x)):
                if pin[f, i]:
                    x[i] = frames[f - 1, i] * (1 - w) + frames[f, i] * w; continue
                q = np.sqrt((n[i] ** 2).sum()) + 1e-12; m = n[i] / q; through = (v[i] * m).sum(); v[i] -= m * through * min(1.0, AIR * (0.4 + abs(through)) * h); v[i, 2] -= GRAV * h; x[i] += v[i] * h
            lam[:] = 0
            for _ in range(3):
                for e in range(len(a)):
                    i, j = a[e], b[e]; wi, wj = (0.0 if pin[f, i] else 1.0), (0.0 if pin[f, j] else 1.0)
                    if wi + wj == 0:
                        continue
                    d0, d1, d2 = x[i, 0] - x[j, 0], x[i, 1] - x[j, 1], x[i, 2] - x[j, 2]; l = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2) + 1e-12; al = soft[e] / (h * h); dl = (-(l - rest[e]) - al * lam[e]) / (wi + wj + al); lam[e] += dl; g = dl / l; x[i, 0] += wi * g * d0; x[i, 1] += wi * g * d1; x[i, 2] += wi * g * d2; x[j, 0] -= wj * g * d0; x[j, 1] -= wj * g * d1; x[j, 2] -= wj * g * d2
            for m in range(len(wide)):
                p0, p1 = limbs[f - 1, m, 0] * (1 - w) + limbs[f, m, 0] * w, limbs[f - 1, m, 1] * (1 - w) + limbs[f, m, 1] * w; e0, e1, e2 = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]; ee = e0 * e0 + e1 * e1 + e2 * e2
                for i in range(len(x)):
                    if pin[f, i]:
                        continue
                    k = min(1.0, max(0.0, ((x[i, 0] - p0[0]) * e0 + (x[i, 1] - p0[1]) * e1 + (x[i, 2] - p0[2]) * e2) / ee)); g0, g1, g2 = x[i, 0] - p0[0] - k * e0, x[i, 1] - p0[1] - k * e1, x[i, 2] - p0[2] - k * e2; l = np.sqrt(g0 * g0 + g1 * g1 + g2 * g2) + 1e-12
                    if l < wide[m]:
                        l = (wide[m] - l) / l; x[i, 0] += g0 * l; x[i, 1] += g1 * l; x[i, 2] += g2 * l
            for i in range(len(x)):
                if x[i, 2] < fl and not pin[f, i]:
                    x[i, 2] = fl; old[i, 0] += 0.6 * (x[i, 0] - old[i, 0]); old[i, 1] += 0.6 * (x[i, 1] - old[i, 1])
                v[i] = (x[i] - old[i]) / h * 0.9994
        out[f] = x


def shape():
    """The page as it is by itself: flat on his left, its right edge curling up towards the reader. (points, the same laid flat, cells, where he holds it)"""
    gx, gy = np.meshgrid(np.linspace(0, WIDE, NX), np.linspace(-TALL / 2, TALL / 2, NY)); q = np.stack([gx.ravel(), gy.ravel(), 0 * gx.ravel()], 1); s = np.linspace(0, WIDE, 2001); a = np.radians(CURL) * (s / WIDE) ** 2; ds = s[1]
    X_, Z_ = np.r_[0, np.cumsum(np.cos(a[:-1])) * ds], np.r_[0, np.cumsum(np.sin(a[:-1])) * ds]; at = lambda x: np.stack([np.interp(x, s, X_), np.interp(x, s, Z_)], -1); b = at(q[:, 0]); bent = np.stack([b[:, 0], q[:, 1], b[:, 1]], 1); g = at(AT[0]); id_ = np.arange(NX * NY).reshape(NY, NX)
    return bent, q, np.stack([id_[:-1, :-1], id_[:-1, 1:], id_[1:, 1:], id_[1:, :-1]], -1).reshape(-1, 4), np.array([g[0], AT[1], g[1]])


def sheet(d):
    F = len(d['R']); H = d['R'][:, IX['hand.R']]; C = d['corner']; m = np.round(d['marks'] * 30).astype(int); PICK, UP, READ, NOD, WIND, DEAL, FREE = m; bent, q, cells, g = shape(); q0 = bent - g; id_ = np.arange(NX * NY).reshape(NY, NX); fl = d['lies'][2] - g[2]; print('  the page lies %.1f mm of the model over the floor' % ((fl - float(d['floor'])) * 1000))
    # which way it is turned (its right, its up, its face): on the floor; and from his eyes on as he holds it (acts/contact.py)
    W = turn(np.array([-66.0 + LIES]))[0]; f_ = np.arange(F); floor_ = np.stack([W @ [-1.0, 0, 0], W @ [0, -1.0, 0], np.array([0, 0, 1.0])], 1)
    late = np.repeat(d['rel'][None], F, 0)      # (up to his eyes in one sweep, into the hold he reads it in; from there on it goes with his hand)
    turned = slerp(np.repeat(floor_[None], F, 0), H @ late, S5(PICK + 2, READ - 6, f_)); inh = np.einsum('fji,fjk->fik', H, turned); step = lambda M: np.degrees(np.arccos(np.clip((np.einsum('fij,fij->f', M[1:], M[:-1]) - 1) / 2, -1, 1)))
    print('  it turns by up to %.1f degrees a picture up to his eyes, in his fingers by up to %.1f; in the throw by %.1f, in his fingers by %.1f' % (step(turned)[PICK:READ].max(), step(inh)[PICK:READ].max(), step(turned)[WIND:FREE].max(), step(inh)[WIND:FREE].max()))
    lying = d['lies'] + q0 @ floor_.T; goal = C[:, None] + np.einsum('fij,pj->fpi', turned, q0); grip = np.linalg.norm(q0, axis=1) < 0.036
    A_, B_, L_, K_ = [], [], [], []
    for (dx, dy, k) in ((1, 0, 0), (0, 1, 0), (1, 1, 1e-9), (1, -1, 1e-9), (2, 0, 1e-8), (0, 2, 1e-8), (4, 0, 2e-8), (0, 4, 2e-8), (3, 3, 2e-8), (3, -3, 2e-8), (8, 0, 5e-8), (0, 8, 5e-8), (6, 6, 5e-8), (6, -6, 5e-8), (0, 16, 1e-7), (12, 0, 1e-7)):
        for y in range(NY):
            for x in range(NX):
                if 0 <= x + dx < NX and 0 <= y + dy < NY:
                    i, j = id_[y, x], id_[y + dy, x + dx]; A_.append(i); B_.append(j); L_.append(np.linalg.norm(bent[i] - bent[j])); K_.append(k)
    pin = np.zeros((F, len(q)), bool); pin[:FREE] = grip; pin[:PICK] = True; goal[:PICK] = lying; o = np.zeros((F, len(q), 3)); o[:PICK] = lying; x = lying.copy(); part = slice(PICK - 1, F); t_ = o[part].copy()
    J = d['joints']; limbs = np.stack([np.stack([J[:, IX[p_]], J[:, IX[q_]]], 1) for p_, q_, _ in LIMBS], 1); run(x, np.zeros_like(x), limbs[part], np.array([w_ for _, _, w_ in LIMBS]), pin[part], np.array(A_), np.array(B_), np.array(L_), np.array(K_), goal[part], fl, 1 / 30 / SUB, SUB, cells, t_); t_[0] = lying; o[part] = t_; uv = np.stack([q[:, 0] / WIDE, (q[:, 1] / TALL) + 0.5], 1); return dict(v=o.astype(np.float32), q=cells, uv=uv, held=np.array([PICK, FREE - 1]), grip=grip)


if __name__ == '__main__':
    f = sys.argv[1]; d = dict(np.load(f)); s = sheet(d); np.savez(f[:-4] + '_sheet.npz', **s); v = s['v']; print('SHEET', v.shape, 'fastest %.1f px a picture' % (np.linalg.norm(np.diff(v[:s['held'][1]], axis=0), axis=2).max() * PX))
