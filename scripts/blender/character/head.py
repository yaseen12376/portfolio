"""
The heads, reshaped from the Blender Studio base meshes with soft moves
(the code version of a sculptor's Move brush). Each move is a centre, a
radius and a push that fades to nothing at the edge; it is written for his
left side (+x) and mirrored. The base's edge loops are kept, so lids and lips
can still close later.

Units are metres, as the base meshes; x is centred, he faces -y.

  python head.py A..F      writes build/3d/character/<id>/body.npz (the whole
                            body with the new head) and eyes.json
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

from models import FACES, FINE, TOON, real

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
D = os.path.join(ROOT, 'build', '3d', 'character')
BASE = os.path.join(D, 'base')


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Face:
    """Points being shaped. Moves act on the mirrored copy (|x|, y, z)."""

    def __init__(self, v):
        self.s = np.where(v[:, 0] >= 0, 1.0, -1.0)
        self.q = np.abs(v * [1, 0, 0]) + v * [0, 1, 1]
        self.keep = np.abs(v[:, 0]) < 1e-5     # the middle line stays in the middle
        self.only = None                       # +1 / -1: the next moves on one side only

    def _w(self, c, r, core=0.0):
        d = np.linalg.norm((self.q - np.asarray(c, float)) / np.broadcast_to(np.asarray(r, float), 3), axis=1)
        w = 1 - ss(core, 1.0, d)
        # A move near the middle also reaches this side from its mirror image.
        return w if self.only is None else w * ss(-0.3, 0.3, self.only * self.s * self.q[:, 0] / 0.012)

    def grab(self, c, r, d, core=0.0):
        self.q += self._w(c, r, core)[:, None] * np.asarray(d, float)
        return self

    def scale(self, c, r, k, core=0.0):
        w = self._w(c, r, core)[:, None]
        c = np.asarray(c, float)
        self.q += w * (self.q - c) * (np.broadcast_to(np.asarray(k, float), 3) - 1)
        return self

    def rot(self, c, r, deg, axis=0, core=0.0):
        a = np.radians(deg) * self._w(c, r, core)
        p = self.q - np.asarray(c, float)
        i, j = [(1, 2), (2, 0), (0, 1)][axis]
        pi, pj = p[:, i].copy(), p[:, j].copy()
        p[:, i], p[:, j] = pi * np.cos(a) - pj * np.sin(a), pi * np.sin(a) + pj * np.cos(a)
        self.q = p + np.asarray(c, float)
        return self

    def width(self, z, k, y=None):
        """Scale x by a profile k over heights z (whole head slice), optionally only in front of y."""
        f = np.interp(self.q[:, 2], z, k)
        if y is not None:
            f = 1 + (f - 1) * (1 - ss(y[0], y[1], self.q[:, 1]))
        self.q[:, 0] *= f
        return self

    def lid(self, c, R, up=0.0, low=0.0, outer=0.0):
        """Turn the lids about the eyeball's centre (degrees; + opens), so they stay on the ball."""
        p = self.q - np.asarray(c, float)
        d = np.linalg.norm(p, axis=1)
        shell = 1 - ss(R * 1.05, R * 1.55, d)
        front = ss(0.0, 0.5, -p[:, 1] / np.maximum(d, 1e-9))
        side = 1 - ss(0.55, 1.0, np.abs(p[:, 0]) / R)
        el = p[:, 2] / R
        a = np.radians(up) * ss(0.0, 0.35, el) - np.radians(low) * ss(0.0, 0.35, -el)
        a = a * shell * front * side
        y, z = p[:, 1].copy(), p[:, 2].copy()
        p[:, 1], p[:, 2] = y * np.cos(a) + z * np.sin(a), z * np.cos(a) - y * np.sin(a)
        self.q = p + np.asarray(c, float)
        return self

    def out(self):
        q = self.q.copy()
        q[self.keep, 0] = 0.0
        q[:, 0] *= self.s
        return q


def load(name, cx):
    d = dict(np.load(os.path.join(BASE, name + '.npz')))
    d['v'] = d['v'].astype(np.float64) - [cx, 0, 0]
    return d


# Points on each base, followed through every move (nearest vertex), so colour, brows and beard find the features.
MARKS_STY = dict(nose=(0, -0.181, 0.684), mouth=(0, -0.157, 0.642), corner=(0.034, -0.135, 0.643), chin=(0, -0.152, 0.598),
                 under=(0, -0.120, 0.585), brow0=(0.014, -0.154, 0.768), brow1=(0.044, -0.143, 0.778), brow2=(0.080, -0.104, 0.764),
                 cheek=(0.058, -0.125, 0.680), jaw=(0.078, -0.025, 0.635), ear=(0.125, 0.0, 0.712), earhole=(0.097, -0.020, 0.700),
                 top=(0, 0.0, 0.888), back=(0, 0.096, 0.780), front=(0, -0.143, 0.822), nape=(0, 0.050, 0.640), wing=(0.026, -0.150, 0.680))
MARKS_REAL = dict(nose=(0, -0.164, 1.539), mouth=(0, -0.146, 1.507), corner=(0.026, -0.128, 1.507), chin=(0, -0.145, 1.471),
                  under=(0, -0.119, 1.456), brow0=(0.012, -0.143, 1.594), brow1=(0.032, -0.138, 1.602), brow2=(0.056, -0.112, 1.594),
                  cheek=(0.045, -0.118, 1.545), jaw=(0.060, -0.045, 1.490), ear=(0.085, -0.035, 1.550), earhole=(0.068, -0.045, 1.547),
                  top=(0, 0.0, 1.684), back=(0, 0.056, 1.600), front=(0, -0.136, 1.625), nape=(0, 0.030, 1.480), wing=(0.017, -0.140, 1.535))


STY = dict(name='GEO-head_stylized', cx=2.0829506, eye=(0.0441, -0.0912, 0.7287), R=0.0372)
REAL = dict(name='body_real_l2', cx=-2.264319, eye=(0.0329, -0.1218, 1.5737), R=0.0119)
# (The first try shaped A and B from the stylized man's own head: its flat
# planes under big eyes read as a witch. This bust has the soft forms the
# original has; it is young, so the moves below age it.)


def film(f, k):
    """A and B: the film face. k holds the amounts that differ between them. Targets are the original's
    proportions in eye spacings E (0.088 m): half face width 0.985, nose tip 0.51 below the eyes, nose 0.53 wide,
    mouth 0.84 and chin 1.6 below, ears 0.75 tall, brows 0.57 above."""
    eye = np.array(STY['eye'])
    # Ears: smaller, closer in.
    f.scale((0.096, 0.0, 0.712), (0.070, 0.075, 0.095), k['ear'], core=0.55)
    f.rot((0.094, -0.03, 0.712), (0.070, 0.075, 0.095), k['ear_in'], axis=2, core=0.5)
    # Whole head narrower, then the face in front of the ears tapering to the chin.
    f.width([0.56, 0.60, 0.70, 0.88], [1.0, k['head_w'], k['head_w'], k['head_w']])
    f.width([0.575, 0.60, 0.63, 0.66, 0.70, 0.74], k['taper'], y=(-0.05, 0.03))
    # Longer below the nose, and a real chin.
    low = 1 - ss(0.600, 0.675, f.q[:, 2])
    if k.get('rigid'):      # the mouth goes down in one piece, or a long face stretches its lower lip into a tongue
        low = 0.35 * (1 - ss(0.656, 0.682, f.q[:, 2])) + 0.65 * (1 - ss(0.598, 0.624, f.q[:, 2]))
    f.q[:, 2] -= k['long'] * low * (1 - ss(-0.06, 0.03, f.q[:, 1]))
    f.grab((0.0, -0.146, 0.600), (0.045, 0.05, 0.034), k['chin'])
    f.grab((0.066, -0.030, 0.628), (0.036, 0.055, 0.036), k['jaw'])
    # Eyes.
    f.scale(eye * [k['head_w'], 1, 1], 0.080, k['eye'], core=0.52)
    e2, R2 = eye * [k['head_w'], 1, 1], STY['R'] * k['eye']
    f.grab(e2, 0.095, k['eye_move'], core=0.48)
    e2 = e2 + k['eye_move']
    f.lid(e2, R2, up=k['lid_up'], low=k['lid_low'])
    f.grab((0.042, -0.140, 0.772), (0.050, 0.045, 0.026), k['brow'])
    # Nose: slimmer and longer, with a bridge, and a rounded tip.
    f.scale((0.0, -0.160, 0.684), (0.046, 0.060, 0.040), (k['nose_w'], 1, 1), core=0.4)
    f.scale((0.0, -0.170, 0.686), (0.022, 0.028, 0.022), k['nose_tip'], core=0.2)
    f.grab((0.0, -0.172, 0.686), (0.032, 0.045, 0.032), k['nose_move'])
    f.scale((0.0, -0.150, 0.722), (0.030, 0.045, 0.034), (k['bridge_w'], 1, 1), core=0.2)
    f.grab((0.0, -0.152, 0.718), (0.017, 0.035, 0.034), k['bridge'])
    # Mouth: thinner lips, set back; the smile bends the whole mouth like a bow (pulling only the corners up
    # left the lower lip hanging as a point).
    z = 0.642 - 0.35 * k['long']
    f.scale((0.0, -0.155, z), (0.050, 0.045, 0.028), (k['mouth_w'], 1.0, k['lips']), core=0.5)
    f.grab((0.0, -0.155, z), (0.050, 0.05, 0.034), k['mouth_move'], core=0.3)
    u = np.clip(f.q[:, 0] / (0.030 * max(1.0, k['head_w'] * k['mouth_w'] / 1.026) if k.get('rigid') else 0.030), 0, 1.6)      # (a wide mouth: its corners rise too)
    reach = (1 - ss(0.35, 1.0, np.abs(f.q[:, 2] - z) / 0.034)) * (1 - ss(-0.135, -0.090, f.q[:, 1])) * (1 - ss(1.1, 1.6, u))
    f.q[:, 2] += k['smile'] * reach * (np.minimum(u, 1.15) ** 2 - 0.25)
    f.q[:, 1] += k['tuck'] * reach * np.minimum(u, 1.2) ** 3
    if k.get('low'):      # a thinner lower lip: its lower edge comes up, and the skin under it follows
        d = f.q[:, 2] - z - k['smile'] * (np.minimum(u, 1.15) ** 2 - 0.25)
        f.q[:, 2] += (1 - k['low']) * np.interp(-d, [0, 0.0105, 0.034], [0, 0.0105, 0]) * (1 - ss(1.0, 1.6, u)) * (1 - ss(-0.135, -0.090, f.q[:, 1]))
    f.grab((0.021, -0.150, z - 0.010), (0.015, 0.035, 0.013), (0.001, -0.0024, -0.0048))
    f.grab((0.0, -0.160, z - 0.014), (0.012, 0.03, 0.011), (0, 0.0008, 0.0026))
    f.grab((0.054, -0.118, z + 0.030), (0.036, 0.05, 0.032), k['cheek'])
    f.scale((0.0, -0.140, 0.598 - k['long']), (0.050, 0.05, 0.030), (k['chin_w'], 1, 1), core=0.2)
    # Under the eyes: fill the bag's groove.
    f.grab(e2 + [0.002, -0.022, -0.036], (0.034, 0.030, 0.014), k['bag'])
    f.k = k
    return e2, R2


FILM_A = dict(ear=(0.80, 0.76, 0.72), ear_in=4, head_w=0.93, taper=[0.93, 0.93, 0.93, 0.95, 0.985, 1.0], long=0.005,
              chin=(0, -0.004, 0.0), chin_w=1.16, jaw=(0.001, 0, 0), eye=1.07, eye_move=(0.002, -0.002, 0.001), lid_up=1.5, lid_low=1,
              brow=(0, 0.0, 0.003), nose_w=0.64, nose_tip=(1.08, 1.0, 0.98), nose_move=(0, -0.012, -0.003), bridge_w=0.76,
              bridge=(0, -0.008, 0), mouth_w=1.12, lips=0.52, mouth_move=(0, 0.004, 0.002), smile=0.0098, tuck=0.004,
              cheek=(0.0, -0.002, 0.003), bag=(0, -0.0012, 0))
FILM_B = dict(FILM_A, taper=[0.99, 0.985, 0.965, 0.955, 0.97, 1.0], long=0.013, chin=(0, -0.007, 0.0), chin_w=1.16, jaw=(0.006, 0.0, -0.004),
              eye=0.91, eye_move=(-0.001, 0.001, -0.001), lid_up=-1, lid_low=-1, brow=(0, -0.003, 0.001), nose_w=0.64, nose_tip=(1.02, 1.0, 1.0),
              nose_move=(0, -0.007, -0.004), bridge_w=0.86, bridge=(0, -0.006, 0), lips=0.47, low=0.66, mouth_w=1.06, smile=0.0078, tuck=0.0035,
              ear=(0.82, 0.78, 0.74), cheek=(-0.003, 0.001, 0.002))


# Younger and friendlier: rounder, bigger smile.
FILM_D = dict(FILM_A, taper=[0.97, 0.965, 0.95, 0.955, 0.98, 1.0], long=0.009, eye=0.985, eye_move=(0.001, -0.001, 0.0), lid_up=0.5, lid_low=0.5, chin=(0, -0.0055, 0.0), chin_w=1.12,
              jaw=(0.003, 0, -0.002), brow=(0, -0.001, 0.002), nose_w=0.66, nose_tip=(1.06, 1.0, 1.0), nose_move=(0, -0.009, -0.002), bridge_w=0.80, mouth_w=1.17, lips=0.50, smile=0.0112,
              tuck=0.0042, cheek=(0.001, -0.003, 0.0034))
# Lean and long: narrower head, straighter nose, calmer eyes.
FILM_F = dict(FILM_B, head_w=0.905, taper=[0.955, 0.955, 0.945, 0.945, 0.965, 1.0], long=0.018, eye=0.86, eye_move=(-0.001, 0.0015, -0.001), lid_up=-2.0, lid_low=-2.0, chin=(0, -0.0085, 0.0), chin_w=1.12,
              jaw=(0.0045, 0.0, -0.003), nose_w=0.61, nose_tip=(1.0, 1.0, 1.0), nose_move=(0, -0.0075, -0.006), bridge=(0, -0.0075, 0), bridge_w=0.80, mouth_w=1.12, lips=0.43, low=0.56, smile=0.0088,
              cheek=(-0.003, 0.0005, 0.0026))
FILM = dict(A=FILM_A, B=FILM_B, D=FILM_D, F=FILM_F)

# C: the realistic head, nudged toward him. E: pushed further, to where film faces begin: large eyes, a finer nose, a tapered jaw.
REAL_ = {
    'C': dict(eye=1.13, eye_r=0.034, core=0.42, lid=(-1.5, -4), width=[0.96, 0.90, 0.93, 0.96, 0.985], nose=0.80, lips=0.78, mouth=0.95, corner=(0.0030, 0.0030, 0.0106), cheek=(0.0012, -0.0032, 0.0042), jaw=0.001, brow=0.0),
    'E': dict(eye=1.23, eye_r=(0.040, 0.058, 0.052), core=0.46, hug=1.0, out=0.0012, lid=(-3.0, -4.0), width=[0.93, 0.87, 0.90, 0.945, 0.985], nose=0.76, lips=0.74, mouth=0.97, corner=(0.0034, 0.0036, 0.0122), cheek=(0.0016, -0.0038, 0.0050), jaw=0.0, brow=0.0014),
}


def lifelike(f, k):
    eye = np.array(REAL['eye'])
    f.scale(eye, k['eye_r'], k['eye'], core=k['core'])
    f.grab(eye, k['eye_r'], (k.get('out', 0.0), 0, 0), core=k['core'])
    e2, R2 = eye + [k.get('out', 0.0), 0, 0], REAL['R'] * k['eye']
    f.lid(e2, R2, up=k['lid'][0], low=k['lid'][1])
    if k['brow']:
        f.grab((0.034, -0.138, 1.602), (0.040, 0.035, 0.020), (0, 0, k['brow']))
    f.width([1.44, 1.47, 1.50, 1.54, 1.60], k['width'], y=(-0.03, 0.04))
    f.scale((0, -0.150, 1.545), (0.030, 0.035, 0.030), (k['nose'], 1.0, 1.0), core=0.3)
    f.scale((0, -0.146, 1.507), (0.040, 0.035, 0.022), (k['mouth'], 0.94, k['lips']), core=0.45)
    f.grab((0.027, -0.128, 1.507), (0.017, 0.02, 0.014), k['corner'])
    f.grab((0.040, -0.110, 1.532), (0.026, 0.03, 0.020), k['cheek'])
    f.grab((0.070, -0.02, 1.49), (0.035, 0.05, 0.035), (k['jaw'], 0, 0))
    if k.get('hug'):      # the lids lie on the eyeball everywhere: narrowing the head had pulled their outer corners into it
        c = e2 * np.where(f.q[:, :1] < 0, [[-1, 1, 1]], [[1, 1, 1]]); d = f.q - c; r = np.linalg.norm(d, axis=1)
        m = (r < k['hug'] * R2) & (r > 0.6 * R2) & (f.q[:, 1] < e2[1] + 0.1 * R2)
        print('lids lifted off the eyeball:', int(m.sum()), 'points, by up to', round(1000 * float((k['hug'] * R2 - r[m]).max()) if m.any() else 0, 2), 'mm')
        f.q[m] = (c + d * (k['hug'] * R2 / np.maximum(r, 1e-9))[:, None])[m]
    return e2, R2


def smirk(f, eye, amt):
    """The confident smirk he rests in on the site: his left corner and brow a touch higher."""
    f.only = 1
    z = eye[2]
    f.grab((0.034, -0.143, z - 0.085), (0.026, 0.035, 0.022), (0.001 * amt, 0.001 * amt, 0.0035 * amt))
    f.grab((0.040, -0.130, z + 0.040), (0.050, 0.05, 0.028), (0, 0, 0.003 * amt))
    f.only = None


def lip_rings(d, v0, which, marks=None):
    """How far out from the mouth's inside each point is, in edge loops over the lip's width: below 1 is the red
    of the lip. The base marks the inside of the mouth as its own region; its loops run round the lips from there."""
    li, ls, lt = d['li'], d['ls'], d['lt']
    sets, up, low = ((7, 8), 8.5, 17.0) if real(which) else ((7,), 3.7, 5.2) if which in FINE else ((47, 48), 4.7, 5.0)
    nx = np.concatenate([li[1:], li[:1]])
    nx[ls + lt - 1] = li[ls]
    ring = np.full(len(v0), 99)
    ring[li[np.isin(np.repeat(d['fs'], lt), sets)]] = 0
    for r in range(1, 45 if real(which) else 10):
        for a, b in ((li, nx), (nx, li)):
            m = (ring[a] < r) & (ring[b] == 99)
            ring[b[m]] = r
    m = marks or (MARKS_REAL if real(which) else MARKS_STY)
    zl = m['mouth'][2] - (0.004 if real(which) else 0.0)
    t = ring / np.where(v0[:, 2] > zl, up, low) + 0.7 * ss(0.92, 1.25, np.abs(v0[:, 0]) / m['corner'][0]) * (ring > 0)
    return np.where(ring > 60, 9.0, t).astype(np.float32)


def build(which):
    if which in FACES + TOON:
        import faces, toon
        d, v0, marks0, eye, R = (toon if which in TOON else faces).shape(which)
    else:
        src = REAL if real(which) else STY
        marks0 = MARKS_REAL if real(which) else MARKS_STY
        d = load(src['name'], src['cx'])
        v0 = d['v'].copy()
        f = Face(d['v'])
        if real(which):
            eye, R = lifelike(f, REAL_[which])
            smirk(f, eye, 0.26)
        else:
            eye, R = film(f, FILM[which])
            smirk(f, eye, 0.35)
        d['v'] = f.out().astype(np.float32)
    out = os.path.join(D, which)
    os.makedirs(out, exist_ok=True)
    np.savez(os.path.join(out, 'body.npz'), **d)
    marks = {}
    for nm, p in marks0.items():
        marks[nm] = d['v'][np.argmin(np.linalg.norm(v0 - p, axis=1))].tolist()
    d['lips'] = lip_rings(d, v0, which, marks0)
    ear = np.zeros(len(d['v']), np.float32)
    ear[d['li'][np.isin(np.repeat(d['fs'], d['lt']), (4, 5) if real(which) else (3, 4) if which in FINE else (29,))]] = 1
    d['earset'] = ear
    np.savez(os.path.join(out, 'body.npz'), **d)
    json.dump({'eye': [float(x) for x in eye], 'R': float(R), 'marks': marks}, open(os.path.join(out, 'eyes.json'), 'w'), indent=1)
    # A stand-in eyeball for the clay views.
    n, m = 24, 48
    th, ph = np.linspace(0, np.pi, n + 1), np.linspace(0, 2 * np.pi, m, endpoint=False)
    T, P = np.meshgrid(th, ph, indexing='ij')
    s = np.stack([np.sin(T) * np.cos(P), -np.cos(T), np.sin(T) * np.sin(P)], -1).reshape(-1, 3)
    q = np.array([[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n) for j in range(m)])
    iris = np.isin(np.arange(len(q)) // m, range(4))
    for nm, sel in (('eyes', ~iris), ('eye_iris', iris)):
        vv, qq = [], []
        for sd in (1, -1):
            qq.append(q[sel] + len(s) * len(vv)); vv.append(s * R * 0.985 + eye * [sd, 1, 1])
        qq = np.concatenate(qq)
        np.savez(os.path.join(out, nm + '.npz'), v=np.concatenate(vv).astype(np.float32), li=qq.ravel(), ls=np.arange(len(qq)) * 4, lt=np.full(len(qq), 4))
    print(which, 'eye', np.round(eye, 4), 'R', round(R, 4))


if __name__ == '__main__':
    for w in sys.argv[1:] or 'ABCDEF':
        build(w)
