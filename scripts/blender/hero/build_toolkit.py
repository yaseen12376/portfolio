"""The Toolkit's frames, lit: build_hero.py's scene and stage, with the Toolkit's
clips, his fist round the handle, and the handle itself added here, so nothing
the other renders read has to change.

    blender --background --factory-startup --python scripts/blender/hero/build_toolkit.py -- \
        --stage anim --clip toolkit --res 744x984 ... (build_hero.py's arguments)

Clips (all from anim/toolkit_scene.json, which anim/toolkit_export.py writes):
    toolkit          every frame the page needs, f_0001 ... in the file's order:
                     whole poses, the turns of his head (his head only), and
                     the blinks (his eyes only)
    toolkit_test     a few of them whole, to judge the light by
    toolkit_groups   each lamp alone on three poses (--exr 1), to mix a balance from
    --clip check     no render: is the page's picture of him where the scene has him?

He stands behind the line the lists hang from. Below it only what reaches over
it is seen: a cut-out the camera alone sees stands on the line and takes the
rest. The floor is lowered out of the way of his arm (it only throws light)."""
from __future__ import annotations

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import body as BD  # noqa: E402
import build_hero as BH  # noqa: E402
import clips as CL  # noqa: E402

D = json.load(open(os.path.join(HERE, 'anim', 'toolkit_scene.json'), encoding='utf-8'))
tup = lambda q: tuple(tup(x) for x in q) if isinstance(q, (list, tuple)) else q
BD.HANDS_MORE['wand'] = {k: tup(v) for k, v in D['hand'].items()}

ZS, PX, DIST, (W, H), BOX = D['line'], D['px'], D['dist'], D['frame'], D['box']
# The page's view of him: straight on, the line level with the camera, PX to a
# unit at his place. Blender measures lens and shift by the longer side.
CAM = ((0.0, 0.0, ZS), DIST, 0.0, 0.0, 36.0 * DIST * PX / H, 64.0)
SHIFT = ((W / 2 + BOX[0] * PX) / H, (BOX[1] * PX - H / 2) / H)
CUT = [(-30.0, 0.0, ZS), (30.0, 0.0, ZS), (30.0, 0.0, ZS - 30.0), (-30.0, 0.0, ZS - 30.0)]

# The lamps of the look, round where he stands here (as the About clips have
# them), and a dim one for the glow of the page under his face: he is bent over
# it most of the time.
AT = (0.0, -0.10, ZS + 1.35)
LAMPS = dict(key=((-3.4, -4.2, 2.4), 2.0, (1.0, 0.56, 0.34), 700), key_low=((-2.6, -4.9, 1.1), 2.0, (1.0, 0.56, 0.34), 700), key_far=((3.4, -4.2, 2.4), 2.0, (1.0, 0.56, 0.34), 700),
             fill=((4.2, -3.0, 0.2), 3.5, (0.30, 0.32, 1.0), 450), fill_left=((-4.2, -3.0, 0.2), 3.5, (0.30, 0.32, 1.0), 450),
             rim=((2.4, 3.4, 2.8), 1.8, (0.95, 0.40, 1.0), 650), rim_left=((-2.4, 3.4, 2.8), 1.8, (0.95, 0.40, 1.0), 650),
             page=((-0.4, -2.6, -2.2), 3.0, (0.62, 0.52, 1.0), 300))
GROUPS = (*LAMPS, 'world')
LIGHTS = dict(key_low=1.15, key_far=0.3, fill=1.0, fill_left=1.1, rim=1.8, rim_left=1.3, world=1.2)      # the About balance, until toolkit_groups is mixed
_m = os.path.join(HERE, 'anim', 'toolkit_lights.json')
if os.path.exists(_m):
    LIGHTS = json.load(open(_m))


def lamps(which):
    x, y, z = AT
    k = 2.2
    return [dict(name=f'toolkit_{n}', group=n, loc=(x + k * p[0], k * p[1], z + k * p[2]), target=AT, size=size * k, color=col, watts=w * 2.6) for n, (p, size, col, w) in LAMPS.items() if n in which]


def state(fr, blink=None, lights=None):
    return dict(pose={b: tuple(v) for b, v in fr['rot'].items()}, loc={b: tuple(v) for b, v in fr['loc'].items()}, blink=fr['blink'] if blink is None else blink, look=1.0,
                face=dict(fr['face']), gaze=(0.0, 0.0), gaze_at=tuple(fr['gaze_at']), hand_R='wand', hand_L='fist', lights=dict(lights or LIGHTS), cam=CAM, shift=SHIFT, focus=(0.0, -0.3, ZS + 1.0))


FRAMES = D['frames']
BY = {f['name']: f for f in FRAMES}
NAMES = [f['name'] for f in FRAMES]
TEST = [D['middle'], 'down1_07', 'path_00', 'path_30', 'path_68', 'open_07', 'walkL_06', 'walkR_06']
GROUP_AT = [D['middle'], 'path_30', 'walkL_06']
WHOLE = [0, 0, W, H]
SET = dict(set='hero', props=[dict(name='line', holdout=CUT)], folds=True, collar=1.0, floor_seen=False, world=dict(color=(0.022, 0.016, 0.050), strength=1.0), wand=True)


@CL.clip('toolkit', len(NAMES), boxes=[BY[n]['box'] for n in NAMES], lamps=lamps([n for n in LIGHTS if n != 'world']), **SET)
def toolkit(f):
    fr = BY[NAMES[int(f)]]
    return state(BY[fr['of']], blink=fr['blink']) if 'of' in fr else state(fr)


@CL.clip('toolkit_test', len(TEST), boxes=[WHOLE] * len(TEST), lamps=lamps([n for n in LIGHTS if n != 'world']), **SET)
def toolkit_test(f):
    return state(BY[TEST[int(f)]])


# The poses he settles in on the page, to see the light there.
PAGE = ('path_04', 'path_21', 'path_33', 'path_56')


@CL.clip('toolkit_page', len(PAGE), boxes=[WHOLE] * len(PAGE), lamps=lamps([n for n in LIGHTS if n != 'world']), **SET)
def toolkit_page(f):
    return state(BY[PAGE[int(f)]])


@CL.clip('toolkit_groups', len(GROUPS) * len(GROUP_AT), boxes=[WHOLE] * (len(GROUPS) * len(GROUP_AT)), lamps=lamps(GROUPS), **SET)
def toolkit_groups(f):
    f = int(f)
    return state(BY[GROUP_AT[f // len(GROUPS)]], lights={g: 1.0 if i == f % len(GROUPS) else 0.0 for i, g in enumerate(GROUPS)})


# His eyes again, for every frame in which they are open. The lamps beside the
# camera shine on him as before, but no longer mirror themselves in his eyes:
# they lay a grey sheen over his pupils just when he looks at you, and take the
# brown out of them when he works. The low key keeps its small glint. Only the
# part round the eyes is traced; scripts/pack_cameo_toolkit.py lays it in.
EYES_OFF = ('key_far', 'fill', 'fill_left', 'page')


sys.path.insert(0, os.path.join(HERE, 'anim'))
from toolkit_eyes import eyes  # noqa: E402

EYE_BOX = dict(eyes(D))
EYES = list(EYE_BOX)
EYES_TEST = ['look_262', 'look_200', D['middle'], 'down1_07', 'look_14']


@CL.clip('toolkit_eyes', len(EYES), boxes=[EYE_BOX[n] for n in EYES], lamps=lamps([n for n in LIGHTS if n != 'world']), eyes_off=EYES_OFF, **SET)
def toolkit_eyes(f):
    return state(BY[EYES[int(f)]])


@CL.clip('toolkit_eyes_test', len(EYES_TEST), boxes=[EYE_BOX[n] for n in EYES_TEST], lamps=lamps([n for n in LIGHTS if n != 'world']), eyes_off=EYES_OFF, **SET)
def toolkit_eyes_test(f):
    return state(BY[EYES_TEST[int(f)]])


_clip_lamps = BH.clip_lamps


def clip_lamps(sc, spec):
    """The clip's lamps; those in `eyes_off` don't reach the clear shell of his eyes."""
    out = _clip_lamps(sc, spec)
    if spec.get('eyes_off'):
        shells = [o for o in bpy.data.objects if o.name.startswith('cornea')]
        not_on = bpy.data.collections.new('not_on_the_eyes')
        for o in shells:
            not_on.objects.link(o)
        for c in not_on.collection_objects:
            c.light_linking.link_state = 'EXCLUDE'
        for g in spec['eyes_off']:
            for ob, _ in out.get(g, []):
                ob.light_linking.receiver_collection = not_on
        # nor has the ball under the shell a shine of its own: broad and soft, it greyed the pupil too
        m = next(m for m in bpy.data.materials if m.name.startswith('eye_inner'))
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs['Specular IOR Level'].default_value = 0.0
        print('EYES', [o.name for o in shells], 'not lit by', spec['eyes_off'], flush=True)
    return out


BH.clip_lamps = clip_lamps


def material(name, color, rough, metal, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*color, 1.0)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.25
    return m


def handle(rig=None):
    """The handle, in his fist at rest, riding on his right hand."""
    h = D['handle']
    me = bpy.data.meshes.new('wand')
    me.from_pydata([tuple(v) for v in h['v']], [], [tuple(q) for q in h['q']])
    me.materials.append(material('wand_metal', (0.62, 0.62, 0.68), 0.24, 1.0))
    me.materials.append(material('wand_rubber', (0.018, 0.018, 0.022), 0.46, 0.0, 0.15))
    me.polygons.foreach_set('material_index', np.array(h['rubber'], np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.validate()
    me.update()
    ob = BH.link(bpy.data.objects.new('wand', me))
    ob['clip_prop'] = True
    ob['still'] = True
    ob.color = (0.08, 0.08, 0.09, 1)
    # its edges crisp, its barrels smooth
    e = ob.modifiers.new('edges', 'EDGE_SPLIT')
    e.split_angle = math.radians(38.0)
    if rig is not None:
        import rig as RG
        RG.parent_bone(ob, rig, 'hand.R')
    return ob


BOXES = []


def crop(sc, *_):
    """Only this frame's part of the picture is traced (as build_hero.py crops: a quarter pixel in)."""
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
    """The set pieces of a Toolkit clip: the cut on the line, the handle, the floor out of his way, the crops."""
    obs = _clip_props(spec, link, catcher)
    if spec.get('wand'):
        handle(next(o for o in bpy.data.objects if o.type == 'ARMATURE'))
        floor = bpy.data.objects.get('stage_floor')
        if floor:
            floor.location.z = ZS - 2.6
        BOXES[:] = spec['boxes']
        if crop not in bpy.app.handlers.frame_change_post:
            bpy.app.handlers.frame_change_post.append(crop)
    return obs


BH.clip_props = clip_props


def check():
    """The camera, the cut, the crops and the handle, without him (seconds, and no memory to speak of)."""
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
    ob = handle(rig)
    at = lambda p: (lambda q: (q.x * W / PX + BOX[0], (1 - q.y) * H / PX - BOX[1]))(world_to_camera_view(sc, cam, Vector(p)))
    bpy.context.view_layer.update()
    print('CHECK a unit right and a unit down of his place on the line:', [round(v, 4) for v in (*at((1, 0, ZS)), *at((0, 0, ZS - 1)))])
    # the nose of the handle: the middle of its far end
    n, worst, turn = 96, 0.0, 0.0
    for nm in NAMES[::7]:
        fr = BY[nm]
        if 'of' in fr:
            continue
        for pb in rig.pose.bones:
            pb.rotation_euler = [math.radians(x) for x in fr['rot'].get(pb.name, (0, 0, 0))]
            pb.location = fr['loc'].get(pb.name, (0, 0, 0))
        bpy.context.view_layer.update()
        v = ob.data.vertices
        M = ob.matrix_world
        end = M @ (sum((v[i].co for i in range(len(v) - n, len(v))), Vector()) / n)
        butt = M @ (sum((v[i].co for i in range(n)), Vector()) / n)
        (x, y), (bx, by) = at(end), at(butt)
        worst = max(worst, math.hypot(x - fr['hold'][0], y - fr['hold'][1]) * PX)
        if fr['hold'][3] > 0.5:
            a = math.degrees(math.atan2(x - bx, y - by)) - fr['hold'][2]
            turn = max(turn, abs((a + 180) % 360 - 180))
    print(f'CHECK the handle against the page: its nose off by {worst:.2f} px at worst, its way by {turn:.2f} degrees')
    BOXES[:] = [BY[n]['box'] for n in NAMES]
    for f in (1, 2, 300, 849):
        sc.frame_current = f
        crop(sc)
        r = sc.render
        print('CHECK crop', f, NAMES[f - 1], BY[NAMES[f - 1]]['box'], [round(v, 3) for v in (r.border_min_x * W, r.border_max_x * W, (1 - r.border_max_y) * H, (1 - r.border_min_y) * H)])
    for nm in ('toolkit', 'toolkit_test', 'toolkit_groups'):
        c = CL.CLIPS[nm]
        s = [c['fn'](f) for f in range(c['frames'])]
        print('CHECK clip', nm, c['frames'], 'frames;', len(c['boxes']), 'crops; lights', {k: v for k, v in s[0]['lights'].items() if v}, 'hands', {x['hand_R'] for x in s}, {x['hand_L'] for x in s})
    print('CHECK', len(ob.data.polygons), 'faces on the handle;', [m.name for m in ob.data.materials], 'fist', BD.hand_table('wand')['splay'])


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
