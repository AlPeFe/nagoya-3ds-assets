#!/usr/bin/env python3
"""
Shibuya 2005 (Toei Bus Route 都01 · 渋谷駅前 → 宮益坂 → 渋谷二丁目) Texture Pack
=================================================================================
Generates crisp 2005-era Shibuya landmark, neon blade, overhead blue arterial gantry,
JR Yamanote E231-500 train, Hachiko Aogaeru 5000 tramcar, Toei 都01 bus stop, and
curtain-wall architectural textures using NotoSansCJK-Bold.ttc + subtle film grit.
"""

import os
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT = os.path.join(REPO, "assets", "scene_shibuya_to01", "textures")
os.makedirs(OUT, exist_ok=True)

FONT_CANDIDATES = [
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
]
FONT_PATH = next((p for p in FONT_CANDIDATES if os.path.exists(p)), None)
assert FONT_PATH is not None, "NotoSansCJK-Bold.ttc not found!"


def F(sz):
    return ImageFont.truetype(FONT_PATH, sz)


def add_grit(im, strength=4.0, seed=101):
    arr = np.asarray(im, dtype=np.float32)
    rng = np.random.default_rng(seed)
    n = rng.normal(0.0, strength, arr.shape[:2])[:, :, None]
    arr = np.clip(arr + n, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def draw_minkuru(d, cx, cy, r):
    d.ellipse([cx - r, cy - r * 0.72, cx + r, cy + r * 0.78], fill=(66, 178, 72), outline=(24, 72, 32), width=2)
    d.ellipse([cx - r * 0.62, cy - r * 0.34, cx + r * 0.62, cy + r * 0.30], fill=(248, 248, 240))
    d.ellipse([cx - r * 0.34, cy - r * 0.14, cx - r * 0.10, cy + r * 0.12], fill=(24, 24, 24))
    d.ellipse([cx + r * 0.10, cy - r * 0.14, cx + r * 0.34, cy + r * 0.12], fill=(24, 24, 24))
    d.line([(cx - r * 0.35, cy - r * 0.70), (cx - r * 0.45, cy - r * 1.15)], fill=(218, 52, 42), width=3)
    d.line([(cx + r * 0.35, cy - r * 0.70), (cx + r * 0.45, cy - r * 1.15)], fill=(218, 52, 42), width=3)
    d.ellipse([cx - r * 0.56, cy - r * 1.28, cx - r * 0.34, cy - r * 1.06], fill=(228, 56, 44))
    d.ellipse([cx + r * 0.34, cy - r * 1.28, cx + r * 0.56, cy - r * 1.06], fill=(228, 56, 44))


def make_qfront_and_109():
    # 1. QFRONT Giant Jumbotron LED Screen (512x384)
    im = Image.new("RGB", (512, 384), (16, 26, 48))
    d = ImageDraw.Draw(im)
    # Gradient night/twilight Shibuya media backdrop
    for y in range(384):
        t = y / 384.0
        r = int(22 + 44 * (1 - t))
        g = int(42 + 64 * t)
        b = int(96 + 78 * (1 - abs(t - 0.5)))
        d.line([(0, y), (512, y)], fill=(r, g, b))
    # Stylized geometric music/media waves & header bar
    d.rectangle([0, 0, 512, 54], fill=(18, 22, 34))
    d.rectangle([14, 10, 148, 44], fill=(230, 74, 38))
    d.text((22, 12), "SHIBUYA TV", font=F(20), fill=(255, 250, 240))
    d.text((168, 13), "2005 TOKYO SOUND · 渋谷スクランブル", font=F(18), fill=(246, 232, 148))
    # Center feature promo
    d.rounded_rectangle([24, 72, 488, 286], radius=12, fill=(14, 24, 42), outline=(88, 212, 238), width=4)
    d.ellipse([48, 96, 216, 264], fill=(238, 122, 34), outline=(255, 238, 168), width=4)
    d.ellipse([86, 134, 178, 226], fill=(24, 34, 58))
    d.text((236, 98), "NEW RELEASE", font=F(22), fill=(92, 236, 228))
    d.text((234, 132), "渋谷シティ", font=F(44), fill=(255, 250, 240))
    d.text((236, 192), "都営バス 都01 運行中", font=F(22), fill=(250, 212, 74))
    d.text((236, 230), "TSUTAYA 1F-6F OPEN", font=F(18), fill=(186, 224, 248))
    # Bottom LED news ticker
    d.rectangle([0, 314, 512, 384], fill=(16, 18, 24))
    d.rectangle([0, 314, 512, 320], fill=(242, 174, 38))
    d.text((18, 332), "▶ 東京天気: 晴れ 21℃  |  渋谷駅前→六本木→新橋", font=F(20), fill=(252, 224, 96))
    # Subtle LED scanlines
    for y in range(0, 384, 4):
        d.line([(0, y), (512, y)], fill=(10, 14, 22), width=1)
    add_grit(im, 3.0, 101).save(os.path.join(OUT, "sb_qfront_screen.png"))

    # 2. SHIBUYA 109 Iconic Red-White Crown Band (512x256)
    im = Image.new("RGB", (512, 256), (236, 234, 228))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 512, 28], fill=(196, 32, 36))
    d.rectangle([0, 228, 512, 256], fill=(196, 32, 36))
    d.text((126, 26), "109", font=F(134), fill=(208, 28, 34))
    d.text((168, 180), "S H I B U Y A", font=F(26), fill=(36, 38, 44))
    add_grit(im, 3.2, 102).save(os.path.join(OUT, "sb_109_crown.png"))

    # 3. Shibuya Center-Gai Neon Arch Banner (512x128)
    im = Image.new("RGB", (512, 128), (18, 36, 86))
    d = ImageDraw.Draw(im)
    d.rectangle([6, 6, 506, 122], outline=(248, 172, 38), width=6)
    d.rectangle([14, 14, 498, 114], outline=(76, 224, 238), width=2)
    d.text((48, 18), "渋谷センター街", font=F(58), fill=(255, 246, 228))
    d.text((124, 86), "SHIBUYA CENTER-GAI", font=F(20), fill=(252, 212, 86))
    add_grit(im, 3.5, 103).save(os.path.join(OUT, "sb_centergai_arch.png"))

    # 4. QFRONT 1F/2F TSUTAYA / COFFEE Fascia (512x128)
    im = Image.new("RGB", (512, 128), (22, 68, 136))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 96, 512, 128], fill=(242, 198, 36))
    d.text((28, 16), "TSUTAYA", font=F(54), fill=(248, 248, 244))
    d.text((314, 28), "BOOK & CAFE", font=F(24), fill=(250, 218, 86))
    d.text((28, 100), "SHIBUYA QFRONT  ·  MUSIC · DVD · CAFE 2F", font=F(18), fill=(22, 42, 84))
    add_grit(im, 3.0, 104).save(os.path.join(OUT, "sb_tsutaya_fascia.png"))


def make_neon_blades_and_gantry():
    # Vertical Neon Blades (160x512)
    blades = [
        ("sb_disc_neon.png",    (238, 192, 26), (206, 30, 34), (24, 20, 16),  ["渋","谷","レ","コ","ー","ド","館"], (206, 26, 32)),
        ("sb_karaoke_neon.png", (28, 18, 48),   (238, 64, 152),(76, 236, 238),["カ","ラ","オ","ケ","渋","谷","館"], (255, 224, 96)),
        ("sb_ramen_neon.png",   (168, 26, 24),  (246, 204, 62),(32, 16, 14),  ["東","京","拉","麺","渋","谷","軒"], (255, 246, 224)),
        ("sb_camera_neon.png",  (20, 62, 138),  (242, 244, 248),(236, 62, 42),["渋","谷","カ","メ","ラ","家","電"], (255, 250, 240)),
    ]
    for idx, (fn, bg, border, accent, chars, fg) in enumerate(blades):
        im = Image.new("RGB", (160, 512), bg)
        d = ImageDraw.Draw(im)
        d.rectangle([5, 5, 155, 507], outline=border, width=6)
        d.rectangle([13, 13, 147, 499], outline=accent, width=3)
        for ci, ch in enumerate(chars):
            d.text((48, 22 + ci * 67), ch, font=F(56), fill=fg)
        # Subtle lower weathering
        arr = np.asarray(im, dtype=np.float32)
        grad = np.linspace(1.0, 0.86, 512)[:, None, None]
        arr = np.clip(arr * grad, 0, 255).astype(np.uint8)
        add_grit(Image.fromarray(arr), 4.2, 110 + idx).save(os.path.join(OUT, fn))

    # Authentic Blue Japanese Overhead Arterial Gantry Sign (512x256)
    im = Image.new("RGB", (512, 256), (20, 82, 158))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 8, 504, 248], radius=12, outline=(242, 244, 246), width=6)
    # Center straight-ahead arrow -> Aoyama-dori / Roppongi (Route 246)
    d.text((152, 20), "青山通り・六本木", font=F(32), fill=(248, 250, 252))
    d.text((158, 60), "Aoyama-dori / Roppongi", font=F(18), fill=(230, 240, 250))
    d.polygon([(256, 94), (232, 128), (246, 128), (246, 226), (266, 226), (266, 128), (280, 128)], fill=(248, 250, 252))
    # Route 246 shield badge!
    d.polygon([(422, 24), (476, 24), (476, 58), (449, 82), (422, 58)], fill=(20, 82, 158), outline=(248, 250, 252), width=3)
    d.text((431, 36), "246", font=F(20), fill=(248, 250, 252))
    # Left branch -> Harajuku / Meiji-dori
    d.text((22, 118), "原宿・明治通り", font=F(22), fill=(248, 250, 252))
    d.text((24, 146), "Harajuku", font=F(16), fill=(224, 236, 248))
    d.polygon([(28, 186), (62, 168), (62, 178), (246, 178), (246, 194), (62, 194), (62, 204)], fill=(248, 250, 252))
    # Right branch -> Shibuya Sta. / Dogenzaka
    d.text((314, 118), "渋谷駅・道玄坂", font=F(22), fill=(248, 250, 252))
    d.text((334, 146), "Shibuya Sta.", font=F(16), fill=(224, 236, 248))
    d.polygon([(484, 186), (450, 168), (450, 178), (266, 178), (266, 194), (450, 194), (450, 204)], fill=(248, 250, 252))
    add_grit(im, 3.0, 120).save(os.path.join(OUT, "sb_gantry_aoyama.png"))

    # Rooftop Billboards (512x256)
    bb1 = Image.new("RGB", (512, 256), (22, 34, 62))
    d = ImageDraw.Draw(bb1)
    d.rectangle([8, 8, 504, 248], outline=(246, 192, 52), width=6)
    d.rectangle([20, 20, 492, 108], fill=(208, 36, 46))
    d.text((42, 32), "SHIBUYA MODE", font=F(52), fill=(255, 250, 242))
    d.text((54, 132), "渋谷ファッションスクエア", font=F(34), fill=(252, 224, 96))
    d.text((92, 188), "TOKYO AUTUMN COLLECTION 2005", font=F(20), fill=(214, 228, 244))
    add_grit(bb1, 3.6, 121).save(os.path.join(OUT, "sb_rooftop_ad_a.png"))

    bb2 = Image.new("RGB", (512, 256), (242, 238, 228))
    d = ImageDraw.Draw(bb2)
    d.rectangle([8, 8, 504, 248], outline=(28, 122, 74), width=8)
    d.rectangle([22, 24, 188, 232], fill=(28, 122, 74))
    d.text((44, 52), "FM", font=F(58), fill=(252, 246, 236))
    d.text((34, 132), "81.3", font=F(54), fill=(252, 224, 72))
    d.text((212, 48), "TOKYO SOUND", font=F(36), fill=(22, 36, 54))
    d.text((212, 110), "渋谷サテライトスタジオ", font=F(26), fill=(36, 98, 66))
    d.text((212, 166), "LIVE FROM SHIBUYA", font=F(22), fill=(198, 48, 38))
    add_grit(bb2, 3.6, 122).save(os.path.join(OUT, "sb_rooftop_ad_b.png"))


def make_toei_stops_trains_and_curtain_wall():
    # 3 Distinct Toei Bus 都01 Stops!
    stops = [
        ("sb_toei_stop_01.png", "渋谷駅前",   "Shibuya Sta."),
        ("sb_toei_stop_02.png", "宮益坂",     "Miyamasuzaka"),
        ("sb_toei_stop_03.png", "渋谷二丁目", "Shibuya 2-chome"),
    ]
    for idx, (fn, ja, en) in enumerate(stops):
        im = Image.new("RGB", (256, 512), (242, 240, 234))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 256, 114], fill=(32, 122, 62))
        d.rectangle([0, 114, 256, 126], fill=(232, 124, 26))
        d.text((16, 14), "都営バス", font=F(26), fill=(248, 248, 240))
        d.text((16, 48), "都01", font=F(44), fill=(252, 224, 76))
        draw_minkuru(d, 198, 64, 34)
        d.text((18, 144), ja, font=F(40), fill=(24, 34, 42))
        d.text((20, 196), en, font=F(20), fill=(52, 74, 86))
        d.rectangle([16, 232, 240, 272], fill=(28, 92, 54))
        d.text((28, 240), "六本木・新橋駅前行", font=F(20), fill=(248, 248, 240))
        # Timetable grid
        d.rectangle([18, 290, 238, 488], fill=(252, 250, 244), outline=(44, 86, 58), width=3)
        for r in range(6):
            yy = 304 + r * 30
            d.line([(20, yy + 24), (236, yy + 24)], fill=(196, 202, 196), width=1)
            d.text((28, yy), f"{7 + r:02d} | 04 12 20 28 36 45 53", font=F(14), fill=(36, 42, 46))
        add_grit(im, 3.0, 130 + idx).save(os.path.join(OUT, fn))

    # JR East E231-500 Yamanote Line Commuter Train Body (512x256)
    im = Image.new("RGB", (512, 256), (192, 198, 204))
    d = ImageDraw.Draw(im)
    # Brushed stainless metallic horizontal bands
    for y in range(256):
        v = 186 + int(12 * math.sin(y * 0.14))
        d.line([(0, y), (512, y)], fill=(v, v + 3, v + 7))
    # Iconic Yamanote Line apple-green upper & belt stripes!
    d.rectangle([0, 16, 512, 34], fill=(124, 186, 46))
    d.rectangle([0, 154, 512, 186], fill=(124, 186, 46))
    d.rectangle([0, 186, 512, 194], fill=(42, 72, 34))
    # 4 pairs of commuter sliding doors + dark passenger windows!
    for dx in (32, 152, 272, 392):
        d.rectangle([dx, 44, dx + 56, 232], fill=(176, 182, 188), outline=(74, 80, 86), width=3)
        d.line([(dx + 28, 44), (dx + 28, 232)], fill=(58, 62, 66), width=2)
        d.rounded_rectangle([dx + 6, 56, dx + 24, 142], radius=3, fill=(32, 42, 52), outline=(22, 26, 30), width=2)
        d.rounded_rectangle([dx + 32, 56, dx + 50, 142], radius=3, fill=(32, 42, 52), outline=(22, 26, 30), width=2)
    for wx in (96, 216, 336):
        d.rounded_rectangle([wx, 54, wx + 48, 140], radius=4, fill=(30, 40, 50), outline=(22, 26, 30), width=2)
    # Side destination LED ("山手線 渋谷・新宿方面")
    d.rectangle([222, 36, 262, 50], fill=(18, 20, 22))
    d.text((225, 37), "山手", font=F(11), fill=(246, 174, 44))
    add_grit(im, 3.0, 140).save(os.path.join(OUT, "sb_yamanote_e231.png"))

    # Hachiko Plaza Tokyu 5000 "Aogaeru" Vintage Green Tramcar (512x256)
    im = Image.new("RGB", (512, 256), (56, 114, 72))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 512, 28], fill=(72, 128, 86))
    d.rectangle([0, 214, 512, 256], fill=(38, 78, 50))
    for wx in range(24, 470, 62):
        d.rounded_rectangle([wx, 48, wx + 48, 134], radius=6, fill=(38, 52, 58), outline=(24, 34, 30), width=3)
        d.line([(wx + 4, 82), (wx + 44, 82)], fill=(196, 202, 198), width=2)
    d.text((196, 158), "東急 5001", font=F(30), fill=(238, 240, 226))
    add_grit(im, 4.5, 141).save(os.path.join(OUT, "sb_aogaeru_5000.png"))

    # High-Rise Shibuya Glass Curtain Wall Texture (512x512 — crisp architectural glazing, varied floor illumination!)
    im = Image.new("RGB", (512, 512), (46, 62, 78))
    d = ImageDraw.Draw(im)
    rng = random.Random(142)
    rows, cols = 8, 8
    cw, ch = 512 // cols, 512 // rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * cw, r * ch
            # Spandrel metal band at bottom of each floor
            d.rectangle([x0, y0 + ch - 18, x0 + cw, y0 + ch], fill=(72, 78, 86))
            # Varied office interior behind blue-grey curtain glass
            st = rng.random()
            if st < 0.28:
                col_g = (178, 166, 136)  # warm lit office / blinds
            elif st < 0.56:
                col_g = (72, 98, 122)    # cool sky reflection
            else:
                col_g = (44, 58, 74)     # deep tinted interior
            d.rectangle([x0 + 3, y0 + 3, x0 + cw - 3, y0 + ch - 20], fill=col_g)
            # Subtle diagonal sky sheen
            d.polygon([(x0 + 6, y0 + 4), (x0 + 22, y0 + 4), (x0 + 10, y0 + ch - 22), (x0 + 4, y0 + ch - 22)],
                      fill=(min(255, col_g[0] + 22), min(255, col_g[1] + 24), min(255, col_g[2] + 26)))
            # Aluminum mullions
            d.rectangle([x0, y0, x0 + cw, y0 + ch], outline=(38, 42, 48), width=3)
    add_grit(im, 3.0, 142).save(os.path.join(OUT, "sb_curtain_glass.png"))


if __name__ == "__main__":
    make_qfront_and_109()
    make_neon_blades_and_gantry()
    make_toei_stops_trains_and_curtain_wall()
    print("SHIBUYA 2005 (ROUTE 都01) TEXTURE PACK GENERATED ->", OUT)
