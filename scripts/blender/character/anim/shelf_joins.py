"""The jars' clips, one after another in any order (acts/shelf.py): his clothes are brought to lie the same wherever one can follow another.

  python shelf_joins.py <A: dir of the clips> [names]      (after cloth.py, before the pictures; it reads <clip>_cloth.npz and writes <clip>_cloth.npz, keeping the simulated ones as <clip>_cloth_raw.npz)

What has to be the same: a piece begins as he rests on that side, and is repeated from where he has come in (`cut`) to its end; a look round begins and ends at rest; a turn goes from one
rest to the other; of a walk, the round of two steps begins and ends as the way out of the gap ended, and as the way into the next begins.
Where his legs only sway, the jeans keep the resting folds all through, carried by the bones: a second simulation would settle in others. When his hand leaves the pocket, they are those of
the same rest without a hand in it, and the denim is laid over the hand as long as it is there (pocketing.py)."""
import os
import shutil
import sys

import numpy as np

from stage import *

FULL = 560      # px he is tall, for the numbers
SIDE = dict(claims='L', athletevision='L', neernaadi='R', mission='L', courier='L', attendance='R', indoor='L', observex='R', cleano='R', adraf='L', airdraw='R', youR='R', youL='L', tripR='R', tripL='L', oddR='R', oddL='L')
FOLDED = ('athletevision',)      # arms crossed from `cut` on: simulated, one sleeve works its way through the other
NAMES = ['restR', 'restL', 'turn', 'youR', 'youL', 'claims', 'athletevision', 'neernaadi', 'mission', 'courier', 'attendance', 'indoor', 'observex', 'adraf', 'cleano', 'airdraw', 'tripR', 'tripL', 'oddR', 'oddL']


def raw(A, n):
    """The clothes as cloth.py left them. (What is written here is marked by a small file beside it: the clothes' own file holds nothing but clothes.)"""
    p = f'{A}/shelf_{n}_cloth.npz'; r = f'{A}/shelf_{n}_cloth_raw.npz'; m = f'{A}/shelf_{n}_cloth.joined'; own = os.path.exists(m) and abs(float(open(m).read()) - os.path.getmtime(p)) < 1
    if not own and 'joined' not in np.load(p).files:
        shutil.copyfile(p, r)
    return dict(np.load(r))


def empty(A, s, d, had):
    """His jeans and the ribbed hem as he rests on side s, with nothing in the pocket: the same folds, as a hand is only laid under them afterwards."""
    from cloth import dress
    p = f'{A}/shelf_rest{s}_empty.npz'; src = os.path.getmtime(f'{A}/shelf_rest{s}.npz')
    if not os.path.exists(p) or os.path.getmtime(p) < src:
        F = len(d['R']); a = {k: (x[:8] if np.ndim(x) and len(x) == F else x) for k, x in d.items()}; a['pocketL'] = a['pocketR'] = np.zeros(8); c = dress(a, say=lambda *_: None)[0]; np.savez(p, **{k: c[k][0] for k in ('trousers', 'hem')})
    c = np.load(p); e = {k: c[k].astype(float) for k in c.files}; print('  rest', s, 'without a hand in the pocket: px off', {k: 'half of it %.2f, at most %.1f' % (np.median(q), q.max()) for k in e for q in [np.linalg.norm(e[k] - had[k][0], axis=1) * FULL]}); return e


def over(k, y, look, d):
    """y (F, n, 3): jeans or hem with nothing in the pocket; laid over his hand while it is in, as cloth.py does."""
    import pocketing as K
    g = (d['fingersL'], d['fingersR']); hd = {s: look.rig.skin(look.hands(i, g[i]), look.parts['hand' + s]['O'], look.rig.helpers(d['R'], look.rig.fk(d['R'], d['root']))) for i, s in enumerate('LR')}; am = {s: d['pocket' + s] for s in 'LR'}
    if k == 'hem':
        return K.press(y, look, 'hem', look.parts['hem']['v'][:, 2] > -9, hd, am, 0.0012)
    pk = np.load(os.path.join(D, 'P', 'anim', 'jeans.npz'))['pocket']; return K.cover(K.press(y, look, 'trousers', (pk < -0.0052) & (look.parts['trousers']['v'][:, 2] > 0.150), hd, am, 0.0060), look, hd, am)


def main():
    A = sys.argv[1]; todo = [x for x in sys.argv[2:] if x[0] != '-'] or [n for n in NAMES if os.path.exists(f'{A}/shelf_{n}_cloth.npz')]; look = Look(Rig()); rest, bare, half = {}, {}, {}      # (half: his clothes half way round the two steps he repeats, where the way he stops on the other foot begins)
    at = lambda k, r: look.at(k['R'][r], k['root'][r], (k['fingersL'][r], k['fingersR'][r]), gaze=k['gaze'][r])[0]
    smooth = lambda u: (lambda w: w ** 3 * (10 - 15 * w + 6 * w * w))(np.clip(u, 0, 1))
    for s in 'RL':
        d, c = dict(np.load(f'{A}/shelf_rest{s}.npz')), raw(A, 'rest' + s); rest[s] = (d, c, at(d, slice(0, 1)))
    for n in todo:
        d, c = dict(np.load(f'{A}/shelf_{n}.npz')), raw(A, n); F, fps = len(d['R']), float(d['fps']); T = F - 1; way = np.zeros((F, 3)); says = []
        if 'px' in d:      # (walking, he goes along with the camera: folds are compared where he is)
            way[:, 0] = d['cam_at'][:, 0] - d['cam_at'][0, 0]; way = way - (way[0] - 0)
        a = SIDE.get(n) or n[-1] if n != 'turn' else 'L'; b = 'R' if n == 'turn' else a; now = at(d, slice(None)); legs = now['trousers'] - way[:, None]; still = np.linalg.norm(legs - rest[a][2]['trousers'], axis=2).max() * FULL
        for k, x in c.items():
            if x.ndim != 3 or k not in rest[a][1]:
                continue
            h0, h1 = rest[a][1][k][0].astype(float), rest[b][1][k][0].astype(float); y = x - way[:, None]; off = lambda e: np.linalg.norm(e, axis=1).max() * FULL; e0 = h0 - y[0]
            if k in ('trousers', 'hem') and still < 40 and n[:4] != 'rest' and np.min(d['pocketL']) < 1:
                if a not in bare:
                    bare[a] = empty(A, a, *rest[a][:2])
                y = over(k, now[k] - way[:, None] + (bare[a][k] - rest[a][2][k][0]), look, d).astype(float); e0 = h0 - y[0]; y += np.asarray(d['pocketL'], float)[:, None, None] * e0; says.append('%s kept, without his hand (at the start off by %.2f)' % (k, off(e0)))
            elif k in ('trousers', 'hem') and still < 40 and n[:4] != 'rest':
                y = (now[k] - way[:, None]) + (h0 - rest[a][2][k][0]); says.append(f'{k} kept')
            else:      # keys: (picture, what it is off there); between them it goes over from one to the other
                if n[:4] == 'rest':
                    keys = [(0, 0 * e0), (T, y[0] - y[T])]
                elif n[:4] == 'trip':
                    u = [int(q) for q in d['cut']]; m = y[u[0]]; keys = [(0, e0), (min(15, u[0] - 1), 0 * e0), (u[0], 0 * e0)] + [(q, m - y[q]) for q in u[1:]] + [(min(u[-1] + 30, T - 16), 0 * e0), (T - 15, 0 * e0), (T, h1 - y[T])]
                elif n == 'turn' or n[:3] == 'you':
                    keys = [(0, e0), (T, h1 - y[T])]
                elif n[:3] == 'odd':      # (only its end is used, from the picture its steps are over)
                    if a not in half:
                        v = dict(np.load(f'{A}/shelf_trip{a}.npz')); i = (int(v['cut'][1]) + int(v['cut'][2])) // 2; half[a] = {q: x_[i] - [v['cam_at'][i, 0] - v['cam_at'][0, 0], 0, 0] for q, x_ in np.load(f'{A}/shelf_trip{a}_cloth.npz').items() if x_.ndim == 3}
                    u = int(d['cut'][3]); e = half[a][k] - y[u]; keys = [(0, e), (u, e), (min(u + 30, T - 16), 0 * e0), (T - 15, 0 * e0), (T, h1 - y[T])]
                else:      # (the piece itself is repeated from `cut` to its end)
                    u = int(d['cut'][0]); g = min(u - 1, 21)
                    if n in FOLDED and k == 'sweater':      # (the bones carry his crossed sleeves as they lie when he has folded them)
                        y[u:] = now[k][u:] + (y[u] - now[k][u])
                    keys = [(0, e0), (g, 0 * e0), (u, 0 * e0), (T - 18, 0 * e0), (T, y[u] - y[T])]
                says.append('%s off %s' % (k, ' '.join('%d:%.1f' % (q, off(e)) for q, e in keys if off(e) > 0.05))); z = y.copy()
                for (p, e), (q, f) in zip(keys[:-1], keys[1:]):
                    w = smooth((np.arange(p, q + 1) - p) / max(q - p, 1))[:, None, None]; z[p:q + 1] = y[p:q + 1] + (1 - w) * e + w * f
                y = z
            c[k] = (y + way[:, None]).astype(np.float32)
        p = f'{A}/shelf_{n}_cloth.npz'; np.savez(p, **c); open(f'{A}/shelf_{n}_cloth.joined', 'w').write(repr(os.path.getmtime(p))); print('JOINS %-14s legs %.0f px; %s' % (n, still, '; '.join(says)), flush=True)


if __name__ == '__main__':
    main()
