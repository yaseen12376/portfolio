"""
Predict the sculpt's outline in each reference view without rendering.

    python scripts/blender/hero/outline_check.py <match-output-dir> [voxel]

A fast loop for shaping the head. The skin is meshed here with numpy at a
coarse voxel (0.012 by default). Its vertices are projected through the same
perspective camera that `build_hero.py --stage match` renders each view
with. For every band of screen height the outermost points are taken.

These are compared with the original's edges that the last match run wrote
(match_<view>_edges.txt), so the printout shows how far out or in the sculpt
is now, next to what it was in that run. The full match render is still the
check: this one only knows the outline, and it reuses that run's alignment.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import figure as FG  # noqa: E402
import sdf as S  # noqa: E402

TGT = np.array([0.0, -0.25, -0.25])   # stage_match's camera target and distance
DIST = 8.2
ROW = re.compile(r'^\s*([+-]\d+\.\d+)\s*\|(.*)\|(.*)$')


def read_edges(path):
    """{V: ((orig, old_mine, valid), (orig, old_mine, valid))} from an edges table."""
    rows = {}
    for line in open(path):
        m = ROW.match(line)
        if not m:
            continue
        cells = []
        for c in (m.group(2), m.group(3)):
            t = c.split()
            if len(t) == 3 and t[0] != '.':
                cells.append((float(t[0]), float(t[1]), t[2] != '--'))
            else:
                cells.append(None)
        rows[round(float(m.group(1)), 2)] = cells
    return rows


def camera(az, el):
    az, el = np.radians(az), np.radians(el)
    d = np.array([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)])
    f = -d
    u = np.array([0.0, 0.0, 1.0]) - f[2] * f
    u /= np.linalg.norm(u)
    r = np.cross(f, u)
    return TGT + d * DIST, f, r, u


def project(verts, az, el):
    cam, f, r, u = camera(az, el)
    rel = verts.astype(float) - cam
    depth = rel @ f
    return DIST * (rel @ r) / depth + TGT @ r, DIST * (rel @ u) / depth + TGT @ u


def main(out, voxel=0.012):
    t = time.time()
    verts, _, _ = S.mesh(FG.skin, *FG.SKIN_BOX, voxel)
    print(f'meshed skin at {voxel}: {len(verts)} vertices in {time.time() - t:.1f}s')
    views = json.load(open(os.path.join(HERE, 'ref_views.json')))['views']
    step = 0.04
    for name, v in views.items():
        path = os.path.join(out, f'match_{name}_edges.txt')
        if not os.path.exists(path):
            continue
        rows = read_edges(path)
        H, Vs = project(verts, v['az'], v['el'])
        print(f'\n{name} (az {v["az"]}, el {v["el"]}): + = sculpt sticks out; now (was)')
        old_err, new_err = [], []
        for vv in sorted(rows, reverse=True):
            cells = rows[vv]
            band = (Vs >= vv - step / 2) & (Vs < vv + step / 2)
            if not band.any():
                continue
            out_cells, any_valid = [], False
            for side, cell in zip((-1, 1), cells):
                if cell is None or not cell[2]:
                    out_cells.append(' ' * 22)
                    continue
                orig, old, _ = cell
                mine = H[band].min() if side < 0 else H[band].max()
                new_d = (orig - mine) if side < 0 else (mine - orig)
                old_d = (orig - old) if side < 0 else (old - orig)
                old_err.append(abs(old_d))
                new_err.append(abs(new_d))
                any_valid = True
                out_cells.append(f'{new_d:+7.3f} ({old_d:+7.3f})')
            if any_valid:
                print(f'  {vv:+6.2f} | L {out_cells[0]} | R {out_cells[1]}')
        if new_err:
            print(f'  mean |error|: now {np.mean(new_err):.3f}  was {np.mean(old_err):.3f}  ({len(new_err)} edges)')


if __name__ == '__main__':
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.012)
