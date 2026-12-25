"""sounds.py - the 128 drums (8 machines x 16 pads), as numbers for the circuits in src/mc_voice.h.

    python tools/sounds.py          writes src/mc_sounds.h (with the levels from tools/trims.json)

Decay times (t, nt, mt...) are milliseconds until the wave has fallen to a tenth.
SN = taken from service notes, P = from a published analysis, E = set by ear and family resemblance (nobody published it).
"""
import json
from pathlib import Path

import panel

root = Path(__file__).resolve().parents[1]
ROMS = ["hat9", "crash9", "ride9", "kick7a", "kick7b", "snare7a", "snare7b", "tomlo7", "tommid7", "tomhi7", "rim7", "clap7", "bell7", "tamb7", "hat7", "crash7",
        "ride7", "bongohi", "bongolo", "congamute", "congahi", "congalo", "timbhi", "timblo", "agogohi", "agogolo", "cabasa", "maracas", "whistle", "quijada", "chime"]
BASE = dict(name="", source=-1, kick=0, rom=-1, metal=0, bursts=0, ntype=0, f=(0, 0, 0), t=(100, 100, 100), a=(0, 0, 0), bend=0, bendT=30, body=0,
            n=0, nf=1000, nq=.7, nhp=0, nt=50, nt2=0, n2=0, natk=0, gap=10, gap2=10, m=(0,) * 6, mf1=7100, mq1=2, mf2=0, mq2=2, mhp=0, mt1=50, mt2=500, mb=0,
            mstr=0, mstrT=30, mn=0, click=0, lp=0, hp=20)
BP, HP, LP = 1, 2, 3


def S(name, **k):
    d = dict(BASE, name=name)
    assert not set(k) - set(BASE), set(k) - set(BASE)
    d.update(k)
    return d


def R(name, rom, T, T2=0, a2=0, **k):
    """a wave from our memory chips with its analogue fade: T, plus a quick extra one (T2) for the hit"""
    return S(name, rom=ROMS.index(rom), t=(T, T2 or 10, 100), a=(1, a2, 0), **k)


SQ8 = (205.3, 304.4, 369.6, 522.7, 540, 800)          # P: the six squares of Eight
SQ6 = (246.4, 308.0, 367.0, 418.2, 440.4, 627.2)      # P: from the resistor and capacitor values
SQC = (283, 368, 444, 524, 649, 794)                  # P
SQP = (305, 444, 794, 1136, 0, 0)                     # P
SQL = (4080, 5620, 6170, 0, 0, 0)                     # SN: Metallic Beat


def clap(name, f, q, T, tail, tl, n=3, gap=10, **k):
    return S(name, ntype=BP, n=1, nf=f, nq=q, nt=T, nt2=tail, n2=tl, bursts=n, gap=gap, gap2=gap, nhp=300, **k)


EIGHT = {
    "Kick": S("Bass Drum", kick=1, f=(49.5, 0, 0), t=(300, 0, 0), bend=.42, click=.30, lp=1500, hp=16),                                        # P + SN
    "Rim": S("Rim Shot", f=(1667, 455, 0), t=(10, 10, 0), a=(1, .75, 0), body=2.2, hp=400, click=.2),                                         # SN
    "Snare": S("Snare Drum", f=(238, 476, 0), t=(60, 60, 0), a=(1, .55, 0), ntype=HP, n=.55, nf=1900, nq=.8, nt=95, natk=.5, click=.15, hp=60),  # SN, noise E
    "Clap": clap("Hand Clap", 1000, 1.5, 11, 100, .42),                                                                                           # P
    "Snare 2": S("Snare Tight", f=(262, 524, 0), t=(42, 38, 0), a=(1, .7, 0), ntype=HP, n=.75, nf=2600, nq=.8, nt=60, natk=.4, click=.25, hp=90),
    "Tom Low": S("Low Tom", f=(90, 0, 0), t=(200, 0, 0), a=(1, 0, 0), bend=.16, bendT=70, ntype=LP, n=.10, nf=700, nt=120, click=.18),        # SN
    "Closed Hat": S("Closed Hat", metal=6, m=SQ8, mf1=7100, mq1=2.6, mhp=8200, mt1=50),                                                       # P + SN
    "Tom Mid": S("Mid Tom", f=(135, 0, 0), t=(130, 0, 0), a=(1, 0, 0), bend=.16, bendT=55, ntype=LP, n=.10, nf=900, nt=90, click=.18),
    "Shaker": S("Maracas", ntype=HP, n=1, nf=5200, nq=.8, nt=22, natk=6, hp=2000),                                                            # SN, filter E
    "Tom High": S("High Tom", f=(185, 0, 0), t=(100, 0, 0), a=(1, 0, 0), bend=.16, bendT=45, ntype=LP, n=.10, nf=1200, nt=70, click=.18),
    "Open Hat": S("Open Hat", metal=6, m=SQ8, mf1=7100, mq1=2.6, mhp=8200, mt1=450),
    "Cowbell": S("Cowbell", metal=2, m=(540, 800, 0, 0, 0, 0), mf1=880, mq1=1.1, mt1=300, mstr=1.6, mstrT=18, mhp=250),                      # P + SN
    "Conga": S("Mid Conga", f=(280, 0, 0), t=(100, 0, 0), a=(1, 0, 0), bend=.08, bendT=40, click=.25),
    "Crash": S("Cymbal", metal=6, m=SQ8, mf1=7100, mq1=2.0, mf2=3440, mq2=2.0, mhp=5200, mt1=420, mt2=800, mb=.8, mstr=.8, mstrT=40),        # P + SN
    "Perc": S("Claves", f=(2500, 0, 0), t=(25, 0, 0), a=(1, 0, 0), click=.1, hp=500),                                                        # SN
    "Ride": S("Cymbal Short", metal=6, m=SQ8, mf1=7100, mq1=2.6, mf2=3440, mq2=3, mhp=6200, mt1=260, mt2=330, mb=.35, mstr=1.6, mstrT=14),
}
NINE = {
    "Kick": S("Bass Drum", kick=2, f=(52, 0, 0), t=(330, 0, 0), bend=4.4, bendT=45, click=.55, n=.35, nf=3400, nt=9, ntype=LP, hp=18),        # P
    "Rim": S("Rim Shot", f=(1580, 495, 250), t=(9, 12, 14), a=(1, .8, .5), body=2.6, hp=350, click=.2),                                       # P
    "Snare": S("Snare Drum", f=(185, 335, 0), t=(75, 50, 0), a=(1, .7, 0), bend=.5, bendT=12, ntype=HP, n=.62, nf=1000, nq=.7, nt=55, nt2=180, n2=.45, click=.2, lp=9000, hp=70),  # P
    "Clap": clap("Hand Clap", 1180, 1.8, 11, 170, .40),                                                                                          # P
    "Snare 2": S("Snare Snappy", f=(205, 365, 0), t=(50, 36, 0), a=(1, .7, 0), bend=.6, bendT=10, ntype=HP, n=1.0, nf=1700, nq=.7, nt=60, nt2=230, n2=.5, click=.3, lp=11000, hp=100),
    "Tom Low": S("Low Tom", f=(82, 131, 0), t=(260, 150, 0), a=(1, .35, 0), bend=.55, bendT=60, ntype=LP, n=.22, nf=1500, nt=30, click=.35),   # P
    "Closed Hat": R("Closed Hat", "hat9", 55, 14, .5, hp=1500),
    "Tom Mid": S("Mid Tom", f=(121, 194, 0), t=(230, 130, 0), a=(1, .35, 0), bend=.55, bendT=50, ntype=LP, n=.22, nf=1800, nt=28, click=.35),
    "Shaker": ("Eight", "Shaker"),
    "Tom High": S("High Tom", f=(172, 275, 0), t=(190, 110, 0), a=(1, .35, 0), bend=.55, bendT=42, ntype=LP, n=.22, nf=2200, nt=25, click=.35),
    "Open Hat": R("Open Hat", "hat9", 340, 30, .3, hp=1500),
    "Cowbell": ("Eight", "Cowbell"),
    "Conga": S("Tom Conga", f=(236, 0, 0), t=(110, 0, 0), a=(1, 0, 0), bend=.3, bendT=22, ntype=LP, n=.12, nf=2600, nt=12, click=.4),
    "Crash": R("Crash", "crash9", 900, 60, .35, hp=300),
    "Perc": ("Eight", "Perc"),
    "Ride": R("Ride", "ride9", 700, 30, .4, hp=400),
}
SIX = {
    "Kick": S("Bass Drum", kick=1, f=(60, 0, 0), t=(130, 0, 0), bend=.30, click=.5, lp=2600, hp=30),                                            # E
    "Rim": ("Eight", "Rim"),
    "Snare": S("Snare Drum", f=(192, 0, 0), t=(38, 0, 0), a=(1, 0, 0), ntype=HP, n=.95, nf=2600, nq=1, nt=62, natk=.3, click=.2, hp=120),     # P: one oscillator, rest E
    "Clap": ("Eight", "Clap"),
    "Snare 2": S("Snare Dry", f=(228, 0, 0), t=(30, 0, 0), a=(1, 0, 0), ntype=HP, n=.6, nf=3800, nq=1, nt=34, natk=.3, click=.35, hp=150),
    "Tom Low": S("Low Tom", f=(112, 0, 0), t=(120, 0, 0), a=(1, 0, 0), bend=.12, bendT=40, ntype=LP, n=.06, nf=1200, nt=60, click=.25, hp=60),
    "Closed Hat": S("Closed Hat", metal=6, m=SQ6, mf1=7100, mq1=3.2, mhp=9200, mt1=36),                                                       # P
    "Tom Mid": S("Mid Tom", f=(146, 0, 0), t=(100, 0, 0), a=(1, 0, 0), bend=.12, bendT=36, ntype=LP, n=.06, nf=1400, nt=50, click=.25, hp=70),
    "Shaker": ("Eight", "Shaker"),
    "Tom High": S("High Tom", f=(192, 0, 0), t=(85, 0, 0), a=(1, 0, 0), bend=.12, bendT=30, ntype=LP, n=.06, nf=1700, nt=40, click=.25, hp=80),
    "Open Hat": S("Open Hat", metal=6, m=SQ6, mf1=7100, mq1=3.2, mhp=9200, mt1=210),
    "Cowbell": ("Eight", "Cowbell"),
    "Conga": ("Eight", "Conga"),
    "Crash": S("Cymbal", metal=6, m=SQ6, mf1=7100, mq1=2.6, mf2=3440, mq2=2.6, mhp=6200, mt1=360, mt2=420, mb=.55, mstr=.6, mstrT=30),        # P
    "Perc": ("Eight", "Perc"),
    "Ride": S("Cymbal Short", metal=6, m=SQ6, mf1=7100, mq1=3.4, mf2=3440, mq2=3, mhp=7600, mt1=200, mt2=160, mb=.3, mstr=1.3, mstrT=12),
}
SEVEN = {
    "Kick": R("Bass Drum 1", "kick7a", 150, 14, .5, lp=9000), "Rim": R("Rim Shot", "rim7", 20), "Snare": R("Snare Drum 1", "snare7a", 110, 12, .4),
    "Clap": R("Hand Clap", "clap7", 110), "Snare 2": R("Snare Drum 2", "snare7b", 85, 12, .4), "Tom Low": R("Low Tom", "tomlo7", 240, 20, .3),
    "Closed Hat": R("Closed Hat", "hat7", 42, 10, .4, hp=1200), "Tom Mid": R("Mid Tom", "tommid7", 200, 20, .3), "Shaker": R("Tambourine", "tamb7", 140, hp=2000),
    "Tom High": R("High Tom", "tomhi7", 160, 20, .3), "Open Hat": R("Open Hat", "hat7", 270, 20, .3, hp=1200), "Cowbell": R("Cowbell", "bell7", 110, 12, .3),
    "Conga": ("Latin", "Conga"), "Crash": R("Crash", "crash7", 700, 40, .3, hp=250), "Perc": R("Bass Drum 2", "kick7b", 110, 12, .6, lp=9000),
    "Ride": R("Ride", "ride7", 520, 24, .4, hp=350),
}
LATIN = {
    "Kick": R("Low Conga", "congalo", 190), "Rim": R("Mute Hi Conga", "congamute", 32), "Snare": R("High Timbale", "timbhi", 120, 12, .3),
    "Clap": R("Quijada", "quijada", 320, hp=500), "Snare 2": R("Low Timbale", "timblo", 160, 12, .3), "Tom Low": R("Low Bongo", "bongolo", 75),
    "Closed Hat": R("Cabasa", "cabasa", 50, hp=2000), "Tom Mid": ("Eight", "Perc"), "Shaker": R("Maracas", "maracas", 30, hp=2000),
    "Tom High": R("High Bongo", "bongohi", 55), "Open Hat": R("Long Whistle", "whistle", 520, hp=600), "Cowbell": R("High Agogo", "agogohi", 130),
    "Conga": R("Open Hi Conga", "congahi", 130), "Crash": R("Star Chime", "chime", 1200, hp=1200), "Perc": R("Low Agogo", "agogolo", 130),
    "Ride": R("Short Whistle", "whistle", 90, hp=600),
}
LOUNGE = {
    "Kick": S("Bass Drum", kick=1, f=(62.5, 0, 0), t=(100, 0, 0), bend=.16, click=.22, lp=1100, hp=28),                                        # SN
    "Rim": S("Rim Shot", f=(1480, 0, 0), t=(5, 0, 0), a=(1, 0, 0), click=.35, hp=500),                                                        # SN
    "Snare": S("Snare Drum", f=(340, 0, 0), t=(60, 0, 0), a=(1, 0, 0), ntype=BP, n=.95, nf=8200, nq=.5, nt=60, natk=.8, click=.1, hp=140),    # SN
    "Clap": S("Tambourine", ntype=BP, n=1, nf=6500, nq=3, nt=220, natk=1.5, hp=1500),                                                         # SN decay, filter E
    "Snare 2": S("Metallic Beat", metal=3, m=SQL, mf1=5592, mq1=2.6, mt1=50, mhp=900),                                                        # SN
    "Tom Low": S("Low Conga", f=(208, 0, 0), t=(150, 0, 0), a=(1, 0, 0), click=.1, bend=.03),                                                 # SN
    "Closed Hat": S("Hi-Hat", ntype=BP, n=1, nf=9098, nq=2.6, nt=60, natk=.8, hp=2500),                                                       # SN: 45 mH, 6.8 nF
    "Tom Mid": S("Low Bongo", f=(400, 0, 0), t=(40, 0, 0), a=(1, 0, 0), click=.12, bend=.03),                                                 # SN
    "Shaker": S("Maracas", ntype=BP, n=1, nf=9098, nq=2.6, nt=20, natk=3, hp=2500),                                                           # SN
    "Tom High": S("High Bongo", f=(600, 0, 0), t=(40, 0, 0), a=(1, 0, 0), click=.12, bend=.03),                                               # SN
    "Open Hat": S("Hi-Hat Long", ntype=BP, n=1, nf=9098, nq=2.6, nt=170, natk=.8, hp=2500),
    "Cowbell": S("Cowbell", metal=2, m=(555, 800, 0, 0, 0, 0), mf1=1094, mq1=3.2, mt1=60, mstr=.5, mstrT=12, mhp=200),                        # SN: 45 mH, 0.47 uF, 1 k
    "Conga": S("High Conga", f=(312, 0, 0), t=(110, 0, 0), a=(1, 0, 0), click=.1, bend=.03),
    "Crash": S("Cymbal", ntype=BP, n=1, nf=9098, nq=2.2, nt=60, nt2=350, n2=.6, natk=1, hp=2200),                                             # SN
    "Perc": S("Guiro", ntype=BP, n=1, nf=6126, nq=3, nt=9, bursts=15, gap=13, gap2=8, natk=.4, hp=1200),                                      # SN: 77 then 125 scrapes a second
    "Ride": S("Claves", f=(2630, 0, 0), t=(18, 0, 0), a=(1, 0, 0), click=.1, hp=500),                                                         # SN
}
COMBO = {
    "Kick": S("Bass Drum", kick=1, f=(54, 0, 0), t=(190, 0, 0), bend=.36, click=.4, lp=1900, hp=22),                                           # E, Eight's circuit
    "Rim": S("Rim Shot", metal=2, m=(283, 368, 0, 0, 0, 0), mf1=1900, mq1=.6, mt1=30, mhp=700, click=.2),                                     # P
    "Snare": S("Snare Drum", f=(222, 440, 0), t=(52, 44, 0), a=(1, .5, 0), ntype=HP, n=.72, nf=2300, nq=.8, nt=78, natk=.5, click=.2, hp=80),
    "Clap": clap("Hand Clap", 1060, 1.3, 10, 130, .36),
    "Snare 2": S("Snare Dry", f=(244, 480, 0), t=(36, 30, 0), a=(1, .6, 0), ntype=HP, n=.5, nf=3000, nq=.8, nt=44, natk=.4, click=.3, hp=100),
    "Tom Low": S("Low Tom", f=(98, 0, 0), t=(170, 0, 0), a=(1, 0, 0), bend=.14, bendT=60, ntype=LP, n=.07, nf=800, nt=90, click=.2),
    "Closed Hat": S("Closed Hat", metal=6, m=SQC, mf1=6459, mq1=2.4, mhp=7400, mt1=74),                                                       # P
    "Tom Mid": S("Mid Tom", f=(142, 0, 0), t=(125, 0, 0), a=(1, 0, 0), bend=.14, bendT=50, ntype=LP, n=.07, nf=1000, nt=70, click=.2),
    "Shaker": S("Maracas", ntype=HP, n=1, nf=6000, nq=.8, nt=26, natk=5, hp=2000),
    "Tom High": S("High Tom", f=(196, 0, 0), t=(95, 0, 0), a=(1, 0, 0), bend=.14, bendT=42, ntype=LP, n=.07, nf=1300, nt=60, click=.2),
    "Open Hat": S("Open Hat", metal=6, m=SQC, mf1=6459, mq1=2.4, mhp=7400, mt1=300),                                                          # P
    "Cowbell": S("Cowbell", metal=2, m=(555, 800, 0, 0, 0, 0), mf1=3440, mq1=.8, mt1=140, mstr=1.0, mstrT=16, mhp=300),                       # P
    "Conga": S("Low Conga", f=(204, 0, 0), t=(150, 0, 0), a=(1, 0, 0), bend=.05, click=.2),
    "Crash": S("Cymbal", metal=6, m=SQC, mf1=6459, mq1=1.8, mf2=3454, mq2=2.2, mhp=5600, mt1=520, mt2=520, mb=.7, mstr=.6, mstrT=35),         # P
    "Perc": S("Claves", f=(2480, 0, 0), t=(22, 0, 0), a=(1, 0, 0), click=.15, hp=500),
    "Ride": S("Cymbal Short", metal=6, m=SQC, mf1=6459, mq1=2.6, mf2=3454, mq2=3, mhp=6800, mt1=230, mt2=230, mb=.3, mstr=1.4, mstrT=14),
}
POCKET = {
    "Kick": S("Bass Drum", kick=1, f=(66, 0, 0), t=(110, 0, 0), bend=.24, click=.6, lp=3200, hp=34),                                            # E
    "Rim": ("Eight", "Rim"),
    "Snare": S("Snare Drum", f=(208, 0, 0), t=(34, 0, 0), a=(1, 0, 0), ntype=BP, n=1.1, nf=3600, nq=.6, nt=60, natk=.4, click=.25, hp=130),   # P, 100 ms snap
    "Clap": clap("Hand Clap", 910, 1.6, 12, 230, .34, n=4, gap=11),                                                                             # P
    "Snare 2": S("Snare Thin", f=(286, 0, 0), t=(24, 0, 0), a=(1, 0, 0), ntype=BP, n=1.2, nf=5200, nq=.7, nt=42, natk=.4, click=.3, hp=200),
    "Tom Low": ("Six", "Tom Low"),
    "Closed Hat": S("Closed Hat", metal=4, m=SQP, mn=.8, mf1=7120, mq1=6.05, mhp=5000, mt1=40),                                               # P
    "Tom Mid": ("Six", "Tom Mid"),
    "Shaker": ("Eight", "Shaker"),
    "Tom High": ("Six", "Tom High"),
    "Open Hat": S("Open Hat", metal=4, m=SQP, mn=.8, mf1=7120, mq1=6.05, mhp=5000, mt1=300),                                                  # P
    "Cowbell": ("Eight", "Cowbell"),
    "Conga": ("Eight", "Conga"),
    "Crash": S("Cymbal", metal=4, m=SQP, mn=.9, mf1=7120, mq1=6.05, mf2=3450, mq2=6.05, mhp=3000, mt1=450, mt2=700, mb=.8, mstr=.7, mstrT=60),   # P
    "Perc": ("Eight", "Perc"),
    "Ride": S("Cymbal Short", metal=4, m=SQP, mn=.6, mf1=7120, mq1=6.05, mf2=3450, mq2=6.05, mhp=4000, mt1=220, mt2=260, mb=.35, mstr=1.2, mstrT=14),
}
TABLE = dict(Eight=EIGHT, Nine=NINE, Six=SIX, Seven=SEVEN, Latin=LATIN, Lounge=LOUNGE, Combo=COMBO, Pocket=POCKET)


def spec(machine, lane):
    d = TABLE[machine][lane]
    if isinstance(d, tuple):                                         # borrowed: say from whom
        m, l = d
        d = dict(spec(m, l), source=panel.MACHINES.index(m))
    return d


def own(machine):
    return sum(isinstance(v, dict) for v in TABLE[machine].values())


def fl(v):
    return "%.6gf" % float(v) if "." in "%.6g" % float(v) or "e" in "%.6g" % float(v) else "%.6g.0f" % float(v)


def write():
    p = root / "tools/trims.json"
    trims = json.loads(p.read_text()) if p.exists() else {}
    out = ["// Written by tools/sounds.py: do not edit.", "#pragma once", '#include "mc_params.h"', "namespace mc {", "struct Spec {",
           "    const char* name;"]
    ints = ("source", "kick", "rom", "metal", "bursts", "ntype")
    for k, v in BASE.items():
        if k == "name":
            continue
        out.append("    %s %s%s;" % ("int" if k in ints else "float", k, "[%d]" % len(v) if isinstance(v, tuple) else ""))
    out += ["    float gain;", "};", "static const Spec kSound[kMachines][kLanes] = {"]
    for m in panel.MACHINES:
        out.append("  {  // " + m)
        for l in panel.LANES:
            d = spec(m, l)
            cells = [json.dumps(d["name"])]
            for k, v in BASE.items():
                if k != "name":
                    cells.append(str(d[k]) if k in ints else "{" + ",".join(map(fl, d[k])) + "}" if isinstance(v, tuple) else fl(d[k]))
            cells.append(fl(trims.get("%s/%s" % (m, l), 1.0)))
            out.append("    {" + ", ".join(cells) + "},")
        out.append("  },")
    out += ["};", "}"]
    (root / "src/mc_sounds.h").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print("sounds: 128 drums, own sounds " + ", ".join("%s %d" % (m, own(m)) for m in panel.MACHINES))


if __name__ == "__main__":
    write()
