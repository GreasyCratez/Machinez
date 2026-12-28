"""Machinez's skin: live controls over the Blender plates. The MACHINE page is a film strip of eight plates.

    python tools/make_skin.py build/params.json skins --preview docs/skin-preview
"""
import argparse
import json
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
sdk = Path(os.getenv("MPC_SDK", here.parents[2]))
sys.path.insert(0, str(sdk / "tools"))
from gen_ui import (  # noqa: E402
    Obj, obj, entry, component_definition as comp, action,
    knob_filmstrip_data, overlay_component, knob_overlay_data, dump_json, button_data, hit_button, HIT_IMAGE,
)
import art, gc_mark, panel  # noqa: E402  # gc_mark prints the Greasy.wtf logo via panel_paint.py
import panel_geom as G  # noqa: E402
import faces  # noqa: E402
from knob_indent_line import indent_line_strip  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("params", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--preview", type=Path, required=True)
args = ap.parse_args()
for path in (args.out, args.preview):
    path.mkdir(parents=True, exist_ok=True)

P = json.loads(args.params.read_text(encoding="utf-8"))["params"]
assert len(P) == len(panel.params) and all(p["name"] == q[1] for p, q in zip(P, panel.params)), \
    "panel.py and build/params.json disagree"

ID = panel.ID
CHASSIS = here / "chassis"
PTR = {k: json.loads((CHASSIS / ("pointer_%s.json" % k)).read_text(encoding="utf-8")) for k in ("small", "big")}

WARM = (250, 240, 220)
FOCUS = (232, 128, 48)
DIM, AMBER = (206, 190, 170), (255, 164, 84)
POINTER_FRAMES = 101

# what the previews show in the places the plugin fills in while it plays
TEXT = {"tdrum": "A03  Snare", "tkit": "Eight", "tpat": "Electro Lab", "tsound": "Snare Drum", "tinfo": "Runs with the song"}
SHOW = {ID["lamp%02d" % (n + 1)]: v / (panel.LAMPS - 1.0) for n, v in ((0, 8), (2, 1), (6, 4), (10, 6))}
SHOW[ID["lrun"]] = 1.0
NF = len(panel.FACES)


def handle(i): return "Parameter %d" % i
def rect(*v): return " ".join(str(int(round(x))) for x in v)
def argb(c): return "ff%02x%02x%02x" % tuple(c[:3])
def norm(i): return SHOW.get(i, P[i]["default"])


assets = {}
defs = {"knob overlay": overlay_component("KnobOverlay", knob_overlay_data(False), "ff1c1a18")}
tabs, links, touch = [], [], []
ACTS = [
    action("Mouse Down", "Q-Link", "Data", ""),
    action("Double Click", "Show Overlay", "Data", "knob overlay"),
    action("Enter Pressed", "Show Overlay", "Data", "knob overlay"),
]


def asset(name, make):
    if name not in assets:
        assets[name] = make()
    return name


def frame_of(name, frames, v):
    im = assets[name]
    h = im.height // frames
    f = min(frames - 1, max(0, int(round(v * (frames - 1)))))
    return im.crop((0, f * h, im.width, (f + 1) * h))


def shown(i):
    return TEXT.get(panel.params[i][0], P[i]["display"])


def value_label(col, size, just="left"):
    return obj(
        ("version", 1),
        ("textStyle", obj(
            ("version", 1),
            ("font", obj(("version", 1), ("name", "Titillium Web"), ("style", "SemiBold"), ("height", float(size)))),
            ("colour", argb(col)),
            ("justification", just + " verticallyCentred"),
            ("case", "Original"),
        )),
        ("type", "Value"),
        ("handleName", "Data"),
    )


def focus(w, h, col):
    return entry(
        "focus", "Focus",
        obj(("version", 1), ("backgroundColour", "10ffffff"), ("outlineColour", argb(col)),
            ("backgroundInset", 1.0), ("outlineThickness", 2.0)),
        rect(0, 0, w, h), "No", "Show", "WhenFocussed",
    )


def film(file, frames, animated=False):
    pairs = [("version", 2), ("imageType", "FilmStrip"), ("colour", "0"),
             ("image", file), ("numFrames", frames), ("handleName", "Data")]
    if animated:
        pairs.append(("animated", True))
    return Obj(pairs)


def only(when):
    """arguments that show an entry on some faces only"""
    return ("Show", None) if when is None else ("Hide", ["RangedEnabling/%d/%d/%d/%s" % (when[0], when[1], NF, handle(ID["facenow"]))])


def on_show(when):
    return when is None or when[0] <= face_no <= when[1]


def picture(name, file, frames, i, x, y, when=None):
    im = assets[file]
    w, h = im.width, im.height // frames
    vis, inv = only(when)
    kids.append(entry(name, "Image", film(file, frames), rect(x, y, w, h), "No", vis, "Always",
                      remap=[("Data", handle(i))], invalidating=inv))
    if on_show(when):
        fg.alpha_composite(frame_of(file, frames, norm(i)), (int(x), int(y)))


def still(name, file, x, y):
    im = assets[file]
    kids.append(entry(name, "Image", obj(("version", 2), ("imageType", "Regular"), ("colour", "0"), ("image", file)),
                      rect(x, y, im.width, im.height), "No", "Show", "Always"))
    fg.alpha_composite(im, (int(x), int(y)))


def pointer_strip(kind):
    k = G.SMALL if kind == "small" else G.BIG
    c = k["box"] / 2.0
    return indent_line_strip(
        k["box"], POINTER_FRAMES, (c, c + PTR[kind]["dy"]), (PTR[kind]["rx"], 0), (0, -PTR[kind]["ry"]),
        sweep=G.SWEEP, rho=(0.16, 0.95), width=0.19, depth=1.0, paint=(250, 246, 238),
    )


def live_text(x, y, w, h, s, size, col, just="left"):
    at = {"left": (x, "lm"), "horizontallyCentred": (x + w / 2.0, "mm"), "right": (x + w, "rm")}[just]
    ImageDraw.Draw(fg).text((at[0], y + h / 2.0), s, font=art.font(int(round(size * 0.72)), "bold"), fill=col, anchor=at[1])


def label(i, x, y, w, h, size, col=WARM, just="left", when=None):
    vis, inv = only(when)
    kids.append(entry(P[i]["name"], "Label", value_label(col, size, just), rect(x, y, w, h), "No", vis, "Always", remap=[("Data", handle(i))], invalidating=inv))
    if on_show(when):
        live_text(x, y, w, h, shown(i), size, col, just)


def cell(i, q, kind="big", col=WARM):
    x0, y0, x1, y1 = q
    w, h = x1 - x0, y1 - y0
    k = G.SMALL if kind == "small" else G.BIG
    p, bx = (G.small if kind == "small" else G.big)(q), k["box"]
    kx, ky = p["knob"]
    wx0, wy0, wx1, wy1 = p["window"]
    wide = panel.params[i][0]
    size = 25 if wide == "pattern" else k["value"]
    pad = 9 if kind == "big" else 7
    file = asset("pointer_%s.png" % kind, lambda: pointer_strip(kind))
    text_w = wx1 - wx0 - pad - 3
    key = "cell %d %d %d" % (w, text_w, size)
    if key not in defs:
        defs[key] = comp(ACTS, [
            focus(w, h, FOCUS),
            entry("knob", "Knob", knob_filmstrip_data(file, POINTER_FRAMES), rect(kx - x0 - bx / 2, ky - y0 - bx / 2, bx, bx), "No", "Show", "Always"),
            entry("value", "Label", value_label(col, size), rect(wx0 - x0 + pad, wy0 - y0, text_w, wy1 - wy0), "No", "Show", "Always"),
        ], "00000000")
    kids.append(entry(P[i]["name"], key, obj(("version", 1), ("handleName", "Data")), rect(x0, y0, w, h), "Yes", "Hide", "Always", remap=[("Data", handle(i))]))
    touch.append((len(tabs), P[i]["name"], x0, y0, w, h, None))
    live_text(wx0 + pad, wy0, text_w, wy1 - wy0, shown(i), size, col)
    fg.alpha_composite(frame_of(file, POINTER_FRAMES, norm(i)), (int(kx - bx / 2), int(ky - bx / 2)))


face_no = 0


def begin(plate):
    global bg, fg, kids
    bg = Image.open(CHASSIS / ("plate_%s.png" % plate.lower())).convert("RGBA")
    assert bg.size == (G.W, G.H)
    fg = Image.new("RGBA", bg.size)
    kids = []


def qmap(groups):
    q = {13 + c - 4 * r: v for c, col in enumerate(groups) for r, v in enumerate(col)}
    return Obj(("Q-Link %d" % n, q.get(n, -1)) for n in range(1, 17))


def finish(name, groups, boxes, file, back):
    num = len(tabs)
    _, key, sub = panel.TABS[num]
    assert panel.TABS[num][0] == name
    if file and file not in assets:
        assets[file] = bg.convert("RGB")
    tabs.append(obj(
        ("version", 1),
        ("tabName", name),
        ("fnKeyIndex", key),
        ("fnKeySubIndex", sub),
        ("componentDefinition", comp([], kids, back, bg_image=file) if file else comp([], kids, back)),
        ("qlinkBoundsData", boxes),
    ))
    links.append(obj(("Tab", key + 1), ("SubTab", sub + 1), ("Bank Direction", "Column"), ("Q-Links", qmap(groups))))
    im = bg.copy()
    im.alpha_composite(fg)
    im.convert("RGB").save(args.preview / ("%d-%s.png" % (num + 1, name)))
    d = ImageDraw.Draw(im)
    for b in boxes:
        x, y, w, h = map(int, b.split())
        d.rounded_rectangle((x, y, x + w, y + h), 6, outline=(220, 60, 30), width=2)
    im.convert("RGB").save(args.preview / ("%d-%s (Q-Link frames).png" % (num + 1, name)))


def key(pid, q, when=None):
    """a whole key cap is the touch area; the cap itself is in the plate"""
    x0, y0, x1, y1 = q
    w, h = x1 - x0, y1 - y0
    off = asset("clear_%dx%d.png" % (w, h), lambda: Image.new("RGBA", (w, h), (0, 0, 0, 0)))
    data = obj(("version", 2), ("onImage", off), ("offImage", off), ("buttonId", 1), ("numButtonsInGroup", 1),
               ("handleName", "Data"), ("gestureBehaviour", "Instant"))
    name = "key %d %d" % (w, h)
    defs[name] = comp([], [entry("button", "Button", data, rect(0, 0, w, h), "No", "Show", "Always")], "00000000")
    kids.append(entry(P[ID[pid]]["name"], name, obj(("version", 1), ("handleName", "Data")), rect(x0, y0, w, h), "Yes" if when is None else "No", "Hide", "Always",
                      remap=[("Data", handle(ID[pid]))], invalidating=only(when)[1]))
    touch.append((len(tabs), P[ID[pid]]["name"], x0, y0, w, h, when))


def machine():
    """the live parts of the first page for every face; what is not on the face being pictured is left out of the preview"""
    asset("faces.png", lambda: art.strip([Image.open(CHASSIS / ("plate_%s.png" % f.lower())).convert("RGB").convert("RGBA") for f in faces.NAMES]))
    SHOW[ID["facenow"]] = face_no / (NF - 1.0)
    picture("face", "faces.png", NF, ID["facenow"], 0, 0)
    file = asset("lamp.png", art.lamp)                                # everything to look at first, everything to touch on top of it
    spots = [("lamp%02d" % (n + 1), q[2]) for n, q in enumerate(G.pads())] + [("lrun", G.RUN_LAMP), ("lmode", G.MODE_LAMP)]
    for pid, (lx, ly) in spots:
        picture(P[ID[pid]]["name"], file, panel.LAMPS, ID[pid], round(lx - 20), round(ly - 21))
    for pid, x, y, w, h, size, role in G.TEXTS:
        label(ID[pid], x, y, w, h, size, WARM if role == "main" else AMBER if pid == "tinfo" else DIM)
    for pid, q in G.buttons()[0].items():
        key(pid, q)
    for n, (q, _, _) in enumerate(G.pads()):
        key("tap%02d" % (n + 1), q)


def lit_tile():
    """the tile that waits for its pad"""
    (x0, y0, x1, y1), _ = G.tiles()[0]
    im = Image.new("RGBA", (x1 - x0, y1 - y0))
    ImageDraw.Draw(im).rounded_rectangle((1, 1, x1 - x0 - 2, y1 - y0 - 2), 9, fill=FOCUS + (60,), outline=FOCUS + (255,), width=6)
    return im


def the_pads():
    """a tile a drum and Reset All: each is one button of the Learn choice; the glass shows the pad that plays the drum"""
    asset(HIT_IMAGE, lambda: Image.new("RGBA", (8, 8)))
    asset("tile_on.png", lit_tile)
    learn, count = ID["learn"], len(panel.params[ID["learn"]][7])
    remap = [("Data", handle(learn))]
    for n, ((x0, y0, x1, y1), (gx0, gy0, gx1, gy1)) in enumerate(G.tiles()):
        name = P[ID["pad%d" % n]]["name"] if n < 16 else "Reset All"
        where = rect(x0, y0, x1 - x0, y1 - y0)
        kids.append(entry("lit " + name, "Button", button_data("tile_on.png", HIT_IMAGE, n + 1, count), where, "No", "Show", "Always", remap))
        if n < 16:
            kids.append(entry(name, "Label", value_label(WARM, 40, "horizontallyCentred"), rect(gx0 + 4, gy0, gx1 - gx0 - 8, gy1 - gy0),
                              "No", "Show", "Always", remap=[("Data", handle(ID["pad%d" % n]))]))
            live_text(gx0, gy0, gx1 - gx0, gy1 - gy0, "A%02d" % (n + 1), 40, WARM, "horizontallyCentred")
        kids.append(hit_button("tap " + name, n + 1, count, where, remap))
        touch.append((len(tabs), name, x0, y0, x1 - x0, y1 - y0, None))


def build_page(name, plate):
    begin(plate)
    if name == "MACHINE":
        machine()
    elif name == "PADS":
        the_pads()
    elif plate == "LANES":
        still(name + " title", asset("title_%s.png" % name.lower(), lambda: art.title(name)), 390, 8)
    kind = "small" if name == "MACHINE" else "big"
    groups, boxes = [], []
    for cap, (fx0, fy0, fx1, fy1), col in G.columns(name):
        for i, q in col:
            cell(i, q, kind)
        groups.append([i for i, _ in col])
        boxes.append(rect(fx0 - 2, fy1 + 2, fx1 - fx0 + 4, col[-1][1][3] - fy1) if kind == "small" else
                     rect(fx0 + 3, G.ROW0 - 3, fx1 - fx0 - 6, G.PITCH * (len(col) - 1) + G.CELL_H + 6))
    finish(name, groups, boxes, None if name == "MACHINE" else "page_%s.png" % plate.lower(), "ff201c1a" if name == "MACHINE" else "ff383739")


for name in [t[0] for t in panel.TABS]:
    if name == "MACHINE":
        face_no = 0
        build_page(name, faces.NAMES[0])
    else:
        build_page(name, name if name in G.PLATES else "LANES")
# every other face, for the README and for looking (same entries, so they are dropped again)
keep = (list(tabs), list(links), list(touch))
(args.preview / "faces").mkdir(exist_ok=True)
for face_no, name in enumerate(faces.NAMES):
    begin(name)
    TEXT["tkit"] = TEXT["kit"] = TEXT["emach"] = name
    SHOW[ID["kit"]] = SHOW[ID["emach"]] = face_no / (NF - 1.0)
    machine()
    for _, _, col in G.machine_columns():
        for i, q in col:
            cell(i, q, "small")
    fg.convert("RGB").save(args.preview / "faces" / ("%02d-%s.png" % (face_no + 1, name)))
tabs, links, touch = keep
assert face_no == NF - 1
art.tile_art().save(args.params.parent / "tile_art.png")

# the 16 knobs in the MPC's Program mode: the same as the first page
PROGRAM_MODE = [ids for _, ids in panel.pages["MACHINE"]]

# Overlap & completeness checks
for a in range(len(touch)):
    for b in range(a + 1, len(touch)):
        ta, na, ax, ay, aw, ah, ma = touch[a]
        tb, nb, bx, by, bw, bh, mb = touch[b]
        if ma and mb and (ma[1] < mb[0] or mb[1] < ma[0]):
            continue                                                 # never on the same face
        if ta == tb and ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
            sys.exit("touch areas overlap on page %d: %s / %s" % (ta + 1, na, nb))

placed = {n for _, n, *_ in touch}
placed.add(P[ID["lane"]]["name"])                                     # moved by hitting a pad or with DRUM
placed.add(P[ID["eenv"]]["name"])                                     # a mirror only: the ENV page has every drum's own
placed |= {p[1] for p in panel.params if p[0][0] == "c" and p[0][1:].isdigit()}     # the steps: written with the sixteen keys
missing = [p[1] for p in panel.params[:panel.LIVE0] if p[1] not in placed]
assert not missing, "not on any page: %s" % missing
assert len(tabs) == len(panel.TABS)

total = 0
for name, im in assets.items():
    im.save(args.out / name, optimize=True)
    if not name.startswith("page_"):
        total += im.width * im.height * 4
print("skin: %d images, strips unpack to %.1f MB (pages %.1f MB)" %
      (len(assets), total / 1e6, sum(n.startswith("page_") for n in assets) * 1280 * 628 * 4 / 1e6))

strings = [obj(("key", handle(p["index"])), ("value", p["choices"]))
           for p in P if p["choices"] and panel.params[p["index"]][6] == "choice"]
info = obj(("version", 1), ("type", "CompleteDescription"))
tui = obj(
    ("version", 1),
    ("componentDefinitions", obj(
        ("version", 2),
        ("importFiles", []),
        ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs.items()]),
    )),
    ("replacementStrings", strings),
    ("info", info),
    ("tabs", tabs),
)
q = obj(
    ("version", 4),
    ("info", info),
    ("Screen Mode Q-Links", obj(("version", 4), ("map", links))),
    ("Program Mode Q-Links", qmap([[ID[k] for k in col] for col in PROGRAM_MODE])),
)
for fn, data in (("TUI", obj(("pageData", tui))), ("Q-Links", q)):
    (args.out / (fn + ".json")).write_text(dump_json(data) + "\n", encoding="utf-8")
