"""Groom a fitted haircut (fit_cards.py output) for the character:

- lift: push strands away from the skin by a factor of their height above
  it, more on top and at the front, for a fuller pompadour (roots stay put);
- drop strands that hang over the face (cards whose root end was guessed
  wrong) and strands rooted on the temple corners, which brought the
  hairline down to the brow tails;
- piecey ends: strands gather into pointed clumps toward their tips, with
  a little frizz and a few flyaways;
- collide strands with the skin (head, face, neck) and the ears, so layers
  slide over them instead of passing through.

python -I refine_strands.py <fit.npz> <out.npz> [lift] [temple_z] [side] [hang_z] [ears] [flare]

(side 0 keeps hair over the sides of the face: longer cuts such as a wolf
cut fall there on purpose. ears 0 turns collisions off. CLUMP=0 in the
environment turns the clumped ends off.)
"""
import os
import sys

import numpy as np

HERO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERO)
import figure as FG  # noqa: E402

F = np.float32
src, dst = sys.argv[1], sys.argv[2]
lift = float(sys.argv[3]) if len(sys.argv) > 3 else 1.35
temple_z = float(sys.argv[4]) if len(sys.argv) > 4 else 0.55
side_trim = (sys.argv[5] if len(sys.argv) > 5 else '1') != '0'
hang_z = float(sys.argv[6]) if len(sys.argv) > 6 else 0.50   # bangs may reach down to here
ears = (sys.argv[7] if len(sys.argv) > 7 else '1') != '0'
flare = float(sys.argv[8]) if len(sys.argv) > 8 else 1.0   # < 1 settles hair standing far off the head
d = dict(np.load(src, allow_pickle=False))
pts = d['pts'].astype(np.float64)
C, K, _ = pts.shape


def skin(P):
    return FG.skin(np.ascontiguousarray(P, F)).astype(np.float64)


def grad(P, e=0.004):
    g = np.zeros_like(P)
    for k in range(3):
        o = np.zeros(3)
        o[k] = e
        g[:, k] = (skin(P + o) - skin(P - o)) / (2 * e)
    return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)


flat = pts.reshape(-1, 3)
dd = np.maximum(skin(flat), 0)
g = grad(flat)
# more lift on top and at the front, none at the nape and sideburns
w = np.clip((flat[:, 2] - 0.25) / 0.5, 0, 1) * np.clip(0.6 - flat[:, 1] * 0.8, 0.3, 1.2)
flat = flat + ((lift - 1) * w * dd)[:, None] * g
# Settle: below the crown, hair more than 0.18 off the skin comes in by
# `flare` of the excess. GreedyEngine's layers flare out at the back, and our
# head's deeper fit (y scaled more than z) turned them nearly horizontal (ge2).
if flare < 1.0:
    d2 = np.maximum(skin(flat), 0)
    ex = np.clip(d2 - 0.18, 0, None) * (1 - flare) * np.clip((0.75 - flat[:, 2]) / 0.3, 0, 1)
    flat = flat - ex[:, None] * grad(flat)
pts = flat.reshape(C, K, 3)

# Bangs: shorten strands that come down over the face so they end at
# hang_z instead of dropping them (a wolf cut's fringe would go thin).
# The cut level varies per strand and across the forehead (curtain bangs:
# shorter in the middle, longer toward the temples): one level for all made
# a straight bowl-cut line (wolf2_07_1).
rng = np.random.default_rng(11)
ax = np.abs(pts[:, :, 0])
zc = (hang_z + 0.06 - 0.10 * np.clip((ax - 0.30) / 0.25, 0, 1)
      + rng.uniform(-0.06, 0.06, C)[:, None])
face = (pts[..., 1] < -0.70) & (pts[..., 2] < zc) & (ax < 0.62)
# Drop a strand only when it starts on the face or would be left a stub:
# GreedyEngine's bangs are short cards that lie on the forehead for most of
# their length, and dropping those left a bald parting (ge2).
first = np.where(face.any(1), np.argmax(face, 1), K)
hang = first < 4
cut = face.any(1) & ~hang
for i in np.nonzero(cut)[0]:
    last = int(first[i])
    seg = pts[i, :max(last, 2)]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(seg, axis=0), axis=1))])
    x = np.linspace(0, L[-1], K)
    pts[i] = np.stack([np.interp(x, L, seg[:, k]) for k in range(3)], -1)
# ---------------------------------------------------------------- ends
# Piecey ends. Cut layers ended in an even fringe of parallel tips, so their
# edges read as blunt ribbons (wolf_head34). Real layers end in pointed
# clumps: each strand gathers toward a nearby leader strand, by nothing at
# the root and up to CLUMP at the tip. A few flyaways stray off at the tips,
# and every strand gets a little frizz toward its end.
rng2 = np.random.default_rng(5)
tt = np.linspace(0, 1, K)
CLUMP = float(os.environ.get('CLUMP', '0.55'))
if CLUMP > 0:
    from scipy.spatial import cKDTree
    feat = pts[:, [K // 3, 2 * K // 3, K - 1]].reshape(C, 9)
    lead = rng2.choice(C, max(1, C // 28), replace=False)
    dl, which = cKDTree(feat[lead]).query(feat)
    near_lead = dl / np.sqrt(3) < 0.07            # don't pull strands across layers
    Lp = pts[lead[which]]
    wc = CLUMP * tt[None] ** 1.6 * rng2.uniform(0.6, 1.0, C)[:, None] * near_lead[:, None]
    pts = pts + wc[..., None] * (Lp - pts)
    print(f'clumps: {len(lead)} leaders, {near_lead.mean():.0%} of strands gathered')
seglen = np.linalg.norm(np.diff(pts, axis=1), axis=2).sum(1)
fz = rng2.normal(0, 1, (C, 3))[:, None, :] * np.sin(tt[None, :, None] * rng2.uniform(4, 9, (C, 1, 1)) + rng2.uniform(0, 6.3, (C, 1, 1)))
pts = pts + fz * (0.05 * seglen)[:, None, None] * 0.12 * tt[None, :, None] ** 2
# Flyaways curve off the layer (straight ones read as scratches across it:
# edge_zoom): a bend one way that grows toward the tip, plus an arc.
fly = rng2.random(C) < 0.012
if fly.any():
    nf = fly.sum()
    d1, d2 = rng2.normal(0, 1, (nf, 3)), rng2.normal(0, 1, (nf, 3))
    d1 /= np.linalg.norm(d1, axis=1, keepdims=True)
    d2 /= np.linalg.norm(d2, axis=1, keepdims=True)
    amp = (rng2.uniform(0.06, 0.16, nf) * seglen[fly])[:, None, None]
    pts[fly] += amp * (tt[None, :, None] ** 2.2 * d1[:, None] + 0.6 * np.sin(np.pi * tt)[None, :, None] ** 2 * tt[None, :, None] * d2[:, None])
print(f'ends: frizz on all, {fly.sum()} flyaways')

# ---------------------------------------------------------------- collisions
# Every strand is walked from root to tip and kept outside the skin (head,
# face, neck) and the ears. A point that lands inside is pushed out along
# the surface gradient and its segment re-measured from the point before it,
# so the strand slides over the surface instead of piling up on it; a
# little pull back toward the groomed shape lets it settle once past.
# The ears get their own, wider margin (EAR_M): the asset's hair was shaped
# round small flat ears, and ours are big plates standing off the head, so
# layers went straight through them (final_wolf head34).
# The skin is sampled once onto a grid (cached by figure.py's contents):
# the analytic skin costs seconds per call, and the walk needs it at every
# strand point several times per step.
EAR_M = 0.016
SKIN_M = 0.008
GN = 220
GLO, GHI = np.array([-1.5, -1.6, -1.4]), np.array([1.5, 1.7, 1.6])


def skin_grid():
    import hashlib
    h = hashlib.sha1()
    for f in ('figure.py', 'sdf.py'):
        h.update(open(os.path.join(HERO, f), 'rb').read())
    cache = os.path.join(os.path.dirname(os.path.abspath(dst)), f'skin_grid_{GN}_{h.hexdigest()[:12]}.npy')
    if os.path.exists(cache):
        return np.load(cache)
    ax = [np.linspace(GLO[k], GHI[k], GN) for k in range(3)]
    Yg, Zg = np.meshgrid(ax[1], ax[2], indexing='ij')
    G = np.empty((GN, GN, GN), F)
    for i, x in enumerate(ax[0]):
        P = np.stack([np.full(Yg.size, x), Yg.ravel(), Zg.ravel()], 1).astype(F)
        G[i] = FG.skin(P).reshape(GN, GN)
    np.save(cache, G)
    return G


if ears:
    from scipy.ndimage import map_coordinates
    G = skin_grid()
    cell = (GHI - GLO) / (GN - 1)

    def skin_g(X):
        idx = ((X - GLO) / cell).T
        return map_coordinates(G, idx, order=1, mode='nearest').astype(np.float64)

    def skin_gg(X):
        g = np.zeros_like(X)
        for k in range(3):
            o = np.zeros(3)
            o[k] = cell[k]
            g[:, k] = skin_g(X + o) - skin_g(X - o)
        return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)

    def ear(P):
        return FG._ear(FG.S.mirror_x(np.ascontiguousarray(P, F))).astype(np.float64) - EAR_M

    def ear_grad(P, e=0.003):
        g = np.zeros_like(P)
        for k in range(3):
            o = np.zeros(3)
            o[k] = e
            g[:, k] = (ear(P + o) - ear(P - o)) / (2 * e)
        return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)

    def collide(X):
        """Distance to the nearest collider (negative inside) and its outward direction."""
        dq = skin_g(X) - SKIN_M
        gq = None
        ne = ((np.abs(X[:, 0]) > 0.45) & (X[:, 1] > -0.30) & (X[:, 1] < 0.60)
              & (X[:, 2] > -0.80) & (X[:, 2] < 0.40))
        if ne.any():
            de = ear(X[ne])
            sub = np.nonzero(ne)[0][de < dq[ne]]
            dq[sub] = de[de < dq[ne]]
            return dq, sub
        return dq, np.zeros(0, int)

    def push_dir(X, sub_ear_mask):
        g = skin_gg(X)
        if sub_ear_mask.any():
            g[sub_ear_mask] = ear_grad(X[sub_ear_mask])
        return g

    O = pts.copy()
    Pw = O.copy()
    seg = np.linalg.norm(np.diff(O, axis=1), axis=2)
    hit = np.zeros(C, bool)
    for k in range(1, K):
        q = Pw[:, k - 1] + (O[:, k] - O[:, k - 1])
        q += 0.15 * (O[:, k] - q)
        for _ in range(4):
            dq, sub = collide(q)
            bad = dq < 0
            if not bad.any():
                break
            hit |= bad
            em = np.zeros(C, bool)
            em[sub] = True
            bi = np.nonzero(bad)[0]
            q[bi] -= dq[bi, None] * push_dir(q[bi], em[bi])
            v = q[bi] - Pw[bi, k - 1]
            q[bi] = Pw[bi, k - 1] + v * (seg[bi, k - 1] / (np.linalg.norm(v, axis=1) + 1e-9))[:, None]
        Pw[:, k] = q
    pts = Pw
    dq, _ = collide(pts.reshape(-1, 3))
    print(f'collisions: {hit.sum()} strands slid over skin or ears, {(dq < -0.004).sum()} points still inside')

root = pts[:, 0]
temple = (root[:, 1] < -0.42) & (root[:, 2] < temple_z) & (np.abs(root[:, 0]) > 0.28)
# Sideburns that reach forward over the temple toward the eye: our cartoon
# face is wider there than the asset's head (a dark mask beside each eye,
# ref2_07_8). Keep sideburns only just in front of the ear.
side = (pts[..., 1] < -0.22) & (pts[..., 2] < 0.62) & (np.abs(pts[..., 0]) > 0.3)
if side_trim:
    temple |= side.mean(1) > 0.2
keep = ~hang & ~temple
print(f'strands {C}: shortened {cut.sum()} bangs, dropped {hang.sum()} hanging over the face, {(temple & ~hang).sum()} on the temple corners')
d['pts'] = pts[keep].astype(F)
d['t'] = d['t'][keep]
np.savez_compressed(dst, **d)
