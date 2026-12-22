"""
The hero figure, as signed distance functions (see sdf.py).

Modelled in HEAD UNITS: chin at z = -1, crown (skin, not hair) at z = +1, the
head centred on x = 0, facing -Y (Blender's front view). +X is the figure's
own left. build_hero.py scales the result to a 15 cm collectible.

Every part is its own function so it can be meshed, shaded and pivoted on its
own: skin, eyes, teeth, hair, brows, moustache, goatee, sweater, trousers,
shoes.
Features that come in pairs are written once for the +X side and evaluated on
mirror_x(p).
"""

from __future__ import annotations

import numpy as np

import sdf as S

F = np.float32

# ---------------------------------------------------------------- layout
# Where the features go comes from the original clip. solve_landmarks.py
# triangulates landmarks picked in three of its frames (front, three-quarter,
# profile) into 3D, in these units, with the eye fronts pinned at x +/-0.33,
# y -0.70, z 0.03 and the front camera 6 degrees below the eyes (that stands
# the head up with the bowl of the ear level with the lower lid):
#
#   nose tip       ( 0,     -1.136, -0.349)
#   mouth          ( 0,     -0.845, -0.589)   middle of the opening, at the lips
#   mouth corner   (+-0.312, -0.602, -0.497)
#   chin           ( 0,     -0.780, -0.921)   skin under the goatee
#   ear bowl       (+-0.764,  0.248, -0.144)
#   ear top        (+-0.856,  0.197,  0.101)
#   ear bottom     (+-0.660,  0.262, -0.410)
#
# The outline of the face is read off the frames the same way: the face is
# +/-0.65 wide from the temples down past the ears, then narrows in a straight
# V (+/-0.585 at z -0.5, +/-0.42 at z -0.75) to a small pointed chin, and in
# profile the forehead stands at y -0.94, the bridge of the nose at -0.90, the
# lips at -0.86, the chin at -0.83, with the long nose well past all of them.

# ------------------------------------------------------------------ eyes
EYE_C = np.array([0.315, -0.490, 0.030], F)   # +X eye centre; the other is mirrored
EYE_R = 0.210                                 # front of the eyeball at y -0.70
IRIS_DEG = 28.5                               # iris ~0.20 across, over half the opening
PUPIL_DEG = 12.4
CORNEA_BULGE = 0.022                          # the clear dome over the iris, proud of the eyeball
LID_GAP = 0.003                               # eyeball to inner lid surface (0.006 before the lids
                                              # were laid flush onto the eye)
LID_T = 0.032                                 # lid thickness (0.055 was heavy and puffy: the user asked
                                              # for thinner lids with less bulge)
R_MID = EYE_R + LID_GAP + LID_T * 0.5

# The eye opening is drawn in angles round the eye (degrees): phi across
# (negative = toward the nose), theta up. The original's eyes are round and
# wide open (about 0.38 across and 0.27 tall from the front) and wrap round
# the side of the eyeball: from the side the white shows 0.23 behind the
# cornea, so the outer corner was a little past the eyeball's side (92). But
# from the front that put the outer edge of the white at the eyeball's own
# silhouette, the ball showing its edge inside a cup of lid (the user: "a
# pocket between the eyeball and eye lid"). At 80 the lid, not the ball's
# edge, bounds the white in front; from the side ~0.04 less white shows.
EYE_OPEN = dict(
    phi_in=-50.0, phi_out=80.0,               # inner and outer corners
    theta_in=-2.0, theta_out=-8.0,            # corner heights (the outer one droops)
    top=36.0, top_at=-4.0,                    # upper lid apex: resting on the iris
    bot=-40.0, bot_at=20.0,                   # lower lid low point and where it is
    fullness=0.9,                             # the inner half narrows into the corner instead of
                                              # ending in a wide slot under the brow (0.55 did)
    fullness_out=0.40,                        # the outer half fuller: from the side the original
                                              # shows a round window of white, not a lemon (0.40 with
                                              # the corner at 98 made goggle frames in front, clay23)
    fullness_bot=1.3,                         # the lower lid's inner half rises sooner, so in
                                              # profile it curves up at the front instead of
                                              # leaving a point of white there
)

# ------------------------------------------------------------------ nose
# Ski-slope: a narrow bridge running straight out of the forehead, scooped a
# little, steepening into a round upturned tip of two lobes.
NOSE_RIDGE = [(0.0, -0.828, 0.160), (0.0, -0.868, -0.020), (0.0, -0.965, -0.190), (0.0, -1.015, -0.300)]

# ----------------------------------------------------------------- mouth
# An open grin: a crescent opening that wraps round the muzzle, upper teeth
# showing, a full lower lip and a thin upper one under the moustache. The
# mouth is laid out round a vertical axis behind it (MOUTH_AXIS, y): s runs
# -1..1 corner to corner as an angle round that axis, so the opening, lips
# and teeth all follow the curve of the muzzle and the opening is cut square
# to its surface.
MOUTH_AXIS = -0.45
MOUTH_W = 0.31                                # half-width, corner to corner
_R0, _RC = 0.402, 0.3449                      # radius from the axis: middle, corners
MOUTH_A = float(np.degrees(np.arctan2(MOUTH_W, MOUTH_AXIS + 0.602)))   # corners at y -0.602
MOUTH_END = 0.90                              # s where the lips meet: the visible corner


def _mouth_coords(p):
    """(s, radius from the mouth axis) of points p."""
    x, dy = p[:, 0], -(p[:, 1] - F(MOUTH_AXIS))
    a = np.degrees(np.arctan2(x, dy))
    return (a / F(MOUTH_A)).astype(F), np.sqrt(x * x + dy * dy).astype(F)


_LIP = {}


def _lip_r(s):
    """Radius (from the axis) of the front of the lips.

    Read off the face's own surface (the shell) along the mouth line, so the
    lips, the opening and the teeth sit on the face however the cheeks are
    shaped. A fixed curve here (the old _R0 to _RC parabola) ended up 0.05 to
    0.12 behind the cheeks at the corners, so the opening cut a raw groove
    into the cheek in front of lips nobody could see. The middle is held at
    _R0, where the landmarks put the front of the lips."""
    if 'r' not in _LIP:
        ss = np.linspace(-1.1, 1.1, 45).astype(F)
        sc = np.clip(ss, -1.0, 1.0)
        z = (_mouth_top(sc) + _mouth_bot(sc)) * F(0.5)
        rs = np.linspace(0.2, 0.75, 1101).astype(F)
        a = np.radians(F(MOUTH_A) * ss)
        P = np.stack([rs[None, :] * np.sin(a)[:, None],
                      F(MOUTH_AXIS) - rs[None, :] * np.cos(a)[:, None],
                      np.broadcast_to(z[:, None], (len(ss), len(rs)))], -1).reshape(-1, 3).astype(F)
        d = _masses(P, S.mirror_x(P)).reshape(len(ss), len(rs))
        R = np.empty(len(ss), F)
        for k, row in enumerate(d):
            i = np.where((row[:-1] < 0) & (row[1:] >= 0))[0][-1]
            R[k] = rs[i] + row[i] / (row[i] - row[i + 1]) * (rs[i + 1] - rs[i])
        _LIP['s'], _LIP['r'] = ss, R - (R[len(R) // 2] - F(_R0))
    return np.interp(s, _LIP['s'], _LIP['r']).astype(F)


def _mouth_top(s):
    """Height (z) of the upper edge of the opening."""
    return F(-0.501) + F(0.040) * s * s


def _mouth_bot(s):
    """Height (z) of the lower edge of the opening."""
    return F(-0.645) + F(0.184) * s * s


def _mouth_point(s, dr, z):
    """Points at s, dr in front of the lips' surface, height z."""
    a = np.radians(F(MOUTH_A) * s)
    r = _lip_r(s) + dr
    return np.stack([r * np.sin(a), F(MOUTH_AXIS) - r * np.cos(a), z], -1).astype(F)


def _lip_front(x):
    """Depth (y) of the front of the lips at x (for landmarks)."""
    s = np.clip(np.asarray(x, F) / F(MOUTH_W), -1, 1)
    return _mouth_point(np.atleast_1d(s), F(0.0), np.zeros(np.size(s), F))[:, 1]


def _eye_frame(m):
    """Points relative to the +X eye centre."""
    return m - EYE_C


def _eye_angles(q):
    horiz = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2)
    phi = np.degrees(np.arctan2(q[:, 0], -q[:, 1]))
    theta = np.degrees(np.arctan2(q[:, 2], horiz))
    return phi.astype(F), theta.astype(F)


def _lid_curve(phi, peak, at, o, full_in=None):
    """Height (theta) of one lid edge across the opening. full_in overrides
    the inner half's fullness (the lower lid's own, see EYE_OPEN)."""
    w = np.where(phi < at, at - o['phi_in'], o['phi_out'] - at)
    t = np.clip((phi - at) / w, -1.0, 1.0)
    base = o['theta_in'] + (o['theta_out'] - o['theta_in']) * (phi - o['phi_in']) / (o['phi_out'] - o['phi_in'])
    # cos(pi/2) is a hair below zero in float32, and a fractional power of a
    # negative number is NaN, which would poison every smin downstream.
    full = np.where(phi < at, F(o['fullness'] if full_in is None else full_in), F(o.get('fullness_out', o['fullness'])))
    bump = np.maximum(np.cos(t * np.pi / 2), 0.0) ** full
    return base + (peak - base) * bump


def _opening(q, o=EYE_OPEN):
    """Angular distance outside the opening (negative inside), in scene units
    at the lid's radius."""
    phi, theta = _eye_angles(q)
    tu = _lid_curve(phi, o['top'], o['top_at'], o)
    tl = _lid_curve(phi, o['bot'], o['bot_at'], o, o.get('fullness_bot'))
    d = np.maximum(theta - tu, tl - theta)
    d = np.where(phi < o['phi_in'], np.maximum(d, o['phi_in'] - phi), d)
    d = np.where(phi > o['phi_out'], np.maximum(d, phi - o['phi_out']), d)
    return (np.radians(d) * F(R_MID)).astype(F)


def _aperture(q):
    """What the eye looks out through: the opening, from the eyeball out to a
    little past the lids. Whatever the face puts in here is carved away, so
    the lids are the only thing framing the eye. (Bounded in depth: with the
    opening wrapping round to the side, an open cone would tunnel out through
    the temple.)"""
    r = S.length(q)
    # Toward each corner the cut reaches less far out: the opening's wedge tip
    # (rounded by the k=0.04 subtraction) otherwise grooves a 0.10 deep line
    # out of the corner past the lids, a crease with a speck of eyeball in it.
    phi, _ = _eye_angles(q)
    o = EYE_OPEN
    # A 12-degree ramp to nothing left the lids ending in a squared step
    # (clay25); a 25-degree smoothstep that keeps 0.035 of reach does not.
    w = np.clip((o['phi_out'] - phi) / F(25.0), 0.0, 1.0) * np.clip((phi - o['phi_in']) / F(25.0), 0.0, 1.0)
    w = w * w * (F(3.0) - F(2.0) * w)
    # The outer reach is rounded into the opening's edge (smax): a hard max left
    # the rim of the cut as a sharp ring, and past the outer corner, where the
    # temple sits at lid level, that ring showed on the face as an arc beside
    # the eye (clay34).
    cut = np.maximum(_opening(q), F(EYE_R + LID_GAP) - r)
    return S.smax(cut, r - (F(R_MID + 0.035) + F(0.065) * w), 0.04)


LID_BEAD = (0.008, 0.009)   # radius of the rolled margin of the upper and lower lid: now only a
                            # rounded lip on the thin lid edge (LID_EDGE). Round 03's thick rolls
                            # (0.034, 0.046), thinned to (0.016, 0.021) at the user's asking, still
                            # stood beside the eye as a tube with a dark crease under it
LID_BEAD_OUT = (0.0, 0.0)  # how much further out from the eyeball each rim's core runs at mid-lid
                            # (a fatter rim has to move out, or its inner side would cut into the
                            # eyeball); this bowing out read as bulge
LID_REST = 0.002            # gap between each rim's inner side and the eyeball: the margins rest on
                            # the eye, so the lid meets it flush (centred a fixed distance out, the
                            # thinner rims stood 0.010-0.015 off it, a dark groove round the eye)
LID_KNOT = (0.0, 0.0)       # extra rim radius at the outer corner, upper and lower. With the opening
                            # wrapping past the eyeball's side (phi_out 92), from the front everything
                            # past ~65 degrees out was a window behind the eyeball into the socket; a
                            # knot (0.020, 0.024) hid it but stood as a ring round the eye. With the
                            # corner at 80 and the lid laid on the eye there is no window to hide
LIDS_K = 0.05               # blend of the lids into the face round them (0.045 left a hard ring
                            # where the lid shell meets the cheek, a bag under each eye)
LID_BEAD_K = 0.012          # blend of the rims into the lids: a fat rim standing proud needs a
                            # wider fillet, or the fold under it is a jagged crease (clay30); 0.035
                            # with the thinner rims would smear them flat


def _rims(o=EYE_OPEN):
    """Centrelines of the upper and lower lid rims (relative to EYE_C) and
    the bulge weight w along them (0 at the corners, 1 mid-lid)."""
    # Samples crowd toward the corners (cosine spacing), where the lid curves
    # turn steeply into the rounded ends: 25 even samples turned 26 degrees at
    # the last joint, a facet that read as a jagged line along the lower lid
    # (clay34). Now no joint turns more than ~10 degrees, and the joints are
    # blended (k in _lid_beads).
    u = _rim_u()
    ph = (o['phi_in'] + (o['phi_out'] - o['phi_in']) * u).astype(F)
    w = np.sin(np.pi * u).astype(F)

    def curve(theta, rc):
        th, pp = np.radians(theta), np.radians(ph)
        return np.stack([rc * np.cos(th) * np.sin(pp), -rc * np.cos(th) * np.cos(pp), rc * np.sin(th)], -1).astype(F)

    au, al = _rim_radii(u, w)
    # Each rim rests on the eyeball (its inner side LID_REST off it), moving
    # out a little more with its bulge toward the middle of the lid (w).
    ruc = (F(EYE_R + LID_REST) + au + F(LID_BEAD_OUT[0]) * w).astype(F)
    rlc = (F(EYE_R + LID_REST) + al + F(LID_BEAD_OUT[1]) * w).astype(F)
    upper = curve(_lid_curve(ph, o['top'], o['top_at'], o) + np.degrees(LID_BEAD[0] / ruc) * w, ruc)
    lower = curve(_lid_curve(ph, o['bot'], o['bot_at'], o, o.get('fullness_bot')) - np.degrees(LID_BEAD[1] / rlc) * w, rlc)
    return upper, lower, w


def _rim_u(n=49):
    # Samples crowd toward the corners (cosine spacing); see _rims.
    return ((1.0 - np.cos(np.linspace(0.0, np.pi, n))) * 0.5).astype(F)


def _rim_radii(u, w):
    """Radius of the upper and lower rim along them (u 0 inner corner, 1
    outer): thinner toward the corners, swelling into the outer knot."""
    k = np.clip((u - F(0.72)) / F(0.28), 0.0, 1.0)
    k = (k * k * (F(3.0) - F(2.0) * k)).astype(F)
    return tuple(((F(0.7) + F(0.3) * w) * F(r) + F(kn) * k).astype(F) for r, kn in zip(LID_BEAD, LID_KNOT))


def _lid_beads(q, o=EYE_OPEN):
    """The rolled margins of the lids. The original's lids end in a thick
    round rim, not a cut edge, and the two rims meet in a rounded knot at each
    corner. Each runs just outside the opening (offset by its own radius, so
    the eye shows as much as before) and closes onto the corner tip."""
    r = S.length(q)
    near = r < F(R_MID + 0.13)      # past this the beads are >0.05 away: no effect on any blend
    out = np.full(len(q), F(1.0))
    if not near.any():
        return out
    upper, lower, w = _rims(o)
    au, al = _rim_radii(_rim_u(len(w)), w)
    qq = q[near]
    # The two rims meet in a blended knot (smin): a plain union left a crease
    # across the corner where one rim runs into the other.
    out[near] = S.smin(S.tube(qq, upper, au, k=0.01), S.tube(qq, lower, al, k=0.01), 0.02)
    return out


LASH_N = 22


def _lash_paths_at(rim, u):
    """Upper-lash paths (relative to EYE_C, the +X eye) at rim parameters
    `rim` (0 inner corner, 1 outer, along the upper rim), with u (0 to 1)
    their place in the fringe: longer and swept further out toward the
    outer corner."""
    upper, _, w = _rims()
    au = _rim_radii(_rim_u(len(w)), w)[0]
    n = len(upper)
    idx = np.asarray(rim, F) * (n - 1)
    lo = np.minimum(np.floor(idx).astype(int), n - 2)
    f = (idx - lo).astype(F)[:, None]
    c = upper[lo] * (1 - f) + upper[lo + 1] * f
    ww = (w[lo] * (1 - f[:, 0]) + w[lo + 1] * f[:, 0]).astype(F)
    up = np.array([0.0, 0.0, 1.0], F)

    def unit(a):
        return (a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)).astype(F)

    # Root on the lid margin: the rim's lower front, where the lid meets
    # the eye, a little inside its surface. On the upper rim 'radial' points
    # up as much as forward, so the margin is down the eyeball from the rim
    # core (down_t, the downward tangent of the sphere there); rooted along
    # radial they grew out of the top of the lid roll, ~0.05 above the
    # opening (look13/14).
    radial = unit(c)
    rr = (au[lo] * (1 - f[:, 0]) + au[lo + 1] * f[:, 0])[:, None]
    down_t = unit(-up[None] + radial[:, 2:3] * radial)
    roots = c + unit(radial * 0.55 + down_t * 0.75) * rr * F(0.85)
    # Out along the skin's normal at the margin, then curling up: going
    # out radially they slid along the lid roll's surface and the inner
    # ones never left the skin. The lid's blend into the face thickens the
    # margin past the bead radius: each root sits a fixed 0.004 under the
    # actual skin (0.013-0.022 under buried the first third of every lash).
    nrm = _skin_n(roots + EYE_C)
    roots = (roots + nrm * (-skin(roots + EYE_C) - F(0.004))[:, None]).astype(F)
    u = np.asarray(u, F)
    L = (F(0.040) + F(0.034) * u)[:, None]
    out_dir = unit(nrm + np.array([0.15, 0.0, 0.0], F)[None] * u[:, None])
    p1 = roots + out_dir * L * F(0.45) + up * L * F(0.15)
    p2 = roots + out_dir * L * F(0.60) + up * L * F(0.85)
    return [S.bezier([roots[k], p1[k], p2[k]], 10) for k in range(len(roots))]


def _lower_lash_paths_at(rim, u):
    """Lower-lash paths (relative to EYE_C, the +X eye) at rim parameters
    `rim` along the lower rim: rooted on its margin, up the eyeball from the
    rim core, out along the skin's normal and curving down, a third the
    length of the upper ones, longest toward the outer corner."""
    _, lower, w = _rims()
    al = _rim_radii(_rim_u(len(w)), w)[1]
    n = len(lower)
    idx = np.asarray(rim, F) * (n - 1)
    lo = np.minimum(np.floor(idx).astype(int), n - 2)
    f = (idx - lo).astype(F)[:, None]
    c = lower[lo] * (1 - f) + lower[lo + 1] * f
    up = np.array([0.0, 0.0, 1.0], F)

    def unit(a):
        return (a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)).astype(F)

    radial = unit(c)
    rr = (al[lo] * (1 - f[:, 0]) + al[lo + 1] * f[:, 0])[:, None]
    up_t = unit(up[None] - radial[:, 2:3] * radial)
    roots = c + unit(radial * 0.55 + up_t * 0.75) * rr * F(0.85)
    nrm = _skin_n(roots + EYE_C)
    roots = (roots + nrm * (-skin(roots + EYE_C) - F(0.003))[:, None]).astype(F)
    u = np.asarray(u, F)
    # Mostly out along the skin's normal, tilted down, then curving down:
    # along the bare normal (which faces up toward the eye at the lower
    # margin) the lashes rose in front of the eye; aimed out from the
    # eyeball's centre they lay along the lid. These settings came from a
    # small search: tips about 0.008 off the skin and 0.004 below the roots,
    # 0.015 clear of the eyeball.
    L = (F(0.015) + F(0.012) * u)[:, None]
    out_dir = unit(unit(roots) * 0.1 + nrm * 0.9 - up * 0.2 + np.array([0.15, 0.0, 0.0], F)[None] * u[:, None])
    p1 = roots + out_dir * L * F(0.70)
    p2 = roots + out_dir * L * F(0.95) - up * L * F(0.35)
    return [S.bezier([roots[k], p1[k], p2[k]], 8) for k in range(len(roots))]


def lower_lash_strands(rng, n=80, group=3):
    """Both eyes' lower lashes: sparse and short, none at the inner corner,
    more toward the outer, in small groups. Returns (C, S, 3) in head space."""
    s = rng.random(n * 6).astype(F)
    dens = smoothstep(0.1, 0.5, s) * (1 - 0.6 * smoothstep(0.85, 1.0, s))
    s = np.sort(s[rng.random(len(s)) < dens][:n])
    rim = np.interp(s, [0, 1], [0.12, 0.95]).astype(F)
    paths = np.stack(_lower_lash_paths_at(rim, s)).astype(F)
    C, Sn, _ = paths.shape
    t = np.linspace(0, 1, Sn, dtype=F)[None, :, None]
    k = rng.uniform(0.7, 1.1, C).astype(F)[:, None, None]
    P = paths[:, :1] + (paths - paths[:, :1]) * k
    L = np.linalg.norm(np.diff(paths, axis=1), axis=2).sum(1)[:, None, None]
    P = P + rng.normal(0, 1, (C, 1, 3)).astype(F) * F(0.08) * L * t ** 1.5
    g = np.arange(C) // group
    for gi in np.unique(g):
        m = g == gi
        P[m] = P[m] + (P[m].mean(0, keepdims=True) - P[m]) * (F(0.4) * t[0] ** 2)
    P = (P + EYE_C).astype(F)
    Q = P.copy()
    Q[:, :, 0] *= -1
    return np.concatenate([P, Q])


def _margin(rim, lower=False, depth=0.004):
    """Lash roots on the upper or lower lid margin at rim parameters `rim`
    (relative to EYE_C, the +X eye): on the margin, the side of the rim
    toward the eyeball's front, `depth` under the actual skin. Returns
    (roots, skin normal, rim tangent toward the outer corner)."""
    upper_c, lower_c, w = _rims()
    rad = _rim_radii(_rim_u(len(w)), w)[1 if lower else 0]
    curve = lower_c if lower else upper_c
    n = len(curve)
    idx = np.asarray(rim, F) * (n - 1)
    lo = np.minimum(np.floor(idx).astype(int), n - 2)
    f = (idx - lo).astype(F)[:, None]
    c = curve[lo] * (1 - f) + curve[lo + 1] * f
    tang = curve[lo + 1] - curve[lo]
    tang = tang / np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
    up = np.array([0.0, 0.0, 1.0], F)
    radial = c / np.linalg.norm(c, axis=1, keepdims=True)
    v_t = (up[None] if lower else -up[None]) - radial[:, 2:3] * radial
    v_t = v_t / np.linalg.norm(v_t, axis=1, keepdims=True)
    rr = (rad[lo] * (1 - f[:, 0]) + rad[lo + 1] * f[:, 0])[:, None]
    roots = c + (radial * 0.55 + v_t * 0.75) / np.linalg.norm(radial * 0.55 + v_t * 0.75, axis=1, keepdims=True) * rr * F(0.85)
    nrm = _skin_n(roots + EYE_C)
    roots = roots + nrm * (-skin(roots + EYE_C) - F(depth))[:, None]
    return roots.astype(F), nrm.astype(F), tang.astype(F)


def _unit(a):
    return (a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)).astype(F)


def _arc(roots, d0, bend, L, theta, n, gamma=1.0):
    """Hairs leaving `roots` along d0 and turning toward `bend` (unit, normal
    to d0) through theta radians by the tip, length L: the curl of a lash.
    gamma > 1 keeps the base straighter and curls the tip more."""
    t = np.linspace(0.0, 1.0, n, dtype=F)
    ang = theta[:, None] * t[None] ** F(gamma)
    d = np.cos(ang)[..., None] * d0[:, None] + np.sin(ang)[..., None] * bend[:, None]
    seg = (L / F(n - 1))[:, None, None] * d[:, :-1]
    P = np.concatenate([roots[:, None], roots[:, None] + np.cumsum(seg, axis=1)], 1)
    return P.astype(F)


def _keep_off(P, gap=0.0025, iters=3):
    """Pushes lash points (head-space, (C, S, 3)) out of the skin and the
    eyeball, keeping the roots: a lash that dips into the lid would vanish
    there."""
    C, Sn, _ = P.shape
    Q = P[:, 2:].reshape(-1, 3).copy()
    for _ in range(iters):
        d = skin(Q)
        bad = d < F(gap)
        if bad.any():
            g = S.gradient(skin, Q[bad], F(0.002))
            g = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
            Q[bad] = Q[bad] + g * (F(gap) - d[bad])[:, None]
        m = Q - EYE_C                      # (the +X eye's lashes, before mirroring)
        r = np.linalg.norm(m, axis=1)
        inside = r < F(EYE_R + gap)
        if inside.any():
            Q[inside] = EYE_C + m[inside] / r[inside, None] * F(EYE_R + gap)
    P = P.copy()
    P[:, 2:] = Q.reshape(C, Sn - 2, 3)
    return P


def _mirror_eyes(P):
    Q = P.copy()
    Q[:, :, 0] *= -1
    return np.concatenate([P, Q])


def _gather(P, rng, sizes=(2, 4), pull=0.3):
    """Neighbouring hairs (P sorted along the lid) drawn together toward
    their tips in small loose groups of random size: lashes meet in little
    Vs, never in a regular comb."""
    C = len(P)
    t = np.linspace(0, 1, P.shape[1], dtype=F)[None, :, None] ** 2
    i = 0
    while i < C:
        g = int(rng.integers(sizes[0], sizes[1] + 1))
        sl = slice(i, min(i + g, C))
        P[sl] = P[sl] + (P[sl].mean(0, keepdims=True) - P[sl]) * (F(pull) * float(rng.uniform(0.4, 1.0)) * t)
        i += g
    return P


# Real lashes (lash_strands_real), from anatomy references and macro photos
# (StatPearls "Anatomy, Head and Neck: Eyelash"; Wikimedia Commons "Human
# eye, lateral view" and "Close up shot of the human eye, 9 August 2024"):
#   - 90-160 upper lashes in 2-3 staggered rows, 75-80 lower;
#   - upper 7-10 mm, lower 5-6 mm; on this eye (EYE_R 0.21 for a ~12 mm
#     real eyeball, so ~0.0175 per mm) scaled down a little to suit the face;
#   - they leave the margin forward and a little down, then curl up in one
#     even arc; from the front they fan out like rays from the pupil, the
#     outer third sweeping well outward; lengths vary a lot (short new
#     hairs among the long), neighbours cross and meet in loose Vs;
#   - lower lashes leave from the margin's outer edge (a pink rim of lid
#     between them and the white), point down and out with a slight
#     downward curve, sparser and finer, none at the inner corner.
# Tuned on renders (r5): 130 upper lashes left the lash line faint at head
# distance; more short new hairs (30%) darken the roots without a longer
# fringe. 80 lower lashes at 0.034-0.068 read as mascara from the front.
LASH_REAL = dict(n=190, rows=3, L=(0.050, 0.118, 0.085), curl=(40.0, 72.0), fan=(-0.30, 0.95), short=0.30, lift=16.0, cross=0.16)
LOWER_REAL = dict(n=65, L=(0.028, 0.056), curl=(8.0, 30.0), fan=(-0.15, 0.75), short=0.2)


def lash_strands_real(rng, n=None, steps=14):
    """Both eyes' upper lashes as real lashes (see LASH_REAL's note).
    Returns (C, S, 3) in head space."""
    o = LASH_REAL
    n = n or o['n']
    s = rng.random(n * 6).astype(F)
    dens = smoothstep(0.0, 0.25, s) * (1 - 0.6 * smoothstep(0.9, 1.0, s))
    s = np.sort(s[rng.random(len(s)) < dens][:n])
    rim = np.interp(s, [0, 1], [0.08, 0.97]).astype(F)
    row = rng.integers(0, o['rows'], len(s))
    roots, nrm, tang = _margin(rim, depth=0.004)
    # Rows: across the margin strip, each a little further back on the lid.
    across = _unit(np.cross(tang, nrm))
    roots = roots + across * ((row - (o['rows'] - 1) / 2) * F(0.0018))[:, None]
    up = np.array([0.0, 0.0, 1.0], F)
    fwd = np.array([0.0, -1.0, 0.0], F)
    # Out of the margin forward and a touch down, fanned along the lid
    # (inward at the inner end, well outward at the outer), each a little
    # off its neighbours so they cross.
    fan = (F(o['fan'][0]) + F(o['fan'][1] - o['fan'][0]) * smoothstep(0.15, 1.0, s) ** 1.3).astype(F)
    yaw = (fan + rng.normal(0, o['cross'], len(s)).astype(F))[:, None]
    # Leaving about level (lift degrees above), as in the lateral photo:
    # along the margin's normal (forward and down) they ran at the camera
    # and barely rose above the lid from the front.
    al = np.radians(F(o['lift']))
    d0 = _unit(nrm * 0.25 + fwd * F(np.cos(al)) + up * F(np.sin(al)) + tang * yaw * 0.6)
    bend = up[None] + tang * yaw * 0.9
    bend = _unit(bend - (bend * d0).sum(1, keepdims=True) * d0)
    # Longest from the middle to two thirds out, shorter at both ends; each
    # hair 0.7-1.1 of that, and some new short ones.
    L0, L1, L2 = o['L']
    prof = L0 + (L1 - L0) * smoothstep(0.0, 0.55, s) - (L1 - L2) * smoothstep(0.8, 1.0, s)
    k = rng.uniform(0.7, 1.1, len(s)).astype(F)
    k = np.where(rng.random(len(s)) < o['short'], rng.uniform(0.3, 0.6, len(s)).astype(F), k)
    L = (prof * k).astype(F)
    c0, c1 = o['curl']
    theta = np.radians(F(c0) + F(c1 - c0) * np.sin(np.pi * np.clip(s * 1.1, 0, 1)) + rng.normal(0, 8, len(s)).astype(F)).astype(F)
    P = _arc(roots, d0, bend, L, theta, steps, gamma=1.1)
    # A slight waver along each hair.
    t = np.linspace(0, 1, steps, dtype=F)[None, :, None]
    P = P + rng.normal(0, 1, (len(s), 1, 3)).astype(F) * (F(0.035) * L[:, None, None]) * np.sin(np.pi * t) * t
    # (Groups of 2-4 pulled 0.35 made a row of regular spiky tufts: r5 g1.)
    P = _gather(P, rng, (1, 3), 0.22)
    P = _keep_off(P + EYE_C, gap=0.002)
    return _mirror_eyes(P.astype(F))


def lower_lash_strands_real(rng, n=None, steps=10):
    """Both eyes' lower lashes as real lashes (see LASH_REAL's note)."""
    o = LOWER_REAL
    n = n or o['n']
    s = rng.random(n * 6).astype(F)
    dens = smoothstep(0.05, 0.4, s) * (1 - 0.5 * smoothstep(0.9, 1.0, s))
    s = np.sort(s[rng.random(len(s)) < dens][:n])
    rim = np.interp(s, [0, 1], [0.10, 0.96]).astype(F)
    roots, nrm, tang = _margin(rim, lower=True, depth=0.003)
    up = np.array([0.0, 0.0, 1.0], F)
    fwd = np.array([0.0, -1.0, 0.0], F)
    fan = (F(o['fan'][0]) + F(o['fan'][1] - o['fan'][0]) * smoothstep(0.1, 1.0, s) ** 1.2).astype(F)
    yaw = (fan + rng.normal(0, 0.12, len(s)).astype(F))[:, None]
    # Mostly down: aimed forward they pointed at the camera and read as
    # dark ticks under the lid (r5 g1).
    d0 = _unit(nrm * 0.35 + fwd * 0.30 - up * 0.65 + tang * yaw * 0.6)
    bend = -up[None] + tang * yaw * 0.6
    bend = _unit(bend - (bend * d0).sum(1, keepdims=True) * d0)
    L0, L1 = o['L']
    prof = L0 + (L1 - L0) * smoothstep(0.1, 0.75, s)
    k = rng.uniform(0.65, 1.1, len(s)).astype(F)
    k = np.where(rng.random(len(s)) < o['short'], rng.uniform(0.3, 0.6, len(s)).astype(F), k)
    L = (prof * k).astype(F)
    c0, c1 = o['curl']
    theta = np.radians(rng.uniform(c0, c1, len(s))).astype(F)
    P = _arc(roots, d0, bend, L, theta, steps)
    t = np.linspace(0, 1, steps, dtype=F)[None, :, None]
    P = P + rng.normal(0, 1, (len(s), 1, 3)).astype(F) * (F(0.05) * L[:, None, None]) * np.sin(np.pi * t) * t
    P = _gather(P, rng, (1, 2), 0.2)
    P = _keep_off(P + EYE_C, gap=0.002)
    return _mirror_eyes(P.astype(F))


def _lash_paths():
    """Upper lashes, as the original draws them: a fringe of tapered clumps
    along the outer two thirds of the upper rim, sweeping out from the eye
    and curling up, longest toward the outer corner. Paths are relative to
    EYE_C (the +X eye). (The SDF lashes, without strands.)"""
    if 'lashes' not in _PATHS:
        # From a quarter of the way in to near the outer corner, packed
        # toward the outer end.
        u = np.linspace(0.0, 1.0, LASH_N, dtype=F) ** 0.8
        _PATHS['lashes'] = _lash_paths_at(np.interp(u, [0, 1], [0.24, 0.95]), u)
    return _PATHS['lashes']


def lashes(p):
    """Both eyes' upper lashes (the +X eye's, mirrored)."""
    q = _eye_frame(S.mirror_x(p))
    d = np.full(len(p), F(1.0))
    for path in _lash_paths():
        d = np.minimum(d, S.tube(q, path, np.linspace(0.0050, 0.0010, len(path)).astype(F), k=0.002))
    return d


LASH_BOX = ((-0.70, -0.80, 0.0), (0.70, -0.38, 0.38))


LID_EDGE = 0.006            # lid thickness at the opening's edge (None: the full LID_T, a squared-off
                            # shell edge, as before). A thin edge with the shell thickening over
                            # LID_RAMP away from the opening lays the lid onto the eyeball like a
                            # wedge: no round rim standing beside the eye with a crease under it
LID_RAMP = 0.06             # (scene units at the lid's radius) over which the lid reaches full thickness
LID_CUT_K = 0.01            # rounding of the lid's cut edge (0.02 with the squared-off shell)


def _lid_shell(q):
    r = S.length(q)
    if LID_EDGE is None:
        return np.abs(r - F(R_MID)) - F(LID_T * 0.5)
    k = np.clip(np.maximum(_opening(q), 0.0) / F(LID_RAMP), 0.0, 1.0)
    k = k * k * (F(3.0) - F(2.0) * k)
    outer = F(EYE_R + LID_GAP + LID_EDGE) + F(LID_T - LID_EDGE) * k
    # Not an exact distance where the outer surface slopes (the slope is
    # under 1), close enough for the blends.
    return np.maximum(r - outer, F(EYE_R + LID_GAP) - r).astype(F)


def _lids(q):
    lid = S.smax(_lid_shell(q), -_opening(q), LID_CUT_K)
    lid = S.smin(lid, _lid_beads(q), LID_BEAD_K)
    # Only the front of the eyeball (and round the outer corner) is lidded;
    # further back the shell would poke out through the temple and the bridge
    # of the nose.
    fwd = np.degrees(np.arccos(np.clip(-q[:, 1] / np.maximum(S.length(q), 1e-6), -1, 1)))
    return S.smax(lid, (np.radians(fwd - 100.0) * F(R_MID)).astype(F), 0.03)


# ------------------------------------------------------------------- ears
# Placed from the front and profile views, which are the metric ones. The
# three-quarter view (q34) wants the near ear tipped back further, but doing
# that costs the front and q12 fits, and q34's landmark fit is 3.6% off scale,
# so that excess is recorded as a camera/registration deviation, not chased.
# Height: the ear-top landmarks sat 0.03 to 0.04 low and the lobes 0.03 to
# 0.05 high in front, q12 and q60 alike, so the ear is 0.065 taller than the
# triangulated top/bottom points (which mark the rim and lobe, not their ends).
EAR_TOP = np.array([0.900, 0.172, 0.131], F)
EAR_BOT = np.array([0.700, 0.200, -0.425], F)
EAR_TURN = 30.0      # degrees the ear's face is turned forward, round its long axis
EAR_W = 0.21         # half-width of the ear, across its face


def _ear_frame():
    """Centre and axes of the +X ear: e1 out of its face, e2 back along it,
    e3 up its length (bottom of the lobe to the top of the rim)."""
    e3 = EAR_TOP - EAR_BOT
    half = float(np.linalg.norm(e3)) * 0.5
    e3 = e3 / np.linalg.norm(e3)
    e2 = np.array([0.0, 1.0, 0.0], F) - e3[1] * e3
    e2 = e2 / np.linalg.norm(e2)
    e1 = np.cross(e2, e3)
    t = np.radians(EAR_TURN)
    e1, e2 = e1 * np.cos(t) - e2 * np.sin(t), e2 * np.cos(t) + e1 * np.sin(t)
    rot = np.stack([e1, e2, e3], axis=1).astype(F)
    return ((EAR_TOP + EAR_BOT) * 0.5).astype(F), rot, e1.astype(F), e2.astype(F), e3.astype(F), half


EAR = _ear_frame()


def _ear_arc(a0, a1, n, sb, sc, depth):
    """Points on an arc round the ear, in its own frame (out of the face, back,
    up): angle 0 is the top, 90 the back edge."""
    al = np.radians(np.linspace(a0, a1, n))
    half = EAR[5]
    return np.stack([np.full(n, depth), EAR_W * sb * np.sin(al), half * sc * np.cos(al)], -1).astype(F)



def _ear(m):
    """An ear in the original's cartoon anatomy: a thin plate with a rolled
    rim (helix) from the front of the top round the back, the groove inside
    it (scapha), the deep bowl (concha) in the lower front with a small flap
    (tragus) in front of it, and a fleshy lobe; joined to the head at the
    front."""
    c, rot, e1, e2, e3, half = EAR
    q = S.local(m, c, rot)
    d = S.ellipsoid(q, (0.0, 0.0, 0.0), (0.045, EAR_W * 0.97, half))
    rim = _ear_arc(-45.0, 165.0, 22, 0.84, 0.86, 0.012)
    rim_r = np.interp(np.linspace(0, 1, len(rim)), [0, 0.15, 0.75, 1], [0.014, 0.030, 0.026, 0.012]).astype(F)
    d = S.smin(d, S.tube(q, rim, rim_r), 0.02)
    d = S.ssub(d, S.tube(q, _ear_arc(-20.0, 140.0, 16, 0.60, 0.66, 0.05), F(0.022)), 0.015)
    d = S.ssub(d, S.ellipsoid(q, (0.05, -0.01, -0.06), (0.045, EAR_W * 0.45, half * 0.42)), 0.02)
    d = S.smin(d, S.ellipsoid(q, (0.0, 0.03, -half * 0.78), (0.04, EAR_W * 0.45, half * 0.26)), 0.03)
    d = S.smin(d, S.ellipsoid(q, (0.03, -EAR_W * 0.62, -0.06), (0.025, 0.03, 0.04)), 0.02)
    root = c - e1 * F(0.03) - e2 * F(0.07)
    return S.smin(d, S.capsule(m, (0.55, 0.17, -0.16), root, 0.075), 0.05)


# ----------------------------------------------------------------- skull
CRANIUM_C = np.array([0.0, 0.07, 0.20], F)
CRANIUM_R = np.array([0.655, 0.78, 0.80], F)


def _blockout(p, m):
    """The big forms, blocked out with primitives before any feature: skull,
    forehead, temples, cheeks, lower face, the V of the jaw to the chin, and
    the muzzle the mouth wraps round. (The skin uses the smoothed shell
    resampled from this, below.)

    Down the middle the face is a wedge: the bridge of the nose stands 0.2 in
    front of the eyes, a broad forehead sits above them and a small keel
    carries the brow forward into the nose. Out to the sides it is broad and
    flat-fronted: the original's three-quarter view shows a band of temple
    beyond the far eye and full, round cheeks below it, though from the side
    the white of the eye shows right round to its outer corner. So the temples
    are wide but kept behind the eyes' outer corners, the cheeks come forward
    under the eyes, and the jaw is narrow from the front (a straight V from
    under the ears to a small chin) but full at its front corners, where the
    grin pushes the cheeks out beside the mouth."""
    d = S.ellipsoid(p, CRANIUM_C, CRANIUM_R)
    d = S.smin(d, S.ellipsoid(p, (0, -0.42, 0.50), (0.56, 0.55, 0.40)), 0.22)
    d = S.smin(d, S.round_cone(m, (0.47, -0.12, 0.02), (0.45, -0.05, -0.45), 0.17, 0.13), 0.15)
    # Temples: wide, but behind the outer corners of the eyes.
    d = S.smin(d, S.ellipsoid(m, (0.58, -0.25, 0.0), (0.20, 0.20, 0.30)), 0.15)
    # The side of the face, and the round cheek under each eye.
    d = S.smin(d, S.ellipsoid(m, (0.36, -0.28, -0.18), (0.29, 0.36, 0.34)), 0.20)
    d = S.smin(d, S.ellipsoid(m, (0.45, -0.50, -0.30), (0.18, 0.18, 0.22)), 0.15)
    # Lower face, the cheeks the grin pushes out beside the mouth, and the jaw.
    d = S.smin(d, S.ellipsoid(p, (0, -0.30, -0.45), (0.42, 0.55, 0.45)), 0.20)
    d = S.smin(d, S.ellipsoid(m, (0.43, -0.44, -0.53), (0.12, 0.18, 0.16)), 0.12)
    d = S.smin(d, S.round_cone(m, (0.41, -0.18, -0.50), (0.14, -0.66, -0.90), 0.11, 0.10), 0.15)
    # A small chin that comes to a point, forward and down.
    d = S.smin(d, S.round_cone(p, (0, -0.62, -0.80), (0, -0.70, -0.92), 0.12, 0.08), 0.10)
    # Muzzle.
    d = S.smin(d, S.ellipsoid(p, (0, -0.56, -0.62), (0.33, 0.30, 0.21)), 0.12)
    return d


# ----------------------------------------------------------------- shell
# A union of ellipsoids is lumpy wherever two of them meet, however soft the
# blend. So the blockout is resampled as a height field: its radius from
# SHELL_C in every direction, on a latitude-longitude grid whose poles are at
# the crown and down the neck, where hair and collar hide them. The grid is
# smoothed over the sphere and read back with a cubic B-spline, which is
# smooth to the second derivative: the skin is one continuous surface, and a
# correction is a soft bump on the grid (SHELL_EDITS) rather than another
# primitive.
SHELL_C = np.array([0.0, -0.05, -0.05], F)
SHELL_NT, SHELL_NP = 120, 240                 # 1.5 degree cells
SHELL_SIGMA = 2.5                             # smoothing, degrees of arc
SHELL_FILL = 6.0                              # valleys narrower than ~2x this are filled
_DT, _DP = np.pi / SHELL_NT, 2.0 * np.pi / SHELL_NP

# Bumps on the shell: (point on the +X side or the centre line, radius in
# degrees of arc round SHELL_C, height). Mirrored to the other side.
SHELL_EDITS = [
    ((0.0, -0.80, -0.790), 4.0, -0.035),      # the dip under the lower lip
    ((0.0, -0.80, -0.930), 6.0, 0.060),       # the chin, forward under the goatee
    # The brow carried forward into the nose. Sized on the profile bridge rows
    # (V +0.24..+0.36 within 0.02) and the q60 brow rows.
    ((0.0, -0.88, 0.200), 10.0, 0.120),
    # The original's eyes bulge out of the face: the brow over each eye and
    # the cheek under it sit back, so the lids are the most forward thing.
    # A round -0.035 brow edit left the brow 0.05 to 0.13 in front of the
    # eyeball and the lower forehead swelling over the eyes (sign-off, clay28).
    # A flat one (9 x 6 deg, -0.06) under a forward band higher up made a
    # horizontal shelf over the eyes instead (clay29): this one is round and
    # broad, so the brow eases back into the lids.
    ((0.32, -0.74, 0.26), (10.0, 10.0), -0.045),
    ((0.33, -0.66, -0.17), 6.0, -0.030),
    # Beside the bridge at eye level: the face here stood 0.1 to 0.15 in front
    # of the inner corners, a wall that buried the eyes from the side.
    ((0.16, -0.80, 0.06), (5.0, 7.0), -0.050),
    # Above the brows the forehead is broad and round, not a keel. Bending
    # across it (fcurv.py) was 4.8-5.8 at the midline and 0-1.3 beside it at
    # z 0.3-0.35: a ridge with flat planes either side. Filling the planes
    # either side of the midline, not the midline, evens it to ~2.5 and leaves
    # the profile line within 0.004.
    ((0.30, -0.95, 0.40), (9.0, 12.0), 0.035),
    # Still a mound (sign-off of review/03_eyes): bent evenly, but tightly, so
    # the forehead curved round like a narrow egg (curvature across the middle
    # 2.0 high up rising to 5.3 at the brows and 7.5 over the bridge; hcurv.py).
    # The original's is a broad front that turns at the temples. The middle
    # goes back and the sides come forward, high up and again over the inner
    # brows: middle curvature ~0-1 above the brows, 2.5 at them, 5.1 over the
    # bridge. The midline moves back ~0.025, under where the eyebrows sit (in
    # profile the original's edge there is eyebrow and fringe, not skin).
    ((0.0, -1.00, 0.52), (8.0, 14.0), -0.035),
    ((0.26, -0.94, 0.58), (9.0, 11.0), 0.025),
    ((0.0, -0.98, 0.34), (6.0, 8.0), -0.025),
    ((0.17, -0.92, 0.38), (6.0, 7.0), 0.020),
    # The brow over each eye back: lit from the side it still stood out as a
    # shelf over the eye (0.17 in front of the top of the lid, now 0.13), and
    # the original shows a full upper lid under the eyebrow from the side.
    ((0.30, -0.86, 0.42), (11.0, 9.0), -0.050),
    # The bridge at the nasion forward again: the glabella edit above took the
    # profile there 0.022 behind the original's skin line (no eyebrow there).
    ((0.0, -0.93, 0.16), (5.0, 6.0), 0.022),
    # The inner upper corner of each eye socket back. The brow and bridge
    # here hung 0.07-0.1 over the upper lid with an air pocket under them
    # (slice.py x 0.13-0.19), the dark slot at the inner corner in the side
    # views.
    ((0.18, -0.78, 0.15), (6.0, 6.0), -0.080),
    # The temple at each outer eye corner, back. It stood at r 0.33-0.36 from
    # the eye centre inside the end of the opening while the lids reach ~0.30,
    # so the opening's cut left a vertical wall up the corner (look1). Back at
    # the lids' level the corner is the lids' rounded knot with the temple
    # falling away behind it, as in the original. (Bringing the temple forward
    # instead smoothed the step above the knot but made the wall taller.)
    ((0.56, -0.50, 0.06), (7.0, 12.0), -0.050),
    # A pocket at each mouth corner. Without it the smile cheeks stand 0.07
    # in front of the lips there and the opening ends in a raw cut wall.
    # -0.045 left the visible corner 0.07 too far forward in profile and q60
    # and 0.02 to 0.045 too wide in front (m12 landmarks).
    ((0.34, -0.66, -0.470), 5.5, -0.085),
]


_SHELL = {}


def _shell_dirs(th, ph):
    """Unit directions at polar angle th from +Z, azimuth ph from the front (-Y) toward +X."""
    st = np.sin(th)
    return np.stack([st * np.sin(ph), -st * np.cos(ph), np.cos(th) + 0 * ph], -1)


def _fit_shell():
    """Radius of the blockout from SHELL_C on the grid, marching in from outside
    (so where a ray would cross the surface more than once, the outermost
    crossing wins)."""
    th = (np.arange(SHELL_NT) + 0.5) * _DT
    ph = np.arange(SHELL_NP) * _DP
    w = _shell_dirs(th[:, None], ph[None, :]).reshape(-1, 3).astype(F)
    r = np.full(len(w), 2.2, F)
    act = np.arange(len(w))
    for _ in range(400):
        q = SHELL_C + r[act, None] * w[act]
        d = _blockout(q, S.mirror_x(q))
        r[act] -= d * F(0.9)
        act = act[np.abs(d) > F(2e-4)]
        if act.size == 0:
            break
    R = r.reshape(SHELL_NT, SHELL_NP).astype(np.float64)
    return 0.5 * (R + R[:, (-np.arange(SHELL_NP)) % SHELL_NP])


def _smooth_sphere(R, sigma):
    """Gaussian smoothing of a lat-long grid, sigma in degrees of arc."""
    nt, nph = R.shape
    s = np.radians(sigma)
    th = (np.arange(nt) + 0.5) * _DT
    # Down the meridians, carried over each pole onto the far side.
    pad = int(np.ceil(3.0 * s / _DT)) + 1
    half = nph // 2
    Rp = np.concatenate([np.roll(R[:pad][::-1], half, 1), R, np.roll(R[-pad:][::-1], half, 1)], 0)
    g = np.exp(-0.5 * (np.arange(-pad, pad + 1) * _DT / s) ** 2)
    g /= g.sum()
    out = sum(w * Rp[i:i + nt] for i, w in enumerate(g))
    # Round the parallels, wider toward the poles so the arc stays sigma.
    spec = np.fft.rfft(out, axis=1)
    f = np.fft.rfftfreq(nph, d=_DP)
    sp = s / np.maximum(np.sin(th), 1e-3)
    return np.fft.irfft(spec * np.exp(-2.0 * (np.pi * f[None, :] * sp[:, None]) ** 2), n=nph, axis=1)


def _shell_edit(R):
    """Add the SHELL_EDITS bumps. A bump's radius is one angle (round) or a
    pair (across, up-and-down): an oval bump can carry a feature down the
    middle of the face, like the bridge of the nose, without swelling
    everything either side of it."""
    th = (np.arange(SHELL_NT) + 0.5) * _DT
    ph = np.arange(SHELL_NP) * _DP
    w = _shell_dirs(th[:, None], ph[None, :])
    for c, rad, h in SHELL_EDITS:
        for sx in ((1.0, -1.0) if abs(c[0]) > 1e-6 else (1.0,)):
            v = np.array([c[0] * sx, c[1], c[2]]) - SHELL_C
            v /= np.linalg.norm(v)
            if np.ndim(rad):
                eh = np.cross([0.0, 0.0, 1.0], v)
                eh /= np.linalg.norm(eh)
                ev = np.cross(v, eh)
                fwd = w @ v
                ah = np.arctan2(w @ eh, fwd) / np.radians(rad[0])
                av = np.arctan2(w @ ev, fwd) / np.radians(rad[1])
                g = np.where(fwd > 0.0, np.exp(-0.5 * (ah * ah + av * av)), 0.0)
            else:
                ang = np.arccos(np.clip(w @ v, -1.0, 1.0))
                g = np.exp(-0.5 * (ang / np.radians(rad)) ** 2)
            R = R + h * g
    return R


def _shell_table():
    if 'T' not in _SHELL:
        R = _fit_shell()
        # Where two primitives meet they leave a valley (under the cheekbone,
        # between the brow and the forehead). The original is all full, round
        # forms, so valleys are filled: wherever the grid dips below its own
        # blur it is raised to it. Ridges keep their height.
        for _ in range(2):
            R = np.maximum(R, _smooth_sphere(R, SHELL_FILL))
        R = _shell_edit(_smooth_sphere(R, SHELL_SIGMA))
        half = SHELL_NP // 2
        # Two rows of padding over each pole for the B-spline.
        _SHELL['T'] = np.concatenate([np.roll(R[:2][::-1], half, 1), R,
                                      np.roll(R[-2:][::-1], half, 1)], 0).astype(F)
    return _SHELL['T']


def _bspline_w(t):
    s = F(1.0) - t
    t2, t3 = t * t, t * t * t
    w = (s * s * s / 6, (3 * t3 - 6 * t2 + 4) / 6, (-3 * t3 + 3 * t2 + 3 * t + 1) / 6, t3 / 6)
    dw = (-s * s / 2, (3 * t2 - 4 * t) / 2, (-3 * t2 + 2 * t + 1) / 2, t2 / 2)
    return w, dw


def _shell(p):
    """Distance to the smoothed shell (first order: the height-field gap over
    the length of its gradient)."""
    T = _shell_table()
    v = p - SHELL_C
    rho = np.maximum(S.length(v), F(1e-6))
    th = np.arccos(np.clip(v[:, 2] / rho, -1.0, 1.0))
    ph = np.arctan2(v[:, 0], -v[:, 1])
    U = th / F(_DT) + F(1.5)                  # row (th/dt - 0.5), past the padding
    Vc = ph / F(_DP)
    i = np.floor(U).astype(np.int64)
    j = np.floor(Vc).astype(np.int64)
    wu, dwu = _bspline_w((U - i).astype(F))
    wv, dwv = _bspline_w((Vc - j).astype(F))
    last = T.shape[0] - 1
    R = Ru = Rv = F(0.0)
    for a in range(4):
        ii = np.clip(i + a - 1, 0, last)
        row = drow = F(0.0)
        for b in range(4):
            val = T[ii, (j + b - 1) % SHELL_NP]
            row = row + wv[b] * val
            drow = drow + dwv[b] * val
        R = R + wu[a] * row
        Ru = Ru + dwu[a] * row
        Rv = Rv + wu[a] * drow
    gt = Ru / F(_DT) / rho
    gp = Rv / F(_DP) / (rho * np.maximum(np.sin(th), F(0.05)))
    return ((rho - R) / np.sqrt(F(1.0) + gt * gt + gp * gp)).astype(F)


def _masses(p, m):
    """The big forms, smoothed: what every feature is added to or cut from."""
    return _shell(p)


def skin(p):
    """Head, ears and neck: one continuous skin surface."""
    m = S.mirror_x(p)
    d = _masses(p, m)

    # Eye sockets: carve the socket and the line of sight, then wrap the lids
    # round the eyeballs.
    q = _eye_frame(m)
    d = S.ssub(d, S.sphere(m, EYE_C, EYE_R + LID_GAP + 0.004), 0.05)
    d = S.ssub(d, _aperture(q), 0.04)
    d = S.smin(d, _lids(q), LIDS_K)

    # Nose: the ridge, a big round tip, the wings, the nostrils underneath.
    d = S.smin(d, S.tube(p, S.bezier(NOSE_RIDGE, 14), S.taper(14, 0.062, 0.085)), 0.12)
    # A thin keel from the ridge back to the face, so from the side the nose
    # reads as one solid wedge rather than a tube on a stalk.
    d = S.smin(d, S.ellipsoid(p, (0.0, -0.74, -0.12), (0.09, 0.18, 0.30)), 0.08)
    # The tip is a big ball tipped up at the front: from the side its front
    # is a broad curve from the end of the ridge down to well above the
    # wings, so the nose turns up rather than hanging over the lip.
    d = S.smin(d, S.ellipsoid(p, (0.0, -1.030, -0.318), (0.135, 0.122, 0.108), rot=S.rot_x(-10)), 0.06)
    # The wings are not balls of their own: a broad base the tip sits on,
    # widest at the nostrils, with the nostrils opening underneath.
    d = S.smin(d, S.ellipsoid(p, (0.0, -0.945, -0.360), (0.165, 0.085, 0.060)), 0.06)
    d = S.ssub(d, S.ellipsoid(m, (0.062, -0.988, -0.425), (0.034, 0.042, 0.020)), 0.015)
    # The upper lip stands forward under the nose (the moustache sits on it).
    d = S.smin(d, S.ellipsoid(p, (0.0, -0.835, -0.455), (0.10, 0.06, 0.05)), 0.05)

    # Mouth: the opening (cut square to the muzzle) and the cavity behind it,
    # then lips rolled round its edges: a full lower lip, a thin upper one.
    # The teeth are their own part.
    s, r = _mouth_coords(p)
    zt, zb, rf = _mouth_top(s), _mouth_bot(s), _lip_r(s)
    # The opening is held 0.007 short of its curves, so it closes to a point at
    # |s| ~0.94 while it is still wider than the mesh voxels, not as a crack.
    slot = np.maximum.reduce([np.abs(p[:, 2] - (zt + zb) * F(0.5)) - (zt - zb) * F(0.5) + F(0.007),
                              (np.abs(s) - F(1.0)) * r * F(np.radians(MOUTH_A)),
                              r - (rf + F(0.08)), (rf - F(0.12)) - r])
    d = S.ssub(d, slot, 0.02)
    d = S.ssub(d, S.ellipsoid(p, (0, -0.68, -0.57), (0.24, 0.12, 0.08)), 0.03)
    # The lips stay thick into the corners and both run on to one shared point
    # just past each corner (a touch higher: the grin hooks up), so each corner
    # closes as a soft knot instead of ending in the slot's sharp tip.
    lower, upper = _lip_tubes(p)
    d = S.smin(d, lower, LIP_SHAPE['blend'][0])
    d = S.smin(d, upper, LIP_SHAPE['blend'][1])

    d = S.smin(d, _ear(m), 0.05)

    # Neck, down into the collar: wider than deep, leaning a little forward,
    # the nape well back under the skull.
    nq = p * np.array([0.84, 1.0, 1.0], F)
    d = S.smin(d, S.round_cone(nq, (0, 0.0, -0.55), (0, -0.10, -1.55), 0.28, 0.30), 0.14)
    return d


# The lip rolls: each a tube along the mouth, (base, middle, corner) radius
# = base + middle * taper**pow + corner * s**8, taper 1 at the middle and 0
# at the corners; the lower roll's centre drops `drop` * taper below the
# opening's edge; `blend` is how softly each roll joins the face.
# LIP_SHAPE_V1 was the first build: a full lower lip that stayed thick into
# the corners and swelled there (the s**8 terms, so the lips met cleanly),
# so the red wrapped each corner as a thick ring; the user found the mouth
# too big, the lips out of proportion at their ends (2026-12-10). Now: the
# lower lip ~15% slimmer in the middle and ~30% at the corners, the upper a
# little, a crisper join to the chin; the lips still meet at |s| ~0.93,
# just inside where the opening closes (0.94).
LIP_SHAPE_V1 = dict(lo=(0.016, 0.026, 0.012), lo_drop=0.022, up=(0.012, 0.016, 0.010), pow=1.0, blend=(0.03, 0.025))
LIP_SHAPE = dict(lo=(0.014, 0.022, 0.004), lo_drop=0.016, up=(0.011, 0.015, 0.004), pow=1.3, blend=(0.020, 0.020))


def _lip_lines(ss):
    """Centrelines and radii of the lower and upper lip rolls at s = ss."""
    L = LIP_SHAPE
    taper = np.sqrt(np.clip(1.0 - ss * ss, 0.0, 1.0)).astype(F)
    tp = taper ** F(L['pow'])
    corner = ss ** 8
    lower = _mouth_point(ss, F(-0.020), _mouth_bot(ss) - F(L['lo_drop']) * taper - F(0.004))
    upper = _mouth_point(ss, F(-0.012), _mouth_top(ss) + F(0.012) * taper + F(0.004))
    rl = F(L['lo'][0]) + F(L['lo'][1]) * tp + F(L['lo'][2]) * corner
    ru = F(L['up'][0]) + F(L['up'][1]) * tp + F(L['up'][2]) * corner
    return lower, upper, rl.astype(F), ru.astype(F)


def _lip_tubes(p):
    """Distances to the lower and upper lip rolls (skin() blends them in; the
    skin shader's lip mask reads them too)."""
    ss = np.linspace(-1.0, 1.0, 25).astype(F)
    # Tucked into the corner pocket: at s 1.05 / dr -0.022 it stood out of
    # the pocket wall as a little tab (clay27).
    knot = _mouth_point(np.array([-1.02, 1.02], F), F(-0.032), np.full(2, F(-0.456)))
    # Both lips swell a little toward the corners (the s**8 terms) so they
    # touch while the gap between them is still over a voxel wide: the
    # opening then ends where two round lips meet, not in a sliver that the
    # mesher turns into a ragged crack.
    lower, upper, rl, ru = _lip_lines(ss)
    lower = np.concatenate([knot[:1], lower, knot[1:]])
    upper = np.concatenate([knot[:1], upper, knot[1:]])
    dl = S.tube(p, lower, np.concatenate([[0.014], rl, [0.014]]).astype(F))
    du = S.tube(p, upper, np.concatenate([[0.014], ru, [0.014]]).astype(F))
    return dl, du


LIP_BORDER = (150.0, 140.0)   # angle round the lower / upper lip roll (degrees from the opening) of the vermilion border
LIP_BORDER_W = 9.0            # half-width (degrees) of the border's soft edge
# Toward the corners the border comes round `by` degrees (between |s|
# narrow[0] and narrow[1]) and the red fades out over `fade` before |s| end.
LIP_RED_V1 = dict(narrow=(0.98, 0.99), by=0.0, end=1.06, fade=0.12)
LIP_RED = dict(narrow=(0.55, 0.95), by=45.0, end=1.0, fade=0.16)


def lip_coords(v):
    """Where each point sits on the lips, for the skin shader's lip colour and
    lip lines (the 'lips' mask alone has no border: it fades over 0.018 and
    is the same all round the roll).
      lip_s: along the mouth (_mouth_coords' s, -1..1 corner to corner); the
             vertical lip lines run at constant s.
      lip_a: angle round the nearer lip roll in degrees, 0 at the opening,
             90 facing forward, LIP_BORDER at the vermilion border.
      lip_up: 1 on the upper lip, 0 on the lower."""
    s, _ = _mouth_coords(v)
    sc = np.clip(s, -1.05, 1.05).astype(F)
    a = np.radians(F(MOUTH_A) * sc)
    radial = np.stack([np.sin(a), -np.cos(a), np.zeros_like(a)], -1).astype(F)
    cl, cu, _, _ = _lip_lines(sc)
    ql, qu = v - cl, v - cu
    al = np.degrees(np.arctan2((ql * radial).sum(1), ql[:, 2]))
    au = np.degrees(np.arctan2((qu * radial).sum(1), -qu[:, 2]))
    up = (v[:, 2] > (_mouth_top(sc) + _mouth_bot(sc)) * F(0.5)).astype(F)
    return {'lip_s': s.astype(F), 'lip_a': np.where(up > 0, au, al).astype(F), 'lip_up': up}


def lip_masks(v):
    """Lip attributes for the look stage's skin shader, added to the cached
    skin mesh (so a change here needs no re-mesh):
      vermilion: 1 on the red of the lips, with a crisp border (LIP_BORDER)
                 instead of the 'lips' mask's soft fade, narrowing to nothing
                 past the corners;
      lip_v:     across the lip, 0 at the opening to 1 at the border;
      lip_s, lip_up as in lip_coords."""
    c = lip_coords(v)
    dl, du = _lip_tubes(v)
    near = np.clip(F(1.0) - np.minimum(dl, du) / F(0.020), 0.0, 1.0)
    # The red narrows toward each corner, as real lips do (the border comes
    # round toward the opening) and fades out short of the corner: at full
    # width to |s| 0.94 it wrapped each corner as a red ring (LIP_RED).
    a_s = np.abs(c['lip_s'])
    narrow = np.clip((a_s - F(LIP_RED['narrow'][0])) / F(LIP_RED['narrow'][1] - LIP_RED['narrow'][0]), 0.0, 1.0)
    narrow = narrow * narrow * (F(3.0) - F(2.0) * narrow)
    border = np.where(c['lip_up'] > 0, F(LIP_BORDER[1]), F(LIP_BORDER[0])) - F(LIP_RED['by']) * narrow
    inside = np.clip((border + F(LIP_BORDER_W) - c['lip_a']) / F(2 * LIP_BORDER_W), 0.0, 1.0)
    inside = inside * inside * (F(3.0) - F(2.0) * inside)
    corner = np.clip((F(LIP_RED['end']) - a_s) / F(LIP_RED['fade']), 0.0, 1.0)
    verm = (inside * np.minimum(near * F(2.0), F(1.0)) * corner).astype(F)
    lv = np.clip(c['lip_a'] / border, 0.0, 1.0).astype(F)
    return {'vermilion': verm, 'lip_v': lv, 'lip_s': c['lip_s'], 'lip_up': c['lip_up']}


# Where the original's skin runs warm and red (centre, radius): the nose tip,
# the apples of the cheeks, the ears (thin, so they also glow through).
FLUSH = [((0.0, -1.03, -0.32), 0.10, 1.0), ((0.40, -0.66, -0.26), 0.15, 0.75),
         ((0.80, 0.186, -0.147), 0.22, 0.9)]
# A little glossier: the nose tip and the middle of the forehead (T-zone).
SHINE = [((0.0, -1.03, -0.30), 0.12, 1.0), ((0.0, -0.97, 0.45), 0.22, 0.6)]


def skin_masks(v, n):
    """Per-vertex masks for the skin shader, each 0..1: flush and shine (zones
    above), lips (on the lip rolls), and open (1 where the surface is open,
    lower in creases: the mouth corners, nostrils, lid folds, behind the ears).
    open is measured by stepping out along the normal: in a crease the skin
    across it comes back within a step, so the SDF there is less than the step."""
    m = S.mirror_x(v)

    def zones(spec):
        out = np.zeros(len(v), F)
        for c, r, w in spec:
            out = np.maximum(out, F(w) * np.exp(-0.5 * (S.length(m - np.array(c, F)) / F(r)) ** 2))
        return out.astype(F)

    dl, du = _lip_tubes(v)
    lips = np.clip(F(1.0) - np.minimum(dl, du) / F(0.018), 0.0, 1.0)
    lips = lips * lips * (F(3.0) - F(2.0) * lips)
    open_ = np.zeros(len(v), F)
    steps = (0.01, 0.025, 0.05)
    for st in steps:
        open_ += np.clip(skin(v + n * F(st)) / F(st), 0.0, 1.0)
    return {'flush': zones(FLUSH), 'shine': zones(SHINE), 'lips': lips.astype(F),
            'open': (open_ / F(len(steps))).astype(F)}


SKIN_BOX = ((-1.0, -1.22, -1.6), (1.0, 0.95, 1.05))


def teeth(p):
    """Upper and lower front teeth: curved bands set just behind the lips,
    following the mouth round."""
    s, r = _mouth_coords(p)
    rf = _lip_r(s) - F(0.034)
    arc = r * F(np.radians(MOUTH_A))
    zt = _mouth_top(s)
    span = np.sqrt(np.clip(1.0 - (s / F(0.85)) ** 2, 0.0, 1.0))
    # Upper: from under the lip down to an edge just above the middle of the opening.
    up = np.maximum.reduce([np.abs(r - rf) - F(0.015), (zt - F(0.068) * span) - p[:, 2],
                            p[:, 2] - (zt + F(0.03)), (np.abs(s) - F(0.82)) * arc])
    # Lower: a narrower row peeking over the lower lip.
    zb = _mouth_bot(s)
    lo = np.maximum.reduce([np.abs(r - (rf - F(0.012))) - F(0.013), p[:, 2] - (zb + F(0.022) * span),
                            (zb - F(0.04)) - p[:, 2], (np.abs(s) - F(0.55)) * arc])
    return np.minimum(up, lo)


TEETH_BOX = ((-0.30, -0.90, -0.70), (0.30, -0.55, -0.44))


# ----------------------------------------------------------- real teeth
# One tooth at a time along the arch (teeth_real), in place of the two
# bands above. Widths follow the real ratios (central incisor 8.5 mm,
# lateral 6.5, canine 7.5, premolars 7; ~0.0124 units per mm at this
# mouth's width), as half-widths along the arch: the centrals longest,
# the laterals a little shorter with rounder corners, the canine ending
# in a blunt point, the premolars shorter still and curving back behind
# the cheeks (the dark corridor at the corners of a real smile). The lower
# row sits behind the upper one and shows only its edges over the lip.
# (kind, half-width, how far the edge reaches below the opening's top)
TEETH_UP = (('central', 0.052, 0.072), ('lateral', 0.040, 0.060), ('canine', 0.046, 0.069),
            ('premolar', 0.043, 0.058), ('premolar', 0.043, 0.054), ('molar', 0.056, 0.050))
TEETH_LO = (('central', 0.033, 0.030), ('lateral', 0.036, 0.030), ('canine', 0.044, 0.034),
            ('premolar', 0.044, 0.030), ('premolar', 0.044, 0.028))
TEETH_REAL_BOX = ((-0.34, -0.90, -0.72), (0.34, -0.40, -0.44))
_ARCH = {}


def _arch_r(s, behind):
    """Radius (from the mouth axis) of the front of a tooth row at s: `behind`
    the lips' front, curving further in toward the back of the mouth."""
    a = np.abs(s)
    return (_lip_r(s) - F(behind) - F(0.05) * smoothstep(0.45, 1.05, a)).astype(F)


def _arch(behind):
    """(s samples, arc length from the middle along the row) for a row."""
    if behind not in _ARCH:
        ss = np.linspace(-1.3, 1.3, 521).astype(F)
        r = _arch_r(ss, behind)
        th = np.radians(F(MOUTH_A) * ss)
        seg = np.sqrt(np.diff(r) ** 2 + (0.5 * (r[1:] + r[:-1]) * np.diff(th)) ** 2)
        arc = np.concatenate([[0.0], np.cumsum(seg)])
        arc = arc - np.interp(0.0, ss, arc)
        _ARCH[behind] = (ss, arc.astype(F))
    return _ARCH[behind]


def _tooth_row(p, spec, behind, z_root, z_edge0, up):
    """Distance to one row of teeth (both sides), and per point the nearest
    tooth's index and how far it is from root (0) to edge (1). up: an upper
    row (edges pointing down)."""
    s, r = _mouth_coords(p)
    ss, arc = _arch(behind)
    a = np.interp(s, ss, arc).astype(F)
    v = r - _arch_r(s, behind)                   # 0 on the row's front, + outward
    z = p[:, 2]
    zt = z_root(s)
    d = np.full(len(p), F(1.0))
    idx = np.zeros(len(p), F)
    frac = np.zeros(len(p), F)
    c0 = 0.0
    for k, (kind, w, drop) in enumerate(spec):
        c = c0 + w
        c0 += 2 * w
        for side in (1.0, -1.0):
            u = a * F(side) - F(c)               # along the arch from this tooth's centre
            un = u / F(w)
            # The edge: flat on the incisors, rounding off toward the back
            # corner; a blunt point on the canine; the premolars' cusp.
            if kind == 'canine':
                # Blunt: at 0.32 per unit it came to a fang's point (r6 b1).
                prof = F(0.13) * np.abs(u) + F(0.10) * u * u / F(w)
            elif kind in ('premolar', 'molar'):
                prof = F(0.18) * np.abs(u) + F(0.004)
            else:
                prof = F(0.006) * un * un + F(0.006) * np.clip(un, 0, None) ** 3
            ze = (z_edge0(s, drop) + prof) if up else (z_edge0(s, drop) - prof)
            # Wedge in section: thick at the root, thin at the edge; the
            # front face curves back toward the tooth's sides.
            span_ = np.maximum(np.abs(zt - ze), F(1e-3))
            t = np.clip(((z - ze) if up else (ze - z)) / span_, 0.0, 1.0)
            # (0.009 at the edge and a face curving only across read as
            # thick flat blocks: r6 b1.) Thin at the edge; the front face
            # rounded across and a little toward root and edge.
            T = F(0.006) + F(0.021) * t
            face = -F(0.013) * un * un - F(0.004) * ((t - F(0.45)) * F(2.0)) ** 2
            dv = np.abs(v - (face - T * 0.5)) - T * 0.5
            du = np.abs(u) - F(w * 0.985)
            dz_edge = (ze - z) if up else (z - ze)
            dz_root = (z - zt) if up else (zt - z)
            rc = F(0.012 if kind == 'lateral' else 0.008)
            d2 = S.smax(S.smax(du, dz_edge, rc), dz_root, F(0.006))
            tooth = _round_isect(d2, dv, 0.0035)
            nearer = tooth < d
            idx = np.where(nearer, F(k + (0 if side > 0 else 20)), idx)
            frac = np.where(nearer, t, frac)
            # Neighbours meet near the gum; apart toward the edge the rounded
            # corners leave the little V between each pair.
            d = S.smin(d, tooth, 0.003)
    return d.astype(F), idx, (1.0 - frac).astype(F)


def _round_isect(a, b, r):
    a = a + F(r)
    b = b + F(r)
    return (np.minimum(np.maximum(a, b), 0.0) + np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) - F(r)).astype(F)


def _upper_row(p):
    return _tooth_row(p, TEETH_UP, 0.034, lambda s: _mouth_top(s) + F(0.03),
                      lambda s, drop: _mouth_top(s) - F(drop), True)


def _lower_bite(s):
    # The lower row's biting edge runs nearly level (a gentle curve), not
    # up the lower lip's steep grin: following the lip, the back teeth rose
    # past the upper ones and stuck out at the corners as white slivers.
    return F(_mouth_bot(np.zeros(1, F))[0]) + F(0.03) * s * s


def _lower_row(p):
    return _tooth_row(p, TEETH_LO, 0.050, lambda s: _lower_bite(s) - F(0.075),
                      lambda s, drop: _lower_bite(s) + F(drop) - F(0.008), False)


def teeth_real(p):
    """Upper and lower teeth, one by one (see TEETH_UP)."""
    return np.minimum(_upper_row(p)[0], _lower_row(p)[0]).astype(F)


def teeth_attrs(v, n):
    """Per-vertex: tooth_v (0 at the root to 1 at the biting edge) and
    tooth_id (which tooth: a per-tooth tint in the shader)."""
    du, iu, fu = _upper_row(v)
    dl, il, fl = _lower_row(v)
    lo = dl < du
    return {'tooth_v': np.where(lo, fl, fu).astype(F), 'tooth_id': np.where(lo, il + F(50), iu).astype(F)}


# The tongue: resting on the floor of the mouth behind the lower teeth, its
# front a soft round tip, a shallow furrow down the middle. Without it the
# open mouth was a dark red void under the teeth.
TONGUE = dict(c=(0.0, -0.62, -0.655), r=(0.20, 0.20, 0.062), tip=(0.0, -0.75, -0.640), tip_r=(0.15, 0.08, 0.040))
TONGUE_BOX = ((-0.30, -0.86, -0.76), (0.30, -0.36, -0.58))


def tongue(p):
    t = TONGUE
    d = S.smin(S.ellipsoid(p, t['c'], t['r']), S.ellipsoid(p, t['tip'], t['tip_r']), 0.05)
    furrow = np.exp(-(p[:, 0] / F(0.03)) ** 2) * smoothstep(-0.80, -0.62, p[:, 1])
    return (d + F(0.006) * furrow).astype(F)


def eyeball_center(side):
    """Centre (head units) of the +1 (left) or -1 (right) eye."""
    c = EYE_C.copy()
    c[0] *= side
    return c


def cornea_sphere():
    """(Offset along the gaze from the eye centre, radius) of the sphere whose
    cap is the cornea. It meets the eyeball at the edge of the iris and stands
    CORNEA_BULGE proud of it in the middle: from the side this dome is what
    makes the eye read as a glassy ball rather than a painted one, and in the
    render it is the clear, glossy layer that carries the reflections."""
    a = EYE_R * np.cos(np.radians(IRIS_DEG))
    apex = EYE_R + CORNEA_BULGE
    dc = (apex * apex - EYE_R * EYE_R) / (2.0 * (apex - a))
    return float(dc), float(apex - dc)


def eyeball(p, side=1, gaze=(0.0, -1.0, 0.0)):
    """The +1 (left) or -1 (right) eyeball, with the cornea's dome over the iris."""
    q = p - eyeball_center(side)
    g = S.normalize(gaze)
    dc, rc = cornea_sphere()
    return S.smin(S.length(q) - F(EYE_R), S.length(q - g * F(dc)) - F(rc), 0.006)


def _front_point(z0, z1, n=64):
    """The most forward point of the skin on the centre line between heights
    z0 and z1 (sphere-traced straight back from in front of the face)."""
    z = np.linspace(z0, z1, n).astype(F)
    o = np.stack([np.zeros(n, F), np.full(n, -2.0, F), z], -1)
    t = np.zeros(n, F)
    for _ in range(120):
        p = o.copy()
        p[:, 1] += t
        t += np.maximum(skin(p), F(1e-4)) * F(0.8)
    y = F(-2.0) + t
    i = int(np.argmin(y))
    return np.array([0.0, y[i], z[i]], F)


def landmarks():
    """Named points on the model (head units) matching the landmarks picked in
    the reference frames (ref_views.json)."""
    flip = np.array([-1.0, 1.0, 1.0], F)
    c, rot, e1, e2, e3, half = EAR
    left = {
        # The picked points are the middle of the opening, which sits a little
        # out from the front of the eyeball because the opening wraps outward.
        'eye_l': EYE_C + np.array([0.02, -EYE_R, 0.0], F),
        # Where the opening visibly ends: the lips meet at |s| ~0.9 (see
        # skin()), on the face's surface. s = 1 is inside the cheek.
        'mouth_corner_l': _mouth_point(np.array([MOUTH_END], F), F(0.0),
                                       np.array([(_mouth_top(F(MOUTH_END)) + _mouth_bot(F(MOUTH_END))) * 0.5], F))[0],
        'ear_l': c + e1 * F(0.01) - e2 * F(0.015),
        'ear_top_l': c + e3 * F(half),
        'ear_bot_l': c - e3 * F(half),
    }
    out = dict(left)
    for k, v in left.items():
        out[k[:-1] + 'r'] = v * flip
    out['mouth'] = np.array([0.0, _lip_front(0.0)[0], (_mouth_top(F(0.0)) + _mouth_bot(F(0.0))) * 0.5], F)
    out['nose_tip'] = _front_point(-0.6, 0.0)
    out['chin'] = _front_point(-1.05, -0.78)
    return out


# ------------------------------------------------------------------ hair
def skull(p):
    """The big forms of the skin without features: what hair sits on. Much
    cheaper than skin(), and the hair never touches the features."""
    return _masses(p, S.mirror_x(p))


# Hairline height round the head, by azimuth (0 = front, 90 = over the ear,
# 180 = back). Raised at the front corners after m24 (the original shows
# more forehead left of the part; the pompadour covers the right side). It drops for the sideburn in front of the ear, climbs over the
# ear, then falls to the nape.
HAIRLINE = np.array([
    (0, 0.58), (22, 0.58), (40, 0.52), (56, 0.40), (66, 0.24), (72, 0.02), (78, -0.12),
    (82, -0.10), (86, 0.20), (100, 0.27), (112, 0.20), (124, -0.10), (145, -0.34), (180, -0.42),
], F)


def _azimuth(p):
    return np.degrees(np.arctan2(p[:, 0], -(p[:, 1] - CRANIUM_C[1]))).astype(F)


def _hairline(p):
    """Negative above the hairline (where hair grows)."""
    psi = np.abs(_azimuth(p))
    h = np.interp(psi, HAIRLINE[:, 0], HAIRLINE[:, 1]).astype(F)
    return (h - p[:, 2]) * F(0.8)


def _ear_bubble(m):
    return S.ellipsoid(m, (0.86, 0.15, -0.09), (0.16, 0.24, 0.33), rot=S.rot_z(-22))


def _scalp_frame(psi, e):
    """Where the ray from the cranium's centre at azimuth psi, elevation e
    (deg) meets the skull, and the skull's outward normal there. (The
    cranium ellipsoid alone is no good: the forehead stands ~0.3 in front of
    it, so locks measured from it were buried in the brow.)"""
    psi, e = np.atleast_1d(np.asarray(psi, F)), np.atleast_1d(np.asarray(e, F))
    a, b = np.radians(psi), np.radians(e)
    u = np.stack([np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)], -1).astype(F)
    lo, hi = np.zeros(len(u), F), np.full(len(u), F(2.0))
    for _ in range(30):
        mid = (lo + hi) * F(0.5)
        inside = skull(CRANIUM_C + mid[:, None] * u) < 0
        lo, hi = np.where(inside, mid, lo), np.where(inside, hi, mid)
    surf = (CRANIUM_C + lo[:, None] * u).astype(F)
    g = S.gradient(skull, surf, F(0.003))
    return surf, (g / np.maximum(S.length(g), 1e-9)[:, None]).astype(F)


def _scalp_point(psi, e, lift):
    """A point `lift` off the skull at azimuth psi, elevation e (deg)."""
    surf, n = _scalp_frame(psi, e)
    return surf + n * np.asarray(lift, F).reshape(-1)[:, None]


# The hair's mass: how far it stands off the skull, by direction (azimuth,
# elevation, as for the locks). The silhouette comes from this; the locks
# lie on its surface and give it its lines. Bumps: (psi, e, spread in psi,
# spread in e (deg), height). Read from the original (m23): tall over the
# front-right (the pompadour), full over the crown and back, fuller at the
# temples than the first pass, flatter left of the part.
HAIR_BASE = 0.05
HAIR_MASS = [
    # (psi, e, spread in psi, spread in e below / above the peak, height).
    # m24 -> m25: the original is taller, much fuller over the crown and
    # back, and wider from hair above and behind the ears. m25 -> m26: the
    # quiff rises nearly straight off the hairline and only rolls forward at
    # the top, so the pompadour's spread below its peak is short (a long one
    # piled hair forward onto the forehead); back and sides fuller still.
    # v3 (after look10): the mass is only a core, ~70% of the silhouette;
    # the locks stand proud of it and make the rest (a full mass read as a
    # smooth helmet with a few streaks).
    (-20, 62, 50, 16, 30, 0.38),     # pompadour
    (178, 36, 75, 30, 32, 0.30),     # crown and back
    (-112, 30, 32, 24, 26, 0.21),    # right side, above and behind the ear
    (108, 32, 32, 24, 26, 0.18),     # left side
    (40, 45, 22, 16, 18, 0.06),      # left of the part
]


def _dir_angles(p):
    """Azimuth and elevation (deg) of points seen from the cranium centre."""
    q = p - CRANIUM_C
    psi = np.degrees(np.arctan2(q[:, 0], -q[:, 1]))
    e = np.degrees(np.arctan2(q[:, 2], np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2)))
    return psi.astype(F), e.astype(F)


def _mass_t(psi, e):
    psi, e = np.asarray(psi, F), np.asarray(e, F)
    t = np.full(psi.shape, F(HAIR_BASE))
    for c_psi, c_e, s_psi, s_lo, s_hi, amp in HAIR_MASS:
        dpsi = (psi - F(c_psi) + F(180)) % F(360) - F(180)
        s_e = np.where(e < F(c_e), F(s_lo), F(s_hi))
        t = t + F(amp) * np.exp(-0.5 * ((dpsi / F(s_psi)) ** 2 + ((e - F(c_e)) / s_e) ** 2))
    return t.astype(F)


def _hair_mass(p):
    """The skull grown by the mass thickness, inside the hairline."""
    psi, e = _dir_angles(p)
    sk = skull(p)
    # Thinning to nothing over the last 0.15 before the hairline, so the
    # locks rise out of the skin there instead of off a ledge (m30).
    ramp = np.clip(-_hairline(p) / F(0.15), 0.0, 1.0)
    d = np.maximum(sk - _mass_t(psi, e) * ramp, -(sk + F(0.08)))
    return S.smax(d, _hairline(p), 0.04)


LOCK_SINK = -0.012  # lock centrelines sit this far *above* the core's surface: each lock stands proud by its thickness


def _lock_path(ctrl, n=18, wave=0.0, waves=1.5, phase=0.0):
    """A lock's centreline from control points (psi, e, lift) and the scalp
    normal under each point. The lock rides on the hair mass: lift is an
    offset from the mass surface (less LOCK_SINK). The angles are splined,
    so a lock can run over the crown, then a lateral wave in azimuth gives
    the hair its S-curve."""
    c = np.asarray(ctrl, F)
    t = np.linspace(0, 1, n, dtype=F)
    # Catmull-Rom through the controls.
    k = len(c) - 1
    seg = np.minimum((t * k).astype(int), k - 1)
    u = t * k - seg
    P = np.concatenate([c[:1], c, c[-1:]], 0)
    p0, p1, p2, p3 = P[seg], P[seg + 1], P[seg + 2], P[seg + 3]
    u = u[:, None]
    q = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    q[:, 0] += wave * np.sin(2 * np.pi * waves * t + phase) * np.sin(np.pi * t)
    surf, nrm = _scalp_frame(q[:, 0], q[:, 1])
    lift = _mass_t(q[:, 0], q[:, 1]) - F(LOCK_SINK) + q[:, 2]
    return (surf + nrm * lift[:, None]).astype(F), nrm


# ----------------------------------------------------------- hair (v2)
# The original's hair is sculpted, not strands: broad flat locks with soft
# lengthwise grooves (strand clumps) and glossy edges. Read from frames 0-22:
#  - The part is on the figure's left (+X), azimuth ~+30.
#  - Right of the part a pompadour: the hair rises off the front hairline,
#    rolls up and back over the top and sweeps toward the figure's right.
#  - A ringlet falls out of the roll over the figure's right brow and curls
#    forward and under (seen as a loop from the front and from the side).
#  - The figure's right side and back: broad locks swept back in stacked
#    S-waves, their thick rounded edges facing forward.
#  - Left of the part: short and smooth, swept back over the ear.
# Each lock is S.lock (a flattened, grooved tube) along a path given as
# (azimuth, elevation, lift) controls on the cranium (_lock_path), lying flat
# on the scalp (up = scalp normal), except the ringlet, whose frame rolls
# with its curl (S.rmf).

def _scalp_n(P):
    """Outward normal of the cranium ellipsoid at (or above) P."""
    g = (np.asarray(P, F) - CRANIUM_C) / (CRANIUM_R * CRANIUM_R)
    return (g / np.maximum(S.length(g), 1e-9)[:, None]).astype(F)


def _prof(n, v, root=0.65, tip=0.12, peak=0.3, end=0.55):
    """Width/thickness along a lock: from root up to v by `peak`, held, then
    tapering to tip*v from `end` to the tip."""
    t = np.linspace(0, 1, n, dtype=F)
    up = np.clip(t / peak, 0, 1)
    dn = np.clip((t - end) / (1 - end), 0, 1)
    up, dn = up * up * (3 - 2 * up), dn * dn * (3 - 2 * dn)
    return (F(v) * (F(root) + F(1 - root) * up) * (F(1) - F(1 - tip) * dn)).astype(F)


# (controls, half-width, half-thickness, wave, waves, phase, grooves, curl)
# Controls are (azimuth, elevation, lift offset from the core's surface).
# curl, if given, is (radius, turns): the lock ends by rolling forward and
# under, like a breaking wave (_curl_end).
# The original, read across frames 0-22: over the top the locks run from
# the crown FORWARD and each breaks into a curl at the front (two or three
# stacked from the forehead back, biggest at the front right); the ringlet
# falls out of the front roll over the right brow; the figure's right side
# is thick locks swept back in stacked waves; left of the part the hair is
# lower and swept back over the ear.
LOCKS = [
    # Top, the pompadour: from the front hairline (roots buried well under
    # the skin, or their rounded ends read as tips of bangs: m29) up and back over the top toward the crown, sweeping to the
    # figure's right. (Crown-to-front locks that rolled down at the front
    # read as a mop with bangs: m28.)
    # The front of the pompadour is the roll (roll(), ROLL): one sheet rolled
    # round a left-right axis. It replaces the four locks that rose off the
    # front hairline here (roots at psi 24, 8, -10, -28) and ran back to the
    # crown. Curling those locks' ends into a roll was tried three ways
    # (look18-20): each ribbon curled on its own and they never made one roll
    # (a fin, a dome, a wall).
    # Filling behind the roll, over the crown.
    # (Starting behind the roll: from e 50-54 they ran through its disk.)
    ([(4, 72, 0), (-20, 80, 0), (-60, 84, 0), (-122, 82, 0), (-170, 70, 0)], 0.18, 0.08, 4, 1.0, 2.9, 6, None),
    ([(-34, 68, 0), (-50, 72, 0), (-88, 74, 0), (-142, 70, 0), (-178, 58, 0)], 0.18, 0.08, 4, 1.0, 0.4, 6, None),
    # The figure's right side: thick locks swept back in stacked waves.
    ([(-56, 18, 0), (-70, 30, 0), (-100, 38, 0), (-136, 34, 0), (-168, 22, 0)], 0.15, 0.070, 7, 1.5, 0.3, 6, None),
    ([(-64, 6, 0), (-78, 16, 0), (-106, 22, 0), (-140, 18, 0), (-172, 6, 0)], 0.15, 0.068, 7, 1.5, 1.6, 6, None),
    ([(-74, -6, 0), (-88, 2, 0), (-114, 6, 0), (-146, 0, 0), (-176, -12, 0)], 0.14, 0.064, 6, 1.5, 2.8, 6, None),
    ([(-100, -16, 0), (-120, -12, 0), (-148, -18, 0), (-176, -30, 0)], 0.13, 0.058, 5, 1.2, 0.9, 5, None),
    # Back: from the crown down to the nape.
    ([(-150, 64, 0), (-162, 42, 0), (-168, 18, 0), (-170, -6, 0), (-170, -26, 0)], 0.15, 0.068, 4, 1.0, 1.0, 6, None),
    ([(176, 66, 0), (174, 44, 0), (172, 18, 0), (170, -8, 0), (168, -28, 0)], 0.15, 0.068, 4, 1.0, 2.2, 6, None),
    ([(150, 62, 0), (152, 40, 0), (150, 16, 0), (148, -8, 0), (146, -24, 0)], 0.14, 0.064, 4, 1.0, 0.2, 6, None),
    # Left of the part: lower, swept back over the ear.
    ([(36, 30, 0), (48, 40, 0), (74, 44, 0), (108, 38, 0), (138, 24, 0)], 0.14, 0.062, 4, 1.0, 0.5, 6, None),
    ([(48, 18, 0), (58, 26, 0), (82, 28, 0), (112, 20, 0), (140, 6, 0)], 0.13, 0.058, 4, 1.0, 1.9, 6, None),
    ([(60, 6, 0), (70, 12, 0), (92, 12, 0), (118, 4, 0), (142, -10, 0)], 0.12, 0.052, 3, 1.0, 2.8, 5, None),
    ([(112, 44, 0), (132, 32, 0), (148, 14, 0), (156, -8, 0)], 0.13, 0.058, 3, 1.0, 0.1, 5, None),
]

# The ringlet: out of the front roll above the figure's right brow, forward
# and down over the forehead, then a loose turn rolling forward and under.
RINGLET = dict(lead=[(-0.16, -0.62, 0.98), (-0.22, -0.90, 0.86), (-0.27, -1.02, 0.72)],
               centre=(-0.28, -1.05, 0.60), axis=(0.72, 0.62, 0.0), r0=0.14, r1=0.09, turn=0.85,
               w=0.085, th=0.05, grooves=5)


def _curl_end(path, nrm, radius, turns, n=22):
    """Continue a lock into a forward roll: from its end the path keeps going
    the way it was heading, turns down toward the head and back under, the
    radius shrinking to 45%. The ribbon's flat face turns with it (it faces
    out from the roll's centre), so the curl reads as a rolled lock, not a
    coiled tube."""
    P = path[-1]
    T = S.normalize(path[-1] - path[-2])
    N = nrm[-1] - (nrm[-1] @ T) * T
    N = N / np.linalg.norm(N)
    B = np.cross(T, N)
    C = P - N * F(radius)
    th = np.linspace(0, 2 * np.pi * turns, n + 1, dtype=F)[1:]
    r = (F(radius) * (F(1) - F(0.55) * th / th[-1])).astype(F)
    radial = np.cos(th)[:, None] * N + np.sin(th)[:, None] * T
    pts = C + r[:, None] * radial + (th / F(2 * np.pi))[:, None] * B * F(0.03)
    return np.concatenate([path, pts], 0).astype(F), np.concatenate([nrm, radial], 0).astype(F)


def _ringlet_path(n=40):
    """The ringlet's centreline: a spline lead-in ending tangent to a spiral."""
    R = RINGLET
    c, ax = np.array(R['centre'], F), S.normalize(np.array(R['axis'], F))
    lead = S.spline(R['lead'], 14)
    u = lead[-1] - c
    u = u - (u @ ax) * ax
    r_start = float(np.linalg.norm(u))
    u = u / r_start
    v = np.cross(ax, u)
    # Roll forward: from the top of the loop the lock first heads away from
    # the head (-Y), so pick v's sign to match.
    if v[1] > 0:
        v = -v
    th = np.linspace(0, 2 * np.pi * R['turn'], n, dtype=F)[1:]
    r = np.interp(th, [0, th[-1]], [r_start, R['r1']]).astype(F)
    sp = c + r[:, None] * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v) + (th / F(2 * np.pi))[:, None] * ax * F(0.02)
    return np.concatenate([lead, sp], 0).astype(F)


# ------------------------------------------------------ the front curl
# The original's front (its frames at q34, q60 and profile): a wide lock comes
# forward off the top of the pompadour, breaks forward and down over the upper
# forehead like a wave and curls back under, so from the figure's right (q34
# round to the profile) you look into its hollow. Measured on the profile
# frame, scaled by the eye-to-chin height (a full head-units fit tilts it
# 13 deg): top z ~1.08, front ~0.28 ahead of the eye, underside ~0.69, the tip
# hooking under just above the brow. It lies on the forehead's upper slope.
# Earlier tries: curling separate locks' ends (look18-20) made a fin, a dome,
# a wall; a sheet rolled the other way, up the front and back over the top
# (look22), read as a band of upright hair on top of the head.
#
# Every point has an azimuth psi round the cranium's vertical axis, and each
# azimuth's half-plane holds the same 2D section, scaled by R0 there, in
# (a, b) = (outward, up) from the axis point:
#   the stem: from under the pompadour's top, forward and down onto the curl;
#   the curl: an elliptic spiral from its top (th_s), forward, down the front,
#     under and back up inside (clockwise seen from the figure's right),
#     shrinking by `shrink`;
#   grooves every `spacing` along the axis (clumps running round the curl).
ROLL = dict(
    psi=(-2.0, -50.0),        # left end (at the part) to right end (the right temple)
    z_c=0.86, z_drop=0.06,    # axis height at the centre, and how much lower at the ends
    z_skin=0.70, gap=0.05,    # the axis stands `gap` in front of the skin at height z_skin
    R0=0.18, R_end=0.13,      # section scale at the centre and at the ends
    rb=1.35,                  # the curl's height over its depth (a tall C)
    th_s=np.radians(110.0), sweep=np.radians(325.0),
    shrink=0.35,              # the radius lost by the inner end, as a fraction
    hth=(0.050, 0.030),       # sheet half-thickness at the start and the inner end
    root=(-2.5, 2.5),         # the stem's root (buried in the pompadour), in units of R0
    spacing=0.075, gdepth=0.3,
)
ROLL_BOX = ((-0.95, -1.25, 0.35), (0.35, 0.20, 1.55))


def _roll_frame(psi):
    """Per azimuth (deg, array): the axis's distance from the cranium's
    vertical axis, its height, and the section's scale R0."""
    R = ROLL
    psi = np.asarray(psi, F)
    pl, pr = R['psi']
    s = np.abs(psi - F(0.5 * (pl + pr))) / F(0.5 * (pl - pr))     # 0 in the middle, 1 at the ends
    zc = F(R['z_c']) - F(R['z_drop']) * s * s
    R0 = F(R['R0']) + (F(R['R_end']) - F(R['R0'])) * s * s
    if 'roll_skin' not in _PATHS:
        tab = np.arange(pr - 10, pl + 11, 1.0, dtype=F)
        rr = np.linspace(0.3, 1.4, 1101, dtype=F)
        rho = []
        for a in np.radians(tab):
            u = np.array([np.sin(a), -np.cos(a), 0.0], F)
            p = np.array([0.0, CRANIUM_C[1], R['z_skin']], F) + rr[:, None] * u
            inside = np.nonzero(skin(p) < 0)[0]
            rho.append(rr[inside.max()] if len(inside) else rr[0])
        _PATHS['roll_skin'] = (tab, np.array(rho, F))
    tab, rho = _PATHS['roll_skin']
    Ra = (np.interp(psi, tab, rho) + R['gap']).astype(F)
    return Ra, zc, R0


def _roll_curve(t):
    """The curl's centre curve in units of R0, at t in [0, 1]: (a, b), its
    derivative, and the half-thickness there."""
    R = ROLL
    th = F(R['th_s']) - t * F(R['sweep'])
    sc = F(1) - F(R['shrink']) * t
    c, s = np.cos(th), np.sin(th)
    rb = F(R['rb'])
    a, b = sc * c, sc * rb * s
    da = -F(R['shrink']) * c + sc * s * F(R['sweep'])
    db = -F(R['shrink']) * rb * s - sc * rb * c * F(R['sweep'])
    h0, h1 = R['hth']
    return a, b, da, db, (F(h0) + (F(h1) - F(h0)) * t).astype(F)


def _roll_section(p):
    """Section coordinates of points: azimuth (clamped to the roll), how far
    past its ends, the axis frame there, and (a, b) in units of R0."""
    R = ROLL
    qx, qy = p[:, 0], p[:, 1] - CRANIUM_C[1]
    psi = np.degrees(np.arctan2(qx, -qy)).astype(F)
    pl, pr = R['psi']
    psc = np.clip(psi, pr, pl)
    Ra, zc, R0 = _roll_frame(psc)
    excess = Ra * np.radians(np.abs(psi - psc)).astype(F)
    a = (np.sqrt(qx * qx + qy * qy) - Ra) / R0
    b = (p[:, 2] - zc) / R0
    return psc, excess, Ra, zc, R0, a, b


def roll(p, info=None):
    """The front curl's distance (see ROLL). With info (a dict), also 'idx',
    'c' (nearest point on the sheet's mid-curve in that section), 'T' (the
    hair's direction there: forward along the stem, then round the curl) and
    'd', as S.lock gives them."""
    R = ROLL
    lo, hi = np.array(ROLL_BOX[0], F), np.array(ROLL_BOX[1], F)
    out = S.length(np.maximum(np.maximum(lo - p, p - hi), 0.0)) + F(S.LOCK_MARGIN)
    idx = np.nonzero(np.all((p >= lo) & (p <= hi), axis=1))[0]
    if len(idx) == 0:
        return out
    psc, excess, Ra, zc, R0, a, b = _roll_section(p[idx])
    # Nearest point on the curl: candidates at the point's (elliptic) polar
    # angle on each winding, and a little either side.
    phi = np.arctan2(b / F(R['rb']), a).astype(F)
    best = np.full(len(a), F(1e3))
    bt = np.zeros(len(a), F)
    for k in (-1, 0, 1, 2):
        t0 = (F(R['th_s']) - phi - F(2 * np.pi * k)) / F(R['sweep'])
        for o in (-0.05, -0.025, 0.0, 0.025, 0.05):
            t = np.clip(t0 + F(o), 0, 1).astype(F)
            ca, cb, _, _, h = _roll_curve(t)
            d = np.sqrt((a - ca) ** 2 + (b - cb) ** 2) * R0 - h
            better = d < best
            best = np.where(better, d, best)
            bt = np.where(better, t, bt)
    # The stem, from its root to the curl's start.
    ra, rbb = (F(x) for x in R['root'])
    sa, sb, _, _, _ = _roll_curve(np.zeros(1, F))
    sa, sb = F(sa[0]), F(sb[0])
    da, db = sa - ra, sb - rbb
    u = np.clip(((a - ra) * da + (b - rbb) * db) / (da * da + db * db), 0, 1)
    sta, stb = ra + u * da, rbb + u * db
    d_stem = np.sqrt((a - sta) ** 2 + (b - stb) ** 2) * R0 - F(R['hth'][0])
    d2 = S.smin(best, d_stem, 0.02)
    # Clumps running round the curl.
    s_len = F(0.9) * np.radians(psc).astype(F)
    d2 = d2 + F(R['gdepth']) * F(R['hth'][0]) * (F(0.5) - F(0.5) * np.cos(F(2 * np.pi) * s_len / F(R['spacing'])))
    d = np.where(excess > 0, np.sqrt(np.maximum(d2, 0) ** 2 + excess ** 2), d2).astype(F)
    out[idx] = d
    if info is not None:
        use_stem = d_stem < best
        ca, cb, ta, tb, _ = _roll_curve(bt)
        c_a = np.where(use_stem, sta, ca) * R0
        c_b = np.where(use_stem, stb, cb) * R0
        ta = np.where(use_stem, da, ta)
        tb = np.where(use_stem, db, tb)
        rad = np.radians(psc)
        uu = np.stack([np.sin(rad), -np.cos(rad), np.zeros_like(rad)], 1).astype(F)
        zz = np.array([0.0, 0.0, 1.0], F)
        base = np.stack([np.zeros_like(rad), np.full_like(rad, CRANIUM_C[1]), zc], 1)
        C = base + (Ra + c_a)[:, None] * uu + c_b[:, None] * zz
        T = ta[:, None] * uu + tb[:, None] * zz
        T = T / np.maximum(S.length(T), 1e-9)[:, None]
        info.update(idx=idx, c=C.astype(F), T=T.astype(F), d=d)
    return out


def _roll_hollow(p):
    """Where the pompadour mass must not be: inside the curl's outer winding
    (so its hollow is open), and above the stem's line from the root forward
    (so the stem is the top of the hair there, not buried under the mass).
    The mass is cut 0.02 short, so it tucks under the sheet (flush, it left a
    sliver of gap wherever a groove dips)."""
    R = ROLL
    psc, excess, Ra, zc, R0, a, b = _roll_section(p)
    rb = F(R['rb'])
    phi = np.arctan2(b / rb, a).astype(F)
    t1 = np.clip(np.mod(F(R['th_s']) - phi, F(2 * np.pi)) / F(R['sweep']), 0, 1).astype(F)
    _, _, _, _, h = _roll_curve(t1)
    e = np.sqrt(a * a + (b / rb) ** 2)
    inside = (e - (F(1) - F(R['shrink']) * t1)) * R0 - h + F(0.02)
    ra, rbb = (F(x) for x in R['root'])
    sa, sb, _, _, _ = _roll_curve(np.zeros(1, F))
    da, db = F(sa[0]) - ra, F(sb[0]) - rbb
    ln = np.sqrt(da * da + db * db)
    na, nb = -db / ln, da / ln                      # the stem's upper side
    above = F(R['hth'][0] - 0.02) - ((a - ra) * na + (b - rbb) * nb) * R0
    # (A hard max left a sheer wall of mass behind the root: rounded.)
    above = S.smax(above, (ra - a) * R0, 0.08)
    d = np.minimum(inside, above)
    return np.where(excess > 0, np.sqrt(np.maximum(d, 0) ** 2 + excess ** 2), d).astype(F)


def roll_locks(n=None):
    """The curl as lock paths for strands (strands.fill_lock): one per groove
    lobe along the axis, forward along the stem and round the curl, `up` the
    sheet's outer side. Returns [(path, ups, w, th, grooves)]."""
    R = ROLL
    pl, pr = R['psi']
    n = n or max(int(0.9 * np.radians(pl - pr) / R['spacing']), 2)
    ra, rbb = R['root']
    out = []
    for psi in np.linspace(pr + (pl - pr) * 0.5 / n, pl - (pl - pr) * 0.5 / n, n):
        Ra, zc, R0 = (float(np.ravel(x)[0]) for x in _roll_frame(np.array([psi], F)))
        t = np.linspace(0, 1, 64, dtype=F)
        ca, cb, ta, tb, h = _roll_curve(t)
        st = np.linspace(0, 1, 12, dtype=F)[:-1]
        a = np.concatenate([ra + st * (ca[0] - ra), ca]) * R0
        b = np.concatenate([rbb + st * (cb[0] - rbb), cb]) * R0
        ta = np.concatenate([np.full(len(st), ca[0] - ra, F), ta])
        tb = np.concatenate([np.full(len(st), cb[0] - rbb, F), tb])
        hh = np.concatenate([np.full(len(st), R['hth'][0], F), h])
        ln = np.hypot(ta, tb)
        na, nb = -tb / ln, ta / ln
        u = np.array([np.sin(np.radians(psi)), -np.cos(np.radians(psi)), 0.0])
        z = np.array([0.0, 0.0, 1.0])
        base = np.array([0.0, CRANIUM_C[1], zc])
        path = base + (Ra + a)[:, None] * u + b[:, None] * z
        ups = na[:, None] * u + nb[:, None] * z
        w = np.full(len(path), R['spacing'] * 0.5)
        out.append((path.astype(F), ups.astype(F), w.astype(F), hh.astype(F), 4))
    return out


_PATHS = {}


def _locks():
    """Every lock as (path, ups, widths, thicknesses, grooves), built once."""
    if 'locks' not in _PATHS:
        out = []
        for ctrl, w, th, wave, waves, ph, g, curl in LOCKS:
            path, nrm = _lock_path(ctrl, n=28, wave=wave, waves=waves, phase=ph)
            if curl:
                path, nrm = _curl_end(path, nrm, *curl)
                n = len(path)
                out.append((path, nrm, _prof(n, w, end=0.62, tip=0.3), _prof(n, th, root=0.8, end=0.62, tip=0.45), g))
            else:
                n = len(path)
                # Roots under the skin (lift < 0) start narrow, so locks rising
                # side by side part instead of merging into a band (look11).
                root = 0.4 if ctrl[0][2] < 0 else 0.65
                out.append((path, nrm, _prof(n, w, root=root), _prof(n, th, root=0.8, tip=0.3), g))
        # (The ringlet, RINGLET, is gone: it was a narrow stand-in for the
        # front curl, roll(), which now hangs where it did.)
        _PATHS['locks'] = out
    return _PATHS['locks']


HAIR_GROOVE = 0.28     # groove depth, as a fraction of the section: deep clumps (0.16 read as faint streaks, look10)


def _hair_cap(p):
    """The short layer that follows the skull inside the hairline (under the
    locks; it shows at the sideburns, round the ears and at the nape)."""
    m = S.mirror_x(p)
    sk = skull(p)
    z = p[:, 2]
    t = F(0.035) + F(0.04) * np.clip((z - F(0.2)) / F(0.6), 0, 1)
    d = np.maximum(sk - t, -(sk + F(0.08)))
    d = S.smax(d, _hairline(p), 0.03)
    return S.ssub(d, _ear_bubble(m), 0.03)


def hair(p, info=None):
    """Head hair: the cap and the mass, plus the locks on it (see LOCKS).
    With info (a list), each lock appends its S.lock info dict, the cap a
    None."""
    # The roll's hollow is carved out of the mass, so it stays open.
    mass = S.smax(_hair_mass(p), -_roll_hollow(p), 0.03)
    d = S.smin(_hair_cap(p), mass, 0.04)
    if info is not None:
        info.append(None)
    for path, ups, w, th, g in _locks():
        li = {} if info is not None else None
        d = S.smin(d, S.lock(p, path, ups, w, th, grooves=g, gdepth=HAIR_GROOVE, info=li), 0.018)
        if info is not None:
            info.append(li)
    ri = {} if info is not None else None
    d = S.smin(d, roll(p, ri), 0.02)
    if info is not None:
        info.append(ri)
    m = S.mirror_x(p)
    return S.ssub(d, _ear_bubble(m), 0.03)


def hair_attrs(v, n):
    """Per-vertex attributes for the hair shader: 'strand', the direction of
    the hair (along the nearest lock; on the cap, combed back and down), and
    'axis' (below)."""
    info = []
    hair(v, info)
    best = np.full(len(v), np.inf, F)
    T = np.zeros_like(v)
    # Cap: back and down, in the scalp's tangent plane.
    comb = np.array([0.0, 0.8, -0.6], F)
    nn = _scalp_n(v)
    T[:] = comb - (nn @ comb)[:, None] * nn
    C = (v - n * F(0.05)).astype(F)
    best[:] = np.abs(np.minimum(_hair_cap(v), _hair_mass(v))) + F(0.01)
    for li in info[1:]:
        if not li:
            continue
        idx, dl = li['idx'], np.abs(li['d'])
        sel = dl < best[idx]
        best[idx[sel]] = dl[sel]
        T[idx[sel]] = li['T'][sel]
        C[idx[sel]] = li['c'][sel]
    # Square off against the surface normal so the strand lies in the surface.
    T = T - (T * n).sum(1)[:, None] * n
    T = T / np.maximum(S.length(T), 1e-9)[:, None]
    # 'axis' is the nearest point on the lock's centreline: the shader's
    # strand streaks are noise of (position - axis), which changes round the
    # lock but hardly along it.
    return {'strand': T.astype(F), 'axis': C}


HAIR_BOX = ((-1.25, -1.32, -0.6), (1.25, 1.5, 1.75))


def _snap(points, hgt=0.0, iters=12):
    """Pull curve points onto the skin, then lift them off it by hgt."""
    v = np.asarray(points, F)
    for _ in range(iters):
        d = skin(v)
        g = S.gradient(skin, v, F(0.002))
        g = g / np.maximum(S.length(g), 1e-9)[:, None]
        v = v - d[:, None] * g
    g = S.gradient(skin, v, F(0.002))
    g = g / np.maximum(S.length(g), 1e-9)[:, None]
    return (v + g * F(hgt)).astype(F)


_CACHE = {}


def _snapped(key, ctrl, n, hgt):
    if key not in _CACHE:
        _CACHE[key] = _snap(S.bezier(ctrl, n), hgt)
    return _CACHE[key]


def _skin_n(v):
    g = S.gradient(skin, np.asarray(v, F), F(0.002))
    return (g / np.maximum(S.length(g), 1e-9)[:, None]).astype(F)


def _on_skin(key, ctrl, n, hgt):
    """A path snapped onto the skin, and the skin normal under each point."""
    if key not in _CACHE:
        path = _snap(S.bezier(ctrl, n), hgt)
        _CACHE[key] = (path, _skin_n(path))
    return _CACHE[key]


def brows(p):
    """Thick, flat painted-on strokes, as in the original: a blunt inner end,
    an arch peaking two thirds out, a long taper to the outer tip; they lie
    on the skin (up = skin normal) and stand just off it, with strand grooves
    along their length."""
    m = S.mirror_x(p)
    path, nrm = _on_skin('brow2', [(0.07, -0.84, 0.36), (0.26, -0.84, 0.47), (0.40, -0.76, 0.46), (0.56, -0.62, 0.37)], 24, 0.010)
    t = np.linspace(0, 1, len(path), dtype=F)
    # Smooth bold strokes: ribbed grooves made them read as caterpillars
    # (look10); the strand texture is left to the shader.
    w = BROW_W(t)
    # Flatter than the sculpted stroke (0.016-0.020): rendered as strands
    # over a thick tube, the brow read as a black sausage (face12 brows).
    th = np.interp(t, [0, 0.1, 0.7, 1], [0.008, 0.010, 0.008, 0.004]).astype(F)
    return S.lock(m, path, nrm, w, th, k=0.004)


def BROW_W(t):
    return np.interp(t, [0, 0.08, 0.3, 0.65, 1], [0.036, 0.050, 0.052, 0.036, 0.010]).astype(F)


def STACHE_W(t):
    # Longer taper to a finer tail for the longer sweep.
    return np.interp(t, [0, 0.2, 0.5, 0.75, 1], [0.019, 0.029, 0.031, 0.020, 0.006]).astype(F)


def smoothstep(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return (u * u * (3 - 2 * u)).astype(F)


def _band(v, path, nrm, wfun):
    """Where points sit on a stroke (brow, moustache): t along it, 0 to 1,
    and e across it in units of its half-width wfun(t): 0 on the centreline,
    +1 at the outline on the upper side (+Z), -1 on the lower. Across only:
    the full distance to the path also counts the stroke's thickness."""
    m = S.mirror_x(v)
    # (In chunks: it is called on every point of every strand.)
    i = np.concatenate([np.argmin(np.linalg.norm(m[a:a + 100000, None, :] - path[None, :, :], axis=2), axis=1)
                        for a in range(0, len(m), 100000)]) if len(m) else np.zeros(0, int)
    T = np.gradient(path, axis=0)
    T = T / np.linalg.norm(T, axis=1, keepdims=True)
    B = np.cross(nrm, T)
    B = B * np.where(B[:, 2] < 0, F(-1), F(1))[:, None]
    B = B / np.linalg.norm(B, axis=1, keepdims=True)
    t = (i / (len(path) - 1)).astype(F)
    return t, (((m - path[i]) * B[i]).sum(1) / wfun(t)).astype(F)


# Density of the facial hair, 0 to 1, as a groom's density map is painted:
# nothing at the outline, a few hairs, more, then full in the middle
# (smoothstep), so every edge fades instead of ending in a line.
def brow_density(v):
    path, nrm = _on_skin('brow2', [(0.07, -0.84, 0.36), (0.26, -0.84, 0.47), (0.40, -0.76, 0.46), (0.56, -0.62, 0.37)], 24, 0.010)
    t, e = _band(v, path, nrm, BROW_W)
    # The lower edge fades over a narrower band than the upper (it is the
    # crisper edge in the original); the inner end feathers in too.
    d = np.where(e >= 0, smoothstep(0.0, 0.55, 1 - e), smoothstep(0.0, 0.35, 1 + e))
    return (d * (0.3 + 0.7 * smoothstep(0.0, 0.18, t))).astype(F)


def stache_density(v):
    path, nrm = _stache_path()
    t, e = _band(v, path, nrm, STACHE_W)
    # A little thinner where the two halves meet under the nose.
    return (smoothstep(0.0, 0.6, 1 - np.abs(e)) * (0.5 + 0.5 * smoothstep(0.0, 0.12, t))).astype(F)


def goatee_density(v):
    return smoothstep(0.0, 0.65, 1 - np.sqrt(goatee_u(v)))


def brow_edge(v):
    """0 on a brow's centreline, 1 at its outline (top or bottom edge, or
    the tail), for feathering its strands."""
    m = S.mirror_x(v)
    path, _ = _on_skin('brow2', [(0.07, -0.84, 0.36), (0.26, -0.84, 0.47), (0.40, -0.76, 0.46), (0.56, -0.62, 0.37)], 24, 0.010)
    d = np.linalg.norm(m[:, None, :] - path[None, :, :], axis=2)
    i = np.argmin(d, axis=1)
    t = (i / (len(path) - 1)).astype(F)
    return np.clip(d[np.arange(len(v)), i] / BROW_W(t), 0.0, 1.0).astype(F)


def brow_below(v):
    """1 below a brow's centreline (toward the eye), 0 above it."""
    m = S.mirror_x(v)
    path, _ = _on_skin('brow2', [(0.07, -0.84, 0.36), (0.26, -0.84, 0.47), (0.40, -0.76, 0.46), (0.56, -0.62, 0.37)], 24, 0.010)
    i = np.argmin(np.linalg.norm(m[:, None, :] - path[None, :, :], axis=2), axis=1)
    return np.clip(-(m[:, 2] - path[i, 2]) / 0.01, 0.0, 1.0).astype(F)


# Front edge at -1.0: the inner ends reach y -0.957, and at -0.95 the box cut
# their caps open (a skin-coloured crescent in each brow, look10-14).
BROW_BOX = ((-0.66, -1.0, 0.24), (0.66, -0.45, 0.56))


# The moustache follows the top of the mouth (the smile), a band over the
# upper lip from under the nose out to just past each corner. The original's
# is a soft, even band with no curl at the ends; ours was a thin handlebar
# whose ends curled up past the corners (final_wolf front, q34).
def _front_skin(x, z):
    """The front-most skin point at each (x, z), found along +y from in front
    of the face. (Snapping a point in front of the lips to the nearest skin
    pulled it sideways into the crease beside the nose wing.)"""
    ys = np.linspace(-1.3, -0.3, 1001).astype(F)
    out = []
    for x_, z_ in zip(np.atleast_1d(x), np.atleast_1d(z)):
        P = np.stack([np.full_like(ys, x_), ys, np.full_like(ys, z_)], 1).astype(F)
        d = skin(P)
        i = int(np.argmax(d < 0))
        out.append((float(x_), float(ys[i - 1] + d[i - 1] / (d[i - 1] - d[i]) * (ys[i] - ys[i - 1])), float(z_)))
    return out


def _stache_ctrl():
    ss = np.array([0.0, 0.35, 0.7, 0.92], F)
    up = np.array([0.047, 0.047, 0.045, 0.039], F)     # band centre above the opening
    x = F(MOUTH_W) * np.sin(np.radians(F(MOUTH_A) * ss)) / np.sin(np.radians(F(MOUTH_A)))
    z = _mouth_top(ss) + up
    # Past the corners, out toward the cheeks and rising a little: the
    # original's sweep runs well past the mouth (ours stopped at x 0.32,
    # just past the corner at 0.305: the user asked for a longer one).
    # Explicit x, since the mouth's arc turns back, not out, past its corner.
    top = float(_mouth_top(np.array([1.0], F))[0])
    x = np.concatenate([x, np.array([0.345, 0.385], F)])
    z = np.concatenate([z, np.array([top + 0.034, top + 0.046], F)])
    return _front_skin(x, z)


def _stache_path():
    # Through every control point (Catmull-Rom): S.bezier takes 3 or 4
    # points and silently used the first 4 of these, so the moustache always
    # ended at the 4th, at the mouth corner.
    if 'stache7' not in _CACHE:
        path = _snap(S.spline(_stache_ctrl(), 30), 0.014)
        _CACHE['stache7'] = (path, _skin_n(path))
    return _CACHE['stache7']


def moustache(p):
    """A soft band over the upper lip, as in the original: full width under
    the nose, a little fuller over the sides of the lip, tapering past the
    corners; it lies on the skin and stands just off it."""
    m = S.mirror_x(p)
    path, nrm = _stache_path()
    t = np.linspace(0, 1, len(path), dtype=F)
    # Thin under the nose, full over the sides of the lip (the original's two
    # wings meeting in the middle); a thin core: the strands make the body
    # and the soft edge (a thick core read as a black bar: facial_cmp).
    w = STACHE_W(t)
    th = np.interp(t, [0, 0.4, 0.85, 1], [0.009, 0.011, 0.008, 0.004]).astype(F)
    d = S.lock(m, path, nrm, w, th, k=0.006)
    # kept off the nose wings: lying on the skin, the band climbed them and
    # stood up as two horns either side of the nose (facial_hair_shapes)
    return S.smax(d, -S.ellipsoid(p, (0.0, -0.945, -0.360), (0.185, 0.10, 0.072)), 0.012).astype(F)


STACHE_BOX = ((-0.46, -1.02, -0.56), (0.46, -0.56, -0.34))

# The goatee is a rounded tuft on the chin ball, wrapping under the chin
# (the original's front, q34 and q60 frames): its top an arch well below the
# lower lip, bare skin between. Hair covers the skin inside an ellipsoid
# round the chin, thickest in the middle and fading to nothing at the
# outline. (It was a soul patch running into a pointed beard hanging below
# the chin, which read as a black diamond.)
# Lower, wider and less tall than first tried (tuft1 sat mid-chin as an
# upright oval): the original's tuft is on the chin's bottom, its top well
# down from the lip, about 0.42 wide.
GOATEE_C = np.array([0.0, -0.72, -0.98], F)
GOATEE_R = np.array([0.22, 0.20, 0.145], F)


def goatee_u(p):
    """0 at the middle of the goatee, 1 at its outline."""
    q = (np.asarray(p, F) - GOATEE_C) / GOATEE_R
    return (q * q).sum(1).astype(F)


def goatee(p):
    sk = skin(p)
    q = (p - GOATEE_C) / GOATEE_R
    u = (q * q).sum(1)
    # fuller toward the front of the chin's underside, where the original's
    # tuft stands out in profile
    fr = np.clip((F(-0.62) - p[:, 1]) / F(0.18), 0.0, 1.0) * np.clip((F(-0.86) - p[:, 2]) / F(0.12), 0.0, 1.0)
    dome = F(0.022) * (F(1.0) + F(0.7) * fr) * np.clip(F(1.0) - u, 0.0, 1.0) ** F(0.6)
    # Only a surface for the strands to root on (not rendered: as a dark
    # matte shell it read as a grey patch under the hairs, fh_zoom). Thin,
    # so the roots sit near the skin and the strands make the volume.
    layer = sk - (dome - F(0.004))
    d = np.maximum(layer, -(sk + F(0.02)))
    return np.maximum(d, (np.sqrt(u) - F(1.0)) * F(0.18)).astype(F)


GOATEE_BOX = ((-0.26, -0.96, -1.16), (0.26, -0.46, -0.80))

# Mesh cache keys for the facial hair (build_hero sdf_part): change one when
# its shape changes, so --cache does not reuse the old mesh.
FACE_HAIR_KEY = {'brows': 'flat1', 'moustache': 'lipband5', 'goatee': 'tuft4'}


# ---------------------------------------------------------- strand combs
# Comb directions for the strands grown over the facial hair (strands.py):
# per point (with the surface normal), the way the hair lies there. Each is
# worked out on the +X side and mirrored.

def _path_comb(v, n, path, pnrm, along, across):
    """Directions from a stroke's path: `along` the path and `across` it
    (toward its top edge, +Z), weighted by s, 0 at the path's start to 1 at
    its end; along(s) and across(s) are arrays of weights."""
    m = S.mirror_x(v)
    sgn = np.where(v[:, 0] < 0, F(-1), F(1))
    d = np.linalg.norm(m[:, None, :] - path[None, :, :], axis=2)
    i = np.argmin(d, axis=1)
    T = np.gradient(path, axis=0)
    T = (T / np.linalg.norm(T, axis=1, keepdims=True))[i]
    up = np.cross(pnrm[i], T)
    up = up * np.where(up[:, 2] < 0, F(-1), F(1))[:, None]
    up = up / np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-9)
    s = (i / (len(path) - 1)).astype(F)
    out = T * along(s)[:, None] + up * across(s)[:, None]
    out[:, 0] *= sgn
    return out.astype(F)


def brow_comb(v, n):
    """Inner end: the hairs stand up; along the arch they lie outward, a
    little up; at the tail, straight along it."""
    path, nrm = _on_skin('brow2', [(0.07, -0.84, 0.36), (0.26, -0.84, 0.47), (0.40, -0.76, 0.46), (0.56, -0.62, 0.37)], 24, 0.010)
    # Only the inner end stands up; from a fifth of the way along, the hairs
    # sweep outward along the arch. (0.95 (1-s)^1.5 kept the inner half
    # combed up at ~50 deg: as long fine strands, its lower edge read as a
    # curtain of upright hairs: face14 brows.)
    return _path_comb(v, n, path, nrm, lambda s: 0.5 + 0.5 * s, lambda s: 0.8 * (1 - s) ** 3 + 0.15)


def brow_comb_real(v, n):
    """brow_comb with the hairs above the centreline leaning down and those
    below leaning up, so they meet along it in a herringbone, the way real
    brow hair grows (combed all one way the brow read as a painted stroke)."""
    path, nrm = _on_skin('brow2', [(0.07, -0.84, 0.36), (0.26, -0.84, 0.47), (0.40, -0.76, 0.46), (0.56, -0.62, 0.37)], 24, 0.010)
    up = _path_comb(v, n, path, nrm, lambda s: 0.0 * s, lambda s: 1.0 + 0.0 * s)
    _, e = _band(v, path, nrm, BROW_W)
    return (brow_comb(v, n) - (0.35 * np.clip(e, -1.0, 1.0))[:, None] * up).astype(F)


def stache_density_real(v):
    """stache_density thinned over the outer quarter, so each end runs out
    in a few wisps instead of a full band curling up as a hook; full under
    the nose (stache_density halves it there, and with the halves combed
    apart the skin showed through the middle as a reddish parting, where the
    original's band runs on unbroken: the user, stage 3)."""
    path, nrm = _stache_path()
    t, e = _band(v, path, nrm, STACHE_W)
    full = smoothstep(0.0, 0.6, 1 - np.abs(e))
    return (full * (1.0 - 0.85 * smoothstep(0.72, 1.0, t))).astype(F)


def stache_trim_real(v):
    """Where the moustache's hairs may run (the groom's trim): its density,
    with the band's lower half twice as deep. The roots stay on the band,
    but the hairs combed down from it hang on over the upper lip's red to
    about its edge, as the original's do: cut at the band's own outline,
    they left the whole upper lip bare below a ruled edge, and closed for the
    smirk it showed as a pale strip under the moustache that read as teeth
    (the user: "looks like he has something in his mouth")."""
    path, nrm = _stache_path()
    t, e = _band(v, path, nrm, STACHE_W)
    e = np.where(e < 0, 0.5 * e, e)
    full = smoothstep(0.0, 0.6, 1 - np.abs(e))
    return (full * (1.0 - 0.85 * smoothstep(0.72, 1.0, t))).astype(F)


def stache_comb(v, n):
    """Down from under the nose, sweeping outward along the lip."""
    path, nrm = _stache_path()
    # Mostly along the lip, outward, a little down: combed across the band
    # (down), the hairs rooted on its top edge read as bristles (fh_zoom3),
    # and long ones carried the dense middle over the edges (face16).
    return _path_comb(v, n, path, nrm, lambda s: 0.75 + 0.25 * s, lambda s: -(0.25 - 0.12 * s))


def stache_comb_real(v, n):
    """Down and outward from the centre, fanning flatter toward the ends,
    the way moustache hair grows (combed mostly along the lip, it read as a
    band of horizontal strokes: r4 f1). Under the nose the hairs fall
    straight down, the outward sweep coming in over the first sixth of each
    half: swept outward from the very middle, the two halves fanned apart
    there and left a V of bare skin between them."""
    path, nrm = _stache_path()
    return _path_comb(v, n, path, nrm, lambda s: (0.6 + 0.3 * s) * smoothstep(0.0, 0.16, s),
                      lambda s: -(0.55 - 0.3 * s))


GOATEE_TIP = np.array([0.0, -0.80, -1.10], F)


def goatee_comb(v, n):
    """Down the front of the chin and forward under it, all drawn toward one
    point just below the chin's front, so the tuft tapers to a soft point the
    way the original's does; at the outline, a little outward and down so
    its edge frays. (Hairs combed straight down, all parallel, read as a
    bristle brush: fh_zoom2, fh_zoom3.)"""
    under = np.clip(-n[:, 2] - 0.3, 0.0, 1.0)[:, None]
    to_tip = GOATEE_TIP - v
    to_tip = to_tip / np.maximum(np.linalg.norm(to_tip, axis=1, keepdims=True), 1e-6)
    down = np.array([0.0, -0.1, -1.0], F)[None]
    d = to_tip + 0.8 * down * (1 - under)
    out = (v - GOATEE_C) / GOATEE_R
    out[:, 2] = np.minimum(out[:, 2], 0.0)
    out = out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
    d = d + (0.6 * np.clip(goatee_u(v) - 0.5, 0.0, 1.0))[:, None] * out
    # Wisps: a smooth random swirl over the surface (neighbours turn
    # together), stronger toward the outline, so the hairs there don't stand
    # in parallel rows like posts.
    r = np.random.default_rng(11)
    K = r.normal(0, 1, (6, 3))
    K = K / np.linalg.norm(K, axis=1, keepdims=True) * r.uniform(90, 160, (6, 1))
    D = r.normal(0, 1, (6, 3))
    D = D / np.linalg.norm(D, axis=1, keepdims=True)
    sw = np.sin(v @ K.T + r.uniform(0, 2 * np.pi, 6)) @ D
    e = np.clip((goatee_u(v) - 0.3) / 0.7, 0.0, 1.0)
    return (d + (0.6 * (0.3 + 0.7 * e))[:, None] * sw).astype(F)


def lash_strands(rng, n=170, group=4):
    """Both eyes' upper lashes as strands: a dense row of fine hairs along
    the upper rim, graded the way the original's are: none at the inner
    corner, a few, more, then full from a third of the way out, thinning
    again right at the outer corner. Neighbours gather in small groups
    whose tips meet, the little pointed clumps a lash line makes.
    Returns (C, S, 3) in head space. (22 lashes fanned into 3 thick
    hairs each read as sparse black spikes: the user, facial_hair_v3.)"""
    # Rim positions drawn from the density (rejection sampling).
    s = rng.random(n * 6).astype(F)
    dens = smoothstep(0.0, 0.35, s) * (1 - 0.7 * smoothstep(0.85, 1.0, s))
    s = np.sort(s[rng.random(len(s)) < dens][:n])
    rim = np.interp(s, [0, 1], [0.10, 0.97]).astype(F)
    paths = np.stack(_lash_paths_at(rim, s)).astype(F)
    C, Sn, _ = paths.shape
    t = np.linspace(0, 1, Sn, dtype=F)[None, :, None]
    # Each hair a little shorter or longer; tips spread a little; roots a
    # hair's breadth apart along the lid.
    k = rng.uniform(0.75, 1.05, C).astype(F)[:, None, None]
    P = paths[:, :1] + (paths - paths[:, :1]) * k
    L = np.linalg.norm(np.diff(paths, axis=1), axis=2).sum(1)[:, None, None]
    jit = rng.normal(0, 1, (C, 1, 3)).astype(F) * F(0.05) * L
    jit[..., 1] *= 0.3
    P = P + jit * t ** 1.5 + rng.normal(0, 1, (C, 1, 3)).astype(F) * F(0.0004)
    # Groups of neighbours drawn together toward the tip.
    g = np.arange(C) // group
    for gi in np.unique(g):
        m = g == gi
        P[m] = P[m] + (P[m].mean(0, keepdims=True) - P[m]) * (F(0.55) * t[0] ** 2)
    P = (P + EYE_C).astype(F)
    Q = P.copy()
    Q[:, :, 0] *= -1
    return np.concatenate([P, Q])
