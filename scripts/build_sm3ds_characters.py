"""
Build Pokemon Sun & Moon (3DS) Characters for Sakae-machi Main Street
=====================================================================
Builds, exports (.glb + .blend), and cel-shade renders all 3 scene characters:
  1. Student Kid (char_kid_bus_wait): 1.38m (~4.4 heads, Elio Sun & Moon style!)
  2. Commuter Adult (char_adult_bus_wait): 1.72m (~5.1 heads, sleek Sun & Moon adult!)
  3. Bus Guide (npc_bus_driver_base_01 & salute): 1.70m (~5.0 heads, Bus Annai x 3DS!)
"""

import math
import os
import sys
import bmesh
import bpy
from mathutils import Vector, Euler, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import sm3ds_char_lib as sm

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
DIR_DRV = os.path.join(REPO, "assets", "npc_bus_driver")
DIR_WAIT = os.path.join(REPO, "assets", "characters_bus_wait")
TEX_DRV = os.path.join(DIR_DRV, "textures")
TEX_WAIT = os.path.join(DIR_WAIT, "textures")
RENDERS = os.path.join(REPO, "renders")
os.makedirs(RENDERS, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_glb(filepath):
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_skins=True,
        export_animations=True,
        export_yup=True,
    )
    print(f"Exported GLB: {filepath}")


# ---------------------------------------------------------------------------
# Crisp 3DS Props (Caps, Satchel, Backpack, Armband/Cuffs, Clipboard)
# ---------------------------------------------------------------------------

def build_elio_cap(name, lm, mat_cap, mat_brim, mat_logo, outline_mat, collection=None):
    """Build a snug, iconic Pokemon Sun & Moon baseball cap (Elio silhouette!)."""
    cz, rx, ry, rz = lm["center_z"], lm["head_rx"], lm["head_ry"], lm["head_rz"]
    cap_z = cz + rz * 0.25
    cap_y = ry * 0.04
    objs = []

    # Rounded tall 3DS baseball cap dome
    cbm = bmesh.new()
    rings = []
    n_seg = 28
    for ri in range(8):
        u = ri / 7.0
        phi = u * math.pi * 0.49
        rs = math.cos(phi)
        zs = math.sin(phi)
        # Slightly squared-tall front panel (classic Sun & Moon trainer cap!)
        ring = []
        for s in range(n_seg):
            a = (s / float(n_seg)) * 2.0 * math.pi
            ca, sa = math.cos(a), math.sin(a)
            front_lift = 0.14 * rz * max(0.0, ca) ** 1.4 * math.sin(u * math.pi)
            ring.append(Vector((sa * rx * 1.13 * rs,
                                cap_y - ca * ry * 1.14 * rs,
                                cap_z + zs * rz * 0.94 + front_lift)))
        rings.append(ring)
    sm.loft_rings(cbm, rings, closed_u=True, cap_top=True)
    crown = sm.create_mesh_obj(f"{name}_CapCrown", cbm, mat=mat_cap, collection=collection)
    sm.add_ink_outline(crown, outline_mat, thickness=0.0028)
    objs.append(crown)

    # Top cap button
    bbm = bmesh.new()
    bmesh.ops.create_uvsphere(bbm, u_segments=10, v_segments=6, radius=rx * 0.10)
    bmesh.ops.scale(bbm, vec=(1.0, 1.0, 0.45), verts=bbm.verts)
    bmesh.ops.translate(bbm, vec=(0.0, cap_y, cap_z + rz * 0.94), verts=bbm.verts)
    btn = sm.create_mesh_obj(f"{name}_CapBtn", bbm, mat=mat_brim, collection=collection)
    sm.add_ink_outline(btn, outline_mat, thickness=0.0020)
    objs.append(btn)

    # Crisp flat-curved baseball brim
    vbm = bmesh.new()
    v_rings = []
    for (ext, drop) in [(0.0, 0.0), (0.38, -0.02), (0.76, -0.07), (1.0, -0.11)]:
        ring = []
        for s in range(18):
            u = -1.0 + 2.0 * (s / 17.0)
            a = u * math.radians(66)
            ca, sa = math.cos(a), math.sin(a)
            protr = (ca ** 1.2) * ry * 0.68 * ext
            arch = -0.04 * rz * (u * u) * ext
            ring.append(Vector((sa * rx * (1.13 + 0.03 * ext * ca),
                                cap_y - ca * ry * 1.14 - protr,
                                cap_z + 0.01 * rz + drop * rz * ca + arch)))
        v_rings.append(ring)
    sm.loft_rings(vbm, v_rings, closed_u=False)
    brim = sm.create_mesh_obj(f"{name}_CapBrim", vbm, mat=mat_brim, collection=collection)
    bmod = brim.modifiers.new("Solidify", "SOLIDIFY")
    bmod.thickness = 0.0065
    bpy.context.view_layer.objects.active = brim
    bpy.ops.object.modifier_apply(modifier=bmod.name)
    sm.smooth_shade(brim)
    sm.add_ink_outline(brim, outline_mat, thickness=0.0024)
    objs.append(brim)

    # Front graphic crest patch (curved slightly to hug cap front!)
    lbm = bmesh.new()
    uv_l = lbm.loops.layers.uv.verify()
    lw, lh = rx * 0.42, rz * 0.34
    lz = cap_z + rz * 0.44
    ly = cap_y - ry * 1.155
    # 4-segment curved quad strip
    cols = []
    for ci in range(5):
        u = ci / 4.0
        ang = (-0.5 + u) * 0.72
        x = math.sin(ang) * rx * 1.16
        y = cap_y - math.cos(ang) * ry * 1.17
        cols.append([
            lbm.verts.new(Vector((x, y, lz - lh * 0.5))),
            lbm.verts.new(Vector((x, y + ry * 0.06, lz + lh * 0.5))),
        ])
    for ci in range(4):
        u0, u1 = ci / 4.0, (ci + 1) / 4.0
        f = lbm.faces.new([cols[ci][0], cols[ci + 1][0], cols[ci + 1][1], cols[ci][1]])
        f.smooth = True
        for l, uv in zip(f.loops, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]):
            l[uv_l].uv = uv
    logo = sm.create_mesh_obj(f"{name}_CapLogo", lbm, mat=mat_logo, collection=collection)
    objs.append(logo)

    # Slight 4-deg jaunty tilt back around cap pivot
    piv = Vector((0.0, cap_y, cap_z))
    rm = Euler((math.radians(4), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    for o in objs:
        for v in o.data.vertices:
            v.co = piv + (rm @ (v.co - piv))
        o.data.update()
    return objs


def build_peaked_bus_cap(name, lm, mat_navy, mat_jade, mat_gold, mat_visor, mat_badge,
                         outline_mat, collection=None):
    """Build the crisp Japanese Bus Guide peaked cap matching the user's reference sheet!"""
    cz, rx, ry, rz = lm["center_z"], lm["head_rx"], lm["head_ry"], lm["head_rz"]
    cap_z = cz + rz * 0.36
    cap_y = ry * 0.05
    objs = []

    def cring(zo, sx, sy, ys=0.0, fl=0.0, n_seg=28):
        pts = []
        for s in range(n_seg):
            a = (s / float(n_seg)) * 2.0 * math.pi
            ca, sa = math.cos(a), math.sin(a)
            pts.append(Vector((sa * rx * sx, cap_y + ys - ca * ry * sy,
                               cap_z + zo + fl * max(0.0, ca) ** 1.3)))
        return pts

    # Jade green band
    bbm = bmesh.new()
    sm.loft_rings(bbm, [cring(-0.04 * rz, 1.08, 1.10), cring(0.0, 1.10, 1.12), cring(0.20 * rz, 1.12, 1.14)],
                  closed_u=True, cap_bottom=True)
    band = sm.create_mesh_obj(f"{name}_CapBand", bbm, mat=mat_jade, collection=collection)
    sm.add_ink_outline(band, outline_mat, thickness=0.0024)
    objs.append(band)

    # Twin gold piping rings
    for idx, zp in enumerate([-0.02 * rz, 0.20 * rz]):
        gbm = bmesh.new()
        sm.loft_rings(gbm, [cring(zp - 0.018 * rz, 1.125, 1.145), cring(zp, 1.145, 1.165), cring(zp + 0.018 * rz, 1.125, 1.145)],
                      closed_u=True)
        objs.append(sm.create_mesh_obj(f"{name}_CapGold_{idx}", gbm, mat=mat_gold, collection=collection))

    # Flared navy crown
    cbm = bmesh.new()
    sm.loft_rings(cbm, [
        cring(0.20 * rz, 1.12, 1.14, 0.01 * ry),
        cring(0.46 * rz, 1.25, 1.27, 0.0, 0.14 * rz),
        cring(0.68 * rz, 1.33, 1.35, -0.02 * ry, 0.22 * rz),
        cring(0.76 * rz, 1.26, 1.28, -0.01 * ry, 0.19 * rz),
        cring(0.79 * rz, 0.96, 0.98, 0.0, 0.14 * rz),
    ], closed_u=True, cap_top=True)
    crown = sm.create_mesh_obj(f"{name}_CapCrown", cbm, mat=mat_navy, collection=collection)
    sm.add_ink_outline(crown, outline_mat, thickness=0.0028)
    objs.append(crown)

    # Curved dark visor
    vbm = bmesh.new()
    v_rings = []
    for (ext, drop) in [(0.0, 0.0), (0.35, -0.05), (0.72, -0.14), (1.0, -0.21)]:
        ring = []
        for s in range(18):
            u = -1.0 + 2.0 * (s / 17.0)
            a = u * math.radians(66)
            ca, sa = math.cos(a), math.sin(a)
            ring.append(Vector((sa * rx * (1.11 + 0.06 * ext * ca),
                                cap_y - ca * ry * 1.12 - (ca ** 1.3) * ry * 0.62 * ext,
                                cap_z - 0.02 * rz + drop * rz * (ca ** 1.1))))
        v_rings.append(ring)
    sm.loft_rings(vbm, v_rings, closed_u=False)
    visor = sm.create_mesh_obj(f"{name}_CapVisor", vbm, mat=mat_visor, collection=collection)
    vm = visor.modifiers.new("Solidify", "SOLIDIFY")
    vm.thickness = 0.006
    bpy.context.view_layer.objects.active = visor
    bpy.ops.object.modifier_apply(modifier=vm.name)
    sm.smooth_shade(visor)
    sm.add_ink_outline(visor, outline_mat, thickness=0.0022)
    objs.append(visor)

    # Centered gold bus badge (rotated around its OWN center!)
    emb = bmesh.new()
    uv_l = emb.loops.layers.uv.verify()
    br = rx * 0.27
    by = cap_y - ry * 1.30
    bz = cap_z + rz * 0.45
    n_b = 20
    fvs = [emb.verts.new(Vector((math.cos(a) * br, by - 0.010, bz + math.sin(a) * br)))
           for a in [(s / float(n_b)) * 2.0 * math.pi for s in range(n_b)]]
    bvs = [emb.verts.new(Vector((math.cos(a) * br, by + 0.016, bz + math.sin(a) * br)))
           for a in [(s / float(n_b)) * 2.0 * math.pi for s in range(n_b)]]
    vc = emb.verts.new(Vector((0.0, by - 0.012, bz)))
    for s in range(n_b):
        sn = (s + 1) % n_b
        f = emb.faces.new([vc, fvs[sn], fvs[s]])
        f.smooth = True
        for l in f.loops:
            co = l.vert.co
            l[uv_l].uv = (0.5 + co.x / (2.1 * br), 0.5 + (co.z - bz) / (2.1 * br))
        fr = emb.faces.new([fvs[s], fvs[sn], bvs[sn], bvs[s]])
        for l in fr.loops:
            l[uv_l].uv = (0.5, 0.05)
    piv = Vector((0.0, by, bz))
    brot = Euler((math.radians(-14), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    for v in emb.verts:
        v.co = piv + (brot @ (v.co - piv))
    badge = sm.create_mesh_obj(f"{name}_CapBadge", emb, mat=mat_badge, collection=collection)
    sm.add_ink_outline(badge, outline_mat, thickness=0.0020)
    objs.append(badge)
    return objs


def build_sm3ds_satchel(name, spec, side_hip, mat_leather, mat_brass, outline_mat, collection=None):
    """Crisp cross-body leather satchel hugging torso cleanly."""
    h = spec["h"]
    objs = []
    sh_side = -side_hip
    d_ch = spec["chest_d"] * 0.5 + 0.008 * h
    d_hi = spec["hip_d"] * 0.5 + 0.009 * h
    sh_w = spec["shoulder_w"] * 0.5
    hi_w = spec["hip_w"] * 0.5 + 0.010 * h
    z_sh = spec["z_shoulder"] + 0.014 * h
    z_hi = spec["z_hip"] - 0.012 * h

    n_s = 28
    s_pts = []
    for i in range(n_s):
        a = (i / float(n_s)) * 2.0 * math.pi
        uz = 0.5 * (1.0 + math.cos(a))
        z = z_hi + uz * (z_sh - z_hi)
        x = (side_hip * (hi_w + 0.010 * h)) * (1.0 - uz) + (sh_side * sh_w * 0.62) * uz
        dr = d_hi * (1.0 - uz) + d_ch * uz
        y = -math.sin(a) * (dr + 0.008 * h) + 0.002 * h
        s_pts.append(Vector((x, y, z)))

    sbm = bmesh.new()
    s_rings = []
    sw, st = 0.014 * h, 0.004 * h
    for i in range(n_s):
        p = s_pts[i]
        tang = (s_pts[(i + 1) % n_s] - s_pts[(i - 1) % n_s]).normalized()
        out = Vector((p.x, p.y, 0.0)).normalized()
        sv = tang.cross(out).normalized()
        ov = sv.cross(tang).normalized()
        if ov.dot(out) < 0:
            ov = -ov
        s_rings.append([p - sv * sw - ov * st, p + sv * sw - ov * st, p + sv * sw + ov * st, p - sv * sw + ov * st])
    s_rings.append(s_rings[0])
    sm.loft_rings(sbm, s_rings, closed_u=True)
    strap = sm.create_mesh_obj(f"{name}_SatchelStrap", sbm, mat=mat_leather, collection=collection)
    sm.add_ink_outline(strap, outline_mat, thickness=0.0020)
    objs.append(strap)

    bx = side_hip * (hi_w + 0.038 * h)
    bz = z_hi - 0.036 * h
    bw, bl, bh = 0.044 * h, 0.112 * h, 0.092 * h

    bbm = bmesh.new()
    bmesh.ops.create_cube(bbm, size=1.0)
    bmesh.ops.scale(bbm, vec=(bw, bl, bh), verts=bbm.verts)
    bmesh.ops.bevel(bbm, geom=list(bbm.edges), offset=0.008 * h, segments=2, affect="EDGES")
    bmesh.ops.translate(bbm, vec=(bx, 0.010 * h, bz), verts=bbm.verts)
    body = sm.create_mesh_obj(f"{name}_SatchelBody", bbm, mat=mat_leather, collection=collection)
    sm.add_ink_outline(body, outline_mat, thickness=0.0026)
    objs.append(body)

    fbm = bmesh.new()
    bmesh.ops.create_cube(fbm, size=1.0)
    bmesh.ops.scale(fbm, vec=(bw * 1.08, bl * 1.03, bh * 0.48), verts=fbm.verts)
    bmesh.ops.bevel(fbm, geom=list(fbm.edges), offset=0.006 * h, segments=2, affect="EDGES")
    bmesh.ops.translate(fbm, vec=(bx + side_hip * 0.004 * h, 0.010 * h, bz + bh * 0.25), verts=fbm.verts)
    flap = sm.create_mesh_obj(f"{name}_SatchelFlap", fbm, mat=mat_leather, collection=collection)
    sm.add_ink_outline(flap, outline_mat, thickness=0.0022)
    objs.append(flap)

    clm = bmesh.new()
    bmesh.ops.create_cube(clm, size=1.0)
    bmesh.ops.scale(clm, vec=(0.008 * h, 0.018 * h, 0.022 * h), verts=clm.verts)
    bmesh.ops.translate(clm, vec=(bx + side_hip * (bw * 0.56), 0.010 * h, bz + bh * 0.04), verts=clm.verts)
    objs.append(sm.create_mesh_obj(f"{name}_SatchelBuckle", clm, mat=mat_brass, collection=collection))
    return objs


def build_elio_backpack(name, spec, mat_pack, mat_strap, mat_metal, outline_mat, collection=None):
    """Build Elio/Japanese school backpack with crisp straps hugging shoulders cleanly."""
    h = spec["h"]
    objs = []
    d_ch = spec["chest_d"] * 0.5 + 0.006 * h
    z_mid = (spec["z_waist"] + spec["z_shoulder"]) * 0.50
    rw, rd, rh = 0.195 * h, 0.112 * h, 0.235 * h
    by = d_ch + rd * 0.52

    rbm = bmesh.new()
    bmesh.ops.create_cube(rbm, size=1.0)
    bmesh.ops.scale(rbm, vec=(rw, rd, rh), verts=rbm.verts)
    bmesh.ops.bevel(rbm, geom=list(rbm.edges), offset=0.018 * h, segments=3, affect="EDGES")
    bmesh.ops.translate(rbm, vec=(0.0, by, z_mid), verts=rbm.verts)
    pack = sm.create_mesh_obj(f"{name}_PackBody", rbm, mat=mat_pack, collection=collection)
    sm.add_ink_outline(pack, outline_mat, thickness=0.0028)
    objs.append(pack)

    # Crisp straps hugging over both shoulders (just like Elio's blue straps in Image 1!)
    z_top = spec["z_shoulder"] + 0.008 * h
    z_bot = spec["z_waist"] + 0.010 * h
    for side, sn in [(1.0, "L"), (-1.0, "R")]:
        sx = side * spec["chest_w"] * 0.36
        sbm = bmesh.new()
        pts = [
            Vector((sx * 0.90,  d_ch + 0.008 * h, z_top - 0.03 * h)),
            Vector((sx * 0.94,  0.003 * h,        z_top + 0.006 * h)),
            Vector((sx * 1.00, -d_ch - 0.006 * h, spec["z_chest"] + 0.01 * h)),
            Vector((sx * 1.05, -d_ch - 0.003 * h, spec["z_chest"] - 0.075 * h)),
            Vector((sx * 1.14,  0.000,            z_bot + 0.01 * h)),
            Vector((sx * 0.92,  d_ch + 0.010 * h, z_bot)),
        ]
        sw, st = 0.017 * h, 0.0045 * h
        s_rings = []
        for i, p in enumerate(pts):
            tang = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
            sv = Vector((1.0, 0.0, 0.0))
            ov = tang.cross(sv).normalized()
            s_rings.append([p - sv * sw - ov * st, p + sv * sw - ov * st, p + sv * sw + ov * st, p - sv * sw + ov * st])
        sm.loft_rings(sbm, s_rings, closed_u=True, cap_bottom=True, cap_top=True)
        st_o = sm.create_mesh_obj(f"{name}_PackStrap_{sn}", sbm, mat=mat_strap, collection=collection)
        sm.add_ink_outline(st_o, outline_mat, thickness=0.0020)
        objs.append(st_o)

    return objs


def build_armband_and_cuffs(name, aj, side, spec, mat_ab, mat_jade, mat_gold, outline_mat, collection=None):
    sh, wr, adir = aj["shoulder"], aj["wrist"], aj["arm_dir"]
    fwd = Vector((0.0, -1.0, 0.0))
    up_p = adir.cross(fwd).normalized()
    if up_p.z < 0:
        up_p = -up_p
    fwd_p = up_p.cross(adir).normalized()
    if fwd_p.y > 0:
        fwd_p = -fwd_p

    alen = (wr - sh).length
    r_bi = spec["arm_r"] * 1.11
    r_wr = spec["arm_r"] * 0.77
    objs = []
    sn = "L" if side > 0 else "R"

    def band(bname, t0, t1, rad, mat):
        bm = bmesh.new()
        rings = []
        for t in [t0, (t0 + t1) * 0.5, t1]:
            c = sh + adir * (t * alen)
            rings.append([c + up_p * (math.sin(a + (math.pi * 0.5 if side > 0 else -math.pi * 0.5)) * rad)
                          + fwd_p * (math.cos(a + (math.pi * 0.5 if side > 0 else -math.pi * 0.5)) * rad * 0.94)
                          for a in [(s / 18.0) * 2.0 * math.pi for s in range(18)]])
        sm.loft_rings(bm, rings, closed_u=True)
        o = sm.create_mesh_obj(bname, bm, mat=mat, collection=collection)
        sm.add_ink_outline(o, outline_mat, thickness=0.0018)
        return o

    objs.append(band(f"{name}_CuffJade_{sn}", 0.85, 0.91, r_wr * 1.07, mat_jade))
    objs.append(band(f"{name}_CuffGoldA_{sn}", 0.835, 0.852, r_wr * 1.10, mat_gold))
    objs.append(band(f"{name}_CuffGoldB_{sn}", 0.91, 0.926, r_wr * 1.09, mat_gold))
    if side > 0 and mat_ab is not None:
        objs.append(band(f"{name}_Armband_L", 0.22, 0.37, r_bi * 1.05, mat_ab))
    return objs


def build_clipboard(name, aj_l, spec, mat_board, mat_paper, mat_metal, outline_mat, collection=None):
    h = spec["h"]
    wr, adir, pin, pac = aj_l["wrist"], aj_l["arm_dir"], aj_l["palm_in"], aj_l["palm_across"]
    bw, bh, bt = 0.125 * h, 0.165 * h, 0.008 * h
    center = wr + adir * (0.048 * h) + pin * (0.024 * h) + pac * (0.025 * h)
    rot = Matrix(((pac.x, pin.x, adir.x), (pac.y, pin.y, adir.y), (pac.z, pin.z, adir.z))).to_4x4()
    objs = []

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(bw, bt, bh), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003 * h, segments=2, affect="EDGES")
    for v in bm.verts:
        v.co = center + (rot @ v.co)
    bo = sm.create_mesh_obj(f"{name}_Clipboard", bm, mat=mat_board, collection=collection)
    sm.add_ink_outline(bo, outline_mat, thickness=0.0022)
    objs.append(bo)

    pbm = bmesh.new()
    uv_l = pbm.loops.layers.uv.verify()
    pw, ph, py = bw * 0.43, bh * 0.42, bt * 0.56
    vs = [pbm.verts.new(center + (rot @ p)) for p in [Vector((-pw, py, -ph)), Vector((pw, py, -ph)), Vector((pw, py, ph)), Vector((-pw, py, ph))]]
    f = pbm.faces.new(vs)
    for l, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        l[uv_l].uv = uv
    objs.append(sm.create_mesh_obj(f"{name}_ClipboardPaper", pbm, mat=mat_paper, collection=collection))

    cbm = bmesh.new()
    bmesh.ops.create_cube(cbm, size=1.0)
    bmesh.ops.scale(cbm, vec=(bw * 0.36, bt * 1.4, 0.018 * h), verts=cbm.verts)
    for v in cbm.verts:
        v.co = center + (rot @ (v.co + Vector((0.0, bt * 0.5, bh * 0.45))))
    objs.append(sm.create_mesh_obj(f"{name}_ClipboardClip", cbm, mat=mat_metal, collection=collection))
    return objs


# ---------------------------------------------------------------------------
# CHARACTER 1: BUS GUIDE (1.70m, ~5.0 heads — Tokyo Bus Annai x Pokemon 3DS!)
# ---------------------------------------------------------------------------

def build_driver_sm3ds(pose_mode="salute", collection=None):
    h = 1.70
    spec = {
        "h": h,
        "head_rx": 0.118, "head_ry": 0.126, "head_rz": 0.144,
        "z_head": 1.505,
        "neck_r": 0.044,
        "z_shoulder": 1.315, "z_chest": 1.185, "z_waist": 0.990,
        "z_hip": 0.855, "z_crotch": 0.785, "z_knee": 0.450, "z_ankle": 0.092,
        "shoulder_w": 0.355, "chest_w": 0.305, "waist_w": 0.245, "hip_w": 0.290,
        "chest_d": 0.195, "waist_d": 0.172, "hip_d": 0.196,
        "shoulder_x": 0.155, "arm_len": 0.505, "arm_r": 0.041, "hand_len": 0.150,
        "leg_x": 0.080, "thigh_r": 0.068, "knee_r": 0.052, "calf_r": 0.054, "ankle_r": 0.038,
        "shoe_len": 0.248, "shoe_w": 0.094, "shoe_h": 0.080,
    }
    ink = sm.make_ink_outline_mat()
    m_face = sm.make_anime_mat("Drv_Face", image_path=os.path.join(TEX_DRV, "face_driver_sm3ds.png"))
    m_hair = sm.make_anime_mat("Drv_Hair", image_path=os.path.join(TEX_DRV, "hair_driver_sm3ds.png"))
    m_torso = sm.make_anime_mat("Drv_Torso", image_path=os.path.join(TEX_DRV, "torso_driver_sm3ds.png"))
    m_navy = sm.make_anime_mat("Drv_Navy", color=sm.srgb(32, 46, 68))
    m_jade = sm.make_anime_mat("Drv_Jade", color=sm.srgb(26, 118, 66))
    m_gold = sm.make_anime_mat("Drv_Gold", color=sm.srgb(224, 180, 52))
    m_visor = sm.make_anime_mat("Drv_Visor", color=sm.srgb(24, 28, 36))
    m_glove = sm.make_anime_mat("Drv_Glove", color=sm.srgb(242, 242, 238))
    m_leather = sm.make_anime_mat("Drv_Leather", color=sm.srgb(122, 74, 44))
    m_shoe = sm.make_anime_mat("Drv_Shoe", color=sm.srgb(38, 42, 50))
    m_sole = sm.make_anime_mat("Drv_Sole", color=sm.srgb(22, 24, 28))
    m_ab = sm.make_anime_mat("Drv_Armband", image_path=os.path.join(TEX_DRV, "tex_driver_armband.png"))
    m_badge = sm.make_anime_mat("Drv_CapBadge", image_path=os.path.join(TEX_DRV, "tex_driver_cap_badge.png"))
    m_board = sm.make_anime_mat("Drv_ClipBoard", color=(0.10, 0.44, 0.22))
    m_paper = sm.make_anime_mat("Drv_ClipPaper", image_path=os.path.join(TEX_DRV, "tex_driver_clipboard.png"))
    m_metal = sm.make_anime_mat("Drv_Metal", color=(0.72, 0.74, 0.78))

    name = "BusDriver"
    hd = sm.build_sm3ds_head(name, spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                             style="adult", mat_face=m_face, outline_mat=ink, collection=collection)
    hair = sm.build_sm3ds_hair(name, hd["landmarks"], m_hair, outline_mat=ink, style="driver_cap", collection=collection)
    cap = build_peaked_bus_cap(name, hd["landmarks"], m_navy, m_jade, m_gold, m_visor, m_badge, ink, collection=collection)

    neck, torso = sm.build_sm3ds_neck_and_torso(name, spec, m_face, m_torso, outline_mat=ink,
                                                blazer_hem_z=spec["z_hip"] - 0.065 * h, collection=collection)
    satchel = build_sm3ds_satchel(name, spec, 1.0, m_leather, m_gold, ink, collection=collection)
    arm_l = sm.build_sm3ds_arm_and_hand(name, 1.0, spec, m_navy, m_glove, mat_hand=m_glove, sleeve_fraction=0.99, outline_mat=ink, collection=collection)
    arm_r = sm.build_sm3ds_arm_and_hand(name, -1.0, spec, m_navy, m_glove, mat_hand=m_glove, sleeve_fraction=0.99, outline_mat=ink, collection=collection)
    cuff_l = build_armband_and_cuffs(name, arm_l["joints"], 1.0, spec, m_ab, m_jade, m_gold, ink, collection=collection)
    cuff_r = build_armband_and_cuffs(name, arm_r["joints"], -1.0, spec, None, m_jade, m_gold, ink, collection=collection)
    legs = sm.build_sm3ds_legs_and_shoes(name, spec, m_navy, m_face, m_shoe, m_sole, shorts=False, outline_mat=ink, collection=collection)
    clip = build_clipboard(name, arm_l["joints"], spec, m_board, m_paper, m_metal, ink, collection=collection) if pose_mode == "salute" else []

    arm_obj = sm.build_sm3ds_rig(name, spec, arm_l["joints"], arm_r["joints"], collection=collection)
    rigids = (
        [(hd["head"], "Head")]
        + [(o, "Head") for o in hd["ears"] + hair + cap]
        + [(o, "Hips") for o in satchel]
        + [(o, "Hand_L") for o in clip]
    )
    skinned = ([neck, torso]
               + [arm_l["sleeve"], arm_l["forearm_skin"], arm_l["hand"]]
               + [arm_r["sleeve"], arm_r["forearm_skin"], arm_r["hand"]]
               + cuff_l + cuff_r + legs)
    sm.bind_sm3ds_rig(arm_obj, skinned, rigids)

    if pose_mode == "salute":
        pose = {
            "Hips":       (0.0,   1.5,  -4.0),
            "Spine":      (1.0,  -1.5,   2.0),
            "Chest":      (-1.0, -1.0,   3.0),
            "Head":       (2.0,  -3.5,   4.0),
            "Shoulder_R": (0.0,   4.0,   0.0),
            "UpperArm_R": (-26.0, 42.0, -10.0),
            "Forearm_R":  (-26.0, 124.0, 24.0),
            "Hand_R":     (-8.0,  14.0,  6.0),
            "Shoulder_L": (0.0,  -4.0,   0.0),
            "UpperArm_L": (-10.0, 26.0,  6.0),
            "Forearm_L":  (-54.0, 14.0, -34.0),
            "Hand_L":     (10.0,  -6.0, -10.0),
            "Thigh_L":    (-3.0, -2.0,   3.0),
            "Shin_L":     (4.0,   0.0,   0.0),
            "Thigh_R":    (2.0,   1.5,  -2.0),
            "Shin_R":     (2.0,   0.0,   0.0),
        }
        sm.apply_sm3ds_pose_and_idle(arm_obj, pose, anim_name="Idle_Salute", breath=0.85, glance_yaw=7.0, salute=True)
    else:
        pose = {"UpperArm_L": (0.0, 10.0, 0.0), "UpperArm_R": (0.0, -10.0, 0.0)}
        sm.apply_sm3ds_pose_and_idle(arm_obj, pose, anim_name="Idle_Base", breath=0.6, glance_yaw=4.0)
    return arm_obj


# ---------------------------------------------------------------------------
# CHARACTER 2: URBAN COMMUTER ADULT (1.72m, ~5.1 heads — Sun & Moon Cool Adult!)
# ---------------------------------------------------------------------------

def build_adult_sm3ds(collection=None):
    h = 1.72
    spec = {
        "h": h,
        "head_rx": 0.116, "head_ry": 0.125, "head_rz": 0.143,
        "z_head": 1.525,
        "neck_r": 0.045,
        "z_shoulder": 1.335, "z_chest": 1.200, "z_waist": 1.000,
        "z_hip": 0.865, "z_crotch": 0.795, "z_knee": 0.455, "z_ankle": 0.092,
        "shoulder_w": 0.365, "chest_w": 0.312, "waist_w": 0.252, "hip_w": 0.295,
        "chest_d": 0.198, "waist_d": 0.174, "hip_d": 0.198,
        "shoulder_x": 0.160, "arm_len": 0.515, "arm_r": 0.042, "hand_len": 0.152,
        "leg_x": 0.082, "thigh_r": 0.069, "knee_r": 0.052, "calf_r": 0.055, "ankle_r": 0.039,
        "shoe_len": 0.252, "shoe_w": 0.095, "shoe_h": 0.082,
    }
    ink = sm.make_ink_outline_mat()
    m_face = sm.make_anime_mat("Adt_Face", image_path=os.path.join(TEX_WAIT, "face_adult_sm3ds.png"))
    m_hair = sm.make_anime_mat("Adt_Hair", image_path=os.path.join(TEX_WAIT, "hair_adult_sm3ds.png"))
    m_torso = sm.make_anime_mat("Adt_Torso", image_path=os.path.join(TEX_WAIT, "torso_adult_sm3ds.png"))
    m_coat = sm.make_anime_mat("Adt_Coat", color=sm.srgb(66, 92, 84))
    m_pants = sm.make_anime_mat("Adt_Pants", color=sm.srgb(46, 52, 64))
    m_leather = sm.make_anime_mat("Adt_Leather", color=sm.srgb(116, 68, 40))
    m_brass = sm.make_anime_mat("Adt_Brass", color=sm.srgb(210, 170, 64))
    m_shoe = sm.make_anime_mat("Adt_Shoe", color=sm.srgb(88, 52, 34))
    m_sole = sm.make_anime_mat("Adt_Sole", color=sm.srgb(36, 34, 32))

    name = "CommuterAdult"
    hd = sm.build_sm3ds_head(name, spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                             style="adult", mat_face=m_face, outline_mat=ink, collection=collection)
    hair = sm.build_sm3ds_hair(name, hd["landmarks"], m_hair, outline_mat=ink, style="adult_swept", collection=collection)

    neck, torso = sm.build_sm3ds_neck_and_torso(name, spec, m_face, m_torso, outline_mat=ink,
                                                blazer_hem_z=spec["z_hip"] - 0.068 * h, collection=collection)
    satchel = build_sm3ds_satchel(name, spec, -1.0, m_leather, m_brass, ink, collection=collection)
    arm_l = sm.build_sm3ds_arm_and_hand(name, 1.0, spec, m_coat, m_face, sleeve_fraction=0.88, outline_mat=ink, collection=collection)
    arm_r = sm.build_sm3ds_arm_and_hand(name, -1.0, spec, m_coat, m_face, sleeve_fraction=0.88, outline_mat=ink, collection=collection)
    legs = sm.build_sm3ds_legs_and_shoes(name, spec, m_pants, m_face, m_shoe, m_sole, shorts=False, outline_mat=ink, collection=collection)

    arm_obj = sm.build_sm3ds_rig(name, spec, arm_l["joints"], arm_r["joints"], collection=collection)
    rigids = [(hd["head"], "Head")] + [(o, "Head") for o in hd["ears"] + hair] + [(o, "Hips") for o in satchel]
    skinned = ([neck, torso]
               + [arm_l["sleeve"], arm_l["forearm_skin"], arm_l["hand"]]
               + [arm_r["sleeve"], arm_r["forearm_skin"], arm_r["hand"]]
               + legs)
    sm.bind_sm3ds_rig(arm_obj, skinned, rigids)

    pose = {
        "Hips":       (0.0,  -2.5,   4.0),
        "Spine":      (1.5,   2.0,  -2.0),
        "Chest":      (-1.0,  1.5,  -4.0),
        "Head":       (1.0,   3.0, -12.0),
        "Shoulder_L": (0.0,  -3.0,   0.0),
        "UpperArm_L": (-10.0, 22.0,  6.0),
        "Forearm_L":  (-46.0, 12.0, -34.0),
        "Hand_L":     (6.0,   -6.0, -6.0),
        "Shoulder_R": (0.0,   3.0,   0.0),
        "UpperArm_R": (4.0,  -24.0, -4.0),
        "Forearm_R":  (-16.0, -4.0,  8.0),
        "Hand_R":     (-4.0,   0.0,  0.0),
        "Thigh_L":    (-5.0, -2.5,   4.5),
        "Shin_L":     (7.0,   0.0,   0.0),
        "Thigh_R":    (2.5,   2.0,  -3.0),
        "Shin_R":     (1.5,   0.0,   0.0),
    }
    sm.apply_sm3ds_pose_and_idle(arm_obj, pose, anim_name="Idle_Wait", breath=1.0, glance_yaw=-9.0)
    return arm_obj


# ---------------------------------------------------------------------------
# CHARACTER 3: STUDENT KID (1.42m, ~4.5 heads — Iconic Elio Sun & Moon Style!)
# ---------------------------------------------------------------------------

def build_kid_sm3ds(collection=None):
    h = 1.42
    spec = {
        "h": h,
        "head_rx": 0.118, "head_ry": 0.125, "head_rz": 0.138,
        "z_head": 1.240,
        "neck_r": 0.041,
        "z_shoulder": 1.055, "z_chest": 0.940, "z_waist": 0.785,
        "z_hip": 0.680, "z_crotch": 0.625, "z_knee": 0.375, "z_ankle": 0.080,
        "shoulder_w": 0.295, "chest_w": 0.258, "waist_w": 0.222, "hip_w": 0.252,
        "chest_d": 0.170, "waist_d": 0.156, "hip_d": 0.172,
        "shoulder_x": 0.132, "arm_len": 0.425, "arm_r": 0.035, "hand_len": 0.132,
        "leg_x": 0.072, "thigh_r": 0.060, "knee_r": 0.046, "calf_r": 0.048, "ankle_r": 0.034,
        "shoe_len": 0.218, "shoe_w": 0.088, "shoe_h": 0.072,
    }
    ink = sm.make_ink_outline_mat()
    m_face = sm.make_anime_mat("Kid_Face", image_path=os.path.join(TEX_WAIT, "face_kid_sm3ds.png"))
    m_hair = sm.make_anime_mat("Kid_Hair", image_path=os.path.join(TEX_WAIT, "hair_kid_sm3ds.png"))
    m_torso = sm.make_anime_mat("Kid_Torso", image_path=os.path.join(TEX_WAIT, "torso_kid_sm3ds.png"))
    m_sleeve = sm.make_anime_mat("Kid_Sleeve", color=sm.srgb(46, 78, 146))
    m_shorts = sm.make_anime_mat("Kid_Shorts", image_path=os.path.join(TEX_WAIT, "shorts_kid_sm3ds.png"))
    m_cuff = sm.make_anime_mat("Kid_ShortCuff", color=sm.srgb(168, 52, 46))
    m_sock = sm.make_anime_mat("Kid_Sock", color=sm.srgb(242, 240, 234))
    m_shoe = sm.make_anime_mat("Kid_Shoe", color=sm.srgb(176, 54, 48))
    m_sole = sm.make_anime_mat("Kid_Sole", color=sm.srgb(240, 238, 232))
    m_cap = sm.make_anime_mat("Kid_Cap", color=sm.srgb(34, 38, 48))
    m_brim = sm.make_anime_mat("Kid_Brim", color=sm.srgb(46, 52, 66))
    m_logo = sm.make_anime_mat("Kid_CapLogo", image_path=os.path.join(TEX_WAIT, "tex_kid_cap_logo.png"))
    m_pack = sm.make_anime_mat("Kid_Pack", color=sm.srgb(68, 134, 184))
    m_strap = sm.make_anime_mat("Kid_Strap", color=sm.srgb(74, 146, 198))
    m_metal = sm.make_anime_mat("Kid_Metal", color=sm.srgb(196, 200, 208))

    name = "StudentKid"
    hd = sm.build_sm3ds_head(name, spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                             style="teen", mat_face=m_face, outline_mat=ink, collection=collection)
    hair = sm.build_sm3ds_hair(name, hd["landmarks"], m_hair, outline_mat=ink, style="kid_cap", collection=collection)
    cap = build_elio_cap(name, hd["landmarks"], m_cap, m_brim, m_logo, ink, collection=collection)

    neck, torso = sm.build_sm3ds_neck_and_torso(name, spec, m_face, m_torso, outline_mat=ink,
                                                blazer_hem_z=spec["z_hip"] + 0.028 * h, collection=collection)
    pack = build_elio_backpack(name, spec, m_pack, m_strap, m_metal, ink, collection=collection)
    arm_l = sm.build_sm3ds_arm_and_hand(name, 1.0, spec, m_sleeve, m_face, sleeve_fraction=0.34, outline_mat=ink, collection=collection)
    arm_r = sm.build_sm3ds_arm_and_hand(name, -1.0, spec, m_sleeve, m_face, sleeve_fraction=0.34, outline_mat=ink, collection=collection)
    legs = sm.build_sm3ds_legs_and_shoes(name, spec, m_shorts, m_face, m_shoe, m_sole,
                                         mat_sock=m_sock, mat_cuff=m_cuff, shorts=True,
                                         outline_mat=ink, collection=collection)

    arm_obj = sm.build_sm3ds_rig(name, spec, arm_l["joints"], arm_r["joints"], collection=collection)
    rigids = [(hd["head"], "Head")] + [(o, "Head") for o in hd["ears"] + hair + cap] + [(o, "Chest") for o in pack]
    skinned = ([neck, torso]
               + [arm_l["sleeve"], arm_l["forearm_skin"], arm_l["hand"]]
               + [arm_r["sleeve"], arm_r["forearm_skin"], arm_r["hand"]]
               + legs)
    sm.bind_sm3ds_rig(arm_obj, skinned, rigids)

    # Classic Elio confident relaxed stance (just like Image 1 & Image 4!)
    pose = {
        "Hips":       (1.5,   2.0,  -4.0),
        "Spine":      (2.0,  -1.5,   2.0),
        "Chest":      (1.0,  -1.0,  -2.0),
        "Head":       (-3.5, -4.0, -10.0),
        "Shoulder_R": (0.0,   3.0,   0.0),
        "UpperArm_R": (-8.0, -22.0, -5.0),
        "Forearm_R":  (-34.0, -8.0, 26.0),
        "Hand_R":     (4.0,    4.0,  6.0),
        "Shoulder_L": (0.0,  -3.0,   0.0),
        "UpperArm_L": (4.0,   24.0,  4.0),
        "Forearm_L":  (-18.0,  4.0, -10.0),
        "Hand_L":     (-4.0,   0.0,  0.0),
        "Thigh_L":    (-4.5, -2.5,   4.5),
        "Shin_L":     (6.5,   0.0,   0.0),
        "Thigh_R":    (3.0,   2.0,  -3.5),
        "Shin_R":     (2.5,   0.0,   0.0),
    }
    sm.apply_sm3ds_pose_and_idle(arm_obj, pose, anim_name="Idle_Wait", breath=1.2, glance_yaw=-10.0)
    return arm_obj


# ---------------------------------------------------------------------------
# Crisp Cel-Shaded Studio Render Setup
# ---------------------------------------------------------------------------

def setup_cel_studio(res_x=1500, res_y=900, samples=36):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = -0.10

    w = bpy.data.worlds.new("CelStudioWorld")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.58, 0.64, 0.72, 1.0)
        bg.inputs[1].default_value = 0.55

    fbm = bmesh.new()
    bmesh.ops.create_grid(fbm, x_segments=2, y_segments=2, size=14.0)
    fmat = sm.make_anime_mat("StudioFloor", color=(0.74, 0.77, 0.82))
    sm.create_mesh_obj("Studio_Floor", fbm, mat=fmat)

    # Single crisp directional anime Sun light -> razor-sharp 2-step cel shadow line!
    sd = bpy.data.lights.new("CelSun", type="SUN")
    sd.energy = 3.2
    sd.angle = math.radians(1.2)
    sd.color = (1.0, 0.97, 0.93)
    so = bpy.data.objects.new("CelSun", sd)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), math.radians(-14), math.radians(-32))


def add_cam(loc, target, lens=58.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    co = bpy.data.objects.new("Cam", cd)
    bpy.context.scene.collection.objects.link(co)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co
    return co


def count_tris():
    tot = 0
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.name.startswith("Studio"):
            o.data.calc_loop_triangles()
            tot += len(o.data.loop_triangles)
    return tot


def main():
    # 1. Build & export all 4 GLBs + .blend files (with clean matte Principled BSDF for Godot!)
    clear_scene()
    build_driver_sm3ds("base")
    print(f"SM3DS BusDriver base tris (incl. outlines): {count_tris()}")
    export_glb(os.path.join(DIR_DRV, "npc_bus_driver_base_01.glb"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR_DRV, "npc_bus_driver_base_01.blend"))

    clear_scene()
    build_driver_sm3ds("salute")
    print(f"SM3DS BusDriver salute tris (incl. outlines): {count_tris()}")
    export_glb(os.path.join(DIR_DRV, "npc_bus_driver_salute.glb"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR_DRV, "npc_bus_driver_salute.blend"))

    clear_scene()
    build_adult_sm3ds()
    print(f"SM3DS CommuterAdult tris (incl. outlines): {count_tris()}")
    export_glb(os.path.join(DIR_WAIT, "char_adult_bus_wait.glb"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR_WAIT, "char_adult_bus_wait.blend"))

    clear_scene()
    build_kid_sm3ds()
    print(f"SM3DS StudentKid tris (incl. outlines): {count_tris()}")
    export_glb(os.path.join(DIR_WAIT, "char_kid_bus_wait.glb"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR_WAIT, "char_kid_bus_wait.blend"))

    # 2. Render Crisp Pokemon Sun & Moon 2-Step Cel-Shaded Studio Lineup & Close-ups!
    clear_scene()
    setup_cel_studio(res_x=1500, res_y=900, samples=36)

    c1 = bpy.data.collections.new("Adult")
    bpy.context.scene.collection.children.link(c1)
    a1 = build_adult_sm3ds(collection=c1)
    a1.location = (-0.78, 0.0, 0.0)
    a1.rotation_euler = (0.0, 0.0, math.radians(-10))

    c2 = bpy.data.collections.new("Kid")
    bpy.context.scene.collection.children.link(c2)
    a2 = build_kid_sm3ds(collection=c2)
    a2.location = (0.02, -0.08, 0.0)
    a2.rotation_euler = (0.0, 0.0, math.radians(-6))

    c3 = bpy.data.collections.new("Driver")
    bpy.context.scene.collection.children.link(c3)
    a3 = build_driver_sm3ds("salute", collection=c3)
    a3.location = (0.82, 0.0, 0.0)
    a3.rotation_euler = (0.0, 0.0, math.radians(12))

    # Activate 2-step anime Toon Cel Shading for studio renders!
    sm.convert_materials_to_cycles_cel()

    cam = add_cam((0.0, -5.0, 1.02), (0.0, 0.0, 0.88), lens=54.0)
    bpy.context.scene.render.filepath = os.path.join(RENDERS, "render_sm3ds_chars_lineup.png")
    bpy.ops.render.render(write_still=True)

    # Tight portrait close-up of ALL 3 faces!
    bpy.context.scene.render.resolution_x = 1500
    bpy.context.scene.render.resolution_y = 820
    cam.location = Vector((0.02, -3.15, 1.38))
    cam.rotation_euler = (Vector((0.02, 0.0, 1.32)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 58.0
    bpy.context.scene.render.filepath = os.path.join(RENDERS, "render_sm3ds_chars_closeups.png")
    bpy.ops.render.render(write_still=True)

    # Tight Bus Guide 3/4 portrait (replaces old render_bus_driver_closeup.png)
    bpy.context.scene.render.resolution_x = 960
    bpy.context.scene.render.resolution_y = 960
    cam.location = Vector((1.16, -1.42, 1.50))
    cam.rotation_euler = (Vector((0.82, 0.0, 1.38)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 68.0
    bpy.context.scene.render.filepath = os.path.join(RENDERS, "render_bus_driver_closeup.png")
    bpy.ops.render.render(write_still=True)

    # Kid & Adult studio shot (replaces old render_bus_chars_studio.png)
    bpy.context.scene.render.resolution_x = 1280
    bpy.context.scene.render.resolution_y = 880
    cam.location = Vector((-0.38, -4.15, 0.98))
    cam.rotation_euler = (Vector((-0.36, 0.0, 0.86)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 56.0
    bpy.context.scene.render.filepath = os.path.join(RENDERS, "render_bus_chars_studio.png")
    bpy.ops.render.render(write_still=True)

    # 3. 4-View Bus Driver Turnaround (cel-shaded!)
    clear_scene()
    setup_cel_studio(res_x=1600, res_y=820, samples=32)
    for idx, (mode, xp, yaw) in enumerate([("base", -1.42, 0.0), ("base", -0.47, 90.0), ("base", 0.47, 180.0), ("salute", 1.42, -22.0)]):
        c = bpy.data.collections.new(f"T{idx}")
        bpy.context.scene.collection.children.link(c)
        a = build_driver_sm3ds(mode, collection=c)
        a.location = (xp, 0.0, 0.0)
        a.rotation_euler = (0.0, 0.0, math.radians(yaw))
    sm.convert_materials_to_cycles_cel()
    add_cam((0.0, -5.8, 1.02), (0.0, 0.0, 0.88), lens=50.0)
    bpy.context.scene.render.filepath = os.path.join(RENDERS, "render_bus_driver_turnaround.png")
    bpy.ops.render.render(write_still=True)

    print("ALL POKEMON SUN & MOON 3DS CHARACTERS BUILT, EXPORTED & CEL-RENDERED!")


if __name__ == "__main__":
    main()
