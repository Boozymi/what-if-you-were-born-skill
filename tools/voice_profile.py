"""voice_profile.py - how a narrator speaks, in numbers: tempo, pauses and melody.

For each audio file (or the first --seconds of it) it transcribes with faster-whisper (word timings) and measures:
  - tempo: words per second of speaking time (pauses over 0.25 s left out) and words per second overall
  - pauses: after a sentence (. ? !), after a comma, and inside a phrase - median and p90 in seconds
  - melody: median pitch (f0) and its range p10-p90 in semitones (a flat, read-out voice has a small range)
Run it on a reference video's narration and on your own takes: a voice that reads flat (a few semitones of range where the
reference has ~11) or sits clearly lower sounds bored next to it, even at the right tempo.
Usage: python tools/voice_profile.py [--seconds 240] <audio> [<audio> ...]
"""
import os
import subprocess
import sys

if os.environ.get('PYLIB'):
    sys.path.insert(0, os.environ['PYLIB'])
import numpy as np  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402

FF = os.environ.get('FFMPEG', 'ffmpeg')
SR = 16000
a = sys.argv[1:]
secs = None
if '--seconds' in a:
    i = a.index('--seconds')
    secs = a[i + 1]
    a = a[:i] + a[i + 2:]


def f0_track(x):
    hop, n, out = 160, 640, []
    for i in range(0, len(x) - n, hop * 2):
        fr = x[i:i + n] * np.hanning(n)
        if np.sqrt((fr ** 2).mean()) < 0.02:
            continue
        ac = np.correlate(fr, fr, 'full')[n - 1:]
        lo, hi = SR // 300, SR // 70
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.35 * ac[0]:
            out.append(SR / k)
    return np.array(out)


model = WhisperModel('small', device='cpu', compute_type='int8')
for path in a:
    cmd = [FF, '-v', 'error'] + (['-t', secs] if secs else []) + ['-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    segs, _ = model.transcribe(x, language=os.environ.get('WHISPER_LANG', 'en'), word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
    ws = [w for s in segs for w in (s.words or [])]
    gaps = {'sentence': [], 'comma': [], 'phrase': []}
    for w, nx in zip(ws, ws[1:]):
        g = nx.start - w.end
        t = w.word.strip()
        gaps['sentence' if t.endswith(('.', '?', '!')) else 'comma' if t.endswith((',', ';', ':')) else 'phrase'].append(g)
    allg = [nx.start - w.end for w, nx in zip(ws, ws[1:])]
    span = ws[-1].end - ws[0].start
    talk = span - sum(g for g in allg if g > 0.25)
    f0 = f0_track(x)
    st = 12 * np.log2(f0 / np.median(f0)) if len(f0) else np.array([0])
    q = lambda v, p: float(np.percentile(v, p)) if v else 0.0
    print(f'== {os.path.basename(path)}  ({span:.0f} s, {len(ws)} words)')
    print(f'   tempo   {len(ws) / talk:.2f} w/s while talking, {len(ws) / span:.2f} w/s overall')
    for k, v in gaps.items():
        print(f'   pause after {k:9s} median {q(v, 50):.2f} s   p90 {q(v, 90):.2f} s   ({len(v)})')
    print(f'   melody  f0 {np.median(f0) if len(f0) else 0:.0f} Hz, range p10-p90 {q(list(st), 90) - q(list(st), 10):.1f} semitones')
