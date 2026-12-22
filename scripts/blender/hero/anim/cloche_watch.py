"""Where his eyes and hands are in each lit frame of the case study's moments, for render_guard.py --where: a Blender run
now and then loses their skin or their colours part way and paints them solid black, and nothing in its log says so.

usage: python cloche_watch.py jar|arrow <out.json> [cloche_more.json]   (px of each frame's own, cropped, picture)"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
import cloche_export as E  # noqa: E402
import figure as FG  # noqa: E402
X, W = E.X, E.C.W


def boxes(f, v):
    P = X.pose(f['rot'], f['loc']); M = P['head'] @ np.linalg.inv(X.REST['head']); out = []

    def box(p, r):
        x, y, _ = E.seen(p, v); x, y = (x - v['box'][0]) * v['px'] - f['box'][0], (v['box'][1] - y) * v['px'] - f['box'][1]; r *= v['px']
        return [int(x.min() - r), int(y.min() - r), int(np.ptp(x) + 2 * r) + 1, int(np.ptp(y) + 2 * r) + 1]
    for sd in (1, -1):
        out.append(box((M @ [*FG.eyeball_center(sd), 1.0])[None, :3], 1.1 * FG.EYE_R))
    return out + [box(np.asarray(W.hand_pts(P, s)), 0.30) for s in 'LR']


if __name__ == '__main__':
    v = json.load(open(os.path.join(HERE, (sys.argv[3:] or ['cloche_scene.json'])[0])))['views'][sys.argv[1]]
    json.dump({f'f_{i:04d}': boxes(f, v) for i, f in enumerate(v['frames'], 1)}, open(sys.argv[2], 'w')); print(len(v['frames']), 'frames')
