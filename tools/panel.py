"""panel.py - Machinez's parameters and pages, the one list everything else is made from.

    python tools/panel.py        writes src/mc_params.h and plugin.json

The order and the ids are permanent once a version is released: append, never insert.
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
UID, VERSION = "Mcnz", "0.2.0"
DESCRIPTION = ("Eight classic drum machines rebuilt as circuits, on one panel that changes its face with the kit. Mix drums from any of them, "
               "shape each one, play the pads or its 16 step keys, then run it through ten analogue-style filters, fuzz, an old "
               "sampler, phaser, tape echo, gated and spring reverb and a pumping bus. No samples inside.")

MACHINES = ["Eight", "Nine", "Six", "Seven", "Latin", "Lounge", "Combo", "Pocket"]
FACES = MACHINES
LANES = ["Kick", "Rim", "Snare", "Clap", "Snare 2", "Tom Low", "Closed Hat", "Tom Mid", "Shaker", "Tom High", "Open Hat", "Cowbell",
         "Conga", "Crash", "Perc", "Ride"]
LAMPS = 9          # pictures of one lamp: off, chosen, then seven steps of a fading stroke
PATTERNS = ["Empty", "Electro Lab", "Planet Boom", "Miami Low", "Slow Trunk", "Boom Bap", "Half Time", "Acid Floor", "Jack The Box", "Warehouse",
            "Four Deep", "Dub Chord", "Minimal", "New Wave", "Synth Pop", "Freestyle", "Bossa Lounge", "Rhumba Lounge", "Latin Night", "Samba Seven",
            "Disco Six", "Footwork", "Trap Roll", "Motorik"]

params = []        # (id, name, default, min, max, unit, kind, choices, decimals, automatable)


def add(pid, name, v, lo=0.0, hi=100.0, unit="%", kind="float", choices=None, dec=0, auto=True):
    params.append((pid, name, v, lo, hi, unit, kind, choices, dec, auto))


def choice(pid, name, options, v=0, auto=True):
    add(pid, name, v, 0, len(options) - 1, "", "choice", options, auto=auto)


SYNC = ["1/32", "1/16T", "1/16", "1/8T", "1/8", "1/8D", "1/4", "1/4D", "1/2", "1 Bar", "2 Bars", "4 Bars"]
add("volume", "Volume", -3.0, -40.0, 6.0, "dB", dec=1)
choice("kit", "Kit", MACHINES)
# ---- the main filter ----
choice("fmodel", "Filter Model", ["Off", "Round 24", "Bright 24", "Bright 12", "Acid 18", "Scream Low", "Scream Band", "Clean Low", "Clean Band", "Clean High",
                                  "High 24", "Notch"], 1)
add("fcut", "Cutoff", 100, dec=1)
add("fres", "Resonance", 20)
add("fdrive", "Filter Drive", 20)
add("fenv", "Filter Env", 0, -100, 100)
add("fattack", "Filter Attack", 0)
add("fdecay", "Filter Decay", 35)
choice("ftrig", "Filter Trigger", ["Any Drum", "Kick", "Snare", "Hats", "Loudness"])
choice("fshape", "LFO Shape", ["Sine", "Triangle", "Saw Up", "Saw Down", "Square", "Random"])
choice("frate", "LFO Rate", SYNC, 9)
add("fdepth", "LFO Depth", 0)
add("fspread", "LFO Spread", 0)
choice("froute", "Filter Route", ["All Drums", "No Kick", "Kick Only", "Hats", "No Hats", "Snares"])
add("fmix", "Filter Mix", 100)
add("flow", "Low Cut", 0)
add("fbass", "Bass Hold", 40)
# ---- crunch ----
add("fuzz", "Fuzz", 0)
add("ftone", "Fuzz Tone", 55)
add("fkeep", "Fuzz Bass", 60)
add("fzmix", "Fuzz Mix", 100)
choice("sampler", "Sampler", ["Off", "12 Bit", "10 Bit", "8 Bit", "6 Bit"])
add("srate", "Sampler Rate", 26.0, 6.0, 44.0, "kHz", dec=1)
add("sgrit", "Sampler Grit", 40)
add("smix", "Sampler Mix", 100)
add("pmix", "Phaser", 0)
add("prate", "Phaser Rate", 25)
add("pdepth", "Phaser Depth", 60)
add("pfb", "Phaser Edge", 35)
# ---- space ----
add("xamt", "Echo", 60)
choice("xtime", "Echo Time", ["1/16", "1/8T", "1/8", "1/8D", "1/4", "1/4D", "1/2"], 3)
add("xfb", "Echo Repeats", 40)
choice("xheads", "Echo Heads", ["Head 1", "Head 2", "Head 3", "1 + 2", "2 + 3", "1 + 3", "All Three"], 0)
add("xtone", "Echo Tone", 45)
add("xwow", "Echo Wow", 25)
add("xsat", "Echo Heat", 35)
add("xspread", "Echo Width", 60)
choice("rtype", "Reverb Type", ["Plate", "Room", "Gate", "Spring"])
add("ramt", "Reverb", 60)
add("rsize", "Reverb Size", 45)
add("rtone", "Reverb Tone", 55)
add("xsend", "Echo On All", 0)
add("rsend", "Reverb On All", 0)
add("rlow", "Reverb Low Cut", 40)
add("rduck", "Space Duck", 0)
# ---- the bus ----
add("drive", "Desk Drive", 0)
add("glue", "Glue", 0)
add("pump", "Pump", 0)
add("ptime", "Pump Time", 40)
add("bass", "Bass", 0.0, -12, 12, "dB", dec=1)
add("treble", "Treble", 0.0, -12, 12, "dB", dec=1)
add("width", "Width", 100, 0, 200)
# ---- the groove and how it plays ----
choice("run", "Groove Run", ["Off", "With Song", "Always"], 0, auto=False)
choice("pattern", "Pattern", PATTERNS, 1, auto=False)
add("steps", "Steps", 16, 1, 16, "", "int")
add("shuffle", "Shuffle", 0)
add("accent", "Accent", 50)
add("vel", "Velocity", 70)
choice("choke", "Hat Choke", ["Off", "On"], 1)
choice("follow", "Pads Select", ["Off", "Stopped", "Always"], 1)
choice("keys", "Step Keys", ["Play", "Steps"], 0, auto=False)
choice("face", "Face", ["Auto"] + FACES, 0, auto=False)
choice("up", "Upper Keys", ["Kit", "Tuned"], 0)
add("lane", "Selected Drum", 0, 0, 15, "", "int", auto=False)

# the chosen drum's own controls: a mirror of that lane's, so the Q-Links always turn the pad you hit
LANE = [("mach", "Machine"), ("tune", "Tune"), ("decay", "Decay"), ("tone", "Tone"), ("snap", "Snap"), ("cut", "Filter"), ("res", "Reso"), ("env", "Env"),
        ("dirt", "Dirt"), ("echo", "Echo"), ("room", "Reverb"), ("pan", "Pan"), ("level", "Level")]


def lane_params(prefix, name, auto):
    choice(prefix + "mach", name + " Machine", MACHINES, 0, auto=False)
    add(prefix + "tune", name + " Tune", 0.0, -24, 24, "st", dec=1, auto=auto)
    add(prefix + "decay", name + " Decay", 50, dec=1, auto=auto)
    add(prefix + "tone", name + " Tone", 50, auto=auto)
    add(prefix + "snap", name + " Snap", 50, auto=auto)
    add(prefix + "cut", name + " Filter", 0, -100, 100, auto=auto)
    add(prefix + "res", name + " Reso", 20, auto=auto)
    add(prefix + "env", name + " Env", 0, -100, 100, auto=auto)
    add(prefix + "dirt", name + " Dirt", 0, auto=auto)
    add(prefix + "echo", name + " Echo", 0, auto=auto)
    add(prefix + "room", name + " Reverb", 0, auto=auto)
    add(prefix + "pan", name + " Pan", 0, -100, 100, auto=auto)
    add(prefix + "level", name + " Level", 80, auto=auto)


lane_params("e", "Drum", False)
for n, nm in enumerate(LANES):
    lane_params("p%02d" % (n + 1), nm, True)
# the steps: four at a time as one whole number, 0..80 = four digits of 0 (rest), 1 (step), 2 (accent). It survives any host's rounding.
for n, nm in enumerate(LANES):
    for q in range(4):
        add("c%02d%d" % (n + 1, q + 1), "%s Steps %d" % (nm, q + 1), 0, 0, 80, "", "int", auto=False)

KEYS = [("kitprev", "Kit Prev"), ("kitnext", "Kit Next"), ("drumprev", "Drum Prev"), ("drumnext", "Drum Next"), ("patprev", "Pattern Prev"),
        ("patnext", "Pattern Next"), ("go", "Run Key"), ("mode", "Steps Key")]
for pid, nm in KEYS:
    add(pid, nm, 0, 0, 1, "", "bool", auto=False)
for n in range(16):
    add("tap%02d" % (n + 1), "Key %d" % (n + 1), 0, 0, 1, "", "bool", auto=False)
TEXTS = [("tdrum", "Drum Name"), ("tsound", "Sound Name"), ("tkit", "Kit Name"), ("tpat", "Pattern Name"), ("tinfo", "Status")]
for pid, nm in TEXTS:
    add(pid, nm, 0, 0, 1, "", "bool", auto=False)
add("facenow", "Face Shown", 0, 0, len(FACES) - 1, "", "int", auto=False)
for n in range(16):
    add("lamp%02d" % (n + 1), "Lamp %d" % (n + 1), 1 if n == 0 else 0, 0, LAMPS - 1, "", "int", auto=False)
for pid, nm in (("lrun", "Run Lamp"), ("lmode", "Steps Lamp")):
    add(pid, nm, 0, 0, LAMPS - 1, "", "int", auto=False)
# the PADS page, after everything before it. "learn": 0 nothing, 1..16 a drum waits for its pad, 17 reset all.
# "pad..": only shows which pad plays a drum; the map itself is in the plugin's state (and pads.dat beside the plugin).
choice("learn", "Learn", ["Off"] + LANES + ["Reset All"], 0, auto=False)
for n, nm in enumerate(LANES):
    add("pad%d" % n, "Pad " + nm, 36 + n, 0, 128, "", "int", auto=False)

ID = {p[0]: i for i, p in enumerate(params)}
assert len(ID) == len(params) and len({p[1] for p in params}) == len(params), "an id or a name is used twice"
KEY0, LIVE0 = ID["kitprev"], ID["tdrum"]

# ---- pages: (name, function key, sub page), and their columns of four ----------------------------------------------
TABS = [("MACHINE", 0, 0), ("GROOVE", 1, 0), ("SOUNDS", 2, 0), ("TUNE", 2, 1), ("DECAY", 2, 2), ("TONE", 2, 3), ("SNAP", 2, 4),
        ("LEVEL", 3, 0), ("PAN", 3, 1), ("ECHO", 3, 2), ("REVERB", 3, 3), ("DIRT", 3, 4), ("FILTER", 4, 0), ("CUT", 4, 1), ("RESO", 4, 2), ("ENV", 4, 3),
        ("CRUNCH", 5, 0), ("SPACE", 5, 1), ("OUT", 5, 2), ("PADS", 1, 1)]
LANE_PAGES = {"SOUNDS": "mach", "TUNE": "tune", "DECAY": "decay", "TONE": "tone", "SNAP": "snap", "LEVEL": "level", "PAN": "pan", "ECHO": "echo",
              "REVERB": "room", "DIRT": "dirt", "CUT": "cut", "RESO": "res", "ENV": "env"}
BANKS = ["PADS 1-4", "PADS 5-8", "PADS 9-12", "PADS 13-16"]
pages = {
    "MACHINE": [("DRUM", ["etune", "edecay", "etone", "esnap"]), ("SHAPE", ["emach", "ecut", "eres", "edirt"]),
                ("MIX", ["eecho", "eroom", "epan", "elevel"]), ("KIT", ["kit", "fcut", "fres", "volume"])],
    "GROOVE": [("PATTERN", ["pattern", "run", "steps", "shuffle"]), ("PLAY", ["accent", "vel", "choke", "follow"]), ("PANEL", ["keys", "up", "face"])],
    "FILTER": [("FILTER", ["fmodel", "fcut", "fres", "fdrive"]), ("ENVELOPE", ["ftrig", "fenv", "fattack", "fdecay"]),
               ("LFO", ["fshape", "frate", "fdepth", "fspread"]), ("ROUTE", ["froute", "fmix", "fbass", "flow"])],
    "CRUNCH": [("FUZZ", ["fuzz", "ftone", "fkeep", "fzmix"]), ("OLD SAMPLER", ["sampler", "srate", "sgrit", "smix"]), ("PHASER", ["pmix", "prate", "pdepth", "pfb"])],
    "SPACE": [("TAPE ECHO", ["xtime", "xheads", "xfb", "xamt"]), ("TAPE", ["xtone", "xwow", "xsat", "xspread"]),
              ("REVERB", ["rtype", "rsize", "rtone", "ramt"]), ("SENDS", ["xsend", "rsend", "rlow", "rduck"])],
    "OUT": [("BUS", ["drive", "glue", "pump", "ptime"]), ("OUTPUT", ["bass", "treble", "width", "volume"])],
}
pages["PADS"] = []          # tiles, not knobs
for page, what in LANE_PAGES.items():
    pages[page] = [(BANKS[c], ["p%02d%s" % (4 * c + r + 1, what) for r in range(4)]) for c in range(4)]


def generate():
    p = dict(name="Machinez", manufacturer="GreasyCratez", author="GreasyCratez", version=VERSION, format="vst2", kind="instrument", uid=UID, numInputs=0, numOutputs=2,
             category="Drums", file32="VST/machinez-arm32.so", file64="VST/machinez-arm64.so", description=DESCRIPTION,
             url="https://greasy.wtf/cratez", license="MIT")
    p["sdk-version"] = "1.2"
    (root / "plugin.json").write_text(json.dumps(p, indent=2) + "\n", encoding="utf-8")
    src = ["// Written by tools/panel.py: do not edit. The order and the ids are permanent.", "#pragma once", '#include "mpc_plugin.h"',
           "namespace mc {", "enum Param { " + ", ".join("k" + a[0] for a in params) + ", Count };",
           "constexpr int kKey0 = kkitprev, kLive0 = ktdrum, kLaneParams = %d, kLamps = %d, kMachines = %d, kLanes = 16, kPatterns = %d;" % (len(LANE), LAMPS, len(MACHINES), len(PATTERNS)),
           "enum LaneParam { " + ", ".join("L_" + a[0] for a in LANE) + " };",
           "constexpr const char* kMachineName[] = {" + ", ".join(json.dumps(m) for m in MACHINES) + "};",
           "constexpr const char* kLaneName[] = {" + ", ".join(json.dumps(m) for m in LANES) + "};",
           "constexpr const char* kUnit[] = {" + ", ".join(json.dumps(a[5]) for a in params) + "};",
           "inline mpc::Param descriptor(int i) {", "    mpc::Param p;", "    switch (i) {"]
    for i, (pid, name, v, lo, hi, u, k, c, dec, auto) in enumerate(params):
        if k == "choice":
            made = 'mpc::choiceParam("%s","%s",{%s},%d)' % (pid, name, ",".join(json.dumps(t) for t in c), v)
        elif k == "bool":
            made = 'mpc::boolParam("%s","%s",false)' % (pid, name)
        elif k == "int":
            made = 'mpc::intParam("%s","%s",%d,%d,%d,"")' % (pid, name, lo, hi, v)
        else:
            made = 'mpc::floatParam("%s","%s",%.3ff,%.3ff,%.3ff,"",%d)' % (pid, name, lo, hi, v, dec)
        src.append("    case %d: p = %s;%s break;" % (i, made, "" if auto else " p.automatable = false;"))
    src += ["    default: break;", "    }", "    return p;", "}", "}"]
    (root / "src/mc_params.h").write_text("\n".join(src) + "\n", encoding="utf-8")
    print("panel: %d parameters (%d sound, %d keys, %d display), %d tabs" % (len(params), KEY0, LIVE0 - KEY0, len(params) - LIVE0, len(TABS)))


if __name__ == "__main__":
    generate()
