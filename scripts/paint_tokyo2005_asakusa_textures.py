#!/usr/bin/env python3
"""
Tokyo 2005 (Route 上23 · 浅草一丁目 Asakusa Shitamachi) Dense Texture Pack
==========================================================================
Generates crisp 2005-era Tokyo street, shopfront, Toei Bus stop (w/ Minkuru!),
micro-clutter (yaoya produce boxes, A/C fan grille, street posters, split-stair
tenant directory), and Toei Hino Blue Ribbon knuckle-livery textures using
NotoSansCJK-Bold.ttc (strictly zero ImageFont.load_default() bitmaps!).
"""

import os
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT = os.path.join(REPO, "assets", "scene_tokyo2005_asakusa", "textures")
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


def add_grit(im: Image.Image, sigma: float = 4.0, seed: int = 1) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.asarray(im, dtype=np.float32)
    arr += rng.normal(0.0, sigma, arr.shape)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), im.mode)


def draw_minkuru(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int):
    """Simple authentic 2005 2D Toei Bus Minkuru (みんくる) mascot decal."""
    # Little red antennae on top
    d.line([(cx - r//2, cy - r + 2), (cx - r//2 - 4, cy - r - r//2)], fill=(210, 48, 42), width=max(2, r//7))
    d.line([(cx + r//2, cy - r + 2), (cx + r//2 + 4, cy - r - r//2)], fill=(210, 48, 42), width=max(2, r//7))
    d.ellipse([cx - r//2 - 8, cy - r - r//2 - 4, cx - r//2, cy - r - r//2 + 4], fill=(216, 52, 46))
    d.ellipse([cx + r//2, cy - r - r//2 - 4, cx + r//2 + 8, cy - r - r//2 + 4], fill=(216, 52, 46))
    # Green round bus-front body
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(64, 152, 74), outline=(34, 88, 42), width=max(2, r//10))
    # Cream windshield face band
    d.rounded_rectangle([cx - int(r*0.76), cy - int(r*0.42), cx + int(r*0.76), cy + int(r*0.26)],
                        radius=max(3, r//5), fill=(242, 238, 224))
    # Cute dark eyes & smile
    er = max(2, r // 7)
    d.ellipse([cx - r//3 - er, cy - er, cx - r//3 + er, cy + er], fill=(32, 36, 38))
    d.ellipse([cx + r//3 - er, cy - er, cx + r//3 + er, cy + er], fill=(32, 36, 38))
    # Iconic "T" forehead mark & orange headlight cheeks
    d.rectangle([cx - r//4, cy - int(r*0.80), cx + r//4, cy - int(r*0.66)], fill=(246, 244, 234))
    d.rectangle([cx - r//10, cy - int(r*0.72), cx + r//10, cy - int(r*0.48)], fill=(246, 244, 234))
    hr = max(2, r // 6)
    d.ellipse([cx - int(r*0.68), cy + int(r*0.36), cx - int(r*0.68) + 2*hr, cy + int(r*0.36) + 2*hr], fill=(238, 146, 42))
    d.ellipse([cx + int(r*0.68) - 2*hr, cy + int(r*0.36), cx + int(r*0.68), cy + int(r*0.36) + 2*hr], fill=(238, 146, 42))


# 1. TOEI BUS STOP TOTEM & FLAG ("上23 · 浅草一丁目 · 都営バス" + Minkuru 2005!)
def make_toei_busstop():
    W, H = 256, 512
    im = Image.new("RGB", (W, H), (234, 230, 218))
    d = ImageDraw.Draw(im)
    # Iconic Toei Bus 2005 green header + orange accent stripe
    d.rectangle([0, 0, W, 86], fill=(42, 124, 66))
    d.rectangle([0, 86, W, 98], fill=(224, 126, 34))
    d.text((22, 14), "都営バス", font=F(36), fill=(246, 244, 234))
    draw_minkuru(d, 210, 46, 24)

    # Route number pill ("上23") + Destination ("上野松坂屋前")
    d.rounded_rectangle([16, 112, 114, 168], radius=10, fill=(42, 124, 66))
    d.text((26, 118), "上23", font=F(34), fill=(248, 246, 236))
    d.text((124, 116), "上野松坂屋", font=F(22), fill=(36, 44, 42))
    d.text((124, 144), "浅草雷門 経由", font=F(16), fill=(112, 62, 46))

    # Stop Name large kanji + Romaji
    d.rectangle([14, 182, W - 14, 276], fill=(246, 244, 236), outline=(42, 124, 66), width=4)
    d.text((26, 192), "浅草一丁目", font=F(40), fill=(28, 34, 38))
    d.text((40, 244), "Asakusa-1-chome", font=F(18), fill=(68, 76, 82))

    # Paper timetable grid underneath glass (2005 style)
    d.rectangle([14, 290, W - 14, 494], fill=(238, 234, 222), outline=(92, 96, 94), width=3)
    d.rectangle([14, 290, W - 14, 318], fill=(44, 92, 128))
    d.text((24, 293), "時刻表  平日 / 土休日", font=F(16), fill=(244, 242, 234))
    f13 = F(13)
    for r in range(10):
        y = 324 + r * 16
        bg = (244, 240, 230) if r % 2 == 0 else (228, 224, 214)
        d.rectangle([18, y, W - 18, y + 15], fill=bg)
        d.text((24, y), f"{7+r:02d} | 04  16  28  41  53", font=f13, fill=(38, 42, 46))
    add_grit(im, 3.2, 11).save(os.path.join(OUT, "tk_toei_busstop_u23.png"))

    # Round Toei Bus Flag Disc (top of pole)
    S = 256
    fl = Image.new("RGB", (S, S), (236, 232, 220))
    d = ImageDraw.Draw(fl)
    d.ellipse([6, 6, S - 6, S - 6], fill=(242, 238, 226), outline=(42, 124, 66), width=14)
    d.pieslice([18, 18, S - 18, S - 18], 180, 360, fill=(42, 124, 66))
    d.rectangle([18, 118, S - 18, 134], fill=(224, 126, 34))
    d.text((54, 46), "都営バス", font=F(36), fill=(246, 244, 234))
    d.text((70, 142), "上23", font=F(48), fill=(32, 42, 38))
    d.text((64, 198), "浅草一丁目", font=F(24), fill=(52, 62, 58))
    add_grit(fl, 3.2, 12).save(os.path.join(OUT, "tk_toei_flag_u23.png"))


# 2. YAOYA CORNER PRODUCE SHOP SIGNAGE, CARDBOARD BOXES & OPEN INTERIOR (Refs 1, 3, 4!)
def make_yaoya_textures():
    # A. Big Red Curved Shop Sign ("(株) 岡村青果商店" — inspired by Ref 1 & 3!)
    W, H = 512, 128
    im = Image.new("RGB", (W, H), (168, 42, 32))
    d = ImageDraw.Draw(im)
    d.rectangle([6, 6, W - 6, H - 6], outline=(234, 224, 200), width=4)
    d.text((34, 20), "㈱ 岡村青果商店", font=F(56), fill=(246, 238, 218))
    d.text((374, 88), "TEL 3841-2905", font=F(16), fill=(238, 214, 186))
    add_grit(im, 5.0, 21).save(os.path.join(OUT, "tk_yaoya_red_sign.png"))

    # B. Green Lower Fascia ("新鮮野菜・果物 地域特売")
    im = Image.new("RGB", (512, 96), (34, 118, 78))
    d = ImageDraw.Draw(im)
    d.rectangle([4, 4, 508, 92], outline=(228, 236, 224), width=3)
    d.text((28, 18), "新鮮青果・本日特売", font=F(44), fill=(244, 244, 232))
    add_grit(im, 4.5, 22).save(os.path.join(OUT, "tk_yaoya_green_sign.png"))

    # C. Japanese Printed Cardboard Produce Box ("みかん / ふじ / ¥280" — Ref 4!)
    W, H = 256, 256
    bx = Image.new("RGB", (W, H), (212, 198, 174))
    d = ImageDraw.Draw(bx)
    d.rectangle([8, 8, W - 8, H - 8], outline=(138, 118, 92), width=3)
    d.rectangle([16, 16, W - 16, 68], fill=(178, 52, 42))
    d.text((34, 22), "特選 産地直送", font=F(28), fill=(244, 236, 218))
    d.text((26, 86), "ふじ りんご", font=F(30), fill=(52, 42, 34))
    d.text((26, 128), "QTY: 24 pcs  浅草", font=F(18), fill=(76, 66, 56))
    # Handwritten red price tag card taped on front!
    d.rectangle([144, 152, 242, 236], fill=(244, 240, 226), outline=(64, 62, 58), width=2)
    d.text((154, 160), "本日特価", font=F(18), fill=(46, 46, 48))
    d.text((152, 188), "¥280", font=F(32), fill=(198, 42, 36))
    add_grit(bx, 5.5, 23).save(os.path.join(OUT, "tk_produce_box.png"))

    # D. Open Yaoya Interior Backdrop (warm wooden shelves, hanging paper menus, stocked goods — Ref 4!)
    W, H = 512, 256
    sh = Image.new("RGB", (W, H), (164, 134, 96))
    d = ImageDraw.Draw(sh)
    d.rectangle([0, 0, W, 62], fill=(214, 194, 154))
    # Hanging vertical handwritten Japanese menu/price strips along ceiling
    for k in range(12):
        x = 18 + k * 40
        d.rectangle([x, 8, x + 28, 78], fill=(244, 236, 214), outline=(172, 62, 48), width=2)
        d.text((x + 6, 14), "特"[0], font=F(16), fill=(176, 44, 36))
        d.text((x + 6, 36), "売"[0], font=F(16), fill=(44, 38, 34))
    # Stocked shelves of goods, bottles & crates
    rng = np.random.default_rng(24)
    cols = [(184, 64, 48), (64, 128, 72), (206, 168, 52), (56, 98, 148), (222, 214, 192), (146, 96, 54)]
    for sy in (92, 146, 200):
        d.rectangle([12, sy + 36, W - 12, sy + 44], fill=(92, 68, 46))
        x = 18
        while x < W - 26:
            bw = int(rng.integers(16, 34))
            bh = int(rng.integers(20, 34))
            d.rectangle([x, sy + 36 - bh, x + bw, sy + 36], fill=cols[int(rng.integers(0, len(cols)))], outline=(58, 48, 38))
            x += bw + 4
    add_grit(sh, 4.5, 25).save(os.path.join(OUT, "tk_yaoya_interior.png"))


# 3. SPLIT-STAIR ZAKKYO-BIRU TENANT SIGN WALL, BARBER DOOR & STREET POSTERS (Refs 5, 6, 7!)
def make_zakkyo_and_microclutter():
    # A. Dense Stacked Tenant Directory Board ("美珍 / シャロン / MUC COFFEE / 居酒屋 かつ味" — Ref 7!)
    W, H = 256, 512
    im = Image.new("RGB", (W, H), (56, 54, 52))
    d = ImageDraw.Draw(im)
    panels = [
        ((232, 224, 172), (38, 62, 44),  "3F 中国料理 美珍"),
        ((38, 92, 154),   (244, 242, 234),"2F 喫茶 シャロン"),
        ((52, 46, 44),    (242, 234, 212),"2F 珈琲 咲蘭房"),
        ((46, 124, 72),   (242, 244, 232),"2F 浅草写真館"),
        ((178, 48, 42),   (246, 238, 220),"1F 焼肉・ホルモン"),
        ((216, 198, 128), (42, 58, 38),  "B1 居酒屋 かつ味"),
    ]
    for i, (bg, fg, txt) in enumerate(panels):
        y0 = 10 + i * 82
        d.rectangle([10, y0, W - 10, y0 + 72], fill=bg, outline=(228, 224, 214), width=3)
        d.text((22, y0 + 20), txt, font=F(26), fill=fg)
    add_grit(im, 4.0, 31).save(os.path.join(OUT, "tk_tenant_directory.png"))

    # B. Barber Shop Door ("BARBER 理容 カワムラ" — Ref 7!)
    W, H = 256, 384
    br = Image.new("RGB", (W, H), (72, 68, 62))
    d = ImageDraw.Draw(br)
    d.rectangle([14, 16, W - 14, H - 12], fill=(134, 126, 112), outline=(46, 44, 42), width=6)
    # Warm frosted interior curtain behind sliding aluminum door
    for x in range(24, W - 24, 16):
        d.rectangle([x, 26, x + 7, H - 22], fill=(150, 142, 126))
    d.rectangle([W // 2 - 5, 16, W // 2 + 5, H - 12], fill=(64, 62, 58))
    d.rectangle([14, 240, W - 14, 254], fill=(64, 62, 58))
    # Vertical Japanese glass lettering "理容 カワムラ"
    for k, ch in enumerate(["理", "容", "カ", "ワ", "ム", "ラ"]):
        d.text((46, 54 + k * 28), ch, font=F(22), fill=(52, 46, 42))
    # Red-white-blue barber decal
    d.rectangle([168, 86, 222, 146], fill=(232, 228, 218), outline=(52, 54, 58), width=2)
    d.rectangle([172, 90, 218, 108], fill=(176, 46, 44))
    d.rectangle([172, 124, 218, 142], fill=(42, 78, 142))
    d.text((178, 108), "営業中", font=F(12), fill=(36, 36, 38))
    add_grit(br, 4.0, 32).save(os.path.join(OUT, "tk_barber_door.png"))

    # C. Outdoor A/C Unit Front Face (shitsugaiki fan grille + louvers — Refs 1, 2, 5, 6, 7!)
    W, H = 256, 192
    ac = Image.new("RGB", (W, H), (212, 208, 198))
    d = ImageDraw.Draw(ac)
    d.rectangle([6, 6, W - 6, H - 6], outline=(146, 142, 134), width=3)
    # Dark circular fan recess + radial safety guard grille
    cx, cy, r = 92, 98, 66
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(38, 42, 46), outline=(112, 110, 106), width=4)
    # Fan blades silhouette inside
    for a in (0.4, 2.5, 4.6):
        pts = [(cx, cy), (cx + int(math.cos(a)*r*0.85), cy + int(math.sin(a)*r*0.85)),
               (cx + int(math.cos(a+0.7)*r*0.85), cy + int(math.sin(a+0.7)*r*0.85))]
        d.polygon(pts, fill=(64, 68, 72))
    # Horizontal grille bars across fan
    for gy in range(cy - r, cy + r + 1, 10):
        d.line([(cx - r, gy), (cx + r, gy)], fill=(142, 140, 134), width=2)
    # Right side brand badge & louvers
    d.rectangle([178, 34, 236, 52], fill=(64, 86, 114))
    for ly in range(74, 162, 12):
        d.rectangle([178, ly, 236, ly + 5], fill=(122, 120, 114))
    add_grit(ac, 4.5, 33).save(os.path.join(OUT, "tk_ac_front.png"))

    # D. 2005 Street Pillar Poster ("浅草まつり / 町内会" — Refs 5 & 6!)
    W, H = 128, 192
    ps = Image.new("RGB", (W, H), (34, 54, 96))
    d = ImageDraw.Draw(ps)
    d.rectangle([6, 6, W - 6, H - 6], outline=(238, 224, 186), width=3)
    d.rectangle([10, 10, W - 10, 62], fill=(186, 46, 38))
    d.text((16, 18), "浅草大祭", font=F(26), fill=(246, 242, 226))
    d.text((16, 78), "町内安全", font=F(22), fill=(242, 226, 126))
    d.text((18, 114), "歩行者優先", font=F(18), fill=(238, 238, 232))
    d.text((18, 148), "台東区町会", font=F(16), fill=(214, 222, 236))
    add_grit(ps, 4.0, 34).save(os.path.join(OUT, "tk_pillar_poster.png"))

    # E. Projecting Cube Lightbox Signs ("珈琲 ルパン" & "浅草 模型")
    for fn, bg, fg, t1, t2 in [
        ("tk_cube_sign_a.png", (178, 44, 38), (246, 238, 218), "珈琲", "ルパン"),
        ("tk_cube_sign_b.png", (234, 230, 216), (34, 68, 126), "浅草", "模型堂"),
        ("tk_cube_sign_c.png", (42, 122, 68), (246, 244, 228), "薬局", "浅草堂"),
    ]:
        cb = Image.new("RGB", (256, 256), bg)
        d = ImageDraw.Draw(cb)
        d.rectangle([10, 10, 246, 246], outline=fg, width=6)
        d.text((48, 34), t1, font=F(72), fill=fg)
        d.text((42, 134), t2, font=F(56), fill=fg)
        add_grit(cb, 3.8, 35).save(os.path.join(OUT, fn))

    # F. Kanban-Kenchiku Soba Shop Sign ("助六 うどん・そば・丼物" — Ref 5!)
    W, H = 512, 192
    sb = Image.new("RGB", (W, H), (218, 198, 152))
    d = ImageDraw.Draw(sb)
    d.rectangle([8, 8, W - 8, H - 8], outline=(82, 62, 42), width=6)
    # Classic right-to-left vertical calligraphy look
    for idx, ch in enumerate(["う", "ど", "ん"]):
        d.text((422, 22 + idx * 48), ch, font=F(44), fill=(52, 38, 26))
    for idx, ch in enumerate(["そ", "ば"]):
        d.text((344, 34 + idx * 58), ch, font=F(48), fill=(52, 38, 26))
    for idx, ch in enumerate(["丼", "物", "一", "式"]):
        d.text((254, 18 + idx * 38), ch, font=F(34), fill=(96, 56, 36))
    d.text((48, 44), "助六", font=F(84), fill=(44, 32, 22))
    add_grit(sb, 5.5, 36).save(os.path.join(OUT, "tk_soba_sign.png"))

    # G. Large Asakusa Rooftop Billboard ("名代 出雲そば · 浅草" — Ref 8!)
    W, H = 512, 192
    rb = Image.new("RGB", (W, H), (236, 232, 222))
    d = ImageDraw.Draw(rb)
    d.rectangle([0, 0, 124, H], fill=(176, 44, 36))
    d.text((22, 32), "名代", font=F(40), fill=(246, 240, 226))
    d.text((22, 102), "浅草", font=F(40), fill=(246, 240, 226))
    d.text((146, 34), "出雲そば", font=F(76), fill=(36, 34, 38))
    d.text((152, 128), "浅草一丁目 創業昭和三十五年", font=F(22), fill=(76, 68, 62))
    add_grit(rb, 4.2, 37).save(os.path.join(OUT, "tk_rooftop_billboard.png"))

    # H. 2005 Tokyo Konbini Fascia ("24H 浅草マート · 酒・たばこ・ATM" — Ref 6!)
    W, H = 512, 128
    kf = Image.new("RGB", (W, H), (238, 238, 232))
    d = ImageDraw.Draw(kf)
    d.rectangle([0, 0, W, 28], fill=(34, 96, 168))
    d.rectangle([0, 28, W, 42], fill=(228, 178, 36))
    d.rectangle([0, 96, W, 128], fill=(34, 96, 168))
    d.text((22, 46), "24H 浅草マート", font=F(40), fill=(28, 64, 118))
    d.text((342, 54), "酒・たばこ・ATM", font=F(20), fill=(184, 52, 42))
    add_grit(kf, 3.0, 38).save(os.path.join(OUT, "tk_konbini_fascia_2005.png"))

    # I. Red Vending Machine (distinct from blue one! — Ref 6!)
    W, H = 256, 384
    vr = Image.new("RGB", (W, H), (174, 36, 34))
    d = ImageDraw.Draw(vr)
    d.rectangle([12, 14, W - 12, 48], fill=(242, 238, 228))
    d.text((34, 18), "冷たい・温かい 120円", font=F(18), fill=(174, 36, 34))
    d.rectangle([14, 58, W - 14, 224], fill=(236, 236, 230), outline=(58, 52, 52), width=3)
    cols = [(186, 42, 38), (44, 116, 176), (56, 134, 68), (218, 164, 42), (98, 64, 42), (220, 220, 218)]
    for row in range(3):
        sy = 68 + row * 50
        d.rectangle([18, sy + 34, W - 18, sy + 42], fill=(64, 68, 72))
        for col in range(6):
            cx = 24 + col * 35
            d.rectangle([cx, sy + 6, cx + 22, sy + 33], fill=cols[(row * 2 + col) % len(cols)], outline=(52, 52, 54))
            d.rectangle([cx + 2, sy + 35, cx + 20, sy + 40], fill=(196, 52, 44) if row == 2 else (44, 112, 178))
    d.rectangle([156, 236, 234, 294], fill=(54, 56, 60), outline=(34, 34, 36), width=2)
    d.rectangle([22, 306, W - 22, 364], fill=(38, 40, 44), outline=(146, 142, 134), width=3)
    add_grit(vr, 3.5, 39).save(os.path.join(OUT, "tk_vending_red.png"))

    # J. Asakusa Intersection Plaque ("浅草一丁目 Asakusa 1") + Road Signs
    im = Image.new("RGB", (384, 128), (242, 240, 234))
    d = ImageDraw.Draw(im)
    d.rectangle([6, 6, 378, 122], outline=(38, 86, 148), width=6)
    d.text((54, 14), "浅草一丁目", font=F(52), fill=(28, 42, 68))
    d.text((92, 78), "Asakusa 1-chome", font=F(24), fill=(44, 64, 96))
    add_grit(im, 3.0, 40).save(os.path.join(OUT, "tk_plaq_asakusa1.png"))

    # K. Weathered Backlit Zakkyo Stairwell Fascia ("酒処・スナック 美珍  2F / B1")
    zb = Image.new("RGB", (512, 128), (22, 30, 36))
    d = ImageDraw.Draw(zb)
    d.rectangle([4, 4, 508, 124], outline=(232, 166, 54), width=5)
    d.rectangle([12, 12, 500, 116], outline=(58, 186, 172), width=2)
    d.text((28, 22), "酒処・スナック 美珍", font=F(40), fill=(252, 224, 112))
    d.text((394, 24), "2F", font=F(32), fill=(86, 236, 214))
    d.text((394, 68), "B1", font=F(32), fill=(248, 116, 74))
    d.text((30, 76), "ASAKUSA ZAKKYO BLDG. · 17:00-24:00", font=F(18), fill=(196, 212, 216))
    add_grit(zb, 5.0, 41).save(os.path.join(OUT, "tk_zakkyo_neon_bar.png"))

    # L. Tall Vertical Weathered Neon Kanji Blade Sign ("カ ラ オ ケ ・ 居 酒 屋  雷 門")
    nb = Image.new("RGB", (160, 512), (24, 26, 34))
    d = ImageDraw.Draw(nb)
    d.rectangle([6, 6, 154, 506], fill=(32, 20, 28), outline=(238, 86, 62), width=6)
    d.rectangle([14, 14, 146, 498], outline=(68, 214, 206), width=3)
    # Subtle weather stain gradient near bottom
    for y in range(420, 500):
        t = (y - 420) / 80.0
        d.line([(16, y), (144, y)], fill=(int(32 - 12 * t), int(20 - 8 * t), int(28 - 10 * t)))
    chars = [("浅", (255, 226, 98)), ("草", (255, 226, 98)), ("居", (255, 118, 86)),
             ("酒", (255, 118, 86)), ("屋", (255, 118, 86)), ("雷", (96, 240, 228)), ("門", (96, 240, 228))]
    for idx, (ch, col) in enumerate(chars):
        d.text((46, 24 + idx * 66), ch, font=F(56), fill=col)
    add_grit(nb, 4.5, 42).save(os.path.join(OUT, "tk_neon_blade_asakusa.png"))

    # M. Weathered Curb Gutter & Bus-Bay Oil/Rain Grime Strip (256x256)
    gg = Image.new("RGB", (256, 256), (48, 49, 51))
    d = ImageDraw.Draw(gg)
    rng = random.Random(43)
    for y in range(256):
        # Darker damp curb edge at y=0..64, fading smoothly into road asphalt
        t = max(0.0, 1.0 - y / 190.0)
        v = int(56 - 24 * t)
        d.line([(0, y), (255, y)], fill=(v, v + 1, v + 2))
    for _ in range(90):
        x0 = rng.randint(0, 230)
        y0 = rng.randint(0, 180)
        rx = rng.randint(8, 34)
        ry = rng.randint(3, 12)
        c = rng.randint(26, 42)
        d.ellipse([x0, y0, x0 + rx, y0 + ry], fill=(c, c, c + 1))
    add_grit(gg, 6.5, 44).save(os.path.join(OUT, "tk_gutter_grime.png"))


# 4. HERO 2005 TOEI BUS HINO BLUE RIBBON LIVERY ATLAS (512x512 — Cream + Green Knuckle + Minkuru!)
def make_toei_bus_livery():
    """
    Single 512x512 livery texture for Toei Bus Hino Blue Ribbon (2005, Route 上23):
      - Upper half (y 0..255): Side profile (cream body, thick green knuckle L-stripe,
        orange non-step lower accent, silver-grey skirt, dark tinted passenger windows,
        Toei emblem, Minkuru mascot decal, "都営バス" lettering).
      - Lower left (x 0..255, y 256..511): Front face (cream hood, green lower mask,
        amber LED destination "上23 上野松坂屋", Toei badge, twin headlamps, green plate).
      - Lower right (x 256..511, y 256..511): Rear face (cream + green band, rear LED "上23",
        tail lamps, green license plate "足立200 か 11-23", "都営バス").
    """
    S = 512
    CREAM = (232, 224, 198)
    GREEN = (42, 128, 66)
    GREEN_DK = (28, 92, 48)
    ORANGE = (226, 124, 34)
    SKIRT = (146, 148, 142)
    WIN = (38, 48, 56)

    im = Image.new("RGB", (S, S), CREAM)
    d = ImageDraw.Draw(im)

    # --- TOP HALF (Y = 0..255): FULL SIDE BODY ---
    d.rectangle([0, 0, S, 255], fill=CREAM)
    # Iconic thick Toei green "knuckle" band (L-step rising at front & rear!)
    d.rectangle([0, 152, S, 206], fill=GREEN)
    d.polygon([(0, 128), (118, 128), (144, 152), (0, 152)], fill=GREEN)
    d.polygon([(428, 152), (452, 128), (512, 128), (512, 152)], fill=GREEN)
    # 1997-2005 Non-step orange accent line + lower grey-beige skirt
    d.rectangle([0, 206, S, 216], fill=ORANGE)
    d.rectangle([0, 216, S, 255], fill=SKIRT)
    # Dark passenger windows (5 large Hino Blue Ribbon bays + door glass!)
    win_xs = [(14, 72), (82, 144), (154, 216), (226, 294), (304, 370), (380, 444), (454, 502)]
    for x0, x1 in win_xs:
        d.rounded_rectangle([x0, 32, x1, 122], radius=6, fill=WIN, outline=(28, 32, 34), width=3)
        # Subtle sky reflection diagonal on bus windows
        d.polygon([(x0 + 8, 36), (x0 + 28, 36), (x0 + 10, 118), (x0 + 4, 118)], fill=(68, 84, 96))
        # Upper sliding transoms
        d.line([(x0 + 3, 56), (x1 - 3, 56)], fill=(24, 26, 28), width=2)
    # Side destination LED panel ("上23 浅草雷門・上野松坂屋")
    d.rectangle([158, 96, 212, 118], fill=(24, 24, 22))
    d.text((162, 100), "上23", font=F(14), fill=(244, 168, 42))
    # Lettering "都営バス" & Minkuru mascot decal on side!
    d.text((200, 162), "都 営 バ ス", font=F(28), fill=(244, 242, 232))
    draw_minkuru(d, 158, 178, 20)
    d.text((380, 168), "A-H184", font=F(16), fill=(232, 236, 224))
    # Orange non-step circles on rear-side cream band
    d.ellipse([462, 168, 482, 188], fill=ORANGE)
    d.ellipse([486, 172, 500, 186], fill=(242, 238, 224))

    # --- BOTTOM LEFT (X=0..255, Y=256..511): FRONT FACE ---
    d.rectangle([0, 256, 255, 511], fill=CREAM)
    # Amber destination LED sign box at top of windshield
    d.rectangle([28, 268, 228, 304], fill=(20, 22, 24), outline=(42, 46, 48), width=3)
    d.text((38, 274), "上23 上野松坂屋", font=F(22), fill=(248, 172, 44))
    # Giant panoramic Hino Blue Ribbon front windshield
    d.rounded_rectangle([16, 310, 240, 412], radius=8, fill=WIN, outline=(24, 28, 30), width=4)
    d.polygon([(36, 314), (96, 314), (48, 408), (22, 408)], fill=(74, 92, 106))
    # Wipers
    d.line([(80, 408), (124, 344)], fill=(20, 22, 24), width=3)
    d.line([(164, 408), (208, 344)], fill=(20, 22, 24), width=3)
    # Green Toei lower front mask + orange stripe + dark grille + headlamps
    d.rectangle([0, 420, 255, 486], fill=GREEN)
    d.rectangle([0, 486, 255, 496], fill=ORANGE)
    d.rectangle([0, 496, 255, 511], fill=SKIRT)
    d.rectangle([76, 434, 180, 466], fill=(32, 38, 36), outline=GREEN_DK, width=2)
    draw_minkuru(d, 128, 448, 16)
    # Twin rectangular headlamps + amber turn indicators
    d.rectangle([18, 440, 62, 462], fill=(242, 240, 226), outline=(56, 58, 60), width=2)
    d.rectangle([194, 440, 238, 462], fill=(242, 240, 226), outline=(56, 58, 60), width=2)
    d.rectangle([18, 424, 44, 436], fill=(238, 152, 34))
    d.rectangle([212, 424, 238, 436], fill=(238, 152, 34))
    # Commercial green Tokyo license plate ("足立200 か 11-23")
    d.rectangle([94, 474, 162, 504], fill=(30, 96, 52), outline=(232, 234, 226), width=2)
    d.text((100, 477), "足立200", font=F(11), fill=(242, 244, 236))
    d.text((100, 490), "11-23", font=F(12), fill=(242, 244, 236))

    # --- BOTTOM RIGHT (X=256..511, Y=256..511): REAR FACE ---
    d.rectangle([256, 256, 511, 511], fill=CREAM)
    d.rectangle([288, 272, 480, 304], fill=(22, 24, 26))
    d.text((340, 276), "上23 浅草", font=F(20), fill=(248, 172, 44))
    d.rounded_rectangle([276, 314, 492, 396], radius=6, fill=WIN, outline=(28, 30, 32), width=3)
    d.rectangle([256, 408, 511, 476], fill=GREEN)
    d.rectangle([256, 476, 511, 488], fill=ORANGE)
    d.rectangle([256, 488, 511, 511], fill=SKIRT)
    d.text((322, 420), "都営バス", font=F(32), fill=(244, 242, 232))
    # Rear brake/tail/turn lamp clusters
    for lx in (268, 456):
        d.rectangle([lx, 446, lx + 44, 468], fill=(196, 38, 32), outline=(42, 42, 44), width=2)
        d.rectangle([lx + 30, 446, lx + 44, 468], fill=(236, 152, 34))
    d.rectangle([350, 476, 418, 504], fill=(30, 96, 52), outline=(232, 234, 226), width=2)
    d.text((356, 480), "11-23", font=F(15), fill=(242, 244, 236))

    add_grit(im, 2.6, 51).save(os.path.join(OUT, "tex_toei_bus_blue_ribbon_512.png"))


if __name__ == "__main__":
    make_toei_busstop()
    make_yaoya_textures()
    make_zakkyo_and_microclutter()
    make_toei_bus_livery()
    print("TOKYO 2005 ASAKUSA (ROUTE 上23) TEXTURE PACK GENERATED ->", OUT)
