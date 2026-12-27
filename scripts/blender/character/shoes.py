"""Shoes drawn from their side view, in numpy: chelsea boots, laced boots and low sneakers. The heel stands a
little higher than the ball of the foot and the toe springs up, as on a real last. Called by dress.py.

make(kind, ankle, toe, floor0, s, side) returns [part], each a dict: name, v, q, mat, uv (per corner), attrs, sub.
floor0 is the height of the bare foot's sole; the ground is SOLE * s below it."""
import numpy as np

SOLE = 0.021
# Side view at human size, heel at the left: (forward, up) along the front and top, and along the back and underside, from the
# opening to the toe; half the width at the same steps.
KIND = {
    'chelsea': dict(
        top=[(0.035, 0.140), (0.037, 0.118), (0.045, 0.100), (0.064, 0.084), (0.094, 0.066), (0.126, 0.050), (0.157, 0.038), (0.184, 0.029), (0.206, 0.021), (0.2205, 0.010), (0.2250, 0.000)],
        low=[(-0.039, 0.140), (-0.040, 0.112), (-0.0455, 0.080), (-0.054, 0.046), (-0.0545, 0.014), (-0.040, 0.000), (0.095, -0.009), (0.158, -0.013), (0.202, -0.011), (0.2205, -0.008), (0.2250, -0.002)],
        wide=[0.0350, 0.0345, 0.0340, 0.0345, 0.0335, 0.0360, 0.0420, 0.0440, 0.0365, 0.0205, 0.0008], heel=0.021, welt=0.0040, edge=0.0070),
    'laced': dict(
        top=[(0.037, 0.138), (0.040, 0.118), (0.050, 0.100), (0.070, 0.085), (0.099, 0.069), (0.131, 0.055), (0.162, 0.046), (0.188, 0.038), (0.209, 0.028), (0.2215, 0.014), (0.2262, 0.003)],
        low=[(-0.040, 0.138), (-0.041, 0.112), (-0.0470, 0.080), (-0.056, 0.046), (-0.0565, 0.014), (-0.041, 0.000), (0.095, -0.007), (0.158, -0.010), (0.202, -0.008), (0.2215, -0.005), (0.2262, 0.000)],
        wide=[0.0360, 0.0355, 0.0350, 0.0360, 0.0355, 0.0385, 0.0450, 0.0470, 0.0395, 0.0225, 0.0008], heel=0.021, welt=0.0055, edge=0.0105, laces=(0.10, 0.60, 8), lug=True),
    'sneaker': dict(
        top=[(0.052, 0.104), (0.057, 0.094), (0.067, 0.085), (0.083, 0.076), (0.106, 0.065), (0.133, 0.054), (0.161, 0.044), (0.186, 0.037), (0.207, 0.027), (0.2220, 0.014), (0.2270, 0.003)],
        low=[(-0.050, 0.083), (-0.050, 0.066), (-0.053, 0.048), (-0.0565, 0.030), (-0.0570, 0.012), (-0.042, 0.000), (0.030, -0.001), (0.095, -0.005), (0.150, -0.007), (0.195, -0.006), (0.2235, -0.001)],
        wide=[0.0375, 0.0370, 0.0365, 0.0365, 0.0380, 0.0415, 0.0465, 0.0485, 0.0445, 0.0315, 0.0060], heel=0.0, welt=0.0055, edge=0.030, laces=(0.09, 0.50, 6), cup=True, dip=0.016),
}


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def spline(P, n):
    """Catmull-Rom through the rows of P, n points."""
    P = np.asarray(P, float); P = P[:, None] if P.ndim == 1 else P
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, len(P) - 1, n); i = np.minimum(t.astype(int), len(P) - 2); f = (t - i)[:, None]
    a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def loft(rows, closed=True):
    R, N, _ = rows.shape
    i, j = np.meshgrid(np.arange(R - 1), np.arange(N if closed else N - 1), indexing='ij')
    a = i * N + j; b = i * N + (j + 1) % N
    return rows.reshape(-1, 3), np.stack([a, b, b + N, a + N], -1).reshape(-1, 4)


def ring_uv(q, N, across, along):
    """Per corner: across from the ring index (closing), along from the row's own length."""
    jj = (q % N).astype(float); jj[:, 1:3] = np.where(jj[:, 1:3] < jj[:, :1], jj[:, 1:3] + N, jj[:, 1:3])
    return np.stack([jj / N * across, along[q // N]], -1).reshape(-1, 2)


def tube(p, r, up, seg=12, flat=1.0):
    """A round or flattened tube along p; up: the direction it is thin in."""
    t = unit(np.gradient(p, axis=0)); b = unit(np.cross(t, up)); u = np.cross(b, t)
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    return loft(p[:, None] + (b[:, None] * np.cos(th)[None, :, None] + u[:, None] * np.sin(th)[None, :, None] * flat) * r)


def upper(K, R_=130, N_=112):
    """The upper in shoe space (forward, outward, up): rows from the opening to the toe, angle 0 on top."""
    T, B, Wd = spline(K['top'], R_), spline(K['low'], R_), np.maximum(spline(K['wide'], R_)[:, 0], 0.002)
    ph = np.linspace(0, 2 * np.pi, N_, endpoint=False); c, s = np.cos(ph), np.sin(ph)
    t = np.linspace(0, 1, R_)
    flat = ss(0.40, 0.60, t)[:, None]                                       # sections go from round to flat-bottomed
    e = 1 - flat * np.where(c > 0, 0.12, 0.12 + 0.42 * np.minimum(1, -3 * np.minimum(c, 0)))   # the sides run straight down into the welt
    cc = np.sign(c) * np.abs(c) ** e; sn = np.sign(s) * np.abs(s) ** e
    mid, hf = (T + B) / 2, (T - B) / 2
    yz = mid[:, None] + hf[:, None] * cc[..., None]
    X = Wd[:, None] * sn * (1 - 0.24 * flat * np.maximum(cc, 0) ** 1.6)
    # The last bends in toward the big toe, and the inside of the foot is hollowed under the arch.
    f = yz[..., 0]
    X = X - 0.010 * ss(0.05, 0.215, f) ** 1.5 + 0.004 * np.exp(-((f - 0.05) / 0.045) ** 2) * (sn < 0)
    if K.get('dip'):
        yz[..., 1] -= K['dip'] * np.sin(ph) ** 2 * ss(0.22, 0.0, t)[:, None]
    # Soft creases where the foot bends.
    cr = np.exp(-((f - 0.137) / 0.018) ** 2) * np.maximum(cc, 0) ** 0.7
    yz[..., 1] += 0.0010 * cr * np.sin(f / 0.0036 + 1.2 * X / 0.04)
    return np.stack([f, X, yz[..., 1]], -1), t, ph, cr


def make(kind, ankle, toe, floor0, s, side, res=(130, 112)):
    """side: +1 his left, -1 his right."""
    K = KIND[kind]
    fwd = unit((np.asarray(toe) - ankle) * [1, 1, 0]); out = np.array([-fwd[1], fwd[0], 0.0]) * side
    org = np.array([ankle[0], ankle[1], floor0])
    W = lambda P: org + (fwd * P[..., :1] + out * P[..., 1:2] + np.array([0, 0, 1.0]) * P[..., 2:]) * s
    U, t, ph, cr = upper(K, *res)
    R_, N_ = U.shape[:2]
    lift = lambda f: 0.007 * ss(0.150, 0.228, f) ** 1.4                    # toe spring
    U[..., 2] += lift(U[..., 0])
    f, z = U[..., 0], U[..., 2]
    ap = np.minimum(ph, 2 * np.pi - ph)[None] * np.ones((R_, 1))            # angle from the top line, either side
    tt = t[:, None] * np.ones((1, N_))
    # Panels stand a leather's thickness proud of each other; `groove` marks their edges for the material.
    n = np.stack([np.gradient(U[..., i], axis=0) for i in range(3)], -1); m = (np.roll(U, -1, 1) - np.roll(U, 1, 1)) / 2
    nn = unit(np.cross(m, n)); nn = nn * np.sign((nn * (U - U.mean(1, keepdims=True))).sum(-1, keepdims=True) + 1e-9)
    groove, tint = np.zeros((R_, N_)), np.zeros((R_, N_))
    line = lambda d, w=0.0012: np.exp(-(d / w) ** 2)
    if kind == 'chelsea':
        # Elastic gore at the ankle, and the seam running back from it.
        g = np.maximum(np.abs(f - (0.004 - 0.05 * (z - 0.10))) / 0.021 - 0.30 * (z - 0.10) / 0.05, np.where(z < 0.075, 2.0, 0)) + 9 * (np.abs(ph - np.pi / 2) > 0.8)[None] * (np.abs(ph - 1.5 * np.pi) > 0.8)[None]
        tint = ss(1.05, 0.95, g)
        groove = np.maximum(groove, np.exp(-((g - 1.02) / 0.06) ** 2))
        U = U - nn * (0.0010 * tint)[..., None]
    if 'laces' in K:
        t0, t1, nl = K['laces']
        half = 0.42 + 0.10 * ss(t1, t0, tt)
        stay = ss(half - 0.03, half + 0.03, ap) * ss(1.05, 0.97, ap - 0.10 * np.sin(np.pi * np.clip((tt - t0) / (t1 - t0), 0, 1))) * ss(t1 + 0.055, t1 + 0.035, tt + 0.03 * ap)
        U = U + nn * (0.0017 * stay)[..., None]
        throat = ss(half + 0.03, half - 0.03, ap) * ss(t1 + 0.02, t1, tt)
        U = U - nn * (0.0012 * throat)[..., None]
        groove = np.maximum(groove, 0.8 * np.exp(-((ap - 1.02 - 0.10 * np.sin(np.pi * np.clip((tt - t0) / (t1 - t0), 0, 1))) / 0.035) ** 2) * (tt < t1 + 0.05))
    if kind == 'laced':
        groove = np.maximum(groove, line(f - 0.172 + 6.0 * U[..., 1] ** 2))               # toe cap
        U = U + nn * (0.0012 * ss(0.171, 0.174, f + 6.0 * U[..., 1] ** 2))[..., None]
    if kind == 'sneaker':
        tab = ss(-0.030, -0.034, f) * ss(0.030, 0.034, z)                                 # heel tab
        tint = np.maximum(tint, tab); U = U + nn * (0.0012 * tab)[..., None]
        groove = np.maximum(groove, line(f - 0.158 + 7.0 * U[..., 1] ** 2) * (ap < 1.35))
    burn = np.clip(ss(0.165, 0.222, f) + ss(0.020, 0.000, z) * 0.6 + 0.5 * cr + 0.4 * groove, 0, 1)
    # The opening is a rolled edge, not a cut: a few rows turned in and down.
    c0 = U[0].mean(0); inn = [U[0] + (c0 - U[0]) * a + np.array([0, 0, b]) for a, b in ((0.055, 0.0012), (0.09, -0.001), (0.10, -0.030))][::-1]
    G = np.concatenate([np.stack(inn), U]); pad = lambda a: np.concatenate([np.repeat(a[:1] * 0, 3, 0), a])
    v, q = loft(W(G))
    ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=-1).mean(1))])
    parts = [dict(name='upper', v=v, q=q, mat='upper', uv=ring_uv(q, N_, 0.24 * s, ln * s), attrs=dict(burn=pad(burn).ravel(), groove=pad(groove).ravel(), tint=pad(tint).ravel()), sub=1)]

    # ---- sole: the upper's own outline from above
    lo = U[(z < 0.030)]; an = np.linspace(-np.pi, np.pi, 200, endpoint=False)
    c = np.array([0.085, 0.0]); P2 = lo[:, :2] - c
    sup = np.max(P2 @ np.stack([np.cos(an), np.sin(an)]), 0)
    for _ in range(8):
        sup = 0.5 * sup + 0.25 * (np.roll(sup, 1) + np.roll(sup, -1))
    ds = (np.roll(sup, -1) - np.roll(sup, 1)) / (2 * (an[1] - an[0]))
    ox, oy = sup * np.cos(an) - ds * np.sin(an), sup * np.sin(an) + ds * np.cos(an)
    dirn = np.stack([np.cos(an), np.sin(an)], 1)
    fx = ox + c[0]
    oy = oy + 0.0055 * np.exp(-((fx - 0.055) / 0.035) ** 2) * (oy < 0)                     # the arch
    base = np.interp(fx, [-0.05, 0.02, 0.05, 0.095, 0.15, 0.23], [0.0, 0.0, -0.002, -0.0085, -0.0125, -0.0085] if kind == 'chelsea' else [0.0, 0.0, -0.001, -0.0062, -0.0092, -0.0060]) + lift(fx)

    def ring(off, zz):
        return np.stack([fx + dirn[:, 0] * off, oy + dirn[:, 1] * off, np.broadcast_to(zz, len(fx))], 1)
    ground = -SOLE + lift(fx) * 1.0
    if K.get('cup'):
        top = np.interp(fx, [-0.06, 0.05, 0.14, 0.23], [0.013, 0.008, 0.009, 0.014]) + lift(fx) * 0.7
        rows = [ring(-0.006, top - 0.003), ring(-0.0005, top - 0.0002), ring(0.0022, top), ring(0.0038, top - 0.0012), ring(0.0046, top - 0.004), ring(0.0050, (top + ground) / 2), ring(0.0047, ground + 0.004), ring(0.0036, ground + 0.0010),
                ring(0.0010, ground), ring(-0.012, ground), ring(-0.034, ground)]
        a = np.zeros((len(rows), len(fx)))
        v, q = loft(W(np.stack(rows)))
        parts.append(dict(name='sole', v=v, q=q, mat='cup', uv=None, attrs=dict(h=np.stack([(r[:, 2] - ground) / (top - ground) for r in rows]).ravel()), sub=2))
    else:
        w, e = K['welt'], K['edge']
        zt = base + 0.0050 + 0.0040 * ss(0.17, 0.225, fx); zb = np.maximum(zt - e, ground)
        rows = [ring(-0.020, zt), ring(w - 0.0016, zt), ring(w, zt - 0.0012), ring(w + 0.0002, zt - 0.003), ring(w + 0.0002, zb + 0.0015), ring(w - 0.0012, zb), ring(-0.012, zb), ring(-0.032, zb)]
        v, q = loft(W(np.stack(rows)))
        parts.append(dict(name='sole', v=v, q=q, mat='edge', uv=None, attrs=dict(stitch=np.stack([np.full(len(fx), float(i in (0, 1))) for i in range(len(rows))]).ravel()), sub=2))
        # The heel block, with a straight breast at the front.
        fr = 0.028; hx = np.minimum(fx + dirn[:, 0] * (w - 0.001), fr); hy = oy + dirn[:, 1] * (w - 0.001)
        lim = np.interp(fr, np.sort(fx), np.abs(oy)[np.argsort(fx)]); hy = np.where(fx > fr, np.clip(hy, -0.034, 0.034), hy)
        ho = np.unique(np.round(np.stack([hx, hy], 1), 5), axis=0); cc = ho.mean(0); a_ = np.arctan2(ho[:, 1] - cc[1], ho[:, 0] - cc[0]); th = np.linspace(-np.pi, np.pi, 120, endpoint=False)
        sp = np.max((ho - cc) @ np.stack([np.cos(th), np.sin(th)]), 0); d2 = (np.roll(sp, -1) - np.roll(sp, 1)) / (2 * (th[1] - th[0]))
        H = cc + np.stack([sp * np.cos(th) - d2 * np.sin(th), sp * np.sin(th) + d2 * np.cos(th)], 1)
        hr = lambda k_, zz: np.concatenate([cc + (H - cc) * k_, np.full((len(H), 1), zz)], 1)
        rows = np.stack([hr(1.0, -e + 0.0045), hr(0.985, -0.0135), hr(0.975, -SOLE + 0.0050), hr(0.975, -SOLE + 0.0044), hr(0.985, -SOLE + 0.0036), hr(0.985, -SOLE + 0.0008), hr(0.965, -SOLE), hr(0.6, -SOLE), hr(0.05, -SOLE)])
        v, q = loft(W(rows))
        parts.append(dict(name='heel', v=v, q=q, mat='edge', uv=None, attrs=dict(stitch=np.zeros(len(v))), sub=1))

    # ---- laces: bars across the throat over a tongue, eyelets, and a bow's two ends tucked away under the hem
    if 'laces' in K:
        t0, t1, nl = K['laces']

        def at(tu, a, h):
            """A point on the upper at (row 0-1, angle), h off its surface."""
            i, j = np.asarray(tu, float) * (R_ - 1), (np.asarray(a, float) % (2 * np.pi)) / (2 * np.pi) * N_
            i0, j0 = np.clip(np.floor(i).astype(int), 0, R_ - 2), np.floor(j).astype(int); fi, fj = (i - i0)[..., None], (j - j0)[..., None]
            bi = lambda A: (A[i0, j0 % N_] * (1 - fj) + A[i0, (j0 + 1) % N_] * fj) * (1 - fi) + (A[i0 + 1, j0 % N_] * (1 - fj) + A[i0 + 1, (j0 + 1) % N_] * fj) * fi
            nv = unit(bi(nn))
            return bi(U) + nv * np.asarray(h)[..., None], nv
        for r in range(nl):
            tr = t1 - 0.015 - (t1 - t0) * r / (nl - 1) * 0.96
            hf = 0.56 + 0.10 * ss(t1, t0, tr)
            for d in ((-1, 1) if 0 < r else (0,)):
                a = np.linspace(-hf, hf, 26); u = a / hf
                step = 0.5 * (t1 - t0) / (nl - 1) * 0.92
                p, up = at(tr + d * step * u * 0.5 + (step * 0.5 if d else 0), a, 0.0036 * (1 - np.abs(u) ** 6) + 0.0002 + (0.0014 if d > 0 else 0) * (1 - u ** 2))
                v, q = tube(p, 0.0033 if kind == 'sneaker' else 0.0021, up, 12, 0.36 if kind == 'sneaker' else 0.85)
                parts.append(dict(name='lace', v=W(v), q=q, mat='lace', uv=None, attrs={}, sub=1))
    return parts
