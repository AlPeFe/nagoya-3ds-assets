#!/usr/bin/env python3
"""
Hand-painted crisp textures for NPC_BUS_DRIVER_BASE_01 (Tokyo Bus Annai x Pokemon 3DS)
Matching the exact reference sheet palette:
  Navy:       #1E293B  (30, 41, 59)
  Jade Green: #15803D  (21, 128, 61)
  Sky Blue:   #93C5FD  (147, 197, 253)
  Gold:       #EAB308  (234, 179, 8)
  White:      #FFFFFF
  Leather:    #7C4D32

Outputs in assets/npc_bus_driver/:
  - tex_driver_face_512.png       (large expressive Pokemon 3DS anime eyes + warm smile)
  - tex_driver_cap_badge_256.png  (gold laurel wreath + stylized bus emblem on navy)
  - tex_driver_armband_256.png    (jade green band + gold piping + ginkgo leaf + TOKYO BUS)
  - tex_driver_id_card_256.png    (white transit ID badge with portrait & bars)
  - tex_driver_clipboard_256.png  (bus timetable sheet)
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "assets", "npc_bus_driver")
os.makedirs(OUT_DIR, exist_ok=True)


def make_driver_face(path):
    """Authentic Pokemon 3DS / Tokyo Bus Annai expressive anime face (512x512).
    Matched directly to the upper-right head detail inset in the reference sheet!"""
    sz = 512
    skin = (248, 212, 186)
    img = Image.new("RGB", (sz, sz), skin)

    # Subtle anime forehead & cheek shading
    arr = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:sz, 0:sz]
    nx = (xx - sz * 0.5) / (sz * 0.5)
    ny = (yy - sz * 0.5) / (sz * 0.5)
    sh = np.clip(nx * nx * 0.45 + np.maximum(0.0, ny - 0.35) * 0.25, 0.0, 0.25)
    arr[:, :, 0] -= sh * 18.0
    arr[:, :, 1] -= sh * 26.0
    arr[:, :, 2] -= sh * 24.0
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

    # Soft rosy anime cheek blush
    blush = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    db = ImageDraw.Draw(blush)
    db.ellipse([108, 300, 182, 332], fill=(242, 138, 132, 72))
    db.ellipse([330, 300, 404, 332], fill=(242, 138, 132, 72))
    blush = blush.filter(ImageFilter.GaussianBlur(radius=12))
    img = Image.alpha_composite(img.convert("RGBA"), blush).convert("RGB")
    d = ImageDraw.Draw(img)

    # Large, clean vertical-oval Pokemon 3DS anime eyes (matching reference sheet!)
    eye_y = 264
    eye_dx = 76
    ew = 35
    eh = 46

    for sgn in (-1, 1):
        cx = 256 + sgn * eye_dx
        # Crisp white sclera
        d.ellipse([cx - ew, eye_y - eh, cx + ew, eye_y + eh], fill=(252, 253, 255))

        # Warm dark-brown to rich-amber gradient iris (matches reference!)
        ir_w, ir_h = 26, 38
        ix = cx - sgn * 3  # slight lively focus toward center
        for yy_i in range(eye_y - ir_h, eye_y + ir_h + 1):
            t = (yy_i - (eye_y - ir_h)) / float(ir_h * 2)
            dy = (yy_i - eye_y) / float(ir_h)
            if abs(dy) >= 1.0:
                continue
            dx_s = int(ir_w * math.sqrt(max(0.0, 1.0 - dy * dy)))
            # Deep espresso top -> rich warm chestnut lower crescent
            r = int(42 + 120 * (t ** 1.6))
            g = int(28 + 78 * (t ** 1.6))
            b = int(24 + 42 * (t ** 1.6))
            d.line([ix - dx_s, yy_i, ix + dx_s, yy_i], fill=(r, g, b))

        # Deep pupil center
        d.ellipse([ix - 13, eye_y - 16, ix + 13, eye_y + 16], fill=(22, 18, 20))
        # Iconic bold glossy white catchlight upper-left + tiny soft lower highlight
        d.ellipse([ix - 20, eye_y - 28, ix - 3, eye_y - 8], fill=(255, 255, 255))
        d.ellipse([ix + 5, eye_y + 14, ix + 14, eye_y + 23], fill=(250, 236, 212))
        # Crisp iris border
        d.ellipse([ix - ir_w, eye_y - ir_h, ix + ir_w, eye_y + ir_h], outline=(28, 22, 24), width=3)

        # Bold crisp Pokemon-style upper eyelash arch & delicate lower lash
        d.arc([cx - ew - 4, eye_y - eh - 5, cx + ew + 4, eye_y + eh + 2], 195, 345, fill=(24, 20, 22), width=11)
        d.arc([cx - ew - 2, eye_y - eh - 1, cx + ew + 2, eye_y + eh + 3], 25, 155, fill=(68, 48, 42), width=4)
        # Subtle eyelid crease line above lash
        d.arc([cx - ew + 4, eye_y - eh - 18, cx + ew - 4, eye_y - eh + 12], 205, 335, fill=(176, 128, 106), width=3)

        # Expressive dark-brown arched eyebrows (friendly, confident!)
        by = eye_y - eh - 30
        d.arc([cx - ew - 2, by - 10, cx + ew + 2, by + 24], 200, 340, fill=(58, 38, 28), width=8)

    # Crisp anime nose shadow tick
    d.polygon([(256, 326), (262, 338), (252, 339)], fill=(198, 150, 126))

    # Cheerful bright Pokemon 3DS open smile (matching 3/4 view & bus diorama!)
    my = 374
    d.chord([222, my - 12, 290, my + 26], 0, 180, fill=(216, 106, 102), outline=(88, 46, 40), width=4)
    # Soft pink tongue curve inside smile
    d.ellipse([236, my + 6, 276, my + 24], fill=(238, 146, 142))
    d.line([224, my + 5, 288, my + 5], fill=(252, 250, 248), width=5)
    d.arc([222, my - 12, 290, my + 26], 0, 180, fill=(88, 46, 40), width=4)

    img.save(path, optimize=True)
    print(f"Saved {os.path.basename(path)}")


def make_cap_badge(path):
    """Gold laurel wreath + stylized bus emblem on Navy #1E293B (matches close-up!)."""
    sz = 256
    navy = (30, 41, 59)
    gold = (234, 179, 8)
    gold_hi = (252, 218, 86)
    gold_sh = (164, 118, 12)
    img = Image.new("RGB", (sz, sz), navy)
    d = ImageDraw.Draw(img)

    # Outer gold laurel wreath ring
    d.ellipse([18, 18, 238, 238], fill=(24, 34, 50), outline=gold, width=10)
    for k in range(14):
        ang = math.radians(-145 + k * 22.3)
        for side in (-1, 1):
            a = math.radians(90 + side * (22 + k * 9.5))
            lx = 128 + math.cos(a) * 96
            ly = 128 + math.sin(a) * 96
            d.ellipse([lx - 11, ly - 11, lx + 11, ly + 11], fill=gold, outline=gold_sh, width=2)
    # Center circular navy medallion
    d.ellipse([54, 54, 202, 202], fill=navy, outline=gold_hi, width=6)
    # Stylized front-view Japanese Bus icon in Gold!
    d.rounded_rectangle([84, 78, 172, 168], radius=14, fill=gold, outline=gold_sh, width=4)
    d.rounded_rectangle([94, 92, 162, 130], radius=6, fill=navy)  # windshield
    d.line([128, 92, 128, 130], fill=gold, width=4)               # center mullion
    d.ellipse([96, 142, 112, 158], fill=gold_hi)                  # headlights
    d.ellipse([144, 142, 160, 158], fill=gold_hi)
    d.rectangle([118, 144, 138, 154], fill=navy)                  # grille
    d.rectangle([92, 168, 112, 180], fill=gold_sh)                # wheels
    d.rectangle([144, 168, 164, 180], fill=gold_sh)
    img.save(path, optimize=True)
    print(f"Saved {os.path.basename(path)}")


def make_armband(path):
    """Jade Green #15803D armband with Gold borders, Tokyo Ginkgo leaf & 'TOKYO BUS バス案内' bars."""
    w, h = 512, 256
    jade = (21, 128, 61)
    jade_dk = (14, 92, 44)
    gold = (234, 179, 8)
    cream = (244, 246, 236)
    img = Image.new("RGB", (w, h), jade)
    d = ImageDraw.Draw(img)

    # Top & bottom crisp gold piping stripes
    d.rectangle([0, 0, w, 16], fill=jade_dk)
    d.rectangle([0, 16, w, 30], fill=gold)
    d.rectangle([0, h - 30, w, h - 16], fill=gold)
    d.rectangle([0, h - 16, w, h], fill=jade_dk)

    # Stylized Tokyo Ginkgo leaf emblem on center (repeats cleanly around sleeve)
    for cx in (128, 384):
        # Ginkgo fan crest in gold
        d.pieslice([cx - 32, 38, cx + 32, 102], 205, 335, fill=gold)
        d.polygon([(cx, 96), (cx - 10, 74), (cx + 10, 74)], fill=jade)
        d.rectangle([cx - 3, 96, cx + 3, 110], fill=gold)
        # Clean stylized text bands representing "TOKYO BUS" and "バス案内"
        for i in range(7):
            bx = cx - 72 + i * 22
            d.rectangle([bx, 120, bx + 14, 142], fill=cream)
        for i in range(4):
            bx = cx - 64 + i * 34
            d.rounded_rectangle([bx, 158, bx + 26, 198], radius=3, outline=cream, width=5)
            d.line([bx + 5, 178, bx + 21, 178], fill=cream, width=4)
    img.save(path, optimize=True)
    print(f"Saved {os.path.basename(path)}")


def make_id_card(path):
    """Crisp white Japanese transit staff ID badge clipped to left breast."""
    w, h = 256, 192
    img = Image.new("RGB", (w, h), (242, 245, 248))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], outline=(52, 66, 84), width=8)
    d.rectangle([8, 8, w - 9, 42], fill=(30, 41, 59))
    d.rectangle([8, 42, w - 9, 52], fill=(21, 128, 61))
    # Portrait square on left
    d.rectangle([20, 68, 96, 164], fill=(147, 197, 253), outline=(52, 66, 84), width=3)
    d.ellipse([38, 82, 78, 122], fill=(246, 212, 186))
    d.arc([36, 76, 80, 114], 180, 360, fill=(52, 36, 26), width=12)
    d.pieslice([26, 122, 90, 178], 180, 360, fill=(30, 41, 59))
    # Name & ID barcode lines on right
    d.rectangle([114, 78, 228, 94], fill=(42, 54, 72))
    d.rectangle([114, 108, 206, 120], fill=(104, 118, 134))
    for bx in range(114, 224, 10):
        d.rectangle([bx, 136, bx + 5, 162], fill=(42, 54, 72))
    img.save(path, optimize=True)
    print(f"Saved {os.path.basename(path)}")


def make_clipboard_sheet(path):
    """Crisp white bus schedule sheet on the jade-green clipboard."""
    w, h = 256, 320
    img = Image.new("RGB", (w, h), (246, 247, 244))
    d = ImageDraw.Draw(img)
    d.rectangle([16, 20, w - 16, 46], fill=(30, 41, 59))
    d.rectangle([16, 48, w - 16, 56], fill=(21, 128, 61))
    for y in range(74, h - 24, 24):
        d.line([20, y, w - 20, y], fill=(172, 184, 196), width=2)
        d.rectangle([26, y - 14, 86, y - 6], fill=(78, 94, 112))
        d.rectangle([104, y - 14, 174, y - 6], fill=(116, 130, 146))
        d.rectangle([190, y - 14, 224, y - 6], fill=(21, 128, 61) if (y // 24) % 3 == 0 else (116, 130, 146))
    img.save(path, optimize=True)
    print(f"Saved {os.path.basename(path)}")


make_driver_face(os.path.join(OUT_DIR, "tex_driver_face_512.png"))
make_cap_badge(os.path.join(OUT_DIR, "tex_driver_cap_badge_256.png"))
make_armband(os.path.join(OUT_DIR, "tex_driver_armband_256.png"))
make_id_card(os.path.join(OUT_DIR, "tex_driver_id_card_256.png"))
make_clipboard_sheet(os.path.join(OUT_DIR, "tex_driver_clipboard_256.png"))
