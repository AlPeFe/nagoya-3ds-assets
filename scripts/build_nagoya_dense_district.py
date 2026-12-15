#!/usr/bin/env python3
"""
Nagoya Dense Urban District Builder (Blender 5.3 -> glTF 2.0 + Godot 4)
=======================================================================
Builds a rich, authentic Nagoya urban neighborhood (Sakae / Fushimi / Osu mix)
at the exact architectural relief & PBR craft of our approved Hero Block Pilot:
  - Wide 4-lane boulevard (2 lanes per direction) + landscaped central concrete median
  - Steel Pedestrian Overpass Bridge (Hodokyo, 歩道橋) crossing the 4-lane avenue w/ stairs & blue signs
  - Japanese Residential Mansions (5-6F, stacked balconies, AC units, exterior steel stairs)
  - 7-Story Nagoya Office Building (curtain-wall ribbon windows, stone piers, rooftop chillers)
  - Konbini + 5-space front asphalt parking lot (wheel stops, bollards, pylon sign, parked kei-cars)
  - Narrow flush residential side street WITH NO RAISED SIDEWALK (生活道路 / 路側帯 painted stripes)
  - Traditional Japanese Walled Ikkodate houses (concrete-block garden walls w/ kawara coping & gates)
  - Small Neighborhood Temple / Shrine Precinct (ishigaki wall, steps, muted vermilion torii, hondo, toro)
  - Small Urban Neighborhood Park (pipe fence, gravel court, pergola, benches, drinking fountain, slide)
  - Hero Machiya + Hero Kissa Cafe + Bus Stop + Nagoya City Bus (NS-355) + Alpha-Cutout Zelkova Trees
  - Static 2K partly-cloudy HDRI panorama sky + 5 Cycles AgX QA renders (incl. night avenue!)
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
import nagoya_authentic_pack as AUTH
import nagoya_loop_extension as LOOP

OUT_DIR    = os.path.join(REPO, "assets", "scene_nagoya_district")
RENDER_DIR = os.path.join(REPO, "renders")
TEX_DIR    = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures")
HDRI_DAY   = os.path.join(TEX_DIR, "sky_nagoya_day_sunflowers_2k.hdr")
HDRI_DUSK  = os.path.join(TEX_DIR, "sky_nagoya_dusk_kloppenheim06_2k.hdr")
HDRI_NIGHT = os.path.join(TEX_DIR, "sky_nagoya_night_kloppenheim07_2k.hdr")
BUS_GLB    = os.path.join(REPO, "assets", "bus_nagoya_ns355", "nagoya_bus_3ds_512.glb")
ADULT_GLB  = os.path.join(REPO, "assets", "npc_nagoya_adult_psx3ds", "npc_nagoya_adult_psx3ds.glb")
WOMAN_GLB  = os.path.join(REPO, "assets", "npc_nagoya_woman_psx3ds", "npc_nagoya_woman_psx3ds.glb")
DRIVER_GLB = os.path.join(REPO, "assets", "npc_nagoya_driver_psx3ds", "npc_nagoya_driver_psx3ds.glb")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

# Clean scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def make_col(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


col_roads = make_col("District_Roads_Sidewalks")
col_north = make_col("District_North_Blocks")
col_south = make_col("District_South_Blocks")
col_lane  = make_col("District_SideLane_Houses")
col_bg    = make_col("District_Background_Skyline")
col_props = make_col("District_Street_Life")
col_trees = make_col("District_Zelkova_Trees")
col_bus   = make_col("District_Vehicles")

M = K.create_material_palette()
AUTH.register_authentic_materials(M)
# Extra concrete utility pole + Tokyo Bus Guide municipal traffic materials
M["CONC_POLE"] = K.make_pbr_mat(
    "Nagoya_ConcPole", K.T("tex_plaster_diff.png"), K.T("tex_plaster_norm.png"),
    rough_val=0.88, norm_str=0.45, tint=(0.74, 0.75, 0.77)
)
M["SIG_GREEN"]  = K.make_pbr_mat("Nagoya_SigGreen",  color=(0.10, 0.92, 0.56), rough_val=0.20, emit_val=3.2, use_vcol=False)
M["SIG_AMBER"]  = K.make_pbr_mat("Nagoya_SigAmber",  color=(0.98, 0.64, 0.08), rough_val=0.22, emit_val=0.25, use_vcol=False)
M["SIG_RED"]    = K.make_pbr_mat("Nagoya_SigRed",    color=(0.96, 0.14, 0.10), rough_val=0.20, emit_val=3.2, use_vcol=False)
M["SIG_OFF"]    = K.make_pbr_mat("Nagoya_SigOff",    color=(0.06, 0.07, 0.08), rough_val=0.35, use_vcol=False)
M["POST_RED"]   = K.make_pbr_mat("Nagoya_PostRed",   color=(0.68, 0.12, 0.10), rough_val=0.44, metallic=0.18)
M["MIRROR_ORG"] = K.make_pbr_mat("Nagoya_MirrorOrg", color=(0.86, 0.36, 0.06), rough_val=0.42, metallic=0.15)
M["MIRROR_GLS"] = K.make_pbr_mat("Nagoya_MirrorGls", color=(0.74, 0.78, 0.82), rough_val=0.06, metallic=0.92, use_vcol=False)
M["VEND_GLOW"]  = K.make_pbr_mat("Nagoya_VendGlow",  color=(0.94, 0.97, 1.00), rough_val=0.24, emit_val=1.35, use_vcol=False)
M["SIGN_BLUE"]  = K.make_pbr_mat("Nagoya_SignBlue",  color=(0.08, 0.32, 0.62), rough_val=0.40, use_vcol=False)


# ---------------------------------------------------------------------------
# 1. WIDE 4-LANE AVENUE + LANDSCAPED MEDIAN + SIDEWALKS + FLUSH NO-SIDEWALK LANE
# ---------------------------------------------------------------------------

def build_crowned_carriageway(name, x0, x1, y0, y1, mat, col, tile_len=7.2):
    """Crowned 2-lane carriageway (+2.5 cm center crown) with exact UV alignment across [y0..y1]."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    nx, ny = 32, 6
    w = y1 - y0
    grid = []
    for ix in range(nx + 1):
        tx = ix / float(nx)
        x = x0 + (x1 - x0) * tx
        row = []
        for iy in range(ny + 1):
            ty = iy / float(ny)
            y = y0 + w * ty
            crown = 0.024 * math.sin(ty * math.pi)
            row.append(bm.verts.new((x, y, crown)))
        grid.append(row)
    for ix in range(nx):
        for iy in range(ny):
            f = bm.faces.new((grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]))
            f.smooth = True
            for lp in f.loops:
                u = (lp.vert.co.y - y0) / w
                v = lp.vert.co.x / tile_len
                lp[uv_l].uv = (u, v)
    return K.finish_mesh(name, bm, mat, col, smooth=True)


def build_flush_side_lane(name, x0, x1, y0, y1, mat, col, tile_len=6.5):
    """Narrow residential Japanese street WITH NO RAISED SIDEWALK (painted 路側帯 stripes on flush asphalt)."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    nx, ny = 4, 18
    w = x1 - x0
    grid = []
    for ix in range(nx + 1):
        tx = ix / float(nx)
        x = x0 + w * tx
        row = []
        for iy in range(ny + 1):
            ty = iy / float(ny)
            y = y0 + (y1 - y0) * ty
            z = 0.018 + 0.008 * math.sin(tx * math.pi)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for ix in range(nx):
        for iy in range(ny):
            f = bm.faces.new((grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]))
            f.smooth = True
            for lp in f.loops:
                u = (lp.vert.co.x - x0) / w
                v = (lp.vert.co.y - y0) / tile_len
                lp[uv_l].uv = (u, v)
    return K.finish_mesh(name, bm, mat, col, smooth=True)


def build_road_network():
    c = col_roads
    sz = 0.18
    x_min, x_max = -78.0, 86.0

    # Deep ground backing slab beneath the whole closed loop + outer urban skyline ring!
    K.make_arch_box("District_BaseGround", (0.0, -24.0, -0.18), (245.0, 215.0, 0.32), M["ASPHALT_PK"], c, uv_tile=6.0, vcol_ao=False)

    # 1. Twin 2-Lane Carriageways (4 lanes total!)
    build_crowned_carriageway("Avenue_North2Lanes", x_min, x_max,  0.55,  7.15, M["ASPHALT_2L"], c, tile_len=7.4)
    build_crowned_carriageway("Avenue_South2Lanes", x_min, x_max, -7.15, -0.55, M["ASPHALT_2L"], c, tile_len=7.4)
    # Center median gap asphalt backing (under crosswalks & junctions)
    K.make_arch_box("Avenue_MedianBase", (3.0, 0.0, 0.004), (x_max - x_min, 1.24, 0.014), M["ASPHALT_PK"], c, uv_tile=3.0, vcol_ao=False)

    # 2. Landscaped Central Concrete Median Strip (broken cleanly at West/East Loop Intersections X=+-58, West Crosswalk X=-13.5 & Side Lane X=+12.0!)
    median_segs = [(-78.0, -64.5), (-51.5, -16.0), (-11.0, 8.8), (15.2, 51.5), (64.5, 84.0)]
    for si, (mx0, mx1) in enumerate(median_segs):
        mlen = mx1 - mx0
        mcx = (mx0 + mx1) * 0.5
        K.make_arch_box(f"Median_Curb_{si}", (mcx, 0.0, 0.08), (mlen, 1.08, 0.16), M["GRANITE"], c, uv_tile=1.8, bevel=0.022, vcol_bot=(0.62, 0.62, 0.64))
        K.make_arch_box(f"Median_Grass_{si}", (mcx, 0.0, 0.165), (mlen - 0.36, 0.72, 0.04), M["GRASS_MUTE"], c, uv_tile=1.8, vcol_ao=False)
        # Low trimmed roadside hedge blocks along the median (breaks flat concrete bar!)
        n_hedge = max(2, int(mlen / 6.5))
        for hi in range(n_hedge):
            hx = mx0 + 2.2 + (mlen - 4.4) * (hi / float(max(1, n_hedge - 1))) if n_hedge > 1 else mcx
            K.make_arch_box(f"Median_Hedge_{si}_{hi}", (hx, 0.0, 0.36), (3.4, 0.54, 0.38), M["GRASS_MUTE"], c, uv_tile=1.2, bevel=0.06, vcol_bot=(0.48, 0.52, 0.44))

    # 3. Painted White Zebra Crosswalks (West Crosswalk at X=-13.5 + Side Lane Crossing at Y=+8.4!)
    for zi in range(11):
        zy = -6.2 + zi * 1.24
        if abs(zy) < 0.45:
            continue
        K.make_arch_box(f"Crosswalk_W_{zi}", (-13.5, zy, 0.028), (3.4, 0.52, 0.012), M["PAINT_WHITE"], c, vcol_ao=False)
    # White stop lines before West crosswalk (left-hand traffic in Japan!)
    K.make_arch_box("StopLine_NW", (-10.6,  3.85, 0.028), (0.38, 6.2, 0.012), M["PAINT_WHITE"], c, vcol_ao=False)
    K.make_arch_box("StopLine_SE", (-16.4, -3.85, 0.028), (0.38, 6.2, 0.012), M["PAINT_WHITE"], c, vcol_ao=False)
    # Crosswalk stripes across the mouth of the Flush Side Lane (X=+9.3..+14.7, Y=+8.4)
    for zi in range(5):
        zx = 10.0 + zi * 1.0
        K.make_arch_box(f"Crosswalk_Lane_{zi}", (zx, 8.6, 0.028), (0.45, 2.2, 0.012), M["PAINT_WHITE"], c, vcol_ao=False)
    # White "止まれ" style stop bar on the side lane exiting onto the 4-lane avenue
    K.make_arch_box("StopLine_SideLane", (13.2, 10.6, 0.028), (2.2, 0.34, 0.012), M["PAINT_WHITE"], c, vcol_ao=False)

    # 4. Flush Narrow Residential Side Street (NO RAISED SIDEWALK! 路側帯 painted stripes!)
    build_flush_side_lane("SideLane_FlushAsphalt", 9.3, 14.7, 7.10, 48.0, M["ASPHALT_SL"], c, tile_len=6.5)

    # 5. Concrete Drainage Gutters & Cast-Iron Drain Grates along outer curbs
    for side_y in (-7.02, 7.02):
        K.make_arch_box(f"Gutter_{side_y:.1f}", (3.0, side_y, -0.004), (x_max - x_min, 0.34, 0.02), M["GRANITE"], c, uv_tile=2.0, vcol_ao=False)
    for gi, gx in enumerate([-45.0, -24.0, -11.5, -5.0, 2.5, 19.5, 31.0, 44.0]):
        K.make_arch_box(f"Grate_N_{gi}", (gx,  7.00, 0.008), (0.94, 0.28, 0.016), M["IRON"], c, vcol_ao=False)
        K.make_arch_box(f"Grate_S_{gi}", (gx, -7.00, 0.008), (0.94, 0.28, 0.016), M["IRON"], c, vcol_ao=False)

    # 6. Raised Stone North Sidewalk (split cleanly for Konbini flush driveway apron & Flush Side Lane!)
    north_sw_segs = [
        ("NW",  -78.0, -42.7),
        ("NM",  -26.3,   9.3),
        ("NE",   14.7,  86.0),
    ]
    for tag, sx0, sx1 in north_sw_segs:
        slen = sx1 - sx0
        scx = (sx0 + sx1) * 0.5
        K.make_arch_box(f"Sidewalk_N_{tag}", (scx, 12.2, sz * 0.5), (slen, 9.8, sz), M["SIDEWALK"], c, uv_tile=2.2, vcol_ao=False)
        # Beveled granite curb blocks along Y = +7.28
        n_curb = max(2, int(slen / 1.8))
        bw = slen / float(n_curb)
        for ci in range(n_curb):
            cx = sx0 + (ci + 0.5) * bw
            K.make_arch_box(f"Curb_N_{tag}_{ci:02d}", (cx, 7.28, sz * 0.5), (bw - 0.04, 0.20, sz), M["GRANITE"], c, uv_tile=1.4, bevel=0.022, vcol_bot=(0.60, 0.60, 0.62))

    # Konbini Flush Sloped Concrete Driveway Apron (X = -42.7 .. -26.3, Y = +7.2 .. +11.4, smooth low entry!)
    K.make_arch_box("Konbini_Apron", (-34.5, 9.3, 0.03), (16.4, 4.2, 0.06), M["SIDEWALK"], c, uv_tile=2.2, vcol_ao=False)
    K.make_arch_box("Konbini_ApronCurb", (-34.5, 7.28, 0.03), (16.4, 0.22, 0.06), M["GRANITE"], c, uv_tile=1.6, bevel=0.015)

    # 7. Raised Stone South Sidewalk (split cleanly at West X=-58 and East X=+58 Loop Intersections!)
    south_sw_segs = [
        ("SW", -78.0, -62.5),
        ("SM", -53.5,  53.5),
        ("SE",  62.5,  86.0),
    ]
    for tag, sx0, sx1 in south_sw_segs:
        slen = sx1 - sx0
        scx = (sx0 + sx1) * 0.5
        K.make_arch_box(f"Sidewalk_S_{tag}", (scx, -15.8, sz * 0.5), (slen, 17.2, sz), M["SIDEWALK"], c, uv_tile=2.2, vcol_ao=False)
        n_curb_s = max(2, int(slen / 1.9))
        bw_s = slen / float(n_curb_s)
        for ci in range(n_curb_s):
            cx = sx0 + (ci + 0.5) * bw_s
            K.make_arch_box(f"Curb_S_{tag}_{ci:02d}", (cx, -7.28, sz * 0.5), (bw_s - 0.04, 0.20, sz), M["GRANITE"], c, uv_tile=1.4, bevel=0.022, vcol_bot=(0.60, 0.60, 0.62))

    # 8. Authentic Curved Corner Yellow Tactile Paving (Photo 6: 点字ブロック) + Circular Cast-Iron Manholes + Occasional Blue Bike Arrows!
    AUTH.build_corner_tenji_pattern(M, "Tenji_Cross_NW", -12.8,  8.38, sz,  math.pi,       c)
    AUTH.build_corner_tenji_pattern(M, "Tenji_Cross_SW", -12.8, -8.38, sz, -math.pi * 0.5, c)
    AUTH.build_corner_tenji_pattern(M, "Tenji_Lane_W",     8.4,  8.38, sz,  math.pi * 0.5, c)
    AUTH.build_corner_tenji_pattern(M, "Tenji_Lane_E",    15.6,  8.38, sz,  0.0,           c)
    # Occasional pale-blue Nagoya bicycle-lane edge chevrons near Sakae West crossing & East approach (Photos 1 & 3!)
    AUTH.build_blue_bike_lane_arrows(M, "BlueBike_SakaeN", (-18.5,  6.55), math.pi, 3, c, spacing=4.2)
    AUTH.build_blue_bike_lane_arrows(M, "BlueBike_SakaeS", ( 22.0, -6.55), 0.0,     3, c, spacing=4.2)
    for mi, (mx, my, mz) in enumerate([
        (-11.4, 8.85, sz), (-11.4, -8.85, sz), (8.2, 9.25, sz), (16.2, 8.85, sz), (10.3, 18.2, 0.02),
    ]):
        AUTH.build_nagoya_manhole(M, f"SakaeManhole_{mi}", mx, my, mz, c)


# ---------------------------------------------------------------------------
# 2. ASSEMBLE ALL NAGOYA URBAN BLOCKS (NORTH, SOUTH, SIDE LANE, BACKGROUND!)
# ---------------------------------------------------------------------------

def build_all_buildings():
    oz = 0.18

    # === NORTH SIDE OF 4-LANE AVENUE (West -> East, facing South -Y, rot_z = 0.0) ===
    # Far-West 4F Showa Clinic Building w/ bright blue fascia & deep visible glass lobby (Photo 2!)
    AUTH.build_showa_clinic_building(M, "North_Clinic_FarW", (-50.5, 16.8, oz), 0.0, col_north, floors=4, blade_key="BLADE_CLIN")
    # Konbini + 5-space Front Asphalt Parking Lot + 2 Parked Sculpted Cars + Pylon Sign!
    K.build_konbini_with_parking(M, "North_Konbini_Lot", (-34.5, 11.4, 0.0), 0.0, col_north)
    # 6-Story Dusty-Rose Ceramic Tiled Japanese Residential Mansion (Photo 3!)
    AUTH.build_rose_tile_mansion(M, "North_RoseMansion_MidW", (-19.2, 16.8, oz), 0.0, col_north, floors=6)
    # Hero Pilot Machiya right behind Sakae Bus Stop!
    K.build_hero_machiya(M, "North_Hero_Machiya", (-7.0, 14.9, oz), 0.0, col_north)
    # Hero Pilot Kissa Cafe & Bakery right beside Machiya!
    K.build_hero_kissa(M, "North_Hero_Kissa", (2.8, 15.2, oz), 0.0, col_north)

    # --- FLUSH NO-SIDEWALK RESIDENTIAL SIDE LANE (X = +9.3 .. +14.7, Y = +7.2 .. +48.0) ---
    # Authentic mixed Nagoya residential lane: modern Showa pale-yellow RC house + 3F pink-beige townhouse + traditional walled ikkodate (Photo 5!)
    AUTH.build_showa_cream_house(M, "SideLane_Cream_W1", (4.8, 23.8, 0.02), math.pi * 0.5, col_lane)
    K.build_walled_ikkodate(M, "SideLane_House_W2", (4.6, 35.0, 0.02), math.pi * 0.5, col_lane, seed=19)
    AUTH.build_narrow_3f_townhouse(M, "SideLane_Town3F_E1", (19.0, 27.2, 0.02), -math.pi * 0.5, col_lane)
    K.build_walled_ikkodate(M, "SideLane_House_E2", (19.4, 38.8, 0.02), -math.pi * 0.5, col_lane, seed=29)
    # Quiet closing house at the North end of the side lane (blocks void at end of alley!)
    K.build_walled_ikkodate(M, "SideLane_House_End", (12.0, 49.5, 0.02), 0.0, col_lane, seed=31)
    # Dark steel sidewalk bollards lining the flush residential lane edge (Photos 5 & 6!)
    AUTH.build_sidewalk_bollards(M, "SideLane_BollardsW", (9.55, 13.5), (9.55, 29.5), 0.02, col_props, spacing=2.6)

    # --- STEEL PEDESTRIAN OVERPASS BRIDGE (Hodokyo, 歩道橋) SPANNING ALL 4 LANES! ---
    K.build_pedestrian_overpass(M, "Nagoya_Hodokyo_Overpass", 16.5, col_roads)

    # --- EAST OF OVERPASS: TERRACOTTA BRICK OFFICE + SILVER CURTAIN-WALL OFFICE (Photo 1!) ---
    AUTH.build_terracotta_office(M, "North_TerraOffice_7F", (31.5, 16.8, oz), 0.0, col_north, floors=7, blade_key="BLADE_IZAK")
    AUTH.build_silver_curtain_office(M, "North_SilverOffice_7F", (46.0, 16.8, oz), 0.0, col_north, floors=7, blade_key="BLADE_FUD")

    # === SOUTH SIDE OF 4-LANE AVENUE (West -> East, facing North +Y, rot_z = math.pi) ===
    # Small Neighborhood Temple / Shrine Precinct (ishigaki wall, stone steps, torii, temizuya, hondo!)
    K.build_small_temple(M, "South_Temple_Precinct", (-37.5, -18.5, oz), math.pi, col_south)
    # Small Urban Neighborhood Park (pipe fence, gravel court, pergola, benches, fountain, slide!)
    K.build_neighborhood_park(M, "South_Jido_Park", (-18.0, -17.6, oz), math.pi, col_south)
    # South Shotengai canyon: Iconic Hyper-Themed Sakae Gyoza Izakaya (餃子のかっちゃん) + Hero Kissa facing Bus Stop!
    AUTH.build_sakae_izakaya_building(M, "South_SakaeIzakaya", (-3.0, -15.2, oz), math.pi, col_south)
    K.build_hero_kissa(M, "South_Kissa", (7.2, -15.4, oz), math.pi, col_south)
    # 2F Corner Showa Snack/Manju Shop right behind South Overpass Pier (Photos 3 & 6!)
    AUTH.build_corner_showa_shop(M, "South_ShowaShop_Mid", (17.3, -15.8, oz), math.pi, col_south)
    # Iconic 5F White Corner Zakkyo-Biru (雑居ビル w/ open exterior concrete staircase & stacked tenant signs!)
    AUTH.build_sakae_zakkyo_building(M, "South_SakaeZakkyo_E", (29.5, -16.8, oz), math.pi, col_south, floors=5)
    # ACTIVE URBAN CONSTRUCTION SITE (Photo 4: white scaffolding mesh, blue 45° asagao canopies & orange crane!)
    AUTH.build_construction_site(M, "South_ConstructionSite_E", (43.5, -16.8, oz), math.pi, col_south, floors=5)

    # === BACKGROUND DENSITY SKYLINE ROW (NORTH & INNER LOOP CORE — ZERO VOID EDGES!) ===
    K.build_office_building(M, "BG_Office_NW", (-34.5, 38.5, 0.0), 0.0, col_bg, floors=6)
    K.build_jp_mansion(M, "BG_Mansion_N1", (-17.5, 34.5, 0.0), 0.0, col_bg, floors=6, wall_mat_key="MANSION_T2")
    K.build_jp_mansion(M, "BG_Mansion_N2", (-5.5, 32.0, 0.0), 0.0, col_bg, floors=5, wall_mat_key="MANSION_T1")
    K.build_jp_mansion(M, "BG_Mansion_NE", (34.5, 35.0, 0.0), 0.0, col_bg, floors=6, wall_mat_key="MANSION_T1")
    K.build_office_building(M, "BG_Office_FarE", (59.5, 17.2, oz), 0.0, col_bg, floors=7)
    K.build_jp_mansion(M, "BG_Mansion_FarE2", (74.0, 17.0, oz), 0.0, col_bg, floors=6, wall_mat_key="MANSION_T1")
    # Far-West North avenue closing blocks
    K.build_office_building(M, "BG_Office_FarWN", (-65.5, 17.2, oz), 0.0, col_bg, floors=6)
    K.build_jp_mansion(M, "BG_Mansion_FarWN2", (-52.0, 35.0, 0.0), 0.0, col_bg, floors=6, wall_mat_key="MANSION_T1")

    # Inner-loop central city block core (back-to-back between Sakae South & Osu South Loop!)
    K.build_jp_mansion(M, "BG_Mansion_SW", (-32.0, -34.5, 0.0), math.pi, col_bg, floors=5, wall_mat_key="MANSION_T2")
    K.build_jp_mansion(M, "BG_Mansion_SM", (-11.0, -33.5, 0.0), math.pi, col_bg, floors=6, wall_mat_key="MANSION_T1")
    K.build_office_building(M, "BG_Office_SE", (10.5, -34.5, 0.0), math.pi, col_bg, floors=6)
    K.build_jp_mansion(M, "BG_Mansion_SE", (32.5, -34.5, 0.0), math.pi, col_bg, floors=6, wall_mat_key="MANSION_T2")

    # Distant Iconic Nagoya TV Tower (Mirai Tower) down the East vanishing point of the 4-lane avenue!
    tx_t, ty_t = 88.0, 0.0
    for lx, ly in [(-2.2, -2.2), (2.2, -2.2), (2.2, 2.2), (-2.2, 2.2)]:
        K.make_arch_box(
            f"NagoyaTVTower_Leg_{lx}_{ly}", (tx_t + lx * 0.55, ty_t + ly * 0.55, 7.5),
            (0.65, 0.65, 15.0), M["WHITE_TRIM"], col_bg, rot=(ly * 0.07, -lx * 0.07, 0.0), vcol_ao=False
        )
    K.make_arch_box("NagoyaTVTower_Deck1", (tx_t, ty_t, 15.2), (4.8, 4.8, 1.8), M["WHITE_TRIM"], col_bg, vcol_ao=False)
    K.make_cyl("NagoyaTVTower_Shaft", (tx_t, ty_t, 21.0), 1.4, 10.5, M["WHITE_TRIM"], col_bg, segs=8, r2=0.85)
    K.make_arch_box("NagoyaTVTower_Deck2", (tx_t, ty_t, 26.8), (3.4, 3.4, 1.4), M["WHITE_TRIM"], col_bg, vcol_ao=False)
    K.make_cyl("NagoyaTVTower_Spire", (tx_t, ty_t, 33.0), 0.42, 11.5, M["WHITE_TRIM"], col_bg, segs=8, r2=0.06)
    K.make_cyl("NagoyaTVTower_Beacon", (tx_t, ty_t, 38.8), 0.28, 0.42, M["BEACON_RED"], col_bg, segs=8)


# ---------------------------------------------------------------------------
# 3. STREET LIFE, UTILITY POLES, OVERHEAD WIRES, STREETLAMPS, BIKES & TREES
# ---------------------------------------------------------------------------

def build_bike(bname, x, y, oz, yaw, col):
    K.add_ao(M, f"{bname}_AO", x, y, oz, 1.95, 0.75, col)
    ca, sa = math.cos(yaw), math.sin(yaw)
    lean = math.radians(7.0)

    def pt(lx, ly, lz):
        ly_l = ly * math.cos(lean) - lz * math.sin(lean)
        lz_l = ly * math.sin(lean) + lz * math.cos(lean)
        return (x + lx * ca - ly_l * sa, y + lx * sa + ly_l * ca, oz + lz_l)

    for tag, wx in [("F", 0.54), ("R", -0.54)]:
        K.make_cyl(f"{bname}_Tire_{tag}", pt(wx, 0, 0.32), 0.32, 0.055, M["TIRE"], col, segs=14, rot=(math.pi * 0.5 + lean, 0, yaw))
        K.make_cyl(f"{bname}_Rim_{tag}",  pt(wx, 0, 0.32), 0.25, 0.062, M["PIPE_ALU"], col, segs=12, rot=(math.pi * 0.5 + lean, 0, yaw))
    for si, (a, b, r) in enumerate([
        (pt(-0.54, 0, 0.32), pt(-0.06, 0, 0.28), 0.017), (pt(-0.54, 0, 0.32), pt(-0.22, 0, 0.78), 0.017),
        (pt(-0.06, 0, 0.28), pt(-0.22, 0, 0.78), 0.020), (pt(-0.06, 0, 0.28), pt(0.42, 0, 0.62), 0.020),
        (pt(0.42, 0, 0.62),  pt(0.36, 0, 0.96), 0.020),  (pt(0.54, 0, 0.32),  pt(0.42, 0, 0.62), 0.017),
    ]):
        K.make_tube(f"{bname}_Frm_{si}", a, b, r, M["BIKE_TEAL"], col, segs=6)
    K.make_tube(f"{bname}_HBar", pt(0.34, -0.26, 0.98), pt(0.34, 0.26, 0.98), 0.014, M["IRON"], col, segs=6)
    K.make_arch_box(f"{bname}_Saddle", pt(-0.24, 0, 0.84), (0.24, 0.15, 0.06), M["WOOD_DARK"], col, rot=(lean, 0, yaw), bevel=0.01)
    K.make_arch_box(f"{bname}_Basket", pt(0.52, 0, 0.80), (0.28, 0.34, 0.22), M["IRON"], col, rot=(lean, 0, yaw), bevel=0.01)


def build_catenary_wire(name, p0, p1, sag, col):
    bm = bmesh.new()
    v0, v1 = Vector(p0), Vector(p1)
    pts = [v0.lerp(v1, i / 8.0) - Vector((0, 0, sag * 4.0 * (i / 8.0) * (1.0 - i / 8.0))) for i in range(9)]
    rings = []
    for idx, p in enumerate(pts):
        tang = (pts[min(8, idx + 1)] - pts[max(0, idx - 1)]).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.95 else Vector((1, 0, 0))
        uv_ = tang.cross(up).normalized()
        vv_ = tang.cross(uv_).normalized()
        rings.append([bm.verts.new(p + (uv_ * math.cos(a) + vv_ * math.sin(a)) * 0.014) for a in [(k / 5.0) * 6.283 for k in range(5)]])
    for idx in range(8):
        for k in range(5):
            kn = (k + 1) % 5
            bm.faces.new((rings[idx][k], rings[idx][kn], rings[idx + 1][kn], rings[idx + 1][k]))
    K.finish_mesh(name, bm, M["WIRE"], col)


def build_denchu_pole(name, px, py, oz, col, rot_z=0.0, has_tr=False):
    K.add_ao(M, f"{name}_AO", px, py, oz, 0.72, 0.72, col)
    K.make_cyl(f"{name}_Shaft", (px, py, oz + 3.85), 0.145, 7.70, M["CONC_POLE"], col, segs=10, r2=0.095, uv_scale=2.0)
    # Multi-band black/yellow Japanese pole warning sleeve (exact Photo 3 look!)
    K.make_cyl(f"{name}_WarnStrip", (px, py, oz + 1.42), 0.146, 0.78, M["POLE_STRIPE"], col, segs=12, r2=0.142)
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    for zi, z_arm in enumerate([6.65, 7.25]):
        K.make_arch_box(f"{name}_Arm_{zi}", (px, py, oz + z_arm), (0.10, 1.35, 0.09), M["IRON"], col, rot=(0, 0, rot_z), vcol_ao=False)
        for dy in (-0.54, -0.20, 0.20, 0.54):
            ix = px - dy * sa
            iy = py + dy * ca
            K.make_cyl(f"{name}_Ins_{zi}_{dy:.2f}", (ix, iy, oz + z_arm + 0.09), 0.04, 0.12, M["WHITE_TRIM"], col, segs=6)
    if has_tr:
        K.make_cyl(f"{name}_Trans", (px + 0.34 * ca, py + 0.34 * sa, oz + 5.75), 0.22, 0.72, M["CONC_POLE"], col, segs=10)


def build_street_life():
    c = col_props
    oz = 0.18

    # 1. Alpha-Cutout Japanese Zelkova Street Trees along the 4-lane avenue sidewalks!
    street_trees = [
        ("Zelkova_AvNW",    -24.2,  8.8, oz, 1.04, 3),
        ("Zelkova_AvMachiya",-11.8, 8.8, oz, 1.04, 7),
        ("Zelkova_AvKissa",   8.1,  9.2, oz, 0.96, 13),
        ("Zelkova_AvEast",   39.4,  8.8, oz, 1.10, 17),
        ("Zelkova_AvSW",    -28.0, -8.8, oz, 1.06, 21),
        ("Zelkova_AvSMid",   -8.2, -8.8, oz, 1.02, 27),
        ("Zelkova_AvSE1",    12.0, -8.8, oz, 1.00, 33),
        ("Zelkova_AvSE2",    36.8, -8.8, oz, 1.08, 39),
    ]
    for tn, tx, ty, tz, tsc, tsd in street_trees:
        K.build_alpha_zelkova_tree(M, tn, tx, ty, tz, col_trees, scale=tsc, seed=tsd)

    # 2. Grounded Contact AO under our 3 Approved PSX/3DS NPCs waiting at Sakae Bus Stop!
    for tag, nx, ny in [("Adult", -5.65, 8.25), ("Woman", -4.65, 8.05), ("Driver", -3.55, 8.05)]:
        K.add_ao(M, f"NPC_AO_{tag}", nx, ny, oz, 0.80, 0.80, c)

    # 3. AUTHENTIC NAGOYA MUNICIPAL BUS STOP #1 (Photo 8: 1 栄・広小路 Lightbox + Arched Green Fiberglass Shelter!)
    AUTH.build_nagoya_authentic_bus_stop(M, "BusStop_Sakae1", -2.55, 8.05, oz, 0.0, 1, c, with_shelter=True)
    # Parcel & umbrella sitting neatly on the shelter waiting bench!
    K.make_arch_box("Bench_Parcel", (-5.26, 9.01, oz + 0.55), (0.28, 0.22, 0.16), M["PARCEL"], c, rot=(0, 0, 0.14), bevel=0.008)
    K.make_arch_box("Bench_Twine",  (-5.26, 9.01, oz + 0.55), (0.29, 0.025, 0.17), M["WHITE_TRIM"], c, rot=(0, 0, 0.14), vcol_ao=False)
    K.make_tube("Bench_Umbrella", (-4.35, 8.95, oz + 0.50), (-3.92, 9.05, oz + 0.50), 0.022, M["UMBRELLA"], c, segs=8)

    # 4. Parked Mamachari Bicycles (outside Machiya, Mansion bike bay, and along the Flush Side Lane!)
    build_bike("Bike_Machiya",  -8.85,  10.35, oz,   math.radians(-14), c)
    build_bike("Bike_Mansion", -16.80,  11.65, oz,   math.radians(82),  c)
    build_bike("Bike_SideLane",  9.85,  22.20, 0.02, math.radians(86),  c)

    # 5. Cafe A-Frame Chalkboard outside Kissa + Alley AC Condenser Unit!
    mx, my, myaw = 0.65, 9.95, math.radians(-20)
    K.add_ao(M, "Menu_AO", mx, my, oz, 0.72, 0.65, c)
    for sgn, tag in [(-1.0, "F"), (1.0, "B")]:
        K.make_arch_box(f"Menu_Frm_{tag}", (mx - sgn * 0.12 * math.sin(myaw), my + sgn * 0.12 * math.cos(myaw), oz + 0.46),
                        (0.54, 0.04, 0.92), M["WOOD_DARK"], c, rot=(sgn * math.radians(14), 0, myaw), bevel=0.008)
        K.make_arch_box(f"Menu_Brd_{tag}", (mx - sgn * 0.14 * math.sin(myaw), my + sgn * 0.14 * math.cos(myaw), oz + 0.50),
                        (0.44, 0.02, 0.68), M["CHALK"], c, rot=(sgn * math.radians(14), 0, myaw), vcol_ao=False)
    ax, ay = -2.15, 12.25
    K.add_ao(M, "AC_Alley_AO", ax, ay, oz, 0.96, 0.56, c)
    K.make_arch_box("AC_Alley_Body", (ax, ay, oz + 0.35), (0.78, 0.32, 0.56), M["WHITE_TRIM"], c, bevel=0.014, vcol_bot=(0.68, 0.68, 0.68))
    K.make_cyl("AC_Alley_Fan", (ax - 0.14, ay - 0.165, oz + 0.35), 0.20, 0.03, M["IRON"], c, segs=12, rot=(math.pi * 0.5, 0, 0))
    K.make_cyl("AC_Alley_Pipe", (ax + 0.42, ay, oz + 1.35), 0.035, 2.30, M["WHITE_TRIM"], c, segs=6)

    # 6. Japanese Utility Poles (Denchu) + Overhead Catenary Cables!
    # A) Along North Boulevard WEST of Side Lane (cleanly stopping at X = +8.8 so cables NEVER clip the Overpass at X=+16.5!)
    ave_poles = [(-25.8, 7.82, True), (-12.2, 7.82, False), (-0.8, 7.82, False), (8.8, 7.82, True)]
    for pi, (px, py, tr) in enumerate(ave_poles):
        build_denchu_pole(f"Pole_AvW_{pi}", px, py, oz, c, rot_z=0.0, has_tr=tr)
    for pi in range(len(ave_poles) - 1):
        x0, y0, _ = ave_poles[pi]
        x1, y1, _ = ave_poles[pi + 1]
        for wi, (dy, zh, sag) in enumerate([(-0.50, 7.36, 0.34), (0.0, 7.36, 0.30), (0.50, 7.36, 0.36), (-0.34, 6.76, 0.28)]):
            build_catenary_wire(f"Wire_AvW_{pi}_{wi}", (x0, y0 + dy, oz + zh), (x1, y1 + dy, oz + zh), sag, c)

    # B) South Side Avenue Denchu Poles + Cross-Avenue Overhead Wires (Photo 9 Japanese wire web, West of Overpass!)
    south_poles = [(-25.8, -7.82, False), (-12.2, -7.82, True), (-0.8, -7.82, False), (8.8, -7.82, False)]
    for pi, (px, py, tr) in enumerate(south_poles):
        build_denchu_pole(f"Pole_AvS_{pi}", px, py, oz, c, rot_z=0.0, has_tr=tr)
    for pi in range(len(south_poles) - 1):
        x0, y0, _ = south_poles[pi]
        x1, y1, _ = south_poles[pi + 1]
        for wi, (dy, zh, sag) in enumerate([(-0.48, 7.36, 0.34), (0.0, 7.36, 0.30), (0.48, 7.36, 0.36), (0.30, 6.76, 0.28)]):
            build_catenary_wire(f"Wire_AvS_{pi}_{wi}", (x0, y0 + dy, oz + zh), (x1, y1 + dy, oz + zh), sag, c)
    # Cross-avenue transverse & diagonal overhead wire spans at Z=7.35m (completely clear of 3.05m bus & 5.25m Overpass!)
    for ci, (p0, p1) in enumerate([
        ((-25.8, 7.82, oz + 7.36), (-25.8, -7.82, oz + 7.36)),
        ((-12.2, 7.82, oz + 7.36), (-12.2, -7.82, oz + 7.36)),
        ((-12.2, 7.82, oz + 6.78), ( -0.8, -7.82, oz + 6.78)),
        ((  8.8, 7.82, oz + 7.36), (  8.8, -7.82, oz + 7.36)),
    ]):
        build_catenary_wire(f"Wire_CrossAv_{ci}", p0, p1, 0.38, c)

    # C) Turning NORTH down the Flush No-Sidewalk Residential Side Lane (quintessential Nagoya alley wiring!)
    lane_poles = [(9.05, 19.5, False), (9.05, 31.2, True), (9.05, 43.0, False)]
    for pi, (px, py, tr) in enumerate(lane_poles):
        build_denchu_pole(f"Pole_Lane_{pi}", px, py, 0.02, c, rot_z=math.pi * 0.5, has_tr=tr)
    # Connect corner avenue pole (8.8, 7.82) to first side-lane pole (9.05, 19.5) and down the lane!
    all_lane_pts = [(8.8, 7.82, oz)] + [(px, py, 0.02) for (px, py, _) in lane_poles]
    for pi in range(len(all_lane_pts) - 1):
        x0, y0, z0 = all_lane_pts[pi]
        x1, y1, z1 = all_lane_pts[pi + 1]
        for wi, (dx, zh, sag) in enumerate([(-0.35, 7.35, 0.32), (0.0, 7.35, 0.28), (0.35, 7.35, 0.34), (0.20, 6.75, 0.25)]):
            build_catenary_wire(f"Wire_Lane_{pi}_{wi}", (x0 + dx, y0, z0 + zh), (x1 + dx, y1, z1 + zh), sag, c)

    # 7. Tall Twin-Arm Boulevard Streetlamps along the Central Median (classic 4-lane Nagoya streetscape!)
    for li, lx in enumerate([-44.0, -26.0, -4.0, 4.5, 29.0, 46.0]):
        K.make_arch_box(f"MedLamp_{li}_Base", (lx, 0.0, 0.26), (0.38, 0.38, 0.24), M["GRANITE"], c, bevel=0.015)
        K.make_cyl(f"MedLamp_{li}_Post", (lx, 0.0, 3.65), 0.095, 6.60, M["IRON"], c, segs=10, r2=0.068)
        for sgn, tag in [(-1.0, "S"), (1.0, "N")]:
            K.make_tube(f"MedLamp_{li}_Arm_{tag}", (lx, 0.0, 6.80), (lx, sgn * 1.45, 7.15), 0.042, M["IRON"], c, segs=6)
            K.make_arch_box(f"MedLamp_{li}_Head_{tag}", (lx, sgn * 1.55, 7.16), (0.28, 0.62, 0.12), M["PIPE_ALU"], c, bevel=0.01)
            K.make_arch_box(f"MedLamp_{li}_Glow_{tag}", (lx, sgn * 1.55, 7.09), (0.22, 0.50, 0.04), M["LANTERN"], c, vcol_ao=False)

    # Sidewalk Pedestrian Globes + Side-Lane Wall-Mounted Night Lamp!
    for li, (lx, ly) in enumerate([(-10.2, 7.95), (5.0, 7.95), (-11.0, -7.95), (3.5, -7.95), (27.5, 7.95)]):
        K.add_ao(M, f"PedLamp_{li}_AO", lx, ly, oz, 0.78, 0.78, c)
        K.make_arch_box(f"PedLamp_{li}_Base", (lx, ly, oz + 0.14), (0.40, 0.40, 0.28), M["GRANITE"], c, bevel=0.016)
        K.make_cyl(f"PedLamp_{li}_Post", (lx, ly, oz + 1.85), 0.08, 3.20, M["IRON"], c, segs=10, r2=0.06)
        K.make_arch_box(f"PedLamp_{li}_Arm", (lx, ly, oz + 3.22), (0.82, 0.09, 0.08), M["IRON"], c)
        for dx in (-0.32, 0.32):
            K.make_cyl(f"PedLamp_{li}_Glb_{dx:.2f}", (lx + dx, ly, oz + 2.98), 0.13, 0.26, M["LANTERN"], c, segs=10)
            K.make_cyl(f"PedLamp_{li}_Cap_{dx:.2f}", (lx + dx, ly, oz + 3.14), 0.16, 0.05, M["IRON"], c, segs=10)

    # 8. Parked Sculpted Suzuki Lapin tucked neatly onto the Flush No-Sidewalk Side Lane!
    # (Live circulating traffic — Taxis, Lapins, Crowns & 2nd Bus — are instanced dynamically in Godot 4!)
    K.build_kei_car(M, "SideLane_Lapin_Parked", (13.65, 31.8, 0.02), math.radians(90), M["KEI_WHITE"], col_bus, glb_path=K.VEH_LAPIN_GLB)

    # 9. TOKYO BUS GUIDE (東京バス案内) ROADSIDE TRAFFIC FURNITURE & STREET VARIETY!
    build_tokyo_bus_guide_traffic_furniture(c, oz)


def build_tokyo_bus_guide_traffic_furniture(c, oz):
    """
    Signature Tokyo Bus Guide (Dreamcast/PS2) road-corridor realism:
      - Overhead Horizontal Japanese Traffic Signals (Shingoki) w/ 3-aspect hoods & pedestrian boxes
      - White tubular sidewalk guardrails (Gado-paipu) at corners & crossings
      - Crisp painted asphalt road arrows + Bus Stop Bay road box
      - Orange-hooded convex corner mirror (Kabu Mira) at the flush Side Lane mouth
      - Japanese red postbox (〒), glowing drink vending machines (Jidohanbaiki) & speed sign
    """
    # A. Horizontal Japanese Cantilever Traffic Signals (Shingoki!)
    def build_shingoki(sname, px, py, arm_dir_y, green_on=True):
        # arm_dir_y = -1 (extends South over North carriageway), +1 (extends North over South carriageway)
        K.add_ao(M, f"{sname}_AO", px, py, oz, 0.68, 0.68, c)
        K.make_cyl(f"{sname}_Base", (px, py, oz + 0.16), 0.22, 0.32, M["GRANITE"], c, segs=10)
        K.make_cyl(f"{sname}_Pole", (px, py, oz + 3.25), 0.105, 6.20, M["PIPE_ALU"], c, segs=10, r2=0.085)
        # Control box on pole
        K.make_arch_box(f"{sname}_Ctrl", (px, py - arm_dir_y * 0.20, oz + 1.55), (0.28, 0.22, 0.56), M["WHITE_TRIM"], c, bevel=0.01)
        # Overhead cantilever arm reaching over the 2-lane carriageway (length 4.4m at Z = 5.65m!)
        ay_mid = py + arm_dir_y * 2.15
        K.make_cyl(f"{sname}_Arm", (px, ay_mid, oz + 5.65), 0.068, 4.40, M["PIPE_ALU"], c, segs=8, rot=(math.pi * 0.5, 0, 0))
        K.make_tube(f"{sname}_Brace", (px, py, oz + 5.05), (px, py + arm_dir_y * 1.45, oz + 5.65), 0.036, M["PIPE_ALU"], c, segs=6)
        # Horizontal 3-aspect Japanese signal housing (1.36m wide across Y!)
        sy = py + arm_dir_y * 3.35
        K.make_arch_box(f"{sname}_Head", (px, sy, oz + 5.65), (0.28, 1.38, 0.42), M["PIPE_ALU"], c, bevel=0.018)
        # 3 Lenses (Green, Amber, Red) + circular sun visors facing BOTH approaching directions (+X & -X)!
        lens_cfg = [
            (-0.42, M["SIG_GREEN"] if green_on else M["SIG_OFF"]),
            ( 0.00, M["SIG_OFF"]),
            ( 0.42, M["SIG_OFF"] if green_on else M["SIG_RED"]),
        ]
        for lx_sgn, ftag in [(-1.0, "W"), (1.0, "E")]:
            for dy_l, lmat in lens_cfg:
                K.make_cyl(f"{sname}_L_{ftag}_{dy_l:.2f}", (px + lx_sgn * 0.145, sy + dy_l, oz + 5.65), 0.125, 0.03, lmat, c, segs=12, rot=(0, math.pi * 0.5, 0))
                K.make_arch_box(f"{sname}_Vis_{ftag}_{dy_l:.2f}", (px + lx_sgn * 0.24, sy + dy_l, oz + 5.79), (0.20, 0.26, 0.03), M["IRON"], c, vcol_ao=False)
        # Pedestrian crossing signal box (Hokosha-yo Shingo) mounted lower at Z = 3.15m!
        K.make_arch_box(f"{sname}_PedBox", (px, py + arm_dir_y * 0.34, oz + 3.15), (0.26, 0.22, 0.62), M["PIPE_ALU"], c, bevel=0.012)
        K.make_arch_box(f"{sname}_PedR",   (px, py + arm_dir_y * 0.46, oz + 3.28), (0.16, 0.02, 0.18), M["SIG_RED"] if green_on else M["SIG_OFF"], c, vcol_ao=False)
        K.make_arch_box(f"{sname}_PedG",   (px, py + arm_dir_y * 0.46, oz + 3.02), (0.16, 0.02, 0.18), M["SIG_OFF"] if green_on else M["SIG_GREEN"], c, vcol_ao=False)
        # Small blue Japanese intersection name plaque beside the main signal head!
        K.make_arch_box(f"{sname}_Plaq",   (px, py + arm_dir_y * 1.45, oz + 5.65), (0.06, 1.05, 0.34), M["SIGN_BLUE"], c, vcol_ao=False)
        K.make_arch_box(f"{sname}_PlaqT",  (px, py + arm_dir_y * 1.45, oz + 5.65), (0.075, 0.72, 0.09), M["PAINT_WHITE"], c, vcol_ao=False)

    # West Crosswalk traffic lights (Green for main 4-lane avenue so Bus NS-355 flows cleanly!)
    build_shingoki("Shingoki_WestN", -11.0,  7.75, -1.0, green_on=True)
    build_shingoki("Shingoki_WestS", -16.0, -7.75,  1.0, green_on=True)
    # East Side-Lane Junction traffic light (before the Overpass!)
    build_shingoki("Shingoki_EastN",  14.8,  7.75, -1.0, green_on=True)
    build_shingoki("Shingoki_EastS",   9.2, -7.75,  1.0, green_on=True)

    # B. Iconic White Japanese Tubular Pedestrian Guardrails (Gado-paipu) along Sidewalk Edges!
    def build_guardrail(gname, x0, x1, gy):
        length = abs(x1 - x0)
        cx = (x0 + x1) * 0.5
        n_posts = max(2, int(length / 1.9) + 1)
        K.make_cyl(f"{gname}_Top", (cx, gy, oz + 0.78), 0.032, length, M["WHITE_TRIM"], c, segs=8, rot=(0, math.pi * 0.5, 0))
        K.make_cyl(f"{gname}_Mid", (cx, gy, oz + 0.44), 0.024, length, M["WHITE_TRIM"], c, segs=8, rot=(0, math.pi * 0.5, 0))
        for pi in range(n_posts):
            px = x0 + (x1 - x0) * (pi / float(max(1, n_posts - 1)))
            K.make_cyl(f"{gname}_P_{pi}", (px, gy, oz + 0.40), 0.034, 0.80, M["WHITE_TRIM"], c, segs=8)

    build_guardrail("Guard_NW_Machiya", -11.2, -6.5,  7.52)
    build_guardrail("Guard_NE_Kissa",     2.2,  8.3,  7.52)
    AUTH.build_dark_sidewalk_fence(M, "DarkFence_NE_Off", (28.5, 7.52), (38.0, 7.52), oz, c)
    AUTH.build_dark_sidewalk_fence(M, "DarkFence_SW_Prk", (-11.4, -7.52), (-5.5, -7.52), oz, c)
    AUTH.build_dark_sidewalk_fence(M, "DarkFence_SE_Mid", (  1.8, -7.52), ( 8.6, -7.52), oz, c)

    # Sakae Curb-Side Bicycle Parking Rack (駐輪場), Street Trash Clusters + Red Crates, & Fluttering Nobori Flags!
    AUTH.build_sidewalk_bike_rack(M, "Sakae_BikeRack_N", (24.0, 8.22, oz), 0.0, c)
    AUTH.build_street_trash_cluster(M, "Sakae_Trash_NW", (-16.2,  8.25, oz), 0.0,     c)
    AUTH.build_street_trash_cluster(M, "Sakae_Trash_SE", (  1.6, -8.35, oz), math.pi, c)
    AUTH.build_nobori_flag(M, "Sakae_Nobori_1", (-6.2, -8.55, oz), math.radians(170), "NOBORI_YEL", c)
    AUTH.build_nobori_flag(M, "Sakae_Nobori_2", (-4.9, -8.55, oz), math.radians(162), "NOBORI_RED", c)
    AUTH.build_nobori_flag(M, "Sakae_Nobori_3", (14.4, -8.55, oz), math.radians(175), "NOBORI_YEL", c)

    # C. Crisp Single-Polygon Painted Asphalt Lane Arrows (↑) & Bus Stop Bay Box!
    def paint_arrow(aname, ax, ay, dir_x):
        # Clean 7-vertex flat Japanese road arrow pointing strictly along dir_x (-1 West, +1 East)
        bm = bmesh.new()
        s = dir_x
        pts = [
            (-1.25 * s, -0.13), ( 0.45 * s, -0.13), ( 0.45 * s, -0.44),
            ( 1.45 * s,  0.00),
            ( 0.45 * s,  0.44), ( 0.45 * s,  0.13), (-1.25 * s,  0.13),
        ]
        vs = [bm.verts.new((ax + px, ay + py, 0.030)) for (px, py) in pts]
        bm.faces.new(vs if s > 0 else list(reversed(vs)))
        K.finish_mesh(aname, bm, M["PAINT_WHITE"], c)

    for ai, ax in enumerate([-26.0, -6.4, 11.5, 25.0]):
        paint_arrow(f"Arr_NOut_{ai}", ax,  5.35, -1.0)
        paint_arrow(f"Arr_NIn_{ai}",  ax,  2.25, -1.0)
        paint_arrow(f"Arr_SIn_{ai}",  ax, -2.25,  1.0)
        paint_arrow(f"Arr_SOut_{ai}", ax, -5.35,  1.0)

    # Marked Sakae Bus Stop Road Bay Box (X = -4.2 .. +6.8, outer North lane!)
    K.make_arch_box("BusBay_LineS", (1.3, 3.68, 0.029), (11.2, 0.14, 0.008), M["PAINT_WHITE"], c, vcol_ao=False)
    K.make_arch_box("BusBay_LineW", (-4.3, 5.28, 0.029), (0.14, 3.2, 0.008), M["PAINT_WHITE"], c, vcol_ao=False)
    K.make_arch_box("BusBay_LineE", ( 6.9, 5.28, 0.029), (0.14, 3.2, 0.008), M["PAINT_WHITE"], c, vcol_ao=False)

    # D. Orange-Hooded Convex Corner Mirror (Kabu Mira) at the Mouth of the Flush Side Lane!
    mx, my = 9.05, 11.4
    K.add_ao(M, "KabuMira_AO", mx, my, oz, 0.55, 0.55, c)
    K.make_cyl("KabuMira_Pole", (mx, my, oz + 1.55), 0.042, 3.10, M["TENJI"], c, segs=8)
    K.make_cyl("KabuMira_Rim",  (mx + 0.14, my - 0.14, oz + 2.75), 0.36, 0.10, M["MIRROR_ORG"], c, segs=16, rot=(math.pi * 0.5, 0, math.radians(-42)))
    K.make_cyl("KabuMira_Gls",  (mx + 0.18, my - 0.18, oz + 2.75), 0.31, 0.04, M["MIRROR_GLS"], c, segs=16, rot=(math.pi * 0.5, 0, math.radians(-42)))

    # E. Iconic Japanese Red Postbox (〒) outside Machiya + Glowing Vending Machines (Jidohanbaiki)!
    px_p, py_p = -8.05, 8.32
    K.add_ao(M, "Postbox_AO", px_p, py_p, oz, 0.72, 0.72, c)
    K.make_cyl("Postbox_Leg",  (px_p, py_p, oz + 0.32), 0.075, 0.64, M["IRON"], c, segs=8)
    K.make_arch_box("Postbox_Body", (px_p, py_p, oz + 0.96), (0.44, 0.42, 0.74), M["POST_RED"], c, bevel=0.025)
    K.make_arch_box("Postbox_Cap",  (px_p, py_p, oz + 1.36), (0.48, 0.46, 0.08), M["POST_RED"], c, bevel=0.02)
    K.make_arch_box("Postbox_Slot", (px_p, py_p - 0.215, oz + 1.18), (0.28, 0.03, 0.05), M["IRON"], c, vcol_ao=False)
    K.make_arch_box("Postbox_Mark", (px_p, py_p - 0.215, oz + 0.94), (0.18, 0.02, 0.14), M["PAINT_WHITE"], c, vcol_ao=False)

    # Crisp White-Blue Nagoya Intersection Name Plaques (Photo 1: 桜通東 / 太閤通) mounted beside Shingoki!
    AUTH.build_intersection_plaque(M, "SakaePlq_WN", (-11.0,  6.30, oz + 5.65), math.pi * 0.5, "PLQ_SAKAE", c)
    AUTH.build_intersection_plaque(M, "SakaePlq_WS", (-16.0, -6.30, oz + 5.65), math.pi * 0.5, "PLQ_SAKAE", c)
    AUTH.build_intersection_plaque(M, "SakaePlq_EN", ( 14.8,  6.30, oz + 5.65), math.pi * 0.5, "PLQ_TAIKO", c)
    AUTH.build_intersection_plaque(M, "SakaePlq_ES", (  9.2, -6.30, oz + 5.65), math.pi * 0.5, "PLQ_TAIKO", c)

    # 2 Detailed Textured Japanese Drink Vending Machines (beside Mansion #1 & Konbini!)
    AUTH.build_vending_machine_detailed(M, "Vend_0", (-14.2, 11.45, oz), 0.0, M["WHITE_TRIM"], c)
    AUTH.build_vending_machine_detailed(M, "Vend_1", (-27.0, 19.60, oz), 0.0, M["SIGN_BLUE"],  c)

    # F. Authentic Textured Japanese Road Signs (40 + No-Parking, Blue Up-Arrow, One-Way, No-Entry — Photos 1, 3, 6, 9!)
    AUTH.build_jp_road_sign(M, "RoadSign_Av40",   6.2,  7.88, oz,  math.pi * 0.5, "SG_SPEED40", c, second_key="SG_NOPARK")
    AUTH.build_jp_road_sign(M, "RoadSign_AvUp", -11.0,  7.60, oz,  math.pi * 0.5, "SG_ARROWUP", c, height=3.85, pole=False)
    AUTH.build_jp_road_sign(M, "RoadSign_NoPkW",-21.5,  7.88, oz,  math.pi * 0.5, "SG_NOPARK",  c)
    AUTH.build_jp_road_sign(M, "RoadSign_OneWay", 8.85, 10.65, oz, 0.0,           "SG_ONEWAY",  c, height=2.65, rect=True)
    AUTH.build_jp_road_sign(M, "RoadSign_NoEnt", 15.10, 10.20, oz, 0.0,           "SG_NOENTRY", c, height=2.75)


# ---------------------------------------------------------------------------
# 4. ASSEMBLE DISTRICT -> IMPORT NAGOYA CITY BUS -> EXPORT GLB & .BLEND!
# ---------------------------------------------------------------------------

build_road_network()
build_all_buildings()
build_street_life()
# Closed 355m Tokyo Bus Guide Urban Loop (West Temple/Koban Ave + South Osu Boulevard w/ Fumikiri + East Office Ave!)
LOOP.build_nagoya_loop_extension(M, col_roads, col_south, col_bg, col_props, col_trees, col_bus)

# Integrate Nagoya City Bus (NS-355) w/ 4 spinning child wheel meshes in North outer bus lane (Y = +5.25)!
before_bus = set(scene.objects)
bpy.ops.import_scene.gltf(filepath=BUS_GLB)
bus_main = None
for o in list(scene.objects):
    if o not in before_bus:
        K.link_c(o, col_bus)
        if o.parent is None and o.name.startswith("NagoyaBus"):
            o.location = (1.2, 5.25, 0.02)
            bus_main = o
if bus_main is not None:
    bao = K.add_ao(M, "NagoyaBus_AO", 0.0, 0.0, 0.0, 9.6, 2.55, col_bus)
    bao.parent = bus_main

# Export clean Godot-ready GLB & editable .blend (WITHOUT NPCs so Godot instances our 3 NPC GLBs cleanly!)
bpy.ops.object.select_all(action="SELECT")
glb_out   = os.path.join(OUT_DIR, "scene_nagoya_district.glb")
blend_out = os.path.join(OUT_DIR, "scene_nagoya_district.blend")
bpy.ops.export_scene.gltf(filepath=glb_out, export_format="GLB", export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=blend_out)

total_tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in scene.objects if o.type == "MESH")
print(f"Exported Nagoya Dense District: {glb_out} ({os.path.getsize(glb_out)/1024:.1f} KB, {total_tris} tris)")


# ---------------------------------------------------------------------------
# 5. IMPORT OUR 3 APPROVED PSX/3DS NPCS + CYCLES AgX 5-SHOT VISUAL QA!
# ---------------------------------------------------------------------------

# --- IMPORT LIVING NPCS & CIRCULATING SCULPTED VEHICLES FOR CYCLES QA RENDERS! ---
STUDENT_GLB = os.path.join(REPO, "assets", "npc_jp_student_psx3ds", "npc_jp_student_psx3ds.glb")
SHOPPER_GLB = os.path.join(REPO, "assets", "npc_jp_shopper_psx3ds", "npc_jp_shopper_psx3ds.glb")
ELDER_GLB   = os.path.join(REPO, "assets", "npc_jp_elder_psx3ds",   "npc_jp_elder_psx3ds.glb")

for path, loc, rz in [
    # 3 Waiting Bus-Stop NPCs
    (ADULT_GLB,   (-5.65,  8.25, 0.18), math.radians(-24)),
    (WOMAN_GLB,   (-4.65,  8.05, 0.18), math.radians(-18)),
    (DRIVER_GLB,  (-3.55,  8.05, 0.18), math.radians(-26)),
    # 3 New Walking Everyday Citizens bringing the avenue, side lane & Fumikiri to life!
    (STUDENT_GLB, ( 4.2,   9.10, 0.18), math.radians(-92)),
    (SHOPPER_GLB, (10.4,  21.50, 0.02), math.radians(175)),
    (ELDER_GLB,   ( 7.6, -50.60, 0.18), math.radians(88)),
    # Live Circulating Sculpted Japanese Traffic (Crown Taxi, Suzuki Lapin, Crown Sedan & 2nd Bus!)
    (K.VEH_TAXI_GLB,  (-10.0,  -3.85, 0.02), math.pi),        # Oncoming Crown Taxi on Sakae Southbound!
    (K.VEH_LAPIN_GLB, ( 22.5,   2.25, 0.02), 0.0),            # Suzuki Lapin passing under Overpass!
    (K.VEH_CROWN_GLB, (  8.5, -53.80, 0.02), 0.0),            # Civilian Crown approaching Fumikiri!
    (K.VEH_TAXI_GLB,  (-55.8, -28.00, 0.02), -math.pi * 0.5), # Crown Taxi on West Temple Ave!
    (BUS_GLB,         ( 14.0, -58.00, 0.02), math.pi),        # 2nd Nagoya Bus crossing Fumikiri on South Loop!
]:
    if os.path.exists(path):
        before = set(scene.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        for o in scene.objects:
            if o not in before and o.parent is None:
                o.location = loc
                o.rotation_mode = "XYZ"
                o.rotation_euler = (0, 0, rz)
scene.frame_set(6)

# REAL PHOTOGRAPHED 2K CC0 JAPANESE-STYLE SKY (Sunflowers PureSky for Day, Kloppenheim 07 for Night!)
# Uses Light Path -> Is Camera Ray so the visible sky is airy, bright & photographic while scene bounce stays crisp,
# plus a seamless pale atmospheric horizon mist blending the lower hemisphere (zero dull grey void in 3/4 views!).
world = bpy.data.worlds.new("NagoyaNaturalSky")
scene.world = world
world.use_nodes = True
wt = world.node_tree
wt.nodes.clear()
cs_names = [i.identifier for i in bpy.data.images.new("_tmp", 1, 1).colorspace_settings.bl_rna.properties["name"].enum_items]
lin_cs = "Linear Rec.709" if "Linear Rec.709" in cs_names else "Linear"

w_out  = wt.nodes.new("ShaderNodeOutputWorld")
w_mixs = wt.nodes.new("ShaderNodeMixShader")
w_bg_l = wt.nodes.new("ShaderNodeBackground")  # Lighting rays (natural diffuse sky bounce)
w_bg_c = wt.nodes.new("ShaderNodeBackground")  # Direct camera rays (bright photographic sky!)
w_lp   = wt.nodes.new("ShaderNodeLightPath")
w_env  = wt.nodes.new("ShaderNodeTexEnvironment")
w_env.image = K.load_img(HDRI_DAY, lin_cs)
w_map  = wt.nodes.new("ShaderNodeMapping")
# Rotate so clear airy Japanese sky-blue + sculpted sunlit cumulus sit directly down the +X East avenue & +Y side lane!
w_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(25))
w_tc   = wt.nodes.new("ShaderNodeTexCoord")

# Seamless luminous atmospheric mist over lower hemisphere (Z < +0.02) so elevated 3/4 views look soft & natural!
w_sep  = wt.nodes.new("ShaderNodeSeparateXYZ")
w_mr   = wt.nodes.new("ShaderNodeMapRange")
w_mr.clamp = True
w_mr.inputs["From Min"].default_value = -0.06
w_mr.inputs["From Max"].default_value =  0.04
w_mixc = wt.nodes.new("ShaderNodeMix")
w_mixc.data_type = "RGBA"
w_mixc.inputs[6].default_value = (0.58, 0.68, 0.78, 1.0)  # Luminous airy Japanese daytime horizon mist

wt.links.new(w_tc.outputs["Generated"], w_map.inputs["Vector"])
wt.links.new(w_map.outputs["Vector"], w_env.inputs["Vector"])
wt.links.new(w_tc.outputs["Generated"], w_sep.inputs["Vector"])
wt.links.new(w_sep.outputs["Z"], w_mr.inputs["Value"])
wt.links.new(w_mr.outputs["Result"], w_mixc.inputs["Factor"])
wt.links.new(w_env.outputs["Color"], w_mixc.inputs[7])

wt.links.new(w_mixc.outputs[2], w_bg_l.inputs["Color"])
wt.links.new(w_mixc.outputs[2], w_bg_c.inputs["Color"])
w_bg_l.inputs["Strength"].default_value = 1.05
w_bg_c.inputs["Strength"].default_value = 1.48

wt.links.new(w_lp.outputs["Is Camera Ray"], w_mixs.inputs["Fac"])
wt.links.new(w_bg_l.outputs["Background"], w_mixs.inputs[1])
wt.links.new(w_bg_c.outputs["Background"], w_mixs.inputs[2])
wt.links.new(w_mixs.outputs["Shader"], w_out.inputs["Surface"])

# Crisp, realistic Tokyo Bus Guide daytime sun (clear shadows without crushing dark alleys!)
sd = bpy.data.lights.new("Sun_Nagoya", type="SUN")
sd.energy = 3.4
sd.color = (1.0, 0.96, 0.90)
sd.angle = math.radians(1.6)
so = bpy.data.objects.new("Sun_Nagoya", sd)
scene.collection.objects.link(so)
so.rotation_euler = (math.radians(48), math.radians(10), math.radians(-30))

# Warm shop/konbini/lamp spill lights (subtle by day, atmospheric by night!)
spills = []
for idx, (lx, ly, lz, col, en) in enumerate([
    (-6.0,   10.2, 2.0, (1.0, 0.74, 0.36), 34.0),  # Machiya
    ( 2.4,   10.4, 2.0, (1.0, 0.76, 0.42), 34.0),  # Kissa
    (-34.5,  19.2, 2.6, (0.90, 0.96, 1.0), 55.0),  # Konbini glow
    ( 16.5,   4.2, 4.6, (0.92, 0.95, 1.0), 30.0),  # Under overpass
    ( -4.0,   0.0, 6.8, (1.0, 0.82, 0.52), 45.0),  # Median lamp W
    (  4.5,   0.0, 6.8, (1.0, 0.82, 0.52), 45.0),  # Median lamp E
    ( 29.0,   0.0, 6.8, (1.0, 0.82, 0.52), 45.0),  # Median lamp FarE
    ( 12.0,  26.0, 4.2, (1.0, 0.80, 0.46), 32.0),  # Side lane night glow
]):
    ld = bpy.data.lights.new(f"Spill_{idx}", type="POINT")
    ld.color = col
    ld.energy = en
    ld.shadow_soft_size = 0.55
    lo = bpy.data.objects.new(f"Spill_{idx}", ld)
    lo.location = (lx, ly, lz)
    scene.collection.objects.link(lo)
    spills.append(ld)

cd = bpy.data.cameras.new("Cam_Nagoya")
co = bpy.data.objects.new("Cam_Nagoya", cd)
scene.collection.objects.link(co)
scene.camera = co

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 40
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
scene.view_settings.exposure = 0.02


_qa_filter = [k.strip() for k in os.environ.get("QA_ONLY", "").split(",") if k.strip()]


def shoot(pos, target, lens, fname):
    if _qa_filter and not any(k in fname for k in _qa_filter):
        return
    co.location = Vector(pos)
    co.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    scene.render.filepath = os.path.join(RENDER_DIR, fname)
    bpy.ops.render.render(write_still=True)


# 1. Signature Street-Level 4-Lane Avenue + Shingoki Signals + Guardrails + 3 NPCs + Bus + Overpass + Natural Sky!
shoot((-13.8, 5.1, 1.78), (16.5, 4.8, 3.6), 29.0, "render_nagoya_street_overpass.png")

# 2. TOKYO BUS GUIDE (東京バス案内) Bus-Driver Eye-Level View gliding down the 4-lane avenue toward the Overpass!
shoot((-20.5, 5.25, 2.28), (18.0, 4.6, 3.2), 28.0, "render_nagoya_driver_cab.png")

# 3. Wide 3/4 Elevated District Overview (Airy natural sky mist, zero dark grey horizon void!)
shoot((-34.0, -34.0, 22.0), (4.0, 6.0, 3.0), 28.0, "render_nagoya_34_district.png")

# 4. Narrow Flush Residential Side Lane WITH NO RAISED SIDEWALK (路側帯) + Walled Ikkodate Houses + Kabu Mira + Natural Sky!
shoot((12.0, 12.2, 1.72), (11.6, 36.0, 2.5), 28.0, "render_nagoya_side_lane_walls.png")

# 5. West District + NW Loop Intersection: Konbini Parking + Mansion + Park + Temple + Koban!
shoot((-4.5, -1.0, 16.5), (-35.5, -2.5, 2.2), 23.0, "render_nagoya_konbini_temple.png")

# 6. NEW LOOP QA 1: South Osu Boulevard + Railway Fumikiri Crossing (踏切) + Bus Stop #3 (Driver-level view!)
shoot((-2.0, -58.0, 2.25), (32.0, -56.2, 2.6), 28.0, "render_nagoya_south_fumikiri.png")

# 7. NEW LOOP QA 2: Full Elevated Aerial Overview of the Complete 355m Closed Nagoya Bus Loop!
shoot((-78.0, -96.0, 68.0), (2.0, -24.0, 2.0), 26.0, "render_nagoya_loop_aerial.png")

# 7b. NEW AUTHENTIC NAGOYA QA 1: East Sakae Terracotta/Silver Offices + Active Construction Site (工事中) + Showa Corner Shop!
shoot((21.5, 4.5, 2.35), (41.0, -7.0, 5.2), 26.0, "render_nagoya_construction_offices.png")

# 7c. NEW AUTHENTIC NAGOYA QA 2: South Omiyacho 24h Coin Parking (コインパーキング) + Authentic Bus Stop #3 (3 大宮町) + Orange Divider!
shoot((-14.5, -56.5, 2.05), (6.5, -62.5, 2.4), 26.0, "render_nagoya_coinpark_busstop.png")

# 7d. STREET-LEVEL DOOR & STOREFRONT CLOSEUP VERIFICATION + SAKAE THEMED LANDMARKS!
shoot((-19.2, 6.2, 1.85), (-19.2, 13.5, 2.10), 34.0, "render_qa_doors_mansion.png")
shoot((-34.5, 11.2, 2.05), (-34.5, 21.0, 1.85), 32.0, "render_qa_doors_konbini.png")
shoot((-57.0, 4.8, 2.10), (-57.0, 13.5, 2.40), 28.0, "render_qa_doors_office_clinic.png")
shoot((-7.5, 2.5, 2.35), (2.5, -14.5, 4.40), 26.0, "render_nagoya_sakae_themed.png")
shoot((21.5, 3.8, 2.45), (30.5, -14.5, 4.80), 26.0, "render_nagoya_zakkyo_bikerack.png")

# 8. Authentic Nagoya Urban Night using REAL Photographed Night Sky (Kloppenheim 07 PureSky!)
w_env.image = K.load_img(HDRI_NIGHT, lin_cs)
w_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(40))
w_mixc.inputs[6].default_value = (0.03, 0.05, 0.09, 1.0)
w_bg_l.inputs["Strength"].default_value = 0.22
w_bg_c.inputs["Strength"].default_value = 0.42
sd.energy = 0.16
sd.color = (0.50, 0.64, 0.94)
for ld in spills:
    ld.energy *= 4.8
scene.view_settings.exposure = 0.12
shoot((-13.8, 5.1, 1.78), (16.5, 4.8, 3.6), 29.0, "render_nagoya_night_avenue.png")

print("NAGOYA TOKYO BUS GUIDE DISTRICT BUILT & ALL 6 QA RENDERS COMPLETE!")
