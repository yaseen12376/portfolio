"""
The hero's clips as data for the live (three.js) hero: plain Python, no
Blender (clips.py and face.py are pure maths).

    python scripts/blender/hero/live_clips.py [out.json]

Writes public/hero/live/clips.json:
  rest   the hero clip's first and last frames ('top', 'end'): the poses the
         live figure stands in at the two scroll rests
  clips  'wave' (alive_wave) and 'startle' (alive_surprise): every frame at
         24 fps, which the page plays back with cubic interpolation at the
         display's rate

Per frame: pose (bone -> XYZ Euler degrees, Blender bone axes), face (the
morph weights, face.derived), blink, squint [L, R], gaze (degrees off the
viewer, right/up), look, hand_R ('fist' | 'open').
"""

from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import clips as CL  # noqa: E402
import face as FC  # noqa: E402


def frame(st):
    face = st.get('face', {})
    return {
        'pose': {b: [round(float(x), 4) for x in v] for b, v in st['pose'].items()},
        'face': {k: round(float(v), 4) for k, v in FC.derived(face).items() if abs(float(v)) > 1e-5},
        'blink': round(float(st.get('blink', 0.0)), 4),
        'squint': [round(float(face.get('squint_L', 0.0)), 4), round(float(face.get('squint_R', 0.0)), 4)],
        'gaze': [round(float(x), 4) for x in st.get('gaze', (0.0, 0.0))],
        'look': round(float(st.get('look', 0.0)), 4),
        'hand_R': st.get('hand_R', 'fist'),
    }


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', '..', 'public', 'hero', 'live', 'clips.json')
    hero = CL.CLIPS['hero']
    data = {
        'fps': hero['fps'],
        'rest': {'top': frame(hero['fn'](0)), 'end': frame(hero['fn'](hero['frames'] - 1))},
        'clips': {},
    }
    for live, name in (('wave', 'alive_wave'), ('startle', 'alive_surprise')):
        c = CL.CLIPS[name]
        data['clips'][live] = {'fps': c['fps'], 'frames': [frame(c['fn'](f)) for f in range(c['frames'])]}
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'w') as fh:
        json.dump(data, fh, separators=(',', ':'))
    print(f'wrote {out}: rest top/end, ' + ', '.join(f"{k} {len(v['frames'])} frames" for k, v in data['clips'].items()))


if __name__ == '__main__':
    main()
