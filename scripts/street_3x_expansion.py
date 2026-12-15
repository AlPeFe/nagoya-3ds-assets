#!/usr/bin/env python3
"""
3x Sakae-machi Avenue Expansion Module (Blender 5.3)
====================================================
Extends the 60m core Sakae-machi street into a ~172m living Japanese urban boulevard
with a gentle, sweeping East curve (R = 135m starting at s = +28.8m):

  1. WEST DISTRICT (s = -80m .. -30m, straight Y = 0):
       - Twin-track Japanese Railway Level Crossing (Fumikiri at X = -61.5m) with ballast,
         timber sleepers, steel rails, striped barrier gates (shadan-ki) & alternating red
         warning lamps (keihoki) + overhead railway gantry
       - Coin Laundry (Koin Randori) w/ glowing front windows, washing-machine drums & laundry basket
       - 2-Story Nagoya Ikkodate Residence w/ kawara roof, balcony, brick courtyard wall & parked Super Cub scooter
       - Neighborhood Koban (Japanese Police Box) w/ glowing red globe lamp, noticeboard & police bike
       - Compact Corner Inari Mini-Shrine w/ muted vermilion torii, stone toro lantern & shaded zelkova tree
       - West continuation road, residential rooftops & asymmetric treeline backdrop

  2. EAST CURVED DISTRICT (s = +28.8m .. +92m, gentle left curve R = 135m toward +Y):
       - Seamless curved asphalt roadway, curbs, stone sidewalks, tactile blocks, drain grates
       - 3-Story Nagoya Residential Mansion Apartment w/ recessed 3D balconies, exterior stair & corner bakery
       - Traditional Cedar Koshi Tea & Book Shop w/ bike rack & 2 parked mamachari bicycles
       - Modern Neighborhood Clinic & East Bus Shelter + East Zebra Crosswalk & Traffic Signal
       - South Canal Embankment Promenade w/ parapet wall, metal railing, lookout benches & asymmetric trees
       - Parked White Japanese Kei Delivery Truck (Keitora) w/ fruit/cargo crates along the East curb
       - Continuous Japanese utility poles (denchu) + high overhead catenary cables following the curve
       - Sakae / Nagoya TV Tower & distant town skyline aligned cleanly to the curved East horizon (s = +104m)
"""

import math
import bmesh
import bpy
from mathutils import Vector

CURVE_START_S = 28.8
CURVE_RADIUS  = 135.0


def road_frame(s):
    """
    Shared parametric centerline for Sakae-machi 3x Avenue (Blender Z-up).
    Exact same math is mirrored in godot/main_street_controller.gd (Z_godot = -Y_blender).
    Returns: (cx, cy, heading_rad, tx, ty, nx, ny)
      - (tx, ty): forward unit tangent (+s direction, East)
      - (nx, ny): left/North unit normal (+d direction, North sidewalk)
    """
    if s <= CURVE_START_S:
        return (s, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0)
    theta = (s - CURVE_START_S) / CURVE_RADIUS
    cx = CURVE_START_S + CURVE_RADIUS * math.sin(theta)
    cy = CURVE_RADIUS * (1.0 - math.cos(theta))
    ct, st = math.cos(theta), math.sin(theta)
    return (cx, cy, theta, ct, st, -st, ct)


def road_pt(s, d, z=0.0):
    """Convert road coordinates (arc-length s, lateral offset d [+North / -South], height z) -> (x, y, z)."""
    cx, cy, _, _, _, nx, ny = road_frame(s)
    return (cx + d * nx, cy + d * ny, z)


def make_curved_strip(name, s0, s1, d0, d1, z, n_seg, mat, uv_rect, col, rot_uv=False, thickness=0.0):
    """Build a seamless curved roadway or sidewalk strip between arc-lengths [s0, s1] and offsets [d0, d1]."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()

    top_in, top_out = [], []
    bot_in, bot_out = [], []
    for i in range(n_seg + 1):
        s = s0 + (s1 - s0) * (i / float(n_seg))
        p_in  = road_pt(s, d0, z)
        p_out = road_pt(s, d1, z)
        top_in.append(bm.verts.new(p_in))
        top_out.append(bm.verts.new(p_out))
        if thickness > 0.0:
            bot_in.append(bm.verts.new((p_in[0], p_in[1], z - thickness)))
            bot_out.append(bm.verts.new((p_out[0], p_out[1], z - thickness)))

    u0, v0, u1, v1 = uv_rect if uv_rect else (0.0, 0.0, 1.0, 1.0)
    for i in range(n_seg):
        f = bm.faces.new((top_in[i], top_in[i + 1], top_out[i + 1], top_out[i]))
        coords = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if not rot_uv else [(u0, v1), (u0, v0), (u1, v0), (u1, v1)]
        for lp, uv in zip(f.loops, coords):
            lp[uv_l].uv = uv
        if thickness > 0.0:
            # Inner curb vertical face (faces road!) and outer curb vertical face
            for quad in [
                (bot_in[i], bot_in[i + 1], top_in[i + 1], top_in[i]),
                (top_out[i], top_out[i + 1], bot_out[i + 1], bot_out[i]),
            ]:
                sf = bm.faces.new(quad)
                for lp in sf.loops:
                    lp[uv_l].uv = (u0 + (u1 - u0) * 0.5, v0 + (v1 - v0) * 0.5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat)
    return obj


# ---------------------------------------------------------------------------
# NEW HERO PROPS (Keitora Delivery Truck, Super Cub Scooter, Fumikiri Crossing,
#                 Inari Mini-Shrine, Koban Police Box, Bike Rack)
# ---------------------------------------------------------------------------

def build_keitora_truck(ctx, name, s, d, oz, yaw_extra=0.0, col=None):
    """Authentic low-poly Japanese Kei Mini-Truck (Keitora) parked curbside with fruit/cardboard cargo crates!"""
    cx, cy, hdg, _, _, nx, ny = road_frame(s)
    x, y = cx + d * nx, cy + d * ny
    yaw = hdg + yaw_extra
    ca, sa = math.cos(yaw), math.sin(yaw)

    def pt(lx, ly, lz):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, oz + lz)

    ctx.add_ao(f"{name}_AO", x, y, oz, 3.65, 1.85, col)
    # Chassis & underbody
    ctx.make_box(f"{name}_Chassis", pt(0.0, 0.0, 0.36), (3.25, 1.38, 0.24), ctx.M_IRON, None, col, rot=(0, 0, yaw))
    # Forward cab (classic flat-nose Japanese kei truck)
    ctx.make_box(f"{name}_CabLo",  pt(1.02, 0.0, 0.72), (1.18, 1.44, 0.54), ctx.M_WHITE, None, col, rot=(0, 0, yaw))
    ctx.make_box(f"{name}_CabHi",  pt(0.94, 0.0, 1.34), (1.06, 1.38, 0.72), ctx.M_WHITE, None, col, rot=(0, 0, yaw))
    # Windshield & side windows (dark smoked transit glass)
    ctx.make_box(f"{name}_WindF",  pt(1.48, 0.0, 1.34), (0.04, 1.24, 0.54), ctx.M_GLASS_DARK, None, col, rot=(0, math.radians(-10), yaw))
    ctx.make_box(f"{name}_WindS",  pt(0.98, 0.0, 1.34), (0.76, 1.41, 0.48), ctx.M_GLASS_DARK, None, col, rot=(0, 0, yaw))
    # Bumper, grille, headlights & yellow kei-car license plate!
    ctx.make_box(f"{name}_BumpF",  pt(1.63, 0.0, 0.42), (0.10, 1.46, 0.18), ctx.M_STONE_D, None, col, rot=(0, 0, yaw))
    ctx.make_box(f"{name}_PlateF", pt(1.69, 0.0, 0.42), (0.02, 0.32, 0.14), ctx.M_YELLOW, None, col, rot=(0, 0, yaw))
    for dy in (-0.52, 0.52):
        ctx.make_box(f"{name}_HeadL_{dy:.2f}", pt(1.62, dy, 0.68), (0.05, 0.22, 0.14), ctx.M_LANTERN, None, col, rot=(0, 0, yaw))
        ctx.make_box(f"{name}_TailL_{dy:.2f}", pt(-1.66, dy, 0.46), (0.05, 0.20, 0.10), ctx.M_REDPOST, None, col, rot=(0, 0, yaw))
    # Rear flat cargo bed + side drop-gates + cab guard frame
    ctx.make_box(f"{name}_BedFlr", pt(-0.60, 0.0, 0.56), (2.06, 1.44, 0.10), ctx.M_WHITE, None, col, rot=(0, 0, yaw))
    ctx.make_box(f"{name}_GateL",  pt(-0.60,  0.70, 0.78), (2.06, 0.05, 0.34), ctx.M_WHITE, None, col, rot=(0, 0, yaw))
    ctx.make_box(f"{name}_GateR",  pt(-0.60, -0.70, 0.78), (2.06, 0.05, 0.34), ctx.M_WHITE, None, col, rot=(0, 0, yaw))
    ctx.make_box(f"{name}_GateB",  pt(-1.62,  0.00, 0.78), (0.05, 1.44, 0.34), ctx.M_WHITE, None, col, rot=(0, 0, yaw))
    ctx.make_box(f"{name}_Guard",  pt( 0.40,  0.00, 1.32), (0.06, 1.36, 0.68), ctx.M_IRON, None, col, rot=(0, 0, yaw))
    # Lived-in cargo: stacked cardboard fruit boxes & blue plastic produce crate in the bed!
    ctx.make_box(f"{name}_Box0", pt(-0.10,  0.24, 0.84), (0.58, 0.46, 0.44), ctx.M_PARCEL, None, col, rot=(0, 0, yaw + 0.04))
    ctx.make_box(f"{name}_Box1", pt(-0.14, -0.26, 0.80), (0.54, 0.44, 0.38), ctx.M_PARCEL, None, col, rot=(0, 0, yaw - 0.06))
    ctx.make_box(f"{name}_Box2", pt(-0.10,  0.20, 1.24), (0.48, 0.40, 0.34), ctx.M_PARCEL, None, col, rot=(0, 0, yaw - 0.08))
    ctx.make_box(f"{name}_Crate",pt(-0.92,  0.16, 0.82), (0.62, 0.48, 0.40), ctx.M_BIKE_A, None, col, rot=(0, 0, yaw + 0.05))
    # 4 Wheels
    for wx in (1.00, -1.04):
        for wy in (-0.68, 0.68):
            ctx.make_cyl(f"{name}_W_{wx:.1f}_{wy:.1f}", pt(wx, wy, 0.27), 0.27, 0.16, ctx.M_TIRE, col, segs=12, rot=(math.pi * 0.5, 0, yaw))
            ctx.make_cyl(f"{name}_H_{wx:.1f}_{wy:.1f}", pt(wx, wy, 0.27), 0.15, 0.18, ctx.M_STONE, col, segs=10, rot=(math.pi * 0.5, 0, yaw))


def build_delivery_scooter(ctx, name, x, y, oz, yaw, col):
    """Classic Japanese Super Cub-style neighborhood moped parked outside a residence."""
    ctx.add_ao(f"{name}_AO", x, y, oz, 1.85, 0.80, col)
    ca, sa = math.cos(yaw), math.sin(yaw)
    lean = math.radians(6.0)

    def pt(lx, ly, lz):
        ly_l = ly * math.cos(lean) - lz * math.sin(lean)
        lz_l = ly * math.sin(lean) + lz * math.cos(lean)
        return (x + lx * ca - ly_l * sa, y + lx * sa + ly_l * ca, oz + lz_l)

    for tag, wx in [("F", 0.58), ("R", -0.58)]:
        ctx.make_cyl(f"{name}_T_{tag}", pt(wx, 0.0, 0.26), 0.26, 0.09, ctx.M_TIRE, col, segs=12, rot=(math.pi * 0.5 + lean, 0, yaw))
        ctx.make_cyl(f"{name}_R_{tag}", pt(wx, 0.0, 0.26), 0.16, 0.10, ctx.M_STONE, col, segs=10, rot=(math.pi * 0.5 + lean, 0, yaw))
    # Legshield, body frame, seat & delivery box on rear rack!
    ctx.make_box(f"{name}_Body",   pt(-0.12, 0.0, 0.56), (1.05, 0.26, 0.28), ctx.M_BIKE_A, None, col, rot=(lean, 0, yaw))
    ctx.make_box(f"{name}_Shield", pt( 0.44, 0.0, 0.64), (0.14, 0.46, 0.56), ctx.M_WHITE,  None, col, rot=(lean, math.radians(-16), yaw))
    ctx.make_box(f"{name}_Seat",   pt(-0.18, 0.0, 0.76), (0.46, 0.28, 0.12), ctx.M_TIRE,   None, col, rot=(lean, 0, yaw))
    ctx.make_box(f"{name}_DelBox", pt(-0.68, 0.0, 0.90), (0.44, 0.42, 0.36), ctx.M_WHITE,  None, col, rot=(lean, 0, yaw))
    ctx.make_cyl(f"{name}_Head",   pt( 0.48, 0.0, 0.96), 0.09, 0.10, ctx.M_LANTERN, col, segs=8, rot=(0, math.pi * 0.5, yaw))
    ctx.make_tube_segment(f"{name}_HBar", pt(0.38, -0.30, 0.96), pt(0.38, 0.30, 0.96), 0.016, ctx.M_IRON, col, segs=6)


def build_fumikiri_crossing(ctx, cx, col):
    """
    Authentic Japanese Twin-Track Railway Level Crossing (Fumikiri) crossing the West Avenue!
    Includes gravel ballast, timber sleepers, steel rails, crossing planks, striped yellow/black
    barrier gates (shadan-ki) and twin flashing red warning posts (keihoki).
    """
    # Gravel ballast bed running North-South (Y = -20 .. +20)
    ctx.make_box("Fumikiri_Ballast_N", (cx,  11.8, 0.06), (7.6, 16.4, 0.14), ctx.M_BALLAST, None, col)
    ctx.make_box("Fumikiri_Ballast_S", (cx, -11.8, 0.06), (7.6, 16.4, 0.14), ctx.M_BALLAST, None, col)
    # Ribbed concrete crossing deck flush with the avenue road (Y = -3.6..+3.6)
    ctx.make_box("Fumikiri_RoadDeck",  (cx, 0.0, 0.012), (7.4, 7.26, 0.024), ctx.M_STONE_D, None, col)
    # 2 Railway tracks (at cx - 1.75 and cx + 1.75), standard gauge ~1.07m narrow-gauge Japanese JR/Meitetsu!
    for ti, tx in enumerate([cx - 1.75, cx + 1.75]):
        for side_r in (-0.54, 0.54):
            ctx.make_box(f"Rail_{ti}_{side_r:.2f}", (tx + side_r, 0.0, 0.14), (0.07, 40.0, 0.10), ctx.M_RAIL, None, col)
        # Timber sleepers outside the asphalt road deck
        for sy in [y for y in range(-19, 20) if abs(y) >= 4]:
            ctx.make_box(f"Sleeper_{ti}_{sy}", (tx, float(sy) * 0.95, 0.11), (1.85, 0.22, 0.08), ctx.M_TIMBER, None, col)

    # Overhead Japanese railway steel catenary portal gantries (North & South of the road!)
    for gi, gy in enumerate([9.5, -9.5]):
        for gx in (cx - 3.6, cx + 3.6):
            ctx.make_box(f"RailGantry_P_{gi}_{gx:.1f}", (gx, gy, 3.3), (0.22, 0.22, 6.6), ctx.M_STONE_D, None, col)
        ctx.make_box(f"RailGantry_Beam_{gi}", (cx, gy, 6.2), (7.6, 0.24, 0.28), ctx.M_STONE_D, None, col)
    # Twin overhead contact wires spanning North-South above the tracks
    for ti, tx in enumerate([cx - 1.75, cx + 1.75]):
        ctx.make_tube_segment(f"RailWire_{ti}", (tx, -19.5, 5.75), (tx, 19.5, 5.75), 0.014, ctx.M_WIRE, col, segs=5)

    # 2 Japanese Warning Posts (Keihoki) + Yellow/Black Striped Barrier Gates (Shadan-ki)
    # Mounted neatly on sidewalk edges on diagonal corners (NE and SW of the tracks)
    oz = 0.18
    for tag, px, py, arm_dir_y, yaw in [
        ("NE", cx + 4.25,  4.20, -1.0, 0.0),
        ("SW", cx - 4.25, -4.20,  1.0, math.pi),
    ]:
        ctx.add_ao(f"Fumi_{tag}_AO", px, py, oz, 1.15, 1.15, col)
        # Yellow & black striped upright warning pole
        for bi in range(6):
            mat_b = ctx.M_YELLOW if bi % 2 == 0 else ctx.M_IRON
            ctx.make_cyl(f"Fumi_{tag}_Pole_{bi}", (px, py, oz + 0.30 + bi * 0.56), 0.075, 0.56, mat_b, col, segs=8)
        # Classic X crossbuck warning sign (Keihoki)
        for xi, ang in enumerate([math.radians(38), math.radians(-38)]):
            ctx.make_box(f"Fumi_{tag}_X_{xi}", (px, py, oz + 3.15), (0.06, 0.84, 0.14), ctx.M_YELLOW, None, col, rot=(ang, 0, yaw))
        # Twin flashing red warning lamps (distinct material names so Godot can blink them alternately!)
        for li, (dy, lmat, ltag) in enumerate([(-0.26, ctx.M_FUMI_A, "A"), (0.26, ctx.M_FUMI_B, "B")]):
            ctx.make_box(f"Fumi_{tag}_Hood_{ltag}", (px, py + dy, oz + 2.52), (0.14, 0.24, 0.24), ctx.M_IRON, None, col)
            ctx.make_cyl(f"Fumi_{tag}_Lamp_{ltag}", (px + (0.08 if tag == "NE" else -0.08), py + dy, oz + 2.52),
                         0.095, 0.05, lmat, col, segs=10, rot=(0, math.pi * 0.5, 0))
        # Barrier gate actuator housing + raised striped shadan-ki barrier pole (open so bus passes cleanly!)
        gx = px + (0.55 if tag == "NE" else -0.55)
        ctx.make_box(f"Fumi_{tag}_Box", (gx, py, oz + 0.55), (0.34, 0.34, 1.10), ctx.M_YELLOW, None, col)
        # Raised barrier pole angled ~78 deg up so traffic & Nagoya Bus drive right through!
        p_base = Vector((gx, py, oz + 0.95))
        p_tip  = p_base + Vector((0.0, arm_dir_y * 0.72, 3.25))
        for si in range(6):
            t0, t1 = si / 6.0, (si + 1) / 6.0
            mat_s = ctx.M_YELLOW if si % 2 == 0 else ctx.M_IRON
            ctx.make_tube_segment(f"Fumi_{tag}_Arm_{si}", p_base.lerp(p_tip, t0), p_base.lerp(p_tip, t1), 0.032, mat_s, col, segs=6)


# ---------------------------------------------------------------------------
# 1. WEST DISTRICT (X = -82 .. -30, straight Y = 0)
# ---------------------------------------------------------------------------

def build_west_district(ctx):
    c_road  = ctx.col_road
    c_north = ctx.col_north
    c_south = ctx.col_south
    c_props = ctx.col_props
    sz = 0.18

    # Continuous West Avenue Asphalt (X = -82 .. -30, skipping Fumikiri concrete deck at -61.5 +- 3.7)
    for i, (rx, rw) in enumerate([(-32.4, 4.84), (-37.2, 4.84), (-42.0, 4.84), (-46.8, 4.84), (-51.6, 4.84),
                                  (-55.9, 3.84), (-67.6, 4.84), (-72.4, 4.84), (-77.2, 4.84), (-82.0, 4.84)]):
        ctx.make_quad(f"West_Road_{i}", (rx, 0.0, 0.0), (rw, 7.24), ctx.M_ARCH, ctx.UV_ASPHALT, c_road, rot_uv=True)

    # Raised Stone Sidewalks on North & South sides (split cleanly around the railway ballast at -65.3..-57.7!)
    def pave_west(prefix, x0, x1, y0, y1):
        nx = max(1, int(round((x1 - x0) / 3.0)))
        ny = max(1, int(round((y1 - y0) / 3.0)))
        dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
        for ix in range(nx):
            for iy in range(ny):
                ctx.make_quad(f"{prefix}_{ix}_{iy}", (x0 + (ix + 0.5) * dx, y0 + (iy + 0.5) * dy, sz),
                              (dx + 0.02, dy + 0.02), ctx.M_ARCH, ctx.UV_SIDEWALK, c_road)
        ctx.make_box(f"{prefix}_Base", ((x0 + x1) * 0.5, (y0 + y1) * 0.5, sz * 0.48),
                     (x1 - x0, y1 - y0, sz * 0.96), ctx.M_STONE, None, c_road)

    pave_west("SW_WN1", -57.7, -30.0,  3.6, 17.4)
    pave_west("SW_WS1", -57.7, -30.0, -15.0, -3.6)
    pave_west("SW_WN2", -80.0, -65.3,  3.6, 14.0)
    pave_west("SW_WS2", -80.0, -65.3, -13.0, -3.6)

    # Tactile yellow warning strips flanking the railway level crossing!
    for tx in (-57.1, -65.9):
        for ty in (4.9, -4.9):
            ctx.make_box(f"Tenji_Fumi_{tx:.1f}_{ty:.1f}", (tx, ty, sz + 0.008), (0.36, 2.2, 0.016), ctx.M_YELLOW, None, c_props)

    # --- WEST NORTH BLOCK ---
    # 1. 2-Story Nagoya Ikkodate Residence (X = -38.5, Y = 10.6) w/ brick courtyard wall & scooter!
    ix, iy = -38.5, 10.8
    iw, id_, ih = 7.6, 6.2, 5.35
    ctx.add_ao("WestIkkodate_AO", ix, iy, sz, iw + 1.4, id_ + 1.4, c_north)
    ctx.make_box("WestIkkodate_Body", (ix, iy, sz + ih * 0.5), (iw, id_, ih), ctx.M_ARCH, ctx.UV_STUCCO, c_north)
    ctx.make_hip_roof("WestIkkodate_Roof", (ix, iy, sz + ih - 0.06), iw + 1.4, id_ + 1.4, iw - 2.0, 0.5, 1.85, ctx.M_ARCH, ctx.UV_SLATE, c_north)
    # Wooden sliding front door + warm upper windows + 2F balcony w/ steel rail & laundry pole
    ctx.make_box("WestIkkodate_Door", (ix - 1.5, iy - id_ * 0.5 - 0.05, sz + 1.15), (1.75, 0.14, 2.25), ctx.M_ARCH, ctx.UV_MDOOR, c_north)
    ctx.make_sloped_eave("WestIkkodate_Hisashi", (ix - 1.5, iy - id_ * 0.5 - 0.52, sz + 2.38), 2.5, 0.96, 0.34, 0.0, ctx.M_ARCH, ctx.UV_SLATE, c_north)
    ctx.make_box("WestIkkodate_Win1", (ix + 1.6, iy - id_ * 0.5 - 0.05, sz + 1.35), (2.2, 0.14, 1.45), ctx.M_ARCH_W, ctx.UV_JPWIN, c_north)
    for wx in (-1.8, 1.5):
        ctx.make_box(f"WestIkkodate_W2_{wx:.1f}", (ix + wx, iy - id_ * 0.5 - 0.05, sz + 3.95), (2.0, 0.14, 1.45), ctx.M_ARCH_W, ctx.UV_JPWIN, c_north)
    # 2F Balcony + laundry pole (monohoshi)
    ctx.make_box("WestIkkodate_BalcF", (ix + 1.5, iy - id_ * 0.5 - 0.55, sz + 2.85), (3.4, 1.05, 0.16), ctx.M_STONE, None, c_north)
    ctx.make_box("WestIkkodate_BalcR", (ix + 1.5, iy - id_ * 0.5 - 1.02, sz + 3.35), (3.4, 0.08, 0.88), ctx.M_STONE_D, None, c_north)
    ctx.make_tube_segment("WestIkkodate_Pole", (ix + 0.1, iy - id_ * 0.5 - 0.90, sz + 4.05),
                          (ix + 2.9, iy - id_ * 0.5 - 0.90, sz + 4.05), 0.022, ctx.M_STONE, c_north, segs=6)
    # Low courtyard block wall + side gate + AC condenser + parked delivery scooter!
    ctx.make_box("WestIkkodate_WallR", (ix + 1.8, 6.25, sz + 0.58), (4.2, 0.24, 1.16), ctx.M_STONE, None, c_north)
    ctx.make_box("WestIkkodate_WallCap",(ix + 1.8, 6.25, sz + 1.20), (4.3, 0.30, 0.10), ctx.M_STONE_D, None, c_north)
    ctx.build_ac_condenser("AC_WestIkkodate", ix - 4.35, 7.25, sz, 0.0, c_props)
    build_delivery_scooter(ctx, "Scooter_WestHouse", -34.2, 5.45, sz, math.radians(-16), c_props)

    # 2. Neighborhood Coin Laundry (Koin Randori, X = -50.2, Y = 10.2) — glowing drums & laundry basket!
    lx, ly = -50.2, 10.2
    lw, ld, lh = 8.4, 5.8, 3.65
    ctx.add_ao("CoinLaundry_AO", lx, ly, sz, lw + 1.4, ld + 1.4, c_north)
    ctx.make_box("CoinLaundry_Body", (lx, ly, sz + lh * 0.5), (lw, ld, lh), ctx.M_ARCH, ctx.UV_MINTWALL, c_north)
    ctx.make_box("CoinLaundry_Para", (lx, ly, sz + lh + 0.22), (lw + 0.2, ld + 0.2, 0.44), ctx.M_STONE_D, None, c_north)
    # Big warm glowing glass front + 3 interior circular washing-machine drums visible through window!
    ctx.make_box("CoinLaundry_Glass",(lx - 0.6, ly - ld * 0.5 - 0.04, sz + 1.42), (5.2, 0.12, 2.35), ctx.M_ARCH_W, ctx.UV_CAFE, c_north)
    ctx.make_box("CoinLaundry_Door", (lx + 2.8, ly - ld * 0.5 - 0.05, sz + 1.18), (1.35, 0.14, 2.30), ctx.M_ARCH_W, ctx.UV_MODGLASS, c_north)
    for di, dx in enumerate([-2.2, -0.8, 0.6]):
        ctx.make_cyl(f"Laundry_Drum_{di}", (lx + dx, ly - ld * 0.5 - 0.12, sz + 1.05), 0.34, 0.05, ctx.M_STONE_D, c_north, segs=12, rot=(math.pi * 0.5, 0, 0))
        ctx.make_cyl(f"Laundry_Glass_{di}",(lx + dx, ly - ld * 0.5 - 0.15, sz + 1.05), 0.25, 0.03, ctx.M_LANTERN, c_north, segs=12, rot=(math.pi * 0.5, 0, 0))
    ctx.make_sloped_eave("CoinLaundry_Awn", (lx, ly - ld * 0.5 - 0.56, sz + 2.88), lw - 0.4, 1.18, 0.42, 0.0, ctx.M_SHOP, ctx.UV_AWN_BLUE, c_north)
    # Bench + blue laundry basket + parked mamachari outside Coin Laundry
    ctx.make_box("LaundryBench_S", (lx - 1.8, 6.25, sz + 0.42), (1.50, 0.46, 0.09), ctx.M_SHOP, ctx.UV_CEDAR, c_props)
    ctx.make_box("LaundryBasket",  (lx - 1.4, 6.25, sz + 0.66), (0.48, 0.36, 0.38), ctx.M_BIKE_A, None, c_props, rot=(0, 0, 0.18))
    ctx.build_mamachari_bike("Bike_Laundry", lx + 3.4, 5.75, sz, math.radians(170), ctx.M_BIKE_B, c_props)

    # --- WEST SOUTH BLOCK (Low-profile so 3/4 view stays crisp & open!) ---
    # 3. Neighborhood Koban (Japanese Police Box, X = -49.0, Y = -8.8)
    kx, ky = -49.0, -8.8
    kw, kd, kh = 5.8, 4.4, 2.95
    ctx.add_ao("Koban_AO", kx, ky, sz, kw + 1.2, kd + 1.2, c_south)
    ctx.make_box("Koban_Body", (kx, ky, sz + kh * 0.5), (kw, kd, kh), ctx.M_WHITE, None, c_south)
    ctx.make_box("Koban_Band", (kx, ky, sz + kh - 0.22), (kw + 0.12, kd + 0.12, 0.42), ctx.M_STONE_D, None, c_south)
    ctx.make_box("Koban_Win",  (kx - 1.1, ky + kd * 0.5 + 0.05, sz + 1.45), (2.4, 0.12, 1.45), ctx.M_ARCH_W, ctx.UV_MODGLASS, c_south)
    ctx.make_box("Koban_Door", (kx + 1.4, ky + kd * 0.5 + 0.05, sz + 1.15), (1.35, 0.12, 2.25), ctx.M_ARCH_W, ctx.UV_CAFE, c_south)
    # Iconic glowing red Koban police globe lamp over doorway!
    ctx.make_cyl("Koban_LampBrk",  (kx + 1.4, ky + kd * 0.5 + 0.24, sz + 2.52), 0.03, 0.38, ctx.M_IRON, c_south, segs=6, rot=(math.pi * 0.5, 0, 0))
    ctx.make_cyl("Koban_Lamp_Glow",(kx + 1.4, ky + kd * 0.5 + 0.42, sz + 2.52), 0.15, 0.26, ctx.M_KOBAN_RED, c_south, segs=10)
    # Wooden neighborhood noticeboard (Keijiban) + parked white police bicycle!
    ctx.make_box("Koban_NoticeP",  (kx - 3.6, -5.6, sz + 0.92), (0.10, 0.10, 1.84), ctx.M_TIMBER, None, c_props)
    ctx.make_box("Koban_NoticeB",  (kx - 3.6, -5.6, sz + 1.40), (1.25, 0.12, 0.86), ctx.M_TIMBER, None, c_props)
    ctx.make_box("Koban_NoticeF",  (kx - 3.6, -5.53, sz + 1.40), (1.08, 0.02, 0.68), ctx.M_WHITE, None, c_props)
    ctx.build_mamachari_bike("Bike_Koban", kx + 2.8, -5.55, sz, math.radians(15), ctx.M_WHITE, c_props)

    # 4. Compact Corner Inari Mini-Shrine (X = -36.5, Y = -8.6) — single muted vermilion torii focal accent!
    sx, sy = -36.5, -8.6
    ctx.add_ao("Shrine_AO", sx, sy, sz, 6.2, 5.4, c_south)
    ctx.make_box("Shrine_Gravel", (sx, sy, sz + 0.06), (5.8, 5.0, 0.12), ctx.M_STONE, None, c_south)
    # Muted vermilion Torii gate facing the avenue (+Y)
    ty_t = sy + 1.95
    for dx in (-1.05, 1.05):
        ctx.make_cyl(f"Torii_Post_{dx:.1f}", (sx + dx, ty_t, sz + 1.42), 0.11, 2.84, ctx.M_TORII, c_south, segs=8)
        ctx.make_cyl(f"Torii_Base_{dx:.1f}", (sx + dx, ty_t, sz + 0.22), 0.15, 0.44, ctx.M_STONE_D, c_south, segs=8)
    ctx.make_box("Torii_Kasagi", (sx, ty_t, sz + 2.88), (3.10, 0.28, 0.18), ctx.M_TORII, None, c_south)
    ctx.make_box("Torii_Cap",    (sx, ty_t, sz + 2.98), (3.22, 0.32, 0.08), ctx.M_STONE_D, None, c_south)
    ctx.make_box("Torii_Nuki",   (sx, ty_t, sz + 2.42), (2.68, 0.16, 0.14), ctx.M_TORII, None, c_south)
    ctx.make_box("Torii_Plaque", (sx, ty_t, sz + 2.65), (0.36, 0.18, 0.42), ctx.M_STONE_D, None, c_south)
    # Compact cedar hokora shrine + stone toro lantern + shading asymmetric zelkova tree!
    ctx.make_box("Shrine_Hokora", (sx, sy - 1.15, sz + 1.02), (2.2, 1.8, 1.90), ctx.M_SHOP, ctx.UV_CEDAR, c_south)
    ctx.make_hip_roof("Shrine_Roof", (sx, sy - 1.15, sz + 1.92), 2.9, 2.5, 1.6, 0.3, 1.05, ctx.M_ARCH, ctx.UV_KAWARA_G, c_south)
    ctx.make_box("Shrine_Offer",  (sx, sy - 0.12, sz + 0.45), (0.76, 0.42, 0.65), ctx.M_TIMBER, None, c_south)
    # Stone Toro lantern beside the shrine path
    ctx.make_box("Toro_Base", (sx + 1.85, sy + 0.45, sz + 0.22), (0.48, 0.48, 0.44), ctx.M_STONE, None, c_props)
    ctx.make_cyl("Toro_Post", (sx + 1.85, sy + 0.45, sz + 0.84), 0.11, 0.84, ctx.M_STONE, c_props, segs=8)
    ctx.make_box("Toro_Glow", (sx + 1.85, sy + 0.45, sz + 1.42), (0.34, 0.34, 0.34), ctx.M_LANTERN, None, c_props)
    ctx.make_hip_roof("Toro_Cap", (sx + 1.85, sy + 0.45, sz + 1.58), 0.66, 0.66, 0.12, 0.12, 0.28, ctx.M_STONE_D, (0, 0, 1, 1), c_props)
    ctx.build_tree("Shrine_Tree", sx - 2.35, sy - 1.65, sz, c_props, scale=1.08)

    # --- 5. RAILWAY LEVEL CROSSING (FUMIKIRI at X = -61.5m!) ---
    build_fumikiri_crossing(ctx, -61.5, c_props)

    # --- 6. WEST STREETLAMPS, UTILITY POLES, CABLES, TREES & HORIZON ---
    for i, (lx_l, ly_l) in enumerate([(-34.0, 4.15), (-45.5, 4.15), (-56.0, 4.15), (-34.0, -4.15), (-45.5, -4.15), (-70.0, 4.15)]):
        ctx.build_lantern_lamp(f"WestLamp_{i}", lx_l, ly_l, sz, c_props)

    west_poles = [(-31.8, 4.02, False), (-44.2, 4.02, True), (-56.2, 4.02, False), (-69.5, 4.02, False)]
    for pi, (px_p, py_p, htr) in enumerate(west_poles):
        ctx.build_utility_pole(f"Denchu_W_{pi}", px_p, py_p, sz, c_props, has_transformer=htr, yaw=0.0)
    # Connect West poles seamlessly to core Denchu_N_0 (-10.5, 4.02) via an intermediate pole at -21.2!
    ctx.build_utility_pole("Denchu_W_Join", -21.2, 4.02, sz, c_props, has_transformer=False, yaw=0.0)
    chain_w = [(-10.5, 4.02), (-21.2, 4.02), (-31.8, 4.02), (-44.2, 4.02), (-56.2, 4.02), (-69.5, 4.02)]
    for ci in range(len(chain_w) - 1):
        x0, y0 = chain_w[ci]
        x1, y1 = chain_w[ci + 1]
        for wi, (dy, z_h, sag) in enumerate([(-0.52, 7.18, 0.32), (0.0, 7.18, 0.28), (0.52, 7.18, 0.34)]):
            ctx.build_catenary_wire(f"Wire_W_{ci}_{wi}", (x0, y0 + dy, sz + z_h), (x1, y1 + dy, sz + z_h), sag, ctx.M_WIRE, c_props)

    # Beyond the railway crossing (X = -73..-84): 2 quiet residential houses + asymmetric treeline closing West horizon!
    ctx.make_box("FarWest_N", (-73.5, 9.8, sz + 2.6), (8.2, 5.2, 5.2), ctx.M_ARCH, ctx.UV_MALIE, c_north)
    ctx.make_hip_roof("FarWest_NR", (-73.5, 9.8, sz + 5.2), 9.0, 5.8, 6.8, 0.8, 1.6, ctx.M_ARCH, ctx.UV_KAWARA_G, c_north)
    ctx.make_box("FarWest_S", (-73.5, -9.4, sz + 2.2), (8.2, 4.8, 4.4), ctx.M_ARCH, ctx.UV_STUCCO, c_south)
    ctx.make_hip_roof("FarWest_SR", (-73.5, -9.4, sz + 4.4), 9.0, 5.4, 6.8, 0.8, 1.5, ctx.M_ARCH, ctx.UV_SLATE, c_south)
    for ti, (tx, ty, sc) in enumerate([
        (-31.8, 9.5, 1.05), (-56.8, 10.6, 1.02), (-67.8, 9.2, 1.15), (-67.8, -8.8, 1.10),
        (-81.5, 6.5, 1.35), (-81.5, -6.5, 1.35), (-85.5, 0.0, 1.45), (-45.0, 16.5, 1.25),
    ]):
        ctx.build_tree(f"WestTree_{ti}", tx, ty, sz if abs(tx) < 79 else 0.0, c_props, scale=sc)


# ---------------------------------------------------------------------------
# 2. EAST CURVED DISTRICT (s = +28.8 .. +92, smooth R = 135m curve!)
# ---------------------------------------------------------------------------

def build_east_curved_district(ctx):
    c_road  = ctx.col_road
    c_north = ctx.col_north
    c_south = ctx.col_south
    c_props = ctx.col_props
    sz = 0.18

    # 1. Seamless Curved Main Avenue Asphalt (s = 28.8 .. 94.0 in crisp UV-tiled 4.8m chunks!)
    s_cur = 28.8
    seg_i = 0
    while s_cur < 92.0:
        s_nxt = min(94.0, s_cur + 4.8)
        is_cw = (72.0 <= s_cur < 75.8)
        make_curved_strip(
            f"EastCurve_Road_{seg_i}", s_cur, s_nxt, -3.62, 3.62,
            0.004 if is_cw else 0.0, 2, ctx.M_ARCH,
            ctx.UV_CROSSWALK if is_cw else ctx.UV_ASPHALT,
            c_road, rot_uv=(not is_cw), thickness=0.0
        )
        s_cur = s_nxt
        seg_i += 1

    # 2. Seamless Curved North & South Stone Sidewalks (split into crisp square-slab lateral rings!)
    s_cur = 28.8
    si = 0
    while s_cur < 86.0:
        s_nxt = min(87.0, s_cur + 3.8)
        for ri, (da, db, thk) in enumerate([(3.60, 7.20, sz), (7.20, 11.40, 0.0), (11.40, 16.20, 0.0)]):
            make_curved_strip(f"EastSW_N_{si}_{ri}", s_cur, s_nxt, da, db, sz, 2, ctx.M_ARCH, ctx.UV_SIDEWALK, c_road, thickness=thk)
        for ri, (da, db, thk) in enumerate([(-7.50, -3.60, sz), (-11.50, -7.50, 0.0)]):
            make_curved_strip(f"EastSW_S_{si}_{ri}", s_cur, s_nxt, da, db, sz, 2, ctx.M_ARCH, ctx.UV_SIDEWALK, c_road, thickness=thk)
        s_cur = s_nxt
        si += 1

    # Tactile yellow paving strips at the East curved crosswalk (s = 73.8) & East Bus Shelter (s = 65.0)
    make_curved_strip("Tenji_EastCW_N", 72.1, 75.5,  3.75,  4.12, sz + 0.009, 2, ctx.M_YELLOW, None, c_props)
    make_curved_strip("Tenji_EastCW_S", 72.1, 75.5, -4.12, -3.75, sz + 0.009, 2, ctx.M_YELLOW, None, c_props)
    make_curved_strip("Tenji_EastStop", 63.2, 66.8,  3.75,  4.08, sz + 0.009, 2, ctx.M_YELLOW, None, c_props)

    # Helper to place building boxes/roofs cleanly in curved local road frame (s, d)!
    def place_on_curve(s, d, z_off):
        cx, cy, hdg, _, _, nx, ny = road_frame(s)
        return (cx + d * nx, cy + d * ny, sz + z_off, hdg)

    def local_box(bname, s, d, lx, ly, lz, size, mat, uv, col):
        cx, cy, hdg, _, _, nx, ny = road_frame(s)
        bx, by = cx + d * nx, cy + d * ny
        ca, sa = math.cos(hdg), math.sin(hdg)
        px, py = bx + lx * ca - ly * sa, by + lx * sa + ly * ca
        return ctx.make_box(bname, (px, py, sz + lz), size, mat, uv, col, rot=(0, 0, hdg))

    # --- EAST CURVED NORTH BUILDINGS ---
    # 1. 3-Story Nagoya Residential Mansion Apartment (s = 39.5, d = +9.8) w/ recessed balconies & corner bakery!
    sm, dm = 39.5, 9.8
    mw, md, mh = 10.4, 6.0, 8.2
    mx, my, _, m_hdg = place_on_curve(sm, dm, 0.0)
    ctx.add_ao("EastMansion_AO", mx, my, sz, mw + 1.6, md + 1.6, c_north)
    local_box("EastMansion_Body", sm, dm, 0.0, 0.0, mh * 0.5, (mw, md, mh), ctx.M_ARCH, ctx.UV_STUCCO, c_north)
    local_box("EastMansion_Para", sm, dm, 0.0, 0.0, mh + 0.25, (mw + 0.2, md + 0.2, 0.50), ctx.M_STONE_D, None, c_north)
    local_box("EastMansion_Tank", sm, dm, 2.8, 0.8, mh + 1.15, (1.8, 1.4, 1.35), ctx.M_WHITE, None, c_north)
    # Ground-floor corner bakery shopfront + awning
    local_box("EastMansion_Shop", sm, dm, -1.2, -md * 0.5 - 0.05, 1.32, (6.2, 0.14, 2.45), ctx.M_ARCH_W, ctx.UV_CAFE, c_north)
    local_box("EastMansion_Awn",  sm, dm, -1.2, -md * 0.5 - 0.58, 2.68, (6.8, 1.15, 0.22), ctx.M_SHOP, ctx.UV_AWN_RED, c_north)
    # 2F & 3F windows + 3D projecting residential balconies w/ dark steel railings!
    for fl, fz in enumerate([4.15, 6.65]):
        for bx in (-3.0, 0.0, 3.0):
            local_box(f"EastMansion_W_{fl}_{bx:.0f}", sm, dm, bx, -md * 0.5 - 0.05, fz, (2.1, 0.14, 1.45), ctx.M_ARCH_W, ctx.UV_JPWIN, c_north)
        local_box(f"EastMansion_BFlr_{fl}", sm, dm, 0.0, -md * 0.5 - 0.45, fz - 0.85, (9.6, 0.88, 0.14), ctx.M_STONE, None, c_north)
        local_box(f"EastMansion_BRl_{fl}",  sm, dm, 0.0, -md * 0.5 - 0.86, fz - 0.36, (9.6, 0.08, 0.86), ctx.M_STONE_D, None, c_north)
    # Cafe menu board & AC unit beside the Mansion
    ac_x, ac_y, _, ac_h = place_on_curve(45.5, 7.3, 0.0)
    ctx.build_ac_condenser("AC_EastMansion", ac_x, ac_y, sz, ac_h, c_props)
    mb_x, mb_y, _, mb_h = place_on_curve(37.5, 5.2, 0.0)
    ctx.build_cafe_aframe("EastBakery_Menu", mb_x, mb_y, sz, mb_h + math.radians(14), c_props)

    # 2. Traditional Cedar Koshi Tea & Book Shop (s = 53.0, d = +9.4) w/ glowing shoji, noren & bike rack!
    st, dt = 53.0, 9.4
    tw, td, th = 9.2, 5.6, 5.15
    tx, ty, _, t_hdg = place_on_curve(st, dt, 0.0)
    ctx.add_ao("EastTeaShop_AO", tx, ty, sz, tw + 1.4, td + 1.4, c_north)
    local_box("EastTeaShop_Body", st, dt, 0.0, 0.0, th * 0.5, (tw, td, th), ctx.M_ARCH, ctx.UV_YAKISUGI, c_north)
    roof_t = ctx.make_hip_roof("EastTeaShop_Roof", (tx, ty, sz + th - 0.06), tw + 1.6, td + 1.6, tw - 1.8, 0.5, 1.75, ctx.M_ARCH, ctx.UV_KAWARA_T, c_north)
    roof_t.rotation_euler = (0, 0, t_hdg)
    local_box("EastTeaShop_Koshi", st, dt, -2.1, -td * 0.5 - 0.05, 1.35, (3.4, 0.14, 2.30), ctx.M_ARCH_W, ctx.UV_SHOJI, c_north)
    local_box("EastTeaShop_Door",  st, dt,  1.6, -td * 0.5 - 0.05, 1.20, (2.2, 0.14, 2.30), ctx.M_ARCH, ctx.UV_MDOOR, c_north)
    local_box("EastTeaShop_Noren", st, dt,  1.6, -td * 0.5 - 0.34, 2.02, (2.1, 0.04, 0.85), ctx.M_SHOP, ctx.UV_NOREN_B, c_north)
    eave_t = ctx.make_sloped_eave("EastTeaShop_Eave", place_on_curve(st, dt - td * 0.5 - 0.58, 2.68)[:3],
                                  tw + 0.6, 1.25, 0.42, 0.0, ctx.M_ARCH, ctx.UV_KAWARA_T, c_north, rot_z=t_hdg)
    for wx in (-2.4, 0.6, 2.8):
        local_box(f"EastTeaShop_W2_{wx:.1f}", st, dt, wx, -td * 0.5 - 0.05, 3.85, (1.9, 0.14, 1.35), ctx.M_ARCH_W, ctx.UV_JPWIN, c_north)
    # 2 Parked Mamachari bicycles outside Tea/Book Shop!
    for bi, (bs, bd, bm) in enumerate([(50.2, 5.5, ctx.M_BIKE_A), (51.9, 5.5, ctx.M_BIKE_B)]):
        bx_p, by_p, _, b_h = place_on_curve(bs, bd, 0.0)
        ctx.build_mamachari_bike(f"Bike_EastShop_{bi}", bx_p, by_p, sz, b_h + math.radians(-22), bm, c_props)

    # 3. Neighborhood Medical Clinic & East Bus Shelter (s = 66.5, d = +9.6)
    sc, dc = 66.5, 9.6
    cw, cd, ch = 9.0, 5.6, 6.2
    cx_b, cy_b, _, c_hdg = place_on_curve(sc, dc, 0.0)
    ctx.add_ao("EastClinic_AO", cx_b, cy_b, sz, cw + 1.4, cd + 1.4, c_north)
    local_box("EastClinic_Body", sc, dc, 0.0, 0.0, ch * 0.5, (cw, cd, ch), ctx.M_WHITE, None, c_north)
    local_box("EastClinic_Trim", sc, dc, 0.0, 0.0, ch + 0.18, (cw + 0.16, cd + 0.16, 0.36), ctx.M_STONE_D, None, c_north)
    local_box("EastClinic_Win1", sc, dc, -1.6, -cd * 0.5 - 0.05, 1.45, (4.4, 0.14, 2.25), ctx.M_ARCH_W, ctx.UV_MODGLASS, c_north)
    local_box("EastClinic_Door", sc, dc,  2.4, -cd * 0.5 - 0.05, 1.25, (1.8, 0.14, 2.35), ctx.M_ARCH_W, ctx.UV_CAFE, c_north)
    local_box("EastClinic_Win2", sc, dc,  0.0, -cd * 0.5 - 0.05, 4.35, (6.8, 0.14, 1.75), ctx.M_ARCH_W, ctx.UV_MODGLASS, c_north)
    # Subtle Japanese clinic cross emblem + East Bus Shelter bench + vending machine
    local_box("EastClinic_CrossH", sc, dc, 2.4, -cd * 0.5 - 0.12, 3.05, (0.72, 0.06, 0.22), ctx.M_BIKE_A, None, c_north)
    local_box("EastClinic_CrossV", sc, dc, 2.4, -cd * 0.5 - 0.12, 3.05, (0.22, 0.06, 0.72), ctx.M_BIKE_A, None, c_north)
    # Compact glass/steel East Bus Shelter at (s = 65.0, d = +5.2)
    local_box("EastShelter_Roof", 65.0, 5.2, 0.0, 0.0, 2.45, (3.2, 1.25, 0.10), ctx.M_STONE_D, None, c_props)
    local_box("EastShelter_Back", 65.0, 5.2, 0.0, 0.52, 1.25, (3.0, 0.08, 2.35), ctx.M_GLASS_DARK, None, c_props)
    for dx in (-1.45, 1.45):
        local_box(f"EastShelter_P_{dx:.1f}", 65.0, 5.2, dx, 0.50, 1.22, (0.09, 0.09, 2.44), ctx.M_IRON, None, c_props)
    local_box("EastShelter_Bench", 65.0, 5.2, 0.0, 0.22, 0.44, (2.2, 0.44, 0.09), ctx.M_SHOP, ctx.UV_CEDAR, c_props)
    # Vending machine tucked beside Clinic
    local_box("EastVend_Body",  72.0, 6.8, 0.0, 0.0, 0.94, (1.16, 0.78, 1.88), ctx.M_WHITE, None, c_props)
    local_box("EastVend_Front", 72.0, 6.8, 0.0, -0.40, 0.94, (1.12, 0.04, 1.82), ctx.M_SHOP_EM, ctx.UV_VENDING, c_props)

    # --- EAST CURVED SOUTH PROMENADE (Low-profile Canal Embankment + Parked Keitora Truck!) ---
    # Concrete canal parapet wall & pedestrian rail running smoothly along South promenade edge (d = -10.8)
    make_curved_strip("Canal_ParapetTop", 29.0, 84.0, -11.4, -10.6, sz + 0.96, 12, ctx.M_STONE_D, None, c_south, thickness=0.96)
    # Calm urban canal water strip glistening softly below the South embankment (d = -22..-11.4, Z = -0.65m)!
    make_curved_strip("Sakae_CanalWater", 28.0, 92.0, -23.0, -11.2, -0.65, 10, ctx.M_WATER, ctx.UV_WATER, c_road)

    # Pedestrian white-and-iron guardrail along South curb (s = 32..68) + wooden canal lookout benches
    for gs in [34.0, 42.0, 56.0, 64.0]:
        local_box(f"EastGuard_T_{gs:.0f}", gs, -4.05, 0.0, 0.0, 0.68, (5.2, 0.08, 0.09), ctx.M_WHITE, None, c_props)
        for dx in (-2.4, 0.0, 2.4):
            local_box(f"EastGuard_P_{gs:.0f}_{dx:.0f}", gs, -4.05, dx, 0.0, 0.38, (0.09, 0.09, 0.76), ctx.M_STONE_D, None, c_props)

    for bi, bs in enumerate([38.0, 54.0, 68.0]):
        local_box(f"CanalBench_{bi}_S", bs, -8.8, 0.0, 0.0, 0.44, (1.90, 0.54, 0.10), ctx.M_SHOP, ctx.UV_CEDAR, c_props)
        local_box(f"CanalBench_{bi}_B", bs, -8.8, 0.0, -0.22, 0.76, (1.90, 0.08, 0.36), ctx.M_SHOP, ctx.UV_CEDAR, c_props)

    # Parked White Japanese Kei Delivery Truck (Keitora) along the East South curb (s = 48.0, d = -2.35)!
    build_keitora_truck(ctx, "Keitora_EastCurb", 48.0, -2.35, 0.0, yaw_extra=0.0, col=c_props)

    # --- EAST CURVED LAMPS, UTILITY POLES, OVERHEAD CABLES, SIGNAL & ASYMMETRIC TREES ---
    for li, (ls, ld) in enumerate([
        (32.5,  4.15), (46.5,  4.15), (60.5,  4.15), (76.5,  4.15),
        (33.5, -4.15), (50.5, -4.15), (67.5, -4.15), (79.5, -4.15),
    ]):
        lx_p, ly_p, _, _ = place_on_curve(ls, ld, 0.0)
        ctx.build_lantern_lamp(f"EastLamp_{li}", lx_p, ly_p, sz, c_props)

    # Curved North Utility Poles (denchu) seamlessly joining core Denchu_N_3 (s = 23.5) around the bend!
    east_poles_s = [35.5, 48.5, 61.5, 74.5, 86.5]
    chain_e = [(23.5, 4.02, 0.0)]
    for pi, ps in enumerate(east_poles_s):
        px_p, py_p, _, ph = place_on_curve(ps, 4.02, 0.0)
        ctx.build_utility_pole(f"Denchu_E_{pi}", px_p, py_p, sz, c_props, has_transformer=(pi % 2 == 1), yaw=ph)
        chain_e.append((px_p, py_p, ph))
    for ci in range(len(chain_e) - 1):
        x0, y0, h0 = chain_e[ci]
        x1, y1, h1 = chain_e[ci + 1]
        c0, s0_ = math.cos(h0), math.sin(h0)
        c1, s1_ = math.cos(h1), math.sin(h1)
        for wi, (dy, z_h, sag) in enumerate([(-0.52, 7.18, 0.34), (0.0, 7.18, 0.30), (0.52, 7.18, 0.36), (-0.36, 6.58, 0.28)]):
            p0 = (x0 - dy * s0_, y0 + dy * c0, sz + z_h)
            p1 = (x1 - dy * s1_, y1 + dy * c1, sz + z_h)
            ctx.build_catenary_wire(f"Wire_E_{ci}_{wi}", p0, p1, sag, ctx.M_WIRE, c_props)

    # East Crosswalk Overhead Traffic Signal (s = 76.2)
    sig_x, sig_y, _, sig_h = place_on_curve(76.2, 4.25, 0.0)
    ctx.build_traffic_signal("Signal_EastCurve", sig_x, sig_y, sz, -1.0, sig_h, c_props)

    # Metal Gutter Drain Grates along East Curve North Curb
    for gi, gs in enumerate([35.0, 47.0, 59.0, 70.0]):
        local_box(f"EastDrain_{gi}", gs, 3.55, 0.0, 0.0, -sz + 0.010, (0.92, 0.30, 0.020), ctx.M_IRON, None, c_props)

    # Asymmetric Japanese Zelkova Trees lining the East Canal Embankment & Distant Curve Horizon!
    for ti, (ts, td, sc) in enumerate([
        (31.5, -7.2, 1.05), (44.0, -7.8, 1.12), (59.5, -7.6, 1.08), (74.5, -7.4, 1.14),
        (46.2, 11.2, 1.06), (76.0, 10.2, 1.12),
        (86.0,  7.2, 1.38), (92.0,  7.5, 1.45), (97.5,  6.8, 1.50),
        (86.0, -7.2, 1.35), (92.0, -7.2, 1.40), (99.0, -5.0, 1.42),
    ]):
        tx_p, ty_p, _, _ = place_on_curve(ts, td, 0.0)
        ctx.build_tree(f"EastCurveTree_{ti}", tx_p, ty_p, sz if ts < 85.0 else 0.0, c_props, scale=sc)

    # --- 3. EAST CURVED HORIZON BUILDINGS & SAKAE / NAGOYA TV TOWER LANDMARK (s = 104m!) ---
    for tag, bs, bd, bh, m_w, uv_w, uv_r in [
        ("EN", 88.5,  11.8, 6.8, ctx.M_ARCH, ctx.UV_STUCCO, ctx.UV_SLATE),
        ("ES", 88.5, -12.0, 5.4, ctx.M_ARCH, ctx.UV_MALIE,  ctx.UV_KAWARA_G),
    ]:
        bx, by, _, bh_rad = place_on_curve(bs, bd, 0.0)
        ctx.make_box(f"DistCurve_{tag}", (bx, by, bh * 0.5), (9.5, 5.5, bh), m_w, uv_w, c_road, rot=(0, 0, bh_rad))
        rf = ctx.make_hip_roof(f"DistCurveR_{tag}", (bx, by, bh), 10.2, 6.0, 8.0, 1.0, 1.8, ctx.M_ARCH, uv_r, c_road)
        rf.rotation_euler = (0, 0, bh_rad)

    # Stylized Sakae / Nagoya TV Tower Landmark rising majestically around the East bend (s = 104m, d = 0.0)!
    tx, ty, _, thdg = place_on_curve(104.0, 0.0, -sz)
    ctx.make_cyl("Tower_Plaza", (tx, ty, 0.35), 5.2, 0.70, ctx.M_STONE, c_road, segs=12)
    for lx, ly in [(-2.4, -2.4), (2.4, -2.4), (2.4, 2.4), (-2.4, 2.4)]:
        ctx.make_box(f"Tower_Leg_{lx}_{ly}", (tx + lx * 0.55, ty + ly * 0.55, 5.8), (0.72, 0.72, 11.6),
                     ctx.M_WHITE, None, c_road, rot=(ly * 0.08, -lx * 0.08, 0.0))
    ctx.make_box("Tower_Deck1",   (tx, ty, 11.8), (4.8, 4.8, 1.7), ctx.M_WHITE, None, c_road, rot=(0, 0, thdg))
    ctx.make_box("Tower_Deck1_G", (tx, ty, 11.8), (4.9, 4.9, 0.90), ctx.M_ARCH_W, ctx.UV_MODGLASS, c_road, rot=(0, 0, thdg))
    ctx.make_cyl("Tower_Shaft",   (tx, ty, 16.2), 1.45, 7.6, ctx.M_WHITE, c_road, segs=8, r2=0.90)
    ctx.make_box("Tower_Deck2",   (tx, ty, 20.0), (3.4, 3.4, 1.4), ctx.M_WHITE, None, c_road, rot=(0, 0, thdg))
    ctx.make_box("Tower_Deck2_G", (tx, ty, 20.0), (3.5, 3.5, 0.70), ctx.M_ARCH_W, ctx.UV_MODGLASS, c_road, rot=(0, 0, thdg))
    ctx.make_cyl("Tower_Spire",   (tx, ty, 24.8), 0.45, 8.2, ctx.M_WHITE, c_road, segs=8, r2=0.06)
    ctx.make_cyl("Tower_Beacon",  (tx, ty, 29.1), 0.30, 0.44, ctx.M_LANTERN, c_road, segs=8)
