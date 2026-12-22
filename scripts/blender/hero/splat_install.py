"""Install a Brush-trained splat PLY as one stop's live head hair (stage 4).

python -I scripts/blender/hero/splat_install.py <export.ply> <stop> <dataset_dir> [live_dir] [--clean 0.02]

Copies the PLY to <live_dir>/splats/hair_<stop>.ply and records it in
<live_dir>/hero.json as splats[<stop>]: the file, the training pixels'
exposure (the live shader undoes it) and the splat count. realtime.py keeps
the entry on a re-export while the file is there.

--clean <d> (default 0.02; 0 keeps everything) drops every splat whose centre
is farther than d (rest-space units; the haircut is ~2.2 wide) from the
hair's own strands (hero.json strands.asset_strands, the curves Cycles
rendered). The training views hide the head rather than cut it out, so where
the face would be they show the dark inside of the back hair; training can
put that darkness anywhere along those rays, and some of it lands in front
of the forehead as near-black splats that sit on no strand. Measured on the
top stop (2026-12-12): 1.8% of the splats, 3.3% of the opacity, mean
brightness 0.035 against 0.086; removing them takes the hair against
Cycles frame 1 from 24.3 to 25.6 dB (0.01 cuts real hair: 25.4; 0.04
leaves haze: 25.5).
"""
import json
import os
import sys

import numpy as np

args = [a for a in sys.argv[1:]]
clean = 0.02
if '--clean' in args:
    i = args.index('--clean')
    clean = float(args[i + 1])
    del args[i:i + 2]
src, stop, ds = args[0:3]
live = args[3] if len(args) > 3 else 'public/hero/live'
tj = json.load(open(os.path.join(ds, 'transforms.json')))
hero = tj['hero']
p = os.path.join(live, 'hero.json')
meta = json.load(open(p))


def read_ply(path):
    with open(path, 'rb') as fh:
        head = b''
        while not head.endswith(b'end_header\n'):
            line = fh.readline()
            if not line:
                raise ValueError(f'{path}: no end_header')
            head += line
        lines = head.splitlines()
        if not any(l.strip() == b'format binary_little_endian 1.0' for l in lines):
            raise ValueError(f'{path}: expected binary_little_endian PLY')
        props = [l for l in lines if l.startswith(b'property')]
        if any(l.split()[1] != b'float' for l in props):
            raise ValueError(f'{path}: expected float properties only')
        names = [l.split()[-1].decode() for l in props]
        n = int(next(l for l in lines if l.startswith(b'element vertex')).split()[-1])
        rows = np.frombuffer(fh.read(n * 4 * len(names)), np.float32).reshape(n, len(names))
    return head, names, rows


def strand_cloud(info):
    """The hair's curves as points, each segment split in four."""
    n, P = info['count'], info['points']
    q = np.fromfile(os.path.join(live, info['file']), np.uint16, n * P * 3).reshape(n, P, 3).astype(np.float64)
    lo, hi = np.array(info['min']), np.array(info['max'])
    pts = lo + q * (hi - lo) / 65535
    t = np.linspace(0, 1, 4, endpoint=False)[None, None, :, None]
    seg = pts[:, :-1, None, :] * (1 - t) + pts[:, 1:, None, :] * t
    return np.concatenate([seg.reshape(-1, 3), pts[:, -1]], 0)


head, names, rows = read_ply(src)
total = len(rows)
dropped = 0
if clean > 0:
    from scipy.spatial import cKDTree

    xyz = rows[:, [names.index('x'), names.index('y'), names.index('z')]].astype(np.float64)
    d, _ = cKDTree(strand_cloud(meta['strands']['asset_strands'])).query(xyz)
    keep = d <= clean
    dropped = int((~keep).sum())
    rows = rows[keep]
    head = head.replace(f'element vertex {total}'.encode(), f'element vertex {len(rows)}'.encode())

os.makedirs(os.path.join(live, 'splats'), exist_ok=True)
rel = f'splats/hair_{stop}.ply'
with open(os.path.join(live, rel), 'wb') as fh:
    fh.write(head)
    fh.write(rows.tobytes())
meta.setdefault('splats', {})[stop] = {
    'file': rel, 'exposure': hero['exposure'], 'encoding': hero['encoding'], 'count': len(rows),
    'frame': hero['frame'], 'views': len(tj['frames']), 'samples': hero['samples'],
    'source': os.path.basename(src), 'clean': clean, 'dropped': dropped,
}
with open(p, 'w') as fh:
    json.dump(meta, fh, indent=1)
mb = os.path.getsize(os.path.join(live, rel)) / 1048576
print(f'installed {len(rows)} splats as {rel} ({mb:.1f} MB) for stop {stop}; dropped {dropped} of {total} off-strand (> {clean})')
