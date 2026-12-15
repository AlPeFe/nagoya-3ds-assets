"""
Build 2 New PSX / Tokyo Bus Guide x Nintendo 3DS NPCs for Sakae-machi Main Street
=================================================================================
Follows the psx-3ds-human-character skill end-to-end:
  1. Female Japanese Commuter (npc_nagoya_woman_psx3ds):
       - 1.60m (~4.7 heads), warm realistic female face, chin-length Japanese bob hair,
         camel-beige tailored coat over ivory knit & pendant, dark charcoal trousers,
         leather loafers, relaxed contrapposto waiting stance.
  2. Japanese City Bus Driver (npc_nagoya_driver_psx3ds):
       - 1.70m (~4.8 heads), dependable friendly 34yo Japanese driver face, structured
         peaked transit cap (navy crown, jade band, gold bus emblem, glossy visor),
         navy uniform blazer (sky-blue shirt, tie, brass buttons, ID badge, jade-piped
         pockets), TOKYO BUS armband & cuffs, white gloves, dark navy trousers & black
         derby shoes, welcoming professional transit-guide pose.

Exports clean .glb + .blend and renders 4-view turnarounds + 3-angle face QA portraits!
"""

import math
import os
import sys
import bmesh
import bpy
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_psx3ds_adult_npc as base

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
DIR_WOMAN = os.path.join(REPO, "assets", "npc_nagoya_woman_psx3ds")
DIR_DRV   = os.path.join(REPO, "assets", "npc_nagoya_driver_psx3ds")
TEX_OLD_DRV = os.path.join(REPO, "assets", "npc_bus_driver", "textures")
RENDERS   = os.path.join(REPO, "renders")
os.makedirs(RENDERS, exist_ok=True)


# ---------------------------------------------------------------------------
# Generalized Anatomical Head Builder (supports Female soft jaw & Driver calibration!)
# ---------------------------------------------------------------------------

def build_custom_psx3ds_head(name, center_z, head_rx, head_ry, head_rz,
                             mat_face, mat_skin, mat_hair,
                             lm_cfg, hair_style="bob_woman", collection=None):
    """
    Build sculpted anatomical low-poly head calibrated to exact measured grid landmarks.
    lm_cfg keys: v_mid, v_span, u_span, v_brow, v_eye, v_nose_tip, v_nostril,
                 v_lip_up, v_lip_mid, v_lip_lo, v_chin, female (bool)
    """
    n_seg, n_rings = 44, 32
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    is_fem = lm_cfg.get("female", False)

    rings, ring_uvs = [], []
    for ri in range(n_rings):
        t = ri / float(n_rings - 1)
        phi = -0.490 * math.pi + t * 0.980 * math.pi
        z_n = math.sin(phi)
        cos_p = math.cos(phi)
        v_tex = lm_cfg["v_mid"] + z_n * lm_cfg["v_span"]

        pts, uvs = [], []
        for si in range(n_seg):
            theta = (si / float(n_seg)) * 2.0 * math.pi
            ang = theta if theta <= math.pi else theta - 2.0 * math.pi
            abs_a, sin_t, cos_t = abs(ang), math.sin(ang), math.cos(ang)

            rx_m, ry_m = 1.0, 1.0
            rx_m *= 1.0 + 0.08 * base._gauss(z_n, 0.42, 0.36)
            if cos_t < 0.0:
                bw = (-cos_t) ** 1.25
                ry_m *= 1.0 + 0.14 * bw * base._gauss(z_n, 0.24, 0.46)
                if z_n < -0.22:
                    nt = base._smoothstep(-0.22, -0.90, z_n)
                    ry_m *= (1.0 - 0.36 * bw * nt)
                    rx_m *= (1.0 - 0.22 * bw * nt)

            if z_n < 0.05:
                jt = base._smoothstep(0.05, -0.95, z_n)
                fw, sw = max(0.0, cos_t), abs(sin_t)
                # Softer oval V-jaw for female, stronger gonial jaw for male bus driver!
                gonion = base._gauss(abs_a, 1.08, 0.34) * base._gauss(z_n, -0.48, 0.22)
                rx_m *= (1.0 - (0.36 if is_fem else 0.28) * (jt ** 1.20) * (0.42 + 0.58 * sw))
                rx_m += (0.032 if is_fem else 0.075) * gonion
                ry_m -= 0.085 * (fw ** 2.2) * base._gauss(z_n, -0.04, 0.55)
                if z_n < -0.78:
                    ut = base._smoothstep(-0.78, -0.98, z_n)
                    ry_m *= (1.0 - 0.22 * ut * (1.0 - 0.55 * fw))

            if z_n > 0.22 and cos_t > 0.0:
                ry_m -= 0.045 * (cos_t ** 2.0) * base._gauss(z_n, 0.48, 0.28)

            x = head_rx * rx_m * cos_p * sin_t
            y = -head_ry * ry_m * cos_p * cos_t
            z = center_z + head_rz * z_n

            # Seam-free continuous frontal-to-side UV blend
            xn_cl = max(-1.0, min(1.0, x / (head_rx * 0.98)))
            u_front = 0.5 + xn_cl * lm_cfg["u_span"]
            v_front = max(0.04, min(0.96, lm_cfg["v_mid"] + ((z - center_z) / head_rz) * lm_cfg["v_span"]))
            if cos_t >= 0.0:
                u_t, v_t = u_front, v_front
            else:
                bb = base._smoothstep(0.0, -0.45, cos_t)
                u_side = 0.86 if sin_t >= 0 else 0.14
                v_side = min(v_front, 0.45)
                u_t = u_front * (1.0 - bb) + u_side * bb
                v_t = v_front * (1.0 - bb) + v_side * bb

            # Sculpted 3D facial relief calibrated to exact measured landmarks!
            if cos_t > 0.15:
                du = abs(u_t - 0.50)
                brow_r = (0.038 if is_fem else 0.056) * base._gauss(v_tex, lm_cfg["v_brow"], 0.036) * base._gauss(du, 0.135, 0.095)
                y -= head_ry * brow_r

                socket = (0.060 if is_fem else 0.074) * base._gauss(v_tex, lm_cfg["v_eye"], 0.046) * base._gauss(du, 0.140, 0.075)
                eyeball = 0.024 * base._gauss(v_tex, lm_cfg["v_eye"], 0.022) * base._gauss(du, 0.140, 0.042)
                y += head_ry * (socket - eyeball)

                cheek = (0.056 if is_fem else 0.046) * base._gauss(v_tex, lm_cfg["v_eye"] - 0.10, 0.068) * base._gauss(du, 0.215, 0.074)
                hollow = (0.014 if is_fem else 0.024) * base._gauss(v_tex, lm_cfg["v_lip_mid"] + 0.04, 0.065) * base._gauss(du, 0.195, 0.060)
                y -= head_ry * (cheek - hollow)

                ntip = lm_cfg["v_nose_tip"]
                ntop = lm_cfg["v_eye"] + 0.02
                nproj_max = 0.145 if is_fem else 0.180
                if ntip - 0.065 < v_tex < ntop + 0.04 and du < 0.12:
                    if v_tex >= ntip:
                        nt = base._smoothstep(ntop + 0.02, ntip, v_tex)
                        bw = 0.025 + 0.017 * nt
                        y -= head_ry * nproj_max * (0.20 + 0.80 * (nt ** 1.10)) * base._gauss(du, 0.0, bw)
                    else:
                        ut = base._smoothstep(ntip - 0.05, ntip, v_tex)
                        y -= head_ry * nproj_max * ut * base._gauss(du, 0.0, 0.040)
                    ala = (0.044 if is_fem else 0.058) * base._gauss(du, 0.048, 0.022) * base._gauss(v_tex, lm_cfg["v_nostril"], 0.020)
                    y -= head_ry * ala

                muzzle = 0.038 * base._gauss(v_tex, lm_cfg["v_lip_mid"], 0.068) * base._gauss(du, 0.0, 0.115)
                up_lip = 0.034 * base._gauss(v_tex, lm_cfg["v_lip_up"], 0.016) * base._gauss(du, 0.0, 0.066)
                lip_in = -0.020 * base._gauss(v_tex, lm_cfg["v_lip_mid"], 0.009) * base._gauss(du, 0.0, 0.080)
                lo_lip = 0.036 * base._gauss(v_tex, lm_cfg["v_lip_lo"], 0.017) * base._gauss(du, 0.0, 0.060)
                cleft  = -0.024 * base._gauss(v_tex, lm_cfg["v_lip_lo"] - 0.052, 0.022) * base._gauss(du, 0.0, 0.072)
                chin_m = (0.048 if is_fem else 0.064) * base._gauss(v_tex, lm_cfg["v_chin"] + 0.03, 0.038) * base._gauss(du, 0.0, 0.080)
                y -= head_ry * (muzzle + up_lip + lip_in + lo_lip + cleft + chin_m)
                z -= head_rz * 0.024 * base._gauss(v_tex, lm_cfg["v_chin"] + 0.01, 0.045) * base._gauss(du, 0.0, 0.090)

            pts.append(Vector((x, y, z)))
            uvs.append((u_t, v_t))
        rings.append(pts)
        ring_uvs.append(uvs)

    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    for r in range(n_rings - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            try:
                f = bm.faces.new([bm_rings[r][s], bm_rings[r][sn], bm_rings[r + 1][sn], bm_rings[r + 1][s]])
                f.smooth = True
                for l, uv in zip(f.loops, [ring_uvs[r][s], ring_uvs[r][sn], ring_uvs[r + 1][sn], ring_uvs[r + 1][s]]):
                    l[uv_layer].uv = uv
            except ValueError:
                pass
    for r_idx, flip, cap_uv in [(0, True, (0.5, 0.06)), (n_rings - 1, False, (0.5, 0.96))]:
        c = sum((v.co for v in bm_rings[r_idx]), Vector()) / float(n_seg)
        vc = bm.verts.new(c)
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            vs = [vc, bm_rings[r_idx][sn], bm_rings[r_idx][s]] if flip else [vc, bm_rings[r_idx][s], bm_rings[r_idx][sn]]
            try:
                f = bm.faces.new(vs)
                f.smooth = True
                for l in f.loops:
                    l[uv_layer].uv = cap_uv
            except ValueError:
                pass

    head_obj = base.create_obj(f"{name}_Head", bm, mat=mat_face, collection=collection)

    # Sculpted 3D Human Ears
    ears = []
    z_brow = center_z + ((lm_cfg["v_brow"] - lm_cfg["v_mid"]) / lm_cfg["v_span"]) * head_rz
    z_nose = center_z + ((lm_cfg["v_nostril"] - lm_cfg["v_mid"]) / lm_cfg["v_span"]) * head_rz
    ear_z = (z_brow + z_nose) * 0.50 - (0.02 if is_fem else 0.06) * head_rz
    ear_h = (z_brow - z_nose) * (0.96 if is_fem else 1.04)
    ear_w = head_ry * (0.22 if is_fem else 0.25)
    ear_t = head_rx * (0.11 if is_fem else 0.13)
    for side, sn in [(1.0, "L"), (-1.0, "R")]:
        ebm = bmesh.new()
        er = []
        for ri in range(9):
            et = ri / 8.0
            rs = math.sin(et * 0.85 * math.pi)
            ring = []
            for si in range(12):
                a = (si / 12.0) * 2.0 * math.pi
                ez = math.sin(a) * ear_h * 0.5 * (0.36 + 0.64 * rs)
                ey = math.cos(a) * ear_w * (0.56 + 0.16 * math.sin(a)) * (0.36 + 0.64 * rs) + ear_w * 0.22 * et
                ex = side * (ear_t * (et ** 0.72))
                if 0.35 < et < 0.80 and math.cos(a) < 0.3:
                    ex -= side * ear_t * 0.32
                ring.append(Vector((ex, ey, ez)))
            er.append(ring)
        base.loft_rings(ebm, er, closed_u=True, cap_bottom=True, cap_top=True)
        ear = base.create_obj(f"{name}_Ear_{sn}", ebm, mat=mat_skin, collection=collection)
        ear.location = (side * head_rx * 0.93, head_ry * 0.06, ear_z)
        ear.rotation_euler = (math.radians(-5), math.radians(side * 5), math.radians(-side * 16))
        ears.append(ear)

    # --- Hairstyles ---
    hair_objs = []
    if hair_style == "bob_woman":
        # Graceful chin/neck-length Japanese layered bob framing jaw cleanly!
        hbm = bmesh.new()
        h_seg, h_rings = 40, 22
        hr = []
        for ri in range(h_rings):
            t = ri / float(h_rings - 1)  # 0=bottom bob hem around neck/jaw, 1=crown
            ring = []
            for si in range(h_seg):
                ang = (si / float(h_seg)) * 2.0 * math.pi
                if ang > math.pi:
                    ang -= 2.0 * math.pi
                ca, sa = math.cos(ang), math.sin(ang)  # +1 front, -1 back
                fw, bw, sw = max(0.0, ca), max(0.0, -ca), abs(sa)
                abs_a = abs(ang)

                # Front opens cleanly across face (abs_a < 0.95 -> hairline high at +0.76),
                # sides & back drape gracefully down to jaw/upper-neck level (-1.18)!
                side_curtain = base._smoothstep(0.75, 1.12, abs_a)
                z_bot = 0.78 * (1.0 - side_curtain) - 1.24 * side_curtain
                zn = z_bot + t * (1.03 - z_bot)

                # Smooth bob contour: full soft A-line volume around cheeks/jaw, gentle inward curl at bottom hem!
                if zn >= 0.0:
                    rh = math.sqrt(max(0.015, 1.0 - min(0.99, (zn * 0.94) ** 2)))
                else:
                    # Below mid-head, bob hangs down gracefully with slight fullness and soft inward curve at tips!
                    drop = min(1.0, (-zn) / 1.26)
                    rh = 1.00 + 0.09 * math.sin(drop * math.pi * 0.85) - 0.14 * (drop ** 2.4)

                vol_x = 1.10 + 0.05 * sw * (1.0 - t * 0.4)
                vol_y = 1.10 + 0.13 * (bw ** 1.1) * (1.0 - t * 0.3)
                if ri == 0:
                    vol_x *= 0.92
                    vol_y *= 0.92
                ring.append(Vector((head_rx * vol_x * rh * sa,
                                    -head_ry * vol_y * rh * ca + head_ry * 0.06,
                                    center_z + head_rz * (1.04 * zn + 0.04))))
            hr.append(ring)
        base.loft_rings(hbm, hr, closed_u=True, cap_top=True, uv_scale=(2.0, 0.94), uv_offset=(0.0, 0.02))
        hair_objs.append(base.create_obj(f"{name}_HairBob", hbm, mat=mat_hair, collection=collection))

        # Sleek, flat Japanese side-swept bangs & soft face-framing cheek strands
        def bob_lock(lname, a0, z0, a1, z1, w_b, th_b, lift=0.025, n_pts=8):
            lbm = bmesh.new()
            pts, l_rings = [], []
            for i in range(n_pts):
                u = i / float(n_pts - 1)
                ang = a0 + (a1 - a0) * (u ** 1.05)
                zn = z0 + (z1 - z0) * u
                re = math.sqrt(max(0.18, 1.0 - min(0.92, (max(0.0, zn) * 0.92) ** 2))) if zn > 0 else (1.03 - 0.09 * min(1.0, abs(zn)))
                # Tuck root smoothly INSIDE the bob shell at u=0, then emerge cleanly over forehead!
                root_tuck = base._smoothstep(0.0, 0.30, u)
                sc = 1.01 + 0.070 * root_tuck + lift * math.sin(u * math.pi * 0.85) - 0.015 * (u ** 2.0)
                pts.append(Vector((head_rx * re * math.sin(ang) * sc,
                                   -head_ry * re * math.cos(ang) * sc + head_ry * 0.03,
                                   center_z + head_rz * (zn + 0.03))))
            for i, p in enumerate(pts):
                u = i / float(n_pts - 1)
                tang = (pts[min(n_pts - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
                ref = Vector((p.x, p.y, 0.0))
                ref = ref.normalized() if ref.length > 1e-4 else Vector((0.0, -1.0, 0.0))
                sv = tang.cross(ref).normalized()
                ov = sv.cross(tang).normalized()
                if ov.dot(ref) < 0:
                    ov = -ov
                w = w_b * 0.5 * (0.85 + 0.20 * math.sin(u * math.pi * 0.65)) * ((1.0 - u) ** 0.45 + 0.16)
                th = th_b * 0.5 * ((1.0 - u) ** 0.55 + 0.14)
                l_rings.append([p - sv * w, p - ov * th * 0.3, p + sv * w,
                                p + sv * w * 0.45 + ov * th, p + ov * th * 1.02, p - sv * w * 0.45 + ov * th])
            base.loft_rings(lbm, l_rings, closed_u=True, cap_bottom=True, cap_top=True, uv_scale=(0.40, 0.88), uv_offset=(0.25, 0.05))
            return base.create_obj(lname, lbm, mat=mat_hair, collection=collection)

        locks = [
            # Soft, sleek 65/35 Japanese side-swept bangs tucked into bob crown & resting above brows
            ( 0.34, 0.86, -0.56, 0.48, head_rx * 0.54, head_rx * 0.038, 0.022),
            ( 0.28, 0.86, -0.20, 0.54, head_rx * 0.44, head_rx * 0.036, 0.022),
            ( 0.36, 0.85,  0.72, 0.36, head_rx * 0.44, head_rx * 0.038, 0.020),
            (-0.40, 0.82, -0.78, 0.32, head_rx * 0.42, head_rx * 0.038, 0.020),
            # Soft cheek-hugging bob tapers integrated smoothly with HairBob
            ( 0.86, 0.55,  0.96, -1.02, head_rx * 0.30, head_rx * 0.044, 0.018),
            (-0.86, 0.55, -0.96, -1.02, head_rx * 0.30, head_rx * 0.044, 0.018),
        ]
        for idx, lk in enumerate(locks):
            hair_objs.append(bob_lock(f"{name}_HairLock_{idx:02d}", *lk))
    else:
        # Neat short Japanese bus-driver haircut with natural temple sideburns & smooth nape UNDER peaked cap!
        hbm = bmesh.new()
        h_seg, h_rings = 38, 18
        hr = []
        for ri in range(h_rings):
            t = ri / float(h_rings - 1)
            ring = []
            for si in range(h_seg):
                ang = (si / float(h_seg)) * 2.0 * math.pi
                if ang > math.pi:
                    ang -= 2.0 * math.pi
                ca, sa = math.cos(ang), math.sin(ang)
                fw, bw, sw, abs_a = max(0.0, ca), max(0.0, -ca), abs(sa), abs(ang)
                # Forehead open up to cap line (abs_a < 0.78), neat sideburns along temples (0.85..1.30),
                # clean arch right over ear top (1.42..1.65), tapering smoothly down the nape (>1.70)!
                temple_sb = base._gauss(abs_a, 1.08, 0.24)
                ear_cut   = base._gauss(abs_a, 1.52, 0.16)
                behind    = base._smoothstep(1.65, 2.05, abs_a)
                z_bot = (0.58 * (fw ** 1.35)
                         - 0.22 * temple_sb
                         + 0.14 * ear_cut * (1.0 - behind)
                         - 0.70 * behind)
                z_bot = max(-0.74, min(0.62, z_bot))
                # Stop crown inside cap so hair never pokes out above cap band,
                # and keep vol_x > 1.09 at temples so skull NEVER clips through sideburns!
                zn = z_bot + t * (0.84 - z_bot)
                rh = math.sqrt(max(0.02, 1.0 - min(0.99, (zn * 0.95) ** 2)))
                vol_x = 1.115 - 0.05 * base._smoothstep(0.05, -0.60, zn)
                vol_y = 1.110 + 0.08 * (bw ** 1.1) * base._gauss(zn, 0.10, 0.48)
                if ri == 0:
                    vol_x *= 0.965
                    vol_y *= 0.965
                ring.append(Vector((head_rx * vol_x * rh * sa,
                                    -head_ry * vol_y * rh * ca + head_ry * 0.03,
                                    center_z + head_rz * (1.02 * zn + 0.02))))
            hr.append(ring)
        base.loft_rings(hbm, hr, closed_u=True, cap_top=True, uv_scale=(2.0, 0.94), uv_offset=(0.0, 0.02))
        hair_objs.append(base.create_obj(f"{name}_HairMain", hbm, mat=mat_hair, collection=collection))

    return {"head": head_obj, "ears": ears, "hair": hair_objs}


# ---------------------------------------------------------------------------
# Bus Driver Peaked Transit Cap & Sleeve Armband / Cuffs (Grounded PSX/3DS!)
# ---------------------------------------------------------------------------

def _set_repeat(mat):
    """Enable seamless UV repeat for tileable hair strand textures (prevents EXTEND horizontal smear!)."""
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                n.extension = "REPEAT"


def build_psx3ds_transit_cap(name, center_z, rx, ry, rz,
                             mat_navy, mat_jade, mat_gold, mat_visor, mat_badge, collection=None):
    cap_z = center_z + rz * 0.53
    cap_y = ry * 0.06
    objs = []

    def cring(zo, sx, sy, ys=0.0, fl=0.0, n_seg=32):
        pts = []
        for s in range(n_seg):
            a = (s / float(n_seg)) * 2.0 * math.pi
            ca, sa = math.cos(a), math.sin(a)
            pts.append(Vector((sa * rx * sx, cap_y + ys - ca * ry * sy,
                               cap_z + zo + fl * max(0.0, ca) ** 1.3)))
        return pts

    # Jade green band
    bbm = bmesh.new()
    base.loft_rings(bbm, [cring(-0.04 * rz, 1.11, 1.13), cring(0.0, 1.13, 1.15), cring(0.19 * rz, 1.15, 1.17)],
                    closed_u=True, cap_bottom=True)
    objs.append(base.create_obj(f"{name}_CapBand", bbm, mat=mat_jade, collection=collection))

    # Twin brass piping rings
    for idx, zp in enumerate([-0.02 * rz, 0.19 * rz]):
        gbm = bmesh.new()
        base.loft_rings(gbm, [cring(zp - 0.016 * rz, 1.155, 1.175), cring(zp, 1.175, 1.195), cring(zp + 0.016 * rz, 1.155, 1.175)],
                        closed_u=True)
        objs.append(base.create_obj(f"{name}_CapGold_{idx}", gbm, mat=mat_gold, collection=collection))

    # Flared dark-navy wool crown
    cbm = bmesh.new()
    base.loft_rings(cbm, [
        cring(0.19 * rz, 1.15, 1.17, 0.01 * ry),
        cring(0.44 * rz, 1.26, 1.28, 0.0, 0.13 * rz),
        cring(0.66 * rz, 1.33, 1.35, -0.02 * ry, 0.21 * rz),
        cring(0.74 * rz, 1.27, 1.29, -0.01 * ry, 0.18 * rz),
        cring(0.77 * rz, 0.96, 0.98, 0.0, 0.13 * rz),
    ], closed_u=True, cap_top=True)
    objs.append(base.create_obj(f"{name}_CapCrown", cbm, mat=mat_navy, collection=collection))

    # Glossy curved black visor
    vbm = bmesh.new()
    v_rings = []
    for (ext, drop) in [(0.0, 0.0), (0.35, -0.035), (0.72, -0.105), (1.0, -0.175)]:
        ring = []
        for s in range(18):
            u = -1.0 + 2.0 * (s / 17.0)
            a = u * math.radians(66)
            ca, sa = math.cos(a), math.sin(a)
            ring.append(Vector((sa * rx * (1.10 + 0.06 * ext * ca),
                                cap_y - ca * ry * 1.11 - (ca ** 1.3) * ry * 0.62 * ext,
                                cap_z - 0.02 * rz + drop * rz * (ca ** 1.1))))
        v_rings.append(ring)
    base.loft_rings(vbm, v_rings, closed_u=False)
    visor = base.create_obj(f"{name}_CapVisor", vbm, mat=mat_visor, collection=collection)
    vm = visor.modifiers.new("Solidify", "SOLIDIFY")
    vm.thickness = 0.006
    bpy.context.view_layer.objects.active = visor
    bpy.ops.object.modifier_apply(modifier=vm.name)
    base.smooth_shade(visor)
    objs.append(visor)

    # Centered gold bus badge (rotated around its OWN center!)
    emb = bmesh.new()
    uv_l = emb.loops.layers.uv.verify()
    br = rx * 0.26
    by = cap_y - ry * 1.28
    bz = cap_z + rz * 0.44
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
    objs.append(base.create_obj(f"{name}_CapBadge", emb, mat=mat_badge, collection=collection))
    return objs


def build_driver_armband_and_cuffs(name, aj, side, spec, mat_ab, mat_jade, mat_gold, collection=None):
    sh, wr = aj["shoulder"], aj["wrist"]
    adir = (wr - sh).normalized()
    fwd = Vector((0.0, -1.0, 0.0))
    up_p = adir.cross(fwd).normalized()
    if up_p.z < 0:
        up_p = -up_p
    fwd_p = up_p.cross(adir).normalized()
    if fwd_p.y > 0:
        fwd_p = -fwd_p

    alen = (wr - sh).length
    r_bi = spec["arm_r"] * 1.03
    r_wr = spec["arm_r"] * 0.78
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
        base.loft_rings(bm, rings, closed_u=True)
        return base.create_obj(bname, bm, mat=mat, collection=collection)

    objs.append(band(f"{name}_Sleeve_CuffJade_{sn}", 0.85, 0.91, r_wr * 1.05, mat_jade))
    objs.append(band(f"{name}_Sleeve_CuffGoldA_{sn}", 0.835, 0.852, r_wr * 1.08, mat_gold))
    objs.append(band(f"{name}_Sleeve_CuffGoldB_{sn}", 0.91, 0.926, r_wr * 1.07, mat_gold))
    if side > 0 and mat_ab is not None:
        objs.append(band(f"{name}_Sleeve_Armband_L", 0.24, 0.39, r_bi * 1.04, mat_ab))
    return objs


# ---------------------------------------------------------------------------
# NPC 1: JAPANESE FEMALE OFFICE COMMUTER (1.60m, ~4.7 heads)
# ---------------------------------------------------------------------------

def build_nagoya_woman(pose_relaxed=True, collection=None):
    tex = os.path.join(DIR_WOMAN, "textures")
    h = 1.60
    spec = {
        "h": h,
        "head_rx": 0.106, "head_ry": 0.120, "head_rz": 0.140,
        "z_head": 1.415,
        "neck_r": 0.041,
        "z_shoulder": 1.235, "z_chest": 1.110, "z_waist": 0.935,
        "z_hip": 0.805, "z_crotch": 0.740, "z_knee": 0.420, "z_ankle": 0.085,
        "shoulder_w": 0.342, "chest_w": 0.300, "waist_w": 0.244, "hip_w": 0.308,
        "chest_d": 0.195, "waist_d": 0.168, "hip_d": 0.200,
        "shoulder_x": 0.150, "arm_len": 0.475, "arm_r": 0.039, "hand_len": 0.138,
        "leg_x": 0.080, "thigh_r": 0.068, "knee_r": 0.050, "calf_r": 0.052, "ankle_r": 0.036,
        "shoe_len": 0.228, "shoe_w": 0.086, "shoe_h": 0.072,
    }
    lm_cfg = {
        "v_mid": 0.550, "v_span": 0.420, "u_span": 0.295,
        "v_brow": 0.680, "v_eye": 0.595, "v_nose_tip": 0.440, "v_nostril": 0.415,
        "v_lip_up": 0.340, "v_lip_mid": 0.318, "v_lip_lo": 0.285, "v_chin": 0.165,
        "female": True,
    }

    m_face  = base.make_psx_mat("PSX3DS_W_Face", image_path=os.path.join(tex, "tex_adult_face_512.png"), roughness=0.66, specular=0.16)
    m_skin  = base.make_psx_mat("PSX3DS_W_Skin", image_path=os.path.join(tex, "tex_adult_skin_256.png"), roughness=0.68, specular=0.16)
    m_hair  = base.make_psx_mat("PSX3DS_W_Hair", image_path=os.path.join(tex, "tex_hair_512.png"), roughness=0.50, specular=0.28)
    _set_repeat(m_hair)
    m_front = base.make_psx_mat("PSX3DS_W_CoatFront", image_path=os.path.join(tex, "tex_jacket_front_512.png"), roughness=0.86, specular=0.08)
    m_back  = base.make_psx_mat("PSX3DS_W_CoatBack", image_path=os.path.join(tex, "tex_jacket_back_512.png"), roughness=0.86, specular=0.08)
    m_slv   = base.make_psx_mat("PSX3DS_W_Sleeve", image_path=os.path.join(tex, "tex_sleeve_256.png"), roughness=0.86, specular=0.08)
    m_cuff  = base.make_psx_mat("PSX3DS_W_KnitCuff", color=base.srgb(232, 224, 210), roughness=0.85, specular=0.06)
    m_pants = base.make_psx_mat("PSX3DS_W_Pants", image_path=os.path.join(tex, "tex_pants_512.png"), roughness=0.86, specular=0.08)
    m_shoe  = base.make_psx_mat("PSX3DS_W_Shoe", image_path=os.path.join(tex, "tex_adult_shoe_256.png"), roughness=0.38, specular=0.34)
    m_sole  = base.make_psx_mat("PSX3DS_W_Sole", color=base.srgb(30, 24, 20), roughness=0.82, specular=0.10)

    name = "NagoyaWoman"
    hd = build_custom_psx3ds_head(name, spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                                  m_face, m_skin, m_hair, lm_cfg, hair_style="bob_woman", collection=collection)
    neck, torso = base.build_psx3ds_torso_and_neck(name, spec, m_skin, m_front, m_back, collection=collection)
    # Trim upper 7% of driver torso V so the painted inner-collar arch aligns crisply at neck base!
    if torso.data.uv_layers.active:
        for loop in torso.data.uv_layers.active.data:
            loop.uv.y = min(0.89, loop.uv.y * 0.93)
    arm_l = base.build_psx3ds_arm_and_hand(name, 1.0, spec, m_slv, m_cuff, m_skin, collection=collection)
    arm_r = base.build_psx3ds_arm_and_hand(name, -1.0, spec, m_slv, m_cuff, m_skin, collection=collection)
    legs = base.build_psx3ds_legs_and_shoes(name, spec, m_pants, m_shoe, m_sole, collection=collection)

    rigids = [(hd["head"], "Head")] + [(o, "Head") for o in hd["ears"] + hd["hair"]]
    skinned = ([neck, torso]
               + [arm_l["sleeve"], arm_l["cuff"], arm_l["hand"]]
               + [arm_r["sleeve"], arm_r["cuff"], arm_r["hand"]]
               + legs)
    arm_obj = base.build_and_bind_rig(name, spec, arm_l["joints"], arm_r["joints"], skinned, rigids, collection=collection)

    if pose_relaxed:
        pose = {
            "Hips":       (0.0,   2.0, -3.5),
            "Spine":      (1.0,  -1.5,  2.0),
            "Chest":      (-0.5, -1.0,  2.5),
            "Head":       (1.5,  -2.5, -8.0),
            "Shoulder_L": (0.0,  -2.0,  0.0),
            "UpperArm_L": (-6.0, 26.0,  4.0),
            "Forearm_L":  (-34.0, 8.0, -24.0),
            "Hand_L":     (6.0,  -4.0,  0.0),
            "Shoulder_R": (0.0,   2.0,  0.0),
            "UpperArm_R": (2.0, -26.0, -4.0),
            "Forearm_R":  (-18.0,-4.0, 10.0),
            "Hand_R":     (-4.0,  0.0,  0.0),
            "Thigh_L":    (2.0,  -1.5,  2.5),
            "Shin_L":     (2.0,   0.0,  0.0),
            "Thigh_R":    (-4.5,  2.0, -3.5),
            "Shin_R":     (6.0,   0.0,  0.0),
        }
    else:
        pose = {"UpperArm_L": (0.0, 18.0, 0.0), "UpperArm_R": (0.0, -18.0, 0.0)}

    base.apply_living_idle(arm_obj, pose, anim_name="Idle_Stand")
    return arm_obj


# ---------------------------------------------------------------------------
# NPC 2: JAPANESE CITY BUS DRIVER (1.70m, ~4.8 heads — Tokyo Bus Guide Style!)
# ---------------------------------------------------------------------------

def build_nagoya_driver(pose_relaxed=True, collection=None):
    tex = os.path.join(DIR_DRV, "textures")
    h = 1.70
    spec = {
        "h": h,
        "head_rx": 0.113, "head_ry": 0.129, "head_rz": 0.146,
        "z_head": 1.500,
        "neck_r": 0.048,
        "z_shoulder": 1.310, "z_chest": 1.180, "z_waist": 0.990,
        "z_hip": 0.855, "z_crotch": 0.785, "z_knee": 0.448, "z_ankle": 0.092,
        "shoulder_w": 0.396, "chest_w": 0.338, "waist_w": 0.284, "hip_w": 0.322,
        "chest_d": 0.214, "waist_d": 0.192, "hip_d": 0.212,
        "shoulder_x": 0.172, "arm_len": 0.510, "arm_r": 0.045, "hand_len": 0.152,
        "leg_x": 0.086, "thigh_r": 0.074, "knee_r": 0.056, "calf_r": 0.058, "ankle_r": 0.041,
        "shoe_len": 0.256, "shoe_w": 0.098, "shoe_h": 0.082,
    }
    # Calibrated specifically to /tmp/driver_grids/face_grid.png (eyes ~44%, nose ~60%, lips ~72%, chin ~90%)!
    lm_cfg = {
        "v_mid": 0.515, "v_span": 0.425, "u_span": 0.305,
        "v_brow": 0.650, "v_eye": 0.560, "v_nose_tip": 0.400, "v_nostril": 0.380,
        "v_lip_up": 0.295, "v_lip_mid": 0.275, "v_lip_lo": 0.245, "v_chin": 0.115,
        "female": False,
    }

    m_face  = base.make_psx_mat("PSX3DS_D_Face", image_path=os.path.join(tex, "tex_adult_face_512.png"), roughness=0.68, specular=0.16)
    m_skin  = base.make_psx_mat("PSX3DS_D_Skin", image_path=os.path.join(tex, "tex_adult_skin_256.png"), roughness=0.70, specular=0.16)
    m_hair  = base.make_psx_mat("PSX3DS_D_Hair", image_path=os.path.join(tex, "tex_hair_512.png"), roughness=0.58, specular=0.22)
    _set_repeat(m_hair)
    m_front = base.make_psx_mat("PSX3DS_D_UniformFront", image_path=os.path.join(tex, "tex_jacket_front_512.png"), roughness=0.84, specular=0.10)
    m_back  = base.make_psx_mat("PSX3DS_D_UniformBack", image_path=os.path.join(tex, "tex_jacket_back_512.png"), roughness=0.84, specular=0.10)
    m_slv   = base.make_psx_mat("PSX3DS_D_Sleeve", image_path=os.path.join(tex, "tex_sleeve_256.png"), roughness=0.84, specular=0.10)
    m_glove = base.make_psx_mat("PSX3DS_D_WhiteGlove", color=base.srgb(236, 236, 232), roughness=0.76, specular=0.10)
    m_pants = base.make_psx_mat("PSX3DS_D_Pants", image_path=os.path.join(tex, "tex_pants_512.png"), roughness=0.86, specular=0.08)
    m_shoe  = base.make_psx_mat("PSX3DS_D_Shoe", image_path=os.path.join(tex, "tex_adult_shoe_256.png"), roughness=0.32, specular=0.40)
    m_sole  = base.make_psx_mat("PSX3DS_D_Sole", color=base.srgb(20, 22, 26), roughness=0.82, specular=0.10)
    m_jade  = base.make_psx_mat("PSX3DS_D_Jade", color=base.srgb(26, 114, 64), roughness=0.68, specular=0.14)
    m_gold  = base.make_psx_mat("PSX3DS_D_Brass", color=base.srgb(206, 166, 52), roughness=0.32, metallic=0.72, specular=0.45)
    m_visor = base.make_psx_mat("PSX3DS_D_Visor", color=base.srgb(18, 20, 26), roughness=0.18, specular=0.60)
    m_ab    = base.make_psx_mat("PSX3DS_D_Armband", image_path=os.path.join(TEX_OLD_DRV, "tex_driver_armband.png"), roughness=0.68, specular=0.12)
    m_badge = base.make_psx_mat("PSX3DS_D_CapBadge", image_path=os.path.join(TEX_OLD_DRV, "tex_driver_cap_badge.png"), roughness=0.36, metallic=0.50, specular=0.40)

    name = "NagoyaDriver"
    hd = build_custom_psx3ds_head(name, spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                                  m_face, m_skin, m_hair, lm_cfg, hair_style="driver_cap", collection=collection)
    cap_objs = build_psx3ds_transit_cap(name, spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                                        m_slv, m_jade, m_gold, m_visor, m_badge, collection=collection)
    neck, torso = base.build_psx3ds_torso_and_neck(name, spec, m_skin, m_front, m_back, collection=collection)
    # Trim upper 7% of driver torso V so the painted inner-collar arch aligns crisply at neck base!
    if torso.data.uv_layers.active:
        for loop in torso.data.uv_layers.active.data:
            loop.uv.y = min(0.89, loop.uv.y * 0.93)
    arm_l = base.build_psx3ds_arm_and_hand(name, 1.0, spec, m_slv, m_glove, m_glove, collection=collection)
    arm_r = base.build_psx3ds_arm_and_hand(name, -1.0, spec, m_slv, m_glove, m_glove, collection=collection)
    cuff_l = build_driver_armband_and_cuffs(name, arm_l["joints"], 1.0, spec, m_ab, m_jade, m_gold, collection=collection)
    cuff_r = build_driver_armband_and_cuffs(name, arm_r["joints"], -1.0, spec, None, m_jade, m_gold, collection=collection)
    legs = base.build_psx3ds_legs_and_shoes(name, spec, m_pants, m_shoe, m_sole, collection=collection)

    rigids = [(hd["head"], "Head")] + [(o, "Head") for o in hd["ears"] + hd["hair"] + cap_objs]
    skinned = ([neck, torso]
               + [arm_l["sleeve"], arm_l["cuff"], arm_l["hand"]]
               + [arm_r["sleeve"], arm_r["cuff"], arm_r["hand"]]
               + cuff_l + cuff_r + legs)
    arm_obj = base.build_and_bind_rig(name, spec, arm_l["joints"], arm_r["joints"], skinned, rigids, collection=collection)

    if pose_relaxed:
        # Friendly, composed Japanese bus-driver stance (hands neatly folded / welcoming at bus stop!)
        pose = {
            "Hips":       (0.0,  -1.5,  2.5),
            "Spine":      (0.5,   1.0, -1.5),
            "Chest":      (-0.5,  1.0, -1.5),
            "Head":       (1.0,  -2.0,  4.0),
            # Right arm crisp welcoming gesture slightly forward-bent, left arm calm & poised
            "Shoulder_R": (0.0,   2.0,  0.0),
            "UpperArm_R": (-12.0,-24.0,-4.0),
            "Forearm_R":  (-42.0,-10.0, 24.0),
            "Hand_R":     (6.0,   4.0,  4.0),
            "Shoulder_L": (0.0,  -2.0,  0.0),
            "UpperArm_L": (2.0,  26.0,  3.0),
            "Forearm_L":  (-18.0, 4.0, -8.0),
            "Hand_L":     (-4.0,  0.0,  0.0),
            "Thigh_L":    (-3.0, -1.5,  3.0),
            "Shin_L":     (4.0,   0.0,  0.0),
            "Thigh_R":    (1.5,   1.5, -2.0),
            "Shin_R":     (1.5,   0.0,  0.0),
        }
    else:
        pose = {"UpperArm_L": (0.0, 18.0, 0.0), "UpperArm_R": (0.0, -18.0, 0.0)}

    base.apply_living_idle(arm_obj, pose, anim_name="Idle_Stand")
    return arm_obj


def export_char(builder_fn, out_dir, fname):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builder_fn(pose_relaxed=True)
    tris = base.count_tris()
    glb = os.path.join(out_dir, f"{fname}.glb")
    blend = os.path.join(out_dir, f"{fname}.blend")
    bpy.ops.export_scene.gltf(
        filepath=glb, export_format="GLB", export_materials="EXPORT",
        export_texcoords=True, export_normals=True, export_skins=True,
        export_animations=True, export_yup=True,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    print(f"Exported {fname}: {tris} tris -> {glb}")


def main():
    # 1. Build & Export both new PSX/3DS NPCs
    export_char(build_nagoya_woman, DIR_WOMAN, "npc_nagoya_woman_psx3ds")
    export_char(build_nagoya_driver, DIR_DRV, "npc_nagoya_driver_psx3ds")

    # 2. Render Studio Turnaround + Portrait Close-up for BOTH new NPCs!
    for label, builder, head_z in [
        ("woman", build_nagoya_woman, 1.38),
        ("driver", build_nagoya_driver, 1.48),
    ]:
        # 4-view full-body turnaround
        bpy.ops.wm.read_factory_settings(use_empty=True)
        base.setup_grounded_studio(res_x=1600, res_y=840, samples=40)
        for idx, (xp, yaw, rel) in enumerate([(-1.35, 0.0, True), (-0.45, -34.0, True), (0.45, 90.0, False), (1.35, 180.0, False)]):
            c = bpy.data.collections.new(f"V{idx}")
            bpy.context.scene.collection.children.link(c)
            a = builder(pose_relaxed=rel, collection=c)
            a.location = (xp, 0.0, 0.0)
            a.rotation_euler = (0.0, 0.0, math.radians(yaw))
        base.add_cam((0.0, -5.6, 0.96), (0.0, 0.0, 0.85), lens=54.0)
        bpy.context.scene.render.filepath = os.path.join(RENDERS, f"render_psx3ds_{label}_turnaround.png")
        bpy.ops.render.render(write_still=True)

        # 3-angle tight face portrait
        bpy.ops.wm.read_factory_settings(use_empty=True)
        base.setup_grounded_studio(res_x=1560, res_y=680, samples=48)
        for idx, (xp, yaw) in enumerate([(-0.46, 0.0), (0.0, -32.0), (0.46, 86.0)]):
            c = bpy.data.collections.new(f"P{idx}")
            bpy.context.scene.collection.children.link(c)
            a = builder(pose_relaxed=True, collection=c)
            a.location = (xp, 0.0, 0.0)
            a.rotation_euler = (0.0, 0.0, math.radians(yaw))
        base.add_cam((0.0, -2.25, head_z + 0.05), (0.0, 0.0, head_z), lens=66.0)
        bpy.context.scene.render.filepath = os.path.join(RENDERS, f"render_psx3ds_{label}_closeup.png")
        bpy.ops.render.render(write_still=True)

    print("BOTH NEW PSX/3DS NPCS BUILT, EXPORTED & QA-RENDERED!")


if __name__ == "__main__":
    main()
