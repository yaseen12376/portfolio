"""
The hero's rig, for the animation stage (build_hero.py --stage anim).

One armature built from the body's own joint constants (body.py), and skin
weights read off the SDF parts themselves. A point on the sweater is on the
arm or the torso according to which of the two fields it lies on (`_arm` or
`_torso`), and a point on the skin is on the head or the neck the same way.
That gives clean weights with no painting and no bone-heat solve, and it
handles the armpit, where a nearest-bone rule would hand the side of the
torso to the arm.

Rigid parts (hair, facial hair, lashes, teeth, tongue, eyes) ride on the head
bone. The eyes turn on pivots under it (the gaze).

The blink rotates the lids round the eyeball. The lids are shells
concentric with it, so turning the upper lid's band down about the eye's
centre slides it over the ball the way a real lid moves, and the lashes turn
with their root. A Geometry Nodes modifier does the rotation from per-point
attributes (axis, angle, centre) and one 'Factor' input, before the
armature: an exact arc, where a linear shape key would cut the chord through
the eyeball halfway.

Axes (bone-local, as kit/people.py): every bone's local Z faces forward
(-Y). A bone pointing down (arm, leg): +X swings it forward; +Z swings it
toward +X (out for the left side, in for the right); Y twists it. A bone
pointing up (spine, neck, head): +X bends it forward (a nod); +Y turns it
toward +X (the figure's left); +Z tilts its top toward -X.
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import body as BD
import figure as FG
import sdf as S

F = np.float32


def _ss(a, b, x):
    t = np.clip((np.asarray(x, F) - F(a)) / F(b - a), 0.0, 1.0)
    return (t * t * (F(3.0) - F(2.0) * t)).astype(F)


def _lerp(a, b, t):
    return tuple(float(x) + (float(y) - float(x)) * t for x, y in zip(a, b))


# ------------------------------------------------------------------ joints
ELBOW_T = 0.48          # elbow, as a fraction from the shoulder end to the wrist
NECK = ((0.0, -0.085, -1.40), (0.0, -0.02, -0.75))     # along the neck's cone (figure.skin)
HEAD_TOP = (0.0, -0.02, 0.50)


def joints():
    """World positions (head units) of the joints, +X side (the left)."""
    zh, zc, za, zs = BD.Z_HEM, BD.Z_CROTCH, BD.Z_ANKLE, BD.Z_SOLE
    sh, _ = BD.arm_points()
    wr = tuple(float(x) for x in BD.hand_wrist())
    hip = (BD.LEG_X, -0.04, zc + 0.06)
    ankle = (BD.LEG_X + 0.005, -0.05, za + 0.02)
    return {
        'pelvis': (0.0, -0.06, zc + 0.10), 'waist': (0.0, -0.07, zh + 0.35), 'ribs': (0.0, -0.08, -1.85),
        'neck0': NECK[0], 'neck1': NECK[1],
        'clav0': (0.14, -0.08, -1.36), 'shoulder': sh, 'elbow': _lerp(sh, wr, ELBOW_T), 'wrist': wr,
        'hand_end': (wr[0], wr[1], wr[2] - 0.42),
        'hip': hip, 'knee': _lerp(hip, ankle, 0.5), 'ankle': ankle, 'toe': (BD.LEG_X + 0.04, -0.48, zs + 0.06),
        'ball': shoe_point(BALL_Y, zs + 0.008), 'toe_tip': shoe_point(TOE_TIP_Y, zs + 0.008),
    }


# The shoe bends at the ball (the toe break), like a real one: about two
# thirds of the way from the heel to the toe (the shoe runs y 0.13 -> -0.61
# in its own turned frame, body.SHOE), the toe bone turning about the sole's
# underside there, so the sole bends round its tread and the upper creases.
BALL_Y, TOE_TIP_Y = -0.373, -0.60


def shoe_point(y, z):
    """A point on the shoe's middle line (its own turned frame) in the body's (+X side)."""
    s = BD.SHOE
    x0 = BD.LEG_X + 0.03
    pv = np.array([x0, -0.10, 0.0], F)
    q = np.array([[x0, y, z]], F)
    return tuple(float(c) for c in ((q - pv) @ S.rot_z(s['turn']).T + pv)[0])


def _mx(p, s):
    return (p[0] * s, p[1], p[2])


def bone_list():
    j = joints()
    up = (0.0, -1.0, 0.0)
    b = [('root', (0.0, -0.10, BD.Z_SOLE), (0.0, 0.30, BD.Z_SOLE), None),
         ('hips', j['pelvis'], j['waist'], 'root'),
         ('spine', j['waist'], j['ribs'], 'hips'),
         ('chest', j['ribs'], j['neck0'], 'spine'),
         ('neck', j['neck0'], j['neck1'], 'chest'),
         ('head', j['neck1'], HEAD_TOP, 'neck')]
    for sd, s in (('L', 1.0), ('R', -1.0)):
        b += [(f'clavicle.{sd}', _mx(j['clav0'], s), _mx(j['shoulder'], s), 'chest'),
              (f'upper_arm.{sd}', _mx(j['shoulder'], s), _mx(j['elbow'], s), f'clavicle.{sd}'),
              (f'forearm.{sd}', _mx(j['elbow'], s), _mx(j['wrist'], s), f'upper_arm.{sd}'),
              (f'hand.{sd}', _mx(j['wrist'], s), _mx(j['hand_end'], s), f'forearm.{sd}'),
              (f'thigh.{sd}', _mx(j['hip'], s), _mx(j['knee'], s), 'hips'),
              (f'shin.{sd}', _mx(j['knee'], s), _mx(j['ankle'], s), f'thigh.{sd}'),
              (f'foot.{sd}', _mx(j['ankle'], s), _mx(j['toe'], s), f'shin.{sd}'),
              (f'toe.{sd}', _mx(j['ball'], s), _mx(j['toe_tip'], s), f'foot.{sd}')]
    return b, up


def build_rig(link):
    """The armature object (rest pose = the modelled pose)."""
    ad = bpy.data.armatures.new('rig')
    rig = link(bpy.data.objects.new('rig', ad))
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    bones, fwd = bone_list()
    for n, h, t, p in bones:
        eb = ad.edit_bones.new(n)
        eb.head = Vector(h)
        eb.tail = Vector(t)
        d = (eb.tail - eb.head).normalized()
        # Local Z forward on every bone that runs up or down; the root and
        # the feet (horizontal) keep Z up.
        eb.align_roll(Vector(fwd) if abs(d.z) > 0.5 else Vector((0.0, 0.0, 1.0)))
        eb.use_deform = n != 'root'
        if p:
            eb.parent = ad.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones:
        pb.rotation_mode = 'XYZ'
    rig.data.display_type = 'STICK'
    return rig


# ----------------------------------------------------------------- weights
def _side(v):
    return np.where(v[:, 0] >= 0, 'L', 'R')


def _add(w, name, arr):
    w[name] = w.get(name, np.zeros(len(arr), F)) + arr.astype(F)


def _sided(w, base, arr, v):
    left = v[:, 0] >= 0
    _add(w, f'{base}.L', np.where(left, arr, 0.0))
    _add(w, f'{base}.R', np.where(left, 0.0, arr))


def weights_skin(v):
    """Head and neck by which field a point lies on (the head's masses or the
    neck's cone), the neck's foot (inside the collar) onto the chest."""
    m = S.mirror_x(v)
    dh = FG._masses(v, m)
    nq = v * np.array([0.84, 1.0, 1.0], F)
    dn = S.round_cone(nq, (0, 0.0, -0.55), (0, -0.10, -1.55), 0.28, 0.30)
    head = np.maximum(_ss(-0.05, 0.05, dn - dh), _ss(-0.70, -0.50, v[:, 2]))
    low = _ss(-1.18, -1.40, v[:, 2])
    w = {}
    _add(w, 'head', head)
    _add(w, 'neck', (1.0 - head) * (1.0 - low))
    _add(w, 'chest', (1.0 - head) * low)
    return w


def _torso_bands(v, share, w):
    z = v[:, 2]
    hips = _ss(BD.Z_HEM + 0.45, BD.Z_HEM + 0.10, z)
    chest = _ss(-2.10, -1.70, z)
    spine = np.clip(1.0 - hips - chest, 0.0, 1.0)
    _add(w, 'hips', share * hips)
    _add(w, 'spine', share * spine)
    _add(w, 'chest', share * chest)


def weights_sweater(v):
    m = S.mirror_x(v)
    dt = BD._torso(v)
    da = BD._arm(m)
    arm = _ss(-0.05, 0.05, dt - da)
    j = joints()
    a0, wr = np.array(j['shoulder'], F), np.array(j['wrist'], F)
    ax = wr - a0
    t = ((m - a0) @ ax) / F(ax @ ax)
    fore = _ss(ELBOW_T - 0.10, ELBOW_T + 0.10, t)
    clav = (1.0 - _ss(-0.05, 0.18, t)) * 0.45
    upper = np.clip(1.0 - fore - clav, 0.0, 1.0)
    w = {}
    _sided(w, 'forearm', arm * fore, v)
    _sided(w, 'upper_arm', arm * upper, v)
    _sided(w, 'clavicle', arm * clav, v)
    _torso_bands(v, 1.0 - arm, w)
    return w


# The turtleneck goes with the neck (1.0) instead of sitting rigid on the chest
# (0.0). The neck has about 0.03 of room in the collar, so on a rigid collar any
# bend past 5 degrees pushed it out through the knit. Knit stretches: the rim
# takes the neck's whole turn, easing to none where the collar is sewn on. Off
# by default, because the clips rendered before the About act were made without.
COLLAR_FOLLOW = 0.0


def collar_share(v):
    """How much of the neck's turn each point of the sweater takes."""
    c = BD.COLLAR
    s = np.sqrt((v[:, 0] / F(c['a'])) ** 2 + ((v[:, 1] - F(BD.NECK_Y)) / F(c['b'])) ** 2)
    return _ss(-1.36, -1.10, v[:, 2]) * _ss(1.55, 1.08, s) * F(COLLAR_FOLLOW)


def weights_torso(v):
    """The sweater's torso alone (anim: the sleeves are their own part)."""
    w = {}
    up = collar_share(v)
    _torso_bands(v, 1.0 - up, w)
    if COLLAR_FOLLOW:
        _add(w, 'neck', up)
    return w


def weights_sleeves(v):
    """A sleeve on the upper arm and forearm by how far down it a point is;
    none on the clavicle, so the shoulder ball turns in place."""
    m = S.mirror_x(v)
    j = joints()
    a0, wr = np.array(j['shoulder'], F), np.array(j['wrist'], F)
    ax = wr - a0
    t = ((m - a0) @ ax) / F(ax @ ax)
    fore = _ss(ELBOW_T - 0.12, ELBOW_T + 0.12, t)
    w = {}
    _sided(w, 'forearm', fore, v)
    _sided(w, 'upper_arm', 1.0 - fore, v)
    return w


def weights_hand(v):
    """A hand (either pose) on its hand bone, the top inside the cuff easing
    onto the forearm."""
    wz = float(BD.hand_wrist()[2])
    fore = _ss(wz - 0.03, wz + 0.07, v[:, 2])
    w = {}
    _sided(w, 'hand', 1.0 - fore, v)
    _sided(w, 'forearm', fore, v)
    return w


def weights_trousers(v):
    m = S.mirror_x(v)
    hips_d = BD._supercyl(v, (0.0, -0.04), BD.HIPS[0], BD.HIPS[1], BD.Z_CROTCH + 0.06, BD.Z_HEM + 0.30, n=2.2, r=0.12)
    top = (BD.LEG_X, -0.04, BD.Z_CROTCH + 0.06)
    hem = (BD.LEG_X + 0.005, -0.05, BD.Z_ANKLE + 0.05)
    leg_d = S.round_cone(m, top, hem, BD.LEG_R[0], BD.LEG_R[1])
    leg = _ss(-0.06, 0.06, hips_d - leg_d)
    kz = 0.5 * (top[2] + hem[2])
    shin = _ss(kz + 0.12, kz - 0.12, v[:, 2])
    # The hem rests on the shoe: half of it rides the foot, so when the ankle
    # bends it tips with the shoe's collar instead of cutting into it.
    foot = 0.5 * _ss(BD.Z_ANKLE + 0.13, BD.Z_ANKLE + 0.02, v[:, 2])
    w = {}
    _sided(w, 'foot', leg * shin * foot, v)
    _sided(w, 'shin', leg * shin * (1.0 - foot), v)
    _sided(w, 'thigh', leg * (1.0 - shin), v)
    _add(w, 'hips', 1.0 - leg)
    return w


def shoe_frame(v):
    """Points in the shoe's own turned frame (body.shoes), mirrored to +X."""
    m = S.mirror_x(v)
    x0 = BD.LEG_X + 0.03
    pv = np.array([x0, -0.10, 0.0], F)
    return ((m - pv) @ S.rot_z(BD.SHOE['turn']) + pv).astype(F)


def weights_shoes(v):
    """The heel counter rigid on the foot; the forefoot on the toe bone past an
    oblique break line (the little-toe side further back, as the foot's own
    joints lie), blended over ~0.11 so the sole bends round, not hinges; the
    collar gives with the shin a little (the tongue more than the back)."""
    q = shoe_frame(v)
    x0 = BD.LEG_X + 0.03
    u = q[:, 1] - 0.12 * (q[:, 0] - x0)
    toe = _ss(BALL_Y + 0.045, BALL_Y - 0.065, u)
    front = _ss(BD.SHOE['heel_y'] + 0.02, BD.SHOE['heel_y'] - 0.10, q[:, 1])
    collar = _ss(BD.Z_ANKLE - 0.11, BD.Z_ANKLE + 0.02, v[:, 2]) * (0.22 + 0.33 * front)
    w = {}
    _sided(w, 'toe', toe * (1.0 - collar), v)
    _sided(w, 'shin', collar, v)
    _sided(w, 'foot', (1.0 - toe) * (1.0 - collar), v)
    return w


WEIGHTS = {'skin': weights_skin, 'sweater': weights_sweater, 'trousers': weights_trousers, 'shoes': weights_shoes,
           'sweater_body': weights_torso, 'sleeves': weights_sleeves}


def bind(ob, w, rig, preserve_volume=False):
    """Vertex groups from {bone: weights} (normalised; set in 1% steps, one
    call per distinct value: per-vertex calls on 400k vertices are slow) and
    the armature modifier."""
    tot = sum(w.values())
    tot = np.where(tot > 1e-6, tot, 1.0)
    for name, arr in w.items():
        a = np.round(arr / tot * 100.0).astype(np.int32)
        idx = np.nonzero(a > 0)[0]
        if not len(idx):
            continue
        vg = ob.vertex_groups.new(name=name)
        vals = a[idx]
        for u in np.unique(vals):
            vg.add(idx[vals == u].tolist(), float(u) / 100.0, 'REPLACE')
    md = ob.modifiers.new('rig', 'ARMATURE')
    md.object = rig
    md.use_deform_preserve_volume = preserve_volume
    return md


def parent_bone(ob, rig, bone):
    """Ride rigidly on a bone, staying where it is now."""
    mw = ob.matrix_world.copy()
    ob.parent = rig
    ob.parent_type = 'BONE'
    ob.parent_bone = bone
    bpy.context.view_layer.update()
    ob.matrix_world = mw


def pivot(name, at, rig, bone, link):
    """An empty at `at` riding on `bone`: what to hang an eye on. Turn it with
    its delta rotation (axes: the world's at rest, carried by the head)."""
    e = link(bpy.data.objects.new(name, None))
    e.empty_display_size = 0.05
    e.matrix_world = Matrix.Translation(Vector(at))
    parent_bone(e, rig, bone)
    return e


def hang(ob, parent):
    mw = ob.matrix_world.copy()
    ob.parent = parent
    bpy.context.view_layer.update()
    ob.matrix_world = mw


def recentre(ob, c):
    """Move a mesh's origin to c without moving its surface (the cornea is
    meshed in head space with its origin at 0; it has to turn about the eye)."""
    ob.data.transform(Matrix.Translation(-Vector(c)))
    ob.matrix_world = Matrix.Translation(Vector(c))


# ------------------------------------------------------------------- blink
BLINK = dict(meet=0.30,            # the lids meet this far up from the lower lid's line
             up=(4.0, 48.0),       # the upper lid moves whole up to 4 deg above its edge, easing out over 48 more
             lo=(4.0, 30.0),
             r=(0.030, 0.085))     # radial fade beyond R_MID: the lid shell moves, the brow and cheek don't


def blink_rotation(p, per=None):
    """Per point (world, head units): the closed lid's rotation, as axis (N,3),
    angle (N,) radians and centre (N,3). `per` (optional, N indices into p):
    take each point's rotation from that point (each lash from its root)."""
    p = np.asarray(p, F)
    src = p if per is None else p[per]
    side = np.where(src[:, 0] >= 0, F(1.0), F(-1.0))
    m = S.mirror_x(src)
    q = (m - FG.EYE_C).astype(F)
    phi, theta = FG._eye_angles(q)
    r = S.length(q)
    o = FG.EYE_OPEN
    tu = FG._lid_curve(phi, o['top'], o['top_at'], o)
    tl = FG._lid_curve(phi, o['bot'], o['bot_at'], o, o.get('fullness_bot'))
    meet = tl + F(BLINK['meet']) * (tu - tl)
    upper = theta >= 0.5 * (tu + tl)
    fu = 1.0 - _ss(tu + BLINK['up'][0], tu + BLINK['up'][0] + BLINK['up'][1], theta)
    fl = _ss(tl - BLINK['lo'][0] - BLINK['lo'][1], tl - BLINK['lo'][0], theta)
    dth = np.where(upper, -(tu - meet) * fu, (meet - tl) * fl)                    # degrees, + up
    fwd = np.degrees(np.arccos(np.clip(-q[:, 1] / np.maximum(r, 1e-6), -1, 1)))
    mask = (1.0 - _ss(FG.R_MID + BLINK['r'][0], FG.R_MID + BLINK['r'][1], r)) * (1.0 - _ss(95.0, 110.0, fwd))
    dth = (dth * mask).astype(F)
    # About u = (cos phi, sin phi, 0) a positive angle lowers theta (mirrored
    # frame); mirrored back, the axis flips its x and the angle its sign.
    ph = np.radians(phi)
    u = np.stack([np.cos(ph), np.sin(ph), np.zeros_like(ph)], -1).astype(F)
    ang = -np.radians(dth).astype(F)
    u[:, 0] *= side
    ang = ang * side
    c = np.stack([FG.EYE_C[0] * side, np.full_like(side, FG.EYE_C[1]), np.full_like(side, FG.EYE_C[2])], -1).astype(F)
    return u, ang.astype(F), c


def blink_group():
    ng = bpy.data.node_groups.get('blink')
    if ng:
        return ng
    ng = bpy.data.node_groups.new('blink', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Factor', in_out='INPUT', socket_type='NodeSocketFloat')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')

    def named(nm, dt):
        n = N.new('GeometryNodeInputNamedAttribute')
        n.data_type = dt
        n.inputs['Name'].default_value = nm
        return n.outputs['Attribute']

    pos = N.new('GeometryNodeInputPosition')
    mul = N.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    L.new(named('blink_angle', 'FLOAT'), mul.inputs[0])
    L.new(gi.outputs[1], mul.inputs[1])
    rot = N.new('ShaderNodeVectorRotate')
    rot.rotation_type = 'AXIS_ANGLE'
    L.new(pos.outputs['Position'], rot.inputs['Vector'])
    L.new(named('blink_center', 'FLOAT_VECTOR'), rot.inputs['Center'])
    L.new(named('blink_axis', 'FLOAT_VECTOR'), rot.inputs['Axis'])
    L.new(mul.outputs[0], rot.inputs['Angle'])
    sp = N.new('GeometryNodeSetPosition')
    L.new(gi.outputs[0], sp.inputs['Geometry'])
    L.new(rot.outputs['Vector'], sp.inputs['Position'])
    L.new(sp.outputs['Geometry'], go.inputs[0])
    return ng


def add_blink(ob, axis, ang, ctr):
    """Store the blink attributes on a mesh or curves object and add the
    modifier; returns (modifier, data path of its Factor)."""
    data = ob.data
    for nm, arr, kind in (('blink_axis', axis, 'FLOAT_VECTOR'), ('blink_center', ctr, 'FLOAT_VECTOR'), ('blink_angle', ang, 'FLOAT')):
        at = data.attributes.get(nm) or data.attributes.new(nm, kind, 'POINT')
        if kind == 'FLOAT':
            at.data.foreach_set('value', np.ascontiguousarray(arr, F))
        else:
            at.data.foreach_set('vector', np.ascontiguousarray(arr, F).ravel())
    md = ob.modifiers.new('blink', 'NODES')
    md.node_group = blink_group()
    ident = md.node_group.interface.items_tree['Factor'].identifier
    # Blender 5.2 keeps a node modifier's inputs at properties.inputs.<id>
    # .value (no longer ID properties on the modifier): that path is keyable.
    getattr(md.properties.inputs, ident).value = 0.0
    return md, f'modifiers["blink"].properties.inputs.{ident}.value'


FACE_IN = ('Blink', 'SquintL', 'SquintR')


def face_group():
    """Geometry Nodes for the face (face.py), run before the armature, in
    rest space: each translation channel adds its stored field (fx_<name>)
    times its weight; then the lids turn about the eyeball by the blink and
    the squint (blink_angle, sq_angle_L/R about blink_axis through
    blink_center). The squint gives way as the blink closes, so a squinting
    lower lid doesn't overrun the closing upper one."""
    import face as FC
    ng = bpy.data.node_groups.get('face')
    if ng:
        return ng
    ng = bpy.data.node_groups.new('face', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    for nm in FACE_IN + FC.TRANS:
        ng.interface.new_socket(nm, in_out='INPUT', socket_type='NodeSocketFloat')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')

    def named(nm, dt):
        n = N.new('GeometryNodeInputNamedAttribute')
        n.data_type = dt
        n.inputs['Name'].default_value = nm
        return n.outputs['Attribute']

    def math(op, a, b):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]

    acc = N.new('GeometryNodeInputPosition').outputs['Position']
    for k in FC.TRANS:
        sc = N.new('ShaderNodeVectorMath')
        sc.operation = 'SCALE'
        L.new(named('fx_' + k, 'FLOAT_VECTOR'), sc.inputs[0])
        L.new(gi.outputs[k], sc.inputs['Scale'])
        ad = N.new('ShaderNodeVectorMath')
        ad.operation = 'ADD'
        L.new(acc, ad.inputs[0])
        L.new(sc.outputs['Vector'], ad.inputs[1])
        acc = ad.outputs['Vector']
    blink = gi.outputs['Blink']
    sq = math('ADD', math('MULTIPLY', named('sq_angle_L', 'FLOAT'), gi.outputs['SquintL']),
              math('MULTIPLY', named('sq_angle_R', 'FLOAT'), gi.outputs['SquintR']))
    ang = math('ADD', math('MULTIPLY', named('blink_angle', 'FLOAT'), blink),
               math('MULTIPLY', sq, math('SUBTRACT', 1.0, blink)))
    rot = N.new('ShaderNodeVectorRotate')
    rot.rotation_type = 'AXIS_ANGLE'
    L.new(acc, rot.inputs['Vector'])
    L.new(named('blink_center', 'FLOAT_VECTOR'), rot.inputs['Center'])
    L.new(named('blink_axis', 'FLOAT_VECTOR'), rot.inputs['Axis'])
    L.new(ang, rot.inputs['Angle'])
    sp = N.new('GeometryNodeSetPosition')
    L.new(gi.outputs[0], sp.inputs['Geometry'])
    L.new(rot.outputs['Vector'], sp.inputs['Position'])
    L.new(sp.outputs['Geometry'], go.inputs[0])
    return ng


def add_face(ob, fx, lids=None):
    """Store a part's face fields (dict name -> (N,3), face.fields) and lid
    rotation (axis, angle, centre, squint L, squint R; none: the lids don't
    reach it) on its points, and add the face modifier. Returns
    {input name: keyable data path}."""
    data = ob.data
    n = len(data.points) if ob.type == 'CURVES' else len(data.vertices)

    def put(nm, arr, kind):
        at = data.attributes.get(nm) or data.attributes.new(nm, kind, 'POINT')
        arr = np.ascontiguousarray(arr, F)
        if kind == 'FLOAT':
            at.data.foreach_set('value', arr)
        else:
            at.data.foreach_set('vector', arr.ravel())

    for k, d in fx.items():
        put('fx_' + k, d, 'FLOAT_VECTOR')
    if lids is None:
        # A real axis with no angle: Vector Rotate with a zero axis is not
        # guaranteed to leave the point alone.
        lids = (np.tile(np.array([1.0, 0.0, 0.0], F), (n, 1)), np.zeros(n, F), np.zeros((n, 3), F), np.zeros(n, F), np.zeros(n, F))
    for nm, arr, kind in zip(('blink_axis', 'blink_angle', 'blink_center', 'sq_angle_L', 'sq_angle_R'), lids,
                             ('FLOAT_VECTOR', 'FLOAT', 'FLOAT_VECTOR', 'FLOAT', 'FLOAT')):
        put(nm, arr, kind)
    md = ob.modifiers.new('face', 'NODES')
    md.node_group = face_group()
    paths = {}
    for item in md.node_group.interface.items_tree:
        if item.item_type == 'SOCKET' and item.in_out == 'INPUT' and item.socket_type == 'NodeSocketFloat':
            getattr(md.properties.inputs, item.identifier).value = 0.0
            paths[item.name] = f'modifiers["face"].properties.inputs.{item.identifier}.value'
    return paths


def set_key(ob, path, value, frame):
    """Set a keyable property by data path and key it."""
    holder, prop = path.rsplit('.', 1)
    setattr(ob.path_resolve(holder), prop, value)
    ob.keyframe_insert(data_path=path, frame=frame)
