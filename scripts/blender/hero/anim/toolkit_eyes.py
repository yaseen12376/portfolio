"""Which of the Toolkit's frames have their eyes traced again (build_toolkit.py
`toolkit_eyes`: without the big lamps mirrored over his pupils), and where in
the picture: every frame with his eyes open, so that they keep one colour
whatever he does. Read by build_toolkit.py and scripts/pack_cameo_toolkit.py.

toolkit_eyes.json has the place for the frames no blink was traced for
(walking, turning, reaching): the whites of his eyes in the first trace, and
room round them."""
import json
import os

SEEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'toolkit_eyes.json')


def eyes(D):
    """D: toolkit_scene.json -> [(frame, [x, y, w, h])], in the order they are traced."""
    by = {f['name']: f for f in D['frames']}
    out = []
    for n in by:                                        # looking round, and the way down to the lists
        if n.endswith('b') or not n.startswith(('look', 'down')):
            continue
        if n + 'b' in by:                               # the part a blink changes
            out.append((n, by[n + 'b']['box']))
            continue
        ends = [by[e + 'b']['box'] for e in D['meta']['joins'][n.split('_')[0]]]
        x0, y0 = min(b[0] for b in ends) - 24, min(b[1] for b in ends) - 24
        x1, y1 = max(b[0] + b[2] for b in ends) + 24, max(b[1] + b[3] for b in ends) + 24
        out.append((n, [x0, y0, x1 - x0, y1 - y0]))
    out += [(n, by[n + 'b']['box']) for n in by if n.startswith('path') and not n.endswith('b')]
    return out + list(json.load(open(SEEN)).items())
