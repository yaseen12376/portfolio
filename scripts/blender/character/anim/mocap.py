"""The recordings (build/assets/character/mocap/*.bvh, Carnegie Mellon's library) read as numbers and laid on his bones.

  python -I mocap.py info 16_33 ...            length, how far each goes
  python -I mocap.py sheet out.png 16_33 ...   stick figures along each, for choosing

Axes are his: x to his left, y behind him, z up. Lengths come out in his units, scaled by the length of the legs."""
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
SRC = os.path.join(ROOT, 'build', 'assets', 'character', 'mocap')
AX = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])          # BVH (Y up, facing +Z) to his
# his bone: the recording's joint
MAP = {'pelvis': 'Hips', 'waist': 'Spine', 'chest': 'Spine1', 'neck': 'Neck1', 'head': 'Head', 'clav.L': 'LeftShoulder', 'uparm.L': 'LeftArm', 'loarm.L': 'LeftForeArm', 'hand.L': 'LeftHand',
       'clav.R': 'RightShoulder', 'uparm.R': 'RightArm', 'loarm.R': 'RightForeArm', 'hand.R': 'RightHand', 'thigh.L': 'LeftUpLeg', 'shin.L': 'LeftLeg', 'foot.L': 'LeftFoot', 'toe.L': 'LeftToeBase',
       'thigh.R': 'RightUpLeg', 'shin.R': 'RightLeg', 'foot.R': 'RightFoot', 'toe.R': 'RightToeBase'}


def rot(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); o, l = np.zeros_like(a), np.ones_like(a)
    m = {'X': [[l, o, o], [o, c, -s], [o, s, c]], 'Y': [[c, o, s], [o, l, o], [-s, o, c]], 'Z': [[c, -s, o], [s, c, o], [o, o, l]]}[ax]
    return np.moveaxis(np.array(m), -1, 0)


class Clip:
    """names, parent, P (frames, joints, 3) where each joint is, Q (frames, joints, 3, 3) how it is turned, fps."""

    def __init__(self, name, fps=60):
        t = open(os.path.join(SRC, name + '.bvh'), encoding='ascii', errors='replace').read().split()
        i = 0; self.name = name; names, par, off, ch = [], [], [], []; st = []; end = False
        while t[i] != 'MOTION':
            w = t[i]
            if w in ('ROOT', 'JOINT'):
                names.append(t[i + 1]); par.append(st[-1] if st else -1); off.append(None); ch.append([]); cur = len(names) - 1; i += 2
            elif w == 'End':
                end = True; i += 2
            elif w == '{':
                st.append(-9 if end else cur); i += 1
            elif w == '}':
                end = False; st.pop(); i += 1
            elif w == 'OFFSET':
                if not end:
                    off[st[-1]] = [float(x) for x in t[i + 1:i + 4]]
                i += 4
            elif w == 'CHANNELS':
                n = int(t[i + 1]); ch[st[-1]] = t[i + 2:i + 2 + n]; i += 2 + n
            else:
                i += 1
        n = int(t[t.index('Frames:', i) + 1]); k = t.index('Time:', i); dt = float(t[k + 1])
        d = np.array(t[k + 2:k + 2 + n * sum(len(c) for c in ch)], float).reshape(n, -1)
        step = max(1, round(1 / dt / fps)); keep = np.concatenate([[0], np.arange(1, n, step)]); d = d[keep]; self.fps = 1 / dt / step
        P, Q = np.zeros((len(d), len(names), 3)), np.zeros((len(d), len(names), 3, 3)); c = 0
        for j, nm in enumerate(names):
            L = np.tile(np.eye(3), (len(d), 1, 1)); T = np.tile(np.array(off[j]), (len(d), 1))
            for w in ch[j]:
                if w.endswith('position'):
                    T[:, 'XYZ'.index(w[0])] = d[:, c]
                else:
                    L = L @ rot(w[0], d[:, c])
                c += 1
            if par[j] < 0:
                P[:, j], Q[:, j] = T, L
            else:
                p = par[j]; Q[:, j] = Q[:, p] @ L; P[:, j] = P[:, p] + np.einsum('fij,fj->fi', Q[:, p], T)
        self.names, self.parent, self.P, self.Q = names, par, P @ AX.T, AX @ Q @ AX.T
        self.legs = np.linalg.norm(self.P[0, self.i('LeftUpLeg')] - self.P[0, self.i('LeftLeg')]) + np.linalg.norm(self.P[0, self.i('LeftLeg')] - self.P[0, self.i('LeftFoot')])

    def i(self, n):
        return self.names.index(n)

    def part(self, a, b):
        """Frames a to b, the first (his T-pose, the measure of every turn) kept apart."""
        return self.P[1 + a:1 + b], self.Q[1 + a:1 + b], self.P[0], self.Q[0]


def stick(img, P, par, cam, col=(230, 230, 230)):
    import cv2
    q = np.array([cam(p) for p in P])
    for j, p in enumerate(par):
        if p >= 0:
            cv2.line(img, tuple(int(x) for x in q[p]), tuple(int(x) for x in q[j]), col, 2, cv2.LINE_AA)


if __name__ == '__main__':
    if sys.argv[1] == 'info':
        for n in sys.argv[2:]:
            c = Clip(n); h = c.P[1:, 0] / c.legs; v = np.linalg.norm(np.gradient(h[:, :2], axis=0), axis=1) * c.fps
            print(n, 'fps %.0f' % c.fps, 'length %.1f s' % ((len(c.P) - 1) / c.fps), 'from', h[0].round(2), 'to', h[-1].round(2), 'speed by second (leg lengths a second)', v[::int(c.fps)].round(2).tolist())
    else:
        import cv2
        out, cols, H = sys.argv[2], 16, 230; rows = []
        for n in sys.argv[3:]:
            c = Clip(n); W = 120; r = np.zeros((H, W * cols, 3), np.uint8); F = np.linspace(1, len(c.P) - 1, cols).astype(int)
            for k, f in enumerate(F):
                P = c.P[f] / c.legs; o = P[0]
                for view, ax in ((0, 0), (1, 1)):
                    stick(r, P, c.parent, lambda p: (W * k + W * (0.27 + 0.46 * view) + (p[ax] - o[ax]) * (48 if ax == 0 else 48), H - 12 - p[2] * 88), (240, 200, 120) if view else (230, 230, 230))
                cv2.putText(r, '%.1f' % ((f - 1) / c.fps), (W * k + 4, 14), 0, 0.42, (120, 200, 255), 1, cv2.LINE_AA)
            cv2.putText(r, n, (4, 32), 0, 0.5, (90, 255, 90), 1, cv2.LINE_AA); rows.append(r)
        cv2.imwrite(out, np.concatenate(rows))
