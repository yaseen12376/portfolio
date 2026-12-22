"""The Work lean's arms on the roof, skin to skin (skin_contact.py): his right
hand lies flat on the roof (the open hand), the left hand rests on its back,
the elbows on the roof's back corners. Run after solve_work_lean.py's body
solve, on its poses; used by it, or alone to look:

usage: python work_arms.py [work_lean.json]   (rewrites it, prints the gaps)
"""
import os, sys, json, math
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skin_contact as K  # noqa: E402
from rigfk import pose, joints_posed  # noqa: E402
import clips as CL  # noqa: E402
import clip_check as CC  # noqa: E402

TOP = CL.WORK_ROOF_Z
X0, X1 = (CL.work_pt((x, 0, 0))[0] for x in CL.WORK_ROOF3['x'])
BACK, FRONT = (CL.work_pt((0, 0, z))[1] for z in CL.WORK_ROOF3['z'])
KINDS = {'R': 'open', 'L': 'fist'}
UNDER, OVER = 'R', 'L'
SKIN = 0.003                    # resting surfaces stay this far apart

# where the elbows rest and where each hand's middle goes (x, y); the hands
# meet a little to the front of the roof's middle
ELBOW = {'L': (0.52, -0.46, TOP + 0.23), 'R': (-0.52, -0.46, TOP + 0.23)}
HAND = {'R': (0.12, -0.97), 'L': (-0.12, -0.94)}
FINGERS = {'R': 52.0, 'L': -54.0}   # the way the fingers point: degrees from -Y toward +X


def roof_gap(X):
    """Distance to the building's box (negative inside; flat over the roof)."""
    q = np.stack([X0 - X[:, 0], X[:, 0] - X1, FRONT - X[:, 1], X[:, 1] - BACK, X[:, 2] - TOP], 1)
    out = np.linalg.norm(np.maximum(q, 0.0), axis=1)
    return np.where(out > 0, out, q.max(1))


def hinge(d, w):
    return w * np.maximum(0.0, SKIN - d)


class Solver:
    def __init__(self):
        self.A = K.Arms(KINDS)
        self.torso0 = {s: CC.torso_sdf(self.A.sleeve[s].v) for s in 'LR'}

    def residuals(self, x, rot, loc, x0, hold):
        A = self.A
        P = pose(K.arm_unpack(x, rot), loc)
        j = joints_posed(P)
        r = []
        X = {s: A.hand[s].at(P) for s in 'LR'}
        V = {s: A.sleeve[s].at(P) for s in 'LR'}
        for s in 'LR':
            gh, gs = roof_gap(X[s]), roof_gap(V[s])
            r += [hinge(gh, 30.0), hinge(gs, 30.0)]
            r.append([12.0 * (K.softmin(gs) - SKIN)])                       # each forearm lies on the roof
            r.append(np.array([6.0, 6.0, 10.0]) * (j[f'elbow.{s}'] - ELBOW[s]))
            mid = 0.45 * j[f'wrist.{s}'] + 0.55 * j[f'hand_end.{s}']
            r.append(6.0 * (mid[:2] - HAND[s]))
            palm, fing = K.hand_dirs(P, s)
            a = math.radians(FINGERS[s])
            r.append([1.2 * palm[0], 1.2 * palm[1], 1.2 * min(0.0, -palm[2] - 0.0) * 1.0])
            r.append(0.8 * (fing[:2] - np.array([math.sin(a), -math.cos(a)]) * np.linalg.norm(fing[:2])))
        # the lower hand on the roof, the upper hand on the lower one
        r.append([20.0 * (K.softmin(roof_gap(X[UNDER])) - SKIN)])
        dh, ds = A.gap(X[OVER], P, UNDER)
        r += [hinge(dh, 30.0), hinge(ds, 30.0)]
        r.append([20.0 * (K.softmin(dh) - SKIN)])
        dh2, ds2 = A.gap(X[UNDER], P, OVER)
        r += [hinge(dh2, 30.0), hinge(ds2, 30.0)]
        dh3, ds3 = A.gap(V[OVER], P, UNDER)
        r += [hinge(dh3, 30.0), hinge(ds3, 30.0)]
        # the sleeves outside the sweater's torso
        for s in 'LR':
            q = CC.to_rest(V[s], P, ['hips', 'spine', 'chest'])
            r.append(15.0 * CC.depth(CC.torso_sdf(q), self.torso0[s]))
        # small and natural: wrists near straight, shoulders where the body put them
        for i, s in enumerate('LR'):
            cx, cz, _, _, _, _, tw, hx, hz = x[9 * i:9 * i + 9]
            r.append([0.006 * hx, 0.010 * hz, 0.002 * tw, 0.02 * (cx - x0[9 * i]), 0.02 * (cz - x0[9 * i + 1])])
        if hold is not None:                    # the other looks keep the first one's hands
            for s in 'LR':
                r.append(15.0 * (j[f'wrist.{s}'] - hold[f'wrist.{s}']))
                r.append(15.0 * (j[f'hand_end.{s}'] - hold[f'hand_end.{s}']))
        return np.concatenate([np.ravel(a) for a in r])

    def solve(self, rot, loc, start=None, hold=None):
        lo, hi = K.arm_bounds()
        x0 = K.arm_pack(rot)
        starts = [start] if start is not None else []
        if start is None:
            # the solver is local, and laying a palm down can be reached by
            # twisting either way: try several
            rng = np.random.default_rng(1)
            for tl in (20.0, 60.0, 90.0):
                for tr in (-90.0, -60.0, -20.0):
                    for _ in range(3):
                        a = x0.copy(); a[6] = tl; a[15] = tr
                        for i in (0, 9):        # the upper arm's roll too
                            a[i + 2:i + 5] += rng.normal(0, 25.0, 3)
                        starts.append(a)
        def run(a, n):
            return least_squares(self.residuals, np.clip(a, lo + 1e-3, hi - 1e-3), args=(rot, loc, x0, hold), bounds=(lo, hi),
                                 x_scale=np.full(len(a), 10.0), diff_step=1e-4, max_nfev=n)
        if len(starts) > 1:                     # a short run from each, then the best few to the end
            q = sorted((run(a, 35) for a in starts), key=lambda q: q.cost)
            print('    starts:', ' '.join(f'{c.cost:.2f}' for c in q))
            starts = [c.x for c in q[:4]]
        q = sorted((run(a, 300) for a in starts), key=lambda q: q.cost)
        print('    solved:', ' '.join(f'{c.cost:.3f}' for c in q))
        best = q[0]
        return best.x, best.cost

    def report(self, rot, loc):
        A, P = self.A, pose(rot, loc)
        X = {k: p.at(P) for k, p in A.full.items()}
        for k, v in X.items():
            g = roof_gap(v)
            print(f'    {k:9s} to the roof: {g.min() * 100:+.1f} cm')
        for a, s in (('hand.L', 'R'), ('hand.R', 'L'), ('sleeve.L', 'R'), ('sleeve.R', 'L')):
            dh, ds = A.gap(X[a][::7], P, s)
            print(f'    {a:9s} to hand.{s} {dh.min() * 100:+.1f} cm, to sleeve.{s} {ds.min() * 100:+.1f} cm')
        for s in 'LR':
            palm, fing = K.hand_dirs(P, s)
            print(f'    {s}: palm {np.round(palm, 2)}, fingers {np.round(fing, 2)}')
        # the arms against the sweater's torso, beyond the rest pose's own overlap
        for s in 'LR':
            for k in ('sleeve', 'hand'):
                p = A.full[f'{k}.{s}']
                q = CC.to_rest(X[f'{k}.{s}'][::5], P, ['hips', 'spine', 'chest'])
                d = CC.depth(CC.torso_sdf(q), CC.torso_sdf(p.v[::5]))
                print(f'    {k}.{s} inside the torso: {d.max() * 100:.1f} cm')


def refine(data, verbose=True):
    sv = Solver()
    start = hold = None
    for p in data['poses']:
        rot = {b: tuple(v) for b, v in p['rot'].items()}
        loc = {b: tuple(v) for b, v in p['loc'].items()}
        x, cost = sv.solve(rot, loc, start, hold)
        rot = K.arm_unpack(x, rot)
        if hold is None:
            hold = joints_posed(pose(rot, loc))
        start = x
        print(f"{p['name']}: arms cost {cost:.4f}", np.round(x, 1).tolist())
        if verbose:
            sv.report(rot, loc)
        p['rot'] = {b: [round(float(c), 3) for c in e] for b, e in rot.items()}
        p['hand_R'] = KINDS['R']
    return data


if __name__ == '__main__':
    f = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'work_lean.json')
    d = refine(json.load(open(f)))
    json.dump(d, open(f, 'w'), indent=1)
    print('wrote', f)
