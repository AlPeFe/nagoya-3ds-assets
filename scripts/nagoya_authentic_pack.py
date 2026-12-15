#!/usr/bin/env python3
"""
Nagoya Authentic Architecture & Streetscape Pack (Taiko-dori / Omiyacho / Sakae)
================================================================================
Adds genuine Nagoya architectural variety and street-level authenticity based on
real Nagoya City Bus corridors:
  - Terracotta Brick Office, Light-Silver Curtain-Wall Office, Showa Clinic Building
  - Dusty-Rose Tiled Mansion, Two-Tone White/Slate Modern Mansion (frosted glass balconies)
  - Active Urban Construction Site (white scaffolding mesh, blue 45° asagao debris canopies,
    white hoarding fence w/ blue-white striped poles & orange tower crane)
  - Non-traditional Modern Nagoya Residential Houses (2F pale-yellow RC house w/ storm shutters
    & curved carport canopy + 3F narrow beige-pink townhouse)
  - Corner Showa Snack/Bakery Shop (bold red signboard, striped awning, white mosaic tile)
  - 24h Coin Parking Lot (yellow tariff board, angled 24h PARK sign, P←空 totem, payment kiosk
    under curved blue awning, wheel-lock flaps & parked sculpted Japanese cars)
  - Authentic Nagoya Municipal Bus Stops (backlit rectangular 1-4 lightboxes + retro twin-wave
    arched green fiberglass shelters w/ weathered steel columns)
  - Curved corner yellow Tenji tactile paving, circular cast-iron Nagoya manholes, Japanese
    road signs (40, No-Park, No-Entry, Up-Arrow, One-Way, Intersection Plaques), W-beam
    guardrails, sidewalk bollards, vertical kanji blade signs & detailed vending machines!
"""

import math
import os
import bmesh
import bpy
from mathutils import Vector

import nagoya_arch_kit as K

DIST_TEX = os.path.join(K.REPO, "assets", "scene_nagoya_district", "textures")


def DT(fname):
    return os.path.join(DIST_TEX, fname)


def _make_mapped_quad(name, w, h, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), flip_n=False):
    """Single clean UV-mapped vertical quad facing -Y (or +Y if flip_n=True)."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    hw, hh = w * 0.5, h * 0.5
    if not flip_n:
        vs = [
            bm.verts.new((-hw, 0.0, -hh)),
            bm.verts.new(( hw, 0.0, -hh)),
            bm.verts.new(( hw, 0.0,  hh)),
            bm.verts.new((-hw, 0.0,  hh)),
        ]
    else:
        # Facing +Y: looking from +Y toward -Y, left is +X and right is -X (upright & non-mirrored!)
        vs = [
            bm.verts.new(( hw, 0.0, -hh)),
            bm.verts.new((-hw, 0.0, -hh)),
            bm.verts.new((-hw, 0.0,  hh)),
            bm.verts.new(( hw, 0.0,  hh)),
        ]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    f = bm.faces.new(vs)
    for lp, uv in zip(f.loops, uvs):
        lp[uv_l].uv = uv
    return K.finish_mesh(name, bm, mat, col, loc=loc, rot=rot)


def _make_mapped_flat_quad(name, w, d, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), uv_rep=(1.0, 1.0)):
    """Horizontal UV-mapped quad facing +Z."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    hw, hd = w * 0.5, d * 0.5
    vs = [
        bm.verts.new((-hw, -hd, 0.0)),
        bm.verts.new(( hw, -hd, 0.0)),
        bm.verts.new(( hw,  hd, 0.0)),
        bm.verts.new((-hw,  hd, 0.0)),
    ]
    uvs = [(0.0, 0.0), (uv_rep[0], 0.0), (uv_rep[0], uv_rep[1]), (0.0, uv_rep[1])]
    f = bm.faces.new(vs)
    for lp, uv in zip(f.loops, uvs):
        lp[uv_l].uv = uv
    return K.finish_mesh(name, bm, mat, col, loc=loc, rot=rot)


def _make_mapped_disc(name, radius, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), segs=18, flip_n=False):
    """Vertical UV-mapped circular disc facing -Y."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    vc = bm.verts.new((0.0, 0.0, 0.0))
    ring = [
        bm.verts.new((math.cos(a) * radius, 0.0, math.sin(a) * radius))
        for a in [(k / float(segs)) * 6.283185 for k in range(segs)]
    ]
    for k in range(segs):
        kn = (k + 1) % segs
        f = bm.faces.new((vc, ring[k], ring[kn]) if not flip_n else (vc, ring[kn], ring[k]))
        for lp in f.loops:
            u = 0.5 + lp.vert.co.x / (2.0 * radius)
            if flip_n:
                u = 1.0 - u
            v = 0.5 + lp.vert.co.z / (2.0 * radius)
            lp[uv_l].uv = (u, v)
    return K.finish_mesh(name, bm, mat, col, loc=loc, rot=rot)


# ---------------------------------------------------------------------------
# 1. REGISTER ALL AUTHENTIC NAGOYA MATERIALS
# ---------------------------------------------------------------------------

def register_authentic_materials(M):
    # Architectural facade varieties
    M["TERRACOTTA"]   = K.make_pbr_mat("Nagoya_TerracottaBrick", DT("tex_terracotta_brick.png"), K.T("tex_tile_facade_norm.png"), rough_val=0.76, norm_str=0.52)
    M["ROSE_TILE"]    = K.make_pbr_mat("Nagoya_RoseTile",        DT("tex_rose_tile.png"),        K.T("tex_tile_facade_norm.png"), rough_val=0.74, norm_str=0.48)
    M["WHITE_MOSAIC"] = K.make_pbr_mat("Nagoya_WhiteMosaic",     DT("tex_white_mosaic_tile.png"),K.T("tex_tile_facade_norm.png"), rough_val=0.46, norm_str=0.42)
    M["SILVER_ALU"]   = K.make_pbr_mat("Nagoya_SilverCurtain",   K.T("tex_plaster_diff.png"),    K.T("tex_plaster_norm.png"),     rough_val=0.36, metallic=0.46, norm_str=0.22, tint=(0.82, 0.85, 0.88))
    M["SKY_OFFICE_GL"]= K.make_pbr_mat("Nagoya_SkyOfficeGlass",  K.T("tex_office_glass.png"),    rough_val=0.08, metallic=0.22, emit_img=K.T("tex_office_glass.png"), emit_val=0.28, use_vcol=False, tint=(0.76, 0.90, 1.08))
    M["SHOWA_YELLOW"] = K.make_pbr_mat("Nagoya_ShowaCream",      K.T("tex_plaster_diff.png"),    K.T("tex_plaster_norm.png"),     rough_val=0.84, norm_str=0.42, tint=(0.94, 0.87, 0.68))
    M["TOWN_PINK"]    = K.make_pbr_mat("Nagoya_TownBeigePink",   K.T("tex_plaster_diff.png"),    K.T("tex_tile_facade_norm.png"), rough_val=0.78, norm_str=0.38, tint=(0.88, 0.78, 0.74))
    M["CLINIC_WHITE"] = K.make_pbr_mat("Nagoya_ClinicWhite",     K.T("tex_plaster_diff.png"),    K.T("tex_plaster_norm.png"),     rough_val=0.78, norm_str=0.35, tint=(0.92, 0.92, 0.90))
    M["CLINIC_BLUE"]  = K.make_pbr_mat("Nagoya_ClinicBlue",      color=(0.10, 0.34, 0.74),       rough_val=0.38, metallic=0.14)
    M["SLATE_MODERN"] = K.make_pbr_mat("Nagoya_SlateModern",     K.T("tex_plaster_diff.png"),    K.T("tex_plaster_norm.png"),     rough_val=0.76, norm_str=0.36, tint=(0.26, 0.28, 0.32))
    M["FROST_GLASS"]  = K.make_pbr_mat("Nagoya_FrostBalcGlass",  color=(0.66, 0.76, 0.78),       rough_val=0.26, metallic=0.12)
    M["POLY_CARPORT"] = K.make_pbr_mat("Nagoya_PolyCarport",     color=(0.48, 0.44, 0.42),       rough_val=0.24, metallic=0.10)
    M["SHUTTER_BRN"]  = K.make_pbr_mat("Nagoya_ShutterBrown",    color=(0.44, 0.34, 0.28),       rough_val=0.62, metallic=0.18)
    M["AWNING_YEL"]   = K.make_pbr_mat("Nagoya_AwningYellow",    color=(0.82, 0.64, 0.14),       rough_val=0.78, double_sided=True)
    M["LOBBY_DARK"]   = K.make_pbr_mat("Nagoya_LobbyDepth",      color=(0.08, 0.09, 0.11),       rough_val=0.88, use_vcol=False)
    M["LOBBY_WARM"]   = K.make_pbr_mat("Nagoya_LobbyWarmGlow",   color=(0.98, 0.88, 0.68),       rough_val=0.30, emit_val=0.95, use_vcol=False)
    M["ENTRY_DOOR"]   = K.make_pbr_mat("Nagoya_EntryDoor",       color=(0.14, 0.12, 0.11),       rough_val=0.42, metallic=0.28)
    M["BRICK_PLANTER"]= K.make_pbr_mat("Nagoya_BrickPlanter",    DT("tex_terracotta_brick.png"), K.T("tex_tile_facade_norm.png"), rough_val=0.86, norm_str=0.55, tint=(0.74, 0.68, 0.64))

    # Construction site materials (Photo 4)
    M["SCAFF_MESH"]   = K.make_pbr_mat("Nagoya_ScaffMesh",       DT("tex_scaffolding_mesh.png"), K.T("tex_fabric_norm.png"),      rough_val=0.86, norm_str=0.35)
    M["ASAGAO_BLUE"]  = K.make_pbr_mat("Nagoya_AsagaoBlue",      DT("tex_asagao_blue_net.png"),  rough_val=0.68, double_sided=True, use_vcol=False)
    M["CRANE_ORANGE"] = K.make_pbr_mat("Nagoya_CraneOrange",     color=(0.82, 0.30, 0.08),       rough_val=0.46, metallic=0.32)
    M["SAFETY_BLUE"]  = K.make_pbr_mat("Nagoya_SafetyStripeB",   DT("tex_safety_stripe_blue.png"), rough_val=0.45, use_vcol=False)
    M["HOARDING_WHT"] = K.make_pbr_mat("Nagoya_HoardingWhite",   K.T("tex_plaster_diff.png"),    rough_val=0.58, metallic=0.14, tint=(0.94, 0.94, 0.93))

    # Coin Parking materials (Photo 7)
    M["PARK_BOARD"]   = K.make_pbr_mat("Nagoya_CoinParkBoard",   DT("tex_coin_parking_board.png"), rough_val=0.42, use_vcol=False)
    M["PARK_SIGN"]    = K.make_pbr_mat("Nagoya_CoinParkSign",    DT("tex_coin_parking_sign.png"),  rough_val=0.36, emit_img=DT("tex_coin_parking_sign.png"), emit_val=0.38, use_vcol=False)
    M["PARK_TOTEM"]   = K.make_pbr_mat("Nagoya_CoinParkTotem",   DT("tex_coin_parking_totem.png"), rough_val=0.34, emit_img=DT("tex_coin_parking_totem.png"), emit_val=0.45, use_vcol=False)
    M["PARK_YEL"]     = K.make_pbr_mat("Nagoya_CoinParkYel",     color=(0.86, 0.70, 0.14),       rough_val=0.44, metallic=0.18)
    M["PARK_BLUE_RF"] = K.make_pbr_mat("Nagoya_CoinParkBlueRf",  color=(0.14, 0.36, 0.78),       rough_val=0.22, metallic=0.12, double_sided=True)

    # Authentic Nagoya Municipal Bus Stop (Photo 8)
    for idx in (1, 2, 3, 4):
        fn = DT(f"tex_nagoya_busstop_{idx}.png")
        M[f"BUSSTOP_LB_{idx}"] = K.make_pbr_mat(f"Nagoya_BusStopLB_{idx}", fn, rough_val=0.36, emit_img=fn, emit_val=0.42, use_vcol=False)
    M["BUS_SHELTER_GRN"] = K.make_pbr_mat("Nagoya_ShelterGreen", color=(0.56, 0.78, 0.56),       rough_val=0.32, double_sided=True)
    M["BUS_SHELTER_RST"] = K.make_pbr_mat("Nagoya_ShelterRust",  color=(0.54, 0.28, 0.16),       rough_val=0.82, metallic=0.22)
    M["BUS_FRAME_BRN"]   = K.make_pbr_mat("Nagoya_BusFrameBrn",  color=(0.24, 0.19, 0.16),       rough_val=0.52, metallic=0.36)

    # Corner Tenji Tactile Tile, Manhole & Road Paint Accents (Photos 2 & 6)
    M["TENJI_TILE"]   = K.make_pbr_mat("Nagoya_TenjiTile",       DT("tex_tenji_yellow_tile.png"),rough_val=0.74, use_vcol=False)
    M["MANHOLE"]      = K.make_pbr_mat("Nagoya_ManholeCover",    DT("tex_nagoya_manhole.png"),   rough_val=0.68, metallic=0.38, alpha_clip=True, use_vcol=False)
    M["PAINT_ORANGE"] = K.make_pbr_mat("Nagoya_PaintOrange",     color=(0.82, 0.48, 0.10),       rough_val=0.82, use_vcol=False)
    M["LANE_RED"]     = K.make_pbr_mat("Nagoya_RedBusStrip",     color=(0.54, 0.22, 0.18),       rough_val=0.86, use_vcol=False)

    # Road Signs, Intersection Plaques, Commercial Signage & Vending Display
    M["SG_SPEED40"]   = K.make_pbr_mat("Nagoya_SignSpeed40",     DT("tex_sign_speed40.png"),     rough_val=0.38, use_vcol=False)
    M["SG_NOPARK"]    = K.make_pbr_mat("Nagoya_SignNoPark",      DT("tex_sign_nopark.png"),      rough_val=0.38, use_vcol=False)
    M["SG_NOENTRY"]   = K.make_pbr_mat("Nagoya_SignNoEntry",     DT("tex_sign_noentry.png"),     rough_val=0.38, use_vcol=False)
    M["SG_ARROWUP"]   = K.make_pbr_mat("Nagoya_SignArrowUp",     DT("tex_sign_arrow_up.png"),    rough_val=0.38, use_vcol=False)
    M["SG_ONEWAY"]    = K.make_pbr_mat("Nagoya_SignOneWay",      DT("tex_sign_oneway.png"),      rough_val=0.38, use_vcol=False)
    M["PLQ_TAIKO"]    = K.make_pbr_mat("Nagoya_PlaqTaiko",       DT("tex_sign_int_taiko.png"),   rough_val=0.42, use_vcol=False)
    M["PLQ_OMIYA"]    = K.make_pbr_mat("Nagoya_PlaqOmiya",       DT("tex_sign_int_omiya.png"),   rough_val=0.42, use_vcol=False)
    M["PLQ_SAKAE"]    = K.make_pbr_mat("Nagoya_PlaqSakae",       DT("tex_sign_int_sakae.png"),   rough_val=0.42, use_vcol=False)
    M["SHOP_MANJU"]   = K.make_pbr_mat("Nagoya_ShopManjuSign",   DT("tex_shop_manju_sign.png"),  rough_val=0.44, emit_img=DT("tex_shop_manju_sign.png"), emit_val=0.22, use_vcol=False)
    M["BLADE_IZAK"]   = K.make_pbr_mat("Nagoya_BladeIzakaya",    DT("tex_blade_izakaya.png"),    rough_val=0.42, emit_img=DT("tex_blade_izakaya.png"), emit_val=0.28, use_vcol=False)
    M["BLADE_CLIN"]   = K.make_pbr_mat("Nagoya_BladeClinic",     DT("tex_blade_clinic.png"),     rough_val=0.42, emit_img=DT("tex_blade_clinic.png"), emit_val=0.25, use_vcol=False)
    M["BLADE_FUD"]    = K.make_pbr_mat("Nagoya_BladeFudosan",    DT("tex_blade_fudosan.png"),    rough_val=0.42, emit_img=DT("tex_blade_fudosan.png"), emit_val=0.25, use_vcol=False)
    M["VEND_FRONT"]   = K.make_pbr_mat("Nagoya_VendFront",       DT("tex_vending_front.png"),    rough_val=0.26, emit_img=DT("tex_vending_front.png"), emit_val=0.58, use_vcol=False)
    M["DOOR_LOBBY"]   = K.make_pbr_mat("Nagoya_DoorLobby",       DT("tex_door_lobby_interior.png"), rough_val=0.14, metallic=0.12, emit_img=DT("tex_door_lobby_interior.png"), emit_val=0.38, use_vcol=False)
    M["KONBINI_SHOP"] = K.make_pbr_mat("Nagoya_KonbiniShop",     DT("tex_konbini_storefront.png"),  rough_val=0.16, metallic=0.08, emit_img=DT("tex_konbini_storefront.png"),  emit_val=0.72, use_vcol=False)
    return M


# ---------------------------------------------------------------------------
# 2. REUSABLE VISIBLE BUILDING ENTRANCE & VERTICAL BLADE SIGN
# ---------------------------------------------------------------------------

def build_visible_entrance(M, name, cx, y_body_front, w, h, col, parent=None, canopy_mat=None, warm_interior=True):
    """
    100% street-visible recessed glass double-door entrance portal!
    CRITICAL: y_body_front is the building's solid front wall surface (facing -Y).
    The glass doors sit strictly IN FRONT of y_body_front (-0.04m) while thick architectural
    portal jambs & lintel protrude outward (-0.40m) to create a true 36cm physical 3D recess
    that can NEVER be occluded by the building's solid wall box!
    """
    created = []
    portal_d = 0.40
    # 1. Crisp UV-mapped glazed automatic double-door panel (自動ドア / AUTOMATIC) sitting 4cm PROUD of solid wall!
    created.append(_make_mapped_quad(f"{name}_DoorQuad", w - 0.24, h - 0.14, M["DOOR_LOBBY"], col, loc=(cx, y_body_front - 0.04, h * 0.50)))
    # 2. 3D Aluminum Door Frame, Center Meeting Stile, Transom Bar & Brushed Steel Vertical Handles!
    for mx in (-w * 0.5 + 0.12, 0.0, w * 0.5 - 0.12):
        created.append(K.make_arch_box(f"{name}_FrameV_{mx:.2f}", (cx + mx, y_body_front - 0.065, h * 0.50), (0.065, 0.07, h - 0.08), M["OFFICE_ALU"], col, vcol_ao=False))
    created.append(K.make_arch_box(f"{name}_Transom", (cx, y_body_front - 0.065, h * 0.78), (w - 0.16, 0.07, 0.075), M["OFFICE_ALU"], col, vcol_ao=False))
    for hx in (-0.15, 0.15):
        created.append(K.make_cyl(f"{name}_Handle_{hx:.2f}", (cx + hx, y_body_front - 0.115, 1.06), 0.018, 0.54, M["PIPE_ALU"], col, segs=6))
    # 3. Thick Protruding Architectural Portal Cheeks & Top Soffit (creates real 36cm 3D shaded recess!)
    for sgn in (-1.0, 1.0):
        created.append(K.make_arch_box(f"{name}_Cheek_{sgn:.0f}", (cx + sgn * (w * 0.5 - 0.06), y_body_front - portal_d * 0.5, h * 0.5), (0.18, portal_d, h + 0.08), M["GRANITE"], col, bevel=0.012))
    created.append(K.make_arch_box(f"{name}_Lintel", (cx, y_body_front - portal_d * 0.5, h + 0.08), (w + 0.18, portal_d + 0.06, 0.16), M["GRANITE"], col, bevel=0.012))
    if warm_interior:
        created.append(K.make_arch_box(f"{name}_VestGlow", (cx, y_body_front - portal_d * 0.55, h - 0.02), (w - 0.44, 0.16, 0.04), M["LOBBY_WARM"], col, vcol_ao=False))
    # 4. Granite Threshold Step + Dark Doormat + Cantilevered Weather Canopy!
    created.append(K.make_arch_box(f"{name}_Step", (cx, y_body_front - 0.42, 0.06), (w + 0.28, 0.86, 0.12), M["GRANITE"], col, bevel=0.012))
    created.append(K.make_arch_box(f"{name}_Mat",  (cx, y_body_front - 0.36, 0.13), (w * 0.62, 0.58, 0.02), M["IRON"], col, vcol_ao=False))
    cmat = canopy_mat if canopy_mat else M["OFFICE_ALU"]
    created.append(K.make_arch_box(f"{name}_Canopy", (cx, y_body_front - 0.66, h + 0.20), (w + 0.58, 1.32, 0.16), cmat, col, bevel=0.015))
    if parent:
        K.parent_all(created, parent)
    return created


def build_vertical_blade_sign(M, name, bx, by, bz, h, mat_key, col, parent=None, w=0.68):
    """Iconic Japanese projecting vertical building signboard (袖看板)."""
    created = [
        K.make_arch_box(f"{name}_Box", (bx, by, bz), (0.14, w, h), M["IRON"], col, bevel=0.01),
        K.make_arch_box(f"{name}_BrkT", (bx, by + w * 0.58, bz + h * 0.34), (0.08, 0.30, 0.08), M["IRON"], col, vcol_ao=False),
        K.make_arch_box(f"{name}_BrkB", (bx, by + w * 0.58, bz - h * 0.34), (0.08, 0.30, 0.08), M["IRON"], col, vcol_ao=False),
        _make_mapped_quad(f"{name}_FaceL", w - 0.04, h - 0.06, M[mat_key], col, loc=(bx - 0.075, by, bz), rot=(0, 0, -math.pi * 0.5)),
        _make_mapped_quad(f"{name}_FaceR", w - 0.04, h - 0.06, M[mat_key], col, loc=(bx + 0.075, by, bz), rot=(0, 0,  math.pi * 0.5)),
    ]
    if parent:
        K.parent_all(created, parent)
    return created


# ---------------------------------------------------------------------------
# 3. DIVERSE NAGOYA BUILDINGS (PHOTOS 1, 2, 3, 4, 5, 6, 9!)
# ---------------------------------------------------------------------------

def build_terracotta_office(M, name, loc, rot_z, col, floors=7, width=12.6, depth=9.0, blade_key="BLADE_IZAK"):
    """Photo 1: Rich terracotta red-brown downtown Nagoya office w/ visible arcade lobby & yellow cafe awning!"""
    root = K.make_parent_empty(name, loc, rot_z, col)
    fl_h, lobby_h = 3.20, 4.40
    tot_h = lobby_h + (floors - 1) * fl_h
    yf = -depth * 0.5
    objs = [K.add_ao(M, f"{name}_AO", 0, 0, 0, width + 1.8, depth + 1.8, col)]

    objs.append(K.make_arch_box(f"{name}_Base", (0, 0.14, lobby_h * 0.5), (width, depth - 0.28, lobby_h), M["DADO_TILE"], col, uv_tile=2.2, bevel=0.02))
    objs.append(K.make_arch_box(f"{name}_Body", (0, 0.18, lobby_h + (tot_h - lobby_h) * 0.5), (width, depth - 0.36, tot_h - lobby_h), M["TERRACOTTA"], col, uv_tile=2.4, bevel=0.02))

    # Visible recessed main lobby entrance on left + yellow-awning ground-floor cafe on right (Base front = yf+0.28)!
    build_visible_entrance(M, f"{name}_Lobby", -2.8, yf + 0.28, 3.6, 3.25, col, parent=root)
    K.build_recessed_window(M, f"{name}_ShopWin", 2.6, yf + 0.04, 1.68, 4.6, 2.75, 0.18, M["OFFICE_ALU"], M["KISSA_WIN"], col, mullions_x=3, mullions_z=0, parent=root)
    objs.append(K.make_arch_box(f"{name}_YelAwn", (2.6, yf - 0.56, 3.22), (5.0, 1.15, 0.24), M["AWNING_YEL"], col, rot=(math.radians(16), 0, 0), bevel=0.015))

    # Terracotta piers + dark bronze ribbon glass floors
    for px in (-width * 0.5 + 0.42, -width * 0.17, width * 0.17, width * 0.5 - 0.42):
        objs.append(K.make_arch_box(f"{name}_Pier_{px:.1f}", (px, yf - 0.04, tot_h * 0.5), (0.68, 0.30, tot_h + 0.4), M["TERRACOTTA"], col, uv_tile=2.0, bevel=0.018))
    for fl in range(1, floors):
        fz = lobby_h + (fl - 1) * fl_h
        K.build_recessed_window(M, f"{name}_Rib_{fl}", 0.0, yf + 0.04, fz + 1.85, width - 1.3, 1.78, 0.20, M["IRON"], M["OFFICE_GL"], col, mullions_x=5, mullions_z=0, parent=root)

    objs.append(K.make_arch_box(f"{name}_Crown", (0, 0.10, tot_h + 0.46), (width + 0.22, depth - 0.10, 0.92), M["TERRACOTTA"], col, uv_tile=2.2, bevel=0.02))
    objs.append(K.make_arch_box(f"{name}_Pent",  (1.5, 0.6, tot_h + 1.95), (5.2, 4.0, 2.20), M["GRANITE"], col, bevel=0.02))
    build_vertical_blade_sign(M, f"{name}_Blade", width * 0.5 - 0.25, yf - 0.62, 7.6, 3.4, blade_key, col, parent=root)
    K.parent_all(objs, root)
    return root


def build_silver_curtain_office(M, name, loc, rot_z, col, floors=7, width=12.8, depth=9.0, blade_key="BLADE_FUD"):
    """Photo 1: Bright brushed-silver aluminum curtain-wall Nagoya office w/ sky-blue ribbon glass!"""
    root = K.make_parent_empty(name, loc, rot_z, col)
    fl_h, lobby_h = 3.22, 4.30
    tot_h = lobby_h + (floors - 1) * fl_h
    yf = -depth * 0.5
    objs = [K.add_ao(M, f"{name}_AO", 0, 0, 0, width + 1.8, depth + 1.8, col)]

    objs.append(K.make_arch_box(f"{name}_Body", (0, 0.16, tot_h * 0.5), (width, depth - 0.32, tot_h), M["SILVER_ALU"], col, uv_tile=2.6, bevel=0.02, vcol_bot=(0.74, 0.76, 0.80)))
    build_visible_entrance(M, f"{name}_Lobby", 0.0, yf + 0.32, 4.4, 3.45, col, parent=root, canopy_mat=M["SILVER_ALU"])
    for sx in (-4.2, 4.2):
        K.build_recessed_window(M, f"{name}_1F_{sx:.0f}", sx, yf + 0.06, 1.85, 2.9, 2.85, 0.20, M["OFFICE_ALU"], M["SKY_OFFICE_GL"], col, mullions_x=1, mullions_z=0, parent=root)
    for fl in range(1, floors):
        fz = lobby_h + (fl - 1) * fl_h
        objs.append(K.make_arch_box(f"{name}_Band_{fl}", (0, 0.02, fz + 0.42), (width + 0.10, depth - 0.06, 0.84), M["SILVER_ALU"], col, bevel=0.015))
        K.build_recessed_window(M, f"{name}_Glass_{fl}", 0.0, yf + 0.03, fz + 1.98, width - 0.8, 1.96, 0.18, M["OFFICE_ALU"], M["SKY_OFFICE_GL"], col, mullions_x=6, mullions_z=0, parent=root)
    objs.append(K.make_arch_box(f"{name}_Crown", (0, 0.06, tot_h + 0.58), (width + 0.18, depth - 0.08, 1.15), M["SILVER_ALU"], col, bevel=0.02))
    objs.append(K.make_arch_box(f"{name}_Mech",  (-1.8, 0.8, tot_h + 2.1), (4.8, 3.6, 2.1), M["WHITE_TRIM"], col, bevel=0.02))
    build_vertical_blade_sign(M, f"{name}_Blade", -width * 0.5 + 0.25, yf - 0.62, 8.2, 3.4, blade_key, col, parent=root)
    K.parent_all(objs, root)
    return root


def build_showa_clinic_building(M, name, loc, rot_z, col, floors=4, width=10.4, depth=7.8, blade_key="BLADE_CLIN"):
    """Photos 2 & 9: 4F off-white stone/concrete Nagoya clinic/office w/ bright blue fascia & deep glass entry!"""
    root = K.make_parent_empty(name, loc, rot_z, col)
    fl_h, base_h = 3.05, 3.65
    tot_h = base_h + (floors - 1) * fl_h
    yf = -depth * 0.5
    objs = [K.add_ao(M, f"{name}_AO", 0, 0, 0, width + 1.4, depth + 1.4, col)]

    objs.append(K.make_arch_box(f"{name}_Body", (0, 0.14, tot_h * 0.5), (width, depth - 0.28, tot_h), M["CLINIC_WHITE"], col, uv_tile=2.2, bevel=0.018))
    # Bright cobalt-blue horizontal storefront fascia band (exact Taiko-dori Photo 2 signature!)
    objs.append(K.make_arch_box(f"{name}_BlueBand", (0, yf - 0.08, 3.35), (width + 0.12, 0.26, 0.56), M["CLINIC_BLUE"], col, bevel=0.012, vcol_ao=False))
    objs.append(K.make_arch_box(f"{name}_WhiteInset", (0, yf - 0.22, 3.35), (width * 0.56, 0.04, 0.34), M["PAINT_WHITE"], col, vcol_ao=False))
    # Deep visible glass clinic lobby entrance + secondary waiting-room window (Body front = yf+0.28)!
    build_visible_entrance(M, f"{name}_Entry", -1.9, yf + 0.28, 3.4, 2.75, col, parent=root, canopy_mat=M["CLINIC_BLUE"])
    K.build_recessed_window(M, f"{name}_WaitWin", 2.5, yf + 0.04, 1.55, 3.6, 2.15, 0.18, M["OFFICE_ALU"], M["OFFICE_GL"], col, mullions_x=2, mullions_z=0, parent=root)
    # Upper continuous Showa ribbon aluminum windows
    for fl in range(1, floors):
        fz = base_h + (fl - 1) * fl_h
        K.build_recessed_window(M, f"{name}_Win_{fl}", 0.0, yf + 0.02, fz + 1.55, width - 0.9, 1.65, 0.18, M["PIPE_ALU"], M["OFFICE_GL"], col, mullions_x=5, mullions_z=1, parent=root)
    objs.append(K.make_arch_box(f"{name}_Parapet", (0, 0.14, tot_h + 0.38), (width + 0.14, depth - 0.18, 0.76), M["GRANITE"], col, bevel=0.015))
    build_vertical_blade_sign(M, f"{name}_Blade", width * 0.5 - 0.20, yf - 0.58, 7.2, 3.1, blade_key, col, parent=root)
    K.parent_all(objs, root)
    return root


def build_rose_tile_mansion(M, name, loc, rot_z, col, floors=5, width=10.6, depth=7.6):
    """Photo 3: Warm dusty-rose ceramic-tiled Japanese corner mansion w/ deep balconies & visible entrance!"""
    root = K.make_parent_empty(name, loc, rot_z, col)
    fl_h = 2.85
    tot_h = 3.30 + (floors - 1) * fl_h
    yf = -depth * 0.5
    objs = [K.add_ao(M, f"{name}_AO", 0, 0, 0, width + 1.6, depth + 1.6, col)]
    objs.append(K.make_arch_box(f"{name}_Body", (0, 0.18, tot_h * 0.5), (width, depth - 0.36, tot_h), M["ROSE_TILE"], col, uv_tile=2.2, bevel=0.02))
    build_visible_entrance(M, f"{name}_Entry", -2.3, yf + 0.36, 3.4, 2.75, col, parent=root, canopy_mat=M["ROSE_TILE"])
    K.build_recessed_window(M, f"{name}_1FW", 2.6, yf + 0.08, 1.48, 3.6, 2.05, 0.20, M["IRON"], M["WIN_2F"], col, mullions_x=2, mullions_z=0, parent=root)
    for fl in range(1, floors):
        z0 = 3.30 + (fl - 1) * fl_h
        objs.append(K.make_arch_box(f"{name}_BFlr_{fl}", (0, yf - 0.45, z0 + 0.08), (width - 0.3, 1.08, 0.16), M["ROSE_TILE"], col, bevel=0.012))
        objs.append(K.make_arch_box(f"{name}_BPar_{fl}", (0, yf - 0.94, z0 + 0.56), (width - 0.3, 0.14, 0.90), M["ROSE_TILE"], col, uv_tile=2.0, bevel=0.012))
        for bi in range(3):
            bx = -3.1 + bi * 3.1
            K.build_recessed_window(M, f"{name}_W_{fl}_{bi}", bx, yf + 0.02, z0 + 1.32, 2.35, 1.88, 0.18, M["IRON"], M["WIN_2F"], col, mullions_x=1, mullions_z=0, parent=root)
            objs.append(K.make_arch_box(f"{name}_AC_{fl}_{bi}", (bx + 0.95, yf - 0.62, z0 + 0.42), (0.60, 0.26, 0.48), M["WHITE_TRIM"], col, bevel=0.01))
    objs.append(K.make_arch_box(f"{name}_ParaTop", (0, 0.18, tot_h + 0.40), (width + 0.14, depth - 0.22, 0.80), M["ROSE_TILE"], col, bevel=0.018))
    K.parent_all(objs, root)
    return root


def build_modern_twotone_mansion(M, name, loc, rot_z, col, floors=7, width=10.6, depth=7.8):
    """Photo 3: Crisp white & dark-slate 7F modern Nagoya apartment w/ frosted glass balconies!"""
    root = K.make_parent_empty(name, loc, rot_z, col)
    fl_h = 2.82
    tot_h = 3.35 + (floors - 1) * fl_h
    yf = -depth * 0.5
    objs = [K.add_ao(M, f"{name}_AO", 0, 0, 0, width + 1.6, depth + 1.6, col)]
    objs.append(K.make_arch_box(f"{name}_Core", (0, 0.20, tot_h * 0.5), (width, depth - 0.40, tot_h), M["CLINIC_WHITE"], col, uv_tile=2.4, bevel=0.02))
    # Dark charcoal slate architectural side flank panels (exact Photo 3 two-tone look!)
    for sx in (-width * 0.5 - 0.03, width * 0.5 + 0.03):
        objs.append(K.make_arch_box(f"{name}_Flank_{sx:.1f}", (sx, 0.25, tot_h * 0.5), (0.14, depth - 0.50, tot_h), M["SLATE_MODERN"], col, uv_tile=2.4))
    build_visible_entrance(M, f"{name}_Entry", 0.0, yf + 0.40, 3.8, 2.85, col, parent=root, canopy_mat=M["SLATE_MODERN"])
    for sx in (-3.6, 3.6):
        K.build_recessed_window(M, f"{name}_1FW_{sx:.0f}", sx, yf + 0.12, 1.55, 2.2, 2.05, 0.20, M["OFFICE_ALU"], M["OFFICE_GL"], col, mullions_x=1, mullions_z=0, parent=root)
    for fl in range(1, floors):
        z0 = 3.35 + (fl - 1) * fl_h
        objs.append(K.make_arch_box(f"{name}_Slab_{fl}", (0, yf - 0.52, z0 + 0.08), (width - 0.2, 1.18, 0.16), M["CLINIC_WHITE"], col, bevel=0.01))
        # Frosted pale-aqua glass balcony balustrades + aluminum top rail!
        objs.append(K.make_arch_box(f"{name}_GlsBalc_{fl}", (0, yf - 1.04, z0 + 0.60), (width - 0.4, 0.06, 0.94), M["FROST_GLASS"], col, vcol_ao=False))
        objs.append(K.make_arch_box(f"{name}_Rail_{fl}", (0, yf - 1.04, z0 + 1.10), (width - 0.3, 0.06, 0.05), M["PIPE_ALU"], col, vcol_ao=False))
        for bi in range(3):
            bx = -3.1 + bi * 3.1
            K.build_recessed_window(M, f"{name}_W_{fl}_{bi}", bx, yf + 0.02, z0 + 1.32, 2.35, 1.92, 0.18, M["OFFICE_ALU"], M["WIN_2F"], col, mullions_x=1, mullions_z=0, parent=root)
            objs.append(K.make_arch_box(f"{name}_AC_{fl}_{bi}", (bx - 0.92, yf - 0.66, z0 + 0.44), (0.58, 0.26, 0.48), M["WHITE_TRIM"], col, bevel=0.01))
    objs.append(K.make_arch_box(f"{name}_ParaTop", (0, 0.18, tot_h + 0.44), (width + 0.14, depth - 0.24, 0.88), M["SLATE_MODERN"], col, bevel=0.018))
    K.parent_all(objs, root)
    return root


def build_construction_site(M, name, loc, rot_z, col, floors=5, width=11.0, depth=8.2):
    """
    Photo 4: Iconic Japanese building under construction (工事中)!
      - Multi-story volume wrapped in white scaffolding mesh tarp (養生シート)
      - Two tiers of 45° angled blue debris-catch canopies (朝顔 / asagao) w/ diagonal steel struts
      - White solid steel perimeter hoarding (仮囲い) w/ blue/white striped corner poles & safety cones
      - Orange lattice tower crane jib rising above the top scaffolding!
    """
    root = K.make_parent_empty(name, loc, rot_z, col)
    tot_h = 3.2 + (floors - 1) * 2.9
    yf = -depth * 0.5
    objs = [K.add_ao(M, f"{name}_AO", 0, 0, 0, width + 2.2, depth + 2.2, col)]

    # 1. White scaffolding-wrapped building volume
    objs.append(K.make_arch_box(f"{name}_Wrap", (0, 0.2, 2.4 + (tot_h - 2.4) * 0.5), (width - 0.4, depth - 0.6, tot_h - 2.4), M["SCAFF_MESH"], col, uv_tile=3.6, bevel=0.03))
    # Top steel scaffolding guardrail pipe ring peeking above mesh
    for px in (-width * 0.46, 0.0, width * 0.46):
        objs.append(K.make_cyl(f"{name}_TopP_{px:.1f}", (px, yf + 0.45, tot_h + 0.65), 0.035, 1.30, M["PIPE_ALU"], col, segs=6))
    objs.append(K.make_cyl(f"{name}_TopBar", (0, yf + 0.45, tot_h + 1.25), 0.035, width - 0.5, M["PIPE_ALU"], col, segs=6, rot=(0, math.pi * 0.5, 0)))

    # 2. Solid white steel ground perimeter hoarding (仮囲い, H = 2.65m) + blue/white striped safety poles!
    objs.append(K.make_arch_box(f"{name}_Hoard", (0, 0.1, 1.32), (width + 0.5, depth + 0.3, 2.64), M["HOARDING_WHT"], col, uv_tile=2.8, bevel=0.015))
    for px in (-width * 0.48, -width * 0.16, width * 0.16, width * 0.48):
        objs.append(K.make_cyl(f"{name}_StripeP_{px:.1f}", (px, yf - 0.22, 1.32), 0.065, 2.64, M["SAFETY_BLUE"], col, segs=8))
    # Roadside blue-white safety cones along front hoarding edge
    for ci, cx in enumerate([-4.4, -2.2, 0.0, 2.2, 4.4]):
        objs.append(K.make_cyl(f"{name}_Cone_{ci}", (cx, yf - 0.62, 0.34), 0.14, 0.68, M["SAFETY_BLUE"], col, segs=8, r2=0.03))

    # 3. TWO TIERS of iconic 45° Blue Falling-Debris Catch Canopies (朝顔 / Asagao)!
    for ti, az in enumerate([3.65, 9.85]):
        # Angled blue net panel along front (-Y) face
        objs.append(K.make_arch_box(f"{name}_Asagao_{ti}", (0, yf - 0.72, az + 0.62), (width + 0.2, 1.95, 0.06), M["ASAGAO_BLUE"], col, rot=(math.radians(-42), 0, 0), uv_tile=2.0, vcol_ao=False))
        # Steel diagonal support struts under the canopy!
        for si in range(6):
            sx = -width * 0.46 + (width * 0.92) * (si / 5.0)
            objs.append(K.make_tube(f"{name}_Strut_{ti}_{si}", (sx, yf + 0.20, az - 0.25), (sx, yf - 1.40, az + 1.24), 0.032, M["PIPE_ALU"], col, segs=5))

    # 4. Orange Steel Tower Crane mast & diagonal jib peeking above the roof!
    objs.append(K.make_arch_box(f"{name}_CraneMast", (-2.6, 0.5, tot_h + 2.4), (1.1, 1.1, 4.8), M["CRANE_ORANGE"], col, bevel=0.02))
    objs.append(K.make_arch_box(f"{name}_CraneCab",  (-2.6, 0.0, tot_h + 4.4), (1.5, 1.6, 1.4), M["CRANE_ORANGE"], col, bevel=0.02))
    objs.append(K.make_tube(f"{name}_CraneJib", (-2.6, 0.5, tot_h + 4.8), (4.8, -1.8, tot_h + 7.4), 0.22, M["CRANE_ORANGE"], col, segs=4))
    objs.append(K.make_tube(f"{name}_CraneStay",(-2.6, 0.5, tot_h + 6.4), (4.6, -1.7, tot_h + 7.3), 0.05, M["IRON"], col, segs=4))

    K.parent_all(objs, root)
    return root


def build_showa_cream_house(M, name, loc, rot_z, col):
    """
    Photo 5: Everyday non-traditional 2F Showa/Heisei pale-yellow RC Japanese house!
      - Flat-roof boxy stucco body w/ concrete floor belt bands
      - Sliding aluminum windows w/ brown storm-shutter boxes (雨戸戸袋) & 2F window guard rails
      - Curved translucent polycarbonate porch/carport canopy over visible dark front door
      - Low brick garden planter wall + twin wall-mounted AC condensers w/ white PVC drain pipes!
    """
    root = K.make_parent_empty(name, loc, rot_z, col)
    w, d, h = 8.4, 6.2, 5.85
    yf = -d * 0.5
    objs = [K.add_ao(M, f"{name}_AO", 0, 0, 0, w + 1.2, d + 1.2, col)]

    objs.append(K.make_arch_box(f"{name}_Body", (0, 0.25, h * 0.5), (w, d - 0.5, h), M["SHOWA_YELLOW"], col, uv_tile=2.2, bevel=0.018))
    # Concrete floor cornice & roof fascia ledges (exact Photo 5 silhouette!)
    objs.append(K.make_arch_box(f"{name}_Belt1", (0, 0.15, 2.95), (w + 0.34, d - 0.25, 0.22), M["GRANITE"], col, bevel=0.015))
    objs.append(K.make_arch_box(f"{name}_RoofL", (0, 0.15, h + 0.12), (w + 0.52, d - 0.12, 0.26), M["GRANITE"], col, bevel=0.018))

    # Clearly visible dark recessed front door + low brick porch planter wall (Body front = yf+0.50)!
    build_visible_entrance(M, f"{name}_Door", 1.25, yf + 0.50, 1.55, 2.25, col, parent=root, canopy_mat=M["POLY_CARPORT"], warm_interior=False)
    # Curved polycarbonate porch/carport awning covering the front porch
    objs.append(K.make_arch_box(f"{name}_PolyRoof", (0.8, yf - 0.45, 2.52), (5.2, 1.45, 0.08), M["POLY_CARPORT"], col, rot=(math.radians(10), 0, 0), vcol_ao=False))
    for px in (-1.6, 3.2):
        objs.append(K.make_arch_box(f"{name}_PolyPost_{px:.1f}", (px, yf - 1.02, 1.22), (0.08, 0.08, 2.44), M["SHUTTER_BRN"], col, vcol_ao=False))
    # Low brick planter wall flanking entry + dark green potted shrubs
    for wx, ww in [(-1.9, 2.4), (2.7, 1.6)]:
        objs.append(K.make_arch_box(f"{name}_Planter_{wx:.1f}", (wx, yf - 0.95, 0.38), (ww, 0.24, 0.76), M["BRICK_PLANTER"], col, uv_tile=1.4, bevel=0.01))
        objs.append(K.make_arch_box(f"{name}_Shrub_{wx:.1f}",   (wx, yf - 0.65, 0.52), (ww * 0.75, 0.36, 0.42), M["GRASS_MUTE"], col, bevel=0.08))

    # 1F & 2F Sliding aluminum windows + brown storm-shutter pockets (雨戸戸袋) + 2F guard rails!
    K.build_recessed_window(M, f"{name}_W1L", -1.9, yf + 0.25, 1.48, 2.1, 1.55, 0.16, M["PIPE_ALU"], M["WIN_2F"], col, mullions_x=1, mullions_z=1, parent=root)
    objs.append(K.make_arch_box(f"{name}_Shut1", (-0.52, yf + 0.20, 1.48), (0.58, 0.12, 1.58), M["SHUTTER_BRN"], col, bevel=0.01))
    for wx, tag in [(-1.9, "2L"), (1.8, "2R")]:
        K.build_recessed_window(M, f"{name}_W{tag}", wx, yf + 0.25, 4.35, 2.0, 1.45, 0.16, M["PIPE_ALU"], M["WIN_2F"], col, mullions_x=1, mullions_z=1, has_rail=True, parent=root)
        objs.append(K.make_arch_box(f"{name}_Shut{tag}", (wx + 1.32, yf + 0.20, 4.35), (0.56, 0.12, 1.48), M["SHUTTER_BRN"], col, bevel=0.01))

    # Twin wall-mounted outdoor A/C condensers sitting on the 2F concrete ledge (Photo 5 classic!)
    for acx in (-3.2, -0.3):
        objs.append(K.make_arch_box(f"{name}_AC_{acx:.1f}", (acx, yf + 0.04, 3.36), (0.68, 0.28, 0.52), M["WHITE_TRIM"], col, bevel=0.012))
    K.build_rain_downspout(M, f"{name}_Drain", -w * 0.5 + 0.15, yf + 0.22, 0.0, h, col, parent=root)
    K.parent_all(objs, root)
    return root


def build_narrow_3f_townhouse(M, name, loc, rot_z, col):
    """Photo 5: Narrow 3-story beige-pink tiled modern Nagoya townhouse (3階建て狭小住宅) w/ bay windows!"""
    root = K.make_parent_empty(name, loc, rot_z, col)
    w, d, h = 6.2, 6.8, 8.8
    yf = -d * 0.5
    objs = [K.add_ao(M, f"{name}_AO", 0, 0, 0, w + 1.0, d + 1.0, col)]
    objs.append(K.make_arch_box(f"{name}_Body", (0, 0.2, h * 0.5), (w, d - 0.4, h), M["TOWN_PINK"], col, uv_tile=2.0, bevel=0.018))
    build_visible_entrance(M, f"{name}_Entry", -1.1, yf + 0.40, 1.9, 2.35, col, parent=root, canopy_mat=M["TOWN_PINK"])
    K.build_recessed_window(M, f"{name}_W1", 1.5, yf + 0.18, 1.45, 1.8, 1.55, 0.14, M["PIPE_ALU"], M["OFFICE_GL"], col, mullions_x=1, mullions_z=0, parent=root)
    # 2F & 3F Projecting Bay Windows!
    for fl, fz in [(2, 4.35), (3, 7.10)]:
        objs.append(K.make_arch_box(f"{name}_Bay_{fl}", (0.4, yf - 0.08, fz), (3.4, 0.56, 1.62), M["TOWN_PINK"], col, bevel=0.015))
        K.build_recessed_window(M, f"{name}_BW_{fl}", 0.4, yf - 0.36, fz, 2.9, 1.28, 0.12, M["OFFICE_ALU"], M["WIN_2F"], col, mullions_x=2, mullions_z=0, parent=root)
    # Rooftop stair penthouse + steel safety rail
    objs.append(K.make_arch_box(f"{name}_RoofBox", (-1.1, 0.9, h + 1.05), (2.6, 2.8, 2.1), M["TOWN_PINK"], col, bevel=0.015))
    objs.append(K.make_arch_box(f"{name}_RoofRail", (0, yf + 0.3, h + 0.55), (w - 0.3, 0.05, 1.05), M["IRON"], col, vcol_ao=False))
    K.parent_all(objs, root)
    return root


def build_corner_showa_shop(M, name, loc, rot_z, col):
    """Photos 3 & 6: 2F Corner Showa Snack/Manju Shop w/ bold red signboard, white mosaic tile & open shopfront!"""
    root = K.make_parent_empty(name, loc, rot_z, col)
    w, d = 7.4, 6.2
    yf = -d * 0.5
    objs = [K.add_ao(M, f"{name}_AO", 0, 0, 0, w + 1.2, d + 1.2, col)]
    objs.append(K.make_arch_box(f"{name}_1F", (0, 0.1, 1.65), (w, d - 0.2, 3.30), M["WHITE_MOSAIC"], col, uv_tile=1.8, bevel=0.015))
    objs.append(K.make_arch_box(f"{name}_2F", (0, 0.15, 4.55), (w - 0.15, d - 0.3, 2.50), M["CLINIC_WHITE"], col, uv_tile=2.2, bevel=0.015))
    # Bold red/orange Japanese storefront fascia signboard (Photo 3: おやつ・饅頭 太閤堂!)
    objs.append(K.make_arch_box(f"{name}_SignBox", (0, yf - 0.10, 3.05), (w + 0.16, 0.24, 0.92), M["IRON"], col, bevel=0.01))
    objs.append(_make_mapped_quad(f"{name}_SignFace", w + 0.08, 0.86, M["SHOP_MANJU"], col, loc=(0, yf - 0.23, 3.05)))
    # Red/white striped shop awning + visible recessed open shop window & entrance!
    objs.append(K.make_arch_box(f"{name}_Awning", (0, yf - 0.56, 2.48), (w - 0.4, 1.05, 0.12), M["AWNING"], col, rot=(math.radians(18), 0, 0), uv_tile=1.4))
    build_visible_entrance(M, f"{name}_ShopEntry", -1.6, yf + 0.20, 2.6, 2.25, col, parent=root, canopy_mat=M["AWNING"])
    K.build_recessed_window(M, f"{name}_Counter", 1.7, yf - 0.04, 1.32, 3.0, 1.78, 0.18, M["WOOD_DARK"], M["KISSA_WIN"], col, mullions_x=2, mullions_z=0, parent=root)
    # 2F sliding aluminum window + wall-mounted twin electric utility meters on corner (Photo 6!)
    K.build_recessed_window(M, f"{name}_2FW", 0.0, yf + 0.05, 4.55, 3.8, 1.45, 0.16, M["PIPE_ALU"], M["WIN_2F"], col, mullions_x=2, mullions_z=0, parent=root)
    for mz in (1.75, 2.15):
        objs.append(K.make_arch_box(f"{name}_Meter_{mz:.2f}", (w * 0.5 + 0.08, yf + 0.55, mz), (0.16, 0.24, 0.30), M["GRANITE"], col, bevel=0.01))
    # Dark kawara hip/gable roof
    K.build_curved_kawara_eave(M, f"{name}_RoofF", 0, -1.45, 7.15, w + 0.9, 3.8, 1.38, M["KAWARA"], col, rafters=True, ridge_cap=True, parent=root)
    K.build_curved_kawara_eave(M, f"{name}_RoofB", 0,  1.45, 7.15, w + 0.9, 3.8, 1.38, M["KAWARA"], col, rafters=False, flip_y=True, parent=root)
    K.parent_all(objs, root)
    return root


# ---------------------------------------------------------------------------
# 4. 24H COIN PARKING LOT (PHOTO 7 — ICONIC JAPANESE URBAN GAP FILLER!)
# ---------------------------------------------------------------------------

def build_coin_parking_lot(M, name, loc, rot_z, col):
    """
    Photo 7: Authentic Japanese 24h Coin Parking Lot (コインパーキング / Times-style):
      - Asphalt pad w/ 4 white-lined bays, concrete wheel stops & yellow steel wheel-lock flaps
      - Large twin-post yellow tariff signboard (当日24時まで600円 / 40分220円)
      - Angled yellow '24h PARK' illuminated sign + tall dark/yellow '24h P ← 空' totem
      - Yellow automated payment machine (精算機) under a curved blue polycarbonate canopy
      - 2 parked sculpted Japanese cars (Lapin + Crown Sedan)!
    Origin (0,0,0) = center front edge at sidewalk; extends +Y to +11.2m, width 12.4m.
    """
    root = K.make_parent_empty(name, loc, rot_z, col)
    lot_w, lot_d = 12.4, 10.6
    objs = []

    # Asphalt lot + perimeter low steel pipe guard fence
    objs.append(K.make_arch_box(f"{name}_Asphalt", (0, lot_d * 0.5, 0.03), (lot_w, lot_d, 0.06), M["ASPHALT_PK"], col, uv_tile=3.0, vcol_ao=False))
    objs.append(K.make_arch_box(f"{name}_BackWall", (0, lot_d - 0.15, 0.72), (lot_w, 0.24, 1.44), M["BLOCK_WALL"], col, uv_tile=1.8))

    # 4 Painted White Parking Bays + Concrete Wheel Stops + Yellow Wheel-Lock Flaps (フラップ板!)
    bay_w = 2.65
    for bi in range(5):
        bx = -5.3 + bi * bay_w
        objs.append(K.make_arch_box(f"{name}_Line_{bi}", (bx, 6.8, 0.068), (0.10, 4.9, 0.01), M["PAINT_WHITE"], col, vcol_ao=False))
        if bi < 4:
            cx_b = bx + bay_w * 0.5
            for dx_w in (-0.52, 0.52):
                objs.append(K.make_arch_box(f"{name}_Stop_{bi}_{dx_w:.1f}", (cx_b + dx_w, 8.85, 0.11), (0.58, 0.16, 0.11), M["GRANITE"], col, bevel=0.015))
            # Iconic yellow coin-parking lock flap plate in center of each bay!
            objs.append(K.make_arch_box(f"{name}_Flap_{bi}", (cx_b, 6.2, 0.085), (0.72, 0.42, 0.045), M["PARK_YEL"], col, bevel=0.008))

    # 1. Twin-Post Large Yellow Tariff Signboard (left entrance edge, facing street -Y!)
    tx, ty = -4.2, 0.95
    for dx in (-0.98, 0.98):
        objs.append(K.make_cyl(f"{name}_BdPost_{dx:.1f}", (tx + dx, ty, 1.32), 0.042, 2.64, M["PIPE_ALU"], col, segs=8))
    objs.append(K.make_arch_box(f"{name}_BdFrame", (tx, ty, 1.62), (2.06, 0.08, 1.98), M["PIPE_ALU"], col, bevel=0.01))
    objs.append(_make_mapped_quad(f"{name}_BdFront", 1.96, 1.88, M["PARK_BOARD"], col, loc=(tx, ty - 0.046, 1.62)))
    objs.append(_make_mapped_quad(f"{name}_BdBack",  1.96, 1.88, M["PARK_BOARD"], col, loc=(tx, ty + 0.046, 1.62), flip_n=True))

    # 2. Angled Yellow '24h PARK' Illuminated Box Sign + Tall '24h P ← 空' Totem + Yellow Payment Machine under Blue Canopy!
    px, py = -1.35, 1.25
    for dx in (-0.42, 0.42):
        objs.append(K.make_cyl(f"{name}_SgPost_{dx:.1f}", (px + dx, py, 0.95), 0.036, 1.90, M["WHITE_TRIM"], col, segs=8))
    objs.append(K.make_arch_box(f"{name}_SgBox", (px, py, 1.72), (1.18, 0.16, 0.96), M["PARK_YEL"], col, bevel=0.02))
    objs.append(_make_mapped_quad(f"{name}_SgFace", 1.10, 0.88, M["PARK_SIGN"], col, loc=(px, py - 0.086, 1.72)))

    # Tall '24h P ← 空' Illuminated Pole Sign
    objs.append(K.make_cyl(f"{name}_TotPole", (px + 0.65, py + 0.55, 2.25), 0.068, 4.50, M["PIPE_ALU"], col, segs=8))
    objs.append(K.make_arch_box(f"{name}_TotBox", (px + 0.65, py + 0.55, 3.85), (1.05, 0.24, 1.20), M["IRON"], col, bevel=0.015))
    objs.append(_make_mapped_quad(f"{name}_TotF", 0.98, 1.12, M["PARK_TOTEM"], col, loc=(px + 0.65, py + 0.42, 3.85)))
    objs.append(_make_mapped_quad(f"{name}_TotB", 0.98, 1.12, M["PARK_TOTEM"], col, loc=(px + 0.65, py + 0.68, 3.85), flip_n=True))

    # Yellow Payment Kiosk (精算機) beneath a Curved Blue Polycarbonate Rain Awning (Photo 7 centerpiece!)
    kx, ky = 0.25, 1.75
    objs.append(K.make_arch_box(f"{name}_Kiosk", (kx, ky, 0.86), (0.64, 0.54, 1.62), M["PARK_YEL"], col, bevel=0.02))
    objs.append(K.make_arch_box(f"{name}_KioskScr", (kx, ky - 0.275, 1.24), (0.42, 0.03, 0.36), M["IRON"], col, vcol_ao=False))
    objs.append(K.make_arch_box(f"{name}_KioskRoof", (kx, ky - 0.18, 1.98), (1.05, 1.22, 0.06), M["PARK_BLUE_RF"], col, rot=(math.radians(16), 0, 0), vcol_ao=False))
    for dx in (-0.42, 0.42):
        objs.append(K.make_tube(f"{name}_KioskStrut_{dx:.1f}", (kx + dx, ky + 0.22, 1.60), (kx + dx, ky - 0.65, 2.10), 0.022, M["PIPE_ALU"], col, segs=5))

    # 2 Parked Sculpted Japanese Vehicles in the Coin Parking bays!
    K.build_kei_car(M, f"{name}_Lapin", (-3.98, 6.75, 0.06), math.radians(90),  M["KEI_WHITE"],  col, parent=root, glb_path=K.VEH_LAPIN_GLB)
    K.build_kei_car(M, f"{name}_Crown", ( 3.98, 6.75, 0.06), math.radians(-88), M["KEI_SILVER"], col, parent=root, glb_path=K.VEH_CROWN_GLB)

    K.parent_all(objs, root)
    return root


# ---------------------------------------------------------------------------
# 5. AUTHENTIC NAGOYA MUNICIPAL BUS STOP (PHOTO 8: 1 大宮町 + GREEN ARCHED SHELTER!)
# ---------------------------------------------------------------------------

def build_nagoya_authentic_bus_stop(M, name, bx, by, oz, rot_z, stop_num, col, with_shelter=True):
    """
    Photo 8: Authentic Nagoya City Bus Stop (名古屋市バス):
      - Dark-brown framed rectangular backlit lightbox totem (1 栄, 2 太閤通, 3 大宮町, 4 桜通東)
      - Retro twin-wave arched green translucent fiberglass shelter on weathered twin steel posts!
      - Textured yellow Tenji tactile strip + wooden waiting bench!
    Local frame: -Y faces the roadway; +Y is back of sidewalk!
    """
    root = K.make_parent_empty(name, (bx, by, oz), rot_z, col)
    lb_mat = M[f"BUSSTOP_LB_{stop_num}"]
    objs = []

    # 1. Backlit Rectangular Nagoya Bus Stop Lightbox Totem (X = 0.0, Y = 0.0)
    objs.append(K.add_ao(M, f"{name}_TotAO", 0.0, 0.0, 0.0, 0.72, 0.72, col))
    objs.append(K.make_cyl(f"{name}_TotLeg", (0.0, 0.0, 0.34), 0.068, 0.68, M["BUS_FRAME_BRN"], col, segs=8))
    objs.append(K.make_arch_box(f"{name}_TotBox", (0.0, 0.0, 1.56), (0.56, 0.22, 1.84), M["BUS_FRAME_BRN"], col, bevel=0.015))
    objs.append(_make_mapped_quad(f"{name}_TotF", 0.50, 1.76, lb_mat, col, loc=(0.0, -0.114, 1.56)))
    objs.append(_make_mapped_quad(f"{name}_TotB", 0.50, 1.76, lb_mat, col, loc=(0.0,  0.114, 1.56), flip_n=True))

    # 2. Retro Twin-Wave Arched Green Fiberglass Bus Shelter (Photo 8 signature!) positioned cleanly beside totem!
    if with_shelter:
        sx0 = -2.35
        sy0 = 0.72
        # Twin weathered white-painted steel Y-columns w/ rusted weld joints & base boots!
        for px in (sx0 - 1.10, sx0 + 1.10):
            objs.append(K.add_ao(M, f"{name}_PostAO_{px:.1f}", px, sy0, 0.0, 0.55, 0.55, col))
            objs.append(K.make_cyl(f"{name}_BaseRust_{px:.1f}", (px, sy0, 0.16), 0.072, 0.32, M["BUS_SHELTER_RST"], col, segs=8))
            objs.append(K.make_cyl(f"{name}_Col_{px:.1f}", (px, sy0, 1.32), 0.062, 2.36, M["WHITE_TRIM"], col, segs=10))
            # Arched curved Y-ribs fanning out left & right to hold the twin-wave fiberglass roof!
            for sgn in (-1.0, 1.0):
                p_mid = (px + sgn * 0.28, sy0, 2.52)
                p_top = (px + sgn * 0.96, sy0, 2.74)
                objs.append(K.make_tube(f"{name}_ArchA_{px:.1f}_{sgn:.0f}", (px, sy0, 2.22), p_mid, 0.048, M["BUS_SHELTER_RST"], col, segs=6))
                objs.append(K.make_tube(f"{name}_ArchB_{px:.1f}_{sgn:.0f}", p_mid, p_top, 0.044, M["BUS_SHELTER_RST"], col, segs=6))

        # Sculpted Twin-Wave Pale-Green Translucent Fiberglass Roof Canopy (smooth 16-segment wave!)
        bm = bmesh.new()
        n_u, n_v = 16, 4
        rw, rd = 4.25, 1.55
        grid = []
        for iu in range(n_u + 1):
            tu = iu / float(n_u)
            lx = sx0 - rw * 0.5 + rw * tu
            # Double-arch wave profile matching Photo 8!
            wave_z = 2.72 + 0.16 * abs(math.cos(tu * 2.0 * math.pi))
            row = []
            for iv in range(n_v + 1):
                tv = iv / float(n_v)
                ly = sy0 - rd * 0.5 + rd * tv
                lz = wave_z - 0.10 * ((tv - 0.5) * 2.0) ** 2
                row.append(bm.verts.new((lx, ly, lz)))
            grid.append(row)
        for iu in range(n_u):
            for iv in range(n_v):
                f = bm.faces.new((grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]))
                f.smooth = True
        objs.append(K.finish_mesh(f"{name}_GreenCanopy", bm, M["BUS_SHELTER_GRN"], col, smooth=True))

    # 3. Textured Yellow Tenji Tactile Strip along curb edge + Compact Waiting Bench
    objs.append(_make_mapped_flat_quad(f"{name}_Tenji", 4.2, 0.36, M["TENJI_TILE"], col, loc=(-1.75, -0.44, 0.014), uv_rep=(11.0, 1.0)))
    objs.append(K.make_arch_box(f"{name}_Bench", (-2.25, 0.96, 0.44), (1.72, 0.40, 0.065), M["WOOD_DARK"], col, bevel=0.01))
    for lx in (-2.90, -1.60):
        objs.append(K.make_arch_box(f"{name}_BLeg_{lx:.1f}", (lx, 0.96, 0.22), (0.07, 0.36, 0.44), M["IRON"], col))

    K.parent_all(objs, root)
    return root


# ---------------------------------------------------------------------------
# 6. CORNER TENJI YELLOW TACTILE PATTERNS, MANHOLES, ROAD SIGNS & GUARDRAILS!
# ---------------------------------------------------------------------------

def build_corner_tenji_pattern(M, name, cx, cy, oz, rot_z, col):
    """Photo 6: Authentic curved L-shaped yellow Japanese tactile paving (点字ブロック) at sidewalk corners!"""
    root = K.make_parent_empty(name, (cx, cy, oz), rot_z, col)
    objs = []
    # Modular 0.35m x 0.35m yellow bumpy tactile tiles curving along the corner radius + T-pad to crosswalk!
    tile_coords = [
        # Arm along -X leading to crosswalk
        (-1.40, 0.0), (-1.05, 0.0), (-0.70, 0.0), (-0.35, 0.0),
        # Corner curved arc (2-wide warning cluster just like Photo 6!)
        ( 0.00, 0.00), ( 0.35, 0.00),
        ( 0.00, 0.35), ( 0.35, 0.35),
        ( 0.35, 0.70), ( 0.70, 0.70),
        ( 0.70, 1.05), ( 0.70, 1.40), ( 0.70, 1.75),
        # Crosswalk curb warning double-row
        (-0.35, -0.35), ( 0.00, -0.35),
    ]
    for ti, (tx, ty) in enumerate(tile_coords):
        objs.append(_make_mapped_flat_quad(f"{name}_T_{ti:02d}", 0.34, 0.34, M["TENJI_TILE"], col, loc=(tx, ty, 0.015), uv_rep=(1.0, 1.0)))
    K.parent_all(objs, root)
    return root


def build_nagoya_manhole(M, name, mx, my, mz, col, radius=0.38):
    """Photo 6: Weathered circular cast-iron Nagoya manhole cover embedded flush in sidewalk/asphalt."""
    return _make_mapped_flat_quad(name, radius * 2.0, radius * 2.0, M["MANHOLE"], col, loc=(mx, my, mz + 0.016))


def build_jp_road_sign(M, name, px, py, oz, rot_z, sign_key, col, height=2.95, rect=False, second_key=None, pole=True):
    """Photos 1, 3, 6, 9: Crisp double-sided Japanese road signs (40, No-Park, No-Entry, Up-Arrow, One-Way)!"""
    root = K.make_parent_empty(name, (px, py, oz), rot_z, col)
    objs = []
    if pole:
        objs.append(K.make_cyl(f"{name}_Pole", (0, 0, height * 0.5), 0.030, height, M["PIPE_ALU"], col, segs=8))
    keys = [sign_key] + ([second_key] if second_key else [])
    for ki, sk in enumerate(keys):
        sz = height - 0.18 - ki * 0.68
        if rect:
            objs.append(K.make_arch_box(f"{name}_Backing_{ki}", (0, 0, sz), (0.68, 0.03, 0.34), M["PIPE_ALU"], col, vcol_ao=False))
            objs.append(_make_mapped_quad(f"{name}_F_{ki}", 0.66, 0.32, M[sk], col, loc=(0, -0.020, sz)))
            objs.append(_make_mapped_quad(f"{name}_B_{ki}", 0.66, 0.32, M[sk], col, loc=(0,  0.020, sz), flip_n=True))
        else:
            objs.append(K.make_cyl(f"{name}_Rim_{ki}", (0, 0, sz), 0.31, 0.028, M["PIPE_ALU"], col, segs=18, rot=(math.pi * 0.5, 0, 0)))
            objs.append(_make_mapped_disc(f"{name}_F_{ki}", 0.30, M[sk], col, loc=(0, -0.018, sz)))
            objs.append(_make_mapped_disc(f"{name}_B_{ki}", 0.30, M[sk], col, loc=(0,  0.018, sz), flip_n=True))
    K.parent_all(objs, root)
    return root


def build_intersection_plaque(M, name, loc, rot_z, plaque_key, col):
    """Photo 1: White-with-blue-border Nagoya intersection name plaque (太閤通 / 大宮町 / 桜通東)."""
    root = K.make_parent_empty(name, loc, rot_z, col)
    objs = [
        K.make_arch_box(f"{name}_Frm", (0, 0, 0), (1.32, 0.05, 0.38), M["PIPE_ALU"], col, vcol_ao=False),
        _make_mapped_quad(f"{name}_F", 1.28, 0.34, M[plaque_key], col, loc=(0, -0.030, 0)),
        _make_mapped_quad(f"{name}_B", 1.28, 0.34, M[plaque_key], col, loc=(0,  0.030, 0), flip_n=True),
    ]
    K.parent_all(objs, root)
    return root


def build_wbeam_guardrail(M, name, p0, p1, oz, col):
    """Photo 2: Iconic white corrugated steel Japanese roadside W-beam guardrail (ガードレール)."""
    v0, v1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
    d = v1 - v0
    length = d.length
    if length < 0.5:
        return
    mid = (v0 + v1) * 0.5
    yaw = math.atan2(d.y, d.x)
    # Corrugated white W-beam rail + reflector strip + posts every 2.0m
    K.make_arch_box(f"{name}_Beam", (mid.x, mid.y, oz + 0.58), (length, 0.09, 0.30), M["WHITE_TRIM"], col, rot=(0, 0, yaw), bevel=0.015)
    n_p = max(2, int(length / 2.0) + 1)
    for pi in range(n_p):
        t = pi / float(max(1, n_p - 1))
        px = v0.x + d.x * t
        py = v0.y + d.y * t
        K.make_cyl(f"{name}_Post_{pi}", (px, py, oz + 0.36), 0.048, 0.72, M["WHITE_TRIM"], col, segs=8)


def build_sidewalk_bollards(M, name, p0, p1, oz, col, spacing=2.4):
    """Photo 5 & 6: Dark charcoal steel pedestrian bollards separating flush lane from residential edge."""
    v0, v1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
    d = v1 - v0
    n_b = max(2, int(d.length / spacing) + 1)
    for bi in range(n_b):
        t = bi / float(max(1, n_b - 1))
        bx, by = v0.x + d.x * t, v0.y + d.y * t
        K.make_cyl(f"{name}_B_{bi}", (bx, by, oz + 0.38), 0.045, 0.76, M["IRON"], col, segs=8)
        K.make_cyl(f"{name}_R_{bi}", (bx, by, oz + 0.64), 0.048, 0.07, M["WHITE_TRIM"], col, segs=8)


def build_vending_machine_detailed(M, name, loc, rot_z, body_mat, col):
    """Realistic Japanese vending machine (自販機) with mapped multi-row drinks texture."""
    root = K.make_parent_empty(name, loc, rot_z, col)
    objs = [
        K.add_ao(M, f"{name}_AO", 0, 0, 0, 1.35, 0.92, col),
        K.make_arch_box(f"{name}_Body", (0, 0, 0.92), (1.06, 0.66, 1.84), body_mat, col, bevel=0.02),
        _make_mapped_quad(f"{name}_Front", 0.98, 1.74, M["VEND_FRONT"], col, loc=(0, -0.336, 0.92)),
    ]
    K.parent_all(objs, root)
    return root
