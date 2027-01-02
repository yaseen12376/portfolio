"""
People: a cast of small figures, one rig, five outfits, shared animation clips.

The shapes are made in ../folk (see cast.py and build.py there): heads with
big low eyes, sculpted hair, and clothes cut as real ones are. Here they get
their skeleton, their clips and, for the stills, their material.

Colour is not in the material. Every face carries a code in its colour
attribute: r is the REGION it belongs to (eyes, skin, top, bottom ...) times
16 plus what it is made of (STUFF), g how loosely it hangs, b a tint (blush,
the light in an eye), a which hand it is and whether that hand is open or
closed. Each figure gets a palette: region to colour. So a figure is one mesh,
one draw call, in any colours. Everything finer than a triangle is in one
pair of pictures that the whole cast shares (folds, ribs, strands).

The figure faces -Y in Blender, which is +Z in three.js.
"""

from __future__ import annotations

import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import common as C

# Each figure's palette maps these to colours; unset ones fall back sensibly
# (trim, badge and vest follow the top, strip follows the vest).
REGIONS = ('eyes', 'white', 'skin', 'top', 'bottom', 'shoes', 'sole', 'hair',
           'mouth', 'accent', 'trim', 'vest', 'strip', 'badge', 'lens', 'belt')
# What a surface is made of, in the order of folk/cast.py: how rough it is, and
# which weave lies on it (weave(), and people.js) at how many metres a repeat.
STUFF = {'skin': (.52, None, 0), 'knit': (.88, 'knit', .052), 'fine': (.86, 'knit', .026), 'twill': (.84, 'twill', .020), 'weave': (.84, 'plain', .016), 'hair': (.56, None, 0), 'leather': (.50, 'grain', .040),
         'rubber': (.62, None, 0), 'glass': (.30, 'bead', .018), 'metal': (.28, None, 0), 'gloss': (.30, None, 0), 'paper': (.90, 'grain', .070), 'glow': (.20, None, 0), 'fleece': (.92, 'fleece', .030)}


# ---------------------------------------------------------------- skeleton

# Joint positions for the base body (Z up, metres, facing -Y). About 1.40 m:
# short chunky legs, a barrel torso and a big head, the proportions of a vinyl
# toy, not of an adult.
BASE = {
    'hips': (0, 0, 0.60), 'spine': (0, 0.004, 0.72), 'chest': (0, 0.008, 0.85), 'neck': (0, 0.012, 0.955),
    'sh.L': (0.162, 0.012, 0.9), 'el.L': (0.2, 0.02, 0.72), 'wr.L': (0.212, 0.0, 0.565),
    'sh.R': (-0.162, 0.012, 0.9), 'el.R': (-0.2, 0.02, 0.72), 'wr.R': (-0.212, 0.0, 0.565),
    'hp.L': (0.082, 0, 0.56), 'kn.L': (0.088, -0.01, 0.3), 'an.L': (0.09, 0.008, 0.075),
    'hp.R': (-0.082, 0, 0.56), 'kn.R': (-0.088, -0.01, 0.3), 'an.R': (-0.09, 0.008, 0.075),
}
HEAD_C = (0, 0.0, 1.19)
HEAD_R = 0.19
BONES = [
    # name, head joint/point, tail, parent
    ('root', (0, 0, 0), (0, 0, 0.2), None),
    ('hips', 'hips', 'spine', 'root'),
    ('spine', 'spine', 'chest', 'hips'),
    ('chest', 'chest', 'neck', 'spine'),
    ('neck', 'neck', (0, 0.012, 1.02), 'chest'),
    ('head', (0, 0.012, 1.02), (0, 0.012, 1.42), 'neck'),
    ('upperarm.L', 'sh.L', 'el.L', 'chest'), ('forearm.L', 'el.L', 'wr.L', 'upperarm.L'), ('hand.L', 'wr.L', (0.216, -0.004, 0.47), 'forearm.L'),
    ('upperarm.R', 'sh.R', 'el.R', 'chest'), ('forearm.R', 'el.R', 'wr.R', 'upperarm.R'), ('hand.R', 'wr.R', (-0.216, -0.004, 0.47), 'forearm.R'),
    ('thigh.L', 'hp.L', 'kn.L', 'hips'), ('shin.L', 'kn.L', 'an.L', 'thigh.L'), ('foot.L', 'an.L', (0.09, -0.125, 0.025), 'shin.L'),
    ('thigh.R', 'hp.R', 'kn.R', 'hips'), ('shin.R', 'kn.R', 'an.R', 'thigh.R'), ('foot.R', 'an.R', (-0.09, -0.125, 0.025), 'shin.R'),
]


def _pt(v):
    return Vector(BASE[v]) if isinstance(v, str) else Vector(v)


def build_rig(col, name='rig'):
    ad = bpy.data.armatures.new(name)
    rig = C.link(bpy.data.objects.new(name, ad), col)
    C.select([rig])
    bpy.ops.object.mode_set(mode='EDIT')
    for n, h, t, p in BONES:
        eb = ad.edit_bones.new(n)
        eb.head = _pt(h)
        eb.tail = _pt(t)
        # Roll so a limb's local X lies along world X: rotating about local X
        # then swings it forward/back in the figure's sagittal plane.
        eb.align_roll(Vector((0, -1, 0)) if abs((eb.tail - eb.head).normalized().z) > 0.5 else Vector((0, 0, 1)))
        if p:
            eb.parent = ad.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones:
        pb.rotation_mode = 'YXZ' if pb.name.startswith('hand.') else 'XYZ'        # (a hand turns about its own arm first: see _palm)
    return rig


# ---------------------------------------------------------------- bodies

_FOLK = {}


def folk(name='folk.npz'):
    """What folk/build.py made: the meshes, or one of the two pictures."""
    path = os.path.join(C.BUILD, '_shared', 'folk', name)
    if name not in _FOLK:
        if not os.path.exists(path):
            raise FileNotFoundError(f'{path}: run python scripts/blender/folk/build.py first')
        _FOLK[name] = np.load(path) if name.endswith('.npz') else path
    return _FOLK[name]


def piece(name, col, bones=True, hands=None):
    """One piece of the cast as a mesh: its normals, its place in the pictures, its codes, its bones.
    `hands`: for a still, which of its parts that come and go to keep (see OPEN, FIST in folk/cast.py)."""
    Z = folk()
    v, n, q, uv, code, w = (Z[f'{name}/{k}'] for k in ('v', 'n', 'q', 'uv', 'code', 'w'))
    if hands is not None:
        h = np.rint(code[:, 0, 3] * 255 / 50).astype(int)
        keep = (h == 0) | np.isin(h, hands)
        q, uv, code = q[keep], uv[keep], code[keep]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.ravel())
    me.loops.add(q.size)
    me.loops.foreach_set('vertex_index', q.ravel())
    me.polygons.add(len(q))
    me.polygons.foreach_set('loop_start', np.arange(0, q.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.astype(np.float32).ravel())
    a = me.color_attributes.new('code', 'FLOAT_COLOR', 'CORNER')
    a.data.foreach_set('color', code.astype(np.float32).ravel())
    me.color_attributes.active_color = a
    me.attributes.new('rest', 'FLOAT', 'POINT').data.foreach_set('value', v[:, 2].astype(np.float32))       # (a stripe stays where it is in any pose)
    me.normals_split_custom_set_from_vertices(n.tolist())
    o = C.link(bpy.data.objects.new(name, me), col)
    if bones:
        for i, b in enumerate(Z['bones']):
            got = np.nonzero(w[:, i] > 0)[0]
            if len(got):
                g = o.vertex_groups.new(name=str(b))
                for j in got:
                    g.add([int(j)], float(w[j, i]), 'REPLACE')
    return o


def bodies():
    return sorted({k.split('/')[0] for k in folk().files if k.startswith(('body_', 'vest_'))})


def hair_styles():
    return [str(h) for h in folk()['hair']]


def attachments():
    """What people wear and hold, and the bone each thing rides on."""
    return dict(str(x).split('=') for x in folk()['on'])


def gripped():
    """The things a hand closes round."""
    return [str(x) for x in folk()['gripped']]


def bind(body, rig):
    """The armature modifier (the weights came with the mesh). The mesh stays a
    root node (a skinned mesh under the rig trips a glTF validator warning)."""
    m = body.modifiers.new('rig', 'ARMATURE')
    m.object = rig
    return body


# ---------------------------------------------------------------- clips

CLIPS: dict = {}


def clip(name, frames, loop=True):
    def deco(fn):
        CLIPS[name] = (frames, loop, fn)
        return fn
    return deco


def _s(ph):
    return math.sin(2 * math.pi * ph)


def _c(ph):
    return math.cos(2 * math.pi * ph)


# Every pose function gets (P, ph), ph in [0, 1) across the clip, and sets
# bone-local rotations (radians) and hip offsets (metres) from rest.
# Axes (see build_rig): limbs +X swings forward; arms +Z (left) / -Z (right)
# raises them sideways; the spine's +X leans forward, +Y twists, +Z tilts.


def _palm(P, left, right=None):
    """Which way the palms face, by turning each hand about its own arm: 0 as it
    hangs, the palm to the thigh and the thumb ahead; + the thumb goes in, so the
    palm of a bent arm faces down, of a raised one ahead; - it faces up."""
    P['hand.L'].rotation_euler.y = left
    P['hand.R'].rotation_euler.y = -(left if right is None else right)


EASY = 0.25         # a hand at ease: the thumb a little in


@clip('walk', 32)
def _walk(P, ph):
    s, c = _s(ph), _c(ph)
    P['thigh.L'].rotation_euler.x = 0.42 * s
    P['thigh.R'].rotation_euler.x = -0.42 * s
    P['shin.L'].rotation_euler.x = -0.62 * max(0.0, -_c(ph - 0.08))
    P['shin.R'].rotation_euler.x = -0.62 * max(0.0, _c(ph - 0.08))
    P['foot.L'].rotation_euler.x = 0.18 * s
    P['foot.R'].rotation_euler.x = -0.18 * s
    P['upperarm.L'].rotation_euler.x = -0.34 * s
    P['upperarm.R'].rotation_euler.x = 0.34 * s
    P['forearm.L'].rotation_euler.x = 0.22 + 0.14 * max(0.0, -s)
    P['forearm.R'].rotation_euler.x = 0.22 + 0.14 * max(0.0, s)
    P['upperarm.L'].rotation_euler.z = 0.1
    P['upperarm.R'].rotation_euler.z = -0.1
    P['hips'].location.y = 0.02 * abs(c) - 0.01        # bob (bone-local Y is up the spine)
    P['hips'].rotation_euler.y = 0.06 * s              # twist
    P['chest'].rotation_euler.y = -0.09 * s            # counter-twist
    P['head'].rotation_euler.y = 0.04 * s
    _palm(P, EASY)


@clip('idle', 120)
def _idle(P, ph):
    s = _s(ph)
    P['chest'].rotation_euler.x = 0.025 * s
    P['spine'].rotation_euler.z = 0.015 * _s(ph * 0.5)
    P['head'].rotation_euler.y = 0.22 * _s(ph * 0.5 + 0.1)
    P['head'].rotation_euler.x = -0.03 * _c(ph)
    P['upperarm.L'].rotation_euler.z = 0.1 + 0.03 * s
    P['upperarm.R'].rotation_euler.z = -0.1 - 0.03 * s
    P['forearm.L'].rotation_euler.x = 0.14
    P['forearm.R'].rotation_euler.x = 0.14
    P['hips'].location.x = 0.012 * _s(ph * 0.5)
    _palm(P, EASY)


@clip('browse', 96)
def _browse(P, ph):
    # Weight on one leg, head tilted to a rail, one arm reaching and turning a hanger.
    reach = 0.5 + 0.5 * _s(ph)
    P['hips'].location.x = 0.03
    P['thigh.R'].rotation_euler.x = 0.08
    P['shin.R'].rotation_euler.x = -0.12
    P['head'].rotation_euler.x = 0.18
    P['head'].rotation_euler.y = -0.25 + 0.2 * _s(ph * 0.5)
    P['upperarm.R'].rotation_euler.x = 0.95 + 0.25 * reach
    P['upperarm.R'].rotation_euler.z = -0.12
    P['forearm.R'].rotation_euler.x = 0.55 - 0.3 * reach
    _palm(P, EASY, 0.9 + 0.4 * _s(ph * 2))
    P['upperarm.L'].rotation_euler.z = 0.12
    P['forearm.L'].rotation_euler.x = 0.2
    P['chest'].rotation_euler.y = -0.1


# ---------------------------------------------------------------- more clips
# The work the scenes show. Same axes as above: limbs +X swing forward,
# forearm +X bends the elbow, arms +Z (left) / -Z (right) lift sideways,
# spine +X leans forward, +Y twists, +Z tilts; the root's location Y is up.


def _rest_arms(P, s=0.0):
    P['upperarm.L'].rotation_euler.z = 0.1 + 0.02 * s
    P['upperarm.R'].rotation_euler.z = -0.1 - 0.02 * s
    P['forearm.L'].rotation_euler.x = 0.14
    P['forearm.R'].rotation_euler.x = 0.14
    _palm(P, EASY)


def _breathe(P, ph, k=1.0):
    P['chest'].rotation_euler.x = 0.02 * k * _s(ph)


@clip('queue', 150)
def _queue(P, ph):
    # Waiting: weight shifts, hands clasped in front, a glance around.
    _breathe(P, ph * 2)
    P['hips'].location.x = 0.018 * _s(ph)
    P['spine'].rotation_euler.z = -0.02 * _s(ph)
    P['head'].rotation_euler.y = 0.35 * _s(ph * 1.0 + 0.15) * max(0.0, _s(ph * 2))
    for s_, sgn in (('L', 1), ('R', -1)):
        P[f'upperarm.{s_}'].rotation_euler.x = 0.28
        P[f'upperarm.{s_}'].rotation_euler.z = sgn * -0.08
        P[f'forearm.{s_}'].rotation_euler.x = 1.05
        P[f'forearm.{s_}'].rotation_euler.z = sgn * -0.35
    _palm(P, 0.45)


@clip('pay', 60)
def _pay(P, ph):
    # Card held out to the terminal, a small tap.
    _breathe(P, ph)
    P['spine'].rotation_euler.x = 0.06
    P['upperarm.R'].rotation_euler.x = 1.15
    P['upperarm.R'].rotation_euler.z = 0.1
    P['forearm.R'].rotation_euler.x = 0.45 + 0.08 * max(0.0, _s(ph * 2))
    P['hand.R'].rotation_euler.x = -0.3
    _palm(P, EASY, 0.6)
    P['head'].rotation_euler.x = 0.22
    P['upperarm.L'].rotation_euler.z = 0.1
    P['forearm.L'].rotation_euler.x = 0.2


@clip('tryon', 96)
def _tryon(P, ph):
    # A garment held up against the body, turning a little to see it.
    P['spine'].rotation_euler.y = 0.16 * _s(ph)
    P['head'].rotation_euler.x = 0.25
    P['head'].rotation_euler.y = -0.1 * _s(ph)
    for s_, sgn in (('L', 1), ('R', -1)):
        P[f'upperarm.{s_}'].rotation_euler.x = 0.95
        P[f'upperarm.{s_}'].rotation_euler.z = sgn * 0.18
        P[f'forearm.{s_}'].rotation_euler.x = 0.9
    _palm(P, 0.3)


@clip('carry', 32)
def _carry(P, ph):
    # Walking with a carton held against the chest: the walk's legs, fixed arms.
    _walk(P, ph)
    for s_, sgn in (('L', 1), ('R', -1)):
        P[f'upperarm.{s_}'].rotation_euler.x = 0.55
        P[f'upperarm.{s_}'].rotation_euler.z = sgn * 0.29
        P[f'forearm.{s_}'].rotation_euler.x = 1.25
        P[f'forearm.{s_}'].rotation_euler.z = sgn * -0.25
    _palm(P, 0.0)                                      # flat to the carton's sides
    P['chest'].rotation_euler.y = 0.0


@clip('point', 60)
def _point(P, ph):
    # Showing someone the way: the arm out, the head following it.
    _breathe(P, ph)
    P['upperarm.R'].rotation_euler.x = 1.35
    P['upperarm.R'].rotation_euler.z = -0.45
    P['forearm.R'].rotation_euler.x = 0.08
    P['spine'].rotation_euler.y = -0.12
    P['head'].rotation_euler.y = -0.35
    _palm(P, EASY, -0.55)                              # an open hand, as one shows the way
    P['upperarm.L'].rotation_euler.z = 0.12
    P['forearm.L'].rotation_euler.x = 0.2


@clip('phone', 120)
def _phone(P, ph):
    # Head down over a phone, thumb scrolling.
    _breathe(P, ph)
    P['head'].rotation_euler.x = 0.42
    P['neck'].rotation_euler.x = 0.12
    P['upperarm.R'].rotation_euler.x = 0.45
    P['upperarm.R'].rotation_euler.z = 0.12
    P['forearm.R'].rotation_euler.x = 1.55
    P['hand.R'].rotation_euler.x = 0.25 + 0.06 * _s(ph * 6)
    _palm(P, EASY, -1.25)                              # palm up: the screen faces them
    P['upperarm.L'].rotation_euler.z = 0.1
    P['forearm.L'].rotation_euler.x = 0.2


@clip('conceal', 96)
def _conceal(P, ph):
    # What the security module's concealment rule looks for: stopped, bent a
    # little over, a hand going to the hip pocket, a glance round now and then.
    _breathe(P, ph)
    tuck = 0.5 + 0.5 * _s(ph)
    P['spine'].rotation_euler.x = 0.22
    P['chest'].rotation_euler.x = 0.08
    P['head'].rotation_euler.x = 0.12
    P['head'].rotation_euler.y = 0.5 * _s(ph * 0.5)
    P['upperarm.R'].rotation_euler.x = -0.22
    P['upperarm.R'].rotation_euler.z = -0.03
    P['forearm.R'].rotation_euler.x = 0.7 + 0.35 * tuck
    P['hand.R'].rotation_euler.z = 0.15
    _palm(P, 0.5, 0.1)
    P['upperarm.L'].rotation_euler.x = 0.35
    P['upperarm.L'].rotation_euler.z = 0.1
    P['forearm.L'].rotation_euler.x = 0.65


@clip('type', 48)
def _type(P, ph):
    # At a desk or till screen: both hands on keys, alternating.
    P['spine'].rotation_euler.x = 0.1
    P['head'].rotation_euler.x = 0.18
    for s_, sgn, off in (('L', 1, 0.0), ('R', -1, 0.5)):
        P[f'upperarm.{s_}'].rotation_euler.x = 0.5
        P[f'upperarm.{s_}'].rotation_euler.z = sgn * 0.14
        P[f'forearm.{s_}'].rotation_euler.x = 1.3
        P[f'hand.{s_}'].rotation_euler.x = 0.12 * max(0.0, _s(ph * 3 + off))
    _palm(P, 1.3)                                      # palms down


@clip('scan', 40)
def _scan(P, ph):
    # A cashier passing an item over the scanner, right to left.
    sweep = _s(ph)
    P['spine'].rotation_euler.x = 0.08
    P['spine'].rotation_euler.y = 0.1 * sweep
    P['head'].rotation_euler.x = 0.25
    P['upperarm.R'].rotation_euler.x = 0.8
    P['upperarm.R'].rotation_euler.z = -0.1 + 0.35 * sweep
    P['forearm.R'].rotation_euler.x = 1.0
    P['upperarm.L'].rotation_euler.x = 0.5
    P['forearm.L'].rotation_euler.x = 1.1
    _palm(P, 1.1, 0.8)


@clip('fold', 72)
def _fold(P, ph):
    # Folding stock on a table: hands meet, turn over, part.
    k = 0.5 + 0.5 * _s(ph)
    P['spine'].rotation_euler.x = 0.16
    P['head'].rotation_euler.x = 0.3
    for s_, sgn in (('L', 1), ('R', -1)):
        P[f'upperarm.{s_}'].rotation_euler.x = 0.55 + 0.25 * k
        P[f'upperarm.{s_}'].rotation_euler.z = sgn * (0.35 - 0.25 * k)
        P[f'forearm.{s_}'].rotation_euler.x = 0.9 + 0.3 * (1 - k)
    _palm(P, 0.5 + 0.7 * k)


@clip('talk', 90)
def _talk(P, ph):
    # Talking to a shopper: hands open in turn, nods.
    _breathe(P, ph)
    P['head'].rotation_euler.x = 0.06 * _s(ph * 3)
    P['head'].rotation_euler.y = 0.08 * _s(ph)
    for s_, sgn, off in (('L', 1, 0.0), ('R', -1, 0.5)):
        up = max(0.0, _s(ph + off))
        P[f'upperarm.{s_}'].rotation_euler.x = 0.2 + 0.35 * up
        P[f'upperarm.{s_}'].rotation_euler.z = sgn * 0.12
        P[f'forearm.{s_}'].rotation_euler.x = 0.4 + 0.7 * up
        P[f'hand.{s_}'].rotation_euler.y = sgn * (EASY - 1.0 * up)          # the palm opens as the arm comes up


def _wave_with(P, ph, s_, sgn):
    # A small wave: the elbow in front, the forearm folded up, the hand beside
    # the cheek, the wrist a little behind the arm. (Never the upper arm out
    # sideways: the side of the chest hangs on it, and is pulled out like a wing.)
    _breathe(P, ph)
    _rest_arms(P)
    P[f'upperarm.{s_}'].rotation_euler.x = 1.25
    P[f'upperarm.{s_}'].rotation_euler.y = -sgn * 0.25        # (out a little: clear of the cheek, a hat and long hair)
    P[f'upperarm.{s_}'].rotation_euler.z = -sgn * 0.05
    P[f'forearm.{s_}'].rotation_euler.x = 2.1
    P[f'forearm.{s_}'].rotation_euler.z = -sgn * (0.95 + 0.33 * _s(ph * 2))
    P[f'hand.{s_}'].rotation_euler.z = -sgn * 0.3 * _s(ph * 2 - 0.12)
    P[f'hand.{s_}'].rotation_euler.y = sgn * 2.3       # the palm to whoever is greeted (the arm, lifted so, has turned the hand 0.9 the other way)
    P['head'].rotation_euler.z = -sgn * 0.06


def _pole(P):
    # A broom carried upright beside the body, its head just off the floor and clear of the feet.
    P['upperarm.R'].rotation_euler.x = 0.10
    P['upperarm.R'].rotation_euler.z = -0.13
    P['forearm.R'].rotation_euler.x = 0.71
    P['forearm.R'].rotation_euler.z = 0.0
    P['hand.R'].rotation_euler.x = 0.76
    P['hand.R'].rotation_euler.y = 0.0


@clip('walk_pole', 32)
def _walk_pole(P, ph):
    _walk(P, ph)
    P['chest'].rotation_euler.y = 0.0
    _pole(P)


@clip('stand_pole', 120)
def _stand_pole(P, ph):
    _idle(P, ph)
    _pole(P)


@clip('wave_pole', 40)
def _wave_pole(P, ph):
    _wave_with(P, ph, 'L', 1)
    _pole(P)


@clip('wave', 40)
def _wave(P, ph):
    _wave_with(P, ph, 'R', -1)


@clip('wave_l', 40)
def _wave_l(P, ph):
    # The same with the left hand: for someone with a tool in the right one.
    _wave_with(P, ph, 'L', 1)


@clip('hammer', 36)
def _hammer(P, ph):
    # Raise, strike, recover: fast down, slow up.
    t = ph
    strike = C.smoothstep(0.55, 0.7, t) - C.smoothstep(0.75, 1.0, t)
    lift = C.smoothstep(0.0, 0.5, t) * (1 - strike)
    P['spine'].rotation_euler.x = 0.18 + 0.12 * strike
    P['head'].rotation_euler.x = 0.35
    P['thigh.L'].rotation_euler.x = 0.25
    P['shin.L'].rotation_euler.x = -0.35
    # (Raised beside the head, not behind it: a big head and a hard hat are in the way.)
    P['upperarm.R'].rotation_euler.x = 0.6 + 0.8 * lift - 0.4 * strike
    P['upperarm.R'].rotation_euler.y = 0.9 * lift
    P['forearm.R'].rotation_euler.x = 0.4 + 0.5 * lift
    P['hand.R'].rotation_euler.x = -0.3 * lift
    P['upperarm.L'].rotation_euler.x = 0.7
    P['forearm.L'].rotation_euler.x = 1.0
    _palm(P, 0.6, 0.0)


@clip('weld', 90)
def _weld(P, ph):
    # Crouched, torch in the right hand, a steady small circle.
    P['hips'].location.y = -0.222
    P['thigh.L'].rotation_euler.x = 1.25
    P['thigh.R'].rotation_euler.x = 0.9
    P['shin.L'].rotation_euler.x = -1.9
    P['shin.R'].rotation_euler.x = -1.98
    P['foot.L'].rotation_euler.x = 0.65
    P['foot.R'].rotation_euler.x = 0.95
    P['spine'].rotation_euler.x = 0.35
    P['head'].rotation_euler.x = 0.3
    P['upperarm.R'].rotation_euler.x = 0.9 + 0.05 * _s(ph * 2)
    P['upperarm.R'].rotation_euler.z = 0.05 * _c(ph * 2)
    P['forearm.R'].rotation_euler.x = 0.6
    P['upperarm.L'].rotation_euler.x = 0.7
    P['forearm.L'].rotation_euler.x = 1.0
    _palm(P, 0.8, 0.0)


def _lying(P, k):
    """k 0..1: from standing to lying on the back (a fall's end state)."""
    P['root'].rotation_euler.x = -1.48 * k
    P['root'].location.y = 0.13 * k
    P['root'].location.z = 0.45 * k  # feet slide forward, the back lands behind
    P['head'].rotation_euler.x = -0.25 * k


@clip('slip', 42, loop=False)
def _slip(P, ph):
    # Feet go forward, arms fly up, down onto the back.
    k = C.smoothstep(0.15, 0.85, ph)
    fly = C.smoothstep(0.0, 0.3, ph) * (1 - C.smoothstep(0.7, 1.0, ph))
    P['thigh.L'].rotation_euler.x = 0.7 * fly + 0.2 * k
    P['thigh.R'].rotation_euler.x = 0.5 * fly + 0.15 * k
    P['shin.L'].rotation_euler.x = -0.3 * fly
    P['upperarm.L'].rotation_euler.z = 0.1 + 1.3 * fly
    P['upperarm.R'].rotation_euler.z = -0.1 - 1.3 * fly
    P['forearm.L'].rotation_euler.x = 0.3
    P['forearm.R'].rotation_euler.x = 0.3
    _palm(P, EASY)
    _lying(P, k)


@clip('down', 60)
def _down(P, ph):
    # Still on the ground, stirring: what the fall score watches.
    _lying(P, 1.0)
    P['upperarm.L'].rotation_euler.z = 0.5 + 0.05 * _s(ph)
    P['upperarm.R'].rotation_euler.z = -0.4
    P['thigh.L'].rotation_euler.x = 0.2 + 0.1 * max(0.0, _s(ph))
    _palm(P, EASY)
    P['head'].rotation_euler.y = 0.2 * _s(ph * 0.5)


@clip('getup', 54, loop=False)
def _getup(P, ph):
    # Roll up to sitting, then onto the feet.
    k = 1 - C.smoothstep(0.0, 0.9, ph)
    P['spine'].rotation_euler.x = 0.5 * math.sin(math.pi * ph)
    P['thigh.L'].rotation_euler.x = 1.0 * math.sin(math.pi * ph)
    P['shin.L'].rotation_euler.x = -1.2 * math.sin(math.pi * ph)
    P['upperarm.R'].rotation_euler.x = 0.6 * math.sin(math.pi * ph)
    _palm(P, EASY)
    _lying(P, k)


@clip('sweep', 48)
def _sweep(P, ph):
    # A broom pushed side to side, the body turning with it.
    sw = _s(ph)
    P['spine'].rotation_euler.x = 0.2
    P['spine'].rotation_euler.y = 0.18 * sw
    P['head'].rotation_euler.x = 0.3
    P['upperarm.R'].rotation_euler.x = 0.40
    P['upperarm.R'].rotation_euler.z = -0.05 + 0.2 * sw
    P['forearm.R'].rotation_euler.x = 0.5
    P['hand.R'].rotation_euler.x = 1.05               # the pole goes down and ahead
    P['upperarm.L'].rotation_euler.x = 0.7
    P['upperarm.L'].rotation_euler.z = 0.1 + 0.2 * sw
    P['forearm.L'].rotation_euler.x = 0.9
    _palm(P, 0.6, 0.0)


@clip('thumbs', 45)
def _thumbs(P, ph):
    _rest_arms(P)
    P['upperarm.R'].rotation_euler.x = 0.7
    P['forearm.R'].rotation_euler.x = 1.2
    _palm(P, EASY, -0.1)
    P['head'].rotation_euler.x = -0.08 + 0.05 * _s(ph)


def _key_all(rig, frames_list, fn):
    sc = bpy.context.scene
    P = rig.pose.bones
    for f, ph in frames_list:
        sc.frame_set(f)
        for pb in P:
            pb.rotation_euler = (0, 0, 0)
            pb.location = (0, 0, 0)
        fn(P, ph)
        for pb in P:
            pb.keyframe_insert('rotation_euler', frame=f)
            if pb.name in ('hips', 'root'):
                pb.keyframe_insert('location', frame=f)


def key_clips(rig, names=None, step=2):
    """Key every clip as its own action on its own NLA track. The glTF
    exporter's ACTIONS mode writes each as a separate animation."""
    rig.animation_data_create()
    out = {}
    for name in names or list(CLIPS):
        frames, loop, fn = CLIPS[name]
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        rig.animation_data.action = act
        fl = [(1 + i, i / frames) for i in range(0, frames + 1, step)]
        if fl[-1][0] != frames + 1:
            fl.append((frames + 1, 1.0))
        _key_all(rig, fl, fn)
        tr = rig.animation_data.nla_tracks.new()
        tr.name = name
        st = tr.strips.new(name, 1, act)
        st.name = name
        rig.animation_data.action = None
        out[name] = {'frames': frames, 'seconds': round(frames / C.FPS, 4), 'loop': loop}
    return out


def pose(rig, name, phase):
    """Hold a figure in a clip at phase 0..1 (for stills and bakes)."""
    frames, loop, fn = CLIPS[name]
    P = rig.pose.bones
    for pb in P:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    fn(P, phase % 1.0)
    bpy.context.view_layer.update()


def measure_stride():
    """How far the walk carries a figure per cycle (two steps). The page sets
    walking speed from this so feet don't slide."""
    leg = BASE['hp.L'][2] - BASE['an.L'][2]
    return round(2 * 2 * leg * math.sin(0.42) * 0.9, 3)


# ---------------------------------------------------------------- palette material (Blender side)

def resolve_outfit(outfit):
    """Every region's colour: the defaults, the outfit, and the page's fallbacks
    (trim, badge and vest follow the top, strip follows the vest). The page
    applies the same rules (src/three/people.js), so stills and live agree."""
    o = {**DEFAULT_OUTFIT, **(outfit or {})}
    for k, src in (('trim', 'top'), ('badge', 'top'), ('vest', 'top')):
        o.setdefault(k, o[src])
    o.setdefault('strip', o['vest'])
    o.setdefault('second', o['top'])
    return o


def weave(kind, n=128):
    """One repeat of a cloth's surface, as heights 0..1. people.js draws the same ones."""
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    if kind == 'knit':          # four by four stitches, each a pair of leaning loops
        h = np.zeros((n, n))
        fx, fy = (x * 4) % 1, (y * 4) % 1
        for oy in (-1, 0, 1):
            for side in (-1, 1):
                u = (fx - .5) * side
                v = fy + oy - .5 - (u - .25) * 1.5
                h = np.maximum(h, np.sqrt(np.clip(1 - ((u - .25) / .245) ** 2 - (v / .72) ** 2, 0, 1)))
        return h
    if kind == 'twill':         # cords running up to the right
        return .5 + .5 * np.cos(2 * np.pi * (x * 8 - y * 8)) * (.75 + .25 * np.cos(2 * np.pi * y * 16))
    if kind == 'plain':         # over and under
        a, b = np.cos(2 * np.pi * x * 8), np.cos(2 * np.pi * y * 8)
        return .5 + .25 * (a * (b > 0) + b * (b <= 0)) + .15 * a * b
    r = np.random.default_rng(5)
    k = np.fft.fftfreq(n) * n
    kk = np.hypot(*np.meshgrid(k, k))
    lo, hi = {'fleece': (5, 22), 'grain': (7, 15), 'bead': (18, 26)}[kind]
    f = np.real(np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * (kk > lo) * (kk < hi)))
    return np.clip(.5 + f / (5 * f.std()), 0, 1)


def _image(name):
    im = bpy.data.images.get(name)
    if im is None:
        if name.startswith('weave_'):
            h = weave(name[6:])
            im = bpy.data.images.new(name, *h.shape, float_buffer=True, is_data=True)
            px = np.ones(h.shape + (4,), np.float32)
            px[..., :3] = h[..., None]
            im.pixels.foreach_set(px.ravel())
            im.pack()
        else:
            im = bpy.data.images.load(folk(name))
            im.name = name
            im.colorspace_settings.name = 'Non-Color'
    return im


def palette_material(name, colors: dict):
    """A per-figure material: region code -> colour, stuff -> how rough and what
    weave, the shared pictures for everything finer."""
    colors = resolve_outfit(colors)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N['Principled BSDF']

    def math_(op, *args):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, a in enumerate(args):
            if isinstance(a, (int, float)):
                n.inputs[i].default_value = a
            else:
                L.new(a, n.inputs[i])
        return n.outputs[0]

    def ramp(fac, values):
        n = N.new('ShaderNodeValToRGB')
        n.color_ramp.interpolation = 'CONSTANT'
        e = n.color_ramp.elements
        while len(e) < len(values):
            e.new(.5)
        for i, v in enumerate(values):
            e[i].position = i / 16
            e[i].color = v if isinstance(v, (tuple, list)) else (v, v, v, 1)
        L.new(fac, n.inputs['Fac'])
        return n.outputs['Color']

    attr = N.new('ShaderNodeAttribute')
    attr.attribute_name = 'code'
    sep = N.new('ShaderNodeSeparateColor')
    L.new(attr.outputs['Color'], sep.inputs['Color'])
    code = math_('ROUND', math_('MULTIPLY', sep.outputs['Red'], 255.0))
    region = math_('FLOOR', math_('DIVIDE', code, 16.0))
    stuff = math_('SUBTRACT', code, math_('MULTIPLY', region, 16.0))
    r16, s16 = math_('DIVIDE', math_('ADD', region, .5), 16.0), math_('DIVIDE', math_('ADD', stuff, .5), 16.0)
    base = ramp(r16, [C.lin(colors.get(r, '#888888')) for r in REGIONS])
    tint = sep.outputs['Blue']
    if colors.get('pattern'):           # stripes, or a band across the chest, in a second colour (cast-material.js has the same)
        rest = N.new('ShaderNodeAttribute')
        rest.attribute_name = 'rest'
        z = rest.outputs['Fac']
        near = lambda at, w: math_('LESS_THAN', math_('ABSOLUTE', math_('SUBTRACT', z, at)), w)
        if colors['pattern'] == 'stripes':
            on = math_('LESS_THAN', math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', math_('DIVIDE', z, .046)), .5)), .17)
            on = math_('MULTIPLY', on, near(.7525, .1525))
        else:
            on = math_('MAXIMUM', near(.800, .020), math_('MAXIMUM', near(.838, .0055), near(.762, .0055)))
        on = math_('MULTIPLY', on, math_('COMPARE', region, 3.0, .1))
        mx = N.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        L.new(on, mx.inputs[0])
        L.new(base, mx.inputs[6])
        mx.inputs[7].default_value = C.lin(colors['second'])
        base = mx.outputs[2]

    def mix(fac, a, b, blend='MIX'):
        n = N.new('ShaderNodeMix')
        n.data_type, n.blend_type = 'RGBA', blend
        for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, (int, float, tuple, list)):
                sock.default_value = v
            else:
                L.new(v, sock)
        return n.outputs[2]
    is_ = lambda i: math_('COMPARE', region, float(i), .1)
    # Blush on skin, the iris lighter below, a paler tongue.
    base = mix(math_('MULTIPLY', math_('MULTIPLY', tint, is_(2)), .75), base, mix(1.0, base, (1.0, .50, .46, 1), 'MULTIPLY'))
    lum = N.new('ShaderNodeCombineColor')
    for i in range(3):
        L.new(math_('MULTIPLY', tint, 2.0), lum.inputs[i])
    base = mix(is_(0), base, mix(1.0, base, lum.outputs[0], 'MULTIPLY'))
    base = mix(math_('MULTIPLY', tint, is_(8)), base, C.lin('#d9776c'))
    shade = N.new('ShaderNodeTexImage')
    shade.image = _image('shade.png')
    base = mix(1.0, base, shade.outputs['Color'], 'MULTIPLY')
    L.new(base, bsdf.inputs['Base Color'])
    L.new(ramp(s16, [v[0] for v in STUFF.values()]), bsdf.inputs['Roughness'])
    L.new(math_('COMPARE', stuff, float(list(STUFF).index('metal')), .1), bsdf.inputs['Metallic'])
    glow = math_('COMPARE', stuff, float(list(STUFF).index('glow')), .1)
    L.new(mix(is_(1), C.lin('#9fc4ff'), (1, 1, 1, 1)), bsdf.inputs['Emission Color'])
    L.new(math_('MULTIPLY', glow, .8), bsdf.inputs['Emission Strength'])
    nor = N.new('ShaderNodeTexImage')
    nor.image = _image('normal.png')
    ns = N.new('ShaderNodeSeparateColor')
    nc = N.new('ShaderNodeCombineColor')
    L.new(nor.outputs['Color'], ns.inputs[0])
    L.new(ns.outputs[0], nc.inputs[0])
    L.new(math_('SUBTRACT', 1.0, ns.outputs[1]), nc.inputs[1])       # (the page's v runs down)
    L.new(ns.outputs[2], nc.inputs[2])
    nm = N.new('ShaderNodeNormalMap')
    nm.uv_map = 'UVMap'
    L.new(nc.outputs[0], nm.inputs['Color'])
    # The weave, by what the cloth is.
    at = N.new('ShaderNodeUVMap')
    at.uv_map = 'UVMap'
    height = None
    for i, (_, w, size) in enumerate(STUFF.values()):
        if not w:
            continue
        mp = N.new('ShaderNodeMapping')
        k = float(folk()['metres']) / size
        mp.inputs['Scale'].default_value = (k, k, k)
        t = N.new('ShaderNodeTexImage')
        t.image = _image('weave_' + w)
        L.new(at.outputs[0], mp.inputs[0])
        L.new(mp.outputs[0], t.inputs[0])
        h = math_('MULTIPLY', math_('MULTIPLY', t.outputs[0], size * {'knit': .060, 'plain': .030, 'twill': .024, 'fleece': .045, 'grain': .007, 'bead': .005}[w]), math_('COMPARE', stuff, float(i), .1))
        height = h if height is None else math_('ADD', height, h)
    bp = N.new('ShaderNodeBump')
    bp.inputs['Distance'].default_value = 1.0
    L.new(height, bp.inputs['Height'])
    L.new(nm.outputs[0], bp.inputs['Normal'])
    L.new(bp.outputs[0], bsdf.inputs['Normal'])
    return m


DEFAULT_OUTFIT = {'eyes': '#5b3620', 'white': '#f3efe8', 'skin': C.MAT['skin_a'], 'top': C.MAT['fabric_b'],
                  'bottom': '#2d3340', 'shoes': '#1b1b1e', 'sole': '#d9d4cb', 'hair': C.MAT['hair'],
                  'mouth': '#6b2a27', 'accent': C.AMBER, 'lens': '#15171b', 'belt': '#2e2622'}


# ---------------------------------------------------------------- figures in a scene (stills only)

_CACHE: dict = {}


def _cached(key, make):
    if key not in _CACHE:
        o = make()
        o.hide_render = o.hide_viewport = True
        _CACHE[key] = o
    return _CACHE[key]


def spawn(col, body, outfit, loc, face_deg, clip_name, phase, name, hair='short', attach=()):
    """A posed copy of a body (with its hair and anything it carries) for a
    scene's Cycles still. Never exported with a scene: on the page the same
    figure comes from people.glb, driven by the cast entry in scene.json,
    starting from exactly this pose."""
    src_rig = _cached('rig', lambda: build_rig(col, 'rig_src'))
    body, _, extra = body.partition('+')
    # A hand closes round what it holds.
    on = attachments()
    shut = {on[a][-1] for a in attach if a in gripped()}
    hands = [2 if 'L' in shut else 1, 4 if 'R' in shut else 3] + ([] if extra == 'vest' else [5])
    names = [body] + ([f"vest_{body.split('_')[1]}"] if extra == 'vest' else [])
    rig = src_rig.copy()
    rig.data = src_rig.data.copy()
    rig.animation_data_clear()
    C.link(rig, col)
    rig.hide_render = rig.hide_viewport = False
    mat = palette_material(f'{name}_mat', outfit)

    def put(n, **kw):
        o = piece(n, col, **kw)
        o.data.materials.append(mat)
        o['role'] = 'fig'
        return o
    worn = []
    for n in names:
        b = bind(put(n, hands=hands), rig)
        b.parent = rig
        worn.append(b)
    # Rigid pieces follow their bone: parented to it, keeping their rest place.
    bpy.context.view_layer.update()
    for n in ([f'hair_{hair}'] if hair else []) + [a for a in attach if a in on]:
        o = put(n, bones=False)
        bone = on.get(n, 'head')
        rest = rig.matrix_world @ rig.data.bones[bone].matrix_local
        o.parent = rig
        o.parent_type = 'BONE'
        o.parent_bone = bone
        # A bone parent sits at the bone's tail: undo that to keep the piece put.
        o.matrix_parent_inverse = (rest @ Matrix.Translation((0, rig.data.bones[bone].length, 0))).inverted()
    b = worn[0]
    rig.location = (loc[0], loc[1], 0.0)
    rig.rotation_euler = (0.0, 0.0, math.radians(face_deg))
    pose(rig, clip_name, phase)
    rig['role'] = 'fig'
    b['role'] = 'fig'
    return rig, b
