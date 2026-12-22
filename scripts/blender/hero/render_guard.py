"""Run a long render and look at every frame as it lands.

On 2026-12-18 one Blender run, 365 frames in, went on rendering with the
hands' skin lost: solid black hands, and nothing in the log said so.
A fresh start renders the same frame properly. So: launch Blender, test each
new frame for a solid black patch, and when one turns up stop Blender, put
the bad frame aside and start again (--skip 1 keeps the finished ones).

    python render_guard.py <dir of the frames> <frames wanted> <aside dir> [--limit 3000] [--ext png] -- <blender> <arguments ...>

--where   a JSON file {"f_0001": [[left, top, width, height], ...]}: look only there (his eyes and hands:
          deep in his hair a healthy frame can be as black as a small fault).
--limit   pixels of solid black (a 9 px square fits) that make a frame bad.
          About: good frames 0-1821, black hands 4557 and more.
"""
import glob, json, os, shutil, subprocess, sys, time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from PIL import Image, ImageFilter


def solid_black(path, where=None):
    """`where`: boxes (left, top, width, height, px of the picture) to look in; without them, all of it."""
    a = np.asarray(Image.open(path).convert('RGBA'))
    m = ((a[..., 3] >= 250) & (a[..., :3].max(-1) <= 2)).astype(np.uint8) * 255
    k = np.asarray(Image.fromarray(m).filter(ImageFilter.MinFilter(9))) > 0
    if where is not None:
        on = np.zeros(k.shape, bool)
        for x, y, w, h in where:
            on[max(0, y):max(0, y + h), max(0, x):max(0, x + w)] = True
        k = k & on
    return int(k.sum())


def say(*s):
    print(time.strftime('%H:%M'), *s, flush=True)


def main():
    argv = sys.argv[1:]
    cut = argv.index('--')
    own, cmd = argv[:cut], argv[cut + 1:]
    opt = {own[i][2:]: own[i + 1] for i in range(len(own) - 1) if own[i].startswith('--')}
    src, want, aside = own[0], int(own[1]), own[2]
    limit, ext, log = int(opt.get('limit', 3000)), opt.get('ext', 'png'), opt['log']
    os.makedirs(aside, exist_ok=True)
    where = json.load(open(opt['where'])) if 'where' in opt else {}
    frames = lambda: sorted(glob.glob(f'{src}/f_*.{ext}'))
    seen, before_bad = {}, {}

    def test(blender=None):
        """New frames that are finished; the bad ones are put aside. -> how many were bad"""
        bad, new = [], []
        for p in frames():
            if p in seen:
                continue
            try:
                k = solid_black(p, where.get(os.path.splitext(os.path.basename(p))[0]))
            except Exception as e:      # still being written
                if blender is not None and blender.poll() is None:
                    continue
                say('unreadable', os.path.basename(p), e)
                k = limit + 1
            if k > limit and p in before_bad and abs(k - before_bad[p]) < 0.1 * k:
                say('as before from a fresh start, so it is meant:', os.path.basename(p), k)
                seen[p] = k
            elif k > limit:
                bad.append((p, k))
                before_bad[p] = k
            else:
                seen[p] = k
                new.append(p)
        if bad and blender is not None and blender.poll() is None:
            blender.kill()
            blender.wait()
            time.sleep(3)
            # and whatever that Blender drew after it, good or not
            first, named = bad[0][0], [b[0] for b in bad]
            bad += [(p, -1) for p in frames() if p > first and p not in named and (p not in seen or p in new)]
            for p, _ in bad:
                seen.pop(p, None)
        for p, k in bad:
            for q in (p, os.path.join(src, os.path.basename(p).replace('f_', 'front_', 1))):
                if os.path.exists(q):
                    shutil.move(q, os.path.join(aside, f'{int(time.time())}_{os.path.basename(q)}'))
        if bad:
            say('BAD', [(os.path.basename(p), k) for p, k in bad])
        return len(bad)

    if test():
        say('bad frames were already on disk: put aside')
    stuck = 0
    for launch in range(1, 41):
        before = len(frames())
        if before >= want:
            say('LIT DONE', before, 'frames; most solid black in one', max(seen.values()))
            return 0
        say(f'launch {launch}: {before} of {want} frames')
        with open(log, 'a') as out:
            b = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT)
            n_bad = 0
            while b.poll() is None:
                time.sleep(10)
                n_bad = test(b)
                if n_bad:
                    break
            code = b.wait()
        n_bad += test()
        after = len(frames())
        say(f'launch {launch} ended ({"stopped: bad frame" if n_bad else f"exit {code}"}): {after} frames')
        stuck = stuck + 1 if after <= before else 0
        if stuck >= 4:
            say('LIT FAILED: no new frame in 4 launches')
            return 1
    say('LIT FAILED: out of launches')
    return 1


sys.exit(main())
