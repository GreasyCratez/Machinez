"""panel_geom.py - where everything sits on Machinez's pages, in final screen pixels (1280 x 628). The print painter, the
Blender bake and the skin all read this file. The camera is orthographic, tilted TILT degrees: rectangles stay rectangles."""
import math

import faces
import panel

W, H = 1280, 628
PPU, TILT = 100.0, 15.0
CT = math.cos(math.radians(TILT))
PANEL_Z = 0.42
CHEEK = 36
SWEEP = 270.0
HEADER_Y = 32

# ---- the MACHINE page: the same sixteen knobs on every face -------------------------------------------------------
SMALL = dict(R=.25, H=.30, box=56, name=20, value=24)
BIG = dict(R=.33, H=.37, box=72, name=22, value=28)
KX, KW, KP, KY, KPY, KH = 462, 188, 195, 92, 84, 80
TAGS = ["KICK", "RIM", "SNARE", "CLAP", "SNR 2", "TOM L", "HAT C", "TOM M", "SHAKER", "TOM H", "HAT O", "BELL", "CONGA", "CRASH", "PERC", "RIDE"]


def machine_cell(c, r):
    x, y = KX + KP * c, KY + KPY * r
    return (x, y, x + KW, y + KH)


def small(cell):
    x0, y0, x1, y1 = cell
    return dict(knob=(x0 + 30, y0 + 44), name=(x0 + 66, y0 + 16), window=(x0 + 64, y0 + 32, x1 - 4, y0 + 70))


def machine_columns():
    return [(cap, (KX + KP * c, 66, KX + KP * c + KW, 86), [(panel.ID[p], machine_cell(c, r)) for r, p in enumerate(ids)])
            for c, (cap, ids) in enumerate(panel.pages["MACHINE"])]


GLASS = (52, 72, 444, 244)
# the five live texts: (parameter, x, y, w, h, size, colour role)
TEXTS = [("tdrum", 66, 78, 236, 28, 26, "dim"), ("tkit", 66, 104, 240, 42, 42, "main"), ("tpat", 66, 146, 364, 32, 31, "main"),
         ("tsound", 66, 178, 364, 32, 31, "main"), ("tinfo", 66, 211, 364, 28, 25, "dim")]
RUN_LAMP, MODE_LAMP = (78, 386), (382, 367)


def buttons():
    """the steppers, RUN and STEPS: {parameter: rectangle}, and the captions over them [(text, x, y)]"""
    out, cap = {}, []
    for n, (t, a, b) in enumerate((("KIT", "kitprev", "kitnext"), ("DRUM", "drumprev", "drumnext"), ("PATTERN", "patprev", "patnext"))):
        x = 52 + 134 * n
        out[a], out[b] = (x, 278, x + 58, 336), (x + 66, 278, x + 124, 336)
        cap.append((t, x + 62, 263))
    out["go"], out["mode"] = (52, 352, 310, 420), (320, 352, 444, 420)
    return out, cap


def pads():
    """sixteen (touch and cap rectangle, name position, lamp centre)"""
    return [((round(x), 472, round(x) + 67, 610), (round(x) + 33.5, 455), (round(x) + 33.5, 492)) for x in (47 + 74.5 * n for n in range(16))]


# ---- the other pages ------------------------------------------------------------------------------------------------
COL_TOP, COL_BOT, TAB_H = 64, 620, 26
ROW0, PITCH, CELL_H, WIN_H = 98, 129, 124, 42


def tiles():
    """PADS: six across, three down; a tile a drum and the last one Reset All. [(tile rectangle, glass rectangle)]"""
    out = []
    for n in range(17):
        x, y = 44 + 199 * (n % 6), 70 + 182 * (n // 6)
        out.append(((x, y, x + 193, y + 174), (x + 16, y + 68, x + 177, y + 140)))
    return out


def columns_x(page):
    return 44, 292, 8


def big(cell):
    x0, y0, x1, y1 = cell
    return dict(knob=(x0 + 50, y0 + 66), name=(x0 + 104, y0 + 36), window=(x0 + 100, y0 + 56, x1 - 9, y0 + 56 + WIN_H))


def columns(page):
    if page == "MACHINE":
        return machine_columns()
    x0, w, gap = columns_x(page)
    out = []
    for c, (cap, ids) in enumerate(panel.pages[page]):
        x = x0 + (w + gap) * c
        out.append((cap, (x, COL_TOP, x + w, COL_BOT), [(panel.ID[p], (x + 5, ROW0 + PITCH * r, x + w - 5, ROW0 + PITCH * r + CELL_H)) for r, p in enumerate(ids)]))
    return out


NAMES = {"emach": "MACHINE", "ecut": "FILTER", "eres": "RESO", "edirt": "DIRT", "epan": "PAN", "elevel": "LEVEL", "etune": "TUNE", "edecay": "DECAY", "etone": "TONE",
         "esnap": "SNAP", "eecho": "ECHO", "eroom": "REVERB", "fmodel": "MODEL", "fdrive": "DRIVE", "fenv": "AMOUNT", "fattack": "ATTACK", "fdecay": "DECAY",
         "ftrig": "TRIGGER", "fshape": "SHAPE", "frate": "RATE", "fdepth": "DEPTH", "fspread": "SPREAD", "froute": "ROUTE", "fmix": "MIX", "fbass": "BASS HOLD",
         "ftone": "TONE", "fkeep": "KEEP BASS", "fzmix": "MIX", "srate": "RATE", "sgrit": "GRIT", "smix": "MIX", "pmix": "MIX", "prate": "RATE", "pdepth": "DEPTH", "pfb": "EDGE",
         "xtime": "TIME", "xheads": "HEADS", "xfb": "REPEATS", "xamt": "LEVEL", "xtone": "TONE", "xwow": "WOW", "xsat": "HEAT", "xspread": "WIDTH", "rtype": "TYPE",
         "rsize": "SIZE", "rtone": "TONE", "ramt": "LEVEL", "xsend": "ECHO ON ALL", "rsend": "REVERB ON ALL", "rlow": "REVERB LOW CUT", "rduck": "DUCK", "drive": "DRIVE",
         "ptime": "PUMP TIME", "run": "RUN", "choke": "HAT CHOKE", "follow": "PADS SELECT", "keys": "STEP KEYS", "up": "UPPER KEYS"}


def short(i):
    pid, name = panel.params[i][:2]
    return panel.LANES[int(pid[1:3]) - 1].upper() if pid[:1] == "p" and pid[1:3].isdigit() else NAMES.get(pid, name.upper())


NOTES = {
    "GROOVE": [(3, "THE GROOVE", ["START / STOP on the", "first page runs it. It", "locks to the song.", "", "Press STEPS and the 16", "keys write the chosen", "drum: once is a step,",
                                  "twice an accent, three", "times takes it away.", "", "PATTERN loads one of 24", "beats over your steps."])],
    "CRUNCH": [(3, "WHY THESE", ["Acid and techno ran the", "drums through a hot", "distortion pedal.", "", "Hip hop took them from a", "12 bit sampler. Tune the", "drums down and it bites.",
                                 "", "Dub techno moved them", "through a slow phaser."])],
    "OUT": [(2, "THE PUMP", ["Each kick pushes all the", "other drums and the", "echoes down, then lets", "them swell back.", "", "PUMP is how far, PUMP", "TIME how slowly.", "",
                             "GLUE is a slow bus", "compressor. DRIVE is a", "warm mixing desk."]),
            (3, "ON THE PADS", ["A01 to A16 are the 16", "drums. Hit one and the", "MACHINE knobs turn it.", "", "KIT changes all of them.", "MACHINE swaps only the", "chosen drum.",
                                "", "UPPER KEYS: Tuned plays", "the chosen drum up the", "keys from C3."])],
}
PLATES = list(faces.NAMES) + ["GROOVE", "LANES", "FILTER", "CRUNCH", "SPACE", "OUT", "PADS"]               # LANES: every page of sixteen knobs
SUBTITLE = {"GROOVE": "sixteen steps, sixteen drums", "SOUNDS": "which machine each drum comes from", "TUNE": "in semitones", "DECAY": "how long each drum rings",
            "TONE": "dark to bright", "SNAP": "the attack: click, wires, bursts", "LEVEL": "the mix", "PAN": "left and right", "ECHO": "how much goes to the tape echo",
            "REVERB": "how much goes to the reverb", "DIRT": "a hot input on each drum", "FILTER": "the big one, for the whole kit or part of it",
            "CUT": "each drum's own filter: left low pass, right high pass", "RESO": "resonance of each drum's filter", "ENV": "each hit moves its own filter",
            "CRUNCH": "fuzz, an old sampler, a slow phaser", "SPACE": "a tape echo with three heads, four reverbs", "OUT": "pump, glue, tone",
            "PADS": "tap a drum, then hit the pad you want for it"}
