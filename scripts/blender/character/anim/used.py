"""Which pictures of an act the page really gets, for the long render: what is left out is never seen.   python used.py tool_all | shelf_tripR ...      prints 23-91,99-116,...  and how many

As pack_toolkit.py and pack_shelf.py pick them (a test there says so when one is missing); counted from 1, as the pictures are."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ANIM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'build', '3d', 'character', 'P', 'anim'))


def used(act):
    d = np.load(f'{ANIM}/{act}.npz'); n = len(d['R']); kind, name = act.split('_', 1); f = set(range(n))
    if act == 'tool_all':
        from acts import toolkit as T
        w = T.WHEN; f = {0} | set(range(w['path'], w['path'] + T.END + T.PUSH + 1)) | set(range(w['open'] + 1, w['open'] + T.OPEN[0])) | set(range(w['shut'] + 1, w['shut'] + T.SHUT[0]))
        for s in 'LR':
            f |= set(range(w['go' + s] + 1, w['go' + s] + T.GO)) | set(range(w['walk' + s], w['walk' + s] + 2 * T.STEP))
            for a in (0, T.STEP):
                f |= set(range(w[f'to{s}{a}'] + 1, w[f'to{s}{a}'] + T.TO))
    elif name[:4] == 'trip':
        c = [int(x) for x in d['cut']]; f = set(range(1, c[0] + 1)) | set(range(c[1], c[2])) | set(range((c[3] if len(c) > 3 else c[2]) + 1, n - 1))
    elif name[:3] == 'odd':      # (one step less: only how he stops)
        f = set(range(int(d['cut'][3]) + 1, n - 1))
    elif name[:4] == 'rest':
        f = set(range(n - 1))
    elif kind == 'shelf':      # (it begins and ends in the picture he rests in)
        f = set(range(1, n - 1))
    return sorted(f)


def runs(f):
    r = []
    for x in f:
        if r and x == r[-1][1] + 1:
            r[-1][1] = x
        else:
            r.append([x, x])
    return ','.join(f'{a + 1}-{b + 1}' if b > a else str(a + 1) for a, b in r)


if __name__ == '__main__':
    f = used(sys.argv[1]); print(runs(f), len(f))
