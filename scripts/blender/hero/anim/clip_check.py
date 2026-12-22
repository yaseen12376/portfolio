"""Does any part of him pass through another in the Contact act?

Every frame of anim/contact_act.json, the real meshes (the build's mesh cache,
thinned) are skinned in numpy exactly as Blender does (rig.py's weights, linear
blend), and each test point is taken back into the rest pose of the part it
might be inside, through that part's nearest bone, and measured against the
part's own signed distance field (body.py). Depth > 0 means inside.

Checks (rest-pose overlaps that are there by design, such as the trousers'
top under the sweater or the trouser hem inside the shoe's collar, are left
out: a point counts only if it was outside at rest):
  arm>torso   a sleeve or hand inside the sweater's torso
  hand>head   a hand inside the head
  arm>legs    a hand or sleeve inside a trouser leg
  leg>leg     one trouser leg inside the other
  shoe>shoe   one shoe inside the other (crossed ankles)
  leg>shoe    the trouser leg sunk into its own shoe's upper
  shoe>leg    the shoe's vamp or collar poking out through the trousers
  thigh>torso the thighs pushing into the sweater (the squat)
  floor       a shoe below the floor

usage: python clip_check.py [meshcache dir]
"""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rigfk import pose, REST, BONES, RG, BD
import act_rig as A
import sdf as S
import figure as FG

CACHE = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].isdigit() else 'C:/Users/asus/AppData/Local/Temp/claude/s/567704151157/scratchpad/meshcache'
PARTS = dict(sweater_body='sweater_body_0.006_a_c661a2ca', sleeves='sleeves_0.006_a_134b6afe',
             trousers='trousers_0.006_0386ff89', shoes='shoes_0.006_a_0386ff89', hands='hands_0.0024_a_e6d2254a')
N_PTS = 14000
TOL = 0.006                     # deeper than this is a visible clip (about a pixel and a half on the page)
BONE = {n: (np.array(h, float), np.array(t, float)) for n, h, t, p in BONES}


def load():
    rng = np.random.default_rng(3)
    out = {}
    for nm, fn in PARTS.items():
        v = np.load(os.path.join(CACHE, fn + '.npz'))['v'].astype(float)
        idx = rng.choice(len(v), min(N_PTS, len(v)), replace=False)
        vv = v[idx]
        w = (RG.weights_hand if nm == 'hands' else RG.WEIGHTS[nm])(vv.astype(np.float32))
        tot = sum(w.values())
        tot = np.where(tot > 1e-6, tot, 1.0)
        out[nm] = dict(v=vv, w={b: (a / tot).astype(float) for b, a in w.items() if a.max() > 0})
    return out


def skin(part, P):
    v = part['v']
    acc = np.zeros_like(v)
    for b, w in part['w'].items():
        M = P[b] @ np.linalg.inv(REST[b])
        acc += w[:, None] * (v @ M[:3, :3].T + M[:3, 3])
    return acc


def to_rest(X, P, bones):
    """Each point back into rest space through the nearest of `bones` (posed)."""
    best = np.full(len(X), np.inf)
    out = X.copy()
    for b in bones:
        M = P[b] @ np.linalg.inv(REST[b])
        h, t = (M[:3, :3] @ BONE[b][0] + M[:3, 3]), (M[:3, :3] @ BONE[b][1] + M[:3, 3])
        u = t - h
        s = np.clip((X - h) @ u / (u @ u), 0, 1)
        d = np.linalg.norm(X - (h + s[:, None] * u), axis=1)
        m = d < best
        Mi = np.linalg.inv(M)
        out[m] = X[m] @ Mi[:3, :3].T + Mi[:3, 3]
        best = np.minimum(best, d)
    return out


def leg_sdf(q, side):
    """One trouser leg (rest space, the side's own: +x left)."""
    m = q.copy()
    if side == 'R':
        m[:, 0] = -m[:, 0]
    top = (BD.LEG_X, -0.04, BD.Z_CROTCH + 0.06)
    hem = (BD.LEG_X + 0.005, -0.05, BD.Z_ANKLE + 0.05)
    d = S.round_cone(m.astype(np.float32), top, hem, BD.LEG_R[0], BD.LEG_R[1])
    return np.maximum(d, (BD.Z_ANKLE - 0.01) - q[:, 2])


def shoe_sdf(q, side):
    m = q.copy()
    if side == 'R':
        m[:, 0] = -m[:, 0]
    d = BD.shoes(m.astype(np.float32)).astype(float)
    return np.where(m[:, 0] < 0.05, 1.0, d)       # the shoe field is mirrored: only this side's shoe


def torso_sdf(q):
    return BD.sweater_torso(q.astype(np.float32)).astype(float)


def head_sdf(q):
    return FG._masses(q.astype(np.float32), S.mirror_x(q.astype(np.float32))).astype(float)


def side_mask(v, s):
    return v[:, 0] >= 0 if s == 'L' else v[:, 0] < 0


def depth(sdf_rest_now, sdf_rest_rest):
    """How far inside, for points that were outside at rest."""
    d = np.where(sdf_rest_rest > 0.004, -sdf_rest_now, 0.0)
    return np.maximum(d, 0.0)


def main():
    frames = json.load(open(os.path.join(HERE, 'contact_act.json')))['frames']
    parts = load()
    sv, hv, tv, shv = parts['sleeves']['v'], parts['hands']['v'], parts['trousers']['v'], parts['shoes']['v']
    torso_b = ['hips', 'spine', 'chest']
    # rest-pose distances (what overlaps by design)
    arm_rest = torso_sdf(np.vstack([sv, hv]))
    hand_head_rest = head_sdf(hv)
    thigh_rest = torso_sdf(tv)
    rest_leg = {s: leg_sdf(tv, s) for s in 'LR'}
    rest_shoe = {s: shoe_sdf(tv, s) for s in 'LR'}
    rest_shoe_shoe = {s: shoe_sdf(shv, s) for s in 'LR'}
    rest_shoe_leg = {s: leg_sdf(shv, s) for s in 'LR'}
    rest_arm_leg = {s: leg_sdf(np.vstack([sv, hv]), s) for s in 'LR'}
    rows = []
    for fr in frames:
        rot = {b: tuple(v) for b, v in fr['rot'].items()}
        loc = {b: tuple(v) for b, v in fr['loc'].items()}
        P = pose(rot, loc)
        X = {nm: skin(p, P) for nm, p in parts.items()}
        arms = np.vstack([X['sleeves'], X['hands']])
        r = {}
        q = to_rest(arms, P, torso_b)
        r['arm>torso'] = depth(torso_sdf(q), arm_rest)
        q = to_rest(X['hands'], P, ['head'])
        r['hand>head'] = depth(head_sdf(q), hand_head_rest)
        al, ll, ss, ls, sl, tt = [], [], [], [], [], []
        av = np.vstack([sv, hv])
        for s in 'LR':
            o = 'R' if s == 'L' else 'L'
            q = to_rest(arms, P, [f'thigh.{s}', f'shin.{s}'])
            al.append(depth(leg_sdf(q, s), rest_arm_leg[s]))
            # the other leg's trousers inside this leg
            mo = side_mask(tv, o)
            q = to_rest(X['trousers'][mo], P, [f'thigh.{s}', f'shin.{s}'])
            ll.append(depth(leg_sdf(q, s), rest_leg[s][mo]))
            mo = side_mask(shv, o)
            q = to_rest(X['shoes'][mo], P, [f'foot.{s}', f'toe.{s}'])
            ss.append(depth(shoe_sdf(q, s), rest_shoe_shoe[s][mo]))
            # this side's trousers into its own shoe, and the shoe out through them
            ms = side_mask(tv, s)
            q = to_rest(X['trousers'][ms], P, [f'foot.{s}', f'toe.{s}'])
            ls.append(depth(shoe_sdf(q, s), rest_shoe[s][ms]))
            ms = side_mask(shv, s)
            q = to_rest(X['shoes'][ms], P, [f'shin.{s}'])
            sl.append(depth(leg_sdf(q, s), rest_shoe_leg[s][ms]))
        r['arm>legs'] = np.concatenate(al)
        r['leg>leg'] = np.concatenate(ll)
        r['shoe>shoe'] = np.concatenate(ss)
        r['leg>shoe'] = np.concatenate(ls)
        r['shoe>leg'] = np.concatenate(sl)
        q = to_rest(X['trousers'], P, torso_b)
        r['thigh>torso'] = depth(torso_sdf(q), thigh_rest)
        r['floor'] = np.maximum(0.0, A.ZS - 0.004 - X['shoes'][:, 2])
        rows.append({k: (float(v.max()) if len(v) else 0.0, int((v > TOL).sum())) for k, v in r.items()})
    keys = list(rows[0])
    print('frame ' + ' '.join(f'{k:>12s}' for k in keys))
    worst = {k: (0.0, -1) for k in keys}
    for n, row in enumerate(rows):
        for k in keys:
            if row[k][0] > worst[k][0]:
                worst[k] = (row[k][0], n)
        if any(row[k][0] > TOL for k in keys) or n % 24 == 0:
            print(f'{n:5d} ' + ' '.join(f'{row[k][0]:7.3f}/{row[k][1]:<4d}' for k in keys))
    print('\nworst: ' + ', '.join(f'{k} {d:.3f} @f{n}' for k, (d, n) in worst.items()))
    json.dump(rows, open(os.path.join(HERE, '..', '..', '..', '..', 'build', 'review', 'contact', 'act', 'clip_check.json'), 'w'))


if __name__ == '__main__':
    main()
