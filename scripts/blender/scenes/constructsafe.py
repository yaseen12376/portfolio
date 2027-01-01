"""
02 ConstructSafe: a building site at evening, watched by four cameras.

The product (repos/FINAL_EIT_PPE/construct_safe) watches site cameras for
missing PPE, falls and fire, and names the worker in view. The island is a
site big enough for every one of those to have a place of its own. It stands on
the page before him as an architect's model, seen level from its front left
(kit/stand.py), so what is tall is at the back and at the left, and nothing
tall stands before the gate:

  - the gate and its hut: the entry camera (CAM-01, face mode), the barrier,
    the enrolment counter; the road beyond is where people come and go
  - the groundworks: a rebar mat, footings in formwork, starter bars, the
    drum mixer: watched for PPE (CAM-02, outdoor)
  - the building going up: a concrete frame with a first-floor deck half
    cast (his hand lies on it, and the spare hard hats), a scaffold on its
    face, block walls going up inside: the ground floor is the indoor
    camera's (CAM-03, fall mode)
  - the welding bay: screens, the bench, gas bottles and a bin, the
    "High-Risk Zone" camera's (CAM-04, fire mode)
  - the materials yard: pallets, timber, pipes, the skip
  - the site office: a portakabin, cut away, with the dashboard on its desk
  - plant: an excavator, and the site van

Coordinates: Blender, metres, Z up. The open front of the site faces -Y (the
camera side); the gate is on the +X edge, at the front.
"""

from __future__ import annotations

import math

import common as C
from kit import geo, props, retail as R, site as S, stand
from kit.stand import dusk

W, D = 13.0, 9.0
HW, HD = W / 2, D / 2
GATE = (-3.0, -1.1)          # the gate's opening, along Y, on the +X edge
FRAME = (-6.1, -1.5, 1.0, 4.1)   # the building's frame: x0, x1, y0, y1
DECK_Z = 3.2                 # the first-floor deck (0.2 thick)
LIFTS = (1.6, 3.2)           # the scaffold's
DECK_Y = 2.55                # the deck is cast from here back (the front half is open)
WELD = (-0.9, 2.3, 2.3, 4.15)    # the welding bay
OFFICE = (4.7, 3.2)          # the portakabin's centre
HUT = (5.66, -0.3)            # the gate hut's centre
HATS = [(-3.92 + (0, 0.012, 0)[i], 2.98, 0.075 * i) for i in range(3)]    # the spare hard hats, a stack on the deck: he gives the top one away
BAY = (-3.15, -1.5, 1.05, 2.46)  # the next bay of the floor, boarded over and not cast yet, a step lower than the deck: x0, x1, y0, y1
BARE = (-2.25, 1.55)         # whoever stands on those boards without a hat
# Where the model stands on the page, and the size of its walnut base (scripts/blender/character/anim/acts/work_set.py: he stands behind it).
STAND = stand.load('constructsafe')

META = {
    'id': 'constructsafe',
    'label': '02 / CONSTRUCTSAFE',
    'plinth': {'w': W, 'd': D, 'radius': 0.3},
    'view': {'yaw': -30, 'pitch': 24, 'fov': 24, 'margin': 1.03},
    'post': {'focus': 0.5, 'band': 0.24, 'ramp': 0.34, 'bloom': 0.08, 'bloomThreshold': 1.0, 'sat': 0.94, 'vignette': 0.28,
             'case': {'band': 0.34, 'ramp': 0.4, 'blurAmount': 0.55}},
    'lightmap': 4096,
    'tiled': True,
    'world': ('#2a2348', 0.55),      # the hall it stands in, at evening
    'kicker': False,
    'nav_start': 'gate_in',
    'env_at': (3.35, -1.0, 0.9),      # (open ground: at its middle stands the lighting trailer)
    'hall': True,
}


def face_to(at, target):
    """Cast 'face' degrees for a figure at `at` looking at `target` (it faces -Y at 0)."""
    return math.degrees(math.atan2(target[0] - at[0], -(target[1] - at[1])))


def stand_camera(sc):
    return stand.camera(STAND, sc)


def lights(sc):
    """Evening: the site's own warm lamps, violet from the hall over it, and a soft light on the base's front."""
    lamp, over = stand.lamps(STAND)
    warm = '#ffe2bc'
    # The two lighting towers, the building's floor and its deck, the bay, the office, the hut.
    lamp('tower_a', (5.69, 1.3, 3.35), (3.2, -0.4, 0.0), 270, 0.9, warm)
    lamp('tower_b', (-0.76, 0.42, 3.35), (-3.6, -2.4, 0.0), 320, 0.9, warm)
    for i, x in enumerate((-5.0, -3.4, -2.2)):
        lamp(f'floor_{i}', (x, 2.9, 2.75), (x, 2.0, 0), 42, 0.7, warm)
    lamp('scaffold', (-3.9, -1.2, 5.2), (-3.9, 0.9, 2.6), 120, 1.0, warm)
    lamp('weld_lamp', (0.7, 3.0, 2.6), (0.7, 3.1, 0), 100, 1.2, '#ffe2c0')
    lamp('office_lamp', (OFFICE[0], OFFICE[1] - 0.1, 2.35), (OFFICE[0], OFFICE[1], 0), 44, 1.2, '#ffe9cc')
    lamp('hut_lamp', (HUT[0], HUT[1], 2.2), (HUT[0], HUT[1], 0), 17, 0.6, '#ffe9cc')
    lamp('gate_lamp', (5.6, -2.05, 3.0), (5.2, -2.05, 0), 70, 0.6, '#ffdcaa')
    lamp('yard', (2.6, -0.6, 3.4), (2.5, 0.2, 0), 90, 1.2, warm)
    return over


def build(col):
    P = META['plinth']
    ground = geo.textured('ground', 'gravelly_sand', tint=dusk('#b39a7c', (0.62, 0.55, 0.52)), rough=0.95, scale=0.9)
    base = stand.slab(STAND, W, D, P['radius'], col, ground)
    rnd = C.Rand(23)
    slab = S.concrete('slab', tint=dusk('#b9b2a6', (0.62, 0.58, 0.60)), scale=1.0)
    hard = geo.textured('hardstanding', 'smooth_concrete_floor', tint=dusk('#97918a', (0.55, 0.52, 0.58)), rough=0.9, scale=0.8)
    frame_c = S.concrete('frame_concrete', tint=dusk('#c9c1b4', (0.66, 0.61, 0.62)), scale=0.7)

    # ------------------------------------------------------------ ground
    x0, x1, y0, y1 = FRAME
    geo.box('ground_floor', (x1 - x0 + 0.4, y1 - y0 + 0.3, 0.02), ((x0 + x1) / 2, (y0 + y1) / 2 - 0.05, 0), col=col, material=slab, bev=0.004)
    # The haul road in from the gate, and the yard's hardstanding.
    geo.box('haul_road', (5.4, GATE[1] - GATE[0] + 0.3, 0.012), (HW - 2.8, (GATE[0] + GATE[1]) / 2, 0), col=col, material=hard, bev=0.002)
    edge = (GATE[0] + GATE[1]) / 2 + (GATE[1] - GATE[0] + 0.3) / 2      # (the yard begins where the road ends: one over the other would bake black)
    geo.box('yard_pad', (4.4, 1.55 - edge, 0.012), (2.3, (1.55 + edge) / 2, 0), col=col, material=hard, bev=0.002)

    # ------------------------------------------------------------ the perimeter
    # Hoarding along the back and beside the gate (away from the camera); the
    # front and the left are the model's cut.
    band, ply = '#1f6f4a', dusk('#d6c3a0', (0.56, 0.50, 0.54))
    for i, x in enumerate([-HW + 1.55 + 3.05 * k for k in range(4)]):
        h = S.hoarding(f'hoarding_back_{i}', w=3.0, band=band, tint=ply)
        geo.place(h, (x, HD - 0.15, 0))
        C.move_to(h, col)
    for i, y in enumerate((1.95, 0.55)):
        h = S.hoarding(f'hoarding_right_{i}', w=1.38, band=band, tint=ply)
        geo.place(h, (HW - 0.12, y, 0), (0, 0, -90))
        C.move_to(h, col)

    # ------------------------------------------------------------ the gate
    hut = S.hut('gate_hut', tint=dusk('#d7dde3', (0.52, 0.48, 0.52)))
    geo.place(hut, (HUT[0], HUT[1], 0), (0, 0, -90))  # its counter window faces the gate lane (-Y)
    C.move_to(hut, col)
    post = S.barrier_post('barrier_post')
    geo.place(post, (HW - 0.45, GATE[0] - 0.2, 0))
    C.move_to(post, col)
    arm = S.barrier_arm('barrier_arm', length=GATE[1] - GATE[0] + 0.25)
    geo.place(arm, (HW - 0.45, GATE[0] - 0.2, 0.9), (0, 0, 90))  # along +Y across the lane; the page lifts it
    C.move_to(arm, col)
    ppe = S.sign_board('ppe_sign', ['HARD HATS', 'REQUIRED'], w=0.86, h=0.42, paper='#1f5fb4', size=0.125)
    geo.place(ppe, (5.43, -3.88, 0), (0, 0, -30))
    C.move_to(ppe, col)
    tablet = R.plate('enrol_tablet', ['ENROL', 'photo + ID'], w=0.2, h=0.14, ink='#e4e4e7', paper='#1f2024', size=0.018)
    geo.place(tablet, (HUT[0] - 0.05, HUT[1] - 0.72, 1.12), (70, 0, 0))
    C.move_to(tablet, col)

    # ------------------------------------------------------------ the building going up
    cols_x = [x0 + 0.2, x0 + 1.75, x0 + 3.3, x1 - 0.2]
    cols_y = [y0 + 0.2, DECK_Y, y1 - 0.2]
    for i, x in enumerate(cols_x):
        for j, y in enumerate(cols_y):
            geo.box(f'column_{i}_{j}', (0.28, 0.28, DECK_Z - 0.2), (x, y, 0), col=col, material=frame_c, bev=0.008)
    # Beams at the first floor, all round, and the deck cast over the back half. (The columns are a little thinner and end inside
    # them, the side beams lie a little lower: no two faces share a plane, where neither would know which is lit.)
    geo.box('beam_back', (x1 - x0, 0.3, 0.4), ((x0 + x1) / 2, y1 - 0.2, DECK_Z - 0.4), col=col, material=frame_c, bev=0.008)
    geo.box('beam_mid', (x1 - x0, 0.3, 0.4), ((x0 + x1) / 2, DECK_Y, DECK_Z - 0.4), col=col, material=frame_c, bev=0.008)
    geo.box('beam_front', (x1 - x0, 0.3, 0.4), ((x0 + x1) / 2, y0 + 0.2, DECK_Z - 0.4), col=col, material=frame_c, bev=0.008)
    for x in (cols_x[0], cols_x[-1]):
        geo.box(f'beam_side_{x:.1f}', (0.26, y1 - y0 - 0.4, 0.36), (x, (y0 + y1) / 2, DECK_Z - 0.38), col=col, material=frame_c, bev=0.008)
    geo.box('deck', (x1 - x0 + 0.1, y1 - DECK_Y + 0.15, 0.2), ((x0 + x1) / 2, (DECK_Y + y1) / 2, DECK_Z), col=col, material=slab, bev=0.01)
    # The next bay: its boards lie on the beams, ready to be cast.
    bx0, bx1, by0, by1 = BAY
    for k in range(3):
        geo.box(f'bay_board_{k}', ((bx1 - bx0) / 3 - 0.012, by1 - by0, 0.04), (bx0 + (bx1 - bx0) * (k + 0.5) / 3, (by0 + by1) / 2, DECK_Z), col=col, material=S.plywood('bay_ply', tint=dusk('#d6b27a', (0.62, 0.55, 0.54))), bev=0.004)
    # Edge protection round the bay and the deck's far end (he leans on the other one).
    rail = S.galv('deck_rail')
    ex, ey = x1 - 0.02, by0 + 0.03
    for k, (x, y, up) in enumerate(((bx0 + 0.03, ey, 0.04), (ex, ey, 0.04), (ex, by1 - 0.05, 0.04), (ex, y1 - 0.75, 0.2), (ex, y1, 0.2))):
        geo.tube(f'deck_post_{k}', [(x, y, DECK_Z + up), (x, y, DECK_Z + 1.05)], 0.022, col=col, material=rail)
    for k, dz in enumerate((0.55, 1.0)):
        geo.tube(f'deck_rail_{k}', [(bx0 + 0.03, ey, DECK_Z + dz), (ex, ey, DECK_Z + dz), (ex, y1, DECK_Z + dz)], 0.02, col=col, material=rail)
    # The spare hard hats. The page has each by its name: he takes one for whoever has none (src/three/scenes/site-giant.js).
    for i, (x, y, up) in enumerate(HATS):
        h = S.hard_hat(f'spare_hat_{i}')
        h['passable'] = True      # (up there they are in nobody's way on the ground)
        geo.place(h, (x, y, DECK_Z + 0.2 + up), (0, 0, (8, -14, 0)[i]))
        C.move_to(h, col)
    # Props (shores) under where the next bay of deck will be cast.
    for i, x in enumerate(cols_x[:-1]):
        for j, y in enumerate((y0 + 0.75, y0 + 1.15)):
            if (i, j) == (0, 0):
                continue  # the blocks are stacked there
            sx = x + (0.83 if i == 1 else 0.75)      # (room to walk in past the blocks)
            geo.tube(f'shore_{i}_{j}', [(sx, y, 0.02), (sx, y, DECK_Z if i == 2 else DECK_Z - 0.4)], 0.03, col=col, material=S.galv('shore_galv'))
    # Block walls going up inside, a trestle, a stack of blocks and a mortar tub.
    blk = geo.pbr('blockwork', '#a8a39a', rough=0.9)
    geo.box('blockwall_left', (0.2, y1 - y0 - 0.9, 1.1), (x0 + 0.45, (y0 + y1) / 2 + 0.3, 0.02), col=col, material=blk, bev=0.004)
    geo.box('blockwall_back', (2.6, 0.2, 0.7), (x0 + 1.9, y1 - 0.5, 0.02), col=col, material=blk, bev=0.004)
    tr = S.trestle('trestle')
    geo.place(tr, (-2.42, 3.35, 0.02), (0, 0, 90))
    C.move_to(tr, col)
    bs = S.blocks_stack('blocks_indoor', n=3)
    geo.place(bs, (-4.84, 1.75, 0.02))
    C.move_to(bs, col)
    mt = S.mortar_tub('mortar_tub')
    geo.place(mt, (-3.9, 2.95, 0.02))
    C.move_to(mt, col)
    # The scaffold on the frame's face, three lifts, the ladder at its west end.
    sc = S.scaffold('scaffold', length=3.4, depth=0.8, lifts=LIFTS, bays=3, ladder_bay=0, top_rails=False)      # (before the hats he takes, nothing)
    geo.place(sc, (x0 + 2.0, y0 - 0.45, 0))
    C.move_to(sc, col)

    # ------------------------------------------------------------ groundworks
    # (Kept a body's width and more apart, so every part of it can be walked to; check_overlap.py: nothing stands in anything else.)
    rb = S.rebar_mat('rebar_mat', w=2.3, d=1.5)
    geo.place(rb, (-4.55, -3.0, 0))
    C.move_to(rb, col)
    fw = S.formwork('footing_a', w=1.4, d=0.9, h=0.45)
    geo.place(fw, (-2.65, -3.1, 0))
    C.move_to(fw, col)
    fw2 = S.formwork('footing_b', w=1.2, d=0.9, h=0.45)
    geo.place(fw2, (-5.15, -1.45, 0))
    C.move_to(fw2, col)
    for name, at in (('footing_a_bars', (-2.65, -3.1)), ('footing_b_bars', (-5.15, -1.45))):
        sb_ = S.starter_bars(name, n=3, h=0.75)
        geo.place(sb_, (at[0], at[1], 0.02))
        C.move_to(sb_, col)
    mx = S.mixer('mixer')
    geo.place(mx, (-0.95, -1.55, 0), (0, 0, 20))
    C.move_to(mx, col)
    drum = S.mixer_drum('mixer_drum')
    geo.place(drum, (-0.95 + 0.1, -1.55 + 0.04, 0.9), (0, 55, 20))
    C.move_to(drum, col)
    wb = S.wheelbarrow('wheelbarrow')
    geo.place(wb, (-2.70, -0.62, 0), (0, 0, 176))
    C.move_to(wb, col)
    cone = S.cone('cone_proto')
    C.move_to(cone, col)
    for i, (x, y) in enumerate(((-6.0, -4.0), (-3.72, -4.05), (-6.0, -2.05))):
        geo.instance(cone, f'cone_{i}', (x, y, 0), (0, 0, rnd.range(0, 90)), col=col)
    geo.retire(cone)

    # ------------------------------------------------------------ plant
    ex = S.excavator('excavator')
    geo.place(ex, (1.30, -3.25, 0), (0, 0, 14))
    C.move_to(ex, col)
    vn = S.van('site_van')
    geo.place(vn, (3.1, -0.88, 0), (0, 0, 88))
    C.move_to(vn, col)

    # ------------------------------------------------------------ the materials yard
    for i, (x, y, load, rot) in enumerate(((1.05, 1.0, 'blocks', 4), (2.35, 1.0, 'blocks', -3), (3.65, 1.0, 'bags', 2))):
        pl = S.pallet(f'pallet_{i}', load=load)
        geo.place(pl, (x, y, 0.012), (0, 0, rot))
        C.move_to(pl, col)
    tm = S.timber_stack('timber', l=1.8)
    geo.place(tm, (0.15, -0.67, 0.012), (0, 0, 2))
    C.move_to(tm, col)
    sk = S.skip('skip')
    geo.place(sk, (3.90, -3.72, 0), (0, 0, 4))
    C.move_to(sk, col)

    # ------------------------------------------------------------ the welding bay
    wx0, wx1, wy0, wy1 = WELD
    for i, (x, y, rot, w) in enumerate(((wx0 + 0.97, wy1 - 0.12, 0, 1.4), (wx1 + 0.06, (wy0 + wy1) / 2 + 0.1, 90, 1.6), (wx1 - 0.76, wy1 - 0.12, 0, 1.4))):
        scr = S.welding_screen(f'welding_screen_{i}', w=w, h=1.8, color='#b8321f' if i != 1 else '#2f6b3a')
        geo.place(scr, (x, y, 0), (0, 0, rot))
        C.move_to(scr, col)
    bench = S.workbench('workbench')
    geo.place(bench, (0.75, 3.25, 0))
    C.move_to(bench, col)
    gb = S.gas_bottles('gas_bottles')
    geo.place(gb, (1.98, 3.68, 0), (0, 0, -10))
    C.move_to(gb, col)
    bn = S.bin_('fire_bin')
    geo.place(bn, (2.0, 2.18, 0))
    C.move_to(bn, col)
    fp = S.extinguisher_point('fire_point')
    geo.place(fp, (-0.92, 3.85, 0))
    C.move_to(fp, col)
    beam_tr = S.trestle('beam_trestle', w=1.4, h=0.7)
    geo.place(beam_tr, (-0.15, 2.06, 0), (0, 0, 0))
    C.move_to(beam_tr, col)
    geo.box('steel_beam', (1.8, 0.14, 0.22), (-0.15, 2.06, 0.74), col=col, material=S.rust('steel_beam', tint='#5a3f30'), bev=0.006)

    # ------------------------------------------------------------ the site office
    ox, oy = OFFICE
    cb = S.cabin('site_office', w=3.2, d=2.1, h=2.45, door_side='left', window=True, open_front=True, tint=dusk('#e3e1d8', (0.52, 0.48, 0.52)))
    geo.place(cb, (ox, oy, 0))
    C.move_to(cb, col)
    dk = R.desk('office_desk', w=1.2, d=0.55)
    geo.place(dk, (ox + 0.55, oy + 0.55, 0.12))
    C.move_to(dk, col)
    scr = R.monitor_screen('dashboard_screen', (ox + 0.55, oy + 0.55, 0.12))
    C.move_to(scr, col)
    pt = props.table('plan_table', w=1.0, d=0.6, h=0.9)
    geo.place(pt, (ox - 0.85, oy + 0.35, 0.12))
    C.move_to(pt, col)
    geo.box('plans', (0.8, 0.5, 0.004), (ox - 0.85, oy + 0.35, 1.02), col=col, material=geo.pbr('plans_paper', '#dfe6ee', rough=0.8), bev=0)
    board = R.plate('ppe_board', ['PPE: HARD HAT', 'MASK · VEST', 'ALERTS: 10 s', 'per camera'], w=0.5, h=0.34, size=0.035)
    geo.place(board, (ox - 0.2, oy + 1.0, 1.35))
    C.move_to(board, col)

    # ------------------------------------------------------------ lighting towers
    for i, (x, y, rot) in enumerate(((5.77, 1.3, -90), (-0.76, 0.42, -50))):
        for o in S.light_tower(f'light_tower_{i}', h=3.4):
            geo.place(o, (x, y, 0), (0, 0, rot))
            C.move_to(o, col)

    # ------------------------------------------------------------ the four cameras
    cams = {
        # CAM-01, the gate: on the hut, faces coming in through the gate.
        'cam01': ((HUT[0] - 0.62, HUT[1] - 0.72, 2.35), (HW - 0.2, sum(GATE) / 2 - 0.3, 1.1)),
        # CAM-02, the groundworks and the scaffold: on its pole in the front corner.
        'cam02': ((-6.1, -3.1, 3.1), (-3.6, 0.0, 2.35)),
        # CAM-03, indoor: on a column at the back of the ground floor.
        'cam03': ((x1 - 0.25, y1 - 0.4, 2.2), (-4.3, 1.6, 0.4)),
        # CAM-04, the welding bay ("High-Risk Zone"): on its pole by the yard.
        'cam04': ((1.1, 1.62, 2.9), (0.8, 3.2, 0.4)),
    }
    pole = S.camera_pole('cam_pole_proto', h=3.0)
    C.move_to(pole, col)
    for role in ('cam02', 'cam04'):
        (x, y, _), _ = cams[role]
        geo.instance(pole, f'pole_{role}', (x, y, 0), col=col, role='set')
    geo.retire(pole)
    for role, (pos, look) in cams.items():
        c = props.wall_camera(f'cam_{role}')
        yaw = math.degrees(math.atan2(-(look[0] - pos[0]), look[1] - pos[1]))  # its lens looks along -Y
        geo.place(c, pos, (0, 0, yaw + 180))
        C.move_to(c, col)

    # ------------------------------------------------------------ what the page needs to know
    gm = (GATE[0] + GATE[1]) / 2
    spots = {
        # The gate: in by the north half, out by the south (lane spots are walked through).
        'gate_in': {'at': (HW - 1.1, gm + 0.35), 'lane': True},
        'gate_out': {'at': (HW - 1.1, gm - 0.35), 'lane': True},
        'gate_road_in': {'at': (HW - 0.35, gm + 0.35), 'lane': True},
        'gate_road_out': {'at': (HW - 0.35, gm - 0.35), 'lane': True},
        'guard': {'at': (HUT[0], HUT[1] + 0.05), 'face': face_to((0, 0), (0, -1)), 'fixed': True},
        'enrol': {'at': (HUT[0] - 0.05, HUT[1] - 0.96), 'face': face_to((0, 0), (0, 1))},
        # The groundworks.
        'rebar_0': {'at': (-5.25, -2.75), 'face': face_to((0, 0), (0.3, -1))},
        'rebar_1': {'at': (-3.85, -3.4), 'face': face_to((0, 0), (-0.3, 1))},
        'form_a': {'at': (-2.65, -2.25), 'face': face_to((0, 0), (0, -1))},
        'form_b': {'at': (-4.3, -1.45), 'face': face_to((0, 0), (-1, 0))},
        'mixer': {'at': (-1.45, -2.25), 'face': face_to((0, 0), (0.6, 1))},
        'barrow': {'at': (-2.70, -1.28), 'face': face_to((0, 0), (0, 1))},
        # The scaffold's foot and the posed figures on its lifts.
        'scaffold_foot': {'at': (x0 + 0.55, y0 - 1.25), 'face': face_to((0, 0), (0, 1))},
        'scaffold_1': {'at': (x0 + 1.5, y0 - 0.45), 'face': face_to((0, 0), (0, 1)), 'fixed': True},
        'scaffold_2': {'at': BARE, 'face': face_to((0, 0), (-0.75, -1)), 'fixed': True},
        # The ground floor, indoors.
        'blockwork': {'at': (x0 + 0.95, 2.1), 'face': face_to((0, 0), (-1, 0))},
        'blocks': {'at': (-4.9, 1.2), 'face': face_to((0, 0), (0, 1))},
        'mortar': {'at': (-3.9, 2.35), 'face': face_to((0, 0), (0, 1))},
        'trestle': {'at': (-2.42, 2.55), 'face': face_to((0, 0), (0, 1))},
        # The yard.
        'yard_blocks': {'at': (1.7, 0.25), 'face': face_to((0, 0), (0, 1))},
        'yard_bags': {'at': (3.65, 0.25), 'face': face_to((0, 0), (0, 1))},
        'timber': {'at': (0.35, -1.30), 'face': face_to((0, 0), (0, 1))},
        'skip': {'at': (3.78, -2.66), 'face': face_to((0, 0), (0, -1))},
        # The welding bay.
        'weld': {'at': (0.75, 2.58), 'face': face_to((0, 0), (0, 1))},
        'beam': {'at': (-0.15, 1.3), 'face': face_to((0, 0), (0, 1))},
        'bottles': {'at': (1.8, 3.12), 'face': face_to((0, 0), (0.3, 1))},
        'fire_bin': {'at': (2.0, 2.18), 'fixed': True},
        'extinguisher': {'at': (-0.5, 3.25), 'face': face_to((0, 0), (0, 1))},
        # The site office.
        'desk': {'at': (ox + 0.55, oy - 0.05), 'face': face_to((0, 0), (0, 1))},
        'plans': {'at': (ox - 0.85, oy - 0.25), 'face': face_to((0, 0), (0, 1))},
        'office_door': {'at': (ox - 2.0, oy + 0.05), 'lane': True},
        'van': {'at': (1.33, -0.75), 'face': face_to((0, 0), (1, 0))},
    }
    # Where people come and go: the road beyond the gate.
    portals = {'road': {'at': (HW - 0.1, gm), 'r': 0.45}}
    zones = {
        'gate': [(HW - 1.7, GATE[0] - 0.1), (HW - 0.05, GATE[0] - 0.1), (HW - 0.05, GATE[1] - 0.33), (HW - 1.7, GATE[1] - 0.33)],
        'groundworks': [(-HW + 0.3, -HD + 0.3), (-1.7, -HD + 0.3), (-1.7, -0.1), (-HW + 0.3, -0.1)],
        'ground_floor': [(x0 + 0.1, y0), (x1 - 0.05, y0), (x1 - 0.05, y1 - 0.05), (x0 + 0.1, y1 - 0.05)],
        'welding': [(wx0 - 0.1, wy0 - 0.9), (wx1, wy0 - 0.9), (wx1, wy1), (wx0 - 0.1, wy1)],
    }
    lines = {'gate': [(HW - 0.8, GATE[0] + 0.08), (HW - 0.8, GATE[1] - 0.08)]}
    cameras = {role: {'pos': pos, 'look': look, 'fov': 74, 'mount': 'wall'} for role, (pos, look) in cams.items()}
    paths = {}

    OR, YE = '#f2681c', '#d8dc2a'            # the two vests

    def worker(hair, top, skin, hair_c, vest, at, face, clip, phase, carry=(), name=None, wear=('hat', 'mask'), bottom='#6d6149', shoes='#a5713d'):
        e = {'body': 'body_w+vest', 'hair': hair, 'role': 'worker', 'wear': list(wear), 'carry': list(carry),
             'outfit': {'top': top, 'bottom': bottom, 'shoes': shoes, 'sole': '#2a2725', 'belt': '#4a2e1e', 'skin': skin, 'hair': hair_c, 'vest': vest, 'strip': '#dfe3e6', 'accent': '#f2bf22'},
             'clip': clip, 'at': at, 'face': face, 'phase': phase}
        if name:
            e['name'] = name
        return e

    def at(k):
        return spots[k]['at']

    def fc(k):
        return spots[k]['face']

    NAVY, GREY, SAND = '#3b4658', '#5a5f66', '#8a7654'
    cast = [
        # The guard in the hut, and the supervisor in the office.
        {'body': 'body_d', 'hair': 'crop', 'role': 'guard', 'fixed': True, 'wear': ['cap'], 'name': 'Suresh',
         'outfit': {'top': '#2b3a55', 'trim': '#a9bdd6', 'bottom': '#232a38', 'shoes': '#1d1b1c', 'belt': '#1d1b1c', 'skin': C.MAT['skin_c'], 'hair': '#141111', 'accent': '#2b3a55'},
         'clip': 'idle', 'at': at('guard'), 'face': fc('guard'), 'phase': 0.3},
        {'body': 'body_w+vest', 'hair': 'lowtail', 'role': 'supervisor', 'wear': ['hat', 'mask'], 'carry': ['clipboard'], 'name': 'Priya',
         'outfit': {'top': '#e9e5da', 'bottom': NAVY, 'shoes': '#8a5a34', 'sole': '#2a2725', 'belt': '#4a2e1e', 'skin': C.MAT['skin_b'], 'hair': '#1a1512', 'vest': YE, 'strip': '#dfe3e6', 'accent': '#f2f0ea'},
         'clip': 'type', 'at': at('desk'), 'face': fc('desk'), 'phase': 0.2},
        # Workers, one to a district.
        worker('crop', '#56657a', C.MAT['skin_c'], '#141111', OR, at('rebar_0'), fc('rebar_0'), 'hammer', 0.1, carry=('hammer',), name='Ravi'),
        worker('crop', '#7a4f3c', C.MAT['skin_b'], '#241c16', YE, at('form_a'), fc('form_a'), 'hammer', 0.5, carry=('hammer',), name='Arun', bottom=NAVY),
        worker('lowtail', '#4c5f45', C.MAT['skin_a'], '#4a2f1e', OR, at('blockwork'), fc('blockwork'), 'fold', 0.3, name='Meena', bottom=SAND),
        worker('crop', '#66705f', C.MAT['skin_c'], '#1c1612', YE, at('mortar'), fc('mortar'), 'sweep', 0.6, carry=('broom',), name='Karthik', bottom=GREY),
        worker('crop', '#37475c', C.MAT['skin_a'], '#3a2a20', OR, at('weld'), fc('weld'), 'weld', 0.2, carry=('torch',), name='Vijay'),
        worker('lowtail', '#9a6248', C.MAT['skin_b'], '#241c16', YE, at('yard_blocks'), fc('yard_blocks'), 'carry', 0.4, carry=('box',), name='Divya', bottom=NAVY),
        worker('crop', '#56698a', C.MAT['skin_c'], '#141111', OR, at('mixer'), fc('mixer'), 'idle', 0.7, name='Mani', bottom=SAND),
        # A new starter walking in from the road: not enrolled yet.
        worker('crop', '#8c2f3c', C.MAT['skin_b'], '#1a1512', YE, (HW - 1.3, gm + 0.35), face_to((0, 0), (-1, 0)), 'walk', 0.0, name='new starter', bottom=NAVY),
        # On the scaffold and on the next bay's boards: posed, working.
        worker('crop', '#56657a', C.MAT['skin_a'], '#5a3a26', OR, at('scaffold_1'), fc('scaffold_1'), 'hammer', 0.35, carry=('hammer',), name='Anil', bottom=GREY),
        worker('lowtail', '#4c5f45', C.MAT['skin_c'], '#141111', YE, at('scaffold_2'), fc('scaffold_2'), 'idle', 0.55, name='Lakshmi'),
    ]
    # One stands on the scaffold's first lift, one on the boards of the next bay (heights for the page).
    cast[-2]['role'] = 'scaffolder'
    cast[-2]['lift'] = LIFTS[0] + 0.064
    cast[-1]['role'] = 'scaffolder'
    cast[-1]['lift'] = DECK_Z + 0.04

    return {'plinth': {k: v for k, v in base.items() if k != 'parts'}, 'anchors': {}, 'paths': paths, 'cast': cast,
            'spots': spots, 'zones': zones, 'cameras': cameras, 'lines': lines, 'portals': portals}
