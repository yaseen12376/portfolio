"""Numpy FK of the hero rig (rig.py bones, Blender pose maths, optional bone
locations), for posing the Contact lean without a render."""
import sys, types, math, os
import numpy as np
HERO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.modules.setdefault('bpy', types.ModuleType('bpy'))
mu = types.ModuleType('mathutils'); mu.Matrix = mu.Vector = object; sys.modules.setdefault('mathutils', mu)
sys.path.insert(0, HERO)
import rig as RG
import body as BD

def bone_mat(h, t, fwd):
    h, t = np.array(h, float), np.array(t, float)
    y = (t - h) / np.linalg.norm(t - h)
    ref = np.array(fwd if abs(y[2]) > 0.5 else (0, 0, 1.0), float)
    z = ref - y * (ref @ y); z /= np.linalg.norm(z)
    x = np.cross(y, z)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, h
    return M

def eul(x, y, z):
    x, y, z = map(math.radians, (x, y, z))
    Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    R = np.eye(4); R[:3, :3] = Rz @ Ry @ Rx
    return R

BONES, FWD = RG.bone_list()
REST = {n: bone_mat(h, t, FWD) for n, h, t, p in BONES}
PARENT = {n: p for n, h, t, p in BONES}
J = RG.joints()

def pose(rot, loc=None):
    """World matrices of every bone: rot {bone: (x,y,z) deg}, loc {bone: (x,y,z) bone-local}."""
    loc = loc or {}
    P = {}
    for n, h, t, p in BONES:
        T = np.eye(4); T[:3, 3] = loc.get(n, (0, 0, 0))
        L = T @ eul(*rot.get(n, (0, 0, 0)))
        P[n] = (P[p] @ np.linalg.inv(REST[p]) @ REST[n] @ L) if p else REST[n] @ L
    return P

def deform(P, bone, pts):
    """Rest-space points carried by a bone (rigid)."""
    pts = np.atleast_2d(np.asarray(pts, float))
    M = P[bone] @ np.linalg.inv(REST[bone])
    return (M[:3, :3] @ pts.T).T + M[:3, 3]

def mx(q, s):
    return (q[0] * s, q[1], q[2])

def joints_posed(P):
    out = {}
    for sd, s in (('L', 1.0), ('R', -1.0)):
        out[f'shoulder.{sd}'] = deform(P, f'upper_arm.{sd}', mx(J['shoulder'], s))[0]
        out[f'elbow.{sd}'] = deform(P, f'forearm.{sd}', mx(J['elbow'], s))[0]
        out[f'wrist.{sd}'] = deform(P, f'hand.{sd}', mx(J['wrist'], s))[0]
        out[f'hand_end.{sd}'] = deform(P, f'hand.{sd}', mx(J['hand_end'], s))[0]
        out[f'hip.{sd}'] = deform(P, f'thigh.{sd}', mx(J['hip'], s))[0]
        out[f'knee.{sd}'] = deform(P, f'shin.{sd}', mx(J['knee'], s))[0]
        out[f'ankle.{sd}'] = deform(P, f'foot.{sd}', mx(J['ankle'], s))[0]
        out[f'toe.{sd}'] = deform(P, f'foot.{sd}', mx(J['toe'], s))[0]
    out['neck0'] = deform(P, 'neck', J['neck0'])[0]
    out['head_top'] = deform(P, 'head', RG.HEAD_TOP)[0]
    out['pelvis'] = deform(P, 'hips', J['pelvis'])[0]
    return out

if __name__ == '__main__':
    f = lambda v: '(' + ', '.join(f'{x:+.3f}' for x in v) + ')'
    for k, v in J.items():
        print(f'{k:10s} {f(v)}')
    print('Z_SOLE', BD.Z_SOLE, 'Z_ANKLE', BD.Z_ANKLE, 'Z_CROTCH', BD.Z_CROTCH, 'Z_HEM', BD.Z_HEM, 'LEG_X', BD.LEG_X, 'LEG_R', BD.LEG_R)
    for n, h, t, p in BONES:
        R = REST[n]
        print(f'{n:14s} x{f(R[:3,0])} y{f(R[:3,1])} z{f(R[:3,2])}')
