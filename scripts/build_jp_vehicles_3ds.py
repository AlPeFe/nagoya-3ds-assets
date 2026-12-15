#!/usr/bin/env python3
"""
Sculpted Japanese Low-Poly Vehicles for Nagoya Tokyo Bus Guide (Blender 5.3 -> glTF 2.0)
=========================================================================================
Builds 3 genuinely sculpted, unbranded Japanese everyday vehicles matching the exact
Dreamcast / PS2 / Nintendo 3DS aesthetic & 512x512 crisp surface craft of Bus NS-355:

  1. veh_jp_lapin_3ds.glb        — Retro-chic Kei Hatchback (Suzuki Alto Lapin inspired):
       Muted sage-green body + warm cream domed roof, chamfered rounded hood/hatch,
       recessed round chrome-ring headlamps, chrome grille strip, silver dish hubcaps,
       door handles, side mirrors & yellow Japanese Kei license plates.
  2. veh_jp_taxi_crown_3ds.glb   — Classic Japanese Taxi (Toyota Crown Comfort inspired):
       3-box executive sedan w/ tumblehome, sloped hood, slatted chrome radiator grille,
       rectangular multi-reflector headlamps + amber corners, FENDER-MOUNTED mirrors,
       glowing roof 'andon' taxi lantern, deep midnight-navy/black livery w/ yellow-white
       checkered Nagoya taxi waist band, '空車' dash indicator & green commercial plates.
  3. veh_jp_crown_sedan_3ds.glb  — Civilian Executive Sedan (Toyota Crown inspired):
       Sculpted 3-box silhouette in crisp pearl-silver metallic paint, chrome window trim,
       5-spoke alloy wheels, sleek door mirrors & white private Japanese plates.

Convention:
  - Centered at X=0, Y=0, tires resting dead flat at Z = 0.0!
  - Front of vehicle faces -X (matching NagoyaBus NS-355 local forward = -X!).
  - Exports .glb + .blend and renders Cycles AgX lineup QA shot!
"""

import math
import os
import sys
import numpy as np

IN_BLENDER = False
try:
    import bmesh
    import bpy
    from mathutils import Vector, Euler
    IN_BLENDER = True
except ImportError:
    from PIL import Image, ImageDraw, ImageFilter

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT_DIR = os.path.join(REPO, "assets", "vehicles_jp_3ds")
TEX_DIR = os.path.join(OUT_DIR, "textures")
RENDERS = os.path.join(REPO, "renders")
HDRI_DAY = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures", "sky_nagoya_day_sunflowers_2k.hdr")

os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(RENDERS, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. CRISP 512x512 DREAMCAST/3DS VEHICLE TEXTURES (ZERO GRUNGE, ZERO BOXINESS)
# ---------------------------------------------------------------------------

def generate_vehicle_textures():
    """Creates clean baked automotive textures (grilles, plates, taxi stripe, lamps, wheel hubs)."""
    # A. Slatted Chrome Japanese Sedan Grille + Headlamps Strip (512x128)
    g = Image.new("RGB", (512, 128), (28, 32, 38))
    dr = ImageDraw.Draw(g)
    # Outer chrome surround
    dr.rectangle([10, 12, 502, 116], outline=(218, 224, 232), width=7)
    # Horizontal chrome slats (classic Toyota Crown vertical+horizontal lattice)
    for y in range(28, 108, 15):
        dr.rectangle([18, y, 494, y + 5], fill=(192, 200, 210))
    for x in range(44, 480, 34):
        dr.rectangle([x, 18, x + 4, 110], fill=(120, 128, 138))
    # Subtle unbranded center crest diamond
    dr.polygon([(256, 32), (274, 64), (256, 96), (238, 64)], fill=(215, 220, 226), outline=(85, 92, 102))
    g.save(os.path.join(TEX_DIR, "tex_crown_grille.png"))

    # B. Multi-Reflector Rectangular Headlamp Texture (256x128)
    hl = Image.new("RGB", (256, 128), (205, 216, 226))
    dr = ImageDraw.Draw(hl)
    dr.rectangle([4, 4, 252, 124], outline=(110, 118, 128), width=5)
    # Inner reflector bowl
    dr.ellipse([26, 18, 150, 110], fill=(244, 246, 240), outline=(145, 155, 166), width=4)
    dr.ellipse([54, 34, 122, 94], fill=(255, 253, 242))
    # Corner amber turn indicator
    dr.rectangle([168, 12, 244, 116], fill=(228, 148, 36), outline=(138, 92, 26), width=3)
    for y in range(22, 112, 12):
        dr.line([(172, y), (240, y)], fill=(246, 182, 72), width=2)
    hl.save(os.path.join(TEX_DIR, "tex_jp_headlamp.png"))

    # C. Tail-Light Cluster (Red brake + Amber turn + White reverse, 256x128)
    tl = Image.new("RGB", (256, 128), (160, 26, 24))
    dr = ImageDraw.Draw(tl)
    dr.rectangle([4, 4, 252, 124], outline=(62, 18, 18), width=5)
    dr.rectangle([12, 12, 166, 74], fill=(208, 32, 26))
    dr.rectangle([170, 12, 244, 74], fill=(232, 146, 28))
    dr.rectangle([12, 78, 140, 116], fill=(176, 24, 22))
    dr.rectangle([144, 78, 244, 116], fill=(236, 238, 242))
    for y in range(18, 116, 10):
        dr.line([(12, y), (244, y)], fill=(120, 24, 20), width=1)
    tl.save(os.path.join(TEX_DIR, "tex_jp_taillamp.png"))

    # D. Japanese License Plates (White Private / Green Commercial Taxi / Yellow Kei, 256x128)
    def make_plate(fname, bg, fg):
        im = Image.new("RGB", (256, 128), bg)
        dr = ImageDraw.Draw(im)
        dr.rectangle([4, 4, 252, 124], outline=(60, 64, 68), width=4)
        # Top prefecture/class bar (Nagoya 300 / 500 style clean glyphs)
        dr.rectangle([58, 16, 126, 36], fill=fg)
        dr.rectangle([142, 16, 198, 36], fill=fg)
        # Main 4-digit registration blocks
        for x0 in (28, 76, 134, 184):
            dr.rounded_rectangle([x0, 50, x0 + 36, 108], radius=5, outline=fg, width=7)
        dr.rectangle([118, 76, 128, 84], fill=fg)
        im.save(os.path.join(TEX_DIR, fname))

    make_plate("tex_plate_white.png",  (238, 240, 236), (26, 98, 52))
    make_plate("tex_plate_green.png",  (26, 94, 52),    (238, 242, 236))
    make_plate("tex_plate_yellow.png", (234, 194, 38),  (28, 28, 30))

    # E. Nagoya Taxi Checkered Waist Stripe (512x64)
    st = Image.new("RGB", (512, 64), (24, 32, 42))
    dr = ImageDraw.Draw(st)
    dr.rectangle([0, 8, 512, 14], fill=(236, 206, 56))
    dr.rectangle([0, 50, 512, 56], fill=(236, 206, 56))
    sq = 16
    for i in range(0, 512, sq):
        c1 = (240, 238, 230) if ((i // sq) % 2 == 0) else (228, 178, 34)
        c2 = (228, 178, 34) if ((i // sq) % 2 == 0) else (240, 238, 230)
        dr.rectangle([i, 16, i + sq, 32], fill=c1)
        dr.rectangle([i, 32, i + sq, 48], fill=c2)
    st.save(os.path.join(TEX_DIR, "tex_taxi_stripe.png"))

    # F. Subtle Window Glass w/ Interior Cabin Shading (256x256)
    gl = Image.new("RGB", (256, 256), (34, 48, 56))
    arr = np.zeros((256, 256, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:256, 0:256]
    t = yy / 255.0
    # Sky sheen at top fading into dark interior headrests/cabin depth at bottom
    arr[:, :, 0] = 74 * (1 - t) ** 1.3 + 22
    arr[:, :, 1] = 98 * (1 - t) ** 1.3 + 30
    arr[:, :, 2] = 108 * (1 - t) ** 1.3 + 38
    # Subtle soft diagonal glass highlight
    diag = np.exp(-(((xx / 255.0 - 0.35) + (yy / 255.0 - 0.35) * 0.65) ** 2) / 0.018) * 32.0
    arr += diag[:, :, None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "tex_car_glass.png"))


# ---------------------------------------------------------------------------
# 2. BLENDER HELPERS (AUTOMOTIVE LOFTING + WHEEL ARCHES + MATERIALS)
# ---------------------------------------------------------------------------

def srgb(r, g, b):
    def f(c):
        x = c / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b))


def make_car_mat(name, color=(0.5, 0.5, 0.5), img=None, rough=0.32, metal=0.18, spec=0.48, emit=0.0, emit_col=None):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec

    if img and os.path.exists(img):
        tx = nt.nodes.new("ShaderNodeTexImage")
        im = bpy.data.images.load(img, check_existing=True)
        im.colorspace_settings.name = "sRGB"
        try:
            im.pack()
        except Exception:
            pass
        tx.image = im
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
        if emit > 0.0:
            nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        if emit > 0.0:
            ec = emit_col if emit_col is not None else color
            bsdf.inputs["Emission Color"].default_value = (*ec, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def finish_obj(name, bm, mat, col, smooth=True, auto_angle=35.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def loft_car_shell(name, stations, mat, col, smooth=True):
    """
    Loft a sculpted, symmetric automotive body along X stations!
    Each station = (x, profile_pts_yz) where profile_pts_yz is a closed loop of (y, z) around the cross-section
    with identical vertex count across all stations. Front is -X, Rear is +X.
    """
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    rings = []
    n_st = len(stations)
    for si, (x, prof) in enumerate(stations):
        rings.append([bm.verts.new((x, y, z)) for (y, z) in prof])
    n_p = len(stations[0][1])
    for si in range(n_st - 1):
        r0, r1 = rings[si], rings[si + 1]
        u0, u1 = si / float(n_st - 1), (si + 1) / float(n_st - 1)
        for pi in range(n_p):
            pn = (pi + 1) % n_p
            v0, v1 = pi / float(n_p), (pi + 1) / float(n_p)
            f = bm.faces.new((r0[pi], r1[pi], r1[pn], r0[pn]))
            for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_l].uv = uv
    # Cap front & rear ends cleanly
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return finish_obj(name, bm, mat, col, smooth=smooth)


def rounded_rect_profile(hw_bot, hw_belt, hw_top, z_bot, z_belt, z_top, crown_z=0.03):
    """
    Returns a clean 12-point symmetric cross-section loop (y, z) with realistic automotive
    lower rocker tuck-in, crisp beltline shoulder, smooth tumblehome & crowned roof/hood!
    """
    return [
        ( 0.0,            z_bot),
        ( hw_bot * 0.88,  z_bot + 0.02),
        ( hw_bot,         z_bot + (z_belt - z_bot) * 0.25),
        ( hw_belt,        z_belt),
        ( hw_belt * 0.96, z_belt + (z_top - z_belt) * 0.45),
        ( hw_top,         z_top - crown_z),
        ( 0.0,            z_top),
        (-hw_top,         z_top - crown_z),
        (-hw_belt * 0.96, z_belt + (z_top - z_belt) * 0.45),
        (-hw_belt,        z_belt),
        (-hw_bot,         z_bot + (z_belt - z_bot) * 0.25),
        (-hw_bot * 0.88,  z_bot + 0.02),
    ]


def make_box(name, loc, size, mat, col, rot=(0, 0, 0), bevel=0.012, uv_face=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES")
    uv_l = bm.loops.layers.uv.verify()
    sx, sy, sz = max(1e-4, size[0]), max(1e-4, size[1]), max(1e-4, size[2])
    for f in bm.faces:
        n = f.normal
        for lp in f.loops:
            co = lp.vert.co
            if abs(n.x) > 0.5:
                u = (co.y / sy + 0.5)
                if n.x < 0:
                    u = 1.0 - u
                v = (co.z / sz + 0.5)
            elif abs(n.y) > 0.5:
                u = (co.x / sx + 0.5)
                if n.y > 0:
                    u = 1.0 - u
                v = (co.z / sz + 0.5)
            else:
                u, v = (co.x / sx + 0.5), (co.y / sy + 0.5)
            lp[uv_l].uv = (u, v)
    obj = finish_obj(name, bm, mat, col, smooth=False)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def make_pillar(name, p_bot, p_top, thick_x, thick_y, mat, col):
    """Exact point-to-point automotive pillar hugging the greenhouse tumblehome with zero overhang."""
    v0, v1 = Vector(p_bot), Vector(p_top)
    d = v1 - v0
    ln = d.length
    if ln < 1e-4:
        return None
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(thick_x, thick_y, ln), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(0.012, thick_x * 0.22), segments=1, affect="EDGES")
    obj = finish_obj(name, bm, mat, col, smooth=False)
    obj.location = (v0 + v1) * 0.5
    obj.rotation_euler = d.normalized().to_track_quat("Z", "Y").to_euler()
    return obj


def make_cyl(name, loc, r, depth, mat, col, segs=16, rot=(0, 0, 0), r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r, radius2=(r if r2 is None else r2), depth=depth)
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_l].uv = (co.x / (2 * r) + 0.5, co.y / (2 * r) + 0.5)
    obj = finish_obj(name, bm, mat, col, smooth=True)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def add_sculpted_wheel(name, wx, wy, radius, width, m_tire, m_rim, m_chrome, m_well, col, is_retro_dish=False):
    """
    Sculpted tire + recessed dark wheel well arch + metallic rim/hubcap resting dead flat at Z = 0!
    Places all rotating parts (Tire, Rim, Dish/Cap, Spokes/Lugs) cleanly under a centered wheel pivot
    (Wheel_FL/FR/RL/RR) at (wx, wy, radius) so Godot 4 spins all 4 wheels smoothly with zero wobble!
    """
    objs = []
    sgn = 1.0 if wy > 0 else -1.0
    # Dark inner wheel well liner stays stationary on the chassis!
    objs.append(make_cyl(f"{name}_Well", (wx, wy - sgn * 0.08, radius + 0.02), radius * 1.12, 0.22, m_well, col, segs=14, rot=(math.pi * 0.5, 0, 0)))

    # Rotating wheel pivot centered at exact axle center (wx, wy, radius)!
    wtag = ("F" if wx < 0 else "R") + ("L" if wy < 0 else "R")
    pivot = bpy.data.objects.new(f"Wheel_{wtag}", None)
    col.objects.link(pivot)
    pivot.location = (wx, wy, radius)
    objs.append(pivot)

    wheel_parts = []
    # Rounded rubber tire centered at local (0, 0, 0)
    bm = bmesh.new()
    segs = 18
    hw = width * 0.5
    rings_def = [
        (-hw,          radius * 0.84),
        (-hw * 0.78,   radius),
        ( hw * 0.78,   radius),
        ( hw,          radius * 0.84),
        ( hw * 0.88,   radius * 0.60),
        (-hw * 0.88,   radius * 0.60),
    ]
    vrings = []
    for y_off, rad in rings_def:
        vrings.append([bm.verts.new((math.cos(a) * rad, y_off, math.sin(a) * rad)) for a in [(k / float(segs)) * 6.283185 for k in range(segs)]])
    for ri in range(len(vrings)):
        rn = (ri + 1) % len(vrings)
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((vrings[ri][k], vrings[rn][k], vrings[rn][kn], vrings[ri][kn]))
    wheel_parts.append(finish_obj(f"{name}_Tire", bm, m_tire, col, smooth=True))
    # Metallic Wheel Rim / Retro Dish Hubcap
    wheel_parts.append(make_cyl(f"{name}_Rim", (0.0, sgn * (hw * 0.42), 0.0), radius * 0.62, width * 0.46, m_rim, col, segs=16, rot=(math.pi * 0.5, 0, 0)))
    if is_retro_dish:
        # Classic Suzuki Lapin domed chrome center dish cap + 4 dark lug accents so wheel spin reads clearly!
        wheel_parts.append(make_cyl(f"{name}_Dish", (0.0, sgn * (hw * 0.72), 0.0), radius * 0.38, 0.05, m_chrome, col, segs=16, rot=(math.pi * 0.5, 0, 0), r2=radius * 0.28))
        for li in range(4):
            ang = li * (math.pi * 0.5) + 0.35
            wheel_parts.append(make_box(
                f"{name}_Lug_{li}",
                (math.cos(ang) * radius * 0.46, sgn * (hw * 0.67), math.sin(ang) * radius * 0.46),
                (0.036, 0.024, 0.036), m_well, col, rot=(0, -ang, 0), bevel=0.004
            ))
    else:
        # 5-spoke / center cap Crown alloy hub
        wheel_parts.append(make_cyl(f"{name}_Cap", (0.0, sgn * (hw * 0.70), 0.0), radius * 0.20, 0.04, m_chrome, col, segs=12, rot=(math.pi * 0.5, 0, 0)))
        for sp in range(5):
            ang = sp * (2.0 * math.pi / 5.0)
            wheel_parts.append(make_box(
                f"{name}_Spk_{sp}",
                (math.cos(ang) * radius * 0.34, sgn * (hw * 0.66), math.sin(ang) * radius * 0.34),
                (radius * 0.46, 0.03, 0.048), m_chrome, col, rot=(0, -ang, 0), bevel=0.004
            ))
    for wp in wheel_parts:
        wp.parent = pivot
    return objs


def make_shared_mats():
    M = {}
    M["TIRE"]       = make_car_mat("Veh_RubberTire",  srgb(24, 25, 28),   rough=0.86, metal=0.0, spec=0.14)
    M["WELL"]       = make_car_mat("Veh_WheelWell",   srgb(14, 15, 18),   rough=0.95, metal=0.0, spec=0.05)
    M["TRIM_BLK"]   = make_car_mat("Veh_TrimBlack",   srgb(30, 33, 38),   rough=0.62, metal=0.08, spec=0.25)
    M["CHROME"]     = make_car_mat("Veh_Chrome",      srgb(212, 218, 226),rough=0.18, metal=0.88, spec=0.65)
    M["ALLOY"]      = make_car_mat("Veh_AlloySilver", srgb(186, 192, 200),rough=0.28, metal=0.72, spec=0.55)
    M["GLASS"]      = make_car_mat("Veh_CabinGlass",  img=os.path.join(TEX_DIR, "tex_car_glass.png"), rough=0.10, metal=0.12, spec=0.75)
    M["GRILLE"]     = make_car_mat("Veh_CrownGrille", img=os.path.join(TEX_DIR, "tex_crown_grille.png"), rough=0.28, metal=0.65, spec=0.55)
    M["HEADLAMP"]   = make_car_mat("Veh_Headlamp",    img=os.path.join(TEX_DIR, "tex_jp_headlamp.png"), rough=0.14, metal=0.10, emit=0.55)
    M["HEAD_ROUND"] = make_car_mat("Veh_RoundLamp",   srgb(252, 250, 236),rough=0.12, metal=0.08, emit=0.75)
    M["TAILLAMP"]   = make_car_mat("Veh_Taillamp",    img=os.path.join(TEX_DIR, "tex_jp_taillamp.png"), rough=0.18, metal=0.06, emit=0.65)
    M["PLATE_W"]    = make_car_mat("Veh_PlateWhite",  img=os.path.join(TEX_DIR, "tex_plate_white.png"), rough=0.45, metal=0.05)
    M["PLATE_G"]    = make_car_mat("Veh_PlateGreen",  img=os.path.join(TEX_DIR, "tex_plate_green.png"), rough=0.45, metal=0.05)
    M["PLATE_Y"]    = make_car_mat("Veh_PlateYellow", img=os.path.join(TEX_DIR, "tex_plate_yellow.png"), rough=0.45, metal=0.05)
    M["TAXI_STR"]   = make_car_mat("Veh_TaxiStripe",  img=os.path.join(TEX_DIR, "tex_taxi_stripe.png"), rough=0.38, metal=0.10)
    M["ANDON"]      = make_car_mat("Veh_TaxiAndon",   srgb(255, 224, 112),rough=0.22, metal=0.0, emit=1.65)
    M["VACANT"]     = make_car_mat("Veh_TaxiVacant",  srgb(245, 58, 44),  rough=0.24, metal=0.0, emit=1.80)

    # Cohesive Tokyo Bus Guide vehicle body paints (clean satin automotive finish — ZERO muddy grunge!)
    M["LAPIN_SAGE"] = make_car_mat("Veh_LapinSage",   srgb(154, 178, 166),rough=0.28, metal=0.18, spec=0.52)
    M["LAPIN_ROOF"] = make_car_mat("Veh_LapinCream",  srgb(236, 230, 214),rough=0.32, metal=0.06, spec=0.42)
    M["TAXI_NAVY"]  = make_car_mat("Veh_TaxiBlack",   srgb(24, 34, 44),   rough=0.24, metal=0.30, spec=0.58)
    M["CROWN_SILV"] = make_car_mat("Veh_CrownSilver", srgb(188, 196, 206),rough=0.24, metal=0.58, spec=0.62)
    return M


# ---------------------------------------------------------------------------
# 3. VEHICLE 1: SUZUKI ALTO LAPIN (RETRO-CHIC JAPANESE KEI HATCHBACK, 3.39m!)
# ---------------------------------------------------------------------------

def build_jp_lapin(M, col, name="Veh_JP_Lapin"):
    """Sculpted Japanese Retro Kei-Car (Suzuki Alto Lapin proportions: L=3.39m, W=1.48m, H=1.51m, Front=-X)."""
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    objs = []

    # 1. Sculpted Lower Body Shell (X from -1.68 front nose to +1.68 rear hatch!)
    lower_st = [
        (-1.68, rounded_rect_profile(0.56, 0.62, 0.56, 0.24, 0.56, 0.72, 0.03)),
        (-1.58, rounded_rect_profile(0.68, 0.73, 0.67, 0.21, 0.64, 0.84, 0.03)),
        (-1.32, rounded_rect_profile(0.71, 0.74, 0.69, 0.20, 0.68, 0.90, 0.03)),
        (-0.88, rounded_rect_profile(0.71, 0.74, 0.70, 0.20, 0.70, 0.94, 0.02)),
        ( 0.82, rounded_rect_profile(0.71, 0.74, 0.70, 0.20, 0.70, 0.94, 0.02)),
        ( 1.48, rounded_rect_profile(0.70, 0.73, 0.68, 0.21, 0.68, 0.92, 0.03)),
        ( 1.66, rounded_rect_profile(0.62, 0.66, 0.60, 0.24, 0.62, 0.84, 0.04)),
    ]
    objs.append(loft_car_shell(f"{name}_LowerBody", lower_st, M["LAPIN_SAGE"], col))

    # 2. Sculpted Greenhouse & Iconic Two-Tone Cream Domed Roof Cap!
    cabin_st = [
        (-0.88, rounded_rect_profile(0.69, 0.68, 0.61, 0.90, 0.96, 1.00, 0.02)),
        (-0.62, rounded_rect_profile(0.68, 0.64, 0.56, 0.92, 1.18, 1.44, 0.04)),
        (-0.42, rounded_rect_profile(0.68, 0.64, 0.56, 0.92, 1.22, 1.49, 0.05)),
        ( 1.16, rounded_rect_profile(0.68, 0.64, 0.56, 0.92, 1.22, 1.49, 0.05)),
        ( 1.44, rounded_rect_profile(0.67, 0.64, 0.56, 0.90, 1.16, 1.43, 0.04)),
        ( 1.56, rounded_rect_profile(0.66, 0.64, 0.58, 0.88, 0.96, 1.02, 0.02)),
    ]
    objs.append(loft_car_shell(f"{name}_CabinGlass", cabin_st, M["GLASS"], col))

    # Cream Two-Tone Roof Cap + Sculpted A/B/C Pillars framing the glass!
    roof_st = [
        (-0.56, rounded_rect_profile(0.57, 0.57, 0.52, 1.41, 1.46, 1.50, 0.03)),
        (-0.34, rounded_rect_profile(0.59, 0.59, 0.54, 1.43, 1.49, 1.53, 0.04)),
        ( 1.18, rounded_rect_profile(0.59, 0.59, 0.54, 1.43, 1.49, 1.53, 0.04)),
        ( 1.40, rounded_rect_profile(0.56, 0.56, 0.50, 1.40, 1.45, 1.49, 0.03)),
    ]
    objs.append(loft_car_shell(f"{name}_RoofCream", roof_st, M["LAPIN_ROOF"], col))

    # Crisp Body-Colored Point-to-Point A/B/C Pillars hugging exact greenhouse tumblehome!
    for sgn in (-1.0, 1.0):
        objs.append(make_pillar(f"{name}_APil_{sgn:.0f}", (-0.86, sgn * 0.67, 0.92), (-0.58, sgn * 0.57, 1.43), 0.085, 0.065, M["LAPIN_SAGE"], col))
        objs.append(make_pillar(f"{name}_BPil_{sgn:.0f}", ( 0.14, sgn * 0.67, 0.92), ( 0.14, sgn * 0.57, 1.45), 0.100, 0.055, M["TRIM_BLK"], col))
        objs.append(make_pillar(f"{name}_CPil_{sgn:.0f}", ( 1.48, sgn * 0.66, 0.91), ( 1.24, sgn * 0.57, 1.44), 0.240, 0.075, M["LAPIN_SAGE"], col))
        # Side door mirror + stem (cream retro mirror cap!)
        objs.append(make_box(f"{name}_MirSt_{sgn:.0f}", (-0.66, sgn * 0.76, 0.96), (0.06, 0.12, 0.05), M["TRIM_BLK"], col, bevel=0.005))
        objs.append(make_box(f"{name}_MirCp_{sgn:.0f}", (-0.66, sgn * 0.84, 0.99), (0.10, 0.14, 0.11), M["LAPIN_ROOF"], col, bevel=0.02))
        # Chrome door handles (front & rear doors)
        for hx in (-0.02, 0.82):
            objs.append(make_box(f"{name}_Hdl_{sgn:.0f}_{hx:.1f}", (hx, sgn * 0.745, 0.82), (0.14, 0.03, 0.032), M["CHROME"], col, bevel=0.005))

    # 3. Sculpted Bumpers, Iconic Round Chrome-Ring Headlamps, Front Grille & Rear Taillamps!
    objs.append(make_box(f"{name}_BumpF", (-1.66, 0.0, 0.34), (0.18, 1.44, 0.24), M["LAPIN_SAGE"], col, bevel=0.04))
    objs.append(make_box(f"{name}_AirIn", (-1.74, 0.0, 0.29), (0.04, 0.86, 0.11), M["TRIM_BLK"], col, bevel=0.01))
    objs.append(make_box(f"{name}_BumpR", ( 1.66, 0.0, 0.34), (0.18, 1.44, 0.24), M["LAPIN_SAGE"], col, bevel=0.04))
    # Retro Chrome Grille Bar + Twin Round Headlamps w/ Chrome Bezels!
    objs.append(make_box(f"{name}_Grille", (-1.65, 0.0, 0.66), (0.08, 0.68, 0.13), M["CHROME"], col, bevel=0.02))
    objs.append(make_box(f"{name}_GrlIn",  (-1.68, 0.0, 0.66), (0.04, 0.60, 0.07), M["TRIM_BLK"], col, bevel=0.01))
    for sgn in (-1.0, 1.0):
        # Round chrome headlamp bezel + warm glowing lens!
        objs.append(make_cyl(f"{name}_HLRing_{sgn:.0f}", (-1.63, sgn * 0.50, 0.67), 0.125, 0.08, M["CHROME"], col, segs=16, rot=(0, math.pi * 0.5, 0)))
        objs.append(make_cyl(f"{name}_HLLens_{sgn:.0f}", (-1.66, sgn * 0.50, 0.67), 0.102, 0.04, M["HEAD_ROUND"], col, segs=16, rot=(0, math.pi * 0.5, 0)))
        # Retro square-rounded rear tail-light clusters!
        objs.append(make_box(f"{name}_TL_{sgn:.0f}", (1.65, sgn * 0.52, 0.66), (0.08, 0.24, 0.20), M["TAILLAMP"], col, bevel=0.02))

    # Yellow Japanese Kei-Car License Plates (front & rear!) + Windshield Wipers
    objs.append(make_box(f"{name}_PlateF", (-1.755, 0.0, 0.34), (0.02, 0.33, 0.16), M["PLATE_Y"], col, bevel=0.003))
    objs.append(make_box(f"{name}_PlateR", ( 1.755, 0.0, 0.36), (0.02, 0.33, 0.16), M["PLATE_Y"], col, bevel=0.003))
    for wy in (-0.24, 0.22):
        objs.append(make_box(f"{name}_Wip_{wy:.2f}", (-0.82, wy, 0.96), (0.02, 0.42, 0.022), M["TRIM_BLK"], col, rot=(0, 0.35, 0.12), bevel=0.002))

    # 4. Four Sculpted Wheels w/ Retro Chrome Dish Hubcaps (R = 0.275m, tires at Z = 0.0!)
    for wx in (-1.04, 1.04):
        for wy in (-0.67, 0.67):
            objs.extend(add_sculpted_wheel(f"{name}_W_{wx:.1f}_{wy:.1f}", wx, wy, 0.275, 0.165, M["TIRE"], M["LAPIN_ROOF"], M["CHROME"], M["WELL"], col, is_retro_dish=True))

    for o in objs:
        o.parent = root
    return root


# ---------------------------------------------------------------------------
# 4. VEHICLES 2 & 3: TOYOTA CROWN COMFORT TAXI & CIVILIAN SEDAN (4.60m 3-BOX!)
# ---------------------------------------------------------------------------

def build_jp_crown(M, col, name="Veh_JP_Taxi_Crown", is_taxi=True):
    """
    Sculpted 3-Box Japanese Executive Sedan (Toyota Crown Comfort / Crown Royal proportions:
    L = 4.62m, W = 1.72m, H = 1.50m, Front = -X).
    When is_taxi=True: midnight-navy taxi livery, checkered yellow/white waist stripe,
    FENDER-MOUNTED chrome mirrors, illuminated roof 'andon' lantern, red '空車' sign & green plates!
    """
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    objs = []
    m_body = M["TAXI_NAVY"] if is_taxi else M["CROWN_SILV"]
    m_plate = M["PLATE_G"] if is_taxi else M["PLATE_W"]

    # 1. Sculpted 3-Box Sedan Lower Body (sloped hood -> long cabin -> classic rear trunk deck!)
    lower_st = [
        (-2.30, rounded_rect_profile(0.68, 0.74, 0.68, 0.24, 0.56, 0.74, 0.03)),
        (-2.16, rounded_rect_profile(0.79, 0.84, 0.78, 0.21, 0.66, 0.84, 0.03)),
        (-1.72, rounded_rect_profile(0.82, 0.86, 0.81, 0.20, 0.72, 0.91, 0.03)),
        (-0.98, rounded_rect_profile(0.82, 0.86, 0.82, 0.20, 0.74, 0.95, 0.02)),
        ( 1.15, rounded_rect_profile(0.82, 0.86, 0.82, 0.20, 0.74, 0.95, 0.02)),
        ( 1.58, rounded_rect_profile(0.81, 0.85, 0.80, 0.21, 0.74, 0.94, 0.03)),
        ( 2.16, rounded_rect_profile(0.78, 0.82, 0.76, 0.23, 0.72, 0.90, 0.03)),
        ( 2.28, rounded_rect_profile(0.68, 0.72, 0.66, 0.26, 0.64, 0.82, 0.04)),
    ]
    objs.append(loft_car_shell(f"{name}_LowerBody", lower_st, m_body, col))

    # 2. Classic Formal 3-Box Greenhouse (sloped windshield, upright airy taxi roof, formal C-pillar!)
    cabin_st = [
        (-0.98, rounded_rect_profile(0.78, 0.77, 0.70, 0.92, 0.98, 1.02, 0.02)),
        (-0.56, rounded_rect_profile(0.77, 0.72, 0.62, 0.93, 1.22, 1.46, 0.04)),
        (-0.34, rounded_rect_profile(0.77, 0.72, 0.62, 0.93, 1.24, 1.50, 0.05)),
        ( 0.84, rounded_rect_profile(0.77, 0.72, 0.62, 0.93, 1.24, 1.50, 0.05)),
        ( 1.14, rounded_rect_profile(0.77, 0.72, 0.63, 0.93, 1.20, 1.44, 0.04)),
        ( 1.52, rounded_rect_profile(0.78, 0.76, 0.69, 0.92, 0.98, 1.02, 0.02)),
    ]
    objs.append(loft_car_shell(f"{name}_CabinGlass", cabin_st, M["GLASS"], col))

    # Sculpted Sedan Roof Panel
    roof_st = [
        (-0.52, rounded_rect_profile(0.62, 0.62, 0.56, 1.43, 1.48, 1.51, 0.03)),
        (-0.28, rounded_rect_profile(0.65, 0.65, 0.59, 1.45, 1.50, 1.54, 0.04)),
        ( 0.86, rounded_rect_profile(0.65, 0.65, 0.59, 1.45, 1.50, 1.54, 0.04)),
        ( 1.12, rounded_rect_profile(0.62, 0.62, 0.56, 1.42, 1.47, 1.50, 0.03)),
    ]
    objs.append(loft_car_shell(f"{name}_Roof", roof_st, m_body, col))

    # Formal Point-to-Point A/B/C Pillars hugging exact sedan greenhouse tumblehome!
    for sgn in (-1.0, 1.0):
        objs.append(make_pillar(f"{name}_APil_{sgn:.0f}", (-0.94, sgn * 0.76, 0.94), (-0.52, sgn * 0.62, 1.45), 0.085, 0.068, m_body, col))
        objs.append(make_pillar(f"{name}_BPil_{sgn:.0f}", ( 0.16, sgn * 0.76, 0.94), ( 0.16, sgn * 0.63, 1.47), 0.110, 0.055, M["TRIM_BLK"], col))
        objs.append(make_pillar(f"{name}_CPil_{sgn:.0f}", ( 1.44, sgn * 0.76, 0.94), ( 0.98, sgn * 0.62, 1.45), 0.240, 0.075, m_body, col))
        # Crisp Chrome Side Beltline Molding (classic Crown signature!)
        objs.append(make_box(f"{name}_Belt_{sgn:.0f}", (0.18, sgn * 0.79, 0.94), (2.42, 0.03, 0.032), M["CHROME"], col, bevel=0.004))
        for hx in (-0.06, 0.78):
            objs.append(make_box(f"{name}_Hdl_{sgn:.0f}_{hx:.1f}", (hx, sgn * 0.865, 0.83), (0.16, 0.03, 0.035), M["CHROME"], col, bevel=0.005))

        if is_taxi:
            # ICONIC JAPANESE TAXI FENDER-MOUNTED MIRRORS (on front fenders ahead of A-pillar!)
            objs.append(make_cyl(f"{name}_FMirSt_{sgn:.0f}", (-1.62, sgn * 0.74, 0.97), 0.016, 0.16, M["CHROME"], col, segs=8))
            objs.append(make_box(f"{name}_FMirHd_{sgn:.0f}", (-1.62, sgn * 0.79, 1.07), (0.08, 0.15, 0.10), M["CHROME"], col, bevel=0.016))
            # Checkered Yellow/White Nagoya Taxi Side Waist Stripe!
            objs.append(make_box(f"{name}_Stripe_{sgn:.0f}", (-0.02, sgn * 0.862, 0.66), (4.05, 0.018, 0.14), M["TAXI_STR"], col, bevel=0.002))
        else:
            # Modern Crown door-mounted side mirrors
            objs.append(make_box(f"{name}_MirSt_{sgn:.0f}", (-0.64, sgn * 0.86, 0.98), (0.07, 0.12, 0.05), M["TRIM_BLK"], col, bevel=0.005))
            objs.append(make_box(f"{name}_MirCp_{sgn:.0f}", (-0.64, sgn * 0.95, 1.01), (0.11, 0.16, 0.11), m_body, col, bevel=0.02))

    # 3. Sculpted Bumpers, Iconic Crown Slatted Chrome Grille, Multi-Reflector Headlamps & Wraparound Taillamps!
    objs.append(make_box(f"{name}_BumpF", (-2.28, 0.0, 0.34), (0.24, 1.68, 0.24), m_body, col, bevel=0.04))
    objs.append(make_box(f"{name}_BumpFCh", (-2.38, 0.0, 0.43), (0.04, 1.66, 0.035), M["CHROME"], col, bevel=0.005))
    objs.append(make_box(f"{name}_AirIn", (-2.39, 0.0, 0.28), (0.04, 1.02, 0.10), M["TRIM_BLK"], col, bevel=0.01))
    objs.append(make_box(f"{name}_BumpR", ( 2.26, 0.0, 0.36), (0.24, 1.68, 0.24), m_body, col, bevel=0.04))
    objs.append(make_box(f"{name}_BumpRCh", ( 2.36, 0.0, 0.45), (0.04, 1.66, 0.035), M["CHROME"], col, bevel=0.005))

    # Mapped Crown Chrome Slatted Radiator Grille!
    objs.append(make_box(f"{name}_Grille", (-2.28, 0.0, 0.67), (0.08, 0.78, 0.22), M["GRILLE"], col, bevel=0.012))
    for sgn in (-1.0, 1.0):
        # Rectangular multi-reflector headlamps + amber turn corners!
        objs.append(make_box(f"{name}_HL_{sgn:.0f}", (-2.26, sgn * 0.60, 0.67), (0.10, 0.38, 0.20), M["HEADLAMP"], col, bevel=0.015))
        # Wide horizontal Crown rear tail-light clusters!
        objs.append(make_box(f"{name}_TL_{sgn:.0f}", ( 2.24, sgn * 0.56, 0.70), (0.10, 0.48, 0.20), M["TAILLAMP"], col, bevel=0.015))
    # Rear chrome trunk garnish bar
    objs.append(make_box(f"{name}_TrunkCh", (2.28, 0.0, 0.72), (0.05, 0.64, 0.05), M["CHROME"], col, bevel=0.005))

    # Japanese License Plates (Green Commercial on Taxi, White Private on Civilian Crown!)
    objs.append(make_box(f"{name}_PlateF", (-2.405, 0.0, 0.33), (0.02, 0.34, 0.16), m_plate, col, bevel=0.003))
    objs.append(make_box(f"{name}_PlateR", ( 2.385, 0.0, 0.61), (0.02, 0.34, 0.16), m_plate, col, bevel=0.003))
    for wy in (-0.28, 0.26):
        objs.append(make_box(f"{name}_Wip_{wy:.2f}", (-0.94, wy, 0.98), (0.02, 0.48, 0.022), M["TRIM_BLK"], col, rot=(0, 0.48, 0.12), bevel=0.002))

    # Iconic Glowing Roof Taxi Lantern ('Andon') + Dashboard Red '空車' (Vacant) Indicator!
    if is_taxi:
        objs.append(make_box(f"{name}_AndonBase", (0.05, 0.0, 1.545), (0.28, 0.44, 0.05), M["TRIM_BLK"], col, bevel=0.008))
        objs.append(make_box(f"{name}_AndonGlow", (0.05, 0.0, 1.635), (0.22, 0.38, 0.15), M["ANDON"], col, bevel=0.032))
        objs.append(make_box(f"{name}_VacantSign", (-0.86, 0.42, 1.03), (0.04, 0.22, 0.09), M["VACANT"], col, bevel=0.005))

    # 4. Four Sculpted Sedan Wheels w/ 5-Spoke Alloy Rims (R = 0.315m, tires at Z = 0.0!)
    for wx in (-1.38, 1.34):
        for wy in (-0.78, 0.78):
            objs.extend(add_sculpted_wheel(f"{name}_W_{wx:.1f}_{wy:.1f}", wx, wy, 0.315, 0.195, M["TIRE"], M["ALLOY"], M["CHROME"], M["WELL"], col, is_retro_dish=False))

    for o in objs:
        o.parent = root
    return root


# ---------------------------------------------------------------------------
# 5. EXPORT ALL 3 STANDALONE GLBs + CYCLES SHOWROOM QA LINEUP!
# ---------------------------------------------------------------------------

if not IN_BLENDER:
    generate_vehicle_textures()
    print("Generated all sculpted Japanese vehicle textures cleanly!")
    sys.exit(0)

exports = [
    ("veh_jp_lapin_3ds",       lambda M, c: build_jp_lapin(M, c, "Veh_JP_Lapin")),
    ("veh_jp_taxi_crown_3ds",  lambda M, c: build_jp_crown(M, c, "Veh_JP_Taxi_Crown", is_taxi=True)),
    ("veh_jp_crown_sedan_3ds", lambda M, c: build_jp_crown(M, c, "Veh_JP_Crown_Sedan", is_taxi=False)),
]

for fname, builder in exports:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    col = bpy.data.collections.new(fname)
    sc.collection.children.link(col)
    M = make_shared_mats()
    builder(M, col)
    bpy.ops.object.select_all(action="SELECT")
    glb = os.path.join(OUT_DIR, f"{fname}.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_apply=False)
    tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in sc.objects if o.type == "MESH")
    print(f"Exported {glb} ({os.path.getsize(glb)/1024:.1f} KB, {tris} tris)")

# --- SHOWROOM LINEUP QA RENDER (ALL 3 SCULPTED VEHICLES SIDE BY SIDE UNDER REAL DAYLIGHT SKY!) ---
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = bpy.data.collections.new("VehicleLineup")
sc.collection.children.link(col)
M = make_shared_mats()

r1 = build_jp_lapin(M, col, "Show_Lapin")
r1.location = (0.0, -3.1, 0.0)
r1.rotation_euler = (0, 0, math.radians(18))

r2 = build_jp_crown(M, col, "Show_Taxi", is_taxi=True)
r2.location = (0.0, 0.0, 0.0)
r2.rotation_euler = (0, 0, math.radians(18))

r3 = build_jp_crown(M, col, "Show_Crown", is_taxi=False)
r3.location = (0.0, 3.2, 0.0)
r3.rotation_euler = (0, 0, math.radians(18))

# Clean asphalt showroom floor
m_flr = make_car_mat("Show_Asphalt", srgb(76, 80, 86), rough=0.88, metal=0.0, spec=0.12)
make_box("Show_Ground", (0, 0, -0.05), (40.0, 40.0, 0.10), m_flr, col, bevel=0.0)

# Save master editable .blend with all 3 sculpted vehicles!
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "vehicles_jp_3ds_master.blend"))

# Natural sky + crisp studio sun
world = bpy.data.worlds.new("ShowSky")
sc.world = world
world.use_nodes = True
wt = world.node_tree
wt.nodes.clear()
w_out = wt.nodes.new("ShaderNodeOutputWorld")
w_bg  = wt.nodes.new("ShaderNodeBackground")
w_env = wt.nodes.new("ShaderNodeTexEnvironment")
cs_names = [i.identifier for i in bpy.data.images.new("_tmp", 1, 1).colorspace_settings.bl_rna.properties["name"].enum_items]
im = bpy.data.images.load(HDRI_DAY, check_existing=True)
im.colorspace_settings.name = "Linear Rec.709" if "Linear Rec.709" in cs_names else "Linear"
w_env.image = im
wt.links.new(w_env.outputs["Color"], w_bg.inputs["Color"])
w_bg.inputs["Strength"].default_value = 1.15
wt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

sd = bpy.data.lights.new("Sun_Show", type="SUN")
sd.energy = 3.2
sd.color = (1.0, 0.96, 0.90)
so = bpy.data.objects.new("Sun_Show", sd)
sc.collection.objects.link(so)
so.rotation_euler = (math.radians(48), math.radians(10), math.radians(-35))

cd = bpy.data.cameras.new("Cam_Show")
co = bpy.data.objects.new("Cam_Show", cd)
sc.collection.objects.link(co)
sc.camera = co
co.location = Vector((-9.4, -4.8, 2.7))
co.rotation_euler = (Vector((0.2, 0.0, 0.72)) - co.location).to_track_quat("-Z", "Y").to_euler()
cd.lens = 38.0

sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 40
sc.cycles.use_denoising = True
sc.render.resolution_x = 1280
sc.render.resolution_y = 720
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
sc.render.filepath = os.path.join(RENDERS, "render_jp_vehicles_lineup.png")
bpy.ops.render.render(write_still=True)
print("ALL 3 SCULPTED JAPANESE VEHICLES BUILT & QA-RENDERED!")
