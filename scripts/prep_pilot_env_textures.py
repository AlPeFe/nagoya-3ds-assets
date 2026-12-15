#!/usr/bin/env python3
"""
Prepare Authentic Photogrammetry-Derived + Hand-Painted 512x512 Game Textures
for the Sakae-machi Hero Block Pilot (Blender 5.3 + Godot 4 / 3DS Pipeline).

Sources (100% CC0 Public Domain / Original):
  - Poly Haven CC0 1K PBR sets (Diffuse + Normal GL + Roughness):
      asphalt_02, precast_stone_paving, grey_roof_tiles, concrete_tile_facade,
      grey_plaster_02, wood_planks, chinese_cedar_bark, denim_fabric
  - Poly Haven CC0 Sky HDRI: kloofendal_48d_partly_cloudy_puresky (1K EXR/HDR)
  - Generated Japanese Zelkova branch sheet -> RGBA alpha-cutout w/ color edge dilation
"""

import json
import math
import os
import urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT_DIR = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures")
CACHE_DIR = "/tmp/polyhaven_cc0_cache"
ZELKOVA_SRC = (
    "/home/polaper/.t3/userdata/providers/antigravity/"
    "ac0a3dfd6dddb20962cecff6ee5fe65e19d3923be20e52c5ab52ff877f7e4c32/"
    "antigravity-acp/brain/3b557c3b-c667-4c22-a181-d6acfb76b9f0/"
    "zelkova_foliage_sheet_1797338489321.jpg"
)
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)

HEADERS = {"User-Agent": "Nagoya3DSPilot/1.0"}


def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def download_file(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 1024:
        return dest
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
        f.write(r.read())
    return dest


def get_polyhaven_maps(asset_id, maps=("Diffuse", "nor_gl", "Rough"), res="1k"):
    info = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    paths = {}
    for m in maps:
        if m not in info or res not in info[m]:
            continue
        fmt_dict = info[m][res]
        ext = "jpg" if "jpg" in fmt_dict else ("png" if "png" in fmt_dict else next(iter(fmt_dict)))
        url = fmt_dict[ext]["url"]
        dest = os.path.join(CACHE_DIR, f"{asset_id}_{m}_{res}.{ext}")
        paths[m] = download_file(url, dest)
    return paths


def get_polyhaven_hdri(asset_id="kloofendal_48d_partly_cloudy_puresky", res="2k"):
    info = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    hdri_info = info["hdri"][res]
    ext = "hdr" if "hdr" in hdri_info else next(iter(hdri_info))
    dest = os.path.join(OUT_DIR, f"sky_{asset_id}_{res}.{ext}")
    download_file(hdri_info[ext]["url"], dest)
    return dest


def resize_save(src_path, dst_path, size=512, grade_fn=None):
    im = Image.open(src_path).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    if grade_fn:
        im = grade_fn(im)
    im.save(dst_path, "PNG", optimize=True)
    return im


def add_vertical_grime(im, bottom_dark=0.72, top_dark=0.90):
    """Subtle photographic rain/base-damp patina so walls never read uniformly sterile."""
    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    y = np.linspace(0.0, 1.0, h)[:, None]
    # Subtle vertical rain streaks
    rng = np.random.default_rng(42)
    streak = rng.normal(0.0, 1.0, size=(1, w)).astype(np.float32)
    # Smooth horizontally
    from PIL import Image as _I
    s_im = _I.fromarray(((streak - streak.min()) / (streak.max() - streak.min() + 1e-6) * 255).astype(np.uint8)).resize((w, 1), Image.Resampling.BILINEAR)
    s_arr = (np.asarray(s_im, dtype=np.float32) / 255.0 - 0.5) * 0.08
    # Darken near bottom (ground moisture splash) & very top (under eaves)
    bot_f = bottom_dark + (1.0 - bottom_dark) * np.clip((1.0 - y) / 0.24, 0.0, 1.0) ** 0.75
    top_f = top_dark + (1.0 - top_dark) * np.clip(y / 0.14, 0.0, 1.0) ** 0.85
    mult = (bot_f * top_f + s_arr * (1.0 - y * 0.5))[:, :, None]
    out = np.clip(arr * mult, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def prep_asphalt(paths):
    def grade_asphalt(im):
        im = ImageEnhance.Color(im).enhance(0.55)
        im = ImageEnhance.Brightness(im).enhance(0.78)
        im = ImageEnhance.Contrast(im).enhance(1.12)
        # Add subtle Japanese asphalt tire-track sheen variation & worn dashed white center line
        arr = np.asarray(im, dtype=np.float32)
        h, w, _ = arr.shape
        x = np.linspace(-1.0, 1.0, w)[None, :]
        # Slightly darker tire tracks in left & right lanes
        tracks = 1.0 - 0.09 * (np.exp(-((x + 0.45) / 0.16) ** 2) + np.exp(-((x - 0.45) / 0.16) ** 2))
        # Subtle gutter dust near road edges
        edge_dust = 1.0 + 0.12 * np.clip((np.abs(x) - 0.82) / 0.18, 0.0, 1.0)
        arr = np.clip(arr * tracks[:, :, None] * edge_dust[:, :, None], 0, 255)
        # Worn painted white dashed center line + crisp side fog lines
        im2 = Image.fromarray(arr.astype(np.uint8))
        dr = ImageDraw.Draw(im2, "RGBA")
        # Dashed center line (vertical along V -> road direction!)
        for y0, y1 in [(28, 210), (284, 466)]:
            dr.rectangle([w // 2 - 7, y0, w // 2 + 7, y1], fill=(224, 222, 214, 198))
        # Continuous white side shoulder lines near edges
        dr.rectangle([22, 0, 32, h], fill=(214, 212, 204, 185))
        dr.rectangle([w - 32, 0, w - 22, h], fill=(214, 212, 204, 185))
        # Subtle wear speckle over paint
        a2 = np.asarray(im2, dtype=np.float32)
        a_orig = arr
        rng = np.random.default_rng(7)
        wear = (rng.random((h, w, 1)) < 0.14).astype(np.float32)
        out = a2 * (1.0 - 0.35 * wear) + a_orig * (0.35 * wear)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

    resize_save(paths["Diffuse"], os.path.join(OUT_DIR, "tex_asphalt_diff.png"), 512, grade_asphalt)
    resize_save(paths["nor_gl"],  os.path.join(OUT_DIR, "tex_asphalt_norm.png"), 512)
    resize_save(paths["Rough"],   os.path.join(OUT_DIR, "tex_asphalt_rough.png"), 512)


def prep_sidewalk(paths):
    def grade_sw(im):
        im = ImageEnhance.Color(im).enhance(0.65)
        im = ImageEnhance.Brightness(im).enhance(1.06)
        im = ImageEnhance.Contrast(im).enhance(1.08)
        return im
    resize_save(paths["Diffuse"], os.path.join(OUT_DIR, "tex_sidewalk_diff.png"), 512, grade_sw)
    resize_save(paths["nor_gl"],  os.path.join(OUT_DIR, "tex_sidewalk_norm.png"), 512)
    resize_save(paths["Rough"],   os.path.join(OUT_DIR, "tex_sidewalk_rough.png"), 512)


def prep_kawara(paths):
    def grade_kw(im):
        # Classic dark charcoal-slate Nagoya/Malie kawara ceramic roof tiles (slightly deep cool slate!)
        im = ImageEnhance.Color(im).enhance(0.45)
        im = ImageEnhance.Brightness(im).enhance(0.68)
        im = ImageEnhance.Contrast(im).enhance(1.18)
        arr = np.asarray(im, dtype=np.float32)
        arr[:, :, 0] *= 0.88
        arr[:, :, 1] *= 0.96
        arr[:, :, 2] *= 1.05
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    resize_save(paths["Diffuse"], os.path.join(OUT_DIR, "tex_kawara_diff.png"), 512, grade_kw)
    resize_save(paths["nor_gl"],  os.path.join(OUT_DIR, "tex_kawara_norm.png"), 512)
    resize_save(paths["Rough"],   os.path.join(OUT_DIR, "tex_kawara_rough.png"), 512)


def prep_tile_facade(paths):
    def grade_tf(im):
        # Warm muted Japanese sandstone-taupe shophouse facade tiles w/ subtle base weathering
        im = ImageEnhance.Color(im).enhance(0.82)
        im = ImageEnhance.Brightness(im).enhance(1.05)
        arr = np.asarray(im, dtype=np.float32)
        arr[:, :, 0] *= 1.06
        arr[:, :, 1] *= 1.01
        arr[:, :, 2] *= 0.90
        return add_vertical_grime(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), bottom_dark=0.76, top_dark=0.88)
    resize_save(paths["Diffuse"], os.path.join(OUT_DIR, "tex_tile_facade_diff.png"), 512, grade_tf)
    resize_save(paths["nor_gl"],  os.path.join(OUT_DIR, "tex_tile_facade_norm.png"), 512)
    resize_save(paths["Rough"],   os.path.join(OUT_DIR, "tex_tile_facade_rough.png"), 512)


def prep_plaster(paths):
    def grade_pl(im):
        im = ImageEnhance.Color(im).enhance(0.50)
        im = ImageEnhance.Brightness(im).enhance(1.16)
        arr = np.asarray(im, dtype=np.float32)
        arr[:, :, 0] *= 1.03
        arr[:, :, 1] *= 1.01
        arr[:, :, 2] *= 0.95
        return add_vertical_grime(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), bottom_dark=0.74, top_dark=0.86)
    resize_save(paths["Diffuse"], os.path.join(OUT_DIR, "tex_plaster_diff.png"), 512, grade_pl)
    resize_save(paths["nor_gl"],  os.path.join(OUT_DIR, "tex_plaster_norm.png"), 512)
    resize_save(paths["Rough"],   os.path.join(OUT_DIR, "tex_plaster_rough.png"), 512)


def prep_wood_dark(paths):
    def grade_wd(im):
        # Deep rich aged Japanese cedar (yakisugi / machiya dark brown timber!)
        im = ImageEnhance.Color(im).enhance(0.75)
        im = ImageEnhance.Brightness(im).enhance(0.56)
        im = ImageEnhance.Contrast(im).enhance(1.16)
        arr = np.asarray(im, dtype=np.float32)
        arr[:, :, 0] *= 1.04
        arr[:, :, 1] *= 0.94
        arr[:, :, 2] *= 0.84
        return add_vertical_grime(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), bottom_dark=0.72, top_dark=0.92)
    resize_save(paths["Diffuse"], os.path.join(OUT_DIR, "tex_wood_dark_diff.png"), 512, grade_wd)
    resize_save(paths["nor_gl"],  os.path.join(OUT_DIR, "tex_wood_dark_norm.png"), 512)
    resize_save(paths["Rough"],   os.path.join(OUT_DIR, "tex_wood_dark_rough.png"), 512)


def prep_bark(paths):
    def grade_bk(im):
        im = ImageEnhance.Color(im).enhance(0.72)
        im = ImageEnhance.Brightness(im).enhance(0.84)
        return im
    resize_save(paths["Diffuse"], os.path.join(OUT_DIR, "tex_bark_diff.png"), 512, grade_bk)
    resize_save(paths["nor_gl"],  os.path.join(OUT_DIR, "tex_bark_norm.png"), 512)


def prep_fabrics_and_windows(denim_paths, plaster_paths):
    # 1. Indigo Noren Fabric (real woven denim_fabric CC0 dyed deep aizome indigo + traditional kamon crest!)
    base_f = Image.open(denim_paths["Diffuse"]).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)
    arr = np.asarray(base_f, dtype=np.float32)
    # Shift to authentic deep Japanese aizome indigo with subtle vertical cloth folds
    lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0
    x = np.linspace(0.0, 2.0 * math.pi * 2.0, 512)[None, :]
    fold = 0.88 + 0.12 * np.sin(x)
    indigo = np.stack([
        (26 + 52 * lum) * fold,
        (44 + 68 * lum) * fold,
        (78 + 94 * lum) * fold,
    ], axis=-1)
    noren = Image.fromarray(np.clip(indigo, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(noren, "RGBA")
    # Tasteful off-white dyed kamon circle crest + wave motif (slightly distressed fabric look)
    cx, cy = 256, 224
    dr.ellipse([cx - 88, cy - 88, cx + 88, cy + 88], outline=(232, 226, 212, 225), width=14)
    dr.arc([cx - 56, cy - 42, cx + 56, cy + 70], 200, 340, fill=(232, 226, 212, 225), width=12)
    dr.line([cx - 64, cy + 22, cx + 64, cy + 22], fill=(232, 226, 212, 220), width=10)
    # Split curtain vertical seam shadows
    for sx in (170, 342):
        dr.rectangle([sx - 3, 70, sx + 3, 512], fill=(12, 18, 30, 210))
    noren.save(os.path.join(OUT_DIR, "tex_noren_indigo.png"), "PNG", optimize=True)
    resize_save(denim_paths["nor_gl"], os.path.join(OUT_DIR, "tex_fabric_norm.png"), 512)

    # 2. Weathered Vintage Kissa Striped Canvas Awning (woven texture + muted burgundy/cream + rain stain)
    awning = np.zeros((512, 512, 3), dtype=np.float32)
    for px in range(512):
        stripe = (px // 42) % 2
        if stripe == 0:
            col = np.array([124.0, 44.0, 40.0])  # muted Japanese kissaten burgundy-rust
        else:
            col = np.array([218.0, 210.0, 194.0])  # warm aged canvas cream
        awning[:, px, :] = col
    weave = (lum[:, :, None] - 0.5) * 44.0
    awning = np.clip(awning + weave, 0, 255)
    awning_im = add_vertical_grime(Image.fromarray(awning.astype(np.uint8)), bottom_dark=0.68, top_dark=0.86)
    awning_im.save(os.path.join(OUT_DIR, "tex_awning_stripe.png"), "PNG", optimize=True)

    # 3. Warm Backlit Textured Washi Shoji Paper (fiber grain from plaster_paths + warm interior falloff!)
    pf = Image.open(plaster_paths["Diffuse"]).convert("L").resize((512, 512), Image.Resampling.LANCZOS)
    pl = np.asarray(pf, dtype=np.float32) / 255.0
    yy, xx = np.mgrid[0:512, 0:512]
    # Warm interior tungsten lamp pool centered slightly low
    dist = np.sqrt(((xx - 256.0) / 300.0) ** 2 + ((yy - 290.0) / 290.0) ** 2)
    glow = np.clip(1.08 - 0.42 * dist, 0.48, 1.06)
    washi = np.stack([
        (210 + 42 * (pl - 0.5)) * glow,
        (178 + 38 * (pl - 0.5)) * glow,
        (124 + 32 * (pl - 0.5)) * glow,
    ], axis=-1)
    Image.fromarray(np.clip(washi, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, "tex_shoji_washi.png"), "PNG", optimize=True)

    # 4. Atmospheric Vintage Kissaten Interior Window Depth Backdrop (for behind 3D recessed window glass!)
    kissa = np.zeros((512, 512, 3), dtype=np.float32)
    # Dark mahogany interior upper wall -> warm backlit counter shelf -> shaded floor
    for py in range(512):
        t = py / 511.0
        if t < 0.42:
            c = np.array([62, 46, 36]) * (0.7 + 0.5 * (t / 0.42))
        elif t < 0.72:
            c = np.array([152, 108, 66]) * (1.0 - 0.2 * abs(t - 0.56) / 0.16)
        else:
            c = np.array([48, 34, 26])
        kissa[py, :, :] = c
    # 2 warm blurred amber pendant lamps hanging inside the cafe + silhouette of coffee counter & bottles!
    k_im = Image.fromarray(np.clip(kissa, 0, 255).astype(np.uint8))
    kdr = ImageDraw.Draw(k_im, "RGBA")
    for lx in (156, 356):
        kdr.line([lx, 0, lx, 148], fill=(28, 20, 16, 240), width=5)
        kdr.ellipse([lx - 72, 118, lx + 72, 242], fill=(255, 204, 128, 110))
        kdr.ellipse([lx - 34, 146, lx + 34, 202], fill=(255, 232, 178, 220))
        kdr.chord([lx - 38, 134, lx + 38, 184], 180, 360, fill=(44, 30, 22, 245))
    # Subtle wooden shelf silhouettes & coffee siphon / bottles inside
    kdr.rectangle([28, 315, 484, 336], fill=(38, 26, 18, 235))
    for bx, bh in [(82, 58), (118, 46), (220, 52), (264, 62), (392, 48), (428, 56)]:
        kdr.rectangle([bx, 315 - bh, bx + 20, 315], fill=(46, 30, 20, 220))
    k_im = k_im.filter(ImageFilter.GaussianBlur(radius=3.5))
    k_im.save(os.path.join(OUT_DIR, "tex_kissa_interior.png"), "PNG", optimize=True)


def prep_zelkova_alpha_cutout():
    """Extract clean RGBA alpha-cutout leaf cards from black-background Zelkova sheet w/ RGB dilation (zero dark fringes!)."""
    src = Image.open(ZELKOVA_SRC).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
    arr = np.asarray(src, dtype=np.float32)
    # Max channel luminance separates twigs & leaves cleanly from pure #000000 background
    mx = arr.max(axis=2)
    # Crisp smoothstep alpha mask (threshold tuned so fine dark brown twigs stay 100% solid!)
    alpha = np.clip((mx - 14.0) / 26.0, 0.0, 1.0)
    # Slightly tighten tiny background JPEG dust specks
    alpha_u8 = (alpha * 255.0).astype(np.uint8)
    alpha_im = Image.fromarray(alpha_u8).filter(ImageFilter.MedianFilter(size=3))
    alpha_f = np.asarray(alpha_im, dtype=np.float32) / 255.0

    # Color edge dilation: replace near-black background RGB with dilated neighbor leaf RGB
    # so bilinear/mipmapping in Godot 4 NEVER bleeds black halos around leaves!
    fg_mask = alpha_f > 0.35
    dilated = arr.copy()
    for _ in range(6):
        blur = np.asarray(Image.fromarray(dilated.astype(np.uint8)).filter(ImageFilter.MaxFilter(size=5)), dtype=np.float32)
        dilated = np.where(fg_mask[:, :, None], arr, blur)

    # Subtle natural daylight polish on leaves (muted Japanese urban zelkova olive-green, NOT neon!)
    rgb_im = Image.fromarray(np.clip(dilated, 0, 255).astype(np.uint8))
    rgb_im = ImageEnhance.Brightness(rgb_im).enhance(1.12)
    rgb_im = ImageEnhance.Color(rgb_im).enhance(0.92)
    rgba = np.dstack([np.asarray(rgb_im, dtype=np.uint8), np.asarray(alpha_im, dtype=np.uint8)])
    out_path = os.path.join(OUT_DIR, "tex_zelkova_alpha.png")
    Image.fromarray(rgba, mode="RGBA").save(out_path, "PNG", optimize=True)
    print(f"Saved alpha-cutout Zelkova foliage: {out_path} (coverage={(alpha_f > 0.5).mean()*100:.1f}%)")


def main():
    print("Downloading Poly Haven CC0 1K PBR sets...")
    asphalt = get_polyhaven_maps("asphalt_02")
    sidewalk = get_polyhaven_maps("precast_stone_paving")
    kawara = get_polyhaven_maps("grey_roof_tiles")
    tile_fac = get_polyhaven_maps("concrete_tile_facade")
    plaster = get_polyhaven_maps("grey_plaster_02")
    wood = get_polyhaven_maps("wood_planks")
    bark = get_polyhaven_maps("chinese_cedar_bark")
    denim = get_polyhaven_maps("denim_fabric")
    hdri_path = get_polyhaven_hdri("kloofendal_48d_partly_cloudy_puresky", res="2k")
    print("Sky HDRI:", hdri_path)

    prep_asphalt(asphalt)
    prep_sidewalk(sidewalk)
    prep_kawara(kawara)
    prep_tile_facade(tile_fac)
    prep_plaster(plaster)
    prep_wood_dark(wood)
    prep_bark(bark)
    prep_fabrics_and_windows(denim, plaster)
    prep_zelkova_alpha_cutout()
    print("ALL PILOT ENVIRONMENT TEXTURES READY ->", OUT_DIR)


if __name__ == "__main__":
    main()
