"""mixcheck_stems.py - levels of a piece's stems (out/ep/<piece>_mix_stems/voice|music|sfx.wav, written by sound_piece.mjs):
music under the voice while the narrator speaks (target ~13 dB), and every effect against the voice (no effect louder than
the voice: its 50 ms level stays under the stressed syllables of the voice, its peak under the voice's peak).
Usage: python mixcheck_stems.py <stems folder>
"""
import os
import sys
import subprocess
sys.path.insert(0, os.environ.get('PYLIB', 'lib'))
import numpy as np  # noqa: E402

FF, SR = os.environ.get('FFMPEG', 'ffmpeg'), 48000
d = sys.argv[1]


def load(n):
    raw = subprocess.run([FF, '-v', 'error', '-i', os.path.join(d, n + '.wav'), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


v, m, s = load('voice'), load('music'), load('sfx')
n = min(len(v), len(m), len(s))
v, m, s = v[:n], m[:n], s[:n]
hop = int(0.05 * SR)
rms = lambda a: np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, n - hop, hop)]) + 1e-9
db = lambda x: 20 * np.log10(x)
V, M, S = rms(v), rms(m), rms(s)
talk = db(V) > db(V).max() - 20
vact = db(np.sqrt(np.mean(V[talk] ** 2)))
mtalk = db(np.sqrt(np.mean(M[talk] ** 2)))
mquiet = db(np.sqrt(np.mean(M[~talk] ** 2))) if (~talk).any() else float('nan')
print(f'voice active {vact:.1f} dB (peak {db(np.abs(v).max()):.1f} dBFS) | music while the narrator speaks {mtalk:.1f} dB = {vact - mtalk:.1f} dB under the voice | in the pauses {mquiet:.1f} dB')
vpk50 = db(V.max())
vp90 = np.percentile(db(V[talk]), 90)   # the voice's stressed syllables (the graphic pops of the reference videos sit at this level)
loud = []
for k in range(len(S)):
    if db(S[k]) > vp90 - 1:
        loud.append((k * 0.05, db(S[k]) - vp90))
print(f'effects: 50 ms level max {db(S.max()) - vp90:+.1f} dB vs the voice syllables (p90), {db(S.max()) - vact:+.1f} dB vs voice active, {db(S.max()) - vpk50:+.1f} dB vs the loudest voice moment; sample peak {db(np.abs(s).max()):.1f} vs voice peak {db(np.abs(v).max()):.1f} dBFS')
if loud:
    print('moments where an effect is within 1 dB of the voice syllables (p90) or above:', ', '.join(f'{t:.2f}s ({x:+.1f})' for t, x in loud[:20]))
else:
    print('no effect comes within 1 dB of the voice syllables (p90)')
