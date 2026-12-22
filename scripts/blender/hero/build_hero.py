"""
The hero: a collectible figure of the site's owner in a velvet display box,
rendered as the scroll-scrubbed frame sequence at the top of the page.

Run headless in Blender 5.2 (scripts/build-hero.mjs does this):

    blender --background --factory-startup --python scripts/blender/hero/build_hero.py -- \
        --stage clay|look|scene|anim|final --out <dir> [--frames a-b] [--samples N] [--res WxH]

Stages
  clay   grey sculpt views of the figure (Workbench), for judging shape
  look   Cycles close-ups of the figure with final materials and light
  scene  Cycles stills of the whole set at key frames
  anim   low-resolution Cycles animatic of the full sequence
  final  the 2560x1440 frame sequence

Everything is built from code on every run: nothing is read from a saved
.blend, so the script is the source of truth. A .blend is written next to the
output for inspection only.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True  # older __pycache__ under scripts/blender/ is tracked

import hashlib
import math
import os
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import body as BD  # noqa: E402
import figure as FG  # noqa: E402
import sdf as S  # noqa: E402
import skin_detail as SD  # noqa: E402
import strands as ST  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
F = np.float32


# ------------------------------------------------------------------ args
def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = {'stage': 'clay', 'out': os.path.join(ROOT, 'build', '3d', 'hero'), 'samples': 0, 'frames': None, 'res': None, 'quality': 'high'}
    i = 0
    while i < len(a):
        k = a[i].lstrip('-')
        out[k] = a[i + 1] if i + 1 < len(a) else True
        i += 2
    out['samples'] = int(out['samples'])
    # Blender saves a relative render path that lacks '//' against the drive
    # root (C:\_source-frames\...), while os.path resolves it against the
    # working folder, so --skip looked in one place and frames went to another.
    out['out'] = os.path.abspath(out['out'])
    return out


# ----------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    return sc


def link(ob, col=None):
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def collection(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in (parent or bpy.context.scene.collection).children:
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def make_mesh(name, verts, quads, normals=None, attrs=None, col=None):
    """A Blender mesh object straight from numpy arrays (fast path)."""
    me = bpy.data.meshes.new(name)
    nv, nf = len(verts), len(quads)
    me.vertices.add(nv)
    me.vertices.foreach_set('co', np.ascontiguousarray(verts, F).ravel())
    me.loops.add(nf * 4)
    me.loops.foreach_set('vertex_index', np.ascontiguousarray(quads, np.int32).ravel())
    me.polygons.add(nf)
    me.polygons.foreach_set('loop_start', np.arange(0, nf * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(nf, bool))
    if normals is not None:
        me.normals_split_custom_set_from_vertices(np.ascontiguousarray(normals, F).reshape(-1, 3))
    if REST['on'] and normals is not None:
        # The rest position and normal, for shaders to read in place of
        # Object coordinates: on a mesh the armature bends, those follow the
        # bent surface and the textures would slide over it.
        attrs = dict(attrs or {}, rest=('POINT', verts), rest_n=('POINT', normals))
    for k, (dom, arr) in (attrs or {}).items():
        arr = np.ascontiguousarray(arr, F)
        if arr.ndim == 1:
            at = me.attributes.new(k, 'FLOAT', dom)
            at.data.foreach_set('value', arr)
        else:
            at = me.attributes.new(k, 'FLOAT_VECTOR', dom)
            at.data.foreach_set('vector', arr.ravel())
    me.validate(clean_customdata=False)
    ob = bpy.data.objects.new(name, me)
    link(ob, col)
    return ob


def add_attrs(ob, attrs):
    """Per-vertex float attributes added to a mesh object."""
    me = ob.data
    for k, arr in attrs.items():
        at = me.attributes.get(k) or me.attributes.new(k, 'FLOAT', 'POINT')
        at.data.foreach_set('value', np.ascontiguousarray(arr, F))
    for k, arr in attrs.items():
        PARTS.get(ob.name, {}).get('attrs', {})[k] = ('POINT', np.asarray(arr, F))


MESH_CACHE = {'dir': None}
REST = {'on': False}   # anim stage: meshes carry their rest position, shaders project textures from it
PARTS = {}   # name -> the meshed part's arrays (v, q, n, attrs), for strands grown over it


def mesh_islands(q, nv):
    """Connected-component label per vertex (min-label hooking with pointer
    jumping, vectorised: a Python union-find over the hair's 670k vertices
    is slow)."""
    e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]]])
    lab = np.arange(nv)
    while True:
        la, lb = lab[e[:, 0]], lab[e[:, 1]]
        m = np.minimum(la, lb)
        new = lab.copy()
        np.minimum.at(new, la, m)
        np.minimum.at(new, lb, m)
        while True:
            j = new[new]
            if np.array_equal(j, new):
                break
            new = j
        new = new[lab]
        if np.array_equal(new, lab):
            return lab
        lab = new


def drop_islands(v, q, n, attrs, min_verts):
    """Remove detached pieces smaller than min_verts (slivers where a layer
    pokes through the skin: a 156-vertex flake of hair cap floated over the
    right brow, look12-16)."""
    lab = mesh_islands(q, len(v))
    _, inv, cnt = np.unique(lab, return_inverse=True, return_counts=True)
    keep = cnt[inv] >= min_verts
    if keep.all():
        return v, q, n, attrs
    idx = np.full(len(v), -1, np.int64)
    idx[keep] = np.arange(keep.sum())
    qk = keep[q].all(1)
    print(f'DROPPED {(~keep).sum()} verts in {len(cnt) - len(np.unique(lab[keep]))} islands')
    return (v[keep], idx[q[qk]], n[keep],
            {k: (dom, arr[keep]) for k, (dom, arr) in (attrs or {}).items()} or None)


def sdf_part(name, fn, box, h, xf=lambda v: v, col=None, attrs_fn=None, cache=False, min_island=0, key=''):
    """Mesh an SDF part and place it. xf maps head units to world space.
    cache=True reuses a mesh saved by an earlier run (--cache <dir>), for
    parts that aren't being changed; delete the file when they are, or pass
    `key` (anything whose repr changes with the part's parameters) and the
    file name carries a hash of it.
    min_island > 0 drops detached pieces with fewer vertices than that."""
    t0 = time.time()
    tag = '_' + hashlib.sha1(repr(key).encode()).hexdigest()[:8] if key else ''
    path = (os.path.join(MESH_CACHE['dir'], f'{name}_{h:g}{"_a" if attrs_fn else ""}{tag}.npz')
            if cache and MESH_CACHE['dir'] else None)
    if path and os.path.exists(path):
        z = np.load(path)
        v, q, n = z['v'], z['q'], z['n']
        attrs = {k[2:]: ('POINT', z[k]) for k in z.files if k.startswith('a_')} or None
        print(f'CACHED {name} from {path}')
    else:
        v, q, n = S.mesh(fn, box[0], box[1], h)
        attrs = attrs_fn(v, n) if attrs_fn else None
        if path:
            os.makedirs(MESH_CACHE['dir'], exist_ok=True)
            np.savez(path, v=v, q=q, n=n, **{'a_' + k: arr for k, (_, arr) in (attrs or {}).items()})
    if min_island:
        v, q, n, attrs = drop_islands(v, q, n, attrs, min_island)
    ob = make_mesh(name, xf(v), q, n, attrs, col)
    PARTS[name] = {'v': xf(v).astype(F), 'q': q, 'n': n.astype(F), 'attrs': attrs or {}}
    print(f'MESHED {name}: {len(v)} verts, {len(q)} quads in {time.time() - t0:.1f}s')
    return ob


# ------------------------------------------------------------ clay stage
def clay_views(sc, out, target, dist, views, res=900, lens=100):
    """Workbench renders from several angles; returns the files written."""
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'MATCAP'
    sh.studio_light = 'clay_studio.exr'
    if sh.color_type != 'OBJECT':
        sh.color_type = 'SINGLE'
    sh.single_color = (0.82, 0.66, 0.56)
    sh.show_cavity = True
    sh.cavity_type = 'WORLD'
    sh.cavity_ridge_factor = 1.0
    sh.cavity_valley_factor = 1.0
    sc.display.render_aa = '16'
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.world = sc.world or bpy.data.worlds.new('World')
    cam_d = bpy.data.cameras.new('clay')
    cam_d.lens = lens
    cam = link(bpy.data.objects.new('clay', cam_d))
    sc.camera = cam
    files = []
    tgt = Vector(target)
    for name, (az, el) in views.items():
        a, e = math.radians(az), math.radians(el)
        # az 0 = in front (-Y), positive az swings round to the figure's left (+X)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        cam.location = tgt + d * dist
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        f = os.path.join(out, f'clay_{name}.png')
        sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        files.append(f)
        print(f'RENDERED {f}')
    return files


def eye_cap(side, half_angle, lift, gaze=(0.0, -1.0, 0.0)):
    """A thin cap laid on the eyeball's surface (over the cornea's dome), for
    clay views (iris, pupil)."""
    c = FG.eyeball_center(side)
    g = S.normalize(gaze)
    ca = F(math.cos(math.radians(half_angle)))

    def fn(p):
        q = p - c
        r = S.length(q)
        sh = np.abs(FG.eyeball(p, side, gaze) - F(lift)) - F(0.004)
        cone = (r * ca - q @ g) / F(1.0 + 1e-6)
        return np.maximum(sh, cone)

    lo = c - (FG.EYE_R + 0.05)
    hi = c + (FG.EYE_R + 0.05)
    return fn, (lo, hi)


def stage_clay(a):
    sc = reset()
    out = a['out']
    os.makedirs(out, exist_ok=True)
    build_head_clay(float(a.get('h', 0.0075)), with_hair=bool(a.get('hair')))
    sc.display.shading.color_type = 'OBJECT'
    if a.get('body'):
        BD.configure(a.get('torso'), a.get('legs'))
        build_body(float(a.get('bh', 0.008)))
        clay_views(sc, out, *fig_frame(), FIG_VIEWS)
        # Close views of the parts the whole-figure views are too small for:
        # the figure's left hand and cuff, the shoes, the shoulders and collar.
        hw = BD.hand_wrist()
        clay_views(sc, out, (float(hw[0]), float(hw[1]), float(hw[2]) - 0.15), 4.2, {'fig_hand': (25, 4), 'fig_hand_side': (80, 4)})
        clay_views(sc, out, (0.0, -0.2, BD.Z_SOLE + 0.2), 5.0, {'fig_shoes': (20, 14), 'fig_shoes_side': (90, 6)})
        clay_views(sc, out, (0.0, -0.1, -1.55), 6.0, {'fig_shoulders': (0, 8), 'fig_shoulders_back': (180, 8)})
        if a.get('views') == 'body':
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'clay.blend'))
            return
    views = {
        'front': (0, 4), 'q34': (35, 6), 'profile': (90, 2), 'q34low': (-30, -12), 'back34': (150, 10), 'top': (20, 45),
    }
    clay_views(sc, out, (0, -0.1, -0.15), 9.5, views)
    close = {'face': (8, 3), 'face34': (32, 5)}
    clay_views(sc, out, (0, -0.4, -0.25), 6.0, close)
    # The figure's left eye, close (on the right of the front view).
    clay_views(sc, out, tuple(FG.eyeball_center(1) + np.array([0.0, -0.15, 0.05])), 2.6, {'eye': (12, 4), 'eyeside': (70, 2)})
    # The figure's left mouth corner, close: it must close as a rounded knot.
    clay_views(sc, out, (0.17, -0.78, -0.52), 2.6, {'mouth': (18, 4), 'mouthside': (55, -4)})
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'clay.blend'))


def skin_key():
    """What the skin mesh depends on that changed since the cache began (the
    lids), so a change re-meshes it instead of serving the old file."""
    return ('lids', FG.LID_T, FG.LID_GAP, FG.LIDS_K, FG.LID_BEAD, FG.LID_BEAD_OUT, FG.LID_BEAD_K, FG.LID_REST,
            FG.LID_KNOT, FG.LID_EDGE, FG.LID_RAMP, FG.LID_CUT_K, sorted(FG.EYE_OPEN.items()),
            ('lips', sorted(FG.LIP_SHAPE.items())))


def build_head_clay(h, with_hair=False):
    """Skin, teeth, eyeballs and iris/pupil caps for the clay and match stages."""
    sk = sdf_part('skin', FG.skin, FG.SKIN_BOX, h, cache=True, key=skin_key())
    sk.color = (0.82, 0.66, 0.56, 1)
    th = sdf_part('teeth', FG.teeth, FG.TEETH_BOX, 0.003)
    th.color = (0.96, 0.95, 0.92, 1)
    parts = {'skin': sk, 'teeth': th, 'eyes': []}
    for side in (1, -1):
        c = FG.eyeball_center(side)
        eb = sdf_part(f'eyeball_{side}', lambda p, s=side: FG.eyeball(p, s),
                      (c - (FG.EYE_R + 0.04), c + (FG.EYE_R + 0.04)), 0.003)
        eb.color = (0.95, 0.93, 0.9, 1)
        parts['eyes'].append(eb)
        for nm, ang, lift, col in (('iris', FG.IRIS_DEG, 0.0, (0.22, 0.12, 0.07, 1)), ('pupil', FG.PUPIL_DEG, 0.003, (0.02, 0.02, 0.02, 1))):
            fn, box = eye_cap(side, ang, lift)
            ob = sdf_part(f'{nm}_{side}', fn, box, 0.003)
            ob.color = col
            parts['eyes'].append(ob)
    if with_hair:
        dark = (0.16, 0.12, 0.10, 1)
        parts['hair'] = []
        for nm, fn, box, hh in (('hair', FG.hair, FG.HAIR_BOX, h), ('brows', FG.brows, FG.BROW_BOX, 0.004),
                                ('moustache', FG.moustache, FG.STACHE_BOX, 0.004), ('goatee', FG.goatee, FG.GOATEE_BOX, 0.005)):
            ob = sdf_part(nm, fn, box, hh)
            ob.color = dark
            parts['hair'].append(ob)
    return parts


BODY_CLAY = {'sweater': (0.42, 0.10, 0.14, 1), 'hands': (0.82, 0.66, 0.56, 1), 'trousers': (0.16, 0.16, 0.18, 1),
             'shoes': (0.07, 0.06, 0.06, 1)}
HAIR_TOP = 1.25


def fig_frame():
    """Camera target and distance for the whole figure, hair top to soles
    (the soles move with body.configure)."""
    return (0.0, -0.10, (HAIR_TOP + BD.Z_SOLE) * 0.5), 19.0 * (HAIR_TOP - BD.Z_SOLE) / 4.96

FIG_VIEWS = {'fig_front': (0, 3), 'fig_q34': (35, 6), 'fig_side': (90, 2), 'fig_back34': (150, 8), 'fig_back': (180, 6),
             'fig_q34r': (-35, 6)}


def build_body(h, mats=None):
    """The body's SDF parts (body.py). mats: part name -> material (look);
    without, the parts get clay colours."""
    obs = {}
    for nm, (fn, box) in BD.PARTS.items():
        # The hands finer when detailed: the nail folds and knuckles are a
        # few thousandths, under the 0.0036 of h * 0.6.
        hh = (h * (0.4 if BD.HAND_DETAIL else 0.6)) if nm == 'hands' else h
        afn = None
        if mats and BD.attrs(nm, np.zeros((1, 3), F), np.zeros((1, 3), F)):
            afn = lambda v, n, nm=nm: {k: ('POINT', x) for k, x in BD.attrs(nm, v, n).items()}
        ob = sdf_part(nm, fn, box, hh, cache=True, key=BD.key() + BD.hand_key() if nm == 'hands' else BD.key(), attrs_fn=afn)
        if mats:
            ob.data.materials.append(mats[nm])
        else:
            ob.color = BODY_CLAY[nm]
        obs[nm] = ob
    return obs


def stage_match(a):
    """Render the head from the camera of each reference view (ref_views.json)
    as clay and as a skin mask, and record where the model's landmarks land
    on screen, for match_ref.py to overlay on the original frames."""
    import json
    from bpy_extras.object_utils import world_to_camera_view

    sc = reset()
    out = a['out']
    os.makedirs(out, exist_ok=True)
    views = json.load(open(os.path.join(HERE, 'ref_views.json')))['views']
    only = a.get('views')
    if only:
        views = {k: v for k, v in views.items() if k in only.split(',')}
    parts = build_head_clay(float(a.get('h', 0.008)), with_hair=bool(a.get('hair')))
    lm = FG.landmarks()

    def aim_eyes(yaw, pitch):
        # The eyeball, iris and pupil turn together about the eyeball centre
        # (exact: the eyeball is a sphere with the cornea's dome on its axis).
        rot = Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(-pitch), 4, 'X')
        for ob in parts['eyes']:
            c = Vector(tuple(float(x) for x in FG.eyeball_center(-1 if ob.name.endswith('_-1') else 1)))
            ob.matrix_world = Matrix.Translation(c) @ rot @ Matrix.Translation(-c)

    res = int(a.get('size', 2048))
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.render_aa = '16'
    sc.world = sc.world or bpy.data.worlds.new('World')
    sc.world.color = (0.03, 0.03, 0.035)
    cam_d = bpy.data.cameras.new('match')
    cam_d.lens = 85
    cam = link(bpy.data.objects.new('match', cam_d))
    sc.camera = cam
    tgt = Vector((0.0, -0.25, -0.25))
    dist = float(a.get('dist', 8.2))
    sh = sc.display.shading
    report = {}
    for name, v in views.items():
        az, el = math.radians(v['az']), math.radians(v['el'])
        d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
        cam.location = tgt + d * dist
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        aim_eyes(*v.get('gaze', (0.0, 0.0)))
        bpy.context.view_layer.update()

        # Clay: matcap, object colours.
        sh.light = 'MATCAP'
        sh.studio_light = 'clay_studio.exr'
        sh.color_type = 'OBJECT'
        sh.show_cavity = True
        sh.cavity_type = 'WORLD'
        sc.render.film_transparent = False
        sc.render.filepath = os.path.join(out, f'match_{name}_clay.png')
        bpy.ops.render.render(write_still=True)

        # Mask: flat white skin, green hair (head hair, brows, beard), everything
        # else black, transparent background.
        keep = {ob.name: tuple(ob.color) for ob in bpy.data.objects if ob.type == 'MESH'}
        hair_names = {ob.name for ob in parts.get('hair', [])}
        for ob in bpy.data.objects:
            if ob.type == 'MESH':
                ob.color = (1, 1, 1, 1) if ob.name == 'skin' else (0, 1, 0, 1) if ob.name in hair_names else (0, 0, 0, 1)
        sh.light = 'FLAT'
        sh.show_cavity = False
        sc.render.film_transparent = True
        sc.render.filepath = os.path.join(out, f'match_{name}_mask.png')
        bpy.ops.render.render(write_still=True)
        for ob in bpy.data.objects:
            if ob.name in keep:
                ob.color = keep[ob.name]

        def screen(p):
            c = world_to_camera_view(sc, cam, Vector(tuple(float(x) for x in p)))
            return [c.x * res, (1.0 - c.y) * res]

        pts = {k: screen(p) for k, p in lm.items()}
        # The camera's right and up axes through the target, on screen, so
        # match_ref.py can measure the overlays in head units.
        rgt = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
        up = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
        pts['_frame'] = {'origin': screen(tgt), 'ex': screen(tgt + rgt), 'ey': screen(tgt + up),
                         'r': list(rgt), 'u': list(up), 'tgt': list(tgt)}
        report[name] = pts
        print(f'RENDERED match {name}')
    with open(os.path.join(out, 'match_landmarks.json'), 'w') as f:
        json.dump(report, f, indent=1)


# ------------------------------------------------------------ look stage
# First pass: the head only (no hair yet), to judge the eyes' materials. The
# eye is built the way stylised film eyes are: an opaque ball painted with the
# white, the iris and the pupil, inside a clear shell (the cornea mesh, which
# carries the dome over the iris). The shell refracts the iris and reflects the
# lights; those reflections are the catchlights.
def cycles(sc, samples, res):
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        (getattr(prefs, 'refresh_devices', None) or prefs.get_devices)()
        if any(d.type == kind for d in prefs.devices):
            break
    for d in prefs.devices:
        d.use = d.type != 'CPU'
    sc.cycles.device = 'GPU' if any(d.use for d in prefs.devices) else 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.view_settings.view_transform = 'AgX'
    # Punchy: the original is saturated (salmon key, blue-violet shadow), and
    # Medium High Contrast washed the key to beige (look9).
    for look in ('AgX - Punchy', 'Punchy', 'AgX - Medium High Contrast', 'Medium High Contrast'):
        try:
            sc.view_settings.look = look
            break
        except TypeError:
            pass
    print(f'CYCLES on {sc.cycles.device} ({prefs.compute_device_type})')


def node_material(name):
    m = bpy.data.materials.new(name)
    if hasattr(m, 'use_nodes'):
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m, nt, bsdf, out


def set_inputs(node, **kw):
    for k, v in kw.items():
        node.inputs[k.replace('_', ' ')].default_value = v


SKIN_TILE = 0.45   # head units the relief tile spans (~5 cm on a real head: the plateaus come out ~0.5 mm across)


def skin_relief_image(n=2048):
    """The skin_detail height tile as a Blender image (non-colour data),
    cached as .npy in the mesh cache dir."""
    path = os.path.join(MESH_CACHE['dir'], f'skin_relief_{n}.npy') if MESH_CACHE['dir'] else None
    if path and os.path.exists(path):
        h = np.load(path).astype(F)
    else:
        t0 = time.time()
        h = SD.micro_relief(n)
        print(f'RELIEF {n}px in {time.time() - t0:.1f}s')
        if path:
            np.save(path, h.astype(np.float16))
    img = bpy.data.images.new('skin_relief', n, n, float_buffer=True, is_data=True)
    rgba = np.ones((n, n, 4), F)
    rgba[..., :3] = h[..., None]
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


def obj_coords(N):
    """Texture coordinates fixed to the surface: Object coordinates, or in
    the anim stage the stored rest position (REST)."""
    if REST['on']:
        a = N.new('ShaderNodeAttribute')
        a.attribute_type = 'GEOMETRY'
        a.attribute_name = 'rest'
        return a.outputs['Vector']
    return N.new('ShaderNodeTexCoord').outputs['Object']


def _mix_rgba(N, L, fac, a, b):
    m = N.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    L.new(fac, m.inputs[0])
    ins = [s for s in m.inputs if s.type == 'RGBA']
    L.new(a, ins[0])
    L.new(b, ins[1])
    return [s for s in m.outputs if s.type == 'RGBA'][0]


def image_box_rest(N, L, coords, img, tile, blend):
    """Box projection by hand, blended on the rest normal: Blender's own box
    projection blends on the posed normal, so on a turning arm the knit would
    jump from one projection to another mid-move."""
    sc = N.new('ShaderNodeVectorMath')
    sc.operation = 'SCALE'
    L.new(coords, sc.inputs[0])
    sc.inputs['Scale'].default_value = 1.0 / tile
    xyz = N.new('ShaderNodeSeparateXYZ')
    L.new(sc.outputs['Vector'], xyz.inputs[0])
    rn = N.new('ShaderNodeAttribute')
    rn.attribute_type = 'GEOMETRY'
    rn.attribute_name = 'rest_n'
    nn = N.new('ShaderNodeSeparateXYZ')
    L.new(rn.outputs['Vector'], nn.inputs[0])
    k = max(2.0, 1.6 / max(blend, 0.05))
    ws = []
    for i in range(3):
        ab = N.new('ShaderNodeMath')
        ab.operation = 'ABSOLUTE'
        L.new(nn.outputs[i], ab.inputs[0])
        pw = N.new('ShaderNodeMath')
        pw.operation = 'POWER'
        L.new(ab.outputs[0], pw.inputs[0])
        pw.inputs[1].default_value = k
        ws.append(pw.outputs[0])
    cols = []
    for u, v in ((1, 2), (0, 2), (0, 1)):          # projected along x, y, z
        cb = N.new('ShaderNodeCombineXYZ')
        L.new(xyz.outputs[u], cb.inputs[0])
        L.new(xyz.outputs[v], cb.inputs[1])
        tex = N.new('ShaderNodeTexImage')
        tex.image = img
        tex.interpolation = 'Cubic'
        L.new(cb.outputs[0], tex.inputs['Vector'])
        cols.append(tex.outputs['Color'])

    def add(a, b):
        n = N.new('ShaderNodeMath')
        n.operation = 'ADD'
        L.new(a, n.inputs[0])
        L.new(b, n.inputs[1])
        return n.outputs[0]

    def div(a, b):
        n = N.new('ShaderNodeMath')
        n.operation = 'DIVIDE'
        L.new(a, n.inputs[0])
        L.new(b, n.inputs[1])
        return n.outputs[0]

    s01 = add(ws[0], ws[1])
    c = _mix_rgba(N, L, div(ws[1], s01), cols[0], cols[1])
    c = _mix_rgba(N, L, div(ws[2], add(s01, ws[2])), c, cols[2])
    return c


def image_box(N, L, coords, img, tile, blend=0.3):
    """Image texture box-projected on `coords` (scaled so the image spans
    `tile` units); returns its colour output as a float."""
    if REST['on']:
        return image_box_rest(N, L, coords, img, tile, blend)
    sc = N.new('ShaderNodeVectorMath')
    sc.operation = 'SCALE'
    L.new(coords, sc.inputs[0])
    sc.inputs['Scale'].default_value = 1.0 / tile
    tex = N.new('ShaderNodeTexImage')
    tex.image = img
    tex.projection = 'BOX'
    tex.projection_blend = blend
    tex.interpolation = 'Cubic'
    L.new(sc.outputs['Vector'], tex.inputs['Vector'])
    return tex.outputs['Color']


def mat_skin_preview():
    m, nt, b, _ = node_material('skin_preview')
    set_inputs(b, Base_Color=(0.80, 0.48, 0.37, 1), Roughness=0.42, Subsurface_Weight=0.25,
               Subsurface_Radius=(1.0, 0.35, 0.2), Subsurface_Scale=0.04)
    return m


def mat_skin(lips_real=True, hands=False, name='skin'):
    """Skin that reads as skin, not plastic (look stage). What made the preview
    plastic: one flat colour, one roughness and a quarter-strength subsurface.
      - Subsurface at full weight (random walk, skin mode): light enters, goes
        red under the surface and comes out softened; the ears and nose glow.
        Radius red > green > blue as in skin; scale in head units (1 unit is
        ~0.115 m on a real head, so 0.035 is a ~4 mm red mean free path).
      - Colour zones from figure.skin_masks (mesh attributes): a warm flush on
        the nose tip, cheeks and ears, redder lips, crease darkening, and a
        low-frequency mottle so no patch is one flat colour.
      - Two specular lobes: a broad base (roughness ~0.5, lower in the T-zone
        and on the lips) and a thin coat for the oily sheen, plus a soft sheen
        for the peach fuzz that catches the rim light.
      - Micro relief: pores (Voronoi) and fine noise in a bump, so the
        highlights break up instead of sliding like on a polished toy.
    hands=True: the hands' skin (body.hand_attrs per vertex): nails, knuckle
    wrinkles and colour, pinker fingertips, a lighter palm (hand_nodes)."""
    m, nt, b, _ = node_material(name)
    N, L = nt.nodes, nt.links

    def attr(name):
        a = N.new('ShaderNodeAttribute')
        a.attribute_type = 'GEOMETRY'
        a.attribute_name = name
        return a.outputs['Fac']

    def math(op, a, bb=None, clamp=False):
        n = N.new('ShaderNodeMath')
        n.operation = op
        n.use_clamp = clamp
        for i, src in enumerate((a, bb)):
            if src is None:
                continue
            if isinstance(src, (int, float)):
                n.inputs[i].default_value = src
            else:
                L.new(src, n.inputs[i])
        return n.outputs[0]

    def rgba(socks, name):
        return next(sk for sk in socks if sk.name == name and sk.type == 'RGBA')

    def mix(a, bcol, fac, blend='MIX'):
        n = N.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        n.blend_type = blend
        for sock, src in ((rgba(n.inputs, 'A'), a), (rgba(n.inputs, 'B'), bcol)):
            if isinstance(src, tuple):
                sock.default_value = (*src, 1.0)
            else:
                L.new(src, sock)
        if isinstance(fac, (int, float)):
            n.inputs['Factor'].default_value = fac
        else:
            L.new(fac, n.inputs['Factor'])
        return rgba(n.outputs, 'Result')

    flush, shine, lips, opn = attr('flush'), attr('shine'), attr('lips'), attr('open')
    tc = obj_coords(N)

    def noise(scale, detail, rough=0.5):
        n = N.new('ShaderNodeTexNoise')
        L.new(tc, n.inputs['Vector'])
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        return n.outputs['Fac']

    # Colour: base, flushed zones, lips, mottle, creases.
    col = mix((0.74, 0.37, 0.24), (0.86, 0.21, 0.15), math('MULTIPLY', flush, 0.75))
    if lips_real:
        # Real lips (lip_nodes): their own colour inside a crisp vermilion
        # border, lip lines, a wet sheen. The soft 'lips' mask only tinted
        # the roll a little redder, so it read as more of the face's skin.
        verm = attr('vermilion')
        lip_col, lip_rough, lip_height, groove = lip_nodes(N, L, math, mix, attr, verm)
        col = mix(col, lip_col, verm)
    else:
        col = mix(col, (0.52, 0.15, 0.13), math('MULTIPLY', lips, 0.85))
    mottle = noise(3.5, 4.0)
    col = mix(col, (0.74, 0.33, 0.27), math('MULTIPLY', math('SUBTRACT', mottle, 0.45, clamp=True), 0.5))
    # Squared so only real creases darken (the cheek valley under the eye
    # read as a smudge at full strength: look8).
    crease = math('POWER', math('SUBTRACT', 1.0, opn, clamp=True), 2.0)
    crease = math('MULTIPLY', crease, 0.6, clamp=True)
    col = mix(col, (0.45, 0.17, 0.14), crease, 'MULTIPLY')
    # Hair-coloured scalp under a downloaded haircut's strands ('scalp' is
    # written by build_hair_asset; absent, it reads 0), so gaps between
    # strands at the hairline show dark scalp, not bare skin.
    col = mix(col, (0.030, 0.019, 0.014), attr('scalp'))
    # Beard shadow ('beard', build_strands): a cool grey, as stubble under
    # skin looks. Mixed toward the scalp's warm brown, half-shaded skin under
    # the warm key went orange between the goatee's hairs (goatee_top10).
    col = mix(col, (0.10, 0.085, 0.10), attr('beard'))
    if hands:
        hn = hand_nodes(N, L, math, mix, attr, tc)
        col = hn['color'](col)
    L.new(col, b.inputs['Base Color'])

    # Roughness: broad lobe, glossier T-zone and lips, rougher in creases, fine break-up.
    micro = noise(140.0, 6.0, 0.6)
    # Base lobe broad and soft (0.44 read as wet plastic glare: look9); the
    # coat, broken up by the pores, carries the crisp highlight.
    r = math('SUBTRACT', 0.50, math('MULTIPLY', shine, 0.14))
    if not lips_real:
        r = math('SUBTRACT', r, math('MULTIPLY', lips, 0.17))
    r = math('ADD', r, math('MULTIPLY', crease, 0.10))
    r = math('ADD', r, math('MULTIPLY', math('SUBTRACT', micro, 0.5), 0.10), clamp=True)
    L.new(r, b.inputs['Roughness'])

    # Micro relief: the skin_detail tile (plateaus, grooves, pores), box-
    # projected in object space (no UVs), plus a little fine noise. Pores
    # and grooves are a touch rougher than the plateau tops. Strength falls
    # on the lips, which are smooth.
    # (The hands: the same skin at a finer grain. They are small for the
    # head they go with, and at the face's tile the back of the hand read as
    # crackled leather: r7 c1.)
    relief = image_box(N, L, tc, skin_relief_image(), SKIN_TILE * (0.5 if hands else 1.0))
    r = math('ADD', r, math('MULTIPLY', math('SUBTRACT', 1.0, relief), 0.08), clamp=True)
    height = math('ADD', relief, math('MULTIPLY', noise(70.0, 8.0, 0.55), 0.25))
    bump = N.new('ShaderNodeBump')
    if lips_real:
        # On the lips: no pores, their own roughness, and the lip lines in
        # the bump (the coat shares it, so the wet highlight breaks into
        # vertical streaks as on real lips).
        r = mix_f(N, L, r, lip_rough, verm)
        height = mix_f(N, L, height, lip_height, verm)
        bump.inputs['Strength'].default_value = 0.6
    else:
        L.new(math('MULTIPLY', 0.6, math('SUBTRACT', 1.0, math('MULTIPLY', lips, 0.7))), bump.inputs['Strength'])
    if hands:
        r, height = hn['rough'](r), hn['height'](height)
    L.new(r, b.inputs['Roughness'])
    bump.inputs['Distance'].default_value = 0.0010
    L.new(height, bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    L.new(bump.outputs['Normal'], b.inputs['Coat Normal'])

    for meth in ('RANDOM_WALK_SKIN', 'RANDOM_WALK'):
        try:
            b.subsurface_method = meth
            break
        except TypeError:
            continue
    # Scale 0.035 (~4 mm) blurred every form like frosted wax (look8); 0.018
    # keeps the glow in the ears and nose but lets the shading stay crisp.
    set_inputs(b, Subsurface_Weight=1.0, Subsurface_Radius=(1.0, 0.35, 0.2), Subsurface_Scale=0.018,
               Subsurface_IOR=1.40, Subsurface_Anisotropy=0.8, Specular_IOR_Level=0.5,
               Coat_Weight=0.16, Coat_Roughness=0.27, Coat_IOR=1.45,
               Sheen_Weight=0.25, Sheen_Roughness=0.5, Sheen_Tint=(1.0, 0.82, 0.72, 1.0))
    if lips_real:
        # A thin wet film on the lips: a stronger, tighter coat, wettest
        # toward the opening; no peach-fuzz sheen there.
        wet = math('SUBTRACT', 1.0, smooth(N, L, attr('lip_v'), 0.15, 0.7))
        # (Coat 0.38-0.58 at roughness 0.12 read as lip gloss: r5 g1.)
        L.new(math('ADD', 0.16, math('MULTIPLY', verm, math('ADD', 0.08, math('MULTIPLY', wet, 0.14)))), b.inputs['Coat Weight'])
        L.new(math('SUBTRACT', 0.27, math('MULTIPLY', verm, 0.08)), b.inputs['Coat Roughness'])
        L.new(math('MULTIPLY', 0.25, math('SUBTRACT', 1.0, verm)), b.inputs['Sheen Weight'])
    if hands:
        hn['finish'](b)
    return m


def hand_nodes(N, L, math, mix, attr, tc):
    """The premium hand's shading, as functions that fold into mat_skin's
    colour, roughness, height and finish (attributes from body.hand_attrs).
    Real hands: the knuckles a little redder and darker with the skin
    bunched in fine lines across their backs; the fingertips pink (blood
    near the surface); the palm lighter, less pigmented; nails pink where
    the bed shows through, a pale lunula at the base, a whiter free edge,
    smooth and glossier than skin with faint lengthwise ridges."""
    knk, tip, palm = attr('knuckle'), attr('tip'), attr('palm')
    nail, nu, nv = attr('nail'), attr('nail_u'), attr('nail_v')
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc, sep.inputs['Vector'])

    def bands(x, scale, distortion, detail=2.0):
        comb = N.new('ShaderNodeCombineXYZ')
        L.new(x, comb.inputs['X'])
        L.new(sep.outputs['Y'], comb.inputs['Y'])
        L.new(sep.outputs['Z'], comb.inputs['Z'])
        w = N.new('ShaderNodeTexWave')
        w.wave_type, w.bands_direction = 'BANDS', 'X'
        L.new(comb.outputs['Vector'], w.inputs['Vector'])
        w.inputs['Scale'].default_value = scale
        w.inputs['Distortion'].default_value = distortion
        w.inputs['Detail'].default_value = detail
        return w.outputs['Fac']

    # Wrinkle lines ~0.009 apart across the joint (wr_s, hand units), each
    # a thin groove that wanders a little; strongest over the joint.
    lines = smooth(N, L, bands(attr('wr_s'), HAND_WRINKLE, 1.6), 0.72, 1.0)
    lines = math('MULTIPLY', lines, smooth(N, L, knk, 0.15, 0.8))
    # Flexion creases inside each bend: fewer, deeper lines (fl_s).
    flex = math('MULTIPLY', smooth(N, L, bands(attr('fl_s'), HAND_FLEX, 0.8), 0.80, 1.0), smooth(N, L, attr('flex'), 0.2, 0.8))
    ridges = bands(math('MULTIPLY', nv, 1.0), 1.9, 0.4)

    def color(col):
        col = mix(col, (0.60, 0.25, 0.19), math('MULTIPLY', knk, 0.40))
        col = mix(col, (0.86, 0.29, 0.23), math('MULTIPLY', tip, 0.45))
        col = mix(col, (0.80, 0.48, 0.35), math('MULTIPLY', palm, 0.5))
        col = mix(col, (0.48, 0.19, 0.15), math('MULTIPLY', lines, 0.35))
        col = mix(col, (0.40, 0.14, 0.11), math('MULTIPLY', flex, 0.55))
        # The nail is translucent: the skin's own colour, pinker where the
        # bed shows through, a small pale lunula, a thin whiter free edge.
        # (A set pale colour read as a stuck-on tab: r7 c1.)
        nc = mix(col, (0.80, 0.36, 0.31), 0.45)
        nc = mix(nc, (0.86, 0.60, 0.52), math('MULTIPLY', math('SUBTRACT', 1.0, smooth(N, L, nu, 0.04, 0.17)), 0.7))
        nc = mix(nc, (0.90, 0.80, 0.70), math('MULTIPLY', smooth(N, L, nu, 0.88, 0.99), 0.8))
        return mix(col, nc, smooth(N, L, nail, 0.1, 0.9))

    def rough(r):
        r = math('ADD', r, math('MULTIPLY', lines, 0.08))
        return mix_f(N, L, r, 0.20, nail)

    def height(h):
        h = math('SUBTRACT', h, math('MULTIPLY', lines, 0.9))
        h = math('SUBTRACT', h, math('MULTIPLY', flex, 1.4))
        return mix_f(N, L, h, math('ADD', 0.5, math('MULTIPLY', ridges, 0.12)), nail)

    def finish(b):
        L.new(math('ADD', 0.16, math('MULTIPLY', nail, 0.40)), b.inputs['Coat Weight'])
        L.new(math('SUBTRACT', 0.27, math('MULTIPLY', nail, 0.17)), b.inputs['Coat Roughness'])
        L.new(math('MULTIPLY', 0.25, math('SUBTRACT', 1.0, nail)), b.inputs['Sheen Weight'])

    return {'color': color, 'rough': rough, 'height': height, 'finish': finish}


HAND_WRINKLE = 33.0     # wave scale: 2pi / (20 * 33) ~ 0.0095 hand units between wrinkle lines
HAND_FLEX = 24.0        # ~0.013 between the flexion creases' lines


def mix_f(N, L, a, bb, fac):
    """Float mix a -> bb by fac (node sockets or numbers)."""
    n = N.new('ShaderNodeMix')
    n.data_type = 'FLOAT'
    fl = [sk for sk in n.inputs if sk.type == 'VALUE']    # Factor, A, B (the float ones)
    for sock, src in zip(fl[:3], (fac, a, bb)):
        if isinstance(src, (int, float)):
            sock.default_value = src
        else:
            L.new(src, sock)
    return n.outputs[0]


def smooth(N, L, v, lo, hi, to=(0.0, 1.0)):
    """smoothstep(lo, hi, v) (Map Range, smoothstep interpolation)."""
    n = N.new('ShaderNodeMapRange')
    n.interpolation_type = 'SMOOTHSTEP'
    n.clamp = True
    L.new(v, n.inputs['Value'])
    n.inputs['From Min'].default_value = lo
    n.inputs['From Max'].default_value = hi
    n.inputs['To Min'].default_value = to[0]
    n.inputs['To Max'].default_value = to[1]
    return n.outputs['Result']


# Lip colours (linear) for this warm tan skin, read off photos of natural,
# unpainted lips (Wikimedia Commons "Close up man lips"): a muted rose
# darker and cooler than the skin round it, the upper lip darker than the
# lower (it faces down), deeper red and wet toward the opening, lightest
# across the front of the lower lip.
LIP_LOWER = (0.43, 0.14, 0.12)
LIP_UPPER = (0.28, 0.08, 0.075)
LIP_INNER = (0.24, 0.045, 0.050)
LIP_LIGHT = (0.52, 0.20, 0.18)
LIP_LINES = 4.7      # Wave Texture scale for the lip lines along s: ~30 across the mouth (one every ~1.5 mm)


def lip_nodes(N, L, math, mix, attr, verm):
    """The lips' colour, roughness, bump height and lip-line groove for
    mat_skin, from figure.lip_masks' attributes (lip_s along the mouth,
    lip_v across each lip from the opening to the border, lip_up).
    Lip lines: the fine vertical furrows of the vermilion, one every
    1-2 mm, running across the lip from the opening to the border, deepest
    in the middle of the lip and fading at both edges, irregular in depth
    and wavering along their length. Two Wave Texture band sets along lip_s
    (a coarse one and a finer, fainter one) with noise distortion give
    that."""
    ls, lv, lu = attr('lip_s'), attr('lip_v'), attr('lip_up')
    vec = N.new('ShaderNodeCombineXYZ')
    L.new(ls, vec.inputs['X'])
    L.new(math('MULTIPLY', lv, 0.25), vec.inputs['Y'])
    L.new(math('MULTIPLY', lu, 3.0), vec.inputs['Z'])

    def lines(scale, dist, seed_z, lo):
        w = N.new('ShaderNodeTexWave')
        w.wave_type = 'BANDS'
        w.bands_direction = 'X'
        w.wave_profile = 'SIN'
        L.new(vec.outputs['Vector'], w.inputs['Vector'])
        w.inputs['Scale'].default_value = scale
        w.inputs['Distortion'].default_value = dist
        w.inputs['Detail'].default_value = 3.0
        w.inputs['Detail Scale'].default_value = 1.5
        w.inputs['Phase Offset'].default_value = seed_z
        return smooth(N, L, w.outputs['Fac'], lo, 1.0)

    # (Distortion 4 and 6 wiggled the lines like crinkled film: r5 g1.)
    g = math('ADD', lines(LIP_LINES, 2.0, 0.0, 0.72), math('MULTIPLY', lines(LIP_LINES * 2.3, 3.0, 1.7, 0.8), 0.45))
    # Deeper in some lines than others (noise along s), fading at the
    # opening and at the border.
    vary = N.new('ShaderNodeTexNoise')
    L.new(vec.outputs['Vector'], vary.inputs['Vector'])
    vary.inputs['Scale'].default_value = 9.0
    vary.inputs['Detail'].default_value = 2.0
    fade = math('MULTIPLY', smooth(N, L, lv, 0.04, 0.3), math('SUBTRACT', 1.0, smooth(N, L, lv, 0.78, 1.0)))
    groove = math('MULTIPLY', g, math('MULTIPLY', fade, smooth(N, L, vary.outputs['Fac'], 0.3, 0.7, (0.35, 1.0))), clamp=True)

    col = mix(LIP_LOWER, LIP_UPPER, lu)
    inner = math('SUBTRACT', 1.0, smooth(N, L, lv, 0.0, 0.35))
    col = mix(col, LIP_INNER, math('MULTIPLY', inner, 0.75))
    # Light across the front of the lower lip (a bell round lip_v 0.55).
    bell = math('MULTIPLY', smooth(N, L, lv, 0.25, 0.55), math('SUBTRACT', 1.0, smooth(N, L, lv, 0.6, 0.9)))
    col = mix(col, LIP_LIGHT, math('MULTIPLY', bell, math('MULTIPLY', math('SUBTRACT', 1.0, lu), 0.45)))
    # The border a touch darker, as unpainted lips on darker skin are.
    col = mix(col, (0.30, 0.10, 0.09), math('MULTIPLY', smooth(N, L, lv, 0.82, 1.0), 0.35))
    col = mix(col, (0.55, 0.45, 0.45), math('MULTIPLY', groove, 0.35), 'MULTIPLY')

    rough = math('ADD', math('SUBTRACT', 0.38, math('MULTIPLY', inner, 0.12)), math('MULTIPLY', groove, 0.16))
    height = math('SUBTRACT', 0.6, math('MULTIPLY', groove, 0.9))
    return col, rough, height, groove


def mat_hair(name='hair', base=(0.016, 0.011, 0.009), rough=0.40, aniso=0.55, streak=1.0):
    """Sculpted-hair material (look stage). The locks carry real grooves; on
    top of them:
      - anisotropic highlights along the hair ('strand' attribute, the lock's
        direction), so the sheen stretches across the locks in bands the way
        the original's does, instead of round plastic hot spots;
      - fine strand streaks: noise of (position - 'axis'), the nearest point
        on the lock's centreline, which changes round a lock but hardly
        along it, so it draws lines that follow every lock; it varies the
        colour a little and bumps the normal;
      - a warm brown specular tint (dark hair's highlights are brown-gold)."""
    m, nt, b, _ = node_material(name)
    N, L = nt.nodes, nt.links

    def attr(nm):
        a = N.new('ShaderNodeAttribute')
        a.attribute_type = 'GEOMETRY'
        a.attribute_name = nm
        return a

    strand, axis = attr('strand'), attr('axis')
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    rel = N.new('ShaderNodeVectorMath')
    rel.operation = 'SUBTRACT'
    L.new(pos, rel.inputs[0])
    L.new(axis.outputs['Vector'], rel.inputs[1])
    fine = N.new('ShaderNodeTexNoise')
    L.new(rel.outputs['Vector'], fine.inputs['Vector'])
    fine.inputs['Scale'].default_value = 140.0
    fine.inputs['Detail'].default_value = 3.0
    coarse = N.new('ShaderNodeTexNoise')
    L.new(rel.outputs['Vector'], coarse.inputs['Vector'])
    coarse.inputs['Scale'].default_value = 28.0
    coarse.inputs['Detail'].default_value = 2.0
    ramp = N.new('ShaderNodeMapRange')
    L.new(coarse.outputs['Fac'], ramp.inputs['Value'])
    ramp.inputs['From Min'].default_value = 0.3
    ramp.inputs['From Max'].default_value = 0.7
    ramp.inputs['To Min'].default_value = 1.0 - 0.45 * streak
    ramp.inputs['To Max'].default_value = 1.0 + 0.6 * streak
    col = N.new('ShaderNodeMix')
    col.data_type = 'RGBA'
    col.blend_type = 'MULTIPLY'
    col.inputs['Factor'].default_value = 1.0
    ins = [sk for sk in col.inputs if sk.type == 'RGBA']
    ins[0].default_value = (*base, 1.0)
    comb = N.new('ShaderNodeCombineColor')
    for ch in ('Red', 'Green', 'Blue'):
        L.new(ramp.outputs['Result'], comb.inputs[ch])
    L.new(comb.outputs['Color'], ins[1])
    L.new([sk for sk in col.outputs if sk.type == 'RGBA'][0], b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.45 * streak
    bump.inputs['Distance'].default_value = 0.0015
    L.new(fine.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    L.new(strand.outputs['Vector'], b.inputs['Tangent'])
    # Near-black and satin (look10's brown base and coat read as orange
    # varnish under the warm key).
    set_inputs(b, Roughness=rough, Anisotropic=aniso, Specular_IOR_Level=0.55,
               Specular_Tint=(0.9, 0.78, 0.68, 1.0), Coat_Weight=0.06, Coat_Roughness=0.4,
               Sheen_Weight=0.25, Sheen_Roughness=0.45, Sheen_Tint=(0.7, 0.62, 0.6, 1.0))
    return m


def mat_scalp(name):
    """The sculpted hair under the strands: dark and matte, like the
    hair-coloured scalp under a groom, so only the strands carry highlights
    (the sculpt's own glossy shader showed through as plastic patches:
    look13)."""
    m, nt, b, _ = node_material(name)
    set_inputs(b, Base_Color=(0.010, 0.007, 0.006, 1), Roughness=0.85, Specular_IOR_Level=0.15)
    return m


def mat_strands(name, melanin=(0.95, 0.85), redness=0.45, rough=0.32, radial=0.35, coat=0.12,
                random_color=0.12, random_rough=0.15):
    """Principled Hair BSDF (Chiang, melanin), the shader the Blender hair
    tutorials and the manual use for strands: the colour comes from the
    melanin amount (0.75 brown, 1 black) and its redness (warm brown here),
    and the strand model gives the two highlights real dark hair has (a
    white-ish one and a warmer, shifted one through the strand). Melanin runs
    from `melanin[0]` at the root to `[1]` at the tip (roots darker), and
    every strand varies a little in colour and roughness."""
    m = bpy.data.materials.new(name)
    if hasattr(m, 'use_nodes'):
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    h = nt.nodes.new('ShaderNodeBsdfHairPrincipled')
    h.model = 'CHIANG'
    h.parametrization = 'MELANIN'
    info = nt.nodes.new('ShaderNodeHairInfo')
    mr = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(info.outputs['Intercept'], mr.inputs['Value'])
    mr.inputs['To Min'].default_value = melanin[0]
    mr.inputs['To Max'].default_value = melanin[1]
    nt.links.new(mr.outputs['Result'], h.inputs['Melanin'])
    set_inputs(h, Melanin_Redness=redness, Roughness=rough, Radial_Roughness=radial, Coat=coat, IOR=1.55,
               Random_Color=random_color, Random_Roughness=random_rough)
    nt.links.new(h.outputs['BSDF'], out.inputs['Surface'])
    return m


def make_curves(name, pts, radius, mat, col=None):
    """A hair-curves object from (C, S, 3) points and (C, S) radii."""
    cu = bpy.data.hair_curves.new(name)
    C, Sn, _ = pts.shape
    cu.add_curves([Sn] * C)
    cu.position_data.foreach_set('vector', np.ascontiguousarray(pts, F).ravel())
    r = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')
    r.data.foreach_set('value', np.ascontiguousarray(radius, F).ravel())
    cu.materials.append(mat)
    ob = link(bpy.data.objects.new(name, cu), col)
    print(f'STRANDS {name}: {C} strands x {Sn} points')
    return ob


def kd_nearest(V):
    """nearest(points) -> index of the nearest vertex of V, per point."""
    from mathutils.kdtree import KDTree
    kd = KDTree(len(V))
    for i, v in enumerate(V.tolist()):
        kd.insert(v, i)
    kd.balance()
    return lambda P: np.fromiter((kd.find(p)[1] for p in P.tolist()), np.int64, len(P))


def groom(name, part, comb, mat, rng, guides, steps, length, lift, per, clump_r, r_root, r_tip,
          weight=None, ease_in=0.1, floor=0.15, len_fn=None, rad_fn=None, point=None, trim=None, fall=None, **kw):
    """Strands over a meshed part (see strands.py): guides walked along
    comb(v, n), then `per` clumped children each. len_fn(roots) and
    rad_fn(roots) scale each guide's length and its strands' radius; ease_in
    and floor shape the root end (see ST.taper). fall=(down, stand, droop):
    each hair leaves the skin, rising along its root's normal (stand, times
    its length) and sagging toward `down` (droop), see below."""
    t0 = time.time()
    v, q, n = part['v'], part['q'], part['n']
    Tv = comb(v, n)
    nearest = kd_nearest(v)
    roots = ST.sample_surface(v, q, guides, rng, weight(v, n) if weight else None)
    L = rng.uniform(*length, guides).astype(F)
    if len_fn is not None:
        L = (L * len_fn(roots)).astype(F)
    lf = rng.uniform(*lift, guides).astype(F)
    P, NN, live = ST.grow(roots, L, steps, lambda idx, p: Tv[idx], nearest, v, n, lf)
    keep = live > 0.25
    pts, gi, t = ST.children(P[keep], NN[keep], live[keep], per, rng, clump_r, **kw)
    if trim is not None:
        # Coverage follows the density map, not just the roots: each strand
        # gets a random threshold and ends (tip and all) where the density
        # under it first drops below it, so the dense middle can't carry
        # hairs out over a sparse edge (face16: long hairs from the middle
        # piled up along the outline).
        C, Sn, _ = pts.shape
        d = trim(pts.reshape(-1, 3)).reshape(C, Sn)
        # Relative to the density at the root, so a hair rooted at the sparse
        # edge (one of the "few hairs" there) runs on, fine, until the
        # outline; cut against the bare threshold, those were trimmed to
        # stubs that caught the light as dots (face17 mouth60).
        thr = np.minimum(rng.uniform(0.02, 0.9, C), 0.5 * d[:, 0]).astype(F)
        cut = d < thr[:, None]
        cut[:, :2] = False
        end = np.where(cut.any(1), cut.argmax(1), Sn - 1).astype(F)
        u = t * (end / (Sn - 1))[:, None] * (Sn - 1)
        lo = np.minimum(np.floor(u).astype(np.int64), Sn - 2)
        f = (u - lo).astype(F)[..., None]
        rows = np.arange(C)[:, None]
        pts = (pts[rows, lo] * (1 - f) + pts[rows, lo + 1] * f).astype(F)
        print(f'TRIM {name}: {int((end < Sn - 1).sum())}/{C} strands cut short by density')
    if fall is not None:
        # Grown over the hidden part's surface, the hairs lay pinned to it: the
        # goatee's lower edge was the chin's outline and the moustache ended
        # in a ruled line over the lip (r4 f0). Real hairs leave the skin at
        # a slant and sag under their weight. Each hair rises by its own
        # amount (0.5x to 1.5x), and about 3% rise three times as far (the
        # stray hairs every beard has). After the trim, so tips can hang past
        # the outline the roots stop at.
        down, stand, droop = fall
        C = len(pts)
        n0 = NN[keep][gi, 0]
        Ls = np.linalg.norm(np.diff(pts, axis=1), axis=2).sum(1)
        k_ = rng.uniform(0.5, 1.5, C) * np.where(rng.random(C) < 0.03, 3.0, 1.0)
        dn = np.asarray(down, F)
        dn = dn / np.linalg.norm(dn)
        pts = (pts + (F(stand) * Ls * k_).astype(F)[:, None, None] * (t ** 0.8)[..., None] * n0[:, None, :]
               + (F(droop) * Ls).astype(F)[:, None, None] * (t ** 1.6)[..., None] * dn[None, None, :]).astype(F)
    rad = ST.taper(t, r_root, r_tip, ease_in, floor, point)
    if rad_fn is not None:
        rad = (rad * rad_fn(roots[keep])[gi][:, None]).astype(F)
    ob = make_curves(name, pts, rad, mat)
    print(f'GROOMED {name}: {keep.sum()}/{guides} guides kept in {time.time() - t0:.1f}s')
    return ob


def build_strands(a, head_hair=True):
    """Strands over the head hair (unless a downloaded haircut replaces it:
    build_hair_asset), brows, moustache and goatee, and the lashes as
    strands (look stage, --hair 1, unless --strands 0)."""
    rng = np.random.default_rng(int(a.get('seed', 3)))
    k = float(a.get('strand_k', 1.0))   # density multiplier (quick previews: 0.3)
    # Warmer and glossier than real black hair: the original's locks are
    # dark brown with broad warm-brown highlights on top.
    # (Redness 0.55 and coat 0.3 went maroon under the magenta rim: look18.)
    head = mat_strands('hair_strands', melanin=(0.9, 0.76), redness=0.38, rough=0.26, radial=0.3, coat=0.2,
                       random_color=0.08)
    # Dark brown with a soft sheen, as in the original; near-black (0.97)
    # read as flat black shapes on the face (facial_cmp2).
    # (Redness 0.4, melanin 0.85 at the tips: orange-brown glints on the
    # tips, and 0.22 / 0.92 still left an orange fringe where the goatee's
    # short edge hairs are mostly tip: fh_sheet9. The original's beard is
    # near-black with a cool grey sheen.)
    face = mat_strands('face_strands', melanin=(0.98, 0.955), redness=0.12, rough=0.28, coat=0.12, random_rough=0.2)
    # --facelook real (the default; 'old' keeps the look signed off in
    # facial_hair_v5): the user asked for facial hair that looks real rather
    # than like the original. Near-black with a coat, the brows, moustache
    # and goatee read as solid painted shapes beside the now brown head hair
    # (r4 f0). Real beard hair is dark brown, a little redder and coarser
    # than the scalp's, each hair its own shade; brows match the scalp's.
    real = str(a.get('facelook', 'real')) == 'real'
    if real:
        face = mat_strands('face_strands', melanin=(0.95, 0.86), redness=0.24, rough=0.38, radial=0.4, coat=0.0,
                           random_color=0.35, random_rough=0.3)
    cc = FG.CRANIUM_C

    def outward(v, n):
        # Fewer roots on faces turned in toward the head (under locks).
        d = ST.unit(v - cc)
        return (0.3 + 0.7 * np.clip((n * d).sum(1) + 0.3, 0, 1)).astype(F)

    if head_hair:
        hair = PARTS['hair']
        # Each sculpted lock gets strands along its whole length, on its surface,
        # gathered into its groove lobes: chunky clumps with one highlight band
        # each, like the original's sculpted locks (strands combed anywhere over
        # the surface read as brushed fur: look17).
        locks, ts = [], []
        for path, ups, w, th, g in FG._locks():
            P, t = ST.fill_lock(path, ups, w, th, g, rng, density=3500 * k)
            locks.append(P)
            ts.append(t)
        P, t = np.concatenate(locks), np.concatenate(ts)
        make_curves('lock_strands', P, ST.taper(t, 0.0019, 0.0005, ease_in=0.04, floor=0.5), head)
        # The pompadour roll, one clump per groove along its axis, up the stem
        # and round the spiral: its own object, with more points per strand (it
        # turns a full circle).
        rl = [ST.fill_lock(path, ups, w, th, g, rng, density=3500 * k, pts=80)
              for path, ups, w, th, g in FG.roll_locks()]
        P, t = np.concatenate([x[0] for x in rl]), np.concatenate([x[1] for x in rl])
        make_curves('roll_strands', P, ST.taper(t, 0.0019, 0.0005, ease_in=0.04, floor=0.5), head)
        # Strands combed over the rest (the core between and under the locks,
        # the cap at the sideburns and nape): fewer, they only fill.
        groom('hair_strands', hair, lambda v, n: hair['attrs']['strand'][1], head, rng,
              # 70k strands at 0.0016 left the sculpt showing between them (look13).
              guides=int(2500 * k), steps=14, length=(0.26, 0.50), lift=(0.002, 0.007), per=30,
              clump_r=0.020, r_root=0.0022, r_tip=0.0004, weight=outward,
              clump=0.75, shape=1.3, below=0.0015, above=0.006, frizz=0.0025, len_var=0.35)
    def off_skin(v, n):
        # Roots only on faces turned away from the skin: rooted on a brow's
        # end cap, strands combed "up" grew straight off it (a dark nub at
        # each inner brow end in the side views, look15).
        return (np.clip((n * FG._skin_n(v)).sum(1) - 0.4, 0, 1) + 1e-4).astype(F)

    # Every facial hair as the original's (the user, after facial_hair_v3):
    #   - each hair fullest at its base and drawn to a fine point (taper
    #     point=1.3), and finer overall (brows 0.00038, beard 0.00045);
    #   - density painted like a groom's density map (FG.*_density): none at
    #     the outline, a few hairs, more, then full in the middle; toward the
    #     outline the hairs are also shorter and finer;
    #   - many more of them, gathered less (clump 0.3), so the mass is dense
    #     without bundling into thick strokes.
    # (History: short thick hairs read as a bristle brush, facial_hair_v2;
    # roots eased in from nothing looked like upward tips, fh_zoom3, so the
    # base stays nearly full: floor 0.9.)
    def dens_w(fn):
        return lambda v, n: (off_skin(v, n) * (fn(v) + 0.002)).astype(F)

    # Toward the outline the hairs get much shorter and finer too, like
    # stubble: graded in number alone, the few long hairs rooted at the
    # goatee's top edge stood out as a row of posts (face18 mouth60).
    def dens_len(fn):
        return lambda r: (0.2 + 0.8 * fn(r) ** 0.7).astype(F)

    def dens_rad(fn):
        return lambda r: (0.45 + 0.55 * fn(r)).astype(F)

    # Brows: their own material, a touch browner and glossier than the
    # beard's, so the brushed direction shows as a sheen (near-black, the
    # dense brow read as a solid black mass: face13).
    brow_mat = mat_strands('brow_strands', melanin=(0.95, 0.9), redness=0.25, rough=0.3, coat=0.1, random_rough=0.2)
    if not real:
        groom('brows_strands', PARTS['brows'], FG.brow_comb, brow_mat, rng, guides=int(4000 * k), steps=10, length=(0.055, 0.09),
              weight=dens_w(FG.brow_density), len_fn=dens_len(FG.brow_density), rad_fn=dens_rad(FG.brow_density),
              trim=FG.brow_density,
              lift=(0.0004, 0.0018), per=8, clump_r=0.0035, r_root=0.00038, r_tip=0.00003, point=1.3,
              ease_in=0.03, floor=0.9, clump=0.3, shape=1.3, below=0.0005, above=0.0015, frizz=0.0006, len_var=0.35)
        # (The user, after facial_hair_v4: a longer moustache with thinner
        # hairs, more hairs in the goatee.)
        for nm, comb, g, ln, fn, fz, rr in (
                ('moustache', FG.stache_comb, 8000, (0.10, 0.17), FG.stache_density, 0.0006, 0.0003),
                ('goatee', FG.goatee_comb, 13000, (0.07, 0.12), FG.goatee_density, 0.0014, 0.00045)):
            groom(f'{nm}_strands', PARTS[nm], comb, face, rng, guides=int(g * k), steps=12, length=ln,
                  weight=dens_w(fn), len_fn=dens_len(fn), rad_fn=dens_rad(fn), trim=fn,
                  lift=(0.0003, 0.0018), per=12, clump_r=0.004, r_root=rr, r_tip=0.00003, point=1.3,
                  ease_in=0.03, floor=0.9, clump=0.3, shape=1.4, below=0.0012, above=0.003, frizz=fz, len_var=0.4)
    else:
        # Brows: the scalp's brown, in a herringbone, lying nearly flat, and
        # far fewer hairs (6k, was 32k) so skin shows between them: at 18k
        # (r4 f1) they still lay about 14 deep (count x length x width over
        # the area) and read as a solid shape; real brows are under 1 deep.
        brow_mat = mat_strands('brow_strands', melanin=(0.93, 0.84), redness=0.28, rough=0.36, radial=0.4, coat=0.0,
                               random_color=0.3, random_rough=0.3)
        groom('brows_strands', PARTS['brows'], FG.brow_comb_real, brow_mat, rng, guides=int(2000 * k), steps=10,
              length=(0.05, 0.085), weight=dens_w(FG.brow_density), len_fn=dens_len(FG.brow_density),
              rad_fn=dens_rad(FG.brow_density), trim=FG.brow_density, fall=((0, -0.3, -1), 0.06, 0.04),
              lift=(0.0004, 0.0018), per=3, clump_r=0.003, r_root=0.00055, r_tip=0.00003, point=1.3,
              ease_in=0.03, floor=0.9, clump=0.15, shape=1.3, below=0.0005, above=0.0015, frizz=0.0012, len_var=0.4)
        # Beard: 4 hairs a guide (12 made tufts that read as a scrubbing
        # brush along the goatee's top edge), more guides; wavier; edge hairs
        # less cut back, since they now leave the skin instead of standing in
        # rows. The moustache: 36k hairs (80k lay about 110 deep and read as
        # a solid fluffy band, r4 f1), fanning down and outward, standing off
        # the lip less (more made a fuzzy ball under the nose in profile), its
        # ends thinned out.
        def dens_len_r(fn):
            return lambda r: (0.4 + 0.6 * fn(r) ** 0.7).astype(F)

        for nm, comb, g, per, ln, fn, tr, fz, rr, fl in (
                ('moustache', FG.stache_comb_real, 12000, 3, (0.09, 0.15), FG.stache_density_real, FG.stache_trim_real,
                 0.0025, 0.00032, ((0, -0.3, -1), 0.04, 0.18)),
                ('goatee', FG.goatee_comb, 32000, 4, (0.07, 0.12), FG.goatee_density, FG.goatee_density, 0.005, 0.00045,
                 ((0, -0.2, -1), 0.22, 0.30))):
            groom(f'{nm}_strands', PARTS[nm], comb, face, rng, guides=int(g * k), steps=12, length=ln,
                  weight=dens_w(fn), len_fn=dens_len_r(fn), rad_fn=dens_rad(fn), trim=tr, fall=fl,
                  lift=(0.0003, 0.0018), per=per, clump_r=0.003, r_root=rr, r_tip=0.00003, point=1.3,
                  ease_in=0.03, floor=0.9, clump=0.2, shape=1.4, below=0.0012, above=0.003, frizz=fz, len_var=0.45)
    # Shadow on the skin under them, where the hairs part: a beard darkens the
    # skin it grows from.
    # The goatee's is wider and darker: its top edge fades into the skin
    # through it, the way the original's does (its hairs over bare skin read
    # as a row of posts: face7).
    sk = bpy.data.objects.get('skin')
    if sk is not None:
        from mathutils.kdtree import KDTree
        sv = np.empty(len(sk.data.vertices) * 3, F)
        sk.data.vertices.foreach_get('co', sv)
        sv = sv.reshape(-1, 3)
        shade = np.zeros(len(sv), F)
        for nm, width, amt in (('brows', 0.02, 0.45), ('moustache', 0.03, 0.45), ('goatee', 0.055, 0.65)):
            roots = PARTS[nm]['v']
            kd = KDTree(len(roots))
            for i, p in enumerate(roots.tolist()):
                kd.insert(p, i)
            kd.balance()
            dist = np.fromiter((kd.find(p)[2] for p in sv.tolist()), F, len(sv))
            shade = np.maximum(shade, amt * np.clip(1.0 - dist / width, 0, 1) ** 1.5)
        at = sk.data.attributes.get('beard') or sk.data.attributes.new('beard', 'FLOAT', 'POINT')
        at.data.foreach_set('value', shade.astype(F))
    if str(a.get('lashlook', 'real')) == 'real':
        # Real lashes (figure.lash_strands_real, from anatomy notes and
        # macro photos): ~130 upper a side in 3 staggered rows, leaving the
        # lid about level and curling up in one arc, fanned out from the
        # pupil, lengths varying 3:1 with short new hairs among the long;
        # ~75 sparse lower ones pointing down and out. Each hair a little
        # thicker or thinner (the short ones fine), dark brown going lighter
        # at the tip, as unpainted lashes are. (--lashlook old: the dense
        # comb of 340 equal hairs from facial hair v5, which read as a
        # brush.)
        lash_mat = mat_strands('lash_strands', melanin=(0.99, 0.90), redness=0.32, rough=0.36,
                               radial=0.35, coat=0.0, random_color=0.25, random_rough=0.2)
        # (r_root 0.00085 and tips to melanin 0.84: the lash line went faint
        # at head distance, where the old dense comb had drawn a dark line
        # along the lid as real lashes do: r5 g1.)
        for name, pts, r0 in (('lash_strands', FG.lash_strands_real(rng), 0.0011),
                              ('lower_lash_strands', FG.lower_lash_strands_real(rng), 0.0005)):
            t = np.repeat(np.linspace(0, 1, pts.shape[1], dtype=F)[None], len(pts), 0)
            L = np.linalg.norm(np.diff(pts, axis=1), axis=2).sum(1)
            k = (rng.uniform(0.8, 1.15, len(pts)) * np.clip(0.55 + 0.45 * L / np.median(L), 0.6, 1.1)).astype(F)
            make_curves(name, pts, ST.taper(t, r0, 0.00003, ease_in=0.0, floor=1.0, point=1.5) * k[:, None], lash_mat)
        return
    # A dense row of fine lashes, graded along the lid, fullest at the base
    # and pointed (22 lashes x 3 hairs at 0.0034 read as black spikes).
    # (340 a side: the user asked for denser lashes after facial_hair_v4.)
    lp = FG.lash_strands(rng, n=340, group=5)
    t = np.repeat(np.linspace(0, 1, lp.shape[1], dtype=F)[None], len(lp), 0)
    lash_mat = mat_strands('lash_strands', melanin=(1.0, 0.97), redness=0.3, rough=0.4,
                           random_color=0.2 if real else 0.12)
    make_curves('lash_strands', lp, ST.taper(t, 0.001, 0.00004, ease_in=0.0, floor=1.0, point=1.4), lash_mat)
    if real:
        # Lower lashes, sparse and short: without them the lower lid read as
        # a bare rubber edge in close-ups (r4 f0 eye).
        lq = FG.lower_lash_strands(rng, n=80, group=3)
        t = np.repeat(np.linspace(0, 1, lq.shape[1], dtype=F)[None], len(lq), 0)
        make_curves('lower_lash_strands', lq, ST.taper(t, 0.0007, 0.00003, ease_in=0.0, floor=1.0, point=1.4), lash_mat)


def orient_strands(pts):
    """Strands stored tip first turned round. In the wolf cut's fit about a
    third of the strands (the side and back layers) run from the nape or jaw
    up to the crown: their card's root end was guessed wrong. The taper then
    put a thick blunt root at the hanging end, where it read as flat dark
    blades below the ears (r3 h4), and a fine tip at the crown, where the
    hair thinned. Hair hangs from the crown, so a strand that starts below
    0.3 and climbs more than 0.5 is reversed (a quiff that rises from the
    hairline climbs less and starts higher)."""
    rev = (pts[:, 0, 2] < 0.3) & (pts[:, -1, 2] > pts[:, 0, 2] + 0.5)
    pts = pts.copy()
    q = pts[rev, ::-1].copy()
    # refine_strands lifted (for volume) and frizzed what it took for the
    # tip, so turned round these strands began in the air, about 0.21 off the
    # scalp where the others begin about 0.11 off, inside the hair, and poked
    # out of the crown as spikes and curls (r3 h5, h6). Their first 40% is
    # settled down along the skin's normal to that depth, fading out along
    # the strand, then smoothed a little with the root held.
    K = q.shape[1]
    w = np.clip(1.0 - np.linspace(0.0, 1.0, K) / 0.4, 0.0, 1.0).astype(F)
    n_in = int(np.count_nonzero(w))
    head = np.ascontiguousarray(q[:, :n_in].reshape(-1, 3), F)
    dist = FG.skin(head)
    e = F(0.004)
    g = np.stack([FG.skin(head + o) - FG.skin(head - o)
                  for o in (np.array([e, 0, 0], F), np.array([0, e, 0], F), np.array([0, 0, e], F))], 1)
    g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
    sink = (np.maximum(dist - F(0.10), 0.0) * np.repeat(w[:n_in][None], len(q), 0).ravel())[:, None]
    q[:, :n_in] = (head - g * sink).reshape(len(q), n_in, 3)
    ws = (0.6 * w).astype(F)[None, :, None]
    for _ in range(6):
        nb = q.copy()
        nb[:, 1:-1] = 0.5 * (q[:, :-2] + q[:, 2:])
        q = q + 0.5 * ws * (nb - q)
    pts[rev] = q
    print(f'ORIENT: {int(rev.sum())} strands turned root-first')
    return pts


def tuck_ears(pts, t, seed=3):
    """Hair off the ears, as if tucked behind them. A strand that crosses the
    outer face of an ear (out from its mid-plane, inside its outline, below a
    height near its top that varies per strand, so the ends are staggered)
    ends where it first does; one that starts there is dropped (rooted on the
    ear). Strands pressed onto the ear by the collisions lay inside its rim
    and read as a dark blob in the ear (r3 h1, h2). 'Off the head' is the
    distance to the head without the ears (figure._masses): the skin includes
    the ears, so strands lying on one passed as on the skin."""
    C, K, _ = pts.shape
    c, rot, _, _, _, half = FG.EAR
    m = pts.copy()
    m[..., 0] = np.abs(m[..., 0])
    q = (m - c) @ rot
    rng = np.random.default_rng(seed)
    thr = (half * rng.uniform(0.55, 0.95, C)).astype(F)[:, None]
    over = (q[..., 0] > 0.02) & ((q[..., 1] / 0.25) ** 2 + (q[..., 2] / (half + 0.03)) ** 2 < 1) & (q[..., 2] < thr)
    idx = np.nonzero(over)
    p = np.ascontiguousarray(pts[idx], F)
    off = np.zeros_like(over)
    off[idx] = FG._masses(p, FG.S.mirror_x(p)) > 0.04
    over &= off
    first = np.where(over.any(1), np.argmax(over, 1), K)
    pts = pts.copy()
    for i in np.nonzero((first >= 3) & (first < K))[0]:
        seg = pts[i, :first[i]]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(seg, axis=0), axis=1))])
        x = np.linspace(0, L[-1], K)
        pts[i] = np.stack([np.interp(x, L, seg[:, k]) for k in range(3)], -1)
    keep = first >= 3
    print(f'EARS: {int(((first >= 3) & (first < K)).sum())} strands end above the ears, {int((~keep).sum())} dropped')
    return pts[keep], t[keep]


def asset_children(pts, t, per, spread, seed=21, keep=False):
    """`per` child strands round each of a haircut's strands, with ST.children
    (as for the groomed facial hair): spread `spread` across the layer at the
    root, pulled part way back in toward the tip so the pieces keep their
    pointed ends, a little longer or shorter than their parent, with a little
    frizz. The layer's 'up' is the direction out from the cranium's centre,
    which is near enough the surface normal and costs nothing, where the skin
    SDF at every strand point would cost seconds."""
    rng = np.random.default_rng(seed)
    nn = pts - np.array([0.0, 0.1, 0.25], F)
    nn = (nn / np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-6)).astype(F)
    # Fanning out a little toward the tip (clump < 0), with lengths varying
    # more (0.35), and the fitted strands themselves left out (keep=False):
    # those carry refine_strands' clumped ends, and the side layers ended in
    # stiff spikes like paintbrush tips (r3 h1, h2).
    kp, _, kt = ST.children(pts, nn, np.ones(len(pts), F), per, rng, spread, clump=-0.3, shape=1.6,
                            below=0.002, above=0.004, flat=0.6, frizz=0.004, len_var=0.35)
    # The long layers that hang below the ears ended in flat dark blades (the
    # cards' sheets): their tips scatter, each strand its own way, by up to
    # 0.035 at the tip, growing with t^2; the hair above is left as it is.
    low = np.clip((-0.1 - kp[:, -1, 2]) / 0.3, 0.0, 1.0).astype(F)
    dv = rng.normal(0.0, 1.0, (len(kp), 3)).astype(F)
    dv /= np.linalg.norm(dv, axis=1, keepdims=True)
    tt = np.linspace(0.0, 1.0, kp.shape[1], dtype=F)
    kp = kp + (F(0.035) * low)[:, None, None] * (tt ** 2)[None, :, None] * dv[:, None, :]
    print(f'CHILDREN asset_strands: {len(kp)} round {len(pts)} strands, {int((low > 0).sum())} low tips scattered')
    if not keep:
        return kp.astype(F), kt.astype(F)
    return np.concatenate([pts, kp]).astype(F), np.concatenate([t, kt]).astype(F)


def build_hair_asset(a, path):
    """A downloaded haircut fitted to the head (--hairasset <npz>): strands
    made from its cards, and the cards themselves pulled in toward the skin
    as a dark matte undercoat that hides the skin between strands. The npz
    is made outside the repo from the downloaded model (it is CC BY: credit
    the author where it is used)."""
    d = np.load(path, allow_pickle=False)
    real = str(a.get('hairlook', 'real')) == 'real'
    if real:
        # Natural dark brown, after real hair: less red, rougher, no coat (the
        # coat lobe gave the strands a plastic sheen), and more variety from
        # strand to strand. The old look (--hairlook old) had glossy red-magenta
        # streaks on near-black ribbons.
        head = mat_strands('hair_strands', melanin=(0.85, 0.74), redness=0.3, rough=0.35, radial=0.4, coat=0.0,
                           random_color=0.25, random_rough=0.25)
    else:
        head = mat_strands('hair_strands', melanin=(0.9, 0.76), redness=0.38, rough=0.26, radial=0.3, coat=0.2,
                           random_color=0.08)
    pts, t = d['pts'], d['t']
    k = float(a.get('strand_k', 1.0))
    if k < 1.0:
        pts, t = pts[::int(round(1 / k))], t[::int(round(1 / k))]
    if real:
        pts = orient_strands(pts)
        pts, t = tuck_ears(pts, t)
    parents = pts
    kids = int(a.get('hairkids', 4 if real else 0))
    if kids > 0:
        pts, t = asset_children(pts, t, kids, float(a.get('hairspread', 0.012)))
    # Fine tips (0.00025, not 0.0005): blunt tips made the layer ends read
    # as cut ribbons. With children the strands are finer still: a few thick
    # strands read as noodles and left the scalp showing between them.
    r0 = float(a.get('r_root', 0.0009 if kids > 0 else 0.0019))
    r1 = float(a.get('r_tip', 0.00012 if kids > 0 else 0.00025))
    make_curves('asset_strands', pts, ST.taper(t, r0, r1, ease_in=0.04, floor=0.5), head)
    pts = parents                                  # the scalp tint below is measured on the fitted strands
    # Darken the skin under the hair (mat_skin's 'scalp'): skin vertices
    # close to strand points that lie on the skin.
    sk = bpy.data.objects.get('skin')
    if sk is not None:
        flat = pts.reshape(-1, 3)
        near = flat[FG.skin(np.ascontiguousarray(flat, F)) < 0.05]
        from mathutils.kdtree import KDTree
        kd = KDTree(len(near))
        for i, p in enumerate(near.tolist()):
            kd.insert(p, i)
        kd.balance()
        sv = np.empty(len(sk.data.vertices) * 3, F)
        sk.data.vertices.foreach_get('co', sv)
        # By how much hair is over each point, not just whether any is: a
        # tint wherever a strand passed painted the sparse temples and
        # sideburns as flat dark patches (ref_07_8).
        cnt = np.fromiter((len(kd.find_range(p, 0.05)) for p in sv.reshape(-1, 3).tolist()), F, len(sv) // 3)
        sc_ = 0.9 * np.clip((cnt - 6) / 60, 0, 1) ** 1.5
        # Only on the scalp: in front of the ears, side layers lying on the
        # temples and cheeks tinted them into a flat dark mask (ge2). The
        # floor drops from above the temples in front to the nape behind.
        sv3 = sv.reshape(-1, 3)
        zfloor = np.interp(sv3[:, 1], [-0.4, 0.0, 0.35], [0.30, 0.25, -0.35])
        sc_ = sc_ * np.clip((sv3[:, 2] - zfloor) / 0.2, 0, 1)
        # Not on the ears: their top rims sit among the hair and were painted
        # as scalp, a dark smudge on the ear (r3 h7). The ears are what stands
        # off the head without them (figure._masses).
        p3 = np.ascontiguousarray(sv3, F)
        sc_ = sc_ * np.clip(1.0 - (FG._masses(p3, FG.S.mirror_x(p3)) - 0.01) / 0.03, 0, 1)
        at = sk.data.attributes.get('scalp') or sk.data.attributes.new('scalp', 'FLOAT', 'POINT')
        old = np.zeros(len(sc_), F)
        at.data.foreach_get('value', old)          # keep the beard shadow (build_strands)
        at.data.foreach_set('value', np.maximum(old, sc_).astype(F))
    if str(a.get('undercoat', '0')) == '0':
        # (The cards as a dark undercoat showed as flat dark patches where
        # they lie on the skin at the temples: asset_07_8.)
        return
    tri = np.ascontiguousarray(d['under'].reshape(-1, 3), F)
    me = bpy.data.meshes.new('asset_undercoat')
    me.vertices.add(len(tri))
    me.vertices.foreach_set('co', tri.ravel())
    me.loops.add(len(tri))
    me.loops.foreach_set('vertex_index', np.arange(len(tri), dtype=np.int32))
    me.polygons.add(len(tri) // 3)
    me.polygons.foreach_set('loop_start', np.arange(0, len(tri), 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.materials.append(mat_scalp('asset_scalp'))
    link(bpy.data.objects.new('asset_undercoat', me))


ASSETS = os.path.join(ROOT, 'build', 'assets', 'hero')   # Poly Haven CC0 maps (scripts/fetch-hero-assets.mjs)


def asset_image(tex, mp, data=True):
    path = os.path.join(ASSETS, tex, f'{tex}_{mp}_2k.jpg')
    img = bpy.data.images.load(path, check_existing=True)
    if data:
        img.colorspace_settings.name = 'Non-Color'
    return img


def mat_fabric(name, color, tex, tile, rough=(0.75, 0.95), sheen=0.0, sheen_tint=(1, 1, 1, 1), bump=0.35,
               coat=0.0, has_diffuse=True):
    """Cloth or leather for the body (look stage). The SDF meshes have no UVs,
    so the Poly Haven maps are box-projected in object space; the colour is
    set here and the scan's diffuse only varies it a little, its roughness
    map spreads the roughness, and its luminance drives a bump (a normal map
    needs tangents that a box projection doesn't give)."""
    m, nt, b, _ = node_material(name)
    N, L = nt.nodes, nt.links
    co = obj_coords(N)
    rmap = image_box(N, L, co, asset_image(tex, 'Rough'), tile)
    rr = N.new('ShaderNodeMapRange')
    L.new(rmap, rr.inputs['Value'])
    rr.inputs['To Min'].default_value, rr.inputs['To Max'].default_value = rough
    L.new(rr.outputs['Result'], b.inputs['Roughness'])
    height = image_box(N, L, co, asset_image(tex, 'Diffuse' if has_diffuse else 'Rough'), tile)
    if has_diffuse:
        mix = N.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 0.35
        rgba = [sk for sk in mix.inputs if sk.type == 'RGBA']      # (A, B) of the colour mode
        rgba[0].default_value = color
        L.new(height, rgba[1])
        L.new(next(sk for sk in mix.outputs if sk.type == 'RGBA'), b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = color
    bp = N.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 0.01
    L.new(height, bp.inputs['Height'])
    L.new(bp.outputs['Normal'], b.inputs['Normal'])
    if sheen:
        set_inputs(b, Sheen_Weight=sheen, Sheen_Tint=sheen_tint, Sheen_Roughness=0.45)
    if coat:
        set_inputs(b, Coat_Weight=coat, Coat_Roughness=0.25)
    return m


def knit_image(n=2048):
    """The fabric_detail knit tiles as a Blender image (R: jersey height,
    G: shade + 0.5, B: rib height), cached in the mesh cache dir."""
    import fabric_detail as FD
    path = os.path.join(MESH_CACHE['dir'], f'knit_rib_{n}.npy') if MESH_CACHE['dir'] else None
    if path and os.path.exists(path):
        hs = np.load(path).astype(F)
    else:
        t0 = time.time()
        hs = np.stack(FD.jersey_rib(n), -1)
        print(f'KNIT {n}px in {time.time() - t0:.1f}s')
        if path:
            np.save(path, hs.astype(np.float16))
    img = bpy.data.images.new('knit', n, n, float_buffer=True, is_data=True)
    rgba = np.ones((n, n, 4), F)
    rgba[..., 0] = hs[..., 0]
    rgba[..., 1] = hs[..., 1] + 0.5
    rgba[..., 2] = hs[..., 2]
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


KNIT_W = 0.022     # stitch width: a fine 12-gauge knit (~2 mm at ~10 cm per head unit), merino or cashmere


def mat_knit(name, color, sheen_tint):
    """A fine-gauge knit (the sweater): stocking stitch from fabric_detail,
    box-projected (wales run up z on the body and the hanging sleeves), in
    the bump and lightly in the colour (the yarn darker down between the
    stitches, each stitch its own shade). Wool scatters light in a soft
    halo and never shines: high roughness, a strong sheen for the fibres'
    fuzz, which lights up toward the edges."""
    import fabric_detail as FD
    m, nt, b, _ = node_material(name)
    N, L = nt.nodes, nt.links
    math, mix, attr, noise = _nodes(nt)
    tc = obj_coords(N)
    tex = image_box(N, L, tc, knit_image(), FD.WALES * KNIT_W, blend=0.25)
    sep = N.new('ShaderNodeSeparateColor')
    L.new(tex, sep.inputs['Color'])
    # Rib knit on the bands and the turtleneck (body.rib_mask per vertex).
    hgt = mix_f(N, L, sep.outputs[0], sep.outputs[2], attr('rib'))
    shade = sep.outputs[1]
    col = mix(color, tuple(c * 0.45 for c in color), math('SUBTRACT', 1.0, hgt), 'MIX')
    col = mix(col, tuple(min(1.0, c * 1.5) for c in color), math('MULTIPLY', math('SUBTRACT', shade, 0.5), 2.5, clamp=True))
    col = mix(col, tuple(c * 0.8 for c in color), math('MULTIPLY', noise(2.5, 3.0), 0.35))
    L.new(col, b.inputs['Base Color'])
    L.new(math('ADD', 0.80, math('MULTIPLY', math('SUBTRACT', 1.0, hgt), 0.15)), b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.9
    bump.inputs['Distance'].default_value = 0.004
    L.new(hgt, bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    set_inputs(b, Sheen_Weight=0.85, Sheen_Roughness=0.35, Sheen_Tint=sheen_tint, Specular_IOR_Level=0.3,
               Subsurface_Weight=0.15, Subsurface_Radius=(1.0, 0.3, 0.3), Subsurface_Scale=0.004)
    return m


def mat_wool_trousers():
    """Fine wool suiting in charcoal (near-black read as a hole in the
    frame: a charcoal lets the legs' form and the pressed crease show), the
    weave's scan in the roughness and bump, a heathered fleck in the colour,
    and wool's soft sheen."""
    m = mat_fabric('trousers', (0.025, 0.025, 0.029, 1), 'bi_stretch', 0.35, rough=(0.62, 0.85),
                   sheen=0.36, sheen_tint=(0.92, 0.93, 1.0, 1), bump=0.2)   # (0.032 / 0.45 in r6 b1: grey)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    math, mix, attr, noise = _nodes(nt)
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    base = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else None
    if base is not None:
        fleck = math('MULTIPLY', math('SUBTRACT', noise(220.0, 2.0, 0.7), 0.5), 0.9, clamp=True)
        L.new(mix(base, (0.055, 0.055, 0.062), fleck), b.inputs['Base Color'])
    return m


def mat_shoe_leather():
    """Polished black calf cap-toe shoes on a stitched leather sole
    (body.shoe_coords per vertex: shoe_u heel 0 to toe 1, shoe_x across,
    sole). The upper: near-black leather with a fine grain, wax polish (a
    tight coat), shiniest over the toe cap as on a polished shoe; the cap's
    seam across the toe with its stitch row; soft flex creases behind it;
    a row of welt stitches round the shoe above the sole. The sole and heel
    block: dark brown burnished leather."""
    m, nt, b, _ = node_material('shoes')
    N, L = nt.nodes, nt.links
    math, mix, attr, noise = _nodes(nt)
    tc = obj_coords(N)
    u, x, sole = attr('shoe_u'), attr('shoe_x'), attr('sole')
    grain = image_box(N, L, tc, asset_image('brown_leather', 'Rough'), 0.22)    # fine calf grain (0.5: pebbled)
    # The toe cap: in front of a seam that curves forward toward the sides.
    cap_c = math('SUBTRACT', u, math('MULTIPLY', math('MULTIPLY', x, x), 0.22))
    cap = smooth(N, L, cap_c, 0.775, 0.79)
    seam = math('SUBTRACT', 1.0, smooth(N, L, math('ABSOLUTE', math('SUBTRACT', cap_c, 0.782)), 0.0, 0.006))
    stitch_row = math('SUBTRACT', 1.0, smooth(N, L, math('ABSOLUTE', math('SUBTRACT', cap_c, 0.770)), 0.0, 0.0035))
    dash = smooth(N, L, math('SINE', math('MULTIPLY', x, 70.0)), 0.1, 0.5)
    stitches = math('MULTIPLY', stitch_row, dash)
    # Flex creases across the vamp, behind the cap.
    wave = N.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'X'
    comb = N.new('ShaderNodeCombineXYZ')
    L.new(u, comb.inputs['X'])
    L.new(math('MULTIPLY', x, 0.3), comb.inputs['Y'])
    L.new(comb.outputs['Vector'], wave.inputs['Vector'])
    wave.inputs['Scale'].default_value = 7.0
    wave.inputs['Distortion'].default_value = 6.0
    wave.inputs['Detail'].default_value = 2.0
    crease_zone = math('MULTIPLY', smooth(N, L, u, 0.55, 0.62), math('SUBTRACT', 1.0, smooth(N, L, u, 0.70, 0.76)))
    creases = math('MULTIPLY', smooth(N, L, wave.outputs['Fac'], 0.82, 1.0), crease_zone)
    # Welt stitches: a dashed row just above the sole, round the shoe.
    z_welt = BD.Z_SOLE + BD.SHOE['sole'] + 0.008
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc, sep.inputs['Vector'])
    welt_row = math('SUBTRACT', 1.0, smooth(N, L, math('ABSOLUTE', math('SUBTRACT', sep.outputs['Z'], z_welt)), 0.0, 0.004))
    # Spaced by the angle round the footprint in its real proportions (half
    # width SHOE r[0], length heel to toe): in the normalised (u, x) the
    # stitches crowded at the toe into a row of specks (r6 b3).
    shoe_len = (BD.SHOE['heel_y'] + BD.SHOE['heel'][1]) - (BD.SHOE['y'] - BD.SHOE['r'][1])
    ang = math('ARCTAN2', math('MULTIPLY', x, BD.SHOE['r'][0]), math('MULTIPLY', math('SUBTRACT', u, 0.5), shoe_len))
    welt = math('MULTIPLY', welt_row, smooth(N, L, math('SINE', math('MULTIPLY', ang, 60.0)), 0.2, 0.6))
    upper = (0.012, 0.010, 0.010)
    col = mix(upper, (0.05, 0.03, 0.02), math('MULTIPLY', math('SUBTRACT', grain, 0.4), 0.3, clamp=True))
    col = mix(col, (0.10, 0.07, 0.05), math('MULTIPLY', stitches, 0.6))
    col = mix(col, (0.05, 0.028, 0.016), sole)                       # burnished brown sole edge
    col = mix(col, (0.13, 0.09, 0.06), math('MULTIPLY', welt, 0.55))
    L.new(col, b.inputs['Base Color'])
    rough = math('ADD', 0.30, math('MULTIPLY', grain, 0.12))
    rough = mix_f(N, L, rough, 0.14, math('MULTIPLY', cap, 0.85))      # the polished toe
    rough = mix_f(N, L, rough, 0.45, sole)
    L.new(rough, b.inputs['Roughness'])
    L.new(math('MULTIPLY', math('ADD', 0.30, math('MULTIPLY', cap, 0.45)), math('SUBTRACT', 1.0, sole)), b.inputs['Coat Weight'])
    b.inputs['Coat Roughness'].default_value = 0.06
    # The wax polish fills the grain: the coat sees only the seam, creases
    # and stitches (with the grain in its normal too the polished toe
    # sparkled with specks where it caught the floor, r6 b3). The leather
    # under it keeps a fine grain, least on the polished cap.
    form = math('SUBTRACT', 0.0, math('ADD', math('MULTIPLY', seam, 0.8),
                math('ADD', math('MULTIPLY', creases, 0.6), math('MULTIPLY', math('ADD', stitches, welt), 0.4))))
    fine = math('MULTIPLY', math('MULTIPLY', grain, 0.12), math('SUBTRACT', 1.0, math('MULTIPLY', cap, 0.7)))
    for socket, hgt in (('Normal', math('ADD', form, fine)), ('Coat Normal', form)):
        bump = N.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.6
        bump.inputs['Distance'].default_value = 0.003
        L.new(hgt, bump.inputs['Height'])
        L.new(bump.outputs['Normal'], b.inputs[socket])
    return m


def body_materials(real=True, real_hand=True):
    if real:
        return {
            # The knit's valleys and tones average ~0.72x of the base (rib
            # less): set 1.35x the old colour so the sweater stays the
            # original's wine red (r6 b1 at 1x read maroon).
            'sweater': mat_knit('sweater', (0.27, 0.024, 0.040), (1.0, 0.55, 0.62, 1)),
            'trousers': mat_wool_trousers(),
            'shoes': mat_shoe_leather(),
            'hands': mat_skin(False, hands=True, name='hand_skin') if real_hand else mat_skin(),
        }
    return body_materials_old()


def body_materials_old():
    """Colours read off the original (f138, f48): a deep wine-maroon sweater
    with a soft sheen, near-black charcoal trousers, black shoes with a dull
    shine."""
    return {
        'sweater': mat_fabric('sweater', (0.20, 0.018, 0.030, 1), 'knitted_fleece', 0.9, rough=(0.70, 0.95),
                              sheen=0.6, sheen_tint=(1.0, 0.55, 0.62, 1), bump=0.25),
        'trousers': mat_fabric('trousers', (0.018, 0.018, 0.022, 1), 'bi_stretch', 0.7, rough=(0.55, 0.80),
                               sheen=0.3, bump=0.15),
        'shoes': mat_fabric('shoes', (0.012, 0.010, 0.010, 1), 'brown_leather', 0.8, rough=(0.30, 0.50),
                            bump=0.12, coat=0.25, has_diffuse=False),
        'hands': mat_skin(),
    }


def mat_teeth():
    m, nt, b, _ = node_material('teeth')
    set_inputs(b, Base_Color=(0.92, 0.90, 0.84, 1), Roughness=0.3, Subsurface_Weight=0.1)
    return m


def _nodes(nt):
    """(math, mix, attr, noise) node helpers for a material's tree."""
    N, L = nt.nodes, nt.links

    def math(op, a, bb=None, clamp=False):
        n = N.new('ShaderNodeMath')
        n.operation = op
        n.use_clamp = clamp
        for i, src in enumerate((a, bb)):
            if src is None:
                continue
            if isinstance(src, (int, float)):
                n.inputs[i].default_value = src
            else:
                L.new(src, n.inputs[i])
        return n.outputs[0]

    def mix(a, bcol, fac, blend='MIX'):
        n = N.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        n.blend_type = blend
        socks = [sk for sk in n.inputs if sk.type == 'RGBA']
        for sock, src in zip(socks, (a, bcol)):
            if isinstance(src, tuple):
                sock.default_value = (*src, 1.0)
            else:
                L.new(src, sock)
        if isinstance(fac, (int, float)):
            n.inputs['Factor'].default_value = fac
        else:
            L.new(fac, n.inputs['Factor'])
        return next(sk for sk in n.outputs if sk.type == 'RGBA')

    def attr(name):
        a = N.new('ShaderNodeAttribute')
        a.attribute_type = 'GEOMETRY'
        a.attribute_name = name
        return a.outputs['Fac']

    tc = obj_coords(N)

    def noise(scale, detail, rough=0.5, vec=None):
        n = N.new('ShaderNodeTexNoise')
        L.new(vec if vec is not None else tc, n.inputs['Vector'])
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        return n.outputs['Fac']

    return math, mix, attr, noise


def mat_enamel():
    """Teeth as enamel over dentine (teeth_real; per vertex tooth_v, 0 at the
    root to 1 at the biting edge, and tooth_id). Real teeth are never white:
    ivory, warmer and more saturated toward the gum where the dentine shows
    through, lighter over the body, and at the edge the enamel is nearly
    clear, so the edge reads a touch grey-blue and darker against the mouth.
    Each tooth a slightly different shade. Light goes in and spreads
    (subsurface), the enamel itself is hard and glossy (IOR ~1.63) under a
    film of saliva (a tight coat)."""
    m, nt, b, _ = node_material('enamel')
    N, L = nt.nodes, nt.links
    math, mix, attr, noise = _nodes(nt)
    v = attr('tooth_v')
    col = mix((0.70, 0.58, 0.40), (0.85, 0.79, 0.65), smooth(N, L, v, 0.0, 0.45))
    col = mix(col, (0.62, 0.65, 0.68), math('MULTIPLY', smooth(N, L, v, 0.78, 1.0), 0.8))
    wn = N.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '1D'
    L.new(attr('tooth_id'), wn.inputs['W'])
    shade = math('ADD', 0.93, math('MULTIPLY', wn.outputs['Value'], 0.07))
    col = mix(col, (0.90, 0.84, 0.72), math('MULTIPLY', wn.outputs['Value'], 0.3))
    col = mix(col, (0.0, 0.0, 0.0), math('SUBTRACT', 1.0, shade), 'MIX')
    col = mix(col, (0.80, 0.78, 0.74), math('MULTIPLY', math('SUBTRACT', noise(180.0, 3.0), 0.5), 0.3))
    L.new(col, b.inputs['Base Color'])
    rough = math('ADD', 0.14, math('MULTIPLY', noise(90.0, 2.0), 0.08))
    L.new(rough, b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.08
    bump.inputs['Distance'].default_value = 0.0005
    L.new(noise(260.0, 4.0, 0.6), bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    for meth in ('RANDOM_WALK', 'BURLEY'):
        try:
            b.subsurface_method = meth
            break
        except TypeError:
            continue
    set_inputs(b, Subsurface_Weight=0.45, Subsurface_Radius=(1.0, 0.85, 0.65), Subsurface_Scale=0.006, IOR=1.63,
               Coat_Weight=0.55, Coat_Roughness=0.05, Coat_IOR=1.34)
    return m


def mat_tongue():
    """Tongue: a deep pink-red that glows (full subsurface, redder deep
    down), wet, covered in tiny bumps (papillae: a fine Voronoi in the
    bump) and a little blotchy."""
    m, nt, b, _ = node_material('tongue')
    N, L = nt.nodes, nt.links
    math, mix, attr, noise = _nodes(nt)
    col = mix((0.40, 0.085, 0.095), (0.52, 0.16, 0.16), math('MULTIPLY', noise(18.0, 3.0), 0.8))
    L.new(col, b.inputs['Base Color'])
    vor = N.new('ShaderNodeTexVoronoi')
    vor.feature = 'F1'
    vor.inputs['Scale'].default_value = 260.0
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.35
    bump.inputs['Distance'].default_value = 0.0008
    L.new(vor.outputs['Distance'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    set_inputs(b, Roughness=0.42, Subsurface_Weight=1.0, Subsurface_Radius=(1.0, 0.25, 0.18), Subsurface_Scale=0.012,
               Coat_Weight=0.5, Coat_Roughness=0.12, Coat_IOR=1.34)
    return m


def mat_eye_inner():
    """White, iris and pupil painted on the ball by angle from the gaze (-Y in
    the ball's own frame): a black pupil, a warm brown iris with radial fibres
    and a dark limbal ring at its edge, then the white."""
    m, nt, b, _ = node_material('eye_inner')
    N, L = nt.nodes, nt.links

    def math(op, a, bb=None, v=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, src in enumerate((a, bb)):
            if src is None:
                continue
            if isinstance(src, (int, float)):
                n.inputs[i].default_value = src
            else:
                L.new(src, n.inputs[i])
        return n.outputs[0]

    tc = N.new('ShaderNodeTexCoord')
    nrm = N.new('ShaderNodeVectorMath')
    nrm.operation = 'NORMALIZE'
    L.new(tc.outputs['Object'], nrm.inputs[0])
    xyz = N.new('ShaderNodeSeparateXYZ')
    L.new(nrm.outputs['Vector'], xyz.inputs[0])
    ang = math('MULTIPLY', math('ARCCOSINE', math('MULTIPLY', xyz.outputs['Y'], -1.0)), 180.0 / math_pi())
    az = math('ARCTAN2', xyz.outputs['Z'], xyz.outputs['X'])
    span = FG.IRIS_DEG + 6.0
    t = math('DIVIDE', ang, span)
    ramp = N.new('ShaderNodeValToRGB')
    L.new(t, ramp.inputs['Fac'])
    el = ramp.color_ramp.elements
    stops = [(0.0, (0.004, 0.003, 0.003)), ((FG.PUPIL_DEG - 0.4) / span, (0.004, 0.003, 0.003)),
             ((FG.PUPIL_DEG + 1.2) / span, (0.30, 0.13, 0.06)), ((FG.IRIS_DEG * 0.72) / span, (0.20, 0.08, 0.045)),
             ((FG.IRIS_DEG - 1.5) / span, (0.035, 0.015, 0.012)), ((FG.IRIS_DEG + 1.0) / span, (0.86, 0.80, 0.76)),
             (1.0, (0.92, 0.88, 0.85))]
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        e = el.new(pos)
        e.color = (*col, 1)
    # Radial fibres: noise stretched along the radius, only inside the iris.
    fib_in = N.new('ShaderNodeCombineXYZ')
    L.new(math('MULTIPLY', az, 9.0), fib_in.inputs['X'])
    L.new(math('MULTIPLY', ang, 0.12), fib_in.inputs['Y'])
    noise = N.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 1.6
    noise.inputs['Detail'].default_value = 8.0
    L.new(fib_in.outputs['Vector'], noise.inputs['Vector'])
    inside = math('MULTIPLY', math('GREATER_THAN', ang, FG.PUPIL_DEG + 0.5), math('LESS_THAN', ang, FG.IRIS_DEG - 1.0))
    gain = math('ADD', 1.0, math('MULTIPLY', inside, math('MULTIPLY', math('SUBTRACT', noise.outputs['Fac'], 0.5), 1.6)))
    mix = N.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0
    # The Mix node has a float, a vector and a colour socket under each name:
    # by name alone the hidden float one is found and the link does nothing.
    def rgba(socks, name):
        return next(sk for sk in socks if sk.name == name and sk.type == 'RGBA')
    L.new(ramp.outputs['Color'], rgba(mix.inputs, 'A'))
    gcol = N.new('ShaderNodeCombineColor')
    for ch in ('Red', 'Green', 'Blue'):
        L.new(gain, gcol.inputs[ch])
    L.new(gcol.outputs['Color'], rgba(mix.inputs, 'B'))
    L.new(rgba(mix.outputs, 'Result'), b.inputs['Base Color'])
    set_inputs(b, Roughness=0.35, Subsurface_Weight=0.15, Subsurface_Radius=(1.0, 0.5, 0.4), Subsurface_Scale=0.01)
    return m


def math_pi():
    return math.pi


def mat_cornea():
    """Clear, smooth and wet (IOR of the cornea). Shadow rays pass straight
    through, or the shell would darken the iris it covers."""
    m, nt, b, out = node_material('cornea')
    set_inputs(b, Base_Color=(1, 1, 1, 1), Roughness=0.0, IOR=1.376, Transmission_Weight=1.0)
    lp = nt.nodes.new('ShaderNodeLightPath')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mix.inputs['Fac'])
    nt.links.new(b.outputs['BSDF'], mix.inputs[1])
    nt.links.new(tr.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return m


def area_light(name, loc, target, size, color, power):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'DISK'
    ld.size = size
    ld.color = color
    ld.energy = power
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = Vector(loc)
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    return ob


def build_look(a):
    """The look stage's scene: the figure with its materials, the lights,
    the world and a camera; returns (scene, camera, named shots, body?)."""
    sc = reset()
    out = a['out']
    os.makedirs(out, exist_ok=True)
    cycles(sc, int(a.get('samples') or 96), int(a.get('size', 900)))
    if str(a.get('hairlook', 'real')) == 'real':
        # Strands as 3D curves, not Blender's default rounded ribbons (flat
        # strips turned to the camera): round strands shadow each other the
        # way hair does, which fine hair needs to read as a mass.
        sc.cycles_curves.shape = 'THICK'
    h = float(a.get('h', 0.006))
    if str(a.get('mouthlook', 'slim')) == 'old':
        FG.LIP_SHAPE, FG.LIP_RED = FG.LIP_SHAPE_V1, FG.LIP_RED_V1   # the first, fuller lips
    # Keyed on the lid rims, so changing them re-meshes the skin (unkeyed,
    # the cache served the old mesh after a figure.py change).
    sk = sdf_part('skin', FG.skin, FG.SKIN_BOX, h, cache=True, key=skin_key(),
                  attrs_fn=lambda v, n: {k: ('POINT', x) for k, x in FG.skin_masks(v, n).items()})
    lips_real = str(a.get('liplook', 'real')) == 'real'
    if lips_real:
        # Lip attributes (figure.lip_masks) added to the cached mesh, so
        # tuning them needs no re-mesh. --liplook old: the soft 'lips' tint.
        add_attrs(sk, FG.lip_masks(PARTS['skin']['v']))
    sk.data.materials.append(mat_skin_preview() if a.get('preview_skin') else mat_skin(lips_real))
    if str(a.get('teethlook', 'real')) == 'real':
        # One tooth at a time with an enamel shader, and a tongue in the
        # mouth (--teethlook old: the white band).
        th = sdf_part('teeth', FG.teeth_real, FG.TEETH_REAL_BOX, 0.002, attrs_fn=lambda v, n: {
            k: ('POINT', x) for k, x in FG.teeth_attrs(v, n).items()})
        th.data.materials.append(mat_enamel())
        tg = sdf_part('tongue', FG.tongue, FG.TONGUE_BOX, 0.004)
        tg.data.materials.append(mat_tongue())
    else:
        th = sdf_part('teeth', FG.teeth, FG.TEETH_BOX, 0.003)
        th.data.materials.append(mat_teeth())
    strands = str(a.get('strands', '1')) != '0'
    asset = a.get('hairasset')   # a downloaded haircut in place of the sculpted hair
    if a.get('hair') and not asset:
        # Cached: the sculpt isn't changing while the strands are worked on
        # (delete meshcache/hair_* when it does).
        hr = sdf_part('hair', FG.hair, FG.HAIR_BOX, float(a.get('hair_h', 0.006)), cache=True, min_island=2000,
                      key=(FG.LOCKS, FG.RINGLET, FG.ROLL, FG.HAIR_MASS, FG.HAIR_BASE, FG.HAIRLINE.tolist(), FG.LOCK_SINK, FG.HAIR_GROOVE),
                      attrs_fn=lambda v, n: {k: ('POINT', x) for k, x in FG.hair_attrs(v, n).items()})
        hr.data.materials.append(mat_scalp('hair_scalp') if strands else mat_hair())
    if a.get('hair'):
        parts = [('brows', FG.brows, FG.BROW_BOX, 0.003), ('moustache', FG.moustache, FG.STACHE_BOX, 0.003),
                 ('goatee', FG.goatee, FG.GOATEE_BOX, 0.004)]
        if not strands:
            parts.append(('lashes', FG.lashes, FG.LASH_BOX, 0.0015))
        for nm, fn, box, hh in parts:
            ob = sdf_part(nm, fn, box, hh, cache=True, key=FG.FACE_HAIR_KEY.get(nm, ''))
            ob.data.materials.append(mat_scalp(nm) if strands else mat_hair(nm, rough=0.6, aniso=0.0, streak=0.0))
            if strands and nm in ('brows', 'moustache', 'goatee'):
                # Only roots for the strands: rendered, the dark matte shell
                # showed between the hairs as a flat grey patch (fh_zoom). The
                # skin under them is darkened instead (build_strands).
                ob.hide_render = True
        if strands:
            build_strands(a, head_hair=not asset)
        if asset:
            build_hair_asset(a, asset)
    body = bool(a.get('body'))
    if body:
        BD.configure(a.get('torso'), a.get('legs'))
        real_body = str(a.get('bodylook', 'real')) == 'real'
        BD.DETAIL = real_body      # --bodylook old: the plain v23 shapes and materials
        real_hand = str(a.get('handlook', 'real')) == 'real'
        BD.HAND_DETAIL = real_hand  # --handlook old: the plain hand and face skin
        build_body(float(a.get('bh', 0.006)), body_materials(real_body, real_hand))
        # The ground it stands on, dark, to catch its shadow (the base and box
        # come with the box stage).
        bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=2.2, depth=0.1, location=(0, -0.1, BD.Z_SOLE - 0.05))
        gnd = bpy.context.object
        gnd.name = 'ground'
        gm, _, gb, _ = node_material('ground')
        set_inputs(gb, Base_Color=(0.03, 0.02, 0.04, 1), Roughness=0.6)
        gnd.data.materials.append(gm)
    inner, cornea = mat_eye_inner(), mat_cornea()
    for side in (1, -1):
        c = FG.eyeball_center(side)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=FG.EYE_R - 0.003, location=tuple(c))
        ball = bpy.context.object
        ball.name = f'eye_inner_{side}'
        bpy.ops.object.shade_smooth()
        ball.data.materials.append(inner)
        cn = sdf_part(f'cornea_{side}', lambda p, s=side: FG.eyeball(p, s),
                      (c - (FG.EYE_R + 0.04), c + (FG.EYE_R + 0.04)), 0.0025)
        cn.data.materials.append(cornea)
    # The original's light (frame 0): a warm orange key high on the figure's
    # left (+X: that cheek and the forehead's left half are salmon), a deep
    # blue-violet fill on its right (that cheek and jaw go lilac), a magenta
    # rim behind. (Until look8 the key and fill were on the wrong sides.)
    tgt = (0.0, -0.4, 0.0)
    # (1400/380/900 W washed the skin out to pastel under AgX: look1.)
    # With the body, the same three lights stand back and aim at the middle
    # of the figure, a little stronger for the distance.
    sl, lt, lp = ((2.2, fig_frame()[0], 2.6) if body else (1.0, tgt, 1.0))
    area_light('key', Vector((3.4, -4.2, 2.4)) * sl, lt, 2.0 * sl, (1.0, 0.56, 0.34), float(a.get('key', 700)) * lp)
    area_light('fill', Vector((-4.2, -3.0, 0.2)) * sl, lt, 3.5 * sl, (0.30, 0.32, 1.0), float(a.get('fill', 450)) * lp)
    area_light('rim', Vector((-2.4, 3.4, 2.8)) * sl, lt, 1.8 * sl, (0.95, 0.40, 1.0), float(a.get('rim', 650)) * lp)
    sc.world = sc.world or bpy.data.worlds.new('World')
    if hasattr(sc.world, 'use_nodes'):
        sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background') if sc.world.node_tree else None
    if bg:
        bg.inputs['Color'].default_value = (0.020, 0.012, 0.040, 1)
    else:
        sc.world.color = (0.020, 0.012, 0.040)
    cam_d = bpy.data.cameras.new('look')
    cam_d.lens = 100
    cam = link(bpy.data.objects.new('look', cam_d))
    sc.camera = cam
    eye = tuple(FG.eyeball_center(1) + np.array([0.0, -0.15, 0.05]))
    shots = {'face34': ((0, -0.4, -0.25), 6.0, 32, 5), 'eye': (eye, 2.6, 12, 4), 'eye60': (eye, 2.2, 55, 6),
             'eyeside': (eye, 2.6, 70, 2),
             # The forehead lit from the front and from the original's q60 side:
             # a raking light shows a mound that a matcap can hide.
             'face': ((0, -0.45, 0.05), 6.5, 6, 6), 'brow60': ((0.1, -0.6, 0.2), 6.0, -54, 6),
             # Framed like the original's frame 0 (az 0.3, el -6), to set skin
             # and light side by side with it.
             'front': ((0, -0.4, -0.08), 6.3, 0.3, -6),
             # Whole head with hair, turned the way the original turns (to the
             # figure's right, -X).
             'head': ((0, -0.25, 0.15), 8.4, 0.3, -4), 'head34': ((0, -0.2, 0.15), 8.4, -35, 0),
             'head60': ((0, -0.1, 0.15), 8.4, -60, 0), 'headside': ((0, 0.0, 0.15), 8.4, -90, 0),
             # From behind (the hero's orbit passes there): where the ears
             # meet the wolf cut.
             'headback': ((0, 0.1, 0.0), 8.4, 180, 4), 'headbackR': ((0, 0.1, 0.0), 8.4, -150, 2),
             'headbackL': ((0, 0.1, 0.0), 8.4, 150, 2),
             # Moustache and goatee close up (quick facial-hair checks).
             'mouth': ((0, -0.75, -0.74), 3.1, 0.3, -6), 'mouth60': ((0, -0.6, -0.76), 3.1, -55, 0),
             'brows': ((0, -0.8, 0.40), 3.6, 0.3, 2), 'brows60': ((0.1, -0.7, 0.40), 3.2, -50, 2)}
    # The whole figure (body stage), from the original's figure angles.
    shots.update({nm: (*fig_frame(), az, el) for nm, (az, el) in FIG_VIEWS.items()})
    if body:
        # Close views of the body's details: the collar from the original's
        # f48 (back), f66 (side, the figure's right), f56 (back three-quarter)
        # angles and from the front; the figure's left hand.
        hw = BD.hand_wrist()
        hc = (float(hw[0]), float(hw[1]), float(hw[2]) - 0.25)
        shots.update({'fig_collar_back': ((0, 0.05, -1.12), 3.0, 180, 6), 'fig_collar_side': ((0, -0.05, -1.12), 3.0, -90, 6),
                      'fig_collar34': ((0, 0.0, -1.12), 3.0, -145, 6), 'fig_collar_front': ((0, -0.2, -1.18), 3.0, 0, 4),
                      'fig_hand': (hc, 2.4, 25, 4), 'fig_hand_front': (hc, 2.4, 0, 4), 'fig_hand_side': (hc, 2.4, 85, 4),
                      'fig_hand_close': ((hc[0] - 0.02, hc[1] - 0.02, hc[2] - 0.08), 1.35, 20, 8),
                      # Fabric and shoe close-ups (the premium pass): the
                      # sleeve and hem from three-quarter front, the shoes.
                      'fig_sleeve': ((0.75, -0.15, BD.Z_HEM + 0.30), 4.2, 30, 4),
                      'fig_hem': ((0.0, -0.2, BD.Z_HEM + 0.15), 4.4, 15, 6),
                      'fig_shoes': ((0.0, -0.25, BD.Z_SOLE + 0.22), 4.2, 22, 16),
                      'fig_legs': ((0.0, -0.15, BD.Z_SOLE + 0.75), 6.5, 18, 6)})
    return sc, cam, shots, body


def aim(cam, t, dist, az, el):
    """Camera at azimuth az (0 front, + toward the figure's left) and
    elevation el, `dist` from target t, looking at it."""
    aa, ee = math.radians(az), math.radians(el)
    d = Vector((math.sin(aa) * math.cos(ee), -math.cos(aa) * math.cos(ee), math.sin(ee)))
    cam.location = Vector(t) + d * dist
    cam.rotation_euler = (Vector(t) - cam.location).to_track_quat('-Z', 'Y').to_euler()


def stage_look(a):
    sc, cam, shots, body = build_look(a)
    out = a['out']
    only = a.get('views')
    for name, (t, dist, az, el) in shots.items():
        if only and name not in only.split(','):
            continue
        aa, ee = math.radians(az), math.radians(el)
        d = Vector((math.sin(aa) * math.cos(ee), -math.cos(aa) * math.cos(ee), math.sin(ee)))
        cam.location = Vector(t) + d * dist
        cam.rotation_euler = (Vector(t) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(out, f'look_{name}.png')
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'RENDERED look {name} in {time.time() - t0:.1f}s')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'look.blend'))


# ------------------------------------------------------------ anim stage
# Framings for animation (target, distance, azimuth, elevation; 100 mm).
ANIM_SHOTS = {
    # Head to mid-thigh from the waving (right, -X) side, room above for the hand.
    'wave': ((0.0, -0.10, -0.80), 22.0, -20.0, 4.0),
    'wave_front': ((0.0, -0.10, -0.80), 22.0, 0.0, 3.0),
    # The face close, for the blink and the eyes.
    'face': ((0.0, -0.40, -0.10), 9.0, -12.0, 2.0),
    # The mouth close, from the front and from his left (the smirk's side),
    # for judging the skin round the corners.
    'mouth': ((0.0, -0.75, -0.47), 3.4, -12.0, 2.0),
    'mouth_l': ((0.12, -0.70, -0.47), 3.4, 38.0, 2.0),
}
HEAD_RIDERS = ('teeth', 'tongue', 'brows', 'moustache', 'goatee', 'lashes', 'hair')


def split_sides(name, mat, keep_name=None):
    """A mirrored part (both hands in one mesh) as one object per side,
    `<name>_L` (+X) and `<name>_R`; the original object is removed."""
    P = PARTS[name]
    v, q, n, at = P['v'], P['q'], P['n'], P['attrs']
    out = {}
    for sd, keep in (('L', v[:, 0] >= 0), ('R', v[:, 0] < 0)):
        idx = np.full(len(v), -1, np.int64)
        idx[keep] = np.arange(int(keep.sum()))
        qk = keep[q].all(1)
        nm = f'{keep_name or name}_{sd}'
        ob = make_mesh(nm, v[keep], idx[q[qk]], n[keep], {k: (dom, arr[keep]) for k, (dom, arr) in at.items()})
        ob.data.materials.append(mat)
        out[sd] = ob
    bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    return out


CLAY_COLORS = dict(BODY_CLAY, sleeves=BODY_CLAY['sweater'], skin=(0.82, 0.66, 0.56, 1), hand=(0.82, 0.66, 0.56, 1), eye=(0.92, 0.92, 0.90, 1),
                   cornea=(0.92, 0.92, 0.90, 1), teeth=(0.95, 0.95, 0.92, 1), tongue=(0.7, 0.35, 0.35, 1))


# ------------------------------------------------------------ hero set
# The hero's stage, now that the box is gone (Phase 2): a dark velvet floor;
# a back wall behind the figure (as seen from the final front camera) that
# catches three spotlights, purple / teal / purple, the way the original's
# box wall did; a purple-blue wash on that wall for the opening close-ups
# (the original's frame 1 background); a dusky purple world for the angles
# that look away from the wall. The wall stands at y = HERO_WALL_Y, beyond
# the camera's orbit when it passes behind him.
HERO_WALL_Y = 10.0
HERO_SPOTS = {  # name: (x on the wall, colour, watts)
    'spot_l': (-5.0, (0.62, 0.22, 1.0), 12000.0),
    'spot_c': (0.0, (0.12, 0.80, 0.85), 10000.0),
    'spot_r': (5.0, (0.78, 0.24, 1.0), 12000.0),
}


def mat_velvet(name='velvet', color=(0.030, 0.016, 0.046), sheen=1.0):
    """Dark crushed velvet: a deep purple with a sheen (velvet's pile
    catches light at grazing angles) and a fine mottled bump."""
    m, nt, b, _ = node_material(name)
    N, L = nt.nodes, nt.links
    set_inputs(b, Base_Color=(*color, 1.0), Roughness=0.9, Sheen_Weight=sheen, Sheen_Roughness=0.35,
               Sheen_Tint=(0.55, 0.38, 0.85, 1.0))
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 9.0
    nz.inputs['Detail'].default_value = 8.0
    nz.inputs['Roughness'].default_value = 0.65
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    L.new(nz.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def spot_light(name, loc, target, color, power, size_deg=34.0, blend=0.55, radius=0.25):
    ld = bpy.data.lights.new(name, 'SPOT')
    ld.color = color
    ld.energy = power
    ld.spot_size = math.radians(size_deg)
    ld.spot_blend = blend
    ld.shadow_soft_size = radius
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = Vector(loc)
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    return ob


def hero_set(sc):
    """Build the hero stage; returns {light name: (object, base watts)}."""
    zf = float(BD.Z_SOLE)
    old = bpy.data.objects.get('ground')
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    # The floor darker and with less sheen than the wall: seen at a grazing
    # angle a full sheen lit it into a pale lilac plane (animatic v1).
    vel = mat_velvet('velvet_floor', (0.012, 0.007, 0.020), sheen=0.3)
    bpy.ops.mesh.primitive_circle_add(vertices=192, radius=60.0, fill_type='NGON', location=(0.0, 0.0, zf))
    floor = bpy.context.object
    floor.name = 'stage_floor'
    floor.data.materials.append(vel)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, HERO_WALL_Y, zf + 12.0), rotation=(math.radians(90.0), 0.0, 0.0))
    wall = bpy.context.object
    wall.name = 'stage_wall'
    wall.scale = (70.0, 24.0, 1.0)
    wall.data.materials.append(mat_velvet('velvet_wall', (0.034, 0.020, 0.060), sheen=0.6))
    lights = {}
    for nm, (x, col, w) in HERO_SPOTS.items():
        # Above the final frame, close to the wall and raking down it. The
        # cone's wall-side edge meets the wall offset / tan(tilt + half
        # angle) below the light: here about 3 units, at the end frame's top
        # edge (zf + 8.7 at the wall), so each beam enters from the top and
        # fades down the wall, as in the original's box. (Lower, each beam
        # was an ellipse with dark wall above it: animatic v2. Higher and
        # nearer the wall, only their dim tails showed: v1.)
        ob = spot_light(nm, (x, HERO_WALL_Y - 1.6, zf + 11.5), (x, HERO_WALL_Y, zf + 0.5), col, w, size_deg=40.0, blend=0.75)
        lights[nm] = (ob, w)
    wash = area_light('wash', Vector((0.0, HERO_WALL_Y - 6.0, zf + 1.5)), Vector((0.0, HERO_WALL_Y, zf + 4.5)), 10.0,
                      (0.40, 0.30, 1.0), 3500.0)
    lights['wash'] = (wash, 3500.0)
    # The Contact rim (clips.LEAN_RIM), made at 0 W: only clips that key
    # 'rim' in their lights turn it on, so the hero and its other clips are
    # unchanged.
    import clips as CL
    rim = getattr(CL, 'LEAN_RIM', None)
    if rim:
        ob = area_light('rim', Vector(rim['loc']), Vector(rim['target']), rim['size'], rim['color'], 0.0)
        lights['rim'] = (ob, rim['watts'])
    lights['_wall'] = (wall, 0.0)
    nt = sc.world.node_tree
    bg = nt.nodes.get('Background') if nt else None
    if bg:
        bg.inputs['Color'].default_value = (0.022, 0.016, 0.050, 1)
        # What the camera sees where there is no wall (the orbit behind him,
        # frames ~30-90): the original's purple-blue velvet backdrop, a
        # vertical gradient mottled by noise. Camera rays only, so it lights
        # nothing: a brighter world would have filled in his shadow side.
        N, L = nt.nodes, nt.links
        out = next(n for n in N if n.type == 'OUTPUT_WORLD')
        tc, sep = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeSeparateXYZ')
        L.new(tc.outputs['Generated'], sep.inputs['Vector'])
        ramp = N.new('ShaderNodeValToRGB')
        cr = ramp.color_ramp
        cr.elements[0].position, cr.elements[0].color = 0.0, (0.020, 0.012, 0.040, 1)
        cr.elements[1].position, cr.elements[1].color = 1.0, (0.016, 0.010, 0.036, 1)
        mid = cr.elements.new(0.45)
        mid.color = (0.060, 0.034, 0.150, 1)
        mr = N.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = -0.25, 0.55
        L.new(sep.outputs['Z'], mr.inputs['Value'])
        L.new(mr.outputs['Result'], ramp.inputs['Fac'])
        nz = N.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 3.0
        nz.inputs['Detail'].default_value = 6.0
        L.new(tc.outputs['Generated'], nz.inputs['Vector'])
        mot = N.new('ShaderNodeMix')
        mot.data_type = 'RGBA'
        mot.blend_type = 'MULTIPLY'
        mot.inputs['Factor'].default_value = 0.6
        rgba = [i for i in mot.inputs if i.type == 'RGBA']
        L.new(ramp.outputs['Color'], rgba[0])
        L.new(nz.outputs['Fac'], rgba[1])
        mul = N.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = 1.6
        back = N.new('ShaderNodeBackground')
        L.new(next(o for o in mot.outputs if o.type == 'RGBA'), back.inputs['Color'])
        lp, mix = N.new('ShaderNodeLightPath'), N.new('ShaderNodeMixShader')
        L.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
        L.new(bg.outputs['Background'], mix.inputs[1])
        L.new(back.outputs['Background'], mix.inputs[2])
        L.new(mix.outputs['Shader'], out.inputs['Surface'])
        back.inputs['Strength'].default_value = 1.6
        N.remove(mul)
    return lights


FACE_CURVES = ('brows_strands', 'moustache_strands', 'goatee_strands', 'lash_strands', 'lower_lash_strands')


def face_rig(RG):
    """The face's expression channels (face.py) on the skin, teeth, tongue
    and facial hair: returns [(object, {input: data path})] to key."""
    import face as FC

    def lids(pts, per=None):
        u, ang, c = RG.blink_rotation(pts, per)
        src = pts if per is None else pts[per]
        side = np.where(src[:, 0] >= 0, F(1.0), F(-1.0))
        sl, sr = FC.squint_angles(ang, side)
        return u, ang, c, sl, sr

    out = []
    sv = PARTS['skin']['v']
    out.append((bpy.data.objects['skin'], RG.add_face(bpy.data.objects['skin'], FC.fields(sv), lids(sv))))
    for nm in ('teeth', 'tongue'):
        ob = bpy.data.objects.get(nm)
        if ob is None or nm not in PARTS:
            continue
        at = {k: arr for k, (dom, arr) in PARTS[nm]['attrs'].items()}
        if nm == 'teeth' and 'tooth_id' not in at:
            continue
        out.append((ob, RG.add_face(ob, FC.fields(PARTS[nm]['v'], nm, at))))
    for nm in FACE_CURVES:
        ob = bpy.data.objects.get(nm)
        if ob is None:
            continue
        cu = ob.data
        pts = np.zeros(len(cu.points) * 3, F)
        cu.position_data.foreach_get('vector', pts)
        pts = pts.reshape(-1, 3)
        per = np.repeat(np.array([cv.first_point_index for cv in cu.curves]), [cv.points_length for cv in cu.curves])
        # Each hair moves as its root does, so it stays whole.
        fx = FC.fields(pts[per])
        out.append((ob, RG.add_face(ob, fx, lids(pts, per) if 'lash' in nm else None)))
    return out


def overlay_meta(sc, cam, rig, pivots, spec, clip, shot_dir, w, h):
    """cells.json beside an overlay set's crops, for scripts/encode-alive.mjs
    and the page: the region, the cells, and where things land in the frame
    (fractions of width and height, top-left), measured on the cell that is
    the hero frame itself: `eyes`, the point between the eyeballs (the page
    aims the gaze from there), and `figure`, his box on screen (what a click
    has to land on)."""
    import json
    from bpy_extras.object_utils import world_to_camera_view
    cells = spec.get('cells') or []
    base = next((i for i, c in enumerate(cells)
                 if c.get('t') == 0 or (c.get('set') in ('gaze', 'head') and not any(c.get(k) for k in ('gx', 'gy', 'hx', 'hy')))), 0)
    sc.frame_set(base + 1)
    dg = bpy.context.evaluated_depsgraph_get()

    def uv(p):
        q = world_to_camera_view(sc, cam, Vector(p))
        return [round(q.x, 5), round(1.0 - q.y, 5)]

    eyes = sum((pv.matrix_world.translation for pv in pivots), Vector()) / len(pivots)
    xs, ys = [], []
    for ob in bpy.data.objects:
        if ob.type not in ('MESH', 'CURVES') or ob.hide_render:
            continue
        if ob.parent != rig and not any(m.type == 'ARMATURE' for m in getattr(ob, 'modifiers', [])):
            continue
        ev = ob.evaluated_get(dg)
        for c in ev.bound_box:
            x, y = uv(ev.matrix_world @ Vector(c))
            xs.append(x)
            ys.append(y)
    meta = dict(clip=clip, base=spec.get('base'), fps=spec['fps'], res=[2560, 1440],
                region=list(spec['region']), sub={k: list(v) for k, v in (spec.get('sub') or {}).items()},
                cells=cells, base_cell=base,
                anchors=dict(eyes=uv(eyes), figure=[min(xs), min(ys), max(xs), max(ys)] if xs else None),
                rendered=dict(res=[w, h], samples=sc.cycles.samples))
    with open(os.path.join(shot_dir, 'cells.json'), 'w') as fh:
        json.dump(meta, fh, indent=1)
    print(f'OVERLAY {clip}: {len(cells)} cells, eyes at {meta["anchors"]["eyes"]}, figure {meta["anchors"]["figure"]}')


def reset_anim(rig):
    """Between the clips of a multi-clip run: drop every key (objects and
    their data: camera lens and f-stop, light energy) and put the pose back
    at rest, or a bone the next clip doesn't key would keep the last angle."""
    for ob in bpy.data.objects:
        if ob.animation_data:
            ob.animation_data_clear()
        d = getattr(ob, 'data', None)
        if d is not None and getattr(d, 'animation_data', None):
            d.animation_data_clear()
    for pb in rig.pose.bones:
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
    for ob in [o for o in bpy.data.objects if o.get('clip_prop')]:
        bpy.data.objects.remove(ob, do_unlink=True)


def clip_props(spec, link, catcher):
    """A clip's set pieces (clips.py `props`): boxes such as the Contact
    form card he leans on, standing in for a page element. A prop is
    dict(name, center, size (width along `right`, depth, height), right (a
    horizontal unit vector: the box's width axis)). In a --catcher render a
    prop turns shadow catcher like the floor (his shadow on the card lands in
    the alpha, over the real card on the page); otherwise it is a pale frosted
    panel, so the clay and look renders show the contact."""
    obs = []
    for p in spec.get('props', []):
        if p.get('glb'):
            obs += glb_prop(p, catcher)
            continue
        if p.get('holdout'):
            obs.append(holdout_prop(p))
            continue
        if p.get('word'):
            obs.append(word_prop(p))
            continue
        cx, cy, cz = p['center']
        w, d, h = p['size']
        rx, ry = p['right']
        fx, fy = -ry, rx                    # depth axis: away from the camera side
        corners = []
        for sz in (-0.5, 0.5):
            for sy in (-0.5, 0.5):
                for sx in (-0.5, 0.5):
                    corners.append((cx + sx * w * rx + sy * d * fx, cy + sx * w * ry + sy * d * fy, cz + sz * h))
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        me = bpy.data.meshes.new(p['name'])
        me.from_pydata(corners, [], faces)
        me.update()
        ob = link(bpy.data.objects.new(p['name'], me))
        ob['clip_prop'] = True
        ob.color = (0.86, 0.86, 0.9, 1)
        if catcher:
            ob.is_shadow_catcher = True
        else:
            m = bpy.data.materials.new(p['name'] + '_mat')
            m.use_nodes = True
            bsdf = m.node_tree.nodes.get('Principled BSDF')
            bsdf.inputs['Base Color'].default_value = (0.78, 0.76, 0.86, 1)
            bsdf.inputs['Roughness'].default_value = 0.4
            me.materials.append(m)
        obs.append(ob)
    return obs


def holdout_prop(p):
    """A flat cut-out (clips.py `props` with `holdout`, its four corners in
    order): what of him is behind it leaves the picture. Seen by the camera
    only, so it neither shades him nor takes his shadow."""
    me = bpy.data.meshes.new(p['name'])
    me.from_pydata([tuple(c) for c in p['holdout']], [], [(0, 1, 2, 3)])
    me.update()
    ob = link(bpy.data.objects.new(p['name'], me))
    ob['clip_prop'] = True
    ob['still'] = True
    ob.color = (0.86, 0.86, 0.9, 1)
    ob.is_holdout = True
    for k in ('diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'):
        setattr(ob, 'visible_' + k, False)
    return ob


def word_prop(p):
    """A word of the page he handles (clips.py `props` with `word`: outlines in
    em; `em` his units to one; `nail` the point it turns on, in em, and `at`,
    where that is in his world; `depth`, half its thickness). The page draws
    the word itself, so the camera never sees this one: it shades him and
    throws its light on him. The front pass (`front`) turns it into a
    shadow catcher, for his hands' shadows on the letters."""
    import json
    with open(os.path.join(ROOT, p['word']), encoding='utf-8') as fh:
        lines = json.load(fh)
    cu = bpy.data.curves.new(p['name'], 'CURVE')
    cu.dimensions, cu.fill_mode, cu.extrude = '2D', 'BOTH', p['depth']
    for pts in lines:
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        sp.points.foreach_set('co', [c for u, v in pts for c in ((u - p['nail'][0]) * p['em'], (v - p['nail'][1]) * p['em'], 0.0, 1.0)])
        sp.use_cyclic_u = True
    tmp = link(bpy.data.objects.new(p['name'] + '_curve', cu))
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp, do_unlink=True)
    me.transform(Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))      # stood up, facing the viewer
    m = bpy.data.materials.new(p['name'] + '_mat')
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (0.85, 0.85, 0.86, 1)
    b.inputs['Roughness'].default_value = 0.8
    me.materials.clear()
    me.materials.append(m)
    ob = link(bpy.data.objects.new(p['name'], me))
    ob.location = Vector(p['at'])
    ob['clip_prop'], ob['still'], ob['word'] = True, True, True
    ob.color = (0.86, 0.86, 0.9, 1)
    ob.visible_camera = False
    return ob


def front_pass(sc, props, spec, path, w, h):
    """What of him is nearer the viewer than the page's word, and his shadow on
    its letters, on a transparent film: the page lays it over the word, and
    the whole of him under it. `front`: the cut's corners (a flat cut-out the
    camera sees, everything behind it gone) and the part of the frame to
    trace (px of the clip's `crop` frame)."""
    cut = bpy.data.objects.get('front_cut')
    if cut is None:
        cut = holdout_prop(dict(name='front_cut', holdout=spec['front']['cut']))
    words = [ob for ob in props if ob.get('word')]
    floor = bpy.data.objects.get('stage_floor')
    r, keep = sc.render, {}
    for k in ('border_min_x', 'border_max_x', 'border_min_y', 'border_max_y', 'use_border', 'use_crop_to_border', 'filepath'):
        keep[k] = getattr(r, k)
    k = w / spec['crop']['of'][0]
    x, y, bw, bh = (round(v * k) for v in spec['front']['box'])
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = (x + 0.25) / w, (x + bw + 0.25) / w
    r.border_min_y, r.border_max_y = (h - y - bh + 0.25) / h, (h - y + 0.25) / h
    cut.hide_render = False
    for ob in words:
        ob.visible_camera, ob.is_shadow_catcher = True, True
    seen = floor.visible_camera if floor else True
    if floor:
        floor.visible_camera = False
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    cut.hide_render = True
    for ob in words:
        ob.visible_camera, ob.is_shadow_catcher = False, False
    if floor:
        floor.visible_camera = seen
    for k, v in keep.items():
        setattr(r, k, v)


def glb_materials(obs, p):
    """The set piece's colours, for the light it throws back on him. The
    site's exporter keeps a mesh's colour in its vertex colours and its wood,
    brick and plaster in shared tiles the page multiplies in, twice (stage.js):
    a tile's mean colour is enough for a bounce."""
    tiles = p.get('tiles') or {}
    for m in {sl.material for ob in obs for sl in ob.material_slots if sl.material}:
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
        if bsdf is None or m.name.startswith('glass'):
            continue
        name = m.name.rsplit('.', 1)[0] if m.name[-4:-3] == '.' else m.name
        users = [ob for ob in obs if any(sl.material == m for sl in ob.material_slots)]
        col = next((ob.data.color_attributes[0].name for ob in users if len(ob.data.color_attributes)), None)
        if col is None:
            continue
        N, L = m.node_tree.nodes, m.node_tree.links
        at = N.new('ShaderNodeVertexColor')
        at.layer_name = col
        mx = N.new('ShaderNodeVectorMath')
        mx.operation = 'MULTIPLY'
        mx.inputs[1].default_value = tiles.get(name, (1.0, 1.0, 1.0))
        L.new(at.outputs['Color'], mx.inputs[0])
        L.new(mx.outputs['Vector'], bsdf.inputs['Base Color'])


def clip_lamps(sc, spec):
    """A clip's own lamps (clips.py `lamps`) in place of the hero's: every
    light in the scene leaves and these come in, named, at their watts, so a
    state's `lights` turns each up and down like the hero's. `world` is the
    ambient light, keyed under that name."""
    for ob in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(ob, do_unlink=True)
    out = {}
    for l in spec['lamps']:
        if l.get('kind') == 'point':
            ld = bpy.data.lights.new(l['name'], 'POINT')
            ld.color, ld.energy, ld.shadow_soft_size = l['color'], l['watts'], l['size']
            ob = link(bpy.data.objects.new(l['name'], ld))
            ob.location = Vector(l['loc'])
        else:
            ob = area_light(l['name'], l['loc'], l['target'], l['size'], l['color'], l['watts'])
        out.setdefault(l.get('group', l['name']), []).append((ob, l['watts']))
    w = spec.get('world')
    if w:
        nt = sc.world.node_tree
        nt.nodes.clear()
        bg, o = nt.nodes.new('ShaderNodeBackground'), nt.nodes.new('ShaderNodeOutputWorld')
        nt.links.new(bg.outputs['Background'], o.inputs['Surface'])
        bg.inputs['Color'].default_value = (*w['color'], 1.0)
        bg.inputs['Strength'].default_value = w['strength']
        out['world'] = [(bg, w['strength'])]
    return out


def cut_box(ob, lo, hi):
    """Remove an object's faces whose middle (world) lies between lo and hi."""
    me = ob.data
    n = len(me.polygons)
    c = np.zeros(n * 3, F)
    me.polygons.foreach_get('center', c)
    M = np.array(ob.matrix_world, float)
    c = c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    inside = np.where(((c > lo) & (c < hi)).all(1))[0]
    if not len(inside):
        return
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in inside], context='FACES')
    bm.to_mesh(me)
    bm.free()
    print(f'cut {len(inside)} of {n} faces from {ob.name}', flush=True)


def glb_prop(p, catcher):
    """A whole scene as a set piece (clips.py `props` with `glb`): every mesh
    of a glTF file (y up, which Blender's importer turns into (x, -z, y)),
    scaled by `scale` and moved by `offset` into his world. The Retail
    diorama he leans on in Work: in a --catcher render a shadow catcher (it
    hides what of him is behind it, and takes his shadow, over the live
    scene on the page). `cut`: boxes in his world, (low corner, high corner);
    faces whose middle lies in one are left out."""
    path = p['glb'] if os.path.isabs(p['glb']) else os.path.join(ROOT, p['glb'])
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [ob for ob in bpy.data.objects if ob not in before]
    M = Matrix.Translation(Vector(p.get('offset', (0.0, 0.0, 0.0)))) @ Matrix.Scale(float(p.get('scale', 1.0)), 4)
    world = {ob: ob.matrix_world.copy() for ob in new}
    obs = []
    for ob in new:
        if ob.type != 'MESH':
            continue
        ob.parent = None
        ob.matrix_world = M @ world[ob]
        ob['clip_prop'] = True
        ob['still'] = True                      # no anchors: the page has this scene itself
        for lo, hi in p.get('cut', ()):
            cut_box(ob, lo, hi)
        ob.color = (0.86, 0.86, 0.9, 1)
        if catcher:
            ob.is_shadow_catcher = True
        obs.append(ob)
    for ob in new:
        if ob.type != 'MESH':
            bpy.data.objects.remove(ob, do_unlink=True)
    glb_materials(obs, p)
    print(f'glb prop {p["name"]}: {len(obs)} meshes from {path}', flush=True)
    return obs


_PAPER_HANDLERS = []


def paper_sim_data(states):
    """anim/paper_sim.py's sheet, if the clip's states ask for it."""
    if not any(st.get('paper_sim') is not None for st in states):
        return None
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', 'contact_paper.npz')
    if not os.path.exists(p):
        print('paper: no anim/contact_paper.npz, the sheet stays a card', flush=True)
        return None
    z = np.load(p)
    return dict(verts=z['verts'], nx=int(z['nx']), ny=int(z['ny']), thick=float(z['thick']))


def paper_follow_sim(ob, verts, fmap):
    """Each frame the sheet takes the simulation's shape (world positions; the
    object stays at the origin), set before the frame is evaluated, so renders
    and the page's anchors (prop_anchors) both see it."""
    for h in _PAPER_HANDLERS:
        if h in bpy.app.handlers.frame_change_pre:
            bpy.app.handlers.frame_change_pre.remove(h)
    _PAPER_HANDLERS.clear()
    me = ob.data

    def follow(scene, depsgraph=None):
        t = fmap.get(scene.frame_current)
        if t is not None:
            me.vertices.foreach_set('co', verts[t].ravel())
            me.update()
    bpy.app.handlers.frame_change_pre.append(follow)
    _PAPER_HANDLERS.append(follow)


def paper_print(me, m, bsdf, idx, nx, ny, n_faces):
    """The résumé printed on the simulated sheet (anim/paper_print.py's
    atlas: left half the top face, page 2; right half the bottom face, page
    1). Each page's top is at the sheet's +u short edge, the one the hand
    pinches, and each reads unmirrored from its own side: from above the top
    face, the page's right is -v; from below the bottom face, +v. The rim
    takes the margin's plain paper. Without the atlas the sheet stays plain."""
    p = os.path.join(HERE, 'anim', 'paper_print.jpg')
    if not os.path.exists(p):
        print('paper: no anim/paper_print.jpg, the sheet stays plain', flush=True)
        return
    side_of = {k: key for key, k in idx.items()}   # vertex -> (side, i, j)
    uv = me.uv_layers.new(name='print')
    for poly in me.polygons:
        for li in poly.loop_indices:
            side, i, j = side_of[me.loops[li].vertex_index]
            un, vn = i / (nx - 1) - 0.5, j / (ny - 1) - 0.5
            if poly.index >= n_faces:
                uv.data[li].uv = (0.01, 0.5)                       # the rim: the margin
            elif side == 't':
                uv.data[li].uv = ((0.5 - vn) * 0.5, 0.5 + un)
            else:
                uv.data[li].uv = (0.5 + (0.5 + vn) * 0.5, 0.5 + un)
    nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(p, check_existing=True)
    tex.interpolation = 'Cubic'
    tex.extension = 'EXTEND'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])


def clip_paper(spec, link, clay, sim=None):
    """The résumé sheet of the Contact act (a clip with `paper=(long, short)`):
    a thin card, keyed per frame from the clip's state `paper` (centre, long
    axis, short axis in the world; None hides it). Off-white, so it reads as
    paper against the stage in clay and lit alike. With `sim`
    (paper_sim_data) it is paper: the simulation's grid, 2 mm thick, its
    shape set every frame (paper_follow_sim)."""
    size = spec.get('paper')
    if not size:
        return None
    L, S, T = size[0], size[1], 0.006
    # A grid sheet (top and bottom faces, closed at the rim). Flat, it is a
    # line from the page camera's 3 degrees; the 'curl' shape key lifts its
    # ends and bows it a little across, the way a sheet lies on a floor, so
    # it reads as paper (keyed per frame: curled on the floor, easing flatter
    # once it is lifted, see the anim stage).
    nx, ny = 13, 9
    if sim is not None:
        nx, ny, T = sim['nx'], sim['ny'], sim['thick']
    us, vs_ = np.linspace(-0.5, 0.5, nx), np.linspace(-0.5, 0.5, ny)
    idx = {}
    verts = []
    for side, z in (('t', T / 2), ('b', -T / 2)):
        for j, v in enumerate(vs_):
            for i, u in enumerate(us):
                idx[side, i, j] = len(verts)
                verts.append((u * L, v * S, z))
    faces = []
    for i in range(nx - 1):
        for j in range(ny - 1):
            faces.append((idx['t', i, j], idx['t', i + 1, j], idx['t', i + 1, j + 1], idx['t', i, j + 1]))
            faces.append((idx['b', i, j], idx['b', i, j + 1], idx['b', i + 1, j + 1], idx['b', i + 1, j]))
    rim = [(i, 0) for i in range(nx - 1)] + [(nx - 1, j) for j in range(ny - 1)] + \
          [(i, ny - 1) for i in range(nx - 1, 0, -1)] + [(0, j) for j in range(ny - 1, 0, -1)]
    for k in range(len(rim)):
        (i0, j0), (i1, j1) = rim[k], rim[(k + 1) % len(rim)]
        faces.append((idx['b', i0, j0], idx['b', i1, j1], idx['t', i1, j1], idx['t', i0, j0]))
    me = bpy.data.meshes.new('paper')
    me.from_pydata(verts, [], faces)
    me.update()
    n_faces = 2 * (nx - 1) * (ny - 1)
    for k, poly in enumerate(me.polygons):
        # the faces smooth (a bent sheet), the rim flat: a crisp paper edge,
        # not the rounded cushion smooth shading made of a closed slab
        poly.use_smooth = k < n_faces or sim is None
    ob = link(bpy.data.objects.new('paper', me))
    ob['clip_prop'] = True
    # the top face's corners, (-x,-y) (+x,-y) (+x,+y) (-x,+y): what props.json records
    ob['anchor_idx'] = [idx['t', 0, 0], idx['t', nx - 1, 0], idx['t', nx - 1, ny - 1], idx['t', 0, ny - 1]]
    if sim is not None:
        me.vertices.foreach_set('co', sim['verts'][0].ravel())
        me.update()
        ob.color = (0.97, 0.96, 0.93, 1)
        if not clay:
            m = bpy.data.materials.new('paper_mat')
            m.use_nodes = True
            bsdf = m.node_tree.nodes.get('Principled BSDF')
            bsdf.inputs['Base Color'].default_value = (0.92, 0.91, 0.88, 1)
            bsdf.inputs['Roughness'].default_value = 0.6
            paper_print(me, m, bsdf, idx, nx, ny, n_faces)
            me.materials.append(m)
        return ob
    ob.shape_key_add(name='flat')
    sk = ob.shape_key_add(name='curl', from_mix=False)
    for (side, i, j), k in idx.items():
        u, v = us[i] * 2, vs_[j] * 2
        sk.data[k].co.z += 0.055 * u * u + 0.016 * v * v
    ob.color = (0.97, 0.96, 0.93, 1)
    ob.rotation_mode = 'XYZ'
    if not clay:
        m = bpy.data.materials.new('paper_mat')
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Base Color'].default_value = (0.92, 0.91, 0.88, 1)
        bsdf.inputs['Roughness'].default_value = 0.6
        me.materials.append(m)
    return ob


def prop_anchors(sc, cam, obs, frames, shot_dir):
    """Where each prop's front corners land in the image (fractions, y down),
    for placing the page element under the render (props.json)."""
    import json
    from bpy_extras.object_utils import world_to_camera_view
    out = {}
    # a whole diorama's vertices on every frame took longer than the render
    obs = [ob for ob in obs if not ob.get('still')]
    for f in frames if obs else ():
        sc.frame_set(f)
        for ob in obs:
            if ob.get('anchor_idx') is not None:
                if ob.hide_render:
                    continue
                vv = [ob.data.vertices[i].co for i in ob['anchor_idx']]
            else:
                vv = [v.co for v in ob.data.vertices]
            pts = [world_to_camera_view(sc, cam, ob.matrix_world @ co) for co in vv]
            out.setdefault(ob.name, {})[str(f)] = [[round(p.x, 5), round(1.0 - p.y, 5), round(p.z, 4)] for p in pts]
    with open(os.path.join(shot_dir, 'props.json'), 'w') as fh:
        json.dump(out, fh, indent=1)


def stage_anim(a):
    """Rig the look-stage figure (rig.py) and render a clip (clips.py):

        --stage anim --body 1 --clip hello_wave --shot wave --res 960x540
        [--frames a-b] [--clay 1] [--samples N] [--hair 1 --hairasset ...]

    Frames go to <out>/<clip>_<shot>[_clay]/f_0001.png ... ; --clay renders
    Workbench clay (fast, for judging the deformation)."""
    import clips as CL
    import rig as RG
    REST['on'] = True
    a['body'] = a.get('body') or 1
    clay = str(a.get('clay', '0')) == '1'
    names = str(a.get('clip', 'hello_wave')).split(',')
    # A clip may let the collar go with the neck (rig.collar_share): one rig, so
    # every clip of a run must want the same.
    RG.COLLAR_FOLLOW = float(CL.CLIPS[names[0]].get('collar', 0.0))
    if any(float(CL.CLIPS[c].get('collar', 0.0)) != RG.COLLAR_FOLLOW for c in names):
        raise SystemExit('these clips want different collars: render them apart')
    sc, cam, _, _ = build_look(a)
    bh = float(a.get('bh', 0.006))
    hand_mat = bpy.data.objects['hands'].data.materials[0]
    fist = split_sides('hands', hand_mat, 'hand')
    BD.HAND_POSE = 'open'
    sdf_part('hands_open', BD.hands, BD.hand_box(), bh * (0.4 if BD.HAND_DETAIL else 0.6), cache=True, key=BD.key() + BD.hand_key(),
             attrs_fn=lambda v, n: {k: ('POINT', x) for k, x in BD.attrs('hands', v, n).items()})
    BD.HAND_POSE = 'fist'
    opened = split_sides('hands_open', hand_mat, 'hand_open')
    # The hands' other shapes (body.hand_table), as the clips' frames name
    # them (`hand_R`, `hand_L`): each its own mesh, shown on its frames.
    right, left = dict(fist=fist['R'], open=opened['R']), dict(fist=fist['L'], open=opened['L'])
    wanted = {s: {CL.CLIPS[c]['fn'](f).get(f'hand_{s}', 'fist') for c in names for f in range(CL.CLIPS[c]['frames'])} for s in 'LR'}
    for kind in sorted((wanted['L'] | wanted['R']) - set(right)):
        BD.HAND_POSE = kind
        sdf_part(f'hands_{kind}', BD.hands, BD.hand_box(), bh * (0.4 if BD.HAND_DETAIL else 0.6), cache=True,
                 key=(BD.key() + BD.hand_key(), BD.hand_table(kind)), attrs_fn=lambda v, n: {k: ('POINT', x) for k, x in BD.attrs('hands', v, n).items()})
        BD.HAND_POSE = 'fist'
        both = split_sides(f'hands_{kind}', hand_mat, f'hand_{kind}')
        for s, hands in (('L', left), ('R', right)):
            if kind in wanted[s]:
                hands[kind] = both[s]
            else:
                bpy.data.objects.remove(both[s], do_unlink=True)

    # The sweater as torso and sleeves, apart (body.sweater_torso, sleeves).
    sw = bpy.data.objects['sweater']
    sw_mat = sw.data.materials[0]
    bpy.data.objects.remove(sw, do_unlink=True)
    lo, hi = BD.PARTS['sweater'][1]
    for nm, fn in (('sweater_body', BD.sweater_torso), ('sleeves', BD.sleeves)):
        ob = sdf_part(nm, fn, (lo, hi), bh, cache=True, key=(BD.key(), nm),
                      attrs_fn=lambda v, n: {'rib': ('POINT', BD.rib_mask(v))})
        ob.data.materials.append(sw_mat)

    rig = RG.build_rig(link)
    skin = bpy.data.objects['skin']
    face_keys = face_rig(RG)
    RG.bind(skin, RG.weights_skin(PARTS['skin']['v']), rig)
    # Folds where the joints bend (folds.py), in rest space before the armature.
    import folds as FD
    jt = RG.joints()
    fold_keys = []
    for nm in ('sweater_body', 'sleeves', 'trousers', 'shoes'):
        paths = FD.add_folds(bpy.data.objects[nm], nm, PARTS[nm]['v'], jt)
        if paths:
            fold_keys.append((bpy.data.objects[nm], paths))
    for nm in ('sweater_body', 'sleeves', 'trousers', 'shoes'):
        # Volume-preserving skinning on the sleeves: plain linear blending
        # pinches a bent elbow thin.
        RG.bind(bpy.data.objects[nm], RG.WEIGHTS[nm](PARTS[nm]['v']), rig, preserve_volume=nm == 'sleeves')
    for ob in [*left.values(), *right.values()]:
        v = np.zeros(len(ob.data.vertices) * 3, F)
        ob.data.vertices.foreach_get('co', v)
        RG.bind(ob, RG.weights_hand(v.reshape(-1, 3)), rig)
    # Parts that press on each other ride over each other (folds.py): the
    # trousers over the shoes, the sweater over the trousers, shoe on shoe.
    # (--nopush 1 leaves it out, for a quick preview.)
    if str(a.get('nopush', '0')) != '1':
        FD.add_push(bpy.data.objects['trousers'], 'trousers', PARTS['trousers']['v'], bpy.data.objects['shoes'])
        FD.add_push(bpy.data.objects['sweater_body'], 'sweater_body', PARTS['sweater_body']['v'], bpy.data.objects['trousers'],
                    blur=14, tol=0.015)
        FD.add_contact(bpy.data.objects['shoes'], PARTS['shoes']['v'])
    for ob in list(bpy.data.objects):
        if ob.type == 'CURVES' or ob.name in HEAD_RIDERS:
            RG.parent_bone(ob, rig, 'head')
    pivots = []
    for side in (1, -1):
        cc = FG.eyeball_center(side)
        pv = RG.pivot(f'eye_pivot_{side}', cc, rig, 'head', link)
        RG.recentre(bpy.data.objects[f'cornea_{side}'], cc)
        for nm in (f'eye_inner_{side}', f'cornea_{side}'):
            RG.hang(bpy.data.objects[nm], pv)
        if clay:
            # clay has no painted iris, so a look can't be judged in it: a
            # cap over the cornea for the iris and one for the pupil
            for nm, ang, lift, col in (('clay_iris', FG.IRIS_DEG, 0.001, (0.23, 0.12, 0.07, 1)),
                                       ('clay_pupil', FG.PUPIL_DEG, 0.004, (0.01, 0.01, 0.01, 1))):
                fn, box = eye_cap(side, ang, lift)
                cp = sdf_part(f'{nm}_{side}', fn, box, 0.004)
                cp.color = col
                RG.recentre(cp, cc)
                RG.hang(cp, pv)
        pivots.append(pv)
    # The eyes look at `gaze` (put at the camera below) by a Damped Track
    # whose influence is the clip's `look`: at rest the iris faces -Y, so
    # tracking -Y aims it exactly; influence 0 leaves the modelled gaze.
    gaze = link(bpy.data.objects.new('gaze', None))
    for pv in pivots:
        ct = pv.constraints.new('DAMPED_TRACK')
        ct.target = gaze
        ct.track_axis = 'TRACK_NEGATIVE_Y'
        ct.influence = 0.0

    w, h = (int(x) for x in str(a.get('res', '960x540')).lower().split('x'))
    t, dist, az, el = ANIM_SHOTS.get(a.get('shot', 'wave'), ANIM_SHOTS['wave'])
    aim(cam, t, dist, az, el)

    # --clip a,b,c renders several clips in one run, sharing the scene (it
    # takes ~12 minutes to build); each clip starts from a clean slate.
    spec = CL.CLIPS[names[0]]
    lights = hero_set(sc) if spec.get('set') == 'hero' else {}
    lamps = clip_lamps(sc, spec) if spec.get('lamps') else None
    if lamps is not None:
        lights = {k: v for k, v in lights.items() if k.startswith('_')}
    focus = None
    if spec.get('set') == 'hero' and str(a.get('freecam', '0')) != '1':
        focus = link(bpy.data.objects.new('focus', None))
        cam.data.dof.use_dof = True
        cam.data.dof.focus_object = focus
    import face as FC
    # --pick "clip=1,5,9;other=2": only those frames of those clips.
    picks = {}
    for part in str(a.get('pick') or '').split(';'):
        if '=' in part:
            k, v = part.split('=', 1)
            picks[k.strip()] = [int(x) for x in v.split(',') if x.strip()]
    for ci, name in enumerate(names):
        if ci:
            reset_anim(rig)
        spec = CL.CLIPS[name]
        n = spec['frames']
        states = [spec['fn'](f) for f in range(n)]
        bones = sorted({b for st in states for b in st['pose']})
        # Bone locations (bone-local), for clips that move him across the
        # floor or set his weight: the root carries the whole figure.
        lbones = sorted({b for st in states for b in st.get('loc', {})})
        props = clip_props(spec, link, str(a.get('catcher', '0')) == '1')
        sim = paper_sim_data(states) if spec.get('paper') else None
        paper_ob = clip_paper(spec, link, clay, sim)
        paper_z0 = min((st['paper']['c'][2] for st in states if st.get('paper')), default=0.0)
        sim_map = {}
        for f, st in enumerate(states):
            fr = f + 1
            for b in bones:
                pb = rig.pose.bones[b]
                pb.rotation_euler = [math.radians(x) for x in st['pose'].get(b, (0.0, 0.0, 0.0))]
                pb.keyframe_insert('rotation_euler', frame=fr)
            for b in lbones:
                pb = rig.pose.bones[b]
                pb.location = st.get('loc', {}).get(b, (0.0, 0.0, 0.0))
                pb.keyframe_insert('location', frame=fr)
            fc = dict(FC.derived(st.get('face', {})), Blink=st.get('blink', 0.0),
                      SquintL=st.get('face', {}).get('squint_L', 0.0), SquintR=st.get('face', {}).get('squint_R', 0.0))
            for ob, paths in face_keys:
                for nm, path in paths.items():
                    RG.set_key(ob, path, float(fc.get(nm, 0.0)), fr)
            fw = FD.weights(st['pose']) if spec.get('folds') else {}
            for ob, paths in fold_keys:
                for nm, path in paths.items():
                    RG.set_key(ob, path, float(fw.get(nm, 0.0)), fr)
            # A clip that moves the camera (the hero) gives it per frame:
            # (target, distance, azimuth, elevation, lens mm, f-stop).
            # --freecam 1 keeps --shot's framing instead (a close-up of the
            # hero's face at its own frames' expressions), without depth of field.
            if 'cam' in st and str(a.get('freecam', '0')) != '1':
                ct, cd, ca, ce, lens, fstop = st['cam']
                aim(cam, ct, cd, ca, ce)
                dist = cd
                cam.data.lens = lens
                if 'shift' in st:
                    # a wider frame at the same scale: the lens shortened by the
                    # width ratio, the view slid sideways (the Contact act)
                    cam.data.shift_x, cam.data.shift_y = st['shift']
                    cam.data.keyframe_insert('shift_x', frame=fr)
                    cam.data.keyframe_insert('shift_y', frame=fr)
                cam.data.dof.aperture_fstop = fstop
                cam.keyframe_insert('location', frame=fr)
                cam.keyframe_insert('rotation_euler', frame=fr)
                cam.data.keyframe_insert('lens', frame=fr)
                cam.data.dof.keyframe_insert('aperture_fstop', frame=fr)
            if focus is not None and 'focus' in st:
                focus.location = st['focus']
                focus.keyframe_insert('location', frame=fr)
            if '_wall' in lights:
                # The wall stands where the orbit passes behind him: hidden
                # from the camera while the camera is beyond it.
                wall = lights['_wall'][0]
                wall.visible_camera = cam.location.y < HERO_WALL_Y - 0.3
                wall.keyframe_insert('visible_camera', frame=fr)
            for nm, k in st.get('lights', {}).items():
                for ob, base in (lamps or {}).get(nm, []):
                    if nm == 'world':
                        ob.inputs['Strength'].default_value = base * k
                        ob.inputs['Strength'].keyframe_insert('default_value', frame=fr)
                    else:
                        ob.data.energy = base * k
                        ob.data.keyframe_insert('energy', frame=fr)
                if nm in lights and not nm.startswith('_'):
                    ob, base = lights[nm]
                    ob.data.energy = base * k
                    ob.data.keyframe_insert('energy', frame=fr)
            cam_rm = cam.rotation_euler.to_matrix()
            cam_right, cam_up = cam_rm.col[0], cam_rm.col[1]
            # Eye darts: the gaze target steps a degree or two off the camera
            # (clips give the offset in degrees, right and up).
            gx, gz = st.get('gaze', (0.0, 0.0))
            gaze.location = cam.location + (cam_right * math.tan(math.radians(gx)) + cam_up * math.tan(math.radians(gz))) * dist
            if st.get('gaze_at') is not None:     # eyes on a point in the world (the résumé, the card)
                gaze.location = Vector(st['gaze_at'])
            gaze.keyframe_insert('location', frame=fr)
            for pv in pivots:
                pv.delta_rotation_euler = [math.radians(x) for x in st.get('eyes', (0.0, 0.0, 0.0))]
                pv.keyframe_insert('delta_rotation_euler', frame=fr)
                pv.constraints[0].influence = float(st.get('look', 0.0))
                pv.keyframe_insert('constraints["Damped Track"].influence', frame=fr)
            for s, hands in (('L', left), ('R', right)):
                for kind, ob in hands.items():
                    ob.hide_render = ob.hide_viewport = kind != st.get(f'hand_{s}', 'fist')
                    ob.keyframe_insert('hide_render', frame=fr)
                    ob.keyframe_insert('hide_viewport', frame=fr)
            for ob in props:
                if ob.get('word'):                  # the headline's word swings on its nail
                    ob.rotation_euler = (0.0, math.radians(st.get('word', 0.0)), 0.0)
                    ob.keyframe_insert('rotation_euler', frame=fr)
            if paper_ob is not None:
                ps = st.get('paper')
                paper_ob.hide_render = paper_ob.hide_viewport = ps is None
                paper_ob.keyframe_insert('hide_render', frame=fr)
                paper_ob.keyframe_insert('hide_viewport', frame=fr)
                ti = st.get('paper_sim')
                if ps is not None and sim is not None and ti is not None and ti < len(sim['verts']):
                    sim_map[fr] = ti                    # its shape comes from the simulation
                elif ps is not None:
                    px, py = Vector(ps['x']).normalized(), Vector(ps['y']).normalized()
                    M = Matrix((px, py, px.cross(py))).transposed().to_4x4()
                    M.translation = Vector(ps['c'])
                    paper_ob.matrix_world = M
                    paper_ob.keyframe_insert('location', frame=fr)
                    paper_ob.keyframe_insert('rotation_euler', frame=fr)
                    # curled on the floor; once lifted it eases to a slight
                    # bow (the hand holds one end: a full curl would lift
                    # that edge out of the fingers)
                    kb = paper_ob.data.shape_keys.key_blocks['curl']
                    kb.value = 1.0 - 0.65 * min(1.0, max(0.0, (ps['c'][2] - paper_z0) / 0.3))
                    kb.keyframe_insert('value', frame=fr)
        if sim_map:
            paper_follow_sim(paper_ob, sim['verts'], sim_map)
        sc.frame_start, sc.frame_end = 1, n
        sc.render.fps = spec['fps']
        # --hide moustache,goatee: leave objects whose names start so out of
        # the render (to judge what they cover, such as the lips).
        for pre in [x for x in str(a.get('hide') or '').split(',') if x]:
            for ob in bpy.data.objects:
                if ob.name.startswith(pre):
                    ob.animation_data_clear()
                    ob.hide_render = ob.hide_viewport = True
        # --catcher 1: him alone on a transparent film, for compositing into
        # the page: the stage floor turns shadow catcher (his contact shadow
        # lands in the alpha) and the back wall leaves the render.
        if str(a.get('catcher', '0')) == '1':
            sc.render.film_transparent = True
            if bpy.data.objects.get('stage_floor'):
                bpy.data.objects['stage_floor'].is_shadow_catcher = True
                # a clip standing over the page's own text wants no shadow on
                # it (`floor_seen` False): the floor still lights him from below
                bpy.data.objects['stage_floor'].visible_camera = bool(spec.get('floor_seen', True))
            wall = bpy.data.objects.get('stage_wall')
            if wall:
                wall.animation_data_clear()
                wall.hide_render = wall.hide_viewport = True
            if clay:
                # Workbench has no shadow catcher: the floor and the card
                # proxies would draw solid, so they leave the render (the
                # card proxies still give props.json its anchors)
                for ob in [bpy.data.objects.get('stage_floor')] + list(props):
                    if ob is not None:
                        ob.hide_render = True

        if clay:
            sc.render.engine = 'BLENDER_WORKBENCH'
            sh = sc.display.shading
            sh.light = 'MATCAP'
            sh.studio_light = 'clay_studio.exr'
            sh.color_type = 'OBJECT'
            sh.show_cavity = True
            sh.cavity_type = 'WORLD'
            sc.display.render_aa = '8'
            for ob in bpy.data.objects:
                key = next((k for k in CLAY_COLORS if ob.name.startswith(k)), None)
                if key:
                    ob.color = CLAY_COLORS[key]
                elif ob.type == 'CURVES':
                    ob.color = (0.12, 0.09, 0.08, 1)
            if str(a.get('mask', '0')) == '1':
                # --mask 1: where he is in front of the set pieces, flat white
                # on them in black (Workbench has no holdout): a clay render
                # with --catcher 1 times this mask is him as the page will
                # show him, cut where the props stand in front of him.
                sh.light = 'FLAT'
                sh.show_cavity = False
                sh.show_object_outline = False
                sh.show_shadows = False
                sc.render.film_transparent = True
                # a matte, not a picture: AgX would write white as 0.69, and
                # a figure cut with that is see-through
                sc.view_settings.look = 'None'
                sc.view_settings.view_transform = 'Standard'
                for ob in bpy.data.objects:
                    ob.color = (0, 0, 0, 1) if ob.get('clip_prop') else (1, 1, 1, 1)
        else:
            sc.render.use_persistent_data = True
        # A clip may be drawn on another curve (`view`): the Work clips stand in
        # the live store, which three.js draws with Khronos Neutral.
        if spec.get('view') and str(a.get('mask', '0')) != '1':
            sc.view_settings.look = 'None'
            sc.view_settings.view_transform = spec['view']
            sc.view_settings.exposure = float(spec.get('exposure', 0.0))
        # --exr 1: the light as it is (half float, no curve), so lamps
        # rendered one at a time can be mixed, and curves compared, afterwards.
        exr = str(a.get('exr', '0')) == '1' and not clay
        if exr:
            sc.render.image_settings.file_format = 'OPEN_EXR'
            sc.render.image_settings.color_mode = 'RGBA'
            sc.render.image_settings.color_depth = '16'
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.resolution_percentage = 100
        shot_dir = os.path.join(a['out'], f"{name}_{a.get('shot', 'wave')}{'_clay' if clay else ''}")
        os.makedirs(shot_dir, exist_ok=True)
        # A hero-alive overlay set (clips.py) renders only its region: Cycles
        # traces just those pixels and writes them as the image (crop to border).
        # The region is in pixels of 2560x1440, top-left; Blender's border is in
        # fractions with y from the bottom. --noregion 1 renders whole frames
        # (the probes that check a region holds everything the change moves).
        region = spec.get('region')
        sc.render.use_border = sc.render.use_crop_to_border = False
        if region and not clay:
            overlay_meta(sc, cam, rig, pivots, spec, name, shot_dir, w, h)
            if str(a.get('noregion', '0')) != '1':
                rx, ry, rw, rh = (round(v * w / 2560.0) for v in region)
                sc.render.use_border = True
                sc.render.use_crop_to_border = True
                # A quarter pixel in: Blender turns the fractions back into
                # pixels, and 976/2560 isn't exact in binary, so the crop
                # could land a pixel off whether it truncates or rounds.
                sc.render.border_min_x, sc.render.border_max_x = (rx + 0.25) / w, (rx + rw + 0.25) / w
                sc.render.border_min_y, sc.render.border_max_y = (h - ry - rh + 0.25) / h, (h - ry + 0.25) / h
        # A clip's `crop` (px of a frame `of` this size, from the top left): he
        # fills a small part of a frame that has to hold a whole diorama, so
        # only that part is traced. crop.json says where it goes.
        if spec.get('crop') and str(a.get('noregion', '0')) != '1':
            import json
            cw, ch = spec['crop']['of']
            k = w / cw
            if abs(h / ch - k) > 1e-6:
                raise SystemExit(f'{name}: --res {w}x{h} is not the shape of its frame, {cw}x{ch}')
            rx, ry, rw, rh = (round(v * k) for v in spec['crop']['box'])
            sc.render.use_border = sc.render.use_crop_to_border = True
            sc.render.border_min_x, sc.render.border_max_x = (rx + 0.25) / w, (rx + rw + 0.25) / w
            sc.render.border_min_y, sc.render.border_max_y = (h - ry - rh + 0.25) / h, (h - ry + 0.25) / h
            with open(os.path.join(shot_dir, 'crop.json'), 'w') as fh:
                json.dump(dict(frame=[w, h], box=[rx, ry, rw, rh], **({'front': [round(v * k) for v in spec['front']['box']]} if spec.get('front') else {})), fh)
        # --realtime 1: export the live (three.js) hero from this keyed scene
        # instead of rendering it (realtime.py).
        if str(a.get('realtime', '0')) == '1':
            import realtime as RT
            RT.export(dict(a=a, sc=sc, cam=cam, rig=rig, pivots=pivots, gaze=gaze, spec=spec))
            return
        # --splatviews <n>: Cycles views of the head hair alone at one stop
        # frame, for training Gaussian splats (splatviews.py).
        if a.get('splatviews'):
            import splatviews as SV
            SV.render(dict(a=a, sc=sc, rig=rig))
            return
        # --trackpts <dir>: no render; where he lands on screen at every
        # frame of each clip, for the hero's detection box (track_points;
        # scripts/blender/hero/track_boxes.py turns it into the page's file).
        if a.get('trackpts'):
            track_points(sc, cam, rig, pivots, n, a['trackpts'], name)
            continue
        fr = a.get('frames') if len(names) == 1 else None
        f0, f1 = (int(x) for x in fr.split('-')) if fr else (1, n)
        every = int(a.get('every', 1))
        todo = picks.get(name) or range(f0, f1 + 1, every)
        if props or paper_ob is not None:
            prop_anchors(sc, cam, list(props) + ([paper_ob] if paper_ob is not None else []), list(todo), shot_dir)
        # --skip 1 resumes a long run: frames already on disk are left alone, so
        # a crash part way through an overnight render costs only the frame it
        # was on. (A frame is written in one go at the end of its render.)
        skip = str(a.get('skip', '0')) == '1'
        # --handcrop 1: only the pixels round the hands, per frame (after a
        # change to the hands, the rest of each frame is unchanged): Cycles
        # renders the hands' screen box plus a margin, cropped, written as
        # hc_####.png with its box (px of the frame, top-left) in hc_####.json.
        # A composite pastes them, feathered, into the full frames.
        if str(a.get('handcrop', '0')) == '1':
            hand_crops(sc, cam, [fist['L'], fist['R'], opened['L'], opened['R']], todo, shot_dir, w, h, int(a.get('hcmargin', 48)))
            return
        # --facecrop 1: the same for the mouth (after a change to the face
        # fields round it): the box of the skin round the lips, the moustache
        # over them and the top of the goatee, as fc_####.png / .json.
        if str(a.get('facecrop', '0')) == '1':
            sv = PARTS['skin']['v']
            near = (sv[:, 1] < -0.45) & (sv[:, 2] > -0.80) & (sv[:, 2] < -0.36) & (np.abs(sv[:, 0]) < 0.44)
            hand_crops(sc, cam, [bpy.data.objects['skin']], todo, shot_dir, w, h, int(a.get('hcmargin', 40)),
                       masks={'skin': near}, prefix='fc', label='FACECROP')
            return
        if str(a.get('profile', '0')) == '1' and todo:
            sc.frame_set(list(todo)[0])
            sc.render.filepath = os.path.join(shot_dir, '_profile.png')
            groups = {'push': ('push', 'contact'), 'folds': ('folds',)}
            def _mods(names):
                return [m for ob in bpy.data.objects if ob.type == 'MESH' for m in ob.modifiers if m.name in names]
            for label, off in (('all', ()), ('no push', ('push',)), ('no folds', ('folds',)), ('neither', ('push', 'folds'))):
                ms = [m for g in off for m in _mods(groups[g])]
                for m in ms:
                    m.show_render = False
                t0 = time.time()
                bpy.ops.render.render(write_still=False)
                print(f'PROFILE {label:9s} {time.time() - t0:.1f}s', flush=True)
                for m in ms:
                    m.show_render = True
            a['profile'] = '0'      # once per run
        for f in todo:
            path = os.path.join(shot_dir, f"f_{f:04d}.{'exr' if exr else 'png'}")
            if skip and os.path.exists(path) and os.path.getsize(path) > 0:
                continue
            t_set = time.time()
            sc.frame_set(f)
            sc.render.filepath = path
            t0 = time.time()
            t1 = None
            if spec.get('front') and not clay:
                # first, so a frame counts as done (--skip) only with both
                front_pass(sc, props, spec, os.path.join(shot_dir, f"front_{f:04d}.{'exr' if exr else 'png'}"), w, h)
                t1 = time.time() - t0
            bpy.ops.render.render(write_still=True)
            print(f'RENDERED anim {f}/{n} in {time.time() - t0:.1f}s (frame_set {t0 - t_set:.1f}s{"" if t1 is None else f", front {t1:.1f}s"})', flush=True)
        if a.get('save'):
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(shot_dir, 'anim.blend'))


def track_points(sc, cam, rig, pivots, n, out_dir, clip='hero', skin_every=4, part_every=17, strand_every=29):
    """--trackpts: where he is on screen at every frame of the clip, for the
    hero's detection box. No render. Writes trackpts.npz (the hero clip) or
    trackpts_<clip>.npz (an overlay clip: the wave's and startle's cells):
      skin_rest (N, 3)     a sample of the head skin's vertices, at rest
                           (object space: -y forward, z up), so the face can
                           be picked out afterwards without another run;
      skin (F, N, 3)       the same vertices per frame: u, v, depth;
      person (F, 4)        every part of him (meshes, hair, strands): the
                           min and max u, v of what is in front of the camera;
      person_pct (F, 4)    the same at the 0.2 and 99.8 percentiles (a stray
                           hair tip doesn't stretch it);
      eyes (F, 3)          the eyes' midpoint.
    u, v: fractions of the frame from its top-left; depth: metres in front
    of the camera. Projection is vectorised (calc_matrix_camera) and checked
    against world_to_camera_view on the eyes each frame."""
    from bpy_extras.object_utils import world_to_camera_view
    os.makedirs(out_dir, exist_ok=True)
    rx, ry = sc.render.resolution_x, sc.render.resolution_y

    def his(ob):
        if any(m.type == 'ARMATURE' for m in getattr(ob, 'modifiers', [])):
            return True
        p = ob.parent
        while p is not None:
            if p == rig:
                return True
            p = p.parent
        return False

    def points(ob, dg):
        ev = ob.evaluated_get(dg)
        if ob.type == 'MESH':
            me = ev.to_mesh()
            co = np.zeros(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', co)
            ev.to_mesh_clear()
        else:
            pos = ev.data.attributes.get('position')
            if pos is None:
                return np.zeros((0, 3), np.float32)
            co = np.zeros(len(pos.data) * 3, np.float32)
            pos.data.foreach_get('vector', co)
        co = co.reshape(-1, 3)
        mw = np.array(ev.matrix_world, np.float32)
        return co @ mw[:3, :3].T + mw[:3, 3]

    skin_ob = bpy.data.objects['skin']
    rest = np.zeros(len(skin_ob.data.vertices) * 3, np.float32)
    skin_ob.data.vertices.foreach_get('co', rest)
    rest = rest.reshape(-1, 3)
    idx = np.arange(0, len(rest), skin_every)
    out = dict(skin=[], person=[], person_pct=[], eyes=[])
    parts = [ob for ob in bpy.data.objects if ob.type in ('MESH', 'CURVES') and his(ob)]
    print(f'TRACKPTS parts: {", ".join(sorted(ob.name for ob in parts))}')
    worst = 0.0
    for f in range(1, n + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        view = np.array(cam.matrix_world.inverted(), np.float64)
        proj = np.array(cam.calc_matrix_camera(dg, x=rx, y=ry, scale_x=sc.render.pixel_aspect_x,
                                               scale_y=sc.render.pixel_aspect_y), np.float64)

        def uvz(P):
            h = np.c_[P, np.ones(len(P))] @ view.T
            c = h @ proj.T
            w_ = c[:, 3:4]
            ndc = c[:, :2] / np.where(np.abs(w_) < 1e-9, 1e-9, w_)
            return np.c_[(ndc[:, 0] + 1) / 2, 1 - (ndc[:, 1] + 1) / 2, -h[:, 2]].astype(np.float32)

        sk = points(skin_ob, dg)
        if len(sk) != len(rest):
            raise RuntimeError(f'skin has {len(sk)} vertices evaluated, {len(rest)} at rest: the sample would not line up')
        out['skin'].append(uvz(sk[idx]))
        allp = []
        for ob in parts:
            if ob.hide_render:
                continue
            P = points(ob, dg)
            step = strand_every if ob.type == 'CURVES' else (1 if ob == skin_ob else part_every)
            allp.append(uvz(P[::step]))
        A = np.concatenate(allp)
        A = A[A[:, 2] > 0]
        out['person'].append([A[:, 0].min(), A[:, 1].min(), A[:, 0].max(), A[:, 1].max()])
        lo = np.percentile(A[:, :2], 0.2, axis=0)
        hi = np.percentile(A[:, :2], 99.8, axis=0)
        out['person_pct'].append([lo[0], lo[1], hi[0], hi[1]])
        e = sum((pv.matrix_world.translation for pv in pivots), Vector()) / len(pivots)
        ev_ = uvz(np.array([e], np.float32))[0]
        ref = world_to_camera_view(sc, cam, e)
        worst = max(worst, abs(ev_[0] - ref.x), abs(ev_[1] - (1 - ref.y)))
        out['eyes'].append(ev_)
        if f % 30 == 0 or f == 1:
            print(f'TRACKPTS {f}/{n}: person {np.round(out["person"][-1], 3)}, eyes {np.round(ev_, 3)}')
    name = 'trackpts.npz' if clip == 'hero' else f'trackpts_{clip}.npz'
    np.savez_compressed(os.path.join(out_dir, name), skin_rest=rest[idx],
                        **{k: np.array(v, np.float32) for k, v in out.items()},
                        res=np.array([rx, ry]))
    print(f'TRACKPTS {clip} done: {n} frames, {len(idx)} skin samples, projection vs world_to_camera_view {worst:.2e}')


def hand_crops(sc, cam, hands, frames, shot_dir, w, h, margin, masks=None, prefix='hc', label='HANDCROP'):
    """Render each frame's hand region only (see --handcrop); with masks
    (object name -> vertex mask), the box of those vertices (--facecrop)."""
    import json
    from bpy_extras.object_utils import world_to_camera_view
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        xs, ys = [], []
        for ob in hands:
            if ob.hide_render:
                continue
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            co = np.zeros(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', co)
            ev.to_mesh_clear()
            mw = np.array(ev.matrix_world)
            co = co.reshape(-1, 3)
            mk = (masks or {}).get(ob.name)
            co = co[mk][::7] if mk is not None and len(mk) == len(co) else co[::97]
            pts = co @ mw[:3, :3].T + mw[:3, 3]
            for p in pts:
                c = world_to_camera_view(sc, cam, Vector(p))
                if c.z > 0:
                    xs.append(c.x * w); ys.append((1.0 - c.y) * h)
        if not xs:
            print(f'{label} {f}: nothing in view')
            continue
        x0 = max(0, int(min(xs)) - margin); x1 = min(w, int(max(xs)) + margin + 1)
        y0 = max(0, int(min(ys)) - margin); y1 = min(h, int(max(ys)) + margin + 1)
        if x1 - x0 < 8 or y1 - y0 < 8:
            print(f'{label} {f}: off frame')
            continue
        sc.render.use_border = sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x = (x0 + 0.25) / w, (x1 + 0.25) / w
        sc.render.border_min_y, sc.render.border_max_y = (h - y1 + 0.25) / h, (h - y0 + 0.25) / h
        sc.render.filepath = os.path.join(shot_dir, f'{prefix}_{f:04d}.png')
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        with open(os.path.join(shot_dir, f'{prefix}_{f:04d}.json'), 'w') as fh:
            json.dump({'frame': f, 'box': [x0, y0, x1 - x0, y1 - y0], 'size': [w, h]}, fh)
        print(f'{label} {f}: {x1 - x0}x{y1 - y0} at {x0},{y0} in {time.time() - t0:.1f}s')


STAGES = {'clay': stage_clay, 'match': stage_match, 'look': stage_look, 'anim': stage_anim}

if __name__ == '__main__':
    A = args()
    MESH_CACHE['dir'] = A.get('cache')
    t = time.time()
    STAGES[A['stage']](A)
    print(f'DONE stage {A["stage"]} in {time.time() - t:.1f}s')
