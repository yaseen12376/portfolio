"""What is seen of him in a pose, as plain meshes for the clay pictures: clothes carried by the bones (no simulation), head, hair
as one shape, shoes, hands. Look() is made once; .at(R, root, hands) gives each mesh's points per frame."""
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *

COL = dict(skin=(0.80, 0.56, 0.43), beard=(0.20, 0.13, 0.10), hair=(0.10, 0.075, 0.07), sweater=(0.52, 0.10, 0.13), rib=(0.44, 0.08, 0.11), trousers=(0.15, 0.20, 0.32), shoe=(0.86, 0.86, 0.88), white=(0.93, 0.93, 0.93),
           iris=(0.33, 0.18, 0.08), black=(0.02, 0.02, 0.02), rim=(0.17, 0.09, 0.04))


def quads(z, n):
    li, ls, lt = z[n + '/li'], z[n + '/ls'], z[n + '/lt']; c = [li[ls + np.minimum(k, lt - 1)] for k in range(4)]; return np.stack(c, 1)


def headw(v):
    """How much of a point belongs to the head (the rest to the neck), and to the chest below."""
    w = ss(0.560, 0.625, v[:, 2] + 0.60 * np.maximum(-0.045 - v[:, 1], 0)); return w, (1 - w) * ss(0.545, 0.500, v[:, 2])


def nearest(P, W, Q, k=6):
    d, i = cKDTree(P).query(Q, k=k); w = 1 / np.maximum(d, 1e-5) ** 2; w /= w.sum(1, keepdims=True); return (W[i] * w[..., None]).sum(1)


class Look:
    def __init__(self, rig, cid='P'):
        self.rig = rig; z = np.load(os.path.join(D, cid, 'anim', 'puppet.npz')); self.z = z; self.parts = {}; mt = {n: np.array(i['matrix']) for n, i in rig.info.items() if n != '_'}; g = lambda n: z[n + '/v'].astype(float) @ mt[n][:3, :3].T + mt[n][:3, 3]; n19 = [str(x) for x in rig.fig['names']]
        sw, tr = np.load(os.path.join(D, cid, 'sweater.npz')), np.load(os.path.join(D, cid, 'trousers.npz')); nb = 2 * len(BONES) - 1 + EXTRA
        add = lambda n, v, q, O, col, sub=0: self.parts.__setitem__(n, dict(v=v, q=q, O=O, col=np.broadcast_to(np.array(col, float), (len(v), 3)), sub=sub))
        H = np.zeros((1, nb)); H[0, IX['head']] = 1; whole = lambda v: np.repeat(H, len(v), 0)
        v = g('skin'); w, c = headw(v); O = np.zeros((len(v), nb)); O[:, IX['head']] = w; O[:, IX['chest']] = c; O[:, IX['neck']] = 1 - w - c; self.skinO = O
        hz = np.load(os.path.join(D, cid, 'hair.npz')); dv = np.load(os.path.join(D, cid, 'skin_dense.npz'))['v']; sh = hz['shade'][cKDTree(dv).query(v)[1]]; sc = hz['scalp'][cKDTree(dv).query(v)[1]]
        c_ = np.array(COL['skin']) * (1 - np.clip(sh, 0, 1))[:, None] + np.array(COL['beard']) * np.clip(sh, 0, 1)[:, None]; add('skin', v, quads(z, 'skin'), O, c_, 2)
        for n in z.files:
            n = n[:-2]
            if not n or n + '/li' not in z.files or n in self.parts or n == 'in':
                continue
            b = n.split('.')[0]
            if b.startswith('glasses'):
                if 'lens' not in b and 'pin' not in b:
                    add(n, g(n), quads(z, n), whole(g(n)), COL['rim'])
        # eyes, moved apart from the rest: at() turns them
        self.eyes = [(sd, np.array(c), names) for sd, c, names in rig.info['_']['eyes']]
        for sd, c, names in self.eyes:
            for nm, col in (('sclera', 'white'), ('iris', 'iris'), ('pupil', 'black')):
                n = f'{nm}{sd}'; add(n, g(n), quads(z, n), whole(g(n)), COL[col])
        # hair: how far it reaches in every direction from the middle of the head
        P = z['curls/v'].reshape(-1, 64, 3)[::6].reshape(-1, 3).astype(float); P = np.concatenate([P, z['shorts/v'][::4].astype(float)]); c = np.array([0, 0.0, 0.76]); r = P - c; R_ = np.linalg.norm(r, axis=1); th = np.arccos(r[:, 2] / R_); ph = np.arctan2(r[:, 0], -r[:, 1])
        nt, npx = 60, 96; ti, pi = np.minimum((th / np.pi * nt).astype(int), nt - 1), ((ph + np.pi) / (2 * np.pi) * npx).astype(int) % npx; k = ti * npx + pi; o = np.argsort(R_); G = np.zeros(nt * npx); cnt = np.bincount(k, minlength=nt * npx)
        for a in np.nonzero(cnt > 12)[0]:
            G[a] = np.quantile(R_[k == a], 0.90)
        G = G.reshape(nt, npx); ok = G > 0; tt, pp = (np.arange(nt) + 0.5) / nt * np.pi, (np.arange(npx) + 0.5) / npx * 2 * np.pi - np.pi
        V = c + np.where(ok, G, 0.10)[..., None] * np.stack([np.sin(tt)[:, None] * np.sin(pp)[None], -np.sin(tt)[:, None] * np.cos(pp)[None], np.repeat(np.cos(tt)[:, None], npx, 1)], -1); i, j = np.meshgrid(np.arange(nt - 1), np.arange(npx), indexing='ij'); j2 = (j + 1) % npx
        q = np.stack([i * npx + j, (i + 1) * npx + j, (i + 1) * npx + j2, i * npx + j2], -1).reshape(-1, 4); q = q[ok.reshape(-1)[q].all(1)]; add('hair', V.reshape(-1, 3), q, whole(V.reshape(-1, 3)), COL['hair'])
        P = z['brows/v'].astype(float); P = P.reshape(-1, rig.info['brows']['strand'], 3)
        for sg in (1, -1):      # the brows: the band their hairs cover
            b = P[P[:, 0, 0] * sg > 0]; x = np.abs(b[:, 0, 0]); e = np.linspace(x.min(), x.max(), 15); row = []
            for a0, a1 in zip(e[:-1], e[1:]):
                m = (x >= a0) & (x <= a1); pts = b[m].reshape(-1, 3); lo, hi = np.quantile(pts[:, 2], [0.06, 0.94]); f_ = lambda zz: pts[np.abs(pts[:, 2] - zz) < 0.004][:, 1].min() - 0.001; row.append([[sg * (a0 + a1) / 2, f_(lo), lo], [sg * (a0 + a1) / 2, f_((lo + hi) / 2) - 0.002, (lo + hi) / 2], [sg * (a0 + a1) / 2, f_(hi), hi]])
            V = np.array(row).reshape(-1, 3); q = np.array([[i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3] for i in range(13) for j in range(2)]); add(f'brow{sg}', V, q, whole(V), COL['hair'], 1)
        # clothes and shoes
        v = g('sweater'); self.swO = self.torso(rig.weights(sw['W'], n19, v), np.maximum(ss(0.33, 0.43, v[:, 2]), ss(0.25, 0.75, sw['arm']))); add('sweater', v, quads(z, 'sweater'), self.swO, COL['sweater'])
        sv = v; tv = g('trousers'); jn = os.path.join(D, cid, 'anim', 'jeans.npz'); tv = np.load(jn)['v'].astype(float) if os.path.exists(jn) else tv; self.trO = rig.weights(tr['W'], n19, tv, toes=False); add('trousers', tv, quads(z, 'trousers'), self.trO, COL['trousers'])
        for n in ('hem', 'cuff0', 'cuff1', 'crew', 'tee', 'nape'):
            add(n, g(n), quads(z, n), (nearest(sw['held'].astype(float), self.swO, g(n)) if n != 'hem' else self.torso(nearest(sv[sw['arm'] < 0.3], self.swO[sw['arm'] < 0.3], g(n)), np.zeros(len(g(n))))) if n != 'nape' else self.chest(len(g(n)), nb), COL['rib'] if n not in ('tee', 'nape') else COL['white'] if n == 'tee' else COL['skin'])
        for n in rig.info:
            b = n.split('.')[0]
            if b[:-1] in ('upper', 'sole', 'lace'):
                v = g(n); O = np.zeros((len(v), nb)); w = rig.toe(v, b[-1]); O[:, IX['foot.' + b[-1]]] = 1 - w; O[:, IX['toe.' + b[-1]]] = w; add(n, v, quads(z, n), O, COL['shoe'])
        # hands: the points of the body they were cut from
        B_ = rig.fig['v'].astype(float); t = cKDTree(B_); self.hand = []
        for i, s in enumerate('LR'):
            v = g('hand' + s); ds, ix = t.query(v); assert ds.max() < 1e-5; O = rig.weights(rig.fig['W'][ix], n19, v); add('hand' + s, v, quads(z, 'hand' + s), O, COL['skin'], 2); at = np.full(len(B_), -1); at[rig.hands[i].idx] = np.arange(len(rig.hands[i].idx)); self.hand.append((ix, at[ix]))

    @staticmethod
    def torso(O, w):
        """Cloth of the body, not of the arms, where w is 0 (it hangs beside them, it does not follow them)."""
        n = len(BONES); a = [i for i, b in enumerate(BONES) if b.split('.')[0] in ('uparm', 'loarm', 'hand')]; a = a + [n + i - 1 for i in a] + list(range(2 * n - 1, 2 * n - 1 + EXTRA)); O = O.copy(); O[:, a] *= w[:, None]; return O / np.maximum(O.sum(1, keepdims=True), 1e-9)

    @staticmethod
    def chest(n, nb):
        O = np.zeros((n, nb)); O[:, IX['chest']] = 1; return O

    def hands(self, i, poses):
        """Hand i's points at rest in the given finger poses: (F, points, 3)."""
        ix, at = self.hand[i]; base = self.rig.fig['seq'][-1].astype(float)[ix]; out = np.repeat(base[None], len(poses), 0); m = at >= 0; last = None
        for f, p in enumerate(poses):
            key = np.asarray(p if not isinstance(p, dict) else __import__('hands').vec(p))
            if last is not None and np.allclose(key, last[0], atol=1e-3):
                out[f, m] = last[1]; continue
            s = self.rig.hands[i].shape(key)[at[m]]; out[f, m] = s; last = (key, s)
        return out

    def at(self, R, root, fingers=None, gaze=None, face=None, slide=None):
        """Every mesh's points per frame. fingers: (left, right), each (F, 20); gaze: (F, 3) the point he looks at; slide: how far the glasses have slipped."""
        rig = self.rig; p = rig.fk(R, root); H = rig.helpers(R, p); out = {}
        for n, d in self.parts.items():
            v = d['v']
            if n in ('handL', 'handR') and fingers is not None:
                v = self.hands('LR'.index(n[-1]), fingers['LR'.index(n[-1])])
            if n == 'skin' and face is not None:
                v = face
            if gaze is not None and n[:5] in ('scler', 'iris1', 'iris-', 'pupil'):
                sd, c, _ = self.eyes[0 if not n.endswith('-1') else 1]; h = IX['head']; w = np.einsum('fij,fj->fi', T(R[:, h]), gaze - p[:, h]) + rig.J[h]; a = np.array([0, -1.0, 0]); out_ = []
                g0 = unit(np.array([0, rig.info['_']['c'][1] - 4.6 * rig.info['_']['H'], rig.info['_']['c'][2] + 0.02 * rig.info['_']['H']]) - c)
                for k in range(len(R)):
                    out_.append((v - c) @ B.turn(g0, unit(w[k] - c)).T + c)
                v = np.array(out_)
            out[n] = rig.skin(v, d['O'], H).astype(np.float32)
        return out, p


def save(path, look, pts, cams, frames=None):
    """For clay.py: every mesh, its points per frame, and the cameras."""
    d = {}
    for n, x in pts.items():
        P = look.parts[n]; d[n + '|v'] = x if frames is None else x[frames]; d[n + '|q'] = P['q'].astype(np.int32); d[n + '|c'] = P['col'].astype(np.float32); d[n + '|s'] = P['sub']
    np.savez(path, cams=json.dumps(cams), floor=look.rig.floor, **d)
