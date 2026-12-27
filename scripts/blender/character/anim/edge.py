"""A resting hand's fingers, laid over the edge of what it rests on: each one bends as far as the edge lets it, and never into it."""
import numpy as np
from scipy.ndimage import gaussian_filter1d, minimum_filter1d

from hands import vec

BEND = np.linspace(-0.4, 1.35, 15)      # how much of the pose's bend


def over(rig, R, at, s, pose, top, edge, room=0.0010, soft=2.5):
    """R, at (F, ...): the hand's turn and place. The thing: everything under z = top and behind y = edge. Returns the fingers (F, 20), and how deep they still are (F, 5) in metres."""
    from rig import IX
    i = 'LR'.index(s); h = rig.hands[i]; J = rig.J[IX['hand.' + s]]; pv = vec(pose) if isinstance(pose, dict) else np.asarray(pose, float); F = len(R); deep = np.zeros((F, 5, len(BEND)))
    who = [f['m'] & ((h.q - f['k']) @ f['d'] > 0.004) for f in h.fing] + [h.tw > 0.9]; use = lambda v: np.einsum('fij,vj->fvi', R, v - J) + at[:, None]
    for n, b in enumerate(BEND):
        x = pv.copy(); x[[0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14]] *= b; x[17:20] *= b; w = use(h.shape(x)); d = np.minimum(w[..., 1] - edge, top - w[..., 2])
        for k, m in enumerate(who):
            deep[:, k, n] = np.clip(d[:, m].max(1), 0, None)
    ok = deep <= np.maximum(room, deep.min(2, keepdims=True) + 0.0003); best = np.where(ok, BEND, -9).max(2); best = np.minimum(best, 1.0) if soft is None else gaussian_filter1d(minimum_filter1d(best, 3, axis=0), soft, axis=0, mode='nearest'); out = np.repeat(pv[None], F, 0)
    for k in range(4):
        out[:, 4 * k:4 * k + 3] *= best[:, k:k + 1]
    out[:, 17:20] *= best[:, 4:5]; return out, np.stack([[np.interp(best[f, k], BEND, deep[f, k]) for k in range(5)] for f in range(F)])
