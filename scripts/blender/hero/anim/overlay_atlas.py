"""The case study's 'Lift the glass', as frames (solve_overlay.py's keys -> the shelf's way of moving, shelf_atlas.py).

The glass turns on a hinge at the back of its rim and is held shut by a touch latch. He opens it:

  beside -> press     his eyes, his head, his weight, one step in, his hand from behind his back to the glass's side
  press               a light press: the latch lets go
  press -> catch      the glass comes up on its own, softly; his hand goes down round it and meets its front edge
  catch -> open       he takes it the rest of the way, rising with it; it comes to rest on its stop
  open -> reveal      he lets go; his hand opens toward what is inside; his eyes come to you
  reveal              a beat
  reveal -> beside    back to his place, his hand behind his back

and shuts it again (close): beside -> open (his hand under its edge), open -> catch (down, slowly at first: he takes its weight),
catch -> press (he lets it settle the last of the way under his palm), press (the latch), press -> beside.

Every frame knows the glass's angle (`theta`, degrees on its hinge), which the page will play on its own glass. Where his hand
holds the glass it is held to it in every frame, and wherever it is near, it is kept out of it, the glass where it is that frame.

usage: python overlay_atlas.py <keys.json> <out.pkl>                      (solve: OPENBLAS_NUM_THREADS=1)
       python overlay_atlas.py --draw <out.pkl> <glass pictures dir> <frames dir> [first step]   (clay, on the page's own glass)"""
import os, sys, json, math, pickle, time
import numpy as np
from scipy.interpolate import PchipInterpolator
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import solve_overlay as O  # noqa: E402  (first: the jar is the case study's)
import shelf_atlas as SA  # noqa: E402
import shelf_walk as G  # noqa: E402
from shelf_rig import B, W, ZS, K, pose, unpack  # noqa: E402

ease = SA.ease
L_ARM = G.ARMS['L']
AT3 = np.array([O.AT[0], O.AT[1], ZS])


def keys(path):
    Z = {k['name']: k for k in json.load(open(path))['keys']}; out = {}
    for n, z in Z.items():
        spec = O.KEYS[n]; cam = isinstance(spec['eyes'], str)
        out[n] = SA.Key(z['v'], spec['face'], (0.0, 0.0) if cam else spec['eyes'], float(cam), SA.LID, dict(L=spec['hand_L'], R=spec['hand_R']))
    return out


def glass_at(theta):
    O.STATE['jar'] = True; O.STATE['M'] = O.dome_m(back=float(theta))


def local(H, theta):
    """World points into the glass's own frame (metres of the jar), the glass at theta."""
    M = O.dome_m(back=theta); Mi = np.linalg.inv(M); q = (np.asarray(H) - AT3) / K; return q @ Mi[:3, :3].T + Mi[:3, 3]


def attach(q, theta):
    M = O.dome_m(back=theta); return AT3 + K * (q @ M[:3, :3].T + M[:3, 3])


def evened(V, s, kinds, goals, theta, every=2, near=0.02, spread=(1.5, 1.1, 0.8)):
    """shelf_atlas.evened, with the glass where it is in each frame."""
    from scipy.interpolate import CubicSpline
    ix = G.ARMS[s]; n = len(V) - 1; m = max(4, round(n / every)); at = [int(round(i * n / m)) for i in range(m + 1)]; ref = np.array([v[ix] for v in V]); d = np.zeros((m + 1, 9)); lo, hi = B.LO[ix] + 1e-3, B.HI[ix] - 1e-3

    def even(d, w):
        k = np.exp(-0.5 * (np.arange(-4, 5) / w) ** 2); k /= k.sum()
        x = np.concatenate([np.zeros((4, 9)) + d[0], d, np.zeros((4, 9)) + d[-1]]); out = np.array([np.convolve(x[:, j], k, 'valid') for j in range(9)]).T
        e = np.array([ease(min(i, m - i) / 3.0) for i in range(m + 1)])[:, None]; return d[0] * (1 - e) + out * e if goals is None else out
    for w in (*spread, None):
        for i, f in enumerate(at):
            if goals is None and i in (0, m):
                continue
            glass_at(theta[f]); v = V[f].copy(); v[ix] = np.clip(ref[f] + d[i], lo, hi)
            d[i] = SA.arm(v, s, None if goals is None else goals[f], near=near, kind=kinds[f], n=12 if w == spread[0] else 8, tol=1e-4)[0][ix] - ref[f]
        if w:
            d = even(d, w)
    way = CubicSpline(at, d, bc_type='clamped' if goals is None else 'not-a-knot')(np.arange(n + 1)); out, off = [], 0.0
    for f in range(n + 1):
        v = V[f].copy(); v[ix] = np.clip(ref[f] + way[f], lo, hi)
        if goals is not None:
            glass_at(theta[f]); v, o = SA.arm(v, s, goals[f], near=0.03, kind=kinds[f], n=12, tol=1e-6); off = max(off, o)
        out.append(v[ix])
    return np.array(out), off


def hand(k):
    return W.hand_pts(pose(*unpack(k.v)), 'L')


def phase(a, b, n, theta, mode='free', push=None, **kw):
    """Frames 0..n from key a to key b, the glass at theta[f]. mode: 'free' (his left hand clear of the glass), 'held' (on the
    glass, carried with it, its grip going over from a's to b's), 'still' (where it is, pressed in by push(f) along the glass)."""
    O.STATE['jar'] = False
    q, off = SA.into(a, b, n, **kw) if n else ({}, 0.0)
    fr = [a.copy()] + [q[f] for f in range(1, n + 1)]; V = [k.v for k in fr]; kinds = [k.hand['L'] for k in fr]
    goals = None
    if mode == 'held':
        qa, qb = local(hand(a), theta[0]), local(hand(b), theta[-1]); goals = [attach(qa + (qb - qa) * ease(f / n), theta[f]) for f in range(n + 1)]
    elif mode == 'still':
        H = hand(a); goals = [H + push(f) for f in range(n + 1)]
    elif mode == 'guided':
        D = steer(fr, theta, margin=0.11); goals = [hand(k) + D[f] for f, k in enumerate(fr)]
    if mode in ('still', 'guided'):
        O.STATE['jar'] = False; A = []
        for f in range(n + 1):
            A.append(SA.arm(V[f].copy(), 'L', goals[f], near=0.03, kind=kinds[f], n=30 if mode == 'guided' else 12, tol=1e-8 if mode == 'guided' else 1e-6)[0][L_ARM])
        A, off2 = np.array(A), 0.0
        if mode == 'guided':                                # (where his hip and the glass leave the hand little room the solves differ frame to frame: evened)
            from scipy.ndimage import gaussian_filter1d
            A = A + (gaussian_filter1d(A, 1.5, axis=0, mode='nearest') - A) * np.array([ease(min(f, n - f) / 3.0) for f in range(n + 1)])[:, None]
    else:
        O.STATE['margin'] = 0.0 if goals is not None else 0.03; O.STATE['firm'] = 1.0 if goals is not None else 3.0      # (a free hand is kept a little further off, so that its path between the frames solved stays clear)
        A, off2 = evened(V, 'L', kinds, goals, theta, every=3 if goals is not None else 2, near=0.008 if goals is not None else 0.02); O.STATE['margin'] = 0.0; O.STATE['firm'] = 1.0
    for f in range(1, n + 1):
        fr[f].v = fr[f].v.copy(); fr[f].v[L_ARM] = A[f]
    return fr, [float(t) for t in theta], (off, off2)


def steer(fr, theta, margin=0.05, its=5):
    """For each frame, the way the whole hand has to slide (along the glass's normal) to be clear of it by `margin`; the slides
    are widened over the frames next to them and evened, so the hand's path bends away from the glass smoothly."""
    from scipy.ndimage import gaussian_filter1d
    sk = O.X.skin(); n = len(fr) - 1; D = np.zeros((n + 1, 3)); S = []
    for k in fr:
        S.append(sk.hand[W.shape(k.hand['L']), 'L'].at(pose(*unpack(k.v))))

    def worst(f, d):
        glass_at(theta[f]); g = O.gap(S[f] + d); i = int(np.argmin(g)); return float(g[i]), S[f][i] + d
    for _ in range(its):
        for f in range(n + 1):
            g, p = worst(f, D[f])
            if g < margin:
                e = 1e-3; gr = np.array([(O.gap((p + e * u)[None])[0] - O.gap((p - e * u)[None])[0]) / (2 * e) for u in np.eye(3)])
                D[f] += (margin - g) * gr / max(np.linalg.norm(gr), 1e-9)
    m = np.linalg.norm(D, axis=1); W_ = D.copy()
    for f in range(n + 1):                                  # widen: each frame takes the largest slide within 3 frames of it
        j = max(range(max(0, f - 3), min(n, f + 3) + 1), key=lambda i: m[i]); W_[f] = D[j]
    out = gaussian_filter1d(W_, 2.2, axis=0, mode='nearest'); out *= np.array([ease(min(f, n - f) / 4.0) for f in range(n + 1)])[:, None]
    for f in range(n + 1):                                  # (evening loses a little at the peaks: made up, frame by frame, without jolts)
        g, _ = worst(f, out[f])
        if g < 0.0:
            out[f] *= 1.0 + (0.0 - g) / max(np.linalg.norm(out[f]), 1e-6)
    O.STATE['jar'] = False; return out


def curve(n, knots):
    """The glass's angle in each of n+1 frames, through (frame, degrees) knots: evenly, never past a knot."""
    p = PchipInterpolator(*zip(*knots)); return [float(p(f)) for f in range(n + 1)]


def bump(n, a, b, depth):
    return lambda f: depth * math.sin(math.pi * min(1.0, max(0.0, (f - a) / (b - a)))) ** 2


PUSH_N = O.spot(O.SEATED, 20.0, 0.65)[1]                # the way out of the glass where he presses it


def off_glass(k, out=0.32):
    """k with his hand a little way out from where it lies on the glass, along the glass's normal there: where a hand comes to
    before it is laid on, and goes to when it is lifted off (so neither way can cut through the glass)."""
    k = k.copy(); k.v = k.v.copy(); O.STATE['jar'] = False; nrm = PUSH_N / np.linalg.norm(PUSH_N)
    k.v = SA.arm(k.v, 'L', hand(k) + out * nrm, near=0.03, kind=k.hand['L'], n=24, tol=1e-7)[0]; return k


def opened(Kk):
    """The whole of it: [(key, theta)] for each frame, and the notes."""
    out, notes = [], {}

    def add(name, fr, th, off):
        notes[name] = dict(start=len(out), n=len(fr) - 1, off=[round(float(x), 1) for x in off]); out.extend(zip(fr[1:] if out else fr, th[1:] if out else th))
    # --- open
    near_ = off_glass(Kk['press']); onto = lambda n: (lambda f: (hand(Kk['press']) - hand(near_)) * ease(f / n)); off = lambda n: (lambda f: (hand(near_) - hand(Kk['press'])) * ease(f / n))
    fr, th, o = phase(Kk['beside'], near_, 24, [0.0] * 25, 'guided', order='LR', via=dict(L={'ua_x.L': 25.0, 'fa_x.L': 20.0}), hold=['L']); add('to press', fr, th, o)
    fr, th, o = phase(near_, Kk['press'], 9, [0.0] * 10, 'still', push=onto(9)); add('onto the glass', fr, th, o)
    fr, th, o = phase(Kk['press'], Kk['press'], 8, [0.0] * 9, 'still', push=lambda f: -PUSH_N * bump(8, 1, 7, 0.022)(f)); add('press', fr, th, o)
    up = curve(46, [(0, 0.0), (3, 0.8), (16, 32.0), (36, 56.0), (42, 54.7), (46, 55.0)])
    fr, th, o = phase(Kk['press'], Kk['catch'], 16, up[:17], 'free', order='LR', via=dict(L={'fa_x.L': 24.0}), hold=['L'], arms=(0.0, 1.0), head=(0.0, 0.6), trunk=(0.04, 0.96)); add('to catch', fr, th, o)
    fr, th, o = phase(Kk['catch'], Kk['open'], 30, up[16:], 'held', order='LR', trunk=(0.0, 0.9), head=(0.04, 0.8), hold=['L'], wind=0.0); add('lift', fr, th, o)
    fr, th, o = phase(Kk['open'], Kk['reveal'], 26, [55.0] * 27, 'free', order='LR', via=dict(L={'fa_x.L': 12.0}), head=(0.10, 0.9), arms=(0.04, 1.0)); add('to reveal', fr, th, o)
    fr, th, o = phase(Kk['reveal'], Kk['reveal'], 26, [55.0] * 27, 'free'); add('reveal', fr, th, o)
    fr, th, o = phase(Kk['reveal'], Kk['beside'], 34, [55.0] * 35, 'free', order='LR', via=dict(L={'fa_x.L': 30.0})); add('to beside', fr, th, o)
    notes['opened'] = len(out) - 1
    # --- shut
    fr, th, o = phase(Kk['beside'], Kk['open'], 30, [55.0] * 31, 'free', order='LR', via=dict(L={'fa_x.L': 30.0}), hold=['L']); add('to the edge', fr, th, o)
    down = curve(50, [(0, 55.0), (6, 54.4), (30, 32.0), (43, 2.6), (50, 0.0)])
    fr, th, o = phase(Kk['open'], Kk['catch'], 30, down[:31], 'held', order='LR', hold=['L'], wind=0.0, trunk=(0.06, 1.0)); add('down', fr, th, o)
    fr, th, o = phase(Kk['catch'], near_, 12, down[30:43], 'free', order='LR', via=dict(L={'fa_x.L': 20.0}), hold=['L'], arms=(0.0, 1.0)); add('to the side', fr, th, o)
    fr, th, o = phase(near_, Kk['press'], 7, down[43:], 'still', push=onto(7)); add('settles under his palm', fr, th, o)
    fr, th, o = phase(Kk['press'], Kk['press'], 8, [0.0] * 9, 'still', push=lambda f: -PUSH_N * bump(8, 1, 6, 0.016)(f)); add('latch', fr, th, o)
    fr, th, o = phase(Kk['press'], near_, 7, [0.0] * 8, 'still', push=off(7)); add('off the glass', fr, th, o)
    fr, th, o = phase(near_, Kk['beside'], 30, [0.0] * 31, 'guided', order='LR', via=dict(L={'ua_x.L': 25.0, 'fa_x.L': 20.0})); add('back', fr, th, o)
    return out, notes


def gap_report(seq):
    """How far his hands are from the glass in each frame (the glass where it is), the nearest, his units."""
    sk = O.X.skin(); g = []
    for k, t in seq:
        glass_at(t); P = pose(*unpack(k.v)); g.append(min(float(O.gap(sk.hand[W.shape(k.hand[s]), s].at(P)).min()) for s in 'LR'))
    return g


# ------------------------------------------------------------------- drawing
BOX = (560, 110, 780, 612)                              # the part of the page drawn: x, y, w, h (1440 x 900)


def draw_job(args):
    pkl, bgdir, outdir, idx = args
    from PIL import Image
    from cpu_view import Figure, Camera
    D = pickle.load(open(pkl, 'rb')); fig = Figure(); ss = 2; x0, y0, w, h = BOX
    dist = O.X.FRAME / 2 / math.tan(math.radians(O.X.FOV / 2)) * K; lens = 18.0 / math.tan(math.radians(O.X.FOV / 2))
    cam = Camera((O.AT[0], O.AT[1], ZS + O.X.MID * K), dist, 0.0, O.X.PITCH, lens, (807 - x0) * ss, (203 - y0) * ss, 505 * ss, w * ss, h * ss)
    for i in idx:
        st, t = D['frames'][i]; rgb, z, him = fig.draw(cam, st); a = him.astype(float); c = np.where(him[..., None], rgb ** (1 / 1.6), 0.0)
        f = lambda q: q[:h * ss, :w * ss].reshape(h, ss, w, ss, -1).mean((1, 3)); a, c = f(a), f(c); c = c / np.maximum(a, 1e-6)
        bg = Image.open(f'{bgdir}/t{int(round(min(58, max(0, t)))):02d}.png').convert('RGBA').crop((x0, y0, x0 + w, y0 + h))
        bg.alpha_composite(Image.fromarray((np.clip(np.dstack([c, a]), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')); bg.convert('RGB').save(f'{outdir}/f_{i:04d}.png', compress_level=1)
    return len(idx)


if __name__ == '__main__':
    if sys.argv[1] == '--draw':
        from concurrent.futures import ProcessPoolExecutor
        pkl, bgdir, outdir = sys.argv[2:5]; os.makedirs(outdir, exist_ok=True); N = len(pickle.load(open(pkl, 'rb'))['frames']); J = int(os.environ.get('JOBS', 5))
        with ProcessPoolExecutor(J) as ex:
            print(sum(ex.map(draw_job, [(pkl, bgdir, outdir, list(range(j, N, J))) for j in range(J)])), 'frames'); sys.exit()
    t0 = time.time(); Kk = keys(sys.argv[1]); seq, notes = opened(Kk)
    faced = [SA.faced((k, {}, None)) for k, _ in seq]
    frames = [(SA.state(k), t) for k, (_, t) in zip(faced, seq)]; g = gap_report(seq)
    pickle.dump(dict(frames=frames, notes=notes, theta=[t for _, t in seq], gap=g), open(sys.argv[2], 'wb'))
    for n, m in notes.items():
        print(n, m)
    print(f'{len(frames)} frames, hands nearest the glass {min(g) * 100:+.1f}, {time.time() - t0:.0f}s')
