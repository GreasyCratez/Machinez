"""patterns.py - the built-in grooves.  python tools/patterns.py   writes src/mc_patterns.h

One line a drum, sixteen steps: . rest, x step, X accent. These are the common beats of each style, written here; none is a transcription of a record.
"""
from pathlib import Path

import panel

root = Path(__file__).resolve().parents[1]
K, RS, SD, CP, S2, TL, CH, TM, SH, TH, OH, CB, CG, CR, PC, RD = range(16)
P = {
    "Empty": {},
    "Electro Lab": {K: "X..x..x...X..x..", SD: "....X.......X...", CP: "....x.......x..x", CH: "xxXxxxXxxxXxxxXx", CB: "..x..x..x..x.x..", OH: "..............x."},
    "Planet Boom": {K: "X.....x...X.....", SD: "....X.......X...", CP: "....X.......X...", CH: "xxxxxxxxxxxxxxxx", CB: "X.x.xx.xX.x.xx.x", TL: ".............x.x"},
    "Miami Low": {K: "X..X..X....X..x.", SD: "....X.......X...", CP: "....X..x....X..x", CH: "xxXxxxXxxxXxXxXx", OH: "......x.......x.", CB: "x..x..x..x..x.x.", SH: "x.x.x.x.x.x.x.x."},
    "Slow Trunk": {K: "X......x..X.....", CP: "....X.......X...", CH: "x.x.x.x.x.xxx.x.", OH: "..............x.", PC: "...x..x....x..x."},
    "Boom Bap": {K: "X..x...x.xX.....", SD: "....X.......X..x", CH: "X.x.X.x.X.x.X.x.", OH: "......x.........", RS: ".......x........"},
    "Half Time": {K: "X.....x....x....", SD: "........X.......", CP: "........x.......", CH: "X.xxX.x.X.x.X.xx", OH: "..............x.", CG: "...x......x..x.."},
    "Acid Floor": {K: "X...X...X...X...", CP: "....X.......X...", CH: "x.x.x.x.x.x.x.x.", OH: "..X...X...X...X.", RS: "...x..x..x....x.", TL: "..............x."},
    "Jack The Box": {K: "X...X...X...X.x.", CP: "....X.......X..x", CH: "xx.xxx.xxx.xxx.x", OH: "..X...X...X...X.", SD: ".............xxX", TH: "..x..x....x..x..", CB: "x..x..x.x..x..x."},
    "Warehouse": {K: "X...X...X...X...", CH: "xxxxxxxxxxxxxxxx", OH: "..X...X...X...X.", CP: "............X...", RD: "x.x.x.x.x.x.x.x.", TL: "...x..x....x..x.", RS: ".x..x..x..x..x.."},
    "Four Deep": {K: "X...X...X...X...", CP: "....X.......X...", OH: "..X...X...X...X.", CH: "x..xx..xx..xx.xx", SH: "xxXxxxXxxxXxxxXx", CG: "...x..x.......x.", PC: "x..x..x...x.x..."},
    "Dub Chord": {K: "X...X...X...X...", RS: "...x......x.....", CH: "..x...x...x...x.", OH: "..........x.....", SH: "x.xxx.xxx.xxx.xx", CP: "............x..."},
    "Minimal": {K: "X...X...X...X...", RS: "..x..x....x..x..", CH: "..X...X...X...X.", CP: "....x...........", TL: ".......x.......x", SH: "x...x...x...x..."},
    "New Wave": {K: "X...x...X.x.x...", SD: "....X.......X...", CH: "x.x.x.x.x.x.x.x.", TH: "..............x.", TL: "...............x", CR: "X..............."},
    "Synth Pop": {K: "X...X...X...X...", SD: "....X.......X...", CH: "X.xxX.xxX.xxX.xx", CP: "....x.......x.x.", TM: "..........x..x..", CB: "..x...x...x...x."},
    "Freestyle": {K: "X..x..x..x.x....", SD: "....X.......X...", S2: ".......x.x.....x", CH: "x.xxx.xxx.xxx.xx", OH: "..x.......x.....", CB: "X.xx.xx.X.x.xx.x", TH: "............xx..", TL: "..............xx"},
    "Bossa Lounge": {K: "X..xx..xX..xx..x", RS: "X..x..x...x..x..", CH: "x.xxx.xxx.xxx.xx", SH: "xxxxxxxxxxxxxxxx"},
    "Rhumba Lounge": {K: "X.....x.X.....x.", TL: "x..x..x...x.x...", TH: "..x..x..x..x..x.", SH: "X.x.X.x.X.x.X.x.", RD: "X..X..X...X.X...", CB: "X...X...X...X...", PC: "x.......x......."},
    "Latin Night": {K: "...x..xX...x..xX", RS: "x.x...x.x.x...x.", SD: "X..x.x..x..x.xx.", S2: "......x.......xx", TL: "x...x...x...x...", TH: ".xx..xx..xx..xx.", CG: "..xx....x.xx....", CB: "X.x.xx.x.x.xx.x.", CH: "x.x.x.x.x.x.x.x.", SH: "xxxxxxxxxxxxxxxx", TM: "..X.X...X..X..X."},
    "Samba Seven": {K: "X..xX..xX..xX..x", SD: "x.xx.xx.x.xx.x.x", CH: "x.Xxx.Xxx.Xxx.Xx", SH: "XxxxXxxxXxxxXxxx", CB: "X.x..x.xx.x..x.x", TL: "........X...x...", TH: "x.x...x........."},
    "Disco Six": {K: "X...X...X...X...", SD: "....X.......X...", CH: "xx.xxx.xxx.xxx.x", OH: "..X...X...X...X.", TH: "............x...", TL: ".............xx."},
    "Footwork": {K: "X..x..x.X..x..x.", CP: "....X..........X", CH: "..x...x...x...x.", SD: ".......x.x...x..", TL: "x.xx.xx.x.xx.x.x", OH: "..........x....."},
    "Trap Roll": {K: "X......x..x.....", CP: "........X.......", SD: "........X.....x.", CH: "x.x.xxxxx.x.x.xx", OH: "......x.........", PC: "...x........x..."},
    "Motorik": {K: "X.x.X.x.X.x.X.x.", SD: "....X.......X...", CH: "xxxxxxxxxxxxxxxx", OH: "..............x.", SH: "x...x...x...x..."},
}
assert list(P) == panel.PATTERNS


def cells(name):
    out = []
    for lane in range(16):
        s = P[name].get(lane, "." * 16)
        assert len(s) == 16 and set(s) <= set(".xX"), (name, lane, s, len(s))
        for q in range(4):
            out.append(sum(".xX".index(c) * 3 ** i for i, c in enumerate(s[4 * q:4 * q + 4])))
    return out


def write():
    t = ["// Written by tools/patterns.py: do not edit.", "#pragma once", "namespace mc {", "static const unsigned char kPatternCells[%d][64] = {" % len(P)]
    t += ["    {" + ",".join(map(str, cells(n))) + "},   // " + n for n in P] + ["};", "}"]
    (root / "src/mc_patterns.h").write_text("\n".join(t) + "\n", encoding="utf-8", newline="\n")
    print("patterns: %d" % len(P))


if __name__ == "__main__":
    write()
