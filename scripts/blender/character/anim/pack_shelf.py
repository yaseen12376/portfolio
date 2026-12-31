"""The jars' pieces for the page (src/sections/shelf-cameo.js, ?him=new), in the form scripts/pack_cameo_shelf.py gives today's.

  python pack_shelf.py [--from <dir with restL/, tripR/, claims/ ... each f_0001.png ...>] [--keep <a packed shelf>] [--to <dir>] [--q 82] [--final]

--keep: a set that is not in --from is taken from there as it is (so only what is new has to be rendered).

Writes build/assets/character/shelf/: <part>.bin (`ways`: how he gets about; then one for each jar), manifest.json: for each picture which part, where in it and where in his box it
goes; for each set how far along the floor each picture is; for each jar what he does there and where it shows on the glass. The jars' own outline and masks are today's (public/shelf-cameo)."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acts import shelf_set as G
from clay_shelf import BOX
from rig import IX

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4)); OUT = os.path.join(ROOT, 'build', 'assets', 'character', 'shelf'); ANIM = os.path.join(ROOT, 'build', '3d', 'character', 'P', 'anim')
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
IDS = {'claims-workbench': ('claims', 'L'), 'athletevision': ('athletevision', 'L'), 'neernaadi': ('neernaadi', 'R'), 'mission-builder-3d': ('mission', 'L'), 'courier': ('courier', 'L'), 'attendance': ('attendance', 'R'),
       'indoor-tracking': ('indoor', 'L'), 'observex': ('observex', 'R'), 'kps-cleano': ('cleano', 'R'), 'adraf': ('adraf', 'L'), 'airdraw': ('airdraw', 'R')}
FREE = ('neernaadi', 'attendance', 'observex', 'airdraw')      # (done from where he stands for the jar at his other side)
BAND = (4.3, 6.4)      # units over his floor his head is at, before the page's word: how far it goes there, each side, is packed (`clear`)
BACK = 1.04      # what the page calls it when he is behind the jars


def main():
    old = json.load(open(os.path.join(ROOT, 'public', 'him', 'shelf', 'manifest.json'))); U = old['units']; keep, to = arg('--keep', None), arg('--to', OUT); had = json.load(open(f'{keep}/manifest.json')) if keep else None; u = G.MEDIA / U; src, q = arg('--from', os.path.join(ROOT, 'build', 'review', 'character', 'shelf', 'clay')), int(arg('--q', 82)); fl = float(np.load(f'{ANIM}/shelf_restR.npz')['floor']); jar = G.Jar(fl, 1)
    ground = float(jar.raw(np.zeros((1, 3)))[0, 1]) / u; floor = ground + G.FRONT / u; r4 = lambda v: round(float(v), 5); act = {}; at = lambda n: act.setdefault(n, np.load(f'{ANIM}/shelf_{n}.npz'))
    spot = lambda p: [r4((G.see(p, fl)[0] - G.AT[0]) / u), r4((G.see(p, fl)[1] - G.AT[1]) / u + floor)]
    ways, sets, acts, parts = [('rest_00', 'restL', 0), ('rest_01', 'restR', 0)], {}, {}, {}
    for s in 'LR':
        n = len(at('rest' + s)['R']) - 1; sets['idle' + s] = dict(n=n, fps=30); ways += [(f'idle{s}_{i:02d}', 'rest' + s, i) for i in range(1, n)]
        n = len(at('you' + s)['R']) - 1; sets['you' + s] = dict(n=n, fps=30, whole=True); ways += [(f'you{s}_{i:02d}', 'you' + s, i) for i in range(1, n)]
        d = at('trip' + s); c = [int(x) for x in d['cut']]; T = len(d['R']) - 1; back = (d['root'][:, 1] - d['root'][0, 1]) / (d['root'][c[0]:c[2], 1].mean() - d['root'][0, 1]) * BACK
        for name, a, b, last in (('go', 0, c[0], c[0]), ('walk', c[1], c[2], c[2] - 1), ('stop', c[3] if len(c) > 3 else c[2], T, T - 1)):
            sets[name + s] = dict(n=b - a, fps=30, x=[r4((d['px'][i] - d['px'][a]) / u) for i in range(a, b + 1)], y=[r4(back[i]) for i in range(a, b + 1)]); ways += [(f'{name}{s}_{i - a:02d}', 'trip' + s, i) for i in range(a + (name != 'walk'), last + 1)]
        # (after an odd number of steps he stops on the other foot)
        o = at('odd' + s); a, T = int(o['cut'][3]), len(o['R']) - 1; back = (o['root'][:, 1] - d['root'][0, 1]) / (d['root'][c[0]:c[2], 1].mean() - d['root'][0, 1]) * BACK
        sets['odd' + s] = dict(n=T - a, fps=30, x=[r4((o['px'][i] - o['px'][a]) / u) for i in range(a, T + 1)], y=[r4(back[i]) for i in range(a, T + 1)]); ways += [(f'odd{s}_{i - a:02d}', 'odd' + s, i) for i in range(a + 1, T)]
    n = len(at('turn')['R']) - 1; sets['turn'] = dict(n=n, fps=30); ways += [(f'turn_{i:02d}', 'turn', i) for i in range(1, n)]; parts['ways'] = ways
    for id_, (name, side) in IDS.items():
        d = at(name); c, T = int(d['cut'][0]), len(d['R']) - 1; m = [int(x) - c for x in d['marks']] if 'marks' in d.files else []; a = acts[id_] = dict(side=side, dist=r4(0.5 * G.GAP / u), small=False, n=c, do=T - c, marks={}, free=id_ in FREE)
        if name == 'indoor':
            a['marks'] = dict(ring=m[0], ring2=m[1]); a['tip'] = [spot(G.spot(name, fl))] * (T - c + 1)
        elif name == 'mission':
            a['marks'] = dict(breath=m[0]); a['mouth'] = spot(G.spot(name, fl))
        elif name == 'cleano':
            a['marks'] = dict(gleam=m[0]); a['gleam'] = [0.10, -0.12]; a['tip'] = [spot(G.spot(name, fl))] * (T - c + 1)
        elif name == 'airdraw':
            p0, p1 = (int(x) - c for x in d['pen']); L = d['line']; a['marks'] = dict(pen=p0, up=p1); a['tip'] = [spot(L[min(max(i - 3, 0), len(L) - 1)]) for i in range(T - c + 1)]
        parts[id_] = [(f'{id_}.in_{i:02d}', name, i) for i in range(1, c + 1)] + [(f'{id_}.do_{i:02d}', name, c + i) for i in range(1, T - c)]
    kept = {a for p in parts.values() for _, a, _ in p if keep and not os.path.isdir(f'{src}/{a}')}; bins = {b: open(f'{keep}/{b}.bin', 'rb').read() for b in had['bins']} if keep else {}
    miss = [f'{src}/{a}/f_{i + 1:04d}.png' for p in parts.values() for n, a, i in p if (n not in had['frames'] if a in kept else not os.path.exists(f'{src}/{a}/f_{i + 1:04d}.png'))]
    if miss:
        raise SystemExit(f'{len(miss)} pictures are missing, the first {miss[0]}')
    px = had['px'] / u if keep else Image.open(f'{src}/restL/f_0001.png').width / BOX[2]; F, B, reach = {}, {}, {}; os.makedirs(to, exist_ok=True)

    def one(x):
        name, a, i = x
        if a in kept:
            f = had['frames'][name]; data = bins[f['in']][f['file'][0]:sum(f['file'])]; al = np.asarray(Image.open(BytesIO(data)).convert('RGBA'))[..., 3] > 2; k = px * u; y0 = (floor - f['at'][1]) * k; band = al[max(0, round(y0 - BAND[1] * k)):max(0, round(y0 - BAND[0] * k))].any(0).nonzero()[0]; reach[name] = (band[0] / k + f['at'][0], band[-1] / k + f['at'][0]) if len(band) else (0, 0)
            return name, f['at'], data, 99
        im = Image.open(f'{src}/{a}/f_{i + 1:04d}.png').convert('RGBA'); al = np.asarray(im)[..., 3] > 2; y, x = np.nonzero(al.any(1))[0], np.nonzero(al.any(0))[0]; b = (int(x[0]), int(y[0]), int(x[-1]) + 1, int(y[-1]) + 1); o = BytesIO(); im.crop(b).save(o, 'WEBP', quality=q, alpha_quality=92, method=4)
        k = px * u; f0 = -BOX[1] * px; band = al[max(0, round(f0 - BAND[1] * k)):round(f0 - BAND[0] * k)].any(0).nonzero()[0]; reach[name] = ((band[0] / px + BOX[0]) / u, (band[-1] / px + BOX[0]) / u) if len(band) else (0, 0)
        return name, [r4(b[0] / px / u + BOX[0] / u), r4(b[1] / px / u + BOX[1] / u + floor)], o.getvalue(), min(b[0], im.width - b[2])
    for part, names in parts.items():
        k = 0; near = 99
        with open(f'{to}/{part}.bin', 'wb') as fh, ThreadPoolExecutor(6) as ex:
            for name, p, data, edge in ex.map(one, names):
                F[name] = {'at': p, 'file': [k, len(data)], 'in': part}; k += len(data); fh.write(data); near = min(near, edge)
        B[part] = k; print('%-20s %4d pictures %5.1f MB, %d px from the edge' % (part, len(names), k / 1e6, near), flush=True)
    for id_, a in acts.items():      # (not what he only brushes on the way: a tenth of the time may be over it)
        v = np.array([reach[n] for n in reach if n.startswith(id_ + '.do')]); a['clear'] = [r4(np.quantile(v[:, 0], 0.1)), r4(np.quantile(v[:, 1], 0.9))]
    rest = np.array([v for n, v in reach.items() if n.startswith(('rest', 'idle'))]); clear = [r4(rest[:, 0].min()), r4(rest[:, 1].max())]; print('reach', clear, {k: a['clear'] for k, a in acts.items()})
    M = dict(clear=clear, px=round(px * u, 4), box=[r4(BOX[0] / u), r4(-(BOX[1] / u + floor)), r4(BOX[2] / u), r4(BOX[3] / u)], clay='--final' not in sys.argv, bins=B, sets=sets, acts=acts, rest='LR', step=int(at('tripR')['cut'][1] - at('tripR')['cut'][0]) // 2, stride=r4((at('tripR')['px'][int(at('tripR')['cut'][2])] - at('tripR')['px'][int(at('tripR')['cut'][1])]) / 2 / u), dome=old['dome'], glass=old['glass'], floor=r4(floor), ground=r4(ground), units=U, frames=F)
    json.dump(M, open(f'{to}/manifest.json', 'w'), separators=(',', ':')); print('PACKED', len(F), 'pictures, %.1f MB' % (sum(B.values()) / 1e6), 'box', M['box'], 'px', M['px'], 'floor', M['floor'], M['ground'])


if __name__ == '__main__':
    main()
