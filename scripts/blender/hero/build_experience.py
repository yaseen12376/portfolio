"""The Experience's frames, lit: build_hero.py's scene and stage with the
Experience's clips, his hand round the mug's handle, and the mug itself.

    blender --background --factory-startup --python scripts/blender/hero/build_experience.py -- \
        --stage anim --clip experience --res 624x912 ... (build_hero.py's arguments)

Clips (all from anim/exp_scene.json, which anim/exp_export.py writes):
    experience          every frame the page needs, f_0001 ... in the file's order,
                        each traced only where its part of him is
    experience_test     a few of them whole, to judge the light and the parts by
    experience_edges    the other ends of what his head and the mug do, whole: with the test frames,
                        what exp_export.py --lit works the parts' windows out from
    experience_groups   each lamp alone on three poses (--exr 1), to mix a balance from
    --clip check        no render: is the page's picture of him where the scene has him?

He sits on the timeline's line, which is the page's: nothing of it is here.
The floor is lowered out of the way of his feet (it only throws light)."""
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
import build_toolkit as BT  # noqa: E402  (its lamps off his eyes, its materials)
import clips as CL  # noqa: E402

D = json.load(open(os.path.join(HERE, 'anim', 'exp_scene.json'), encoding='utf-8'))
BD.HANDS_MORE['mug'] = {k: BT.tup(v) for k, v in D['hand'].items()}

ZS, PX, DIST, (W, H), BOX = D['line'], D['px'], D['dist'], D['frame'], D['box']
# The page's view of him: straight on, the line level with the camera, PX to a
# unit at his place. Blender measures lens and shift by the longer side.
CAM = ((0.0, 0.0, ZS), DIST, 0.0, 0.0, 36.0 * DIST * PX / H, 64.0)
SHIFT = ((W / 2 + BOX[0] * PX) / H, (BOX[1] * PX - H / 2) / H)

# The Toolkit's lamps, round where he sits.
AT = (-0.15, -0.30, ZS + 1.90)
GROUPS = BT.GROUPS
LIGHTS = dict(BT.LIGHTS)                                # its balance, until experience_groups is mixed
_m = os.path.join(HERE, 'anim', 'exp_lights.json')
if os.path.exists(_m):
    LIGHTS = json.load(open(_m))


def lamps(which):
    x, y, z = AT
    k = 2.2
    return [dict(name=f'experience_{n}', group=n, loc=(x + k * p[0], y + k * p[1], z + k * p[2]), target=AT, size=size * k, color=col, watts=w * 2.6) for n, (p, size, col, w) in BT.LAMPS.items() if n in which]


def state(fr, blink=None, lights=None):
    return dict(pose={b: tuple(v) for b, v in fr['rot'].items()}, loc={b: tuple(v) for b, v in fr['loc'].items()}, blink=fr['blink'] if blink is None else blink, look=1.0,
                face=dict(fr['face']), gaze=(0.0, 0.0), gaze_at=tuple(fr['gaze_at']), hand_R='mug', hand_L='drape', lights=dict(lights or LIGHTS), cam=CAM, shift=SHIFT, focus=(0.0, -0.3, ZS + 1.5))


FRAMES = D['frames']
BY = {f['name']: f for f in FRAMES}
NAMES = [f['name'] for f in FRAMES]
MID = D['middle']
you, mug_at = (f"look_{D['meta']['nodes'][k]:02d}" for k in ('you', 'mug'))
TEST = [MID, 'warm_06', 'cheers_24', 'sip_11', 'sip_22', 'drink_09', 'done_10', 'mind_05', 'look_00', 'look_248', 'look_278', 'lev_00', 'lev_55', 'foot_00', 'foot_16', MID + 'b']
EDGES = ['look_30', 'look_15', 'look_124', 'look_154', 'lev_48']
GROUP_AT = [MID, 'warm_06', 'cheers_24']
WHOLE = [0, 0, W, H]
EYES_OFF = BT.EYES_OFF                                  # (the lamps beside the camera don't mirror themselves in his eyes)
SET = dict(set='hero', folds=True, collar=1.0, floor_seen=False, world=dict(color=(0.022, 0.016, 0.050), strength=1.0), eyes_off=EYES_OFF, mug=True)
ON = [n for n, v in LIGHTS.items() if n != 'world' and v]


def at(n, **more):
    fr = BY[n]
    return state(BY[fr['of']], blink=fr['blink'], **more) if 'of' in fr else state(fr, **more)


@CL.clip('experience', len(NAMES), boxes=[BY[n]['box'] for n in NAMES], lamps=lamps(ON), **SET)
def experience(f):
    return at(NAMES[int(f)])


@CL.clip('experience_test', len(TEST), boxes=[WHOLE] * len(TEST), lamps=lamps(ON), **SET)
def experience_test(f):
    return at(TEST[int(f)])


@CL.clip('experience_edges', len(EDGES), boxes=[WHOLE] * len(EDGES), lamps=lamps(ON), **SET)
def experience_edges(f):
    return at(EDGES[int(f)])


@CL.clip('experience_groups', len(GROUPS) * len(GROUP_AT), boxes=[WHOLE] * (len(GROUPS) * len(GROUP_AT)), lamps=lamps(GROUPS), **SET)
def experience_groups(f):
    f = int(f)
    return at(GROUP_AT[f // len(GROUPS)], lights={g: 1.0 if i == f % len(GROUPS) else 0.0 for i, g in enumerate(GROUPS)})


def glaze():
    """Warm white stoneware under a clear glaze: it pools a little, and is not quite even."""
    m = BT.material('mug_glaze', (0.74, 0.70, 0.64), 0.30, 0.0, 0.55)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get('Principled BSDF')
    b.inputs['Coat Roughness'].default_value = 0.10
    tc = N.new('ShaderNodeTexCoord')

    def noise(scale, detail):
        n = N.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = scale, detail
        L.new(tc.outputs['Object'], n.inputs['Vector'])
        return n.outputs[0]

    def ramp(v, stops):
        r = N.new('ShaderNodeValToRGB')
        e = r.color_ramp.elements
        e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
        e[1].position, e[1].color = stops[1][0], (*stops[1][1], 1)
        L.new(v, r.inputs[0])
        return r.outputs['Color']
    speck = ramp(noise(95.0, 2.0), ((0.66, (1, 1, 1)), (0.74, (0.50, 0.40, 0.32))))      # iron specks, sparse
    tone = ramp(noise(5.0, 2.0), ((0.35, (0.70, 0.655, 0.59)), (0.65, (0.78, 0.745, 0.69))))
    mx = N.new('ShaderNodeMix')
    mx.data_type, mx.blend_type = 'RGBA', 'MULTIPLY'
    mx.inputs['Factor'].default_value = 1.0
    a, c = [s for s in mx.inputs if s.type == 'RGBA']
    L.new(tone, a)
    L.new(speck, c)
    L.new(next(s for s in mx.outputs if s.type == 'RGBA'), b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 0.10, 0.01
    L.new(noise(9.0, 1.0), bp.inputs['Height'])
    L.new(bp.outputs['Normal'], b.inputs['Coat Normal'])
    return m


def mug(rig=None):
    """The mug, in his hand at rest, riding on his right hand."""
    h = D['mug']
    me = bpy.data.meshes.new('mug')
    me.from_pydata([tuple(v) for v in h['v']], [], [tuple(q) for q in h['q']])
    me.materials.append(glaze())
    me.materials.append(BT.material('mug_foot', (0.42, 0.27, 0.18), 0.85, 0.0))
    me.materials.append(BT.material('coffee', (0.030, 0.013, 0.006), 0.06, 0.0))
    me.polygons.foreach_set('material_index', np.array(h['m'], np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.validate()
    me.update()
    ob = BH.link(bpy.data.objects.new('mug', me))
    ob['clip_prop'] = True
    ob['still'] = True
    ob.color = (0.8, 0.77, 0.72, 1)
    if rig is not None:
        import rig as RG
        RG.parent_bone(ob, rig, 'hand.R')
    return ob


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
    """The set pieces of an Experience clip: the mug, the floor out of his way, the crops."""
    obs = _clip_props(spec, link, catcher)
    if spec.get('mug'):
        mug(next(o for o in bpy.data.objects if o.type == 'ARMATURE'))
        floor = bpy.data.objects.get('stage_floor')
        if floor:
            floor.location.z = ZS - 2.6
        BOXES[:] = spec['boxes']
        if crop not in bpy.app.handlers.frame_change_post:
            bpy.app.handlers.frame_change_post.append(crop)
    return obs


BH.clip_props = clip_props


def check():
    """The camera, the crops and the mug, without him (seconds, and no memory to speak of)."""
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
    ob = mug(rig)
    at_ = lambda p: (lambda q: (q.x * W / PX + BOX[0], (1 - q.y) * H / PX - BOX[1]))(world_to_camera_view(sc, cam, Vector(p)))
    bpy.context.view_layer.update()
    print('CHECK a unit right and a unit up of his seat:', [round(v, 4) for v in (*at_((1, 0, ZS)), *at_((0, 0, ZS + 1)))])
    me = ob.data
    n = np.array([p.normal for p in me.polygons])
    c = np.array([p.center for p in me.polygons])
    # every frame of the arm: the mug straight up and down, level
    for nm in (MID, 'lev_00', 'lev_55', 'cheers_24', 'sip_22', 'drink_09'):
        fr = BY[nm]
        for pb in rig.pose.bones:
            pb.rotation_euler = [math.radians(x) for x in fr['rot'].get(pb.name, (0, 0, 0))]
            pb.location = fr['loc'].get(pb.name, (0, 0, 0))
        bpy.context.view_layer.update()
        M = ob.matrix_world
        v = np.array([M @ q.co for q in me.vertices])
        ring = v[:128 * 4]                              # the foot: rings round its own middle
        mid = ring.mean(0)
        up = np.linalg.svd(ring - mid)[2][2]
        p = [at_(q) for q in v]
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        print('CHECK mug', nm, 'foot at', np.round(mid - [0, 0, ZS], 3), 'tipped', round(math.degrees(math.acos(min(1, abs(up[2])))), 2), 'on the page', [round(q, 2) for q in (min(xs), min(ys), max(xs), max(ys))])
    out = np.einsum('ij,ij->i', n, c - c.mean(0))
    print('CHECK', len(me.polygons), 'faces on the mug;', [m.name for m in me.materials], 'faces looking out', round(float((out > 0).mean()), 3))
    BOXES[:] = [BY[q]['box'] for q in NAMES]
    for f in (1, 2, 100, 300, len(NAMES)):
        sc.frame_current = f
        crop(sc)
        r = sc.render
        print('CHECK crop', f, NAMES[f - 1], BY[NAMES[f - 1]]['box'], [round(v, 3) for v in (r.border_min_x * W, r.border_max_x * W, (1 - r.border_max_y) * H, (1 - r.border_min_y) * H)])
    for nm in ('experience', 'experience_test', 'experience_groups'):
        q = CL.CLIPS[nm]
        s = [q['fn'](f) for f in range(q['frames'])]
        print('CHECK clip', nm, q['frames'], 'frames;', len(q['boxes']), 'crops; lights', {k: v for k, v in s[0]['lights'].items() if v}, 'hands', {x['hand_R'] for x in s}, {x['hand_L'] for x in s})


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
