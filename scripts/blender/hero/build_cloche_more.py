"""His waits and blinks in the case study (anim/cloche_waits.py), lit as the moments are: build_cloche.py with the
frames of anim/cloche_more.json.

    blender ... --python scripts/blender/hero/build_cloche_more.py -- --stage anim --clip cloche_more|arrow_more ...

A blink is his eyes shut, on a frame of the moments or the waits: only that patch is traced, with the glass where it is."""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_cloche as BC  # noqa: E402

M = json.load(open(os.path.join(HERE, 'anim', 'cloche_more.json'), encoding='utf-8'))
assert all(M[k] == BC.D[k] for k in ('floor', 'jk', 'jar')), 'not the same scene'
BC.D['views'] = M['views']
JAR, ARROW = BC.View('jar'), BC.View('arrow')
BC.clip('cloche_more', JAR, JAR.names, False)
BC.clip('arrow_more', ARROW, ARROW.names, False)

if __name__ == '__main__':
    A = BC.BH.args()
    BC.BH.MESH_CACHE['dir'] = A.get('cache')
    t = time.time()
    BC.BH.STAGES[A['stage']](A)
    print(f'DONE stage {A["stage"]} in {time.time() - t:.1f}s')
