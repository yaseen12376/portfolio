"""His skeleton. Bones carry no length of their own: a pose is where the pelvis is and how every bone is turned
against the stance he was modelled in (body.py), so what is worn or grown on him keeps its shape at rest.

  Rig('P')         the joints, the weights
  .fk(R, root)     where every joint is
  .legs / .arms    a foot or hand sent to a place, the knee or elbow pointing a given way
  .skin(...)       points carried by the bones; a bone halfway between two keeps elbows and knees full"""
import json
import os
import sys

import numpy as np
from scipy.spatial.transform import Rotation as Ro

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body as B
from hands import Hand, ss

D = B.D
BONES = ['pelvis', 'waist', 'chest', 'neck', 'head'] + [f'{b}.{s}' for s in 'LR' for b in ('clav', 'uparm', 'loarm', 'hand', 'thigh', 'shin', 'foot', 'toe')]
PAR = {'waist': 'pelvis', 'chest': 'waist', 'neck': 'chest', 'head': 'neck', 'clav': 'chest', 'uparm': 'clav', 'loarm': 'uparm', 'hand': 'loarm', 'thigh': 'pelvis', 'shin': 'thigh', 'foot': 'shin', 'toe': 'foot'}
AT = {'pelvis': 'pelvis', 'waist': 'waist', 'chest': 'chest', 'neck': 'neck', 'head': 'head', 'clav': 'clav', 'uparm': 'shoulder', 'loarm': 'elbow', 'hand': 'wrist', 'thigh': 'hip', 'shin': 'knee', 'foot': 'ankle'}
IX = {b: i for i, b in enumerate(BONES)}
PARENT = [IX.get(PAR.get(b.split('.')[0], ''), IX.get(PAR.get(b.split('.')[0], '') + '.' + b[-1], -1)) for b in BONES]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def frame(d, n):
    """A turn from a bone's direction and the axis its joint hinges on. (..., 3) each."""
    d = unit(d); n = unit(n - (n * d).sum(-1, keepdims=True) * d)
    return np.stack([d, n, np.cross(d, n)], -1)


def T(M):
    return np.swapaxes(M, -1, -2)


def half(A, C, t=0.5):
    """Part of the way from turn A to turn C."""
    s = A.shape; r = Ro.from_matrix((T(A) @ C).reshape(-1, 3, 3)).as_rotvec(); return A @ Ro.from_rotvec(r * t).as_matrix().reshape(s)


def twist(M, ax):
    """How far M turns about ax (radians)."""
    q = Ro.from_matrix(M.reshape(-1, 3, 3)).as_quat(); a = 2 * np.arctan2(q[:, :3] @ ax, q[:, 3]); return ((a + np.pi) % (2 * np.pi) - np.pi).reshape(M.shape[:-2])


TURN = (0.0, 0.33, 0.66, 0.94)      # how much of the hand's turn the forearm has taken, from the elbow to the wrist
ROLL = (0.10, 0.40, 0.70, 1.0)      # how much of the upper arm's roll, from the shoulder to the elbow
EXTRA = 2 * (len(TURN) - 1 + len(ROLL) - 1)


class Rig:
    def __init__(self, cid='P'):
        self.fig = f = {k: v for k, v in np.load(os.path.join(D, cid, 'figure.npz')).items()}; self.leg = l = {k: v for k, v in np.load(os.path.join(D, cid, 'legs.npz')).items()}
        z = np.load(os.path.join(D, cid, 'anim', 'puppet.npz')); self.info = json.loads(str(z['info'])); self.floor = self.info['_']['figure']['floor']; self.top = self.info['_']['figure']['top']
        J = np.zeros((len(BONES), 3))
        for b, i in IX.items():
            n, s = (b.split('.') + ['L'])[:2]; k = 'LR'.index(s)
            if n == 'toe':      # the ball of the foot, where a shoe creases
                a, t = l['J_ankle'][k], l['J_toe'][k]; J[i] = [a[0] + 0.86 * (t[0] - a[0]), a[1] + 0.86 * (t[1] - a[1]), self.floor + 0.022 * 0.66]
            else:
                J[i] = (l if n in ('thigh', 'shin', 'foot') else f)['J_' + AT[n]][k]
        self.J = J; self.off = np.array([J[i] - J[p] if p >= 0 else J[i] for i, p in enumerate(PARENT)])
        self.len = {b: float(np.linalg.norm(self.off[IX[b]])) for b in BONES}
        # the way each limb's joint hinges, at rest
        self.hinge = {}
        for s in 'LR':
            u, e = J[IX['loarm.' + s]] - J[IX['uparm.' + s]], J[IX['hand.' + s]] - J[IX['loarm.' + s]]; self.hinge['arm.' + s] = unit(np.cross(u, e))
            self.hinge['leg.' + s] = unit(np.array([1.0, (-1 if s == 'L' else 1) * -0.10, 0.0]))
        self.hands = [Hand(self.fig, i) for i in (0, 1)]

    # ---- poses
    def fk(self, R, root):
        """R (F, bones, 3, 3), root (F, 3) the pelvis: every bone's joint (F, bones, 3)."""
        p = np.zeros(R.shape[:2] + (3,)); p[:, 0] = root
        for i in range(1, len(BONES)):
            p[:, i] = p[:, PARENT[i]] + np.einsum('fij,j->fi', R[:, PARENT[i]], self.off[i])
        return p

    def reach(self, a, t, l1, l2, pole, soft=0.985, ease=0.93):
        """Two bones from a to t: the middle joint and where the end really gets to (a limb never snaps straight)."""
        d = t - a; L = np.linalg.norm(d, axis=-1, keepdims=True); m = (l1 + l2) * soft; k = (l1 + l2) * ease
        e = np.where(L > k, m - (m - k) * np.exp(-(L - k) / (m - k)), L); e = np.maximum(e, abs(l1 - l2) * 1.02); d = d / np.maximum(L, 1e-9)
        x = (l1 ** 2 - l2 ** 2 + e ** 2) / (2 * e); h = np.sqrt(np.maximum(l1 ** 2 - x ** 2, 0)); p = unit(pole - (pole * d).sum(-1, keepdims=True) * d)
        return a + d * x + p * h, a + d * e

    def limb(self, R, p, s, kind, target, pole, end=None):
        """Sends the hand (wrist) or foot (ankle) of side s to target (F, 3), its elbow or knee toward pole (F, 3). end: the hand's or foot's own turn."""
        up, lo, en = (IX[b + '.' + s] for b in (('uparm', 'loarm', 'hand') if kind == 'arm' else ('thigh', 'shin', 'foot'))); a = p[:, up]
        mid, tip = self.reach(a, target, self.len[BONES[lo]], self.len[BONES[en]], pole, *((0.985, 0.93) if kind == 'arm' else (0.9985, 0.972))); d1, d2 = mid - a, tip - mid
        n = unit(np.cross(pole, unit(tip - a))); n0 = self.hinge[kind + '.' + s]      # (the plane the limb bends in; it holds when the limb is straight, too)
        b1, b2 = self.off[lo], self.off[en]
        R[:, up] = frame(d1, n) @ frame(b1, n0).T; R[:, lo] = frame(d2, n) @ frame(b2, n0).T
        if end is not None:
            R[:, en] = end
        p[:, lo], p[:, en] = mid, tip
        return tip

    # ---- carrying points
    def helpers(self, R, p):
        """The bones and what lies between them: (turns, joints at rest, joints now), in the order weights() uses."""
        r, j, q = [R], [self.J], [p]
        about = lambda a, ax, k: Ro.from_rotvec(np.outer(k * a, ax)).as_matrix()
        for i in range(1, len(BONES)):
            b, sd = (BONES[i].split('.') + [''])[:2]; P, C = R[:, PARENT[i]], R[:, i]
            if b == 'uparm':      # an arm's roll is spread evenly along it: hardly any of it at the shoulder ...
                ax = unit(self.off[IX['loarm.' + sd]]); a = twist(T(P) @ C, ax); m = half(P, C @ about(a, ax, -1)) @ about(a, ax, ROLL[0] / 2)
            elif b == 'hand':     # ... and hardly any at the wrist
                ax = unit(self.off[i]); M = T(P) @ C; a = twist(M, ax); m = P @ about(a, ax, (1 + TURN[-1]) / 2) @ half(np.broadcast_to(np.eye(3), M.shape), about(a, ax, -1) @ M)
            else:
                m = half(P, C)
            r.append(m[:, None]); j.append(self.J[i][None]); q.append(p[:, i:i + 1])
        for s in 'LR':
            i, k = IX['loarm.' + s], IX['hand.' + s]; ax = unit(self.off[k]); a = twist(T(R[:, i]) @ R[:, k], ax)
            for g in TURN[1:]:
                r.append((R[:, i] @ about(a, ax, g))[:, None]); j.append(self.J[i][None]); q.append(p[:, i:i + 1])
            i, k = IX['uparm.' + s], IX['clav.' + s]; ax = unit(self.off[IX['loarm.' + s]]); a = twist(T(R[:, k]) @ R[:, i], ax)
            for g in ROLL[:-1]:
                r.append((R[:, i] @ about(a, ax, g - 1))[:, None]); j.append(self.J[i][None]); q.append(p[:, i:i + 1])
        return np.concatenate(r, 1), np.concatenate(j), np.concatenate(q, 1)

    def weights(self, W, names, v, toes=True):
        """The model's weights (points, its 19 bones) spread over the bones and helpers."""
        n = len(BONES); O = np.zeros((len(v), 2 * n - 1 + EXTRA))
        for k, b in enumerate(names):
            O[:, IX[str(b)]] += W[:, k]
        for s in 'LR':
            i, t = IX['foot.' + s], IX['toe.' + s]
            if toes:
                w = self.toe(v, s); O[:, t] = O[:, i] * w; O[:, i] *= 1 - w
        for i in range(1, n):
            a = PARENT[i]; m = np.minimum(O[:, a], O[:, i]); O[:, n + i - 1] += 2 * m; O[:, a] -= m; O[:, i] -= m
        for c, s in enumerate('LR'):
            at = 2 * n - 1 + c * (EXTRA // 2)
            for i, k, steps, lo, hi, own in ((IX['loarm.' + s], IX['hand.' + s], len(TURN), 0.10, 0.95, 0), (IX['uparm.' + s], IX['loarm.' + s], len(ROLL), 0.04, 0.92, len(ROLL) - 1)):
                ax = self.off[k]; u = np.clip(((v - self.J[i]) @ ax / (ax @ ax) - lo) / (hi - lo), 0, 1) * (steps - 1); w = np.maximum(1 - np.abs(u[:, None] - np.arange(steps)), 0) * O[:, i:i + 1]; O[:, i] = w[:, own]; rest = [x for x in range(steps) if x != own]; O[:, at:at + steps - 1] = w[:, rest]; at += steps - 1
        return O / np.maximum(O.sum(1, keepdims=True), 1e-9)

    def toe(self, v, s):
        a, t = self.J[IX['foot.' + s]], self.J[IX['toe.' + s]]; d = unit((t - a) * [1, 1, 0]); return ss(-0.020, 0.016, (v - t) @ d)

    @staticmethod
    def skin(v, O, H):
        """v (points, 3) at rest, or (F, points, 3); O from weights(), H from helpers(): (F, points, 3)."""
        R, j, p = H; t = p - np.einsum('fbij,bj->fbi', R, j); M = np.concatenate([R, t[..., None]], -1).reshape(len(R), R.shape[1], 12); use = np.nonzero(O.max(0) > 1e-6)[0]
        A = np.einsum('pb,fbk->fpk', O[:, use], M[:, use]).reshape(len(R), -1, 3, 4); v = np.broadcast_to(v, (len(R),) + v.shape[-2:])
        return np.einsum('fpij,fpj->fpi', A[..., :3], v) + A[..., 3]

    def rest(self, F=1):
        return np.tile(np.eye(3), (F, len(BONES), 1, 1)), np.tile(self.J[0], (F, 1))


def laid(rig, clip, a, b, scale=None):
    """Frames a..b of a recording on his bones: (R, root). Each bone turns as the recorded one does from its T-pose."""
    from mocap import MAP
    P, Q, P0, Q0 = clip.part(a, b); R = np.zeros((len(P), len(BONES), 3, 3)); k = scale or (rig.len['shin.L'] + rig.len['foot.L']) / clip.legs
    for b_, jn in MAP.items():
        n, s = (b_.split('.') + [''])[:2]; i = IX[b_]; j = clip.i(jn); D_ = Q[:, j] @ Q0[j].T; A = np.eye(3)
        if n in ('uparm', 'loarm', 'hand', 'clav', 'thigh', 'shin'):      # his own bone brought to the T-pose first
            c = {'uparm': 'loarm', 'loarm': 'hand', 'clav': 'uparm', 'thigh': 'shin', 'shin': 'foot'}.get(n)
            d = rig.off[IX[f'{c}.{s}']] if c else unit(rig.fig['J_tip']['LR'.index(s)] - rig.J[i]); cj = clip.i(MAP[f'{c}.{s}']) if c else None
            t = unit(P0[cj] - P0[j]) if c else np.array([1.0 if s == 'L' else -1.0, 0, 0])
            if n in ('uparm', 'loarm'):
                n0 = rig.hinge['arm.' + s]; A = frame(t, np.array([0, 0, -1.0 if s == 'L' else 1.0])) @ frame(d, n0).T
            elif n in ('thigh', 'shin'):
                A = frame(t, np.array([1.0, 0, 0])) @ frame(d, rig.hinge['leg.' + s]).T
            else:
                A = B.turn(d, t)
        R[:, i] = D_ @ A
    root = P[:, 0] * k; root[:, 2] += rig.floor
    return R, root
