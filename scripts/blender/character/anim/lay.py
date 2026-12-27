"""The finished key poses laid on the real page: one sheet per section.   python lay.py <renders> <page views> <props> <out dir>"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'acts')]
import poses as PP

HIM, PAGE, PROP, OUT = sys.argv[1:5]; ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..')); W, H = 1440, 900
SHEETS = {
    '1_hero': ((0, 0, 1440, 900), [('hero_a', 'Deep in thought'), ('hero_b', 'Turns after the camera, with a real step'), ('hero_c', 'Three lights on: at ease, smiling at you')]),
    '2_work_store': ((800, 20, 1440, 690), [('work_a', 'Follows his shoppers, one hand on the roof'), ('work_b', 'NEW: tests his own counter with a fingertip'), ('work_c', 'NEW: over his glasses: "one"')]),
    '3_work_jars': ((330, 150, 330, 540), [('shelf_a', 'A long, easy walk'), ('shelf_b', 'AthleteVision: counts along, arms folded'), ('shelf_e', 'NEW, Attendance: stands square, lets the door camera see him'), ('shelf_c', 'NEW, ObserveX: over his glasses at the camera that watches him'), ('shelf_d', 'NEW, ADRAF: studies the face, not convinced')]),
    '4_case_study': ((660, 60, 1310, 740), [('case_a', 'Glasses up, then he looks properly'), ('case_b', 'Turns to you: this is it'), ('case_c', 'Lifts the glass by its ball, with weight'), ('case_d', 'NEW: steps aside and leaves you the way')]),
    '5_404': ((735, 60, 1440, 740), [('lost_a', 'Looks in'), ('lost_b', 'Looks in from the other side: nothing there either'), ('lost_c', 'Looks at you: empty')]),
    '6_about': ((110, 130, 740, 560), [('about_a', 'One hand under, one on top'), ('about_b', 'NEW: steps back, one eye shut, checks the level'), ('about_c', 'NEW: one last degree, with a fingertip')]),
    '7_toolkit': ((800, 60, 1440, 700), [('tool_a', 'Reads along with the glass, one hand on the line'), ('tool_b', 'Has it')]),
    '8_experience': ((820, 0, 1440, 620), [('exp_a', 'Sits on the line, reading along'), ('exp_b', 'Raises the mug to you')]),
    '9_contact': ((410, 230, 1200, 900), [('contact_a', 'Leans on the card, ankles crossed'), ('contact_b', 'Down on one knee, both feet on the floor'), ('contact_c', 'Reads a line, approves'), ('contact_d', 'NEW: deals it to you like a card')]),
}
SHIFT = {}      # px to the right, off the text
font = lambda n, b=False: ImageFont.truetype('C:/Windows/Fonts/' + ('segoeuib.ttf' if b else 'segoeui.ttf'), n)
f_ = lambda im: np.asarray(im.convert('RGB'), float) / 255
over = lambda bg, c, a: bg * (1 - a) + c * a


def mask(poly, soft=0.8):
    m = Image.new('L', (W * 2, H * 2)); ImageDraw.Draw(m).polygon([(x * 2, y * 2) for x, y in poly], fill=255); return np.asarray(m.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(soft)), float)[..., None] / 255


def shadow(bg, s, spots, dark=0.62):
    """Where he stands, the floor is darker."""
    m = Image.new('L', (W, H)); d = ImageDraw.Draw(m); k = s['k']
    for x, y, r in spots:
        d.ellipse((x - r * k, y - r * 0.17 * k, x + r * k, y + r * 0.17 * k), fill=255)
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(0.018 * k)), float)[..., None] / 255; return bg * (1 - dark * a)


def clean(p):
    """The stage without the old figure's shadow."""
    import cv2
    a = (np.clip(p, 0, 1) * 255).astype(np.uint8); m = np.zeros(a.shape[:2], np.uint8); y0, y1, x0, x1 = 770, 895, 560, 960; g = cv2.GaussianBlur(a[y0:y1, x0:x1].max(2), (0, 0), 3); m[y0:y1, x0:x1] = (g < 21) * 255; m = cv2.dilate(m, np.ones((25, 25), np.uint8)); m[895:] = 0; return cv2.inpaint(a, m, 9, cv2.INPAINT_TELEA).astype(float) / 255


def lifted(pg, by):
    """The jar's glass, with the watch that hangs in it, raised off its base."""
    yy, xx = np.mgrid[0:H, 0:W]; bg = np.array([9, 9, 11]) / 255; top = (yy > 376) & (yy < 512) & (np.abs(xx - 1152) < 97); wall = (yy >= 512) & (yy < 566) & (np.abs(np.abs(xx - 1152) - 86) < 9); g = np.where((top | (wall & (yy < 545)))[..., None], np.maximum(pg - bg, 0), 0); low = (yy >= 545) & (yy < 592) & (np.abs(np.abs(xx - 1152) - 86) < 9); g = np.where(low[..., None], np.maximum(pg[538:545].mean(0) - bg, 0)[None], g)      # (its foot, where the page's number stands before it, from the wall just above)
    im = Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).rotate(by[2], Image.BICUBIC, center=(1151, 392), translate=(by[0], by[1])); return np.clip(np.where((top | wall)[..., None], bg, pg) + np.asarray(im, float) / 255, 0, 1)


def picture(s):
    n, v = s['id'], s['on_page']; hero = v[0] == 'h' and v[1:].isdigit(); him = Image.open(os.path.join(HIM, n + '.png')).convert('RGBA'); him = np.asarray(him if him.size == (W, H) else him.resize((W, H), Image.LANCZOS), float) / 255; him = np.roll(him, SHIFT.get(n, 0), 1); c, a = him[..., :3], him[..., 3:]
    if hero:
        plate = f_(Image.open(os.path.join(ROOT, 'public', 'hero', 'live', 'plate_end.png' if v == 'h3' else 'plate_top.png')).resize((W, H), Image.LANCZOS)); plate = clean(plate) if v == 'h3' else plate; plate = shadow(plate, s, [(s['at'][0], s['at'][1] - 4, 0.16)], 0.5); w = np.asarray(Image.open(os.path.join(PAGE, v + '_words.png')).convert('RGBA').resize((W, H)), float) / 255; return over(over(plate, c, a), w[..., :3], w[..., 3:])
    pg = f_(Image.open(os.path.join(PAGE, v + '_bare.png')).resize((W, H)))
    if v == 'contact':
        pg = shadow(pg, s, [(s['at'][0], s['at'][1] - 3, 0.15)], 0.75)
    fp = os.path.join(PROP, f'front_{n}.png'); front = np.asarray(Image.open(fp).convert('L'), float)[..., None] / 255 if os.path.exists(fp) else None
    if v == 'work':
        back = a * (1 - mask(PP.STORE)); return over(over(pg, c, back), c, a * front)
    if v == 'toolkit':
        yy, xx = np.mgrid[0:H, 0:W]; up = np.clip(435.0 - yy, 0, 1)[..., None]; return over(pg, c, a * np.maximum(up, front))
    if v.startswith('row'):      # behind the jars: what shines in the glass lies over him
        lum = pg.max(2, keepdims=True); g = np.clip((lum - 0.06) * 3.2, 0, 1) * (np.mgrid[0:H, 0:W][0] > 250)[..., None]; return over(pg, c, a * (1 - g))
    if n == 'case_c':
        pg = lifted(pg, s.get('lift', (-10, -46, 5)))
    return over(pg, c, a)


def main():
    os.makedirs(OUT, exist_ok=True); by = {s['id']: s for s in PP.POSES}; tall = 640
    for name, (box, lst) in SHEETS.items():
        ps = []
        for id, cap in lst:
            if not os.path.exists(os.path.join(HIM, id + '.png')):
                print('missing', id); continue
            s = by[id]; im = Image.fromarray((np.clip(picture(s), 0, 1) * 255 + 0.5).astype(np.uint8)); im.save(os.path.join(OUT, 'page_' + id + '.png')); b = box
            if name == '3_work_jars':
                x = min(max(s['at'][0], box[0]), W - box[0]); b = (x - box[0], box[1], x + box[0], box[1] + box[3])
            if id == 'case_d':
                b = (790, 60, 1440, 740)
            c = im.crop(tuple(int(q) for q in b)); ps.append((c.resize((round(c.width * tall / c.height), tall), Image.LANCZOS), cap))
        if not ps:
            continue
        cols = 3 if len(ps) in (3, 5, 6) else 2; rows = [ps[i:i + cols] for i in range(0, len(ps), cols)]; g = 14; wide = max(sum(p.width for p, _ in r) + g * (len(r) + 1) for r in rows); o = Image.new('RGB', (wide, len(rows) * (tall + 66) + g), (22, 22, 26)); d = ImageDraw.Draw(o); y = g
        for r in rows:
            x = g
            for p, cap in r:
                o.paste(p, (x, y)); new = cap.startswith('NEW'); t = cap.split(' ', 1)[1] if new else cap; t = t[0].upper() + t[1:]; q = x + 4
                if new:
                    w = d.textlength('NEW', font(19, True)); d.rounded_rectangle((q, y + tall + 14, q + w + 18, y + tall + 42), 8, fill=(167, 139, 250)); d.text((q + 9, y + tall + 14), 'NEW', font=font(19, True), fill=(20, 16, 34)); q += w + 30
                d.text((q, y + tall + 11), t, font=font(23), fill=(232, 232, 236)); x += p.width + g
            y += tall + 66
        o.save(os.path.join(OUT, name + '.png')); print(name, o.size)


if __name__ == '__main__':
    main()
