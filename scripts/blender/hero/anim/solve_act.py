"""The Contact act, blocked: the key poses of "press the résumé" (step 3 of
the interactions plan). From the lean he notices the résumé on the floor two
steps to screen left, pushes off the card and uncrosses straight into his
first step, squats with staggered feet and picks it up with his right hand,
glances at it, shows it to you, winds up and throws it at you; then turns,
walks back, lays his forearm on the card, crosses his ankles and settles into
the lean (research_notes/Natural lean and crossed legs/lean_motion.md for
the beats and frame counts).

Every key is solved (act_rig): planted feet exactly on their footprints, the
grabbing hand on the paper, the forearm on the card, the weight over the feet,
warm-started from the key before so neighbouring keys stay on the same branch.
Writes anim/contact_act_keys.json (one entry per key, for clips.py) and a
stick-figure sheet of the keys through the page camera.

usage: python solve_act.py [sheet.png]
"""
import sys, os, json, math
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import solve_lean2 as SL
import solve_idle as SI
import act_rig as A
from act_rig import W, u2, r2, U, RF, UP, unit, hunit
from rigfk import pose, joints_posed, deform

# ---------------------------------------------------------------- floor plan
TH_W = -55.0                                   # the walk out: screen left, toward the viewer
PAPER_SIZE = (0.71, 0.55)                      # long side, short side (a letter sheet, his scale)


def lean_base():
    start = json.load(open(os.path.join(HERE, 'lean_start.json')))
    rot0 = {k: tuple(v) for k, v in start['rot'].items()}
    rot0['hips'] = (rot0['hips'][0], 25.0, rot0['hips'][2]); rot0['forearm.L'] = (86.0, 0, 0)
    x0 = SL.pack(rot0, {k: tuple(v) for k, v in start['loc'].items()})
    rot, loc = SL.unpack(SL.solve(SI.P_BASE, x0).x)
    rot = A.canonical(rot)
    # Nudged just clear of itself (act_rig.body_clear), staying as close to the
    # signed-off lean as it can: the hanging arm swings a little off the
    # side it pressed into, the crossed foot's heel off the other's toe.
    base = A.pack(rot, loc)
    P = pose(rot, loc)
    j = joints_posed(P)
    fw = A.feet_world(P)
    k = dict(feet=dict(L=('pin', fw['L'][0], fw['L'][1]), R=('pin', fw['R'][0], fw['R'][1], 2.0)),
             hands=dict(L=('card',)), lean=18.0, walk=False, wbase=0.6)
    lo, hi = A.bounds()
    res = least_squares(A.residuals, np.clip(base, lo + 1e-6, hi - 1e-6), method='trf', bounds=(lo, hi),
                        args=(k, dict(base=base, prev=base, arm0=(j['elbow.L'], j['wrist.L']))),
                        x_scale=A.xscale(), max_nfev=4000, diff_step=1e-3)
    return A.unpack(res.x)


BASE_ROT, BASE_LOC = lean_base()
BASE = A.pack(BASE_ROT, BASE_LOC)
_P = pose(BASE_ROT, BASE_LOC)
_j = joints_posed(_P)
_fw = A.feet_world(_P)
ARM0 = (_j['elbow.L'], _j['wrist.L'])
L0H, L0T = _fw['L']
R0H, R0T = _fw['R']
A_L0 = RF(_j['ankle.L'])
TH_L0 = A.theta(L0T - L0H)
A_R0 = RF(_j['ankle.R'])
PELVIS0 = _j['pelvis']
H_PELVIS0 = PELVIS0[2] - A.ZS


def tip_of(a, th):
    return np.asarray(a, float) + (A.FOOT_LEN - A.HEEL_BACK) * u2(th)


A_R1 = A_L0 + 0.45 * r2(TH_W) + 0.45 * u2(TH_W)          # step 1: the uncrossing right foot
A_L2 = A_R1 - 0.45 * r2(TH_W) + 0.55 * u2(TH_W)          # step 2: short, into the squat
GRIP = A_L2 + 0.20 * u2(TH_W) + 0.80 * r2(TH_W)          # where his right hand takes the paper's edge: down outside the right knee
PAPER_C = GRIP + np.array([-0.5 * PAPER_SIZE[0], 0.0])   # the sheet lies long side along the screen
A_L4 = A_L2 + np.array([-0.05, -0.15])                   # the throw's small stride toward the viewer
R1_TIP = tip_of(A_R1, TH_W)
R_REC = R1_TIP - (A.FOOT_LEN - A.HEEL_BACK) * u2(-30.0)  # the right foot pivoted on its ball
A_LA = np.array([-0.15, 0.42])                           # walk back: the left foot swings round
A_RB = np.array([0.10, -0.25])
CARD_PT = W((1.90, 0.12), 2.8)                           # where the forearm goes on the card
PAPER_PT = W(GRIP + np.array([-0.2, 0.0]), 0.0)


def lean_feet():
    return dict(L=('pin', L0H, L0T), R=('pin', R0H, R0T))


# ------------------------------------------------------------------- faces
FACE_REST = dict(close=1.0, smile_L=0.65, smile_R=-0.5, cheek_L=0.3, squint_L=0.12)
FACE_CURIOUS = dict(FACE_REST, brow_up_L=0.35, brow_up_R=0.3)
FACE_SMALL = dict(close=1.0, smile_L=0.75, smile_R=0.6, cheek_L=0.55, cheek_R=0.45, squint_L=0.45, squint_R=0.4)
FACE_MEDIUM = dict(close=0.45, smile_L=0.8, smile_R=0.7, cheek_L=0.75, cheek_R=0.65, squint_L=0.6, squint_R=0.55)
FACE_GRIN = dict(close=0.0, smile_L=0.85, smile_R=0.8, cheek_L=1.0, cheek_R=0.95, squint_L=0.8, squint_R=0.75)
# The throw's effort (research_notes/Throw effort face): no smile while he
# loads (a smile reads as no effort), the brows down and in, the lids
# narrowed with the eyes locked on you; at the release the mouth pops open on
# the exhale with the corners pulled back, not up (tight eyes with an open
# mouth read as effort, wide eyes as joy); the grin comes back only after.
# A little asymmetry (L/R) for appeal.
FACE_SET = dict(close=1.0, smile_L=-0.25, smile_R=-0.35, cheek_L=0.35, cheek_R=0.30,
                squint_L=0.85, squint_R=0.90, brow_in=1.3, lid=0.18)
FACE_LOAD = dict(close=1.0, smile_L=-0.35, smile_R=-0.45, cheek_L=0.45, cheek_R=0.40,
                 squint_L=1.0, squint_R=1.0, brow_in=1.6, lid=0.22)
FACE_HUP = dict(close=0.0, jaw=1.1, smile_L=0.0, smile_R=-0.10, cheek_L=0.70, cheek_R=0.65,
                squint_L=1.0, squint_R=1.0, brow_in=1.6, lid=0.22)
FACE_EXHALE = dict(close=0.50, jaw=0.45, smile_L=-0.40, smile_R=-0.50, cheek_L=0.45, cheek_R=0.40,
                   squint_L=0.70, squint_R=0.70, brow_in=0.9, lid=0.16)

# -------------------------------------------------------------------- keys
# feet: ('pin', heel, tip) | ('plant', ankle rf, th) | ('heel', ankle rf, th, toe-up deg)
#       | ('ball', tip rf, th, heel height) | ('air', ankle rf, th, ankle height, toe-up deg)
# paper: 'floor' | ('held', how) | ('fly', s)
KEYS = [
    dict(name='lean', f=0, exact=True, look=None, paper='floor', tw=90, face=FACE_REST),
    dict(name='notice', f=5, feet=lean_feet(), hands=dict(L=('card',)), look=PAPER_PT, wlook=2.0,
         wbase=0.15, walk=False, lean=18.0, paper='floor', tw=90, face=FACE_CURIOUS, gaze=PAPER_PT, blink=1),
    dict(name='load', f=11, feet=lean_feet(), hands=dict(L=('card',)), look=PAPER_PT, wlook=2.0,
         wbase=0.12, walk=False, lean=19.5, pelvis=dict(rf=RF(PELVIS0) + np.array([0.04, 0.0]), h=H_PELVIS0 - 0.03),
         paper='floor', tw=90, face=FACE_CURIOUS, gaze=PAPER_PT),
    dict(name='push', f=15, feet=dict(L=('pin', L0H, L0T), R=('ball', RF(R0T), A.theta(R0T - R0H), 0.17)),
         hands=dict(L=('card',)), look=PAPER_PT, wbase=0.04, walk=False, lean=13.0,
         pelvis=dict(rf=RF(PELVIS0) + np.array([-0.12, 0.01]), h=H_PELVIS0 + 0.01),
         paper='floor', tw=90, face=FACE_REST, gaze=PAPER_PT),
    dict(name='unhook', f=20, feet=dict(L=('pin', L0H, L0T), R=('air', 0.5 * (A_R0 + A_R1) + np.array([0.0, -0.15]), -30.0, 0.42, -12)),
         hands=dict(L=('rel', (0.05, 0.22, 0.95), 3.0)),
         look=PAPER_PT, pitchk=0.42, pelvis=dict(th=-15.0), chest=-25.0, torso=(3.0, -30.0, 0.0), w=1.0,
         paper='floor', tw=40, face=FACE_REST, gaze=PAPER_PT),
    dict(name='step 1', f=25, feet=dict(L=('ball', RF(L0T), TH_L0, 0.10), R=('heel', A_R1, TH_W, 18)),
         hands=dict(L=('rel', (0.28, 0.10, 1.0)), R=('rel', (-0.22, 0.10, 1.0))),
         look=PAPER_PT, pitchk=0.42, pelvis=dict(th=-45.0, h=H_PELVIS0 - 0.04), chest=-55.0, torso=(5.0, TH_W, 0.0), w=0.55,
         paper='floor', tw=10, face=FACE_REST, gaze=PAPER_PT),
    dict(name='down', f=29, feet=dict(L=('ball', RF(L0T), -10.0, 0.22), R=('plant', A_R1, TH_W)),
         hands=dict(L=('rel', (0.15, 0.10, 1.0)), R=('rel', (-0.10, 0.10, 1.0))),
         look=PAPER_PT, pitchk=0.42, pelvis=dict(th=-50.0, h=H_PELVIS0 - 0.09), chest=-55.0, torso=(8.0, TH_W, 0.0), w=0.15,
         paper='floor', tw=0, face=FACE_REST, gaze=PAPER_PT),
    dict(name='passing', f=33, feet=dict(L=('air', A_R1 - 0.45 * r2(TH_W) + 0.08 * u2(TH_W), -50.0, 0.40, -5), R=('plant', A_R1, TH_W)),
         hands=dict(L=('rel', (-0.10, 0.12, 1.0)), R=('rel', (0.18, 0.12, 0.95))),
         look=PAPER_PT, pitchk=0.42, pelvis=dict(th=-55.0, h=H_PELVIS0 - 0.03), chest=-55.0, torso=(11.0, TH_W, 0.0), w=0.0,
         paper='floor', tw=0, face=FACE_REST, gaze=PAPER_PT),
    dict(name='step 2', f=37, feet=dict(L=('heel', A_L2, -45.0, 15), R=('ball', R1_TIP, TH_W, 0.14)),
         hands=dict(L=('rel', (-0.15, 0.15, 1.0)), R=('rel', (0.40, 0.05, 0.85))),
         look=PAPER_PT, pitchk=0.42, pelvis=dict(th=-55.0, h=H_PELVIS0 - 0.14), chest=-55.0, torso=(18.0, TH_W, 0.0), w=0.4,
         paper='floor', tw=0, face=FACE_REST, gaze=PAPER_PT),
    dict(name='crouch', f=45, feet=dict(L=('plant', A_L2, -45.0), R=('ball', R1_TIP, TH_W, 0.30)),
         hands=dict(L=('onknee', 'L'), R=('grip', W(GRIP, 0.13), 8.0)),
         look=PAPER_PT, pelvis=dict(th=-55.0, h=0.52, wh=3.0), chest=-55.0, torso=(12.0, TH_W, 10.0), pitchk=0.38, w=0.55,
         paper='floor', tw=0, hand_R='open', face=FACE_REST, gaze=PAPER_PT),
    dict(name='grab', f=50, feet=dict(L=('plant', A_L2, -45.0), R=('ball', R1_TIP, TH_W, 0.30)),
         hands=dict(L=('onknee', 'L'), R=('grip', W(GRIP, 0.03), 10.0)),
         look=PAPER_PT, pelvis=dict(th=-55.0, h=0.48, wh=3.0), chest=-55.0, torso=(13.0, TH_W, 10.0), pitchk=0.38, w=0.55,
         paper='floor', tw=0, hand_R='fist', face=FACE_REST, gaze=PAPER_PT),
    dict(name='lift', f=53, feet=dict(L=('plant', A_L2, -45.0), R=('ball', R1_TIP, TH_W, 0.30)),
         hands=dict(L=('onknee', 'L'), R=('grip', W(GRIP, 0.10), 10.0)), pelvis_dh=-0.03,
         look=PAPER_PT, pelvis=dict(th=-55.0), chest=-55.0, torso=(13.0, TH_W, 10.0), pitchk=0.38, w=0.55,
         paper=('held', 'lift'), tw=0, hand_R='fist', face=FACE_REST, gaze=PAPER_PT),
    dict(name='read', f=63, feet=dict(L=('plant', A_L2, -45.0), R=('plant', A_R1, TH_W)),
         hands=dict(L=('rel', (0.05, 0.12, 1.02)), R=('rel', (0.90, -0.10, 0.15), 4.0)),
         look='handR', pitchk=0.5, pelvis=dict(th=-50.0, h=H_PELVIS0 - 0.05), chest=-40.0, torso=(4.0, -45.0, 0.0), w=0.5,
         paper=('held', 'read'), tw=0, hand_R='fist', face=FACE_CURIOUS, gaze='paper'),
    dict(name='show you', f=69, feet=dict(L=('plant', A_L2, -45.0), R=('plant', A_R1, TH_W)),
         hands=dict(L=('rel', (0.05, 0.12, 1.02)), R=('rel', (0.35, 0.32, -0.45), 4.0)),
         look='cam', pelvis=dict(th=-45.0, h=H_PELVIS0 - 0.04), chest=-30.0, torso=(2.0, -35.0, 0.0), w=0.5,
         paper=('held', 'show'), tw=0, hand_R='fist', face=FACE_SMALL, gaze=None, blink=1),
    dict(name='wind up', f=77, feet=dict(L=('ball', tip_of(A_L2, -45.0), -45.0, 0.07), R=('plant', A_R1, TH_W)),
         hands=dict(L=('rel', (0.45, 0.35, 0.05), 3.0), R=('rel', (-0.30, 0.62, -0.45), 4.0)),
         look='cam', nod=6.0, pelvis=dict(th=-50.0, h=H_PELVIS0 - 0.08), chest=-45.0, torso=(-6.0, -50.0, -6.0), w=0.2,
         paper=('held', 'back'), tw=0, hand_R='fist', face=FACE_SET, gaze=None),
    dict(name='stride', f=81, feet=dict(L=('heel', A_L4, -25.0, 10), R=('ball', R1_TIP, TH_W, 0.03)),
         hands=dict(L=('rel', (0.40, 0.40, 0.25), 3.0), R=('rel', (-0.35, 0.60, -0.45), 4.0)),
         look='cam', nod=7.0, pelvis=dict(th=-30.0, h=H_PELVIS0 - 0.12), chest=-40.0, torso=(2.0, -30.0, 0.0), w=0.45,
         paper=('held', 'back'), tw=0, hand_R='fist', face=FACE_LOAD, gaze=None),
    dict(name='release', f=84, feet=dict(L=('plant', A_L4, -25.0), R=('ball', R1_TIP, -40.0, 0.12)),
         hands=dict(L=('rel', (0.12, 0.12, 0.80), 3.0), R=('rel', (0.55, 0.05, -0.40), 4.0)),
         look='cam', nod=9.0, pelvis=dict(th=-15.0, h=H_PELVIS0 - 0.10), chest=0.0, torso=(14.0, -10.0, 0.0), w=0.8,
         paper=('fly', 0.0), tw=0, hand_R='open', face=FACE_HUP, gaze=None),
    dict(name='paper flies', f=87, same=True, paper=('fly', 0.4)),
    dict(name='follow through', f=90, feet=dict(L=('plant', A_L4, -25.0), R=('ball', R1_TIP, -30.0, 0.26)),
         hands=dict(L=('rel', (-0.10, 0.25, 0.85), 2.0), R=('rel', (0.45, -0.70, 0.95), 4.0)),
         look='cam', nod=5.0, pelvis=dict(th=5.0, h=H_PELVIS0 - 0.12), chest=25.0, torso=(24.0, 0.0, 0.0), w=0.95,
         paper=('fly', 0.75), tw=0, hand_R='open', face=FACE_EXHALE, gaze=None),
    dict(name='hand-off', f=93, same=True, paper=('fly', 1.0)),
    dict(name='recover', f=99, feet=dict(L=('plant', A_L4, -25.0), R=('plant', R_REC, -30.0)),
         hands=dict(L=('rel', (0.05, 0.12, 1.04)), R=('rel', (0.05, 0.12, 1.04))),
         look='cam', pelvis=dict(th=-15.0, h=H_PELVIS0 - 0.02), chest=-10.0, torso=(3.0, -15.0, 0.0), w=0.55,
         paper=None, tw=0, hand_R='fist', face=FACE_MEDIUM, gaze=None),
    dict(name='look back', f=105, feet=dict(L=('ball', tip_of(A_L4, -25.0), -25.0, 0.04), R=('plant', R_REC, -30.0)),
         hands=dict(L=('rel', (0.05, 0.12, 1.04)), R=('rel', (0.05, 0.12, 1.04))),
         look=CARD_PT, pelvis=dict(th=15.0, h=H_PELVIS0 - 0.03), chest=40.0, torso=(2.0, 40.0, 0.0), w=0.25,
         paper=None, tw=0, face=FACE_SMALL, gaze=CARD_PT, blink=1),
    dict(name='step back', f=115, feet=dict(L=('heel', A_LA, 100.0, 14), R=('ball', tip_of(R_REC, -30.0), 40.0, 0.12)),
         hands=dict(L=('rel', (-0.20, 0.10, 1.0)), R=('rel', (0.25, 0.10, 1.0))),
         look=CARD_PT, pelvis=dict(th=85.0, h=H_PELVIS0 - 0.04), chest=75.0, torso=(5.0, 85.0, 0.0), w=0.6,
         paper=None, tw=0, face=FACE_SMALL, gaze=CARD_PT),
    dict(name='step', f=125, feet=dict(L=('ball', tip_of(A_LA, 100.0), 100.0, 0.12), R=('heel', A_RB, 80.0, 14)),
         hands=dict(L=('rel', (0.25, 0.10, 1.0)), R=('rel', (-0.20, 0.10, 1.0))),
         look=CARD_PT, pelvis=dict(th=80.0, h=H_PELVIS0 - 0.04), chest=70.0, torso=(5.0, 80.0, 0.0), w=0.45,
         paper=None, tw=0, face=FACE_SMALL, gaze=CARD_PT),
    dict(name='arrive', f=134, feet=dict(L=('pin', L0H, L0T), R=('ball', tip_of(A_RB, 80.0), 60.0, 0.14)),
         hands=dict(L=('wrist', ARM0[1] - 0.25 * A.R + np.array([0, 0, -0.25]), 3.0), R=('rel', (0.0, 0.12, 1.02))),
         look=CARD_PT, pelvis=dict(th=45.0, h=H_PELVIS0 - 0.02), chest=30.0, torso=(3.0, 60.0, 0.0), w=0.8,
         paper=None, tw=45, face=FACE_SMALL, gaze=CARD_PT),
    dict(name='forearm on', f=140, feet=dict(L=('pin', L0H, L0T), R=('ball', tip_of(A_RB, 80.0), 50.0, 0.14)),
         hands=dict(L=('card',)), look=None, wbase=0.02, walk=False, lean=10.0,
         paper=None, tw=90, face=FACE_SMALL, gaze=None),
    dict(name='cross', f=148, feet=dict(L=('pin', L0H, L0T), R=('air', A_R0 + np.array([-0.05, -0.05]), A.theta(R0T - R0H), 0.45, -15)),
         hands=dict(L=('card',)), look=None, wbase=0.05, walk=False, lean=14.0,
         paper=None, tw=90, face=FACE_SMALL, gaze=None),
    dict(name='toe down', f=154, feet=dict(L=('pin', L0H, L0T), R=('ball', RF(R0T), A.theta(R0T - R0H), 0.16)),
         hands=dict(L=('card',)), look=None, wbase=0.08, walk=False, lean=17.0,
         paper=None, tw=90, face=FACE_REST, gaze=None),
    dict(name='sink in', f=162, feet=lean_feet(), hands=dict(L=('card',)), look=None, wbase=0.10, walk=False, lean=19.5,
         pelvis=dict(rf=RF(PELVIS0) + np.array([0.03, 0.0]), h=H_PELVIS0 - 0.02),
         paper=None, tw=90, face=FACE_REST, gaze=None),
    dict(name='settled', f=172, exact=True, look=None, paper=None, tw=90, face=FACE_REST),
]


def _seed():
    """Frames of an earlier solve (ACT_SEED=path to a contact_act.json) to
    try as a second start for each key: a changed rule (a new collision test)
    can leave the warm-started chain in a worse valley than the last good one."""
    import os
    p = os.environ.get('ACT_SEED')
    if not p or not os.path.exists(p):
        return []
    return json.load(open(p, encoding='utf-8'))['frames']


SEED = _seed()


def solve_keys(verbose=True):
    lo, hi = A.bounds()
    ctx = dict(base=BASE, arm0=ARM0, prev=BASE.copy())
    out = []
    x = BASE.copy()
    for k in KEYS:
        if k.get('exact'):
            x = BASE.copy()
        elif k.get('same'):
            pass
        else:
            k.setdefault('look', None)
            if k['look'] is None:
                k.pop('look')
            if 'pelvis_dh' in k:
                k['pelvis'] = dict(k.get('pelvis', {}), h=ctx['pelvis_h'] + k['pelvis_dh'])
            ctx['prev'] = x.copy()
            starts = [A.untwist(x)]
            if k['f'] < len(SEED):         # a good earlier solution of this frame: keep whichever ends lower
                fr = SEED[k['f']]
                starts.append(A.untwist(A.pack({b: tuple(v) for b, v in fr['rot'].items()}, {b: tuple(v) for b, v in fr['loc'].items()})))
            res = min((least_squares(A.residuals, np.clip(x0, lo + 1e-6, hi - 1e-6), args=(k, ctx), method='trf',
                                     bounds=(lo, hi), x_scale=A.xscale(), max_nfev=4000, diff_step=1e-3) for x0 in starts),
                      key=lambda rr: rr.cost)
            x = res.x
            if verbose:
                names = [f'{bb}.{c}' for bb, axes in A.VARS for c in axes]
                hit = [names[i] for i in range(len(x)) if min(x[i] - lo[i], hi[i] - x[i]) < 0.5]
                print(f"{k['name']:15s} f{k['f']:3d} cost {res.cost:8.4f} at-limit {hit}", flush=True)
        rot, loc = A.unpack(x)
        P = pose(rot, loc); j = joints_posed(P)
        ctx['pelvis_h'] = j['pelvis'][2] - A.ZS
        out.append(dict(key=k, x=x.copy(), rot=rot, loc=loc, j=j, P=P))
    return out


# ------------------------------------------------------------------ paper
def paper_state(k, j, rot, release=None):
    """(centre, long axis, short axis) of the sheet in the world."""
    p = k.get('paper')
    if p is None:
        return None
    if p == 'floor':
        c = W(PAPER_C, 0.004)
        return c, A.R.copy(), A.F.copy()
    kind, how = p
    if kind == 'held':
        g = A.grip(j, 'R')
        cf = hunit(j['shoulder.L'] - j['shoulder.R'])
        if how == 'lift':                         # picked up by one edge, the far edge still on the floor
            far = W(PAPER_C - np.array([0.5 * PAPER_SIZE[0], 0.0]), 0.0)
            x = unit(far - g)
            n = unit(UP - (UP @ x) * x)
        elif how == 'read':                       # held up in front of his face, facing him
            x = unit(cf - 0.3 * UP)
            n = unit(A.head_c(j) - g); n = unit(n - (n @ x) * x)
        elif how == 'show':                       # held up by its bottom edge, turned to face you
            x = unit(UP + 0.25 * cf)
            n = unit(A.CAM - g); n = unit(n - (n @ x) * x)
        else:                                     # 'back': cocked behind his head
            x = unit(UP + 0.4 * cf)
            n = unit(A.CAM - g); n = unit(n - (n @ x) * x)
        c = g + 0.5 * PAPER_SIZE[0] * x
        return c, x, np.cross(n, x)
    if kind == 'fly':                              # straight at you, turning to face you
        s = how
        q0 = release
        end = A.CAM + 3.6 * unit(q0 - A.CAM)
        c = q0 + s * (end - q0) + 0.35 * 4 * s * (1 - s) * UP
        n = unit(A.CAM - c)
        spin = math.radians(70.0 * (1 - s))
        x0 = unit(np.cross(UP, n))
        y0 = np.cross(n, x0)
        x = math.cos(spin) * x0 + math.sin(spin) * y0
        return c, x, np.cross(n, x)


def with_twist_L(rot, tw):
    if not tw:
        return dict(rot)
    rot = dict(rot)
    b = rot['forearm.L'][0]
    m = Rot.from_euler('x', b, degrees=True) * Rot.from_euler('y', tw / 2, degrees=True)
    rot['forearm.L'] = tuple(float(v) for v in m.as_euler('xyz', degrees=True))
    hx, _, hz = rot.get('hand.L', (0, 0, 0))
    rot['hand.L'] = (hx, tw / 2, hz)
    return rot


def toes(k, P):
    """The toe bones: bent back flat on the floor on a 'ball' contact (the
    shoe's toe break), straight otherwise."""
    out = {}
    for s in 'LR':
        spec = k.get('feet', {}).get(s)
        out[f'toe.{s}'] = (A.toe_bend(P, s) if spec and spec[0] == 'ball' else 0.0, 0.0, 0.0)
    return out


def export(out, path):
    frames = []
    release = None
    for o in out:
        k = o['key']
        p = k.get('paper')
        if isinstance(p, tuple) and p[0] == 'fly' and release is None:
            release = A.grip(o['j'], 'R')
        ps = paper_state(k, o['j'], o['rot'], release)
        o['paper'] = ps
        gz = k.get('gaze')
        if isinstance(gz, str) and gz == 'paper':
            gz = ps[0]
        rot = with_twist_L(o['rot'], k.get('tw', 0))
        rot.update(toes(k, o['P']))
        frames.append(dict(
            name=k['name'], frame=k['f'],
            rot={b: [round(float(a), 3) for a in v] for b, v in rot.items()},
            loc={b: [round(float(a), 5) for a in v] for b, v in o['loc'].items()},
            hand_R=k.get('hand_R', 'fist'), blink=k.get('blink', 0), face=k.get('face', FACE_REST),
            head_c=[round(float(a), 4) for a in A.head_c(o['j'])],
            gaze_at=None if gz is None else [round(float(a), 4) for a in gz],
            paper=None if ps is None else dict(c=[round(float(a), 4) for a in ps[0]], x=[round(float(a), 4) for a in ps[1]],
                                               y=[round(float(a), 4) for a in ps[2]], size=list(PAPER_SIZE))))
    # keys that only move the paper reuse the body of the key before
    for i, fr in enumerate(frames):
        if KEYS[i].get('same'):
            src = frames[i - 1]
            for kk in ('rot', 'loc', 'hand_R', 'face', 'gaze_at', 'head_c'):
                fr[kk] = src[kk]
    json.dump(dict(fps=24, keys=frames, floor=dict(paper_c=list(map(float, PAPER_C)), grip=list(map(float, GRIP))),
                   note='Contact act blocking keys (anim/solve_act.py)'), open(path, 'w'), indent=0)
    return frames


def report(out):
    for o in out:
        k, j, P = o['key'], o['j'], o['P']
        fw = A.feet_world(P)
        c = RF(A.com(j))
        mids = {s: RF(0.5 * (fw[s][0] + fw[s][1])) for s in 'LR'}
        line = f"{k['name']:15s} pelvis h {j['pelvis'][2] - A.ZS:5.2f}  heels z {fw['L'][0][2] - A.ZS:+.3f} {fw['R'][0][2] - A.ZS:+.3f}"
        line += f"  tips z {fw['L'][1][2] - A.ZS:+.3f} {fw['R'][1][2] - A.ZS:+.3f}"
        if 'w' in k:
            sup = k['w'] * mids['L'] + (1 - k['w']) * mids['R']
            line += f"  com off {np.linalg.norm(c - sup):.3f}"
        if k.get('hands', {}).get('R', ('',))[0] == 'grip':
            line += f"  grip err {np.linalg.norm(A.grip(j, 'R') - k['hands']['R'][1]):.3f}"
        print(line)


def sheet(out, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    n = len(out)
    cols = 6
    rows = (n + cols - 1) // cols
    fig, axs = plt.subplots(rows, cols, figsize=(cols * 3.4, rows * 3.9))
    Wd, Hd = 1000, 960
    lens, sh = 100.0 * Hd / Wd, (0.18, 0.0)      # the portrait page view's scale, widened to the left
    bones = [('pelvis', 'neck0'), ('neck0', 'head_top'), ('hip.L', 'knee.L'), ('knee.L', 'ankle.L'), ('ankle.L', 'toe.L'),
             ('hip.R', 'knee.R'), ('knee.R', 'ankle.R'), ('ankle.R', 'toe.R'), ('hip.L', 'hip.R'),
             ('shoulder.L', 'shoulder.R'), ('shoulder.L', 'elbow.L'), ('elbow.L', 'wrist.L'), ('wrist.L', 'hand_end.L'),
             ('shoulder.R', 'elbow.R'), ('elbow.R', 'wrist.R'), ('wrist.R', 'hand_end.R'), ('neck0', 'shoulder.L'), ('neck0', 'shoulder.R')]
    card = [W((2.04, 0.17), 0.0), W((2.04, 0.17), 5.6)]
    for i, ax in enumerate(axs.flat):
        ax.set_xlim(40, Wd); ax.set_ylim(Hd - 40, 60); ax.set_aspect('equal'); ax.axis('off')
        if i >= n:
            continue
        o = out[i]
        j = o['j']
        pr = lambda p: A.project(p, Wd, Hd, lens=lens, shift=sh)[0]
        cp = np.array([pr(card[0]), pr(card[1])])
        ax.fill([cp[0, 0], 2000, 2000, cp[1, 0]], [cp[0, 1], cp[0, 1], cp[1, 1], cp[1, 1]], color='#ddd8ee')
        fl = pr(W((-3, 0), 0)), pr(W((3, 0), 0))
        ax.plot([fl[0][0], fl[1][0]], [fl[0][1], fl[1][1]], color='#ccc', lw=0.6)
        for s, col in (('L', '#c33'), ('R', '#36c')):
            pts = [pr(p) for p in A.feet_world(o['P'])[s]]
            ax.plot([pts[0][0], pts[1][0]], [pts[0][1], pts[1][1]], color=col, lw=3)
        for a0, a1 in bones:
            p0, p1 = pr(j[a0]), pr(j[a1])
            col = '#c33' if a0.endswith('.L') or a1.endswith('.L') else ('#36c' if a0.endswith('.R') or a1.endswith('.R') else '#333')
            ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=col, lw=2)
        hc = pr(A.head_c(j))
        ax.add_patch(plt.Circle(hc, lens / 36 * Wd / A.CAM_D * 0.9, fill=False, color='#333'))
        hd = unit(A.axis(o['P'], 'head', (0, -1.0, 0)))
        tip = pr(A.head_c(j) + 0.9 * hd)
        ax.plot([hc[0], tip[0]], [hc[1], tip[1]], color='#e80', lw=1.5)
        ps = o.get('paper')
        if ps is not None:
            c, x, y = ps
            q = [c + sx * 0.5 * PAPER_SIZE[0] * x + sy * 0.5 * PAPER_SIZE[1] * y for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            qq = np.array([pr(p) for p in q])
            ax.fill(qq[:, 0], qq[:, 1], color='#fff', ec='#888', lw=1, zorder=5)
        com = pr(A.com(j))
        ax.plot([com[0]], [com[1]], 'k+', ms=8)
        ax.set_title(f"{o['key']['name']}  f{o['key']['f']}", fontsize=9)
    plt.tight_layout()
    plt.savefig(path, dpi=64)
    print('sheet', path)


if __name__ == '__main__':
    out = solve_keys()
    report(out)
    frames = export(out, os.path.join(HERE, 'contact_act_keys.json'))
    if len(sys.argv) > 1:
        sheet(out, sys.argv[1])
