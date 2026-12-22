"""Everything Blender needs for the case study's three moments, in one file it can read without scipy or the solver:
cloche_scene.json: the hand on the ball (its finger table), and for each of the two views (beside the jar: lift, present;
by the arrow at the page's end: next) its camera and its frames: pose, where the glass is, and the part of the picture to
trace (him, with his real hair, which stands out further than clay's, and the glass while it is drawn with him).

The glass is drawn with him all through 'lift', from the first frame to the last (the page hides its own live one); in
'present' it stays the page's, and 'behind' says how much of him is behind it there.

usage: python cloche_export.py <lift.pkl> <present.pkl> <next.pkl> [--out <dir>]            (cloche_atlas.py's)"""
import os, sys, json, math, pickle
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.spatial import ConvexHull
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import solve_cloche as C  # noqa: E402
import cloche_knob as CK  # noqa: E402
X, ZS = C.X, C.ZS

# A view: the middle its camera looks at, how far, from how high; px to a unit there; how big a unit and where that middle
# is on a 1440 x 900 page; the picture's box round it (left, top, width, height, units).
PAGE = C.BOX[2] / C.SPAN
VIEWS = dict(
    jar=dict(target=[float(C.AT[0]), float(C.AT[1]), float(ZS + X.MID * C.JK)], dist=float(C.DIST), pitch=float(X.PITCH), px=150, page=PAGE, at=[C.BOX[0] + C.BOX[2] / 2, C.BOX[1] + C.BOX[2] / 2], box=None),
    arrow=dict(target=[0.0, 0.0, float(ZS + 2.8)], dist=17.5, pitch=float(C.NEXT['el']), px=76, page=float(C.NEXT['px']), at=[float(C.NEXT['x']), float(C.NEXT['floor'] - 2.8 * C.NEXT['px'])], box=None))
ROOM, HAIR = 0.07, 0.06                                 # units round what clay shows, and round his real hair's strands
R = lambda q, n=5: [round(float(x), n) for x in q]
_z = np.load(os.path.join(HERE, '..', '..', '..', '..', 'build', '3d', 'hero', 'hair_asset', 'hair_07_1_wolf.npz'))['pts'].reshape(-1, 3).astype(float)
STRANDS = np.c_[_z[ConvexHull(_z).vertices], np.ones(len(ConvexHull(_z).vertices))] @ np.linalg.inv(X.REST['head']).T; del _z


def seen(p, v):
    """World points -> units right and up of the view's middle, and how near."""
    a = math.radians(v['pitch']); q = np.asarray(p, float)[:, :3] - v['target']; y, z = q[:, 1], q[:, 2]; near = z * math.sin(a) - y * math.cos(a); k = v['dist'] / (v['dist'] - near)
    return q[:, 0] * k, (z * math.cos(a) + y * math.sin(a)) * k, near


def span(st, g, view):
    """The box round him (and the glass, where it is given): left, top, right, bottom, in units of the view."""
    global FIG
    if 'FIG' not in globals():
        from cpu_view import Figure
        FIG = Figure()
    P = np.vstack([s[0] for s in FIG.surfaces(st)]); x, y, _ = seen(P, view); q = [x.min() - ROOM, y.max() + ROOM, x.max() + ROOM, y.min() - ROOM]
    x, y, _ = seen(STRANDS @ X.pose(st['rot'], st['loc'])['head'].T, view); q = [min(q[0], x.min() - HAIR), max(q[1], y.max() + HAIR), max(q[2], x.max() + HAIR), min(q[3], y.min() - HAIR)]
    if g is not None:
        C.put(**g); v = C.lathe()[0]; x, y, _ = seen(np.vstack([v * [1.02, 1.02, 1.0]]) @ C.STATE['R'].T + C.STATE['c'], view); q = [min(q[0], x.min() - ROOM), max(q[1], y.max() + ROOM), max(q[2], x.max() + ROOM), min(q[3], y.min() - ROOM)]
    return q


def one(a):
    return [span(st, g, v) for st, g, v in a]


def main():
    out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else HERE; J = int(os.environ.get('JOBS', 5))
    acts = {}
    for p in sys.argv[1:4]:
        D = pickle.load(open(p, 'rb')); acts[D['act']] = D
    views = {}
    for vn, names in (('jar', ('lift', 'present')), ('arrow', ('next',))):
        v = VIEWS[vn]; Q = [(f'{n}_{i:03d}', st, g if n == 'lift' else None) for n in names for i, (st, g) in enumerate(acts[n]['frames'])]
        with ProcessPoolExecutor(J) as ex:
            S = np.zeros((len(Q), 4))
            for j, r in enumerate(ex.map(one, [[(st, g, v) for _, st, g in Q[j::J]] for j in range(J)])):
                S[j::J] = r
        e = [math.floor(S[:, 0].min() * 10) / 10, math.ceil(S[:, 1].max() * 10) / 10, math.ceil(S[:, 2].max() * 10) / 10, math.floor(S[:, 3].min() * 10) / 10]
        px, box = v['px'], [e[0], e[1], round(e[2] - e[0], 1), round(e[1] - e[3], 1)]; W, H = (round(box[k] * px / 2) * 2 for k in (2, 3)); box[2:] = [W / px, H / px]; F = []
        for (n, st, g), s in zip(Q, S):
            x0, y0, x1, y1 = max(0, int((s[0] - box[0]) * px)), max(0, int((box[1] - s[1]) * px)), min(W, int((s[2] - box[0]) * px) + 1), min(H, int((box[1] - s[3]) * px) + 1)
            f = dict(name=n, rot={k: R(q) for k, q in st['rot'].items()}, loc={k: R(q) for k, q in st['loc'].items()}, gaze_at=R(st['gaze_at']), face={k: round(float(q), 4) for k, q in st['face'].items()}, blink=round(float(st['blink']), 4), hand_R=st['hand_R'], hand_L=st['hand_L'], box=[x0, y0, x1 - x0, y1 - y0])
            if g is not None:
                C.put(**g); f['glass'] = dict(c=R(C.STATE['c'], 6), R=[R(r, 7) for r in C.STATE['R']])
            F.append(f)
        a = np.array([f['box'][2] * f['box'][3] for f in F]); print(vn, len(F), 'frames; the picture', W, 'x', H, 'px, box', [round(q, 3) for q in box], f'; traced of it {a.mean() / W / H:.0%} ({a.mean() / 1e3:.0f} thousand px)')
        views[vn] = dict(v, box=box, frame=[W, H], frames=F)
    json.dump(dict(floor=float(ZS), jk=float(C.JK), jar=R(C.AT), hand=dict(CK.TABLE), notes={n: d['notes'] for n, d in acts.items()}, views=views), open(os.path.join(out, 'cloche_scene.json'), 'w'), separators=(',', ':'), default=float)
    print(os.path.getsize(os.path.join(out, 'cloche_scene.json')) // 1024, 'kB')


if __name__ == '__main__':
    main()
