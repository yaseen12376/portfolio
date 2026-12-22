"""Every frame of the case study's moments and waits in clay, see-through, to try them on the page before they are rendered:
one PNG a frame, at the size a 1440 px page shows them (scripts/pack_cameo_cloche.py <out dir> --clay packs them).

usage: python cloche_clay.py <out dir> [jobs] [every: only each so-many'th frame; the packer has the nearest stand in for the rest]
                (OPENBLAS_NUM_THREADS=1; from cloche_scene.json and cloche_more.json)"""
import os, sys, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def views():
    A, B = (json.load(open(os.path.join(HERE, f'cloche_{n}.json')))['views'] for n in ('scene', 'more'))
    return {n: (A[n], A[n]['frames'] + B[n]['frames']) for n in A}


def job(a):
    out, j, J, N = a; import solve_cloche as C; from cpu_view import Figure; from PIL import Image
    C.put = lambda c, R: C.STATE.update(c=np.array(c, float), R=np.array(R, float)); C.skin(); fig = Figure(); draw = fig.draw; k = 0
    for vn, (v, F) in views().items():
        s = v['page']; x0, y0 = v['at'][0] + v['box'][0] * s, v['at'][1] - v['box'][1] * s; w, h = round(v['box'][2] * s), round(v['box'][3] * s)
        for f in [f for f in F if int(f['name'][-4:-1] if f['name'][-1] == 'b' else f['name'][-3:]) % N == 0][j::J]:
            p = f'{out}/{f["name"]}.png'
            if os.path.exists(p):
                continue
            kept = []; fig.draw = lambda cam, st: kept[0] if kept else (kept.append(draw(cam, st)) or kept[0])      # (drawn once, laid over black and over white)
            cam = None if vn == 'jar' else C.next_camera(1, w, h, x0, y0); st = dict(f, glass=f.get('glass')); b, q = (C.picture(fig, st, np.full((h, w, 3), c), 1, x0, y0, cam=cam) for c in (0.0, 1.0))
            al = np.clip(1 - (q - b).mean(-1), 0, 1); c = np.where(al[..., None] > 1e-3, b / np.maximum(al, 1e-3)[..., None], 0); Image.fromarray((np.clip(np.dstack([c, al]), 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, compress_level=1); k += 1
    return k


if __name__ == '__main__':
    out, J = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4; N = int(sys.argv[3]) if len(sys.argv) > 3 else 1; os.makedirs(out, exist_ok=True)
    with ProcessPoolExecutor(J) as ex:
        print(sum(ex.map(job, [(out, j, J, N) for j in range(J)])), 'frames')
