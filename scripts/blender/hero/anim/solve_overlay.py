"""Key poses for the case study (the project overlay): the big jar at the top of
a project's page is the shelf's jar, seen by the same camera, only nearer. He
stands just to the left of it, a curator beside his exhibit:

  beside    at ease, hands behind his back, his weight on one foot
  present   the first case study of a visit: he opens a palm toward the piece
  take      'Lift the glass': the knob in his near hand, the other on the glass
  held      the glass off, held in front of him like a cloche while you look
  thisway   at the end of the page, by 'Next project': an open hand, 'this way'

His pictures are taken from the page's own camera on the jar (20 degrees down,
1.92 m of frame at its middle), so that his hands land on the live glass, which
the page moves along his hands' path (DOME). x to screen right, -y toward you,
the floor at ZS; he stands at x = 0, the jar's middle at AT.

usage: python solve_overlay.py <out.json> [name,name]                (OPENBLAS_NUM_THREADS=1)
       python solve_overlay.py --draw <keys.json> <page.png> <out.jpg> [canvas x,y,size]"""
import os, sys, json, math, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shelf_rig as X  # noqa: E402
import solve_shelf as SS  # noqa: E402  (its faces, feet and starting pose)
from shelf_rig import B, ZS, K  # noqa: E402
from eye_aim import gaze_point  # noqa: E402

AT = np.array([0.70 * K, 0.10 * K])                     # the jar's middle: 0.70 m to his left, 0.10 m behind him
BH, DOME, WALL, KNOB = X.BASE_H, X.DOME, X.WALL, X.KNOB
plant = SS.plant


def dome_m(dx=0.0, dy=0.0, dz=0.0, back=0.0):
    """Where the glass is (metres of the jar): moved, or swung open `back` degrees on a hinge at the back of
    its rim, its front rising and its top going away from you."""
    b = math.radians(back); c, s = math.cos(b), math.sin(b)
    R = np.array([[1, 0, 0], [0, c, s], [0, -s, c]]); o = np.array([0, DOME, BH])
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = o + [dx, dy, dz] - R @ o
    return M


SEATED = dome_m()
STATE = dict(M=SEATED, jar=True)


def _box(a, b):
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0)


def base_sdf(q):
    return _box(np.hypot(q[:, 0], q[:, 1]) - X.BASE, np.abs(q[:, 2] - 0.5 * BH) - 0.5 * BH)


def dome_sdf(q):
    """The glass as a solid: its straight part from the rim up, the dome over it, the knob."""
    r, h = np.hypot(q[:, 0], q[:, 1]), q[:, 2] - BH
    d = np.where(h < WALL, np.maximum(r - DOME, -h), np.hypot(r, h - WALL) - DOME)
    return np.minimum(d, np.linalg.norm(q - [0, 0, KNOB[1]], axis=1) - KNOB[0])


def gap(P, th=0.0, comma=True):
    """World points' distance to the jar: its base where it stands, its glass wherever it is."""
    P = np.atleast_2d(np.asarray(P, float))
    if not STATE['jar']:
        return np.full(len(P), 9.0)
    q = (P - [AT[0], AT[1], ZS]) / K
    Mi = np.linalg.inv(STATE['M']); qd = q @ Mi[:3, :3].T + Mi[:3, 3]
    return (K * np.minimum(base_sdf(q), dome_sdf(qd)) - STATE.get('margin', 0.0)) * STATE.get('firm', 1.0)


X.jar_gap = gap
B.word_gap = gap


def world(M, p, n=None):
    """A point of the glass (its own metres) in his units, and a way out of it."""
    w = np.array([AT[0], AT[1], ZS]) + K * (M[:3, :3] @ p + M[:3, 3])
    return (w, None) if n is None else (w, M[:3, :3] @ n)


def spot(M, where, h=0.0):
    """'knob': on top of the knob; 'rim', az: under the rim; az: on the glass, h metres over the rim.
    az: degrees round from the side that faces him, toward you."""
    if where == 'knob':
        return world(M, np.array([0, 0, KNOB[1] + KNOB[0]]), np.array([0, 0, 1.0]))
    a = math.radians(where[1] if isinstance(where, tuple) else where); n = np.array([-math.cos(a), -math.sin(a), 0.0])
    if isinstance(where, tuple) and where[0] == 'lip':     # ('lip', az): the rim's edge from outside, n out of the glass
        return world(M, np.array([0, 0, BH + 0.02]) + DOME * n, n)
    if isinstance(where, tuple):                        # ('rim', az)
        return world(M, np.array([0, 0, BH]) + DOME * n, np.array([0, 0, -1.0]))
    c = np.array([0, 0, BH + min(h, WALL)])
    if h > WALL:
        e = math.asin(min(1.0, (h - WALL) / DOME)); n = n * math.cos(e) + np.array([0, 0, math.sin(e)])
    return world(M, c + DOME * n, n)


# --------------------------------------------------------------------- poses
BASE, WARM, BACK = SS.BASE, SS.WARM, SS.BACK
EASY = SS.EASY
STEP = dict(L=plant(0.58, -0.80, 36), R=plant(-0.30, -0.38, -10))      # one step in toward the jar, with his left foot
FROM = [{'twist.L': t, 'ua_z.L': z} for t in (110.0, -110.0, 0.0) for z in (0.0, 30.0)]
BESIDE = dict(BASE, name='beside', feet=dict(L=plant(0.46, -0.46, 26), R=plant(-0.30, -0.38, -10)), pelvis=(-0.08, 0.04, 1.455), hips_az=10, chest_az=4, torso=(2, 0), shoulders=-0.04,
              w=0.26, head=(-4, 6, -4), eyes='cam', face=WARM, bias=EASY('L', -20.0))
K_ = [
    BESIDE,
    # the piece: his near hand opens toward it, palm up, the other at his back; he looks at you
    dict(BESIDE, name='present', feet=dict(L=plant(0.50, -0.40, 30), R=plant(-0.30, -0.40, -6)), pelvis=(-0.02, 0.04, 1.455), hips_az=14, chest_az=18, torso=(3, 2), w=0.40,
         behind=BACK['R'], hand_L='open', hands=dict(L=('at', (0.85, -0.85, ZS + 2.45), (0.15, -0.35, 0.92), (0.88, -0.40, 0.05), 10.0)), head=(-2, 4, -4)),
    # 'Lift the glass' (the glass on a hinge at the back of its rim, with a touch latch): he steps in and presses its side;
    # it comes up on its own, softly; he meets its front edge as it does and takes it the rest of the way; lets go, and there it is
    dict(BASE, name='press', feet=STEP, pelvis=(0.10, -0.50, 1.44), hips_az=30, chest_az=38, torso=(1, 3), shoulders=0.02, w=0.55,
         head=(24, -4, -3), eyes=(2, -8), face=SS.KEEN, behind=BACK['R'], hand_L='open', bias=dict(SS.LONG, **{'shin.L.x': (-16.0, 2.0), 'shin.R.x': (-18.0, 2.0)}),
         touch=dict(L=('open', 20.0, 0.65, None, (0.10, 0.25, 0.96), 12.0))),
    dict(BASE, name='catch', dome=dict(back=32.0), feet=STEP, pelvis=(0.12, -0.50, 1.31), hips_az=32, chest_az=40, torso=(6, 5), shoulders=0.02, w=0.55, **{'from': FROM},
         head=(22, 2, -3), eyes=(0, -18), face=SS.KEEN, behind=BACK['R'], hand_L='grip', bias=dict(SS.LONG, **{'shin.L.x': (-36.0, 2.0), 'shin.R.x': (-32.0, 2.0)}),
         touch=dict(L=('grip', ('rim', 30.0), 0.0, None, None, 30.0))),
    dict(BASE, name='open', dome=dict(back=55.0), feet=STEP, pelvis=(0.12, -0.42, 1.45), hips_az=34, chest_az=46, torso=(-2, 2), shoulders=0.0, w=0.5, **{'from': FROM},
         head=(16, 4, -3), eyes=(6, -6), face=SS.SEEN, behind=BACK['R'], hand_L='grip', bias=dict(SS.LONG, **{'shin.L.x': (-16.0, 2.0), 'shin.R.x': (-18.0, 2.0)}),
         touch=dict(L=('grip', ('rim', 30.0), 0.0, None, None, 30.0))),
    dict(BASE, name='reveal', dome=dict(back=55.0), feet=STEP, pelvis=(0.06, -0.46, 1.455), hips_az=24, chest_az=26, torso=(1, 2), shoulders=0.0, w=0.45,
         head=(-2, 4, -4), eyes='cam', face=WARM, behind=BACK['R'], hand_L='open', bias=EASY('L', -18.0), **{'from': FROM},
         hands=dict(L=('at', (0.95, -0.90, ZS + 2.40), (0.15, -0.35, 0.92), (0.88, -0.40, 0.05), 10.0))),
    # by 'Next project': his near hand open toward it, low, 'this way'
    dict(BESIDE, name='thisway', jar=False, feet=dict(L=plant(0.50, -0.40, 30), R=plant(-0.30, -0.40, -6)), pelvis=(-0.02, 0.04, 1.455), hips_az=12, chest_az=16, torso=(4, 3), w=0.40,
         behind=BACK['R'], hand_L='open', hands=dict(L=('at', (1.45, -0.45, ZS + 2.85), (0.10, -0.45, 0.89), (0.92, -0.30, 0.0), 10.0)), head=(-4, 2, -5)),
]
KEYS = {k['name']: k for k in K_}
_D = X.FRAME / 2 / math.tan(math.radians(X.FOV / 2)) * K; _p = math.radians(X.PITCH)
CAM = [float(AT[0]), float(AT[1] - _D * math.cos(_p)), float(ZS + X.MID * K + _D * math.sin(_p))]
SS.CAM = CAM


def setup(k):
    STATE['jar'] = k.get('jar', True); STATE['M'] = dome_m(**k['dome']) if 'dome' in k else SEATED


def one(nm):
    k = dict(KEYS[nm]); t = time.time(); setup(k); T = {}
    for o, (kind, where, h, palm, fing, w) in k.get('touch', {}).items():
        p, n = spot(STATE['M'], where, h)
        if palm is None:                                 # the palm against the glass
            palm = -n
        if fing is None:                                 # the fingers in under the rim, toward the glass's middle
            c = world(STATE['M'], np.array([0, 0, BH]))[0]; fing = (c - p) / np.linalg.norm(c - p) - 0.3 * n
        T[o] = (kind, p, n, tuple(palm), tuple(fing), w)
    k['touch'] = T
    q = None
    for more in k.get('from', [{}]):                    # (a forearm can be turned either way round)
        v = SS.start(k)
        for n_, x in more.items():
            v[B.IDX[n_]] = x
        r = X.solve(k, v, n=int(os.environ.get('N', 30)), tries=int(os.environ.get('TRIES', 0))); q = r if q is None or r.cost < q.cost else q
    rot, loc = X.unpack(q.x)
    rot = {b: tuple(float(c) for c in e) for b, e in rot.items()}; loc = {b: tuple(float(c) for c in e) for b, e in loc.items()}
    g = CAM if isinstance(k['eyes'], str) else gaze_point(rot, loc, *k['eyes'])
    st = dict(name=nm, rot=rot, loc=loc, gaze_at=[float(c) for c in g], blink=k['blink'], face=k['face'], hand_R=k['hand_R'], hand_L=k['hand_L'],
              dome=STATE['M'].tolist() if STATE['jar'] else None, glass=k.get('dome', {}), v=[float(c) for c in q.x])
    return st, f"{nm:8s} cost {q.cost:.2f} {time.time() - t:.0f}s {X.report(q.x, k)}"


# ------------------------------------------------------------------- drawing
def page_for(st, pics):
    g = st.get('glass') or {}
    if set(g) <= {'back'}:
        return pics.get(f"b{round(g.get('back', 0))}"), False
    return pics['off'], True


def draw(keys, page, out, box=(807, 203, 505)):
    """Each pose on the page as it is: the jar's camera on the page's own canvas box; the glass, where a pose
    moves it, drawn as rings."""
    from PIL import Image, ImageDraw
    from cpu_view import Figure, Camera
    pics = {os.path.splitext(f)[0]: os.path.join(page, f) for f in os.listdir(page)} if os.path.isdir(page) else {'b0': page, 'off': page}
    bg = Image.open(pics['b0']).convert('RGBA'); W, H = bg.size; x0, y0, size = box
    dist = X.FRAME / 2 / math.tan(math.radians(X.FOV / 2)) * K; lens = 18.0 / math.tan(math.radians(X.FOV / 2))
    ss = 2; cam = Camera((AT[0], AT[1], ZS + X.MID * K), dist, 0.0, X.PITCH, lens, x0 * ss, y0 * ss, size * ss, W * ss, H * ss); fig = Figure(); ims = []
    for st in keys:
        rgb, z, him = fig.draw(cam, st); a = him.astype(float); c = np.where(him[..., None], rgb ** (1 / 1.6), 0.0)
        f = lambda q: q[:H * ss, :W * ss].reshape(H, ss, W, ss, -1).mean((1, 3)); a, c = f(a), f(c); c = c / np.maximum(a, 1e-6)
        pg, rings = page_for(st, pics); im = Image.open(pg).convert('RGBA'); im.alpha_composite(Image.fromarray((np.clip(np.dstack([c, a]), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')); d = ImageDraw.Draw(im)
        if rings and st.get('dome'):
            M = np.array(st['dome']); t = np.linspace(0, 2 * math.pi, 73)
            for r, h in [(DOME, BH), (DOME, BH + WALL)] + [(DOME * math.cos(e), BH + WALL + DOME * math.sin(e)) for e in (0.5, 1.0, 1.35)]:
                P = np.stack([r * np.cos(t), r * np.sin(t), np.full(73, h)], 1) @ M[:3, :3].T + M[:3, 3]
                x, y, _ = cam.project(np.array([AT[0], AT[1], ZS]) + K * P); d.line(list(zip(x / ss, y / ss)), fill=(255, 210, 120, 255), width=2)
        from PIL import ImageFont; d.text((x0 - 400, y0 - 120), st['name'], fill=(255, 230, 120, 255), font=ImageFont.load_default(size=30)); ims.append(im.convert('RGB').crop((max(0, x0 - 420), max(0, y0 - 190), min(W, x0 + size + 60), min(H, y0 + size + 60))))
    w, h = ims[0].size; n = min(len(ims), int(os.environ.get('COLS', 3))); sh = Image.new('RGB', (n * w, -(-len(ims) // n) * h))
    for i, im in enumerate(ims):
        sh.paste(im, (i % n * w, i // n * h))
    sh.save(out, quality=90); print(sh.size)


def draw_next(keys, page, out, at=(1110, 514), pxu=37.0, card=None):
    """'thisway' at the end of the page: he stands in the Next project card's empty right end, on its bottom
    edge, beside the arrow, his open hand toward it."""
    from PIL import Image
    from cpu_view import Figure, Camera
    bg = Image.open(page).convert('RGBA'); W, H = bg.size; ss = 2; dist = 17.0; lens = 18.0 / math.tan(math.radians(X.FOV / 2))
    size = 2 * dist * math.tan(math.radians(X.FOV / 2)) * pxu * ss
    cam = Camera((0.0, 0.0, ZS), dist, 0.0, 8.0, lens, at[0] * ss - size / 2, at[1] * ss - size / 2, size, W * ss, H * ss)
    st = [k for k in keys if k['name'] == 'thisway'][0]; rgb, z, him = Figure().draw(cam, st); a = him.astype(float); c = np.where(him[..., None], rgb ** (1 / 1.6), 0.0)
    f = lambda q: q[:H * ss, :W * ss].reshape(H, ss, W, ss, -1).mean((1, 3)); a, c = f(a), f(c); c = c / np.maximum(a, 1e-6)
    im = bg.copy(); im.alpha_composite(Image.fromarray((np.clip(np.dstack([c, a]), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA'))
    im.convert('RGB').crop((80, 120, 1360, 560)).save(out, quality=90)


if __name__ == '__main__':
    if sys.argv[1] == '--next':
        draw_next(json.load(open(sys.argv[2]))['keys'], sys.argv[3], sys.argv[4]); sys.exit()
    if sys.argv[1] == '--draw':
        ks = json.load(open(sys.argv[2]))['keys']; box = tuple(int(v) for v in sys.argv[5].split(',')) if len(sys.argv) > 5 else (807, 203, 505)
        draw(ks, sys.argv[3], sys.argv[4], box); sys.exit()
    from concurrent.futures import ProcessPoolExecutor
    out = sys.argv[1]; names = sys.argv[2].split(',') if len(sys.argv) > 2 else list(KEYS)
    done = {k['name']: k for k in json.load(open(out))['keys']} if os.path.exists(out) else {}
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 5))) as ex:
        for st, rep in ex.map(one, names):
            done[st['name']] = st; print(rep, flush=True)
    json.dump(dict(keys=[done[n] for n in KEYS if n in done]), open(out, 'w'))
