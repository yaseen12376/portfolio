"""Pose solving for the Work section's collection (solve_shelf.py): he stands
in the gap between two of the jars, a curator beside his exhibits. The whole
body free, as in the About act (about_act_rig.py, whose solver this is), with
the two jars beside him solid in place of the headline's word.

The jars are pictures from scripts/blender/pieces/_kit.py: metres there, K of
his units to one of them here, so that he is a little taller than a jar. His
pictures are taken by the jars' own camera, 20 degrees from above, so he and
they stand on one floor. x to screen right, -y toward the viewer, the floor at
ZS; he is at x = 0 and the jars where each pose has them (JARS): he walks up to
one, and the shelf's three small jars are small beside him."""
import os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import about_act_rig as B  # noqa: E402
from about_act_rig import K as SK, CC, A, W, IDX, ZS, pose, joints_posed, deform, REST, az_dir, hand_mid, unpack  # noqa: E402,F401

K = 3.30                                                # his units to a metre of the jars
PITCH, FOV, FRAME, MID = 20.0, 21.0, 1.92, 0.50          # _kit.py's camera(): degrees, metres
GAP = 460 / 425 * FRAME * K / 2                         # from his middle to a jar's (the shelf's columns against its pictures)
SMALL = K * 272 / 425                                   # a small jar's: his units to one of its metres
DOME, WALL, BASE, BASE_H = 0.431, 0.60, 0.57, 0.13       # metres: the glass's radius, its straight part's height, the wooden base
KNOB = (0.054, BASE_H + 1.103)                          # the ball on top: its radius, its middle's height
JARS = [(-GAP, K), (GAP, K)]                            # where they stand, how big


def one_jar(q):
    """Points' distance to a jar standing at the origin of the floor (metres)."""
    r, z = np.hypot(q[:, 0], q[:, 1]), q[:, 2]
    box = lambda a, b: np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0)
    base = box(r - BASE, np.abs(z - 0.5 * BASE_H) - 0.5 * BASE_H)
    h = z - BASE_H
    wall = np.where(h < WALL, r - DOME, np.hypot(r, h - WALL) - DOME)
    return np.minimum(np.minimum(base, wall), np.linalg.norm(q - [0, 0, KNOB[1]], axis=1) - KNOB[0])


def jar_gap(X, th=0.0, comma=True):
    """World points' distance to the nearest jar."""
    X = np.atleast_2d(np.asarray(X, float)) - [0, 0, ZS]
    return np.minimum.reduce([k * one_jar((X - [x, 0, 0]) / k) for x, k in JARS])


def glass(jar, az, h):
    """A point of a jar's glass (where it stands, how big), az degrees round from the side that faces him toward
    the viewer, h metres of its own over its base; and the way out of it there."""
    x, k = jar; side = 1.0 if x > 0 else -1.0; a = math.radians(az); n = np.array([-side * math.cos(a), -math.sin(a), 0.0]); c = np.array([0, 0, BASE_H + min(h, WALL)])
    if h > WALL:
        e = math.asin(min(1.0, (h - WALL) / DOME)); n = n * math.cos(e) + np.array([0, 0, math.sin(e)])
    return np.array([x, 0, ZS]) + k * (c + DOME * n), n


_skin = B.skin


def skin():
    sk = _skin()
    if ('knock', 'L') not in sk.hand:
        v, n = W.hand_mesh('knock')
        for s in 'LR':
            sk.hand['knock', s] = SK.Part(v, n, W.RG.weights_hand, s, 300)
        sk.arm['knock'] = SK.Grid(SK._hand_fn('knock'), *sk._box([v]), 0.008)
    return sk


B.skin, B.word_gap, B.comma_side = skin, jar_gap, lambda X, th, s: np.full(len(X), 9.0)
_res = B.residuals
def residuals(v, k, ref):
    r = [_res(v, k, ref)]
    rot, loc = unpack(v); P = pose(rot, loc); j = joints_posed(P); sk = B.skin()
    H = (P['hips'] @ np.linalg.inv(REST['hips']))
    for s, spec in k.get('behind', {}).items():           # at the small of his back: (across, how far back, height over the hip joints), palm away from it, fingers across
        o = 1.0 if s == 'L' else -1.0; mid = hand_mid(j, s); palm, fing = SK.hand_dirs(P, s)
        want = H[:3, :3] @ (np.array([spec[0], spec[1], REST['hips'][2, 3] + spec[2]])) + H[:3, 3]
        r.append(9.0 * (mid - want)); r.append(k.get('bpalm', 1.6) * (palm - H[:3, :3] @ np.array([0, 1.0, 0.1]))); r.append(1.6 * (fing - H[:3, :3] @ A.unit(np.array([-o, 0.15, spec[3]]))))
        kind = W.shape(k.get(f'hand_{s}', 'open')); d = CC.torso_sdf(CC.to_rest(sk.hand[kind, s].at(P), P, ['hips', 'spine', 'chest']))
        r.append(40.0 * np.maximum(0.0, 0.006 - d))
    for s, (kind, p, n, palm, fing, w) in k.get('touch', {}).items():      # this hand on the glass at p (n the way out of it there): its palm's way, its fingers', how hard it is held to the spot
        X = sk.hand[kind, s].at(P); q, f = SK.hand_dirs(P, s); d = (X - p) @ n; u = np.exp(-(d - d.min()) / 0.02); t = (u[:, None] * X).sum(0) / u.sum() - p      # where it touches
        r.append([30.0 * (SK.softmin(jar_gap(X), 0.006) - 0.002)]); r.append(w * (t - (t @ n) * n))
        r.append(2.5 * (q - A.unit(np.array(palm, float)))); r.append(3.0 * (f - A.unit(np.array(fing, float))))
    for s, (at, palm, fing) in k.get('onhead', {}).items():      # a hand at his own head: where, its palm's way, its fingers', as his head has them
        E = B.rest_head(P); q, f = SK.hand_dirs(P, s); r.append(10.0 * (E[:3, :3] @ hand_mid(j, s) + E[:3, 3] - np.asarray(at, float)))
        r.append(2.5 * (E[:3, :3] @ q - A.unit(np.array(palm, float)))); r.append(2.5 * (E[:3, :3] @ f - A.unit(np.array(fing, float))))
    if 'headgap' in k:                                    # how near his face comes to the glass
        r.append([15.0 * (SK.softmin(jar_gap(deform(P, 'head', sk.head)), 0.02) - k['headgap'])])
    return np.concatenate([np.ravel(np.asarray(a, float)) for a in r])


B.residuals = residuals
solve, face_az, NEUTRAL, NB = B.solve, B.face_az, B.NEUTRAL, B.NB


def report(v, k):
    sk = B.skin(); rot, loc = unpack(v); P = pose(rot, loc); j = joints_posed(P); out = []
    for s in 'LR':
        X = sk.hand[W.shape(k.get(f'hand_{s}', 'open')), s].at(P); palm, fing = SK.hand_dirs(P, s)
        out.append(f"{s}: glass {jar_gap(X).min() * 100:+.1f} torso {CC.torso_sdf(CC.to_rest(X, P, ['hips', 'spine', 'chest'])).min() * 100:+.1f} palm {np.round(palm, 1)} fingers {np.round(fing, 1)} at {np.round(hand_mid(j, s) - [0, 0, ZS], 2)}")
    for s, (kind, p, n, *_) in k.get('touch', {}).items():
        X_ = sk.hand[kind, s].at(P); i = int(np.argmin(jar_gap(X_))); out.append(f"{s} {kind} touches {jar_gap(X_)[i] * 100:+.1f}, {np.linalg.norm(X_[i] - p) * 100:.0f} from the spot")
    out.append('to the jars: ' + ' '.join(f'{n} {float(g) * 100:.0f}' for n, g in (('head', jar_gap(deform(P, 'head', sk.head)).min()), ('body', min(jar_gap(p.at(P)).min() for p in sk.body + sk.legs)), ('sleeves', min(jar_gap(sk.slv[s].at(P)).min() for s in 'LR')))))
    out.append('at limit: ' + (' '.join(n for n, i in IDX.items() if min(v[i] - B.LO[i], B.HI[i] - v[i]) < 0.5 and not n.startswith('root')) or 'none'))
    out.append(f"pelvis {np.round(j['pelvis'] - [0, 0, ZS], 2)} head {np.round(j['head_top'] - [0, 0, ZS], 2)} knees {-rot['shin.L'][0]:.0f} {-rot['shin.R'][0]:.0f}")
    return ' | '.join(out)
