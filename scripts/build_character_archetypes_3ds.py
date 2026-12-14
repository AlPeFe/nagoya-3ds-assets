#!/usr/bin/env python3
"""
Blender 5.3 Headless Generator (v2 — Sculpted Organic Proportions):
Clean 3DS / Pokemon-Style Character Base Canvas ("Monigote") Library
6 Rigged Quad-Topology Archetypes (Male & Female x Child, Teen, Adult):
  - base_child_male    (1.10m)
  - base_child_female  (1.06m)
  - base_teen_male     (1.52m)
  - base_teen_female   (1.46m)
  - base_adult_male    (1.78m)
  - base_adult_female  (1.66m)

Key improvements in v2:
  - True orthonormal Frenet frames along curved A-pose arms (natural close-to-body arc like reference!)
  - Plump, soft, rounded mitten hands with sculpted curved thumbs (no pointy claws!)
  - Smooth curved hip-to-thigh pelvic arch + Catmull-Clark radius compensation for organic fullness
  - Clear, tasteful Male vs Female silhouettes across Child, Teen & Adult
  - Clean 0-warning GLB export (~2,400 tris game-ready Subsurf L1 + live Mirror/Subsurf L2 cages in .blend)
  - Studio clay turnaround lighting (front, 3/4, and side-by-side scale check on Sakae-machi Main Street!)
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector

REPO_ROOT  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR    = os.path.join(REPO_ROOT, "assets", "characters_base")
RENDER_DIR = os.path.join(REPO_ROOT, "renders")
STREET_GLB = os.path.join(REPO_ROOT, "assets", "scene_pokemon_main_street", "scene_pokemon_main_street.glb")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---------------------------------------------------------------------------
# 1. ARCHETYPE PROPORTIONS (Catmull-Clark Compensated for Plump Organic Form)
# ---------------------------------------------------------------------------

ARCHETYPES = [
    {
        "id": "base_child_male",
        "head_r": (0.205, 0.195, 0.205), "chin_taper": 0.03,
        "neck_r": 0.056, "neck_h": 0.028,
        "shoulder_w": 0.170,
        "chest_w": 0.158, "chest_df": 0.122, "chest_db": 0.114, "bust_boost": 0.0,
        "waist_w": 0.152, "waist_df": 0.122, "waist_db": 0.114,
        "hip_w":   0.162, "hip_df":   0.124, "hip_db":   0.122,
        "crotch_z": 0.35, "hip_z": 0.43, "waist_z": 0.53,
        "rib_z": 0.61, "arm_bot_z": 0.645, "arm_top_z": 0.725, "neck_z": 0.742,
        "arm_out": 0.145, "arm_drop": 0.295, "arm_r": 0.050, "wrist_r": 0.038, "hand_s": 0.92,
        "leg_cx": 0.092, "thigh_r": 0.076, "knee_r": 0.062, "calf_r": 0.060, "ankle_r": 0.048,
        "foot_len": 0.135, "foot_w": 0.058, "foot_h": 0.056,
    },
    {
        "id": "base_child_female",
        "head_r": (0.200, 0.190, 0.200), "chin_taper": 0.05,
        "neck_r": 0.050, "neck_h": 0.028,
        "shoulder_w": 0.152,
        "chest_w": 0.144, "chest_df": 0.112, "chest_db": 0.106, "bust_boost": 0.0,
        "waist_w": 0.134, "waist_df": 0.108, "waist_db": 0.104,
        "hip_w":   0.158, "hip_df":   0.116, "hip_db":   0.120,
        "crotch_z": 0.34, "hip_z": 0.42, "waist_z": 0.515,
        "rib_z": 0.59, "arm_bot_z": 0.625, "arm_top_z": 0.698, "neck_z": 0.715,
        "arm_out": 0.135, "arm_drop": 0.285, "arm_r": 0.045, "wrist_r": 0.034, "hand_s": 0.86,
        "leg_cx": 0.086, "thigh_r": 0.072, "knee_r": 0.057, "calf_r": 0.055, "ankle_r": 0.043,
        "foot_len": 0.126, "foot_w": 0.052, "foot_h": 0.052,
    },
    {
        "id": "base_teen_male",
        "head_r": (0.180, 0.174, 0.192), "chin_taper": 0.11,
        "neck_r": 0.062, "neck_h": 0.045,
        "shoulder_w": 0.228,
        "chest_w": 0.198, "chest_df": 0.132, "chest_db": 0.122, "bust_boost": 0.0,
        "waist_w": 0.162, "waist_df": 0.116, "waist_db": 0.112,
        "hip_w":   0.176, "hip_df":   0.124, "hip_db":   0.128,
        "crotch_z": 0.63, "hip_z": 0.73, "waist_z": 0.875,
        "rib_z": 0.995, "arm_bot_z": 1.045, "arm_top_z": 1.145, "neck_z": 1.168,
        "arm_out": 0.165, "arm_drop": 0.445, "arm_r": 0.058, "wrist_r": 0.042, "hand_s": 1.00,
        "leg_cx": 0.104, "thigh_r": 0.090, "knee_r": 0.068, "calf_r": 0.068, "ankle_r": 0.050,
        "foot_len": 0.175, "foot_w": 0.064, "foot_h": 0.064,
    },
    {
        "id": "base_teen_female",
        "head_r": (0.174, 0.168, 0.186), "chin_taper": 0.13,
        "neck_r": 0.052, "neck_h": 0.045,
        "shoulder_w": 0.186,
        "chest_w": 0.166, "chest_df": 0.120, "chest_db": 0.106, "bust_boost": 0.032,
        "waist_w": 0.124, "waist_df": 0.096, "waist_db": 0.096,
        "hip_w":   0.190, "hip_df":   0.122, "hip_db":   0.138,
        "crotch_z": 0.61, "hip_z": 0.71, "waist_z": 0.855,
        "rib_z": 0.960, "arm_bot_z": 1.005, "arm_top_z": 1.095, "neck_z": 1.118,
        "arm_out": 0.155, "arm_drop": 0.420, "arm_r": 0.049, "wrist_r": 0.036, "hand_s": 0.90,
        "leg_cx": 0.096, "thigh_r": 0.086, "knee_r": 0.061, "calf_r": 0.060, "ankle_r": 0.044,
        "foot_len": 0.158, "foot_w": 0.056, "foot_h": 0.058,
    },
    {
        "id": "base_adult_male",
        "head_r": (0.172, 0.168, 0.188), "chin_taper": 0.15,
        "neck_r": 0.072, "neck_h": 0.056,
        "shoulder_w": 0.272,
        "chest_w": 0.232, "chest_df": 0.152, "chest_db": 0.138, "bust_boost": 0.0,
        "waist_w": 0.186, "waist_df": 0.128, "waist_db": 0.124,
        "hip_w":   0.198, "hip_df":   0.136, "hip_db":   0.142,
        "crotch_z": 0.77, "hip_z": 0.89, "waist_z": 1.06,
        "rib_z": 1.21, "arm_bot_z": 1.27, "arm_top_z": 1.388, "neck_z": 1.416,
        "arm_out": 0.185, "arm_drop": 0.540, "arm_r": 0.068, "wrist_r": 0.048, "hand_s": 1.10,
        "leg_cx": 0.118, "thigh_r": 0.104, "knee_r": 0.078, "calf_r": 0.078, "ankle_r": 0.056,
        "foot_len": 0.205, "foot_w": 0.072, "foot_h": 0.070,
    },
    {
        "id": "base_adult_female",
        "head_r": (0.165, 0.162, 0.182), "chin_taper": 0.16,
        "neck_r": 0.056, "neck_h": 0.054,
        "shoulder_w": 0.208,
        "chest_w": 0.182, "chest_df": 0.130, "chest_db": 0.112, "bust_boost": 0.048,
        "waist_w": 0.130, "waist_df": 0.100, "waist_db": 0.100,
        "hip_w":   0.214, "hip_df":   0.132, "hip_db":   0.154,
        "crotch_z": 0.73, "hip_z": 0.85, "waist_z": 1.01,
        "rib_z": 1.135, "arm_bot_z": 1.185, "arm_top_z": 1.288, "neck_z": 1.314,
        "arm_out": 0.168, "arm_drop": 0.495, "arm_r": 0.054, "wrist_r": 0.039, "hand_s": 0.96,
        "leg_cx": 0.106, "thigh_r": 0.096, "knee_r": 0.066, "calf_r": 0.065, "ankle_r": 0.046,
        "foot_len": 0.180, "foot_w": 0.060, "foot_h": 0.062,
    },
]


# ---------------------------------------------------------------------------
# 2. CLEAN NEUTRAL SATIN CLAY MATERIAL (Matching Reference Mannequin!)
# ---------------------------------------------------------------------------

def make_clay_material():
    mat = bpy.data.materials.new("Canvas_Clay_Neutral")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.88, 0.89, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.30
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.48
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05
    return mat


M_CLAY = make_clay_material()


# ---------------------------------------------------------------------------
# 3. SCULPTED QUAD-TOPOLOGY BODY + FRENET-CURVED A-POSE ARMS & MITTEN HANDS
# ---------------------------------------------------------------------------

def make_half_ring(bm, z, rx, df, db, front_boost=0.0):
    return [
        bm.verts.new((0.0,       -df - front_boost * 0.45, z)),
        bm.verts.new((rx * 0.74, -df * 0.74 - front_boost, z)),
        bm.verts.new((rx,         0.0,                     z)),
        bm.verts.new((rx * 0.74,  db * 0.74,               z)),
        bm.verts.new((0.0,        db,                      z)),
    ]


def bridge_open(bm, r_bot, r_top):
    return [bm.faces.new((r_bot[i], r_bot[i + 1], r_top[i + 1], r_top[i])) for i in range(len(r_bot) - 1)]


def frenet_ring_6(bm, center, tangent, r_fb, r_io):
    """Build a 6-vertex elliptical ring cleanly perpendicular to `tangent`,
    matching arm_socket ordering:
    0: front-in, 1: inner-bottom, 2: back-in, 3: back-out, 4: outer-top, 5: front-out.
    """
    t = tangent.normalized()
    # Local Y points back (+Y world projected perpendicular to t)
    b_back = Vector((0.0, 1.0, 0.0))
    b_back = (b_back - t * b_back.dot(t)).normalized()
    # Local outward-top vector perpendicular to both t and b_back
    n_out = b_back.cross(t).normalized()
    if n_out.x < 0:
        n_out = -n_out
    # 6 vertices around ellipse in (n_out, b_back) plane:
    # 0: (-0.5 n, -0.866 b), 1: (-1.0 n, 0), 2: (-0.5 n, +0.866 b),
    # 3: (+0.5 n, +0.866 b), 4: (+1.0 n, 0), 5: (+0.5 n, -0.866 b)
    c60, s60 = 0.5, 0.8660254
    offsets = [
        (-c60 * r_io, -s60 * r_fb),
        (-1.0 * r_io,  0.0),
        (-c60 * r_io,  s60 * r_fb),
        ( c60 * r_io,  s60 * r_fb),
        ( 1.0 * r_io,  0.0),
        ( c60 * r_io, -s60 * r_fb),
    ]
    return [bm.verts.new(center + n_out * on + b_back * ob) for on, ob in offsets]


def build_body_half_mesh(p):
    mesh = bpy.data.meshes.new(p["id"] + "_Body_Mesh")
    bm = bmesh.new()

    # --- A. ORGANIC TORSO STACK ---
    r_crotch  = make_half_ring(bm, p["crotch_z"],  p["hip_w"] * 0.90,   p["hip_df"] * 0.84,   p["hip_db"] * 0.88)
    r_hip     = make_half_ring(bm, p["hip_z"],     p["hip_w"],          p["hip_df"],          p["hip_db"])
    r_waist   = make_half_ring(bm, p["waist_z"],   p["waist_w"],        p["waist_df"],        p["waist_db"])
    r_rib     = make_half_ring(bm, p["rib_z"],     p["chest_w"] * 0.94, p["chest_df"] * 0.96, p["chest_db"] * 0.96, front_boost=p["bust_boost"] * 0.65)
    r_arm_bot = make_half_ring(bm, p["arm_bot_z"], p["chest_w"],        p["chest_df"],        p["chest_db"],        front_boost=p["bust_boost"])
    r_arm_top = make_half_ring(bm, p["arm_top_z"], p["shoulder_w"],     p["chest_df"] * 0.78, p["chest_db"] * 0.82)
    r_neck_b  = make_half_ring(bm, p["neck_z"],    p["neck_r"] * 1.18,  p["neck_r"] * 1.14,   p["neck_r"] * 1.14)
    r_neck_t  = make_half_ring(bm, p["neck_z"] + p["neck_h"], p["neck_r"], p["neck_r"], p["neck_r"])

    bridge_open(bm, r_crotch,  r_hip)
    bridge_open(bm, r_hip,     r_waist)
    bridge_open(bm, r_waist,   r_rib)
    bridge_open(bm, r_rib,     r_arm_bot)
    f_shldr = bridge_open(bm, r_arm_bot, r_arm_top)
    bridge_open(bm, r_arm_top, r_neck_b)
    bridge_open(bm, r_neck_b,  r_neck_t)

    # Cap neck top inside head socket
    v_nc = bm.verts.new((0.0, 0.0, p["neck_z"] + p["neck_h"] + 0.015))
    bm.faces.new((r_neck_t[0], r_neck_t[1], r_neck_t[2], v_nc))
    bm.faces.new((v_nc, r_neck_t[2], r_neck_t[3], r_neck_t[4]))

    # --- B. GRACEFUL CURVED A-POSE ARM (TRUE FRENET FRAMES + PLUMP MITTEN HAND!) ---
    bm.faces.remove(f_shldr[1])
    bm.faces.remove(f_shldr[2])
    arm_socket = [r_arm_bot[1], r_arm_bot[2], r_arm_bot[3], r_arm_top[3], r_arm_top[2], r_arm_top[1]]
    sh_c = sum((v.co for v in arm_socket), Vector((0, 0, 0))) / 6.0

    ao = p["arm_out"]
    ad = p["arm_drop"]
    ar = p["arm_r"]
    wr = p["wrist_r"]

    # Smooth curved arm spine (gracefully sweeps outward at shoulder then gently down like reference!)
    arm_pts = [
        sh_c,
        sh_c + Vector((ao * 0.40,  0.004, -ad * 0.14)),  # 1 Deltoid smooth slope
        sh_c + Vector((ao * 0.70,  0.010, -ad * 0.32)),  # 2 Upper arm
        sh_c + Vector((ao * 0.86,  0.018, -ad * 0.54)),  # 3 Elbow (gentle natural bend)
        sh_c + Vector((ao * 0.95,  0.008, -ad * 0.78)),  # 4 Forearm
        sh_c + Vector((ao * 1.00, -0.008, -ad * 1.00)),  # 5 Wrist (hangs close & naturally at thigh!)
    ]
    arm_rads = [
        (ar * 1.14, ar * 1.14),
        (ar * 0.98, ar * 0.98),
        (ar * 0.90, ar * 0.90),
        ((ar + wr) * 0.52, (ar + wr) * 0.50),
        (wr, wr * 0.95),
    ]

    prev_loop = arm_socket
    for idx_a in range(1, len(arm_pts)):
        p_cur = arm_pts[idx_a]
        if idx_a < len(arm_pts) - 1:
            tang = (arm_pts[idx_a + 1] - arm_pts[idx_a - 1]).normalized()
        else:
            tang = (arm_pts[idx_a] - arm_pts[idx_a - 1]).normalized()
        rfb, rio = arm_rads[idx_a - 1]
        ring = frenet_ring_6(bm, p_cur, tang, rfb, rio)
        for i in range(6):
            j = (i + 1) % 6
            bm.faces.new((prev_loop[i], ring[i], ring[j], prev_loop[j]))
        prev_loop = ring

    # --- Sculpted Plump Mitten Hand (Reference Silhouette: Soft Paddle + Curved Thumb!) ---
    hs = p["hand_s"]
    w_pos = arm_pts[-1]
    h_tang = Vector((0.18, -0.04, -0.98)).normalized()

    # Palm mid (plump & soft, slightly wider inner-outer, rounded thickness front-back)
    p1_pos = w_pos + h_tang * (0.046 * hs)
    palm_r1 = frenet_ring_6(bm, p1_pos, h_tang, 0.032 * hs, 0.044 * hs)
    hand_faces = []
    for i in range(6):
        j = (i + 1) % 6
        hand_faces.append(bm.faces.new((prev_loop[i], palm_r1[i], palm_r1[j], prev_loop[j])))

    # Mitten fingers (curving slightly inward, rounded plump pad — NOT a pointy claw!)
    f_tang1 = Vector((0.10, -0.05, -0.99)).normalized()
    p2_pos = p1_pos + f_tang1 * (0.046 * hs)
    palm_r2 = frenet_ring_6(bm, p2_pos, f_tang1, 0.027 * hs, 0.036 * hs)

    f_tang2 = Vector((-0.04, -0.06, -0.99)).normalized()
    p3_pos = p2_pos + f_tang2 * (0.034 * hs)
    palm_r3 = frenet_ring_6(bm, p3_pos, f_tang2, 0.020 * hs, 0.024 * hs)

    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new((palm_r1[i], palm_r2[i], palm_r2[j], palm_r1[j]))
        bm.faces.new((palm_r2[i], palm_r3[i], palm_r3[j], palm_r2[j]))
    bm.faces.new((palm_r3[0], palm_r3[1], palm_r3[2], palm_r3[3]))
    bm.faces.new((palm_r3[0], palm_r3[3], palm_r3[4], palm_r3[5]))

    # Plump Soft Thumb extruded from inner-front palm face (hand_faces[0])!
    # hand_faces[0] verts: prev_loop[0], palm_r1[0], palm_r1[1], prev_loop[1]
    t_base = [prev_loop[0], palm_r1[0], palm_r1[1], prev_loop[1]]
    bm.faces.remove(hand_faces[0])
    tb_c = sum((v.co for v in t_base), Vector((0, 0, 0))) / 4.0

    # Thumb base & blunt rounded tip curving softly inward & down like reference image
    t1_c = tb_c + Vector((-0.034 * hs, -0.010 * hs, -0.026 * hs))
    t2_c = t1_c + Vector((-0.016 * hs, -0.008 * hs, -0.030 * hs))
    r_th1, r_th2 = 0.020 * hs, 0.015 * hs
    t_r1 = [
        bm.verts.new(t1_c + Vector(( 0.004 * hs, -r_th1,  r_th1))),
        bm.verts.new(t1_c + Vector((-0.004 * hs, -r_th1, -r_th1))),
        bm.verts.new(t1_c + Vector((-0.004 * hs,  r_th1, -r_th1))),
        bm.verts.new(t1_c + Vector(( 0.004 * hs,  r_th1,  r_th1))),
    ]
    t_r2 = [
        bm.verts.new(t2_c + Vector(( 0.003 * hs, -r_th2,  r_th2))),
        bm.verts.new(t2_c + Vector((-0.003 * hs, -r_th2, -r_th2))),
        bm.verts.new(t2_c + Vector((-0.003 * hs,  r_th2, -r_th2))),
        bm.verts.new(t2_c + Vector(( 0.003 * hs,  r_th2,  r_th2))),
    ]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((t_base[i], t_r1[i], t_r1[j], t_base[j]))
        bm.faces.new((t_r1[i],   t_r2[i], t_r2[j], t_r1[j]))
    bm.faces.new((t_r2[0], t_r2[1], t_r2[2], t_r2[3]))

    # --- C. ORGANIC CURVED PELVIC ARCH + FULL LEGS + FLAT-PLANTED ROUNDED FEET ---
    cz = p["crotch_z"]
    # Soft arched crotch bridge (smooth inverted-U arch like reference image!)
    v_crotch_mid = bm.verts.new((0.0, 0.0, cz + 0.012))
    v_inner_leg  = bm.verts.new((max(0.020, p["leg_cx"] - p["thigh_r"] * 0.82), 0.0, cz - 0.048))
    bm.faces.new((r_crotch[0], v_crotch_mid, v_inner_leg, r_crotch[1]))
    bm.faces.new((v_crotch_mid, r_crotch[4], r_crotch[3], v_inner_leg))

    leg_socket = [r_crotch[1], r_crotch[2], r_crotch[3], v_inner_leg]
    lcx = p["leg_cx"]
    tr, kr, cr, anr = p["thigh_r"], p["knee_r"], p["calf_r"], p["ankle_r"]
    fh = p["foot_h"]

    leg_stations = [
        (cz * 0.84, lcx,         0.002, tr,              tr * 1.02),       # Upper thigh (soft round)
        (cz * 0.62, lcx * 0.99,  0.004, (tr + kr) * 0.52, (tr + kr) * 0.52),
        (cz * 0.45, lcx * 0.98, -0.004, kr,              kr * 1.00),       # Knee
        (cz * 0.27, lcx * 0.98,  0.012, cr,              cr * 1.04),       # Calf curve
        (fh + 0.032, lcx * 0.98, 0.004, anr,             anr * 1.04),      # Ankle
        (0.0,        lcx * 0.98, 0.008, p["foot_w"],     p["foot_w"] * 1.08),  # Heel planted on Z=0
    ]

    prev_l = leg_socket
    for idx_s, (lz, lx, ly, rx_l, ry_l) in enumerate(leg_stations):
        ring = [
            bm.verts.new((lx,        ly - ry_l, lz)),
            bm.verts.new((lx + rx_l, ly,        lz)),
            bm.verts.new((lx,        ly + ry_l, lz)),
            bm.verts.new((lx - rx_l, ly,        lz)),
        ]
        step_faces = [bm.faces.new((prev_l[i], prev_l[(i + 1) % 4], ring[(i + 1) % 4], ring[i])) for i in range(4)]
        if idx_s == len(leg_stations) - 1:
            bm.faces.new((ring[0], ring[3], ring[2], ring[1]))
            foot_ankle_ring = prev_l
            foot_sole_ring = ring
            foot_front_faces = (step_faces[0], step_faces[3])
        prev_l = ring

    # Sculpted Soft Rounded Foot (flat sole at Z=0.0, gentle outward toe angle like reference!)
    bm.faces.remove(foot_front_faces[0])
    bm.faces.remove(foot_front_faces[1])
    f_open = [foot_ankle_ring[3], foot_ankle_ring[0], foot_ankle_ring[1],
              foot_sole_ring[1],  foot_sole_ring[0],  foot_sole_ring[3]]

    fl, fw = p["foot_len"], p["foot_w"]
    lx_f = lcx * 1.02
    y_ank = -anr

    f_mid = [
        bm.verts.new((lx_f - fw * 0.95, y_ank - fl * 0.45, fh * 0.80)),
        bm.verts.new((lx_f + fw * 0.05, y_ank - fl * 0.48, fh * 0.96)),
        bm.verts.new((lx_f + fw * 1.08, y_ank - fl * 0.45, fh * 0.80)),
        bm.verts.new((lx_f + fw * 1.10, y_ank - fl * 0.45, 0.0)),
        bm.verts.new((lx_f + fw * 0.05, y_ank - fl * 0.48, 0.0)),
        bm.verts.new((lx_f - fw * 0.95, y_ank - fl * 0.45, 0.0)),
    ]
    f_toe = [
        bm.verts.new((lx_f - fw * 0.68, y_ank - fl * 0.88, fh * 0.50)),
        bm.verts.new((lx_f + fw * 0.14, y_ank - fl * 0.98, fh * 0.58)),
        bm.verts.new((lx_f + fw * 0.92, y_ank - fl * 0.86, fh * 0.50)),
        bm.verts.new((lx_f + fw * 0.94, y_ank - fl * 0.86, 0.0)),
        bm.verts.new((lx_f + fw * 0.14, y_ank - fl * 0.98, 0.0)),
        bm.verts.new((lx_f - fw * 0.68, y_ank - fl * 0.88, 0.0)),
    ]
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new((f_open[i], f_mid[i], f_mid[j], f_open[j]))
        bm.faces.new((f_mid[i],  f_toe[i], f_toe[j], f_mid[j]))
    bm.faces.new((f_toe[0], f_toe[1], f_toe[4], f_toe[5]))
    bm.faces.new((f_toe[1], f_toe[2], f_toe[3], f_toe[4]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.materials.append(M_CLAY)
    return mesh


def build_head_mesh(p):
    mesh = bpy.data.meshes.new(p["id"] + "_Head_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=2, use_grid_fill=True)

    hrx, hry, hrz = p["head_r"]
    ct = p["chin_taper"]
    head_cz = p["neck_z"] + p["neck_h"] + hrz * 0.86

    for v in bm.verts:
        d = v.co.normalized()
        taper = 1.0
        if d.z < 0.0:
            taper = 1.0 - ct * ((-d.z) ** 1.4) * (1.0 - 0.35 * max(0.0, -d.y))
        x = d.x * hrx * taper
        y = d.y * hry * (1.0 - ct * 0.30 * max(0.0, -d.z))
        z = d.z * hrz
        if d.z < -0.35 and d.y < 0.0:
            z -= ct * 0.05 * (-d.z - 0.35) * (-d.y)
        v.co = Vector((x, y, head_cz + z))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.materials.append(M_CLAY)
    return mesh


# ---------------------------------------------------------------------------
# 4. HUMANOID ARMATURE RIG BUILDER (Aligned Exactly to New Curved A-Pose!)
# ---------------------------------------------------------------------------

def build_humanoid_rig(p, col):
    arm_data = bpy.data.armatures.new(p["id"] + "_Rig")
    arm_obj = bpy.data.objects.new(p["id"] + "_Armature", arm_data)
    col.objects.link(arm_obj)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent is not None:
            b.parent = parent
            b.use_connect = connect
        return b

    cz, hz, wz, rz, az, nz = p["crotch_z"], p["hip_z"], p["waist_z"], p["rib_z"], p["arm_top_z"], p["neck_z"]
    head_top = nz + p["neck_h"] + p["head_r"][2] * 1.85

    b_hips  = add_bone("Hips",  (0, 0, hz), (0, 0, wz))
    b_spine = add_bone("Spine", (0, 0, wz), (0, 0, rz), b_hips, True)
    b_chest = add_bone("Chest", (0, 0, rz), (0, 0, nz), b_spine, True)
    b_neck  = add_bone("Neck",  (0, 0, nz), (0, 0, nz + p["neck_h"]), b_chest, True)
    add_bone("Head", (0, 0, nz + p["neck_h"]), (0, 0, head_top), b_neck, True)

    sh_z = (p["arm_bot_z"] + p["arm_top_z"]) * 0.5
    sh_x = p["shoulder_w"] * 0.85
    ao, ad = p["arm_out"], p["arm_drop"]
    lcx = p["leg_cx"]

    for side, sgn in [("L", 1.0), ("R", -1.0)]:
        b_sh = add_bone(f"Shoulder.{side}", (sgn * 0.04, 0, az - 0.02), (sgn * sh_x, 0, sh_z), b_chest, False)
        el_p = (sgn * (sh_x + ao * 0.88),  0.018, sh_z - ad * 0.52)
        wr_p = (sgn * (sh_x + ao * 1.02), -0.008, sh_z - ad * 1.00)
        hd_p = (sgn * (sh_x + ao * 1.04), -0.014, sh_z - ad * 1.00 - 0.11 * p["hand_s"])
        b_ua = add_bone(f"UpperArm.{side}", (sgn * sh_x, 0, sh_z), el_p, b_sh, True)
        b_la = add_bone(f"LowerArm.{side}", el_p, wr_p, b_ua, True)
        add_bone(f"Hand.{side}", wr_p, hd_p, b_la, True)

        b_ul = add_bone(f"UpperLeg.{side}", (sgn * lcx, 0, cz), (sgn * lcx * 0.98, -0.004, cz * 0.45), b_hips, False)
        b_ll = add_bone(f"LowerLeg.{side}", (sgn * lcx * 0.98, -0.004, cz * 0.45), (sgn * lcx * 0.98, 0.004, p["foot_h"] + 0.02), b_ul, True)
        add_bone(f"Foot.{side}", (sgn * lcx * 0.98, 0.004, p["foot_h"] + 0.02), (sgn * lcx * 1.02, -p["foot_len"], 0.02), b_ll, True)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


# ---------------------------------------------------------------------------
# 5. BUILD ALL 6 ARCHETYPES, CLEAN VALIDATE, RIG, EXPORT INDIVIDUAL GLBs & BLEND
# ---------------------------------------------------------------------------

# Clean even lineup spacing (zero arm overlap!)
x_slots = [-2.45, -1.55, -0.55, 0.45, 1.50, 2.55]
exported_roots = []

cage_col = bpy.data.collections.new("Editable_Cages")
scene.collection.children.link(cage_col)
cage_col.hide_viewport = True
cage_col.hide_render = True

for idx, p in enumerate(ARCHETYPES):
    col = bpy.data.collections.new(p["id"])
    scene.collection.children.link(col)

    body_mesh = build_body_half_mesh(p)
    body_obj  = bpy.data.objects.new(p["id"] + "_Body", body_mesh)
    col.objects.link(body_obj)

    m_mir = body_obj.modifiers.new("Mirror", "MIRROR")
    m_mir.use_axis[0] = True
    m_mir.use_clip = True
    m_mir.merge_threshold = 0.003

    # Save non-destructive Mirror + Subsurf L2 editable cage in .blend!
    cage_b = body_obj.copy()
    cage_b.data = body_obj.data.copy()
    cage_b.name = p["id"] + "_Cage_Body"
    c_sub = cage_b.modifiers.new("Subsurf", "SUBSURF")
    c_sub.levels = 2
    c_sub.render_levels = 2
    cage_b.location.x = x_slots[idx]
    cage_col.objects.link(cage_b)

    # Game-ready smooth Subsurf Level 1 (~2,400 tris — ideal 3DS/1080p character budget!)
    m_sub = body_obj.modifiers.new("Subsurf", "SUBSURF")
    m_sub.levels = 1
    m_sub.render_levels = 1

    head_mesh = build_head_mesh(p)
    head_obj  = bpy.data.objects.new(p["id"] + "_Head", head_mesh)
    col.objects.link(head_obj)

    cage_h = head_obj.copy()
    cage_h.data = head_obj.data.copy()
    cage_h.name = p["id"] + "_Cage_Head"
    ch_sub = cage_h.modifiers.new("Subsurf", "SUBSURF")
    ch_sub.levels = 2
    ch_sub.render_levels = 2
    cage_h.location.x = x_slots[idx]
    cage_col.objects.link(cage_h)

    h_sub = head_obj.modifiers.new("Subsurf", "SUBSURF")
    h_sub.levels = 1
    h_sub.render_levels = 1

    # Apply Mirror + Subsurf L1 cleanly
    for o in (body_obj, head_obj):
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        for mod in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)

    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    head_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    bpy.ops.object.join()
    body_obj.name = p["id"]
    body_obj.data.name = p["id"] + "_Mesh"

    # Weld mirror seam + validate geometry so glTF export has ZERO warnings!
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.001)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")

    min_z = min(v.co.z for v in body_obj.data.vertices)
    for v in body_obj.data.vertices:
        v.co.z -= min_z
    body_obj.data.validate(clean_customdata=False)
    body_obj.data.update()

    # Build and skin Humanoid Armature (limit to 4 bone influences per vertex for clean glTF/Godot!)
    arm_obj = build_humanoid_rig(p, col)
    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except Exception:
        bpy.ops.object.parent_set(type="ARMATURE_ENVELOPE")

    # Limit weights to 4 per vertex for 3DS / Godot GPU skinning
    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)

    # Export individual rigged .glb at origin!
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    body_obj.select_set(True)
    glb_path = os.path.join(OUT_DIR, f"{p['id']}.glb")
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=True)

    tris = sum(max(1, len(pl.vertices) - 2) for pl in body_obj.data.polygons)
    actual_h = max(v.co.z for v in body_obj.data.vertices)
    print(f"Exported {p['id']}.glb | height={actual_h:.2f}m | tris={tris} | size={os.path.getsize(glb_path)/1024:.1f} KB")

    arm_obj.location.x = x_slots[idx]
    exported_roots.append(arm_obj)


# Export combined lineup GLB
bpy.ops.object.select_all(action="DESELECT")
for arm in exported_roots:
    arm.select_set(True)
    for ch in arm.children:
        ch.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(OUT_DIR, "base_archetypes_lineup.glb"),
    export_format="GLB", use_selection=True
)


# ---------------------------------------------------------------------------
# 6. SCULPTURAL STUDIO CLAY LIGHTING & 2 TURNAROUND RENDERS
# ---------------------------------------------------------------------------

studio_col = bpy.data.collections.new("Studio_Backdrop_Lights")
scene.collection.children.link(studio_col)

# Soft cool mid-gray studio backdrop so white-clay silhouettes pop with crisp 3D depth!
world = bpy.data.worlds.new("Studio_Clay_Gray")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.36, 0.40, 0.46, 1.0)
bg.inputs["Strength"].default_value = 0.55

# Smooth studio floor with soft shadow contrast
fl_mesh = bpy.data.meshes.new("Studio_Floor_Mesh")
fl_obj  = bpy.data.objects.new("Studio_Floor", fl_mesh)
studio_col.objects.link(fl_obj)
bm_f = bmesh.new()
bmesh.ops.create_grid(bm_f, x_segments=1, y_segments=1, size=30.0)
bm_f.to_mesh(fl_mesh)
bm_f.free()
fl_mat = bpy.data.materials.new("Studio_Floor_Mat")
fl_mat.use_nodes = True
fl_mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.58, 0.61, 0.65, 1.0)
fl_mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.72
fl_obj.data.materials.append(fl_mat)

def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.size, ld.color = energy, size, color
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    studio_col.objects.link(lo)

# High-contrast sculptural 3-point clay lighting
add_area("Key_Light",  (-4.5, -5.2, 5.2), (0.0, 0.0, 0.9), 520.0, 3.2, (1.0, 0.98, 0.95))
add_area("Fill_Light", ( 5.2, -4.0, 2.4), (0.0, 0.0, 0.9), 110.0, 4.5, (0.82, 0.90, 1.0))
add_area("Rim_Light",  ( 0.5,  5.5, 4.2), (0.0, 0.0, 0.9), 340.0, 5.0, (0.96, 0.98, 1.0))

def add_cam(name, pos, target, lens=50.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    co = bpy.data.objects.new(name, cd)
    co.location = Vector(pos)
    co.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    studio_col.objects.link(co)
    return co

cam_front = add_cam("Cam_Studio_Front", (0.05, -8.8, 1.06), (0.05, 0.0, 0.92), lens=44.0)
cam_34    = add_cam("Cam_Studio_34",    (-5.2, -7.0, 1.55), (0.15, 0.0, 0.88), lens=44.0)

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x = 1440
scene.render.resolution_y = 720
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

# Save master editable .blend library!
blend_path = os.path.join(OUT_DIR, "pokemon_3ds_base_archetypes.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)

scene.camera = cam_front
scene.render.filepath = os.path.join(RENDER_DIR, "render_archetypes_front.png")
bpy.ops.render.render(write_still=True)

scene.camera = cam_34
scene.render.filepath = os.path.join(RENDER_DIR, "render_archetypes_34.png")
bpy.ops.render.render(write_still=True)

# Render 3: Scale Verification on Sakae-machi Main Street!
if os.path.exists(STREET_GLB):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=STREET_GLB)
    # Place all 6 archetypes cleanly along the open sidewalk in front of the Machiya & Bus!
    placements = [
        ("base_child_male.glb",   (-8.5, 5.10, 0.18),  0.18),
        ("base_child_female.glb", (-7.6, 5.05, 0.18),  0.10),
        ("base_teen_male.glb",    (-6.6, 5.15, 0.18),  0.05),
        ("base_teen_female.glb",  (-5.7, 5.10, 0.18), -0.08),
        ("base_adult_male.glb",   (-4.6, 4.45, 0.18), -0.15),
        ("base_adult_female.glb", (-3.5, 4.45, 0.18), -0.22),
    ]
    for fname, loc, rz in placements:
        before = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(OUT_DIR, fname))
        added = [o for o in sc.objects if o not in before and o.parent is None]
        for root in added:
            root.location = loc
            root.rotation_euler = (0.0, 0.0, rz)

    w = bpy.data.worlds.new("ScaleSky")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.58, 0.78, 0.95, 1.0)
    w.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.85

    sd = bpy.data.lights.new("Sun", type="SUN")
    sd.energy = 3.2
    sd.color = (1.0, 0.95, 0.86)
    so = bpy.data.objects.new("Sun", sd)
    so.rotation_euler = (math.radians(48), math.radians(14), math.radians(-36))
    sc.collection.objects.link(so)

    cd = bpy.data.cameras.new("CamScale")
    cd.lens = 35.0
    co = bpy.data.objects.new("CamScale", cd)
    co.location = Vector((-9.4, -2.8, 2.35))
    co.rotation_euler = (Vector((-4.8, 5.0, 1.25)) - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(co)
    sc.camera = co

    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 36
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 1280
    sc.render.resolution_y = 720
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = os.path.join(RENDER_DIR, "render_archetypes_street_scale.png")
    bpy.ops.render.render(write_still=True)

print("Done v2! All 6 archetypes + street scale check rendered.")
