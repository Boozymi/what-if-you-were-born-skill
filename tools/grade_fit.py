"""grade_fit.py - tune the colour grade of your frames against a reference video.

The grade is an SVG filter over every frame: one curve per channel (feFuncR/G/B) and then feColorMatrix type="saturate",
both in sRGB. This script simulates that filter on sample frames, so the parameters can be searched without rendering again.

  target <video> <out.json> [--n 200]               sample n frames evenly from the video and store their statistics
  fit <frames folder> <target.json> [--neutral] [--gamma-only]
                                                    search the grade so your frames match the target
  show <frames folder> [r g b sat]                  statistics of your frames, optionally with a grade applied

--neutral (recommended): one gamma for all three channels, warmth only from a small highlight tint. Matching a reference
channel by channel copies its warm content (fire, wood, dusk) into your neutrals: skin turns orange, white walls olive and
blue nights purple.
--gamma-only: no contrast and no tints – the result (r g b sat) goes straight into the grade of lib/scene.js
(feFuncR/G/B type="gamma" + saturate). Without it the result also has contrast and a split tone (shadows cool, highlights
warm), which needs a curve filter (feFuncR/G/B type="table", see tables() below).

Statistics use the formulas of tools/measure_video.py (320x180, every 2nd pixel, luma 0.299R+0.587G+0.114B,
saturation (max-min)/max) plus the luma spread (p10/p50/p90) and the colour cast of shadows and highlights.
Pure black frames (chapter cards, fades) are left out on both sides.
Needs numpy (installed, or PYLIB = a folder with numpy) and ffmpeg/ffprobe on the PATH (or set FFMPEG and FFPROBE).
"""
import json
import os
import subprocess
import sys

if os.environ.get('PYLIB'):
    sys.path.insert(0, os.environ['PYLIB'])
import numpy as np  # noqa: E402

FF = os.environ.get('FFMPEG', 'ffmpeg')
FP = os.environ.get('FFPROBE') or os.path.join(os.path.dirname(FF), os.path.basename(FF).replace('ffmpeg', 'ffprobe'))
W, H = 320, 180


def load_video(path, n):
    dur = float(subprocess.run([FP, '-v', 'error', '-show_entries', 'format=duration',
                                '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip())
    step = (dur - 6) / n
    raw = subprocess.run([FF, '-v', 'error', '-ss', '3', '-i', path, '-vf', f'fps=1/{step:.4f},scale={W}:{H}:flags=area,format=rgb24',
                          '-frames:v', str(n), '-f', 'rawvideo', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def load_folder(folder):
    files = sorted(f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.png')))
    out = []
    for name in files:
        raw = subprocess.run([FF, '-v', 'error', '-i', os.path.join(folder, name), '-vf', f'scale={W}:{H}:flags=area,format=rgb24',
                              '-f', 'rawvideo', '-'], capture_output=True).stdout
        out.append(np.frombuffer(raw, np.uint8).reshape(H, W, 3))
    return np.stack(out)


def prep(frames):
    """every 2nd pixel, float 0..1, without pure black frames"""
    f = frames[:, ::2, ::2].astype(np.float32) / 255
    l = 0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]
    return f[l.mean((1, 2)) > 0.03]


COOL, WARM = (-0.8, 0.5, 1.0), (1.0, 0.4, -1.0)   # shadow tint towards teal-navy, highlight tint towards amber


def tables(r, g, b, c=1.0, cool=0.0, warm=0.0, n=33):
    """one curve per channel as a 33-point table for feFuncR/G/B type="table":
    gamma, contrast around 0.4, then a split tone (cool weighs on the shadows, warm on the highlights)"""
    x = np.linspace(0, 1, n)
    s, h = 6.75 * x * (1 - x) ** 2, 6.75 * x ** 2 * (1 - x)
    return [np.clip((x ** gm - 0.4) * c + 0.4 + cool * COOL[i] * s + warm * WARM[i] * h, 0, 1) for i, gm in enumerate((r, g, b))]


def grade(f, r, g, b, s, c=1.0, cool=0.0, warm=0.0):
    """the SVG grade filter: the curve tables, then the saturate matrix (SVG 1.1)"""
    T = tables(r, g, b, c, cool, warm)
    xs = np.linspace(0, 1, len(T[0]))
    x = np.stack([np.interp(f[..., i], xs, T[i]) for i in range(3)], -1).astype(np.float32)
    m = np.array([[0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s],
                  [0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s],
                  [0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s]], np.float32)
    return np.clip(x @ m.T, 0, 1)


def stats(f):
    l = 0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]
    mx, mn = f.max(-1), f.min(-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    sh, hi = l < 0.2, l > 0.6
    warm = f[..., 0] - f[..., 2]                       # red minus blue: + warm, - cool
    tint = f[..., 1] - (f[..., 0] + f[..., 2]) / 2     # green minus magenta
    p = np.percentile(l, [10, 50, 90])
    return {
        'frames': int(f.shape[0]), 'luma': float(l.mean()), 'sat': float(sat.mean()),
        'p10': float(p[0]), 'p50': float(p[1]), 'p90': float(p[2]), 'dark': float((l < 0.06).mean()),
        'warm_sh': float(warm[sh].mean()) if sh.any() else 0.0, 'warm_hi': float(warm[hi].mean()) if hi.any() else 0.0,
        'tint_sh': float(tint[sh].mean()) if sh.any() else 0.0, 'sat_mid': float(sat[(l > 0.2) & (l < 0.6)].mean()),
        'tint': float(tint.mean()),
    }


# shadow warmth counts less: night scenes are meant to stay blue (warm lamp against blue night).
# The green-magenta balance counts more: a warm grade over blue nights turns them purple; good nights are navy/teal.
WEIGHT = {'luma': 6, 'sat': 4, 'p10': 1.5, 'p50': 2, 'p90': 1.5, 'dark': 1, 'warm_sh': 0.5, 'warm_hi': 1, 'tint_sh': 4, 'tint': 4, 'sat_mid': 2}


def loss(s, t):
    return sum(w * (s[k] - t[k]) ** 2 for k, w in WEIGHT.items())


def fmt(s):
    return ' '.join(f'{k} {s[k]:+.3f}' if k.startswith(('warm', 'tint')) else f'{k} {s[k]:.3f}' for k in ['luma', 'sat', 'sat_mid', 'p10', 'p50', 'p90', 'dark', 'warm_sh', 'warm_hi', 'tint_sh', 'tint'] if k in s)


def fit(f, t, neutral=False, gamma_only=False):
    """neutral: one gamma for all three channels (greys stay grey, skin stays fair), warmth only from a small highlight
    tint. Matching a reference channel by channel copies its warm content (fire, wood, dusk) into your neutrals: skin
    turns orange and white walls olive. gamma_only: contrast stays 1 and there are no tints (for lib/scene.js)."""
    p = [1.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0]
    lo, hi = [0.6, 0.6, 0.6, 0.6, 0.8, 0.0, 0.0], [2.2, 2.2, 2.2, 1.2, 1.4, 0.12, 0.02 if neutral else 0.035]
    if gamma_only:
        hi[4], lo[4], hi[5], hi[6] = 1.0, 1.0, 0.0, 0.0
    best = loss(stats(grade(f, *p)), t)
    for step in (0.2, 0.1, 0.05, 0.025):
        improved = True
        while improved:
            improved = False
            for i in range(7):
                if neutral and i in (1, 2):
                    continue
                for d in (step, -step):
                    if i >= 5:
                        d = d / 8            # tints move in small steps (0.025 .. 0.003)
                    q = p.copy(); q[i] = min(hi[i], max(lo[i], q[i] + d))
                    if neutral and i == 0:
                        q[1] = q[2] = q[0]
                    v = loss(stats(grade(f, *q)), t)
                    if v < best - 1e-7:
                        best, p, improved = v, q, True
    return p, best


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'target':
        n = int(sys.argv[sys.argv.index('--n') + 1]) if '--n' in sys.argv else 200
        f = prep(load_video(sys.argv[2], n))
        s = stats(f)
        json.dump(s, open(sys.argv[3], 'w'), indent=1)
        print('target', fmt(s))
    elif cmd == 'show':
        f = prep(load_folder(sys.argv[2]))
        g = [float(x) for x in sys.argv[3:]] if len(sys.argv) >= 7 else [1, 1, 1, 1]
        print('ours  ', fmt(stats(grade(f, *g))))
    elif cmd == 'fit':
        f = prep(load_folder(sys.argv[2]))
        t = json.load(open(sys.argv[3]))
        print('target', fmt(t))
        print('raw   ', fmt(stats(f)))
        p, v = fit(f, t, neutral='--neutral' in sys.argv, gamma_only='--gamma-only' in sys.argv)
        print('graded', fmt(stats(grade(f, *p))))
        print(f'grade r {p[0]:.3f} g {p[1]:.3f} b {p[2]:.3f} sat {p[3]:.3f} con {p[4]:.3f} cool {p[5]:.4f} warm {p[6]:.4f}  (loss {v:.5f})')
