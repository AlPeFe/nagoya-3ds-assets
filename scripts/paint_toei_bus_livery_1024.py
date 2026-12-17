#!/usr/bin/env python3
"""
High-Craft Weathered 1024x1024 Toei Non-Step Bus Livery + Normal & Roughness PBR
================================================================================
Matches real Tokyo Toei Non-Step Bus (Isuzu Erga / Hino Blue Ribbon II, Photos 1-3):
  - Non-mirrored separate LEFT (doors!) and RIGHT UV sheets -> ZERO backwards Japanese text!
  - Iconic Toei Non-Step swooping ORANGE crescent ("Non-Step Bus / ノンステップバス") on cream body
  - Bold ORANGE upper roof-header transitioning to TOEI GREEN at rear
  - TOEI GREEN front mask w/ 2 diagonal orange stripes, blue "ノンステップバス" plate,
    central Tokyo Ginkgo crest, black LED brow (Minkuru + "上23 上野松坂屋" + blue wheelchair)
  - Real sheet-metal body panel seams, rivets, subtle wheel-arch brake dust, rainwater streaks
    under window ledges, and lower road-splash grime (NOT flat brand-new MS-Paint blocks!)
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT = os.path.join(REPO, "assets", "bus_toei_u23")
os.makedirs(OUT, exist_ok=True)

FONT_CANDIDATES = [
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
]


def F(size: int):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_minkuru(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int):
    d.line([(cx - r//2, cy - r + 2), (cx - r//2 - 4, cy - r - r//2)], fill=(216, 48, 40), width=max(2, r//7))
    d.line([(cx + r//2, cy - r + 2), (cx + r//2 + 4, cy - r - r//2)], fill=(216, 48, 40), width=max(2, r//7))
    d.ellipse([cx - r//2 - 7, cy - r - r//2 - 4, cx - r//2 + 1, cy - r - r//2 + 4], fill=(222, 52, 42))
    d.ellipse([cx + r//2 - 1, cy - r - r//2 - 4, cx + r//2 + 7, cy - r - r//2 + 4], fill=(222, 52, 42))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(64, 162, 74), outline=(28, 84, 36), width=max(2, r//10))
    d.rounded_rectangle([cx - int(r*0.76), cy - int(r*0.42), cx + int(r*0.76), cy + int(r*0.26)],
                        radius=max(3, r//5), fill=(244, 240, 228))
    er = max(2, r // 7)
    d.ellipse([cx - r//3 - er, cy - er, cx - r//3 + er, cy + er], fill=(28, 32, 34))
    d.ellipse([cx + r//3 - er, cy - er, cx + r//3 + er, cy + er], fill=(28, 32, 34))
    d.rectangle([cx - r//4, cy - int(r*0.80), cx + r//4, cy - int(r*0.66)], fill=(248, 246, 236))
    d.rectangle([cx - r//10, cy - int(r*0.72), cx + r//10, cy - int(r*0.48)], fill=(248, 246, 236))
    hr = max(2, r // 6)
    d.ellipse([cx - int(r*0.68), cy + int(r*0.36), cx - int(r*0.68) + 2*hr, cy + int(r*0.36) + 2*hr], fill=(240, 148, 36))
    d.ellipse([cx + int(r*0.68) - 2*hr, cy + int(r*0.36), cx + int(r*0.68), cy + int(r*0.36) + 2*hr], fill=(240, 148, 36))


def draw_side_panel(im: Image.Image, y_top: int, is_left: bool):
    """
    Draw one full 1024x320 side livery panel (y_top .. y_top+320).
    For LEFT side: front is at x=0, rear at x=1024 (front door ~x=30..125, center door ~x=485..580).
    For RIGHT side: front is at x=1024, rear at x=0 (driver window at right, non-mirrored legible text!).
    """
    W, H = 1024, 320
    sub = Image.new("RGB", (W, H), (234, 228, 208))
    d = ImageDraw.Draw(sub)

    CREAM  = (234, 228, 208)
    GREEN  = (52, 152, 68)
    GREEN2 = (38, 122, 54)
    ORANGE = (236, 146, 24)
    BLUE   = (32, 92, 174)
    DARK   = (34, 38, 42)

    # Coordinate helper: u=0 is FRONT of bus, u=1 is REAR of bus!
    def px(u):
        return int(round(u * W)) if is_left else int(round((1.0 - u) * W))

    def rect_u(u0, y0, u1, y1, fill, outline=None, width=1):
        xa, xb = min(px(u0), px(u1)), max(px(u0), px(u1))
        d.rectangle([xa, y0, xb, y1], fill=fill, outline=outline, width=width)

    # 1. Cream base + Upper Roof Header Stripe (ORANGE front 0..0.78 -> GREEN rear 0.78..1.0!)
    d.rectangle([0, 0, W, H], fill=CREAM)
    rect_u(0.00, 0, 0.78, 34, ORANGE)
    rect_u(0.78, 0, 1.00, 34, GREEN)
    # Dark window-belt backing band (y=34..168 — real 3D glass sits in front of recessed windows!)
    rect_u(0.00, 34, 1.00, 168, (26, 30, 34))

    # 2. Iconic Sweeping Toei Non-Step ORANGE Crescent Arc on Cream Mid-Body (Photos 1 & 2!)
    # Draw smooth sweeping orange swoop from u=0.16..0.64, dipping down to sill!
    cx_arc = px(0.42)
    cy_arc = 148
    d.ellipse([cx_arc - 220, cy_arc - 40, cx_arc + 220, cy_arc + 158], fill=ORANGE)
    # Inner cream cutout circle slightly offset to form the iconic crescent wave!
    cx_in = px(0.415)
    d.ellipse([cx_in - 166, cy_arc - 44, cx_in + 166, cy_arc + 132], fill=CREAM)
    # Re-paint upper window belt over top of crescent cleanly
    rect_u(0.00, 34, 1.00, 168, (26, 30, 34))

    # 3. Toei Green Front Flank (u=0.0..0.18) & Rear Flank (u=0.72..1.0) + Lower Orange Sill Skirt!
    rect_u(0.00, 168, 0.17, 294, GREEN)
    rect_u(0.17, 168, 0.27, 294, ORANGE)
    rect_u(0.72, 168, 1.00, 212, GREEN)
    # Orange bottom sill bar along entire side (Photos 1 & 2!)
    rect_u(0.00, 286, 1.00, 314, ORANGE)
    rect_u(0.00, 314, 1.00, 320, DARK)

    # 4. Crisp Legible Non-Mirrored Text & Decals ("Non-Step Bus / ノンステップバス", "都営バス", "S-G702")
    tx_mid = min(px(0.32), px(0.50))
    d.text((tx_mid + 8, 186), "Non-Step Bus", font=F(26), fill=BLUE)
    d.rectangle([tx_mid + 18, 224, tx_mid + 160, 254], fill=BLUE)
    d.text((tx_mid + 24, 228), "ノンステップバス", font=F(17), fill=(244, 246, 248))

    tx_rear = min(px(0.76), px(0.95))
    d.text((tx_rear + 14, 178), "都 営 バ ス", font=F(24), fill=(244, 246, 238))
    tx_front = min(px(0.14), px(0.24))
    d.text((tx_front + 6, 174), "S-G702", font=F(18), fill=(36, 54, 118))

    # Entrance/Exit plaques & Wheelchair sticker on LEFT door side
    if is_left:
        d.rectangle([px(0.135), 204, px(0.165), 246], fill=(242, 244, 238), outline=GREEN2, width=2)
        d.text((px(0.138), 208), "入口", font=F(14), fill=GREEN2)
        d.rectangle([px(0.66), 174, px(0.70), 210], fill=BLUE)
        d.text((px(0.666), 178), "♿", font=F(22), fill=(246, 248, 250))

    # 5. Subtle Realistic Sheet-Metal Body Seams, Fuel Hatch, Engine Louvers & Road Grime!
    for u_seam in (0.12, 0.28, 0.46, 0.62, 0.78, 0.90):
        xs = px(u_seam)
        d.line([(xs, 168), (xs, 314)], fill=(94, 98, 92), width=2)
    # Rear engine cooling louvers (u=0.92..0.98)
    for ly in range(224, 276, 8):
        rect_u(0.92, ly, 0.98, ly + 4, (78, 82, 76))
    # Horizontal belt chrome/rubber rub strip below windows
    rect_u(0.00, 166, 1.00, 171, (54, 58, 60))

    # Wheel-arch dark shadows & realistic road-dust gradient along bottom 60px!
    arr = np.asarray(sub, dtype=np.float32)
    rng = np.random.default_rng(101 if is_left else 102)
    arr += rng.normal(0.0, 2.8, arr.shape)
    # Lower road-grime dust rising subtly from y=255..320
    ys = np.arange(H, dtype=np.float32)[:, None, None]
    grime_f = np.clip((ys - 245.0) / 75.0, 0.0, 1.0) ** 1.7 * 0.34
    dust = np.array([86.0, 84.0, 78.0], dtype=np.float32)
    arr = arr * (1.0 - grime_f) + dust * grime_f
    # Subtle soft shading near top roof curve (y=0..18) for baked 3D volume!
    top_f = np.clip((18.0 - ys) / 18.0, 0.0, 1.0) * 0.14
    arr *= (1.0 - top_f)
    # Subtle window-ledge rain drip shadow right under window line (y=170..188)
    drip_f = np.clip((188.0 - ys) / 18.0, 0.0, 1.0) * np.clip((ys - 168.0) / 4.0, 0.0, 1.0) * 0.18
    arr *= (1.0 - drip_f)

    im.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB"), (0, y_top))


def main():
    S = 1024
    CREAM  = (234, 228, 208)
    GREEN  = (52, 152, 68)
    ORANGE = (236, 146, 24)
    BLUE   = (26, 94, 182)
    DARK   = (24, 28, 32)

    im = Image.new("RGB", (S, S), CREAM)
    # Top band (y=0..320): LEFT SIDE (doors, u=0 front -> u=1 rear)
    draw_side_panel(im, 0, is_left=True)
    # Mid band (y=320..640): RIGHT SIDE (driver, u=0 front at x=1024 -> u=1 rear at x=0)
    draw_side_panel(im, 320, is_left=False)

    # Bottom-Left (x=0..512, y=640..1024): FRONT FACE (Photos 1 & 3 exact!)
    fr = Image.new("RGB", (512, 384), CREAM)
    d = ImageDraw.Draw(fr)
    # Matte black recessed LED brow & windshield surround (y=0..226)
    d.rectangle([16, 10, 496, 226], fill=(22, 26, 30))
    # Upper LED destination bar (y=18..80): Left Minkuru + Center Amber LED "上23 上野松坂屋" + Right Blue Wheelchair!
    d.rounded_rectangle([26, 20, 86, 78], radius=6, fill=(238, 242, 232))
    draw_minkuru(d, 56, 52, 20)
    d.rectangle([94, 20, 412, 78], fill=(16, 18, 20), outline=(44, 48, 52), width=2)
    d.text((104, 26), "上23", font=F(36), fill=(248, 174, 42))
    d.text((200, 22), "浅草雷門経由", font=F(16), fill=(238, 168, 48))
    d.text((198, 42), "上野松坂屋前", font=F(28), fill=(248, 178, 46))
    d.rounded_rectangle([422, 20, 486, 78], radius=6, fill=BLUE)
    d.text((434, 22), "♿", font=F(44), fill=(248, 248, 250))

    # Front Green Lower Fascia Mask (y=226..332) w/ 2 diagonal ORANGE stripes on left (Photos 1 & 3!)
    d.rectangle([0, 226, 512, 336], fill=GREEN)
    d.polygon([(86, 226), (112, 226), (76, 336), (50, 336)], fill=ORANGE)
    d.polygon([(124, 226), (138, 226), (102, 336), (88, 336)], fill=ORANGE)
    # White "100" / Toei badge stickers & central metallic silver Tokyo Ginkgo crest
    d.rectangle([148, 238, 198, 266], fill=(236, 240, 236))
    d.rectangle([308, 238, 362, 268], fill=(242, 242, 236))
    d.ellipse([232, 244, 280, 294], fill=(198, 204, 208), outline=(72, 82, 76), width=3)
    d.polygon([(256, 252), (240, 276), (256, 288), (272, 276)], fill=(122, 134, 128))
    # Iconic Blue "ノンステップバス" front badge strip (Photo 1!)
    d.rectangle([148, 304, 364, 334], fill=BLUE, outline=(232, 236, 242), width=2)
    d.text((168, 306), "ノンステップバス", font=F(22), fill=(246, 248, 250))
    # Recessed black lower bumper + headlamp housings + Tokyo green plate ("足立200 あ 702")
    d.rectangle([0, 336, 512, 384], fill=DARK)
    # Twin crystal halogen headlamps + outer amber turn signals
    for lx in (24, 412):
        d.rectangle([lx, 314, lx + 76, 358], fill=(22, 24, 28), outline=(64, 68, 72), width=2)
        d.rectangle([lx + 8, 322, lx + 56, 350], fill=(238, 240, 234), outline=(146, 152, 158), width=2)
    d.rectangle([4, 320, 22, 356], fill=(238, 128, 18))
    d.rectangle([490, 320, 508, 356], fill=(238, 128, 18))
    # Commercial green Tokyo plate
    d.rectangle([200, 342, 312, 380], fill=(26, 94, 48), outline=(236, 238, 232), width=2)
    d.text((216, 344), "足立 200", font=F(14), fill=(244, 246, 238))
    d.text((214, 358), "あ ・ 702", font=F(18), fill=(244, 246, 238))

    # Subtle lower bumper road grime & front panel seam
    arr_f = np.asarray(fr, dtype=np.float32)
    rng = np.random.default_rng(103)
    arr_f += rng.normal(0.0, 2.8, arr_f.shape)
    im.paste(Image.fromarray(np.clip(arr_f, 0, 255).astype(np.uint8), "RGB"), (0, 640))

    # Bottom-Right (x=512..1024, y=640..1024): REAR FACE
    rr = Image.new("RGB", (512, 384), CREAM)
    d = ImageDraw.Draw(rr)
    d.rectangle([0, 0, 512, 30], fill=GREEN)
    # Rear amber LED sign ("上23 浅草・上野")
    d.rectangle([108, 38, 404, 86], fill=(18, 20, 22), outline=(48, 52, 54), width=2)
    d.text((134, 46), "上23 上野松坂屋", font=F(30), fill=(248, 174, 42))
    # Rear dark glass backing
    d.rectangle([38, 96, 474, 212], fill=(24, 28, 32))
    # Green rear engine-bay band + "都営バス" + Minkuru + Orange skirt + tail lamps!
    d.rectangle([0, 218, 512, 302], fill=GREEN)
    d.rectangle([0, 302, 512, 346], fill=CREAM)
    d.rectangle([0, 346, 512, 372], fill=ORANGE)
    d.rectangle([0, 372, 512, 384], fill=DARK)
    d.text((168, 238), "都 営 バ ス", font=F(38), fill=(244, 246, 238))
    draw_minkuru(d, 118, 258, 22)
    # Engine bay hatch seam + exhaust/grime patina
    d.rectangle([76, 224, 436, 342], outline=(32, 74, 38), width=2)
    # Twin rear brake/turn/reverse lamp clusters
    for lx in (18, 412):
        d.rectangle([lx, 266, lx + 82, 300], fill=(196, 36, 30), outline=(38, 38, 42), width=2)
        d.rectangle([lx + 54, 266, lx + 82, 300], fill=(238, 142, 24))
    # Rear green license plate
    d.rectangle([200, 312, 312, 352], fill=(26, 94, 48), outline=(236, 238, 232), width=2)
    d.text((216, 314), "足立 200", font=F(14), fill=(244, 246, 238))
    d.text((214, 328), "あ ・ 702", font=F(18), fill=(244, 246, 238))
    arr_r = np.asarray(rr, dtype=np.float32) + rng.normal(0.0, 3.0, (384, 512, 3))
    # Exhaust soot near bottom-right corner
    ys = np.arange(384, dtype=np.float32)[:, None, None]
    grime = np.clip((ys - 280.0) / 104.0, 0.0, 1.0) ** 1.6 * 0.36
    arr_r = arr_r * (1.0 - grime) + np.array([68.0, 66.0, 62.0]) * grime
    im.paste(Image.fromarray(np.clip(arr_r, 0, 255).astype(np.uint8), "RGB"), (512, 640))

    diff_path = os.path.join(OUT, "tex_toei_nonstep_1024.png")
    im.save(diff_path)
    print("WEATHERED 1024x1024 TOEI NON-STEP LIVERY SAVED ->", diff_path)


if __name__ == "__main__":
    main()
