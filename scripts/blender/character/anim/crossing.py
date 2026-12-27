"""Folded arms: does one arm go through the other on the way in or out?   python crossing.py <act.npz> [from-to ...]      pictures

Each arm is two rods, elbow to wrist and wrist to knuckles. Printed: how far apart they are in mm, + where his left arm is the one in front. Where the sign changes
while they are nearer than the two are thick (THICK), one has gone through the other: marked with !."""
import sys

import numpy as np

from stage import *

THICK = 0.044


def near(a0, a1, b0, b1, n=24):
    u = np.linspace(0, 1, n)[None, :, None]; A, B = a0[:, None] + (a1 - a0)[:, None] * u, b0[:, None] + (b1 - b0)[:, None] * u; d = np.linalg.norm(A[:, :, None] - B[:, None], axis=-1); k, l = np.unravel_index(d.reshape(len(a0), -1).argmin(1), d.shape[1:]); f = np.arange(len(a0)); return d[f, k, l], A[f, k] - B[f, l]


def main():
    d = np.load(sys.argv[1]); rig = Rig(); p, R = d['joints'], d['R']; F = len(R); wins = [tuple(map(int, w.split('-'))) for w in sys.argv[2:]] or [(0, F - 1)]; rods = {}
    for s in 'LR':
        e, w = p[:, IX['loarm.' + s]], p[:, IX['hand.' + s]]; rods[s] = [('forearm', e, w), ('hand', w, w + np.einsum('fij,j->fi', R[:, IX['hand.' + s]], rig.hands['LR'.index(s)].F[1]) * 0.085)]
    for x, y in wins:
        for na, a0, a1 in rods['L']:
            for nb, b0, b1 in rods['R']:
                g, v = near(a0, a1, b0, b1); s = np.where(np.einsum('fij,fi->fj', R[:, IX['chest']], v)[:, 1] < 0, 1, -1); through = np.r_[False, (s[1:] != s[:-1]) & (np.minimum(g[1:], g[:-1]) < THICK)]; q = np.arange(x, y + 1); print(f'left {na} / right {nb}'.ljust(30), f'{x}-{y}', 'THROUGH at ' + str(q[through[q]].tolist()) if through[q].any() else 'clear', '| nearest %.0f' % (g[q].min() * 1000), '|', ' '.join('%d:%+.0f' % (f, s[f] * g[f] * 1000) for f in q[::2] if g[f] < 0.16))


if __name__ == '__main__':
    main()
