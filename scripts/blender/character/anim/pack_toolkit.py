"""Toolkit's pictures for the page (src/sections/toolkit-cameo.js with ?him=new), in the form scripts/pack_cameo_toolkit.py gives today's.

  python pack_toolkit.py [--from <dir with tool_all/, tool_down/, tool_shut/, tool_look/, each f_0001.png ...>] [--out <dir>] [--q 84] [--clay]

Writes build/assets/character/toolkit/: frames.bin, manifest.json (for each picture where it goes and how the handle lies in it), and look/: his head turned to every cell of a grid, crops of
the ready picture (look/ready.webp) with maps of how he moves from cell to cell (src/sections/hero-him.js draws them)."""
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clay_toolkit as C
from acts import toolkit as TK
from acts import toolkit_set as G
from pack_about import melt

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4)); ANIM = os.path.join(ROOT, 'build', '3d', 'character', 'P', 'anim')
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SLACK, REACH = 0.09, 5.15      # as in the page's script; how far under the line the lowest tool is, units
FLAT = 0.86      # from this on the glass looks as if it faced us


def main():
    src, out, q = arg('--from', os.path.join(ROOT, 'build', 'review', 'character', 'toolkit', 'clay')), arg('--out', os.path.join(ROOT, 'build', 'assets', 'character', 'toolkit')), int(arg('--q', 84)); os.makedirs(out, exist_ok=True); d = {n: np.load(f'{ANIM}/tool_{n}.npz') for n in ('all', 'down', 'shut', 'look')}; fl = float(d['all']['floor']); L = json.load(open(f'{ANIM}/tool_look.json')); w, U = TK.WHEN, G.UNIT; r4 = lambda v: round(float(v), 4)
    ways, n = [], {}; put = lambda s, i, a, f, on=None: ways.append((f'{s}_{i:02d}', a, f, on))
    for i in range(TK.END + TK.PUSH + 1):
        put('path', i, 'all', w['path'] + i); ways.append((f'path_{i:02d}b', 'shut', i, f'path_{i:02d}'))
    per = int(d['down']['per'])
    for k in range(3):
        put('look', k, 'down', k * per); [put(f'down{k}', i, 'down', k * per + i) for i in range(1, TK.DOWN)]
    [put('open', i, 'all', w['open'] + i) for i in range(1, TK.OPEN[0])]; [put('shut', i, 'all', w['shut'] + i) for i in range(1, TK.SHUT[0])]
    for s in 'LR':
        [put('go' + s, i, 'all', w['go' + s] + i) for i in range(1, TK.GO)]; [put('walk' + s, i, 'all', w['walk' + s] + i) for i in range(2 * TK.STEP)]
        for a in (0, TK.STEP):
            [put(f'to{s}{a}', i, 'all', w[f'to{s}{a}'] + i) for i in range(1, TK.TO)]
    joins = {f'down{k}': [f'look_{k:02d}', 'path_00'] for k in range(3)} | dict(open=[f'path_{TK.END}', f'path_{TK.REST_AT}'], shut=['path_00', 'path_00'])
    for s in 'LR':
        joins[f'go{s}'] = ['path_00', f'walk{s}_00']; joins.update({f'to{s}{a}': [f'walk{s}_{a:02d}', 'path_00'] for a in (0, TK.STEP)})
    file = lambda a, f: f'{src}/tool_{a}/f_{f + 1:04d}.png'; miss = [file(a, f) for _, a, f, _ in ways if not os.path.exists(file(a, f))]; assert not miss, (len(miss), miss[:2]); px = Image.open(file('all', 0)).width / C.BOX[2]; hold = {a: C.hold(d[a]['handle'], fl) for a in ('all', 'down', 'shut')}
    for h in hold.values():
        h[:, 6] = np.minimum(1, h[:, 3] / FLAT)
    irises = None if '--clay' in sys.argv else json.load(open(arg('--where', os.path.join(ROOT, 'build', 'review', 'character', 'toolkit', 'film', 'where', 'shut.json')))); F = {}; eyes = L['places']['ready']['eyes']; ew, eh = eyes[2] - eyes[0], eyes[3] - eyes[1]

    def one(x):
        name, a, f, on = x; im = Image.open(file(a, f)).convert('RGBA')
        if on:      # (his eyes shut: what differs from the picture with them open)
            o = np.asarray(Image.open(file('all', w['path'] + f)).convert('RGBA')).astype(int); m = np.abs(np.asarray(im).astype(int) - o).max(-1) > 6
            if irises:      # (finished pictures differ a little everywhere: only his eyes are taken, with a soft edge)
                b = np.array([(x, y, x + w_, y + h_) for x, y, w_, h_ in irises[f'f_{f + 1:04d}'][2:]], float); g = 1.35 * (b[:, 2:] - b[:, :2]).max(); lo, hi = b[:, :2].min(0) - g, b[:, 2:].max(0) + g; yy, xx = np.mgrid[0:im.height, 0:im.width]; e = np.minimum(np.minimum(xx - lo[0], hi[0] - xx), np.minimum(yy - lo[1], hi[1] - yy)); m = e > 0; a_ = np.asarray(im).copy(); a_[..., 3] = (a_[..., 3] * np.clip(e / 5, 0, 1)).astype(np.uint8); im = Image.fromarray(a_)
        else:
            m = np.asarray(im)[..., 3] > 2
        y, x_ = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
        if not len(y):
            return name, None, None, on, 99
        b = (int(x_[0]), int(y[0]), int(x_[-1]) + 1, int(y[-1]) + 1); buf = BytesIO(); im.crop(b).save(buf, 'WEBP', quality=q, alpha_quality=92, method=4); r = dict(at=[r4((b[0] / px + C.BOX[0]) / U), r4((b[1] / px + C.BOX[1]) / U)], hold=[r4(v) for v in hold[a][f]]); return name, r, buf.getvalue(), on, min(b[0], im.width - b[2], b[1], im.height - b[3])
    k, near = 0, 99
    with open(f'{out}/frames.bin', 'wb') as fh, ThreadPoolExecutor(6) as ex:
        for name, r, data, on, edge in ex.map(one, ways):
            if r is None:
                continue
            r['file'] = [k, len(data)]; on and r.update(on=on, hold=F[on]['hold']); F[name] = r; k += len(data); fh.write(data); near = min(near, edge) if not on else near
    p = np.array([F[f'path_{i:02d}']['hold'] for i in range(TK.END + 1)]); deep = p[:, 1] + 0.1 * p[:, 3] + 0.65 * p[:, 6]; assert (np.diff(deep) > 0).all(), 'path goes back up at %s' % np.nonzero(np.diff(deep) <= 0)[0]; s = float(p[:, 3].min()); click = np.floor((deep[-1] - deep[0] + 2 * SLACK - 0.02) / 1.0 * 100) / 100; clicks = int(np.ceil((REACH - deep[-1]) / (click * s)))
    yaw = [L['yaws'][c] for c in L['ways']]; lv = L['pitches'][L['level']]; sets = dict(path=TK.END + TK.PUSH + 1, look=3, **{f'down{i}': TK.DOWN for i in range(3)}, open=TK.OPEN[0], shut=TK.SHUT[0], **{x + s_: n_ for s_ in 'LR' for x, n_ in (('walk', 2 * TK.STEP), ('go', TK.GO))}, **{f'to{s_}{a}': TK.TO for s_ in 'LR' for a in (0, TK.STEP)})
    M = dict(px=round(px * U, 3), box=[C.BOX[0] / U, -C.BOX[1] / U, C.BOX[2] / U, C.BOX[3] / U], clay='--clay' in sys.argv, bytes=k, end=TK.END, push=TK.PUSH, down=TK.DOWN, go=TK.GO, to=TK.TO, step=TK.STEP, open=TK.OPEN, shut=TK.SHUT, yaws=yaw, pitches=[lv], ways=yaw, level=lv, sets=sets, joins=joins, wand=dict(click=float(click), clicks=clicks), frames=F)
    # his looks
    o = f'{out}/look'; shutil.rmtree(o, ignore_errors=True); os.makedirs(o); W, H = Image.open(file('all', 0)).size; lim = lambda b: [max(round((b[0] - C.BOX[0]) * px), 0), max(round((b[1] - C.BOX[1]) * px), 0), min(round((b[2] - C.BOX[0]) * px), W), min(round((b[3] - C.BOX[1]) * px), H)]; at = lambda b: [b[0], b[1], b[2] - b[0], b[3] - b[1]]; m, e = lim(L['places']['ready']['move']), lim(eyes); cells = L['gx'] * L['gy']; pic = lambda i: Image.open(file('look', i)).convert('RGBA'); base = pic(cells // 2); base.save(f'{o}/ready.webp', quality=q, alpha_quality=92, method=4)

    def cell(i):
        b, under = (m, base) if i < cells else (e, pic(i % cells)); im = melt(pic(i).crop(b), under.crop(b), at(b), base.size, 8 if i < cells else 4); f = f'{o}/f_{i + 1:04d}.webp'; im.save(f, quality=q, alpha_quality=92, method=4); return os.path.getsize(f)
    with ThreadPoolExecutor(6) as ex:
        size = sum(ex.map(cell, range(cells * L['lids'])))
    N = np.load(f'{ANIM}/tool_look_flow.npz')['ready']; most = float(np.abs(N).max()); b = np.round(N / most * 127 + 128).astype(np.uint8); b = np.concatenate([b[..., :2], b[..., 2:]], 2).reshape(-1, N.shape[2] * 2, 2); Image.fromarray(np.dstack([b, np.full(b.shape[:2], 128, np.uint8)])).save(f'{o}/flow_ready.webp', lossless=True, method=6)
    M['look'] = dict(gx=L['gx'], gy=L['gy'], lids=L['lids'], yaws=[L['yaws'][0], L['yaws'][-1]], pitches=[L['pitches'][0], L['pitches'][-1]], places=dict(ready=dict(first=0, step=0, move=at(m), eyes=at(e), flow=round(most, 6)))); json.dump(M, open(f'{out}/manifest.json', 'w'), separators=(',', ':'))
    print('PACKED %d pictures, %.1f MB, %d px from the edge; looks %.1f MB; the glass goes %.2f..%.2f, %d clicks of %.2f' % (len(F), k / 1e6, near, size / 1e6, deep[0], deep[-1], clicks, click))


if __name__ == '__main__':
    main()
