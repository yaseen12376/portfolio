"""What he shows on the 404 page after 'present' (anim/cloche_match.py), lit as the case study's moments are: build_cloche.py
with the frames of anim/cloche_match.json.

    blender ... --python scripts/blender/hero/build_cloche_match.py -- --stage anim --clip match|match_test ...

match: every frame, traced only where he is; match_test: a few of them whole, to judge the light by."""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_cloche as BC  # noqa: E402

M = json.load(open(os.path.join(HERE, 'anim', 'cloche_match.json'), encoding='utf-8'))
assert all(M[k] == BC.D[k] for k in ('floor', 'jk', 'jar')), 'not the same scene'
BC.D['views']['lost'] = M['views']['lost']
LOST = BC.View('lost')
TEST = ['match_000', 'match_036', 'match_058', 'match_100', 'match_177']
BC.clip('match', LOST, LOST.names, False)
BC.clip('match_test', LOST, TEST, True)

if __name__ == '__main__':
    A = BC.BH.args()
    BC.BH.MESH_CACHE['dir'] = A.get('cache')
    t = time.time()
    BC.BH.STAGES[A['stage']](A)
    print(f'DONE stage {A["stage"]} in {time.time() - t:.1f}s')
