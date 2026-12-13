#!/usr/bin/env python3
"""
Blender 5.3 Headless Script:
Serious, Grounded, Real-Hardware Nintendo 3DS Scene (SMT IV / Tetsudou Nippon / A-Train 3D / Shenmue vibe)
  - ZERO cartoon outlines, ZERO candy colors!
  - Weathered 512x512 Japanese urban textures (grime, rain streaks, asphalt aggregate, dark reflective glass)
  - 2 Detailed Nagoya Residential Buildings (2F Ikkodate w/ rain gutters & eaves + 4F Nagoya Mansion w/ deep balconies & ext stairs)
  - Real Cycles Late-Afternoon & Dusk Lighting with real cast shadows + warm streetlamps + bus headlights
  - Exports real-hardware clean .glb (no outline duplicate geometry!) + .blend + 2 Cycles renders
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUS_GLB = os.path.join(REPO_ROOT, "assets", "bus_nagoya_ns355", "nagoya_bus_3ds_512.glb")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "scene_nagoya_street")
RENDER_DIR = os.path.join(REPO_ROOT, "renders")
ATLAS   = os.path.join(OUT_DIR, "atlas_nagoya_serious_512.png")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

col_house   = bpy.data.collections.new("Nagoya_Ikkodate")
col_mansion = bpy.data.collections.new("Nagoya_Mansion_4F")
col_props   = bpy.data.collections.new("Nagoya_Street_Props")
col_base    = bpy.data.collections.new("Nagoya_Road_Base")
col_bus     = bpy.data.collections.new("Nagoya_Bus_NS355")
col_light   = bpy.data.collections.new("Lighting_Cameras")
for c in (col_house, col_mansion, col_props, col_base, col_bus, col_light):
    scene.collection.children.link(c)


def link_c(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


# ---------------------------------------------------------------------------
# 1. REALISTIC LOW-SPEC 3DS MATERIALS (Matte/Satin Weathered — No Toy Gloss!)
# ---------------------------------------------------------------------------

def make_mat(name, img_path=None, color=None, roughness=0.78, metallic=0.04,
             emit_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    if img_path:
        tx = nt.nodes.new("ShaderNodeTexImage")
        im = bpy.data.images.load(img_path, check_existing=True)
        im.pack()
        tx.image = im
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
        if emit_strength > 0:
            nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit_strength
    elif color:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        if emit_strength > 0:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


M_ATLAS   = make_mat("Nagoya_Urban_Atlas",   img_path=ATLAS, roughness=0.82, metallic=0.02)
M_GLASS   = make_mat("Nagoya_Window_Glass",  img_path=ATLAS, roughness=0.18, metallic=0.15)
M_SHOP_EM = make_mat("Nagoya_Shop_Warm",     img_path=ATLAS, roughness=0.22, emit_strength=0.85)
M_VEND_EM = make_mat("Nagoya_Vending_Glow",  img_path=ATLAS, roughness=0.35, emit_strength=0.65)
M_CONC    = make_mat("Nagoya_Concrete",      color=(0.46, 0.47, 0.48), roughness=0.88)
M_METAL   = make_mat("Nagoya_GalvSteel",     color=(0.38, 0.40, 0.43), roughness=0.45, metallic=0.65)
M_DARK    = make_mat("Nagoya_DarkIron",      color=(0.14, 0.15, 0.17), roughness=0.55, metallic=0.40)
M_WOOD    = make_mat("Nagoya_WeatheredWood", color=(0.24, 0.18, 0.14), roughness=0.86)
M_SH_GLS  = make_mat("Nagoya_SmokedGlass",   color=(0.12, 0.16, 0.20), roughness=0.12, metallic=0.10, alpha=0.48)
M_LAMP    = make_mat("Nagoya_StreetLamp",    color=(1.0,  0.88, 0.64), roughness=0.20, emit_strength=6.0)
M_MIRROR  = make_mat("Nagoya_CurveMirror",   color=(0.76, 0.80, 0.84), roughness=0.08, metallic=0.92)
M_ORNG    = make_mat("Nagoya_MirrorHood",    color=(0.72, 0.34, 0.08), roughness=0.52)


# ---------------------------------------------------------------------------
# 2. CLEAN LOW-POLY GEOMETRY HELPERS (Zero Outline Duplicate Geometry!)
# ---------------------------------------------------------------------------

def make_uv_box(name, loc, size, mat, uv_px, col, rot=(0, 0, 0), rot_top=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    uv_l = bm.loops.layers.uv.new("UVMap")
    u0, v1 = uv_px[0]/512.0, 1.0 - uv_px[1]/512.0
    u1, v0 = uv_px[2]/512.0, 1.0 - uv_px[3]/512.0
    for f in bm.faces:
        n = f.normal
        for lp in f.loops:
            co = lp.vert.co
            if abs(n.x) > 0.5:
                u, v = (co.y/size[1]+0.5), (co.z/size[2]+0.5)
                if n.x < 0: u = 1.0 - u
            elif abs(n.y) > 0.5:
                u, v = (co.x/size[0]+0.5), (co.z/size[2]+0.5)
                if n.y > 0: u = 1.0 - u
            else:
                u, v = ((co.y/size[1]+0.5), (co.x/size[0]+0.5)) if rot_top else ((co.x/size[0]+0.5), (co.y/size[1]+0.5))
            lp[uv_l].uv = (u0 + (u1 - u0)*u, v0 + (v1 - v0)*v)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_gable_roof(name, loc, width, depth, height, mat, uv_px, col):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    hw, hd = width * 0.5, depth * 0.5
    v0 = bm.verts.new((-hw, -hd, 0.0))
    v1 = bm.verts.new(( hw, -hd, 0.0))
    v2 = bm.verts.new(( hw,  hd, 0.0))
    v3 = bm.verts.new((-hw,  hd, 0.0))
    v4 = bm.verts.new((-hw,  0.0, height))
    v5 = bm.verts.new(( hw,  0.0, height))
    faces = [
        bm.faces.new((v0, v1, v5, v4)),
        bm.faces.new((v2, v3, v4, v5)),
        bm.faces.new((v0, v4, v3)),
        bm.faces.new((v1, v2, v5)),
        bm.faces.new((v0, v3, v2, v1)),
    ]
    u0, v_t = uv_px[0]/512.0, 1.0 - uv_px[1]/512.0
    u1, v_b = uv_px[2]/512.0, 1.0 - uv_px[3]/512.0
    for f in faces:
        for idx, lp in enumerate(f.loops):
            uvs = [(u0, v_b), (u1, v_b), (u1, v_t), (u0, v_t)]
            lp[uv_l].uv = uvs[idx % len(uvs)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.data.materials.append(mat)
    return obj


def make_cyl(name, loc, r, h, mat, col, segs=10, rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=h)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def make_foliage_cluster(name, loc, scale_xyz, mat, uv_px, col):
    """Natural irregular low-poly foliage clump (NOT a toy pink/green sphere!)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_c(obj, col)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    uv_l = bm.loops.layers.uv.new("UVMap")
    u0, v1 = uv_px[0]/512.0, 1.0 - uv_px[1]/512.0
    u1, v0 = uv_px[2]/512.0, 1.0 - uv_px[3]/512.0
    for v in bm.verts:
        # Subtle organic displacement
        k = 1.0 + 0.16 * math.sin(v.co.x * 4.3 + v.co.y * 3.1) * math.cos(v.co.z * 3.7)
        v.co.x *= scale_xyz[0] * k
        v.co.y *= scale_xyz[1] * k
        v.co.z *= scale_xyz[2] * k
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_l].uv = (u0 + (u1 - u0) * (0.5 + 0.42 * co.x / max(0.1, scale_xyz[0])),
                           v0 + (v1 - v0) * (0.5 + 0.42 * co.z / max(0.1, scale_xyz[2])))
    bm.to_mesh(mesh)
    bm.free()
    obj.location = loc
    obj.data.materials.append(mat)
    return obj


def make_wire_catenary(name, p0, p1, sag, mat, col, segs=8):
    v0, v1 = Vector(p0), Vector(p1)
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        a = v0.lerp(v1, t0) - Vector((0, 0, sag * 4.0 * t0 * (1.0 - t0)))
        b = v0.lerp(v1, t1) - Vector((0, 0, sag * 4.0 * t1 * (1.0 - t1)))
        diff = b - a
        obj = make_cyl(f"{name}_{i}", (a + b) * 0.5, 0.016, diff.length, mat, col, segs=5)
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = diff.normalized().to_track_quat("Z", "Y")


# ---------------------------------------------------------------------------
# 3. BUILDING 1: REALISTIC 2-STORY NAGOYA IKKODATE (一戸建て)
# ---------------------------------------------------------------------------

def build_nagoya_ikkodate(ox=-5.5, oy=5.6, oz=0.22):
    c = col_house
    # Concrete plinth foundation
    make_uv_box("House_Plinth", (ox, oy, oz + 0.18), (5.8, 4.6, 0.36), M_ATLAS, (384, 64, 511, 127), c)
    # 1F Weathered dark cedar siding
    make_uv_box("House_1F", (ox, oy, oz + 1.60), (5.6, 4.4, 2.50), M_ATLAS, (128, 0, 255, 127), c)
    # 2F Weathered warm-grey stucco plaster
    make_uv_box("House_2F", (ox, oy, oz + 4.00), (5.6, 4.4, 2.35), M_ATLAS, (384, 0, 511, 63), c)
    # Floor divider trim ledge (casting crisp horizontal shadow!)
    make_uv_box("House_BeltTrim", (ox, oy, oz + 2.86), (5.76, 4.56, 0.14), M_DARK, (0,0,10,10), c)

    # Charcoal Kawara Gable Roof + Ridge + Rain Gutters + Vertical Downspouts (雨樋)!
    make_gable_roof("House_KawaraRoof", (ox, oy, oz + 5.15), 6.50, 5.40, 1.85, M_ATLAS, (0, 0, 127, 127), c)
    make_uv_box("House_RidgeCap", (ox, oy, oz + 7.02), (6.58, 0.24, 0.22), M_DARK, (0,0,10,10), c)
    # Front eaves rain gutter & vertical downspout pipes on corners!
    make_uv_box("House_Gutter", (ox, oy - 2.68, oz + 5.12), (6.52, 0.12, 0.10), M_DARK, (0,0,10,10), c)
    for gx in (ox - 2.84, ox + 2.84):
        make_cyl(f"House_Downspout_{gx}", (gx, oy - 2.25, oz + 2.60), 0.042, 5.05, M_DARK, c, segs=6)

    # 1F Genkan Entrance Hisashi Roof + Recessed Entrance Door + Warm Porch Lamp
    make_uv_box("House_Hisashi", (ox - 0.90, oy - 2.56, oz + 2.54), (2.55, 0.95, 0.12), M_ATLAS, (0, 0, 127, 127), c, rot=(0.22, 0, 0))
    make_uv_box("House_GenkanFrame", (ox - 0.90, oy - 2.22, oz + 1.24), (1.58, 0.10, 2.12), M_DARK, (0,0,10,10), c)
    make_uv_box("House_GenkanDoor",  (ox - 0.90, oy - 2.25, oz + 1.24), (1.44, 0.06, 2.02), M_GLASS, (0, 128, 127, 255), c)
    make_uv_box("House_PorchLamp",   (ox - 1.88, oy - 2.28, oz + 2.12), (0.16, 0.16, 0.24), M_LAMP, (0,0,10,10), c)
    # 1F Window with aluminum sill & frame
    make_uv_box("House_Win1F_Fr", (ox + 1.38, oy - 2.22, oz + 1.50), (1.88, 0.12, 1.38), M_DARK, (0,0,10,10), c)
    make_uv_box("House_Win1F",    (ox + 1.38, oy - 2.26, oz + 1.50), (1.76, 0.06, 1.28), M_GLASS, (0, 128, 127, 255), c)

    # Real 3D 2F Balcony (slab + solid lower parapet + thin galvanized steel railings + sliding doors!)
    make_uv_box("House_BalcSlab", (ox + 0.55, oy - 2.62, oz + 2.94), (3.55, 0.92, 0.16), M_CONC, (0,0,10,10), c)
    make_uv_box("House_BalcWall", (ox + 0.55, oy - 3.04, oz + 3.42), (3.55, 0.10, 0.84), M_ATLAS, (128, 0, 255, 127), c)
    make_uv_box("House_BalcRail", (ox + 0.55, oy - 3.04, oz + 3.92), (3.58, 0.07, 0.06), M_METAL, (0,0,10,10), c)
    for rx in (-1.65, -0.55, 0.55, 1.65):
        make_uv_box(f"House_BalcPost_{rx}", (ox + 0.55 + rx, oy - 3.04, oz + 3.88), (0.05, 0.05, 0.18), M_METAL, (0,0,10,10), c)
    make_uv_box("House_Win2F_A", (ox + 0.55, oy - 2.23, oz + 3.92), (2.30, 0.08, 1.76), M_GLASS, (0, 128, 127, 255), c)
    make_uv_box("House_Win2F_B", (ox - 1.72, oy - 2.23, oz + 4.02), (1.18, 0.08, 1.24), M_GLASS, (0, 128, 127, 255), c)

    # Weathered Concrete Block Wall (ブロック塀) + AC Outdoor Unit (室外機)
    make_uv_box("House_BlockWall", (ox + 1.55, oy - 3.08, oz + 0.62), (2.75, 0.22, 1.24), M_ATLAS, (384, 64, 511, 127), c)
    make_uv_box("House_AC_Unit",   (ox + 3.06, oy - 1.10, oz + 0.40), (0.46, 0.88, 0.68), M_ATLAS, (256, 384, 351, 447), c)


# ---------------------------------------------------------------------------
# 4. BUILDING 2: REALISTIC 4-STORY NAGOYA MANSION (マンション)
# ---------------------------------------------------------------------------

def build_nagoya_mansion_4f(ox=3.4, oy=5.6, oz=0.22):
    c = col_mansion
    # Main 4-story muted sandstone/grey ceramic-tile residential building (6.8m x 4.8m x 11.0m)
    make_uv_box("Mansion_Main", (ox, oy, oz + 5.50), (6.8, 4.8, 11.0), M_ATLAS, (256, 0, 383, 127), c)
    make_uv_box("Mansion_Parapet", (ox, oy, oz + 11.22), (7.05, 5.05, 0.46), M_CONC, (0,0,10,10), c)

    # 1F Street-Level Kissaten / Bakery (muted navy awning + warm dim lit interior glass!)
    make_uv_box("Mansion_ShopFr",  (ox - 0.85, oy - 2.42, oz + 1.28), (4.35, 0.14, 2.22), M_DARK, (0,0,10,10), c)
    make_uv_box("Mansion_ShopWin", (ox - 0.85, oy - 2.46, oz + 1.28), (4.20, 0.06, 2.08), M_SHOP_EM, (128, 192, 255, 255), c)
    make_uv_box("Mansion_Awning",  (ox - 0.85, oy - 2.92, oz + 2.52), (4.45, 1.10, 0.22), M_ATLAS, (128, 128, 255, 191), c, rot=(0.34, 0, 0))
    # 1F Recessed Entrance Lobby + Stainless Mailboxes
    make_uv_box("Mansion_Lobby",   (ox + 2.35, oy - 2.43, oz + 1.22), (1.35, 0.10, 2.24), M_DARK, (0,0,10,10), c)
    make_uv_box("Mansion_Mailbox", (ox + 1.54, oy - 2.48, oz + 1.32), (0.50, 0.18, 0.66), M_METAL, (0,0,10,10), c)

    # Real 3D Deep Balconies on Floors 2, 3, and 4 (casting crisp real shadows!)
    for fl_i, fz in enumerate([oz + 3.05, oz + 5.70, oz + 8.35]):
        make_uv_box(f"Mansion_Slab_{fl_i}", (ox - 0.30, oy - 2.86, fz), (5.85, 0.98, 0.18), M_CONC, (0,0,10,10), c)
        make_uv_box(f"Mansion_Wall_{fl_i}", (ox - 0.30, oy - 3.30, fz + 0.54), (5.85, 0.12, 0.92), M_ATLAS, (256, 0, 383, 127), c)
        make_uv_box(f"Mansion_Rail_{fl_i}", (ox - 0.30, oy - 3.30, fz + 1.06), (5.88, 0.07, 0.06), M_METAL, (0,0,10,10), c)
        make_uv_box(f"Mansion_Div_{fl_i}",  (ox - 0.30, oy - 2.86, fz + 0.88), (0.08, 0.88, 1.58), M_CONC, (0,0,10,10), c)
        for ux in (ox - 1.85, ox + 1.25):
            make_uv_box(f"Mansion_Win_{fl_i}_{ux}", (ux, oy - 2.43, fz + 1.14), (2.15, 0.08, 1.88), M_GLASS, (0, 128, 127, 255), c)
            make_uv_box(f"Mansion_AC_{fl_i}_{ux}",  (ux + 0.90, oy - 2.82, fz + 0.42), (0.68, 0.36, 0.56), M_ATLAS, (256, 384, 351, 447), c)

    # Real 3D Exterior Open-Air Concrete/Steel Stairwell on Right Side (+X)
    sx = ox + 3.92
    for fl_i, fz in enumerate([oz + 0.10, oz + 2.85, oz + 5.50, oz + 8.15]):
        make_uv_box(f"Stair_Land_{fl_i}", (sx, oy - 1.50, fz), (1.08, 1.40, 0.16), M_CONC, (0,0,10,10), c)
        if fl_i < 3:
            make_uv_box(f"Stair_Flight_{fl_i}", (sx, oy + 0.30, fz + 1.32), (0.96, 3.10, 0.22), M_DARK, (0,0,10,10), c, rot=(0.74, 0, 0))
            make_uv_box(f"Stair_Rail_{fl_i}",   (sx + 0.46, oy + 0.30, fz + 2.02), (0.06, 3.10, 0.06), M_METAL, (0,0,10,10), c, rot=(0.74, 0, 0))

    # Rooftop Mechanical Penthouse + Weathered Grey FRP Elevated Water Tank (高架水槽)
    make_uv_box("Mansion_Penthouse", (ox + 1.8, oy + 0.8, oz + 12.15), (2.2, 2.3, 1.7), M_CONC, (0,0,10,10), c)
    make_uv_box("Mansion_TankLegs",  (ox - 1.6, oy + 0.6, oz + 11.75), (1.45, 1.45, 0.80), M_DARK, (0,0,10,10), c)
    make_uv_box("Mansion_WaterTank", (ox - 1.6, oy + 0.6, oz + 12.85), (1.90, 1.90, 1.45), M_ATLAS, (0, 448, 127, 511), c)


# ---------------------------------------------------------------------------
# 5. REALISTIC NAGOYA STREET BASE & PROPS (Gutters, Storm Drains, Poles, Wires)
# ---------------------------------------------------------------------------

def build_nagoya_street():
    # Weathered asphalt road + worn crosswalk + interlocking grey sidewalk
    for rx in (-6.8, 0.0, 6.8):
        make_uv_box(f"Road_{rx}", (rx, -2.7, -0.25), (7.0, 6.6, 0.50), M_ATLAS, (256, 128, 383, 255), col_base)
    make_uv_box("Crosswalk", (-8.0, -2.7, 0.012), (2.6, 5.8, 0.025), M_ATLAS, (384, 128, 511, 255), col_base)
    # Concrete curb gutter channel & storm drain grates along Y = 0.42
    make_uv_box("Curb_Gutter", (-0.3, 0.42, 0.02), (20.8, 0.38, 0.05), M_CONC, (0,0,10,10), col_base)
    for gx in (-5.0, 1.5, 6.8):
        make_uv_box(f"DrainGrate_{gx}", (gx, 0.42, 0.05), (0.65, 0.28, 0.02), M_DARK, (0,0,10,10), col_base)
    for sx in (-7.0, 0.0, 7.0):
        make_uv_box(f"Sidewalk_{sx}", (sx, 4.4, -0.14), (7.15, 7.6, 0.72), M_ATLAS, (256, 256, 511, 383), col_base)

    oz = 0.22
    c = col_props

    # Nagoya City Bus Stop (市バス 栄) + Smoked-Glass Shelter
    make_uv_box("BusStop_Base", (-2.6, 1.15, oz + 0.12), (0.36, 0.36, 0.24), M_DARK,  (0,0,10,10), c)
    make_cyl("BusStop_Pole",    (-2.6, 1.15, oz + 1.18), 0.042, 2.05, M_METAL, c, segs=8)
    make_uv_box("BusStop_Disc", (-2.6, 1.15, oz + 2.25), (0.52, 0.08, 0.52), M_ATLAS, (128, 256, 255, 383), c)
    make_uv_box("BusStop_Sched",(-2.6, 1.15, oz + 1.28), (0.32, 0.12, 0.52), M_CONC,  (0,0,10,10), c)

    make_uv_box("Shelter_Roof", (0.2, 1.55, oz + 2.46), (3.4, 1.35, 0.12), M_DARK,   (0,0,10,10), c)
    make_uv_box("Shelter_Back", (0.2, 2.15, oz + 1.24), (3.2, 0.05, 2.35), M_SH_GLS, (0,0,10,10), c)
    make_uv_box("Shelter_Map",  (1.85, 1.55, oz + 1.24),(0.18, 1.12, 2.35), M_VEND_EM, (128, 384, 255, 511), c)
    make_uv_box("Shelter_Bench",(0.0, 1.85, oz + 0.46), (2.1, 0.46, 0.09), M_WOOD,   (0,0,10,10), c)

    # Realistic Vending Machines + Muted Red Postbox + Blind-Corner Curve Mirror
    for vx in (-1.9, -0.80):
        make_uv_box(f"Vending_{vx}", (vx, 3.65, oz + 0.96), (0.98, 0.76, 1.90), M_VEND_EM, (0, 256, 127, 447), c)
    make_uv_box("Postbox_Leg",  (-6.2, 1.35, oz + 0.28), (0.20, 0.20, 0.56), M_DARK,  (0,0,10,10), c)
    make_uv_box("Postbox_Body", (-6.2, 1.35, oz + 0.96), (0.48, 0.46, 0.86), M_ATLAS, (352, 384, 415, 447), c)

    make_cyl("Mirror_Pole",  (-8.6, 1.10, oz + 1.45), 0.05, 2.90, M_METAL, c, segs=8)
    make_cyl("Mirror_Hood",  (-8.45, 1.05, oz + 2.75), 0.40, 0.10, M_ORNG, c, segs=14, rot=(math.pi*0.5, 0, -0.55))
    make_cyl("Mirror_Glass", (-8.42, 1.00, oz + 2.75), 0.34, 0.11, M_MIRROR, c, segs=14, rot=(math.pi*0.5, 0, -0.55))

    # Traffic Light
    make_cyl("Signal_Pole",    (-7.4, 1.05, oz + 2.25), 0.10, 4.50, M_METAL, c, segs=10)
    make_uv_box("Signal_Arm",  (-7.4, -0.85, oz + 4.25),(0.13, 3.80, 0.13), M_METAL, (0,0,10,10), c)
    make_uv_box("Signal_Head", (-7.4, -1.85, oz + 4.25),(0.34, 1.18, 0.42), M_VEND_EM, (416, 384, 511, 447), c)

    # Twin Concrete Japanese Utility Poles (電柱) + Transformers + Streetlamps + Sagging Wires
    for px_u in (-9.2, 8.2):
        make_cyl(f"UtilPole_{px_u}",  (px_u, 1.15, oz + 3.45), 0.14, 6.90, M_CONC, c, segs=10)
        make_uv_box(f"UtilCross_{px_u}", (px_u, 1.15, oz + 6.05), (0.14, 1.95, 0.14), M_METAL, (0,0,10,10), c)
        make_cyl(f"UtilTransf_{px_u}",(px_u, 1.55, oz + 5.10), 0.25, 0.78, M_METAL, c, segs=10)
        make_uv_box(f"LampArm_{px_u}",(px_u, 0.25, oz + 4.85), (0.09, 1.85, 0.09), M_METAL, (0,0,10,10), c)
        make_uv_box(f"LampBulb_{px_u}",(px_u, -0.62, oz + 4.78),(0.24, 0.40, 0.08), M_LAMP, (0,0,10,10), c)
    for dy_w, sag in [(-0.75, 0.48), (0.0, 0.58), (0.75, 0.44)]:
        make_wire_catenary(f"PowerLine_{dy_w}", (-9.2, 1.15 + dy_w, oz + 6.12), (8.2, 1.15 + dy_w, oz + 6.12), sag, M_DARK, c)

    # Realistic Dark-Olive Urban Street Trees (organic multi-clump, muted colors!)
    for tx, ty in [(-9.0, 3.6), (8.5, 3.5)]:
        make_uv_box(f"Planter_{tx}", (tx, ty, oz + 0.12), (1.35, 1.35, 0.24), M_CONC, (0,0,10,10), c)
        make_cyl(f"Trunk_{tx}", (tx, ty, oz + 1.35), 0.16, 2.35, M_WOOD, c, segs=8)
        make_foliage_cluster(f"TreeA_{tx}", (tx, ty, oz + 3.25), (1.25, 1.18, 1.10), M_ATLAS, (256, 448, 511, 511), c)
        make_foliage_cluster(f"TreeB_{tx}", (tx - 0.65, ty - 0.35, oz + 2.75), (0.85, 0.80, 0.75), M_ATLAS, (256, 448, 511, 511), c)
        make_foliage_cluster(f"TreeC_{tx}", (tx + 0.55, ty + 0.25, oz + 2.85), (0.88, 0.82, 0.78), M_ATLAS, (256, 448, 511, 511), c)

    # Japanese White/Grey Steel Pedestrian Guardrail
    make_uv_box("Guard_Bar", (5.5, 0.72, oz + 0.72), (4.2, 0.07, 0.12), M_METAL, (0,0,10,10), c)
    for gx in (3.6, 5.5, 7.4):
        make_uv_box(f"Guard_P_{gx}", (gx, 0.72, oz + 0.38), (0.07, 0.07, 0.72), M_METAL, (0,0,10,10), c)


# ---------------------------------------------------------------------------
# 6. ASSEMBLE + IMPORT CLEAN NAGOYA BUS + REAL CYCLES LIGHTING + EXPORT
# ---------------------------------------------------------------------------

build_nagoya_ikkodate()
build_nagoya_mansion_4f()
build_nagoya_street()

# Import clean non-outlined 3DS Nagoya City Bus (1,142 tris, 1 draw call!)
bpy.ops.import_scene.gltf(filepath=BUS_GLB)
for o in list(scene.objects):
    if o.type == "MESH" and o.name.startswith("NagoyaBus"):
        link_c(o, col_bus)
        o.location = (0.4, -1.75, 0.0)
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Export clean hardware-ready modular GLBs (NO outline bloat!)
def export_col(col, fname):
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_DIR, fname),
        export_format="GLB", use_selection=True, export_apply=True,
    )

export_col(col_house,   "mod_nagoya_ikkodate_3ds.glb")
export_col(col_mansion, "mod_nagoya_mansion_3ds.glb")
export_col(col_props,   "mod_nagoya_street_props_3ds.glb")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(
    filepath=os.path.join(OUT_DIR, "scene_nagoya_serious_3ds.glb"),
    export_format="GLB", export_apply=True,
)

# --- REAL CYCLES LIGHTING (Serious Late Afternoon + Atmospheric Dusk!) ---
world = bpy.data.worlds.new("Nagoya_Sky")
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

# Directional Late-Afternoon Sun casting crisp realistic shadows across road, bus & balconies!
sun_d = bpy.data.lights.new("Sun_Nagoya", type="SUN")
sun_d.energy = 3.8
sun_d.color = (1.0, 0.84, 0.68)
sun_d.angle = math.radians(2.2)
sun_o = bpy.data.objects.new("Sun_Nagoya", sun_d)
sun_o.rotation_euler = (math.radians(58), math.radians(12), math.radians(-35))
link_c(sun_o, col_light)

# Warm Streetlamp Point Lights (casting real pools of light on asphalt & sidewalk!)
lamp_lights = []
for lx in (-9.2, 8.2):
    ld = bpy.data.lights.new(f"StreetLampPt_{lx}", type="POINT")
    ld.energy = 260.0
    ld.color = (1.0, 0.82, 0.54)
    ld.shadow_soft_size = 0.35
    lo = bpy.data.objects.new(f"StreetLampPt_{lx}", ld)
    lo.location = (lx, -0.62, 4.65)
    link_c(lo, col_light)
    lamp_lights.append(ld)

# Subtle warm pool from 1F Café & Vending Machines
cafe_d = bpy.data.lights.new("CafeGlow", type="AREA")
cafe_d.energy = 120.0
cafe_d.color = (1.0, 0.82, 0.56)
cafe_d.size = 3.5
cafe_o = bpy.data.objects.new("CafeGlow", cafe_d)
cafe_o.location = (2.5, 2.8, 1.8)
cafe_o.rotation_euler = (math.radians(80), 0, 0)
link_c(cafe_o, col_light)
lamp_lights.append(cafe_d)

# Cameras
def add_cam(name, loc, tgt, lens=38.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    co = bpy.data.objects.new(name, cd)
    co.location = loc
    co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    link_c(co, col_light)
    return co

cam_street = add_cam("Cam_StreetHero", (-12.8, -11.5, 4.2), (0.2, 2.2, 2.4), lens=38.0)
cam_close  = add_cam("Cam_BusStop",    (-9.5,  -7.8, 2.4), (0.8, 1.4, 2.0), lens=40.0)

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
scene.render.resolution_x = 960
scene.render.resolution_y = 576  # 5:3 3DS Top Screen aspect ratio!
scene.view_settings.view_transform = "AgX"

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "scene_nagoya_serious_3ds.blend"))

# --- RENDER 1: Serious Late-Afternoon Nagoya Street ---
sky_ramp.color_ramp.elements[0].position = 0.0
sky_ramp.color_ramp.elements[0].color = (0.36, 0.34, 0.36, 1.0)
e1 = sky_ramp.color_ramp.elements.new(0.08)
e1.color = (0.82, 0.56, 0.38, 1.0)
sky_ramp.color_ramp.elements[-1].position = 0.45
sky_ramp.color_ramp.elements[-1].color = (0.22, 0.34, 0.56, 1.0)
bg.inputs["Strength"].default_value = 0.75
scene.camera = cam_street
scene.render.filepath = os.path.join(RENDER_DIR, "render_nagoya_afternoon.png")
bpy.ops.render.render(write_still=True)

# --- RENDER 2: Atmospheric Dusk / Evening Nagoya Street (Streetlamps + Bus LEDs + Warm Windows!) ---
sun_d.energy = 0.45
sun_d.color = (0.45, 0.56, 0.85)
sky_ramp.color_ramp.elements[0].color = (0.04, 0.05, 0.09, 1.0)
e1.color = (0.22, 0.16, 0.24, 1.0)
sky_ramp.color_ramp.elements[-1].color = (0.03, 0.06, 0.14, 1.0)
bg.inputs["Strength"].default_value = 0.45
for ld in lamp_lights:
    ld.energy *= 2.4
scene.camera = cam_close
scene.render.filepath = os.path.join(RENDER_DIR, "render_nagoya_dusk.png")
bpy.ops.render.render(write_still=True)

print("SERIOUS 3DS NAGOYA SCENE & CYCLES RENDERS COMPLETE!")
