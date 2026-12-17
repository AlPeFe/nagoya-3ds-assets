#!/usr/bin/env python3
"""
Shibuya Street Golfer — Urban Mini-Golf 3D Course Props & Rigged Golfer Hero
============================================================================
Generates crisp PS2 Street Golfer x Dreamcast Shenmue textures (PIL) and models
all urban street-golf 3D assets + our rigged 3d-character Shibuya Street Golfer
with 5 real Blender-baked skeletal golf animations in Blender 5.3!

Outputs (assets/street_golf/):
  1. golfer_shibuya_psx3ds.glb  — Playable Shibuya Street Golfer + sculpted 3D Driver
                                  parented in right hand + 5 NLA skeletal actions:
                                  Golf_Address, Golf_Backswing, Golf_Swing,
                                  Golf_Putt, Golf_Celebrate!
  2. golf_green_pad.glb         — Octagonal mowed artificial-turf urban green pad
                                  (R=5.4m), rubber curb skirt, sunken cup hole,
                                  checkered flagstick & SHIBUYA HOLE pennant flag!
  3. golf_tee_mat.glb           — Urban driving-range rubber tee mat + tee markers
  4. golf_sponsor_board.glb     — Street Golfer angled sponsor barricade / carom wall
                                  (4.4m x 1.25m, used for crowd barriers & bank shots!)
  5. golf_ramp.glb              — Yellow/black hazard urban launch ramp (3.8m x 5.2m)
  6. golf_bumper_cone.glb       — Mini-golf street rebound bumper pylon (R=0.58m)
  7. golf_turbo_pad.glb         — Flush asphalt TURBO chevron speed-boost pad
  8. golf_sand_bunker.glb       — Tokyo roadwork gravel/sand trench hazard w/ rails
  9. golf_ball.glb              — Arcade-readable white dimpled golf ball w/ stripe
 10. golf_aim_chevron.glb       — Iconic Street Golfer floating directional chevron

Usage:
  1) python3 scripts/build_street_golf_assets.py             (generates textures)
  2) blender --background --python scripts/build_street_golf_assets.py  (exports GLBs + QA)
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
    from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT_DIR = os.path.join(REPO, "assets", "street_golf")
TEX_DIR = os.path.join(OUT_DIR, "textures")
REND_DIR = os.path.join(REPO, "renders")
ADULT_TEX = os.path.join(REPO, "assets", "npc_nagoya_adult_psx3ds", "textures")
HDRI_DAY = os.path.join(REPO, "assets", "scene_sakae_pilot", "textures", "sky_nagoya_day_sunflowers_2k.hdr")

os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(REND_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. TEXTURE GENERATION (SYSTEM PYTHON + PIL)
# ---------------------------------------------------------------------------

def _load_font(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def generate_textures():
    rng = np.random.default_rng(2005)

    # 1. Artificial Turf Green (mowed two-tone emerald stripes + subtle grain)
    w, h = 512, 512
    yy, xx = np.mgrid[0:h, 0:w]
    stripe = ((xx // 42) % 2 == 0).astype(np.float32)
    base_r = 46.0 + stripe * 14.0
    base_g = 128.0 + stripe * 26.0
    base_b = 54.0 + stripe * 10.0
    grain = rng.normal(0.0, 9.0, (h, w))
    # Radial subtle fringe shading near outer edge
    rr = np.sqrt(((xx - 256.0) / 256.0) ** 2 + ((yy - 256.0) / 256.0) ** 2)
    fringe = np.clip((rr - 0.80) / 0.20, 0.0, 1.0)
    r = np.clip(base_r * (1.0 - 0.24 * fringe) + grain, 0, 255)
    g = np.clip(base_g * (1.0 - 0.20 * fringe) + grain * 1.1, 0, 255)
    b = np.clip(base_b * (1.0 - 0.24 * fringe) + grain * 0.8, 0, 255)
    im = Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    # Crisp painted inner target ring around hole center
    dr.ellipse([212, 212, 300, 300], outline=(218, 240, 198), width=4)
    dr.ellipse([128, 128, 384, 384], outline=(160, 210, 145), width=2)
    im.save(os.path.join(TEX_DIR, "golf_turf_green.png"))

    # 2. Street Golfer Sponsor Barricade / Carom Board (PS2 Shibuya event hoarding!)
    im = Image.new("RGB", (512, 256), (232, 234, 236))
    dr = ImageDraw.Draw(im)
    # Diagonal PS2 Street Golfer racing panels: Cobalt Blue / White / Emerald / Amber
    dr.polygon([(0, 0), (170, 0), (132, 256), (0, 256)], fill=(22, 92, 178))
    dr.polygon([(170, 0), (350, 0), (312, 256), (132, 256)], fill=(238, 240, 236))
    dr.polygon([(350, 0), (512, 0), (512, 256), (312, 256)], fill=(26, 138, 66))
    # Top/bottom worn metallic hazard frame stripes
    dr.rectangle([0, 0, 512, 22], fill=(226, 168, 28))
    dr.rectangle([0, 232, 512, 256], fill=(32, 36, 42))
    for sx in range(0, 512, 36):
        dr.polygon([(sx, 0), (sx + 18, 0), (sx + 6, 22), (sx - 12, 22)], fill=(28, 30, 34))
    f_big = _load_font(42)
    f_med = _load_font(26)
    f_sm  = _load_font(20)
    dr.text((16, 68), "SHIBUYA", fill=(246, 248, 250), font=f_med)
    dr.text((14, 108), "TURBO!", fill=(252, 214, 52), font=f_med)
    dr.text((156, 56), "STREET", fill=(22, 32, 46), font=f_big)
    dr.text((162, 114), "GOLFER", fill=(208, 42, 34), font=f_big)
    dr.text((178, 178), "CAROM OK!", fill=(26, 118, 56), font=f_sm)
    dr.text((352, 74), "TOKYO", fill=(246, 250, 242), font=f_med)
    dr.text((344, 118), "2005 CUP", fill=(248, 224, 92), font=f_med)
    # Subtle urban scuffs & bottom grime so it blends into gritty Shibuya!
    arr = np.asarray(im, dtype=np.float32)
    gy = np.linspace(0.0, 1.0, 256)[:, None, None]
    grime = rng.normal(0.0, 6.0, (256, 512, 1))
    arr = arr * (1.0 - 0.28 * (gy ** 3)) + grime
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "golf_sponsor_board.png"))

    # 3. Launch Ramp Deck (worn plywood/steel plate + bold yellow/black chevrons)
    im = Image.new("RGB", (256, 512), (56, 62, 70))
    dr = ImageDraw.Draw(im)
    # Side safety stripes
    for y0 in range(0, 512, 32):
        col = (224, 168, 28) if (y0 // 32) % 2 == 0 else (28, 30, 34)
        dr.rectangle([0, y0, 24, y0 + 32], fill=col)
        dr.rectangle([232, y0, 256, y0 + 32], fill=col)
    # Center launch chevrons pointing UP (toward -Y / +Y launch)
    for cy in (420, 310, 200, 90):
        dr.polygon([(46, cy + 36), (128, cy - 26), (210, cy + 36), (210, cy + 68), (128, cy + 8), (46, cy + 68)],
                   fill=(236, 178, 36))
    arr = np.asarray(im, dtype=np.float32) + rng.normal(0.0, 8.0, (512, 256, 1))
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "golf_ramp_deck.png"))

    # 4. TURBO Boost Pad (emissive cyan-emerald glowing chevrons on dark steel grill)
    im = Image.new("RGB", (256, 512), (20, 28, 34))
    dr = ImageDraw.Draw(im)
    dr.rectangle([6, 6, 250, 506], outline=(56, 224, 152), width=6)
    for cy, col in [(420, (36, 200, 120)), (310, (44, 232, 168)), (200, (66, 244, 212)), (95, (148, 255, 220))]:
        dr.polygon([(38, cy + 38), (128, cy - 28), (218, cy + 38), (218, cy + 66), (128, cy + 4), (38, cy + 66)], fill=col)
    dr.text((66, 456), "TURBO!", fill=(240, 255, 160), font=_load_font(30))
    im.save(os.path.join(TEX_DIR, "golf_turbo_pad.png"))

    # 5. Roadwork Sand/Gravel Trench Bunker
    yy, xx = np.mgrid[0:256, 0:256]
    sand = np.zeros((256, 256, 3), dtype=np.float32)
    sand[:, :, 0] = 176.0
    sand[:, :, 1] = 154.0
    sand[:, :, 2] = 116.0
    ripple = np.sin(xx * 0.14 + np.sin(yy * 0.08) * 1.4) * 10.0
    grit = rng.normal(0.0, 14.0, (256, 256))
    sand += (ripple + grit)[:, :, None]
    Image.fromarray(np.clip(sand, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "golf_sand_gravel.png"))

    # 6. Pennant Flag Graphic
    im = Image.new("RGB", (256, 128), (210, 38, 34))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 256, 18], fill=(242, 242, 238))
    dr.rectangle([0, 110, 256, 128], fill=(242, 242, 238))
    dr.text((22, 36), "SHIBUYA", fill=(250, 248, 240), font=_load_font(40))
    im.save(os.path.join(TEX_DIR, "golf_flag_pennant.png"))

    # 7. Golfer Streetwear Textures (Emerald/Charcoal Tokyo Street Golf Track Jacket + Khaki Cargos!)
    def fabric(sz, rgb, grain=5.5, seed=1):
        r2 = np.random.default_rng(seed)
        a = np.zeros((sz, sz, 3), dtype=np.float32)
        a[:, :] = rgb
        yy2, xx2 = np.mgrid[0:sz, 0:sz]
        a += (np.sin(xx2 * 0.9) * 0.5 + np.cos(yy2 * 1.1) * 0.5)[:, :, None] * (grain * 0.45)
        a += r2.normal(0.0, grain * 0.5, (sz, sz, 1))
        grad = (0.86 + 0.16 * (1.0 - yy2 / float(sz)))[:, :, None]
        return Image.fromarray(np.clip(a * grad, 0, 255).astype(np.uint8))

    # Front athletic street-golf zip windbreaker (deep emerald & charcoal with white/gold chest stripe!)
    im = fabric(512, (28, 92, 62), grain=5.5, seed=71)
    dr = ImageDraw.Draw(im)
    # Dark charcoal upper yoke & side panels
    dr.rectangle([0, 0, 512, 136], fill=(32, 38, 46))
    dr.rectangle([0, 136, 512, 160], fill=(238, 242, 236))
    dr.rectangle([0, 160, 512, 174], fill=(226, 176, 36))
    # White inner collar & athletic zipper
    dr.polygon([(204, 0), (308, 0), (278, 102), (234, 102)], fill=(238, 240, 242))
    dr.line([(256, 98), (256, 512)], fill=(20, 24, 28), width=6)
    dr.line([(252, 98), (252, 512)], fill=(215, 220, 224), width=2)
    # Chest "01" / street golf emblem
    dr.rounded_rectangle([326, 200, 412, 254], radius=6, fill=(24, 30, 38), outline=(238, 242, 236), width=3)
    dr.text((342, 210), "SG", fill=(242, 208, 56), font=_load_font(28))
    # Zip pockets & hem rib
    dr.line([(92, 348), (156, 412)], fill=(18, 42, 30), width=6)
    dr.line([(420, 348), (356, 412)], fill=(18, 42, 30), width=6)
    dr.rectangle([0, 476, 512, 512], fill=(26, 32, 38))
    arr = np.asarray(im, dtype=np.float32)
    xx_n = np.linspace(-1.0, 1.0, 512)[None, :, None]
    arr *= (1.0 - 0.16 * (xx_n ** 2))
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "golfer_front.png"))

    im_b = fabric(512, (28, 92, 62), grain=5.5, seed=72)
    dr_b = ImageDraw.Draw(im_b)
    dr_b.rectangle([0, 0, 512, 136], fill=(32, 38, 46))
    dr_b.rectangle([0, 136, 512, 160], fill=(238, 242, 236))
    dr_b.rectangle([0, 160, 512, 174], fill=(226, 176, 36))
    dr_b.rectangle([0, 476, 512, 512], fill=(26, 32, 38))
    dr_b.text((178, 216), "01", fill=(236, 242, 234), font=_load_font(92))
    im_b.save(os.path.join(TEX_DIR, "golfer_back.png"))

    im_s = fabric(256, (30, 88, 60), grain=5.0, seed=73)
    dr_s = ImageDraw.Draw(im_s)
    dr_s.rectangle([114, 0, 142, 256], fill=(236, 240, 236))
    im_s.save(os.path.join(TEX_DIR, "golfer_sleeve.png"))

    # Khaki street cargo pants
    im_p = fabric(512, (148, 134, 108), grain=6.0, seed=74)
    dr_p = ImageDraw.Draw(im_p)
    for cx in (118, 384):
        dr_p.line([(cx - 80, 10), (cx - 80, 512)], fill=(116, 104, 82), width=3)
        dr_p.line([(cx + 80, 10), (cx + 80, 512)], fill=(116, 104, 82), width=3)
        dr_p.rounded_rectangle([cx - 42, 180, cx + 42, 268], radius=6, outline=(104, 92, 72), width=4)
    im_p.save(os.path.join(TEX_DIR, "golfer_pants.png"))

    # Glossy dark spiky hair
    r3 = np.random.default_rng(75)
    ha = np.zeros((512, 512, 3), dtype=np.float32)
    ha[:, :] = (28, 26, 30)
    yy3, xx3 = np.mgrid[0:512, 0:512]
    ha += (np.sin(xx3 * 0.5 + r3.uniform(0, 6.28, (1, 512))) * 10.0)[:, :, None]
    ha += (np.exp(-((yy3 - 170.0) ** 2) / 2600.0) * 26.0)[:, :, None]
    Image.fromarray(np.clip(ha, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "golfer_hair.png"))


if not IN_BLENDER:
    generate_textures()
    print("Generated all Shibuya Street Golfer textures cleanly!")
    sys.exit(0)


# ---------------------------------------------------------------------------
# 2. BLENDER 5.3 BUILDERS (PROPS + RIGGED GOLFER W/ 5 GOLF ANIMATIONS!)
# ---------------------------------------------------------------------------

SCRIPTS_DIR = os.path.join(REPO, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import nagoya_arch_kit as K
import build_tokyo2005_asakusa_block as TK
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
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25 if metal < 0.2 else 0.5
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


def make_disk(name, loc, radius, height, mat, col, segs=24, uv_plan=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=height)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if uv_plan:
        uv_layer = mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                u = 0.5 + (v.x - loc[0]) / (2.0 * max(0.01, radius))
                w = 0.5 + (v.y - loc[1]) / (2.0 * max(0.01, radius))
                uv_layer.data[li].uv = (u, w)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


# --- PROP 1: URBAN ARTIFICIAL TURF GREEN PAD + FLAGSTICK ---
def build_golf_green_pad():
    clear_scene()
    col = bpy.context.scene.collection
    m_turf = make_mat("Golf_TurfGreen", img=T("golf_turf_green.png"), rough=0.86)
    m_curb = make_mat("Golf_RubberCurb", color=srgb(0.16, 0.17, 0.19), rough=0.78)
    m_cup  = make_mat("Golf_CupInterior", color=srgb(0.04, 0.04, 0.05), rough=0.92)
    m_rim  = make_mat("Golf_CupRim", color=srgb(0.92, 0.92, 0.90), rough=0.40)
    m_neon = make_mat("Golf_NeonRing", color=srgb(0.28, 0.96, 0.48), rough=0.30, emit_col=srgb(0.25, 0.98, 0.46), emit_str=1.5)
    m_pole_w = make_mat("Golf_PoleWhite", color=srgb(0.94, 0.94, 0.92), rough=0.35, metal=0.15)
    m_pole_r = make_mat("Golf_PoleRed", color=srgb(0.84, 0.18, 0.16), rough=0.38, metal=0.10)
    m_flag = make_mat("Golf_FlagPennant", img=T("golf_flag_pennant.png"), rough=0.68, emit_img=T("golf_flag_pennant.png"), emit_str=0.35)

    # Outer beveled rubber skirt + raised artificial turf pad (R = 5.4m, top at Z = +0.08m)
    make_disk("Green_Curb", (0, 0, 0.035), 5.65, 0.07, m_curb, col, segs=24, uv_plan=False)
    make_disk("Green_Turf", (0, 0, 0.055), 5.40, 0.05, m_turf, col, segs=24, uv_plan=True)

    # Subtle glowing arcade perimeter ring segments (8 LED markers around outer rubber lip)
    for k in range(16):
        a = (k / 16.0) * 2.0 * math.pi
        K.make_arch_box(f"Green_LED_{k}", (math.cos(a) * 5.52, math.sin(a) * 5.52, 0.075),
                        (0.24, 0.68, 0.035), m_neon, col, rot=(0, 0, a), vcol_ao=False)

    # Physical cup hole rim & dark recessed pit at (0, 0)
    make_disk("Green_CupRim", (0, 0, 0.082), 0.175, 0.014, m_rim, col, segs=16, uv_plan=False)
    make_disk("Green_CupPit", (0, 0, 0.088), 0.145, 0.010, m_cup, col, segs=16, uv_plan=False)

    # Tall red/white striped fiberglass flagstick (3.4m tall so it's readable from 120m!)
    emp_flag = K.make_parent_empty("FlagstickRoot", (0, 0, 0.08), 0.0, col)
    for seg in range(7):
        zm = 0.24 + seg * 0.48
        p = K.make_cyl(f"Flag_Pole_{seg}", (0, 0, zm), 0.028, 0.48, m_pole_r if seg % 2 == 0 else m_pole_w, col, segs=8)
        p.parent = emp_flag
    finial = K.make_cyl("Flag_Finial", (0, 0, 3.42), 0.055, 0.10, m_neon, col, segs=10)
    finial.parent = emp_flag

    # Sculpted waving pennant flag (3 curved quads)
    bm = bmesh.new()
    verts = [
        bm.verts.new((0.03, 0.00, 3.34)),
        bm.verts.new((0.44, 0.08, 3.24)),
        bm.verts.new((0.92, -0.05, 3.12)),
        bm.verts.new((1.28, 0.03, 2.98)),
        bm.verts.new((0.92, -0.05, 2.86)),
        bm.verts.new((0.44, 0.08, 2.74)),
        bm.verts.new((0.03, 0.00, 2.62)),
    ]
    f1 = bm.faces.new((verts[0], verts[1], verts[5], verts[6]))
    f2 = bm.faces.new((verts[1], verts[2], verts[4], verts[5]))
    f3 = bm.faces.new((verts[2], verts[3], verts[4]))
    mesh = bpy.data.meshes.new("Flag_Pennant")
    bm.to_mesh(mesh)
    bm.free()
    uvl = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            uvl.data[li].uv = (co.x / 1.28, (co.z - 2.62) / 0.72)
    fobj = bpy.data.objects.new("Flag_Pennant", mesh)
    col.objects.link(fobj)
    fobj.data.materials.append(m_flag)
    fobj.parent = emp_flag

    export_glb(os.path.join(OUT_DIR, "golf_green_pad.glb"))


# --- PROP 2: URBAN DRIVING TEE MAT ---
def build_golf_tee_mat():
    clear_scene()
    col = bpy.context.scene.collection
    m_turf = make_mat("Golf_TeeTurf", img=T("golf_turf_green.png"), rough=0.88)
    m_rub  = make_mat("Golf_TeeRubber", color=srgb(0.14, 0.15, 0.17), rough=0.82)
    m_yel  = make_mat("Golf_TeeYellow", color=srgb(0.92, 0.72, 0.14), rough=0.45)
    m_blu  = make_mat("Golf_TeeMarker", color=srgb(0.14, 0.44, 0.86), rough=0.36)
    m_wht  = make_mat("Golf_TeePeg", color=srgb(0.96, 0.96, 0.94), rough=0.40)

    K.make_arch_box("Tee_Base", (0, 0, 0.025), (2.40, 1.55, 0.05), m_rub, col, vcol_ao=False)
    K.make_arch_box("Tee_Pad",  (0, 0, 0.055), (2.15, 1.30, 0.03), m_turf, col, uv_tile=2.2, vcol_ao=False)
    for dy in (-0.70, 0.70):
        K.make_arch_box(f"Tee_Trim_{dy:.1f}", (0, dy, 0.052), (2.25, 0.08, 0.025), m_yel, col, vcol_ao=False)
    K.make_cyl("Tee_Peg", (0, 0, 0.095), 0.018, 0.06, m_wht, col, segs=8)
    for sx in (-1.05, 1.05):
        K.make_cyl(f"Tee_Mark_{sx:.1f}", (sx, -0.35, 0.13), 0.09, 0.14, m_blu, col, segs=12)

    export_glb(os.path.join(OUT_DIR, "golf_tee_mat.glb"))


# --- PROP 3: STREET GOLFER SPONSOR BARRICADE / CAROM WALL ---
def build_golf_sponsor_board():
    clear_scene()
    col = bpy.context.scene.collection
    m_board = make_mat("Golf_SponsorFace", img=T("golf_sponsor_board.png"), rough=0.46, emit_img=T("golf_sponsor_board.png"), emit_str=0.28)
    m_frame = make_mat("Golf_SteelFrame", color=srgb(0.20, 0.22, 0.25), rough=0.52, metal=0.40)

    # 4.4m wide x 1.24m tall angled street-golf sponsor hoarding w/ crisp double-sided graphic panels!
    K.make_arch_box("Sp_Core", (0, 0, 0.64), (4.40, 0.08, 1.22), m_frame, col, vcol_ao=False)
    for tag, sy, flip_u in [("F", -0.055, False), ("B", 0.055, True)]:
        bm = bmesh.new()
        x0, x1, z0, z1 = -2.16, 2.16, 0.06, 1.20
        if not flip_u:
            v0, v1, v2, v3 = bm.verts.new((x0, sy, z0)), bm.verts.new((x1, sy, z0)), bm.verts.new((x1, sy, z1)), bm.verts.new((x0, sy, z1))
        else:
            v0, v1, v2, v3 = bm.verts.new((x1, sy, z0)), bm.verts.new((x0, sy, z0)), bm.verts.new((x0, sy, z1)), bm.verts.new((x1, sy, z1))
        bm.faces.new((v0, v1, v2, v3))
        mesh = bpy.data.meshes.new(f"Sp_Face{tag}")
        bm.to_mesh(mesh)
        bm.free()
        uvl = mesh.uv_layers.new(name="UVMap")
        for li, uv in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
            uvl.data[li].uv = uv
        obj = bpy.data.objects.new(f"Sp_Face{tag}", mesh)
        col.objects.link(obj)
        obj.data.materials.append(m_board)
    for lx in (-1.85, 0.0, 1.85):
        K.make_arch_box(f"Sp_Foot_{lx:.1f}", (lx, 0.0, 0.04), (0.14, 0.72, 0.08), m_frame, col, vcol_ao=False)
        K.make_tube(f"Sp_StrutF_{lx:.1f}", (lx, -0.32, 0.06), (lx, -0.06, 0.78), 0.025, m_frame, col, segs=6)
        K.make_tube(f"Sp_StrutB_{lx:.1f}", (lx,  0.32, 0.06), (lx,  0.06, 0.78), 0.025, m_frame, col, segs=6)

    export_glb(os.path.join(OUT_DIR, "golf_sponsor_board.glb"))


# --- PROP 4: URBAN LAUNCH RAMP ---
def build_golf_ramp():
    clear_scene()
    col = bpy.context.scene.collection
    m_deck  = make_mat("Golf_RampDeck", img=T("golf_ramp_deck.png"), rough=0.72)
    m_steel = make_mat("Golf_RampSteel", color=srgb(0.22, 0.24, 0.27), rough=0.50, metal=0.45)
    m_rail  = make_mat("Golf_RampRail", color=srgb(0.92, 0.68, 0.14), rough=0.46)

    # Wedge ramp: 3.8m wide (X: -1.9..+1.9), 5.2m long (Y: -2.6 low -> +2.6 high Z=1.22m)
    w, l, h = 3.8, 5.2, 1.22
    bm = bmesh.new()
    v0 = bm.verts.new((-w * 0.5, -l * 0.5, 0.0))
    v1 = bm.verts.new(( w * 0.5, -l * 0.5, 0.0))
    v2 = bm.verts.new(( w * 0.5,  l * 0.5, 0.0))
    v3 = bm.verts.new((-w * 0.5,  l * 0.5, 0.0))
    v4 = bm.verts.new((-w * 0.5,  l * 0.5, h))
    v5 = bm.verts.new(( w * 0.5,  l * 0.5, h))
    v6 = bm.verts.new((-w * 0.5, -l * 0.5, 0.04))
    v7 = bm.verts.new(( w * 0.5, -l * 0.5, 0.04))
    f_top = bm.faces.new((v6, v7, v5, v4))
    bm.faces.new((v0, v3, v2, v1))
    bm.faces.new((v3, v4, v5, v2))
    bm.faces.new((v0, v6, v4, v3))
    bm.faces.new((v1, v2, v5, v7))
    bm.faces.new((v0, v1, v7, v6))
    mesh = bpy.data.meshes.new("Ramp_Wedge")
    bm.to_mesh(mesh)
    bm.free()
    uvl = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            uvl.data[li].uv = ((co.x + w * 0.5) / w, (co.y + l * 0.5) / l)
    obj = bpy.data.objects.new("Ramp_Wedge", mesh)
    col.objects.link(obj)
    obj.data.materials.append(m_deck)

    # Side bumper guide curbs along the ramp edges
    slope = math.atan2(h - 0.04, l)
    for sx in (-w * 0.5 + 0.08, w * 0.5 - 0.08):
        K.make_arch_box(f"Ramp_Curb_{sx:.1f}", (sx, 0.0, (h + 0.04) * 0.5 + 0.10), (0.14, l + 0.05, 0.16),
                        m_rail, col, rot=(slope, 0, 0), vcol_ao=False)
    for sx in (-1.5, 0.0, 1.5):
        K.make_cyl(f"Ramp_Leg_{sx:.1f}", (sx, l * 0.5 - 0.15, h * 0.5), 0.06, h, m_steel, col, segs=8)

    export_glb(os.path.join(OUT_DIR, "golf_ramp.glb"))


# --- PROP 5: STREET MINI-GOLF REBOUND BUMPER PYLON ---
def build_golf_bumper_cone():
    clear_scene()
    col = bpy.context.scene.collection
    m_base = make_mat("Golf_BumperBase", color=srgb(0.16, 0.17, 0.20), rough=0.68, metal=0.25)
    m_org  = make_mat("Golf_BumperOrange", color=srgb(0.94, 0.34, 0.08), rough=0.38, emit_col=srgb(0.95, 0.36, 0.08), emit_str=0.35)
    m_wht  = make_mat("Golf_BumperReflect", color=srgb(0.96, 0.96, 0.92), rough=0.25, emit_col=srgb(0.96, 0.96, 0.85), emit_str=0.65)
    m_glow = make_mat("Golf_BumperGlow", color=srgb(1.0, 0.82, 0.18), rough=0.22, emit_col=srgb(1.0, 0.78, 0.14), emit_str=1.6)

    make_disk("Bumper_Base", (0, 0, 0.06), 0.62, 0.12, m_base, col, segs=16, uv_plan=False)
    make_disk("Bumper_Ring", (0, 0, 0.26), 0.56, 0.26, m_org,  col, segs=16, uv_plan=False)
    make_disk("Bumper_Band", (0, 0, 0.26), 0.58, 0.08, m_wht,  col, segs=16, uv_plan=False)
    make_disk("Bumper_Cap",  (0, 0, 0.44), 0.44, 0.12, m_base, col, segs=16, uv_plan=False)
    make_disk("Bumper_Top",  (0, 0, 0.56), 0.24, 0.14, m_glow, col, segs=14, uv_plan=False)

    export_glb(os.path.join(OUT_DIR, "golf_bumper_cone.glb"))


# --- PROP 6: FLUSH TURBO CHEVRON SPEED PAD ---
def build_golf_turbo_pad():
    clear_scene()
    col = bpy.context.scene.collection
    m_pad = make_mat("Golf_TurboPad", img=T("golf_turbo_pad.png"), rough=0.32, emit_img=T("golf_turbo_pad.png"), emit_str=1.15)
    m_frm = make_mat("Golf_TurboFrame", color=srgb(0.18, 0.20, 0.24), rough=0.50, metal=0.45)

    K.make_arch_box("Turbo_Base", (0, 0, 0.02), (3.20, 4.90, 0.04), m_frm, col, vcol_ao=False)
    # Top glowing quad with exact 0..1 UVs
    bm = bmesh.new()
    v0 = bm.verts.new((-1.48, -2.32, 0.045))
    v1 = bm.verts.new(( 1.48, -2.32, 0.045))
    v2 = bm.verts.new(( 1.48,  2.32, 0.045))
    v3 = bm.verts.new((-1.48,  2.32, 0.045))
    bm.faces.new((v0, v1, v2, v3))
    mesh = bpy.data.meshes.new("Turbo_GlowQuad")
    bm.to_mesh(mesh)
    bm.free()
    uvl = mesh.uv_layers.new(name="UVMap")
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for li, uv in enumerate(uvs):
        uvl.data[li].uv = uv
    obj = bpy.data.objects.new("Turbo_GlowQuad", mesh)
    col.objects.link(obj)
    obj.data.materials.append(m_pad)

    export_glb(os.path.join(OUT_DIR, "golf_turbo_pad.glb"))


# --- PROP 7: URBAN ROADWORK SAND/GRAVEL BUNKER ---
def build_golf_sand_bunker():
    clear_scene()
    col = bpy.context.scene.collection
    m_sand = make_mat("Golf_SandGravel", img=T("golf_sand_gravel.png"), rough=0.92)
    m_curb = make_mat("Golf_HazardCurb", color=srgb(0.22, 0.24, 0.26), rough=0.78)
    m_yel  = make_mat("Golf_HazardYel", color=srgb(0.96, 0.76, 0.14), rough=0.42)
    m_blk  = make_mat("Golf_HazardBlk", color=srgb(0.10, 0.11, 0.13), rough=0.65)

    # 4.8m x 3.6m raised bordered gravel/sand roadwork bunker with explicit planar top UV!
    K.make_arch_box("Sand_Frame", (0, 0, 0.04), (5.10, 3.90, 0.08), m_curb, col, vcol_ao=False)
    bm = bmesh.new()
    v0 = bm.verts.new((-2.38, -1.78, 0.095))
    v1 = bm.verts.new(( 2.38, -1.78, 0.095))
    v2 = bm.verts.new(( 2.38,  1.78, 0.095))
    v3 = bm.verts.new((-2.38,  1.78, 0.095))
    bm.faces.new((v0, v1, v2, v3))
    mesh = bpy.data.meshes.new("Sand_Top")
    bm.to_mesh(mesh)
    bm.free()
    uvl = mesh.uv_layers.new(name="UVMap")
    for li, uv in enumerate([(0, 0), (2, 0), (2, 2), (0, 2)]):
        uvl.data[li].uv = uv
    sobj = bpy.data.objects.new("Sand_Top", mesh)
    col.objects.link(sobj)
    sobj.data.materials.append(m_sand)
    # 4 Japanese yellow/black roadwork corner bollards + low warning side bars!
    for sx in (-2.42, 2.42):
        for sy in (-1.82, 1.82):
            K.make_cyl(f"Sand_P_{sx:.1f}_{sy:.1f}_A", (sx, sy, 0.22), 0.065, 0.44, m_blk, col, segs=8)
            K.make_cyl(f"Sand_P_{sx:.1f}_{sy:.1f}_B", (sx, sy, 0.54), 0.068, 0.22, m_yel, col, segs=8)
        K.make_arch_box(f"Sand_Rail_{sx:.1f}", (sx, 0.0, 0.52), (0.05, 3.64, 0.09), m_yel, col, vcol_ao=False)

    export_glb(os.path.join(OUT_DIR, "golf_sand_bunker.glb"))


# --- PROP 8 & 9: GOLF BALL & FLOATING AIM CHEVRON ---
def build_golf_ball_and_chevron():
    # Golf ball (R=0.085m bright white + neon equator ring)
    clear_scene()
    col = bpy.context.scene.collection
    m_ball = make_mat("Golf_BallWhite", color=srgb(0.98, 0.98, 0.95), rough=0.22, emit_col=srgb(0.95, 0.98, 0.88), emit_str=0.30)
    m_band = make_mat("Golf_BallStripe", color=srgb(0.98, 0.78, 0.10), rough=0.25, emit_col=srgb(1.0, 0.80, 0.10), emit_str=0.65)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.085)
    mesh = bpy.data.meshes.new("GolfBall_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("GolfBall_Mesh", mesh)
    col.objects.link(obj)
    obj.data.materials.append(m_ball)
    K.make_cyl("GolfBall_Stripe", (0, 0, 0), 0.087, 0.022, m_band, col, segs=14)
    export_glb(os.path.join(OUT_DIR, "golf_ball.glb"))

    # Street Golfer iconic floating aim chevron (pyramid/triangle arrow!)
    clear_scene()
    col = bpy.context.scene.collection
    m_chev = make_mat("Golf_AimChevron", color=srgb(1.0, 0.24, 0.54), rough=0.25, emit_col=srgb(1.0, 0.22, 0.52), emit_str=1.25)
    bm = bmesh.new()
    v_tip = bm.verts.new((0.0, 0.0, -0.34))
    v0 = bm.verts.new((-0.26, -0.10, 0.24))
    v1 = bm.verts.new(( 0.26, -0.10, 0.24))
    v2 = bm.verts.new(( 0.26,  0.10, 0.24))
    v3 = bm.verts.new((-0.26,  0.10, 0.24))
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


# --- PROP 10: PLAYABLE RIGGED SHIBUYA STREET GOLFER + SCULPTED DRIVER + 5 ANIMATIONS! ---
def add_golf_club(name, hand_pos, col):
    """Sculpted 3D titanium Driver golf club positioned right in the golfer's right hand (local Z downward)."""
    m_grip  = make_mat("Golf_ClubGrip",  color=srgb(0.10, 0.11, 0.13), rough=0.82)
    m_shaft = make_mat("Golf_ClubShaft", color=srgb(0.22, 0.72, 0.44), rough=0.30, metal=0.55)
    m_head  = make_mat("Golf_ClubHead",  color=srgb(0.76, 0.80, 0.84), rough=0.22, metal=0.85)
    m_face  = make_mat("Golf_ClubFace",  color=srgb(0.16, 0.18, 0.22), rough=0.35, metal=0.75)

    # Club extends downward & slightly forward from the wrist/hand so at Golf_Address it reaches the ground!
    hx, hy, hz = hand_pos.x, hand_pos.y - 0.05, hand_pos.z - 0.08
    # Club axis vector: pointing down (-Z) and slightly forward (-Y)
    objs = []
    # Rubber grip (0.24m)
    objs.append(K.make_tube(f"{name}_Grip",  (hx, hy + 0.02, hz + 0.08), (hx, hy - 0.05, hz - 0.16), 0.015, m_grip, col, segs=8))
    # Graphite shaft (0.76m)
    objs.append(K.make_tube(f"{name}_Shaft", (hx, hy - 0.05, hz - 0.16), (hx, hy - 0.26, hz - 0.82), 0.008, m_shaft, col, segs=8))
    # Hosel & metallic driver head at bottom end
    ex, ey, ez = hx, hy - 0.26, hz - 0.82
    objs.append(K.make_cyl(f"{name}_Hosel", (ex, ey, ez + 0.03), 0.014, 0.06, m_head, col, segs=8))
    objs.append(K.make_arch_box(f"{name}_Head", (ex + 0.045, ey - 0.02, ez - 0.02), (0.115, 0.095, 0.055), m_head, col, bevel=0.016, vcol_ao=False))
    objs.append(K.make_arch_box(f"{name}_Face", (ex + 0.045, ey - 0.068, ez - 0.02), (0.095, 0.012, 0.046), m_face, col, vcol_ao=False))
    return objs


def _bake_golf_action(arm_obj, anim_name, keyframes):
    """
    Create a Blender Action and push it to an NLA track so glTF exports ALL 5 golf animations
    cleanly inside `golfer_shibuya_psx3ds.glb`!
    keyframes: list of (frame: int, hip_loc: (x,y,z), pose_deg: {bone_name: (rx, ry, rz)})
    """
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"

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
            set_w(bn, pmap.get(bn, (0.0, 0.0, 0.0)))
            pb = arm_obj.pose.bones.get(bn)
            if pb:
                pb.keyframe_insert(data_path="rotation_euler", frame=fr)
        pb_h = arm_obj.pose.bones.get("Hips")
        if pb_h:
            pb_h.location = hip_loc
            pb_h.keyframe_insert(data_path="location", frame=fr)

    # Push action to NLA strip so EVERY action exports cleanly to Godot AnimationPlayer!
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = anim_name
    strip = track.strips.new(anim_name, keyframes[0][0], act)
    strip.name = anim_name
    arm_obj.animation_data.action = None
    bpy.ops.object.mode_set(mode="OBJECT")


def build_shibuya_golfer_hero():
    clear_scene()
    col = bpy.context.scene.collection

    spec = {
        "h": 1.60, "head_rx": 0.106, "head_ry": 0.121, "head_rz": 0.138, "z_head": 1.410,
        "neck_r": 0.043, "z_shoulder": 1.235, "z_chest": 1.110, "z_waist": 0.935,
        "z_hip": 0.805, "z_crotch": 0.740, "z_knee": 0.422, "z_ankle": 0.085,
        "shoulder_w": 0.362, "chest_w": 0.312, "waist_w": 0.258, "hip_w": 0.298,
        "chest_d": 0.196, "waist_d": 0.174, "hip_d": 0.196,
        "shoulder_x": 0.158, "arm_len": 0.480, "arm_r": 0.041, "hand_len": 0.142,
        "leg_x": 0.082, "thigh_r": 0.068, "knee_r": 0.052, "calf_r": 0.054, "ankle_r": 0.038,
        "shoe_len": 0.242, "shoe_w": 0.094, "shoe_h": 0.076,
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
    m_shoe  = base.make_psx_mat("PSX3DS_Golfer_Shoe",   color=base.srgb(232, 236, 232), roughness=0.45, specular=0.25)
    m_sole  = base.make_psx_mat("PSX3DS_Golfer_Sole",   color=base.srgb(28, 92, 58), roughness=0.80, specular=0.10)
    m_cap   = base.make_psx_mat("PSX3DS_Golfer_Cap",    color=base.srgb(28, 94, 62), roughness=0.74, specular=0.12)
    m_brim  = base.make_psx_mat("PSX3DS_Golfer_Brim",   color=base.srgb(26, 30, 36), roughness=0.72, specular=0.14)

    hd = base.build_anatomical_psx3ds_head("Golfer", spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                                           m_face, m_skin, m_hair, collection=collection if False else col)
    # Add sporty street-golf sun visor / cap on the head!
    visor_band = K.make_cyl("Golfer_VisorBand", (0, 0.005, spec["z_head"] + 0.068), 0.114, 0.048, m_cap, col, segs=16)
    visor_brim = K.make_arch_box("Golfer_VisorBrim", (0, -0.118, spec["z_head"] + 0.052), (0.175, 0.115, 0.016), m_brim, col, rot=(0.12, 0, 0), bevel=0.006, vcol_ao=False)

    neck, torso = base.build_psx3ds_torso_and_neck("Golfer", spec, m_skin, m_front, m_back, collection=col)
    if torso.data.uv_layers.active:
        for loop in torso.data.uv_layers.active.data:
            loop.uv.y = min(0.89, loop.uv.y * 0.93)
    # Left hand wears classic white golf glove!
    arm_l = base.build_psx3ds_arm_and_hand("Golfer",  1.0, spec, m_slv, m_cuff, m_glove, collection=col)
    arm_r = base.build_psx3ds_arm_and_hand("Golfer", -1.0, spec, m_slv, m_cuff, m_skin,  collection=col)
    legs  = base.build_psx3ds_legs_and_shoes("Golfer", spec, m_pants, m_shoe, m_sole, collection=col)

    club_objs = add_golf_club("Golfer_Driver", arm_r["joints"]["wrist"], col)

    rigids = ([(hd["head"], "Head"), (visor_band, "Head"), (visor_brim, "Head")]
              + [(o, "Head") for o in hd["ears"] + hd["hair"]]
              + [(co, "Hand_R") for co in club_objs])
    skinned = ([neck, torso]
               + [arm_l["sleeve"], arm_l["cuff"], arm_l["hand"]]
               + [arm_r["sleeve"], arm_r["cuff"], arm_r["hand"]]
               + legs)
    arm_obj = base.build_and_bind_rig("Golfer", spec, arm_l["joints"], arm_r["joints"], skinned, rigids, collection=col)

    # Base athletic golf address stance (character faces -Y toward the ball, ball is in front at -Y, shoots toward +X!)
    addr_pose = {
        "Hips":       (14.0, 0.0, 0.0),
        "Spine":      (10.0, 0.0, 0.0),
        "Chest":      ( 8.0, 0.0, 0.0),
        "Head":       (16.0, 0.0, 0.0),
        "Thigh_L":    (-16.0, -5.0,  6.0), "Shin_L": (22.0, 0.0, 0.0), "Foot_L": (-6.0, 0.0, 0.0),
        "Thigh_R":    (-16.0,  5.0, -6.0), "Shin_R": (22.0, 0.0, 0.0), "Foot_R": (-6.0, 0.0, 0.0),
        "UpperArm_L": (-28.0,  16.0, -24.0), "Forearm_L": (-16.0,  8.0, -14.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-28.0, -16.0,  24.0), "Forearm_R": (-16.0, -8.0,  14.0), "Hand_R": (8.0, 0.0, 12.0),
    }
    addr_waggle = dict(addr_pose)
    addr_waggle["Chest"] = (9.5, 0.0, -4.0)
    addr_waggle["Hand_R"] = (14.0, 0.0, 16.0)
    addr_waggle["UpperArm_R"] = (-26.0, -14.0, 20.0)
    addr_waggle["UpperArm_L"] = (-26.0, 18.0, -28.0)

    # 1. Golf_Address (seamless 32-frame idle breathing + club waggle!)
    _bake_golf_action(arm_obj, "Golf_Address", [
        (0,  (0.0, -0.045, 0.0), addr_pose),
        (16, (0.0, -0.052, 0.0), addr_waggle),
        (32, (0.0, -0.045, 0.0), addr_pose),
    ])

    # 2. Golf_Backswing (smooth 24-frame full coiled backswing to right shoulder!)
    mid_back = {
        "Hips":       (14.0, 0.0,  24.0),
        "Spine":      (10.0, 0.0,  20.0),
        "Chest":      ( 6.0, 0.0,  28.0),
        "Head":       (16.0, 0.0, -44.0),
        "Thigh_L":    (-18.0, -4.0, 8.0), "Shin_L": (24.0, 0.0, 0.0), "Foot_L": (-6.0, 0.0, 0.0),
        "Thigh_R":    (-14.0,  4.0,-6.0), "Shin_R": (18.0, 0.0, 0.0), "Foot_R": (-4.0, 0.0, 0.0),
        "UpperArm_L": (-48.0,  26.0, -52.0), "Forearm_L": (-24.0,  6.0, -18.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-56.0, -22.0,  34.0), "Forearm_R": (-58.0, -14.0, 18.0), "Hand_R": (24.0, -18.0, 32.0),
    }
    top_back = {
        "Hips":       (14.0, 0.0,  36.0),
        "Spine":      ( 8.0, 0.0,  32.0),
        "Chest":      ( 4.0, 0.0,  44.0),
        "Head":       (18.0, 0.0, -68.0),
        "Thigh_L":    (-20.0, -4.0, 12.0), "Shin_L": (26.0, 0.0, 0.0), "Foot_L": (-6.0, 0.0, 0.0),
        "Thigh_R":    (-12.0,  4.0, -6.0), "Shin_R": (16.0, 0.0, 0.0), "Foot_R": (-4.0, 0.0, 0.0),
        "UpperArm_L": (-76.0,  36.0, -66.0), "Forearm_L": (-36.0, 10.0, -24.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-96.0, -34.0,  44.0), "Forearm_R": (-82.0, -16.0, 22.0), "Hand_R": (46.0, -28.0, 48.0),
    }
    _bake_golf_action(arm_obj, "Golf_Backswing", [
        (0,  (0.0, -0.045, 0.0), addr_pose),
        (12, (0.0, -0.042, 0.0), mid_back),
        (24, (0.0, -0.036, 0.0), top_back),
    ])

    # 3. Golf_Swing (explosive 28-frame downswing -> impact -> pro follow-through!)
    impact_pose = {
        "Hips":       (12.0, 0.0, -24.0),
        "Spine":      (10.0, 0.0, -14.0),
        "Chest":      ( 8.0, 0.0,  -8.0),
        "Head":       (18.0, 0.0,  22.0),
        "Thigh_L":    (-12.0, -4.0,  4.0), "Shin_L": (14.0, 0.0, 0.0), "Foot_L": (-4.0, 0.0, 0.0),
        "Thigh_R":    (-18.0,  6.0, -8.0), "Shin_R": (24.0, 0.0, 0.0), "Foot_R": (-8.0, 0.0, 0.0),
        "UpperArm_L": (-32.0,  14.0, -14.0), "Forearm_L": (-10.0,  4.0, -8.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-34.0, -14.0,  28.0), "Forearm_R": (-12.0, -6.0, 14.0), "Hand_R": (-8.0, 8.0, -10.0),
    }
    follow_pose = {
        "Hips":       ( 4.0, 0.0, -56.0),
        "Spine":      (-4.0, 0.0, -26.0),
        "Chest":      (-8.0, 0.0, -32.0),
        "Head":       (-6.0, 0.0,  18.0),
        "Thigh_L":    (-6.0,  -4.0,  6.0), "Shin_L": ( 8.0, 0.0, 0.0), "Foot_L": (-2.0, 0.0, 0.0),
        "Thigh_R":    (-14.0,  8.0,-16.0), "Shin_R": (26.0, 0.0, 0.0), "Foot_R": (22.0, 0.0, 0.0),
        "UpperArm_L": (-108.0, 32.0,  34.0), "Forearm_L": (-74.0, 12.0, 22.0), "Hand_L": (0.0, 0.0, 0.0),
        "UpperArm_R": (-92.0, -30.0,  58.0), "Forearm_R": (-54.0,-12.0, 28.0), "Hand_R": (-42.0, 26.0, -44.0),
    }
    _bake_golf_action(arm_obj, "Golf_Swing", [
        (0,  (0.0, -0.036, 0.0), top_back),
        (6,  (0.0, -0.048, 0.0), impact_pose),
        (16, (0.0, -0.018, 0.0), follow_pose),
        (28, (0.0, -0.020, 0.0), follow_pose),
    ])

    # 4. Golf_Putt (compact 24-frame pendulum stroke)
    putt_back = dict(addr_pose)
    putt_back["UpperArm_L"] = (-24.0, 16.0, -34.0)
    putt_back["UpperArm_R"] = (-24.0, -16.0, 16.0)
    putt_back["Hand_R"] = (18.0, -8.0, 22.0)
    putt_fwd = dict(addr_pose)
    putt_fwd["UpperArm_L"] = (-34.0, 16.0, -10.0)
    putt_fwd["UpperArm_R"] = (-34.0, -16.0, 36.0)
    putt_fwd["Hand_R"] = (-16.0, 8.0, -14.0)
    _bake_golf_action(arm_obj, "Golf_Putt", [
        (0,  (0.0, -0.048, 0.0), addr_pose),
        (8,  (0.0, -0.048, 0.0), putt_back),
        (15, (0.0, -0.048, 0.0), putt_fwd),
        (24, (0.0, -0.048, 0.0), addr_pose),
    ])

    # 5. Golf_Celebrate (fist-pump victory jump!)
    cel_low = {
        "Hips": (10.0, 0.0, 0.0), "Chest": (6.0, 0.0, 0.0), "Head": (-8.0, 0.0, 0.0),
        "Thigh_L": (-24.0, 0.0, 4.0), "Shin_L": (34.0, 0.0, 0.0),
        "Thigh_R": (-24.0, 0.0,-4.0), "Shin_R": (34.0, 0.0, 0.0),
        "UpperArm_L": (-40.0, 24.0, 0.0), "Forearm_L": (-50.0, 0.0, 0.0),
        "UpperArm_R": (-40.0,-24.0, 0.0), "Forearm_R": (-50.0, 0.0, 0.0),
    }
    cel_hi = {
        "Hips": (-4.0, 0.0, -10.0), "Chest": (-10.0, 0.0, 12.0), "Head": (-14.0, 0.0, 0.0),
        "Thigh_L": (-8.0, 0.0, 8.0), "Shin_L": (16.0, 0.0, 0.0),
        "Thigh_R": (-8.0, 0.0,-8.0), "Shin_R": (16.0, 0.0, 0.0),
        "UpperArm_L": (-142.0,  34.0, 10.0), "Forearm_L": (-24.0, 0.0, 0.0),
        "UpperArm_R": (-148.0, -32.0,-10.0), "Forearm_R": (-24.0, 0.0, 0.0), "Hand_R": (0.0, 0.0, 0.0),
    }
    _bake_golf_action(arm_obj, "Golf_Celebrate", [
        (0,  (0.0, -0.06, 0.0), cel_low),
        (10, (0.0,  0.18, 0.0), cel_hi),
        (22, (0.0, -0.03, 0.0), cel_low),
        (32, (0.0,  0.14, 0.0), cel_hi),
    ])

    # Leave resting in Golf_Address for clean viewport preview
    arm_obj.animation_data.action = bpy.data.actions.get("Golf_Address")
    bpy.context.scene.frame_set(0)
    export_glb(os.path.join(OUT_DIR, "golfer_shibuya_psx3ds.glb"))


# ---------------------------------------------------------------------------
# 3. CYCLES QA SHOWCASE RENDER OF ALL STREET GOLF ASSETS + GOLFER HERO
# ---------------------------------------------------------------------------

def render_qa_showcase():
    clear_scene()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 40
    sc.render.resolution_x = 1280
    sc.render.resolution_y = 720
    sc.view_settings.view_transform = "AgX"

    # HDRI Daylight world
    world = bpy.data.worlds.new("QA_World")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if os.path.exists(HDRI_DAY):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(HDRI_DAY, check_existing=True)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.85

    # Ground asphalt slab
    m_asp = make_mat("QA_Asphalt", color=srgb(0.22, 0.23, 0.25), rough=0.88)
    K.make_arch_box("QA_Ground", (0, 0, -0.10), (36.0, 28.0, 0.20), m_asp, sc.collection, vcol_ao=False)

    def place_glb(fn, loc, rot_z=0.0, scale=1.0):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(OUT_DIR, fn))
        added = [o for o in bpy.data.objects if o not in before]
        # Strip any bone proxies
        for o in list(added):
            if o.type == "MESH" and ("Icosphere" in o.name or "Bone" in o.name or "WGT" in o.name):
                bpy.data.objects.remove(o, do_unlink=True)
                added.remove(o)
        roots = [o for o in added if o.parent is None]
        for r in roots:
            r.rotation_mode = "XYZ"
            r.location = loc
            r.rotation_euler = (0.0, 0.0, rot_z)
            r.scale = (scale, scale, scale)

    # Arrange a clean non-overlapping mini-golf street showcase!
    place_glb("golf_green_pad.glb",        ( 5.8,  5.8, 0.0), rot_z=0.35)
    place_glb("golf_tee_mat.glb",          (-5.2, -4.6, 0.0), rot_z=0.0)
    place_glb("golfer_shibuya_psx3ds.glb", (-5.2, -3.95, 0.06), rot_z=0.0)
    place_glb("golf_ball.glb",             (-5.2, -4.65, 0.15), rot_z=0.0)
    place_glb("golf_sponsor_board.glb",    (-4.6,  0.4, 0.0), rot_z=-0.35)
    place_glb("golf_sponsor_board.glb",    ( 0.8,  0.8, 0.0), rot_z=0.25)
    place_glb("golf_ramp.glb",             (-0.5, -3.6, 0.0), rot_z=0.0)
    place_glb("golf_bumper_cone.glb",      (-2.8, -1.6, 0.0))
    place_glb("golf_bumper_cone.glb",      ( 2.6, -1.6, 0.0))
    place_glb("golf_turbo_pad.glb",        (-1.4, -7.8, 0.0), rot_z=-0.50)
    place_glb("golf_sand_bunker.glb",      ( 5.8, -4.2, 0.0), rot_z=0.12)
    place_glb("golf_aim_chevron.glb",      (-3.8, -4.2, 1.45), rot_z=0.0)

    # Warm crisp sun light
    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 3.2
    sun_o = bpy.data.objects.new("Sun", sun_d)
    sc.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(48), math.radians(15), math.radians(-38))

    # Hero 3/4 camera framing the golfer, tee, obstacles, and green pad!
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 35
    cam_o = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam_o)
    cam_o.location = (-8.5, -13.2, 6.8)
    direction = Vector((0.8, -0.4, 0.6)) - cam_o.location
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_o

    sc.render.filepath = os.path.join(REND_DIR, "render_street_golf_assets.png")
    bpy.ops.render.render(write_still=True)
    print(f"Saved QA showcase: {sc.render.filepath}")


def main():
    build_golf_green_pad()
    build_golf_tee_mat()
    build_golf_sponsor_board()
    build_golf_ramp()
    build_golf_bumper_cone()
    build_golf_turbo_pad()
    build_golf_sand_bunker()
    build_golf_ball_and_chevron()
    build_shibuya_golfer_hero()
    render_qa_showcase()
    print("ALL SHIBUYA STREET GOLF 3D ASSETS & RIGGED GOLFER EXPORTED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
