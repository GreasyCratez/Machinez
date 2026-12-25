"""measure_filters.py - the main filter's slopes, corner and whistle, from build/filters.f32 (build/probe filters). Cutoff set to 1 kHz."""
import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
N, SR = 16384, 44100
X = np.fromfile(root / "build/filters.f32", np.float32)
NAMES = ["Round 24", "Bright 24", "Bright 12", "Acid 18", "Scream Low", "Scream Band", "Clean Low", "Clean Band", "Clean High", "High 24", "Notch"]
SLOPE = [-24, -24, -12, None, -12, -6, -12, -6, 12, 24, None]
hb = X[33 * N:34 * N]
f = np.fft.rfftfreq(N * 4, 1 / SR)
H = lambda x: 20 * np.log10(np.abs(np.fft.rfft(x, N * 4)) + 1e-12)
at = lambda h, z: h[np.argmin(np.abs(f - z))]
bad = 0
h = H(hb)
flat = np.ptp(h[(f > 20) & (f < 18000)])
print("oversampler: %.2f dB ripple to 18 kHz" % flat)
bad += flat > .2
for m, n in enumerate(NAMES):
    a, b, c = (H(X[(m * 3 + r) * N:(m * 3 + r + 1) * N] / .02) for r in range(3))
    hi = SLOPE[m] is not None and SLOPE[m] > 0
    sl = (at(a, 125) - at(a, 62.5)) if hi else (at(a, 8000) - at(a, 4000))
    base = at(a, 15000 if hi else 40)
    band = (f > 300) & (f < 4000)
    pk = f[band][np.argmax(c[band])]
    lift = c[band].max() - (at(c, 15000 if hi else 40))
    ok = (SLOPE[m] is None or abs(sl - SLOPE[m]) < 3.5) and (n == "Notch" or 890 < pk < 1120)
    bad += not ok
    print("%-12s %+6.1f dB/oct  open %+5.1f dB  at 1 kHz: %+5.1f / %+5.1f / %+5.1f dB (res 0, 50, 100)  peak %5.0f Hz, %+5.1f dB over the flat part %s" % (n, sl, base, at(a, 1000), at(b, 1000), at(c, 1000), pk, lift, "" if ok else "FAIL"))
print("filters:", "FAILED %d" % bad if bad else "PASS")
sys.exit(int(bad > 0))
