"""measure.py - every drum against the numbers it was built from. Needs build/voices.f32 (build/probe voices).

    python tools/measure.py            table + checks;  --trim writes tools/trims.json so all drums sit at their level

Pitch: the strongest spectral peak while it rings. Decay: from the loudest moment until the wave has fallen to a tenth (the definition
the hardware makers use), read off a smoothed envelope. SN rows come from published service notes.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

import panel
import sounds

root = Path(__file__).resolve().parents[1]
SR, N = 44100, 44100 * 3
X = np.fromfile(root / "build/voices.f32", np.float32).reshape(8, 16, N).astype(float)
# machine, drum: (Hz or None, tolerance %, decay ms or None, tolerance %)
WANT = {
    ("Eight", "Kick"): (52, 9, 300, 20), ("Eight", "Snare"): ((238, 476), 4, None, 0), ("Eight", "Tom Low"): (90, 8, 200, 20), ("Eight", "Tom Mid"): (135, 8, 130, 20), ("Eight", "Tom High"): (185, 8, 100, 20),
    ("Eight", "Conga"): (280, 5, 100, 15), ("Eight", "Rim"): ((1667, 455), 5, 10, 45), ("Eight", "Perc"): (2500, 2, 25, 20), ("Eight", "Closed Hat"): (None, 0, 50, 30), ("Eight", "Open Hat"): (None, 0, 450, 20),
    ("Eight", "Cowbell"): ((540, 800), 2, None, 0), ("Eight", "Shaker"): (None, 0, 30, 35),
    ("Lounge", "Kick"): (62.5, 8, 100, 25), ("Lounge", "Snare"): (340, 4, 60, 30), ("Lounge", "Rim"): (1480, 8, 5, 70), ("Lounge", "Closed Hat"): (9098, 14, 60, 30), ("Lounge", "Crash"): (9098, 14, None, 0), ("Lounge", "Shaker"): (9098, 14, 20, 60),
    ("Lounge", "Ride"): (2630, 2, 18, 25), ("Lounge", "Tom High"): (600, 3, 40, 20), ("Lounge", "Tom Mid"): (400, 3, 40, 20), ("Lounge", "Tom Low"): (208, 3, 150, 15), ("Lounge", "Cowbell"): ((555, 800), 2, 60, 35), ("Lounge", "Clap"): (None, 0, 220, 25),
    ("Lounge", "Snare 2"): ((4080, 5620, 6170), 2, 50, 30), ("Nine", "Kick"): (52, 6, None, 0), ("Combo", "Closed Hat"): (None, 0, 74, 30), ("Combo", "Open Hat"): (None, 0, 300, 20),
}


def decay(x):
    """robust: a line through the level from -3 to -20 dB below the top, on 5 ms rms"""
    w = 132
    e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "valid"))[::22]
    top = int(np.argmax(e))
    tail = np.maximum.accumulate(e[top:][::-1])[::-1]
    i = np.argmax(tail < e[top] * .1)
    return (i if tail.min() < e[top] * .1 else len(tail)) * 22 / SR * 1000


def pitch(x, near):
    a = int(.012 * SR) if near < 200 else int(.002 * SR)
    seg = x[a:a + int(SR * (.35 if near < 200 else .08 if near < 3000 else .03))]
    seg = seg * np.hanning(len(seg) * 2)[len(seg):]
    n = 1 << 18
    s = np.abs(np.fft.rfft(seg, n))
    f = np.fft.rfftfreq(n, 1 / SR)
    m = (f > near * .94) & (f < near * 1.06) if near > 3000 else (f > near * .75) & (f < near * 1.33)
    return f[m][np.argmax(s[m])]


def loud(x):
    """the ear's view: A-weighted, the loudest 60 ms"""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR) + 1e-9
    a = 12194 ** 2 * f ** 4 / ((f ** 2 + 20.6 ** 2) * np.sqrt((f ** 2 + 107.7 ** 2) * (f ** 2 + 737.9 ** 2)) * (f ** 2 + 12194 ** 2)) * 1.2589
    y = np.fft.irfft(np.fft.rfft(x) * a, n)
    w = int(.06 * SR)
    c = np.concatenate([[0], np.cumsum(y ** 2)])
    return 10 * np.log10(max((c[w:] - c[:-w]).max() / w, 1e-14))


def centroid(x):
    s = np.abs(np.fft.rfft(x[:22050])) ** 2
    f = np.fft.rfftfreq(22050, 1 / SR)
    return (s * f).sum() / s.sum()


# how loud each pad should be beside the others (A-weighted dB, before Level), and how high it may peak
TARGET = {"Kick": -23, "Rim": -21, "Snare": -16, "Clap": -17, "Snare 2": -17, "Tom Low": -22, "Closed Hat": -23, "Tom Mid": -20.5, "Shaker": -26, "Tom High": -19.5,
          "Open Hat": -21, "Cowbell": -20, "Conga": -20, "Crash": -19, "Perc": -22, "Ride": -22}
bad, trims, rows = 0, {}, []
path = root / "tools/trims.json"
old = json.loads(path.read_text()) if path.exists() else {}
for m, mn in enumerate(panel.MACHINES):
    for l, ln in enumerate(panel.LANES):
        x = X[m, l]
        pk, T, ld, ce = np.abs(x).max(), decay(x), loud(x), centroid(x)
        note = ""
        w = WANT.get((mn, ln))
        if w:
            hz = w[0] if isinstance(w[0], tuple) else (w[0],) if w[0] else ()
            for h in hz:
                p = ce if h == 9098 else pitch(x, h)                     # noise: the middle of its weight
                ok = abs(p / h - 1) * 100 <= w[1]
                bad += not ok
                note += " %.0f Hz (want %.0f)%s" % (p, h, "" if ok else " FAIL")
            if w[2]:
                ok = abs(T / w[2] - 1) * 100 <= w[3]
                bad += not ok
                note += " %.0f ms (want %.0f)%s" % (T, w[2], "" if ok else " FAIL")
        rows.append("%-7s %-11s %-24s peak %6.2f  loud %6.1f  T %6.0f ms  centre %5.0f Hz %s" % (mn, ln, sounds.spec(mn, ln)["name"], pk, ld, T, ce, note))
        want = TARGET[ln]
        cap = 20 * np.log10((.80 if ln in ("Kick", "Tom Low") else .72) / pk)
        trims["%s/%s" % (mn, ln)] = round(old.get("%s/%s" % (mn, ln), 1.0) * 10 ** (min(want - ld, cap) / 20), 5)
print("\n".join(rows))
if "--trim" in sys.argv:
    path.write_text(json.dumps(trims, indent=1) + "\n")
print("measure:", "FAILED %d" % bad if bad else "PASS")
sys.exit(int(bad > 0))
