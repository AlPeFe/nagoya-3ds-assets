#!/usr/bin/env python3
"""
Blender 5.3 Character Builder:
NPC_BUS_DRIVER_BASE_01 — Hybrid Tokyo Bus Annai x Pokemon 3DS Character Model

Exact reference palette & details:
  - Navy #1E293B tailored blazer, notched lapels, straight trousers & peaked conductor cap
  - Jade Green #15803D hatband, sleeve cuff stripes, pocket piping, left armband & clipboard
  - Sky Blue #93C5FD dress shirt collar/V-front + dark navy tie
  - Gold #EAB308 brass buttons, collar/cuff/cap piping & golden laurel bus emblem badge
  - White #FFFFFF tailored dress gloves & staff ID card clipped to left chest
  - Brown leather crossbody satchel & structured black leather uniform shoes
  - Sculpted anime head (~4.5 heads tall = 1.66m) w/ tapered chin, 3D ears, layered brown hair

Exports:
  - assets/npc_bus_driver/npc_bus_driver_base_01.glb   (rigged A-pose base model)
  - assets/npc_bus_driver/npc_bus_driver_salute.glb    (rigged 3/4 Salute + Clipboard w/ Idle_Salute anim)
  - assets/npc_bus_driver/npc_bus_driver_base_01.blend (editable Blender 5.3 scene)
  - renders/render_bus_driver_turnaround.png           (4-view Front / Side / Back / 3/4 Salute sheet!)
  - renders/render_bus_driver_closeup.png              (Head, cap badge, lapels & armband close-up)
  - renders/render_bus_driver_street.png               (Saluting at Sakae-machi Bus Stop w/ Nagoya Bus!)
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

REPO_ROOT  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR    = os.path.join(REPO_ROOT, "assets", "npc_bus_driver")
RENDER_DIR = os.path.join(REPO_ROOT, "renders")
STREET_GLB = os.path.join(REPO_ROOT, "assets", "scene_pokemon_main_street", "scene_pokemon_main_street.glb")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)


def hex_to_linear(hex_str):
    h = hex_str.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c ** 2.2 for c in rgb)


def make_mat(name, hex_col=None, img_path=None, roughness=0.65, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if img_path:
        tx = nt.nodes.new("ShaderNodeTexImage")
        im = bpy.data.images.load(img_path, check_existing=True)
        im.pack()
        tx.image = im
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    elif hex_col:
        bsdf.inputs["Base Color"].default_value = (*hex_to_linear(hex_col), 1.0)
    return mat


# ---------------------------------------------------------------------------
# CLEAN LOFTING & ANIME CHARACTER PRIMITIVES
# ---------------------------------------------------------------------------

def loft_rings(name, rings, mat, cap_bot=True, cap_top=True, uv_cyl=False):
    """Loft a smooth closed tubular mesh from a list of rings [(center, rx, ry_front, ry_back, segs), ...]."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    segs = rings[0][4]
    v_rings = []
    for (cx, cy, cz), rx, ryf, ryb, _ in rings:
        ring = []
        for k in range(segs):
            ang = k * (2.0 * math.pi / segs)
            ca, sa = math.cos(ang), math.sin(ang)
            ry = ryf if sa < 0 else ryb
            ring.append(bm.verts.new((cx + ca * rx, cy + sa * ry, cz)))
        v_rings.append(ring)

    for r_i in range(len(v_rings) - 1):
        ra, rb = v_rings[r_i], v_rings[r_i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))

    if cap_bot:
        bm.faces.new(list(reversed(v_rings[0])))
    if cap_top:
        bm.faces.new(v_rings[-1])

    if uv_cyl:
        uv_l = bm.loops.layers.uv.new("UVMap")
        z_min = rings[0][0][2]
        z_max = max(rings[-1][0][2], z_min + 1e-4)
        for f in bm.faces:
            for lp in f.loops:
                co = lp.vert.co
                ang = math.atan2(co.y - rings[0][0][1], co.x - rings[0][0][0])
                u = (ang / (2.0 * math.pi)) + 0.5
                v = (co.z - z_min) / (z_max - z_min)
                lp[uv_l].uv = (u, v)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    return obj


def loft_tube_path(name, pts, rads, mat, segs=12, cap_start=True, cap_end=True, uv_wrap=False):
    """Loft a smooth circular/elliptical tube along a 3D curve (sleeves, legs, straps!)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    v_rings = []
    n_pts = len(pts)

    for idx, p_raw in enumerate(pts):
        p = Vector(p_raw)
        if idx == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif idx == n_pts - 1:
            t = (p - Vector(pts[idx - 1])).normalized()
        else:
            t = (Vector(pts[idx + 1]) - Vector(pts[idx - 1])).normalized()

        ref = Vector((0.0, 1.0, 0.0)) if abs(t.y) < 0.9 else Vector((1.0, 0.0, 0.0))
        b_vec = (ref - t * ref.dot(t)).normalized()
        n_vec = b_vec.cross(t).normalized()

        r = rads[idx]
        rx, ry = (r[0], r[1]) if isinstance(r, tuple) else (r, r)
        ring = []
        for k in range(segs):
            ang = k * (2.0 * math.pi / segs)
            ring.append(bm.verts.new(p + n_vec * (math.cos(ang) * rx) + b_vec * (math.sin(ang) * ry)))
        v_rings.append(ring)

    for i in range(n_pts - 1):
        ra, rb = v_rings[i], v_rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))

    if cap_start:
        bm.faces.new(list(reversed(v_rings[0])))
    if cap_end:
        bm.faces.new(v_rings[-1])

    if uv_wrap:
        uv_l = bm.loops.layers.uv.new("UVMap")
        for i in range(n_pts - 1):
            v0, v1 = i / float(n_pts - 1), (i + 1) / float(n_pts - 1)
            for f in bm.faces:
                pass
        # Clean cylindrical UV along tube index
        for idx_r, ring in enumerate(v_rings):
            vv = idx_r / float(max(1, n_pts - 1))
            for k, v in enumerate(ring):
                for lp in v.link_loops:
                    lp[uv_l].uv = (k / float(segs), vv)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    return obj


def make_bevel_box(name, loc, size, mat, rot=(0, 0, 0), bevel=0.006, uv_front=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES")
    if uv_front:
        uv_l = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for lp in f.loops:
                co = lp.vert.co
                u = (co.x / max(size[0], 1e-4)) + 0.5
                v = (co.z / max(size[2], 1e-4)) + 0.5
                lp[uv_l].uv = (max(0, min(1, u)), max(0, min(1, v)))
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_disc(name, loc, radius, depth, mat, rot=(0, 0, 0), segs=18, uv_face=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    if uv_face:
        uv_l = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for lp in f.loops:
                co = lp.vert.co
                lp[uv_l].uv = (co.x / (radius * 2.0) + 0.5, co.y / (radius * 2.0) + 0.5)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_hair_lock(name, p_base, p_tip, r_base, mat):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    vec = Vector(p_tip) - Vector(p_base)
    ln = vec.length
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8,
                          radius1=r_base, radius2=r_base * 0.12, depth=ln)
    for v in bm.verts:
        v.co.z += ln * 0.5
        v.co.y *= 0.55
        t = v.co.z / max(ln, 1e-4)
        v.co.y += math.sin(t * math.pi) * r_base * 0.40
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.location = Vector(p_base)
    obj.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    return obj


# ---------------------------------------------------------------------------
# TAILORED ANIME HEAD + EARS + HAIR + PEAKED CONDUCTOR CAP
# ---------------------------------------------------------------------------

def build_anime_head_and_cap(mats):
    parts = []
    head_cz = 1.445
    hrx, hry, hrz = 0.126, 0.128, 0.145

    # 1. Sculpted Pokemon 3DS Anime Head (rounded cranium + clean tapered anime chin/jaw + subtle 3D nose!)
    h_mesh = bpy.data.meshes.new("Driver_Head_Mesh")
    h_obj = bpy.data.objects.new("Driver_Head", h_mesh)
    bpy.context.scene.collection.objects.link(h_obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=4, use_grid_fill=True)

    for v in bm.verts:
        d = v.co.normalized()
        # Clean anime chin taper on lower face
        taper_x = 1.0
        if d.z < -0.10:
            k = (-d.z - 0.10) / 0.90
            taper_x = 1.0 - 0.34 * (k ** 1.35)
        x = d.x * hrx * taper_x
        y = d.y * hry * (1.0 - 0.12 * max(0.0, -d.z))
        z = d.z * hrz
        # Gentle pointed chin downward & slightly forward (classic Pokemon 3DS side profile!)
        if d.z < -0.45 and d.y < 0.0:
            chin_k = (-d.z - 0.45) * (-d.y)
            z -= 0.018 * chin_k
            y -= 0.010 * chin_k
        # Subtle cute 3D anime nose bump right on center-front!
        dist_nose = math.sqrt((d.x / 0.14) ** 2 + ((d.z + 0.14) / 0.16) ** 2)
        if d.y < -0.75 and dist_nose < 1.0:
            y -= 0.014 * ((1.0 - dist_nose) ** 1.6)
        v.co = Vector((x, y, head_cz + z))

    uv_l = bm.loops.layers.uv.new("UVMap")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y < -0.015 and f.normal.y < -0.12:
            f.material_index = 1  # face texture
            for lp in f.loops:
                co = lp.vert.co
                u = 0.5 + (co.x / (hrx * 2.15))
                v = 0.5 + ((co.z - head_cz) / (hrz * 2.15))
                lp[uv_l].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))
        else:
            f.material_index = 0  # skin
    bm.to_mesh(h_mesh)
    bm.free()
    for p in h_mesh.polygons:
        p.use_smooth = True
    h_obj.data.materials.append(mats["skin"])
    h_obj.data.materials.append(mats["face"])
    parts.append((h_obj, "Head"))

    # 2. Cute Sculpted 3D Anime Ears on Both Sides!
    for sgn, side in [(-1, "R"), (1, "L")]:
        ear = make_disc(f"Driver_Ear_{side}", (sgn * (hrx * 0.96), 0.008, head_cz - 0.022),
                        0.028, 0.016, mats["skin"], rot=(0, math.radians(80 * sgn), math.radians(-18 * sgn)), segs=12)
        ear.scale = (1.0, 1.32, 0.85)
        bpy.ops.object.select_all(action="DESELECT")
        ear.select_set(True)
        bpy.context.view_layer.objects.active = ear
        bpy.ops.object.transform_apply(scale=True)
        parts.append((ear, "Head"))

    # 3. Smooth Tapered Neck
    neck = loft_rings("Driver_Neck", [
        ((0, 0.004, 1.21), 0.048, 0.046, 0.048, 14),
        ((0, 0.004, 1.27), 0.044, 0.043, 0.045, 14),
        ((0, 0.004, 1.33), 0.046, 0.045, 0.046, 14),
    ], mats["skin"])
    parts.append((neck, "Neck"))

    # 4. Clean Layered Short Brown Anime Hair (Side/Back Cap + Neat Bangs Below Cap Visor!)
    hcap_m = bpy.data.meshes.new("Driver_HairCap_Mesh")
    hcap = bpy.data.objects.new("Driver_HairCap", hcap_m)
    bpy.context.scene.collection.objects.link(hcap)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
    del_f = [f for f in bm.faces if f.calc_center_median().z < -0.58 or (f.calc_center_median().y < -0.06 and f.calc_center_median().z < 0.36)]
    bmesh.ops.delete(bm, geom=del_f, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    for v in bm.verts:
        v.co = Vector((v.co.x * hrx * 1.07, v.co.y * hry * 1.08 + 0.006, head_cz + v.co.z * hrz * 1.05))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(hcap_m)
    bm.free()
    for p in hcap_m.polygons:
        p.use_smooth = True
    sol = hcap.modifiers.new("Sol", "SOLIDIFY")
    sol.thickness = 0.012
    sol.offset = 1.0
    bpy.ops.object.select_all(action="DESELECT")
    hcap.select_set(True)
    bpy.context.view_layer.objects.active = hcap
    bpy.ops.object.modifier_apply(modifier="Sol")
    hcap.data.materials.append(mats["hair"])
    parts.append((hcap, "Head"))

    # Neat brown anime bangs framing forehead right below the peaked cap + sideburns!
    locks = [
        ((-0.075, -hry * 0.78, head_cz + 0.095), (-0.092, -hry * 1.02, head_cz + 0.032), 0.026),
        ((-0.032, -hry * 0.88, head_cz + 0.102), (-0.044, -hry * 1.08, head_cz + 0.044), 0.025),
        (( 0.014, -hry * 0.90, head_cz + 0.102), ( 0.008, -hry * 1.09, head_cz + 0.046), 0.025),
        (( 0.056, -hry * 0.84, head_cz + 0.098), ( 0.072, -hry * 1.05, head_cz + 0.036), 0.026),
        # Sideburns right in front of ears
        ((-hrx * 0.94, -0.025, head_cz + 0.025), (-hrx * 1.02, -0.032, head_cz - 0.055), 0.024),
        (( hrx * 0.94, -0.025, head_cz + 0.025), ( hrx * 1.02, -0.032, head_cz - 0.055), 0.024),
    ]
    for i, (pb, pt, r) in enumerate(locks):
        parts.append((make_hair_lock(f"Driver_Bang_{i}", pb, pt, r, mats["hair"]), "Head"))

    # 5. ICONIC PEAKED BUS CONDUCTOR CAP (Pivoted cleanly around (0, 0, cap_z) so it sits SNUG on head!)
    cap_tilt = math.radians(-10)
    cap_z = head_cz + 0.068

    def place_cap_part(obj, z_pivot=cap_z, tilt=cap_tilt):
        obj.location = (0.0, 0.004, z_pivot)
        obj.rotation_euler = (tilt, 0.0, 0.0)
        parts.append((obj, "Head"))

    # Base Jade-Green Hatband + Twin Gold Piping Rings (local z relative to cap_z!)
    band = loft_rings("Cap_JadeBand", [
        ((0, 0, -0.014), hrx * 1.13, hry * 1.14, hry * 1.15, 24),
        ((0, 0,  0.024), hrx * 1.14, hry * 1.15, hry * 1.16, 24),
    ], mats["jade"])
    place_cap_part(band)

    for i, gz in enumerate([-0.014, 0.023]):
        g_ring = loft_rings(f"Cap_GoldPipe_{i}", [
            ((0, 0, gz - 0.004), hrx * 1.155, hry * 1.165, hry * 1.175, 24),
            ((0, 0, gz + 0.004), hrx * 1.155, hry * 1.165, hry * 1.175, 24),
        ], mats["gold"])
        place_cap_part(g_ring)

    # Flared Peaked Navy Saucer Crown (sits right on top of jade band, jaunty upward peak in front!)
    crown = loft_rings("Cap_NavyCrown", [
        ((0, 0.000,  0.022), hrx * 1.13, hry * 1.14, hry * 1.15, 24),
        ((0, -0.006, 0.086), hrx * 1.40, hry * 1.46, hry * 1.36, 24),
        ((0, -0.004, 0.114), hrx * 1.34, hry * 1.38, hry * 1.30, 24),
        ((0,  0.000, 0.130), hrx * 0.86, hry * 0.88, hry * 0.84, 24),
    ], mats["navy"])
    place_cap_part(crown)

    # Curved Glossy Black Peaked Visor Brim (snug right under front jade band!)
    vm = bpy.data.meshes.new("Cap_Visor_Mesh")
    vo = bpy.data.objects.new("Cap_Visor", vm)
    bpy.context.scene.collection.objects.link(vo)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=10, y_segments=4, size=0.5)
    for v in bm.verts:
        u = v.co.x * 2.0
        t = 0.5 - v.co.y
        w_cur = hrx * 1.16 * (1.0 - 0.14 * (t ** 1.5))
        x = u * w_cur
        y = -(t * 0.102 * (1.0 - 0.30 * u * u))
        z = -0.020 * (u * u) - 0.022 * t
        v.co = Vector((x, y, z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(vm); bm.free()
    for p in vm.polygons:
        p.use_smooth = True
    sol = vo.modifiers.new("Sol", "SOLIDIFY")
    sol.thickness = 0.011
    bpy.ops.object.select_all(action="DESELECT")
    vo.select_set(True)
    bpy.context.view_layer.objects.active = vo
    bpy.ops.object.modifier_apply(modifier="Sol")
    vo.location = (0, -hry * 1.06, cap_z - 0.010)
    vo.rotation_euler = (math.radians(6), 0, 0)
    vo.data.materials.append(mats["visor"])
    parts.append((vo, "Head"))

    # Sculpted Golden Bus Emblem Medallion seated cleanly on the front navy crown!
    badge = make_disc("Cap_Badge", (0, -hry * 1.30, cap_z + 0.068), 0.044, 0.014,
                      mats["cap_badge"], rot=(math.radians(74), 0, 0), segs=18, uv_face=True)
    parts.append((badge, "Head"))

    return parts


# ---------------------------------------------------------------------------
# TAILORED NAVY UNIFORM BLAZER, SHIRT, TIE, ARMBAND, GLOVED HANDS & TROUSERS
# ---------------------------------------------------------------------------

def build_tailored_uniform_body(mats):
    """Build clean tailored anime uniform meshes with smooth anatomical weighting info."""
    parts = []

    # 1. Tailored Navy Blazer Torso (smooth waist taper + crisp blazer hem covering hips cleanly!)
    blazer = loft_rings("Uniform_Blazer", [
        ((0, 0.000, 0.675), 0.162, 0.102, 0.108, 22),  # crisp flared blazer hem cleanly covering pelvis
        ((0, 0.000, 0.80),  0.148, 0.094, 0.100, 22),  # lower hip
        ((0, 0.000, 0.94),  0.132, 0.088, 0.092, 22),  # tailored waist
        ((0, 0.000, 1.08),  0.154, 0.096, 0.096, 22),  # ribcage
        ((0, 0.000, 1.19),  0.174, 0.098, 0.098, 22),  # chest/shoulder line
        ((0, 0.000, 1.24),  0.144, 0.074, 0.078, 22),  # tailored shoulder slope
        ((0, 0.004, 1.255), 0.068, 0.056, 0.060, 22),  # collar opening
    ], mats["navy"])
    parts.append((blazer, "TORSO_AUTO"))

    # Gold collar trim ring at back/sides of blazer collar
    collar = loft_rings("Uniform_Collar", [
        ((0, 0.006, 1.245), 0.066, 0.058, 0.062, 18),
        ((0, 0.008, 1.272), 0.060, 0.054, 0.058, 18),
    ], mats["navy"])
    parts.append((collar, "Chest"))
    col_gold = loft_rings("Uniform_CollarGold", [
        ((0, 0.008, 1.270), 0.062, 0.056, 0.060, 18),
        ((0, 0.008, 1.278), 0.062, 0.056, 0.060, 18),
    ], mats["gold"])
    parts.append((col_gold, "Chest"))

    # 2. Sky-Blue Dress Shirt V-Front + Shirt Collar + Dark-Navy Necktie!
    shirt_v = make_bevel_box("Shirt_VFront", (0, -0.086, 1.17), (0.088, 0.036, 0.17),
                             mats["sky_blue"], rot=(math.radians(6), 0, 0), bevel=0.006)
    parts.append((shirt_v, "Chest"))
    for sgn in (-1, 1):
        scol = make_bevel_box(f"Shirt_Collar_{sgn}", (sgn * 0.032, -0.048, 1.255), (0.042, 0.048, 0.032),
                              mats["sky_blue"], rot=(math.radians(15), 0, math.radians(-22 * sgn)), bevel=0.004)
        parts.append((scol, "Chest"))
    tie_k = make_bevel_box("Tie_Knot", (0, -0.104, 1.228), (0.026, 0.018, 0.026), mats["navy_dk"], bevel=0.004)
    tie_b = make_bevel_box("Tie_Blade", (0, -0.108, 1.148), (0.030, 0.012, 0.155), mats["navy_dk"], rot=(math.radians(4), 0, 0), bevel=0.003)
    parts.append((tie_k, "Chest"))
    parts.append((tie_b, "Chest"))

    # 3. Tailored Notched Lapels + 3 Gold Brass Buttons + Jade-Trimmed Hip Pockets + Staff ID Badge!
    for sgn in (-1, 1):
        lap = make_bevel_box(f"Blazer_Lapel_{sgn}", (sgn * 0.048, -0.095, 1.155), (0.042, 0.018, 0.185),
                             mats["navy_hi"], rot=(math.radians(6), math.radians(14 * sgn), math.radians(-10 * sgn)), bevel=0.004)
        parts.append((lap, "Chest"))
        # Hip pocket with crisp Jade-Green top piping (matches Reference Sheet!)
        pock = make_bevel_box(f"Blazer_Pocket_{sgn}", (sgn * 0.095, -0.094, 0.815), (0.078, 0.016, 0.044),
                              mats["navy_hi"], rot=(0, 0, math.radians(-18 * sgn)), bevel=0.003)
        pipe = make_bevel_box(f"Blazer_PockPipe_{sgn}", (sgn * 0.096, -0.097, 0.838), (0.080, 0.014, 0.011),
                              mats["jade"], rot=(0, 0, math.radians(-18 * sgn)), bevel=0.002)
        parts.append((pock, "Hips"))
        parts.append((pipe, "Hips"))

    # 3 Center Brass Gold Buttons + Lapel Pin
    for idx, bz in enumerate([1.03, 0.945, 0.86]):
        btn = make_disc(f"Blazer_Btn_{idx}", (0, -0.096 if idx > 0 else -0.100, bz), 0.013, 0.008,
                        mats["gold"], rot=(math.pi * 0.5, 0, 0), segs=12)
        parts.append((btn, "Chest" if idx < 2 else "Spine"))
    lpin = make_disc("Blazer_LapelPin", (-0.054, -0.105, 1.185), 0.008, 0.006, mats["gold"], rot=(math.pi * 0.5, 0, 0), segs=10)
    parts.append((lpin, "Chest"))

    # Crisp White Transit Staff ID Badge clipped to left breast!
    id_card = make_bevel_box("Staff_ID_Badge", (0.086, -0.105, 1.095), (0.064, 0.008, 0.046),
                             mats["id_card"], rot=(0, 0, math.radians(-14)), bevel=0.002, uv_front=True)
    id_clip = make_bevel_box("Staff_ID_Clip",  (0.086, -0.105, 1.124), (0.018, 0.012, 0.014), mats["silver"], bevel=0.002)
    parts.append((id_card, "Chest"))
    parts.append((id_clip, "Chest"))

    # 4. Tailored Sleeves (Smooth rounded shoulder cap + clean A-pose + Jade/Gold Cuffs + Armband!)
    for side, sgn in [("L", 1.0), ("R", -1.0)]:
        sh_in = Vector((sgn * 0.138, 0.000, 1.185))
        sh_p  = Vector((sgn * 0.175, 0.000, 1.178))
        ua_m  = Vector((sgn * 0.258, 0.004, 1.078))
        el_p  = Vector((sgn * 0.340, 0.012, 0.975))
        fa_m  = Vector((sgn * 0.415, 0.006, 0.875))
        wr_p  = Vector((sgn * 0.485, -0.002, 0.785))

        # Smooth rounded tailored shoulder cap blending blazer seamlessly into sleeve!
        sh_cap_m = bpy.data.meshes.new(f"ShoulderCap_{side}_Mesh")
        sh_cap = bpy.data.objects.new(f"ShoulderCap_{side}", sh_cap_m)
        bpy.context.scene.collection.objects.link(sh_cap)
        bm_s = bmesh.new()
        bmesh.ops.create_uvsphere(bm_s, u_segments=14, v_segments=10, radius=0.064)
        bm_s.to_mesh(sh_cap_m); bm_s.free()
        for p_s in sh_cap_m.polygons:
            p_s.use_smooth = True
        sh_cap.location = (sgn * 0.162, 0.0, 1.182)
        sh_cap.data.materials.append(mats["navy"])
        parts.append((sh_cap, "Chest"))

        sleeve = loft_tube_path(
            f"Sleeve_{side}",
            [sh_in, sh_p, ua_m, el_p, fa_m, wr_p],
            [0.060, 0.058, 0.051, 0.046, 0.043, 0.041],
            mats["navy"], segs=14
        )
        parts.append((sleeve, f"ARM_{side}"))

        # Jade-Green + Gold Cuff Trim Band right near the wrist!
        cuff_p0 = el_p.lerp(wr_p, 0.72)
        cuff_p1 = el_p.lerp(wr_p, 0.88)
        cuff_jade = loft_tube_path(f"Cuff_Jade_{side}", [cuff_p0, cuff_p1], [0.0445, 0.0435], mats["jade"], segs=14, cap_start=False, cap_end=False)
        cuff_g0   = loft_tube_path(f"Cuff_GoldA_{side}", [el_p.lerp(wr_p, 0.69), el_p.lerp(wr_p, 0.74)], [0.0455, 0.0450], mats["gold"], segs=14, cap_start=False, cap_end=False)
        cuff_g1   = loft_tube_path(f"Cuff_GoldB_{side}", [el_p.lerp(wr_p, 0.86), el_p.lerp(wr_p, 0.91)], [0.0445, 0.0440], mats["gold"], segs=14, cap_start=False, cap_end=False)
        parts.extend([(cuff_jade, f"LowerArm.{side}"), (cuff_g0, f"LowerArm.{side}"), (cuff_g1, f"LowerArm.{side}")])

        # Iconic Jade-Green TOKYO BUS バス案内 Armband on Left Upper Arm!
        if side == "L":
            ab_p0 = sh_p.lerp(el_p, 0.30)
            ab_p1 = sh_p.lerp(el_p, 0.70)
            armband = loft_tube_path("Left_Armband", [ab_p0, ab_p1], [0.057, 0.052],
                                     mats["armband"], segs=16, cap_start=False, cap_end=False, uv_wrap=True)
            parts.append((armband, "UpperArm.L"))

        # 5. Sculpted White Dress Glove (Tailored Palm + Fingers + Curved Thumb!)
        arm_dir = (wr_p - el_p).normalized()
        gl_cuff = loft_tube_path(f"Glove_Cuff_{side}", [wr_p - arm_dir * 0.015, wr_p + arm_dir * 0.025],
                                 [0.037, 0.036], mats["glove"], segs=12)
        palm_p1 = wr_p + arm_dir * 0.068
        palm_p2 = wr_p + arm_dir * 0.125
        palm_p3 = wr_p + arm_dir * 0.155
        gl_palm = loft_tube_path(f"Glove_Palm_{side}", [wr_p + arm_dir * 0.02, palm_p1, palm_p2, palm_p3],
                                 [(0.035, 0.022), (0.040, 0.020), (0.034, 0.016), (0.020, 0.012)],
                                 mats["glove"], segs=12)
        # Sculpted White Glove Thumb!
        th_p0 = wr_p + arm_dir * 0.035 + Vector((-sgn * 0.024, -0.012, -0.005))
        th_p1 = th_p0 + Vector((-sgn * 0.036, -0.014, -0.030))
        th_p2 = th_p1 + Vector((-sgn * 0.016, -0.008, -0.028))
        gl_thumb = loft_tube_path(f"Glove_Thumb_{side}", [th_p0, th_p1, th_p2],
                                  [0.015, 0.013, 0.009], mats["glove"], segs=10)
        parts.extend([(gl_cuff, f"Hand.{side}"), (gl_palm, f"Hand.{side}"), (gl_thumb, f"Hand.{side}")])

    # 6. Tailored Navy Uniform Trousers (Pelvis Bridge + Clean Straight-Tapered Legs!)
    pelvis = loft_rings("Trouser_Pelvis", [
        ((0, 0, 0.67), 0.132, 0.088, 0.096, 16),
        ((0, 0, 0.77), 0.146, 0.094, 0.102, 16),
    ], mats["navy"])
    parts.append((pelvis, "Hips"))

    for side, sgn in [("L", 1.0), ("R", -1.0)]:
        lx = sgn * 0.086
        leg = loft_rings(f"Trouser_Leg_{side}", [
            ((lx,  0.000, 0.085), 0.056, 0.060, 0.060, 14),  # crisp tailored trouser cuff
            ((lx,  0.004, 0.240), 0.058, 0.062, 0.064, 14),  # lower calf
            ((lx, -0.002, 0.420), 0.062, 0.065, 0.065, 14),  # knee
            ((lx,  0.000, 0.580), 0.072, 0.074, 0.078, 14),  # upper thigh
            ((lx,  0.000, 0.740), 0.076, 0.080, 0.084, 14),  # hip junction
        ], mats["navy"])
        parts.append((leg, f"LEG_{side}"))

        # 7. Structured Black Leather Uniform Dress Shoes (Flat Sole at Z=0.0!)
        shoe_heel = loft_rings(f"Shoe_Heel_{side}", [
            ((lx, 0.004, 0.000), 0.050, 0.056, 0.058, 14),
            ((lx, 0.004, 0.032), 0.052, 0.058, 0.060, 14),
            ((lx, 0.002, 0.092), 0.048, 0.054, 0.054, 14),
        ], mats["shoe"])
        # Smooth rounded leather toe box extending forward (-Y)
        shoe_toe = loft_tube_path(
            f"Shoe_Toe_{side}",
            [(lx, -0.02, 0.038), (lx + sgn * 0.004, -0.095, 0.034), (lx + sgn * 0.008, -0.155, 0.028)],
            [(0.049, 0.036), (0.048, 0.032), (0.034, 0.022)],
            mats["shoe"], segs=12
        )
        shoe_sole = make_bevel_box(f"Shoe_Sole_{side}", (lx + sgn * 0.004, -0.058, 0.012),
                                   (0.098, 0.215, 0.024), mats["sole"], rot=(0, 0, math.radians(-4 * sgn)), bevel=0.008)
        parts.extend([(shoe_heel, f"Foot.{side}"), (shoe_toe, f"Foot.{side}"), (shoe_sole, f"Foot.{side}")])

    # 8. Brown Leather Crossbody Conductor Satchel (Right Shoulder -> Left Hip!)
    # Smooth strap hugging over right shoulder (-X), down front & back to left hip (+X)!
    strap_pts = [
        ( 0.165,  0.000, 0.78),   # left hip bag ring
        ( 0.085, -0.104, 0.94),   # front lower chest
        (-0.020, -0.106, 1.11),   # front upper chest
        (-0.118, -0.065, 1.245),  # right shoulder front
        (-0.120,  0.055, 1.245),  # right shoulder back
        (-0.015,  0.106, 1.10),   # back upper
        ( 0.095,  0.108, 0.93),   # back lower
        ( 0.165,  0.020, 0.78),   # back to left hip bag ring
    ]
    strap = loft_tube_path("Satchel_Strap", strap_pts, [(0.018, 0.007)] * len(strap_pts), mats["leather_dk"], segs=8)
    parts.append((strap, "TORSO_AUTO"))

    bag_body = make_bevel_box("Satchel_Body",  (0.195, 0.015, 0.705), (0.088, 0.168, 0.175), mats["leather"],    rot=(0, math.radians(8), 0), bevel=0.020)
    bag_flap = make_bevel_box("Satchel_Flap",  (0.218, 0.015, 0.748), (0.058, 0.166, 0.095), mats["leather_dk"], rot=(0, math.radians(8), 0), bevel=0.016)
    bag_btn  = make_disc("Satchel_Clasp",      (0.248, 0.015, 0.708), 0.013, 0.008, mats["gold"], rot=(0, math.pi * 0.5, 0), segs=12)
    parts.extend([(bag_body, "Hips"), (bag_flap, "Hips"), (bag_btn, "Hips")])

    return parts


def build_clipboard(mats):
    """Iconic Jade-Green Conductor Clipboard w/ Bus Timetable Sheet & Metal Clip!"""
    board = make_bevel_box("Clipboard_Board", (0, 0, 0), (0.20, 0.014, 0.27), mats["jade"], bevel=0.005)
    paper = make_bevel_box("Clipboard_Paper", (0, -0.009, -0.010), (0.172, 0.004, 0.225), mats["clipboard"], bevel=0.001, uv_front=True)
    clip  = make_bevel_box("Clipboard_Clip",  (0, -0.013,  0.112), (0.068, 0.014, 0.026), mats["silver"], bevel=0.003)
    # Join into 1 prop object
    bpy.ops.object.select_all(action="DESELECT")
    for o in (board, paper, clip):
        o.select_set(True)
    bpy.context.view_layer.objects.active = board
    bpy.ops.object.join()
    board.name = "Prop_Clipboard"
    return board


# ---------------------------------------------------------------------------
# HUMANOID ARMATURE & CLEAN SKINNING
# ---------------------------------------------------------------------------

def build_driver_armature():
    arm_d = bpy.data.armatures.new("NPC_BusDriver_Rig")
    arm_o = bpy.data.objects.new("NPC_BusDriver_Armature", arm_d)
    bpy.context.scene.collection.objects.link(arm_o)

    bpy.context.view_layer.objects.active = arm_o
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_d.edit_bones

    def add_b(name, h, t, parent=None, connect=False):
        b = eb.new(name)
        b.head, b.tail = Vector(h), Vector(t)
        if parent:
            b.parent = parent
            b.use_connect = connect
        return b

    b_hips  = add_b("Hips",  (0, 0, 0.74), (0, 0, 0.94))
    b_spine = add_b("Spine", (0, 0, 0.94), (0, 0, 1.08), b_hips, True)
    b_chest = add_b("Chest", (0, 0, 1.08), (0, 0, 1.24), b_spine, True)
    b_neck  = add_b("Neck",  (0, 0, 1.24), (0, 0, 1.32), b_chest, True)
    add_b("Head", (0, 0, 1.32), (0, 0, 1.62), b_neck, True)

    for side, sgn in [("L", 1.0), ("R", -1.0)]:
        sh = (sgn * 0.165, 0.000, 1.190)
        el = (sgn * 0.340, 0.012, 0.975)
        wr = (sgn * 0.485, -0.002, 0.785)
        hd = (sgn * 0.560, -0.008, 0.680)
        b_sh = add_b(f"Shoulder.{side}", (sgn * 0.04, 0, 1.20), sh, b_chest, False)
        b_ua = add_b(f"UpperArm.{side}", sh, el, b_sh, True)
        b_la = add_b(f"LowerArm.{side}", el, wr, b_ua, True)
        add_b(f"Hand.{side}", wr, hd, b_la, True)

        lx = sgn * 0.086
        b_ul = add_b(f"UpperLeg.{side}", (lx, 0, 0.74), (lx, -0.002, 0.42), b_hips, False)
        b_ll = add_b(f"LowerLeg.{side}", (lx, -0.002, 0.42), (lx, 0.004, 0.085), b_ul, True)
        add_b(f"Foot.{side}", (lx, 0.004, 0.085), (lx, -0.155, 0.025), b_ll, True)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_o


def skin_parts_to_armature(parts, arm_obj):
    """Assign smooth, zero-artifact vertex weights for every tailored piece."""
    for obj, mode in parts:
        obj.parent = arm_obj
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj

        if mode == "TORSO_AUTO":
            vg_h = obj.vertex_groups.new(name="Hips")
            vg_s = obj.vertex_groups.new(name="Spine")
            vg_c = obj.vertex_groups.new(name="Chest")
            for v in obj.data.vertices:
                z = v.co.z
                if z <= 0.88:
                    vg_h.add([v.index], 1.0, "REPLACE")
                elif z <= 1.02:
                    t = (z - 0.88) / 0.14
                    vg_h.add([v.index], 1.0 - t, "REPLACE")
                    vg_s.add([v.index], t, "REPLACE")
                elif z <= 1.14:
                    t = (z - 1.02) / 0.12
                    vg_s.add([v.index], 1.0 - t, "REPLACE")
                    vg_c.add([v.index], t, "REPLACE")
                else:
                    vg_c.add([v.index], 1.0, "REPLACE")
        elif mode.startswith("ARM_"):
            side = mode.split("_")[1]
            sgn = 1.0 if side == "L" else -1.0
            vg_c = obj.vertex_groups.new(name="Chest")
            vg_u = obj.vertex_groups.new(name=f"UpperArm.{side}")
            vg_l = obj.vertex_groups.new(name=f"LowerArm.{side}")
            el_x = 0.340
            for v in obj.data.vertices:
                ax = abs(v.co.x)
                if ax < 0.185:
                    t = max(0.0, (ax - 0.15) / 0.035)
                    vg_c.add([v.index], 1.0 - t, "REPLACE")
                    vg_u.add([v.index], t, "REPLACE")
                elif ax < el_x - 0.035:
                    vg_u.add([v.index], 1.0, "REPLACE")
                elif ax < el_x + 0.035:
                    t = (ax - (el_x - 0.035)) / 0.070
                    vg_u.add([v.index], 1.0 - t, "REPLACE")
                    vg_l.add([v.index], t, "REPLACE")
                else:
                    vg_l.add([v.index], 1.0, "REPLACE")
        elif mode.startswith("LEG_"):
            side = mode.split("_")[1]
            vg_u = obj.vertex_groups.new(name=f"UpperLeg.{side}")
            vg_l = obj.vertex_groups.new(name=f"LowerLeg.{side}")
            for v in obj.data.vertices:
                z = v.co.z
                if z > 0.46:
                    vg_u.add([v.index], 1.0, "REPLACE")
                elif z > 0.38:
                    t = (0.46 - z) / 0.08
                    vg_u.add([v.index], 1.0 - t, "REPLACE")
                    vg_l.add([v.index], t, "REPLACE")
                else:
                    vg_l.add([v.index], 1.0, "REPLACE")
        else:
            vg = obj.vertex_groups.new(name=mode)
            vg.add([vt.index for vt in obj.data.vertices], 1.0, "REPLACE")


def pose_salute_and_clipboard(arm_obj, mats):
    """Apply the exact 3/4 Salute + Jade Clipboard pose (Reference Images 1 & 2!)
    using exact world-space target bone aiming so elbows and hands NEVER twist awkwardly!"""
    # Add clipboard prop bound cleanly to Hand.L right in his left gloved palm!
    cb = build_clipboard(mats)
    # In rest A-pose, Hand.L bone goes from (0.485,-0.002,0.785) to (0.560,-0.008,0.680)
    cb.location = (0.540, -0.030, 0.705)
    cb.rotation_euler = (math.radians(-8), math.radians(-42), math.radians(18))
    cb.parent = arm_obj
    mod = cb.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    vg = cb.vertex_groups.new(name="Hand.L")
    vg.add([v.index for v in cb.data.vertices], 1.0, "REPLACE")

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones

    def aim_bone_to(bname, target_world):
        """Rotate pose bone cleanly so its +Y axis points directly from its current head to target_world."""
        bpy.context.view_layer.update()
        b = pb[bname]
        b.rotation_mode = "QUATERNION"
        head_w = arm_obj.matrix_world @ b.head
        cur_dir = (arm_obj.matrix_world @ b.tail - head_w).normalized()
        des_dir = (Vector(target_world) - head_w).normalized()
        q_delta = cur_dir.rotation_difference(des_dir)
        # Convert world rotation delta into bone's local pose space
        bone_m3 = (arm_obj.matrix_world @ b.matrix).to_3x3()
        q_local = bone_m3.inverted().to_quaternion() @ q_delta @ bone_m3.to_quaternion()
        b.rotation_quaternion = b.rotation_quaternion @ q_local
        bpy.context.view_layer.update()

    # Subtle charismatic upper-body turn
    for bname, deg in [("Spine", (2, 0, 4)), ("Chest", (1, 0, 5)), ("Head", (-3, -2, -6)),
                       ("UpperLeg.L", (-4, 0, -2)), ("LowerLeg.L", (5, 0, 0)), ("UpperLeg.R", (3, 0, 2))]:
        pb[bname].rotation_mode = "XYZ"
        pb[bname].rotation_euler = tuple(math.radians(a) for a in deg)
    bpy.context.view_layer.update()

    # RIGHT ARM: Clean crisp salute right up to the cap visor brim!
    # Shoulder.R is at (-0.165, 0, 1.19); Right Elbow out & slightly forward (-0.38, -0.07, 1.24)
    # -> Right Wrist right beside front-right cap visor (-0.17, -0.18, 1.47)!
    aim_bone_to("UpperArm.R", (-0.38, -0.07, 1.24))
    aim_bone_to("LowerArm.R", (-0.17, -0.18, 1.48))
    aim_bone_to("Hand.R",     (-0.11, -0.18, 1.52))

    # LEFT ARM: Bent neatly forward holding the Jade-Green Clipboard cleanly in front of left chest!
    aim_bone_to("UpperArm.L", (0.29, -0.05, 0.99))
    aim_bone_to("LowerArm.L", (0.28, -0.22, 1.12))
    aim_bone_to("Hand.L",     (0.32, -0.26, 1.22))

    # Gentle 90-frame Idle_Salute breathing animation
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 90
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    act = bpy.data.actions.new("Idle_Salute")
    arm_obj.animation_data.action = act

    for b in pb:
        dp = "rotation_quaternion" if b.rotation_mode == "QUATERNION" else "rotation_euler"
        b.keyframe_insert(data_path=dp, frame=1)
        b.keyframe_insert(data_path=dp, frame=90)

    pb["Chest"].rotation_euler.x -= math.radians(2.2)
    pb["Chest"].keyframe_insert(data_path="rotation_euler", frame=45)
    pb["Head"].rotation_euler.z += math.radians(5.0)
    pb["Head"].keyframe_insert(data_path="rotation_euler", frame=45)

    sc.frame_set(1)
    bpy.ops.object.mode_set(mode="OBJECT")
    return cb


# ---------------------------------------------------------------------------
# BUILD, EXPORT BOTH VARIANTS, AND RENDER 4-VIEW TURNAROUND + CLOSE-UP + STREET!
# ---------------------------------------------------------------------------

def build_all():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = {
        "skin":       make_mat("Driver_Skin",       hex_col="#F6D4BA", roughness=0.52),
        "face":       make_mat("Driver_Face",       img_path=os.path.join(OUT_DIR, "tex_driver_face_512.png"), roughness=0.50),
        "hair":       make_mat("Driver_Hair",       hex_col="#4A3429", roughness=0.62),
        "navy":       make_mat("Driver_Navy",       hex_col="#1E293B", roughness=0.72),
        "navy_hi":    make_mat("Driver_NavyLapel",  hex_col="#273549", roughness=0.70),
        "navy_dk":    make_mat("Driver_NavyTie",    hex_col="#131C2B", roughness=0.66),
        "jade":       make_mat("Driver_JadeGreen",  hex_col="#15803D", roughness=0.62),
        "sky_blue":   make_mat("Driver_SkyBlue",    hex_col="#93C5FD", roughness=0.74),
        "gold":       make_mat("Driver_Gold",       hex_col="#EAB308", roughness=0.30, metallic=0.65),
        "glove":      make_mat("Driver_WhiteGlove", hex_col="#F8FAFC", roughness=0.68),
        "leather":    make_mat("Driver_Leather",    hex_col="#825236", roughness=0.54),
        "leather_dk": make_mat("Driver_LeatherDk",  hex_col="#593622", roughness=0.50),
        "shoe":       make_mat("Driver_ShoeBlack",  hex_col="#1F242B", roughness=0.42),
        "sole":       make_mat("Driver_SoleDark",   hex_col="#12151A", roughness=0.76),
        "visor":      make_mat("Driver_CapVisor",   hex_col="#161A20", roughness=0.24),
        "silver":     make_mat("Driver_Silver",     hex_col="#CBD5E1", roughness=0.28, metallic=0.75),
        "cap_badge":  make_mat("Driver_CapBadge",   img_path=os.path.join(OUT_DIR, "tex_driver_cap_badge_256.png"), roughness=0.42),
        "armband":    make_mat("Driver_Armband",    img_path=os.path.join(OUT_DIR, "tex_driver_armband_256.png"), roughness=0.64),
        "id_card":    make_mat("Driver_IDCard",     img_path=os.path.join(OUT_DIR, "tex_driver_id_card_256.png"), roughness=0.45),
        "clipboard":  make_mat("Driver_Clipboard",  img_path=os.path.join(OUT_DIR, "tex_driver_clipboard_256.png"), roughness=0.72),
    }

    arm = build_driver_armature()
    parts = build_anime_head_and_cap(mats) + build_tailored_uniform_body(mats)
    skin_parts_to_armature(parts, arm)

    # Count total triangles
    tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o, _ in parts)

    # 1. Export Clean A-Pose Rigged Base Model (.glb + .blend)
    bpy.ops.object.select_all(action="SELECT")
    base_glb = os.path.join(OUT_DIR, "npc_bus_driver_base_01.glb")
    bpy.ops.export_scene.gltf(filepath=base_glb, export_format="GLB")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "npc_bus_driver_base_01.blend"))
    print(f"Exported {base_glb} ({os.path.getsize(base_glb)/1024:.1f} KB, {tris} tris)")

    # 2. Pose into Iconic 3/4 Salute + Jade Clipboard & Export Animated GLB!
    pose_salute_and_clipboard(arm, mats)
    bpy.ops.object.select_all(action="SELECT")
    salute_glb = os.path.join(OUT_DIR, "npc_bus_driver_salute.glb")
    bpy.ops.export_scene.gltf(filepath=salute_glb, export_format="GLB", export_animations=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "npc_bus_driver_salute.blend"))
    print(f"Exported {salute_glb} ({os.path.getsize(salute_glb)/1024:.1f} KB)")

    # --- RENDER 1: 4-VIEW TURNAROUND SHEET (Front / Side / Back / 3/4 Salute — Just like Image 1!) ---
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    turnaround = [
        (base_glb,   (-1.95, 0.0, 0.0), 0.0),                  # Front View
        (base_glb,   (-0.68, 0.0, 0.0), math.radians(90)),     # Side View
        (base_glb,   ( 0.58, 0.0, 0.0), math.radians(180)),    # Back View
        (salute_glb, ( 1.88, 0.0, 0.0), math.radians(-22)),    # 3/4 Salute View!
    ]
    for path, loc, rz in turnaround:
        before = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        for o in sc.objects:
            if o not in before and o.parent is None:
                o.location = loc
                o.rotation_mode = "XYZ"
                o.rotation_euler = (0, 0, rz)
    sc.frame_set(1)

    # Clean light technical studio backdrop (matching the bright reference sheet aesthetic!)
    w = bpy.data.worlds.new("TurnaroundSky")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.76, 0.82, 0.88, 1.0)
    w.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.72

    fl_m = bpy.data.meshes.new("FlM")
    fl_o = bpy.data.objects.new("Fl", fl_m)
    sc.collection.objects.link(fl_o)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=24.0)
    bm.to_mesh(fl_m); bm.free()
    fl_o.data.materials.append(make_mat("SheetFloor", hex_col="#CBD5E1", roughness=0.78))

    def add_area(name, loc, target, energy, size, col=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy, ld.size, ld.color = energy, size, col
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)

    add_area("Key",  (-3.6, -5.2, 4.4), (0, 0, 0.9), 440, 3.6, (1.0, 0.98, 0.95))
    add_area("Fill", ( 4.2, -4.4, 2.4), (0, 0, 0.9), 150, 4.2, (0.90, 0.95, 1.0))
    add_area("Rim",  ( 0.0,  5.0, 3.6), (0, 0, 0.9), 280, 5.2, (1.0, 1.0, 1.0))

    # Camera 1: Full 4-View Turnaround
    c1_d = bpy.data.cameras.new("CamTurn")
    c1_d.lens = 54.0
    c1_o = bpy.data.objects.new("CamTurn", c1_d)
    c1_o.location = Vector((-0.04, -7.2, 0.98))
    c1_o.rotation_euler = (Vector((-0.04, 0.0, 0.88)) - c1_o.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(c1_o)

    # Camera 2: Head, Cap Badge, Lapels & Armband Close-Up on the 3/4 Salute figure!
    c2_d = bpy.data.cameras.new("CamClose")
    c2_d.lens = 68.0
    c2_o = bpy.data.objects.new("CamClose", c2_d)
    c2_o.location = Vector((1.72, -1.78, 1.38))
    c2_o.rotation_euler = (Vector((1.88, 0.0, 1.32)) - c2_o.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(c2_o)

    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"

    sc.camera = c1_o
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 760
    sc.render.filepath = os.path.join(RENDER_DIR, "render_bus_driver_turnaround.png")
    bpy.ops.render.render(write_still=True)

    sc.camera = c2_o
    sc.render.resolution_x = 960
    sc.render.resolution_y = 960
    sc.render.filepath = os.path.join(RENDER_DIR, "render_bus_driver_closeup.png")
    bpy.ops.render.render(write_still=True)

    # --- RENDER 3: ON-LOCATION AT SAKAE-MACHI BUS STOP WITH NAGOYA BUS! (Matching Image 2!) ---
    if os.path.exists(STREET_GLB):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        bpy.ops.import_scene.gltf(filepath=STREET_GLB)

        before = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=salute_glb)
        for o in sc.objects:
            if o not in before and o.parent is None:
                o.location = (-4.05, 4.35, 0.18)
                o.rotation_mode = "XYZ"
                o.rotation_euler = (0, 0, math.radians(-26))
        sc.frame_set(1)

        w = bpy.data.worlds.new("StreetSky")
        sc.world = w
        w.use_nodes = True
        wt = w.node_tree
        bg = wt.nodes.get("Background")
        tc = wt.nodes.new("ShaderNodeTexCoord")
        sep = wt.nodes.new("ShaderNodeSeparateXYZ")
        rmp = wt.nodes.new("ShaderNodeValToRGB")
        wt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        wt.links.new(sep.outputs["Z"], rmp.inputs["Fac"])
        wt.links.new(rmp.outputs["Color"], bg.inputs["Color"])
        rmp.color_ramp.elements[0].color = (0.62, 0.82, 0.96, 1.0)
        rmp.color_ramp.elements[1].position = 0.45
        rmp.color_ramp.elements[1].color = (0.20, 0.50, 0.90, 1.0)
        bg.inputs["Strength"].default_value = 0.85

        sd = bpy.data.lights.new("Sun", type="SUN")
        sd.energy = 3.1
        sd.color = (1.0, 0.95, 0.86)
        so = bpy.data.objects.new("Sun", sd)
        so.rotation_euler = (math.radians(48), math.radians(14), math.radians(-38))
        sc.collection.objects.link(so)

        cd = bpy.data.cameras.new("CamStreet")
        cd.lens = 38.0
        co = bpy.data.objects.new("CamStreet", cd)
        co.location = Vector((-7.2, -2.4, 1.75))
        co.rotation_euler = (Vector((-2.2, 3.8, 1.15)) - co.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(co)
        sc.camera = co

        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = 44
        sc.cycles.use_denoising = True
        sc.render.resolution_x = 1280
        sc.render.resolution_y = 720
        sc.view_settings.view_transform = "AgX"
        sc.render.filepath = os.path.join(RENDER_DIR, "render_bus_driver_street.png")
        bpy.ops.render.render(write_still=True)


build_all()
print("Done! NPC_BUS_DRIVER_BASE_01 built, rigged, posed, exported & rendered.")
