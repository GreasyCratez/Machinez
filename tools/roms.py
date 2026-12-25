"""roms.py - Machinez's own "memory chips": the sounds the digital machines kept in ROM, calculated here from scratch.

    python tools/roms.py        writes src/mc_roms.h and build/roms/*.wav (for listening)

Nothing is copied from any machine: every sound is a sum of modelled vibrations (skins, plates, bells, reeds) and filtered noise.
As in the originals the memory holds the wave WITHOUT its fade (so its few bits are used to the end); the fade is an analogue-style
envelope in the voice. Nine: 6 bits, companded, 32 kHz. Seven and Latin: 8 bits, 25 kHz.
"""
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

root = Path(__file__).resolve().parents[1]
ROMS = {}


def rng(name):
    return np.random.default_rng(sum(ord(c) * 131 ** (i % 5) for i, c in enumerate(name)) % (2 ** 31))


def t(sec, sr):
    return np.arange(int(sec * sr)) / sr


def fall(x, T20):
    return 10 ** (-x / T20)


def band(x, sr, lo=None, hi=None, order=2):
    if lo:
        x = sosfilt(butter(order, lo, "hp", fs=sr, output="sos"), x)
    if hi and hi < sr * .49:
        x = sosfilt(butter(order, hi, "lp", fs=sr, output="sos"), x)
    return x


def modes(sec, sr, fs, amps, T20s, r, phase=True):
    x, tt = np.zeros(int(sec * sr)), t(sec, sr)
    for f, a, T in zip(fs, amps, T20s):
        if f < sr * .485:
            x += a * np.sin(2 * np.pi * f * tt + (r.uniform(0, 2 * np.pi) if phase else 0)) * fall(tt, T)
    return x


def swept(sec, sr, f0, f1, T, T20):
    tt = t(sec, sr)
    f = f1 + (f0 - f1) * fall(tt, T)
    return np.sin(2 * np.pi * np.cumsum(f) / sr) * fall(tt, T20)


def flat(x, sr, T=None, win=.03):
    """take the fade out: by its nominal decay, or by the measured loudness"""
    if T:
        return x / fall(np.arange(len(x)) / sr, T)
    n = max(8, int(win * sr))
    p = np.convolve(np.concatenate([np.full(n, np.mean(x[:n] ** 2)), x ** 2, np.full(n, np.mean(x[-n:] ** 2))]), np.hanning(n) / np.hanning(n).sum(), "same")[n:-n]
    return x / np.sqrt(p + 1e-9)


def store(name, x, sr, bits, loop=None):
    x = np.asarray(x, float)
    if loop:                                                         # the last stretch melts into the start of the loop
        n, k = int(loop * sr), int(.05 * sr)
        w = np.linspace(0, 1, k)
        x[-k:] = x[-k:] * np.sqrt(1 - w) + x[n - k:n] * np.sqrt(w)
        loop = n
    else:
        k = min(len(x) // 6, int(.02 * sr))
        x[-k:] *= np.linspace(1, 0, k) ** 1.5
    x = np.tanh(x / np.percentile(np.abs(x), 99.6) * .95) / np.tanh(1.1)
    x = np.clip(x, -1, 1)
    if bits == 6:                                                    # companded: fine steps when quiet, coarse when loud
        mu = 24.0
        c = np.sign(x) * np.log1p(mu * np.abs(x)) / np.log1p(mu)
        c = np.round(c * 31) / 31
        x = np.sign(c) * (np.expm1(np.abs(c) * np.log1p(mu))) / mu
    ROMS[name] = (np.clip(np.round(x * 127), -127, 127).astype(int), sr, loop or 0)


def plate(name, sec, sr, lo, hi, n, tilt, peaks=(), T=(1.2, .25), hiss=.12, strike=0.0):
    """a struck metal plate: hundreds of vibrations spread evenly over frequency, the high ones dying first"""
    r = rng(name)
    f = np.sort(r.uniform(lo, hi, n))
    a = (f / 5000.0) ** tilt * r.rayleigh(1, n)
    for pf, pa, pw in peaks:
        a += pa * np.exp(-((f - pf) / pw) ** 2)
    T20 = T[0] * (T[1] / T[0]) ** ((f - lo) / (hi - lo)) * r.uniform(.6, 1.6, n)
    x = modes(sec, sr, f, a, T20, r)
    x /= np.std(x[: int(.1 * sr)])
    tt = t(sec, sr)
    x += hiss * band(r.normal(0, 1, len(x)), sr, 4000)
    if strike:
        x += strike * band(r.normal(0, 1, len(x)), sr, 2500) * fall(tt, .006)
    return x


# ---- Nine: hats, crash, ride (6 bit, 32 kHz) --------------------------------------------------------------------------
S9 = 32000
x = plate("hat9", .75, S9, 2600, 15400, 520, .9, ((8200, 2.2, 900), (11200, 1.6, 1300), (5200, .8, 400)), (2.0, .9), .5)
store("hat9", flat(x, S9), S9, 6, loop=.32)
x = plate("crash9", 1.6, S9, 420, 15400, 900, .15, ((3100, 1.0, 700), (6100, .9, 1600)), (3.0, .5), .25, 1.6)
store("crash9", flat(x, S9), S9, 6, loop=.75)
r = rng("ride9")
wash = plate("ride9", 1.5, S9, 900, 15000, 620, .35, ((5200, .8, 1400),), (2.0, .6), .2)
bell = modes(1.5, S9, [2840, 2846, 3710, 4585, 1562, 6230, 5110, 795], [1, .7, .5, .42, .3, .3, .25, .18], [1.6, 1.4, 1.1, .9, 1.4, .6, .8, 1.2], r)
tick = band(r.normal(0, 1, len(wash)), S9, 5000) * fall(t(1.5, S9), .008)
store("ride9", flat(.55 * wash + 1.1 * bell / np.std(bell[:3200]), S9, win=.05) + 1.4 * tick, S9, 6, loop=.7)

# ---- Seven: a whole kit (8 bit, 25 kHz) -------------------------------------------------------------------------------
S7 = 25000


def kick7(name, f0, f1, T, ring, thud):
    r = rng(name)
    x = swept(.42, S7, f0, f1, T, ring) + .25 * swept(.42, S7, f0 * 1.9, f1 * 1.83, T * .8, ring * .35)
    n = len(x)
    x += thud * band(r.normal(0, 1, n), S7, 900, 5200) * fall(t(.42, S7), .007) + .5 * thud * modes(.42, S7, [1180, 2350, 3420], [1, .6, .4], [.012, .008, .006], r, False)
    store(name, flat(x, S7, ring), S7, 8)


kick7("kick7a", 190, 58, .030, .15, .8)
kick7("kick7b", 150, 71, .022, .11, 1.3)


def snare7(name, f, ring, wires, lo, T):
    r = rng(name)
    x = modes(.34, S7, [f, f * 1.59, f * 2.14, f * 2.65, f * 3.16], [1, .6, .4, .28, .2], [ring, ring * .7, ring * .5, ring * .4, ring * .3], r, False)
    x += .5 * swept(.34, S7, f * 1.7, f, .012, ring)
    w = band(r.normal(0, 1, len(x)), S7, lo, 11000)
    x += wires * w * (fall(t(.34, S7), T) + .8 * fall(t(.34, S7), .012))
    store(name, flat(x, S7, T), S7, 8)


snare7("snare7a", 196, .07, .85, 1300, .11)
snare7("snare7b", 236, .05, 1.15, 2100, .085)


def tom7(name, f, ring):
    r = rng(name)
    x = swept(.6, S7, f * 1.55, f, .035, ring) + .35 * swept(.6, S7, f * 2.4, f * 1.59, .03, ring * .5) + .16 * swept(.6, S7, f * 3.2, f * 2.14, .03, ring * .35)
    x += .4 * band(r.normal(0, 1, len(x)), S7, 500, 6000) * fall(t(.6, S7), .012)
    store(name, flat(x, S7, ring), S7, 8)


tom7("tomlo7", 92, .24)
tom7("tommid7", 131, .20)
tom7("tomhi7", 184, .16)
r = rng("rim7")
x = modes(.09, S7, [512, 1710, 2460, 3320, 4900], [.7, 1, .5, .4, .3], [.012, .012, .009, .007, .005], r, False) + .3 * band(r.normal(0, 1, int(.09 * S7)), S7, 2000) * fall(t(.09, S7), .004)
store("rim7", flat(x, S7, .02), S7, 8)
r = rng("clap7")
n = int(.34 * S7)
e = np.zeros(n)
for k, (at, g, T) in enumerate(((0, .8, .008), (.0105, .9, .008), (.0215, .85, .008), (.031, 1, .035))):
    i = int(at * S7)
    e[i:] = np.maximum(e[i:], g * fall(np.arange(n - i) / S7, T))
nz = r.normal(0, 1, n)
x = (band(nz, S7, 900, 1900, 1) + .35 * band(nz, S7, 2200, 6500, 1)) * (e + .16 * fall(t(.34, S7), .14))
store("clap7", flat(x, S7, .11), S7, 8)
r = rng("bell7")
x = modes(.36, S7, [562, 845, 1128, 1690, 2247, 2980, 3390], [1, 1, .4, .5, .3, .25, .18], [.10, .11, .05, .06, .04, .03, .03], r, False)
store("bell7", flat(np.tanh(1.6 * x), S7, .11), S7, 8)
r = rng("tamb7")
x = plate("tamb7", .32, S7, 5200, 12000, 240, .3, ((8900, 1.5, 700), (7100, 1.0, 400)), (.25, .16), .5)
e = np.zeros(len(x))
for at, g in ((0, .55), (.018, .5), (.041, 1), (.071, .35), (.098, .25)):
    i = int(at * S7)
    e[i:] = np.maximum(e[i:], g * fall(np.arange(len(x) - i) / S7, .05))
store("tamb7", flat(x * (e + .02), S7, .14), S7, 8)
x = plate("hat7", .7, S7, 2900, 12100, 420, .7, ((7600, 2.0, 700), (10300, 1.5, 900), (4300, .6, 300)), (1.6, .8), .45)
store("hat7", flat(x, S7), S7, 8, loop=.3)
x = plate("crash7", 1.35, S7, 500, 12200, 700, .1, ((3600, .9, 800),), (2.6, .5), .3, 1.4)
store("crash7", flat(x, S7), S7, 8, loop=.6)
wash = plate("ride7", 1.2, S7, 1100, 12100, 460, .3, ((4800, .7, 1200),), (1.8, .6), .2)
bell = modes(1.2, S7, [3180, 3188, 4420, 5630, 2110, 960], [1, .6, .5, .35, .35, .2], [1.3, 1.1, .8, .6, 1.1, 1.0], rng("ride7b"))
store("ride7", flat(.6 * wash + bell / np.std(bell[:2500]), S7, win=.05) + 1.2 * band(rng("rt").normal(0, 1, len(wash)), S7, 4500) * fall(t(1.2, S7), .007), S7, 8, loop=.55)


# ---- Latin: skins, bells, reeds and scrapes (8 bit, 25 kHz) -------------------------------------------------------------
def skin(name, sec, f, ring, slap=.4, ratios=(1, 1.58, 2.13, 2.30, 2.92), a=(1, .42, .3, .22, .15), glide=1.06, lo=900, tk=.010):
    r = rng(name)
    x = sum(g * swept(sec, S7, f * q * glide, f * q, .02, ring * q ** -.9) for q, g in zip(ratios, a))
    x += slap * band(r.normal(0, 1, len(x)), S7, lo, 7000) * fall(t(sec, S7), tk)
    store(name, flat(x, S7, ring), S7, 8)


skin("bongohi", .24, 415, .055, .35)
skin("bongolo", .30, 292, .075, .35)
skin("congamute", .16, 268, .032, .9, tk=.014)
skin("congahi", .40, 228, .13, .45)
skin("congalo", .50, 163, .19, .4, glide=1.09)
skin("timbhi", .42, 322, .12, .7, (1, 1.52, 1.98, 2.44, 2.89, 3.4), (1, .7, .5, .42, .33, .25), 1.02, 2200, .012)
skin("timblo", .50, 228, .16, .6, (1, 1.52, 1.98, 2.44, 2.89, 3.4), (1, .65, .5, .38, .3, .2), 1.02, 1900, .012)


def agogo(name, f):
    r = rng(name)
    x = modes(.45, S7, [f, f * 1.004, f * 2.71, f * 2.74, f * 4.2, f * 5.35], [1, .5, .55, .3, .25, .15], [.13, .12, .07, .06, .04, .03], r, False)
    x += .25 * band(r.normal(0, 1, len(x)), S7, 3000) * fall(t(.45, S7), .004)
    store(name, flat(x, S7, .13), S7, 8)


agogo("agogohi", 1005)
agogo("agogolo", 760)
r = rng("cabasa")
n = int(.13 * S7)
g = np.repeat(r.random(n // 9 + 1) ** 2, 9)[:n]
x = band(r.normal(0, 1, n) * (.35 + g), S7, 5200, 11800) * (1 - fall(t(.13, S7), .012))
store("cabasa", x, S7, 8)
r = rng("maracas")
n = int(.09 * S7)
g = np.repeat(r.random(n // 14 + 1) ** 3, 14)[:n]
store("maracas", band(r.normal(0, 1, n) * (.2 + g), S7, 4300, 11000), S7, 8)


def whistle(name, sec, loop):
    r = rng(name)
    tt = t(sec, S7)
    trill = .5 + .5 * np.sin(2 * np.pi * 34 * tt)                      # the pea going round
    f = 2330 + 95 * trill
    ph = 2 * np.pi * np.cumsum(f) / S7
    x = (.55 + .45 * trill) * (np.sin(ph) + .28 * np.sin(2 * ph) + .22 * np.sin(1.253 * ph)) + .16 * band(r.normal(0, 1, len(tt)), S7, 1500, 7000)
    x *= 1 - fall(tt, .012)
    store(name, x, S7, 8, loop=loop)


whistle("whistle", .60, 10 / 34 + .0001)
r = rng("quijada")
sec = .75
x, tt = np.zeros(int(sec * S7)), t(sec, S7)
at, gap, g = 0.0, .0205, 1.0
while at < sec - .02:                                                  # loose teeth: a rattle that slowly speeds up
    i = int(at * S7)
    m = min(len(x) - i, int(.02 * S7))
    x[i:i + m] += g * (.8 + .4 * r.random()) * modes(.02, S7, [2480, 3050, 4180, 1240], [1, .8, .5, .35], [.006, .005, .004, .006], r)[:m]
    at, gap, g = at + gap * r.uniform(.92, 1.08), gap * .987, g * .965
store("quijada", x, S7, 8)
r = rng("chime")
sec = 1.7
x = np.zeros(int(sec * S7))
for k in range(30):                                                    # a hand along hanging bars, high to low
    f = 9600 * (2700 / 9600.0) ** (k / 29.0)
    i = int((.010 + .021 * k + r.uniform(-.004, .004)) * S7)
    m = len(x) - i
    x[i:] += (.6 + .4 * r.random()) * modes(m / S7 + 1e-6, S7, [f, f * 1.007, f * 2.76], [1, .7, .2], [.55, .5, .1], r)[:m]
store("chime", flat(x, S7, 1.2), S7, 8)


def write():
    out = ["// Written by tools/roms.py: do not edit. Our own calculated waves, no recording or ROM of any machine is in here.",
           "// SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez", "#pragma once", "namespace mc {",
           "struct Rom { const signed char* data; int len, loop; float rate; };"]
    for n, (d, sr, loop) in ROMS.items():
        out.append("static const signed char rom_%s[] = {" % n)
        for i in range(0, len(d), 48):
            out.append(",".join(map(str, d[i:i + 48])) + ",")
        out.append("0};")
    out.append("static const Rom kRoms[] = {" + ", ".join("{rom_%s, %d, %d, %d.0f}" % (n, len(d), loop, sr) for n, (d, sr, loop) in ROMS.items()) + "};")
    out.append("}")
    (root / "src/mc_roms.h").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    (root / "build/roms").mkdir(parents=True, exist_ok=True)
    for n, (d, sr, _) in ROMS.items():
        with wave.open(str(root / "build/roms" / (n + ".wav")), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((d * 256).astype("<i2").tobytes())
    print("roms: %d waves, %.0f KB" % (len(ROMS), sum(len(d) for d, _, _ in ROMS.values()) / 1024))


NAMES = list(ROMS)
if __name__ == "__main__":
    write()
