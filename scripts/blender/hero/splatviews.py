"""Training views for Gaussian-splat head hair (live stage 4).

build_hero.py ... --splatviews <n> --splatout <dir> [--splatframe 1]
    [--splatres 1024] [--splatsamples 128] [--splatexp -1.5]

At one stop frame of the keyed hero scene, Cycles renders the head hair alone
from n cameras round the head, for Brush (github.com/ArthurBrussee/brush) to
train splats on: a nerfstudio dataset in <dir>/dataset (images/, transforms.json,
init.ply).

- Only the hair is seen. Everything else (skin, body, stage, the other hair)
  is hidden from camera rays but still there for every other ray, so the hair
  keeps the head's shadows, the stage's bounce and its own self-shadowing:
  the stop's light, exactly. The film is transparent, so the hair's coverage
  is the alpha that Brush matches. Seen through the hidden head, the hair's
  inner side shows too; live, the head mesh covers it (splats test depth).
- The cameras look at the hair from a cone round the stop camera, densest
  in front (the live head turns up to 9 degrees at the top stop, 30 at the
  end), at the stop's distance give or take.
- transforms.json holds the cameras in the space the live strands are in
  (realtime.export_strands: glTF axes, rig at rest, the hair rides the head
  bone): hair rest x posed^-1, then glTF axes. So Brush trains the splats
  where they go, and the live code hangs them on the head bone like the
  strands.
- Pixels: Standard view transform (sRGB curve, no tone mapping) at exposure
  --splatexp stops, 16-bit PNG, straight alpha. The curve spends the levels
  on the dark hair, where linear would band; the live shader undoes it
  (linear = srgb_decode(v) / 2^exp), and the exposure keeps the key's glints
  under 1.
- init.ply: splats laid along the real strands (one per segment, long along
  the hair, thin across, the hair's colour), the way strand-aligned Gaussian
  hair starts (GaussianHair, Gaussian Haircut), so training refines hair
  instead of growing it from blobs.
"""
import json
import math
import os
import struct
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

F = np.float32
C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # Blender -> glTF axes
HAIR = 'asset_strands'
SH_C0 = 0.28209479177387814


def _hair_points(ob):
    """Object-space points and curve offsets of a Curves object."""
    cu = ob.data
    P = np.zeros(len(cu.points) * 3, F)
    cu.position_data.foreach_get('vector', P)
    off = np.zeros(len(cu.curves) + 1, np.int64)
    cu.curve_offset_data.foreach_get('value', off)
    return P.reshape(-1, 3), off


def _xf(M, P):
    m = np.array(M, dtype=np.float64)
    return (P @ m[:3, :3].T + m[:3, 3]).astype(F)


def _look_at(pos, target, up):
    f = (target - pos).normalized()
    r = f.cross(up).normalized()
    u = r.cross(f)
    # Blender cameras look down -Z with +Y up.
    R = Matrix((r, u, -f)).transposed()
    M = R.to_4x4()
    M.translation = pos
    return M


def _hide_from_camera(sc, hair):
    """Every object but the hair unseen by camera rays (still casting,
    lighting, bouncing). Keyed camera visibility (the hero wall) is unkeyed
    first: frame_set already wrote this frame's values back, and a render
    would re-apply the key."""
    for ob in sc.objects:
        if ob == hair or ob.type in ('CAMERA', 'ARMATURE', 'EMPTY'):
            continue
        if ob.type != 'LIGHT' and ob.animation_data is not None:
            ob.animation_data_clear()
        if hasattr(ob, 'visible_camera'):
            ob.visible_camera = False
    hair.visible_camera = True


def save_png16(path, rgba):
    """RGBA 16-bit PNG from floats 0-1, top row first (pure zlib)."""
    import zlib
    h, w, _ = rgba.shape
    q = np.round(np.clip(rgba, 0, 1) * 65535).astype('>u2')
    raw = b''.join(b'\x00' + q[y].tobytes() for y in range(h))

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as fh:
        fh.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 16, 6, 0, 0, 0))
                 + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def write_init_ply(path, P, off, M, n_strands, seg, colour, rng, across=0.0016, opacity=0.35):
    """Strand-aligned splats: n_strands strands, each cut into seg segments,
    one splat per segment in space M (3DGS PLY: x y z, f_dc, opacity logit,
    log scales, rotation w x y z with local x along the hair)."""
    first, count = off[:-1], np.diff(off)
    ok = np.nonzero(count >= 2)[0]
    pick = np.sort(rng.choice(ok, min(n_strands, len(ok)), replace=False))
    t = np.linspace(0.0, 1.0, seg + 1)
    f = t[None, :] * (count[pick, None] - 1)
    i0 = np.floor(f).astype(np.int64)
    i1 = np.minimum(i0 + 1, count[pick, None] - 1)
    w = (f - i0)[..., None]
    p = P[first[pick, None] + i0] * (1 - w) + P[first[pick, None] + i1] * w
    p = _xf(M, p.reshape(-1, 3)).reshape(len(pick), seg + 1, 3)
    a, b = p[:, :-1].reshape(-1, 3), p[:, 1:].reshape(-1, 3)
    c = 0.5 * (a + b)
    d = b - a
    L = np.linalg.norm(d, axis=1)
    keep = L > 1e-6
    c, d, L = c[keep], d[keep], L[keep]
    x = d / L[:, None]
    # Quaternion taking (1,0,0) to x: half-way vector (antiparallel: turn round z).
    hx = x + np.array([1, 0, 0], F)
    hn = np.linalg.norm(hx, axis=1)
    bad = hn < 1e-6
    hx[bad] = np.array([0, 0, 1], F)
    hn[bad] = 1
    h = hx / hn[:, None]
    qw = h[:, 0]                       # dot((1,0,0), h)
    qv = np.cross(np.array([1, 0, 0], F), h)
    qw[bad] = 0
    q = np.concatenate([qw[:, None], qv], 1)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    n = len(c)
    sc = np.stack([np.log(np.maximum(L * 0.5, 1e-5)), np.full(n, math.log(across)), np.full(n, math.log(across))], 1)
    dc = np.tile(((np.asarray(colour, F) - 0.5) / SH_C0)[None], (n, 1))
    dc += rng.normal(0, 0.15, dc.shape).astype(F)
    op = np.full((n, 1), math.log(opacity / (1 - opacity)), F)
    nrm = np.zeros((n, 3), F)
    data = np.concatenate([c, nrm, dc, op, sc.astype(F), q.astype(F)], 1).astype('<f4')
    names = ['x', 'y', 'z', 'nx', 'ny', 'nz', 'f_dc_0', 'f_dc_1', 'f_dc_2', 'opacity',
             'scale_0', 'scale_1', 'scale_2', 'rot_0', 'rot_1', 'rot_2', 'rot_3']
    head = ('ply\nformat binary_little_endian 1.0\nelement vertex %d\n' % n
            + ''.join(f'property float {k}\n' for k in names) + 'end_header\n')
    with open(path, 'wb') as fh:
        fh.write(head.encode('ascii'))
        fh.write(data.tobytes())
    return n


def render(ctx):
    a, sc, rig = ctx['a'], ctx['sc'], ctx['rig']
    n = int(a['splatviews'])
    out = os.path.abspath(a['splatout'])
    frame = int(a.get('splatframe', 1))
    res = int(a.get('splatres', 1024))
    expo = float(a.get('splatexp', -1.5))
    hair = bpy.data.objects[HAIR]
    rng = np.random.default_rng(int(a.get('seed', 7)))
    ds = os.path.join(out, 'dataset')
    os.makedirs(os.path.join(ds, 'images'), exist_ok=True)

    # The hair's two placements: posed at the stop, and at rest (the strands').
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    M_rest = hair.matrix_world.copy()
    rig.data.pose_position = 'POSE'
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    M_pose = hair.matrix_world.copy()
    T = C @ M_rest @ M_pose.inverted()       # Blender world at the stop -> live strand space

    P, off = _hair_points(hair)
    Pw = _xf(M_pose, P)
    # Framed on the box of the hair (strays trimmed): the points' median sits
    # up in the crown, where the strands crowd, and left the hair low and small.
    lo, hi = np.percentile(Pw, 0.3, axis=0), np.percentile(Pw, 99.7, axis=0)
    centre = 0.5 * (lo + hi)
    R = float(0.5 * np.max(hi - lo))
    stop = sc.camera
    cpos = stop.matrix_world.translation.copy()
    ctr = Vector(centre.tolist())
    dist0 = (cpos - ctr).length
    front = (cpos - ctr).normalized()
    up0 = Vector((0, 0, 1))
    right = front.cross(up0).normalized()
    upv = right.cross(front).normalized()
    print(f'SPLATVIEWS frame {frame}: hair centre {centre.round(3)}, radius {R:.3f}, stop camera at {dist0:.3f}')

    # Only the hair, on a transparent film, sharp and clean.
    _hide_from_camera(sc, hair)
    for m in sc.timeline_markers:
        m.camera = None
    r = sc.render
    r.film_transparent = True
    r.use_motion_blur = False
    r.use_border = r.use_crop_to_border = False
    r.resolution_x = r.resolution_y = res
    r.resolution_percentage = 100
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA'
    r.image_settings.color_depth = '16'
    vs = sc.view_settings
    vs.view_transform = 'Standard'
    vs.look = 'None'
    vs.exposure = expo
    vs.gamma = 1.0
    sc.cycles.samples = int(a.get('splatsamples', 128))
    sc.cycles.use_denoising = False
    r.use_persistent_data = True

    cd = bpy.data.cameras.new('splatcam')
    cd.sensor_fit = 'HORIZONTAL'
    cd.sensor_width = 36.0
    cd.clip_start, cd.clip_end = 0.01, 100.0
    cd.dof.use_dof = False
    co = bpy.data.objects.new('splatcam', cd)
    sc.collection.objects.link(co)
    sc.camera = co

    # Directions: an R2 low-discrepancy set over yaw x pitch, pulled toward
    # the front (x |x|^0.5 keeps the edges but crowds the middle); view 0 is
    # the stop camera's own direction and distance.
    g = 1.32471795724474602596
    YAW, PITCH_LO, PITCH_HI = float(a.get('splatyaw', 50)), -25.0, 35.0
    frames = []
    t_all = time.time()
    for i in range(n):
        if i == 0:
            yaw = pitch = 0.0
            k = 1.0
        else:
            u = (0.5 + i / g) % 1.0 * 2 - 1
            v = (0.5 + i / (g * g)) % 1.0 * 2 - 1
            yaw = YAW * u * abs(u) ** 0.5
            pitch = (PITCH_HI if v > 0 else -PITCH_LO) * v * abs(v) ** 0.5
            k = (0.88, 1.0, 1.14)[i % 3]
        yr, pr = math.radians(yaw), math.radians(pitch)
        d = (front * math.cos(yr) + right * math.sin(yr)) * math.cos(pr) + upv * math.sin(pr)
        dist = dist0 * k
        pos = ctr + d * dist
        half = math.atan(1.1 * R / dist)
        fl = 0.5 * res / math.tan(half)
        cd.lens = fl * cd.sensor_width / res
        co.matrix_world = _look_at(pos, ctr, up0)
        name = f'v_{i:03d}.png'
        r.filepath = os.path.join(ds, 'images', name)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        frames.append({'file_path': f'images/{name}', 'transform_matrix': [list(row) for row in (T @ co.matrix_world)],
                       'fl_x': fl, 'fl_y': fl, 'cx': res / 2, 'cy': res / 2, 'w': res, 'h': res,
                       'yaw': yaw, 'pitch': pitch, 'dist': dist})
        print(f'SPLATVIEW {i + 1}/{n} yaw {yaw:+.1f} pitch {pitch:+.1f} x{k:.2f} in {time.time() - t0:.1f}s')

    meta = {'camera_model': 'OPENCV', 'frames': frames, 'ply_file_path': 'init.ply',
            'hero': {'frame': frame, 'exposure': expo, 'encoding': 'srgb', 'res': res, 'samples': sc.cycles.samples,
                     'space': 'glTF axes, rig at rest, head bone (as strands_asset_strands)',
                     'stop_to_space': [list(row) for row in T], 'centre_world': centre.tolist(), 'radius': R}}
    with open(os.path.join(ds, 'transforms.json'), 'w') as fh:
        json.dump(meta, fh, indent=1)
    # Seed splats along the strands, in the live strand space (rest, glTF).
    ninit = write_init_ply(os.path.join(ds, 'init.ply'), P, off, C @ M_rest, int(a.get('splatinit', 50000)),
                           int(a.get('splatseg', 8)), (0.12, 0.07, 0.06), rng)
    print(f'SPLATVIEWS wrote {n} views + {ninit} init splats to {ds} in {time.time() - t_all:.0f}s')
