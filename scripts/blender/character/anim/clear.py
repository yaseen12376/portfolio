"""Keeps a hand out of his clothes: how far, and which way, it must give way in every frame, as one smooth movement.

  off = clear(rig, look, R, root, s, fingers, 'jeans', window)      (F, 3) to add to the wrist's target of side s"""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *


def facing(P, q):
    a, b, c, d = (P[q[:, k]] for k in range(4)); n = np.cross(c - a, d - b); N = np.zeros_like(P)
    for k in range(4):
        np.add.at(N, q[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def surface(look, what, s):
    """(mesh, which of its points): the body of the sweater, the other arm's sleeve, or the jeans."""
    if what == 'jeans':
        return 'trousers', np.ones(len(look.parts['trousers']['v']), bool)
    sw = np.load(os.path.join(D, 'P', 'sweater.npz')); arm, left = sw['arm'], sw['rest'][:, 0] > 0
    return 'sweater', arm < 0.3 if what == 'body' else (arm > 0.6) & (left if s == 'R' else ~left)


def clear(rig, look, R, root, s, fingers, what, window, room=0.004, wide=9, sig=4.0, fps=30, least=0.0):
    """window: (start, end) in seconds. room: the air left between hand and cloth (less than 0: it may press in that far)."""
    n, m = surface(look, what, s); part = look.parts[n]; ix = np.nonzero(m)[0]; F = len(R); a, b = (int(round(x * fps)) for x in window); fr = np.arange(max(a, 0), min(b, F)); p = rig.fk(R[fr], root[fr]); H = rig.helpers(R[fr], p)
    X = rig.skin(part['v'], part['O'], H); hand = 'hand' + s; P = rig.skin(look.hands('LR'.index(s), fingers[fr]), look.parts[hand]['O'], H); need = np.zeros((F, 3))
    for k, f in enumerate(fr):
        N = facing(X[k], part['q']); tr = cKDTree(X[k][ix]); q = P[k].astype(float); o = np.zeros(3)
        for _ in range(12):      # out along the cloth's own direction, a little at a time
            e, j = tr.query(q + o, k=3); j = ix[j]; d = np.einsum('pkc,pkc->pk', (q + o)[:, None] - X[k][j], N[j]).max(1); in_ = np.where(e[:, 0] < 0.035, room - d, 0)
            if in_.max() < 2e-4:
                break
            w = np.maximum(in_, 0) ** 2; way = unit((w[:, None] * N[j[:, 0]]).sum(0)); o += way * in_.max() * 0.6
        need[f] = o
    L = np.linalg.norm(need, axis=1); far = maximum_filter1d(L, wide); grow = np.where(L > 1e-6, 1.0, 0.0); near = gaussian_filter1d(need, wide / 2, axis=0, mode='nearest'); way = near / np.maximum(np.linalg.norm(near, axis=1, keepdims=True), 1e-9)      # it starts to give way before it has to, and comes back after
    return gaussian_filter1d(way * far[:, None], sig, axis=0, mode='nearest')


def swung(rig, p, s, deg):
    """The way the elbow of side s points (F, 3), turned by deg (F) round the line from shoulder to wrist: more than 0 is away from him on his left."""
    a, m, h = (p[:, IX[b + '.' + s]] for b in ('uparm', 'loarm', 'hand')); ax = unit(h - a); e = m - (a + h) / 2; e = unit(e - (e * ax).sum(1, keepdims=True) * ax); r = np.radians(deg)[:, None]; return e * np.cos(r) + np.cross(ax, e) * np.sin(r)


def elbow(rig, look, R, root, s, window, fps=30, turns=(0, 15, 30, 45, 60), out=(0, 0.012, 0.024, 0.036), press=0.004, sig=4.0, every=3):
    """How far the elbow must turn out, and the wrist come forward, so the arm lies against his side and never inside it.
    -> (degrees (F), what to add to the wrist's target (F, 3), what is left inside (px of 700) per tested frame)"""
    n = 'sweater'; part = look.parts[n]; v, O = part['v'], part['O']; sw = np.load(os.path.join(D, 'P', 'sweater.npz')); left = sw['rest'][:, 0] > 0; g = 1 if s == 'L' else -1; u = unit(rig.J[IX['loarm.' + s]] - rig.J[IX['uparm.' + s]])
    al = np.nonzero((sw['arm'] > 0.6) & (left if s == 'L' else ~left) & ((v - rig.J[IX['uparm.' + s]]) @ u > 0.07))[0][::3]; body = np.nonzero(sw['arm'] < 0.3)[0]; F = len(R); fr = np.unique(np.clip(np.arange(round(window[0] * fps), round(window[1] * fps) + every, every), 0, F - 1)); cost = np.zeros((len(fr), len(turns), len(out))); deep = np.zeros_like(cost)
    for i, a in enumerate(turns):
        for j, b in enumerate(out):
            Q = R[fr].copy(); p = rig.fk(Q, root[fr]); fwd = Q[:, IX['chest']] @ np.array([0, -1.0, 0]); t = p[:, IX['hand.' + s]] + fwd * b; rig.limb(Q, p, s, 'arm', t, swung(rig, p, s, np.full(len(fr), g * a, float)), Q[:, IX['hand.' + s]].copy()); p = rig.fk(Q, root[fr]); X = rig.skin(v, O, rig.helpers(Q, p))
            for k in range(len(fr)):
                N = facing(X[k], part['q']); e, m = cKDTree(X[k][body]).query(X[k][al], k=3, workers=8); m = body[m]; q = np.einsum('pkc,pkc->pk', X[k][al][:, None] - X[k][m], N[m]).max(1); deep[k, i, j] = np.percentile(np.where(e[:, 0] < 0.05, np.maximum(-q, 0), 0), 98)
            cost[:, i, j] = (np.maximum(deep[:, i, j] - press, 0) / 0.004) ** 2 + (a / 45) ** 2 + (b / 0.030) ** 2
    # the best way through time: each step close to the last
    A, C = np.meshgrid(turns, out, indexing='ij'); A, C = A.ravel(), C.ravel(); c = cost.reshape(len(fr), -1); move = ((A[:, None] - A) / 15) ** 2 * 0.25 + ((C[:, None] - C) / 0.012) ** 2 * 0.25; S = c[0].copy(); back = []
    for k in range(1, len(fr)):
        w = S[:, None] + move; back.append(w.argmin(0)); S = w.min(0) + c[k]
    at = [int(S.argmin())]
    for b in back[::-1]:
        at.append(int(b[at[-1]]))
    at = np.array(at[::-1]); full = np.arange(F); fade = lambda x: gaussian_filter1d(np.interp(full, fr, x, left=x[0], right=0.0), sig, mode='nearest'); return g * fade(A[at].astype(float)), fade(C[at])[:, None] * (R[:, IX['chest']] @ np.array([0, -1.0, 0])), deep.reshape(len(fr), -1)[np.arange(len(fr)), at] * 551
