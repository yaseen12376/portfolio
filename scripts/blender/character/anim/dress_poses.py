"""Clothes for single poses, several at once, and all of them together as one act of stills.   python dress_poses.py <id,id,...|all> [--jobs 4]   writes P/anim/poses.npz, poses_cloth.npz (frame i: poses.IDS[i])"""
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'acts')]
import poses as PP
from stage import D

A = os.path.join(D, 'P', 'anim')


def main():
    ids = [s['id'] for s in PP.POSES]; new = ids if sys.argv[1] == 'all' else [i for i in ids if any(i.startswith(x) for x in sys.argv[1].split(','))]; J = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 4; subprocess.run([sys.executable, os.path.join(HERE, 'acts', 'poses.py'), '--write', ','.join(new)], check=True, stdout=subprocess.DEVNULL); env = dict(os.environ, NUMBA_NUM_THREADS='4', OMP_NUM_THREADS='4', OPENBLAS_NUM_THREADS='4'); run, todo = [], list(new)
    while todo or run:
        while todo and len(run) < J:
            i = todo.pop(0); run.append((i, subprocess.Popen([sys.executable, os.path.join(HERE, 'cloth.py'), os.path.join(A, f'pose_{i}.npz')], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)))
        i, p = run.pop(0); t = p.communicate()[0]
        if p.returncode:
            print(i, 'FAILED', t[-800:])
    d = [dict(np.load(os.path.join(A, f'pose_{i}.npz'))) for i in ids]; c = [dict(np.load(os.path.join(A, f'pose_{i}_cloth.npz'))) for i in ids]; n = len(ids); al = {k: np.concatenate([x[k] for x in d]) for k in ('R', 'root', 'joints', 'fingersL', 'fingersR', 'face', 'gaze', 'slide', 'pocketL', 'pocketR', 'cam', 'cam_at')}; al.update({k: d[0][k] for k in ('fps', 'still', 'floor', 'cam_lens', 'size')}); np.savez(os.path.join(A, 'poses.npz'), **al); np.savez(os.path.join(A, 'poses_cloth.npz'), **{k: np.concatenate([x[k] for x in c]) for k in c[0]}); print('DRESSED', len(new), 'of', n)


if __name__ == '__main__':
    main()
