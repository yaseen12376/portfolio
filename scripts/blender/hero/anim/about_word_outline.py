"""The outline of "system," (about_word.png: 200 px to the em, its pen at
(100, 300)) as polygons in em, for the letters that stand in for it in the
render (build_hero.py `word_prop`): they shade him, and take his shadow.

usage: python about_word_outline.py   -> about_word_outline.json"""
import os, json
import numpy as np
import cv2
HERE = os.path.dirname(os.path.abspath(__file__))
im = cv2.imread(os.path.join(HERE, 'about_word.png'), cv2.IMREAD_GRAYSCALE).astype(np.float32)
K = 4                                                     # traced four times as large: edges to a quarter pixel
big = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
cs, _ = cv2.findContours((big >= 128).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
out = []
for c in cs:
    if cv2.contourArea(c) < 200:
        continue
    p = cv2.approxPolyDP(c, 0.8, True)[:, 0].astype(float)
    p = (p + 0.5) / K - 0.5
    out.append([[round((x - 100) / 200, 5), round((300 - y) / 200, 5)] for x, y in p])
json.dump(out, open(os.path.join(HERE, 'about_word_outline.json'), 'w'))
a = np.concatenate([np.array(p) for p in out])
print(len(out), 'outlines,', len(a), 'points, u', a[:, 0].min(), a[:, 0].max(), 'v', a[:, 1].min(), a[:, 1].max())
