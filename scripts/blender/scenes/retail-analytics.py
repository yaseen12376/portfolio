"""
01 Retail Analytics: a high-street store, boxed (v2).

A cut-away store on a street corner, big enough that every feature of the
platform (Buttons/README.md) has a district of its own, seen from the home
view, with aisles people can pass in:

  - the street and the entrance: automatic double doors, the entrance camera's
    counting line just inside, a perimeter camera on the facade; passers-by on
    the pavement who never go in (and are never counted)
  - the shop floor: two garment rails people can move, two display tables, a
    window display: browsing, heatmaps, journeys
  - the fitting rooms: three booths whose curtains draw shut (dwell, loitering,
    and a person the camera can't see whose ID is kept)
  - the denim wall
  - the checkout: the till, a four-place queue lane: POS matching, parties
  - back of house, behind a low partition: the manager's glass office (the live
    dashboard on the desk monitor, facing out), the staff and stock room with
    the badge reader at its door (consent), and a service door to the alley
  - six cameras, one per role: entrance, checkout, floor, stockroom,
    staff_only, perimeter

People only come and go through two places the camera can't see: the passage
through the next building (the arcade) and the alley behind the store.

Coordinates: Blender, metres, Z up. The open front of the store faces -Y (the
camera side), the shopfront runs along +X with the street beyond it.
"""

from __future__ import annotations

import math

import common as C
from kit import geo, plinth, props, retail as R, stand
from kit.stand import dusk

W, D = 11.4, 7.6
HW, HD = W / 2, D / 2
WALL_H = 2.4
LEFT_X = -HW + 0.24          # the left wall's centre line
BACK_Y = 2.9                 # the store's back wall; the service alley is behind it
FRONT_X = 3.2                # the shopfront line; the street is beyond it
FRONT_Y = -HD + 0.1          # the open front edge of the floor
DOOR = (-0.7, 0.9)           # the double doors' opening, along Y (south of the stock room)
CUT = 0.9                    # the shopfront glazing is cut away at this height, as a model's is
DOOR_H = 1.5                 # and the doorway, a little higher, so the doors still read as doors
PART_Y = 1.1                 # the back-of-house partition
PART_H = 1.45
OFFICE_X = (0.0, 1.3)        # the manager's office, x range
STAFF_DOOR = (1.6, 2.5)      # the staff and stock room's door in the partition, x range (0.9 m: two can pass at a squeeze)
SERVICE = (1.8, 2.7)         # the service door in the back wall, x range
# Where the model stands on the page, and the size of its walnut base (written by scripts/blender/character/anim/acts/work_set.py: he stands behind it).
STAND = stand.load('retail')
TILL = (-4.55, -1.3)         # the counter's centre
QUEUE_Y = -2.8
ROPE_Y = -2.2
ARCH = (3.6, 4.8)            # the arcade passage through the next building, x range
BLOCK_Y = 2.2                # the next building's south face
LOBBY_Y = 2.72               # inside it, where the lobby beside the passage begins

META = {
    'id': 'retail-analytics',
    'label': '01 / RETAIL ANALYTICS',
    'plinth': {'w': W, 'd': D, 'radius': 0.3},
    'view': {'yaw': 30, 'pitch': 24, 'fov': 24, 'margin': 1.03},
    'post': {'focus': 0.5, 'band': 0.24, 'ramp': 0.34, 'bloom': 0.08, 'bloomThreshold': 1.0, 'sat': 0.94, 'vignette': 0.28,
             'case': {'band': 0.34, 'ramp': 0.4, 'blurAmount': 0.55}},
    'lightmap': 4096,
    'tiled': True,
    'world': ('#2a2348', 0.55),      # the hall it stands in, at evening
    'kicker': False,
    'nav_start': 'in_in',
    'hall': True,
}


def face_to(at, target):
    """Cast 'face' degrees for a figure at `at` looking at `target` (it faces -Y at 0)."""
    return math.degrees(math.atan2(target[0] - at[0], -(target[1] - at[1])))


def placed(obj, center, rot_deg, col):
    """Put a piece built around its own local offset at `center`, turned by
    `rot_deg` about Z (its local offset turns with it)."""
    a = math.radians(rot_deg)
    x, y, z = obj.location
    obj.location = (center[0] + x * math.cos(a) - y * math.sin(a), center[1] + x * math.sin(a) + y * math.cos(a), z + (center[2] if len(center) > 2 else 0))
    obj.rotation_euler = (0, 0, a)
    C.move_to(obj, col)
    return obj


def stand_camera(sc):
    return stand.camera(STAND, sc)


def lights(sc):
    """Evening: the shop's own warm lamps, violet from the hall over the street, and a soft light on the base's front."""
    warm, P = '#ffe2bc', 1.7
    lamp = lambda name, at, to, power, size, color: C.area_light(name, at, to, power * P, size=size, color=color)
    for i, (x, y, p) in enumerate(((-3.9, 1.9, 75), (-1.2, 1.9, 70), (-1.0, -0.2, 80), (1.0, -0.9, 80), (-3.2, -1.8, 80),
                                   (2.6, -2.6, 60), (0.65, 2.0, 45), (2.3, 2.0, 45), (2.6, 0.5, 60))):
        lamp(f'track{i}', (x, y, 2.9), (x, y, 0), 1.25 * p, 0.55, warm)
    for i in range(11):
        lamp(f'wash{i}', (-5.0 + i * 0.78, 2.3, 2.3), (-5.0 + i * 0.78, 2.86, 1.0), 9, 0.25, warm)
    lamp('street', (4.6, -1.2, 3.4), (4.6, -1.2, 0), 60, 1.2, '#dac4ff')
    lamp('street_lamp', (4.9, -0.8, 2.6), (4.7, -0.9, 0), 45, 0.4, '#ffdcaa')
    lamp('arcade_lamp', (4.2, 2.6, 2.05), (4.2, 2.2, 0), 22, 0.3, '#ffdaaa')
    lamp('base', (0.0, -10.5, 1.2), (0, -4.2, -0.9), 260, 5.0, '#ffeeda')
    lamp('base_end', (12.5, -4.0, 1.0), (5.9, 0, -0.9), 120, 4.0, '#c9b6ff')
    lamp('front', (6.0, -9.0, 4.0), (1, -2, 0.5), 300, 4.0, '#ffeee4')
    return lamp('over', (-3.0, -7.0, 8.0), (0, 0, 0), 420, 5.0, '#e6dcff')


def build(col):
    P = META['plinth']
    floor = geo.textured('parquet', 'herringbone_parquet', tint=dusk('#c2a88a', (0.50, 0.43, 0.40)), rough=0.3, scale=1.0)
    slab = geo.extrude('plinth_top', plinth.rounded_rect(W, D, P['radius']), 0.05, -0.05, col, floor, bev=0.006, caps='top')
    geo.tag(slab, 'set', bake='plinth')
    base = stand.base(STAND, col)

    wall = geo.textured('wall', 'plastered_wall_03', tint=dusk('#e9e6e0', (0.45, 0.405, 0.50)), rough=0.85, scale=0.45, strength=0.8)
    accent = geo.textured('wall_accent', 'painted_plaster_wall', tint=dusk('#5e6b5c', (0.70, 0.52, 1.25)), rough=0.85, scale=0.6, strength=0.6)
    trim = geo.mat('trim', rough=0.5)
    steel = R.steel()
    rnd = C.Rand(11)

    # ------------------------------------------------------------ shell
    geo.box('wall_back_a', (SERVICE[0] - LEFT_X + 0.04, 0.08, WALL_H), ((LEFT_X - 0.04 + SERVICE[0]) / 2, BACK_Y, 0), col=col, material=wall, bev=0.01)
    geo.box('wall_back_b', (FRONT_X + 0.04 - SERVICE[1], 0.08, WALL_H), ((SERVICE[1] + FRONT_X + 0.04) / 2, BACK_Y, 0), col=col, material=wall, bev=0.01)
    geo.box('wall_back_lintel', (SERVICE[1] - SERVICE[0], 0.08, WALL_H - 2.15), (sum(SERVICE) / 2, BACK_Y, 2.15), col=col, material=wall, bev=0.01)
    geo.box('wall_left', (0.08, BACK_Y - FRONT_Y, WALL_H), (LEFT_X, (BACK_Y + FRONT_Y) / 2, 0), col=col, material=wall, bev=0.01)
    geo.box('wall_accent', (2.4, 0.01, WALL_H - 0.3), (-1.2, BACK_Y - 0.045, 0.1), col=col, material=accent, bev=0)
    geo.box('skirt_back', (FRONT_X - LEFT_X - 0.1, 0.02, 0.1), ((FRONT_X + LEFT_X) / 2, BACK_Y - 0.05, 0), col=col, material=trim, bev=0.003)
    geo.box('skirt_left', (0.02, BACK_Y - FRONT_Y - 0.1, 0.1), (LEFT_X + 0.05, (BACK_Y + FRONT_Y) / 2, 0), col=col, material=trim, bev=0.003)
    # Track lighting along the tops of the walls.
    geo.box('track_back', (FRONT_X - LEFT_X - 0.4, 0.05, 0.04), ((FRONT_X + LEFT_X) / 2, BACK_Y - 0.3, WALL_H - 0.08), col=col, material=steel, bev=0.004)
    geo.box('track_left', (0.05, BACK_Y - FRONT_Y - 0.6, 0.04), (LEFT_X + 0.3, (BACK_Y + FRONT_Y) / 2, WALL_H - 0.08), col=col, material=steel, bev=0.004)
    for i in range(11):
        x = LEFT_X + 0.6 + i * 0.78
        geo.cyl(f'spot_b{i}', 0.035, 0.1, (x, BACK_Y - 0.3, WALL_H - 0.19), rot=(20, 0, 0), col=col, material=steel, verts=14, bev=0.004)
    for i in range(7):
        y = FRONT_Y + 0.6 + i * 0.85
        geo.cyl(f'spot_l{i}', 0.035, 0.1, (LEFT_X + 0.3, y, WALL_H - 0.19), rot=(0, -20, 0), col=col, material=steel, verts=14, bev=0.004)

    # ------------------------------------------------------------ the shopfront
    y0, y1 = FRONT_Y + 0.02, BACK_Y + 0.04
    geo.box('sill_a', (0.14, DOOR[0] - y0, 0.12), (FRONT_X, (y0 + DOOR[0]) / 2, 0), col=col, material=steel, bev=0.006)
    geo.box('sill_b', (0.14, y1 - DOOR[1], 0.12), (FRONT_X, (DOOR[1] + y1) / 2, 0), col=col, material=steel, bev=0.006)
    south = [y0 + 0.02, -2.4, -1.55, DOOR[0] - 0.14]
    north = [DOOR[1] + 0.14, 1.95, y1 - 0.02]
    for y in south + north:
        geo.box(f'mullion_{y:.2f}', (0.05, 0.05, CUT), (FRONT_X, y, 0), col=col, material=steel, bev=0.004)
    for i, (a_, b_) in enumerate(((y0, DOOR[0] - 0.12), (DOOR[1] + 0.12, y1))):
        geo.box(f'cut_rail_{i}', (0.07, b_ - a_ - 0.02, 0.04), (FRONT_X, (a_ + b_) / 2, CUT), col=col, material=steel, bev=0.004)
    glass = geo.pbr('shop_glass', '#b9d3dc', rough=0.05, alpha=0.2)
    for side in (south, north):
        for i in range(len(side) - 1):
            a_, b_ = side[i] + 0.03, side[i + 1] - 0.03
            geo.box(f'pane_{a_:.2f}', (0.012, b_ - a_, CUT - 0.13), (FRONT_X, (a_ + b_) / 2, 0.12), col=col, material=glass, bev=0, role='prop')
    # The doorway, cut away like the glazing (a model's shopfront): posts, the
    # automatic doors, the shutter's housing over them, and the shop's name on
    # a blade sign standing out from the facade, where the camera can read it.
    for y in (DOOR[0] - 0.08, DOOR[1] + 0.08):
        geo.box(f'portal_{y:.2f}', (0.14, 0.12, DOOR_H + 0.1), (FRONT_X, y, 0), col=col, material=steel, bev=0.008)
    for leaf in R.sliding_door('door', w=DOOR[1] - DOOR[0], h=DOOR_H - 0.02):
        placed(leaf, (FRONT_X + 0.02, sum(DOOR) / 2, 0.02), 90, col)
    housing, shutter = R.roller_shutter('shutter', w=DOOR[1] - DOOR[0] + 0.12, h=DOOR_H - 0.02)
    placed(housing, (FRONT_X + 0.13, sum(DOOR) / 2), 90, col)
    placed(shutter, (FRONT_X + 0.13, sum(DOOR) / 2, DOOR_H - 0.02), 90, col)
    shutter.scale = (1, 1, 0.03)  # rolled up; the page lowers it at closing
    geo.box('blade_post', (0.04, 0.04, 2.35), (FRONT_X + 0.1, DOOR[0] - 0.3, 0), col=col, material=steel, bev=0.004)
    geo.box('blade_arm', (0.7, 0.03, 0.03), (FRONT_X + 0.42, DOOR[0] - 0.3, 2.22), col=col, material=steel, bev=0.004)
    # Signage the law asks for where cameras record: on the blade sign's post, at eye level.
    cs = R.plate('cctv_sign', ['CCTV', 'in operation'], w=0.16, h=0.1, ink='#f2eee6', paper='#1f2024', size=0.02)
    geo.place(cs, (FRONT_X + 0.12, DOOR[0] - 0.3, 1.12), (0, 0, 90))
    C.move_to(cs, col)
    blade = R.sign('fascia', 'ATELIER', w=0.62, h=0.24)
    geo.place(blade, (FRONT_X + 0.44, DOOR[0] - 0.3, 1.9))
    C.move_to(blade, col)
    geo.box('entrance_mat', (0.9, DOOR[1] - DOOR[0] - 0.1, 0.012), (FRONT_X - 0.55, sum(DOOR) / 2, 0), col=col,
            material=geo.textured('mat', 'rubber_tiles', tint='#3a3a3e', rough=0.9, scale=0.5), bev=0.003)

    # ------------------------------------------------------------ the street
    pave = geo.textured('pavement', 'concrete_pavement', tint=dusk('#9a958d', (0.50, 0.47, 0.62)), rough=0.8, scale=0.5)
    street_y = (FRONT_Y, BLOCK_Y)
    geo.box('pavement', (5.0 - FRONT_X - 0.06, street_y[1] - street_y[0], 0.035), ((FRONT_X + 0.06 + 5.0) / 2, sum(street_y) / 2, 0), col=col, material=pave, bev=0.004)
    geo.box('kerb', (0.12, street_y[1] - street_y[0], 0.06), (5.06, sum(street_y) / 2, 0), col=col,
            material=geo.textured('kerb', 'smooth_concrete_floor', tint='#b3aea6', rough=0.8, scale=0.5), bev=0.012)
    geo.box('road', (HW - 0.05 - 5.12, BLOCK_Y - FRONT_Y + 0.05, 0.02), ((5.12 + HW - 0.05) / 2, (FRONT_Y - 0.05 + BLOCK_Y) / 2, 0), col=col,
            material=geo.textured('road', 'asphalt_02', tint=dusk('#3b3c40', (0.6, 0.6, 0.75)), rough=0.9, scale=0.35), bev=0.003)
    geo.box('road_line', (0.06, BLOCK_Y - FRONT_Y - 0.3, 0.004), (HW - 0.25, (FRONT_Y + BLOCK_Y) / 2, 0.02), col=col, material=geo.pbr('road_paint', '#e8e4d8', rough=0.7), bev=0)
    lamp = R.lamp_post('lamp', h=2.7)
    geo.place(lamp, (4.85, -0.8, 0.035), (0, 0, -90))
    C.move_to(lamp, col)
    bol = geo.cyl('bollard_proto', 0.045, 0.62, (0, 0, 0), material=steel, verts=16, bev=0.01, role='prop')
    C.apply_modifiers(bol)
    C.apply_transform(bol, loc=True)
    C.move_to(bol, col)
    geo.retire(bol)
    for i, y in enumerate((-2.76, -2.4, 1.9)):
        geo.instance(bol, f'bollard_{i}', (4.85, y, 0.035), col=col)
    bn = R.bench('street_bench', w=1.2)
    geo.place(bn, (4.72, -1.75, 0.035), (0, 0, 90))  # faces the road
    C.move_to(bn, col)
    pl = R.planter('street_planter', w=0.9, d=0.4, h=0.42)
    geo.place(pl, (4.72, 0.55, 0.035), (0, 0, 90))
    C.move_to(pl, col)
    shrub = props.plant('shrub_proto', h=0.75, leaves=16, seed=5)
    C.move_to(shrub, col)
    geo.instance(shrub, 'shrub_0', (4.72, 0.55, 0.45), (0, 0, 40), (0.8, 0.8, 0.8), col=col)
    geo.instance(shrub, 'shrub_1', (4.75, -3.3, 0.035), (0, 0, 10), (0.85, 0.85, 0.85), col=col)
    geo.retire(shrub)

    # The next building: brick, with a passage into it (the arcade) where the
    # street carries on out of sight: closed at its back, and turning to the
    # right behind the front wall into a lobby. People come and go in there,
    # which no view looks into (they used to fade out in the open, and behind
    # them stood the legs of the man whose model this is).
    brick = geo.textured('brick', 'red_brick_03', tint=dusk('#9c5b46', (0.68, 0.52, 0.56)), rough=0.85, scale=0.5)
    blk_h = 2.9
    back, wall_t = HD - 0.05, 0.10
    geo.box('block_w', (ARCH[0] - FRONT_X - 0.06, back - BLOCK_Y, blk_h), ((FRONT_X + 0.06 + ARCH[0]) / 2, (BLOCK_Y + back) / 2, 0), col=col, material=brick, bev=0.01)
    geo.box('block_e', (HW - 0.05 - ARCH[1], LOBBY_Y - BLOCK_Y, blk_h), ((ARCH[1] + HW - 0.05) / 2, (BLOCK_Y + LOBBY_Y) / 2, 0), col=col, material=brick, bev=0.01)
    geo.box('block_side', (wall_t, back - LOBBY_Y, blk_h), (HW - 0.05 - wall_t / 2, (LOBBY_Y + back) / 2, 0), col=col, material=brick, bev=0.01)
    geo.box('block_back', (HW - 0.05 - wall_t - ARCH[0], wall_t, blk_h), ((ARCH[0] + HW - 0.05 - wall_t) / 2, back - wall_t / 2, 0), col=col, material=brick, bev=0.01)
    geo.box('block_lintel', (ARCH[1] - ARCH[0], 0.4, blk_h - 2.2), (sum(ARCH) / 2, BLOCK_Y + 0.2, 2.2), col=col, material=brick, bev=0.01)
    geo.box('block_roof', (HW - 0.05 - FRONT_X - 0.06, HD - 0.05 - BLOCK_Y, 0.12), ((FRONT_X + 0.06 + HW - 0.05) / 2, (BLOCK_Y + HD - 0.05) / 2, blk_h), col=col,
            material=geo.pbr('roof_felt', dusk('#3a3b40', (0.7, 0.62, 0.95)), rough=0.9), bev=0.01)
    geo.box('lobby_floor', (HW - 0.05 - wall_t - ARCH[1], back - wall_t - LOBBY_Y, 0.03), ((ARCH[1] + HW - 0.05 - wall_t) / 2, (LOBBY_Y + back - wall_t) / 2, 0), col=col,
            material=geo.textured('passage_tiles', 'terrazzo_tiles', tint='#5e5852', rough=0.6, scale=0.4), bev=0.004)
    geo.box('passage_floor', (ARCH[1] - ARCH[0], back - wall_t - BLOCK_Y, 0.03), (sum(ARCH) / 2, (BLOCK_Y + back - wall_t) / 2, 0), col=col,
            material=geo.textured('passage_tiles', 'terrazzo_tiles', tint='#5e5852', rough=0.6, scale=0.4), bev=0.004)
    # Its two windows are lit: four panes each, in a dark frame with a sill.
    wx, panes = (ARCH[1] + HW) / 2, []
    for i, z in enumerate((0.9, 1.75)):
        geo.box(f'block_window_{i}', (0.70, 0.02, 0.55), (wx, BLOCK_Y - 0.01, z), col=col, material=trim, bev=0.004)
        geo.box(f'block_sill_{i}', (0.78, 0.07, 0.035), (wx, BLOCK_Y - 0.035, z - 0.035), col=col, material=geo.textured('kerb', 'smooth_concrete_floor', tint='#b3aea6', rough=0.8, scale=0.5), bev=0.004)
        panes += [(wx + sx * 0.1625 + a * 0.1425, BLOCK_Y - 0.0225, z + 0.275 + sz * 0.125 + b * 0.105) for sx in (-1, 1) for sz in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    geo.mesh('block_panes', panes, [tuple(range(k, k + 4)) for k in range(0, len(panes), 4)], col, geo.pbr('lit_window', '#3a2412', rough=0.4, emit='#ff9f45', emit_strength=0.75), role='prop')
    geo.box('arcade_sign', (0.9, 0.03, 0.16), (sum(ARCH) / 2, BLOCK_Y - 0.02, 2.4), col=col,
            material=geo.pbr('arcade_sign', '#1f2024', emit='#f3d7a6', emit_strength=0.5), bev=0.006)

    # ------------------------------------------------------------ the checkout
    till, till_live = R.cash_wrap('cash_wrap', w=2.0, d=0.65, live=True)
    for o in [till] + till_live:
        geo.place(o, (TILL[0], TILL[1], 0), (0, 0, 90))  # customer side faces +X
        C.move_to(o, col)
    st = R.stanchion('stanchion_proto')
    C.move_to(st, col)
    posts = [(-3.5, ROPE_Y), (-2.7, ROPE_Y), (-1.9, ROPE_Y)]
    for i, (x, y) in enumerate(posts):
        geo.instance(st, f'stanchion_{i}', (x, y, 0), col=col)
    geo.retire(st)
    for i in range(len(posts) - 1):
        rp = R.rope(f'rope_{i}', posts[i], posts[i + 1])
        C.move_to(rp, col)
        geo.tag(rp, 'set')
    ne = R.neon('neon', 'ATELIER', size=0.22)
    geo.place(ne, (LEFT_X + 0.05, TILL[1], 1.6), (0, 0, 90))
    C.move_to(ne, col)

    # ------------------------------------------------------------ fitting rooms
    booths = []
    for i, (x, c) in enumerate(((-4.85, '#6b5a4c'), (-3.8, '#4f5a52'), (-2.75, '#6f5f73'))):
        b, cur = R.booth(f'booth_{i}', w=1.0, d=1.1, curtain=c)
        geo.place(b, (x, BACK_Y - 0.04 - 0.55, 0))
        C.move_to(b, col)
        placed(cur, (x - 0.5, BACK_Y - 0.04 - 1.1 + 0.05, 0), 0, col)
        cur.scale = (0.26, 1, 1)  # gathered open; the page draws it shut
        booths.append(x)
        by = BACK_Y - 0.04 - 0.55
        # Over the way in, a small lamp the page turns red while the booth is taken.
        geo.box(f'booth_{i}_lamp', (0.12, 0.02, 0.05), (x, by - 0.55 - 0.012, 1.995), col=col,
                material=geo.pbr(f'booth_lamp_{i}', '#0f1a14', emit='#35d07f', emit_strength=4), bev=0.004, role='prop')
        # What was tried on and left behind: a shirt on the booth's hook, shown
        # when a shopper leaves it there, gone when the staff collect it.
        left = R.shirt(f'booth_{i}_left', ['#a35d4f', '#6f7f94', '#c9b79c'][i])
        geo.place(left, (x + 0.45, by + 0.25, 1.73), (0, 0, 90))
        C.move_to(left, col)
    geo.box('fit_mirror', (0.02, 0.6, 1.6), (LEFT_X + 0.05, 0.7, 0.3), col=col, material=geo.pbr('mirror_w', '#a8b6bd', rough=0.06, metal=1.0), bev=0.003)
    geo.box('fit_mirror_frame', (0.03, 0.66, 1.66), (LEFT_X + 0.04, 0.7, 0.27), col=col, material=R.walnut('frame'), bev=0.006)
    # Against the side wall between the mirror and the first booth, clear of every booth's way in.
    geo.cyl('pouf', 0.24, 0.42, (-5.12, 1.38, 0), col=col, material=geo.textured('boucle', 'knitted_fleece', tint='#cfc3b4', rough=0.95, scale=1.3), verts=28, bev=0.04)

    # ------------------------------------------------------------ the denim wall
    dw_w, dw_x = 2.0, -1.2
    dw = R.denim_wall('denim_wall', w=dw_w, h=2.0, cols=5, rows=5, d=0.32)
    dy = BACK_Y - 0.04 - 0.16
    geo.place(dw, (dw_x, dy, 0))
    C.move_to(dw, col)
    for c in range(5):
        for r in range(5):
            cx = dw_x - dw_w / 2 + (c + 0.5) * dw_w / 5
            z = 0.03 + r * (2.0 - 0.03) / 5
            for k in range(4 if r else 3):
                color = R.JEANS[(c + r + k) % len(R.JEANS)] if r != 4 else R.TEES[(c + k) % len(R.TEES)]
                maker = R.folded_jeans if r != 4 else R.folded_tee
                o = maker(f'stock_{c}_{r}_{k}', color, (cx + rnd.range(-0.01, 0.01), dy + 0.01, z + 0.004 + k * 0.044), rnd.range(-3, 3))
                C.move_to(o, col)
                # The waist-high row is what shoppers take from: its top two
                # pairs are lit live (plain denim colour), so the page can take
                # them away and the stock clerk put them back.
                if r == 2 and k >= 2:
                    o.data.materials.clear()
                    o.data.materials.append(geo.pbr(f'denim_live_{color}', color, rough=0.95))
                    geo.tag(o, 'prop')
                    o.name = f'denim_take_{c}_{k - 2}'
    fr = R.frame('print_0', 0.55, 0.72, ('#c8553d', '#e9e4da', '#3f4b3a'))
    geo.place(fr, (-5.4 + 0.05, -0.35, 1.3), (0, 0, 90))
    C.move_to(fr, col)
    ck, hands = R.clock('clock', live=True)
    for o in [ck] + hands:
        geo.place(o, (LEFT_X + 0.05, 2.0 - 0.9, 2.05), (0, 0, 90))
        C.move_to(o, col)

    # ------------------------------------------------------------ the floor
    # The south row: an avenue 1.35 m wide runs from the door between the
    # tables and the rails, and the gap between the tables leads to the window
    # and the end of the queue.
    tables = {'table_1': (-0.75, -1.6, 5), 'table_2': (1.9, -1.6, -4)}
    for name, (tx, ty, rot) in tables.items():
        tbl = R.display_table(name, w=1.2, d=0.7)
        geo.place(tbl, (tx, ty, 0), (0, 0, rot))
        C.move_to(tbl, col)
        for i in range(4):
            for k in range(4 - (i % 2)):
                o = R.folded_tee(f'{name}_tee_{i}_{k}', R.TEES[(i * 2 + k + len(name)) % len(R.TEES)],
                                 (tx - 0.4 + i * 0.27, ty + (0.1 if i % 2 else -0.1), 0.72 + k * 0.0305), rnd.range(-5, 5) + rot)
                C.move_to(o, col)
    # A planter closes the gap between the second table and the shopfront
    # (too narrow to walk: nobody should try).
    pt = R.planter('planter_front', w=0.8, d=0.36, h=0.42)
    geo.place(pt, (FRONT_X - 0.33, -1.35, 0), (0, 0, 90))
    C.move_to(pt, col)
    # The window display: two dress forms on a walnut plinth, turned to the street.
    geo.box('display', (0.8, 0.95, 0.1), (2.7, -2.85, 0), col=col, material=R.walnut('display'), bev=0.02)
    for i, (y, colors, rot) in enumerate(((-3.1, ('#a35d4f', '#2d3340'), 60), (-2.6, ('#e9e4da', '#4c5d78'), 75))):
        m = R.mannequin(f'mannequin_{i}', pose=i, top=colors[0], bottom=colors[1])
        geo.place(m, (2.7, y, 0.1), (0, 0, rot))
        C.move_to(m, col)
    # Two rails people can move (dyn), their shirts riding with them. The
    # first few metres inside the door are kept clear (a shop's
    # "decompression zone"): nothing to browse in the way in or out, so the
    # second rail stands on the open floor to the west, by the till.
    rails = {}
    for name, (x, y, rot, colors) in {
        'rail_a': (-1.4, 0.35, 0, ['#e9e4da', '#6f7f94', '#c9b79c', '#a35d4f', '#3f4b3a', '#e9e4da', '#d8b4a0', '#6f7f94']),
        'rail_b': (-3.3, -0.45, 0, ['#3f4b3a', '#d8b4a0', '#e9e4da', '#8a8f7a', '#a35d4f', '#c9b79c', '#2c3548', '#e9e4da']),
    }.items():
        r = R.rail(name, w=1.15, h=1.34)
        geo.place(r, (x, y, 0), (0, 0, rot))
        C.move_to(r, col)
        geo.tag(r, 'dyn', pick='drag', hint='Drag the rail')
        protos = {}
        for i, c in enumerate(colors):
            if c not in protos:
                protos[c] = R.shirt(f'{name}_shirt_{c[1:]}', c)
                C.move_to(protos[c], col)
            s_ = geo.instance(protos[c], f'{name}_shirt_{i}', (-0.44 + i * 0.125, 0.0, 1.34), (0, 0, 90 + (i % 3 - 1) * 7), col=col)
            s_.parent = r
        for p in protos.values():
            geo.retire(p)
        rails[name] = (x, y, rot)
    pl = props.plant('plant_proto', h=1.1, leaves=18, seed=3)
    C.move_to(pl, col)
    geo.instance(pl, 'plant_0', (LEFT_X + 0.52, -3.2, 0), (0, 0, 20), col=col)
    geo.instance(pl, 'plant_1', (-4.97, 0.08, 0), (0, 0, -40), (0.9, 0.9, 0.9), col=col)
    geo.retire(pl)

    # ------------------------------------------------------------ back of house
    part = geo.textured('partition', 'plastered_wall_03', tint=dusk('#ddd5c8', (0.50, 0.42, 0.62)), rough=0.85, scale=0.45, strength=0.8)
    cap = R.walnut('cap')
    ox0, ox1 = OFFICE_X
    # The office: a glass front with a door, a partition to the stock room.
    frame, panes = R.glass_wall('office_front', ox1 - ox0, h=PART_H + 0.3, door=(-(ox1 - ox0) / 2 + 0.05, -(ox1 - ox0) / 2 + 0.75), panes=4)
    geo.place(frame, ((ox0 + ox1) / 2, PART_Y, 0))
    C.move_to(frame, col)
    for g in panes:
        g.location = (g.location[0] + (ox0 + ox1) / 2, g.location[1] + PART_Y, g.location[2])
        C.move_to(g, col)
    geo.box('office_side', (0.08, BACK_Y - PART_Y, PART_H + 0.3), (ox0, (PART_Y + BACK_Y) / 2, 0), col=col, material=part, bev=0.008)
    geo.box('office_div', (0.08, BACK_Y - PART_Y, PART_H), (ox1, (PART_Y + BACK_Y) / 2, 0), col=col, material=part, bev=0.008)
    geo.box('office_floor', (ox1 - ox0 - 0.08, BACK_Y - PART_Y - 0.08, 0.012), ((ox0 + ox1) / 2, (PART_Y + BACK_Y) / 2, 0), col=col,
            material=geo.textured('office_wood', 'wood_floor', tint='#8a6a4e', rough=0.6, scale=0.4), bev=0.002)
    # The desk faces the glass: its monitor shows the live dashboard to the
    # floor (and the camera); the manager works it from the side.
    dk = R.desk('desk', w=1.0, d=0.5)
    geo.place(dk, ((ox0 + ox1) / 2, 2.3, 0))
    C.move_to(dk, col)
    scr = R.monitor_screen('dashboard_screen', ((ox0 + ox1) / 2, 2.3, 0))
    C.move_to(scr, col)
    # The staff and stock room: its front partition with the staff door, the
    # badge reader beside the door, lockers, racking, and the service door out.
    sd0, sd1 = STAFF_DOOR
    geo.box('part_a', (sd0 - ox1, 0.08, PART_H), ((ox1 + sd0) / 2, PART_Y, 0), col=col, material=part, bev=0.008)
    geo.box('part_b', (FRONT_X - sd1, 0.08, PART_H), ((sd1 + FRONT_X) / 2, PART_Y, 0), col=col, material=part, bev=0.008)
    geo.box('part_cap_a', (sd0 - ox1, 0.1, 0.03), ((ox1 + sd0) / 2, PART_Y, PART_H), col=col, material=cap, bev=0.006)
    geo.box('part_cap_b', (FRONT_X - sd1, 0.1, 0.03), ((sd1 + FRONT_X) / 2, PART_Y, PART_H), col=col, material=cap, bev=0.006)
    # On the partition beside the door, not over the doorway (it has no header:
    # a sign there would hang at head height).
    geo.box('staff_sign', (0.34, 0.012, 0.1), (sd1 + 0.46, PART_Y - 0.047, 1.2), col=col,
            material=geo.pbr('staff_sign', '#1f2024', emit='#f5d9a8', emit_strength=0.4), bev=0.004)
    # The staff's consent notice, on the stock room side of the office wall
    # (the Employees page ships one: recognition only with consent, withdraw any time).
    nt = R.plate('consent_notice', ['STAFF RECOGNITION', 'by consent only.', 'Withdraw at any', 'time: ask the', 'manager.'], w=0.22, h=0.17, size=0.016)
    geo.place(nt, (ox1 + 0.045, 1.42, 1.02), (0, 0, 90))
    C.move_to(nt, col)
    br = R.badge_reader('badge_reader')
    geo.place(br, (sd0 - 0.14, PART_Y - 0.055, 1.05))  # beside the door, away from the shop's own doorway
    C.move_to(br, col)
    lk = R.lockers('lockers', n=3, w=0.36, d=0.34, h=1.5)
    geo.place(lk, (ox1 + 0.225, 2.2, 0), (0, 0, -90))  # doors face +X, into the room
    C.move_to(lk, col)
    shelf = R.shelving('shelving', w=1.3, d=0.36, h=1.9)
    geo.place(shelf, (FRONT_X - 0.25, 2.05, 0), (0, 0, 90))
    C.move_to(shelf, col)
    ct = R.carton('carton_proto')
    C.move_to(ct, col)
    for i, (y, z) in enumerate(((1.6, 0.12), (2.05, 0.12), (2.5, 0.12), (1.7, 0.72), (2.3, 0.72), (1.9, 1.3), (2.45, 1.3), (1.75, 1.9))):
        geo.instance(ct, f'carton_{i}', (FRONT_X - 0.25, y, z), (0, 0, 90 + rnd.range(-6, 6)), (0.85, 0.85, 0.85), col=col)
    geo.retire(ct)
    sv = R.service_door('service_door')
    geo.place(sv, (sum(SERVICE) / 2, BACK_Y, 0))
    C.move_to(sv, col)
    # The alley behind the store: where staff come and go (and, after hours, someone else).
    geo.box('alley', (FRONT_X - LEFT_X, HD - 0.08 - BACK_Y - 0.04, 0.02), ((FRONT_X + LEFT_X) / 2, (BACK_Y + 0.04 + HD - 0.08) / 2, 0), col=col,
            material=geo.textured('alley', 'smooth_concrete_floor', tint='#7a7670', rough=0.9, scale=0.6), bev=0.002)

    # ------------------------------------------------------------ the store's six cameras
    cams = {
        'entrance': ((FRONT_X - 0.14, sum(DOOR) / 2, WALL_H - 0.08), (1.3, sum(DOOR) / 2 - 0.3, 0.1)),
        'checkout': ((LEFT_X + 0.1, -2.5, WALL_H - 0.1), (-3.7, -1.5, 0.5)),
        'floor': ((dw_x + 1.25, BACK_Y - 0.1, WALL_H - 0.08), (0.0, -1.2, 0.3)),
        'stockroom': ((FRONT_X - 0.12, BACK_Y - 0.12, 2.2), (2.2, 1.6, 0.3)),
        # On the partition east of the staff door, watching the door and the badge reader beside it.
        'staff_only': ((sd1 + 0.14, PART_Y - 0.06, PART_H - 0.06), (sd0 - 0.1, PART_Y - 0.9, 0.4)),
        'perimeter': ((FRONT_X + 0.12, -1.45, WALL_H - 0.2), (4.4, -3.2, 0.3)),
    }
    dome = props.dome_camera('dome_proto')
    C.move_to(dome, col)
    for role, (pos, look) in cams.items():
        if role in ('perimeter', 'staff_only'):
            c = props.wall_camera(f'cam_{role}')
            yaw = math.degrees(math.atan2(-(look[0] - pos[0]), look[1] - pos[1]))  # its lens looks along -Y
            geo.place(c, pos, (0, 0, yaw + 180))
            C.move_to(c, col)
        else:
            geo.instance(dome, f'cam_{role}', pos, col=col)
    geo.retire(dome)

    # ------------------------------------------------------------ what the page needs to know
    door_mid = sum(DOOR) / 2
    spots = {
        # The street and the door (keep right: in by the north half, out by the south).
        # (lane spots are walked through, never stood on: 'lane' keeps them out of the spacing check)
        'door_out': {'at': (FRONT_X + 0.6, door_mid), 'lane': True},
        'door_in': {'at': (FRONT_X - 0.7, door_mid), 'lane': True},
        'in_out': {'at': (FRONT_X + 0.6, door_mid + 0.35), 'lane': True},
        'in_in': {'at': (FRONT_X - 0.7, door_mid + 0.35), 'lane': True},
        'out_in': {'at': (FRONT_X - 0.7, door_mid - 0.35), 'lane': True},
        'out_out': {'at': (FRONT_X + 0.6, door_mid - 0.35), 'lane': True},
        'arcade_mouth': {'at': (sum(ARCH) / 2, BLOCK_Y - 0.45)},
        'window_view': {'at': (FRONT_X + 0.55, -2.6), 'face': face_to((0, 0), (-1, 0))},
        'bench_view': {'at': (4.35, -1.75), 'face': face_to((0, 0), (1, 0))},
        # The till.
        'pay': {'at': (TILL[0] + 0.62, -1.55), 'face': face_to((0, 0), (-1, 0))},
        'terminal': {'at': (TILL[0] + 0.14, -1.6), 'fixed': True},
        'cashier': {'at': (TILL[0] - 0.55, -1.3), 'face': face_to((0, 0), (1, 0)), 'fixed': True},
        # 0.7 m apart: two bodies and a little room (people queue with a gap).
        'queue_0': {'at': (-3.75, QUEUE_Y + 0.05), 'face': face_to((0, 0), (-0.4, 1))},
        'queue_1': {'at': (-3.05, QUEUE_Y), 'face': face_to((0, 0), (-1, 0))},
        'queue_2': {'at': (-2.35, QUEUE_Y), 'face': face_to((0, 0), (-1, 0))},
        'queue_3': {'at': (-1.65, QUEUE_Y), 'face': face_to((0, 0), (-1, 0))},
        # The floor.
        'table_front': {'at': (tables['table_1'][0], tables['table_1'][1] - 0.62), 'face': face_to((0, 0), (0, 1))},
        'table_side': {'at': (tables['table_1'][0] - 0.85, tables['table_1'][1]), 'face': face_to((0, 0), (1, 0))},
        'fold': {'at': (tables['table_1'][0], tables['table_1'][1] + 0.62), 'face': face_to((0, 0), (0, -1))},
        'table_2': {'at': (tables['table_2'][0], tables['table_2'][1] + 0.62), 'face': face_to((0, 0), (0, -1))},
        'table_2_side': {'at': (tables['table_2'][0] - 0.85, tables['table_2'][1]), 'face': face_to((0, 0), (1, 0))},
        'denim': {'at': (dw_x - 0.6, dy - 0.55), 'face': face_to((0, 0), (0, 1))},
        'denim_2': {'at': (dw_x + 0.1, dy - 0.55), 'face': face_to((0, 0), (0, 1))},
        'denim_3': {'at': (dw_x + 0.8, dy - 0.55), 'face': face_to((0, 0), (0, 1))},
        'mannequins': {'at': (1.95, -2.55), 'face': face_to((0, 0), (1, -0.4))},
        # Fitting rooms.
        'fit_0': {'at': (booths[0], BACK_Y - 0.6), 'face': face_to((0, 0), (0, 1))},
        'fit_1': {'at': (booths[1], BACK_Y - 0.6), 'face': face_to((0, 0), (0, 1))},
        'fit_2': {'at': (booths[2], BACK_Y - 0.6), 'face': face_to((0, 0), (0, 1))},
        'fit_wait': {'at': (-3.2, 1.2), 'face': face_to((0, 0), (-0.3, 1))},
        'mirror': {'at': (LEFT_X + 0.62, 0.7), 'face': face_to((0, 0), (-1, 0))},
        # Back of house.
        # Staff badge standing at the door's west side, turned to the reader.
        'badge': {'at': (sd0 + 0.12, PART_Y - 0.42), 'face': face_to((sd0 + 0.12, PART_Y - 0.42), (sd0 - 0.14, PART_Y))},
        'stock_door': {'at': ((sd0 + sd1) / 2 + 0.1, PART_Y - 0.55), 'lane': True},
        'stock_shelf': {'at': (FRONT_X - 0.72, 1.75), 'face': face_to((0, 0), (1, 0))},
        'lockers': {'at': (ox1 + 0.85, 2.4), 'face': face_to((0, 0), (-1, 0))},
        'office': {'at': ((ox0 + ox1) / 2 + 0.25, 1.62), 'face': face_to((0, 0), (-0.3, 1))},
        'office_door': {'at': (ox0 + 0.35, PART_Y - 0.45)},
        'service_out': {'at': (sum(SERVICE) / 2, BACK_Y + 0.42)},
    }
    for name, (x, y, rot) in rails.items():
        # Browse spots on both long sides of each rail, recomputed on the page when it moves.
        spots[f'{name}_front'] = {'at': (x, y - 0.45) if rot == 0 else (x + 0.45, y), 'rail': name, 'side': -1}
        spots[f'{name}_back'] = {'at': (x, y + 0.45) if rot == 0 else (x - 0.45, y), 'rail': name, 'side': 1}
    # Where people come and go: out of sight, through the next building and the alley.
    portals = {
        'arcade': {'at': ((ARCH[1] + HW - 0.15) / 2, (LOBBY_Y + HD - 0.15) / 2), 'r': 0.3},
        'alley': {'at': (1.0, BACK_Y + 0.46), 'r': 0.35},
    }
    zones = {
        'entrance': [(FRONT_X - 1.0, DOOR[0] - 0.2), (FRONT_X - 0.06, DOOR[0] - 0.2), (FRONT_X - 0.06, DOOR[1] + 0.2), (FRONT_X - 1.0, DOOR[1] + 0.2)],
        'fitting': [(LEFT_X + 0.08, 0.95), (-2.15, 0.95), (-2.15, BACK_Y - 0.06), (LEFT_X + 0.08, BACK_Y - 0.06)],
        'denim': [(dw_x - 1.1, dy - 1.0), (dw_x + 1.1, dy - 1.0), (dw_x + 1.1, dy - 0.2), (dw_x - 1.1, dy - 0.2)],
        'till': [(-4.2, FRONT_Y + 0.15), (-1.0, FRONT_Y + 0.15), (-1.0, ROPE_Y + 0.05), (-2.95, ROPE_Y + 0.05), (-2.95, -0.35), (-4.2, -0.35)],  # (room beside whoever pays, for their family)
        'window': [(1.8, FRONT_Y + 0.15), (FRONT_X - 0.06, FRONT_Y + 0.15), (FRONT_X - 0.06, -2.0), (1.8, -2.0)],
    }
    lines = {'entrance': [(FRONT_X - 0.35, DOOR[0] + 0.08), (FRONT_X - 0.35, DOOR[1] - 0.08)]}
    cameras = {role: {'pos': pos, 'look': look, 'fov': 78 if role != 'perimeter' else 64,
                      'mount': 'wall' if role in ('perimeter', 'staff_only') else 'dome'} for role, (pos, look) in cams.items()}
    paths = {'street': [(4.2, FRONT_Y + 0.4), (4.2, BLOCK_Y - 0.4)]}

    # The shop's people wear its waistcoat; the customers, what they like.
    staff = {'top': '#4a3f73', 'trim': '#efe9de', 'bottom': '#2b2c36', 'shoes': '#3d281b', 'belt': '#3a261a', 'accent': '#c9a14a'}
    A, B_, D_ = C.MAT['skin_a'], C.MAT['skin_b'], C.MAT['skin_c']

    def who(body, hair, role, at, face, clip, phase, outfit, **more):
        return {'body': body, 'hair': hair, 'role': role, 'outfit': outfit, 'clip': clip, 'at': at, 'face': face, 'phase': phase, **more}

    def sp(k):
        return spots[k]['at'], spots[k]['face']

    cast = [
        who('body_d', 'crop', 'cashier', *sp('cashier'), 'type', 0.2, {**staff, 'skin': B_, 'hair': '#1a1512'}),
        who('body_d', 'bun', 'staff', *sp('fold'), 'fold', 0.4, {**staff, 'skin': A, 'hair': '#4a2f1e', 'eyes': '#4a6a8a'}),
        who('body_d', 'short', 'stock', (2.25, 1.85), face_to((0, 0), (0, -1)), 'carry', 0.1, {**staff, 'skin': D_, 'hair': '#141111', 'accent': '#b58a5c'}, carry=['box']),
        who('body_d', 'quiff', 'staff', *sp('denim_3'), 'point', 0.3, {**staff, 'skin': D_, 'hair': '#241c16'}, wear=['glasses']),
        who('body_d', 'short', 'manager', *sp('office'), 'point', 0.5,
            {'top': '#2b4a5e', 'trim': '#f3efe6', 'bottom': '#33353d', 'shoes': '#4a2a1c', 'belt': '#4a2e1e', 'accent': '#c9a14a', 'skin': A, 'hair': '#3a2a20'}),
        who('body_b', 'curly', 'shopper', *sp('pay'), 'pay', 0.3,
            {'top': '#3f7f6d', 'bottom': '#33435e', 'shoes': '#e4e0d6', 'skin': D_, 'hair': '#1c1612', 'accent': '#2f6fe0'}, carry=['card']),
        who('body_a', 'long', 'shopper', *sp('queue_0'), 'queue', 0.5,
            {'top': '#cdbb9e', 'second': '#a8553f', 'pattern': 'band', 'bottom': '#4a4038', 'shoes': '#ece6da', 'skin': A, 'hair': '#6a4327', 'eyes': '#3f6b4a', 'accent': '#c8553d'}, carry=['bag']),
        who('body_c', 'ponytail', 'shopper', spots['rail_b_back']['at'], face_to(spots['rail_b_back']['at'], rails['rail_b'][:2]), 'browse', 0.3,
            {'top': '#f1ece0', 'second': '#31486b', 'pattern': 'stripes', 'bottom': '#54708f', 'shoes': '#d9654e', 'skin': B_, 'hair': '#3a2418', 'accent': '#c9a14a'}),
        who('body_b', 'quiff', 'shopper', (FRONT_X - 0.9, door_mid + 0.3), face_to((0, 0), (-1, 0)), 'walk', 0.0,
            {'top': '#9a2f3c', 'bottom': '#2f3a4e', 'shoes': '#e4e0d6', 'skin': A, 'hair': '#4a2f1e', 'eyes': '#4a6a8a'}, wear=['glasses']),
        # A family: two parents and a child.
        who('body_a', 'short', 'shopper', (-0.75, -2.35), face_to((-0.75, -2.35), (-0.75, -1.6)), 'idle', 0.1,
            {'top': '#5d7592', 'second': '#e6dccb', 'pattern': 'band', 'bottom': '#b79a72', 'shoes': '#5a3a26', 'skin': B_, 'hair': '#241c16'}, party=1),
        who('body_a', 'bob', 'shopper', (-0.05, -2.6), face_to((-0.05, -2.6), (-0.75, -1.6)), 'point', 0.2,
            {'top': '#d99a86', 'bottom': '#39465c', 'shoes': '#ece6da', 'skin': B_, 'hair': '#3b2a20', 'accent': '#e9e4da'}, party=1, carry=['bag']),
        who('body_c', 'quiff', 'shopper', (-0.55, -3.0), face_to((-0.55, -3.0), (-0.75, -1.6)), 'phone', 0.3,
            {'top': '#f2b23c', 'second': '#f4ecdc', 'pattern': 'stripes', 'bottom': '#4b6a8c', 'shoes': '#c9503e', 'skin': B_, 'hair': '#2e2019', 'accent': '#f4ecdc'}, party=1, scale=0.82, carry=['phone']),
        who('body_a', 'bob', 'shopper', *sp('fit_1'), 'tryon', 0.4,
            {'top': '#b0714f', 'bottom': '#2c3550', 'shoes': '#ece6da', 'skin': D_, 'hair': '#141111'}, scale=0.97),
        who('body_c', 'long', 'shopper', *sp('denim'), 'browse', 0.6,
            {'top': '#e9e0cf', 'bottom': '#5f7350', 'shoes': '#a5713d', 'skin': A, 'hair': '#2a1c16', 'accent': '#c9a14a'}),
        who('body_b', 'crop', 'shopper', *sp('mannequins'), 'point', 0.2,
            {'top': '#4c6a94', 'bottom': '#8c7a5e', 'shoes': '#f0ece2', 'skin': B_, 'hair': '#141111'}),
        who('body_a', 'ponytail', 'passer', (4.2, -0.2), face_to((0, 0), (0, -1)), 'walk', 0.5,
            {'top': '#c2974a', 'bottom': '#39465c', 'shoes': '#ece6da', 'skin': D_, 'hair': '#231a14', 'accent': '#7a8f78'}, carry=['bag']),
        who('body_b', 'short', 'passer', (4.35, 1.4), face_to((0, 0), (0, 1)), 'walk', 0.1,
            {'top': '#6f7f6a', 'bottom': '#2f3542', 'shoes': '#d9dde2', 'skin': A, 'hair': '#7a4a2a'}),
    ]

    return {'plinth': base, 'anchors': {}, 'paths': paths, 'cast': cast,
            'spots': spots, 'zones': zones, 'cameras': cameras, 'lines': lines, 'portals': portals}
