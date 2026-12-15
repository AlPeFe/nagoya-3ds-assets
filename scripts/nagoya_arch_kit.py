#!/usr/bin/env python3
"""
Nagoya High-Craft Low-Poly Architectural Kit (Blender 5.3 -> glTF 2.0 + Godot 4)
================================================================================
Reusable builders following the 3d-environment skill (real PBR Diffuse/Normal/Roughness,
baked COLOR_0 Vertex-Color AO, 16-28cm recessed openings, concave kawara eaves w/ rafters
& amadoi downspouts, alpha-cutout Japanese Zelkova trees, zero flat Lego boxes):

  - Japanese Residential Mansion (5-6F apartment w/ balconies, privacy dividers, AC units, exterior stair)
  - Nagoya Office Building (7F Sakae/Fushimi curtain-wall tower w/ stone lobby & rooftop chillers)
  - Konbini + 5-Space Front Parking Lot (curb apron, stalls, wheel stops, bollards, kei-car)
  - Steel Pedestrian Overpass Bridge (Hodokyo spanning 4-lane avenue w/ stairs & blue signs)
  - Traditional Walled Ikkodate House (concrete-block garden wall w/ kawara coping & wooden gate)
  - Small Neighborhood Temple / Shrine Precinct (ishigaki wall, steps, torii, hondo hall, toro, temizuya)
  - Small Urban Neighborhood Park (pipe fence, gravel court, pergola, benches, drinking fountain, slide)
  - Hero Machiya, Hero Kissa Cafe, Alpha-Cutout Zelkova Tree, Kei-Car, Mamachari Bike & Denchu Poles
"""

import math
import os
import bmesh
import bpy
from mathutils import Vector, Euler

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
TEX_DIR = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures")
DIST_TEX_DIR = os.path.join(REPO, "assets", "scene_nagoya_district", "textures")
OLD_AO_IMG = os.path.join(REPO, "assets", "scene_pokemon_main_street", "contact_ao_128.png")


def T(fname):
    return os.path.join(TEX_DIR, fname)


def DT_FAC(fname, fallback_fname):
    p = os.path.join(DIST_TEX_DIR, fname)
    return p if os.path.exists(p) else T(fallback_fname)


def link_c(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def load_img(path, colorspace="sRGB"):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = colorspace
    try:
        im.pack()
    except Exception:
        pass
    return im


def _get_vcol(bm):
    return bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")


def bake_vcol_gradient(bm, z_min, z_max, bot_rgb=(0.58, 0.56, 0.54), mid_rgb=(1.0, 1.0, 1.0), top_rgb=(0.78, 0.80, 0.84)):
    col_layer = _get_vcol(bm)
    span = max(1e-4, z_max - z_min)
    for f in bm.faces:
        down_f = 0.76 if f.normal.z < -0.4 else 1.0
        for lp in f.loops:
            t = max(0.0, min(1.0, (lp.vert.co.z - z_min) / span))
            if t < 0.25:
                k = t / 0.25
                c = [bot_rgb[i] + (mid_rgb[i] - bot_rgb[i]) * (k ** 0.75) for i in range(3)]
            elif t > 0.84:
                k = (t - 0.84) / 0.16
                c = [mid_rgb[i] + (top_rgb[i] - mid_rgb[i]) * k for i in range(3)]
            else:
                c = list(mid_rgb)
            lp[col_layer] = (c[0] * down_f, c[1] * down_f, c[2] * down_f, 1.0)


def make_pbr_mat(name, diff=None, norm=None, rough=None, color=(0.5, 0.5, 0.5),
                 rough_val=0.82, metallic=0.0, norm_str=0.75, emit_img=None, emit_val=0.0,
                 use_vcol=True, alpha_clip=False, double_sided=False, tint=None):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough_val
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.26 if metallic < 0.2 else 0.52

    tex_diff = None
    if diff and os.path.exists(diff):
        tex_diff = nt.nodes.new("ShaderNodeTexImage")
        tex_diff.image = load_img(diff, "sRGB")
        tex_diff.extension = "REPEAT"
        base_src = tex_diff.outputs["Color"]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs["Color"].default_value = (*color, 1.0)
        base_src = rgb.outputs["Color"]

    if tint is not None:
        tmix = nt.nodes.new("ShaderNodeMix")
        tmix.data_type = "RGBA"
        tmix.blend_type = "MULTIPLY"
        tmix.inputs["Factor"].default_value = 1.0
        tmix.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(base_src, tmix.inputs[6])
        base_src = tmix.outputs[2]

    if use_vcol:
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(base_src, mix.inputs[6])
        nt.links.new(vc.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(base_src, bsdf.inputs["Base Color"])

    if alpha_clip and tex_diff is not None:
        nt.links.new(tex_diff.outputs["Alpha"], bsdf.inputs["Alpha"])
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = 0.42
        if hasattr(mat, "use_backface_culling"):
            mat.use_backface_culling = False

    if norm and os.path.exists(norm):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = load_img(norm, "Non-Color")
        tn.extension = "REPEAT"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = norm_str
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if rough and os.path.exists(rough):
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = load_img(rough, "Non-Color")
        tr.extension = "REPEAT"
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    if emit_val > 0.0:
        if emit_img and os.path.exists(emit_img):
            te = nt.nodes.new("ShaderNodeTexImage")
            te.image = load_img(emit_img, "sRGB")
            nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
        elif tex_diff is not None:
            nt.links.new(tex_diff.outputs["Color"], bsdf.inputs["Emission Color"])
        else:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_val

    if double_sided and hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_material_palette():
    M = {}
    M["ASPHALT_2L"] = make_pbr_mat("Nagoya_Asphalt2L",   T("tex_asphalt_2lane.png"),    T("tex_asphalt_norm.png"),    T("tex_asphalt_rough.png"),    norm_str=0.45)
    M["ASPHALT_SL"] = make_pbr_mat("Nagoya_SideLane",    T("tex_asphalt_sidelane.png"), T("tex_asphalt_norm.png"),    T("tex_asphalt_rough.png"),    norm_str=0.45)
    M["ASPHALT_PK"] = make_pbr_mat("Nagoya_ParkingAsp",  T("tex_asphalt_plain.png"),    T("tex_asphalt_norm.png"),    T("tex_asphalt_rough.png"),    norm_str=0.42, tint=(0.90, 0.91, 0.92))
    M["SIDEWALK"]   = make_pbr_mat("Nagoya_Sidewalk",    T("tex_sidewalk_diff.png"),    T("tex_sidewalk_norm.png"),   T("tex_sidewalk_rough.png"),   norm_str=0.48)
    M["KAWARA"]     = make_pbr_mat("Nagoya_Kawara",      T("tex_kawara_diff.png"),      T("tex_kawara_norm.png"),     T("tex_kawara_rough.png"),     norm_str=0.62)
    M["DADO_TILE"]  = make_pbr_mat("Nagoya_DadoTile",    T("tex_tile_facade_diff.png"), T("tex_tile_facade_norm.png"),T("tex_tile_facade_rough.png"),norm_str=0.52)
    M["MANSION_T1"] = make_pbr_mat("Nagoya_MansionSand", DT_FAC("tex_fac_mansion_sand_diff.png", "tex_plaster_diff.png"), DT_FAC("tex_fac_mansion_sand_norm.png", "tex_tile_facade_norm.png"), DT_FAC("tex_fac_mansion_sand_rough.png", "tex_plaster_rough.png"), norm_str=0.62)
    M["MANSION_T2"] = make_pbr_mat("Nagoya_MansionGrey", DT_FAC("tex_fac_mansion_grey_diff.png", "tex_plaster_diff.png"), DT_FAC("tex_fac_mansion_grey_norm.png", "tex_tile_facade_norm.png"), DT_FAC("tex_fac_mansion_grey_rough.png", "tex_plaster_rough.png"), norm_str=0.62)
    M["PLASTER"]    = make_pbr_mat("Nagoya_Plaster",     DT_FAC("tex_fac_alc_white_diff.png",    "tex_plaster_diff.png"), DT_FAC("tex_fac_alc_white_norm.png",    "tex_plaster_norm.png"),     DT_FAC("tex_fac_alc_white_rough.png",    "tex_plaster_rough.png"), norm_str=0.56)
    M["BLOCK_WALL"] = make_pbr_mat("Nagoya_BlockWall",   T("tex_sidewalk_diff.png"),    T("tex_sidewalk_norm.png"),   rough_val=0.90, norm_str=0.48, tint=(0.88, 0.87, 0.85))
    M["WOOD_DARK"]  = make_pbr_mat("Nagoya_WoodDark",    T("tex_wood_dark_diff.png"),   T("tex_wood_dark_norm.png"),  T("tex_wood_dark_rough.png"),  norm_str=0.50)
    M["WOOD_WARM"]  = make_pbr_mat("Nagoya_WoodWarm",    T("tex_wood_dark_diff.png"),   T("tex_wood_dark_norm.png"),  rough_val=0.78, norm_str=0.45, tint=(1.35, 1.18, 0.98))
    M["BARK"]       = make_pbr_mat("Nagoya_CedarBark",   T("tex_bark_diff.png"),        T("tex_bark_norm.png"),       rough_val=0.90, norm_str=0.58)
    M["NOREN"]      = make_pbr_mat("Nagoya_Noren",       T("tex_noren_indigo.png"),     T("tex_fabric_norm.png"),     rough_val=0.88, norm_str=0.55, double_sided=True)
    M["AWNING"]     = make_pbr_mat("Nagoya_Awning",      T("tex_awning_stripe.png"),    T("tex_fabric_norm.png"),     rough_val=0.86, norm_str=0.55, double_sided=True)
    M["SHOJI"]      = make_pbr_mat("Nagoya_ShojiGlow",   T("tex_shoji_washi.png"),      rough_val=0.72, emit_img=T("tex_shoji_washi.png"), emit_val=0.52, use_vcol=False)
    M["KISSA_WIN"]  = make_pbr_mat("Nagoya_KissaGlass",  T("tex_kissa_interior.png"),   rough_val=0.14, metallic=0.06, emit_img=T("tex_kissa_interior.png"), emit_val=0.45, use_vcol=False)
    M["WIN_2F"]     = make_pbr_mat("Nagoya_Win2FWarm",   T("tex_window_2f_warm.png"),   rough_val=0.18, metallic=0.06, emit_img=T("tex_window_2f_warm.png"), emit_val=0.28, use_vcol=False)
    M["OFFICE_GL"]  = make_pbr_mat("Nagoya_OfficeGlass", T("tex_office_glass.png"),     rough_val=0.12, metallic=0.14, emit_img=T("tex_office_glass.png"), emit_val=0.36, use_vcol=False)
    M["KONBINI_GL"] = make_pbr_mat("Nagoya_KonbiniGlass",T("tex_office_glass.png"),     rough_val=0.14, metallic=0.06, emit_img=T("tex_office_glass.png"), emit_val=0.85, use_vcol=False, tint=(1.25, 1.28, 1.24))
    M["KONBINI_FS"] = make_pbr_mat("Nagoya_KonbiniSign", T("tex_konbini_fascia.png"),   rough_val=0.42, emit_img=T("tex_konbini_fascia.png"), emit_val=0.55, use_vcol=False)
    M["BRIDGE_SG"]  = make_pbr_mat("Nagoya_OverpassSign",T("tex_overpass_sign.png"),    rough_val=0.46, use_vcol=False)
    M["SIGN_BUS"]   = make_pbr_mat("Nagoya_SignBus",     T("tex_sign_bus_stop.png"),    rough_val=0.52, use_vcol=False)
    M["SIGN_KISSA"] = make_pbr_mat("Nagoya_SignKissa",   T("tex_sign_kissa.png"),       rough_val=0.58, use_vcol=False)
    M["LEAF_CARD"]  = make_pbr_mat("Nagoya_ZelkovaLeaf", T("tex_zelkova_alpha.png"),    rough_val=0.72, alpha_clip=True, double_sided=True, use_vcol=True)

    M["GRANITE"]    = make_pbr_mat("Nagoya_GraniteCurb", T("tex_plaster_diff.png"),     T("tex_plaster_norm.png"),    rough_val=0.84, norm_str=0.45)
    M["PARK_DIRT"]  = make_pbr_mat("Nagoya_ParkGravel",  T("tex_plaster_diff.png"),     T("tex_plaster_norm.png"),    rough_val=0.95, norm_str=0.55, tint=(0.86, 0.80, 0.68))
    M["GRASS_MUTE"] = make_pbr_mat("Nagoya_ParkGrass",   T("tex_plaster_diff.png"),     T("tex_plaster_norm.png"),    rough_val=0.94, norm_str=0.50, tint=(0.34, 0.44, 0.28))
    M["BRIDGE_STL"] = make_pbr_mat("Nagoya_BridgeSteel", color=(0.56, 0.60, 0.64),      rough_val=0.52, metallic=0.35)
    M["OFFICE_ALU"] = make_pbr_mat("Nagoya_OfficeAlu",   color=(0.18, 0.21, 0.25),      rough_val=0.38, metallic=0.62)
    M["IRON"]       = make_pbr_mat("Nagoya_DarkIron",    color=(0.11, 0.13, 0.16),      rough_val=0.44, metallic=0.55)
    M["PIPE_ALU"]   = make_pbr_mat("Nagoya_RainPipe",    color=(0.28, 0.30, 0.32),      rough_val=0.42, metallic=0.48)
    M["BALC_DIV"]   = make_pbr_mat("Nagoya_BalcDiv",     color=(0.74, 0.76, 0.78),      rough_val=0.65)
    M["TENJI"]      = make_pbr_mat("Nagoya_TenjiYellow", color=(0.76, 0.62, 0.16),      rough_val=0.78)
    M["TORII"]      = make_pbr_mat("Nagoya_ShrineTorii", color=(0.58, 0.15, 0.10),      rough_val=0.64)
    M["PARK_GRN"]   = make_pbr_mat("Nagoya_ParkGreen",   color=(0.18, 0.40, 0.30),      rough_val=0.54, metallic=0.25)
    M["WIRE"]       = make_pbr_mat("Nagoya_WireBlack",   color=(0.05, 0.06, 0.07),      rough_val=0.70, use_vcol=False)
    M["LANTERN"]    = make_pbr_mat("Nagoya_Lantern",     color=(1.0, 0.88, 0.62),       rough_val=0.28, emit_val=1.5, use_vcol=False)
    M["BEACON_RED"] = make_pbr_mat("Nagoya_RedBeacon",   color=(0.98, 0.14, 0.10),      rough_val=0.24, emit_val=2.4, use_vcol=False)
    M["BRASS"]      = make_pbr_mat("Nagoya_Brass",       color=(0.72, 0.56, 0.24),      rough_val=0.34, metallic=0.76)
    M["BIKE_TEAL"]  = make_pbr_mat("Nagoya_BikeTeal",    color=(0.14, 0.28, 0.32),      rough_val=0.36, metallic=0.45)
    M["KEI_WHITE"]  = make_pbr_mat("Nagoya_KeiWhite",    color=(0.86, 0.86, 0.84),      rough_val=0.28, metallic=0.18)
    M["KEI_SILVER"] = make_pbr_mat("Nagoya_KeiSilver",   color=(0.58, 0.62, 0.66),      rough_val=0.30, metallic=0.52)
    M["TIRE"]       = make_pbr_mat("Nagoya_Rubber",      color=(0.06, 0.06, 0.07),      rough_val=0.88)
    M["CHALK"]      = make_pbr_mat("Nagoya_Chalk",       color=(0.09, 0.11, 0.10),      rough_val=0.92)
    M["PARCEL"]     = make_pbr_mat("Nagoya_Kraft",       color=(0.58, 0.46, 0.32),      rough_val=0.88)
    M["UMBRELLA"]   = make_pbr_mat("Nagoya_Umbrella",    color=(0.12, 0.18, 0.30),      rough_val=0.68)
    M["WHITE_TRIM"] = make_pbr_mat("Nagoya_WhiteTrim",   color=(0.82, 0.81, 0.78),      rough_val=0.78)
    M["PAINT_WHITE"]= make_pbr_mat("Nagoya_PaintWhite",  color=(0.88, 0.87, 0.84),      rough_val=0.84, use_vcol=False)
    M["WATER"]      = make_pbr_mat("Nagoya_Water",       color=(0.14, 0.28, 0.34),      rough_val=0.12, metallic=0.12, use_vcol=False)

    # Contact AO transparent decal material
    ao = bpy.data.materials.new("Nagoya_Contact_AO")
    ao.use_nodes = True
    nt = ao.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = load_img(OLD_AO_IMG, "sRGB")
    tx.extension = "CLIP"
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tx.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 1.0
    if hasattr(ao, "blend_method"):
        ao.blend_method = "BLEND"
    M["AO"] = ao
    return M


# ---------------------------------------------------------------------------
# GEOMETRY PRIMITIVES (LOCAL-FRAME TRANSFORM HELPER SO ANY BUILDING CAN FACE ANY DIRECTION!)
# ---------------------------------------------------------------------------

def finish_mesh(name, bm, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False,
                vcol_z=None, vcol_bot=(0.62, 0.60, 0.58), vcol_top=(0.84, 0.85, 0.88)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if vcol_z is not None:
        bake_vcol_gradient(bm, vcol_z[0], vcol_z[1], bot_rgb=vcol_bot, top_rgb=vcol_top)
    else:
        col_l = _get_vcol(bm)
        for f in bm.faces:
            for lp in f.loops:
                lp[col_l] = (1.0, 1.0, 1.0, 1.0)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_arch_box(name, loc, size, mat, col, rot=(0, 0, 0), uv_tile=2.2, bevel=0.0,
                  vcol_ao=True, vcol_bot=(0.64, 0.62, 0.60), vcol_top=(0.84, 0.85, 0.88)):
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
    vz = (-size[2] * 0.5, size[2] * 0.5) if vcol_ao else None
    return finish_mesh(name, bm, mat, col, loc=loc, rot=rot, vcol_z=vz, vcol_bot=vcol_bot, vcol_top=vcol_top)


def make_cyl(name, loc, r1, depth, mat, col, segs=10, rot=(0, 0, 0), r2=None, uv_scale=1.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r1, radius2=(r1 if r2 is None else r2), depth=depth)
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            ang = math.atan2(co.y, co.x) / (2.0 * math.pi) + 0.5
            lp[uv_l].uv = (ang * uv_scale, (co.z / max(1e-4, depth) + 0.5) * uv_scale)
    return finish_mesh(name, bm, mat, col, loc=loc, rot=rot, smooth=smooth)


def make_tube(name, p0, p1, radius, mat, col, segs=6):
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 1e-4:
        return None
    rot = d.normalized().to_track_quat("Z", "Y").to_euler()
    return make_cyl(name, (v0 + v1) * 0.5, radius, d.length, mat, col, segs=segs, rot=rot)


def add_ao(M, name, x, y, z, sx, sy, col):
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    hw, hd = sx * 0.5, sy * 0.5
    vs = [bm.verts.new((-hw, -hd, 0)), bm.verts.new((hw, -hd, 0)),
          bm.verts.new((hw, hd, 0)), bm.verts.new((-hw, hd, 0))]
    f = bm.faces.new(vs)
    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_l].uv = uv
    return finish_mesh(name, bm, M["AO"], col, loc=(x, y, z + 0.012))


def make_parent_empty(name, loc, rot_z, col):
    emp = bpy.data.objects.new(name, None)
    link_c(emp, col)
    emp.location = loc
    emp.rotation_euler = (0.0, 0.0, rot_z)
    return emp


def parent_all(objs, parent):
    for o in objs:
        if o is not None:
            o.parent = parent


def build_recessed_window(M, name, cx, y_wall, cz, w, h, recess, frame_mat, glass_mat, col,
                          mullions_x=1, mullions_z=1, has_shutter_box=False, has_rail=False, parent=None):
    created = []
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    hw, hh = (w - 0.10) * 0.5, (h - 0.10) * 0.5
    vs = [bm.verts.new((-hw, 0, -hh)), bm.verts.new((hw, 0, -hh)),
          bm.verts.new((hw, 0, hh)), bm.verts.new((-hw, 0, hh))]
    f = bm.faces.new(vs)
    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_l].uv = uv
    created.append(finish_mesh(f"{name}_Glass", bm, glass_mat, col, loc=(cx, y_wall + recess, cz)))

    ft = 0.085
    created.append(make_arch_box(f"{name}_JL", (cx - w * 0.5 + ft * 0.5, y_wall + recess * 0.5, cz), (ft, recess + 0.06, h), frame_mat, col, uv_tile=1.2, bevel=0.008))
    created.append(make_arch_box(f"{name}_JR", (cx + w * 0.5 - ft * 0.5, y_wall + recess * 0.5, cz), (ft, recess + 0.06, h), frame_mat, col, uv_tile=1.2, bevel=0.008))
    created.append(make_arch_box(f"{name}_Lin", (cx, y_wall + recess * 0.35 - 0.03, cz + h * 0.5 + 0.04), (w + 0.18, recess + 0.16, 0.10), frame_mat, col, uv_tile=1.4, bevel=0.012))
    created.append(make_arch_box(f"{name}_Sil", (cx, y_wall + recess * 0.35 - 0.04, cz - h * 0.5 - 0.04), (w + 0.22, recess + 0.18, 0.09), frame_mat, col, uv_tile=1.4, bevel=0.012))
    for mi in range(1, mullions_x + 1):
        mx = cx - hw + (2.0 * hw) * (mi / float(mullions_x + 1))
        created.append(make_arch_box(f"{name}_MX_{mi}", (mx, y_wall + recess - 0.035, cz), (0.042, 0.055, h - 0.08), frame_mat, col, uv_tile=1.0, vcol_ao=False))
    for mz in range(1, mullions_z + 1):
        mzz = cz - hh + (2.0 * hh) * (mz / float(mullions_z + 1))
        created.append(make_arch_box(f"{name}_MZ_{mz}", (cx, y_wall + recess - 0.035, mzz), (w - 0.08, 0.055, 0.042), frame_mat, col, uv_tile=1.0, vcol_ao=False))
    if has_shutter_box:
        created.append(make_arch_box(f"{name}_Tobu", (cx + w * 0.5 + 0.26, y_wall - 0.06, cz), (0.46, 0.12, h + 0.04), M["WOOD_DARK"], col, uv_tile=0.8, bevel=0.01))
    if has_rail:
        ry = y_wall - 0.14
        created.append(make_arch_box(f"{name}_RTop", (cx, ry, cz - h * 0.5 + 0.52), (w + 0.10, 0.035, 0.035), M["IRON"], col, vcol_ao=False))
        for bi in range(7):
            bx = cx - w * 0.46 + (w * 0.92) * (bi / 6.0)
            created.append(make_arch_box(f"{name}_RB_{bi}", (bx, ry, cz - h * 0.5 + 0.26), (0.022, 0.022, 0.52), M["IRON"], col, vcol_ao=False))
    if parent:
        parent_all(created, parent)
    return created


def build_curved_kawara_eave(M, name, cx, cy, z_back, w, depth, drop, mat, col, rafters=True, ridge_cap=False, parent=None, flip_y=False):
    created = []
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    n_u, n_v = 8, 4
    hw, th = w * 0.5, 0.09
    sgn = -1.0 if not flip_y else 1.0
    top_g, bot_g = [], []
    for j in range(n_v + 1):
        tv = j / float(n_v)
        y = cy - sgn * depth * 0.5 + sgn * depth * tv
        z = z_back - drop * (tv ** 0.78)
        rt, rb = [], []
        for i in range(n_u + 1):
            x = cx - hw + w * (i / float(n_u))
            rt.append(bm.verts.new((x, y, z)))
            rb.append(bm.verts.new((x, y, z - th)))
        top_g.append(rt)
        bot_g.append(rb)
    for j in range(n_v):
        for i in range(n_u):
            f = bm.faces.new((top_g[j][i], top_g[j][i + 1], top_g[j + 1][i + 1], top_g[j + 1][i]))
            for lp in f.loops:
                lp[uv_l].uv = ((lp.vert.co.x - cx) / 2.2, (lp.vert.co.y - cy) / 2.0)
            fb = bm.faces.new((bot_g[j + 1][i], bot_g[j + 1][i + 1], bot_g[j][i + 1], bot_g[j][i]))
            for lp in fb.loops:
                lp[uv_l].uv = ((lp.vert.co.x - cx) / 2.2, (lp.vert.co.y - cy) / 2.0)
    for i in range(n_u):
        ff = bm.faces.new((bot_g[n_v][i], bot_g[n_v][i + 1], top_g[n_v][i + 1], top_g[n_v][i]))
        for lp in ff.loops:
            lp[uv_l].uv = (0.5, 0.1)
    created.append(finish_mesh(name, bm, mat, col, vcol_z=(z_back - drop - 0.1, z_back), vcol_bot=(0.64, 0.66, 0.70), vcol_top=(0.95, 0.96, 0.98)))
    if rafters:
        n_raf = max(4, int(w / 0.75))
        for ri in range(n_raf):
            rx = cx - hw + 0.25 + (w - 0.50) * (ri / float(max(1, n_raf - 1)))
            p0 = (rx, cy - sgn * depth * 0.45, z_back - 0.14)
            p1 = (rx, cy + sgn * depth * 0.46, z_back - drop - 0.10)
            created.append(make_tube(f"{name}_Raf_{ri}", p0, p1, 0.030, M["WOOD_DARK"], col, segs=4))
        created.append(make_cyl(f"{name}_Gut", (cx, cy + sgn * depth * 0.52, z_back - drop - 0.08), 0.045, w + 0.08, M["PIPE_ALU"], col, segs=8, rot=(0, math.pi * 0.5, 0)))
    if ridge_cap:
        created.append(make_arch_box(f"{name}_Rdg", (cx, cy - sgn * depth * 0.48, z_back + 0.08), (w + 0.14, 0.24, 0.18), M["KAWARA"], col, uv_tile=1.4, bevel=0.02))
    if parent:
        parent_all(created, parent)
    return created


def build_rain_downspout(M, name, x, y, z0, z1, col, parent=None):
    created = [
        make_cyl(f"{name}_Pipe", (x, y, (z0 + z1) * 0.5), 0.042, z1 - z0, M["PIPE_ALU"], col, segs=8),
        make_tube(f"{name}_Elb", (x, y, z0 + 0.14), (x, y - 0.16, z0 + 0.04), 0.042, M["PIPE_ALU"], col, segs=6),
    ]
    for bi, bz in enumerate([z0 + 0.7, (z0 + z1) * 0.5, z1 - 0.5]):
        created.append(make_arch_box(f"{name}_B_{bi}", (x, y + 0.04, bz), (0.11, 0.10, 0.04), M["IRON"], col, vcol_ao=False))
    if parent:
        parent_all(created, parent)
    return created


# ---------------------------------------------------------------------------
# ALPHA-CUTOUT JAPANESE ZELKOVA TREE (1 DRAW CALL CANOPY!)
# ---------------------------------------------------------------------------

def build_alpha_zelkova_tree(M, name, x, y, oz, col, scale=1.0, seed=1):
    add_ao(M, f"{name}_AO", x, y, oz, 3.6 * scale, 3.6 * scale, col)
    yaw0 = (seed * 1.93) % 6.283
    p0 = Vector((x, y, oz))
    p1 = Vector((x + 0.08 * math.cos(yaw0) * scale, y + 0.08 * math.sin(yaw0) * scale, oz + 1.25 * scale))
    p2 = Vector((x - 0.05 * math.cos(yaw0) * scale, y + 0.10 * math.sin(yaw0) * scale, oz + 2.35 * scale))
    for si, (a, b, r1, r2) in enumerate([(p0, p1, 0.23 * scale, 0.15 * scale), (p1, p2, 0.15 * scale, 0.11 * scale)]):
        d = b - a
        rot = d.normalized().to_track_quat("Z", "Y").to_euler()
        make_cyl(f"{name}_T_{si}", (a + b) * 0.5, r1, d.length + 0.08, M["BARK"], col, segs=7, rot=rot, r2=r2, uv_scale=1.5)
    limb_tips = []
    for li, (ang_off, rad_out, z_up) in enumerate([(0.0, 1.22, 1.32), (1.65, 1.32, 1.48), (3.25, 1.15, 1.22), (4.85, 1.28, 1.40)]):
        a = yaw0 + ang_off
        tip = p2 + Vector((math.cos(a) * rad_out * scale, math.sin(a) * rad_out * scale, z_up * scale))
        mid = p2.lerp(tip, 0.52) + Vector((0, 0, 0.15 * scale))
        for sj, (pa, pb, ra, rb) in enumerate([(p2, mid, 0.09 * scale, 0.06 * scale), (mid, tip, 0.06 * scale, 0.03 * scale)]):
            d = pb - pa
            rot = d.normalized().to_track_quat("Z", "Y").to_euler()
            make_cyl(f"{name}_L_{li}_{sj}", (pa + pb) * 0.5, ra, d.length + 0.04, M["BARK"], col, segs=5, rot=rot, r2=rb)
        limb_tips.append((tip, a))

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    col_l = _get_vcol(bm)
    quads = [(0.02, 0.52, 0.48, 0.98), (0.52, 0.52, 0.98, 0.98), (0.02, 0.02, 0.48, 0.48), (0.52, 0.02, 0.98, 0.48)]

    def add_card(center, cw, ch, rot_e, qi, sh):
        u0, v0, u1, v1 = quads[qi % 4]
        mr = Euler(rot_e, "XYZ").to_matrix()
        grid = []
        for j in range(3):
            vj = j / 2.0
            row = []
            for i in range(3):
                ui = i / 2.0
                lx, ly = (ui - 0.5) * cw, (vj - 0.5) * ch
                lz = -0.15 * cw * ((ui - 0.5) ** 2 + (vj - 0.5) ** 2)
                row.append((bm.verts.new(center + (mr @ Vector((lx, ly, lz)))), (u0 + (u1 - u0) * ui, v0 + (v1 - v0) * vj)))
            grid.append(row)
        for j in range(2):
            for i in range(2):
                v00, uv00 = grid[j][i]
                v10, uv10 = grid[j][i + 1]
                v11, uv11 = grid[j + 1][i + 1]
                v01, uv01 = grid[j + 1][i]
                f = bm.faces.new((v00, v10, v11, v01))
                f.smooth = True
                for lp, uv in zip(f.loops, (uv00, uv10, uv11, uv01)):
                    lp[uv_l].uv = uv
                    lp[col_l] = (*sh, 1.0)

    centers = [(t, a, 1.0) for (t, a) in limb_tips] + [(p2 + Vector((0, 0, 1.82 * scale)), yaw0 + 0.7, 1.06)]
    for ci, (cpt, bang, csc) in enumerate(centers):
        for k in range(5):
            ka = bang + k * 1.25 + ci * 0.37
            off = Vector((math.cos(ka) * 0.54 * scale * csc, math.sin(ka) * 0.54 * scale * csc, (-0.20 + 0.16 * k) * scale))
            sh = (0.64, 0.74, 0.72) if k < 2 else ((0.88, 0.94, 0.86) if k < 4 else (1.02, 1.04, 0.92))
            add_card(cpt + off, 1.52 * scale * csc, 1.42 * scale * csc, (math.radians(16 + (k % 3) * 14), math.radians(-20 + (k * 17) % 40), ka), ci + k, sh)

    mesh = bpy.data.meshes.new(f"{name}_Canopy_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}_Canopy", mesh)
    link_c(obj, col)
    obj.data.materials.append(M["LEAF_CARD"])


# ---------------------------------------------------------------------------
# 1. JAPANESE RESIDENTIAL MANSION (マンション — 5-6F Apartment Block!)
# ---------------------------------------------------------------------------

def build_jp_mansion(M, name, loc, rot_z, col, floors=6, width=10.6, depth=7.6, wall_mat_key="MANSION_T1"):
    """
    Authentic Nagoya residential 'Mansion' (マンション):
      - Ground-floor glazed entrance lobby w/ cantilevered awning + covered bicycle bay
      - Stacked cantilevered concrete balconies w/ top aluminum rails, privacy divider panels (hedate-ita),
        recessed sliding apartment windows & balcony outdoor AC condensers!
      - Exterior steel emergency staircase tower on right flank + rooftop elevator penthouse & water tank!
    """
    root = make_parent_empty(name, loc, rot_z, col)
    fl_h = 2.85
    tot_h = 3.20 + (floors - 1) * fl_h
    yf = -depth * 0.5
    objs = []

    objs.append(add_ao(M, f"{name}_AO", 0, 0, 0, width + 1.8, depth + 1.8, col))
    # Main tiled apartment body
    objs.append(make_arch_box(f"{name}_Body", (0, 0.18, tot_h * 0.5), (width, depth - 0.36, tot_h), M[wall_mat_key], col, uv_tile=2.6, bevel=0.02, vcol_bot=(0.62, 0.62, 0.64)))
    # Ground floor dark granite entrance plinth
    objs.append(make_arch_box(f"{name}_Base1F", (0, 0.14, 1.60), (width + 0.08, depth - 0.28, 3.20), M["DADO_TILE"], col, uv_tile=2.0, bevel=0.015, vcol_bot=(0.54, 0.54, 0.56)))
    # Street-visible recessed lobby entrance portal + canopy (Base1F front = yf + 0.28!)
    door_mat = M.get("DOOR_LOBBY", M["KISSA_WIN"])
    build_recessed_window(M, f"{name}_Lobby", -2.2, yf + 0.02, 1.42, 3.4, 2.65, 0.20, M["OFFICE_ALU"], door_mat, col, mullions_x=1, mullions_z=1, parent=root)
    objs.append(make_arch_box(f"{name}_LobbyStep",   (-2.2, yf - 0.12, 0.06), (3.6, 0.72, 0.12), M["GRANITE"], col, bevel=0.012))
    objs.append(make_arch_box(f"{name}_LobbyMat",    (-2.2, yf - 0.12, 0.13), (2.2, 0.50, 0.02), M["IRON"], col, vcol_ao=False))
    objs.append(make_arch_box(f"{name}_LobbyCanopy", (-2.2, yf - 0.62, 2.86), (4.0, 1.35, 0.14), M["OFFICE_ALU"], col, bevel=0.014))
    # Ground-floor covered resident bike parking bay (right side recessed alcove!)
    objs.append(make_arch_box(f"{name}_BikeBay", (2.6, yf + 0.30, 1.25), (4.2, 0.70, 2.40), M["IRON"], col, vcol_ao=False))
    objs.append(make_arch_box(f"{name}_BikeRoof", (2.6, yf - 0.22, 2.52), (4.5, 0.90, 0.10), M["GRANITE"], col, bevel=0.01))

    # Stacked Upper Floors (Balconies + Recessed Sliding Apartment Windows + Privacy Dividers + AC Units!)
    n_bays = 3
    bay_w = (width - 1.2) / n_bays
    for fl in range(1, floors):
        z0 = 3.20 + (fl - 1) * fl_h
        # Cantilevered concrete balcony floor slab + parapet wall + aluminum top handrail!
        objs.append(make_arch_box(f"{name}_BFlr_{fl}", (0, yf - 0.52, z0 + 0.08), (width - 0.2, 1.20, 0.18), M["GRANITE"], col, uv_tile=2.0, bevel=0.015))
        objs.append(make_arch_box(f"{name}_BPar_{fl}", (0, yf - 1.06, z0 + 0.58), (width - 0.2, 0.12, 0.92), M[wall_mat_key], col, uv_tile=2.2, bevel=0.012))
        objs.append(make_arch_box(f"{name}_BRl_{fl}",  (0, yf - 1.06, z0 + 1.12), (width - 0.16, 0.05, 0.05), M["PIPE_ALU"], col, vcol_ao=False))
        # Apartment dividers (hedate-ita) + recessed sliding doors + balcony AC units!
        for bi in range(n_bays):
            bx = -(width - 1.2) * 0.5 + (bi + 0.5) * bay_w
            build_recessed_window(M, f"{name}_Apt_{fl}_{bi}", bx, yf + 0.02, z0 + 1.32, bay_w - 0.55, 1.92, 0.18, M["OFFICE_ALU"], M["WIN_2F"], col, mullions_x=1, mullions_z=0, parent=root)
            # Outdoor AC unit sitting neatly on every other balcony!
            if (fl + bi) % 2 == 0:
                objs.append(make_arch_box(f"{name}_AC_{fl}_{bi}", (bx + bay_w * 0.34, yf - 0.68, z0 + 0.44), (0.64, 0.28, 0.50), M["WHITE_TRIM"], col, bevel=0.01))
        for di in range(1, n_bays):
            dx = -(width - 1.2) * 0.5 + di * bay_w
            objs.append(make_arch_box(f"{name}_Div_{fl}_{di}", (dx, yf - 0.55, z0 + 1.18), (0.06, 0.98, 2.05), M["BALC_DIV"], col, vcol_ao=False))

    # Rooftop parapet + Elevator Penthouse (Tower-top mechanical room) + Elevated Water Tank!
    objs.append(make_arch_box(f"{name}_ParaTop", (0, 0.18, tot_h + 0.42), (width + 0.14, depth - 0.22, 0.84), M["GRANITE"], col, uv_tile=2.2, bevel=0.02))
    objs.append(make_arch_box(f"{name}_Penthouse", (-1.8, 0.8, tot_h + 1.65), (3.8, 3.2, 2.50), M[wall_mat_key], col, uv_tile=2.2, bevel=0.02))
    objs.append(make_arch_box(f"{name}_Tank", (2.4, 1.1, tot_h + 1.55), (2.2, 1.6, 1.55), M["WHITE_TRIM"], col, bevel=0.03))
    objs.append(make_arch_box(f"{name}_TankLegs", (2.4, 1.1, tot_h + 0.58), (2.0, 1.4, 0.44), M["IRON"], col, vcol_ao=False))

    # Exterior Steel Emergency Staircase Tower on Right Side (iconic Japanese mansion silhouette!)
    sx = width * 0.5 + 0.55
    for si in range(floors):
        sz = si * fl_h
        objs.append(make_arch_box(f"{name}_StairPl_{si}", (sx, -0.4, sz + 0.10), (1.15, 2.8, 0.14), M["IRON"], col, vcol_ao=False))
        objs.append(make_arch_box(f"{name}_StairRl_{si}", (sx + 0.54, -0.4, sz + 0.62), (0.05, 2.8, 0.96), M["PIPE_ALU"], col, vcol_ao=False))
        if si < floors - 1:
            objs.append(make_tube(f"{name}_StairRun_{si}", (sx, -1.6, sz + 0.15), (sx, 0.8, sz + fl_h + 0.10), 0.08, M["IRON"], col, segs=4))
    for py in (-1.75, 0.95):
        objs.append(make_cyl(f"{name}_StairCol_{py:.1f}", (sx + 0.52, py, tot_h * 0.5), 0.06, tot_h, M["IRON"], col, segs=6))

    build_rain_downspout(M, f"{name}_Amadoi", -width * 0.5 - 0.06, yf + 0.02, 0.0, tot_h, col, parent=root)
    parent_all(objs, root)
    return root


# ---------------------------------------------------------------------------
# 2. NAGOYA OFFICE BUILDING (オフィスビル — 7-Story Sakae/Fushimi Tower!)
# ---------------------------------------------------------------------------

def build_office_building(M, name, loc, rot_z, col, floors=7, width=13.4, depth=9.4):
    root = make_parent_empty(name, loc, rot_z, col)
    fl_h = 3.25
    lobby_h = 4.60
    tot_h = lobby_h + (floors - 1) * fl_h
    yf = -depth * 0.5
    objs = [add_ao(M, f"{name}_AO", 0, 0, 0, width + 2.0, depth + 2.0, col)]

    # Double-height granite corporate lobby base (front surface = yf + 0.24!)
    objs.append(make_arch_box(f"{name}_LobbyBase", (0, 0.12, lobby_h * 0.5), (width, depth - 0.24, lobby_h), M["DADO_TILE"], col, uv_tile=2.2, bevel=0.02))
    door_mat = M.get("DOOR_LOBBY", M["OFFICE_GL"])
    # Central glazed automatic double-door lobby entrance (glass at yf+0.16, strictly 8cm IN FRONT of LobbyBase!)
    build_recessed_window(M, f"{name}_LobbyDoor", 0.0, yf - 0.04, 1.85, 4.2, 3.45, 0.20, M["OFFICE_ALU"], door_mat, col, mullions_x=1, mullions_z=1, parent=root)
    for sx_w in (-4.4, 4.4):
        build_recessed_window(M, f"{name}_LobbySide_{sx_w:.0f}", sx_w, yf - 0.04, 1.85, 3.2, 3.45, 0.20, M["OFFICE_ALU"], M["OFFICE_GL"], col, mullions_x=1, mullions_z=1, parent=root)
    objs.append(make_arch_box(f"{name}_LobbyStep", (0.0, yf - 0.22, 0.06), (4.8, 0.90, 0.12), M["GRANITE"], col, bevel=0.012))
    objs.append(make_arch_box(f"{name}_LobbyMat",  (0.0, yf - 0.22, 0.13), (2.8, 0.60, 0.02), M["IRON"], col, vcol_ao=False))
    objs.append(make_arch_box(f"{name}_LobbyMarq", (0.0, yf - 0.82, 3.85), (6.4, 1.75, 0.22), M["OFFICE_ALU"], col, bevel=0.018))

    # Upper curtain-wall body w/ horizontal stone/aluminum spandrel bands + deeply recessed ribbon glass!
    objs.append(make_arch_box(f"{name}_Core", (0, 0.20, lobby_h + (tot_h - lobby_h) * 0.5), (width - 0.24, depth - 0.40, tot_h - lobby_h), M["OFFICE_ALU"], col, uv_tile=2.4))
    # Proud vertical architectural limestone/granite piers on corners & mid-facade (breaks flat cube!)
    for px in (-width * 0.5 + 0.35, -width * 0.18, width * 0.18, width * 0.5 - 0.35):
        objs.append(make_arch_box(f"{name}_Pier_{px:.1f}", (px, yf - 0.04, tot_h * 0.5), (0.62, 0.36, tot_h + 0.6), M["GRANITE"], col, uv_tile=2.2, bevel=0.02))

    for fl in range(1, floors):
        fz = lobby_h + (fl - 1) * fl_h
        # Horizontal spandrel ledge band wrapping front & sides!
        objs.append(make_arch_box(f"{name}_Span_{fl}", (0, 0.0, fz + 0.48), (width + 0.08, depth + 0.06, 0.96), M["DADO_TILE"], col, uv_tile=2.2, bevel=0.015))
        # Recessed horizontal ribbon glass on front (-Y) and both flanks (+/-X)!
        build_recessed_window(M, f"{name}_RibF_{fl}", 0.0, yf + 0.04, fz + 2.10, width - 1.1, 1.96, 0.22, M["OFFICE_ALU"], M["OFFICE_GL"], col, mullions_x=6, mullions_z=0, parent=root)
        # Side ribbon glass panels
        for sx in (-1.0, 1.0):
            objs.append(make_arch_box(f"{name}_RibS_{fl}_{sx:.0f}", (sx * (width * 0.5 - 0.02), 0.15, fz + 2.10), (0.08, depth - 1.4, 1.88), M["OFFICE_GL"], col, vcol_ao=False))

    # Crown cornice + Rooftop Mechanical Penthouse + AC Chillers + Red Aviation Obstacle Light!
    objs.append(make_arch_box(f"{name}_Crown", (0, 0.0, tot_h + 0.55), (width + 0.28, depth + 0.24, 1.10), M["GRANITE"], col, uv_tile=2.2, bevel=0.025))
    objs.append(make_arch_box(f"{name}_Mech",  (0.0, 0.6, tot_h + 2.15), (6.8, 4.6, 2.40), M["OFFICE_ALU"], col, bevel=0.02))
    for ci, cx_c in enumerate([-2.2, 0.0, 2.2]):
        objs.append(make_arch_box(f"{name}_Chiller_{ci}", (cx_c, -2.6, tot_h + 1.55), (1.4, 1.2, 1.10), M["WHITE_TRIM"], col, bevel=0.02))
    objs.append(make_cyl(f"{name}_BeaconPole", (3.2, 2.4, tot_h + 4.15), 0.04, 1.80, M["IRON"], col, segs=6))
    objs.append(make_cyl(f"{name}_BeaconRed",  (3.2, 2.4, tot_h + 5.10), 0.12, 0.20, M["BEACON_RED"], col, segs=8))
    parent_all(objs, root)
    return root


# ---------------------------------------------------------------------------
# 3. KONBINI + AUTHENTIC 5-SPACE FRONT ASPHALT PARKING LOT (コンビニ駐車場!)
# ---------------------------------------------------------------------------

VEH_LAPIN_GLB = os.path.join(REPO, "assets", "vehicles_jp_3ds", "veh_jp_lapin_3ds.glb")
VEH_TAXI_GLB  = os.path.join(REPO, "assets", "vehicles_jp_3ds", "veh_jp_taxi_crown_3ds.glb")
VEH_CROWN_GLB = os.path.join(REPO, "assets", "vehicles_jp_3ds", "veh_jp_crown_sedan_3ds.glb")


def build_kei_car(M, name, loc, rot_z, body_mat, col, parent=None, glb_path=None):
    """
    Places a genuinely sculpted Japanese low-poly vehicle (Suzuki Alto Lapin or Toyota Crown)
    imported cleanly from assets/vehicles_jp_3ds/ (zero boxy placeholders!).
    """
    src = glb_path if glb_path else (VEH_LAPIN_GLB if body_mat == M["KEI_WHITE"] else VEH_CROWN_GLB)
    root = make_parent_empty(name, loc, rot_z, col)
    ao_sx, ao_sy = (3.6, 1.75) if src == VEH_LAPIN_GLB else (4.7, 1.95)
    ao = add_ao(M, f"{name}_AO", 0, 0, 0, ao_sx, ao_sy, col)
    ao.parent = root
    if os.path.exists(src):
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=src)
        for o in list(bpy.context.scene.objects):
            if o not in before:
                link_c(o, col)
                if o.parent is None:
                    o.parent = root
                    o.location = (0.0, 0.0, 0.0)
                    # Sculpted vehicle GLBs face -X; align cleanly with rot_z (+X convention of parking stalls)
                    o.rotation_mode = "XYZ"
                    o.rotation_euler = (0.0, 0.0, math.pi)
    if parent:
        root.parent = parent
    return root


def build_konbini_with_parking(M, name, loc, rot_z, col):
    """
    Authentic Nagoya Konbini set back behind a 5-space front asphalt parking lot!
    Origin (0, 0, 0) = center of parking apron at sidewalk edge (Y = 0), extending +Y to +14.5m!
    """
    root = make_parent_empty(name, loc, rot_z, col)
    lot_w, lot_d = 16.4, 8.2
    objs = []

    # 1. Asphalt parking lot surface (slightly above road curb at Z=0.06m with gentle entrance ramp!)
    objs.append(make_arch_box(f"{name}_LotAsp", (0, lot_d * 0.5, 0.03), (lot_w, lot_d, 0.06), M["ASPHALT_PK"], col, uv_tile=3.0, vcol_ao=False))
    # Raised stone pedestrian walkway right in front of the Konbini doors (Y = 7.4..9.0)
    objs.append(make_arch_box(f"{name}_Walkway", (0, 8.2, 0.09), (lot_w, 1.65, 0.18), M["SIDEWALK"], col, uv_tile=2.0, bevel=0.015))
    # 5 Crisp Painted White Parking Stalls + Concrete Wheel Stops (Kuruma-dome!)
    stall_w = 2.65
    for si in range(6):
        sx = -6.6 + si * stall_w
        objs.append(make_arch_box(f"{name}_Line_{si}", (sx, 4.9, 0.068), (0.10, 4.8, 0.01), M["PAINT_WHITE"], col, vcol_ao=False))
        if si < 5:
            cx_s = sx + stall_w * 0.5
            # Twin concrete wheel stops (kuruma-dome) at back of each stall!
            for dx_w in (-0.52, 0.52):
                objs.append(make_arch_box(f"{name}_Stop_{si}_{dx_w:.1f}", (cx_s + dx_w, 6.65, 0.11), (0.58, 0.16, 0.11), M["GRANITE"], col, bevel=0.015))
    # Side steel safety bollards + Konbini tall illuminated pole sign at the street corner!
    for bi, bx in enumerate([-7.6, -5.0, 5.0, 7.6]):
        objs.append(make_cyl(f"{name}_Bol_{bi}", (bx, 0.45, 0.42), 0.055, 0.78, M["PIPE_ALU"], col, segs=8))
        objs.append(make_cyl(f"{name}_BolY_{bi}", (bx, 0.45, 0.65), 0.058, 0.14, M["TENJI"], col, segs=8))
    # Tall Konbini roadside pylon sign (classic Japanese parking lot marker!)
    objs.append(make_cyl(f"{name}_PylonP", (-7.4, 0.9, 3.1), 0.12, 6.2, M["WHITE_TRIM"], col, segs=10))
    objs.append(make_arch_box(f"{name}_PylonBox", (-7.4, 0.9, 5.4), (1.85, 0.38, 1.35), M["KONBINI_FS"], col, bevel=0.02, vcol_ao=False))

    # 2 Parked Japanese Kei-Cars in stalls #1 and #4!
    build_kei_car(M, f"{name}_Kei0", (-5.28, 4.75, 0.06), math.radians(90), M["KEI_WHITE"], col, parent=root)
    build_kei_car(M, f"{name}_Kei1", ( 2.68, 4.75, 0.06), math.radians(-88), M["KEI_SILVER"], col, parent=root)

    # 2. The Konbini Store Building (Body shifted to Y=9.24 so full storefront glass & automatic sliding doors sit cleanly IN FRONT!)
    bw, bd, bh = 14.4, 6.2, 3.65
    by = 9.24 + bd * 0.5
    objs.append(make_arch_box(f"{name}_Body", (0, by, 0.18 + bh * 0.5), (bw, bd, bh), M["PLASTER"], col, uv_tile=2.4, bevel=0.018, vcol_bot=(0.68, 0.68, 0.70)))
    objs.append(make_arch_box(f"{name}_Plinth", (0, by, 0.18 + 0.35), (bw + 0.08, bd + 0.08, 0.70), M["DADO_TILE"], col, uv_tile=1.8))
    # Bright wraparound Japanese Konbini fascia canopy!
    objs.append(make_arch_box(f"{name}_Canopy", (0, 8.78, 0.18 + 3.18), (bw + 0.65, 1.55, 0.72), M["KONBINI_FS"], col, bevel=0.015, vcol_ao=False))
    # Wide street-visible glowing Konbini storefront w/ central automatic glass sliding double doors (glass at Y=9.14, 6cm IN FRONT of Plinth!)
    shop_mat = M.get("KONBINI_SHOP", M["KONBINI_GL"])
    build_recessed_window(M, f"{name}_FrontGl", 0.0, 8.92, 0.18 + 1.42, 12.0, 2.58, 0.22, M["OFFICE_ALU"], shop_mat, col, mullions_x=5, mullions_z=0, parent=root)
    # Dark entrance mat right in front of the central automatic sliding doors!
    objs.append(make_arch_box(f"{name}_EntryMat", (0.0, 8.62, 0.18 + 0.015), (3.4, 0.78, 0.025), M["IRON"], col, vcol_ao=False))
    # Sorting trash bins (burnable / cans / PET bottles) & umbrella stand outside entrance!
    for ti, tx in enumerate([-5.2, -4.65, -4.1]):
        objs.append(make_arch_box(f"{name}_Bin_{ti}", (tx, 8.48, 0.18 + 0.42), (0.44, 0.42, 0.82), M["WHITE_TRIM"], col, bevel=0.015))
        objs.append(make_arch_box(f"{name}_BinTop_{ti}", (tx, 8.48, 0.18 + 0.85), (0.46, 0.44, 0.08), M["PARK_GRN"] if ti == 1 else M["DADO_TILE"], col))
    # Rooftop AC condensers
    for ci, cx_c in enumerate([-3.5, 0.0, 3.5]):
        objs.append(make_arch_box(f"{name}_RoofAC_{ci}", (cx_c, by, 0.18 + bh + 0.48), (1.35, 1.05, 0.90), M["WHITE_TRIM"], col, bevel=0.02))

    parent_all(objs, root)
    return root


# ---------------------------------------------------------------------------
# 4. STEEL PEDESTRIAN OVERPASS BRIDGE (歩道橋 — Spanning 4-Lane Avenue!)
# ---------------------------------------------------------------------------

def build_pedestrian_overpass(M, name, x_pos, col):
    """
    Iconic Japanese Steel Pedestrian Overpass (Hodokyo, 歩道橋) crossing the 4-lane Nagoya avenue:
      - Span Y = -9.6 .. +9.6 (total 19.2m) at clear height Z = 5.15m (bus clears with 2m to spare!)
      - Twin cylindrical steel support columns on North & South sidewalks (Y = +-8.2)
      - Painted pale-blue-grey steel box girder + side handrails & safety guard panels
      - Twin descending exterior steel staircases landing cleanly onto both North & South sidewalks!
      - Blue Japanese highway destination signboards (tex_overpass_sign.png) mounted on both girder faces!
    """
    root = make_parent_empty(name, (x_pos, 0.0, 0.0), 0.0, col)
    z_deck = 5.25
    span_y = 19.4
    br_w = 2.45
    objs = []

    # 1. Main steel box girder + walkway deck + twin steel guardrails!
    objs.append(make_arch_box(f"{name}_Girder", (0, 0, z_deck), (br_w, span_y, 0.62), M["BRIDGE_STL"], col, bevel=0.02, vcol_bot=(0.66, 0.70, 0.74)))
    objs.append(make_arch_box(f"{name}_WalkSurf", (0, 0, z_deck + 0.32), (br_w - 0.18, span_y - 0.2, 0.04), M["ASPHALT_PK"], col, uv_tile=2.0, vcol_ao=False))
    for sx in (-br_w * 0.5 + 0.06, br_w * 0.5 - 0.06):
        objs.append(make_arch_box(f"{name}_RailT_{sx:.1f}", (sx, 0, z_deck + 1.48), (0.08, span_y, 0.08), M["BRIDGE_STL"], col, vcol_ao=False))
        objs.append(make_arch_box(f"{name}_RailM_{sx:.1f}", (sx, 0, z_deck + 0.92), (0.05, span_y, 0.05), M["BRIDGE_STL"], col, vcol_ao=False))
        objs.append(make_arch_box(f"{name}_Panel_{sx:.1f}", (sx, 0, z_deck + 0.68), (0.04, span_y, 0.56), M["PIPE_ALU"], col, vcol_ao=False))
        for pi in range(13):
            py = -span_y * 0.48 + span_y * 0.96 * (pi / 12.0)
            objs.append(make_arch_box(f"{name}_Post_{sx:.1f}_{pi}", (sx, py, z_deck + 0.92), (0.07, 0.07, 1.18), M["BRIDGE_STL"], col, vcol_ao=False))

    # 2. Twin Steel Support Piers on North & South Sidewalks (Y = +-8.4, completely clear of all 4 lanes!)
    for sy in (-8.4, 8.4):
        objs.append(add_ao(M, f"{name}_PierAO_{sy:.1f}", 0, sy, 0.18, 2.2, 1.4, col))
        objs.append(make_arch_box(f"{name}_Cap_{sy:.1f}", (0, sy, z_deck - 0.52), (br_w + 0.3, 0.65, 0.48), M["BRIDGE_STL"], col, bevel=0.02))
        for sx in (-0.82, 0.82):
            objs.append(make_cyl(f"{name}_Col_{sy:.1f}_{sx:.1f}", (sx, sy, 0.18 + (z_deck - 0.72) * 0.5), 0.24, z_deck - 0.72, M["BRIDGE_STL"], col, segs=12))
            objs.append(make_arch_box(f"{name}_Base_{sy:.1f}_{sx:.1f}", (sx, sy, 0.38), (0.64, 0.64, 0.40), M["GRANITE"], col, bevel=0.02))

    # 3. Descending Steel Staircases along BOTH North (Y = +9.4) & South (Y = -9.4) sidewalks!
    for sy_sgn, tag in [(1.0, "N"), (-1.0, "S")]:
        sy_st = sy_sgn * 9.35
        # Landing platform at top
        objs.append(make_arch_box(f"{name}_LandT_{tag}", (1.1, sy_st, z_deck), (2.4, 2.1, 0.36), M["BRIDGE_STL"], col, bevel=0.015))
        # Sloped stair flight descending East (+X from X=2.1 down to X=9.4 onto sidewalk Z=0.18!)
        n_steps = 16
        x_top, x_bot = 2.1, 9.6
        for st in range(n_steps):
            t = st / float(n_steps)
            stx = x_top + (x_bot - x_top) * t
            stz = (z_deck + 0.14) * (1.0 - t) + 0.22 * t
            objs.append(make_arch_box(f"{name}_Stp_{tag}_{st:02d}", (stx, sy_st, stz), (0.52, 1.75, 0.14), M["BRIDGE_STL"], col, vcol_ao=False))
        # Diagonal stair stringer beams & handrails!
        for dy_r in (-0.88, 0.88):
            objs.append(make_tube(f"{name}_Str_{tag}_{dy_r:.1f}", (x_top, sy_st + dy_r, z_deck - 0.15), (x_bot, sy_st + dy_r, 0.22), 0.11, M["BRIDGE_STL"], col, segs=4))
            objs.append(make_tube(f"{name}_Hnd_{tag}_{dy_r:.1f}", (x_top, sy_st + dy_r, z_deck + 1.15), (x_bot, sy_st + dy_r, 1.18), 0.04, M["PIPE_ALU"], col, segs=6))
        # Mid-stair support pillar
        objs.append(make_cyl(f"{name}_MidCol_{tag}", (5.8, sy_st, 1.35), 0.14, 2.50, M["BRIDGE_STL"], col, segs=8))

    # 4. Iconic Blue Japanese Road Destination Signs mounted on West (-X) & East (+X) faces over each carriageway!
    for sx_sgn, ftag in [(-1.0, "W"), (1.0, "E")]:
        for sy_c, ltag in [(3.8, "N"), (-3.8, "S")]:
            sbm = bmesh.new()
            uv_l = sbm.loops.layers.uv.verify()
            sw, sh = 3.6, 1.65
            vs = [sbm.verts.new((0, -sw * 0.5, -sh * 0.5)), sbm.verts.new((0, sw * 0.5, -sh * 0.5)),
                  sbm.verts.new((0, sw * 0.5, sh * 0.5)), sbm.verts.new((0, -sw * 0.5, sh * 0.5))]
            f = sbm.faces.new(vs if sx_sgn > 0 else list(reversed(vs)))
            for lp in f.loops:
                u = (lp.vert.co.y + sw * 0.5) / sw
                if sx_sgn < 0:
                    u = 1.0 - u
                v = (lp.vert.co.z + sh * 0.5) / sh
                lp[uv_l].uv = (u, v)
            objs.append(finish_mesh(f"{name}_Sign_{ftag}_{ltag}", sbm, M["BRIDGE_SG"], col, loc=(sx_sgn * (br_w * 0.5 + 0.08), sy_c, z_deck + 0.75)))

    parent_all(objs, root)
    return root


# ---------------------------------------------------------------------------
# 5. TRADITIONAL JAPANESE WALLED HOUSE (一戸建て + ブロック塀 & 門!)
# ---------------------------------------------------------------------------

def build_walled_ikkodate(M, name, loc, rot_z, col, seed=5):
    """
    Traditional Japanese residence behind an authentic concrete-block privacy garden wall (burokku-bei)
    capped with miniature kawara roof tiles, wooden sliding garden gate (mon) & overhanging zelkova tree!
    """
    root = make_parent_empty(name, loc, rot_z, col)
    w_lot, d_lot = 9.4, 8.6
    objs = [add_ao(M, f"{name}_AO", 0, 0.8, 0, w_lot + 0.8, d_lot + 0.8, col)]

    # Inner garden gravel courtyard
    objs.append(make_arch_box(f"{name}_Garden", (0, 0.2, 0.06), (w_lot - 0.3, d_lot - 0.3, 0.12), M["PARK_DIRT"], col, uv_tile=2.2, vcol_ao=False))

    # Perimeter Concrete-Block Privacy Wall (Burokku-bei, H = 1.75m!) capped w/ dark Kawara coping tiles!
    yf = -d_lot * 0.5
    # Front wall split for recessed wooden sliding garden gate (Mon) at X = -2.2
    for tag, wx, ww in [("FL", -3.9, 1.6), ("FR", 1.5, 6.4)]:
        objs.append(make_arch_box(f"{name}_Wall_{tag}", (wx, yf, 0.88), (ww, 0.24, 1.76), M["BLOCK_WALL"], col, uv_tile=1.6, bevel=0.012, vcol_bot=(0.56, 0.56, 0.54)))
        objs.append(make_arch_box(f"{name}_Cap_{tag}",  (wx, yf, 1.80), (ww + 0.08, 0.36, 0.12), M["KAWARA"], col, uv_tile=1.2, bevel=0.015))
    # Left & Right side privacy walls
    for sx in (-w_lot * 0.5, w_lot * 0.5):
        objs.append(make_arch_box(f"{name}_SideW_{sx:.1f}", (sx, 0.0, 0.88), (0.24, d_lot, 1.76), M["BLOCK_WALL"], col, uv_tile=1.6, bevel=0.01))
        objs.append(make_arch_box(f"{name}_SideC_{sx:.1f}", (sx, 0.0, 1.80), (0.36, d_lot + 0.1, 0.12), M["KAWARA"], col, uv_tile=1.2))
    # Traditional Wooden Garden Gate (Mon) w/ timber posts & tiny kawara rooflet!
    gx = -2.3
    for dx in (-0.85, 0.85):
        objs.append(make_arch_box(f"{name}_GateP_{dx:.1f}", (gx + dx, yf, 1.15), (0.16, 0.22, 2.30), M["WOOD_DARK"], col, bevel=0.01))
    objs.append(make_arch_box(f"{name}_GateDoor", (gx, yf + 0.06, 0.92), (1.55, 0.08, 1.72), M["WOOD_WARM"], col, uv_tile=1.4, bevel=0.008))
    build_curved_kawara_eave(M, f"{name}_GateRoofF", gx, yf - 0.22, 2.52, 2.35, 0.58, 0.22, M["KAWARA"], col, rafters=False, ridge_cap=True, parent=root)
    build_curved_kawara_eave(M, f"{name}_GateRoofB", gx, yf + 0.22, 2.52, 2.35, 0.58, 0.22, M["KAWARA"], col, rafters=False, flip_y=True, parent=root)

    # Traditional 2-Story Japanese House set back inside the walled garden (Y = +1.4)
    hw, hd = 7.4, 5.2
    hy = 1.4
    hyf = hy - hd * 0.5
    objs.append(make_arch_box(f"{name}_1F", (0, hy, 1.50), (hw, hd, 2.85), M["WOOD_DARK"], col, uv_tile=2.2, vcol_bot=(0.56, 0.54, 0.52)))
    objs.append(make_arch_box(f"{name}_2F", (0, hy + 0.10, 4.10), (hw - 0.2, hd - 0.2, 2.40), M["PLASTER"], col, uv_tile=2.6))
    build_recessed_window(M, f"{name}_W1", 1.2, hyf, 1.45, 2.8, 1.85, 0.18, M["WOOD_DARK"], M["SHOJI"], col, mullions_x=2, mullions_z=2, has_shutter_box=True, parent=root)
    build_recessed_window(M, f"{name}_W2L", -1.6, hyf + 0.10, 4.10, 1.8, 1.28, 0.16, M["WOOD_DARK"], M["WIN_2F"], col, mullions_x=1, mullions_z=1, has_shutter_box=True, parent=root)
    build_recessed_window(M, f"{name}_W2R",  1.6, hyf + 0.10, 4.10, 1.8, 1.28, 0.16, M["WOOD_DARK"], M["WIN_2F"], col, mullions_x=1, mullions_z=1, has_shutter_box=True, parent=root)
    build_curved_kawara_eave(M, f"{name}_Hisashi", 0, hyf - 0.52, 3.05, hw + 0.6, 1.15, 0.36, M["KAWARA"], col, rafters=True, parent=root)
    build_curved_kawara_eave(M, f"{name}_RoofF", 0, hy - 1.45, 6.85, hw + 1.3, 3.65, 1.48, M["KAWARA"], col, rafters=True, ridge_cap=True, parent=root)
    build_curved_kawara_eave(M, f"{name}_RoofB", 0, hy + 1.45, 6.85, hw + 1.3, 3.65, 1.48, M["KAWARA"], col, rafters=False, flip_y=True, parent=root)
    build_rain_downspout(M, f"{name}_Amadoi", -hw * 0.5 - 0.05, hyf, 0.12, 5.25, col, parent=root)

    parent_all(objs, root)
    # Place garden alpha-cutout zelkova tree in world coordinates peeking right over the garden wall!
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    tx = loc[0] + 2.6 * ca - (-2.5) * sa
    ty = loc[1] + 2.6 * sa + (-2.5) * ca
    build_alpha_zelkova_tree(M, f"{name}_GardenTree", tx, ty, loc[2] + 0.12, col, scale=0.86, seed=seed)
    return root


# ---------------------------------------------------------------------------
# 6. SMALL NEIGHBORHOOD TEMPLE / SHRINE PRECINCT (小さな神社・お寺!)
# ---------------------------------------------------------------------------

def build_small_temple(M, name, loc, rot_z, col):
    """
    Quiet Nagoya neighborhood temple/shrine precinct:
      - Stone ishigaki perimeter wall + stone steps + gravel courtyard
      - Muted vermilion Torii gate + stone Toro lanterns + Temizuya water basin pavilion
      - Raised cedar Hondo / Haiden prayer hall with curved kawara roof, wooden steps & saisen-bako!
    """
    root = make_parent_empty(name, loc, rot_z, col)
    pw, pd = 16.0, 13.5
    objs = [add_ao(M, f"{name}_AO", 0, 0, 0, pw + 1.0, pd + 1.0, col)]

    # Raised gravel precinct terrace (+0.36m above sidewalk) w/ low stone ishigaki wall!
    objs.append(make_arch_box(f"{name}_Terrace", (0, 0.4, 0.18), (pw, pd - 0.6, 0.36), M["PARK_DIRT"], col, uv_tile=2.6, vcol_ao=False))
    # Stone entrance stairs at Y = -pd*0.5
    yf = -pd * 0.5 + 0.4
    for si in range(3):
        objs.append(make_arch_box(f"{name}_Step_{si}", (0, yf - 0.65 + si * 0.34, 0.06 + si * 0.12), (3.4, 0.36, 0.12), M["GRANITE"], col, bevel=0.012))
    # Low stone perimeter walls flanking steps
    for tag, wx, ww in [("WL", -4.8, 6.2), ("WR", 4.8, 6.2)]:
        objs.append(make_arch_box(f"{name}_Wall_{tag}", (wx, yf, 0.62), (ww, 0.36, 0.88), M["BLOCK_WALL"], col, uv_tile=1.8, bevel=0.015))
        objs.append(make_arch_box(f"{name}_Cap_{tag}",  (wx, yf, 1.10), (ww + 0.08, 0.44, 0.10), M["GRANITE"], col, bevel=0.01))

    # Stone flagged approach path (sando) from Torii to Hondo hall
    objs.append(make_arch_box(f"{name}_Sando", (0, -0.8, 0.37), (2.4, 8.6, 0.03), M["SIDEWALK"], col, uv_tile=2.0, vcol_ao=False))

    # Muted Vermilion Torii Gate right at the top of the stone steps!
    ty = yf + 0.85
    for dx in (-1.35, 1.35):
        objs.append(make_cyl(f"{name}_ToriiP_{dx:.1f}", (dx, ty, 0.36 + 1.75), 0.13, 3.50, M["TORII"], col, segs=10))
        objs.append(make_cyl(f"{name}_ToriiB_{dx:.1f}", (dx, ty, 0.36 + 0.24), 0.18, 0.48, M["GRANITE"], col, segs=10))
    objs.append(make_arch_box(f"{name}_Kasagi", (0, ty, 0.36 + 3.52), (3.95, 0.32, 0.22), M["TORII"], col, bevel=0.02))
    objs.append(make_arch_box(f"{name}_KasCap", (0, ty, 0.36 + 3.66), (4.12, 0.38, 0.10), M["IRON"], col, bevel=0.015))
    objs.append(make_arch_box(f"{name}_Nuki",   (0, ty, 0.36 + 2.94), (3.40, 0.18, 0.16), M["TORII"], col, bevel=0.015))
    objs.append(make_arch_box(f"{name}_Plaque", (0, ty, 0.36 + 3.24), (0.44, 0.22, 0.50), M["WOOD_DARK"], col, bevel=0.01))

    # Pair of Stone Toro Lanterns flanking the path
    for dx in (-2.1, 2.1):
        ly = ty + 2.6
        objs.append(make_arch_box(f"{name}_ToroB_{dx:.1f}", (dx, ly, 0.36 + 0.22), (0.56, 0.56, 0.44), M["GRANITE"], col, bevel=0.02))
        objs.append(make_cyl(f"{name}_ToroP_{dx:.1f}", (dx, ly, 0.36 + 0.88), 0.12, 0.88, M["GRANITE"], col, segs=8))
        objs.append(make_arch_box(f"{name}_ToroG_{dx:.1f}", (dx, ly, 0.36 + 1.48), (0.36, 0.36, 0.36), M["LANTERN"], col, vcol_ao=False))
        objs.append(make_arch_box(f"{name}_ToroC_{dx:.1f}", (dx, ly, 0.36 + 1.76), (0.72, 0.72, 0.16), M["KAWARA"], col, bevel=0.03))

    # Temizuya (Covered Stone Water Purification Basin Pavilion on right side!)
    tx_w, ty_w = 4.2, ty + 2.1
    objs.append(make_arch_box(f"{name}_Basin", (tx_w, ty_w, 0.36 + 0.42), (1.35, 0.88, 0.72), M["GRANITE"], col, bevel=0.02))
    objs.append(make_arch_box(f"{name}_Water", (tx_w, ty_w, 0.36 + 0.76), (1.12, 0.66, 0.04), M["WATER"], col, vcol_ao=False))
    for dx in (-0.95, 0.95):
        for dy in (-0.75, 0.75):
            objs.append(make_cyl(f"{name}_TemP_{dx:.1f}_{dy:.1f}", (tx_w + dx, ty_w + dy, 0.36 + 1.15), 0.075, 2.30, M["WOOD_DARK"], col, segs=8))
    build_curved_kawara_eave(M, f"{name}_TemRF", tx_w, ty_w - 0.55, 0.36 + 2.85, 2.75, 1.35, 0.46, M["KAWARA"], col, rafters=True, ridge_cap=True, parent=root)
    build_curved_kawara_eave(M, f"{name}_TemRB", tx_w, ty_w + 0.55, 0.36 + 2.85, 2.75, 1.35, 0.46, M["KAWARA"], col, rafters=False, flip_y=True, parent=root)

    # Raised Cedar Hondo / Haiden Main Prayer Hall (Y = +3.2) w/ Sweeping Curved Kawara Roof!
    hy = 3.2
    hw, hd = 6.6, 4.6
    objs.append(make_arch_box(f"{name}_HallBase", (0, hy, 0.36 + 0.32), (hw + 0.8, hd + 0.8, 0.64), M["GRANITE"], col, uv_tile=1.8, bevel=0.02))
    objs.append(make_arch_box(f"{name}_HallBody", (0, hy, 0.36 + 2.15), (hw, hd, 3.05), M["WOOD_DARK"], col, uv_tile=2.2, vcol_bot=(0.56, 0.54, 0.52)))
    # Wooden verandah & wooden offering box (saisen-bako) + warm glowing interior doors
    objs.append(make_arch_box(f"{name}_Veranda", (0, hy - hd * 0.5 - 0.55, 0.36 + 0.62), (hw + 0.6, 1.15, 0.14), M["WOOD_WARM"], col, bevel=0.012))
    build_recessed_window(M, f"{name}_HallDoor", 0.0, hy - hd * 0.5, 0.36 + 1.95, 3.2, 2.30, 0.28, M["WOOD_DARK"], M["SHOJI"], col, mullions_x=3, mullions_z=2, parent=root)
    objs.append(make_arch_box(f"{name}_Saisen", (0, hy - hd * 0.5 - 0.42, 0.36 + 1.05), (1.35, 0.62, 0.72), M["WOOD_WARM"], col, bevel=0.015))
    for si in range(3):
        objs.append(make_arch_box(f"{name}_HStep_{si}", (0, hy - hd * 0.5 - 1.55 + si * 0.28, 0.36 + 0.10 + si * 0.18), (2.2, 0.32, 0.18), M["WOOD_WARM"], col, bevel=0.01))
    # Sweeping temple curved kawara roof!
    build_curved_kawara_eave(M, f"{name}_RoofF", 0, hy - 1.55, 0.36 + 5.65, hw + 2.2, 3.95, 1.85, M["KAWARA"], col, rafters=True, ridge_cap=True, parent=root)
    build_curved_kawara_eave(M, f"{name}_RoofB", 0, hy + 1.55, 0.36 + 5.65, hw + 2.2, 3.95, 1.85, M["KAWARA"], col, rafters=False, flip_y=True, parent=root)

    parent_all(objs, root)
    # 3 Sacred Alpha-Cutout Zelkova Trees framing the temple precinct!
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    for ti, (lx, ly, sc, sd) in enumerate([(-6.0, 2.8, 1.24, 31), (6.0, 3.4, 1.18, 37), (-5.8, -3.2, 1.02, 41)]):
        wx = loc[0] + lx * ca - ly * sa
        wy = loc[1] + lx * sa + ly * ca
        build_alpha_zelkova_tree(M, f"{name}_Tree_{ti}", wx, wy, loc[2] + 0.36, col, scale=sc, seed=sd)
    return root


# ---------------------------------------------------------------------------
# 7. SMALL NAGOYA URBAN NEIGHBORHOOD PARK (栄児童公園!)
# ---------------------------------------------------------------------------

def build_neighborhood_park(M, name, loc, rot_z, col, w=16.5, d=12.5):
    """
    Authentic Japanese neighborhood pocket park (Jido-koen):
      - Classic low white/green steel pipe perimeter fence w/ staggered pedestrian gate
      - Compacted ochre-grey play ground + planted grass borders
      - Slatted wooden shade pergola + cedar park benches + stone drinking fountain (mizunomi-ba)
      - Compact stainless/painted park slide + wooden sandbox + park clock post + 4 alpha-cutout Zelkova trees!
    """
    root = make_parent_empty(name, loc, rot_z, col)
    objs = []
    # Park gravel court + perimeter lawn borders
    objs.append(make_arch_box(f"{name}_Dirt", (0, 0, 0.04), (w - 1.6, d - 1.6, 0.08), M["PARK_DIRT"], col, uv_tile=2.8, vcol_ao=False))
    for tag, bx, by, bw, bd in [
        ("GL", -w * 0.5 + 0.7, 0, 1.4, d), ("GR", w * 0.5 - 0.7, 0, 1.4, d),
        ("GB", 0, d * 0.5 - 0.7, w, 1.4),
    ]:
        objs.append(make_arch_box(f"{name}_{tag}", (bx, by, 0.06), (bw, bd, 0.12), M["GRASS_MUTE"], col, uv_tile=2.2, vcol_ao=False))

    # Low classic Japanese white/green steel pipe fence along street edge (-Y) with 3m central entry gap!
    yf = -d * 0.5 + 0.2
    for tag, fx, fw in [("FL", -4.8, 6.2), ("FR", 4.8, 6.2)]:
        objs.append(make_arch_box(f"{name}_FTop_{tag}", (fx, yf, 0.76), (fw, 0.05, 0.05), M["PARK_GRN"], col, vcol_ao=False))
        objs.append(make_arch_box(f"{name}_FMid_{tag}", (fx, yf, 0.42), (fw, 0.04, 0.04), M["WHITE_TRIM"], col, vcol_ao=False))
        for pi in range(5):
            px = fx - fw * 0.5 + fw * (pi / 4.0)
            objs.append(make_cyl(f"{name}_FP_{tag}_{pi}", (px, yf, 0.42), 0.032, 0.84, M["PARK_GRN"], col, segs=6))
    # Staggered anti-bicycle entry bollards at park entrance!
    for bx in (-0.85, 0.0, 0.85):
        objs.append(make_cyl(f"{name}_EntBol_{bx:.1f}", (bx, yf + 0.15, 0.40), 0.042, 0.80, M["WHITE_TRIM"], col, segs=8))

    # Wooden Shade Pergola + 2 Park Benches (East side of park)
    px_p, py_p = 4.2, 2.2
    for dx in (-1.65, 1.65):
        for dy in (-1.25, 1.25):
            objs.append(make_arch_box(f"{name}_PergP_{dx:.1f}_{dy:.1f}", (px_p + dx, py_p + dy, 1.32), (0.14, 0.14, 2.64), M["WOOD_DARK"], col, bevel=0.01))
    for dy in (-1.25, 1.25):
        objs.append(make_arch_box(f"{name}_PergB_{dy:.1f}", (px_p, py_p + dy, 2.68), (3.8, 0.12, 0.16), M["WOOD_DARK"], col))
    for si in range(9):
        sx = px_p - 1.75 + 3.5 * (si / 8.0)
        objs.append(make_arch_box(f"{name}_PergSl_{si}", (sx, py_p, 2.80), (0.07, 2.9, 0.10), M["WOOD_WARM"], col))
    for bi, by_b in enumerate([py_p - 0.55, py_p + 0.55]):
        objs.append(make_arch_box(f"{name}_Bench_{bi}", (px_p, by_b, 0.44), (2.1, 0.46, 0.08), M["WOOD_WARM"], col, bevel=0.01))
        for lx in (-0.8, 0.8):
            objs.append(make_arch_box(f"{name}_BLeg_{bi}_{lx:.1f}", (px_p + lx, by_b, 0.22), (0.08, 0.42, 0.44), M["IRON"], col))

    # Stone Drinking Fountain (Mizunomi-ba) & Park Clock Pole!
    objs.append(make_cyl(f"{name}_Fount", (-1.8, -3.2, 0.45), 0.24, 0.90, M["GRANITE"], col, segs=10, r2=0.30))
    objs.append(make_cyl(f"{name}_FountTap", (-1.8, -3.2, 0.95), 0.03, 0.12, M["PIPE_ALU"], col, segs=6))
    objs.append(make_cyl(f"{name}_ClockP", (2.2, -3.8, 1.65), 0.065, 3.30, M["PARK_GRN"], col, segs=8))
    objs.append(make_cyl(f"{name}_ClockF", (2.2, -3.8, 3.35), 0.34, 0.14, M["WHITE_TRIM"], col, segs=16, rot=(math.pi * 0.5, 0, 0)))

    # Compact Park Slide + Wooden Sandbox (West side of park)
    sx_s, sy_s = -4.2, 1.4
    objs.append(make_arch_box(f"{name}_Sandbox", (sx_s, sy_s - 2.6, 0.16), (3.2, 2.4, 0.28), M["WOOD_WARM"], col, bevel=0.015))
    objs.append(make_arch_box(f"{name}_SandIn",  (sx_s, sy_s - 2.6, 0.26), (2.8, 2.0, 0.10), M["PARCEL"], col, vcol_ao=False))
    objs.append(make_arch_box(f"{name}_SlidePl", (sx_s - 1.2, sy_s, 1.35), (0.90, 0.85, 0.10), M["PARK_GRN"], col))
    for dx in (-0.4, 0.4):
        for dy in (-0.38, 0.38):
            objs.append(make_cyl(f"{name}_SlP_{dx:.1f}_{dy:.1f}", (sx_s - 1.2 + dx, sy_s + dy, 0.68), 0.035, 1.36, M["PARK_GRN"], col, segs=6))
    objs.append(make_tube(f"{name}_SlideChute", (sx_s - 0.75, sy_s, 1.32), (sx_s + 1.45, sy_s, 0.28), 0.26, M["PIPE_ALU"], col, segs=6))

    parent_all(objs, root)
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    for ti, (lx, ly, sc, sd) in enumerate([(-6.4, 4.2, 1.16, 51), (6.5, 4.0, 1.12, 57), (-6.6, -4.2, 0.98, 63), (6.6, -4.0, 1.04, 69)]):
        wx = loc[0] + lx * ca - ly * sa
        wy = loc[1] + lx * sa + ly * ca
        build_alpha_zelkova_tree(M, f"{name}_Tree_{ti}", wx, wy, loc[2] + 0.08, col, scale=sc, seed=sd)
    return root


# ---------------------------------------------------------------------------
# 8. HERO PILOT MACHIYA & KISSA (REUSED AT FULL PILOT DETAIL!)
# ---------------------------------------------------------------------------

def build_hero_machiya(M, name, loc, rot_z, col):
    root = make_parent_empty(name, loc, rot_z, col)
    w, d = 8.4, 6.2
    yf = -d * 0.5
    objs = [
        add_ao(M, f"{name}_AO", 0, -0.15, 0, w + 1.8, d + 1.8, col),
        make_arch_box(f"{name}_Plinth", (0, 0, 0.22), (w + 0.12, d + 0.12, 0.44), M["DADO_TILE"], col, uv_tile=1.6, bevel=0.015, vcol_bot=(0.52, 0.52, 0.54)),
        make_arch_box(f"{name}_Step",   (-1.5, yf - 0.28, 0.09), (2.4, 0.52, 0.18), M["GRANITE"], col, uv_tile=1.4, bevel=0.018),
        make_arch_box(f"{name}_1F",     (0, 0.14, 1.62), (w - 0.10, d - 0.28, 2.84), M["WOOD_DARK"], col, uv_tile=2.4, vcol_bot=(0.56, 0.54, 0.52)),
        make_arch_box(f"{name}_Tie",    (0, yf - 0.04, 2.94), (w + 0.22, 0.22, 0.18), M["WOOD_DARK"], col, uv_tile=1.8, bevel=0.012),
    ]
    for px in (-w * 0.5, -2.9, -0.1, w * 0.5):
        objs.append(make_arch_box(f"{name}_P_{px:.1f}", (px, yf - 0.02, 1.62), (0.18, 0.20, 2.88), M["WOOD_DARK"], col, uv_tile=1.4, bevel=0.012))

    # Recessed Koshi Shoji storefront + 15 real 3D vertical cedar slats
    build_recessed_window(M, f"{name}_ShojiBay", 2.0, yf, 1.62, 3.6, 2.08, 0.22, M["WOOD_DARK"], M["SHOJI"], col, mullions_x=3, mullions_z=2, parent=root)
    for si in range(15):
        sx = 2.0 - 1.62 + 3.24 * (si / 14.0)
        objs.append(make_arch_box(f"{name}_Koshi_{si:02d}", (sx, yf + 0.02, 1.62), (0.032, 0.048, 2.02), M["WOOD_DARK"], col, uv_tile=1.0, vcol_ao=False))
    objs.append(make_arch_box(f"{name}_KShelf", (2.0, yf - 0.14, 0.56), (3.78, 0.34, 0.08), M["WOOD_DARK"], col, uv_tile=1.4, bevel=0.012))

    # Recessed entry + 3 curved indigo Noren panels
    build_recessed_window(M, f"{name}_Door", -1.5, yf, 1.38, 2.15, 2.28, 0.26, M["WOOD_DARK"], M["SHOJI"], col, mullions_x=2, mullions_z=3, parent=root)
    objs.append(make_cyl(f"{name}_Rod", (-1.5, yf - 0.24, 2.48), 0.022, 2.45, M["WOOD_DARK"], col, segs=8, rot=(0, math.pi * 0.5, 0)))
    for ni, nx_o in enumerate([-0.74, 0.0, 0.74]):
        nbm = bmesh.new()
        uv_l = nbm.loops.layers.uv.verify()
        pw, ph = 0.68, 0.96
        ua, ub = ni / 3.0, (ni + 1) / 3.0
        rows = [[nbm.verts.new((px, -0.05 * math.sin((j / 4.0) * 2.67), -ph * (j / 4.0))) for px in (-pw * 0.5, 0.0, pw * 0.5)] for j in range(5)]
        for j in range(4):
            for i in range(2):
                f = nbm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
                f.smooth = True
                for lp, (ui, vi) in zip(f.loops, [
                    (ua + (ub - ua) * (i * 0.5), 1.0 - j / 4.0), (ua + (ub - ua) * ((i + 1) * 0.5), 1.0 - j / 4.0),
                    (ua + (ub - ua) * ((i + 1) * 0.5), 1.0 - (j + 1) / 4.0), (ua + (ub - ua) * (i * 0.5), 1.0 - (j + 1) / 4.0),
                ]):
                    lp[uv_l].uv = (ui, vi)
        objs.append(finish_mesh(f"{name}_Noren_{ni}", nbm, M["NOREN"], col, loc=(-1.5 + nx_o, yf - 0.24, 2.46), smooth=True))

    build_curved_kawara_eave(M, f"{name}_Hisashi", 0, yf - 0.65, 3.22, w + 0.65, 1.38, 0.44, M["KAWARA"], col, rafters=True, parent=root)
    objs.append(make_arch_box(f"{name}_2F", (0, 0.16, 4.38), (w - 0.18, d - 0.34, 2.38), M["PLASTER"], col, uv_tile=2.8, vcol_bot=(0.74, 0.72, 0.70), vcol_top=(0.66, 0.68, 0.72)))
    for tz in (3.26, 5.44):
        objs.append(make_arch_box(f"{name}_2B_{tz:.1f}", (0, yf + 0.14, tz), (w + 0.04, 0.14, 0.14), M["WOOD_DARK"], col, uv_tile=1.6, bevel=0.008))
    for px in (-w * 0.5 + 0.08, 0.0, w * 0.5 - 0.08):
        objs.append(make_arch_box(f"{name}_2C_{px:.1f}", (px, yf + 0.14, 4.35), (0.14, 0.14, 2.28), M["WOOD_DARK"], col, uv_tile=1.4))
    build_recessed_window(M, f"{name}_2WL", -2.15, yf + 0.16, 4.36, 1.95, 1.32, 0.18, M["WOOD_DARK"], M["SHOJI"], col, mullions_x=2, mullions_z=1, has_shutter_box=True, parent=root)
    build_recessed_window(M, f"{name}_2WR",  1.85, yf + 0.16, 4.36, 1.95, 1.32, 0.18, M["WOOD_DARK"], M["SHOJI"], col, mullions_x=2, mullions_z=1, has_shutter_box=True, parent=root)
    build_curved_kawara_eave(M, f"{name}_RoofF", 0, -1.65, 7.25, w + 1.40, 4.15, 1.65, M["KAWARA"], col, rafters=True, ridge_cap=True, parent=root)
    build_curved_kawara_eave(M, f"{name}_RoofB", 0,  1.65, 7.25, w + 1.40, 4.15, 1.65, M["KAWARA"], col, rafters=False, flip_y=True, parent=root)
    for sx in (-1.0, 1.0):
        gbm = bmesh.new()
        uv_l = gbm.loops.layers.uv.verify()
        gx = sx * (w * 0.5 - 0.14)
        gf = gbm.faces.new((gbm.verts.new((gx, -2.65, 5.56)), gbm.verts.new((gx, 2.65, 5.56)), gbm.verts.new((gx, 0.0, 7.18))))
        for lp in gf.loops:
            lp[uv_l].uv = (lp.vert.co.y / 2.6, lp.vert.co.z / 2.6)
        objs.append(finish_mesh(f"{name}_Gab_{sx:.0f}", gbm, M["PLASTER"], col))
        objs.append(make_arch_box(f"{name}_Oni_{sx:.0f}", (sx * (w * 0.5 + 0.68), 0.42, 7.42), (0.14, 0.34, 0.38), M["KAWARA"], col, bevel=0.02))
    build_rain_downspout(M, f"{name}_AmL", -w * 0.5 - 0.06, yf - 0.04, 0.0, 5.55, col, parent=root)
    build_rain_downspout(M, f"{name}_AmR",  w * 0.5 + 0.06, yf - 0.04, 0.0, 5.55, col, parent=root)
    # Rear elevation detail windows so backs of buildings look alive from 3/4 aerial views
    for rwx in (-2.0, 2.0):
        objs.append(make_arch_box(f"{name}_RearW2_{rwx:.0f}", (rwx, d * 0.5 - 0.02, 4.35), (1.45, 0.14, 1.15), M["WOOD_DARK"], col, bevel=0.01))
        objs.append(make_arch_box(f"{name}_RearG2_{rwx:.0f}", (rwx, d * 0.5 + 0.04, 4.35), (1.25, 0.04, 0.96), M["WIN_2F"], col, vcol_ao=False))
    parent_all(objs, root)
    return root


def build_hero_kissa(M, name, loc, rot_z, col):
    root = make_parent_empty(name, loc, rot_z, col)
    w, d = 8.6, 6.2
    yf = -d * 0.5
    objs = [
        add_ao(M, f"{name}_AO", 0, -0.15, 0, w + 1.8, d + 1.8, col),
        make_arch_box(f"{name}_1F", (0, 0.16, 1.65), (w, d - 0.32, 3.30), M["DADO_TILE"], col, uv_tile=1.8, bevel=0.015, vcol_bot=(0.56, 0.56, 0.58)),
        make_arch_box(f"{name}_Belt", (0, yf - 0.04, 3.28), (w + 0.22, 0.28, 0.18), M["GRANITE"], col, uv_tile=1.6, bevel=0.02),
        make_arch_box(f"{name}_Step", (2.45, yf - 0.24, 0.08), (1.85, 0.46, 0.16), M["GRANITE"], col, uv_tile=1.2, bevel=0.016),
        make_cyl(f"{name}_Hdl", (2.15, yf + 0.22, 1.15), 0.018, 0.32, M["BRASS"], col, segs=8),
    ]
    build_recessed_window(M, f"{name}_Disp", -1.45, yf, 1.62, 4.25, 2.08, 0.28, M["WOOD_DARK"], M["KISSA_WIN"], col, mullions_x=2, mullions_z=1, parent=root)
    build_recessed_window(M, f"{name}_Door",  2.45, yf, 1.38, 1.55, 2.42, 0.28, M["WOOD_DARK"], M["KISSA_WIN"], col, mullions_x=1, mullions_z=2, parent=root)

    # Scalloped striped canvas awning
    abm = bmesh.new()
    uv_l = abm.loops.layers.uv.verify()
    aw_w, aw_d, aw_drop = 7.4, 1.32, 0.62
    ag = []
    for j in range(7):
        tv = j / 6.0
        ay = yf - aw_d * (tv / 0.80) if tv < 0.80 else yf - aw_d
        az = 3.06 - aw_drop * ((tv / 0.80) ** 1.45) if tv < 0.80 else 3.06 - aw_drop - 0.22 * ((tv - 0.80) / 0.20)
        ag.append([abm.verts.new((-aw_w * 0.5 + aw_w * (i / 10.0), ay, az)) for i in range(11)])
    for j in range(6):
        for i in range(10):
            f = abm.faces.new((ag[j][i], ag[j][i + 1], ag[j + 1][i + 1], ag[j + 1][i]))
            f.smooth = True
            for lp in f.loops:
                lp[uv_l].uv = ((lp.vert.co.x + aw_w * 0.5) / 2.2, (yf - lp.vert.co.y) / 1.5)
    objs.append(finish_mesh(f"{name}_Awning", abm, M["AWNING"], col, smooth=True, vcol_z=(2.2, 3.1), vcol_bot=(0.68, 0.66, 0.64), vcol_top=(0.95, 0.94, 0.92)))
    for bx in (-3.3, 0.0, 3.3):
        objs.append(make_tube(f"{name}_Brk_{bx:.1f}", (bx, yf, 2.25), (bx, yf - aw_d + 0.08, 2.44), 0.022, M["IRON"], col, segs=6))

    # Projecting vintage Kissaten coffee signboard
    sx = -w * 0.5 + 0.35
    objs.append(make_tube(f"{name}_SignAT", (sx, yf, 3.55), (sx, yf - 0.92, 3.55), 0.022, M["IRON"], col, segs=6))
    objs.append(make_tube(f"{name}_SignAB", (sx, yf, 3.05), (sx, yf - 0.65, 3.55), 0.016, M["IRON"], col, segs=6))
    objs.append(make_arch_box(f"{name}_SignB", (sx, yf - 0.56, 3.22), (0.07, 0.64, 0.56), M["WOOD_DARK"], col, bevel=0.012))
    for side_s in (-1.0, 1.0):
        sbm = bmesh.new()
        uv_l = sbm.loops.layers.uv.verify()
        vs = [sbm.verts.new((0, -0.26, -0.22)), sbm.verts.new((0, 0.26, -0.22)), sbm.verts.new((0, 0.26, 0.22)), sbm.verts.new((0, -0.26, 0.22))]
        sf = sbm.faces.new(vs if side_s > 0 else list(reversed(vs)))
        for lp, uv in zip(sf.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            lp[uv_l].uv = uv
        objs.append(finish_mesh(f"{name}_SignF_{side_s:.0f}", sbm, M["SIGN_KISSA"], col, loc=(sx + side_s * 0.042, yf - 0.56, 3.22)))

    # 2F Plaster + 3 Recessed Curtained Windows w/ Iron Juliet Rails + Mansard + Dormer!
    objs.append(make_arch_box(f"{name}_2F", (0, 0.14, 4.78), (w - 0.06, d - 0.28, 2.95), M["PLASTER"], col, uv_tile=2.6, vcol_bot=(0.76, 0.74, 0.72), vcol_top=(0.68, 0.70, 0.74)))
    for px in (-w * 0.5 + 0.12, w * 0.5 - 0.12):
        objs.append(make_arch_box(f"{name}_Pil_{px:.1f}", (px, yf + 0.04, 4.78), (0.34, 0.18, 2.95), M["GRANITE"], col, uv_tile=1.8, bevel=0.014))
    objs.append(make_arch_box(f"{name}_Corn", (0, yf - 0.08, 6.22), (w + 0.34, 0.38, 0.24), M["GRANITE"], col, uv_tile=1.6, bevel=0.022))
    for wi, wx in enumerate([-2.6, 0.0, 2.6]):
        build_recessed_window(M, f"{name}_2W_{wi}", wx, yf + 0.02, 4.86, 1.56, 1.48, 0.18, M["WOOD_DARK"], M["WIN_2F"], col, mullions_x=1, mullions_z=1, has_rail=True, parent=root)
    build_curved_kawara_eave(M, f"{name}_Mans", 0, yf + 0.65, 8.05, w + 0.45, 2.25, 1.78, M["KAWARA"], col, rafters=False, ridge_cap=True, parent=root)
    objs.append(make_arch_box(f"{name}_Deck", (0, 0.5, 7.15), (w - 0.2, d - 1.4, 1.80), M["KAWARA"], col, uv_tile=2.2))
    objs.append(make_arch_box(f"{name}_Dorm", (0, yf + 0.32, 7.18), (1.65, 1.25, 1.22), M["PLASTER"], col, uv_tile=1.8, bevel=0.015))
    build_recessed_window(M, f"{name}_DormW", 0, yf - 0.30, 7.16, 1.05, 0.86, 0.12, M["WOOD_DARK"], M["SHOJI"], col, mullions_x=1, mullions_z=1, parent=root)
    build_curved_kawara_eave(M, f"{name}_DormR", 0, yf + 0.20, 8.05, 1.98, 1.55, 0.42, M["KAWARA"], col, rafters=False, parent=root)
    build_rain_downspout(M, f"{name}_AmL", -w * 0.5 - 0.06, yf - 0.02, 0.0, 6.20, col, parent=root)
    build_rain_downspout(M, f"{name}_AmR",  w * 0.5 + 0.06, yf - 0.02, 0.0, 6.20, col, parent=root)
    for rwx in (-2.1, 2.1):
        objs.append(make_arch_box(f"{name}_RearW2_{rwx:.0f}", (rwx, d * 0.5 - 0.02, 4.75), (1.45, 0.14, 1.25), M["WOOD_DARK"], col, bevel=0.01))
        objs.append(make_arch_box(f"{name}_RearG2_{rwx:.0f}", (rwx, d * 0.5 + 0.04, 4.75), (1.25, 0.04, 1.05), M["WIN_2F"], col, vcol_ao=False))
    parent_all(objs, root)
    return root
