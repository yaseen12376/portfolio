"""The collection's frames of him, lit: build_hero.py's scene and stage with the
shelf's clips, seen by the jars' own camera (pieces/_kit.py).

    blender --background --factory-startup --python scripts/blender/hero/build_shelf.py -- \
        --stage anim --clip shelf --res 672x792 ... (build_hero.py's arguments)

Clips (all from anim/shelf_scene.json, which anim/shelf_export.py writes):
    shelf          every frame the page needs, f_0001 ... in the file's order, each
                   traced only where he is in it
    shelf_test     a few of them whole, to judge the light and the room round him by
    shelf_groups   each lamp alone on three poses (--exr 1), to mix a balance from
    --clip check   no render: is the page's picture of him where the scene has him?

He stands on the stage's floor, which lights him from below but isn't seen: the
page is there. The jars aren't here either; what they hide of him the page
takes away (scripts/build_shelf_glass.py)."""
from __future__ import annotations

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body as BD  # noqa: E402
import build_hero as BH  # noqa: E402
import build_toolkit as BT  # noqa: E402  (its lamps, and how they are kept off his eyes)
import clips as CL  # noqa: E402

D = json.load(open(os.path.join(HERE, 'anim', 'shelf_scene.json'), encoding='utf-8'))

ZS, PX, DIST, (W, H), BOX = D['floor'], D['px'], D['dist'], D['frame'], D['box']
# The jars' camera: looking down at the middle of a jar's picture, PX to a unit
# there. Blender measures lens and shift by the longer side.
CAM = ((0.0, 0.0, ZS + D['mid']), DIST, 0.0, D['pitch'], 36.0 * DIST * PX / H, 64.0)
SHIFT = ((W / 2 + BOX[0] * PX) / H, (BOX[1] * PX - H / 2) / H)

# The lamps of the other sections round where he stands, and the one the jars
# stand under: their museum spot, warm, from above and a little in front.
AT = (0.0, 0.30, ZS + 2.70)
LAMPS = dict(BT.LAMPS, spot=((0.8, -1.9, 3.6), 0.7, (1.0, 0.79, 0.60), 900))
GROUPS = (*LAMPS, 'world')
LIGHTS = dict(BT.LIGHTS)                                # the Toolkit's balance, until shelf_groups is mixed
_m = os.path.join(HERE, 'anim', 'shelf_lights.json')
if os.path.exists(_m):
    LIGHTS = json.load(open(_m))


def lamps(which):
    x, y, z = AT
    k = 2.2
    return [dict(name=f'shelf_{n}', group=n, loc=(x + k * p[0], y + k * p[1], z + k * p[2]), target=AT, size=size * k, color=col, watts=w * 2.6) for n, (p, size, col, w) in LAMPS.items() if n in which]


def state(fr, blink=None, lights=None):
    return dict(pose={b: tuple(v) for b, v in fr['rot'].items()}, loc={b: tuple(v) for b, v in fr['loc'].items()}, blink=fr['blink'] if blink is None else blink, look=1.0,
                face=dict(fr['face']), gaze=(0.0, 0.0), gaze_at=tuple(fr['gaze_at']), hand_R=fr['hand_R'], hand_L=fr['hand_L'], lights=dict(lights or LIGHTS), cam=CAM, shift=SHIFT, focus=(0.0, 0.0, ZS + 2.4))


FRAMES = D['frames']
BY = {f['name']: f for f in FRAMES}
NAMES = [f['name'] for f in FRAMES]
TEST = ['rest_01', 'rest_00', 'turn_15', 'goR_40', 'walkR_12', 'stopL_50', 'claims-workbench.do_20', 'courier.do_30',
        'mission-builder-3d.do_30', 'indoor-tracking.do_24', 'airdraw.do_40', 'adraf.do_30', 'observex.do_26', 'kps-cleano.do_36', 'athletevision.do_28', 'neernaadi.do_30', 'rest_01b']
GROUP_AT = ['rest_01', 'claims-workbench.in_14', 'neernaadi.in_14']
WHOLE = [0, 0, W, H]
SET = dict(set='hero', folds=True, collar=1.0, floor_seen=False, world=dict(color=(0.022, 0.016, 0.050), strength=1.0), eyes_off=BT.EYES_OFF, shelf=True)
ON = [n for n, v in LIGHTS.items() if n != 'world' and v]


def at(n, **more):
    fr = BY[n]
    return state(BY[fr['of']], blink=fr['blink'], **more) if 'of' in fr else state(fr, **more)


@CL.clip('shelf', len(NAMES), boxes=[BY[n]['box'] for n in NAMES], lamps=lamps(ON), **SET)
def shelf(f):
    return at(NAMES[int(f)])


@CL.clip('shelf_test', len(TEST), boxes=[WHOLE] * len(TEST), lamps=lamps(ON), **SET)
def shelf_test(f):
    return at(TEST[int(f)])


@CL.clip('shelf_groups', len(GROUPS) * len(GROUP_AT), boxes=[WHOLE] * (len(GROUPS) * len(GROUP_AT)), lamps=lamps(GROUPS), **SET)
def shelf_groups(f):
    f = int(f)
    return at(GROUP_AT[f // len(GROUPS)], lights={g: 1.0 if i == f % len(GROUPS) else 0.0 for i, g in enumerate(GROUPS)})


BOXES = []


def crop(sc, *_):
    """Only this frame's part of the picture is traced (as build_toolkit.py crops: a quarter pixel in)."""
    if not BOXES:
        return
    x, y, w, h = BOXES[min(max(sc.frame_current, 1), len(BOXES)) - 1]
    k = sc.render.resolution_x / W
    x, y, w, h = (round(v * k) for v in (x, y, w, h))
    rw, rh = sc.render.resolution_x, sc.render.resolution_y
    r = sc.render
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = (x + 0.25) / rw, (x + w + 0.25) / rw
    r.border_min_y, r.border_max_y = (rh - y - h + 0.25) / rh, (rh - y + 0.25) / rh


_clip_props = BH.clip_props


def clip_props(spec, link, catcher):
    """A shelf clip has no set pieces, only its crops."""
    obs = _clip_props(spec, link, catcher)
    if spec.get('shelf'):
        BOXES[:] = spec['boxes']
        if crop not in bpy.app.handlers.frame_change_post:
            bpy.app.handlers.frame_change_post.append(crop)
    return obs


BH.clip_props = clip_props

# With his arms behind him the sleeves' ball ends point at this camera, and the wool's soft sheen
# drew a ring where the ball meets the straight of the sleeve: its curve stops there all at once.
# The shading (only that: no point moves) is given a curve that eases out over EASE radians either side.
EASE = 1.0


def cap_height(v):
    """How far the eased curve stands off the sleeve at each point, for a bump."""
    a, b = (np.asarray(q, float) for q in BD.arm_points())
    v = np.c_[np.abs(v[:, 0]), v[:, 1:]] - a
    u, r = (b - a) / np.linalg.norm(b - a), BD.ARM_R[0]
    s = v @ u
    across = np.linalg.norm(v - s[:, None] * u, axis=1)
    x = np.where(s < 0, np.arctan2(-s, across), -s / r)                 # the curve's angle: 90 degrees at the tip, 0 and on down the straight
    g = np.linspace(-EASE, EASE, 400)
    tilt = np.tan((g + EASE) ** 2 / (4 * EASE) - np.maximum(g, 0.0))
    h = np.r_[0.0, np.cumsum((tilt[1:] + tilt[:-1]) / 2 * np.diff(g))] * r
    return np.interp(-x, g, h[-1] - h[::-1]).astype(np.float32)


_sdf_part, _mat_knit = BH.sdf_part, BH.mat_knit


def sdf_part(nm, *args, **kw):
    ob = _sdf_part(nm, *args, **kw)
    if nm == 'sleeves':
        v = np.zeros(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get('co', v)
        h = cap_height(v.reshape(-1, 3).astype(float))
        ob.data.attributes.new('cap_h', 'FLOAT', 'POINT').data.foreach_set('value', h)
        print(f'SHELF sleeves: {len(h)} points, shading eased by up to {h.max():.4f}')
    return ob


def mat_knit(*args, **kw):
    m = _mat_knit(*args, **kw)
    N, L = m.node_tree.nodes, m.node_tree.links
    knit = [n for n in N if n.type == 'BUMP']
    assert len(knit) == 1 and not knit[0].inputs['Normal'].is_linked
    at_, ease = N.new('ShaderNodeAttribute'), N.new('ShaderNodeBump')
    at_.attribute_name = 'cap_h'
    ease.inputs['Strength'].default_value = ease.inputs['Distance'].default_value = 1.0
    L.new(at_.outputs['Fac'], ease.inputs['Height'])
    L.new(ease.outputs['Normal'], knit[0].inputs['Normal'])
    return m


if os.environ.get('SHELF_PLAIN') != '1':
    BH.sdf_part, BH.mat_knit = sdf_part, mat_knit


def check():
    """The camera and the crops, without him (seconds, and no memory to speak of)."""
    from bpy_extras.object_utils import world_to_camera_view
    import rig as RG
    sc = BH.reset()
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    cam = BH.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam')))
    sc.camera = cam
    BH.aim(cam, CAM[0], CAM[1], CAM[2], CAM[3])
    cam.data.lens = CAM[4]
    cam.data.shift_x, cam.data.shift_y = SHIFT
    rig = RG.build_rig(BH.link)
    bpy.context.view_layer.update()
    on = lambda p: (lambda q: [round(q.x * W / PX + BOX[0], 3), round(BOX[1] - (1 - q.y) * H / PX, 3)])(world_to_camera_view(sc, cam, Vector(p)))
    for p in json.loads(os.environ.get('SHELF_POINTS', '[[0, 0, 0], [1, 0, 0], [0, 1.55, 0], [0, 0, 4]]')):
        print('CHECK point', p, 'on the page at', on((p[0], p[1], ZS + p[2])))
    for nm in TEST[:-1]:                                # his head and hands, to lay over the clay
        fr = BY[nm]
        for pb in rig.pose.bones:
            pb.rotation_euler = [math.radians(x) for x in fr['rot'].get(pb.name, (0, 0, 0))]
            pb.location = fr['loc'].get(pb.name, (0, 0, 0))
        bpy.context.view_layer.update()
        print('CHECK bones', nm, json.dumps({b: on(rig.matrix_world @ rig.pose.bones[b].tail) for b in ('head', 'hand.L', 'hand.R', 'foot.L', 'foot.R')}))
    BOXES[:] = [BY[n]['box'] for n in NAMES]
    for f in (1, 2, 300, len(NAMES)):
        sc.frame_current = f
        crop(sc)
        r = sc.render
        print('CHECK crop', f, NAMES[f - 1], BY[NAMES[f - 1]]['box'], [round(v, 3) for v in (r.border_min_x * W, r.border_max_x * W, (1 - r.border_max_y) * H, (1 - r.border_min_y) * H)])
    for nm in ('shelf', 'shelf_test', 'shelf_groups'):
        q = CL.CLIPS[nm]
        s = [q['fn'](f) for f in range(q['frames'])]
        hands = sorted({x['hand_R'] for x in s} | {x['hand_L'] for x in s})
        print('CHECK clip', nm, q['frames'], 'frames;', len(q['boxes']), 'crops; lights', {k: v for k, v in s[0]['lights'].items() if v}, 'hands', hands, 'unknown', [h for h in hands if h not in ('fist', 'open') and BD.hand_table(h) is None])


if __name__ == '__main__':
    import time
    A = BH.args()
    if A.get('clip') == 'check':
        check()
    else:
        BH.MESH_CACHE['dir'] = A.get('cache')
        t = time.time()
        BH.STAGES[A['stage']](A)
        print(f'DONE stage {A["stage"]} in {time.time() - t:.1f}s')
