"""
Pokemon Sun & Moon (3DS) Stylized Character Geometry Library for Blender 5.3
============================================================================
Faithfully captures the clean, charismatic 3DS JRPG / Pokemon Sun & Moon look:
  - 4.5-5.3 head proportions (generous expressive anime head, sleek limbs)
  - Heart-shaped sculpted anime head with clean jawline, delicate chin,
    minimal crisp 3D anime nose wedge, and smooth sculpted ears
  - Bold, chunky, graphic sweeping 3D anime hair clumps (zero spaghetti noodles!)
  - Unified continuous anime body silhouette (ZERO ball joints, ZERO bloated shells!)
  - Clean stylized anime hands (palm + crisp thumb + readable anime fingers)
  - Chunky stylized 3DS sneakers / dress shoes with flat grounded soles
  - Inverted-hull dark ink outline mesh (works natively in BOTH Blender & Godot 4!)
  - Clean glTF-safe Principled matte materials + Cycles Toon Cel preview helper

Coordinate convention (Blender):
  +X = character's LEFT
  -Y = character's FRONT (exports to +Z in Godot)
  +Z = UP (ground at Z = 0.0)
"""

import math
import bmesh
import bpy
from mathutils import Vector, Euler, Matrix


def _smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _gauss(x, mu, sigma):
    d = (x - mu) / sigma
    return math.exp(-0.5 * d * d)


def srgb(r, g, b):
    """Convert 0-255 sRGB color to Blender linear RGB so flat materials match PNG textures 100%."""
    def _c(v):
        x = v / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (_c(r), _c(g), _c(b))


def smooth_shade(obj):
    if obj.type != "MESH" or not obj.data.polygons:
        return
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()


def make_anime_mat(name, color=(0.5, 0.5, 0.5, 1.0), image_path=None,
                   roughness=0.92, metallic=0.0, backface_cull=False, unlit=False):
    """
    Create a clean matte glTF-compatible anime material (zero plastic shine!).
    In Godot 4, main_street_controller switches non-outline character materials
    to DIFFUSE_TOON + SPECULAR_DISABLED for crisp 3DS cel shading.
    """
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = backface_cull
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if unlit:
        # Used for inverted-hull dark ink outlines (exports as KHR_materials_unlit!)
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return mat

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    if image_path:
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(image_path, check_existing=True)
        img.colorspace_settings.name = "sRGB"
        tex.image = img
        tex.extension = "EXTEND"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (
            color[0], color[1], color[2], color[3] if len(color) > 3 else 1.0
        )

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_ink_outline_mat(name="SM3DS_InkOutline", color=(0.045, 0.038, 0.055)):
    """Dark warm-charcoal ink outline material with Backface Culling ON."""
    return make_anime_mat(name, color=color, backface_cull=True, unlit=True)


def convert_materials_to_cycles_cel():
    """
    Convert all anime materials in the current Blender scene to crisp 2-step
    Pokemon Sun & Moon Toon Cel Shading AND make the InkOutline material
    backface-culled in Cycles via Geometry->Backfacing + Transparent BSDF!
    (Call AFTER exporting .glb so glTF export keeps standard Principled/Unlit.)
    """
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        if "Studio" in mat.name:
            continue
        nt = mat.node_tree

        # 1. Make InkOutline backface-culled & shadow-free in Cycles!
        #    Draw dark ink ONLY for camera rays hitting the inside (Backfacing=0, IsCameraRay=1);
        #    all front-side rays & shadow/bounce rays pass through Transparent BSDF cleanly!
        if "InkOutline" in mat.name:
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            geom = nt.nodes.new("ShaderNodeNewGeometry")
            lp = nt.nodes.new("ShaderNodeLightPath")
            sub = nt.nodes.new("ShaderNodeMath")
            sub.operation = "SUBTRACT"
            sub.inputs[0].default_value = 1.0
            nt.links.new(geom.outputs["Backfacing"], sub.inputs[1])  # 1 when silhouette rim, 0 when front
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            nt.links.new(sub.outputs["Value"], mul.inputs[0])
            nt.links.new(lp.outputs["Is Camera Ray"], mul.inputs[1])  # 1 ONLY when camera sees silhouette rim!

            trans = nt.nodes.new("ShaderNodeBsdfTransparent")
            ink = nt.nodes.new("ShaderNodeEmission")
            ink.inputs["Color"].default_value = (0.04, 0.032, 0.052, 1.0)
            ink.inputs["Strength"].default_value = 1.0
            mix = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
            nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
            nt.links.new(ink.outputs["Emission"], mix.inputs[2])
            nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
            continue

        bsdf = None
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                bsdf = n
                break
        if bsdf is None:
            continue

        base_in = bsdf.inputs["Base Color"]
        src_socket = base_in.links[0].from_socket if base_in.is_linked else None
        base_val = tuple(base_in.default_value)

        out = None
        for n in nt.nodes:
            if n.type == "OUTPUT_MATERIAL":
                out = n
                break
        if out is None:
            continue

        toon = nt.nodes.new("ShaderNodeBsdfToon")
        toon.component = "DIFFUSE"
        toon.inputs["Size"].default_value = 0.72
        toon.inputs["Smooth"].default_value = 0.035

        mix_sh = nt.nodes.new("ShaderNodeMix")
        mix_sh.data_type = "RGBA"
        mix_sh.blend_type = "MULTIPLY"
        mix_sh.inputs["Factor"].default_value = 1.0
        mix_sh.inputs[7].default_value = (0.44, 0.42, 0.48, 1.0)

        em_fill = nt.nodes.new("ShaderNodeEmission")
        em_fill.inputs["Strength"].default_value = 0.58

        mix_lit = nt.nodes.new("ShaderNodeMix")
        mix_lit.data_type = "RGBA"
        mix_lit.blend_type = "MULTIPLY"
        mix_lit.inputs["Factor"].default_value = 1.0
        mix_lit.inputs[7].default_value = (0.72, 0.72, 0.72, 1.0)

        if src_socket is not None:
            nt.links.new(src_socket, mix_sh.inputs[6])
            nt.links.new(src_socket, mix_lit.inputs[6])
        else:
            mix_sh.inputs[6].default_value = base_val
            mix_lit.inputs[6].default_value = base_val

        nt.links.new(mix_lit.outputs[2], toon.inputs["Color"])
        nt.links.new(mix_sh.outputs[2], em_fill.inputs["Color"])

        add_sh = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(toon.outputs["BSDF"], add_sh.inputs[0])
        nt.links.new(em_fill.outputs["Emission"], add_sh.inputs[1])
        nt.links.new(add_sh.outputs["Shader"], out.inputs["Surface"])


def add_ink_outline(obj, outline_mat, thickness=0.0024):
    """
    Mark obj for deferred inverted-hull ink outline (applied AFTER rigging so every
    outline vertex inherits 100% identical bone weights — zero detached outlines!).
    """
    if obj is None or obj.type != "MESH" or thickness <= 0.0:
        return
    obj["_ink_mat"] = outline_mat.name
    obj["_ink_thick"] = float(thickness)


def apply_deferred_ink_outlines(objs):
    """Apply inverted-hull Solidify outlines AFTER skinning so weights match 100%."""
    for obj in objs:
        if obj is None or obj.type != "MESH":
            continue
        mname = obj.get("_ink_mat")
        thick = obj.get("_ink_thick", 0.0)
        if not mname or thick <= 0.0:
            continue
        outline_mat = bpy.data.materials.get(mname)
        if outline_mat is None:
            continue
        if outline_mat.name not in [m.name for m in obj.data.materials]:
            obj.data.materials.append(outline_mat)
        mat_idx = [m.name for m in obj.data.materials].index(outline_mat.name)

        # Temporarily move Solidify ABOVE Armature so it applies to rest mesh with exact weights!
        mod = obj.modifiers.new("InkOutline", "SOLIDIFY")
        mod.thickness = thick
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.use_rim = False
        mod.material_offset = mat_idx
        bpy.context.view_layer.objects.active = obj
        # Move modifier to index 0 (before Armature) before applying
        while obj.modifiers[0].name != mod.name:
            bpy.ops.object.modifier_move_up(modifier=mod.name)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        del obj["_ink_mat"]
        del obj["_ink_thick"]


def create_mesh_obj(name, bm, mat=None, collection=None, smooth=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if collection is not None:
        collection.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    if smooth:
        smooth_shade(obj)
    return obj


def loft_rings(bm, rings, closed_u=True, cap_bottom=False, cap_top=False,
               uv_scale=(1.0, 1.0), uv_offset=(0.0, 0.0)):
    uv_layer = bm.loops.layers.uv.verify()
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    n_rings = len(bm_rings)
    n_seg = len(bm_rings[0])
    seg_end = n_seg if closed_u else (n_seg - 1)

    for r in range(n_rings - 1):
        v0 = r / max(1, n_rings - 1)
        v1 = (r + 1) / max(1, n_rings - 1)
        for s in range(seg_end):
            sn = (s + 1) % n_seg
            u0 = s / float(n_seg)
            u1 = (s + 1) / float(n_seg)
            verts = [bm_rings[r][s], bm_rings[r][sn], bm_rings[r + 1][sn], bm_rings[r + 1][s]]
            try:
                f = bm.faces.new(verts)
                f.smooth = True
                for loop, uv in zip(f.loops, [
                    (u0 * uv_scale[0] + uv_offset[0], v0 * uv_scale[1] + uv_offset[1]),
                    (u1 * uv_scale[0] + uv_offset[0], v0 * uv_scale[1] + uv_offset[1]),
                    (u1 * uv_scale[0] + uv_offset[0], v1 * uv_scale[1] + uv_offset[1]),
                    (u0 * uv_scale[0] + uv_offset[0], v1 * uv_scale[1] + uv_offset[1]),
                ]):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass

    if cap_bottom and closed_u:
        center = sum((v.co for v in bm_rings[0]), Vector()) / float(n_seg)
        vc = bm.verts.new(center)
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            try:
                f = bm.faces.new([vc, bm_rings[0][sn], bm_rings[0][s]])
                f.smooth = True
                for l in f.loops:
                    l[uv_layer].uv = (0.5 * uv_scale[0] + uv_offset[0], uv_offset[1])
            except ValueError:
                pass

    if cap_top and closed_u:
        center = sum((v.co for v in bm_rings[-1]), Vector()) / float(n_seg)
        vc = bm.verts.new(center)
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            try:
                f = bm.faces.new([vc, bm_rings[-1][s], bm_rings[-1][sn]])
                f.smooth = True
                for l in f.loops:
                    l[uv_layer].uv = (0.5 * uv_scale[0] + uv_offset[0], uv_scale[1] + uv_offset[1])
            except ValueError:
                pass
    return bm_rings


def _ring(center, rx, ry, n_seg=20, sq=0.0, front_flat=0.0, back_curve=0.0):
    pts = []
    for i in range(n_seg):
        a = (i / float(n_seg)) * 2.0 * math.pi
        sa = math.sin(a)
        ca = math.cos(a)  # +1 front (-Y)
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


# ---------------------------------------------------------------------------
# 1. POKEMON SUN & MOON 3DS ANIME HEAD (Heart-Shaped Jaw, Minimal Anime Nose!)
# ---------------------------------------------------------------------------

def build_sm3ds_head(name, center_z, head_rx, head_ry, head_rz,
                     style="teen", mat_face=None, outline_mat=None,
                     collection=None):
    """
    Build a crisp Pokemon Sun & Moon 3DS style anime head:
      - Clean heart/oval silhouette: full cranium tapering cleanly to a soft pointed anime chin!
      - Flattened frontal face plane so large vertical anime eyes read clearly from front & 3/4!
      - Minimal crisp 3D anime nose wedge (clean delicate tip, zero bulky nostrils!)
      - Clean sculpted 3D anime ears
      - Exact frontal orthographic UVs calibrated for 1024px anime eyes, brows & ink smile!
    """
    is_adult = (style == "adult")
    n_seg = 40
    n_rings = 28

    z_eye_n = -0.06 if is_adult else -0.10

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    rings = []

    for ri in range(n_rings):
        t = ri / float(n_rings - 1)
        phi = -0.492 * math.pi + t * 0.984 * math.pi
        z_n = math.sin(phi)
        cos_p = math.cos(phi)

        ring_pts = []
        for si in range(n_seg):
            theta = (si / float(n_seg)) * 2.0 * math.pi
            ang = theta if theta <= math.pi else theta - 2.0 * math.pi
            abs_a = abs(ang)
            sin_t = math.sin(ang)
            cos_t = math.cos(ang)  # +1 front (-Y)

            rx_mod = 1.0
            ry_mod = 1.0

            # Full rounded anime cranium at top
            rx_mod *= 1.0 + 0.04 * _gauss(z_n, 0.35, 0.38)
            if cos_t < 0.0:
                back_w = (-cos_t) ** 1.2
                ry_mod *= 1.0 + 0.10 * back_w * _gauss(z_n, 0.20, 0.50)
                if z_n < -0.30:
                    nape_t = _smoothstep(-0.30, -0.90, z_n)
                    ry_mod *= (1.0 - 0.38 * back_w * nape_t)
                    rx_mod *= (1.0 - 0.22 * back_w * nape_t)

            # Classic anime heart-shaped jawline tapering cleanly to a soft pointed chin!
            if z_n < 0.02:
                jaw_t = _smoothstep(0.02, -0.96, z_n)
                front_w = max(0.0, cos_t)
                side_w = abs(sin_t)
                # Clean taper to soft anime V-chin (natural, warm, never overly sharp!)
                taper = 0.34 if is_adult else 0.32
                rx_mod *= (1.0 - taper * (jaw_t ** 1.15) * (0.45 + 0.55 * side_w))
                # Soft rounded cheek fullness just below outer eyes (Sun & Moon hallmark!)
                cheek_curve = 0.045 * _gauss(abs_a, 0.78, 0.35) * _gauss(z_n, -0.38, 0.24)
                rx_mod += cheek_curve
                # Front face gently flattened (classic anime face plane so eyes don't distort!)
                ry_mod -= 0.11 * (front_w ** 2.2) * _gauss(z_n, -0.10, 0.52)
                # Delicate pointed chin forward
                ry_mod += (0.07 if is_adult else 0.05) * _gauss(abs_a, 0.0, 0.28) * _gauss(z_n, -0.84, 0.18)

            x = head_rx * rx_mod * cos_p * sin_t
            y = -head_ry * ry_mod * cos_p * cos_t
            z = center_z + head_rz * z_n

            # Delicate anime chin point drop (subtle & natural)
            if z_n < -0.58 and cos_t > 0.25:
                z -= (0.042 if is_adult else 0.032) * head_rz * _gauss(abs_a, 0.0, 0.38) * _smoothstep(-0.58, -0.95, z_n)

            # Minimal, crisp 3D anime nose wedge (catches cel shadow cleanly without realistic bulk!)
            if cos_t > 0.35:
                xn = x / head_rx
                zn = (z - center_z) / head_rz
                nose_tip = z_eye_n - (0.25 if is_adult else 0.23)
                nose_top = z_eye_n + 0.02
                if nose_tip - 0.08 < zn < nose_top + 0.08:
                    if zn >= nose_tip:
                        np_t = _smoothstep(nose_top + 0.05, nose_tip, zn)
                        proj = (0.095 if is_adult else 0.075) * (0.15 + 0.85 * (np_t ** 1.3))
                        y -= head_ry * proj * _gauss(xn, 0.0, 0.055)
                    else:
                        u_t = _smoothstep(nose_tip - 0.06, nose_tip, zn)
                        y -= head_ry * (0.095 if is_adult else 0.075) * u_t * _gauss(xn, 0.0, 0.060)

            ring_pts.append(Vector((x, y, z)))
        rings.append(ring_pts)

    loft_rings(bm, rings, closed_u=True, cap_bottom=True, cap_top=True)

    # Distortion-free frontal orthographic UV for front hemisphere!
    for f in bm.faces:
        avg_y = sum(v.co.y for v in f.verts) / len(f.verts)
        for loop in f.loops:
            co = loop.vert.co
            if avg_y < 0.06 * head_ry:
                u = 0.5 + (co.x / (2.28 * head_rx))
                v = 0.52 + ((co.z - center_z) / (2.28 * head_rz))
                u = max(0.02, min(0.98, u))
                v = max(0.02, min(0.98, v))
            else:
                u, v = 0.06, 0.94
            loop[uv_layer].uv = (u, v)

    head_obj = create_mesh_obj(f"{name}_Head", bm, mat=mat_face, collection=collection)
    if outline_mat is not None:
        add_ink_outline(head_obj, outline_mat, thickness=0.0022)

    # Clean sculpted 3D anime ears
    ears = []
    ear_z = center_z + (z_eye_n - 0.09) * head_rz
    ear_h = head_rz * 0.34
    ear_w = head_ry * 0.22
    ear_t = head_rx * 0.11
    for side, sname in [(1.0, "L"), (-1.0, "R")]:
        ebm = bmesh.new()
        e_rings = []
        for ri in range(8):
            et = ri / 7.0
            rs = math.sin(et * 0.85 * math.pi)
            ring = []
            for si in range(10):
                a = (si / 10.0) * 2.0 * math.pi
                ez = math.sin(a) * ear_h * 0.5 * (0.38 + 0.62 * rs)
                ey = math.cos(a) * ear_w * (0.55 + 0.15 * math.sin(a)) * (0.38 + 0.62 * rs) + ear_w * 0.22 * et
                ex = side * (ear_t * (et ** 0.72))
                ring.append(Vector((ex, ey, ez)))
            e_rings.append(ring)
        loft_rings(ebm, e_rings, closed_u=True, cap_top=True, cap_bottom=True)
        euv = ebm.loops.layers.uv.verify()
        for f in ebm.faces:
            for l in f.loops:
                l[euv].uv = (0.06, 0.90)
        ear_obj = create_mesh_obj(f"{name}_Ear_{sname}", ebm, mat=mat_face, collection=collection)
        ear_obj.location = (side * head_rx * 0.89, head_ry * 0.04, ear_z)
        ear_obj.rotation_euler = (math.radians(-4), math.radians(side * 6), math.radians(-side * 16))
        if outline_mat is not None:
            add_ink_outline(ear_obj, outline_mat, thickness=0.0020)
        ears.append(ear_obj)

    return {
        "head": head_obj,
        "ears": ears,
        "landmarks": {
            "center_z": center_z,
            "head_rx": head_rx,
            "head_ry": head_ry,
            "head_rz": head_rz,
            "z_eye": center_z + z_eye_n * head_rz,
        },
    }


# ---------------------------------------------------------------------------
# 2. BOLD CHUNKY GRAPHIC ANIME HAIR (Elio / Hau / Gladion Silhouette!)
# ---------------------------------------------------------------------------

def build_chunky_hair_clump(name, pts, widths, thicknesses, mat, outline_mat=None, collection=None):
    """Build a bold, graphic, crisp-ridged Pokemon 3DS anime hair lock."""
    bm = bmesh.new()
    rings = []
    n = len(pts)
    for i in range(n):
        p = pts[i]
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()

        ref = Vector((p.x, p.y, 0.0))
        ref = ref.normalized() if ref.length > 1e-4 else Vector((0.0, -1.0, 0.0))
        side = tang.cross(ref)
        side = side.normalized() if side.length > 1e-4 else Vector((1.0, 0.0, 0.0))
        out = side.cross(tang).normalized()
        if out.dot(ref) < 0:
            out = -out

        w = widths[i] * 0.5
        t = thicknesses[i] * 0.5
        # Crisp 5-point anime hair wedge (flat inner side, proud sculpted outer crest!)
        rings.append([
            p - side * w,
            p - out * (t * 0.35),
            p + side * w,
            p + side * (w * 0.38) + out * (t * 0.92),
            p + out * (t * 1.15),
            p - side * (w * 0.38) + out * (t * 0.92),
        ])

    loft_rings(bm, rings, closed_u=True, cap_bottom=True, cap_top=True)
    obj = create_mesh_obj(name, bm, mat=mat, collection=collection)
    if outline_mat is not None:
        add_ink_outline(obj, outline_mat, thickness=0.0026)
    return obj


def build_sm3ds_hair(name, lm, mat, outline_mat=None, style="kid_cap", collection=None):
    """
    Build bold chunky graphic Pokemon Sun & Moon 3DS hair!
    styles:
      - 'kid_cap'    : Elio-style bold sweeping dark bangs + cheek spikes + nape spikes under cap!
      - 'driver_cap' : Clean Bus Guide chunky bangs & neat sideburns + tapered back under transit cap!
      - 'adult_swept': Stylish swept charcoal-navy anime clumps (Gladion/adult JRPG silhouette!)
    """
    cz, rx, ry, rz = lm["center_z"], lm["head_rx"], lm["head_ry"], lm["head_rz"]
    objs = []
    capped = (style in ("kid_cap", "driver_cap"))

    # 1. Sculpted volumetric base hair dome hugging back & sides of cranium
    bm = bmesh.new()
    n_seg, n_rings = 32, 16
    rings = []
    sc_xy = 1.05 if capped else 1.10
    sc_z = 1.03 if capped else 1.08
    for ri in range(n_rings):
        t = ri / float(n_rings - 1)
        ring = []
        for si in range(n_seg):
            ang = (si / float(n_seg)) * 2.0 * math.pi
            if ang > math.pi:
                ang -= 2.0 * math.pi
            cos_t = math.cos(ang)
            sin_t = math.sin(ang)
            fw = max(0.0, cos_t)
            bw = max(0.0, -cos_t)
            sw = abs(sin_t)

            z_bot = 0.28 * (fw ** 1.3) - 0.38 * sw - 0.84 * (bw ** 1.05)
            z_bot = max(-0.98, min(0.45, z_bot))
            zn = z_bot + t * (0.98 - z_bot)
            rh = math.sqrt(max(0.02, 1.0 - min(0.99, zn * zn)))
            vol = 1.0 + (0.16 if not capped else 0.10) * (bw ** 1.2) * (1.0 - t * 0.45)
            if ri == 0:
                vol *= 0.94
            ring.append(Vector((rx * sc_xy * rh * sin_t * vol,
                                -ry * sc_xy * rh * cos_t * vol + ry * 0.04,
                                cz + rz * sc_z * zn)))
        rings.append(ring)
    loft_rings(bm, rings, closed_u=True, cap_top=True)
    vol_obj = create_mesh_obj(f"{name}_HairBase", bm, mat=mat, collection=collection)
    if outline_mat is not None:
        add_ink_outline(vol_obj, outline_mat, thickness=0.0028)
    objs.append(vol_obj)

    # 2. Bold graphic sweeping hair spikes/clumps!
    def make_clump(cname, ang0, z0, ang1, z1, w_base, th_base, lift=0.10, flare_tip=0.0, n_pts=7):
        pts, ws, ts = [], [], []
        for i in range(n_pts):
            u = i / float(n_pts - 1)
            ang = ang0 + (ang1 - ang0) * (u ** 1.1)
            zn = z0 + (z1 - z0) * (u ** 1.05)
            r_env = math.sqrt(max(0.16, 1.0 - min(0.95, zn * zn * 0.85)))
            if capped:
                # Root strictly tucked INSIDE cap rim, sweeps boldly out below brim!
                r_sc = 0.94 + 0.16 * _smoothstep(0.0, 0.55, u) + lift * math.sin(u * math.pi) + flare_tip * (u ** 2.2)
            else:
                r_sc = 1.06 + lift * math.sin(u * math.pi * 0.85) + flare_tip * (u ** 2.0)
            pts.append(Vector((rx * r_env * math.sin(ang) * r_sc,
                               -ry * r_env * math.cos(ang) * r_sc,
                               cz + rz * zn)))
            # Broad anime ribbon tapering cleanly to a crisp sharp point!
            wu = w_base * (0.82 + 0.28 * math.sin(u * math.pi * 0.65)) * ((1.0 - u) ** 0.78 + 0.04)
            tu = th_base * (0.80 + 0.25 * math.sin(u * math.pi * 0.65)) * ((1.0 - u) ** 0.82 + 0.06)
            ws.append(wu)
            ts.append(tu)
        return build_chunky_hair_clump(cname, pts, ws, ts, mat, outline_mat=outline_mat, collection=collection)

    if style == "kid_cap":
        # Elio-style iconic bold swept front clumps peeking clearly below brim + cheek/nape spikes!
        specs = [
            # Big sweeping left-to-right brow fringe peeking boldly below cap brim!
            ( 0.26, 0.24, -0.56, -0.04, rx * 0.64, rx * 0.19, 0.06, 0.12),
            ( 0.16, 0.24, -0.10,  0.00, rx * 0.54, rx * 0.17, 0.05, 0.07),
            ( 0.32, 0.24,  0.50, -0.02, rx * 0.56, rx * 0.18, 0.06, 0.10),
            # Bold pointed cheek locks framing the jawline (in front of ears!)
            ( 0.86, 0.20,  0.92, -0.56, rx * 0.46, rx * 0.15, 0.04, 0.05),
            (-0.86, 0.20, -0.92, -0.56, rx * 0.46, rx * 0.15, 0.04, 0.05),
            # Crisp pointed back-side spikes peeking behind neck (just like Elio!)
            ( 1.38, 0.18,  1.48, -0.84, rx * 0.58, rx * 0.18, 0.05, 0.12),
            (-1.38, 0.18, -1.48, -0.84, rx * 0.58, rx * 0.18, 0.05, 0.12),
            ( 2.15, 0.18,  2.22, -0.92, rx * 0.64, rx * 0.20, 0.05, 0.08),
            (-2.15, 0.18, -2.22, -0.92, rx * 0.64, rx * 0.20, 0.05, 0.08),
            ( 3.14, 0.18,  3.14, -0.96, rx * 0.70, rx * 0.20, 0.05, 0.06),
        ]
    elif style == "driver_cap":
        # Exact match to user's Bus Annai reference sheet: crisp neat bangs + pointed cheek tufts!
        specs = [
            ( 0.15, 0.28, -0.44,  0.10, rx * 0.46, rx * 0.14, 0.02, 0.04),
            ( 0.08, 0.28, -0.06,  0.12, rx * 0.42, rx * 0.14, 0.02, 0.03),
            ( 0.22, 0.28,  0.40,  0.10, rx * 0.44, rx * 0.14, 0.02, 0.04),
            # Crisp sideburns framing ears
            ( 0.88, 0.22,  0.94, -0.44, rx * 0.36, rx * 0.12, 0.03, 0.02),
            (-0.88, 0.22, -0.94, -0.44, rx * 0.36, rx * 0.12, 0.03, 0.02),
            # Clean tapered back hair below cap band
            ( 1.42, 0.20,  1.48, -0.74, rx * 0.54, rx * 0.16, 0.04, 0.04),
            (-1.42, 0.20, -1.48, -0.74, rx * 0.54, rx * 0.16, 0.04, 0.04),
            ( 2.20, 0.20,  2.24, -0.84, rx * 0.62, rx * 0.18, 0.04, 0.02),
            (-2.20, 0.20, -2.24, -0.84, rx * 0.62, rx * 0.18, 0.04, 0.02),
            ( 3.14, 0.20,  3.14, -0.86, rx * 0.68, rx * 0.18, 0.04, 0.02),
        ]
    else:  # adult_swept (stylish cool JRPG commuter bangs & silhouette!)
        specs = [
            # Dramatic yet grounded 70/30 swept bangs!
            ( 0.38, 0.82, -0.52,  0.02, rx * 0.56, rx * 0.18, 0.14, 0.06),
            ( 0.32, 0.80, -0.14,  0.06, rx * 0.48, rx * 0.16, 0.13, 0.04),
            ( 0.38, 0.78,  0.22,  0.10, rx * 0.44, rx * 0.15, 0.12, 0.03),
            ( 0.48, 0.72,  0.64, -0.08, rx * 0.48, rx * 0.16, 0.11, 0.06),
            (-0.30, 0.72, -0.74, -0.14, rx * 0.48, rx * 0.16, 0.11, 0.06),
            # Sleek cheek-framing side locks
            ( 0.88, 0.48,  0.96, -0.58, rx * 0.40, rx * 0.14, 0.07, 0.04),
            (-0.88, 0.48, -0.96, -0.58, rx * 0.40, rx * 0.14, 0.07, 0.04),
            # Layered dynamic back tufts
            ( 1.38, 0.60,  1.48, -0.82, rx * 0.58, rx * 0.18, 0.11, 0.10),
            (-1.38, 0.60, -1.48, -0.82, rx * 0.58, rx * 0.18, 0.11, 0.10),
            ( 2.15, 0.66,  2.22, -0.92, rx * 0.64, rx * 0.19, 0.12, 0.08),
            (-2.15, 0.66, -2.22, -0.92, rx * 0.64, rx * 0.19, 0.12, 0.08),
            ( 3.14, 0.68,  3.14, -0.94, rx * 0.70, rx * 0.20, 0.12, 0.06),
        ]

    for idx, sp in enumerate(specs):
        objs.append(make_clump(f"{name}_HairClump_{idx:02d}", *sp))

    return objs


# ---------------------------------------------------------------------------
# 3. UNIFIED POKEMON SUN & MOON 3DS BODY (ZERO BALL JOINTS, SLEEK ANIME PROPORTIONS!)
# ---------------------------------------------------------------------------

def build_sm3ds_neck_and_torso(name, spec, mat_skin, mat_torso, outline_mat=None,
                               blazer_hem_z=None, collection=None):
    """
    Build a sleek, unified Pokemon Sun & Moon 3DS torso + neck (NO bloated separate jacket box!):
    Clothing details (collar, lapels, stripes, zipper, pockets, ink seams) are painted cleanly
    onto the unified torso texture UV, with a crisp hem flare at the shirt/blazer bottom!
    """
    h = spec["h"]
    nr = spec["neck_r"]
    z_sh = spec["z_shoulder"]
    z_ch = spec["z_chest"]
    z_wa = spec["z_waist"]
    z_hi = spec["z_hip"]
    z_hem = blazer_hem_z if blazer_hem_z is not None else (z_hi + 0.015 * h)

    # 1. Slender anime neck cleanly seated into collarbone
    nbm = bmesh.new()
    z_nt = spec["z_head"] - spec["head_rz"] * 0.55
    n_rings = []
    for i in range(8):
        t = i / 7.0
        z = (z_sh - 0.025 * h) + t * (z_nt - (z_sh - 0.025 * h))
        flare = 1.0 + 0.58 * ((1.0 - t) ** 2.4)
        slim = 1.0 - 0.06 * math.sin(t * math.pi)
        n_rings.append(_ring(Vector((0.0, 0.004 * h * (1.0 - t), z)),
                             nr * flare * slim, nr * (1.0 + 0.35 * ((1.0 - t) ** 2.2)) * slim, n_seg=18))
    loft_rings(nbm, n_rings, closed_u=True, cap_bottom=True, cap_top=True)
    nuv = nbm.loops.layers.uv.verify()
    for f in nbm.faces:
        for l in f.loops:
            l[nuv].uv = (0.06, 0.90)
    neck_obj = create_mesh_obj(f"{name}_Neck", nbm, mat=mat_skin, collection=collection)
    if outline_mat:
        add_ink_outline(neck_obj, outline_mat, thickness=0.0022)

    # 2. Sleek Unified Anime Torso (collarbone -> sloping shoulders -> chest -> slender waist -> crisp hem!)
    tbm = bmesh.new()
    sh_w = spec["shoulder_w"] * 0.5
    ch_w = spec["chest_w"] * 0.5
    wa_w = spec["waist_w"] * 0.5
    hi_w = spec["hip_w"] * 0.5
    d_ch = spec["chest_d"] * 0.5
    d_wa = spec["waist_d"] * 0.5
    d_hi = spec["hip_d"] * 0.5

    # Clean cylindrical UV wrap: u=0.5 at dead FRONT (-Y) so painted tie/buttons/lapels/stripes align 100%!
    # Slightly fuller tailored lower skirt when blazer/coat drapes over hips!
    coat_flare = 1.14 if (blazer_hem_z is not None and blazer_hem_z < z_hi) else 1.03
    rows = [
        (z_hem + 0.006 * h,        hi_w * 0.90,            d_hi * 0.88,            0.002 * h, 0.16),  # inner hem lip
        (z_hem,                    hi_w * coat_flare,      d_hi * coat_flare,      0.002 * h, 0.20),  # crisp hem flare over hips!
        (z_hem + 0.045 * h,        hi_w * (coat_flare*0.97), d_hi * (coat_flare*0.97), 0.000, 0.18),
        (z_wa,                     wa_w * 1.04,            d_wa * 1.04,           -0.002 * h, 0.18),  # sleek anime waist
        ((z_wa + z_ch) * 0.52,     (wa_w + ch_w) * 0.51,   (d_wa + d_ch) * 0.51,  -0.003 * h, 0.20),
        (z_ch,                     ch_w * 1.01,            d_ch * 1.01,           -0.003 * h, 0.22),
        (z_sh - 0.030 * h,         sh_w * 0.98,            d_ch * 0.92,            0.001 * h, 0.24),
        (z_sh - 0.006 * h,         sh_w * 0.86,            d_ch * 0.78,            0.004 * h, 0.18),  # smooth sloping shoulder!
        (z_sh + 0.015 * h,         nr * 1.48,              nr * 1.36,              0.005 * h, 0.08),  # crisp collar neckline
        (z_sh + 0.012 * h,         nr * 1.12,              nr * 1.08,              0.005 * h, 0.04),  # tucked neckline
    ]

    # Build rings with angular index starting at BACK (+Y) so u=0.5 is dead FRONT (-Y)!
    rings = []
    n_seg = 28
    for (z, rx, ry, yc, sq) in rows:
        pts = []
        for s in range(n_seg):
            # a=0 is BACK (+Y), a=pi is FRONT (-Y) -> u=0.5 is dead front center!
            a = (s / float(n_seg)) * 2.0 * math.pi
            sa = -math.sin(a)  # -X at a=pi/2, +X at a=3pi/2 -> viewer left=u<0.5, viewer right=u>0.5
            ca = -math.cos(a)  # -1 at back, +1 at front (-Y)
            p = 1.0 - 0.26 * sq
            sx = math.copysign(abs(sa) ** p, sa)
            sy = math.copysign(abs(ca) ** p, ca)
            pts.append(Vector((sx * rx, yc - sy * ry, z)))
        rings.append(pts)

    loft_rings(tbm, rings, closed_u=True, cap_bottom=True, cap_top=False)
    torso_obj = create_mesh_obj(f"{name}_Torso", tbm, mat=mat_torso, collection=collection)
    if outline_mat:
        add_ink_outline(torso_obj, outline_mat, thickness=0.0030)

    return neck_obj, torso_obj


def build_sm3ds_arm_and_hand(name, side, spec, mat_sleeve, mat_skin, mat_hand=None,
                             sleeve_fraction=0.38, outline_mat=None, collection=None):
    """
    Build a sleek continuous Pokemon Sun & Moon 3DS arm (ZERO shoulder balls, ZERO elbow balls!)
    plus clean readable stylized anime hand (palm + thumb + crisp index + grouped smooth anime fingers!).
    """
    sname = "L" if side > 0 else "R"
    h = spec["h"]
    sh_pos = Vector((side * spec["shoulder_x"], 0.003 * h, spec["z_shoulder"] - 0.024 * h))
    # Natural 58-degree downward A-pose -> silky smooth anime shoulder slope!
    arm_dir = Vector((side * math.cos(math.radians(58)), -0.04, -math.sin(math.radians(58)))).normalized()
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

    r_sh = spec["arm_r"] * 0.96
    r_bi = spec["arm_r"] * 0.92
    r_el = spec["arm_r"] * 0.86
    r_fa = spec["arm_r"] * 0.86
    r_wr = spec["arm_r"] * 0.68

    stations = [
        (-0.10, r_sh * 0.62, r_sh * 0.66),
        (-0.02, r_sh * 0.86, r_sh * 0.88),
        ( 0.05, r_sh * 0.96, r_sh * 0.94),
        ( 0.22, r_bi * 0.96, r_bi * 0.92),
        ( 0.38, r_el * 0.98, r_el * 0.94),
        ( 0.45, r_el * 0.96, r_el * 0.94),
        ( 0.48, r_el * 0.94, r_el * 0.94),
        ( 0.51, r_el * 0.96, r_el * 0.94),
        ( 0.62, r_fa * 0.98, r_fa * 0.94),
        ( 0.80, r_wr * 1.12, r_wr * 1.06),
        ( 0.94, r_wr * 1.00, r_wr * 0.92),
        ( 1.04, r_wr * 0.94, r_wr * 0.86),  # watertight overlap into wrist/hand!
    ]

    # Sleeve (clean subtle fabric overhang, zero boxy shoulder pad!)
    sl_exp = 1.10 if sleeve_fraction < 0.5 else 1.06
    sbm = bmesh.new()
    s_rings = []
    for (t, ru, rf) in stations:
        if t <= sleeve_fraction + 0.04:
            tc = min(t, sleeve_fraction)
            cuff = 1.04 if abs(tc - sleeve_fraction) < 0.05 else 1.0
            s_rings.append(aring(tc * arm_len, ru * sl_exp * cuff, rf * sl_exp * cuff))
    s_rings.append(aring(sleeve_fraction * arm_len, r_wr * 0.88, r_wr * 0.82))
    loft_rings(sbm, s_rings, closed_u=True, cap_bottom=True)
    sleeve_obj = create_mesh_obj(f"{name}_Sleeve_{sname}", sbm, mat=mat_sleeve, collection=collection)
    if outline_mat:
        add_ink_outline(sleeve_obj, outline_mat, thickness=0.0024)

    # Exposed bare forearm (deep watertight overlap inside short sleeve & wrist!)
    fore_obj = None
    if sleeve_fraction < 0.95:
        fbm = bmesh.new()
        f_rings = [aring(t * arm_len, ru, rf) for (t, ru, rf) in stations if t >= max(0.0, sleeve_fraction - 0.16)]
        loft_rings(fbm, f_rings, closed_u=True, cap_bottom=True, cap_top=True)
        fuv = fbm.loops.layers.uv.verify()
        for f in fbm.faces:
            for l in f.loops:
                l[fuv].uv = (0.06, 0.90)
        fore_obj = create_mesh_obj(f"{name}_Forearm_{sname}", fbm, mat=mat_skin, collection=collection)
        if outline_mat:
            add_ink_outline(fore_obj, outline_mat, thickness=0.0022)

    # --- CLEAN POKEMON SUN & MOON STYLIZED ANIME HAND (readable, warm, zero spider fingers!) ---
    h_mat = mat_hand if mat_hand is not None else mat_skin
    hlen = spec["hand_len"]
    hw = r_wr * 1.55
    ht = r_wr * 0.68
    palm_in = (-up_p * 0.82 + fwd_p * 0.57).normalized()
    palm_ac = arm_dir.cross(palm_in).normalized()
    if palm_ac.dot(fwd_p) < 0:
        palm_ac = -palm_ac

    hbm = bmesh.new()
    # 1. Sculpted Palm + smoothly tapered grouped fingers (classic 3DS Elio/Gladion silhouette!)
    # Palm + main 3-finger blade (smoothly cupped & curved like anime art!)
    palm_len = hlen * 0.48
    p_rows = [
        (-0.24, 0.72, 0.92, 0.0,  0.0),  # deep watertight wrist overlap inside cuff/forearm!
        ( 0.00, 0.76, 0.86, 0.0,  0.0),
        ( 0.38, 1.00, 0.90, -0.02, 0.0),
        ( 0.78, 1.06, 0.80,  0.00, 0.0),
        ( 1.00, 1.00, 0.68,  0.02, 0.0),
        # Grouped smooth curved fingers tapering nicely to rounded anime fingertips!
        ( 1.32, 0.90, 0.56,  0.14, 0.08),
        ( 1.66, 0.76, 0.44,  0.34, 0.14),
        ( 1.96, 0.52, 0.34,  0.56, 0.18),
    ]
    p_rings = []
    for (pt, wr, tr, curl, shift_ac) in p_rows:
        c = wrist_pos + arm_dir * (pt * palm_len) + palm_in * (curl * ht * 1.2) - palm_ac * (shift_ac * hw * 0.4)
        ring = []
        for s in range(12):
            a = (s / 12.0) * 2.0 * math.pi
            sa, ca = math.sin(a), math.cos(a)
            sx = math.copysign(abs(sa) ** 0.75, sa)
            sy = math.copysign(abs(ca) ** 0.75, ca)
            ring.append(c + palm_ac * (sx * hw * 0.5 * wr) + palm_in * (sy * ht * 0.5 * tr))
        p_rings.append(ring)
    loft_rings(hbm, p_rings, closed_u=True, cap_bottom=True, cap_top=True)

    # 2. Separate crisp Index Finger (gives that exact readable Sun & Moon anime hand silhouette!)
    idx_base = wrist_pos + arm_dir * (palm_len * 0.92) + palm_ac * (hw * 0.35)
    i_rings = []
    cur_p = idx_base.copy()
    ilen = hlen * 0.46
    irad = hw * 0.145
    for fi in range(5):
        u = fi / 4.0
        ang = math.radians(24.0 * (u ** 1.3))
        du = (arm_dir * math.cos(ang) + palm_in * math.sin(ang)).normalized()
        if fi > 0:
            cur_p = cur_p + du * (ilen / 4.0)
        nu = palm_ac.cross(du).normalized()
        ru = irad * (1.0 - 0.32 * u)
        i_rings.append([cur_p + palm_ac * (math.cos(a) * ru) + nu * (math.sin(a) * ru * 0.88)
                        for a in [(s / 8.0) * 2.0 * math.pi for s in range(8)]])
    loft_rings(hbm, i_rings, closed_u=True, cap_bottom=True, cap_top=True)

    # 3. Sculpted Anime Thumb (clean & expressive!)
    th_base = wrist_pos + arm_dir * (palm_len * 0.34) + palm_ac * (hw * 0.44) + palm_in * (ht * 0.22)
    th_d0 = (arm_dir * 0.62 + palm_ac * 0.66 + palm_in * 0.42).normalized()
    th_d1 = (arm_dir * 0.78 + palm_ac * 0.36 + palm_in * 0.50).normalized()
    th_len = hlen * 0.40
    th_rad = hw * 0.165
    th_rings = []
    p_th = th_base.copy()
    for ti in range(5):
        u = ti / 4.0
        dt = th_d0.lerp(th_d1, u).normalized()
        if ti > 0:
            p_th = p_th + dt * (th_len / 4.0)
        b1 = dt.cross(palm_in).normalized()
        if b1.length < 1e-4:
            b1 = palm_ac
        b2 = dt.cross(b1).normalized()
        ru = th_rad * (1.10 - 0.35 * u)
        th_rings.append([p_th + b1 * (math.cos(a) * ru) + b2 * (math.sin(a) * ru * 0.90)
                         for a in [(s / 8.0) * 2.0 * math.pi for s in range(8)]])
    loft_rings(hbm, th_rings, closed_u=True, cap_bottom=True, cap_top=True)

    huv = hbm.loops.layers.uv.verify()
    for f in hbm.faces:
        for l in f.loops:
            l[huv].uv = (0.06, 0.90)
    hand_obj = create_mesh_obj(f"{name}_Hand_{sname}", hbm, mat=h_mat, collection=collection)
    if outline_mat:
        add_ink_outline(hand_obj, outline_mat, thickness=0.0020)

    return {
        "sleeve": sleeve_obj,
        "forearm_skin": fore_obj,
        "hand": hand_obj,
        "joints": {
            "shoulder": sh_pos, "elbow": elbow_pos, "wrist": wrist_pos,
            "hand_tip": wrist_pos + arm_dir * hlen,
            "arm_dir": arm_dir, "palm_in": palm_in, "palm_across": palm_ac,
        },
    }


def build_sm3ds_legs_and_shoes(name, spec, mat_pants, mat_skin, mat_shoe, mat_sole,
                               mat_sock=None, mat_cuff=None, shorts=False,
                               outline_mat=None, collection=None):
    """Build sleek athletic Pokemon 3DS legs + chunky stylized grounded footwear."""
    h = spec["h"]
    hx = spec["leg_x"]
    z_hi = spec["z_hip"]
    z_cr = spec["z_crotch"]
    z_kn = spec["z_knee"]
    z_an = spec["z_ankle"]
    objs = []

    # Pelvis / Shorts waist bridge (tucked neatly UNDER blazer/coat hem when long jacket!)
    pbm = bmesh.new()
    pelv_sc = 1.02 if shorts else 0.90
    hi_w, d_hi = spec["hip_w"] * 0.5 * pelv_sc, spec["hip_d"] * 0.5 * pelv_sc
    wa_w, d_wa = spec["waist_w"] * 0.5 * pelv_sc, spec["waist_d"] * 0.5 * pelv_sc
    z_pelv_top = (spec["z_waist"] + 0.005 * h) if shorts else (z_hi + 0.020 * h)
    p_rows = [
        (z_cr - 0.015 * h, hi_w * 0.92, d_hi * 0.88,  0.003 * h, 0.16),
        (z_hi - 0.015 * h, hi_w * 1.00, d_hi * 0.98,  0.003 * h, 0.18),
        (z_hi + 0.015 * h, hi_w * 0.98, d_hi * 0.96,  0.001 * h, 0.16),
        (z_pelv_top,       wa_w * 0.99, d_wa * 0.97, -0.002 * h, 0.16),
    ]
    loft_rings(pbm, [_ring(Vector((0, yc, z)), rx, ry, 22, sq=sq) for (z, rx, ry, yc, sq) in p_rows],
               closed_u=True, cap_bottom=True, cap_top=True)
    pelv = create_mesh_obj(f"{name}_Pelvis", pbm, mat=mat_pants, collection=collection)
    if outline_mat and shorts:
        add_ink_outline(pelv, outline_mat, thickness=0.0024)
    objs.append(pelv)

    r_th, r_kn, r_ca, r_an = spec["thigh_r"], spec["knee_r"], spec["calf_r"], spec["ankle_r"]

    for side, sname in [(1.0, "L"), (-1.0, "R")]:
        x_top, x_bot = side * hx, side * (hx * 1.04)

        def lx(z):
            return x_top + (x_bot - x_top) * ((z_hi - z) / max(1e-4, z_hi - z_an))

        if not shorts:
            lbm = bmesh.new()
            rows = [
                (z_hi,                       r_th * 1.12, r_th * 1.10,  0.002 * h),
                (z_cr,                       r_th * 1.10, r_th * 1.08,  0.000),
                ((z_cr + z_kn) * 0.55,       r_th * 1.00, r_th * 1.02, -0.003 * h),
                (z_kn + 0.03 * h,            r_kn * 1.10, r_kn * 1.12, -0.005 * h),
                (z_kn,                       r_kn * 1.06, r_kn * 1.10, -0.004 * h),
                (z_kn - 0.03 * h,            r_kn * 1.08, r_kn * 1.12, -0.001 * h),
                (z_kn - 0.08 * h,            r_ca * 1.12, r_ca * 1.16,  0.005 * h),
                ((z_kn + z_an) * 0.40,       r_ca * 1.02, r_ca * 1.05,  0.003 * h),
                (z_an + 0.045 * h,           r_an * 1.32, r_an * 1.36,  0.000),
                (z_an + 0.012 * h,           r_an * 1.38, r_an * 1.42, -0.002 * h),
                (z_an - 0.005 * h,           r_an * 1.08, r_an * 1.10,  0.000),
            ]
            loft_rings(lbm, [_ring(Vector((lx(z), yc, z)), rx, ry, 18) for (z, rx, ry, yc) in rows],
                       closed_u=True, cap_bottom=True, cap_top=True)
            tr = create_mesh_obj(f"{name}_Trouser_{sname}", lbm, mat=mat_pants, collection=collection)
            if outline_mat:
                add_ink_outline(tr, outline_mat, thickness=0.0028)
            objs.append(tr)
        else:
            # Sun & Moon Elio-style cuffed knee shorts + sleek bare calves + socks!
            z_sh_hem = z_kn + 0.015 * h
            sbm = bmesh.new()
            s_rows = [
                (z_hi,                       r_th * 1.15, r_th * 1.13,  0.002 * h),
                (z_cr,                       r_th * 1.14, r_th * 1.12,  0.000),
                ((z_cr + z_sh_hem) * 0.5,    r_th * 1.08, r_th * 1.08, -0.002 * h),
                (z_sh_hem + 0.035 * h,       r_th * 1.06, r_th * 1.06, -0.003 * h),
                (z_sh_hem,                   r_th * 1.04, r_th * 1.05, -0.003 * h),
            ]
            loft_rings(sbm, [_ring(Vector((lx(z), yc, z)), rx, ry, 18) for (z, rx, ry, yc) in s_rows],
                       closed_u=True, cap_bottom=True, cap_top=True)
            sh_o = create_mesh_obj(f"{name}_Shorts_{sname}", sbm, mat=mat_pants, collection=collection)
            if outline_mat:
                add_ink_outline(sh_o, outline_mat, thickness=0.0026)
            objs.append(sh_o)

            if mat_cuff is not None:
                cbm = bmesh.new()
                c_rows = [
                    (z_sh_hem - 0.014 * h, r_th * 1.09, r_th * 1.10, -0.003 * h),
                    (z_sh_hem + 0.022 * h, r_th * 1.10, r_th * 1.11, -0.003 * h),
                ]
                loft_rings(cbm, [_ring(Vector((lx(z), yc, z)), rx, ry, 18) for (z, rx, ry, yc) in c_rows],
                           closed_u=True, cap_bottom=True, cap_top=True)
                co = create_mesh_obj(f"{name}_ShortCuff_{sname}", cbm, mat=mat_cuff, collection=collection)
                if outline_mat:
                    add_ink_outline(co, outline_mat, thickness=0.0024)
                objs.append(co)

            z_sock = z_an + 0.062 * h
            kbm = bmesh.new()
            k_rows = [
                (z_sh_hem + 0.025 * h,   r_th * 0.88, r_th * 0.90, -0.003 * h),
                (z_kn + 0.015 * h,       r_kn * 0.96, r_kn * 1.00, -0.005 * h),
                (z_kn,                   r_kn * 0.94, r_kn * 1.00, -0.004 * h),
                (z_kn - 0.020 * h,       r_kn * 0.92, r_kn * 0.95, -0.001 * h),
                (z_kn - 0.068 * h,       r_ca * 1.02, r_ca * 1.12,  0.007 * h),
                ((z_kn + z_sock) * 0.45, r_ca * 0.90, r_ca * 0.96,  0.004 * h),
                (z_sock,                 r_an * 1.06, r_an * 1.10,  0.001 * h),
                (z_sock - 0.018 * h,     r_an * 1.00, r_an * 1.04,  0.000),
            ]
            loft_rings(kbm, [_ring(Vector((lx(z), yc, z)), rx, ry, 16) for (z, rx, ry, yc) in k_rows],
                       closed_u=True, cap_bottom=True, cap_top=True)
            kuv = kbm.loops.layers.uv.verify()
            for f in kbm.faces:
                for l in f.loops:
                    l[kuv].uv = (0.06, 0.90)
            ko = create_mesh_obj(f"{name}_LegSkin_{sname}", kbm, mat=mat_skin, collection=collection)
            if outline_mat:
                add_ink_outline(ko, outline_mat, thickness=0.0024)
            objs.append(ko)

            skm = mat_sock if mat_sock else mat_skin
            skbm = bmesh.new()
            sk_rows = [
                (z_sock,              r_an * 1.16, r_an * 1.20, 0.001 * h),
                (z_sock - 0.018 * h,  r_an * 1.14, r_an * 1.18, 0.001 * h),
                (z_an + 0.018 * h,    r_an * 1.08, r_an * 1.12, 0.000),
                (z_an - 0.006 * h,    r_an * 1.02, r_an * 1.06, 0.000),
            ]
            loft_rings(skbm, [_ring(Vector((lx(z), yc, z)), rx, ry, 16) for (z, rx, ry, yc) in sk_rows],
                       closed_u=True, cap_bottom=True, cap_top=True)
            sko = create_mesh_obj(f"{name}_Sock_{sname}", skbm, mat=skm, collection=collection)
            if outline_mat:
                add_ink_outline(sko, outline_mat, thickness=0.0024)
            objs.append(sko)

        # Chunky stylized 3DS sneaker / shoe seated flat at Z = 0.0
        shoe_objs = build_sm3ds_shoe(
            f"{name}_Shoe_{sname}", cx=x_bot,
            shoe_len=spec["shoe_len"], shoe_w=spec["shoe_w"], shoe_h=spec["shoe_h"],
            ankle_z=z_an, side=side, mat_upper=mat_shoe, mat_sole=mat_sole,
            outline_mat=outline_mat, sneaker=shorts, collection=collection
        )
        objs.extend(shoe_objs)

    return objs


def build_sm3ds_shoe(name, cx, shoe_len, shoe_w, shoe_h, ankle_z, side,
                     mat_upper, mat_sole, outline_mat=None, sneaker=False, collection=None):
    sole_t = shoe_h * (0.36 if sneaker else 0.28)
    y_heel, y_toe = shoe_len * 0.30, -shoe_len * 0.70

    def outline_pt(vt):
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
        asym = -side * shoe_w * 0.05 * _smoothstep(0.55, 0.95, vt)
        return cx + asym, shoe_w * 0.5 * w, y

    def sring(z_val, sc=1.0, z_fn=None, yb=0.0, yf=1.0):
        pts = []
        nh = 10
        for i in range(nh * 2):
            u = (i / float(nh)) if i <= nh else ((2 * nh - i) / float(nh))
            sgn = 1.0 if i <= nh else -1.0
            vt = yb + u * (yf - yb)
            xc, hw, y = outline_pt(vt)
            es = math.sin(u * math.pi)
            x = xc if (i == 0 or i == nh) else (xc + sgn * hw * sc * (0.38 + 0.62 * (es ** 0.35)))
            z = z_val + (z_fn(u) if z_fn else 0.0)
            pts.append(Vector((x, y, z)))
        return pts

    sbm = bmesh.new()
    loft_rings(sbm, [
        sring(0.0, 0.98, lambda u: sole_t * 0.16 * _smoothstep(0.76, 1.0, u)),
        sring(sole_t * 0.55, 1.03, lambda u: sole_t * 0.12 * _smoothstep(0.76, 1.0, u)),
        sring(sole_t, 1.01, lambda u: sole_t * 0.08 * _smoothstep(0.76, 1.0, u)),
    ], closed_u=True, cap_bottom=True, cap_top=True)
    sole = create_mesh_obj(f"{name}_Sole", sbm, mat=mat_sole, collection=collection)
    if outline_mat:
        add_ink_outline(sole, outline_mat, thickness=0.0024)

    ubm = bmesh.new()
    loft_rings(ubm, [
        sring(sole_t * 0.92, 0.97, lambda u: sole_t * 0.08 * _smoothstep(0.76, 1.0, u)),
        sring(sole_t + shoe_h * 0.28, 0.95, lambda u: shoe_h * (0.14 * (1.0 - u) - 0.04 * _smoothstep(0.72, 1.0, u))),
        sring(sole_t + shoe_h * 0.54, 0.86, lambda u: shoe_h * (0.24 * (1.0 - u) - 0.18 * _smoothstep(0.55, 1.0, u)), 0.03, 0.94),
        sring(sole_t + shoe_h * 0.72, 0.72, lambda u: shoe_h * (0.30 * (1.0 - u) - 0.30 * _smoothstep(0.42, 0.94, u)), 0.06, 0.82),
        sring(ankle_z + 0.005, 0.58, lambda u: -shoe_h * 0.16 * u, 0.10, 0.54),
    ], closed_u=True, cap_top=True)
    upper = create_mesh_obj(f"{name}_Upper", ubm, mat=mat_upper, collection=collection)
    if outline_mat:
        add_ink_outline(upper, outline_mat, thickness=0.0026)

    return [sole, upper]


# ---------------------------------------------------------------------------
# 4. CLEAN HUMANOID ARMATURE, ISOLATED SKINNING & NATURAL ANIME POSES
# ---------------------------------------------------------------------------

def build_sm3ds_rig(name, spec, arm_l, arm_r, collection=None):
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
    neck = add_b("Neck", (0, 0, spec["z_shoulder"] + 0.012 * h), (0, -0.004 * h, spec["z_head"] - spec["head_rz"] * 0.72), chest, True)
    add_b("Head", (0, -0.004 * h, spec["z_head"] - spec["head_rz"] * 0.72), (0, -0.004 * h, spec["z_head"] + spec["head_rz"] * 0.85), neck, True)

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
    return arm_obj


def bind_sm3ds_rig(arm_obj, skinned_objs, rigid_attachments=None):
    bpy.ops.object.select_all(action="DESELECT")

    if rigid_attachments:
        for obj, bname in rigid_attachments:
            if obj is None:
                continue
            vg = obj.vertex_groups.new(name=bname)
            vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
            obj.parent = arm_obj
            mod = obj.modifiers.new("Armature", "ARMATURE")
            mod.object = arm_obj

    valid = [o for o in skinned_objs if o is not None and o.type == "MESH"]
    if valid:
        bpy.ops.object.select_all(action="DESELECT")
        for o in valid:
            o.select_set(True)
        arm_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")

        arm_bones = {"UpperArm_L", "UpperArm_R", "Forearm_L", "Forearm_R", "Hand_L", "Hand_R"}
        leg_bones = {"Thigh_L", "Thigh_R", "Shin_L", "Shin_R", "Foot_L", "Foot_R"}

        for o in valid:
            is_torso = any(tok in o.name for tok in ("_Torso", "_Pelvis", "_Collar", "_Vest"))
            is_arm = any(tok in o.name for tok in ("_Sleeve_", "_Forearm_", "_Hand_", "_Cuff", "_Armband"))
            is_leg = any(tok in o.name for tok in ("_Trouser_", "_Shorts_", "_ShortCuff_", "_LegSkin_", "_Sock_", "_Shoe_"))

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

    # Apply all deferred inverted-hull ink outlines AFTER skinning so every outline
    # vertex inherits 100% identical vertex group weights!
    all_objs = list(valid)
    if rigid_attachments:
        all_objs.extend([o for o, _ in rigid_attachments if o is not None])
    apply_deferred_ink_outlines(all_objs)


def apply_sm3ds_pose_and_idle(arm_obj, base_pose, anim_name="Idle_Wait",
                              frames=120, breath=1.0, glance_yaw=7.0, salute=False):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, 0.0)

    def set_world_delta(bname, deg_xyz):
        pb = arm_obj.pose.bones.get(bname)
        if not pb:
            return
        w_rot = Euler(tuple(math.radians(a) for a in deg_xyz), "XYZ").to_matrix()
        rm = pb.bone.matrix_local.to_3x3()
        pb.rotation_euler = (rm.inverted() @ w_rot @ rm).to_euler("XYZ")

    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    action = bpy.data.actions.new(name=anim_name)
    arm_obj.animation_data.action = action

    kfs = [
        (0,      0.0,          0.0,             0.0,  0.0,  0.0),
        (30,    -1.4 * breath, glance_yaw*0.55, 1.2,  1.4,  0.7),
        (60,     0.8 * breath, glance_yaw,     -0.6, -0.7, -0.6),
        (90,    -1.2 * breath, glance_yaw*0.25, 0.8,  1.0,  0.5),
        (frames, 0.0,          0.0,             0.0,  0.0,  0.0),
    ]
    all_bones = set(base_pose.keys()) | {"Chest", "Hips", "Head", "UpperArm_L", "UpperArm_R"}
    for (fr, cdx, hdz, hdx, ad, hdy) in kfs:
        bpy.context.scene.frame_set(fr)
        for bn in all_bones:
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
                rx += (ad * 0.3 if salute else -ad * 0.7)
            set_world_delta(bn, (rx, ry, rz))
            pb = arm_obj.pose.bones.get(bn)
            if pb:
                pb.keyframe_insert(data_path="rotation_euler", frame=fr)

    bpy.context.scene.frame_set(0)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = frames
    return action
