"""The sweater's ribbed band kept clear of his thighs where he stands, walks and bends.

Standing, the band is a hoop that goes with his hips (stage.py). When a thigh comes up (a crouch, a long step, a leg he leans on), it cuts through that hoop, and the band
looks bitten into. Here the band is moved out over the thigh by as much as it is inside, and slides up as a whole where the thigh pushes its lower edge up: it stays as
wide as it was, and the sweater above gives. Nothing else of the solved clothes changes.
Where he sits or kneels, the band is cloth of its own (lap.py): this is for thighs up to about 55 degrees, and leaves higher ones alone.

python band.py <act.npz> [more] [--loop]     (cloth.py does it by itself; what was moved is kept in <act>_band.npz: python band.py --undo <act.npz>)
"""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lap
from act import *

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'build', '3d', 'character')

CLEAR, TIME = 0.0058, 2.6      # how far off the denim the band's middle comes to lie where it was inside, and how softly that comes and goes (pictures)
TALL, OVER, CLIMB = 0.94, 0.130, 0.24      # how much of its width the band keeps when it is pushed up; how far up the sweater goes with it (m); how steeply its edge may climb


def lifted(p):
    """How far his higher thigh is up from hanging, degrees, picture by picture."""
    v = np.stack([p[:, IX['shin.' + s]] - p[:, IX['thigh.' + s]] for s in 'LR'], 1); return np.degrees(np.arccos(np.clip(-unit(v)[..., 2], -1, 1))).max(1)


class Clear:
    def __init__(self, look, rig):
        from cloth import normals
        self.normals = normals; h = look.parts['hem']; d = look.parts['sweater']; self.v, self.tq = v, _ = d['v'], look.parts['trousers']['q']; sw = np.load(os.path.join(D, 'P', 'sweater.npz')); loops = [sw[f'loop{k}'] for k in range(4)]; hem = min((l for l in loops if len(l) > 60), key=lambda l: v[l][:, 2].mean())
        self.b = b = lap.Band(h['v'], v, d['q'], hem); self.m = len(b.loop); self.O = h['O'][cKDTree(h['v']).query(b.v, k=24)[1]].mean(1); tz = look.parts['trousers']['v'][:, 2]; self.near = np.nonzero((tz > rig.J[IX['thigh.L'], 2] - 0.19) & np.isin(np.arange(len(tz)), self.tq))[0]      # (only denim that is drawn: the points of the cut-off waist have no surface, and pushed the band about)
        # the sweater above the band goes with its edge, less and less; the sleeves do not
        c = v[b.loop].mean(0); ang = lambda x: np.arctan2(x[:, 0] - c[0], c[1] - x[:, 1]); al = ang(v[b.loop]); self.up = np.where(sw['arm'] > 0.5, 0, 1 - ss(0.0, OVER, v[:, 2] - v[b.loop][:, 2].mean())); self.low = np.nonzero(self.up > 1e-3)[0]
        u = np.interp((ang(v[self.low]) - al[0]) % (2 * np.pi), np.r_[al - al[0], 2 * np.pi], np.arange(self.m + 1)) % self.m; self.li = np.floor(u).astype(int) % self.m; self.lf = (u - np.floor(u))[:, None]

    def need(self, sheet, X, away):
        """How far in the denim each point of the band is, and the way out of it (frames, rows, round)."""
        N = self.normals(X, self.tq)[:, self.near]; X = X[:, self.near]; F, n = sheet.shape[:2]; deep = np.zeros((F, n), np.float32); way = np.zeros((F, n, 3), np.float32)
        for f in range(F):
            e, j = cKDTree(X[f]).query(sheet[f], k=6); k = 1 / np.maximum(e, 1e-4) ** 2; k /= k.sum(1, keepdims=True); w = unit((k[..., None] * N[f][j]).sum(1)); s = (k * np.einsum('pkc,pkc->pk', sheet[f][:, None] - X[f][j], N[f][j])).sum(1); s = np.where(e[:, 0] < 0.09, s, 1.0); deep[f] = (1 - ss(-0.003, 0.003, s)) * np.maximum(CLEAR - s, 0) * away[f]; way[f] = w
        return deep, way

    def moves(self, sweater, sheet, X, away, loop, each=False):
        """The band's own movement (frames, rows, round, 3): out of the denim where it was inside, as wide as it was, soft everywhere."""
        R_, m = lap.ROWS + 1, self.m; F = len(X); D_ = np.zeros((F, R_, m, 3), np.float32); mode = 'wrap' if loop else 'nearest'; G = np.concatenate([sweater[:, self.b.loop][:, None], sheet.reshape(F, lap.ROWS, m, 3)], 1)
        def soft(a, wide, sig):      # at least a, soft along the band and in time (each: pictures that do not follow each other, a grid of glances)
            a = gaussian_filter1d(maximum_filter1d(a, wide, axis=-1, mode='wrap'), sig, axis=-1, mode='wrap')
            if each:
                return a
            own, a = a, gaussian_filter1d(maximum_filter1d(a, 5, axis=0, mode=mode), TIME, axis=0, mode=mode)
            if not loop:      # an act's first and last picture are as deep as they are, whatever comes next to them
                e = np.minimum(np.arange(F), np.arange(F)[::-1]); e = ss(0, 9, e).reshape(-1, *[1] * (a.ndim - 1)); a = a * e + own * (1 - e)
            return a
        up = G[:, :-1] - G[:, 1:]; tall = np.linalg.norm(up, axis=-1); up = unit(np.stack([gaussian_filter1d(up[..., k], 4.0, axis=2, mode='wrap') for k in range(3)], -1)); free = away.reshape(F, R_, m); step = float(np.linalg.norm(np.diff(self.v[self.b.loop], axis=0), axis=1).mean())
        for _ in range(4):
            deep, way = self.need((G + D_).reshape(F, -1, 3), X, away); a = deep.reshape(F, R_, m); w = way.reshape(F, R_, m, 3); a = soft(np.maximum.accumulate(a, 1), 5, 3.0)      # (what is under a point that has to move out moves out too: the band does not curl in below)
            w = np.stack([gaussian_filter1d(w[..., k], 3.0, axis=2, mode='wrap') for k in range(3)], -1); w = w if each else np.stack([gaussian_filter1d(w[..., k], TIME, axis=0, mode=mode) for k in range(3)], -1); D_ += a[..., None] * unit(w)
            for r in range(R_ - 1, 0, -1):      # a rib does not get shorter: what the thigh pushes up takes the rows above along, and the sweater over them
                gap = np.einsum('fmk,fmk->fm', (G + D_)[:, r - 1] - (G + D_)[:, r], up[:, r - 1]); D_[:, r - 1] += (soft(np.maximum(TALL * tall[:, r - 1] - gap, 0), 7, 5.0) * free[:, r - 1])[..., None] * up[:, r - 1]
            # an elastic band climbs a thigh gradually, not in a step: what lies beside a part that is up goes up with it, less and less
            low = np.einsum('fmk,fmk->fm', D_[:, -1], up[:, -1]); high = low.copy()
            for k in range(1, 26):
                high = np.maximum(high, np.maximum(np.roll(low, k, 1), np.roll(low, -k, 1)) - CLIMB * k * step)
            high = gaussian_filter1d(high, 3.0, axis=1, mode='wrap'); lift = np.maximum(high - low, 0); lift = lift if each else gaussian_filter1d(lift, TIME, axis=0, mode=mode); D_ += (lift[:, None] * free)[..., None] * up[:, [0, *range(R_ - 1)]]
        return D_

    def on(self, D_):
        """That movement on the ribs, and on the sweater's lowest part."""
        b, m = self.b, self.m; i, j, k = b.i, (b.i + 1) % m, b.k; fu, ft = b.fu[None, :, None], b.ft[None, :, None]; ribs = (D_[:, k, i] * (1 - fu) + D_[:, k, j] * fu) * (1 - ft) + (D_[:, k + 1, i] * (1 - fu) + D_[:, k + 1, j] * fu) * ft
        e = D_[:, 0]; return ribs, (e[:, self.li] * (1 - self.lf) + e[:, (self.li + 1) % m] * self.lf) * self.up[self.low][None, :, None]


def clear(act, keep, look, rig, loop=False, C=None, each=False):
    """The clothes (keep) with the band out of his thighs. Returns its movement too."""
    C = C or Clear(look, rig); p = rig.fk(act['R'], act['root']); H = rig.helpers(act['R'], p); sheet = rig.skin(C.b.v, C.O, H).astype(np.float32); F = len(p); away = np.repeat((1 - ss(58, 66, lifted(p)))[:, None], (lap.ROWS + 1) * C.m, 1).astype(np.float32); G = np.concatenate([keep['sweater'][:, C.b.loop], sheet], 1)
    for i, s in enumerate('LR'):      # not where his hand goes into the pocket: there the denim over the hand is what the band meets (pocketing.py)
        if np.any(act.get('pocket' + s, 0)):
            g = act['fingers' + s]; hd = rig.skin(look.hands(i, g), look.parts['hand' + s]['O'], H)[:, ::7]
            for f in np.nonzero(np.asarray(act['pocket' + s]) > 0.01)[0]:
                away[f] *= 1 - float(act['pocket' + s][f]) * (1 - ss(0.030, 0.060, cKDTree(hd[f]).query(G[f])[0]))
    D_ = C.moves(keep['sweater'], sheet, keep['trousers'], away, loop, each); put(C, keep, D_, 1); return D_


def put(C, keep, D_, way):
    for f in range(0, len(D_), 60):
        r, s = C.on(D_[f:f + 60]); keep['hem'][f:f + 60] += (way * r).astype(np.float32); keep['sweater'][f:f + 60, C.low] += (way * s).astype(np.float32)


if __name__ == '__main__':
    from stage import Look
    A = [a for a in sys.argv[1:] if not a.startswith('--')]; rig = Rig(); look = Look(rig); C = Clear(look, rig)
    for a in A:
        k = {n: x for n, x in np.load(a[:-4] + '_cloth.npz').items()}; o = a[:-4] + '_band.npz'; act = dict(np.load(a))
        if '--undo' in sys.argv:
            put(C, k, np.load(o)['move'].astype(np.float32), -1); os.remove(o)
        else:
            if lifted(rig.fk(act['R'], act['root'])).max() > 60 or os.path.exists(o):
                print('BAND', os.path.basename(a), 'sits or kneels, or is done'); continue
            D_ = clear(act, k, look, rig, '--loop' in sys.argv, C, os.path.basename(a).endswith('_look.npz')); far = np.linalg.norm(D_, axis=-1); np.savez_compressed(o, move=D_.astype(np.float16)); print('BAND %-24s out by %.1f mm at most, picture %d; first %.1f, last %.1f' % (os.path.basename(a), 1000 * far.max(), far.max((1, 2)).argmax(), 1000 * far[0].max(), 1000 * far[-1].max()), flush=True)
        np.savez(a[:-4] + '_cloth.npz', **k)
