"""What each plain colour is made of: enamel, rubber, sawn timber (the list and
its look: finishes.json), for the page to show (src/three/finish.js).

A surface carries its finish in the alpha of its colour, which nothing else
uses: 1 for none, else 1 - 4 (3 x finish + grain) / 255, where grain is the
axis (three.js: 0 x, 1 y, 2 z) its grain runs along. A surface under a photo
carries the roughness of its material there instead."""
import json
import os
import re

import bpy
import numpy as np

TABLE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'finishes.json'), encoding='utf-8'))
ORDER = list(TABLE['finishes'])

# By the material's name (its colour and Blender's .001 left off), first match.
NAMES = [(re.compile(p), f) for p, f in (
    # The brass and the walnut of the bases are as they are.
    (r'plate_brass', 'plate'),
    (r'base_|chrome|mirror|glass|lens|lit_|led|neon|screen$|_screen|glow', 'none'),
    (r'van_white|van_stripe|van_plate|clock_face|acrylic|hat_|cooler|dome', 'lacquer'),
    (r'skip_|plant_yellow|plant_steel|tower_yellow|barrow|mixer|ext_stand|fire_', 'worn'),
    (r'locker|service_grey|rack_|hut_trim|cabin_trim|works_navy|trim_navy|cabinet|plate_#|kick_|pillar|archive_door|hoarding_\w*_band|belt_stripe|router', 'enamel'),
    (r'van_seam|van_arch', 'matt'),
    (r'steel_black|van_bumper|cabin_skid|plant_dark$|plant_track|hoarding_post|screen_frame|turntable|trim|rail_\w_steel|shutter', 'powder'),
    (r'scaffold_tube|shore_galv|cam_pole|deck_rail|frame$|galv|rim_steel|\w+_steel$', 'galvanised'),
    (r'steel|alu|brass|metal', 'brushed'),
    (r'tyre|belt_rubber|tub_|rubber', 'rubber'),
    (r'cardboard', 'card'),
    (r'cement_bag|bag_paper|sack', 'kraft'),
    (r'curtain_|velvet|denim|canvas|form_linen', 'linen'),
    (r'cloth|jersey', 'jersey'),
    (r'timber|wood|scaffold_toe|handle|pallet', 'timber'),
    (r'block|roof_felt|road_paint|rubble|stone|render', 'block'),
    (r'soil', 'soil'),
    (r'book|binder|leather', 'leather'),
    (r'^pot', 'clay'),
    (r'^plant|leaf|shrub', 'leaf'),
    (r'paper|ink|receipt|tape|art_|soot', 'matt'),
)]


def of(m):
    """A material's finish, by name, else by how it shines."""
    if m is None:
        return 0
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
    if b is None or b.inputs['Alpha'].default_value < 1 or b.inputs['Emission Strength'].default_value > 0:
        return 0
    name = re.sub(r'(\.\d{3})+$', '', m.name)
    # (plant_dark is a leaf in the shop and the machines' frame on the site.)
    if name == 'plant_dark' and b.inputs['Base Color'].default_value[1] > 1.5 * b.inputs['Base Color'].default_value[0]:
        return ORDER.index('leaf')
    for pattern, f in NAMES:
        if pattern.search(name):
            return ORDER.index(f)
    if b.inputs['Metallic'].default_value > 0.5:
        return ORDER.index('brushed')
    rough = b.inputs['Roughness'].default_value
    return ORDER.index('lacquer' if rough < 0.3 else 'plastic' if rough < 0.62 else 'matt')


GLOW = TABLE['finishes']['lit']['glow']
LIT = ORDER.index('lit')


def lit(b):
    """What a surface that lights itself carries for a colour: its own light,
    as the square root of its share of GLOW (the eye tells faint ones apart
    better, and so do eight bits), which the page shows as it is whatever
    light lies on it. None for one that gives no more than its paint does by
    the light it is in."""
    k = float(b.inputs['Emission Strength'].default_value)
    own = [float(v) * k for v in b.inputs['Emission Color'].default_value[:3]]
    paint = b.inputs['Base Color'].default_value
    bright = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    if k <= 0 or bright(own) < 2 * bright(paint):
        return None
    top = max(1.0, max(own) / GLOW)
    return [(v / top / GLOW) ** 0.5 for v in own]


def grain(me):
    """Per face, the axis of the longest edge of the piece it belongs to (a
    board's length), in three.js axes."""
    n, e = len(me.vertices), len(me.edges)
    ev = np.empty(e * 2, np.int64)
    me.edges.foreach_get('vertices', ev)
    ev = ev.reshape(-1, 2)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    root = np.arange(n)
    while True:         # (the lowest number of each connected piece, spread along its edges)
        low = np.minimum(root[ev[:, 0]], root[ev[:, 1]])
        new = root.copy()
        np.minimum.at(new, ev[:, 0], low)
        np.minimum.at(new, ev[:, 1], low)
        new = new[new]
        if (new == root).all():
            break
        root = new
    d = co[ev[:, 1]] - co[ev[:, 0]]
    length = np.linalg.norm(d, axis=1)
    axis = np.zeros(n, np.int64)
    order = np.argsort(length, kind='stable')      # (the longest last: it is what stays)
    axis[root[ev[order, 0]]] = np.array([0, 2, 1])[np.abs(d[order]).argmax(1)]
    first = np.empty(len(me.polygons), np.int64)
    me.polygons.foreach_get('loop_start', first)
    lv = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get('vertex_index', lv)
    return axis[root[lv[first]]]


def alpha(finish, axis):
    # (What is lit has no grain, and as the last of them no room for one.)
    return 1.0 if not finish else 1 - 4 * (3 * finish + (0 if finish == LIT else axis)) / 255


def mark(me, layer):
    """Write every face's finish into the alpha of a colour layer (per corner)."""
    of_slot = [of(m) for m in me.materials] or [0]
    if not any(of_slot):
        return
    axis = grain(me)
    buf = np.empty(len(layer.data) * 4, np.float32)
    layer.data.foreach_get('color', buf)
    buf = buf.reshape(-1, 4)
    for p in me.polygons:
        f = of_slot[p.material_index] if p.material_index < len(of_slot) else 0
        buf[p.loop_start:p.loop_start + p.loop_total, 3] = alpha(f, int(axis[p.index]))
    layer.data.foreach_set('color', buf.ravel())
