#!/usr/bin/env python3
"""
Authentic Nagoya Streetscape Texture Generator (Taiko-dori / Omiyacho / Sakae)
==============================================================================
Generates realistic, weathered low-poly PBR & signage textures inspired directly
by real Nagoya Google Street View bus corridors:
  - Nagoya Municipal Bus Stop backlit lightboxes (1 栄, 2 太閤通, 3 大宮町, 4 桜通東)
  - 24h Coin Parking tariff board & angled '24h PARK' / 'P 空' totems
  - Curved corner yellow Tenji tactile paving tiles & Nagoya cast-iron manhole
  - Authentic Japanese road signs (40, No Parking, No Entry, Straight Arrow, One-Way, Intersection Plaques)
  - Showa corner shop signboard, vertical kanji facade blade signs & vending display
  - Scaffolding mesh tarp (養生シート), blue asagao debris net, white mosaic tile,
    terracotta office brick & dusty-rose apartment ceramic tile
"""

import math
import os
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT = os.path.join(REPO, "assets", "scene_nagoya_district", "textures")
os.makedirs(OUT, exist_ok=True)


def find_jp_font(size):
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
        "/usr/share/fonts/truetype/takao-gothic/TakaoPGothic.ttf",
        "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def find_sans_font(size):
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return find_jp_font(size)


def add_subtle_grime(img, seed=1, strength=10):
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            v = rng.randint(-strength, strength)
            p = px[x, y]
            if len(p) == 4:
                px[x, y] = (
                    max(0, min(255, p[0] + v)),
                    max(0, min(255, p[1] + v)),
                    max(0, min(255, p[2] + v)),
                    p[3],
                )
            else:
                px[x, y] = (
                    max(0, min(255, p[0] + v)),
                    max(0, min(255, p[1] + v)),
                    max(0, min(255, p[2] + v)),
                )
    return img


# 1. AUTHENTIC NAGOYA MUNICIPAL BUS STOP LIGHTBOX TOTEMS (Photo 8: 1 大宮町 style!)
def paint_bus_stop_totems():
    stops = [
        ("tex_nagoya_busstop_1.png", "1", ["栄", "広", "小", "路"], "Sakae-Hirokoji"),
        ("tex_nagoya_busstop_2.png", "2", ["太", "閤", "通"],       "Taiko-dori"),
        ("tex_nagoya_busstop_3.png", "3", ["大", "宮", "町"],       "Omiyacho"),
        ("tex_nagoya_busstop_4.png", "4", ["桜", "通", "東"],       "Sakuradori-E"),
    ]
    f_num = find_sans_font(86)
    f_kanji = find_jp_font(54)
    f_rom = find_sans_font(18)
    f_sub = find_jp_font(15)

    for fname, num, chars, romaji in stops:
        im = Image.new("RGB", (256, 512), (242, 240, 234))
        d = ImageDraw.Draw(im)
        # Outer dark weathered brown-steel bezel
        d.rectangle([0, 0, 255, 511], outline=(78, 62, 52), width=12)
        # Bright Nagoya municipal crimson top header with crisp stop number!
        d.rectangle([12, 12, 243, 126], fill=(198, 44, 42))
        d.text((128, 68), num, fill=(248, 248, 246), font=f_num, anchor="mm")
        # Thin municipal sub-header bar
        d.rectangle([12, 128, 243, 156], fill=(236, 234, 228))
        d.line([(12, 156), (243, 156)], fill=(96, 86, 78), width=4)
        d.rectangle([28, 136, 48, 148], fill=(38, 108, 168))
        d.text((138, 142), "名古屋市バス", fill=(45, 48, 52), font=f_sub, anchor="mm")

        # Vertical Kanji Stop Name (main white backlit area!)
        y_start = 185 if len(chars) == 4 else 198
        step = 54 if len(chars) == 4 else 68
        for idx, ch in enumerate(chars):
            d.text((124, y_start + idx * step), ch, fill=(28, 30, 34), font=f_kanji, anchor="mm")
        d.text((128, 400), romaji, fill=(72, 74, 78), font=f_rom, anchor="mm")

        # Bottom parking prohibition notice panel (classic Nagoya City Bus footer!)
        d.line([(12, 420), (243, 420)], fill=(96, 86, 78), width=4)
        d.rectangle([12, 422, 243, 499], fill=(236, 234, 226))
        d.text((128, 446), "バス停前後10mは", fill=(182, 44, 40), font=f_sub, anchor="mm")
        d.text((128, 472), "駐停車禁止です", fill=(42, 44, 48), font=f_sub, anchor="mm")

        add_subtle_grime(im, seed=ord(num), strength=6)
        im.save(os.path.join(OUT, fname))


# 2. 24H COIN PARKING TARIFF BOARD & SIGNAGE (Photo 7: Times-inspired Japanese lot!)
def paint_coin_parking_textures():
    # A) Main yellow/blue rate board (512x512)
    im = Image.new("RGB", (512, 512), (242, 218, 92))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 511, 511], outline=(112, 114, 118), width=10)
    # Top yellow-cream header bar
    d.rectangle([10, 10, 501, 46], fill=(214, 186, 62))
    d.text((68, 28), "24h PARK", fill=(28, 30, 34), font=find_sans_font(22), anchor="mm")
    # Row 1: Max fee (当日24時まで 600円)
    d.rectangle([18, 56, 494, 186], fill=(246, 228, 122), outline=(206, 178, 64), width=3)
    d.rectangle([24, 62, 66, 180], fill=(198, 42, 38))
    f_v = find_jp_font(22)
    for idx, ch in enumerate(["最", "大", "料", "金"]):
        d.text((45, 78 + idx * 28), ch, fill=(250, 248, 244), font=f_v, anchor="mm")
    d.text((146, 102), "当日", fill=(182, 48, 36), font=find_jp_font(28), anchor="mm")
    d.text((146, 142), "24時まで", fill=(182, 48, 36), font=find_jp_font(24), anchor="mm")
    d.text((338, 124), "600", fill=(208, 48, 36), font=find_sans_font(96), anchor="mm")
    d.text((446, 148), "円", fill=(196, 48, 36), font=find_jp_font(34), anchor="mm")

    # Row 2: Base fee (40分 220円)
    d.rectangle([18, 196, 494, 316], fill=(246, 228, 122), outline=(206, 178, 64), width=3)
    d.rectangle([24, 202, 66, 310], fill=(38, 40, 44))
    for idx, ch in enumerate(["基", "本", "料", "金"]):
        d.text((45, 216 + idx * 25), ch, fill=(248, 246, 240), font=find_jp_font(19), anchor="mm")
    d.text((132, 236), "0:00", fill=(36, 38, 42), font=find_sans_font(24), anchor="mm")
    d.text((132, 272), "24:00", fill=(36, 38, 42), font=find_sans_font(24), anchor="mm")
    d.text((236, 256), "40", fill=(28, 30, 34), font=find_sans_font(62), anchor="mm")
    d.text((284, 270), "分", fill=(28, 30, 34), font=find_jp_font(26), anchor="mm")
    d.text((374, 256), "220", fill=(28, 30, 34), font=find_sans_font(66), anchor="mm")
    d.text((456, 270), "円", fill=(28, 30, 34), font=find_jp_font(26), anchor="mm")

    # Bottom white & blue info footer
    d.rectangle([14, 330, 497, 368], fill=(36, 42, 48))
    d.text((256, 349), "精算機にてお支払いください・24時間営業", fill=(240, 238, 232), font=find_jp_font(18), anchor="mm")
    d.rectangle([14, 372, 497, 498], fill=(238, 242, 246), outline=(58, 108, 178), width=8)
    d.rectangle([14, 372, 497, 408], fill=(58, 108, 178))
    d.text((256, 390), "駐車機器案内  NAGOYA COIN PARKING", fill=(246, 248, 250), font=find_jp_font(20), anchor="mm")
    d.text((256, 452), "P  名駅・大宮町パーキング", fill=(44, 58, 82), font=find_jp_font(28), anchor="mm")
    add_subtle_grime(im, seed=17, strength=7)
    im.save(os.path.join(OUT, "tex_coin_parking_board.png"))

    # B) Angled yellow '24h PARK' illuminated box sign (256x256)
    im2 = Image.new("RGB", (256, 256), (238, 206, 72))
    d2 = ImageDraw.Draw(im2)
    d2.rectangle([6, 6, 249, 249], outline=(42, 44, 48), width=10)
    d2.rectangle([16, 16, 239, 76], fill=(32, 36, 44))
    d2.text((128, 46), "24h OPEN", fill=(242, 212, 74), font=find_sans_font(32), anchor="mm")
    d2.text((128, 134), "PARK", fill=(26, 28, 32), font=find_sans_font(70), anchor="mm")
    d2.rectangle([18, 192, 238, 238], fill=(208, 52, 40))
    d2.text((128, 215), "大宮パーキング", fill=(250, 248, 244), font=find_jp_font(24), anchor="mm")
    add_subtle_grime(im2, seed=18, strength=6)
    im2.save(os.path.join(OUT, "tex_coin_parking_sign.png"))

    # C) Dark navy/yellow 'P ← 空' tall lot availability totem (256x256)
    im3 = Image.new("RGB", (256, 256), (34, 42, 56))
    d3 = ImageDraw.Draw(im3)
    d3.rectangle([0, 0, 255, 118], fill=(238, 204, 62))
    d3.text((128, 59), "24h P", fill=(26, 28, 32), font=find_sans_font(62), anchor="mm")
    d3.rectangle([14, 132, 241, 242], fill=(22, 28, 38), outline=(232, 196, 58), width=6)
    d3.text((76, 186), "←", fill=(248, 214, 64), font=find_sans_font(76), anchor="mm")
    d3.text((178, 186), "空", fill=(78, 232, 138), font=find_jp_font(78), anchor="mm")
    im3.save(os.path.join(OUT, "tex_coin_parking_totem.png"))


# 3. YELLOW TACTILE TENJI BLOCKS & NAGOYA CAST-IRON MANHOLE (Photo 6!)
def paint_tenji_and_manhole():
    # A) Tactile yellow Tenji block tile (256x256, 6x6 bumpy warning domes + tile border)
    im = Image.new("RGB", (256, 256), (206, 168, 56))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 255, 255], outline=(146, 118, 42), width=6)
    step = 240 / 6.0
    for iy in range(6):
        for ix in range(6):
            cx = 8 + (ix + 0.5) * step
            cy = 8 + (iy + 0.5) * step
            d.ellipse([cx - 11, cy - 10, cx + 13, cy + 14], fill=(154, 122, 38))
            d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=(226, 188, 72))
            d.ellipse([cx - 7, cy - 7, cx + 3, cy + 3], fill=(240, 206, 98))
    add_subtle_grime(im, seed=21, strength=10)
    im.save(os.path.join(OUT, "tex_tenji_yellow_tile.png"))

    # B) Rusted cast-iron circular Nagoya manhole cover (256x256 RGBA w/ transparent corners!)
    mh = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    dm = ImageDraw.Draw(mh)
    dm.ellipse([6, 6, 249, 249], fill=(92, 74, 64, 255), outline=(58, 46, 40, 255), width=8)
    for r in (104, 82, 56, 30):
        dm.ellipse([128 - r, 128 - r, 128 + r, 128 + r], outline=(124, 98, 82, 255), width=4)
    # Radial cast-iron ribs & square tread bosses (just like Photo 6!)
    for k in range(16):
        ang = k * (2.0 * math.pi / 16.0)
        x0, y0 = 128 + math.cos(ang) * 32, 128 + math.sin(ang) * 32
        x1, y1 = 128 + math.cos(ang) * 108, 128 + math.sin(ang) * 108
        dm.line([(x0, y0), (x1, y1)], fill=(64, 52, 46, 255), width=4)
        xm, ym = 128 + math.cos(ang + 0.19) * 70, 128 + math.sin(ang + 0.19) * 70
        dm.rectangle([xm - 6, ym - 6, xm + 6, ym + 6], fill=(116, 92, 78, 255), outline=(56, 44, 38, 255))
    dm.ellipse([112, 112, 144, 144], fill=(74, 60, 52, 255), outline=(128, 102, 86, 255), width=3)
    add_subtle_grime(mh, seed=22, strength=9)
    mh.save(os.path.join(OUT, "tex_nagoya_manhole.png"))


# 4. JAPANESE ROAD SIGNS & NAGOYA INTERSECTION PLAQUES (Photos 1, 3, 6, 9!)
def paint_road_signs():
    # A) Speed limit 40 (red ring, white face, blue-black '40')
    s40 = Image.new("RGB", (256, 256), (240, 240, 238))
    d = ImageDraw.Draw(s40)
    d.ellipse([6, 6, 249, 249], fill=(242, 242, 240), outline=(196, 38, 36), width=26)
    d.text((128, 128), "40", fill=(24, 54, 112), font=find_sans_font(108), anchor="mm")
    s40.save(os.path.join(OUT, "tex_sign_speed40.png"))

    # B) No Parking / Stopping (blue disc, red ring & diagonal cross — Photos 1 & 9)
    snp = Image.new("RGB", (256, 256), (26, 86, 168))
    d = ImageDraw.Draw(snp)
    d.ellipse([6, 6, 249, 249], fill=(26, 86, 168), outline=(198, 38, 36), width=26)
    d.line([(48, 48), (208, 208)], fill=(198, 38, 36), width=24)
    d.line([(208, 48), (48, 208)], fill=(198, 38, 36), width=24)
    snp.save(os.path.join(OUT, "tex_sign_nopark.png"))

    # C) No Entry (solid crimson disc + white horizontal bar — Photo 3)
    sne = Image.new("RGB", (256, 256), (196, 36, 34))
    d = ImageDraw.Draw(sne)
    d.ellipse([6, 6, 249, 249], fill=(196, 36, 34), outline=(240, 240, 238), width=8)
    d.rectangle([40, 102, 216, 154], fill=(244, 244, 242))
    sne.save(os.path.join(OUT, "tex_sign_noentry.png"))

    # D) Blue Mandatory Straight Arrow (Photo 1)
    sup = Image.new("RGB", (256, 256), (26, 94, 178))
    d = ImageDraw.Draw(sup)
    d.ellipse([6, 6, 249, 249], fill=(26, 94, 178), outline=(242, 244, 246), width=10)
    d.polygon([(128, 38), (186, 114), (150, 114), (150, 216), (106, 216), (106, 114), (70, 114)], fill=(246, 248, 250))
    sup.save(os.path.join(OUT, "tex_sign_arrow_up.png"))

    # E) Blue Rectangular One-Way Arrow (Photo 6)
    sow = Image.new("RGB", (256, 128), (26, 94, 178))
    d = ImageDraw.Draw(sow)
    d.rectangle([4, 4, 251, 123], fill=(26, 94, 178), outline=(242, 244, 246), width=6)
    d.polygon([(36, 64), (112, 24), (112, 46), (218, 46), (218, 82), (112, 82), (112, 104)], fill=(246, 248, 250))
    sow.save(os.path.join(OUT, "tex_sign_oneway.png"))

    # F) Nagoya White-with-Blue-Border Intersection Name Plaques (Photo 1!)
    plaques = [
        ("tex_sign_int_taiko.png", "太 閤 通", "Taiko-dori"),
        ("tex_sign_int_omiya.png", "大 宮 町", "Omiyacho"),
        ("tex_sign_int_sakae.png", "桜 通 東", "Sakuradori-E"),
    ]
    for fn, jp, en in plaques:
        pl = Image.new("RGB", (512, 144), (242, 244, 246))
        d = ImageDraw.Draw(pl)
        d.rectangle([6, 6, 505, 137], outline=(28, 86, 166), width=10)
        d.text((256, 54), jp, fill=(24, 62, 128), font=find_jp_font(56), anchor="mm")
        d.text((256, 108), en, fill=(32, 74, 138), font=find_sans_font(28), anchor="mm")
        add_subtle_grime(pl, seed=hash(fn) & 255, strength=5)
        pl.save(os.path.join(OUT, fn))


# 5. SHOWA SHOP SIGNBOARD, VERTICAL BLADE SIGNS & VENDING FRONT (Photos 1, 2, 3, 9!)
def paint_commercial_signage():
    # A) Bold Red/Orange Showa corner snack shop fascia (Photo 3: おやつ・饅頭 太閤堂)
    sh = Image.new("RGB", (512, 128), (186, 64, 46))
    d = ImageDraw.Draw(sh)
    d.rectangle([4, 4, 507, 123], outline=(238, 212, 142), width=6)
    d.rectangle([14, 14, 152, 114], fill=(224, 162, 54))
    d.text((83, 64), "太閤堂", fill=(168, 36, 28), font=find_jp_font(38), anchor="mm")
    d.text((328, 52), "おやつ・饅頭", fill=(250, 244, 232), font=find_jp_font(46), anchor="mm")
    d.text((328, 98), "TAIKO-DO TRADITIONAL SWEETS", fill=(244, 224, 186), font=find_sans_font(16), anchor="mm")
    add_subtle_grime(sh, seed=31, strength=8)
    sh.save(os.path.join(OUT, "tex_shop_manju_sign.png"))

    # B) Vertical Japanese Building Blade Signs (Photos 1, 2, 9)
    blades = [
        ("tex_blade_izakaya.png", (34, 42, 52),   (244, 240, 230), ["四", "季", "酒", "房", "珈琲"]),
        ("tex_blade_clinic.png",  (238, 242, 246),(26, 78, 152),   ["大", "宮", "歯", "科", "医院"]),
        ("tex_blade_fudosan.png", (28, 92, 146),  (248, 246, 238), ["名", "駅", "不", "動", "産"]),
    ]
    f_b = find_jp_font(62)
    f_b2 = find_jp_font(34)
    for fn, bg, fg, chars in blades:
        bl = Image.new("RGB", (128, 512), bg)
        d = ImageDraw.Draw(bl)
        d.rectangle([4, 4, 123, 507], outline=fg, width=5)
        for idx, ch in enumerate(chars):
            fnt = f_b if len(ch) == 1 else f_b2
            d.text((64, 62 + idx * 96), ch, fill=fg, font=fnt, anchor="mm")
        add_subtle_grime(bl, seed=hash(fn) & 255, strength=6)
        bl.save(os.path.join(OUT, fn))

    # C) Realistic Japanese Drink Vending Machine Display (256x512)
    vm = Image.new("RGB", (256, 512), (236, 238, 240))
    d = ImageDraw.Draw(vm)
    d.rectangle([10, 14, 245, 290], fill=(242, 246, 250), outline=(80, 86, 94), width=5)
    # 3 Illuminated rows of canned coffee, green tea, water & soda!
    can_cols = [
        (42, 118, 58), (192, 46, 42), (42, 112, 186), (134, 82, 42),
        (218, 166, 46), (52, 138, 86), (186, 52, 46), (48, 92, 158),
    ]
    for row in range(3):
        ry = 34 + row * 82
        d.rectangle([16, ry + 54, 239, ry + 72], fill=(214, 218, 224))
        for col in range(8):
            cx = 22 + col * 27
            cc = can_cols[(col + row * 3) % len(can_cols)]
            d.rectangle([cx, ry + 8, cx + 20, ry + 52], fill=cc, outline=(46, 48, 52), width=1)
            d.rectangle([cx + 2, ry + 20, cx + 18, ry + 32], fill=(244, 244, 240))
            # Blue/Red Cold/Hot badge strip!
            badge = (42, 118, 206) if row < 2 else (206, 56, 44)
            d.rectangle([cx, ry + 56, cx + 20, ry + 68], fill=badge)
    # Center control strip + pickup flap
    d.rectangle([16, 308, 140, 356], fill=(38, 128, 72))
    d.text((78, 332), "つめた〜い", fill=(248, 248, 246), font=find_jp_font(20), anchor="mm")
    d.rectangle([164, 308, 240, 366], fill=(58, 62, 68))
    d.rectangle([24, 392, 232, 476], fill=(36, 40, 44), outline=(124, 128, 134), width=4)
    vm.save(os.path.join(OUT, "tex_vending_front.png"))

    # D) Crisp Japanese Glazed Double-Door Entrance Interior (Offices, Mansions, Clinics — 512x512!)
    dr = Image.new("RGB", (512, 512), (46, 54, 62))
    d = ImageDraw.Draw(dr)
    # Warm lit recessed lobby interior visible through glass!
    for y in range(512):
        t = y / 511.0
        r = int(112 * (1 - t) + 52 * t)
        g = int(106 * (1 - t) + 56 * t)
        b = int(96 * (1 - t) + 60 * t)
        d.line([(0, y), (511, y)], fill=(r, g, b))
    # Subtle warm ceiling downlights & interior hallway door/elevator silhouette
    d.rectangle([168, 128, 344, 460], fill=(78, 76, 72), outline=(42, 44, 48), width=4)
    d.rectangle([200, 180, 312, 456], fill=(64, 68, 74))
    d.ellipse([104, 34, 152, 56], fill=(246, 232, 192))
    d.ellipse([360, 34, 408, 56], fill=(246, 232, 192))
    # Subtle diagonal sky reflection streaks across the glass panes
    d.polygon([(30, 80), (140, 80), (60, 420), (10, 420)], fill=(134, 148, 162))
    d.polygon([(290, 90), (370, 90), (310, 380), (260, 380)], fill=(126, 140, 154))
    # Crisp dark aluminum double-door perimeter, transom, center seam & bottom kickplate!
    d.rectangle([0, 0, 511, 511], outline=(38, 42, 46), width=18)
    d.rectangle([0, 108, 511, 126], fill=(42, 46, 52))   # Transom bar
    d.rectangle([248, 108, 264, 511], fill=(34, 38, 42)) # Center meeting stile
    d.rectangle([0, 466, 511, 511], fill=(48, 52, 58))   # Bottom aluminum kickplate
    # Automatic door black sensor box + white safety eye-level decal stripe + brushed steel handles!
    d.rectangle([196, 110, 316, 128], fill=(22, 24, 26))
    d.rectangle([18, 294, 246, 306], fill=(214, 218, 222))
    d.rectangle([266, 294, 494, 306], fill=(214, 218, 222))
    d.rectangle([222, 250, 236, 358], fill=(196, 200, 206), outline=(56, 60, 64), width=2)
    d.rectangle([276, 250, 290, 358], fill=(196, 200, 206), outline=(56, 60, 64), width=2)
    d.text((132, 276), "自動ドア", fill=(238, 240, 242), font=find_jp_font(22), anchor="mm")
    d.text((380, 276), "AUTOMATIC", fill=(238, 240, 242), font=find_sans_font(18), anchor="mm")
    dr.save(os.path.join(OUT, "tex_door_lobby_interior.png"))

    # E) Authentic Japanese Konbini Storefront w/ Central Automatic Glass Doors, Shelves & Coolers (1024x256!)
    kb = Image.new("RGB", (1024, 256), (228, 234, 238))
    d = ImageDraw.Draw(kb)
    # Bright fluorescent white interior ceiling & warm shelving aisles
    d.rectangle([0, 0, 1023, 56], fill=(242, 248, 252))
    for lx in range(64, 1000, 148):
        d.rectangle([lx, 12, lx + 86, 24], fill=(255, 255, 252))
    # Left & Right magazine racks + brightly lit drink/snack shelves behind the glass!
    for sx in (24, 178, 690, 846):
        d.rectangle([sx, 72, sx + 136, 236], fill=(186, 192, 198), outline=(92, 98, 106), width=3)
        for ry in (84, 122, 160, 198):
            d.rectangle([sx + 6, ry, sx + 130, ry + 28], fill=(232, 234, 236))
            for bx in range(sx + 10, sx + 124, 18):
                cc = can_cols[(bx + ry) % len(can_cols)]
                d.rectangle([bx, ry + 4, bx + 13, ry + 26], fill=cc)
    # Center Automatic Double Sliding Glass Entrance Doors (X = 360..664) — unmistakable Konbini entry!
    d.rectangle([360, 22, 664, 255], fill=(198, 214, 224), outline=(44, 48, 54), width=10)
    d.rectangle([370, 56, 654, 246], fill=(168, 184, 194))
    # Visible checkout counter & aisles deep inside through the entrance doors
    d.rectangle([420, 148, 604, 236], fill=(224, 216, 196), outline=(120, 112, 98), width=3)
    d.rectangle([450, 118, 574, 148], fill=(62, 148, 92))
    # Automatic sliding door frame, center split, green/blue Konbini safety stripe & 'OPEN 24h' badge!
    d.rectangle([360, 56, 664, 68], fill=(44, 48, 54))
    d.rectangle([506, 56, 518, 255], fill=(38, 42, 48))
    d.rectangle([368, 152, 656, 162], fill=(42, 148, 86))
    d.rectangle([368, 162, 656, 170], fill=(38, 118, 196))
    d.text((438, 134), "いらっしゃいませ", fill=(32, 52, 72), font=find_jp_font(18), anchor="mm")
    d.text((586, 134), "24H OPEN", fill=(32, 52, 72), font=find_sans_font(20), anchor="mm")
    # Dark aluminum window mullions & bottom concrete sill across full storefront
    for mx in (0, 172, 356, 668, 842, 1014):
        d.rectangle([mx, 0, mx + 10, 255], fill=(42, 46, 52))
    d.rectangle([0, 0, 1023, 12], fill=(42, 46, 52))
    d.rectangle([0, 240, 356, 255], fill=(64, 68, 74))
    d.rectangle([668, 240, 1023, 255], fill=(64, 68, 74))
    kb.save(os.path.join(OUT, "tex_konbini_storefront.png"))


# 6. ARCHITECTURAL FACADES & CONSTRUCTION WRAPS (Photos 1, 3, 4, 6!)
def paint_architectural_textures():
    rng = random.Random(42)

    # A) Scaffolding Mesh Sheet (養生シート, 512x512 — Photo 4!)
    sc = Image.new("RGB", (512, 512), (222, 224, 226))
    d = ImageDraw.Draw(sc)
    # Subtle scaffolding pipe shadows behind tarp + vertical/horizontal panel seams & grommets!
    for x in range(0, 512, 128):
        d.line([(x, 0), (x, 511)], fill=(184, 188, 194), width=4)
        for y in range(16, 512, 32):
            d.ellipse([x + 4, y - 3, x + 10, y + 3], fill=(142, 146, 152))
    for y in range(0, 512, 128):
        d.line([(0, y), (511, y)], fill=(180, 184, 190), width=4)
        d.line([(0, y + 4), (511, y + 4)], fill=(238, 240, 242), width=2)
    # Faint diagonal fabric tension creases
    for i in range(12):
        x0 = rng.randint(0, 511)
        y0 = rng.randint(0, 511)
        d.line([(x0, y0), (x0 + rng.randint(-90, 90), y0 + rng.randint(40, 140))], fill=(210, 213, 218), width=3)
    sc = sc.filter(ImageFilter.GaussianBlur(radius=0.6))
    add_subtle_grime(sc, seed=44, strength=6)
    sc.save(os.path.join(OUT, "tex_scaffolding_mesh.png"))

    # B) Blue Asagao Falling-Debris Safety Canopy Net (Photo 4!)
    asg = Image.new("RGB", (256, 256), (34, 68, 156))
    d = ImageDraw.Draw(asg)
    for x in range(0, 256, 8):
        d.line([(x, 0), (x, 255)], fill=(24, 52, 128), width=1)
    for y in range(0, 256, 8):
        d.line([(0, y), (255, y)], fill=(48, 86, 178), width=1)
    for x in range(0, 256, 64):
        d.rectangle([x, 0, x + 6, 255], fill=(182, 188, 196))
    d.rectangle([0, 0, 255, 8], fill=(192, 196, 202))
    d.rectangle([0, 247, 255, 255], fill=(192, 196, 202))
    asg.save(os.path.join(OUT, "tex_asagao_blue_net.png"))

    # C) White Glossy Stacked Japanese Mosaic Tile (Photo 6!)
    wt = Image.new("RGB", (512, 512), (218, 218, 214))
    d = ImageDraw.Draw(wt)
    tw, th = 32, 16
    for r in range(512 // th):
        off = (tw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // tw + 1):
            x0, y0 = c * tw + off, r * th
            v = rng.randint(-7, 7)
            d.rectangle([x0 + 1, y0 + 1, x0 + tw - 2, y0 + th - 2], fill=(222 + v, 222 + v, 218 + v))
    add_subtle_grime(wt, seed=46, strength=5)
    wt.save(os.path.join(OUT, "tex_white_mosaic_tile.png"))

    # D) Terracotta Red-Brown Downtown Nagoya Office Brick/Tile (Photo 1!)
    tb = Image.new("RGB", (512, 512), (118, 76, 62))
    d = ImageDraw.Draw(tb)
    tw, th = 64, 24
    for r in range(512 // th + 1):
        off = (tw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // tw + 2):
            x0, y0 = c * tw + off, r * th
            v = rng.randint(-12, 10)
            d.rectangle([x0 + 2, y0 + 2, x0 + tw - 2, y0 + th - 2], fill=(138 + v, 86 + v // 2, 68 + v // 2))
    add_subtle_grime(tb, seed=47, strength=8)
    tb.save(os.path.join(OUT, "tex_terracotta_brick.png"))

    # E) Dusty-Rose Japanese Apartment Ceramic Tile (Photo 3!)
    rt = Image.new("RGB", (512, 512), (138, 114, 106))
    d = ImageDraw.Draw(rt)
    tw, th = 48, 20
    for r in range(512 // th + 1):
        for c in range(512 // tw + 1):
            x0, y0 = c * tw, r * th
            v = rng.randint(-9, 9)
            d.rectangle([x0 + 2, y0 + 2, x0 + tw - 2, y0 + th - 2], fill=(154 + v, 124 + v, 114 + v))
    add_subtle_grime(rt, seed=48, strength=7)
    rt.save(os.path.join(OUT, "tex_rose_tile.png"))

    # F) Blue/White Diagonal Striped Construction Safety Pole (Photo 4!)
    sp = Image.new("RGB", (128, 256), (242, 244, 246))
    d = ImageDraw.Draw(sp)
    for y in range(-128, 384, 48):
        d.polygon([(0, y), (128, y + 64), (128, y + 88), (0, y + 24)], fill=(32, 92, 186))
    sp.save(os.path.join(OUT, "tex_safety_stripe_blue.png"))

    # G) Multi-Band Black/Yellow Japanese Utility Pole Warning Sleeve (Photo 3!)
    pw = Image.new("RGB", (128, 256), (218, 178, 42))
    d = ImageDraw.Draw(pw)
    for y in range(0, 256, 36):
        d.rectangle([0, y, 127, y + 17], fill=(28, 30, 32))
    pw.save(os.path.join(OUT, "tex_pole_warn_stripes.png"))


# 7. ICONIC SAKAE THEMED IZAKAYA, ZAKKYO-BIRU SIGNAGE & NOBORI FLAGS!
def paint_sakae_themed_textures():
    # A) Rooftop Gyoza Izakaya Billboard (512x256: 肉汁製作所 餃子のかっちゃん)
    im = Image.new("RGB", (512, 256), (240, 238, 232))
    d = ImageDraw.Draw(im)
    d.ellipse([186, 16, 326, 156], fill=(196, 38, 34))
    d.ellipse([204, 34, 308, 138], fill=(240, 238, 232))
    d.text((256, 86), "肉汁", fill=(196, 38, 34), font=find_jp_font(44), anchor="mm")
    d.text((256, 202), "餃子のかっちゃん", fill=(28, 30, 34), font=find_jp_font(54), anchor="mm")
    add_subtle_grime(im, seed=61, strength=6)
    im.save(os.path.join(OUT, "tex_izakaya_roof_billboard.png"))

    # B) Giant Upper Banner (512x320: 大衆酒場 栄住吉店 安い！旨い！)
    bn = Image.new("RGB", (512, 320), (244, 240, 230))
    d = ImageDraw.Draw(bn)
    d.rectangle([6, 6, 505, 313], outline=(192, 42, 36), width=8)
    d.rectangle([14, 14, 376, 108], fill=(246, 212, 62))
    d.text((195, 62), "大衆酒場", fill=(198, 36, 32), font=find_jp_font(68), anchor="mm")
    d.rectangle([386, 14, 496, 238], fill=(242, 238, 228), outline=(42, 46, 52), width=4)
    for idx, ch in enumerate(["栄", "住", "吉", "店"]):
        d.text((441, 46 + idx * 52), ch, fill=(32, 36, 42), font=find_jp_font(40), anchor="mm")
    # Cheerful beer mug graphic block + menu callouts
    d.rectangle([118, 122, 364, 236], fill=(248, 246, 240), outline=(46, 50, 56), width=4)
    d.rectangle([136, 144, 206, 222], fill=(238, 186, 44), outline=(42, 44, 48), width=4)
    d.rectangle([136, 134, 206, 152], fill=(252, 250, 246), outline=(42, 44, 48), width=3)
    d.text((171, 186), "99", fill=(196, 36, 32), font=find_sans_font(34), anchor="mm")
    d.text((286, 162), "安っマ!!", fill=(32, 36, 42), font=find_jp_font(34), anchor="mm")
    d.text((286, 206), "名物餃子199", fill=(196, 38, 34), font=find_jp_font(24), anchor="mm")
    # Red menu tabs on left + bottom red strip
    for ry, txt in [(132, "唐揚げ"), (166, "もつ煮"), (200, "焼き鳥")]:
        d.rectangle([18, ry, 108, ry + 28], fill=(196, 42, 36))
        d.text((63, ry + 14), txt, fill=(250, 248, 242), font=find_jp_font(18), anchor="mm")
    d.rectangle([14, 248, 496, 306], fill=(198, 42, 36))
    d.text((256, 277), "宴会最大80名様・個室あり・飲み放題", fill=(250, 246, 234), font=find_jp_font(24), anchor="mm")
    add_subtle_grime(bn, seed=62, strength=6)
    bn.save(os.path.join(OUT, "tex_izakaya_upper_banner.png"))

    # C) Lower Bright Yellow/Red Marquee Sign (512x160: ハイボール99円 / 生ビール299円)
    mq = Image.new("RGB", (512, 160), (242, 208, 48))
    d = ImageDraw.Draw(mq)
    d.rectangle([4, 4, 507, 155], outline=(32, 34, 38), width=10)
    d.rectangle([176, 14, 336, 146], fill=(246, 242, 232))
    d.text((92, 42), "ハイボール", fill=(28, 30, 34), font=find_jp_font(28), anchor="mm")
    d.text((92, 106), "99円", fill=(198, 32, 28), font=find_jp_font(54), anchor="mm")
    d.ellipse([222, 24, 290, 92], fill=(196, 38, 34))
    d.text((256, 58), "餃子", fill=(250, 248, 242), font=find_jp_font(26), anchor="mm")
    d.text((256, 120), "かっちゃん", fill=(28, 30, 34), font=find_jp_font(24), anchor="mm")
    d.text((422, 42), "生ビール", fill=(28, 30, 34), font=find_jp_font(28), anchor="mm")
    d.text((422, 106), "299円", fill=(198, 32, 28), font=find_jp_font(50), anchor="mm")
    mq.save(os.path.join(OUT, "tex_izakaya_marquee.png"))

    # D) White Izakaya Cloth Noren Curtain (512x160)
    nr = Image.new("RGB", (512, 160), (238, 236, 228))
    d = ImageDraw.Draw(nr)
    d.ellipse([48, 26, 156, 134], fill=(196, 40, 34))
    d.text((102, 80), "肉汁", fill=(246, 244, 238), font=find_jp_font(34), anchor="mm")
    d.text((336, 82), "餃子のかっちゃん", fill=(28, 30, 34), font=find_jp_font(44), anchor="mm")
    add_subtle_grime(nr, seed=64, strength=5)
    nr.save(os.path.join(OUT, "tex_izakaya_noren.png"))

    # E) Zakkyo-Biru Wooden Menu Fuda Wall + Red Corner Sign (512x256: 立呑み 大黒 — Photo 4!)
    zk = Image.new("RGB", (512, 256), (34, 30, 28))
    d = ImageDraw.Draw(zk)
    # Top row of wooden vertical menu plaques (メニュー札!)
    fuda_words = ["生ビール", "もつ焼", "ハツ", "タン", "レバー", "つくね", "唐揚げ", "ハイボール", "ホッピー", "サワー", "枝豆", "どて煮"]
    for idx, wtxt in enumerate(fuda_words):
        fx = 8 + idx * 41
        d.rectangle([fx, 8, fx + 35, 118], fill=(224, 214, 194), outline=(48, 42, 36), width=2)
        for ci, ch in enumerate(wtxt[:3]):
            d.text((fx + 17, 26 + ci * 30), ch, fill=(28, 26, 24), font=find_jp_font(22), anchor="mm")
    # Bottom right crimson pillar sign 大黒 + warm food menu showcase
    d.rectangle([12, 130, 336, 244], fill=(196, 152, 86), outline=(42, 34, 28), width=4)
    d.text((174, 168), "名物 焼きとん・串カツ", fill=(42, 24, 18), font=find_jp_font(28), anchor="mm")
    d.text((174, 212), "立呑み 栄・大黒  OPEN", fill=(168, 28, 24), font=find_jp_font(24), anchor="mm")
    d.rectangle([348, 128, 502, 248], fill=(186, 36, 32), outline=(238, 224, 186), width=4)
    d.text((425, 188), "大黒", fill=(250, 246, 236), font=find_jp_font(62), anchor="mm")
    add_subtle_grime(zk, seed=65, strength=6)
    zk.save(os.path.join(OUT, "tex_zakkyo_izakaya_menu.png"))

    # F) Zakkyo-Biru Red Window Tenant Sticker (256x256: 24時間営業 なごみや — Photo 4!)
    rw = Image.new("RGB", (256, 256), (188, 38, 34))
    d = ImageDraw.Draw(rw)
    d.rectangle([0, 0, 255, 255], outline=(42, 46, 52), width=12)
    d.line([(128, 12), (128, 244)], fill=(42, 46, 52), width=8)
    for idx, ch in enumerate(["な", "ご", "み", "や"]):
        d.text((70, 48 + idx * 52), ch, fill=(250, 248, 244), font=find_jp_font(42), anchor="mm")
    for idx, ch in enumerate(["24", "時", "間", "営", "業"]):
        d.text((188, 42 + idx * 42), ch, fill=(250, 236, 178), font=find_jp_font(32), anchor="mm")
    rw.save(os.path.join(OUT, "tex_zakkyo_red_window.png"))

    # G) Tall Japanese Roadside Nobori Cloth Flags (128x384 — Photo 3!)
    flags = [
        ("tex_nobori_yellow.png", (238, 206, 46), (26, 28, 32),   (198, 42, 34), ["名", "物", "ラ", "ン", "チ"]),
        ("tex_nobori_red.png",    (196, 42, 36),  (250, 248, 242),(242, 208, 48),["営", "業", "中", "歓", "迎"]),
    ]
    for fn, bg, fg, acc, chars in flags:
        fl = Image.new("RGB", (128, 384), bg)
        d = ImageDraw.Draw(fl)
        d.rectangle([0, 0, 127, 46], fill=acc)
        d.rectangle([0, 348, 127, 383], fill=acc)
        for idx, ch in enumerate(chars):
            d.text((64, 78 + idx * 58), ch, fill=fg, font=find_jp_font(48), anchor="mm")
        add_subtle_grime(fl, seed=hash(fn) & 255, strength=6)
        fl.save(os.path.join(OUT, fn))


if __name__ == "__main__":
    paint_bus_stop_totems()
    paint_coin_parking_textures()
    paint_tenji_and_manhole()
    paint_road_signs()
    paint_commercial_signage()
    paint_architectural_textures()
    paint_sakae_themed_textures()
    print(f"AUTHENTIC NAGOYA TEXTURES GENERATED -> {OUT}")
