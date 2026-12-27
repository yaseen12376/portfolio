"""
Six more cartoonish models, O to T. What premium cartoon characters have in
common, and these are built on:

  - one bold shape per head, pushed far, and everything else kept simple
  - large eyes close together, their lids open wide on an ordinary eyeball
  - a nose with a real shape of its own; thick, high, expressive brows
  - big hair in few, thick, clear locks; a thin neck
  - a tilted head, a sideways look, one brow up: never a blank front view
  - skin, hair and wool that stay real

Everything that sets one apart is in T, in one place; the other files read it.

  python head.py O P ...       builds the heads
"""
from __future__ import annotations

import numpy as np

import head as hd
from models import WEAR
from head import FILM_A, FILM_D, MARKS_STY, ss

MOUTH = dict(rigid=True, bag=(0, -0.0034, 0), tuck=0.0022, mouth_move=(0, 0.002, 0.003))
LOCKS = dict(roots=0.60, rim=0.42, edge=0.52, locks=620, per=190, thick=0.0098, subs=3, sub_phase=0.30, apart=0.40, loose=0.045, frizz=0.00035, len_var=0.24, amp=(0.0056, 0.0092), lam=(0.084, 0.116))

# Which hairs the beard keeps (curls.beard): 'stubble' and 'full' everywhere, 'moustache' over a shadow, 'goatee' the site's moustache and chin.
T = {
    # Long tapered face, big round nose, moustache, a mop of soft waves.
    'O': dict(name='the charmer', body='A',
              face=dict(FILM_A, man=0.25, head_w=0.90, taper=[0.86, 0.87, 0.89, 0.93, 0.98, 1.0], long=0.016, eye=1.05, eye_move=(-0.0005, -0.001, 0.002), lid_up=0, lid_low=0, open=(1.42, 1.30, 1.45, 1.10),
                        nose_w=0.78, nose_tip=(1.10, 1.0, 1.0), nose_move=(0, -0.010, -0.004), ball=(1.34, 1.22, 1.26), bridge=(0, -0.006, 0), bridge_w=0.80, mouth_w=1.14, lips=0.44, low=0.42, smile=0.0095, chin=(0, -0.008, 0), chin_w=1.10,
                        brow=(0, 0, 0.007), browup=(0.007, 0.001), cran=[1.0, 1.02, 1.05, 1.06], ear=(0.92, 0.88, 0.84), ear_in=-2, puff=0.004, neck=0.84, big=1.10, inner=True),
              hair=('D', dict(LOCKS, length=1.02, top=1.60, side=0.010, brow=0.024, fringe=0.30, front_up=0.9, amp=(0.0046, 0.0074), parted=0.0, rise=0.38, lean=0.95, way=dict(kind='part', x=-0.038, back=-0.10, down=0.70))),
              brows=(1700, 0.0150, 0.0030), beard=(21000, (0.0040, 0.0078), 0.000082, 'moustache'), tint=0.50, skin=dict(base=(0.560, 0.318, 0.208), thin=0.97), iris=0.43, diverge=4.0, pose=(7, 11, -2), lining=66, nape=(0.002, 0.020), mus=(0.011, 0.0078)),
    # An upside-down triangle: wide brow, narrow chin, glasses, short beard.
    'P': dict(name='the thinker', body='D',
              face=dict(FILM_A, man=0.45, head_w=0.93, taper=[0.80, 0.81, 0.84, 0.90, 0.98, 1.0], long=0.012, eye=1.00, eye_move=(0.003, 0, 0.001), lid_up=0, lid_low=0, open=(1.32, 1.20, 1.25, 1.08),
                        nose_w=0.66, nose_tip=(1.0, 1.0, 1.0), nose_move=(0, -0.011, -0.006), ball=(1.14, 1.10, 1.10), bridge=(0, -0.008, 0), bridge_w=0.78, hump=0.002, mouth_w=1.08, lips=0.42, low=0.42, smile=0.0080, chin=(0, -0.010, 0), chin_w=0.98,
                        brow=(0, 0, 0.005), browup=(0.000, 0.006), cran=[1.0, 1.04, 1.09, 1.10], ear=(0.90, 0.86, 0.82), ear_in=-1, puff=0.002, neck=0.82, big=1.10, inner=True),
              hair=('A', dict(LOCKS, length=1.12, top=1.35, front_up=1.7)),
              brows=(1700, 0.0140, 0.0022), beard=(34000, (0.0042, 0.0088), 0.000082, 'full'), tint=0.75, skin=dict(base=(0.580, 0.340, 0.228), thin=0.97), iris=0.43, diverge=4.0, pose=(-6, -10, 1), lining=66, glasses='round'),
    # A square: huge jaw and beard, small ears, big soft nose.
    'Q': dict(name='the gentle giant', body='A',
              face=dict(FILM_D, man=0.75, head_w=0.98, taper=[1.20, 1.20, 1.16, 1.09, 1.02, 1.0], long=0.014, eye=0.92, eye_move=(-0.003, 0.001, 0.003), lid_up=0, lid_low=0, open=(1.32, 1.20, 1.45, 1.05),
                        nose_w=0.92, nose_tip=(1.1, 1.0, 1.0), nose_move=(0, -0.010, 0.000), ball=(1.46, 1.28, 1.30), bridge=(0, -0.004, 0), bridge_w=0.95, mouth_w=1.12, lips=0.44, low=0.44, smile=0.0095, chin=(0, -0.006, 0), chin_w=1.42, jaw=(0.010, 0, -0.004),
                        brow=(0, 0, 0.004), browup=(0.004, 0.004), cran=[1.0, 0.96, 0.92, 0.90], ear=(0.74, 0.72, 0.72), ear_in=2, puff=0.005, neck=0.90, big=1.08),
              hair=('C', dict(LOCKS, length=0.86, top=1.30, front_up=1.5, ridge=0.030)),
              brows=(2000, 0.0170, 0.0016), beard=(52000, (0.0075, 0.0150), 0.000090, 'full'), tint=0.85, skin=dict(base=(0.500, 0.272, 0.172)), iris=0.45, diverge=3.8, pose=(5, -8, 2)),
    # A tall rectangle: long nose, heavy lids, a tower of hair.
    'R': dict(name='the cool one', body='D',
              face=dict(FILM_A, man=0.70, head_w=0.85, taper=[1.02, 1.01, 0.985, 0.97, 0.985, 1.0], long=0.026, eye=0.89, eye_move=(-0.0010, -0.001, -0.001), lid_up=-9, lid_low=-2, open=(1.40, 1.28, 1.46, 1.14),
                        nose_w=0.64, nose_tip=(1.0, 1.0, 1.0), nose_move=(0, -0.012, -0.014), ball=(1.16, 1.12, 1.10), bridge=(0, -0.010, 0), bridge_w=0.80, hump=0.004, mouth_w=1.06, lips=0.40, low=0.38, smile=0.0070, chin=(0, -0.009, 0), chin_w=1.28, jaw=(0.004, 0, -0.004),
                        brow=(0, 0, 0.002), browup=(0.008, -0.002), cran=[1.0, 1.0, 0.99, 0.98], ear=(0.94, 0.90, 0.88), ear_in=-1, puff=0.002, neck=0.80, big=1.08, temple=0.09, inner=True),
              hair=('A', dict(LOCKS, length=1.18, top=1.38, front_up=1.6, wild=0.07, rise=0.8, way=dict(kind='back', side=0.34, back=0.95, down=0.50))),
              brows=(1700, 0.0146, -0.0004), beard=(24000, (0.0020, 0.0038), 0.000076, 'stubble'), tint=0.62, skin=dict(base=(0.545, 0.312, 0.206), thin=0.97), iris=0.46, diverge=3.8, pose=(-7, 12, -4), lining=66),
    # A circle: round cheeks, button nose, the biggest smile.
    'S': dict(name='the sunny one', body='A',
              face=dict(FILM_D, man=0.0, head_w=0.97, taper=[1.03, 1.05, 1.07, 1.07, 1.03, 1.0], long=0.000, eye=1.06, eye_move=(0.0020, -0.001, 0.001), lid_up=0, lid_low=0, open=(1.40, 1.26, 1.32, 1.08),
                        nose_w=0.84, nose_tip=(1.1, 1.0, 1.0), nose_move=(0, -0.006, 0.006), ball=(1.24, 1.16, 1.18), bridge=(0, -0.001, 0), bridge_w=0.90, tip=8, mouth_w=1.20, lips=0.46, low=0.50, smile=0.0112, chin=(0, -0.004, 0.003), chin_w=1.05,
                        brow=(0, 0, 0.008), browup=(0.003, 0.003), cran=[1.0, 1.0, 1.0, 1.0], ear=(0.90, 0.86, 0.82), ear_in=-3, puff=0.008, neck=0.80, big=1.10),
              hair=('A', dict(LOCKS, length=0.92, top=1.12, side=0.012, brow=0.028, amp=(0.0058, 0.0092), lam=(0.070, 0.092), front_up=0.8, rise=0.8, way=dict(kind='back', side=0.80, back=-0.02, down=0.45))),
              brows=(1500, 0.0140, 0.0030), beard=(9000, (0.0012, 0.0022), 0.000066, 'stubble'), tint=0.36, skin=dict(base=(0.600, 0.352, 0.238), amt=0.50), iris=0.43, diverge=4.2, pose=(8, -9, -2)),
    # The site's face, turned up: round eyes, long slim nose, moustache and chin beard, middle-parted hair.
    'T': dict(name='him today, turned up', body='A',
              face=dict(FILM_A, man=0.10, head_w=0.95, taper=[0.80, 0.83, 0.90, 0.97, 1.01, 1.0], long=0.010, eye=1.08, eye_move=(0.0015, -0.002, 0.001), lid_up=0, lid_low=0, open=(1.48, 1.40, 1.42, 1.10),
                        nose_w=0.58, nose_tip=(1.0, 1.0, 1.0), nose_move=(0, -0.013, -0.008), ball=(1.12, 1.08, 1.06), bridge=(0, -0.009, 0), bridge_w=0.74, mouth_w=1.10, lips=0.42, low=0.42, smile=0.0085, chin=(0, -0.007, 0), chin_w=0.95,
                        brow=(0, 0, 0.007), browup=(0.008, 0.000), cran=[1.0, 1.02, 1.04, 1.04], ear=(0.90, 0.86, 0.82), ear_in=-1, puff=0.003, neck=0.82, big=1.10),
              hair=('E', dict(LOCKS, length=1.02, top=1.55, fringe=0.55, parted=0.0, rise=0.38, lean=0.95, side=0.011, brow=0.022, front_up=1.0)),
              brows=(1500, 0.0128, 0.0030), beard=(21000, (0.0050, 0.0098), 0.000086, 'goatee'), tint=0.70, skin=dict(base=(0.570, 0.330, 0.218)), iris=0.42, diverge=4.2, pose=(-7, 9, -2), nape=(-0.006, 0.010), mus=(0.014, 0.0052)),
}

T['U'] = dict(T['P'], body='A')


def spread(f, e, R, up, low, inner, outer):
    """Slide the lids over the eyeball, away from the gaze: a wider eye without a larger ball. 1 leaves a side as it is."""
    p = f.q - e
    d = np.linalg.norm(p, axis=1)
    th = np.arccos(np.clip(-p[:, 1] / np.maximum(d, 1e-9), -1, 1))
    ro = np.hypot(p[:, 0], p[:, 2]); cx, cz = p[:, 0] / np.maximum(ro, 1e-9), p[:, 2] / np.maximum(ro, 1e-9)
    m = np.where(cx > 0, outer, inner) * cx ** 2 + np.where(cz > 0, up, low) * cz ** 2
    t2 = th * (1 + (m - 1) * (1 - ss(np.radians(30), np.radians(100), th)) * (1 - ss(R * 1.06, R * 1.75, d)))
    f.q = e + np.stack([d * np.sin(t2) * cx, -d * np.cos(t2), d * np.sin(t2) * cz], 1)


def ease(f, d, e, R, rounds=14):
    """Even out the skin round the eyes: opened wide, the lids leave a ring like the edge of a pair of goggles."""
    li, ls, lt = d['li'], d['ls'], d['lt']
    nx = np.concatenate([li[1:], li[:1]]); nx[ls + lt - 1] = li[ls]
    a, b = np.concatenate([li, nx]), np.concatenate([nx, li]); n = np.maximum(np.bincount(a, minlength=len(f.q)), 1)[:, None]
    r = np.linalg.norm(f.q - e, axis=1)
    w = ss(1.10 * R, 1.34 * R, r) * (1 - ss(1.9 * R, 2.5 * R, r)) * ss(0.012, 0.022, f.q[:, 0]) * (f.q[:, 1] < e[1] + 0.9 * R)
    for _ in range(rounds):
        m = np.stack([np.bincount(a, f.q[b, c], len(f.q)) for c in range(3)], 1) / n
        f.q += (0.6 * w)[:, None] * (m - f.q)


def inner(f, d, e, R):
    """Beyond the outer corner, the lid's inside stays on the ball: in a narrow temple it came out through the skin in front of it."""
    li, ls, lt = d['li'], d['ls'], d['lt']
    q = f.out().astype(float); p = q[li]; nx = np.concatenate([li[1:], li[:1]]); nx[ls + lt - 1] = li[ls]
    fn = np.add.reduceat(np.cross(p, q[nx]), ls)      # (Newell: the face's normal, as long as its area; on the whole head, for in the folded one a half is inside out)
    vn = np.stack([np.bincount(li, np.repeat(fn[:, c], lt), len(f.q)) for c in range(3)], 1)
    g = f.q - e; r = np.linalg.norm(g, axis=1); az = np.degrees(np.arctan2(g[:, 0], -g[:, 1]))
    m = ((vn * (q - e * np.where(q[:, :1] < 0, [-1, 1, 1], 1))).sum(1) < 0) & (r > 1.004 * R) & (r < 1.6 * R) & (az > 57) & (az < 175) & (np.abs(g[:, 2]) < 0.9 * R)
    f.q[m] = (e + g * (1.004 * R / np.maximum(r, 1e-9))[:, None])[m]
    print('lid inside drawn in:', int(m.sum()), 'points')


def push(f, k, e, R, at):
    """The bold moves, on top of film() and features(). at(name): where a mark is now."""
    spread(f, e, R, *k['open'])
    if 'ball' in k:      # the nose's end, as a shape of its own
        c = at('nose') + [0, 0.016, 0.001]
        f.scale(c, (0.040, 0.040, 0.034), k['ball'], core=0.40)
    if k.get('puff'):    # cheeks pushed up by the smile
        c = at('corner')
        f.grab(c + [0.020, 0.012, 0.022], (0.036, 0.050, 0.030), (0.45 * k['puff'], -k['puff'], 0.5 * k['puff']))
        f.grab(c + [0.004, 0.004, 0.000], (0.016, 0.030, 0.016), (0.0, 0.35 * k['puff'], 0.0))
    # The skull above the brows, wider or narrower than the face.
    z = np.array([0.0, 0.035, 0.075, 0.150]) + e[2]
    f.q[:, 0] *= np.interp(f.q[:, 2], z, k['cran'])
    # A thin neck under a larger head.
    up = f.q[:, 2] + 0.60 * np.maximum(-0.045 - f.q[:, 1], 0)
    f.q[:, 0] *= 1 + (k['neck'] - 1) * (1 - ss(0.580, 0.640, up))
    f.q[:, 1] += (k['neck'] - 1) * (1 - ss(0.580, 0.640, up)) * (f.q[:, 1] + 0.012)
    # Below the collar's edge the bust spreads into shoulders, which would show behind a collar: it goes straight down instead.
    c = np.array([0, -0.012]); r = np.linalg.norm(f.q[:, :2] - c, axis=1); rn = 0.057 * k['neck'] * (1 - k.get('inside', 0.0) * (1 - ss(0.518, 0.574, f.q[:, 2])))
    lo = 1 - ss(0.572, 0.596, up)
    f.q[:, :2] = c + (f.q[:, :2] - c) * (1 + lo * (np.minimum(1, rn / np.maximum(r, 1e-6)) - 1))[:, None]
    o = np.array([0, -0.012, 0.588])
    f.q += (f.q - o) * ((k['big'] - 1) * ss(0.555, 0.630, up))[:, None]
    return o + (e - o) * k['big'], R * k['big']


def shape(cid):
    """As faces.shape: (mesh, points before the moves, marks before the moves, eye, eye radius)"""
    import faces
    k = dict(T[cid]['face'], **MOUTH, inside=0.78 if WEAR[cid]['neck'] == 'turtle' else 0.0)      # (under a rolled collar the neck ends inside it)
    d, v0 = faces.film_base(k['man'])
    ix = {n: int(np.argmin(np.linalg.norm(v0 - np.array(p), axis=1))) for n, p in MARKS_STY.items()}
    f = hd.Face(d['v'])
    e, R = hd.film(f, k)
    faces.features(f, k, e, R)
    e, R = push(f, k, e, R, lambda n: f.q[ix[n]].copy())
    faces.hug(f, e, R * 1.012, k.get('temple', 0.10))
    ease(f, d, e, R)
    faces.hug(f, e, R * 1.012, k.get('temple', 0.10))
    # One brow higher than the other, and the smile a little to one side.
    for sg, up in zip((1, -1), k['browup']):
        f.only = sg
        f.grab(e + [0.0, -0.040, 0.052], (0.056, 0.060, 0.034), (0, 0, up))
    f.only = 1
    c = f.q[ix['corner']].copy()
    f.grab(c, (0.030, 0.040, 0.026), (0.0012, 0.0010, 0.0034))
    f.only = None
    faces.hug(f, e, R * 1.012, k.get('temple', 0.10))
    if k.get('inner'):
        inner(f, d, e, R)
    d['v'] = f.out().astype(np.float32)
    return d, v0, MARKS_STY, e, R


def turned(p, cid):
    """The head tilted and turned on its neck (degrees: tilt to his left, turn to his left, chin up). p: (..., 3)."""
    tilt, turn, nod = (np.radians(x) for x in T[cid]['pose'])
    q = np.asarray(p, float); s = q.shape; q = q.reshape(-1, 3)
    w = ss(0.560, 0.625, q[:, 2] + 0.60 * np.maximum(-0.045 - q[:, 1], 0))
    o = np.array([0, -0.005, 0.585]); q = q - o
    for a, (i, j) in ((-nod, (1, 2)), (turn, (0, 1)), (tilt, (2, 0))):
        c, n = np.cos(a * w), np.sin(a * w)
        q[:, i], q[:, j] = q[:, i] * c - q[:, j] * n, q[:, i] * n + q[:, j] * c
    return (q + o).reshape(s)
