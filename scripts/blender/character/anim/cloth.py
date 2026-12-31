"""His clothes through an act: the finished sweater and jeans, simulated over his moving body.

  python cloth.py <act.npz>        writes <act>_cloth.npz (every garment's points per frame, in the puppet's order)

Each point is drawn to where the bones carry it (loosely at elbows and knees, firmly at shoulders and hips), keeps its distance to
its neighbours as woven cloth does (hard to stretch, easy to buckle), rests on the body, the shoes and what lies under it, and feels
only the change of gravity: the way the clothes were modelled already hangs."""
import os
import sys
import time

import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act import *
from stage import D, Look, quads
import band as BAND
import lap
import legs_apart as LA

SUB, G0, SETTLE, COME = 16, 6.4, 22, 34


@njit(cache=True, fastmath=True)
def solve(x, v, T0, T1, w, pin, gd, I, Jx, L, ks, kc, B0, B1, N0, N1, ci, cw, off, own, fr, A0, A1, U0, U1, l0, l1, dt, sub, damp):
    """One picture's time. x, v: cloth. T0, T1: where the bones carry it. w: how firmly (rad/s). ci, cw, off: what each point may rest on.
    A, U, l: the side it belongs to: from A no further than l along U (legs_apart.py)."""
    n = len(x); m = len(I); h = dt / sub; px = np.empty_like(x)
    for s in range(sub):
        a0, a1 = s / sub, (s + 1) / sub
        for i in range(n):
            for c in range(3):
                t = T0[i, c] * (1 - a1) + T1[i, c] * a1; tv = (T1[i, c] - T0[i, c]) / dt; px[i, c] = x[i, c]
                if pin[i]:
                    x[i, c] = t; v[i, c] = tv
                else:
                    k = w[i]; v[i, c] = (v[i, c] + h * (k * k * (t - x[i, c]) + 2 * k * tv + gd[i, c])) / (1 + h * 2 * k); v[i, c] = tv + (v[i, c] - tv) * damp; x[i, c] += h * v[i, c]
        for e in range(m):
            i, j = I[e], Jx[e]; wi, wj = 0.0 if pin[i] else 1.0, 0.0 if pin[j] else 1.0
            if wi + wj == 0:
                continue
            d0, d1, d2 = x[i, 0] - x[j, 0], x[i, 1] - x[j, 1], x[i, 2] - x[j, 2]; l = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2) + 1e-12; k = ks[e] if l > L[e] else kc[e]; g = k * (l - L[e]) / l / (wi + wj)
            x[i, 0] -= wi * g * d0; x[i, 1] -= wi * g * d1; x[i, 2] -= wi * g * d2; x[j, 0] += wj * g * d0; x[j, 1] += wj * g * d1; x[j, 2] += wj * g * d2
        for q in range(ci.shape[0]):
            for i in range(n):
                if pin[i] or off[q, i] < -0.5:
                    continue
                sd = 0.0; n0 = n1 = n2 = b0 = b1 = b2 = 0.0
                for k in range(ci.shape[2]):
                    j = ci[q, i, k]; W = cw[q, i, k]; p0, p1, p2 = (B0[j, 0] * (1 - a1) + B1[j, 0] * a1, B0[j, 1] * (1 - a1) + B1[j, 1] * a1, B0[j, 2] * (1 - a1) + B1[j, 2] * a1); m0, m1, m2 = (N0[j, 0] * (1 - a1) + N1[j, 0] * a1, N0[j, 1] * (1 - a1) + N1[j, 1] * a1, N0[j, 2] * (1 - a1) + N1[j, 2] * a1)
                    sd += W * ((x[i, 0] - p0) * m0 + (x[i, 1] - p1) * m1 + (x[i, 2] - p2) * m2); n0 += W * m0; n1 += W * m1; n2 += W * m2; b0 += W * (B1[j, 0] - B0[j, 0]); b1 += W * (B1[j, 1] - B0[j, 1]); b2 += W * (B1[j, 2] - B0[j, 2])
                g = off[q, i] - sd
                if g > 0:
                    g = min(g, 0.004); l = np.sqrt(n0 * n0 + n1 * n1 + n2 * n2) + 1e-12; n0 /= l; n1 /= l; n2 /= l; x[i, 0] += g * n0; x[i, 1] += g * n1; x[i, 2] += g * n2
                    r0, r1, r2 = x[i, 0] - px[i, 0] - b0 / sub, x[i, 1] - px[i, 1] - b1 / sub, x[i, 2] - px[i, 2] - b2 / sub; rn = r0 * n0 + r1 * n1 + r2 * n2; f = fr[q]; x[i, 0] -= f * (r0 - rn * n0); x[i, 1] -= f * (r1 - rn * n1); x[i, 2] -= f * (r2 - rn * n2)
        for i in range(n):
            if not pin[i] and l1[i] < 1.0:
                s_ = -(l0[i] * (1 - a1) + l1[i] * a1); u0, u1, u2 = U0[i, 0] * (1 - a1) + U1[i, 0] * a1, U0[i, 1] * (1 - a1) + U1[i, 1] * a1, U0[i, 2] * (1 - a1) + U1[i, 2] * a1; l = np.sqrt(u0 * u0 + u1 * u1 + u2 * u2) + 1e-12; u0 /= l; u1 /= l; u2 /= l
                s_ += (x[i, 0] - A0[i, 0] * (1 - a1) - A1[i, 0] * a1) * u0 + (x[i, 1] - A0[i, 1] * (1 - a1) - A1[i, 1] * a1) * u1 + (x[i, 2] - A0[i, 2] * (1 - a1) - A1[i, 2] * a1) * u2
                if s_ > 0:
                    x[i, 0] -= s_ * u0; x[i, 1] -= s_ * u1; x[i, 2] -= s_ * u2
        for i in range(n):
            if not pin[i]:
                for c in range(3):
                    v[i, c] = (x[i, c] - px[i, c]) / h


def normals(P, q):
    """Per point, for a series of frames (F, points, 3)."""
    n = np.cross(P[:, q[:, 2]] - P[:, q[:, 0]], P[:, q[:, 3]] - P[:, q[:, 1]]); out = np.zeros_like(P)
    for f in range(len(P)):
        for c in range(3):
            out[f, :, c] = sum(np.bincount(q[:, k], n[f, :, c], P.shape[1]) for k in range(4))
    return unit(out)


def graph(q, n):
    e = np.unique(np.sort(np.concatenate([q[:, [k, (k + 1) % 4]] for k in range(4)]), 1), axis=0); e = e[e[:, 0] != e[:, 1]]; return e


def smoothing(e, n):
    a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]); deg = np.maximum(np.bincount(a, minlength=n), 1)
    return lambda v: np.stack([np.bincount(a, v[b, c], n) for c in range(v.shape[1])], 1) / deg[:, None]


def across(q, e, n):
    """Pairs two edges apart, straight on through a quad mesh: what resists bending."""
    nb = [[] for _ in range(n)]; fs = [set() for _ in range(n)]
    for a, b in e.tolist():
        nb[a].append(b); nb[b].append(a)
    for k, f in enumerate(q.tolist()):
        for a in f:
            fs[a].add(k)
    out = []
    for m in range(n):
        if len(nb[m]) == 4:
            for i in range(4):
                for j in range(i + 1, 4):
                    if not (fs[nb[m][i]] & fs[nb[m][j]] & fs[m]):
                        out.append((nb[m][i], nb[m][j]))
    return np.array(out)


class Garment:
    def __init__(self, v, q, rest, pin, w, stretch, shear, bend, keep):
        """keep: how much of the modelled folds the cloth remembers (0: flat as cut, 1: as modelled)."""
        n = len(v); e = graph(q, n); d = np.concatenate([q[:, [0, 2]], q[:, [1, 3]]]); b = across(q, e, n); ln = lambda P, x: np.linalg.norm(P[x[:, 0]] - P[x[:, 1]], axis=1); cut = lambda x, k: ln(rest, x) * (1 - k) + ln(v, x) * k
        self.e, self.q, self.v, self.pin, self.w = e, q, v, pin, w; g = np.random.default_rng(1); S = [(e, np.maximum(cut(e, keep[0]), 0.97 * ln(v, e)), stretch), (d, cut(d, keep[0]), shear), (b, cut(b, keep[1]), bend)]; I = np.concatenate([x for x, _, _ in S]); L = np.concatenate([l for _, l, _ in S]); ks = np.concatenate([np.full(len(x), k[0]) for x, _, k in S]); kc = np.concatenate([np.full(len(x), k[1]) for x, _, k in S]); o = np.concatenate([g.permutation(len(I))]); self.I, self.J, self.L, self.ks, self.kc = I[o, 0].astype(np.int64), I[o, 1].astype(np.int64), L[o], ks[o], kc[o]

    def run(self, T_, gd, B, N, sets, dt, Bv=None, side=None):
        """sets: [(indices into the collider's points, distance kept per point (nan: none), friction, own)].
        own > 0: the limb inside this garment. A point then rests on the skin near its own place there (Bv: the collider as modelled),
        not on whatever is nearest: cloth that a quick turn has pushed past the middle of an arm would come out on the wrong side."""
        A_, U_, l_ = side or (np.zeros_like(T_, float), np.zeros_like(T_, float), np.full(T_.shape[:2], 9.0)); x, v = T_[0].astype(float).copy(), np.zeros_like(T_[0], float); out = np.empty_like(T_, np.float32); out[0] = x; fr = np.array([s[2] for s in sets]); off = np.stack([np.where(np.isnan(s[1]), -1.0, s[1]) for s in sets])
        for f in range(1, len(T_)):
            ci = np.zeros((len(sets), len(x), 4), np.int64); cw = np.zeros((len(sets), len(x), 4)); near = off.copy()
            for k, (ix, o_, _, own) in enumerate(sets):
                m = off[k] > -0.5; at = (B[f - 1][ix], x[m]) if not own else (np.concatenate([B[f - 1][ix], own * Bv[ix]], 1), np.concatenate([x[m], own * self.v[m]], 1)); d, j = cKDTree(at[0]).query(at[1], k=4, workers=4); w = 1 / np.maximum(d, 1e-4) ** 2; cw[k, m] = w / w.sum(1, keepdims=True); ci[k, m] = ix[j]; near[k, np.nonzero(m)[0][d[:, 0] > (0.090 if own else 0.030)]] = -1      # (only what is really near: past a surface's edge its plane goes on)
            solve(x, v, T_[f - 1].astype(float), T_[f].astype(float), self.w, self.pin, gd[f].astype(float), self.I, self.J, self.L, self.ks, self.kc, B[f - 1].astype(float), B[f].astype(float), N[f - 1].astype(float), N[f].astype(float), ci, cw, near, off, fr, A_[f - 1], A_[f], U_[f - 1], U_[f], l_[f - 1], l_[f], dt, SUB, 0.985); out[f] = x
        return out


def gap(x, B, N, ix, most, least=0.0):
    """How far each point is from a surface as modelled, at most `most`: what it keeps."""
    d, j = cKDTree(B[ix]).query(x, k=4); w = 1 / np.maximum(d, 1e-4) ** 2; w /= w.sum(1, keepdims=True); j = ix[j]; sd = (w * np.einsum('pkc,pkc->pk', x[:, None] - B[j], N[j])).sum(1); return np.clip(sd, least, most), sd


def lead_in(rig, R, root):
    """From the way he was modelled into the first pose, and a moment to settle: so the folds of the first picture have a past."""
    u = ss(0, 1, np.arange(COME) / (COME - 1)); f = R[0, 0] @ np.array([0, -1.0, 0]); Y = turn(np.degrees(np.arctan2(f[0], -f[1]))); I = np.broadcast_to(Y, (COME,) + R.shape[1:]); R0 = slerp(np.array(I), np.repeat(R[:1], COME, 0), u)      # (on the spot, already facing that way)
    q = np.repeat(root[:1], COME, 0); q[:, 2] = rig.J[0, 2] * (1 - u) + root[0, 2] * u
    return np.concatenate([R0, np.repeat(R[:1], SETTLE, 0), R]), np.concatenate([q, np.repeat(root[:1], SETTLE, 0), root])


def within(v, W, names, tv, tq, room=0.0045):
    """The legs he hangs the jeans on, slimmed until they fit inside the cut (nobody sees them)."""
    m = W[:, [i for i, x in enumerate(names) if x.split('.')[0] in ('thigh', 'shin', 'pelvis')]].sum(1); i = np.nonzero((m > 0.4) & (v[:, 2] < 0.21) & (v[:, 2] > -0.20))[0]; N = normals(tv[None], tq)[0]; tree = cKDTree(tv); w = v.copy(); far = 0.0
    for _ in range(6):
        d, j = tree.query(w[i], k=4); a = 1 / np.maximum(d, 1e-4) ** 2; a /= a.sum(1, keepdims=True); n = unit(np.einsum('pk,pkc->pc', a, N[j])); s = (a * np.einsum('pkc,pkc->pk', w[i][:, None] - tv[j], N[j])).sum(1); g = np.maximum(s + room, 0); far = max(far, g.max()); w[i] -= n * g[:, None]
    return w, far


def body(rig, H, F, jeans=None):
    """The body without its muscles, and its normals, per frame."""
    z = rig.fig; li, ls, lt = z['li'], z['ls'], z['lt']; q = np.stack([li[ls + np.minimum(k, lt - 1)] for k in range(4)], 1); v = z['seq'][-1].astype(float); n = len(v); avg = smoothing(graph(q, n), n); names = [str(x) for x in z['names']]; keep = np.clip(1.5 * z['W'][:, [i for i, x in enumerate(names) if x.split('.')[0] in ('hand', 'foot')]].sum(1), 0, 1)[:, None]
    for _ in range(14):
        v = v + 0.5 * (1 - keep) * (avg(v) - v)
    O = rig.weights(z['W'], names, v)
    if jeans is not None:
        v, far = within(v, z['W'], names, *jeans); print('LEGS slimmed by up to %.4f' % far)
    P = rig.skin(v, O, H).astype(np.float32); return v, P, normals(P, q), names, z['W'], q


def tuck(X, look, R, p, H, rig, room=0.0035):
    """The top of the jeans kept inside the sweater's ribbed band, and one easy line below it."""
    h = look.parts['hem']; low = h['v'][:, 2].min(); m = h['v'][:, 2] < low + 0.022; P = rig.skin(h['v'][m], h['O'][m], H); loc = lambda Q: np.einsum('fji,fpj->fpi', R[:, 0], Q - p[:, :1]) + rig.J[0]; t = look.parts['trousers']; T = loc(rig.skin(t['v'], t['O'], H).astype(float)); hang = ss(low - 0.010, low - 0.050, t['v'][:, 2]); P, Q = loc(P), loc(X.astype(float)); th0 = np.arctan2(P[..., 0] - P[..., 0].mean(1, keepdims=True), P[..., 1] - P[..., 1].mean(1, keepdims=True)); nb = 72
    for f in range(len(X)):
        c = P[f].mean(0)[:2]; r = np.linalg.norm(P[f, :, :2] - c, axis=1); k = ((th0[f] + np.pi) / (2 * np.pi) * nb).astype(int) % nb; g = np.full(nb, np.inf); np.minimum.at(g, k, r); bad = ~np.isfinite(g); g[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), g[~bad], period=nb); g = gaussian_filter1d(g, 1.2, mode='wrap'); near = Q[f, :, 2] > low - 0.14; q = Q[f, near]; d = q[:, :2] - c; rr = np.linalg.norm(d, axis=1); th = (np.arctan2(d[:, 0], d[:, 1]) + np.pi) / (2 * np.pi) * nb - 0.5; lim = np.interp(th, np.arange(nb), g, period=nb) - room + 0.30 * np.maximum(low - q[:, 2], 0) + 14.0 * np.maximum(low - q[:, 2], 0) ** 2; lim = lim + hang[near] * np.maximum(np.linalg.norm(T[f, near, :2] - c, axis=1) + 0.012 - lim, 0); be = 1 / 0.0050      # (a lifted thigh comes up to the waist too: never drawn in further than the leg carries it)
        soft = np.where(rr > lim - 0.03, -np.logaddexp(-rr * be, -lim * be) / be, rr); new = np.minimum(rr, soft); Q[f, near, :2] = c + d * (new / np.maximum(rr, 1e-6))[:, None]
    return (np.einsum('fij,fpj->fpi', R[:, 0], Q - rig.J[0]) + p[:, :1]).astype(np.float32)


def outside(P, N):
    """The outside of a shoe: the hem never feels the inside of its collar."""
    c = P[P[:, 2] > np.quantile(P[:, 2], 0.6)].mean(0); d = (P - c)[:, :2]; return np.nonzero(((N[:, :2] * d).sum(1) > 0.25 * np.linalg.norm(d, axis=1)) | ((N[:, 2] > 0.3) & (P[:, 1] < c[1] - 0.025)))[0]


def hems(X, q, z, anz, rounds=9):
    """A hem is folded twice and stitched: it bends, it does not crumple."""
    n = X.shape[1]; e = graph(q, n); a = np.concatenate([np.sort(q[:, [k, (k + 1) % 4]], 1) for k in range(4)]); u, c = np.unique(a, axis=0, return_counts=True); rim = u[(c == 1) & (u[:, 0] != u[:, 1])]; rim = rim[z[rim[:, 0]] < anz + 0.02]; r = np.unique(rim); av, al = smoothing(e, n), smoothing(rim, n); w = (0.60 * ss(anz + 0.034, anz + 0.008, z))[:, None]; w[r] = 0; out = thick(X, q, z > anz + 0.055, 14).astype(float)
    for f in range(len(X)):
        x = out[f]
        for _ in range(rounds):
            x = x + w * (av(x) - x); x[r] += 0.5 * (al(x)[r] - x[r])
        out[f] = x
    return out.astype(np.float32)


def thick(X, q, pin, rounds=10):
    """A thick knit cannot crease like paper: where the cloth turns too sharply from one point to the next, it is eased."""
    n = X.shape[1]; avg = smoothing(graph(q, n), n); out = X.astype(float).copy(); free = (~pin)[:, None]
    for _ in range(rounds):
        N = normals(out, q)
        for f in range(len(out)):
            m = avg(N[f]); s_ = 1 - np.linalg.norm(m, axis=1); s_ = np.maximum(s_, avg(s_[:, None])[:, 0]); out[f] += free * (0.6 * ss(0.05, 0.22, s_))[:, None] * (avg(out[f]) - out[f])
    return out.astype(np.float32)


def dress(act, say=print):
    t0 = time.time(); rig = Rig(); look = Look(rig); fps = float(act['fps']); R, root = lead_in(rig, act['R'], act['root']); lead = COME + SETTLE; p = rig.fk(R, root); H = rig.helpers(R, p); F = len(R); cid = 'P'; dt = 1 / fps; ls = lambda n: look.parts[n]
    bv, B, N, names, W, bq = body(rig, H, F, (ls('trousers')['v'], ls('trousers')['q'])); bn = normals(bv[None], bq)[0]; part = lambda *k: W[:, [names.index(x) for x in k]].sum(1); tr, sw = (np.load(os.path.join(D, cid, g + '.npz')) for g in ('trousers', 'sweater'))
    down = np.array([0, 0, -1.0]); sag = lambda v, O, T_: G0 * (down - (rig.skin(v + down * 0.01, O, H) - T_) / 0.01); out = {}
    # ---- jeans: over the legs and the shoes
    d = ls('trousers'); v, q, O = d['v'], d['q'], d['O']; T_ = rig.skin(v, O, H); hipz, knz, anz = rig.J[IX['thigh.L'], 2], rig.J[IX['shin.L'], 2], rig.J[IX['foot.L'], 2]; z = v[:, 2]; left = tr['rest'][:, 0] > 0
    f = np.interp(z, [anz - 0.03, anz + 0.03, knz - 0.03, knz + 0.02, hipz - 0.09, hipz - 0.03, hipz], [2.6, 2.6, 2.6, 2.4, 4.0, 7.0, 12.0]); pin = z > hipz + 0.005
    shoe = [ls(n) for n in ('upperL', 'upperR')]; out_ = [outside(s['v'], normals(s['v'][None], s['q'])[0])[::4] for s in shoe]; sv = [s['v'][i] for s, i in zip(shoe, out_)]; sq = [normals(s['v'][None], s['q'])[0][i] for s, i in zip(shoe, out_)]; SP = [rig.skin(s['v'], s['O'], H).astype(np.float32) for s in shoe]; SN = [normals(P, s['q'])[:, i] for P, s, i in zip(SP, shoe, out_)]; SP = [P[:, i] for P, i in zip(SP, out_)]
    for k, s in enumerate('LR'):      # and the laces' tops, facing the way the shoe under them faces
        for n in [n for n in look.parts if n.startswith('lace' + s)]:
            lv = ls(n)['v']; j = cKDTree(sv[k]).query(lv)[1]; m = np.nonzero(((lv - sv[k][j]) * sq[k][j]).sum(1) > 0.0012)[0][::3]; LP = rig.skin(lv[m], ls(n)['O'][m], H).astype(np.float32); sv[k], sq[k], SP[k], SN[k] = np.concatenate([sv[k], lv[m]]), np.concatenate([sq[k], sq[k][j[m]]]), np.concatenate([SP[k], LP], 1), np.concatenate([SN[k], SN[k][:, j[m]]], 1)
    nB = len(bv); Bv = np.concatenate([bv] + sv); Bn = np.concatenate([bn] + sq); BB = np.concatenate([B] + SP, 1); NN = np.concatenate([N] + SN, 1)
    legs = {s: np.nonzero(part('thigh.' + s, 'shin.' + s) + 0.7 * part('pelvis', 'waist') > 0.35)[0] for s in 'LR'}; sh = {'L': np.arange(nB, nB + len(sv[0])), 'R': np.arange(nB + len(sv[0]), len(Bv))}; sets = []
    for s, m in (('L', left), ('R', ~left)):
        g_, _ = gap(v, Bv, Bn, legs[s], 0.007, 0.0015); sets.append((legs[s], np.where(m, g_, np.nan), 0.12, 0.8)); g_, _ = gap(v, Bv, Bn, sh[s], 0.004, 0.0015); sets.append((sh[s], np.where(m & (z < anz + 0.06), g_, np.nan), 0.05, 0))
    A_, U_, ap = LA.planes(p, rig.J, v, left); far = np.where(z < hipz - 0.10, 0.0, 9.0)[None] + ap / 2 - 0.0016; side = (A_, U_, far)      # each trouser leg on its own side of the middle between the legs
    jb = os.path.join(D, cid, 'anim', 'jeans.npz'); G = Garment(v, q, np.load(jb)['base'].astype(float) if os.path.exists(jb) else tr['rest'].astype(float), pin, 2 * np.pi * f, (0.85, 0.55), (0.25, 0.12), (0.10, 0.10), (0.9, 0.9)); X = G.run(T_, sag(v, O, T_), BB, NN, sets, dt, Bv, side); X = tuck(X, look, R, p, H, rig); X = hems(X, q, z, anz); o_ = np.maximum(((X - A_) * U_).sum(-1) - far, 0); X = (X - o_[..., None] * U_).astype(np.float32); out['trousers'] = X; say('CLOTH jeans %.0fs' % (time.time() - t0)); TN = normals(X, q); tz = np.nonzero(z > hipz - 0.10)[0]; z_ = z
    # ---- sweater: over the body and the top of the jeans; the sleeves lie against its sides
    d = ls('sweater'); v, q, O = d['v'], d['q'], d['O']; T_ = rig.skin(v, O, H); arm = sw['arm']; sd = np.where(sw['rest'][:, 0] > 0, 0, 1); loops = [sw[f'loop{k}'] for k in range(4)]; pin = np.zeros(len(v), bool); hem = min((l for l in loops if len(l) > 60), key=lambda l: v[l][:, 2].mean())
    for l in loops:
        pin[l] = True
    f = np.full(len(v), 3.0); a = arm > 0.5
    for i, s in enumerate('LR'):      # along each arm: firm at the shoulder, loose round the elbow
        j0, j1, j2 = (rig.J[IX[b + '.' + s]] for b in ('uparm', 'loarm', 'hand')); m = a & (sd == i); u = unit(j1 - j0); up = (v - j0) @ u / np.linalg.norm(j1 - j0); lo = (v - j1) @ unit(j2 - j1) / np.linalg.norm(j2 - j1); s_ = np.where(up < 1, up, 1 + np.maximum(lo, 0)); f = np.where(m, np.interp(s_, [0, 0.35, 0.8, 1.2, 1.7, 2.0], [5.0, 3.2, 2.2, 2.2, 3.0, 5.0]), f)
    ch = rig.J[IX['chest'], 2]; f = np.where(~a, np.interp(v[:, 2], [v[hem][:, 2].mean(), v[hem][:, 2].mean() + 0.02, ch - 0.08, ch, rig.J[IX['clav.L'], 2]], [6.0, 3.2, 2.4, 3.2, 6.0]), f)
    BB = np.concatenate([B, X[:, tz]], 1); NN = np.concatenate([N, TN[:, tz]], 1); Bv = np.concatenate([bv, ls('trousers')['v'][tz]]); Bn = np.concatenate([bn, normals(ls('trousers')['v'][None], ls('trousers')['q'])[0][tz]]); jean = np.arange(nB, len(Bv)); torso = np.nonzero(part('pelvis', 'waist', 'chest', 'clav.L', 'clav.R', 'neck') > 0.5)[0]; arms = {s: np.nonzero(part('uparm.' + s, 'loarm.' + s) + 0.6 * part('clav.' + s) > 0.45)[0] for s in 'LR'}
    sets = [(torso, np.where(~a, gap(v, Bv, Bn, torso, 0.010, 0.002)[0], np.nan), 0.15, 0), (jean, np.where(~a & (v[:, 2] < hipz + 0.05), gap(v, Bv, Bn, jean, 0.006, 0.003)[0], np.nan), 0.05, 0)]
    for i, s in enumerate('LR'):
        m = a & (sd == i); sets.append((arms[s], np.where(m, gap(v, Bv, Bn, arms[s], 0.008, 0.002)[0], np.nan), 0.12, 0.8)); far = (v - rig.J[IX['uparm.' + s]]) @ unit(rig.J[IX['loarm.' + s]] - rig.J[IX['uparm.' + s]]) > 0.05; sets.append((torso, np.where(m & far, gap(v, Bv, Bn, torso, 0.016, 0.004)[0], np.nan), 0.04, 0))
    if BAND.lifted(p[lead:]).max() > 60 and not os.environ.get('PLAIN'):      # he sits or kneels: the band under it is cloth too, and rests on his lap (lap.py)
        h = ls('hem'); b = lap.Band(h['v'], v, q, hem); n = len(v); j = cKDTree(h['v']).query(b.v, k=24)[1]; Ob = h['O'][j].mean(1); Tb = rig.skin(b.v, Ob, H); lapz = np.nonzero(z_ > hipz - 0.175)[0]; J_, JN = X[:, lapz], TN[:, lapz]
        # how deep in his thighs each point of it would be, and so how loosely it is held there; the cloth above it gives with it
        deep = np.max([[-gap(P[f_], J_[f_], JN[f_], np.arange(len(lapz)), 9.0)[1].clip(-1, 0.06) for P in (Tb,)] for f_ in range(lead, F, max(1, (F - lead) // 12))], (0, 1)).reshape(lap.ROWS, -1).max(0); m = len(deep); loose = gaussian_filter1d(ss(-0.004, 0.010, deep), 3.0, mode='wrap'); c = v[b.loop].mean(0); ang = lambda x: np.arctan2(x[:, 0] - c[0], c[1] - x[:, 1])
        up = 1 - ss(0.0, 0.085, v[:, 2] - v[b.loop][:, 2].mean()); L_ = np.where(a, 0, np.interp(ang(v), ang(v[b.loop]), loose, period=2 * np.pi) * up); f = f * (1 - L_) + 0.7 * L_; fb = np.repeat((5.0 * (1 - loose) + 0.55 * loose)[None], lap.ROWS, 0).ravel(); still = loose < 0.03; pin[b.loop] = still      # (behind him it goes with his hips, as it does when he stands)
        BB = np.concatenate([B, J_], 1); NN = np.concatenate([N, JN], 1); Bv = np.concatenate([bv, ls('trousers')['v'][lapz]]); Bn = np.concatenate([bn, normals(ls('trousers')['v'][None], ls('trousers')['q'])[0][lapz]]); jean = np.arange(nB, len(Bv)); old_ = jean[z_[lapz] > hipz - 0.10]; none = np.full(len(b.v), np.nan)
        sets = [(torso, np.r_[sets[0][1], np.full(len(b.v), 0.003)], 0.15, 0), (jean, np.r_[np.where(~a & (L_ > 0.05) & (v[:, 2] < hipz + 0.09), 0.0055, np.nan), np.where(np.tile(still, lap.ROWS), np.nan, lap.RIB)], 0.10, 0), (old_, np.r_[np.where(L_ > 0.05, np.nan, sets[1][1]), none], 0.05, 0)] + [(i_, np.r_[o_, none], f_, w_) for i_, o_, f_, w_ in sets[2:]]
        V, Q = np.concatenate([v, b.v]), b.q; pin = np.r_[pin, np.tile(still, lap.ROWS)]; T_ = np.concatenate([T_, Tb], 1); gd = np.concatenate([sag(v, O, T_[:, :n]), sag(b.v, Ob, Tb)], 1); G = Garment(V, Q, np.concatenate([sw['rest'].astype(float), b.v + np.tile(sw['rest'][b.loop].astype(float) - v[b.loop], (lap.ROWS, 1))]), pin, 2 * np.pi * np.r_[f, fb], (0.80, 0.30), (0.22, 0.07), (0.07, 0.07), (0.35, 0.75))
        Y = G.run(T_, gd, BB, NN, sets, dt, Bv); Y = thick(Y, Q, pin); out['sweater'] = Y[:, :n]; out['hem'] = b.ribs(Y); say('CLOTH sweater, on his lap (%.0f mm of it would be in his thighs) %.0fs' % (1000 * deep.max(), time.time() - t0))
    else:
        G = Garment(v, q, sw['rest'].astype(float), pin, 2 * np.pi * f, (0.80, 0.30), (0.22, 0.07), (0.07, 0.07), (0.35, 0.75)); Y = G.run(T_, sag(v, O, T_), BB, NN, sets, dt, Bv); Y = thick(Y, q, pin); out['sweater'] = Y; say('CLOTH sweater %.0fs' % (time.time() - t0))
        # ---- ribs: with the cloth's edge, and clear of the jeans
        out['hem'] = rig.skin(ls('hem')['v'], ls('hem')['O'], H).astype(np.float32)
    # the last tremor out, and the lead-in off
    keep = {}
    for n, x in out.items():
        keep[n] = gaussian_filter1d(x, 0.7, axis=0, mode='nearest')[lead:].astype(np.float32)
    if any(np.any(act.get('pocket' + s, 0)) for s in 'LR'):      # a hand in his pocket: the denim over it
        import pocketing as K
        g = (act['fingersL'], act['fingersR']); hd = {s: rig.skin(look.hands(i, g[i]), look.parts['hand' + s]['O'], rig.helpers(act['R'], rig.fk(act['R'], act['root']))) for i, s in enumerate('LR')}; am = {s: act['pocket' + s] for s in 'LR'}; tz_, hz_, pk_ = look.parts['trousers']['v'][:, 2], look.parts['hem']['v'][:, 2], np.load(jb)['pocket']
        keep['trousers'] = K.press(keep['trousers'], look, 'trousers', (pk_ < -0.0052) & (tz_ > 0.150), hd, am, 0.0060); keep['trousers'] = K.cover(keep['trousers'], look, hd, am, **(dict(deep=float(act['pocket_deep']), even=True, high=0.222, rounds=24) if 'pocket_deep' in act else {})); keep['hem'] = K.press(keep['hem'], look, 'hem', hz_ > -9, hd, am, 0.0012); keep['sweater'] = K.press(keep['sweater'], look, 'sweater', ~a & (look.parts['sweater']['v'][:, 2] < hz_.min() + 0.075), hd, am, 0.0020)
    if BAND.lifted(p[lead:]).max() <= 60:      # a thigh that comes up a little: the band goes over it, not through it (band.py)
        d_ = dress.band = BAND.clear(act, keep, look, rig); say('CLOTH band out of his thighs by %.0f mm at most' % (1000 * np.linalg.norm(d_, axis=-1).max()))
    say('CLOTH done %.0fs' % (time.time() - t0)); return keep, look, rig


if __name__ == '__main__':
    a = sys.argv[1]; dress.band = None; k, _, _ = dress(dict(np.load(a))); np.savez(a[:-4] + ('_plain.npz' if os.environ.get('PLAIN') else '_cloth.npz'), **k); dress.band is None or np.savez_compressed(a[:-4] + '_band.npz', move=dress.band.astype(np.float16)); print('CLOTH', {n: x.shape for n, x in k.items()})
