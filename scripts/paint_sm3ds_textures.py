"""
Pokemon Sun & Moon (3DS) Anime Face, Hair & Ink-Lined Clothing Texture Painter
==============================================================================
Paints crisp, high-soul 3DS anime character textures calibrated to sm3ds_char_lib.py:
  - Tall vertical-oval Sun & Moon anime eyes (Elio / Hau / Gladion / Bus Annai style!)
  - Bold expressive anime eyebrows, minimal anime nose shadow, crisp ink smile
  - Clean ink-lined unified torso & pants textures (lapels, pockets, stripes, folds!)
  - Brushed graphic anime hair textures with crisp highlight band
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
TEX_WAIT = os.path.join(REPO, "assets", "characters_bus_wait", "textures")
TEX_DRV = os.path.join(REPO, "assets", "npc_bus_driver", "textures")
os.makedirs(TEX_WAIT, exist_ok=True)
os.makedirs(TEX_DRV, exist_ok=True)


def _uv_px(u, v, S=1024):
    return u * S, (1.0 - v) * S


def _blend(arr, col, alpha):
    a = alpha[..., None]
    c = np.array(col, dtype=np.float32)[None, None, :]
    return arr * (1.0 - a) + c * a


def paint_sm3ds_face(out_path, style="teen", skin=(244, 218, 198),
                     iris_dark=(42, 34, 30), iris_mid=(110, 74, 48),
                     iris_glow=(178, 128, 76), brow_col=(48, 36, 30),
                     ink=(28, 22, 26), blush=(236, 152, 146),
                     expression="friendly", gaze_dx=0.0):
    """
    Paint a 1024x1024 Pokemon Sun & Moon 3DS anime face calibrated to sm3ds_char_lib:
      u = 0.5 + x / (2.28 * head_rx)
      v = 0.52 + (z - center_z) / (2.28 * head_rz)
    """
    S = 1024
    is_adult = (style == "adult")
    z_eye_n = -0.06 if is_adult else -0.10
    eye_x_n = 0.35 if is_adult else 0.37

    # Tall vertical-oval Sun & Moon eye proportions! (Taller than wide!)
    eye_hw_n = 0.165 if is_adult else 0.185
    eye_hh_n = 0.205 if is_adult else 0.245

    arr = np.zeros((S, S, 3), dtype=np.float32)
    arr[:, :] = skin

    eye_v = 0.52 + z_eye_n / 2.28
    ex_l, ey = _uv_px(0.5 + eye_x_n / 2.28, eye_v, S)
    ex_r, _ = _uv_px(0.5 - eye_x_n / 2.28, eye_v, S)
    ehw = (eye_hw_n / 2.28) * S
    ehh = (eye_hh_n / 2.28) * S

    nose_v = 0.52 + (z_eye_n - (0.26 if is_adult else 0.24)) / 2.28
    nx, ny = _uv_px(0.5, nose_v, S)
    mouth_v = 0.52 + (z_eye_n - (0.48 if is_adult else 0.45)) / 2.28
    mx, my = _uv_px(0.5, mouth_v, S)

    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)

    # Subtle warm anime cheek blush ovals (clean & lively, not muddy!)
    blush_str = 0.16 if expression == "cool" else 0.24
    for ex in (ex_r, ex_l):
        cx = ex + (ehw * 0.25 if ex > S * 0.5 else -ehw * 0.25)
        cy = ey + ehh * 1.18
        d = np.sqrt(((xx - cx) / (ehw * 1.15)) ** 2 + ((yy - cy) / (ehh * 0.48)) ** 2)
        m = np.clip(1.0 - d, 0.0, 1.0) ** 1.6
        arr = _blend(arr, blush, m * blush_str)

    # --- Paint BIG, CRISP, TALL VERTICAL-OVAL POKEMON SUN & MOON ANIME EYES ---
    for s_idx, ex in enumerate((ex_r, ex_l)):
        side = -1.0 if s_idx == 0 else 1.0  # -1=char R (viewer L), +1=char L (viewer R)
        dx = (xx - ex) / ehw
        dy = (yy - ey) / ehh

        # Slight expressive slant (cool/confident slightly sharper, friendly rounder!)
        slant = 0.14 if expression == "cool" else 0.05
        dy_s = dy + side * dx * slant

        # Tall vertical-oval anime eye opening: full arched top, crisp clean bottom!
        upper_y = -np.sqrt(np.clip(1.0 - (dx * 0.96) ** 2, 0.0, 1.0)) * (0.86 if expression == "cool" else 0.98)
        lower_y = np.sqrt(np.clip(1.0 - (dx * 0.96) ** 2, 0.0, 1.0)) * 0.86
        in_x = np.abs(dx) < 0.98
        sdf = np.minimum(dy_s - upper_y, lower_y - dy_s)
        sclera_m = np.clip(sdf * 22.0, 0.0, 1.0) * in_x.astype(np.float32)

        # Pure bright anime sclera + crisp top cel shadow band!
        scl = np.zeros((S, S, 3), dtype=np.float32)
        scl[:, :] = (252, 250, 248)
        # Clean anime cel shadow along top 25% of sclera
        top_sh = ((dy_s - upper_y) < 0.28).astype(np.float32)
        scl = _blend(scl, (214, 214, 224), top_sh * 0.72)
        arr = arr * (1.0 - sclera_m[..., None]) + scl * sclera_m[..., None]

        # Tall vertical-oval iris (classic Pokemon Sun & Moon look!)
        icx = ex + gaze_dx * ehw * 0.22 - side * ehw * 0.04
        icy = ey + ehh * (0.04 if expression == "cool" else 0.02)
        irx = ehw * 0.66
        iry = ehh * 0.84

        ixn = (xx - icx) / irx
        iyn = (yy - icy) / iry
        idist = np.sqrt(ixn * ixn + iyn * iyn)
        iris_m = np.clip((1.0 - idist) * 20.0, 0.0, 1.0) * sclera_m

        # Crisp cel-layered anime iris:
        #   - Dark crisp outer ring
        #   - Rich dark upper half
        #   - Bright luminous lower U-crescent
        #   - Crisp vertical-oval black pupil
        icol = np.zeros((S, S, 3), dtype=np.float32)
        vg = np.clip((iyn + 0.75) / 1.55, 0.0, 1.0)
        for c in range(3):
            icol[:, :, c] = iris_dark[c] * (1.0 - vg) + iris_mid[c] * vg

        # Luminous lower anime crescent (gives instant Pokemon 3DS sparkle!)
        cresc_d = np.sqrt((ixn * 1.15) ** 2 + ((iyn - 0.42) * 1.65) ** 2)
        cresc_m = np.clip((1.0 - cresc_d) * 5.0, 0.0, 1.0)
        icol = _blend(icol, iris_glow, cresc_m * 0.85)

        # Dark upper iris shadow band (cel-style!)
        up_band = np.clip((-iyn - 0.12) * 5.0, 0.0, 1.0)
        icol = _blend(icol, (iris_dark[0] * 0.65, iris_dark[1] * 0.65, iris_dark[2] * 0.72), up_band * 0.75)

        # Crisp dark outer iris ring
        ring_m = np.clip((idist - 0.80) * 10.0, 0.0, 1.0)
        icol = _blend(icol, ink, ring_m * 0.92)

        # Tall dark anime pupil
        pu_d = np.sqrt((ixn / 0.44) ** 2 + ((iyn + 0.02) / 0.50) ** 2)
        pu_m = np.clip((1.0 - pu_d) * 16.0, 0.0, 1.0)
        icol = _blend(icol, (20, 18, 26), pu_m * 0.96)

        arr = arr * (1.0 - iris_m[..., None]) + icol * iris_m[..., None]

        # BOLD Pokemon Sun & Moon white specular catchlights! (THE soul of 3DS anime eyes!)
        h1x, h1y = icx - irx * 0.34, icy - iry * 0.34
        h1 = np.clip((1.0 - np.sqrt(((xx - h1x) / (irx * 0.34)) ** 2 + ((yy - h1y) / (iry * 0.28)) ** 2)) * 12.0, 0.0, 1.0) * sclera_m
        arr = _blend(arr, (255, 255, 255), h1 * 0.98)

        h2x, h2y = icx + irx * 0.36, icy + iry * 0.38
        h2 = np.clip((1.0 - np.sqrt(((xx - h2x) / (irx * 0.16)) ** 2 + ((yy - h2y) / (iry * 0.13)) ** 2)) * 12.0, 0.0, 1.0) * sclera_m
        arr = _blend(arr, (255, 254, 248), h2 * 0.90)

    # --- Crisp Ink Vector Linework (thick upper lashes, expressive eyebrows, anime nose & smile!) ---
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    for s_idx, ex in enumerate((ex_r, ex_l)):
        side = -1.0 if s_idx == 0 else 1.0
        slant = 0.14 if expression == "cool" else 0.05
        up_mult = 0.86 if expression == "cool" else 0.98

        # 1. Bold thick upper eyelash arch (tapers cleanly at inner corner, bold outer sweep!)
        up_pts = []
        lo_pts = []
        cr_pts = []
        for i in range(29):
            u = i / 28.0
            dx_u = -1.02 + 2.04 * u
            px_u = ex + dx_u * ehw
            arch = math.sqrt(max(0.0, 1.0 - min(0.99, (dx_u * 0.96) ** 2)))
            py_up = ey - arch * ehh * up_mult - side * dx_u * ehh * slant
            up_pts.append((px_u, py_up))

            if 0.18 <= u <= 0.84:
                py_lo = ey + arch * ehh * 0.86 - side * dx_u * ehh * slant
                lo_pts.append((px_u, py_lo))
            if 0.16 <= u <= 0.84:
                py_cr = ey - arch * ehh * (up_mult + 0.16) - 10 - side * dx_u * ehh * slant
                cr_pts.append((px_u, py_cr))

        draw.line(up_pts, fill=(*ink, 255), width=15 if not is_adult else 13, joint="curve")
        draw.line(lo_pts, fill=(*ink, 195), width=5, joint="curve")
        draw.line(cr_pts, fill=(145, 108, 96, 175), width=4, joint="curve")

        # 2. Expressive Pokemon Sun & Moon Eyebrows (crisp bold tapered strokes!)
        brow_pts = []
        for i in range(17):
            u = i / 16.0  # 0=inner, 1=outer
            bx = ex + side * (-ehw * 0.95 + u * ehw * 2.15)
            if expression == "cool":
                # Sharp, confident angled brow (Gladion/cool adult!)
                by = ey - ehh * 1.16 + (0.5 - u) * 20 - math.sin(u * math.pi) * 10
            elif expression == "eager":
                # High lively cheerful kid brow (Elio/Hau!)
                by = ey - ehh * 1.24 - math.sin(u * math.pi) * 20 + (u - 0.5) * 6
            else:
                # Warm friendly arch (Bus Guide!)
                by = ey - ehh * 1.20 - math.sin(u * math.pi) * 18
            brow_pts.append((bx, by))
        draw.line(brow_pts, fill=(*brow_col, 248), width=13 if expression == "cool" else 11, joint="curve")

    # 3. Minimalist crisp anime nose accent (delicate tiny shadow triangle/line — NOT realistic nostrils!)
    draw.polygon([
        (nx - 2, ny - 14),
        (nx + 7, ny + 4),
        (nx - 4, ny + 8),
    ], fill=(int(skin[0] * 0.78), int(skin[1] * 0.68), int(skin[2] * 0.64), 170))
    draw.line([(nx - 3, ny + 7), (nx + 5, ny + 5)], fill=(*ink, 165), width=3)

    # 4. Crisp clean Pokemon Sun & Moon anime smile line!
    if expression == "eager":
        # Cheerful Elio/kid smile!
        m_pts = [(mx + t * 56, my + (1.0 - t * t) * 15 - (t * t) * 5) for t in np.linspace(-1, 1, 19)]
        draw.line(m_pts, fill=(*ink, 235), width=6, joint="curve")
    elif expression == "cool":
        # Calm, confident subtle smirk/smile (urban adult)
        m_pts = [(mx + t * 50, my + (1.0 - t * t) * 6 - t * 4) for t in np.linspace(-1, 1, 17)]
        draw.line(m_pts, fill=(*ink, 230), width=6, joint="curve")
    else:
        # Warm welcoming transit-guide smile (matching Bus Annai reference sheet!)
        m_pts = [(mx + t * 58, my + (1.0 - t * t) * 16 - (t * t) * 4) for t in np.linspace(-1, 1, 19)]
        draw.line(m_pts, fill=(*ink, 235), width=6, joint="curve")

    img.save(out_path)
    print(f"Saved SM3DS face: {out_path}")


def paint_sm3ds_hair(out_path, base_rgb, hi_rgb, sh_rgb):
    """Paint a crisp anime cel-friendly brushed hair map with a bold highlight band."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S
    strand = 0.5 + 0.5 * np.sin(u * 2.0 * math.pi * 24.0) * 0.6 + 0.25 * np.sin(u * 2.0 * math.pi * 52.0)

    arr = np.zeros((S, S, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = base_rgb[c] * (0.94 + 0.12 * strand)

    # Crisp anime halo highlight band around v=0.38!
    band_v = 0.38 + 0.04 * np.sin(u * 2.0 * math.pi * 8.0)
    band = np.clip(1.0 - np.abs(v - band_v) / 0.075, 0.0, 1.0)
    band = (band > 0.35).astype(np.float32) * (0.7 + 0.3 * strand)
    arr = _blend(arr, hi_rgb, band * 0.58)

    # Darker root & tip cel shading
    root = np.clip((0.18 - v) / 0.18, 0.0, 1.0)
    arr = _blend(arr, sh_rgb, root * 0.45)

    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").save(out_path)
    print(f"Saved SM3DS hair: {out_path}")


def paint_driver_torso_map(out_path):
    """
    Paint 1024x1024 crisp ink-lined Tokyo Bus Annai double-breasted navy blazer torso!
    UV convention of build_sm3ds_neck_and_torso():
      u = 0.5 is dead FRONT (-Y)
      u < 0.5 is character's RIGHT (-X, viewer LEFT)
      u > 0.5 is character's LEFT  (+X, viewer RIGHT)
      v = 0 is bottom hem (y = 1024), v = 1 is neckline (y = 0)
    """
    S = 1024
    navy = (32, 46, 68)
    navy_sh = (22, 32, 48)
    sky = (158, 198, 238)
    tie_c = (28, 44, 72)
    gold = (224, 180, 52)
    jade = (32, 128, 72)
    ink = (18, 22, 32)

    img = Image.new("RGB", (S, S), navy)
    d = ImageDraw.Draw(img)

    # Subtle fabric fold & waist shading
    d.rectangle([0, 880, S, S], fill=navy_sh)
    # Center front lapel V-opening showing sky-blue dress shirt & knotted navy tie!
    # V-opening from neckline (y=0..180) down to chest (y=460), centered at x=512
    v_poly = [(420, 0), (604, 0), (540, 445), (512, 485), (484, 445)]
    d.polygon(v_poly, fill=sky, outline=ink, width=7)

    # Dress shirt collar folds in ink
    d.line([(435, 100), (496, 175), (465, 225)], fill=ink, width=6)
    d.line([(589, 100), (528, 175), (559, 225)], fill=ink, width=6)

    # Crisp knotted navy tie dead-center!
    d.polygon([(495, 165), (529, 165), (521, 210), (503, 210)], fill=tie_c, outline=ink, width=5)
    d.polygon([(503, 210), (521, 210), (534, 425), (512, 468), (490, 425)], fill=tie_c, outline=ink, width=5)

    # Crisp tailored lapels with ink outlines on both sides of the V!
    lap_r = [(420, 0), (355, 190), (392, 235), (368, 265), (484, 485), (496, 445)]
    lap_l = [(604, 0), (669, 190), (632, 235), (656, 265), (540, 485), (528, 445)]
    d.polygon(lap_r, fill=(38, 54, 78), outline=ink, width=7)
    d.polygon(lap_l, fill=(38, 54, 78), outline=ink, width=7)

    # Center blazer button placket seam + 3 crisp gold buttons with ink outlines!
    d.line([(512, 485), (512, 960)], fill=ink, width=7)
    for by in [545, 675, 805]:
        d.ellipse([494, by - 18, 530, by + 18], fill=gold, outline=ink, width=5)
        d.ellipse([500, by - 12, 512, by - 2], fill=(252, 236, 160))

    # Crisp jade-trimmed hip pockets (just like the reference sheet!)
    for px0, px1 in [(330, 455), (569, 694)]:
        d.rounded_rectangle([px0, 745, px1, 865], radius=10, fill=(28, 40, 60), outline=ink, width=6)
        d.rectangle([px0 + 4, 745, px1 - 4, 766], fill=jade, outline=ink, width=5)

    # Gold piping along back collar & subtle waist crease ink lines
    d.rectangle([0, 95, S, 118], fill=gold, outline=ink, width=4)
    # Re-draw sky shirt over the collar stripe in front!
    d.polygon(v_poly, fill=sky, outline=ink, width=7)
    d.polygon([(495, 165), (529, 165), (521, 210), (503, 210)], fill=tie_c, outline=ink, width=5)
    d.polygon([(503, 210), (521, 210), (534, 425), (512, 468), (490, 425)], fill=tie_c, outline=ink, width=5)
    d.polygon(lap_r, fill=(38, 54, 78), outline=ink, width=7)
    d.polygon(lap_l, fill=(38, 54, 78), outline=ink, width=7)

    # Staff ID badge painted crisp & clean on left chest (viewer right = x ~ 615)
    d.rounded_rectangle([585, 420, 678, 520], radius=6, fill=(238, 242, 246), outline=ink, width=5)
    d.rectangle([588, 423, 675, 444], fill=navy)
    d.rectangle([588, 444, 675, 452], fill=jade)
    d.rectangle([596, 460, 628, 504], fill=(154, 186, 216), outline=ink, width=3)
    d.ellipse([604, 468, 620, 484], fill=(236, 206, 184))
    for ly in [464, 476, 488, 500]:
        d.line([(636, ly), (668, ly)], fill=(70, 82, 96), width=4)

    # Gold pin on right lapel
    d.ellipse([392, 342, 412, 362], fill=gold, outline=ink, width=4)

    # Subtle anime waist seam & back seam lines
    d.line([(256, 180), (256, 960)], fill=ink, width=4)
    d.line([(768, 180), (768, 960)], fill=ink, width=4)
    d.line([(0, 960), (S, 960)], fill=ink, width=8)

    img.save(out_path)
    print(f"Saved SM3DS driver torso: {out_path}")


def paint_adult_torso_map(out_path):
    """
    Paint 1024x1024 sleek open slate-olive urban jacket over off-white oxford shirt + dark knit tie!
    Crisp ink lines, pockets, belt, and anime cel creases — zero blocky overlapping boxes!
    """
    S = 1024
    coat = (66, 92, 84)
    coat_hi = (78, 108, 98)
    coat_sh = (48, 68, 62)
    shirt = (232, 228, 218)
    tie = (42, 58, 86)
    belt = (68, 40, 26)
    brass = (210, 170, 64)
    ink = (22, 26, 30)

    img = Image.new("RGB", (S, S), coat)
    d = ImageDraw.Draw(img)

    # Subtle hem cel shadow
    d.rectangle([0, 890, S, S], fill=coat_sh)

    # Open front showing crisp off-white shirt + dark knit tie + leather belt!
    d.rectangle([422, 0, 602, 920], fill=shirt)
    d.line([(422, 0), (422, 960)], fill=ink, width=8)
    d.line([(602, 0), (602, 960)], fill=ink, width=8)

    # Shirt collar + knit tie
    d.line([(432, 95), (496, 175), (455, 225)], fill=ink, width=6)
    d.line([(592, 95), (528, 175), (569, 225)], fill=ink, width=6)
    d.polygon([(496, 165), (528, 165), (520, 208), (504, 208)], fill=tie, outline=ink, width=5)
    d.polygon([(504, 208), (520, 208), (530, 560), (512, 600), (494, 560)], fill=tie, outline=ink, width=5)

    # Leather belt + brass buckle visible at open waist!
    d.rectangle([424, 745, 600, 810], fill=belt, outline=ink, width=6)
    d.rounded_rectangle([482, 740, 542, 816], radius=6, fill=brass, outline=ink, width=6)
    d.rectangle([496, 756, 528, 800], fill=belt, outline=ink, width=4)
    # Dark slate trousers peek below belt
    d.rectangle([424, 812, 600, 960], fill=(46, 52, 64))

    # Crisp flat tailored lapels painted with ink outlines!
    d.polygon([(422, 0), (350, 205), (386, 250), (364, 290), (422, 520)], fill=coat_hi, outline=ink, width=7)
    d.polygon([(602, 0), (674, 205), (638, 250), (660, 290), (602, 520)], fill=coat_hi, outline=ink, width=7)

    # Urban field-jacket chest pockets & lower pockets with ink stitching!
    for px0, px1 in [(295, 396), (628, 729)]:
        d.rounded_rectangle([px0, 395, px1, 510], radius=8, fill=coat_hi, outline=ink, width=6)
        d.polygon([(px0, 395), (px1, 395), (px1, 435), ((px0 + px1) // 2, 452), (px0, 435)], fill=coat, outline=ink, width=5)
        d.rounded_rectangle([px0 - 8, 680, px1 + 4, 835], radius=10, fill=coat_sh, outline=ink, width=6)
        d.rectangle([px0 - 8, 680, px1 + 4, 712], fill=coat_hi, outline=ink, width=5)

    # Back shoulder yoke seam & hem ink border
    d.line([(0, 280), (260, 280)], fill=ink, width=5)
    d.line([(764, 280), (S, 280)], fill=ink, width=5)
    d.line([(0, 956), (S, 956)], fill=ink, width=8)

    img.save(out_path)
    print(f"Saved SM3DS adult torso: {out_path}")


def paint_kid_torso_and_shorts(torso_path, shorts_path):
    """
    Paint Elio-inspired crisp navy & white striped t-shirt (1024x1024) +
    charcoal cargo shorts with crisp ink pockets & red accents!
    """
    S = 1024
    ink = (26, 28, 38)
    white = (242, 240, 234)
    navy = (46, 78, 146)
    ochre = (206, 154, 72)

    # 1. Crisp Striped T-Shirt (like Elio in Image 1, grounded Nagoya blue!)
    img = Image.new("RGB", (S, S), white)
    d = ImageDraw.Draw(img)
    # Bold horizontal stripes with crisp ink edge definition
    for sy in [180, 360, 540, 720]:
        d.rectangle([0, sy, S, sy + 92], fill=navy)
        d.line([(0, sy), (S, sy)], fill=(30, 50, 98), width=3)
        d.line([(0, sy + 92), (S, sy + 92)], fill=(30, 50, 98), width=3)

    # Clean white ribbed crew neckline trim
    d.rectangle([0, 0, S, 138], fill=white)
    d.line([(0, 138), (S, 138)], fill=ink, width=7)

    # Subtle urban crest circle on chest center (subtle nod to Elio's iconic tee!)
    d.ellipse([462, 265, 562, 365], fill=white, outline=ink, width=6)
    d.arc([478, 281, 546, 349], 200, 340, fill=navy, width=10)
    d.ellipse([498, 305, 526, 333], fill=ochre, outline=ink, width=4)

    # Subtle anime waist fold lines & bottom shirt hem ink line!
    d.line([(360, 845), (430, 862)], fill=(175, 178, 186), width=5)
    d.line([(664, 845), (594, 862)], fill=(175, 178, 186), width=5)
    d.line([(0, 945), (S, 945)], fill=ink, width=8)
    img.save(torso_path)

    # 2. Charcoal Cargo Shorts with crisp ink fly, button & crimson pocket trims!
    sh = Image.new("RGB", (512, 512), (62, 64, 72))
    ds = ImageDraw.Draw(sh)
    # Red accent top pocket trim
    ds.rectangle([0, 0, 512, 56], fill=(168, 52, 46), outline=ink, width=5)
    # Fly & pocket ink stitching
    ds.line([(256, 56), (256, 220)], fill=ink, width=6)
    ds.ellipse([246, 68, 266, 88], fill=(180, 176, 168), outline=ink, width=4)
    ds.line([(120, 60), (145, 220)], fill=ink, width=5)
    ds.line([(392, 60), (367, 220)], fill=ink, width=5)
    # Side cargo pocket outline
    ds.rounded_rectangle([32, 230, 128, 370], radius=8, fill=(54, 56, 64), outline=ink, width=5)
    ds.rounded_rectangle([384, 230, 480, 370], radius=8, fill=(54, 56, 64), outline=ink, width=5)
    sh.save(shorts_path)
    print(f"Saved SM3DS kid torso & shorts: {torso_path}")


def _load_font(size):
    for p in [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def paint_cap_emblems():
    """Paint crisp Sun & Moon style cap logo for Kid + Tokyo Bus emblem & armband for Driver."""
    # Kid Cap Front Crest (256x256 — grounded Nagoya 'N' / stylized arc crest, Elio vibe!)
    kc = Image.new("RGB", (256, 256), (34, 38, 48))
    dk = ImageDraw.Draw(kc)
    dk.arc([38, 38, 218, 218], 130, 410, fill=(238, 236, 228), width=30)
    dk.rectangle([92, 114, 164, 144], fill=(186, 56, 48))
    kc.save(os.path.join(TEX_WAIT, "tex_kid_cap_logo.png"))

    # Driver Armband (512x256)
    ab = Image.new("RGB", (512, 256), (26, 118, 66))
    da = ImageDraw.Draw(ab)
    da.rectangle([0, 0, 512, 26], fill=(224, 180, 52), outline=(18, 22, 30), width=4)
    da.rectangle([0, 230, 512, 256], fill=(224, 180, 52), outline=(18, 22, 30), width=4)
    da.text((256, 78), "TOKYO BUS", fill=(248, 248, 244), font=_load_font(44), anchor="mm")
    da.text((256, 168), "バス案内", fill=(246, 214, 88), font=_load_font(58), anchor="mm")
    ab.save(os.path.join(TEX_DRV, "tex_driver_armband.png"))

    # Driver Cap Badge (256x256)
    cb = Image.new("RGB", (256, 256), (28, 40, 60))
    dc = ImageDraw.Draw(cb)
    dc.ellipse([12, 12, 244, 244], fill=(226, 184, 56), outline=(20, 24, 32), width=8)
    dc.ellipse([36, 36, 220, 220], fill=(28, 40, 60), outline=(244, 206, 82), width=5)
    dc.rounded_rectangle([82, 70, 174, 174], radius=14, fill=(228, 188, 60), outline=(20, 24, 32), width=4)
    dc.rounded_rectangle([94, 82, 162, 130], radius=6, fill=(28, 40, 60))
    dc.ellipse([96, 146, 114, 164], fill=(28, 40, 60))
    dc.ellipse([142, 146, 160, 164], fill=(28, 40, 60))
    cb.save(os.path.join(TEX_DRV, "tex_driver_cap_badge.png"))

    # Driver Clipboard Sheet
    cl = Image.new("RGB", (256, 384), (242, 240, 234))
    dcl = ImageDraw.Draw(cl)
    dcl.rectangle([0, 0, 256, 42], fill=(28, 116, 66))
    for i in range(9):
        y = 64 + i * 32
        dcl.rectangle([20, y, 76, y + 14], fill=(42, 58, 82))
        dcl.rectangle([92, y + 2, 234, y + 12], fill=(140, 148, 158))
    cl.save(os.path.join(TEX_DRV, "tex_driver_clipboard.png"))


def main():
    # 1. Bus Guide (exact match to user's TOKYO BUS ANNAI x POKEMON 3DS sheet!)
    paint_sm3ds_face(
        os.path.join(TEX_DRV, "face_driver_sm3ds.png"),
        style="adult",
        skin=(244, 218, 198),
        iris_dark=(42, 28, 22),
        iris_mid=(118, 76, 46),
        iris_glow=(188, 132, 74),
        brow_col=(58, 40, 28),
        expression="friendly",
        gaze_dx=0.04,
    )
    paint_sm3ds_hair(os.path.join(TEX_DRV, "hair_driver_sm3ds.png"),
                     base_rgb=(78, 54, 40), hi_rgb=(142, 106, 80), sh_rgb=(44, 30, 22))
    paint_driver_torso_map(os.path.join(TEX_DRV, "torso_driver_sm3ds.png"))

    # 2. Urban Commuter Adult (cool Sun & Moon / Gladion-mature JRPG energy!)
    paint_sm3ds_face(
        os.path.join(TEX_WAIT, "face_adult_sm3ds.png"),
        style="adult",
        skin=(240, 214, 194),
        iris_dark=(28, 42, 58),
        iris_mid=(68, 102, 132),
        iris_glow=(128, 174, 206),
        brow_col=(34, 40, 52),
        expression="cool",
        gaze_dx=-0.10,
    )
    paint_sm3ds_hair(os.path.join(TEX_WAIT, "hair_adult_sm3ds.png"),
                     base_rgb=(38, 46, 62), hi_rgb=(90, 108, 142), sh_rgb=(20, 24, 36))
    paint_adult_torso_map(os.path.join(TEX_WAIT, "torso_adult_sm3ds.png"))

    # 3. Elementary/Teen Kid (iconic Elio Sun & Moon energy, grounded Nagoya palette!)
    paint_sm3ds_face(
        os.path.join(TEX_WAIT, "face_kid_sm3ds.png"),
        style="teen",
        skin=(246, 222, 202),
        iris_dark=(38, 46, 56),
        iris_mid=(88, 106, 126),
        iris_glow=(154, 178, 198),
        brow_col=(36, 40, 48),
        expression="eager",
        gaze_dx=-0.06,
    )
    paint_sm3ds_hair(os.path.join(TEX_WAIT, "hair_kid_sm3ds.png"),
                     base_rgb=(36, 42, 54), hi_rgb=(88, 100, 124), sh_rgb=(20, 22, 30))
    paint_kid_torso_and_shorts(
        os.path.join(TEX_WAIT, "torso_kid_sm3ds.png"),
        os.path.join(TEX_WAIT, "shorts_kid_sm3ds.png"),
    )
    paint_cap_emblems()


if __name__ == "__main__":
    main()
