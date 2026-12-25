"""What moves on Machinez's faces: lamps, the page titles, and the picture behind the Sounds tile."""
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import panel
import panel_geom as G

HERE = Path(__file__).resolve().parent
N = panel.LAMPS


@lru_cache(None)
def font(size, kind="semi"):
    name = {"semi": "BarlowSemiCondensed-SemiBold.ttf", "medium": "BarlowSemiCondensed-Medium.ttf",
            "black": "TitilliumWeb-Black.ttf", "bold": "TitilliumWeb-Bold.ttf"}[kind]
    return ImageFont.truetype(str(HERE / "fonts" / name), size)


def strip(frames):
    w, h = frames[0].size
    im = Image.new("RGBA", (w, h * len(frames)))
    for i, f in enumerate(frames):
        im.paste(f, (0, i * h))
    return im


def level(f):
    """how bright picture f is: 0 off, 1 the chosen pad, 2.. a stroke fading out"""
    return 0 if f == 0 else .62 if f == 1 else .30 + .70 * (f - 1) / (N - 2)


def lamp(z=40):
    s, out = 4, []
    for f in range(N):
        t = level(f)
        im = Image.new("RGBA", (z * s, z * s))
        if f:
            c = z * s / 2
            glow = Image.new("RGBA", im.size, (255, 44, 20, 0))
            r = (9 + 7 * t) * s
            ImageDraw.Draw(glow).ellipse([c - r, c - r, c + r, c + r], fill=(255, 44, 20, int(190 * t)))
            im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(3.6 * s)))
            d = ImageDraw.Draw(im)
            r = 5.6 * s
            d.ellipse([c - r, c - r, c + r, c + r], fill=(int(150 + 105 * t), int(24 + 70 * t), int(12 + 40 * t), 255))
            r = 2.6 * s
            d.ellipse([c - r, c - r - s, c + r, c + r - s], fill=(255, int(120 + 120 * t), int(80 + 130 * t), int(130 + 120 * t)))
        out.append(im.resize((z, z), Image.LANCZOS))
    return strip(out)


def title(page):
    import panel_paint as P
    im = Image.new("RGBA", (G.W * P.S, 60 * P.S), (*P.HOUSE["panel"], 0))
    P.house_title(im, page)
    return im.resize((G.W, 60), Image.LANCZOS).crop((390, 8, 1216, 54))


def tile_art():
    """the Sounds mode tile: five keys of the sunset, close up, two of them lit"""
    im = Image.open(HERE / "chassis/plate_eight.png").convert("RGB")
    leds, out = lamp(), Image.new("RGB", (372, 152), (12, 11, 12))
    for k, n in enumerate((2, 5, 7, 9, 13)):
        (x0, y0, x1, y1), _, (lx, ly) = G.pads()[n]
        cap = im.crop((x0 - 3, y0 - 3, x1 + 3, y1 + 3)).convert("RGBA")
        if k in (0, 3):
            cap.alpha_composite(leds.crop((0, 40 * (N - 1), 40, 40 * N)), (int(lx - x0 + 3 - 20), int(ly - y0 + 3 - 21)))
        out.paste(cap.convert("RGB").resize((73, 150), Image.LANCZOS), (1 + 74 * k + k // 2, 1))
    return out.resize((1080, 440), Image.LANCZOS)
