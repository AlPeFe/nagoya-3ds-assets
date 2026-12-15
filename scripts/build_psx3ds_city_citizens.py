#!/usr/bin/env python3
"""
3 New Everyday Japanese PSX / Tokyo Bus Guide x Nintendo 3DS Walking Citizens
=============================================================================
Follows the 3d-character skill (exact semi-chibi ~4.7-head body + sculpted anatomical
low-poly face + clean 512x512 DIFFUSE_BURLEY textures + seamless 32-frame Walk_Loop rig!):

  1. npc_jp_student_psx3ds.glb — High-School Student (1.57m):
       Navy Japanese blazer w/ gold buttons, white shirt, burgundy tie, charcoal slacks,
       dark loafers & 3D navy school bag (sukuru baggu).
  2. npc_jp_shopper_psx3ds.glb — Neighborhood Shopper (1.59m):
       Muted sage-olive cardigan over ivory knit top, indigo trousers, tan flats,
       dark bob hair & 3D cream canvas tote bag.
  3. npc_jp_elder_psx3ds.glb   — Senior Gentleman (1.63m):
       Warm oatmeal-tweed casual zip jacket over muted teal polo, pressed taupe slacks,
       brown walking shoes & silver-grey hair.

Usage:
  1) python3 scripts/build_psx3ds_city_citizens.py   (generates clean 512x512 outfit/hair textures)
  2) blender --background --python scripts/build_psx3ds_city_citizens.py  (exports GLBs + QA lineup)
"""

import math
import os
import sys
import numpy as np

IN_BLENDER = False
try:
    import bmesh
    import bpy
    from mathutils import Vector, Euler
    IN_BLENDER = True
except ImportError:
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
RENDERS = os.path.join(REPO, "renders")
HDRI_DAY = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures", "sky_nagoya_day_sunflowers_2k.hdr")
ADULT_TEX = os.path.join(REPO, "assets", "npc_nagoya_adult_psx3ds", "textures")
WOMAN_TEX = os.path.join(REPO, "assets", "npc_nagoya_woman_psx3ds", "textures")
DRV_TEX   = os.path.join(REPO, "assets", "npc_nagoya_driver_psx3ds", "textures")

DIR_STUDENT = os.path.join(REPO, "assets", "npc_jp_student_psx3ds")
DIR_SHOPPER = os.path.join(REPO, "assets", "npc_jp_shopper_psx3ds")
DIR_ELDER   = os.path.join(REPO, "assets", "npc_jp_elder_psx3ds")

for d in (DIR_STUDENT, DIR_SHOPPER, DIR_ELDER):
    os.makedirs(os.path.join(d, "textures"), exist_ok=True)
os.makedirs(RENDERS, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. CLEAN 512x512 HAND-CRAFTED OUTFIT & HAIR TEXTURES (SYSTEM PYTHON + PIL)
# ---------------------------------------------------------------------------

def _fabric_noise(w, h, base_rgb, grain=6.0, seed=1):
    rng = np.random.default_rng(seed)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    arr[:, :] = base_rgb
    # Subtle vertical-horizontal woven cloth micro-grain + soft bottom-to-top AO shading!
    yy, xx = np.mgrid[0:h, 0:w]
    weave = (np.sin(xx * 0.9) * 0.5 + np.cos(yy * 1.1) * 0.5) * (grain * 0.45)
    n = rng.normal(0.0, grain * 0.55, (h, w, 1))
    grad = (0.86 + 0.16 * (1.0 - yy / float(h)))[:, :, None]
    arr = (arr + weave[:, :, None] + n) * grad
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _paint_blazer_front(out_path, coat_rgb, shirt_rgb, tie_rgb, btn_rgb, seed=1, is_cardigan=False, is_zip=False):
    im = _fabric_noise(512, 512, coat_rgb, grain=5.5, seed=seed)
    dr = ImageDraw.Draw(im)
    # Soft side torso volume shading (left/right edges darker for baked Dreamcast form!)
    arr = np.asarray(im, dtype=np.float32)
    xx = np.linspace(-1.0, 1.0, 512)[None, :, None]
    arr *= (1.0 - 0.18 * (xx ** 2))
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)

    if is_cardigan:
        # Open V-neck knit cardigan showing cream inner mock-neck top + knit placket & twin pockets!
        dr.polygon([(192, 0), (320, 0), (288, 260), (224, 260)], fill=shirt_rgb)
        # Soft ribbed cardigan trim borders
        dr.line([(192, 0), (224, 260), (224, 512)], fill=tuple(max(0, c - 24) for c in coat_rgb), width=10)
        dr.line([(320, 0), (288, 260), (288, 512)], fill=tuple(max(0, c - 24) for c in coat_rgb), width=10)
        # Subtle wood buttons & waist patch pockets
        for by in (285, 345, 405):
            dr.ellipse([246, by - 7, 260, by + 7], fill=btn_rgb, outline=(40, 34, 28), width=2)
        for px0 in (92, 346):
            dr.rounded_rectangle([px0, 340, px0 + 74, 426], radius=8, outline=tuple(max(0, c - 28) for c in coat_rgb), width=4)
    elif is_zip:
        # Casual Japanese zip-up jacket over collared polo shirt!
        dr.polygon([(205, 0), (307, 0), (282, 128), (230, 128)], fill=shirt_rgb)
        # Jacket collar lapels + center metallic zipper line
        dr.polygon([(176, 0), (205, 0), (232, 132), (192, 148)], fill=tuple(max(0, c - 18) for c in coat_rgb))
        dr.polygon([(336, 0), (307, 0), (280, 132), (320, 148)], fill=tuple(max(0, c - 18) for c in coat_rgb))
        dr.line([(256, 125), (256, 512)], fill=(90, 86, 80), width=5)
        dr.line([(252, 125), (252, 512)], fill=(195, 190, 182), width=2)
        # Slanted welt hand pockets + hem rib band
        dr.line([(106, 360), (168, 412)], fill=tuple(max(0, c - 32) for c in coat_rgb), width=5)
        dr.line([(406, 360), (344, 412)], fill=tuple(max(0, c - 32) for c in coat_rgb), width=5)
        dr.rectangle([0, 476, 512, 512], fill=tuple(max(0, c - 14) for c in coat_rgb))
    else:
        # Classic Japanese High-School Navy Blazer + White Shirt + Burgundy Tie + Gold Buttons + Breast Crest!
        dr.polygon([(188, 0), (324, 0), (256, 224)], fill=shirt_rgb)
        # Crisp tie
        dr.polygon([(246, 20), (266, 20), (274, 186), (256, 220), (238, 186)], fill=tie_rgb)
        for ty in range(52, 192, 26):
            dr.line([(242, ty), (270, ty + 14)], fill=(215, 205, 190), width=3)
        # Lapels
        dr.polygon([(164, 0), (190, 0), (252, 226), (198, 212)], fill=tuple(min(255, c + 12) for c in coat_rgb), outline=(14, 18, 26))
        dr.polygon([(348, 0), (322, 0), (260, 226), (314, 212)], fill=tuple(min(255, c + 12) for c in coat_rgb), outline=(14, 18, 26))
        dr.line([(256, 224), (256, 512)], fill=(12, 16, 24), width=4)
        for by in (268, 344):
            dr.ellipse([236, by - 9, 254, by + 9], fill=btn_rgb, outline=(95, 72, 20), width=2)
        # Breast school pocket + subtle gold school crest badge
        dr.rectangle([326, 178, 398, 232], outline=(14, 18, 26), width=3)
        dr.ellipse([352, 190, 374, 214], fill=btn_rgb)
        # Flap waist pockets
        for px0 in (86, 336):
            dr.rectangle([px0, 342, px0 + 88, 360], fill=tuple(max(0, c - 10) for c in coat_rgb), outline=(14, 18, 26), width=3)

    im = im.filter(ImageFilter.GaussianBlur(radius=0.35))
    im.save(out_path)


def _paint_jacket_back(out_path, coat_rgb, seed=2):
    im = _fabric_noise(512, 512, coat_rgb, grain=5.5, seed=seed)
    arr = np.asarray(im, dtype=np.float32)
    xx = np.linspace(-1.0, 1.0, 512)[None, :, None]
    arr *= (1.0 - 0.16 * (xx ** 2))
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    seam = tuple(max(0, c - 22) for c in coat_rgb)
    # Shoulder yoke + center back vent seam
    dr.line([(0, 118), (512, 118)], fill=seam, width=3)
    dr.line([(256, 118), (256, 512)], fill=seam, width=3)
    im.save(out_path)


def _paint_pants(out_path, pants_rgb, seed=3):
    im = _fabric_noise(512, 512, pants_rgb, grain=5.5, seed=seed)
    dr = ImageDraw.Draw(im)
    seam = tuple(max(0, c - 24) for c in pants_rgb)
    hi   = tuple(min(255, c + 14) for c in pants_rgb)
    # Center crease & outer trouser seams mapped to [0.04..0.42] and [0.56..0.94]
    for cx in (118, 384):
        dr.line([(cx, 20), (cx, 512)], fill=hi, width=3)
        dr.line([(cx - 80, 20), (cx - 80, 512)], fill=seam, width=3)
        dr.line([(cx + 80, 20), (cx + 80, 512)], fill=seam, width=3)
    im.save(out_path)


def _paint_hair(out_path, hair_rgb, seed=4):
    rng = np.random.default_rng(seed)
    arr = np.zeros((512, 512, 3), dtype=np.float32)
    arr[:, :] = hair_rgb
    yy, xx = np.mgrid[0:512, 0:512]
    # Crisp Japanese hair strand streaks + soft specular crown sheen
    strands = np.sin(xx * 0.45 + rng.uniform(0, 6.28, (1, 512))) * 10.0 + np.sin(xx * 1.3) * 5.0
    sheen = np.exp(-((yy - 165.0) ** 2) / 2800.0) * 24.0
    arr += strands[:, :, None] + sheen[:, :, None]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(out_path)


def generate_citizen_textures():
    # 1. Student (Navy blazer + white shirt + burgundy tie + dark charcoal slacks + glossy black hair)
    st_t = os.path.join(DIR_STUDENT, "textures")
    _paint_blazer_front(os.path.join(st_t, "tex_front.png"), (30, 42, 66), (236, 238, 240), (128, 32, 42), (208, 174, 72), seed=11)
    _paint_jacket_back(os.path.join(st_t, "tex_back.png"),   (30, 42, 66), seed=12)
    _fabric_noise(256, 256, (30, 42, 66), grain=5.0, seed=13).save(os.path.join(st_t, "tex_sleeve.png"))
    _paint_pants(os.path.join(st_t, "tex_pants.png"),        (58, 62, 70), seed=14)
    _paint_hair(os.path.join(st_t, "tex_hair.png"),          (24, 24, 28), seed=15)

    # 2. Shopper (Sage-olive cardigan + cream top + indigo trousers + dark chestnut hair)
    sh_t = os.path.join(DIR_SHOPPER, "textures")
    _paint_blazer_front(os.path.join(sh_t, "tex_front.png"), (94, 114, 96), (236, 230, 218), (0, 0, 0), (140, 110, 82), seed=21, is_cardigan=True)
    _paint_jacket_back(os.path.join(sh_t, "tex_back.png"),   (94, 114, 96), seed=22)
    _fabric_noise(256, 256, (94, 114, 96), grain=5.5, seed=23).save(os.path.join(sh_t, "tex_sleeve.png"))
    _paint_pants(os.path.join(sh_t, "tex_pants.png"),        (46, 56, 76), seed=24)
    _paint_hair(os.path.join(sh_t, "tex_hair.png"),          (38, 28, 24), seed=25)

    # 3. Elder Gentleman (Warm oatmeal-tweed zip jacket + muted teal polo + taupe slacks + silver-grey hair!)
    el_t = os.path.join(DIR_ELDER, "textures")
    _paint_blazer_front(os.path.join(el_t, "tex_front.png"), (154, 142, 124), (72, 102, 108), (0, 0, 0), (180, 174, 164), seed=31, is_zip=True)
    _paint_jacket_back(os.path.join(el_t, "tex_back.png"),   (154, 142, 124), seed=32)
    _fabric_noise(256, 256, (154, 142, 124), grain=6.5, seed=33).save(os.path.join(el_t, "tex_sleeve.png"))
    _paint_pants(os.path.join(el_t, "tex_pants.png"),        (96, 90, 82), seed=34)
    _paint_hair(os.path.join(el_t, "tex_hair.png"),          (166, 170, 176), seed=35)
    # Slightly silvered eyebrows/temples face variant for the Elder based on approved Driver face!
    f_im = Image.open(os.path.join(DRV_TEX, "tex_adult_face_512.png")).convert("RGB")
    f_im = ImageEnhance.Color(f_im).enhance(0.88)
    f_im.save(os.path.join(el_t, "tex_face.png"))


if not IN_BLENDER:
    generate_citizen_textures()
    print("Generated all 3 Japanese citizen 512x512 textures cleanly!")
    sys.exit(0)


# ---------------------------------------------------------------------------
# 2. BLENDER 5.3 BUILDER + SEAMLESS 32-FRAME WALK_LOOP ANIMATION!
# ---------------------------------------------------------------------------

SCRIPTS_DIR = os.path.join(REPO, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import build_psx3ds_adult_npc as base
import build_psx3ds_new_cast as cast


def apply_walk_loop(arm_obj, anim_name="Walk_Loop", frames=32, stride_deg=24.0, arm_deg=20.0):
    """
    Smooth 32-frame (30fps -> ~1.07s) seamless Japanese everyday strolling animation!
    Alternating left/right leg stride, natural knee flexion on swing, opposite arm swing,
    gentle vertical hip bob & slight upper-body counter-rotation.
    """
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, 0.0)

    def set_w(bn, deg_xyz):
        pb = arm_obj.pose.bones.get(bn)
        if not pb:
            return
        w_rot = Euler(tuple(math.radians(a) for a in deg_xyz), "XYZ").to_matrix()
        rm = pb.bone.matrix_local.to_3x3()
        pb.rotation_euler = (rm.inverted() @ w_rot @ rm).to_euler("XYZ")

    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    act = bpy.data.actions.new(name=anim_name)
    arm_obj.animation_data.action = act

    bones = [
        "Hips", "Spine", "Chest", "Head",
        "UpperArm_L", "Forearm_L", "UpperArm_R", "Forearm_R",
        "Thigh_L", "Shin_L", "Foot_L", "Thigh_R", "Shin_R", "Foot_R",
    ]
    # Sample 9 keyframes around full 2*pi gait phase so interpolation is silky smooth & seamlessly loops!
    for ki in range(9):
        fr = int(round(ki * (frames / 8.0)))
        ph = (ki / 8.0) * 2.0 * math.pi
        s = math.sin(ph)
        c = math.cos(ph)

        # Legs: Thigh X negative = forward kick (-Y front), positive = backward push; Shin X positive = knee bends back!
        th_l = -stride_deg * s
        th_r =  stride_deg * s
        sh_l = max(0.0,  26.0 * math.sin(ph + 0.95)) + 3.0
        sh_r = max(0.0, -26.0 * math.sin(ph + 0.95)) + 3.0
        ft_l = -8.0 * s - 4.0 * max(0.0, c)
        ft_r =  8.0 * s + 4.0 * max(0.0, -c)

        # Arms: Opposite swing to legs + relaxed elbow bend + natural downward adducted hang (Y +-24 deg)
        ua_l = ( arm_deg * s,  24.0,  3.0 * s)
        ua_r = (-arm_deg * s, -24.0,  3.0 * s)
        fa_l = (-14.0 - 8.0 * max(0.0, -s),  4.0, -6.0)
        fa_r = (-14.0 - 8.0 * max(0.0,  s), -4.0,  6.0)

        # Torso & Head subtle natural gait balance
        hip_r = ( 2.5,  2.2 * s, -3.5 * s)
        ch_r  = (-1.5, -1.8 * s,  4.5 * s)
        hd_r  = ( 1.0,  0.0,     -2.5 * s)

        pose_map = {
            "Hips": hip_r, "Spine": (0.8, 0.0, 1.5 * s), "Chest": ch_r, "Head": hd_r,
            "UpperArm_L": ua_l, "Forearm_L": fa_l,
            "UpperArm_R": ua_r, "Forearm_R": fa_r,
            "Thigh_L": (th_l, 0.0, 1.5), "Shin_L": (sh_l, 0.0, 0.0), "Foot_L": (ft_l, 0.0, 0.0),
            "Thigh_R": (th_r, 0.0, -1.5), "Shin_R": (sh_r, 0.0, 0.0), "Foot_R": (ft_r, 0.0, 0.0),
        }
        bpy.context.scene.frame_set(fr)
        for bn in bones:
            set_w(bn, pose_map[bn])
            pb = arm_obj.pose.bones.get(bn)
            if pb:
                pb.keyframe_insert(data_path="rotation_euler", frame=fr)
        # Subtle vertical bounce on Hips (double frequency = 2 steps per cycle!)
        pb_h = arm_obj.pose.bones.get("Hips")
        if pb_h:
            pb_h.location = (0.0, -0.014 * abs(s), 0.0)
            pb_h.keyframe_insert(data_path="location", frame=fr)

    bpy.context.scene.frame_set(4)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = frames


def add_hand_bag(name, loc, size, mat_bag, mat_strap, col):
    """Simple sculpted 3D school bag or canvas tote rigid-parented to Hand_R / Hand_L."""
    objs = []
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.018, segments=1, affect="EDGES")
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    objs.append(base.create_obj(f"{name}_Body", bm, mat=mat_bag, collection=col))
    # Handle straps looping cleanly up into the palm
    for dy in (-size[1] * 0.28, size[1] * 0.28):
        sbm = bmesh.new()
        bmesh.ops.create_cube(sbm, size=1.0)
        bmesh.ops.scale(sbm, vec=(0.022, 0.026, 0.16), verts=sbm.verts)
        bmesh.ops.translate(sbm, vec=(loc[0], loc[1] + dy, loc[2] + size[2] * 0.5 + 0.07), verts=sbm.verts)
        objs.append(base.create_obj(f"{name}_St_{dy:.2f}", sbm, mat=mat_strap, collection=col))
    return objs


def build_citizen(cfg, collection):
    name = cfg["name"]
    tdir = cfg["tex_dir"]
    spec = cfg["spec"]
    lm_cfg = cfg["lm_cfg"]

    m_face  = base.make_psx_mat(f"PSX3DS_{name}_Face",   image_path=cfg["face_tex"], roughness=0.68, specular=0.16)
    m_skin  = base.make_psx_mat(f"PSX3DS_{name}_Skin",   image_path=cfg["skin_tex"], roughness=0.70, specular=0.16)
    m_hair  = base.make_psx_mat(f"PSX3DS_{name}_Hair",   image_path=os.path.join(tdir, "tex_hair.png"), roughness=0.54, specular=0.24)
    cast._set_repeat(m_hair)
    m_front = base.make_psx_mat(f"PSX3DS_{name}_Front",  image_path=os.path.join(tdir, "tex_front.png"), roughness=0.84, specular=0.08)
    m_back  = base.make_psx_mat(f"PSX3DS_{name}_Back",   image_path=os.path.join(tdir, "tex_back.png"), roughness=0.84, specular=0.08)
    m_slv   = base.make_psx_mat(f"PSX3DS_{name}_Sleeve", image_path=os.path.join(tdir, "tex_sleeve.png"), roughness=0.84, specular=0.08)
    m_cuff  = base.make_psx_mat(f"PSX3DS_{name}_Cuff",   color=base.srgb(*cfg["cuff_rgb"]), roughness=0.82, specular=0.08)
    m_pants = base.make_psx_mat(f"PSX3DS_{name}_Pants",  image_path=os.path.join(tdir, "tex_pants.png"), roughness=0.86, specular=0.08)
    m_shoe  = base.make_psx_mat(f"PSX3DS_{name}_Shoe",   color=base.srgb(*cfg["shoe_rgb"]), roughness=0.40, specular=0.30)
    m_sole  = base.make_psx_mat(f"PSX3DS_{name}_Sole",   color=base.srgb(26, 24, 22), roughness=0.84, specular=0.08)

    if cfg.get("use_adult_head"):
        hd = base.build_anatomical_psx3ds_head(name, spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                                               m_face, m_skin, m_hair, collection=collection)
    else:
        hd = cast.build_custom_psx3ds_head(name, spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                                           m_face, m_skin, m_hair, lm_cfg, hair_style=cfg["hair_style"], collection=collection)

    neck, torso = base.build_psx3ds_torso_and_neck(name, spec, m_skin, m_front, m_back, collection=collection)
    if torso.data.uv_layers.active:
        for loop in torso.data.uv_layers.active.data:
            loop.uv.y = min(0.89, loop.uv.y * 0.93)
    arm_l = base.build_psx3ds_arm_and_hand(name, 1.0, spec, m_slv, m_cuff, m_skin, collection=collection)
    arm_r = base.build_psx3ds_arm_and_hand(name, -1.0, spec, m_slv, m_cuff, m_skin, collection=collection)
    legs  = base.build_psx3ds_legs_and_shoes(name, spec, m_pants, m_shoe, m_sole, collection=collection)

    rigids = [(hd["head"], "Head")] + [(o, "Head") for o in hd["ears"] + hd["hair"]]
    if cfg.get("bag"):
        b_col, b_str, b_sz, b_side = cfg["bag"]
        m_bag = base.make_psx_mat(f"PSX3DS_{name}_Bag", color=base.srgb(*b_col), roughness=0.76, specular=0.14)
        m_bst = base.make_psx_mat(f"PSX3DS_{name}_BagSt", color=base.srgb(*b_str), roughness=0.74, specular=0.14)
        hj = arm_r["joints"]["wrist"] if b_side == "R" else arm_l["joints"]["wrist"]
        bx = hj.x + (-0.05 if b_side == "R" else 0.05)
        bz = hj.z - b_sz[2] * 0.5 - 0.13
        bag_objs = add_hand_bag(f"{name}_Bag", (bx, hj.y - 0.02, bz), b_sz, m_bag, m_bst, collection)
        rigids.extend([(bo, f"Hand_{b_side}") for bo in bag_objs])

    skinned = ([neck, torso]
               + [arm_l["sleeve"], arm_l["cuff"], arm_l["hand"]]
               + [arm_r["sleeve"], arm_r["cuff"], arm_r["hand"]]
               + legs)
    arm_obj = base.build_and_bind_rig(name, spec, arm_l["joints"], arm_r["joints"], skinned, rigids, collection=collection)
    apply_walk_loop(arm_obj, anim_name="Walk_Loop", frames=32, stride_deg=cfg["stride"], arm_deg=cfg["arm_sw"])
    return arm_obj


CITIZENS = [
    {
        "name": "JPStudent",
        "out_dir": DIR_STUDENT,
        "glb_name": "npc_jp_student_psx3ds.glb",
        "tex_dir": os.path.join(DIR_STUDENT, "textures"),
        "face_tex": os.path.join(ADULT_TEX, "tex_adult_face_512.png"),
        "skin_tex": os.path.join(ADULT_TEX, "tex_adult_skin_256.png"),
        "use_adult_head": True,
        "hair_style": "driver_cap",
        "cuff_rgb": (236, 238, 240),
        "shoe_rgb": (58, 36, 26),
        "bag": ((24, 34, 54), (16, 22, 36), (0.08, 0.30, 0.22), "R"),
        "stride": 18.0, "arm_sw": 16.0,
        "lm_cfg": {},
        "spec": {
            "h": 1.57, "head_rx": 0.106, "head_ry": 0.121, "head_rz": 0.138, "z_head": 1.388,
            "neck_r": 0.043, "z_shoulder": 1.212, "z_chest": 1.090, "z_waist": 0.918,
            "z_hip": 0.790, "z_crotch": 0.725, "z_knee": 0.415, "z_ankle": 0.084,
            "shoulder_w": 0.352, "chest_w": 0.302, "waist_w": 0.252, "hip_w": 0.292,
            "chest_d": 0.192, "waist_d": 0.172, "hip_d": 0.194,
            "shoulder_x": 0.154, "arm_len": 0.472, "arm_r": 0.040, "hand_len": 0.140,
            "leg_x": 0.078, "thigh_r": 0.066, "knee_r": 0.050, "calf_r": 0.052, "ankle_r": 0.037,
            "shoe_len": 0.236, "shoe_w": 0.090, "shoe_h": 0.074,
        },
    },
    {
        "name": "JPShopper",
        "out_dir": DIR_SHOPPER,
        "glb_name": "npc_jp_shopper_psx3ds.glb",
        "tex_dir": os.path.join(DIR_SHOPPER, "textures"),
        "face_tex": os.path.join(WOMAN_TEX, "tex_adult_face_512.png"),
        "skin_tex": os.path.join(WOMAN_TEX, "tex_adult_skin_256.png"),
        "use_adult_head": False,
        "hair_style": "bob_woman",
        "cuff_rgb": (236, 230, 218),
        "shoe_rgb": (118, 86, 62),
        "bag": ((228, 218, 198), (156, 134, 108), (0.09, 0.25, 0.22), "R"),
        "stride": 17.0, "arm_sw": 14.0,
        "lm_cfg": {
            "v_mid": 0.550, "v_span": 0.420, "u_span": 0.295,
            "v_brow": 0.680, "v_eye": 0.595, "v_nose_tip": 0.440, "v_nostril": 0.415,
            "v_lip_up": 0.340, "v_lip_mid": 0.318, "v_lip_lo": 0.285, "v_chin": 0.165,
            "female": True,
        },
        "spec": {
            "h": 1.59, "head_rx": 0.105, "head_ry": 0.119, "head_rz": 0.139, "z_head": 1.405,
            "neck_r": 0.041, "z_shoulder": 1.228, "z_chest": 1.104, "z_waist": 0.930,
            "z_hip": 0.800, "z_crotch": 0.736, "z_knee": 0.418, "z_ankle": 0.084,
            "shoulder_w": 0.340, "chest_w": 0.298, "waist_w": 0.244, "hip_w": 0.306,
            "chest_d": 0.194, "waist_d": 0.168, "hip_d": 0.200,
            "shoulder_x": 0.149, "arm_len": 0.472, "arm_r": 0.039, "hand_len": 0.136,
            "leg_x": 0.079, "thigh_r": 0.068, "knee_r": 0.050, "calf_r": 0.052, "ankle_r": 0.036,
            "shoe_len": 0.226, "shoe_w": 0.086, "shoe_h": 0.070,
        },
    },
    {
        "name": "JPElder",
        "out_dir": DIR_ELDER,
        "glb_name": "npc_jp_elder_psx3ds.glb",
        "tex_dir": os.path.join(DIR_ELDER, "textures"),
        "face_tex": os.path.join(ADULT_TEX, "tex_adult_face_512.png"),
        "skin_tex": os.path.join(ADULT_TEX, "tex_adult_skin_256.png"),
        "use_adult_head": True,
        "hair_style": "adult_layered",
        "cuff_rgb": (146, 134, 118),
        "shoe_rgb": (64, 48, 38),
        "bag": None,
        "stride": 15.0, "arm_sw": 12.0,
        "lm_cfg": {
            "v_mid": 0.515, "v_span": 0.425, "u_span": 0.305,
            "v_brow": 0.650, "v_eye": 0.560, "v_nose_tip": 0.400, "v_nostril": 0.380,
            "v_lip_up": 0.295, "v_lip_mid": 0.275, "v_lip_lo": 0.245, "v_chin": 0.115,
            "female": False,
        },
        "spec": {
            "h": 1.63, "head_rx": 0.110, "head_ry": 0.125, "head_rz": 0.142, "z_head": 1.440,
            "neck_r": 0.046, "z_shoulder": 1.258, "z_chest": 1.132, "z_waist": 0.950,
            "z_hip": 0.822, "z_crotch": 0.755, "z_knee": 0.432, "z_ankle": 0.088,
            "shoulder_w": 0.376, "chest_w": 0.326, "waist_w": 0.290, "hip_w": 0.314,
            "chest_d": 0.212, "waist_d": 0.198, "hip_d": 0.208,
            "shoulder_x": 0.164, "arm_len": 0.488, "arm_r": 0.043, "hand_len": 0.144,
            "leg_x": 0.082, "thigh_r": 0.070, "knee_r": 0.053, "calf_r": 0.055, "ankle_r": 0.039,
            "shoe_len": 0.246, "shoe_w": 0.094, "shoe_h": 0.076,
        },
    },
]

# Export each standalone rigged walking citizen .glb!
for cfg in CITIZENS:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    col = bpy.data.collections.new(cfg["name"])
    sc.collection.children.link(col)
    build_citizen(cfg, col)
    bpy.ops.object.select_all(action="SELECT")
    glb = os.path.join(cfg["out_dir"], cfg["glb_name"])
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_apply=False, export_animations=True)
    tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in sc.objects if o.type == "MESH")
    print(f"Exported {glb} ({os.path.getsize(glb)/1024:.1f} KB, {tris} tris)")

# --- 3-CITIZEN WALKING LINEUP QA RENDER ---
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = bpy.data.collections.new("CitizensLineup")
sc.collection.children.link(col)
for idx, (cfg, x_pos, fr_off) in enumerate([(CITIZENS[0], -0.95, 6), (CITIZENS[1], 0.0, 22), (CITIZENS[2], 0.95, 10)]):
    arm = build_citizen(cfg, col)
    arm.location = (x_pos, 0.0, 0.0)
    arm.rotation_euler = (0.0, 0.0, math.radians(-14 + idx * 14))
sc.frame_set(6)

m_flr = base.make_psx_mat("Show_Sidewalk", color=base.srgb(154, 150, 144), roughness=0.86, specular=0.10)
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.scale(bm, vec=(12.0, 12.0, 0.1), verts=bm.verts)
bmesh.ops.translate(bm, vec=(0, 0, -0.05), verts=bm.verts)
base.create_obj("Show_Floor", bm, mat=m_flr, collection=col)

world = bpy.data.worlds.new("CitSky")
sc.world = world
world.use_nodes = True
wt = world.node_tree
wt.nodes.clear()
w_out = wt.nodes.new("ShaderNodeOutputWorld")
w_bg  = wt.nodes.new("ShaderNodeBackground")
w_env = wt.nodes.new("ShaderNodeTexEnvironment")
cs_names = [i.identifier for i in bpy.data.images.new("_tmp", 1, 1).colorspace_settings.bl_rna.properties["name"].enum_items]
im = bpy.data.images.load(HDRI_DAY, check_existing=True)
im.colorspace_settings.name = "Linear Rec.709" if "Linear Rec.709" in cs_names else "Linear"
w_env.image = im
wt.links.new(w_env.outputs["Color"], w_bg.inputs["Color"])
w_bg.inputs["Strength"].default_value = 1.15
wt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

sd = bpy.data.lights.new("Sun_Cit", type="SUN")
sd.energy = 3.0
sd.color = (1.0, 0.96, 0.90)
so = bpy.data.objects.new("Sun_Cit", sd)
sc.collection.objects.link(so)
so.rotation_euler = (math.radians(46), math.radians(10), math.radians(-28))

cd = bpy.data.cameras.new("Cam_Cit")
co = bpy.data.objects.new("Cam_Cit", cd)
sc.collection.objects.link(co)
sc.camera = co
co.location = Vector((0.0, -3.55, 1.05))
co.rotation_euler = (Vector((0.0, 0.0, 0.86)) - co.location).to_track_quat("-Z", "Y").to_euler()
cd.lens = 45.0

sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 36
sc.cycles.use_denoising = True
sc.render.resolution_x = 1280
sc.render.resolution_y = 720
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
sc.render.filepath = os.path.join(RENDERS, "render_jp_citizens_lineup.png")
bpy.ops.render.render(write_still=True)
print("ALL 3 WALKING JAPANESE CITIZENS BUILT & QA-RENDERED!")
