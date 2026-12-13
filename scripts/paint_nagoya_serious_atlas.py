#!/usr/bin/env python3
"""
Paints realistic, weathered, desaturated 512x512 Japanese Urban Textures
for a serious Nintendo 3DS game (SMT IV / Tetsudou Nippon / A-Train 3D / Shenmue vibe).
No cartoon colors, no bright neon blocks — real grime, rain streaks, asphalt aggregate,
muted architectural tiles, dark reflective glass with blinds/curtains, weathered concrete.
"""

import os
import random
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "assets", "scene_nagoya_street")
os.makedirs(OUT_DIR, exist_ok=True)
rng = random.Random(42)


def add_grain(im, box, strength=10):
    px = im.load()
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b, a = px[x, y]
            n = rng.randint(-strength, strength)
            px[x, y] = (
                max(0, min(255, r + n)),
                max(0, min(255, g + n)),
                max(0, min(255, b + n)),
                a,
            )


def add_rain_grime(im, box, top_dark=0.78, streaks=14):
    """Adds subtle realistic Japanese urban weathering & vertical rain-stain streaks."""
    px = im.load()
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    # Subtle darkening near top/bottom edges (baked edge grime)
    for y in range(y0, y1):
        t = (y - y0) / h
        f = 1.0 - (1.0 - top_dark) * max(0.0, 1.0 - t * 4.5)
        f *= 1.0 - 0.14 * max(0.0, (t - 0.82) / 0.18)
        for x in range(x0, x1):
            r, g, b, a = px[x, y]
            px[x, y] = (int(r * f), int(g * f), int(b * f), a)
    # Subtle vertical rain streaks
    for _ in range(streaks):
        sx = rng.randint(x0 + 2, x1 - 3)
        slen = rng.randint(int(h * 0.2), int(h * 0.75))
        for dy in range(slen):
            fade = 1.0 - (dy / slen)
            f = 1.0 - 0.16 * fade
            r, g, b, a = px[sx, y0 + dy]
            px[sx, y0 + dy] = (int(r * f), int(g * f), int(b * f), a)


def paint_serious_nagoya_atlas():
    W, H = 512, 512
    im = Image.new("RGBA", (W, H), (64, 66, 70, 255))
    d = ImageDraw.Draw(im)

    # 1. WEATHERED CHARCOAL KAWARA ROOF TILES (0, 0, 128, 128)
    d.rectangle([0, 0, 127, 127], fill=(44, 48, 54, 255))
    for y in range(0, 128, 14):
        d.line([0, y + 13, 127, y + 13], fill=(24, 27, 32, 255), width=2)
        for x in range(0, 128, 12):
            v = rng.randint(-6, 6)
            d.rectangle([x + 1, y + 1, x + 10, y + 11], fill=(54 + v, 58 + v, 65 + v, 255))
            d.line([x + 1, y + 2, x + 10, y + 2], fill=(74, 79, 86, 255))
    add_grain(im, (0, 0, 128, 128), 6)

    # 2. DARK WEATHERED JAPANESE WOOD / SIDING (128, 0, 256, 128)
    d.rectangle([128, 0, 255, 127], fill=(68, 56, 48, 255))
    for x in range(128, 256, 8):
        v = rng.randint(-5, 5)
        d.rectangle([x + 1, 0, x + 6, 127], fill=(78 + v, 65 + v, 55 + v, 255))
        d.line([x, 0, x, 127], fill=(42, 34, 29, 255))
    add_grain(im, (128, 0, 256, 128), 7)
    add_rain_grime(im, (128, 0, 256, 128), 0.80, 10)

    # 3. MUTED NAGOYA MANSION ARCHITECTURAL TILES (256, 0, 384, 128)
    # Realistic desaturated warm-grey/sandstone Japanese mansion tile grid
    d.rectangle([256, 0, 383, 127], fill=(154, 142, 128, 255))
    for y in range(0, 128, 10):
        d.line([256, y, 383, y], fill=(118, 108, 98, 255))
        off = 10 if (y // 10) % 2 else 0
        for x in range(256 + off, 384, 20):
            v = rng.randint(-7, 7)
            d.rectangle([x + 1, y + 1, min(383, x + 19), min(127, y + 9)],
                        fill=(156 + v, 144 + v, 130 + v, 255))
    add_grain(im, (256, 0, 384, 128), 6)
    add_rain_grime(im, (256, 0, 384, 128), 0.76, 16)

    # 4. WEATHERED STUCCO PLASTER + CONCRETE BLOCK WALL (384, 0, 512, 128)
    # Upper muted warm-grey stucco (384, 0, 511, 63)
    d.rectangle([384, 0, 511, 63], fill=(182, 176, 164, 255))
    add_grain(im, (384, 0, 512, 64), 8)
    add_rain_grime(im, (384, 0, 512, 64), 0.78, 12)
    # Weathered concrete block wall with subtle moss at bottom (384, 64, 511, 127)
    d.rectangle([384, 64, 511, 127], fill=(134, 136, 138, 255))
    for y in range(64, 128, 16):
        d.line([384, y, 511, y], fill=(92, 95, 98, 255), width=2)
        off = 14 if ((y - 64) // 16) % 2 else 0
        for x in range(384 + off, 512, 28):
            d.line([x, y, x, y + 16], fill=(92, 95, 98, 255), width=2)
    add_grain(im, (384, 64, 512, 128), 9)
    # Subtle dampness/moss near ground line
    for y in range(114, 128):
        f = (y - 114) / 14.0
        for x in range(384, 512):
            r, g, b, a = im.getpixel((x, y))
            im.putpixel((x, y), (int(r*(1-0.25*f)), int(g*(1-0.15*f)), int(b*(1-0.28*f)), a))

    # 5. REALISTIC DARK TINTED JAPANESE WINDOWS W/ BLINDS & SKY REFLECTION (0, 128, 128, 256)
    d.rectangle([0, 128, 127, 255], fill=(56, 60, 66, 255))  # anodized aluminum frame
    d.rectangle([7, 135, 120, 248], fill=(32, 38, 46, 255))  # dark interior glass
    # Subtle interior curtain/blinds silhouette on left pane, dim warm room hint on right
    for by in range(140, 210, 6):
        d.line([10, by, 58, by], fill=(58, 62, 68, 255), width=2)
    d.rectangle([68, 140, 117, 244], fill=(42, 46, 52, 255))
    # Soft gradient sky reflection across glass
    for y in range(136, 200):
        t = 1.0 - (y - 136) / 64.0
        for x in range(8, 120):
            r, g, b, a = im.getpixel((x, y))
            im.putpixel((x, y), (min(255, int(r + 42*t)), min(255, int(g + 48*t)), min(255, int(b + 58*t)), a))
    # Aluminum center mullion
    d.rectangle([61, 132, 66, 250], fill=(74, 78, 84, 255))

    # 6. MUTED NAVY/BURGUNDY STOREFRONT AWNING + REALISTIC CAFE GLASS (128, 128, 256, 256)
    # Muted Japanese kissaten/bakery awning (deep navy & warm off-white, weathered)
    for idx, x in enumerate(range(128, 256, 16)):
        col = (44, 58, 82, 255) if idx % 2 == 0 else (196, 188, 174, 255)
        d.rectangle([x, 128, x + 15, 191], fill=col)
    add_grain(im, (128, 128, 256, 192), 6)
    add_rain_grime(im, (128, 128, 256, 192), 0.72, 10)
    # Warm dim interior storefront glass (128, 192, 255, 255)
    d.rectangle([128, 192, 255, 255], fill=(74, 64, 52, 255), outline=(44, 42, 44, 255), width=4)
    d.rectangle([136, 200, 247, 247], fill=(138, 114, 82, 255))
    d.line([172, 194, 172, 253], fill=(44, 42, 44, 255), width=4)
    d.line([212, 194, 212, 253], fill=(44, 42, 44, 255), width=4)
    add_grain(im, (128, 192, 256, 256), 5)

    # 7. REALISTIC WEATHERED JAPANESE ASPHALT ROAD + WORN CROSSWALK + SIDEWALK (256, 128, 512, 384)
    # Road asphalt with aggregate & subtle tire wear (256, 128, 383, 255)
    d.rectangle([256, 128, 383, 255], fill=(58, 60, 64, 255))
    d.rectangle([256, 146, 383, 172], fill=(50, 52, 56, 255))  # tire track 1
    d.rectangle([256, 212, 383, 238], fill=(50, 52, 56, 255))  # tire track 2
    d.rectangle([256, 189, 383, 195], fill=(186, 184, 178, 255))  # worn white lane line
    add_grain(im, (256, 128, 384, 256), 11)

    # Worn Zebra Crosswalk (384, 128, 511, 255)
    d.rectangle([384, 128, 511, 255], fill=(58, 60, 64, 255))
    for cy in range(136, 250, 22):
        d.rectangle([392, cy, 504, cy + 12], fill=(184, 182, 176, 255))
    add_grain(im, (384, 128, 512, 256), 12)

    # Realistic Grey Interlocking Concrete Sidewalk + Muted Yellow Tactile Paving (256, 256, 511, 383)
    d.rectangle([256, 256, 511, 383], fill=(138, 140, 142, 255))
    for gy in range(256, 384, 20):
        d.line([256, gy, 511, gy], fill=(104, 106, 110, 255), width=2)
    for gx in range(256, 512, 20):
        d.line([gx, 256, gx, 383], fill=(104, 106, 110, 255), width=2)
    # Realistic slightly weathered yellow tactile blocks
    d.rectangle([256, 256, 511, 280], fill=(192, 158, 58, 255))
    for tx in range(262, 506, 14):
        d.rectangle([tx, 261, tx + 7, 266], fill=(154, 124, 42, 255))
        d.rectangle([tx, 270, tx + 7, 275], fill=(154, 124, 42, 255))
    add_grain(im, (256, 256, 512, 384), 8)

    # 8. REALISTIC JAPANESE VENDING MACHINE (0, 256, 128, 448)
    d.rectangle([0, 256, 127, 447], fill=(208, 210, 212, 255), outline=(42, 44, 48, 255), width=3)
    d.rectangle([10, 268, 117, 366], fill=(224, 222, 208, 255), outline=(56, 58, 62, 255), width=2)
    can_cols = [(164, 52, 52, 255), (56, 118, 168, 255), (68, 132, 72, 255), (186, 144, 54, 255)]
    for ri, sy in enumerate([278, 308, 338]):
        d.line([12, sy + 20, 115, sy + 20], fill=(128, 132, 138, 255), width=2)
        for ci in range(6):
            cx = 18 + ci * 16
            d.rectangle([cx, sy, cx + 10, sy + 17], fill=can_cols[(ri * 3 + ci) % len(can_cols)], outline=(38, 40, 44, 255))
    d.rectangle([12, 376, 72, 392], fill=(156, 46, 48, 255))
    d.rectangle([16, 404, 110, 434], fill=(28, 30, 34, 255))
    add_grain(im, (0, 256, 128, 448), 5)

    # 9. NAGOYA BUS STOP SIGN + WEATHERED AD PANEL (128, 256, 256, 512)
    d.rectangle([128, 256, 255, 383], fill=(32, 82, 146, 255), outline=(212, 214, 216, 255), width=5)
    d.ellipse([142, 270, 242, 370], fill=(216, 218, 220, 255), outline=(32, 82, 146, 255), width=4)
    d.rectangle([144, 306, 240, 334], fill=(32, 82, 146, 255))
    d.rectangle([168, 313, 216, 327], fill=(216, 218, 220, 255))
    # Muted bus shelter map/timetable panel (128, 384, 255, 511)
    d.rectangle([128, 384, 255, 511], fill=(208, 206, 198, 255), outline=(48, 52, 58, 255), width=4)
    d.rectangle([140, 396, 244, 462], fill=(172, 184, 192, 255))
    d.line([144, 428, 240, 428], fill=(32, 82, 146, 255), width=4)
    d.line([184, 398, 184, 460], fill=(168, 62, 58, 255), width=3)
    d.rectangle([142, 472, 240, 482], fill=(56, 60, 66, 255))
    d.rectangle([142, 488, 212, 498], fill=(94, 98, 104, 255))
    add_grain(im, (128, 256, 256, 512), 5)

    # 10. WEATHERED AC UNIT, POSTBOX, REALISTIC OLIVE/GREEN FOLIAGE (256, 384, 512, 512)
    # AC Outdoor Unit (室外機) (256, 384, 352, 448)
    d.rectangle([256, 384, 351, 447], fill=(184, 186, 184, 255), outline=(58, 60, 64, 255), width=2)
    d.ellipse([268, 394, 314, 440], fill=(36, 38, 42, 255), outline=(96, 100, 106, 255), width=2)
    for ly in range(396, 440, 5):
        d.line([270, ly, 312, ly], fill=(124, 128, 134, 255))
    add_grain(im, (256, 384, 352, 448), 6)

    # Muted realistic Japanese Postbox (352, 384, 416, 448)
    d.rectangle([352, 384, 415, 447], fill=(168, 42, 42, 255), outline=(34, 24, 24, 255), width=2)
    d.rectangle([362, 396, 405, 403], fill=(24, 24, 26, 255))
    d.rectangle([372, 412, 396, 415], fill=(214, 212, 208, 255))
    d.rectangle([372, 419, 396, 422], fill=(214, 212, 208, 255))
    d.rectangle([382, 419, 386, 436], fill=(214, 212, 208, 255))

    # Realistic Dark-Olive Japanese Urban Street Tree Foliage (256, 448, 511, 511)
    d.rectangle([256, 448, 511, 511], fill=(54, 76, 46, 255))
    for _ in range(180):
        lx = rng.randint(258, 504)
        ly = rng.randint(450, 504)
        lr = rng.randint(4, 10)
        v = rng.randint(-12, 16)
        d.ellipse([lx, ly, lx + lr, ly + lr], fill=(64 + v, 88 + v, 52 + v, 255))
    add_grain(im, (256, 448, 512, 512), 8)

    # Concrete / Galvanized Metal Grime Patch (0, 448, 127, 511)
    d.rectangle([0, 448, 127, 511], fill=(124, 126, 130, 255))
    add_grain(im, (0, 448, 128, 512), 10)
    add_rain_grime(im, (0, 448, 128, 512), 0.75, 10)

    p = os.path.join(OUT_DIR, "atlas_nagoya_serious_512.png")
    im.save(p)
    return p


if __name__ == "__main__":
    print("Painted realistic weathered atlas:", paint_serious_nagoya_atlas())
