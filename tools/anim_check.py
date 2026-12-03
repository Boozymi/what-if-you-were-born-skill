"""anim_check.py - finds shots that are cut while something is still being drawn (for example a word that is typed only up
to "Who n" when the next picture comes). For every shot in cues.json it compares the
rendered frames in the last 0.4 s before the cut: the camera drifts slowly and evenly, but typing, writing, a label pop
or an arrow that is still running makes the picture jump. A shot whose last frames change much more than its own middle
is listed. Usage: python anim_check.py <frames folder with cues.json> [hold s = 0.4]
"""
import os, sys, json
sys.path.insert(0, os.environ.get('PYLIB', 'lib'))
import numpy as np  # noqa: E402
import subprocess  # noqa: E402

d = sys.argv[1]
HOLD = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4
C = json.load(open(os.path.join(d, 'cues.json'), encoding='utf-8'))
FF = os.environ.get('FFMPEG', 'ffmpeg')
raw = subprocess.run([FF, '-v', 'error', '-framerate', '30', '-i', os.path.join(d, '%05d.jpg'), '-vf', 'scale=240:135,format=gray', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
V = np.frombuffer(raw, np.uint8).reshape(-1, 135, 240).astype(np.float32) / 255
def img(f):
    return V[f] if 0 <= f < len(V) else None
# local change: the biggest 16 x 15 px block difference (camera drift changes every block a little, a typed letter, a pop or an
# arrow changes one block a lot)
def diff(a, b):
    A, B = img(a), img(b)
    if A is None or B is None: return None
    D = np.abs(A - B)[:135, :240].reshape(9, 15, 15, 16).mean(axis=(1, 3))
    return float(D.max())
END = round(C['card']['start'] * 30) if C.get('card') else None
bad = []
for s in C['shots']:
    a, b = round(s['start'] * 30), round(s['end'] * 30)
    if b - a < 15: continue
    h = round(HOLD * 30)
    # the last 5 frames before a cut belong to the transition (whip, push, the fade into the card): left out
    x = 8 if END is not None and b == END else 5          # the fade into the chapter card takes 7 frames
    tail = [(f, diff(f, f + 1)) for f in range(max(a + 2, b - h - x), b - x)]
    body = [diff(f, f + 1) for f in range(a + 2, b - x)]
    tail = [(f, x) for f, x in tail if x is not None]; body = [x for x in body if x is not None]
    if not tail or not body: continue
    f_max, t = max(tail, key=lambda p: p[1]); m = float(np.median(body))
    # flagged: a jump that stands out from the shot (a pop, an arrow), or anything still moving at the end of a short shot
    # (under 1 s its own middle is the same animation, e.g. typing that runs until the cut)
    if t > 0.06 and (t > 2.5 * max(m, 0.01) or (b - a) < 30):
        bad.append((s['shot'], s.get('cue'), s['end'], t, m, f_max / 30))
print(f"{len(C['shots'])} shots checked, the {HOLD:.1f} s before every cut (transition frames left out)")
for n, cue, end, t, m, at in bad:
    print(f"  shot {n:2d} ({cue}): something still appears {end - at:.2f} s before the cut at {end:.2f} s (local jump {t:.3f}, shot median {m:.3f})")
if not bad: print('  nothing still appears in the last 0.4 s of any shot')
