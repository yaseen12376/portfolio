"""Tile shots.py's cells: python tile.py <out.png>"""
import glob
import os
import shutil
import sys

from PIL import Image

out = sys.argv[1]
fs = sorted(glob.glob(out + '.cells/*.png'))
rc = [tuple(int(x) for x in os.path.basename(f)[:-4].split('_')) for f in fs]
ims = [Image.open(f).convert('RGB') for f in fs]
s = ims[0].width
W, H = (1 + max(c for _, c in rc)) * s, (1 + max(r for r, _ in rc)) * s
sheet = Image.new('RGB', (W, H))
for (r, c), im in zip(rc, ims):
    sheet.paste(im, (c * s, r * s))
sheet.save(out)
shutil.rmtree(out + '.cells')
