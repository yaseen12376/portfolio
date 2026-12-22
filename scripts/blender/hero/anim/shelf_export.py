"""Everything Blender needs for the shelf's lit frames, in one file it can read without scipy or the solver:
shelf_scene.json: the camera, the knocking fist's finger table, and every frame with its pose and the part
of the picture to trace (him with room for his real hair, which stands out further than clay's; a blink:
round his eyes); and the atlas's notes, for scripts/pack_cameo_shelf.py.

usage: python shelf_export.py <atlas dir> <dir of its clay frames> [--out <dir>]      (shelf_atlas.py's)"""
import os, sys, json, math, pickle
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from scipy.spatial import ConvexHull
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shelf_rig as X  # noqa: E402
from shelf_sprite import BOX as CLAY, DIST  # noqa: E402

BOX = (-2.8, 4.60, 5.6, 6.6)                            # left, top, width, height: more headroom than clay's, for his hair as he straightens up
PX = 120                                                # a unit in the lit frames: 672 x 792 (the page shows 67 to a unit at 1440, the jars' films have 113)
W, H = round(BOX[2] * PX), round(BOX[3] * PX)
assert abs(W - BOX[2] * PX) < 1e-6 and abs(H - BOX[3] * PX) < 1e-6
ROOM, LIDS = (0.16, 0.12, 0.16, 0.07), (0.10, 0.08, 0.10, 0.08)      # units round what clay shows: left, above, right, below
HAIR = 7                                                # px round his real hair, where its strands are in that frame
_z = np.load(os.path.join(HERE, '..', '..', '..', '..', 'build', '3d', 'hero', 'hair_asset', 'hair_07_1_wolf.npz'))['pts'].reshape(-1, 3).astype(float)
STRANDS = np.c_[_z[ConvexHull(_z).vertices], np.ones(len(ConvexHull(_z).vertices))] @ np.linalg.inv(X.REST['head']).T; del _z
SEEN = 3
R = lambda q, n=5: [round(float(x), n) for x in q]


def hair(st):
    """How far his real hair reaches in the picture: left, top, right, bottom, in its px."""
    p = STRANDS @ X.pose(st['rot'], st['loc'])['head'].T; a = math.radians(X.PITCH); D = X.FRAME / 2 / math.tan(math.radians(X.FOV / 2)) * X.K; y, z = p[:, 1], p[:, 2] - X.ZS - X.MID * X.K
    k = D / (D + y * math.cos(a) - z * math.sin(a)); u, v = (p[:, 0] * k - BOX[0]) * PX, (BOX[1] - (z * math.cos(a) + y * math.sin(a)) * k) * PX; return u.min(), v.min(), u.max(), v.max()


def main():
    atlas, src = sys.argv[1:3]; out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else HERE
    S = pickle.load(open(atlas + '/states.pkl', 'rb')); meta = json.load(open(atlas + '/meta.json'))
    read = lambda n: np.asarray(Image.open(f'{src}/{n}.png').convert('RGBA')).astype(int)

    def bounds(m, room, st=None):
        k = 67.0                                        # (the clay's px to a unit)
        y, x = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]; q = [x[0] / k - room[0], y[0] / k - room[1], (x[-1] + 1) / k + room[2], (y[-1] + 1) / k + room[3]]
        dx, dy = CLAY[0] - BOX[0], BOX[1] - CLAY[1]; top = -9.0 if y[0] == 0 else q[1]       # (cut off in clay: all there is above)
        if st is not None:
            h = hair(st); q[0], top, q[2] = min(q[0], (h[0] - HAIR) / PX - dx), min(q[1] if y[0] else 9.0, (h[1] - HAIR) / PX - dy), max(q[2], (h[2] + HAIR) / PX - dx)
        x0, y0, x1, y1 = max(0, int((q[0] + dx) * PX)), max(0, int((top + dy) * PX)), min(W, int((q[2] + dx) * PX) + 1), min(H, int((q[3] + dy) * PX) + 1)
        return [x0, y0, x1 - x0, y1 - y0]

    def one(q):
        n, st, twin = q; a = read(n); assert a.shape[:2] == (round(CLAY[3] * 67), round(CLAY[2] * 67)), (n, a.shape)
        o = [dict(name=n, rot={k: R(v) for k, v in st['rot'].items()}, loc={k: R(v) for k, v in st['loc'].items()}, gaze_at=R(st['gaze_at']), face={k: round(float(v), 4) for k, v in st['face'].items()},
                  blink=round(float(st['blink']), 4), hand_R=st['hand_R'], hand_L=st['hand_L'], box=bounds(a[..., 3] > 0, ROOM, st))]
        if twin:
            o.append(dict(name=n + 'b', of=n, blink=1.0, box=bounds((np.abs(read(n + 'b') - a) > SEEN).any(2), LIDS)))
        return o
    with ThreadPoolExecutor(6) as ex:
        F = [f for o in ex.map(one, [(f'{n}_{f:02d}', st, t) for n, s in S.items() for f, (st, _, _, t) in s.items()]) for f in o]
    # as they are rendered: him at rest, a whole trip, then a jar at a time, so that a long run can be judged early
    way = lambda f: 0 if f['name'].startswith('rest') else 1 if '.' not in f['name'] else 2
    F.sort(key=way)
    json.dump(dict(px=PX, box=list(BOX), frame=[W, H], dist=DIST, pitch=X.PITCH, floor=float(X.ZS), mid=float(X.MID * X.K), unit=float(X.K), meta=meta, frames=F), open(os.path.join(out, 'shelf_scene.json'), 'w'), separators=(',', ':'))
    a = np.array([f['box'][2] * f['box'][3] for f in F]); w = np.array([f['name'][-1] == 'b' for f in F])
    print(len(F), f'frames ({w.sum()} blinks), {a[~w].mean() / 1000:.0f} thousand pixels each ({a[~w].min() / 1000:.0f}..{a[~w].max() / 1000:.0f}) of {W * H / 1000:.0f};', os.path.getsize(os.path.join(out, 'shelf_scene.json')) // 1024, 'kB')
    print('at the picture\'s edge:', [f['name'] for f in F if f['box'][0] == 0 or f['box'][1] == 0 or f['box'][0] + f['box'][2] == W or f['box'][1] + f['box'][3] == H][:12])


if __name__ == '__main__':
    main()
