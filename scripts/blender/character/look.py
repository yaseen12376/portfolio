"""
Build one candidate in Blender and render it.

  blender -b --factory-startup --python look.py -- <A..F> --out <dir> [--shots portrait,q,side]
      [--light studio|hero] [--res 1000x1250] [--samples 96] [--parts head,hair,body] [--tag name]
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
D = os.path.join(ROOT, 'build', '3d', 'character')
ASSETS = os.path.join(ROOT, 'build', 'assets', 'character')
sys.path.insert(0, HERE)
F = np.float32
from models import LIKE
from toon import T as TOONS, turned


def opts():
    a = sys.argv[sys.argv.index('--') + 1:]
    o = {'id': a[0], 'shots': 'portrait', 'light': 'studio', 'res': '1000x1250', 'samples': '96', 'parts': 'head', 'tag': ''}
    for i in range(1, len(a), 2):
        o[a[i][2:]] = a[i + 1]
    return o


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ nodes
class Nodes:
    """Small helper: n(type, prop=value, Input_Name=value or socket) returns the node's first output."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.nt = self.m.node_tree
        self.nt.nodes.clear()
        self.out = self.nt.nodes.new('ShaderNodeOutputMaterial')

    def node(self, typ, inputs=None, **props):
        nd = self.nt.nodes.new('ShaderNode' + typ)
        for k, v in props.items():
            setattr(nd, k, v)
        for k, v in (inputs or {}).items():
            sk = nd.inputs[k] if isinstance(k, int) else next(s for s in nd.inputs if s.name == k and s.enabled)
            self.put(v, sk)
        return nd

    def put(self, v, sk):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sk)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sk.type == 'RGBA':
            sk.default_value = (*v, 1)
        else:
            sk.default_value = v

    def math(self, op, a, b=0.0, c=0.0):
        return self.node('Math', {0: a, 1: b, 2: c}, operation=op).outputs[0]

    def attr(self, name):
        return self.node('Attribute', attribute_name=name).outputs['Fac']

    def vattr(self, name):
        return self.node('Attribute', attribute_name=name).outputs['Vector']

    def mix(self, f, a, b, blend='MIX'):
        nd = self.nt.nodes.new('ShaderNodeMix')
        nd.data_type, nd.blend_type = 'RGBA', blend
        s = [x for x in nd.inputs if x.enabled]
        self.put(f, s[0]); self.put(a, s[1]); self.put(b, s[2])
        return next(x for x in nd.outputs if x.enabled)

    def ramp(self, x, lo, hi, a=0.0, b=1.0, smooth=True):
        return self.node('MapRange', {'Value': x, 'From Min': lo, 'From Max': hi, 'To Min': a, 'To Max': b},
                         interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR').outputs[0]

    def noise(self, vec, scale, detail=3.0, rough=0.55, dist=0.0):
        return self.node('TexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}).outputs['Fac']

    def surface(self, sh):
        self.nt.links.new(sh, self.out.inputs['Surface'])
        return self.m


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh(name, v, f, mat=None, attrs=None, sub=0, smooth=True):
    """Quads (n,4) or tris (n,3)."""
    me = bpy.data.meshes.new(name)
    v, f = np.asarray(v, F), np.asarray(f, np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32) * f.shape[1])
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.full(len(f), smooth))
    set_attrs(me, attrs or {})
    if mat:
        me.materials.append(mat)
    ob = link(bpy.data.objects.new(name, me))
    if sub:
        m = ob.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = sub
    return ob


def set_attrs(me, attrs):
    for k, x in attrs.items():
        x = np.asarray(x, F)
        if x.ndim == 2:
            at = me.attributes.get(k) or me.attributes.new(k, 'FLOAT_VECTOR', 'POINT')
            at.data.foreach_set('vector', x.ravel())
        else:
            at = me.attributes.get(k) or me.attributes.new(k, 'FLOAT', 'POINT')
            at.data.foreach_set('value', x)


def load_faces(d):
    """The .npz's polygons as quads (a triangle repeats its last corner; n-gons are fanned)."""
    lt, ls, li = d['lt'], d['ls'], d['li']
    if (lt == 4).all():
        return li.reshape(-1, 4)
    out = [li[(ls[lt == 4][:, None] + np.arange(4))]]
    for a, n in zip(ls[lt != 4], lt[lt != 4]):
        p = li[a:a + n]
        for i in range(1, n - 1, 2):
            out.append(np.array([[p[0], p[i], p[i + 1], p[min(i + 2, n - 1)]]]))
    return np.concatenate(out)


def evaluated(ob):
    """World-space vertices and normals after modifiers."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    v = np.empty(len(me.vertices) * 3, F); me.vertices.foreach_get('co', v)
    n = np.empty(len(me.vertices) * 3, F); me.vertices.foreach_get('normal', n)
    return v.reshape(-1, 3), n.reshape(-1, 3)


# ------------------------------------------------------------------- skin
SKIN = {
    # base, flush (blood near the surface), deep (under the eyes, creases), lips
    'A': dict(base=(0.585, 0.345, 0.232), flush=(0.63, 0.190, 0.130), lips=(0.50, 0.165, 0.135), sss=0.0075, pore=1.0, amt=0.40),
    'B': dict(base=(0.555, 0.328, 0.222), flush=(0.60, 0.190, 0.130), lips=(0.46, 0.165, 0.135), sss=0.0065, pore=1.0, amt=0.36),
    'C': dict(base=(0.525, 0.312, 0.214), flush=(0.56, 0.190, 0.130), lips=(0.42, 0.170, 0.140), sss=0.0040, pore=0.72, amt=0.40),
}
SKIN['D'] = dict(SKIN['A'], amt=0.38)
SKIN['E'] = dict(SKIN['C'], base=(0.540, 0.320, 0.218), sss=0.0046, pore=0.72)
SKIN['F'] = dict(SKIN['B'], base=(0.560, 0.332, 0.224))
for _c, _b, _s in (('G', 'A', (0.590, 0.350, 0.238)), ('H', 'A', (0.570, 0.335, 0.225)), ('I', 'B', (0.520, 0.300, 0.198)), ('J', 'B', (0.565, 0.340, 0.234)), ('K', 'B', (0.470, 0.262, 0.168))):
    SKIN[_c] = dict(SKIN[_b], base=_s)
SKIN['J']['thin'] = 0.88      # his skin is thin there, and the white of the eye shone through it
for _c, _s in (('L', (0.560, 0.336, 0.232)), ('M', (0.490, 0.282, 0.188)), ('N', (0.545, 0.322, 0.220))):
    SKIN[_c] = dict(SKIN['C'], base=_s, sss=0.0052, pore=0.92)

for _c, _t in TOONS.items():      # clearer, softer skin with more colour in it
    SKIN[_c] = dict(dict(SKIN['A'], sss=0.0085, pore=0.85, amt=0.46, thin=0.80), **_t['skin'])


def skin_masks(v, mk, k):
    """Colour zones as per-vertex amounts, placed by the face's own feature points. k: size of the face against A's."""
    q = np.abs(v * [1, 0, 0]) + v * [0, 1, 1]

    def at(p, r):
        return np.exp(-0.5 * (np.linalg.norm((q - np.asarray(p)) / (np.asarray(r) * k), axis=1)) ** 2)

    M = {n: np.array(p) for n, p in mk['marks'].items()}
    eye, R = np.array(mk['eye']), mk['R']
    flush = (0.80 * at(M['cheek'] + np.array([0.004, 0, 0.004]) * k, (0.022, 0.03, 0.017)) + 0.85 * at(M['nose'], (0.013, 0.016, 0.012)) + 0.35 * at(M['chin'], (0.018, 0.02, 0.014))
             + 0.55 * at(M['ear'], (0.030, 0.05, 0.05)) + 0.45 * at(M['wing'], (0.008, 0.012, 0.010)))
    d = np.linalg.norm(q - eye, axis=1)
    lid = np.exp(-0.5 * ((d - R * 1.04) / (0.10 * R)) ** 2) * (q[:, 1] < eye[1] - 0.2 * R)
    under = at(eye + np.array([-0.004 * k, -0.9 * R, -1.02 * R]), (0.016, 0.02, 0.007))
    oil = np.clip(at(M['nose'], (0.012, 0.02, 0.016)) + 0.8 * at((M['front'] + M['brow0'] * [0, 1, 1]) / 2, (0.035, 0.04, 0.022)) + 0.6 * at(M['cheek'], (0.016, 0.02, 0.012))
                  + 0.5 * at(M['chin'], (0.012, 0.02, 0.010)), 0, 1)
    thin = np.exp(-0.5 * np.sum(((q - eye - np.array([0.98, -0.25, 0.02]) * R) / (np.array([0.017, 0.030, 0.014]) * k)) ** 4, 1))      # over the eyeball, beyond the outer corner
    return dict(flush=np.clip(flush, 0, 1), lid=lid, under=under, oil=oil, thin=thin)


def mat_skin(p, name='skin'):
    n = Nodes(name)
    co = n.vattr('rest')
    k = p['pore']
    # Colour: base, slow mottling, blood zones, lids, lips, beard shadow and scalp.
    mott = n.noise(co, 38 / k, 4, 0.6)
    fine = n.noise(co, 260 / k, 3, 0.6)
    c = n.mix(n.ramp(mott, 0.32, 0.70, 0.0, 0.32), p['base'], tuple(x * y for x, y in zip(p['base'], (1.06, 0.86, 0.80))))
    c = n.mix(n.ramp(fine, 0.35, 0.75, 0.0, 0.22), c, tuple(x * y for x, y in zip(p['base'], (0.90, 0.78, 0.72))))
    fl = n.math('MULTIPLY', n.attr('flush'), n.math('MULTIPLY_ADD', mott, 0.7, 0.62))
    c = n.mix(n.math('MULTIPLY', fl, p['amt']), c, p['flush'])
    c = n.mix(n.math('MULTIPLY', n.attr('lid'), 0.35), c, (0.46, 0.17, 0.125))
    c = n.mix(n.math('MULTIPLY', n.attr('under'), 0.22), c, (0.36, 0.17, 0.135))
    # A few faint freckles and moles.
    vor = n.node('TexVoronoi', {'Vector': co, 'Scale': 95 / k, 'Randomness': 1.0})
    spot = n.math('MULTIPLY', n.ramp(vor.outputs['Distance'], 0.10, 0.03), n.ramp(n.node('SeparateColor', {'Color': vor.outputs['Color']}).outputs[0], 0.90, 0.99))
    c = n.mix(n.math('MULTIPLY', spot, 0.45), c, (0.24, 0.10, 0.06))
    lips = n.ramp(n.math('ADD', n.attr('lips'), n.math('MULTIPLY', n.math('SUBTRACT', fine, 0.5), 0.25)), 1.08, 0.72)
    line = n.noise(n.node('VectorMath', {0: co, 1: (1.0, 0.25, 0.10)}, operation='MULTIPLY').outputs[0], 620 / k, 3, 0.6)
    c = n.mix(n.math('MULTIPLY', lips, 0.78), c, n.mix(n.ramp(line, 0.35, 0.7, 0, 0.5), p['lips'], tuple(x * 0.68 for x in p['lips'])))
    c = n.mix(n.math('MULTIPLY', n.attr('beard'), 0.55), c, (0.155, 0.105, 0.095))
    c = n.mix(n.math('MULTIPLY', n.attr('scalp'), 0.85), c, (0.055, 0.032, 0.024))
    nail = n.attr('nail')
    c = n.mix(nail, c, (0.60, 0.335, 0.265))
    # Relief: pores as cells (3D, so no seams), finer grain, soft unevenness; lip lines on the lips.
    pv = n.node('TexVoronoi', {'Vector': n.node('VectorMath', {0: co, 1: n.node('VectorMath', {0: n.node('TexNoise', {'Vector': co, 'Scale': 300 / k}).outputs['Color'], 1: (0.0009 * k,) * 3}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0], 'Scale': 1050 / k}, feature='SMOOTH_F1')
    pore = n.ramp(pv.outputs['Distance'], 0.02, 0.42)
    grain = n.noise(co, 1500 / k, 3, 0.65)
    wave = n.noise(co, 120 / k, 3, 0.5)
    h = n.math('ADD', n.math('MULTIPLY', pore, n.math('MULTIPLY_ADD', n.attr('oil'), 0.32, 0.22)), n.math('MULTIPLY', grain, 0.24))
    h = n.math('ADD', h, n.math('MULTIPLY', wave, 1.1))
    lh = n.math('MULTIPLY', line, 1.7)
    hh = n.node('Mix', {0: lips, 2: h, 3: lh}, data_type='FLOAT').outputs[0]
    bump = n.node('Bump', {'Height': hh, 'Strength': 0.70, 'Distance': 0.00036 * k})
    # Shine: oilier on nose, forehead and chin, broken up by the pores; damp lips.
    r = n.math('SUBTRACT', 0.50, n.math('MULTIPLY', n.attr('oil'), 0.13))
    r = n.math('ADD', r, n.math('MULTIPLY', n.math('SUBTRACT', fine, 0.5), 0.16))
    r = n.node('Mix', {0: lips, 2: r, 3: 0.36}, data_type='FLOAT').outputs[0]
    r = n.node('Mix', {0: nail, 2: r, 3: 0.30}, data_type='FLOAT').outputs[0]
    under = n.attr('beard')      # between the hairs of a beard no skin shines
    r = n.node('Mix', {0: under, 2: r, 3: 0.92}, data_type='FLOAT').outputs[0]
    b = n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': r, 'IOR': 1.42, 'Subsurface Weight': 1.0, 'Subsurface Radius': (1.0, 0.36, 0.20),
                                  'Subsurface Scale': n.math('MULTIPLY', p['sss'], n.math('SUBTRACT', 1.0, n.math('MULTIPLY', n.attr('thin'), p['thin']))) if 'thin' in p else p['sss'], 'Subsurface Anisotropy': 0.75, 'Coat Weight': n.math('MULTIPLY', n.math('MULTIPLY_ADD', lips, 0.12, 0.05), n.math('SUBTRACT', 1.0, under)), 'Specular IOR Level': n.math('SUBTRACT', 0.5, n.math('MULTIPLY', under, 0.42)),
                                  'Coat Roughness': 0.28, 'Sheen Weight': 0.06, 'Sheen Roughness': 0.45, 'Normal': bump.outputs[0]},
               subsurface_method='RANDOM_WALK_SKIN')
    return n.surface(b.outputs[0])


# ------------------------------------------------------------------- eyes
def lathe(prof, seg=96):
    """Profile [(radius, depth along the gaze)] turned about the gaze (-y). Returns v, quads, ring index, angle."""
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    v = np.array([[r * np.cos(t), -d, r * np.sin(t)] for r, d in prof for t in a])
    q = np.array([[i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg] for i in range(len(prof) - 1) for j in range(seg)])
    return v, q, np.repeat(np.arange(len(prof)), seg), np.tile(a, len(prof))


def eye_mats(k, hide=False):
    n = Nodes('sclera')
    co = n.node('TexCoord').outputs['Object']
    t = n.attr('t')                                            # 1 at the iris's edge, growing to the back
    w = n.node('TexNoise', {'Vector': co, 'Scale': 60 / k, 'Detail': 4}).outputs['Color']
    vein = n.node('TexVoronoi', {'Vector': n.node('VectorMath', {0: co, 1: n.node('VectorMath', {0: w, 1: (0.010 * k,) * 3}, operation='MULTIPLY').outputs[0]}, operation='ADD').outputs[0], 'Scale': 95 / k}, feature='DISTANCE_TO_EDGE')
    vv = n.math('MULTIPLY', n.ramp(vein.outputs[0], 0.030, 0.0), n.ramp(t, 1.5, 3.0, 0, 0.30))
    c = n.mix(n.ramp(t, 1.4, 3.2, 0.0, 0.40), (0.80, 0.775, 0.75), (0.74, 0.50, 0.42))
    c = n.mix(vv, c, (0.50, 0.09, 0.07))
    c = n.mix(n.ramp(t, 1.16, 1.0, 0, 0.80), c, (0.12, 0.085, 0.075))       # the limbus: soft, not a cut edge
    if hide:      # past what the lids ever show it is the colour of flesh: thin skin lets the white behind it shine through
        c = n.mix(n.ramp(t, 2.45, 2.75), c, (0.30, 0.095, 0.060))
    b = n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': 0.35, 'Subsurface Weight': 0.35, 'Subsurface Radius': (1, 0.5, 0.35), 'Subsurface Scale': 0.0035 * k})
    scl = n.surface(b.outputs[0])

    n = Nodes('iris')
    r, a = n.attr('t'), n.attr('ang')
    circ = n.node('CombineXYZ', {0: n.math('COSINE', a), 1: n.math('SINE', a), 2: 0.0}).outputs[0]
    ray = n.node('VectorMath', {0: circ, 1: n.node('CombineXYZ', {0: 0.0, 1: 0.0, 2: n.math('MULTIPLY', r, 0.22)}).outputs[0]}, operation='ADD').outputs[0]
    fib = n.noise(ray, 21, 5, 0.62, 0.25)
    fib2 = n.noise(ray, 58, 3, 0.6)
    fl = n.math('ADD', n.math('MULTIPLY', fib, 0.7), n.math('MULTIPLY', fib2, 0.3))
    wob = n.math('ADD', r, n.math('MULTIPLY', n.math('SUBTRACT', fib, 0.5), 0.22))
    c = n.mix(n.ramp(fl, 0.36, 0.64), (0.045, 0.017, 0.008), (0.235, 0.098, 0.040))
    c = n.mix(n.ramp(wob, 0.60, 0.36, 0, 0.65), c, (0.36, 0.165, 0.060))        # warmer ring round the pupil
    c = n.mix(n.ramp(r, 0.74, 1.0, 0, 0.92), c, (0.022, 0.011, 0.008))         # limbal ring
    c = n.mix(n.ramp(r, 0.36, 0.31, 0, 1), c, (0.004, 0.003, 0.002))
    b = n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': 0.45, 'Normal': n.node('Bump', {'Height': fl, 'Strength': 0.5, 'Distance': 0.0006 * k}).outputs[0]})
    iris = n.surface(b.outputs[0])

    n = Nodes('pupil')
    pup = n.surface(n.node('BsdfPrincipled', {'Base Color': (0.001, 0.001, 0.001), 'Roughness': 1.0, 'Specular IOR Level': 0.0}).outputs[0])

    n = Nodes('cornea')
    # Clear and wet. Shadow and diffuse rays go straight through, or it would darken the eye under it.
    lp = n.node('LightPath')
    g = n.node('BsdfPrincipled', {'Base Color': (1, 1, 1), 'Roughness': 0.0, 'IOR': 1.376, 'Transmission Weight': 1.0})
    thru = n.math('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray'])
    m = n.node('MixShader', {0: thru, 1: g.outputs[0], 2: n.node('BsdfTransparent').outputs[0]})
    cor = n.surface(m.outputs[0])

    n = Nodes('tear')
    g = n.node('BsdfPrincipled', {'Base Color': (1, 1, 1), 'Roughness': 0.02, 'IOR': 1.33, 'Transmission Weight': 1.0})
    m = n.node('MixShader', {0: n.node('LightPath').outputs['Is Shadow Ray'], 1: g.outputs[0], 2: n.node('BsdfTransparent').outputs[0]})
    return scl, iris, pup, cor, n.surface(m.outputs[0])


DIVERGE = dict(A=5.0, B=4.5, C=1.2, D=4.8, E=2.0, F=4.2, G=4.6, H=4.6, I=3.6, J=3.6, K=3.8, L=1.2, M=1.2, N=2.0, **{c: t['diverge'] for c, t in TOONS.items()})
IRIS = dict(A=0.375, B=0.385, C=0.50, D=0.38, E=0.50, F=0.40, G=0.39, H=0.39, I=0.41, J=0.41, K=0.41, L=0.50, M=0.49, N=0.50, **{c: t['iris'] for c, t in TOONS.items()})          # iris radius over the eyeball's


EYES = []


def aim(cid, target):
    """Both eyes on a point."""
    for sd, c, obs in EYES:
        M = Matrix.Translation(c) @ Matrix.Rotation(math.radians(DIVERGE[cid] * sd), 4, 'Z') @ (Vector(target) - c).to_track_quat('-Y', 'Z').to_matrix().to_4x4()
        for ob in obs:
            ob.matrix_world = M


def build_eyes(cid, mk, target, k):
    R, e = mk['R'], np.array(mk['eye'])
    scl, iris, pup, cor, _ = eye_mats(k, cid in TOONS)
    ri = IRIS[cid] * R
    slim = lambda t: 1 - (0.10 * ss(math.radians(64), math.radians(88), t) if cid in TOONS else 0.0)      # out of sight the ball draws in, well under the skin
    ti = math.asin(ri / (0.985 * R))
    di = 0.985 * R * math.cos(ti)
    for sd in (1, -1):
        c = Vector((e[0] * sd, e[1], e[2]))
        # Turned out a little, as animators do on big eyes set round a curved face: aimed exactly, they look crossed.
        rot = Matrix.Rotation(math.radians(DIVERGE[cid] * sd), 4, 'Z') @ (Vector(target) - c).to_track_quat('-Y', 'Z').to_matrix().to_4x4()
        M = Matrix.Translation(c) @ rot
        th = np.linspace(ti, math.pi * 0.96, 60)
        v, q, ring, ang = lathe([(0.985 * R * math.sin(t) * slim(t), 0.985 * R * math.cos(t) * slim(t)) for t in th])
        obs = [mesh(f'sclera{sd}', v, q, scl, {'t': (th / ti)[ring]})]
        rr = np.linspace(1.0, 0.29, 24)
        v, q, ring, ang = lathe([(ri * x, di - 0.055 * R * (1 - x) ** 0.8 - 0.018 * R) for x in rr])
        obs.append(mesh(f'iris{sd}', v, q, iris, {'t': rr[ring], 'ang': ang}))
        v, q, ring, ang = lathe([(ri * 0.42, di - 0.10 * R), (ri * 0.2, di - 0.10 * R), (1e-5, di - 0.10 * R)])
        obs.append(mesh(f'pupil{sd}', v, q, pup))
        th = np.concatenate([np.linspace(1e-4, ti * 1.6, 40), np.linspace(ti * 1.6, math.pi * 0.96, 40)[1:]])
        rad = R * (1 + 0.052 * (1 - ss(0.0, 1.35, th / ti)) ** 1.0)
        v, q, ring, ang = lathe([(x * math.sin(t) * slim(t), x * math.cos(t) * slim(t)) for t, x in zip(th, rad)])
        obs.append(mesh(f'cornea{sd}', v, q, cor))
        for ob in obs:
            ob.matrix_world = M
        EYES.append((sd, c, obs))
        if cid in TOONS and TOONS[cid].get('lining'):      # a narrow temple is thin over the ball, and the white shines through it wherever he looks: flesh between them, fixed to the head
            az, el = np.meshgrid(np.radians(np.linspace(TOONS[cid]['lining'], 150, 40)), np.radians(np.linspace(-55, 55, 40)), indexing='ij')
            v = np.stack([sd * np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)], -1).reshape(-1, 3) * 1.018 * R + np.array(c)
            i = np.arange(39 * 40).reshape(39, 40)[:, :-1].ravel(); n = Nodes('lining')
            mesh(f'skinlining{sd}', v, np.stack([i, i + 1, i + 41, i + 40], 1), n.surface(n.node('BsdfPrincipled', {'Base Color': (0.34, 0.115, 0.075), 'Roughness': 0.9, 'Specular IOR Level': 0.0}).outputs[0]))


# ------------------------------------------------------------------ light
def area(name, loc, target, size, color, power, sy=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE' if sy else 'DISK'
    ld.size = size
    if sy:
        ld.size_y = sy
    ld.color, ld.energy = color, power
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = Vector(loc)
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    ob.visible_camera = False
    return ob


def lights(kind, c, k):
    """c: the middle of the face; k: head size against 0.30 m. Distances and sizes scale with it."""
    c = Vector(c)
    P = k * k
    sc = bpy.context.scene
    w = bpy.data.worlds.new('w'); sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']

    def at(az, el, dist):
        a, e = math.radians(az), math.radians(el)
        return c + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist * k

    def backdrop(lo, hi):
        """The camera sees a soft pool of light on a plain backdrop; the scene is lit by the world itself."""
        lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); b2 = nt.nodes.new('ShaderNodeBackground')
        wc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
        mm = nt.nodes.new('ShaderNodeMapping'); mm.inputs['Location'].default_value = (-0.62, -0.55, 0); mm.inputs['Scale'].default_value = (1.15, 1.15, 1)
        cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*lo, 1); cr.color_ramp.elements[1].color = (*hi, 1)
        nt.links.new(wc.outputs['Window'], mm.inputs['Vector']); nt.links.new(mm.outputs[0], gr.inputs[0]); nt.links.new(gr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], b2.inputs['Color'])
        nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], nt.nodes['World Output'].inputs['Surface'])
    if kind == 'rake':          # a check, not a look: one hard light from the side shows every bump
        bg.inputs['Color'].default_value = (0.02, 0.02, 0.02, 1)
        area('key', at(82, 12, 1.8), c, 0.12 * k, (1, 1, 1), 40 * P)
    elif kind == 'studio':
        env = nt.nodes.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(os.path.join(ASSETS, 'photo_studio_loft_hall', 'photo_studio_loft_hall_4k.hdr'))
        mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
        mp.inputs['Rotation'].default_value = (0, 0, math.radians(200))
        nt.links.new(env.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.22
        backdrop((0.030, 0.026, 0.032), (0.200, 0.165, 0.170))
        area('key', at(46, 36, 1.5), c, 0.62 * k, (1.0, 0.91, 0.82), 25 * P)
        area('eyes', at(20, 13, 1.7), c, 0.20 * k, (1.0, 0.95, 0.90), 1.5 * P)          # the sparkle in the eyes
        area('hair', at(16, 72, 1.5), c + Vector((0, 0, 0.1 * k)), 0.6 * k, (1.0, 0.93, 0.86), 11 * P)
        area('fill', at(-50, 6, 1.9), c, 1.3 * k, (0.80, 0.86, 1.0), 3.6 * P)
        area('rimL', at(152, 32, 1.4), c, 0.35 * k, (1.0, 0.86, 0.72), 11 * P, sy=0.9 * k)
        area('rimR', at(-140, 24, 1.5), c, 0.35 * k, (0.78, 0.84, 1.0), 10 * P, sy=0.9 * k)
    elif kind == 'film':        # a warm key, a soft cool fill, and two strong coloured edges, on the site's violet
        bg.inputs['Color'].default_value = (0.30, 0.24, 0.42, 1); bg.inputs['Strength'].default_value = 0.26
        backdrop((0.016, 0.010, 0.040), (0.170, 0.085, 0.290))
        area('key', at(38, 32, 1.6), c, 0.75 * k, (1.0, 0.86, 0.72), 33 * P)
        area('eyes', at(16, 15, 1.7), c, 0.26 * k, (1.0, 0.96, 0.92), 2.2 * P)
        area('fill', at(-48, 2, 1.8), c, 1.4 * k, (0.66, 0.66, 1.0), 7.0 * P).visible_glossy = False      # (its reflection lay over the irises like milk)
        area('hair', at(8, 74, 1.5), c + Vector((0, 0, 0.1 * k)), 0.7 * k, (1.0, 0.90, 0.84), 12 * P)
        area('rimR', at(-138, 22, 1.4), c, 0.45 * k, (0.56, 0.34, 1.0), 40 * P, sy=1.0 * k)
        area('rimL', at(142, 26, 1.4), c, 0.40 * k, (1.0, 0.50, 0.30), 18 * P, sy=1.0 * k)
    else:
        # The site's hero: warm key on his left, blue-violet fill, magenta rim.
        bg.inputs['Color'].default_value = (0.050, 0.030, 0.120, 1); bg.inputs['Strength'].default_value = 0.45
        backdrop((0.008, 0.005, 0.030), (0.075, 0.038, 0.190))
        area('key', at(39, 22, 1.7), c, 0.55 * k, (1.0, 0.60, 0.38), 34 * P)
        area('eyes', at(20, 13, 1.7), c, 0.20 * k, (1.0, 0.86, 0.76), 1.5 * P)
        area('fill', at(-54, 2, 1.7), c, 1.0 * k, (0.34, 0.36, 1.0), 13 * P)
        area('rim', at(-145, 32, 1.6), c, 0.5 * k, (0.95, 0.45, 1.0), 26 * P)
        area('rim2', at(150, 40, 1.6), c, 0.4 * k, (1.0, 0.62, 0.42), 14 * P)


def cycles(o):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'OPTIX'
    pr.refresh_devices()
    for d in pr.devices:
        d.use = d.type == 'OPTIX'
    c = sc.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'GPU', int(o['samples']), True, 0.012
    c.use_denoising, c.denoiser, c.denoising_use_gpu = True, 'OPENIMAGEDENOISE', True
    c.max_bounces, c.transparent_max_bounces, c.sample_clamp_indirect = 10, 24, 6.0
    c.caustics_reflective = c.caustics_refractive = False
    sc.cycles_curves.shape = 'THICK'
    w, h = (int(x) for x in o['res'].split('x'))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'


# target offset from the face's middle (in head sizes), distance, azimuth, elevation, lens
SHOTS = {
    'portrait': ((0, 0, 0.07), 5.3, 0, 1, 85), 'q': ((0, 0, 0.07), 5.3, -34, 3, 85), 'ql': ((0, 0, 0.07), 5.3, 34, 3, 85), 'side': ((0, 0.10, 0.07), 5.3, -90, 1, 85),
    'back': ((0, 0.10, 0.07), 5.3, 180, 4, 85), 'ref0': ((0, 0, 0.07), 5.3, 0.3, -6, 85), 'ref12': ((0, 0, 0.07), 5.3, -27.1, -6.9, 85), 'ref22': ((0, 0, 0.07), 5.3, -87.3, -7.4, 85), 'eye': ('eye', 1.15, 8, 2, 85), 'mouth': ('mouth', 1.4, -20, 0, 85), 'hair': ((0, 0, 0.42), 2.6, -28, 16, 85),
}


HOME = {}


def pose_head(cid, mk):
    """Skin, hair, eyes and glasses turned on the neck together, once everything has been grown and built."""
    import groom
    for ob in bpy.context.scene.objects:
        if ob.type == 'CURVES':
            a = ob.data.position_data
            if ob.name.split('.')[0] not in groom.HAIR:      # (the wool's fibres stay on the collar)
                continue
        elif ob.type == 'MESH' and ob.name.split('.')[0].startswith(('skin', 'tear', 'glasses')):
            a = ob.data.vertices
        else:
            continue
        at_ = 'vector' if ob.type == 'CURVES' else 'co'
        p = np.empty(len(a) * 3, F); a.foreach_get(at_, p)
        a.foreach_set(at_, turned(p.reshape(-1, 3), cid).astype(F).ravel()); ob.data.update_tag()
    for i, (sd, c, obs) in enumerate(EYES):
        EYES[i] = (sd, Vector(turned(np.array(c)[None], cid)[0]), obs)
    mk['eye'] = turned(np.array(mk['eye'])[None], cid)[0].tolist()
    mk['marks'] = {n: turned(np.array(p)[None], cid)[0].tolist() for n, p in mk['marks'].items()}


POWER = {}


def shoot(o, mk, H, c, extra=None):
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_start = 0.01
    os.makedirs(o['out'], exist_ok=True)
    allshots = dict(SHOTS, **(extra or {}))
    for s in o['shots'].split(','):
        off, dist, az, el, lens = allshots[s]
        if off == 'eye':
            t = Vector(mk['eye'])
        elif off == 'mouth':
            t = Vector(mk['marks']['mouth'])
        else:
            t = Vector(c) + Vector(off) * H
        a, e = math.radians(az), math.radians(el)
        cam.data.lens = lens
        cam.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist * H
        cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        # In a three-quarter view he looks at us; from the side or behind he looks ahead, and the light walks round with the camera.
        ga = max(-14, min(14, 0.5 * az)) if abs(az) < 60 else 0
        g = Vector(mk['eye']) * Vector((0, 1, 1)) + Vector((math.sin(math.radians(ga)), -math.cos(math.radians(ga)), 0.02)) * dist * H
        aim(o['id'], g)
        tr = math.radians(az + (25 if az < 0 else -25)) if abs(az) >= 60 else 0.0
        piv = Vector((c[0], c[1], 0)); Rz = Matrix.Translation(piv) @ Matrix.Rotation(tr, 4, 'Z') @ Matrix.Translation(-piv)
        for ob in sc.objects:
            if ob.type == 'LIGHT' or ob.name.startswith('sweep'):
                ob.matrix_world = Rz @ HOME.setdefault(ob.name, ob.matrix_world.copy())
        if o.get('marks'):
            from bpy_extras.object_utils import world_to_camera_view as w2c
            import json
            bpy.context.view_layer.update(); r_ = sc.render; M_ = dict(mk['marks'], eye=mk['eye'], corner=mk['marks']['corner'])
            pr = {f'{n_}{t_}': [w2c(sc, cam, Vector(p_) * Vector((sg, 1, 1)))[0] * r_.resolution_x, (1 - w2c(sc, cam, Vector(p_) * Vector((sg, 1, 1)))[1]) * r_.resolution_y] for n_, p_ in M_.items() for t_, sg in (('_l', 1), ('_r', -1))}
            json.dump(pr, open(os.path.join(o['out'], f"{o['id']}_{s}_marks.json"), 'w'))
        for ob in sc.objects:      # seen from the side, the warm edge light shines straight through the hair on top
            if o['light'] == 'film' and ob.type == 'LIGHT' and ob.name.startswith(('rimL', 'hair')):
                ob.data.energy = POWER.setdefault(ob.name, ob.data.energy) * (0.35 if 60 <= abs(az) <= 120 else 1.0)
        t0 = time.time()
        sc.render.filepath = os.path.join(os.path.abspath(o['out']), f"{o['id']}{o['tag']}_{s}_{o['light']}.png")
        bpy.ops.render.render(write_still=True)
        print(f'SHOT {s} {time.time() - t0:.0f}s')


def main():
    o = opts()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cid = o['id']
    mk = json.load(open(os.path.join(D, cid, 'eyes.json')))
    d = np.load(os.path.join(D, cid, 'body.npz'))
    M = mk['marks']
    H = M['top'][2] - M['under'][2]                    # crown to chin
    k = H / 0.303                                      # against A's head
    c = (0, (M['top'][1] + M['nose'][1]) / 2 + 0.02 * k, (M['top'][2] + M['under'][2]) / 2)
    cycles(o)
    p = SKIN[cid]
    v = d['v']
    at = skin_masks(v, mk, k)
    at.update(rest=v, lips=d['lips'], earset=d['earset'], beard=np.zeros(len(v)), scalp=np.zeros(len(v)))
    dense = len(v) > 50000
    skin = mesh('skin', v, load_faces(d), mat_skin(p), at, sub=1 if dense else 3)
    if o.get('dump'):
        v2, n2 = evaluated(skin)
        dg = bpy.context.evaluated_depsgraph_get(); me = skin.evaluated_get(dg).data
        ex = np.empty(len(v2), F); me.attributes['earset'].data.foreach_get('value', ex)
        lp = np.empty(len(v2), F); me.attributes['lips'].data.foreach_get('value', lp)
        np.savez(os.path.join(D, cid, 'skin_dense.npz'), v=v2, n=n2, ear=ex, lips=lp)
        print('BODY dense skin', len(v2))
        return
    dist = 4.6 * H
    if cid in TOONS and TOONS[cid].get('glasses') and 'hair' in o['parts']:
        import glasses
        glasses.build(sys.modules[__name__], cid, mk, k)
    build_eyes(cid, mk, (0, c[1] - dist, c[2] + 0.02 * H), k)
    if 'hair' in o['parts']:
        import groom
        groom.build(sys.modules[__name__], cid, skin, mk, k, o)
    if 'body' in o['parts']:
        import dress
        dress.build(sys.modules[__name__], cid, skin, mk, k, o)
    if cid in TOONS and o.get('pose', '1') == '1':
        pose_head(cid, mk)
    extra, fg = {}, globals().get('_figure')
    if fg:
        hf = fg['top'] - fg['floor']; mid = (fg['top'] + fg['floor']) / 2
        for n, az, el in (('full', -14, 2), ('fullq', -42, 3), ('fullside', -90, 2), ('fullback', 165, 3), ('front', 0, 2)):
            extra[n] = ((0, -c[1] / H, (mid - c[2]) / H), 4.05 * hf / H, az, el, 85)
        kin = LIKE.get(cid, cid) if cid in TOONS else cid      # whose body he has
        cb = fg['top'] - 0.36 * hf if kin not in 'AD' else fg['top'] - 0.42 * hf
        for n, i, az in (('handL', 0, 30), ('handR', 1, -40)):
            p = np.load(os.path.join(D, cid, 'figure.npz')); q_ = 0.55 * p['J_wrist'][i] + 0.45 * p['J_tip'][i]
            extra[n] = (tuple(((q_ - np.array(c)) / H).tolist()), {'A': 2.0, 'B': 2.9, 'C': 4.0, 'D': 2.4, 'E': 3.3, 'F': 3.2}.get(kin, 2.9), az, 4, 85)
        lh = (fg['top'] - fg['floor']) * 0.27
        for n, az, el in (('legs', -8, 4), ('legsq', -46, 7), ('legsside', -90, 4), ('legsback', 168, 5)):
            extra[n] = ((0, -c[1] / H, (fg['floor'] + (0.62 if kin == 'A' else 0.95) * lh - c[2]) / H), (4.0 if kin == 'A' else 4.3) * 2 * lh / H * (0.62 if kin == 'A' else 1) * (1.14 if cid in TOONS else 1), az, el, 85)
        extra['bust'] = ((0, 0, -0.42), 7.4, -18, 1, 85)
    if any(x in extra and x != 'bust' for x in o['shots'].split(',')):
        # A studio sweep under and behind him, and the lights drawn back to take in the whole figure.
        y, z = [], []
        for t in np.linspace(0, 1, 24):
            y.append(hf * 1.9 + math.sin(t * math.pi / 2) * hf * 0.9); z.append(fg['floor'] + (1 - math.cos(t * math.pi / 2)) * hf * 0.9)
        y, z = [-6 * hf] + y + [hf * 2.8], [fg['floor']] + z + [fg['floor'] + 6 * hf]
        a = np.array([[(x, yy, zz) for x in (-9 * hf, 9 * hf)] for yy, zz in zip(y, z)]).reshape(-1, 3)
        n = Nodes('sweep')
        mesh('sweep', a, np.array([[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(y) - 1)]), n.surface(n.node('BsdfPrincipled', {'Base Color': {'hero': (0.085, 0.060, 0.230), 'film': (0.105, 0.052, 0.235)}.get(o['light'], (0.225, 0.190, 0.205)), 'Roughness': 0.8}).outputs[0]))
        lights(o['light'], (0, 0, fg['top'] - 0.38 * hf), hf * 1.15)
    else:
        lights(o['light'], c, k)
    shoot(o, mk, H, c, extra)


if __name__ == '__main__':
    main()
