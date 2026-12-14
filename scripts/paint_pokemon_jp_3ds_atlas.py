#!/usr/bin/env python3
"""
Hand-painted 3DS-style Japanese urban texture atlas generator
Inspired directly by Pokemon Sun & Moon (Malie City, Hau'oli City)
and Pokemon X & Y (Lumiose City, Coumarine City) on Nintendo 3DS.

Produces:
  - assets/scene_pokemon_jp_3ds/atlas_pokemon_jp_3ds_1024.png  (master crisp 1024x1024)
  - assets/scene_pokemon_jp_3ds/atlas_pokemon_jp_3ds_512.png   (3DS PICA200 512x512)
  - assets/scene_pokemon_jp_3ds/atlas_pokemon_jp_3ds_emissive.png (warm amber window/shoji glow)
  - assets/scene_pokemon_jp_3ds/props_pokemon_jp_3ds_512.png   (emblems, bus sign, vending, AO)
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "assets", "scene_pokemon_jp_3ds")
os.makedirs(OUT_DIR, exist_ok=True)

rng = np.random.default_rng(3052026)


def smooth_noise(w, h, scale=16, octaves=3):
    """Painterly low-frequency value noise in [0, 1]."""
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
    """Create a hand-painted looking RGB tile with brushstroke mottling and vertical gradient."""
    n1 = smooth_noise(w, h, scale=scale, octaves=3) - 0.5
    n2 = smooth_noise(w, h, scale=max(4, scale // 3), octaves=2) - 0.5
    noise = n1 * 0.72 + n2 * 0.28
    gy = np.linspace(grad_y[0], grad_y[1], h, dtype=np.float32)[:, None]
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = base_rgb[c] + noise * var_rgb[c] * 2.0 + gy * 255.0
    return np.clip(arr, 0, 255).astype(np.uint8)


def add_edge_ao(img, top=0.0, bottom=0.0, left=0.0, right=0.0, width=28, tint=(24, 30, 48)):
    """Bake soft cool-tinted Pokemon 3DS ambient occlusion along tile edges."""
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
# CELL GENERATORS (256 x 256 each)
# ---------------------------------------------------------------------------

def tile_asphalt(crosswalk=False):
    cs = 256
    arr = painterly_fill(cs, cs, (108, 114, 126), (14, 14, 16), scale=22)
    # Subtle fine asphalt grain
    grain = (rng.random((cs, cs), dtype=np.float32) - 0.5) * 14.0
    arr = np.clip(arr.astype(np.float32) + grain[:, :, None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)

    # Subtle tire wear bands
    for band_x in (66, 188):
        d.rectangle([band_x - 20, 0, band_x + 20, cs], fill=(96, 102, 114))
    img = img.filter(ImageFilter.GaussianBlur(radius=3))
    # Re-blend slight grain
    arr2 = np.asarray(img, dtype=np.float32)
    arr2 = np.clip(arr2 + grain[:, :, None] * 0.65, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr2, "RGB")
    d = ImageDraw.Draw(img)

    if not crosswalk:
        # Clean pale-cream Japanese side lines + dashed center line (Hau'oli style)
        d.rectangle([10, 0, 17, cs], fill=(214, 214, 206))
        d.rectangle([cs - 18, 0, cs - 11, cs], fill=(214, 214, 206))
        for y0 in (14, 142):
            d.rectangle([124, y0, 132, y0 + 84], fill=(224, 218, 202))
        img = add_edge_ao(img, left=0.38, right=0.38, width=22, tint=(38, 44, 58))
    else:
        # Crisp painted pedestrian crosswalk bands (vertical stripes across road)
        for sx in range(20, cs - 24, 42):
            d.rounded_rectangle([sx, 20, sx + 24, cs - 20], radius=3, fill=(222, 224, 220))
            # Slight painted wear streak inside stripe
            d.rectangle([sx + 2, 24, sx + 22, cs - 24], outline=(202, 206, 204), width=2)
        img = add_edge_ao(img, left=0.32, right=0.32, width=18, tint=(38, 44, 58))
    return img


def tile_stone_sidewalk():
    """Pokemon Sun & Moon (Malie + Marina) hand-painted beveled stone pavement."""
    cs = 256
    arr = painterly_fill(cs, cs, (164, 166, 176), (14, 14, 16), scale=18)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)

    # 4x4 geometric paving slabs with diamond accent inset (Marina / Lumiose elegance)
    step = 64
    for gy in range(4):
        for gx in range(4):
            x0, y0 = gx * step, gy * step
            x1, y1 = x0 + step, y0 + step
            # Subtle warm/cool per-slab shift
            dv = int(rng.integers(-8, 9))
            slab_col = (164 + dv, 166 + dv, 178 + dv)
            hi_col = (196 + dv // 2, 198 + dv // 2, 208 + dv // 2)
            sh_col = (118 + dv // 2, 122 + dv // 2, 136 + dv // 2)
            mortar = (82, 86, 102)

            d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=slab_col, outline=mortar, width=2)
            # Top-left sunlit bevel & bottom-right shadow bevel
            d.line([x0 + 3, y0 + 3, x1 - 4, y0 + 3], fill=hi_col, width=2)
            d.line([x0 + 3, y0 + 3, x0 + 3, y1 - 4], fill=hi_col, width=2)
            d.line([x0 + 4, y1 - 4, x1 - 3, y1 - 4], fill=sh_col, width=2)
            d.line([x1 - 4, y0 + 4, x1 - 4, y1 - 3], fill=sh_col, width=2)

            # Subtle inset square/diamond motif (like Image 5 & 6!)
            if (gx + gy) % 2 == 0:
                cx, cy = x0 + step // 2, y0 + step // 2
                r = 16
                poly = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
                d.polygon(poly, fill=(146 + dv, 150 + dv, 164 + dv), outline=(112, 116, 132))
                d.line([poly[3], poly[0], poly[1]], fill=(184, 186, 196), width=1)
    # Soft painterly cohesion pass
    n = (smooth_noise(cs, cs, scale=14, octaves=2) - 0.5) * 18.0
    out = np.clip(np.asarray(img, dtype=np.float32) + n[:, :, None], 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def tile_grass_planter():
    """Hau'oli / Marina lush hand-painted grass bed with tiny blossoms."""
    cs = 256
    arr = painterly_fill(cs, cs, (94, 156, 76), (22, 26, 18), scale=20)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    # Hand-painted grass blade clusters
    for _ in range(130):
        x = int(rng.integers(8, cs - 8))
        y = int(rng.integers(8, cs - 8))
        c = (72, 128, 60) if rng.random() < 0.5 else (126, 184, 92)
        d.line([x, y, x - 3, y - 9], fill=c, width=2)
        d.line([x, y, x + 3, y - 8], fill=c, width=2)
    # Tiny cream & coral blossoms (like Image 5!)
    for _ in range(16):
        x = int(rng.integers(24, cs - 24))
        y = int(rng.integers(24, cs - 24))
        col = (242, 234, 168) if rng.random() < 0.7 else (238, 160, 152)
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col)
        d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=(224, 164, 52))
    return add_edge_ao(img, top=0.35, bottom=0.35, left=0.35, right=0.35, width=22, tint=(36, 68, 42))


def tile_kawara_green():
    """Malie City iconic deep forest-green glazed Japanese kawara roof tiles (Image 2!)."""
    cs = 256
    arr = painterly_fill(cs, cs, (44, 82, 68), (10, 14, 12), scale=18, grad_y=(-0.03, 0.04))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)

    # Repeating curved tile columns (8 columns) x 5 overlapping horizontal courses
    cols = 8
    rows = 5
    cw = cs // cols
    rh = cs // rows

    # Vertical cylindrical shading across each column
    np_img = np.asarray(img, dtype=np.float32)
    for gx in range(cols):
        x0 = gx * cw
        xs = np.linspace(0, math.pi, cw, dtype=np.float32)
        curve = np.sin(xs)  # bright center ridge, dark valley seams
        # Slight shift so left side catches sunlight
        highlight = np.sin(np.clip(xs - 0.35, 0, math.pi)) ** 1.6
        for c, gain in enumerate((22, 34, 28)):
            np_img[:, x0:x0 + cw, c] += (curve - 0.45) * gain + highlight * 18.0
    img = Image.fromarray(np.clip(np_img, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)

    # Dark seams between columns and scalloped horizontal overlapping course shadows
    for gx in range(cols):
        x0 = gx * cw
        d.line([x0, 0, x0, cs], fill=(20, 38, 34), width=2)
        d.line([x0 + 5, 0, x0 + 5, cs], fill=(82, 126, 108), width=1)
    for gy in range(rows):
        y0 = gy * rh
        # Scalloped bottom lip of each kawara course
        for gx in range(cols):
            x0 = gx * cw
            d.arc([x0 + 1, y0 - 8, x0 + cw - 1, y0 + 10], 0, 180, fill=(16, 32, 28), width=3)
            d.arc([x0 + 2, y0 - 10, x0 + cw - 2, y0 + 7], 10, 170, fill=(76, 118, 100), width=2)

    return add_edge_ao(img, top=0.28, bottom=0.40, width=26, tint=(14, 28, 26))


def tile_slate_roof():
    """Lumiose / Urban Japanese dark blue-slate shingle roof (Image 4!)."""
    cs = 256
    arr = painterly_fill(cs, cs, (54, 72, 92), (10, 12, 16), scale=16, grad_y=(-0.02, 0.04))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    rh = 32
    cw = 42
    for row in range(cs // rh + 1):
        y0 = row * rh
        off = (row % 2) * (cw // 2)
        d.line([0, y0, cs, y0], fill=(26, 36, 50), width=3)
        d.line([0, y0 + 3, cs, y0 + 3], fill=(86, 108, 130), width=2)
        for col in range(-1, cs // cw + 2):
            x0 = col * cw + off
            dv = int(rng.integers(-6, 7))
            d.rectangle([x0 + 2, y0 + 4, x0 + cw - 2, y0 + rh - 2],
                        fill=(54 + dv, 72 + dv, 92 + dv))
            d.line([x0, y0, x0, y0 + rh], fill=(30, 42, 58), width=2)
    return add_edge_ao(img, top=0.25, bottom=0.38, width=24, tint=(18, 26, 40))


def tile_malie_wall():
    """Malie City white/ivory shikkui plaster + dark namako-kabe brick dado (Image 2!)."""
    cs = 256
    # Upper plaster
    arr = painterly_fill(cs, cs, (226, 224, 214), (10, 10, 10), scale=26, grad_y=(-0.05, 0.02))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)

    # Horizontal dark wood trim dividing upper plaster and lower namako-kabe wainscot
    split_y = 156
    d.rectangle([0, split_y - 6, cs, split_y + 4], fill=(74, 58, 46))
    d.line([0, split_y - 6, cs, split_y - 6], fill=(118, 96, 74), width=2)
    d.line([0, split_y + 4, cs, split_y + 4], fill=(36, 30, 28), width=2)

    # Lower namako-kabe dark navy-charcoal tile dado with crisp white mortar lines (Image 2!)
    d.rectangle([0, split_y + 4, cs, cs], fill=(214, 216, 218))  # white mortar base
    brick_h = 18
    brick_w = 32
    y = split_y + 7
    row = 0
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

    # Strong under-eave top shadow & ground contact AO at bottom
    return add_edge_ao(img, top=0.38, bottom=0.45, left=0.14, right=0.14, width=30, tint=(38, 44, 62))


def tile_cafe_stucco():
    """Warm cream-sandstone Japanese urban cafe & Lumiose-style stucco facade."""
    cs = 256
    arr = painterly_fill(cs, cs, (218, 204, 178), (12, 11, 10), scale=22, grad_y=(-0.05, 0.02))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)

    # Subtle horizontal architectural stone courses
    for y in range(28, cs - 48, 32):
        d.line([0, y, cs, y], fill=(176, 162, 138), width=2)
        d.line([0, y + 2, cs, y + 2], fill=(234, 222, 200), width=1)

    # Lower warm stone plinth band
    py = 204
    d.rectangle([0, py, cs, cs], fill=(138, 130, 120))
    d.line([0, py, cs, py], fill=(208, 198, 182), width=3)
    for x in range(0, cs, 42):
        d.line([x, py + 2, x, cs], fill=(96, 90, 84), width=2)

    return add_edge_ao(img, top=0.34, bottom=0.44, left=0.14, right=0.14, width=28, tint=(46, 42, 54))


def tile_shoji_window():
    """Marina / Malie warm golden-amber glowing shoji grid (Image 5 & 6!).
    Returns (diffuse_img, emissive_img).
    """
    cs = 256
    img = Image.new("RGB", (cs, cs), (56, 40, 30))
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d = ImageDraw.Draw(img)
    de = ImageDraw.Draw(em)

    # Outer chunky wooden frame
    d.rectangle([0, 0, cs - 1, cs - 1], fill=(78, 56, 40), outline=(34, 24, 18), width=5)
    d.rectangle([8, 8, cs - 9, cs - 9], outline=(112, 84, 58), width=3)

    # 4 cols x 5 rows of warm amber-gold glowing shoji panes
    cols, rows = 4, 5
    margin = 16
    pw = (cs - margin * 2) // cols
    ph = (cs - margin * 2) // rows
    for r in range(rows):
        for c in range(cols):
            x0 = margin + c * pw + 4
            y0 = margin + r * ph + 4
            x1 = margin + (c + 1) * pw - 4
            y1 = margin + (r + 1) * ph - 4
            # Vertical glow gradient inside each pane (bright cream-yellow lower/center -> rich amber top)
            for yy in range(y0, y1 + 1):
                t = (yy - y0) / max(1, (y1 - y0))
                # Soft brighter middle-bottom like Image 4, 5, 6!
                col_r = int(244 + 11 * t)
                col_g = int(172 + 64 * t)
                col_b = int(68 + 84 * (t ** 1.4))
                d.line([x0, yy, x1, yy], fill=(col_r, col_g, col_b))
                de.line([x0, yy, x1, yy], fill=(col_r, int(col_g * 0.92), int(col_b * 0.72)))
            d.rectangle([x0, y0, x1, y1], outline=(52, 36, 24), width=2)
    return img, em


def tile_jp_window():
    """Framed dark-navy/teal 6-pane Japanese window with warm golden interior glow (Image 2 & 4!)."""
    cs = 256
    img = Image.new("RGB", (cs, cs), (36, 52, 68))
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d = ImageDraw.Draw(img)
    de = ImageDraw.Draw(em)

    # Outer chunky navy-teal frame + sunlit wood sill
    d.rectangle([0, 0, cs - 1, cs - 1], fill=(42, 62, 78), outline=(22, 34, 46), width=6)
    d.rectangle([6, 6, cs - 7, cs - 7], outline=(76, 102, 120), width=3)

    # 3 cols x 2 rows panes
    cols, rows = 3, 2
    mx, my = 18, 18
    pw = (cs - mx * 2) // cols
    ph = (cs - my * 2 - 14) // rows
    for r in range(rows):
        for c in range(cols):
            x0 = mx + c * pw + 5
            y0 = my + r * ph + 5
            x1 = mx + (c + 1) * pw - 5
            y1 = my + (r + 1) * ph - 5
            for yy in range(y0, y1 + 1):
                t = (yy - y0) / max(1, (y1 - y0))
                # Balanced warm cream-amber with subtle sky reflection hint near top
                cr = int(218 + 34 * t)
                cg = int(176 + 62 * t)
                cb = int(112 + 52 * (t ** 1.3))
                d.line([x0, yy, x1, yy], fill=(cr, cg, cb))
                de.line([x0, yy, x1, yy], fill=(int(cr * 0.95), int(cg * 0.85), int(cb * 0.55)))
            # Diagonal gentle glass sheen
            d.line([x0 + 6, y1 - 8, x1 - 6, y0 + 8], fill=(255, 248, 224), width=2)
            d.rectangle([x0, y0, x1, y1], outline=(28, 44, 58), width=3)

    # Chunky lower sill
    d.rectangle([4, cs - 22, cs - 5, cs - 4], fill=(116, 118, 126), outline=(54, 58, 66), width=2)
    d.line([6, cs - 20, cs - 7, cs - 20], fill=(176, 180, 188), width=3)
    return img, em


def tile_machiya_door():
    """Malie City dark-indigo wooden sliding door with upper lattice glass (Image 2!)."""
    cs = 256
    arr = painterly_fill(cs, cs, (34, 62, 92), (8, 10, 12), scale=16)
    img = Image.fromarray(arr, "RGB")
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d = ImageDraw.Draw(img)
    de = ImageDraw.Draw(em)

    # Outer warm timber jambs
    d.rectangle([0, 0, 20, cs], fill=(142, 104, 66))
    d.rectangle([cs - 20, 0, cs, cs], fill=(142, 104, 66))
    d.rectangle([0, 0, cs, 16], fill=(122, 88, 54))
    d.line([20, 16, 20, cs], fill=(24, 40, 58), width=3)
    d.line([cs - 20, 16, cs - 20, cs], fill=(24, 40, 58), width=3)

    # Upper glowing lattice window (3x3 panes)
    wx0, wy0, wx1, wy1 = 42, 34, cs - 42, 134
    d.rectangle([wx0 - 6, wy0 - 6, wx1 + 6, wy1 + 6], fill=(24, 42, 64), outline=(72, 102, 132), width=2)
    pw = (wx1 - wx0) // 3
    ph = (wy1 - wy0) // 3
    for r in range(3):
        for c in range(3):
            px0 = wx0 + c * pw + 3
            py0 = wy0 + r * ph + 3
            px1 = wx0 + (c + 1) * pw - 3
            py1 = wy0 + (r + 1) * ph - 3
            d.rectangle([px0, py0, px1, py1], fill=(242, 212, 146))
            de.rectangle([px0, py0, px1, py1], fill=(230, 185, 95))

    # Lower horizontal timber rails + vertical slats + brass handle
    d.rectangle([34, 148, cs - 34, 162], fill=(22, 42, 66))
    for x in range(44, cs - 44, 18):
        d.line([x, 164, x, cs - 12], fill=(24, 46, 72), width=3)
        d.line([x + 3, 164, x + 3, cs - 12], fill=(54, 88, 122), width=1)
    # Recessed brass sliding pull
    d.rounded_rectangle([cs - 54, 136, cs - 40, 166], radius=3, fill=(210, 174, 88), outline=(92, 68, 28), width=2)
    img = add_edge_ao(img, top=0.35, bottom=0.40, width=22, tint=(18, 26, 40))
    return img, em


def tile_cafe_front():
    """Marina / Lumiose warm glowing cafe door & display window (Image 5 & 6!)."""
    cs = 256
    img = Image.new("RGB", (cs, cs), (34, 52, 56))
    em = Image.new("RGB", (cs, cs), (0, 0, 0))
    d = ImageDraw.Draw(img)
    de = ImageDraw.Draw(em)

    # Dark teal-green storefront frame (like Image 3 & 6!)
    d.rectangle([0, 0, cs - 1, cs - 1], fill=(34, 62, 64), outline=(18, 34, 38), width=5)
    # Left big glowing café display window
    wx0, wy0, wx1, wy1 = 18, 22, 152, 198
    d.rectangle([wx0 - 4, wy0 - 4, wx1 + 4, wy1 + 4], fill=(22, 40, 42))
    for yy in range(wy0, wy1):
        t = (yy - wy0) / float(wy1 - wy0)
        cr = int(248)
        cg = int(180 + 62 * t)
        cb = int(76 + 86 * (t ** 1.3))
        d.line([wx0, yy, wx1, yy], fill=(cr, cg, cb))
        de.line([wx0, yy, wx1, yy], fill=(cr, int(cg * 0.90), int(cb * 0.65)))
    # Subtle warm shelf silhouette inside café window
    d.rectangle([wx0 + 8, wy1 - 44, wx1 - 8, wy1 - 36], fill=(148, 92, 42))
    d.ellipse([wx0 + 24, wy1 - 60, wx0 + 52, wy1 - 42], fill=(176, 108, 48))
    d.ellipse([wx0 + 68, wy1 - 58, wx0 + 96, wy1 - 42], fill=(166, 98, 46))
    # Window muntin bar
    d.line([wx0, 108, wx1, 108], fill=(30, 52, 54), width=5)
    d.line([85, wy0, 85, wy1], fill=(30, 52, 54), width=5)

    # Right paneled café door with tall glowing glass insert & brass handle
    dx0, dy0, dx1, dy1 = 168, 22, cs - 16, cs - 8
    d.rectangle([dx0, dy0, dx1, dy1], fill=(38, 66, 68), outline=(18, 34, 38), width=4)
    for yy in range(dy0 + 16, dy0 + 136):
        t = (yy - (dy0 + 16)) / 120.0
        cr, cg, cb = 248, int(192 + 52 * t), int(86 + 76 * t)
        d.line([dx0 + 12, yy, dx1 - 12, yy], fill=(cr, cg, cb))
        de.line([dx0 + 12, yy, dx1 - 12, yy], fill=(cr, int(cg * 0.9), int(cb * 0.65)))
    d.rectangle([dx0 + 12, dy0 + 16, dx1 - 12, dy0 + 136], outline=(20, 38, 40), width=3)
    d.rounded_rectangle([dx0 + 6, dy0 + 146, dx0 + 18, dy0 + 168], radius=3, fill=(224, 188, 92))
    # Lower wood kickplate
    d.rectangle([14, 206, 156, cs - 8], fill=(76, 54, 40), outline=(36, 26, 20), width=3)
    return img, em


def tile_indigo_noren():
    """Malie City deep indigo hanging shop banner / noren with white crest (Image 2!)."""
    cs = 256
    arr = painterly_fill(cs, cs, (28, 52, 86), (10, 12, 16), scale=20, grad_y=(-0.03, 0.04))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)

    # Subtle vertical cloth fold shading
    for fx in (52, 128, 204):
        d.line([fx, 0, fx, cs], fill=(20, 38, 66), width=6)
        d.line([fx + 5, 0, fx + 5, cs], fill=(42, 72, 112), width=3)

    # Bold white Japanese emblem circle in center (Malie City style)
    cx, cy = 128, 112
    d.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], outline=(228, 234, 240), width=10)
    # Stylized Japanese wave + sakura/kamon silhouette inside circle
    d.pieslice([cx - 50, cy - 42, cx + 50, cy + 54], 180, 360, fill=(224, 232, 238))
    d.ellipse([cx - 32, cy - 12, cx + 10, cy + 30], fill=(28, 52, 86))
    d.arc([cx - 48, cy + 4, cx + 48, cy + 52], 190, 350, fill=(228, 234, 240), width=8)
    d.arc([cx - 34, cy + 20, cx + 34, cy + 58], 195, 345, fill=(228, 234, 240), width=7)

    # Stylized Japanese brush strokes along bottom hem
    for bx in (56, 112, 168):
        d.rounded_rectangle([bx, 204, bx + 32, 232], radius=4, outline=(222, 228, 234), width=4)
        d.line([bx + 6, 218, bx + 26, 218], fill=(222, 228, 234), width=4)
        d.line([bx + 16, 204, bx + 16, 232], fill=(222, 228, 234), width=4)

    return add_edge_ao(img, top=0.35, bottom=0.25, width=22, tint=(12, 22, 42))


def tile_awning_striped():
    """Marina / Hau'oli warm burgundy-terracotta & cream striped awning (Image 5!)."""
    cs = 256
    img = Image.new("RGB", (cs, cs), (126, 56, 52))
    d = ImageDraw.Draw(img)
    stripes = 8
    sw = cs // stripes
    for i in range(stripes):
        col = (128, 58, 54) if i % 2 == 0 else (222, 208, 186)
        x0 = i * sw
        d.rectangle([x0, 0, x0 + sw, cs], fill=col)
        # Subtle painted fold highlight & seam
        hi = (152, 74, 68) if i % 2 == 0 else (238, 228, 210)
        sh = (92, 38, 36) if i % 2 == 0 else (182, 168, 148)
        d.line([x0 + sw // 2, 0, x0 + sw // 2, cs], fill=hi, width=3)
        d.line([x0, 0, x0, cs], fill=sh, width=2)
    # Soft painterly grain
    n = (smooth_noise(cs, cs, scale=16, octaves=2) - 0.5) * 16.0
    arr = np.clip(np.asarray(img, dtype=np.float32) + n[:, :, None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    return add_edge_ao(img, top=0.28, bottom=0.42, width=26, tint=(42, 20, 24))


def tile_cedar_wood():
    """Warm Japanese honey-cedar timber planks (pillars, eaves, benches, fences)."""
    cs = 256
    arr = painterly_fill(cs, cs, (148, 108, 68), (16, 12, 8), scale=20)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    # Horizontal woodgrain streaks + plank seams
    for y in range(0, cs, 32):
        d.line([0, y, cs, y], fill=(82, 56, 34), width=3)
        d.line([0, y + 3, cs, y + 3], fill=(176, 134, 88), width=2)
    for _ in range(90):
        y = int(rng.integers(0, cs))
        x0 = int(rng.integers(0, cs - 40))
        ln = int(rng.integers(30, 110))
        c = (122, 86, 52) if rng.random() < 0.6 else (168, 126, 82)
        d.line([x0, y, min(cs, x0 + ln), y], fill=c, width=1)
    return add_edge_ao(img, top=0.22, bottom=0.30, width=18, tint=(48, 32, 20))


def tile_foliage():
    """Game Freak 3DS lush hand-painted layered leaf foliage (Image 1, 3, 5!)."""
    cs = 256
    arr = painterly_fill(cs, cs, (58, 118, 54), (16, 22, 14), scale=20, grad_y=(0.06, -0.08))
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    # Overlapping hand-painted leaf tufts from dark shadow base to bright sunlit tips
    layers = [
        (55, (38, 86, 46), (18, 28)),
        (65, (64, 132, 56), (14, 24)),
        (55, (104, 168, 68), (10, 18)),
        (30, (142, 196, 88), (6, 12)),
    ]
    for count, col, (rmin, rmax) in layers:
        for _ in range(count):
            cx = int(rng.integers(-10, cs + 10))
            cy = int(rng.integers(-10, cs + 10))
            rx = int(rng.integers(rmin, rmax))
            ry = int(rx * 0.72)
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
    return img


# ---------------------------------------------------------------------------
# BUILD MAIN ATLAS (1024x1024 + 512x512) & EMISSIVE ATLAS
# ---------------------------------------------------------------------------

atlas = Image.new("RGB", (1024, 1024), (128, 128, 128))
emissive = Image.new("RGB", (1024, 1024), (0, 0, 0))

paste_cell(atlas, tile_asphalt(False), 0, 0)
paste_cell(atlas, tile_asphalt(True),  1, 0)
paste_cell(atlas, tile_stone_sidewalk(), 2, 0)
paste_cell(atlas, tile_grass_planter(),  3, 0)

paste_cell(atlas, tile_kawara_green(), 0, 1)
paste_cell(atlas, tile_slate_roof(),   1, 1)
paste_cell(atlas, tile_malie_wall(),   2, 1)
paste_cell(atlas, tile_cafe_stucco(),  3, 1)

shoji_d, shoji_e = tile_shoji_window()
jpwin_d, jpwin_e = tile_jp_window()
mdoor_d, mdoor_e = tile_machiya_door()
cfrnt_d, cfrnt_e = tile_cafe_front()

paste_cell(atlas, shoji_d, 0, 2); paste_cell(emissive, shoji_e, 0, 2)
paste_cell(atlas, jpwin_d, 1, 2); paste_cell(emissive, jpwin_e, 1, 2)
paste_cell(atlas, mdoor_d, 2, 2); paste_cell(emissive, mdoor_e, 2, 2)
paste_cell(atlas, cfrnt_d, 3, 2); paste_cell(emissive, cfrnt_e, 3, 2)

paste_cell(atlas, tile_indigo_noren(),   0, 3)
paste_cell(atlas, tile_awning_striped(), 1, 3)
paste_cell(atlas, tile_cedar_wood(),     2, 3)
paste_cell(atlas, tile_foliage(),        3, 3)

p1024 = os.path.join(OUT_DIR, "atlas_pokemon_jp_3ds_1024.png")
p512  = os.path.join(OUT_DIR, "atlas_pokemon_jp_3ds_512.png")
pem   = os.path.join(OUT_DIR, "atlas_pokemon_jp_3ds_emissive.png")

atlas.save(p1024, optimize=True)
atlas.resize((512, 512), Image.Resampling.LANCZOS).save(p512, optimize=True)
emissive.resize((512, 512), Image.Resampling.LANCZOS).save(pem, optimize=True)


# ---------------------------------------------------------------------------
# BUILD DEDICATED 512x512 PROPS & SIGNS SHEET (2x2 quadrants)
#   (0,0) Carved wooden Malie shop sign
#   (1,0) Nagoya Bus Stop sign (市バス 栄)
#   (0,1) Japanese Vending Machine front (lit)
#   (1,1) Soft Radial Contact Shadow (RGBA saved separately too)
# ---------------------------------------------------------------------------

props = Image.new("RGB", (512, 512), (180, 176, 168))
dp = ImageDraw.Draw(props)

# (0,0) Carved circular wooden shop crest (Malie City / Marina style)
dp.rectangle([0, 0, 255, 255], fill=(142, 106, 62))
dp.ellipse([18, 18, 238, 238], fill=(176, 138, 82), outline=(74, 48, 24), width=10)
dp.ellipse([38, 38, 218, 218], fill=(116, 148, 152), outline=(92, 64, 34), width=6)
# Stylized teacup / kimono emblem in warm cream
dp.rounded_rectangle([78, 96, 178, 166], radius=22, fill=(238, 232, 216), outline=(58, 44, 32), width=5)
dp.arc([168, 108, 202, 150], -90, 90, fill=(238, 232, 216), width=8)
# Steam curls
for sx in (108, 128, 148):
    dp.arc([sx - 8, 56, sx + 8, 92], 110, 270, fill=(242, 238, 224), width=4)

# (1,0) Japanese Bus Stop Sign (Nagoya City Bus blue & white)
dp.rectangle([256, 0, 511, 255], fill=(236, 238, 240))
dp.ellipse([274, 18, 494, 238], fill=(240, 244, 246), outline=(36, 98, 162), width=14)
dp.rectangle([282, 102, 486, 154], fill=(36, 98, 162))
# Stylized bus icon above bar
dp.rounded_rectangle([346, 52, 422, 92], radius=8, fill=(46, 118, 182))
dp.rectangle([354, 60, 414, 76], fill=(214, 234, 246))
dp.ellipse([354, 86, 368, 98], fill=(32, 44, 56))
dp.ellipse([400, 86, 414, 98], fill=(32, 44, 56))
# White bars representing "市バス 栄"
for bx in (320, 356, 392, 428):
    dp.rectangle([bx, 116, bx + 22, 140], fill=(242, 246, 250))
dp.rectangle([344, 172, 424, 186], fill=(54, 72, 92))
dp.rectangle([360, 194, 408, 204], fill=(116, 128, 140))

# (0,1) Japanese Vending Machine front (crisp 3DS proportions)
dp.rectangle([0, 256, 255, 511], fill=(232, 234, 236))
dp.rectangle([0, 256, 255, 290], fill=(42, 116, 174))  # Nagoya blue header stripe
dp.rectangle([16, 300, 240, 412], fill=(246, 246, 236), outline=(146, 154, 164), width=4)
# 3 neat rows of drink cans
can_cols = [(196, 62, 58), (52, 134, 198), (74, 162, 78), (226, 168, 52), (168, 92, 52), (220, 224, 228)]
for row in range(3):
    ry = 310 + row * 34
    dp.rectangle([20, ry + 24, 236, ry + 30], fill=(184, 190, 198))
    for col in range(8):
        cx0 = 26 + col * 26
        cc = can_cols[(row * 3 + col) % len(can_cols)]
        dp.rounded_rectangle([cx0, ry, cx0 + 18, ry + 23], radius=3, fill=cc, outline=(52, 56, 64), width=1)
        # tiny red/blue selection button
        btn_c = (206, 68, 62) if row == 2 and col > 4 else (56, 132, 196)
        dp.rectangle([cx0 + 4, ry + 25, cx0 + 14, ry + 29], fill=btn_c)
# Dispenser slot & coin return
dp.rounded_rectangle([24, 434, 164, 492], radius=6, fill=(44, 52, 62), outline=(120, 128, 138), width=3)
dp.rectangle([182, 430, 234, 476], fill=(196, 200, 208), outline=(112, 118, 128), width=2)
dp.rectangle([196, 442, 220, 454], fill=(46, 56, 68))

# (1,1) Floral red & green flowerbox texture (Lumiose Image 4!)
fb = tile_foliage().resize((256, 256), Image.Resampling.LANCZOS)
dfb = ImageDraw.Draw(fb)
for _ in range(42):
    fx = int(rng.integers(14, 242))
    fy = int(rng.integers(14, 242))
    col = (218, 56, 58) if rng.random() < 0.72 else (244, 136, 146)
    dfb.ellipse([fx - 9, fy - 9, fx + 9, fy + 9], fill=col, outline=(138, 28, 34), width=2)
    dfb.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=(248, 224, 112))
props.paste(fb, (256, 256))

pprops = os.path.join(OUT_DIR, "props_pokemon_jp_3ds_512.png")
props.save(pprops, optimize=True)

# Separate RGBA soft contact shadow texture (for crisp grounded 3DS contact AO!)
ao_sz = 128
yy, xx = np.mgrid[0:ao_sz, 0:ao_sz]
nx = (xx - (ao_sz - 1) / 2.0) / (ao_sz * 0.48)
ny = (yy - (ao_sz - 1) / 2.0) / (ao_sz * 0.48)
dist = np.sqrt(nx * nx + ny * ny)
alpha = np.clip(1.0 - dist, 0.0, 1.0) ** 1.65
rgba = np.zeros((ao_sz, ao_sz, 4), dtype=np.uint8)
rgba[:, :, 0] = 24
rgba[:, :, 1] = 30
rgba[:, :, 2] = 48
rgba[:, :, 3] = (alpha * 175).astype(np.uint8)
pao = os.path.join(OUT_DIR, "contact_ao_128.png")
Image.fromarray(rgba, mode="RGBA").save(pao, optimize=True)

print("Generated Pokemon 3DS Japanese textures:")
for p in (p1024, p512, pem, pprops, pao):
    print(f"  {os.path.basename(p)}: {os.path.getsize(p)/1024:.1f} KB")
