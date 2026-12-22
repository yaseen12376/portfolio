"""
Cloth that reacts to the pose: folds where a joint bends, and parts that
press on each other instead of passing through (rig.py binds them; this
adds two kinds of Geometry Nodes modifier round the armature).

Folds (before the armature, in rest space, like face.py's channels): each
part stores a few scalar fields, how far each point moves along its normal
when a fold is fully on (ridges out, valleys in), and the clip keys one
weight per fold from the joint angles (weights()). Fields, not simulation:
a chunky knit and a heavy twill make few, big, repeatable folds, and they
must be the same every time a frame is rendered.

  belly        soft horizontal rolls across the sweater's front (trunk bent, deep squat)
  knee_L/R     creases fanning behind the knee
  hip_L/R      diagonal creases where the thigh meets the hip, at the front
  elbow_L/R    the sleeve bunching in the crook of the elbow
  toe_L/R      the shoe's toe break: creases across the vamp where it flexes

Contact (after the armature, in the posed space): a part is pushed out of
another one, along the other's surface normal, by how far it has gone in
deeper than it was at rest (push_rest: its signed distance to the other in
the modelled pose, so the hem tucked into the shoe's collar by design stays
tucked), then blurred over the surface so it reads as fabric riding over
something rather than a flat cut. The trousers ride over the shoes; the
sweater over the trousers (the thighs pressing into the belly in a squat);
the shoes squash against each other where the ankles cross, each giving half.
"""

from __future__ import annotations

import numpy as np

import body as BD

F = np.float32
CHANNELS = ('belly', 'knee_L', 'knee_R', 'hip_L', 'hip_R', 'elbow_L', 'elbow_R', 'toe_L', 'toe_R')


def _ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _limb(v, a, b, at, sx):
    """Point coordinates about a joint `at` on the limb a->b (a mirrored to
    the side sx = +1 / -1): along the limb, and the unit radial direction
    with its forward (-Y) and outward (+X on the left) components."""
    a, b, at = (np.array([p[0] * sx, p[1], p[2]], float) for p in (a, b, at))
    u = _unit(b - a)
    d = v - at
    along = d @ u
    rad = d - np.outer(along, u)
    rn = np.linalg.norm(rad, axis=1) + 1e-9
    rh = rad / rn[:, None]
    fwd = _unit(np.array([0.0, -1.0, 0.0]) - (np.array([0.0, -1.0, 0.0]) @ u) * u)
    out = _unit(np.cross(u, fwd)) * (1.0 if (np.cross(u, fwd)[0] * sx) > 0 else -1.0)
    return along, rh @ fwd, rh @ out


def _side(v, sx):
    return (v[:, 0] * sx > 0).astype(float)


def fields(part, v, J):
    """{channel: (N,) float32} displacement along the normal for a part's
    rest vertices v; J the rest joints (rig.joints())."""
    v = np.asarray(v, float)
    out = {}
    if part == 'trousers':
        for s, sx in (('L', 1.0), ('R', -1.0)):
            on = _side(v, sx)
            # behind the knee: three creases fanning out from the hollow (a
            # shallow V opening down the calf), the fabric gathered there
            al, fw, ou = _limb(v, J['hip'], J['ankle'], J['knee'], sx)
            back = _ss(0.05, 0.65, -fw)
            win = np.exp(-(al / 0.16) ** 2)
            ph = al + 0.06 * np.abs(ou)
            out[f'knee_{s}'] = (on * back * win * (0.015 * np.cos(2 * np.pi * ph / 0.075) + 0.007)).astype(F)
            # the hip crease: diagonal folds over the front of the thigh's top,
            # running from the crotch up and out toward the hip
            al, fw, ou = _limb(v, J['hip'], J['knee'], J['hip'], sx)
            front = _ss(0.10, 0.70, fw)
            win = np.exp(-((al - 0.17) / 0.11) ** 2)
            ph = al + 0.09 * ou
            out[f'hip_{s}'] = (on * front * win * (0.013 * np.cos(2 * np.pi * ph / 0.085) + 0.004)).astype(F)
    elif part == 'sweater_body':
        # soft rolls across the front between the hem and the ribs, curving
        # up to the sides; the knit's big gauge makes them few and round
        cy = -0.06
        rad = np.stack([v[:, 0], v[:, 1] - cy], 1)
        rh = rad / (np.linalg.norm(rad, axis=1, keepdims=True) + 1e-9)
        front = _ss(0.15, 0.75, -rh[:, 1])
        z0 = BD.Z_HEM + 0.10
        band = _ss(BD.Z_HEM + 0.02, BD.Z_HEM + 0.12, v[:, 2]) * _ss(z0 + 0.55, z0 + 0.30, v[:, 2])
        ph = (v[:, 2] - z0) - 0.35 * v[:, 0] ** 2
        out['belly'] = (front * band * (0.022 * np.cos(2 * np.pi * ph / 0.15) + 0.010)).astype(F)
    elif part == 'sleeves':
        for s, sx in (('L', 1.0), ('R', -1.0)):
            on = _side(v, sx)
            # the crook: bunched knit, creases fanning from the inside of the
            # elbow (the forearm swings forward, so the crook faces forward)
            al, fw, ou = _limb(v, J['shoulder'], J['wrist'], J['elbow'], sx)
            crook = _ss(-0.05, 0.60, fw - 0.25 * ou)
            win = np.exp(-(al / 0.15) ** 2)
            ph = al + 0.10 * np.abs(ou)
            out[f'elbow_{s}'] = (on * crook * win * (0.020 * np.cos(2 * np.pi * ph / 0.085) + 0.012)).astype(F)
    elif part == 'shoes':
        import sdf as S
        sh = BD.SHOE
        x0 = BD.LEG_X + 0.03
        pv = np.array([x0, -0.10, 0.0])
        for s, sx in (('L', 1.0), ('R', -1.0)):
            on = _side(v, sx)
            m = v.copy()
            m[:, 0] = np.abs(m[:, 0])
            q = (m - pv) @ np.asarray(S.rot_z(sh['turn']), float) + pv
            # across the vamp along the break line (rig.weights_shoes), not
            # on the sole or the collar: one deep crease with a ridge either
            # side, wandering a little across the shoe like a worn one
            ub = q[:, 1] - 0.12 * (q[:, 0] - x0) - (-0.373 + 0.010) + 0.010 * np.sin(q[:, 0] * 23.0)
            top = _ss(BD.Z_SOLE + sh['sole'] + 0.06, BD.Z_SOLE + sh['sole'] + 0.15, q[:, 2])
            prof = -np.exp(-(ub / 0.016) ** 2) + 0.55 * np.exp(-((ub - 0.042) / 0.017) ** 2) \
                - 0.45 * np.exp(-((ub - 0.075) / 0.014) ** 2) + 0.4 * np.exp(-((ub + 0.040) / 0.018) ** 2)
            out[f'toe_{s}'] = (on * top * 0.013 * prof).astype(F)
    return out


def weights(pose):
    """{channel: 0..1} from a clip state's pose (bone -> XYZ Euler degrees,
    rig.py's axes: a down bone's +X swings forward, so a bent knee is -X on
    the shin, a raised thigh or bent elbow +X; the toe's +X lifts it)."""
    g = lambda b, i=0: float(pose.get(b, (0.0, 0.0, 0.0))[i])
    w = {}
    trunk = g('spine') + g('chest')
    squat = 0.5 * (g('thigh.L') + g('thigh.R')) - g('hips')
    w['belly'] = float(max(_ss(15.0, 60.0, trunk), _ss(60.0, 105.0, squat)))
    for s in 'LR':
        w[f'knee_{s}'] = float(_ss(25.0, 115.0, -g(f'shin.{s}')))
        w[f'hip_{s}'] = float(_ss(30.0, 110.0, g(f'thigh.{s}') - g('hips')))
        w[f'elbow_{s}'] = float(_ss(35.0, 125.0, g(f'forearm.{s}')))
        w[f'toe_{s}'] = float(_ss(6.0, 40.0, g(f'toe.{s}')))
    return w


def push_rest(part, v):
    """The rest signed distance of a part's points to what it rides over
    (None: nothing)."""
    if part == 'trousers':
        return BD.shoes(np.asarray(v, F))
    if part == 'sweater_body':
        return BD.trousers(np.asarray(v, F))
    return None


# ------------------------------------------------------------ Geometry Nodes
def _put(ob, nm, arr, kind='FLOAT'):
    data = ob.data
    at = data.attributes.get(nm) or data.attributes.new(nm, kind, 'POINT')
    arr = np.ascontiguousarray(arr, F if kind == 'FLOAT' else np.int32)
    at.data.foreach_set('value', arr)


def fold_group():
    import bpy
    ng = bpy.data.node_groups.get('folds')
    if ng:
        return ng
    ng = bpy.data.node_groups.new('folds', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    for nm in CHANNELS:
        ng.interface.new_socket(nm, in_out='INPUT', socket_type='NodeSocketFloat')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    acc = None
    for k in CHANNELS:
        na = N.new('GeometryNodeInputNamedAttribute')
        na.data_type = 'FLOAT'
        na.inputs['Name'].default_value = 'fold_' + k
        mu = N.new('ShaderNodeMath')
        mu.operation = 'MULTIPLY'
        L.new(na.outputs['Attribute'], mu.inputs[0])
        L.new(gi.outputs[k], mu.inputs[1])
        if acc is None:
            acc = mu.outputs[0]
        else:
            ad = N.new('ShaderNodeMath')
            ad.operation = 'ADD'
            L.new(acc, ad.inputs[0])
            L.new(mu.outputs[0], ad.inputs[1])
            acc = ad.outputs[0]
    sc = N.new('ShaderNodeVectorMath')
    sc.operation = 'SCALE'
    L.new(N.new('GeometryNodeInputNormal').outputs['Normal'], sc.inputs[0])
    L.new(acc, sc.inputs['Scale'])
    sp = N.new('GeometryNodeSetPosition')
    L.new(gi.outputs[0], sp.inputs['Geometry'])
    L.new(sc.outputs['Vector'], sp.inputs['Offset'])
    L.new(sp.outputs['Geometry'], go.inputs[0])
    return ng


def add_folds(ob, part, v, J):
    """Store the part's fold fields and add the folds modifier (call before
    the armature is bound, so it runs first). {channel: keyable path}."""
    fx = fields(part, v, J)
    if not fx:
        return {}
    for k, arr in fx.items():
        _put(ob, 'fold_' + k, arr)
    md = ob.modifiers.new('folds', 'NODES')
    md.node_group = fold_group()
    paths = {}
    for item in md.node_group.interface.items_tree:
        if item.item_type == 'SOCKET' and item.in_out == 'INPUT' and item.socket_type == 'NodeSocketFloat':
            getattr(md.properties.inputs, item.identifier).value = 0.0
            if item.name in fx:
                paths[item.name] = f'modifiers["folds"].properties.inputs.{item.identifier}.value'
    return paths


def _push_tree(name, self_contact):
    """Push the geometry out of a target's surface (an object, or with
    self_contact the other group of this same geometry: group = the
    'side_id' point attribute) wherever it is deeper in than push_rest."""
    import bpy
    ng = bpy.data.node_groups.get(name)
    if ng:
        return ng
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    if not self_contact:
        ng.interface.new_socket('Target', in_out='INPUT', socket_type='NodeSocketObject')
    ng.interface.new_socket('Margin', in_out='INPUT', socket_type='NodeSocketFloat')
    ng.interface.new_socket('Share', in_out='INPUT', socket_type='NodeSocketFloat')
    ng.interface.new_socket('Blur', in_out='INPUT', socket_type='NodeSocketInt')
    ng.interface.new_socket('Tol', in_out='INPUT', socket_type='NodeSocketFloat')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')

    def math(op, a, b=None, vec=False):
        n = N.new('ShaderNodeVectorMath' if vec else 'ShaderNodeMath')
        n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n

    def named(nm, dt='FLOAT'):
        n = N.new('GeometryNodeInputNamedAttribute')
        n.data_type = dt
        n.inputs['Name'].default_value = nm
        return n.outputs['Attribute']

    pos = N.new('GeometryNodeInputPosition').outputs['Position']
    if self_contact:
        tgt = gi.outputs['Geometry']
        gid = named('side_id', 'INT')
        other = math('SUBTRACT', 1.0, gid).outputs[0]
    else:
        oi = N.new('GeometryNodeObjectInfo')
        oi.transform_space = 'RELATIVE'
        L.new(gi.outputs['Target'], oi.inputs['Object'])
        tgt = oi.outputs['Geometry']
    px = N.new('GeometryNodeProximity')
    px.target_element = 'FACES'
    L.new(tgt, px.inputs[0])
    L.new(pos, px.inputs['Sample Position'])
    sn = N.new('GeometryNodeSampleNearestSurface')
    sn.data_type = 'FLOAT_VECTOR'
    L.new(tgt, sn.inputs['Mesh'])
    L.new(N.new('GeometryNodeInputNormal').outputs['Normal'], sn.inputs['Value'])
    L.new(pos, sn.inputs['Sample Position'])
    if self_contact:
        for n in (px, sn):
            L.new(gid, n.inputs['Group ID'])
            L.new(other, n.inputs['Sample Group ID'])
    nrm = math('NORMALIZE', sn.outputs['Value'], vec=True).outputs['Vector']
    rel = math('SUBTRACT', pos, px.outputs['Position'], vec=True).outputs['Vector']
    side = math('SIGN', math('DOT_PRODUCT', rel, nrm, vec=True).outputs['Value']).outputs[0]
    dnow = math('MULTIPLY', side, px.outputs['Distance']).outputs[0]
    rest = named('push_rest') if not self_contact else None
    dt = math('MINIMUM', rest, gi.outputs['Margin']).outputs[0] if rest is not None else gi.outputs['Margin']
    # a millimetre or so of drift from the skinning is not a clip: pushing it
    # out mottles a surface that only lies close to the other (the sweater's
    # hem over the waistband)
    dt = math('SUBTRACT', dt, gi.outputs['Tol']).outputs[0]
    need = math('MAXIMUM', math('SUBTRACT', dt, dnow).outputs[0], 0.0).outputs[0]
    need = math('MULTIPLY', need, gi.outputs['Share']).outputs[0]
    need = math('MULTIPLY', need, named('push_w')).outputs[0]
    off = math('SCALE', nrm, vec=True)
    L.new(need, off.inputs['Scale'])
    off = off.outputs['Vector']
    # Fabric, not a cut: the push spreads to the neighbours (blurred), but
    # never less than the point itself needs.
    bl = N.new('GeometryNodeBlurAttribute')
    bl.data_type = 'FLOAT_VECTOR'
    L.new(off, bl.inputs['Value'])
    L.new(gi.outputs['Blur'], bl.inputs['Iterations'])
    la = math('LENGTH', off, vec=True).outputs['Value']
    lb = math('LENGTH', bl.outputs['Value'], vec=True).outputs['Value']
    sw = N.new('GeometryNodeSwitch')
    sw.input_type = 'VECTOR'
    L.new(math('GREATER_THAN', la, lb).outputs[0], sw.inputs['Switch'])
    L.new(bl.outputs['Value'], sw.inputs['False'])
    L.new(off, sw.inputs['True'])
    sp = N.new('GeometryNodeSetPosition')
    L.new(gi.outputs['Geometry'], sp.inputs['Geometry'])
    L.new(sw.outputs['Output'], sp.inputs['Offset'])
    L.new(sp.outputs['Geometry'], go.inputs[0])
    return ng


def _inputs(md, **vals):
    for item in md.node_group.interface.items_tree:
        if item.item_type == 'SOCKET' and item.in_out == 'INPUT' and item.name in vals:
            getattr(md.properties.inputs, item.identifier).value = vals[item.name]


def add_push(ob, part, v, target, margin=0.004, blur=10, mask=None, tol=0.004):
    """Push the part out of `target` (an object) past its rest depth; call
    after the armature is bound."""
    rest = push_rest(part, v)
    _put(ob, 'push_rest', rest)
    if mask is None:
        # Only the cloth that lies outside the target at rest is pushed. A
        # closed shell's inner face (the sweater's lining behind the
        # waistband) starts inside it, and pushing that out drives it
        # through the shell's own outer face: a mottled band.
        mask = np.clip((np.asarray(rest, F) + 0.004) / 0.006, 0.0, 1.0).astype(F)
    _put(ob, 'push_w', mask)
    md = ob.modifiers.new('push', 'NODES')
    md.node_group = _push_tree('push', False)
    _inputs(md, Target=target, Margin=margin, Share=1.0, Blur=blur, Tol=tol)
    # renders only: every frame_set (prop anchors, the render loop) would
    # otherwise run the proximity queries a second time
    md.show_viewport = False
    return md


def add_contact(ob, v, margin=0.003, blur=8):
    """The two shoes (one object) squash against each other, half each."""
    _put(ob, 'side_id', (np.asarray(v)[:, 0] >= 0).astype(np.int32), 'INT')
    _put(ob, 'push_w', np.ones(len(v), F))
    md = ob.modifiers.new('contact', 'NODES')
    md.node_group = _push_tree('contact', True)
    _inputs(md, Margin=margin, Share=0.5, Blur=blur, Tol=0.0)
    md.show_viewport = False
    return md
