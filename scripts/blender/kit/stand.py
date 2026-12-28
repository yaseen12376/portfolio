"""
What the page's three models share: the walnut base with its brass and its
three plates, the camera he was drawn with, and evening light.

He stands behind each as an architect does (src/sections/work-cameo.js), so each
has one camera with him and the hall, and a flat roof under his hand. Where all
of that is comes from scripts/blender/character/anim/acts/work_set.py --write:
src/three/scenes/<name>-stand.json.
"""

from __future__ import annotations

import json
import math
import os

import common as C
from kit import geo, plinth, walnut

SCENES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'src', 'three', 'scenes')


def load(name):
    with open(os.path.join(SCENES, f'{name}-stand.json')) as f:
        return json.load(f)


def camera(st, sc):
    """The page's own view of it: level, over his head, its lens shifted down."""
    (ex, ey, ez), (ax, ay, az), (w, h), (cx, cy) = (st[k] for k in ('eye', 'ahead', 'size', 'axis'))
    cam = C.camera(sc, (ex, -ez, ey), (ex + ax, -(ez + az), ey + ay), fov_deg=30)
    big = max(w, h)
    cam.data.sensor_fit, cam.data.sensor_width = 'AUTO', 36
    cam.data.lens = 36 * st['lens'] / big
    cam.data.shift_x, cam.data.shift_y = (w / 2 - cx) / big, (cy - h / 2) / big
    cam.data.dof.use_dof = False
    return cam


def dusk(hex_, by):
    """A colour as it is at evening: multiplied (in light, not in code values)."""
    f = lambda v: 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    return '#' + ''.join(f'{round(255 * max(0.0, min(1.0, f(v * k)))):02x}' for v, k in zip(C.lin(hex_)[:3], by))


def loft(st, name, rows, col, material, scale=None):
    """Rounded rectangles over each other, from below: [(grown by, z)]. scale: the metres its photo covers, along and up; it runs round the corners in one piece, as a veneer does, and meets itself."""
    w, d = st['base']['floor']
    rings = [[(x, y, z) for x, y in plinth.rounded_rect(w, d, 0.42, seg=14, inset=-g)] for g, z in rows]
    n = len(rings[0])
    o = geo.mesh(name, [p for r in rings for p in r], [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rows) - 1) for i in range(n)], col, material, smooth=True)
    if scale:
        ring = rings[-1]
        round_ = [0.0]
        for i in range(n):
            round_.append(round_[-1] + math.dist(ring[i], ring[(i + 1) % n]))
        up = [0.0]
        for (g0, z0), (g1, z1) in zip(rows, rows[1:]):
            up.append(up[-1] + math.hypot(g1 - g0, z1 - z0))
        long = round_[n] / round(round_[n] / scale[0])
        at = {}
        for k in range(len(rows)):
            for i in range(n):
                at[k * n + i] = (round_[i] / long, up[k] / scale[1])
        uv = o.data.uv_layers.get('UVMap') or o.data.uv_layers.new(name='UVMap')
        for p in o.data.polygons:
            seam = {o.data.loops[li].vertex_index % n for li in p.loop_indices} == {0, n - 1}
            for li in p.loop_indices:
                v = o.data.loops[li].vertex_index
                uv.data[li].uv = (round_[n] / long, at[v][1]) if seam and v % n == 0 else at[v]
        o['own_uv'] = True
    return o


def by_uv(m):
    """The photo laid by the shape's own UVs (loft() above), as the page lays it, and not projected onto it from six sides: the stills show the wood that then comes to life."""
    nt = m.node_tree
    for img in [x for x in nt.nodes if x.type == 'TEX_IMAGE']:
        uv = nt.nodes.new('ShaderNodeUVMap')
        uv.uv_map = 'UVMap'
        img.projection = 'FLAT'
        nt.links.new(uv.outputs['UV'], img.inputs['Vector'])
    return m


def base(st, col):
    """The walnut base with its brass, and on its front three plates: the page writes on them (src/styles/work-layers.css) and they are its buttons."""
    b = st['base']
    h, g = b['down'], b['grown']
    s = g / 0.34      # (the store's measures; a model drawn smaller has them larger, and all three have one size on the page)
    wood = by_uv(geo.textured('base_walnut', walnut.ready(geo, os.path.join(C.BUILD, '..', 'assets')), tint='#6a412a', rough=0.34, scale=6.0))
    brass = geo.pbr('base_brass', '#e6bb73', rough=0.24, metal=1.0)
    up = lambda *rows: [(o * s, -h + z * s if below else z * s) for below, o, z in rows]
    parts = [
        loft(st, 'base_foot', up((1, 0.05, 0), (1, 0.05, 0.2)), col, geo.mat('trim', rough=0.8)),
        loft(st, 'base_wood', up((1, 0.24, 0.16), (1, 0.31, 0.20), (1, 0.34, 0.28), (0, 0.34, -0.42), (0, 0.325, -0.36), (0, 0.29, -0.30), (0, 0.24, -0.24), (0, 0.18, -0.20), (0, 0.05, -0.18)), col, wood, scale=(6.0 * s, 1.5 * s)),
        loft(st, 'base_line', up((1, 0.32, 0.225), (1, 0.375, 0.235), (1, 0.375, 0.295), (1, 0.32, 0.305)), col, brass),
        loft(st, 'base_bead', up((0, 0.10, -0.17), (0, 0.145, -0.155), (0, 0.16, -0.13), (0, 0.16, -0.06), (0, 0.145, -0.035), (0, 0.10, -0.02), (0, -0.06, -0.02)), col, brass),
    ]
    lo, hi = b['plates']['y']
    for i, (x0, x1) in enumerate(b['plates']['x']):
        parts.append(geo.box(f'base_plate_{i}', (x1 - x0, 0.03, hi - lo), ((x0 + x1) / 2, -b['plates']['z'] + 0.015, lo), col=col, material=geo.pbr('plate_brass', '#d9bf94', rough=0.5, metal=0.45), bev=0.012))
    for p in parts:
        geo.tag(p, 'set', bake='plinth')
    return {'bottom': -h, 'front': -b['plates']['z'], 'width': b['floor'][0] + 2 * g, 'depth': b['floor'][1] + 2 * g}


def slab(st, w, d, radius, col, floor):
    """The model's own ground, on the base."""
    o = geo.extrude('plinth_top', plinth.rounded_rect(w, d, radius), 0.05, -0.05, col, floor, bev=0.006, caps='top')
    geo.tag(o, 'set', bake='plinth')
    return base(st, col)


def lamps(st, power=1.7):
    """`lamp(name, at, to, watts, size, colour)`, and the three that light the base and the front of every model alike. The page's world is turned over for a model at its left."""
    m = -1 if st.get('mirror') else 1
    k = (st['base']['grown'] / 0.34) ** 2      # (a larger model is as far away in its own metres as it is larger)
    s = math.sqrt(k)
    lamp = lambda name, at, to, watts, size, colour: C.area_light(name, at, to, watts * power, size=size, color=colour)
    p = lambda x, y, z: (m * x * s, y * s, z * s)
    lamp('base', p(0.0, -10.5, 1.2), p(0, -4.2, -0.9), 260 * k, 5.0 * s, '#ffeeda')
    lamp('base_end', p(12.5, -4.0, 1.0), p(5.9, 0, -0.9), 120 * k, 4.0 * s, '#c9b6ff')
    lamp('front', p(6.0, -9.0, 4.0), p(1, -2, 0.5), 300 * k, 4.0 * s, '#ffeee4')
    over = lamp('over', p(-3.0, -7.0, 8.0), p(0, 0, 0), 420 * k, 5.0 * s, '#e6dcff')
    return lamp, over
