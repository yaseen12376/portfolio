"""His wrists: how far they bend, and an arm that shares a hand's turn the way a real one does.

A hand that is only told where to point leaves all the rest to the wrist, and it breaks. Here the fingertip (or the wrist) stays where it must be,
and the elbow, the forearm and the hand find the turn between them, each within what a person does without strain.

  angles(rig, R, p, side) -> (F, 4) degrees: bend (+ toward the palm, - back), tilt (+ toward the thumb), twist of the forearm (+ palm up, - palm down), elbow (0 straight)
  settle(rig, R, p, side, at, H, pose, tip, pole, keep) -> moves the arm in R and p; returns where the wrist wanted to be and how far the hand left the turn it was asked for

What people need for everyday tasks: about 40 back, 40 forward, 40 side to side in all, most of it toward the little finger, and the forearm 50 to 65 each way
(Ryu 1991, Morrey 1981). He stays inside that: a hand near its end looks strained."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Ro

from rig import BONES, IX, T, unit

LIMIT = dict(bend=(-38.0, 26.0), tilt=(-22.0, 12.0), twist=(-62.0, 68.0))
EASY = dict(bend=(-8.0, 26.0), tilt=(-5.0, 15.0), twist=(5.0, 50.0))      # where each likes to be, and how loosely
SURFACE = (3.0, 3.0, 0.35)      # keep: a palm lying on something may turn on it, not lift off it
UPRIGHT = (0.35, 3.0, 3.0)      # what he holds stays upright: it may only turn about the thumb's side
FREE = (0.45, 0.45, 0.45)
FIRM = (1.2, 1.2, 1.2)


def angles(rig, R, p, s):
    i = 'LR'.index(s); h = rig.hands[i]; U, L, H = (IX[b + '.' + s] for b in ('uparm', 'loarm', 'hand')); f = unit(p[:, H] - p[:, L]); u = unit(p[:, L] - p[:, U]); l, a, n = (R[:, H] @ h.F[k] for k in range(3)); d = lambda x, y: (x * y).sum(-1)
    bend = np.arctan2(-d(f, n), d(f, a)); tilt = np.arcsin(np.clip(-d(f, l), -1, 1)); hinge = R[:, L] @ rig.hinge['arm.' + s]; e = np.cross(hinge, f); m = np.cross(f, e) * (1 if s == 'L' else -1)      # (e: where the forearm goes when the elbow bends; m: toward his middle)
    c = np.cross(a, f); k = 1 / np.maximum(1 + d(a, f), 1e-3); n2 = n + np.cross(c, n) + np.cross(c, np.cross(c, n)) * k[:, None]      # the palm, with the wrist's own bend taken out
    return np.degrees(np.stack([bend, tilt, np.arctan2(d(n2, e), d(n2, m)), np.arccos(np.clip(d(u, f), -1, 1))], 1))


def over(a):
    """How far each angle is past its limit, degrees (F, 3)."""
    return np.stack([np.maximum(np.maximum(lo - a[:, i], a[:, i] - hi), 0) for i, (lo, hi) in enumerate(LIMIT.values())], 1)


def says(a):
    """What is wrong with one wrist (4 angles), in words."""
    o = over(np.asarray(a)[None])[0]; w = (('bent back', 'bent in'), ('tilted out', 'tilted to the thumb'), ('palm turned down', 'palm turned up')); return ['%s %.0f' % (w[i][int(a[i] > 0)], abs(a[i])) for i in range(3) if o[i] > 1.5]


def settle(rig, R, p, s, at, H, pose, tip, pole, keep=FIRM, elbow=0.55, steps=30, easy=EASY, smooth=0.0):
    """at (F, 3): where the fingertip `tip` is (None: the wrist; 'knuckles'; a place in the hand: across, along, out of the palm; or (F, 3) from the wrist, as the hand is at rest); H (F, 3, 3) the turn asked for; pole (F, 3) the way the elbow should point."""
    i = 'LR'.index(s); h = rig.hands[i]; U, L, W = (IX[b + '.' + s] for b in ('uparm', 'loarm', 'hand')); F = len(at); l1, l2 = rig.len[BONES[L]], rig.len[BONES[W]]; a0 = p[:, U]; keep = np.asarray(keep, float); up = unit(p[:, IX['neck']] - p[:, 0]); mid = p[:, IX['waist']]
    side = unit(R[:, IX['chest']] @ np.array([1.0 if s == 'L' else -1.0, 0, 0])); hand0 = rig.J[W]
    to = np.zeros(3) if tip is None else tip if isinstance(tip, np.ndarray) else np.asarray(tip, float) @ h.F if isinstance(tip, tuple) else (h.wr + (0.5 * (h.fing[1]['k'] + h.fing[2]['k'])) @ h.F * h.s if tip == 'knuckles' else h.tip(pose, tip)[0]) - hand0
    pole = np.broadcast_to(pole, (F, 3)); Fr = np.einsum('fij,kj->fki', H, h.F)      # the hand's own axes as asked for: across, along, out of the palm

    def pose_of(x):
        D = Ro.from_rotvec(np.einsum('fk,fkj->fj', x[:, :3], Fr)).as_matrix(); Hn = D @ H; t = at - np.einsum('fij,fj->fi', Hn, np.broadcast_to(to, (F, 3))); ax = unit(t - a0); c, sn = np.cos(x[:, 3:]), np.sin(x[:, 3:]); pl = pole - (pole * ax).sum(-1, keepdims=True) * ax; pl = pl * c + np.cross(ax, pl) * sn
        Rq, q = R.copy(), p.copy(); rig.limb(Rq, q, s, 'arm', t, pl, Hn); return Rq, q, t

    def cost(x):
        Rq, q, t = pose_of(x); g = angles(rig, Rq, q, s); o = [x[:, :3] @ keep if keep.shape == (3, 3) else x[:, :3] * keep, elbow * x[:, 3:]]; mid_, lo_ = zip(*easy.values()); o += [0.30 * (g[:, :3] - mid_) / lo_, over(g) / 4.0]; el = q[:, L]
        o += [np.maximum(((el - a0) * up).sum(-1, keepdims=True) + 0.02, 0) * 12, np.maximum(0.085 - ((el - mid) * side).sum(-1, keepdims=True), 0) * 14, np.linalg.norm(q[:, W] - t, axis=-1, keepdims=True) * 25]      # the elbow below the shoulder, and outside his ribs; the hand arrives
        return np.concatenate(o, 1)

    x = np.zeros((F, 4)); r = cost(x); lam = np.full(F, 1e-2)
    for _ in range(steps):
        Jc = np.stack([(cost(x + 1e-4 * np.eye(4)[k]) - r) / 1e-4 for k in range(4)], 2); A = np.einsum('fmi,fmj->fij', Jc, Jc); b = np.einsum('fmi,fm->fi', Jc, r); dx = -np.linalg.solve(A + lam[:, None, None] * (np.eye(4) + A * np.eye(4)), b[..., None])[..., 0]; dx *= np.minimum(1, 0.35 / np.maximum(np.abs(dx).max(1, keepdims=True), 1e-9))
        n = cost(x + dx); ok = (n ** 2).sum(1) < (r ** 2).sum(1); x[ok] += dx[ok]; r[ok] = n[ok]; lam = np.where(ok, lam * 0.4, lam * 5).clip(1e-6, 1e4)
    if smooth and F > 3:      # (in frames: what the solver chose must not flicker)
        x = gaussian_filter1d(x, smooth, axis=0, mode='nearest')
    Rq, q, t = pose_of(x); R[:] = Rq; p[:] = q; return t, np.degrees(x)


def relax(rig, R, root, s, touch=None, held=None, turnin=None, lag=0.07, fps=30, keep=(0.8, 0.8, 0.8), smooth=2.0, elbow=0.55):
    """A whole act's arm, eased. touch (F, 3): what of the hand must stay where it is (from the wrist, as the hand is at rest), held (F,) 0..1: how much it must;
    keep: how firmly it holds the turn asked for, once or per frame (F, 3);
    where nothing holds it the hand trails the forearm by `lag` seconds and turns in by `turnin` degrees, as a loose hand does."""
    F = len(R); W, L = IX['hand.' + s], IX['loarm.' + s]; p = rig.fk(R, root); held = np.zeros(F) if held is None else np.asarray(held, float); H = R[:, W].copy(); at = p[:, W].copy(); f = np.arange(F, dtype=float)
    if touch is not None:
        touch = touch * held[:, None]; at = at + np.einsum('fij,fj->fi', H, touch)
    b = np.clip(f - lag * fps * (1 - held), 0, F - 1); i = np.floor(b).astype(int); j = np.minimum(i + 1, F - 1); D = Ro.from_matrix(T(H[i]) @ H[j]).as_rotvec() * (b - i)[:, None]; H = H[i] @ Ro.from_rotvec(D).as_matrix()
    if turnin is not None:
        ax = unit(p[:, W] - p[:, L]); H = Ro.from_rotvec(ax * np.radians(turnin * (1 if s == 'L' else -1))[:, None]).as_matrix() @ H
    m = p[:, L] - (p[:, IX['uparm.' + s]] + p[:, W]) / 2; pole = unit(m + 1e-6); _, x = settle(rig, R, p, s, at, H, None, touch, pole, keep, elbow, smooth=smooth); return angles(rig, R, rig.fk(R, root), s), x
