"""The Work lean (plan "Character in every section", 2026-12-15): he stands
behind the brick building at the back right of the Retail diorama and leans
his forearms on its roof, facing the page, the way a kid leans on a model
railway's table: elbows on the roof's back corners, the forearms angled in so
the hands cross near its front edge, the torso tipped a little over them, the
shoulders up a touch (the weight is on the elbows).

The roof and the camera come from clips.py (WORK_*), so the pose, the store
and the page camera stay one world. Solved with the act's full-body solver
(act_rig: every bone within joint limits, body against body), plus the
contacts here: the elbows and wrists on the roof, the feet planted behind
the building, nothing of him through the building's back. Then work_arms.py
lays the arms down on their real surfaces: the right hand flat on the roof,
the left over its wrist (joints alone left the fingers 12 cm inside the roof).

usage: python solve_work_lean.py [out.json]
Writes several candidates (`poses`), each a different look, for the clay
gate (clips.py work_lean renders each from the page camera and round about).
"""
import sys, os, json, math
import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import act_rig as A  # noqa: E402  (puts the hero folder on the path)
from rigfk import pose, joints_posed  # noqa: E402
import clips as CL  # noqa: E402

ZS = A.ZS
ROOF_Z = CL.WORK_ROOF_Z
BACK_Y = CL.WORK_ROOF_BACK_Y
X0, X1 = (CL.work_pt((x, 0, 0))[0] for x in CL.WORK_ROOF3['x'])
FRONT_Y = CL.work_pt((0, 0, CL.WORK_ROOF3['z'][1]))[1]

# The sleeve under the joint where it rests (act_rig's arm samples: ~0.24
# round the elbow, ~0.17 at the cuff), so the bone sits that far over the roof.
ELBOW_UP, WRIST_UP = 0.22, 0.15
ELBOW = {'L': np.array([0.46, -0.42, ROOF_Z + ELBOW_UP]), 'R': np.array([-0.46, -0.42, ROOF_Z + ELBOW_UP])}
WRIST = {'L': np.array([0.11, -0.88, ROOF_Z + WRIST_UP]), 'R': np.array([-0.11, -0.88, ROOF_Z + WRIST_UP])}
# feet planted behind the building (its back is at BACK_Y; the plinth's at
# -0.24), a little apart and turned out, toes clear of it
FEET = {'L': (np.array([0.40, 0.55, ZS + 0.008]), np.array([0.50, -0.02, ZS + 0.005])),
        'R': (np.array([-0.40, 0.55, ZS + 0.008]), np.array([-0.50, -0.02, ZS + 0.005]))}

CAM = np.array(CL.WORK_CAM[0]) + CL.WORK_CAM[1] * np.array([
    math.sin(math.radians(CL.WORK_CAM[2])) * math.cos(math.radians(CL.WORK_CAM[3])),
    -math.cos(math.radians(CL.WORK_CAM[2])) * math.cos(math.radians(CL.WORK_CAM[3])),
    math.sin(math.radians(CL.WORK_CAM[3]))])
ENTRANCE = np.array(CL.work_pt((2.85, 0.4, -0.1)))      # the footfall line, a hand over the floor
FLOOR_MID = np.array(CL.work_pt((0.8, 0.4, 0.6)))       # the shop floor in front of him

# The camera is high (36 degrees) and off his left (azimuth +30): a head that
# turns and tips down to the store shows the camera its hair (clay gate 1,
# 2026-12-15). So the head stays near upright and turned toward the page, and
# the eyes do the looking down (gaze_at): the head looks along an azimuth and
# takes part of a pitch, the eyes go to the point in the store.
HEAD_C = np.array([-0.05, -0.25, -0.35])


def ahead(az, pitch):
    a, p = math.radians(az), math.radians(pitch)
    return HEAD_C + 3.0 * np.array([math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)])


# (name, head look point, head's share of the pitch, eye target)
LOOKS = [
    ('watch', ahead(6.0, -30.0), 0.35, FLOOR_MID),
    ('watch_door', ahead(-8.0, -30.0), 0.35, ENTRANCE),
    ('you', CAM, 0.55, CAM),
]


# The eyes in the head (eye_aim.py): degrees toward his left and up, how far the
# lids ride down with them, and the chin raised off the solved pose. Picked
# from eight lit tests (2026-12-16): they read as on the shop floor and on the
# door from the page, where eyes on the real points showed only their whites.
EYES = {'watch': (-18.0, -6.0, 0.20, 8.0), 'watch_door': (-10.0, -8.0, 0.25, 8.0)}


def th_world(az):
    """act_rig's facing angle for a world azimuth (0 = -Y, + toward +X):
    its frame is the Contact page camera's (azimuth -20)."""
    return az - A.SL.AZ


def extra(v, k):
    rot, loc = A.unpack(v)
    P = pose(rot, loc)
    j = joints_posed(P)
    r = []
    for s in 'LR':
        r += list(12.0 * (j[f'elbow.{s}'] - ELBOW[s]))
        r += list(10.0 * (j[f'wrist.{s}'] - WRIST[s]))
    # nothing of him through the building: below the roof he stays behind its back
    for nm, rad in (('pelvis', 0.42), ('knee.L', 0.22), ('knee.R', 0.22), ('hip.L', 0.30), ('hip.R', 0.30)):
        r += [10.0 * max(0.0, (BACK_Y + rad) - j[nm][1])]
    mid = 0.5 * (j['pelvis'] + j['neck0'])
    if mid[2] < ROOF_Z:
        r += [10.0 * max(0.0, (BACK_Y + 0.42) - mid[1])]
    else:
        r += [0.0]
    return r


def residuals(v, k, ctx):
    return np.concatenate([A.residuals(v, k, ctx), extra(v, k)])


def key(look, pitchk, nod):
    return dict(
        name='work_lean',
        feet={s: ('pin', FEET[s][0], FEET[s][1], 20.0) for s in 'LR'},
        hands={},
        torso=(16.0, th_world(0.0), 0.0), wtorso=2.0,
        pelvis=dict(th=th_world(0.0)),
        chest=th_world(4.0),
        look=look, pitchk=pitchk, nod=nod, wlook=3.0,
        walk=False,
    )


def solve(k, x0):
    lo, hi = A.bounds()
    ctx = dict(base=x0.copy(), prev=x0.copy(), arm0=None)
    return least_squares(residuals, np.clip(x0, lo + 1e-6, hi - 1e-6), args=(k, ctx), method='trf',
                         bounds=(lo, hi), x_scale=A.xscale(), max_nfev=6000, diff_step=1e-3)


def report(rot, loc):
    P = pose(rot, loc)
    j = joints_posed(P)
    f = lambda v: '(' + ', '.join(f'{x:+.2f}' for x in v) + ')'
    for nm in ('elbow.L', 'elbow.R', 'wrist.L', 'wrist.R', 'shoulder.L', 'shoulder.R', 'pelvis', 'neck0', 'head_top'):
        print(f'    {nm:11s} {f(j[nm])}')
    hd = A.unit(A.axis(P, 'head', (0, -1.0, 0)))
    print(f'    head faces az {math.degrees(math.atan2(hd[0], -hd[1])):+.1f}, pitch {math.degrees(math.asin(hd[2])):+.1f}')
    tv = A.unit(j['neck0'] - j['pelvis'])
    print(f'    torso forward {math.degrees(math.atan2(-tv[1], tv[2])):+.1f}')


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'work_lean.json')
    x = A.pack({'hips': (12.0, 0.0, 0.0), 'upper_arm.L': (60.0, 0.0, 0.0), 'upper_arm.R': (60.0, 0.0, 0.0),
                'forearm.L': (80.0, 0.0, 0.0), 'forearm.R': (80.0, 0.0, 0.0)}, {})
    poses = []
    names = [f'{bb}.{c}' for bb, axes in A.VARS for c in axes]
    lo, hi = A.bounds()
    for nm, look, pk, eye in LOOKS:
        res = solve(key([float(t) for t in look], pk, 0.0), x)
        x = res.x
        rot, loc = A.unpack(res.x)
        rot = A.canonical(rot)
        hit = [names[i] for i in range(len(x)) if min(x[i] - lo[i], hi[i] - x[i]) < 0.5]
        print(f'{nm}: cost {res.cost:.4f} at-limit {hit}')
        report(rot, loc)
        poses.append(dict(name=nm, rot={b: [round(c, 2) for c in e] for b, e in rot.items()},
                          loc={b: [round(c, 4) for c in e] for b, e in loc.items()},
                          gaze_at=[round(float(t), 4) for t in eye], hand_R='fist'))
    data = dict(roof=dict(z=ROOF_Z, back_y=BACK_Y, front_y=FRONT_Y, x=(X0, X1)), poses=poses)
    import work_arms  # the joints are placed; now the arms, skin to skin on the roof
    work_arms.refine(data)
    from eye_aim import gaze_point
    for q in data['poses']:
        if q['name'] in EYES:
            az, pitch, lid, lift = EYES[q['name']]
            h = q['rot']['head']
            q['rot']['head'] = [round(float(h[0]) - lift, 3), float(h[1]), float(h[2])]
            q['gaze_at'], q['blink'] = gaze_point(q['rot'], q['loc'], az, pitch), lid
    json.dump(data, open(out, 'w'), indent=1)
    print('wrote', out)
