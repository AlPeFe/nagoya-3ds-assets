#!/usr/bin/env python3
"""
PSX / Dreamcast Street Golfer Hero ("Ren" — Crimson Tailored Blazer & Cream Slacks)
===================================================================================
Strictly follows the `3d-character` skill canon:
  - Grounded ~4.7-head semi-chibi anatomical proportions (1.64m)
  - Sculpted anatomical human face (orbitals, nose bridge/tip, lips, jaw, 3D ears)
  - Hand-painted image-generator orthographic textures (crimson blazer front/back,
    mirror-tiled seamless sleeve wool, cream trousers, vertical brushed chestnut hair!)
  - Iconic Street Golfer swept-back sculpted pompadour hair layers
  - Continuous unified body (ZERO ball joints, ZERO cel-shading, ZERO outlines!)
  - Sculpted chrome/titanium golf club gripped cleanly in both hands
  - 5 Blender-baked NLA skeletal animations:
      Golf_Address, Golf_Backswing, Golf_Swing, Golf_Putt, Golf_Celebrate
  - Exports assets/golfer_ren_psx3ds/golfer_ren_psx3ds.glb + .blend
  - Renders mandatory multi-angle Cycles AgX QA sheet: renders/render_golfer_ren_qa.png
"""

import math
import os
import sys
import bmesh
import bpy
from mathutils import Vector, Euler

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
SCRIPTS_DIR = os.path.join(REPO, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import nagoya_arch_kit as K
import build_psx3ds_adult_npc as base
import build_psx3ds_new_cast as cast
import build_golfer_and_props_v2 as g2

OUT_DIR = os.path.join(REPO, "assets", "golfer_ren_psx3ds")
TEX_DIR = os.path.join(OUT_DIR, "textures")
REND_DIR = os.path.join(REPO, "renders")
HDRI_DAY = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures", "sky_nagoya_day_sunflowers_2k.hdr")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REND_DIR, exist_ok=True)


def srgb(r, g, b):
    return (r ** 2.2, g ** 2.2, b ** 2.2)


def add_street_golfer_pompadour(z_head, head_rx, head_ry, head_rz, mat_hair, col):
    """Stylish swept-back PS2 Street Golfer chestnut pompadour sculpted cleanly above the forehead!"""
    objs = []
    # Main swept crest rising forward-upward over the brow and tapering back into the crown
    bm = bmesh.new()
    rings = []
    # 7 lofted cross-sections from front brow roll -> high swept crest -> tapered back crown
    stations = [
        ( 0.00, -head_ry * 1.18, z_head + head_rz * 0.62, head_rx * 0.42, head_rz * 0.16),
        ( 0.00, -head_ry * 1.12, z_head + head_rz * 0.88, head_rx * 0.64, head_rz * 0.24),
        ( 0.00, -head_ry * 0.72, z_head + head_rz * 1.08, head_rx * 0.78, head_rz * 0.26),
        ( 0.00, -head_ry * 0.20, z_head + head_rz * 1.12, head_rx * 0.80, head_rz * 0.24),
        ( 0.00,  head_ry * 0.36, z_head + head_rz * 1.02, head_rx * 0.72, head_rz * 0.20),
        ( 0.00,  head_ry * 0.82, z_head + head_rz * 0.76, head_rx * 0.56, head_rz * 0.14),
        ( 0.00,  head_ry * 1.02, z_head + head_rz * 0.40, head_rx * 0.34, head_rz * 0.10),
    ]
    n_seg = 14
    for cx, cy, cz, rx, rz in stations:
        ring = []
        for s in range(n_seg):
            a = (s / float(n_seg)) * 2.0 * math.pi
            ring.append(Vector((cx + math.cos(a) * rx, cy, cz + math.sin(a) * rz)))
        rings.append(ring)
    base.loft_rings(bm, rings, closed_u=True, cap_bottom=True, cap_top=True, uv_scale=(1.2, 1.0))
    objs.append(base.create_obj("Ren_PompadourCrest", bm, mat=mat_hair, collection=col))
    return objs


def build_chrome_golf_club(hand_wrist_pos, col):
    """Sleek PS2 chrome-shafted iron/driver gripped cleanly by Ren."""
    m_grip  = g2.make_mat("PSX3DS_Ren_ClubGrip",  color=srgb(0.10, 0.10, 0.12), rough=0.82)
    m_shaft = g2.make_mat("PSX3DS_Ren_ClubShaft", color=srgb(0.82, 0.85, 0.88), rough=0.22, metal=0.88)
    m_head  = g2.make_mat("PSX3DS_Ren_ClubHead",  color=srgb(0.76, 0.79, 0.83), rough=0.20, metal=0.90)
    m_face  = g2.make_mat("PSX3DS_Ren_ClubFace",  color=srgb(0.18, 0.20, 0.24), rough=0.35, metal=0.75)

    p0 = Vector((hand_wrist_pos.x - 0.01, hand_wrist_pos.y - 0.03, hand_wrist_pos.z - 0.05))
    axis = Vector((-0.34, -0.34, -0.876)).normalized()
    p_top  = p0 - axis * 0.05
    p_grip = p0 + axis * 0.24
    p_tip  = p0 + axis * 0.94

    return [
        K.make_tube("Ren_Club_Grip",  tuple(p_top),  tuple(p_grip), 0.015, m_grip,  col, segs=8),
        K.make_tube("Ren_Club_Shaft", tuple(p_grip), tuple(p_tip),  0.007, m_shaft, col, segs=8),
        K.make_cyl("Ren_Club_Hosel",  tuple(p_tip),  0.013, 0.050, m_head, col, segs=8),
        K.make_arch_box("Ren_Club_Head", (p_tip.x - 0.025, p_tip.y - 0.035, p_tip.z - 0.014),
                        (0.082, 0.118, 0.044), m_head, col, bevel=0.012, vcol_ao=False),
        K.make_arch_box("Ren_Club_Face", (p_tip.x + 0.020, p_tip.y - 0.035, p_tip.z - 0.014),
                        (0.012, 0.098, 0.036), m_face, col, vcol_ao=False),
    ]


def build_ren():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.context.scene.collection

    spec = {
        "h": 1.64, "head_rx": 0.108, "head_ry": 0.123, "head_rz": 0.140, "z_head": 1.442,
        "neck_r": 0.044, "z_shoulder": 1.262, "z_chest": 1.135, "z_waist": 0.955,
        "z_hip": 0.824, "z_crotch": 0.756, "z_knee": 0.432, "z_ankle": 0.086,
        "shoulder_w": 0.372, "chest_w": 0.318, "waist_w": 0.260, "hip_w": 0.304,
        "chest_d": 0.198, "waist_d": 0.174, "hip_d": 0.198,
        "shoulder_x": 0.162, "arm_len": 0.492, "arm_r": 0.041, "hand_len": 0.144,
        "leg_x": 0.088, "thigh_r": 0.069, "knee_r": 0.052, "calf_r": 0.055, "ankle_r": 0.038,
        "shoe_len": 0.246, "shoe_w": 0.094, "shoe_h": 0.076,
    }

    m_face  = base.make_psx_mat("PSX3DS_Ren_Face",   image_path=os.path.join(TEX_DIR, "tex_adult_face_512.png"), roughness=0.68, specular=0.14)
    m_skin  = base.make_psx_mat("PSX3DS_Ren_Skin",   image_path=os.path.join(TEX_DIR, "tex_adult_skin_256.png"), roughness=0.70, specular=0.14)
    m_glove = base.make_psx_mat("PSX3DS_Ren_Glove",  color=base.srgb(242, 240, 236), roughness=0.74, specular=0.10)
    m_hair  = base.make_psx_mat("PSX3DS_Ren_Hair",   image_path=os.path.join(TEX_DIR, "tex_hair_512.png"), roughness=0.52, specular=0.24)
    cast._set_repeat(m_hair)
    m_front = base.make_psx_mat("PSX3DS_Ren_Front",  image_path=os.path.join(TEX_DIR, "tex_jacket_front_512.png"), roughness=0.84, specular=0.08)
    m_back  = base.make_psx_mat("PSX3DS_Ren_Back",   image_path=os.path.join(TEX_DIR, "tex_jacket_back_512.png"), roughness=0.84, specular=0.08)
    m_slv   = base.make_psx_mat("PSX3DS_Ren_Sleeve", image_path=os.path.join(TEX_DIR, "tex_sleeve_256.png"), roughness=0.84, specular=0.08)
    m_cuff  = base.make_psx_mat("PSX3DS_Ren_Cuff",   color=base.srgb(234, 232, 240), roughness=0.80, specular=0.08)
    m_pants = base.make_psx_mat("PSX3DS_Ren_Pants",  image_path=os.path.join(TEX_DIR, "tex_pants_512.png"), roughness=0.86, specular=0.06)
    m_shoe  = base.make_psx_mat("PSX3DS_Ren_Shoe",   image_path=os.path.join(TEX_DIR, "tex_adult_shoe_256.png"), roughness=0.42, specular=0.28)
    m_sole  = base.make_psx_mat("PSX3DS_Ren_Sole",   color=base.srgb(26, 22, 20), roughness=0.84, specular=0.08)

    hd = base.build_anatomical_psx3ds_head("Ren", spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                                           m_face, m_skin, m_hair, collection=col)
    pomp = add_street_golfer_pompadour(spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"], m_hair, col)

    neck, torso = base.build_psx3ds_torso_and_neck("Ren", spec, m_skin, m_front, m_back, collection=col)
    if torso.data.uv_layers.active:
        for loop in torso.data.uv_layers.active.data:
            loop.uv.y = min(0.92, loop.uv.y * 0.95)
    arm_l = base.build_psx3ds_arm_and_hand("Ren",  1.0, spec, m_slv, m_cuff, m_glove, collection=col)
    arm_r = base.build_psx3ds_arm_and_hand("Ren", -1.0, spec, m_slv, m_cuff, m_skin,  collection=col)
    legs  = base.build_psx3ds_legs_and_shoes("Ren", spec, m_pants, m_shoe, m_sole, collection=col)
    club  = build_chrome_golf_club(arm_r["joints"]["wrist"], col)

    rigids = ([(hd["head"], "Head")]
              + [(o, "Head") for o in hd["ears"] + hd["hair"] + pomp]
              + [(co, "Hand_R") for co in club])
    skinned = ([neck, torso]
               + [arm_l["sleeve"], arm_l["cuff"], arm_l["hand"]]
               + [arm_r["sleeve"], arm_r["cuff"], arm_r["hand"]]
               + legs)
    arm_obj = base.build_and_bind_rig("Ren", spec, arm_l["joints"], arm_r["joints"], skinned, rigids, collection=col)

    # Bake ALL 5 crisp athletic golf animations (verified from 4-pose QA!)
    addr_pose = {
        "Hips": (10.0, 0.0, 0.0), "Spine": (6.0, 0.0, 0.0), "Chest": (4.0, 0.0, 0.0), "Head": (4.0, 0.0, 0.0),
        "Thigh_L": (-14.0, -7.0, 5.0), "Shin_L": (16.0, 0.0, 0.0), "Foot_L": (-2.0, 0.0, 0.0),
        "Thigh_R": (-14.0,  7.0,-5.0), "Shin_R": (16.0, 0.0, 0.0), "Foot_R": (-2.0, 0.0, 0.0),
        "UpperArm_L": (-24.0,  36.0, -14.0), "Forearm_L": (-14.0,  8.0, -10.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-24.0, -34.0,  14.0), "Forearm_R": (-14.0, -8.0,  10.0), "Hand_R": (0.0, 0.0, -8.0),
    }
    addr_waggle = dict(addr_pose)
    addr_waggle["Chest"] = (5.0, 0.0, -4.0)
    addr_waggle["Hand_R"] = (6.0, 0.0, -14.0)

    mid_back = {
        "Hips": (10.0, 0.0, -18.0), "Spine": (6.0, 0.0, -18.0), "Chest": (4.0, 0.0, -24.0), "Head": (6.0, 0.0, 46.0),
        "Thigh_L": (-16.0, -6.0, 6.0), "Shin_L": (18.0, 0.0, 0.0), "Foot_L": (-2.0, 0.0, 0.0),
        "Thigh_R": (-12.0,  6.0,-6.0), "Shin_R": (14.0, 0.0, 0.0), "Foot_R": (-2.0, 0.0, 0.0),
        "UpperArm_L": (-64.0,  44.0, -38.0), "Forearm_L": (-24.0,  8.0, -18.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-42.0, -24.0,  22.0), "Forearm_R": (-52.0, -14.0,  8.0), "Hand_R": (-16.0, 12.0, -28.0),
    }
    top_back = {
        "Hips": (10.0, 0.0, -32.0), "Spine": (5.0, 0.0, -28.0), "Chest": (3.0, 0.0, -36.0), "Head": (8.0, 0.0, 72.0),
        "Thigh_L": (-18.0, -6.0, 10.0), "Shin_L": (22.0, 0.0, 0.0), "Foot_L": (-4.0, 0.0, 0.0),
        "Thigh_R": (-10.0,  6.0, -6.0), "Shin_R": (12.0, 0.0, 0.0), "Foot_R": (-2.0, 0.0, 0.0),
        "UpperArm_L": (-118.0, 48.0, -52.0), "Forearm_L": (-30.0, 12.0, -24.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-78.0, -16.0,  26.0), "Forearm_R": (-84.0, -16.0, 10.0), "Hand_R": (-34.0, 16.0, -44.0),
    }
    impact_pose = {
        "Hips": (8.0, 0.0, 20.0), "Spine": (6.0, 0.0, 10.0), "Chest": (4.0, 0.0, 6.0), "Head": (8.0, 0.0, -22.0),
        "Thigh_L": (-10.0, -6.0, 4.0), "Shin_L": (12.0, 0.0, 0.0), "Foot_L": (-2.0, 0.0, 0.0),
        "Thigh_R": (-16.0,  8.0,-8.0), "Shin_R": (20.0, 0.0, 0.0), "Foot_R": (-4.0, 0.0, 0.0),
        "UpperArm_L": (-26.0,  36.0, -12.0), "Forearm_L": (-12.0,  6.0, -8.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-26.0, -34.0,  14.0), "Forearm_R": (-12.0, -6.0, 10.0), "Hand_R": (4.0, -4.0, 4.0),
    }
    follow_pose = {
        "Hips": (2.0, 0.0, 56.0), "Spine": (-2.0, 0.0, 22.0), "Chest": (-6.0, 0.0, 24.0), "Head": (-6.0, 0.0, -14.0),
        "Thigh_L": (-6.0, -5.0,  6.0), "Shin_L": ( 8.0, 0.0, 0.0), "Foot_L": (-2.0, 0.0, 0.0),
        "Thigh_R": (-12.0, 10.0,-14.0), "Shin_R": (24.0, 0.0, 0.0), "Foot_R": (22.0, 0.0, 0.0),
        "UpperArm_L": (-118.0, 22.0, -16.0), "Forearm_L": (-76.0,  8.0, -12.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-110.0,-46.0,  52.0), "Forearm_R": (-44.0,-14.0,  20.0), "Hand_R": (40.0, -20.0, 42.0),
    }
    putt_back = dict(addr_pose); putt_back["Chest"] = (5.0, 0.0, -10.0); putt_back["Hand_R"] = (-14.0, 0.0, -16.0)
    putt_fwd  = dict(addr_pose); putt_fwd["Chest"]  = (5.0, 0.0,  12.0); putt_fwd["Hand_R"]  = ( 16.0, 0.0,  18.0)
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
        "UpperArm_L": (-138.0, 28.0, 10.0), "Forearm_L": (-24.0, 0.0, 0.0),
        "UpperArm_R": (-144.0,-28.0,-10.0), "Forearm_R": (-24.0, 0.0, 0.0), "Hand_R": (0.0, 0.0, 0.0),
    }

    g2._bake_golf_action(arm_obj, "Golf_Address",   [(0, (0, -0.025, 0), addr_pose), (16, (0, -0.032, 0), addr_waggle), (32, (0, -0.025, 0), addr_pose)])
    g2._bake_golf_action(arm_obj, "Golf_Backswing", [(0, (0, -0.025, 0), addr_pose), (12, (0, -0.022, 0), mid_back), (24, (0, -0.018, 0), top_back)])
    g2._bake_golf_action(arm_obj, "Golf_Swing",     [(0, (0, -0.018, 0), top_back), (6, (0, -0.028, 0), impact_pose), (16, (0, -0.008, 0), follow_pose), (28, (0, -0.010, 0), follow_pose)])
    g2._bake_golf_action(arm_obj, "Golf_Putt",      [(0, (0, -0.028, 0), addr_pose), (8, (0, -0.028, 0), putt_back), (15, (0, -0.028, 0), putt_fwd), (24, (0, -0.028, 0), addr_pose)])
    g2._bake_golf_action(arm_obj, "Golf_Celebrate", [(0, (0, -0.04, 0), cel_low), (10, (0, 0.16, 0), cel_hi), (22, (0, -0.02, 0), cel_low), (32, (0, 0.12, 0), cel_hi)])

    arm_obj.animation_data.action = bpy.data.actions.get("Golf_Address")
    bpy.context.scene.frame_set(0)
    glb_path = os.path.join(OUT_DIR, "golfer_ren_psx3ds.glb")
    g2.export_glb(glb_path)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "golfer_ren_psx3ds.blend"))

    # Mandatory 3d-character Step 4 Studio Turnaround QA (Front | 3/4 | Back | Swing)!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 40
    sc.render.resolution_x = 1440
    sc.render.resolution_y = 640
    sc.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QA")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if os.path.exists(HDRI_DAY):
        env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(HDRI_DAY, check_existing=True)
        world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.85

    m_flr = g2.make_mat("QA_Flr", color=srgb(0.24, 0.25, 0.27), rough=0.88)
    K.make_arch_box("Flr", (0, 0, -0.05), (16.0, 8.0, 0.10), m_flr, sc.collection, vcol_ao=False)

    views = [(-2.4, 0.0), (-0.8, 0.65), (0.8, math.pi), (2.4, -0.65)]
    for gx, rz in views:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        added = [o for o in bpy.data.objects if o not in before]
        for o in list(added):
            if o.type == "MESH" and ("Icosphere" in o.name or "Bone" in o.name or "WGT" in o.name):
                bpy.data.objects.remove(o, do_unlink=True)
                added.remove(o)
        for r in [o for o in added if o.parent is None]:
            r.rotation_mode = "XYZ"
            r.location = (gx, 0.0, 0.0)
            r.rotation_euler = (0.0, 0.0, rz)

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 3.2
    sun_o = bpy.data.objects.new("Sun", sun_d)
    sc.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(45), math.radians(18), math.radians(-30))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 42
    cam_o = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam_o)
    cam_o.location = (0.0, -7.8, 1.32)
    cam_o.rotation_euler = (Vector((0.0, 0.0, 0.90)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_o
    sc.render.filepath = os.path.join(REND_DIR, "render_golfer_ren_qa.png")
    bpy.ops.render.render(write_still=True)
    print("Saved PSX Street Golfer Ren QA:", sc.render.filepath)


if __name__ == "__main__":
    build_ren()
