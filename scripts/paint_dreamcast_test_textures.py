#!/usr/bin/env python3
"""
Dreamcast / Shenmue (Yokosuka Daylight, 1999) Diffuse-First Texture Pack
========================================================================
Generates crisp 256x256 and 512x512 baked-detail diffuse textures inspired by
SEGA AM2's Shenmue (Sakuragaoka / Dobuita Street) in bright, airy Japanese
daylight (not dark/gloomy, zero wet PBR plastic sheen):

  - Sun-bleached Showa mortar plaster w/ subtle eaves shadow & rain streaks
  - Weathered horizontal Japanese cedar clapboard (shitami-ita) w/ plank seams
  - Corrugated galvanized tin siding (totan) w/ light rust bleed near seams
  - Silver-grey ibushi-kawara roof tiles w/ warm sun-dust variation
  - Concrete block garden wall (burokku-bei) w/ mossy base & mortar lines
  - Sun-bleached warm-grey Japanese asphalt & concrete sidewalk slabs
  - Shenmue-style daylight sky-reflection sliding glass windows & shopfront doors
  - Faded crimson-cream striped canvas awning (hisashi)
  - Authentic Yokosuka/Nagoya Bus Stop sign, paper timetable, address plate & vending machine
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT = os.path.join(REPO, "assets", "scene_dreamcast_test", "textures")
os.makedirs(OUT, exist_ok=True)

FONT_CANDIDATES = [
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
]


def get_font(size: int):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def save_rgb(name: str, arr: np.ndarray):
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    im.save(os.path.join(OUT, name))


def seamless_fbm(size: int, octaves, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    wsum = 0.0
    for freq, weight in octaves:
        grid = rng.standard_normal((freq, freq)).astype(np.float32)
        im = Image.fromarray(grid, mode="F").resize((size, size), Image.Resampling.BICUBIC)
        acc += np.asarray(im, dtype=np.float32) * weight
        wsum += weight
    acc /= max(wsum, 1e-6)
    acc = (acc - acc.mean()) / (acc.std() + 1e-6)
    return acc


def rain_streaks(size: int, seed: int, count: int = 24) -> np.ndarray:
    rng = np.random.default_rng(seed)
    st = np.zeros((size, size), dtype=np.float32)
    for _ in range(count):
        cx = int(rng.integers(0, size))
        w = int(rng.integers(3, 12))
        y0 = int(rng.integers(0, size // 3))
        length = int(rng.integers(size // 4, int(size * 0.78)))
        amp = float(rng.uniform(0.35, 0.95))
        for dy in range(length):
            yy = (y0 + dy) % size
            falloff = (1.0 - dy / float(length)) ** 1.35
            for dx in range(-w, w + 1):
                xx = (cx + dx) % size
                wx = math.exp(-0.5 * (dx / max(1.0, w * 0.42)) ** 2)
                st[yy, xx] = max(st[yy, xx], amp * falloff * wx)
    return np.clip(st, 0.0, 1.0)


# 1. SUN-BLEACHED SHOWA MORTAR PLASTER (warm cream-ivory w/ delicate lime grit & subtle rain patina)
def make_dc_mortar_plaster():
    S = 512
    rng = np.random.default_rng(11)
    n1 = seamless_fbm(S, [(4, 0.45), (12, 0.35), (32, 0.20)], 11)
    n2 = seamless_fbm(S, [(48, 0.6), (96, 0.4)], 12)
    grain = rng.normal(0.0, 4.8, (S, S, 1)).astype(np.float32)
    st = rain_streaks(S, 13, count=22)

    # Warm bright daylight Showa cream-sand (airy & nostalgic, never dark muddy grey!)
    base = np.array([224.0, 214.0, 194.0], dtype=np.float32)
    img = np.broadcast_to(base, (S, S, 3)).copy()
    img += n1[:, :, None] * 11.0 + n2[:, :, None] * 6.0 + grain

    # Subtle vertical trowel/joint lines every 128px + soft eaves-drip patina
    for x0 in range(0, S, 128):
        img[:, x0:x0 + 2, :] *= 0.88
    patina = np.array([154.0, 144.0, 124.0], dtype=np.float32)
    a = (st * 0.34)[:, :, None]
    img = img * (1.0 - a) + patina * a
    save_rgb("dc_plaster_cream.png", img)


# 2. WEATHERED JAPANESE CEDAR CLAPBOARD (shitami-ita — classic Shenmue 2F warm-brown weathered wood)
def make_dc_cedar_clapboard():
    S = 512
    rng = np.random.default_rng(21)
    mottle = seamless_fbm(S, [(4, 0.5), (14, 0.5)], 21)
    st = rain_streaks(S, 22, count=20)
    # Horizontal wood fibers stretched along X
    fiber_grid = rng.standard_normal((S, 24)).astype(np.float32)
    fibers = np.asarray(Image.fromarray(fiber_grid, mode="F").resize((S, S), Image.Resampling.BICUBIC))
    grain = rng.normal(0.0, 3.5, (S, S, 1)).astype(np.float32)

    base = np.array([116.0, 92.0, 74.0], dtype=np.float32)
    img = np.broadcast_to(base, (S, S, 3)).copy()
    img += fibers[:, :, None] * 9.0 + mottle[:, :, None] * 8.0 + grain

    # 16 horizontal overlapping boards (32px each -> divides 512 cleanly!)
    bh = 32
    for r in range(S // bh):
        y0 = r * bh
        # Slight sun-bleach variation per cedar board
        lum = rng.uniform(-9.0, 9.0)
        warm = rng.uniform(-3.0, 3.0)
        img[y0:y0 + bh, :, :] += np.array([lum + warm, lum, lum - warm], dtype=np.float32)
        # Crisp overlap shadow under each clapboard lip (baked Dreamcast shadow!)
        img[y0:y0 + 4, :, :] *= 0.52
        img[y0 + 4:y0 + 7, :, :] *= 0.80
        # Sun-bleached top bevel highlight
        img[y0 + bh - 3:y0 + bh, :, :] *= 1.08

    # Vertical battens every 128px (classic Japanese shitami-ita vertical strips!)
    for x0 in range(0, S, 128):
        img[:, x0:x0 + 8, :] *= 0.82
        img[:, x0 + 8:x0 + 11, :] *= 0.60  # cast shadow beside batten!

    # Subtle grey-silver sun-weathered rain wash
    wash = np.array([138.0, 130.0, 122.0], dtype=np.float32)
    a = (st * 0.24)[:, :, None]
    img = img * (1.0 - a) + wash * a
    save_rgb("dc_cedar_clapboard.png", img)


# 3. CORRUGATED GALVANIZED TIN SIDING (totan — classic Yokosuka/Dobuita back/side wall w/ light rust)
def make_dc_corrugated_tin():
    S = 512
    rng = np.random.default_rng(31)
    mottle = seamless_fbm(S, [(4, 0.5), (16, 0.5)], 31)
    st = rain_streaks(S, 32, count=26)
    grain = rng.normal(0.0, 3.2, (S, S, 1)).astype(np.float32)

    # Vertical sinusoidal corrugation ribs (32 ribs across 512px -> 16px period)
    xs = np.arange(S, dtype=np.float32)
    rib = np.sin(xs * (2.0 * math.pi / 16.0))
    # Baked Dreamcast directional shading on ribs (bright sun side + cool shadow trough)
    rib_shade = 1.0 + rib * 0.16

    base = np.array([162.0, 168.0, 174.0], dtype=np.float32)
    img = np.broadcast_to(base, (S, S, 3)).copy() * rib_shade[None, :, None]
    img += mottle[:, :, None] * 10.0 + grain

    # Horizontal lap seam halfway down w/ faint rust bleed!
    for y0 in (0, 256):
        img[y0:y0 + 3, :, :] *= 0.58
        for dy in range(3, 30):
            f = math.exp(-dy / 10.0) * 0.36
            rust = np.array([148.0, 96.0, 68.0], dtype=np.float32)
            img[y0 + dy, :, :] = img[y0 + dy, :, :] * (1.0 - f) + rust * f

    # Light weathered zinc-rust streaks
    rust_col = np.array([142.0, 102.0, 78.0], dtype=np.float32)
    a = (st * 0.28)[:, :, None]
    img = img * (1.0 - a) + rust_col * a
    save_rgb("dc_corrugated_tin.png", img)


# 4. IBUSHI-KAWARA ROOF TILES (silver-slate Japanese clay tiles w/ baked curved highlights)
def make_dc_kawara_roof():
    S = 512
    rng = np.random.default_rng(41)
    mottle = seamless_fbm(S, [(6, 0.5), (18, 0.5)], 41)
    grain = rng.normal(0.0, 3.0, (S, S, 1)).astype(np.float32)

    # 16 columns x 16 rows of curved Japanese kawara tiles (32x32px)
    xs = np.arange(S, dtype=np.float32)
    ys = np.arange(S, dtype=np.float32)
    wave_x = np.cos((xs % 32.0) * (2.0 * math.pi / 32.0))
    row_y = (ys % 32.0) / 32.0

    base = np.array([86.0, 92.0, 100.0], dtype=np.float32)
    img = np.broadcast_to(base, (S, S, 3)).copy()
    # Baked cylindrical sheen across each tile flute + horizontal overlap shadow!
    img *= (0.96 + 0.18 * wave_x[None, :, None])
    img *= (0.76 + 0.30 * row_y[:, None, None])

    for r in range(16):
        y0 = r * 32
        img[y0:y0 + 3, :, :] *= 0.48
        for c in range(16):
            x0 = c * 32
            img[y0:y0 + 32, x0:x0 + 32, :] += rng.uniform(-7.0, 7.0)
            img[y0:y0 + 32, x0:x0 + 2, :] *= 0.65

    img += mottle[:, :, None] * 7.0 + grain
    save_rgb("dc_kawara_roof.png", img)


# 5. CONCRETE BLOCK WALL (burokku-bei — iconic Japanese residential perimeter wall w/ mossy base)
def make_dc_block_wall():
    S = 512
    rng = np.random.default_rng(51)
    mottle = seamless_fbm(S, [(4, 0.45), (14, 0.35), (36, 0.20)], 51)
    grain = rng.normal(0.0, 5.5, (S, S, 1)).astype(np.float32)

    img = np.full((S, S, 3), [132.0, 130.0, 124.0], dtype=np.float32)  # mortar
    # 8 cols x 16 rows concrete blocks (64x32px)
    bw, bh = 64, 32
    for r in range(16):
        y0 = r * bh
        off = 32 if r % 2 == 1 else 0
        for c in range(8):
            lum = rng.uniform(-8.0, 8.0)
            col = np.array([178.0 + lum, 175.0 + lum, 168.0 + lum], dtype=np.float32)
            x0 = (c * bw + off) % S
            for dy in range(2, bh - 1):
                for dx in range(2, bw - 1):
                    img[y0 + dy, (x0 + dx) % S, :] = col

    img += mottle[:, :, None] * 12.0 + grain
    # Subtle warm green-brown damp moss tint along very bottom (y > 410)
    ys = np.arange(S, dtype=np.float32)[:, None]
    moss_m = np.clip((ys - 390.0) / 122.0, 0.0, 1.0) ** 1.6 * (0.45 + 0.35 * np.clip(mottle, -1, 1))
    moss_col = np.array([112.0, 118.0, 96.0], dtype=np.float32)
    img = img * (1.0 - moss_m[:, :, None] * 0.55) + moss_col * (moss_m[:, :, None] * 0.55)
    save_rgb("dc_block_wall.png", img)


# 6. SUN-BLEACHED DAYLIGHT ASPHALT & SIDEWALK SLABS (bright warm-grey Shenmue Yokosuka street!)
def make_dc_ground_textures():
    S = 512
    rng = np.random.default_rng(61)
    n1 = seamless_fbm(S, [(4, 0.4), (16, 0.35), (48, 0.25)], 61)
    speck = rng.normal(0.0, 8.5, (S, S, 1)).astype(np.float32)

    # Sun-bleached daylight Japanese asphalt (lighter warm-grey than dark wet asphalt!)
    asp = np.broadcast_to(np.array([124.0, 124.0, 122.0], dtype=np.float32), (S, S, 3)).copy()
    asp += n1[:, :, None] * 10.0 + speck
    # Subtle mineral aggregate pebbles
    peb = rng.random((S, S))
    asp[peb > 0.965] += 22.0
    asp[peb < 0.030] -= 20.0
    save_rgb("dc_asphalt_day.png", asp)

    # Sidewalk concrete paver grid (4x4 slabs of 128px w/ sun-bleached stone tone & dusty seams)
    rng2 = np.random.default_rng(62)
    n2 = seamless_fbm(S, [(6, 0.5), (24, 0.5)], 62)
    sw = np.broadcast_to(np.array([196.0, 192.0, 182.0], dtype=np.float32), (S, S, 3)).copy()
    sw += n2[:, :, None] * 9.0 + rng2.normal(0.0, 4.5, (S, S, 1)).astype(np.float32)
    for r in range(4):
        for c in range(4):
            y0, x0 = r * 128, c * 128
            sw[y0:y0 + 128, x0:x0 + 128, :] += rng2.uniform(-6.0, 6.0)
            sw[y0:y0 + 3, x0:x0 + 128, :] *= 0.64
            sw[y0:y0 + 128, x0:x0 + 3, :] *= 0.66
            sw[y0 + 3:y0 + 5, x0:x0 + 128, :] *= 1.05
    save_rgb("dc_sidewalk_day.png", sw)


# 7. SHENMUE-STYLE BAKED DAYLIGHT WINDOW GLASS & SHOPFRONT SLIDING DOORS (sky reflection + real interior!)
def make_dc_windows_and_shopfront():
    # A. 2F Residential Sliding Window (sky blue reflection + pale lace curtain + dark room depth)
    W, H = 256, 256
    im = Image.new("RGB", (W, H), (44, 52, 62))
    dr = ImageDraw.Draw(im)
    # Soft interior room depth + pale cream curtains flanking the sides
    for y in range(H):
        t = y / float(H)
        # Classic Shenmue daylight glass: cool pale-sky reflection top -> darker warm interior bottom!
        r = int(134 * (1 - t) + 46 * t)
        g = int(162 * (1 - t) + 56 * t)
        b = int(186 * (1 - t) + 64 * t)
        dr.line([(0, y), (W, y)], fill=(r, g, b))
    # Diagonal soft sky-cloud reflection streaks (signature Dreamcast window painting!)
    for off in (-40, 60, 150):
        dr.polygon([(off, 0), (off + 46, 0), (off - 35, H), (off - 81, H)], fill=(172, 194, 212))
    # Blend interior lace curtain silhouette gently behind glass
    curt = Image.new("RGB", (W, H), (146, 150, 142))
    cd = ImageDraw.Draw(curt)
    cd.rectangle([58, 0, W - 58, H], fill=(42, 48, 56))
    # Subtle curtain folds
    for x in range(6, 56, 10):
        cd.rectangle([x, 0, x + 4, H], fill=(122, 128, 124))
        cd.rectangle([W - x - 4, 0, W - x, H], fill=(122, 128, 124))
    im = Image.blend(im, curt, 0.44)
    # Center sliding glass overlap mullion
    dr = ImageDraw.Draw(im)
    dr.rectangle([W // 2 - 4, 0, W // 2 + 4, H], fill=(72, 68, 64))
    im.save(os.path.join(OUT, "dc_window_2f_glass.png"))

    # B. 1F Neighborhood Corner Shopfront (Sakuragaoka-style Tabako & Sundries shop glass sliding doors!)
    W, H = 512, 256
    shop = Image.new("RGB", (W, H), (46, 44, 42))
    sd = ImageDraw.Draw(shop)
    # Warm shaded wooden shop interior (shelves, bottles, counter, warm hanging bulb)
    sd.rectangle([0, 0, W, H], fill=(56, 50, 44))
    sd.rectangle([20, 38, W - 20, 74], fill=(82, 70, 56))   # upper shelf
    sd.rectangle([20, 96, W - 20, 134], fill=(76, 64, 52))  # mid shelf
    # Colorful muted goods/tea boxes/bottles on shelves (classic Shenmue shop depth!)
    rng = np.random.default_rng(71)
    cols = [(164, 72, 62), (186, 152, 86), (82, 128, 96), (76, 106, 142), (196, 188, 170), (148, 104, 74)]
    for sy in (42, 100):
        x = 28
        while x < W - 40:
            bw = int(rng.integers(14, 28))
            bh = int(rng.integers(18, 28))
            c = cols[int(rng.integers(0, len(cols)))]
            sd.rectangle([x, sy + (28 - bh), x + bw, sy + 28], fill=c)
            x += bw + int(rng.integers(4, 10))
    # Shop counter & warm ceiling fluorescent bar glow
    sd.rectangle([0, 168, W, H], fill=(94, 74, 54))
    sd.rectangle([110, 10, W - 110, 24], fill=(238, 232, 206))
    shop = shop.filter(ImageFilter.GaussianBlur(radius=1.1))

    # Overlay Dreamcast daylight sky glass reflection cleanly on top
    refl = Image.new("RGB", (W, H), (128, 158, 184))
    rd = ImageDraw.Draw(refl)
    for y in range(H):
        t = y / float(H)
        rd.line([(0, y), (W, y)], fill=(int(156*(1-t)+84*t), int(182*(1-t)+104*t), int(204*(1-t)+124*t)))
    for off in (40, 220, 390):
        rd.polygon([(off, 0), (off + 72, 0), (off - 45, H), (off - 117, H)], fill=(204, 220, 232))
    shop = Image.blend(shop, refl, 0.38)

    # Aluminum & dark-wood sliding hikido door frames + vintage Japanese decals ("たばこ", "営業中")
    sd = ImageDraw.Draw(shop)
    for x in (0, 128, 256, 384, W - 8):
        sd.rectangle([x, 0, x + 8, H], fill=(84, 76, 68))
    sd.rectangle([0, 156, W, 166], fill=(84, 76, 68))  # mid horizontal door bar
    # Vintage red-white Japanese shop decal sticker on left glass pane ("たばこ / 雑貨")
    sd.rectangle([30, 56, 110, 132], fill=(176, 56, 48), outline=(232, 224, 204), width=3)
    f20 = get_font(20)
    f15 = get_font(15)
    sd.text((40, 68), "たばこ", font=f20, fill=(244, 238, 224))
    sd.text((44, 98), "日用品", font=f15, fill=(244, 238, 224))
    # Small blue-white "営業中" plaque on right pane
    sd.rectangle([296, 86, 356, 144], fill=(42, 74, 116), outline=(232, 228, 214), width=2)
    sd.text((304, 102), "営業中", font=f15, fill=(242, 238, 226))
    shop.save(os.path.join(OUT, "dc_shopfront_1f.png"))


# 8. FADED SHENMUE AWNING, BUS STOP SIGN, TIMETABLE, SHOP SIGNBOARD & VENDING MACHINE
def make_dc_signage_and_props():
    # A. Sun-faded crimson & warm-cream striped canvas awning
    S = 256
    aw = np.zeros((S, S, 3), dtype=np.float32)
    rng = np.random.default_rng(81)
    mottle = seamless_fbm(S, [(6, 0.5), (18, 0.5)], 81)
    for x in range(S):
        stripe = (x // 32) % 2
        col = np.array([162.0, 58.0, 52.0]) if stripe == 0 else np.array([226.0, 216.0, 194.0])
        aw[:, x, :] = col
    aw += mottle[:, :, None] * 11.0 + rng.normal(0.0, 3.5, (S, S, 1)).astype(np.float32)
    # Sun-faded top, slightly dirtier bottom valance edge
    ys = np.linspace(0.0, 1.0, S, dtype=np.float32)[:, None, None]
    aw *= (1.06 - 0.18 * ys)
    save_rgb("dc_awning_stripe.png", aw)

    # B. Horizontal Vintage Shop Fascia Signboard ("桜ヶ丘商店  たばこ・菓子・飲料")
    W, H = 512, 128
    sg = Image.new("RGB", (W, H), (232, 222, 198))
    d = ImageDraw.Draw(sg)
    d.rectangle([0, 0, W, 16], fill=(154, 52, 46))
    d.rectangle([0, H - 14, W, H], fill=(46, 78, 114))
    d.rectangle([6, 6, W - 6, H - 6], outline=(92, 82, 68), width=2)
    f46 = get_font(46)
    f22 = get_font(22)
    d.text((28, 22), "桜ヶ丘商店", font=f46, fill=(44, 38, 34))
    d.text((286, 30), "たばこ・日用品", font=f22, fill=(148, 48, 42))
    d.text((286, 68), "SAKURAGAOKA STORE", font=get_font(16), fill=(62, 74, 92))
    # Subtle weather dust grain so it sits naturally in Dreamcast daylight
    arr = np.asarray(sg, dtype=np.float32)
    arr += rng.normal(0.0, 4.5, arr.shape)
    save_rgb("dc_shop_fascia.png", arr)

    # C. Classic Shenmue-Style Round Bus Stop Sign ("市バス / 桜ヶ丘 / BUS STOP")
    S = 256
    bs = Image.new("RGB", (S, S), (232, 226, 212))
    d = ImageDraw.Draw(bs)
    d.ellipse([6, 6, S - 6, S - 6], fill=(236, 232, 220), outline=(36, 72, 118), width=12)
    d.pieslice([18, 18, S - 18, S - 18], 180, 360, fill=(38, 78, 126))
    d.rectangle([18, 116, S - 18, 134], fill=(184, 58, 46))
    d.text((66, 48), "市バス", font=get_font(42), fill=(242, 240, 232))
    d.text((48, 144), "桜ヶ丘", font=get_font(52), fill=(34, 42, 54))
    d.text((70, 204), "SAKURAGAOKA", font=get_font(16), fill=(68, 76, 88))
    arr = np.asarray(bs, dtype=np.float32) + rng.normal(0.0, 3.8, (S, S, 3))
    save_rgb("dc_busstop_disc.png", arr)

    # D. Glass-Enclosed Paper Bus Timetable Box ("時刻表 / 栄・名駅方面")
    W, H = 256, 384
    tt = Image.new("RGB", (W, H), (226, 220, 204))
    d = ImageDraw.Draw(tt)
    d.rectangle([0, 0, W, 56], fill=(38, 76, 122))
    d.text((22, 12), "時刻表  桜ヶ丘", font=get_font(28), fill=(242, 240, 232))
    d.rectangle([12, 66, W - 12, 98], fill=(184, 62, 48))
    d.text((22, 71), "栄・名古屋駅 方面", font=get_font(20), fill=(245, 240, 230))
    # Crisp printed timetable rows (7:00 - 21:00)
    f14 = get_font(14)
    for row in range(13):
        y = 110 + row * 20
        bg = (238, 234, 222) if row % 2 == 0 else (222, 218, 206)
        d.rectangle([12, y, W - 12, y + 19], fill=bg, outline=(168, 162, 148))
        hr = 7 + row
        d.rectangle([12, y, 48, y + 19], fill=(204, 212, 222), outline=(156, 158, 162))
        d.text((19, y + 2), f"{hr:02d}", font=f14, fill=(32, 42, 56))
        d.text((58, y + 2), "05  18  32  46  55", font=f14, fill=(44, 44, 46))
    arr = np.asarray(tt, dtype=np.float32) + rng.normal(0.0, 3.2, (H, W, 3))
    save_rgb("dc_busstop_timetable.png", arr)

    # E. Vintage 1990s Japanese Drink Vending Machine Front (warm cream-red Shenmue Dobuita vibe!)
    W, H = 256, 384
    vm = Image.new("RGB", (W, H), (218, 212, 198))
    d = ImageDraw.Draw(vm)
    d.rectangle([0, 0, W, 44], fill=(176, 48, 44))
    d.text((34, 10), "つめたい・あたたかい", font=get_font(18), fill=(244, 238, 224))
    # 3 lighted display shelves of cans
    d.rectangle([14, 52, W - 14, 216], fill=(236, 234, 222), outline=(94, 92, 88), width=3)
    can_cols = [(186, 46, 42), (52, 118, 168), (212, 162, 44), (66, 138, 76), (112, 74, 48), (222, 220, 212)]
    for row in range(3):
        sy = 62 + row * 50
        d.rectangle([18, sy + 34, W - 18, sy + 42], fill=(78, 86, 94))
        for col in range(6):
            cx = 24 + col * 35
            cc = can_cols[(row * 3 + col) % len(can_cols)]
            d.rectangle([cx, sy + 6, cx + 22, sy + 33], fill=cc, outline=(62, 62, 62))
            # Red/blue hot-cold price button
            btn_c = (196, 62, 52) if row == 2 and col >= 3 else (52, 116, 184)
            d.rectangle([cx + 2, sy + 35, cx + 20, sy + 40], fill=btn_c)
    # Coin slot panel & bottom pickup tray
    d.rectangle([160, 228, 236, 294], fill=(72, 76, 82), outline=(44, 46, 50), width=2)
    d.rectangle([172, 238, 224, 256], fill=(28, 32, 34))
    d.rectangle([24, 306, W - 24, 364], fill=(42, 44, 48), outline=(126, 122, 114), width=3)
    arr = np.asarray(vm, dtype=np.float32) + rng.normal(0.0, 3.5, (H, W, 3))
    save_rgb("dc_vending_front.png", arr)

    # F. Small Japanese Neighborhood Metal Address Plate ("桜ヶ丘 2-14")
    W, H = 128, 256
    pl = Image.new("RGB", (W, H), (44, 112, 76))
    d = ImageDraw.Draw(pl)
    d.rectangle([6, 6, W - 6, H - 6], outline=(232, 236, 226), width=4)
    f34 = get_font(34)
    for idx, ch in enumerate(["桜", "ヶ", "丘", "二", "丁", "目"]):
        d.text((46, 16 + idx * 36), ch, font=f34, fill=(240, 242, 234))
    arr = np.asarray(pl, dtype=np.float32) + rng.normal(0.0, 3.0, (H, W, 3))
    save_rgb("dc_address_plate.png", arr)


if __name__ == "__main__":
    make_dc_mortar_plaster()
    make_dc_cedar_clapboard()
    make_dc_corrugated_tin()
    make_dc_kawara_roof()
    make_dc_block_wall()
    make_dc_ground_textures()
    make_dc_windows_and_shopfront()
    make_dc_signage_and_props()
    print("DREAMCAST / SHENMUE DAYLIGHT TEXTURE PACK GENERATED ->", OUT)
