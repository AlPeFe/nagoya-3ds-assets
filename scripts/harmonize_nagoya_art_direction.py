#!/usr/bin/env python3
"""
Nagoya Art-Direction Harmonization Pass (Tokyo Bus Guide / Shenmue x Nintendo 3DS)
===================================================================================
Unifies the surface language of all environment PBR textures with our stylized-realistic
512x512 Nagoya City Bus (NS-355) and 3 approved PSX/3DS NPCs:

  1. Backs up raw photogrammetry maps into textures/_raw_backup/ (idempotent & non-destructive!)
  2. Applies edge-preserving bilateral / painterly denoising (preserves crisp mortar joints,
     wood planks, tile seams & asphalt grain while removing muddy high-frequency grunge noise!)
  3. Grades architectural albedos into authentic, cohesive Nagoya / Tokyo Bus Guide daylight
     values (clean sandstone-ivory plaster, pearl-grey concrete blocks, weathered cedar, crisp
     slate kawara & balanced charcoal asphalt) so Vertex-Color AO & shadows read cleanly and
     figure-ground contrast with the Bus & 3 NPCs feels like one unified authored game!
  4. Softens overly noisy photogrammetry Normal maps so surfaces read with clean Dreamcast/3DS
     architectural planes instead of gritty photo-bump.
"""

import os
import shutil
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
TEX_DIR = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures")
BACKUP_DIR = os.path.join(TEX_DIR, "_raw_backup")
os.makedirs(BACKUP_DIR, exist_ok=True)


def get_source(fname):
    """Always read from _raw_backup so repeated runs never double-filter."""
    live = os.path.join(TEX_DIR, fname)
    bak = os.path.join(BACKUP_DIR, fname)
    if not os.path.exists(bak):
        if not os.path.exists(live):
            return None
        shutil.copy2(live, bak)
    return bak


def bilateral_stylize(arr_u8, radius=2, sigma_color=22.0, blend=0.72):
    """
    Fast pure-numpy edge-preserving bilateral filter:
    Smooths blotchy photogrammetry grunge while keeping crisp architectural seams,
    tile joints, mortar lines & plank edges razor-sharp!
    """
    img = arr_u8.astype(np.float32)
    h, w, _ = img.shape
    pad = np.pad(img, ((radius, radius), (radius, radius), (0, 0)), mode="wrap")
    acc = np.zeros_like(img)
    wsum = np.zeros((h, w, 1), dtype=np.float32)
    inv_2sc2 = 1.0 / (2.0 * sigma_color * sigma_color)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            sp_w = np.exp(-(dx * dx + dy * dy) / (2.0 * max(1.0, radius) ** 2))
            patch = pad[radius + dy:radius + dy + h, radius + dx:radius + dx + w]
            diff = patch - img
            dist2 = np.sum(diff * diff, axis=2, keepdims=True) / 3.0
            wt = sp_w * np.exp(-dist2 * inv_2sc2)
            acc += patch * wt
            wsum += wt
    filt = acc / np.maximum(wsum, 1e-5)
    out = img * (1.0 - blend) + filt * blend
    return np.clip(out, 0, 255).astype(np.uint8)


def grade_albedo(fname, target_mean_rgb, contrast=0.88, sat=0.92,
                 bilat_r=2, bilat_sc=24.0, bilat_blend=0.78, lift_shadows=0.10):
    src = get_source(fname)
    if not src:
        return
    im = Image.open(src).convert("RGB")
    arr = bilateral_stylize(np.asarray(im), radius=bilat_r, sigma_color=bilat_sc, blend=bilat_blend)

    # Compress harsh blotchy dark/bright micro-contrast toward cohesive Dreamcast/3DS range
    f = arr.astype(np.float32) / 255.0
    # Gentle shadow lift so grunge blotches never crush to black
    f = lift_shadows + f * (1.0 - lift_shadows)
    mean = np.mean(f, axis=(0, 1), keepdims=True)
    f = mean + (f - mean) * contrast

    # Shift overall mean smoothly toward target Nagoya architectural color script
    cur_mean = np.maximum(np.mean(f, axis=(0, 1)), 1e-4)
    tgt = np.array(target_mean_rgb, dtype=np.float32)
    scale = np.clip(tgt / cur_mean, 0.55, 1.85)
    f = np.clip(f * scale, 0.0, 1.0)

    out_im = Image.fromarray((f * 255.0).astype(np.uint8))
    if sat != 1.0:
        out_im = ImageEnhance.Color(out_im).enhance(sat)
    out_im.save(os.path.join(TEX_DIR, fname))
    print(f"Harmonized albedo: {fname} -> mean RGB {np.mean(np.asarray(out_im), axis=(0,1)).round(1)}")


def soften_normal(fname, strength=0.45, blur_r=0.7):
    """Reduce noisy high-frequency photo-bump in tangent-space normal maps toward neutral (128,128,255)."""
    src = get_source(fname)
    if not src:
        return
    im = Image.open(src).convert("RGB")
    if blur_r > 0:
        im = im.filter(ImageFilter.GaussianBlur(radius=blur_r))
    arr = np.asarray(im, dtype=np.float32)
    flat = np.array([128.0, 128.0, 255.0], dtype=np.float32)
    out = flat + (arr - flat) * strength
    out[:, :, 2] = np.clip(out[:, :, 2], 180.0, 255.0)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, fname))
    print(f"Softened normal:   {fname} (strength={strength})")


# 1. Harmonize ALL architectural & ground albedos into unified Tokyo Bus Guide / Shenmue color script!
# Plaster / Mansion walls: clean, bright warm Nagoya stucco-concrete (eliminates muddy dark blotches!)
grade_albedo("tex_plaster_diff.png",       (0.76, 0.74, 0.70), contrast=0.58, sat=0.82, bilat_r=3, bilat_sc=30.0, bilat_blend=0.88, lift_shadows=0.22)
# Dado / Ceramic facade tiles: clean muted slate-taupe Nagoya commercial ceramic
grade_albedo("tex_tile_facade_diff.png",   (0.42, 0.43, 0.45), contrast=0.74, sat=0.85, bilat_r=2, bilat_sc=22.0, bilat_blend=0.76, lift_shadows=0.14)
# Sidewalk stone tiles: clean light-warm Tokyo/Nagoya interlocking concrete pavers
grade_albedo("tex_sidewalk_diff.png",      (0.62, 0.60, 0.57), contrast=0.68, sat=0.84, bilat_r=2, bilat_sc=24.0, bilat_blend=0.80, lift_shadows=0.18)
# Kawara roof tiles: crisp cool charcoal-blue-grey Japanese ceramic tiles (not pitch black!)
grade_albedo("tex_kawara_diff.png",        (0.24, 0.27, 0.31), contrast=0.82, sat=0.95, bilat_r=2, bilat_sc=20.0, bilat_blend=0.72, lift_shadows=0.10)
# Aged dark cedar wood (Machiya, Ikkodate, Temple): warm readable cedar grain (zero crushed black!)
grade_albedo("tex_wood_dark_diff.png",     (0.32, 0.25, 0.19), contrast=0.82, sat=0.92, bilat_r=2, bilat_sc=22.0, bilat_blend=0.72, lift_shadows=0.12)
# Tree bark: crisp stylized-realistic zelkova grey-brown bark
grade_albedo("tex_bark_diff.png",          (0.34, 0.31, 0.28), contrast=0.80, sat=0.86, bilat_r=2, bilat_sc=22.0, bilat_blend=0.74, lift_shadows=0.12)
# Asphalt surfaces: slightly cleaner, realistic sunlit Japanese grey-charcoal road (matches Tokyo Bus Guide!)
grade_albedo("tex_asphalt_2lane.png",      (0.31, 0.32, 0.34), contrast=0.88, sat=0.85, bilat_r=1, bilat_sc=16.0, bilat_blend=0.55, lift_shadows=0.10)
grade_albedo("tex_asphalt_sidelane.png",   (0.32, 0.33, 0.35), contrast=0.88, sat=0.88, bilat_r=1, bilat_sc=16.0, bilat_blend=0.55, lift_shadows=0.10)
grade_albedo("tex_asphalt_plain.png",      (0.29, 0.30, 0.32), contrast=0.78, sat=0.85, bilat_r=2, bilat_sc=18.0, bilat_blend=0.68, lift_shadows=0.12)

# 2. Soften noisy photogrammetry Normal maps so walls & sidewalks match the Bus & NPCs' clean surface craft!
soften_normal("tex_plaster_norm.png",      strength=0.32, blur_r=0.9)
soften_normal("tex_sidewalk_norm.png",     strength=0.44, blur_r=0.6)
soften_normal("tex_tile_facade_norm.png",  strength=0.48, blur_r=0.5)
soften_normal("tex_kawara_norm.png",       strength=0.58, blur_r=0.4)
soften_normal("tex_wood_dark_norm.png",    strength=0.45, blur_r=0.6)
soften_normal("tex_asphalt_norm.png",      strength=0.42, blur_r=0.7)
soften_normal("tex_bark_norm.png",         strength=0.52, blur_r=0.5)

print("ART-DIRECTION HARMONIZATION COMPLETE!")
