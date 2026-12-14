#!/usr/bin/env python3
"""
Blender 5.3 Builder (v2 — Seamless Tailored Garments + Clear Expressive Pokemon 3DS Faces!):
2 Complete Pokemon 3DS-Style Characters Built Directly on Our Rigged Base Canvases:
  1. char_kid_bus_wait.glb   (built on base_child_male.glb)
  2. char_adult_bus_wait.glb (built on base_adult_male.glb)

Fixes in v2:
  - Welds glTF UV-split vertices BEFORE garment inflation -> ZERO black vertical seam slits!
  - Cleanly snaps & smooths garment boundary hems (straight tailored cuffs, jacket & shorts hems!)
  - Strict X/Z garment regions so shorts NEVER touch hanging arms/hands!
  - Front-open hair caps so expressive anime eyes, brows, blush & smiles are 100% clear & framed by bangs!
  - Snug curved Pokemon Trainer Cap + curved visor brim + matching warm anime peach skin tone!
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector

REPO_ROOT  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_DIR   = os.path.join(REPO_ROOT, "assets", "characters_base")
OUT_DIR    = os.path.join(REPO_ROOT, "assets", "characters_bus_wait")
STREET_GLB = os.path.join(REPO_ROOT, "assets", "scene_pokemon_main_street", "scene_pokemon_main_street.glb")
RENDER_DIR = os.path.join(REPO_ROOT, "renders")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. MATERIALS & CLEAN GEOMETRY HELPERS
# ---------------------------------------------------------------------------

def make_mat(name, color=None, img_path=None, roughness=0.72, metallic=0.0):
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
    elif color:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    return mat


def srgb_to_linear(c):
    return tuple(((v / 255.0) ** 2.2) for v in c)


def make_bevel_box(name, loc, size, mat, rot=(0, 0, 0), bevel=0.0):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_hair_cap(name, loc, radii, mat, face_cut_z=0.34, back_cut_z=-0.52):
    """Smooth hair shell wrapping top, sides & back of head while leaving the entire front face
    (y < -0.10 and z < face_cut_z) completely open so the anime eyes & brows shine cleanly!"""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
    # Remove lower back below nape AND front face opening!
    to_del = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.z < back_cut_z:
            to_del.append(f)
        elif c.y < -0.10 and c.z < face_cut_z:
            to_del.append(f)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    for v in bm.verts:
        v.co.x *= radii[0]
        v.co.y *= radii[1]
        v.co.z *= radii[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    # Slight solidify thickness so hair silhouette looks plush & solid
    sol = obj.modifiers.new("Sol", "SOLIDIFY")
    sol.thickness = 0.014
    sol.offset = 1.0
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Sol")
    obj.location = loc
    obj.data.materials.append(mat)
    return obj


def make_cap_shell(name, loc, radii, mat, z_cut=0.05, rot=(0, 0, 0), front_only=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
    to_del = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.z < z_cut:
            to_del.append(f)
        elif front_only and (c.y > -0.22 or abs(c.x) > 0.65):
            to_del.append(f)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    for v in bm.verts:
        v.co.x *= radii[0]
        v.co.y *= radii[1]
        v.co.z *= radii[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    sol = obj.modifiers.new("Sol", "SOLIDIFY")
    sol.thickness = 0.012
    sol.offset = 1.0
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Sol")
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_curved_visor(name, loc, width, length, mat, rot=(0, 0, 0)):
    """Curved baseball/trainer cap visor brim!"""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=8, y_segments=4, size=0.5)
    for v in bm.verts:
        # u in [-1, 1] across width, t in [0, 1] forward from crown (-Y)
        u = v.co.x * 2.0
        t = (0.5 - v.co.y)  # 0 at back, 1 at front tip
        # Crescent arch narrowing slightly at tip + slight downward curve at sides
        w_cur = width * 0.5 * (1.0 - 0.18 * (t ** 1.5))
        x = u * w_cur
        # Front tip arcs forward in center
        y = -(t * length * (1.0 - 0.25 * u * u))
        z = -0.022 * (u * u) - 0.016 * t
        v.co = Vector((x, y, z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    sol = obj.modifiers.new("Sol", "SOLIDIFY")
    sol.thickness = 0.014
    sol.offset = 0.0
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Sol")
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    return obj


def make_hair_tuft(name, p_base, p_tip, r_base, mat):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    vec = Vector(p_tip) - Vector(p_base)
    ln = vec.length
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8,
                          radius1=r_base, radius2=r_base * 0.10, depth=ln)
    for v in bm.verts:
        v.co.z += ln * 0.5
        v.co.y *= 0.58
        t = v.co.z / max(ln, 1e-4)
        v.co.y += math.sin(t * math.pi) * r_base * 0.42
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj.location = Vector(p_base)
    obj.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    return obj


def extract_seamless_garment(base_obj, arm_obj, name, mat, face_filter_fn, inflate=0.014,
                             thickness=0.009, stripe_uv=False, clamp_z_min=None, clamp_z_max=None):
    """Duplicate selected faces of base mesh, WELD glTF split UV seams FIRST (zero black slits!),
    smooth boundary hems, solidify BEFORE Armature, and re-bind cleanly via DATA_TRANSFER weights!"""
    shell = base_obj.copy()
    shell.data = base_obj.data.copy()
    shell.name = name
    bpy.context.scene.collection.objects.link(shell)

    # Remove existing modifiers & vertex groups (we'll transfer clean weights after welding+solidify!)
    shell.modifiers.clear()
    shell.vertex_groups.clear()
    shell.parent = None
    shell.data.materials.clear()
    shell.data.materials.append(mat)

    bm = bmesh.new()
    bm.from_mesh(shell.data)
    # CRITICAL: Weld glTF UV-split vertices FIRST so mesh is 100% seamless with zero cracks!
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.004)
    bm.faces.ensure_lookup_table()

    keep = {f for f in bm.faces if face_filter_fn(f.calc_center_median(), f.normal)}
    del_faces = [f for f in bm.faces if f not in keep]
    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")

    # Gently smooth boundary hem verts so cuffs/hems are crisp & tailored (no jagged sawtooth!)
    b_verts = [v for v in bm.verts if v.is_boundary]
    if b_verts:
        bmesh.ops.smooth_vert(bm, verts=b_verts, factor=0.55, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        for v in b_verts:
            if clamp_z_min is not None and abs(v.co.z - clamp_z_min) < 0.055:
                v.co.z = clamp_z_min
            if clamp_z_max is not None and abs(v.co.z - clamp_z_max) < 0.055:
                v.co.z = clamp_z_max

    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * inflate

    if stripe_uv:
        uv_l = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for lp in f.loops:
                co = lp.vert.co
                lp[uv_l].uv = (co.x * 2.2 + 0.5, co.z * 2.6)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(shell.data)
    bm.free()
    for p in shell.data.polygons:
        p.use_smooth = True

    if thickness > 0.0:
        sol = shell.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = thickness
        sol.offset = 1.0
        sol.use_even_offset = True
        bpy.ops.object.select_all(action="DESELECT")
        shell.select_set(True)
        bpy.context.view_layer.objects.active = shell
        bpy.ops.object.modifier_apply(modifier="Solidify")

    # Transfer clean smooth vertex weights from the base mesh onto the welded+solidified garment!
    shell.parent = arm_obj
    dt = shell.modifiers.new("WeightTransfer", "DATA_TRANSFER")
    dt.object = base_obj
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"

    bpy.ops.object.select_all(action="DESELECT")
    shell.select_set(True)
    bpy.context.view_layer.objects.active = shell
    bpy.ops.object.datalayout_transfer(modifier="WeightTransfer")
    bpy.ops.object.modifier_apply(modifier="WeightTransfer")
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)

    am = shell.modifiers.new("Armature", "ARMATURE")
    am.object = arm_obj
    return shell


def bind_rigid_to_bone(obj, arm_obj, bone_name):
    obj.parent = arm_obj
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")


def setup_front_face_uv(base_obj, head_z_min, head_cz, hrx, hrz, face_mat, skin_mat):
    base_obj.data.materials.clear()
    base_obj.data.materials.append(skin_mat)
    base_obj.data.materials.append(face_mat)

    bm = bmesh.new()
    bm.from_mesh(base_obj.data)
    uv_l = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")

    for f in bm.faces:
        c = f.calc_center_median()
        if c.z >= head_z_min and c.y < -0.02 and f.normal.y < -0.15:
            f.material_index = 1
            for lp in f.loops:
                co = lp.vert.co
                u = 0.5 + (co.x / (hrx * 1.78))
                v = 0.5 + ((co.z - head_cz) / (hrz * 1.78))
                lp[uv_l].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))
        else:
            f.material_index = 0

    bm.to_mesh(base_obj.data)
    bm.free()


def pose_waiting_and_animate(arm_obj, is_kid=True):
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones

    def set_rot(bname, deg_xyz):
        if bname in pb:
            b = pb[bname]
            b.rotation_mode = "XYZ"
            b.rotation_euler = tuple(math.radians(a) for a in deg_xyz)

    if is_kid:
        # Eager cheerful stance waiting at the bus stop!
        set_rot("Spine",      ( 3,  0, -4))
        set_rot("Chest",      ( 2,  0, -5))
        set_rot("Head",       (-4, -3, -14))
        set_rot("UpperArm.L", ( 6,  0, -10))
        set_rot("LowerArm.L", (18,  0,  -8))
        set_rot("UpperArm.R", (-6,  0,   8))
        set_rot("LowerArm.R", (10,  0,   5))
        set_rot("UpperLeg.L", (-3,  0,  -2))
        set_rot("UpperLeg.R", ( 3,  0,   2))
    else:
        # Relaxed friendly adult waiting posture
        set_rot("Spine",      ( 1,  0,  3))
        set_rot("Chest",      ( 1,  0,  4))
        set_rot("Head",       ( 1,  2, -12))
        set_rot("UpperArm.L", (-3,  0, -6))
        set_rot("LowerArm.L", (12,  0, -5))
        set_rot("UpperArm.R", ( 5,  0,  6))
        set_rot("LowerArm.R", (14,  0,  6))
        set_rot("UpperLeg.L", ( 2,  0, -2))
        set_rot("UpperLeg.R", (-2,  0,  2))

    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 90
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    act = bpy.data.actions.new("Idle_Wait")
    arm_obj.animation_data.action = act

    key_bones = ["Spine", "Chest", "Head", "UpperArm.L", "LowerArm.L", "UpperArm.R", "LowerArm.R", "UpperLeg.L", "UpperLeg.R"]
    for bname in key_bones:
        if bname in pb:
            pb[bname].keyframe_insert(data_path="rotation_euler", frame=1)
            pb[bname].keyframe_insert(data_path="rotation_euler", frame=90)

    if "Chest" in pb:
        pb["Chest"].rotation_euler.x -= math.radians(2.5)
        pb["Chest"].keyframe_insert(data_path="rotation_euler", frame=45)
    if "Head" in pb:
        pb["Head"].rotation_euler.z += math.radians(8.0 if is_kid else -6.0)
        pb["Head"].rotation_euler.x += math.radians(2.0)
        pb["Head"].keyframe_insert(data_path="rotation_euler", frame=45)

    sc.frame_set(1)
    bpy.ops.object.mode_set(mode="OBJECT")


# ---------------------------------------------------------------------------
# 2. CHARACTER 1: POKEMON TRAINER KID WAITING FOR THE BUS (ON base_child_male)
# ---------------------------------------------------------------------------

def build_kid_character():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(BASE_DIR, "base_child_male.glb"))

    arm = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"][0]
    base = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    arm.name = "Kid_Armature"
    base.name = "Kid_BaseBody"

    # Match skin linear color EXACTLY to face_kid_512.png (246, 214, 188)!
    m_skin   = make_mat("Kid_Skin",       color=srgb_to_linear((244, 212, 186)), roughness=0.54)
    m_face   = make_mat("Kid_Face",       img_path=os.path.join(OUT_DIR, "face_kid_512.png"), roughness=0.52)
    m_hair   = make_mat("Kid_Hair",       color=srgb_to_linear((68, 44, 30)), roughness=0.66)
    m_cap_r  = make_mat("Kid_CapRed",     color=srgb_to_linear((214, 46, 46)), roughness=0.60)
    m_cap_w  = make_mat("Kid_CapWhite",   color=srgb_to_linear((242, 242, 238)), roughness=0.64)
    m_tee    = make_mat("Kid_StripedTee", img_path=os.path.join(OUT_DIR, "cloth_kid_tee_512.png"), roughness=0.76)
    m_vest   = make_mat("Kid_AmberVest",  color=srgb_to_linear((236, 174, 44)), roughness=0.74)
    m_shorts = make_mat("Kid_NavyShorts", color=srgb_to_linear((48, 66, 98)), roughness=0.80)
    m_pack   = make_mat("Kid_PackRed",    color=srgb_to_linear((198, 48, 44)), roughness=0.58)
    m_pack_c = make_mat("Kid_PackCream",  color=srgb_to_linear((238, 228, 204)), roughness=0.68)
    m_gold   = make_mat("Kid_Brass",      color=srgb_to_linear((224, 184, 68)), roughness=0.35, metallic=0.6)
    m_sock   = make_mat("Kid_Socks",      color=srgb_to_linear((238, 240, 244)), roughness=0.82)
    m_shoe_r = make_mat("Kid_ShoeRed",    color=srgb_to_linear((208, 48, 48)), roughness=0.55)
    m_sole   = make_mat("Kid_SoleWhite",  color=srgb_to_linear((238, 238, 234)), roughness=0.74)

    max_z = max(v.co.z for v in base.data.vertices)
    hrx, hry, hrz = 0.205, 0.195, 0.205
    head_cz = max_z - hrz
    head_z_min = head_cz - hrz * 0.90

    setup_front_face_uv(base, head_z_min, head_cz, hrx, hrz, m_face, m_skin)

    # Seamless 3D Garments (strict X bounds so arms/hands are 100% clean!)
    # 1. Striped Short-Sleeve Trainer Tee (clean short sleeves above elbow!)
    extract_seamless_garment(
        base, arm, "Kid_Tee", m_tee,
        lambda c, n: (0.49 <= c.z <= 0.74) and ((abs(c.x) <= 0.165) or (c.z >= 0.575 and abs(c.x) <= 0.255)),
        inflate=0.011, thickness=0.008, stripe_uv=True, clamp_z_min=0.49
    )
    # 2. Sunny-Amber Open Trainer Vest (torso only, open front V!)
    extract_seamless_garment(
        base, arm, "Kid_Vest", m_vest,
        lambda c, n: (0.48 <= c.z <= 0.74) and (abs(c.x) <= 0.165) and not (c.y < -0.04 and abs(c.x) < 0.056),
        inflate=0.021, thickness=0.010, clamp_z_min=0.48
    )
    # 3. Navy Cargo Shorts (hips + upper thighs ONLY: abs(c.x) <= 0.19 excludes hands completely!)
    extract_seamless_garment(
        base, arm, "Kid_Shorts", m_shorts,
        lambda c, n: (0.24 <= c.z <= 0.51) and (abs(c.x) <= 0.19),
        inflate=0.016, thickness=0.010, clamp_z_min=0.24, clamp_z_max=0.51
    )
    # 4. White Ankle Socks (legs only!)
    extract_seamless_garment(
        base, arm, "Kid_Socks", m_sock,
        lambda c, n: (0.06 <= c.z <= 0.155) and (abs(c.x) <= 0.19),
        inflate=0.006, thickness=0.004, clamp_z_max=0.155
    )
    # 5. Chunky Red & White Pokemon Trainer Sneakers!
    extract_seamless_garment(
        base, arm, "Kid_Shoes_Upper", m_shoe_r,
        lambda c, n: (0.022 <= c.z <= 0.095) and (abs(c.x) <= 0.19),
        inflate=0.014, thickness=0.008
    )
    extract_seamless_garment(
        base, arm, "Kid_Shoes_Sole", m_sole,
        lambda c, n: (c.z <= 0.032) and (abs(c.x) <= 0.19),
        inflate=0.017, thickness=0.006
    )

    # 6. Front-Open Anime Hair Cap + Spiky Bangs ABOVE the Eyebrows!
    hair_back = make_hair_cap("Kid_HairCap", (0, 0.008, head_cz + 0.004),
                              (hrx * 1.07, hry * 1.08, hrz * 1.05), m_hair, face_cut_z=0.38, back_cut_z=-0.46)
    bind_rigid_to_bone(hair_back, arm, "Head")

    # Bangs sit cleanly ABOVE eyebrow line (head_cz + 0.055..0.11) so expressive anime eyes are 100% visible!
    bangs = [
        ((-0.11, -hry * 0.80, head_cz + 0.11), (-0.14, -hry * 1.02, head_cz + 0.055), 0.036),
        ((-0.05, -hry * 0.90, head_cz + 0.12), (-0.07, -hry * 1.08, head_cz + 0.068), 0.034),
        (( 0.01, -hry * 0.92, head_cz + 0.12), ( 0.02, -hry * 1.10, head_cz + 0.072), 0.034),
        (( 0.08, -hry * 0.86, head_cz + 0.11), ( 0.11, -hry * 1.05, head_cz + 0.060), 0.036),
        # Cute sideburns framing cheeks + back hair tufts
        ((-hrx * 0.94, -0.02, head_cz + 0.03), (-hrx * 1.06, -0.03, head_cz - 0.07), 0.040),
        (( hrx * 0.94, -0.02, head_cz + 0.03), ( hrx * 1.06, -0.03, head_cz - 0.07), 0.040),
        ((-0.08,  hry * 0.86, head_cz - 0.05), (-0.11,  hry * 1.08, head_cz - 0.14), 0.044),
        (( 0.08,  hry * 0.86, head_cz - 0.05), ( 0.11,  hry * 1.08, head_cz - 0.14), 0.044),
        (( 0.00,  hry * 0.90, head_cz - 0.06), ( 0.00,  hry * 1.12, head_cz - 0.15), 0.046),
    ]
    for i, (pb, pt, r) in enumerate(bangs):
        t_obj = make_hair_tuft(f"Kid_HairTuft_{i}", pb, pt, r, m_hair)
        bind_rigid_to_bone(t_obj, arm, "Head")

    # 7. Snug Iconic Red & White Pokemon Trainer Cap + Curved Visor!
    cap_rot = (math.radians(-6), 0.0, 0.0)
    cap_dome = make_cap_shell("Kid_CapDome", (0, 0.008, head_cz + 0.028),
                              (hrx * 1.13, hry * 1.14, hrz * 1.02), m_cap_r, z_cut=0.14, rot=cap_rot)
    cap_white = make_cap_shell("Kid_CapWhitePanel", (0, 0.002, head_cz + 0.030),
                               (hrx * 1.145, hry * 1.155, hrz * 1.03), m_cap_w, z_cut=0.16, rot=cap_rot, front_only=True)
    cap_visor = make_curved_visor("Kid_CapVisor", (0, -hry * 1.04, head_cz + 0.082),
                                  hrx * 1.65, 0.135, m_cap_r, rot=(math.radians(4), 0, 0))
    cap_btn = make_cap_shell("Kid_CapBtn", (0, 0.015, head_cz + hrz * 1.04), (0.026, 0.026, 0.018), m_cap_w, z_cut=-0.5)
    for co in (cap_dome, cap_white, cap_visor, cap_btn):
        bind_rigid_to_bone(co, arm, "Head")

    # 8. Japanese/Pokemon Red & Cream Trainer Backpack (bound to Chest!)
    pack_body = make_bevel_box("Kid_Backpack", (0, 0.175, 0.605), (0.23, 0.135, 0.26), m_pack, bevel=0.032)
    pack_flap = make_bevel_box("Kid_PackFlap", (0, 0.225, 0.665), (0.21, 0.055, 0.12), m_pack_c, bevel=0.018)
    pack_pock = make_bevel_box("Kid_PackPock", (0, 0.235, 0.545), (0.18, 0.048, 0.10), m_pack_c, bevel=0.014)
    pack_bkl  = make_bevel_box("Kid_PackBuckle", (0, 0.258, 0.615), (0.042, 0.020, 0.038), m_gold, bevel=0.004)
    for po in (pack_body, pack_flap, pack_pock, pack_bkl):
        bind_rigid_to_bone(po, arm, "Chest")
    for sgn in (-1, 1):
        st = make_bevel_box(f"Kid_PackStrap_{sgn}", (sgn * 0.105, 0.065, 0.62), (0.032, 0.18, 0.22), m_pack, bevel=0.006)
        bind_rigid_to_bone(st, arm, "Chest")

    pose_waiting_and_animate(arm, is_kid=True)

    bpy.ops.object.select_all(action="SELECT")
    glb_out = os.path.join(OUT_DIR, "char_kid_bus_wait.glb")
    bpy.ops.export_scene.gltf(filepath=glb_out, export_format="GLB", export_animations=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "char_kid_bus_wait.blend"))
    print(f"Exported {glb_out} ({os.path.getsize(glb_out)/1024:.1f} KB)")


# ---------------------------------------------------------------------------
# 3. CHARACTER 2: URBAN POKEMON ADULT WAITING FOR THE BUS (ON base_adult_male)
# ---------------------------------------------------------------------------

def build_adult_character():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(BASE_DIR, "base_adult_male.glb"))

    arm = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"][0]
    base = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    arm.name = "Adult_Armature"
    base.name = "Adult_BaseBody"

    # Match skin linear color EXACTLY to face_adult_512.png (238, 202, 174)!
    m_skin   = make_mat("Adult_Skin",       color=srgb_to_linear((236, 200, 172)), roughness=0.56)
    m_face   = make_mat("Adult_Face",       img_path=os.path.join(OUT_DIR, "face_adult_512.png"), roughness=0.54)
    m_hair   = make_mat("Adult_Hair",       color=srgb_to_linear((44, 52, 68)), roughness=0.62)
    m_shirt  = make_mat("Adult_CreamShirt", color=srgb_to_linear((238, 234, 222)), roughness=0.76)
    m_tie    = make_mat("Adult_NavyTie",    color=srgb_to_linear((38, 66, 114)), roughness=0.68)
    m_jacket = make_mat("Adult_Jacket",     img_path=os.path.join(OUT_DIR, "cloth_adult_jacket_512.png"), roughness=0.78)
    m_pants  = make_mat("Adult_Chinos",     color=srgb_to_linear((52, 60, 74)), roughness=0.82)
    m_leath  = make_mat("Adult_Leather",    color=srgb_to_linear((122, 74, 42)), roughness=0.55)
    m_leath2 = make_mat("Adult_LeatherDk",  color=srgb_to_linear((78, 46, 26)), roughness=0.52)
    m_gold   = make_mat("Adult_Brass",      color=srgb_to_linear((216, 180, 74)), roughness=0.35, metallic=0.65)
    m_sole   = make_mat("Adult_ShoeSole",   color=srgb_to_linear((226, 222, 210)), roughness=0.76)

    max_z = max(v.co.z for v in base.data.vertices)
    hrx, hry, hrz = 0.172, 0.168, 0.188
    head_cz = max_z - hrz
    head_z_min = head_cz - hrz * 0.90

    setup_front_face_uv(base, head_z_min, head_cz, hrx, hrz, m_face, m_skin)

    # Seamless 3D Garments (welded seams + clean straight hems!)
    # 1. Cream Inner Shirt
    extract_seamless_garment(
        base, arm, "Adult_InnerShirt", m_shirt,
        lambda c, n: (0.93 <= c.z <= 1.43) and (abs(c.x) <= 0.24),
        inflate=0.008, thickness=0.006, clamp_z_min=0.93
    )
    # 2. Olive-Teal Casual Japanese Field Jacket (open front V + clean sleeves down to forearms!)
    extract_seamless_garment(
        base, arm, "Adult_Jacket", m_jacket,
        lambda c, n: (
            (0.90 <= c.z <= 1.42) and
            not (c.y < -0.05 and abs(c.x) < 0.068) and
            (c.z >= 0.98 or abs(c.x) <= 0.25)
        ),
        inflate=0.019, thickness=0.011, clamp_z_min=0.90
    )
    # 3. Tailored Dark-Charcoal Chinos (strict abs(c.x) <= 0.24 so hands stay bare!)
    extract_seamless_garment(
        base, arm, "Adult_Pants", m_pants,
        lambda c, n: (0.11 <= c.z <= 0.96) and (abs(c.x) <= 0.24),
        inflate=0.014, thickness=0.009, clamp_z_min=0.11, clamp_z_max=0.96
    )
    # 4. Brown & Cream Urban Walking Shoes
    extract_seamless_garment(
        base, arm, "Adult_Shoes_Upper", m_leath,
        lambda c, n: (0.025 <= c.z <= 0.125) and (abs(c.x) <= 0.24),
        inflate=0.014, thickness=0.008
    )
    extract_seamless_garment(
        base, arm, "Adult_Shoes_Sole", m_sole,
        lambda c, n: (c.z <= 0.036) and (abs(c.x) <= 0.24),
        inflate=0.018, thickness=0.006
    )

    # 5. Navy Tie, Leather Belt & Crossbody Messenger Satchel
    tie_knot = make_bevel_box("Adult_TieKnot", (0, -0.145, 1.35), (0.048, 0.032, 0.048), m_tie, bevel=0.008)
    tie_body = make_bevel_box("Adult_TieBody", (0, -0.152, 1.18), (0.056, 0.020, 0.30),  m_tie, rot=(math.radians(3), 0, 0), bevel=0.006)
    for to in (tie_knot, tie_body):
        bind_rigid_to_bone(to, arm, "Chest")

    belt = make_bevel_box("Adult_Belt", (0, 0.002, 0.95), (0.37, 0.27, 0.046), m_leath2, bevel=0.012)
    bkl  = make_bevel_box("Adult_BeltBuckle", (0, -0.142, 0.95), (0.058, 0.022, 0.054), m_gold, bevel=0.004)
    bind_rigid_to_bone(belt, arm, "Hips")
    bind_rigid_to_bone(bkl,  arm, "Hips")

    strap = make_bevel_box("Adult_SatchelStrap", (0.02, 0.0, 1.14), (0.046, 0.34, 0.56),
                           m_leath2, rot=(0.0, math.radians(-38), 0.0), bevel=0.008)
    bind_rigid_to_bone(strap, arm, "Chest")
    bag      = make_bevel_box("Adult_SatchelBag",   (0.245, 0.04, 0.84), (0.11, 0.27, 0.23), m_leath,  rot=(0, math.radians(8), 0), bevel=0.022)
    bag_flap = make_bevel_box("Adult_SatchelFlap",  (0.275, 0.04, 0.89), (0.075, 0.26, 0.12), m_leath2, rot=(0, math.radians(8), 0), bevel=0.016)
    bag_clsp = make_bevel_box("Adult_SatchelClasp", (0.305, 0.04, 0.83), (0.020, 0.044, 0.036), m_gold, bevel=0.004)
    for bo in (bag, bag_flap, bag_clsp):
        bind_rigid_to_bone(bo, arm, "Hips")

    # 6. Front-Open Layered Navy-Charcoal Japanese Anime Hair (eyes & eyebrows 100% clear!)
    hair_crown = make_hair_cap("Adult_HairCrown", (0, 0.012, head_cz + 0.010),
                               (hrx * 1.10, hry * 1.12, hrz * 1.07), m_hair, face_cut_z=0.36, back_cut_z=-0.48)
    bind_rigid_to_bone(hair_crown, arm, "Head")

    # Swept layered bangs stopping cleanly ABOVE his eyebrows!
    adult_tufts = [
        ((-0.10, -hry * 0.72, head_cz + 0.13), (-0.14, -hry * 0.98, head_cz + 0.045), 0.040),
        ((-0.04, -hry * 0.80, head_cz + 0.14), (-0.08, -hry * 1.05, head_cz + 0.060), 0.042),
        (( 0.02, -hry * 0.82, head_cz + 0.14), (-0.01, -hry * 1.06, head_cz + 0.064), 0.042),
        (( 0.07, -hry * 0.78, head_cz + 0.13), ( 0.06, -hry * 1.03, head_cz + 0.056), 0.040),
        (( 0.11, -hry * 0.68, head_cz + 0.11), ( 0.14, -hry * 0.94, head_cz + 0.038), 0.038),
        # Neat sideburns & sculpted back nape
        ((-hrx * 0.95, -0.02, head_cz + 0.03), (-hrx * 1.07, -0.04, head_cz - 0.09), 0.038),
        (( hrx * 0.95, -0.02, head_cz + 0.03), ( hrx * 1.07, -0.04, head_cz - 0.09), 0.038),
        ((-0.06,  hry * 0.86, head_cz - 0.04), (-0.08,  hry * 1.06, head_cz - 0.14), 0.044),
        (( 0.00,  hry * 0.90, head_cz - 0.05), ( 0.00,  hry * 1.10, head_cz - 0.15), 0.046),
        (( 0.06,  hry * 0.86, head_cz - 0.04), ( 0.08,  hry * 1.06, head_cz - 0.14), 0.044),
    ]
    for i, (pb, pt, r) in enumerate(adult_tufts):
        t_obj = make_hair_tuft(f"Adult_HairTuft_{i}", pb, pt, r, m_hair)
        bind_rigid_to_bone(t_obj, arm, "Head")

    pose_waiting_and_animate(arm, is_kid=False)

    bpy.ops.object.select_all(action="SELECT")
    glb_out = os.path.join(OUT_DIR, "char_adult_bus_wait.glb")
    bpy.ops.export_scene.gltf(filepath=glb_out, export_format="GLB", export_animations=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "char_adult_bus_wait.blend"))
    print(f"Exported {glb_out} ({os.path.getsize(glb_out)/1024:.1f} KB)")


# ---------------------------------------------------------------------------
# 4. STUDIO CLOSE-UP + ON-LOCATION BUS STOP WAITING RENDERS!
# ---------------------------------------------------------------------------

def render_showcases():
    kid_glb   = os.path.join(OUT_DIR, "char_kid_bus_wait.glb")
    adult_glb = os.path.join(OUT_DIR, "char_adult_bus_wait.glb")

    # --- A. STUDIO CLOSE-UP ---
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    for fname, loc, rz in [(adult_glb, (-0.48, 0.0, 0.0), 0.10), (kid_glb, (0.46, -0.04, 0.0), -0.12)]:
        before = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=fname)
        for o in sc.objects:
            if o not in before and o.parent is None:
                o.location = loc
                o.rotation_euler = (0, 0, rz)
    sc.frame_set(1)

    w = bpy.data.worlds.new("CharStudio")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.42, 0.48, 0.56, 1.0)
    w.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.65

    fl_m = bpy.data.meshes.new("FlM")
    fl_o = bpy.data.objects.new("Fl", fl_m)
    sc.collection.objects.link(fl_o)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=20.0)
    bm.to_mesh(fl_m); bm.free()
    fl_o.data.materials.append(make_mat("StudioFloor", color=(0.66, 0.69, 0.73), roughness=0.72))

    def add_area(name, loc, target, energy, size, col=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy, ld.size, ld.color = energy, size, col
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)

    add_area("Key",  (-3.2, -4.0, 3.6), (0, 0, 0.9), 340, 2.8, (1.0, 0.97, 0.92))
    add_area("Fill", ( 3.8, -3.2, 2.2), (0, 0, 0.9), 115, 3.8, (0.86, 0.92, 1.0))
    add_area("Rim",  ( 0.0,  4.0, 3.2), (0, 0, 0.9), 260, 4.0, (1.0, 0.98, 0.94))

    cd = bpy.data.cameras.new("CamCharStudio")
    cd.lens = 52.0
    co = bpy.data.objects.new("CamCharStudio", cd)
    co.location = Vector((0.0, -4.4, 1.10))
    co.rotation_euler = (Vector((0.0, 0.0, 0.88)) - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(co)
    sc.camera = co

    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 1200
    sc.render.resolution_y = 800
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = os.path.join(RENDER_DIR, "render_bus_chars_studio.png")
    bpy.ops.render.render(write_still=True)

    # --- B. ON-LOCATION AT SAKAE-MACHI BUS STOP (BOTH CLEARLY FRAMED WITH ARRIVING BUS!) ---
    if os.path.exists(STREET_GLB):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        bpy.ops.import_scene.gltf(filepath=STREET_GLB)

        # Place Adult & Kid right beside the waiting bench & 市バス 栄 sign, clearly visible next to bus!
        for fname, loc, rz in [
            (adult_glb, (-5.15, 4.45, 0.18), math.radians(-24)),
            (kid_glb,   (-4.05, 4.30, 0.18), math.radians(-30)),
        ]:
            before = set(sc.objects)
            bpy.ops.import_scene.gltf(filepath=fname)
            for o in sc.objects:
                if o not in before and o.parent is None:
                    o.location = loc
                    o.rotation_euler = (0, 0, rz)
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

        cd = bpy.data.cameras.new("CamWaitBus")
        cd.lens = 36.0
        co = bpy.data.objects.new("CamWaitBus", cd)
        co.location = Vector((-8.2, -2.5, 1.85))
        co.rotation_euler = (Vector((-2.6, 3.8, 1.15)) - co.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(co)
        sc.camera = co

        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = 44
        sc.cycles.use_denoising = True
        sc.render.resolution_x = 1280
        sc.render.resolution_y = 720
        sc.view_settings.view_transform = "AgX"
        sc.render.filepath = os.path.join(RENDER_DIR, "render_bus_chars_waiting.png")
        bpy.ops.render.render(write_still=True)


build_kid_character()
build_adult_character()
render_showcases()
print("Done v2! Seamless Pokemon 3DS bus-waiting characters built & rendered.")
