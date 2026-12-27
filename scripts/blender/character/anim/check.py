"""Measures an act: python check.py <act.npz> [--px 900]   (px: how tall he stands in the picture, in pixels)

Feet that slide or sink, joints that jump in speed, moments where nothing moves, blinks too close or too far apart."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *

arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def runs(on):
    e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); return list(zip(e[::2], e[1::2] - 1))


def measure(d, px=900.0):
    rig = Rig(); k = px / (rig.top - rig.floor); p, R, fps = d['joints'], d['R'], float(d['fps']); out = []
    for s in 'LR':      # the ball of each foot while it carries him
        b = p[:, IX['foot.' + s]] + np.einsum('fij,j->fi', R[:, IX['foot.' + s]], rig.off[IX['toe.' + s]])
        for a, e in runs(d['on' + s]):
            if e - a >= 3:
                q = b[a + 1:e]; out.append(('foot ' + s, a, e, np.ptp(q[:, :2], 0).max() * k if len(q) else 0, (q[:, 2].min() - rig.J[IX['toe.' + s], 2]) * k if len(q) else 0))
    print('FEET (pixels moved while down, lowest against the floor)'); [print('  %s  %.2f-%.2f s   %.2f px   %+.2f px' % (n, a / fps, e / fps, m, z)) for n, a, e, m, z in out]
    acc = np.linalg.norm(np.diff(p, 2, axis=0), axis=2) * k; jerk = np.linalg.norm(np.diff(p, 3, axis=0), axis=2) * k; print('JOINTS (largest change of speed, px per frame; and how suddenly it changes)')
    for j in np.argsort(-jerk.max(0))[:9]:
        f = int(jerk[:, j].argmax()); print('  %-9s speed change %.1f at %.2f s   suddenness %.1f at %.2f s' % (BONES[j], acc[:, j].max(), (acc[:, j].argmax() + 1) / fps, jerk[f, j], (f + 1) / fps))
    v = np.linalg.norm(np.diff(p, axis=0), axis=2).max(1) * k; w = np.convolve(v, np.ones(6) / 6, 'same'); fr = runs(w < 0.12); print('STILL moments (all joints under 0.12 px a frame):', [(round(a / fps, 2), round(e / fps, 2)) for a, e in fr if e - a > 4] or 'none')
    import expressions as X
    bl = d['face'][:, X.CI['blinkL']]; m = [i for i in range(1, len(bl) - 1) if bl[i] > 0.6 and bl[i] >= bl[i - 1] and bl[i] > bl[i + 1]]; print('BLINKS at', [round(i / fps, 2) for i in m], 'gaps', np.round(np.diff(m) / fps, 2).tolist())
    ang = lambda A, B_: np.degrees(np.arccos(np.clip((np.einsum('fij,fij->f', A, B_) - 1) / 2, -1, 1))); t = [(BONES[j], ang(R[1:, j], R[:-1, j])) for j in range(len(BONES))]; t = [(n, np.abs(np.diff(a)).max(), int(np.abs(np.diff(a)).argmax()) + 1) for n, a in t]; print('TURNS (largest change of turning speed, degrees per frame):', ', '.join('%s %.1f@%.2f' % (n, a, f / fps) for n, a, f in sorted(t, key=lambda x: -x[1])[:8]))


if __name__ == '__main__':
    measure(dict(np.load(sys.argv[1])), float(arg('--px', 900)))
