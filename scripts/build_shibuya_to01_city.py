#!/usr/bin/env python3
"""
Tokyo 2005 — Real Shibuya Bus Route City: Toei Bus Route 都01 (渋谷駅前 → 宮益坂 → 青山通り)
============================================================================================
Continuous ~260m playable Shibuya city corridor built in Blender 5.3 with:
  - Zone 1: Iconic 5-way Shibuya Scramble Crossing (diagonal zebra!), QFRONT giant curved
            LED Jumbotron, SHIBUYA 109 cylindrical tower, Center-Gai glowing neon arch,
            Hachiko Plaza w/ bronze Hachiko & green Aogaeru 5000 tramcar, Stop #1 渋谷駅前.
  - Zone 2: Riveted steel JR Yamanote Line elevated railway viaduct + 3-car E231 green train
            crossing OVER the bus avenue -> Miyamasuzaka smooth +3.0m uphill climb lined by
            14 varied commercial buildings w/ true 2.1m recessed 3D storefronts, neon blades,
            pedestrian guardrails, Zelkova trees & Stop #2 宮益坂.
  - Zone 3: Aoyama-dori / Shibuya 2-chome arterial plateau, overhead blue Route 246 gantry,
            Stop #3 渋谷二丁目, and elevated Shuto Expressway Route 3 skyline viaduct!

Exports:
  - assets/scene_shibuya_to01/scene_shibuya_to01.glb
  - assets/scene_shibuya_to01/scene_shibuya_to01.blend
  - 5 mandatory QA renders (Scramble Hero, 109/QFRONT Vista, Yamanote Viaduct Approach,
    Miyamasuzaka Street Walk, Bus Cockpit Approach)
"""

import math
import os
import sys
import bmesh
import bpy
from mathutils import Vector

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
SCRIPTS_DIR = os.path.join(REPO, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import nagoya_arch_kit as K
import build_tokyo2005_asakusa_block as TK
import shibuya_landmarks_kit as SL

SB_TEX = os.path.join(REPO, "assets", "scene_shibuya_to01", "textures")
PILOT_TEX = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures")
OUT_DIR = os.path.join(REPO, "assets", "scene_shibuya_to01")
REND_DIR = os.path.join(REPO, "renders")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REND_DIR, exist_ok=True)


def SB(fn):
    return os.path.join(SB_TEX, fn)


def srgb(r, g, b):
    return (r ** 2.2, g ** 2.2, b ** 2.2)


def hill_z(x):
    """Smooth Miyamasuzaka uphill elevation curve: 0.0m at Shibuya Scramble -> +3.0m at Aoyama-dori!"""
    if x <= 36.0:
        return 0.0
    if x >= 146.0:
        return 3.0
    t = (x - 36.0) / 110.0
    return 3.0 * (3.0 * t * t - 2.0 * t * t * t)


def register_shibuya_materials(M):
    TK.register_tokyo_materials(M)
    M["SB_QFRONT_SCR"] = K.make_pbr_mat("SB_QFrontScreen",   SB("sb_qfront_screen.png"),   rough_val=0.22, emit_img=SB("sb_qfront_screen.png"),   emit_val=1.45, use_vcol=False)
    M["SB_109_CROWN"]  = K.make_pbr_mat("SB_109Crown",       SB("sb_109_crown.png"),       rough_val=0.32, emit_img=SB("sb_109_crown.png"),       emit_val=0.75, use_vcol=False)
    M["SB_CENTERGAI"]  = K.make_pbr_mat("SB_CenterGaiArch",  SB("sb_centergai_arch.png"),  rough_val=0.30, emit_img=SB("sb_centergai_arch.png"),  emit_val=1.05, use_vcol=False)
    M["SB_TSUTAYA"]    = K.make_pbr_mat("SB_TsutayaFascia",  SB("sb_tsutaya_fascia.png"),  rough_val=0.34, emit_img=SB("sb_tsutaya_fascia.png"),  emit_val=0.68, use_vcol=False)
    M["SB_DISC"]       = K.make_pbr_mat("SB_DiscNeon",       SB("sb_disc_neon.png"),       rough_val=0.30, emit_img=SB("sb_disc_neon.png"),       emit_val=0.95, use_vcol=False)
    M["SB_KARAOKE"]    = K.make_pbr_mat("SB_KaraokeNeon",    SB("sb_karaoke_neon.png"),    rough_val=0.28, emit_img=SB("sb_karaoke_neon.png"),    emit_val=1.15, use_vcol=False)
    M["SB_RAMEN"]      = K.make_pbr_mat("SB_RamenNeon",      SB("sb_ramen_neon.png"),      rough_val=0.30, emit_img=SB("sb_ramen_neon.png"),      emit_val=1.00, use_vcol=False)
    M["SB_CAMERA"]     = K.make_pbr_mat("SB_CameraNeon",     SB("sb_camera_neon.png"),     rough_val=0.30, emit_img=SB("sb_camera_neon.png"),     emit_val=0.95, use_vcol=False)
    M["SB_GANTRY"]     = K.make_pbr_mat("SB_GantryAoyama",   SB("sb_gantry_aoyama.png"),   rough_val=0.36, emit_img=SB("sb_gantry_aoyama.png"),   emit_val=0.45, use_vcol=False)
    M["SB_STOP_01"]    = K.make_pbr_mat("SB_ToeiStop01",     SB("sb_toei_stop_01.png"),    rough_val=0.36, emit_img=SB("sb_toei_stop_01.png"),    emit_val=0.58, use_vcol=False)
    M["SB_STOP_02"]    = K.make_pbr_mat("SB_ToeiStop02",     SB("sb_toei_stop_02.png"),    rough_val=0.36, emit_img=SB("sb_toei_stop_02.png"),    emit_val=0.58, use_vcol=False)
    M["SB_STOP_03"]    = K.make_pbr_mat("SB_ToeiStop03",     SB("sb_toei_stop_03.png"),    rough_val=0.36, emit_img=SB("sb_toei_stop_03.png"),    emit_val=0.58, use_vcol=False)
    M["SB_YAMANOTE"]   = K.make_pbr_mat("SB_YamanoteE231",   SB("sb_yamanote_e231.png"),   rough_val=0.34, metallic=0.32, use_vcol=False)
    M["SB_AOGAERU"]    = K.make_pbr_mat("SB_Aogaeru5000",    SB("sb_aogaeru_5000.png"),    rough_val=0.48, metallic=0.16, use_vcol=False)
    M["SB_ROOF_AD_A"]  = K.make_pbr_mat("SB_RoofAdMode",     SB("sb_rooftop_ad_a.png"),    rough_val=0.34, emit_img=SB("sb_rooftop_ad_a.png"),    emit_val=0.65, use_vcol=False)
    M["SB_ROOF_AD_B"]  = K.make_pbr_mat("SB_RoofAdFM",       SB("sb_rooftop_ad_b.png"),    rough_val=0.34, emit_img=SB("sb_rooftop_ad_b.png"),    emit_val=0.58, use_vcol=False)
    M["SB_CURTAIN"]    = K.make_pbr_mat("SB_CurtainGlass",   SB("sb_curtain_glass.png"),   rough_val=0.20, metallic=0.22, emit_img=SB("sb_curtain_glass.png"), emit_val=0.18, use_vcol=False)
    M["BRONZE"]        = K.make_pbr_mat("SB_HachikoBronze",  color=srgb(0.28, 0.25, 0.18), rough_val=0.42, metallic=0.72)
    M["GUARD_WHT"]     = K.make_pbr_mat("SB_GuardrailWhite", color=srgb(0.84, 0.84, 0.81), rough_val=0.46, metallic=0.20)
    return M


def make_sloped_ribbon(name, xs, y0, y1, z_offset, thickness, mat, col, uv_scale=0.25):
    """Smooth continuous sloped road/sidewalk/curb ribbon following hill_z(x) cleanly!"""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    rings = []
    for x in xs:
        z = hill_z(x) + z_offset
        if thickness > 0.001:
            pts = [(x, y0, z - thickness), (x, y1, z - thickness), (x, y1, z), (x, y0, z)]
        else:
            pts = [(x, y0, z), (x, y1, z)]
        rings.append([bm.verts.new(p) for p in pts])
    if thickness > 0.001:
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
                for lp in f.loops:
                    co = lp.vert.co
                    lp[uv_l].uv = (co.x * uv_scale, co.y * uv_scale)
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    else:
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            f = bm.faces.new((r0[0], r1[0], r1[1], r0[1]))
            for lp in f.loops:
                co = lp.vert.co
                lp[uv_l].uv = (co.x * uv_scale, co.y * uv_scale)
    return K.finish_mesh(name, bm, mat, col)


def build_shibuya_road_and_scramble(M, col):
    """
    Continuous 4-lane Shibuya Boulevard + Iconic 5-Way Shibuya Scramble Crossing + Miyamasuzaka Hill!
      - Main East-West Boulevard: X = -68 .. +220 m, Y = -7.0 .. +7.0 m (4 lanes x 3.5 m)
      - Cross North-South Avenue at Shibuya Scramble: X = -8.0 .. +8.0 m, Y = -48 .. +48 m
      - Smooth uphill climb (+3.0 m) from X = +36 m to X = +146 m!
    """
    xs = [float(x) for x in range(-68, 224, 4)]
    # Main sloped asphalt boulevard + North & South raised sidewalks (cut cleanly at Scramble X=-9..+9!)
    make_sloped_ribbon("SB_RoadMain", xs, -7.2, 7.2, 0.0, 0.24, M["ASPHALT_PK"], col, uv_scale=0.22)
    # Cross avenue at Shibuya Scramble (strictly non-coplanar Z offsets -> ZERO Cycles Z-fighting!)
    K.make_arch_box("SB_CrossRoadNS", (0.0, 0.0, -0.124), (16.4, 96.0, 0.24), M["ASPHALT_PK"], col, uv_tile=3.6, vcol_ao=True)
    K.make_arch_box("SB_ScramblePlazaPad", (0.0, 0.0, -0.106), (26.0, 26.0, 0.22), M["ASPHALT_PK"], col, uv_tile=3.4, vcol_ao=True)
    # Single continuous sloped city ground base strictly 0.38m BELOW hill_z(x) so it NEVER slices Miyamasuzaka hill!
    make_sloped_ribbon("SB_CityBaseGround", xs, -110.0, 110.0, -0.38, 0.22, M["ASPHALT_PK"], col, uv_scale=0.10)

    # Sidewalks: split around Shibuya Scramble (X=-10..+10) + raised granite curbs!
    xs_w = [float(x) for x in range(-68, -8, 4)]
    xs_e = [float(x) for x in range(10, 224, 4)]
    for tag, seg_xs in [("W", xs_w), ("E", xs_e)]:
        make_sloped_ribbon(f"SB_SidewalkN_{tag}", seg_xs,  7.0, 11.4, 0.18, 0.22, M["SIDEWALK"], col, uv_scale=0.45)
        make_sloped_ribbon(f"SB_SidewalkS_{tag}", seg_xs, -11.4, -7.0, 0.18, 0.22, M["SIDEWALK"], col, uv_scale=0.45)
        make_sloped_ribbon(f"SB_CurbN_{tag}", seg_xs,  6.95, 7.22, 0.20, 0.22, M["GRANITE"], col, uv_scale=0.5)
        make_sloped_ribbon(f"SB_CurbS_{tag}", seg_xs, -7.22, -6.95, 0.20, 0.22, M["GRANITE"], col, uv_scale=0.5)
        # Weathered dark rainwater/oil gutter grime along curbs!
        make_sloped_ribbon(f"SB_GutterN_{tag}", seg_xs,  6.15, 6.94, 0.008, 0.0, M["TK_GUTTER"], col, uv_scale=0.35)
        make_sloped_ribbon(f"SB_GutterS_{tag}", seg_xs, -6.94, -6.15, 0.008, 0.0, M["TK_GUTTER"], col, uv_scale=0.35)

    # White solid center median double-line & dashed lane dividers following the Miyamasuzaka slope!
    for seg_xs, tag in [(xs_w, "W"), (xs_e, "E")]:
        make_sloped_ribbon(f"SB_MedL_{tag}", seg_xs,  0.14,  0.28, 0.012, 0.0, M["PAINT_WHITE"], col)
        make_sloped_ribbon(f"SB_MedR_{tag}", seg_xs, -0.28, -0.14, 0.012, 0.0, M["PAINT_WHITE"], col)
        make_sloped_ribbon(f"SB_EdgeN_{tag}", seg_xs,  6.52,  6.68, 0.012, 0.0, M["PAINT_WHITE"], col)
        make_sloped_ribbon(f"SB_EdgeS_{tag}", seg_xs, -6.68, -6.52, 0.012, 0.0, M["PAINT_WHITE"], col)
    # Dashed inner lane dividers (Y = ±3.5m)
    for x in range(-60, 212, 7):
        if -15 <= x <= 15 or 146 <= x <= 162:
            continue
        z0, z1 = hill_z(x) + 0.012, hill_z(x + 3.2) + 0.012
        for ly in (-3.5, 3.5):
            make_sloped_ribbon(f"SB_Dash_{x}_{ly:.1f}", [float(x), float(x + 3.2)], ly - 0.08, ly + 0.08, 0.012, 0.0, M["PAINT_WHITE"], col)

    # ICONIC 5-WAY SHIBUYA SCRAMBLE CROSSWALKS (North, South, East, West + GIANT DIAGONAL SCRAMBLE!)
    # East & West crosswalks (X = ±11.5)
    for sx in (-11.5, 11.5):
        for k in range(11):
            cy = -5.5 + k * 1.10
            K.make_arch_box(f"SB_ScramEW_{sx:.0f}_{k}", (sx, cy, 0.014), (4.2, 0.52, 0.012), M["PAINT_WHITE"], col, vcol_ao=False)
    # North & South crosswalks (Y = ±11.5)
    for sy in (-11.5, 11.5):
        for k in range(11):
            cx = -6.0 + k * 1.20
            K.make_arch_box(f"SB_ScramNS_{sy:.0f}_{k}", (cx, sy, 0.014), (0.54, 4.2, 0.012), M["PAINT_WHITE"], col, vcol_ao=False)
    # THE FAMOUS SHIBUYA DIAGONAL SCRAMBLE CROSSING (SE Hachiko -> NW QFRONT!)
    for k in range(-9, 10):
        t = k * 1.18
        dx, dy = t * 0.707, -t * 0.707
        K.make_arch_box(f"SB_ScramDiag_{k}", (dx, dy, 0.015), (0.56, 4.4, 0.012), M["PAINT_WHITE"], col, rot=(0, 0, -math.pi * 0.25), vcol_ao=False)
    # Second crossing at Aoyama-dori / Shibuya 2-chome (X = +154 m, Z = 3.0 m)
    for k in range(11):
        cy = -5.5 + k * 1.10
        K.make_arch_box(f"SB_AoyamaZeb_{k}", (154.0, cy, 3.014), (3.8, 0.52, 0.012), M["PAINT_WHITE"], col, vcol_ao=False)
    # Textured cast-iron Japanese manholes flush along route!
    for mx, my in [(-22.0, 2.2), (18.0, -2.0), (58.0, 2.0), (112.0, -2.2), (164.0, 2.2)]:
        TK.make_quad_top(f"SB_Manhole_{mx:.0f}", 0.80, 0.80, M["MANHOLE"], col, loc=(mx, my, hill_z(mx) + 0.014))

    # White Japanese Pedestrian Guardrails separating roadway & sidewalks (authentic Shibuya/Miyamasuzaka detail!)
    for seg_start, seg_end in [(-56, -34), (40, 68), (88, 146), (178, 206)]:
        for x in range(seg_start, seg_end, 4):
            z0 = hill_z(x) + 0.18
            z1 = hill_z(x + 4) + 0.18
            for sy in (7.35, -7.35):
                K.make_cyl(f"SB_GRPost_{x}_{sy:.1f}", (x, sy, z0 + 0.42), 0.032, 0.84, M["GUARD_WHT"], col, segs=6)
                K.make_tube(f"SB_GRTop_{x}_{sy:.1f}", (x, sy, z0 + 0.78), (x + 4, sy, z1 + 0.78), 0.028, M["GUARD_WHT"], col, segs=6)
                K.make_tube(f"SB_GRMid_{x}_{sy:.1f}", (x, sy, z0 + 0.44), (x + 4, sy, z1 + 0.44), 0.022, M["GUARD_WHT"], col, segs=6)


def add_toei_bus_stop(M, col, idx, x, stop_mat):
    """Authentic Toei Bus 都01 stop (totem w/ Minkuru + shelter + bench + yellow tactile tenji + bus bay box)."""
    z = hill_z(x)
    # Painted bus bay box on North curb lane (Y = +4.8m)
    make_sloped_ribbon(f"SB_BusBayLine_{idx}", [x - 7.0, x + 5.5], 3.30, 3.46, 0.014, 0.0, M["PAINT_WHITE"], col)
    make_sloped_ribbon(f"SB_BusBayOil_{idx}",  [x - 6.0, x + 4.5], 3.75, 5.95, 0.007, 0.0, M["TK_GUTTER"], col, uv_scale=0.35)
    # Totem pole at front boarding position (x + 5.0, Y = +7.75)
    px, py = x + 5.0, 7.75
    pz = hill_z(px) + 0.18
    K.make_arch_box(f"SB_StopBase_{idx}", (px, py, pz + 0.12), (0.46, 0.46, 0.24), M["GRANITE"], col, bevel=0.02)
    K.make_cyl(f"SB_StopPole_{idx}", (px, py, pz + 1.45), 0.044, 2.55, M["TK_TOEI_GRN"], col, segs=10)
    K.make_arch_box(f"SB_StopBox_{idx}", (px, py, pz + 1.42), (0.54, 0.16, 1.04), M["TK_TOEI_GRN"], col, bevel=0.015)
    TK.make_quad_front(f"SB_StopFaceF_{idx}", 0.50, 0.98, stop_mat, col, loc=(px, py - 0.085, pz + 1.42))
    TK.make_quad_front(f"SB_StopFaceB_{idx}", 0.50, 0.98, stop_mat, col, loc=(px, py + 0.085, pz + 1.42), flip=True)
    K.make_cyl(f"SB_StopBeacon_{idx}", (px, py, pz + 2.86), 0.09, 0.14, M["TK_TOEI_GLOW"], col, segs=12)
    # Shelter & wooden bench at x + 1.2, Y = +9.1
    sx, sy = x + 1.2, 9.15
    sz = hill_z(sx) + 0.18
    for dx in (-1.8, 0.0, 1.8):
        K.make_cyl(f"SB_ShPost_{idx}_{dx:.1f}", (sx + dx, sy + 0.45, sz + 1.25), 0.04, 2.50, M["BUS_FRAME_BRN"], col, segs=8)
    K.make_arch_box(f"SB_ShRoof_{idx}", (sx, sy - 0.15, sz + 2.55), (4.1, 1.55, 0.08), M["BUS_SHELTER_GRN"], col, rot=(0.06, 0, 0))
    K.make_arch_box(f"SB_ShGlass_{idx}", (sx, sy + 0.45, sz + 1.25), (3.55, 0.03, 1.65), M["TK_SH_GLASS"], col, vcol_ao=False)
    K.make_arch_box(f"SB_Bench_{idx}", (sx, sy + 0.06, sz + 0.42), (2.45, 0.44, 0.06), M["WOOD_WARM"], col)
    # Yellow tactile tenji tiles
    for k in range(-2, 7):
        tx = x + k * 0.85
        K.make_arch_box(f"SB_Tenji_{idx}_{k}", (tx, 7.65, hill_z(tx) + 0.19), (0.76, 0.36, 0.015), M["TENJI_TILE"], col, vcol_ao=False)


def add_traffic_signal_and_gantries(M, col):
    """Horizontal Japanese 3-lens traffic lights at Scramble & Aoyama-dori + overhead blue Route 246 gantry!"""
    # 1. Shibuya Scramble 4-corner horizontal traffic lights!
    for idx, (px, py, arm_y, face_rot) in enumerate([
        ( 9.5,  7.8,  2.8, 0.0),   # Eastbound approach
        (-9.5, -7.8, -2.8, math.pi),
    ]):
        K.make_cyl(f"SB_SigPole_{idx}", (px, py, 3.2), 0.12, 6.4, M["PIPE_ALU"], col, segs=10)
        K.make_tube(f"SB_SigArm_{idx}", (px, py, 5.65), (px, arm_y, 5.65), 0.06, M["PIPE_ALU"], col)
        K.make_arch_box(f"SB_SigBox_{idx}", (px, (py + arm_y) * 0.5, 5.65), (0.36, 1.38, 0.40), M["IRON"], col)
        for ly_off, lmat in [(0.38, M["TK_YAJI_GRN"]), (0.0, M["LANTERN"]), (-0.38, M["BEACON_RED"])]:
            K.make_cyl(f"SB_SigL_{idx}_{ly_off:.2f}", (px - 0.19 if idx == 0 else px + 0.19, (py + arm_y) * 0.5 + ly_off, 5.65),
                       0.12, 0.06, lmat, col, segs=10, rot=(0, math.pi * 0.5, 0))

    # 2. Overhead Blue Route 246 / Aoyama-dori Arterial Gantry Portal at X = +150 m (Z = 3.0 m)!
    gx, gz = 150.0, hill_z(150.0)
    K.make_cyl("SB_GantColN", (gx,  7.8, gz + 3.6), 0.16, 7.2, M["PIPE_ALU"], col, segs=10)
    K.make_cyl("SB_GantColS", (gx, -7.8, gz + 3.6), 0.16, 7.2, M["PIPE_ALU"], col, segs=10)
    K.make_tube("SB_GantBeamT", (gx, -7.8, gz + 6.9), (gx, 7.8, gz + 6.9), 0.11, M["PIPE_ALU"], col, segs=8)
    K.make_tube("SB_GantBeamB", (gx, -7.8, gz + 6.2), (gx, 7.8, gz + 6.2), 0.09, M["PIPE_ALU"], col, segs=8)
    K.make_arch_box("SB_GantSignBox", (gx, 3.2, gz + 6.55), (0.18, 4.8, 2.35), M["IRON"], col)
    TK.make_quad_front("SB_GantSignFace", 4.65, 2.22, M["SB_GANTRY"], col, loc=(gx - 0.11, 3.2, gz + 6.55), rot=(0, 0, -math.pi * 0.5))
    # Aoyama-dori horizontal traffic light mounted right on the gantry!
    K.make_arch_box("SB_AoySigBox", (gx, -1.6, gz + 5.75), (0.36, 1.38, 0.40), M["IRON"], col)
    for ly_off, lmat in [(0.38, M["TK_YAJI_GRN"]), (0.0, M["LANTERN"]), (-0.38, M["BEACON_RED"])]:
        K.make_cyl(f"SB_AoySigL_{ly_off:.2f}", (gx - 0.19, -1.6 + ly_off, gz + 5.75), 0.12, 0.06, lmat, col, segs=10, rot=(0, math.pi * 0.5, 0))

    # 3. Tokyo Bus Guide iconic GREEN route chevrons (yaji) blocking off-route North/South Scramble turns!
    for y_sign, y_base in [(1.0, 12.8), (-1.0, -12.8)]:
        for i in range(3):
            cy = y_base + y_sign * (i * 0.72)
            K.make_arch_box(f"SB_YajiL_{y_sign:.0f}_{i}", (-0.38, cy, 1.45), (0.86, 0.10, 0.18), M["TK_YAJI_GRN"], col, rot=(0, 0, -0.45 * y_sign), vcol_ao=False)
            K.make_arch_box(f"SB_YajiR_{y_sign:.0f}_{i}", ( 0.38, cy, 1.45), (0.86, 0.10, 0.18), M["TK_YAJI_GRN"], col, rot=(0, 0,  0.45 * y_sign), vcol_ao=False)

    # 4. Sleek Tokyo Urban Streetlamps & Zelkova Trees lining the whole route!
    for lx in (-48, -18, 42, 66, 94, 122, 144, 174, 194):
        lz = hill_z(lx) + 0.18
        for sy, d_in in [(7.8, -1.0), (-7.8, 1.0)]:
            K.make_cyl(f"SB_LampP_{lx}_{sy:.0f}", (lx, sy, lz + 3.2), 0.09, 6.4, M["PIPE_ALU"], col, segs=8)
            K.make_tube(f"SB_LampA_{lx}_{sy:.0f}", (lx, sy, lz + 6.2), (lx, sy + d_in * 1.9, lz + 6.45), 0.035, M["PIPE_ALU"], col, segs=6)
            K.make_arch_box(f"SB_LampH_{lx}_{sy:.0f}", (lx, sy + d_in * 2.0, lz + 6.42), (0.28, 0.65, 0.10), M["LANTERN"], col, vcol_ao=False)
    for idx, (tx, ty) in enumerate([(-40, 8.6), (-14, -14.2), (10, -14.2), (56, 8.6), (98, 8.6), (138, 8.6), (62, -8.6), (118, -8.6), (176, -8.6)]):
        TK.add_zelkova_tree(M, col, f"SB_Tree_{idx}", (tx, ty, hill_z(tx) + 0.18), scale=1.12, seed=200 + idx)


def build_shibuya_city_buildings(M, col):
    """Assemble ALL iconic Shibuya landmarks + 14 varied Miyamasuzaka/Aoyama buildings + skyline ring!"""
    # --- ZONE 1: SHIBUYA SCRAMBLE CROSSING LANDMARKS ---
    SL.build_shibuya_109_tower(M, col, (-56.0, 22.0, 0.0), rot_z=-0.42)
    SL.build_qfront_building(M, col, (-10.5, 19.5, 0.0), rot_z=-0.36)
    SL.build_center_gai_arch_and_tower(M, col, (-32.0, 15.5, 0.0), rot_z=-0.08)
    SL.build_hachiko_plaza_and_aogaeru(M, col, (4.0, -19.0, 0.0))

    # South-West Scramble Commercial Anchors (Seibu / Dogenzaka edge!)
    SL.build_recessed_commercial_tower(M, col, "SW_Dogenzaka1", (-26.0, -11.4, 0.0), 16.0, 11.0, 24.0, M["SB_CURTAIN"], shop_type="disc", blade_mat=M["SB_CAMERA"], roof_ad_mat=M["SB_ROOF_AD_A"], flip_south=True)
    SL.build_recessed_commercial_tower(M, col, "SW_Dogenzaka2", (-46.0, -11.4, 0.0), 18.0, 11.0, 19.5, M["MANSION_T1"], shop_type="cafe", blade_mat=M["SB_KARAOKE"], flip_south=True)

    # --- ZONE 2: JR YAMANOTE STEEL VIADUCT + E231 TRAIN ---
    SL.build_jr_yamanote_viaduct_and_train(M, col, 27.0, 0.0)

    # --- ZONE 2 & 3: MIYAMASUZAKA HILL -> AOYAMA-DORI NORTH ROW (Bus Stop Side, Y_front = +11.4) ---
    north_row = [
        ("MN1_Bank",    47.0, 15.0, 11.0, 18.5, M["GRANITE"],      "bank",    None,            None),
        ("MN2_Ramen",   62.0, 12.0, 10.5, 12.2, M["TERRACOTTA"],   "ramen",   M["SB_RAMEN"],   None),
        ("MN3_Konbini", 79.0, 16.0, 11.0, 15.2, M["MANSION_T2"],   "konbini", None,            None),
        ("MN4_Tower",   99.0, 18.0, 12.0, 32.0, M["SB_CURTAIN"],   "office",  None,            M["SB_ROOF_AD_A"]),
        ("MN5_Disc",   119.0, 15.0, 11.0, 16.8, M["CLINIC_WHITE"], "disc",    M["SB_DISC"],    None),
        ("MN6_Rose",   138.0, 16.0, 11.0, 21.5, M["ROSE_TILE"],    "cafe",    M["SB_CAMERA"],  None),
        ("MN7_Aoyama", 168.0, 18.0, 11.5, 20.0, M["SHOWA_YELLOW"], "cafe",    M["SB_KARAOKE"], M["SB_ROOF_AD_B"]),
        ("MN8_East",   188.0, 16.0, 11.0, 26.0, M["SILVER_ALU"],   "office",  None,            None),
    ]
    for name, cx, w, d, h, mat, stype, bmat, rad in north_row:
        SL.build_recessed_commercial_tower(M, col, name, (cx, 11.4, hill_z(cx)), w, d, h, mat, shop_type=stype, blade_mat=bmat, roof_ad_mat=rad, flip_south=False)

    # Bikes & vending machines outside Miyamasuzaka Konbini (Stop #2!)
    kz = hill_z(79.0) + 0.18
    K.make_arch_box("MN3_VendRed", (71.6, 10.8, kz + 0.94), (1.06, 0.68, 1.88), M["TK_VEND_RED_B"], col)
    TK.make_quad_front("MN3_VendRedF", 0.98, 1.78, M["TK_VEND_RED"], col, loc=(71.6, 10.44, kz + 0.94))
    for i, bx in enumerate((73.4, 74.4, 75.4)):
        TK.add_parked_bicycle(M, col, f"MN3_Bike_{i}", (bx, 10.55, hill_z(bx) + 0.18), rot_z=0.35 + i * 0.12)

    # --- MIYAMASUZAKA -> AOYAMA-DORI SOUTH ROW (Opposite Side, Y_front = -11.4) ---
    south_row = [
        ("MS1_Office",  48.0, 16.0, 11.0, 26.0, M["SILVER_ALU"],   "office",  M["SB_CAMERA"],  None),
        ("MS2_Mansion", 67.0, 16.0, 11.0, 17.5, M["MANSION_T1"],   "cafe",    None,            None),
        ("MS3_Glass",   88.0, 18.0, 12.0, 30.0, M["SB_CURTAIN"],   "office",  None,            M["SB_ROOF_AD_B"]),
        ("MS4_Brick",  110.0, 16.0, 11.0, 15.0, M["TERRACOTTA"],   "ramen",   M["SB_RAMEN"],   None),
        ("MS5_White",  131.0, 18.0, 11.0, 22.5, M["CLINIC_WHITE"], "disc",    M["SB_DISC"],    None),
        ("MS6_Aoyama", 166.0, 18.0, 11.5, 24.0, M["MANSION_T2"],   "bank",    None,            M["SB_ROOF_AD_A"]),
        ("MS7_East",   188.0, 16.0, 11.0, 28.0, M["SB_CURTAIN"],   "office",  None,            None),
    ]
    for name, cx, w, d, h, mat, stype, bmat, rad in south_row:
        SL.build_recessed_commercial_tower(M, col, name, (cx, -11.4, hill_z(cx)), w, d, h, mat, shop_type=stype, blade_mat=bmat, roof_ad_mat=rad, flip_south=True)

    # --- ZONE 3: ELEVATED SHUTO EXPRESSWAY ROUTE 3 VIADUCT + SHIBUYA HIGH-RISE SKYLINE RING ---
    SL.build_shuto_expressway_viaduct(M, col, 206.0, 3.0)
    skyline = [
        (-86,  14, 24, 20, 48, M["SB_CURTAIN"]),
        (-82, -26, 22, 18, 42, M["CLINIC_WHITE"]),
        (-30,  46, 26, 18, 52, M["SILVER_ALU"]),
        ( 16,  44, 24, 18, 56, M["SB_CURTAIN"]),
        ( 66,  44, 26, 18, 46, M["MANSION_T2"]),
        (124,  44, 28, 18, 54, M["SB_CURTAIN"]),
        (178,  44, 26, 18, 50, M["CLINIC_WHITE"]),
        (232,  26, 24, 18, 58, M["SB_CURTAIN"]),
        (232, -26, 24, 18, 52, M["SILVER_ALU"]),
        ( 52, -44, 28, 18, 48, M["MANSION_T1"]),
        (118, -44, 26, 18, 54, M["SB_CURTAIN"]),
        (176, -44, 26, 18, 44, M["ROSE_TILE"]),
    ]
    for i, (sx, sy, sw, sd, sh, smat) in enumerate(skyline):
        K.make_arch_box(f"SB_Skyline_{i}", (sx, sy, hill_z(sx) + sh * 0.5), (sw, sd, sh), smat, col, uv_tile=5.0)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = bpy.data.collections.new("ShibuyaTo01City")
    scene.collection.children.link(col)

    M = K.create_material_palette()
    register_shibuya_materials(M)

    build_shibuya_road_and_scramble(M, col)
    add_toei_bus_stop(M, col, 1, -26.0, M["SB_STOP_01"])
    add_toei_bus_stop(M, col, 2,  78.0, M["SB_STOP_02"])
    add_toei_bus_stop(M, col, 3, 168.0, M["SB_STOP_03"])
    add_traffic_signal_and_gantries(M, col)
    build_shibuya_city_buildings(M, col)

    tot_tris = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in col.objects if o.type == "MESH")
    print("=" * 72)
    print(f"SHIBUYA 2005 ROUTE 都01 CITY BUILT: {tot_tris} tris ({len(col.objects)} meshes)")
    print("  Zones: Shibuya Scramble (109/QFRONT/Center-Gai/Hachiko Aogaeru) ->")
    print("         JR Yamanote Steel Viaduct + E231 Train -> Miyamasuzaka (+3.0m climb) ->")
    print("         Aoyama-dori Route 246 Gantry & Shuto Expressway 3 Viaduct!")
    print("=" * 72)

    glb_path = os.path.join(OUT_DIR, "scene_shibuya_to01.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_texcoords=True,
        export_normals=True,
        export_attributes=True,
        export_materials="EXPORT",
        export_yup=True,
    )
    print("EXPORTED STATIC SHIBUYA ROUTE GLB ->", glb_path)

    # Import Sculpted 3D Toei Non-Step Bus + Traffic + 3D-Character Citizens for 5 QA Renders!
    prev_col = bpy.data.collections.new("QAPreviewActors")
    scene.collection.children.link(prev_col)
    TK.import_glb_preview(os.path.join(REPO, "assets", "bus_toei_u23", "toei_bus_blue_ribbon_2005.glb"), (-12.5, 4.8, 0.02), math.pi, prev_col)
    TK.import_glb_preview(os.path.join(REPO, "assets", "vehicles_jp_3ds", "veh_jp_taxi_crown_3ds.glb"), (6.0, -4.4, 0.02), 0.0, prev_col)
    TK.import_glb_preview(os.path.join(REPO, "assets", "vehicles_jp_3ds", "veh_jp_crown_sedan_3ds.glb"), (58.0, -4.4, hill_z(58.0) + 0.02), 0.0, prev_col)
    TK.import_glb_preview(os.path.join(REPO, "assets", "vehicles_jp_3ds", "veh_jp_lapin_3ds.glb"), (96.0, 1.8, hill_z(96.0) + 0.02), math.pi, prev_col)
    # Citizens crossing Shibuya Scramble & waiting at stops!
    TK.import_glb_preview(os.path.join(REPO, "assets", "npc_nagoya_adult_psx3ds", "npc_nagoya_adult_psx3ds.glb"), (-3.0, 3.0, 0.02), -0.8, prev_col)
    TK.import_glb_preview(os.path.join(REPO, "assets", "npc_nagoya_woman_psx3ds", "npc_nagoya_woman_psx3ds.glb"), ( 1.8, -1.8, 0.02), 2.3, prev_col)
    TK.import_glb_preview(os.path.join(REPO, "assets", "npc_jp_student_psx3ds", "npc_jp_student_psx3ds.glb"), (-22.0, 8.3, 0.18), 0.0, prev_col)
    TK.import_glb_preview(os.path.join(REPO, "assets", "npc_jp_elder_psx3ds", "npc_jp_elder_psx3ds.glb"), (81.0, 8.3, hill_z(81.0) + 0.18), 0.0, prev_col)

    TK.setup_daylight_cycles(scene)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "scene_shibuya_to01.blend"))

    # 5 MANDATORY SHIBUYA ROUTE QA RENDERS:
    # 1. Iconic Shibuya Scramble Overview (Diagonal crossing + QFRONT Jumbotron + 109 + Center-Gai + Toei Bus!)
    TK.render_cam(scene, "render_shibuya_scramble_hero.png",  ( 18.0, -16.5, 11.5), (-14.0, 12.0, 6.2), lens=24.0)
    # 2. Street-level Shibuya 109 + QFRONT + Center-Gai + Sculpted Toei Bus approaching Scramble!
    TK.render_cam(scene, "render_shibuya_109_qfront.png",     ( 10.5,  -8.5,  2.1), (-24.0, 12.0, 7.5), lens=26.0)
    # 3. Bus Cockpit front-windshield approach through Shibuya Scramble toward JR Yamanote Steel Viaduct + E231 Train!
    TK.render_cam(scene, "render_shibuya_yamanote_bus.png",   ( -7.2,   4.8,  2.25), ( 38.0,  2.0, 5.2), lens=26.0)
    # 4. Miyamasuzaka Hill Walk (looking East up the +3.0m slope: Ramen/Konbini 3D interiors, Stop #2, Neon, Route 246 Gantry & Shuto Expwy 3!)
    TK.render_cam(scene, "render_shibuya_miyamasuzaka.png",   ( 44.0,   2.4,  2.2), (125.0,  5.5, 6.5), lens=28.0)
    # 5. Hachiko Plaza + Green Aogaeru 5000 Tramcar + Scramble Crossing!
    TK.render_cam(scene, "render_shibuya_hachiko_plaza.png",  (-12.0, -25.0,  3.2), (  6.0, -12.0, 3.0), lens=28.0)
    print("ALL 5 SHIBUYA 2005 ROUTE 都01 QA RENDERS COMPLETE!")


if __name__ == "__main__":
    main()
