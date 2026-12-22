"""The case study's three moments, lit: he lifts the glass off the piece by the ball on its top, he presents
the piece, he shows you to the next one. build_hero.py's scene and stage, the shelf's lamps round him
(build_shelf.py), and in 'lift' the jar's own glass (pieces/_kit.py) in his hands.

    blender --background --factory-startup --python scripts/blender/hero/build_cloche.py -- \
        --stage anim --clip cloche --res 1000x1100 ... (build_hero.py's arguments; --res: the view's frame)

Clips (all from anim/cloche_scene.json, which anim/cloche_export.py writes):
    cloche, arrow              every frame of the two views, f_0001 ... in the file's order, each
                               traced only where he (and the glass) is in it
    cloche_test, arrow_test    a few of them whole, to judge the light by
    cloche_groups              each lamp alone on three poses (--exr 1), to mix a balance from
    --clip check               no render: are the pictures of him and the glass where the page has them?

The glass here bends what is behind it and mirrors him, and that is all: what it mirrors of the jar's
lamps (the window's long shine, the bright edges) is too rare a path for these samples, and is worked out
afterwards as the page's own glass does it (anim/cloche_lay.py). Where the glass is the first thing seen,
m_####.png, beside each f_####.png, is red: that light goes there. Its green is how much of the empty room
is seen: the page shows through as far as that."""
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
sys.path.insert(0, os.path.join(HERE, '..'))
import body as BD  # noqa: E402
import build_hero as BH  # noqa: E402
import build_toolkit as BT  # noqa: E402
import build_shelf as BS  # noqa: E402  (its lamps, and the sleeves' eased shading)
import clips as CL  # noqa: E402

D = json.load(open(os.path.join(HERE, 'anim', 'cloche_scene.json'), encoding='utf-8'))
ZS, JK = D['floor'], D['jk']
BD.HANDS_MORE['knob'] = {k: BT.tup(v) for k, v in D['hand'].items()}
BD.HAND_MIX.update({f'open_knob{i}': ('open', 'knob', i / 4) for i in (1, 2, 3)})

LIGHTS = dict(BS.LIGHTS)                                # the shelf's balance, until cloche_groups is mixed
_m = os.path.join(HERE, 'anim', 'cloche_lights.json')
if os.path.exists(_m):
    LIGHTS = json.load(open(_m))
ON = [n for n, v in LIGHTS.items() if n != 'world' and v]


class View:
    """One of the two cameras, and its frames. Blender measures lens and shift by the longer side."""

    def __init__(self, name):
        v = D['views'][name]
        self.name, self.px, self.box, (self.w, self.h) = name, v['px'], v['box'], v['frame']
        m = max(self.w, self.h)
        self.cam = (tuple(v['target']), v['dist'], 0.0, v['pitch'], 36.0 * v['dist'] * self.px / m, 64.0)
        self.shift = ((self.w / 2 + self.box[0] * self.px) / m, (self.box[1] * self.px - self.h / 2) / m)
        self.by = {f['name']: f for f in v['frames']}
        self.names = [f['name'] for f in v['frames']]

    def state(self, name, lights=None):
        fr = self.by[name]
        return dict(pose={b: tuple(v) for b, v in fr['rot'].items()}, loc={b: tuple(v) for b, v in fr['loc'].items()}, blink=fr['blink'], look=1.0,
                    face=dict(fr['face']), gaze=(0.0, 0.0), gaze_at=tuple(fr['gaze_at']), hand_R=fr['hand_R'], hand_L=fr['hand_L'], lights=dict(lights or LIGHTS),
                    cam=self.cam, shift=self.shift, focus=(0.0, 0.0, ZS + 2.4), glass=fr.get('glass'))


JAR, ARROW = View('jar'), View('arrow')
TEST = ['lift_058', 'lift_094', 'lift_112', 'lift_128', 'lift_142', 'lift_160', 'lift_200', 'lift_285', 'lift_330', 'present_010', 'present_055', 'present_140']
ARROW_TEST = ['next_010', 'next_066', 'next_105', 'next_130']
GROUP_AT = ['lift_094', 'lift_200', 'present_140']
SET = dict(set='hero', folds=True, collar=1.0, floor_seen=False, world=dict(color=(0.022, 0.016, 0.050), strength=1.0), eyes_off=BT.EYES_OFF)


def clip(name, view, names, whole, lamps=ON, lights=None):
    """Registers a clip: `lights`, one balance for each run through the names."""
    runs = lights or [None]
    n = len(names) * len(runs)
    box = [[0, 0, view.w, view.h] if whole else view.by[k]['box'] for k in names]

    def fn(f):
        f = int(f)
        return view.state(names[f // len(runs)], runs[f % len(runs)])
    CL.clip(name, n, boxes=[box[f // len(runs)] for f in range(n)], lamps=BS.lamps(lamps), view_of=(view.w, view.h), glass=any(view.by[k].get('glass') for k in names), **SET)(fn)


clip('cloche', JAR, JAR.names, False)
clip('arrow', ARROW, ARROW.names, False)
clip('cloche_test', JAR, TEST, True)
clip('arrow_test', ARROW, ARROW_TEST, True)
clip('cloche_groups', JAR, GROUP_AT, True, BS.GROUPS, [{g: 1.0 if g == h else 0.0 for g in BS.GROUPS} for h in BS.GROUPS])


# ------------------------------------------------------------------ the glass
def glass_object(K, scale=JK):
    """The jar's glass, the middle of its rim at its own origin. A thin shell, as a real one is: the jar's own model has
    its inner wall facing the wrong way round, which makes it a solid block of glass to a ray. That is the page's look
    for the piece inside it (src/three/piece-glass.js), but seen through a solid block he swells into a bell."""
    import bmesh
    from kit import geo
    prof = [(r * scale, z * scale) for r, z in K._jar_profile()]
    ob = geo.lathe('jar_glass', prof, bpy.context.scene.collection, glass_material(K), segments=K.SEGMENTS)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5 * scale)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    open_, v = sum(not e.is_manifold for e in bm.edges), bm.calc_volume(signed=True) / scale ** 3
    bm.to_mesh(ob.data)
    bm.free()
    R, r, h = K.R_IN + K.WALL, K.R_IN, K.H_WALL
    shell = math.pi * h * (R * R - r * r) + 2 / 3 * math.pi * (R ** 3 - r ** 3)
    assert not open_ and 0.9 * shell < v < 1.2 * shell, f'not a thin closed shell: {open_} open edges, {v:.5f} of glass, {shell:.5f} in the dome'
    print(f'GLASS a shell of {v:.5f} m3 (the dome alone {shell:.5f})', flush=True)
    K.sharpen(ob, 35)
    ob.rotation_mode = 'QUATERNION'
    return ob


def glass_material(K):
    """The jar's own, and it says where it is the first thing seen (the pass 'glass')."""
    m = K.glass()
    n = m.node_tree.nodes.new('ShaderNodeOutputAOV')
    n.aov_name = 'glass'
    n.inputs['Value'].default_value = 1.0
    return m


def place(ob, g, frame):
    """Where the glass is in a frame (None: not in it)."""
    ob.hide_render = ob.hide_viewport = g is None
    ob.keyframe_insert('hide_render', frame=frame)
    ob.keyframe_insert('hide_viewport', frame=frame)
    if g is None:
        return
    ob.location = g['c']
    ob.rotation_quaternion = Matrix(g['R']).to_quaternion()
    ob.keyframe_insert('location', frame=frame)
    ob.keyframe_insert('rotation_quaternion', frame=frame)


def clear_film(sc):
    """What is seen through the glass is the page: see-through in the picture too."""
    sc.render.film_transparent = True
    sc.cycles.film_transparent_glass = True
    vl = sc.view_layers[0]
    if 'glass' not in vl.aovs:
        a = vl.aovs.add()
        a.name, a.type = 'glass', 'VALUE'
        # the room's own dim light by itself: it reaches the camera wherever nothing of him is in the way,
        # however the glass bent it (Cycles calls the background solid once a ray has turned back in the glass)
        vl.lightgroups.add(name='room')
        sc.world.lightgroup = 'room'


def passes(path, sc):
    """Every pass of the picture just rendered: {name: (h, w)} (Blender's own OpenImageIO reads what it wrote)."""
    import OpenImageIO as oiio
    s = sc.render.image_settings
    kept = [(k, getattr(s, k)) for k in ('media_type', 'file_format', 'color_mode', 'color_depth') if hasattr(s, k)]
    if hasattr(s, 'media_type'):
        s.media_type = 'MULTI_LAYER_IMAGE'
    s.file_format = 'OPEN_EXR_MULTILAYER'
    s.color_depth = '16'
    bpy.data.images['Render Result'].save_render(path, scene=sc)
    for k, v in kept:
        setattr(s, k, v)
    f = oiio.ImageInput.open(path)
    out = {}
    while True:
        sp = f.spec()
        a = f.read_image('float')
        out.update({n: a[..., i] for i, n in enumerate(sp.channelnames)})
        if not f.seek_subimage(f.current_subimage() + 1, 0):
            break
    f.close()
    os.remove(path)
    return out


def save_mask(sc, *_):
    """m_####.png beside the frame just written: red, where the glass is the first thing seen; green, how much of
    the empty room is seen there (through the glass or beside him), so that what is left is him."""
    path = sc.render.filepath
    if not MASKS or not os.path.basename(path).startswith('f_'):
        return
    import OpenImageIO as oiio
    p = passes(path + '.passes.exr', sc)
    k = next(n for n in p if 'glass' in n)
    al = next(p[n] for n in p if n.endswith('Combined.A'))
    room = next(p[n] for n in p if 'room' in n and n.endswith('.B'))        # (blue: where he is darkest)
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND').inputs
    room = room / (bg['Color'].default_value[2] * bg['Strength'].default_value) + (1 - al)
    a = (np.clip(np.stack([p[k], room, np.zeros_like(room)], -1), 0, 1) * 255 + 0.5).astype(np.uint8)
    to = os.path.join(os.path.dirname(path), 'm_' + os.path.splitext(os.path.basename(path))[0][2:] + '.png')
    o = oiio.ImageOutput.create(to)
    o.open(to, oiio.ImageSpec(a.shape[1], a.shape[0], 3, 'uint8'))
    o.write_image(a)
    o.close()


MASKS, BOXES, OF = [], [], [1, 1]


def crop(sc, *_):
    """Only this frame's part of the picture is traced (as build_toolkit.py crops: a quarter pixel in)."""
    if not BOXES:
        return
    x, y, w, h = BOXES[min(max(sc.frame_current, 1), len(BOXES)) - 1]
    rw, rh = sc.render.resolution_x, sc.render.resolution_y
    x, y, w, h = (round(v * rw / OF[0]) for v in (x, y, w, h))
    r = sc.render
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = (x + 0.25) / rw, (x + w + 0.25) / rw
    r.border_min_y, r.border_max_y = (rh - y - h + 0.25) / rh, (rh - y + 0.25) / rh


_clip_props = BH.clip_props


def clip_props(spec, link, catcher):
    """The set piece of these clips: the glass, which his lamps don't reach (they would mirror themselves in it)."""
    obs = _clip_props(spec, link, catcher)
    if not spec.get('view_of'):
        return obs
    BOXES[:], OF[:] = spec['boxes'], spec['view_of']
    if crop not in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.append(crop)
    if spec['glass']:
        import pieces._kit as K
        sc = bpy.context.scene
        ob = glass_object(K)
        for f in range(spec['frames']):
            place(ob, spec['fn'](f)['glass'], f + 1)
        alone = bpy.data.collections.new('not_on_the_glass')
        done = set()
        for o in [o for o in bpy.data.objects if o.type == 'LIGHT']:
            c = o.light_linking.receiver_collection or alone
            o.light_linking.receiver_collection = c
            if c.name not in done:
                done.add(c.name)
                c.objects.link(ob)
                next(l for l, q in zip(c.collection_objects, c.objects) if q == ob).light_linking.link_state = 'EXCLUDE'
        clear_film(sc)
        floor = bpy.data.objects.get('stage_floor')     # hidden from the camera, it still showed through the glass: his shadow on it, a dark patch
        if floor:
            floor.visible_transmission = False
        MASKS[:] = [ob]
        if save_mask not in bpy.app.handlers.render_write:
            bpy.app.handlers.render_write.append(save_mask)
        print('GLASS', len(ob.data.vertices), 'points; not lit by', sorted(o.name for o in bpy.data.objects if o.type == 'LIGHT'), 'through', done, flush=True)
    return obs


BH.clip_props = clip_props


def check():
    """The cameras, the crops and the glass, without him (seconds, and no memory to speak of)."""
    from bpy_extras.object_utils import world_to_camera_view
    import pieces._kit as K
    import rig as RG
    sc = BH.reset()
    cam = BH.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam')))
    sc.camera = cam
    rig = RG.build_rig(BH.link)
    ob = glass_object(K)
    for v, names in ((JAR, TEST), (ARROW, ARROW_TEST)):
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = v.w, v.h, 100
        BH.aim(cam, *v.cam[:4])
        cam.data.lens = v.cam[4]
        cam.data.shift_x, cam.data.shift_y = v.shift
        bpy.context.view_layer.update()
        on = lambda p: (lambda q: [round(q.x * v.w, 2), round((1 - q.y) * v.h, 2)])(world_to_camera_view(sc, cam, Vector(p)))
        t = Vector(v.cam[0])
        print('CHECK', v.name, 'frame', v.w, v.h, 'middle at', on(t), 'wanted', [round(-v.box[0] * v.px, 2), round(v.box[1] * v.px, 2)], 'a unit right', on(t + Vector((1, 0, 0))))
        for nm in names:
            fr = v.by[nm]
            for pb in rig.pose.bones:
                pb.rotation_euler = [math.radians(x) for x in fr['rot'].get(pb.name, (0, 0, 0))]
                pb.location = fr['loc'].get(pb.name, (0, 0, 0))
            g = fr.get('glass')
            if g:
                ob.location, ob.rotation_quaternion = g['c'], Matrix(g['R']).to_quaternion()
            bpy.context.view_layer.update()
            ball = on(ob.matrix_world @ Vector((0, 0, (K.H_APEX + K.WALL + 0.026 + math.sqrt(0.052 ** 2 - 0.024 ** 2)) * JK))) if g else None
            print('CHECK', nm, json.dumps(dict({b: on(rig.matrix_world @ rig.pose.bones[b].tail) for b in ('head', 'hand.L', 'hand.R')}, ball=ball, box=fr['box'])))
    for nm in ('cloche', 'arrow', 'cloche_test', 'arrow_test', 'cloche_groups'):
        q = CL.CLIPS[nm]
        s = [q['fn'](f) for f in range(q['frames'])]
        hands = sorted({x['hand_R'] for x in s} | {x['hand_L'] for x in s})
        print('CHECK clip', nm, q['frames'], 'frames;', len(q['boxes']), 'crops; glass in', sum(x['glass'] is not None for x in s), 'lights', {k: x for k, x in s[0]['lights'].items() if x}, 'hands', hands, 'unknown', [h for h in hands if h not in ('fist', 'open') and BD.hand_table(h) is None])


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
