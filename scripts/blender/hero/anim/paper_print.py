"""The résumé printed on the act's sheet: both pages of public/resume.pdf as
one texture for build_hero's clip_paper (the simulated sheet's UVs).

    python paper_print.py          writes anim/paper_print.jpg

The camera sees the sheet's top face while it lies on the floor, and its
bottom face from the lift on (he reads it, then holds it up to you), so it is
printed on both sides, as a long-edge duplex: page 1 on the bottom (the face
he shows you), page 2 on the top. Both pages' tops are at the short edge he
pinches (the sim's +u end), so the page hangs upright from his fingers.

The atlas is two panels side by side, each the sheet's own proportions
(clips.py paper=(0.71, 0.55): a letter sheet): left the top face, right the
bottom face. The A4 page is fitted to the panel's height, centred, with the
paper's white either side; white is the paper's off-white, the ink a little
lifted from black, as printed ink reads.
"""
import os
import fitz  # PyMuPDF
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'public', 'resume.pdf'))
OUT = os.path.join(HERE, 'paper_print.jpg')
L, S = 0.71, 0.55            # the sheet: long side (page height), short side
PH = 1400                    # panel height in px
PW = round(PH * S / L)
PAPER = np.array((246, 244, 241), float)   # the sheet's base colour (0.92, 0.91, 0.88 linear), sRGB
INK = 0.07                   # black ink's share of the paper's light


def panel(page):
    z = PH / page.rect.height
    pix = page.get_pixmap(matrix=fitz.Matrix(z, z), alpha=False)
    im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    p = Image.new('RGB', (PW, PH), (255, 255, 255))
    p.paste(im, ((PW - im.width) // 2, 0))
    a = np.asarray(p, float) / 255.0
    out = PAPER * (INK + (1 - INK) * a)
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8))


def main():
    doc = fitz.open(PDF)
    front = panel(doc[0])
    back = panel(doc[1]) if doc.page_count > 1 else front
    atlas = Image.new('RGB', (2 * PW, PH))
    atlas.paste(back, (0, 0))     # the top face: page 2
    atlas.paste(front, (PW, 0))   # the bottom face: page 1
    atlas.save(OUT, quality=92, subsampling=0)
    print(f'wrote {OUT}: {atlas.size}, {os.path.getsize(OUT) / 1e3:.0f} KB from {doc.page_count} pages')


if __name__ == '__main__':
    main()
