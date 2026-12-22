"""
Facial expression channels for the animated hero: the micro expressions
that keep the face alive on top of the modelled grin.

A fixed grin reads as a mask; a real face never holds still. Each channel
here is one muscle action from Ekman and Friesen's Facial Action Coding
System (FACS), written as a smooth displacement field in head space (rest
pose, head units: chin z -1, crown +1, the face toward -Y). At weight 1 a
point moves by the field; weights are keyed per frame (clips.py) and summed
by a Geometry Nodes modifier before the armature (rig.add_face), so the
skin, the facial hair strands, the teeth and the tongue all move together
however the head is posed.

  brow_up_L/R  AU1+2 brow raiser (frontalis): the brows lift and the
               forehead above them a little. The greeting eyebrow flash.
  brow_in      AU4 brow lowerer (corrugator): the inner brows down and
               together. Concentration, a thinking frown.
  brow_joy_L/R AU1 inner brow raiser, as far as a cartoon takes it: the inner
               end comes up most, so his confident V opens into a round
               arch. Without it every grin under those brows was a
               villain's (the Work act, 2026-12-16: the page sees him from
               36 degrees above, which steepens the V).
  cheek_L/R    AU6 cheek raiser (orbicularis oculi): the cheek apples lift
               toward the eyes. With a smile it is what makes a smile read
               as felt (the Duchenne marker) rather than polite.
  smile_L/R    AU12 lip corner puller (zygomatic major): the mouth corners
               up and back toward the ears; negative relaxes the grin.
  jaw          AU26 jaw drop: the lower lip, chin, lower teeth and goatee
               turn about the jaw hinge in front of the ears.

The lids are not moved here: the squint (AU7 lid tightener, the lower lid
pushed up in a real smile) rotates the lids about the eyeball like the
blink does (rig.blink_rotation), so they stay on the eye.

Amplitudes are for weight 1; the clips use them in fractions (micro
expressions are small).
"""

from __future__ import annotations

import numpy as np

import figure as FG

F = np.float32

# The fields' amounts at weight 1 (head units; the jaw in radians).
AMP = dict(brow_up=0.055, brow_in=0.030, cheek=0.060, smile=0.040, jaw=float(np.radians(5.0)))
# The brow's line on the skin (+X side), inner end to outer tip (figure.brows).
BROW_PTS = np.array([(0.07, -0.84, 0.36), (0.26, -0.84, 0.47), (0.40, -0.76, 0.46), (0.56, -0.62, 0.37)], F)
CHEEK_C = np.array([0.40, -0.70, -0.27], F)   # the cheek apple, under the outer half of the eye
JAW_HINGE = np.array([0.0, 0.08, -0.22], F)   # the jaw turns about X through here (in front of the ear canal)
TRANS = ('brow_up_L', 'brow_up_R', 'brow_joy_L', 'brow_joy_R', 'brow_in', 'cheek_L', 'cheek_R', 'smile_L', 'smile_R', 'jaw', 'close',
         'close_smile_L', 'close_smile_R', 'relax_L', 'relax_R', 'close_relax_L', 'close_relax_R')


def derived(face):
    """The weights the face modifier is keyed with, from a clip's face dict.
    A negative smile (the grin let go: the smirk's other corner, neutral,
    the "oh") drives its own channel, relax, which only lets the corner
    settle down and in: run backward, the smile's corner tuck and mound
    turned into a knob at the corner and a dent beside it. The combination
    correctives take the product of the two channels they correct."""
    out = dict(face)
    cl = float(face.get('close', 0.0))
    for sd in ('L', 'R'):
        sm = float(face.get('smile_' + sd, 0.0))
        out['smile_' + sd], out['relax_' + sd] = max(sm, 0.0), max(-sm, 0.0)
        out['close_smile_' + sd] = cl * max(sm, 0.0)
        out['close_relax_' + sd] = cl * max(-sm, 0.0)
    return out


def _ss(a, b, x):
    t = np.clip((np.asarray(x, F) - F(a)) / F(b - a), 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(F)


def _unit(v):
    v = np.asarray(v, F)
    return (v / np.linalg.norm(v)).astype(F)


def _polyline_dist(p, pts):
    d = np.full(len(p), np.inf, F)
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a
        t = np.clip(((p - a) @ ab) / F(ab @ ab), 0.0, 1.0)
        d = np.minimum(d, np.linalg.norm(p - (a + t[:, None] * ab), axis=1))
    return d.astype(F)


def _mirror(p, side):
    q = np.array(p, F, copy=True)
    q[:, 0] *= side
    return q


def _vec(w, v, side, amp):
    """w (N,) times direction v given in the +X frame, mirrored to `side`."""
    v = np.array(v, F, copy=True)
    v[0] *= side
    return (w[:, None] * v[None, :] * F(amp)).astype(F)


def _corner():
    """The mouth corner (+X), where the lips meet."""
    s = np.array([FG.MOUTH_END + 0.02], F)
    z = 0.5 * (FG._mouth_top(s) + FG._mouth_bot(s))
    return FG._mouth_point(s, F(0.0), z.astype(F))[0]


_EYE_FAR = (0.30, 0.42)   # no brow or cheek motion this close to the eye's centre: the lids are rotated instead


def brow_up(p, side):
    q = _mirror(p, side)
    near = 1.0 - _ss(0.10, 0.32, _polyline_dist(q, BROW_PTS))
    w = near * _ss(*_EYE_FAR, np.linalg.norm(q - FG.EYE_C, axis=1)) * _ss(-0.06, 0.06, q[:, 0])
    # Up the forehead's slope (it leans back as it rises).
    return _vec(w, _unit((0.0, 0.35, 1.0)), side, AMP['brow_up'])


BROW_JOY = ((0.00, 0.07, 0.26, 0.40, 0.56, 0.70), (0.150, 0.150, 0.095, 0.060, 0.025, 0.0))   # how far up, from the inner end out


def brow_joy(p, side):
    q = _mirror(p, side)
    near = 1.0 - _ss(0.10, 0.36, _polyline_dist(q, BROW_PTS))
    w = near * _ss(*_EYE_FAR, np.linalg.norm(q - FG.EYE_C, axis=1)) * _ss(-0.10, 0.05, q[:, 0])
    return _vec(w * np.interp(q[:, 0], *BROW_JOY).astype(F), _unit((0.10, 0.35, 1.0)), side, 1.0)


def brow_in(p):
    out = np.zeros((len(p), 3), F)
    for side in (1.0, -1.0):
        q = _mirror(p, side)
        near = 1.0 - _ss(0.08, 0.26, _polyline_dist(q, BROW_PTS))
        inner = 1.0 - _ss(0.22, 0.50, q[:, 0])            # strongest at the inner end
        w = near * inner * _ss(*_EYE_FAR, np.linalg.norm(q - FG.EYE_C, axis=1)) * _ss(-0.06, 0.06, q[:, 0])
        out += _vec(w, _unit((-0.55, -0.15, -1.0)), side, AMP['brow_in'])
    return out


# The cheek channel is the whole cheek's share of a felt smile (AU6, with
# what the zygomatic's pull does to the cheek mass), not a lone bump: the
# apple lifts up, out and forward; the skin under the eye rolls up over the
# eyeball after the lower lid (the squint rotates the lid itself); the cheek
# mass bulges against the nasolabial line, which deepens it into a fold
# ("deepens and raises the nasolabial furrow"); the nose wing lifts and
# flares a little. Each is scaled to the channel at 1. (A crow's-feet pull
# toward the eye's outer corner made lumpy ridges there that read as age,
# not joy: left out.)
# The fold runs from above the nose wing down and out, passing well outside
# the mouth corner (by ~0.07 at the corner's height, so the grin's corner,
# carried up and out to x ~0.34, stays clear of it: run through the corner,
# it creased the corners into wrinkles, r14 v4).
FOLD_XZ = np.array([(0.175, -0.31), (0.225, -0.36), (0.295, -0.41), (0.365, -0.47), (0.405, -0.54), (0.42, -0.62)], F)
FOLD_AMP = 0.020      # the cheek's bulge beside the fold, forward and up
FOLD_GROOVE = 0.004   # the groove along the fold line, in
ROLL_AMP = 0.035      # the under-eye skin's roll up over the eyeball
ALA_C = np.array([0.150, -0.935, -0.355], F)   # the nose wing's outer bulge (+X)
ALA_AMP = 0.012
CHEEK_SIGMA = 0.15    # the lift's spread round the apple


def _fold_side(q):
    """Signed distance in the front (x-z) plane from the fold line, + on the
    cheek's side, and the position along it (0..1)."""
    xz = q[:, (0, 2)]
    best = np.full(len(q), np.inf, F)
    sd = np.zeros(len(q), F)
    along = np.zeros(len(q), F)
    L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(FOLD_XZ, axis=0), axis=1))]).astype(F)
    for i in range(len(FOLD_XZ) - 1):
        a, b = FOLD_XZ[i], FOLD_XZ[i + 1]
        ab = b - a
        t = np.clip(((xz - a) @ ab) / float(ab @ ab), 0.0, 1.0)
        c = a + t[:, None] * ab
        d = np.linalg.norm(xz - c, axis=1)
        n = np.array([-ab[1], ab[0]], F) / np.linalg.norm(ab)       # the cheek's side
        sgn = np.sign((xz - c) @ n + 1e-9)
        take = d < best
        best = np.where(take, d, best)
        sd = np.where(take, sgn * d, sd)
        along = np.where(take, (L[i] + t * np.linalg.norm(ab)) / L[-1], along)
    return sd.astype(F), along.astype(F)


def cheek(p, side):
    q = _mirror(p, side)
    out = np.zeros((len(p), 3), F)
    re = np.linalg.norm(q - FG.EYE_C, axis=1)
    lat = _ss(0.0, 0.12, q[:, 0])
    # The lift: one smooth bump over the cheek (a Gaussian round the apple,
    # no edges of its own), starting where the squint's lid rotation lets go
    # (it fades out 0.26-0.31 from the eye's centre), its direction turning
    # from rolling up over the eyeball near the eye to up-forward-out on the
    # apple. (Separate bumps for the roll and the apple, each with its own
    # edge, left a hard ridge under the eye and lumps at its corner: r14.)
    g = np.exp(-np.sum((q - CHEEK_C) ** 2, axis=1) / (2.0 * CHEEK_SIGMA ** 2))
    w = g * _ss(0.255, 0.32, re) * lat * (q[:, 2] < FG.EYE_C[2] + 0.05)
    e = (q - FG.EYE_C) / np.maximum(re, 1e-6)[:, None]
    roll = np.array([0.0, 0.0, 1.0], F)[None] - e[:, 2:3] * e
    roll = roll / np.maximum(np.linalg.norm(roll, axis=1, keepdims=True), 1e-6)
    apple = _unit((0.15, -0.45, 1.0))[None]
    k = _ss(0.30, 0.46, re)[:, None]
    d = (1.0 - k) * roll + k * apple
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    out += (w[:, None] * d * F(AMP['cheek'])).astype(F)
    # The nasolabial fold: the cheek side of the line bulges, rising sharply
    # at the line and fading into the cheek; the lip side stays, so a crease
    # forms along it.
    front = _ss(-0.45, -0.60, q[:, 1])
    sd, along = _fold_side(q)
    # The fold is the cheek's fat hanging over the crease ("a hanging fullness
    # ... partly overhangs", the crease under it a soft groove): a rounded
    # shoulder on the cheek side, a shallow groove along the line, nothing on
    # the lip side, where there is little fat. Weaker toward the nose. (A
    # sharp rise read as a knife cut, and as a gouge by the nose in the grin.)
    span = _ss(0.05, 0.35, along) * (1.0 - _ss(0.70, 1.0, along)) * front * _ss(0.30, 0.36, re)
    w = _ss(-0.015, 0.075, sd) * (1.0 - _ss(0.10, 0.30, sd)) * span
    out += _vec(w, _unit((0.10, -0.80, 0.60)), 1.0, FOLD_AMP)
    out += _vec(np.exp(-(sd / 0.022) ** 2) * span, _unit((0.0, 1.0, 0.0)), 1.0, FOLD_GROOVE)
    # The nose wing lifts and flares.
    w = (1.0 - _ss(0.03, 0.10, np.linalg.norm(q - ALA_C, axis=1))) * _ss(0.03, 0.09, q[:, 0])
    out += _vec(w, _unit((0.55, 0.15, 1.0)), 1.0, ALA_AMP)
    if side < 0:
        out[:, 0] *= -1.0
    return out


# The smile's pull (AU12): the zygomatic draws the corner up and out toward
# the cheekbone. The skin round it slides with it over the face (_slide); the
# shape changes are only the two the anatomy gives: the corner tucks a little
# into the cheek, and just outside and above it the modiolus (the firm knot
# where nine muscles meet, ~1 cm from the corner) bunches into one soft
# mound. Moved as a faded translation, the corner had dragged a ridge and a
# crease round it (r16 clay).
SMILE_DEG = 4.0       # round the mouth axis, outward
SMILE_DZ = 0.030      # up
SMILE_R = 0.34        # the pull's reach from the corner
TUCK = 0.012          # the corner into the cheek
MOUND = 0.010         # the modiolus mound
MOUND_AT = (9.0, 0.025)   # its centre from the corner: degrees outward, up
MOUND_SIG = 0.065


def _smile_motion(q):
    """The smile's move for points q (in the +X side's frame), from where they
    sit at rest: (slide round the axis in radians, slide up, push out along
    the radial direction)."""
    c = _corner()
    d = np.linalg.norm(q - c, axis=1)
    side_w = _ss(-0.02, 0.10, q[:, 0])
    w = (1.0 - _ss(0.0, SMILE_R, d)) ** 1.5 * side_w
    ac = np.arctan2(c[0], F(FG.MOUTH_AXIS) - c[1])
    am = ac + np.radians(F(MOUND_AT[0]))
    a = np.arctan2(q[:, 0], F(FG.MOUTH_AXIS) - q[:, 1])
    r = np.sqrt(q[:, 0] ** 2 + (q[:, 1] - F(FG.MOUTH_AXIS)) ** 2)
    arc = (a - am) * r
    dzm = q[:, 2] - (c[2] + F(MOUND_AT[1]))
    push = F(MOUND) * np.exp(-(arc * arc + dzm * dzm) / (2.0 * MOUND_SIG ** 2)) * side_w \
        - F(TUCK) * np.exp(-(d / 0.045) ** 2)
    return (np.radians(F(SMILE_DEG)) * w).astype(F), (F(SMILE_DZ) * w).astype(F), push.astype(F)


def _smile_at(q, motion):
    da, dz, push = motion
    return _slide(q, da, dz) + _radial(q) * push[:, None]


def smile(p, side):
    q = _mirror(p, side)
    out = _smile_at(q, _smile_motion(q))
    if side < 0:
        out[:, 0] *= -1.0
    return out.astype(F)


def _relax_motion(q):
    """The grin let go: the smile's slide run backward, no tuck or mound."""
    da, dz, push = _smile_motion(q)
    return -da, -dz, np.zeros_like(push)


def relax(p, side):
    q = _mirror(p, side)
    out = _smile_at(q, _relax_motion(q))
    if side < 0:
        out[:, 0] *= -1.0
    return out.astype(F)


def close_relax(p, side, closed=None):
    """Combination corrective for relax on a closed mouth (see close_smile)."""
    q = _mirror(p, side)
    c = _mirror(close(p) if closed is None else closed, side)
    mo = _relax_motion(q)
    out = _smile_at(q + c, mo) - _smile_at(q, mo)
    if side < 0:
        out[:, 0] *= -1.0
    return out.astype(F)


def close_smile(p, side, closed=None):
    """Combination corrective (weight close x smile): the smile's pull on a
    closed mouth, less what the two channels add up to alone. The smile's
    slide follows the face where the sculpt's corner sits, which curves back
    sharply into the cheek; added on top of the closing, which has already
    slid that skin 18 deg in onto the flatter front, it lifted it off the
    face as a fin with a crease behind it (corner_view r17). Here the same
    move runs from where the closing put it, with the amounts read there
    too: read at each point's grin position, the lips' rims (far apart in the
    grin, together once closed) took different pulls and the smile parted
    them again beside the raised corner, a pale sliver of teeth (r20 clay)."""
    q = _mirror(p, side)
    c = _mirror(close(p) if closed is None else closed, side)
    out = _smile_at(q + c, _smile_motion(q + c)) - _smile_at(q, _smile_motion(q))
    if side < 0:
        out[:, 0] *= -1.0
    return out.astype(F)


def jaw_weight(p):
    """How much of the jaw's turn a skin point takes: all of it below the
    mouth's line (the lower lip, chin, jaw), none above (the upper lip,
    cheeks), fading across the corners, off toward the ears and the neck."""
    s, _ = FG._mouth_coords(p)
    sc = np.clip(s, -1.0, 1.0)
    line = 0.5 * (FG._mouth_top(sc) + FG._mouth_bot(sc))
    return (_ss(0.0, 0.07, line - p[:, 2]) * (1.0 - _ss(-0.30, 0.0, p[:, 1])) * _ss(-1.25, -1.02, p[:, 2])).astype(F)


def jaw(p, w=None):
    """Linearised turn about the hinge (exact enough at a few degrees)."""
    w = jaw_weight(p) if w is None else np.broadcast_to(np.asarray(w, F), (len(p),))
    r = p - JAW_HINGE
    d = np.stack([np.zeros(len(p), F), -r[:, 2], r[:, 1]], -1)       # X x r: opens down and back
    return (w[:, None] * d * F(AMP['jaw'])).astype(F)


# The closed mouth. He rests with his lips together and smiles only when
# something earns it (the user's call, after "he shouldn't always be
# smiling"), but the face was sculpted mid-grin with the lips apart over the
# teeth (the opening: OPEN_TAB below). close 1 brings each lip's rim to a
# closed line (about 40% of the middle's gap from above, 60% from below, as a
# closing jaw does) that rises far less toward the corners than the grin's
# (the rest of the curve would read as a closed smile), pressing a little
# past each other so no slit of dark mouth shows. The teeth tuck back behind
# the lips (fields()).
OPEN_MID, OPEN_RISE = -0.567, 0.14     # the grin's lip line: z at the middle, its rise ~ s^2
CLOSE_FLAT = 0.5      # (the narrowing's vertical fade is centred on this flatter line)
CLOSE_OVER = 0.008    # how far the lips press past each other
CLOSE_Z0, CLOSE_RISE = -0.556, 0.030   # the closed line: z at the middle, its rise ~ s^2
CLOSE_DZ = 1.0        # (diagnostic: 0 leaves only the narrowing)
RIM_LOCAL = 0.035     # how far from a rim its own (unsmoothed) move reaches
# A relaxed mouth is narrower than a smiling one: its corners fall on or just
# inside lines dropped from the pupils (portrait proportions), and a smile
# carries them out past them. The sculpt's grin has its corners right on the
# pupil lines (x 0.313 vs the pupils' 0.315), so closed it read as long thin
# lips (the user: "when resting his lips are too long"). close 1 slides the
# corners in along the mouth's curve to x ~0.255 (between the pupil line and
# the iris's inner edge), the lips between them in proportion, and lets the
# lips bunch a little forward as they shorten.
NARROW_DEG = 18.0     # how far the corners slide round the mouth axis (x 0.313 -> ~0.24)
NARROW_FADE = 0.70    # past the corners the slide fades over this much s (~45 deg)
CORNER_RELAX = 0.85   # how much of the lips' relief near the corners the closing flattens
NARROW_POUT = 0.008   # how far the shortened lips bunch forward in the middle


# The opening as measured on the sculpt (r18 hmap: skin's height above the
# face's shell, front-most surface per angle round the mouth axis): its top
# edge runs nearly level to the corner while the bottom curves up to meet it
# (the grin's D shape), the main gap lasting to s ~0.79 and a thin slit
# behind the corner's curl to s ~0.92. A lens-shaped model that shut by
# s 0.75 never lifted the lower lip there, leaving a wedge of open mouth with
# a hard edge at each closed corner and a tooth glinting in it (the user's
# crop). The edges here are the lips' rims, inset from the hole's measured
# extent by the roll (the centre's rims, -0.510 / -0.624, closed cleanly).
OPEN_TAB = np.array([
    # s     top     bottom   (the hole's extent)
    (0.00, -0.492, -0.648),
    (0.30, -0.494, -0.648),
    (0.45, -0.495, -0.641),
    (0.55, -0.494, -0.632),
    (0.62, -0.493, -0.624),
    (0.68, -0.492, -0.618),
    (0.73, -0.494, -0.608),
    (0.77, -0.491, -0.595),
    (0.79, -0.490, -0.584),
    (0.81, -0.486, -0.530),
    (0.84, -0.484, -0.510),
    (0.87, -0.477, -0.502),
    (0.90, -0.478, -0.492),
    (0.92, -0.484, -0.486),
], F)
OPEN_END = 0.92       # past here the corner is shut
# The upper lip's rim as it is on the sculpt: the lowest point of its roll
# within 0.03 of the lips' front, per s (scratchpad rims2.py). From s ~0.35
# the roll's inset from the hole's top shrinks toward the corner far faster
# than the taper below assumes, so the closing took the rim to be up to 0.012
# lower than it is, brought the real rim down short of the closed line, and
# left a slit open along each side of the mouth with the teeth showing in it
# (the user: "looks like he has something in his mouth"). The closing takes
# the rim at whichever is higher.
RIM_UP = np.array([
    (0.26, -0.5118), (0.30, -0.5109), (0.34, -0.5098), (0.38, -0.5085), (0.42, -0.5073),
    (0.46, -0.5058), (0.50, -0.5042), (0.54, -0.5025), (0.58, -0.5006), (0.62, -0.4986),
    (0.66, -0.4966), (0.70, -0.4941), (0.74, -0.4916), (0.78, -0.4886), (0.82, -0.4855),
    (0.86, -0.4835),
], F)


def _opening(s):
    """(height, centre z) of the lips' opening at s (0 where shut)."""
    sa = np.abs(np.asarray(s, F))
    top = np.interp(sa, OPEN_TAB[:, 0], OPEN_TAB[:, 1])
    bot = np.interp(sa, OPEN_TAB[:, 0], OPEN_TAB[:, 2])
    taper = 1.0 - _ss(0.60, 0.85, sa)                   # thinner lips, less roll, near the corner
    top = np.maximum(top - (0.004 + 0.014 * taper), np.interp(sa, RIM_UP[:, 0], RIM_UP[:, 1]))
    bot = bot + (0.004 + 0.020 * taper)
    h = np.maximum(top - bot, 0.0)
    return h.astype(F), (0.5 * (top + bot)).astype(F)


# ---- Skin sliding ----------------------------------------------------------
# Skin over the face slides over what is under it (Blender Studio's realistic
# human: "handle skin sliding before the finer creases"); moved straight, as
# a translation faded by distance, it leaves the face's surface wherever the
# face curves away from the move, and the fade's edge buckles it into ridges
# (the creases round the corners and the bulge past them the user flagged,
# r16 clay). So the moves round the mouth run over the face's shell (figure's
# smoothed big forms, without the nose, the lips or the opening: on the
# cheeks and chin it is the skin itself), in cylindrical coordinates about the
# mouth axis, and each point keeps its own height above the shell. Plain skin
# then glides on the face without changing its shape; the lips and the
# corners' pockets, standing above or below the shell, travel as shapes.
SHELL_R0, SHELL_R1, SHELL_DR = 2.0, 0.02, 0.004


def _shell_r(a, z, hint=None):
    """Radius of the face's shell from the mouth axis at angle a (radians,
    from the front toward +X) and height z: the first crossing marching in,
    from just outside `hint` (a radius near the answer) when given."""
    a = np.asarray(a, F)
    z = np.asarray(z, F)
    n = len(a)
    sa, ca = np.sin(a), np.cos(a)
    out = np.full(n, np.nan, F)

    def inside(idx, r):
        P = np.stack([r * sa[idx], F(FG.MOUTH_AXIS) - r * ca[idx], z[idx]], -1).astype(F)
        return FG._shell(P) < 0

    start = np.full(n, SHELL_R0, F) if hint is None else np.minimum(np.asarray(hint, F) + 0.14, SHELL_R0)
    step = F(0.01)
    r = start.copy()
    todo = np.arange(n)
    # A start that is already inside (the hint was off) falls back to the far start.
    ins = inside(todo, r)
    r[ins] = SHELL_R0
    for _ in range(int((SHELL_R0 - SHELL_R1) / 0.01) + 1):
        if not len(todo):
            break
        hit = inside(todo, r[todo])
        out[todo[hit]] = r[todo[hit]]
        todo = todo[~hit]
        r[todo] -= step
        todo = todo[r[todo] > SHELL_R1]
    ok = ~np.isnan(out)
    lo, hi = out.copy(), out + step
    for _ in range(8):
        mid = 0.5 * (lo + hi)
        idx = np.nonzero(ok)[0]
        i = inside(idx, mid[idx])
        lo[idx] = np.where(i, mid[idx], lo[idx])
        hi[idx] = np.where(i, hi[idx], mid[idx])
    return np.where(ok, 0.5 * (lo + hi), np.nan).astype(F)


def _slide(p, da, dz):
    """Displacement moving points da (radians round the mouth axis) and dz
    over the face's shell, each keeping its height above it."""
    p = np.asarray(p, F)
    out = np.zeros((len(p), 3), F)
    m = (np.abs(da) > 1e-6) | (np.abs(dz) > 1e-6)
    if not m.any():
        return out
    x, y, z = p[m, 0], p[m, 1], p[m, 2]
    dy = F(FG.MOUTH_AXIS) - y
    a0 = np.arctan2(x, dy)
    r0 = np.sqrt(x * x + dy * dy)
    a1 = a0 + da[m]
    z1 = z + dz[m]
    rb0 = _shell_r(a0, z, r0)
    rb1 = _shell_r(a1, z1, rb0)
    ok = ~(np.isnan(rb0) | np.isnan(rb1))
    r1 = np.where(ok, np.maximum(r0 + (rb1 - rb0), 0.0), r0)
    out[m, 0] = r1 * np.sin(a1) - x
    out[m, 1] = (F(FG.MOUTH_AXIS) - r1 * np.cos(a1)) - y
    out[m, 2] = dz[m]
    return out


def _radial(p):
    """Unit direction out from the mouth axis (horizontal)."""
    v = np.zeros((len(p), 3), F)
    v[:, 0] = p[:, 0]
    v[:, 1] = p[:, 1] - F(FG.MOUTH_AXIS)
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)


_LIP_LINE = {}


def _lip_line():
    """The closed mouth's line on the front of the lips, corner to corner:
    (points (N,3), s (N,))."""
    if 'p' not in _LIP_LINE:
        ss = np.linspace(-FG.MOUTH_END, FG.MOUTH_END, 61).astype(F)
        _, m = _opening(ss)
        _LIP_LINE['p'] = FG._mouth_point(ss, F(0.0), m)
        _LIP_LINE['s'] = ss
    return _LIP_LINE['p'], _LIP_LINE['s']


def _near_lip_line(p):
    """Distance from each point to the lip line and the line's s there."""
    L, ls = _lip_line()
    best = np.full(len(p), np.inf, F)
    sn = np.zeros(len(p), F)
    for i in range(len(L) - 1):
        a, ab = L[i], L[i + 1] - L[i]
        t = np.clip(((p - a) @ ab) / float(ab @ ab), 0.0, 1.0)
        d = np.linalg.norm(p - (a + t[:, None] * ab), axis=1)
        take = d < best
        best = np.where(take, d, best)
        sn = np.where(take, ls[i] + t * (ls[i + 1] - ls[i]), sn)
    return best.astype(F), sn.astype(F)


def _press(h, sa):
    """How far each lip presses past the closed line: in the middle, where
    the upper lip's roll covers the seam; the corners only meet, or the lower
    lip's top showed as a pale ledge along the seam there (r19 clay)."""
    return (F(0.5 * CLOSE_OVER) * _ss(0.03, 0.08, h) * (1.0 - _ss(0.35, 0.70, sa))).astype(F)


_RIM_SMOOTH = {}
RIM_SIGMA = 0.06      # how far along the mouth (s) the rims' moves are smoothed for the skin beyond them


def _rims_smooth(sa):
    """The rims' heights and moves to the closed line, smoothed along s:
    (eu, el, du, dl) at |s|."""
    if not _RIM_SMOOTH:
        g = np.arange(0.0, 2.0, 0.0025).astype(F)
        h, m = _opening(g)
        gc = np.clip(g, 0.0, FG.MOUTH_END)
        zm = F(CLOSE_Z0) + F(CLOSE_RISE) * gc * gc
        ov = _press(h, g)
        eu, el = m + 0.5 * h, m - 0.5 * h
        n = int(3 * RIM_SIGMA / 0.0025)
        k = np.exp(-0.5 * (np.arange(-n, n + 1) * 0.0025 / RIM_SIGMA) ** 2)
        k /= k.sum()

        def sm(x):
            x = np.concatenate([x[n:0:-1], x, np.full(n, x[-1])])     # even about s 0, level past the end
            return np.convolve(x, k, mode='valid').astype(F)
        _RIM_SMOOTH.update(g=g, eu=sm(eu), el=sm(el), du=sm(zm - ov - eu), dl=sm(zm + ov - el))
    G = _RIM_SMOOTH
    return tuple(np.interp(sa, G['g'], G[k]).astype(F) for k in ('eu', 'el', 'du', 'dl'))


_NARROW = {}
NARROW_SIGMA = 0.08   # the narrowing's profile is smoothed this much along s round the corner


def _narrow_profile(sa):
    """Share of NARROW_DEG each point slides at |s|: in proportion along the
    lips (squeezing them ~30%), the full slide at the corner, fading across
    the cheek past it (stretching it), the switch between the two smoothed:
    taken sharply at the corner it folded the skin below each corner into a
    seam once the closing's lift sheared it there (r18)."""
    if not _NARROW:
        g = np.arange(0.0, 3.0, 0.0025).astype(F)
        e = F(FG.MOUTH_END)
        raw = np.where(g <= e, g / e, 1.0 - _ss(e, e + NARROW_FADE, g))
        n = int(3 * NARROW_SIGMA / 0.0025)
        k = np.exp(-0.5 * (np.arange(-n, n + 1) * 0.0025 / NARROW_SIGMA) ** 2)
        k /= k.sum()
        x = np.concatenate([-raw[n:0:-1], raw, np.zeros(n, F)])         # odd about s 0
        _NARROW.update(g=g, lat=np.convolve(x, k, mode='valid').astype(F))
    return np.interp(sa, _NARROW['g'], _NARROW['lat']).astype(F)


def close(p):
    s, r = FG._mouth_coords(p)
    sa = np.abs(s)
    sc = np.clip(s, -FG.MOUTH_END, FG.MOUTH_END)
    h, m = _opening(s)
    z = p[:, 2]
    eu, el = m + 0.5 * h, m - 0.5 * h
    w = _ss(0.16, 0.28, r)                              # the face's front, not the mouth's back wall
    # 1. Shut the opening: each lip's rim to the closed line (a little past
    # it, pressing), what lies between them in proportion, and the skin
    # beyond each rim following less and less with distance: out to the nose
    # and down the chin in the middle, less far toward the corners, where the
    # whole corner comes down. The lower rim curls up steeply into each corner
    # (0.05 over s 0.79 -> 0.81), so its move changes as steeply there; carried
    # down the chin, that step folded into a seam from each corner once the
    # narrowing squeezed it sideways (r18). So the skin beyond a rim takes the
    # rim's move smoothed along the mouth, and the difference from the rim's
    # own dies out within RIM_LOCAL of it (the commissure's own small crease).
    zm = F(CLOSE_Z0) + F(CLOSE_RISE) * sc * sc
    ov = _press(h, sa)
    du, dl = (zm - ov) - eu, (zm + ov) - el
    eus, els, dus, dls = _rims_smooth(np.minimum(sa, F(OPEN_END + 0.6)))
    t_in = np.clip((z - el) / np.maximum(h, 1e-4), 0.0, 1.0)
    d_in = dl + (du - dl) * t_in
    t = _ss(0.45, 0.90, sa)
    up_fall = 1.0 - _ss(0.02 + 0.01 * t, 0.09 + 0.08 * t, z - eus)
    lo_fall = 1.0 - _ss(0.08 - 0.02 * t, 0.30 - 0.04 * t, els - z)
    d_up = dus * up_fall + (du - dus) * (1.0 - _ss(0.0, RIM_LOCAL, z - eu))
    d_lo = dls * lo_fall + (dl - dls) * (1.0 - _ss(0.0, RIM_LOCAL, el - z))
    corner_fade = np.where(sa <= OPEN_END, 1.0, 1.0 - _ss(OPEN_END, OPEN_END + NARROW_FADE, sa))
    dz = np.where(z >= eu, d_up, np.where(z <= el, d_lo, d_in)) * corner_fade * w * F(CLOSE_DZ)
    out = np.zeros((len(p), 3), F)
    # (dz joins the slide below: lifted straight, the middle of the curved
    # chin left a bracket-shaped crease down from each corner where the lift
    # gave out, and the upper lip one up toward the nose: corner_view r17.)
    # 2. Narrow the mouth, as a slide over the shell round the mouth axis
    # toward the middle (in proportion along the lips, the corner the full
    # NARROW_DEG). Past the corners the move fades across the cheek, which is
    # drawn toward the mouth (stretch at most ~60%); above, it fades before
    # the nose; below, down the chin.
    lat = _narrow_profile(sa)
    zl = F(OPEN_MID) + F(CLOSE_FLAT * OPEN_RISE) * sc * sc         # near the closed line
    # Applied after the closing (its fade read at the closed height): taken
    # from the sculpt's heights alongside the closing's lift, the two shears
    # (this slide fading with height, the lift changing along the mouth from
    # the lower lip to the corner) cancelled the skin's area in a band below
    # each corner and folded it into a seam (r18 mesh plot); one after the
    # other, neither can fold what the other leaves whole.
    v = (z + dz) - zl
    # The same height everywhere: a fade that reached higher at the corners
    # than in the middle squashed the skin beside the nose sideways.
    vert = np.where(v > 0, 1.0 - _ss(0.03, 0.17, v), 1.0 - _ss(0.06, 0.26, -v))
    g = (lat * vert * _ss(0.10, 0.20, r)).astype(F)
    da = -np.sign(s) * np.radians(F(NARROW_DEG)) * g
    out += _slide(p, da.astype(F), dz.astype(F))
    # 3. Closed lips thin out toward the corner and fade into the skin there
    # (the red tapers and the rolls flatten into the commissure's soft pit).
    # The sculpt's lips end in the grin's corner: a rounded knob at the end of
    # the upper lip's roll and the lower lip's rim curving up into it; slid in
    # to the narrower corner they stood out as a fin with a crease behind it
    # (the bump the user flagged; corner_view r17). So near the corners the
    # skin's height above the face's shell is relaxed most of the way back to
    # the shell, in the shallow features only (not the opening behind them).
    band = (1.0 - _ss(0.07, 0.16, np.abs(v)))
    k = F(CORNER_RELAX) * _ss(0.58, 0.86, sa) * (1.0 - _ss(1.05, 1.30, sa)) * band * _ss(0.16, 0.26, r)
    m = k > 1e-4
    if m.any():
        pm = p[m]
        dym = F(FG.MOUTH_AXIS) - pm[:, 1]
        am = np.arctan2(pm[:, 0], dym)
        rm = np.sqrt(pm[:, 0] ** 2 + dym ** 2)
        hm = rm - _shell_r(am, pm[:, 2], rm)
        hm = np.nan_to_num(hm) * (1.0 - _ss(0.02, 0.04, -hm))     # shallow only
        out[m] -= _radial(pm) * (k[m] * hm)[:, None]
    # The middle bunches forward as the lips shorten.
    dl, sn = _near_lip_line(p)
    lips = (1.0 - _ss(0.03, 0.09, dl)) * (1.0 - _ss(0.2, 0.9, np.abs(sn))) * w
    out += _radial(p) * (F(NARROW_POUT) * lips)[:, None]
    return out


def fields(p, part='skin', attrs=None):
    """Displacement per channel for a part's points (dict name -> (N,3)),
    leaving out channels that don't reach it. Teeth take only the jaw, the
    lower row rigidly; the tongue rides the jaw part way."""
    p = np.asarray(p, F)
    # With the lips closed the tongue and lower teeth slide back into the
    # mouth: the tongue rests 0.03 behind the lower lip, and once the lip
    # rises the skin in front of it is the recessed lip-chin crease, which it
    # poked through as a pink oval (rest probe r12).
    if part == 'teeth':
        lower = (np.asarray(attrs['tooth_id']) >= 50).astype(F)
        back = np.zeros((len(p), 3), F)
        back[:, 1] = 0.025 * lower
        # The closed mouth is narrower than the teeth's arch (NARROW), so
        # the closing also draws the rows in and back from the corners, or
        # the canines show in the shortened corners (r14 v5).
        # Deeper at the sides: the closed lips meet last at the corners, and
        # a canine glinted through the seam there (the user's crop, r18).
        side = _ss(0.06, 0.24, np.abs(p[:, 0]))
        back[:, 0] = -0.26 * p[:, 0]
        back[:, 1] += 0.02 + 0.06 * side
        return {'jaw': jaw(p, lower), 'close': back}
    if part == 'tongue':
        back = np.zeros((len(p), 3), F)
        back[:, 1], back[:, 2] = 0.07, 0.02
        return {'jaw': jaw(p, 0.7), 'close': back}
    out = {'brow_up_L': brow_up(p, 1.0), 'brow_up_R': brow_up(p, -1.0), 'brow_in': brow_in(p),
           'brow_joy_L': brow_joy(p, 1.0), 'brow_joy_R': brow_joy(p, -1.0),
           'cheek_L': cheek(p, 1.0), 'cheek_R': cheek(p, -1.0),
           'smile_L': smile(p, 1.0), 'smile_R': smile(p, -1.0), 'jaw': jaw(p)}
    out['close'] = close(p)
    out['close_smile_L'] = close_smile(p, 1.0, out['close'])
    out['close_smile_R'] = close_smile(p, -1.0, out['close'])
    out['relax_L'], out['relax_R'] = relax(p, 1.0), relax(p, -1.0)
    out['close_relax_L'] = close_relax(p, 1.0, out['close'])
    out['close_relax_R'] = close_relax(p, -1.0, out['close'])
    return {k: v for k, v in out.items() if float(np.abs(v).max()) > 1e-4}


# The squint (AU6/AU7 with a smile): this fraction of the blink's travel
# for the lower lid, a little of the upper's.
# The squint as a share of each lid's blink travel. The lower lid's whole
# blink travel is only ~23 deg (the lids meet 30% up the 76 deg opening), so
# at 0.40 a smile's squint moved it ~5 deg and the eyes stayed wide open
# above a grin (the user: "only the mouth seems like a grin"). In a felt
# smile the cheek pushes the lower lid up over the bottom of the iris
# (AU6: Ekman/FACS; cartoon cheeks "graze the lower eye").
SQUINT = dict(lower=1.0, upper=0.14)


def squint_angles(ang, side):
    """From the blink's per-point angles (rig.blink_rotation) and each
    point's side, the squint's angles per side: (left, right)."""
    upper = ang * side > 0                      # the upper lid turns down: + in this sign convention
    sq = ang * np.where(upper, F(SQUINT['upper']), F(SQUINT['lower']))
    return (sq * (side > 0)).astype(F), (sq * (side < 0)).astype(F)
