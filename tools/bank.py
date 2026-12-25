"""bank.py - Machinez's factory programs: a kit, a groove and the boxes it was plugged into.

    python tools/bank.py            writes src/mc_bank.h (with the volumes in tools/bank_levels.json)
    python tools/bank.py --level    first takes a levelling step from build/bank.txt (written by `probe bank`)

A program: name, kit, groove, then what differs. k_ = lane shorthand: kick_tune=-3, all_room=20, hats_echo=30, snare_mach="Nine".
"""
import json
import math
import sys
from pathlib import Path

import panel

root = Path(__file__).resolve().parents[1]
TARGET, HOT = -19.0, 1.35
GROUP = {"kick": [0], "rim": [1], "snare": [2], "clap": [3], "snare2": [4], "toms": [5, 7, 9], "hat": [6], "open": [10], "hats": [6, 10], "shaker": [8], "bell": [11],
         "conga": [12], "crash": [13], "perc": [14], "ride": [15], "all": list(range(16)), "tomlo": [5], "tommid": [7], "tomhi": [9]}


def prog(name, kit, pattern, **kw):
    v = {}
    for k, x in kw.items():
        g, _, what = k.partition("_")
        ids = ["p%02d%s" % (l + 1, what) for l in GROUP[g]] if what else [k]
        for i in ids:
            p = panel.params[panel.ID[i]]
            y = p[7].index(x) if isinstance(x, str) else x
            assert p[3] <= y <= p[4], (name, i, x)
            v[i] = y
    return name, panel.MACHINES.index(kit), panel.PATTERNS.index(pattern), v


PAN = dict(tomlo_pan=-28, tomhi_pan=28, hats_pan=12, shaker_pan=-22, bell_pan=22, conga_pan=-18, ride_pan=-16, perc_pan=20)
SOFT = dict(tomlo_pan=-20, tomhi_pan=20, shaker_pan=-15, bell_pan=15)
PROGRAMS = [
    # the eight kits as they left the factory
    prog("Eight Stock", "Eight", "Electro Lab"),
    prog("Nine Stock", "Nine", "Four Deep"),
    prog("Six Stock", "Six", "Disco Six"),
    prog("Seven Stock", "Seven", "Synth Pop"),
    prog("Latin Stock", "Latin", "Latin Night"),
    prog("Lounge Stock", "Lounge", "Rhumba Lounge"),
    prog("Combo Stock", "Combo", "New Wave"),
    prog("Pocket Stock", "Pocket", "Motorik"),
    # with the boxes people plug them into
    prog("Robot Parade", "Eight", "Planet Boom", **PAN, clap_room=42, snare_room=30, rtype="Gate", rsize=40, bell_echo=30, xtime="1/8D", glue=25, kick_decay=62),
    prog("Trunk Rattler", "Eight", "Miami Low", **SOFT, kick_decay=86, kick_tune=-1, kick_dirt=26, sampler="12 Bit", sgrit=45, clap_room=36, rtype="Room", glue=35, bass=2.5),
    prog("Slow Chrome", "Eight", "Slow Trunk", kick_decay=92, kick_tune=-3, kick_dirt=18, hats_tone=62, clap_room=30, rtype="Plate", perc_echo=40, glue=30),
    prog("Basement Tape", "Six", "Boom Bap", **SOFT, kick_mach="Eight", kick_decay=58, snare_mach="Seven", sampler="12 Bit", srate=22, sgrit=70, drive=30, glue=45, treble=-3, shuffle=36, kick_dirt=30),
    prog("Twelve Bit Crate", "Seven", "Boom Bap", **SOFT, sampler="12 Bit", srate=26, sgrit=60, all_tune=-3, drive=22, glue=40, shuffle=44, snare_room=24, rtype="Room"),
    prog("Acid Warehouse", "Nine", "Acid Floor", **PAN, fuzz=46, ftone=48, fkeep=85, fzmix=55, glue=40, clap_room=30, rtype="Room", drive=25),
    prog("Squelch Kit", "Six", "Acid Floor", **PAN, kick_mach="Nine", fmodel="Acid 18", fcut=46, fres=78, fdrive=52, fenv=42, fdecay=34, ftrig="Any Drum", froute="No Kick", fshape="Triangle", frate="4 Bars", fdepth=26, glue=30),
    prog("Rodent Floor", "Nine", "Warehouse", **PAN, fuzz=74, ftone=36, fkeep=80, fzmix=72, pump=42, ptime=45, drive=30, glue=45, all_room=14, rtype="Room"),
    prog("Jack Track", "Seven", "Jack The Box", **PAN, kick_mach="Nine", clap_room=34, rtype="Plate", rsize=30, shuffle=22, drive=28, glue=35, bell_echo=26, xtime="1/8"),
    prog("Deep Four", "Nine", "Four Deep", **PAN, conga_mach="Latin", shaker_mach="Latin", perc_mach="Latin", clap_room=36, rim_echo=34, perc_echo=36, xtime="1/8D", xfb=48, xheads="1 + 2", shuffle=28, glue=30, kick_tone=40),
    prog("Harbour Dub", "Nine", "Dub Chord", rim_echo=72, clap_echo=62, open_echo=46, xtime="1/8D", xfb=68, xheads="1 + 3", xtone=34, xwow=45, xsat=55, all_room=16, rim_room=50, rtype="Spring", rsize=66, rtone=36, fmodel="Round 24", fcut=62, fres=30, fshape="Sine", frate="4 Bars", fdepth=22, froute="No Kick", pmix=36, prate=8, hats_tone=36, rduck=30, kick_tone=30),
    prog("Spring Yard", "Combo", "Dub Chord", rim_echo=60, clap_echo=70, bell_echo=60, xtime="1/4D", xfb=60, xheads="All Three", xtone=38, xwow=40, rim_room=62, clap_room=62, rtype="Spring", rsize=58, rtone=44, kick_tone=36, flow=0, glue=25),
    prog("Small Rooms", "Pocket", "Minimal", rim_echo=44, xtime="1/16", xfb=36, tomlo_echo=50, tomlo_tune=5, tommid_tune=-4, hats_tone=58, rtype="Room", rsize=22, all_room=18, glue=30, kick_mach="Nine", kick_decay=36),
    prog("Gated Snare Club", "Seven", "Synth Pop", **PAN, snare_room=70, clap_room=58, toms_room=60, rtype="Gate", rsize=56, rtone=66, glue=28, treble=1.5),
    prog("Cold Wave", "Pocket", "New Wave", snare_room=56, toms_room=62, rtype="Gate", rsize=70, rtone=48, all_tune=-1, pmix=30, prate=16, drive=18, hats_echo=16, xtime="1/8D"),
    prog("Freestyle Night", "Eight", "Freestyle", **PAN, snare_mach="Seven", snare2_mach="Seven", toms_mach="Seven", open_mach="Nine", snare_room=60, snare2_room=60, rtype="Gate", rsize=44, bell_echo=34, xtime="1/8D", glue=30),
    prog("Lounge Lizard", "Lounge", "Bossa Lounge", **SOFT, all_room=26, rtype="Spring", rsize=40, sampler="Off", pmix=22, prate=20, drive=20, treble=-2),
    prog("Quiet Room Box", "Lounge", "Rhumba Lounge", all_room=34, rtype="Plate", rsize=72, rtone=42, rduck=20, kick_decay=60, fmodel="Clean Low", fcut=78, fres=10, drive=14),
    prog("Concrete Lounge", "Lounge", "Motorik", all_tune=-7, fuzz=30, ftone=40, fzmix=60, fkeep=70, kick_decay=66, rtype="Plate", all_room=24, glue=40),
    prog("Rooftop Agogo", "Latin", "Samba Seven", **PAN, kick_mach="Nine", all_room=22, rtype="Room", rsize=50, glue=30),
    prog("Midnight Timbales", "Latin", "Latin Night", **PAN, kick_mach="Eight", kick_decay=60, snare_echo=36, snare2_echo=36, xtime="1/8D", xheads="2 + 3", rtype="Plate", all_room=24, crash_room=50),
    prog("Juke Box", "Eight", "Footwork", **PAN, kick_decay=64, toms_decay=62, glue=45, pump=35, ptime=24, clap_room=26, drive=20, sampler="12 Bit", srate=32),
    prog("Triple Hats", "Eight", "Trap Roll", kick_decay=94, kick_dirt=34, kick_tune=-2, clap_mach="Nine", snare_mach="Nine", hats_tone=60, clap_room=30, rtype="Plate", rsize=40, glue=25, perc_echo=30),
    prog("Half Speed Hero", "Eight", "Half Time", all_tune=-5, sampler="10 Bit", srate=16, sgrit=55, drive=30, glue=50, clap_room=46, rtype="Room", rsize=74, treble=-1.5),
    prog("Pumping Iron", "Nine", "Warehouse", **PAN, pump=82, ptime=58, all_room=24, kick_room=0, rtype="Plate", rsize=60, open_level=88, ride_level=74, glue=40, drive=30),
    prog("Howling Tower", "Six", "Motorik", fmodel="Scream Low", fcut=52, fres=72, fdrive=60, fenv=46, fdecay=28, ftrig="Kick", fshape="Random", frate="1/8", fdepth=30, froute="All Drums", fbass=60, glue=30),
    prog("Talking Hats", "Nine", "Minimal", **PAN, fmodel="Scream Band", fcut=66, fres=68, fdrive=40, froute="Hats", fshape="Triangle", frate="1/4D", fdepth=52, fspread=60, all_room=16, rtype="Room", glue=25),
    prog("Phase Two", "Seven", "Four Deep", **SOFT, pmix=78, prate=14, pdepth=80, pfb=60, rtype="Plate", clap_room=30, glue=30, shuffle=18),
    prog("Crushed Toys", "Pocket", "Disco Six", sampler="6 Bit", srate=11, sgrit=72, all_tune=4, glue=35, all_room=16, rtype="Room", rsize=18),
    prog("Family Reunion", "Eight", "Four Deep", **PAN, snare_mach="Nine", clap_mach="Combo", hats_mach="Six", bell_mach="Lounge", shaker_mach="Lounge", crash_mach="Nine", ride_mach="Seven", toms_mach="Lounge", conga_mach="Latin", perc_mach="Latin", rim_mach="Seven", glue=30, all_room=12, rtype="Room", drive=15),
    prog("Slow Sweep", "Nine", "Warehouse", **PAN, fmodel="Bright 24", fcut=58, fres=46, fdrive=36, fshape="Triangle", frate="4 Bars", fdepth=58, froute="No Kick", fspread=20, glue=35, pump=30, all_room=12, rtype="Room"),
    prog("Broken Radio", "Combo", "Half Time", fmodel="Clean Band", fcut=62, fres=34, fdrive=70, sampler="8 Bit", srate=12, sgrit=60, drive=45, all_room=20, rtype="Spring", glue=45, kick_dirt=30),
]


def write():
    path = root / "tools/bank_levels.json"
    vol = json.loads(path.read_text()) if path.exists() else {}
    if "--level" in sys.argv:
        for line in (root / "build/bank.txt").read_text().splitlines():
            name, loud, hot = line.split("\t")
            step = min(TARGET - float(loud), 20 * math.log10(HOT / max(float(hot), .05)))     # the limiter only shaves the tops
            vol[name] = round(max(-24.0, min(5.0, vol.get(name, -3.0) + step)), 1)
        path.write_text(json.dumps(vol, indent=1) + "\n")
    width = max(len(p[3]) for p in PROGRAMS) + 1
    out = ["// Written by tools/bank.py: do not edit.", "#pragma once", '#include "mc_params.h"', "namespace mc {", "struct BankValue { int id; float value; };",
           "struct BankProgram { const char* name; int kit, pattern, count; BankValue values[%d]; };" % width, "static const BankProgram factoryBank[] = {"]
    for name, kit, pat, v in PROGRAMS:
        v = dict(v, volume=vol.get(name, -3.0))
        out.append('    {"%s", %d, %d, %d, {%s}},' % (name, kit, pat, len(v), ", ".join("{k%s, %s}" % (k, ("%gf" if isinstance(x, float) and x % 1 else "%g") % x) for k, x in v.items())))
    out += ["};", "}"]
    (root / "src/mc_bank.h").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print("bank: %d programs" % len(PROGRAMS))


if __name__ == "__main__":
    write()
