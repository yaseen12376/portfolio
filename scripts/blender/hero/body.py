"""
The figure's body, as signed distance functions in the head's units (x to the
figure's left, -y forward, z up; the head is figure.py's).

The original shows the body only once the head has turned and the camera has
pulled back (frames 42 to 179): a chibi vinyl figure in a chunky maroon
turtleneck whose hem and cuffs sit level at the hips, charcoal trousers and
rounded black shoes, arms hanging with the hands relaxed at the thighs.

Lengths at 1.0 are the original's, measured on the front frame f138 (chin
z -1.03, shoulder top -1.26, hem -2.52, crotch -2.72, soles -3.63: the head
from hair to chin is 245 px and 2.23 units). Built at those lengths (body v1)
the user found the figure stubby and square, so the layout is parametric:
configure(torso, legs) stretches the torso and the legs.

Body v8 came from measuring the original's silhouettes (f138 front, f48 back,
f66 side) against v7's, taken straight from these SDFs:

  sleeve      original r 0.18 at the shoulder bagging to 0.26 above the cuff,
              the outer edge flaring from 0.95 to 1.13; v7 tapered 0.20 to
              0.15 and hung straight (outer edge 0.89 to 0.99): stiff, thin.
  cuff        original r 0.18, narrower than the sleeve, which bags over it;
              v7's was as wide as the sleeve, a flat washer.
  shoulders   original nearly level from the collar to |x| 0.7, rounding
              over at about (0.9, -1.4); v7's dome fell off from the collar
              like a bottle neck and a deltoid ball sat on it.
  torso       original a soft box (0.62 to 0.66 half-width, straight back
              rising to the collar); v7 was a dome on a barrel, the join a
              crease across the chest, with a waist pinch between chest and
              blouse: three stacked bands.
  hands       original about 0.38 x 0.55, fingers together; v7's 0.26 wide
              with thin splayed fingers: claws.
  legs        original straight, r 0.22, centres 0.34 apart; v7 tapered to
              0.16 with a donut where the hem breaks over the shoe.
  shoes       original one smooth rounded shoe on a thin sole lip; v7 was a
              toe and a heel ellipsoid on a box sole that stuck out like a
              tray.
"""

from __future__ import annotations

import numpy as np

import sdf as S

F = np.float32

Z_CHIN = -1.03
Z_SH = -1.26            # top of the shoulders, where they meet the collar
NECK_Y = -0.07          # the neck (figure.skin): x +-0.35, y -0.36 to 0.23 at z -1.2
TORSO_Y = -0.10         # under the neck and a little forward: in profile the original's chest is under the chin

# Lengths at 1.0 are the original's (f138).
TORSO_LEN = 1.26        # shoulder top to hem
HIP_LEN = 0.20          # hem to crotch
INSEAM = 0.91           # crotch to sole
SHOE_H = 0.28           # sole to the trouser hem, which rests on the shoe (at 0.36 a heel column showed above it, a boot)
TORSO_K = 1.10
LEG_K = 1.50

# --------------------------------------------------------------- sweater
# One continuous superelliptic loft from the hem to the collar: below ZC its
# section (half-width w, half-depth d, power n, centre cy) eases from the
# waist's to the chest's; above ZC the chest's section is closed by a cap of
# height DOME_H and power DOME_N, which is the shoulder line. No separate
# dome, barrel or muscle shapes: every union of those (v4 to v7) left a crease
# or a ball under the knit.
CHEST_W, WAIST_W = 0.66, 0.61       # half-widths (the original's sides are nearly straight)
CHEST_D, WAIST_D = 0.50, 0.47       # half-depths
SECTION_N = (2.0, 2.6)              # section power at the waist, at the chest (squarer)
CHEST_FWD = 0.03                    # the chest's centre this much forward of the waist's
BLOUSE = 0.03                       # the sweater bags out this much over the hem band ...
HEM_IN = 0.045                      # ... and the band gathers it back in
# The cap: its top hides in the collar. Power 3 keeps it nearly level out to
# the sleeves (the original's shoulder line) and its back rising straight to
# the collar; v7's 2.4 dome sloped off from the collar like a bottle.
DOME_TOP = -1.16
DOME_H = 0.50
DOME_N = 3.0
# Behind the neck the cap fills out with height (the trapezius), so the upper
# back rises to the collar and the collar sits level on the shoulders. Without
# it the cap fell away behind the neck and the collar's base dipped into a V
# at the back (f48 shows it level).
BACK_FILL = 0.10
RIBS = 64               # rib count round the hem (the cuffs get a third)
RIB_DEPTH = 0.006
# Sleeves: one straight round cone, narrow at the shoulder and bagging out
# toward the cuff (the original's sleeve widens 1.5x down the arm), angled out
# so the sleeves flare. Its top end makes the shoulder's outer corner, blended
# broadly into the cap (ARM_K top) and only a little lower down, so a crease
# runs from the armpit to the hem.
ARM_TOP = (0.72, 0.02, -1.58)       # (x, y from TORSO_Y, z) of the shoulder end: its cap peaks just under the
                                    # torso's shoulder line (at -1.50 it stood proud of it, a shoulder pad)
ARM_BAG = (0.87, -0.01, 0.30)       # (x, y from TORSO_Y, z above Z_HEM) of the bag's centre (lower, it hid the cuff)
ARM_R = (0.215, 0.265)              # at the shoulder, at the bag
ARM_K = (0.025, 0.15)               # blend into the torso: low on the arm, at the shoulder top
CUFF = dict(x=0.93, y=-0.01, r=0.175, top=0.12, bot=-0.10, round=0.035)   # top/bot from Z_HEM; outward of the bag, as f138's
# The turtleneck (v1 to v5 was a fat ring with a rolled torus on it, which
# read as a lifebuoy; v7/v8 a snug tube with a thin lip, which read as a neck
# brace). The original's (f48 back, f66 side, f56): a loose knit tube that
# stands off the neck, so a dark gap shows round it; from the top, a fat
# rounded roll, a straight band, the folded layer's edge (a shadow line), a
# narrow rib, and a second line where it is sewn to the body. It is a hollow
# shell (WALL thick) so the gap is real. Below the roll its parts are laid out
# as fractions of the height that shows above the shoulders, so the side and
# the back carry all of them; the front is lowered under the chin.
COLLAR = dict(front=-1.02, side=-0.93, back=-0.90, a=0.44, b=0.40, wall=0.06, top_r=0.05,
              roll=0.13, roll_out=0.035, step=0.020, rib_out=0.012,
              edge=0.45, rib=(0.50, 0.80))          # edge and rib: fractions of the height below the roll

# ------------------------------------------------------------------ hands
# Relaxed at the thighs, palm to the leg (f138, f66, f72, f48): fingers
# together, running straight down from the palm and then curling hard in
# toward the thigh (from behind, f48, the tips almost point back up); the
# thumb sits in front, apart from them, so from the front the hand is a C
# opening to the leg. About 0.38 across that C and 0.55 long. v8's fingers
# barely curled and hid the thumb behind the palm: a stiff paddle. Built in a
# unit hand frame at the wrist (palm in the y-z plane, -x toward the leg, -y
# forward), scaled by HAND_K.
HAND_K = 1.2
PALM = ((0.0, 0.0, -0.15), (0.082, 0.150, 0.140))        # centre, radii
# The heel of the curled fingers: low on the palm side, where the fingertips
# press in, the palm bulges toward the leg (f138: the slit's lower side). It
# fills the cup, so the slit under the thumb is narrow and dark; without it
# the slit was a wide gap showing the background and the fingertips in it.
PALM_PAD = ((-0.065, -0.020, -0.30), (0.070, 0.125, 0.090))
# Knuckles low in the palm, so the fingers run on in its line (knuckles set in
# a thick palm read as a fist). Each finger: down, then in, then in and a
# little up: (y offset, radius, length scale), index (front) to little finger.
FINGERS = [(-0.103, 0.056, 1.00), (-0.034, 0.058, 1.08), (0.034, 0.056, 1.03), (0.100, 0.050, 0.86)]
# The tips end pointing in and up, meeting the thumb's tip at the slit (f138:
# the index tip's top about 0.02 under the thumb tip's bottom). Pointing in
# and down they left the thumb nothing to close on, and curled further in they
# stuck out past it. Turned up, the tips behind showed as nubs until PALM_PAD
# filled the cup. Knuckles a little toward the back, so the back of the hand runs
# straight down to the curl.
KNUCKLE = (0.015, -0.24)                                               # (x, z)
FINGER_PATH = ((-0.015, -0.14), (-0.060, -0.08), (-0.045, 0.050))   # (x, z) of each segment, scaled
# From the front (f138) the thumb and the curled index finger make a pincer:
# the thumb a fat lobe from the wrist on the leg side, bulging out to the leg
# and ending in a round tip about 60% down the hand; under it a long diagonal
# slit, dark because it looks through the hand, from the tip up to the web;
# under that the index finger's tip, curled back up to meet the thumb's. In
# the side view (f66) the thumb shows as a narrow lobe in front of the index
# finger. The thumb joins only the palm, never the fingers, or the slit fills.
# Points solved from both views (the front's x is 0.978x + 0.208y, the side's
# -0.122x + 0.992y at HAND_TURN -12). From the front the thumb is a wedge,
# fat at the wrist, whose lower edge (the slit) runs at about 50 degrees; its
# inner edge bulges out most half way down and it ends in a blunt round tip
# (pointing down and in, the tip was the inner-most point and read as a
# claw). From the side it stands about 0.05 in front of the index finger
# from the wrist to half way down, its tip turning back into line with it.
THUMB = (((-0.070, -0.090, -0.08), (-0.131, -0.152, -0.22), (-0.161, -0.134, -0.30)), (0.090, 0.075, 0.052))
# The back of the hand turned this far toward the front. At -25 the thumb hid
# behind the index finger from the side; the thumb's wide base now gives the
# front view its width.
HAND_TURN = -12.0
# The slit under the thumb, carved as a slot so it is a real cavity (as a crease
# between thumb and pad it lit up; in f138 it is near black). A polyline in the
# hand's x-z plane from the web, past the thumb's lower edge, to the opening
# between the thumb's and the index finger's tips; half-widths along it; cut
# from the front back to SLIT_BACK in y. The thumb is added back whole.
SLIT = (((-0.030, -0.200), (-0.100, -0.322), (-0.165, -0.352)), (0.004, 0.010, 0.014))
SLIT_BACK = 0.0
# Detail for a real, premium hand at the same shape (HAND_DETAIL False gives
# the plain v23 hand), in the hand frame's units:
#   knuckles: bony bumps on the back of each joint, (amplitude, width) for
#     the knuckles of the hand (MCP), the middle joints (PIP), the end ones;
#   nail: the plate raised `raise_`, a fold groove `fold` deep round its
#     base and sides, `half` degrees round the finger each side of its
#     middle, from `u0` of the end segment to `u1` (over the fingertip);
#   thumb_nail: the thumb's, the way its nail faces (forward and a little
#     out from the leg: the pad rests on the index finger's side).
HAND_DETAIL = True
KNUCKLES = ((0.0065, 0.030), (0.0045, 0.024), (0.0030, 0.020))
NAIL = dict(raise_=0.0016, fold=0.0012, half=34.0, u0=0.28, u1=1.42, arc=(0.22, 0.10))   # arc: how far the cuticle (base) and free edge curve back at the sides
THUMB_NAIL = dict(face=(0.29, -0.96, 0.0), half=35.0, u0=0.46, u1=1.26, arc=(0.30, 0.12))   # (half 40, u0 0.38: too big and square, r7 c1)
# The digits' form, after real hands (a relaxed hand's plaster cast and a
# closed fist, Wikimedia Commons): phalanges blended at the joints (with k
# 0 each bend's inside left a seam across the finger's side, r7 c2: "the
# inner part looks weird"), shafts a little narrower between the knuckles
# (`waist`), the end segment tapering (`tip` of its end radius) to a
# fingertip whose pad bulges on the palm side (`pulp`: across, thick,
# along, in tip radii, `pulp_at` back from the tip along the segment).
DIGIT = dict(k=0.018, waist=0.0035, tip=0.92, pulp=(0.66, 0.42, 0.55), pulp_at=0.30)
# A real finger narrows by about a third from knuckle to tip (the v23
# hand's 0.82 at the tip and a full-width index read as a fat hook, a toe
# under the thumb, r7 probe): radius at each joint as a fraction of the
# finger's, and each finger's own (index a little slimmer than the middle).
FINGER_TAPER = (1.0, 0.92, 0.82, 0.70)
# The curl (HAND_DETAIL): the end segment turned further up, so the index
# fingertip tucks up against the thumb's underside the way a relaxed index
# finger's does, instead of jutting out under it as a stub.
FINGER_PATH_REAL = ((-0.015, -0.14), (-0.065, -0.075), (-0.045, 0.075))
# The thumb (HAND_DETAIL) ends a little lower and further in (its tip at
# ~60% down the hand, as in the original's f138), so its pad rests on the
# index fingertip curled up under it: in a real loose fist the index tip
# tucks behind the thumb; with the thumb ending higher it jutted out below
# it as a knob (r7 probe).
THUMB_REAL = (((-0.070, -0.090, -0.08), (-0.131, -0.152, -0.22), (-0.150, -0.140, -0.325)), (0.090, 0.075, 0.050))


def _thumb():
    if REST_HAND == 'relaxed' and HAND_DETAIL:
        if hand_table():
            return hand_table()['thumb']
        return RELAXED['open_thumb'] if HAND_POSE == 'open' else RELAXED['thumb']
    if HAND_POSE == 'open':
        return OPEN_HAND['thumb']
    return THUMB_REAL if HAND_DETAIL else THUMB
FINGER_R_REAL = (0.050, 0.056, 0.054, 0.047)
# The pad inside the fist set back (+y) behind the thumb and index finger:
# in front, between them, it caught the light as a fleshy fold round the
# slit. In a real loose fist that space is the shadowed inside of the palm.
PALM_PAD_REAL = ((-0.058, 0.018, -0.30), (0.064, 0.115, 0.085))
# With the pad set back the gap is dark by itself; the carved slit then
# only left thin slivers in it (r7 probe). None: no slit.
SLIT_REAL = None
# Gesture hands (the animation's swap meshes; the fist above stays the rest
# hand). 'open': fingers straight and fanned a little, as in a wave, each
# curling a few degrees toward the palm (a dead-straight finger has no back
# for its nail), a little slimmer than the fist's so they part at the tips;
# the thumb relaxed down and forward of the index; a flatter pad.
HAND_POSE = 'fist'
OPEN_HAND = dict(path=((-0.004, -0.128), (-0.014, -0.085), (-0.021, -0.062)), fan=(-6.0, -2.0, 2.0, 6.0), r_k=1.0, knuckle_k=0.45,
                 thumb=(((-0.070, -0.090, -0.08), (-0.105, -0.165, -0.20), (-0.118, -0.200, -0.305)), (0.088, 0.070, 0.048)),
                 pad=((-0.045, -0.030, -0.20), (0.050, 0.110, 0.100)))
HAND_POSES = ('fist', 'open', 'point')

# The rest hand ('fist' above is the pose name the rig and clips use for it).
# 'relaxed' (2026-12-11), after hand-posing references (AnimSchool's "Hand
# Posing Basics" and "Posing Hands for Animation", stylised and real hand
# sculpts): a hanging hand is relaxed, not limp and not closed. The fingers
# curl in a cascade, the little finger most ("the smallest finger closes
# first"), most of it at the first two joints (the end joint is kept for
# tension); the middle, ring and little fingers grouped, the index a little
# apart; four separate fingers, not a mitten; the knuckles on an arc (the
# middle lowest); the thumb resting in front, its pad by the index finger's
# side, not pinching its tip. Phalanges in a real hand's ratio (about
# 1 : 0.62 : 0.48), the middle finger about as long as the palm.
# 'pinch' is the v23..r7 hand (f138's thumb-to-index pincer).
REST_HAND = 'relaxed'
RELAXED = dict(
    # each finger, index (front, -y) to little: knuckle (x, y, z), phalanx
    # lengths, flexion at the knuckle, middle and end joints (degrees),
    # splay (degrees about x; + toward the little finger), base radius
    mcp=((0.004, -0.091, -0.236), (0.006, -0.030, -0.250), (0.006, 0.030, -0.243), (0.004, 0.085, -0.224)),
    seg=((0.115, 0.072, 0.056), (0.126, 0.081, 0.061), (0.118, 0.077, 0.058), (0.094, 0.057, 0.049)),
    flex=((10.0, 24.0, 8.0), (14.0, 30.0, 10.0), (18.0, 34.0, 11.0), (23.0, 38.0, 12.0)),
    splay=(1.5, 0.5, -2.0, -5.0),
    r=(0.036, 0.038, 0.036, 0.031),
    taper=(1.0, 0.93, 0.86, 0.76),
    k=0.012,              # blend between touching fingers: a crease, not a web
    # joints barely raised on a relaxed hand (the fist's bumps and waisted
    # shafts strung the fingers like beads)
    knuckle_k=0.45, waist=0.0012, k_joint=0.008,
    k_palm=0.035,
    # thumb: base (in the ball of the thumb), its joint, tip; radii
    thumb=(((-0.048, -0.116, -0.112), (-0.068, -0.146, -0.226), (-0.070, -0.136, -0.314)), (0.050, 0.042, 0.037)),
    # the palm: one tapered cone per metacarpal, wrist end to knuckle
    # (base point, base radius, knuckle radius), blended into one mass;
    # it ends at the knuckles' arc instead of an egg past them
    meta=(((-0.012, -0.052, -0.040), (-0.006, -0.017, -0.034), (-0.006, 0.018, -0.038), (-0.012, 0.050, -0.048)), 0.050, 0.036),
    k_meta=0.06,
    # the ball of the thumb and the pad on the little finger's side of the palm
    thenar=((-0.042, -0.072, -0.110), (0.046, 0.052, 0.082)),
    hypothenar=((-0.042, 0.074, -0.150), (0.036, 0.042, 0.088)),
    # the open (gesture) hand on the same fingers: near straight, fanned
    open_flex=(4.0, 7.0, 4.0), open_fan=(-6.0, -2.0, 2.0, 6.0),
    open_thumb=(((-0.050, -0.118, -0.112), (-0.068, -0.176, -0.212), (-0.074, -0.206, -0.298)), (0.050, 0.042, 0.037)),
    # the hand's turn and scale (in place of HAND_TURN, HAND_K): hanging
    # relaxed, the back of the hand turns partly to the front, so the knuckles
    # and nails show; edge-on (HAND_TURN) it read thin beside the sleeves
    turn=-35.0, scale=1.32,
)


# 'point' (2026-12-16, the Work act: he tests the counting line with a
# finger): the index finger nearly straight, the others closed into the palm,
# the little finger most, the thumb resting on the middle finger's side.
# Its own table, and in key() only for this pose, so the other hands'
# meshes keep their names in the cache.
POINT_HAND = dict(
    flex=((3.0, 8.0, 4.0), (77.0, 84.0, 34.0), (81.0, 86.0, 36.0), (84.0, 88.0, 38.0)),
    splay=(-1.0, 0.5, -1.0, -3.0),
    thumb=(((-0.048, -0.116, -0.112), (-0.082, -0.146, -0.200), (-0.130, -0.094, -0.250)), (0.050, 0.042, 0.037)),
)

# More gesture hands with their own finger tables (2026-12-17, the About act).
# 'rub': palms together, the fingers straight and side by side, the thumb in
# the hand's own plane, or two palms could not meet. The holding hands come
# from anim/about_grips.py.
HANDS_MORE = {
    'rub': dict(flex=((10.0, 5.0, 3.0), (10.0, 5.0, 3.0), (10.0, 5.0, 3.0), (11.0, 6.0, 3.0)), splay=(-1.0, -0.3, 0.3, 1.0),
                thumb=(((-0.036, -0.112, -0.112), (-0.034, -0.168, -0.205), (-0.030, -0.172, -0.297)), (0.048, 0.042, 0.037))),
    # under a letter's edge: the fingers up one face, the thumb on the other
    'grip': dict(flex=((45.5, 53.0, 4.0), (70.0, 28.0, 4.0), (85.5, 7.5, 4.0), (85.5, 13.0, 4.5)), splay=(2.0, 0.5, -1.5, -4.0),
                 thumb=(((-0.05, -0.118, -0.112), (-0.1599, -0.1527, -0.092), (-0.2101, -0.1072, -0.1542)), (0.05, 0.042, 0.037))),
    # the same for his left hand, which comes more along the word
    'cup': dict(flex=((25.0, 6.0, 41.5), (46.5, 53.5, 4.5), (79.5, 15.5, 5.0), (85.5, 27.5, 4.0)), splay=(2.0, 0.5, -1.5, -4.0),
                thumb=(((-0.05, -0.118, -0.112), (-0.1628, -0.1457, -0.1256), (-0.2153, -0.0864, -0.1725)), (0.05, 0.042, 0.037))),
    # closed, the thumb across it: he knocks with it (the shelf)
    'knock': dict(flex=((80.0, 90.0, 40.0), (82.0, 91.0, 42.0), (83.0, 91.0, 42.0), (84.0, 90.0, 40.0)), splay=(0.5, 0.0, -0.5, -2.0),
                  thumb=(((-0.048, -0.116, -0.112), (-0.112, -0.128, -0.188), (-0.164, -0.052, -0.226)), (0.050, 0.042, 0.037))),
    # over its top edge, leaning: the fingers hang down the front
    'drape': dict(flex=((85.5, 15.5, 4.5), (66.5, 32.0, 5.0), (38.0, 55.0, 4.5), (23.0, 6.0, 41.5)), splay=(2.0, 0.5, -1.5, -4.0),
                  thumb=(((-0.05, -0.118, -0.112), (-0.068, -0.176, -0.212), (-0.074, -0.206, -0.298)), (0.05, 0.042, 0.037))),
}

# Hands on the way from one shape to another, for the frame or two a change
# takes: (from, to, how far).
HAND_MIX = {'ease': ('open', 'fist', 0.5), 'reach1': ('fist', 'w00', 0.35), 'reach2': ('fist', 'w00', 0.72)}
# the About act's changes, three shapes to each: 'open_grip1' is a quarter of the way from open to grip
HAND_MIX.update({f'{a}_{b}{i}': (a, b, i / 4) for a, b in (('fist', 'point'), ('point', 'open'), ('fist', 'open'), ('open', 'grip'), ('open', 'cup'), ('open', 'rub'), ('rub', 'drape'), ('rub', 'fist'), ('fist', 'knock')) for i in (1, 2, 3)})

# Two fingers as a tiny person (the Work act): the index and middle finger are
# the legs, the others tucked under the thumb. 'w00'..'w11' are a walk, two
# steps in twelve shapes. A finger only folds toward the palm, as a knee only
# folds back, so with the palm behind it the little person walks like one.
WALK_N = 12


def walk_table(i):
    legs = []
    for ph in (2 * np.pi * i / WALK_N, 2 * np.pi * i / WALK_N + np.pi):
        lift = max(0.0, -np.sin(ph))                  # the knee comes up while the leg swings forward
        legs.append(tuple(round(float(v), 3) for v in (8.0 - 25.0 * np.cos(ph) + 6.0 * lift, 11.0 + 34.0 * lift, 5.0 + 12.0 * lift)))
    return dict(flex=(*legs, (81.0, 86.0, 36.0), (84.0, 88.0, 38.0)), splay=(1.0, -1.0, -1.0, -3.0),
                thumb=(((-0.048, -0.116, -0.112), (-0.094, -0.130, -0.196), (-0.142, -0.040, -0.236)), (0.050, 0.042, 0.037)))


def hand_table(pose=None):
    """The finger table of a pose that has its own (None: the fist's or the open hand's code)."""
    pose = pose or HAND_POSE
    if pose == 'point':
        return POINT_HAND
    if pose in HANDS_MORE:
        return HANDS_MORE[pose]
    if pose[0] == 'w' and pose[1:].isdigit():
        return walk_table(int(pose[1:]))
    if pose not in HAND_MIX:
        return None
    ends = {'fist': dict(flex=RELAXED['flex'], splay=RELAXED['splay'], thumb=RELAXED['thumb']), 'point': POINT_HAND, 'w00': walk_table(0),
            'open': dict(flex=(RELAXED['open_flex'],) * 4, splay=RELAXED['open_fan'], thumb=RELAXED['open_thumb']), **HANDS_MORE}
    a, b, u = HAND_MIX[pose]
    mix = lambda x, y: tuple(mix(p, q) for p, q in zip(x, y)) if isinstance(x, tuple) else round(x + (y - x) * u, 5)
    return {k: mix(ends[a][k], ends[b][k]) for k in ('flex', 'splay', 'thumb')}


def hand_key():
    """What only the hand meshes depend on beyond key() (the relaxed rest
    hand), so changing it re-meshes just the hands."""
    return (REST_HAND, repr(sorted(RELAXED.items()))) if REST_HAND != 'pinch' else ()


def _relaxed():
    return REST_HAND == 'relaxed' and HAND_DETAIL


def _relaxed_fingers(open_=False):
    """Joints (knuckle to tip) and radii of each finger of the relaxed hand
    (or, open_, its gesture hand), hand frame."""
    R = RELAXED
    out = []
    for i in range(4):
        pts = [np.array(R['mcp'][i], F)]
        th = 0.0
        s = np.radians(R['open_fan'][i] if open_ else R['splay'][i])
        flex = R['open_flex'] if open_ else R['flex'][i]
        if hand_table():
            s, flex = np.radians(hand_table()['splay'][i]), hand_table()['flex'][i]
        for L, f in zip(R['seg'][i], flex):
            th += np.radians(f)
            d = np.array([-np.sin(th), np.cos(th) * np.sin(s), -np.cos(th) * np.cos(s)], F)
            pts.append(pts[-1] + d * F(L))
        out.append((np.array(pts, F), [R['r'][i] * t for t in R['taper']]))
    return out

# ---------------------------------------------------------------- trousers
# Straight legs (the original's barely taper), one cone each so no joint
# ring, a crisp turned hem that flares a little over the shoe.
LEG_X = 0.33
LEG_R = (0.225, 0.205)              # hip, hem
HIPS = (0.56, 0.38)                 # half-width, half-depth of the seat under the sweater

# ------------------------------------------------------------------- shoes
# One smooth shoe: a rounded vamp (superellipsoid) blended into a heel
# column hidden under the trouser hem, on a sole that follows the shoe's own
# footprint, a thin lip proud of it.
SHOE = dict(y=-0.22, r=(0.245, 0.39, 0.20), n=2.4, heel=(0.17, 0.16), heel_y=-0.03, sole=0.045, lip=0.014, turn=-6.0)

# Detail for a real, premium garment at the same proportions (DETAIL False
# gives the plain v23 shapes). Knit gathers where a band pulls the sweater
# in (above the hem band and each cuff): soft vertical pleats, irregular in
# spacing and length, strongest at the band. (n pleats round, outward
# amplitude, height they reach above the band.)
DETAIL = True
GATHER_HEM = dict(n=13, amp=0.014, reach=0.62, seed=0.7)   # (0.011 / 0.26, then 0.016 / 0.42: a row of dark dents on the band's edge)
GATHER_CUFF = dict(n=9, amp=0.013, reach=0.22, seed=2.1)
# A soft fold or two across the inside of each elbow (z of each, from the
# shoulder end of the sleeve as a fraction toward the bag; outward amplitude).
ELBOW = dict(at=(0.50, 0.60), amp=0.008, width=0.022)
# Trousers: a pressed crease down the front and back of each leg (outward
# ridge, half-width), and a soft break where the hem meets the shoe.
CREASE = dict(front=0.0045, back=0.0030, w=0.010, brk=0.007)
# Shoes: the welt seam, a groove round the upper just above the sole.
WELT = dict(z=0.016, depth=0.0025, w=0.004)


def configure(torso=None, legs=None):
    """Set the torso and leg length factors and lay the body out again."""
    global TORSO_K, LEG_K, Z_HEM, Z_CROTCH, Z_SOLE, Z_ANKLE, Z_WRIST, ZC, PARTS
    if torso is not None:
        TORSO_K = float(torso)
    if legs is not None:
        LEG_K = float(legs)
    Z_HEM = Z_SH - TORSO_LEN * TORSO_K
    Z_CROTCH = Z_HEM - HIP_LEN
    Z_SOLE = Z_CROTCH - INSEAM * LEG_K
    Z_ANKLE = Z_SOLE + SHOE_H
    Z_WRIST = Z_HEM + CUFF['top']
    ZC = DOME_TOP - DOME_H
    PARTS = {
        'sweater': (sweater, ((-1.26, -0.82, Z_HEM - 0.18), (1.26, 0.66, -0.80))),
        'hands': (hands, ((-1.24, -0.56, Z_HEM - 0.80), (1.24, 0.36, Z_HEM + 0.06))),
        'trousers': (trousers, ((-0.66, -0.50, Z_ANKLE - 0.08), (0.66, 0.44, Z_HEM + 0.45))),
        'shoes': (shoes, ((-0.72, -0.80, Z_SOLE - 0.05), (0.72, 0.42, Z_SOLE + 0.50))),
    }


def _smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _round_isect(a, b, r):
    """Intersection of two distance fields with the edge rounded by r."""
    a = a + F(r)
    b = b + F(r)
    w = np.stack([a, b], 1)
    return (np.minimum(np.maximum(a, b), 0.0) + S.length(np.maximum(w, 0.0)) - F(r)).astype(F)


def _supercyl(p, c, a, b, z0, z1, n=3.0, r=0.06):
    """A vertical cylinder of superellipse section (half-axes a, b, power n:
    2 is an ellipse, higher squarer) from z0 to z1, edges rounded by r."""
    x = np.abs(p[:, 0] - F(c[0])) / F(a)
    y = np.abs(p[:, 1] - F(c[1])) / F(b)
    s = (x ** n + y ** n) ** (1.0 / n)
    dz = np.abs(p[:, 2] - F((z0 + z1) * 0.5)) - F((z1 - z0) * 0.5)
    return _round_isect((s - 1.0) * F(min(a, b)), dz, r)


def _ribs(angle, z, z0, z1, n, depth):
    """Inward displacement of a ribbed band between z0 and z1 (soft edges)."""
    band = _smoothstep(z0 - 0.012, z0 + 0.012, z) * (1.0 - _smoothstep(z1 - 0.012, z1 + 0.012, z))
    return (band * (F(0.010) + F(depth) * (0.5 + 0.5 * np.cos(angle * F(n))))).astype(F)


def _superellipsoid(p, c, r, n):
    """Approximate distance to a superellipsoid (power n: 2 is an ellipsoid)."""
    q = np.abs(p - np.asarray(c, F)) / np.asarray(r, F)
    s = (q[:, 0] ** n + q[:, 1] ** n + q[:, 2] ** n) ** (1.0 / n)
    return ((s - 1.0) * F(min(r))).astype(F)


def _section(z):
    """The torso's section at height z (clamped to ZC above): half-width,
    half-depth, power and centre y. From the hem (t 0) to ZC (t 1): the band
    gathers the hem in, the sweater bags out over it, then the sides run
    nearly straight up and broaden a little to the chest. The blouse fades out
    as the chest comes in, so there is no waist pinch between them."""
    t = np.clip((np.minimum(z, F(ZC)) - F(Z_HEM)) / F(ZC - Z_HEM), 0.0, 1.0).astype(F)
    up = _smoothstep(0.25, 1.0, t).astype(F)
    blouse = (1.0 - _smoothstep(0.08, 0.45, t)).astype(F)
    band = (1.0 - _smoothstep(0.02, 0.11, t)).astype(F)
    w = F(WAIST_W) + F(CHEST_W - WAIST_W) * up + F(BLOUSE) * blouse - F(HEM_IN) * band
    d = F(WAIST_D) + F(CHEST_D - WAIST_D) * up + F(BLOUSE * 0.8) * blouse - F(HEM_IN) * band
    n = F(SECTION_N[0]) + F(SECTION_N[1] - SECTION_N[0]) * up
    cy = F(TORSO_Y) - F(CHEST_FWD) * up
    return w, d, n, cy


def _sec_radius(p, w, d, n, cy):
    x = np.abs(p[:, 0]) / w
    y = np.abs(p[:, 1] - cy) / d
    return (x ** n + y ** n) ** (1.0 / n)


def _torso(p):
    z = p[:, 2]
    w, d, n, cy = _section(z)
    d = _back_fill(p, d, cy, z)
    s2 = _sec_radius(p, w, d, n, cy)
    qz = np.maximum(z - F(ZC), 0.0) / F(DOME_H)
    m = F(DOME_N)
    s = (s2 ** m + qz ** m) ** (1.0 / m)
    lat = (s - 1.0) * np.minimum(np.minimum(w, d), F(DOME_H))
    dd = _round_isect(lat.astype(F), F(Z_HEM) - z, 0.09)
    ang = np.arctan2(p[:, 0], -(p[:, 1] - F(TORSO_Y)))
    dd = dd + _ribs(ang, z, Z_HEM + 0.14, Z_HEM, RIBS, RIB_DEPTH)
    if DETAIL:
        dd = dd - _gathers(ang, z, Z_HEM + 0.14, GATHER_HEM)
    return dd


def _gathers(ang, z, z_band, g):
    """Outward displacement of soft pleats above a band at z_band that
    gathers the knit: round the garment (ang), irregular in spacing (a
    warped phase) and in how far up each runs, strongest at the band."""
    sd = F(g['seed'])
    ph = F(g['n']) * ang + F(1.2) * np.sin(F(2.0) * ang + sd) + F(0.7) * np.sin(F(5.0) * ang + F(2.3) * sd)
    reach = F(g['reach']) * (F(0.65) + F(0.35) * np.sin(F(3.0) * ang + F(1.7) * sd))
    h = z - F(z_band)
    # Each pleat fades slowly up from the band (a dent that stopped short
    # read as a dark spot), the ripple even about zero.
    t = _smoothstep(-0.01, 0.04, h) * np.clip(1.0 - h / np.maximum(reach, F(0.05)), 0.0, 1.0) ** 1.5
    return (F(g['amp']) * t * np.cos(ph)).astype(F)


def cap_z(p):
    """Height of the torso's cap (the shoulder line) over (x, y), for points
    inside the chest's section."""
    w, d0, n, cy = _section(np.full(len(p), ZC, F))
    z = np.full(len(p), F(DOME_TOP - 0.1))
    for _ in range(3):           # the back fill depends on the height it gives
        d = _back_fill(p, d0, cy, z)
        s2 = np.minimum(_sec_radius(p, w, d, n, cy), 1.0)
        z = (F(ZC) + F(DOME_H) * (1.0 - s2 ** DOME_N) ** (1.0 / DOME_N)).astype(F)
    return z


def _back_fill(p, d, cy, z):
    """The half-depth behind the centre, filled out over the cap (BACK_FILL)."""
    fill = F(BACK_FILL) * _smoothstep(ZC, DOME_TOP, z).astype(F)
    return np.where(p[:, 1] > cy, d + fill, d).astype(F)


def arm_points():
    """The +X sleeve's shoulder end and bag centre."""
    a = (ARM_TOP[0], TORSO_Y + ARM_TOP[1], ARM_TOP[2])
    b = (ARM_BAG[0], TORSO_Y + ARM_BAG[1], Z_HEM + ARM_BAG[2])
    return a, b


def _arm(m):
    """The +X sleeve and cuff, for mirrored points m. One cone, so no joint
    ring (S.tube's smooth union of two cones swells where they meet: v7's
    elbow ring)."""
    a, b = arm_points()
    d = S.round_cone(m, a, b, ARM_R[0], ARM_R[1])
    c = CUFF
    z0, z1 = Z_HEM + c['bot'], Z_HEM + c['top']
    cc = (c['x'], TORSO_Y + c['y'], (z0 + z1) * 0.5)
    cuff = S.cylinder(m, cc, c['r'], (z1 - z0) * 0.5, round_=c['round'])
    q = m - np.asarray(cc, F)
    cuff = cuff + _ribs(np.arctan2(q[:, 0], -q[:, 1]), m[:, 2], z1, z0, RIBS // 3, RIB_DEPTH)
    if DETAIL:
        # Pleats where the cuff gathers the sleeve, and soft folds across
        # the inside of the elbow (the front and the side toward the body).
        d = d - _gathers(np.arctan2(q[:, 0], -q[:, 1]), m[:, 2], z1, GATHER_CUFF)
        a_, b_ = np.asarray(a, F), np.asarray(b, F)
        ax = b_ - a_
        t = ((m - a_) @ ax) / F(ax @ ax)
        rel = m - (a_ + t[:, None] * ax)
        inner = np.clip((-rel[:, 1] * F(0.8) - rel[:, 0] * F(0.6)) / F(0.2), 0.0, 1.0)
        fold = np.zeros(len(m), F)
        for k, at in enumerate(ELBOW['at']):
            tt = t - F(at) + F(0.10) * rel[:, 0] * (1 if k else -1)      # each a little slanted
            fold = np.maximum(fold, np.exp(-(tt * np.linalg.norm(ax) / F(ELBOW['width'])) ** 2).astype(F) * F(1.0 - 0.3 * k))
        d = d - F(ELBOW['amp']) * fold * inner * inner
    # A crisp line where the bag folds over the cuff.
    return S.smin(d, cuff, 0.012)


def collar_top(y):
    """Height of the collar's top edge at y: sloping from the back down round
    the sides, then lowered in front, under the chin (the jaw's underside is
    at -0.92 there, -0.63 at the sides, -0.66 at the nape)."""
    c = COLLAR
    yy = y - F(NECK_Y)
    front = _smoothstep(-0.40, 0.0, yy)
    back = np.clip(yy / F(c['b']), 0.0, 1.0)
    z = F(c['front']) + (F(c['side']) - F(c['front'])) * front + (F(c['back']) - F(c['side'])) * back
    return z.astype(F)


def _collar(p):
    """The turtleneck: a loose hollow knit tube, its top folded down."""
    c = COLLAR
    z = p[:, 2]
    x = p[:, 0] / F(c['a'])
    yy = (p[:, 1] - F(NECK_Y)) / F(c['b'])
    s = np.sqrt(x * x + yy * yy)
    r = F(min(c['a'], c['b']))
    radial = (s - 1.0) * r                       # 0 on the band's outer surface
    top = collar_top(p[:, 1])
    base = cap_z(p)                              # where it leaves the shoulders
    h = top - z                                  # depth below the top edge
    rest = np.maximum(top - base - F(c['roll']), 0.05)
    h_edge = F(c['roll']) + F(c['edge']) * rest
    r0 = F(c['roll']) + F(c['rib'][0]) * rest
    r1 = F(c['roll']) + F(c['rib'][1]) * rest
    roll = _smoothstep(-0.02, 0.35 * c['roll'], h) * (1.0 - _smoothstep(0.55 * c['roll'], 1.10 * c['roll'], h))
    step = _smoothstep(h_edge - 0.010, h_edge + 0.010, h)
    edge_line = np.exp(-((h - h_edge - 0.012) / 0.010) ** 2)
    u = np.clip((h - r0) / np.maximum(r1 - r0, 0.02), 0.0, 1.0)
    rib = np.sqrt(np.maximum(np.sin(np.pi * u), 0.0))
    seam_line = np.exp(-((z - base - 0.014) / 0.010) ** 2)
    out = (radial - F(c['roll_out']) * roll + F(c['step']) * step + F(0.010) * edge_line
           - F(c['rib_out']) * rib + F(0.010) * seam_line)
    shell = np.maximum(out, -(radial + F(c['wall'])))
    d = S.smax(shell, z - top, c['top_r'])       # the rolled rim, rounded inside and out
    return np.maximum(d, F(Z_SH - 0.30) - z).astype(F)


def sweater(p):
    d = _torso(p)
    # Broad blend at the shoulder top, so the sleeve's end is the shoulder's
    # corner and not a ball on it; little lower down, so a crease runs from
    # the armpit to the hem and the arms read as arms.
    k = F(ARM_K[0]) + F(ARM_K[1] - ARM_K[0]) * _smoothstep(ARM_TOP[2] - 0.30, ARM_TOP[2] + 0.10, p[:, 2])
    a = _arm(S.mirror_x(p))
    h = np.maximum(k - np.abs(d - a), 0.0) / k
    d = np.minimum(d, a) - h * h * k * 0.25
    d = S.smin(d, _collar(p), 0.015)          # a crisp join: the collar is sewn on
    return d.astype(F)


def sweater_torso(p):
    """The sweater without its sleeves (animation): complete under the arms.
    In the merged sweater the sleeve and torso share one skin along the
    crease from armpit to hem, and a raised arm stretched that crease into a
    sheet; apart, the torso stays put and the sleeve swings clear."""
    return S.smin(_torso(p), _collar(p), 0.015).astype(F)


def sleeves(p):
    """Both sleeves with their cuffs (animation). Each starts in a ball
    centred on the shoulder joint (ARM_TOP), so turning the arm there turns
    the ball in place, hidden inside the shoulder."""
    return _arm(S.mirror_x(p)).astype(F)


def hand_box():
    """Meshing box for the hands in the current pose (an open hand reaches
    further down than the fist)."""
    lo, hi = PARTS['hands'][1]
    if HAND_POSE == 'fist':
        return lo, hi
    return (lo[0] - 0.06, lo[1] - 0.06, Z_HEM - 0.95), (hi[0] + 0.06, hi[1] + 0.04, hi[2])


def hand_wrist():
    c = CUFF
    return np.array([c['x'], TORSO_Y + c['y'] - 0.01, Z_HEM - 0.07], F)


def _hand_q(p):
    """Points in the (left or right) hand's unit frame."""
    m = S.mirror_x(p)
    turn, k = _hand_tk()
    return (((m - hand_wrist()) @ S.rot_z(turn)) / F(k)).astype(F)


def _hand_tk():
    """The hand frame's turn and scale."""
    return (RELAXED['turn'], RELAXED['scale']) if _relaxed() else (HAND_TURN, HAND_K)


def _finger_paths():
    """Each finger's joints (knuckle to tip) and radii there, hand frame."""
    if _relaxed():
        return _relaxed_fingers(open_=HAND_POSE == 'open')
    out = []
    for i, (dy, r, k) in enumerate(FINGERS):
        pts = [np.array([KNUCKLE[0], dy, KNUCKLE[1]], F)]
        if HAND_POSE == 'open':
            fan = np.radians(OPEN_HAND['fan'][i])
            for sx, sz in OPEN_HAND['path']:
                pts.append(pts[-1] + np.array([sx * k, -sz * k * np.sin(fan), sz * k * np.cos(fan)], F))
            out.append((np.array(pts, F), [FINGER_R_REAL[i] * t * OPEN_HAND['r_k'] for t in FINGER_TAPER]))
            continue
        for sx, sz in (FINGER_PATH_REAL if HAND_DETAIL else FINGER_PATH):
            pts.append(pts[-1] + np.array([sx * k, -0.002, sz * k], F))
        if HAND_DETAIL:
            radii = [FINGER_R_REAL[i] * t for t in FINGER_TAPER]
        else:
            radii = [r, r * 0.95, r * 0.9, r * 0.82]
        out.append((np.array(pts, F), radii))
    return out


def _unit(v):
    v = np.asarray(v, F)
    return (v / np.linalg.norm(v)).astype(F)


def _finger_frames(pts):
    """Per segment of a curled finger: direction and its back (dorsal)
    direction, away from the curl's centre."""
    dirs = [_unit(b - a) for a, b in zip(pts[:-1], pts[1:])]
    backs = []
    for i, dd in enumerate(dirs):
        turn = (dirs[i + 1] - dd) if i + 1 < len(dirs) else (dd - dirs[i - 1])
        perp = turn - (turn @ dd) * dd
        backs.append(_unit(-perp))
    return dirs, backs


def _nail(q, a, b, r, back, spec):
    """(plate mask, fold mask, u along the nail 0 base..1 free edge, v
    across -1..1) of a nail on the segment a->b of radius r, facing back."""
    ax = b - a
    ln = float(np.linalg.norm(ax))
    dd = ax / F(ln)
    side = _unit(np.cross(dd, back))
    rel = q - a
    u = (rel @ dd) / F(ln)
    ang = np.degrees(np.arctan2(rel @ side, rel @ back))
    half, u0, u1 = spec['half'], spec['u0'], spec['u1']
    across = np.abs(ang) / F(half)
    # The cuticle a U (its middle nearest the knuckle), the free edge a
    # gentle smile: straight, the thumb's nail read as a plaster (r7 probe).
    a2 = np.minimum(across, F(1.0)) ** 2
    ub = F(u0) + F(spec['arc'][0]) * a2
    ue = F(u1) - F(spec['arc'][1]) * a2
    plate = (_smoothstep(0.0, 0.10, u - ub) * (1.0 - _smoothstep(-0.06, 0.0, u - ue))
             * (1.0 - _smoothstep(0.85, 1.0, across)))
    fold = (np.exp(-((u - ub) / F(0.09)) ** 2) * (across < 1.05)
            + np.exp(-((across - F(1.0)) / F(0.13)) ** 2) * ((u > ub) & (u < ue - 0.15)))
    fold = np.clip(fold, 0.0, 1.0) * (rel @ back > 0)
    nu = np.clip((u - ub) / np.maximum(ue - ub, F(0.1)), 0.0, 1.0)
    nv = np.clip(ang / F(half), -1.0, 1.0)
    return plate.astype(F), fold.astype(F), nu.astype(F), nv.astype(F)


def _thumb_nail_frame():
    (a, b), face = (np.array(_thumb()[0][1], F), np.array(_thumb()[0][2], F)), np.array(THUMB_NAIL['face'], F)
    dd = _unit(b - a)
    return a, b, _unit(face - (face @ dd) * dd)


def _hand_detail(q):
    """The premium hand's relief (outward, hand frame units) and its shader
    coordinates: knuckle bumps, nails and their folds; per point the nail
    (plate mask, u, v), the knuckle-wrinkle zones (mask and the coordinate
    across the wrinkles) and the fingertips."""
    n = len(q)
    disp = np.zeros(n, F)
    nail = np.zeros(n, F); nu = np.zeros(n, F); nv = np.zeros(n, F)
    wr = np.zeros(n, F); wr_s = np.zeros(n, F); tip = np.zeros(n, F)
    fl = np.zeros(n, F); fl_s = np.zeros(n, F)
    for pts, radii in _finger_paths():
        dirs, backs = _finger_frames(pts)
        r = radii[0]
        if HAND_POSE == 'open':
            # Fanned, a finger's strip follows its own line down the hand
            # (its y at each height), not the knuckle's y.
            yz = np.interp(q[:, 2], pts[::-1, 2], pts[::-1, 1]).astype(F)
            on = np.clip(1.0 - np.abs(q[:, 1] - yz) / F(r * 0.95), 0.0, 1.0)
        else:
            on = np.clip(1.0 - np.abs(q[:, 1] - pts[0][1]) / F(r * 0.95), 0.0, 1.0)    # this finger's strip
        joint_back = [backs[0], _unit(backs[0] + backs[1]), _unit(backs[1] + backs[2])]
        joint_ax = [dirs[0], _unit(dirs[0] + dirs[1]), _unit(dirs[1] + dirs[2])]
        for j, ((amp, w), c0) in enumerate(zip(KNUCKLES, pts[:3])):
            c = c0 + joint_back[j] * F(radii[j] * 0.9)
            g = np.exp(-(S.length(q - c) / F(w)) ** 2).astype(F)
            # Straight, a finger's joints barely show (bent, the bone pushes
            # the skin out): the open hand's bumps read as a bony old hand.
            kk = RELAXED['knuckle_k'] if _relaxed() else (OPEN_HAND['knuckle_k'] if HAND_POSE == 'open' else 1.0)
            disp += F(amp * kk) * g
            # Wrinkles across the back of the joint (bent, the skin bunches).
            rel = q - c0
            sj = rel @ joint_ax[j]
            back_side = np.clip((rel @ joint_back[j]) / F(radii[j]) - 0.2, 0.0, 1.0)
            m = np.exp(-(sj / F(0.032 if j else 0.040)) ** 2) * back_side * on
            pick = m > wr
            wr = np.where(pick, m, wr).astype(F)
            wr_s = np.where(pick, sj, wr_s).astype(F)
            # The flexion crease on the palm side of the joint (inside the
            # bend): one or two deep lines, as on a real finger.
            palm_side = np.clip(-(rel @ joint_back[j]) / F(radii[j]) - 0.1, 0.0, 1.0)
            mf = np.exp(-(sj / F(0.020)) ** 2) * palm_side * on
            pick = mf > fl
            fl = np.where(pick, mf, fl).astype(F)
            fl_s = np.where(pick, sj, fl_s).astype(F)
        plate, fold, u, v = _nail(q, pts[2], pts[3], radii[3], backs[2], NAIL)
        plate, fold = plate * on, fold * on
        disp += F(NAIL['raise_']) * plate - F(NAIL['fold']) * fold
        pick = plate > nail
        nail = np.where(pick, plate, nail); nu = np.where(pick, u, nu); nv = np.where(pick, v, nv)
        tip = np.maximum(tip, np.exp(-(S.length(q - pts[3]) / F(0.055)) ** 2).astype(F))
    a, b, face = _thumb_nail_frame()
    plate, fold, u, v = _nail(q, a, b, _thumb()[1][2], face, THUMB_NAIL)
    near = (S.length(q - b) < 0.12).astype(F)
    plate, fold = plate * near, fold * near
    disp += F(NAIL['raise_']) * plate - F(NAIL['fold']) * fold
    pick = plate > nail
    nail = np.where(pick, plate, nail); nu = np.where(pick, u, nu); nv = np.where(pick, v, nv)
    tip = np.maximum(tip, np.exp(-(S.length(q - b) / F(0.06)) ** 2).astype(F))
    # The thumb's joint: wrinkles across its back.
    c0 = np.array(_thumb()[0][1], F)
    sj = (q - c0) @ _unit(np.array(_thumb()[0][2], F) - np.array(_thumb()[0][0], F))
    m = np.exp(-(sj / F(0.035)) ** 2) * np.clip(((q - c0) @ face) / F(_thumb()[1][1]) - 0.2, 0.0, 1.0) * (S.length(q - c0) < 0.12)
    pick = m > wr
    wr = np.where(pick, m, wr).astype(F); wr_s = np.where(pick, sj, wr_s).astype(F)
    mf = np.exp(-(sj / F(0.022)) ** 2) * np.clip(-((q - c0) @ face) / F(_thumb()[1][1]) - 0.1, 0.0, 1.0) * (S.length(q - c0) < 0.12)
    pick = mf > fl
    fl = np.where(pick, mf, fl).astype(F); fl_s = np.where(pick, sj, fl_s).astype(F)
    return disp.astype(F), {'nail': nail.astype(F), 'nail_u': nu.astype(F), 'nail_v': nv.astype(F),
                            'knuckle': wr.astype(F), 'wr_s': wr_s.astype(F), 'tip': tip.astype(F),
                            'flex': fl.astype(F), 'fl_s': fl_s.astype(F)}


def hand_attrs(v, n):
    """Per-vertex attributes for the hand shader (body._hand_detail), and
    'palm': 1 on the palm side (lighter, less pigmented skin)."""
    q = _hand_q(v)
    _, at = _hand_detail(q)
    nm = n.copy()
    nm[:, 0] = np.where(v[:, 0] < 0, -nm[:, 0], nm[:, 0])
    nq = nm @ S.rot_z(_hand_tk()[0])
    at['palm'] = (_smoothstep(0.25, 0.75, -nq[:, 0]) * (1.0 - at['knuckle'])).astype(F)
    # 'open', as figure.skin_masks gives the face (1 open, lower in folds
    # and the hollow inside the fist): the skin shader darkens and reddens
    # folds by it. Without it the hands read 0, every point a deep fold,
    # and the whole hand took the fold colour (why they ran more orange
    # than the face).
    op = np.zeros(len(v), F)
    steps = (0.008, 0.02, 0.045)
    for st in steps:
        op += np.clip(hands((v + n * F(st)).astype(F)) / F(st), 0.0, 1.0)
    at['open'] = (op / F(len(steps))).astype(F)
    return at


def _digit(q, pts, radii, back):
    """A finger or the thumb (HAND_DETAIL): its phalanges blended at the
    joints, the shafts a little waisted, the end tapering to a fingertip
    with its pad on the palm side (`back` is the way the nail faces)."""
    g = DIGIT
    pts = np.asarray(pts, F)
    r = [float(x) for x in radii]
    r[-1] *= g['tip']
    d = None
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        di = S.round_cone(q, a, b, r[i], r[i + 1])
        ab = b - a
        t = np.clip(((q - a) @ ab) / F(ab @ ab), 0.0, 1.0)
        di = di + F(RELAXED['waist'] if _relaxed() else g['waist']) * np.sin(np.pi * t) ** 2
        d = di if d is None else S.smin(d, di, RELAXED['k_joint'] if _relaxed() else g['k'])
    a, b = pts[-2], pts[-1]
    dd = _unit(b - a)
    side = _unit(np.cross(dd, back))
    rt = r[-1]
    c = b - dd * F(float(np.linalg.norm(b - a)) * g['pulp_at']) - back * F(rt * 0.32)
    rel = q - c
    local = np.stack([rel @ side, rel @ back, rel @ dd], -1).astype(F)
    pulp = S.ellipsoid(local, (0.0, 0.0, 0.0), tuple(float(x) * rt for x in g['pulp']))
    return S.smin(d, pulp, 0.012).astype(F)


def _hands_relaxed(q):
    """The relaxed rest hand (and its open gesture hand): the palm with the
    ball of the thumb and the pad opposite, four separate fingers, the thumb
    joined to the rest only through the palm."""
    R = RELAXED
    base, rb, rk = R['meta']
    d = S.capsule(q, (0.0, 0.0, 0.06), (-0.006, 0.0, -0.05), 0.082)
    for b0, m in zip(base, R['mcp']):
        d = S.smin(d, S.round_cone(q, b0, m, rb, rk), R['k_meta'])
    d = S.smin(d, S.ellipsoid(q, *R['thenar']), 0.03)
    d = S.smin(d, S.ellipsoid(q, *R['hypothenar']), 0.03)
    fingers = None
    for pts, radii in _finger_paths():
        f = _digit(q, pts, radii, _finger_frames(pts)[1][-1])
        fingers = f if fingers is None else S.smin(fingers, f, R['k'])
    tt = _digit(q, _thumb()[0], _thumb()[1], _thumb_nail_frame()[2])
    thumb = S.smin(d, tt, 0.04)
    d = np.minimum(S.smin(d, fingers, R['k_palm']), thumb)
    d = np.minimum(d, tt)
    near = np.abs(d) < 0.05
    if near.any():
        disp, _ = _hand_detail(q[near])
        d = d.copy()
        d[near] = d[near] - disp
    return (d * F(RELAXED['scale'])).astype(F)


def hands(p):
    q = _hand_q(p)
    if _relaxed():
        return _hands_relaxed(q)
    d = S.ellipsoid(q, PALM[0], PALM[1])
    d = S.smin(d, S.capsule(q, (0.0, 0.0, 0.05), (-0.005, 0.0, -0.10), 0.095), 0.05)
    fingers = None
    for pts, radii in _finger_paths():
        if HAND_DETAIL:
            f = _digit(q, pts, radii, _finger_frames(pts)[1][-1])
        else:
            f = S.tube(q, list(pts), radii, k=0.0)
        fingers = f if fingers is None else S.smin(fingers, f, 0.02)    # together, soft grooves between
    if HAND_DETAIL:
        tt = _digit(q, _thumb()[0], _thumb()[1], _thumb_nail_frame()[2])
    else:
        tt = S.tube(q, THUMB[0], THUMB[1], k=0.0)
    thumb = S.smin(d, tt, 0.04)
    pad = PALM_PAD_REAL if HAND_DETAIL else PALM_PAD
    if HAND_POSE == 'open':
        pad = OPEN_HAND['pad']
    d = S.smin(d, S.ellipsoid(q, pad[0], pad[1]), 0.04)
    d = np.minimum(S.smin(d, fingers, 0.045), thumb)      # the thumb meets the rest only through the palm
    if not HAND_DETAIL or SLIT_REAL is not None:
        d = S.smax(d, -_slit(q), 0.008)
    d = np.minimum(d, tt)
    if HAND_DETAIL:
        # Only near the surface (the relief is a few thousandths; far off
        # it would bend the field the mesher's coarse pass reads).
        near = np.abs(d) < 0.05
        if near.any():
            disp, _ = _hand_detail(q[near])
            d = d.copy()
            d[near] = d[near] - disp
    return (d * F(HAND_K)).astype(F)


def _slit(q):
    """The slot under the thumb (SLIT): distance in x-z to the polyline less a
    half-width that grows toward the opening, bounded behind at SLIT_BACK."""
    pts, ws = SLIT
    best = np.full(len(q), F(1e3))
    for (a, b), (wa, wb) in zip(zip(pts[:-1], pts[1:]), zip(ws[:-1], ws[1:])):
        a = np.array(a, F); b = np.array(b, F)
        ab = b - a
        rel = q[:, [0, 2]] - a
        t = np.clip((rel @ ab) / F(ab @ ab), 0.0, 1.0)
        dist = np.linalg.norm(rel - t[:, None] * ab, axis=1) - (F(wa) + F(wb - wa) * t)
        best = np.minimum(best, dist)
    return S.smax(best, q[:, 1] - F(SLIT_BACK), 0.01).astype(F)


def trousers(p):
    m = S.mirror_x(p)
    hips = _supercyl(p, (0.0, -0.04), HIPS[0], HIPS[1], Z_CROTCH + 0.06, Z_HEM + 0.30, n=2.2, r=0.12)
    top = (LEG_X, -0.04, Z_CROTCH + 0.06)
    hem = (LEG_X + 0.005, -0.05, Z_ANKLE + 0.05)
    leg = S.round_cone(m, top, hem, LEG_R[0], LEG_R[1])
    d = S.smin(hips, leg, 0.10)
    # The hem: a crisp turned edge, a little proud, flaring over the shoe.
    z = p[:, 2]
    ridge = np.exp(-((z - F(Z_ANKLE + 0.065)) / 0.010) ** 2)
    flare = _smoothstep(Z_ANKLE + 0.10, Z_ANKLE - 0.01, z)
    d = d - F(0.006) * ridge - F(0.016) * flare
    if DETAIL:
        # The leg's centre line at this height, front and back of it the
        # pressed creases; a soft break fold across the front above the hem.
        tl = np.clip((z - F(top[2])) / F(hem[2] - top[2]), 0.0, 1.0)
        cx = F(top[0]) + F(hem[0] - top[0]) * tl
        cy = F(top[1]) + F(hem[1] - top[1]) * tl
        lat = m[:, 0] - cx
        on = _smoothstep(Z_CROTCH - 0.05, Z_CROTCH - 0.20, z)
        line = np.exp(-(lat / F(CREASE['w'])) ** 2) * on
        front = (m[:, 1] < cy).astype(F)
        d = d - (F(CREASE['front']) * front + F(CREASE['back']) * (1.0 - front)) * line
        brk = np.exp(-((z - F(Z_ANKLE + 0.15)) / 0.03) ** 2) * front * np.clip(1.0 - np.abs(lat) / 0.17, 0.0, 1.0)
        d = d - F(CREASE['brk']) * brk
    # Cut off inside the shoe (the cone's round end would hang out of it).
    return S.smax(d, F(Z_ANKLE - 0.01) - z, 0.01).astype(F)


def _shoe_upper(q):
    """The shoe above its sole, for mirrored, turned points q."""
    s = SHOE
    x0 = LEG_X + 0.03
    z0 = Z_SOLE + s['sole']
    vamp = _superellipsoid(q, (x0, s['y'], z0), s['r'], s['n'])
    hx, hy = s['heel']
    heel = _supercyl(q, (x0 - 0.01, s['heel_y']), hx, hy, z0 - 0.05, Z_ANKLE + 0.04, n=2.2, r=0.08)
    d = S.smin(vamp, heel, 0.12)
    return S.smax(d, z0 - q[:, 2], 0.01)


def shoes(p):
    m = S.mirror_x(p)
    s = SHOE
    x0 = LEG_X + 0.03
    pv = np.array([x0, -0.10, 0.0], F)
    q = (m - pv) @ S.rot_z(s['turn']) + pv
    upper = _shoe_upper(q)
    if DETAIL:
        upper = upper + F(WELT['depth']) * np.exp(-((q[:, 2] - F(Z_SOLE + s['sole'] + WELT['z'])) / F(WELT['w'])) ** 2)
    # The sole follows the shoe's own footprint (its section just above the
    # sole), a lip proud of it: v7's box sole read as a tray.
    qf = q.copy()
    qf[:, 2] = F(Z_SOLE + s['sole'] + 0.04)
    foot = _shoe_upper(qf) - F(s['lip'])
    slab = np.abs(q[:, 2] - F(Z_SOLE + s['sole'] * 0.5)) - F(s['sole'] * 0.5)
    sole = _round_isect(foot, slab, 0.012)
    return S.smin(upper, sole, 0.006).astype(F)


configure()


def shoe_coords(p):
    """(along, across, sole) for the shoe shader: along the shoe from the
    heel (0) to the toe (1), across from its middle line (-1..1, outer side
    +), and 1 on the sole and heel block."""
    m = S.mirror_x(p)
    s = SHOE
    x0 = LEG_X + 0.03
    pv = np.array([x0, -0.10, 0.0], F)
    q = (m - pv) @ S.rot_z(s['turn']) + pv
    toe = s['y'] - s['r'][1]
    heel = s['heel_y'] + s['heel'][1]
    along = np.clip((F(heel) - q[:, 1]) / F(heel - toe), 0.0, 1.0)
    across = np.clip((q[:, 0] - F(x0)) / F(s['r'][0]), -1.2, 1.2)
    sole = 1.0 - _smoothstep(Z_SOLE + s['sole'] - 0.002, Z_SOLE + s['sole'] + 0.006, q[:, 2])
    return along.astype(F), across.astype(F), sole.astype(F)


def rib_mask(p):
    """1 where the sweater is rib knit: the hem band, the cuffs, the
    turtleneck (above its seam)."""
    z = p[:, 2]
    hem = (1.0 - _smoothstep(Z_HEM + 0.13, Z_HEM + 0.15, z)) * (1.0 - _smoothstep(0.66, 0.72, np.abs(p[:, 0])))
    m = S.mirror_x(p)
    c = CUFF
    rr = np.hypot(m[:, 0] - F(c['x']), m[:, 1] - F(TORSO_Y + c['y']))
    cuff = (1.0 - _smoothstep(Z_HEM + c['top'] - 0.005, Z_HEM + c['top'] + 0.01, z)) * (1.0 - _smoothstep(c['r'] + 0.02, c['r'] + 0.05, rr))
    collar = _smoothstep(0.012, 0.002, _collar(p)) * _smoothstep(0.012, 0.028, z - cap_z(p))
    return np.maximum.reduce([hem, cuff, collar]).astype(F)


def attrs(name, v, n):
    """Per-vertex attributes for a part's look-stage shader."""
    if name == 'sweater':
        return {'rib': rib_mask(v)}
    if name == 'hands':
        return hand_attrs(v, n)
    if name == 'shoes':
        a, c, so = shoe_coords(v)
        return {'shoe_u': a, 'shoe_x': c, 'sole': so}
    return {}


def key():
    """Everything the body's meshes depend on, for the mesh cache."""
    return (Z_SH, TORSO_Y, TORSO_LEN, HIP_LEN, INSEAM, SHOE_H, TORSO_K, LEG_K, CHEST_W, WAIST_W, CHEST_D, WAIST_D,
            SECTION_N, CHEST_FWD, BLOUSE, HEM_IN, DOME_TOP, DOME_H, DOME_N, BACK_FILL, RIBS, RIB_DEPTH,
            ARM_TOP, ARM_BAG, ARM_R, ARM_K, sorted(CUFF.items()), sorted(COLLAR.items()),
            HAND_K, PALM, PALM_PAD, FINGERS, KNUCKLE, FINGER_PATH, THUMB, HAND_TURN, SLIT, SLIT_BACK, LEG_X, LEG_R, HIPS, sorted(SHOE.items()),
            sorted((k, v[1]) for k, v in PARTS.items()), 'v23',
            (DETAIL, sorted(GATHER_HEM.items()), sorted(GATHER_CUFF.items()), sorted(ELBOW.items()), sorted(CREASE.items()), sorted(WELT.items())),
            (HAND_DETAIL, KNUCKLES, sorted(NAIL.items()), sorted(THUMB_NAIL.items()), sorted(DIGIT.items()), PALM_PAD_REAL, FINGER_TAPER, FINGER_R_REAL, FINGER_PATH_REAL, SLIT_REAL, THUMB_REAL),
            (HAND_POSE, sorted((hand_table() or OPEN_HAND).items())) if HAND_POSE != 'fist' else ())   # boxes too: a clipped box is a hole
