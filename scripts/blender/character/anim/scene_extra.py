"""What the room needs to know, frame by frame, put with the dressed act (after wear.py): python scene_extra.py <act.npz>

In About: the camera of the finished pictures, and how far the sheets beside him are on (they light him).
(For Work's other two models: WORK=constructsafe or finmind before it, as in acts/work_set.py; the hat or the slip he holds comes along.)
In a case study, Contact, Experience, Work or Toolkit: python scene_extra.py <act.npz> [pixels to one of the page's, 1.75]: the camera, cut to that view's box, and where the glass is."""
import os
import sys

import numpy as np


def screens(tilt, fps):
    """How far the system beside him runs, 0..1, as the page has it: the sheets follow the word on springs (src/sections/about-layers.js), and light up once all are still."""
    w, z = np.array([5.2, 6.4, 7.2, 6.0, 5.6]), np.array([0.62, 0.55, 0.5, 0.58, 0.6]); s = tilt / 5.5; x, v = np.full(5, s[0]), np.zeros(5); on, lit, out = s[0] == 0, float(s[0] == 0), []; h = 1 / fps / 8
    for a in s:
        for _ in range(8):
            v += (-w * w * (x - a) - 2 * z * w * v) * h; x += v * h
        on = True if a == 0 and (np.abs(x) + np.abs(v) * 0.12).max() < 0.035 else False if a > 0.12 else on; lit = np.clip(lit + (1 if on else -1) / (0.8 * fps), 0, 1); out.append(lit * lit * (3 - 2 * lit))
    k = np.clip((np.arange(len(s)) - len(s) + 1) / (0.8 * fps) + 1, 0, 1) if s[-1] == 0 else 0      # (every clip ends in the picture he rests in, with all of it on)
    return np.maximum(out, k * k * (3 - 2 * k))


if __name__ == '__main__':
    a = sys.argv[1]; p = a[:-4] + '_wear/scene.npz'; s, d = dict(np.load(p)), np.load(a); s.update({k: d[k] for k in ('lights', 'blur', 'watch', 'head', 'az') if k in d.files}); n = os.path.basename(a)[:-4]
    if n.startswith('about'):
        from acts import about_set as G
        s.update(G.view()); s['screen'] = np.zeros(len(d['cam'])) if n == 'about_think' else screens(d['tilt'], float(d['fps'])) if 'tilt' in d.files else np.ones(len(d['cam'])); print('SCREENS %s: on in %d of %d frames, first %.2f, last %.2f' % (n, (s['screen'] > 0.5).sum(), len(s['screen']), s['screen'][0], s['screen'][-1]), 'size', s['size'], 'lens %.2f' % s['lens'])
    if n.startswith('case_'):
        import json
        from acts import case_set as C
        v = C.VIEW[n[5:]]; box = json.load(open(os.path.join(os.path.dirname(a), '..', 'case_clay', 'case_box.json')))['box'][v]; s.update(C.view(box, float(d['cam_lens']), float(sys.argv[2]) if len(sys.argv) > 2 else 1.75)); s['view'] = v
        if v != 'arrow':      # where the glass is: its turn, and the middle of its rim
            g = C.Glass(d['glass_c'], d['glass_lean'], 0 * d['glass_c'][:, 0], float(d['floor'])) if 'glass_c' in d.files else None; F = len(d['cam']); s['glass_M'], s['glass_at'] = (g.M, g.c) if g else (np.repeat(np.eye(3)[None], F, 0), np.repeat((np.array(C.ON) + [0, 0, float(d['floor'])])[None], F, 0))
        print('CASE', n, v, 'size', s['size'], 'lens %.2f' % s['lens'], 'axis', np.round(s['axis'], 3))
    if n.startswith('contact_'):
        from acts import contact_set as K
        s.update(K.scene(float(sys.argv[2]) if len(sys.argv) > 2 else 1.75)); s['view'] = 'contact'; v = K.load(); F = len(d['cam']); assert np.abs(d['cam'] - np.array(v['loc'])).max() < 1e-6; s['cam'], s['cam_at'] = np.repeat(np.array([v['loc']]), F, 0), np.repeat(np.array([v['at']]), F, 0); print('CONTACT', n, 'size', s['size'], 'lens %.2f' % s['lens'], 'axis', np.round(s['axis'], 3))
    if n.startswith('exp_'):
        BOX, LINE, SEAT = (1070, -20, 1440, 570), 375, 1275      # (clay_exp.py's; the line he sits on and where, page px)
        px = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0; W, H = round((BOX[2] - BOX[0]) * px), round((BOX[3] - BOX[1]) * px); k = float(d['cam_lens']) / 24 * 900; c, at = d['cam'][0].astype(float), d['cam_at'][0].astype(float); F = len(d['cam']); assert np.abs(d['cam'] - d['cam'][0]).max() < 1e-6
        z = (at - c) / np.linalg.norm(at - c); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(x, z); ray = z + x * (SEAT - 720) / k + y * (450 - LINE) / k; hip = d['joints'][0, 0].astype(float); line = c + ray * ((hip - c) @ z)      # the line, where he sits: as far from the camera as his hips
        s.update(size=np.array([W, H]), lens=np.array(k * px / H * 24), axis=np.array([(720 - BOX[0]) / (BOX[2] - BOX[0]), (450 - BOX[1]) / (BOX[3] - BOX[1])]), px=np.array(px), cam=np.repeat(c[None], F, 0), cam_at=np.repeat(at[None], F, 0), mug=d['mug'], fog=d['fog'], line_at=line, line_along=x, view='line'); print('LINE', n, 'size', s['size'], 'lens %.2f' % s['lens'], 'axis', np.round(s['axis'], 3), 'the line', np.round(line, 3), 'his hips', np.round(hip, 3))
    if n.split('_')[0] in ('store', 'site', 'mind'):
        import held
        from acts import work_set as G
        assert n.startswith(G.CLIP + '_'), f'{n}: WORK is {G.SITE}'; s.update({k: d[k] for k in d.files if k.split('_')[0] in held.THINGS})
        if 'slip' in s:
            held.paper(os.path.join(a[:-4] + '_wear', 'slip.png'))
        px = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0; from clay_work import BOX; W, H = round((BOX[2] - BOX[0]) * px), round((BOX[3] - BOX[1]) * px); F = len(d['cam']); g = G.Set(float(d['floor']) if 'floor' in d.files else float(s['floor'])); c, at = G.camera(F, g.floor); assert np.abs(d['cam'] - c).max() < 1e-5
        s.update(size=np.array([W, H]), lens=np.array(g.f * px / H * 24), axis=np.array([(G.AT[0] - BOX[0]) / (BOX[2] - BOX[0]), (G.SKY - BOX[1]) / (BOX[3] - BOX[1])]), px=np.array(px), cam=c, cam_at=at, view='store'); print('STORE', n, 'size', s['size'], 'lens %.2f' % s['lens'], 'axis', np.round(s['axis'], 3))
    if n.startswith('shelf_'):
        from acts import shelf_set as G
        px = float(sys.argv[2]) if len(sys.argv) > 2 else 1.7888; X0, Y0, BW, BH = (-255, -480, 485, 556); W, H = round(BW * px), round(BH * px); F = len(d['cam']); c, at = G.camera(F, float(d['floor'])); go = d['cam_at'][:, 0] - at[:, 0]; assert np.abs(d['cam'] - c - np.stack([go, 0 * go, 0 * go], 1)).max() < 1e-4      # (clay_shelf.py's box round his place; the camera goes along with him)
        s.update(size=np.array([W, H]), lens=np.array(float(d['cam_lens']) * 900 * px / H), axis=np.array([(G.W / 2 - G.AT[0] - X0) / BW, (G.H / 2 - G.AT[1] - Y0) / BH]), px=np.array(px), go=go, view='shelf'); print('SHELF', n, 'size', s['size'], 'lens %.2f' % s['lens'], 'axis', np.round(s['axis'], 3), 'goes %.2f' % (go.max() - go.min()))
    if n.startswith('tool_'):
        from acts import toolkit_set as G
        px = float(sys.argv[2]) if len(sys.argv) > 2 else 1.8; X0, Y0, BW, BH = (-190, -352, 370, 470); W, H = round(BW * px), round(BH * px); F = len(d['cam']); c, at = G.camera(F, float(d['floor'])); assert np.abs(d['cam'] - c).max() < 1e-5      # (clay_toolkit.py's box round his place on the line)
        s.update(size=np.array([W, H]), lens=np.array(G.LENS * G.H * px / H), axis=np.array([-X0 / BW, -Y0 / BH]), px=np.array(px), handle=d['handle'], view='bench'); print('TOOLKIT', n, 'size', s['size'], 'lens %.2f' % s['lens'], 'axis', np.round(s['axis'], 3))
    np.savez(p, **s); print('SCENE', len(s['cam']), 'frames,', 'the watching camera in', int(np.sum(s['watch'])) if 'watch' in s else 0)
