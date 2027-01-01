"""
The construction-site kit: a building site at architectural-model density,
for ConstructSafe. Each builder returns ONE joined object, origin at its
footprint centre on the ground (z = 0), facing -Y (its front), like the
retail kit, so a scene can place it or instance it.

Photo textures (plywood, corrugated iron, concrete, rust) where a camera
would see grain; flat colours where it wouldn't (hi-vis, painted plant,
galvanised tube). Anything lit live on the page (role 'prop' or 'dyn') uses
flat colours only: photo textures survive only on the baked set.
"""

from __future__ import annotations

import math

import common as C
from kit import geo

GALV = '#8f969c'       # galvanised scaffold tube
HIVIS = '#ff7a1a'      # hi-vis orange
PLANT = '#f2b21b'      # construction-plant yellow
CONCRETE = '#b9b4ab'
BOARD = '#b98f5a'      # scaffold board timber


def _join(parts, name, role='set', **extras):
    return geo.parts_to(parts, name, role=role, **extras)


def galv(name='galv'):
    return geo.pbr(name, GALV, rough=0.38, metal=0.8)


def plywood(name='plywood', tint='#c9a878', scale=0.6):
    return geo.textured(name, 'plywood', tint=tint, rough=0.7, scale=scale)


def corrugated(name='corrugated', tint='#d9dcdf', scale=0.5):
    return geo.textured(name, 'box_profile_metal_sheet', tint=tint, rough=0.5, scale=scale, metal=0.3)


def concrete(name='concrete', tint=CONCRETE, scale=0.8):
    return geo.textured(name, 'concrete_wall_008', tint=tint, rough=0.85, scale=scale)


def rust(name='rust', tint='#7a4a33', scale=0.4):
    return geo.textured(name, 'rusty_metal_02', tint=tint, rough=0.75, scale=scale, metal=0.4)


# ---------------------------------------------------------------- the perimeter

def hoarding(name='hoarding', w=3.0, h=1.9, band='#1f6f4a', tint='#d6c3a0'):
    """A plywood site hoarding panel between two posts, with a painted band."""
    ply = plywood(f'{name}_ply', tint=tint)
    paint = geo.pbr(f'{name}_band', band, rough=0.6)
    post = geo.pbr('hoarding_post', '#3a3a3e', rough=0.6)
    parts = [
        geo.box(f'{name}_panel', (w, 0.025, h), (0, 0, 0.02), material=ply, bev=0.004),
        geo.box(f'{name}_band', (w, 0.028, 0.32), (0, 0, h - 0.5), material=paint, bev=0.002),
    ]
    for x in (-w / 2, w / 2):
        parts.append(geo.box(f'{name}_post_{x:.1f}', (0.08, 0.08, h + 0.05), (x, 0.05, 0), material=post, bev=0.01))
    return _join(parts, name)


def heras(name='heras', w=3.3, h=2.0):
    """A temporary mesh fence panel on its two concrete feet: see-through."""
    tube = galv(f'{name}_tube')
    mesh = geo.pbr(f'{name}_mesh', '#9aa1a6', rough=0.45, metal=0.7)
    foot = geo.pbr('heras_foot', '#6f6c68', rough=0.9)
    parts = []
    z0 = 0.12
    for x in (-w / 2 + 0.03, w / 2 - 0.03):
        parts.append(geo.tube(f'{name}_upright_{x:.1f}', [(x, 0, z0), (x, 0, z0 + h)], 0.02, material=tube))
        parts.append(geo.box(f'{name}_foot_{x:.1f}', (0.18, 0.6, 0.12), (x, 0, 0), material=foot, bev=0.02))
    for z in (z0 + 0.02, z0 + h - 0.02):
        parts.append(geo.tube(f'{name}_rail_{z:.1f}', [(-w / 2 + 0.03, 0, z), (w / 2 - 0.03, 0, z)], 0.02, material=tube))
    # The mesh, as thin bars: a grid the camera can see through.
    n = 16
    for i in range(1, n):
        x = -w / 2 + w * i / n
        parts.append(geo.box(f'{name}_v{i}', (0.006, 0.006, h - 0.04), (x, 0, z0 + 0.02), material=mesh, bev=0))
    for j in range(1, 7):
        z = z0 + h * j / 7
        parts.append(geo.box(f'{name}_h{j}', (w - 0.06, 0.006, 0.006), (0, 0, z), material=mesh, bev=0))
    return _join(parts, name, role='prop')


def sign_board(name, lines, w=0.9, h=0.6, ink='#f4f2ea', paper='#1f5fb4', size=0.05, post=True):
    """A site sign on two posts (or wall-mounted): coloured panel, white text."""
    panel = geo.pbr(f'{name}_panel', paper, rough=0.5)
    inkm = geo.pbr(f'{name}_ink', ink, rough=0.5)
    z0 = 1.0 if post else 0.0
    parts = [geo.box(f'{name}_board', (w, 0.02, h), (0, 0, z0), material=panel, bev=0.004)]
    lh = h / (len(lines) + 1)
    for i, line in enumerate(lines):
        parts.append(geo.text(f'{name}_t{i}', line, size=size, depth=0.002, loc=(0, -0.012, z0 + h - lh * (i + 1)), material=inkm))
    if post:
        pm = galv(f'{name}_post')
        for x in (-w / 2 + 0.05, w / 2 - 0.05):
            parts.append(geo.box(f'{name}_p{x:.1f}', (0.05, 0.05, z0 + 0.02), (x, 0.03, 0), material=pm, bev=0.006))
    return _join(parts, name)


# ---------------------------------------------------------------- the building

def scaffold(name='scaffold', length=3.2, depth=0.95, lifts=(1.25, 2.5), bays=3, ladder_bay=0, top_rails=True):
    """An independent tube-and-fitting scaffold: standards, ledgers and
    transoms, a brace per bay, boards and toe boards at each lift, double
    guardrails, and a ladder through the first lift. Runs along X, its
    working side facing -Y. `top_rails`: guardrails on the top lift; without
    them nothing stands above its boards."""
    tube = galv(f'{name}_tube')
    board = geo.textured(f'{name}_board', 'plywood', tint=BOARD, rough=0.8, scale=0.4)
    toe = geo.pbr(f'{name}_toe', '#c9a04a', rough=0.7)
    base = geo.pbr(f'{name}_baseplate', '#55585c', rough=0.6, metal=0.5)
    parts = []
    xs = [-length / 2 + length * i / bays for i in range(bays + 1)]
    ys = (-depth / 2, depth / 2)
    r = 0.024
    top = lifts[-1] + (1.05 if top_rails else 0.1)
    for x in xs:
        for y in ys:
            parts.append(geo.tube(f'{name}_std_{x:.2f}_{y:.2f}', [(x, y, 0.02), (x, y, top)], r, material=tube, resolution=2))
            parts.append(geo.box(f'{name}_plate_{x:.2f}_{y:.2f}', (0.16, 0.16, 0.02), (x, y, 0), material=base, bev=0.004))
    levels = [0.18] + list(lifts)
    for z in levels:
        for y in ys:
            parts.append(geo.tube(f'{name}_ledger_{z:.2f}_{y:.2f}', [(xs[0], y, z), (xs[-1], y, z)], r, material=tube, resolution=2))
        for x in xs:
            parts.append(geo.tube(f'{name}_transom_{z:.2f}_{x:.2f}', [(x, ys[0], z), (x, ys[1], z)], r, material=tube, resolution=2))
    for z in lifts:
        # Five boards across, a toe board and two guardrails on the open side.
        for k in range(5):
            y = ys[0] + 0.05 + (depth - 0.1) * (k + 0.5) / 5
            parts.append(geo.box(f'{name}_board_{z:.2f}_{k}', (length + 0.1, (depth - 0.14) / 5, 0.04), (0, y, z + r), material=board, bev=0.006))
        parts.append(geo.box(f'{name}_toe_{z:.2f}', (length, 0.03, 0.15), (0, ys[0] - 0.02, z + r + 0.04), material=toe, bev=0.004))
        for dz in (0.5, 0.95) if top_rails or z < lifts[-1] else ():
            parts.append(geo.tube(f'{name}_guard_{z:.2f}_{dz}', [(xs[0], ys[0] - 0.04, z + dz), (xs[-1], ys[0] - 0.04, z + dz)], r, material=tube, resolution=2))
            parts.append(geo.tube(f'{name}_guardend_{z:.2f}_{dz}', [(xs[0] - 0.04, ys[0], z + dz), (xs[0] - 0.04, ys[1], z + dz)], r, material=tube, resolution=2))
    # A face brace per bay on the back.
    for i in range(bays):
        parts.append(geo.tube(f'{name}_brace_{i}', [(xs[i], ys[1] + 0.04, 0.2), (xs[i + 1], ys[1] + 0.04, lifts[0])], r * 0.9, material=tube, resolution=2))
    # A ladder up through the first lift, tied to the end frame.
    lx = xs[ladder_bay] + 0.35
    ly = ys[1] - 0.18
    for dx in (-0.2, 0.2):
        parts.append(geo.box(f'{name}_ladder_{dx}', (0.05, 0.05, lifts[0] + 1.0), (lx + dx, ly, 0), material=geo.pbr('ladder_alu', '#c7cbce', rough=0.4, metal=0.7), bev=0.006))
    for k in range(int((lifts[0] + 0.9) / 0.28)):
        parts.append(geo.box(f'{name}_rung_{k}', (0.4, 0.03, 0.03), (lx, ly, 0.25 + k * 0.28), material=geo.pbr('ladder_alu', '#c7cbce', rough=0.4, metal=0.7), bev=0.004))
    return _join(parts, name)


def rebar_mat(name='rebar', w=2.4, d=1.6, spacing=0.2, h=0.12):
    """A mat of reinforcing bar on chairs, ready for a pour."""
    bar = rust(f'{name}_bar')
    chair = geo.pbr('rebar_chair', '#3f3f44', rough=0.6)
    parts = []
    nx = int(w / spacing)
    ny = int(d / spacing)
    for i in range(nx + 1):
        x = -w / 2 + w * i / nx
        parts.append(geo.box(f'{name}_y{i}', (0.014, d, 0.014), (x, 0, h), material=bar, bev=0))
    for j in range(ny + 1):
        y = -d / 2 + d * j / ny
        parts.append(geo.box(f'{name}_x{j}', (w, 0.014, 0.014), (0, y, h + 0.014), material=bar, bev=0))
    for i in range(0, nx + 1, 3):
        for j in range(0, ny + 1, 3):
            parts.append(geo.box(f'{name}_chair_{i}_{j}', (0.05, 0.05, h), (-w / 2 + w * i / nx, -d / 2 + d * j / ny, 0), material=chair, bev=0.004))
    # Walked on (people step between the bars): not in the way on the floor plan.
    return _join(parts, name, passable=1)


def starter_bars(name='starters', n=4, h=0.9):
    """Bars standing up out of a footing, capped for safety."""
    bar = rust(f'{name}_bar')
    cap = geo.pbr('rebar_cap', HIVIS, rough=0.6)
    parts = []
    for i in range(n):
        for j in range(2):
            x = -0.15 + 0.3 * i / max(1, n - 1)
            y = -0.08 + 0.16 * j
            parts.append(geo.cyl(f'{name}_{i}_{j}', 0.008, h, (x, y, 0), material=bar, verts=8, bev=0))
            parts.append(geo.sphere(f'{name}_cap_{i}_{j}', 0.022, (x, y, h), material=cap, seg=8))
    return _join(parts, name)


def formwork(name='formwork', w=1.6, d=1.0, h=0.5):
    """A plywood box for a footing, open at the top, braced with timber."""
    ply = plywood(f'{name}_ply', tint='#c29a64')
    timber = geo.pbr('formwork_timber', '#a57b4a', rough=0.8)
    parts = [
        geo.box(f'{name}_front', (w, 0.02, h), (0, -d / 2, 0), material=ply, bev=0.003),
        geo.box(f'{name}_back', (w, 0.02, h), (0, d / 2, 0), material=ply, bev=0.003),
        geo.box(f'{name}_l', (0.02, d, h), (-w / 2, 0, 0), material=ply, bev=0.003),
        geo.box(f'{name}_r', (0.02, d, h), (w / 2, 0, 0), material=ply, bev=0.003),
    ]
    for x in (-w / 3, w / 3):
        parts.append(geo.box(f'{name}_strut_{x:.1f}', (0.05, 0.05, 0.6), (x, -d / 2 - 0.18, 0), rot=(35, 0, 0), material=timber, bev=0.006))
    return _join(parts, name)


# ---------------------------------------------------------------- plant and vehicles

def mixer(name='mixer'):
    """A site drum mixer on its stand (the drum is built separately, to turn)."""
    frame = geo.pbr('mixer_frame', '#d23b2a', rough=0.45, metal=0.3)
    parts = [
        geo.box(f'{name}_chassis', (0.9, 0.35, 0.08), (0, 0, 0.32), material=frame, bev=0.01),
        geo.box(f'{name}_post', (0.08, 0.08, 0.55), (0.3, 0, 0.36), material=frame, bev=0.008),
        geo.box(f'{name}_motor', (0.26, 0.3, 0.22), (-0.3, 0, 0.4), material=frame, bev=0.02),
        geo.tube(f'{name}_tow', [(-0.45, 0, 0.35), (-0.75, 0, 0.3)], 0.02, material=frame),
    ]
    for y in (-0.24, 0.24):
        parts.append(wheel_(f'{name}_wheel_{y}', 0.16, 0.08, (0.05, y, 0.16), 'y', '#d23b2a'))
    return _join(parts, name)


def mixer_drum(name='mixer_drum'):
    """The mixer's drum, origin on its axis: lit live, it turns on the page."""
    drum = geo.pbr('mixer_drum', '#e24a33', rough=0.4, metal=0.3)
    # A round bowl, a band where its halves are bolted, a cone to an open mouth.
    bowl = [(0.0, -0.3), (0.08, -0.298), (0.15, -0.283), (0.21, -0.248), (0.257, -0.195), (0.287, -0.13), (0.299, -0.06), (0.300, -0.022), (0.312, -0.018), (0.312, 0.018), (0.300, 0.022), (0.289, 0.07), (0.250, 0.16),
            (0.205, 0.255), (0.180, 0.305), (0.186, 0.325), (0.176, 0.335), (0.164, 0.325), (0.160, 0.28), (0.200, 0.18), (0.225, 0.08), (0.0, 0.04)]
    o = geo.lathe(f'{name}_shell', bowl, material=drum, segments=40)
    ring = geo.lathe(f'{name}_gear', [(0.300, -0.052), (0.326, -0.052), (0.326, -0.030), (0.300, -0.030)], material=geo.pbr('mixer_rim', '#2b2b2e', rough=0.5), segments=40)
    bolts = [geo.sphere(f'{name}_bolt_{k}', 0.012, (0.314 * math.cos(k * math.pi / 6), 0.314 * math.sin(k * math.pi / 6), 0), material=geo.pbr('mixer_rim', '#2b2b2e', rough=0.5), seg=8) for k in range(12)]
    return _join([o, ring] + bolts, name, role='dyn')


# The excavator's plates, seen from its side: (x, z) in metres; it looks towards -X.
def track_line(half=1.0, r=0.21, lugs=30, lug=0.022):
    """A crawler track: a loop round two wheels, with a lug on every shoe."""
    straight = 2 * (half - r)
    total = 2 * straight + 2 * math.pi * r

    def at(s, out):
        s %= total
        if s < straight:
            return (-straight / 2 + s, 2 * r + out)
        s -= straight
        if s < math.pi * r:
            a = math.pi / 2 - s / r
            return (straight / 2 + (r + out) * math.cos(a), r + (r + out) * math.sin(a))
        s -= math.pi * r
        if s < straight:
            return (straight / 2 - s, -out)
        a = -math.pi / 2 - (s - straight) / r
        return (-straight / 2 + (r + out) * math.cos(a), r + (r + out) * math.sin(a))
    step = total / lugs
    return [(x, z + lug) for k in range(lugs) for x, z in (at(step * (k + 0.12), 0), at(step * (k + 0.24), lug), at(step * (k + 0.76), lug), at(step * (k + 0.88), 0))]


def limb(line, steps=4):
    """A boom or an arm: a smooth middle line of (x, z, half its depth) as an outline."""
    out = []
    for k in range(len(line) - 1):
        a, b, c, d = (line[min(max(k + e, 0), len(line) - 1)] for e in (-1, 0, 1, 2))
        for i in range(steps + (k == len(line) - 2)):
            t = i / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - u) * t * t + (3 * q - p - 3 * r + u) * t ** 3) for p, q, r, u in zip(a, b, c, d)))
    left, right = [], []
    for k, (x, z, h) in enumerate(out):
        (x0, z0, _), (x1, z1, _) = out[max(k - 1, 0)], out[min(k + 1, len(out) - 1)]
        n = math.hypot(x1 - x0, z1 - z0)
        nx, nz = -(z1 - z0) / n, (x1 - x0) / n
        left.append((x + nx * h, z + nz * h))
        right.append((x - nx * h, z - nz * h))
    return left + right[::-1]


BOOM = [(-0.50, 0.92, 0.10), (-0.84, 1.42, 0.13), (-1.20, 1.82, 0.14), (-1.62, 2.00, 0.12), (-2.22, 1.92, 0.08)]
ARM = [(-2.12, 2.24, 0.045), (-2.22, 1.92, 0.095), (-2.42, 1.36, 0.075), (-2.62, 0.80, 0.045)]
HINGE = (-2.62, 0.80)          # the bucket hangs here
BACK = [(0.06, 0.05), (-0.10, 0.08), (-0.22, 0.03), (-0.305, -0.08), (-0.325, -0.20), (-0.26, -0.32), (-0.13, -0.385), (0.10, -0.39)]
CHEEK = BACK + [(0.075, -0.30), (0.02, -0.14)]
RAMS = [((-0.76, 0.66), (-1.27, 1.70), 0.042), ((-1.14, 2.11), (-2.12, 2.24), 0.036), ((-2.36, 1.90), (-2.88, 1.05), 0.034)]       # the boom's (one each side), the arm's, the bucket's


def excavator(name='excavator'):
    """A compact excavator: crawler tracks with their wheels, a turntable, a
    round-backed house with its counterweight, a glazed cab, and a boom, an arm
    and a bucket cut as plates, with the rams that move them."""
    yel = geo.pbr('plant_yellow', PLANT, rough=0.45, metal=0.2)
    dark = geo.pbr('plant_dark', '#2a2b2e', rough=0.7)
    track = geo.pbr('plant_track', '#46464a', rough=0.75)
    steel = geo.pbr('plant_steel', '#7b7973', rough=0.55, metal=0.3)
    glass = geo.pbr('cab_glass', '#1d2a33', rough=0.1, alpha=0.6)
    chrome = geo.pbr('ram_chrome', '#d6d9dc', rough=0.2, metal=1.0)
    hivis = geo.pbr('plant_stripe', HIVIS, rough=0.5)
    parts = []

    def plate(what, line, y, t, material, bev=0.0):
        n = len(line)
        o = geo.mesh(f'{name}_{what}', [(x, y - t / 2, z) for x, z in line] + [(x, y + t / 2, z) for x, z in line],
                     [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], material=material)
        parts.append(geo.bevel(o, bev, segments=2) if bev else o)

    def wheel(what, x, z, r, y, t, material):
        parts.append(geo.cyl(f'{name}_{what}', r, t, (x, y, z - t / 2), rot=(90, 0, 0), material=material, verts=18, bev=0.008 if r > 0.1 else 0))

    def ram(what, a, b, r, y, share=0.56):
        m = tuple(p + (q - p) * share for p, q in zip(a, b))
        parts.append(geo.tube(f'{name}_{what}_barrel', [(a[0], y, a[1]), (m[0], y, m[1])], r, material=dark, resolution=2))
        parts.append(geo.tube(f'{name}_{what}_rod', [(m[0], y, m[1]), (b[0], y, b[1])], r * 0.52, material=chrome, resolution=2))

    # ---- the undercarriage
    for y in (-0.55, 0.55):
        out = y + math.copysign(0.19, y)
        plate(f'track_{y}', track_line(), y, 0.38, track)
        for x in (-0.79, 0.79):
            wheel(f'drive_{y}_{x}', x, 0.232, 0.155, out, 0.07, steel)
            wheel(f'hub_{y}_{x}', x, 0.232, 0.06, out, 0.11, dark)
        parts.append(geo.box(f'{name}_frame_{y}', (1.16, 0.05, 0.13), (0, out, 0.20), material=yel, bev=0.012))
        for x in (-0.42, 0.0, 0.42):
            wheel(f'roller_{y}_{x}', x, 0.125, 0.075, out, 0.06, steel)
    parts.append(geo.cyl(f'{name}_ring', 0.52, 0.12, (0, 0, 0.44), material=dark, verts=28, bev=0.01))

    # ---- the house
    def round_back(x0, x1, half, r):
        arc = [(x1 - r + r * math.cos(a), half - r + r * math.sin(a)) for a in (math.radians(90 - 15 * k) for k in range(7))]
        return [(x0, -half), *[(x, -y) for x, y in arc], *arc[::-1], (x0, half)]
    parts += [
        geo.box(f'{name}_deck', (1.70, 1.30, 0.14), (0.10, 0, 0.55), material=yel, bev=0.03),
        geo.extrude(f'{name}_cover', round_back(0.12, 1.02, 0.60, 0.28), 0.43, z=0.69, material=yel, bev=0.035),
        geo.extrude(f'{name}_weight', round_back(0.62, 1.17, 0.655, 0.36), 0.36, z=0.57, material=track, bev=0.03),
        geo.tube(f'{name}_rail', [(0.20, -0.50, 1.11), (0.20, -0.50, 1.31), (0.88, -0.50, 1.31), (0.88, -0.50, 1.11)], 0.015, material=dark, resolution=2),
        geo.cyl(f'{name}_exhaust', 0.036, 0.24, (0.62, 0.30, 1.10), material=dark, verts=14, bev=0.006),
    ]
    for side in (-1, 1):
        parts.append(geo.box(f'{name}_stripe_{side}', (0.62, 0.012, 0.045), (0.44, side * 0.602, 1.02), material=hivis, bev=0))
        for k in range(4):
            parts.append(geo.box(f'{name}_louvre_{side}_{k}', (0.30, 0.014, 0.018), (0.34, side * 0.602, 0.78 + 0.05 * k), material=dark, bev=0))

    # ---- the cab
    y0, y1 = -0.20, 0.63      # (clear of the boom's ram beside it)
    mid = (y0 + y1) / 2
    plate('cab_foot', [(-0.80, 0.68), (0.08, 0.68), (0.08, 1.12), (-0.80, 1.12)], mid, y1 - y0, yel, 0.03)
    plate('cab_glass', [(-0.775, 1.11), (0.05, 1.11), (0.05, 1.91), (-0.615, 1.91)], mid, y1 - y0 - 0.05, glass)
    plate('cab_roof', [(-0.72, 1.90), (0.13, 1.90), (0.13, 1.95), (0.06, 1.99), (-0.63, 1.99), (-0.72, 1.95)], mid, y1 - y0 + 0.05, yel, 0.015)
    for y in (y0 + 0.02, y1 - 0.02):
        plate(f'pillar_front_{y:.2f}', [(-0.80, 1.11), (-0.735, 1.11), (-0.575, 1.91), (-0.64, 1.91)], y, 0.045, yel)
        plate(f'pillar_door_{y:.2f}', [(-0.27, 1.11), (-0.22, 1.11), (-0.22, 1.91), (-0.27, 1.91)], y, 0.045, yel)
        plate(f'pillar_back_{y:.2f}', [(0.015, 1.11), (0.08, 1.11), (0.08, 1.91), (0.015, 1.91)], y, 0.045, yel)
    parts.append(geo.box(f'{name}_seat', (0.36, 0.40, 0.42), (-0.12, mid, 1.13), material=dark, bev=0.05))
    parts.append(geo.cyl(f'{name}_beacon', 0.045, 0.08, (-0.05, y0 + 0.16, 1.99), material=hivis, verts=14, bev=0.012))
    for y in (y0 + 0.12, y1 - 0.12):
        parts.append(geo.box(f'{name}_lamp_{y:.2f}', (0.04, 0.12, 0.06), (-0.715, y, 1.995), material=geo.pbr('plant_lamp', '#f4efe2', rough=0.3), bev=0))

    # ---- boom, arm and bucket, their middle beside the cab
    y = -0.385
    plate('boom', limb(BOOM), y, 0.17, yel, 0.014)
    plate('arm', limb(ARM), y, 0.135, yel, 0.012)
    for s_ in (-1, 1):
        plate(f'foot_{s_}', [(-0.70, 0.66), (-0.32, 0.66), (-0.42, 1.02), (-0.58, 1.02)], y + s_ * 0.10, 0.025, yel)
        ram(f'lift_{s_}', *RAMS[0], y + s_ * 0.118)
        for e in (-1, 1):      # (what the ram stands on: two lugs at the deck's front)
            plate(f'lug_{s_}_{e}', [(-0.69, 0.56), (-0.69, 0.71), (-0.77, 0.72), (-0.815, 0.67), (-0.79, 0.61)], y + s_ * 0.118 + e * 0.054, 0.02, yel)
    for what, x, z, r in (('pin_foot', -0.50, 0.92, 0.05), ('pin_ram', *RAMS[0][0], 0.028), ('pin_elbow', -2.22, 1.92, 0.05), ('pin_bucket', *HINGE, 0.042), ('pin_lift', *RAMS[0][1], 0.036)):
        wheel(what, x, z, r, y, dict(pin_elbow=0.22, pin_ram=0.37).get(what, 0.30), dark)
    plate('crowd_foot', [(-1.34, 1.94), (-1.06, 1.84), (-1.09, 2.12), (-1.18, 2.14)], y, 0.05, yel)
    ram('crowd', *RAMS[1], y)
    ram('curl', *RAMS[2], y)
    plate('link', [(-2.905, 1.06), (-2.86, 1.07), (-2.735, 0.84), (-2.78, 0.82)], y, 0.10, dark)
    plate('knee', [(-2.89, 1.09), (-2.86, 1.03), (-2.53, 0.93), (-2.55, 1.00)], y, 0.16, dark)
    hang = lambda line: [(HINGE[0] + a, HINGE[1] + b) for a, b in line]
    wide = 0.56
    inner = [(a + 0.026 * (0.05 - a) / 0.35, b + 0.026 * (-0.15 - b) / 0.24) for a, b in BACK]
    plate('bucket', hang(BACK + inner[::-1]), y, wide, steel)
    for s_ in (-1, 1):
        plate(f'cheek_{s_}', hang(CHEEK), y + s_ * (wide / 2 - 0.012), 0.026, steel)
        plate(f'ear_{s_}', hang([(0.05, 0.06), (0.03, -0.06), (-0.17, -0.02), (-0.14, 0.10), (-0.02, 0.09)]), y + s_ * 0.10, 0.025, steel)
    for k in range(5):
        plate(f'tooth_{k}', hang([(0.07, -0.402), (0.07, -0.352), (0.185, -0.392)]), y + (k - 2) * 0.12, 0.055, dark)
    return _join(parts, name)


def wheel_(name, r, w, at, axis='x', rim='#a9adb2', seg=26):
    """A wheel: a tyre with round shoulders and two grooves round its tread, a
    dished steel rim on both sides and its hub. `at`: its middle."""
    tyre, steel = geo.pbr('tyre', '#1b1b1d', rough=0.85), geo.pbr(f'rim_steel_{rim[1:]}', rim, rough=0.35, metal=0.9)
    h, g, k = w / 2, r * 0.05, r * 0.60
    side = [(k, 0.66 * h), (k + 0.12 * r, 0.94 * h), (0.84 * r, h), (0.95 * r, 0.84 * h), (r, 0.58 * h)]
    tread = [(r, 0.34 * h), (r - g, 0.30 * h), (r - g, 0.18 * h), (r, 0.14 * h)]
    half = side + tread
    parts = [geo.lathe(f'{name}_tyre', half + [(x, -z) for x, z in reversed(half)], material=tyre, segments=seg)]
    dish = [(k * 1.02, 0.70 * h), (k * 0.92, 0.72 * h), (k * 0.84, 0.36 * h), (k * 0.45, 0.30 * h), (k * 0.36, 0.62 * h), (k * 0.20, 0.72 * h), (0.0, 0.72 * h)]
    parts.append(geo.lathe(f'{name}_rim_a', dish, material=steel, segments=seg))
    parts.append(geo.lathe(f'{name}_rim_b', [(x, -z) for x, z in reversed(dish)], material=steel, segments=seg))
    o = C.join(parts, name)
    return geo.place(o, at, (0, 90, 0) if axis == 'x' else (90, 0, 0))


def van(name='site_van'):
    """A white panel van with the contractor's stripe, lit live (it drives in
    and out through the gate): a pressed body with arches over its wheels,
    a raked windscreen, cab windows, doors, lamps and bumpers."""
    body = geo.pbr('van_white', '#eceae4', rough=0.35, metal=0.1)
    stripe = geo.pbr('van_stripe', HIVIS, rough=0.5)
    glass = geo.pbr('van_glass', '#1c2530', rough=0.1)
    dark = geo.pbr('van_bumper', '#26272a', rough=0.55)
    seam = geo.pbr('van_seam', '#8d8b85', rough=0.7)
    lamp = geo.pbr('van_lens', '#c3ced6', rough=0.06)
    red = geo.pbr('van_lens_red', '#a81d17', rough=0.12)

    def ring(y, w, z0, z1, r):
        """A rounded box seen from the front, 24 points."""
        pts = []
        for cx, cz, a0 in ((w - r, z1 - r, 0), (-w + r, z1 - r, 90), (-w + 0.04, z0 + 0.04, 180), (w - 0.04, z0 + 0.04, 270)):
            q = r if a0 < 180 else 0.04
            pts += [(cx + q * math.cos(math.radians(a0 + k * 18)), y, cz + q * math.sin(math.radians(a0 + k * 18))) for k in range(6)]
        return pts
    shell = geo.loft(f'{name}_body', [ring(*v) for v in (
        (1.500, 0.450, 0.32, 1.270, 0.08), (1.485, 0.478, 0.30, 1.305, 0.09), (1.440, 0.494, 0.285, 1.325, 0.10), (1.300, 0.500, 0.28, 1.335, 0.10), (-0.700, 0.500, 0.28, 1.335, 0.10),
        (-0.790, 0.498, 0.28, 1.315, 0.11), (-1.170, 0.490, 0.28, 0.865, 0.10), (-1.240, 0.488, 0.28, 0.815, 0.10), (-1.500, 0.478, 0.28, 0.745, 0.10), (-1.620, 0.462, 0.285, 0.690, 0.11),
        (-1.680, 0.435, 0.30, 0.610, 0.11), (-1.700, 0.400, 0.33, 0.540, 0.09))], material=body)
    parts = [shell]
    # The windscreen lies in the slope between the roof and the bonnet; its wipers on it.
    slope = math.degrees(math.atan2(0.45, 0.38))
    parts.append(geo.box(f'{name}_screen', (0.84, 0.52, 0.014), (0, -0.984, 1.086), rot=(slope, 0, 0), material=glass, bev=0.005))
    for x in (-0.2, 0.16):
        parts.append(geo.tube(f'{name}_wiper_{x}', [(x, -1.172, 0.886), (x + 0.17, -1.118, 0.956)], 0.006, material=dark, resolution=1))
    for s in (-1, 1):
        # Cab windows, doors, the stripe: a hair proud of the side.
        pane = [(-1.115, 0.845), (-0.660, 0.845), (-0.660, 1.205), (-0.845, 1.205)]
        o = geo.extrude(f'{name}_pane_{s}', pane if s > 0 else pane[::-1], 0.008, material=glass, bev=0)
        o.matrix_world = geo.Matrix(((0, 0, s, s * 0.4965), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        parts.append(o)
        for y, z0, h in ((-0.600, 0.34, 0.94), (0.340, 0.34, 0.94), (-1.150, 0.52, 0.30)):
            parts.append(geo.box(f'{name}_seam_{s}_{y}', (0.004, 0.008, h), (s * (0.4995 if y > -1 else 0.4915), y, z0), material=seam, bev=0))
        parts.append(geo.box(f'{name}_rail_{s}', (0.008, 1.10, 0.018), (s * 0.501, 0.90, 0.93), material=seam, bev=0.003))
        for y in (-0.68, -0.50):
            parts.append(geo.box(f'{name}_handle_{s}_{y}', (0.016, 0.09, 0.02), (s * 0.505, y, 0.76), material=dark, bev=0.004))
        parts.append(geo.box(f'{name}_stripe_{s}', (0.006, 1.90, 0.07), (s * 0.5005, 0.42, 0.60), material=stripe, bev=0))
        parts.append(geo.box(f'{name}_mirror_{s}', (0.07, 0.05, 0.13), (s * 0.520, -1.06, 0.84), material=dark, bev=0.014))
        parts.append(geo.box(f'{name}_bezel_{s}', (0.172, 0.04, 0.122), (s * 0.335, -1.664, 0.534), rot=(0, 0, s * 14), material=dark, bev=0.02))
        parts.append(geo.box(f'{name}_lamp_{s}', (0.15, 0.05, 0.10), (s * 0.335, -1.668, 0.545), rot=(0, 0, s * 14), material=lamp, bev=0.02))
        parts.append(geo.box(f'{name}_tail_{s}', (0.05, 0.03, 0.24), (s * 0.440, 1.490, 0.62), material=red, bev=0.01))
        parts.append(geo.box(f'{name}_sill_{s}', (0.03, 1.66, 0.06), (s * 0.492, 0.0, 0.262), material=dark, bev=0.01))
        for y in (-1.1, 1.1):
            # The arch: dark inside, with a lip of trim round it.
            arch = geo.cyl(f'{name}_arch_{s}_{y}', 0.235, 0.03, (s * 0.487, y, 0.2 - 0.015), rot=(0, 90, 0), material=geo.pbr('van_arch', '#0d0d0f', rough=1.0), verts=32, bev=0)
            lip = [(s * 0.500, y + 0.238 * math.cos(a), 0.2 + 0.238 * math.sin(a)) for a in (math.radians(20 + 140 * k / 12) for k in range(13))]
            parts += [arch, geo.tube(f'{name}_lip_{s}_{y}', lip, 0.013, material=dark, resolution=2)]
            parts.append(wheel_(f'{name}_wheel_{s}_{y}', 0.2, 0.13, (s * 0.462, y, 0.2)))
    parts += [
        geo.box(f'{name}_bumper', (0.90, 0.10, 0.13), (0, -1.675, 0.27), material=dark, bev=0.03),
        geo.box(f'{name}_step', (0.92, 0.07, 0.10), (0, 1.490, 0.27), material=dark, bev=0.02),
        geo.box(f'{name}_grille', (0.40, 0.02, 0.07), (0, -1.694, 0.455), material=dark, bev=0.006),
        geo.box(f'{name}_plate', (0.26, 0.01, 0.055), (0, -1.728, 0.31), material=geo.pbr('van_plate', '#efe9d6', rough=0.5), bev=0.002),
        geo.box(f'{name}_doors', (0.006, 0.004, 0.86), (0, 1.5005, 0.38), material=seam, bev=0),
        geo.box(f'{name}_rear', (0.05, 0.02, 0.12), (0.06, 1.505, 0.72), material=dark, bev=0.005),
    ]
    return _join(parts, name, role='dyn')


# ---------------------------------------------------------------- cabins

def cabin(name='cabin', w=3.2, d=2.2, h=2.45, door_side='right', window=True, open_front=True, roof=None, tint='#e3e1d8'):
    """A portable site cabin (a portakabin): corrugated walls on a steel skid,
    a flat roof, a doorway in one end wall (`door_side`) and a window. With
    `open_front`, the front wall is cut away at 0.9 m (a model's cabin) so the
    inside reads from the camera; a cut-away cabin has no roof either (`roof`
    defaults to not `open_front`), as a model's rooms don't."""
    wall = corrugated(f'{name}_wall', tint=tint)
    trim = geo.pbr('cabin_trim', '#2f5d8a', rough=0.5)
    skid = geo.pbr('cabin_skid', '#2a2b2e', rough=0.7)
    floor = geo.textured(f'{name}_floor', 'rubber_tiles', tint='#4a4d52', rough=0.9, scale=0.5)
    glass = geo.pbr('cabin_glass', '#9fb8c9', rough=0.1, alpha=0.4)
    t = 0.06
    # Low enough to step onto (under ankle height: the floor stays walkable).
    parts = [
        geo.box(f'{name}_skid', (w, d, 0.05), (0, 0, 0), material=skid, bev=0.01),
        geo.box(f'{name}_floor', (w - 2 * t, d - 2 * t, 0.02), (0, 0, 0.05), material=floor, bev=0),
        geo.box(f'{name}_back', (w, t, h), (0, d / 2 - t / 2, 0.05), material=wall, bev=0.01),
    ]
    # The end wall with the doorway (0.35 d wide), and the plain one.
    dx = w / 2 - t / 2 if door_side == 'right' else -w / 2 + t / 2
    parts += [
        geo.box(f'{name}_end_plain', (t, d, h), (-dx, 0, 0.05), material=wall, bev=0.01),
        geo.box(f'{name}_end_a', (t, d * 0.35, h), (dx, -d * 0.325, 0.05), material=wall, bev=0.01),
        geo.box(f'{name}_end_b', (t, d * 0.3, h), (dx, d * 0.35, 0.05), material=wall, bev=0.01),
        geo.box(f'{name}_end_head', (t, d * 0.35, 0.35), (dx, 0.025 * d, h - 0.25), material=wall, bev=0.01),
    ]
    if roof if roof is not None else not open_front:
        parts.append(geo.box(f'{name}_roof', (w + 0.1, d + 0.1, 0.1), (0, 0, h + 0.1), material=trim, bev=0.02))
    else:
        # The walls' top edge, capped like a model's cut.
        for n_, (sx, sy, x, y) in {'cap_back': (w, 0.1, 0, d / 2 - t / 2), 'cap_l': (0.1, d, -w / 2 + t / 2, 0), 'cap_r': (0.1, d, w / 2 - t / 2, 0)}.items():
            parts.append(geo.box(f'{name}_{n_}', (sx, sy, 0.04), (x, y, h + 0.1), material=trim, bev=0.006))
    front_h = 0.9 if open_front else h
    parts.append(geo.box(f'{name}_front', (w, t, front_h), (0, -d / 2 + t / 2, 0.05), material=wall, bev=0.01))
    parts.append(geo.box(f'{name}_front_cap', (w, 0.1, 0.04), (0, -d / 2 + t / 2, 0.05 + front_h), material=trim, bev=0.006))
    if window:
        parts.append(geo.box(f'{name}_window', (0.9, 0.02, 0.6), (-w / 4, d / 2 - t - 0.001, 1.2), material=glass, bev=0.004))
    return _join(parts, name)


def hut(name='gate_hut', w=1.5, d=1.4, h=2.3, tint='#d7dde3'):
    """The gate hut: a small cabin with a counter window to the gate."""
    wall = corrugated(f'{name}_wall', tint=tint)
    trim = geo.pbr('hut_trim', '#1f6f4a', rough=0.5)
    glass = geo.pbr('cabin_glass', '#9fb8c9', rough=0.1, alpha=0.4)
    t = 0.05
    parts = [
        geo.box(f'{name}_base', (w, d, 0.08), (0, 0, 0), material=geo.pbr('cabin_skid', '#2a2b2e', rough=0.7), bev=0.01),
        geo.box(f'{name}_back', (w, t, h), (0, d / 2 - t / 2, 0.08), material=wall, bev=0.008),
        geo.box(f'{name}_left', (t, d, h), (-w / 2 + t / 2, 0, 0.08), material=wall, bev=0.008),
        geo.box(f'{name}_right_low', (t, d, 0.95), (w / 2 - t / 2, 0, 0.08), material=wall, bev=0.008),
        geo.box(f'{name}_right_glass', (0.02, d - 0.2, 0.9), (w / 2 - t / 2, 0, 1.05), material=glass, bev=0.003),
        geo.box(f'{name}_right_top', (t, d, 0.35), (w / 2 - t / 2, 0, h - 0.27), material=wall, bev=0.008),
        geo.box(f'{name}_front_low', (w, t, 0.9), (0, -d / 2 + t / 2, 0.08), material=wall, bev=0.008),
        geo.box(f'{name}_counter', (0.3, d - 0.2, 0.04), (w / 2 - 0.18, 0, 1.0), material=trim, bev=0.006),
        geo.box(f'{name}_roof', (w + 0.12, d + 0.12, 0.08), (0, 0, h + 0.08), material=trim, bev=0.015),
    ]
    return _join(parts, name)


def barrier_post(name='barrier_post'):
    """The gate barrier's post (its arm is built separately, to lift)."""
    red = geo.pbr('barrier_red', '#d23b2a', rough=0.5)
    return _join([geo.box(f'{name}_box', (0.28, 0.28, 0.95), (0, 0, 0), material=red, bev=0.02)], name)


def barrier_arm(name='barrier_arm', length=2.6):
    """The barrier's arm, red and white bands, pivot at its origin: it lifts on the page."""
    white = geo.pbr('barrier_white', '#f2f0ea', rough=0.5)
    red = geo.pbr('barrier_red', '#d23b2a', rough=0.5)
    parts = []
    n = 6
    for i in range(n):
        parts.append(geo.box(f'{name}_seg{i}', (length / n, 0.06, 0.08), (length * (i + 0.5) / n, 0, -0.04), material=red if i % 2 else white, bev=0.005))
    return _join(parts, name, role='dyn')


# ---------------------------------------------------------------- the welding bay

def welding_screen(name='welding_screen', w=1.8, h=1.8, color='#b8321f'):
    """A welding screen: a frame on feet with a tinted curtain."""
    frame = geo.pbr('screen_frame', '#3a3d42', rough=0.5, metal=0.6)
    curtain = geo.pbr(f'{name}_curtain', color, rough=0.6, alpha=0.78)
    parts = [geo.box(f'{name}_curtain', (w - 0.08, 0.01, h - 0.3), (0, 0, 0.25), material=curtain, bev=0)]
    for x in (-w / 2, w / 2):
        parts.append(geo.tube(f'{name}_up_{x:.1f}', [(x, 0, 0), (x, 0, h)], 0.02, material=frame))
        parts.append(geo.tube(f'{name}_foot_{x:.1f}', [(x, -0.3, 0.02), (x, 0.3, 0.02)], 0.02, material=frame))
    parts.append(geo.tube(f'{name}_top', [(-w / 2, 0, h), (w / 2, 0, h)], 0.02, material=frame))
    return _join(parts, name)


def workbench(name='workbench', w=1.6, d=0.7, h=0.85):
    """A steel fabrication bench with a vice and a beam section on it."""
    steel = geo.pbr('bench_steel', '#4a4e54', rough=0.45, metal=0.7)
    top = rust(f'{name}_top', tint='#5c5f63', scale=0.5)
    parts = [geo.box(f'{name}_top', (w, d, 0.05), (0, 0, h - 0.05), material=top, bev=0.008)]
    for x in (-w / 2 + 0.06, w / 2 - 0.06):
        for y in (-d / 2 + 0.06, d / 2 - 0.06):
            parts.append(geo.box(f'{name}_leg_{x:.1f}_{y:.1f}', (0.05, 0.05, h - 0.05), (x, y, 0), material=steel, bev=0.005))
    parts.append(geo.box(f'{name}_shelf', (w - 0.1, d - 0.1, 0.03), (0, 0, 0.2), material=steel, bev=0.004))
    parts.append(geo.box(f'{name}_vice', (0.16, 0.14, 0.12), (w / 2 - 0.15, -d / 2 + 0.1, h), material=geo.pbr('vice_blue', '#2c4f86', rough=0.5, metal=0.4), bev=0.01))
    parts.append(geo.box(f'{name}_beam', (0.9, 0.12, 0.12), (-0.2, 0.05, h), material=rust(f'{name}_beam', tint='#6a4632'), bev=0.004))
    return _join(parts, name)


def gas_bottles(name='gas_bottles'):
    """Oxygen and acetylene on their trolley, hoses to the torch."""
    trolley = geo.pbr('trolley_steel', '#2a2b2e', rough=0.6, metal=0.4)
    ox = geo.pbr('bottle_oxygen', '#2f5d8a', rough=0.4, metal=0.3)
    ac = geo.pbr('bottle_acetylene', '#8a2a2a', rough=0.4, metal=0.3)
    parts = [geo.box(f'{name}_base', (0.5, 0.3, 0.05), (0, 0, 0.1), material=trolley, bev=0.01),
             geo.tube(f'{name}_handle', [(0, 0.12, 0.1), (0, 0.12, 1.3)], 0.015, material=trolley)]
    for x, m in ((-0.12, ox), (0.12, ac)):
        parts.append(geo.cyl(f'{name}_b{x}', 0.1, 1.0, (x, 0, 0.15), material=m, verts=20, bev=0.04))
        parts.append(geo.cyl(f'{name}_valve{x}', 0.03, 0.08, (x, 0, 1.15), material=geo.pbr('brass_valve', '#b89452', rough=0.3, metal=1.0), verts=10, bev=0.005))
    for x in (-0.2, 0.2):
        parts.append(wheel_(f'{name}_wheel{x}', 0.09, 0.045, (x, 0.12, 0.09), seg=18))
    return _join(parts, name)


def bin_(name='bin'):
    """A steel waste bin: where a fire can start in a welding bay."""
    steel = rust(f'{name}_steel', tint='#4f5b52', scale=0.3)
    o = geo.lathe(f'{name}_shell', [(0.0, 0.0), (0.24, 0.0), (0.26, 0.62), (0.28, 0.64), (0.26, 0.64), (0.24, 0.05), (0.0, 0.05)], material=steel, segments=24)
    return _join([o], name)


def extinguisher_point(name='fire_point'):
    """A fire point: extinguisher on a stand with its sign."""
    red = geo.pbr('ext_red', '#c8211f', rough=0.35)
    stand = geo.pbr('ext_stand', '#d23b2a', rough=0.5)
    parts = [
        geo.box(f'{name}_stand', (0.5, 0.12, 1.1), (0, 0.06, 0), material=stand, bev=0.01),
        geo.cyl(f'{name}_ext', 0.075, 0.5, (0.12, -0.05, 0.25), material=red, verts=16, bev=0.02),
        geo.box(f'{name}_sign', (0.4, 0.02, 0.24), (0, 0, 1.12), material=geo.pbr('ext_sign', '#c8211f', rough=0.5), bev=0.004),
    ]
    return _join(parts, name)


# ---------------------------------------------------------------- materials yard

def pallet(name='pallet', load='blocks'):
    """A pallet, with blocks, bags of cement, or nothing on it."""
    wood = geo.pbr('pallet_wood', '#b58a58', rough=0.8)
    parts = [geo.box(f'{name}_deck', (1.2, 0.8, 0.14), (0, 0, 0), material=wood, bev=0.01)]
    if load == 'blocks':
        blk = geo.pbr('blocks_grey', '#9e9a93', rough=0.9)
        for k in range(3):
            parts.append(geo.box(f'{name}_blocks_{k}', (1.1, 0.72, 0.2), (0, 0, 0.14 + k * 0.21), material=blk, bev=0.01))
        parts.append(geo.box(f'{name}_wrap', (1.12, 0.74, 0.02), (0, 0, 0.77), material=geo.pbr('wrap', '#dfe4e8', rough=0.3, alpha=0.6), bev=0))
    elif load == 'bags':
        bag = geo.pbr('cement_bag', '#cfc4ad', rough=0.9)
        for k in range(4):
            for j in range(2):
                parts.append(geo.box(f'{name}_bag_{k}_{j}', (0.52, 0.34, 0.12), (-0.28 + 0.56 * (j % 2), -0.18 + 0.36 * ((k + j) % 2), 0.14 + k * 0.12), material=bag, bev=0.04))
    return _join(parts, name, role='prop')


def timber_stack(name='timber', l=2.4, layers=4):
    """Sawn timber stacked on bearers."""
    wood = geo.pbr('timber', '#c39a63', rough=0.8)
    parts = []
    for x in (-l / 3, l / 3):
        parts.append(geo.box(f'{name}_bearer_{x:.1f}', (0.1, 0.7, 0.08), (x, 0, 0), material=geo.pbr('bearer', '#7d5a35', rough=0.8), bev=0.008))
    for k in range(layers):
        for j in range(5):
            parts.append(geo.box(f'{name}_{k}_{j}', (l, 0.1, 0.05), (0, -0.26 + j * 0.13, 0.08 + k * 0.055), material=wood, bev=0.006))
    return _join(parts, name, role='prop')


def pipe_stack(name='pipes', l=2.2):
    """Plastic drain pipes stacked in a pyramid."""
    pvc = geo.pbr('pvc_orange', '#d9751e', rough=0.5)
    parts = []
    r = 0.075
    rows = [4, 3, 2]
    for k, n in enumerate(rows):
        for j in range(n):
            y = (j - (n - 1) / 2) * 2 * r
            parts.append(geo.cyl(f'{name}_{k}_{j}', r, l, (-l / 2, y, r + k * r * 1.7), rot=(0, 90, 0), material=pvc, verts=14, bev=0.004))
    o = _join(parts, name, role='prop')
    return o


def skip(name='skip', w=2.2, d=1.4, h=0.9):
    """A builders' skip: a rolled rim, pressed ribs, lifting pins, and what was
    broken out of the ground floor in it."""
    steel = geo.pbr('skip_yellow', '#e0a21a', rough=0.5, metal=0.3)
    rubble = geo.textured('rubble', 'gravelly_sand', tint='#8f877b', rough=0.95, scale=0.35)
    t = 0.035
    parts = [geo.tub(f'{name}_shell',
                     [(-w / 2 + 0.25, -d / 2, 0), (w / 2 - 0.25, -d / 2, 0), (w / 2 - 0.25, d / 2, 0), (-w / 2 + 0.25, d / 2, 0)],
                     [(-w / 2, -d / 2, h), (w / 2, -d / 2, h), (w / 2, d / 2, h), (-w / 2, d / 2, h)], t, material=steel)]
    for side in (-1, 1):
        parts.append(geo.box(f'{name}_rim_{side}', (w + 0.07, 0.07, 0.06), (0, side * (d / 2 + 0.005), h - 0.045), material=steel, bev=0.015))
        parts.append(geo.box(f'{name}_end_{side}', (0.07, d, 0.06), (side * (w / 2 + 0.005), 0, h - 0.045), material=steel, bev=0.015))
        for x in (-0.62, 0.0, 0.62):
            parts.append(geo.box(f'{name}_rib_{side}_{x}', (0.09, 0.045, h - 0.10), (x, side * (d / 2 + 0.018), 0.05), material=steel, bev=0.012))
        for x in (-0.31, 0.31):
            parts.append(geo.cyl(f'{name}_pin_{side}_{x}', 0.04, 0.10, (x, side * (d / 2 + 0.05), h * 0.62 - 0.05), rot=(90, 0, 0), material=geo.pbr('plant_dark', '#2a2b2e', rough=0.7), verts=12, bev=0))
    # The rubble fills it from wall to wall and is heaped in the middle; the
    # bigger pieces lie on the heap, half sunk in it.
    def top(u, v):
        bump = 0.5 * math.sin(5.1 * u + 1.3) * math.cos(4.3 * v - 0.6) + 0.3 * math.sin(11.7 * u - 2.0 + 3.1 * v) + 0.2 * math.cos(13.1 * v + 7.3 * u)
        return h - 0.25 + 0.17 * (1 - u * u) * (1 - v * v) + 0.030 * bump * (1 - 0.6 * max(abs(u), abs(v)) ** 4)
    half = lambda z: (w / 2 - 0.25 * (1 - z / h) - t * 0.6, d / 2 - t * 0.6)
    parts.append(geo.heap(f'{name}_rubble', half, top, material=rubble))
    rnd = C.Rand(41)
    kinds = (rubble, geo.textured('rubble_brick', 'smooth_concrete_floor', tint='#a8573c', rough=0.9, scale=0.2), geo.textured('rubble_pale', 'concrete_wall_008', tint='#b9b1a3', rough=0.95, scale=0.2), geo.textured('rubble_wood', 'plywood', tint='#b98f5a', rough=0.85, scale=0.5))
    for k in range(24):
        long, brick = k % 8 == 7, k % 3 == 1
        a, b, c = (0.72, 0.075, 0.035) if long else (0.215, 0.105, 0.07) if brick else (rnd.range(0.14, 0.30), rnd.range(0.11, 0.20), rnd.range(0.08, 0.14))
        reach = 0.52 if long else 0.80
        u, v = rnd.range(-reach, reach), rnd.range(-reach, reach)
        z = top(u, v)
        hx, hy = half(z)
        parts.append(geo.box(f'{name}_lump_{k}', (a, b, c), (u * hx, v * hy, z - c * (0.25 if long else 0.45)),
                             rot=(rnd.range(-9, 9) if long else rnd.range(-20, 20), rnd.range(-6, 6) if long else rnd.range(-20, 20), rnd.range(0, 180)),
                             material=kinds[3] if long else kinds[k % 3], bev=0.006))
    return _join(parts, name)


def cone(name='cone'):
    """A traffic cone with its reflective band."""
    orange = geo.pbr('cone_orange', HIVIS, rough=0.55)
    white = geo.pbr('cone_band', '#f2f0ea', rough=0.4)
    base = geo.box(f'{name}_base', (0.34, 0.34, 0.04), (0, 0, 0), material=geo.pbr('cone_base', '#1f1f22', rough=0.8), bev=0.01)
    body = geo.lathe(f'{name}_body', [(0.14, 0.04), (0.03, 0.72), (0.0, 0.72)], material=orange, segments=16)
    band = geo.lathe(f'{name}_band', [(0.098, 0.28), (0.076, 0.42), (0.077, 0.42), (0.099, 0.28)], material=white, segments=16)
    return _join([base, body, band], name, role='prop')


def hard_hat(name='hard_hat', tint='#f2c230'):
    """A hard hat standing on its brim: the size and shape of the one people wear (kit/people.py)."""
    shell = geo.pbr('hat_yellow', tint, rough=0.35)
    parts = [
        geo.lathe(f'{name}_shell', [(0.0, 0.18), (0.07, 0.176), (0.12, 0.155), (0.16, 0.11), (0.185, 0.055), (0.19, 0.02), (0.19, 0.0)], material=shell, segments=32),
        geo.lathe(f'{name}_brim', [(0.185, 0.012), (0.228, 0.006), (0.228, -0.002), (0.185, 0.0)], material=shell, segments=32),
        geo.box(f'{name}_ridge', (0.03, 0.34, 0.03), (0, 0, 0.15), material=shell, bev=0.01),
    ]
    return _join(parts, name, role='dyn')


def wheelbarrow(name='wheelbarrow'):
    """A wheelbarrow, tipped down on its legs."""
    tray = geo.pbr('barrow_green', '#2f6b3a', rough=0.5, metal=0.2)
    steel = galv(f'{name}_frame')
    parts = [
        geo.tub(f'{name}_tray', [(-0.35, -0.28, 0.35), (0.4, -0.2, 0.3), (0.4, 0.2, 0.3), (-0.35, 0.28, 0.35)],
                [(-0.45, -0.34, 0.62), (0.55, -0.28, 0.6), (0.55, 0.28, 0.6), (-0.45, 0.34, 0.62)], 0.014, material=tray),
        geo.tube(f'{name}_rim', [(-0.45, -0.34, 0.62), (0.55, -0.28, 0.6), (0.55, 0.28, 0.6), (-0.45, 0.34, 0.62), (-0.45, -0.34, 0.62)], 0.014, material=tray),
        wheel_(f'{name}_wheel', 0.17, 0.08, (0.62, 0, 0.17), 'y'),
    ]
    for y in (-0.22, 0.22):
        parts.append(geo.tube(f'{name}_handle_{y}', [(0.6, y * 0.5, 0.18), (-0.9, y, 0.62)], 0.018, material=steel))
        parts.append(geo.tube(f'{name}_leg_{y}', [(-0.2, y, 0.33), (-0.25, y, 0.0)], 0.016, material=steel))
    return _join(parts, name, role='prop')


def light_tower(name='light_tower', h=3.4):
    """A mobile lighting tower: trailer, mast and a bank of four floodlights
    (the scene adds the light itself). Returns the tower, and its lenses: they glow,
    so they are not baked with the rest."""
    body = geo.pbr('tower_yellow', PLANT, rough=0.45, metal=0.2)
    dark = geo.pbr('plant_dark', '#2a2b2e', rough=0.7)
    lamp = geo.pbr('flood_lens', '#fff6dc', rough=0.2, emit='#fff1cf', emit_strength=4.0)
    lenses, parts = [], [
        geo.box(f'{name}_trailer', (1.2, 0.8, 0.6), (0, 0, 0.3), material=body, bev=0.04),
        geo.tube(f'{name}_mast', [(0, 0.1, 0.9), (0, 0.1, h)], 0.045, material=dark),
        geo.box(f'{name}_bar', (0.9, 0.08, 0.08), (0, 0.1, h - 0.05), material=dark, bev=0.01),
    ]
    for x in (-0.36, -0.12, 0.12, 0.36):
        parts.append(geo.box(f'{name}_head_{x}', (0.2, 0.12, 0.16), (x, 0.0, h - 0.18), rot=(-35, 0, 0), material=dark, bev=0.01))
        lenses.append(geo.box(f'{name}_lens_{x}', (0.17, 0.01, 0.13), (x, -0.07, h - 0.17), rot=(-35, 0, 0), material=lamp, bev=0))
    steel = geo.pbr('plant_steel', '#7b7973', rough=0.55, metal=0.3)
    for y in (-0.42, 0.42):
        out = math.copysign(1, y)
        parts.append(wheel_(f'{name}_wheel_{y}', 0.2, 0.11, (0, y, 0.2), 'y'))
        parts.append(geo.box(f'{name}_guard_{y}', (0.52, 0.15, 0.03), (0, y + out * 0.02, 0.42), material=dark, bev=0.01))
        # The set in it: two doors with a gap between them and a latch each, and the air it takes.
        for x in (-0.29, 0.29):
            parts.append(geo.box(f'{name}_door_{y}_{x}', (0.50, 0.02, 0.33), (x, out * 0.402, 0.53), material=body, bev=0))
            parts.append(geo.box(f'{name}_latch_{y}_{x}', (0.05, 0.03, 0.03), (x * 0.35, out * 0.412, 0.68), material=dark, bev=0))
        for k in range(4):
            parts.append(geo.box(f'{name}_vent_{y}_{k}', (0.26, 0.012, 0.018), (0.31, out * 0.415, 0.60 + 0.05 * k), material=dark, bev=0))
        for x in (-0.52, 0.52):
            parts.append(geo.tube(f'{name}_leg_{y}_{x}', [(x, out * 0.36, 0.34), (x * 1.12, out * 0.48, 0.34), (x * 1.12, out * 0.48, 0.02)], 0.024, material=steel, resolution=2))
            parts.append(geo.box(f'{name}_foot_{y}_{x}', (0.12, 0.12, 0.02), (x * 1.12, out * 0.48, 0), material=dark, bev=0))
    parts.append(geo.tube(f'{name}_exhaust', [(0.45, 0.22, 0.88), (0.45, 0.22, 1.03), (0.52, 0.22, 1.08)], 0.022, material=dark, resolution=2))
    return _join(parts, name), _join(lenses, f'{name}_lit', role='prop')


def camera_pole(name='cam_pole', h=3.0):
    """A camera pole with its junction box (the camera goes on top)."""
    steel = galv(f'{name}_steel')
    parts = [
        geo.box(f'{name}_base', (0.3, 0.3, 0.1), (0, 0, 0), material=geo.pbr('pole_base', '#6f6c68', rough=0.9), bev=0.02),
        geo.tube(f'{name}_pole', [(0, 0, 0.1), (0, 0, h)], 0.045, material=steel),
        geo.box(f'{name}_box', (0.22, 0.12, 0.3), (0, -0.07, 1.2), material=geo.pbr('junction_grey', '#b9bcbf', rough=0.5), bev=0.01),
    ]
    return _join(parts, name)


def blocks_stack(name='block_stack', n=3):
    """Concrete blocks stacked loose, for the day's wall."""
    blk = geo.pbr('blocks_grey', '#9e9a93', rough=0.9)
    parts = []
    for k in range(n):
        for j in range(3):
            parts.append(geo.box(f'{name}_{k}_{j}', (0.44, 0.215, 0.215), (-0.46 + j * 0.46 + (0.23 if k % 2 else 0) * 0, 0, k * 0.22), material=blk, bev=0.008))
    return _join(parts, name, role='prop')


def mortar_tub(name='mortar_tub'):
    """A mortar tub and a spot board."""
    tub = geo.pbr('tub_black', '#1e1f22', rough=0.7)
    mortar = geo.pbr('mortar', '#8d8a82', rough=0.95)
    o = geo.lathe(f'{name}_tub', [(0.0, 0.0), (0.26, 0.0), (0.32, 0.3), (0.3, 0.3), (0.24, 0.03), (0.0, 0.03)], material=tub, segments=24)
    fill = geo.cyl(f'{name}_mortar', 0.28, 0.02, (0, 0, 0.2), material=mortar, verts=24, bev=0)
    return _join([o, fill], name, role='prop')


def trestle(name='trestle', w=1.2, h=0.75):
    """A pair of trestles with a board across."""
    wood = geo.pbr('trestle_wood', '#b58a58', rough=0.8)
    parts = [geo.box(f'{name}_board', (w, 0.3, 0.04), (0, 0, h), material=wood, bev=0.006)]
    for x in (-w / 2 + 0.15, w / 2 - 0.15):
        parts.append(geo.box(f'{name}_a_{x}', (0.05, 0.05, h), (x, -0.12, 0), rot=(12, 0, 0), material=wood, bev=0.006))
        parts.append(geo.box(f'{name}_b_{x}', (0.05, 0.05, h), (x, 0.12, 0), rot=(-12, 0, 0), material=wood, bev=0.006))
    return _join(parts, name)
