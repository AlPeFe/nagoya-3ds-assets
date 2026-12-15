#!/usr/bin/env python3
"""
Blender 5.3 Headless Builder:
"Sakae-machi Main Street" (栄町大通り) — Full Pokemon 3DS Japanese City Main Avenue
Inspired by Pokemon Sun & Moon (Hau'oli City Commercial District + Malie City)
and Pokemon X & Y (Lumiose Boulevard + Marina).

Features:
  - 60m x 34m full Main Avenue with North-South cross-street intersection, 3 crosswalks,
    Japanese yellow tactile blocks, and 2 overhead Japanese traffic signal poles
  - 5 distinct North-side Japanese buildings:
      1. Sakae Konbini (Corner Mart)
      2. Traditional Machiya Boutique (Malie green kawara + indigo noren + shoji)
      3. Urban Kissa Cafe & Bakery (Marina striped awning + ivy + blue-slate mansard)
      4. Sakae Ramen & Sweets (Hau'oli terracotta kawara + yakisugi + crimson noren + chochin)
      5. Sakae Civic / Transit Center (Hau'oli curved modern sky-glass landmark)
  - Full South-side Promenade (designed low-profile so 3/4 overworld view stays unobstructed!):
      - Sakae Flower & Tea Kiosk (West corner)
      - Central Pocket Park & Tiered Stone Fountain Plaza w/ benches, grass lawns & fences
      - Neighborhood Bookshop Annex (East block)
  - 8 Japanese stone pagoda dual-lantern streetlamps, bus stop (市バス 栄), vending machines,
    red postbox, cafe bistro tables, lush multi-puff hand-painted trees & hedges
  - Adapted Nagoya City Bus (NS-355) cleanly integrated (with parented contact AO for Godot drive!)

Exports:
  - assets/scene_pokemon_main_street/scene_pokemon_main_street.glb
  - assets/scene_pokemon_main_street/scene_pokemon_main_street.blend
  - renders/render_main_street_overworld_day.png
  - renders/render_main_street_boulevard_sunset.png
  - renders/render_main_street_plaza_day.png
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import street_3x_expansion as exp3x

REPO_ROOT  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUS_GLB    = os.path.join(REPO_ROOT, "assets", "bus_nagoya_ns355", "nagoya_bus_3ds_512.glb")
OUT_DIR    = os.path.join(REPO_ROOT, "assets", "scene_pokemon_main_street")
RENDER_DIR = os.path.join(REPO_ROOT, "renders")

ARCH_IMG   = os.path.join(OUT_DIR, "atlas_main_arch_512.png")
ARCH_EM    = os.path.join(OUT_DIR, "atlas_main_arch_emissive.png")
SHOP_IMG   = os.path.join(OUT_DIR, "atlas_town_shops_512.png")
SHOP_EM    = os.path.join(OUT_DIR, "atlas_town_shops_emissive.png")
AO_IMG     = os.path.join(OUT_DIR, "contact_ao_128.png")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

col_road   = bpy.data.collections.new("Town_Roads_Plazas")
col_north  = bpy.data.collections.new("Town_North_Buildings")
col_south  = bpy.data.collections.new("Town_South_Park_Kiosks")
col_props  = bpy.data.collections.new("Town_Japanese_Props")
col_bus    = bpy.data.collections.new("Town_Nagoya_Bus")
col_lights = bpy.data.collections.new("Lighting_Cameras")
for c in (col_road, col_north, col_south, col_props, col_bus, col_lights):
    scene.collection.children.link(c)


def link_c(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


# ---------------------------------------------------------------------------
# 1. MATERIALS (Clean Hand-Painted 3DS Matte + Controlled Emissives)
# ---------------------------------------------------------------------------

def load_img(path):
    im = bpy.data.images.load(path, check_existing=True)
    im.pack()
    return im


def make_mat(name, img_path=None, emis_path=None, color=None, roughness=0.86,
             metallic=0.0, emit_strength=0.0, alpha_img=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    if alpha_img:
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = load_img(alpha_img)
        tx.extension = "CLIP"
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tx.outputs["Alpha"], bsdf.inputs["Alpha"])
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        return mat

    if img_path:
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = load_img(img_path)
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    elif color:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)

    if emis_path and emit_strength > 0.0:
        txe = nt.nodes.new("ShaderNodeTexImage")
        txe.image = load_img(emis_path)
        nt.links.new(txe.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    elif emit_strength > 0.0 and color:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    return mat


def make_tinted_mat(name, img_path, tint=(1.0, 1.0, 1.0), roughness=0.88, metallic=0.0):
    """Multiply hand-painted atlas texture by a grounded tint (exports cleanly as baseColorTexture + baseColorFactor in glTF!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = load_img(img_path)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(tx.outputs["Color"], mix.inputs[6])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


M_ARCH    = make_mat("Town_Arch_Atlas",    img_path=ARCH_IMG, roughness=0.86)
M_ARCH_W  = make_mat("Town_Arch_Windows",  img_path=ARCH_IMG, emis_path=ARCH_EM, roughness=0.32, emit_strength=0.65)
M_SHOP    = make_mat("Town_Shops_Atlas",   img_path=SHOP_IMG, roughness=0.84)
M_SHOP_EM = make_mat("Town_Shops_Glow",    img_path=SHOP_IMG, emis_path=SHOP_EM, roughness=0.35, emit_strength=0.65)
M_LEAF_SUN   = make_tinted_mat("Town_Leaf_Sun",   SHOP_IMG, tint=(0.72, 0.78, 0.65), roughness=0.88)
M_LEAF_SHADE = make_tinted_mat("Town_Leaf_Shade", SHOP_IMG, tint=(0.40, 0.54, 0.52), roughness=0.92)
M_WATER   = make_mat("Town_Fountain_Water", img_path=SHOP_IMG, roughness=0.14, metallic=0.08)
M_AO      = make_mat("Town_Contact_AO",    alpha_img=AO_IMG,  roughness=1.0)

M_STONE   = make_mat("Town_Granite",       color=(0.62, 0.64, 0.67), roughness=0.88)
M_STONE_D = make_mat("Town_SlateTrim",     color=(0.28, 0.32, 0.38), roughness=0.84)
M_CONC_P  = make_mat("Town_UtilityPole",   color=(0.54, 0.55, 0.56), roughness=0.92)
M_TIMBER  = make_mat("Town_DarkTimber",    color=(0.24, 0.17, 0.12), roughness=0.84)
M_IRON    = make_mat("Town_DarkIron",      color=(0.15, 0.18, 0.22), roughness=0.48, metallic=0.45)
M_WIRE    = make_mat("Town_CableBlack",    color=(0.07, 0.08, 0.10), roughness=0.72, metallic=0.15)
M_WHITE   = make_mat("Town_CreamWhite",    color=(0.86, 0.86, 0.84), roughness=0.82)
M_AC_BODY = make_mat("Town_AC_OffWhite",   color=(0.76, 0.77, 0.75), roughness=0.74, metallic=0.08)
M_YELLOW  = make_mat("Town_TactileYellow", color=(0.78, 0.66, 0.20), roughness=0.80)
M_REDPOST = make_mat("Town_PostboxRed",    color=(0.68, 0.16, 0.14), roughness=0.52)
M_ORANGE  = make_mat("Town_MirrorOrange",  color=(0.82, 0.34, 0.10), roughness=0.46)
M_MIRROR  = make_mat("Town_ConvexMirror",  color=(0.78, 0.82, 0.86), roughness=0.10, metallic=0.85)
M_BIKE_A  = make_mat("Town_BikeTeal",      color=(0.16, 0.30, 0.34), roughness=0.38, metallic=0.42)
M_BIKE_B  = make_mat("Town_BikeCream",     color=(0.74, 0.70, 0.60), roughness=0.42, metallic=0.25)
M_TIRE    = make_mat("Town_RubberTire",    color=(0.08, 0.08, 0.09), roughness=0.86)
M_CHALK   = make_mat("Town_Chalkboard",    color=(0.12, 0.14, 0.13), roughness=0.90)
M_UMBRELLA= make_mat("Town_UmbrellaNavy",  color=(0.14, 0.20, 0.34), roughness=0.68)
M_PARCEL  = make_mat("Town_KraftPaper",    color=(0.66, 0.54, 0.38), roughness=0.86)
M_LANTERN = make_mat("Town_Lantern_Glow",  color=(1.00, 0.90, 0.62), roughness=0.25, emit_strength=1.6)
M_CHOCHIN = make_mat("Town_Chochin_Glow",  color=(0.98, 0.32, 0.20), roughness=0.35, emit_strength=1.5)
M_TRUNK   = make_mat("Town_TreeBark",      color=(0.28, 0.21, 0.16), roughness=0.92)
M_SIG_GRN = make_mat("Town_Signal_Green",  color=(0.18, 0.88, 0.52), roughness=0.25, emit_strength=1.8)
M_SIG_RED = make_mat("Town_Signal_Red",    color=(0.92, 0.20, 0.18), roughness=0.25, emit_strength=1.4)
M_SIG_OFF = make_mat("Town_Signal_Off",    color=(0.14, 0.16, 0.18), roughness=0.45)
M_BALLAST = make_mat("Town_RailBallast",   color=(0.35, 0.34, 0.33), roughness=0.95)
M_RAIL    = make_mat("Town_RailSteel",     color=(0.38, 0.39, 0.42), roughness=0.36, metallic=0.78)
M_GLASS_DARK = make_mat("Town_SmokedGlass",color=(0.10, 0.14, 0.17), roughness=0.16, metallic=0.14)
M_TORII   = make_mat("Town_ShrineTorii",   color=(0.64, 0.18, 0.11), roughness=0.62)
M_KOBAN_RED = make_mat("Town_Koban_Glow",  color=(0.96, 0.14, 0.12), roughness=0.22, emit_strength=2.0)
M_FUMI_A  = make_mat("Town_Fumikiri_A",    color=(0.98, 0.14, 0.10), roughness=0.22, emit_strength=2.0)
M_FUMI_B  = make_mat("Town_Fumikiri_B",    color=(0.98, 0.14, 0.10), roughness=0.22, emit_strength=0.25)


# ---------------------------------------------------------------------------
# 2. UV CELL HELPERS & LOW-POLY GEOMETRY PRIMITIVES
# ---------------------------------------------------------------------------

def cell_uv(gx, gy, grid=4, pad=0.008):
    step = 1.0 / grid
    return (gx * step + pad, 1.0 - (gy + 1) * step + pad, (gx + 1) * step - pad, 1.0 - gy * step - pad)


# Atlas 1 (Architecture & Roads)
UV_ASPHALT   = cell_uv(0, 0)
UV_CROSSWALK = cell_uv(1, 0)
UV_INTERSECT = cell_uv(2, 0)
UV_SIDEWALK  = cell_uv(3, 0)

UV_KAWARA_G  = cell_uv(0, 1)
UV_SLATE     = cell_uv(1, 1)
UV_KAWARA_T  = cell_uv(2, 1)
UV_MODGLASS  = cell_uv(3, 1)

UV_MALIE     = cell_uv(0, 2)
UV_STUCCO    = cell_uv(1, 2)
UV_YAKISUGI  = cell_uv(2, 2)
UV_MINTWALL  = cell_uv(3, 2)

UV_SHOJI     = cell_uv(0, 3)
UV_JPWIN     = cell_uv(1, 3)
UV_MDOOR     = cell_uv(2, 3)
UV_CAFE      = cell_uv(3, 3)

# Atlas 2 (Shops, Awnings, Foliage, Signs)
UV_NOREN_B   = cell_uv(0, 0)
UV_NOREN_R   = cell_uv(1, 0)
UV_AWN_RED   = cell_uv(2, 0)
UV_AWN_BLUE  = cell_uv(3, 0)

UV_CEDAR     = cell_uv(0, 1)
UV_KONBINI   = cell_uv(1, 1)
UV_KOSHI     = cell_uv(2, 1)
UV_WATER     = cell_uv(3, 1)

UV_FOLIAGE   = cell_uv(0, 2)
UV_FLOWERS   = cell_uv(1, 2)
UV_GRASS     = cell_uv(2, 2)
UV_COBBLE    = cell_uv(3, 2)

UV_SIGN_CAFE  = cell_uv(0, 3)
UV_SIGN_RAMEN = cell_uv(1, 3)
UV_SIGN_BUS   = cell_uv(2, 3)
UV_VENDING    = cell_uv(3, 3)


def make_box(name, loc, size, mat, uv_rect=None, col=col_props, rot=(0, 0, 0), rot_top=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if uv_rect is not None:
        uv_l = bm.loops.layers.uv.new("UVMap")
        u0, v0, u1, v1 = uv_rect
        for f in bm.faces:
            n = f.normal
            for lp in f.loops:
                co = lp.vert.co
                if abs(n.x) > 0.5:
                    u, v = co.y / size[1] + 0.5, co.z / size[2] + 0.5
                    if n.x < 0: u = 1.0 - u
                elif abs(n.y) > 0.5:
                    u, v = co.x / size[0] + 0.5, co.z / size[2] + 0.5
                    if n.y > 0: u = 1.0 - u
                else:
                    u, v = (co.y / size[1] + 0.5, co.x / size[0] + 0.5) if rot_top else (co.x / size[0] + 0.5, co.y / size[1] + 0.5)
                lp[uv_l].uv = (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_quad(name, loc, size_xy, mat, uv_rect=(0, 0, 1, 1), col=col_road, rot=(0, 0, 0), rot_uv=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    hw, hd = size_xy[0] * 0.5, size_xy[1] * 0.5
    v0 = bm.verts.new((-hw, -hd, 0.0))
    v1 = bm.verts.new(( hw, -hd, 0.0))
    v2 = bm.verts.new(( hw,  hd, 0.0))
    v3 = bm.verts.new((-hw,  hd, 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    if uv_rect is not None:
        uv_l = bm.loops.layers.uv.new("UVMap")
        u0, v0_, u1, v1_ = uv_rect
        coords = [(u0, v0_), (u1, v0_), (u1, v1_), (u0, v1_)] if not rot_uv else [(u0, v1_), (u0, v0_), (u1, v0_), (u1, v1_)]
        for lp, uv in zip(f.loops, coords):
            lp[uv_l].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_cyl(name, loc, radius, depth, mat, col=col_props, segs=10, rot=(0, 0, 0), r2=None, uv_rect=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=(radius if r2 is None else r2), depth=depth
    )
    if uv_rect is not None:
        uv_l = bm.loops.layers.uv.new("UVMap")
        u0, v0, u1, v1 = uv_rect
        for f in bm.faces:
            for lp in f.loops:
                co = lp.vert.co
                u = min(1.0, max(0.0, co.x / (radius * 2.0 + 1e-4) + 0.5))
                v = min(1.0, max(0.0, co.y / (radius * 2.0 + 1e-4) + 0.5))
                lp[uv_l].uv = (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_hip_roof(name, loc, w_bot, d_bot, w_top, d_top, height, mat, uv_rect, col):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    hw, hd = w_bot * 0.5, d_bot * 0.5
    tw, td = w_top * 0.5, d_top * 0.5
    b0, b1, b2, b3 = bm.verts.new((-hw, -hd, 0)), bm.verts.new((hw, -hd, 0)), bm.verts.new((hw, hd, 0)), bm.verts.new((-hw, hd, 0))
    t0, t1, t2, t3 = bm.verts.new((-tw, -td, height)), bm.verts.new((tw, -td, height)), bm.verts.new((tw, td, height)), bm.verts.new((-tw, td, height))
    faces = [
        bm.faces.new((b0, b1, t1, t0)), bm.faces.new((b2, b3, t3, t2)),
        bm.faces.new((b1, b2, t2, t1)), bm.faces.new((b3, b0, t0, t3)),
        bm.faces.new((t0, t1, t2, t3)), bm.faces.new((b3, b2, b1, b0)),
    ]
    uv_l = bm.loops.layers.uv.new("UVMap")
    u0, v0, u1, v1 = uv_rect
    for f in faces:
        for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
            lp[uv_l].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.data.materials.append(mat)
    return obj


def make_sloped_eave(name, loc, width, depth, h_back, h_front, mat, uv_rect, col, rot_z=0.0):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    hw, hd, th = width * 0.5, depth * 0.5, 0.14
    tf0, tf1 = bm.verts.new((-hw, -hd, h_front)), bm.verts.new((hw, -hd, h_front))
    tb1, tb0 = bm.verts.new((hw,  hd, h_back)),  bm.verts.new((-hw,  hd, h_back))
    bf0, bf1 = bm.verts.new((-hw, -hd, h_front - th)), bm.verts.new((hw, -hd, h_front - th))
    bb1, bb0 = bm.verts.new((hw,  hd, h_back  - th)),  bm.verts.new((-hw,  hd, h_back  - th))
    faces = [
        bm.faces.new((tf0, tf1, tb1, tb0)), bm.faces.new((bf0, bf1, tf1, tf0)),
        bm.faces.new((bf1, bb1, tb1, tf1)), bm.faces.new((bb0, bf0, tf0, tb0)),
        bm.faces.new((bb0, bb1, bf1, bf0)),
    ]
    uv_l = bm.loops.layers.uv.new("UVMap")
    u0, v0, u1, v1 = uv_rect
    for f in faces:
        for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
            lp[uv_l].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, rot_z)
    obj.data.materials.append(mat)
    return obj


def make_foliage_puff(name, loc, radii, mat, uv_rect, col, subdiv=2):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        k = 1.0 + 0.08 * math.sin(v.co.x * 4.2 + v.co.y * 3.1) * math.cos(v.co.z * 3.5)
        v.co.x *= radii[0] * k
        v.co.y *= radii[1] * k
        v.co.z *= radii[2] * k
    uv_l = bm.loops.layers.uv.new("UVMap")
    u0, v0, u1, v1 = uv_rect
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            u = math.atan2(co.y, co.x) / (2.0 * math.pi) + 0.5
            v = min(1.0, max(0.0, co.z / (radii[2] * 2.0) + 0.5))
            lp[uv_l].uv = (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.location = loc
    obj.data.materials.append(mat)
    return obj


def add_ao(name, x, y, z, sx, sy, col=col_road):
    return make_quad(name, (x, y, z + 0.012), (sx, sy), M_AO, (0, 0, 1, 1), col)


def build_tree(name, x, y, oz, col, scale=1.0):
    """Natural Japanese urban street tree (zelkova/camphor): forked trunk, asymmetric layered
    canopy masses with daylight sky-gaps, and cool blue-olive undersides (no sphere clones!)."""
    add_ao(f"{name}_AO", x, y, oz, 3.0 * scale, 3.0 * scale, col)
    # Deterministic per-tree yaw & slight natural lean from coordinates
    yaw = ((abs(x) * 1.37 + abs(y) * 2.19) % 6.283)
    ca, sa = math.cos(yaw), math.sin(yaw)

    def rxy(dx, dy):
        return (x + (dx * ca - dy * sa) * scale, y + (dx * sa + dy * ca) * scale)

    # Slightly organic tapering main trunk + 3 diverging primary limbs
    make_cyl(f"{name}_Trunk", (x, y, oz + 1.05 * scale), 0.20 * scale, 2.15 * scale, M_TRUNK, col, segs=7, r2=0.13 * scale)
    for bi, (dx, dy, dz, tilt_x, tilt_y, blen) in enumerate([
        (-0.36, -0.14, 2.15, -0.18, -0.44, 1.15),
        ( 0.42,  0.10, 2.22,  0.14,  0.46, 1.20),
        (-0.08,  0.34, 2.30, -0.42, -0.08, 1.05),
    ]):
        bx, by = rxy(dx, dy)
        make_cyl(f"{name}_Limb_{bi}", (bx, by, oz + dz * scale), 0.085 * scale, blen * scale,
                 M_TRUNK, col, segs=6, rot=(tilt_x, tilt_y, yaw), r2=0.048 * scale)

    # Asymmetric layered canopy clusters with deliberate sky gaps + cool shaded undersides!
    # Format: (offset_xyz, radii_xyz, is_shaded_underside)
    clusters = [
        # Cool-olive lower underside masses
        ((-0.88, -0.32, 2.48), (1.02, 0.86, 0.56), True),
        (( 0.92,  0.18, 2.58), (1.08, 0.90, 0.58), True),
        ((-0.14,  0.84, 2.62), (0.94, 0.84, 0.54), True),
        # Sunlit upper asymmetric outer crowns leaving visible sky gaps between lobes
        ((-0.78, -0.22, 3.02), (0.96, 0.82, 0.64), False),
        (( 0.86,  0.22, 3.18), (1.04, 0.88, 0.68), False),
        (( 0.04,  0.56, 3.42), (0.92, 0.84, 0.62), False),
        ((-0.24, -0.18, 3.74), (0.78, 0.72, 0.52), False),
    ]
    for idx, (off, rad, shaded) in enumerate(clusters):
        cx, cy = rxy(off[0], off[1])
        make_foliage_puff(
            f"{name}_Leaf_{idx}",
            (cx, cy, oz + off[2] * scale),
            (rad[0] * scale, rad[1] * scale, rad[2] * scale),
            M_LEAF_SHADE if shaded else M_LEAF_SUN, UV_FOLIAGE, col, subdiv=1
        )


def make_tube_segment(name, p0, p1, radius, mat, col, segs=6):
    """Create a slim cylinder segment connecting 3D points p0 -> p1 (cables, bike frames, pipes)."""
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    length = d.length
    if length < 1e-4:
        return None
    mid = (v0 + v1) * 0.5
    rot = d.normalized().to_track_quat("Z", "Y").to_euler()
    return make_cyl(name, mid, radius, length, mat, col, segs=segs, rot=rot)


def build_catenary_wire(name, p0, p1, sag, mat, col, segs=8, radius=0.014):
    """Slack parabolic overhead Japanese utility cable (kept high above eye-level!)."""
    v0, v1 = Vector(p0), Vector(p1)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    pts = []
    for i in range(segs + 1):
        t = i / float(segs)
        p = v0.lerp(v1, t)
        p.z -= sag * 4.0 * t * (1.0 - t)
        pts.append(p)
    n_ring = 5
    rings = []
    for i, p in enumerate(pts):
        tang = (pts[min(segs, i + 1)] - pts[max(0, i - 1)]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u_v = tang.cross(ref).normalized()
        v_v = tang.cross(u_v).normalized()
        rings.append([bm.verts.new(p + (u_v * math.cos(a) + v_v * math.sin(a)) * radius)
                      for a in [(k / float(n_ring)) * 2.0 * math.pi for k in range(n_ring)]])
    for i in range(segs):
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(mat)
    return obj


def build_utility_pole(name, x, y, oz, col, has_transformer=False, yaw=0.0):
    """Authentic Japanese concrete utility pole (denchu) with crossarms, insulators & warning band."""
    add_ao(f"{name}_AO", x, y, oz, 0.72, 0.72, col)
    make_cyl(f"{name}_Shaft", (x, y, oz + 3.70), 0.145, 7.40, M_CONC_P, col, segs=8, r2=0.095)
    # Waist-height yellow/dark safety stripe band (iconic Japanese street scale marker)
    make_cyl(f"{name}_WarnY", (x, y, oz + 1.38), 0.142, 0.42, M_YELLOW, col, segs=8, r2=0.138)
    make_cyl(f"{name}_WarnB", (x, y, oz + 1.38), 0.144, 0.12, M_IRON, col, segs=8, r2=0.142)
    # Top steel crossarms + ceramic insulators
    ca, sa = math.cos(yaw), math.sin(yaw)
    for zi, z_arm in enumerate([6.45, 7.05]):
        make_box(f"{name}_Arm_{zi}", (x, y, oz + z_arm), (0.10, 1.35, 0.09), M_IRON, None, col, rot=(0, 0, yaw))
        for dy in (-0.55, -0.22, 0.22, 0.55):
            ix, iy = x - dy * sa, y + dy * ca
            make_cyl(f"{name}_Ins_{zi}_{dy:.2f}", (ix, iy, oz + z_arm + 0.09), 0.042, 0.12, M_WHITE, col, segs=6)
    if has_transformer:
        tx, ty = x + 0.34 * ca, y + 0.34 * sa
        make_cyl(f"{name}_Trans", (tx, ty, oz + 5.65), 0.22, 0.72, M_CONC_P, col, segs=10)
        make_box(f"{name}_TransBrk", (x + 0.17 * ca, y + 0.17 * sa, oz + 5.65), (0.34, 0.14, 0.44), M_IRON, None, col, rot=(0, 0, yaw))


def build_mamachari_bike(name, x, y, oz, yaw, frame_mat, col):
    """Human-scale parked Japanese mamachari city bicycle (instantly kills 'model railway' scale!)."""
    add_ao(f"{name}_AO", x, y, oz, 1.95, 0.75, col)
    ca, sa = math.cos(yaw), math.sin(yaw)
    lean = math.radians(7.0)  # gentle parked kickstand lean

    def pt(lx, ly, lz):
        # Apply gentle lean around ground contact + yaw rotation
        ly_l = ly * math.cos(lean) - lz * math.sin(lean)
        lz_l = ly * math.sin(lean) + lz * math.cos(lean)
        return (x + lx * ca - ly_l * sa, y + lx * sa + ly_l * ca, oz + lz_l)

    wr = 0.32
    # Front & Rear wheels (tires + slim hubs)
    for tag, wx in [("F", 0.54), ("R", -0.54)]:
        wc = pt(wx, 0.0, wr)
        make_cyl(f"{name}_Tire_{tag}", wc, wr, 0.055, M_TIRE, col, segs=14, rot=(math.pi * 0.5 + lean, 0.0, yaw))
        make_cyl(f"{name}_Rim_{tag}",  wc, wr * 0.78, 0.062, M_STONE, col, segs=12, rot=(math.pi * 0.5 + lean, 0.0, yaw))
        make_cyl(f"{name}_Hub_{tag}",  wc, 0.05, 0.08, M_IRON, col, segs=8, rot=(math.pi * 0.5 + lean, 0.0, yaw))
    # Step-through mamachari tubular frame
    p_rear = pt(-0.54, 0.0, wr)
    p_bb   = pt(-0.06, 0.0, 0.28)
    p_seat = pt(-0.22, 0.0, 0.78)
    p_head_b = pt(0.42, 0.0, 0.62)
    p_head_t = pt(0.36, 0.0, 0.96)
    p_front  = pt(0.54, 0.0, wr)
    for seg_i, (a, b, r) in enumerate([
        (p_rear, p_bb, 0.018), (p_rear, p_seat, 0.018), (p_bb, p_seat, 0.022),
        (p_bb, p_head_b, 0.022), (p_head_b, p_head_t, 0.022), (p_front, p_head_b, 0.018),
    ]):
        make_tube_segment(f"{name}_Frm_{seg_i}", a, b, r, frame_mat, col, segs=6)
    # Curved handlebars, leather saddle, front wire shopping basket & rear rack
    make_tube_segment(f"{name}_HBar", pt(0.34, -0.26, 0.98), pt(0.34, 0.26, 0.98), 0.014, M_IRON, col, segs=6)
    make_box(f"{name}_Saddle", pt(-0.24, 0.0, 0.84), (0.24, 0.15, 0.07), M_TIMBER, None, col, rot=(lean, 0.0, yaw))
    make_box(f"{name}_Basket", pt(0.52, 0.0, 0.80), (0.28, 0.34, 0.22), M_IRON, None, col, rot=(lean, 0.0, yaw))
    make_box(f"{name}_Rack",   pt(-0.54, 0.0, 0.68), (0.38, 0.16, 0.04), M_IRON, None, col, rot=(lean, 0.0, yaw))
    make_tube_segment(f"{name}_Kick", pt(-0.50, 0.02, 0.26), pt(-0.52, -0.18, 0.0), 0.012, M_IRON, col, segs=5)


def build_convex_mirror(name, x, y, oz, yaw, col):
    """Classic Japanese corner convex traffic mirror (kabu mira) w/ orange hood."""
    add_ao(f"{name}_AO", x, y, oz, 0.55, 0.55, col)
    make_cyl(f"{name}_Pole", (x, y, oz + 1.48), 0.042, 2.96, M_YELLOW, col, segs=8)
    make_cyl(f"{name}_Back", (x, y, oz + 2.72), 0.34, 0.07, M_ORANGE, col, segs=14, rot=(math.pi * 0.5, 0.0, yaw))
    make_cyl(f"{name}_Glass", (x - math.sin(yaw) * 0.04, y + math.cos(yaw) * 0.04, oz + 2.72),
             0.30, 0.03, M_MIRROR, col, segs=14, rot=(math.pi * 0.5, 0.0, yaw))


def build_ac_condenser(name, x, y, oz, yaw, col):
    """Japanese outdoor AC condenser unit (shitsugaiki) tucked beside alley walls."""
    add_ao(f"{name}_AO", x, y, oz, 0.96, 0.56, col)
    ca, sa = math.cos(yaw), math.sin(yaw)
    make_box(f"{name}_Body", (x, y, oz + 0.34), (0.78, 0.32, 0.56), M_AC_BODY, None, col, rot=(0, 0, yaw))
    # Dark circular fan grille on front face (-Y local)
    fx, fy = x - 0.14 * ca + 0.165 * sa, y - 0.14 * sa - 0.165 * ca
    make_cyl(f"{name}_Fan", (fx, fy, oz + 0.34), 0.20, 0.03, M_IRON, col, segs=12, rot=(math.pi * 0.5, 0.0, yaw))
    # Rubber base blocks + vertical insulated refrigerant pipe
    for dx in (-0.28, 0.28):
        make_box(f"{name}_Foot_{dx:.2f}", (x + dx * ca, y + dx * sa, oz + 0.035), (0.09, 0.34, 0.07), M_STONE_D, None, col, rot=(0, 0, yaw))
    px, py = x + 0.42 * ca, y + 0.42 * sa
    make_cyl(f"{name}_Pipe", (px, py, oz + 1.25), 0.035, 2.20, M_WHITE, col, segs=6)


def build_cafe_aframe(name, x, y, oz, yaw, col):
    """Wooden sidewalk A-frame chalkboard menu sign outside Kissa Cafe."""
    add_ao(f"{name}_AO", x, y, oz, 0.72, 0.65, col)
    ca, sa = math.cos(yaw), math.sin(yaw)
    for side, sgn in [("F", -1.0), ("B", 1.0)]:
        tilt = sgn * math.radians(14)
        bx, by = x - sgn * 0.12 * sa, y + sgn * 0.12 * ca
        make_box(f"{name}_Frm_{side}", (bx, by, oz + 0.46), (0.54, 0.04, 0.92), M_TIMBER, None, col, rot=(tilt, 0.0, yaw))
        cx, cy = x - sgn * 0.14 * sa, y + sgn * 0.14 * ca
        make_box(f"{name}_Brd_{side}", (cx, cy, oz + 0.50), (0.44, 0.02, 0.68), M_CHALK, None, col, rot=(tilt, 0.0, yaw))


def build_lantern_lamp(name, x, y, oz, col):
    add_ao(f"{name}_AO", x, y, oz, 1.10, 1.10, col)
    make_box(f"{name}_Base", (x, y, oz + 0.14), (0.54, 0.54, 0.28), M_STONE_D, None, col)
    make_cyl(f"{name}_Post", (x, y, oz + 1.85), 0.10, 3.25, M_STONE, col, segs=8, r2=0.075)
    make_box(f"{name}_Cross", (x, y, oz + 3.18), (0.98, 0.13, 0.11), M_STONE_D, None, col)
    make_hip_roof(f"{name}_Cap", (x, y, oz + 3.40), 0.68, 0.68, 0.16, 0.16, 0.32, M_STONE_D, (0, 0, 1, 1), col)
    make_cyl(f"{name}_Fin", (x, y, oz + 3.80), 0.08, 0.16, M_STONE_D, col, segs=8, r2=0.02)
    for dx in (-0.36, 0.36):
        make_cyl(f"{name}_Globe_{dx:.2f}", (x + dx, y, oz + 2.94), 0.17, 0.32, M_LANTERN, col, segs=8)
        make_cyl(f"{name}_GCap_{dx:.2f}",  (x + dx, y, oz + 3.13), 0.19, 0.06, M_STONE_D, col, segs=8)


def build_traffic_signal(name, x, y, oz, arm_dir_x, rot_z, col):
    """Authentic Japanese horizontal overhead traffic signal pole (supports straight & curved curbs)."""
    add_ao(f"{name}_AO", x, y, oz, 0.9, 0.9, col)
    make_cyl(f"{name}_Pole", (x, y, oz + 2.75), 0.11, 5.50, M_STONE, col, segs=8, r2=0.09)
    # Local frame rotated by rot_z so curved-avenue signals overhang cleanly over the lanes!
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    def lpt(lx, ly, lz):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, oz + lz)

    # Overhead horizontal arm extending over the avenue
    arm_ly = -1.45 if abs(rot_z) > 0.05 and abs(rot_z - math.pi) > 0.05 else 0.0
    arm_lx = 0.0 if arm_ly != 0.0 else arm_dir_x * 1.45
    if arm_ly != 0.0:
        make_cyl(f"{name}_Arm", lpt(0.0, -1.45, 4.85), 0.06, 2.90, M_STONE, col, segs=8, rot=(math.pi * 0.5, 0.0, rot_z))
        make_box(f"{name}_Box", lpt(0.0, -2.25, 4.85), (0.30, 1.18, 0.42), M_STONE_D, None, col, rot=(0, 0, rot_z))
        for idx, (dy_l, mat_l) in enumerate([(-0.34, M_SIG_GRN), (0.0, M_SIG_OFF), (0.34, M_SIG_OFF)]):
            make_cyl(f"{name}_Lens_{idx}", lpt(-0.16, -2.25 + dy_l, 4.85),
                     0.11, 0.06, mat_l, col, segs=8, rot=(0.0, math.pi * 0.5, rot_z))
    else:
        make_cyl(f"{name}_Arm", (x + arm_lx, y, oz + 4.85), 0.06, 2.90, M_STONE, col, segs=8, rot=(0, math.pi * 0.5, 0))
        hx = x + arm_dir_x * 2.25
        make_box(f"{name}_Box", (hx, y, oz + 4.85), (1.18, 0.30, 0.42), M_STONE_D, None, col, rot=(0, 0, rot_z))
        for idx, (dx, mat_l) in enumerate([(-0.34, M_SIG_GRN), (0.0, M_SIG_OFF), (0.34, M_SIG_OFF)]):
            make_cyl(f"{name}_Lens_{idx}", (hx + dx, y - 0.15 * (1 if rot_z == 0 else -1), oz + 4.85),
                     0.11, 0.06, mat_l, col, segs=8, rot=(math.pi * 0.5, 0, 0))
    # Pedestrian signal box lower on pole
    make_box(f"{name}_PedBox", lpt(0.0, -0.20, 2.85), (0.28, 0.22, 0.52), M_STONE_D, None, col, rot=(0, 0, rot_z))
    make_box(f"{name}_PedRed", lpt(0.0, -0.32, 2.98), (0.16, 0.03, 0.16), M_SIG_RED, None, col, rot=(0, 0, rot_z))
    make_box(f"{name}_PedGrn", lpt(0.0, -0.32, 2.74), (0.16, 0.03, 0.16), M_SIG_GRN, None, col, rot=(0, 0, rot_z))


# ---------------------------------------------------------------------------
# 3. MAIN AVENUE, INTERSECTION, CROSSWALKS, SIDEWALKS & BACKDROP
# ---------------------------------------------------------------------------

def build_roads_and_sidewalks():
    c = col_road
    sz = 0.18

    # Main East-West Avenue (Y = -3.6..+3.6, width 7.2m, X = -30..+30)
    # Cross-street intersection sits at X = -18.0..-12.0
    # Crosswalks at X = -10.3 (width 3.4m) and X = +12.7 (width 3.4m)
    ave_segs = [
        (-28.0, 4.04), (-24.0, 4.04), (-20.0, 4.04),
        (-6.2,  4.84), (-1.4,  4.84), (3.4,   4.84), (8.2, 4.84),
        (16.8,  4.84), (21.6,  4.84), (26.4,  4.84),
    ]
    for i, (rx, rw) in enumerate(ave_segs):
        make_quad(f"Ave_Road_{i}", (rx, 0.0, 0.0), (rw, 7.24), M_ARCH, UV_ASPHALT, c, rot_uv=True)

    # Intersection asphalt square at X = -15.0 (6.0m x 7.2m)
    make_quad("Ave_Intersection", (-15.0, 0.0, 0.002), (6.08, 7.28), M_ARCH, UV_INTERSECT, c)
    # Cross-street branching North (Y = +3.6..+18.0) and South (Y = -16.0..-3.6)
    make_quad("Cross_North_CW", (-15.0, 5.2, 0.004), (6.04, 3.24), M_ARCH, UV_CROSSWALK, c, rot_uv=True)
    for i, cy in enumerate([8.8, 12.8, 16.8]):
        make_quad(f"Cross_North_{i}", (-15.0, cy, 0.0), (6.04, 4.04), M_ARCH, UV_ASPHALT, c, rot_uv=False)
    make_quad("Cross_South_CW", (-15.0, -5.2, 0.004), (6.04, 3.24), M_ARCH, UV_CROSSWALK, c, rot_uv=True)
    for i, cy in enumerate([-8.8, -12.8]):
        make_quad(f"Cross_South_{i}", (-15.0, cy, 0.0), (6.04, 4.04), M_ARCH, UV_ASPHALT, c, rot_uv=False)

    # Main Avenue Zebra Crosswalks (West & East)
    make_quad("Ave_Crosswalk_W", (-10.3, 0.0, 0.005), (3.44, 7.24), M_ARCH, UV_CROSSWALK, c, rot_uv=False)
    make_quad("Ave_Crosswalk_E", ( 12.7, 0.0, 0.005), (3.44, 7.24), M_ARCH, UV_CROSSWALK, c, rot_uv=False)

    # Tactile yellow Japanese braille strips at every crosswalk curb!
    for tx, ty, sx, sy in [
        (-10.3,  3.95, 3.2, 0.36), (-10.3, -3.95, 3.2, 0.36),
        ( 12.7,  3.95, 3.2, 0.36), ( 12.7, -3.95, 3.2, 0.36),
        (-11.65, 5.2,  0.36, 3.0), (-18.35, 5.2,  0.36, 3.0),
    ]:
        make_quad(f"Tactile_{tx:.1f}_{ty:.1f}", (tx, ty, sz + 0.008), (sx, sy), M_YELLOW, None, c)

    # Raised Stone Sidewalk Tiles (3.0m grid cleanly skipping the cross-street at X = -18..-12!)
    def pave_rect(prefix, x_start, x_end, y_start, y_end, mat=M_ARCH, uv=UV_SIDEWALK):
        nx = max(1, int(round((x_end - x_start) / 3.0)))
        ny = max(1, int(round((y_end - y_start) / 3.0)))
        dx = (x_end - x_start) / nx
        dy = (y_end - y_start) / ny
        for ix in range(nx):
            for iy in range(ny):
                cx = x_start + (ix + 0.5) * dx
                cy = y_start + (iy + 0.5) * dy
                make_quad(f"{prefix}_{ix}_{iy}", (cx, cy, sz), (dx + 0.02, dy + 0.02), mat, uv, c)
        # Solid stone slab under-fill so curb edges are crisp
        make_box(f"{prefix}_Base", ((x_start + x_end) * 0.5, (y_start + y_end) * 0.5, sz * 0.48),
                 (x_end - x_start, y_end - y_start, sz * 0.96), M_STONE, None, c)

    # North Sidewalks (West of intersection & Main East Commercial Block)
    pave_rect("SW_NW", -30.0, -18.0,  3.6, 17.4)
    pave_rect("SW_NE", -12.0,  29.0,  3.6, 17.4)
    # South Sidewalks (West Kiosk, Central Promenade + Pocket Park, East Annex)
    pave_rect("SW_SW", -30.0, -18.0, -15.0, -3.6)
    pave_rect("SW_SE", -12.0,  29.0, -15.0, -3.6)

    # Warm Cobblestone Overlay for Central Fountain Plaza (X = -8.5..+9.5, Y = -13.6..-5.2)
    for ix in range(6):
        for iy in range(3):
            px = -7.0 + ix * 3.0
            py = -12.2 + iy * 2.8
            make_quad(f"PlazaCobble_{ix}_{iy}", (px, py, sz + 0.005), (3.02, 2.82), M_SHOP, UV_COBBLE, c)

    # North Backdrop Stone Retaining Wall + Lush Hedge Row + Framing Background Trees
    for prefix, x0, x1 in [("WallNW", -29.5, -18.2), ("WallNE", -11.8, 28.5)]:
        make_box(f"{prefix}_Body", ((x0 + x1) * 0.5, 16.0, sz + 0.72), (x1 - x0, 0.46, 1.44), M_STONE, None, c)
        make_box(f"{prefix}_Cap",  ((x0 + x1) * 0.5, 16.0, sz + 1.48), (x1 - x0 + 0.16, 0.58, 0.14), M_STONE_D, None, c)
        hx = x0 + 1.0
        idx = 0
        while hx <= x1 - 0.5:
            make_foliage_puff(f"{prefix}_Hedge_{idx}", (hx, 16.8, sz + 1.68), (1.35, 1.0, 1.10), M_LEAF_SHADE, UV_FOLIAGE, c, subdiv=1)
            hx += 2.2
            idx += 1

    # Distant background Japanese trees lining the far North & South edges (zero empty void!)
    for idx, (tx, ty, sc) in enumerate([
        (-28.0, 15.2, 1.35), (-19.2, 15.0, 1.25), (-11.2, 15.2, 1.30),
        (-2.2,  15.6, 1.38), (6.5,   15.5, 1.32), (15.2,  15.4, 1.35), (26.8, 14.2, 1.42),
        (-27.8, -13.5, 1.25), (-10.8, -13.4, 1.18), (11.2, -13.4, 1.20), (25.8, -13.2, 1.30),
    ]):
        build_tree(f"BgTree_{idx}", tx, ty, sz, c, scale=sc)


# ---------------------------------------------------------------------------
# 4. FIVE DISTINCT NORTH-SIDE JAPANESE BUILDINGS (HERO MAIN AVENUE ROW)
# ---------------------------------------------------------------------------

def build_konbini(cx=-23.4, cy=9.6):
    """Building 1 (NW Corner): Japanese Neighborhood Konbini / Corner Mart."""
    c = col_north
    oz = 0.18
    w, d, h = 8.4, 6.2, 3.35
    add_ao("Konbini_AO", cx, cy - 0.1, oz, w + 1.4, d + 1.4, c)
    make_box("Konbini_Plinth", (cx, cy, oz + 0.10), (w + 0.24, d + 0.24, 0.20), M_STONE_D, None, c)
    make_box("Konbini_Body",   (cx, cy, oz + 0.20 + h * 0.5), (w, d, h), M_ARCH, UV_MINTWALL, c)
    # Iconic illuminated Japanese Konbini storefront facing the avenue (-Y) & side street (+X)
    make_box("Konbini_Front",  (cx, cy - d * 0.5 - 0.05, oz + 0.20 + 1.42), (w - 0.6, 0.14, 2.75), M_SHOP_EM, UV_KONBINI, c)
    make_box("Konbini_Side",   (cx + w * 0.5 + 0.05, cy - 0.2, oz + 0.20 + 1.42), (0.14, d - 1.2, 2.65), M_SHOP_EM, UV_KONBINI, c)
    # Overhanging flat Japanese mart canopy + parapet trim
    make_box("Konbini_Canopy", (cx + 0.2, cy - d * 0.5 - 0.55, oz + 0.20 + h - 0.18), (w + 0.8, 1.25, 0.28), M_WHITE, None, c)
    make_box("Konbini_Parapet",(cx, cy, oz + 0.20 + h + 0.34), (w + 0.36, d + 0.36, 0.68), M_STONE, None, c)
    make_box("Konbini_Roof",   (cx, cy, oz + 0.20 + h + 0.66), (w - 0.2, d - 0.2, 0.12), M_STONE_D, None, c)
    # Rooftop AC boxes
    make_box("Konbini_AC1", (cx - 1.8, cy + 0.8, oz + 0.20 + h + 1.02), (1.2, 0.85, 0.72), M_STONE, None, c)
    make_box("Konbini_AC2", (cx + 1.2, cy + 1.0, oz + 0.20 + h + 0.98), (1.0, 0.75, 0.64), M_STONE, None, c)
    # Side cobalt awning + vending machine outside
    make_sloped_eave("Konbini_SideAwn", (cx + w * 0.5 + 0.52, cy - 0.2, oz + 2.55), 4.6, 1.05, 0.36, 0.0, M_SHOP, UV_AWN_BLUE, c, rot_z=math.pi * 0.5)


def build_machiya(cx=-6.8, cy=9.6):
    """Building 2: Traditional Malie-City Japanese Machiya Boutique."""
    c = col_north
    oz = 0.18
    w1, d1, h1 = 7.4, 5.3, 2.78
    add_ao("Machiya_AO", cx, cy - 0.15, oz, 8.8, 6.8, c)
    make_box("Mach_Plinth", (cx, cy, oz + 0.14), (w1 + 0.2, d1 + 0.2, 0.28), M_STONE_D, None, c)
    make_box("Mach_Deck",   (cx, cy - d1 * 0.5 - 0.36, oz + 0.10), (5.2, 0.72, 0.20), M_SHOP, UV_CEDAR, c)
    make_box("Mach_1F",     (cx, cy, oz + 0.28 + h1 * 0.5), (w1, d1, h1), M_ARCH, UV_MALIE, c)
    for px in (-w1 * 0.5, -1.25, 1.25, w1 * 0.5):
        make_box(f"Mach_PilF_{px:.1f}", (cx + px, cy - d1 * 0.5 - 0.06, oz + 0.28 + h1 * 0.5), (0.32, 0.30, h1 + 0.08), M_SHOP, UV_CEDAR, c)
    make_box("Mach_Lintel", (cx, cy - d1 * 0.5 - 0.08, oz + 0.28 + h1 - 0.08), (w1 + 0.40, 0.32, 0.26), M_SHOP, UV_CEDAR, c)
    make_box("Mach_Door",   (cx, cy - d1 * 0.5 - 0.04, oz + 0.28 + 1.12), (1.92, 0.14, 2.18), M_ARCH_W, UV_MDOOR, c)
    make_box("Mach_ShojiF", (cx + 2.42, cy - d1 * 0.5 - 0.05, oz + 0.28 + 1.32), (1.88, 0.16, 1.78), M_ARCH_W, UV_SHOJI, c)
    make_box("Mach_ShojiS", (cx - w1 * 0.5 - 0.05, cy - 0.3, oz + 0.28 + 1.36), (0.14, 1.85, 1.50), M_ARCH_W, UV_SHOJI, c)
    make_box("Mach_NorenP", (cx - 2.38, cy - d1 * 0.5 - 0.32, oz + 0.28 + 2.22), (1.92, 0.10, 0.10), M_TIMBER, None, c)
    make_box("Mach_NorenC", (cx - 2.38, cy - d1 * 0.5 - 0.34, oz + 0.28 + 1.24), (1.74, 0.06, 1.88), M_SHOP, UV_NOREN_B, c, rot=(0.06, 0, 0))
    ez = oz + 0.28 + h1
    make_sloped_eave("Mach_EaveF", (cx, cy - d1 * 0.5 - 0.52, ez), w1 + 1.25, 1.45, 0.52, 0.0, M_ARCH, UV_KAWARA_G, c)
    make_hip_roof("Mach_Hafu", (cx, cy - d1 * 0.5 - 0.54, ez + 0.22), 2.45, 1.25, 0.22, 0.78, 0.68, M_ARCH, UV_KAWARA_G, c)
    make_box("Mach_SignBg", (cx, cy - d1 * 0.5 - 1.26, ez + 0.36), (1.36, 0.14, 1.16), M_TIMBER, None, c)
    make_box("Mach_SignEm", (cx, cy - d1 * 0.5 - 1.34, ez + 0.36), (1.22, 0.06, 1.06), M_SHOP, UV_SIGN_CAFE, c)
    w2, d2, h2 = 6.7, 4.7, 2.25
    z2 = ez + 0.44
    make_box("Mach_2F", (cx, cy + 0.08, z2 + h2 * 0.5), (w2, d2, h2), M_ARCH, UV_MALIE, c)
    for px in (-w2 * 0.5, 0.0, w2 * 0.5):
        make_box(f"Mach_2FPil_{px:.1f}", (cx + px, cy + 0.08 - d2 * 0.5 - 0.04, z2 + h2 * 0.5), (0.26, 0.24, h2), M_SHOP, UV_CEDAR, c)
    for wx in (-1.70, 1.70):
        make_box(f"Mach_2FWin_{wx:.1f}", (cx + wx, cy + 0.08 - d2 * 0.5 - 0.05, z2 + 1.18), (1.68, 0.14, 1.26), M_ARCH_W, UV_JPWIN, c)
        make_box(f"Mach_2FBox_{wx:.1f}", (cx + wx, cy + 0.08 - d2 * 0.5 - 0.24, z2 + 0.48), (1.78, 0.34, 0.28), M_TIMBER, None, c)
        for bx in (-0.50, 0.0, 0.50):
            make_foliage_puff(f"Mach_Flw_{wx:.1f}_{bx:.1f}", (cx + wx + bx, cy + 0.08 - d2 * 0.5 - 0.26, z2 + 0.72), (0.35, 0.25, 0.25), M_SHOP, UV_FLOWERS, c, subdiv=1)
    rz = z2 + h2 - 0.08
    make_hip_roof("Mach_Roof", (cx, cy + 0.08, rz), w2 + 1.45, d2 + 1.45, w2 - 1.75, 0.42, 1.78, M_ARCH, UV_KAWARA_G, c)
    make_box("Mach_Ridge", (cx, cy + 0.08, rz + 1.84), (w2 - 1.55, 0.36, 0.26), M_STONE_D, None, c)
    for ex in (-(w2 - 1.65) * 0.5, (w2 - 1.65) * 0.5):
        make_box(f"Mach_Oni_{ex:.1f}", (cx + ex, cy + 0.08, rz + 1.98), (0.28, 0.42, 0.40), M_STONE_D, None, c)


def build_kissa_cafe(cx=2.0, cy=9.65):
    """Building 3: Urban Japanese Kissa Cafe & Bakery (Marina x Lumiose)."""
    c = col_north
    oz = 0.18
    w1, d1, h1 = 7.8, 5.4, 2.95
    add_ao("Cafe_AO", cx, cy - 0.15, oz, 9.2, 6.8, c)
    make_box("Cafe_Plinth", (cx, cy, oz + 0.12), (w1 + 0.24, d1 + 0.24, 0.24), M_STONE_D, None, c)
    make_box("Cafe_1F",     (cx, cy, oz + 0.24 + h1 * 0.5), (w1, d1, h1), M_ARCH, UV_STUCCO, c)
    for px in (-w1 * 0.5, w1 * 0.5):
        for py in (-d1 * 0.5, d1 * 0.5):
            make_box(f"Cafe_Pil_{px:.1f}_{py:.1f}", (cx + px, cy + py, oz + 0.24 + h1 * 0.5), (0.36, 0.36, h1 + 0.04), M_STONE, None, c)
    make_box("Cafe_Front", (cx - 1.15, cy - d1 * 0.5 - 0.05, oz + 0.24 + 1.24), (3.85, 0.16, 2.42), M_ARCH_W, UV_CAFE, c)
    make_box("Cafe_Shoji", (cx + 2.25, cy - d1 * 0.5 - 0.05, oz + 0.24 + 1.28), (2.15, 0.16, 2.25), M_ARCH_W, UV_SHOJI, c)
    az = oz + 0.24 + h1 - 0.35
    make_sloped_eave("Cafe_AwnL", (cx - 1.15, cy - d1 * 0.5 - 0.62, az), 4.35, 1.32, 0.48, 0.0, M_SHOP, UV_AWN_RED, c)
    make_sloped_eave("Cafe_AwnR", (cx + 2.25, cy - d1 * 0.5 - 0.50, az + 0.05), 2.45, 1.02, 0.38, 0.0, M_SHOP, UV_AWN_RED, c)
    make_box("Cafe_Trough", (cx - 1.15, cy - d1 * 0.5 - 0.25, az + 0.54), (3.80, 0.42, 0.30), M_TIMBER, None, c)
    for ix in (-1.35, -0.68, 0.0, 0.68, 1.35):
        make_foliage_puff(f"Cafe_Ivy_{ix:.1f}", (cx - 1.15 + ix, cy - d1 * 0.5 - 0.34, az + 0.72), (0.42, 0.32, 0.28), M_SHOP, UV_FOLIAGE, c, subdiv=1)
    bx_s = cx - w1 * 0.5 - 0.52
    make_box("Cafe_Brk",  (bx_s + 0.22, cy - d1 * 0.5 + 0.10, az + 0.35), (0.88, 0.08, 0.08), M_IRON, None, c)
    make_box("Cafe_Sign", (bx_s - 0.02, cy - d1 * 0.5 + 0.10, az - 0.10), (0.76, 0.12, 0.76), M_SHOP, UV_SIGN_CAFE, c)
    z2_b = oz + 0.24 + h1
    make_box("Cafe_Corn1", (cx, cy, z2_b + 0.12), (w1 + 0.48, d1 + 0.48, 0.24), M_STONE, None, c)
    h2, z2 = 2.65, z2_b + 0.24
    make_box("Cafe_2F", (cx, cy, z2 + h2 * 0.5), (w1 - 0.10, d1 - 0.10, h2), M_ARCH, UV_STUCCO, c)
    for wx in (-2.30, 0.0, 2.30):
        make_box(f"Cafe_2FW_{wx:.1f}", (cx + wx, cy - d1 * 0.5 + 0.02, z2 + 1.36), (1.50, 0.14, 1.38), M_ARCH_W, UV_JPWIN, c)
        make_box(f"Cafe_2FB_{wx:.1f}", (cx + wx, cy - d1 * 0.5 - 0.16, z2 + 0.62), (1.60, 0.34, 0.26), M_IRON, None, c)
        for bx in (-0.44, 0.0, 0.44):
            make_foliage_puff(f"Cafe_Flw_{wx:.1f}_{bx:.1f}", (cx + wx + bx, cy - d1 * 0.5 - 0.18, z2 + 0.85), (0.31, 0.23, 0.23), M_SHOP, UV_FLOWERS, c, subdiv=1)
    rz = z2 + h2
    make_box("Cafe_Corn2", (cx, cy, rz + 0.10), (w1 + 0.42, d1 + 0.42, 0.22), M_STONE, None, c)
    make_hip_roof("Cafe_Roof", (cx, cy, rz + 0.20), w1 + 0.48, d1 + 0.48, w1 - 1.50, d1 - 1.70, 1.65, M_ARCH, UV_SLATE, c)
    make_box("Cafe_DormB", (cx, cy - d1 * 0.5 + 0.55, rz + 0.92), (1.42, 1.20, 1.05), M_ARCH, UV_STUCCO, c)
    make_box("Cafe_DormW", (cx, cy - d1 * 0.5 - 0.06, rz + 0.92), (0.98, 0.10, 0.78), M_ARCH_W, UV_JPWIN, c)
    make_hip_roof("Cafe_DormR", (cx, cy - d1 * 0.5 + 0.50, rz + 1.42), 1.68, 1.48, 0.22, 1.10, 0.54, M_ARCH, UV_SLATE, c)


def build_ramen_shop(cx=10.2, cy=9.45):
    """Building 4: Sakae Ramen & Sweets (Hau'oli Terracotta Roof x Japanese Shotengai!)."""
    c = col_north
    oz = 0.18
    w1, d1, h1 = 6.8, 5.2, 2.85
    add_ao("Ramen_AO", cx, cy - 0.15, oz, 8.2, 6.6, c)
    make_box("Ramen_Plinth", (cx, cy, oz + 0.12), (w1 + 0.2, d1 + 0.2, 0.24), M_STONE_D, None, c)
    make_box("Ramen_1F",     (cx, cy, oz + 0.24 + h1 * 0.5), (w1, d1, h1), M_ARCH, UV_YAKISUGI, c)
    for px in (-w1 * 0.5, 0.0, w1 * 0.5):
        make_box(f"Ramen_Pil_{px:.1f}", (cx + px, cy - d1 * 0.5 - 0.05, oz + 0.24 + h1 * 0.5), (0.28, 0.26, h1 + 0.04), M_SHOP, UV_CEDAR, c)
    # Center glowing wooden door + warm shoji dining window
    make_box("Ramen_Door",  (cx - 1.55, cy - d1 * 0.5 - 0.04, oz + 0.24 + 1.12), (1.72, 0.14, 2.15), M_ARCH_W, UV_MDOOR, c)
    make_box("Ramen_Shoji", (cx + 1.65, cy - d1 * 0.5 - 0.05, oz + 0.24 + 1.32), (2.25, 0.16, 1.75), M_ARCH_W, UV_SHOJI, c)
    # Iconic crimson Ramen Noren curtain hanging over the doorway!
    make_box("Ramen_NPole", (cx - 1.55, cy - d1 * 0.5 - 0.30, oz + 0.24 + 2.15), (1.95, 0.09, 0.09), M_TIMBER, None, c)
    make_box("Ramen_Noren", (cx - 1.55, cy - d1 * 0.5 - 0.32, oz + 0.24 + 1.55), (1.76, 0.05, 1.12), M_SHOP, UV_NOREN_R, c, rot=(0.05, 0, 0))
    # Glowing Red Paper Chochin Lanterns hanging under the eave!
    ez = oz + 0.24 + h1
    for lx in (-2.75, -0.35, 2.85):
        make_cyl(f"Ramen_Chochin_{lx:.1f}", (cx + lx, cy - d1 * 0.5 - 0.65, ez - 0.32), 0.20, 0.44, M_CHOCHIN, c, segs=10)
        make_cyl(f"Ramen_ChCap_{lx:.1f}",   (cx + lx, cy - d1 * 0.5 - 0.65, ez - 0.08), 0.15, 0.06, M_TIMBER, c, segs=10)
    # Warm Terracotta-Orange Kawara Eave (Hau'oli Image 1 accent!)
    make_sloped_eave("Ramen_Eave", (cx, cy - d1 * 0.5 - 0.52, ez), w1 + 1.15, 1.38, 0.48, 0.0, M_ARCH, UV_KAWARA_T, c)
    # Glowing Ramen Emblem Signboard mounted cleanly above the eave
    make_box("Ramen_SignBg", (cx, cy - d1 * 0.5 - 1.12, ez + 0.42), (1.46, 0.16, 1.24), M_TIMBER, None, c)
    make_box("Ramen_SignEm", (cx, cy - d1 * 0.5 - 1.21, ez + 0.42), (1.32, 0.06, 1.10), M_SHOP_EM, UV_SIGN_RAMEN, c)
    # 2F with traditional Japanese koshi timber lattice & glowing window
    w2, d2, h2 = 6.3, 4.7, 2.15
    z2 = ez + 0.40
    make_box("Ramen_2F",    (cx, cy + 0.06, z2 + h2 * 0.5), (w2, d2, h2), M_ARCH, UV_YAKISUGI, c)
    make_box("Ramen_Koshi", (cx - 1.55, cy + 0.06 - d2 * 0.5 - 0.05, z2 + 1.12), (1.95, 0.12, 1.35), M_SHOP, UV_KOSHI, c)
    make_box("Ramen_2FWin", (cx + 1.55, cy + 0.06 - d2 * 0.5 - 0.05, z2 + 1.12), (1.95, 0.14, 1.28), M_ARCH_W, UV_JPWIN, c)
    # Prominent Terracotta Kawara Main Roof!
    rz = z2 + h2 - 0.06
    make_hip_roof("Ramen_Roof", (cx, cy + 0.06, rz), w2 + 1.40, d2 + 1.35, w2 - 1.60, 0.40, 1.72, M_ARCH, UV_KAWARA_T, c)
    make_box("Ramen_Ridge", (cx, cy + 0.06, rz + 1.78), (w2 - 1.45, 0.34, 0.24), M_TIMBER, None, c)


def build_civic_transit_center(cx=19.8, cy=9.9):
    """Building 5 (East Landmark): Hau'oli Curved Modern Sky-Glass Civic / Transit Center!"""
    c = col_north
    oz = 0.18
    w, d = 9.4, 6.4
    add_ao("Civic_AO", cx, cy - 0.15, oz, w + 1.6, d + 1.6, c)
    # Stepped granite entrance terrace
    make_box("Civic_Terrace", (cx, cy - 0.2, oz + 0.16), (w + 0.9, d + 0.9, 0.32), M_STONE, None, c)
    # 1F Pale Mint Stucco + Wide Modern Glass Entrance + Cobalt Canopy
    h1 = 3.1
    make_box("Civic_1F", (cx, cy, oz + 0.32 + h1 * 0.5), (w, d, h1), M_ARCH, UV_MINTWALL, c)
    make_box("Civic_Glass1F", (cx, cy - d * 0.5 - 0.05, oz + 0.32 + 1.45), (w - 1.4, 0.14, 2.55), M_ARCH_W, UV_MODGLASS, c)
    make_sloped_eave("Civic_Canopy", (cx, cy - d * 0.5 - 0.72, oz + 0.32 + 2.65), 4.4, 1.50, 0.34, 0.0, M_SHOP, UV_AWN_BLUE, c)
    # 2F & 3F Iconic Hau'oli Twin-Rib Curved-Look Modern Glass Facade (Image 1!)
    z2 = oz + 0.32 + h1
    make_box("Civic_Band1", (cx, cy, z2 + 0.14), (w + 0.45, d + 0.45, 0.28), M_WHITE, None, c)
    h2 = 4.2
    make_box("Civic_Upper", (cx, cy, z2 + 0.28 + h2 * 0.5), (w - 0.2, d - 0.2, h2), M_ARCH_W, UV_MODGLASS, c)
    # Sculptural white vertical architectural ribs & curved-top roof arches (Hau'oli Mall vibe!)
    for rx in (-w * 0.48, -0.35, 0.35, w * 0.48):
        make_box(f"Civic_Rib_{rx:.1f}", (cx + rx, cy, z2 + 0.28 + h2 * 0.52), (0.46, d + 0.22, h2 + 0.36), M_WHITE, None, c)
    # Chamfered twin roof crowns
    rz = z2 + 0.28 + h2
    make_hip_roof("Civic_CrownL", (cx - 2.35, cy, rz), 4.4, d + 0.2, 3.8, d - 1.2, 0.95, M_WHITE, (0, 0, 1, 1), c)
    make_hip_roof("Civic_CrownR", (cx + 2.35, cy, rz), 4.4, d + 0.2, 3.8, d - 1.2, 0.95, M_WHITE, (0, 0, 1, 1), c)
    # Center Bus/Civic Clock Emblem Disc mounted on upper fascia
    make_cyl("Civic_EmblemRim", (cx, cy - d * 0.5 - 0.18, rz + 0.15), 0.78, 0.16, M_WHITE, c, segs=16, rot=(math.pi * 0.5, 0, 0))
    make_quad("Civic_Emblem",   (cx, cy - d * 0.5 - 0.28, rz + 0.15), (1.28, 1.28), M_SHOP, UV_SIGN_BUS, c, rot=(math.pi * 0.5, 0, 0))


# ---------------------------------------------------------------------------
# 5. SOUTH PROMENADE: POCKET PARK + FOUNTAIN PLAZA + LOW-PROFILE KIOSKS
# ---------------------------------------------------------------------------

def build_south_park_and_kiosks():
    c = col_south
    oz = 0.18

    # 1. Central Sakae Fountain Plaza (X = +0.5, Y = -9.4)
    fx, fy = 0.5, -9.4
    add_ao("Fountain_AO", fx, fy, oz, 5.4, 5.4, c)
    make_cyl("Fountain_Base",  (fx, fy, oz + 0.24), 2.42, 0.48, M_STONE, c, segs=12)
    make_cyl("Fountain_Rim",   (fx, fy, oz + 0.50), 2.34, 0.14, M_STONE_D, c, segs=12)
    make_cyl("Fountain_Water", (fx, fy, oz + 0.55), 2.02, 0.10, M_WATER, c, segs=12, uv_rect=UV_WATER)
    make_cyl("Fountain_Ped",   (fx, fy, oz + 0.96), 0.52, 0.92, M_STONE, c, segs=10, r2=0.36)
    make_cyl("Fountain_Bowl",  (fx, fy, oz + 1.44), 1.05, 0.26, M_STONE, c, segs=12, r2=1.18)
    make_cyl("Fountain_Water2",(fx, fy, oz + 1.56), 0.94, 0.08, M_WATER, c, segs=12, uv_rect=UV_WATER)
    make_cyl("Fountain_Spout", (fx, fy, oz + 1.98), 0.16, 0.78, M_WATER, c, segs=8, r2=0.28, uv_rect=UV_WATER)

    # Flanking Grass Lawn Planter Beds w/ Flowering Bushes & Hau'oli White Fences
    for side, lx in [("L", -5.8), ("R", 6.8)]:
        add_ao(f"ParkLawn_{side}_AO", lx, -8.8, oz, 5.4, 5.4, c)
        make_box(f"ParkLawn_{side}_Curb",  (lx, -8.8, oz + 0.15), (4.8, 4.6, 0.30), M_STONE, None, c)
        make_box(f"ParkLawn_{side}_Grass", (lx, -8.8, oz + 0.22), (4.4, 4.2, 0.20), M_SHOP, UV_GRASS, c)
        for bx, by in [(-1.3, 1.1), (1.3, 1.1), (-1.2, -1.2), (1.2, -1.2)]:
            make_foliage_puff(f"ParkBush_{side}_{bx:.1f}_{by:.1f}_Lo", (lx + bx, -8.8 + by, oz + 0.52),
                              (0.70, 0.64, 0.38), M_LEAF_SHADE, UV_FLOWERS, c, subdiv=1)
            make_foliage_puff(f"ParkBush_{side}_{bx:.1f}_{by:.1f}_Hi", (lx + bx + 0.08, -8.8 + by - 0.06, oz + 0.72),
                              (0.54, 0.50, 0.34), M_LEAF_SUN, UV_FLOWERS, c, subdiv=1)
        # Park benches facing the central fountain!
        bx_b = lx + (2.75 if side == "L" else -2.75)
        make_box(f"ParkBench_{side}_S", (bx_b, -9.4, oz + 0.44), (0.52, 1.85, 0.10), M_SHOP, UV_CEDAR, c)
        make_box(f"ParkBench_{side}_B", (bx_b + (-0.22 if side == "L" else 0.22), -9.4, oz + 0.76), (0.08, 1.85, 0.36), M_SHOP, UV_CEDAR, c)
        # Low decorative white-and-cedar Hau'oli street fence along avenue curb
        make_box(f"ParkFence_{side}_T", (lx, -4.15, oz + 0.68), (4.6, 0.09, 0.10), M_WHITE, None, c)
        make_box(f"ParkFence_{side}_M", (lx, -4.15, oz + 0.38), (4.6, 0.07, 0.08), M_WHITE, None, c)
        for dx in (-2.2, -0.75, 0.75, 2.2):
            make_box(f"ParkFence_{side}_P_{dx:.1f}", (lx + dx, -4.15, oz + 0.40), (0.11, 0.11, 0.80), M_SHOP, UV_CEDAR, c)

    # 2. West South Corner: Low 1-Story Japanese Flower & Tea Kiosk (faces +Y toward avenue!)
    kx, ky = -23.4, -9.4
    kw, kd, kh = 6.8, 4.8, 2.65
    add_ao("KioskW_AO", kx, ky, oz, kw + 1.2, kd + 1.2, c)
    make_box("KioskW_Body", (kx, ky, oz + kh * 0.5), (kw, kd, kh), M_ARCH, UV_MALIE, c)
    make_box("KioskW_Shop", (kx, ky + kd * 0.5 + 0.05, oz + 1.22), (3.8, 0.14, 2.25), M_ARCH_W, UV_CAFE, c)
    make_sloped_eave("KioskW_Awn", (kx, ky + kd * 0.5 + 0.58, oz + 2.38), 5.6, 1.22, 0.42, 0.0, M_SHOP, UV_AWN_BLUE, c, rot_z=math.pi)
    make_hip_roof("KioskW_Roof", (kx, ky, oz + kh - 0.05), kw + 1.2, kd + 1.2, kw - 1.8, 0.45, 1.45, M_ARCH, UV_KAWARA_G, c)

    # 3. East South Block: Low 1.5-Story Bookshop & Sweets Annex (faces +Y toward avenue!)
    ex, ey = 18.8, -9.6
    ew, ed, eh = 7.6, 5.0, 2.85
    add_ao("KioskE_AO", ex, ey, oz, ew + 1.2, ed + 1.2, c)
    make_box("KioskE_Body", (ex, ey, oz + eh * 0.5), (ew, ed, eh), M_ARCH, UV_STUCCO, c)
    make_box("KioskE_Shop", (ex - 1.0, ey + ed * 0.5 + 0.05, oz + 1.25), (3.6, 0.14, 2.25), M_ARCH_W, UV_CAFE, c)
    make_box("KioskE_Shoj", (ex + 2.1, ey + ed * 0.5 + 0.05, oz + 1.30), (1.9, 0.14, 1.95), M_ARCH_W, UV_SHOJI, c)
    make_sloped_eave("KioskE_Awn", (ex, ey + ed * 0.5 + 0.58, oz + 2.52), 6.6, 1.25, 0.44, 0.0, M_SHOP, UV_AWN_RED, c, rot_z=math.pi)
    make_hip_roof("KioskE_Roof", (ex, ey, oz + eh - 0.05), ew + 1.2, ed + 1.2, ew - 1.8, 0.55, 1.55, M_ARCH, UV_KAWARA_T, c)


# ---------------------------------------------------------------------------
# 6. AVENUE PROPS: 8 LAMPS, 2 TRAFFIC SIGNALS, BUS STOP, VENDING, BISTRO, TREES
# ---------------------------------------------------------------------------

def build_avenue_props():
    c = col_props
    oz = 0.18

    # 8 Japanese Stone Pagoda Dual-Lantern Streetlamps lining BOTH sides of the avenue!
    lamp_coords = [
        (-19.2,  4.15), (-8.6,  4.15), (-2.2,  4.15), (6.4,  4.15), (15.0,  4.15),
        (-19.2, -4.15), (-2.4, -4.15), (9.8,  -4.15), (15.0, -4.15),
    ]
    for i, (lx, ly) in enumerate(lamp_coords):
        build_lantern_lamp(f"AveLamp_{i}", lx, ly, oz, c)

    # 2 Japanese Overhead Traffic Signal Poles at the Cross-Street Intersection (X = -15.0)!
    build_traffic_signal("Signal_NE", -11.45,  4.25, oz, -1.0, 0.0, c)
    build_traffic_signal("Signal_SW", -18.55, -4.25, oz,  1.0, math.pi, c)

    # Nagoya City Bus Stop (市バス 栄) + Waiting Bench right beside the Central Avenue Bus Bay!
    bx, by = -2.85, 4.35
    add_ao("BusStop_AO", bx, by, oz, 0.85, 0.85, c)
    make_cyl("BusStop_Base", (bx, by, oz + 0.12), 0.24, 0.24, M_STONE_D, c, segs=10)
    make_cyl("BusStop_Pole", (bx, by, oz + 1.18), 0.045, 2.15, M_IRON, c, segs=8)
    make_cyl("BusStop_Disc", (bx, by, oz + 2.18), 0.36, 0.08, M_WHITE, c, segs=14, rot=(math.pi * 0.5, 0, 0))
    make_quad("BusStop_F", (bx, by - 0.05, oz + 2.18), (0.64, 0.64), M_SHOP, UV_SIGN_BUS, c, rot=(math.pi * 0.5, 0, 0))
    make_quad("BusStop_B", (bx, by + 0.05, oz + 2.18), (0.64, 0.64), M_SHOP, UV_SIGN_BUS, c, rot=(math.pi * 0.5, 0, math.pi))

    # Cedar Waiting Bench at Bus Stop
    make_box("StopBench_S", (-4.35, 5.15, oz + 0.44), (1.80, 0.54, 0.10), M_SHOP, UV_CEDAR, c)
    make_box("StopBench_B", (-4.35, 5.38, oz + 0.78), (1.80, 0.08, 0.36), M_SHOP, UV_CEDAR, c)
    for lx in (-5.05, -3.65):
        make_box(f"StopBench_L_{lx:.1f}", (lx, 5.15, oz + 0.22), (0.12, 0.48, 0.44), M_IRON, None, c)
    add_ao("StopBench_AO", -4.35, 5.15, oz, 2.1, 0.85, c)

    # 2 Illuminated Japanese Vending Machines (one by Machiya/Cafe alley, one by Konbini!)
    for idx, (vx, vy) in enumerate([(-2.35, 7.35), (-27.8, 6.95)]):
        add_ao(f"Vend_{idx}_AO", vx, vy, oz, 1.5, 1.2, c)
        make_box(f"Vend_{idx}_Body",  (vx, vy, oz + 0.94), (1.16, 0.78, 1.88), M_WHITE, None, c)
        make_box(f"Vend_{idx}_Front", (vx, vy - 0.40, oz + 0.94), (1.12, 0.04, 1.82), M_SHOP_EM, UV_VENDING, c)

    # Classic Red Japanese Postbox (〒) near the West Crosswalk!
    px, py = -10.85, 5.35
    add_ao("Postbox_AO", px, py, oz, 0.95, 0.95, c)
    make_cyl("Postbox_Leg",  (px, py, oz + 0.34), 0.11, 0.68, M_STONE_D, c, segs=8)
    make_box("Postbox_Head", (px, py, oz + 1.02), (0.50, 0.46, 0.74), M_REDPOST, None, c)
    make_box("Postbox_Cap",  (px, py, oz + 1.42), (0.56, 0.52, 0.10), M_REDPOST, None, c)
    make_box("Postbox_Slot", (px, py - 0.24, oz + 1.18), (0.32, 0.04, 0.08), M_IRON, None, c)

    # 2 Outdoor Cafe Bistro Tables & Chairs in front of Kissa Cafe!
    for idx, (tx, ty) in enumerate([(4.75, 5.45), (1.25, 5.45)]):
        add_ao(f"Bistro_{idx}_AO", tx, ty, oz, 1.8, 1.5, c)
        make_cyl(f"Bistro_{idx}_Top",  (tx, ty, oz + 0.76), 0.52, 0.08, M_SHOP, c, segs=10, uv_rect=UV_CEDAR)
        make_cyl(f"Bistro_{idx}_Leg",  (tx, ty, oz + 0.38), 0.06, 0.72, M_TIMBER, c, segs=8)
        make_cyl(f"Bistro_{idx}_Base", (tx, ty, oz + 0.05), 0.32, 0.08, M_TIMBER, c, segs=8)
        for ci, (cx_c, cy_c, rz) in enumerate([(tx - 0.72, ty, 0.2), (tx + 0.72, ty, -2.9)]):
            make_box(f"BChair_{idx}_{ci}_S", (cx_c, cy_c, oz + 0.44), (0.42, 0.42, 0.07), M_TIMBER, None, c, rot=(0, 0, rz))
            make_box(f"BChair_{idx}_{ci}_B", (cx_c - 0.17 * math.cos(rz), cy_c - 0.17 * math.sin(rz), oz + 0.74),
                     (0.07, 0.40, 0.54), M_TIMBER, None, c, rot=(0, 0, rz))

    # Corner Street Trees & Potted Shrubs along the Avenue
    for idx, (tx, ty, sc) in enumerate([(-11.0, 8.8, 0.96), (14.4, 8.6, 1.02), (25.6, 7.2, 1.05)]):
        make_box(f"TreeCurb_{idx}", (tx, ty, oz + 0.14), (2.2, 2.2, 0.28), M_STONE, None, c)
        make_box(f"TreeGrass_{idx}", (tx, ty, oz + 0.20), (1.9, 1.9, 0.18), M_SHOP, UV_GRASS, c)
        build_tree(f"AveTree_{idx}", tx, ty, oz + 0.26, c, scale=sc)

    for idx, (sx, sy) in enumerate([(-9.9, 6.4), (-3.8, 6.4), (6.4, 6.4), (13.6, 6.4), (15.4, 6.4)]):
        make_cyl(f"Pot_{idx}", (sx, sy, oz + 0.24), 0.26, 0.46, M_TIMBER, c, segs=8, r2=0.32)
        make_foliage_puff(f"PotBush_{idx}_Lo", (sx, sy, oz + 0.60), (0.38, 0.36, 0.28), M_LEAF_SHADE, UV_FOLIAGE, c, subdiv=1)
        make_foliage_puff(f"PotBush_{idx}_Hi", (sx + 0.04, sy - 0.03, oz + 0.78), (0.30, 0.28, 0.24), M_LEAF_SUN, UV_FOLIAGE, c, subdiv=1)

    # --- WORLD-CRAFT UPGRADE (Nagoya Serious PSX/3DS Scale, Depth & Lived-in Routine) ---
    # 1. Grounded contact shadow AO pads under the 3 PSX/3DS NPCs at the Bus Stop!
    for n_tag, nx, ny in [("Adult", -5.65, 4.55), ("Woman", -4.65, 4.35), ("Driver", -3.55, 4.35)]:
        add_ao(f"NPC_GroundAO_{n_tag}", nx, ny, oz, 0.78, 0.78, c)

    # 2. Yellow Japanese tactile paving blocks (tenji) along Bus Stop boarding edge
    make_box("Tenji_BusStop", (-4.35, 3.88, oz + 0.008), (3.40, 0.32, 0.016), M_YELLOW, None, c)

    # 3. Evidence of an interrupted local routine on the bus stop bench:
    #    a neatly folded navy umbrella + kraft-paper bakery parcel resting on the cedar seat!
    make_tube_segment("Bench_UmbrellaBody", (-3.92, 5.06, oz + 0.51), (-3.50, 5.20, oz + 0.51), 0.024, M_UMBRELLA, c, segs=8)
    make_tube_segment("Bench_UmbrellaTip",  (-3.50, 5.20, oz + 0.51), (-3.42, 5.23, oz + 0.51), 0.008, M_IRON, c, segs=6)
    make_tube_segment("Bench_UmbrellaHdl",  (-3.92, 5.06, oz + 0.51), (-4.02, 5.03, oz + 0.51), 0.014, M_TIMBER, c, segs=6)
    make_box("Bench_Parcel",      (-4.92, 5.14, oz + 0.58), (0.28, 0.22, 0.16), M_PARCEL, None, c, rot=(0, 0, 0.14))
    make_box("Bench_ParcelTwine", (-4.92, 5.14, oz + 0.58), (0.29, 0.03, 0.17), M_WHITE, None, c, rot=(0, 0, 0.14))

    # 4. 2 Parked Japanese Mamachari Bicycles (real human-scale anchors along the sidewalk!)
    build_mamachari_bike("Bike_Machiya", -8.05, 5.65, oz, math.radians(-12), M_BIKE_A, c)
    build_mamachari_bike("Bike_Kissa",    7.55, 5.55, oz, math.radians(164), M_BIKE_B, c)

    # 5. Wooden Cafe A-Frame Chalkboard Menu Sign outside Kissa Cafe
    build_cafe_aframe("Cafe_MenuBoard", 2.95, 5.10, oz, math.radians(-18), c)

    # 6. Japanese Outdoor AC Condenser Units (shitsugaiki) tucked into narrow shop alleys
    build_ac_condenser("AC_MachiyaAlley", -1.45, 6.85, oz, 0.0, c)
    build_ac_condenser("AC_RamenAlley",   13.30, 6.85, oz, 0.0, c)

    # 7. Corner Convex Traffic Mirror (kabu mira) at the West Intersection
    build_convex_mirror("TrafficMirror_W", -11.05, 4.48, oz, math.radians(-38), c)

    # 8. Metal Gutter Drain Grates (mizo) spaced along the North curb edge
    for gi, gx in enumerate([-7.6, -1.2, 5.6, 17.8]):
        make_box(f"DrainGrate_{gi}", (gx, 3.60, 0.010), (0.92, 0.30, 0.020), M_IRON, None, c)

    # 9. Japanese Concrete Utility Poles (denchu) + High Overhead Catenary Cables (Z = 6.4..7.1m!)
    poles_n = [(-10.5, 4.02, True), (-0.2, 4.02, False), (11.8, 4.02, True), (23.5, 4.02, False)]
    for pi, (px_p, py_p, has_tr) in enumerate(poles_n):
        build_utility_pole(f"Denchu_N_{pi}", px_p, py_p, oz, c, has_transformer=has_tr, yaw=0.0)
    # Place South utility pole West of the intersection so 3/4 Overworld view stays 100% unobstructed!
    build_utility_pole("Denchu_S_0", -19.6, -4.02, oz, c, has_transformer=False, yaw=math.pi)

    # Longitudinal overhead power cables along the North sidewalk (high above all character faces!)
    for pi in range(len(poles_n) - 1):
        x0, y0, _ = poles_n[pi]
        x1, y1, _ = poles_n[pi + 1]
        for wi, (dy, z_h, sag) in enumerate([(-0.52, 7.18, 0.34), (0.0, 7.18, 0.30), (0.52, 7.18, 0.36), (-0.36, 6.58, 0.28)]):
            build_catenary_wire(f"Wire_N_{pi}_{wi}", (x0, y0 + dy, oz + z_h), (x1, y1 + dy, oz + z_h), sag, M_WIRE, c)
    # 2 Diagonal cross-intersection cables spanning high in the sky gap!
    for wi, (dx, z_h, sag) in enumerate([(-0.18, 7.10, 0.30), (0.18, 6.55, 0.26)]):
        build_catenary_wire(f"Wire_Cross_{wi}", (-10.5 + dx, 4.02, oz + z_h), (-19.6 + dx, -4.02, oz + z_h), sag, M_WIRE, c)


def build_distant_city_horizon():
    """Distant Japanese town skyline + stylized Nagoya/Sakae Tower spire at the East end
    of the boulevard (nodding directly to Lumiose Image 4 + Nagoya's Hisaya Odori Tower!)
    plus soft treeline backdrop on the West end so the avenue never ends in empty void."""
    c = col_road
    oz = 0.0
    # East boulevard continuation + distant roundabout plaza (X = +28..+44)
    for i, rx in enumerate([31.2, 36.0, 40.8]):
        make_quad(f"EastExt_Road_{i}", (rx, 0.0, 0.0), (4.84, 7.24), M_ARCH, UV_ASPHALT, c, rot_uv=True)
    # Distant park treeline & low town buildings closing the East horizon cleanly
    for idx, (tx, ty, sc) in enumerate([
        (32.5, 6.2, 1.35), (36.8, 6.6, 1.45), (41.2, 5.8, 1.50),
        (32.5, -6.2, 1.35), (36.8, -6.6, 1.40), (41.2, -5.8, 1.45),
        (45.5, -3.5, 1.40), (45.5, 3.5, 1.40),
    ]):
        build_tree(f"EastBgTree_{idx}", tx, ty, oz, c, scale=sc)

    # Low distant Japanese town buildings flanking the East plaza
    make_box("DistBldg_EN", (36.5, 11.2, 3.2), (9.5, 5.5, 6.4), M_ARCH, UV_STUCCO, c)
    make_hip_roof("DistRoof_EN", (36.5, 11.2, 6.4), 10.2, 6.0, 8.2, 1.2, 1.8, M_ARCH, UV_SLATE, c)
    make_box("DistBldg_ES", (36.5, -11.2, 2.8), (9.5, 5.5, 5.6), M_ARCH, UV_MALIE, c)
    make_hip_roof("DistRoof_ES", (36.5, -11.2, 5.6), 10.2, 6.0, 8.2, 1.2, 1.8, M_ARCH, UV_KAWARA_G, c)

    # Stylized Sakae / Nagoya TV Tower Landmark right down the East vanishing point! (X = 48.0, Y = 0.0)
    tx, ty = 48.0, 0.0
    make_cyl("Tower_Plaza", (tx, ty, 0.35), 4.8, 0.70, M_STONE, c, segs=12)
    # 4 tapered steel legs meeting at the observation deck
    for lx, ly in [(-2.2, -2.2), (2.2, -2.2), (2.2, 2.2), (-2.2, 2.2)]:
        make_box(f"Tower_Leg_{lx}_{ly}", (tx + lx * 0.55, ty + ly * 0.55, 5.2), (0.65, 0.65, 10.4),
                 M_WHITE, None, c, rot=(ly * 0.08, -lx * 0.08, 0.0))
    # Lower & Upper Observation Decks (classic Nagoya TV Tower silhouette!)
    make_box("Tower_Deck1", (tx, ty, 10.6), (4.4, 4.4, 1.6), M_WHITE, None, c)
    make_box("Tower_Deck1_G", (tx, ty, 10.6), (4.5, 4.5, 0.85), M_ARCH_W, UV_MODGLASS, c)
    make_cyl("Tower_Shaft", (tx, ty, 14.5), 1.35, 6.6, M_WHITE, c, segs=8, r2=0.85)
    make_box("Tower_Deck2", (tx, ty, 17.8), (3.1, 3.1, 1.3), M_WHITE, None, c)
    make_box("Tower_Deck2_G", (tx, ty, 17.8), (3.2, 3.2, 0.65), M_ARCH_W, UV_MODGLASS, c)
    make_cyl("Tower_Spire", (tx, ty, 22.0), 0.42, 7.2, M_WHITE, c, segs=8, r2=0.06)
    make_cyl("Tower_Beacon", (tx, ty, 25.8), 0.28, 0.40, M_LANTERN, c, segs=8)

    # West end treeline continuation so 360 orbit feels enclosed too
    for idx, (wx, wy, sc) in enumerate([(-34.0, 6.2, 1.4), (-34.0, -6.2, 1.4), (-38.0, 0.0, 1.5)]):
        build_tree(f"WestBgTree_{idx}", wx, wy, oz, c, scale=sc)


# ---------------------------------------------------------------------------
# 7. ASSEMBLE + INTEGRATE NAGOYA CITY BUS + EXPORT GLB & BLEND
# ---------------------------------------------------------------------------

build_roads_and_sidewalks()
build_konbini()
build_machiya()
build_kissa_cafe()
build_ramen_shop()
build_civic_transit_center()
build_south_park_and_kiosks()
build_avenue_props()

# 3x Avenue Expansion: West District (Fumikiri + Coin Laundry + Ikkodate + Koban + Inari Shrine)
# + Smooth Curved East District (Mansion + Tea/Book Shop + Clinic + Canal Promenade + Keitora + Sakae Tower!)
import types as _types
_ctx = _types.SimpleNamespace(**globals())
exp3x.build_west_district(_ctx)
exp3x.build_east_curved_district(_ctx)

# Import adapted 3DS Nagoya City Bus (NS-355, 1,142 tris, 1 draw call!)
# Keep its transform clean at location (1.2, 1.65, 0.0) & parent its contact AO to it
# so Godot can drive the bus smoothly down the avenue with key [B]!
bpy.ops.import_scene.gltf(filepath=BUS_GLB)
bus_main = None
for o in list(scene.objects):
    if o.type == "MESH" and o.name.startswith("NagoyaBus"):
        link_c(o, col_bus)
        o.location = (1.2, 1.65, 0.0)
        bus_main = o

if bus_main is not None:
    bus_ao = add_ao("NagoyaBus_AO", 0.0, 0.0, 0.0, 10.6, 3.2, col_bus)
    bus_ao.parent = bus_main

# Export clean hardware-ready GLB
bpy.ops.object.select_all(action="SELECT")
glb_out = os.path.join(OUT_DIR, "scene_pokemon_main_street.glb")
bpy.ops.export_scene.gltf(filepath=glb_out, export_format="GLB", export_apply=True)

total_tris = sum(
    sum(max(1, len(p.vertices) - 2) for p in o.data.polygons)
    for o in scene.objects if o.type == "MESH"
)
print(f"Exported {glb_out} ({os.path.getsize(glb_out)/1024:.1f} KB, {total_tris} tris total)")


# ---------------------------------------------------------------------------
# 8. CYCLES LIGHTING & 3 SHOWCASE RENDERS (DAY OVERWORLD + SUNSET BOULEVARD + PLAZA)
# ---------------------------------------------------------------------------

world = bpy.data.worlds.new("MainStreet_Sky")
scene.world = world
world.use_nodes = True
wt = world.node_tree
bg = wt.nodes.get("Background")
tc = wt.nodes.new("ShaderNodeTexCoord")
sep = wt.nodes.new("ShaderNodeSeparateXYZ")
sky_ramp = wt.nodes.new("ShaderNodeValToRGB")
wt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
wt.links.new(sep.outputs["Z"], sky_ramp.inputs["Fac"])
wt.links.new(sky_ramp.outputs["Color"], bg.inputs["Color"])


def set_sky_day():
    el = sky_ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.56, 0.80, 0.96, 1.0)
    el[1].position, el[1].color = 0.45, (0.16, 0.46, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 0.88


def set_sky_sunset():
    el = sky_ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.98, 0.48, 0.32, 1.0)
    el[1].position, el[1].color = 0.52, (0.30, 0.22, 0.44, 1.0)
    bg.inputs["Strength"].default_value = 0.68


sun_d = bpy.data.lights.new("Sun_Town", type="SUN")
sun_o = bpy.data.objects.new("Sun_Town", sun_d)
link_c(sun_o, col_lights)
sun_d.angle = math.radians(2.8)

lamp_pts = []
for i, (lx, ly) in enumerate([(-8.6, 4.15), (-2.2, 4.15), (6.4, 4.15), (15.0, 4.15), (-2.4, -4.15), (9.8, -4.15)]):
    ld = bpy.data.lights.new(f"AveLampL_{i}", type="POINT")
    ld.color = (1.0, 0.80, 0.44)
    ld.shadow_soft_size = 0.4
    lo = bpy.data.objects.new(f"AveLampL_{i}", ld)
    lo.location = (lx, ly, 3.15)
    link_c(lo, col_lights)
    lamp_pts.append(ld)


def aim_cam(cam_o, pos, target):
    cam_o.location = Vector(pos)
    cam_o.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


# Camera 1: Iconic Sun & Moon Main Avenue 3/4 Elevated Overworld Shot!
c1_d = bpy.data.cameras.new("Cam_Avenue_Overworld")
c1_d.lens = 30.0
c1_o = bpy.data.objects.new("Cam_Avenue_Overworld", c1_d)
link_c(c1_o, col_lights)
aim_cam(c1_o, (-18.5, -18.5, 13.8), (4.5, 5.2, 2.2))

# Camera 2: Iconic Lumiose Street-Level Boulevard Sunset Shot (looking right down the main avenue!)
c2_d = bpy.data.cameras.new("Cam_Boulevard_Sunset")
c2_d.lens = 32.0
c2_o = bpy.data.objects.new("Cam_Boulevard_Sunset", c2_d)
link_c(c2_o, col_lights)
aim_cam(c2_o, (-14.8, -1.8, 2.55), (8.5, 5.4, 2.85))

# Camera 3: Fountain Plaza & Bus Stop Angle (shows both sides of the avenue!)
c3_d = bpy.data.cameras.new("Cam_Plaza_View")
c3_d.lens = 28.0
c3_o = bpy.data.objects.new("Cam_Plaza_View", c3_d)
link_c(c3_o, col_lights)
aim_cam(c3_o, (11.5, -15.8, 7.6), (-2.2, 3.4, 2.2))

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 40
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 720  # Clean 16:9 HD showcase!
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass


def set_emissions(win_e, shop_e, lamp_e):
    M_ARCH_W.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = win_e
    M_SHOP_EM.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = shop_e
    M_LANTERN.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = lamp_e


# Render 1: Daylight 3/4 Main Avenue Overworld
set_sky_day()
sun_d.energy = 3.2
sun_d.color = (1.0, 0.95, 0.86)
sun_o.rotation_euler = (math.radians(48), math.radians(14), math.radians(-36))
set_emissions(0.18, 0.25, 0.20)
for ld in lamp_pts:
    ld.energy = 0.0

scene.camera = c1_o
scene.render.filepath = os.path.join(RENDER_DIR, "render_main_street_overworld_day.png")
bpy.ops.render.render(write_still=True)

# Render 2: Daylight Fountain Plaza & Opposite Perspective
scene.camera = c3_o
scene.render.filepath = os.path.join(RENDER_DIR, "render_main_street_plaza_day.png")
bpy.ops.render.render(write_still=True)

# Save .blend in balanced Daylight
blend_out = os.path.join(OUT_DIR, "scene_pokemon_main_street.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)

# Render 3: Lumiose Street-Level Boulevard Sunset!
set_sky_sunset()
sun_d.energy = 1.45
sun_d.color = (1.0, 0.56, 0.30)
sun_o.rotation_euler = (math.radians(74), math.radians(10), math.radians(-48))
set_emissions(1.55, 1.35, 2.20)
for ld in lamp_pts:
    ld.energy = 110.0

scene.camera = c2_o
scene.render.filepath = os.path.join(RENDER_DIR, "render_main_street_boulevard_sunset.png")
bpy.ops.render.render(write_still=True)

print("Done! Main Street .glb, .blend, and all 3 16:9 Cycles renders generated.")
