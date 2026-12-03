"""pause_map.py - every real silence in a narrator take (from the level, not from whisper), with the words around it and
whether the script has a punctuation mark there. A pause without punctuation (or a long one after a comma) is what
sounds like a hiccup in the voice. Usage: python pause_map.py <voice.wav> <words.json> [min pause s = 0.18]
"""
import os, sys, json, subprocess
sys.path.insert(0, os.environ.get('PYLIB', 'lib'))
import numpy as np  # noqa: E402

FF, SR = os.environ.get('FFMPEG', 'ffmpeg'), 16000
wav, wj = sys.argv[1], sys.argv[2]
MIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.18
a = np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', wav, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout, np.int16).astype(np.float32) / 32768
hop = int(0.01 * SR)
db = 20 * np.log10(np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a) - hop, hop)]) + 1e-9)
speech = np.median(db[db > db.max() - 30])
quiet = db < speech - 38
W = json.load(open(wj, encoding='utf-8'))
runs, i = [], 0
while i < len(quiet):
    if quiet[i]:
        j = i
        while j < len(quiet) and quiet[j]: j += 1
        if (j - i) * 0.01 >= MIN: runs.append((i * 0.01, j * 0.01))
        i = j
    else: i += 1
def word_before(t):
    k = max([n for n, w in enumerate(W) if w['s'] < t] or [0]); return k
print(f'{len(runs)} silences >= {MIN:.2f} s')
for s, e in runs:
    if s < 0.05 or e > len(a) / SR - 0.05: continue
    k = word_before(s + 0.005)
    w0, w1 = W[k]['w'], W[k + 1]['w'] if k + 1 < len(W) else '-'
    mark = w0[-1] if w0[-1] in '.,?!;:' else ''
    flag = 'NO PUNCTUATION' if not mark else ('long after comma' if mark == ',' and e - s > 0.45 else ('long' if e - s > 0.85 else ''))
    print(f'{s:7.2f}  {e - s:4.2f} s  "{w0} | {w1}"  {flag}')
