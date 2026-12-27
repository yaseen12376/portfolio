"""About's layers, from drawn pictures to what the page loads (src/sections/about-layers.js).

  python pack_about.py [--him <dir of clay_about.py, or of the render cut the same way>] [--room] [--cam] [--q 84]      writes build/assets/character/about/

him    all of him, cut to where he moves; over: what of him is nearer than the letters, only as wide as they reach
room   back, lit, mid (about_room.py)
cam    the store's entrance (scripts/qa/about-camera.mjs): a short film that starts again without a jump, and who is where in it"""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pack_hero import melt

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4)); P = os.path.join(ROOT, 'build', '3d', 'character', 'P'); OUT = os.path.join(ROOT, 'build', 'assets', 'character', 'about')
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
REACH = 5.45      # em: how far right the letters go, the crooked word's end included


def him(src):
    info = json.load(open(os.path.join(src, 'about_box.json'))); q = int(arg('--q', 84)); px, box = info['px'], info['box']; cut = round((REACH - box[0]) * px); size = 0
    for k in ('him', 'over'):
        shutil.rmtree(os.path.join(OUT, k), ignore_errors=True); os.makedirs(os.path.join(OUT, k))

    def one(kx):
        k, x = kx; im = Image.open(os.path.join(src, k, x)).convert('RGBA'); im = im.crop((0, 0, cut, im.height)) if k == 'over' else im
        if k == 'over' and np.asarray(im)[..., 3].max() < 6:
            return 0, None
        p = os.path.join(OUT, k, x[:-4] + '.webp'); im.save(p, quality=q, alpha_quality=92, method=4); return os.path.getsize(p), (k, x[:-4])
    with ThreadPoolExecutor(8) as e:
        r = list(e.map(one, [(k, x) for k in ('him', 'over') for x in sorted(os.listdir(os.path.join(src, k))) if not x.startswith('about_look')]))
    size = sum(x[0] for x in r) / 1e6; got = [x[1] for x in r if x[1]]; w, h = (round((box[2 + i] - box[i]) * px) for i in (0, 1))
    turned = info['pieces'].pop('about_look', None)
    for n, v in info['pieces'].items():
        v['over'] = sorted(int(x[-4:]) - 1 for k, x in got if k == 'over' and x[:-5] == n); assert sum(1 for k, x in got if k == 'him' and x[:-5] == n) == v['count'], (n, 'pictures missing')
    json.dump(dict(size=[w, h], over=cut, px=px, box=box, pieces=info['pieces'], **({'look': looks(src, px, box, q)} if turned else {})), open(os.path.join(OUT, 'about.json'), 'w')); print('HIM', w, 'x', h, len(got), 'pictures', round(size, 1), 'MB')


def looks(src, px, box, q):
    """His head and eyes turned to every cell of a grid (acts/about_look.py): crops of the act's last picture, their edges softened into it."""
    A = os.path.join(P, 'anim'); look = json.load(open(os.path.join(A, 'about_look.json'))); v = look['places']['rest']; o = os.path.join(OUT, 'look'); shutil.rmtree(o, ignore_errors=True); os.makedirs(o); cells = look['gx'] * look['gy']; pic = lambda n, i: Image.open(os.path.join(src, 'him', '%s_%04d.png' % (n, i + 1))).convert('RGBA'); base = pic('about', v['frame']); lim = lambda b: [max(round((b[0] - box[0]) * px), 0), max(round((b[1] - box[1]) * px), 0), min(round((b[2] - box[0]) * px), base.width), min(round((b[3] - box[1]) * px), base.height)]; m, e = lim(v['move']), lim(v['eyes'])
    at = lambda b: [b[0], b[1], b[2] - b[0], b[3] - b[1]]; g = lambda x: (lambda a: a[..., :3] * a[..., 3:] / 255)(np.asarray(x, np.float32)); mid = pic('about_look', cells // 2); a, b = g(mid.crop(m)), g(base.crop(m)); off = abs(float((a - b)[b.max(-1) > 40].mean())); assert off < 1.5, f'looking straight ahead he is {off:.1f} levels off the picture he lies on'

    def one(i):
        b, under = (m, base) if i < cells else (e, pic('about_look', i % cells)); im = melt(pic('about_look', i).crop(b), under.crop(b), at(b), base.size, 8 if i < cells else 4); f = os.path.join(o, 'f_%04d.webp' % (i + 1)); im.save(f, quality=q, alpha_quality=92, method=4); return os.path.getsize(f)
    with ThreadPoolExecutor(8) as x:
        size = sum(x.map(one, range(cells * look['lids'])))
    F = np.load(os.path.join(A, 'about_look_flow.npz'))['rest']; most = float(np.abs(F).max()); b = np.round(F / most * 127 + 128).astype(np.uint8); b = np.concatenate([b[..., :2], b[..., 2:]], 2).reshape(-1, F.shape[2] * 2, 2); Image.fromarray(np.dstack([b, np.full(b.shape[:2], 128, np.uint8)])).save(os.path.join(o, 'flow_rest.webp'), lossless=True, method=6)
    look['places'] = dict(rest=dict(first=0, step=v['frame'], move=at(m), eyes=at(e), flow=round(most, 6))); print('LOOK', look, round(size / 1e6, 1), 'MB'); return look


def room():
    o = os.path.join(OUT, 'room'); os.makedirs(o, exist_ok=True)
    for k in ('back', 'lit', 'mid'):
        im = Image.open(os.path.join(P, 'about_room', k + '.png')); im.convert('RGBA' if k == 'mid' else 'RGB').save(os.path.join(o, k + '.webp'), quality=86, alpha_quality=90, method=6); print('ROOM', k, im.size, os.path.getsize(os.path.join(o, k + '.webp')) // 1024, 'KB')


def doorstep(events, fps, secs=1.5):
    """In and out again within a moment is someone who stands on the doorstep: neither counts."""
    out = []
    for f, who, way in events:
        k = next((e for e in reversed(out) if e[1] == who), None)
        if k and k[2] == -way and f - k[0] < secs * fps:
            out.remove(k)
        else:
            out.append([f, who, way])
    return out


def cam():
    src = os.path.join(P, 'about_cam'); d = json.load(open(os.path.join(src, 'cam.json'))); n, fps = len(d['people']), d['fps']; mix = 10      # its last pictures melt into its first
    f = os.path.join(OUT, 'cam.mp4'); g = f"[0:v]split[a][b];[a]trim=start_frame={mix}:end_frame={n - mix},setpts=PTS-STARTPTS[m];[b]split[c][e];[c]trim=start_frame={n - mix}:end_frame={n},setpts=PTS-STARTPTS[t];[e]trim=start_frame=0:end_frame={mix},setpts=PTS-STARTPTS[h];[t][h]xfade=transition=fade:duration={(mix - 1) / fps}:offset=0[x];[m][x]concat=n=2:v=1,eq=saturation=0.82:contrast=1.06:brightness=-0.03,format=yuv420p"
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(src, 'f_%04d.png'), '-filter_complex', g, '-r', str(fps), '-c:v', 'libx264', '-preset', 'veryslow', '-crf', '23', '-g', '15', '-movflags', '+faststart', '-an', f], check=True)
    # The same as a film with a see-through layer (it is solid all over). Chrome unpacks such a one itself: the other is given to the
    # graphics chip's decoder, which it shuts down 15 s after its last use, and built-in graphics show no picture for 0.1 s meanwhile.
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(src, 'f_%04d.png'), '-filter_complex', g.replace('format=yuv420p', 'format=yuva420p'), '-r', str(fps), '-c:v', 'libvpx-vp9', '-auto-alt-ref', '0', '-b:v', '0', '-crf', '33', '-g', '15', '-row-mt', '1', '-cpu-used', '1', '-an', f.replace('.mp4', '.webm')], check=True)
    who = d['people'][mix:n - mix] + [a if i < mix // 2 else b for i, (a, b) in enumerate(zip(d['people'][n - mix:], d['people'][:mix]))]; people = [[p[:7] for p in fr if p[7] > 900] for fr in who]; ev = [[(e[0] - mix) % n, *e[1:]] for e in doorstep(d['events'], fps) if mix <= e[0] < n - mix]
    json.dump(dict(fps=fps, count=len(people), w=d['w'], h=d['h'], people=people, events=ev), open(os.path.join(OUT, 'cam.json'), 'w'), separators=(',', ':'))
    Image.open(os.path.join(src, 'f_%04d.png' % (mix + 106))).convert('RGB').save(os.path.join(OUT, 'cam.webp'), quality=84); print('CAM', len(people), 'frames', os.path.getsize(f) // 1024, 'KB', 'through the door', ev, 'ids', sorted({p[0] for fr in people for p in fr}))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    '--room' in sys.argv and room(); '--cam' in sys.argv and cam(); '--him' in sys.argv and him(arg('--him', ''))
