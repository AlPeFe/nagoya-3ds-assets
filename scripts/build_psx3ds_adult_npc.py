"""
Build Semi-Realistic PSX / Dreamcast (Tokyo Bus Guide / Shenmue) x Nintendo 3DS Adult NPC
=========================================================================================
Builds ONE grounded, genuinely human Japanese adult NPC with:
  - Semi-chibi 3DS adult proportions (~4.8 heads tall, 1.68m height)
  - True low-poly sculpted anatomical human head (brow ridge, recessed orbital
    eye sockets, sculpted 3D nose bridge/tip/nostrils, cheekbones, philtrum,
    sculpted upper/lower lips, jaw angle, chin & under-chin plane, 3D ears)
  - Exact pixel-calibrated UV projection onto hand-painted PSX/Dreamcast face map
    (tex_adult_face_512.png) — ZERO Pillow cartoon circles!
  - Sculpted PSX/3DS realistic Japanese short hair using brushed hair-strand texture
  - Continuous, zero-ball-joint human body with front/back planar-projected tailored
    slate-navy blazer, shirt & tie, wool trousers, sculpted 5-finger hands & leather shoes
  - Clean humanoid rig + relaxed contrapposto standing pose + looping Idle_Stand animation

Outputs:
  - assets/npc_nagoya_adult_psx3ds/npc_nagoya_adult_psx3ds.glb
  - assets/npc_nagoya_adult_psx3ds/npc_nagoya_adult_psx3ds.blend
  - renders/render_psx3ds_adult_turnaround.png (4-view Front / 3-4 / Profile / Back)
  - renders/render_psx3ds_adult_closeup.png    (Front + 3/4 + Profile tight face portrait!)
"""

import math
import os
import bmesh
import bpy
from mathutils import Vector, Euler, Matrix

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT_DIR = os.path.join(REPO, "assets", "npc_nagoya_adult_psx3ds")
TEX_DIR = os.path.join(OUT_DIR, "textures")
RENDERS = os.path.join(REPO, "renders")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(RENDERS, exist_ok=True)


def _smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _gauss(x, mu, sigma):
    d = (x - mu) / sigma
    return math.exp(-0.5 * d * d)


def srgb(r, g, b):
    def _c(v):
        x = v / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (_c(r), _c(g), _c(b))


def smooth_shade(obj):
    if obj.type != "MESH" or not obj.data.polygons:
        return
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()


def make_psx_mat(name, image_path=None, color=(0.5, 0.5, 0.5),
                 roughness=0.78, specular=0.18, metallic=0.0):
    """Grounded PSX/Dreamcast/3DS semi-realistic matte game material (no plastic glare!)."""
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    if image_path and os.path.exists(image_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(image_path, check_existing=True)
        img.colorspace_settings.name = "sRGB"
        tex.image = img
        tex.extension = "EXTEND"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_obj(name, bm, mat=None, collection=None, smooth=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if collection:
        collection.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if mat:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    if smooth:
        smooth_shade(obj)
    return obj


def loft_rings(bm, rings, closed_u=True, cap_bottom=False, cap_top=False,
               uv_scale=(1.0, 1.0), uv_offset=(0.0, 0.0)):
    uv_layer = bm.loops.layers.uv.verify()
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    nr, ns = len(bm_rings), len(bm_rings[0])
    se = ns if closed_u else (ns - 1)
    for r in range(nr - 1):
        v0 = r / max(1, nr - 1)
        v1 = (r + 1) / max(1, nr - 1)
        for s in range(se):
            sn = (s + 1) % ns
            u0, u1 = s / float(ns), (s + 1) / float(ns)
            try:
                f = bm.faces.new([bm_rings[r][s], bm_rings[r][sn], bm_rings[r + 1][sn], bm_rings[r + 1][s]])
                f.smooth = True
                for l, uv in zip(f.loops, [
                    (u0 * uv_scale[0] + uv_offset[0], v0 * uv_scale[1] + uv_offset[1]),
                    (u1 * uv_scale[0] + uv_offset[0], v0 * uv_scale[1] + uv_offset[1]),
                    (u1 * uv_scale[0] + uv_offset[0], v1 * uv_scale[1] + uv_offset[1]),
                    (u0 * uv_scale[0] + uv_offset[0], v1 * uv_scale[1] + uv_offset[1]),
                ]):
                    l[uv_layer].uv = uv
            except ValueError:
                pass
    if cap_bottom and closed_u:
        c = sum((v.co for v in bm_rings[0]), Vector()) / float(ns)
        vc = bm.verts.new(c)
        for s in range(ns):
            sn = (s + 1) % ns
            try:
                f = bm.faces.new([vc, bm_rings[0][sn], bm_rings[0][s]])
                f.smooth = True
                for l in f.loops:
                    l[uv_layer].uv = (0.5, 0.05)
            except ValueError:
                pass
    if cap_top and closed_u:
        c = sum((v.co for v in bm_rings[-1]), Vector()) / float(ns)
        vc = bm.verts.new(c)
        for s in range(ns):
            sn = (s + 1) % ns
            try:
                f = bm.faces.new([vc, bm_rings[-1][s], bm_rings[-1][sn]])
                f.smooth = True
                for l in f.loops:
                    l[uv_layer].uv = (0.5, 0.95)
            except ValueError:
                pass
    return bm_rings


def _ellipse_ring(center, rx, ry, n_seg=20, sq=0.0, front_flat=0.0, back_curve=0.0):
    pts = []
    for i in range(n_seg):
        a = (i / float(n_seg)) * 2.0 * math.pi
        sa, ca = math.sin(a), math.cos(a)  # ca=+1 front (-Y)
        if sq > 0.0:
            p = 1.0 - 0.30 * sq
            sx = math.copysign(abs(sa) ** p, sa)
            sy = math.copysign(abs(ca) ** p, ca)
        else:
            sx, sy = sa, ca
        px = sx * rx
        py = -sy * ry
        if ca > 0.0 and front_flat != 0.0:
            py += ry * front_flat * (ca ** 2.0)
        if ca < 0.0 and back_curve != 0.0:
            py += ry * back_curve * ((-ca) ** 2.0)
        pts.append(Vector((center.x + px, center.y + py, center.z)))
    return pts


def ensure_clean_auxiliary_textures():
    """Return paths to pre-generated skin & shoe textures."""
    return (
        os.path.join(TEX_DIR, "tex_adult_skin_256.png"),
        os.path.join(TEX_DIR, "tex_adult_shoe_256.png"),
    )


# ---------------------------------------------------------------------------
# 1. TRUE ANATOMICAL LOW-POLY PSX/3DS HUMAN HEAD (EXACT UV LANDMARK LOCK!)
# ---------------------------------------------------------------------------

def build_anatomical_psx3ds_head(name, center_z, head_rx, head_ry, head_rz,
                                 mat_face, mat_skin, mat_hair, collection=None):
    """
    Build a genuinely human, semi-polygonal PSX/Dreamcast/3DS head mesh calibrated
    to the EXACT pixel landmarks measured on tex_adult_face_512.png:
      - Hairline:    v = 0.88
      - Eyebrows:    v = 0.68, |u-0.5| in [0.06..0.24]
      - Eye pupils:  v = 0.595, u = 0.36 / 0.64
      - Nose bridge: v = 0.60 -> tip v = 0.44 (+2.2cm relief!), nostrils v = 0.415
      - Lips:        upper v = 0.335, parting v = 0.315, lower v = 0.285
      - Chin tip:    v = 0.155
      - Jawline:     |u-0.5| = 0.30 (cheek) -> 0.26 (gonion v=0.32) -> 0.06 (chin v=0.155)
    """
    n_seg = 44
    n_rings = 32
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    rings = []
    ring_uvs = []

    for ri in range(n_rings):
        t = ri / float(n_rings - 1)
        phi = -0.490 * math.pi + t * 0.980 * math.pi
        z_n = math.sin(phi)    # [-1, +1]
        cos_p = math.cos(phi)

        # Balanced real human forehead + midface vertical calibration!
        # z_n = 0.0 (mid-head) -> v_tex = 0.565 (just below eye center 0.595 -> natural handsome forehead!)
        # z_n = -0.94 (chin) -> v_tex = 0.155 (exact painted chin!)
        # z_n = +0.94 (hairline/crown) -> v_tex = 0.945 (exact painted top hairline!)
        v_tex = 0.550 + z_n * 0.420

        pts = []
        uvs = []
        for si in range(n_seg):
            theta = (si / float(n_seg)) * 2.0 * math.pi
            ang = theta if theta <= math.pi else theta - 2.0 * math.pi
            abs_a = abs(ang)
            sin_t = math.sin(ang)
            cos_t = math.cos(ang)  # +1 straight front (-Y), -1 back (+Y)

            # Base human cranial envelope (full temples & forehead, sculpted jawline, anatomical occiput!)
            rx_m = 1.0
            ry_m = 1.0

            # Full natural forehead & upper cranium (never pinched at temples!)
            rx_m *= 1.0 + 0.08 * _gauss(z_n, 0.42, 0.36)
            if cos_t < 0.0:
                bw = (-cos_t) ** 1.25
                ry_m *= 1.0 + 0.14 * bw * _gauss(z_n, 0.24, 0.46)
                if z_n < -0.22:
                    nt = _smoothstep(-0.22, -0.90, z_n)
                    ry_m *= (1.0 - 0.36 * bw * nt)
                    rx_m *= (1.0 - 0.20 * bw * nt)

            # Masculine realistic human jawline & chin silhouette!
            if z_n < 0.05:
                jt = _smoothstep(0.05, -0.95, z_n)
                fw = max(0.0, cos_t)
                sw = abs(sin_t)
                gonion = _gauss(abs_a, 1.08, 0.34) * _gauss(z_n, -0.48, 0.22)
                rx_m *= (1.0 - 0.30 * (jt ** 1.22) * (0.42 + 0.58 * sw))
                rx_m += 0.072 * gonion
                ry_m -= 0.085 * (fw ** 2.2) * _gauss(z_n, -0.04, 0.55)
                if z_n < -0.78:
                    ut = _smoothstep(-0.78, -0.98, z_n)
                    ry_m *= (1.0 - 0.22 * ut * (1.0 - 0.55 * fw))

            if z_n > 0.22 and cos_t > 0.0:
                ry_m -= 0.05 * (cos_t ** 2.0) * _gauss(z_n, 0.48, 0.28)

            x = head_rx * rx_m * cos_p * sin_t
            y = -head_ry * ry_m * cos_p * cos_t
            z = center_z + head_rz * z_n

            # CONTINUOUS seam-free UV mapping (ZERO abrupt if/else jump on jaw/cheeks!)
            # Front hemisphere maps accurately to face; past +/-75 deg wraps smoothly into
            # clean side-cheek skin margin (u=0.14..0.86, v clamped below hairline) so zero seam line!
            xn_clamped = max(-1.0, min(1.0, x / (head_rx * 0.98)))
            u_front = 0.5 + xn_clamped * 0.305
            v_front = max(0.04, min(0.96, 0.550 + ((z - center_z) / head_rz) * 0.420))
            if cos_t >= 0.0:
                u_t, v_t = u_front, v_front
            else:
                # Smoothly blend from side-cheek edge into clean warm lower-side skin (never dark top hair!)
                back_blend = _smoothstep(0.0, -0.45, cos_t)
                u_side = 0.86 if sin_t >= 0 else 0.14
                v_side = min(v_front, 0.45)  # stays cleanly inside warm cheek/neck skin region!
                u_t = u_front * (1.0 - back_blend) + u_side * back_blend
                v_t = v_front * (1.0 - back_blend) + v_side * back_blend

            # --- TRUE ANATOMICAL 3D FACIAL RELIEF SCULPTED AT EXACT TEXTURE LANDMARKS! ---
            if cos_t > 0.15:
                du = abs(u_t - 0.50)

                # 1. Supraorbital Brow Ridge (v = 0.68, du in [0.05..0.24])
                brow_r = 0.052 * _gauss(v_tex, 0.685, 0.036) * _gauss(du, 0.135, 0.095)
                y -= head_ry * brow_r

                # 2. Recessed Orbital Eye Sockets (v = 0.595, du = 0.14) + subtle eyeball/lid mound!
                socket = 0.072 * _gauss(v_tex, 0.595, 0.046) * _gauss(du, 0.140, 0.075)
                eyeball = 0.026 * _gauss(v_tex, 0.595, 0.022) * _gauss(du, 0.140, 0.042)
                y += head_ry * (socket - eyeball)

                # 3. Zygomatic Cheekbones (v = 0.49, du = 0.22) + subtle lower cheek hollow!
                cheek = 0.048 * _gauss(v_tex, 0.495, 0.065) * _gauss(du, 0.215, 0.072)
                hollow = 0.024 * _gauss(v_tex, 0.355, 0.065) * _gauss(du, 0.195, 0.060)
                y -= head_ry * (cheek - hollow)

                # 4. REAL SCULPTED 3D HUMAN NOSE (bridge v=0.60 -> tip v=0.44 -> nostrils v=0.415!)
                if 0.375 < v_tex < 0.635 and du < 0.12:
                    if v_tex >= 0.440:
                        # Bridge sloping cleanly forward from glabella (0.60) to nasal tip (0.44)
                        nt = _smoothstep(0.615, 0.440, v_tex)
                        bw = 0.028 + 0.018 * nt
                        n_proj = 0.175 * (0.20 + 0.80 * (nt ** 1.10))
                        y -= head_ry * n_proj * _gauss(du, 0.0, bw)
                    else:
                        # Crisp under-nose septum stepping cleanly back into philtrum
                        ut = _smoothstep(0.390, 0.440, v_tex)
                        y -= head_ry * 0.175 * ut * _gauss(du, 0.0, 0.042)
                    # Sculpted nostril alae wings at du=0.052, v=0.425!
                    ala = 0.056 * _gauss(du, 0.050, 0.022) * _gauss(v_tex, 0.428, 0.020)
                    y -= head_ry * ala

                # 5. Sculpted Human Muzzle, Upper/Lower Lips & Chin!
                muzzle = 0.042 * _gauss(v_tex, 0.315, 0.068) * _gauss(du, 0.0, 0.115)
                up_lip = 0.036 * _gauss(v_tex, 0.335, 0.016) * _gauss(du, 0.0, 0.068)
                lip_in = -0.022 * _gauss(v_tex, 0.315, 0.009) * _gauss(du, 0.0, 0.082)
                lo_lip = 0.038 * _gauss(v_tex, 0.290, 0.017) * _gauss(du, 0.0, 0.062)
                cleft  = -0.028 * _gauss(v_tex, 0.238, 0.022) * _gauss(du, 0.0, 0.075)
                chin_m = 0.062 * _gauss(v_tex, 0.185, 0.038) * _gauss(du, 0.0, 0.082)
                y -= head_ry * (muzzle + up_lip + lip_in + lo_lip + cleft + chin_m)

                # Slight forward-down chin point at v=0.165
                z -= head_rz * 0.028 * _gauss(v_tex, 0.165, 0.045) * _gauss(du, 0.0, 0.095)

            pts.append(Vector((x, y, z)))
            uvs.append((u_t, v_t))
        rings.append(pts)
        ring_uvs.append(uvs)

    # Build quad faces with exact calibrated vertex UVs!
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    for r in range(n_rings - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            verts = [bm_rings[r][s], bm_rings[r][sn], bm_rings[r + 1][sn], bm_rings[r + 1][s]]
            fuvs = [ring_uvs[r][s], ring_uvs[r][sn], ring_uvs[r + 1][sn], ring_uvs[r + 1][s]]
            try:
                f = bm.faces.new(verts)
                f.smooth = True
                for l, uv in zip(f.loops, fuvs):
                    l[uv_layer].uv = uv
            except ValueError:
                pass

    # Cap bottom & top cleanly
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

    head_obj = create_obj(f"{name}_Head", bm, mat=mat_face, collection=collection)

    # --- Real Sculpted 3D Human Ears (fully visible outside hair arch, aligned brow-to-nose!) ---
    ears = []
    z_brow = center_z + ((0.68 - 0.550) / 0.420) * head_rz
    z_nose = center_z + ((0.415 - 0.550) / 0.420) * head_rz
    ear_z = (z_brow + z_nose) * 0.50
    ear_h = (z_brow - z_nose) * 1.12
    ear_w = head_ry * 0.26
    ear_t = head_rx * 0.14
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
        loft_rings(ebm, er, closed_u=True, cap_bottom=True, cap_top=True)
        ear = create_obj(f"{name}_Ear_{sn}", ebm, mat=mat_skin, collection=collection)
        ear.location = (side * head_rx * 0.94, head_ry * 0.06, ear_z)
        ear.rotation_euler = (math.radians(-5), math.radians(side * 5), math.radians(-side * 16))
        ears.append(ear)

    # --- Sculpted PSX/Dreamcast Realistic Japanese Men's Short Hair (clean ear cutout & natural crown!) ---
    hair_objs = []
    hbm = bmesh.new()
    h_seg, h_rings = 36, 18
    hr = []
    for ri in range(h_rings):
        t = ri / float(h_rings - 1)  # 0=bottom hairline/nape, 1=top crown
        ring = []
        for si in range(h_seg):
            ang = (si / float(h_seg)) * 2.0 * math.pi
            if ang > math.pi:
                ang -= 2.0 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)  # +1 front, -1 back
            fw = max(0.0, ca)
            bw = max(0.0, -ca)
            sw = abs(sa)
            abs_a = abs(ang)

            # Natural Japanese salaryman/commuter short haircut:
            #   - Clean high forehead hairline at front (z_n = +0.76)
            #   - Neat short arch RIGHT above the ear (abs_a ~ 1.48 rad) so ear is exposed
            #   - Full coverage BEHIND the ear (abs_a > 1.75 rad) tapering smoothly to the nape (z_n = -0.68)!
            ear_cutout = _gauss(abs_a, 1.48, 0.18)
            behind_ear = _smoothstep(1.62, 2.05, abs_a)
            z_bot = (
                0.76 * (fw ** 1.35)
                + 0.06 * sw * (1.0 - ear_cutout) * (1.0 - behind_ear)
                + 0.24 * ear_cutout
                - 0.68 * behind_ear
            )
            z_bot = max(-0.74, min(0.80, z_bot))
            zn = z_bot + t * (1.02 - z_bot)
            rh = math.sqrt(max(0.015, 1.0 - min(0.99, (zn * 0.95) ** 2)))

            # Tailored masculine hair silhouette (full natural temples & tapered nape)
            vol_x = 1.07 + 0.045 * _gauss(zn, 0.55, 0.30) - 0.04 * _smoothstep(0.05, -0.55, zn)
            vol_y = 1.08 + 0.10 * (bw ** 1.1) * _gauss(zn, 0.22, 0.48) + 0.07 * (fw ** 1.4) * _gauss(zn, 0.80, 0.22)
            if ri == 0:
                vol_x *= 0.96
                vol_y *= 0.96
            ring.append(Vector((head_rx * vol_x * rh * sa,
                                -head_ry * vol_y * rh * ca + head_ry * 0.03,
                                center_z + head_rz * (1.05 * zn + 0.035))))
        hr.append(ring)
    loft_rings(hbm, hr, closed_u=True, cap_top=True, uv_scale=(2.4, 1.0))
    hair_objs.append(create_obj(f"{name}_HairMain", hbm, mat=mat_hair, collection=collection))

    # Soft realistic short-parted front hair tufts (only framing upper forehead — NEVER blocking brows/eyes!)
    def make_hair_layer(lname, a0, z0, a1, z1, w_b, th_b, lift=0.055, n_pts=6):
        lbm = bmesh.new()
        l_rings = []
        pts = []
        for i in range(n_pts):
            u = i / float(n_pts - 1)
            ang = a0 + (a1 - a0) * (u ** 1.1)
            zn = z0 + (z1 - z0) * u
            re = math.sqrt(max(0.16, 1.0 - min(0.95, (zn * 0.94) ** 2)))
            sc = 1.055 + lift * math.sin(u * math.pi * 0.85) - 0.025 * (u ** 2.2)
            pts.append(Vector((head_rx * re * math.sin(ang) * sc,
                               -head_ry * re * math.cos(ang) * sc + head_ry * 0.02,
                               center_z + head_rz * (zn + 0.025))))
        for i, p in enumerate(pts):
            u = i / float(n_pts - 1)
            tang = (pts[min(n_pts - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
            ref = Vector((p.x, p.y, 0.0))
            ref = ref.normalized() if ref.length > 1e-4 else Vector((0.0, -1.0, 0.0))
            sv = tang.cross(ref).normalized()
            ov = sv.cross(tang).normalized()
            if ov.dot(ref) < 0:
                ov = -ov
            w = w_b * 0.5 * (0.78 + 0.25 * math.sin(u * math.pi * 0.7)) * ((1.0 - u) ** 0.65 + 0.10)
            th = th_b * 0.5 * ((1.0 - u) ** 0.72 + 0.14)
            l_rings.append([
                p - sv * w, p - ov * th * 0.4, p + sv * w,
                p + sv * w * 0.4 + ov * th, p + ov * th * 1.08, p - sv * w * 0.4 + ov * th
            ])
        loft_rings(lbm, l_rings, closed_u=True, cap_bottom=True, cap_top=True, uv_scale=(0.35, 0.80))
        return create_obj(lname, lbm, mat=mat_hair, collection=collection)

    fringe_specs = [
        # Subtle high natural side-swept short hair locks above forehead (clean Shenmue/Tokyo Bus Guide look!)
        ( 0.40, 0.96, -0.25, 0.70, head_rx * 0.36, head_rx * 0.08, 0.06),
        ( 0.34, 0.96,  0.08, 0.72, head_rx * 0.34, head_rx * 0.08, 0.06),
        ( 0.46, 0.94,  0.46, 0.68, head_rx * 0.32, head_rx * 0.08, 0.05),
        (-0.34, 0.92, -0.68, 0.64, head_rx * 0.32, head_rx * 0.08, 0.05),
        # Neat short sideburns right in front of the exposed ears
        ( 1.10, 0.44,  1.12, 0.02, head_rx * 0.16, head_rx * 0.05, 0.02),
        (-1.10, 0.44, -1.12, 0.02, head_rx * 0.16, head_rx * 0.05, 0.02),
    ]
    for idx, fs in enumerate(fringe_specs):
        hair_objs.append(make_hair_layer(f"{name}_HairLayer_{idx:02d}", *fs))

    return {"head": head_obj, "ears": ears, "hair": hair_objs}


# ---------------------------------------------------------------------------
# 2. SEMI-CHIBI 3DS HUMAN BODY WITH PLANAR-PROJECTED SHENMUE/PSX OUTFIT!
# ---------------------------------------------------------------------------

def build_psx3ds_torso_and_neck(name, spec, mat_skin, mat_front, mat_back, collection=None):
    """
    Build a continuous human neck + semi-chibi tailored commuter torso where:
      - Front polygons map cleanly via planar projection onto tex_jacket_front_512.png (u in 0.14..0.86)
      - Back polygons map cleanly via planar projection onto tex_jacket_back_512.png (u in 0.14..0.86)
    ZERO floating boxes, realistic tailored Japanese commuter jacket silhouette!
    """
    h = spec["h"]
    nr = spec["neck_r"]
    z_sh = spec["z_shoulder"]
    z_ch = spec["z_chest"]
    z_wa = spec["z_waist"]
    z_hi = spec["z_hip"]
    z_hem = z_hi - 0.065 * h

    # 1. Human neck seamlessly meeting skull base & shirt collar
    nbm = bmesh.new()
    z_nt = spec["z_head"] - spec["head_rz"] * 0.52
    n_rings = []
    for i in range(8):
        t = i / 7.0
        z = (z_sh - 0.025 * h) + t * (z_nt - (z_sh - 0.025 * h))
        flare = 1.0 + 0.55 * ((1.0 - t) ** 2.4)
        slim = 1.0 - 0.06 * math.sin(t * math.pi)
        n_rings.append(_ellipse_ring(Vector((0.0, 0.008 * h * (1.0 - t), z)),
                                     nr * flare * slim, nr * (1.0 + 0.35 * ((1.0 - t) ** 2.2)) * slim, n_seg=18))
    loft_rings(nbm, n_rings, closed_u=True, cap_bottom=True, cap_top=True)
    neck_obj = create_obj(f"{name}_Neck", nbm, mat=mat_skin, collection=collection)

    # 2. Tailored Commuter Torso with Dual Front/Back Planar UV Materials!
    tbm = bmesh.new()
    uv_l = tbm.loops.layers.uv.verify()
    sh_w = spec["shoulder_w"] * 0.5
    ch_w = spec["chest_w"] * 0.5
    wa_w = spec["waist_w"] * 0.5
    hi_w = spec["hip_w"] * 0.5
    d_ch = spec["chest_d"] * 0.5
    d_wa = spec["waist_d"] * 0.5
    d_hi = spec["hip_d"] * 0.5

    rows = [
        (z_hem + 0.006 * h,    hi_w * 0.90, d_hi * 0.88,  0.002 * h, 0.18),
        (z_hem,                hi_w * 1.12, d_hi * 1.10,  0.002 * h, 0.22),
        (z_hem + 0.045 * h,    hi_w * 1.06, d_hi * 1.05,  0.000,     0.20),
        (z_wa,                 wa_w * 1.02, d_wa * 1.02, -0.002 * h, 0.20),
        ((z_wa + z_ch) * 0.52, (wa_w + ch_w) * 0.51, (d_wa + d_ch) * 0.51, -0.004 * h, 0.22),
        (z_ch,                 ch_w * 1.02, d_ch * 1.02, -0.004 * h, 0.24),
        (z_sh - 0.028 * h,     sh_w * 0.98, d_ch * 0.94,  0.001 * h, 0.28),
        (z_sh - 0.004 * h,     sh_w * 0.88, d_ch * 0.80,  0.005 * h, 0.22),
        (z_sh + 0.018 * h,     nr * 1.48,   nr * 1.36,    0.006 * h, 0.10),
        (z_sh + 0.014 * h,     nr * 1.10,   nr * 1.06,    0.006 * h, 0.04),
    ]
    t_rings = [_ellipse_ring(Vector((0.0, yc, z)), rx, ry, n_seg=28, sq=sq) for (z, rx, ry, yc, sq) in rows]
    loft_rings(tbm, t_rings, closed_u=True, cap_bottom=True, cap_top=False)

    # Assign material slot 0 (front) vs slot 1 (back) + exact planar UVs!
    z_top = z_sh + 0.018 * h
    face_is_back = []
    for f in tbm.faces:
        avg_y = sum(v.co.y for v in f.verts) / len(f.verts)
        is_front = (avg_y <= 0.003 * h)
        face_is_back.append(not is_front)
        for l in f.loops:
            co = l.vert.co
            v_uv = max(0.01, min(0.99, (co.z - z_hem) / max(1e-4, z_top - z_hem)))
            half_w = hi_w * 1.06 * (1.0 - v_uv) + sh_w * 0.96 * v_uv
            xn = max(-1.0, min(1.0, co.x / max(1e-4, half_w)))
            u_uv = (0.5 + xn * 0.36) if is_front else (0.5 - xn * 0.36)
            l[uv_l].uv = (max(0.13, min(0.87, u_uv)), v_uv)

    # Create mesh with BOTH material slots BEFORE assigning polygon material_index so back texture sticks 100%!
    mesh = bpy.data.meshes.new(f"{name}_Torso_Mesh")
    bmesh.ops.recalc_face_normals(tbm, faces=tbm.faces)
    tbm.to_mesh(mesh)
    tbm.free()
    mesh.materials.append(mat_front)
    mesh.materials.append(mat_back)
    for poly, is_b in zip(mesh.polygons, face_is_back):
        poly.material_index = 1 if is_b else 0
        poly.use_smooth = True
    torso_obj = bpy.data.objects.new(f"{name}_Torso", mesh)
    if collection:
        collection.objects.link(torso_obj)
    else:
        bpy.context.scene.collection.objects.link(torso_obj)
    return neck_obj, torso_obj


def build_psx3ds_arm_and_hand(name, side, spec, mat_sleeve, mat_cuff, mat_skin, collection=None):
    """
    Continuous anatomical arm (ZERO shoulder balls, ZERO elbow balls!) with crisp
    shirt cuff peek and sculpted realistic 5-finger human hand!
    """
    sn = "L" if side > 0 else "R"
    h = spec["h"]
    sh_pos = Vector((side * (spec["shoulder_x"] - 0.008 * h), 0.004 * h, spec["z_shoulder"] - 0.036 * h))
    arm_dir = Vector((side * math.cos(math.radians(60)), -0.04, -math.sin(math.radians(60)))).normalized()
    arm_len = spec["arm_len"]
    elbow_pos = sh_pos + arm_dir * (arm_len * 0.48)
    wrist_pos = sh_pos + arm_dir * arm_len

    fwd = Vector((0.0, -1.0, 0.0))
    up_p = arm_dir.cross(fwd).normalized()
    if up_p.z < 0:
        up_p = -up_p
    fwd_p = up_p.cross(arm_dir).normalized()
    if fwd_p.y > 0:
        fwd_p = -fwd_p

    def aring(dist, ru, rf, n_seg=16):
        c = sh_pos + arm_dir * dist
        return [c + up_p * (math.sin(a) * ru) + fwd_p * (math.cos(a) * rf)
                for a in [(s / float(n_seg)) * 2.0 * math.pi for s in range(n_seg)]]

    r_sh = spec["arm_r"] * 0.92
    r_bi = spec["arm_r"] * 0.92
    r_el = spec["arm_r"] * 0.86
    r_fa = spec["arm_r"] * 0.86
    r_wr = spec["arm_r"] * 0.70

    stations = [
        (-0.12, r_sh * 0.58, r_sh * 0.62),
        (-0.03, r_sh * 0.82, r_sh * 0.84),
        ( 0.05, r_sh * 0.94, r_sh * 0.92),
        ( 0.22, r_bi * 0.98, r_bi * 0.94),
        ( 0.38, r_el * 1.00, r_el * 0.96),
        ( 0.45, r_el * 0.98, r_el * 0.95),
        ( 0.48, r_el * 0.96, r_el * 0.95),
        ( 0.51, r_el * 0.98, r_el * 0.95),
        ( 0.64, r_fa * 0.98, r_fa * 0.95),
        ( 0.82, r_wr * 1.12, r_wr * 1.08),
        ( 0.95, r_wr * 1.05, r_wr * 0.98),
        ( 0.98, r_wr * 0.88, r_wr * 0.84),
    ]
    sbm = bmesh.new()
    loft_rings(sbm, [aring(t * arm_len, ru * 1.06, rf * 1.06) for (t, ru, rf) in stations],
               closed_u=True, cap_bottom=True)
    sleeve = create_obj(f"{name}_Sleeve_{sn}", sbm, mat=mat_sleeve, collection=collection)

    # Crisp off-white dress shirt cuff peeking ~1.5cm past jacket sleeve!
    cbm = bmesh.new()
    loft_rings(cbm, [
        aring(0.92 * arm_len, r_wr * 0.96, r_wr * 0.88),
        aring(1.00 * arm_len, r_wr * 0.95, r_wr * 0.87),
        aring(1.03 * arm_len, r_wr * 0.84, r_wr * 0.78),
    ], closed_u=True, cap_top=True)
    cuff = create_obj(f"{name}_ShirtCuff_{sn}", cbm, mat=mat_cuff, collection=collection)

    # Sculpted human hand (trapezoidal palm + thumb + 4 natural slightly relaxed fingers!)
    hlen = spec["hand_len"]
    hw = r_wr * 1.50
    ht = r_wr * 0.68
    palm_in = (-up_p * 0.82 + fwd_p * 0.57).normalized()
    palm_ac = arm_dir.cross(palm_in).normalized()
    if palm_ac.dot(fwd_p) < 0:
        palm_ac = -palm_ac

    hbm = bmesh.new()
    palm_len = hlen * 0.48
    p_rows = [
        (-0.22, 0.74, 0.90,  0.00),
        ( 0.00, 0.78, 0.86,  0.00),
        ( 0.38, 1.00, 0.90, -0.02),
        ( 0.76, 1.06, 0.80,  0.00),
        ( 1.00, 1.00, 0.68,  0.02),
        ( 1.34, 0.90, 0.56,  0.14),
        ( 1.68, 0.76, 0.44,  0.34),
        ( 1.98, 0.52, 0.34,  0.56),
    ]
    p_rings = []
    for (pt, wr, tr, curl) in p_rows:
        c = wrist_pos + arm_dir * (pt * palm_len) + palm_in * (curl * ht * 1.2)
        ring = []
        for s in range(12):
            a = (s / 12.0) * 2.0 * math.pi
            sa, ca = math.sin(a), math.cos(a)
            sx = math.copysign(abs(sa) ** 0.75, sa)
            sy = math.copysign(abs(ca) ** 0.75, ca)
            ring.append(c + palm_ac * (sx * hw * 0.5 * wr) + palm_in * (sy * ht * 0.5 * tr))
        p_rings.append(ring)
    loft_rings(hbm, p_rings, closed_u=True, cap_bottom=True, cap_top=True)

    # Index finger + Thumb
    idx_base = wrist_pos + arm_dir * (palm_len * 0.92) + palm_ac * (hw * 0.35)
    cur_p = idx_base.copy()
    i_rings = []
    for fi in range(5):
        u = fi / 4.0
        ang = math.radians(24.0 * (u ** 1.3))
        du = (arm_dir * math.cos(ang) + palm_in * math.sin(ang)).normalized()
        if fi > 0:
            cur_p = cur_p + du * (hlen * 0.45 / 4.0)
        nu = palm_ac.cross(du).normalized()
        ru = hw * 0.145 * (1.0 - 0.30 * u)
        i_rings.append([cur_p + palm_ac * (math.cos(a) * ru) + nu * (math.sin(a) * ru * 0.88)
                        for a in [(s / 8.0) * 2.0 * math.pi for s in range(8)]])
    loft_rings(hbm, i_rings, closed_u=True, cap_bottom=True, cap_top=True)

    th_base = wrist_pos + arm_dir * (palm_len * 0.34) + palm_ac * (hw * 0.44) + palm_in * (ht * 0.22)
    th_d0 = (arm_dir * 0.62 + palm_ac * 0.66 + palm_in * 0.42).normalized()
    th_d1 = (arm_dir * 0.78 + palm_ac * 0.36 + palm_in * 0.50).normalized()
    p_th = th_base.copy()
    th_rings = []
    for ti in range(5):
        u = ti / 4.0
        dt = th_d0.lerp(th_d1, u).normalized()
        if ti > 0:
            p_th = p_th + dt * (hlen * 0.40 / 4.0)
        b1 = dt.cross(palm_in).normalized()
        if b1.length < 1e-4:
            b1 = palm_ac
        b2 = dt.cross(b1).normalized()
        ru = hw * 0.165 * (1.10 - 0.35 * u)
        th_rings.append([p_th + b1 * (math.cos(a) * ru) + b2 * (math.sin(a) * ru * 0.90)
                         for a in [(s / 8.0) * 2.0 * math.pi for s in range(8)]])
    loft_rings(hbm, th_rings, closed_u=True, cap_bottom=True, cap_top=True)

    hand = create_obj(f"{name}_Hand_{sn}", hbm, mat=mat_skin, collection=collection)
    return {
        "sleeve": sleeve, "cuff": cuff, "hand": hand,
        "joints": {"shoulder": sh_pos, "elbow": elbow_pos, "wrist": wrist_pos, "hand_tip": wrist_pos + arm_dir * hlen}
    }


def build_psx3ds_legs_and_shoes(name, spec, mat_pants, mat_shoe, mat_sole, collection=None):
    """Continuous tailored wool trousers (with realistic woven texture!) + sculpted leather derby shoes."""
    h = spec["h"]
    hx = spec["leg_x"]
    z_hi, z_cr, z_kn, z_an = spec["z_hip"], spec["z_crotch"], spec["z_knee"], spec["z_ankle"]
    objs = []

    # Pelvis tucked cleanly inside blazer skirt
    pbm = bmesh.new()
    hi_w, d_hi = spec["hip_w"] * 0.45, spec["hip_d"] * 0.45
    p_rows = [
        (z_cr - 0.015 * h, hi_w * 0.94, d_hi * 0.90, 0.003 * h),
        (z_hi - 0.015 * h, hi_w * 1.00, d_hi * 0.98, 0.003 * h),
        (z_hi + 0.020 * h, hi_w * 0.98, d_hi * 0.96, 0.001 * h),
    ]
    loft_rings(pbm, [_ellipse_ring(Vector((0, yc, z)), rx, ry, 20, sq=0.16) for (z, rx, ry, yc) in p_rows],
               closed_u=True, cap_bottom=True, cap_top=True)
    objs.append(create_obj(f"{name}_Pelvis", pbm, mat=mat_pants, collection=collection))

    r_th, r_kn, r_ca, r_an = spec["thigh_r"], spec["knee_r"], spec["calf_r"], spec["ankle_r"]
    for side, sn in [(1.0, "L"), (-1.0, "R")]:
        x_top, x_bot = side * hx, side * (hx * 1.04)

        def lx(z):
            return x_top + (x_bot - x_top) * ((z_hi - z) / max(1e-4, z_hi - z_an))

        lbm = bmesh.new()
        rows = [
            (z_hi,                   r_th * 1.12, r_th * 1.10,  0.002 * h),
            (z_cr,                   r_th * 1.10, r_th * 1.08,  0.000),
            ((z_cr + z_kn) * 0.55,   r_th * 1.00, r_th * 1.03, -0.003 * h),
            (z_kn + 0.03 * h,        r_kn * 1.12, r_kn * 1.14, -0.005 * h),
            (z_kn,                   r_kn * 1.08, r_kn * 1.12, -0.004 * h),
            (z_kn - 0.03 * h,        r_kn * 1.10, r_kn * 1.14, -0.001 * h),
            (z_kn - 0.08 * h,        r_ca * 1.14, r_ca * 1.18,  0.005 * h),
            ((z_kn + z_an) * 0.40,   r_ca * 1.04, r_ca * 1.07,  0.003 * h),
            (z_an + 0.045 * h,       r_an * 1.34, r_an * 1.38,  0.000),
            (z_an + 0.012 * h,       r_an * 1.42, r_an * 1.46, -0.002 * h),
            (z_an - 0.005 * h,       r_an * 1.10, r_an * 1.12,  0.000),
        ]
        # Map trousers cleanly to the trouser leg region of tex_pants_512.png (u in [0.05..0.42] or [0.58..0.95])!
        uv_off = (0.56, 0.0) if side > 0 else (0.04, 0.0)
        loft_rings(lbm, [_ellipse_ring(Vector((lx(z), yc, z)), rx, ry, 18) for (z, rx, ry, yc) in rows],
                   closed_u=True, cap_bottom=True, cap_top=True, uv_scale=(0.38, 0.90), uv_offset=uv_off)
        objs.append(create_obj(f"{name}_Trouser_{sn}", lbm, mat=mat_pants, collection=collection))

        # Sculpted leather derby shoes seated dead flat at Z = 0.0!
        sl, sw, sh_h = spec["shoe_len"], spec["shoe_w"], spec["shoe_h"]
        sole_t = sh_h * 0.28
        y_heel, y_toe = sl * 0.30, -sl * 0.70

        def opt(vt):
            y = y_heel + vt * (y_toe - y_heel)
            if vt < 0.25:
                w = 0.74 + 0.12 * math.sin((vt / 0.25) * math.pi * 0.5)
            elif vt < 0.52:
                w = 0.86 - 0.06 * math.sin(((vt - 0.25) / 0.27) * math.pi)
            elif vt < 0.78:
                w = 0.86 + 0.16 * math.sin(((vt - 0.52) / 0.26) * math.pi * 0.65)
            else:
                u = (vt - 0.78) / 0.22
                w = 1.00 * math.sqrt(max(0.05, 1.0 - u * u))
            asym = -side * sw * 0.05 * _smoothstep(0.55, 0.95, vt)
            return x_bot + asym, sw * 0.5 * w, y

        def sring(zv, sc=1.0, zfn=None, yb=0.0, yf=1.0):
            pts = []
            nh = 10
            for i in range(nh * 2):
                u = (i / float(nh)) if i <= nh else ((2 * nh - i) / float(nh))
                sgn = 1.0 if i <= nh else -1.0
                vt = yb + u * (yf - yb)
                xc, hw, y = opt(vt)
                es = math.sin(u * math.pi)
                x = xc if (i == 0 or i == nh) else (xc + sgn * hw * sc * (0.38 + 0.62 * (es ** 0.35)))
                pts.append(Vector((x, y, zv + (zfn(u) if zfn else 0.0))))
            return pts

        sbm = bmesh.new()
        loft_rings(sbm, [
            sring(0.0, 0.98, lambda u: sole_t * 0.14 * _smoothstep(0.76, 1.0, u)),
            sring(sole_t * 0.55, 1.02, lambda u: sole_t * 0.10 * _smoothstep(0.76, 1.0, u)),
            sring(sole_t, 1.00, lambda u: sole_t * 0.08 * _smoothstep(0.76, 1.0, u)),
        ], closed_u=True, cap_bottom=True, cap_top=True)
        objs.append(create_obj(f"{name}_Shoe_{sn}_Sole", sbm, mat=mat_sole, collection=collection))

        ubm = bmesh.new()
        loft_rings(ubm, [
            sring(sole_t * 0.92, 0.97, lambda u: sole_t * 0.08 * _smoothstep(0.76, 1.0, u)),
            sring(sole_t + sh_h * 0.28, 0.95, lambda u: sh_h * (0.14 * (1.0 - u) - 0.04 * _smoothstep(0.72, 1.0, u))),
            sring(sole_t + sh_h * 0.54, 0.86, lambda u: sh_h * (0.24 * (1.0 - u) - 0.18 * _smoothstep(0.55, 1.0, u)), 0.03, 0.94),
            sring(sole_t + sh_h * 0.72, 0.72, lambda u: sh_h * (0.30 * (1.0 - u) - 0.30 * _smoothstep(0.42, 0.94, u)), 0.06, 0.82),
            sring(z_an + 0.005, 0.58, lambda u: -sh_h * 0.16 * u, 0.10, 0.54),
        ], closed_u=True, cap_top=True)
        objs.append(create_obj(f"{name}_Shoe_{sn}_Upper", ubm, mat=mat_shoe, collection=collection))

    return objs


# ---------------------------------------------------------------------------
# 3. CLEAN HUMANOID RIG, ISOLATED WEIGHTS & NATURAL LIVING STAND POSE
# ---------------------------------------------------------------------------

def build_and_bind_rig(name, spec, arm_l, arm_r, skinned_objs, rigid_attachments, collection=None):
    arm_data = bpy.data.armatures.new(f"{name}_ArmatureData")
    arm_obj = bpy.data.objects.new(f"{name}_Armature", arm_data)
    if collection:
        collection.objects.link(arm_obj)
    else:
        bpy.context.scene.collection.objects.link(arm_obj)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_b(bn, hd, tl, par=None, conn=False):
        b = eb.new(bn)
        b.head = Vector(hd)
        b.tail = Vector(tl)
        if par:
            b.parent = par
            b.use_connect = conn
        return b

    h = spec["h"]
    hips = add_b("Hips", (0, 0, spec["z_hip"]), (0, 0, spec["z_waist"]))
    spine = add_b("Spine", (0, 0, spec["z_waist"]), (0, 0, spec["z_chest"]), hips, True)
    chest = add_b("Chest", (0, 0, spec["z_chest"]), (0, 0, spec["z_shoulder"] + 0.012 * h), spine, True)
    neck = add_b("Neck", (0, 0, spec["z_shoulder"] + 0.012 * h), (0, -0.004 * h, spec["z_head"] - spec["head_rz"] * 0.70), chest, True)
    add_b("Head", (0, -0.004 * h, spec["z_head"] - spec["head_rz"] * 0.70), (0, -0.004 * h, spec["z_head"] + spec["head_rz"] * 0.85), neck, True)

    lx = spec["leg_x"]
    for side, sn, aj in [(1.0, "L", arm_l), (-1.0, "R", arm_r)]:
        cl = add_b(f"Shoulder_{sn}", (side * 0.025 * h, 0, spec["z_shoulder"]), aj["shoulder"], chest, False)
        ua = add_b(f"UpperArm_{sn}", aj["shoulder"], aj["elbow"], cl, True)
        fa = add_b(f"Forearm_{sn}", aj["elbow"], aj["wrist"], ua, True)
        add_b(f"Hand_{sn}", aj["wrist"], aj["hand_tip"], fa, True)

        th = add_b(f"Thigh_{sn}", (side * lx, 0, spec["z_hip"]), (side * lx, -0.004 * h, spec["z_knee"]), hips, False)
        sh = add_b(f"Shin_{sn}", (side * lx, -0.004 * h, spec["z_knee"]), (side * lx * 1.04, 0, spec["z_ankle"]), th, True)
        add_b(f"Foot_{sn}", (side * lx * 1.04, 0, spec["z_ankle"]), (side * lx * 1.04, -spec["shoe_len"] * 0.65, 0.015 * h), sh, True)

    bpy.ops.object.mode_set(mode="OBJECT")

    # Rigid head/hair/ear attachments (zero facial distortion!)
    for obj, bn in rigid_attachments:
        if obj is None:
            continue
        vg = obj.vertex_groups.new(name=bn)
        vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        obj.parent = arm_obj
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj

    # Smooth isolated skinning for body
    valid = [o for o in skinned_objs if o is not None and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in valid:
        o.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    arm_bones = {"UpperArm_L", "UpperArm_R", "Forearm_L", "Forearm_R", "Hand_L", "Hand_R"}
    leg_bones = {"Thigh_L", "Thigh_R", "Shin_L", "Shin_R", "Foot_L", "Foot_R"}
    for o in valid:
        is_torso = any(tok in o.name for tok in ("_Torso", "_Pelvis"))
        is_arm = any(tok in o.name for tok in ("_Sleeve_", "_ShirtCuff_", "_Hand_"))
        is_leg = any(tok in o.name for tok in ("_Trouser_", "_Shoe_"))
        if is_torso:
            for bn in list(arm_bones) + (list(leg_bones) if "_Pelvis" not in o.name else []):
                vg = o.vertex_groups.get(bn)
                if vg:
                    o.vertex_groups.remove(vg)
        elif is_arm:
            is_left = o.name.endswith("_L") or "_L_" in o.name
            bad = "_R" if is_left else "_L"
            for vg in list(o.vertex_groups):
                if vg.name.endswith(bad) or vg.name in leg_bones or vg.name == "Hips":
                    o.vertex_groups.remove(vg)
        elif is_leg:
            is_left = o.name.endswith("_L") or "_L_" in o.name
            bad = "_R" if is_left else "_L"
            for vg in list(o.vertex_groups):
                if vg.name.endswith(bad) or vg.name in arm_bones or vg.name in ("Chest", "Neck", "Head"):
                    o.vertex_groups.remove(vg)

        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        try:
            bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
            bpy.ops.object.vertex_group_normalize_all(lock_active=False)
            bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=0.35, repeat=2)
            bpy.ops.object.mode_set(mode="OBJECT")
        except Exception:
            bpy.ops.object.mode_set(mode="OBJECT")

    return arm_obj


def apply_living_idle(arm_obj, base_pose, anim_name="Idle_Stand", frames=120):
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

    all_b = set(base_pose.keys()) | {"Chest", "Hips", "Head", "UpperArm_L", "UpperArm_R"}
    kfs = [
        (0,       0.0,  0.0,  0.0,  0.0,  0.0),
        (30,     -1.2, -5.0,  0.8,  1.2,  0.5),
        (60,      0.8, -8.5, -0.6, -0.6, -0.5),
        (90,     -1.0, -3.0,  0.6,  0.9,  0.4),
        (frames,  0.0,  0.0,  0.0,  0.0,  0.0),
    ]
    for (fr, cdx, hdz, hdx, ad, hdy) in kfs:
        bpy.context.scene.frame_set(fr)
        for bn in all_b:
            rx, ry, rz = base_pose.get(bn, (0.0, 0.0, 0.0))
            if bn == "Chest":
                rx += cdx
            elif bn == "Hips":
                ry += hdy
            elif bn == "Head":
                rx += hdx
                rz += hdz
            elif bn == "UpperArm_L":
                rx += ad
            elif bn == "UpperArm_R":
                rx -= ad * 0.7
            set_w(bn, (rx, ry, rz))
            pb = arm_obj.pose.bones.get(bn)
            if pb:
                pb.keyframe_insert(data_path="rotation_euler", frame=fr)

    bpy.context.scene.frame_set(0)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = frames


# ---------------------------------------------------------------------------
# BUILD THE SINGLE SEMI-CHIBI PSX/3DS ADULT CHARACTER
# ---------------------------------------------------------------------------

def build_nagoya_adult(pose_relaxed=True, collection=None):
    skin_p, shoe_p = ensure_clean_auxiliary_textures()
    h = 1.68
    # Semi-chibi 3DS adult NPC ratio (~4.8 heads tall — readable face, natural human body!)
    spec = {
        "h": h,
        "head_rx": 0.112, "head_ry": 0.128, "head_rz": 0.146,
        "z_head": 1.485,
        "neck_r": 0.047,
        "z_shoulder": 1.295, "z_chest": 1.165, "z_waist": 0.975,
        "z_hip": 0.840, "z_crotch": 0.770, "z_knee": 0.440, "z_ankle": 0.090,
        "shoulder_w": 0.388, "chest_w": 0.330, "waist_w": 0.275, "hip_w": 0.315,
        "chest_d": 0.208, "waist_d": 0.184, "hip_d": 0.208,
        "shoulder_x": 0.168, "arm_len": 0.505, "arm_r": 0.044, "hand_len": 0.150,
        "leg_x": 0.084, "thigh_r": 0.072, "knee_r": 0.055, "calf_r": 0.057, "ankle_r": 0.040,
        "shoe_len": 0.252, "shoe_w": 0.096, "shoe_h": 0.080,
    }

    m_face  = make_psx_mat("PSX3DS_Face", image_path=os.path.join(TEX_DIR, "tex_adult_face_512.png"), roughness=0.68, specular=0.16)
    m_skin  = make_psx_mat("PSX3DS_Skin", image_path=skin_p, roughness=0.70, specular=0.16)
    m_hair  = make_psx_mat("PSX3DS_Hair", image_path=os.path.join(TEX_DIR, "tex_hair_512.png"), roughness=0.56, specular=0.26)
    m_front = make_psx_mat("PSX3DS_JacketFront", image_path=os.path.join(TEX_DIR, "tex_jacket_front_512.png"), roughness=0.84, specular=0.10)
    m_back  = make_psx_mat("PSX3DS_JacketBack", image_path=os.path.join(TEX_DIR, "tex_jacket_back_512.png"), roughness=0.84, specular=0.10)
    m_slv   = make_psx_mat("PSX3DS_Sleeve", image_path=os.path.join(TEX_DIR, "tex_sleeve_256.png"), roughness=0.84, specular=0.10)
    m_cuff  = make_psx_mat("PSX3DS_ShirtCuff", color=srgb(222, 218, 208), roughness=0.82, specular=0.08)
    m_pants = make_psx_mat("PSX3DS_Pants", image_path=os.path.join(TEX_DIR, "tex_pants_512.png"), roughness=0.86, specular=0.08)
    m_shoe  = make_psx_mat("PSX3DS_Shoe", image_path=shoe_p, roughness=0.38, specular=0.35)
    m_sole  = make_psx_mat("PSX3DS_Sole", color=srgb(26, 24, 22), roughness=0.82, specular=0.10)

    name = "NagoyaAdult"
    hd = build_anatomical_psx3ds_head(name, spec["z_head"], spec["head_rx"], spec["head_ry"], spec["head_rz"],
                                      m_face, m_skin, m_hair, collection=collection)
    neck, torso = build_psx3ds_torso_and_neck(name, spec, m_skin, m_front, m_back, collection=collection)
    arm_l = build_psx3ds_arm_and_hand(name, 1.0, spec, m_slv, m_cuff, m_skin, collection=collection)
    arm_r = build_psx3ds_arm_and_hand(name, -1.0, spec, m_slv, m_cuff, m_skin, collection=collection)
    legs = build_psx3ds_legs_and_shoes(name, spec, m_pants, m_shoe, m_sole, collection=collection)

    rigids = [(hd["head"], "Head")] + [(o, "Head") for o in hd["ears"] + hd["hair"]]
    skinned = ([neck, torso]
               + [arm_l["sleeve"], arm_l["cuff"], arm_l["hand"]]
               + [arm_r["sleeve"], arm_r["cuff"], arm_r["hand"]]
               + legs)
    arm_obj = build_and_bind_rig(name, spec, arm_l["joints"], arm_r["joints"], skinned, rigids, collection=collection)

    if pose_relaxed:
        pose = {
            "Hips":       (0.0,  -2.0,  3.0),
            "Spine":      (1.0,   1.5, -1.5),
            "Chest":      (-0.5,  1.0, -2.5),
            "Head":       (1.0,   2.0, -5.0),
            "Shoulder_L": (0.0,  -2.0,  0.0),
            "UpperArm_L": (-4.0, 24.0,  3.0),
            "Forearm_L":  (-22.0, 4.0, -10.0),
            "Hand_L":     (4.0,   0.0,  0.0),
            "Shoulder_R": (0.0,   2.0,  0.0),
            "UpperArm_R": (3.0, -24.0, -3.0),
            "Forearm_R":  (-16.0,-4.0,  8.0),
            "Hand_R":     (-4.0,  0.0,  0.0),
            "Thigh_L":    (-4.0, -2.0,  3.5),
            "Shin_L":     (5.5,   0.0,  0.0),
            "Thigh_R":    (2.0,   1.5, -2.5),
            "Shin_R":     (1.5,   0.0,  0.0),
        }
    else:
        pose = {"UpperArm_L": (0.0, 18.0, 0.0), "UpperArm_R": (0.0, -18.0, 0.0)}

    apply_living_idle(arm_obj, pose, anim_name="Idle_Stand")
    return arm_obj


def setup_grounded_studio(res_x=1600, res_y=840, samples=48):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.05

    w = bpy.data.worlds.new("PSXStudioWorld")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.30, 0.33, 0.38, 1.0)
        bg.inputs[1].default_value = 0.65

    fbm = bmesh.new()
    bmesh.ops.create_grid(fbm, x_segments=2, y_segments=2, size=14.0)
    fmat = make_psx_mat("StudioFloor", color=(0.44, 0.46, 0.50), roughness=0.90, specular=0.08)
    create_obj("Studio_Floor", fbm, mat=fmat)

    def add_area(ln, loc, rot, en, sz, col):
        ld = bpy.data.lights.new(ln, type="AREA")
        ld.energy, ld.size, ld.color = en, sz, col
        lo = bpy.data.objects.new(ln, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot)

    add_area("Key",  (-2.6, -3.5, 3.0), (58, 0, -36), 310.0, 2.2, (1.0, 0.94, 0.87))
    add_area("Fill", ( 3.2, -2.4, 2.0), (70, 0,  48), 110.0, 3.0, (0.76, 0.86, 1.0))
    add_area("Rim",  ( 0.6,  3.2, 2.6), (122, 0, 170), 180.0, 2.0, (0.94, 0.96, 1.0))


def add_cam(loc, target, lens=60.0):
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
    # 1. Build & Export Clean GLB + Editable .blend
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_nagoya_adult(pose_relaxed=True)
    tris = count_tris()
    print(f"PSX/3DS Nagoya Adult NPC total tris: {tris}")
    glb_path = os.path.join(OUT_DIR, "npc_nagoya_adult_psx3ds.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_skins=True,
        export_animations=True,
        export_yup=True,
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "npc_nagoya_adult_psx3ds.blend"))
    print(f"Exported: {glb_path}")

    # 2. Render 4-View Full-Body Turnaround (Front, 3/4, Profile, Back)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_grounded_studio(res_x=1600, res_y=840, samples=44)
    for idx, (xp, yaw, rel) in enumerate([(-1.35, 0.0, True), (-0.45, -34.0, True), (0.45, 90.0, False), (1.35, 180.0, False)]):
        c = bpy.data.collections.new(f"V{idx}")
        bpy.context.scene.collection.children.link(c)
        a = build_nagoya_adult(pose_relaxed=rel, collection=c)
        a.location = (xp, 0.0, 0.0)
        a.rotation_euler = (0.0, 0.0, math.radians(yaw))
    add_cam((0.0, -5.6, 0.98), (0.0, 0.0, 0.86), lens=54.0)
    bpy.context.scene.render.filepath = os.path.join(RENDERS, "render_psx3ds_adult_turnaround.png")
    bpy.ops.render.render(write_still=True)

    # 3. Render Tight 3-Angle Face Portrait Sheet (Front, 3/4, Profile — all 3 cleanly framed!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_grounded_studio(res_x=1560, res_y=680, samples=52)
    for idx, (xp, yaw) in enumerate([(-0.46, 0.0), (0.0, -32.0), (0.46, 86.0)]):
        c = bpy.data.collections.new(f"P{idx}")
        bpy.context.scene.collection.children.link(c)
        a = build_nagoya_adult(pose_relaxed=True, collection=c)
        a.location = (xp, 0.0, 0.0)
        a.rotation_euler = (0.0, 0.0, math.radians(yaw))
    add_cam((0.0, -2.25, 1.48), (0.0, 0.0, 1.44), lens=66.0)
    bpy.context.scene.render.filepath = os.path.join(RENDERS, "render_psx3ds_adult_closeup.png")
    bpy.ops.render.render(write_still=True)

    print("DONE! PSX/3DS Adult NPC built, exported & rendered.")


if __name__ == "__main__":
    main()
