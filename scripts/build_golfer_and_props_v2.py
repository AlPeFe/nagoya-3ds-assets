#!/usr/bin/env python3
"""
Shibuya Street Golfer — Polished Rigged Golfer (w/ 4-Pose Animation QA) & Clean PS2 Props
=========================================================================================
Fixes golfer anatomy/posture/swing plane with exact right-handed golf biomechanics:
  - Target direction: +X (Blender) -> +X (Godot), Ball at (0, -0.58, 0.04) directly in front!
  - Balanced athletic golf posture (20 deg hip hinge, relaxed knees, eyes cleanly on ball!)
  - Sculpted titanium Driver aligned cleanly into BOTH hands at address, touching ground behind ball!
  - 5 NLA skeletal actions: Golf_Address, Golf_Backswing, Golf_Swing, Golf_Putt, Golf_Celebrate
  - Also builds sleek PS2 Street Golfer Aim Chevrons (compact translucent arrow markers!),
    Tournament Sky Blimp (golf_blimp.glb), Clean Green Pad, Tee Mat & Sponsor Barricades!
  - Renders 4-pose Golfer Animation QA strip: renders/render_golfer_animations_qa.png!
"""

import math
import os
import sys
import numpy as np

IN_BLENDER = False
try:
    import bmesh
    import bpy
    from mathutils import Vector, Euler, Matrix
    IN_BLENDER = True
except ImportError:
    from PIL import Image, ImageDraw, ImageFont

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT_DIR = os.path.join(REPO, "assets", "street_golf")
TEX_DIR = os.path.join(OUT_DIR, "textures")
REND_DIR = os.path.join(REPO, "renders")
ADULT_TEX = os.path.join(REPO, "assets", "npc_nagoya_adult_psx3ds", "textures")
HDRI_DAY = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures", "sky_nagoya_day_sunflowers_2k.hdr")

os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(REND_DIR, exist_ok=True)


def _load_font(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def generate_blimp_texture():
    im = Image.new("RGB", (512, 256), (222, 42, 36))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 76, 512, 180], fill=(244, 246, 242))
    dr.rectangle([0, 70, 512, 78], fill=(240, 188, 32))
    dr.rectangle([0, 178, 512, 186], fill=(240, 188, 32))
    dr.text((78, 96), "STREET GOLFER", fill=(24, 34, 48), font=_load_font(44))
    im.save(os.path.join(TEX_DIR, "golf_blimp_skin.png"))


if not IN_BLENDER:
    generate_blimp_texture()
    print("Generated blimp texture.")
    sys.exit(0)

SCRIPTS_DIR = os.path.join(REPO, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import nagoya_arch_kit as K
import build_psx3ds_adult_npc as base
import build_psx3ds_new_cast as cast


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def srgb(r, g, b):
    return (r ** 2.2, g ** 2.2, b ** 2.2)


def T(fn):
    return os.path.join(TEX_DIR, fn)


def export_glb(filepath):
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_animations=True,
        export_nla_strips=True,
        export_def_bones=True,
        export_apply=False,
    )
    print(f"Exported: {filepath} ({os.path.getsize(filepath) // 1024} KB)")


def make_mat(name, img=None, color=(0.5, 0.5, 0.5), rough=0.72, metal=0.0, emit_img=None, emit_col=None, emit_str=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if img and os.path.exists(img):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(img, check_existing=True)
        tex.image.pack()
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    if emit_str > 0.0:
        if emit_img and os.path.exists(emit_img):
            etex = nt.nodes.new("ShaderNodeTexImage")
            etex.image = bpy.data.images.load(emit_img, check_existing=True)
            etex.image.pack()
            nt.links.new(etex.outputs["Color"], bsdf.inputs["Emission Color"])
        elif emit_col is not None:
            bsdf.inputs["Emission Color"].default_value = (emit_col[0], emit_col[1], emit_col[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return mat


# --- 1. SLEEK PS2 STREET GOLFER AIM CHEVRON (COMPACT TRIANGLE MARKER) ---
def build_sleek_aim_chevron():
    clear_scene()
    col = bpy.context.scene.collection
    m_chev = make_mat("Golf_AimChevron", color=srgb(1.0, 0.22, 0.42), rough=0.28, emit_col=srgb(1.0, 0.20, 0.44), emit_str=1.15)
    bm = bmesh.new()
    # Sleek, flat vertical down-pointing chevron triangle (like sg_390.jpg!)
    v_tip = bm.verts.new((0.0, 0.0, -0.26))
    v0 = bm.verts.new((-0.22, -0.025, 0.16))
    v1 = bm.verts.new(( 0.22, -0.025, 0.16))
    v2 = bm.verts.new(( 0.22,  0.025, 0.16))
    v3 = bm.verts.new((-0.22,  0.025, 0.16))
    bm.faces.new((v0, v1, v2, v3))
    bm.faces.new((v0, v_tip, v1))
    bm.faces.new((v1, v_tip, v2))
    bm.faces.new((v2, v_tip, v3))
    bm.faces.new((v3, v_tip, v0))
    mesh = bpy.data.meshes.new("AimChevron")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("AimChevron", mesh)
    col.objects.link(obj)
    obj.data.materials.append(m_chev)
    export_glb(os.path.join(OUT_DIR, "golf_aim_chevron.glb"))


# --- 2. ICONIC PS2 STREET GOLFER FLOATING TOKYO SKY BLIMP (sg_300.jpg!) ---
def build_sky_blimp():
    clear_scene()
    col = bpy.context.scene.collection
    m_body = make_mat("Golf_BlimpBody", img=T("golf_blimp_skin.png"), rough=0.45, emit_img=T("golf_blimp_skin.png"), emit_str=0.35)
    m_fin  = make_mat("Golf_BlimpFin", color=srgb(0.86, 0.18, 0.16), rough=0.48)
    m_gon  = make_mat("Golf_BlimpGondola", color=srgb(0.18, 0.22, 0.26), rough=0.42, metal=0.35)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
    bmesh.ops.scale(bm, vec=(9.5, 3.2, 3.2), verts=bm.verts)
    mesh = bpy.data.meshes.new("Blimp_Hull")
    bm.to_mesh(mesh)
    bm.free()
    uvl = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            u = (co.x + 9.5) / 19.0
            v = (co.z + 3.2) / 6.4
            uvl.data[li].uv = (u, v)
    hull = bpy.data.objects.new("Blimp_Hull", mesh)
    col.objects.link(hull)
    hull.data.materials.append(m_body)
    for p in hull.data.polygons:
        p.use_smooth = True

    # 4 tail fins & cabin gondola
    K.make_arch_box("Blimp_FinTop", (-7.6, 0.0,  2.2), (3.4, 0.14, 2.2), m_fin, col, vcol_ao=False)
    K.make_arch_box("Blimp_FinBot", (-7.6, 0.0, -2.2), (3.4, 0.14, 2.2), m_fin, col, vcol_ao=False)
    K.make_arch_box("Blimp_FinL",   (-7.6,  2.2, 0.0), (3.4, 2.2, 0.14), m_fin, col, vcol_ao=False)
    K.make_arch_box("Blimp_FinR",   (-7.6, -2.2, 0.0), (3.4, 2.2, 0.14), m_fin, col, vcol_ao=False)
    K.make_arch_box("Blimp_Cabin",  ( 0.8, 0.0, -3.5), (3.8, 1.3, 1.15), m_gon, col, bevel=0.14, vcol_ao=False)
    export_glb(os.path.join(OUT_DIR, "golf_blimp.glb"))


# --- 3. POLISHED RIGGED SHIBUYA STREET GOLFER HERO + 5 REALISTIC GOLF SWING ANIMATIONS ---
def build_club_at_rest_hand(hand_wrist_pos, col):
    """
    Build sculpted titanium Driver oriented in the EXACT rest-pose right hand so that when
    Arm_R reaches forward-center at Golf_Address, the shaft angles cleanly down to the ball
    at (0, -0.58, 0.04) with the clubhead flat on the ground facing +X (target)!
    """
    m_grip  = make_mat("Golf_ClubGrip",  color=srgb(0.10, 0.11, 0.13), rough=0.82)
    m_shaft = make_mat("Golf_ClubShaft", color=srgb(0.24, 0.74, 0.46), rough=0.28, metal=0.55)
    m_head  = make_mat("Golf_ClubHead",  color=srgb(0.78, 0.82, 0.86), rough=0.22, metal=0.85)
    m_face  = make_mat("Golf_ClubFace",  color=srgb(0.16, 0.18, 0.22), rough=0.35, metal=0.75)

    # Rest-pose hand_wrist_pos is around (-0.39, -0.015, 0.77).
    # Note: In rest pose, Right arm points down & slightly outward (-X, -Z).
    # Orient the club extending forward (-Y) & downward (-Z) from the palm center!
    # Club shaft vector in rest pose: slightly outward (-X) so when Arm_R adducts inward -34 deg at Address,
    # the shaft drops STRAIGHT down to (0.0, -0.54, 0.04) directly behind the golf ball!
    p0 = Vector((hand_wrist_pos.x - 0.01, hand_wrist_pos.y - 0.03, hand_wrist_pos.z - 0.05))
    axis = Vector((-0.34, -0.34, -0.876)).normalized()
    p_top  = p0 - axis * 0.05
    p_grip = p0 + axis * 0.24
    p_tip  = p0 + axis * 0.94

    objs = [
        K.make_tube("Golfer_Driver_Grip",  tuple(p_top),  tuple(p_grip), 0.016, m_grip,  col, segs=8),
        K.make_tube("Golfer_Driver_Shaft", tuple(p_grip), tuple(p_tip),  0.008, m_shaft, col, segs=8),
        K.make_cyl("Golfer_Driver_Hosel",  tuple(p_tip),  0.015, 0.055, m_head, col, segs=8),
        K.make_arch_box("Golfer_Driver_Head", (p_tip.x - 0.025, p_tip.y - 0.035, p_tip.z - 0.015),
                        (0.088, 0.125, 0.052), m_head, col, bevel=0.015, vcol_ao=False),
        K.make_arch_box("Golfer_Driver_Face", (p_tip.x + 0.022, p_tip.y - 0.035, p_tip.z - 0.015),
                        (0.014, 0.105, 0.042), m_face, col, vcol_ao=False),
    ]
    return objs


def _set_world_bone_deg(arm_obj, bn, deg_xyz):
    pb = arm_obj.pose.bones.get(bn)
    if not pb:
        return
    w_rot = Euler(tuple(math.radians(a) for a in deg_xyz), "XYZ").to_matrix()
    rm = pb.bone.matrix_local.to_3x3()
    pb.rotation_euler = (rm.inverted() @ w_rot @ rm).to_euler("XYZ")


def _bake_golf_action(arm_obj, anim_name, keyframes):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"

    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    act = bpy.data.actions.new(name=anim_name)
    arm_obj.animation_data.action = act

    all_bones = [
        "Hips", "Spine", "Chest", "Head",
        "UpperArm_L", "Forearm_L", "Hand_L",
        "UpperArm_R", "Forearm_R", "Hand_R",
        "Thigh_L", "Shin_L", "Foot_L",
        "Thigh_R", "Shin_R", "Foot_R",
    ]
    for fr, hip_loc, pmap in keyframes:
        bpy.context.scene.frame_set(fr)
        for bn in all_bones:
            _set_world_bone_deg(arm_obj, bn, pmap.get(bn, (0.0, 0.0, 0.0)))
            pb = arm_obj.pose.bones.get(bn)
            if pb:
                pb.keyframe_insert(data_path="rotation_euler", frame=fr)
        pb_h = arm_obj.pose.bones.get("Hips")
        if pb_h:
            pb_h.location = hip_loc
            pb_h.keyframe_insert(data_path="location", frame=fr)

    track = arm_obj.animation_data.nla_tracks.new()
    track.name = anim_name
    strip = track.strips.new(anim_name, keyframes[0][0], act)
    strip.name = anim_name
    arm_obj.animation_data.action = None
    bpy.ops.object.mode_set(mode="OBJECT")


def build_golfer_and_qa():
    clear_scene()
    col = bpy.context.scene.collection

    spec = {
        "h": 1.62, "head_rx": 0.106, "head_ry": 0.121, "head_rz": 0.138, "z_head": 1.428,
        "neck_r": 0.043, "z_shoulder": 1.250, "z_chest": 1.124, "z_waist": 0.946,
        "z_hip": 0.815, "z_crotch": 0.748, "z_knee": 0.428, "z_ankle": 0.086,
        "shoulder_w": 0.366, "chest_w": 0.314, "waist_w": 0.258, "hip_w": 0.300,
        "chest_d": 0.196, "waist_d": 0.174, "hip_d": 0.196,
        "shoulder_x": 0.160, "arm_len": 0.486, "arm_r": 0.041, "hand_len": 0.142,
        "leg_x": 0.086, "thigh_r": 0.068, "knee_r": 0.052, "calf_r": 0.054, "ankle_r": 0.038,
        "shoe_len": 0.244, "shoe_w": 0.094, "shoe_h": 0.076,
    }

    m_face  = base.make_psx_mat("PSX3DS_Golfer_Face",   image_path=os.path.join(ADULT_TEX, "tex_adult_face_512.png"), roughness=0.68, specular=0.16)
    m_skin  = base.make_psx_mat("PSX3DS_Golfer_Skin",   image_path=os.path.join(ADULT_TEX, "tex_adult_skin_256.png"), roughness=0.70, specular=0.16)
    m_glove = base.make_psx_mat("PSX3DS_Golfer_Glove",  color=base.srgb(242, 244, 240), roughness=0.72, specular=0.12)
    m_hair  = base.make_psx_mat("PSX3DS_Golfer_Hair",   image_path=T("golfer_hair.png"), roughness=0.54, specular=0.24)
    cast._set_repeat(m_hair)
    m_front = base.make_psx_mat("PSX3DS_Golfer_Front",  image_path=T("golfer_front.png"), roughness=0.82, specular=0.10)
    m_back  = base.make_psx_mat("PSX3DS_Golfer_Back",   image_path=T("golfer_back.png"), roughness=0.82, specular=0.10)
    m_slv   = base.make_psx_mat("PSX3DS_Golfer_Sleeve", image_path=T("golfer_sleeve.png"), roughness=0.82, specular=0.10)
    m_cuff  = base.make_psx_mat("PSX3DS_Golfer_Cuff",   color=base.srgb(236, 240, 236), roughness=0.80, specular=0.10)
    m_pants = base.make_psx_mat("PSX3DS_Golfer_Pants",  image_path=T("golfer_pants.png"), roughness=0.86, specular=0.08)
    m_shoe  = base.make_psx_mat("PSX3DS_Golfer_Shoe",   color=base.srgb(234, 238, 234), roughness=0.45, specular=0.25)
    m_sole  = base.make_psx_mat("PSX3DS_Golfer_Sole",   color=base.srgb(28, 92, 58), roughness=0.80, specular=0.10)
    m_cap   = base.make_psx_mat("PSX3DS_Golfer_Cap",    color=base.srgb(28, 94, 62), roughness=0.74, specular=0.12)
    m_brim  = base.make_psx_mat("PSX3DS_Golfer_Brim",   color=base.srgb(26, 30, 36), roughness=0.72, specular=0.14)

    hd = base.build_anatomical_psx3ds_head("Golfer", spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                                           m_face, m_skin, m_hair, collection=col)
    visor_band = K.make_cyl("Golfer_VisorBand", (0, 0.005, spec["z_head"] + 0.068), 0.114, 0.048, m_cap, col, segs=16)
    visor_brim = K.make_arch_box("Golfer_VisorBrim", (0, -0.118, spec["z_head"] + 0.052), (0.175, 0.115, 0.016), m_brim, col, rot=(0.12, 0, 0), bevel=0.006, vcol_ao=False)

    neck, torso = base.build_psx3ds_torso_and_neck("Golfer", spec, m_skin, m_front, m_back, collection=col)
    if torso.data.uv_layers.active:
        for loop in torso.data.uv_layers.active.data:
            loop.uv.y = min(0.89, loop.uv.y * 0.93)
    arm_l = base.build_psx3ds_arm_and_hand("Golfer",  1.0, spec, m_slv, m_cuff, m_glove, collection=col)
    arm_r = base.build_psx3ds_arm_and_hand("Golfer", -1.0, spec, m_slv, m_cuff, m_skin,  collection=col)
    legs  = base.build_psx3ds_legs_and_shoes("Golfer", spec, m_pants, m_shoe, m_sole, collection=col)
    club_objs = build_club_at_rest_hand(arm_r["joints"]["wrist"], col)

    rigids = ([(hd["head"], "Head"), (visor_band, "Head"), (visor_brim, "Head")]
              + [(o, "Head") for o in hd["ears"] + hd["hair"]]
              + [(co, "Hand_R") for co in club_objs])
    skinned = ([neck, torso]
               + [arm_l["sleeve"], arm_l["cuff"], arm_l["hand"]]
               + [arm_r["sleeve"], arm_r["cuff"], arm_r["hand"]]
               + legs)
    arm_obj = base.build_and_bind_rig("Golfer", spec, arm_l["joints"], arm_r["joints"], skinned, rigids, collection=col)

    # IMPORTANT BLENDER WORLD-ROTATION SIGN CONVENTION FOR THIS RIG (facing -Y, L=+X, R=-X):
    # - Rotate around +X (rx > 0): pitches top of torso FORWARD toward -Y! (Keep total ~22 deg athletic hinge!)
    # - Rotate around +Z (rz < 0): turns chest CLOCKWISE toward RIGHT shoulder (-X) = BACKSWING!
    # - Rotate around +Z (rz > 0): turns chest COUNTER-CLOCKWISE toward LEFT shoulder (+X, target!) = FOLLOW-THROUGH!
    # - Arm_L (+X side): ry > 0 adducts arm DOWN & INWARD toward center; rx < 0 raises arm FORWARD (-Y)!
    # - Arm_R (-X side): ry < 0 adducts arm DOWN & INWARD toward center; rx < 0 raises arm FORWARD (-Y)!

    # 1. ATHLETIC GOLF ADDRESS (upright balanced pro stance, gentle 20 deg hinge, BOTH hands together on grip!)
    addr_pose = {
        "Hips":       ( 10.0, 0.0,  0.0),
        "Spine":      (  6.0, 0.0,  0.0),
        "Chest":      (  4.0, 0.0,  0.0),
        "Head":       (  4.0, 0.0,  0.0),
        "Thigh_L":    (-14.0, -7.0,  5.0), "Shin_L": (16.0, 0.0, 0.0), "Foot_L": (-2.0, 0.0, 0.0),
        "Thigh_R":    (-14.0,  7.0, -5.0), "Shin_R": (16.0, 0.0, 0.0), "Foot_R": (-2.0, 0.0, 0.0),
        "UpperArm_L": (-24.0,  36.0, -14.0), "Forearm_L": (-14.0,  8.0, -10.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-24.0, -34.0,  14.0), "Forearm_R": (-14.0, -8.0,  10.0), "Hand_R": (0.0, 0.0, -8.0),
    }
    addr_waggle = dict(addr_pose)
    addr_waggle["Chest"] = (5.0, 0.0, -4.0)
    addr_waggle["Hand_R"] = (6.0, 0.0, -14.0)

    # 2. TOP OF BACKSWING (Coiled cleanly to RIGHT shoulder -X -> BOTH HANDS STAY LOCKED ON GRIP!)
    mid_back = {
        "Hips":       ( 10.0, 0.0, -18.0),
        "Spine":      (  6.0, 0.0, -18.0),
        "Chest":      (  4.0, 0.0, -24.0),
        "Head":       (  6.0, 0.0,  46.0),
        "Thigh_L":    (-16.0, -6.0,  6.0), "Shin_L": (18.0, 0.0, 0.0), "Foot_L": (-2.0, 0.0, 0.0),
        "Thigh_R":    (-12.0,  6.0, -6.0), "Shin_R": (14.0, 0.0, 0.0), "Foot_R": (-2.0, 0.0, 0.0),
        "UpperArm_L": (-64.0,  44.0, -38.0), "Forearm_L": (-24.0,  8.0, -18.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-42.0, -24.0,  22.0), "Forearm_R": (-52.0, -14.0,  8.0), "Hand_R": (-16.0, 12.0, -28.0),
    }
    top_back = {
        "Hips":       ( 10.0, 0.0, -32.0),
        "Spine":      (  5.0, 0.0, -28.0),
        "Chest":      (  3.0, 0.0, -36.0),
        "Head":       (  8.0, 0.0,  72.0),
        "Thigh_L":    (-18.0, -6.0, 10.0), "Shin_L": (22.0, 0.0, 0.0), "Foot_L": (-4.0, 0.0, 0.0),
        "Thigh_R":    (-10.0,  6.0, -6.0), "Shin_R": (12.0, 0.0, 0.0), "Foot_R": (-2.0, 0.0, 0.0),
        "UpperArm_L": (-118.0, 48.0, -52.0), "Forearm_L": (-30.0, 12.0, -24.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-78.0, -16.0,  26.0), "Forearm_R": (-84.0, -16.0, 10.0), "Hand_R": (-34.0, 16.0, -44.0),
    }

    # 3. IMPACT & HIGH PRO FOLLOW-THROUGH (BOTH HANDS FINISH HIGH OVER LEFT SHOULDER!)
    impact_pose = {
        "Hips":       (  8.0, 0.0,  20.0),
        "Spine":      (  6.0, 0.0,  10.0),
        "Chest":      (  4.0, 0.0,   6.0),
        "Head":       (  8.0, 0.0, -22.0),
        "Thigh_L":    (-10.0, -6.0,  4.0), "Shin_L": (12.0, 0.0, 0.0), "Foot_L": (-2.0, 0.0, 0.0),
        "Thigh_R":    (-16.0,  8.0, -8.0), "Shin_R": (20.0, 0.0, 0.0), "Foot_R": (-4.0, 0.0, 0.0),
        "UpperArm_L": (-26.0,  36.0, -12.0), "Forearm_L": (-12.0,  6.0, -8.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-26.0, -34.0,  14.0), "Forearm_R": (-12.0, -6.0, 10.0), "Hand_R": (4.0, -4.0, 4.0),
    }
    follow_pose = {
        "Hips":       (  2.0, 0.0,  56.0),
        "Spine":      ( -2.0, 0.0,  22.0),
        "Chest":      ( -6.0, 0.0,  24.0),
        "Head":       ( -6.0, 0.0, -14.0),
        "Thigh_L":    ( -6.0, -5.0,  6.0), "Shin_L": ( 8.0, 0.0, 0.0), "Foot_L": (-2.0, 0.0, 0.0),
        "Thigh_R":    (-12.0, 10.0,-14.0), "Shin_R": (24.0, 0.0, 0.0), "Foot_R": (22.0, 0.0, 0.0),
        "UpperArm_L": (-118.0, 22.0, -16.0), "Forearm_L": (-76.0,  8.0, -12.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-110.0,-46.0,  52.0), "Forearm_R": (-44.0,-14.0,  20.0), "Hand_R": (40.0, -20.0, 42.0),
    }

    # 4. PUTT & CELEBRATE
    putt_back = dict(addr_pose)
    putt_back["Chest"] = (5.0, 0.0, -10.0)
    putt_back["Hand_R"] = (-14.0, 0.0, -16.0)
    putt_fwd = dict(addr_pose)
    putt_fwd["Chest"] = (5.0, 0.0, 12.0)
    putt_fwd["Hand_R"] = (16.0, 0.0, 18.0)

    cel_low = {
        "Hips": (8.0, 0.0, 0.0), "Chest": (4.0, 0.0, 0.0), "Head": (-6.0, 0.0, 0.0),
        "Thigh_L": (-20.0, 0.0, 4.0), "Shin_L": (28.0, 0.0, 0.0),
        "Thigh_R": (-20.0, 0.0,-4.0), "Shin_R": (28.0, 0.0, 0.0),
        "UpperArm_L": (-36.0, 24.0, 0.0), "Forearm_L": (-48.0, 0.0, 0.0),
        "UpperArm_R": (-36.0,-24.0, 0.0), "Forearm_R": (-48.0, 0.0, 0.0),
    }
    cel_hi = {
        "Hips": (-4.0, 0.0, 12.0), "Chest": (-8.0, 0.0, 14.0), "Head": (-12.0, 0.0, 0.0),
        "Thigh_L": (-8.0, 0.0, 8.0), "Shin_L": (14.0, 0.0, 0.0),
        "Thigh_R": (-8.0, 0.0,-8.0), "Shin_R": (14.0, 0.0, 0.0),
        "UpperArm_L": (-138.0,  28.0,  10.0), "Forearm_L": (-24.0, 0.0, 0.0),
        "UpperArm_R": (-144.0, -28.0, -10.0), "Forearm_R": (-24.0, 0.0, 0.0), "Hand_R": (0.0, 0.0, 0.0),
    }

    _bake_golf_action(arm_obj, "Golf_Address", [
        (0,  (0.0, -0.025, 0.0), addr_pose),
        (16, (0.0, -0.032, 0.0), addr_waggle),
        (32, (0.0, -0.025, 0.0), addr_pose),
    ])
    _bake_golf_action(arm_obj, "Golf_Backswing", [
        (0,  (0.0, -0.025, 0.0), addr_pose),
        (12, (0.0, -0.022, 0.0), mid_back),
        (24, (0.0, -0.018, 0.0), top_back),
    ])
    _bake_golf_action(arm_obj, "Golf_Swing", [
        (0,  (0.0, -0.018, 0.0), top_back),
        (6,  (0.0, -0.028, 0.0), impact_pose),
        (16, (0.0, -0.008, 0.0), follow_pose),
        (28, (0.0, -0.010, 0.0), follow_pose),
    ])
    _bake_golf_action(arm_obj, "Golf_Putt", [
        (0,  (0.0, -0.028, 0.0), addr_pose),
        (8,  (0.0, -0.028, 0.0), putt_back),
        (15, (0.0, -0.028, 0.0), putt_fwd),
        (24, (0.0, -0.028, 0.0), addr_pose),
    ])
    _bake_golf_action(arm_obj, "Golf_Celebrate", [
        (0,  (0.0, -0.04, 0.0), cel_low),
        (10, (0.0,  0.16, 0.0), cel_hi),
        (22, (0.0, -0.02, 0.0), cel_low),
        (32, (0.0,  0.12, 0.0), cel_hi),
    ])

    arm_obj.animation_data.action = bpy.data.actions.get("Golf_Address")
    bpy.context.scene.frame_set(0)
    export_glb(os.path.join(OUT_DIR, "golfer_shibuya_psx3ds.glb"))

    # --- RENDER 4-POSE ANIMATION QA STRIP (Address | Backswing | Impact | Follow-Through) ---
    clear_scene()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 36
    sc.render.resolution_x = 1440
    sc.render.resolution_y = 600
    sc.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("W")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if os.path.exists(HDRI_DAY):
        env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(HDRI_DAY, check_existing=True)
        world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.9

    m_flr = make_mat("QA_Flr", color=srgb(0.24, 0.25, 0.27), rough=0.88)
    m_ball = make_mat("QA_Ball", color=srgb(0.98, 0.98, 0.96), rough=0.25)
    K.make_arch_box("Flr", (0, 0, -0.05), (16.0, 8.0, 0.10), m_flr, sc.collection, vcol_ao=False)

    poses_to_show = [
        (-2.85, "Golf_Address",   0),
        (-0.95, "Golf_Backswing", 24),
        ( 0.95, "Golf_Swing",     6),
        ( 2.85, "Golf_Swing",     18),
    ]
    for gx, aname, fr in poses_to_show:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(OUT_DIR, "golfer_shibuya_psx3ds.glb"))
        added = [o for o in bpy.data.objects if o not in before]
        arm = None
        for o in list(added):
            if o.type == "MESH" and ("Icosphere" in o.name or "Bone" in o.name or "WGT" in o.name):
                bpy.data.objects.remove(o, do_unlink=True)
                added.remove(o)
            elif o.type == "ARMATURE":
                arm = o
        for r in [o for o in added if o.parent is None]:
            r.rotation_mode = "XYZ"
            r.location = (gx, 0.0, 0.0)
            r.rotation_euler = (0.0, 0.0, 0.0)
        if arm and arm.animation_data:
            # Find matching imported action
            for act in bpy.data.actions:
                if aname in act.name:
                    arm.animation_data.action = act
            # Keep only this action evaluated at its target frame by baking a visual duplicate
            sc.frame_set(fr)
            deps = bpy.context.evaluated_depsgraph_get()
            for mo in [o for o in added if o.type == "MESH"]:
                ev = mo.evaluated_get(deps)
                nm = bpy.data.meshes.new_from_object(ev)
                nobj = bpy.data.objects.new(f"Baked_{gx}_{mo.name}", nm)
                nobj.matrix_world = ev.matrix_world.copy()
                sc.collection.objects.link(nobj)
            for o in added:
                if o.name in bpy.data.objects:
                    bpy.data.objects.remove(o, do_unlink=True)
        # Golf ball right at (gx, -0.58, 0.05) to check clubhead alignment!
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.055)
        bmesh.ops.translate(bm, vec=(gx, -0.58, 0.055), verts=bm.verts)
        bmesh_m = bpy.data.meshes.new(f"Ball_{gx}")
        bm.to_mesh(bmesh_m)
        bm.free()
        bo = bpy.data.objects.new(f"Ball_{gx}", bmesh_m)
        sc.collection.objects.link(bo)
        bo.data.materials.append(m_ball)

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 3.0
    sun_o = bpy.data.objects.new("Sun", sun_d)
    sc.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(45), math.radians(15), math.radians(-30))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 40
    cam_o = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam_o)
    cam_o.location = (0.0, -9.2, 1.40)
    cam_o.rotation_euler = (Vector((0.0, 0.0, 0.92)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_o

    sc.render.filepath = os.path.join(REND_DIR, "render_golfer_animations_qa.png")
    bpy.ops.render.render(write_still=True)
    print("Saved 4-pose Golfer Animation QA:", sc.render.filepath)


def main():
    build_sleek_aim_chevron()
    build_sky_blimp()
    build_golfer_and_qa()


if __name__ == "__main__":
    main()
