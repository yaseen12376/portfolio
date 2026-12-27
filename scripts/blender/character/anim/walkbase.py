"""A recorded walk made his: the recording's rhythm and life kept, its posture, its path and its footprints replaced.

Base(...) splits a recording into what the body does on average (dropped: he has his own bearing) and what it does around that
(kept: the give in the hips, the counter-turn of the ribs, the swing of the arms), and turns the feet into footprints and flights."""
from act import *


def osc(R, fps, over=1.0):
    """What each turn does around its own slow average."""
    M = steady(R, over * fps / 2); return T(M) @ R


def yawof(R):
    f = R @ np.array([0, -1.0, 0]); return np.degrees(np.unwrap(np.arctan2(f[..., 0], -f[..., 1])))


class Feet:
    """Both feet from a recording: sole on the ground, never sliding, each print where it is wanted."""

    def __init__(self, rig, R, root, fps, stance):
        self.rig, self.fps, self.stance = rig, fps, stance; p = rig.fk(R, root); self.n = len(R); self.s = {}
        for s in 'LR':
            i, k = IX['foot.' + s], IX['toe.' + s]; Rf = steady(R[:, i], 1.0); yaw = yawof(Rf); L = turn(-yaw) @ Rf; e = Ro.from_matrix(L).as_euler('xyz', True); on = np.zeros(self.n, bool)
            for a, b in stance[s]:
                on[a:b + 1] = True
            mid = np.concatenate([np.arange(a + (b - a) // 3, b - (b - a) // 3 + 1) for a, b in stance[s]]); up = -(e[:, 0] - np.median(e[mid, 0])); up = np.where(np.abs(up) < 2.0, up * np.abs(up) / 2.0, up)      # toes up +
            ball = p[:, i] + np.einsum('fij,j->fi', Rf, rig.off[k]); prints = []
            for a, b in stance[s]:
                m = slice(a + (b - a) // 4, b - (b - a) // 4 + 1); prints.append((np.median(ball[m, :2], 0), np.median(yaw[m])))
            J = rig.J; fw_ = unit((J[k] - J[i]) * [1, 1, 0]); sole = [J[i] - fw_ * 0.036, J[k] + 0.0, J[k] + fw_ * 0.040]; low = []
            for x in sole:
                x = x.copy(); x[2] = rig.floor; low.append((ball + np.einsum('fij,j->fi', Rf, x - J[k]))[:, 2])
            gap = np.min(low, 0) - rig.floor; gap = np.maximum(gap - np.interp(np.arange(self.n), [0, self.n - 1], [np.median(gap[mid])] * 2), 0)
            self.s[s] = dict(gap=gap, yaw=yaw, up=up, roll=0.35 * (e[:, 1] - np.median(e[mid, 1])), ball=ball, on=on, prints=prints)

    def place(self, new, lift=1.0, upmax=(19, 62)):
        """new: {side: [(x, y, yaw) per print]}. Returns {side: (ankle, foot turn, toe turn)}."""
        out = {}; rig = self.rig
        for s in 'LR':
            d = self.s[s]; st = self.stance[s]; n = self.n; off = np.zeros((n, 3)); w = []
            for (a, b), (q, y), new_ in zip(st, d['prints'], new[s]):
                w.append((a, b, np.array([new_[0] - q[0], new_[1] - q[1], new_[2] - y]), new_))
            k = [(-1, w[0][2])]
            for a, b, o, _ in w:
                k += [(a, o), (b, o)]
            k.append((n + 1, w[-1][2])); k = [k[0]] + [x for i, x in enumerate(k[1:]) if x[0] > k[i][0]]; off = keys(np.arange(n, dtype=float), *k)
            xy = gaussian_filter1d(d['ball'][:, :2] + off[:, :2], 0.055 * self.fps, axis=0, mode='nearest'); f = np.arange(n, dtype=float); yk = [(-1.0, new[s][0][2])]
            for (a, b), nw in zip(st, new[s]):
                yk += [(float(max(a, yk[-1][0] + 1)), nw[2]), (float(b), nw[2])]
            yaw = keys(f, *yk); hold = np.zeros(n); ease = 0.12 * self.fps
            for a, b, _, nw in w:      # on the ground: exactly there
                f = np.arange(n); m = ss(a - ease, a, f) * (1 - ss(b, b + ease, f)); xy = xy * (1 - m[:, None]) + np.array(nw[:2]) * m[:, None]; yaw = yaw * (1 - m) + nw[2] * m; hold = np.maximum(hold, m)
            up = np.where(d['up'] < 0, -upmax[1] * np.tanh(-d['up'] / upmax[1]), upmax[0] * np.tanh(d['up'] / upmax[0])); mid = np.zeros(n)
            for a, b, _, _ in w:      # flat while it carries him
                f = np.arange(n); L = b - a; mid = np.maximum(mid, ss(a + 0.02 * self.fps, a + 0.12 * self.fps, f) * (1 - ss(b - 0.26 * self.fps, b - 0.12 * self.fps, f)) if b < n - 2 else ss(a + 0.02 * self.fps, a + 0.14 * self.fps, f))
            up = gaussian_filter1d(up * (1 - mid), 1.2); roll = gaussian_filter1d(d['roll'] * (1 - mid), 1.2); Rf = turn(yaw, up) @ turn(0 * yaw, 0, roll); toe = turn(yaw, np.where(up < 0, up * (1 - hold), up)) @ turn(0 * yaw, 0, roll * (1 - hold))
            out[s] = self.ground(s, xy, Rf, toe, hold, d['gap'], lift)
        return out

    def ground(self, s, xy, Rf, Rt, hold, rec, lift):
        """Height by what touches first: heel, ball or toe."""
        rig = self.rig; J = rig.J; a, b = J[IX['foot.' + s]], J[IX['toe.' + s]]; fw = unit((b - a) * [1, 1, 0]); fl = rig.floor; heel, ball, tip = a - fw * 0.036, b * 1.0, b + fw * 0.040; heel[2] = ball[2] = tip[2] = fl
        lo = np.stack([np.einsum('fij,j->fi', Rf, x - b)[:, 2] for x in (heel, ball)] + [np.einsum('fij,j->fi', Rt, x - b)[:, 2] for x in (tip, ball)], 1).min(1); air = gaussian_filter1d(rec, 1.6) * lift * (1 - hold)
        z = fl - lo + air; bp = np.c_[xy, z]; return bp - np.einsum('fij,j->fi', Rf, b - a), Rf, Rt, bp


def carry(rig, R, root, feet, knees):
    """Legs sent to the feet. knees: {side: yaw each knee points along}."""
    p = rig.fk(R, root)
    for s in 'LR':
        an, Rf, Rt, _ = feet[s]; y = np.radians(knees[s]); pole = np.stack([np.sin(y), -np.cos(y), 0 * y + 0.05], 1); rig.limb(R, p, s, 'leg', an, pole, Rf); R[:, IX['toe.' + s]] = Rt
    return rig.fk(R, root)


def tall(rig, R, pel, feet, on, reach, fps, before=0.16, after=0.05, soft=0.075):
    """How high the pelvis may be: he vaults over the leg he stands on (nearly straight: reach, of its length) and is already
    coming down before the other one lands, so no knee ever snaps. on: {side: bool per frame}."""
    from scipy.ndimage import minimum_filter1d
    p = rig.fk(R, pel); cap = np.full(len(pel), np.inf)
    for s in 'LR':
        L = (rig.len['shin.' + s] + rig.len['foot.' + s]) * reach; h = p[:, IX['thigh.' + s]]; a = feet[s][0]; d2 = ((h - a)[:, :2] ** 2).sum(1); z = a[:, 2] + np.sqrt(np.maximum(L ** 2 - d2, 0.2 * L ** 2)) - (h[:, 2] - pel[:, 2])
        u = on[s].copy(); n0, n1 = round(before * fps), round(after * fps)
        for a_ in np.flatnonzero(np.diff(on[s].astype(int)) == 1):
            u[max(0, a_ + 1 - n0):a_ + 1] = True
        for b_ in np.flatnonzero(np.diff(on[s].astype(int)) == -1):
            u[b_ + 1:b_ + 1 + n1] = True
        cap = np.minimum(cap, np.where(u, z, np.inf))
    ok = np.isfinite(cap); cap = np.interp(np.arange(len(cap)), np.flatnonzero(ok), cap[ok]); w = max(1, round(soft * fps)); return gaussian_filter1d(minimum_filter1d(cap, 2 * w + 1, mode='nearest'), 1.05 * w, mode='nearest')
