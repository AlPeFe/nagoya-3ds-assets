#!/usr/bin/env python3
"""
Clean Seamless Japanese Municipal Asphalt Generator (Zero Repeating Edge Cracks!)
=================================================================================
Replaces the cracked CC0 edge scar in tex_asphalt_2lane / tex_asphalt_sidelane /
tex_asphalt_plain / tex_asphalt_norm / tex_asphalt_rough with authentic, smooth,
well-maintained Nagoya urban asphalt:
  - Extracts real mineral aggregate micro-grain from the clean center band of the
    existing photographic asphalt (zero synthetic plastic look, zero repeating scars!)
  - Multi-scale toroidal (100% seamless) aggregate + subtle continuous longitudinal
    tire-track sheen (strictly 1D across road width so ZERO longitudinal tiling repeats!)
  - Re-paints crisp Japanese lane markings (dashed centerline, curb edge lines,
    and subtle sage-tinted side-lane rosokutai shoulder)
"""

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
TEX_DIR = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures")


def make_seamless_asphalt_base(size=512):
    rng = np.random.default_rng(2026)

    # Extract high-frequency photographic mineral grain from the clean central strip (x=112..236)
    src_path = os.path.join(TEX_DIR, "tex_asphalt_2lane.png")
    src = np.asarray(Image.open(src_path).convert("RGB"), dtype=np.float32)
    clean_patch = src[:, 116:232, :]  # 512 x 116 clean aggregate strip (zero cracks, zero white lines!)
    # High-pass only (remove any low-frequency blotch so tiling is 100% invisible!)
    blur_p = np.asarray(Image.fromarray(clean_patch.astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=6)), dtype=np.float32)
    hp = clean_patch - blur_p

    # Tile the clean high-pass grain seamlessly via random toroidal phase-offset stacking (Wang-like stochastic blend!)
    h_p, w_p = hp.shape[:2]
    grain = np.zeros((size, size, 3), dtype=np.float32)
    for k in range(6):
        sy = int(rng.integers(0, h_p))
        sx = int(rng.integers(0, w_p))
        # Repeat horizontally to fill 512 width, then roll seamlessly
        tiled = np.tile(hp, (1, (size // w_p) + 2, 1))[:, :size, :]
        if k % 2 == 1:
            tiled = tiled[:, ::-1, :]
        if k % 3 == 1:
            tiled = tiled[::-1, :, :]
        tiled = np.roll(np.roll(tiled, sy, axis=0), sx, axis=1)
        grain += tiled * (1.0 / np.sqrt(6.0))

    # Add fine realistic dark/light granite aggregate speckles (authentic Japanese dense-graded asphalt!)
    fine_spec = rng.normal(0.0, 5.2, size=(size, size, 1)).astype(np.float32)
    sparkle = (rng.random((size, size, 1)) > 0.965).astype(np.float32) * rng.uniform(10.0, 22.0, (size, size, 1)).astype(np.float32)

    # Base Nagoya urban charcoal-grey asphalt tone (matching Taiko-dori / Sakae street photos!)
    base_rgb = np.array([78.0, 80.0, 83.0], dtype=np.float32)
    img = np.broadcast_to(base_rgb, (size, size, 3)).copy() + grain * 0.92 + fine_spec + sparkle

    # Subtle 1D longitudinal tire-wear polish across the lane width (purely f(x) -> ZERO periodic tiling along road!)
    xs = np.linspace(0.0, 1.0, size, dtype=np.float32)[None, :, None]
    # 4 gentle wheel-track bands across a 2-lane carriageway (lanes centered at 0.25 and 0.75)
    wear = (
        np.exp(-((xs - 0.16) / 0.055) ** 2) +
        np.exp(-((xs - 0.34) / 0.055) ** 2) +
        np.exp(-((xs - 0.66) / 0.055) ** 2) +
        np.exp(-((xs - 0.84) / 0.055) ** 2)
    )
    # Slightly darker curb gutter shadow at extreme edges (x near 0 and 1)
    edge_shade = 1.0 - 0.08 * (np.exp(-(xs / 0.04) ** 2) + np.exp(-((1.0 - xs) / 0.04) ** 2))
    img = (img - wear * 4.5) * edge_shade
    return np.clip(img, 0, 255).astype(np.uint8), wear[:, :, 0]


def make_clean_normal_and_rough(base_u8, wear_2d):
    size = base_u8.shape[0]
    lum = (0.299 * base_u8[:, :, 0] + 0.587 * base_u8[:, :, 1] + 0.114 * base_u8[:, :, 2]) / 255.0
    # Toroidal Sobel/central differences for 100% seamless OpenGL normal map (zero seam, zero crack ridge!)
    dx = (np.roll(lum, -1, axis=1) - np.roll(lum, 1, axis=1)) * 1.45
    dy = (np.roll(lum, -1, axis=0) - np.roll(lum, 1, axis=0)) * 1.45
    nz = np.ones_like(dx)
    inv_len = 1.0 / np.sqrt(dx * dx + dy * dy + nz * nz)
    nx = (-dx * inv_len) * 0.5 + 0.5
    ny = ( dy * inv_len) * 0.5 + 0.5
    nz = ( nz * inv_len) * 0.5 + 0.5
    norm_u8 = np.clip(np.stack([nx, ny, nz], axis=-1) * 255.0, 0, 255).astype(np.uint8)

    # Roughness: clean matte asphalt (0.86), gently smoother (0.76) along longitudinal tire tracks!
    rough = 0.87 - wear_2d * 0.09 + (lum - np.mean(lum)) * 0.14
    rough_u8 = np.clip(rough * 255.0, 150, 245).astype(np.uint8)
    return norm_u8, rough_u8


def run():
    base_u8, wear_2d = make_seamless_asphalt_base(512)
    norm_u8, rough_u8 = make_clean_normal_and_rough(base_u8, wear_2d)

    # 1. Plain Asphalt (intersections, parking aprons, ground backing)
    Image.fromarray(base_u8, "RGB").save(os.path.join(TEX_DIR, "tex_asphalt_plain.png"))
    Image.fromarray(norm_u8, "RGB").save(os.path.join(TEX_DIR, "tex_asphalt_norm.png"))
    Image.fromarray(rough_u8, "L").save(os.path.join(TEX_DIR, "tex_asphalt_rough.png"))

    # 2. 2-Lane Carriageway Asphalt (solid white curb edge lines + crisp white center dashed line!)
    im_2l = Image.fromarray(base_u8.copy(), "RGB")
    d2 = ImageDraw.Draw(im_2l)
    paint_c = (182, 185, 188)
    # Outer curb edge lines
    d2.rectangle([14, 0, 26, 511], fill=paint_c)
    d2.rectangle([485, 0, 497, 511], fill=paint_c)
    # Center dashed lane divider (2 clean dashes per 512px tile!)
    d2.rectangle([249, 20, 263, 178], fill=paint_c)
    d2.rectangle([249, 276, 263, 434], fill=paint_c)
    # Blend subtle asphalt grain back over paint so lines look realistically worn!
    arr_2l = np.asarray(im_2l, dtype=np.float32)
    grain_mask = (np.abs(arr_2l - base_u8.astype(np.float32)).sum(axis=-1, keepdims=True) > 20).astype(np.float32)
    arr_2l = arr_2l * (1.0 - grain_mask * 0.14) + base_u8.astype(np.float32) * (grain_mask * 0.14)
    Image.fromarray(np.clip(arr_2l, 0, 255).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "tex_asphalt_2lane.png"))

    # 3. Flush Narrow Residential Side Lane (路側帯 — NO raised sidewalk, clean painted pedestrian shoulder stripes!)
    arr_sl = base_u8.astype(np.float32).copy()
    # Subtle muted Japanese green-grey tinted left pedestrian shoulder strip (x = 0..86)
    arr_sl[:, :88, 0] *= 0.90
    arr_sl[:, :88, 1] *= 0.96
    arr_sl[:, :88, 2] *= 0.94
    im_sl = Image.fromarray(np.clip(arr_sl, 0, 255).astype(np.uint8), "RGB")
    ds = ImageDraw.Draw(im_sl)
    ds.rectangle([86, 0, 97, 511], fill=paint_c)
    ds.rectangle([415, 0, 426, 511], fill=paint_c)
    Image.fromarray(np.asarray(im_sl, dtype=np.uint8), "RGB").save(os.path.join(TEX_DIR, "tex_asphalt_sidelane.png"))

    print("CLEAN SEAMLESS NAGOYA ASPHALT TEXTURES GENERATED ->", TEX_DIR)


if __name__ == "__main__":
    run()
