#!/usr/bin/env python3
"""
PS2 Street Golfer x Dreamcast Shenmue Gritty Texture Suite (Shibuya 2005)
=========================================================================
Replaces clean procedural/vector textures with photo-gritty, desaturated,
multi-octave weathered Japanese urban textures with baked-in ambient occlusion,
rainwater drip streaks under every ledge/sill, tire wheel-ruts on sun-bleached
asphalt, stained poured concrete, and realistic smoked-glass office facades.
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT = os.path.join(REPO, "assets", "scene_shibuya_to01", "textures")
os.makedirs(OUT, exist_ok=True)


def fbm_2d(h, w, scales=(4, 8, 16, 32, 64), weights=(0.38, 0.26, 0.18, 0.11, 0.07), seed=1):
    """Tileable multi-octave value noise (gives organic photo-like concrete/grime blotches!)."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    for sc, wt in zip(scales, weights):
        gh, gw = max(2, h // sc), max(2, w // sc)
        grid = rng.uniform(0.0, 1.0, (gh, gw)).astype(np.float32)
        im = Image.fromarray((grid * 255).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * wt
    lo, hi = acc.min(), acc.max()
    return (acc - lo) / max(1e-5, hi - lo)


def vertical_rain_streaks(h, w, density=0.35, seed=7):
    """Authentic Shenmue/Tokyo dark vertical rainwater & soot drip streaks."""
    rng = np.random.default_rng(seed)
    col_seed = rng.uniform(0.0, 1.0, (1, w)).astype(np.float32)
    im = Image.fromarray((col_seed * 255).astype(np.uint8), mode="L").resize((w, 1), Image.Resampling.BILINEAR)
    # Smooth horizontally slightly so streaks are 2-5px wide
    cols = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255.0
    cols = np.clip((cols - (1.0 - density)) / max(0.05, density), 0.0, 1.0)
    y_fall = np.linspace(1.0, 0.12, h, dtype=np.float32)[:, None] ** 1.4
    patch = fbm_2d(h, w, scales=(8, 16, 32), weights=(0.5, 0.3, 0.2), seed=seed + 31)
    return np.clip(cols * y_fall * (0.45 + 0.55 * patch), 0.0, 1.0)


def save_rgb(arr, fn):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(os.path.join(OUT, fn))


def make_ps2_asphalt_and_sidewalk():
    # 1. Sun-bleached mottled PS2 Street Golfer / Shenmue Asphalt (512x512)
    # Bright worn gray asphalt (#66686c) with dual dark tire tracks, aggregate grit & tar patches!
    S = 512
    n_macro = fbm_2d(S, S, scales=(4, 8, 16, 32, 64), weights=(0.34, 0.26, 0.20, 0.12, 0.08), seed=201)
    n_fine = fbm_2d(S, S, scales=(2, 4, 8), weights=(0.5, 0.3, 0.2), seed=202)
    base = 88.0 + (n_macro - 0.5) * 32.0 + (n_fine - 0.5) * 18.0
    # Dual longitudinal dark tire wheel-ruts (along U/X direction -> horizontal in texture!)
    y = np.linspace(0.0, 1.0, S, dtype=np.float32)[:, None]
    rut1 = np.exp(-((y - 0.28) / 0.11) ** 2)
    rut2 = np.exp(-((y - 0.72) / 0.11) ** 2)
    base -= (rut1 + rut2) * 16.0
    # Subtle warmer/cooler mineral aggregate variation + organic dark patch repairs (zero straight lines!)
    n_patch = fbm_2d(S, S, scales=(8, 16, 32), weights=(0.5, 0.3, 0.2), seed=203)
    base -= np.clip(n_patch - 0.68, 0.0, 1.0) * 42.0
    rgb = np.stack([base * 0.99, base * 1.00, base * 1.02], axis=-1)
    save_rgb(rgb, "ps2_asphalt_worn.png")

    # 2. Gritty Japanese Sidewalk Concrete Tiles w/ Scuffed Joints & Curb Grime (512x512)
    n_m = fbm_2d(S, S, scales=(4, 8, 16, 32), weights=(0.35, 0.30, 0.20, 0.15), seed=204)
    n_f = fbm_2d(S, S, scales=(2, 4), weights=(0.6, 0.4), seed=205)
    base = 148.0 + (n_m - 0.5) * 36.0 + (n_f - 0.5) * 14.0
    rgb = np.stack([base * 1.01, base * 1.00, base * 0.96], axis=-1)
    # 8x8 concrete paving slab joints w/ dark grime in seams + per-tile value jitter
    step = 64
    rng = np.random.default_rng(206)
    for r in range(0, S, step):
        for c in range(0, S, step):
            jit = rng.uniform(0.92, 1.06)
            rgb[r:r + step, c:c + step, :] *= jit
            rgb[r:r + 2, c:c + step, :] *= 0.58
            rgb[r:r + step, c:c + 2, :] *= 0.58
    save_rgb(rgb, "ps2_sidewalk_grit.png")

    # 3. Shenmue-grade Stained Poured Concrete (viaducts, abutments, parapets, alleys — 512x512)
    n_m = fbm_2d(S, S, scales=(4, 8, 16, 32, 64), weights=(0.35, 0.25, 0.20, 0.12, 0.08), seed=207)
    streaks = vertical_rain_streaks(S, S, density=0.52, seed=208)
    base = 128.0 + (n_m - 0.5) * 44.0 - streaks * 38.0
    # Dark damp grime near bottom & top roof overhang
    y_grad = np.linspace(0.0, 1.0, S, dtype=np.float32)[:, None]
    ao_bot = np.clip((y_grad - 0.72) / 0.28, 0.0, 1.0) ** 1.6
    ao_top = np.clip((0.14 - y_grad) / 0.14, 0.0, 1.0) ** 1.4
    base *= (1.0 - 0.34 * ao_bot - 0.22 * ao_top)
    # Slight greenish-brown moss/soot tint in damp lower zone
    rgb = np.stack([base * 1.00, base * (1.00 + 0.03 * ao_bot), base * (0.96 - 0.05 * ao_bot)], axis=-1)
    # Subtle horizontal formwork seam lines & tie holes
    for ry in (128, 256, 384):
        rgb[ry:ry + 2, :, :] *= 0.72
        for cx in range(32, S, 64):
            rgb[ry - 18:ry - 14, cx - 2:cx + 2, :] *= 0.55
    save_rgb(rgb, "ps2_concrete_dirty.png")

    # 4. Worn Weathered Road Paint (scuffed off-white, NEVER sterile #FFFFFF!)
    n_p = fbm_2d(S, S, scales=(2, 4, 16, 32), weights=(0.35, 0.25, 0.25, 0.15), seed=209)
    pbase = 204.0 + (n_p - 0.5) * 44.0
    # Tire scuff darkenings
    pbase -= (n_p < 0.24) * 32.0
    rgb = np.stack([pbase * 1.00, pbase * 0.99, pbase * 0.95], axis=-1)
    save_rgb(rgb, "ps2_paint_worn.png")


def make_ps2_shibuya_facades():
    """
    6 authentic PS2 Street Golfer x Dreamcast Shenmue architectural facade atlases (512x512):
    Desaturated real-world Tokyo palette, baked shadow under every floor ledge, rainwater
    drip streaks under sills, varied recessed blinds behind dark smoked glass!
    """
    S = 512

    # A. Street Golfer Right-Row Iconic Horizontal-Band Precast Concrete & Smoked-Glass Office (512x512)
    n_c = fbm_2d(S, S, scales=(4, 8, 16, 32), weights=(0.35, 0.28, 0.22, 0.15), seed=210)
    streaks = vertical_rain_streaks(S, S, density=0.45, seed=211)
    im = Image.new("RGB", (S, S), (166, 165, 160))
    arr = np.asarray(im, dtype=np.float32)
    arr = arr * (0.86 + 0.24 * n_c[:, :, None]) - streaks[:, :, None] * 26.0
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(212)
    fl_h = 128  # 4 stories per tile!
    for fl in range(4):
        y0 = fl * fl_h
        # Precast concrete spandrel band (y0..y0+56) w/ vertical panel joints + top shadow!
        d.rectangle([0, y0, S, y0 + 6], fill=(92, 92, 90))  # baked ledge shadow!
        for px in range(0, S, 64):
            d.line([(px, y0), (px, y0 + 56)], fill=(116, 115, 110), width=2)
        # Deep dark smoked-glass ribbon window (y0+56..y0+122)
        d.rectangle([0, y0 + 54, S, y0 + 60], fill=(42, 46, 50))  # deep soffit shadow!
        d.rectangle([0, y0 + 60, S, y0 + 122], fill=(28, 36, 44))
        for wx in range(0, S, 32):
            # Subtle interior blinds / cool office ceiling reflection inside smoked glass
            v = rng.random()
            if v < 0.28:
                # Half-pulled desaturated pale blinds
                bh = int(rng.integers(14, 38))
                d.rectangle([wx + 3, y0 + 62, wx + 29, y0 + 62 + bh], fill=(104, 108, 106))
                for by in range(y0 + 64, y0 + 62 + bh, 4):
                    d.line([(wx + 3, by), (wx + 29, by)], fill=(78, 82, 80), width=1)
            elif v < 0.50:
                # Faint muted office interior depth
                d.rectangle([wx + 3, y0 + 64, wx + 29, y0 + 118], fill=(42, 50, 56))
            # Subtle diagonal sky sheen across dark glass
            d.polygon([(wx + 4, y0 + 62), (wx + 14, y0 + 62), (wx + 6, y0 + 118), (wx + 3, y0 + 118)], fill=(54, 66, 76))
            # Dark aluminum vertical mullion
            d.rectangle([wx, y0 + 56, wx + 3, y0 + 124], fill=(46, 48, 52))
        # Sill lip + rain drip shadow below sill!
        d.rectangle([0, y0 + 122, S, y0 + 128], fill=(124, 124, 120))
    arr = np.asarray(im, dtype=np.float32) * (0.92 + 0.14 * n_c[:, :, None]) - streaks[:, :, None] * 14.0
    save_rgb(arr, "ps2_fac_ribbed_office.png")

    # B. Street Golfer Left-Corner Chamfered Stone Department Store Grid (512x512 — warm weathered grey-tan limestone!)
    n_c = fbm_2d(S, S, scales=(4, 8, 16, 32), weights=(0.38, 0.28, 0.20, 0.14), seed=213)
    streaks = vertical_rain_streaks(S, S, density=0.48, seed=214)
    arr = np.ones((S, S, 3), dtype=np.float32) * np.array([152.0, 146.0, 136.0])
    arr = arr * (0.84 + 0.26 * n_c[:, :, None]) - streaks[:, :, None] * 28.0
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(215)
    for r in range(8):
        for c in range(8):
            x0, y0 = c * 64, r * 64
            # Stone grid frame around each recessed smoked-glass window!
            d.rectangle([x0, y0, x0 + 64, y0 + 64], outline=(96, 92, 86), width=2)
            # Deep baked shadow around window opening
            d.rectangle([x0 + 8, y0 + 10, x0 + 56, y0 + 54], fill=(32, 38, 42), outline=(66, 64, 60), width=3)
            # Dark interior glass + occasional muted beige curtains
            if rng.random() < 0.25:
                d.rectangle([x0 + 12, y0 + 14, x0 + 52, y0 + 48], fill=(96, 94, 84))
            else:
                d.rectangle([x0 + 12, y0 + 14, x0 + 52, y0 + 50], fill=(40, 48, 54))
                d.polygon([(x0 + 14, y0 + 16), (x0 + 28, y0 + 16), (x0 + 18, y0 + 48), (x0 + 12, y0 + 48)], fill=(64, 74, 82))
            # Subtle vertical drip below sill
            d.rectangle([x0 + 8, y0 + 54, x0 + 56, y0 + 59], fill=(112, 108, 100))
    arr = np.asarray(im, dtype=np.float32) - streaks[:, :, None] * 14.0
    save_rgb(arr, "ps2_fac_corner_stone.png")

    # C. Shenmue Heavily Weathered Stained Stucco / Mortar Wall (512x512 — sh_660.jpg DNA!)
    n_m = fbm_2d(S, S, scales=(4, 8, 16, 32, 64), weights=(0.36, 0.28, 0.18, 0.12, 0.06), seed=216)
    n_s = fbm_2d(S, S, scales=(8, 16, 32), weights=(0.5, 0.3, 0.2), seed=217)
    streaks = vertical_rain_streaks(S, S, density=0.62, seed=218)
    base = 154.0 + (n_m - 0.5) * 48.0 - streaks * 46.0 - np.clip(n_s - 0.58, 0.0, 1.0) * 65.0
    y_g = np.linspace(0.0, 1.0, S, dtype=np.float32)[:, None]
    ao_top = np.clip((0.18 - y_g) / 0.18, 0.0, 1.0) ** 1.5
    ao_bot = np.clip((y_g - 0.78) / 0.22, 0.0, 1.0) ** 1.6
    base *= (1.0 - 0.30 * ao_top - 0.32 * ao_bot)
    rgb = np.stack([base * 1.00, base * 0.99, base * 0.94], axis=-1)
    save_rgb(rgb, "ps2_fac_stained_stucco.png")

    # D. Desaturated Weathered Showa Brown-Grey Ceramic Tile (512x512 — NO loud orange Lego brick!)
    n_m = fbm_2d(S, S, scales=(4, 8, 16, 32), weights=(0.36, 0.26, 0.22, 0.16), seed=219)
    streaks = vertical_rain_streaks(S, S, density=0.50, seed=220)
    rgb = np.ones((S, S, 3), dtype=np.float32) * np.array([124.0, 102.0, 90.0])
    rng = np.random.default_rng(221)
    th, tw = 16, 32
    for row in range(0, S, th):
        off = (tw // 2) if ((row // th) % 2 == 1) else 0
        for col in range(-tw, S + tw, tw):
            c0, c1 = max(0, col + off), min(S, col + off + tw)
            if c1 <= c0:
                continue
            jit = rng.uniform(0.86, 1.12)
            rgb[row:row + th, c0:c1, :] *= jit
            rgb[row:row + 2, c0:c1, :] *= 0.55  # dark stained mortar
            rgb[row:row + th, c0:min(S, c0 + 2), :] *= 0.55
    rgb = rgb * (0.85 + 0.26 * n_m[:, :, None]) - streaks[:, :, None] * 28.0
    save_rgb(rgb, "ps2_fac_showa_tile.png")

    # E. Muted Realistic Tokyo Smoked-Glass Curtain Wall (512x512 — NO yellow/blue clown checkerboard!)
    n_c = fbm_2d(S, S, scales=(4, 8, 16, 32), weights=(0.35, 0.30, 0.20, 0.15), seed=222)
    im = Image.new("RGB", (S, S), (58, 66, 74))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(223)
    rows, cols = 8, 8
    cw, ch = S // cols, S // rows
    for r in range(rows):
        # Coherent floor-by-floor interior office lighting (realistic, NOT random per-pane pixels!)
        floor_lit = rng.random() < 0.32
        for c in range(cols):
            x0, y0 = c * cw, r * ch
            # Dark anodized steel spandrel band
            d.rectangle([x0, y0 + ch - 20, x0 + cw, y0 + ch], fill=(66, 70, 76))
            d.line([(x0, y0 + ch - 20), (x0 + cw, y0 + ch - 20)], fill=(38, 42, 46), width=2)
            # Smoked dark blue-grey glass w/ subtle office depth
            if floor_lit and rng.random() < 0.65:
                gcol = (94, 98, 96)  # muted cool-beige lit office behind dark tinted glass
            else:
                gcol = (44, 54, 64) if rng.random() < 0.6 else (56, 68, 80)
            d.rectangle([x0 + 3, y0 + 3, x0 + cw - 3, y0 + ch - 21], fill=gcol)
            # Subtle vertical sky reflection highlight
            d.polygon([(x0 + 6, y0 + 4), (x0 + 20, y0 + 4), (x0 + 10, y0 + ch - 22), (x0 + 4, y0 + ch - 22)],
                      fill=(gcol[0] + 16, gcol[1] + 20, gcol[2] + 24))
            # Crisp dark charcoal aluminum mullions
            d.rectangle([x0, y0, x0 + cw, y0 + ch], outline=(34, 38, 42), width=3)
    arr = np.asarray(im, dtype=np.float32) * (0.90 + 0.18 * n_c[:, :, None])
    save_rgb(arr, "ps2_fac_curtain_muted.png")

    # F. Weathered Dark Slate-Steel Commercial Panel (512x512 — sleek dark Tokyo mid-rise!)
    n_m = fbm_2d(S, S, scales=(4, 8, 16, 32), weights=(0.35, 0.28, 0.22, 0.15), seed=224)
    streaks = vertical_rain_streaks(S, S, density=0.42, seed=225)
    base = 76.0 + (n_m - 0.5) * 28.0 - streaks * 20.0
    rgb = np.stack([base * 0.96, base * 0.99, base * 1.04], axis=-1)
    for y0 in range(0, S, 64):
        rgb[y0:y0 + 3, :, :] *= 0.62
    for x0 in range(0, S, 128):
        rgb[:, x0:x0 + 2, :] *= 0.68
    save_rgb(rgb, "ps2_fac_dark_slate.png")


if __name__ == "__main__":
    make_ps2_asphalt_and_sidewalk()
    make_ps2_shibuya_facades()
    print("PS2 STREET GOLFER x DREAMCAST SHENMUE GRITTY TEXTURE SUITE GENERATED ->", OUT)
