"""Finished stills of the key poses, him alone.   blender -b --factory-startup --python pose_render.py -- <poses_wear> <out dir> <props dir> [--only id,id] [--samples 96] [--scale 1]"""
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_act as RA
from render_act import A, L, arg, flat


def shape(name, v, f, mat, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, x)) for x in v], [], [tuple(map(int, x)) for x in f]); me.polygons.foreach_set('use_smooth', [True] * len(f)); me.materials.append(mat)
    if uv is not None:
        l = me.uv_layers.new(); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); l.data.foreach_set('uv', np.asarray(uv, np.float32)[li].ravel())
    ob = L.link(bpy.data.objects.new(name, me)); return ob


def tube(path, r, n=20, closed=False):
    """Round pipe along points."""
    P = np.asarray(path, float); T = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); u = np.cross(T[0], [0.3, 0.2, 0.9]); u /= np.linalg.norm(u); v, f = [], []; r = np.broadcast_to(r, len(P))
    for i in range(len(P)):
        u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u); a = np.arange(n) / n * 2 * np.pi; v.append(P[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    m = len(P)
    for i in range(m if closed else m - 1):
        for k in range(n):
            f.append((i * n + k, i * n + (k + 1) % n, (i + 1) % m * n + (k + 1) % n, (i + 1) % m * n + k))
    if not closed:
        f += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    return np.concatenate(v), f


def turned(prof, n=48):
    """A turned shape from its profile (r, z)."""
    a = np.arange(n) / n * 2 * np.pi; v = np.array([[r * np.cos(t), r * np.sin(t), z] for r, z in prof for t in a]); return v, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(prof) - 1) for k in range(n)]


def things(lst, tex):
    obs = []
    for t in lst:
        M = Matrix(t['M']); new = []
        if t['kind'] == 'mug':
            china = flat('china', (0.80, 0.78, 0.74), 0.22, 0.10, 0.6); coffee = flat('coffee', (0.035, 0.014, 0.006), 0.12)
            pr = [(0.0005, 0.0), (0.030, 0.0), (0.0365, 0.003), (0.0385, 0.012), (0.0390, 0.082), (0.0380, 0.0865), (0.0365, 0.0868), (0.0352, 0.082), (0.0345, 0.012), (0.0005, 0.008)]; new.append(shape('mug', *turned(pr), china)); a = np.linspace(-0.5 * np.pi, 0.5 * np.pi, 24); new.append(shape('ear', *tube(np.stack([-0.036 - 0.028 * np.cos(a) ** 0.8, 0 * a, 0.044 + 0.026 * np.sin(a)], 1), 0.0058), china)); new.append(shape('coffee', *turned([(0.0005, 0.076), (0.0353, 0.076)]), coffee))
        if t['kind'] == 'glass':
            steel = flat('steel', (0.62, 0.63, 0.67), 0.22); steel.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 1; dark = flat('grip', (0.03, 0.03, 0.035), 0.4, coat=0.4); lens = flat('lens', (0.02, 0.022, 0.035), 0.05, coat=1.0); lens.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.55; ln = t['length']; h = 0.080
            new.append(shape('grip', *tube([(0, y, 0) for y in np.linspace(-0.055, 0.050, 12)], 0.0100 * np.array([0.7, 0.95, 1, 1, 1, 1, 1, 1, 1, 0.95, 0.85, 0.75])), dark)); new.append(shape('rod', *tube([(0, y, 0) for y in np.linspace(0.045, 0.045 + ln, 12)], 0.0052), steel)); a = np.linspace(0, 2 * np.pi, 97)[:-1]; q = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.42, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.42], 1) * h; c = 0.045 + ln + h
            ring = np.stack([q[:, 0], q[:, 1] + c, 0 * a], 1); new.append(shape('ring', *tube(ring, 0.0070, 14, True), steel)); new.append(shape('lens', np.concatenate([ring, [[0, c, 0.004]]]), [(i, (i + 1) % 96, 96) for i in range(96)], lens))
        if t['kind'] == 'paper':
            m = bpy.data.materials.new('paper'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.7; im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(tex); geo = nt.nodes.new('ShaderNodeNewGeometry'); mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; nt.links.new(geo.outputs['Backfacing'], mix.inputs[0]); nt.links.new(im.outputs['Color'], mix.inputs[6]); mix.inputs[7].default_value = (0.80, 0.79, 0.77, 1); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
            w, h = 0.200, 0.283; U, Vv = np.meshgrid(np.linspace(0, 1, 25), np.linspace(0, 1, 33)); way = t['way']
            if way == 'floor':      # the near edge comes up with his fingers, the rest still lies
                g = np.linspace(0, 0.40, 400); c = t['lift'] * np.clip(1 - g / 0.17, 0, 1) ** 2; al = np.concatenate([[0], np.cumsum(np.hypot(np.diff(g), np.diff(c)))]); x = np.interp(U * h, al, g); y = (Vv - 0.5) * w; z = np.interp(U * h, al, c); P = np.stack([x, y, z], -1); uv = np.stack([Vv, 1 - U], -1)
            else:
                x = (U - 0.5) * w; y = (Vv - 0.5) * h; z = 0.10 * w * np.cos((U - 0.5) * np.pi) * -1 + (0.05 * h * np.sin(Vv * np.pi * 1.2) if way == 'flying' else 0); P = np.stack([x, y, z], -1); uv = np.stack([U, Vv], -1)
            k = np.arange(33 * 25).reshape(33, 25); f = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4); new.append(shape('sheet', P.reshape(-1, 3), f, m, uv.reshape(-1, 2)))
        for o in new:
            o.matrix_world = M
        obs += new
    return obs


def main():
    act = RA.Act(os.path.abspath(A[0])); out = os.path.abspath(A[1]); os.makedirs(out, exist_ok=True); pr = json.load(open(os.path.join(A[2], 'props.json'))); L.cycles(dict(samples=arg('--samples', 96), res='1440x900')); sc = bpy.context.scene; r = sc.render; r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.resolution_percentage = int(100 * float(arg('--scale', 1))); bpy.data.objects['sweep'].hide_render = True
    tex = os.path.join(A[2], 'paper.png'); only = [x for x in arg('--only', '').split(',') if x]
    for i, id in enumerate(pr['ids']):
        if only and not any(id.startswith(x) for x in only):
            continue
        act.at(i); obs = things(pr['things'].get(id, []), tex); bpy.context.view_layer.update(); r.filepath = os.path.join(out, id + '.png'); bpy.ops.render.render(write_still=True); print('POSE', id, flush=True)
        for o in obs:
            bpy.data.objects.remove(o)


if __name__ == '__main__':
    main()
