"""Contact: where he, the sheet and the page's glass card are to one another, for the clay, the finished pictures and the page alike.

The page is laid out in em (100 px at 1440 x 900) from the foot of the card's left edge: x to the right of it, y down from the floor he stands on.
view.json (page_contact.py --box) is the camera on that: loc, at, f (px of the page), axis (its middle on the page), box (left, top, right, bottom:
all he and the sheet ever reach, a little more)."""
import json
import os

import numpy as np

W, H, EM = 1440, 900, 100
HIM = (806, 974, 228, 838)          # where he leans on the page: left, right, top, the floor under his toes
CARD = (978, 352, 1330, 838)        # the glass card
DOWN = 62                           # px: how much floor there is under his toes
NAMES = 'leans', 'act'
FILE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5, 'build', '3d', 'character', 'P', 'contact_clay', 'view.json'))
em = lambda x, y: [round((x - CARD[0]) / EM, 5), round((y - CARD[3]) / EM, 5)]


def load():
    return json.load(open(FILE))


def scene(px):
    """What Blender's camera needs for the box, px pictures' pixels to one of the page's (as acts/case_set.py says it)."""
    v = load(); x0, y0, x1, y1 = v['box']; size = np.array([round((x1 - x0) * px), round((y1 - y0) * px)]); return dict(size=size, lens=np.array(v['f'] * px / size[1] * 24), axis=np.array([(v['axis'][0] - x0) / (x1 - x0), (v['axis'][1] - y0) / (y1 - y0)]), px=np.array(float(px)))
