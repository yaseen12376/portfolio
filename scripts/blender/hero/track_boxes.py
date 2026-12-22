"""The hero's detection box, from build_hero.py --trackpts.

Plain Python with numpy (and Pillow for --sheet), outside Blender:

  python -I scripts/blender/hero/track_boxes.py <dir with trackpts.npz> public/hero/track.json
         [--sheet build/review/detect/track_sheet.jpg --frames public/hero/desktop]

Writes, per source frame of the hero clip (src/sections/hero-track.js draws it):

  face    his face as a face detector boxes one: the front of the head from
          mid-forehead to the chin, cheek to cheek, ears left out (FACE, in
          the skin's rest space: -y forward, z up, the eyes at z -0.05 and
          the chin at -1.0), padded a little;
  person  all of him (meshes, hair, strands), at the 0.2/99.8 percentiles so
          a stray hair tip doesn't stretch it, padded a little;
  vis     how much of the face a detector would see: 1 facing the camera,
          about 0.25 side on, 0 from behind (the nose tip against the back
          of the head, in depth);
  mode    'f' while the face is what to report (a close-up: his feet are out
          of the frame); 'l' when he has turned his back on a close camera
          (no face to see, too little of him for a person): the track is
          lost but keeps its ID, as a tracker's does (ByteTrack keeps lost
          tracks), and the box holds his head; 'p' once all of him is in the
          frame. A change has to hold for HOLD frames, so it can't flicker;
  eyes    the eyes' midpoint (the live face shifts the face box by its own);
  clips   for the end's overlay clips (the wave, the startle), the person and
          face boxes of each drawing shipped (needs trackpts_<clip>.npz from
          a --trackpts run of those clips, and the overlay manifest).

u, v are fractions of the frame from its top-left, clamped to it.
"""
import json
import os
import sys

import numpy as np

FACE = dict(top=0.5, chin=-1.02, half_w=0.70, front=0.05)  # rest space of the skin
PAD = dict(face=(0.06, 0.03), person=(0.04, 0.015))  # of the box's width, height
PERSON_IN = 1.0  # his figure's bottom (v) must be in the frame for 'p'
FACE_SMALL = 0.3  # and the face under this much of the frame's height
HOLD = 4  # frames a change of mode must hold
CLIPS = {'end_wave': 'alive_wave', 'end_surprise': 'alive_surprise'}  # overlay set -> its Blender clip
LOST_VIS = 0.12  # below this the face is gone (he has turned away)


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def measure(path):
    """The boxes of every frame in one trackpts file, unclamped."""
    d = np.load(path)
    R, S = d['skin_rest'], d['skin']  # (N, 3), (F, N, 3): u, v, depth
    face = (R[:, 2] < FACE['top']) & (R[:, 2] > FACE['chin']) & (np.abs(R[:, 0]) < FACE['half_w']) & (R[:, 1] < FACE['front'])
    # The nose tip (most forward) and the back of the head (most rearward),
    # near the midline at the eyes' height.
    band = (np.abs(R[:, 0]) < 0.08) & (R[:, 2] > -0.6) & (R[:, 2] < 0.2)
    nose = np.where(band)[0][np.argmin(R[band, 1])]
    back = np.where(band)[0][np.argmax(R[band, 1])]
    span = R[back, 1] - R[nose, 1]
    out = dict(face=[], person=[], vis=[], eyes=[])
    for f in range(S.shape[0]):
        P = S[f, face]
        P = P[P[:, 2] > 0]
        u0, v0 = P[:, 0].min(), P[:, 1].min()
        u1, v1 = P[:, 0].max(), P[:, 1].max()
        pw, ph = PAD['face']
        out['face'].append([u0 - pw * (u1 - u0), v0 - ph * (v1 - v0), u1 + pw * (u1 - u0), v1 + ph * (v1 - v0)])
        q0, r0, q1, r1 = d['person_pct'][f]
        pw, ph = PAD['person']
        out['person'].append([q0 - pw * (q1 - q0), r0 - ph * (r1 - r0), q1 + pw * (q1 - q0), r1 + ph * (r1 - r0)])
        facing = (S[f, back, 2] - S[f, nose, 2]) / span  # 1 facing the camera, -1 away
        out['vis'].append(float(np.clip((facing + 0.2) / 0.8, 0, 1)))
        out['eyes'].append([float(d['eyes'][f, 0]), float(d['eyes'][f, 1])])
    return out


def clamp(b):
    return [round(float(min(1, max(0, x))), 4) for x in b]


def boxes(src, manifest=None):
    out = measure(os.path.join(src, 'trackpts.npz'))
    F = len(out['face'])

    # Mode, from the unclamped boxes; held for HOLD frames before it changes.
    raw = []
    for f in range(F):
        fb, pb = out['face'][f], out['person'][f]
        whole = pb[3] <= PERSON_IN and pb[1] >= 0
        small = fb[3] - fb[1] < FACE_SMALL
        raw.append('p' if whole and (small or out['vis'][f] < LOST_VIS) else 'l' if out['vis'][f] < LOST_VIS else 'f')
    mode, cur, run = [], raw[0], 0
    for m in raw:
        run = run + 1 if m != cur else 0
        if run >= HOLD:
            cur, run = m, 0
        mode.append(cur)

    T = dict(
        v=1,
        about='The hero\'s detection box per source frame (src/sections/hero-track.js); '
              'made by scripts/blender/hero/track_boxes.py from build_hero.py --trackpts.',
        frames=F,
        mode=''.join(mode),
        face=[clamp(b) for b in out['face']],
        person=[clamp(b) for b in out['person']],
        vis=[round(v, 3) for v in out['vis']],
        eyes=[[round(x, 4) for x in e] for e in out['eyes']],
    )
    # The end's clips (hero-alive.js plays them over the last frame): a box
    # per drawing shipped. The encoder ships cell 1 + k * step as drawing k
    # (cell 0 is the frame itself; scripts/encode-alive.mjs onSteps).
    if manifest:
        M = json.load(open(manifest))['sets']
        clips = {}
        for set_name, clip in CLIPS.items():
            path = os.path.join(src, f'trackpts_{clip}.npz')
            if set_name not in M or not os.path.exists(path):
                continue
            c = measure(path)
            step = round(24 / M[set_name]['fps'])
            cells = [min(1 + k * step, len(c['person']) - 1) for k in range(M[set_name]['count'])]
            clips[set_name] = dict(person=[clamp(c['person'][j]) for j in cells], face=[clamp(c['face'][j]) for j in cells])
        T['clips'] = clips
    return T


def sheet(T, frames_dir, path, picks):
    from PIL import Image, ImageDraw
    tiles = []
    for f in picks:
        im = Image.open(os.path.join(frames_dir, f'f_{f - 1:04d}.webp')).convert('RGB').resize((640, 360))
        d = ImageDraw.Draw(im)
        i = f - 1
        for key, col in (('person', (120, 255, 160)), ('face', (205, 192, 255))):
            u0, v0, u1, v1 = T[key][i]
            w = 3 if (key == 'face') == (T['mode'][i] != 'p') else 1
            d.rectangle((u0 * 640, v0 * 360, u1 * 640, v1 * 360), outline=col, width=w)
        ex, ey = T['eyes'][i]
        d.ellipse((ex * 640 - 3, ey * 360 - 3, ex * 640 + 3, ey * 360 + 3), fill=(255, 200, 0))
        d.rectangle((0, 0, 210, 18), fill=(0, 0, 0))
        d.text((4, 3), f"f{f} mode {T['mode'][i]} vis {T['vis'][i]:.2f}", fill=(255, 255, 255))
        tiles.append(im)
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new('RGB', (640 * cols, 360 * rows))
    for k, t in enumerate(tiles):
        out.paste(t, ((k % cols) * 640, (k // cols) * 360))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path, quality=86)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    T = boxes(src, arg('--manifest', 'public/hero/alive/manifest.json'))
    with open(dst, 'w') as fh:
        json.dump(T, fh, separators=(',', ':'))
    m = T['mode']
    changes = [i + 1 for i in range(1, len(m)) if m[i] != m[i - 1]]
    print(f'{dst}: {T["frames"]} frames, {os.path.getsize(dst)} bytes, mode changes at {changes}')
    if arg('--sheet'):
        picks = [int(x) for x in (arg('--picks') or '1,15,30,40,50,60,70,80,90,110,140,180').split(',')]
        sheet(T, arg('--frames', 'public/hero/desktop'), arg('--sheet'), picks)
        print('sheet', arg('--sheet'))
