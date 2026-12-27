"""What an act is built from: values set at moments and joined smoothly, recordings laid under them, feet that stay where they stand,
hands that arrive by their fingertips, and the small life of a pose that is held.

Turns are (yaw, up, tilt) in degrees: yaw to his left, up, his head's top toward his left."""
import os
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator, make_interp_spline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Ro

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hands import P as POSE, vec as handvec
from rig import BONES, IX, PARENT, Rig, T, frame, half, laid, ss, unit
import body as B


def turn(yaw, up=0.0, tilt=0.0):
    y, u, t = np.broadcast_arrays(np.asarray(yaw, float), up, tilt); return (Ro.from_euler('z', y.ravel(), True) * Ro.from_euler('x', -u.ravel(), True) * Ro.from_euler('y', t.ravel(), True)).as_matrix().reshape(y.shape + (3, 3))


def keys(t, *k, ease='soft'):
    """Values (numbers or lists) at moments: keys(t, (0, a), (1.2, b), ...). soft: rests at every turning point, never overshoots. flow: one smooth curve through all."""
    x = np.array([a for a, _ in k], float); y = np.array([np.atleast_1d(b) for _, b in k], float); u = np.clip(t, x[0], x[-1])
    if len(x) == 1:
        r = np.repeat(y, len(t), 0)
    elif ease == 'flow' and len(x) > 2:
        r = make_interp_spline(x, y, k=min(3, len(x) - 1), bc_type='clamped' if len(x) > 3 else None)(u)
    else:
        i = np.clip(np.searchsorted(x, u, 'right') - 1, 0, len(x) - 2); s = (u - x[i]) / (x[i + 1] - x[i]); d = np.gradient(y, x, axis=0) if len(x) > 2 else np.zeros_like(y); d[0] = d[-1] = 0      # speeds at the keys: none where the value turns back or holds
        dl = np.diff(y, axis=0) / np.diff(x)[:, None]
        for j in range(1, len(x) - 1):
            stop = dl[j - 1] * dl[j] <= 1e-12; d[j] = np.where(stop, 0, np.sign(dl[j]) * np.minimum(np.abs(d[j]), 1.8 * np.minimum(np.abs(dl[j - 1]), np.abs(dl[j]))))
        h = (x[i + 1] - x[i])[:, None]; s = s[:, None]; a, b, va, vb = y[i], y[i + 1], d[i] * h, d[i + 1] * h      # quintic: no jolt at a key either
        s3, s4, s5 = s ** 3, s ** 4, s ** 5; r = a + va * s + (10 * (b - a) - 6 * va - 4 * vb) * s3 + (-15 * (b - a) + 8 * va + 7 * vb) * s4 + (6 * (b - a) - 3 * (va + vb)) * s5
    return r[:, 0] if np.ndim(k[0][1]) == 0 else r


# How the parts of a face move into an expression: when each starts after the word is given, how long it takes (seconds), how far it goes past.
PARTS = dict(wide=(0.00, 0.16, 0.10), lid=(0.00, 0.18, 0), browIn=(0.03, 0.26, 0.10), browOut=(0.05, 0.30, 0.10), knit=(0.03, 0.30, 0), squint=(0.13, 0.46, 0.04), smile=(0.07, 0.42, 0.07), press=(0.00, 0.20, 0), frown=(0.04, 0.30, 0),
             side=(0.02, 0.32, 0.05), puff=(0.06, 0.30, 0), pout=(0.03, 0.26, 0), oh=(0.04, 0.22, 0.04), open=(0.15, 0.38, 0.09), teeth=(0.13, 0.36, 0), blink=(0.0, 0.12, 0))


def acting(t, *k, lead='L', seed=5, living=1.0):
    """His face through an act: acting(t, (0, 'think'), (1.7, 'notice'), (7.1, 'grin', 1.2), ...): the moment he begins to feel it, what, and how slowly (1 = usual).
    Eyes and brows answer first, one corner of the mouth leads the other, the cheeks fill after it, the lips part last; each goes a little past and comes back. A held mouth is never quite still."""
    import expressions as X
    E = [X.vec(X.E[e[1]]) if isinstance(e[1], str) else X.vec(e[1]) for e in k]; out = np.repeat(E[0][None], len(t), 0)
    for (e0, e1, w) in zip(E[:-1], E[1:], k[1:]):
        slow = w[2] if len(w) > 2 else 1.0
        for c, i in X.CI.items():
            if e0[i] == e1[i]:
                continue
            sd = c[-1] if c[-1] in 'LR' else ''; wait, dur, past = PARTS[c[:-1] if sd else c]; wait += 0.045 * (sd not in ('', lead)); closing = c in ('open', 'teeth', 'oh') and e1[i] < e0[i]; wait, dur = (0.02, 0.30) if closing else (wait, dur)      # (a mouth closes before the smile goes)
            u = (t - w[0] - wait * slow) / (dur * slow); s = np.clip(u, 0, 1); g = s ** 2.2 * (1 + 2.2 * (1 - s) + 1.71 * (1 - s) ** 2); after = np.clip(u - 0.72, 0, None); g = g + (0 if closing else past) * np.where(after > 0, np.sin(np.pi * np.clip(after / 1.15, 0, 1)) ** 2 * (1 - 0.55 * np.clip(after / 1.15, 0, 1)), 0); out[:, i] += (e1[i] - e0[i]) * g
    C = X.CI; sm = 0.5 * (out[:, C['smileL']] + out[:, C['smileR']])
    for j, (c, a) in enumerate((('smileL', 0.030), ('smileR', 0.030), ('browOutL', 0.030), ('browOutR', 0.030), ('browInL', 0.020), ('browInR', 0.020), ('squintL', 0.025), ('squintR', 0.025))):
        out[:, C[c]] += living * life(t, seed + j // 2, a, 0.30) * (0.35 + 0.65 * np.clip(sm, 0, 1) if c.startswith('smile') else 1)
    out[:, C['open']] += living * np.clip(out[:, C['open']] / 0.2, 0, 1) * (life(t, seed + 9, 0.022, 0.45) + 0.030 * (breath(t) - 0.5)); out[:, C['press']] += living * 0.10 * np.clip(life(t, seed + 11, 1.0, 0.18) - 0.9, 0, 1) * (out[:, C['open']] < 0.02); return out


def life(t, seed, amp, slow=0.35, n=5):
    """Slow wandering, never repeating: what keeps a held pose alive."""
    g = np.random.default_rng(seed); f = slow * g.uniform(0.35, 1.6, n); p = g.uniform(0, 6.28, n); a = 1 / (0.5 + f / slow); return amp * (a * np.sin(2 * np.pi * f * t[:, None] + p)).sum(1) / np.sqrt((a ** 2).sum() / 2)


def breath(t, every=3.9, phase=0.0):
    """In (quicker) and out (slower), 0..1."""
    u = ((t + phase) / every) % 1; return np.where(u < 0.40, ss(0, 0.40, u), 1 - ss(0.40, 0.96, u))


def follow(x, dt, freq=2.2, damp=0.75):
    """x as something loosely tied to it moves: later, softer, a little past and back."""
    x = np.asarray(x, float); y, v = x[0].copy(), np.zeros_like(x[0]); out = np.empty_like(x); w = 2 * np.pi * freq; n = 4; h = dt / n
    for i in range(len(x)):
        for k in range(n):
            g = x[i - 1] + (x[i] - x[i - 1]) * (k + 1) / n if i else x[0]; v = v + h * (w * w * (g - y) - 2 * damp * w * v); y = y + h * v
        out[i] = y
    return out


def slerp(A, C, w):
    """Between two series of turns, w per frame."""
    s = A.shape; r = Ro.from_matrix((T(A) @ C).reshape(-1, 3, 3)).as_rotvec(); w = np.broadcast_to(np.asarray(w, float).reshape((-1,) + (1,) * (len(s) - 3)), s[:-2]).ravel()[:, None]; return A @ Ro.from_rotvec(r * w).as_matrix().reshape(s)


def steady(R, sig):
    """A series of turns without its tremor."""
    s = R.shape; q = Ro.from_matrix(R.reshape(-1, 3, 3)).as_quat().reshape(s[0], -1, 4)
    for i in range(1, len(q)):
        q[i] *= np.where((q[i] * q[i - 1]).sum(-1, keepdims=True) < 0, -1, 1)
    q = gaussian_filter1d(q, sig, axis=0, mode='nearest'); return Ro.from_quat(q.reshape(-1, 4)).as_matrix().reshape(s)


def clean(R, root, wide=7, sig=2.0):
    """A recording without the single samples where a marker hopped."""
    from scipy.ndimage import median_filter
    s = R.shape; q = Ro.from_matrix(R.reshape(-1, 3, 3)).as_quat().reshape(s[0], -1, 4)
    for i in range(1, len(q)):
        q[i] *= np.where((q[i] * q[i - 1]).sum(-1, keepdims=True) < 0, -1, 1)
    q = gaussian_filter1d(median_filter(q, (wide, 1, 1), mode='nearest'), sig, axis=0, mode='nearest'); return Ro.from_quat(q.reshape(-1, 4)).as_matrix().reshape(s), gaussian_filter1d(median_filter(root, (wide, 1), mode='nearest'), sig, axis=0, mode='nearest')


def sample(R, root, at):
    """A recording read at any moments (frames, fractions allowed)."""
    at = np.clip(at, 0, len(R) - 1.0001); i = at.astype(int); f = at - i; return slerp(R[i], R[i + 1], f), root[i] * (1 - f[:, None]) + root[i + 1] * f[:, None]


def spun(R, root, yaw, about, to):
    """The whole recording turned by yaw and moved so that `about` comes to `to`."""
    M = turn(yaw); return M @ R, (root - about) @ M.T + to


def join(A, C, fade):
    """Recording C after A with no seam: C starts from A's last frame, and what differs dies away over `fade` frames."""
    (Ra, pa), (Rc, pc) = A, C; n = len(Rc); w = 1 - ss(0, 1, np.arange(1, n + 1) / fade); d = T(Rc[:1]) @ Ra[-1:]; s = Ra.shape[1:]
    r = Ro.from_matrix(d.reshape(-1, 3, 3)).as_rotvec().reshape(1, -1, 3); R = Rc @ Ro.from_rotvec((r * w[:, None, None]).reshape(-1, 3)).as_matrix().reshape((n,) + s)
    v = np.diff(pc, axis=0, prepend=pc[:1] * 2 - pc[1:2]); v = v + ((pa[-1] - pa[-2]) - v[0]) * w[:, None]; p = pa[-1] + np.cumsum(v, 0); p[:, 2] = pc[:, 2] + (pa[-1, 2] - pc[0, 2]) * w      # (on from where A got to, at A's speed)
    return np.concatenate([Ra, R]), np.concatenate([pa, p])


# ---- hands
def handturn(rig, i, fingers, palm):
    """The hand's turn when its fingers point along `fingers` and the palm faces `palm` (frames, 3)."""
    a = unit(rig.fig['J_tip'][i] - rig.J[IX['hand.' + 'LR'[i]]]); return frame(np.asarray(fingers, float), np.asarray(palm, float)) @ frame(a, rig.fig['palm'][i].astype(float)).T


def wristfor(rig, i, contact, Rh, pose, finger=0):
    """Where the wrist must be for a fingertip to be at `contact`."""
    h = rig.hands[i]; tip = h.wr + (0.5 * (h.fing[1]['k'] + h.fing[2]['k'])) @ h.F * h.s if finger == 'knuckles' else h.tip(pose, finger)[0]; return contact - np.einsum('...ij,j->...i', Rh, tip - rig.J[IX['hand.' + 'LR'[i]]])


# ---- feet
def planted(rig, R, root, fps, height=0.012, speed=0.16):
    """When each foot stands, from the recording: {side: [(from, to)]}."""
    p = rig.fk(R, root); out = {}
    for s in 'LR':
        a, t = p[:, IX['foot.' + s]], p[:, IX['toe.' + s]]; v = np.minimum(np.linalg.norm(np.gradient(gaussian_filter1d(a, 1.5, axis=0), axis=0), axis=1), np.linalg.norm(np.gradient(gaussian_filter1d(t, 1.5, axis=0), axis=0), axis=1)) * fps
        on = (v < speed); e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); r = [[a_, b_ - 1] for a_, b_ in zip(e[::2], e[1::2])]; m = []
        for x in r:
            if m and x[0] - m[-1][1] < 0.10 * fps:
                m[-1][1] = x[1]
            else:
                m.append(x)
        out[s] = [tuple(x) for x in m if x[1] - x[0] > 0.10 * fps]
    return out
