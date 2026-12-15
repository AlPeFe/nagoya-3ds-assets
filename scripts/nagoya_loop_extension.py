#!/usr/bin/env python3
"""
Nagoya Closed Urban Loop Extension (Tokyo Bus Guide / 東京バス案内 355m Circuit!)
================================================================================
Extends our Sakae 4-Lane Boulevard into a complete, drivable closed urban loop:
  - North Leg : Existing Sakae 4-Lane Boulevard (Y = 0, Bus Westbound at Y = +5.25)
  - West Leg  : Temple & Koban 2-Lane Avenue (X = -58, Y = -7.2 .. -51.5, Bus Southbound at X = -60.0)
  - South Leg : Osu Shophouse & Fumikiri 2-Lane Boulevard (Y = -56, X = -53.5 .. +53.5, Bus Eastbound at Y = -58.0)
  - East Leg  : Sakae East Office Connector (X = +58, Y = -51.5 .. -7.2, Bus Northbound at X = +60.0)
  - 4 Signalized Intersections (NW, SW, SE, NE) w/ crosswalks, stop lines & Shingoki traffic lights
  - Iconic Japanese Railway Level Crossing (Fumikiri, 踏切) crossing South Leg at X = +18.0, Y = -56.0
  - 3 additional Nagoya Bus Stops (#2 Temple West, #3 Osu Park South, #4 Sakae East Office)
  - Solid inner city block + outer West/South/East urban neighborhoods (zero void gaps along the entire loop!)
"""

import math
import bmesh
import bpy
from mathutils import Vector

import nagoya_arch_kit as K
import nagoya_authentic_pack as AUTH


def _build_road_strip_x(M, name, x0, x1, y0, y1, mat, col, tile_len=7.4):
    """2-lane carriageway running along X with subtle +2.2cm center crown."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    nx, ny = 24, 6
    w = y1 - y0
    grid = []
    for ix in range(nx + 1):
        x = x0 + (x1 - x0) * (ix / float(nx))
        row = []
        for iy in range(ny + 1):
            ty = iy / float(ny)
            y = y0 + w * ty
            row.append(bm.verts.new((x, y, 0.022 * math.sin(ty * math.pi))))
        grid.append(row)
    for ix in range(nx):
        for iy in range(ny):
            f = bm.faces.new((grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]))
            f.smooth = True
            for lp in f.loops:
                lp[uv_l].uv = ((lp.vert.co.y - y0) / w, lp.vert.co.x / tile_len)
    return K.finish_mesh(name, bm, mat, col, smooth=True)


def _build_road_strip_y(M, name, x0, x1, y0, y1, mat, col, tile_len=7.4):
    """2-lane carriageway running along Y with subtle +2.2cm center crown."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    nx, ny = 6, 18
    w = x1 - x0
    grid = []
    for ix in range(nx + 1):
        tx = ix / float(nx)
        x = x0 + w * tx
        row = []
        for iy in range(ny + 1):
            y = y0 + (y1 - y0) * (iy / float(ny))
            row.append(bm.verts.new((x, y, 0.022 * math.sin(tx * math.pi))))
        grid.append(row)
    for ix in range(nx):
        for iy in range(ny):
            f = bm.faces.new((grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]))
            f.smooth = True
            for lp in f.loops:
                lp[uv_l].uv = ((lp.vert.co.x - x0) / w, lp.vert.co.y / tile_len)
    return K.finish_mesh(name, bm, mat, col, smooth=True)


def _paint_arrow_dir(M, name, ax, ay, yaw, col):
    """Clean 7-vertex flat white asphalt road arrow oriented along yaw (0 = +X, pi = -X, -pi/2 = -Y, +pi/2 = +Y)."""
    bm = bmesh.new()
    ca, sa = math.cos(yaw), math.sin(yaw)
    pts = [
        (-1.25, -0.13), (0.45, -0.13), (0.45, -0.44),
        (1.45, 0.00),
        (0.45, 0.44), (0.45, 0.13), (-1.25, 0.13),
    ]
    vs = [bm.verts.new((ax + px * ca - py * sa, ay + px * sa + py * ca, 0.030)) for (px, py) in pts]
    bm.faces.new(vs)
    K.finish_mesh(name, bm, M["PAINT_WHITE"], col)


def _build_bus_stop_marker(M, name, bx, by, oz, rot_z, col):
    """Compact Nagoya City Bus stop pole (mapped SIGN_BUS disc) + bench + yellow tenji strip."""
    root = K.make_parent_empty(name, (bx, by, oz), rot_z, col)
    objs = [
        K.add_ao(M, f"{name}_AO", 0, 0, 0, 0.85, 0.85, col),
        K.make_cyl(f"{name}_Base", (0, 0, 0.12), 0.22, 0.24, M["GRANITE"], col, segs=10),
        K.make_cyl(f"{name}_Pole", (0, 0, 1.18), 0.04, 2.15, M["IRON"], col, segs=8),
        K.make_cyl(f"{name}_Disc", (0, 0, 2.18), 0.33, 0.07, M["WHITE_TRIM"], col, segs=16, rot=(math.pi * 0.5, 0, 0)),
        K.make_arch_box(f"{name}_Tenji", (-1.4, -0.35, 0.007), (3.8, 0.32, 0.014), M["TENJI"], col, vcol_ao=False),
        K.make_arch_box(f"{name}_BenchS", (-1.8, 0.85, 0.44), (1.75, 0.42, 0.07), M["WOOD_DARK"], col, bevel=0.01),
        K.make_arch_box(f"{name}_BenchL1", (-2.45, 0.85, 0.22), (0.08, 0.38, 0.44), M["IRON"], col),
        K.make_arch_box(f"{name}_BenchL2", (-1.15, 0.85, 0.22), (0.08, 0.38, 0.44), M["IRON"], col),
    ]
    for side_y in (-1.0, 1.0):
        dbm = bmesh.new()
        uv_l = dbm.loops.layers.uv.verify()
        vc = dbm.verts.new((0.0, 0.0, 0.0))
        ring_v = [dbm.verts.new((math.cos(a) * 0.32, 0.0, math.sin(a) * 0.32)) for a in [(k / 16.0) * 6.283 for k in range(16)]]
        for k in range(16):
            kn = (k + 1) % 16
            df = dbm.faces.new((vc, ring_v[k], ring_v[kn]) if side_y < 0 else (vc, ring_v[kn], ring_v[k]))
            for lp in df.loops:
                lp[uv_l].uv = (0.5 + lp.vert.co.x / 0.64, 0.5 + lp.vert.co.z / 0.64)
        objs.append(K.finish_mesh(f"{name}_Face_{side_y:.0f}", dbm, M["SIGN_BUS"], col, loc=(0, side_y * 0.038, 2.18)))
    K.parent_all(objs, root)
    return root


def _build_corner_shingoki(M, name, px, py, oz, rot_z, col, green_on=True):
    """Compact rotatable horizontal Japanese traffic light (local arm reaches along -Y)."""
    root = K.make_parent_empty(name, (px, py, oz), rot_z, col)
    objs = [
        K.add_ao(M, f"{name}_AO", 0, 0, 0, 0.65, 0.65, col),
        K.make_cyl(f"{name}_Base", (0, 0, 0.16), 0.20, 0.32, M["GRANITE"], col, segs=10),
        K.make_cyl(f"{name}_Pole", (0, 0, 3.20), 0.10, 6.10, M["PIPE_ALU"], col, segs=10, r2=0.08),
        K.make_cyl(f"{name}_Arm",  (0, -1.95, 5.55), 0.065, 4.0, M["PIPE_ALU"], col, segs=8, rot=(math.pi * 0.5, 0, 0)),
        K.make_tube(f"{name}_Brc", (0, 0, 4.95), (0, -1.35, 5.55), 0.034, M["PIPE_ALU"], col, segs=6),
        K.make_arch_box(f"{name}_Hd", (0, -3.05, 5.55), (0.26, 1.32, 0.40), M["PIPE_ALU"], col, bevel=0.016),
        K.make_arch_box(f"{name}_Pl", (0, -1.35, 5.55), (0.06, 0.96, 0.32), M["SIGN_BLUE"], col, vcol_ao=False),
    ]
    lens_cfg = [
        (-0.40, M["SIG_GREEN"] if green_on else M["SIG_OFF"]),
        ( 0.00, M["SIG_OFF"]),
        ( 0.40, M["SIG_OFF"] if green_on else M["SIG_RED"]),
    ]
    for sx_sgn, tag in [(-1.0, "W"), (1.0, "E")]:
        for dy_l, lmat in lens_cfg:
            objs.append(K.make_cyl(f"{name}_L_{tag}_{dy_l:.2f}", (sx_sgn * 0.135, -3.05 + dy_l, 5.55), 0.12, 0.03, lmat, col, segs=10, rot=(0, math.pi * 0.5, 0)))
            objs.append(K.make_arch_box(f"{name}_V_{tag}_{dy_l:.2f}", (sx_sgn * 0.22, -3.05 + dy_l, 5.68), (0.18, 0.24, 0.03), M["IRON"], col, vcol_ao=False))
    K.parent_all(objs, root)
    return root


def _build_fumikiri_crossing(M, name, fx, fy, col):
    """
    Iconic Japanese Railway Level Crossing (Fumikiri, 踏切) slicing across the South Loop at (fx, fy)!
    Includes gravel ballast bed, timber sleepers, twin steel rails, black/yellow warning masts,
    twin flashing red crossing lamps, X crossbucks & raised striped bamboo/steel barrier arms!
    """
    oz = 0.18
    # Gravel ballast bed & wooden sleepers North & South of the road (leaves flush road crossing plates!)
    for tag, y0, y1 in [("S", fy - 24.0, fy - 4.7), ("N", fy + 4.7, fy + 11.2)]:
        ln = y1 - y0
        yc = (y0 + y1) * 0.5
        K.make_arch_box(f"{name}_Ballast_{tag}", (fx, yc, 0.07), (3.4, ln, 0.14), M["PARK_DIRT"], col, uv_tile=1.8, vcol_ao=False)
        n_sl = int(ln / 0.68)
        for si in range(n_sl):
            sy = y0 + 0.34 + si * 0.68
            K.make_arch_box(f"{name}_Tie_{tag}_{si}", (fx, sy, 0.15), (2.25, 0.18, 0.08), M["WOOD_DARK"], col, vcol_ao=False)
    # Concrete road-level crossing deck plates between rails
    K.make_arch_box(f"{name}_Deck", (fx, fy, 0.025), (2.8, 9.4, 0.03), M["GRANITE"], col, uv_tile=1.8, vcol_ao=False)
    # Continuous twin steel rails (1.067m Japanese narrow gauge!)
    for dx in (-0.55, 0.55):
        K.make_arch_box(f"{name}_Rail_{dx:.2f}", (fx + dx, fy - 6.4, 0.055), (0.07, 35.4, 0.06), M["OFFICE_ALU"], col, vcol_ao=False)
    # Overhead rail catenary poles flanking the track South of the crossing
    for py in (fy - 14.5, fy + 8.5):
        K.make_cyl(f"{name}_CatP_{py:.0f}", (fx - 2.1, py, 3.8), 0.12, 7.6, M["CONC_POLE"], col, segs=8)
        K.make_arch_box(f"{name}_CatArm_{py:.0f}", (fx - 0.3, py, 6.2), (3.8, 0.12, 0.12), M["IRON"], col, vcol_ao=False)
    K.make_tube(f"{name}_CatWire", (fx, fy - 24.0, 5.85), (fx, fy + 11.0, 5.85), 0.018, M["WIRE"], col, segs=5)

    # Twin Classic Black-and-Yellow Fumikiri Warning Posts + Raised Barrier Arms on NW & SE corners of crossing!
    for tag, mx, my, arm_dir in [("NW", fx - 2.35, fy + 5.15, 1.0), ("SE", fx + 2.35, fy - 5.15, -1.0)]:
        K.add_ao(M, f"{name}_AO_{tag}", mx, my, oz, 0.9, 0.9, col)
        # Black/yellow striped mast
        for bi in range(6):
            mat_s = M["TENJI"] if bi % 2 == 0 else M["IRON"]
            K.make_cyl(f"{name}_Post_{tag}_{bi}", (mx, my, oz + 0.30 + bi * 0.56), 0.068, 0.56, mat_s, col, segs=8)
        # Twin red alarm lamps + hooded visors
        for dx_l in (-0.28, 0.28):
            K.make_cyl(f"{name}_Lamp_{tag}_{dx_l:.2f}", (mx + dx_l, my, oz + 2.45), 0.11, 0.14, M["SIG_RED"], col, segs=10, rot=(0, math.pi * 0.5, 0))
            K.make_cyl(f"{name}_Ring_{tag}_{dx_l:.2f}", (mx + dx_l, my, oz + 2.45), 0.14, 0.06, M["IRON"], col, segs=10, rot=(0, math.pi * 0.5, 0))
        # Iconic Yellow/Black X Crossbuck sign (踏切警標)
        for ang in (math.radians(38), math.radians(-38)):
            K.make_arch_box(f"{name}_X_{tag}_{ang:.1f}", (mx, my, oz + 3.10), (0.06, 0.96, 0.13), M["TENJI"], col, rot=(ang, 0, 0), vcol_ao=False)
        # Barrier motor box + RAISED striped crossing gate arm (open so Bus NS-355 drives cleanly across!)
        K.make_arch_box(f"{name}_Box_{tag}", (mx, my - arm_dir * 0.55, oz + 0.52), (0.34, 0.34, 1.02), M["TENJI"], col, bevel=0.015)
        for si in range(6):
            mat_b = M["TENJI"] if si % 2 == 0 else M["IRON"]
            dist = 0.45 + si * 0.58
            K.make_cyl(
                f"{name}_Bar_{tag}_{si}",
                (mx, my - arm_dir * (0.55 + dist * 0.18), oz + 1.05 + dist * 0.96),
                0.036, 0.58, mat_b, col, segs=6, rot=(arm_dir * math.radians(10), 0, 0)
            )


def _build_koban_box(M, name, loc, rot_z, col):
    """Compact Japanese Neighborhood Police Box (Koban, 交番) w/ red patrol lamp & glazed entrance."""
    root = K.make_parent_empty(name, loc, rot_z, col)
    w, d, h = 5.4, 4.4, 3.45
    yf = -d * 0.5
    objs = [
        K.add_ao(M, f"{name}_AO", 0, 0, 0, w + 1.2, d + 1.2, col),
        K.make_arch_box(f"{name}_Body", (0, 0.10, h * 0.5), (w, d - 0.2, h), M["PLASTER"], col, uv_tile=2.0, bevel=0.015),
        K.make_arch_box(f"{name}_Base", (0, 0.10, 0.42), (w + 0.08, d - 0.12, 0.84), M["DADO_TILE"], col, uv_tile=1.6),
        K.make_arch_box(f"{name}_Canopy", (0, yf - 0.48, 2.75), (w + 0.45, 1.15, 0.22), M["SIGN_BLUE"], col, bevel=0.015, vcol_ao=False),
        K.make_arch_box(f"{name}_Sign",   (0, yf - 1.06, 2.76), (2.2, 0.05, 0.14), M["PAINT_WHITE"], col, vcol_ao=False),
        # Iconic glowing red Koban globe lamp beside doorway!
        K.make_cyl(f"{name}_RedLamp", (-1.9, yf - 0.28, 2.15), 0.14, 0.28, M["SIG_RED"], col, segs=12),
        K.make_arch_box(f"{name}_Roof", (0, 0.10, h + 0.22), (w + 0.3, d + 0.1, 0.44), M["GRANITE"], col, bevel=0.02),
    ]
    door_mat = M.get("DOOR_LOBBY", M["OFFICE_GL"])
    K.build_recessed_window(M, f"{name}_Front", 0.3, yf - 0.08, 1.32, 3.6, 2.30, 0.18, M["OFFICE_ALU"], door_mat, col, mullions_x=1, mullions_z=1, parent=root)
    K.parent_all(objs, root)
    return root


def build_nagoya_loop_extension(M, col_roads, col_south, col_bg, col_props, col_trees, col_bus):
    """Builds the West, South & East loop avenues, 4 intersections, Fumikiri crossing, bus stops & urban blocks."""
    oz = 0.18
    c = col_roads

    # 1. LOOP ROADS & INTERSECTION ASPHALT BOXES (West X=-58, South Y=-56, East X=+58!)
    # 4 Clean Signalized Intersection Boxes (unmarked plain asphalt)
    for tag, ix, iy, iw, ih in [
        ("NW", -58.0,   0.0, 12.6, 14.4),
        ("NE",  58.0,   0.0, 12.6, 14.4),
        ("SW", -58.0, -56.0, 12.6, 12.6),
        ("SE",  58.0, -56.0, 12.6, 12.6),
    ]:
        K.make_arch_box(f"Loop_Int_{tag}", (ix, iy, 0.012), (iw, ih, 0.024), M["ASPHALT_PK"], c, uv_tile=3.5, vcol_ao=False)

    # West 2-Lane Avenue (X = -62.5 .. -53.5, Y = -51.5 .. -7.2)
    _build_road_strip_y(M, "Loop_West_2Lane", -62.5, -53.5, -51.5, -7.2, M["ASPHALT_2L"], c)
    # East 2-Lane Avenue (X = +53.5 .. +62.5, Y = -51.5 .. -7.2)
    _build_road_strip_y(M, "Loop_East_2Lane",  53.5,  62.5, -51.5, -7.2, M["ASPHALT_2L"], c)
    # South 2-Lane Osu Boulevard (X = -53.5 .. +53.5, Y = -60.5 .. -51.5)
    _build_road_strip_x(M, "Loop_South_2Lane", -53.5, 53.5, -60.5, -51.5, M["ASPHALT_2L"], c)

    # 2. RAISED SIDEWALKS & BEVELED GRANITE CURBS AROUND THE ENTIRE LOOP (STRICTLY ZERO COPLANAR OVERLAP!)
    # Sidewalk_S_* covers Y = -24.4 .. -7.2; Loop_SW_SouthIn covers Y = -51.5 .. -43.5; Loop_SW_SouthOut covers Y = -70.5 .. -60.5!
    # West Leg Sidewalks (Outer West X=-72.5..-62.5 & Inner East X=-53.5..-48.5)
    K.make_arch_box("Loop_SW_WestOut", (-67.5, -42.45, oz * 0.5), (10.0, 36.1, oz), M["SIDEWALK"], c, uv_tile=2.2, vcol_ao=False)
    K.make_arch_box("Loop_SW_WestIn",  (-51.0, -33.95, oz * 0.5), ( 5.0, 19.1, oz), M["SIDEWALK"], c, uv_tile=2.2, vcol_ao=False)
    # East Leg Sidewalks (Inner West X=+48.5..+53.5 & Outer East X=+62.5..+72.5)
    K.make_arch_box("Loop_SW_EastIn",  ( 51.0, -33.95, oz * 0.5), ( 5.0, 19.1, oz), M["SIDEWALK"], c, uv_tile=2.2, vcol_ao=False)
    K.make_arch_box("Loop_SW_EastOut", ( 67.5, -42.45, oz * 0.5), (10.0, 36.1, oz), M["SIDEWALK"], c, uv_tile=2.2, vcol_ao=False)
    # South Leg Sidewalks (Inner North Y=-51.5..-43.5 & Outer South Y=-70.5..-60.5, leaving SW/SE South road stubs open!)
    K.make_arch_box("Loop_SW_SouthIn",  (0.0, -47.5, oz * 0.5), (107.0,  8.0, oz), M["SIDEWALK"], c, uv_tile=2.2, vcol_ao=False)
    K.make_arch_box("Loop_SW_SouthOut", (0.0, -65.5, oz * 0.5), (107.0, 10.0, oz), M["SIDEWALK"], c, uv_tile=2.2, vcol_ao=False)

    # Clean Granite Curb Bars along Loop Edges
    for tag, cx, cy, sx, sy in [
        ("WOut", -62.58, -29.4, 0.20, 44.3), ("WIn",  -53.42, -29.4, 0.20, 44.3),
        ("EIn",   53.42, -29.4, 0.20, 44.3), ("EOut",  62.58, -29.4, 0.20, 44.3),
        ("SIn",    0.0, -51.42, 107.0, 0.20), ("SOut",   0.0, -60.58, 107.0, 0.20),
    ]:
        K.make_arch_box(f"Loop_Curb_{tag}", (cx, cy, oz * 0.5), (sx, sy, oz), M["GRANITE"], c, uv_tile=1.6, bevel=0.02)

    # 2b. OCCASIONAL NAGOYA PALE-BLUE BICYCLE LANE CHEVRONS (自転車ナビライン — ONLY near select crossings, ZERO everywhere-yellow centerlines!)
    AUTH.build_blue_bike_lane_arrows(M, "BlueBike_NW", (-61.85, -13.5), -math.pi * 0.5, 3, c, spacing=4.2)
    AUTH.build_blue_bike_lane_arrows(M, "BlueBike_SE", ( 34.50, -59.85), 0.0,           3, c, spacing=4.2)

    # 3. INTERSECTION ZEBRA CROSSWALKS + ROAD LANE ARROWS + SHINGOKI TRAFFIC LIGHTS!
    # Crosswalks across West & East legs at Y = -9.2 and Y = -49.5
    for tag, x_c in [("W", -58.0), ("E", 58.0)]:
        for y_c, ytag in [(-9.2, "N"), (-49.5, "S")]:
            for zi in range(6):
                zx = x_c - 3.25 + zi * 1.30
                K.make_arch_box(f"CW_Leg_{tag}_{ytag}_{zi}", (zx, y_c, 0.028), (0.50, 2.8, 0.012), M["PAINT_WHITE"], c, vcol_ao=False)
    # Crosswalks across South Leg at X = -51.2 and X = +51.2
    for x_c, xtag in [(-51.2, "W"), (51.2, "E")]:
        for zi in range(6):
            zy = -59.25 + zi * 1.30
            K.make_arch_box(f"CW_South_{xtag}_{zi}", (x_c, zy, 0.028), (2.8, 0.50, 0.012), M["PAINT_WHITE"], c, vcol_ao=False)

    # Crisp 7-vert Lane Arrows guiding the Bus Loop!
    for ay in (-16.0, -34.0, -45.0):
        _paint_arrow_dir(M, f"Arr_WestS_{ay:.0f}", -60.2, ay, -math.pi * 0.5, col_props)
        _paint_arrow_dir(M, f"Arr_WestN_{ay:.0f}", -55.8, ay,  math.pi * 0.5, col_props)
        _paint_arrow_dir(M, f"Arr_EastN_{ay:.0f}",  60.2, ay,  math.pi * 0.5, col_props)
        _paint_arrow_dir(M, f"Arr_EastS_{ay:.0f}",  55.8, ay, -math.pi * 0.5, col_props)
    for ax in (-38.0, -22.0, 2.0, 34.0):
        _paint_arrow_dir(M, f"Arr_SouthE_{ax:.0f}", ax, -58.2, 0.0, col_props)
        _paint_arrow_dir(M, f"Arr_SouthW_{ax:.0f}", ax, -53.8, math.pi, col_props)

    # 4-Corner Shingoki Traffic Lights + Nagoya Intersection Name Plaques + Corner Tenji Paving + Manholes + Road Signs!
    _build_corner_shingoki(M, "LoopSig_NW", -52.8,  -7.8, oz, math.pi * 0.5, col_props, green_on=True)
    _build_corner_shingoki(M, "LoopSig_SW", -52.8, -51.0, oz, 0.0,           col_props, green_on=True)
    _build_corner_shingoki(M, "LoopSig_SE",  52.8, -51.0, oz, math.pi,       col_props, green_on=True)
    _build_corner_shingoki(M, "LoopSig_NE",  52.8,  -7.8, oz, -math.pi * 0.5, col_props, green_on=True)

    # Crisp Nagoya White-Blue Intersection Plaques (太閤通, 大宮町, 桜通東) mounted on corner Shingoki arms!
    AUTH.build_intersection_plaque(M, "IntPlq_NW", (-51.4,  -7.8, oz + 5.55), 0.0,           "PLQ_TAIKO", col_props)
    AUTH.build_intersection_plaque(M, "IntPlq_SW", (-52.8, -49.6, oz + 5.55), math.pi * 0.5, "PLQ_OMIYA", col_props)
    AUTH.build_intersection_plaque(M, "IntPlq_SE", ( 52.8, -49.6, oz + 5.55), math.pi * 0.5, "PLQ_OMIYA", col_props)
    AUTH.build_intersection_plaque(M, "IntPlq_NE", ( 51.4,  -7.8, oz + 5.55), 0.0,           "PLQ_SAKAE", col_props)

    # Curved Corner Yellow Tenji Tactile Paving (Photo 6!) + Circular Cast-Iron Nagoya Manholes at all 4 loop corners!
    AUTH.build_corner_tenji_pattern(M, "Tenji_NW", -52.2,  -8.4, oz, -math.pi * 0.5, c)
    AUTH.build_corner_tenji_pattern(M, "Tenji_SW", -52.2, -50.2, oz,  math.pi,       c)
    AUTH.build_corner_tenji_pattern(M, "Tenji_SE",  52.2, -50.2, oz,  math.pi * 0.5, c)
    AUTH.build_corner_tenji_pattern(M, "Tenji_NE",  52.2,  -8.4, oz,  0.0,           c)
    for mi, (mx, my) in enumerate([(-51.4, -9.6), (-51.4, -49.2), (51.4, -49.2), (51.4, -9.6), (-63.6, -19.5), (-13.5, -62.2)]):
        AUTH.build_nagoya_manhole(M, f"LoopManhole_{mi}", mx, my, oz, c)

    # Authentic Japanese Roadside Signs (40, No-Parking, No-Entry, Up-Arrow) + White W-Beam Guardrails!
    AUTH.build_jp_road_sign(M, "LoopSign_W40",   -63.2, -16.5, oz,  math.pi * 0.5, "SG_SPEED40", col_props, second_key="SG_NOPARK")
    AUTH.build_jp_road_sign(M, "LoopSign_WUp",   -52.8, -11.5, oz,  0.0,           "SG_ARROWUP", col_props)
    AUTH.build_jp_road_sign(M, "LoopSign_S40",   -24.0, -61.2, oz,  math.pi,       "SG_SPEED40", col_props, second_key="SG_NOPARK")
    AUTH.build_jp_road_sign(M, "LoopSign_SEntry",-48.5, -50.8, oz,  0.0,           "SG_NOENTRY", col_props)
    AUTH.build_jp_road_sign(M, "LoopSign_E40",    63.2, -36.5, oz, -math.pi * 0.5, "SG_SPEED40", col_props, second_key="SG_NOPARK")
    AUTH.build_wbeam_guardrail(M, "WBeam_W1", (-62.85, -10.5), (-62.85, -20.5), oz, col_props)
    AUTH.build_dark_sidewalk_fence(M, "DarkFence_W2", (-62.85, -31.5), (-62.85, -47.5), oz, col_props)
    AUTH.build_dark_sidewalk_fence(M, "DarkFence_S1", (-27.0,  -60.85), (-14.5, -60.85), oz, col_props)
    AUTH.build_wbeam_guardrail(M, "WBeam_S2", ( 22.5,  -60.85), ( 48.0, -60.85), oz, col_props)
    AUTH.build_dark_sidewalk_fence(M, "DarkFence_E1", ( 62.85, -10.5), ( 62.85, -19.5), oz, col_props)

    # 4. ICONIC JAPANESE RAILWAY LEVEL CROSSING (FUMIKIRI, 踏切) AT X = +18.0, Y = -56.0!
    _build_fumikiri_crossing(M, "SouthLoop_Fumikiri", 18.0, -56.0, col_props)

    # 5. THREE AUTHENTIC NAGOYA MUNICIPAL BUS STOPS AROUND THE LOOP (Photo 8: 2 太閤通, 3 大宮町, 4 桜通東!)
    # Stop #2: West Taiko-dori (Bus heading South at X=-60.0 -> Stop on outer West sidewalk X=-63.3!)
    AUTH.build_nagoya_authentic_bus_stop(M, "BusStop_WestTemple", -63.3, -24.5, oz, -math.pi * 0.5, 2, col_props, with_shelter=True)
    # Stop #3: South Omiyacho Boulevard (Bus heading East at Y=-58.0 -> Stop on outer South sidewalk Y=-61.3!)
    AUTH.build_nagoya_authentic_bus_stop(M, "BusStop_SouthOsu",   -10.0, -61.3, oz,  math.pi,       3, col_props, with_shelter=True)
    # Stop #4: East Sakuradori Office Connector (Bus heading North at X=+60.0 -> Stop on outer East sidewalk X=+63.3!)
    AUTH.build_nagoya_authentic_bus_stop(M, "BusStop_EastOffice",  63.3, -24.0, oz,  math.pi * 0.5, 4, col_props, with_shelter=True)

    # 6. DIVERSE REAL-NAGOYA URBAN ARCHITECTURE ALONG ALL 3 NEW LOOP LEGS (ZERO REPETITIVE BOXES!)
    # A) Outer West Edge of West Taiko-dori (X = -68..-71, rot_z = +pi/2 facing +X East!)
    _build_koban_box(M, "WestLoop_Koban", (-68.2, -13.5, oz), math.pi * 0.5, col_south)
    AUTH.build_showa_clinic_building(M, "WestLoop_Clinic1", (-69.6, -25.5, oz), math.pi * 0.5, col_south, floors=4, blade_key="BLADE_CLIN")
    AUTH.build_corner_showa_shop(M, "WestLoop_ShowaShop", (-68.2, -37.2, oz), math.pi * 0.5, col_south)
    AUTH.build_showa_cream_house(M, "WestLoop_CreamHouse", (-69.4, -47.8, oz), math.pi * 0.5, col_south)
    # Inner West edge below Temple (X = -46.5, rot_z = -pi/2 facing -X West onto Taiko-dori!)
    AUTH.build_showa_cream_house(M, "WestLoop_InCream", (-46.5, -34.2, oz), -math.pi * 0.5, col_south)
    AUTH.build_corner_showa_shop(M, "WestLoop_InShop",  (-47.0, -45.2, oz), -math.pi * 0.5, col_south)

    # B) Inner North Side of South Omiyacho Boulevard (Y = -43.8..-45.0, rot_z = 0.0 facing South -Y!)
    AUTH.build_rose_tile_mansion(M, "SouthIn_RoseMansionW", (-33.5, -44.2, oz), 0.0, col_south, floors=5)
    AUTH.build_sakae_izakaya_building(M, "SouthIn_SakaeIzakaya", (-20.0, -45.2, oz), 0.0, col_south)
    AUTH.build_showa_clinic_building(M, "SouthIn_Clinic", (-9.6, -44.5, oz), 0.0, col_south, floors=4, blade_key="BLADE_IZAK")
    AUTH.build_modern_twotone_mansion(M, "SouthIn_ModernM", (3.6, -44.2, oz), 0.0, col_south, floors=7)
    # Gap around Fumikiri track at X = +18.0!
    AUTH.build_narrow_3f_townhouse(M, "SouthIn_Town3FE", (30.5, -44.8, oz), 0.0, col_south)
    AUTH.build_terracotta_office(M, "SouthIn_TerraOffE", (44.0, -43.8, oz), 0.0, col_south, floors=6, blade_key="BLADE_FUD")

    # C) Outer South Edge of South Omiyacho Boulevard (Y = -68..-70, rot_z = math.pi facing North +Y!)
    AUTH.build_modern_twotone_mansion(M, "SouthOut_MansionFW", (-71.5, -70.5, oz), math.pi, col_bg, floors=6)
    K.build_konbini_with_parking(M, "SouthOut_Konbini", (-36.5, -62.5, 0.0), math.pi, col_south)
    AUTH.build_sakae_zakkyo_building(M, "SouthOut_SakaeZakkyo", (-20.8, -67.8, oz), math.pi, col_south, floors=5)
    AUTH.build_rose_tile_mansion(M, "SouthOut_RoseMansionM", (-7.6, -68.8, oz), math.pi, col_south, floors=5)
    # ICONIC 24H JAPANESE COIN PARKING LOT (Photo 7: タイムズ大宮町 style!) seated flush above South sidewalk (Z=oz)!
    AUTH.build_coin_parking_lot(M, "SouthOut_CoinPark", (5.8, -60.6, oz), math.pi, col_south)
    # Gap around Fumikiri track at X = +18.0!
    K.build_hero_kissa(M, "SouthOut_KissaE",   (28.0, -67.2, oz), math.pi, col_south)
    AUTH.build_showa_clinic_building(M, "SouthOut_ClinicE", (41.5, -68.4, oz), math.pi, col_south, floors=4, blade_key="BLADE_CLIN")
    AUTH.build_silver_curtain_office(M, "SouthOut_OfficeFE", (72.5, -70.5, oz), math.pi, col_bg, floors=6)

    # D) Outer East Edge of East Sakuradori Connector (X = +70..+72, rot_z = -pi/2 facing -X West!)
    AUTH.build_terracotta_office(M, "EastLoop_TerraOff1", (70.5, -17.5, oz), -math.pi * 0.5, col_south, floors=7, blade_key="BLADE_IZAK")
    AUTH.build_modern_twotone_mansion(M, "EastLoop_ModMansion1", (70.2, -33.5, oz), -math.pi * 0.5, col_south, floors=7)
    AUTH.build_silver_curtain_office(M, "EastLoop_SilverOff2", (70.5, -48.0, oz), -math.pi * 0.5, col_south, floors=6, blade_key="BLADE_FUD")
    # Inner East edge below South_Construction (X = +44.5, rot_z = +pi/2 facing +X East!)
    AUTH.build_rose_tile_mansion(M, "EastLoop_InMansion", (44.5, -31.0, oz), math.pi * 0.5, col_south, floors=5)

    # Gritty living Nagoya street details along loop: vending machines, bike rack, trash boxes + beer crates, nobori flags!
    AUTH.build_vending_machine_detailed(M, "LoopVend_W", (-64.2, -32.2, oz), math.pi * 0.5, M["WHITE_TRIM"], col_props)
    AUTH.build_vending_machine_detailed(M, "LoopVend_S", (-15.5, -62.4, oz), math.pi,       M["SIGN_BLUE"],  col_props)
    AUTH.build_sidewalk_bike_rack(M, "LoopBikeRack_W", (-64.1, -35.8, oz), -math.pi * 0.5, col_props)
    AUTH.build_street_trash_cluster(M, "LoopTrash_S1", (-15.4, -50.6, oz), 0.0,            col_props)
    AUTH.build_street_trash_cluster(M, "LoopTrash_W1", (-64.0, -42.0, oz), -math.pi * 0.5, col_props)
    AUTH.build_nobori_flag(M, "LoopNobori_1", (-16.8, -50.1, oz), math.radians(15),  "NOBORI_YEL", col_props)
    AUTH.build_nobori_flag(M, "LoopNobori_2", (-23.6, -50.1, oz), math.radians(-12), "NOBORI_RED", col_props)
    AUTH.build_nobori_flag(M, "LoopNobori_3", ( -0.6, -61.5, oz), math.radians(165), "NOBORI_YEL", col_props)

    # 7. LOOP STREET TREES, STREETLAMPS & EXTRA JAPANESE KEI-CARS!
    for tn, tx, ty, tsc, tsd in [
        ("Zelkova_LoopW1", -64.5, -18.5, 1.02, 87),
        ("Zelkova_LoopW2", -64.5, -42.5, 1.04, 89),
        ("Zelkova_LoopS1", -25.0, -62.4, 1.00, 91),
        ("Zelkova_LoopS2",   4.5, -62.4, 1.04, 93),
        ("Zelkova_LoopS3",  34.0, -62.4, 1.02, 95),
        ("Zelkova_LoopS4", -14.5, -49.5, 0.98, 97),
        ("Zelkova_LoopE1",  64.5, -14.0, 1.04, 99),
        ("Zelkova_LoopE2",  64.5, -38.5, 1.02, 101),
    ]:
        K.build_alpha_zelkova_tree(M, tn, tx, ty, oz, col_trees, scale=tsc, seed=tsd)

    # Loop Streetlamps + Authentic Japanese Overhead Utility Pole & Wire Web along West & South Legs (Photo 9!)
    loop_lamps = [
        (-63.4, -15.0), (-63.4, -36.0), (-52.6, -26.0),
        (-36.0, -61.5), ( -2.0, -61.5), ( 32.0, -61.5), (-22.0, -50.5), (26.0, -50.5),
        ( 63.4, -15.0), ( 63.4, -38.0), ( 52.6, -26.0),
    ]
    for li, (lx, ly) in enumerate(loop_lamps):
        K.make_cyl(f"LoopLamp_{li}_P", (lx, ly, oz + 2.85), 0.075, 5.70, M["IRON"], col_props, segs=8, r2=0.055)
        K.make_arch_box(f"LoopLamp_{li}_G", (lx, ly, oz + 5.72), (0.34, 0.34, 0.14), M["LANTERN"], col_props, vcol_ao=False)

    # Overhead Concrete Utility Poles (Denchu) + Dense Catenary Wire Web along West Taiko-dori & South Omiyacho!
    def _loop_pole(pname, px, py, rot_z, has_tr=False):
        K.make_cyl(f"{pname}_Sh", (px, py, oz + 3.95), 0.14, 7.90, M["CONC_POLE"], col_props, segs=8, r2=0.095)
        K.make_cyl(f"{pname}_WY", (px, py, oz + 1.38), 0.145, 0.72, M["POLE_STRIPE"], col_props, segs=10)
        ca, sa = math.cos(rot_z), math.sin(rot_z)
        for zi, za in enumerate([6.75, 7.35]):
            K.make_arch_box(f"{pname}_A{zi}", (px, py, oz + za), (0.09, 1.32, 0.08), M["IRON"], col_props, rot=(0, 0, rot_z), vcol_ao=False)
            for dy in (-0.52, 0.0, 0.52):
                K.make_cyl(f"{pname}_I{zi}_{dy:.1f}", (px - dy * sa, py + dy * ca, oz + za + 0.09), 0.036, 0.11, M["WHITE_TRIM"], col_props, segs=6)
        if has_tr:
            K.make_cyl(f"{pname}_Tr", (px + 0.32 * ca, py + 0.32 * sa, oz + 5.85), 0.21, 0.70, M["CONC_POLE"], col_props, segs=8)

    def _loop_wire(wname, p0, p1, sag=0.32):
        bm = bmesh.new()
        v0, v1 = Vector(p0), Vector(p1)
        pts = [v0.lerp(v1, i / 7.0) - Vector((0, 0, sag * 4.0 * (i / 7.0) * (1.0 - i / 7.0))) for i in range(8)]
        rings = []
        for idx, p in enumerate(pts):
            t = (pts[min(7, idx + 1)] - pts[max(0, idx - 1)]).normalized()
            up = Vector((0, 0, 1)) if abs(t.z) < 0.95 else Vector((1, 0, 0))
            u_ = t.cross(up).normalized()
            v_ = t.cross(u_).normalized()
            rings.append([bm.verts.new(p + (u_ * math.cos(a) + v_ * math.sin(a)) * 0.014) for a in [(k / 4.0) * 6.283 for k in range(4)]])
        for idx in range(7):
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((rings[idx][k], rings[idx][kn], rings[idx + 1][kn], rings[idx + 1][k]))
        K.finish_mesh(wname, bm, M["WIRE"], col_props)

    west_poles = [(-63.2, -10.5, True), (-63.2, -29.5, False), (-63.2, -48.5, True)]
    for pi, (px, py, tr) in enumerate(west_poles):
        _loop_pole(f"LPole_W_{pi}", px, py, math.pi * 0.5, tr)
    for pi in range(len(west_poles) - 1):
        for wi, (dx, zh) in enumerate([(-0.45, 7.45), (0.0, 7.45), (0.45, 7.45), (-0.28, 6.85), (0.28, 6.85)]):
            _loop_wire(f"LWire_W_{pi}_{wi}", (west_poles[pi][0] + dx, west_poles[pi][1], oz + zh),
                       (west_poles[pi + 1][0] + dx, west_poles[pi + 1][1], oz + zh), sag=0.38)

    south_poles = [(-48.0, -50.6, False), (-28.0, -50.6, True), (-8.0, -50.6, False), (10.5, -50.6, True), (32.0, -50.6, False), (48.0, -50.6, True)]
    for pi, (px, py, tr) in enumerate(south_poles):
        _loop_pole(f"LPole_S_{pi}", px, py, 0.0, tr)
    for pi in range(len(south_poles) - 1):
        for wi, (dy, zh) in enumerate([(-0.45, 7.45), (0.0, 7.45), (0.45, 7.45), (-0.28, 6.85), (0.28, 6.85)]):
            _loop_wire(f"LWire_S_{pi}_{wi}", (south_poles[pi][0], south_poles[pi][1] + dy, oz + zh),
                       (south_poles[pi + 1][0], south_poles[pi + 1][1] + dy, oz + zh), sag=0.38)
    # Cross-street overhead spans across SW intersection & West Taiko-dori (signature Japanese urban sky web, Photo 9!)
    for ci, (p0, p1) in enumerate([
        ((-63.2, -48.5, oz + 7.45), (-48.0, -50.6, oz + 7.45)),
        ((-63.2, -48.5, oz + 6.90), (-48.0, -50.6, oz + 6.90)),
        ((-63.2, -29.5, oz + 7.20), (-52.6, -26.0, oz + 6.40)),
        ((-28.0, -50.6, oz + 7.25), (-22.0, -61.5, oz + 6.40)),
        (( 10.5, -50.6, oz + 7.25), ( -2.0, -61.5, oz + 6.40)),
    ]):
        _loop_wire(f"LWire_Cross_{ci}", p0, p1, sag=0.28)

    # 8. CONTINUING CROSSROAD STUBS + OUTER NAGOYA URBAN HORIZON RING (eliminates floating-board edges!)
    _build_road_strip_y(M, "Stub_SW_South", -62.5, -53.5, -86.0, -60.5, M["ASPHALT_2L"], c)
    _build_road_strip_y(M, "Stub_SE_South",  53.5,  62.5, -86.0, -60.5, M["ASPHALT_2L"], c)
    _build_road_strip_x(M, "Stub_SW_West",  -88.0, -62.5, -60.5, -51.5, M["ASPHALT_2L"], c)
    _build_road_strip_x(M, "Stub_SE_East",   62.5,  88.0, -60.5, -51.5, M["ASPHALT_2L"], c)

    # Outer Nagoya Urban Skyline Ring (flanking mansions & office blocks beyond West, South & East perimeters!)
    outer_ring = [
        ("Ring_W1", "mansion", (-86.0, -18.0, 0.0),  math.pi * 0.5, 6, "MANSION_T1"),
        ("Ring_W2", "office",  (-86.0, -38.0, 0.0),  math.pi * 0.5, 6, None),
        ("Ring_S1", "office",  (-38.0, -84.0, 0.0),  math.pi,       6, None),
        ("Ring_S2", "mansion", (-12.0, -84.0, 0.0),  math.pi,       6, "MANSION_T2"),
        ("Ring_S3", "mansion", ( 32.0, -84.0, 0.0),  math.pi,       5, "MANSION_T1"),
        ("Ring_E1", "mansion", ( 86.0, -20.0, 0.0), -math.pi * 0.5, 6, "MANSION_T2"),
        ("Ring_E2", "office",  ( 86.0, -40.0, 0.0), -math.pi * 0.5, 7, None),
        ("Ring_N1", "mansion", (-76.0,  32.0, 0.0),  0.0,           6, "MANSION_T1"),
        ("Ring_N2", "office",  ( 76.0,  32.0, 0.0),  0.0,           7, None),
    ]
    for rname, rtype, rloc, rrot, rfl, rmat in outer_ring:
        if rtype == "office":
            K.build_office_building(M, rname, rloc, rrot, col_bg, floors=rfl)
        else:
            K.build_jp_mansion(M, rname, rloc, rrot, col_bg, floors=rfl, wall_mat_key=rmat)
