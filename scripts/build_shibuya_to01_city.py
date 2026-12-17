#!/usr/bin/env python3
"""
Tokyo 2005 — Real 4-Intersection Closed-Loop Shibuya City (Toei Bus Route 都01)
================================================================================
Real drivable 4-avenue Tokyo urban grid (~384m closed loop with 4 real 90-deg turns,
ZERO overlapping buildings verified mathematically via assert_zero_overlaps, EVERY
building with real 3D recessed street-facing entrances, PS2 Street Golfer x Dreamcast
Shenmue gritty textures, and 54+ Shibuya Scramble pedestrians + 14 live vehicles!):

  Intersection 1 (0,  86): SHIBUYA SCRAMBLE CROSSING (5-way diagonal zebra, QFRONT,
                           SHIBUYA 109, Center-Gai Arch, Hachiko Plaza + Aogaeru 5000)
  Intersection 2 (106,86): MIYAMASUZAKA-SHITA / MEIJI-DORI (via JR Yamanote Viaduct +
                           3-car E231 train & Miyamasuzaka commercial row, Stop #2 宮益坂)
  Intersection 3 (106, 0): MEIJI-DORI / ROUTE 246 (Stop #3 渋谷警察署前, Blue Route 246
                           Gantry & Shuto Expressway 3 elevated viaduct along Y=0!)
  Intersection 4 (0,   0): SHIBUYA STATION WEST / ROUTE 246 (Stop #4 渋谷駅西口, right
                           turn North onto Koen-dori straight back into Shibuya Scramble!)

Exports:
  - assets/scene_shibuya_to01/scene_shibuya_to01.glb
  - assets/scene_shibuya_to01/scene_shibuya_to01.blend
  - 5 QA renders (Scramble Crowd Hero, Koen-dori Approach to Scramble, JR Yamanote &
    Miyamasuzaka Turn, Meiji-dori Street Canyon, Route 246 under Shuto Expwy 3)
"""

import math
import os
import sys
import random
import bpy
from mathutils import Vector

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
SCRIPTS_DIR = os.path.join(REPO, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import nagoya_arch_kit as K
import build_tokyo2005_asakusa_block as TK
import shibuya_landmarks_kit as SL
import shibuya_grid_buildings as SGB

SB_TEX = os.path.join(REPO, "assets", "scene_shibuya_to01", "textures")
OUT_DIR = os.path.join(REPO, "assets", "scene_shibuya_to01")
REND_DIR = os.path.join(REPO, "renders")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REND_DIR, exist_ok=True)

# 4-Avenue Grid Constants (strictly shared by roads, sidewalks, lots, bus & traffic!)
X_WEST = 0.0
X_EAST = 106.0
Y_SOUTH = 0.0
Y_NORTH = 86.0
ROAD_HW = 7.0    # 14.0m 4-lane roadway
WALK_HW = 11.0   # +4.0m sidewalks on both sides


def SB(fn):
    return os.path.join(SB_TEX, fn)


def srgb(r, g, b):
    return (r ** 2.2, g ** 2.2, b ** 2.2)


def register_materials(M):
    TK.register_tokyo_materials(M)
    M["SB_QFRONT_SCR"] = K.make_pbr_mat("SB_QFrontScreen",   SB("sb_qfront_screen.png"),      rough_val=0.22, emit_img=SB("sb_qfront_screen.png"),      emit_val=1.40, use_vcol=False)
    M["SB_109_CROWN"]  = K.make_pbr_mat("SB_109Crown",       SB("sb_109_crown.png"),          rough_val=0.32, emit_img=SB("sb_109_crown.png"),          emit_val=0.72, use_vcol=False)
    M["SB_CENTERGAI"]  = K.make_pbr_mat("SB_CenterGaiArch",  SB("sb_centergai_arch.png"),     rough_val=0.30, emit_img=SB("sb_centergai_arch.png"),     emit_val=1.00, use_vcol=False)
    M["SB_TSUTAYA"]    = K.make_pbr_mat("SB_TsutayaFascia",  SB("sb_tsutaya_fascia.png"),     rough_val=0.34, emit_img=SB("sb_tsutaya_fascia.png"),     emit_val=0.65, use_vcol=False)
    M["SB_DISC"]       = K.make_pbr_mat("SB_DiscNeon",       SB("sb_disc_neon.png"),          rough_val=0.30, emit_img=SB("sb_disc_neon.png"),          emit_val=0.92, use_vcol=False)
    M["SB_KARAOKE"]    = K.make_pbr_mat("SB_KaraokeNeon",    SB("sb_karaoke_neon.png"),       rough_val=0.28, emit_img=SB("sb_karaoke_neon.png"),       emit_val=1.10, use_vcol=False)
    M["SB_RAMEN"]      = K.make_pbr_mat("SB_RamenNeon",      SB("sb_ramen_neon.png"),         rough_val=0.30, emit_img=SB("sb_ramen_neon.png"),         emit_val=0.95, use_vcol=False)
    M["SB_CAMERA"]     = K.make_pbr_mat("SB_CameraNeon",     SB("sb_camera_neon.png"),        rough_val=0.30, emit_img=SB("sb_camera_neon.png"),        emit_val=0.92, use_vcol=False)
    M["SB_GANTRY"]     = K.make_pbr_mat("SB_GantryAoyama",   SB("sb_gantry_aoyama.png"),      rough_val=0.36, emit_img=SB("sb_gantry_aoyama.png"),      emit_val=0.45, use_vcol=False)
    M["SB_STOP_01"]    = K.make_pbr_mat("SB_ToeiStop01",     SB("sb_toei_stop_01.png"),       rough_val=0.36, emit_img=SB("sb_toei_stop_01.png"),       emit_val=0.58, use_vcol=False)
    M["SB_STOP_02"]    = K.make_pbr_mat("SB_ToeiStop02",     SB("sb_toei_stop_02.png"),       rough_val=0.36, emit_img=SB("sb_toei_stop_02.png"),       emit_val=0.58, use_vcol=False)
    M["SB_STOP_03"]    = K.make_pbr_mat("SB_ToeiStop03",     SB("sb_toei_stop_03.png"),       rough_val=0.36, emit_img=SB("sb_toei_stop_03.png"),       emit_val=0.58, use_vcol=False)
    M["SB_YAMANOTE"]   = K.make_pbr_mat("SB_YamanoteE231",   SB("sb_yamanote_e231.png"),      rough_val=0.34, metallic=0.32, use_vcol=False)
    M["SB_AOGAERU"]    = K.make_pbr_mat("SB_Aogaeru5000",    SB("sb_aogaeru_5000.png"),       rough_val=0.48, metallic=0.16, use_vcol=False)
    M["SB_ROOF_AD_A"]  = K.make_pbr_mat("SB_RoofAdMode",     SB("sb_rooftop_ad_a.png"),       rough_val=0.34, emit_img=SB("sb_rooftop_ad_a.png"),       emit_val=0.62, use_vcol=False)
    M["SB_ROOF_AD_B"]  = K.make_pbr_mat("SB_RoofAdFM",       SB("sb_rooftop_ad_b.png"),       rough_val=0.34, emit_img=SB("sb_rooftop_ad_b.png"),       emit_val=0.55, use_vcol=False)
    M["PS2_ASPHALT"]   = K.make_pbr_mat("PS2_AsphaltWorn",   SB("ps2_asphalt_worn.png"),      rough_val=0.90, use_vcol=False)
    M["PS2_SIDEWALK"]  = K.make_pbr_mat("PS2_SidewalkGrit",  SB("ps2_sidewalk_grit.png"),     rough_val=0.88, use_vcol=False)
    M["PS2_CONC"]      = K.make_pbr_mat("PS2_ConcreteDirty", SB("ps2_concrete_dirty.png"),    rough_val=0.90, use_vcol=True)
    M["PS2_PAINT"]     = K.make_pbr_mat("PS2_PaintWorn",     SB("ps2_paint_worn.png"),        rough_val=0.86, use_vcol=False)
    M["PS2_RIBBED_OFF"]= K.make_pbr_mat("PS2_RibbedOffice",  SB("ps2_fac_ribbed_office.png"), rough_val=0.72, use_vcol=True)
    M["PS2_STONE_GRID"]= K.make_pbr_mat("PS2_CornerStone",   SB("ps2_fac_corner_stone.png"),  rough_val=0.84, use_vcol=True)
    M["PS2_STUCCO"]    = K.make_pbr_mat("PS2_StainedStucco", SB("ps2_fac_stained_stucco.png"),rough_val=0.92, use_vcol=True)
    M["PS2_SHOWA_TILE"]= K.make_pbr_mat("PS2_ShowaTile",     SB("ps2_fac_showa_tile.png"),    rough_val=0.84, use_vcol=True)
    M["PS2_CURTAIN"]   = K.make_pbr_mat("PS2_CurtainMuted",  SB("ps2_fac_curtain_muted.png"), rough_val=0.26, metallic=0.24, use_vcol=True)
    M["PS2_DARK_SLATE"]= K.make_pbr_mat("PS2_DarkSlate",     SB("ps2_fac_dark_slate.png"),    rough_val=0.76, metallic=0.18, use_vcol=True)
    M["PS2_STEEL"]     = K.make_pbr_mat("PS2_CharcoalSteel", color=srgb(0.18, 0.20, 0.22),    rough_val=0.52, metallic=0.38)
    M["BRONZE"]        = K.make_pbr_mat("SB_HachikoBronze",  color=srgb(0.28, 0.25, 0.18),    rough_val=0.42, metallic=0.72)
    M["GUARD_WHT"]     = K.make_pbr_mat("SB_GuardrailWhite", color=srgb(0.68, 0.69, 0.67),    rough_val=0.62, metallic=0.22)
    return M


# ---------------------------------------------------------------------------
# 1. MATHEMATICAL ZERO-OVERLAP PARCEL MASTER PLAN (40+ BUILDINGS, 9 BLOCKS!)
# ---------------------------------------------------------------------------

def get_city_parcels():
    """
    Every building parcel is defined strictly inside its city block with >=1.0m service
    separation and ZERO intrusion into any road/sidewalk or neighbor footprint!
    """
    lots = [
        # --- BLOCK 1: NW SCRAMBLE (X < -11.2, Y > 97.2) -> QFRONT + Center-Gai + 109 + 2nd Row! ---
        {"name": "LM_QFront",     "hero": "qfront", "x0": -29.5, "y0":  97.5, "x1": -11.5, "y1": 117.5, "h": 26.5},
        {"name": "LM_Shibuya109", "hero": "109",    "x0": -55.0, "y0":  97.5, "x1": -39.0, "y1": 117.5, "h": 31.0},
        {"name": "NW_Koen2",      "x0": -29.5, "y0": 119.5, "x1": -11.5, "y1": 139.0, "h": 28.0, "style": "ribbed_office", "street_faces": ["E"],      "shop_type": "lobby",   "blade": ("E", "SB_CAMERA")},
        {"name": "NW_CenterN",    "x0": -55.0, "y0": 119.5, "x1": -38.5, "y1": 139.0, "h": 22.0, "style": "dept_stone",    "street_faces": ["S", "E"], "shop_type": "cafe",    "blade": ("E", "SB_KARAOKE")},
        {"name": "NW_WestEdge",   "x0": -76.0, "y0":  97.5, "x1": -57.0, "y1": 120.0, "h": 32.0, "style": "curtain_tower", "street_faces": ["S"],      "shop_type": "lobby",   "roof_ad": ("S", "SB_ROOF_AD_B")},

        # --- BLOCK 2: SW BLOCK (X < -11.2, Y = 11.5 .. 74.5) -> Dogenzaka / Koen-dori West ---
        {"name": "SW_ScramDept",  "x0": -30.0, "y0":  56.5, "x1": -11.5, "y1":  74.5, "h": 24.0, "style": "dept_stone",    "street_faces": ["N", "E"], "shop_type": "dept",    "blade": ("E", "SB_DISC"), "roof_ad": ("N", "SB_ROOF_AD_A")},
        {"name": "SW_MidZakkyo",  "x0": -28.0, "y0":  36.0, "x1": -11.5, "y1":  54.5, "h": 15.5, "style": "zakkyo_tile",   "street_faces": ["E"],      "shop_type": "ramen",   "blade": ("E", "SB_RAMEN")},
        {"name": "SW_Corner246",  "x0": -30.0, "y0":  11.5, "x1": -11.5, "y1":  34.0, "h": 29.0, "style": "ribbed_office", "street_faces": ["E", "S"], "shop_type": "lobby",   "blade": ("E", "SB_CAMERA")},
        {"name": "SW_DogenW1",    "x0": -54.0, "y0":  56.5, "x1": -32.0, "y1":  74.5, "h": 21.0, "style": "ribbed_office", "street_faces": ["N"],      "shop_type": "cafe",    "blade": ("N", "SB_KARAOKE")},
        {"name": "SW_DogenW2",    "x0": -54.0, "y0":  11.5, "x1": -32.0, "y1":  34.0, "h": 25.0, "style": "curtain_tower", "street_faces": ["S"],      "shop_type": "lobby"},
        {"name": "SW_BackMid",    "x0": -54.0, "y0":  36.0, "x1": -32.0, "y1":  54.5, "h": 19.0, "style": "zakkyo_stucco", "street_faces": ["W"],      "shop_type": "cafe"},

        # --- BLOCK 3: CENTRAL-WEST (X = 11.5 .. 37.5, Y = 11.5 .. 53.0; North Y=54..74.5 is HACHIKO PLAZA!) ---
        {"name": "CW_TokyuDept",  "x0":  11.5, "y0":  33.0, "x1":  37.0, "y1":  53.0, "h": 27.5, "style": "dept_stone",    "street_faces": ["W", "N"], "shop_type": "dept",    "roof_ad": ("W", "SB_ROOF_AD_B")},
        {"name": "CW_StaSouth",   "x0":  11.5, "y0":  11.5, "x1":  37.0, "y1":  31.0, "h": 22.0, "style": "ribbed_office", "street_faces": ["W", "S"], "shop_type": "konbini", "blade": ("S", "SB_CAMERA")},

        # --- BLOCK 4: CENTRAL-EAST SUPERBLOCK (X = 56.5 .. 94.5, Y = 11.5 .. 74.5, West of Meiji-dori!) ---
        {"name": "CE_MiyamasuW",  "x0":  56.5, "y0":  55.5, "x1":  74.5, "y1":  74.5, "h": 14.5, "style": "zakkyo_tile",   "street_faces": ["N", "W"], "shop_type": "ramen",   "blade": ("N", "SB_RAMEN")},
        {"name": "CE_MeijiNW",    "x0":  76.5, "y0":  55.5, "x1":  94.5, "y1":  74.5, "h": 25.0, "style": "dept_stone",    "street_faces": ["N", "E"], "shop_type": "dept",    "blade": ("E", "SB_DISC"), "roof_ad": ("N", "SB_ROOF_AD_A")},
        {"name": "CE_MeijiMid",   "x0":  76.5, "y0":  33.5, "x1":  94.5, "y1":  53.5, "h": 31.0, "style": "ribbed_office", "street_faces": ["E"],      "shop_type": "konbini"},
        {"name": "CE_YokoMid",    "x0":  56.5, "y0":  33.5, "x1":  74.5, "y1":  53.5, "h": 16.5, "style": "zakkyo_stucco", "street_faces": ["W"],      "shop_type": "cafe"},
        {"name": "CE_MeijiSW",    "x0":  76.5, "y0":  11.5, "x1":  94.5, "y1":  31.5, "h": 28.0, "style": "curtain_tower", "street_faces": ["E", "S"], "shop_type": "lobby",   "blade": ("E", "SB_CAMERA")},
        {"name": "CE_Route246W",  "x0":  56.5, "y0":  11.5, "x1":  74.5, "y1":  31.5, "h": 19.0, "style": "ribbed_office", "street_faces": ["S", "W"], "shop_type": "cafe"},

        # --- BLOCK 5: NORTH-CENTER (X = 11.5 .. 94.5, Y = 97.5 .. 138.0 -> North Scramble & Miyamasuzaka!) ---
        {"name": "NC_ScramNE",    "x0":  11.5, "y0":  97.5, "x1":  36.5, "y1": 117.5, "h": 26.0, "style": "dept_stone",    "street_faces": ["S", "W"], "shop_type": "dept",    "blade": ("W", "SB_DISC")},
        {"name": "NC_KoenNE",     "x0":  11.5, "y0": 119.5, "x1":  36.5, "y1": 138.0, "h": 32.0, "style": "curtain_tower", "street_faces": ["W"],      "shop_type": "lobby"},
        {"name": "NC_Miya1",      "x0":  51.5, "y0":  97.5, "x1":  66.5, "y1": 116.5, "h": 15.0, "style": "zakkyo_stucco", "street_faces": ["S"],      "shop_type": "konbini"},
        {"name": "NC_Miya2",      "x0":  68.5, "y0":  97.5, "x1":  81.0, "y1": 116.5, "h": 13.5, "style": "zakkyo_tile",   "street_faces": ["S"],      "shop_type": "ramen",   "blade": ("S", "SB_RAMEN")},
        {"name": "NC_MeijiCorner","x0":  82.5, "y0":  97.5, "x1":  94.5, "y1": 117.5, "h": 27.0, "style": "ribbed_office", "street_faces": ["S", "E"], "shop_type": "lobby",   "blade": ("S", "SB_KARAOKE"), "roof_ad": ("S", "SB_ROOF_AD_B")},
        {"name": "NC_Back2",      "x0":  51.5, "y0": 119.0, "x1":  74.0, "y1": 138.0, "h": 34.0, "style": "ribbed_office", "street_faces": ["W"],      "shop_type": "lobby"},
        {"name": "NC_Back3",      "x0":  76.0, "y0": 119.0, "x1":  94.5, "y1": 138.0, "h": 29.0, "style": "curtain_tower", "street_faces": ["E"],      "shop_type": "lobby"},

        # --- BLOCK 6: EAST OF MEIJI-DORI (X = 117.5 .. 154.0, Y = 11.5 .. 74.5) ---
        {"name": "E_MeijiNE",     "x0": 117.5, "y0":  55.5, "x1": 138.0, "y1":  74.5, "h": 29.0, "style": "ribbed_office", "street_faces": ["W", "N"], "shop_type": "lobby",   "blade": ("W", "SB_CAMERA")},
        {"name": "E_MeijiMid",    "x0": 117.5, "y0":  33.5, "x1": 136.0, "y1":  53.5, "h": 17.5, "style": "zakkyo_tile",   "street_faces": ["W"],      "shop_type": "ramen",   "blade": ("W", "SB_RAMEN")},
        {"name": "E_MeijiSE",     "x0": 117.5, "y0":  11.5, "x1": 138.0, "y1":  31.5, "h": 24.0, "style": "dept_stone",    "street_faces": ["W", "S"], "shop_type": "dept",    "roof_ad": ("W", "SB_ROOF_AD_A")},
        {"name": "E_Back1",       "x0": 140.0, "y0":  44.0, "x1": 160.0, "y1":  74.5, "h": 35.0, "style": "curtain_tower", "street_faces": ["N"],      "shop_type": "lobby"},
        {"name": "E_Back2",       "x0": 140.0, "y0":  11.5, "x1": 160.0, "y1":  41.5, "h": 28.0, "style": "ribbed_office", "street_faces": ["S"],      "shop_type": "lobby"},

        # --- BLOCK 7: NE CORNER BEYOND MEIJI-DORI & MIYAMASUZAKA (X > 117.5, Y > 97.5) ---
        {"name": "NE_Aoyama1",    "x0": 117.5, "y0":  97.5, "x1": 139.0, "y1": 118.5, "h": 31.0, "style": "curtain_tower", "street_faces": ["S", "W"], "shop_type": "lobby",   "roof_ad": ("S", "SB_ROOF_AD_A")},
        {"name": "NE_Aoyama2",    "x0": 141.0, "y0":  97.5, "x1": 162.0, "y1": 118.5, "h": 23.0, "style": "ribbed_office", "street_faces": ["S"],      "shop_type": "cafe"},

        # --- BLOCK 8 & 9: SOUTH OF ROUTE 246 (Y = -36.0 .. -11.5, X = -54 .. +158 -> Full South Canyon!) ---
        {"name": "S_West2",       "x0": -52.0, "y0": -34.0, "x1": -32.0, "y1": -11.5, "h": 24.0, "style": "ribbed_office", "street_faces": ["N"],      "shop_type": "lobby"},
        {"name": "S_West1",       "x0": -30.0, "y0": -34.0, "x1": -11.5, "y1": -11.5, "h": 27.0, "style": "dept_stone",    "street_faces": ["N", "E"], "shop_type": "dept",    "blade": ("N", "SB_DISC")},
        {"name": "S_Mid1",        "x0":  11.5, "y0": -34.0, "x1":  36.5, "y1": -11.5, "h": 22.0, "style": "ribbed_office", "street_faces": ["N", "W"], "shop_type": "cafe"},
        {"name": "S_Mid2",        "x0":  51.5, "y0": -34.0, "x1":  73.0, "y1": -11.5, "h": 16.0, "style": "zakkyo_stucco", "street_faces": ["N"],      "shop_type": "ramen",   "blade": ("N", "SB_RAMEN")},
        {"name": "S_Mid3",        "x0":  75.0, "y0": -34.0, "x1":  94.5, "y1": -11.5, "h": 30.0, "style": "curtain_tower", "street_faces": ["N", "E"], "shop_type": "lobby",   "roof_ad": ("N", "SB_ROOF_AD_B")},
        {"name": "S_East1",       "x0": 117.5, "y0": -34.0, "x1": 139.0, "y1": -11.5, "h": 26.0, "style": "dept_stone",    "street_faces": ["N", "W"], "shop_type": "dept"},
        {"name": "S_East2",       "x0": 141.0, "y0": -34.0, "x1": 162.0, "y1": -11.5, "h": 32.0, "style": "ribbed_office", "street_faces": ["N"],      "shop_type": "lobby"},
    ]
    return lots


def assert_zero_overlaps(lots):
    """Mathematically prove ZERO buildings intersect each other OR intrude into any main avenue!"""
    for i in range(len(lots)):
        a = lots[i]
        assert a["x1"] > a["x0"] + 2.0 and a["y1"] > a["y0"] + 2.0, f"Invalid lot {a['name']}"
        # Must NOT overlap any of the 4 main 22m street corridors!
        for rx in (X_WEST, X_EAST):
            assert a["x1"] <= rx - WALK_HW or a["x0"] >= rx + WALK_HW, f"Lot {a['name']} intrudes road X={rx}!"
        for ry in (Y_SOUTH, Y_NORTH):
            assert a["y1"] <= ry - WALK_HW or a["y0"] >= ry + WALK_HW, f"Lot {a['name']} intrudes road Y={ry}!"
        for j in range(i + 1, len(lots)):
            b = lots[j]
            ox = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])
            oy = min(a["y1"], b["y1"]) - max(a["y0"], b["y0"])
            assert ox <= 0.0 or oy <= 0.0, f"OVERLAP DETECTED: {a['name']} <-> {b['name']} ({ox:.2f}m x {oy:.2f}m)!"
    print(f"ZERO-OVERLAP AUDIT PASSED: {len(lots)} city parcels mathematically verified (0 collisions, 0 road intrusions)!")


# ---------------------------------------------------------------------------
# 2. 4-AVENUE ROAD GRID, 4 REAL INTERSECTIONS, SIDEWALKS & URBAN FURNITURE
# ---------------------------------------------------------------------------

def build_road_grid(M, col):
    """Build the 4 intersecting 14m Tokyo avenues + 5-way Shibuya Scramble + 9 block sidewalk islands!"""
    # Continuous base ground strictly below roadways (-0.28m) -> ZERO void under any horizon!
    K.make_arch_box("SB_WorldBase", (48.0, 46.0, -0.38), (340.0, 280.0, 0.24), M["PS2_ASPHALT"], col, uv_tile=18.0, vcol_ao=False)
    # 4 Main Avenues (strictly staggered Z by 0.003m so East-West & North-South NEVER Z-fight!)
    K.make_arch_box("SB_Ave_North", (48.0, Y_NORTH, -0.118), (245.0, ROAD_HW * 2.0, 0.24), M["PS2_ASPHALT"], col, uv_tile=7.0, vcol_ao=False)
    K.make_arch_box("SB_Ave_South", (48.0, Y_SOUTH, -0.118), (245.0, ROAD_HW * 2.0, 0.24), M["PS2_ASPHALT"], col, uv_tile=7.0, vcol_ao=False)
    K.make_arch_box("SB_Ave_West",  (X_WEST, 46.0, -0.122), (ROAD_HW * 2.0, 215.0, 0.24), M["PS2_ASPHALT"], col, uv_tile=7.0, vcol_ao=False)
    K.make_arch_box("SB_Ave_East",  (X_EAST, 46.0, -0.122), (ROAD_HW * 2.0, 215.0, 0.24), M["PS2_ASPHALT"], col, uv_tile=7.0, vcol_ao=False)
    # Central Yokocho cross-alley (X = 48..55, Y = 11..75)
    K.make_arch_box("SB_Alley_Mid", (51.0, 43.0, -0.124), (9.0, 68.0, 0.24), M["PS2_ASPHALT"], col, uv_tile=5.5, vcol_ao=False)

    # Raised Gritty Concrete Sidewalk Islands for ALL 9 City Blocks (flush at Z = +0.18m!)
    islands = [
        ("SW_Blk_NW", -78.0,  93.0, -7.2, 144.0),
        ("SW_Blk_NC",   7.2,  93.0, 98.8, 144.0),
        ("SW_Blk_NE", 113.2,  93.0, 166.0, 144.0),
        ("SW_Blk_SW", -78.0,   7.2, -7.2,  78.8),
        ("SW_Blk_CW",   7.2,   7.2, 46.5,  78.8),
        ("SW_Blk_CE",  55.5,   7.2, 98.8,  78.8),
        ("SW_Blk_E",  113.2,   7.2, 166.0, 78.8),
        ("SW_Blk_S1", -78.0, -38.0, -7.2,  -7.2),
        ("SW_Blk_S2",   7.2, -38.0, 98.8,  -7.2),
        ("SW_Blk_S3", 113.2, -38.0, 166.0, -7.2),
    ]
    for name, x0, y0, x1, y1 in islands:
        K.make_arch_box(name, ((x0 + x1) * 0.5, (y0 + y1) * 0.5, 0.09), (x1 - x0, y1 - y0, 0.18), M["PS2_SIDEWALK"], col, uv_tile=3.2, vcol_ao=False)

    # Worn Road Markings along ALL 4 Avenues (double centerlines + dashed lane dividers + edge lines!)
    for ry, tag in [(Y_NORTH, "N"), (Y_SOUTH, "S")]:
        for x0, x1 in [(-64, -13), (13, 93), (119, 164)]:
            cx, L = (x0 + x1) * 0.5, x1 - x0
            for dy in (-0.18, 0.18, -6.55, 6.55):
                K.make_arch_box(f"RM_{tag}_{x0}_{dy:.2f}", (cx, ry + dy, 0.010), (L, 0.15, 0.01), M["PS2_PAINT"], col, vcol_ao=False)
            for dx in range(int(x0) + 3, int(x1) - 3, 7):
                for ly in (-3.5, 3.5):
                    K.make_arch_box(f"RD_{tag}_{dx}_{ly:.1f}", (dx, ry + ly, 0.010), (3.0, 0.14, 0.01), M["PS2_PAINT"], col, vcol_ao=False)
    for rx, tag in [(X_WEST, "W"), (X_EAST, "E")]:
        for y0, y1 in [(-46, -13), (13, 73), (99, 138)]:
            cy, L = (y0 + y1) * 0.5, y1 - y0
            for dx in (-0.18, 0.18, -6.55, 6.55):
                K.make_arch_box(f"RM_{tag}_{y0}_{dx:.2f}", (rx + dx, cy, 0.010), (0.15, L, 0.01), M["PS2_PAINT"], col, vcol_ao=False)
            for dy in range(int(y0) + 3, int(y1) - 3, 7):
                for lx in (-3.5, 3.5):
                    K.make_arch_box(f"RD_{tag}_{dy}_{lx:.1f}", (rx + lx, dy, 0.010), (0.14, 3.0, 0.01), M["PS2_PAINT"], col, vcol_ao=False)

    # Crosswalks at ALL 4 Intersections + ICONIC 5-WAY DIAGONAL SHIBUYA SCRAMBLE at (0, 86)!
    for ix, iy, is_scramble in [(X_WEST, Y_NORTH, True), (X_EAST, Y_NORTH, False), (X_EAST, Y_SOUTH, False), (X_WEST, Y_SOUTH, False)]:
        for sx in (ix - 10.5, ix + 10.5):
            for k in range(11):
                K.make_arch_box(f"ZW_{ix:.0f}_{iy:.0f}_{sx:.0f}_{k}", (sx, iy - 5.5 + k * 1.1, 0.013), (3.8, 0.50, 0.01), M["PS2_PAINT"], col, vcol_ao=False)
        for sy in (iy - 10.5, iy + 10.5):
            for k in range(11):
                K.make_arch_box(f"ZN_{ix:.0f}_{iy:.0f}_{sy:.0f}_{k}", (ix - 5.5 + k * 1.1, sy, 0.013), (0.50, 3.8, 0.01), M["PS2_PAINT"], col, vcol_ao=False)
        if is_scramble:
            # Iconic Shibuya Diagonal Scramble Crosswalk (SE Hachiko -> NW QFRONT!)
            for k in range(-8, 9):
                t = k * 1.16
                K.make_arch_box(f"ZDiag1_{k}", (ix + t * 0.707, iy - t * 0.707, 0.014), (0.54, 4.2, 0.01), M["PS2_PAINT"], col, rot=(0, 0, -math.pi * 0.25), vcol_ao=False)
            # Secondary diagonal crossing (SW Dept -> NE Corner!)
            for k in range(-7, 8):
                t = k * 1.20
                K.make_arch_box(f"ZDiag2_{k}", (ix + t * 0.707, iy + t * 0.707, 0.014), (0.50, 3.2, 0.01), M["PS2_PAINT"], col, rot=(0, 0,  math.pi * 0.25), vcol_ao=False)

    # Horizontal Charcoal-Steel Japanese Traffic Signals at ALL 4 Intersections + Streetlamps + Guardrails!
    for ix, iy in [(X_WEST, Y_NORTH), (X_EAST, Y_NORTH), (X_EAST, Y_SOUTH), (X_WEST, Y_SOUTH)]:
        for dx, dy, arm_dx, arm_dy in [(8.0, 8.0, -5.0, 0.0), (-8.0, -8.0, 5.0, 0.0), (-8.0, 8.0, 0.0, -5.0), (8.0, -8.0, 0.0, 5.0)]:
            px, py = ix + dx, iy + dy
            K.make_cyl(f"SigP_{px:.0f}_{py:.0f}", (px, py, 3.3), 0.12, 6.4, M["PS2_STEEL"], col, segs=8)
            K.make_tube(f"SigA_{px:.0f}_{py:.0f}", (px, py, 5.65), (px + arm_dx, py + arm_dy, 5.65), 0.055, M["PS2_STEEL"], col, segs=6)
            bx, by = px + arm_dx * 0.55, py + arm_dy * 0.55
            sz = (1.32, 0.36, 0.38) if abs(arm_dx) > 0.5 else (0.36, 1.32, 0.38)
            K.make_arch_box(f"SigB_{px:.0f}_{py:.0f}", (bx, by, 5.65), sz, M["PS2_STEEL"], col)
            for idx_l, (off, lmat) in enumerate([(-0.36, M["TK_YAJI_GRN"]), (0.0, M["LANTERN"]), (0.36, M["BEACON_RED"])]):
                lx = bx + (off if abs(arm_dx) > 0.5 else 0.0)
                ly = by + (0.0 if abs(arm_dx) > 0.5 else off)
                K.make_cyl(f"SigL_{px:.0f}_{py:.0f}_{idx_l}", (lx, ly, 5.65), 0.11, 0.42, lmat, col, segs=8,
                           rot=(math.pi * 0.5, 0, 0) if abs(arm_dx) > 0.5 else (0, math.pi * 0.5, 0))

    # Pedestrian guardrails + dark charcoal streetlamps + Zelkova street trees along ALL 4 avenues!
    for x in range(18, 88, 18):
        for ry in (Y_NORTH, Y_SOUTH):
            for sgn in (-1.0, 1.0):
                K.make_cyl(f"LP_EW_{x}_{ry:.0f}_{sgn:.0f}", (x, ry + sgn * 7.8, 3.3), 0.09, 6.4, M["PS2_STEEL"], col, segs=8)
                K.make_tube(f"LA_EW_{x}_{ry:.0f}_{sgn:.0f}", (x, ry + sgn * 7.8, 6.2), (x, ry + sgn * 5.9, 6.45), 0.032, M["PS2_STEEL"], col, segs=5)
                K.make_arch_box(f"LH_EW_{x}_{ry:.0f}_{sgn:.0f}", (x, ry + sgn * 5.8, 6.42), (0.26, 0.62, 0.10), M["LANTERN"], col, vcol_ao=False)
    for y in range(22, 68, 18):
        for rx in (X_WEST, X_EAST):
            for sgn in (-1.0, 1.0):
                K.make_cyl(f"LP_NS_{rx:.0f}_{y}_{sgn:.0f}", (rx + sgn * 7.8, y, 3.3), 0.09, 6.4, M["PS2_STEEL"], col, segs=8)
                K.make_tube(f"LA_NS_{rx:.0f}_{y}_{sgn:.0f}", (rx + sgn * 7.8, y, 6.2), (rx + sgn * 5.9, y, 6.45), 0.032, M["PS2_STEEL"], col, segs=5)
                K.make_arch_box(f"LH_NS_{rx:.0f}_{y}_{sgn:.0f}", (rx + sgn * 5.8, y, 6.42), (0.62, 0.26, 0.10), M["LANTERN"], col, vcol_ao=False)
    # Lush deep-green Zelkova trees along all 4 avenues & Hachiko Plaza
    tree_spots = [
        (16, 72), (24, 72), (32, 72), (62, 94.5), (84, 94.5), (64, 77.5), (84, 77.5),
        (-9.0, 32), (-9.0, 56), (9.0, 26), (97.5, 28), (97.5, 58), (114.5, 34), (114.5, 62),
        (24, -8.8), (64, -8.8), (86, -8.8), (62, 8.8), (84, 8.8),
    ]
    for idx, (tx, ty) in enumerate(tree_spots):
        TK.add_zelkova_tree(M, col, f"SB_Tree_{idx}", (tx, ty, 0.18), scale=1.10, seed=300 + idx)


def add_bus_stop_marker(M, col, idx, loc, rot_z, stop_mat):
    """Toei Bus 都01 stop totem + shelter + tactile tenji tiles oriented along ANY avenue direction!"""
    emp = K.make_parent_empty(f"SB_BusStop_{idx}", loc, rot_z, col)
    parts = [
        K.make_arch_box(f"BS_Base_{idx}", (2.4, 0.0, 0.30), (0.46, 0.46, 0.24), M["PS2_CONC"], col),
        K.make_cyl(f"BS_Pole_{idx}", (2.4, 0.0, 1.60), 0.044, 2.55, M["TK_TOEI_GRN"], col, segs=8),
        K.make_arch_box(f"BS_Box_{idx}", (2.4, 0.0, 1.56), (0.54, 0.16, 1.04), M["TK_TOEI_GRN"], col),
        TK.make_quad_front(f"BS_FaceF_{idx}", 0.50, 0.98, stop_mat, col, loc=(2.4, -0.09, 1.56)),
        TK.make_quad_front(f"BS_FaceB_{idx}", 0.50, 0.98, stop_mat, col, loc=(2.4,  0.09, 1.56), flip=True),
        K.make_cyl(f"BS_Glow_{idx}", (2.4, 0.0, 3.00), 0.09, 0.14, M["TK_TOEI_GLOW"], col, segs=10),
        K.make_arch_box(f"BS_Roof_{idx}", (-1.2, 0.75, 2.72), (3.9, 1.45, 0.08), M["BUS_SHELTER_GRN"], col, rot=(0.06, 0, 0)),
        K.make_arch_box(f"BS_Glass_{idx}", (-1.2, 1.35, 1.42), (3.4, 0.03, 1.65), M["TK_SH_GLASS"], col, vcol_ao=False),
        K.make_arch_box(f"BS_Bench_{idx}", (-1.2, 0.95, 0.58), (2.3, 0.42, 0.06), M["WOOD_WARM"], col),
    ]
    for dx in (-2.9, -1.2, 0.5):
        parts.append(K.make_cyl(f"BS_Post_{idx}_{dx:.1f}", (dx, 1.35, 1.42), 0.04, 2.50, M["PS2_STEEL"], col, segs=6))
    for k in range(-3, 4):
        parts.append(K.make_arch_box(f"BS_Tenji_{idx}_{k}", (k * 0.85, -0.22, 0.19), (0.76, 0.36, 0.015), M["TENJI_TILE"], col, vcol_ao=False))
    for p in parts:
        p.parent = emp


def build_special_landmarks(M, col):
    """JR Yamanote Viaduct + 3-Car E231 Train (X=42.5), Shuto Expwy 3 (Y=0), Center-Gai Arch & Hachiko Plaza!"""
    # 1. Center-Gai Glowing Neon Arch spanning clean pedestrian alley between QFRONT (-29.5) and 109 (-39.0)!
    cx, cy = -34.25, 98.2
    for sx in (-4.1, 4.1):
        K.make_cyl(f"CG_ArchP_{sx:.1f}", (cx + sx, cy, 3.4), 0.22, 6.8, M["PS2_STEEL"], col, segs=8)
    K.make_arch_box("CG_ArchBox", (cx, cy, 6.3), (8.8, 0.52, 1.65), M["PS2_STEEL"], col)
    TK.make_quad_front("CG_ArchF", 8.4, 1.50, M["SB_CENTERGAI"], col, loc=(cx, cy - 0.28, 6.3))
    TK.make_quad_front("CG_ArchB", 8.4, 1.50, M["SB_CENTERGAI"], col, loc=(cx, cy + 0.28, 6.3), flip=True)

    # 2. Hachiko Plaza + Bronze Hachiko + Green Aogaeru 5000 Tramcar inside clean dedicated SE Scramble lot (11.5..36, 54.5..74.5)!
    SL.build_hachiko_plaza_and_aogaeru(M, col, (23.8, 64.5, 0.0))

    # 3. JR Yamanote Line Steel Viaduct running North-South at X = 42.5 (spanning over BOTH Y=86 and Y=0!)
    emp = K.make_parent_empty("LM_JRYamanoteViaduct", (42.5, 43.0, 0.0), 0.0, col)
    parts = [
        K.make_arch_box("JR_Deck", (0, 0, 6.35), (10.6, 170.0, 0.90), M["PS2_STEEL"], col),
        K.make_arch_box("JR_GirdW", (-4.9, 0, 6.60), (0.75, 170.0, 1.75), M["PS2_STEEL"], col),
        K.make_arch_box("JR_GirdE", ( 4.9, 0, 6.60), (0.75, 170.0, 1.75), M["PS2_STEEL"], col),
    ]
    # Heavily stained concrete piers tucked strictly inside block intervals (NEVER blocking Y=0 or Y=86 roads!)
    for py in (-62.0, -24.0, 22.0, 64.0, 108.0, 146.0):
        parts.append(K.make_arch_box(f"JR_Pier_{py:.0f}", (0, py - 43.0, 3.1), (9.8, 3.6, 6.2), M["PS2_CONC"], col, uv_tile=4.5))
    # Underpass fluorescent lights over BOTH North Avenue (Y=86) & South Avenue (Y=0)!
    for uy in (0.0, 86.0):
        for dy in (-4.2, 0.0, 4.2):
            parts.append(K.make_arch_box(f"JR_UL_{uy:.0f}_{dy:.1f}", (0, uy - 43.0 + dy, 5.82), (8.2, 0.22, 0.08), M["TK_FLUOR_WHT"], col, vcol_ao=False))
    # Overhead steel catenary frames + 4-Car JR East E231-500 Yamanote Green Commuter Train!
    for py in (-14.0, 14.0, 42.0, 70.0, 98.0):
        ly = py - 43.0
        parts.append(K.make_arch_box(f"JR_CatW_{py:.0f}", (-5.0, ly, 9.8), (0.30, 0.30, 5.6), M["PS2_STEEL"], col))
        parts.append(K.make_arch_box(f"JR_CatE_{py:.0f}", ( 5.0, ly, 9.8), (0.30, 0.30, 5.6), M["PS2_STEEL"], col))
        parts.append(K.make_arch_box(f"JR_CatT_{py:.0f}", ( 0.0, ly, 12.4), (10.6, 0.34, 0.40), M["PS2_STEEL"], col))
    for ci, cy_tr in enumerate((62.0, 77.0, 92.0, 107.0)):
        ly = cy_tr - 43.0
        parts.append(K.make_arch_box(f"JR_Car_{ci}", (-2.1, ly, 8.65), (2.92, 14.2, 3.05), M["SILVER_ALU"], col, bevel=0.10))
        parts.append(TK.make_quad_front(f"JR_CSW_{ci}", 13.8, 2.72, M["SB_YAMANOTE"], col, loc=(-3.58, ly, 8.65), rot=(0, 0, -math.pi * 0.5)))
        parts.append(TK.make_quad_front(f"JR_CSE_{ci}", 13.8, 2.72, M["SB_YAMANOTE"], col, loc=(-0.62, ly, 8.65), rot=(0, 0,  math.pi * 0.5)))
        parts.append(K.make_arch_box(f"JR_CAC_{ci}", (-2.1, ly, 10.30), (1.75, 4.2, 0.32), M["TK_AC_BODY"], col))
    for p in parts:
        p.parent = emp

    # 4. Elevated Shuto Expressway Route 3 running East-West right above Route 246 (Y = 0, Z = 11.2m -> clears JR tracks cleanly!)
    se = K.make_parent_empty("LM_ShutoExpwy3", (52.0, Y_SOUTH, 0.0), 0.0, col)
    sp = [
        K.make_arch_box("SH_Deck",  (0, 0, 11.6), (220.0, 14.2, 1.45), M["PS2_CONC"], col, uv_tile=8.0),
        K.make_arch_box("SH_WallN", (0,  6.85, 12.95), (220.0, 0.52, 1.35), M["PS2_CONC"], col, uv_tile=8.0),
        K.make_arch_box("SH_WallS", (0, -6.85, 12.95), (220.0, 0.52, 1.35), M["PS2_CONC"], col, uv_tile=8.0),
    ]
    for px in (-42.0, 22.0, 68.0, 126.0):
        sp.append(K.make_arch_box(f"SH_PierN_{px:.0f}", (px - 52.0,  8.6, 5.8), (1.9, 1.9, 11.6), M["PS2_CONC"], col, uv_tile=5.0))
        sp.append(K.make_arch_box(f"SH_PierS_{px:.0f}", (px - 52.0, -8.6, 5.8), (1.9, 1.9, 11.6), M["PS2_CONC"], col, uv_tile=5.0))
        sp.append(K.make_arch_box(f"SH_Cap_{px:.0f}",   (px - 52.0,  0.0, 10.5), (2.2, 19.2, 1.2), M["PS2_CONC"], col))
    # Overhead Blue Route 246 Arterial Gantry approaching Meiji-dori / Route 246 corner!
    sp.append(K.make_arch_box("SH_GantBox", (40.0, -2.5, 8.2), (0.20, 4.8, 2.35), M["PS2_STEEL"], col))
    sp.append(TK.make_quad_front("SH_GantFace", 4.65, 2.22, M["SB_GANTRY"], col, loc=(40.12, -2.5, 8.2), rot=(0, 0, math.pi * 0.5)))
    for p in sp:
        p.parent = se


# ---------------------------------------------------------------------------
# 3. FAST INSTANCED CROWD (54 CITIZENS!) & 12 VEHICLES FOR CYCLES QA RENDERS
# ---------------------------------------------------------------------------

def import_template_collection(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in bpy.data.objects if o not in before]
    for o in list(objs):
        if o.type == "MESH" and (o.name.startswith("Icosphere") or "Bone" in o.name or "WGT" in o.name):
            bpy.data.objects.remove(o, do_unlink=True)
            objs.remove(o)
    return objs


def place_instanced_actor(template_objs, loc, rot_z, col, tag):
    """Lightning-fast mesh-data instancing so 54 Shibuya pedestrians + 12 vehicles render in seconds!"""
    emp = bpy.data.objects.new(tag, None)
    col.objects.link(emp)
    emp.location = loc
    emp.rotation_mode = "XYZ"
    emp.rotation_euler = (0.0, 0.0, rot_z)
    for src in template_objs:
        if src.type != "MESH":
            continue
        dup = bpy.data.objects.new(f"{tag}_{src.name}", src.data)
        dup.matrix_world = src.matrix_world.copy()
        col.objects.link(dup)
        dup.parent = emp
    return emp


def populate_qa_crowd_and_traffic(col):
    """Populate 54 Shibuya pedestrians (26 crossing Shibuya Scramble!) + 12 vehicles across ALL 4 avenues!"""
    tmpl_col = bpy.data.collections.new("_QATemplates")
    char_paths = [
        os.path.join(REPO, "assets", "npc_nagoya_adult_psx3ds", "npc_nagoya_adult_psx3ds.glb"),
        os.path.join(REPO, "assets", "npc_nagoya_woman_psx3ds", "npc_nagoya_woman_psx3ds.glb"),
        os.path.join(REPO, "assets", "npc_jp_student_psx3ds", "npc_jp_student_psx3ds.glb"),
        os.path.join(REPO, "assets", "npc_jp_shopper_psx3ds", "npc_jp_shopper_psx3ds.glb"),
        os.path.join(REPO, "assets", "npc_jp_elder_psx3ds", "npc_jp_elder_psx3ds.glb"),
    ]
    veh_paths = {
        "bus":   os.path.join(REPO, "assets", "bus_toei_u23", "toei_bus_blue_ribbon_2005.glb"),
        "taxi":  os.path.join(REPO, "assets", "vehicles_jp_3ds", "veh_jp_taxi_crown_3ds.glb"),
        "crown": os.path.join(REPO, "assets", "vehicles_jp_3ds", "veh_jp_crown_sedan_3ds.glb"),
        "lapin": os.path.join(REPO, "assets", "vehicles_jp_3ds", "veh_jp_lapin_3ds.glb"),
    }
    char_tmpls = [import_template_collection(p) for p in char_paths]
    veh_tmpls = {k: import_template_collection(p) for k, p in veh_paths.items()}

    # 1. 12 Vehicles driving cleanly in LEFT-HAND lanes across ALL 4 avenues!
    # Local -X = forward -> rot_z: pi=East(+X), 0=West(-X), -pi/2=North(+Y), +pi/2=South(-Y)
    vehicles = [
        ("bus",   (  -4.8,  66.0, 0.02), -math.pi * 0.5),  # Hero Toei Bus heading North into Shibuya Scramble!
        ("bus",   (  22.0,  90.8, 0.02),  math.pi),        # 2nd Toei Bus heading East past Hachiko toward JR Viaduct!
        ("bus",   ( 110.8,  52.0, 0.02),  math.pi * 0.5),  # 3rd Toei Bus heading South down Meiji-dori!
        ("taxi",  (   4.4,  62.0, 0.02),  math.pi * 0.5),
        ("taxi",  (  18.0,  81.6, 0.02),  0.0),
        ("taxi",  (  72.0,  90.8, 0.02),  math.pi),
        ("crown", (  68.0,  81.6, 0.02),  0.0),
        ("crown", ( 101.6,  42.0, 0.02), -math.pi * 0.5),
        ("lapin", ( 110.8,  26.0, 0.02),  math.pi * 0.5),
        ("taxi",  (  74.0,  -4.8, 0.02),  0.0),
        ("crown", (  28.0,   4.4, 0.02),  math.pi),
        ("lapin", (  -1.8,  34.0, 0.02), -math.pi * 0.5),
    ]
    for i, (vk, loc, rz) in enumerate(vehicles):
        place_instanced_actor(veh_tmpls[vk], loc, rz, col, f"QA_Veh_{i}_{vk}")

    # 2. 54 Animated Shibuya Pedestrians (26 crossing Shibuya Scramble + 8 Hachiko Plaza + 20 Avenues/Stops!)
    rng = random.Random(2005)
    crowd = []
    # 14 crossing the iconic diagonal Shibuya Scramble crosswalk (NW <-> SE)!
    for k in range(14):
        t = -7.5 + k * 1.15
        jitter = rng.uniform(-1.6, 1.6)
        cx = t * 0.707 + jitter * 0.707
        cy = Y_NORTH - t * 0.707 + jitter * 0.707
        crowd.append((cx, cy, 0.02, -0.78 if k % 2 == 0 else 2.35))
    # 12 crossing the 4 orthogonal Shibuya Scramble zebras!
    for cx, cy, rz in [
        (-10.5, 83.2, 0.0), (-10.0, 86.4, math.pi), (-11.0, 89.0, 0.0),
        ( 10.5, 82.8, math.pi), (10.2, 85.8, 0.0), (11.0, 88.8, math.pi),
        ( -3.5, 96.5, -math.pi * 0.5), (0.8, 96.2, math.pi * 0.5), (3.8, 96.8, -math.pi * 0.5),
        ( -4.2, 75.5,  math.pi * 0.5), (0.2, 75.8, -math.pi * 0.5), (4.4, 75.2, math.pi * 0.5),
    ]:
        crowd.append((cx, cy, 0.02, rz))
    # 8 hanging out at Hachiko Plaza & Aogaeru 5000!
    for hx, hy, rz in [
        (17.5, 67.2, 0.8), (19.0, 68.5, -1.2), (16.8, 69.8, 0.2), (21.0, 66.0, 2.2),
        (24.5, 69.5, -0.6), (26.2, 68.2, 1.4), (14.5, 74.0, 0.0), (12.8, 76.2, -0.5),
    ]:
        crowd.append((hx, hy, 0.28, rz))
    # 20 strolling Miyamasuzaka, Meiji-dori, Koen-dori, Route 246 & waiting at bus stops!
    for sx, sy, rz in [
        (-9.0, 48.0, 0.0), (-9.2, 62.0, math.pi), (-8.5, 22.0, 0.0), (8.8, 42.0, math.pi),
        (60.0, 94.5, math.pi * 0.5), (65.0, 94.2, -math.pi * 0.5), (72.0, 95.0, 0.0), (74.5, 95.2, 0.2),
        (62.0, 77.2, math.pi * 0.5), (82.0, 77.5, -math.pi * 0.5), (97.5, 64.0, 0.0), (97.2, 46.0, math.pi),
        (114.5, 52.0, 0.0), (114.8, 38.0, math.pi), (114.2, 24.0, 0.0), (97.5, 22.0, 0.0),
        (78.0, -8.8, math.pi * 0.5), (64.0, 8.8, -math.pi * 0.5), (28.0, -8.8, math.pi * 0.5), (18.0, -8.5, 0.0),
    ]:
        crowd.append((sx, sy, 0.18, rz))

    for i, (px, py, pz, rz) in enumerate(crowd):
        place_instanced_actor(char_tmpls[i % len(char_tmpls)], (px, py, pz), rz, col, f"QA_Ped_{i:02d}")

    # Clean up raw template meshes from scene collection so they don't float at (0,0,0)!
    for grp in char_tmpls + list(veh_tmpls.values()):
        for o in grp:
            for c in list(o.users_collection):
                c.objects.unlink(o)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = bpy.data.collections.new("ShibuyaLoopCity")
    scene.collection.children.link(col)

    M = K.create_material_palette()
    register_materials(M)

    lots = get_city_parcels()
    assert_zero_overlaps(lots)

    build_road_grid(M, col)
    build_special_landmarks(M, col)

    # 4 Active Toei Bus 都01 Stops along ALL 4 legs of the loop (left sidewalk of each direction!)
    add_bus_stop_marker(M, col, 1, ( -8.2, 58.0, 0.0),  math.pi * 0.5, M["SB_STOP_01"])  # Leg 1 Northbound: 渋谷駅前
    add_bus_stop_marker(M, col, 2, ( 68.0, 94.2, 0.0),  0.0,           M["SB_STOP_02"])  # Leg 2 Eastbound:  宮益坂
    add_bus_stop_marker(M, col, 3, (114.2, 44.0, 0.0), -math.pi * 0.5, M["SB_STOP_03"])  # Leg 3 Southbound: 渋谷警察署前
    add_bus_stop_marker(M, col, 4, ( 26.0, -8.2, 0.0),  math.pi,       M["SB_STOP_01"])  # Leg 4 Westbound:  渋谷駅西口

    for lot in lots:
        hero = lot.get("hero")
        if hero == "qfront":
            SGB.build_hero_qfront_in_lot(M, col, lot["x0"], lot["y0"], lot["x1"], lot["y1"])
        elif hero == "109":
            SGB.build_hero_109_in_lot(M, col, lot["x0"], lot["y0"], lot["x1"], lot["y1"])
        else:
            SGB.build_parcel_building(M, col, lot)

    tot_tris = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in col.objects if o.type == "MESH")
    print("=" * 74)
    print(f"SHIBUYA 2005 4-INTERSECTION LOOP CITY BUILT: {tot_tris} tris ({len(col.objects)} meshes)")
    print(f"  Parcels: {len(lots)} non-overlapping buildings (EVERY street face has 3D entrance!)")
    print("  Loop: Shibuya Scramble (0,86) -> Miyamasuzaka/Meiji (106,86) -> Route 246 (106,0) -> West Exit (0,0)")
    print("=" * 74)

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
    print("EXPORTED STATIC SHIBUYA LOOP GLB ->", glb_path)

    # Populate 54 Pedestrians + 12 Vehicles for QA Renders!
    prev_col = bpy.data.collections.new("QACrowdAndTraffic")
    scene.collection.children.link(prev_col)
    populate_qa_crowd_and_traffic(prev_col)

    TK.setup_daylight_cycles(scene)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "scene_shibuya_to01.blend"))

    # 5 MANDATORY QA RENDERS ACROSS ALL 4 INTERSECTIONS OF THE LOOP:
    # 1. Shibuya Scramble Crossing Crowd Hero (Diagonal crossing w/ 26+ pedestrians, QFRONT, 109, Center-Gai, Toei Bus!)
    TK.render_cam(scene, "render_shibuya_scramble_hero.png",  ( 16.5,  68.0,  9.5), (-14.0,  98.0, 7.5), lens=24.0)
    # 2. Street-level Koen-dori Approach North into Shibuya Scramble (Bus + Crowd + QFRONT + 109 + Dept Store entrances!)
    TK.render_cam(scene, "render_shibuya_109_qfront.png",     ( -2.0,  46.0,  2.4), ( -8.0, 102.0, 9.0), lens=26.0)
    # 3. Turning East at Scramble past Hachiko Plaza & Aogaeru toward JR Yamanote Viaduct + 4-Car Green E231 Train!
    TK.render_cam(scene, "render_shibuya_yamanote_bus.png",   (  2.0,  89.5,  2.3), ( 60.0,  85.0, 5.5), lens=26.0)
    # 4. Turning South onto Meiji-dori Street Canyon (Dense stepped office towers, Shenmue balconies, 3D entrances & Bus!)
    TK.render_cam(scene, "render_shibuya_miyamasuzaka.png",   (105.0,  78.0,  3.2), (106.0,  14.0, 6.5), lens=28.0)
    # 5. Route 246 Westbound under Elevated Shuto Expressway 3 + JR Yamanote Viaduct + Blue Gantry!
    TK.render_cam(scene, "render_shibuya_hachiko_plaza.png",  ( 96.0,  -3.2,  2.5), ( 32.0,   1.0, 5.5), lens=26.0)
    print("ALL 5 SHIBUYA 4-INTERSECTION LOOP QA RENDERS COMPLETE!")


if __name__ == "__main__":
    main()
