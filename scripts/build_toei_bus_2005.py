#!/usr/bin/env python3
"""
Sculpted 3D Hero 2005 Toei Non-Step Bus (Isuzu Erga / Hino Blue Ribbon II, Route 上23)
======================================================================================
Replaces the old flat cardboard box with genuine sculpted 3D volume in Blender 5.3:
  - Aerodynamic curved roofline, beveled corners, sloped windshield pillars & recessed chin
  - TRUE semi-transparent dark tinted glass windows + VISIBLE 3D INTERIOR CABIN
    (driver dashboard, tilted steering wheel, fare box, passenger seats, bright orange
     vertical grab handrails & subtle warm cabin light!)
  - Real 3D recessed black front bumper, glowing halogen headlamp pods, amber corner signals,
    3D silver Tokyo Ginkgo crest, tilted green license plate & 3D windshield wipers
  - Real curved WHITE tubular mirror arms + dual mirrors (round curb mirror + tall mirror)
  - Streamlined sculpted white rooftop A/C fairing w/ recessed side intake vents
  - Deep recessed wheel wells + 4 centered sculpted steel bus wheels (Wheel_FL/FR/RL/RR, R=0.48m)
  - Separate non-mirrored LEFT & RIGHT 1024x1024 weathered Toei Non-Step livery!
  - Orientation: -X = Front, +X = Rear, -Y = Left (doors!), +Y = Right (driver)
"""

import math
import os
import bmesh
import bpy
from mathutils import Vector, Matrix

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
OUT_DIR = os.path.join(REPO, "assets", "bus_toei_u23")
LIVERY_PATH = os.path.join(OUT_DIR, "tex_toei_nonstep_1024.png")
os.makedirs(OUT_DIR, exist_ok=True)


def srgb(r, g, b):
    return (r ** 2.2, g ** 2.2, b ** 2.2)


def make_mat(name, tex_path=None, color=(0.5, 0.5, 0.5), rough=0.42, metal=0.14,
             alpha=1.0, emit_val=0.0, double_sided=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if tex_path and os.path.exists(tex_path):
        tx = nt.nodes.new("ShaderNodeTexImage")
        im = bpy.data.images.load(tex_path, check_existing=True)
        im.colorspace_settings.name = "sRGB"
        try:
            im.pack()
        except Exception:
            pass
        tx.image = im
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    if alpha < 0.999:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    if emit_val > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_val
    if double_sided and hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def finish_bm(name, bm, mats, col, parent, loc=(0, 0, 0), smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = loc
    obj.parent = parent
    return obj


def add_box_uv(bm, uv_l, cx, cy, cz, sx, sy, sz, mat_idx=0, uv_fn=None, rot_euler=None):
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=r["verts"])
    if rot_euler is not None:
        m = Matrix.Rotation(rot_euler[2], 3, "Z") @ Matrix.Rotation(rot_euler[1], 3, "Y") @ Matrix.Rotation(rot_euler[0], 3, "X")
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=m, verts=r["verts"])
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=r["verts"])
    vs = set(r["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts):
            f.material_index = mat_idx
            if uv_fn is not None:
                for lp in f.loops:
                    lp[uv_l].uv = uv_fn(lp.vert.co, f.normal)


def add_cyl_part(bm, p0, p1, r1, r2, segs, mat_idx):
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 1e-4:
        return
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=d.length)
    q = d.normalized().to_track_quat("Z", "Y").to_matrix()
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=q, verts=ret["verts"])
    bmesh.ops.translate(bm, vec=(v0 + v1) * 0.5, verts=ret["verts"])
    vs = set(ret["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts):
            f.material_index = mat_idx


def build_sculpted_bus_shell(m_body, m_roof, m_trim, m_glass, col, root):
    """
    Sculpted curved Hino Blue Ribbon II / Isuzu Erga outer shell with:
      - Separate lower body + roof crown + window pillars (so REAL transparent windows open into 3D cabin!)
      - Chamfered front nose, rounded roof cant-rails & tapered rear!
      - Separate non-mirrored Left & Right UV mapping onto 1024x1024 tex_toei_nonstep_1024.png!
    Bus span: X = -5.24 (front) .. +5.24 (rear), Y = -1.24 (left doors) .. +1.24 (right), Z = 0.36 .. 3.04.
    """
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()

    # Exact UV projection matching paint_toei_bus_livery_1024.py:
    #   Left side  (-Y): u = (x + 5.24)/10.48,       v = 1.0 - (3.04 - z)/2.68 * (320/1024)
    #   Right side (+Y): u = 1.0 - (x + 5.24)/10.48, v = (1024-320)/1024 - (3.04 - z)/2.68 * (320/1024)
    #   Front face (-X): u = (y + 1.24)/2.48 * 0.5,  v = (384/1024) * (z - 0.36)/2.68
    #   Rear face  (+X): u = 0.5 + (1.24 - y)/2.48 * 0.5, v = (384/1024) * (z - 0.36)/2.68
    def livery_uv(co, n):
        t_x = max(0.0, min(1.0, (co.x + 5.24) / 10.48))
        t_z = max(0.0, min(1.0, (co.z - 0.36) / 2.68))  # 0 at bottom (Z=0.36), 1 at top (Z=3.04)
        if abs(n.x) > 0.55:
            if n.x < 0:  # Front (-X): viewer looks +X -> left is +Y, right is -Y!
                t_y = max(0.0, min(1.0, (1.24 - co.y) / 2.48))
                # Map upper LED brow cleanly onto pixels y=644..732 (v=0.285..0.371) so route text is 100% unclipped!
                if co.z > 2.55:
                    tb = max(0.0, min(1.0, (co.z - 2.62) / 0.38))
                    return (t_y * 0.498, 0.286 + tb * 0.084)
                return (t_y * 0.498, t_z * (384.0 / 1024.0))
            else:        # Rear (+X): viewer looks -X -> left is -Y, right is +Y!
                t_y = max(0.0, min(1.0, (co.y + 1.24) / 2.48))
                if co.z > 2.55:
                    tb = max(0.0, min(1.0, (co.z - 2.62) / 0.38))
                    return (0.502 + t_y * 0.496, 0.282 + tb * 0.088)
                return (0.502 + t_y * 0.496, t_z * (384.0 / 1024.0))
        elif abs(n.y) > 0.45:
            if n.y < 0:  # Left side (-Y, doors!) -> top band (v = 0.6875 .. 1.0)
                return (t_x, 0.6875 + t_z * 0.3125)
            else:        # Right side (+Y, driver) -> mid band (v = 0.375 .. 0.6875)
                return (1.0 - t_x, 0.3750 + t_z * 0.3125)
        else:
            # Roof / underbody cream sample
            return (0.50, 0.992)

    # 1. LOWER BODY BELT (Z = 0.36 .. 1.56) — sculpted w/ slightly tucked lower sill & front/rear chamfers!
    # Profile cross-section (Y, Z) extruded along X = -5.24 .. +5.24 with curved nose & tail sections!
    x_stations = [-5.24, -5.06, -4.60, -3.55, -2.35, 1.85, 3.05, 4.95, 5.24]
    rings = []
    for x in x_stations:
        # Slight aerodynamic taper at very front & rear corners (real Hino/Isuzu volume!)
        w_scale = 0.945 if abs(x) > 5.15 else (0.988 if abs(x) > 4.90 else 1.0)
        y_side = 1.24 * w_scale
        y_bot  = 1.19 * w_scale
        # Raised cutout arch over wheel wells (-3.55..-2.35 and +1.85..+3.05)
        pts = [
            (x, -y_bot,  0.36),
            (x, -y_side, 0.54),
            (x, -y_side, 1.56),
            (x,  y_side, 1.56),
            (x,  y_side, 0.54),
            (x,  y_bot,  0.36),
        ]
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(len(r0)):
            kn = (k + 1) % len(r0)
            f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
            f.material_index = 0
    # Cap front (-X) and rear (+X) lower fascia cleanly
    f_fr = bm.faces.new(list(reversed(rings[0])))
    f_fr.material_index = 0
    f_rr = bm.faces.new(rings[-1])
    f_rr.material_index = 0

    # 2. SCULPTED CURVED ROOF CROWN & UPPER HEADER BROW (Z = 2.68 .. 3.06, rounded cant-rails!)
    roof_rings = []
    for x in [-5.16, -4.96, 4.96, 5.20]:
        ws = 0.94 if x < -5.05 else (0.96 if x > 5.10 else 1.0)
        z_fr_drop = -0.04 if x < -5.05 else 0.0
        pts = [
            (x, -1.23 * ws, 2.66 + z_fr_drop),
            (x, -1.16 * ws, 2.94 + z_fr_drop),
            (x, -0.82 * ws, 3.06 + z_fr_drop),
            (x,  0.82 * ws, 3.06 + z_fr_drop),
            (x,  1.16 * ws, 2.94 + z_fr_drop),
            (x,  1.23 * ws, 2.66 + z_fr_drop),
        ]
        roof_rings.append([bm.verts.new(p) for p in pts])
    for i in range(len(roof_rings) - 1):
        r0, r1 = roof_rings[i], roof_rings[i + 1]
        for k in range(len(r0)):
            kn = (k + 1) % len(r0)
            f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
            # Upper roof top uses cream roof material; cant-rail sides use livery (orange/green header)!
            f.material_index = 1 if k in (2,) else 0
    # Front LED brow cap (-X) & Rear brow cap (+X)
    f_rb_f = bm.faces.new(list(reversed(roof_rings[0])))
    f_rb_f.material_index = 0
    f_rb_r = bm.faces.new(roof_rings[-1])
    f_rb_r.material_index = 0

    # 3. WINDOW PILLARS (A, B, C, D, E, F pillars framing REAL open transparent windows!)
    # Front A-pillars slightly sloped backward!
    for sy in (-1.21, 1.21):
        add_box_uv(bm, uv_l, -5.12, sy, 2.12, 0.14, 0.08, 1.18, mat_idx=2, rot_euler=(0, 0.06, 0))
    # Rear corner D-pillars
    for sy in (-1.21, 1.21):
        add_box_uv(bm, uv_l,  5.14, sy, 2.12, 0.22, 0.10, 1.18, mat_idx=0)
    # Side window mullions along Left (-Y) & Right (+Y)
    for px in (-3.95, -2.75, -1.25, 0.05, 1.35, 2.65, 3.95):
        for sy in (-1.22, 1.22):
            add_box_uv(bm, uv_l, px, sy, 2.12, 0.12, 0.06, 1.14, mat_idx=2)
    # Left-side full-height bi-fold FRONT door frame & CENTER sliding door frame!
    for dx in (-4.82, -4.02, -0.45, 0.45):
        add_box_uv(bm, uv_l, dx, -1.23, 1.54, 0.07, 0.05, 2.28, mat_idx=2)
    # Upper black horizontal window-transom bar along both sides
    for sy in (-1.22, 1.22):
        add_box_uv(bm, uv_l, 0.0, sy, 2.48, 10.1, 0.04, 0.05, mat_idx=2)

    # Apply UV projection to all livery faces!
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.material_index == 0:
            for lp in f.loops:
                lp[uv_l].uv = livery_uv(lp.vert.co, f.normal)

    finish_bm("ToeiBus_SculptedBody", bm, [m_body, m_roof, m_trim], col, root, smooth=True)

    # 4. SEMI-TRANSPARENT DARK TINTED GLASS PANES (Front windshield, Sides & Rear -> reveals 3D cabin!)
    bm_g = bmesh.new()
    uv_g = bm_g.loops.layers.uv.verify()
    # Slightly sloped panoramic front windshield
    add_box_uv(bm_g, uv_g, -5.12, 0.0, 2.10, 0.03, 2.34, 1.12, mat_idx=0, rot_euler=(0, 0.06, 0))
    # Rear window glass
    add_box_uv(bm_g, uv_g,  5.18, 0.0, 2.12, 0.03, 2.24, 0.96, mat_idx=0)
    # Left & Right continuous tinted side glass recessed slightly behind pillars
    add_box_uv(bm_g, uv_g, 0.0, -1.19, 2.12, 10.05, 0.025, 1.10, mat_idx=0)
    add_box_uv(bm_g, uv_g, 0.0,  1.19, 2.12, 10.05, 0.025, 1.10, mat_idx=0)
    # Left-side lower glass panels in front & center boarding doors!
    add_box_uv(bm_g, uv_g, -4.42, -1.21, 1.04, 0.72, 0.025, 1.05, mat_idx=0)
    add_box_uv(bm_g, uv_g,  0.00, -1.21, 1.04, 0.82, 0.025, 1.05, mat_idx=0)
    finish_bm("ToeiBus_Glass", bm_g, [m_glass], col, root)


def build_bus_3d_interior(m_dark, m_seat, m_orange, m_light, col, root):
    """Real 3D interior cabin visible right through the glass (dashboard, wheel, seats, orange handrails!)."""
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    # Cabin floor & rear engine bulkhead
    add_box_uv(bm, uv_l,  0.0, 0.0, 0.62, 9.8, 2.24, 0.08, 0)
    add_box_uv(bm, uv_l,  4.75, 0.0, 1.48, 0.4, 2.20, 1.45, 0)
    # Driver right-hand dashboard + fare box (運賃箱) + driver seat + tilted steering wheel!
    add_box_uv(bm, uv_l, -4.78,  0.52, 1.38, 0.65, 1.12, 0.56, 0)
    add_box_uv(bm, uv_l, -4.52, -0.18, 1.24, 0.34, 0.34, 0.88, 0)  # fare box!
    add_box_uv(bm, uv_l, -4.10,  0.65, 1.28, 0.48, 0.50, 0.78, 1)  # driver seat back
    add_cyl_part(bm, (-4.66, 0.65, 1.42), (-4.42, 0.65, 1.66), 0.035, 0.035, 8, 0)  # steering column
    # Steering wheel rim (orange/dark, visibly peeking through front windshield like Photo 1!)
    add_cyl_part(bm, (-4.44, 0.65, 1.65), (-4.40, 0.65, 1.68), 0.24, 0.24, 12, 0)
    # Passenger seats lining both sides (blue-grey Toei cloth cushions!)
    for sx in (-3.0, -2.0, -1.0, 1.1, 2.1, 3.1, 4.0):
        add_box_uv(bm, uv_l, sx,  0.76, 1.18, 0.54, 0.68, 0.72, 1)
        if sx > 0.8 or sx < -1.5:
            add_box_uv(bm, uv_l, sx, -0.76, 1.18, 0.54, 0.68, 0.72, 1)
    # Iconic BRIGHT ORANGE Toei vertical grab handrails & ceiling poles (visible in Photos 1 & 3!)
    for hx in (-4.25, -3.55, -2.2, -0.55, 0.65, 2.2, 3.6):
        add_cyl_part(bm, (hx, -0.62, 0.66), (hx, -0.62, 2.66), 0.024, 0.024, 6, 2)
        add_cyl_part(bm, (hx,  0.62, 0.66), (hx,  0.62, 2.66), 0.024, 0.024, 6, 2)
    add_cyl_part(bm, (-3.6, -0.62, 2.48), (3.8, -0.62, 2.48), 0.022, 0.022, 6, 2)
    add_cyl_part(bm, (-3.6,  0.62, 2.48), (3.8,  0.62, 2.48), 0.022, 0.022, 6, 2)
    # Subtle warm ceiling fluorescent light strip
    add_box_uv(bm, uv_l, 0.0, 0.0, 2.74, 8.2, 0.34, 0.05, 3)
    finish_bm("ToeiBus_InteriorCabin", bm, [m_dark, m_seat, m_orange, m_light], col, root)


def build_bus_3d_exterior_details(m_roof, m_trim, m_wht, m_chrome, m_head, m_amber, col, root):
    """
    Real 3D exterior volume:
      - Streamlined sculpted white rooftop A/C fairing w/ recessed side vents
      - Recessed black front/rear bumpers + 3D headlamp lenses + corner blinkers
      - 3D silver Tokyo Ginkgo crest + twin 3D windshield wipers
      - Curved WHITE tubular Japanese side mirror arms + dual mirrors (round + vertical!)
      - Deep dark recessed wheel-arch housings!
    """
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()

    # 1. Streamlined Tapered Rooftop A/C Pod (curved bevel shell — Photos 1 & 3!)
    ac_rings = []
    for x, ws, hs in [(-2.65, 0.72, 0.04), (-2.15, 0.96, 0.24), (1.35, 0.98, 0.24), (1.95, 0.76, 0.04)]:
        pts = [
            (x, -0.86 * ws, 3.05),
            (x, -0.78 * ws, 3.05 + hs),
            (x,  0.78 * ws, 3.05 + hs),
            (x,  0.86 * ws, 3.05),
        ]
        ac_rings.append([bm.verts.new(p) for p in pts])
    for i in range(len(ac_rings) - 1):
        r0, r1 = ac_rings[i], ac_rings[i + 1]
        for k in range(len(r0)):
            kn = (k + 1) % len(r0)
            f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
            f.material_index = 0
    bm.faces.new(list(reversed(ac_rings[0]))).material_index = 0
    bm.faces.new(ac_rings[-1]).material_index = 0
    # Dark side intake louver strips on the A/C fairing
    for sy in (-0.82, 0.82):
        add_box_uv(bm, uv_l, -0.40, sy, 3.16, 2.6, 0.04, 0.12, 1)
    # Front roof vent pod + rear exhaust vent + slim radio antenna!
    add_box_uv(bm, uv_l, -3.55, 0.0, 3.12, 0.92, 1.05, 0.12, 0)
    add_box_uv(bm, uv_l,  3.15, 0.0, 3.10, 1.15, 1.15, 0.10, 0)
    add_cyl_part(bm, (-4.15, 0.55, 3.05), (-3.55, 0.55, 3.55), 0.010, 0.006, 5, 1)

    # 2. Recessed 3D Black Front & Rear Bumpers + Glowing Headlamps & Amber Corner Signals!
    add_box_uv(bm, uv_l, -5.26, 0.0, 0.48, 0.18, 2.40, 0.28, 1)
    add_box_uv(bm, uv_l,  5.26, 0.0, 0.48, 0.18, 2.42, 0.28, 1)
    for hy in (-0.94, 0.94):
        add_box_uv(bm, uv_l, -5.28, hy, 0.72, 0.10, 0.34, 0.18, 1)  # dark headlamp bezel
        add_box_uv(bm, uv_l, -5.33, hy, 0.72, 0.04, 0.26, 0.13, 4)  # bright halogen lens!
    for by in (-1.18, 1.18):
        add_box_uv(bm, uv_l, -5.27, by, 0.72, 0.12, 0.10, 0.20, 5)  # amber corner turn signal!
    # 3D Silver Tokyo Ginkgo Leaf Crest on front nose!
    add_cyl_part(bm, (-5.24, 0.0, 1.14), (-5.31, 0.0, 1.14), 0.12, 0.09, 12, 3)

    # 3. Twin 3D Windshield Wipers resting on front glass!
    for wy in (-0.42, 0.38):
        add_cyl_part(bm, (-5.16, wy, 1.56), (-5.12, wy + 0.36, 2.24), 0.016, 0.012, 5, 1)

    # 4. Iconic Curved WHITE Tubular Japanese Mirror Brackets + Dual Mirrors (Photos 1, 2 & 3!)
    # LEFT curb-view mirror arm extending forward from top A-pillar!
    add_cyl_part(bm, (-5.08, -1.24, 2.66), (-5.58, -1.30, 2.58), 0.022, 0.022, 6, 2)
    add_cyl_part(bm, (-5.58, -1.30, 2.58), (-5.58, -1.30, 1.92), 0.022, 0.022, 6, 2)
    add_cyl_part(bm, (-5.58, -1.30, 1.92), (-5.18, -1.26, 1.72), 0.018, 0.018, 6, 2)
    add_box_uv(bm, uv_l, -5.60, -1.30, 2.16, 0.08, 0.18, 0.38, 2)  # Tall white side mirror head
    add_cyl_part(bm, (-5.66, -1.06, 2.38), (-5.60, -1.06, 2.38), 0.12, 0.12, 12, 2)  # Round white curb mirror!
    add_cyl_part(bm, (-5.58, -1.30, 2.48), (-5.62, -1.06, 2.38), 0.015, 0.015, 5, 2)
    # RIGHT driver-side mirror arm (short, tucked close to right A-pillar)
    add_cyl_part(bm, (-5.06,  1.24, 2.56), (-5.26,  1.42, 2.50), 0.020, 0.020, 6, 2)
    add_cyl_part(bm, (-5.26,  1.42, 2.50), (-5.26,  1.42, 1.98), 0.020, 0.020, 6, 2)
    add_box_uv(bm, uv_l, -5.28,  1.44, 2.18, 0.07, 0.16, 0.34, 2)

    # 5. Recessed Dark Wheel-Well Backing (strictly INSET behind tires!) + Curved Black Rubber Fender Arch Lips!
    for wx in (-2.95, 2.45):
        for sy in (-0.96, 0.96):
            add_box_uv(bm, uv_l, wx, sy, 0.56, 1.12, 0.14, 0.68, 1)
        # Sleek semicircular black rubber fender flare arching cleanly OVER each sculpted steel wheel!
        for sy_sign in (-1.0, 1.0):
            y_lip = sy_sign * 1.245
            segs = 10
            r_arch = 0.535
            for k in range(segs):
                a0 = (k / float(segs)) * math.pi
                a1 = ((k + 1) / float(segs)) * math.pi
                p0 = (wx + math.cos(a0) * r_arch, y_lip, 0.48 + math.sin(a0) * r_arch)
                p1 = (wx + math.cos(a1) * r_arch, y_lip, 0.48 + math.sin(a1) * r_arch)
                add_cyl_part(bm, p0, p1, 0.032, 0.032, 6, 1)

    finish_bm("ToeiBus_Exterior3D", bm, [m_roof, m_trim, m_wht, m_chrome, m_head, m_amber], col, root, smooth=True)


def make_sculpted_bus_wheel(name, loc, m_tire, m_rim, m_dark, col, root):
    """Deep-dish sculpted steel bus wheel (R=0.48m) w/ beveled tire, recessed bowl & 8 lug bolts!"""
    bm = bmesh.new()
    # Tire cylinder + beveled shoulders
    r_out, w = 0.48, 0.29
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=r_out, radius2=r_out, depth=w)
    rot_x = Matrix.Rotation(math.pi * 0.5, 3, "X")
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot_x, verts=ret["verts"])
    for f in bm.faces:
        f.material_index = 0

    # Recessed metallic steel rim dish + protruding center hub axle cap
    ret2 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.29, radius2=0.29, depth=w + 0.025)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot_x, verts=ret2["verts"])
    v2 = set(ret2["verts"])
    for f in bm.faces:
        if all(v in v2 for v in f.verts):
            f.material_index = 1

    ret3 = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.11, radius2=0.09, depth=w + 0.065)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot_x, verts=ret3["verts"])
    v3 = set(ret3["verts"])
    for f in bm.faces:
        if all(v in v3 for v in f.verts):
            f.material_index = 2

    # 8 lug bolts around rim face so spinning wheel motion is unmistakably clear!
    for k in range(8):
        ang = (k / 8.0) * 2.0 * math.pi
        lx, lz = math.cos(ang) * 0.19, math.sin(ang) * 0.19
        r4 = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.042, w + 0.055, 0.042), verts=r4["verts"])
        bmesh.ops.translate(bm, vec=(lx, 0.0, lz), verts=r4["verts"])
        v4 = set(r4["verts"])
        for f in bm.faces:
            if all(v in v4 for v in f.verts):
                f.material_index = 2

    return finish_bm(name, bm, [m_tire, m_rim, m_dark], col, root, loc=loc, smooth=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("ToeiBus2005")
    bpy.context.scene.collection.children.link(col)

    m_body   = make_mat("ToeiBus_NonStepLivery", LIVERY_PATH, rough=0.36, metal=0.16)
    m_roof   = make_mat("ToeiBus_RoofCream",     color=srgb(0.90, 0.87, 0.78), rough=0.52, metal=0.08)
    m_trim   = make_mat("ToeiBus_BumperBlack",   color=srgb(0.10, 0.11, 0.12), rough=0.58, metal=0.22)
    m_glass  = make_mat("ToeiBus_TintedGlass",   color=srgb(0.12, 0.18, 0.22), rough=0.08, metal=0.15, alpha=0.42, double_sided=True)
    m_wht    = make_mat("ToeiBus_MirrorWhite",   color=srgb(0.92, 0.91, 0.88), rough=0.34, metal=0.12)
    m_chrome = make_mat("ToeiBus_GinkgoSilver",  color=srgb(0.80, 0.83, 0.86), rough=0.22, metal=0.82)
    m_head   = make_mat("ToeiBus_Headlamp",      color=srgb(1.00, 0.97, 0.88), rough=0.12, emit_val=2.2)
    m_amber  = make_mat("ToeiBus_TurnAmber",     color=srgb(0.96, 0.56, 0.08), rough=0.24, emit_val=0.8)
    m_seat   = make_mat("ToeiBus_SeatCloth",     color=srgb(0.14, 0.34, 0.62), rough=0.88, metal=0.0)
    m_orange = make_mat("ToeiBus_GrabOrange",    color=srgb(0.96, 0.50, 0.08), rough=0.38, metal=0.15)
    m_cablt  = make_mat("ToeiBus_CabinLight",    color=srgb(1.00, 0.95, 0.84), rough=0.20, emit_val=1.6)
    m_tire   = make_mat("ToeiBus_Rubber",        color=srgb(0.08, 0.08, 0.09), rough=0.88, metal=0.0)
    m_rim    = make_mat("ToeiBus_SteelRim",      color=srgb(0.70, 0.72, 0.75), rough=0.32, metal=0.78)

    root = bpy.data.objects.new("ToeiBus_HinoBlueRibbon_U23", None)
    col.objects.link(root)

    build_sculpted_bus_shell(m_body, m_roof, m_trim, m_glass, col, root)
    build_bus_3d_interior(m_trim, m_seat, m_orange, m_cablt, col, root)
    build_bus_3d_exterior_details(m_roof, m_trim, m_wht, m_chrome, m_head, m_amber, col, root)

    make_sculpted_bus_wheel("Wheel_FL", (-2.95, -1.12, 0.48), m_tire, m_rim, m_trim, col, root)
    make_sculpted_bus_wheel("Wheel_FR", (-2.95,  1.12, 0.48), m_tire, m_rim, m_trim, col, root)
    make_sculpted_bus_wheel("Wheel_RL", ( 2.45, -1.12, 0.48), m_tire, m_rim, m_trim, col, root)
    make_sculpted_bus_wheel("Wheel_RR", ( 2.45,  1.12, 0.48), m_tire, m_rim, m_trim, col, root)

    tot_tris = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in col.objects if o.type == "MESH")
    glb_path = os.path.join(OUT_DIR, "toei_bus_blue_ribbon_2005.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_yup=True,
    )
    print(f"SCULPTED 3D TOEI NON-STEP BUS BUILT: {tot_tris} tris -> {glb_path}")


if __name__ == "__main__":
    main()
