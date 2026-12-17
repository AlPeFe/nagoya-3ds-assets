#!/usr/bin/env python3
"""
Shibuya 2005 Landmark & Architectural Kit (Blender 5.3)
=======================================================
Modular 3D Blender generators for iconic Shibuya & Route 都01 buildings —
strictly zero flat cardboard stickers: every ground-floor storefront has real
1.6-2.3m physical recessed 3D interiors behind transparent glass, curved towers
(Shibuya 109, QFRONT), JR Yamanote steel viaduct + E231 train, Hachiko Aogaeru
5000 tramcar, Center-Gai neon arch, and 6 distinct Miyamasuzaka/Aoyama buildings.
"""

import math
import bmesh
import bpy
from mathutils import Vector, Matrix

import nagoya_arch_kit as K
import build_tokyo2005_asakusa_block as TK


def make_cyl_uv_band(name, loc, radius, height, segs, mat, col, rot_z=0.0, arc_start=-math.pi * 0.45, arc_end=math.pi * 0.45):
    """Curved cylindrical facade / wrap-around screen or crown banner with clean 0..1 UVs."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    hh = height * 0.5
    ring_b, ring_t = [], []
    for i in range(segs + 1):
        t = i / float(segs)
        ang = arc_start + t * (arc_end - arc_start)
        x = math.sin(ang) * radius
        y = -math.cos(ang) * radius
        ring_b.append(bm.verts.new((x, y, -hh)))
        ring_t.append(bm.verts.new((x, y,  hh)))
    for i in range(segs):
        f = bm.faces.new((ring_b[i], ring_b[i + 1], ring_t[i + 1], ring_t[i]))
        u0, u1 = i / float(segs), (i + 1) / float(segs)
        for lp, uv in zip(f.loops, [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)]):
            lp[uv_l].uv = uv
    return K.finish_mesh(name, bm, mat, col, loc=loc, rot=(0, 0, rot_z))


def build_shibuya_109_tower(M, col, loc, rot_z=0.0):
    """
    ICONIC SHIBUYA 109 CYLINDRICAL TOWER (H = 31m):
      - Stepped 16-sided metallic/cream drum tower with recessed dark horizontal glass bands
      - Twin angled side wings framing the central cylindrical atrium
      - Glowing curved wrap-around crimson/white "109 SHIBUYA" rooftop crown!
      - Real recessed 3D curved boutique entrance arcade at ground level!
    """
    emp = K.make_parent_empty("LM_Shibuya109", loc, rot_z, col)
    parts = []
    # Base podium + recessed glowing boutique arcade
    parts.append(K.make_cyl("S109_Core1F", (0, 0, 2.2), 6.2, 4.4, M["TK_SHOP_INT_W"], col, segs=18))
    parts.append(K.make_cyl("S109_Glass1F", (0, 0, 2.2), 7.25, 4.1, M["TK_SHOP_GLASS"], col, segs=18))
    parts.append(K.make_cyl("S109_Canopy", (0, 0, 4.55), 8.2, 0.48, M["SILVER_ALU"], col, segs=18))
    parts.append(K.make_cyl("S109_Fluor1F", (0, 0, 4.18), 6.9, 0.14, M["TK_FLUOR_WARM"], col, segs=16))
    # Main cylindrical drum (2F-8F) with alternating brushed silver spandrels & glass curtain bands!
    for fl in range(6):
        zc = 6.4 + fl * 3.45
        parts.append(K.make_cyl(f"S109_Glass_{fl}", (0, 0, zc), 7.22, 2.25, M["SB_CURTAIN"], col, segs=18))
        parts.append(K.make_cyl(f"S109_Band_{fl}",  (0, 0, zc + 1.68), 7.52, 1.25, M["CLINIC_WHITE"], col, segs=18))
    # Vertical structural aluminum fins around the cylinder (gives unmistakable 109 rib rhythm!)
    for k in range(12):
        ang = (k / 12.0) * 2.0 * math.pi
        fx, fy = math.sin(ang) * 7.56, -math.cos(ang) * 7.56
        parts.append(K.make_arch_box(f"S109_Fin_{k}", (fx, fy, 15.2), (0.28, 0.38, 21.0), M["SILVER_ALU"], col, rot=(0, 0, ang)))
    # Iconic Rooftop Drum Crown w/ glowing "109 SHIBUYA" wrap-around logo facing straight into Shibuya Scramble!
    parts.append(K.make_cyl("S109_CrownDrum", (0, 0, 28.4), 7.15, 4.4, M["CLINIC_WHITE"], col, segs=20))
    parts.append(make_cyl_uv_band("S109_CrownLogo", (0, 0, 28.4), 7.28, 4.1, 14, M["SB_109_CROWN"], col, rot_z=0.52, arc_start=-0.95, arc_end=0.95))
    parts.append(K.make_cyl("S109_CrownCap", (0, 0, 30.85), 7.45, 0.55, M["SLATE_MODERN"], col, segs=20))
    # Twin angled commercial side wings behind the central drum (authentic triangular Shibuya 109 plot!)
    parts.append(K.make_arch_box("S109_WingL", (-8.8, 6.2, 13.5), (10.5, 11.0, 27.0), M["CLINIC_WHITE"], col, rot=(0, 0,  0.34), uv_tile=2.8))
    parts.append(K.make_arch_box("S109_WingR", ( 8.8, 6.2, 13.5), (10.5, 11.0, 27.0), M["MANSION_T2"],   col, rot=(0, 0, -0.34), uv_tile=2.8))
    for p in parts:
        p.parent = emp
    return emp


def build_qfront_building(M, col, loc, rot_z=0.0):
    """
    ICONIC SHIBUYA QFRONT / TSUTAYA BUILDING (NW corner of Shibuya Scramble, H = 26m):
      - Real 2.3m recessed 1F TSUTAYA bookstore/cafe w/ bookshelves, warm lighting & aluminum mullions
      - Panoramic 2F Starbucks-style overlook glass lounge with warm interior ceiling glow
      - Giant curved glowing LED Jumbotron Screen ("SHIBUYA TV · 都01") dominating the Scramble!
      - Glass curtain-wall upper tower + rooftop architectural frame!
    """
    emp = K.make_parent_empty("LM_QFront", loc, rot_z, col)
    parts = []
    # Main sleek glass curtain-wall mass (2F-7F) + 1F U-shaped recessed shell
    parts.append(K.make_arch_box("QF_UpperBody", (0, 5.2, 14.8), (19.6, 11.2, 22.4), M["SB_CURTAIN"], col, uv_tile=3.6))
    parts.append(K.make_arch_box("QF_BaseBack",  (0, 7.6, 1.9),  (19.6, 6.4,  3.8),  M["SLATE_MODERN"], col, uv_tile=2.4))
    parts.append(K.make_arch_box("QF_BaseL",     (-8.4, 2.2, 1.9), (2.8, 4.4, 3.8),  M["SLATE_MODERN"], col))
    parts.append(K.make_arch_box("QF_BaseR",     ( 8.4, 2.2, 1.9), (2.8, 4.4, 3.8),  M["SLATE_MODERN"], col))
    # 1F Recessed glowing TSUTAYA Bookstore interior (floor, ceiling tubes, 3D media racks!)
    parts.append(K.make_arch_box("QF_IntFloor", (0, 2.2, 0.22), (14.2, 4.4, 0.10), M["TK_SHOP_INT_W"], col))
    parts.append(K.make_arch_box("QF_IntCeil",  (0, 2.2, 3.68), (14.2, 4.4, 0.10), M["TK_SHOP_INT_W"], col))
    for ly in (0.9, 2.2, 3.4):
        parts.append(K.make_arch_box(f"QF_Fluor_{ly:.1f}", (0, ly, 3.56), (12.2, 0.18, 0.06), M["TK_FLUOR_WHT"], col, vcol_ao=False))
    for rx in (-4.8, -1.8, 1.2, 4.2):
        parts.append(K.make_arch_box(f"QF_BookRack_{rx:.1f}", (rx, 2.6, 1.15), (1.8, 0.65, 1.65), M["WOOD_WARM"], col))
    for mx in (-6.8, -3.4, 0.0, 3.4, 6.8):
        parts.append(K.make_arch_box(f"QF_Mull_{mx:.1f}", (mx, -0.05, 1.9), (0.14, 0.18, 3.6), M["OFFICE_ALU"], col))
    parts.append(TK.make_quad_front("QF_Glass1F", 14.0, 3.5, M["TK_SHOP_GLASS"], col, loc=(0, -0.05, 1.9)))
    # Iconic Blue & Yellow TSUTAYA 1F/2F Fascia + Glowing 2F Overlook Lounge Band
    parts.append(K.make_arch_box("QF_TsutayaBox", (0, -0.42, 4.25), (17.2, 0.72, 1.38), M["SLATE_MODERN"], col))
    parts.append(TK.make_quad_front("QF_TsutayaSign", 16.8, 1.28, M["SB_TSUTAYA"], col, loc=(0, -0.80, 4.25)))
    # Warm glowing 2F Shibuya Overlook Cafe window band!
    parts.append(TK.make_quad_front("QF_Cafe2F", 15.6, 2.65, M["KISSA_WIN"], col, loc=(0, -0.44, 6.65)))
    parts.append(K.make_arch_box("QF_CafeMullTop", (0, -0.52, 8.05), (16.4, 0.35, 0.24), M["OFFICE_ALU"], col))
    # GIANT CURVED GLOWING LED JUMBOTRON SCREEN (Z = 9.0 .. 18.2m — 100% unclipped proudly proud of frame!)
    parts.append(K.make_arch_box("QF_ScreenFrame", (0, -0.25, 13.8), (15.8, 0.55, 9.6), M["IRON"], col, bevel=0.05))
    parts.append(make_cyl_uv_band("QF_Jumbotron", (0, 25.4, 13.8), 26.55, 8.9, 14, M["SB_QFRONT_SCR"], col, arc_start=-0.275, arc_end=0.275))
    # Sleek rooftop steel crown frame + glowing cornice
    parts.append(K.make_arch_box("QF_CrownFrame", (0, 5.2, 26.6), (20.2, 11.8, 1.15), M["SLATE_MODERN"], col))
    parts.append(K.make_arch_box("QF_RoofSign", (0, -0.45, 22.8), (14.8, 0.55, 3.8), M["IRON"], col))
    parts.append(TK.make_quad_front("QF_RoofAd", 14.4, 3.55, M["SB_ROOF_AD_A"], col, loc=(0, -0.75, 22.8)))
    for p in parts:
        p.parent = emp
    return emp


def build_center_gai_arch_and_tower(M, col, loc, rot_z=0.0):
    """Shibuya Center-Gai glowing neon street entrance arch + flanked neon Shibuya commercial tower!"""
    emp = K.make_parent_empty("LM_CenterGai", loc, rot_z, col)
    parts = []
    # Glowing Center-Gai steel-truss arch gate spanning X = -4.2..+4.2
    for sx in (-4.3, 4.3):
        parts.append(K.make_cyl(f"CG_Pillar_{sx:.1f}", (sx, 0, 3.4), 0.22, 6.8, M["IRON"], col, segs=10))
        parts.append(K.make_cyl(f"CG_Base_{sx:.1f}",   (sx, 0, 0.45), 0.34, 0.90, M["GRANITE"], col, segs=10))
    parts.append(K.make_arch_box("CG_ArchBox", (0, 0, 6.25), (9.2, 0.55, 1.65), M["IRON"], col, bevel=0.03))
    parts.append(TK.make_quad_front("CG_ArchSignF", 8.8, 1.52, M["SB_CENTERGAI"], col, loc=(0, -0.29, 6.25)))
    parts.append(TK.make_quad_front("CG_ArchSignB", 8.8, 1.52, M["SB_CENTERGAI"], col, loc=(0,  0.29, 6.25), flip=True))
    # Flanked dense Shibuya Neon Zakkyo Buildings (left Karaoke + right Record/Disc!)
    parts.append(K.make_arch_box("CG_TowerL", (-9.4, 4.2, 10.5), (9.6, 10.4, 21.0), M["TERRACOTTA"], col, uv_tile=2.6))
    parts.append(K.make_arch_box("CG_TowerR", ( 9.4, 4.2, 12.2), (9.6, 10.4, 24.4), M["ROSE_TILE"],  col, uv_tile=2.6))
    # Projecting glowing neon vertical kanji blades!
    for bname, bx, bz, bmat in [("Karaoke", -4.7, 11.2, M["SB_KARAOKE"]), ("Disc", 4.7, 13.0, M["SB_DISC"]), ("Camera", -14.1, 12.5, M["SB_CAMERA"])]:
        parts.append(K.make_arch_box(f"CG_BladeBox_{bname}", (bx, -1.5, bz), (0.34, 1.25, 5.4), M["IRON"], col))
        parts.append(TK.make_quad_front(f"CG_BladeF_{bname}", 1.18, 5.2, bmat, col, loc=(bx - 0.19, -1.5, bz), rot=(0, 0, -math.pi * 0.5)))
        parts.append(TK.make_quad_front(f"CG_BladeB_{bname}", 1.18, 5.2, bmat, col, loc=(bx + 0.19, -1.5, bz), rot=(0, 0,  math.pi * 0.5)))
    # Non-occluding 4-bar upper windows on both flanked towers
    for fl in range(2, 6):
        wz = 2.2 + fl * 3.4
        parts.append(TK.make_quad_front(f"CG_WinL_{fl}", 5.4, 1.65, M["OFFICE_GL"] if fl % 2 == 0 else M["WIN_2F"], col, loc=(-9.4, -1.04, wz)))
        parts.append(TK.make_quad_front(f"CG_WinR_{fl}", 5.4, 1.65, M["SKY_OFFICE_GL"] if fl % 2 == 0 else M["KISSA_WIN"], col, loc=( 9.4, -1.04, wz)))
    for p in parts:
        p.parent = emp
    return emp


def build_hachiko_plaza_and_aogaeru(M, col, loc):
    """
    2005 HACHIKO PLAZA (ハチ公前広場):
      - Raised granite plaza, bronze Hachiko statue on stepped pedestal
      - Iconic Tokyu 5000 "Aogaeru" (青ガエル, car #5001) green vintage tramcar tourist landmark!
      - Zelkova shade trees & plaza bollards
    """
    emp = K.make_parent_empty("LM_HachikoPlaza", loc, 0.0, col)
    parts = []
    # Stepped granite plaza deck
    parts.append(K.make_arch_box("HP_Deck", (0, 0, 0.14), (24.0, 14.0, 0.28), M["SIDEWALK"], col, uv_tile=2.2))
    # Bronze Hachiko statue on authentic stepped granite pedestal (NW corner of plaza!)
    hx, hy = -5.8, 3.6
    parts.append(K.make_arch_box("HP_HachiBase1", (hx, hy, 0.42), (1.85, 1.85, 0.28), M["GRANITE"], col, bevel=0.02))
    parts.append(K.make_arch_box("HP_HachiBase2", (hx, hy, 1.18), (0.95, 0.95, 1.24), M["GRANITE"], col, bevel=0.02))
    # Stylized low-poly sitting Akita silhouette in aged bronze
    parts.append(K.make_arch_box("HP_HachiBody", (hx, hy, 2.15), (0.42, 0.62, 0.72), M["BRONZE"], col, bevel=0.06))
    parts.append(K.make_arch_box("HP_HachiHead", (hx, hy + 0.18, 2.66), (0.34, 0.36, 0.34), M["BRONZE"], col, bevel=0.06))
    for ex in (-0.11, 0.11):
        parts.append(K.make_cyl(f"HP_HachiEar_{ex:.2f}", (hx + ex, hy + 0.20, 2.90), 0.055, 0.14, M["BRONZE"], col, segs=6, r2=0.01))
    # Iconic 2005 Green "Aogaeru" Tokyu 5000 Vintage Tramcar resting on display sleepers!
    ax, ay, arot = 3.2, -1.2, 0.18
    a_emp = K.make_parent_empty("HP_Aogaeru5000", (ax, ay, 0.28), arot, col)
    a_emp.parent = emp
    ap = [
        K.make_arch_box("AG_Rails", (0, 0, 0.08), (11.6, 1.65, 0.16), M["IRON"], col),
        K.make_arch_box("AG_Bogie1", (-3.2, 0, 0.42), (2.2, 1.8, 0.56), M["IRON"], col),
        K.make_arch_box("AG_Bogie2", ( 3.2, 0, 0.42), (2.2, 1.8, 0.56), M["IRON"], col),
        K.make_arch_box("AG_Body",   (0, 0, 1.98), (11.2, 2.65, 2.55), M["TK_TOEI_GRN"], col, bevel=0.14),
        TK.make_quad_front("AG_SideF", 10.6, 2.32, M["SB_AOGAERU"], col, loc=(0, -1.35, 1.98)),
        TK.make_quad_front("AG_SideB", 10.6, 2.32, M["SB_AOGAERU"], col, loc=(0,  1.35, 1.98), flip=True),
        # Twin vintage front cab windshields on both ends of the Tokyu 5000 tramcar!
        TK.make_quad_front("AG_FrontWinL", 0.92, 0.98, M["OFFICE_GL"], col, loc=(-5.63, -0.56, 2.30), rot=(0, 0, -math.pi * 0.5)),
        TK.make_quad_front("AG_FrontWinR", 0.92, 0.98, M["OFFICE_GL"], col, loc=(-5.63,  0.56, 2.30), rot=(0, 0, -math.pi * 0.5)),
        K.make_arch_box("AG_Roof",   (0, 0, 3.36), (10.8, 2.35, 0.28), M["GRANITE"], col, bevel=0.08),
        K.make_cyl("AG_Headlamp", (-5.65, 0, 3.22), 0.16, 0.26, M["LANTERN"], col, segs=12, rot=(0, math.pi * 0.5, 0)),
    ]
    for p in ap:
        p.parent = a_emp
    for p in parts:
        p.parent = emp
    return emp


def build_jr_yamanote_viaduct_and_train(M, col, x_center, z_base=0.0):
    """
    ICONIC JR YAMANOTE LINE ELEVATED STEEL OVERPASS CROSSING SHIBUYA AVENUE (X = x_center):
      - Riveted dark steel railway girder bridge spanning across the entire 4-lane avenue + sidewalks!
      - Heavy concrete/brick pier abutments + lit pedestrian underpass gallery
      - Overhead railway steel catenary portals + 3-car JR Yamanote E231-500 commuter train!
    """
    emp = K.make_parent_empty("LM_JRYamanoteViaduct", (x_center, 0.0, z_base), 0.0, col)
    parts = []
    # Main riveted steel box girders spanning Y = -18 .. +18 m at Z = 5.6 .. 7.4 m!
    for gx in (-5.4, 0.0, 5.4):
        parts.append(K.make_arch_box(f"JR_Girder_{gx:.1f}", (gx, 0.0, 6.45), (0.85, 38.0, 1.85), M["TK_VIADUCT"], col, bevel=0.04))
    parts.append(K.make_arch_box("JR_TrackDeck", (0.0, 0.0, 6.20), (11.8, 52.0, 0.85), M["TK_VIADUCT"], col))
    # Concrete/steel abutments flanking North & South sidewalks (keep roadway Y=-9..+9 & sidewalks completely clear!)
    for sy in (-13.6, 13.6):
        parts.append(K.make_arch_box(f"JR_Abut_{sy:.1f}", (0.0, sy, 3.10), (12.2, 4.2, 6.2), M["GRANITE"], col, uv_tile=2.4))
    # Overhead steel railway catenary portal frames at Z = 7.2 .. 12.6 m!
    for py in (-12.0, 0.0, 12.0):
        parts.append(K.make_arch_box(f"JR_CatColL_{py:.0f}", (-5.6, py, 9.8), (0.32, 0.32, 5.6), M["PIPE_ALU"], col))
        parts.append(K.make_arch_box(f"JR_CatColR_{py:.0f}", ( 5.6, py, 9.8), (0.32, 0.32, 5.6), M["PIPE_ALU"], col))
        parts.append(K.make_arch_box(f"JR_CatBeam_{py:.0f}", ( 0.0, py, 12.4), (11.8, 0.36, 0.42), M["PIPE_ALU"], col))
    # Underpass ceiling fluorescent light bars illuminating the road & sidewalks beneath the JR tracks!
    for uy in (-7.2, 0.0, 7.2):
        parts.append(K.make_arch_box(f"JR_UnderLight_{uy:.1f}", (0.0, uy, 5.72), (8.5, 0.24, 0.08), M["TK_FLUOR_WHT"], col, vcol_ao=False))
    # 3-Car JR East E231-500 Yamanote Line Green Commuter Train crossing OVER Shibuya!
    for ci, cy in enumerate((-15.0, 0.0, 15.0)):
        parts.append(K.make_arch_box(f"JR_CarBody_{ci}", (-2.3, cy, 8.55), (2.92, 14.2, 3.05), M["SILVER_ALU"], col, bevel=0.10))
        parts.append(TK.make_quad_front(f"JR_CarSideW_{ci}", 13.8, 2.72, M["SB_YAMANOTE"], col, loc=(-3.78, cy, 8.55), rot=(0, 0, -math.pi * 0.5)))
        parts.append(TK.make_quad_front(f"JR_CarSideE_{ci}", 13.8, 2.72, M["SB_YAMANOTE"], col, loc=(-0.82, cy, 8.55), rot=(0, 0,  math.pi * 0.5)))
        parts.append(K.make_arch_box(f"JR_CarAC_{ci}", (-2.3, cy, 10.22), (1.75, 4.2, 0.32), M["TK_AC_BODY"], col))
    for p in parts:
        p.parent = emp
    return emp


def build_shuto_expressway_viaduct(M, col, x_center, z_base):
    """Iconic Elevated Shuto Expressway Route 3 concrete viaduct crossing the Aoyama-dori eastern skyline!"""
    emp = K.make_parent_empty("LM_ShutoExpwy3", (x_center, 0.0, z_base), 0.0, col)
    parts = [
        K.make_arch_box("SH_Deck",   (0, 0, 10.4), (15.5, 96.0, 1.45), M["GRANITE"], col, uv_tile=4.0),
        K.make_arch_box("SH_WallW",  (-7.45, 0, 11.75), (0.55, 96.0, 1.35), M["CLINIC_WHITE"], col, uv_tile=4.0),
        K.make_arch_box("SH_WallE",  ( 7.45, 0, 11.75), (0.55, 96.0, 1.35), M["CLINIC_WHITE"], col, uv_tile=4.0),
    ]
    for py in (-24.0, -11.8, 11.8, 24.0):
        parts.append(K.make_arch_box(f"SH_Pier_{py:.1f}", (0, py, 5.0), (2.4, 2.4, 10.2), M["GRANITE"], col, bevel=0.06))
        parts.append(K.make_arch_box(f"SH_Cap_{py:.1f}",  (0, py, 9.4), (12.8, 2.6, 1.2), M["GRANITE"], col, bevel=0.06))
    for p in parts:
        p.parent = emp
    return emp


def build_recessed_commercial_tower(M, col, name, loc, w, d, h, wall_mat, shop_type="cafe",
                                    blade_mat=None, roof_ad_mat=None, flip_south=False):
    """
    Versatile Blender 3D Commercial Shibuya Building with TRUE 2.0m physically recessed 1F shopfront:
      - shop_type: "bank", "ramen", "konbini", "disc", "office", "cafe"
      - Every floor above 1F gets non-occluding 4-bar perimeter framed windows (add_framed_window)
      - Optional glowing vertical kanji neon blade + rooftop billboard + external A/Cs!
    loc = (cx, y_front, z_ground) where y_front is the building face closest to the street!
    """
    rot_z = math.pi if flip_south else 0.0
    emp = K.make_parent_empty(name, loc, rot_z, col)
    parts = []
    # 1F U-shaped shell carving a REAL recessed 1F shop bay (depth = 2.1m!)
    open_w = w - 2.6
    parts.append(K.make_arch_box(f"{name}_Upper",   (0, d * 0.5, 3.6 + (h - 3.6) * 0.5), (w, d, h - 3.6), wall_mat, col, uv_tile=2.8))
    parts.append(K.make_arch_box(f"{name}_1F_Back", (0, 2.1 + (d - 2.1) * 0.5, 1.8), (w, d - 2.1, 3.6), wall_mat, col, uv_tile=2.6))
    parts.append(K.make_arch_box(f"{name}_1F_L",    (-w * 0.5 + 0.65, 1.05, 1.8), (1.30, 2.1, 3.6), wall_mat, col, uv_tile=2.4))
    parts.append(K.make_arch_box(f"{name}_1F_R",    ( w * 0.5 - 0.65, 1.05, 1.8), (1.30, 2.1, 3.6), wall_mat, col, uv_tile=2.4))
    parts.append(K.make_arch_box(f"{name}_Parapet", (0, d * 0.5, h + 0.25), (w + 0.25, d + 0.25, 0.50), M["GRANITE"], col))

    # Recessed 1F interior floor, ceiling, glowing fluorescent strip & themed 3D interior furniture!
    parts.append(K.make_arch_box(f"{name}_Floor", (0, 1.05, 0.20), (open_w + 0.2, 2.1, 0.08), M["TK_SHOP_FLR"], col))
    parts.append(K.make_arch_box(f"{name}_Ceil",  (0, 1.05, 3.32), (open_w + 0.2, 2.1, 0.08), M["TK_SHOP_INT_W"], col))
    fmat = M["TK_FLUOR_WARM"] if shop_type in ("ramen", "cafe") else M["TK_FLUOR_WHT"]
    parts.append(K.make_arch_box(f"{name}_Fluor", (0, 1.05, 3.22), (open_w * 0.78, 0.16, 0.06), fmat, col, vcol_ao=False))

    if shop_type == "ramen":
        parts.append(TK.make_quad_front(f"{name}_Back", open_w, 2.95, M["KISSA_WIN"], col, loc=(0, 2.02, 1.72)))
        parts.append(K.make_arch_box(f"{name}_Counter", (0, 1.45, 0.68), (open_w * 0.76, 0.52, 0.90), M["WOOD_WARM"], col))
        for si in range(-2, 3):
            sx = si * (open_w * 0.14)
            parts.append(K.make_cyl(f"{name}_Stool_{si}", (sx, 0.85, 0.48), 0.16, 0.52, M["TK_CRATE_RED"], col, segs=8))
        for ni in range(4):
            nx = -open_w * 0.34 + ni * (open_w * 0.225)
            parts.append(K.make_arch_box(f"{name}_Noren_{ni}", (nx, 0.06, 2.45), (open_w * 0.19, 0.03, 0.72), M["TK_NOREN_BLU"], col, vcol_ao=False))
        for lx in (-open_w * 0.42, open_w * 0.42):
            parts.append(K.make_cyl(f"{name}_Lant_{lx:.1f}", (lx, -0.25, 2.55), 0.16, 0.42, M["LANTERN"], col, segs=10))
    elif shop_type == "konbini":
        parts.append(TK.make_quad_front(f"{name}_Back", open_w, 2.95, M["KONBINI_SHOP"], col, loc=(0, 2.02, 1.72)))
        parts.append(K.make_arch_box(f"{name}_MagStand", (-open_w * 0.22, 0.52, 0.64), (open_w * 0.44, 0.42, 0.84), M["TK_AC_BODY"], col))
        parts.append(K.make_arch_box(f"{name}_Checkout", ( open_w * 0.28, 1.38, 0.68), (open_w * 0.32, 0.72, 0.88), M["TK_SHOP_INT_W"], col))
        parts.append(K.make_arch_box(f"{name}_Canopy", (0, -0.42, 3.45), (w, 0.92, 0.86), M["CLINIC_WHITE"], col))
        parts.append(TK.make_quad_front(f"{name}_Fascia", w - 0.2, 0.80, M["TK_KONBINI_FS"], col, loc=(0, -0.90, 3.45)))
        parts.append(TK.make_quad_front(f"{name}_Glass", open_w, 2.95, M["TK_SHOP_GLASS"], col, loc=(0, 0.08, 1.72)))
    elif shop_type == "bank":
        # Monumental recessed stone colonnade + ATM vestibule!
        parts.append(TK.make_quad_front(f"{name}_Back", open_w, 2.95, M["DOOR_LOBBY"], col, loc=(0, 2.02, 1.72)))
        for cx in (-open_w * 0.32, 0.0, open_w * 0.32):
            parts.append(K.make_arch_box(f"{name}_Col_{cx:.1f}", (cx, 0.18, 1.8), (0.48, 0.48, 3.4), M["GRANITE"], col, bevel=0.02))
        parts.append(K.make_arch_box(f"{name}_ATM", (-open_w * 0.18, 1.42, 1.08), (1.35, 0.65, 1.65), M["TK_VEND_BLU_B"], col))
        parts.append(TK.make_quad_front(f"{name}_Glass", open_w, 2.95, M["TK_SHOP_GLASS"], col, loc=(0, 0.45, 1.72)))
    else:
        # Disc/Electronics/Office/Cafe recessed 3D storefront w/ aluminum mullions & shelves!
        parts.append(TK.make_quad_front(f"{name}_Back", open_w, 2.95, M["DOOR_LOBBY"] if shop_type == "office" else M["KISSA_WIN"], col, loc=(0, 2.02, 1.72)))
        for sx in (-open_w * 0.26, open_w * 0.26):
            parts.append(K.make_arch_box(f"{name}_Shelf_{sx:.1f}", (sx, 1.32, 0.96), (open_w * 0.32, 0.48, 1.45), M["WOOD_WARM"] if shop_type == "cafe" else M["TK_SHOP_INT_W"], col))
        for mx in (-open_w * 0.48, -open_w * 0.16, open_w * 0.16, open_w * 0.48):
            parts.append(K.make_arch_box(f"{name}_Mull_{mx:.1f}", (mx, 0.08, 1.72), (0.10, 0.14, 3.05), M["OFFICE_ALU"], col))
        parts.append(TK.make_quad_front(f"{name}_Glass", open_w, 2.95, M["TK_SHOP_GLASS"], col, loc=(0, 0.08, 1.72)))
        parts.append(K.make_arch_box(f"{name}_Awning", (0, -0.45, 3.35), (open_w + 0.6, 0.95, 0.14), M["AWNING"] if shop_type == "cafe" else M["TK_TOEI_GRN"], col, rot=(0.20, 0, 0)))

    # Upper floors: crisp non-occluding windows or curtain-wall relief!
    n_floors = max(1, int((h - 3.6) // 3.35))
    if wall_mat != M["SB_CURTAIN"]:
        n_cols = max(2, int(w // 3.8))
        col_step = (w - 2.2) / float(n_cols)
        for fl in range(n_floors):
            wz = 5.3 + fl * 3.35
            if wz + 1.1 > h:
                break
            for ci in range(n_cols):
                wx = -(w - 2.2) * 0.5 + (ci + 0.5) * col_step
                wmat = M["WIN_2F"] if (fl + ci) % 3 == 0 else (M["OFFICE_GL"] if (fl + ci) % 3 == 1 else M["SKY_OFFICE_GL"])
                # Non-occluding 4-bar perimeter frame!
                parts.append(TK.make_quad_front(f"{name}_W_{fl}_{ci}", col_step * 0.72, 1.58, wmat, col, loc=(wx, -0.04, wz)))
                parts.append(K.make_arch_box(f"{name}_WSill_{fl}_{ci}", (wx, -0.10, wz - 0.84), (col_step * 0.78, 0.16, 0.10), M["OFFICE_ALU"], col))
                parts.append(K.make_arch_box(f"{name}_WTop_{fl}_{ci}",  (wx, -0.08, wz + 0.84), (col_step * 0.76, 0.12, 0.08), M["OFFICE_ALU"], col))

    # Optional vertical glowing kanji neon blade!
    if blade_mat is not None:
        bx = -w * 0.5 + 0.45
        bz = min(h - 2.8, 9.2)
        parts.append(K.make_arch_box(f"{name}_BladeBox", (bx, -0.78, bz), (0.28, 1.05, 4.4), M["IRON"], col))
        parts.append(TK.make_quad_front(f"{name}_BladeL", 0.98, 4.25, blade_mat, col, loc=(bx - 0.16, -0.78, bz), rot=(0, 0, -math.pi * 0.5)))
        parts.append(TK.make_quad_front(f"{name}_BladeR", 0.98, 4.25, blade_mat, col, loc=(bx + 0.16, -0.78, bz), rot=(0, 0,  math.pi * 0.5)))
    # Optional rooftop billboard!
    if roof_ad_mat is not None:
        parts.append(K.make_arch_box(f"{name}_RoofBBF", (0, 1.2, h + 2.35), (min(w * 0.82, 9.6), 0.36, 3.6), M["IRON"], col))
        parts.append(TK.make_quad_front(f"{name}_RoofBB", min(w * 0.82, 9.6) - 0.3, 3.35, roof_ad_mat, col, loc=(0, 0.98, h + 2.35)))
    # Rooftop water tank / machinery penthouse
    parts.append(K.make_arch_box(f"{name}_Pent", (w * 0.22, d * 0.55, h + 1.35), (w * 0.34, d * 0.36, 2.2), M["SLATE_MODERN"], col))

    for p in parts:
        p.parent = emp
    return emp
