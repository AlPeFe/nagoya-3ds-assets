#!/usr/bin/env python3
"""
Expanded Hand-Painted 3DS Japanese Town Texture Atlases
for "Sakae-machi Main Street" (Pokemon Sun & Moon Malie/Hau'oli x X & Y Lumiose).

Produces in assets/scene_pokemon_main_street/:
  - atlas_main_arch_512.png        (4x4: road, crosswalk, intersection, sidewalk,
                                    3 kawara/slate roofs, modern glass, 4 Japanese walls,
                                    shoji, 6-pane window, machiya door, cafe storefront)
  - atlas_main_arch_emissive.png   (matching warm amber glow for windows/shoji/glass)
  - atlas_town_shops_512.png       (4x4: indigo noren, crimson ramen noren, burgundy awning,
                                    cobalt awning, cedar planks, konbini storefront,
                                    koshi wood lattice, water fountain pool,
                                    lush foliage, flower foliage, grass bed, cobble plaza,
                                    cafe wood emblem, ramen/mart sign, bus stop sign, vending)
  - atlas_town_shops_emissive.png  (glow for konbini, vending, signs)
  - contact_ao_128.png             (soft cool-blue ground contact AO)
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "assets", "scene_pokemon_main_street")
os.makedirs(OUT_DIR, exist_ok=True)

rng = np.random.default_rng(7032026)


def smooth_noise(w, h, scale=16, octaves=3):
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for o in range(octaves):
        sw = max(2, int(w / (scale / (2 ** o))))
        sh = max(2, int(h / (scale / (2 ** o))))
        grid = rng.random((sh, sw), dtype=np.float32)
        im = Image.fromarray((grid * 255).astype(np.uint8), mode="L")
        im = im.resize((w, h), Image.Resampling.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * amp
        total += amp
        amp *= 0.5
    return acc / total


def painterly_fill(w, h, base_rgb, var_rgb=(12, 12, 10), scale=20, grad_y=(0.0, 0.0)):
    n1 = smooth_noise(w, h, scale=scale, octaves=3) - 0.5
    n2 = smooth_noise(w, h, scale=max(4, scale // 3), octaves=2) - 0.5
    noise = n1 * 0.72 + n2 * 0.28
    gy = np.linspace(grad_y[0], grad_y[1], h, dtype=np.float32)[:, None]
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = base_rgb[c] + noise * var_rgb[c] * 2.0 + gy * 255.0
    return np.clip(arr, 0, 255).astype(np.uint8)


def add_edge_ao(img, top=0.0, bottom=0.0, left=0.0, right=0.0, width=26, tint=(26, 32, 50)):
    arr = np.asarray(img, dtype=np.float32)
    h, w, _ = arr.shape
    mask = np.zeros((h, w), dtype=np.float32)
    if top > 0:
        r = np.clip(1.0 - np.arange(h)[:, None] / float(width), 0, 1) ** 1.7
        mask = np.maximum(mask, r * top)
    if bottom > 0:
        r = np.clip(1.0 - np.arange(h - 1, -1, -1)[:, None] / float(width), 0, 1) ** 1.7
        mask = np.maximum(mask, r * bottom)
    if left > 0:
        r = np.clip(1.0 - np.arange(w)[None, :] / float(width), 0, 1) ** 1.7
        mask = np.maximum(mask, r * left)
    if right > 0:
        r = np.clip(1.0 - np.arange(w - 1, -1, -1)[None, :] / float(width), 0, 1) ** 1.7
        mask = np.maximum(mask, r * right)
    tint_arr = np.array(tint, dtype=np.float32)[None, None, :]
    out = arr * (1.0 - mask[:, :, None]) + tint_arr * mask[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")


def paste_cell(atlas, cell_img, gx, gy, cs=256):
    atlas.paste(cell_img.resize((cs, cs), Image.Resampling.LANCZOS), (gx * cs, gy * cs))


# ---------------------------------------------------------------------------
# ATLAS 1: ARCHITECTURE & ROADS (4x4)
# ---------------------------------------------------------------------------

def tile_asphalt(mode="straight"):
    cs = 256
    arr = painterly_fill(cs, cs, (104, 110, 122), (13, 13, 15), scale=22)
    grain = (rng.random((cs, cs), dtype=np.float32) - 0.5) * 14.0
    arr = np.clip(arr.astype(np.float32) + grain[:, :, None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    if mode == "straight":
        for bx in (66, 188):
            d.rectangle([bx - 20, 0, bx + 20, cs], fill=(92, 98, 110))
        img = img.filter(ImageFilter.GaussianBlur(radius=3))
        arr2 = np.clip(np.asarray(img, dtype=np.float32) + grain[:, :, None] * 0.65, 0, 255).astype(np.uint8)
        img = Image.fromarray(arr2, "RGB")
        d = ImageDraw.Draw(img)
        d.rectangle([10, 0, 17, cs], fill=(214, 214, 206))
        d.rectangle([cs - 18, 0, cs - 11, cs], fill=(214, 214, 206))
        for y0 in (14, 142):
            d.rectangle([124, y0, 132, y0 + 84], fill=(226, 218, 198))
        return add_edge_ao(img, left=0.36, right=0.36, width=22, tint=(36, 42, 56))
    elif mode == "crosswalk":
        for sx in range(18, cs - 22, 42):
            d.rounded_rectangle([sx, 18, sx + 25, cs - 18], radius=3, fill=(224, 226, 222))
            d.rectangle([sx + 2, 22, sx + 23, cs - 22], outline=(200, 204, 204), width=2)
        return add_edge_ao(img, left=0.30, right=0.30, width=18, tint=(36, 42, 56))
    else:  # intersection plain asphalt with subtle corner box
        img = img.filter(ImageFilter.GaussianBlur(radius=2))
        arr2 = np.clip(np.asarray(img, dtype=np.float32) + grain[:, :, None] * 0.7, 0, 255).astype(np.uint8)
        return Image.fromarray(arr2, "RGB")


def tile_stone_sidewalk():
    cs = 256
    arr = painterly_fill(cs, cs, (162, 164, 174), (12, 12, 14), scale=18)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    step = 64
    for gy in range(4):
        for gx in range(4):
            x0, y0 = gx * step, gy * step
            x1, y1 = x0 + step, y0 + step
            dv = int(rng.integers(-7, 8))
            slab = (162 + dv, 164 + dv, 176 + dv)
            hi = (194 + dv // 2, 196 + dv // 2, 206 + dv // 2)
            sh = (116 + dv // 2, 120 + dv // 2, 134 + dv // 2)
            d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=slab, outline=(82, 86, 102), width=2)
            d.line([x0 + 3, y0 + 3, x1 - 4, y0 + 3], fill=hi, width=2)
            d.line([x0 + 3, y0 + 3, x0 + 3, y1 - 4], fill=hi, width=2)
            d.line([x0 + 4, y1 - 4, x1 - 3, y1 - 4], fill=sh, width=2)
            d.line([x1 - 4, y0 + 4, x1 - 4, y1 - 3], fill=sh, width=2)
            if (gx + gy) % 2 == 0:
                cx, cy, r = x0 + 32, y0 + 32, 15
                poly = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
                d.polygon(poly, fill=(144 + dv, 148 + dv, 162 + dv), outline=(110, 114, 130))
                d.line([poly[3], poly[0], poly[1]], fill=(182, 184, 194), width=1)
    n = (smooth_noise(cs, cs, scale=14, octaves=2) - 0.5) * 16.0
    return Image.fromarray(np.clip(np.asarray(img, dtype=np.float32) + n[:, :, None], 0, 255).astype(np.uint8), "RGB")


def tile_kawara(base_rgb=(44, 82, 68), hi_rgb=(82, 126, 108), seam_rgb=(18, 34, 30)):
    cs = 256
    arr = painterly_fill(cs, cs, base_rgb, (10, 12, 10), scale=18, grad_y=(-0.03, 0.04))
    np_img = arr.astype(np.float32)
    cols, rows = 8, 5
    cw, rh = cs // cols, cs // rows
    for gx in range(cols):
        x0 = gx * cw
        xs = np.linspace(0, math.pi, cw, dtype=np.float32)
        curve = np.sin(xs)
        highlight = np.sin(np.clip(xs - 0.35, 0, math.pi)) ** 1.6
        for c in range(3):
            np_img[:, x0:x0 + cw, c] += (curve - 0.45) * 28.0 + highlight * 18.0
    img = Image.fromarray(np.clip(np_img, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)
    for gx in range(cols):
        x0 = gx * cw
        d.line([x0, 0, x0, cs], fill=seam_rgb, width=2)
        d.line([x0 + 5, 0, x0 + 5, cs], fill=hi_rgb, width=1)
    for gy in range(rows):
        y0 = gy * rh
        for gx in range(cols):
            x0 = gx * cw
            d.arc([x0 + 1, y0 - 8, x0 + cw - 1, y0 + 10], 0, 180, fill=seam_rgb, width=3)
            d.arc([x0 + 2, y0 - 10, x0 + cw - 2, y0 + 7], 10, 170, fill=hi_rgb, width=2)
    return add_edge_ao(img, top=0.26, bottom=0.38, width=24, tint=seam_rgb)


def tile_slate_roof():
    cs = 256
    arr = painterly_fill(cs, cs, (54, 72, 92), (10, 12, 16), scale=16, grad_y=(-0.02, 0.04))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    rh, cw = 32, 42
    for row in range(cs // rh + 1):
        y0 = row * rh
        off = (row % 2) * (cw // 2)
        d.line([0, y0, cs, y0], fill=(26, 36, 50), width=3)
        d.line([0, y0 + 3, cs, y0 + 3], fill=(86, 108, 130), width=2)
        for col in range(-1, cs // cw + 2):
            x0 = col * cw + off
            dv = int(rng.integers(-6, 7))
            d.rectangle([x0 + 2, y0 + 4, x0 + cw - 2, y0 + rh - 2], fill=(54 + dv, 72 + dv, 92 + dv))
            d.line([x0, y0, x0, y0 + rh], fill=(30, 42, 58), width=2)
    return add_edge_ao(img, top=0.24, bottom=0.36, width=24, tint=(18, 26, 40))


def tile_modern_glass_facade():
    """Hau'oli City sleek curved modern sky-blue glass & pale mint wall (Image 1!)."""
    cs = 256
    img = Image.new("RGB", (cs, cs), (222, 232, 230))
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d = ImageDraw.Draw(img)
    de = ImageDraw.Draw(em)
    # Pale architectural bands top & bottom
    d.rectangle([0, 0, cs, 28], fill=(220, 228, 226))
    d.rectangle([0, cs - 28, cs, cs], fill=(208, 218, 218))
    # Wide sky-reflective turquoise-blue glass curtain wall panes
    for gx in range(3):
        x0 = 10 + gx * 82
        x1 = x0 + 72
        for yy in range(34, cs - 34):
            t = (yy - 34) / float(cs - 68)
            cr = int(124 + 54 * (1.0 - t))
            cg = int(186 + 38 * (1.0 - t))
            cb = int(218 + 26 * (1.0 - t))
            d.line([x0, yy, x1, yy], fill=(cr, cg, cb))
            # Soft warm interior light glow lower half at night
            if t > 0.35:
                de.line([x0, yy, x1, yy], fill=(int(170 * t), int(150 * t), int(95 * t)))
        # Diagonal sky reflection sheen (classic Hau'oli look!)
        d.polygon([(x0 + 6, 44), (x0 + 30, 44), (x0 + 10, 120), (x0 + 6, 120)], fill=(214, 238, 248))
        d.rectangle([x0, 34, x1, cs - 34], outline=(76, 102, 116), width=3)
    return add_edge_ao(img, top=0.22, bottom=0.25, width=20, tint=(42, 62, 78)), em


def tile_malie_wall():
    cs = 256
    arr = painterly_fill(cs, cs, (224, 222, 212), (10, 10, 10), scale=26, grad_y=(-0.05, 0.02))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    split_y = 156
    d.rectangle([0, split_y - 6, cs, split_y + 4], fill=(74, 58, 46))
    d.line([0, split_y - 6, cs, split_y - 6], fill=(118, 96, 74), width=2)
    d.rectangle([0, split_y + 4, cs, cs], fill=(212, 214, 216))
    brick_h, brick_w = 18, 32
    y, row = split_y + 7, 0
    while y < cs:
        off = (row % 2) * (brick_w // 2)
        for x in range(-brick_w, cs + brick_w, brick_w):
            bx0 = x + off + 2
            bx1 = bx0 + brick_w - 4
            by1 = min(cs - 2, y + brick_h - 3)
            dv = int(rng.integers(-6, 7))
            d.rectangle([bx0, y, bx1, by1], fill=(40 + dv, 52 + dv, 62 + dv))
            d.line([bx0 + 1, y + 1, bx1 - 1, y + 1], fill=(72 + dv, 86 + dv, 98 + dv), width=1)
        y += brick_h
        row += 1
    return add_edge_ao(img, top=0.36, bottom=0.44, left=0.14, right=0.14, width=28, tint=(38, 44, 62))


def tile_stucco_wall(base_rgb=(216, 202, 176), plinth_rgb=(136, 128, 118)):
    cs = 256
    arr = painterly_fill(cs, cs, base_rgb, (11, 10, 9), scale=22, grad_y=(-0.05, 0.02))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    for y in range(28, cs - 48, 32):
        d.line([0, y, cs, y], fill=tuple(max(0, c - 36) for c in base_rgb), width=2)
        d.line([0, y + 2, cs, y + 2], fill=tuple(min(255, c + 16) for c in base_rgb), width=1)
    py = 204
    d.rectangle([0, py, cs, cs], fill=plinth_rgb)
    d.line([0, py, cs, py], fill=(208, 198, 182), width=3)
    for x in range(0, cs, 42):
        d.line([x, py + 2, x, cs], fill=tuple(max(0, c - 38) for c in plinth_rgb), width=2)
    return add_edge_ao(img, top=0.34, bottom=0.42, left=0.14, right=0.14, width=26, tint=(44, 42, 54))


def tile_yakisugi_wall():
    """Traditional Japanese charred-cedar vertical siding + warm upper plaster (Ramen/Shotengai)."""
    cs = 256
    arr = painterly_fill(cs, cs, (222, 212, 192), (10, 10, 9), scale=24, grad_y=(-0.04, 0.02))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    # Lower 58% dark roasted cedar vertical planks
    sy = 108
    d.rectangle([0, sy, cs, cs], fill=(64, 48, 38))
    for x in range(0, cs, 20):
        dv = int(rng.integers(-6, 7))
        d.rectangle([x + 2, sy + 4, x + 18, cs], fill=(68 + dv, 52 + dv, 40 + dv))
        d.line([x, sy, x, cs], fill=(34, 24, 18), width=2)
        d.line([x + 3, sy + 4, x + 3, cs], fill=(92, 72, 56), width=1)
    d.rectangle([0, sy - 6, cs, sy + 4], fill=(98, 72, 48), outline=(42, 30, 22), width=2)
    return add_edge_ao(img, top=0.34, bottom=0.42, left=0.12, right=0.12, width=26, tint=(32, 26, 26))


def tile_shoji_window():
    cs = 256
    img = Image.new("RGB", (cs, cs), (56, 40, 30))
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d, de = ImageDraw.Draw(img), ImageDraw.Draw(em)
    d.rectangle([0, 0, cs - 1, cs - 1], fill=(78, 56, 40), outline=(34, 24, 18), width=5)
    d.rectangle([8, 8, cs - 9, cs - 9], outline=(112, 84, 58), width=3)
    cols, rows, m = 4, 5, 16
    pw, ph = (cs - m * 2) // cols, (cs - m * 2) // rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = m + c * pw + 4, m + r * ph + 4
            x1, y1 = m + (c + 1) * pw - 4, m + (r + 1) * ph - 4
            for yy in range(y0, y1 + 1):
                t = (yy - y0) / max(1, (y1 - y0))
                cr, cg, cb = int(244 + 11 * t), int(172 + 64 * t), int(68 + 84 * (t ** 1.4))
                d.line([x0, yy, x1, yy], fill=(cr, cg, cb))
                de.line([x0, yy, x1, yy], fill=(cr, int(cg * 0.92), int(cb * 0.72)))
            d.rectangle([x0, y0, x1, y1], outline=(52, 36, 24), width=2)
    return img, em


def tile_jp_window():
    cs = 256
    img = Image.new("RGB", (cs, cs), (36, 52, 68))
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d, de = ImageDraw.Draw(img), ImageDraw.Draw(em)
    d.rectangle([0, 0, cs - 1, cs - 1], fill=(42, 62, 78), outline=(22, 34, 46), width=6)
    d.rectangle([6, 6, cs - 7, cs - 7], outline=(76, 102, 120), width=3)
    cols, rows, mx, my = 3, 2, 18, 18
    pw, ph = (cs - mx * 2) // cols, (cs - my * 2 - 14) // rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = mx + c * pw + 5, my + r * ph + 5
            x1, y1 = mx + (c + 1) * pw - 5, my + (r + 1) * ph - 5
            for yy in range(y0, y1 + 1):
                t = (yy - y0) / max(1, (y1 - y0))
                cr, cg, cb = int(218 + 34 * t), int(176 + 62 * t), int(112 + 52 * (t ** 1.3))
                d.line([x0, yy, x1, yy], fill=(cr, cg, cb))
                de.line([x0, yy, x1, yy], fill=(int(cr * 0.95), int(cg * 0.85), int(cb * 0.55)))
            d.line([x0 + 6, y1 - 8, x1 - 6, y0 + 8], fill=(255, 248, 224), width=2)
            d.rectangle([x0, y0, x1, y1], outline=(28, 44, 58), width=3)
    d.rectangle([4, cs - 22, cs - 5, cs - 4], fill=(116, 118, 126), outline=(54, 58, 66), width=2)
    d.line([6, cs - 20, cs - 7, cs - 20], fill=(176, 180, 188), width=3)
    return img, em


def tile_machiya_door():
    cs = 256
    arr = painterly_fill(cs, cs, (34, 62, 92), (8, 10, 12), scale=16)
    img = Image.fromarray(arr, "RGB")
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d, de = ImageDraw.Draw(img), ImageDraw.Draw(em)
    d.rectangle([0, 0, 20, cs], fill=(142, 104, 66))
    d.rectangle([cs - 20, 0, cs, cs], fill=(142, 104, 66))
    d.rectangle([0, 0, cs, 16], fill=(122, 88, 54))
    wx0, wy0, wx1, wy1 = 42, 34, cs - 42, 134
    d.rectangle([wx0 - 6, wy0 - 6, wx1 + 6, wy1 + 6], fill=(24, 42, 64), outline=(72, 102, 132), width=2)
    pw, ph = (wx1 - wx0) // 3, (wy1 - wy0) // 3
    for r in range(3):
        for c in range(3):
            px0, py0 = wx0 + c * pw + 3, wy0 + r * ph + 3
            px1, py1 = wx0 + (c + 1) * pw - 3, wy0 + (r + 1) * ph - 3
            d.rectangle([px0, py0, px1, py1], fill=(242, 212, 146))
            de.rectangle([px0, py0, px1, py1], fill=(230, 185, 95))
    d.rectangle([34, 148, cs - 34, 162], fill=(22, 42, 66))
    for x in range(44, cs - 44, 18):
        d.line([x, 164, x, cs - 12], fill=(24, 46, 72), width=3)
    d.rounded_rectangle([cs - 54, 136, cs - 40, 166], radius=3, fill=(210, 174, 88), outline=(92, 68, 28), width=2)
    return add_edge_ao(img, top=0.34, bottom=0.38, width=22, tint=(18, 26, 40)), em


def tile_cafe_front():
    cs = 256
    img = Image.new("RGB", (cs, cs), (34, 52, 56))
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d, de = ImageDraw.Draw(img), ImageDraw.Draw(em)
    d.rectangle([0, 0, cs - 1, cs - 1], fill=(34, 62, 64), outline=(18, 34, 38), width=5)
    wx0, wy0, wx1, wy1 = 18, 22, 152, 198
    d.rectangle([wx0 - 4, wy0 - 4, wx1 + 4, wy1 + 4], fill=(22, 40, 42))
    for yy in range(wy0, wy1):
        t = (yy - wy0) / float(wy1 - wy0)
        cr, cg, cb = 248, int(180 + 62 * t), int(76 + 86 * (t ** 1.3))
        d.line([wx0, yy, wx1, yy], fill=(cr, cg, cb))
        de.line([wx0, yy, wx1, yy], fill=(cr, int(cg * 0.90), int(cb * 0.65)))
    d.rectangle([wx0 + 8, wy1 - 44, wx1 - 8, wy1 - 36], fill=(148, 92, 42))
    d.ellipse([wx0 + 24, wy1 - 60, wx0 + 52, wy1 - 42], fill=(176, 108, 48))
    d.ellipse([wx0 + 68, wy1 - 58, wx0 + 96, wy1 - 42], fill=(166, 98, 46))
    d.line([wx0, 108, wx1, 108], fill=(30, 52, 54), width=5)
    d.line([85, wy0, 85, wy1], fill=(30, 52, 54), width=5)
    dx0, dy0, dx1, dy1 = 168, 22, cs - 16, cs - 8
    d.rectangle([dx0, dy0, dx1, dy1], fill=(38, 66, 68), outline=(18, 34, 38), width=4)
    for yy in range(dy0 + 16, dy0 + 136):
        t = (yy - (dy0 + 16)) / 120.0
        cr, cg, cb = 248, int(192 + 52 * t), int(86 + 76 * t)
        d.line([dx0 + 12, yy, dx1 - 12, yy], fill=(cr, cg, cb))
        de.line([dx0 + 12, yy, dx1 - 12, yy], fill=(cr, int(cg * 0.9), int(cb * 0.65)))
    d.rectangle([dx0 + 12, dy0 + 16, dx1 - 12, dy0 + 136], outline=(20, 38, 40), width=3)
    d.rounded_rectangle([dx0 + 6, dy0 + 146, dx0 + 18, dy0 + 168], radius=3, fill=(224, 188, 92))
    d.rectangle([14, 206, 156, cs - 8], fill=(76, 54, 40), outline=(36, 26, 20), width=3)
    return img, em


# ---------------------------------------------------------------------------
# ATLAS 2: SHOPS, AWNINGS, FOLIAGE, SIGNS & WATER (4x4)
# ---------------------------------------------------------------------------

def tile_noren(bg_rgb=(28, 52, 86), style="wave"):
    cs = 256
    arr = painterly_fill(cs, cs, bg_rgb, (10, 10, 12), scale=20, grad_y=(-0.03, 0.04))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    dark = tuple(max(0, c - 14) for c in bg_rgb)
    lite = tuple(min(255, c + 18) for c in bg_rgb)
    for fx in (52, 128, 204):
        d.line([fx, 0, fx, cs], fill=dark, width=6)
        d.line([fx + 5, 0, fx + 5, cs], fill=lite, width=3)
    cx, cy = 128, 112
    d.ellipse([cx - 68, cy - 68, cx + 68, cy + 68], outline=(236, 234, 224), width=9)
    if style == "wave":
        d.pieslice([cx - 46, cy - 38, cx + 46, cy + 50], 180, 360, fill=(230, 234, 238))
        d.ellipse([cx - 28, cy - 10, cx + 10, cy + 28], fill=bg_rgb)
        d.arc([cx - 44, cy + 4, cx + 44, cy + 48], 190, 350, fill=(236, 234, 224), width=7)
    else:  # ramen bowl emblem!
        d.pieslice([cx - 44, cy - 6, cx + 44, cy + 48], 0, 180, fill=(238, 232, 218))
        d.rectangle([cx - 22, cy + 44, cx + 22, cy + 54], fill=(238, 232, 218))
        # Chopsticks + steam
        d.line([cx - 32, cy - 28, cx + 36, cy - 10], fill=(238, 232, 218), width=6)
        d.line([cx - 30, cy - 16, cx + 38, cy - 2], fill=(238, 232, 218), width=5)
        for sx in (cx - 16, cx, cx + 16):
            d.arc([sx - 6, cy - 52, sx + 6, cy - 22], 110, 270, fill=(238, 232, 218), width=4)
    for bx in (56, 112, 168):
        d.rounded_rectangle([bx, 202, bx + 32, 230], radius=4, outline=(232, 230, 220), width=4)
        d.line([bx + 6, 216, bx + 26, 216], fill=(232, 230, 220), width=4)
        d.line([bx + 16, 202, bx + 16, 230], fill=(232, 230, 220), width=4)
    return add_edge_ao(img, top=0.34, bottom=0.24, width=20, tint=dark)


def tile_awning(col_a=(128, 58, 54), col_b=(224, 210, 188)):
    cs = 256
    img = Image.new("RGB", (cs, cs), col_a)
    d = ImageDraw.Draw(img)
    stripes = 8
    sw = cs // stripes
    for i in range(stripes):
        col = col_a if i % 2 == 0 else col_b
        x0 = i * sw
        d.rectangle([x0, 0, x0 + sw, cs], fill=col)
        hi = tuple(min(255, c + 22) for c in col)
        sh = tuple(max(0, c - 34) for c in col)
        d.line([x0 + sw // 2, 0, x0 + sw // 2, cs], fill=hi, width=3)
        d.line([x0, 0, x0, cs], fill=sh, width=2)
    n = (smooth_noise(cs, cs, scale=16, octaves=2) - 0.5) * 14.0
    img = Image.fromarray(np.clip(np.asarray(img, dtype=np.float32) + n[:, :, None], 0, 255).astype(np.uint8), "RGB")
    return add_edge_ao(img, top=0.26, bottom=0.40, width=24, tint=(36, 26, 30))


def tile_cedar():
    cs = 256
    arr = painterly_fill(cs, cs, (148, 108, 68), (15, 11, 8), scale=20)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    for y in range(0, cs, 32):
        d.line([0, y, cs, y], fill=(82, 56, 34), width=3)
        d.line([0, y + 3, cs, y + 3], fill=(176, 134, 88), width=2)
    for _ in range(85):
        y = int(rng.integers(0, cs))
        x0 = int(rng.integers(0, cs - 40))
        d.line([x0, y, min(cs, x0 + int(rng.integers(25, 100))), y], fill=(122, 86, 52), width=1)
    return add_edge_ao(img, top=0.20, bottom=0.28, width=18, tint=(48, 32, 20))


def tile_konbini_front():
    """Japanese neighborhood Konbini / Mart illuminated storefront!"""
    cs = 256
    img = Image.new("RGB", (cs, cs), (232, 236, 238))
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d, de = ImageDraw.Draw(img), ImageDraw.Draw(em)
    # Iconic Japanese Konbini tri-stripe fascia (emerald / white / coral-orange / blue)
    d.rectangle([0, 0, cs, 16], fill=(38, 134, 96))
    d.rectangle([0, 16, cs, 24], fill=(242, 244, 246))
    d.rectangle([0, 24, cs, 36], fill=(226, 108, 52))
    d.rectangle([0, 36, cs, 46], fill=(38, 104, 174))
    de.rectangle([0, 0, cs, 46], fill=(120, 128, 122))
    # Wide bright store glass + automatic sliding double doors
    d.rectangle([10, 54, cs - 10, cs - 12], fill=(224, 238, 236), outline=(72, 84, 96), width=4)
    for yy in range(58, cs - 16):
        t = (yy - 58) / float(cs - 74)
        cr, cg, cb = int(212 + 32 * t), int(236 + 12 * t), int(232 - 22 * t)
        d.line([14, yy, cs - 14, yy], fill=(cr, cg, cb))
        de.line([14, yy, cs - 14, yy], fill=(int(cr * 0.78), int(cg * 0.78), int(cb * 0.68)))
    # Colorful product shelves inside left/right
    for sx in (20, 172):
        for ry in (118, 152, 186):
            d.rectangle([sx, ry, sx + 64, ry + 8], fill=(138, 150, 162))
            for k in range(4):
                col = [(206, 78, 68), (64, 154, 104), (228, 178, 62), (72, 136, 198)][(k + ry) % 4]
                d.rectangle([sx + 4 + k * 15, ry - 14, sx + 15 + k * 15, ry - 1], fill=col)
    # Center sliding glass doors
    d.rectangle([94, 58, 162, cs - 12], outline=(52, 68, 82), width=4)
    d.line([128, 58, 128, cs - 12], fill=(52, 68, 82), width=3)
    d.rectangle([98, 140, 158, 148], fill=(38, 134, 96))
    return img, em


def tile_koshi_lattice():
    """Traditional Japanese timber lattice screen wall."""
    cs = 256
    arr = painterly_fill(cs, cs, (92, 66, 46), (10, 8, 6), scale=16)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    for x in range(8, cs, 16):
        d.rectangle([x, 0, x + 7, cs], fill=(52, 36, 26))
        d.line([x + 8, 0, x + 8, cs], fill=(134, 102, 72), width=2)
    for y in (64, 128, 192):
        d.rectangle([0, y, cs, y + 10], fill=(74, 52, 36), outline=(36, 26, 18), width=2)
    return add_edge_ao(img, top=0.28, bottom=0.34, width=22, tint=(26, 18, 14))


def tile_water_pool():
    """Bright sparkling Pokemon 3DS Marina/Fountain water (Image 5!)."""
    cs = 256
    arr = painterly_fill(cs, cs, (48, 142, 204), (18, 22, 24), scale=20)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    for _ in range(42):
        x = int(rng.integers(12, cs - 36))
        y = int(rng.integers(12, cs - 12))
        w = int(rng.integers(16, 44))
        d.arc([x, y, x + w, y + 12], 190, 350, fill=(162, 224, 248), width=3)
    return add_edge_ao(img, top=0.25, bottom=0.25, left=0.25, right=0.25, width=20, tint=(22, 74, 128))


def tile_foliage(with_flowers=False):
    cs = 256
    arr = painterly_fill(cs, cs, (58, 118, 54), (16, 22, 14), scale=20, grad_y=(0.06, -0.08))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    layers = [
        (55, (38, 86, 46), (18, 28)),
        (65, (64, 132, 56), (14, 24)),
        (55, (104, 168, 68), (10, 18)),
        (30, (142, 196, 88), (6, 12)),
    ]
    for count, col, (rmin, rmax) in layers:
        for _ in range(count):
            cx, cy = int(rng.integers(-10, cs + 10)), int(rng.integers(-10, cs + 10))
            rx = int(rng.integers(rmin, rmax))
            d.ellipse([cx - rx, cy - int(rx * 0.72), cx + rx, cy + int(rx * 0.72)], fill=col)
    if with_flowers:
        for _ in range(38):
            fx, fy = int(rng.integers(14, cs - 14)), int(rng.integers(14, cs - 14))
            col = (218, 56, 58) if rng.random() < 0.7 else (244, 136, 148)
            d.ellipse([fx - 9, fy - 9, fx + 9, fy + 9], fill=col, outline=(136, 28, 34), width=2)
            d.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=(248, 224, 112))
    return img


def tile_grass():
    cs = 256
    arr = painterly_fill(cs, cs, (94, 156, 76), (22, 26, 18), scale=20)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    for _ in range(125):
        x, y = int(rng.integers(8, cs - 8)), int(rng.integers(8, cs - 8))
        c = (72, 128, 60) if rng.random() < 0.5 else (126, 184, 92)
        d.line([x, y, x - 3, y - 9], fill=c, width=2)
        d.line([x, y, x + 3, y - 8], fill=c, width=2)
    for _ in range(16):
        x, y = int(rng.integers(24, cs - 24)), int(rng.integers(24, cs - 24))
        col = (242, 234, 168) if rng.random() < 0.7 else (238, 160, 152)
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col)
    return add_edge_ao(img, top=0.32, bottom=0.32, left=0.32, right=0.32, width=20, tint=(36, 68, 42))


def tile_cobble_plaza():
    """Warm hand-painted Malie/Lumiose plaza cobblestone (Image 2 & 3!)."""
    cs = 256
    arr = painterly_fill(cs, cs, (148, 146, 142), (14, 14, 12), scale=16)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    rows, cols = 6, 5
    rh, cw = cs // rows, cs // cols
    for r in range(rows):
        off = (r % 2) * (cw // 2)
        for c in range(-1, cols + 1):
            x0, y0 = c * cw + off + 3, r * rh + 3
            x1, y1 = x0 + cw - 6, y0 + rh - 6
            dv = int(rng.integers(-14, 15))
            fill = (150 + dv, 148 + dv, 144 + dv)
            d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=fill, outline=(86, 86, 92), width=3)
            d.arc([x0 + 3, y0 + 3, x1 - 3, y1 - 3], 190, 340, fill=(188 + dv // 2, 186 + dv // 2, 182 + dv // 2), width=2)
    return img


def tile_sign_cafe():
    cs = 256
    img = Image.new("RGB", (cs, cs), (142, 106, 62))
    d = ImageDraw.Draw(img)
    d.ellipse([18, 18, 238, 238], fill=(176, 138, 82), outline=(74, 48, 24), width=10)
    d.ellipse([38, 38, 218, 218], fill=(116, 148, 152), outline=(92, 64, 34), width=6)
    d.rounded_rectangle([78, 96, 178, 166], radius=22, fill=(238, 232, 216), outline=(58, 44, 32), width=5)
    d.arc([168, 108, 202, 150], -90, 90, fill=(238, 232, 216), width=8)
    for sx in (108, 128, 148):
        d.arc([sx - 8, 56, sx + 8, 92], 110, 270, fill=(242, 238, 224), width=4)
    return img


def tile_sign_ramen():
    cs = 256
    img = Image.new("RGB", (cs, cs), (156, 46, 40))
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d, de = ImageDraw.Draw(img), ImageDraw.Draw(em)
    d.rounded_rectangle([14, 14, 242, 242], radius=18, fill=(244, 234, 206), outline=(142, 38, 34), width=10)
    de.rounded_rectangle([24, 24, 232, 232], radius=14, fill=(195, 160, 90))
    # Stylized red/gold ramen bowl & sun disc
    d.ellipse([64, 48, 192, 176], fill=(214, 72, 54))
    d.pieslice([80, 96, 176, 168], 0, 180, fill=(248, 240, 222))
    d.line([88, 82, 168, 94], fill=(248, 240, 222), width=7)
    for bx in (56, 104, 152):
        d.rectangle([bx, 194, bx + 32, 218], fill=(46, 38, 34))
    return img, em


def tile_sign_bus():
    cs = 256
    img = Image.new("RGB", (cs, cs), (236, 238, 240))
    d = ImageDraw.Draw(img)
    d.ellipse([18, 18, 238, 238], fill=(240, 244, 246), outline=(36, 98, 162), width=14)
    d.rectangle([26, 102, 230, 154], fill=(36, 98, 162))
    d.rounded_rectangle([90, 52, 166, 92], radius=8, fill=(46, 118, 182))
    d.rectangle([98, 60, 158, 76], fill=(214, 234, 246))
    d.ellipse([98, 86, 112, 98], fill=(32, 44, 56))
    d.ellipse([144, 86, 158, 98], fill=(32, 44, 56))
    for bx in (64, 100, 136, 172):
        d.rectangle([bx, 116, bx + 22, 140], fill=(242, 246, 250))
    d.rectangle([88, 172, 168, 186], fill=(54, 72, 92))
    return img


def tile_vending():
    cs = 256
    img = Image.new("RGB", (cs, cs), (232, 234, 236))
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d, de = ImageDraw.Draw(img), ImageDraw.Draw(em)
    d.rectangle([0, 0, cs, 34], fill=(42, 116, 174))
    d.rectangle([16, 44, 240, 156], fill=(246, 246, 236), outline=(146, 154, 164), width=4)
    de.rectangle([20, 48, 236, 152], fill=(205, 200, 180))
    can_cols = [(196, 62, 58), (52, 134, 198), (74, 162, 78), (226, 168, 52), (168, 92, 52), (220, 224, 228)]
    for row in range(3):
        ry = 54 + row * 34
        d.rectangle([20, ry + 24, 236, ry + 30], fill=(184, 190, 198))
        for col in range(8):
            cx0 = 26 + col * 26
            cc = can_cols[(row * 3 + col) % len(can_cols)]
            d.rounded_rectangle([cx0, ry, cx0 + 18, ry + 23], radius=3, fill=cc, outline=(52, 56, 64), width=1)
    d.rounded_rectangle([24, 178, 164, 236], radius=6, fill=(44, 52, 62), outline=(120, 128, 138), width=3)
    d.rectangle([182, 174, 234, 220], fill=(196, 200, 208), outline=(112, 118, 128), width=2)
    return img, em


# ---------------------------------------------------------------------------
# ASSEMBLE & SAVE BOTH 512x512 ATLASES + EMISSIVES + CONTACT AO
# ---------------------------------------------------------------------------

a1 = Image.new("RGB", (1024, 1024), (128, 128, 128))
e1 = Image.new("RGB", (1024, 1024), (0, 0, 0))

paste_cell(a1, tile_asphalt("straight"),     0, 0)
paste_cell(a1, tile_asphalt("crosswalk"),    1, 0)
paste_cell(a1, tile_asphalt("intersection"), 2, 0)
paste_cell(a1, tile_stone_sidewalk(),        3, 0)

paste_cell(a1, tile_kawara((44, 82, 68), (82, 126, 108), (18, 34, 30)), 0, 1)  # Malie green kawara
paste_cell(a1, tile_slate_roof(),                                        1, 1)  # Lumiose blue slate
paste_cell(a1, tile_kawara((156, 86, 46), (204, 132, 76), (78, 38, 20)), 2, 1)  # Hau'oli warm terracotta!
mod_d, mod_e = tile_modern_glass_facade()
paste_cell(a1, mod_d, 3, 1); paste_cell(e1, mod_e, 3, 1)

paste_cell(a1, tile_malie_wall(),                                  0, 2)
paste_cell(a1, tile_stucco_wall((216, 202, 176), (136, 128, 118)), 1, 2)
paste_cell(a1, tile_yakisugi_wall(),                               2, 2)
paste_cell(a1, tile_stucco_wall((212, 226, 222), (118, 138, 144)), 3, 2)  # Pale mint-white civic stucco

sh_d, sh_e = tile_shoji_window()
jw_d, jw_e = tile_jp_window()
md_d, md_e = tile_machiya_door()
cf_d, cf_e = tile_cafe_front()
paste_cell(a1, sh_d, 0, 3); paste_cell(e1, sh_e, 0, 3)
paste_cell(a1, jw_d, 1, 3); paste_cell(e1, jw_e, 1, 3)
paste_cell(a1, md_d, 2, 3); paste_cell(e1, md_e, 2, 3)
paste_cell(a1, cf_d, 3, 3); paste_cell(e1, cf_e, 3, 3)

a2 = Image.new("RGB", (1024, 1024), (128, 128, 128))
e2 = Image.new("RGB", (1024, 1024), (0, 0, 0))

paste_cell(a2, tile_noren((28, 52, 86), "wave"),          0, 0)
paste_cell(a2, tile_noren((142, 36, 36), "ramen"),        1, 0)
paste_cell(a2, tile_awning((128, 58, 54), (224, 210, 188)), 2, 0)
paste_cell(a2, tile_awning((42, 92, 152), (228, 232, 234)), 3, 0)

paste_cell(a2, tile_cedar(), 0, 1)
kb_d, kb_e = tile_konbini_front()
paste_cell(a2, kb_d, 1, 1); paste_cell(e2, kb_e, 1, 1)
paste_cell(a2, tile_koshi_lattice(), 2, 1)
paste_cell(a2, tile_water_pool(),    3, 1)

paste_cell(a2, tile_foliage(False), 0, 2)
paste_cell(a2, tile_foliage(True),  1, 2)
paste_cell(a2, tile_grass(),        2, 2)
paste_cell(a2, tile_cobble_plaza(), 3, 2)

paste_cell(a2, tile_sign_cafe(), 0, 3)
rm_d, rm_e = tile_sign_ramen()
paste_cell(a2, rm_d, 1, 3); paste_cell(e2, rm_e, 1, 3)
paste_cell(a2, tile_sign_bus(), 2, 3)
vd_d, vd_e = tile_vending()
paste_cell(a2, vd_d, 3, 3); paste_cell(e2, vd_e, 3, 3)

paths = [
    (a1.resize((512, 512), Image.Resampling.LANCZOS), os.path.join(OUT_DIR, "atlas_main_arch_512.png")),
    (e1.resize((512, 512), Image.Resampling.LANCZOS), os.path.join(OUT_DIR, "atlas_main_arch_emissive.png")),
    (a2.resize((512, 512), Image.Resampling.LANCZOS), os.path.join(OUT_DIR, "atlas_town_shops_512.png")),
    (e2.resize((512, 512), Image.Resampling.LANCZOS), os.path.join(OUT_DIR, "atlas_town_shops_emissive.png")),
]
for im, p in paths:
    im.save(p, optimize=True)

# Soft cool-blue Contact AO
ao_sz = 128
yy, xx = np.mgrid[0:ao_sz, 0:ao_sz]
nx = (xx - (ao_sz - 1) / 2.0) / (ao_sz * 0.48)
ny = (yy - (ao_sz - 1) / 2.0) / (ao_sz * 0.48)
alpha = np.clip(1.0 - np.sqrt(nx * nx + ny * ny), 0.0, 1.0) ** 1.65
rgba = np.zeros((ao_sz, ao_sz, 4), dtype=np.uint8)
rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = 24, 30, 48
rgba[:, :, 3] = (alpha * 170).astype(np.uint8)
pao = os.path.join(OUT_DIR, "contact_ao_128.png")
Image.fromarray(rgba, mode="RGBA").save(pao, optimize=True)

for _, p in paths:
    print(f"  {os.path.basename(p)}: {os.path.getsize(p)/1024:.1f} KB")
print(f"  {os.path.basename(pao)}: {os.path.getsize(pao)/1024:.1f} KB")
