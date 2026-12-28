"""panel_paint.py - the print on every face and page (3x screen pixels), and on the key caps.

    python tools/panel_paint.py [plate ...]     writes tools/chassis/print_<plate>.png, cap_<plate>_<key>.png

The Greasy.wtf mark is drawn with gc_mark (never as text). No maker's name or model number is printed on any face.
"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import faces  # noqa: E402
import gc_mark  # noqa: E402
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

S = 3
OUT = os.path.join(HERE, "chassis")
from panel_paint_colours import HOUSE, SUNSET  # noqa: E402


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def font(size, kind="semi"):
    name = {"semi": "BarlowSemiCondensed-SemiBold.ttf", "medium": "BarlowSemiCondensed-Medium.ttf",
            "black": "TitilliumWeb-Black.ttf", "bold": "TitilliumWeb-Bold.ttf"}[kind]
    return ImageFont.truetype(os.path.join(HERE, "fonts", name), int(round(size * S)))


def width(s, size, kind="semi", track=0.0):
    f = font(size, kind)
    return sum(f.getlength(c) for c in s) / S + track * max(0, len(s) - 1)


def text(d, x, y, s, size, fill, anchor="lm", track=0.0, kind="semi"):
    f = font(size, kind)
    w = width(s, size, kind, track)
    cx = x - w / 2.0 if anchor[0] == "m" else x - w if anchor[0] == "r" else x
    if not track:
        d.text((cx * S, y * S), s, font=f, fill=fill, anchor="l" + anchor[1])
        return w
    for c in s:
        d.text((cx * S, y * S), c, font=f, fill=fill, anchor="l" + anchor[1])
        cx += f.getlength(c) / S + track
    return w


def bar(d, box, fill, r=0):
    d.rounded_rectangle([v * S for v in box], radius=r * S, fill=fill)


def scale(d, x, y, R, ink, soft, bipolar, steps=0):
    r = R * G.PPU
    n = steps if 2 <= steps <= 12 else 11
    for i in range(n):
        a = math.radians(-G.SWEEP / 2.0 + G.SWEEP * i / (n - 1))
        major = i in (0, n - 1) or (n % 2 == 1 and i == n // 2) or 2 <= steps <= 12
        centre = bipolar and n % 2 == 1 and i == n // 2
        p = [(x + q * math.sin(a), y - q * math.cos(a)) for q in (r + 3.5, r + (10 if centre else 9 if major else 7))]
        d.line([(p[0][0] * S, p[0][1] * S), (p[1][0] * S, p[1][1] * S)], fill=ink if major else soft, width=int((3 if centre else 2.1 if major else 1.4) * S))


def ground(col, texture, seed=3):
    rng = np.random.default_rng(seed)
    h, w = G.H * S, G.W * S
    v = np.zeros((h, w), np.float32)
    if texture == "brushed":
        n = rng.normal(0, 1, (h, 90)).astype(np.float32)
        v += np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC), np.float32) * 5.5
    elif texture == "dust":
        for size, a in ((9, 10), (40, 6), (160, 4)):
            n = rng.normal(0, 1, (h // (900 // size) + 2, w // (900 // size) + 2)).astype(np.float32)
            v += np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC), np.float32) * a
    n = (rng.random((h // 2, w // 2)) * 255).astype(np.uint8)
    v += (np.asarray(Image.fromarray(n).resize((w, h), Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.1)), np.float32) - 127) * .05
    return Image.fromarray(np.clip(np.array(col, np.float32)[None, None] + v[..., None], 0, 255).astype(np.uint8))


def name_at(d, x, y, s, size, room, fill, track):
    """a printed name, smaller only when its room is short"""
    while width(s, size, track=track) > room and size > 17:
        size, track = size - .5, max(0, track - .2)
    text(d, x, y, s, size, fill, "lm", track)


def machine(face):
    f = faces.FACES[face]
    im = ground(f["panel"], f["texture"])
    d = ImageDraw.Draw(im)
    ink, soft = f["ink"], f["soft"]
    hink = f["headink"] or ink
    if isinstance(f["header"], tuple):
        bar(d, (0, -40, G.W, 58), f["header"])
    if f["header"] == "walnut":
        rng = np.random.default_rng(4)
        h, w = 60 * S, G.W * S
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / S
        warp = np.asarray(Image.fromarray(rng.normal(0, 1, (5, 30)).astype(np.float32)).resize((w, h), Image.BICUBIC))
        fine = np.asarray(Image.fromarray(rng.normal(0, 1, (h // 2, 60)).astype(np.float32)).resize((w, h), Image.BICUBIC))
        v = np.clip(.5 + .28 * np.sin(yy * .42 + warp * 3 + xx * .004) + .10 * fine, 0, 1)[..., None]
        im.paste(Image.fromarray((np.array((62, 38, 24)) * (1 - v) + np.array((124, 80, 50)) * v).astype(np.uint8)), (0, 0))
    if f["line"]:
        d.line([44 * S, 58 * S, (G.W - 44) * S, 58 * S], fill=f["line"], width=int(3 * S))
    gc_mark.stamp(im, 64 * S, int((G.HEADER_Y - 100 / gc_mark.ASPECT / 2) * S), 100 * S, hink)
    x = 182 + text(d, 182, G.HEADER_Y - 1, "MACHINEZ", 31, hink, "lm", 5, "black") + 18
    base = f["header"] if isinstance(f["header"], tuple) else f["panel"]
    d.line([x * S, (G.HEADER_Y - 14) * S, x * S, (G.HEADER_Y + 14) * S], fill=mix(hink, base, .4), width=int(1.4 * S))
    text(d, x + 18, G.HEADER_Y - 1, face.upper(), 27, hink if f["headink"] else f["accent"], "lm", 4, "black")
    text(d, G.W - 74, G.HEADER_Y, faces.TAG[face], 22, mix(hink, base if isinstance(base, tuple) else (60, 40, 26), .22), "rm", .6, "medium")
    # the knob block
    for cap, (x0, y0, x1, y1), cells in G.machine_columns():
        bar(d, (x0, y0, x1, y1), f["tab"], 3)
        text(d, (x0 + x1) / 2, (y0 + y1) / 2 - .5, cap, 18, f["tabink"], "mm", 2.4)
        for i, cell in cells:
            p, par = G.small(cell), panel.params[i]
            scale(d, *p["knob"], G.SMALL["R"], ink, soft, par[3] < 0, len(par[7]) if par[6] == "choice" else 0)
            name_at(d, *p["name"], G.short(i), G.SMALL["name"], 118, ink, 1.0)
    rects, caps = G.buttons()
    for t, x, y in caps:
        w = text(d, x, y, t, 21, ink, "mm", 1.8)
        for a, b in ((x - 58, x - w / 2 - 8), (x + w / 2 + 8, x + 58)):
            if b - a > 6:
                d.line([a * S, y * S, b * S, y * S], fill=soft, width=int(1.3 * S))
    bar(d, (44, 440, G.W - 44, 442), f["accent"])
    pads = G.pads()
    for g in range(1, 4):                                            # the four quarters of a bar
        x0 = pads[4 * g][0][0] - 4
        d.line([x0 * S, 446 * S, x0 * S, 612 * S], fill=mix(soft, f["panel"], .3), width=int(1.4 * S))
    for n, (_, nm, _) in enumerate(pads):
        text(d, nm[0], nm[1], G.TAGS[n], 20.5, ink, "mm")
    im.save(os.path.join(OUT, "print_%s.png" % face.lower()))
    if f["header"] == "walnut":
        im.crop((0, 0, G.W * S, 60 * S)).save(os.path.join(OUT, "print_%s_rail.png" % face.lower()))
    for k, (x0, y0, x1, y1) in rects.items():
        cap_print("%s_%s" % (face.lower(), k), x1 - x0, y1 - y0, *((f["dice"], f["dink"]) if k == "go" else (f["button"], f["bink"])), k)


def cap_print(file, w, h, base, ink, key):
    im = Image.new("RGB", (w * S, h * S), base)
    d = ImageDraw.Draw(im)
    cx, cy = w / 2.0, h / 2.0
    if key.endswith("prev") or key.endswith("next"):
        q = -1 if key.endswith("prev") else 1
        d.polygon([((cx - 8 * q) * S, (cy - 12) * S), ((cx + 11 * q) * S, cy * S), ((cx - 8 * q) * S, (cy + 12) * S)], fill=ink)
    elif key == "go":                                                # a lamp sits at the left
        text(d, cx + 18, cy - .5, "START / STOP", 26, ink, "mm", 1.2, "black")
    else:
        text(d, cx, cy + 12, "STEPS", 26, ink, "mm", 1.2, "black")
    im.save(os.path.join(OUT, "cap_%s.png" % file))


def frame(d, box, title, c=HOUSE, col=0):
    x0, y0, x1, y1 = box
    tab, tabink = SUNSET[col]
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=9 * S, outline=c["soft"], width=int(1.4 * S))
    w = width(title, 19, track=1.8)
    d.rounded_rectangle([x0 * S, y0 * S, (x0 + w + 30) * S, (y0 + G.TAB_H) * S], radius=9 * S, fill=tab)
    d.rectangle([x0 * S, (y0 + 12) * S, (x0 + 12) * S, (y0 + G.TAB_H) * S], fill=tab)
    d.rectangle([(x0 + w + 18) * S, y0 * S, (x0 + w + 30) * S, (y0 + 12) * S], fill=tab)
    text(d, x0 + 15, y0 + G.TAB_H / 2.0 - 0.5, title, 19, tabink, "lm", 1.8)


def house_title(im, page, s=S):
    """page name and one line about it: printed on pages with their own plate, laid over the shared LANES plate by the skin"""
    d = ImageDraw.Draw(im)
    c = HOUSE
    text(d, 400, G.HEADER_Y, G.SUBTITLE[page], 22, c["soft"], "lm", .4, "medium")
    text(d, G.W - 74, G.HEADER_Y, page, 23, c["accent"], "rm", 3.2)


def house(plate):
    c = HOUSE
    im = ground(c["panel"], "matte", 5)
    d = ImageDraw.Draw(im)
    gc_mark.stamp(im, 64 * S, int((G.HEADER_Y - 100 / gc_mark.ASPECT / 2) * S), 100 * S, c["ink"])
    x = 182 + text(d, 182, G.HEADER_Y - 1, "MACHINEZ", 31, c["ink"], "lm", 5, "black") + 18
    d.line([x * S, (G.HEADER_Y - 14) * S, x * S, (G.HEADER_Y + 14) * S], fill=c["soft"], width=int(1.4 * S))
    d.line([44 * S, 57 * S, (G.W - 44) * S, 57 * S], fill=c["accent"], width=int(2 * S))
    page = "LEVEL" if plate == "LANES" else plate
    if plate != "LANES":
        house_title(im, page)
    for n, (cap, box, cells) in enumerate(G.columns(page)):
        frame(d, box, cap, col=n)
        for i, cell in cells:
            p, par = G.big(cell), panel.params[i]
            scale(d, *p["knob"], G.BIG["R"], c["ink"], c["soft"], par[3] < 0, len(par[7]) if par[6] == "choice" else 0)
            name_at(d, *p["name"], G.short(i), G.BIG["name"], 172, c["ink"], 1.4)
    if plate == "PADS":
        for n, (box, _) in enumerate(G.tiles()):
            frame(d, box, panel.LANES[n].upper() if n < 16 else "RESET ALL", col=n % 6 % 4 if n < 16 else 0)
        x0, y0, x1, y1 = G.tiles()[16][0]
        for k, line in enumerate(("Every pad", "as built")):
            text(d, (x0 + x1) / 2, y0 + 80 + 34 * k, line, 26, c["ink"], "mm", .3, "medium")
    for col, title, lines in G.NOTES.get(plate, []):
        x = 44 + 300 * col
        frame(d, (x, G.COL_TOP, x + 292, G.COL_BOT), title, col=col)
        y = G.COL_TOP + 62
        for line in lines:
            text(d, x + 20, y, line, 23, c["ink"], "lm", .2, "medium")
            y += 33 if line else 17
    im.save(os.path.join(OUT, "print_%s.png" % plate.lower()))


def job(p):
    (machine if p in faces.FACES else house)(p)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    todo = [p for p in G.PLATES if p in sys.argv[1:]] or G.PLATES
    with ProcessPoolExecutor(6) as ex:
        list(ex.map(job, todo))
    print("print: %d plates" % len(todo))
