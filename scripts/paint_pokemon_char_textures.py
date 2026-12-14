#!/usr/bin/env python3
"""
Hand-painted Nintendo 3DS Pokemon-style character textures:
  - face_kid_512.png    (warm anime skin, big expressive Pokemon 3DS brown eyes, eyebrows, blush, cheerful smile)
  - face_adult_512.png  (calm friendly Pokemon 3DS adult eyes, defined brows, warm smile)
  - cloth_kid_512.png   (cobalt & white trainer stripe tee + trainer cap red/white emblem)
  - cloth_adult_512.png (woven olive-teal casual jacket fabric + leather satchel grain)
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "assets", "characters_bus_wait")
os.makedirs(OUT_DIR, exist_ok=True)

rng = np.random.default_rng(20261214)


def make_face(out_path, is_kid=True):
    """Create a 512x512 front-projected Pokemon 3DS anime face texture.
    Front projection maps head X in [-hrx, +hrx] -> u in [0, 1]
    and head Z in [-hrz, +hrz] -> v in [0, 1] (top of image = top of head).
    """
    sz = 512
    skin = (246, 214, 188) if is_kid else (238, 202, 174)
    img = Image.new("RGB", (sz, sz), skin)
    d = ImageDraw.Draw(img)

    # Subtle warm forehead-to-chin & side shading so face has classic 3DS painterly depth
    arr = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:sz, 0:sz]
    nx = (xx - sz * 0.5) / (sz * 0.5)
    ny = (yy - sz * 0.5) / (sz * 0.5)
    # Soft rosy cheek & slight chin/edge shadow
    edge_sh = np.clip(nx * nx * 0.65 + np.maximum(0, ny - 0.15) * 0.25, 0, 0.35)
    arr[:, :, 0] -= edge_sh * 22.0
    arr[:, :, 1] -= edge_sh * 30.0
    arr[:, :, 2] -= edge_sh * 28.0
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)

    # Soft anime cheek blush ovals
    blush = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    db = ImageDraw.Draw(blush)
    if is_kid:
        db.ellipse([132, 286, 198, 318], fill=(242, 134, 132, 95))
        db.ellipse([314, 286, 380, 318], fill=(242, 134, 132, 95))
    else:
        db.ellipse([138, 294, 194, 318], fill=(228, 146, 136, 48))
        db.ellipse([318, 294, 374, 318], fill=(228, 146, 136, 48))
    blush = blush.filter(ImageFilter.GaussianBlur(radius=10))
    img = Image.alpha_composite(img.convert("RGBA"), blush).convert("RGB")
    d = ImageDraw.Draw(img)

    # Expressive Pokemon Sun & Moon / X & Y style anime eyes!
    eye_y = 266 if is_kid else 264
    eye_dx = 68 if is_kid else 64
    ew = 30 if is_kid else 26
    eh = 34 if is_kid else 24

    iris_top = (68, 42, 24) if is_kid else (40, 56, 74)
    iris_bot = (176, 112, 52) if is_kid else (96, 128, 152)

    for sgn in (-1, 1):
        cx = 256 + sgn * eye_dx
        # White sclera
        d.ellipse([cx - ew, eye_y - eh, cx + ew, eye_y + eh], fill=(248, 250, 252))
        # Upper thick dark-brown/charcoal lash arch
        d.arc([cx - ew - 3, eye_y - eh - 4, cx + ew + 3, eye_y + eh + 2], 195, 345, fill=(32, 24, 22), width=9 if is_kid else 8)
        d.arc([cx - ew - 2, eye_y - eh, cx + ew + 2, eye_y + eh + 2], 20, 160, fill=(92, 66, 56), width=3)

        # Colored iris oval with vertical gradient (classic Game Freak 3DS eyes!)
        ir_w = int(ew * 0.72)
        ir_h = int(eh * 0.84)
        for yy_i in range(eye_y - ir_h, eye_y + ir_h + 1):
            t = (yy_i - (eye_y - ir_h)) / float(max(1, ir_h * 2))
            # Ellipse x-span at yy_i
            dy = (yy_i - eye_y) / float(ir_h)
            if abs(dy) >= 1.0:
                continue
            dx_span = int(ir_w * math.sqrt(max(0.0, 1.0 - dy * dy)))
            col = tuple(int(iris_top[c] * (1 - t) + iris_bot[c] * t) for c in range(3))
            d.line([cx - dx_span, yy_i, cx + dx_span, yy_i], fill=col)

        # Dark pupil center + glossy white specular highlights!
        pr_w, pr_h = int(ir_w * 0.48), int(ir_h * 0.46)
        d.ellipse([cx - pr_w, eye_y - pr_h - 2, cx + pr_w, eye_y + pr_h - 2], fill=(26, 20, 20))
        # Main top-left catchlight & tiny bottom-right sparkle
        d.ellipse([cx - ir_w + 5, eye_y - ir_h + 6, cx - ir_w + 18, eye_y - ir_h + 20], fill=(255, 255, 255))
        d.ellipse([cx + 4, eye_y + ir_h - 14, cx + 11, eye_y + ir_h - 7], fill=(250, 244, 226))
        # Iris crisp outline
        d.ellipse([cx - ir_w, eye_y - ir_h, cx + ir_w, eye_y + ir_h], outline=(34, 24, 22), width=3)

        # Eyebrows
        brow_y = eye_y - eh - (24 if is_kid else 22)
        brow_col = (72, 46, 28) if is_kid else (36, 40, 48)
        if is_kid:
            d.arc([cx - ew, brow_y - 8, cx + ew, brow_y + 18], 200, 340, fill=brow_col, width=6)
        else:
            d.line([cx - ew + 2, brow_y + (2 if sgn < 0 else 0), cx + ew - 2, brow_y + (0 if sgn < 0 else 2)], fill=brow_col, width=7)

    # Subtle stylized anime nose shadow dot/tick
    ny_nose = 312 if is_kid else 318
    d.polygon([(256, ny_nose - 5), (261, ny_nose + 4), (252, ny_nose + 5)], fill=(208, 162, 136))

    # Cheerful Pokemon 3DS mouth
    my = 348 if is_kid else 356
    if is_kid:
        # Bright happy grin (open tiny cheerful smile!)
        d.chord([228, my - 10, 284, my + 24], 0, 180, fill=(214, 108, 104), outline=(108, 56, 48), width=4)
        d.line([230, my + 7, 282, my + 7], fill=(252, 248, 244), width=5)
    else:
        # Warm relaxed gentle adult smile
        d.arc([228, my - 16, 284, my + 12], 15, 165, fill=(116, 72, 62), width=5)

    img.save(out_path, optimize=True)
    print(f"Saved {os.path.basename(out_path)} ({os.path.getsize(out_path)/1024:.1f} KB)")


def make_striped_tee(out_path):
    """Cobalt-blue & warm-white Pokemon trainer striped shirt fabric."""
    sz = 512
    img = Image.new("RGB", (sz, sz), (236, 240, 244))
    d = ImageDraw.Draw(img)
    stripe_h = 32
    for y in range(0, sz, stripe_h * 2):
        d.rectangle([0, y, sz, y + stripe_h], fill=(42, 106, 182))
        d.line([0, y + stripe_h - 2, sz, y + stripe_h - 2], fill=(28, 76, 138), width=2)
    # Soft cotton weave noise
    arr = np.asarray(img, dtype=np.float32)
    n = (rng.random((sz, sz), dtype=np.float32) - 0.5) * 10.0
    arr = np.clip(arr + n[:, :, None], 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(out_path, optimize=True)
    print(f"Saved {os.path.basename(out_path)}")


def make_jacket_fabric(out_path):
    """Weathered olive-teal Japanese casual field jacket texture with subtle seam shading."""
    sz = 512
    arr = np.zeros((sz, sz, 3), dtype=np.float32)
    arr[:, :, 0] = 62
    arr[:, :, 1] = 104
    arr[:, :, 2] = 94
    n = (rng.random((sz, sz), dtype=np.float32) - 0.5) * 14.0
    arr = np.clip(arr + n[:, :, None], 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    d = ImageDraw.Draw(img)
    # Subtle woven twill diagonal hints
    for i in range(-sz, sz * 2, 16):
        d.line([i, 0, i + sz, sz], fill=(54, 92, 84), width=1)
    img.save(out_path, optimize=True)
    print(f"Saved {os.path.basename(out_path)}")


make_face(os.path.join(OUT_DIR, "face_kid_512.png"), is_kid=True)
make_face(os.path.join(OUT_DIR, "face_adult_512.png"), is_kid=False)
make_striped_tee(os.path.join(OUT_DIR, "cloth_kid_tee_512.png"))
make_jacket_fabric(os.path.join(OUT_DIR, "cloth_adult_jacket_512.png"))
