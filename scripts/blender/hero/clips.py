"""
The hero's animation clips (build_hero.py --stage anim --clip <name>).

A clip is a function of the frame that returns the pose: bone rotations in
degrees (bone-local XYZ Euler, axes as rig.py), plus the blink (0 open, 1
shut), the eyes' turn and which hand mesh shows. Keyed on every frame, so the
curves are exactly what these functions say.

The motion follows the principles the research turned up (Disney's twelve,
and what makes a web mascot read as alive rather than mechanical):
  - anticipation: a small move the other way before a big one;
  - ease in and out, and overshoot then settle at the end of a fast move;
  - overlap and follow-through: the hand trails the forearm, the forearm the
    upper arm (`lag`), so parts don't move as one block;
  - secondary action: the head tilts toward the wave, the chest counters it,
    breathing runs under everything;
  - blinks close about twice as fast as they open (Disney Research's blink
    study), the eyes lead the head.
"""

from __future__ import annotations

import math

CLIPS: dict = {}


def clip(name, frames, fps=24, set=None, **meta):
    """meta: extra keys for the anim stage (an overlay set's `region`,
    `base`, `cells`, `sub`; see the hero-alive section below)."""
    def deco(fn):
        CLIPS[name] = dict(frames=frames, fps=fps, fn=fn, set=set, **meta)
        return fn
    return deco


# ------------------------------------------------------------------ easing
def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1.0 - (1.0 - t) ** 3


def ease_in(t):
    t = min(max(t, 0.0), 1.0)
    return t ** 3


def back_out(t, s=1.6):
    """Ease out past the target and back (overshoot, then settle)."""
    t = min(max(t, 0.0), 1.0) - 1.0
    return t * t * ((s + 1.0) * t + s) + 1.0


def ramp(f, a, b, fn=smooth):
    return fn((f - a) / float(b - a)) if b != a else float(f >= a)


def track(f, keys):
    """Piecewise: keys = [(frame, value, ease)] (value a number or a tuple;
    the ease of a key shapes the segment that ends on it)."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, v0, _), (f1, v1, e) in zip(keys[:-1], keys[1:]):
        if f <= f1:
            t = (e or smooth)((f - f0) / float(f1 - f0))
            if isinstance(v0, tuple):
                return tuple(a + (b - a) * t for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * t
    return keys[-1][1]


def spline(f, keys):
    """Monotone cubic through keys [(frame, value)] (Fritsch-Carlson
    PCHIP): the speed is continuous through every key (a camera that eases
    in and out of each key would stop at each one) and it never overshoots
    a key; it starts and ends at rest. Values may be tuples."""
    if isinstance(keys[0][1], tuple):
        return tuple(spline(f, [(k, v[i]) for k, v in keys]) for i in range(len(keys[0][1])))
    xs = [float(k) for k, _ in keys]
    ys = [float(v) for _, v in keys]
    if f <= xs[0]:
        return ys[0]
    if f >= xs[-1]:
        return ys[-1]
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1 = 2 * (xs[i + 1] - xs[i]) + (xs[i] - xs[i - 1])
            w2 = (xs[i + 1] - xs[i]) + 2 * (xs[i] - xs[i - 1])
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    i = max(j for j in range(n - 1) if xs[j] <= f)
    h = xs[i + 1] - xs[i]
    t = (f - xs[i]) / h
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h00 * ys[i] + h10 * h * m[i] + h01 * ys[i + 1] + h11 * h * m[i + 1]


def add(*vs):
    return tuple(sum(c) for c in zip(*vs))


def scale(v, k):
    return tuple(x * k for x in v)


def flash(f, start, rise=2, hold=1, fall=3):
    """A quick raise and release (the eyebrow flash: up in about 100 ms,
    the whole flash about a fifth of a second; a touch longer here)."""
    return track(f, [(start, 0.0, None), (start + rise, 1.0, ease_out), (start + rise + hold, 1.0, None),
                     (start + rise + hold + fall, 0.0, smooth)])


def darts(f, keys):
    """Eye darts: the gaze holds, then jumps to the next target over two
    frames, one in-between 60% of the way and no ease (animators' darts
    take 1-2 frames). keys = [(frame, (right, up) degrees)]."""
    cur = keys[0][1]
    for k, (fk, v) in enumerate(keys):
        if f >= fk + 1:
            cur = v
        elif f >= fk and k:
            return tuple(a + (b - a) * 0.6 for a, b in zip(keys[k - 1][1], v))
    return cur


def smile_face(sm_l, sm_r, cheek_k=0.9, squint_k=0.6):
    """A smile with its eyes: the cheeks rise with the corners (AU6 with
    AU12, peaking together), the lower lids push up into a squint."""
    pl, pr = max(sm_l, 0.0), max(sm_r, 0.0)
    return {'smile_L': sm_l, 'smile_R': sm_r, 'cheek_L': cheek_k * pl, 'cheek_R': cheek_k * pr,
            'squint_L': squint_k * pl, 'squint_R': squint_k * pr}


def breathe(f, period=72, amp=1.2):
    """Chest rise (degrees about X: a little back on the in-breath)."""
    return -amp * math.sin(2.0 * math.pi * f / period)


def blink_at(f, start, close=2, hold=1, opn=4):
    """One blink: shut in `close` frames, held, open in `opn` (2:1 timing)."""
    if f < start or f > start + close + hold + opn:
        return 0.0
    if f <= start + close:
        return ease_in((f - start) / close) if close else 1.0
    if f <= start + close + hold:
        return 1.0
    return 1.0 - ease_out((f - start - close - hold) / opn)


# ------------------------------------------------------------------- clips
@clip('hello_wave', 66)
def hello_wave(f):
    """A friendly wave with the right hand, looking at the viewer.

    The arm moves the way a real one does: the elbow is a hinge (forearm X
    only), the shoulder lifts the arm out to the side (upper arm Z) and turns
    it in its socket (upper arm Y), which stands the hinge's plane up so
    bending the elbow raises the hand beside the head, palm to the viewer.
    Each angle has its own timing, so the hand doesn't sweep out stiffly:
    the elbow bends first (the hand comes up in front of the body), then the
    arm lifts and turns out (overlap). Coming down the order reverses and
    the elbow straightens last.

    0-6 anticipation (the arm tucks in, weight to the left foot); 4-19 the
    raise, overshooting and settling; 17-46 two and a half waves, a wiper
    swing of the elbow with the hand a quarter cycle behind; 44-62 the arm
    comes down; then rest. The hand opens at 10 and closes at 54."""
    body, on, ph = _wave_body(f)
    body['chest'] = add((breathe(f), 0.0, 0.0), body['chest'])
    # The eyes find the viewer in 3 frames (a saccade), the head follows
    # over the next 12 (the eyes lead the head by about 200 ms), and the
    # head eases back after the wave while the eyes stay.
    look = track(f, [(0, 0.0, None), (2, 0.0, None), (5, 1.0, ease_out)])
    head = track(f, [(0, 0.0, None), (5, 0.0, None), (17, 1.0, smooth), (50, 1.0, None), (64, 0.35, smooth)])
    pose = dict(body)
    # Secondary: the head turns to the viewer (the wave shots look from
    # his right, -X: up-pointing bones turn toward -X on -Y) and tilts
    # toward the waving hand (+Z tips the top toward -X), with a small
    # nod on each wave's peak. The eyes get there first (look, below).
    pose['neck'] = (0.0, -3.0 * head, 0.0)
    pose['head'] = (-2.0 * head + 1.5 * math.sin(ph * 2.0) * on, -7.0 * head, 6.0 * head)
    face, blink = _wave_face(f, on)
    # Darts between the viewer's eyes (a degree or so), one bigger with the blink.
    gaze = darts(f, [(0, (0.0, 0.0)), (22, (1.3, 0.3)), (28, (-0.6, 0.0)), (38, (-1.0, -0.2)), (44, (0.4, 0.1)), (58, (0.0, 0.0))])
    return dict(pose=pose, blink=blink, look=look, face=face, gaze=gaze,
                hand_R='open' if 10 <= f < 54 else 'fist')


def _wave_body(f):
    """hello_wave's arm and torso (see its docstring), without the breathing
    and the head, which each user adds its own way. Returns (pose, on, ph):
    the waving envelope and phase, for a nod in time with the waves."""
    tuck = track(f, [(0, 0.0, None), (5, 1.0, smooth), (10, 0.0, smooth)])
    flex = track(f, [(0, 0.0, None), (4, 0.0, None), (14, 1.0, back_out), (50, 1.0, None), (62, 0.0, smooth)])
    lift = track(f, [(0, 0.0, None), (6, 0.0, None), (18, 1.0, back_out), (45, 1.0, None), (57, 0.0, smooth)])
    turn = track(f, [(0, 0.0, None), (8, 0.0, None), (19, 1.0, smooth), (44, 1.0, None), (55, 0.0, smooth)])
    period = 12.0
    on = ramp(f, 15, 21) * (1.0 - ramp(f, 42, 48))
    ph = 2.0 * math.pi * (f - 17) / period
    fore_sw = 14.0 * math.sin(ph) * on
    hand_sw = 20.0 * math.sin(ph - math.pi / 2.0) * on       # trails the forearm
    # While the arm is still unturned the bent forearm points forward; a
    # little extra bend then lifts the hand in front rather than out.
    arc = 20.0 * math.sin(math.pi * min(flex, 1.0)) * (1.0 - turn)
    up = max(lift, 0.0)
    pose = {
        'clavicle.R': (0.0, 0.0, -4.0 * up + 2.0 * tuck),
        'upper_arm.R': (15.0 * up, 90.0 * turn, -70.0 * lift + 5.0 * tuck),
        'forearm.R': (70.0 * flex + arc + fore_sw, 0.0, 0.0),
        'hand.R': (hand_sw - 6.0 * flex, 0.0, 0.0),
        # The other arm answers a little (follow-through, never dead still).
        'upper_arm.L': (2.0 * up, 0.0, -3.0 * up),
        'forearm.L': (4.0 * up, 0.0, 0.0),
        # Counter-balance: the chest leans away from the raised arm and the
        # hips shift under it; anticipation dips the right shoulder first.
        'chest': (0.0, 0.0, -2.5 * up + 1.2 * tuck),
        'spine': (0.0, 0.0, -1.5 * up),
        'hips': (0.0, 0.0, 1.0 * up - 0.8 * tuck),
    }
    return pose, on, ph


def _wave_face(f, on):
    """hello_wave's face channels and blink (Phase 1, signed off)."""
    # The face. Eye contact, then the greeting's eyebrow flash; the smile
    # grows over half a second (felt smiles start slower than posed ones)
    # with the cheeks; the waving side leads by two frames and goes a
    # little further (no face is symmetric). A small jaw "hi!" as the arm
    # comes up, a light laugh in the jaw on the wave's beats, the smile
    # ebbing and swelling out of step with the wave (break the rhythm), a
    # second small flash, and at the end a slow release (a slow offset is
    # what reads as genuine). The brows dip a little in the blink.
    def smile_track(g):
        base = track(g, [(0, -0.35, None), (4, -0.35, None), (16, 0.75, smooth), (46, 0.75, None), (66, 0.15, smooth)])
        return base + 0.12 * math.sin(2.0 * math.pi * (g - 16) / 22.0) * ramp(g, 16, 24) * (1.0 - ramp(g, 44, 52))
    blink = blink_at(f, 30)
    brow = 0.85 * flash(f, 3) + 0.3 * flash(f, 36, 3, 3, 5) - 0.12 * blink
    laugh = 0.12 * max(0.0, math.sin(2.0 * math.pi * (f - 20) / 12.0)) * on
    jaw = track(f, [(0, 0.0, None), (8, 0.0, None), (11, 0.55, ease_out), (14, 0.15, smooth), (17, 0.0, smooth)]) + laugh
    face = smile_face(0.9 * smile_track(f - 2), smile_track(f))
    face.update(brow_up_L=brow * 0.92, brow_up_R=brow, jaw=jaw)
    return face, blink


@clip('idle_alive', 120)
def idle_alive(f):
    """Five seconds of him just being there, looking at the viewer: the
    micro expressions on their own. A soft smile that swells (amused) and
    ebbs, a glance away up to his right with a blink and a thinking knit of
    the brows, lips parting as if about to speak, then back to the viewer
    with a small "oh, hi" brow flash and the smile returning. Small eye
    darts, three blinks 1.4 to 2.7 s apart, breathing, and the head
    drifting a little all the time (never a dead hold)."""
    away = track(f, [(0, 0.0, None), (45, 0.0, None), (49, 1.0, ease_out), (72, 1.0, None), (77, 0.0, smooth)])
    sm = track(f, [(0, -0.2, None), (18, -0.2, None), (36, 0.45, smooth), (46, 0.40, None), (68, -0.05, smooth),
                   (78, -0.05, None), (94, 0.6, smooth), (119, 0.5, smooth)])
    face = smile_face(sm - 0.08 * away, sm + 0.04)
    knit = track(f, [(0, 0.0, None), (47, 0.0, None), (55, 0.4, smooth), (73, 0.4, None), (81, 0.0, smooth)])
    brow = 0.35 * flash(f, 20, 3, 2, 5) + 0.5 * flash(f, 77, 2, 2, 4)
    face.update(brow_up_L=brow + 0.1 * away, brow_up_R=brow, brow_in=knit,
                jaw=track(f, [(0, 0.0, None), (60, 0.0, None), (66, 0.2, smooth), (74, 0.2, None), (78, 0.0, smooth)]))
    gaze = darts(f, [(0, (0.0, 0.0)), (8, (0.8, 0.0)), (14, (0.0, 0.1)), (46, (-7.0, 5.0)), (58, (-6.0, 3.5)),
                     (75, (0.0, 0.0)), (100, (0.7, 0.2)), (108, (0.0, 0.0))])
    blink = max(blink_at(f, 12), blink_at(f, 45), blink_at(f, 110))
    drift = 2.0 * math.sin(2.0 * math.pi * f / 120.0 + 0.5)
    pose = {
        'chest': (breathe(f, 80, 1.4), 0.0, 0.0),
        'clavicle.L': (0.0, 0.0, 0.6 * math.sin(2.0 * math.pi * f / 80.0)),
        'clavicle.R': (0.0, 0.0, -0.6 * math.sin(2.0 * math.pi * f / 80.0)),
        'neck': (0.0, -2.0 + 2.0 * away, 0.0),
        # Turning toward the glance (his right is -X: up-pointing bones turn
        # toward -X on -Y) and lifting the chin a touch while thinking.
        'head': (-1.0 * math.sin(2.0 * math.pi * f / 70.0) - 3.0 * away, -5.0 + drift - 6.0 * away,
                 1.5 * math.sin(2.0 * math.pi * f / 90.0) + 2.0 * away),
    }
    return dict(pose=pose, blink=blink, look=1.0, face=face, gaze=gaze, hand_R='fist')


@clip('hero', 180, set='hero')
def hero(f):
    """The new hero sequence (Phase 2): the original's beats without the box,
    180 frames, one per encoded hero frame (the site scrubs them with the
    scroll, so the copy's timing in hero.js still lands on the same beats).

      0-8     macro on the face, front, looking at you; a blink.
      8-48    the camera orbits to his right and round behind him, pulling
              back and widening from 100 to 50 mm. His eyes and head follow
              it, the head leading the turn, until it goes behind his
              shoulder; then he lets go (a blink on the turn) and faces front.
      48-92   behind him and round his left side to the full figure; he
              stands and breathes.
      68-90   he notices the camera coming round his left side: the eyes
              snap to it, the head swings after them, an eyebrow flash and
              a little "oh", then his big grin (the only time the lips part);
              the head follows the camera round to the front. The grin
              fades back to his resting smirk by 130.
      92-120  the camera settles in front, full figure, the back wall behind.
      132-179 held: the spotlights come up one by one, purple, teal, purple
              (the original's order), while he stays alive (a dart, a blink,
              one brow raised knowingly); a small proud smile as the third
              light comes up, settling back toward the smirk.
    """
    # Framed for 16:9 (the frame is 20.25 mm tall on the 36 mm sensor, so a
    # 100 mm lens sees 0.2 x the distance top to bottom): the opening shows
    # the head and collar as the original's frame 1 does, the back view
    # (orig 49) head to thighs, the end (orig 121-276) the full figure over
    # half the frame's height with the wall and spots above.
    az = spline(f, [(0, 0.0), (8, -4.0), (24, -88.0), (48, -180.0), (66, -268.0), (92, -340.0), (120, -360.0)])
    # The end pushes in as the original does (its figure grows from 42% of
    # the frame's height at orig 121 to 61% by orig 169, then holds).
    dist = spline(f, [(0, 17.5), (8, 17.6), (24, 18.0), (48, 11.0), (66, 17.0), (92, 24.0), (120, 27.0),
                      (146, 22.4), (179, 21.6)])
    lens = spline(f, [(0, 100.0), (14, 100.0), (30, 85.0), (48, 50.0)])
    el = spline(f, [(0, -6.0), (8, -5.5), (24, -4.0), (48, 0.0), (66, 4.0), (92, 7.0), (120, 8.0)])
    tgt = spline(f, [(0, (0.0, -0.35, -0.25)), (24, (0.0, -0.2, -0.2)), (48, (0.0, 0.0, -1.1)),
                     (66, (0.0, -0.05, -1.7)), (92, (0.0, -0.1, -0.8)), (120, (0.0, -0.10, -0.2)),
                     (146, (0.0, -0.10, -0.45)), (179, (0.0, -0.10, -0.5))])
    fstop = spline(f, [(0, 0.8), (24, 1.0), (48, 1.8), (92, 2.8)])
    focus = spline(f, [(0, (0.0, -0.6, 0.0)), (24, (0.0, -0.4, 0.0)), (48, (0.0, 0.2, -0.8)), (66, (0.0, 0.0, -1.4)),
                       (120, (0.0, -0.3, -1.2))])

    # Where the camera is relative to his face: -180..180, negative on his
    # right (-X). He follows it with head and eyes while it is in front of
    # his shoulders.
    azw = (az + 180.0) % 360.0 - 180.0
    trk = track(f, [(0, 1.0, None), (28, 1.0, None), (40, 0.0, smooth), (70, 0.0, None), (82, 1.0, smooth)])
    yaw = trk * max(-80.0, min(80.0, azw)) * 0.6
    look = track(f, [(0, 1.0, None), (29, 1.0, None), (31, 0.0, ease_out), (68, 0.0, None), (70, 1.0, ease_out)])
    # The eyes take what the head doesn't, up to about 40 degrees: the
    # track's influence turns them that fraction of the way (so when he
    # notices the camera they still go first, part way, then the head).
    need = abs(azw - yaw)
    look *= min(1.0, 40.0 / max(need, 1.0))

    blink = max(blink_at(f, 5), blink_at(f, 31), blink_at(f, 118), blink_at(f, 150))  # heavy lids added below
    sway = math.sin(2.0 * math.pi * (f - 44) / 60.0) * ramp(f, 44, 54) * (1.0 - ramp(f, 64, 74))
    pose = {
        'chest': (breathe(f, 80, 1.0), 0.15 * yaw, -0.8 * sway),
        'neck': (0.0, 0.30 * yaw, 0.0),
        'head': (-1.0 * math.sin(2.0 * math.pi * f / 70.0), 0.55 * yaw, 1.2 * math.sin(2.0 * math.pi * f / 90.0)),
        'hips': (0.0, 0.0, 1.2 * sway),
        'clavicle.L': (0.0, 0.0, 0.5 * math.sin(2.0 * math.pi * f / 80.0)),
        'clavicle.R': (0.0, 0.0, -0.5 * math.sin(2.0 * math.pi * f / 80.0)),
    }

    # Expressions (after "he shouldn't always be smiling"): rest is the
    # confident closed-lip smirk, his left corner up, the lids a little
    # heavy (the original's last frame). A smile is earned by a cue and
    # graded by it, with a gentle onset (~10 frames, 0.4 s), a short apex
    # and a longer offset back to rest: false smiles have abrupt onsets and
    # offsets and long apexes (Krumhuber 2005); genuine ones last 0.5-4 s
    # (Ekman 1993).
    #   first eye contact (4-34): a small closed-lip smile;
    #   noticing the camera (75-130): eyebrow flash and "oh", then the big
    #     grin, the one time the lips part over the teeth;
    #   the spotlight reveal (158-179): a small proud smile, settling.
    w_small = track(f, [(0, 0.0, None), (4, 0.0, None), (14, 1.0, smooth), (20, 1.0, None), (34, 0.0, smooth),
                        (158, 0.0, None), (167, 1.0, smooth), (172, 1.0, None), (179, 0.4, smooth)])
    # The "oh" lands as his head swings round to the camera (70-82), not
    # while the camera still sees him in profile (animatic v4 had it at 73).
    w_oh = track(f, [(0, 0.0, None), (75, 0.0, None), (78, 1.0, ease_out), (81, 1.0, None), (86, 0.0, smooth)])
    w_big = track(f, [(0, 0.0, None), (82, 0.0, None), (94, 1.0, smooth), (104, 1.0, None), (130, 0.0, smooth)])
    face = blend_face(REST_FACE, (SMALL_SMILE, w_small), (OH_FACE, w_oh), (BIG_GRIN, w_big))
    # Alive at rest: the corners drift out of step; a thoughtful knit while
    # the camera is behind him; one brow up, knowingly, before the lights.
    face['smile_L'] += 0.05 * math.sin(2.0 * math.pi * f / 47.0)
    face['smile_R'] += 0.04 * math.sin(2.0 * math.pi * f / 59.0 + 1.3)
    knowing = track(f, [(0, 0.0, None), (134, 0.0, None), (139, 1.0, ease_out), (146, 1.0, None), (154, 0.0, smooth)])
    face['brow_up_L'] = face.get('brow_up_L', 0.0) + 0.4 * knowing - 0.1 * blink
    face['brow_up_R'] = face.get('brow_up_R', 0.0) - 0.1 * blink
    face['brow_in'] = face.get('brow_in', 0.0) + 0.15 * ramp(f, 46, 56) * (1.0 - ramp(f, 62, 69))
    # Heavy lids at rest (heavier once the lights are up), lifting for a smile
    # and for the "oh".
    smiling = max(w_small, w_oh, w_big)
    heavy = (0.12 + 0.06 * ramp(f, 140, 160)) * (1.0 - smiling)
    blink = max(blink, heavy)
    gaze = darts(f, [(0, (0.0, 0.0)), (112, (0.8, 0.2)), (126, (0.0, 0.0)), (140, (-0.6, 0.1)), (164, (0.0, 0.0))])
    lights = {'wash': track(f, [(0, 1.0, None), (90, 1.0, None), (132, 0.15, smooth)]),
              'spot_l': ramp(f, 133, 149), 'spot_c': ramp(f, 144, 157), 'spot_r': ramp(f, 157, 171)}
    return dict(pose=pose, blink=blink, look=look, face=face, gaze=gaze, hand_R='fist',
                cam=(tgt, dist, az, el, lens, fstop), focus=focus, lights=lights)


@clip('rest', 2)
def rest(f):
    """The modelled pose (a check that the rig changes nothing at rest)."""
    return dict(pose={}, blink=0.0, eyes=(0.0, 0.0, 0.0), hand_R='fist')


@clip('poses', 6)
def poses(f):
    """Key poses one per frame, for checking the rig's axes and the blink:
    0 rest, 1 raised arm (wave top), 2 blink, 3 head turn and tilt,
    4 open hand at rest, 5 arms forward."""
    p = [hello_wave(19), rest(0),
         dict(pose={}, blink=1.0, eyes=(0, 0, 0), hand_R='fist'),
         dict(pose={'head': (8.0, 20.0, -10.0), 'neck': (0, 6.0, 0)}, blink=0.0, eyes=(0, 0, 12.0), hand_R='fist'),
         dict(pose={}, blink=0.0, eyes=(0, 0, 0), hand_R='open'),
         dict(pose={'upper_arm.L': (45.0, 0, 0), 'upper_arm.R': (45.0, 0, 0), 'forearm.L': (40.0, 0, 0), 'forearm.R': (40.0, 0, 0)},
              blink=0.0, eyes=(0, 0, 0), hand_R='fist')]
    order = [1, 0, 2, 3, 4, 5]
    return p[order[min(int(f), 5)]]


FACE_PROBE = [
    ('neutral', {}),
    ('brow_up 1 (AU1+2)', {'brow_up_L': 1.0, 'brow_up_R': 1.0}),
    ('brow_in 1 (AU4)', {'brow_in': 1.0}),
    ('smile +1 (AU12)', {'smile_L': 1.0, 'smile_R': 1.0}),
    ('smile -0.6 (relaxed)', {'smile_L': -0.6, 'smile_R': -0.6}),
    ('cheek + squint 1 (AU6+7)', {'cheek_L': 1.0, 'cheek_R': 1.0, 'squint_L': 1.0, 'squint_R': 1.0}),
    ('jaw 1 (AU26, 5 deg)', {'jaw': 1.0}),
    ('felt smile (mix)', {'smile_L': 0.8, 'smile_R': 0.9, 'cheek_L': 0.8, 'cheek_R': 0.9, 'squint_L': 0.6, 'squint_R': 0.7,
                          'brow_up_L': 0.3, 'brow_up_R': 0.35, 'jaw': 0.3}),
    ('asymmetric (one brow, half smile)', {'brow_up_L': 0.9, 'smile_R': 0.6, 'smile_L': -0.2, 'cheek_R': 0.5}),
]


# The resting face and the graded smiles (after "he shouldn't always be
# smiling": rest is a confident closed-lip smirk, the figure's left corner
# up and the lids a little heavy, as in the original's last frame; small
# smiles keep the lips closed; only the biggest moment opens into the
# sculpted grin). (label, face, blink)
# Smiles are whole-face (the user: "if I smile my mouth only doesn't move,
# my cheeks move"): each carries the cheek channel (apple up, the skin under
# the eye rolling up, the nasolabial fold, the nose wing) and the squint
# (lower lid up over the iris) in step with the mouth, more the bigger the
# smile: a genuine smile is AU12 with AU6 (FACS), "all in the lower face" is
# the fake one (Animation Mentor).
REST_FACE = dict(close=1.0, smile_L=0.65, smile_R=-0.5, cheek_L=0.3, squint_L=0.12)
SMALL_SMILE = dict(close=1.0, smile_L=0.75, smile_R=0.6, cheek_L=0.55, cheek_R=0.45, squint_L=0.45, squint_R=0.4,
                   brow_up_L=0.1, brow_up_R=0.08)
MEDIUM_SMILE = dict(close=0.45, smile_L=0.8, smile_R=0.7, cheek_L=0.75, cheek_R=0.65, squint_L=0.6, squint_R=0.55,
                    brow_up_L=0.15, brow_up_R=0.12)
BIG_GRIN = dict(close=0.0, smile_L=0.85, smile_R=0.8, cheek_L=1.0, cheek_R=0.95, squint_L=0.8, squint_R=0.75,
                brow_up_L=0.2, brow_up_R=0.2, jaw=0.3)
OH_FACE = dict(close=0.55, jaw=0.6, brow_up_L=0.9, brow_up_R=0.95, smile_L=-0.6, smile_R=-0.6)


def blend_face(rest, *layers):
    """rest + sum of w * (state - rest): the channels are displacement
    fields, so expressions mix linearly. layers: (state, weight)."""
    out = dict(rest)
    for state, w in layers:
        if w <= 0.0:
            continue
        for k in set(state) | set(rest):
            out[k] = out.get(k, 0.0) + w * (state.get(k, 0.0) - rest.get(k, 0.0))
    if 'close' in out:
        out['close'] = min(1.0, max(0.0, out['close']))
    return out


REST_PROBE = [
    ('sculpt as it was (always grinning)', {}, 0.0),
    ('close 1 (lips together)', {'close': 1.0}, 0.0),
    ('rest: confident smirk', REST_FACE, 0.18),
    ('small smile (lips closed)', SMALL_SMILE, 0.0),
    ('medium smile (lips part)', MEDIUM_SMILE, 0.0),
    ('big grin (the notice beat)', BIG_GRIN, 0.0),
    ('"oh" (eyebrow flash)', OH_FACE, 0.0),
    ('neutral, symmetric', dict(close=1.0, smile_L=-0.4, smile_R=-0.4), 0.0),
    ('rest, lids heavier', REST_FACE, 0.30),
]


@clip('rest_probe', len(REST_PROBE))
def rest_probe(f):
    lab, face, blink = REST_PROBE[min(int(f), len(REST_PROBE) - 1)]
    return dict(pose={}, blink=blink, look=1.0, face=dict(face), hand_R='fist')


@clip('smile_preview', len(REST_PROBE) + 96)
def smile_preview(f):
    """The face states one per frame (REST_PROBE), then a 4 s cycle in close-up:
    rest; a small closed-lip smile and back; an "oh"; the big grin and back.
    Onsets ~10 frames, offsets longer (Krumhuber 2005)."""
    if f < len(REST_PROBE):
        return rest_probe(f)
    g = f - len(REST_PROBE)
    w_small = track(g, [(0, 0.0, None), (10, 0.0, None), (20, 1.0, smooth), (30, 1.0, None), (44, 0.0, smooth)])
    w_oh = track(g, [(0, 0.0, None), (54, 0.0, None), (57, 1.0, ease_out), (60, 1.0, None), (65, 0.0, smooth)])
    w_big = track(g, [(0, 0.0, None), (60, 0.0, None), (72, 1.0, smooth), (82, 1.0, None), (96, 0.0, smooth)])
    face = blend_face(REST_FACE, (SMALL_SMILE, w_small), (OH_FACE, w_oh), (BIG_GRIN, w_big))
    smiling = max(w_small, w_oh, w_big)
    blink = max(blink_at(g, 4), blink_at(g, 48), 0.12 * (1.0 - smiling))
    face['brow_up_L'] = face.get('brow_up_L', 0.0) - 0.1 * blink
    face['brow_up_R'] = face.get('brow_up_R', 0.0) - 0.1 * blink
    # The head joins in: a lift on the "oh", a small nod and tilt into the grin.
    pose = {'head': (-1.5 * w_oh + 2.0 * w_big, 0.0, 2.5 * w_big + 1.0 * w_small),
            'neck': (0.0, 0.0, 0.8 * w_big), 'chest': (breathe(g, 80, 0.8), 0.0, 0.0)}
    return dict(pose=pose, blink=blink, look=1.0, face=face, hand_R='fist')


@clip('face_probe', len(FACE_PROBE))
def face_probe(f):
    """Each face channel alone at full strength, then mixes (face.py)."""
    return dict(pose={}, blink=0.0, look=1.0, face=FACE_PROBE[min(int(f), len(FACE_PROBE) - 1)][1], hand_R='fist')


# -------------------------------------------------------------- hero-alive
# Overlays for the live site (src/sections/hero-alive.js). While the scroll
# rests on the hero's first or last frame, the page draws small crops over
# it, so he follows the cursor with his eyes (and head, at the end), blinks,
# waves hello once and startles when clicked. Each set is a clip whose
# frames are its cells: the hero frame itself plus one change, rendered as a
# region of the frame (build_hero renders only `region`) with the frame's
# own seed and samples. A crop's untouched pixels then match the frame under
# it, and scripts/encode-alive.mjs masks each set to what actually moved.
#
# region: the crop in pixels of the 2560x1440 render, top-left origin, in
# multiples of 8 so it lands on whole pixels in every encoded tier. Cell
# lists go to the page as they are (the keys name each cell's change).

TOP, END = 0, 179                   # the hero frames (clip index) the sets sit on

# The macro face: the eyes alone. The face fills the frame there, so a head
# move would change every pixel; eyes in a still head also read as the
# portrait that watches you. Degrees right and up of looking at you.
GAZE_X = (-22.0, -16.5, -11.0, -5.5, 0.0, 5.5, 11.0, 16.5, 22.0)
GAZE_Y = (10.0, 5.0, 0.0, -6.0, -12.0)
# Blinks at every other column and row: the page blinks from the nearest
# (the lids cover the iris within a frame, so the step doesn't show).
BLINK_TOP = (0.3, 0.55, 0.8, 1.0)
# The full figure: the head turns 60% of the way and the eyes take the rest,
# so the eyes lead (they arrive first and turn further).
HEAD_X = (-24.0, -16.0, -8.0, 0.0, 8.0, 16.0, 24.0)
HEAD_Y = (12.0, 6.0, 0.0, -6.0, -12.0)
BLINK_END = (0.55, 1.0)             # his eyes are ~40 px wide there: two steps read as a blink

# Each region is what a whole-frame probe render of the set's extreme cells
# showed changing (a 7x7 mean difference over 2.5 levels), plus 32 px for
# the encoder's grow, feather and edge fade.
REGION_TOP = (960, 400, 632, 336)   # eyes, lids, lashes; a full blink moves the brows
REGION_HEAD = (1064, 368, 432, 568)  # head, hair and collar
REGION_EYES_END = (1120, 528, 320, 224)  # both eyes over every head turn (an encode-time cut of REGION_HEAD)
# The spotlights stand behind him, so the raised arm's shadows fall on the
# floor in front: to the right of his feet at up to 10 levels. Shadows of
# about 3 levels far to the left are left out (under the encoder's noise floor).
# The relaxed hand (2026-12-12) casts them over ~1000 px around x 460-670,
# y 1088-1210, but fainter: at most ~2 levels on a 3x3 mean. alive_probe_check
# flags them as a spill; they stay out, since the encoder's NOISE (6) would
# drop them from any wider region anyway.
REGION_WAVE = (784, 376, 952, 1064)
REGION_SURPRISE = (1056, 376, 632, 1032)  # the raised shoulders' shadows on the shoes and floor


def _lid(base, up):
    """The upper lid rides with the eye (lid-eye coupling): lower when
    looking down, higher looking up. `base` is the frame's own lid."""
    return min(1.0, max(0.0, base - 0.011 * up))


def alive_cell(base, gaze=(0.0, 0.0), blink=0.0, head=(0.0, 0.0)):
    """Hero frame `base` with the eyes `gaze` degrees off the viewer (right,
    up), lids closed to `blink`, the head turned `head` degrees (right, up
    on screen; he faces the camera, so screen right is his left, +X)."""
    st = hero(base)
    hx, hy = head
    pose = dict(st['pose'])
    if hx or hy:
        # +Y turns his face toward +X; -X lifts the chin (see idle_alive).
        # The neck takes a third of the yaw so the collar turns with it.
        pose['head'] = add(pose['head'], (-0.5 * hy, 0.39 * hx, 0.0))
        pose['neck'] = add(pose['neck'], (0.0, 0.21 * hx, 0.0))
    st['pose'] = pose
    st['gaze'] = (float(gaze[0]), float(gaze[1]))
    st['look'] = 1.0
    st['blink'] = max(_lid(st['blink'], gaze[1] - 0.5 * hy), blink)
    return st


TOP_CELLS = ([dict(set='gaze', gx=x, gy=y) for y in GAZE_Y for x in GAZE_X]
             + [dict(set='blink', gx=x, gy=y, phase=p) for y in GAZE_Y[::2] for x in GAZE_X[::2] for p in BLINK_TOP])
END_CELLS = ([dict(set='head', hx=x, hy=y) for y in HEAD_Y for x in HEAD_X]
             + [dict(set='blink', hx=x, hy=y, phase=p) for y in HEAD_Y for x in HEAD_X for p in BLINK_END])


@clip('alive_top', len(TOP_CELLS), set='hero', base=TOP, region=REGION_TOP, cells=TOP_CELLS)
def alive_top(f):
    c = TOP_CELLS[min(int(f), len(TOP_CELLS) - 1)]
    return alive_cell(TOP, (c['gx'], c['gy']), c.get('phase', 0.0))


@clip('alive_end', len(END_CELLS), set='hero', base=END, region=REGION_HEAD, cells=END_CELLS,
      sub={'blink': REGION_EYES_END})
def alive_end(f):
    c = END_CELLS[min(int(f), len(END_CELLS) - 1)]
    return alive_cell(END, (c['hx'], c['hy']), c.get('phase', 0.0), head=(c['hx'], c['hy']))


WAVE_N = 66


@clip('alive_wave', WAVE_N, set='hero', base=END, region=REGION_WAVE,
      cells=[dict(set='wave', t=f) for f in range(WAVE_N)])
def alive_wave(f):
    """hello_wave (signed off in Phase 1) from the hero's last frame, once
    per visit when the scroll first lands there. He already faces the
    camera, so the head only tilts toward the hand and nods with the waves
    (hello_wave turned it 7 degrees to a camera 20 degrees off). The face
    goes from the frame's smirk to an open, friendly smile with a "hi!" and
    back (a site interaction is a smile cue; the toothy grin stays the
    notice beat's). Frames 0 and 64-65 are the frame itself."""
    st = hero(END)
    body, on, ph = _wave_body(f)
    pose = dict(st['pose'])
    for b, v in body.items():
        pose[b] = add(pose.get(b, (0.0, 0.0, 0.0)), v)
    head = track(f, [(0, 0.0, None), (5, 0.0, None), (17, 1.0, smooth), (50, 1.0, None), (64, 0.0, smooth)])
    pose['head'] = add(pose['head'], (-2.0 * head + 1.5 * math.sin(ph * 2.0) * on, -1.5 * head, 6.0 * head))
    pose['neck'] = add(pose['neck'], (0.0, -0.8 * head, 0.0))
    w = track(f, [(0, 0.0, None), (3, 0.0, None), (16, 1.0, smooth), (46, 1.0, None), (64, 0.0, smooth)])
    face = blend_face(st['face'], (MEDIUM_SMILE, w))
    _, blink = _wave_face(f, on)
    brow = 0.85 * flash(f, 3) + 0.3 * flash(f, 36, 3, 3, 5) - 0.12 * blink
    hi = track(f, [(0, 0.0, None), (8, 0.0, None), (11, 0.55, ease_out), (14, 0.15, smooth), (17, 0.0, smooth)])
    laugh = 0.12 * max(0.0, math.sin(2.0 * math.pi * (f - 20) / 12.0)) * on
    face['brow_up_L'] = face.get('brow_up_L', 0.0) + 0.92 * brow
    face['brow_up_R'] = face.get('brow_up_R', 0.0) + brow
    face['jaw'] = face.get('jaw', 0.0) + hi + laugh
    st.update(pose=pose, face=face, look=1.0,
              blink=max(blink, st['blink'] * (1.0 - w)),     # a smile lifts the heavy lids
              gaze=darts(f, [(0, (0.0, 0.0)), (22, (1.3, 0.3)), (28, (-0.6, 0.0)), (38, (-1.0, -0.2)),
                             (44, (0.4, 0.1)), (58, (0.0, 0.0))]),
              hand_R='open' if 10 <= f < 54 else 'fist')
    return st


STARTLE = dict(close=0.4, jaw=0.75, brow_up_L=1.0, brow_up_R=1.0, smile_L=-0.6, smile_R=-0.6, cheek_L=0.0)
SURPRISE_N = 28


@clip('alive_surprise', SURPRISE_N, set='hero', base=END, region=REGION_SURPRISE,
      cells=[dict(set='surprise', t=f) for f in range(SURPRISE_N)])
def alive_surprise(f):
    """When clicked: the startle reflex, then a sheepish smile. The startle
    is fast, about 100 ms (3 frames): a blink at its onset (the blink is
    the startle's most reliable part), the head pulls back, the shoulders
    rise, brows up and the mouth drops open. A short hold, then he settles
    over half a second, smiling at himself (a slow offset), back to the
    frame by 27. Frame 1-2 dips first (anticipation)."""
    st = hero(END)
    k = track(f, [(0, 0.0, None), (1, -0.15, ease_in), (4, 1.0, back_out), (10, 1.0, None), (24, 0.0, smooth)])
    sm = track(f, [(0, 0.0, None), (9, 0.0, None), (15, 1.0, smooth), (19, 1.0, None), (27, 0.0, smooth)])
    pose = dict(st['pose'])
    for b, v in {'neck': (-4.0 * k, 0.0, 0.0), 'head': (1.5 * k + 2.0 * sm, 0.0, 3.0 * sm),
                 'chest': (-1.5 * k, 0.0, 0.0),
                 'clavicle.L': (0.0, 0.0, 5.0 * k), 'clavicle.R': (0.0, 0.0, -5.0 * k)}.items():
        pose[b] = add(pose.get(b, (0.0, 0.0, 0.0)), v)
    face = blend_face(st['face'], (STARTLE, max(k, 0.0)), (SMALL_SMILE, sm))
    blink = max(blink_at(f, 1, close=1, hold=1, opn=2), st['blink'] * (1.0 - max(k, sm, 0.0)))
    st.update(pose=pose, face=face, blink=blink, look=1.0, gaze=(0.0, 0.0))
    return st


# ---------------------------------------------------------------- contact
# The Contact section's cameo (step 3 of the interactions plan): framing
# probes first, a portrait (4:5) each, for the user to choose from. At 100 mm
# the frame is dist * 0.36 tall (36 mm on its long side). Heights: hair top
# about z 1.05, chin -1.03, sweater hem -2.65, hands hanging to -3.45.
#   name: (camera target z, distance, azimuth (- toward his right, so he faces
#   screen right, where the form is), lights 'spots' (the hero's end) or
#   'wash' (its opening), extra look (degrees right, up; head and eyes share it))
CONTACT_PROBES = [
    ('mc_front', -0.70, 11.4, 0.0, 'spots', (0.0, 0.0)),     # hair top to the hem
    ('mc_34', -0.70, 11.4, -24.0, 'spots', (0.0, 0.0)),
    ('mc_34_wash', -0.70, 11.4, -24.0, 'wash', (0.0, 0.0)),
    ('mc_34_reading', -0.70, 11.4, -24.0, 'spots', (30.0, -8.0)),
    ('med_34', -0.95, 13.05, -24.0, 'spots', (0.0, 0.0)),     # to the hands
    ('bust_34', -0.40, 9.7, -24.0, 'spots', (0.0, 0.0)),      # to mid chest
]


def _contact_state(tz, dist, az, lights, look):
    """Hero end pose seen from azimuth az, the head 60% of the way round to
    the camera (the neck a third of it, as alive_cell); an extra look (degrees
    right, up) splits half and half between the head and the eyes."""
    lx, ly = look
    st = hero(END)
    pose = dict(st['pose'])
    hx = 0.6 * az + 0.5 * lx
    hy = 0.5 * ly
    pose['head'] = add(pose['head'], (-0.5 * hy, 0.39 * hx, 0.0))
    pose['neck'] = add(pose['neck'], (0.0, 0.21 * hx, 0.0))
    st['pose'] = pose
    st['gaze'] = (0.5 * lx, 0.5 * ly)
    st['look'] = 1.0
    st['blink'] = max(_lid(st['blink'], 0.5 * ly - 0.5 * hy), 0.0)
    st['cam'] = ((0.0, -0.20, tz), dist, az, 3.0, 100.0, 1.8 if dist < 14 else 2.8)
    st['focus'] = (0.0, -0.55, -0.05)   # the eyes' plane
    if lights == 'wash':
        st['lights'] = {'wash': 1.0, 'spot_l': 0.0, 'spot_c': 0.0, 'spot_r': 0.0}
    return st


@clip('contact_probe', len(CONTACT_PROBES), set='hero')
def contact_probe(f):
    _, tz, dist, az, lights, look = CONTACT_PROBES[min(int(f), len(CONTACT_PROBES) - 1)]
    return _contact_state(tz, dist, az, lights, look)


# Whole figure, soft wash, for the concept mocks of him in the page itself (no
# frame): render with --catcher 1 (transparent film, his shadow in the alpha).
# Head to soles is z 1.15 to -4.25; 4:5 portrait.
CONTACT_CUTS = [
    ('stand', (0.0, 0.0)),
    ('reading', (34.0, -12.0)),
    ('look_left', (-26.0, 4.0)),
]


@clip('contact_cut', len(CONTACT_CUTS), set='hero')
def contact_cut(f):
    _, look = CONTACT_CUTS[min(int(f), len(CONTACT_CUTS) - 1)]
    return _contact_state(-1.55, 17.0, -24.0, 'wash', look)


# The Contact stage's look cells (the motion test): his head and eyes turned
# toward a point on the page, on the transparent full figure of contact_cut
# (render with --catcher 1 at 1024x1280, 96 samples, as the base). lx, ly are
# degrees right, up from looking at you; the form sits to his left (screen
# right) and below, so the grid leans that way. The head takes half the look
# and the eyes the rest (_contact_state), so his eyes lead every turn.
CONTACT_LX = (-16.0, -8.0, 0.0, 8.0, 16.0, 24.0, 32.0, 40.0, 48.0)
CONTACT_LY = (12.0, 6.0, 0.0, -6.0, -12.0, -18.0)
CONTACT_BLINK = (0.55, 1.0)
CONTACT_HEAD_CELLS = [dict(set='head', hx=x, hy=y) for y in CONTACT_LY for x in CONTACT_LX]
CONTACT_BLINK_CELLS = [dict(set='blink', hx=x, hy=y, phase=p) for y in CONTACT_LY for x in CONTACT_LX for p in CONTACT_BLINK]
# Regions in the overlay sets' units (pixels of a 2560-wide frame, scaled by
# the render's width: x2.5 for 1024 px): the head with every turn's hair, down
# past the collar to the top of the shoulders; and a band across the eyes.
REGION_CONTACT_HEAD = (500, 0, 1600, 1550)      # 1024x1280 px: x 200-840, y 0-620
REGION_CONTACT_EYES = (850, 625, 1050, 425)     # px: x 340-760, y 250-420


def _contact_look(lx, ly, phase=0.0):
    st = _contact_state(-1.55, 17.0, -24.0, 'wash', (lx, ly))
    st['blink'] = max(st['blink'], phase)
    return st


@clip('contact_head', len(CONTACT_HEAD_CELLS), set='hero', region=REGION_CONTACT_HEAD, cells=CONTACT_HEAD_CELLS)
def contact_head(f):
    c = CONTACT_HEAD_CELLS[min(int(f), len(CONTACT_HEAD_CELLS) - 1)]
    return _contact_look(c['hx'], c['hy'])


@clip('contact_blink', len(CONTACT_BLINK_CELLS), set='hero', region=REGION_CONTACT_EYES, cells=CONTACT_BLINK_CELLS)
def contact_blink(f):
    c = CONTACT_BLINK_CELLS[min(int(f), len(CONTACT_BLINK_CELLS) - 1)]
    return _contact_look(c['hx'], c['hy'], c['phase'])


# ------------------------------------------------------------ contact lean
# The Contact lean (2026-12-13, from the user's sketch): he stands left of the
# "write here" form card, his left forearm up its left edge (elbow out at
# shoulder height, hand by his head, like leaning in a doorway), his weight
# into the arm, the right foot crossed over in front of the left with its toe
# down on the far side. Angles solved with a numpy copy of the rig (feet flat
# and on the floor, legs clear of each other, the forearm flat on the edge's
# plane), then rounded; the card is a set piece (build_hero clip_props) that
# stands in for the page's card: its left face is the plane the forearm rests
# on, and it faces the page camera (az LEAN_AZ).
LEAN_AZ = -20.0
# v2 (2026-12-13, research_notes/Natural lean and crossed legs): one line of
# action from the standing left foot up the left leg into the elbow on the
# card (leg 22 deg, torso 18 deg toward it); the pelvis turned ~31 deg to the
# card so the hips are narrow on screen and the right leg crosses in front,
# low, nearly parallel (the back boot peeks out); the card shoulder lifted
# (clavicle 14 deg); head rolled toward the resting hand. Solved with
# scratchpad lean/solve_lean2.py; angles in their principal Euler branch so
# keys never flip. The forearm is twisted 45 deg about its own axis and the
# hand 45 more, so the palm rests on the card (contact_lean_hand, twist +90).
LEAN_POSE = {
    'root': (4.09, 18.6, 0.61),
    'hips': (-12.0, 29.86, 0.98),
    'spine': (12.13, -7.83, -10.68),
    'chest': (11.5, -8.12, 12.23),
    'thigh.L': (-13.93, 29.14, -13.66),
    'shin.L': (-4.01, 0.0, 0.0),
    'foot.L': (5.94, 24.21, 3.58),
    'thigh.R': (12.9, 8.4, 16.67),
    'shin.R': (-9.99, 0.0, 0.0),
    'foot.R': (-12.64, 10.31, -32.81),
    'clavicle.L': (14.02, 0.0, 14.77),
    'upper_arm.L': (119.81, 0.0, -16.28),
    'forearm.L': (85.6, 4.39, 44.83),
    'hand.L': (0.0, 45.0, 0.0),
    'clavicle.R': (-5.0, 0.0, -3.84),
    'upper_arm.R': (5.43, 0.0, 6.71),
    'forearm.R': (15.99, 0.0, 0.0),
    'neck': (-4.29, -9.01, 3.12),
    'head': (-6.55, -13.09, 6.35),
}

LEAN_LOC = {'root': (0.0359, -0.0651, 0.0518)}
_LA = math.radians(LEAN_AZ)
LEAN_RIGHT = (math.cos(_LA), math.sin(_LA))            # screen right on the floor (x, y)
LEAN_FWD = (-LEAN_RIGHT[1], LEAN_RIGHT[0])             # into the screen
LEAN_EDGE = 2.04        # the card's left face, along LEAN_RIGHT (forearm centre 1.85 + its radius)
LEAN_CARD_DEPTH = 0.23  # the forearm's depth: the card's thin slab is centred on it
LEAN_CARD = dict(w=4.2, d=0.12, h=5.6)


def _lean_card():
    w, d, h = LEAN_CARD['w'], LEAN_CARD['d'], LEAN_CARD['h']
    s = LEAN_EDGE + 0.5 * w
    c = (LEAN_RIGHT[0] * s + LEAN_FWD[0] * LEAN_CARD_DEPTH, LEAN_RIGHT[1] * s + LEAN_FWD[1] * LEAN_CARD_DEPTH, -4.211 + 0.5 * h)
    return [dict(name='card_proxy', center=c, size=(w, d, h), right=LEAN_RIGHT)]


# The Contact rim: a soft lilac light behind him on the open side (screen
# left, away from the card) and raised, drawing his outline against the
# page's dark violet. The wash alone left the trousers' outer edges and the
# back of the hair to fade into it (lit probes, 2026-12-13). build_hero's
# hero stage makes it at 0 W: only clips that key 'rim' in their lights use it.
_RIM_DIR = (0.55 * LEAN_FWD[0] - 0.83 * LEAN_RIGHT[0], 0.55 * LEAN_FWD[1] - 0.83 * LEAN_RIGHT[1])
LEAN_RIM_AT = (0.30, -0.25, -1.80)
LEAN_RIM = dict(loc=(LEAN_RIM_AT[0] + 7.0 * _RIM_DIR[0], LEAN_RIM_AT[1] + 7.0 * _RIM_DIR[1], LEAN_RIM_AT[2] + 4.5),
                target=LEAN_RIM_AT, size=2.5, color=(0.70, 0.58, 1.0), watts=800.0)
# Its strength in the lean's clips (x watts). The user's pick (2026-12-14):
# "high rim, turn down the brightness a little bit" from x1.2. It lifts the
# hair (brown with volume, not a dark mass) and the back of the head in the
# crouch. No rim reaches the trousers: their charcoal wool (albedo 0.025)
# shows a rim only when the light is strong enough to light his whole side.
# A tall strip at body height (a kicker) did reach them, faintly, but
# flattened the face's left side and lightened the hair toward blond, so it
# was dropped (build/review/contact/lit/probe).
LEAN_RIM_K = 0.9


# (name, camera target, distance, azimuth, elevation, lens)
LEAN_VIEWS = [
    ('page', (0.70, -0.36, -1.55), 17.5, LEAN_AZ, 3.0, 100.0),
    ('side', (0.30, -0.20, -1.60), 17.5, -90.0, 3.0, 100.0),
    ('q55', (0.50, -0.25, -1.60), 17.5, -55.0, 10.0, 100.0),
    ('legs', (0.20, -0.25, -3.35), 8.0, LEAN_AZ, 8.0, 100.0),
    ('top', (0.40, -0.20, -3.00), 15.0, LEAN_AZ, 50.0, 100.0),
]


def lean_state(pose=None, loc=None):
    p = dict(LEAN_POSE if pose is None else pose)
    return dict(pose=p, loc=dict(LEAN_LOC if loc is None else loc), blink=0.12, look=1.0,
                face=dict(REST_FACE), gaze=(0.0, 0.0), hand_R='fist',
                lights={'wash': 1.0, 'spot_l': 0.0, 'spot_c': 0.0, 'spot_r': 0.0, 'rim': LEAN_RIM_K})


@clip('contact_lean', len(LEAN_VIEWS), set='hero', props=_lean_card(), folds=True)
def contact_lean(f):
    """The lean, held, seen from the page camera and from round about (for
    judging the crossed legs and the arm on the edge in clay)."""
    _, t, dist, az, el, lens = LEAN_VIEWS[min(int(f), len(LEAN_VIEWS) - 1)]
    st = lean_state()
    st['cam'] = (t, dist, az, el, lens, 2.8)
    st['focus'] = (0.0, -0.55, -0.05)
    return st


# The resting hand's turn on the card (the first clay read as a wave: the
# palm faced the viewer). A twist about the bent forearm's own axis, half in
# the forearm and half in the hand. Blender's XYZ Euler turns about the
# parent's axes in the order X, Y, Z, so a Y after the elbow's X would swing
# the forearm round the upper arm, not twist it: the forearm's angles are
# Rx(bend) . Ry(twist / 2) written back as XYZ (scipy, extrinsic 'xyz').
LEAN_TWISTS = (-90.0, -45.0, 45.0, 90.0)
LEAN_TWIST_EUL = {-90.0: (86.32, -3.67, -44.88), -45.0: (85.19, -1.99, -22.42),
                  45.0: (85.19, 1.99, 22.42), 90.0: (86.32, 3.67, 44.88)}


@clip('contact_lean_hand', 2 * len(LEAN_TWISTS), set='hero', props=_lean_card(), folds=True)
def contact_lean_hand(f):
    k, view = divmod(min(int(f), 2 * len(LEAN_TWISTS) - 1), 2)
    pose = dict(LEAN_POSE)
    tw = LEAN_TWISTS[k]
    pose['forearm.L'] = LEAN_TWIST_EUL[tw]
    pose['hand.L'] = (0.0, 0.5 * tw, 0.0)
    st = lean_state(pose)
    if view == 0:
        _, t, dist, az, el, lens = LEAN_VIEWS[0]
    else:
        t, dist, az, el, lens = (1.75, -0.55, -1.05), 5.0, LEAN_AZ, 4.0, 100.0
    st['cam'] = (t, dist, az, el, lens, 2.8)
    st['focus'] = (0.0, -0.55, -0.05)
    return st


# Pose variants under review (build/review/contact/lean/variants.json, written
# by the lean solver): each variant from the page camera, its legs close up,
# and from his right side.
def _lean_variants():
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..',
                     'build', 'review', 'contact', 'lean', 'variants.json')
    try:
        return json.load(open(f, encoding='utf-8'))
    except OSError:
        return []


LEAN_VARIANTS = _lean_variants()
LEAN_VAR_VIEWS = (0, 3, 1)      # page, legs, side (indices into LEAN_VIEWS)


@clip('contact_lean_var', max(1, len(LEAN_VARIANTS) * len(LEAN_VAR_VIEWS)), set='hero', props=_lean_card(), folds=True)
def contact_lean_var(f):
    k, vi = divmod(int(f), len(LEAN_VAR_VIEWS))
    var = LEAN_VARIANTS[min(k, len(LEAN_VARIANTS) - 1)] if LEAN_VARIANTS else dict(rot=LEAN_POSE, loc=LEAN_LOC)
    st = lean_state({b: tuple(v) for b, v in var['rot'].items()}, {b: tuple(v) for b, v in var['loc'].items()})
    _, t, dist, az, el, lens = LEAN_VIEWS[LEAN_VAR_VIEWS[vi]]
    st['cam'] = (t, dist, az, el, lens, 2.8)
    st['focus'] = (0.0, -0.55, -0.05)
    return st


# The lean idle: 288 frames (12 s), a seamless loop of breath, one settle into
# the arm, a hip sway and a double toe tap, solved frame by frame with the feet
# and forearm pinned (anim/solve_idle.py; data in anim/contact_idle.json).
def _lean_idle():
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', 'contact_idle.json')
    try:
        return json.load(open(f, encoding='utf-8'))['frames']
    except OSError:
        return []


LEAN_IDLE = _lean_idle()
LEAN_IDLE_BLINKS = (30, 141, 236)      # frame each blink starts (close 2, hold 1, open 4)


def _idle_blink(t):
    b = 0.0
    for s in LEAN_IDLE_BLINKS:
        u = t - s
        if 0 <= u < 2:
            b = max(b, smooth(u / 2))
        elif 2 <= u < 3:
            b = 1.0
        elif 3 <= u < 7:
            b = max(b, 1.0 - smooth((u - 3) / 4))
    return b


@clip('contact_idle', max(1, len(LEAN_IDLE)), set='hero', props=_lean_card(), folds=True)
def contact_idle(f):
    t = int(f) % max(1, len(LEAN_IDLE))
    fr = LEAN_IDLE[t] if LEAN_IDLE else dict(rot=LEAN_POSE, loc=LEAN_LOC)
    st = lean_state({b: tuple(v) for b, v in fr['rot'].items()}, {b: tuple(v) for b, v in fr['loc'].items()})
    st['blink'] = max(st['blink'], _idle_blink(t))
    _, tg, dist, az, el, lens = LEAN_VIEWS[0]
    st['cam'] = (tg, dist, az, el, lens, 2.8)
    st['focus'] = (0.0, -0.55, -0.05)
    return st


# ---------------------------------------------------------- contact act
# "Press the résumé": from the lean he notices the résumé on the floor two
# steps to screen left, pushes off the card and uncrosses straight into his
# first step, squats and picks it up, glances at it, shows it to you, winds up
# and throws it at you, then walks back and settles into the lean. Key poses
# solved with planted contacts (anim/solve_act.py -> anim/contact_act_keys.json).
# The act needs more room than the lean's portrait: the same camera and scale,
# 1000x960, the lens shortened by the width ratio (36 mm is the long side) and
# the view slid left so the lean sits where the portrait had it.
ACT_FRAME = dict(res=(1000, 960), lens=100.0 * 960 / 1000, shift=(-0.18, 0.0))


def _act_keys():
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', 'contact_act_keys.json')
    try:
        return json.load(open(f, encoding='utf-8'))['keys']
    except OSError:
        return []


ACT_KEYS = _act_keys()


def act_state(key):
    st = lean_state({b: tuple(v) for b, v in key['rot'].items()}, {b: tuple(v) for b, v in key['loc'].items()})
    st['hand_R'] = key.get('hand_R', 'fist')
    st['face'] = dict(key.get('face') or REST_FACE)
    st['blink'] = st['face'].pop('lid', st['blink'])     # the upper lids down a little: the eyes narrowed in effort
    st['gaze_at'] = key.get('gaze_at')
    st['paper'] = key.get('paper')
    _, tg, dist, az, el, _lens = LEAN_VIEWS[0]
    st['cam'] = (tg, dist, az, el, ACT_FRAME['lens'], 2.8)
    st['shift'] = ACT_FRAME['shift']
    st['focus'] = tuple(key['head_c']) if key.get('head_c') else (0.0, -0.55, -0.05)
    return st


@clip('contact_act_keys', max(1, len(ACT_KEYS)), set='hero', props=_lean_card(), paper=(0.71, 0.55))
def contact_act_keys(f):
    """The act's key poses, one frame each (blocking: held, no in-betweens)."""
    return act_state(ACT_KEYS[min(int(f), len(ACT_KEYS) - 1)])


def _act_frames():
    import json, os
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', 'contact_act.json')
    return json.load(open(p, encoding='utf-8'))['frames'] if os.path.exists(p) else []


ACT_FRAMES = _act_frames()


# The page takes the thrown sheet over here (frame index; rendered frame 89),
# two frames after it leaves his hand, while it is still small in the air:
# from then on the page's own sheet flies at you and lands as the preview
# (src/sections/contact-lean.js), so the render has none.
ACT_HANDOFF = 88


@clip('contact_act', max(1, len(ACT_FRAMES)), set='hero', props=_lean_card(), paper=(0.71, 0.55), folds=True)
def contact_act(f):
    """The résumé act, every frame (anim/inbetween_act.py): from the lean he
    walks to the résumé, picks it up and throws it at you, walks back and
    settles into the lean."""
    st = act_state(ACT_FRAMES[min(int(f), len(ACT_FRAMES) - 1)])
    if int(f) >= ACT_HANDOFF:
        st['paper'] = None
    st['paper_sim'] = int(f)          # the sheet as paper (anim/paper_sim.py), where there is one
    return st


ACT_PAPER = (44, ACT_HANDOFF)        # the close-up's frames: the reach for it to the hand-off


@clip('contact_act_paper', ACT_PAPER[1] - ACT_PAPER[0], set='hero', props=_lean_card(), paper=(0.71, 0.55), folds=True)
def contact_act_paper(f):
    """The résumé in his hand, close: the act's frames from the reach to the
    hand-off, the camera on his right hand (its path smoothed), from the
    page's side."""
    import numpy as np
    t = ACT_PAPER[0] + int(f)
    st = contact_act(t)
    st.pop('shift', None)
    near = [ACT_FRAMES[min(max(k, 0), len(ACT_FRAMES) - 1)] for k in range(t - 3, t + 4)]
    tg = tuple(float(x) for x in np.mean([_act_joint(fr, ('wrist.R',)) for fr in near], 0))
    tg = (tg[0], tg[1], tg[2] - 0.25)
    st['cam'] = (tg, 7.5, LEAN_AZ, 6.0, 100.0, 8.0)
    st['focus'] = tg
    return st


@clip('contact_idle_wide', max(1, len(LEAN_IDLE)), set='hero', props=_lean_card(), folds=True)
def contact_idle_wide(f):
    """The lean's idle loop in the act's frame: the page plays the two in one
    place and cuts from one to the other (anim/splice_act_idle.py)."""
    st = contact_idle(f)
    _, tg, dist, az, el, _lens = LEAN_VIEWS[0]
    st['cam'] = (tg, dist, az, el, ACT_FRAME['lens'], 2.8)
    st['shift'] = ACT_FRAME['shift']
    # no sheet: the page draws the résumé on the floor itself (cut from the
    # act's first frame), so it can be gone once he has thrown it
    st['paper'] = None
    return st


# The eye-layer pilot (2026-12-14, plan "Character in every section"):
# can eyes alone, rendered as small region cells on ONE idle frame, ride an
# idle loop whose head keeps moving (breath, sway), so the gaze can go
# anywhere for minutes of rendering? Head-turn cells crossfaded read as
# jitter (rejected twice, 12-11 and 12-12); eyes jump anyway (saccades), so
# swapping whole eye cells is how eyes really move. Cells: a 3x3 gaze grid
# toward the form (screen right and down) and a blink on the anchor frame;
# plus "truth" cells, the same gaze rendered at other idle frames, to measure
# the error of carrying the anchor's cell to them. The (0, 0) cell is the
# anchor frame itself (it checks the region matches the full frame).
CONTACT_EYES_F = 149
CONTACT_EYES_CELLS = ([dict(set='gaze', gx=x, gy=y, f=CONTACT_EYES_F) for y in (0.0, -10.0, -20.0) for x in (0.0, 15.0, 30.0)]
                      + [dict(set='blink', gx=0.0, gy=0.0, f=CONTACT_EYES_F, phase=p) for p in (0.55, 1.0)]
                      + [dict(set='truth', gx=15.0, gy=-10.0, f=k) for k in (120, 180, 205)])
# Both eyes with their lids and brows: render px x 625-875, y 175-325 of the
# 1000x960 act frame (2560-wide units, x2.56; whole pixels).
REGION_CONTACT_EYES_LEAN = (1600, 448, 640, 384)


@clip('contact_eyes', len(CONTACT_EYES_CELLS), set='hero', props=_lean_card(), folds=True,
      region=REGION_CONTACT_EYES_LEAN, cells=CONTACT_EYES_CELLS)
def contact_eyes(f):
    c = CONTACT_EYES_CELLS[min(int(f), len(CONTACT_EYES_CELLS) - 1)]
    st = contact_idle_wide(c['f'])
    st['gaze'] = (float(c['gx']), float(c['gy']))
    st['look'] = 1.0
    st['blink'] = max(_lid(st['blink'], c['gy']), c.get('phase', 0.0))
    return st


# Review only: the rim's strength (x LEAN_RIM watts) on the idle's anchor
# and on the act's crouch and release (the rounds that chose it:
# build/review/contact/lit/probe).
RIM_PROBE = [
    ('idle', 149, {'rim': 0.6}),
    ('idle', 149, {'rim': LEAN_RIM_K}),
    ('idle', 149, {'rim': 1.2}),
    ('act', 50, {'rim': LEAN_RIM_K}),
    ('act', 84, {'rim': LEAN_RIM_K}),
]


@clip('contact_rim_probe', len(RIM_PROBE), set='hero', props=_lean_card(), paper=(0.71, 0.55), folds=True)
def contact_rim_probe(f):
    which, t, ks = RIM_PROBE[min(int(f), len(RIM_PROBE) - 1)]
    st = contact_idle_wide(t) if which == 'idle' else contact_act(t)
    st['lights'] = dict(st['lights'], **ks)
    return st


# The throw's faces up close (lit): the effort reads in the brows, the lids
# and the mouth, which the act's wide frame and clay (blank eyes) can't judge.
ACT_FACE_KEYS = ('show you', 'wind up', 'stride', 'release', 'follow through', 'recover')


# Review-only alternatives appended after the keys (the key's body, another face).
ACT_FACE_TRY = []


def _act_face_list():
    out = [k for k in ACT_KEYS if k['name'] in ACT_FACE_KEYS]
    for name, face in ACT_FACE_TRY:
        k = next((k for k in ACT_KEYS if k['name'] == name), None)
        if k:
            out.append(dict(k, face=face))
    return out


@clip('contact_act_face', max(1, len(_act_face_list())), set='hero', props=_lean_card(), paper=(0.71, 0.55), folds=True)
def contact_act_face(f):
    keys = _act_face_list()
    k = keys[min(int(f), len(keys) - 1)]
    st = act_state(k)
    st.pop('shift', None)
    st['cam'] = (tuple(k['head_c']), 7.5, LEAN_AZ, 3.0, 100.0, 5.6)
    return st


# The cloth and the shoes up close (folds.py): where the joints fold most and
# where parts press on each other. (act frame, joints to frame, distance,
# azimuth from the page camera's, elevation)
ACT_BODY_VIEWS = (
    (50, ('knee.L', 'knee.R', 'pelvis'), 7.0, 0.0, 6.0),           # the squat from the page: belly, thighs
    (50, ('knee.L', 'knee.R'), 6.0, 75.0, 6.0),                  # the squat from his side: backs of the knees, hip creases
    (50, ('ankle.L', 'ankle.R'), 4.2, 35.0, 12.0),               # the squat's feet: heel up, toe break, hems on the shoes
    (37, ('ankle.L', 'ankle.R'), 4.6, 70.0, 6.0),                # the walk's toe-off
    (172, ('ankle.L', 'ankle.R'), 3.8, 0.0, 14.0),               # the crossed ankles: shoe on shoe
    (172, ('elbow.L',), 4.2, 0.0, 4.0),                          # the lean's elbow on the card: the sleeve's crook
    (140, ('elbow.L', 'pelvis'), 6.0, 20.0, 6.0),                  # forearm on: the sleeve and the sweater's side
)


def _act_joint(fr, names):
    import sys, os
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim')
    if d not in sys.path:
        sys.path.insert(0, d)
    from rigfk import pose, joints_posed
    j = joints_posed(pose({b: tuple(v) for b, v in fr['rot'].items()}, {b: tuple(v) for b, v in fr['loc'].items()}))
    import numpy as np
    return tuple(float(x) for x in np.mean([j[n] for n in names], 0))


@clip('contact_act_body', max(1, len(ACT_BODY_VIEWS)), set='hero', props=_lean_card(), paper=(0.71, 0.55), folds=True)
def contact_act_body(f):
    n, names, dist, daz, el = ACT_BODY_VIEWS[min(int(f), len(ACT_BODY_VIEWS) - 1)]
    fr = ACT_FRAMES[min(n, len(ACT_FRAMES) - 1)]
    st = act_state(fr)
    st.pop('shift', None)
    tg = _act_joint(fr, names)
    st['cam'] = (tg, dist, LEAN_AZ + daz, el, 100.0, 8.0)
    st['focus'] = tg
    return st


# ------------------------------------------------------------------ Work
# Work: the Retail stage (plan "Character in every section", 2026-12-14/15).
# He leans on the roof of the brick building at the back right of the Retail
# diorama, from behind it, facing the page: the diorama's camera looks at the
# store's front faces from above and to the front right, so only the back
# sides let him face the viewer, and the building's roof is the one solid
# ledge there, with the entrance (the footfall line) just in front of it.
# While he is on the stage the diorama holds its home view (no chapter
# zooms, no drag, no parallax: the user's pick, 2026-12-15), so his frames
# line up with the live scene exactly.
#
# The store is in three.js metres, y up (public/3d/retail-analytics/
# scene.json); Blender's glTF import turns that into (x, -z, y), and the
# store is then scaled by WORK_K and moved by WORK_O into his world: the
# plinth stands on the floor he stands on (he is behind it like a kid behind
# a model railway on the floor; his legs show beside the building, so they
# must stand where the plinth does), and the roof's back edge is under his
# forearms. WORK_K sets how big he is beside the store, and so where the roof
# meets him: at 0.6 he is ~7.9 m of store (4.6 shoppers) and the roof is at
# his chest, where forearms rest with the head up. (At 0.5 the roof came to
# his waist and his head reached the top of a 1440x900 screen: clay gate 1.)
WORK_GLB = 'public/3d/retail-analytics/scene.glb'
WORK_K = 0.6
WORK_FLOOR = -4.211                                               # his soles (body.Z_SOLE)
WORK_PLINTH_BOTTOM3 = -0.76
WORK_ROOF3 = dict(x=(3.30, 5.65), z=(-3.75, -2.20), top=3.02)   # three.js: the brick building's roof
WORK_ROOF_BACK_Y = -0.30                                          # its back edge: just in front of his chest
WORK_O = (-WORK_K * 0.5 * (WORK_ROOF3['x'][0] + WORK_ROOF3['x'][1]),
          WORK_ROOF_BACK_Y - WORK_K * -WORK_ROOF3['z'][0],
          WORK_FLOOR - WORK_K * WORK_PLINTH_BOTTOM3)
WORK_ROOF_Z = WORK_O[2] + WORK_K * WORK_ROOF3['top']              # the roof's top in his world


def work_pt(p):
    """A three.js point of the store (x, y up, z) in his world."""
    x, y, z = p
    return (WORK_K * x + WORK_O[0], WORK_K * -z + WORK_O[1], WORK_K * y + WORK_O[2])


# The stage's home view (src/three/camera-rig.js fit() for the square stage
# canvas, insets 0.07 each side; checked against the page: the plinth's
# corners land within a pixel): target and distance in three.js metres, the
# view direction from scene.json. Blender's 36 mm sensor on a square frame:
# the 26 degree field is a 77.97 mm lens.
WORK_HOME3 = dict(target=(0.3390, 0.3037, 0.5007), dist=35.6763, dir=(0.4045, 0.5878, 0.7006), fov=26.0)


def _work_cam():
    dx, dy, dz = WORK_HOME3['dir']
    n = math.sqrt(dx * dx + dy * dy + dz * dz)
    bx, by, bz = dx / n, -dz / n, dy / n                  # (x, -z, y)
    el = math.degrees(math.asin(bz))
    az = math.degrees(math.atan2(bx, -by))
    lens = 18.0 / math.tan(math.radians(WORK_HOME3['fov'] / 2))
    return work_pt(WORK_HOME3['target']), WORK_HOME3['dist'] * WORK_K, az, el, lens


WORK_CAM = _work_cam()


WORK_TILES = 'scripts/blender/hero/anim/work_tiles.json'


# The store's own lamps (scripts/blender/scenes/retail-analytics.py lights(),
# which its lightmap was baked with), in his world: places through the store's
# mapping, watts times WORK_K squared, so a surface gets the light it gets in
# the store. Blender coordinates of the store: (x, -z, y) of the page's.
def _srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def _work_lamps():
    def at(p):
        x, y, z = p
        return work_pt((x, z, -y))
    k2 = WORK_K ** 2
    # The key as the store's floor gets it: the same direction and distance,
    # aimed at him. Left where it is it would be level with his face (he is
    # 7.9 m of store tall), flat and from the front, with his shadows falling
    # another way than the store's.
    d = [8.0 + 0.4, -7.0 - 0.3, 9.0 - 0.5]
    me = (0.0, -0.45, -0.9)
    lamps = [dict(name='key', loc=tuple(m + WORK_K * v for m, v in zip(me, d)), target=me, size=6.0 * WORK_K,
                  color=_srgb('#fff3e6'), watts=5200 * k2),
             dict(name='fill', loc=at((-7.5, -5.5, 4.5)), target=at((0, 0, 0.8)), size=5.5 * WORK_K,
                  color=_srgb('#d9e2ff'), watts=1300 * k2)]
    for i, (x, y, p) in enumerate(((-3.9, 1.9, 75), (-1.2, 1.9, 70), (-1.0, -0.2, 80), (1.0, -0.9, 80), (-3.2, -1.8, 80),
                                   (2.6, -2.6, 60), (0.65, 2.0, 45), (2.3, 2.0, 45), (2.6, 0.5, 60))):
        lamps.append(dict(name=f'track{i}', group='shop', loc=at((x, y, 2.75)), target=at((x, y, 0)), size=1.3 * WORK_K,
                          color=_srgb('#ffe9d2'), watts=p * k2))
    lamps.append(dict(name='street', group='shop', kind='point', loc=at((4.9, -0.8, 2.75)), size=0.08 * WORK_K,
                      color=_srgb('#ffcf8a'), watts=60 * k2))
    # The rim is the site's, not the store's: Contact's lilac light from behind
    # on the screen's left, drawing his hair against the dark page.
    a = math.radians(WORK_CAM[2])
    right, back = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    r = [0.55 * back[i] - 0.83 * right[i] for i in (0, 1)]
    lamps.append(dict(name='rim', loc=(7.0 * r[0], -0.2 + 7.0 * r[1], 3.2), target=(0.0, -0.2, -0.6), size=2.5,
                      color=(0.70, 0.58, 1.0), watts=800.0))
    return lamps


WORK_WORLD = dict(color=_srgb('#0f1016'), strength=0.3)
WORK_VIEW = 'Khronos PBR Neutral'         # the curve three.js draws the store with
# The balance, mixed from the lamps rendered one at a time (2026-12-16): at
# the store's own levels his face went flat and near white, so the key comes
# down, and what lights him from the shop floor goes up. (The rim at 1.8 dyed
# half his hair purple.)
WORK_LIGHTS = dict(key=0.7, fill=0.5, shop=1.6, world=1.6, rim=1.1)


def _work_store(cut=()):
    """The store itself as a set piece: every mesh of the diorama's scene.glb,
    scaled into his world (build_hero clip_props: a shadow catcher in a
    --catcher render, so it hides what of him is behind it and takes his
    shadow; a black matte in a --mask render), less the boxes in `cut`."""
    return [dict(name='work_store', glb=WORK_GLB, scale=WORK_K, offset=WORK_O, tiles=_work_tiles(), cut=cut),
            dict(name='work_archway', holdout=_work_archway())]


def _work_archway():
    """His leg seen through the brick building's passage covered a figure's
    label on the page, and read as a pillar: a cut-out across the building's
    back wall, plinth to roof. Every line of sight that crosses it has come
    through the building, so the leg beside the building stays."""
    (x0, x1), z, top = WORK_ROOF3['x'], WORK_ROOF3['z'][0], WORK_ROOF3['top'] - 0.02
    return [work_pt(q) for q in ((x0, 0.0, z), (x1, 0.0, z), (x1, top, z), (x0, top, z))]


def _work_tiles():
    """Each shared tile's mean colour, as the page draws it (times two)."""
    import json, os
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    try:
        return {k: tuple(v) for k, v in json.load(open(os.path.join(root, WORK_TILES), encoding='utf-8')).items()}
    except OSError:
        return {}


def _work_lean():
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', 'work_lean.json')
    try:
        return json.load(open(f, encoding='utf-8'))
    except OSError:
        return {'poses': [dict(name='rest', rot={}, loc={})]}


WORK_LEAN = _work_lean()


def work_state(p):
    st = dict(pose={b: tuple(v) for b, v in p['rot'].items()}, loc={b: tuple(v) for b, v in p['loc'].items()},
              blink=p.get('blink', 0.12), look=1.0, face=dict(p.get('face') or REST_FACE), gaze=(0.0, 0.0),
              hand_R=p.get('hand_R', 'fist'),
              lights=dict(WORK_LIGHTS))
    if p.get('gaze_at'):
        st['gaze_at'] = tuple(p['gaze_at'])
    tg, dist, az, el, lens = WORK_CAM
    st['cam'] = (tg, dist, az, el, lens * WORK_FRAME['res'][0] / WORK_FRAME['res'][1], 64.0)
    st['shift'] = WORK_FRAME['shift']
    st['focus'] = (0.0, -0.3, -0.6)
    return st


# His frame: the canvas square plus headroom above it (he may rise past the
# canvas's top edge on the page): the same camera, the lens shortened by the
# height ratio (36 mm is the long side) and the view slid up, so the square
# is exactly the bottom res[0] x res[0] of the frame.
WORK_FRAME = dict(res=(1024, 1280), shift=(0.0, 0.5 * (1280 - 1024) / 1280))


# Judging views: the page camera, then from his left and from the front.
WORK_VIEWS = (('page', None), ('side', (-90.0, 6.0, 9.0)), ('front', (0.0, 12.0, 11.0)))


WORK_SET = dict(set='hero', props=_work_store(), folds=True, lamps=_work_lamps(), world=WORK_WORLD, view=WORK_VIEW)


@clip('work_lean', max(1, len(WORK_LEAN['poses'])) * len(WORK_VIEWS), **WORK_SET)
def work_lean(f):
    """The Work lean's candidate poses (anim/solve_work_lean.py), each from
    the page camera and from round about."""
    f = int(f)
    p = WORK_LEAN['poses'][min(f // len(WORK_VIEWS), len(WORK_LEAN['poses']) - 1)]
    st = work_state(p)
    _, v = WORK_VIEWS[f % len(WORK_VIEWS)]
    if v:
        az, el, dist = v
        st['cam'] = ((0.0, -0.4, -1.6), dist, az, el, 60.0, 64.0)
        st['shift'] = (0.0, 0.0)
    return st


# Each lamp group alone, for two looks (--exr 1): light adds up, so any
# balance of them can be mixed from these in seconds.
WORK_GROUPS = ('key', 'fill', 'shop', 'rim')


@clip('work_light_groups', 2 * len(WORK_GROUPS), **WORK_SET)
def work_light_groups(f):
    f = int(f)
    poses = WORK_LEAN['poses']
    st = work_state(poses[0 if f < len(WORK_GROUPS) else -1])
    on = WORK_GROUPS[f % len(WORK_GROUPS)]
    st['lights'] = {k: 1.0 if k == on or (k == 'world' and on == 'shop') else 0.0 for k in WORK_LIGHTS}
    return st


def _work_test():
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', 'work_test.json')
    try:
        return json.load(open(f, encoding='utf-8'))['poses']
    except OSError:
        return []


WORK_TEST = _work_test()


@clip('work_test', max(1, len(WORK_TEST)), **WORK_SET)
def work_test(f):
    """Whatever poses anim/work_test.json holds, from the page camera."""
    return work_state((WORK_TEST or WORK_LEAN['poses'])[int(f)])


# The Work idle (anim/solve_work_idle.py): bouts end to end, each starting and
# ending on the hub (the lean's 'watch', breath out), so the page chains them
# in any order.
def _work_idle():
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', 'work_idle.json')
    try:
        return json.load(open(f, encoding='utf-8'))
    except OSError:
        return {'bouts': {}, 'frames': []}


WORK_IDLE = _work_idle()


# The idle's frame: the lean's, 128 px wider on the right (turned to the door
# his hair ran off it), so the canvas square is its bottom left 1024 px. He
# fills a seventh of it: `crop` (px of `of`, from the top left) is all that is
# rendered, with room round him for his shadow.
WORK_WIDE = dict(res=(1152, 1280), shift=(0.5 * (1152 - 1024) / 1280, WORK_FRAME['shift'][1]))
WORK_CROP = dict(of=WORK_WIDE['res'], box=(712, 184, 392, 616))


@clip('work_idle', max(1, len(WORK_IDLE['frames'])), crop=WORK_CROP, **WORK_SET)
def work_idle(f):
    fr = WORK_IDLE['frames']
    st = work_state(fr[int(f) % len(fr)] if fr else WORK_LEAN['poses'][0])
    st['shift'] = WORK_WIDE['shift']
    return st


# The Work act (anim/solve_work_act.py, inbetween_work_act.py, export_work_act.py):
# two fingers of his right hand walk into the store as a tiny person and dance
# on the counting line. First and last frames are the idle's hub.
def _work_act():
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', 'work_act.json')
    try:
        return json.load(open(f, encoding='utf-8'))
    except OSError:
        return {'frames': []}


WORK_ACT = _work_act()
# The entrance's dome camera hangs nearer to the page's camera than his
# knuckles and showed through his hand as an eye stuck on it: it is left out
# of the store here, so his hand covers it.
WORK_DOME3 = (3.06, 2.30, -0.10)


def _dome_box(r=0.075, up=0.6, down=0.06):
    x, y, z = work_pt(WORK_DOME3)
    return (x - r, y - r, z - down), (x + r, y + r, z + up)


# Two ceiling lamps are beside his arm when he reaches in, one over the door
# and one at his elbow: they burnt his sleeve white up to a hard line, and his
# arm kept their light off half the floor. They go down as he comes in and up
# again as he leaves.
WORK_DOOR_LAMPS = ('track7', 'track8')


def _act_lamps():
    return [dict(l, group='door') if l['name'] in WORK_DOOR_LAMPS else l for l in _work_lamps()]


def _reach(f, a=50, b=66, c=207, d=223):
    return smooth((f - a) / (b - a)) * (1.0 - smooth((f - c) / (d - c)))


WORK_ACT_CROP = dict(of=WORK_WIDE['res'], box=(500, 184, 604, 768))      # the hand reaches left over the store, its shadow falls below


@clip('work_act', max(1, len(WORK_ACT['frames'])), crop=WORK_ACT_CROP, **dict(WORK_SET, props=_work_store((_dome_box(),)), lamps=_act_lamps()))
def work_act(f):
    fr = WORK_ACT['frames']
    st = work_state(fr[int(f) % len(fr)] if fr else WORK_LEAN['poses'][0])
    st['shift'] = WORK_WIDE['shift']
    st['lights']['door'] = WORK_LIGHTS['shop'] * (1.0 - _reach(int(f)))
    return st


# ----------------------------------------------------------------- about
# The About act (anim/solve_about_act.py, inbetween_about_act.py) and its
# idles (solve_about_idle.py): "system," hangs crooked in the headline; he
# lifts it straight and leans on it. The word is the page's own text, so it is
# in the render only to shade him and to take his shadow (build_hero
# word_prop), and each frame comes twice: the whole of him, which the page
# puts under the headline, and what of him is nearer the viewer than the
# letters (his fingers over their front), which goes over it (front_pass).
def _about(name):
    import json, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', name)
    try:
        return json.load(open(f, encoding='utf-8'))
    except OSError:
        return {}


# His measures against the headline (anim/about_act_rig.py, which has them in
# numpy): his units to an em; the word's baseline; the nail it hangs on.
ABOUT_EM = 1.0 / 0.90
ABOUT_BASE_Z = -4.211 + (2 * 0.94 + 0.15) * ABOUT_EM
ABOUT_NAIL = (0.20, 0.30)
ABOUT_WORD = dict(name='about_word', word='scripts/blender/hero/anim/about_word_outline.json', em=ABOUT_EM, nail=ABOUT_NAIL, depth=0.05,
                  at=((ABOUT_NAIL[0] - 2.585) * ABOUT_EM, 0.0, ABOUT_BASE_Z + ABOUT_NAIL[1] * ABOUT_EM))
# The page's view of him (anim/about_on_page.py): a 1024 px square 6.3 of his
# units wide, with headroom above it, so the square is the frame's bottom.
ABOUT_CAM = dict(target=(1.0, 0.0, ABOUT_BASE_Z), dist=17.5, az=0.0, el=2.0, lens=100.0)
ABOUT_FRAME = dict(res=(1024, 1152), shift=(0.0, 0.5 * (1152 - 1024) / 1152))
ABOUT_CROP = dict(of=ABOUT_FRAME['res'], box=(160, 40, 760, 1040))
ABOUT_FRONT = dict(cut=[(-30.0, 0.0, -30.0), (30.0, 0.0, -30.0), (30.0, 0.0, 30.0), (-30.0, 0.0, 30.0)], box=(20, 440, 440, 360))
# His lamps: the look's own colours (build_hero build_look: a warm key, a
# blue-violet fill, a lilac rim) and distances, but standing round where he
# stands here, and the key on the word's side: he spends the act turned to it,
# and with the key across from it his face was in the dark.
ABOUT_AT = (1.5, -0.10, -1.55)


def _about_lamps(which=None):
    x, y, z = ABOUT_AT
    k = 2.2
    L = dict(key=((-3.4, -4.2, 2.4), 2.0, (1.0, 0.56, 0.34), 700), key_low=((-2.6, -4.9, 1.1), 2.0, (1.0, 0.56, 0.34), 700), key_far=((3.4, -4.2, 2.4), 2.0, (1.0, 0.56, 0.34), 700),
             fill=((4.2, -3.0, 0.2), 3.5, (0.30, 0.32, 1.0), 450), fill_word=((-4.2, -3.0, 0.2), 3.5, (0.30, 0.32, 1.0), 450),
             rim=((2.4, 3.4, 2.8), 1.8, (0.95, 0.40, 1.0), 650), rim_word=((-2.4, 3.4, 2.8), 1.8, (0.95, 0.40, 1.0), 650))
    return [dict(name=f'about_{n}', group=n, loc=(x + k * p[0], k * p[1], k * p[2]), target=ABOUT_AT, size=size * k, color=col, watts=w * 2.6) for n, (p, size, col, w) in L.items() if which is None or n in which]


# (balance mixed from about_light_groups against Contact's look, 2026-12-18)
ABOUT_LIGHTS = dict(key_low=1.15, key_far=0.3, fill=1.0, fill_word=1.1, rim=1.8, rim_word=1.3, world=1.2)
ABOUT_SET = dict(set='hero', props=[ABOUT_WORD], folds=True, collar=1.0, crop=ABOUT_CROP, front=ABOUT_FRONT, floor_seen=False,
                 lamps=_about_lamps(ABOUT_LIGHTS), world=dict(color=(0.022, 0.016, 0.050), strength=1.0))


def about_state(fr):
    c, r = ABOUT_CAM, ABOUT_FRAME['res']
    return dict(pose={b: tuple(v) for b, v in fr['rot'].items()}, loc={b: tuple(v) for b, v in fr['loc'].items()}, blink=fr['blink'], look=1.0,
                face=dict(fr['face']), gaze=(0.0, 0.0), gaze_at=tuple(fr['gaze_at']), hand_R=fr['hand_R'], hand_L=fr['hand_L'], word=fr['word'],
                lights=dict(ABOUT_LIGHTS), cam=(c['target'], c['dist'], c['az'], c['el'], c['lens'] * r[0] / r[1], 64.0), shift=ABOUT_FRAME['shift'],
                focus=(1.2, -0.3, -0.6))


ABOUT_ACT = _about('about_act.json').get('frames', [])
ABOUT_MOVES = _about('about_idle.json').get('moves', {})
ABOUT_IDLE = [fr for m in ABOUT_MOVES.values() for fr in m['frames']]
_REST_FR = dict(rot={}, loc={}, blink=0.12, face={}, gaze_at=(0.0, -17.0, 0.0), hand_R='fist', hand_L='fist', word=0.0)


@clip('about_act', max(1, len(ABOUT_ACT)), **ABOUT_SET)
def about_act(f):
    return about_state((ABOUT_ACT or [_REST_FR])[int(f)])


@clip('about_idle', max(1, len(ABOUT_IDLE)), **ABOUT_SET)
def about_idle(f):
    return about_state((ABOUT_IDLE or [_REST_FR])[int(f)])


# Chosen frames of the act and the idles, to judge the light before the long
# renders: (which, frame).
ABOUT_TEST = [('act', 0), ('act', 27), ('act', 80), ('act', 100), ('act', 155), ('act', 222), ('pat', 35), ('cards', 60)]


@clip('about_test', len(ABOUT_TEST), **ABOUT_SET)
def about_test(f):
    which, t = ABOUT_TEST[int(f)]
    src = ABOUT_ACT if which == 'act' else ABOUT_MOVES.get(which, {}).get('frames', [])
    return about_state(src[min(t, len(src) - 1)] if src else _REST_FR)


# Each lamp alone (--exr 1), on three of the poses: light adds up, so any
# balance can be mixed from these in seconds.
ABOUT_GROUPS = ('key', 'key_low', 'key_far', 'fill', 'fill_word', 'rim', 'rim_word', 'world')
ABOUT_GROUP_AT = (0, 100, 222)


@clip('about_light_groups', len(ABOUT_GROUPS) * len(ABOUT_GROUP_AT), **{**ABOUT_SET, 'lamps': _about_lamps(), 'front': None})
def about_light_groups(f):
    f = int(f)
    st = about_state((ABOUT_ACT or [_REST_FR] * 223)[ABOUT_GROUP_AT[f // len(ABOUT_GROUPS)]])
    st['lights'] = {g: 1.0 if i == f % len(ABOUT_GROUPS) else 0.0 for i, g in enumerate(ABOUT_GROUPS)}
    return st
