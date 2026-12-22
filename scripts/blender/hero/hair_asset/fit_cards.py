"""Fit one downloaded haircut (split_cards.py output) onto our head and turn
its cards into strands.

1. Fit: an axis-aligned scale and offset that lays the asset's cranium (its
   head above the brows) onto our skin SDF, anchored at the nasion (the
   bridge between the eyes), found on both heads' midline profiles.
2. Push any hair that ends up inside our skin back out along the SDF
   gradient.
3. Each card (a connected island: a flat card or a 3D ribbon) gets a
   centreline from geodesic distance between its two far ends, a local
   cross-section frame, and strands spread over that cross-section from the
   root end (the end nearer the skin) to staggered tips.

python -I fit_cards.py <split.npz> <slot> <out.npz> [target_strands]

A haircut that came without a head (an empty slot head) is fitted by its
inside surface instead; see "headless" below.
"""
import os
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

HERO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERO)
import figure as FG  # noqa: E402

F = np.float32
src, slot, dst = sys.argv[1], int(sys.argv[2]), sys.argv[3]
target = int(sys.argv[4]) if len(sys.argv) > 4 else 90000
K = 24
THICK = float(os.environ.get('CARD_THICK', '0.012'))   # strand spread through a card, head units
UV_AXIS = os.environ.get('UV_AXIS', '')                # 'v': strands run along V on every card
# 'low' / 'high': every card's roots are at that end of V (a shared strand
# texture). The nearer-the-skin test flips cards whose tips rest on the
# skin, such as bangs lying on the forehead (ge3).
ROOT_V = os.environ.get('ROOT_V', '')
rng = np.random.default_rng(7)
d = np.load(src, allow_pickle=False)
HV, HT = d[f'headv{slot}'].astype(np.float64), d[f'headt{slot}']
V, T, isl = d[f'hairv{slot}'].astype(np.float64), d[f'hairt{slot}'], d[f'isl{slot}']


def skin(P):
    return FG.skin(np.ascontiguousarray(P, F)).astype(np.float64)


def skin_grad(P, e=0.004):
    g = np.zeros_like(P)
    for k in range(3):
        o = np.zeros(3)
        o[k] = e
        g[:, k] = (skin(P + o) - skin(P - o)) / (2 * e)
    return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)


headless = len(HV) == 0
OUR_NASION = np.array([0.0, -0.923, 0.13])
OUR_CROWN = 0.998


def surface_samples(VV, TT, n):
    A, B, C3 = VV[TT[:, 0]], VV[TT[:, 1]], VV[TT[:, 2]]
    ta = 0.5 * np.linalg.norm(np.cross(B - A, C3 - A), axis=1)
    pick = rng.choice(len(TT), n, p=ta / ta.sum())
    u, v = rng.random((2, len(pick)))
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    return A[pick] + u[:, None] * (B[pick] - A[pick]) + v[:, None] * (C3[pick] - A[pick])


if not headless:
    # ---------------------------------------------------------------- landmarks
    top = HV[:, 2].max()
    cx = HV[HV[:, 2] > top - 0.03][:, 0].mean()
    # The heads are low-poly on top: profile dense samples of their surface,
    # not their vertices.
    HS = surface_samples(HV, HT, 300000)
    mid = HS[np.abs(HS[:, 0] - cx) < 0.003]
    zb = np.arange(top - 0.22, top, 0.002)
    yf = np.array([mid[(mid[:, 2] >= z) & (mid[:, 2] < z + 0.002)][:, 1].min()
                   if ((mid[:, 2] >= z) & (mid[:, 2] < z + 0.002)).any() else np.nan for z in zb])
    m = (zb > top - 0.20) & (zb < top - 0.08)
    i = np.nanargmin(np.where(m, yf, np.nan))
    nose = np.array([cx, yf[i], zb[i]])
    m2 = (zb > zb[i]) & (zb < zb[i] + 0.06)
    j = np.nanargmax(np.where(m2, yf, np.nan))
    nasion = np.array([cx, yf[j], zb[j]])
    print(f'asset head: top {top:.3f} nose z {nose[2]:.3f} nasion z {nasion[2]:.3f} (crown-nasion {top - nasion[2]:.3f})')
    
    # ---------------------------------------------------------------- fit
    cran = HS[HS[:, 2] > nasion[2] + 0.025]
    cran = cran[rng.choice(len(cran), min(4000, len(cran)), replace=False)]
    
    
    def xf(p, q, P):
        sx, sy, sz, ty, tz = q
        return np.stack([sx * (P[:, 0] - cx), sy * (P[:, 1] - nasion[1]) + ty, sz * (P[:, 2] - nasion[2]) + tz], 1)
    
    
    s0 = (OUR_CROWN - OUR_NASION[2]) / (top - nasion[2])
    q0 = np.array([s0, s0, s0, OUR_NASION[1], OUR_NASION[2]])
    
    
    def resid(q):
        return np.concatenate([skin(xf(None, q, cran)), [3.0 * (q[4] - OUR_NASION[2]), 0.5 * (q[3] - OUR_NASION[1])]])
    
    
    lo = np.array([0.6 * s0, 0.6 * s0, 0.6 * s0, -1.3, -0.3]); hi = np.array([1.6 * s0, 1.6 * s0, 1.6 * s0, -0.6, 0.5])
    fit = least_squares(resid, q0, diff_step=1e-3, bounds=(lo, hi))
    q = fit.x
    r = skin(xf(None, q, cran))
    print('fit scale', q[:3].round(3), 'offset', q[3:].round(3), f'cranium residual rms {np.sqrt((r ** 2).mean()):.4f} max {np.abs(r).max():.3f}')
else:
    # A haircut on its own (GreedyEngine's wolf cut): no head to fit. Its
    # inside lies on the scalp over the top of the head. Fitting that
    # straight onto our cartoon skull went wrong (squashed, pinned at the
    # bounds: our cranium is nothing like the realistic head the hair was
    # made for). So fit it to a realistic head first, one of collection 07's
    # (REF_HEAD=<split.npz> REF_SLOT=<slot> REF_FIT=<fit.npz>), with one scale and an offset,
    # then carry it onto ours with that head's own fit.
    from scipy.spatial import cKDTree
    rs, rslot, rfit = os.environ['REF_HEAD'], os.environ['REF_SLOT'], os.environ['REF_FIT']
    rd, rf = np.load(rs, allow_pickle=False), np.load(rfit, allow_pickle=False)
    RV, RT = rd[f'headv{rslot}'].astype(np.float64), rd[f'headt{rslot}']
    q_r, nas_r, cx = rf['fit'], rf['nasion'], float(rf['cx'])
    RS = surface_samples(RV, RT, 300000)
    An, Bn, Cn = RV[RT[:, 0]], RV[RT[:, 1]], RV[RT[:, 2]]
    rtop = RS[:, 2].max()
    ref_cap = RS[RS[:, 2] > nas_r[2] + 0.025]
    kd = cKDTree(ref_cap)
    # outward normals of the reference head at its samples (by direction
    # from the cranium's middle: the head is convex up there)
    ref_mid = np.array([cx, 0.5 * (ref_cap[:, 1].min() + ref_cap[:, 1].max()), nas_r[2]])

    HS = surface_samples(V, T, 400000)
    top = HS[:, 2].max()
    hx = 0.5 * (HS[:, 0].min() + HS[:, 0].max())
    capp = HS[HS[:, 2] > top - 0.25 * np.ptp(HS[:, 2])]
    anchor = np.array([hx, 0.5 * (capp[:, 1].min() + capp[:, 1].max()), top - 0.4 * np.ptp(HS[:, 2])])
    rel = HS - anchor
    r = np.linalg.norm(rel, axis=1)
    az = np.degrees(np.arctan2(rel[:, 0], -rel[:, 1]))
    el = np.degrees(np.arcsin(rel[:, 2] / r))
    ok = (el > 35) & ((np.abs(az) > 45) | (el > 55))
    ib = np.floor((az[ok] + 180) / 15).astype(int) * 100 + np.floor(el[ok] / 7.5).astype(int)
    env = []
    for bb in np.unique(ib):
        mb = ib == bb
        if mb.sum() < 40:
            continue
        rb = r[ok][mb]
        env.append(HS[ok][mb][np.argsort(rb)[int(0.02 * len(rb))]])
    env = np.array(env)

    def to_ref(g, X):
        s_, ty_, tz_ = g
        return np.stack([s_ * (X[:, 0] - hx) + cx, s_ * (X[:, 1] - anchor[1]) + ty_, s_ * (X[:, 2] - anchor[2]) + tz_], 1)

    def sdist(X):
        dd, ii = kd.query(X)
        sg = np.sign(((X - ref_cap[ii]) * (ref_cap[ii] - ref_mid)).sum(1))
        return dd * sg

    rscale = rtop - nas_r[2]                  # crown above nasion, reference units
    GAP_R = 0.02 * rscale
    # Both models are in metres on life-size heads (ge_profile.png), so the
    # scale stays near 1; a free scale shrank the hair to 0.68 and pushed it
    # back off the forehead (ge1). Start with the crowns and the cap
    # middles together.
    top_env = env[:, 2].max()
    rcap = RS[RS[:, 2] > rtop - 0.04]
    hcap = env[env[:, 2] > top_env - 0.04]
    best = None
    for s_i in (0.9, 1.0, 1.1):
        g0 = np.array([s_i, rcap[:, 1].mean() - s_i * (hcap[:, 1].mean() - anchor[1]),
                       rtop + 0.006 - s_i * (top_env - anchor[2])])

        def resid(g):
            d_ = sdist(to_ref(g, env)) - GAP_R
            return np.where(d_ < 0, 4.0 * d_, d_)

        ft = least_squares(resid, g0, diff_step=1e-3, loss='soft_l1', f_scale=0.5 * GAP_R,
                           bounds=([0.85, -np.inf, -np.inf], [1.2, np.inf, np.inf]))
        if best is None or ft.cost < best.cost:
            best = ft
    g = best.x
    rr = sdist(to_ref(g, env)) - GAP_R
    print(f'headless: {len(env)} envelope points; onto reference head scale {g[0]:.3f}, '
          f'residual median {np.median(np.abs(rr)) / rscale:.3f} (crown-nasion units), {(rr < -GAP_R).mean():.0%} inside')

    def xf(p, q_, X):
        Y = to_ref(g, X)
        sx, sy, sz, ty, tz = q_r
        return np.stack([sx * (Y[:, 0] - cx), sy * (Y[:, 1] - nas_r[1]) + ty, sz * (Y[:, 2] - nas_r[2]) + tz], 1)

    q = np.concatenate([g, q_r])
    nasion = anchor
    cran = env
    r_ = skin(xf(None, q, cran))
    print(f'on our head: envelope skin distance median {np.median(r_):.3f}, {(r_ < 0).mean():.0%} inside')
P = xf(None, q, V)

# push out of the skin
for _ in range(3):
    dd = skin(P)
    bad = dd < 0.010
    if not bad.any():
        break
    P[bad] += (0.010 - dd[bad])[:, None] * skin_grad(P[bad])
print('pushed out', int(bad.sum()), 'verts on the last pass')

# ---------------------------------------------------------------- cards -> strands
UV = d[f'hairuv{slot}'].astype(np.float64)          # (n, 3, 2) per triangle corner
nI = isl.max() + 1
order_t = np.argsort(isl, kind='stable')
bounds_t = np.searchsorted(isl[order_t], np.arange(nI + 1))
dist_v = skin(P)
area = 0.5 * np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)
I_area = np.bincount(isl, area, nI)
dens = target / I_area.sum()
tt = np.linspace(0, 1, K)


def frame_uv(ti):
    """Along/across axes of a card in its UV layout (texture strips run
    along the hair), or None when its UVs are degenerate."""
    u = UV[ti].reshape(-1, 2)
    c = u - u.mean(0)
    if UV_AXIS == 'v':
        # every card maps the whole strand texture (a square): the strands
        # run along V, which PCA on a square can't tell
        if np.ptp(u[:, 1]) < 1e-3 or np.ptp(u[:, 0]) < 1e-4:
            return None
        return u.mean(0), np.array([0.0, 1.0]), np.array([1.0, 0.0])
    ev, evec = np.linalg.eigh(c.T @ c / len(c))
    if ev[1] < 1e-7 or np.ptp(c @ evec[:, 1]) < 1e-3 or np.ptp(c @ evec[:, 0]) < 1e-4:
        return None
    return u.mean(0), evec[:, 1], evec[:, 0]


def strands_uv(ti, fr, sigma, n):
    """Strands sampled in the card's UV domain, mapped to 3D through its
    triangles: exact on any bend or twist of the card."""
    m0, a1, a2 = fr
    uvt = UV[ti]                                           # (m, 3, 2)
    Su, Wu = (uvt - m0) @ a1, (uvt - m0) @ a2              # (m, 3)
    s0, s1 = (Su.min(), Su.max()) if sigma > 0 else (Su.max(), Su.min())
    w0, w1 = Wu.min(), Wu.max()
    al = rng.uniform(0.04, 0.96, n)
    send = np.clip(rng.uniform(0.85, 1.0, n) - 0.35 * (2 * al - 1) ** 2, 0.35, 1.0)
    S_ = s0 + (s1 - s0) * (send[:, None] * tt[None])       # (n, K)
    W_ = (w0 + (w1 - w0) * al)[:, None].repeat(K, 1)
    q = m0 + S_.reshape(-1, 1) * a1 + W_.reshape(-1, 1) * a2   # (Q, 2)
    A_, B_, C_ = uvt[:, 0], uvt[:, 1], uvt[:, 2]
    v0, v1 = B_ - A_, C_ - A_
    den = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
    ok_t = np.abs(den) > 1e-12
    den = np.where(ok_t, den, 1.0)
    tri3 = P[T[ti]]                                        # (m, 3, 3)
    pos, inside, nrm = np.zeros((len(q), 3)), np.zeros(len(q), bool), np.zeros((len(q), 3))
    step = max(K, 2_000_000 // max(1, len(ti)))
    for c0 in range(0, len(q), step):
        qq = q[c0:c0 + step]
        dq = qq[:, None, :] - A_[None]                     # (Q, m, 2)
        bu = (dq[..., 0] * v1[None, :, 1] - dq[..., 1] * v1[None, :, 0]) / den
        bv = (v0[None, :, 0] * dq[..., 1] - v0[None, :, 1] * dq[..., 0]) / den
        bw = 1 - bu - bv
        mn = np.where(ok_t[None], np.minimum(np.minimum(bu, bv), bw), -9)
        b = np.argmax(mn, 1)
        r = np.arange(len(qq))
        inside[c0:c0 + step] = mn[r, b] > -0.02
        pp = bw[r, b, None] * tri3[b, 0] + bu[r, b, None] * tri3[b, 1] + bv[r, b, None] * tri3[b, 2]
        nn = np.cross(tri3[b, 1] - tri3[b, 0], tri3[b, 2] - tri3[b, 0])
        nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
        nn *= np.sign(((pp - FG.CRANIUM_C) * nn).sum(1, keepdims=True) + 1e-9)   # away from the head
        pos[c0:c0 + step] = pp
        nrm[c0:c0 + step] = nn
    pos, inside, nrm = pos.reshape(n, K, 3), inside.reshape(n, K), nrm.reshape(n, K, 3)
    # Depth through the card: strands lying exactly on it read as flat
    # ribbons (wolf_07_1). Each strand sits a little off the card along its
    # normal, a little more toward the tip, with a slow wobble.
    off = rng.uniform(-1, 1, n)[:, None] * (THICK * (0.6 + 0.6 * tt[None]))
    wob = THICK * 0.35 * np.sin(rng.uniform(0, 6.3, n)[:, None] + tt[None] * rng.uniform(3, 7, n)[:, None])
    pos = pos + (off + wob)[..., None] * nrm
    # keep strands whose root is on the card; past the first miss, resample
    # the part that is
    ok = inside[:, 0] & (inside.sum(1) >= 4)
    out = []
    for j in np.nonzero(ok)[0]:
        last = np.argmin(inside[j]) if not inside[j].all() else K
        seg = pos[j, :last]
        if len(seg) < 4:
            continue
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(seg, axis=0), axis=1))])
        if L[-1] < 1e-4:
            continue
        x = np.linspace(0, L[-1], K)
        out.append(np.stack([np.interp(x, L, seg[:, k]) for k in range(3)], -1))
    return out


def strands_geo(ti, n):
    """Strands for a card without usable UVs (3D ribbons): a centreline from
    geodesic distance between its far ends, cross-sections measured
    perpendicular to it."""
    vi, loc = np.unique(T[ti], return_inverse=True)
    loc = loc.reshape(-1, 3)
    p = P[vi]
    if len(vi) < 4:
        return []
    e = np.concatenate([loc[:, [0, 1]], loc[:, [1, 2]], loc[:, [2, 0]]])
    w = np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1) + 1e-9
    G = coo_matrix((w, (e[:, 0], e[:, 1])), shape=(len(vi), len(vi))).tocsr()
    G = G.maximum(G.T)
    d0 = dijkstra(G, indices=0)
    a = int(np.argmax(np.where(np.isfinite(d0), d0, -1)))
    da = dijkstra(G, indices=a)
    b = int(np.argmax(np.where(np.isfinite(da), da, -1)))
    db = dijkstra(G, indices=b)
    L = da[b]
    if not np.isfinite(L) or L < 1e-3:
        return []
    s = np.clip((np.nan_to_num(da, posinf=L) - np.nan_to_num(db, posinf=L) + L) / (2 * L), 0, 1)
    dv = dist_v[vi]
    if dv[s < 0.2].mean() > dv[s > 0.8].mean():
        s = 1 - s
    nb = int(np.clip(round(L / 0.05), 3, 14))
    bi = np.clip((s * nb).astype(int), 0, nb - 1)
    cs, cl = [], []
    for k in range(nb):
        if (bi == k).any():
            cs.append(s[bi == k].mean())
            cl.append(p[bi == k].mean(0))
    if len(cs) < 2:
        return []
    cs, cl = np.array(cs), np.array(cl)
    tg = np.gradient(cl, cs, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
    E1, H1, H2 = [], [], []
    prev = None
    for k, sk in enumerate(cs):
        mk = np.abs(s - sk) < 0.6 / nb
        rr = p[mk] - cl[k]
        rr -= (rr @ tg[k])[:, None] * tg[k]
        ev, evec = np.linalg.eigh(rr.T @ rr + 1e-12 * np.eye(3))
        e1 = evec[:, 2] - (evec[:, 2] @ tg[k]) * tg[k]
        e1 /= np.linalg.norm(e1) + 1e-12
        if prev is not None and e1 @ prev < 0:
            e1 = -e1
        prev = e1
        e2 = np.cross(tg[k], e1)
        E1.append(e1)
        H1.append(np.abs(rr @ e1).max())
        H2.append(np.abs(rr @ e2).max())
    E1, H1, H2 = np.array(E1), np.array(H1), np.array(H2)
    root = p[s < 0.08].mean(0) if (s < 0.08).any() else cl[0]
    tip = p[s > 0.92].mean(0) if (s > 0.92).any() else cl[-1]
    cs = np.concatenate([[0.0], cs, [1.0]])
    cl = np.concatenate([[root], cl, [tip]])
    E1 = np.concatenate([E1[:1], E1, E1[-1:]])
    H1 = np.concatenate([H1[:1], H1, H1[-1:] * 0.5])
    H2 = np.concatenate([H2[:1], H2, H2[-1:] * 0.5])
    al = rng.uniform(-0.9, 0.9, n)
    be = rng.uniform(-0.9, 0.9, n)
    send = np.clip(rng.uniform(0.85, 1.0, n) - 0.3 * al ** 2, 0.35, 1.0)
    sq = send[:, None] * tt[None]
    C_ = np.stack([np.interp(sq, cs, cl[:, k]) for k in range(3)], -1)
    T_ = np.gradient(C_, axis=1)
    T_ /= np.linalg.norm(T_, axis=2, keepdims=True) + 1e-9
    e1q = np.stack([np.interp(sq, cs, E1[:, k]) for k in range(3)], -1)
    e1q -= (e1q * T_).sum(2, keepdims=True) * T_
    e1q /= np.linalg.norm(e1q, axis=2, keepdims=True) + 1e-9
    e2q = np.cross(T_, e1q)
    h1q = np.interp(sq, cs, H1)
    h2q = np.interp(sq, cs, H2)
    pts = C_ + (al[:, None] * h1q)[..., None] * e1q + (be[:, None] * h2q)[..., None] * e2q
    return list(pts)


# orientation per card: the root end is nearer the skin; cards too flat on
# the scalp to tell take the haircut's usual direction in UV space
info, votes = [], []
for i in range(nI):
    ti = order_t[bounds_t[i]:bounds_t[i + 1]]
    c = P[T[ti]].reshape(-1, 3).mean(0)
    if not headless and c[2] < OUR_NASION[2] + 0.12 and c[1] < -0.6 and abs(c[0]) < 0.62:
        info.append(None)          # brows / lashes on the face
        continue
    fr = frame_uv(ti)
    if fr is not None and len(ti) > 60 and not headless:
        uu = UV[ti].reshape(-1, 2) - fr[0]
        if np.ptp(uu @ fr[1]) < 2.5 * np.ptp(uu @ fr[2]):
            info.append(None)      # a scalp cap (a square UV layout), not a card
            continue
    sig = 0.0
    if fr is not None:
        m0, a1, _ = fr
        Sv = ((UV[ti] - m0) @ a1).ravel()
        dvt = dist_v[T[ti]].ravel()
        lo_, hi_ = Sv < np.quantile(Sv, 0.2), Sv > np.quantile(Sv, 0.8)
        sig = float(np.nan_to_num(dvt[hi_].mean() - dvt[lo_].mean())) if hi_.any() and lo_.any() else 0.0   # > 0: root at low S
        if abs(sig) > 0.03:
            votes.append(np.sign(sig) * np.sign(a1[1] if abs(a1[1]) > abs(a1[0]) else a1[0]))
    info.append((ti, fr, sig))
vmaj = np.sign(np.sum(votes)) if votes else 1.0
print(f'UV votes: {len(votes)}, root at {"low" if vmaj > 0 else "high"} V for most cards')

strands = []
n_uv = n_geo = dropped = 0
for i, it in enumerate(info):
    if it is None:
        dropped += 1
        continue
    ti, fr, sig = it
    n = max(2, int(round(I_area[i] * dens * rng.uniform(0.8, 1.2))))
    if fr is not None:
        if ROOT_V and UV_AXIS == 'v':
            sg = 1.0 if ROOT_V == 'low' else -1.0
        elif abs(sig) > 0.03:
            sg = np.sign(sig)
        else:
            a1 = fr[1]
            sg = vmaj * np.sign(a1[1] if abs(a1[1]) > abs(a1[0]) else a1[0])
        new = strands_uv(ti, fr, sg if sg != 0 else 1.0, n)
        if len(new) < 0.3 * n:
            # UVs that don't cover the card (collection 01's are mostly junk)
            new = strands_geo(ti, n)
            n_geo += 1
        else:
            n_uv += 1
    else:
        new = strands_geo(ti, n)
        n_geo += 1
    strands += new
pts = np.array(strands, F)
tt = np.repeat(tt[None].astype(F), len(pts), 0)
print(f'cards {nI}: {n_uv} by UV, {n_geo} by shape, {dropped} dropped (face, scalp caps); strands {len(pts)} x {K}')
keep_tri = np.zeros(len(T), bool)
for it in info:
    if it is not None:
        keep_tri[it[0]] = True

# keep roots and strand points out of the skin too
flat = pts.reshape(-1, 3).astype(np.float64)
dd = skin(flat)
bad = dd < 0.006
flat[bad] += (0.006 - dd[bad])[:, None] * skin_grad(flat[bad])
pts = flat.reshape(pts.shape).astype(F)
# The undercoat: the cards themselves, pulled in toward the skin (by half
# their height above it) so the strands cover them; rendered dark and matte
# it hides the skin between strands.
Pu = P.copy()
du = skin(Pu)
Pu -= (0.5 * np.clip(du - 0.012, 0, None))[:, None] * skin_grad(Pu)
np.savez_compressed(dst, pts=pts, t=tt, cards=P[T[keep_tri]].astype(F), under=Pu[T[keep_tri]].astype(F),
                    fit=q, nasion=nasion, cx=cx)
