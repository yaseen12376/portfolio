"""Experience's finished pictures of him, on nothing, in the light of the hall: with his mug, his glasses as they steam up, and the glow of the line he sits on.

  blender -b --factory-startup --python exp_him.py -- <act>_wear <out dir> [--range 1-300 | --frames 1,90] [--samples 256] [--skip 1] [--tune key=value,...]      <out>/him/f_0001.png ...

After wear.py and scene_extra.py (the page's camera, cut to clay_exp.py's box; mug, fog). The line itself, the steam and the word behind him are the page's
(src/sections/experience-layers.js). He swings with it there: here he sits on it as it hangs."""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import about_him as AH
import about_room as AR
import case_room as CR
import render_act as RA
from render_act import A, L, arg

LIGHT = dict(key=1.0, eyes=1.0, fill=1.0, hair=1.0, rimR=1.05, rimL=0.65, him=0.55, all=1.0, line=1.0, fly=0.0)      # against the Hero's; him: the hall's own beam over him; line: what he sits on


def turned(pr, n=96):
    pr = np.array(pr, float); a = np.arange(n) / n * 2 * np.pi; v = np.stack([pr[:, :1] * np.cos(a), pr[:, :1] * np.sin(a), np.repeat(pr[:, 1:], n, 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(pr) - 1), np.arange(n), indexing='ij'); k = (j + 1) % n; return v, np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1).reshape(-1, 4)


def mug():
    """The clay one's shape (clay_exp.MUG), rounder: glazed, the unglazed foot a little darker, coffee in it."""
    lip = [(0.0372 + 0.0018 * math.cos(t), 0.0852 + 0.0018 * math.sin(t)) for t in np.linspace(0, np.pi, 9)]; body = [(0.0004, 0.0012), (0.026, 0.0010), (0.0275, 0.0), (0.0305, 0.0), (0.0320, 0.0012), (0.0350, 0.0035), (0.0376, 0.0085), (0.0387, 0.0160), (0.0390, 0.0300), (0.0390, 0.0550), (0.0390, 0.0780)] + lip + [(0.0353, 0.0780), (0.0351, 0.0550), (0.0350, 0.0160), (0.0330, 0.0090), (0.0004, 0.0075)]
    n = L.Nodes('glaze'); co = n.node('TexCoord').outputs['Object']; speck = n.ramp(n.noise(co, 900, 2, 0.5, 0.0), 0.70, 0.78); c = n.mix(n.math('MULTIPLY', speck, 0.35), (0.80, 0.775, 0.73), (0.30, 0.24, 0.19)); glaze = n.surface(n.node('BsdfPrincipled', {'Base Color': c, 'Roughness': 0.28, 'Coat Weight': 0.8, 'Coat Roughness': 0.06, 'Subsurface Weight': 0.12, 'Subsurface Radius': (1.0, 0.8, 0.6), 'Subsurface Scale': 0.003}).outputs[0])
    v, q = turned(body); ob = [L.mesh('mug', v, q, glaze, sub=1)]; a = np.linspace(-0.5 * np.pi, 0.5 * np.pi, 48); mid = np.stack([-0.036 - 0.028 * np.cos(a) ** 0.8, 0 * a, 0.044 + 0.026 * np.sin(a)], 1); t = np.gradient(mid, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); s = np.array([0, 1.0, 0]); o = np.cross(t, s); w = np.arange(20) / 20 * 2 * np.pi; r = 0.0058 * (1 + 0.22 * np.abs(np.linspace(-1, 1, 48)) ** 6)
    v = (mid[:, None] + r[:, None, None] * (0.86 * o[:, None] * np.cos(w)[None, :, None] + 1.12 * s[None, None] * np.sin(w)[None, :, None])).reshape(-1, 3); q = np.array([[i * 20 + j, i * 20 + (j + 1) % 20, (i + 1) * 20 + (j + 1) % 20, (i + 1) * 20 + j] for i in range(47) for j in range(20)]); ob.append(L.mesh('mug.ear', v, q, glaze, sub=1))
    n = L.Nodes('coffee'); coffee = n.surface(n.node('BsdfPrincipled', {'Base Color': (0.030, 0.012, 0.005), 'Roughness': 0.04, 'Specular IOR Level': 0.6}).outputs[0]); v, q = turned([(0.0351, 0.0700), (0.0346, 0.0694), (0.0200, 0.0692), (0.0003, 0.0692)]); ob.append(L.mesh('coffee', v, q, coffee)); return ob


class Fog:
    """What is on his lenses: from the rim to the middle as they steam up, and from the middle as they clear."""

    def __init__(self):
        self.on = []
        for ob in [o for o in bpy.data.objects if o.name.split('.')[0] == 'glasseslens']:
            me = ob.data; old = me.materials[0]; m = len(me.vertices); r = np.repeat(np.linspace(1, 0, 8), m // 8).astype(np.float32); assert len(r) == m, 'the lens is not made as it was'; x = me.attributes.new('out', 'FLOAT', 'POINT'); x.data.foreach_set('value', r)
            n = L.Nodes('misted'); co = n.node('TexCoord').outputs['Object']; v = n.node('Value'); c = n.math('SUBTRACT', 1.45, n.math('MULTIPLY', v.outputs[0], 1.95)); far = n.math('ADD', n.attr('out'), n.math('MULTIPLY', n.math('SUBTRACT', n.noise(co, 34, 3, 0.5, 0.0), 0.5), 0.35)); on = n.node('MapRange', {'Value': far, 'From Min': n.math('SUBTRACT', c, 0.40), 'From Max': c}, interpolation_type='SMOOTHERSTEP').outputs[0]
            # Fine drops: white where light falls on them from either side, and a little of what is behind.
            white = n.node('MixShader', {0: 0.42, 1: n.node('BsdfDiffuse', {'Color': (0.88, 0.89, 0.93)}).outputs[0], 2: n.node('BsdfTranslucent', {'Color': (0.90, 0.90, 0.93)}).outputs[0]}).outputs[0]; lp = n.node('LightPath'); fr = n.node('Fresnel', {'IOR': 1.36}).outputs[0]; cam = n.math('MULTIPLY', fr, n.math('MULTIPLY', lp.outputs['Is Camera Ray'], 0.55)); clear = n.node('MixShader', {0: cam, 1: n.node('BsdfTransparent').outputs[0], 2: n.node('BsdfGlossy', {'Roughness': 0.0}).outputs[0]}).outputs[0]
            self.on.append((ob, old, n.surface(n.node('MixShader', {0: n.math('MULTIPLY', on, 0.93), 1: clear, 2: white}).outputs[0]), v))

    def at(self, w):
        for ob, old, misted, v in self.on:
            ob.data.materials[0] = misted if w > 0.003 else old; v.outputs[0].default_value = float(w)


def thin(k):
    """His single loose hairs, thinner: over the big white letters they stand out like scratches."""
    if k < 1:
        for o in bpy.data.objects:
            if o.name.split('.')[0] == 'fly':
                a = o.data.attributes.get('radius'); r = np.empty(len(a.data), np.float32); a.data.foreach_get('value', r); a.data.foreach_set('value', r * k); o.data.update_tag(); o.hide_render = k <= 0
    return True


def main():
    t0 = time.time(); path = os.path.abspath(A[0]); act = RA.Act(path); s, F = act.sc, act.info['frames']; out = os.path.abspath(A[1]); r = bpy.context.scene.render; assert str(s['view']) == 'line', 'run scene_extra.py on the act first'
    W, Hh = (int(x) for x in s['size']); many = int(arg('--samples', 256)); L.cycles(dict(samples=many, res=f'{W}x{Hh}')); r.use_persistent_data = False; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.film_transparent = True
    li = dict(LIGHT); li.update({k: float(v) for k, v in (x.split('=') for x in arg('--tune', '').split(',') if x)}); bpy.data.objects['sweep'].hide_render = True; cup, fog = mug(), Fog(); his = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVES') and o.name != 'sweep']
    a, b = map(int, arg('--range', f'1-{F}').split('-')); frames = [int(x) for x in arg('--frames', '').split(',') if x] or list(range(a, b + 1)); AH.lids()
    room, keep = CR.hall(float(s['floor']) - 0.12)      # (his feet hang: the floor is further down)
    for o in room.set + room.front:
        o.visible_camera = False
    [setattr(o, 'hide_render', True) for o in room.set if AR.kind(o) == 'shaft']; room.light(left=0.0, him=li['him'])
    on = bpy.data.collections.new('on him'); [on.objects.link(o) for o in his]; film = {}
    for o, _ in act.lamps:
        if o.type == 'LIGHT':
            k = o.name.split('.')[0]; o.light_linking.receiver_collection = on; film[o] = o.data.energy * li.get(k, 1.0) * li['all']; o.visible_glossy = k != 'fill'
    # The line: a thin light under him, from side to side.
    p, x = np.array(s['line_at'], float), np.array(s['line_along'], float); n = L.Nodes('line'); glow = n.surface(n.node('Emission', {'Color': (0.56, 0.42, 1.0), 'Strength': 26.0 * li['line']}).outputs[0]); up = np.array([0, 0, 1.0]); o_ = np.cross(x, up); w = np.arange(8) / 8 * 2 * np.pi; ends = np.stack([p + x * d for d in (-1.6, 1.6)]); v = (ends[:, None] + 0.0014 * (up * np.cos(w)[:, None] + o_ * np.sin(w)[:, None])[None]).reshape(-1, 3); line = L.mesh('line', v, np.array([[j, (j + 1) % 8, 8 + (j + 1) % 8, 8 + j] for j in range(8)]), glow); line.visible_camera = False
    cd = act.cam.data; cd.sensor_height = 24; cd.lens = float(s['lens']); ax = s['axis']; cd.shift_x = (0.5 - float(ax[0])) * W / Hh; cd.shift_y = -(0.5 - float(ax[1])); cd.dof.use_dof = False; print(f'LOADED {time.time() - t0:.1f}s {W}x{Hh} light {li}', flush=True)
    thinned = False
    for f in frames:
        to = os.path.join(out, 'him', f'f_{f:04d}.png')
        if '--skip' in A and os.path.exists(to):
            continue
        act.at(f - 1); thinned = thinned or thin(li['fly']); fog.at(s['fog'][f - 1]); M = Matrix(s['mug'][f - 1].tolist())
        for o in cup:
            o.matrix_world = M
        for o, e in film.items():
            o.data.energy = e
        os.makedirs(os.path.dirname(to), exist_ok=True); t1 = time.time(); r.filepath = to; bpy.ops.render.render(write_still=True); print(f'FRAME {f} him {time.time() - t1:.1f}s', flush=True)


if __name__ == '__main__':
    main()
