#!/usr/bin/env python3
"""
Blender 5.3 Headless Builder:
Pokemon 3DS Style (Sun & Moon Malie/Hau'oli + X & Y Lumiose/Marina) Japanese Urban Street
with 2 detailed Japanese buildings, hand-painted 3DS atlas, Japanese street props,
soft ground contact AO, and the adapted Nagoya City Bus (NS-355).

Exports:
  - assets/scene_pokemon_jp_3ds/scene_pokemon_jp_3ds.glb   (clean hardware-ready 3DS/Godot GLB)
  - assets/scene_pokemon_jp_3ds/scene_pokemon_jp_3ds.blend (editable Blender 5.3 scene)
  - renders/render_pokemon_jp_day.png      (Sun & Moon 3/4 Overworld Daylight)
  - renders/render_pokemon_jp_sunset.png   (X & Y Lumiose Street-Level Sunset w/ warm window glow)
  - renders/render_pokemon_jp_3ds_400x240.png (Native 3DS 400x240 upscaled 2x nearest)
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector

REPO_ROOT  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUS_GLB    = os.path.join(REPO_ROOT, "assets", "bus_nagoya_ns355", "nagoya_bus_3ds_512.glb")
OUT_DIR    = os.path.join(REPO_ROOT, "assets", "scene_pokemon_jp_3ds")
RENDER_DIR = os.path.join(REPO_ROOT, "renders")
ATLAS_PATH = os.path.join(OUT_DIR, "atlas_pokemon_jp_3ds_512.png")
EMIS_PATH  = os.path.join(OUT_DIR, "atlas_pokemon_jp_3ds_emissive.png")
PROPS_PATH = os.path.join(OUT_DIR, "props_pokemon_jp_3ds_512.png")
AO_PATH    = os.path.join(OUT_DIR, "contact_ao_128.png")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Collections
col_road    = bpy.data.collections.new("PKM_Road_Sidewalk")
col_machiya = bpy.data.collections.new("PKM_Building_Machiya")
col_cafe    = bpy.data.collections.new("PKM_Building_Cafe")
col_props   = bpy.data.collections.new("PKM_Japanese_Props")
col_bus     = bpy.data.collections.new("Nagoya_Bus_NS355")
col_lights  = bpy.data.collections.new("Lighting_Cameras")
for c in (col_road, col_machiya, col_cafe, col_props, col_bus, col_lights):
    scene.collection.children.link(c)


def link_c(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


# ---------------------------------------------------------------------------
# 1. HAND-PAINTED 3DS MATERIALS (Matte Painterly + Warm Emissive Windows)
# ---------------------------------------------------------------------------

def load_img(path):
    im = bpy.data.images.load(path, check_existing=True)
    im.pack()
    return im


def make_mat(name, img_path=None, emis_path=None, color=None, roughness=0.84,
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
        mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else "OPAQUE"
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
    elif emit_strength > 0.0 and img_path:
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    return mat


M_ATLAS   = make_mat("PKM_Atlas",         img_path=ATLAS_PATH, roughness=0.86)
M_ATLAS_W = make_mat("PKM_Atlas_Windows", img_path=ATLAS_PATH, emis_path=EMIS_PATH, roughness=0.35, emit_strength=0.75)
M_PROPS   = make_mat("PKM_Props_Sheet",   img_path=PROPS_PATH, roughness=0.78)
M_VEND    = make_mat("PKM_Vending_Glow",  img_path=PROPS_PATH, roughness=0.32, emit_strength=0.45)
M_AO      = make_mat("PKM_Contact_AO",    alpha_img=AO_PATH,   roughness=1.0)

M_STONE   = make_mat("PKM_Granite_Trim",  color=(0.64, 0.66, 0.70), roughness=0.88)
M_STONE_D = make_mat("PKM_Slate_Trim",    color=(0.30, 0.34, 0.39), roughness=0.84)
M_TIMBER  = make_mat("PKM_Dark_Timber",   color=(0.24, 0.17, 0.12), roughness=0.84)
M_IRON    = make_mat("PKM_Dark_Iron",     color=(0.15, 0.19, 0.22), roughness=0.48, metallic=0.45)
M_WHITE   = make_mat("PKM_Cream_Fence",   color=(0.86, 0.85, 0.82), roughness=0.82)
M_REDPOST = make_mat("PKM_Postbox_Red",   color=(0.74, 0.16, 0.14), roughness=0.52)
M_LANTERN = make_mat("PKM_Lantern_Glow",  color=(1.00, 0.90, 0.62), roughness=0.25, emit_strength=1.8)
M_BRASS   = make_mat("PKM_Warm_Brass",    color=(0.76, 0.62, 0.28), roughness=0.36, metallic=0.6)
M_TRUNK   = make_mat("PKM_Tree_Bark",     color=(0.30, 0.22, 0.16), roughness=0.92)


# ---------------------------------------------------------------------------
# 2. CLEAN UV-MAPPED LOW-POLY 3DS PRIMITIVES (4x4 Atlas & 2x2 Props)
# ---------------------------------------------------------------------------

def cell_uv(gx, gy, grid=4, pad=0.008):
    """Return (u0, v0, u1, v1) in Blender UV space (v=1 at top) for grid cell (gx, gy)."""
    step = 1.0 / grid
    u0 = gx * step + pad
    u1 = (gx + 1) * step - pad
    v1 = 1.0 - gy * step - pad
    v0 = 1.0 - (gy + 1) * step + pad
    return (u0, v0, u1, v1)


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
                    u = co.y / size[1] + 0.5
                    v = co.z / size[2] + 0.5
                    if n.x < 0:
                        u = 1.0 - u
                elif abs(n.y) > 0.5:
                    u = co.x / size[0] + 0.5
                    v = co.z / size[2] + 0.5
                    if n.y > 0:
                        u = 1.0 - u
                else:
                    if rot_top:
                        u = co.y / size[1] + 0.5
                        v = co.x / size[0] + 0.5
                    else:
                        u = co.x / size[0] + 0.5
                        v = co.y / size[1] + 0.5
                lp[uv_l].uv = (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_quad_plane(name, loc, size_xy, mat, uv_rect=(0, 0, 1, 1), col=col_road, rot=(0, 0, 0), rot_uv=False):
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


def make_cyl(name, loc, radius, depth, mat, col=col_props, segs=10, rot=(0, 0, 0), r2=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=(radius if r2 is None else r2), depth=depth
    )
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_hip_roof(name, loc, w_bot, d_bot, w_top, d_top, height, mat, uv_rect, col):
    """Chunky Japanese hipped/irimoya-style sloped roof (classic Malie City silhouette)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    hw, hd = w_bot * 0.5, d_bot * 0.5
    tw, td = w_top * 0.5, d_top * 0.5
    b0 = bm.verts.new((-hw, -hd, 0.0))
    b1 = bm.verts.new(( hw, -hd, 0.0))
    b2 = bm.verts.new(( hw,  hd, 0.0))
    b3 = bm.verts.new((-hw,  hd, 0.0))
    t0 = bm.verts.new((-tw, -td, height))
    t1 = bm.verts.new(( tw, -td, height))
    t2 = bm.verts.new(( tw,  td, height))
    t3 = bm.verts.new((-tw,  td, height))

    faces = [
        bm.faces.new((b0, b1, t1, t0)),  # front slope
        bm.faces.new((b2, b3, t3, t2)),  # back slope
        bm.faces.new((b1, b2, t2, t1)),  # right slope
        bm.faces.new((b3, b0, t0, t3)),  # left slope
        bm.faces.new((t0, t1, t2, t3)),  # ridge cap top
        bm.faces.new((b3, b2, b1, b0)),  # soffit underside
    ]
    uv_l = bm.loops.layers.uv.new("UVMap")
    u0, v0, u1, v1 = uv_rect
    for idx, f in enumerate(faces):
        # Tiles run cleanly down the roof slope
        pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for lp, uv in zip(f.loops, pts):
            lp[uv_l].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.data.materials.append(mat)
    return obj


def make_sloped_eave(name, loc, width, depth, h_back, h_front, mat, uv_rect, col):
    """Sloped overhanging Japanese eave / hisashi or striped café awning."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    hw, hd = width * 0.5, depth * 0.5
    thick = 0.14
    # Top sloped vertices (front = -Y, back = +Y)
    tf0 = bm.verts.new((-hw, -hd, h_front))
    tf1 = bm.verts.new(( hw, -hd, h_front))
    tb1 = bm.verts.new(( hw,  hd, h_back))
    tb0 = bm.verts.new((-hw,  hd, h_back))
    bf0 = bm.verts.new((-hw, -hd, h_front - thick))
    bf1 = bm.verts.new(( hw, -hd, h_front - thick))
    bb1 = bm.verts.new(( hw,  hd, h_back  - thick))
    bb0 = bm.verts.new((-hw,  hd, h_back  - thick))

    faces = [
        bm.faces.new((tf0, tf1, tb1, tb0)),  # top slope
        bm.faces.new((bf0, bf1, tf1, tf0)),  # front fascia valance
        bm.faces.new((bf1, bb1, tb1, tf1)),  # right
        bm.faces.new((bb0, bf0, tf0, tb0)),  # left
        bm.faces.new((bb0, bb1, bf1, bf0)),  # underside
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


def make_foliage_puff(name, loc, radii, mat, uv_rect, col, subdiv=2):
    """Chunky, smooth hand-painted 3DS Pokemon tree/bush foliage puff."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    # Slight gentle organic bumpiness while staying super clean & low-poly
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
            u = (math.atan2(co.y, co.x) / (2.0 * math.pi) + 0.5)
            v = min(1.0, max(0.0, (co.z / (radii[2] * 2.0) + 0.5)))
            lp[uv_l].uv = (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.location = loc
    obj.data.materials.append(mat)
    return obj


def add_contact_ao(name, x, y, z, sx, sy, col=col_road):
    """Place a grounded soft dark-blue contact shadow quad just above the ground."""
    return make_quad_plane(name, (x, y, z + 0.012), (sx, sy), M_AO, (0, 0, 1, 1), col)


# UV Cell Shorthands (4x4 main atlas)
UV_ASPHALT   = cell_uv(0, 0)
UV_CROSSWALK = cell_uv(1, 0)
UV_SIDEWALK  = cell_uv(2, 0)
UV_GRASS     = cell_uv(3, 0)

UV_KAWARA    = cell_uv(0, 1)
UV_SLATE     = cell_uv(1, 1)
UV_MALIE     = cell_uv(2, 1)
UV_STUCCO    = cell_uv(3, 1)

UV_SHOJI     = cell_uv(0, 2)
UV_JPWIN     = cell_uv(1, 2)
UV_MDOOR     = cell_uv(2, 2)
UV_CAFE      = cell_uv(3, 2)

UV_NOREN     = cell_uv(0, 3)
UV_AWNING    = cell_uv(1, 3)
UV_CEDAR     = cell_uv(2, 3)
UV_FOLIAGE   = cell_uv(3, 3)

# Props sheet (2x2)
UV_SIGN_SHOP = cell_uv(0, 0, grid=2, pad=0.015)
UV_SIGN_BUS  = cell_uv(1, 0, grid=2, pad=0.015)
UV_VENDING   = cell_uv(0, 1, grid=2, pad=0.015)
UV_FLOWERS   = cell_uv(1, 1, grid=2, pad=0.015)


# ---------------------------------------------------------------------------
# 3. ROADWAY, CROSSWALK, STONE SIDEWALK & BACKGROUND WALL (Hau'oli + Malie)
# ---------------------------------------------------------------------------

def build_road_and_sidewalk():
    c = col_road
    # Road spans X = -20..+20, Y = -4.2..+1.8 (width 6.0m), Z = 0.0
    # Tiled cleanly so asphalt & dashed lines stay crisp (no stretching!)
    road_xs = [-17.5, -13.0, -4.0, 0.5, 5.0, 9.5, 14.0, 18.5]
    for idx, rx in enumerate(road_xs):
        make_quad_plane(f"Road_Seg_{idx}", (rx, -1.2, 0.0), (4.52, 6.02),
                        M_ATLAS, UV_ASPHALT, c, rot_uv=True)
    # Crosswalk at X = -8.5 (width 4.5m across the road)
    make_quad_plane("Road_Crosswalk", (-8.5, -1.2, 0.004), (4.52, 6.02),
                    M_ATLAS, UV_CROSSWALK, c, rot_uv=False)

    # Main raised Japanese Stone-Paver Sidewalk (Y = +1.8..+13.8, Z = 0.18)
    # Tiled in 3.0m x 3.0m squares for authentic crisp Marina/Malie paving!
    sz = 0.18
    for ix, px in enumerate(range(-18, 21, 3)):
        for iy, py in enumerate([3.3, 6.3, 9.3, 12.3]):
            make_quad_plane(f"Sidewalk_{ix}_{iy}", (px, py, sz), (3.02, 3.02),
                            M_ATLAS, UV_SIDEWALK, c)
    # Chunky granite curb face along main sidewalk (Y = 1.8)
    make_box("Curb_Main", (0.0, 1.84, sz * 0.5), (40.0, 0.24, sz + 0.02), M_STONE, None, c)
    make_box("Curb_UnderFill", (0.0, 7.8, sz * 0.45), (40.0, 11.8, sz * 0.9), M_STONE_D, None, c)

    # Foreground sidewalk & curb (Y = -7.2..-4.2, Z = 0.18) — frames the road like Hau'oli!
    for ix, px in enumerate(range(-18, 21, 3)):
        make_quad_plane(f"FG_Sidewalk_{ix}", (px, -5.7, sz), (3.02, 3.02),
                        M_ATLAS, UV_SIDEWALK, c)
    make_box("Curb_FG", (0.0, -4.24, sz * 0.5), (40.0, 0.24, sz + 0.02), M_STONE, None, c)
    make_box("Curb_FG_Fill", (0.0, -5.7, sz * 0.45), (40.0, 2.8, sz * 0.9), M_STONE_D, None, c)

    # Background stone retaining wall + trimmed hedge behind the alley & sides
    # Keeps the town slice feeling deep & cozy from every angle!
    make_box("Back_Wall", (0.0, 12.2, sz + 0.68), (44.0, 0.44, 1.36), M_STONE, None, c)
    make_box("Back_Wall_Cap", (0.0, 12.2, sz + 1.40), (44.2, 0.56, 0.14), M_STONE_D, None, c)
    for hx in range(-18, 22, 2):
        make_foliage_puff(f"Back_Hedge_{hx}", (hx, 12.95, sz + 1.55), (1.42, 1.00, 1.05),
                          M_ATLAS, UV_FOLIAGE, c, subdiv=1)
    # Extra street tree on far right edge to frame the avenue
    build_pokemon_tree("Tree_FarRight", 14.5, 9.8, sz, c, scale=1.25)
    build_pokemon_tree("Tree_FarLeft", -14.8, 9.8, sz, c, scale=1.22)


# ---------------------------------------------------------------------------
# 4. BUILDING A (LEFT): TRADITIONAL JAPANESE MACHIYA SHOP (MALIE CITY STYLE!)
# ---------------------------------------------------------------------------

def build_machiya_shop():
    c = col_machiya
    cx, cy = -5.2, 7.55
    oz = 0.18

    # Soft ground contact AO shadow all around building base
    add_contact_ao("Machiya_AO", cx, cy - 0.15, oz, 8.6, 6.8, c)

    # Stone plinth & stepping entry threshold (kutsunugi-ishi, Image 2!)
    make_box("Mach_Plinth", (cx, cy, oz + 0.14), (7.50, 5.50, 0.28), M_STONE_D, None, c)
    make_box("Mach_StepDeck", (cx, cy - 2.98, oz + 0.10), (5.20, 0.72, 0.20), M_ATLAS, UV_CEDAR, c)
    make_box("Mach_StepStoneL", (cx - 1.9, cy - 3.25, oz + 0.08), (1.10, 0.45, 0.16), M_STONE, None, c)
    make_box("Mach_StepStoneR", (cx + 1.9, cy - 3.25, oz + 0.08), (1.10, 0.45, 0.16), M_STONE, None, c)

    # Ground floor body (Malie shikkui plaster + dark namako-kabe brick dado!)
    w1, d1, h1 = 7.30, 5.20, 2.75
    make_box("Mach_1F_Body", (cx, cy, oz + 0.28 + h1 * 0.5), (w1, d1, h1), M_ATLAS, UV_MALIE, c)

    # Chunky warm cedar corner & front pillars (hashira — Image 2!)
    for px in (-w1 * 0.5, -1.25, 1.25, w1 * 0.5):
        make_box(f"Mach_PillarF_{px:.1f}", (cx + px, cy - d1 * 0.5 - 0.06, oz + 0.28 + h1 * 0.5),
                 (0.32, 0.30, h1 + 0.08), M_ATLAS, UV_CEDAR, c)
    for px in (-w1 * 0.5, w1 * 0.5):
        make_box(f"Mach_PillarB_{px:.1f}", (cx + px, cy + d1 * 0.5 + 0.04, oz + 0.28 + h1 * 0.5),
                 (0.32, 0.30, h1 + 0.08), M_ATLAS, UV_CEDAR, c)
    # Top timber lintel beam across front
    make_box("Mach_Lintel", (cx, cy - d1 * 0.5 - 0.08, oz + 0.28 + h1 - 0.08),
             (w1 + 0.40, 0.32, 0.26), M_ATLAS, UV_CEDAR, c)

    # Recessed center sliding indigo wooden door (Image 2!)
    make_box("Mach_Door", (cx, cy - d1 * 0.5 - 0.04, oz + 0.28 + 1.12),
             (1.92, 0.14, 2.18), M_ATLAS_W, UV_MDOOR, c)

    # Right front: warm glowing Shoji lattice window (Image 5 & 6!)
    make_box("Mach_Shoji_F", (cx + 2.42, cy - d1 * 0.5 - 0.05, oz + 0.28 + 1.32),
             (1.88, 0.16, 1.78), M_ATLAS_W, UV_SHOJI, c)
    # Right side glowing window facing the cozy alleyway
    make_box("Mach_Shoji_Side", (cx + w1 * 0.5 + 0.05, cy - 0.3, oz + 0.28 + 1.38),
             (0.14, 1.80, 1.48), M_ATLAS_W, UV_SHOJI, c)

    # Left front: Indigo Noren hanging cloth banner on a cedar crossbar (Image 2!)
    make_box("Mach_Noren_Pole", (cx - 2.38, cy - d1 * 0.5 - 0.32, oz + 0.28 + 2.22),
             (1.92, 0.10, 0.10), M_TIMBER, None, c)
    make_box("Mach_Noren_Cloth", (cx - 2.38, cy - d1 * 0.5 - 0.34, oz + 0.28 + 1.24),
             (1.74, 0.06, 1.88), M_ATLAS, UV_NOREN, c, rot=(0.06, 0.0, 0.0))

    # Deep overhanging glazed forest-green Kawara lower eave (hisashi — Image 2!)
    eave_z = oz + 0.28 + h1
    make_sloped_eave("Mach_Eave_Front", (cx, cy - d1 * 0.5 - 0.52, eave_z),
                     w1 + 1.25, 1.45, 0.52, 0.0, M_ATLAS, UV_KAWARA, c)
    make_sloped_eave("Mach_Eave_Back", (cx, cy + d1 * 0.5 + 0.42, eave_z),
                     w1 + 1.05, 1.10, 0.0, 0.46, M_ATLAS, UV_KAWARA, c)

    # Peaked wooden entry gable hood (hafu) + circular carved wooden shop crest (Image 2!)
    make_hip_roof("Mach_Entry_Gable", (cx, cy - d1 * 0.5 - 0.54, eave_z + 0.22),
                  2.45, 1.25, 0.22, 0.78, 0.68, M_ATLAS, UV_KAWARA, c)
    make_box("Mach_Sign_Backing", (cx, cy - d1 * 0.5 - 1.26, eave_z + 0.36),
             (1.36, 0.14, 1.16), M_TIMBER, None, c)
    make_box("Mach_Sign_Emblem", (cx, cy - d1 * 0.5 - 1.34, eave_z + 0.36),
             (1.22, 0.06, 1.06), M_PROPS, UV_SIGN_SHOP, c)

    # Second floor (slightly inset, crisp traditional Machiya 2F!)
    w2, d2, h2 = 6.70, 4.70, 2.25
    z2 = eave_z + 0.44
    make_box("Mach_2F_Body", (cx, cy + 0.08, z2 + h2 * 0.5), (w2, d2, h2), M_ATLAS, UV_MALIE, c)
    # 2F cedar corner pillars & dark timber top fascia
    for px in (-w2 * 0.5, 0.0, w2 * 0.5):
        make_box(f"Mach_2F_Pillar_{px:.1f}", (cx + px, cy + 0.08 - d2 * 0.5 - 0.04, z2 + h2 * 0.5),
                 (0.26, 0.24, h2), M_ATLAS, UV_CEDAR, c)
    # 2F 6-pane warm Japanese windows + wooden flower boxes (Image 4 & 5!)
    for wx in (-1.70, 1.70):
        make_box(f"Mach_2F_Win_{wx:.1f}", (cx + wx, cy + 0.08 - d2 * 0.5 - 0.05, z2 + 1.18),
                 (1.68, 0.14, 1.26), M_ATLAS_W, UV_JPWIN, c)
        # Wooden planter box below window
        make_box(f"Mach_2F_Box_{wx:.1f}", (cx + wx, cy + 0.08 - d2 * 0.5 - 0.24, z2 + 0.48),
                 (1.78, 0.34, 0.28), M_TIMBER, None, c)
        for bx in (-0.52, 0.0, 0.52):
            make_foliage_puff(f"Mach_2F_Flw_{wx:.1f}_{bx:.1f}",
                              (cx + wx + bx, cy + 0.08 - d2 * 0.5 - 0.26, z2 + 0.72),
                              (0.36, 0.26, 0.26), M_PROPS, UV_FLOWERS, c, subdiv=1)

    # Prominent Malie City Glazed Forest-Green Kawara Main Roof!
    rz = z2 + h2 - 0.08
    make_hip_roof("Mach_Main_Roof", (cx, cy + 0.08, rz),
                  w2 + 1.45, d2 + 1.45, w2 - 1.75, 0.42, 1.78, M_ATLAS, UV_KAWARA, c)
    # Sculpted slate ridge beam (mune) & end ornaments (onigawara)
    make_box("Mach_Ridge", (cx, cy + 0.08, rz + 1.84), (w2 - 1.55, 0.36, 0.26), M_STONE_D, None, c)
    for ex in (-(w2 - 1.65) * 0.5, (w2 - 1.65) * 0.5):
        make_box(f"Mach_Onigawara_{ex:.1f}", (cx + ex, cy + 0.08, rz + 1.98),
                 (0.28, 0.42, 0.40), M_STONE_D, None, c)


# ---------------------------------------------------------------------------
# 5. BUILDING B (RIGHT): JAPANESE URBAN KISSA CAFE & BAKERY (MARINA + LUMIOSE!)
# ---------------------------------------------------------------------------

def build_cafe_building():
    c = col_cafe
    cx, cy = 4.6, 7.65
    oz = 0.18

    # Soft ground contact AO shadow
    add_contact_ao("Cafe_AO", cx, cy - 0.15, oz, 9.2, 6.8, c)

    # Stone foundation plinth
    w1, d1, h1 = 7.90, 5.40, 2.95
    make_box("Cafe_Plinth", (cx, cy, oz + 0.12), (w1 + 0.24, d1 + 0.24, 0.24), M_STONE_D, None, c)

    # Ground floor body (warm sandstone stucco — Image 4 & 5!)
    make_box("Cafe_1F_Body", (cx, cy, oz + 0.24 + h1 * 0.5), (w1, d1, h1), M_ATLAS, UV_STUCCO, c)
    # Chunky stone corner pilasters
    for px in (-w1 * 0.5, w1 * 0.5):
        for py in (-d1 * 0.5, d1 * 0.5):
            make_box(f"Cafe_Pil_{px:.1f}_{py:.1f}", (cx + px, cy + py, oz + 0.24 + h1 * 0.5),
                     (0.36, 0.36, h1 + 0.04), M_STONE, None, c)

    # Main glowing café storefront window & door (left-center, Image 5 & 6!)
    make_box("Cafe_Storefront", (cx - 1.15, cy - d1 * 0.5 - 0.05, oz + 0.24 + 1.24),
             (3.85, 0.16, 2.42), M_ATLAS_W, UV_CAFE, c)
    # Right side glowing Shoji-grid café display pane (Image 5!)
    make_box("Cafe_Shoji_Side", (cx + 2.25, cy - d1 * 0.5 - 0.05, oz + 0.24 + 1.28),
             (2.15, 0.16, 2.25), M_ATLAS_W, UV_SHOJI, c)
    # Alley-facing warm window on left wall
    make_box("Cafe_Alley_Win", (cx - w1 * 0.5 - 0.05, cy - 0.45, oz + 0.24 + 1.48),
             (0.14, 1.75, 1.38), M_ATLAS_W, UV_JPWIN, c)

    # Burgundy & Cream Striped Fabric Awning (Image 5 & 6!)
    awn_z = oz + 0.24 + h1 - 0.35
    make_sloped_eave("Cafe_Awning_Main", (cx - 1.15, cy - d1 * 0.5 - 0.62, awn_z),
                     4.35, 1.32, 0.48, 0.0, M_ATLAS, UV_AWNING, c)
    make_sloped_eave("Cafe_Awning_Right", (cx + 2.25, cy - d1 * 0.5 - 0.50, awn_z + 0.05),
                     2.45, 1.02, 0.38, 0.0, M_ATLAS, UV_AWNING, c)

    # Overhanging wooden ivy/flower trough right on top of the awning (iconic Marina detail, Image 5 & 6!)
    make_box("Cafe_Awning_Trough", (cx - 1.15, cy - d1 * 0.5 - 0.25, awn_z + 0.54),
             (3.80, 0.42, 0.30), M_TIMBER, None, c)
    for ix in (-1.35, -0.68, 0.0, 0.68, 1.35):
        make_foliage_puff(f"Cafe_Ivy_{ix:.1f}", (cx - 1.15 + ix, cy - d1 * 0.5 - 0.34, awn_z + 0.72),
                          (0.42, 0.32, 0.28), M_ATLAS, UV_FOLIAGE, c, subdiv=1)

    # Hanging circular café emblem sign on iron bracket (Image 6!)
    bx_s = cx - w1 * 0.5 - 0.55
    make_box("Cafe_Bracket_H", (bx_s + 0.22, cy - d1 * 0.5 + 0.10, awn_z + 0.35), (0.90, 0.08, 0.08), M_IRON, None, c)
    make_box("Cafe_Hang_Sign", (bx_s - 0.02, cy - d1 * 0.5 + 0.10, awn_z - 0.10), (0.76, 0.12, 0.76), M_PROPS, UV_SIGN_SHOP, c)

    # Chunky horizontal cream cornice stringcourse between 1F & 2F
    z2_base = oz + 0.24 + h1
    make_box("Cafe_Cornice_1F", (cx, cy, z2_base + 0.12), (w1 + 0.48, d1 + 0.48, 0.24), M_STONE, None, c)

    # Second floor body
    h2 = 2.65
    z2 = z2_base + 0.24
    make_box("Cafe_2F_Body", (cx, cy, z2 + h2 * 0.5), (w1 - 0.10, d1 - 0.10, h2), M_ATLAS, UV_STUCCO, c)

    # 3 crisp framed 2F windows + crimson Lumiose flower boxes (Image 4!)
    for wx in (-2.35, 0.0, 2.35):
        make_box(f"Cafe_2F_Win_{wx:.1f}", (cx + wx, cy - d1 * 0.5 + 0.02, z2 + 1.36),
                 (1.52, 0.14, 1.38), M_ATLAS_W, UV_JPWIN, c)
        # Window flower box
        make_box(f"Cafe_2F_FBox_{wx:.1f}", (cx + wx, cy - d1 * 0.5 - 0.16, z2 + 0.62),
                 (1.62, 0.34, 0.26), M_IRON, None, c)
        for bx in (-0.45, 0.0, 0.45):
            make_foliage_puff(f"Cafe_2F_Flw_{wx:.1f}_{bx:.1f}",
                              (cx + wx + bx, cy - d1 * 0.5 - 0.18, z2 + 0.85),
                              (0.32, 0.24, 0.24), M_PROPS, UV_FLOWERS, c, subdiv=1)

    # Top cornice under mansard roof
    rz = z2 + h2
    make_box("Cafe_Cornice_Top", (cx, cy, rz + 0.10), (w1 + 0.42, d1 + 0.42, 0.22), M_STONE, None, c)

    # Dark Blue-Slate Mansard/Hipped Urban Roof + Charming Dormer Window (Lumiose Image 4!)
    make_hip_roof("Cafe_Mansard_Roof", (cx, cy, rz + 0.20),
                  w1 + 0.48, d1 + 0.48, w1 - 1.50, d1 - 1.70, 1.65, M_ATLAS, UV_SLATE, c)
    make_box("Cafe_Roof_Ridge", (cx, cy, rz + 1.88), (w1 - 1.40, d1 - 1.60, 0.16), M_STONE_D, None, c)

    # Centered dormer window on roof slope
    make_box("Cafe_Dormer_Body", (cx, cy - d1 * 0.5 + 0.55, rz + 0.92), (1.42, 1.20, 1.05), M_ATLAS, UV_STUCCO, c)
    make_box("Cafe_Dormer_Win",  (cx, cy - d1 * 0.5 - 0.06, rz + 0.92), (0.98, 0.10, 0.78), M_ATLAS_W, UV_JPWIN, c)
    make_hip_roof("Cafe_Dormer_Cap", (cx, cy - d1 * 0.5 + 0.50, rz + 1.42),
                  1.68, 1.48, 0.22, 1.10, 0.54, M_ATLAS, UV_SLATE, c)

    # Small rooftop AC unit tucked on right back corner
    make_box("Cafe_Roof_AC", (cx + 2.3, cy + 0.4, rz + 2.22), (0.95, 0.62, 0.62), M_STONE, None, c)


# ---------------------------------------------------------------------------
# 6. JAPANESE POKEMON 3DS DECORATIVE PROPS (Lamps, Planters, Trees, Bistro, Bus Stop)
# ---------------------------------------------------------------------------

def build_lantern_lamp(name, x, y, oz, col):
    """Malie City / Marina Japanese stone-gray dual-lantern streetlamp (Image 2 & 5!)."""
    add_contact_ao(f"{name}_AO", x, y, oz, 1.15, 1.15, col)
    make_box(f"{name}_Base", (x, y, oz + 0.14), (0.58, 0.58, 0.28), M_STONE_D, None, col)
    make_cyl(f"{name}_Post", (x, y, oz + 1.85), 0.11, 3.25, M_STONE, col, segs=8, r2=0.08)
    # Crossbar & pagoda cap
    make_box(f"{name}_Cross", (x, y, oz + 3.18), (1.02, 0.14, 0.12), M_STONE_D, None, col)
    make_hip_roof(f"{name}_PagodaCap", (x, y, oz + 3.42), 0.72, 0.72, 0.16, 0.16, 0.34, M_STONE_D, (0, 0, 1, 1), col)
    make_cyl(f"{name}_Finial", (x, y, oz + 3.84), 0.09, 0.18, M_STONE_D, col, segs=8, r2=0.02)
    # Dual warm glowing Japanese lantern globes!
    for dx in (-0.38, 0.38):
        make_cyl(f"{name}_Globe_{dx:.2f}", (x + dx, y, oz + 2.94), 0.18, 0.34, M_LANTERN, col, segs=10)
        make_cyl(f"{name}_Cap_{dx:.2f}",   (x + dx, y, oz + 3.14), 0.20, 0.07, M_STONE_D, col, segs=10)
        make_cyl(f"{name}_Bot_{dx:.2f}",   (x + dx, y, oz + 2.74), 0.15, 0.06, M_STONE_D, col, segs=10)


def build_pokemon_tree(name, x, y, oz, col, scale=1.0):
    """Chunky hand-painted 3DS Pokemon street tree (Lumiose/Hau'oli silhouette)."""
    add_contact_ao(f"{name}_AO", x, y, oz, 2.8 * scale, 2.8 * scale, col)
    make_cyl(f"{name}_Trunk", (x, y, oz + 1.15 * scale), 0.22 * scale, 2.30 * scale, M_TRUNK, col, segs=8, r2=0.14 * scale)
    # Layered multi-puff lush crown
    puffs = [
        ((0.0,   0.0,  2.85), (1.35, 1.30, 1.15)),
        ((-0.78, -0.35, 2.35), (0.98, 0.92, 0.84)),
        (( 0.78, -0.25, 2.40), (1.02, 0.95, 0.86)),
        (( 0.05,  0.65, 2.48), (0.98, 0.92, 0.84)),
        (( 0.0,   0.0,  3.62), (0.85, 0.82, 0.72)),
    ]
    for idx, (off, rad) in enumerate(puffs):
        make_foliage_puff(
            f"{name}_Leaf_{idx}",
            (x + off[0] * scale, y + off[1] * scale, oz + off[2] * scale),
            (rad[0] * scale, rad[1] * scale, rad[2] * scale),
            M_ATLAS, UV_FOLIAGE, col, subdiv=2
        )


def build_planter_bed(name, x, y, w, d, oz, col, with_tree=True):
    """Hau'oli / Marina raised granite-curb grass planter bed with bushes & flowers."""
    add_contact_ao(f"{name}_AO", x, y, oz, w + 0.6, d + 0.6, col)
    make_box(f"{name}_Curb", (x, y, oz + 0.16), (w, d, 0.32), M_STONE, None, col)
    make_box(f"{name}_Grass", (x, y, oz + 0.24), (w - 0.28, d - 0.28, 0.22), M_ATLAS, UV_GRASS, col)
    if with_tree:
        build_pokemon_tree(f"{name}_Tree", x, y + 0.15, oz + 0.32, col, scale=1.05)
    # Flanking lush flowering bushes
    for bx, by in [(-w * 0.28, -d * 0.25), (w * 0.28, -d * 0.22)]:
        make_foliage_puff(f"{name}_Bush_{bx:.1f}", (x + bx, y + by, oz + 0.68),
                          (0.62, 0.56, 0.48), M_PROPS, UV_FLOWERS, col, subdiv=2)


def build_japanese_props():
    c = col_props
    oz = 0.18

    # 1. Japanese Lantern Streetlamps (3 along main sidewalk + 1 on foreground sidewalk!)
    build_lantern_lamp("Lamp_Left",  -9.7,  2.35, oz, c)
    build_lantern_lamp("Lamp_Mid",   -0.45, 2.35, oz, c)
    build_lantern_lamp("Lamp_Right",  9.8,  2.35, oz, c)
    build_lantern_lamp("Lamp_FG",     5.8, -4.75, oz, c)

    # 2. Corner Stone-Curb Grass Planter Beds w/ Pokemon 3DS Trees & Flowering Bushes!
    build_planter_bed("Planter_Left",  -11.2, 6.2, 3.2, 3.6, oz, c, with_tree=True)
    build_planter_bed("Planter_Right",  10.8, 6.2, 3.2, 3.6, oz, c, with_tree=True)

    # Foreground decorative planter strip + low Hau'oli white/timber street fence (Image 1!)
    for fx in (-12.5, -3.0, 9.5):
        make_box(f"FG_Planter_{fx:.1f}", (fx, -5.85, oz + 0.15), (4.6, 1.65, 0.30), M_STONE, None, c)
        make_box(f"FG_Grass_{fx:.1f}",   (fx, -5.85, oz + 0.22), (4.3, 1.38, 0.20), M_ATLAS, UV_GRASS, c)
        for bx in (-1.3, 0.0, 1.3):
            make_foliage_puff(f"FG_Bush_{fx:.1f}_{bx:.1f}", (fx + bx, -5.85, oz + 0.58),
                              (0.64, 0.52, 0.46), M_ATLAS, UV_FOLIAGE, c, subdiv=1)

    # Low decorative white-and-timber Hau'oli street fence along main sidewalk right & left edges
    for seg_x in (-11.6, 10.6):
        make_box(f"Fence_Top_{seg_x:.1f}", (seg_x, 2.15, oz + 0.68), (3.4, 0.09, 0.11), M_WHITE, None, c)
        make_box(f"Fence_Mid_{seg_x:.1f}", (seg_x, 2.15, oz + 0.38), (3.4, 0.07, 0.08), M_WHITE, None, c)
        for dx in (-1.6, -0.55, 0.55, 1.6):
            make_box(f"Fence_Post_{seg_x:.1f}_{dx:.1f}", (seg_x + dx, 2.15, oz + 0.40),
                     (0.11, 0.11, 0.80), M_ATLAS, UV_CEDAR, c)

    # 3. Nagoya City Bus Stop (市バス 栄) + Wooden Waiting Bench (right beside the bus!)
    bx_stop, by_stop = -1.65, 2.40
    add_contact_ao("BusStop_AO", bx_stop, by_stop, oz, 0.85, 0.85, c)
    make_cyl("BusStop_Base", (bx_stop, by_stop, oz + 0.12), 0.24, 0.24, M_STONE_D, c, segs=10)
    make_cyl("BusStop_Pole", (bx_stop, by_stop, oz + 1.18), 0.045, 2.15, M_IRON, c, segs=8)
    make_cyl("BusStop_SignDisc", (bx_stop, by_stop, oz + 2.18), 0.36, 0.08, M_PROPS, c, segs=16, rot=(math.pi * 0.5, 0, 0))
    # Clean square face quad on both sides of bus sign disc for razor-sharp bus icon UV
    make_quad_plane("BusStop_FaceF", (bx_stop, by_stop - 0.05, oz + 2.18), (0.64, 0.64),
                    M_PROPS, UV_SIGN_BUS, c, rot=(math.pi * 0.5, 0, 0))
    make_quad_plane("BusStop_FaceB", (bx_stop, by_stop + 0.05, oz + 2.18), (0.64, 0.64),
                    M_PROPS, UV_SIGN_BUS, c, rot=(math.pi * 0.5, 0, math.pi))

    # Warm cedar Japanese waiting bench
    make_box("Bench_Seat", (-3.10, 3.15, oz + 0.44), (1.75, 0.54, 0.10), M_ATLAS, UV_CEDAR, c)
    make_box("Bench_Back", (-3.10, 3.38, oz + 0.78), (1.75, 0.08, 0.36), M_ATLAS, UV_CEDAR, c)
    for lx in (-3.80, -2.40):
        make_box(f"Bench_Leg_{lx:.1f}", (lx, 3.15, oz + 0.22), (0.12, 0.48, 0.44), M_IRON, None, c)
    add_contact_ao("Bench_AO", -3.10, 3.15, oz, 2.0, 0.85, c)

    # 4. Japanese Vending Machine tucked cleanly at the cozy alley entrance!
    vx, vy = -0.45, 5.25
    add_contact_ao("Vending_AO", vx, vy, oz, 1.55, 1.25, c)
    make_box("Vending_Body",  (vx, vy, oz + 0.94), (1.16, 0.78, 1.88), M_WHITE, None, c)
    make_box("Vending_Front", (vx, vy - 0.40, oz + 0.94), (1.12, 0.04, 1.82), M_VEND, UV_VENDING, c)

    # 5. Classic Red Japanese Postbox (〒) near the crosswalk!
    px_p, py_p = -9.25, 3.45
    add_contact_ao("Postbox_AO", px_p, py_p, oz, 0.95, 0.95, c)
    make_cyl("Postbox_Leg",  (px_p, py_p, oz + 0.34), 0.11, 0.68, M_STONE_D, c, segs=8)
    make_box("Postbox_Head", (px_p, py_p, oz + 1.02), (0.50, 0.46, 0.74), M_REDPOST, None, c)
    make_box("Postbox_Cap",  (px_p, py_p, oz + 1.42), (0.56, 0.52, 0.10), M_REDPOST, None, c)
    make_box("Postbox_Slot", (px_p, py_p - 0.24, oz + 1.18), (0.32, 0.04, 0.08), M_IRON, None, c)

    # 6. Outdoor Café Bistro Table & 2 Chairs (Marina Image 5!) right in front of the Café!
    tx_b, ty_b = 7.45, 3.65
    add_contact_ao("Bistro_AO", tx_b, ty_b, oz, 2.1, 1.6, c)
    make_cyl("Bistro_TableTop",  (tx_b, ty_b, oz + 0.76), 0.56, 0.08, M_ATLAS, c, segs=12)
    make_cyl("Bistro_TableLeg",  (tx_b, ty_b, oz + 0.38), 0.07, 0.72, M_TIMBER, c, segs=8)
    make_cyl("Bistro_TableBase", (tx_b, ty_b, oz + 0.05), 0.34, 0.08, M_TIMBER, c, segs=10)
    for idx, (cx_c, cy_c, rot_z) in enumerate([(tx_b - 0.78, ty_b - 0.08, 0.35), (tx_b + 0.78, ty_b + 0.10, -2.75)]):
        make_box(f"Chair_Seat_{idx}", (cx_c, cy_c, oz + 0.44), (0.44, 0.44, 0.07), M_TIMBER, None, c, rot=(0, 0, rot_z))
        make_box(f"Chair_Back_{idx}", (cx_c - 0.18 * math.cos(rot_z), cy_c - 0.18 * math.sin(rot_z), oz + 0.76),
                 (0.07, 0.42, 0.58), M_TIMBER, None, c, rot=(0, 0, rot_z))
        for lx in (-0.16, 0.16):
            for ly in (-0.16, 0.16):
                make_cyl(f"Chair_Leg_{idx}_{lx}_{ly}", (cx_c + lx, cy_c + ly, oz + 0.22), 0.03, 0.44, M_TIMBER, c, segs=6)

    # 7. Potted Japanese Shrubs flanking the Machiya & Café doorways
    for idx, (px_s, py_s) in enumerate([(-8.55, 4.45), (-2.15, 4.45), (1.10, 4.45)]):
        make_cyl(f"Pot_{idx}", (px_s, py_s, oz + 0.24), 0.28, 0.48, M_TIMBER, c, segs=8, r2=0.34)
        make_foliage_puff(f"Pot_Bush_{idx}", (px_s, py_s, oz + 0.72), (0.40, 0.40, 0.42),
                          M_ATLAS, UV_FOLIAGE, c, subdiv=1)


# ---------------------------------------------------------------------------
# 7. ASSEMBLE SCENE + INTEGRATE NAGOYA CITY BUS + EXPORT GLB & BLEND
# ---------------------------------------------------------------------------

build_road_and_sidewalk()
build_machiya_shop()
build_cafe_building()
build_japanese_props()

# Import adapted 3DS Nagoya City Bus (NS-355, 1,142 tris, 1 draw call!)
bpy.ops.import_scene.gltf(filepath=BUS_GLB)
bus_objs = []
for o in list(scene.objects):
    if o.type == "MESH" and o.name.startswith("NagoyaBus"):
        link_c(o, col_bus)
        # Position cleanly in the near-curb lane right beside the Nagoya Bus Stop!
        o.location = (2.35, -0.05, 0.0)
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bus_objs.append(o)

# Grounded 3DS contact AO shadow right beneath the bus wheels & chassis!
add_contact_ao("NagoyaBus_AO", 2.35, -0.05, 0.0, 10.6, 3.2, col_bus)

# Export clean hardware-ready GLB (before adding Blender-only lights/cameras)
bpy.ops.object.select_all(action="SELECT")
glb_out = os.path.join(OUT_DIR, "scene_pokemon_jp_3ds.glb")
bpy.ops.export_scene.gltf(filepath=glb_out, export_format="GLB", export_apply=True)

# Count triangles for hardware budget reporting
total_tris = 0
for o in scene.objects:
    if o.type == "MESH":
        total_tris += sum(max(1, len(p.vertices) - 2) for p in o.data.polygons)
print(f"Exported {glb_out} ({os.path.getsize(glb_out)/1024:.1f} KB, {total_tris} tris total)")


# ---------------------------------------------------------------------------
# 8. CYCLES LIGHTING & CAMERAS (DAYLIGHT OVERWORLD + SUNSET STREET + 3DS 400x240)
# ---------------------------------------------------------------------------

world = bpy.data.worlds.new("PKM_3DS_Sky")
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
    """Crisp Sun & Moon Hau'oli bright blue sky with sunlit horizon."""
    elems = sky_ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.58, 0.82, 0.98, 1.0)
    elems[1].position = 0.45
    elems[1].color = (0.16, 0.48, 0.92, 1.0)
    bg.inputs["Strength"].default_value = 0.96


def set_sky_sunset():
    """Warm Lumiose City peach-salmon sunset sky (Image 4!)."""
    elems = sky_ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.98, 0.50, 0.34, 1.0)
    elems[1].position = 0.52
    elems[1].color = (0.34, 0.24, 0.46, 1.0)
    bg.inputs["Strength"].default_value = 0.72


# Sun Light
sun_data = bpy.data.lights.new("Sun_3DS", type="SUN")
sun_obj  = bpy.data.objects.new("Sun_3DS", sun_data)
link_c(sun_obj, col_lights)
sun_data.angle = math.radians(2.8)

# Warm Japanese Lantern Point Lights
lamp_lights = []
for idx, (lx, ly) in enumerate([(-9.7, 2.35), (-0.45, 2.35), (9.8, 2.35), (5.8, -4.75)]):
    ld = bpy.data.lights.new(f"LanternLight_{idx}", type="POINT")
    ld.color = (1.0, 0.82, 0.48)
    ld.shadow_soft_size = 0.35
    lo = bpy.data.objects.new(f"LanternLight_{idx}", ld)
    lo.location = (lx, ly, 3.10)
    link_c(lo, col_lights)
    lamp_lights.append(ld)

# Warm Café & Shoji bounce lights (subtle golden spill on the stone sidewalk at sunset!)
shop_lights = []
for idx, (sx, sy) in enumerate([(-2.8, 4.35), (3.6, 4.35), (6.6, 4.35)]):
    ld = bpy.data.lights.new(f"ShopGlow_{idx}", type="POINT")
    ld.color = (1.0, 0.78, 0.38)
    ld.shadow_soft_size = 0.6
    lo = bpy.data.objects.new(f"ShopGlow_{idx}", ld)
    lo.location = (sx, sy, 1.65)
    link_c(lo, col_lights)
    shop_lights.append(ld)


def aim_camera(cam_obj, pos, target):
    cam_obj.location = Vector(pos)
    direction = Vector(target) - Vector(pos)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


# Camera 1: Sun & Moon Overworld 3/4 Elevated View (Hau'oli / Malie framing!)
c1_d = bpy.data.cameras.new("Cam_Overworld_3DS")
c1_d.lens = 33.0
c1_o = bpy.data.objects.new("Cam_Overworld_3DS", c1_d)
link_c(c1_o, col_lights)
aim_camera(c1_o, (-12.8, -12.6, 10.6), (0.3, 4.9, 2.7))

# Camera 2: X & Y Lumiose Street-Level Dramatic Sunset View!
c2_d = bpy.data.cameras.new("Cam_Street_Sunset")
c2_d.lens = 31.0
c2_o = bpy.data.objects.new("Cam_Street_Sunset", c2_d)
link_c(c2_o, col_lights)
aim_camera(c2_o, (-11.6, -5.2, 2.85), (1.2, 5.4, 2.85))

# Cycles setup (fast, crisp, clean color management)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass


def set_window_emission(val):
    bsdf = M_ATLAS_W.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Emission Strength"].default_value = val


# --- RENDER 1: Daylight Sun & Moon 3/4 Overworld ---
set_sky_day()
sun_data.energy = 3.8
sun_data.color = (1.0, 0.96, 0.88)
sun_obj.rotation_euler = (math.radians(48), math.radians(14), math.radians(-38))
set_window_emission(0.32)
for ld in lamp_lights:
    ld.energy = 15.0
for ld in shop_lights:
    ld.energy = 12.0

scene.camera = c1_o
scene.render.resolution_x = 1000
scene.render.resolution_y = 600  # Exact 5:3 Nintendo 3DS aspect ratio!
scene.render.filepath = os.path.join(RENDER_DIR, "render_pokemon_jp_day.png")
bpy.ops.render.render(write_still=True)

# --- RENDER 2: Native Nintendo 3DS 400x240 Preview (upscaled 2x crisp pixel-nearest) ---
scene.render.resolution_x = 400
scene.render.resolution_y = 240
raw_3ds = os.path.join(RENDER_DIR, "_tmp_3ds_400x240.png")
scene.render.filepath = raw_3ds
bpy.ops.render.render(write_still=True)

# Save .blend with Daylight overworld ready to inspect
blend_out = os.path.join(OUT_DIR, "scene_pokemon_jp_3ds.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)

# --- RENDER 3: Lumiose Street-Level Sunset (Warm Amber Windows + Glowing Lanterns!) ---
set_sky_sunset()
sun_data.energy = 1.55
sun_data.color = (1.0, 0.56, 0.30)
sun_obj.rotation_euler = (math.radians(74), math.radians(10), math.radians(-52))
set_window_emission(1.55)
for ld in lamp_lights:
    ld.energy = 115.0
for ld in shop_lights:
    ld.energy = 85.0

scene.camera = c2_o
scene.render.resolution_x = 1000
scene.render.resolution_y = 600
scene.render.filepath = os.path.join(RENDER_DIR, "render_pokemon_jp_sunset.png")
bpy.ops.render.render(write_still=True)

print("Done! Saved .blend, .glb, and all 3 Cycles renders.")
