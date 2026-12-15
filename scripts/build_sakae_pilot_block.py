#!/usr/bin/env python3
"""
Sakae-machi Hero Block Pilot (Blender 5.3 -> glTF 2.0 + Cycles QA)
==================================================================
High-craft low-poly PSX / Dreamcast (Shenmue / Tokyo Bus Guide) x Nintendo 3DS
environment pilot eliminating flat boxes & procedural Pillow textures:

  - Real CC0 photogrammetry-derived 512x512 PBR textures (Diffuse + Normal + Roughness)
  - Baked Vertex-Color Ambient Occlusion & base-moisture weathering (COLOR_0 in glTF!)
  - Genuine 3D recessed windows, doorways & storefronts (16-28cm depth) with mullions,
    sills, lintels, 3D wooden koshi lattice slats & exterior rain-shutter boxes (tobukuro)
  - Curved Japanese kawara eaves with exposed rafters (taruki), ridge beams (mune),
    onigawara caps, gutters & corner rainwater downspouts (amadoi)
  - Crowned weathered asphalt road, recessed side gutters (mizo) & beveled granite curbs
  - Real Alpha-Cutout Japanese Zelkova (Keyaki) trees casting dappled leaf shadows!
  - Real cloudy Japanese afternoon HDRI sky + distant Nagoya urban skyline silhouettes
  - Preserves our 3 approved PSX/3DS NPCs & Nagoya City Bus untouched!

Exports:
  - assets/scene_sakae_pilot/scene_sakae_pilot.glb & .blend
  - renders/render_pilot_street_walk.png (shoulder-height cinematic street view)
  - renders/render_pilot_34_hero.png     (3/4 overworld Hero Block comparison)
  - renders/render_pilot_facade_detail.png (close-up on Machiya/Kissa relief, NPCs & alpha tree!)
"""

import math
import os
import bmesh
import bpy
from mathutils import Vector, Euler

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
PILOT_DIR = os.path.join(REPO, "assets", "scene_sakae_pilot")
TEX_DIR   = os.path.join(PILOT_DIR, "textures")
RENDER_DIR = os.path.join(REPO, "renders")
BUS_GLB    = os.path.join(REPO, "assets", "bus_nagoya_ns355", "nagoya_bus_3ds_512.glb")
ADULT_GLB  = os.path.join(REPO, "assets", "npc_nagoya_adult_psx3ds", "npc_nagoya_adult_psx3ds.glb")
WOMAN_GLB  = os.path.join(REPO, "assets", "npc_nagoya_woman_psx3ds", "npc_nagoya_woman_psx3ds.glb")
DRIVER_GLB = os.path.join(REPO, "assets", "npc_nagoya_driver_psx3ds", "npc_nagoya_driver_psx3ds.glb")
OLD_AO_IMG = os.path.join(REPO, "assets", "scene_pokemon_main_street", "contact_ao_128.png")
HDRI_SKY   = os.path.join(TEX_DIR, "sky_kloofendal_48d_partly_cloudy_puresky_2k.hdr")

os.makedirs(PILOT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

col_road   = bpy.data.collections.new("Pilot_Road_Curbs")
col_hero   = bpy.data.collections.new("Pilot_Hero_Buildings")
col_trees  = bpy.data.collections.new("Pilot_Alpha_Trees")
col_props  = bpy.data.collections.new("Pilot_Street_Props")
col_bg     = bpy.data.collections.new("Pilot_Distant_Skyline")
col_bus    = bpy.data.collections.new("Pilot_Nagoya_Bus")
for c in (col_road, col_hero, col_trees, col_props, col_bg, col_bus):
    scene.collection.children.link(c)


def link_c(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


# ---------------------------------------------------------------------------
# 1. REAL PBR + VERTEX-COLOR AO MATERIALS (glTF 2.0 + Godot 4 Native!)
# ---------------------------------------------------------------------------

def load_img(path, colorspace="sRGB"):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = colorspace
    try:
        im.pack()
    except Exception:
        pass
    return im


def make_pbr_mat(name, diff=None, norm=None, rough=None, color=(0.5, 0.5, 0.5),
                 rough_val=0.82, metallic=0.0, norm_str=0.75, emit_img=None, emit_val=0.0,
                 use_vcol=True, alpha_clip=False, double_sided=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough_val
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25 if metallic < 0.2 else 0.5

    # Base Color (Diffuse texture or flat color, optionally multiplied by Vertex Color AO!)
    base_src = None
    tex_diff_node = None
    if diff and os.path.exists(diff):
        tex_diff_node = nt.nodes.new("ShaderNodeTexImage")
        tex_diff_node.image = load_img(diff, "sRGB")
        tex_diff_node.extension = "REPEAT"
        base_src = tex_diff_node.outputs["Color"]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs["Color"].default_value = (*color, 1.0)
        base_src = rgb.outputs["Color"]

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

    if alpha_clip and tex_diff_node is not None:
        nt.links.new(tex_diff_node.outputs["Alpha"], bsdf.inputs["Alpha"])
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
        elif tex_diff_node is not None:
            nt.links.new(tex_diff_node.outputs["Color"], bsdf.inputs["Emission Color"])
        else:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_val

    if double_sided and hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def T(fname):
    return os.path.join(TEX_DIR, fname)


M_ASPHALT   = make_pbr_mat("Pilot_Asphalt",    T("tex_asphalt_diff.png"),    T("tex_asphalt_norm.png"),    T("tex_asphalt_rough.png"),    norm_str=0.85)
M_SIDEWALK  = make_pbr_mat("Pilot_Sidewalk",   T("tex_sidewalk_diff.png"),   T("tex_sidewalk_norm.png"),   T("tex_sidewalk_rough.png"),   norm_str=0.80)
M_KAWARA    = make_pbr_mat("Pilot_Kawara",     T("tex_kawara_diff.png"),     T("tex_kawara_norm.png"),     T("tex_kawara_rough.png"),     norm_str=0.95)
M_DADO_TILE = make_pbr_mat("Pilot_DadoTile",   T("tex_tile_facade_diff.png"),T("tex_tile_facade_norm.png"),T("tex_tile_facade_rough.png"),norm_str=0.78)
M_PLASTER   = make_pbr_mat("Pilot_Plaster",    T("tex_plaster_diff.png"),    T("tex_plaster_norm.png"),    T("tex_plaster_rough.png"),    norm_str=0.65)
M_WOOD_DARK = make_pbr_mat("Pilot_WoodDark",   T("tex_wood_dark_diff.png"),  T("tex_wood_dark_norm.png"),  T("tex_wood_dark_rough.png"),  norm_str=0.80)
M_BARK      = make_pbr_mat("Pilot_CedarBark",  T("tex_bark_diff.png"),       T("tex_bark_norm.png"),       rough_val=0.92, norm_str=0.90)
M_NOREN     = make_pbr_mat("Pilot_Noren",      T("tex_noren_indigo.png"),    T("tex_fabric_norm.png"),     rough_val=0.88, norm_str=0.55, double_sided=True)
M_AWNING    = make_pbr_mat("Pilot_Awning",     T("tex_awning_stripe.png"),   T("tex_fabric_norm.png"),     rough_val=0.86, norm_str=0.55, double_sided=True)
M_SHOJI     = make_pbr_mat("Pilot_ShojiGlow",  T("tex_shoji_washi.png"),     rough_val=0.72, emit_img=T("tex_shoji_washi.png"), emit_val=0.55, use_vcol=False)
M_KISSA_WIN = make_pbr_mat("Pilot_KissaGlass", T("tex_kissa_interior.png"),  rough_val=0.14, metallic=0.06, emit_img=T("tex_kissa_interior.png"), emit_val=0.45, use_vcol=False)
M_WIN_2F    = make_pbr_mat("Pilot_Win2FWarm",  T("tex_window_2f_warm.png"),  rough_val=0.18, metallic=0.06, emit_img=T("tex_window_2f_warm.png"), emit_val=0.25, use_vcol=False)
M_SIGN_BUS  = make_pbr_mat("Pilot_SignBus",    T("tex_sign_bus_stop.png"),   rough_val=0.52, use_vcol=False)
M_SIGN_KISSA= make_pbr_mat("Pilot_SignKissa",  T("tex_sign_kissa.png"),      rough_val=0.58, use_vcol=False)
M_LEAF_CARD = make_pbr_mat("Pilot_ZelkovaLeaf",T("tex_zelkova_alpha.png"),   rough_val=0.72, alpha_clip=True, double_sided=True, use_vcol=True)

M_GRANITE   = make_pbr_mat("Pilot_GraniteCurb",T("tex_plaster_diff.png"),    T("tex_plaster_norm.png"),    rough_val=0.84, norm_str=0.45)
M_IRON      = make_pbr_mat("Pilot_DarkIron",   color=(0.11, 0.13, 0.16),     rough_val=0.44, metallic=0.55)
M_PIPE_ALU  = make_pbr_mat("Pilot_RainPipe",   color=(0.24, 0.26, 0.28),     rough_val=0.42, metallic=0.48)
M_CONC_POLE = make_pbr_mat("Pilot_PoleConc",   T("tex_plaster_diff.png"),    T("tex_plaster_norm.png"),    rough_val=0.90, norm_str=0.40)
M_TENJI     = make_pbr_mat("Pilot_TenjiYellow",color=(0.76, 0.62, 0.16),     rough_val=0.78)
M_WIRE      = make_pbr_mat("Pilot_WireBlack",  color=(0.05, 0.06, 0.07),     rough_val=0.70, use_vcol=False)
M_LANTERN   = make_pbr_mat("Pilot_Lantern",    color=(1.0, 0.88, 0.62),      rough_val=0.28, emit_val=1.5, use_vcol=False)
M_BRASS     = make_pbr_mat("Pilot_Brass",      color=(0.72, 0.56, 0.24),     rough_val=0.34, metallic=0.76)
M_BIKE_TEAL = make_pbr_mat("Pilot_BikeTeal",   color=(0.14, 0.28, 0.32),     rough_val=0.36, metallic=0.45)
M_TIRE      = make_pbr_mat("Pilot_Rubber",     color=(0.06, 0.06, 0.07),     rough_val=0.88)
M_CHALK     = make_pbr_mat("Pilot_Chalk",      color=(0.09, 0.11, 0.10),     rough_val=0.92)
M_PARCEL    = make_pbr_mat("Pilot_Kraft",      color=(0.58, 0.46, 0.32),     rough_val=0.88)
M_UMBRELLA  = make_pbr_mat("Pilot_Umbrella",   color=(0.12, 0.18, 0.30),     rough_val=0.68)
M_WHITE_TRIM= make_pbr_mat("Pilot_WhiteTrim",  color=(0.82, 0.81, 0.78),     rough_val=0.78)
M_SKYLINE   = make_pbr_mat("Pilot_DistCity",   color=(0.34, 0.40, 0.48),     rough_val=0.96, use_vcol=True)

# Contact AO transparent decal material
M_AO = bpy.data.materials.new("Pilot_Contact_AO")
M_AO.use_nodes = True
_nt = M_AO.node_tree
_bsdf = _nt.nodes.get("Principled BSDF")
_tx = _nt.nodes.new("ShaderNodeTexImage")
_tx.image = load_img(OLD_AO_IMG, "sRGB")
_tx.extension = "CLIP"
_nt.links.new(_tx.outputs["Color"], _bsdf.inputs["Base Color"])
_nt.links.new(_tx.outputs["Alpha"], _bsdf.inputs["Alpha"])
_bsdf.inputs["Roughness"].default_value = 1.0
if hasattr(M_AO, "blend_method"):
    M_AO.blend_method = "BLEND"


# ---------------------------------------------------------------------------
# 2. ARCHITECTURAL GEOMETRY HELPERS (WITH VERTEX-COLOR AO + BEVELS!)
# ---------------------------------------------------------------------------

def _get_vcol(bm):
    return bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")


def bake_vcol_gradient(bm, z_min, z_max, bot_rgb=(0.58, 0.56, 0.54), mid_rgb=(1.0, 1.0, 1.0), top_rgb=(0.76, 0.78, 0.82)):
    """Bake grounded vertical ambient occlusion + base damp weathering directly into glTF COLOR_0!"""
    col_layer = _get_vcol(bm)
    span = max(1e-4, z_max - z_min)
    for f in bm.faces:
        # Subtle downward-facing eave/underside darkening!
        down_f = 0.76 if f.normal.z < -0.4 else 1.0
        for lp in f.loops:
            t = max(0.0, min(1.0, (lp.vert.co.z - z_min) / span))
            if t < 0.28:
                k = t / 0.28
                c = [bot_rgb[i] + (mid_rgb[i] - bot_rgb[i]) * (k ** 0.75) for i in range(3)]
            elif t > 0.82:
                k = (t - 0.82) / 0.18
                c = [mid_rgb[i] + (top_rgb[i] - mid_rgb[i]) * k for i in range(3)]
            else:
                c = list(mid_rgb)
            lp[col_layer] = (c[0] * down_f, c[1] * down_f, c[2] * down_f, 1.0)


def finish_mesh(name, bm, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False,
                vcol_z=None, vcol_bot=(0.62, 0.60, 0.58), vcol_top=(0.82, 0.84, 0.86)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if vcol_z is not None:
        bake_vcol_gradient(bm, vcol_z[0], vcol_z[1], bot_rgb=vcol_bot, top_rgb=vcol_top)
    else:
        # Always write white default Col so COLOR_0 vertex color multiplier stays neutral!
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


def make_arch_box(name, loc, size, mat, col, rot=(0, 0, 0), uv_tile=2.0, bevel=0.0,
                  vcol_ao=True, vcol_bot=(0.64, 0.62, 0.60), vcol_top=(0.84, 0.85, 0.88)):
    """Real architectural box with world-scaled tiled UVs, optional chamfer bevel & Vertex Color AO."""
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


def add_ao(name, x, y, z, sx, sy, col):
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    hw, hd = sx * 0.5, sy * 0.5
    vs = [bm.verts.new((-hw, -hd, 0)), bm.verts.new((hw, -hd, 0)),
          bm.verts.new((hw, hd, 0)), bm.verts.new((-hw, hd, 0))]
    f = bm.faces.new(vs)
    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_l].uv = uv
    return finish_mesh(name, bm, M_AO, col, loc=(x, y, z + 0.012))


def build_recessed_window(name, cx, y_wall, cz, w, h, recess, frame_mat, glass_mat, col,
                          mullions_x=1, mullions_z=1, has_shutter_box=False, has_rail=False):
    """
    REAL 3D recessed Japanese window (16-22cm deep!):
    Deep dark reveal surround, protruding stone/wood sill, lintel drip cap, inner glowing glass
    plane, 3D mullions, optional exterior rain-shutter box (tobukuro) or iron Juliet railing!
    """
    # Deep recessed inner backing plane (glass / shoji)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    hw, hh = (w - 0.10) * 0.5, (h - 0.10) * 0.5
    vs = [bm.verts.new((-hw, 0, -hh)), bm.verts.new((hw, 0, -hh)),
          bm.verts.new((hw, 0, hh)), bm.verts.new((-hw, 0, hh))]
    f = bm.faces.new(vs)
    for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        lp[uv_l].uv = uv
    finish_mesh(f"{name}_Glass", bm, glass_mat, col, loc=(cx, y_wall + recess, cz))

    # 3D Surround reveal Jambs (Left/Right/Top/Bottom boxing out the recess!)
    ft = 0.085
    make_arch_box(f"{name}_JambL", (cx - w * 0.5 + ft * 0.5, y_wall + recess * 0.5, cz), (ft, recess + 0.06, h), frame_mat, col, uv_tile=1.2, bevel=0.008)
    make_arch_box(f"{name}_JambR", (cx + w * 0.5 - ft * 0.5, y_wall + recess * 0.5, cz), (ft, recess + 0.06, h), frame_mat, col, uv_tile=1.2, bevel=0.008)
    # Protruding top lintel rain-cap + bottom beveled window sill!
    make_arch_box(f"{name}_Lintel", (cx, y_wall + recess * 0.35 - 0.03, cz + h * 0.5 + 0.04), (w + 0.18, recess + 0.16, 0.10), frame_mat, col, uv_tile=1.4, bevel=0.012)
    make_arch_box(f"{name}_Sill",   (cx, y_wall + recess * 0.35 - 0.04, cz - h * 0.5 - 0.04), (w + 0.22, recess + 0.18, 0.09), frame_mat, col, uv_tile=1.4, bevel=0.012)

    # 3D interior window mullions standing proud in front of the glass!
    for mi in range(1, mullions_x + 1):
        mx = cx - hw + (2.0 * hw) * (mi / float(mullions_x + 1))
        make_arch_box(f"{name}_MulX_{mi}", (mx, y_wall + recess - 0.035, cz), (0.042, 0.055, h - 0.08), frame_mat, col, uv_tile=1.0, vcol_ao=False)
    for mz in range(1, mullions_z + 1):
        mzz = cz - hh + (2.0 * hh) * (mz / float(mullions_z + 1))
        make_arch_box(f"{name}_MulZ_{mz}", (cx, y_wall + recess - 0.035, mzz), (w - 0.08, 0.055, 0.042), frame_mat, col, uv_tile=1.0, vcol_ao=False)

    # Optional classic Japanese wooden rain-shutter box (tobukuro) beside window!
    if has_shutter_box:
        make_arch_box(f"{name}_Tobukuro", (cx + w * 0.5 + 0.26, y_wall - 0.06, cz), (0.46, 0.12, h + 0.04), M_WOOD_DARK, col, uv_tile=0.8, bevel=0.01)

    # Optional slender dark-iron Juliet balcony safety rail!
    if has_rail:
        ry = y_wall - 0.14
        rz_top = cz - h * 0.5 + 0.52
        make_arch_box(f"{name}_RailTop", (cx, ry, rz_top), (w + 0.10, 0.035, 0.035), M_IRON, col, vcol_ao=False)
        for bi in range(7):
            bx = cx - w * 0.46 + (w * 0.92) * (bi / 6.0)
            make_arch_box(f"{name}_RailB_{bi}", (bx, ry, cz - h * 0.5 + 0.26), (0.022, 0.022, 0.52), M_IRON, col, vcol_ao=False)


def build_curved_kawara_eave(name, cx, cy, z_back, w, depth, drop, mat, col, rafters=True, ridge_cap=False):
    """
    Gently concave curved Japanese kawara roof eave (sori curve!) with exposed wooden rafters (taruki)
    underneath and gutter fascia — NOT a flat wedge!
    """
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    n_u, n_v = 10, 5
    hw = w * 0.5
    top_grid, bot_grid = [], []
    th = 0.09
    for j in range(n_v + 1):
        tv = j / float(n_v)  # 0=back wall, 1=front eave tip
        # Subtle traditional Japanese concave roof curve (sori)!
        y = cy + depth * 0.5 - depth * tv
        z = z_back - drop * (tv ** 0.78)
        row_t, row_b = [], []
        for i in range(n_u + 1):
            tu = i / float(n_u)
            x = cx - hw + w * tu
            row_t.append(bm.verts.new((x, y, z)))
            row_b.append(bm.verts.new((x, y, z - th)))
        top_grid.append(row_t)
        bot_grid.append(row_b)

    for j in range(n_v):
        for i in range(n_u):
            # Top tiled surface
            f = bm.faces.new((top_grid[j][i], top_grid[j][i + 1], top_grid[j + 1][i + 1], top_grid[j + 1][i]))
            for lp in f.loops:
                lp[uv_l].uv = ((lp.vert.co.x - cx) / 2.2, (lp.vert.co.y - cy) / 2.0)
            # Underside soffit
            fb = bm.faces.new((bot_grid[j + 1][i], bot_grid[j + 1][i + 1], bot_grid[j][i + 1], bot_grid[j][i]))
            for lp in fb.loops:
                lp[uv_l].uv = ((lp.vert.co.x - cx) / 2.2, (lp.vert.co.y - cy) / 2.0)
    # Front fascia lip + left/right gable edge caps
    for i in range(n_u):
        ff = bm.faces.new((bot_grid[n_v][i], bot_grid[n_v][i + 1], top_grid[n_v][i + 1], top_grid[n_v][i]))
        for lp in ff.loops:
            lp[uv_l].uv = (0.5, 0.1)
    for j in range(n_v):
        for side_i, rev in [(0, False), (n_u, True)]:
            vs = (bot_grid[j][side_i], bot_grid[j + 1][side_i], top_grid[j + 1][side_i], top_grid[j][side_i])
            if rev:
                vs = tuple(reversed(vs))
            fg = bm.faces.new(vs)
            for lp in fg.loops:
                lp[uv_l].uv = (0.5, 0.5)

    finish_mesh(name, bm, mat, col, vcol_z=(z_back - drop - 0.1, z_back), vcol_bot=(0.62, 0.64, 0.68), vcol_top=(0.95, 0.96, 0.98))

    # Exposed Japanese wooden rafters (taruki) + half-round rain gutter (noki-doi)!
    if rafters:
        n_raf = max(5, int(w / 0.65))
        for ri in range(n_raf):
            rx = cx - hw + 0.25 + (w - 0.50) * (ri / float(max(1, n_raf - 1)))
            p0 = (rx, cy + depth * 0.45, z_back - 0.14)
            p1 = (rx, cy - depth * 0.46, z_back - drop - 0.10)
            make_tube(f"{name}_Rafter_{ri}", p0, p1, 0.032, M_WOOD_DARK, col, segs=4)
        # Front eave rain gutter
        make_cyl(f"{name}_Gutter", (cx, cy - depth * 0.52, z_back - drop - 0.08), 0.048, w + 0.08, M_PIPE_ALU, col, segs=8, rot=(0, math.pi * 0.5, 0))
    if ridge_cap:
        make_arch_box(f"{name}_Ridge", (cx, cy + depth * 0.48, z_back + 0.08), (w + 0.14, 0.24, 0.18), M_KAWARA, col, uv_tile=1.4, bevel=0.02)


def build_rain_downspout(name, x, y, z0, z1, col):
    """Authentic Japanese building corner rainwater downspout (amadoi) with metal wall brackets!"""
    make_cyl(f"{name}_Pipe", (x, y, (z0 + z1) * 0.5), 0.042, z1 - z0, M_PIPE_ALU, col, segs=8)
    for bi, bz in enumerate([z0 + 0.6, (z0 + z1) * 0.5, z1 - 0.5]):
        make_arch_box(f"{name}_Brk_{bi}", (x, y + 0.04, bz), (0.11, 0.10, 0.04), M_IRON, col, vcol_ao=False)
    # Bottom elbow discharging into sidewalk gutter
    make_tube(f"{name}_Elbow", (x, y, z0 + 0.14), (x, y - 0.18, z0 + 0.04), 0.042, M_PIPE_ALU, col, segs=8)


# ---------------------------------------------------------------------------
# 3. REAL ALPHA-CUTOUT JAPANESE ZELKOVA (KEYAKI) TREE BUILDER
# ---------------------------------------------------------------------------

def build_alpha_zelkova_tree(name, x, y, oz, col, scale=1.0, seed=1):
    """
    Genuine PS2/Dreamcast/3DS organic street tree:
      - Gnarled bark-textured tapering trunk + 4 twisted diverging limbs (NO straight cylinder!)
      - 30 layered, slightly curved ALPHA-CUTOUT branch cards (tex_zelkova_alpha.png)
        using all 4 distinct leaf-branch quadrants so real sunlight filters through twigs!
    """
    add_ao(f"{name}_AO", x, y, oz, 3.8 * scale, 3.8 * scale, col)
    yaw0 = (seed * 1.93) % 6.283

    # Gnarled slightly leaning 2-segment trunk w/ flared root base
    p0 = Vector((x, y, oz))
    p1 = Vector((x + 0.08 * math.cos(yaw0) * scale, y + 0.08 * math.sin(yaw0) * scale, oz + 1.25 * scale))
    p2 = Vector((x - 0.05 * math.cos(yaw0) * scale, y + 0.10 * math.sin(yaw0) * scale, oz + 2.35 * scale))
    for si, (a, b, r1, r2) in enumerate([(p0, p1, 0.24 * scale, 0.16 * scale), (p1, p2, 0.16 * scale, 0.12 * scale)]):
        d = b - a
        rot = d.normalized().to_track_quat("Z", "Y").to_euler()
        make_cyl(f"{name}_Trunk_{si}", (a + b) * 0.5, r1, d.length + 0.08, M_BARK, col, segs=8, rot=rot, r2=r2, uv_scale=1.5)

    # 4 Diverging primary branches reaching outward into an airy Japanese zelkova vase crown!
    limb_tips = []
    for li, (ang_off, rad_out, z_up) in enumerate([
        (0.0,  1.25, 1.35),
        (1.65, 1.35, 1.50),
        (3.25, 1.18, 1.25),
        (4.85, 1.30, 1.42),
    ]):
        a = yaw0 + ang_off
        tip = p2 + Vector((math.cos(a) * rad_out * scale, math.sin(a) * rad_out * scale, z_up * scale))
        mid = p2.lerp(tip, 0.52) + Vector((0, 0, 0.16 * scale))
        for sj, (pa, pb, ra, rb) in enumerate([(p2, mid, 0.095 * scale, 0.065 * scale), (mid, tip, 0.065 * scale, 0.032 * scale)]):
            d = pb - pa
            rot = d.normalized().to_track_quat("Z", "Y").to_euler()
            make_cyl(f"{name}_Limb_{li}_{sj}", (pa + pb) * 0.5, ra, d.length + 0.04, M_BARK, col, segs=6, rot=rot, r2=rb)
        limb_tips.append((tip, a))

    # Build all 32 slightly arched ALPHA-CUTOUT foliage branch cards into ONE unified mesh (1 draw call!)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    col_l = _get_vcol(bm)

    quadrants = [
        (0.02, 0.52, 0.48, 0.98),
        (0.52, 0.52, 0.98, 0.98),
        (0.02, 0.02, 0.48, 0.48),
        (0.52, 0.02, 0.98, 0.48),
    ]

    def add_leaf_card(center, card_w, card_h, rot_euler, q_idx, shade_rgb):
        u0, v0, u1, v1 = quadrants[q_idx % 4]
        mat_r = Euler(rot_euler, "XYZ").to_matrix()
        # Slightly arched 2x2 quad card (4 quads = gentle organic droop, never razor-flat!)
        grid = []
        for j in range(3):
            vj = j / 2.0
            row = []
            for i in range(3):
                ui = i / 2.0
                lx = (ui - 0.5) * card_w
                ly = (vj - 0.5) * card_h
                # Gentle natural umbrella arch droop at edges
                lz = -0.16 * card_w * ((ui - 0.5) ** 2 + (vj - 0.5) ** 2)
                wp = center + (mat_r @ Vector((lx, ly, lz)))
                row.append((bm.verts.new(wp), (u0 + (u1 - u0) * ui, v0 + (v1 - v0) * vj)))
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
                    lp[col_l] = (*shade_rgb, 1.0)

    # Cluster branch cards organically around each limb tip + upper crown center!
    crown_centers = [(t, a, 1.0) for (t, a) in limb_tips] + [
        (p2 + Vector((0.0, 0.0, 1.85 * scale)), yaw0 + 0.7, 1.08),
        (p2 + Vector((0.35 * scale, -0.30 * scale, 1.35 * scale)), yaw0 + 2.4, 0.92),
    ]
    ci = 0
    for c_pt, base_ang, c_sc in crown_centers:
        for k in range(5):
            ka = base_ang + k * 1.25 + (ci * 0.37)
            off = Vector((math.cos(ka) * 0.55 * scale * c_sc,
                          math.sin(ka) * 0.55 * scale * c_sc,
                          (-0.22 + 0.16 * k) * scale))
            cw = (1.55 + 0.25 * (k % 2)) * scale * c_sc
            ch = (1.45 + 0.20 * ((k + 1) % 2)) * scale * c_sc
            # Cool deeper olive on lower cards, sunlit warm sage-olive on upper cards!
            if k < 2:
                sh = (0.64, 0.74, 0.72)
            elif k < 4:
                sh = (0.88, 0.94, 0.86)
            else:
                sh = (1.02, 1.04, 0.92)
            pitch = math.radians(16 + (k % 3) * 14)
            roll  = math.radians(-22 + (k * 17) % 44)
            add_leaf_card(c_pt + off, cw, ch, (pitch, roll, ka), ci + k, sh)
        ci += 1

    mesh = bpy.data.meshes.new(f"{name}_Canopy_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}_Canopy", mesh)
    link_c(obj, col)
    obj.data.materials.append(M_LEAF_CARD)


# ---------------------------------------------------------------------------
# 4. CROWNED WEATHERED ASPHALT ROAD + BEVELED GRANITE CURBS + SIDEWALKS
# ---------------------------------------------------------------------------

def build_pilot_road_and_sidewalks():
    c = col_road
    sz = 0.18
    # 1. Crowned Japanese Asphalt Road (X = -26..+26, Y = -3.6..+3.6) with +3.5cm center camber & side gutters!
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    nx, ny = 10, 6
    ys = [-3.60, -3.25, -1.65, 0.0, 1.65, 3.25, 3.60]
    zs = [-0.015, 0.002, 0.022, 0.036, 0.022, 0.002, -0.015]
    grid = []
    for ix in range(nx + 1):
        x = -26.0 + 52.0 * (ix / float(nx))
        col_v = []
        for iy, (y, z) in enumerate(zip(ys, zs)):
            col_v.append(bm.verts.new((x, y, z)))
        grid.append(col_v)
    for ix in range(nx):
        for iy in range(ny):
            f = bm.faces.new((grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]))
            f.smooth = True
            for lp in f.loops:
                # U across road width [-3.6..+3.6] -> [0..1] so painted center dashes & fog lines align perfectly!
                u = (lp.vert.co.y + 3.60) / 7.20
                v = lp.vert.co.x / 6.5
                lp[uv_l].uv = (u, v)
    finish_mesh("Pilot_CrownedRoad", bm, M_ASPHALT, c, smooth=True)

    # Recessed side concrete drainage gutters (mizo) + slatted iron drain grates!
    for side_y in (-3.45, 3.45):
        make_arch_box(f"GutterStrip_{side_y:.1f}", (0.0, side_y, -0.008), (52.0, 0.36, 0.02), M_GRANITE, c, uv_tile=2.0, vcol_ao=False)
    for gi, gx in enumerate([-12.5, -6.2, -0.5, 5.8, 12.2]):
        make_arch_box(f"DrainGrate_{gi}", (gx, 3.44, 0.004), (0.94, 0.30, 0.018), M_IRON, c, vcol_ao=False)

    # 2. Individual Beveled Granite Curb Stones along North & South Sidewalks! (1.6m blocks!)
    for side, cy in [("N", 3.68), ("S", -3.68)]:
        for ci in range(30):
            cx = -23.2 + ci * 1.60
            make_arch_box(f"Curb_{side}_{ci:02d}", (cx, cy, sz * 0.5), (1.56, 0.18, sz), M_GRANITE, c, uv_tile=1.4, bevel=0.024, vcol_bot=(0.60, 0.60, 0.62))

    # 3. Weathered Interlocking Stone Sidewalks (North & South) with subtle Vertex-Color edge darkening!
    make_arch_box("Sidewalk_N", (0.0, 9.8, sz * 0.5), (52.0, 12.1, sz), M_SIDEWALK, c, uv_tile=2.2, vcol_ao=False)
    make_arch_box("Sidewalk_S", (0.0, -9.8, sz * 0.5), (52.0, 12.1, sz), M_SIDEWALK, c, uv_tile=2.2, vcol_ao=False)

    # Tactile yellow braille strip (tenji) right along the bus stop boarding curb!
    make_arch_box("Tenji_BusStop", (-4.4, 3.98, sz + 0.007), (3.8, 0.32, 0.014), M_TENJI, c, bevel=0.004, vcol_ao=False)


# ---------------------------------------------------------------------------
# 5. HERO BUILDING 1 — HIGH-CRAFT TRADITIONAL MACHIYA (X = -6.6, Y = 9.4)
# ---------------------------------------------------------------------------

def build_hero_machiya(cx=-6.6, cy=9.4):
    c = col_hero
    oz = 0.18
    w, d = 8.4, 6.2
    yf = cy - d * 0.5  # Front wall plane = Y = 6.30!

    add_ao("Machiya_AO", cx, cy - 0.15, oz, w + 1.8, d + 1.8, c)

    # 1. Weathered Stone Foundation Plinth + Wooden Threshold Step (agari-kamachi)
    make_arch_box("Machiya_Plinth", (cx, cy, oz + 0.22), (w + 0.12, d + 0.12, 0.44), M_DADO_TILE, c, uv_tile=1.6, bevel=0.015, vcol_bot=(0.52, 0.52, 0.54))
    make_arch_box("Machiya_Step",   (cx - 1.5, yf - 0.28, oz + 0.09), (2.4, 0.52, 0.18), M_GRANITE, c, uv_tile=1.4, bevel=0.018)

    # 2. Ground Floor: Aged Dark Cedar Timber Structure + Deeply Recessed Koshi Shoji Bay!
    make_arch_box("Machiya_1F_Core", (cx, cy + 0.14, oz + 1.62), (w - 0.10, d - 0.28, 2.84), M_WOOD_DARK, c, uv_tile=2.4, vcol_bot=(0.56, 0.54, 0.52))
    # Proud structural corner & mid timber posts (breaks flat box silhouette!)
    for px in (-w * 0.5, -2.9, -0.1, w * 0.5):
        make_arch_box(f"Machiya_Post_{px:.1f}", (cx + px, yf - 0.02, oz + 1.62), (0.18, 0.20, 2.88), M_WOOD_DARK, c, uv_tile=1.4, bevel=0.012)
    make_arch_box("Machiya_TieBeam", (cx, yf - 0.04, oz + 2.94), (w + 0.22, 0.22, 0.18), M_WOOD_DARK, c, uv_tile=1.8, bevel=0.012)

    # Recessed Right Storefront Bay: Warm Backlit Shoji Screen behind REAL 3D Wooden Koshi Lattice Slats!
    kx, kw, kh = cx + 2.0, 3.6, 2.08
    build_recessed_window("Machiya_ShojiBay", kx, yf, oz + 1.62, kw, kh, 0.22, M_WOOD_DARK, M_SHOJI, c, mullions_x=3, mullions_z=2)
    # 15 Real 3D Vertical Cedar Koshi Lattice Slats projecting slightly in front of the shoji glass!
    for si in range(15):
        sx = kx - kw * 0.45 + (kw * 0.90) * (si / 14.0)
        make_arch_box(f"Machiya_Koshi_{si:02d}", (sx, yf + 0.02, oz + 1.62), (0.032, 0.048, kh - 0.06), M_WOOD_DARK, c, uv_tile=1.0, vcol_ao=False)
    # Wooden display sill shelf under the Koshi bay!
    make_arch_box("Machiya_KoshiShelf", (kx, yf - 0.14, oz + 0.56), (kw + 0.18, 0.34, 0.08), M_WOOD_DARK, c, uv_tile=1.4, bevel=0.012)

    # Recessed Left Sliding Entrance Doorway + 3 Curved Hanging Indigo Noren Fabric Panels!
    dx = cx - 1.5
    build_recessed_window("Machiya_EntryDoor", dx, yf, oz + 1.38, 2.15, 2.28, 0.26, M_WOOD_DARK, M_SHOJI, c, mullions_x=2, mullions_z=3)
    # Bamboo rod + brackets + 3 gently billowing fabric noren curtains!
    make_cyl("Machiya_NorenRod", (dx, yf - 0.24, oz + 2.48), 0.022, 2.45, M_WOOD_DARK, c, segs=8, rot=(0, math.pi * 0.5, 0))
    for ni, nx_o in enumerate([-0.74, 0.0, 0.74]):
        nbm = bmesh.new()
        uv_l = nbm.loops.layers.uv.verify()
        pw, ph = 0.68, 0.96
        u_a, u_b = ni / 3.0, (ni + 1) / 3.0
        rows = []
        for j in range(5):
            tv = j / 4.0
            # Subtle soft fabric curve waving gently outward near bottom hem
            wy = -0.05 * math.sin(tv * math.pi * 0.85) - 0.025 * (ni - 1) * tv
            wz = -ph * tv
            rows.append([
                nbm.verts.new((-pw * 0.5, wy, wz)),
                nbm.verts.new((0.0, wy - 0.015 * tv, wz)),
                nbm.verts.new((pw * 0.5, wy, wz)),
            ])
        for j in range(4):
            for i in range(2):
                f = nbm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
                f.smooth = True
                for lp, (ui, vi) in zip(f.loops, [
                    (u_a + (u_b - u_a) * (i * 0.5), 1.0 - j / 4.0),
                    (u_a + (u_b - u_a) * ((i + 1) * 0.5), 1.0 - j / 4.0),
                    (u_a + (u_b - u_a) * ((i + 1) * 0.5), 1.0 - (j + 1) / 4.0),
                    (u_a + (u_b - u_a) * (i * 0.5), 1.0 - (j + 1) / 4.0),
                ]):
                    lp[uv_l].uv = (ui, vi)
        finish_mesh(f"Machiya_Noren_{ni}", nbm, M_NOREN, c, loc=(dx + nx_o, yf - 0.24, oz + 2.46), smooth=True)

    # 3. Curved Overhanging Lower Hisashi Eave (with exposed wooden rafters & rain gutter!)
    build_curved_kawara_eave("Machiya_Hisashi", cx, yf - 0.65, oz + 3.22, w + 0.65, 1.38, 0.44, M_KAWARA, c, rafters=True)

    # 4. Upper 2nd Floor: Stepped-back Weathered Lime Plaster (Shikkui) + Dark Timber Framing + Recessed Windows!
    make_arch_box("Machiya_2F_Wall", (cx, cy + 0.16, oz + 4.38), (w - 0.18, d - 0.34, 2.38), M_PLASTER, c, uv_tile=2.8, vcol_bot=(0.74, 0.72, 0.70), vcol_top=(0.66, 0.68, 0.72))
    # Traditional dark timber horizontal tie beams (nageshi) & corner columns
    for tz in (oz + 3.26, oz + 5.44):
        make_arch_box(f"Machiya_2F_Beam_{tz:.1f}", (cx, yf + 0.14, tz), (w + 0.04, 0.14, 0.14), M_WOOD_DARK, c, uv_tile=1.6, bevel=0.008)
    for px in (-w * 0.5 + 0.08, 0.0, w * 0.5 - 0.08):
        make_arch_box(f"Machiya_2F_Col_{px:.1f}", (cx + px, yf + 0.14, oz + 4.35), (0.14, 0.14, 2.28), M_WOOD_DARK, c, uv_tile=1.4)

    # 2 Deeply Recessed 2F Windows with wooden mullions & exterior rain-shutter boxes (tobukuro)!
    build_recessed_window("Machiya_2F_WinL", cx - 2.15, yf + 0.16, oz + 4.36, 1.95, 1.32, 0.18, M_WOOD_DARK, M_SHOJI, c, mullions_x=2, mullions_z=1, has_shutter_box=True)
    build_recessed_window("Machiya_2F_WinR", cx + 1.85, yf + 0.16, oz + 4.36, 1.95, 1.32, 0.18, M_WOOD_DARK, M_SHOJI, c, mullions_x=2, mullions_z=1, has_shutter_box=True)

    # 5. Sweeping Curved Kawara Main Roof (Front + Rear Slopes + Raised Ridge Beam + Onigawara End Caps!)
    build_curved_kawara_eave("Machiya_Roof_Front", cx, cy - 1.65, oz + 7.25, w + 1.40, 4.15, 1.65, M_KAWARA, c, rafters=True, ridge_cap=True)
    # Rear roof slope mirrored
    rb = build_curved_kawara_eave("Machiya_Roof_Back", cx, cy + 1.65, oz + 7.25, w + 1.40, 4.15, 1.65, M_KAWARA, c, rafters=False)
    # Clean triangular gable end-walls tucked flush inside roof slopes + decorative onigawara ridge caps!
    for sx in (-1.0, 1.0):
        gbm = bmesh.new()
        uv_l = gbm.loops.layers.uv.verify()
        gx = cx + sx * (w * 0.5 - 0.14)
        p_bl = gbm.verts.new((gx, cy - 2.65, oz + 5.56))
        p_br = gbm.verts.new((gx, cy + 2.65, oz + 5.56))
        p_tp = gbm.verts.new((gx, cy + 0.00, oz + 7.18))
        gf = gbm.faces.new((p_bl, p_br, p_tp) if sx > 0 else (p_br, p_bl, p_tp))
        for lp in gf.loops:
            lp[uv_l].uv = (lp.vert.co.y / 2.6, lp.vert.co.z / 2.6)
        finish_mesh(f"Machiya_Gable_{sx:.0f}", gbm, M_PLASTER, c)
        make_arch_box(f"Machiya_Onigawara_{sx:.0f}", (cx + sx * (w * 0.5 + 0.68), cy + 0.42, oz + 7.42), (0.14, 0.34, 0.38), M_KAWARA, c, uv_tile=1.0, bevel=0.02)

    # 6. Corner Rainwater Downspout (Amadoi) + Wall Meter Box + Vertical Conduit Pipe!
    build_rain_downspout("Machiya_Amadoi_L", cx - w * 0.5 - 0.06, yf - 0.04, oz, oz + 5.55, c)
    build_rain_downspout("Machiya_Amadoi_R", cx + w * 0.5 + 0.06, yf - 0.04, oz, oz + 5.55, c)
    make_arch_box("Machiya_MeterBox", (cx + w * 0.5 + 0.08, yf + 0.55, oz + 1.48), (0.16, 0.34, 0.44), M_WHITE_TRIM, c, bevel=0.01)


# ---------------------------------------------------------------------------
# 6. HERO BUILDING 2 — URBAN KISSA CAFE & BAKERY (X = +2.8, Y = 9.7)
# ---------------------------------------------------------------------------

def build_hero_kissa(cx=2.8, cy=9.7):
    """Distinct setback (+0.3m deeper), taller 2.5-story Showa-retro Nagoya kissaten!"""
    c = col_hero
    oz = 0.18
    w, d = 8.6, 6.2
    yf = cy - d * 0.5  # Front wall plane = Y = 6.60 (natural setback from Machiya's 6.30!)

    add_ao("Kissa_AO", cx, cy - 0.15, oz, w + 1.8, d + 1.8, c)

    # 1. Ground Floor: Fluted Charcoal Ceramic Dado Tiles + Beveled Stone Ledge + Deep Recessed Cafe Storefront!
    make_arch_box("Kissa_1F_Wall", (cx, cy + 0.16, oz + 1.65), (w, d - 0.32, 3.30), M_DADO_TILE, c, uv_tile=1.8, bevel=0.015, vcol_bot=(0.56, 0.56, 0.58))
    make_arch_box("Kissa_BeltCourse", (cx, yf - 0.04, oz + 3.28), (w + 0.22, 0.28, 0.18), M_GRANITE, c, uv_tile=1.6, bevel=0.02)

    # Deeply recessed Kissaten Display Window (28cm deep!) showing glowing amber cafe interior!
    build_recessed_window("Kissa_DisplayWin", cx - 1.45, yf, oz + 1.62, 4.25, 2.08, 0.28, M_WOOD_DARK, M_KISSA_WIN, c, mullions_x=2, mullions_z=1)
    # Recessed Vintage Wooden Entry Door + Brass Handle + Granite Entry Step
    build_recessed_window("Kissa_EntryDoor", cx + 2.45, yf, oz + 1.38, 1.55, 2.42, 0.28, M_WOOD_DARK, M_KISSA_WIN, c, mullions_x=1, mullions_z=2)
    make_arch_box("Kissa_EntryStep", (cx + 2.45, yf - 0.24, oz + 0.08), (1.85, 0.46, 0.16), M_GRANITE, c, uv_tile=1.2, bevel=0.016)
    make_cyl("Kissa_DoorHandle", (cx + 2.15, yf + 0.22, oz + 1.15), 0.018, 0.32, M_BRASS, c, segs=8)

    # Curved Scalloped Striped Canvas Awning supported by wrought-iron brackets!
    abm = bmesh.new()
    uv_l = abm.loops.layers.uv.verify()
    aw_w, aw_d, aw_drop = 7.4, 1.32, 0.62
    n_u, n_v = 12, 6
    a_grid = []
    for j in range(n_v + 1):
        tv = j / float(n_v)
        # Convex curved cafe awning profile + vertical scalloped valance skirt at front!
        if tv < 0.80:
            s = tv / 0.80
            ay = yf - aw_d * s
            az = oz + 3.06 - aw_drop * (s ** 1.45)
        else:
            s2 = (tv - 0.80) / 0.20
            ay = yf - aw_d
            az = oz + 3.06 - aw_drop - 0.22 * s2
        row = []
        for i in range(n_u + 1):
            tu = i / float(n_u)
            ax = cx - aw_w * 0.5 + aw_w * tu
            row.append(abm.verts.new((ax, ay, az)))
        a_grid.append(row)
    for j in range(n_v):
        for i in range(n_u):
            f = abm.faces.new((a_grid[j][i], a_grid[j][i + 1], a_grid[j + 1][i + 1], a_grid[j + 1][i]))
            f.smooth = True
            for lp in f.loops:
                lp[uv_l].uv = ((lp.vert.co.x - cx + aw_w * 0.5) / 2.2, (yf - lp.vert.co.y) / 1.5)
    finish_mesh("Kissa_Awning", abm, M_AWNING, c, smooth=True, vcol_z=(oz + 2.2, oz + 3.1), vcol_bot=(0.68, 0.66, 0.64), vcol_top=(0.95, 0.94, 0.92))
    # Wrought-iron diagonal awning brackets
    for bx in (-3.3, 0.0, 3.3):
        make_tube(f"Kissa_AwnBrk_{bx:.1f}", (cx + bx, yf, oz + 2.25), (cx + bx, yf - aw_d + 0.08, oz + 2.44), 0.022, M_IRON, c, segs=6)

    # Projecting Perpendicular Wrought-Iron Cafe Signboard (mapped cleanly w/ vintage Kissaten coffee logo!)
    sx = cx - w * 0.5 + 0.35
    make_tube("Kissa_SignArmT", (sx, yf, oz + 3.55), (sx, yf - 0.92, oz + 3.55), 0.022, M_IRON, c, segs=6)
    make_tube("Kissa_SignArmB", (sx, yf, oz + 3.05), (sx, yf - 0.65, oz + 3.55), 0.016, M_IRON, c, segs=6)
    make_arch_box("Kissa_SignBoard", (sx, yf - 0.56, oz + 3.22), (0.07, 0.64, 0.56), M_WOOD_DARK, c, bevel=0.012)
    for side_s in (-1.0, 1.0):
        sbm = bmesh.new()
        uv_l = sbm.loops.layers.uv.verify()
        vs = [sbm.verts.new((0, -0.26, -0.22)), sbm.verts.new((0, 0.26, -0.22)),
              sbm.verts.new((0, 0.26, 0.22)), sbm.verts.new((0, -0.26, 0.22))]
        sf = sbm.faces.new(vs if side_s > 0 else list(reversed(vs)))
        for lp, uv in zip(sf.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            lp[uv_l].uv = uv
        finish_mesh(f"Kissa_SignFace_{side_s:.0f}", sbm, M_SIGN_KISSA, c, loc=(sx + side_s * 0.042, yf - 0.56, oz + 3.22))

    # 2. Upper 2F Facade: Weathered Sandstone Plaster + Corner Pilasters + 3 Recessed Windows w/ Iron Juliet Rails!
    make_arch_box("Kissa_2F_Wall", (cx, cy + 0.14, oz + 4.78), (w - 0.06, d - 0.28, 2.95), M_PLASTER, c, uv_tile=2.6, vcol_bot=(0.76, 0.74, 0.72), vcol_top=(0.68, 0.70, 0.74))
    for px in (-w * 0.5 + 0.12, w * 0.5 - 0.12):
        make_arch_box(f"Kissa_Pilaster_{px:.1f}", (cx + px, yf + 0.04, oz + 4.78), (0.34, 0.18, 2.95), M_GRANITE, c, uv_tile=1.8, bevel=0.014)
    make_arch_box("Kissa_Cornice", (cx, yf - 0.08, oz + 6.22), (w + 0.34, 0.38, 0.24), M_GRANITE, c, uv_tile=1.6, bevel=0.022)

    for wi, wx in enumerate([-2.6, 0.0, 2.6]):
        build_recessed_window(f"Kissa_2F_Win_{wi}", cx + wx, yf + 0.02, oz + 4.86, 1.56, 1.48, 0.18, M_WOOD_DARK, M_WIN_2F, c, mullions_x=1, mullions_z=1, has_rail=True)

    # 3. Steep Sloped Slate Mansard Roof + Protruding 3D Dormer Window + Rain Downspouts!
    build_curved_kawara_eave("Kissa_Mansard_F", cx, yf + 0.65, oz + 8.05, w + 0.45, 2.25, 1.78, M_KAWARA, c, rafters=False, ridge_cap=True)
    make_arch_box("Kissa_Roof_Deck", (cx, cy + 0.5, oz + 7.15), (w - 0.2, d - 1.4, 1.80), M_KAWARA, c, uv_tile=2.2)
    # 3D Protruding Attic Dormer Window breaking the roofline!
    make_arch_box("Kissa_DormerBox", (cx, yf + 0.32, oz + 7.18), (1.65, 1.25, 1.22), M_PLASTER, c, uv_tile=1.8, bevel=0.015)
    build_recessed_window("Kissa_DormerWin", cx, yf - 0.30, oz + 7.16, 1.05, 0.86, 0.12, M_WOOD_DARK, M_SHOJI, c, mullions_x=1, mullions_z=1)
    build_curved_kawara_eave("Kissa_DormerRoof", cx, yf + 0.20, oz + 8.05, 1.98, 1.55, 0.42, M_KAWARA, c, rafters=False)

    build_rain_downspout("Kissa_Amadoi_L", cx - w * 0.5 - 0.06, yf - 0.02, oz, oz + 6.20, c)
    build_rain_downspout("Kissa_Amadoi_R", cx + w * 0.5 + 0.06, yf - 0.02, oz, oz + 6.20, c)


# ---------------------------------------------------------------------------
# 7. FLANKING NEIGHBORHOOD CONTEXT + LIVED-IN PROPS + DISTANT SKYLINE
# ---------------------------------------------------------------------------

def build_flanking_context():
    c = col_hero
    oz = 0.18
    # East Neighbor (Timber Ramen Shop at X = +11.8) w/ recessed shoji & curved eave
    rx, ry = 11.8, 9.5
    rw, rd = 7.4, 6.0
    yf = ry - rd * 0.5
    make_arch_box("EastRamen_1F", (rx, ry + 0.12, oz + 1.55), (rw, rd - 0.24, 3.10), M_WOOD_DARK, c, uv_tile=2.2, vcol_bot=(0.56, 0.54, 0.52))
    make_arch_box("EastRamen_2F", (rx, ry + 0.18, oz + 4.18), (rw - 0.15, rd - 0.36, 2.20), M_PLASTER, c, uv_tile=2.6)
    build_recessed_window("EastRamen_Shop", rx - 0.5, yf, oz + 1.55, 4.2, 2.0, 0.22, M_WOOD_DARK, M_SHOJI, c, mullions_x=3, mullions_z=2)
    build_recessed_window("EastRamen_2FW",  rx, yf + 0.18, oz + 4.18, 2.2, 1.28, 0.16, M_WOOD_DARK, M_SHOJI, c, mullions_x=2, mullions_z=1)
    build_curved_kawara_eave("EastRamen_Eave", rx, yf - 0.55, oz + 3.15, rw + 0.5, 1.25, 0.40, M_KAWARA, c, rafters=True)
    build_curved_kawara_eave("EastRamen_Roof", rx, ry - 1.4, oz + 6.95, rw + 1.1, 3.8, 1.55, M_KAWARA, c, rafters=True, ridge_cap=True)
    build_rain_downspout("EastRamen_Amadoi", rx - rw * 0.5 - 0.06, yf, oz, oz + 5.25, c)

    # West Neighbor (Modern Japanese Concrete Shophouse at X = -15.4)
    wx, wy = -15.4, 9.8
    ww, wd = 7.6, 6.0
    ywf = wy - wd * 0.5
    make_arch_box("WestShop_Body", (wx, wy + 0.14, oz + 2.85), (ww, wd - 0.28, 5.70), M_DADO_TILE, c, uv_tile=2.2, vcol_bot=(0.58, 0.58, 0.60))
    make_arch_box("WestShop_Para", (wx, wy + 0.14, oz + 5.82), (ww + 0.2, wd - 0.10, 0.28), M_GRANITE, c, bevel=0.02)
    build_recessed_window("WestShop_1F", wx, ywf, oz + 1.58, 5.4, 2.25, 0.24, M_IRON, M_KISSA_WIN, c, mullions_x=3, mullions_z=1)
    build_recessed_window("WestShop_2F", wx, ywf, oz + 4.35, 5.0, 1.55, 0.18, M_IRON, M_KISSA_WIN, c, mullions_x=2, mullions_z=1)

    # Low South Embankment Wall & Pedestrian Railing (keeps 3/4 view open while framing street-level!)
    make_arch_box("SouthWall_Base", (0.0, -7.8, oz + 0.45), (46.0, 0.42, 0.90), M_GRANITE, col_road, uv_tile=2.0, bevel=0.02, vcol_bot=(0.56, 0.56, 0.58))
    make_arch_box("SouthWall_Cap",  (0.0, -7.8, oz + 0.94), (46.2, 0.52, 0.12), M_DADO_TILE, col_road, uv_tile=1.6, bevel=0.015)

    # Distant subtle Nagoya TV Tower silhouette far down the East vanishing point (lets cloudy sky breathe!)
    tx_t, ty_t = 58.0, 2.2
    for lx, ly in [(-1.8, -1.8), (1.8, -1.8), (1.8, 1.8), (-1.8, 1.8)]:
        make_arch_box(f"PilotTower_Leg_{lx}_{ly}", (tx_t + lx * 0.55, ty_t + ly * 0.55, 5.2), (0.55, 0.55, 10.4),
                      M_WHITE_TRIM, col_bg, rot=(ly * 0.08, -lx * 0.08, 0.0), vcol_ao=False)
    make_arch_box("PilotTower_Deck1", (tx_t, ty_t, 10.6), (3.8, 3.8, 1.4), M_WHITE_TRIM, col_bg, vcol_ao=False)
    make_cyl("PilotTower_Shaft", (tx_t, ty_t, 14.5), 1.15, 6.8, M_WHITE_TRIM, col_bg, segs=8, r2=0.72)
    make_arch_box("PilotTower_Deck2", (tx_t, ty_t, 18.0), (2.6, 2.6, 1.1), M_WHITE_TRIM, col_bg, vcol_ao=False)
    make_cyl("PilotTower_Spire", (tx_t, ty_t, 22.0), 0.34, 7.2, M_WHITE_TRIM, col_bg, segs=8, r2=0.05)


def build_pilot_props_and_trees():
    c = col_props
    oz = 0.18

    # 1. REAL ALPHA-CUTOUT JAPANESE ZELKOVA TREES (dappled organic shadows across the sidewalk!)
    build_alpha_zelkova_tree("Zelkova_WestCorner", -11.6, 6.2, oz, col_trees, scale=1.08, seed=3)
    build_alpha_zelkova_tree("Zelkova_EastAlley",    8.0, 6.4, oz, col_trees, scale=1.00, seed=7)
    build_alpha_zelkova_tree("Zelkova_SouthL",      -8.5, -5.8, oz, col_trees, scale=1.06, seed=11)
    build_alpha_zelkova_tree("Zelkova_SouthR",       7.5, -5.8, oz, col_trees, scale=1.10, seed=17)
    build_alpha_zelkova_tree("Zelkova_FarE",        18.2,  6.2, oz, col_trees, scale=1.12, seed=23)

    # 2. Grounded Contact AO under our 3 PSX/3DS NPCs at the Bus Stop!
    for tag, nx, ny in [("Adult", -5.65, 4.55), ("Woman", -4.65, 4.35), ("Driver", -3.55, 4.35)]:
        add_ao(f"NPC_AO_{tag}", nx, ny, oz, 0.80, 0.80, c)

    # 3. Bus Stop Pole (w/ crisp mapped Nagoya Bus Sign Disc!) + Weathered Cedar Bench w/ Parcel & Umbrella!
    bx, by = -2.85, 4.35
    add_ao("BusStop_AO", bx, by, oz, 0.85, 0.85, c)
    make_cyl("BusStop_Base", (bx, by, oz + 0.12), 0.24, 0.24, M_GRANITE, c, segs=10)
    make_cyl("BusStop_Pole", (bx, by, oz + 1.18), 0.042, 2.15, M_IRON, c, segs=8)
    make_cyl("BusStop_Disc", (bx, by, oz + 2.18), 0.34, 0.07, M_WHITE_TRIM, c, segs=18, rot=(math.pi * 0.5, 0, 0))
    # Mapped circular sign faces on both sides of the bus stop disc!
    for side_y in (-1.0, 1.0):
        dbm = bmesh.new()
        uv_l = dbm.loops.layers.uv.verify()
        vc = dbm.verts.new((0.0, 0.0, 0.0))
        ring_v = [dbm.verts.new((math.cos(a) * 0.33, 0.0, math.sin(a) * 0.33)) for a in [(k / 18.0) * 6.283 for k in range(18)]]
        for k in range(18):
            kn = (k + 1) % 18
            df = dbm.faces.new((vc, ring_v[k], ring_v[kn]) if side_y < 0 else (vc, ring_v[kn], ring_v[k]))
            for lp in df.loops:
                lp[uv_l].uv = (0.5 + lp.vert.co.x / 0.66, 0.5 + lp.vert.co.z / 0.66)
        finish_mesh(f"BusStop_Face_{side_y:.0f}", dbm, M_SIGN_BUS, c, loc=(bx, by + side_y * 0.038, oz + 2.18))

    # Cedar Waiting Bench (slatted timber + cast iron legs!)
    add_ao("Bench_AO", -4.45, 5.25, oz, 2.1, 0.85, c)
    for si, sy_o in enumerate([-0.14, 0.0, 0.14]):
        make_arch_box(f"Bench_Slat_{si}", (-4.45, 5.25 + sy_o, oz + 0.44), (1.84, 0.11, 0.045), M_WOOD_DARK, c, uv_tile=1.4, bevel=0.008)
    for bi, bz_o in enumerate([0.66, 0.82]):
        make_arch_box(f"Bench_Back_{bi}", (-4.45, 5.45, oz + bz_o), (1.84, 0.045, 0.12), M_WOOD_DARK, c, uv_tile=1.4, bevel=0.008)
    for lx in (-5.18, -3.72):
        make_arch_box(f"Bench_Leg_{lx:.1f}", (lx, 5.25, oz + 0.22), (0.08, 0.48, 0.44), M_IRON, c, bevel=0.008)
    # Forgotten twine-tied bakery parcel & folded navy umbrella
    make_arch_box("Bench_Parcel", (-4.96, 5.24, oz + 0.54), (0.28, 0.22, 0.16), M_PARCEL, c, rot=(0, 0, 0.14), bevel=0.008)
    make_arch_box("Bench_Twine",  (-4.96, 5.24, oz + 0.54), (0.29, 0.025, 0.17), M_WHITE_TRIM, c, rot=(0, 0, 0.14), vcol_ao=False)
    make_tube("Bench_Umbrella", (-3.95, 5.18, oz + 0.49), (-3.50, 5.30, oz + 0.49), 0.022, M_UMBRELLA, c, segs=8)

    # 4. Parked Japanese Mamachari Bicycle outside Machiya!
    def build_bike(bname, x, y, yaw):
        add_ao(f"{bname}_AO", x, y, oz, 1.95, 0.75, c)
        ca, sa = math.cos(yaw), math.sin(yaw)
        lean = math.radians(7.0)
        def pt(lx, ly, lz):
            ly_l = ly * math.cos(lean) - lz * math.sin(lean)
            lz_l = ly * math.sin(lean) + lz * math.cos(lean)
            return (x + lx * ca - ly_l * sa, y + lx * sa + ly_l * ca, oz + lz_l)
        for tag, wx in [("F", 0.54), ("R", -0.54)]:
            make_cyl(f"{bname}_Tire_{tag}", pt(wx, 0, 0.32), 0.32, 0.055, M_TIRE, c, segs=16, rot=(math.pi * 0.5 + lean, 0, yaw))
            make_cyl(f"{bname}_Rim_{tag}",  pt(wx, 0, 0.32), 0.25, 0.062, M_PIPE_ALU, c, segs=14, rot=(math.pi * 0.5 + lean, 0, yaw))
        for si, (a, b, r) in enumerate([
            (pt(-0.54, 0, 0.32), pt(-0.06, 0, 0.28), 0.017), (pt(-0.54, 0, 0.32), pt(-0.22, 0, 0.78), 0.017),
            (pt(-0.06, 0, 0.28), pt(-0.22, 0, 0.78), 0.020), (pt(-0.06, 0, 0.28), pt(0.42, 0, 0.62), 0.020),
            (pt(0.42, 0, 0.62),  pt(0.36, 0, 0.96), 0.020),  (pt(0.54, 0, 0.32),  pt(0.42, 0, 0.62), 0.017),
        ]):
            make_tube(f"{bname}_Frm_{si}", a, b, r, M_BIKE_TEAL, c, segs=6)
        make_tube(f"{bname}_HBar", pt(0.34, -0.26, 0.98), pt(0.34, 0.26, 0.98), 0.014, M_IRON, c, segs=6)
        make_arch_box(f"{bname}_Saddle", pt(-0.24, 0, 0.84), (0.24, 0.15, 0.06), M_WOOD_DARK, c, rot=(lean, 0, yaw), bevel=0.01)
        make_arch_box(f"{bname}_Basket", pt(0.52, 0, 0.80), (0.28, 0.34, 0.22), M_IRON, c, rot=(lean, 0, yaw), bevel=0.01)

    build_bike("Bike_Machiya", -8.35, 5.55, math.radians(-14))

    # 5. Cafe A-Frame Chalkboard Menu Sign + Bistro Table outside Kissa!
    mx, my, myaw = 0.65, 5.15, math.radians(-20)
    add_ao("Menu_AO", mx, my, oz, 0.72, 0.65, c)
    for sgn, tag in [(-1.0, "F"), (1.0, "B")]:
        make_arch_box(f"Menu_Frm_{tag}", (mx - sgn * 0.12 * math.sin(myaw), my + sgn * 0.12 * math.cos(myaw), oz + 0.46),
                      (0.54, 0.04, 0.92), M_WOOD_DARK, c, rot=(sgn * math.radians(14), 0, myaw), bevel=0.008)
        make_arch_box(f"Menu_Brd_{tag}", (mx - sgn * 0.14 * math.sin(myaw), my + sgn * 0.14 * math.cos(myaw), oz + 0.50),
                      (0.44, 0.02, 0.68), M_CHALK, c, rot=(sgn * math.radians(14), 0, myaw), vcol_ao=False)

    # 6. Outdoor AC Condenser Unit (Shitsugaiki) tucked in the narrow alley between Machiya & Kissa!
    ax, ay = -1.95, 6.95
    add_ao("AC_Alley_AO", ax, ay, oz, 0.96, 0.56, c)
    make_arch_box("AC_Alley_Body", (ax, ay, oz + 0.35), (0.78, 0.32, 0.56), M_WHITE_TRIM, c, bevel=0.014, vcol_bot=(0.68, 0.68, 0.68))
    make_cyl("AC_Alley_Fan", (ax - 0.14, ay - 0.165, oz + 0.35), 0.20, 0.03, M_IRON, c, segs=14, rot=(math.pi * 0.5, 0, 0))
    make_cyl("AC_Alley_Pipe", (ax + 0.42, ay, oz + 1.35), 0.035, 2.30, M_WHITE_TRIM, c, segs=6)

    # 7. Japanese Concrete Utility Poles (Denchu) + High Overhead Catenary Cables (Z = 6.5..7.2m!)
    poles = [(-10.8, 4.02, True), (-0.4, 4.02, False), (10.6, 4.02, True)]
    for pi, (px, py, has_tr) in enumerate(poles):
        add_ao(f"Pole_{pi}_AO", px, py, oz, 0.72, 0.72, c)
        make_cyl(f"Pole_{pi}_Shaft", (px, py, oz + 3.70), 0.145, 7.40, M_CONC_POLE, c, segs=10, r2=0.095, uv_scale=2.0)
        make_cyl(f"Pole_{pi}_WarnY", (px, py, oz + 1.38), 0.142, 0.42, M_TENJI, c, segs=10, r2=0.138)
        make_cyl(f"Pole_{pi}_WarnB", (px, py, oz + 1.38), 0.144, 0.12, M_IRON, c, segs=10, r2=0.142)
        for zi, z_arm in enumerate([6.45, 7.05]):
            make_arch_box(f"Pole_{pi}_Arm_{zi}", (px, py, oz + z_arm), (0.10, 1.35, 0.09), M_IRON, c, vcol_ao=False)
            for dy in (-0.55, -0.22, 0.22, 0.55):
                make_cyl(f"Pole_{pi}_Ins_{zi}_{dy:.2f}", (px, py + dy, oz + z_arm + 0.09), 0.04, 0.12, M_WHITE_TRIM, c, segs=6)
        if has_tr:
            make_cyl(f"Pole_{pi}_Trans", (px + 0.34, py, oz + 5.65), 0.22, 0.72, M_CONC_POLE, c, segs=10)

    # Overhead slack parabolic catenary wires
    for pi in range(len(poles) - 1):
        x0, y0, _ = poles[pi]
        x1, y1, _ = poles[pi + 1]
        for wi, (dy, z_h, sag) in enumerate([(-0.52, 7.18, 0.34), (0.0, 7.18, 0.30), (0.52, 7.18, 0.36), (-0.36, 6.58, 0.28)]):
            bm = bmesh.new()
            v0, v1 = Vector((x0, y0 + dy, oz + z_h)), Vector((x1, y1 + dy, oz + z_h))
            pts = [v0.lerp(v1, i / 8.0) - Vector((0, 0, sag * 4.0 * (i / 8.0) * (1.0 - i / 8.0))) for i in range(9)]
            rings = []
            for idx, p in enumerate(pts):
                tang = (pts[min(8, idx + 1)] - pts[max(0, idx - 1)]).normalized()
                uv_ = tang.cross(Vector((0, 0, 1))).normalized()
                vv_ = tang.cross(uv_).normalized()
                rings.append([bm.verts.new(p + (uv_ * math.cos(a) + vv_ * math.sin(a)) * 0.014) for a in [(k / 5.0) * 6.283 for k in range(5)]])
            for idx in range(8):
                for k in range(5):
                    kn = (k + 1) % 5
                    bm.faces.new((rings[idx][k], rings[idx][kn], rings[idx + 1][kn], rings[idx + 1][k]))
            finish_mesh(f"Wire_{pi}_{wi}", bm, M_WIRE, c)

    # 8. Streetlamps (sleek Japanese urban twin-globe lamps)
    for li, (lx, ly) in enumerate([(-9.2, 4.12), (4.8, 4.12), (-3.0, -4.12), (8.5, -4.12)]):
        add_ao(f"Lamp_{li}_AO", lx, ly, oz, 0.9, 0.9, c)
        make_arch_box(f"Lamp_{li}_Base", (lx, ly, oz + 0.14), (0.44, 0.44, 0.28), M_GRANITE, c, bevel=0.018)
        make_cyl(f"Lamp_{li}_Post", (lx, ly, oz + 1.85), 0.085, 3.20, M_IRON, c, segs=10, r2=0.065)
        make_arch_box(f"Lamp_{li}_Arm", (lx, ly, oz + 3.22), (0.88, 0.10, 0.09), M_IRON, c)
        for dx in (-0.34, 0.34):
            make_cyl(f"Lamp_{li}_Globe_{dx:.2f}", (lx + dx, ly, oz + 2.98), 0.14, 0.28, M_LANTERN, c, segs=10)
            make_cyl(f"Lamp_{li}_Cap_{dx:.2f}",   (lx + dx, ly, oz + 3.15), 0.17, 0.05, M_IRON, c, segs=10)


# ---------------------------------------------------------------------------
# 8. ASSEMBLE PILOT BLOCK + NAGOYA BUS -> EXPORT CLEAN GLB/BLEND -> CYCLES QA!
# ---------------------------------------------------------------------------

build_pilot_road_and_sidewalks()
build_hero_machiya()
build_hero_kissa()
build_flanking_context()
build_pilot_props_and_trees()

# Integrate Nagoya City Bus (NS-355, 1,142 tris, 1 draw call!)
bpy.ops.import_scene.gltf(filepath=BUS_GLB)
bus_main = None
for o in list(scene.objects):
    if o.type == "MESH" and o.name.startswith("NagoyaBus"):
        link_c(o, col_bus)
        o.location = (1.2, 1.65, 0.02)
        bus_main = o
if bus_main is not None:
    bao = add_ao("NagoyaBus_AO", 0.0, 0.0, 0.0, 10.6, 3.2, col_bus)
    bao.parent = bus_main

# Export clean Godot-ready GLB & editable .blend (WITHOUT NPCs so Godot instances our 3 NPC GLBs cleanly!)
bpy.ops.object.select_all(action="SELECT")
glb_out = os.path.join(PILOT_DIR, "scene_sakae_pilot.glb")
blend_out = os.path.join(PILOT_DIR, "scene_sakae_pilot.blend")
bpy.ops.export_scene.gltf(filepath=glb_out, export_format="GLB", export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=blend_out)

total_tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in scene.objects if o.type == "MESH")
print(f"Exported Pilot Block: {glb_out} ({os.path.getsize(glb_out)/1024:.1f} KB, {total_tris} tris)")

# --- NOW IMPORT OUR 3 APPROVED PSX/3DS NPCS FOR CYCLES VISUAL QA RENDERS! ---
for path, loc, rz in [
    (ADULT_GLB,  (-5.65, 4.55, 0.18), math.radians(-24)),
    (WOMAN_GLB,  (-4.65, 4.35, 0.18), math.radians(-18)),
    (DRIVER_GLB, (-3.55, 4.35, 0.18), math.radians(-26)),
]:
    if os.path.exists(path):
        before = set(scene.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        for o in scene.objects:
            if o not in before and o.parent is None:
                o.location = loc
                o.rotation_mode = "XYZ"
                o.rotation_euler = (0, 0, rz)
scene.frame_set(1)

# --- REAL CLOUDY JAPANESE AFTERNOON HDRI SKY + CRISP RAKING SUNLIGHT ---
world = bpy.data.worlds.new("PilotCloudySky")
scene.world = world
world.use_nodes = True
wt = world.node_tree
wt.nodes.clear()
w_out = wt.nodes.new("ShaderNodeOutputWorld")
w_bg  = wt.nodes.new("ShaderNodeBackground")
w_env = wt.nodes.new("ShaderNodeTexEnvironment")
w_env.image = load_img(HDRI_SKY, "Linear Rec.709" if "Linear Rec.709" in [i.identifier for i in bpy.data.images.new("_tmp", 1, 1).colorspace_settings.bl_rna.properties["name"].enum_items] else "Linear")
w_map = wt.nodes.new("ShaderNodeMapping")
w_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(115))
w_tc  = wt.nodes.new("ShaderNodeTexCoord")
wt.links.new(w_tc.outputs["Generated"], w_map.inputs["Vector"])
wt.links.new(w_map.outputs["Vector"], w_env.inputs["Vector"])
wt.links.new(w_env.outputs["Color"], w_bg.inputs["Color"])
w_bg.inputs["Strength"].default_value = 0.78
wt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

# Crisp grounded late-afternoon directional sun (casting dappled leaf shadows & deep eave relief!)
sd = bpy.data.lights.new("Sun_Pilot", type="SUN")
sd.energy = 3.2
sd.color = (1.0, 0.93, 0.84)
sd.angle = math.radians(1.4)
so = bpy.data.objects.new("Sun_Pilot", sd)
scene.collection.objects.link(so)
so.rotation_euler = (math.radians(62), math.radians(6), math.radians(-38))

# Warm shop spill point lights
for idx, (lx, ly, col) in enumerate([(-6.0, 6.0, (1.0, 0.74, 0.36)), (2.4, 6.2, (1.0, 0.76, 0.42))]):
    ld = bpy.data.lights.new(f"Spill_{idx}", type="POINT")
    ld.color = col
    ld.energy = 32.0
    ld.shadow_soft_size = 0.45
    lo = bpy.data.objects.new(f"Spill_{idx}", ld)
    lo.location = (lx, ly, 1.95)
    scene.collection.objects.link(lo)

cd = bpy.data.cameras.new("Cam_Pilot")
co = bpy.data.objects.new("Cam_Pilot", cd)
scene.collection.objects.link(co)
scene.camera = co

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - High Contrast"
except Exception:
    pass
scene.view_settings.exposure = -0.15


def shoot(pos, target, lens, fname):
    co.location = Vector(pos)
    co.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    scene.render.filepath = os.path.join(RENDER_DIR, fname)
    bpy.ops.render.render(write_still=True)


# 1. Signature Shoulder-Height Walkable Street View (Machiya + Bike + Alpha Tree + 3 NPCs + Kissa + Bus + Cloudy Sky!)
shoot((-12.4, 1.85, 1.66), (2.2, 4.65, 2.05), 34.0, "render_pilot_street_walk.png")
# 2. 3/4 Elevated Hero Block View (Direct Before-vs-After comparison against old cubical street!)
shoot((-15.5, -12.8, 8.8), (0.8, 4.5, 2.4), 32.0, "render_pilot_34_hero.png")
# 3. Architectural Relief & Alpha-Tree Close-up (Recessed Koshi/Shoji, Noren, Kissa Awning, Beveled Curbs & 3 PSX/3DS NPCs!)
shoot((-8.4, -0.4, 2.05), (-2.2, 5.2, 1.85), 38.0, "render_pilot_facade_detail.png")

print("SAKAE HERO BLOCK PILOT BUILT & QA-RENDERED!")
