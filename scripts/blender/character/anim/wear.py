"""Everything he wears and grows, carried through an act: for each object of the finished puppet its points per frame, or, for what does
not bend (hair, glasses, eyes), where it is; hairs and fibres are tied to the surface they grow from.

  python wear.py <act.npz>      (after cloth.py)   writes <act>_wear/*.npy and wear.json, for render_act.py"""
import json
import os
import shutil
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act import *
from cuffs import tuck
from stage import D, Look, quads
import expressions as X

HAIR = ('curls', 'shorts', 'fly')


def frames(a, b, c):
    e = unit(b - a); n = unit(np.cross(e, c - a)); return np.stack([e, np.cross(n, e), n], -1)


def tie(v, tri, P, roots=None):
    """Strands P (S, K, 3) tied by their roots to the surface (v, tri): corners, shares, and each point in the triangle's own frame."""
    r = P[:, 0] if roots is None else roots; c = v[tri].mean(1); _, near = cKDTree(c).query(r, k=6, workers=-1); A, B_, C = (v[tri[near][..., k]] for k in range(3)); ab, ac, w = B_ - A, C - A, r[:, None] - A; n = np.cross(ab, ac); nn = np.maximum((n * n).sum(-1), 1e-20)
    g = (np.cross(ab, w) * n).sum(-1) / nn; b = (np.cross(w, ac) * n).sum(-1) / nn; u = np.clip(np.stack([1 - b - g, b, g], -1), 0, 1); u /= u.sum(-1, keepdims=True); f = (u[..., None] * np.stack([A, B_, C], 2)).sum(2); k = np.argmin(((f - r[:, None]) ** 2).sum(-1), 1); i = np.arange(len(r)); t = tri[near[i, k]]; u = u[i, k]; f = f[i, k]
    E = frames(v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]); return t.astype(np.int32), u.astype(np.float32), np.einsum('sij,ski->skj', E, P - f[:, None]).astype(np.float32)


def tris(q):
    t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); return t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]


def aff(R, t):
    M = np.zeros(R.shape[:-2] + (4, 4)); M[..., :3, :3] = R; M[..., :3, 3] = t; M[..., 3, 3] = 1; return M


def pocket(v, q, side):
    """The front pocket's edge on the jeans: a folded lip from under the waistband to the side seam."""
    t = np.linspace(0, 1, 40); hx, hz = 0.040 + 0.052 * t ** 1.15, 0.212 - 0.060 * t ** 1.7; d = unit(np.array([0.62 * side, -0.78, 0])); s = np.cross([0, 0, 1.0], d); fr = v[(v[:, 0] * side > 0.0) & (v[:, 2] > 0.10) & (v @ d > 0.030)]; pl = np.stack([fr @ s, fr[:, 2]], 1); out = []
    for x, z_ in zip(hx, hz):      # on the surface, seen from in front and from the side: its height there, averaged softly
        a = np.array([np.array([x * side, -0.075, 0]) @ s, z_]); w = np.exp(-0.5 * (((pl - a) / 0.0045) ** 2).sum(1)) + 1e-12; h = fr @ d; top = h > (w * h).sum() / w.sum() - 0.006; w = w * top; out.append(s * a[0] + np.array([0, 0, a[1]]) + d * ((w * h).sum() / w.sum()))
    return gaussian_filter1d(np.array(out), 1.2, axis=0, mode='nearest')


def wear(path):
    act = dict(np.load(path)); cl = np.load(path[:-4] + '_cloth.npz'); out = path[:-4] + '_wear'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); rig = Rig(); look = Look(rig); face = X.Face(); z = look.z; F = len(act['R']); fps = float(act['fps']); info = dict(frames=F, fps=fps, mesh=[], move=[], ties={}, new=[])
    put = lambda n, x: (np.save(os.path.join(out, n + '.npy'), np.ascontiguousarray(x, np.float32)), info['mesh'].append(n)); o = np.array([face.shape(c) for c in act['face']]); pts, p = look.at(act['R'], act['root'], (act['fingersL'], act['fingersR']), gaze=act['gaze'], face=o); H = rig.helpers(act['R'], p)
    for n in cl.files:
        pts[n] = cl[n]
    pts = tuck(look, pts)
    soft = [n for n in look.parts if n.split('.')[0] in ('skin', 'sweater', 'hem', 'cuff0', 'cuff1', 'crew', 'tee', 'nape', 'trousers', 'handL', 'handR') or n[:5] in ('upper', 'soleL', 'soleR', 'laceL', 'laceR')]
    for n in soft:
        put(n, pts[n])
    # ---- what goes with the head as one: glasses, eyes, hair
    h = IX['head']; Rh, ph = act['R'][:, h], p[:, h]; J = rig.J[h]; MH = aff(Rh, ph - np.einsum('fij,j->fi', Rh, J)); top = np.einsum('fij,j->fi', Rh, np.array([0, -0.02, 0.96]) - J) + ph; lag = np.einsum('fji,fj->fi', Rh, follow(top, 1 / fps, 3.4, 0.55) - top); lag = 0.0024 * np.tanh(lag / 0.018) * (0 if 'still' in act else 1)      # the top of his hair arrives a little later
    lag = lag * (0 if 'still' in act else 1); S = np.repeat(np.eye(4)[None], F, 0); S[:, :3, 2] += lag / 0.16; S[:, :3, 3] = -lag / 0.16 * 0.80
    sl = act['slide']; br = np.array([0, -0.150, 0.745]); tip = np.radians(1.1) * np.tanh(lag[:, 2] / 0.0015); Rg = turn(0 * tip, np.degrees(tip)); G = aff(Rg, br - np.einsum('fij,j->fi', Rg, br) + sl[:, None] * np.array([0, -0.45, -1.0]))
    mt = {n: np.array(i['matrix']) for n, i in rig.info.items() if n != '_'}; move = lambda n, M: (np.save(os.path.join(out, n + '.mat.npy'), M @ mt[n]), info['move'].append(n))
    look_at = np.einsum('fij,fj->fi', T(Rh), act['gaze'] - ph) + J; c0, h0 = rig.info['_']['c'], rig.info['_']['H']
    for n in rig.info:
        b = n.split('.')[0]
        if b.startswith('glasses'):
            move(n, MH @ G)
        elif b in HAIR:
            move(n, MH @ S)
        elif b.startswith('skinlining'):
            move(n, MH)
        elif b.rstrip('-1') in ('sclera', 'iris', 'pupil', 'cornea'):
            sd, c, _ = look.eyes[1 if b.endswith('-1') else 0]; g0 = unit(np.array([0, c0[1] - 4.6 * h0, c0[2] + 0.02 * h0]) - c); E = np.array([B.turn(g0, unit(w - c)) for w in look_at]); move(n, MH @ aff(E, c - np.einsum('fij,j->fi', E, c)))
    # ---- nails: with their fingertip
    fing = 0
    for s in 'LR':
        hv, hw = look.parts['hand' + s]['v'], pts['hand' + s]
        for _ in range(5):
            n = 'nail' if fing == 0 else f'nail.{fing:03d}'; v = z[n + '/v'].astype(float); fing += 1; ix = cKDTree(hv).query(v.mean(0), k=14)[1]; a = hv[ix]; ca = a.mean(0); b = hw[:, ix].astype(float); cb = b.mean(1, keepdims=True); K = np.einsum('fki,kj->fij', b - cb, a - ca); U, _, V = np.linalg.svd(K); U[:, :, 2] *= np.sign(np.linalg.det(U @ V))[:, None]; Rn = U @ V; M = aff(Rn, cb[:, 0] - np.einsum('fij,j->fi', Rn, ca)); move(n, M)
    # ---- hairs and fibres: tied to the skin and the wool
    surf = ['skin', 'sweater', 'hem', 'cuff0', 'cuff1', 'crew', 'trousers']; at = np.cumsum([0] + [len(look.parts[n]['v']) for n in surf]); V = np.concatenate([look.parts[n]['v'] for n in surf]); T_ = {n: tris(look.parts[n]['q']) + at[i] for i, n in enumerate(surf)}; info['surf'] = surf
    def bind(n, P, on, roots=None):
        t, u, l = tie(V, np.concatenate([T_[k] for k in on]), P, roots); [np.save(os.path.join(out, f'{n}.{k}.npy'), x) for k, x in (('t', t), ('u', u), ('l', l))]; info['ties'][n] = len(l)
    bf = os.path.join(D, 'P', 'anim', 'beard.npz'); full = np.load(bf)['v'] if os.path.exists(bf) else z['beard/v']
    for n in ('brows', 'lashes', 'beard', 'fuzz', 'fibres'):
        bind(n, (full if n == 'beard' else z[n + '/v']).astype(float).reshape(-1, rig.info[n]['strand'], 3), ['skin'] if n != 'fibres' else surf[1:6])
    for n in ('tearrimL', 'tearrimR'):
        bind(n, z[n + '/v'].astype(float)[:, None], ['skin'])
    # ---- what the puppet did not have: teeth, and the pockets' edges
    for nm, v, q, j in face.teeth():
        op = act['face'][:, X.CI['open']]; O = np.zeros((len(v), H[0].shape[1])); O[:, h] = 1; put(nm, rig.skin(np.array([face.jawed(v, x if j else 0, h_, j) for x, h_ in zip(op, act['face'][:, X.CI['oh']])]), O, H)); np.save(os.path.join(out, nm + '.q.npy'), q.astype(np.int32)); info['new'].append(nm)
    tv, tq = look.parts['trousers']['v'], look.parts['trousers']['q']; jn = os.path.join(D, 'P', 'anim', 'jeans.npz')
    if any(np.any(act.get('pocket' + s, 0)) for s in 'LR'):      # a hand is in one: its lip goes with the cloth over the hand, not with what lies under it
        T_['trousers'] = T_['trousers'][(np.load(jn)['pocket'][T_['trousers'] - at[surf.index('trousers')]] > -0.0004).all(1)]
    for sg, s in ((1, 'L'), (-1, 'R')):
        c = np.load(jn)['pocket' + s].astype(float) if os.path.exists(jn) else pocket(tv, tq, sg); nrm = []
        for x in c:
            d, i = cKDTree(tv).query(x, k=8); q_ = tv[i] - tv[i].mean(0); n_ = np.linalg.svd(q_)[2][2]; nrm.append(n_ * np.sign(n_ @ [0.5 * sg, -1, 0]))
        nrm = unit(gaussian_filter1d(np.array(nrm), 2, axis=0)); al = unit(np.gradient(c, axis=0)); ac = unit(np.cross(nrm, al)) * sg; prof = [(-0.0034, -0.0006), (-0.0032, 0.0011), (-0.0012, 0.0017), (0.0012, 0.0017), (0.0030, 0.0013), (0.0036, -0.0008)]; P = np.stack([c + ac * a + nrm * b for a, b in prof], 1); k = len(prof)
        q = np.array([[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for i in range(len(c) - 1) for j in range(k - 1)]); nm = 'pocket' + s; np.save(os.path.join(out, nm + '.q.npy'), q.astype(np.int32)); bind(nm, P, ['trousers'], c); np.save(os.path.join(out, nm + '.v0.npy'), P.reshape(-1, 3)); info['new'].append(nm)
    left = [n for n in rig.info if n != '_' and n not in info['mesh'] + info['move'] + list(info['ties'])]; print('NOT CARRIED', left)
    np.savez(os.path.join(out, 'scene.npz'), cam=act['cam'], cam_at=act['cam_at'], lens=act['cam_lens'], size=act['size'], root=act['root'], floor=act['floor']); json.dump(info, open(os.path.join(out, 'wear.json'), 'w')); print('WEAR', F, 'frames', len(info['mesh']), 'soft', len(info['move']), 'moved', {k: v for k, v in info['ties'].items()}, round(sum(os.path.getsize(os.path.join(out, x)) for x in os.listdir(out)) / 1e6), 'MB')


if __name__ == '__main__':
    wear(sys.argv[1])
