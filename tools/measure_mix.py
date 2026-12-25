"""measure_mix.py - looks for clicks and dead air in the demo renders (build/demo, written by `probe bank0..3`).

A click = one sample that jumps far more than its neighbours do. Drums have sharp starts, so only lone spikes count."""
import sys
import wave
from pathlib import Path

import numpy as np

bad = 0
for f in sorted((Path(__file__).resolve().parents[1] / "build/demo").glob("*.wav"), key=lambda p: int(p.name.split()[0])):
    w = wave.open(str(f))
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float) / 32768
    m = x.mean(1)
    # second difference against the local spread of it
    d = np.abs(np.diff(m, 2))
    loc = np.sqrt(np.convolve(d ** 2, np.ones(65) / 65, "same") - d ** 2 / 65 + 1e-9)
    lone = (d > 12 * loc) & (d > .04)
    dc = abs(m.mean())
    s = np.abs(np.fft.rfft(m)) ** 2
    q = np.fft.rfftfreq(len(m), 1 / 44100)
    share = [s[(q >= a) & (q < b)].sum() / s.sum() * 100 for a, b in ((0, 30), (30, 150), (150, 2000), (2000, 22050))]
    flag = "  LOOK" if lone.sum() > 0 or dc > .003 or share[0] > 5 else ""
    bad += bool(flag)
    print("%-26s lone jumps %3d  dc %.4f  energy: sub %4.1f  low %4.1f  mid %4.1f  high %4.1f %%%s" % (f.stem, lone.sum(), dc, *share, flag))
print("mix: %d to look at" % bad)
