"""Everything Blender needs for the Experience's lit frames, in one file it can read without scipy:
exp_scene.json: the hand's finger table, the mug's shape, and every frame with its pose and the part of the
picture to trace. And for the packer, exp_windows.npz: which pixels belong to his head, his arm and his feet.

The page adds three parts of him together (src/sections/experience-cameo.js), so a frame of one part only
has to be right inside that part's window: the turns of his head are traced round his head, the arm's frames
round the arm, the feet's round the feet, a blink round his eyes, and a whole move down to where the feet's
window is full. How much each part changes every pixel is measured on the clay frames, all of them, and on
some lit ones traced whole (build_experience.py's experience_test and experience_edges), which have what
clay hasn't: strands of hair, a mug's shadow on his lap. Where one part alone changes a pixel it is that
part's; where two do, each has its share of the change (M1 / (M1 + M2): the worst loss is then as small as
it can be). With the body's they add up to 1.

usage: python exp_export.py <atlas dir> [--out <dir>]      (exp_atlas.py's: states.pkl, meta.json and the clay frames)"""
import os, sys, json, math, pickle
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, grey_dilation, label
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import exp_rig as X  # noqa: E402
from exp_sprite import BOX, DIST  # noqa: E402

PX = 160                                                # a unit in the lit frames: 624 x 912
W, H = round(BOX[2] * PX), round(BOX[3] * PX)
assert abs(W - BOX[2] * PX) < 1e-6 and abs(H - BOX[3] * PX) < 1e-6
HEAD, WHOLE = ('look', 'warm', 'mind'), ('cheers', 'toast', 'sip', 'drink', 'done')
PARTS = ('head', 'arm', 'foot')
SEEN = 3                                                # levels: what counts as a change
ROOM = dict(head=0.085, arm=0.05, foot=0.03)            # units round what changes that are still that part's, where no other has a claim
AIR = 0.24                                              # units of empty air round his head that are his hair's, whichever way he turns
TOP = 48                                                # the mug's highest step: one more and its rim is behind his beard as he looks down
LIT = os.path.join(HERE, '..', '..', '..', '..', '_source-frames', 'blender')
# the lit frames traced whole, in the order build_experience.py has them
WHOLE_LIT = dict(experience_test='look_102 warm_06 cheers_24 sip_11 sip_22 drink_09 done_10 mind_05 look_00 look_248 look_278 lev_00 lev_55 foot_00 foot_16 look_102b'.split(),
                 experience_edges='look_30 look_15 look_124 look_154 lev_48'.split())
R = lambda q, n=5: [round(float(x), n) for x in q]
part = lambda n: 'lids' if n.endswith('b') else 'head' if n.startswith(HEAD) else 'arm' if n.startswith('lev') else 'foot' if n.startswith('foot') else 'whole'


def lathe(prof, n=128):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False); p = np.array(prof)
    V = np.stack([p[:, 0, None] * np.cos(t), p[:, 0, None] * np.sin(t), np.repeat(p[:, 1:2], n, 1)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(n), indexing='ij'); k = (j + 1) % n
    return V, np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1).reshape(-1, 4)


def arc(c, r, a, b, n=7):
    return [(c[0] + r * math.cos(q), c[1] + r * math.sin(q)) for q in np.radians(np.linspace(a, b, n))]


def mug():
    """The mug as a potter would leave it, round +z from its own middle, its handle toward +y, the size exp_mug.py
    fitted his hand to: (points, quads, material of each: 0 glaze, 1 the bare foot, 2 coffee)."""
    M = X.MUG; r, lo, hi = M.RAD, M.LOW, M.HIGH; w = 0.022
    foot = [(0.0, -lo + 0.014), (r - 0.062, -lo + 0.014)] + arc((r - 0.054, -lo + 0.008), 0.008, 180, 270, 4)[1:] + [(r - 0.036, -lo)]
    wall = arc((r - 0.034, -lo + 0.012), 0.012, 270, 330, 4) + arc((r - 0.045, -lo + 0.055), 0.045, -45, 0, 8)[1:] + [(r, z) for z in np.linspace(-lo + 0.10, hi - 0.02, 8)]
    lip = arc((r - w / 2, hi - w / 2), w / 2, 0, 180, 13)
    inner = [(r - w, z) for z in (hi - 0.05, hi - 0.072)]
    coffee = [(r - w - 0.004, hi - 0.074), (0.0, hi - 0.074)]
    parts = []
    for prof, m in ((foot, 1), (foot[-1:] + wall + lip + inner, 0), (inner[-1:] + coffee, 2)):
        V, Q = lathe(prof); parts.append((V, Q, np.full(len(Q), m)))
    # the handle: a D, a little thicker where it grows out of the wall
    h = M.D; p = h.path; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); u = np.linspace(0, s[-1], 72)
    p = np.stack([np.interp(u, s, p[:, k]) for k in range(3)], 1)
    for _ in range(2):                                  # (its corners were drawn with few points)
        p[1:-1] = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
    c = np.stack([np.zeros(len(p)), (p[:, 0] - h.axis) * M.G.SC, -p[:, 1] * M.G.SC], 1)
    tan = np.gradient(c, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    e1 = np.broadcast_to([1.0, 0, 0], tan.shape); e2 = np.cross(tan, e1)
    out = np.hypot(c[:, 0], c[:, 1]) - r                # how far out of the wall
    rad = M.BAR * M.G.SC * (1 + 0.42 * np.exp(-np.maximum(out, 0) / 0.013))
    n = 32; a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = c[:, None] + rad[:, None, None] * (np.cos(a)[None, :, None] * e1[:, None] + np.sin(a)[None, :, None] * e2[:, None])
    i, j = np.meshgrid(np.arange(len(c) - 1), np.arange(n), indexing='ij'); k = (j + 1) % n
    Q = np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1).reshape(-1, 4); parts.append((V.reshape(-1, 3), Q, np.zeros(len(Q), int)))
    at = np.cumsum([0] + [len(q[0]) for q in parts])
    V = np.vstack([q[0] for q in parts]); Q = np.vstack([q[1] + o for q, o in zip(parts, at)])
    return V, Q, np.concatenate([q[2] for q in parts])


def lit():
    """The whole lit frames, their colours times their alpha, by name."""
    out = {}
    for d, names in WHOLE_LIT.items():
        for i, n in enumerate(names):
            a = np.asarray(Image.open(f'{LIT}/{d}_hero/f_{i + 1:04d}.png').convert('RGBA')).astype(np.float32); assert a.shape == (H, W, 4)
            a = a * (a[..., 3:] >= SEEN); a[:2] = a[-2:] = 0; a[:, :2] = a[:, -2:] = 0      # (the denoiser leaves a faint line along the picture's edge)
            a[..., :3] *= a[..., 3:] / 255; out[n] = a
    return out


def windows(M, empty):
    """Each part's share of every pixel (the rest is the body's), from how much it changes there (levels); `empty`: air, whatever he does."""
    raw = {p: np.maximum(M[p] - SEEN, 0) for p in PARTS}; own = {}
    for p in PARTS:
        n = 2 * round(ROOM[p] * PX) + 1; other = np.maximum.reduce([raw[q] for q in PARTS if q != p])
        own[p] = np.maximum(raw[p], np.where(other < 3, grey_dilation(raw[p], (n, n)), 0))
    air = empty & (distance_transform_edt(raw['head'] < 20) < AIR * PX); own['head'] = np.where(air, np.maximum(own['head'], 40), own['head'])
    for p, v in own.items():                            # (a glint on his shoe is no part of his head)
        l, n = label(v > 0.5); own[p] = np.where(l == 1 + np.argmax([(l == i).sum() for i in range(1, n + 1)]), v, 0)
    s = np.clip(gaussian_filter((sum(own.values()) > 0.5).astype(np.float32), 4) / 0.95, 0, 1)      # running out softly, in the room round what changes
    own = {p: gaussian_filter(v, 1.2) for p, v in own.items()}; s = s * (sum(own.values()) > 1e-3); tot = sum(own.values())
    return {p: (s * v / np.maximum(tot, 1e-6)).astype(np.float32) for p, v in own.items()}


def main():
    src = sys.argv[1]
    S, J = pickle.load(open(src + '/states.pkl', 'rb')); meta = json.load(open(src + '/meta.json')); out_dir = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else HERE
    S['lev'] = {i: v for i, v in S['lev'].items() if i <= TOP}; meta['lev'] = meta['lev'][:TOP + 1]; meta['sets']['lev'] = TOP + 1
    middle = f"look_{meta['nodes']['mid']:02d}"; still = {f"lev_{int(np.argmin(np.abs(np.array(meta['lev'])))):02d}", f"foot_{meta['foot']:02d}"}

    def read(n):
        """A clay frame, its colours times its alpha."""
        a = np.asarray(Image.open(f'{src}/{n}.png')).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; return a
    big = lambda m: np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((W, H), Image.BILINEAR)) > 60
    size = lambda m: np.asarray(Image.fromarray(m.astype(np.float32)).resize((W, H), Image.BILINEAR))
    mid = read(middle); names = [f'{n}_{i:02d}' for n, s in S.items() for i in s]; L = lit(); rest = L[middle]
    with ThreadPoolExecutor(4) as ex:
        M = {p: size(np.maximum.reduce(list(ex.map(lambda n: np.abs(read(n) - mid).max(2), [n for n in names if part(n) == p])))) for p in PARTS}
        solid = np.maximum.reduce(list(ex.map(lambda n: read(n)[..., 3], [n for n in names if part(n) in PARTS])))
    clay_head = grey_dilation(M['head'], (9, 9)) > 20
    for p in PARTS:
        q = np.maximum.reduce([np.abs(L[n] - rest).max(2) for n in L if part(n) == p and n in names])
        M[p] = np.maximum(M[p], q if p == 'head' else np.where(clay_head & (M[p] < SEEN), 0, q))      # (strands of his hair differ a little in any two frames)
    w = windows(M, size(solid) < 2); D = {p: M[p] > SEEN for p in PARTS}
    for i, a in enumerate(PARTS):
        for b in PARTS[i + 1:]:
            print(f'{a} and {b}: {int((D[a] & D[b]).sum())} pixels change with both, {int(((w[a] > 0) & (w[b] > 0)).sum())} shared')
    np.savez_compressed(os.path.join(out_dir, 'exp_windows.npz'), **{p: np.round(v * 65535).astype(np.uint16) for p, v in w.items()})

    def bounds(m, l=2, t=2, r=2, b=2):
        y, x = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
        x0, y0, x1, y1 = max(0, int(x[0]) - l), max(0, int(y[0]) - t), min(W, int(x[-1]) + 1 + r), min(H, int(y[-1]) + 1 + b)
        return [x0, y0, x1 - x0, y1 - y0]
    U = lambda *q: [round(v * PX) for v in q]
    BOXES = {p: bounds(w[p] > 0, 3, 3, 3, 3) for p in PARTS}; above = w['foot'] < 0.999; hair = rest[..., 3] > 8
    st = lambda q: dict(rot={k: R(v) for k, v in q['rot'].items()}, loc={k: R(v) for k, v in q['loc'].items()}, gaze_at=R(q['gaze_at']), face={k: round(float(v), 4) for k, v in q['face'].items()}, blink=round(q['blink'], 4))

    def one(q):
        n, i, s, twin = q; nm = f'{n}_{i:02d}'; a = read(nm); p = part(nm)
        if nm == middle:
            b = [0, 0, W, H]
        elif p == 'whole':                              # (real hair stands out further than clay's)
            b = bounds((big(a[..., 3] > 0) | hair) & above, *U(0.16, 0.10, 0.20, 0.0))
        else:
            b = BOXES[p]
        out = [] if nm in still else [dict(name=nm, **st(s), box=b)]
        if twin:
            out.append(dict(name=nm + 'b', of=nm, blink=1.0, box=bounds(big(np.abs(read(nm + 'b') - a).max(2) > SEEN), *U(0.10, 0.08, 0.10, 0.08))))
        return out
    with ThreadPoolExecutor(4) as ex:
        F = [f for o in ex.map(one, [(n, i, s, t) for n, q in S.items() for i, (s, t) in q.items()]) for f in o]
    # as they are rendered: him at rest, then whole moves, so that a long run can be judged early; the arm, the feet, the heads, the blinks
    order = dict(whole=1, arm=2, foot=3, head=4, lids=5); F.sort(key=lambda f: 0 if f['name'] == middle else order[part(f['name'])])
    v, q, m = mug(); v = X.MUG.in_rest((v, np.zeros_like(v), None, None))[0]
    json.dump(dict(px=PX, box=BOX, frame=[W, H], dist=DIST, line=float(X.ZS), middle=middle, still=sorted(still), meta=meta, hand=X.MUG.TABLE,
                   mug=dict(v=[R(x) for x in v], q=q.tolist(), m=m.tolist()), frames=F), open(os.path.join(out_dir, 'exp_scene.json'), 'w'), separators=(',', ':'))
    for k in ('whole', *PARTS, 'lids'):
        a = [f['box'][2] * f['box'][3] for f in F if part(f['name']) == k and f['name'] != middle]; print(f'{k}: {len(a)} frames, {np.mean(a) / 1000:.0f} thousand pixels each', BOXES.get(k, ''))
    print(len(F), 'frames; the mug', len(v), 'points,', os.path.getsize(os.path.join(out_dir, 'exp_scene.json')) // 1024, 'kB')
    # what is lost of the lit frames, put together as the page does it
    for n, a in L.items():
        p = part(n); ok = n.rstrip('b') in names
        if p in PARTS and ok:
            e = np.abs((rest + (a - rest) * w[p][..., None]) - a).max(2)
        elif p == 'whole':
            b = [f for f in F if f['name'] == n][0]['box']; e = np.abs(a - rest).max(2) * np.where(above, 1, 1 - w['foot']); e[b[1]:b[1] + b[3], b[0]:b[0] + b[2]] = 0
        else:
            continue
        e = np.where(clay_head & (p != 'head'), 0, e) if p != 'whole' else e
        y, x = np.unravel_index(e.argmax(), e.shape); print(f'  {n}: at most {e.max():.0f} levels lost, at {x}, {y}; {int((e > 6).sum())} pixels over 6, {int((e > 20).sum())} over 20')
    Image.fromarray((np.dstack([w[p] for p in PARTS]) * 170 + 0.33 * rest[..., :3]).clip(0, 255).astype(np.uint8)).save(src + '/../windows.png')


if __name__ == '__main__':
    main()
