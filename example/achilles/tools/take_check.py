"""take_check.py - compare narrator takes before choosing one: pace, pauses, level, pitch and how exactly the text was read.

For every voice/takes/<piece>_<x>.mp3 it transcribes the take (faster-whisper, word timings) and prints one line:
words per second, the longest gap between two words, all pauses together, level, median pitch (f0), and how well the
transcript matches the script text (1.000 = every word), plus the words that differ (often just Whisper spellings of
names - listen to those spots).
Usage: python tools/take_check.py [voice/takes] [episode.json]   ->  writes voice/takes/take_check.txt
"""
import difflib
import json
import os
import re
import subprocess
import sys

if os.environ.get('PYLIB'):
    sys.path.insert(0, os.environ['PYLIB'])
import numpy as np  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402

FF = os.environ.get('FFMPEG', 'ffmpeg')
TAKES = sys.argv[1] if len(sys.argv) > 1 else 'voice/takes'
EP = json.load(open(sys.argv[2] if len(sys.argv) > 2 else 'episode.json', encoding='utf-8'))
TEXT = {p['id']: open(os.path.join('voice', p['text']), encoding='utf-8').read() for p in EP['pieces']}
SR = 16000


def norm(t):
    return [w for w in re.sub(r"[^a-z0-9' ]", ' ', t.lower().replace('-', ' ')).split() if w]


def f0_median(x):
    hop, n, out = 160, 640, []
    for i in range(0, len(x) - n, hop * 4):
        fr = x[i:i + n] * np.hanning(n)
        if np.sqrt((fr ** 2).mean()) < 0.02:
            continue
        ac = np.correlate(fr, fr, 'full')[n - 1:]
        lo, hi = SR // 300, SR // 70
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.3 * ac[0]:
            out.append(SR / k)
    return float(np.median(out)) if out else 0.0


model = WhisperModel('small', device='cpu', compute_type='int8')
lines = []
for f in sorted(os.listdir(TAKES)):
    m = re.match(r'(.+)_([a-z])\.mp3$', f)
    if not m or m.group(1) not in TEXT:
        continue
    raw = subprocess.run([FF, '-v', 'error', '-i', os.path.join(TAKES, f), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    segs, _ = model.transcribe(x, language=os.environ.get('WHISPER_LANG', 'en'), word_timestamps=True, vad_filter=False,
                               condition_on_previous_text=False)
    ws = [w for s in segs for w in (s.words or [])]
    said = ' '.join(w.word.strip() for w in ws)
    gaps = [b.start - a.end for a, b in zip(ws, ws[1:])]
    script = norm(TEXT[m.group(1)])
    heard = norm(said)
    sm = difflib.SequenceMatcher(None, script, heard)
    diffs = [(' '.join(script[a:b]), ' '.join(heard[c:d])) for op, a, b, c, d in sm.get_opcodes() if op != 'equal']
    voiced = x[np.abs(x) > 0.01]
    lines.append(f'{f[:-4]:12s} {len(script) / max(0.1, ws[-1].end - ws[0].start):5.2f} w/s  maxgap {max(gaps):4.2f}s  '
                 f'pauses {sum(g for g in gaps if g > 0.25):5.1f}s  level {20 * np.log10(np.sqrt((voiced ** 2).mean())):5.1f} dB  '
                 f'f0 {f0_median(x):5.1f} Hz  match {sm.ratio():.3f}  {diffs}')
    print(lines[-1], flush=True)
open(os.path.join(TAKES, 'take_check.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
