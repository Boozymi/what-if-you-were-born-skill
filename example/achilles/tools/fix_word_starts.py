"""fix_word_starts.py - whisper often puts a word's START inside the pause before it (after a comma or a full stop).
Every cut lands 0-3 frames before its word, so a start that is 0.3 s early makes the cut 0.3 s early.
This moves every word's "s" forward to where the voice really starts: the first 10 ms frame that is no more than
`DB` under the speech level, searched from whisper's start (never past the word's own end - 0.06 s).
Run after fix_word_ends.py. Usage: python fix_word_starts.py <voice.wav> <words.json> [dB under speech=32]  (rewrites)
"""
import os
import json
import subprocess
import sys
sys.path.insert(0, os.environ.get('PYLIB', 'lib'))
import numpy as np  # noqa: E402

FF, SR = os.environ.get('FFMPEG', 'ffmpeg'), 16000
wav, wj = sys.argv[1], sys.argv[2]
DB = float(sys.argv[3]) if len(sys.argv) > 3 else 32.0
raw = subprocess.run([FF, '-v', 'error', '-i', wav, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
hop = int(0.01 * SR)
env = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a) - hop, hop)]) + 1e-9
db = 20 * np.log10(env)
speech = np.median(db[db > db.max() - 30])
W = json.load(open(wj, encoding='utf-8'))
moved = []
for k, w in enumerate(W):
    i0, lim = int(round(w['s'] / 0.01)), int((w['e'] - 0.06) / 0.01)
    i = i0
    while i < lim and i < len(db) and db[i] < speech - DB:
        i += 1
    if i > i0 + 1 and i < lim:
        new = round(i * 0.01 - 0.01, 3)
        moved.append((w['w'], w['s'], new))
        w['s'] = new
json.dump(W, open(wj, 'w', encoding='utf-8'), ensure_ascii=False)
print(f'{wj}: {len(moved)}/{len(W)} word starts moved to the real start')
for m in moved:
    if m[2] - m[1] >= 0.06:
        print(f'  {m[0]:<14} {m[1]:6.2f} -> {m[2]:6.2f}  (+{m[2] - m[1]:.2f} s)')
