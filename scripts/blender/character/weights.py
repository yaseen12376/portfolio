"""Which bone moves which point, for both base bodies (Blender's heat weights on a plain skeleton).
  blender -b --factory-startup --python weights.py      writes build/3d/character/base/rig_<S|R>.npz"""
import os

import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
B = os.path.join(ROOT, 'build', '3d', 'character', 'base')
# Joints on his left; the right side mirrors them.
J = {
    'S': dict(cx=-0.2703434, file='GEO-body_male_stylized', hip=(0.085, 0.000, 0.860), knee=(0.108, -0.004, 0.490), ankle=(0.112, 0.022, 0.095), toe=(0.140, -0.120, 0.030),
              shoulder=(0.172, 0.036, 1.372), elbow=(0.300, 0.040, 1.130), wrist=(0.386, 0.006, 0.940), tip=(0.405, -0.005, 0.760),
              pelvis=(0, 0.010, 0.880), waist=(0, -0.010, 1.060), chest=(0, 0.000, 1.230), neck=(0, 0.035, 1.430), head=(0, 0.000, 1.540), top=(0, 0, 1.780), clav=(0.030, 0.010, 1.390)),
    'R': dict(cx=-2.264319, file='GEO-body_male_realistic', hip=(0.095, 0.005, 0.860), knee=(0.152, 0.020, 0.465), ankle=(0.182, 0.062, 0.080), toe=(0.225, -0.060, 0.030),
              shoulder=(0.165, 0.030, 1.335), elbow=(0.290, 0.025, 1.075), wrist=(0.372, -0.060, 0.880), tip=(0.430, -0.110, 0.720),
              pelvis=(0, 0.015, 0.880), waist=(0, -0.005, 1.030), chest=(0, 0.000, 1.190), neck=(0, 0.030, 1.390), head=(0, -0.020, 1.500), top=(0, -0.02, 1.680), clav=(0.030, 0.005, 1.350)),
}
BONES = [('pelvis', 'pelvis', 'waist'), ('waist', 'waist', 'chest'), ('chest', 'chest', 'neck'), ('neck', 'neck', 'head'), ('head', 'head', 'top')]
SIDE = [('clav', 'clav', 'shoulder', 'chest'), ('uparm', 'shoulder', 'elbow', 'clav'), ('loarm', 'elbow', 'wrist', 'uparm'), ('hand', 'wrist', 'tip', 'loarm'),
        ('thigh', 'hip', 'knee', 'pelvis'), ('shin', 'knee', 'ankle', 'thigh'), ('foot', 'ankle', 'toe', 'shin')]

for key, j in J.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = np.load(os.path.join(B, j['file'] + '.npz'))
    v = d['v'].astype(np.float64) - [j['cx'], 0, 0]
    me = bpy.data.meshes.new('m')
    me.from_pydata(v.tolist(), [], [d['li'][a:a + n].tolist() for a, n in zip(d['ls'], d['lt'])])
    ob = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(ob)
    ar = bpy.data.objects.new('a', bpy.data.armatures.new('a')); bpy.context.scene.collection.objects.link(ar)
    bpy.context.view_layer.objects.active = ar
    bpy.ops.object.mode_set(mode='EDIT')
    eb = ar.data.edit_bones
    pre = None
    for n, a, b in BONES:
        e = eb.new(n); e.head, e.tail = Vector(j[a]), Vector(j[b]); e.parent = pre and eb[pre]; pre = n
    for s, sg in (('L', 1), ('R', -1)):
        for n, a, b, p in SIDE:
            e = eb.new(f'{n}.{s}'); e.head = Vector(j[a]) * Vector((sg, 1, 1)) if False else Vector((j[a][0] * sg, *j[a][1:])); e.tail = Vector((j[b][0] * sg, *j[b][1:]))
            e.parent = eb[p if p in eb else f'{p}.{s}']
    bpy.ops.object.mode_set(mode='OBJECT')
    ob.select_set(True); ar.select_set(True)
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    names = [g.name for g in ob.vertex_groups]
    W = np.zeros((len(v), len(names)), np.float32)
    for i, vt in enumerate(me.vertices):
        for g in vt.groups:
            W[i, g.group] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    np.savez(os.path.join(B, f'rig_{key}.npz'), W=W, names=names, v=v, li=d['li'], ls=d['ls'], lt=d['lt'], uv=d['uv'], **{f'j_{k}': np.array(x) for k, x in j.items() if k not in ('cx', 'file')})
    print('BODY', key, names, 'unweighted', int((W.sum(1) < 0.5).sum()))
