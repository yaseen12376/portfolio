"""
More faces, G to N, for the same bodies.

G to K are film faces between two heads of the base bundle that share one
layout: the soft young bust A, B, D and F are made from, and the head of the
film man, which has a man's jaw, brow and nose. `man` says how far along each
one stands (0 the bust, 1 the man). They then go through film() in head.py like
the first four, and features() below, which has the moves those never had:
cheekbones, hollows, brow ridge, eye slant, nose bridge, tip and wings, jaw.

L to N start from a finer realistic head than C and E, and are brought to the
bust's size so they fit the film bodies' clothes.

  python faces.py match        once: pairs the two film heads' points
  python head.py G H ...       builds the heads
"""
from __future__ import annotations

import os
import sys
from collections import deque

import numpy as np

import head as hd
from head import BASE, FILM_A, FILM_B, FILM_D, STY, ss

EYE_S, EYE_T = np.array([0.0441213, -0.0926607, 0.7286359]), np.array([0.0404223, -0.0829231, 1.6300136])
CX_T = -0.27034333
FINE = dict(name='GEO-head_animation_realistic', cx=1.4625675, eye=(0.0323, -0.1260, 0.7667), R=0.0119)
MARKS_FINE = dict(nose=(0, -0.169, 0.729), mouth=(0, -0.151, 0.694), corner=(0.0265, -0.134, 0.6945), chin=(0, -0.1445, 0.661), under=(0, -0.119, 0.649),
                  brow0=(0.012, -0.147, 0.787), brow1=(0.032, -0.142, 0.795), brow2=(0.056, -0.116, 0.787), cheek=(0.045, -0.122, 0.738), jaw=(0.060, -0.049, 0.683),
                  ear=(0.085, -0.036, 0.745), earhole=(0.066, -0.048, 0.741), top=(0, -0.017, 0.878), back=(0, 0.048, 0.797), front=(0, -0.139, 0.826), nape=(0, 0.021, 0.679), wing=(0.017, -0.144, 0.727))


def match():
    """Walk both film heads from the nose tip, quad by quad, side by side."""
    def edges(d):
        F = [d['li'][a:a + n].tolist() for a, n in zip(d['ls'], d['lt'])]
        return F, {(f[j], f[(j + 1) % len(f)]): (i, j) for i, f in enumerate(F) for j in range(len(f))}
    S, T = (np.load(os.path.join(BASE, n + '.npz')) for n in (STY['name'], 'GEO-body_male_stylized'))
    (FS, HS), (FT, HT) = edges(S), edges(T)
    vs, vt = S['v'] - [STY['cx'], 0, 0], T['v'] - [CX_T, 0, 0]

    def start(v, h, tip):
        a = int(np.argmin(np.linalg.norm(v - tip, axis=1)))
        return a, max((b for x, b in h if x == a and abs(v[b, 0]) < 1e-4), key=lambda i: v[i, 2])
    todo, seen, to = deque([(start(vs, HS, [0, -0.181, 0.684]), start(vt, HT, [0, -0.175, 1.585]))]), set(), {}
    while todo:
        a, b = todo.popleft()
        if a not in HS or b not in HT or HS[a][0] in seen:
            continue
        (i, j), (m, n) = HS[a], HT[b]
        f, g = FS[i], FT[m]
        if len(f) != len(g):
            continue
        seen.add(i)
        for t in range(len(f)):
            p, p1, r, r1 = f[(j + t) % len(f)], f[(j + t + 1) % len(f)], g[(n + t) % len(g)], g[(n + t + 1) % len(g)]
            to.setdefault(p, r); todo.append(((p1, p), (r1, r)))
    np.save(os.path.join(BASE, 'map_S_T.npy'), np.array([to.get(i, -1) for i in range(len(vs))]))
    print('paired', len(to), 'of', len(vs))


def film_base(man):
    """The bust with its face moved toward the man's. Below the chin line it stays the bust, which the collars are fitted to."""
    d = hd.load(STY['name'], STY['cx'])
    v = d['v']; to = np.load(os.path.join(BASE, 'map_S_T.npy'))
    w = np.load(os.path.join(BASE, 'GEO-body_male_stylized.npz'))['v'][to] - [CX_T, 0, 0]
    w = w + (EYE_S - EYE_T) * [0, 1, 1]
    # His eyes stand a little closer: bring them to where the moves expect them.
    q = w * np.where(v[:, :1] < 0, -1, 1); r = np.linalg.norm(q - [EYE_T[0], *EYE_S[1:]], axis=1)
    w[:, 0] += np.where(v[:, 0] < 0, -1, 1) * (EYE_S[0] - EYE_T[0]) * (1 - ss(0.045, 0.090, r)) * ss(0, 0.012, np.abs(v[:, 0]))
    dv = np.where((to < 0)[:, None], 0, w - v)
    # His two sides differ by up to 4 mm (beside the right eye the skin was too thin to hide the eyeball); the bust's are the same, so the pairs come from it.
    from scipy.spatial import cKDTree
    twin = cKDTree(v).query(v * [-1, 1, 1])[1]
    dv = 0.5 * (dv + dv[twin] * [-1, 1, 1])
    fade = ss(0.555, 0.640, v[:, 2] + 0.55 * np.maximum(-0.05 - v[:, 1], 0)) * (np.linalg.norm(dv, axis=1) < 0.03)
    # The mouth stays nearer the bust's: his lower lip is half as thick again, and under a smile it hung like a tongue.
    m = np.linalg.norm((np.abs(v * [1, 0, 0]) + v * [0, 1, 1] - [0, -0.155, 0.638]) / [0.066, 0.075, 0.046], axis=1)
    fade = fade * (1 - 0.88 * (1 - ss(0.45, 1.0, m)))
    fade = fade * (1 - 0.75 * ss(0.765, 0.810, v[:, 2]))         # the forehead too: his has a hard edge at the temple
    d['v'] = v + man * dv * fade[:, None]
    return d, v


def features(f, k, e, R):
    """What sets one face apart from the next. Places are given from the eye's centre, in the bust's size (u)."""
    u = k.get('u', 1.0)
    at = lambda x, y, z: (x * u, e[1] + y * u, e[2] + z * u)
    r = lambda *a: tuple(x * u for x in a)
    g = lambda n: np.array(k[n], float) * u
    if 'slant' in k:                       # the outer corners up (+), degrees
        f.rot(e, 1.75 * R, -k['slant'], axis=1, core=0.62)
    if 'bone' in k:                        # cheekbones
        f.grab(at(0.072, -0.004, -0.030), r(0.036, 0.052, 0.027), g('bone'))
    if 'hollow' in k:                      # under them
        f.grab(at(0.064, -0.006, -0.072), r(0.030, 0.050, 0.030), g('hollow'))
    if 'ridge' in k:                       # the brow's bone
        f.grab(at(0.030, -0.056, 0.040), r(0.048, 0.042, 0.022), g('ridge'))
    if 'hump' in k:                        # the bridge of the nose, half way down
        f.grab(at(0, -0.068, -0.012), r(0.014, 0.040, 0.020), (0, -k['hump'] * u, 0))
    if 'tip' in k:                         # the nose's tip turned up (+), degrees
        f.rot(at(0, -0.062, -0.040), r(0.030, 0.050, 0.030), k['tip'], axis=0, core=0.25)
    if 'wings' in k:                       # nostrils
        f.scale(at(0, -0.060, -0.049), r(0.044, 0.042, 0.019), (k['wings'], 1, 1), core=0.45)
    if 'angle' in k:                       # the corner of the jaw
        f.grab(at(0.074, 0.062, -0.106), r(0.042, 0.075, 0.042), g('angle'))
    if 'point' in k:                       # the chin
        f.grab(at(0, -0.056, -0.132), r(0.036, 0.050, 0.030), g('point'), core=0.2)
    if 'round' in k:                       # the forehead's corner, where front turns to side
        f.grab(at(0.031, -0.012, 0.072), r(0.030, 0.050, 0.050), g('round'))
    if 'bag' in k:                         # the groove under the eye, filled
        f.grab((e[0] + 0.001 * u, e[1] - 0.45 * R, e[2] - 1.65 * R), r(0.034, 0.040, 0.021), g('bag'))
    if 'crown' in k:
        f.q[:, 2] += k['crown'] * u * ss(0.03 * u, 0.15 * u, f.q[:, 2] - e[2])
    return f


FILM = {
    # Round and friendly: full cheeks, small turned-up nose, wide-set eyes.
    'G': dict(FILM_D, man=0.10, head_w=0.965, taper=[1.05, 1.06, 1.06, 1.05, 1.02, 1.0], long=0.004, eye=0.90, eye_move=(0.0028, -0.002, -0.001), nose_w=0.74, nose_tip=(1.12, 1.02, 1.0),
              nose_move=(0, -0.007, 0.002), bridge_w=0.86, bridge=(0, -0.004, 0), tip=5, chin=(0, -0.004, 0.002), chin_w=1.06, mouth_w=1.14, lips=0.56, smile=0.0110, ear=(0.84, 0.80, 0.76), bone=(0.0015, -0.002, 0.001)),
    # The site's face grown up: tapered to a fine chin, slanted eyes, high brows.
    'H': dict(FILM_A, man=0.40, head_w=0.935, taper=[0.86, 0.87, 0.89, 0.925, 0.975, 1.0], long=0.011, eye=0.93, eye_move=(0.0005, 0, 0), lid_up=-1.5, lid_low=-1, slant=5, nose_w=0.60, nose_move=(0, -0.007, -0.004), hump=0.0012,
              chin=(0, -0.008, 0.0), chin_w=0.98, mouth_w=1.04, lips=0.46, low=0.58, smile=0.0086, brow=(0, 0.0, 0.004), bone=(0.004, -0.002, 0.002), hollow=(-0.003, 0.002, 0)),
    # Square jaw, strong brow, straight nose.
    'I': dict(FILM_B, man=1.0, head_w=0.945, taper=[1.13, 1.11, 1.06, 1.01, 0.99, 1.0], long=0.010, eye=0.80, eye_move=(-0.0015, 0.003, -0.001), lid_up=-3, lid_low=-3, nose_w=0.68, nose_tip=(1.0, 1.0, 1.0), nose_move=(0, -0.005, -0.003),
              chin=(0, -0.007, 0.0), chin_w=1.36, jaw=(0.007, 0, -0.004), angle=(0.006, -0.002, -0.006), ridge=(0, -0.0045, -0.0025), mouth_w=1.05, lips=0.50, low=0.66, smile=0.0062, wings=0.94, bone=(0.002, 0, 0.001)),
    # Long and lean: high cheekbones, long nose with a slight hump, quiet eyes.
    'J': dict(FILM_B, man=0.75, head_w=0.90, temple=0.15, round=(-0.0035, 0.0045, 0), taper=[0.905, 0.905, 0.90, 0.91, 0.955, 1.0], long=0.017, eye=0.78, eye_move=(-0.0045, 0.001, 0), lid_up=-5, lid_low=-3, slant=2, nose_w=0.56, nose_tip=(0.98, 1.0, 1.0), nose_move=(0, -0.0055, -0.009), hump=0.0040,
              bridge=(0, -0.008, 0), bridge_w=0.78, chin=(0, -0.007, 0.0), chin_w=1.10, mouth_w=0.98, lips=0.44, low=0.52, smile=0.0066, bone=(0.0055, -0.002, 0.003), hollow=(-0.006, 0.003, 0), ear=(0.84, 0.80, 0.80), crown=0.012, point=(0, -0.001, -0.007)),
    # Broad and warm: wide face, fuller nose and lips, crinkled eyes.
    'K': dict(FILM_B, man=0.80, head_w=0.985, taper=[1.07, 1.07, 1.06, 1.04, 1.015, 1.0], long=0.006, eye=0.84, eye_move=(0.001, 0.002, -0.001), lid_up=-4, lid_low=-6, nose_w=0.84, nose_tip=(1.10, 1.04, 1.02), nose_move=(0, -0.004, -0.002), bridge_w=0.95,
              bridge=(0, -0.005, 0), chin=(0, -0.005, 0.0), chin_w=1.22, mouth_w=1.12, lips=0.56, low=0.74, smile=0.0104, cheek=(0.002, -0.004, 0.0035), ear=(0.90, 0.84, 0.82), ridge=(0, -0.002, -0.001)),
}

REALER = {
    # Fine and calm: closest to a real face.
    'L': dict(eye=1.20, eye_r=0.035, core=0.42, lid=(-1, -2), width=[0.97, 0.93, 0.93, 0.95, 0.98], nose=0.84, lips=0.84, mouth=1.02, corner=(0.0024, 0.0026, 0.0084), cheek=(0.0010, -0.0026, 0.0034), jaw=0.003, brow=-0.0006,
              chin=(0, -0.004, -0.003), size=1.20, ridge=(0, -0.0030, -0.0015)),
    # Sharp: high cheekbones, slanted eyes under a low brow, a strong straight nose, long square chin.
    'M': dict(eye=1.16, eye_r=0.035, core=0.42, lid=(-5, -6), width=[1.06, 0.99, 0.925, 0.945, 0.98], nose=0.86, lips=0.70, mouth=1.06, corner=(0.0022, 0.0026, 0.0060), cheek=(0.0, 0.0, 0.0016), jaw=0.007, brow=-0.0022,
              chin=(0, -0.006, -0.009), size=1.21, slant=5, bone=(0.0050, -0.0026, 0.0030), hollow=(-0.0030, 0.0018, 0), ridge=(0, -0.0062, -0.0040), hump=0.0052, tip=-6, point=(0, -0.003, -0.004)),
    # Half way to film: large eyes, small nose, tapered jaw.
    'N': dict(eye=1.34, eye_r=(0.036, 0.060, 0.056), core=0.36, deep=(0.0150, 0.0270), back=0.0034, lid=(-2, -2), width=[0.88, 0.85, 0.88, 0.935, 0.98], nose=0.74, lips=0.76, mouth=1.02, corner=(0.0030, 0.0032, 0.0112), cheek=(0.0014, -0.0036, 0.0046), jaw=0.0, brow=0.0010,
              chin=(0, -0.004, -0.002), size=1.20, out=0.0020, tip=5, bag=(0, -0.0052, 0)),
}


def hug(f, e, R, temple=0.0):
    """The lids lie on the eyeball everywhere: narrowing a head pulls their outer corners into it."""
    d = f.q - e; r = np.linalg.norm(d, axis=1)
    R = R * (1 + temple * ss(58, 74, np.degrees(np.arccos(np.clip(-d[:, 1] / np.maximum(r, 1e-9), -1, 1)))) * (d[:, 0] > 0))      # a little more beyond the outer corner, where the skin is thin
    m = (r < R) & (r > 0.6 * R) & (f.q[:, 1] < e[1] + 0.35 * R)
    f.q[m] = (e + d * (R / np.maximum(r, 1e-9))[:, None])[m]


def fine(f, k):
    """lifelike() of head.py for the finer head."""
    eye = np.array(FINE['eye'])
    if 'deep' in k:      # much larger eyes: only the lids come forward with the eyeball, or brow and cheek stand round it as a ring
        d = np.linalg.norm((f.q - eye) / np.array(k['eye_r']), axis=1); g = f.q - eye
        f.q += g * (1 - ss(k['core'], 1.0, d))[:, None] * (k['eye'] - 1) * [1, 0, 1]
        f.q[:, 1] += g[:, 1] * (1 - ss(*k['deep'], np.linalg.norm(g, axis=1))) * (k['eye'] - 1)
    else:
        f.scale(eye, k['eye_r'], k['eye'], core=k['core'])
    f.grab(eye, k['eye_r'], (k.get('out', 0.0), 0, 0), core=k['core'])
    f.grab(eye, np.multiply(k['eye_r'], 0.8), (0, k.get('back', 0.0), 0), core=0.45)
    e2, R2 = eye + [k.get('out', 0.0), k.get('back', 0.0), 0], FINE['R'] * k['eye']
    f.lid(e2, R2, up=k['lid'][0], low=k['lid'][1])
    f.grab((0.034, -0.142, 0.795), (0.040, 0.035, 0.020), (0, 0, k['brow']))
    f.width([0.633, 0.663, 0.693, 0.733, 0.793], k['width'], y=(-0.03, 0.04))
    f.scale((0, -0.155, 0.735), (0.030, 0.035, 0.030), (k['nose'], 1, 1), core=0.3)
    f.scale((0, -0.151, 0.693), (0.040, 0.035, 0.022), (k['mouth'], 0.94, k['lips']), core=0.45)
    f.grab((0.027, -0.133, 0.694), (0.017, 0.02, 0.014), k['corner'])
    f.grab((0.040, -0.114, 0.720), (0.026, 0.03, 0.020), k['cheek'])
    f.grab((0.064, -0.030, 0.680), (0.035, 0.05, 0.035), (k['jaw'], 0, -0.4 * k['jaw']))
    f.grab((0, -0.142, 0.663), (0.032, 0.035, 0.026), k['chin'], core=0.2)
    features(f, dict(k, u=0.76), e2, R2)
    hug(f, e2, R2)
    # A slimmer neck, for the film bodies' collars.
    w = 1 - ss(0.632, 0.674, f.q[:, 2] + 0.35 * np.maximum(-0.05 - f.q[:, 1], 0))
    f.q[:, 0] *= 1 - 0.15 * w
    f.q[:, 1] += -0.13 * w * (f.q[:, 1] + 0.034)
    return e2, R2


def to_bust(p, s):
    """The finer head at the film heads' size, its neck where theirs is."""
    return (np.asarray(p, float) - [0, -0.034, 0.650]) * s + [0, -0.015, 0.590]


def shape(cid):
    """(mesh, points before the moves, marks before the moves, eye, eye radius)"""
    if cid in FILM:
        k = FILM[cid]
        d, v0 = film_base(k['man'])
        f = hd.Face(d['v'])
        e, R = hd.film(f, k)
        features(f, k, e, R)
        hug(f, e, R * 1.012, k.get('temple', 0.075))
        hd.smirk(f, e, 0.35)
        d['v'] = f.out().astype(np.float32)
        return d, v0, hd.MARKS_STY, e, R
    k = REALER[cid]
    d = hd.load(FINE['name'], FINE['cx']); v0 = d['v'].copy()
    f = hd.Face(d['v'])
    e, R = fine(f, k)
    hd.smirk(f, e, 0.22)
    d['v'] = to_bust(f.out(), k['size']).astype(np.float32)
    return d, v0, MARKS_FINE, to_bust(e, k['size']), R * k['size']


if __name__ == '__main__':
    if 'match' in sys.argv:
        match()
