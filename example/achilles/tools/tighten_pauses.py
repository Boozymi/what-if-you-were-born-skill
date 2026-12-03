"""tighten_pauses.py - shorten chosen silences in a narrator take and shift the word timings with them.
Cuts only inside real silence (the middle of the pause; the breath and the word ends on both sides stay), 12 ms
crossfades. Each rule: "<word before>|<word after>=<new pause s>" (words as in words.json, the first match after the
previous rule). The new pause is measured like pause_map.py (level 38 dB under the speech).
The usual call caps EVERY pause at once (QUALITY.md, voice): "auto:0.42,0.22,0.08" = 0.42 s after . ? !, 0.22 s after
, ; : and 0.08 s where the script has no mark. The narration flows; punchlines live from the picture, not from a pause.
Usage: python tighten_pauses.py <in.wav> <in words.json> <out.wav> <out words.json> "auto:0.42,0.22,0.08" ["you?|Your=0.75" ...]
After it, check the word timings against the silences (QUALITY.md: mouth noises) and run pause_map.py.
"""
import os, sys, json, subprocess, re
sys.path.insert(0, os.environ.get('PYLIB', 'lib'))
import numpy as np  # noqa: E402

FF = os.environ.get('FFMPEG', 'ffmpeg')
src, wj, out, wout = sys.argv[1:5]
rules = sys.argv[5:]
SR = 44100
a = np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', src, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout, np.int16).astype(np.float32) / 32768
hop = int(0.01 * SR)
db = 20 * np.log10(np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a) - hop, hop)]) + 1e-9)
speech = np.median(db[db > db.max() - 30])
quiet = db < speech - 38
W = json.load(open(wj, encoding='utf-8'))
norm = lambda w: re.sub(r"[^a-z0-9']", '', w.lower())
cuts = []          # (start s, length s) in the input
# "auto:S,C,N" (first rule): cap EVERY silence by the mark before it – S after . ? !, C after , ; :, N with no mark
# (no dramatic beats before the punchlines, the narration flows)
if rules and rules[0].startswith('auto:'):
    capS, capC, capN = map(float, rules[0][5:].split(','))
    rules = rules[1:]
    runs, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]: j += 1
            runs.append((i * 0.01, j * 0.01)); i = j
        else: i += 1
    for s, e in runs:
        if s < 0.05 or e > len(a) / SR - 0.05 or e - s < 0.12: continue
        prev = [w for w in W if w['s'] < s + 0.005]
        if not prev: continue
        w0 = prev[-1]['w']
        cap = capS if w0[-1] in '.?!' else capC if w0[-1] in ',;:' else capN
        if e - s > cap + 0.02:
            cuts.append((s + cap / 2, (e - s) - cap))
            print(f'  auto {w0!r}: pause {e - s:.2f} s at {s:.2f} -> {cap:.2f} s')
k0 = 0
for r in rules:
    pair, new = r.split('='); w0, w1 = pair.split('|'); new = float(new)
    k = next(k for k in range(k0, len(W) - 1) if norm(W[k]['w']) == norm(w0) and norm(W[k + 1]['w']) == norm(w1))
    k0 = k + 1
    # the silence between the two words: the longest quiet run inside [start of w0, end of w1]
    i0, i1 = int(W[k]['s'] / 0.01), int(W[k + 1]['e'] / 0.01)
    best, i = (0, 0), i0
    while i < i1:
        if quiet[i]:
            j = i
            while j < i1 and quiet[j]: j += 1
            if j - i > best[1] - best[0]: best = (i, j)
            i = j
        else: i += 1
    s, e = best[0] * 0.01, best[1] * 0.01
    if e - s <= new + 0.02: print(f'  {pair}: pause {e - s:.2f} s already <= {new:.2f}'); continue
    cut = (e - s) - new
    cs = s + new / 2
    cuts.append((cs, cut))
    print(f'  {pair}: pause {e - s:.2f} s at {s:.2f} -> {new:.2f} s (cut {cut:.2f} s at {cs:.2f})')
cuts.sort()
# build the new audio (stereo-safe: work on the original channels through ffmpeg's aselect would be overkill; mono take)
fade = int(0.012 * SR)
pieces, pos = [], 0
for cs, cl in cuts:
    a0, a1 = int(cs * SR), int((cs + cl) * SR)
    # the crossfade takes its samples from the cut silence (a1 - fade .. a1), so no time is lost at the joint;
    # otherwise every joint swallows 12 ms that the word shift below does not know about (50 cuts = 0.6 s drift)
    pieces.append(a[pos:a0]); pos = a1 - fade
pieces.append(a[pos:])
y = pieces[0]
for p in pieces[1:]:
    r = np.linspace(0, 1, fade)
    y = np.concatenate([y[:-fade], y[-fade:] * (1 - r) + p[:fade] * r, p[fade:]])
pcm = (np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()
subprocess.run([FF, '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'pcm_s16le', out], input=pcm, check=True)
def shift(t):
    d = 0.0
    for cs, cl in cuts:
        if t >= cs + cl: d += cl
        elif t > cs: d += t - cs
    return round(t - d, 3)
for w in W: w['s'], w['e'] = shift(w['s']), shift(w['e'])
json.dump(W, open(wout, 'w', encoding='utf-8'), ensure_ascii=False)
print(f'{out}: {len(a) / SR:.2f} s -> {len(y) / SR:.2f} s, {len(cuts)} cuts')
