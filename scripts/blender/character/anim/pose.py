"""One pose from its reasons: which foot carries him, what each hand touches, what he looks at.

  stand(rig, look, spec) -> dict(R, root, fingersL, fingersR, face, gaze, slide) for one frame, and prints how he balances.

Everything is in his own place on the floor: x to his left, y behind him (so -y is ahead), z up from the floor, turned by spec['yaw'] about his place.
spec:
  yaw                       where he faces (0: at us; + to the right of the picture)
  pelvis=(yaw, up, tilt), chest=(...), head=(...)   turns against `yaw`, as act.turn; hips=(x, y) where the pelvis is over the floor
  on='L'|'R'|'both'         the leg he stands on: the pelvis is as high as that leg allows (knee=0.99 nearly straight ... 0.7 deep); or high=... (pelvis over the floor)
  L=foot, R=foot            (x, y, yaw) flat; or dict(at=(x, y, z) the ball of the foot, yaw, pitch heel up, knee=(way the knee points))
  handL, handR              dict(at=(x, y, z), of='floor'|'world' (not turned with him)|'chest'|'head'|'pelvis', fingers=(way), palm=(way), pose=name or dict, tip=finger index or None (the wrist), elbow=(way)); None: hanging
  swing, bend=(L, R)        a hanging arm: how far forward it swings, how far the elbow bends
  clav=(L, R)               shoulders up, degrees;  face: name or dict;  eyes: 'us' or a point (x to the right of the picture, y away from us, z over the floor);  slide: glasses down the nose"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import expressions as X
import wrist as Wr
from act import *

POSE.update(
    one=dict(index=(-2, 4, 2, 0), middle=(68, 84, 42, 0), ring=(74, 88, 44, 0), little=(76, 88, 44, 0), thumb=(20, 46, 30, 30)),
    touch=dict(index=(16, 20, 8, 0), middle=(40, 48, 24, 0), ring=(50, 58, 28, 0), little=(54, 62, 30, 0), thumb=(4, 22, 10, 12)),
    grip=dict(index=(58, 66, 34, 0), middle=(62, 70, 36, 0), ring=(64, 72, 38, 0), little=(66, 72, 38, 0), thumb=(8, 46, 20, 26)),
    pinch=dict(index=(46, 48, 22, 0), middle=(50, 50, 24, 0), ring=(44, 40, 20, 0), little=(38, 34, 16, 2), thumb=(6, 40, 14, 16)),
    drape=dict(index=(30, 20, 8, 3), middle=(34, 24, 9, 0), ring=(37, 26, 10, -2), little=(38, 28, 11, -6), thumb=(-6, 10, 4, 6)),      # (over an edge)
    knob=dict(index=(40, 44, 20, 1), middle=(46, 48, 22, 0), ring=(52, 52, 24, 0), little=(56, 54, 26, 0), thumb=(-6, 34, 10, 12)),
    lay=dict(index=(2, 6, 3, 4), middle=(3, 7, 3, 0), ring=(4, 8, 4, -3), little=(5, 10, 5, -7), thumb=(-10, 4, 2, 4)),
    thumb=dict(index=(72, 88, 44, 0), middle=(74, 90, 45, 0), ring=(76, 90, 45, 0), little=(78, 90, 45, 0), thumb=(-34, -6, -8, -6)),
    deal=dict(index=(0, 6, 3, 3), middle=(4, 9, 4, 1), ring=(9, 13, 6, -1), little=(13, 17, 8, -4), thumb=(4, 14, 6, 6)),
    sheet=dict(index=(19.9, 17.2, 9.4, -1.6), middle=(29.2, 21.2, 8.9, -0.8), ring=(34.1, 24.8, 10.4, -1.6), little=(38.3, 29.2, 13, -4.3), thumb=(4, 56, 7.9, 7.6)),      # (hold_sheet.py: four fingers on the back of a page, the thumb on its print)
    steady=dict(index=(8, 10, 5, 3), middle=(10, 12, 6, 0), ring=(13, 14, 7, -2), little=(16, 17, 8, -6), thumb=(-10, 8, 2, 4)),
)
MASS = dict(pelvis=0.16, waist=0.12, chest=0.22, head=0.13, uparm=0.028, loarm=0.018, hand=0.008, thigh=0.095, shin=0.040, foot=0.014)
WALKS, SITS, PICKS = ('shelf_a', 'hero_b'), ('exp',), ('contact_b',)      # what may lift a foot or bend low
HANG = 22.0      # degrees a hanging hand turns in
way = lambda W, d: np.einsum('fij,j->fi', W, np.asarray(d, float) / np.linalg.norm(d))


def balance(rig, p):
    """Where his weight is over the floor (x, y)."""
    to = dict(pelvis='waist', waist='chest', chest='neck', uparm='loarm', loarm='hand', thigh='shin', shin='foot', foot='toe'); s = m = 0
    for b in BONES:
        n, sd = (b.split('.') + [''])[:2]
        if n in MASS:
            a = p[0, IX[b]]; e = a + [0, 0, 0.13] if n == 'head' else p[0, IX[to[n] + ('.' + sd if sd else '')]] if n in to else a; s = s + MASS[n] * (0.5 * a + 0.5 * e); m += MASS[n]
    return (s / m)[:2]


def suits(s, d, w):
    """What a calm grown man would not do. Empty: fine."""
    p, R, o = d['joints'][0], d['R'][0], []; fl = p[:, 2].min(); go = s['id'].startswith(WALKS); sit = s['id'].startswith(SITS); loc = lambda b: w.T @ (p[IX[b]] - p[0]); lean = np.degrees(np.arccos(np.clip((p[IX['neck']] - p[0])[2] / np.linalg.norm(p[IX['neck']] - p[0]), -1, 1)))
    if not go and not sit and not s['id'].startswith(PICKS):      # (kneeling, the back foot lies on its laces)
        o += ['foot %s in the air' % sd for sd in 'LR' if isinstance(s[sd], dict) and s[sd].get('air')]
    if lean > 24 and not s['id'].startswith(PICKS):
        o.append('leans %.0f deg' % lean)
    if lean > 11 and not sit and abs(loc('foot.L')[1] - loc('foot.R')[1]) < 0.09:
        o.append('leans %.0f deg over parallel legs' % lean)
    h = [loc('hand.' + sd) for sd in 'LR']; o += ['hand %s behind his back' % sd for sd, q in zip('LR', h) if q[1] > 0.075 and not sit]
    if np.linalg.norm(h[0] * [-1, 1, 1] - h[1]) < 0.05 and h[0][0] > h[1][0]:      # (folded arms are not that)
        o.append('both arms alike')
    q = R[IX['head']].T @ (d['gaze'][0] - p[IX['head']] - [0, 0, 0.10]); a = np.degrees(np.arccos(np.clip(-q[1] / np.linalg.norm(q), -1, 1)))
    if a > 28:
        o.append('eyes %.0f deg from his head' % a)
    return o


def stand(rig, look, s, say=print):
    J, fl = rig.J, rig.floor; R = np.tile(np.eye(3), (1, len(BONES), 1, 1)); yaw = float(s.get('yaw', 0)); W = turn([yaw]); w = W[0]; put = lambda q: (w @ np.asarray(q, float) + [0, 0, fl])[None]
    g = lambda k, d=(0, 0, 0): np.array(s.get(k, d), float); py, ch, hd = g('pelvis'), g('chest'), g('head')
    R[:, 0] = W @ turn([py[0]], py[1], py[2]); R[:, IX['chest']] = W @ turn([ch[0]], ch[1], ch[2]); R[:, IX['waist']] = half(R[:, 0], R[:, IX['chest']], 0.5); R[:, IX['head']] = W @ turn([hd[0]], hd[1], hd[2]); nk = 0.45; R[:, IX['neck']] = half(R[:, IX['chest']], R[:, IX['head']], nk)
    if hd[1] < ch[1]:      # looking down is a nod at the top of the neck: the neck itself stays up, or he cranes like a turtle
        R[:, IX['neck']] = half(R[:, IX['chest']], W @ turn([hd[0]], ch[1] + 0.15 * (hd[1] - ch[1]), hd[2]), nk)
    # feet: the ball is where it stands, the heel comes up about it
    feet = {}
    for sd in 'LR':
        f = s[sd]; f = dict(at=(f[0], f[1], None), yaw=f[2], pitch=0) if not isinstance(f, dict) else dict(dict(pitch=0), **f); ball0, ank0 = J[IX['toe.' + sd]], J[IX['foot.' + sd]]; q = list(f['at']); q[2] = ball0[2] - fl if q[2] is None else q[2]; T_ = W @ turn([f['yaw']]); F_ = T_ @ turn([0.0], -f['pitch'], f.get('roll', 0)); ball = put(q); ank = ball + np.einsum('fij,j->fi', F_, ank0 - ball0); toe = F_ if f.get('air') else T_
        feet[sd] = (ank, F_, toe, way(W, f['knee']) if 'knee' in f else np.einsum('fij,j->fi', turn([yaw + 0.6 * f['yaw'] + 0.4 * py[0]]), np.array([0.10 if sd == 'L' else -0.10, -1.0, 0.0])))
    hip = lambda root, sd: root + np.einsum('fij,j->fi', R[:, 0], rig.off[IX['thigh.' + sd]]); xy = s.get('hips', (0, 0)); root = put((xy[0], xy[1], J[0, 2] - fl))
    if 'high' in s:
        root[:, 2] = fl + s['high']
    else:
        hs = []
        for sd in ('LR' if s.get('on', 'both') == 'both' else s['on']):
            L_ = (rig.len['shin.' + sd] + rig.len['foot.' + sd]) * s.get('knee', 0.992); d = hip(root, sd) - feet[sd][0]; hs.append(root[0, 2] - d[0, 2] + np.sqrt(max(L_ ** 2 - d[0, 0] ** 2 - d[0, 1] ** 2, 0)))
        root[:, 2] = min(hs)
    for sd, c, sg in (('L', 0, 1), ('R', 1, -1)):
        R[:, IX['clav.' + sd]] = R[:, IX['chest']] @ turn([0.0], 0, -sg * s.get('clav', (0, 0))[c]); lean = W @ turn([ch[0]], 0.25 * ch[1], 0.35 * ch[2]); sw = s.get('swing', (4.0, 4.0))[c]; bd = s.get('bend', (12.0, 12.0))[c]; R[:, IX['uparm.' + sd]] = lean @ turn([0.0], sw, -sg * 2); R[:, IX['loarm.' + sd]] = fo = lean @ turn([0.0], sw + bd, 0); R[:, IX['hand.' + sd]] = fo @ Ro.from_rotvec(np.radians(sg * HANG) * unit(rig.off[IX['hand.' + sd]])).as_matrix()      # (a hanging palm looks at the thigh and a little back)
    p = rig.fk(R, root); far = {}
    for sd in 'LR':
        ank, F_, toe, knee = feet[sd]; tip = rig.limb(R, p, sd, 'leg', ank, knee, F_); R[:, IX['toe.' + sd]] = toe; far['foot ' + sd] = np.linalg.norm(tip - ank)
    p = rig.fk(R, root); out = dict(R=R, root=root)
    for sd, i in (('L', 0), ('R', 1)):
        h = s.get('hand' + sd); po = POSE['rest'] if h is None else POSE[h['pose']] if isinstance(h.get('pose', 'rest'), str) else h['pose']; out['fingers' + sd] = handvec(po)[None]
        if h is None:
            continue
        of = h.get('of', 'floor'); fr = {'floor': W, 'world': np.eye(3)[None], 'chest': R[:, IX['chest']], 'head': R[:, IX['head']], 'pelvis': R[:, 0]}[of]; at = put(h['at']) if of == 'floor' else np.asarray(h['at'], float)[None] + [0, 0, fl] if of == 'world' else p[:, IX[of]] + np.einsum('fij,j->fi', fr, np.asarray(h['at'], float) - J[IX[of]]); H = handturn(rig, i, way(fr, h['fingers']), way(fr, h['palm']))
        el = way({'floor': W}.get(h.get('elbow_of', 'chest'), R[:, IX['chest']]), h.get('elbow', (0.7 if sd == 'L' else -0.7, 0.45, -0.7))); kp = h.get('keep', 'surface' if h.get('pose') == 'lay' else 'firm'); t, x = Wr.settle(rig, R, p, sd, at, H, po, h.get('tip'), el, dict(surface=Wr.SURFACE, upright=Wr.UPRIGHT, free=Wr.FREE, firm=Wr.FIRM).get(kp, kp) if isinstance(kp, str) else kp, h.get('hold', 0.55)); p = rig.fk(R, root); far['hand ' + sd] = np.linalg.norm(p[:, IX['hand.' + sd]] - t); out['turned' + sd] = x[0]
    e = s.get('face', 'rest'); out['face'] = X.vec(X.E[e] if isinstance(e, str) else e)[None]; ey = s.get('eyes', 'us'); hp = p[:, IX['head']] + [0, 0, 0.10]; out['gaze'] = hp + [[0.0, -6.0, 0.25]] if isinstance(ey, str) else np.asarray(ey, float)[None] + [0, 0, fl]; q = np.einsum('fji,fj->fi', R[:, IX['head']], out['gaze'] - hp); out['face'][:, X.CI['lid']] += np.clip(np.degrees(np.arctan2(q[:, 2], np.hypot(q[:, 0], q[:, 1]))) / 28, -1, 0.6); out['slide'] = np.array([s.get('slide', 0.0)]); side = np.degrees(np.arctan2(q[0, 0], -q[0, 1]))
    c = w.T[:2, :2] @ balance(rig, p); st = {sd: (w.T @ (0.5 * (feet[sd][0][0] + p[0, IX['toe.' + sd]])))[:2] for sd in 'LR'}; say('%-10s weight at (%+.3f %+.3f)  feet L(%+.3f %+.3f) R(%+.3f %+.3f)  pelvis %.3f  eyes %+.0f/%+.0f  %s' % (s['id'], *c, *st['L'], *st['R'], root[0, 2] - fl, side, np.degrees(np.arctan2(q[0, 2], np.hypot(q[0, 0], q[0, 1]))), ' '.join('%s short by %.3f' % kv for kv in far.items() if kv[1] > 0.004))); out['joints'] = p; out.update({'pocket' + sd: np.array([1.0 if (s.get('hand' + sd) or {}).get('pose') == 'inpocket' else 0.0]) for sd in 'LR'}); no = suits(s, out, w) + ['wrist %s %s' % (sd, x) for sd in 'LR' for x in Wr.says(Wr.angles(rig, R, p, sd)[0])]; no and say('      NOT HIM: ' + '; '.join(no)); return out
