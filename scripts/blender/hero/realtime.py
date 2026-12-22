"""
The real-time hero (three.js), exported from the scene the Cycles frames are
rendered from, so the live figure and the frames agree:

    build_hero.py --stage anim --body 1 --hair 1 --hairasset <npz> --clip hero
                  --shot hero --res 2560x1440 --realtime 1 [--plates 1]

stage_anim builds and keys the hero clip as for a render, then hands over
here instead of rendering. Out of public/hero/live/:

  hero.glb      the rig and every visible part of the figure as light meshes:
                each SDF part decimated (LOW) and unwrapped, with its Cycles
                look baked from the full mesh onto it (base colour, normal,
                roughness); skinned with the same analytic weights as the
                render (rig.py), so it bends the same way.
  hero.json     what the page needs to stand him exactly where the frames
                show him: the hero clip's pose, face, gaze and hands, the
                camera and the lights at its first and last frames (glTF
                axes), and how each part should be shaded.
  plate_top.png / plate_end.png (--plates 1)
                those two frames rendered without him: the stage the live
                figure stands in.

The face's expression channels (face.py) become morph targets: each is a
displacement field at weight 1, so a morph is exact. The blink and squint
turn the lids about the eyeball (rig.blink_rotation); a morph moves in a
straight line, so the blink has a half-way morph too and the page blends
through it (the lid then follows the arc to within a quarter of the chord).

Strands (the haircut, brows, lashes, facial hair) become cards: a subset of
strands as ribbons lying along the surface under them, textured with fine
strands (a generated alpha texture), riding the head bone and following the
face channels from their roots like the strands do.
"""

from __future__ import annotations

import json
import math
import os
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

# --rtquick 1 (checks only): the colour, AO and hair-shadow bakes are skipped.
QUICK = {'on': False}

F = np.float32

# Decimated size (triangles) and baked texture size per part. A part not
# listed (anything else riding the rig) gets DEFAULT_LOW.
LOW = {
    'sweater_body': (14000, 2048), 'sleeves': (10000, 1024),
    'trousers': (8000, 1024), 'shoes': (6000, 1024),
    'hand_L': (7000, 1024), 'hand_R': (7000, 1024), 'hand_open_L': (7000, 1024), 'hand_open_R': (7000, 1024),
    'teeth': (5000, 512), 'tongue': (1500, 256),
}
DEFAULT_LOW = (6000, 1024)
SKIN_HEAD = (50000, (4096, 2048, 1024))   # head and neck: triangles, maps
SKIN_BODY = (6000, (512, 512, 256))       # under the clothes
EYE_LOW = (3000, 1024)        # eye_inner_*: the iris needs the pixels
CORNEA_LOW = 1500             # clear: nothing to bake
# Strands to cards: (fraction of strands kept, card width as a multiple of
# the strand's root radius, points kept along each, texture, colour (linear)).
# Facial hairs are finer than a pixel at the hero's distances: as cards
# they vanish (or cost hundreds of thousands of quads). They are painted
# into the skin's colour instead (FACE_PAINT, below), with a few wide cards
# over the paint for depth at the edges.
CARDS = {
    # keep (share of strands made cards), width (x strand radius), points,
    # texture, colour (linear). Head hair: enough cards that the forehead
    # under the bangs doesn't show; its colour warmed to the frames' hair.
    'asset_strands': (0.045, 36.0, 10, 'strands', (0.068, 0.030, 0.016)),
    'brows_strands': (0.10, 30.0, 6, 'strands', (0.030, 0.019, 0.013)),
    'moustache_strands': (0.08, 34.0, 6, 'strands', (0.016, 0.011, 0.009)),
    'goatee_strands': (0.05, 32.0, 6, 'strands', (0.016, 0.011, 0.009)),
    'lash_strands': (0.6, 6.0, 6, 'strand', (0.010, 0.007, 0.006)),
    'lower_lash_strands': (0.5, 4.0, 5, 'strand', (0.010, 0.007, 0.006)),
}
# Strands painted into the skin's base colour (what a bake ray from the skin
# meets first, within the cage): their colour, linear.
FACE_PAINT = {
    'brows_strands': (0.030, 0.019, 0.013),
    'moustache_strands': (0.018, 0.012, 0.010),
    'goatee_strands': (0.018, 0.012, 0.010),
    'lash_strands': (0.012, 0.009, 0.008),
    'lower_lash_strands': (0.012, 0.009, 0.008),
}
FACE_ATTRS = ('fx_', 'blink_', 'sq_angle_')

# Blender (Z up) to glTF (Y up): (x, y, z) -> (x, z, -y).
C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


def gl_vec(v):
    return [float(v[0]), float(v[2]), float(-v[1])]


def gl_mat(m):
    """A world matrix in glTF axes, the object's own axes kept (cameras and
    lights look down their local -Z with +Y up in both)."""
    g = C @ m
    return [float(g[r][c]) for c in range(4) for r in range(4)]    # column-major, as three.js Matrix4.fromArray


def _select(objs, active):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active


def _verts(ob):
    v = np.zeros(len(ob.data.vertices) * 3, F)
    ob.data.vertices.foreach_get('co', v)
    return v.reshape(-1, 3)


def _kd(P):
    kd = KDTree(len(P))
    for i, p in enumerate(P.tolist()):
        kd.insert(p, i)
    kd.balance()
    return kd


def _nearest(kd, P):
    return np.fromiter((kd.find(p)[1] for p in P.tolist()), np.int64, len(P))


def _point_attrs(data, prefixes, n):
    """{name: (n,) or (n,3)} for point attributes whose names start with one
    of prefixes."""
    out = {}
    for at in data.attributes:
        if at.domain != 'POINT' or not at.name.startswith(prefixes):
            continue
        if at.data_type == 'FLOAT_VECTOR':
            a = np.zeros(n * 3, F)
            at.data.foreach_get('vector', a)
            out[at.name] = a.reshape(-1, 3)
        elif at.data_type == 'FLOAT':
            a = np.zeros(n, F)
            at.data.foreach_get('value', a)
            out[at.name] = a
    return out


def _rotate(p, axis, ang, ctr):
    """Rodrigues: points p turned by ang (per point) about axis through ctr."""
    a = axis / np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-9)
    q = p - ctr
    c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
    return ctr + q * c + np.cross(a, q) * s + a * (a * q).sum(1, keepdims=True) * (1 - c)


def face_morphs(v, at):
    """{morph name: (N,3) positions} from a part's stored face attributes
    (rig.add_face): each translation channel at weight 1; the blink at half
    and full; each squint alone. Morphs that move nothing are left out."""
    out = {}
    for k, d in at.items():
        if k.startswith('fx_') and np.abs(d).max() > 1e-6:
            out[k[3:]] = v + d
    ang = at.get('blink_angle')
    if ang is not None and np.abs(ang).max() > 1e-6:
        ax, ctr = at['blink_axis'], at['blink_center']
        out['Blink_half'] = _rotate(v, ax, 0.5 * ang, ctr)
        out['Blink'] = _rotate(v, ax, ang, ctr)
        for sd in ('L', 'R'):
            sq = at.get('sq_angle_' + sd)
            if sq is not None and np.abs(sq).max() > 1e-6:
                out['Squint' + sd] = _rotate(v, ax, sq, ctr)
    return out


def add_morphs(lo, v, morphs):
    if not morphs:
        return []
    lo.shape_key_add(name='Basis', from_mix=False)
    names = []
    for nm, p in morphs.items():
        kb = lo.shape_key_add(name=nm, from_mix=False)
        kb.data.foreach_set('co', np.ascontiguousarray(p, F).ravel())
        names.append(nm)
    return names


# ------------------------------------------------------------ meshes
def decimated(hi, tris, name):
    """A new object: hi's mesh as evaluated at rest (its face modifier and
    armature off), collapsed to about `tris` triangles."""
    off = []
    for md in hi.modifiers:
        if md.type == 'ARMATURE' or md.name == 'face':
            if md.show_viewport:
                off.append(md)
                md.show_viewport = False
    n0 = sum(len(p.vertices) - 2 for p in hi.data.polygons)
    dec = hi.modifiers.new('rt_decimate', 'DECIMATE')
    dec.decimate_type = 'COLLAPSE'
    dec.ratio = min(1.0, tris / max(n0, 1))
    dec.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(hi.evaluated_get(dg))
    hi.modifiers.remove(dec)
    for md in off:
        md.show_viewport = True
    me.name = name
    for uv in list(me.uv_layers):
        me.uv_layers.remove(uv)
    lo = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(lo)
    lo.matrix_world = hi.matrix_world.copy()
    print(f'RT mesh {hi.name}: {n0} -> {len(me.polygons)} tris')
    return lo


def split_below(lo, cut, name):
    """Faces of lo lying wholly below world height `cut`, moved to a new
    object (returned)."""
    import bmesh
    me = lo.data
    co = _verts(lo)
    mw = np.array(lo.matrix_world)
    zw = co @ mw[2, :3] + mw[2, 3]
    lv = np.zeros(len(me.loops), np.int64)
    me.loops.foreach_get('vertex_index', lv)
    ls = np.zeros(len(me.polygons), np.int64)
    me.polygons.foreach_get('loop_start', ls)
    lt = np.zeros(len(me.polygons), np.int64)
    me.polygons.foreach_get('loop_total', lt)
    top = np.maximum.reduceat(zw[lv], ls) if len(ls) else np.zeros(0)
    sel = top < cut
    print(f'RT split {lo.name}: cut {cut:.3f}, z {zw.min():.3f}..{zw.max():.3f}, {int(sel.sum())} of {len(sel)} faces below,'
          f' matrix z row {mw[2]}')
    if not sel.any():
        return None
    _select([lo], lo)
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(me)
    for e in (bm.verts, bm.edges, bm.faces):
        for x in e:
            x.select_set(False)
    bm.faces.ensure_lookup_table()
    for i in np.nonzero(sel)[0].tolist():
        bm.faces[i].select_set(True)
    bm.select_flush_mode()
    bmesh.update_edit_mesh(me)
    bpy.ops.mesh.separate(type='SELECTED')
    bpy.ops.object.mode_set(mode='OBJECT')
    body = next(o for o in bpy.context.selected_objects if o != lo)
    body.name = body.data.name = name
    print(f'RT split {lo.name} at z={cut:.3f}: {len(lo.data.polygons)} above, {len(body.data.polygons)} below')
    return body


def redecimate(ob, tris):
    n0 = len(ob.data.polygons)
    if n0 <= tris:
        return
    md = ob.modifiers.new('rt_decimate', 'DECIMATE')
    md.decimate_type = 'COLLAPSE'
    md.ratio = tris / n0
    md.use_collapse_triangulate = True
    _select([ob], ob)
    bpy.ops.object.modifier_apply(modifier=md.name)
    print(f'RT redecimate {ob.name}: {n0} -> {len(ob.data.polygons)} tris')


def unwrap(lo):
    _select([lo], lo)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    try:
        bpy.ops.uv.smart_project(angle_limit=math.radians(60.0), island_margin=0.004, area_weight=0.0)
    except RuntimeError as e:
        print('RT smart_project failed, lightmap pack instead:', e)
        bpy.ops.uv.lightmap_pack(PREF_MARGIN_DIV=0.2)
    bpy.ops.object.mode_set(mode='OBJECT')


def _new_material(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    return m


# Contact shading (ambient occlusion), baked from the whole Cycles scene
# within AO_DIST of each point: the hair shading the scalp and forehead under
# it, the collar the neck, the creases of ears, nostrils and knit. The live
# lights are direct only, so this stands in for what the frames' bounce light
# leaves out of creases (applied to the surface colour in character.js).
AO_DIST = 0.3
AO_SAMPLES = 96
AO_BLUR = 1.2  # px: the bake's sampling noise, smoothed


def _blur_image(img, sigma):
    w, h = img.size
    px = np.zeros(w * h * 4, F)
    img.pixels.foreach_get(px)
    a = px.reshape(h, w, 4)[..., 0].copy()
    r = max(1, int(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        a = sum(np.roll(a, i - r, axis=axis) * k[i] for i in range(len(k)))
    px = px.reshape(h, w, 4)
    px[..., 0] = px[..., 1] = px[..., 2] = a
    img.pixels.foreach_set(px.ravel())


def bake_ao(hi, lo, size, name, out_dir, ext, ray, hide=()):
    if QUICK['on']:
        return None
    sc = bpy.context.scene
    nt = lo.data.materials[0].node_tree
    img = bpy.data.images.new(f'{name}_ao', size, size, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    nt.nodes.active = tex
    hidden0 = {ob.name: ob.hide_render for ob in hide}
    for ob in hide:
        ob.hide_render = True
    world = sc.world
    dist0 = world.light_settings.distance if world else None
    if world:
        world.light_settings.distance = AO_DIST
    samples0 = sc.cycles.samples
    sc.cycles.samples = AO_SAMPLES
    _select([hi, lo], lo)
    t0 = time.time()
    bpy.ops.object.bake(type='AO', use_selected_to_active=True, cage_extrusion=ext, max_ray_distance=ray, margin=16,
                        use_clear=True, target='IMAGE_TEXTURES')
    sc.cycles.samples = samples0
    if world:
        world.light_settings.distance = dist0
    for ob in hide:
        if ob.name in bpy.data.objects:
            ob.hide_render = hidden0[ob.name]
    _blur_image(img, AO_BLUR)
    img.filepath_raw = os.path.join(out_dir, 'bake', f'{name}_ao.png')
    img.file_format = 'PNG'
    img.save()
    nt.nodes.remove(tex)
    print(f'RT bake {name} ao {size}px in {time.time() - t0:.1f}s')
    return f'bake/{name}_ao.png'


HAIR_SHADOW_SAMPLES = 128
HAIR_SHADOW_BLUR = 1.5  # px


def bake_hair_shadow(hi, lo, size, name, out_dir, ext, ray, light='key'):
    if QUICK['on']:
        return None
    """The key light's shadow from the hair alone, as it falls on the skin
    in the frames: soft, from the big panel. The hair rides the head and the
    key stands still, so it holds as he turns (a few degrees). A shadow map
    can't draw it: thousands of strands thinner than its texels stipple.
    Every mesh is left out of the shadow rays, the skin included (the live
    shadow map does the nose and chin), and every other light is off."""
    sc = bpy.context.scene
    nt = lo.data.materials[0].node_tree
    img = bpy.data.images.new(f'{name}_hairshadow', size, size, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    nt.nodes.active = tex
    off = [o for o in sc.objects if o.type == 'LIGHT' and o.name != light and not o.hide_render]
    unseen = [o for o in sc.objects if o.type == 'MESH' and o.visible_shadow]
    for o in off:
        o.hide_render = True
    for o in unseen:
        o.visible_shadow = False
    samples0 = sc.cycles.samples
    sc.cycles.samples = HAIR_SHADOW_SAMPLES
    _select([hi, lo], lo)
    t0 = time.time()
    try:
        bpy.ops.object.bake(type='SHADOW', use_selected_to_active=True, cage_extrusion=ext, max_ray_distance=ray,
                            margin=16, use_clear=True, target='IMAGE_TEXTURES')
    finally:
        sc.cycles.samples = samples0
        for o in off:
            o.hide_render = False
        for o in unseen:
            o.visible_shadow = True
    _blur_image(img, HAIR_SHADOW_BLUR)
    img.filepath_raw = os.path.join(out_dir, 'bake', f'{name}_hairshadow.png')
    img.file_format = 'PNG'
    img.save()
    nt.nodes.remove(tex)
    print(f'RT bake {name} hair shadow {size}px in {time.time() - t0:.1f}s')
    return f'bake/{name}_hairshadow.png'


def bake_maps(hi, lo, size, name, out_dir, ext, ray, paint=()):
    """size: one edge for all three maps, or (colour, normal, roughness)."""
    sizes = dict(zip(('color', 'normal', 'rough'), size if isinstance(size, (tuple, list)) else (size,) * 3))
    """Base colour, normal and roughness baked from hi onto lo's UVs, wired
    into a Principled material on lo (what the glTF exporter writes out)."""
    sc = bpy.context.scene
    mat = _new_material('rt_' + name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    lo.data.materials.clear()
    lo.data.materials.append(mat)
    maps = {}
    for kind, btype, filt, cs in (('color', 'DIFFUSE', {'COLOR'}, 'sRGB'), ('normal', 'NORMAL', None, 'Non-Color'),
                                  ('rough', 'ROUGHNESS', None, 'Non-Color')):
        img = bpy.data.images.new(f'{name}_{kind}', sizes[kind], sizes[kind], alpha=False)
        img.colorspace_settings.name = cs
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        nt.nodes.active = tex
        extra = list(paint) if kind == 'color' else []
        _select([hi, lo] + extra, lo)
        kw = dict(type=btype, use_selected_to_active=True, cage_extrusion=ext, max_ray_distance=ray, margin=16,
                  use_clear=True, target='IMAGE_TEXTURES')
        if filt:
            kw['pass_filter'] = filt
        t0 = time.time()
        if QUICK['on']:
            maps[kind] = tex
            continue
        bpy.ops.object.bake(**kw)
        img.filepath_raw = os.path.join(out_dir, 'bake', f'{name}_{kind}.png')
        img.file_format = 'PNG'
        img.save()
        maps[kind] = tex
        print(f'RT bake {name} {kind} {sizes[kind]}px in {time.time() - t0:.1f}s')
    nt.links.new(maps['color'].outputs['Color'], bsdf.inputs['Base Color'])
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(maps['normal'].outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(maps['rough'].outputs['Color'], bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    return mat


def plain_material(name, color, rough=0.5, alpha_img=None):
    mat = _new_material('rt_' + name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = 0.0
    if alpha_img is not None:
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = alpha_img
        nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
        try:
            mat.surface_render_method = 'DITHERED'
        except Exception:
            mat.blend_method = 'HASHED'
    return mat


# ------------------------------------------------------------ cards
def strand_texture(name, out_dir, single, seed):
    """An alpha texture of fine strands along V (root at v=0, tips at v=1):
    many for a lock, one tapered hair for a lash or brow hair."""
    w, h = (64, 256) if single else (256, 1024)
    rng = np.random.default_rng(seed)
    u = (np.arange(w, dtype=F) + 0.5) / w
    v = (np.arange(h, dtype=F) + 0.5) / h
    # Few and wide, ~45% cover: a card is a few pixels across on screen, and
    # fine strands averaged away in the small mips fell under the alpha test.
    A = np.zeros((h, w), F)
    B = np.ones((h, w), F)
    lines = [(0.5, 0.36, 1.0, 1.0)] if single else [
        (rng.uniform(0.06, 0.94), rng.uniform(0.014, 0.036), rng.uniform(0.72, 1.0), rng.uniform(0.72, 1.0))
        for _ in range(46)]
    for x0, half, end, br in lines:
        # Each hair tapers to its tip (end); each has its own shade (br).
        taper = np.clip(1.0 - v / end, 0.0, 1.0) ** 0.5
        width = half * (0.45 + 0.55 * taper)
        d = np.abs(u[None, :] - x0) / np.maximum(width[:, None], 1e-4)
        hair = np.clip(1.0 - d, 0.0, 1.0) ** 0.7 * (taper[:, None] > 0)
        up = hair > A
        A = np.where(up, hair, A)
        B = np.where(up, br, B)
    root = np.clip(v / 0.04, 0.0, 1.0)[:, None]
    edge = 1.0 if single else np.clip(np.minimum(u, 1.0 - u) / 0.08, 0.0, 1.0)[None, :]
    a = np.clip(A * root * edge, 0.0, 1.0)
    print(f'RT texture {name}: cover {a.mean():.2f}')
    img = bpy.data.images.new(name, w, h, alpha=True)
    px = np.ones((h, w, 4), F)
    px[..., 0] = px[..., 1] = px[..., 2] = B
    px[..., 3] = a
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(out_dir, 'bake', name + '.png')
    img.file_format = 'PNG'
    img.save()
    return img


def ribbons(cu_ob, keep, wmul, npts, skin_kd, skin_n, rng):
    """Flat ribbons along a strand object's strands (all numpy): every kept
    strand resampled to npts points and widened across its tangent in the
    plane of the skin under each point. Returns vertices (2*npts per strand:
    one edge, then the other), quads, UVs (u across, v root to tip) and each
    vertex's strand root point index (for the face channels)."""
    cu = cu_ob.data
    n = len(cu.points)
    P = np.zeros(n * 3, F)
    cu.position_data.foreach_get('vector', P)
    P = P.reshape(-1, 3)
    rad = np.zeros(n, F)
    ra = cu.attributes.get('radius')
    if ra is not None:
        ra.data.foreach_get('value', rad)
    nc = len(cu.curves)
    off = np.zeros(nc + 1, np.int64)
    cu.curve_offset_data.foreach_get('value', off)
    first, count = off[:-1], np.diff(off)
    ok = np.nonzero(count >= 2)[0]
    pick = np.sort(rng.choice(ok, max(1, int(round(len(ok) * keep))), replace=False)) if keep < 1.0 else ok
    C = len(pick)
    t = np.linspace(0.0, 1.0, npts)
    idx = first[pick, None] + np.round(t[None, :] * (count[pick, None] - 1)).astype(np.int64)
    p = P[idx]                                                   # (C, npts, 3)
    tan = np.gradient(p, axis=1)
    tan /= np.maximum(np.linalg.norm(tan, axis=2, keepdims=True), 1e-9)
    # Lie flat on the surface under each point (the normal at the root
    # points up on the crown, along a bang hanging down the forehead: their
    # cross product vanished and the ribbon turned edge-on).
    nrm = skin_n[_nearest(skin_kd, p.reshape(-1, 3))].reshape(C, npts, 3)
    side = np.cross(tan, nrm)
    ln = np.linalg.norm(side, axis=2, keepdims=True)
    alt = np.cross(tan, np.array([0.0, -1.0, 0.0], F))
    side = np.where(ln < 1e-3, alt, side)
    side /= np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-9)
    w = np.maximum(rad[first[pick]], 1e-4)[:, None, None] * wmul * np.linspace(1.0, 0.55, npts)[None, :, None]
    V = np.concatenate([p - side * w / 2, p + side * w / 2], axis=1).reshape(-1, 3).astype(F)
    base = (np.arange(C) * 2 * npts)[:, None]
    j = np.arange(npts - 1)[None, :]
    Q = np.stack([base + j, base + j + npts, base + j + npts + 1, base + j + 1], axis=-1).reshape(-1, 4)
    uv1 = np.stack([np.zeros(npts), t], 1)
    uv = np.concatenate([uv1, np.stack([np.ones(npts), t], 1)])
    UV = np.tile(uv, (C, 1)).astype(F)
    R = np.repeat(first[pick], 2 * npts)
    return V, Q, UV, R, C, nc


def quad_mesh(name, V, Q, UV, matrix):
    """A mesh object from quads, built with foreach_set (from_pydata takes
    minutes at a few hundred thousand quads)."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', np.ascontiguousarray(V, F).ravel())
    me.loops.add(len(Q) * 4)
    me.loops.foreach_set('vertex_index', np.ascontiguousarray(Q, np.int32).ravel())
    me.polygons.add(len(Q))
    me.polygons.foreach_set('loop_start', np.arange(0, len(Q) * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    uvl = me.uv_layers.new(name='UVMap')
    uvl.data.foreach_set('uv', np.ascontiguousarray(UV[Q.ravel()], F).ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = matrix.copy()
    return ob


def paint_mesh(cu_ob, col, skin_kd, skin_n):
    """Every strand of a facial-hair object as a thin flat ribbon in a matte
    of its colour: what the skin's colour bake paints from (a bake takes
    meshes only)."""
    V, Q, UV, R, C, nc = ribbons(cu_ob, 1.0, 2.4, 6, skin_kd, skin_n, np.random.default_rng(0))
    ob = quad_mesh('rt_paint_' + cu_ob.name, V, Q, UV, cu_ob.matrix_world)
    m = _new_material('rt_paint_' + cu_ob.name)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1.0)
    b.inputs['Roughness'].default_value = 1.0
    ob.data.materials.append(m)
    print(f'RT paint {cu_ob.name}: {C} strands as ribbons')
    return ob


def cards_from_curves(cu_ob, keep, wmul, npts, tex, color, skin_kd, skin_n, rng):
    """Alpha cards from a strand object: ribbons over a subset of its
    strands, textured with strands, riding the face channels from their
    roots like the strands do."""
    V, Q, UV, R, C, nc = ribbons(cu_ob, keep, wmul, npts, skin_kd, skin_n, rng)
    ob = quad_mesh(cu_ob.name + '_cards', V, Q, UV, cu_ob.matrix_world)
    ob.data.materials.append(plain_material(cu_ob.name, color, rough=0.45, alpha_img=tex))
    at = _point_attrs(cu_ob.data, FACE_ATTRS, len(cu_ob.data.points))
    root_at = {k: a[R] for k, a in at.items()}
    names = add_morphs(ob, V, face_morphs(V, root_at)) if root_at else []
    print(f'RT cards {cu_ob.name}: {C} of {nc} strands -> {len(Q)} quads, morphs {names}')
    return ob, names


# ------------------------------------------------------------ hidden helpers
# The two poses of each hand never show together; baking one with the other
# in the scene shaded it with the other's surfaces (the fist's dark patches).
ALT_HAND = {'hand_L': 'hand_open_L', 'hand_open_L': 'hand_L', 'hand_R': 'hand_open_R', 'hand_open_R': 'hand_R'}


def never_with(nm, hi_objs, shown_at_rest):
    """Parts that are never in view together with part nm: the other pose of
    the same hand, or (for any other part) the hands not shown at rest."""
    alt = ALT_HAND.get(nm)
    if alt:
        return [o for o in hi_objs if o.name == alt]
    return [o for o in hi_objs if not shown_at_rest.get(o.name, True)]


class unseen_copies:
    """The export's own light copies (decimated parts, cards) out of every
    ray while a bake runs: they lie a hair's width off the surfaces baked
    from and shaded them (dark speckle, false creases)."""
    FLAGS = ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission',
             'visible_volume_scatter', 'visible_shadow')

    def __init__(self, objs):
        self.objs = [o for o in objs if o is not None]

    def __enter__(self):
        self.saved = [(o, [getattr(o, f) for f in self.FLAGS]) for o in self.objs]
        for o in self.objs:
            for f in self.FLAGS:
                setattr(o, f, False)
        return self

    def __exit__(self, *exc):
        for o, vals in self.saved:
            for f, v in zip(self.FLAGS, vals):
                setattr(o, f, v)


# ------------------------------------------------------------ lighting bakes
# Stage 2 of the live hero: Cycles' diffuse light (direct and bounced, the
# subsurface glow with it: since Blender 4 subsurface is part of the diffuse
# passes) on each part, in each frame's pose and lights, without the surface
# colour. The page multiplies it by the colour map and adds live highlights,
# so skin and cloth carry the frames' own light: bounce from the floor and
# wall, the warm SSS in the cheeks and ears, the hair's real soft shadow.
LIGHT_BAKE = {'eyelight_1': 256, 'eyelight_-1': 256,   # eye_spheres: lat-long, fixed to the head
              'skin': 1024, 'sweater_body': 1024, 'sleeves': 512, 'trousers': 512, 'shoes': 512,
              'hand_L': 512, 'hand_R': 512, 'hand_open_L': 512, 'hand_open_R': 512}
LIGHT_SAMPLES = 128
LIGHT_BLUR = 1.2  # px: the bake's sampling noise


def _blur_rgb(img, sigma):
    w, h = img.size
    px = np.zeros(w * h * 4, F)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    r = max(1, int(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    for c in range(3):
        a = px[..., c].copy()
        for axis in (0, 1):
            a = sum(np.roll(a, i - r, axis=axis) * k[i] for i in range(len(k)))
        px[..., c] = a
    img.pixels.foreach_set(px.ravel())


def bake_light(hi, lo, size, name, out_dir, tag):
    nt = lo.data.materials[0].node_tree
    img = bpy.data.images.new(f'{name}_light_{tag}', size, size, alpha=False, float_buffer=True)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    nt.nodes.active = tex
    _select([hi, lo], lo)
    t0 = time.time()
    kw = dict(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, use_selected_to_active=True, cage_extrusion=0.01,
              max_ray_distance=0.03, margin=24, use_clear=True, target='IMAGE_TEXTURES')
    try:
        bpy.ops.object.bake(margin_type='EXTEND', **kw)
    except TypeError:
        bpy.ops.object.bake(**kw)
    _blur_rgb(img, LIGHT_BLUR)
    nt.nodes.remove(tex)
    px = np.zeros(size * size * 4, F)
    img.pixels.foreach_get(px)
    # Written here, not by img.save(): Blender 5.2's HDR writer puts the
    # sRGB-encoded values in the file (0.497 -> 0.733), which every reader
    # takes as linear: the light came out pale and grey.
    write_hdr(os.path.join(out_dir, 'bake', f'{name}_light_{tag}.hdr'), px.reshape(size, size, 4)[::-1, :, :3])
    print(f'RT bake {name} light {tag} {size}px in {time.time() - t0:.1f}s (mean {px.reshape(-1, 4)[:, :3].mean():.3f})')
    return f'bake/{name}_light_{tag}.hdr'


def write_hdr(path, rgb):
    """rgb (H, W, 3) linear float, top row first -> Radiance .hdr (flat RGBE
    scanlines, which every reader takes; no colour management)."""
    rgb = np.maximum(np.asarray(rgb, np.float64), 0.0)
    h, w = rgb.shape[:2]
    m = rgb.max(-1)
    mant, ex = np.frexp(m)
    scale = np.where(m > 1e-32, mant * 256.0 / np.maximum(m, 1e-32), 0.0)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.clip(rgb * scale[..., None], 0, 255).astype(np.uint8)
    out[..., 3] = np.where(m > 1e-32, ex + 128, 0).astype(np.uint8)
    if out[0, 0, 0] == 2 and out[0, 0, 1] == 2 and out[0, 0, 2] < 128:
        out[0, 0] = 0                           # would read as a run-length marker
    with open(path, 'wb') as f:
        f.write(b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n' + f'-Y {h} +X {w}\n'.encode())
        f.write(out.tobytes())


def _set_face(lit, face, blink, squint):
    """The copies' morphs as the page sets them (character.js setFace)."""
    b = min(1.0, max(0.0, blink))
    special = {'Blink_half': 2 * b if b <= 0.5 else 2 - 2 * b, 'Blink': 0.0 if b <= 0.5 else 2 * b - 1,
               'SquintL': squint[0] * (1 - b), 'SquintR': squint[1] * (1 - b)}
    for _, lo, _ in lit:
        keys = lo.data.shape_keys
        if keys is None:
            continue
        for kb in keys.key_blocks[1:]:
            kb.value = special[kb.name] if kb.name in special else float(face.get(kb.name, 0.0))


def _ray_check(lit, tag='pose'):
    """The bake's rays, cast by hand in the frame's pose: from each vertex of
    the copy, 0.01 out along its normal, back in up to 0.03 (cage and ray
    distance as bake_light). Prints the share that hits the full mesh and
    how far the copy lies from it."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    for hi, lo, nm in lit:
        he = hi.evaluated_get(dg)
        hm = he.to_mesh()
        bvh = BVHTree.FromPolygons([he.matrix_world @ v.co for v in hm.vertices], [tuple(p.vertices) for p in hm.polygons])
        he.to_mesh_clear()
        le = lo.evaluated_get(dg)
        lm = le.to_mesh()
        nmat = le.matrix_world.to_3x3().inverted().transposed()
        hits = far = 0
        d = []
        for v in lm.vertices:
            p = le.matrix_world @ v.co
            n = (nmat @ v.normal).normalized()
            loc, _, _, dist = bvh.ray_cast(p + n * 0.01, -n, 0.03)
            hits += loc is not None
            c = bvh.find_nearest(p)
            if c[0] is not None:
                d.append(c[3])
        nv = len(lm.vertices)
        le.to_mesh_clear()
        d = np.array(d)
        print(f'RT rays {tag} {nm}: {hits}/{nv} hit ({hits / max(1, nv):.3f}); '
              f'copy to full: median {np.median(d):.4f}, 90% {np.percentile(d, 90):.4f}, 99% {np.percentile(d, 99):.4f}, max {d.max():.4f}')


def _emit_check(hi, lo, nm, out_dir, tag):
    """The copy, lit only by its own baked light (emission of the map, from
    memory and from the saved file), from the camera, the full part hidden:
    what the live renderer should show for the light alone."""
    sc = bpy.context.scene
    mats0 = list(lo.data.materials)
    cam0, hide0 = lo.visible_camera, hi.hide_render
    for src, img in (('mem', bpy.data.images[f'{nm}_light_{tag}']),
                     ('file', bpy.data.images.load(os.path.join(out_dir, 'bake', f'{nm}_light_{tag}.hdr')))):
        m = bpy.data.materials.new(f'rt_check_{src}')
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        e = nt.nodes.new('ShaderNodeEmission')
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = img
        t.interpolation = 'Linear'
        nt.links.new(t.outputs['Color'], e.inputs['Color'])
        nt.links.new(e.outputs['Emission'], o.inputs['Surface'])
        lo.data.materials.clear()
        lo.data.materials.append(m)
        lo.visible_camera = True
        hi.hide_render = True
        path = os.path.join(out_dir, f'emit_{nm}_{tag}_{src}.exr')
        _render_small(path)
    lo.data.materials.clear()
    for m in mats0:
        lo.data.materials.append(m)
    lo.visible_camera, hi.hide_render = cam0, hide0


def _render_small(path):
    sc = bpy.context.scene
    r = sc.render
    keep = (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, r.use_motion_blur)
    ims = r.image_settings
    fmt = (ims.media_type if hasattr(ims, 'media_type') else None, ims.file_format, ims.color_depth)
    r.resolution_x, r.resolution_y, r.resolution_percentage = 640, 360, 100
    r.use_motion_blur = False
    if hasattr(ims, 'media_type'):
        ims.media_type = 'MULTI_LAYER_IMAGE'
    ims.file_format = 'OPEN_EXR_MULTILAYER'
    ims.color_depth = '32'
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RT check render ->', path)
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, r.use_motion_blur = keep
    if fmt[0]:
        ims.media_type = fmt[0]
    ims.file_format, ims.color_depth = fmt[1], fmt[2]


def _light_check(path):
    """The scene as the light bake sees it: every light's state, and the
    frame rendered from the camera (Combined, 640x360) to set against a
    plain render of the same frame."""
    sc = bpy.context.scene
    for o in sc.objects:
        if o.type == 'LIGHT':
            L = o.data
            print(f'RT light {o.name:8s} hide={o.hide_render} energy={L.energy:.1f} colour={tuple(round(c, 2) for c in L.color)} '
                  f'at={tuple(round(c, 2) for c in o.matrix_world.translation)} diffuse={o.visible_diffuse} '
                  f'anim={bool(L.animation_data and L.animation_data.action)}')
    print('RT world', sc.world.name if sc.world else None, 'camera', sc.camera.name if sc.camera else None, 'frame', sc.frame_current)
    shadowless = [o.name for o in sc.objects if o.type in ('MESH', 'CURVES') and not o.hide_render and not o.visible_shadow]
    print('RT no shadow:', shadowless)
    r = sc.render
    keep = (r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, r.use_motion_blur)
    ims = r.image_settings
    fmt = (ims.media_type if hasattr(ims, 'media_type') else None, ims.file_format, ims.color_depth)
    r.resolution_x, r.resolution_y, r.resolution_percentage = 640, 360, 100
    r.use_motion_blur = False
    if hasattr(ims, 'media_type'):
        ims.media_type = 'MULTI_LAYER_IMAGE'
    ims.file_format = 'OPEN_EXR_MULTILAYER'
    ims.color_depth = '32'
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RT light check render ->', path)
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, r.use_motion_blur = keep
    if fmt[0]:
        ims.media_type = fmt[0]
    ims.file_format, ims.color_depth = fmt[1], fmt[2]


def bake_lighting(ctx, lit, made, hi_objs, out_dir):
    """Every (hi, lo, name) in lit baked in both frames' pose and lights.
    Returns {lo name: {frame: file}}."""
    sc, rig = ctx['sc'], ctx['rig']
    samples0 = sc.cycles.samples
    sc.cycles.samples = LIGHT_SAMPLES
    if ctx['a'].get('rtlightcheck'):
        _ray_check(lit, 'rest')
    rig.data.pose_position = 'POSE'
    for pv in ctx['pivots']:
        for ct in pv.constraints:
            ct.mute = False
    hands = {o.name: o for o in hi_objs if o.name.startswith('hand')}
    vis0 = {n: o.hide_render for n, o in hands.items()}
    # The frame's expression on both sides of the bake: the face and blink
    # modifiers back on in the scene (they are keyed with the clip), and the
    # same weights on the copies' morphs as the page sets (Character.setFace).
    face_mods = [md for o in sc.objects for md in getattr(o, 'modifiers', ())
                 if md.type == 'NODES' and md.name in ('face', 'blink')]
    mods0 = [(md, md.show_render, md.show_viewport) for md in face_mods]
    import face as FC
    out = {}
    try:
        for md in face_mods:
            md.show_render = md.show_viewport = True
        with unseen_copies(made):
            for tag, fr in (('top', 1), ('end', ctx['spec']['frames'])):
                sc.frame_set(fr)
                st = ctx['spec']['fn'](fr - 1)
                _set_face(lit, FC.derived(st.get('face', {})), float(st.get('blink', 0.0)),
                          [float(st.get('face', {}).get(k, 0.0)) for k in ('squint_L', 'squint_R')])
                bpy.context.view_layer.update()
                open_r = st.get('hand_R', 'fist') == 'open'
                shown = {'hand_L': True, 'hand_open_L': False, 'hand_R': not open_r, 'hand_open_R': open_r}
                if tag == 'top' and ctx['a'].get('rtlightcheck'):
                    _ray_check(lit)
                for hi, lo, nm in lit:
                    # A hand is baked in its own pose, its other pose out of
                    # the scene; everything else with the frame's hands.
                    for hn, o in hands.items():
                        o.hide_render = (hn == ALT_HAND.get(nm)) if nm in ALT_HAND else not shown.get(hn, True)
                    out.setdefault(lo.name, {})[tag] = bake_light(hi, lo, LIGHT_BAKE[nm], nm, out_dir, tag)
                    if tag == 'top' and ctx['a'].get('rtlightcheck'):
                        _emit_check(hi, lo, nm, out_dir, tag)
    finally:
        sc.cycles.samples = samples0
        for md, r, v in mods0:
            md.show_render, md.show_viewport = r, v
        _set_face(lit, {}, 0.0, [0.0, 0.0])
        for n, o in hands.items():
            o.hide_render = vis0[n]
        rig.data.pose_position = 'REST'
        for pv in ctx['pivots']:
            for ct in pv.constraints:
                ct.mute = True
            pv.delta_rotation_euler = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()
    return out


# ------------------------------------------------------------ eyes
EYE_COLOR = 1024   # the eye's paint, lat-long about its axis


def _latlong_sphere(name, centre, radius, nu=128, nv=64):
    """A sphere with lat-long UVs about the gaze at rest (-Y): theta from -Y
    (the iris centre at theta 0), phi = atan2(z, x); u = phi / 2pi,
    v = 1 - theta / pi (the iris along the top row). Blender world axes; in
    glTF axes the same point is theta = acos(z), phi = atan2(y, x)."""
    th = np.linspace(0.0, np.pi, nv + 1)
    ph = np.linspace(0.0, 2.0 * np.pi, nu + 1)
    T, P = np.meshgrid(th, ph, indexing='ij')
    d = np.stack([np.sin(T) * np.cos(P), -np.cos(T), np.sin(T) * np.sin(P)], -1)
    verts = (np.asarray(centre, np.float64) + radius * d).reshape(-1, 3)
    uv = np.stack([P / (2.0 * np.pi), 1.0 - T / np.pi], -1).reshape(-1, 2)
    at = lambda i, j: i * (nu + 1) + j
    faces = [(at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)) for i in range(nv) for j in range(nu)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces)
    me.update()
    lay = me.uv_layers.new(name='UVMap')
    li = np.zeros(len(me.loops), np.int64)
    me.loops.foreach_get('vertex_index', li)
    lay.data.foreach_set('uv', uv[li].astype(F).ravel())
    me.shade_smooth() if hasattr(me, 'shade_smooth') else None
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    # A bake target only: out of every ray, or it would cover the eye.
    for fl in unseen_copies.FLAGS:
        setattr(ob, fl, False)
    return ob


def eye_lid_map(side, W=256, H=256):
    """The upper lid's travel over the eye, laid out as the eye's light bake
    (_latlong_sphere: row 0 at the gaze's pole): U = 0 at the open lid's
    edge, 1 where the lids meet (rig.blink_rotation), so at blink b the lid
    covers U < b and its shadow on the white starts just past b. The light
    is baked with the stop's own lid; the page moves that shadow with the
    blink (materials.js eyeMaterial). Returned clipped to -0.5..1.5."""
    import figure as FG
    import rig as RG
    import sdf as S
    T = (np.arange(H) + 0.5) / H * np.pi
    P = (np.arange(W) + 0.5) / W * 2.0 * np.pi
    T, P = np.meshgrid(T, P, indexing='ij')
    d = np.stack([np.sin(T) * np.cos(P), -np.cos(T), np.sin(T) * np.sin(P)], -1).reshape(-1, 3).astype(F)
    q = (S.mirror_x(FG.eyeball_center(side) + F(0.2) * d) - FG.EYE_C).astype(F)
    phi, theta = FG._eye_angles(q)
    o = FG.EYE_OPEN
    tu = FG._lid_curve(phi, o['top'], o['top_at'], o)
    tl = FG._lid_curve(phi, o['bot'], o['bot_at'], o, o.get('fullness_bot'))
    meet = tl + F(RG.BLINK['meet']) * (tu - tl)
    return np.clip((tu - theta) / np.maximum(tu - meet, 1e-3), -0.5, 1.5).reshape(H, W).astype(F)


def save_gray_png(path, a):
    """An 8-bit grey PNG of a (H, W) in 0..1, row 0 at the top."""
    import struct
    import zlib
    h, w = a.shape
    raw = b''.join(b'\x00' + bytes(row) for row in np.round(np.clip(a, 0, 1) * 255).astype(np.uint8))

    def chunk(t, data):
        return struct.pack('>I', len(data)) + t + data + struct.pack('>I', zlib.crc32(t + data) & 0xffffffff)
    with open(path, 'wb') as fh:
        fh.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0))
                 + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def eye_spheres(rig, out_dir):
    """Stage 3 eyes. The eyeball is a painted sphere (build_hero eye_inner)
    under a clear shell whose dome refracts the iris; it turns under its
    lids, so neither its paint nor its light can sit on its own UVs as a
    bake: the paint turns with the gaze, the light (the lids' shadow and
    occlusion) stays with the head. Both go on lat-long spheres instead, the
    page looking them up by direction from the eye's centre: the paint here,
    at rest (the eye's frame is the head's), and the light per stop through
    bake_lighting (the sphere rides the head bone). Returns {side: info}."""
    import figure as FG
    import rig as RG
    out = {}
    for side in (1, -1):
        hi = bpy.data.objects.get(f'eye_inner_{side}')
        if hi is None:
            continue
        c = FG.eyeball_center(side)
        r = FG.EYE_R - 0.003                       # build_hero: eye_inner's radius
        ob = _latlong_sphere(f'eyelight_{side}', c, r)
        ob.data.materials.append(plain_material(f'eyelight_{side}', (1.0, 1.0, 1.0)))
        nt = ob.data.materials[0].node_tree
        img = bpy.data.images.new(f'eye_{side}_color', EYE_COLOR, EYE_COLOR, alpha=False)
        img.colorspace_settings.name = 'sRGB'
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        nt.nodes.active = tex
        _select([hi, ob], ob)
        t0 = time.time()
        if not QUICK['on']:
            bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_selected_to_active=True, cage_extrusion=0.01,
                                max_ray_distance=0.03, margin=8, use_clear=True, target='IMAGE_TEXTURES')
            img.filepath_raw = os.path.join(out_dir, 'bake', f'eye_{side}_color.png')
            img.file_format = 'PNG'
            img.save()
        nt.nodes.remove(tex)
        print(f'RT bake eye {side} colour {EYE_COLOR}px lat-long in {time.time() - t0:.1f}s')
        RG.parent_bone(ob, rig, 'head')
        save_gray_png(os.path.join(out_dir, 'bake', f'eyelid_{side}.png'), (eye_lid_map(side) + 0.5) / 2.0)
        out[side] = {'hi': hi, 'ob': ob, 'bake': f'eyelight_{side}', 'centre': gl_vec(c), 'radius': float(r),
                     'color': f'bake/eye_{side}_color.png', 'lid': f'bake/eyelid_{side}.png'}
    return out


# ------------------------------------------------------------ strands
# Strand objects exported as strands for the live renderer (render.js draws
# each as a camera-facing ribbon of its true width; the accumulated samples
# anti-alias them): share of strands kept, points kept along each.
STRANDS = {'asset_strands': (0.4, 12),
           # Facial hair (stage 3): every hair, few points (they are short);
           # each rides the face channels from its root (strands_*_fx.bin).
           'brows_strands': (1.0, 6), 'moustache_strands': (1.0, 6), 'goatee_strands': (1.0, 6),
           # Lashes: every lash. They turn with the lids (blink, squint), so
           # their channels are per point, and the skin they grow from faces
           # away from the eyeball (strands_*_skin.bin).
           # (Curled 40-72 degrees: 10 and 8 points keep the curve smooth.)
           'lash_strands': (1.0, 10), 'lower_lash_strands': (1.0, 8)}


def _hair_params(cu_ob):
    """The Principled Hair settings the strands render with in Cycles."""
    out = {}
    mat = cu_ob.data.materials[0] if len(cu_ob.data.materials) else None
    if mat is None or not mat.node_tree:
        return out
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_HAIR_PRINCIPLED':
            for k in ('Melanin', 'Melanin Redness', 'Roughness', 'Radial Roughness', 'Coat', 'IOR',
                      'Random Color', 'Random Roughness'):
                if k in n.inputs:
                    out[k.lower().replace(' ', '_')] = float(n.inputs[k].default_value)
        if n.type == 'MAP_RANGE':
            out['melanin_root'] = float(n.inputs['To Min'].default_value)
            out['melanin_tip'] = float(n.inputs['To Max'].default_value)
    return out


def export_strands(cu_ob, out_dir, keep, npts, rng):
    """A share of cu_ob's strands, each resampled to npts points, in glTF
    axes at rest: positions as uint16 over the bounding box, radii as uint16
    over the largest, one random byte per strand. Little-endian, in order:
    positions (n*npts*3 u16), radii (n*npts u16), random (n u8)."""
    cu = cu_ob.data
    n = len(cu.points)
    P = np.zeros(n * 3, F)
    cu.position_data.foreach_get('vector', P)
    P = P.reshape(-1, 3)
    rad = np.full(n, 0.0005, F)
    ra = cu.attributes.get('radius')
    if ra is not None:
        ra.data.foreach_get('value', rad)
    nc = len(cu.curves)
    off = np.zeros(nc + 1, np.int64)
    cu.curve_offset_data.foreach_get('value', off)
    first, count = off[:-1], np.diff(off)
    ok = np.nonzero(count >= 2)[0]
    pick = np.sort(rng.choice(ok, max(1, int(round(len(ok) * keep))), replace=False)) if keep < 1.0 else ok
    ns = len(pick)
    t = np.linspace(0.0, 1.0, npts)
    f = t[None, :] * (count[pick, None] - 1)
    i0 = np.floor(f).astype(np.int64)
    i1 = np.minimum(i0 + 1, count[pick, None] - 1)
    w = (f - i0)[..., None]
    a0, a1 = first[pick, None] + i0, first[pick, None] + i1
    p = P[a0] * (1 - w) + P[a1] * w                              # (ns, npts, 3), object space
    r = rad[a0] * (1 - w[..., 0]) + rad[a1] * w[..., 0]
    m = np.array(C @ cu_ob.matrix_world)                         # to glTF axes
    pw = p.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    # The strand's width scales with the object's.
    r = r * float(np.cbrt(abs(np.linalg.det(m[:3, :3]))))
    lo, hi = pw.min(0), pw.max(0)
    q = np.round((pw - lo) / np.maximum(hi - lo, 1e-9) * 65535).astype('<u2')
    rmax = float(r.max())
    rq = np.round(r.ravel() / rmax * 65535).astype('<u2')
    rnd = rng.integers(0, 256, ns).astype(np.uint8)
    fn = f'strands_{cu_ob.name}.bin'
    with open(os.path.join(out_dir, fn), 'wb') as fh:
        fh.write(q.tobytes())
        fh.write(rq.tobytes())
        fh.write(rnd.tobytes())
    print(f'RT strands {cu_ob.name}: {ns} of {nc} x {npts} points -> {fn} '
          f'({os.path.getsize(os.path.join(out_dir, fn)) / 1048576:.1f} MB), radius max {rmax:.5f}')
    out = {'file': fn, 'count': int(ns), 'of': int(nc), 'points': int(npts), 'min': [float(x) for x in lo],
           'max': [float(x) for x in hi], 'radius_max': rmax, 'bone': 'head', 'material': _hair_params(cu_ob)}
    # The face channels (rig.add_face), in glTF axes, float32, channel-major.
    root = first[pick]
    at = _point_attrs(cu, FACE_ATTRS, n)
    ang = at.get('blink_angle')
    if ang is not None and np.abs(ang[root]).max() > 1e-6:
        # On the lids: they turn about the eyeball, a lash's tip on a bigger
        # arc than its root, so per point: the meshes' morphs (face_morphs:
        # the translations, the blink at half and full, each squint), less
        # the rest, resampled as the points are. (C, ns, npts, 3)
        mo = face_morphs(P, at)
        names = sorted(mo)
        D = np.stack([((mo[k][a0] * (1 - w) + mo[k][a1] * w) - p) @ m[:3, :3].T for k in names]).astype('<f4')
        # The skin a lash grows from: away from the eyeball.
        nrm = (P[root] - at['blink_center'][root]) @ m[:3, :3].T
        nrm = (nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)).astype('<f4')
        sfn = f'strands_{cu_ob.name}_skin.bin'
        with open(os.path.join(out_dir, sfn), 'wb') as fh:
            fh.write(nrm.tobytes())
        out['skin'] = {'file': sfn}
        per_point = True
    else:
        # Elsewhere each hair moves as its root does: per strand and channel
        # one offset. (C, ns, 3)
        fx = {k[3:]: d for k, d in at.items() if k.startswith('fx_') and d.ndim == 2 and np.abs(d).max() > 1e-6}
        names = sorted(fx)
        D = np.stack([fx[k][root] @ m[:3, :3].T for k in names]).astype('<f4') if names else None
        per_point = False
    if names:
        ffn = f'strands_{cu_ob.name}_fx.bin'
        with open(os.path.join(out_dir, ffn), 'wb') as fh:
            fh.write(D.tobytes())
        out['fx'] = {'file': ffn, 'channels': names, 'per_point': per_point}
        print(f'RT strands {cu_ob.name}: face channels {names}' + (' per point' if per_point else ''))
    return out


# ------------------------------------------------------------ the export
def _rig_child(ob, rig):
    p = ob
    while p is not None:
        if p == rig:
            return True
        p = p.parent
    return any(md.type == 'ARMATURE' and md.object == rig for md in getattr(ob, 'modifiers', []))


def state_at(ctx, frame):
    """Everything the page needs at one frame of the keyed hero clip."""
    sc, cam, rig = ctx['sc'], ctx['cam'], ctx['rig']
    sc.frame_set(frame)
    st = ctx['spec']['fn'](frame - 1)
    import face as FC
    d = cam.data
    out = {
        'camera': {'matrix': gl_mat(cam.matrix_world), 'lens': d.lens, 'sensor': d.sensor_width,
                   'sensor_fit': d.sensor_fit, 'aspect': sc.render.resolution_x / sc.render.resolution_y,
                   'dof': bool(d.dof.use_dof), 'fstop': d.dof.aperture_fstop,
                   'focus': gl_vec(d.dof.focus_object.matrix_world.translation) if d.dof.focus_object else None},
        'lights': {},
        'pose': {},
        'face': {k: float(v) for k, v in FC.derived(st.get('face', {})).items()},
        'blink': float(st.get('blink', 0.0)),
        'squint': [float(st.get('face', {}).get('squint_L', 0.0)), float(st.get('face', {}).get('squint_R', 0.0))],
        'gaze': gl_vec(ctx['gaze'].matrix_world.translation),
        'look': float(st.get('look', 0.0)),
        'eyes': [float(x) for x in st.get('eyes', (0.0, 0.0, 0.0))],
        'hand_R': st.get('hand_R', 'fist'),
    }
    for pb in rig.pose.bones:
        q = pb.rotation_euler.to_quaternion() if pb.rotation_mode != 'QUATERNION' else pb.rotation_quaternion
        if abs(q.w - 1.0) > 1e-7:
            out['pose'][pb.name] = [q.x, q.y, q.z, q.w]
    for ob in sc.objects:
        if ob.type != 'LIGHT' or ob.hide_render:
            continue
        L = ob.data
        e = {'type': L.type, 'color': list(L.color), 'energy': L.energy, 'matrix': gl_mat(ob.matrix_world),
             'position': gl_vec(ob.matrix_world.translation),
             'direction': gl_vec(ob.matrix_world.to_3x3() @ Vector((0, 0, -1))),
             'radius': getattr(L, 'shadow_soft_size', 0.0)}
        if L.type == 'SPOT':
            e.update(spot_size=L.spot_size, spot_blend=L.spot_blend)
        if L.type == 'AREA':
            e.update(shape=L.shape, size=L.size, size_y=getattr(L, 'size_y', L.size))
        if L.type == 'SUN':
            e.update(angle=L.angle)
        out['lights'][ob.name] = e
    return out


def light_passes(ctx, path, frame=1, res=(640, 360)):
    """The frame as Cycles renders it, split: diffuse colour, direct and
    indirect diffuse light, glossy, combined, in one multilayer EXR (linear,
    no view transform), to set the live renderer's linear output against."""
    sc = ctx['sc']
    vl = bpy.context.view_layer
    for k in ('use_pass_diffuse_color', 'use_pass_diffuse_direct', 'use_pass_diffuse_indirect',
              'use_pass_glossy_color', 'use_pass_glossy_direct', 'use_pass_glossy_indirect'):
        setattr(vl, k, True)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    ims = sc.render.image_settings
    if hasattr(ims, 'media_type'):             # Blender 5: pick the media type first
        ims.media_type = 'MULTI_LAYER_IMAGE'
    ims.file_format = 'OPEN_EXR_MULTILAYER'
    ims.color_depth = '32'
    sc.render.use_motion_blur = False
    sc.frame_set(frame)
    for o in sc.objects:
        if o.type == 'LIGHT':
            L = o.data
            print(f'RT plain light {o.name:8s} hide={o.hide_render} energy={L.energy:.1f} colour={tuple(round(c, 2) for c in L.color)} '
                  f'at={tuple(round(c, 2) for c in o.matrix_world.translation)} diffuse={o.visible_diffuse}')
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'RT check passes frame {frame} -> {path} in {time.time() - t0:.0f}s')
    # Blender 5.2 writes only Combined here, so the diffuse comes from a
    # second render: every Principled BSDF without its specular, coat and
    # sheen leaves the diffuse (subsurface with it) alone in Combined.
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type != 'BSDF_PRINCIPLED':
                continue
            for k in ('Specular IOR Level', 'Coat Weight', 'Sheen Weight'):
                s = n.inputs.get(k)
                if s is None:
                    continue
                for l in list(s.links):
                    m.node_tree.links.remove(l)
                s.default_value = 0.0
    flat = path.replace('.exr', '_flat.exr')
    sc.render.filepath = flat
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'RT check diffuse only frame {frame} -> {flat} in {time.time() - t0:.0f}s')
    # And the albedo: each Principled BSDF's base colour as emission, in
    # place of the shader (what the diffuse colour pass would hold).
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        nt = m.node_tree
        outs = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL']
        bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
        if not outs or not bsdf:
            continue
        em = nt.nodes.new('ShaderNodeEmission')
        bc = bsdf[0].inputs['Base Color']
        if bc.links:
            nt.links.new(bc.links[0].from_socket, em.inputs['Color'])
        else:
            em.inputs['Color'].default_value = bc.default_value
        for o in outs:
            nt.links.new(em.outputs['Emission'], o.inputs['Surface'])
    alb = path.replace('.exr', '_albedo.exr')
    sc.render.filepath = alb
    bpy.ops.render.render(write_still=True)
    print(f'RT check albedo frame {frame} -> {alb}')


def export(ctx):
    """ctx: the keyed hero scene from stage_anim (sc, cam, rig, pivots, gaze,
    spec, a)."""
    a, sc, rig = ctx['a'], ctx['sc'], ctx['rig']
    out_dir = os.path.abspath(a.get('rtout', 'public/hero/live'))
    os.makedirs(os.path.join(out_dir, 'bake'), exist_ok=True)
    if str(a.get('plates', '0')) == 'only':     # --plates only: the plates, no export
        plates(ctx, [], out_dir)
        return
    if a.get('rtcheck'):                        # --rtcheck <exr>: the light passes, no export
        light_passes(ctx, a['rtcheck'])
        return
    rng = np.random.default_rng(7)
    t_all = time.time()
    QUICK['on'] = str(a.get('rtquick', '0')) == '1'

    # Rest for everything below: the meshes are taken, weighted and given
    # their morphs in the pose they were modelled in.
    rig.data.pose_position = 'REST'
    for pv in ctx['pivots']:
        for ct in pv.constraints:
            ct.mute = True
        pv.delta_rotation_euler = (0.0, 0.0, 0.0)
        pv.animation_data_clear()
    bpy.context.view_layer.update()

    import rig as RG
    import figure as FG

    hi_objs = [o for o in sc.objects if o.type == 'MESH' and _rig_child(o, rig)
               and not o.name.startswith(('stage_', 'rt_'))]
    curve_objs = [o for o in sc.objects if o.type == 'CURVES' and o.name in CARDS]
    # The facial-hair masses only shape where strands root; Cycles never
    # shows them (hidden in render). The hands' visibility is keyed, so
    # they're judged below, not here.
    gone = sorted(o.name for o in hi_objs if o.hide_render and not o.name.startswith('hand'))
    hi_objs = [o for o in hi_objs if o.name not in gone]
    print('RT left out (hidden in render):', gone)
    print('RT parts:', [o.name for o in hi_objs], 'strands:', [o.name for o in curve_objs])
    # Neutral face for the meshes and the bakes: the face (and blink)
    # modifiers are keyed with the clip's expression at whatever frame the
    # scene is on. Off for the rest of the export; the plates hide the parts.
    # The hands' visibility is keyed too (fist or open); a hidden object
    # can't be baked from, so every part is shown and its keys dropped.
    shown_at_rest = {}
    for o in hi_objs + curve_objs:
        for md in o.modifiers:
            if md.type == 'NODES' and md.name in ('face', 'blink'):
                md.show_viewport = md.show_render = False
        shown_at_rest[o.name] = not o.name.startswith('hand_open')
        if o.name.startswith('hand'):
            o.animation_data_clear()
        o.hide_render = o.hide_viewport = False
        o.hide_set(False)
    bpy.context.view_layer.update()

    samples0 = sc.cycles.samples
    sc.cycles.samples = 16
    parts, morphs, made = {}, {}, []
    jobs = []
    for hi in hi_objs:
        nm = hi.name
        if nm == 'skin':
            # The skin is one mesh head to toe; the head needs the triangles
            # and the texels (the top of the page is a close-up of the face).
            # Cut below the collar, where the sweater hides the seam: the head
            # and neck get their own maps, the hidden body a token one.
            ch = rig.data.bones['chest']
            cut = (rig.matrix_world @ ((ch.head_local + ch.tail_local) * 0.5)).z
            print(f'RT chest bone {tuple(ch.head_local)} -> {tuple(ch.tail_local)}, rig at {tuple(rig.matrix_world.translation)}')
            head = decimated(hi, SKIN_HEAD[0] * 2, 'rt_skin')
            body = split_below(head, cut, 'rt_skin_body')
            redecimate(head, SKIN_HEAD[0])
            jobs.append((hi, head, SKIN_HEAD[1], 'skin'))
            if body is not None:
                redecimate(body, SKIN_BODY[0])
                jobs.append((hi, body, SKIN_BODY[1], 'skin_body'))
            continue
        cornea = nm.startswith('cornea')
        eye = nm.startswith('eye_inner')
        tris, size = (CORNEA_LOW, 0) if cornea else EYE_LOW if eye else LOW.get(nm, DEFAULT_LOW)
        jobs.append((hi, decimated(hi, tris, 'rt_' + nm), size, nm))
    if a.get('rtonly'):                         # --rtonly skin,trousers: those parts only (checks)
        only = set(a['rtonly'].split(','))
        for j in [j for j in jobs if j[3] not in only]:
            bpy.data.objects.remove(j[1])
        jobs = [j for j in jobs if j[3] in only]
    # The full skin, for laying strands flat on it (paint and cards).
    sk = bpy.data.objects['skin']
    skin_v = _verts(sk)
    skin_n = np.zeros(len(sk.data.vertices) * 3, F)
    sk.data.vertices.foreach_get('normal', skin_n)
    skin_n = skin_n.reshape(-1, 3)
    skin_kd = _kd(skin_v)
    ao_of = {}
    for hi, lo, size, bake_name in jobs:
        nm = hi.name
        cornea = nm.startswith('cornea')
        eye = nm.startswith('eye_inner')
        v = _verts(lo)
        if cornea:
            lo.data.materials.clear()
            lo.data.materials.append(plain_material(nm, (1.0, 1.0, 1.0), rough=0.03))
        else:
            unwrap(lo)
            # The decimated surface lies within a few thousandths of the full
            # one; search a little either side of it for the detail to bake.
            paint = []
            if nm == 'skin':
                paint = [paint_mesh(bpy.data.objects[n], c, skin_kd, skin_n) for n, c in FACE_PAINT.items()
                         if n in bpy.data.objects]
            bake_maps(hi, lo, size, bake_name, out_dir, ext=0.01, ray=0.03, paint=paint)
            if not eye:
                # The eyeball turns under its lids: no fixed shading on it.
                ao_size = size[1] if isinstance(size, (tuple, list)) else size
                with unseen_copies([j[1] for j in jobs]):
                    ao_of[lo.name] = bake_ao(hi, lo, ao_size, bake_name, out_dir, ext=0.01, ray=0.03,
                                             hide=list(paint) + never_with(nm, hi_objs, shown_at_rest))
            if nm == 'skin':
                hair_shadow = bake_hair_shadow(hi, lo, 1024, bake_name, out_dir, ext=0.01, ray=0.03)
            for ob in paint:
                bpy.data.objects.remove(ob, do_unlink=True)
        # Ride the rig as the full part does: skinned with the same weights,
        # or on the same bone or pivot.
        wfn = None
        if nm == 'skin':
            wfn = RG.weights_skin
        elif nm in RG.WEIGHTS:
            wfn = RG.WEIGHTS[nm]
        elif nm.startswith(('hand_L', 'hand_R', 'hand_open')):
            wfn = RG.weights_hand
        if wfn is not None:
            RG.bind(lo, wfn(v), rig)
        elif hi.parent is not None:
            mw = lo.matrix_world.copy()
            lo.parent = hi.parent
            lo.parent_type = hi.parent_type
            if hi.parent_type == 'BONE':
                lo.parent_bone = hi.parent_bone
            bpy.context.view_layer.update()
            lo.matrix_world = mw
        # The face channels this part carries, sampled from the full mesh's
        # stored fields at each kept vertex (the fields are smooth).
        hat = _point_attrs(hi.data, FACE_ATTRS, len(hi.data.vertices))
        if hat:
            near = _nearest(_kd(_verts(hi)), v)
            names = add_morphs(lo, v, face_morphs(v, {k: x[near] for k, x in hat.items()}))
            if names:
                morphs[lo.name] = names
        kind = ('cornea' if cornea else 'eye' if eye else 'skin' if nm in ('skin',) or nm.startswith('hand')
                else 'teeth' if nm in ('teeth', 'tongue') else 'beard' if nm in ('brows', 'moustache', 'goatee') else 'cloth')
        parts[lo.name] = {'kind': kind, 'from': nm, 'hidden': not shown_at_rest[nm]}
        if lo.name in ao_of:
            parts[lo.name]['ao'] = ao_of[lo.name]
        if nm == 'skin':
            parts[lo.name]['hair_shadow'] = hair_shadow
        print(f'RT part {lo.name}: {len(lo.data.polygons)} tris, kind {kind}')
        made.append(lo)
    sc.cycles.samples = samples0
    lit = [(hi, lo, nm) for hi, lo, size, nm in jobs if nm in LIGHT_BAKE]
    # The eyes' paint (here, at rest) and light (with the rest, per stop).
    eyes = {}
    if str(a.get('rteyes', '1')) == '1' and not a.get('rtonly'):
        try:
            eyes = eye_spheres(rig, out_dir)
        except Exception as e:                  # extra: never lose the export to it
            print(f'RT eyes FAILED: {e!r}')
        lit += [(e['hi'], e['ob'], e['bake']) for e in eyes.values()]

    # Strands to cards.
    tex = {'strands': strand_texture('rt_strands', out_dir, False, 3), 'strand': strand_texture('rt_strand', out_dir, True, 4)}
    for cu in curve_objs:
        keep, wmul, npts, tx, col = CARDS[cu.name]
        ob, names = cards_from_curves(cu, keep, wmul, npts, tex[tx], col, skin_kd, skin_n, rng)
        RG.parent_bone(ob, rig, 'head')
        if names:
            morphs[ob.name] = names
        parts[ob.name] = {'kind': 'hair' if cu.name == 'asset_strands' else 'facial_hair' if 'lash' not in cu.name else 'lash',
                          'from': cu.name}
        made.append(ob)

    # The head hair as strands, for the live strand renderer.
    strands = {}
    if str(a.get('rtstrands', '1')) == '1':
        for cu in curve_objs:
            if cu.name in STRANDS:
                try:
                    strands[cu.name] = export_strands(cu, out_dir, *STRANDS[cu.name], rng=rng)
                except Exception as e:          # a strand set is extra: never lose the export to one
                    print(f'RT strands {cu.name} FAILED: {e!r}')

    # Cycles' own diffuse light on each part, in each frame's pose and lights.
    if str(a.get('rtlight', '1')) == '1':
        eye_of = {e['ob'].name: e for e in eyes.values()}
        for lo_name, by_frame in bake_lighting(ctx, lit, made, hi_objs, out_dir).items():
            if lo_name in eye_of:
                eye_of[lo_name]['light'] = by_frame
            else:
                parts[lo_name]['light'] = by_frame
        if a.get('rtlightcheck'):               # the check is done: no export
            return
    for e in eyes.values():                     # bake targets only
        bpy.data.objects.remove(e['ob'], do_unlink=True)

    # Frames: the hero clip's first and last, with everything keyed on them.
    rig.data.pose_position = 'POSE'
    for pv in ctx['pivots']:
        for ct in pv.constraints:
            ct.mute = False
    frames = {'top': state_at(ctx, 1), 'end': state_at(ctx, ctx['spec']['frames'])}
    rig.data.pose_position = 'REST'
    for pv in ctx['pivots']:
        for ct in pv.constraints:
            ct.mute = True
        pv.delta_rotation_euler = (0.0, 0.0, 0.0)

    meta = {
        'version': 1,
        'credit': 'Hair: Vincent Freelance, Realtime male Fashion Hair collection 07 (CC BY 4.0)',
        'axes': 'gltf',
        'frames': frames,
        'parts': parts,
        'strands': strands,
        'morphs': morphs,
        'pivots': [pv.name for pv in ctx['pivots']],
        'eye_centres': {str(s): gl_vec(FG.eyeball_center(s)) for s in (1, -1)},
        # Stage 3 eyes (eye_spheres): per side the paint (lat-long about the
        # eye's axis, turning with it) and Cycles' light per stop (lat-long,
        # fixed to the head); the cornea's dome for the refraction.
        'eyes': {str(s): {k: e[k] for k in ('centre', 'radius', 'color', 'light', 'lid') if k in e} for s, e in eyes.items()},
        'cornea': dict(zip(('offset', 'radius'), FG.cornea_sphere()), eye_r=float(FG.EYE_R), ior=1.376),
        'world': [0.016, 0.010, 0.036],
        'render': {'res': [sc.render.resolution_x, sc.render.resolution_y], 'view': sc.view_settings.view_transform,
                   'look': sc.view_settings.look, 'exposure': sc.view_settings.exposure},
    }
    # Stage 4 splat hair (splatviews.py + Brush, installed by hand into
    # splats/): trained apart from this export, so carried over from the
    # hero.json being replaced while its files are still there.
    try:
        with open(os.path.join(out_dir, 'hero.json')) as fh:
            old = json.load(fh).get('splats') or {}
        keep = {k: v for k, v in old.items() if os.path.exists(os.path.join(out_dir, v['file']))}
        if keep:
            meta['splats'] = keep
    except (OSError, ValueError):
        pass
    with open(os.path.join(out_dir, 'hero.json'), 'w') as fh:
        json.dump(meta, fh, indent=1)

    # The glTF: the rig, the light parts and the eye pivots.
    _select([rig] + made + list(ctx['pivots']), rig)
    kw = dict(filepath=os.path.join(out_dir, 'hero.glb'), export_format='GLB', use_selection=True,
              export_apply=False, export_yup=True, export_animations=False, export_skins=True, export_morph=True,
              export_morph_normal=False, export_def_bones=False, export_materials='EXPORT',
              export_image_format='WEBP', export_image_quality=88, export_lights=False, export_cameras=False,
              export_extras=True, export_rest_position_armature=True)
    while True:
        try:
            bpy.ops.export_scene.gltf(**kw)
            break
        except TypeError as e:
            bad = str(e).split('"')[1] if '"' in str(e) else None
            if not bad or bad not in kw:
                raise
            print('gltf: dropping unsupported option', bad)
            kw.pop(bad)
    print(f'RT wrote {out_dir}/hero.glb ({os.path.getsize(os.path.join(out_dir, "hero.glb")) / 1048576:.1f} MB) '
          f'and hero.json in {time.time() - t_all:.0f}s')

    if str(a.get('plates', '0')) == '1':
        plates(ctx, made, out_dir)


def plates(ctx, made, out_dir):
    """The two frames without him in view: the stage as the frames show it,
    his shadow and bounce light still on it. He stays in the scene, unseen by
    the camera, so the floor carries the frames' own soft shadow (the key is
    a big panel; a shadow map can't match it) and the live figure stands in
    it."""
    sc, rig = ctx['sc'], ctx['rig']
    rig.data.pose_position = 'POSE'
    for o in made:                         # the export's own low-poly copies
        o.hide_render = True
    for o in sc.objects:
        if o in made or o.type not in ('MESH', 'CURVES') or not _rig_child(o, rig):
            continue
        o.visible_camera = False
        # After a full export the hands' keyed visibility is gone and every
        # hand is shown: keep the fists (his rest hands), drop the open ones.
        if o.name.startswith('hand_open') and not o.animation_data:
            o.hide_render = True
    for nm, fr in (('plate_top', 1), ('plate_end', ctx['spec']['frames'])):
        sc.frame_set(fr)
        sc.render.filepath = os.path.join(out_dir, nm + '.png')
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'RT plate {nm} (frame {fr}) in {time.time() - t0:.0f}s')
