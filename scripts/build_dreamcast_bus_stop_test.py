#!/usr/bin/env python3
"""
Dreamcast / Shenmue (Yokosuka Daylight) Style Prototype Diorama
===============================================================
1 Hero Japanese Showa Corner Shop-House (桜ヶ丘商店) + 1 Hero Bus Stop (桜ヶ丘 市バス)
built in authentic SEGA AM2 Dreamcast (PowerVR2, 1999) bright-daylight style:
  - Pure baked-detail diffuse textures (ZERO normal/roughness/plastic PBR sheen)
  - Smooth Gouraud shading + baked COLOR_0 Vertex Color AO (airy bright shadows!)
  - Crisp low-mid poly architectural silhouettes (~5k-8k tris total)
  - Bright Yokosuka late-morning sun & pale-cerulean sky (Shenmue look, NOT dark!)

Outputs:
  - assets/scene_dreamcast_test/scene_dreamcast_test.glb
  - assets/scene_dreamcast_test/scene_dreamcast_test.blend
  - renders/render_dc_street_shenmue.png
  - renders/render_dc_34_diorama.png
  - renders/render_dc_closeup_busstop.png
"""

import math
import os
import bmesh
import bpy
from mathutils import Vector, Euler

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
TEX_DIR = os.path.join(REPO, "assets", "scene_dreamcast_test", "textures")
PILOT_TEX = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures")
OUT_DIR = os.path.join(REPO, "assets", "scene_dreamcast_test")
REND_DIR = os.path.join(REPO, "renders")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REND_DIR, exist_ok=True)


def T(fn):
    return os.path.join(TEX_DIR, fn)


def load_img(path, colorspace="sRGB"):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = colorspace
    try:
        im.pack()
    except Exception:
        pass
    return im


def srgb(r, g, b):
    """Convert sRGB (0-1) to Blender Linear RGB so solid colors match painted textures accurately."""
    return (r ** 2.2, g ** 2.2, b ** 2.2)


def make_dc_mat(name, diff_path=None, color=(0.8, 0.8, 0.8), rough=0.92, spec=0.10,
                metallic=0.0, alpha_clip=False, alpha_val=1.0, double_sided=False, use_vcol=True,
                tint=(1.0, 1.0, 1.0), emit_val=0.0):
    """Authentic Dreamcast PowerVR2 diffuse + vertex-color material (ZERO plastic PBR sheen!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if alpha_val < 0.999:
        bsdf.inputs["Alpha"].default_value = alpha_val
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    src_sock = None
    tex_node = None
    if diff_path and os.path.exists(diff_path):
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = load_img(diff_path, "sRGB")
        src_sock = tex_node.outputs["Color"]
        if tint != (1.0, 1.0, 1.0):
            mt = nt.nodes.new("ShaderNodeMix")
            mt.data_type = "RGBA"
            mt.blend_type = "MULTIPLY"
            mt.inputs["Factor"].default_value = 1.0
            mt.inputs["B"].default_value = (*tint, 1.0)
            nt.links.new(src_sock, mt.inputs["A"])
            src_sock = mt.outputs["Result"]
        if alpha_clip:
            nt.links.new(tex_node.outputs["Alpha"], bsdf.inputs["Alpha"])
            if hasattr(mat, "blend_method"):
                mat.blend_method = "CLIP"
            if hasattr(mat, "alpha_threshold"):
                mat.alpha_threshold = 0.42
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs["Color"].default_value = (*color, 1.0)
        src_sock = rgb.outputs["Color"]

    if use_vcol:
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        mv = nt.nodes.new("ShaderNodeMix")
        mv.data_type = "RGBA"
        mv.blend_type = "MULTIPLY"
        mv.inputs["Factor"].default_value = 1.0
        nt.links.new(src_sock, mv.inputs["A"])
        nt.links.new(vc.outputs["Color"], mv.inputs["B"])
        nt.links.new(mv.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(src_sock, bsdf.inputs["Base Color"])

    if emit_val > 0.0:
        if tex_node is not None:
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
        else:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_val

    if double_sided and hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def get_vcol(bm):
    cl = bm.loops.layers.color.get("Col")
    return cl if cl is not None else bm.loops.layers.color.new("Col")


def bake_vcol_ao(bm, z_lo, z_hi, bot=(0.76, 0.75, 0.73), top=(1.0, 1.0, 1.0)):
    """Airy bright-daylight Shenmue vertex AO (softly grounded bases, NEVER dark/muddy)."""
    cl = get_vcol(bm)
    span = max(0.05, z_hi - z_lo)
    for f in bm.faces:
        n = f.normal
        # Gentle upward-facing sky boost, soft underside shade
        face_mul = 0.86 if n.z < -0.4 else (1.0 if n.z > 0.4 else 0.96)
        for lp in f.loops:
            t = max(0.0, min(1.0, (lp.vert.co.z - z_lo) / span))
            t = t ** 0.65
            r = (bot[0] * (1 - t) + top[0] * t) * face_mul
            g = (bot[1] * (1 - t) + top[1] * t) * face_mul
            b = (bot[2] * (1 - t) + top[2] * t) * face_mul
            lp[cl] = (min(1.0, r), min(1.0, g), min(1.0, b), 1.0)


def finish(name, bm, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False,
           vcol_z=None, bot=(0.76, 0.75, 0.73), top=(1.0, 1.0, 1.0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if vcol_z is not None:
        bake_vcol_ao(bm, vcol_z[0], vcol_z[1], bot=bot, top=top)
    else:
        cl = get_vcol(bm)
        for f in bm.faces:
            for lp in f.loops:
                lp[cl] = (1.0, 1.0, 1.0, 1.0)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def box(name, loc, size, mat, col, rot=(0, 0, 0), uv_tile=2.2, bevel=0.0,
        vcol=True, bot=(0.76, 0.75, 0.73), top=(1.0, 1.0, 1.0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES")
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        for lp in f.loops:
            co = lp.vert.co
            if abs(n.x) > 0.5:
                u, v = co.y / uv_tile, co.z / uv_tile
            elif abs(n.y) > 0.5:
                u, v = co.x / uv_tile, co.z / uv_tile
            else:
                u, v = co.x / uv_tile, co.y / uv_tile
            lp[uv_l].uv = (u, v)
    vz = (-size[2] * 0.5, size[2] * 0.5) if vcol else None
    return finish(name, bm, mat, col, loc=loc, rot=rot, vcol_z=vz, bot=bot, top=top)


def cyl(name, loc, r1, depth, mat, col, segs=12, rot=(0, 0, 0), r2=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r1, radius2=(r1 if r2 is None else r2), depth=depth)
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            ang = math.atan2(co.y, co.x) / (2.0 * math.pi) + 0.5
            lp[uv_l].uv = (ang, co.z / max(1e-4, depth) + 0.5)
    return finish(name, bm, mat, col, loc=loc, rot=rot, smooth=smooth,
                  vcol_z=(-depth * 0.5, depth * 0.5), bot=(0.82, 0.81, 0.80))


def quad_y(name, w, h, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), uv_rep=(1.0, 1.0), flip=False):
    """Vertical UV-mapped quad facing -Y (front)."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    hw, hh = w * 0.5, h * 0.5
    if not flip:
        vs = [bm.verts.new((-hw, 0, -hh)), bm.verts.new((hw, 0, -hh)),
              bm.verts.new((hw, 0, hh)), bm.verts.new((-hw, 0, hh))]
    else:
        vs = [bm.verts.new((hw, 0, -hh)), bm.verts.new((-hw, 0, -hh)),
              bm.verts.new((-hw, 0, hh)), bm.verts.new((hw, 0, hh))]
    f = bm.faces.new(vs)
    for lp, uv in zip(f.loops, [(0, 0), (uv_rep[0], 0), (uv_rep[0], uv_rep[1]), (0, uv_rep[1])]):
        lp[uv_l].uv = uv
    return finish(name, bm, mat, col, loc=loc, rot=rot)


def disc_y(name, radius, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), segs=20, flip=False):
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    vc = bm.verts.new((0, 0, 0))
    ring = [bm.verts.new((math.cos(a) * radius, 0.0, math.sin(a) * radius))
            for a in [(k / float(segs)) * 2.0 * math.pi for k in range(segs)]]
    for k in range(segs):
        kn = (k + 1) % segs
        f = bm.faces.new((vc, ring[k], ring[kn]) if not flip else (vc, ring[kn], ring[k]))
        for lp in f.loops:
            u = 0.5 + lp.vert.co.x / (2.0 * radius)
            if flip:
                u = 1.0 - u
            v = 0.5 + lp.vert.co.z / (2.0 * radius)
            lp[uv_l].uv = (u, v)
    return finish(name, bm, mat, col, loc=loc, rot=rot)


def tube(name, p0, p1, r, mat, col, segs=6):
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 1e-4:
        return None
    rot = d.normalized().to_track_quat("Z", "Y").to_euler()
    return cyl(name, (v0 + v1) * 0.5, r, d.length, mat, col, segs=segs, rot=rot)


def build_materials():
    M = {}
    M["ASPHALT"]   = make_dc_mat("DC_AsphaltDay",    T("dc_asphalt_day.png"),     rough=0.95, spec=0.06)
    M["SIDEWALK"]  = make_dc_mat("DC_SidewalkDay",   T("dc_sidewalk_day.png"),    rough=0.94, spec=0.08)
    M["PLASTER"]   = make_dc_mat("DC_PlasterCream",  T("dc_plaster_cream.png"),   rough=0.94, spec=0.06)
    M["CEDAR"]     = make_dc_mat("DC_CedarClap",     T("dc_cedar_clapboard.png"), rough=0.90, spec=0.08)
    M["TIN"]       = make_dc_mat("DC_CorrugTin",     T("dc_corrugated_tin.png"),  rough=0.72, spec=0.18, metallic=0.16)
    M["KAWARA"]    = make_dc_mat("DC_KawaraRoof",    T("dc_kawara_roof.png"),     rough=0.80, spec=0.14)
    M["BLOCK"]     = make_dc_mat("DC_BlockWall",     T("dc_block_wall.png"),      rough=0.95, spec=0.06)
    M["WIN_2F"]    = make_dc_mat("DC_Window2FGlass", T("dc_window_2f_glass.png"), rough=0.22, spec=0.30, use_vcol=False)
    M["SHOP_1F"]   = make_dc_mat("DC_Shopfront1F",   T("dc_shopfront_1f.png"),    rough=0.24, spec=0.28, use_vcol=False)
    M["AWNING"]    = make_dc_mat("DC_AwningStripe",  T("dc_awning_stripe.png"),   rough=0.92, spec=0.05, double_sided=True)
    M["FASCIA"]    = make_dc_mat("DC_ShopFascia",    T("dc_shop_fascia.png"),     rough=0.78, spec=0.10, use_vcol=False)
    M["BUS_DISC"]  = make_dc_mat("DC_BusStopDisc",   T("dc_busstop_disc.png"),    rough=0.68, spec=0.14, use_vcol=False)
    M["BUS_TT"]    = make_dc_mat("DC_BusTimetable",  T("dc_busstop_timetable.png"), rough=0.65, spec=0.14, use_vcol=False)
    M["VEND"]      = make_dc_mat("DC_VendingFront",  T("dc_vending_front.png"),   rough=0.58, spec=0.18, use_vcol=False, emit_val=0.14)
    M["ADDR"]      = make_dc_mat("DC_AddressPlate",  T("dc_address_plate.png"),   rough=0.68, spec=0.12, use_vcol=False)
    M["LEAF"]      = make_dc_mat("DC_GardenLeaf",    os.path.join(PILOT_TEX, "tex_zelkova_alpha.png"),
                                 rough=0.86, spec=0.06, alpha_clip=True, double_sided=True,
                                 tint=(1.18, 1.24, 1.02))

    # Solid Dreamcast structural accents (true sRGB -> Linear conversion so reds/woods/navys look authentic!)
    M["WOOD_TRM"]  = make_dc_mat("DC_WoodTrim",      color=srgb(0.32, 0.24, 0.18), rough=0.90, spec=0.08)
    M["WOOD_LGT"]  = make_dc_mat("DC_WoodBench",     color=srgb(0.62, 0.46, 0.30), rough=0.88, spec=0.08)
    M["CONCRETE"]  = make_dc_mat("DC_ConcretePale",  color=srgb(0.74, 0.72, 0.68), rough=0.94, spec=0.06)
    M["GRANITE"]   = make_dc_mat("DC_GraniteCurb",   color=srgb(0.66, 0.65, 0.61), rough=0.92, spec=0.08)
    M["STEEL_DK"]  = make_dc_mat("DC_SteelDark",     color=srgb(0.24, 0.27, 0.30), rough=0.68, spec=0.16, metallic=0.18)
    M["STEEL_GRN"] = make_dc_mat("DC_ShelterSteel",  color=srgb(0.28, 0.38, 0.35), rough=0.68, spec=0.16, metallic=0.15)
    M["CANOPY_GL"] = make_dc_mat("DC_ShelterCanopy", color=srgb(0.66, 0.80, 0.76), rough=0.45, spec=0.20, double_sided=True)
    M["WINDBREAK"] = make_dc_mat("DC_ShelterGlass",  color=srgb(0.72, 0.84, 0.82), rough=0.18, spec=0.30, alpha_val=0.28, double_sided=True, use_vcol=False)
    M["RAIL_WHT"]  = make_dc_mat("DC_GuardrailWht",  color=srgb(0.86, 0.85, 0.81), rough=0.72, spec=0.10)
    M["POST_RED"]  = make_dc_mat("DC_PostboxRed",    color=srgb(0.68, 0.18, 0.15), rough=0.62, spec=0.16)
    M["TENJI"]     = make_dc_mat("DC_TenjiYellow",   color=srgb(0.84, 0.70, 0.22), rough=0.88, spec=0.06, use_vcol=False)
    M["PAINT_W"]   = make_dc_mat("DC_RoadPaintWht",  color=srgb(0.88, 0.87, 0.84), rough=0.90, spec=0.05, use_vcol=False)
    M["BUS_NAVY"]  = make_dc_mat("DC_BusPoleNavy",   color=srgb(0.18, 0.31, 0.48), rough=0.66, spec=0.14)
    M["AC_BODY"]   = make_dc_mat("DC_ACUnitBody",    color=srgb(0.82, 0.80, 0.76), rough=0.82, spec=0.10)
    M["POT_TERRA"] = make_dc_mat("DC_TerracottaPot", color=srgb(0.64, 0.34, 0.22), rough=0.92, spec=0.06)
    M["FLOWER_RD"] = make_dc_mat("DC_GeraniumRed",   color=srgb(0.74, 0.22, 0.22), rough=0.86, spec=0.06)
    M["CRATE_BLU"] = make_dc_mat("DC_CrateBlue",     color=srgb(0.26, 0.46, 0.62), rough=0.80, spec=0.10)
    M["POLE_YEL"]  = make_dc_mat("DC_WarnYellow",    color=srgb(0.86, 0.70, 0.18), rough=0.78, spec=0.08, use_vcol=False)
    M["WIRE"]      = make_dc_mat("DC_WireBlack",     color=srgb(0.14, 0.15, 0.16), rough=0.85, spec=0.05, use_vcol=False)
    M["VEND_SIDE"] = make_dc_mat("DC_VendBodyRed",   color=srgb(0.69, 0.19, 0.17), rough=0.68, spec=0.14)
    return M


def build_street_and_sidewalk(M, col):
    """Compact sun-bleached Yokosuka street + chamfered granite curb + concrete sidewalk."""
    # Asphalt road slab (Y = -6.0 .. -1.4)
    box("DC_RoadAsphalt", (0.0, -3.7, -0.10), (16.5, 4.8, 0.20), M["ASPHALT"], col, uv_tile=2.8, vcol=False)
    # Concrete drainage gutter (mizo) along curb
    box("DC_GutterStrip", (0.0, -1.42, 0.005), (16.5, 0.42, 0.02), M["CONCRETE"], col, uv_tile=1.5)
    # Storm drain iron grate right near the bus stop
    box("DC_DrainGrate", (-3.1, -1.42, 0.018), (0.65, 0.34, 0.015), M["STEEL_DK"], col)
    # Worn white road edge line + dashed bus-bay box
    box("DC_RoadEdgeLine", (0.0, -1.78, 0.010), (16.5, 0.14, 0.01), M["PAINT_W"], col, vcol=False)
    for bx in (-4.4, -2.6, -0.8, 1.0, 2.8, 4.6):
        box(f"DC_BusBayDash_{bx:.1f}", (bx, -3.85, 0.010), (1.05, 0.12, 0.01), M["PAINT_W"], col, vcol=False)

    # Individual chamfered granite curb blocks along Y = -1.20 (signature high-craft detail!)
    for i in range(16):
        cx = -7.5 + i * 1.0
        box(f"DC_Curb_{i}", (cx, -1.16, 0.08), (0.97, 0.18, 0.17), M["GRANITE"], col, bevel=0.02, bot=(0.82, 0.81, 0.78))

    # Concrete sidewalk & yard base (Y = -1.10 .. +8.4)
    box("DC_SidewalkSlab", (0.0, 0.55, 0.075), (16.5, 3.25, 0.15), M["SIDEWALK"], col, uv_tile=2.4, vcol=False)
    box("DC_YardConcrete", (0.0, 5.15, 0.070), (16.5, 6.20, 0.14), M["CONCRETE"], col, uv_tile=2.5, bot=(0.86, 0.85, 0.83))

    # Crisp yellow tactile tenji paving strip right at bus boarding area!
    for i in range(9):
        tx = -2.2 + i * 0.48
        box(f"DC_Tenji_{i}", (tx, -0.78, 0.158), (0.45, 0.34, 0.014), M["TENJI"], col, vcol=False)


def build_dreamcast_bus_stop(M, col):
    """Hero Japanese Showa Bus Stop (桜ヶ丘 / 市バス) right in front of the house."""
    # 1. Iconic Round Signpost (at X = -2.55, Y = -0.86)
    px, py = -2.55, -0.86
    # Weighted concrete base block (slightly beveled)
    box("DC_BusPoleBase", (px, py, 0.30), (0.38, 0.38, 0.32), M["CONCRETE"], col, bevel=0.02, bot=(0.74, 0.73, 0.70))
    # Navy & cream steel signpost (terminates cleanly at bottom rim of round sign disc!)
    cyl("DC_BusPoleLower", (px, py, 1.38), 0.036, 2.00, M["BUS_NAVY"], col, segs=10)
    # Top round bus stop sign housing + front & back discs (桜ヶ丘)
    cyl("DC_BusDiscRim", (px, py, 2.62), 0.255, 0.036, M["BUS_NAVY"], col, segs=20, rot=(math.pi * 0.5, 0, 0))
    disc_y("DC_BusDiscFront", 0.24, M["BUS_DISC"], col, loc=(px, py - 0.020, 2.62))
    disc_y("DC_BusDiscBack",  0.24, M["BUS_DISC"], col, loc=(px, py + 0.020, 2.62), flip=True)
    # Mid-pole glass timetable box (時刻表) with tiny rain hood!
    box("DC_BusTTCase", (px, py, 1.46), (0.34, 0.09, 0.52), M["BUS_NAVY"], col, bevel=0.01)
    box("DC_BusTTHood", (px, py - 0.02, 1.74), (0.38, 0.15, 0.03), M["STEEL_DK"], col)
    quad_y("DC_BusTTFront", 0.30, 0.46, M["BUS_TT"], col, loc=(px, py - 0.048, 1.46))
    quad_y("DC_BusTTBack",  0.30, 0.46, M["BUS_TT"], col, loc=(px, py + 0.048, 1.46), flip=True)

    # 2. Classic Showa Tubular-Steel & Curved Fiberglass Bus Shelter (X = -1.6 .. +1.8, Y = +0.25)
    sx, sy = 0.10, 0.42
    # 3 slim vertical rear steel columns + 2 angled roof struts
    for cx in (-1.55, 0.10, 1.75):
        cyl(f"DC_ShCol_{cx:.1f}", (cx, sy + 0.52, 1.32), 0.038, 2.34, M["STEEL_GRN"], col, segs=10)
        box(f"DC_ShFoot_{cx:.1f}", (cx, sy + 0.52, 0.18), (0.14, 0.14, 0.06), M["STEEL_DK"], col)
        # Cantilever roof bracket arm reaching forward over bench
        tube(f"DC_ShArm_{cx:.1f}", (cx, sy + 0.52, 2.42), (cx, sy - 0.72, 2.52), 0.026, M["STEEL_GRN"], col)
        tube(f"DC_ShBrace_{cx:.1f}", (cx, sy + 0.52, 2.02), (cx, sy - 0.24, 2.47), 0.020, M["STEEL_GRN"], col)

    # Horizontal roof purlins & back windbreak rail
    tube("DC_ShPurlinB", (-1.65, sy + 0.52, 2.42), (1.85, sy + 0.52, 2.42), 0.026, M["STEEL_GRN"], col)
    tube("DC_ShPurlinF", (-1.65, sy - 0.72, 2.52), (1.85, sy - 0.72, 2.52), 0.026, M["STEEL_GRN"], col)
    tube("DC_ShBackTop", (-1.55, sy + 0.52, 1.76), (1.75, sy + 0.52, 1.76), 0.022, M["STEEL_GRN"], col)
    tube("DC_ShBackBot", (-1.55, sy + 0.52, 0.45), (1.75, sy + 0.52, 0.45), 0.022, M["STEEL_GRN"], col)
    # Semi-transparent acrylic/glass back windbreak so the shopfront breathes cleanly behind the bench!
    box("DC_ShWindbreak", (sx, sy + 0.52, 1.11), (3.24, 0.015, 1.24), M["WINDBREAK"], col, vcol=False)

    # Gently arched corrugated fiberglass shelter canopy (8-segment smooth curve!)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    segs = 8
    hw = 1.88
    rows = []
    for k in range(segs + 1):
        u = k / float(segs)
        yy = (sy + 0.64) * (1.0 - u) + (sy - 0.84) * u
        zz = 2.43 + 0.14 * math.sin(u * math.pi) + 0.08 * u
        rows.append((bm.verts.new((-hw, yy, zz)), bm.verts.new((hw, yy, zz))))
    for k in range(segs):
        v0, v1 = rows[k]
        v2, v3 = rows[k + 1]
        f = bm.faces.new((v0, v1, v3, v2))
        for lp, uv in zip(f.loops, [(0, k/segs), (1, k/segs), (1, (k+1)/segs), (0, (k+1)/segs)]):
            lp[uv_l].uv = uv
    finish("DC_ShelterCanopy", bm, M["CANOPY_GL"], col, smooth=True, vcol_z=(2.40, 2.65), bot=(0.86, 0.90, 0.88))

    # 3. Classic Japanese Slatted Wood & Concrete-Leg Bus Stop Bench
    for lx in (-0.82, 0.98):
        box(f"DC_BenchLeg_{lx:.1f}", (lx, sy + 0.08, 0.34), (0.10, 0.42, 0.38), M["CONCRETE"], col, bevel=0.01)
    for dy in (-0.13, 0.0, 0.13):
        box(f"DC_BenchSeat_{dy:.2f}", (0.08, sy + 0.08 + dy, 0.55), (2.15, 0.10, 0.04), M["WOOD_LGT"], col, bevel=0.006)
    for dz in (0.76, 0.90):
        box(f"DC_BenchBack_{dz:.2f}", (0.08, sy + 0.32, dz), (2.15, 0.035, 0.10), M["WOOD_LGT"], col, bevel=0.006)
    for lx in (-0.82, 0.98):
        tube(f"DC_BenchPost_{lx:.1f}", (lx, sy + 0.28, 0.53), (lx, sy + 0.33, 0.96), 0.018, M["STEEL_DK"], col)

    # 4. White Tubular Steel Pedestrian Curb Guardrail (right of bus stop bay, X = +2.7 .. +6.4)
    gy = -0.96
    for gx in (2.8, 4.6, 6.4):
        cyl(f"DC_GuardPost_{gx:.1f}", (gx, gy, 0.54), 0.030, 0.78, M["RAIL_WHT"], col, segs=10)
    tube("DC_GuardTop", (2.78, gy, 0.90), (6.42, gy, 0.90), 0.028, M["RAIL_WHT"], col, segs=10)
    tube("DC_GuardMid", (2.78, gy, 0.56), (6.42, gy, 0.56), 0.020, M["RAIL_WHT"], col, segs=8)

    # 5. Classic Japanese Red Cylindrical Postbox (丸型ポスト) near corner of shop/bus stop!
    rx, ry = -3.75, -0.45
    cyl("DC_PostPedestal", (rx, ry, 0.34), 0.19, 0.38, M["CONCRETE"], col, segs=12)
    cyl("DC_PostShaft",    (rx, ry, 0.80), 0.11, 0.58, M["POST_RED"], col, segs=14)
    cyl("DC_PostBody",     (rx, ry, 1.24), 0.21, 0.56, M["POST_RED"], col, segs=16)
    cyl("DC_PostCap",      (rx, ry, 1.56), 0.23, 0.08, M["POST_RED"], col, segs=16, r2=0.14)
    box("DC_PostSlot",     (rx, ry - 0.21, 1.38), (0.18, 0.04, 0.05), M["STEEL_DK"], col)


def build_garden_shrub(M, col, loc, scale=1.0, seed=1):
    """Sunlit Dreamcast alpha-cutout Japanese garden foliage shrub peeking over block wall."""
    import random
    rng = random.Random(seed)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    cl = get_vcol(bm)
    for i in range(18):
        ang = rng.uniform(0, 6.28)
        rad = rng.uniform(0.08, 0.72) * scale
        cz = rng.uniform(0.15, 1.15) * scale
        cx = math.cos(ang) * rad
        cy = math.sin(ang) * rad
        sz = rng.uniform(0.55, 0.88) * scale
        rx = rng.uniform(-0.55, 0.55)
        ry = rng.uniform(-0.55, 0.55)
        rz = rng.uniform(0, 6.28)
        rot = Euler((rx, ry, rz)).to_matrix()
        # Slightly curved 2-quad leaf card for fuller volume
        pts = [Vector((-sz*0.5, 0, -sz*0.5)), Vector((sz*0.5, 0, -sz*0.5)),
               Vector((sz*0.5, 0.08*sz, sz*0.5)), Vector((-sz*0.5, 0.08*sz, sz*0.5))]
        vs = [bm.verts.new(Vector((cx, cy, cz)) + rot @ p) for p in pts]
        f = bm.faces.new(vs)
        # Brighter warm sun on top leaves, cooler shade inside
        sh = 0.76 + 0.24 * max(0.0, min(1.0, cz / (1.15 * scale)))
        for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            lp[uv_l].uv = uv
            lp[cl] = (sh * 0.96, sh * 1.0, sh * 0.92, 1.0)
    finish(f"DC_GardenShrub_{seed}", bm, M["LEAF"], col, loc=loc)


def build_dreamcast_showa_house(M, col):
    """
    1 Hero Asymmetrical Showa Corner Shop-House (桜ヶ丘商店) behind the bus stop!
    Y front = +2.10, width = 7.4 m (main house) + 2.1 m corrugated tin lean-to + 3.2 m block wall yard.
    """
    # --- A. 1F MAIN SHOP BODY (Plaster + Exposed Dark Timber Corner Posts) ---
    # Main 1F volume: X = -3.4 .. +3.2 (w=6.6), Y = 2.25 .. 7.45 (d=5.2), Z = 0.15 .. 3.15 (h=3.0)
    box("DC_House1F_Plaster", (-0.10, 4.85, 1.65), (6.60, 5.20, 3.00), M["PLASTER"], col, uv_tile=2.6, bot=(0.80, 0.78, 0.75))
    # Concrete stone foundation plinth (kiso)
    box("DC_House1F_Plinth", (-0.10, 4.85, 0.27), (6.72, 5.32, 0.26), M["CONCRETE"], col, bevel=0.015)
    # Exposed dark timber corner posts (hashira) & horizontal mid-belt beam (nageshi)
    for hx in (-3.38, 3.18):
        for hy in (2.25, 7.45):
            box(f"DC_Post1F_{hx:.1f}_{hy:.1f}", (hx, hy, 1.65), (0.18, 0.18, 3.00), M["WOOD_TRM"], col)
    box("DC_BeltBeam_F", (-0.10, 2.22, 3.12), (6.80, 0.16, 0.16), M["WOOD_TRM"], col)

    # --- B. 1F RECESSED SHOPFRONT (STRICTLY IN FRONT OF Y=2.25 -> ZERO OCCLUSION!) ---
    # Shopfront spans X = -2.95 .. +1.15 (width 4.10 m)
    sf_x = -0.90
    box("DC_ShopStep", (sf_x, 2.02, 0.20), (4.30, 0.48, 0.10), M["GRANITE"], col, bevel=0.015)
    # Recessed sliding glass doors & shop interior panel at Y = 2.21 (front of wall is 2.25!)
    quad_y("DC_ShopGlass1F", 4.00, 2.24, M["SHOP_1F"], col, loc=(sf_x, 2.21, 1.38))
    # Heavy 3D timber shopfront surround projecting OUTWARD to Y = 1.98 for genuine Dreamcast depth!
    box("DC_ShopJambL", (sf_x - 2.04, 2.12, 1.38), (0.14, 0.28, 2.34), M["WOOD_TRM"], col)
    box("DC_ShopJambR", (sf_x + 2.04, 2.12, 1.38), (0.14, 0.28, 2.34), M["WOOD_TRM"], col)
    box("DC_ShopHeader",(sf_x, 2.10, 2.58), (4.24, 0.32, 0.16), M["WOOD_TRM"], col)
    # Vintage horizontal shop fascia signboard ("桜ヶ丘商店 たばこ・日用品") above shopfront!
    box("DC_FasciaBack", (sf_x + 0.15, 2.12, 2.94), (4.65, 0.14, 0.78), M["WOOD_TRM"], col, bevel=0.01)
    quad_y("DC_FasciaSign", 4.55, 0.72, M["FASCIA"], col, loc=(sf_x + 0.15, 2.04, 2.94))

    # Faded Crimson-Cream Striped Sloping Canvas Awning (hisashi tent!) over shopfront
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    ax0, ax1 = sf_x - 2.15, sf_x + 2.15
    # Sloped main canvas + hanging front valance
    v_tl = bm.verts.new((ax0, 2.22, 2.66))
    v_tr = bm.verts.new((ax1, 2.22, 2.66))
    v_fl = bm.verts.new((ax0, 1.18, 2.22))
    v_fr = bm.verts.new((ax1, 1.18, 2.22))
    v_bl = bm.verts.new((ax0, 1.18, 1.98))
    v_br = bm.verts.new((ax1, 1.18, 1.98))
    f1 = bm.faces.new((v_fl, v_fr, v_tr, v_tl))
    for lp, uv in zip(f1.loops, [(0, 0.15), (2.2, 0.15), (2.2, 1.0), (0, 1.0)]):
        lp[uv_l].uv = uv
    f2 = bm.faces.new((v_bl, v_br, v_fr, v_fl))
    for lp, uv in zip(f2.loops, [(0, 0.0), (2.2, 0.0), (2.2, 0.18), (0, 0.18)]):
        lp[uv_l].uv = uv
    # Triangular canvas end caps
    f3 = bm.faces.new((v_tl, v_fl, bm.verts.new((ax0, 2.22, 2.22))))
    f4 = bm.faces.new((v_fr, v_tr, bm.verts.new((ax1, 2.22, 2.22))))
    for ff in (f3, f4):
        for lp in ff.loops:
            lp[uv_l].uv = (0.1, 0.5)
    finish("DC_ShopAwning", bm, M["AWNING"], col, vcol_z=(1.95, 2.70), bot=(0.86, 0.85, 0.83))
    # Iron awning support brackets
    for bx in (ax0 + 0.08, ax1 - 0.08):
        tube(f"DC_AwnBar_{bx:.1f}", (bx, 2.22, 2.02), (bx, 1.22, 2.20), 0.016, M["STEEL_DK"], col)

    # --- C. VINTAGE 1990s DRINK VENDING MACHINE & STREET PROPS IN RIGHT ALCOVE ---
    vx, vy = 2.15, 1.92
    box("DC_VendBody", (vx, vy, 1.08), (1.06, 0.68, 1.86), M["VEND_SIDE"], col, bevel=0.02, bot=(0.82, 0.80, 0.78))
    quad_y("DC_VendFront", 0.98, 1.76, M["VEND"], col, loc=(vx, vy - 0.345, 1.08))
    # Stacked blue delivery crates + potted terracotta plants next to shop entrance
    box("DC_Crate1", (-3.12, 1.96, 0.31), (0.44, 0.36, 0.30), M["CRATE_BLU"], col, rot=(0, 0, 0.12))
    box("DC_Crate2", (-3.10, 1.97, 0.61), (0.44, 0.36, 0.30), M["CRATE_BLU"], col, rot=(0, 0, -0.06))
    for i, (px, py) in enumerate([(1.36, 1.98), (1.02, 1.94)]):
        cyl(f"DC_Pot_{i}", (px, py, 0.30), 0.13, 0.28, M["POT_TERRA"], col, segs=10, r2=0.17)
        build_garden_shrub(M, col, (px, py, 0.42), scale=0.34, seed=40 + i)

    # --- D. RIGHT-SIDE CORRUGATED GALVANIZED TIN EXTENSION (totan shed — authentic Showa asymmetry!) ---
    box("DC_TinShedBody", (4.20, 4.95, 1.48), (2.05, 4.50, 2.66), M["TIN"], col, uv_tile=2.2, bot=(0.80, 0.79, 0.78))
    # Slanted corrugated tin lean-to roof over extension
    box("DC_TinShedRoof", (4.26, 4.95, 2.94), (2.32, 4.90, 0.10), M["KAWARA"], col, rot=(0.0, 0.24, 0.0), uv_tile=1.6)
    # Detailed side utility door on tin shed front (strictly proud of wall + upper transom glass & handle!)
    box("DC_TinDoorFrame", (4.15, 2.68, 1.18), (1.02, 0.08, 2.04), M["WOOD_TRM"], col)
    box("DC_TinDoorLeaf",  (4.15, 2.63, 1.17), (0.86, 0.05, 1.92), M["STEEL_GRN"], col)
    quad_y("DC_TinDoorGlass", 0.66, 0.54, M["WIN_2F"], col, loc=(4.15, 2.60, 1.72))
    box("DC_TinDoorKnob",  (4.48, 2.58, 1.05), (0.04, 0.07, 0.14), M["AC_BODY"], col)
    # Outdoor A/C condenser unit (shitsugaiki) + white refrigerant pipe climbing to 2F!
    box("DC_ACStand", (5.52, 3.85, 0.24), (0.48, 0.84, 0.16), M["CONCRETE"], col)
    box("DC_ACUnit",  (5.52, 3.85, 0.62), (0.38, 0.78, 0.62), M["AC_BODY"], col, bevel=0.015)
    cyl("DC_ACFan",   (5.72, 3.72, 0.62), 0.22, 0.03, M["STEEL_DK"], col, segs=14, rot=(0, math.pi * 0.5, 0))
    tube("DC_ACPipe1",(5.42, 3.95, 0.72), (5.26, 3.95, 3.25), 0.028, M["AC_BODY"], col)
    tube("DC_ACPipe2",(5.26, 3.95, 3.25), (3.22, 3.95, 3.35), 0.028, M["AC_BODY"], col)

    # --- E. 2F WEATHERED CEDAR CLAPBOARD RESIDENCE (shitami-ita + laundry balcony + 3D windows!) ---
    box("DC_House2F_Cedar", (-0.10, 4.95, 4.52), (6.52, 4.95, 2.75), M["CEDAR"], col, uv_tile=2.2, bot=(0.82, 0.80, 0.78))
    # Corner vertical timber trim posts on 2F
    for hx in (-3.34, 3.14):
        for hy in (2.48, 7.42):
            box(f"DC_Post2F_{hx:.1f}_{hy:.1f}", (hx, hy, 4.52), (0.16, 0.16, 2.75), M["WOOD_TRM"], col)

    # Two recessed 2F sliding windows with 3D frames, projecting sills & metal rain-shutter boxes (tobukuro)!
    for idx, wx in enumerate((-1.65, 1.35)):
        ww, wh = 1.65, 1.24
        wz = 4.58
        quad_y(f"DC_Win2F_{idx}", ww, wh, M["WIN_2F"], col, loc=(wx, 2.45, wz))
        # Projecting 3D wood window frame & sill
        box(f"DC_WinTop_{idx}", (wx, 2.40, wz + wh*0.5 + 0.05), (ww + 0.22, 0.18, 0.10), M["WOOD_TRM"], col)
        box(f"DC_WinBot_{idx}", (wx, 2.38, wz - wh*0.5 - 0.05), (ww + 0.26, 0.22, 0.10), M["WOOD_TRM"], col)
        box(f"DC_WinL_{idx}",   (wx - ww*0.5 - 0.05, 2.42, wz), (0.10, 0.14, wh + 0.12), M["WOOD_TRM"], col)
        box(f"DC_WinR_{idx}",   (wx + ww*0.5 + 0.05, 2.42, wz), (0.10, 0.14, wh + 0.12), M["WOOD_TRM"], col)
        # Corrugated metal rain-shutter box (tobukuro) beside each window (iconic Shenmue detail!)
        side = -1.0 if idx == 0 else 1.0
        box(f"DC_Tobukuro_{idx}", (wx + side * (ww*0.5 + 0.34), 2.41, wz), (0.48, 0.14, wh + 0.08), M["TIN"], col, uv_tile=1.4)

    # Small cantilevered Showa 2F balcony (monohoshi) under left window!
    bx_c = -1.65
    box("DC_BalcFloor", (bx_c, 2.02, 3.44), (2.45, 0.92, 0.10), M["WOOD_TRM"], col, bevel=0.01)
    for bpx in (bx_c - 1.15, bx_c, bx_c + 1.15):
        tube(f"DC_BalcKnee_{bpx:.1f}", (bpx, 2.46, 3.06), (bpx, 1.62, 3.42), 0.028, M["WOOD_TRM"], col)
        tube(f"DC_BalcPost_{bpx:.1f}", (bpx, 1.58, 3.46), (bpx, 1.58, 4.34), 0.022, M["STEEL_DK"], col)
    # Balcony top rail, bottom rail & slender vertical bars
    tube("DC_BalcRailT", (bx_c - 1.18, 1.58, 4.32), (bx_c + 1.18, 1.58, 4.32), 0.024, M["STEEL_DK"], col)
    tube("DC_BalcRailB", (bx_c - 1.18, 1.58, 3.60), (bx_c + 1.18, 1.58, 3.60), 0.018, M["STEEL_DK"], col)
    tube("DC_BalcSideL", (bx_c - 1.16, 1.58, 4.32), (bx_c - 1.16, 2.46, 4.32), 0.022, M["STEEL_DK"], col)
    tube("DC_BalcSideR", (bx_c + 1.16, 1.58, 4.32), (bx_c + 1.16, 2.46, 4.32), 0.022, M["STEEL_DK"], col)
    for k in range(11):
        bar_x = (bx_c - 1.05) + k * 0.21
        tube(f"DC_BalcBar_{k}", (bar_x, 1.58, 3.60), (bar_x, 1.58, 4.32), 0.010, M["STEEL_DK"], col, segs=5)
    # Laundry drying pole + potted geranium flowers on balcony!
    tube("DC_LaundryPole", (bx_c - 1.32, 1.66, 4.72), (bx_c + 1.32, 1.66, 4.72), 0.015, M["AC_BODY"], col)
    for fx in (bx_c - 0.72, bx_c - 0.36):
        cyl(f"DC_BalcPot_{fx:.1f}", (fx, 1.78, 3.58), 0.09, 0.16, M["POT_TERRA"], col, segs=8, r2=0.12)
        box(f"DC_BalcFlow_{fx:.1f}", (fx, 1.78, 3.72), (0.18, 0.16, 0.12), M["FLOWER_RD"], col, bevel=0.03)

    # --- F. AUTHENTIC GABLED IBUSHI-KAWARA TILED ROOF w/ EXPOSED RAFTERS, GUTTERS & ANTENNA ---
    # Gable triangular end walls (Plaster infill w/ dark wood fascia)
    for gx, flip_n in [(-3.34, False), (3.14, True)]:
        bm = bmesh.new()
        uv_l = bm.loops.layers.uv.verify()
        v0 = bm.verts.new((0, -2.47, 0.0))
        v1 = bm.verts.new((0,  2.47, 0.0))
        v2 = bm.verts.new((0,  0.00, 1.95))
        f = bm.faces.new((v0, v1, v2) if not flip_n else (v1, v0, v2))
        for lp in f.loops:
            lp[uv_l].uv = (lp.vert.co.y / 2.4, lp.vert.co.z / 2.4)
        finish(f"DC_GableWall_{gx:.1f}", bm, M["PLASTER"], col, loc=(gx, 4.95, 5.88), vcol_z=(0.0, 1.95), bot=(0.86, 0.85, 0.83))

    # Front & Rear pitched kawara roof slopes (overhanging deeply by 0.65m!)
    slope_len = math.hypot(3.15, 2.02)
    pitch_ang = math.atan2(2.02, 3.15)
    box("DC_RoofSlopeF", (-0.10, 3.42, 6.84), (7.65, slope_len, 0.14), M["KAWARA"], col,
        rot=(pitch_ang, 0, 0), uv_tile=1.45, bot=(0.84, 0.85, 0.88))
    box("DC_RoofSlopeB", (-0.10, 6.48, 6.84), (7.65, slope_len, 0.14), M["KAWARA"], col,
        rot=(-pitch_ang, 0, 0), uv_tile=1.45, bot=(0.84, 0.85, 0.88))
    # Heavy traditional roof ridge (mune) + sculpted onigawara end caps!
    box("DC_RoofRidge", (-0.10, 4.95, 7.92), (7.78, 0.30, 0.24), M["KAWARA"], col, bevel=0.03)
    for ox in (-3.96, 3.76):
        box(f"DC_Onigawara_{ox:.1f}", (ox, 4.95, 8.04), (0.14, 0.38, 0.36), M["STEEL_DK"], col, bevel=0.02)
    # Exposed wooden rafters (taruki) under the front roof overhang!
    for i in range(13):
        rx = -3.45 + i * 0.56
        tube(f"DC_Rafter_{i}", (rx, 2.48, 6.08), (rx, 1.88, 5.72), 0.035, M["WOOD_TRM"], col, segs=4)
    # Half-round zinc rain gutter (noki-doi) + corner downspout (amadoi)
    cyl("DC_GutterF", (-0.10, 1.84, 5.74), 0.055, 7.68, M["STEEL_DK"], col, segs=8, rot=(0, math.pi * 0.5, 0))
    tube("DC_DownspoutTop", (-3.50, 1.84, 5.74), (-3.38, 2.22, 5.38), 0.032, M["STEEL_DK"], col)
    tube("DC_DownspoutV",   (-3.38, 2.22, 5.38), (-3.38, 2.22, 0.18), 0.032, M["STEEL_DK"], col)
    # Classic 1990s rooftop VHF/UHF TV Yagi antenna!
    cyl("DC_TVMast", (1.85, 5.10, 8.55), 0.018, 1.55, M["STEEL_DK"], col, segs=6)
    tube("DC_TVBoom", (1.25, 5.10, 9.15), (2.45, 5.10, 9.15), 0.012, M["STEEL_DK"], col, segs=5)
    for dx in (1.35, 1.62, 1.90, 2.18, 2.38):
        tube(f"DC_TVElem_{dx:.2f}", (dx, 4.65, 9.15), (dx, 5.55, 9.15), 0.008, M["STEEL_DK"], col, segs=4)

    # --- G. LEFT-SIDE WEATHERED CONCRETE BLOCK GARDEN WALL (burokku-bei) + GARDEN SHRUB ---
    box("DC_BlockWallF", (-5.45, 2.35, 0.96), (3.95, 0.22, 1.64), M["BLOCK"], col, uv_tile=2.0, bot=(0.78, 0.78, 0.74))
    box("DC_BlockCapF",  (-5.45, 2.35, 1.82), (4.05, 0.28, 0.10), M["CONCRETE"], col, bevel=0.015)
    box("DC_BlockWallL", (-7.32, 4.85, 0.96), (0.22, 5.20, 1.64), M["BLOCK"], col, uv_tile=2.0, bot=(0.78, 0.78, 0.74))
    # Small wooden side gate recessed in the block wall
    box("DC_YardGate",   (-4.10, 2.33, 0.92), (0.98, 0.10, 1.54), M["WOOD_LGT"], col)
    # Sunlit green garden tree/shrub peeking organically above the block wall!
    cyl("DC_GardenTrunk", (-5.65, 3.25, 1.25), 0.12, 2.20, M["WOOD_TRM"], col, segs=8, r2=0.07)
    build_garden_shrub(M, col, (-5.65, 3.25, 2.25), scale=1.35, seed=101)
    build_garden_shrub(M, col, (-4.95, 2.95, 1.90), scale=0.95, seed=102)


def build_utility_pole(M, col):
    """Iconic Japanese concrete utility pole (denchu) w/ warning bands, address plate & wires."""
    px, py = -5.40, -0.82
    cyl("DC_DenchuPole", (px, py, 4.25), 0.16, 8.20, M["CONCRETE"], col, segs=12, r2=0.105)
    # Yellow-black caution sleeve at eye level
    for k in range(5):
        mat_b = M["POLE_YEL"] if k % 2 == 0 else M["STEEL_DK"]
        cyl(f"DC_PoleBand_{k}", (px, py, 1.22 + k * 0.14), 0.152, 0.135, mat_b, col, segs=12)
    # Green neighborhood address plate (桜ヶ丘二丁目)
    box("DC_AddrBack", (px, py - 0.155, 2.32), (0.16, 0.02, 0.44), M["STEEL_DK"], col)
    quad_y("DC_AddrFront", 0.15, 0.42, M["ADDR"], col, loc=(px, py - 0.168, 2.32))
    # Pole-mounted grey transformer drum + steel crossarms + ceramic insulators
    cyl("DC_Transformer", (px + 0.34, py + 0.08, 6.45), 0.22, 0.72, M["AC_BODY"], col, segs=12)
    for cz in (7.15, 7.75):
        box(f"DC_CrossArm_{cz:.2f}", (px, py, cz), (1.75, 0.08, 0.08), M["STEEL_DK"], col)
        for dx in (-0.72, -0.34, 0.34, 0.72):
            cyl(f"DC_Ins_{cz:.2f}_{dx:.2f}", (px + dx, py, cz + 0.09), 0.04, 0.11, M["RAIL_WHT"], col, segs=8)
    # Gooseneck fluorescent streetlamp arm leaning over the road!
    tube("DC_LampArm1", (px, py, 5.45), (px + 0.10, py - 1.15, 5.75), 0.024, M["STEEL_DK"], col)
    box("DC_LampHead",  (px + 0.10, py - 1.32, 5.74), (0.18, 0.52, 0.08), M["RAIL_WHT"], col)
    # Overhead service drop wire from pole to house 2F eave (real catenary sag!)
    p0 = Vector((px + 0.34, py, 7.15))
    p1 = Vector((-3.34, 2.48, 5.65))
    segs = 8
    for i in range(segs):
        t0, t1 = i / float(segs), (i + 1) / float(segs)
        q0 = p0.lerp(p1, t0) - Vector((0, 0, 0.35 * 4 * t0 * (1 - t0)))
        q1 = p0.lerp(p1, t1) - Vector((0, 0, 0.35 * 4 * t1 * (1 - t1)))
        tube(f"DC_WireDrop_{i}", q0, q1, 0.010, M["WIRE"], col, segs=4)


def setup_bright_dreamcast_daylight(scene):
    """Bright, crisp Yokosuka daylight (Shenmue inspiration, airy & sunny — NOT dark!)."""
    world = bpy.data.worlds.new("DreamcastDaylightWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.45

    hdr_path = os.path.join(PILOT_TEX, "sky_nagoya_day_sunflowers_2k.hdr")
    if os.path.exists(hdr_path):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = load_img(hdr_path, "Linear Rec.709")
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.58, 0.76, 0.96, 1.0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm crisp Yokosuka late-morning sun (casts defined, airy blue-tinted shadows!)
    sun_d = bpy.data.lights.new("DC_Sun", type="SUN")
    sun_d.energy = 4.2
    sun_d.color = (1.0, 0.96, 0.89)
    sun_d.angle = math.radians(1.8)
    sun_o = bpy.data.objects.new("DC_Sun", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(46), math.radians(14), math.radians(-38))

    # Render setup (fast crisp Cycles CPU with Filmic/Standard nostalgic Dreamcast contrast!)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.25


def render_view(scene, name, loc, target, lens=36.0):
    cam_d = bpy.data.cameras.new(name + "_Cam")
    cam_d.lens = lens
    cam_o = bpy.data.objects.new(name + "_Cam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.location = loc
    d = Vector(target) - Vector(loc)
    cam_o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o
    scene.render.filepath = os.path.join(REND_DIR, name)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam_o, do_unlink=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = bpy.data.collections.new("DreamcastDiorama")
    scene.collection.children.link(col)

    M = build_materials()
    build_street_and_sidewalk(M, col)
    build_dreamcast_bus_stop(M, col)
    build_dreamcast_showa_house(M, col)
    build_utility_pole(M, col)

    # Report triangle budget!
    tot_tris = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)
                   for o in col.objects if o.type == "MESH")
    print(f"DREAMCAST DIORAMA BUILT: {len(col.objects)} meshes, {tot_tris} triangles total!")

    # Export clean glTF 2.0 BEFORE adding preview cameras/lights (so Godot owns lighting!)
    glb_path = os.path.join(OUT_DIR, "scene_dreamcast_test.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_texcoords=True,
        export_normals=True,
        export_attributes=True,
        export_materials="EXPORT",
        export_yup=True,
    )
    print("EXPORTED GLB ->", glb_path)

    setup_bright_dreamcast_daylight(scene)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "scene_dreamcast_test.blend"))

    # Render 3 Dreamcast / Shenmue daylight QA angles!
    render_view(scene, "render_dc_street_shenmue.png", (-6.2, -5.2, 1.78), (0.4, 2.4, 2.55), lens=32.0)
    render_view(scene, "render_dc_34_diorama.png",     (10.8, -9.8, 6.20), (-0.4, 2.8, 3.10), lens=34.0)
    render_view(scene, "render_dc_closeup_busstop.png",(-3.9, -3.7, 1.62), (-0.4, 1.6, 1.80), lens=38.0)
    print("ALL 3 DREAMCAST QA RENDERS COMPLETE!")


if __name__ == "__main__":
    main()
