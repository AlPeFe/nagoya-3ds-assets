#!/usr/bin/env python3
"""
Weathered Japanese Urban Building Facade PBR Generator (512x512 Seamless)
=========================================================================
Replaces uniform single-color building walls with genuinely textured, lived-in
Nagoya architectural facades featuring:
  - Real ALC concrete panel joints, tie-holes & vertical rain-drip streaks (雨だれ)
  - Kiln-varied Japanese exterior ceramic tiles (二丁掛タイル) w/ mortar joints & grime
  - Brushed anodized aluminum curtain-wall panels w/ dark expansion joints
  - Weathered Showa spray-stucco (リシン吹き付け) w/ mottled patina & rust/water streaks
  - Narrow horizontal Japanese residential siding (サイディング) w/ shadowed overlaps
  - Matching OpenGL Normal + Roughness maps so Godot 4 sunlight catches every seam & tile!
"""

import os
import numpy as np
from PIL import Image, ImageFilter

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT = os.path.join(REPO, "assets", "scene_nagoya_district", "textures")
os.makedirs(OUT, exist_ok=True)


def seamless_fbm(size, octaves, seed):
    """100% tileable multi-octave smooth noise in [-1, 1] using FFT/periodic cosine waves or rolled blurs."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp_sum = 0.0
    for res, weight in octaves:
        grid = rng.uniform(-1.0, 1.0, (res, res)).astype(np.float32)
        # Tile 3x3 before upsampling so edges wrap 100% seamlessly!
        t3 = np.tile(grid, (3, 3))
        im = Image.fromarray(((t3 * 0.5 + 0.5) * 255.0).astype(np.uint8), "L")
        up = np.asarray(im.resize((size * 3, size * 3), Image.Resampling.BICUBIC), dtype=np.float32)
        crop = (up[size:size * 2, size:size * 2] / 255.0) * 2.0 - 1.0
        acc += crop * weight
        amp_sum += weight
    return acc / max(1e-5, amp_sum)


def vertical_rain_streaks(size, seed, intensity=1.0, count=28):
    """Authentic Japanese urban rain-drip streaks (雨だれ) weeping vertically along facades!"""
    rng = np.random.default_rng(seed)
    streaks = np.zeros((size, size), dtype=np.float32)
    # 1D column streak noise (subtle continuous vertical stain lines)
    col_noise = seamless_fbm(size, [(16, 0.5), (48, 0.5)], seed + 10)
    col_profile = np.mean(col_noise, axis=0, keepdims=True)
    streaks += np.clip(-col_profile, 0.0, 1.0) * 0.35

    # Distinct localized vertical drip trails starting near panel seams / ledges
    ys = np.linspace(0.0, 1.0, size, dtype=np.float32)[:, None]
    for _ in range(count):
        cx = int(rng.integers(0, size))
        w = int(rng.integers(3, 12))
        y_start = float(rng.uniform(0.0, 0.65))
        length = float(rng.uniform(0.18, 0.65))
        strength = float(rng.uniform(0.25, 0.85))
        # Tapered vertical fade
        dy = (ys - y_start) % 1.0
        v_env = np.where(dy < length, np.exp(-dy / max(0.05, length * 0.42)) * (1.0 - dy / length), 0.0)
        xs = np.arange(size)
        dx = np.minimum(np.abs(xs - cx), size - np.abs(xs - cx))
        h_env = np.exp(-0.5 * (dx / max(1.0, w * 0.55)) ** 2)[None, :]
        streaks += v_env * h_env * strength

    # Modulate gently with blotchy noise so streaks look organic, never ruler-straight!
    mottle = seamless_fbm(size, [(8, 0.6), (24, 0.4)], seed + 99) * 0.35 + 0.85
    return np.clip(streaks * mottle * intensity, 0.0, 1.0)


def height_to_normal(h_map, strength=2.2):
    dx = (np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)) * strength
    dy = (np.roll(h_map, -1, axis=0) - np.roll(h_map, 1, axis=0)) * strength
    nz = np.ones_like(dx)
    inv = 1.0 / np.sqrt(dx * dx + dy * dy + nz * nz)
    rgb = np.stack([(-dx * inv) * 0.5 + 0.5, (dy * inv) * 0.5 + 0.5, (nz * inv) * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_pbr(prefix, diff_f, height_f, rough_f, norm_str=2.2):
    Image.fromarray(np.clip(diff_f, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, f"{prefix}_diff.png"))
    Image.fromarray(height_to_normal(height_f, strength=norm_str), "RGB").save(os.path.join(OUT, f"{prefix}_norm.png"))
    Image.fromarray(np.clip(rough_f * 255.0, 40, 250).astype(np.uint8), "L").save(os.path.join(OUT, f"{prefix}_rough.png"))


# 1. WEATHERED WHITE/CONCRETE ZAKKYO & CLINIC ALC PANEL FACADE (Photo 2 & Photo 4!)
def make_alc_concrete_white():
    S = 512
    rng = np.random.default_rng(101)
    mottle = seamless_fbm(S, [(4, 0.45), (12, 0.35), (32, 0.20)], 101)
    grain = rng.normal(0.0, 4.8, (S, S, 1)).astype(np.float32)
    streaks = vertical_rain_streaks(S, 102, intensity=0.58, count=34)

    base = np.array([204.0, 202.0, 196.0], dtype=np.float32)
    img = np.broadcast_to(base, (S, S, 3)).copy()
    img += mottle[:, :, None] * np.array([15.0, 14.0, 12.0]) + grain
    # Subtle warm/cool panel-by-panel tonal variation (4x4 ALC concrete panels!)
    h_map = mottle * 0.14 + rng.normal(0.0, 0.05, (S, S)).astype(np.float32)
    pw, ph = 128, 128
    for r in range(4):
        for c in range(4):
            y0, x0 = r * ph, c * pw
            dv = rng.uniform(-7.0, 7.0)
            img[y0:y0 + ph, x0:x0 + pw, :] += dv
            # Deep recessed architectural panel expansion joints (crisp 4px grooves!)
            img[y0:y0 + 3, x0:x0 + pw, :] *= 0.66
            img[y0:y0 + ph, x0:x0 + 3, :] *= 0.70
            h_map[y0:y0 + 3, x0:x0 + pw] -= 0.75
            h_map[y0:y0 + ph, x0:x0 + 3] -= 0.75
            # Rain grime darkening directly below each horizontal panel seam!
            for dy in range(3, 24):
                fade = np.exp(-(dy - 3) / 6.5) * 0.16
                img[y0 + dy, x0:x0 + pw, :] *= (1.0 - fade)
            # Subtle concrete formwork tie-holes (P-con dots)
            for ty in (y0 + 34, y0 + 94):
                for tx in (x0 + 32, x0 + 96):
                    img[ty - 2:ty + 3, tx - 2:tx + 3, :] *= 0.62
                    h_map[ty - 2:ty + 3, tx - 2:tx + 3] -= 0.55

    # Apply organic brownish-grey Nagoya rain streaks (雨だれ)
    grime_col = np.array([106.0, 102.0, 95.0], dtype=np.float32)
    a = (streaks * 0.44)[:, :, None]
    img = img * (1.0 - a) + grime_col * a
    rough = np.clip(0.82 + streaks * 0.12 - mottle * 0.06, 0.65, 0.96)
    save_pbr("tex_fac_alc_white", img, h_map, rough, norm_str=2.6)


# 2. WEATHERED SHOWA SPRAY-STUCCO YELLOW/CREAM HOUSE (Photo 5!)
def make_showa_stucco_cream():
    S = 512
    rng = np.random.default_rng(201)
    mottle = seamless_fbm(S, [(4, 0.45), (10, 0.35), (28, 0.20)], 201)
    spray = rng.normal(0.0, 7.5, (S, S, 1)).astype(np.float32)  # Coarse Japanese rishin stucco!
    streaks = vertical_rain_streaks(S, 202, intensity=0.68, count=40)

    base = np.array([196.0, 178.0, 134.0], dtype=np.float32)
    img = np.broadcast_to(base, (S, S, 3)).copy()
    img += mottle[:, :, None] * np.array([18.0, 16.0, 13.0]) + spray
    h_map = mottle * 0.18 + rng.normal(0.0, 0.16, (S, S)).astype(np.float32)

    # Subtle vertical joint lines every 128px + weathered olive-brown water stains
    for x0 in range(0, S, 128):
        img[:, x0:x0 + 2, :] *= 0.78
        h_map[:, x0:x0 + 2] -= 0.45
    grime_col = np.array([108.0, 98.0, 78.0], dtype=np.float32)
    a = (streaks * 0.46)[:, :, None]
    img = img * (1.0 - a) + grime_col * a
    rough = np.clip(0.88 + streaks * 0.08 - mottle * 0.04, 0.72, 0.98)
    save_pbr("tex_fac_showa_cream", img, h_map, rough, norm_str=2.8)


# 3. WEATHERED TERRACOTTA BRICK OFFICE & DUSTY-ROSE CERAMIC TILE MANSION (Photos 1 & 3!)
def make_ceramic_tile_facade(prefix, base_rgb, lum_var, warm_var, mortar_rgb, tw, th, stagger, seed, grime_str=0.42):
    S = 512
    assert S % tw == 0 and S % th == 0, f"tw={tw}, th={th} must divide {S} for seamless tiling!"
    rng = np.random.default_rng(seed)
    mottle = seamless_fbm(S, [(4, 0.5), (14, 0.5)], seed)
    streaks = vertical_rain_streaks(S, seed + 5, intensity=0.62, count=36)

    img = np.broadcast_to(np.array(mortar_rgb, dtype=np.float32), (S, S, 3)).copy()
    h_map = np.full((S, S), -0.65, dtype=np.float32)
    rough = np.full((S, S), 0.90, dtype=np.float32)

    rows = S // th
    cols = S // tw
    for r in range(rows):
        off = (tw // 2) if (stagger and r % 2 == 1) else 0
        y0 = r * th
        # Pre-generate per-column colors so wrapped edge tiles match seamlessly across X=0/512!
        col_colors = []
        for _ in range(cols):
            lum = rng.uniform(-1.0, 1.0) * lum_var
            warm = rng.uniform(-1.0, 1.0) * warm_var
            tv = np.array([lum + warm, lum + warm * 0.25, lum - warm * 0.80], dtype=np.float32)
            # Occasional slightly darker kiln-fired accent tile
            if rng.random() < 0.14:
                tv -= np.array([14.0, 12.0, 11.0], dtype=np.float32)
            col_colors.append(np.array(base_rgb, dtype=np.float32) + tv)

        for c in range(cols):
            col_t = col_colors[c]
            x_start = (c * tw + off) % S
            tile_h = 0.25 + rng.uniform(-0.04, 0.04)
            tile_r = 0.64 + rng.uniform(-0.06, 0.06)
            for dy in range(2, th - 1):
                yy = y0 + dy
                for dx in range(2, tw - 1):
                    xx = (x_start + dx) % S
                    img[yy, xx, :] = col_t
                    h_map[yy, xx] = tile_h
                    rough[yy, xx] = tile_r

    # Add micro-grain, large-scale weathering mottle & vertical rain streaks!
    grain = rng.normal(0.0, 4.2, (S, S, 1)).astype(np.float32)
    img += mottle[:, :, None] * 14.0 + grain
    grime_col = np.array([58.0, 54.0, 52.0], dtype=np.float32)
    a = (streaks * grime_str)[:, :, None]
    img = img * (1.0 - a) + grime_col * a
    rough = np.clip(rough + streaks * 0.22, 0.45, 0.96)
    save_pbr(prefix, img, h_map, rough, norm_str=3.0)


# 4. BRUSHED SILVER ALUMINUM CURTAIN-WALL PANELS (Photo 1!)
def make_silver_curtain_panel():
    S = 512
    rng = np.random.default_rng(301)
    mottle = seamless_fbm(S, [(4, 0.5), (16, 0.5)], 301)
    streaks = vertical_rain_streaks(S, 302, intensity=0.35, count=20)
    # Subtle vertical brushed-aluminum sheen
    brush = rng.normal(0.0, 3.2, (1, S, 1)).astype(np.float32) + rng.normal(0.0, 2.0, (S, S, 1)).astype(np.float32)

    base = np.array([186.0, 192.0, 198.0], dtype=np.float32)
    img = np.broadcast_to(base, (S, S, 3)).copy() + mottle[:, :, None] * 10.0 + brush
    h_map = np.zeros((S, S), dtype=np.float32)
    rough = np.full((S, S), 0.36, dtype=np.float32)

    # Crisp metallic curtain-wall cladding modules (128x64) w/ dark silicone gaskets
    for r in range(8):
        y0 = r * 64
        for c in range(4):
            x0 = c * 128
            img[y0:y0 + 64, x0:x0 + 128, :] += rng.uniform(-6.0, 6.0)
            img[y0:y0 + 3, x0:x0 + 128, :] *= 0.42
            img[y0:y0 + 64, x0:x0 + 3, :] *= 0.45
            h_map[y0:y0 + 3, x0:x0 + 128] = -0.85
            h_map[y0:y0 + 64, x0:x0 + 3] = -0.85
            rough[y0:y0 + 3, x0:x0 + 128] = 0.88
            rough[y0:y0 + 64, x0:x0 + 3] = 0.88

    grime_col = np.array([112.0, 116.0, 122.0], dtype=np.float32)
    a = (streaks * 0.28)[:, :, None]
    img = img * (1.0 - a) + grime_col * a
    rough = np.clip(rough + streaks * 0.18, 0.25, 0.90)
    save_pbr("tex_fac_silver_alu", img, h_map, rough, norm_str=2.5)


# 5. DARK CHARCOAL ARCHITECTURAL SLATE/CONCRETE CLADDING (Photo 3 & Izakaya!)
def make_dark_slate_panel():
    S = 512
    rng = np.random.default_rng(401)
    mottle = seamless_fbm(S, [(4, 0.45), (14, 0.35), (36, 0.20)], 401)
    streaks = vertical_rain_streaks(S, 402, intensity=0.52, count=30)
    grain = rng.normal(0.0, 4.2, (S, S, 1)).astype(np.float32)

    base = np.array([64.0, 68.0, 74.0], dtype=np.float32)
    img = np.broadcast_to(base, (S, S, 3)).copy() + mottle[:, :, None] * 11.0 + grain
    h_map = mottle * 0.14
    rough = np.full((S, S), 0.74, dtype=np.float32)

    # Vertical fluted architectural concrete ribs + horizontal panel seams!
    for x0 in range(0, S, 32):
        img[:, x0:x0 + 3, :] *= 0.68
        img[:, x0 + 3:x0 + 5, :] *= 1.12
        h_map[:, x0:x0 + 3] -= 0.55
    for y0 in range(0, S, 128):
        img[y0:y0 + 3, :, :] *= 0.55
        h_map[y0:y0 + 3, :] -= 0.75

    # Subtle dusty pale-grey rainwater dust streaks on dark slate!
    dust_col = np.array([96.0, 96.0, 94.0], dtype=np.float32)
    a = (streaks * 0.30)[:, :, None]
    img = img * (1.0 - a) + dust_col * a
    rough = np.clip(rough + streaks * 0.14, 0.58, 0.95)
    save_pbr("tex_fac_dark_slate", img, h_map, rough, norm_str=2.6)


# 6. NARROW JAPANESE RESIDENTIAL HORIZONTAL SIDING (サイディング, Pink-Beige Townhouse — Photo 5!)
def make_townhouse_siding():
    S = 512
    rng = np.random.default_rng(501)
    mottle = seamless_fbm(S, [(4, 0.5), (16, 0.5)], 501)
    streaks = vertical_rain_streaks(S, 502, intensity=0.55, count=32)
    grain = rng.normal(0.0, 4.0, (S, S, 1)).astype(np.float32)

    base = np.array([196.0, 174.0, 162.0], dtype=np.float32)
    img = np.broadcast_to(base, (S, S, 3)).copy() + mottle[:, :, None] * 12.0 + grain
    h_map = mottle * 0.10
    rough = np.full((S, S), 0.76, dtype=np.float32)

    # Crisp horizontal siding courses every 16px + vertical expansion joint every 256px!
    for y0 in range(0, S, 16):
        img[y0:y0 + 2, :, :] *= 0.72
        img[y0 + 2:y0 + 4, :, :] *= 1.05
        h_map[y0:y0 + 2, :] -= 0.65
    for x0 in (0, 256):
        img[:, x0:x0 + 3, :] *= 0.68
        h_map[:, x0:x0 + 3] -= 0.60

    grime_col = np.array([104.0, 94.0, 88.0], dtype=np.float32)
    a = (streaks * 0.38)[:, :, None]
    img = img * (1.0 - a) + grime_col * a
    rough = np.clip(rough + streaks * 0.16, 0.60, 0.95)
    save_pbr("tex_fac_town_siding", img, h_map, rough, norm_str=2.7)


if __name__ == "__main__":
    make_alc_concrete_white()
    make_showa_stucco_cream()
    make_silver_curtain_panel()
    make_dark_slate_panel()
    make_townhouse_siding()
    # Terracotta Red-Brown Office Brick (Photo 1) — 64x32 divides 512 cleanly!
    make_ceramic_tile_facade("tex_fac_terracotta", (134, 82, 64), 13.0, 7.0, (82, 62, 54), 64, 32, True, 601, grime_str=0.46)
    # Dusty-Rose Apartment Ceramic Tile (Photo 3) — 64x16 divides 512 cleanly!
    make_ceramic_tile_facade("tex_fac_rose_tile",  (154, 122, 112), 11.0, 4.5, (96, 82, 76), 64, 16, False, 602, grime_str=0.44)
    # Sandstone Nagoya Mansion 45-Nichogake Tile (MANSION_T1) — 32x16 divides 512 cleanly!
    make_ceramic_tile_facade("tex_fac_mansion_sand", (188, 174, 152), 11.0, 3.8, (124, 116, 104), 32, 16, False, 603, grime_str=0.42)
    # Cool Grey Nagoya Mansion 45-Nichogake Tile (MANSION_T2) — 32x16 divides 512 cleanly!
    make_ceramic_tile_facade("tex_fac_mansion_grey", (158, 164, 170), 10.0, 2.2, (104, 108, 112), 32, 16, False, 604, grime_str=0.45)
    print("ALL 9 WEATHERED NAGOYA FACADE PBR SETS GENERATED ->", OUT)
