#!/usr/bin/env python3
"""
Shibuya 2005 PS2 Street Golfer x Dreamcast Shenmue Architectural Kit (Blender 5.3)
==================================================================================
7 genuinely sculpted Blender architectural archetypes (ZERO plain flat boxes, ZERO
bright cartoon bricks/checkerboards):
  1. Chamfered-Corner Shibuya Department Store (45-deg beveled corner, stone colonnade
     arcade, projecting cornice ledges, rooftop railing & vertical corner banner)
  2. Stepped Horizontal-Ribbon Tokyo Office Tower (physical 0.28m projecting precast
     floor ledges at every story, upper terrace setback, recessed double-height lobby)
  3. Dense Shenmue-style Showa Zakkyo Building (stained stucco/tile, external black
     steel fire-escape stairs, steel-railed balconies, A/Cs + pipes, recessed 3D shop)
  4. Sculpted SHIBUYA 109 Cylindrical Drum Tower (weathered metal/stone bands, ribs,
     recessed curved 1F arcade, twin angled wings & crimson/white 109 crown)
  5. Sculpted QFRONT / TSUTAYA Media Landmark (dark muted curtain wall, giant curved
     glowing Jumbotron screen, 2F panoramic overlook & recessed 1F TSUTAYA)
  6. Center-Gai Neon Arch & Tightly Flanked Shibuya Commercial Block
  7. Heavily Weathered JR Yamanote Steel Viaduct + 3-Car E231 Train + Hachiko Aogaeru
"""

import math
import bmesh
import bpy
from mathutils import Vector

import nagoya_arch_kit as K
import build_tokyo2005_asakusa_block as TK


def make_cyl_uv_band(name, loc, radius, height, segs, mat, col, rot_z=0.0, arc_start=-math.pi * 0.45, arc_end=math.pi * 0.45):
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    hh = height * 0.5
    ring_b, ring_t = [], []
    for i in range(segs + 1):
        t = i / float(segs)
        ang = arc_start + t * (arc_end - arc_start)
        x = math.sin(ang) * radius
        y = -math.cos(ang) * radius
        ring_b.append(bm.verts.new((x, y, -hh)))
        ring_t.append(bm.verts.new((x, y,  hh)))
    for i in range(segs):
        f = bm.faces.new((ring_b[i], ring_b[i + 1], ring_t[i + 1], ring_t[i]))
        u0, u1 = i / float(segs), (i + 1) / float(segs)
        for lp, uv in zip(f.loops, [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)]):
            lp[uv_l].uv = uv
    return K.finish_mesh(name, bm, mat, col, loc=loc, rot=(0, 0, rot_z))


def make_chamfered_prism(name, loc, w, d, h, chamfer, mat, col, uv_scale=0.075):
    """
    True 6-sided chamfered Tokyo corner building mass (45-deg beveled front-left & front-right corners!)
    with clean box-projected UVs + baked top/bottom vertical AO vertex colors!
    Origin at bottom-center-front (Y spans 0..d, X spans -w/2..+w/2, Z spans 0..h).
    """
    hw = w * 0.5
    c = min(chamfer, hw * 0.45, d * 0.45)
    pts2d = [
        (-hw + c, 0.0),
        ( hw - c, 0.0),
        ( hw,     c),
        ( hw,     d),
        (-hw,     d),
        (-hw,     c),
    ]
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    cl = bm.loops.layers.color.new("Col")
    bot = [bm.verts.new((x, y, 0.0)) for x, y in pts2d]
    top = [bm.verts.new((x, y, h))   for x, y in pts2d]
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        seg_len = math.hypot(pts2d[j][0] - pts2d[i][0], pts2d[j][1] - pts2d[i][1])
        u1 = seg_len * uv_scale
        v1 = h * uv_scale
        for lp, (u, v), ao in zip(f.loops, [(0, 0), (u1, 0), (u1, v1), (0, v1)], [0.68, 0.68, 0.96, 0.96]):
            lp[uv_l].uv = (u, v)
            lp[cl] = (ao, ao, ao, 1.0)
    f_top = bm.faces.new(top)
    for lp in f_top.loops:
        lp[uv_l].uv = (lp.vert.co.x * uv_scale, lp.vert.co.y * uv_scale)
        lp[cl] = (0.92, 0.92, 0.92, 1.0)
    bm.faces.new(list(reversed(bot)))
    return K.finish_mesh(name, bm, mat, col, loc=loc)


def add_rooftop_clutter(M, col, parent, w, d, h, prefix, roof_ad_mat=None, y_start=0.0):
    """Authentic Tokyo PS2/Dreamcast rooftop: parapet, steel railing, penthouse, HVAC box, water tank & optional billboard!"""
    yc = y_start + d * 0.5
    parts = [
        K.make_arch_box(f"{prefix}_ParaF", (0, y_start + 0.22, h + 0.38), (w + 0.16, 0.44, 0.76), M["PS2_CONC"], col),
        K.make_arch_box(f"{prefix}_ParaB", (0, y_start + d - 0.22, h + 0.38), (w + 0.16, 0.44, 0.76), M["PS2_CONC"], col),
        K.make_arch_box(f"{prefix}_ParaL", (-w * 0.5 + 0.22, yc, h + 0.38), (0.44, d, 0.76), M["PS2_CONC"], col),
        K.make_arch_box(f"{prefix}_ParaR", ( w * 0.5 - 0.22, yc, h + 0.38), (0.44, d, 0.76), M["PS2_CONC"], col),
        K.make_arch_box(f"{prefix}_Pent",  (w * 0.20, y_start + d * 0.58, h + 1.45), (w * 0.34, d * 0.34, 2.9), M["PS2_CONC"], col, uv_tile=4.0),
        K.make_cyl(f"{prefix}_Tank", (-w * 0.24, y_start + d * 0.62, h + 1.35), 0.95, 2.1, M["PS2_STEEL"], col, segs=10),
        K.make_arch_box(f"{prefix}_HVAC", (-w * 0.24, y_start + d * 0.32, h + 0.65), (2.2, 1.4, 1.1), M["TK_AC_BODY"], col),
    ]
    parts.append(K.make_tube(f"{prefix}_RailF", (-w * 0.46, y_start + 0.22, h + 1.25), (w * 0.46, y_start + 0.22, h + 1.25), 0.032, M["PS2_STEEL"], col, segs=5))
    for rx in (-w * 0.44, -w * 0.15, w * 0.15, w * 0.44):
        parts.append(K.make_cyl(f"{prefix}_RPost_{rx:.1f}", (rx, y_start + 0.22, h + 1.00), 0.028, 0.60, M["PS2_STEEL"], col, segs=5))
    if roof_ad_mat is not None:
        bw = min(w * 0.78, 10.5)
        parts.append(K.make_arch_box(f"{prefix}_BBFr", (0, y_start + 1.15, h + 2.55), (bw, 0.38, 3.6), M["PS2_STEEL"], col))
        parts.append(TK.make_quad_front(f"{prefix}_BBFace", bw - 0.3, 3.35, roof_ad_mat, col, loc=(0, y_start + 0.92, h + 2.55)))
    for p in parts:
        p.parent = parent


# ---------------------------------------------------------------------------
# ARCHETYPE 1: CHAMFERED-CORNER SHIBUYA DEPARTMENT STORE (Street Golfer Left!)
# ---------------------------------------------------------------------------

def build_chamfered_dept_store(M, col, name, loc, w=17.0, d=14.0, h=22.0, rot_z=0.0, blade_mat=None, roof_ad_mat=None):
    """
    Iconic Shibuya chamfered-corner stone department store (directly inspired by Street Golfer sg_300.jpg):
      - 45-deg beveled corners + deep 2.2m recessed 1F granite colonnade arcade w/ lit windows
      - Physical projecting horizontal stone cornice ledges every 2 floors casting real shadows
      - Vertical hanging corner banner + rooftop steel railing & penthouse!
    """
    emp = K.make_parent_empty(name, loc, rot_z, col)
    parts = []
    # Upper chamfered stone grid tower (starts above 4.2m recessed colonnade!)
    parts.append(make_chamfered_prism(f"{name}_Upper", (0, 0, 4.2), w, d, h - 4.2, 3.2, M["PS2_STONE_GRID"], col, uv_scale=0.085))
    # Heavy projecting canopy ledge at Z = 4.2m + stepped horizontal stone cornice bands!
    parts.append(make_chamfered_prism(f"{name}_Canopy", (0, -0.35, 3.85), w + 0.75, d + 0.45, 0.52, 3.4, M["PS2_CONC"], col, uv_scale=0.14))
    for cz in range(10, int(h) - 1, 6):
        parts.append(make_chamfered_prism(f"{name}_Corn_{cz}", (0, -0.22, float(cz)), w + 0.48, d + 0.28, 0.34, 3.3, M["PS2_CONC"], col, uv_scale=0.14))
    # Recessed 1F Colonade Arcade (2.2m deep inset core + thick perimeter stone columns + transparent glass!)
    parts.append(make_chamfered_prism(f"{name}_Core1F", (0, 2.2, 0.0), w - 3.6, d - 2.2, 4.1, 2.2, M["PS2_DARK_SLATE"], col, uv_scale=0.12))
    parts.append(K.make_arch_box(f"{name}_ArcFloor", (0, 1.3, 0.12), (w - 1.2, 2.6, 0.14), M["PS2_SIDEWALK"], col))
    parts.append(K.make_arch_box(f"{name}_ArcFluor", (0, 1.15, 3.74), (w - 5.2, 0.22, 0.08), M["TK_FLUOR_WARM"], col, vcol_ao=False))
    for cx in (-w * 0.36, -w * 0.12, w * 0.12, w * 0.36):
        parts.append(K.make_arch_box(f"{name}_Col_{cx:.1f}", (cx, 0.32, 2.0), (0.68, 0.68, 4.0), M["PS2_CONC"], col, bevel=0.03))
    parts.append(TK.make_quad_front(f"{name}_ArcGlass", w - 4.4, 3.4, M["TK_SHOP_GLASS"], col, loc=(0, 1.65, 1.95)))
    parts.append(TK.make_quad_front(f"{name}_ArcBack",  w - 4.4, 3.4, M["KISSA_WIN"],     col, loc=(0, 2.15, 1.95)))
    if blade_mat is not None:
        bx = w * 0.5 - 0.8
        parts.append(K.make_arch_box(f"{name}_BBox", (bx, 0.2, h * 0.56), (0.32, 1.25, 6.2), M["PS2_STEEL"], col))
        parts.append(TK.make_quad_front(f"{name}_BF", 1.18, 6.0, blade_mat, col, loc=(bx - 0.18, 0.2, h * 0.56), rot=(0, 0, -math.pi * 0.5)))
        parts.append(TK.make_quad_front(f"{name}_BB", 1.18, 6.0, blade_mat, col, loc=(bx + 0.18, 0.2, h * 0.56), rot=(0, 0,  math.pi * 0.5)))
    for p in parts:
        p.parent = emp
    add_rooftop_clutter(M, col, emp, w - 2.0, d, h, name, roof_ad_mat=roof_ad_mat)
    return emp


# ---------------------------------------------------------------------------
# ARCHETYPE 2: STEPPED HORIZONTAL-RIBBON TOKYO OFFICE (Street Golfer Right!)
# ---------------------------------------------------------------------------

def build_ribbed_office_tower(M, col, name, loc, w=16.0, d=12.0, h=26.0, flip_south=False,
                              wall_mat_key="PS2_RIBBED_OFF", blade_mat=None, roof_ad_mat=None):
    """
    Iconic Shibuya horizontal precast concrete + smoked-glass ribbon tower (Street Golfer sg_300.jpg right row!):
      - Physical 0.28m projecting floor-slab concrete ledges at EVERY story!
      - Stepped upper setback above 65% height (breaks boring rectangular box silhouette!)
      - Deep 2.1m recessed 1F commercial lobby / retail showcase w/ dark charcoal steel mullions!
    """
    rot_z = math.pi if flip_south else 0.0
    emp = K.make_parent_empty(name, loc, rot_z, col)
    parts = []
    h_main = h * 0.68
    h_top = h - h_main
    # Lower recessed 1F U-shell (Z = 0..3.8m)
    open_w = w - 2.6
    parts.append(K.make_arch_box(f"{name}_1FB", (0, 2.2 + (d - 2.2) * 0.5, 1.9), (w, d - 2.2, 3.8), M["PS2_CONC"], col, uv_tile=2.5))
    parts.append(K.make_arch_box(f"{name}_1FL", (-w * 0.5 + 0.65, 1.1, 1.9), (1.3, 2.2, 3.8), M["PS2_CONC"], col, uv_tile=2.2))
    parts.append(K.make_arch_box(f"{name}_1FR", ( w * 0.5 - 0.65, 1.1, 1.9), (1.3, 2.2, 3.8), M["PS2_CONC"], col, uv_tile=2.2))
    parts.append(K.make_arch_box(f"{name}_Flr", (0, 1.1, 0.16), (open_w + 0.2, 2.2, 0.08), M["PS2_SIDEWALK"], col))
    parts.append(K.make_arch_box(f"{name}_Fluor", (0, 1.1, 3.55), (open_w * 0.78, 0.18, 0.06), M["TK_FLUOR_WHT"], col, vcol_ao=False))
    parts.append(TK.make_quad_front(f"{name}_1FBack", open_w, 3.3, M["DOOR_LOBBY"], col, loc=(0, 2.12, 1.85)))
    for mx in (-open_w * 0.48, -open_w * 0.16, open_w * 0.16, open_w * 0.48):
        parts.append(K.make_arch_box(f"{name}_Mull_{mx:.1f}", (mx, 0.12, 1.88), (0.11, 0.16, 3.45), M["PS2_STEEL"], col))
    parts.append(TK.make_quad_front(f"{name}_Glass1F", open_w, 3.4, M["TK_SHOP_GLASS"], col, loc=(0, 0.12, 1.88)))
    # Mid tower mass (Z = 3.8 .. h_main) w/ REAL physical projecting spandrel ledges at every floor!
    parts.append(K.make_arch_box(f"{name}_Mid", (0, d * 0.5, 3.8 + (h_main - 3.8) * 0.5), (w, d, h_main - 3.8), M[wall_mat_key], col, uv_tile=13.6))
    z_l = 3.8
    while z_l < h_main - 0.5:
        parts.append(K.make_arch_box(f"{name}_Ledge_{z_l:.1f}", (0, -0.16, z_l), (w + 0.32, 0.42, 0.26), M["PS2_CONC"], col))
        z_l += 3.4
    # Upper stepped-back tower block (recessed 2.2m from street edge!)
    parts.append(K.make_arch_box(f"{name}_Top", (0, 2.2 + (d - 2.2) * 0.5, h_main + h_top * 0.5), (w - 1.2, d - 2.2, h_top), M[wall_mat_key], col, uv_tile=13.6))
    parts.append(K.make_arch_box(f"{name}_SetPara", (0, 0.22, h_main + 0.52), (w + 0.18, 0.40, 1.04), M["PS2_CONC"], col))
    if blade_mat is not None:
        bx = -w * 0.5 + 0.5
        bz = min(h_main - 2.5, 11.0)
        parts.append(K.make_arch_box(f"{name}_BBox", (bx, -0.78, bz), (0.30, 1.15, 5.2), M["PS2_STEEL"], col))
        parts.append(TK.make_quad_front(f"{name}_BL", 1.08, 5.0, blade_mat, col, loc=(bx - 0.17, -0.78, bz), rot=(0, 0, -math.pi * 0.5)))
        parts.append(TK.make_quad_front(f"{name}_BR", 1.08, 5.0, blade_mat, col, loc=(bx + 0.17, -0.78, bz), rot=(0, 0,  math.pi * 0.5)))
    for p in parts:
        p.parent = emp
    add_rooftop_clutter(M, col, emp, w - 1.4, d - 2.2, h, name, roof_ad_mat=roof_ad_mat, y_start=2.2)
    return emp


# ---------------------------------------------------------------------------
# ARCHETYPE 3: SHENMUE-STYLE SHOWA ZAKKYO (Balconies, Fire Escape, 3D Shop!)
# ---------------------------------------------------------------------------

def build_showa_zakkyo_shenmue(M, col, name, loc, w=13.5, d=10.5, h=14.2, shop_type="ramen",
                               wall_mat_key="PS2_STUCCO", blade_mat=None, flip_south=False):
    """
    Gritty Shenmue x Tokyo Bus Guide 2 Showa commercial building:
      - Heavily weathered stucco or desaturated brown-grey Showa tile
      - Recessed 2.1m 3D ground-floor shop (ramen counter+noren, konbini+magazines, or cafe!)
      - Projecting concrete balconies w/ dark steel railings (sh_510.jpg DNA!) + stacked A/Cs + drain pipes
      - External black steel zig-zag fire-escape stairs on front-side corner + utility meter box!
    """
    rot_z = math.pi if flip_south else 0.0
    emp = K.make_parent_empty(name, loc, rot_z, col)
    parts = []
    open_w = w - 2.4
    # U-shaped 1F shell + upper body
    parts.append(K.make_arch_box(f"{name}_Upper", (0, d * 0.5, 3.6 + (h - 3.6) * 0.5), (w, d, h - 3.6), M[wall_mat_key], col, uv_tile=2.8))
    parts.append(K.make_arch_box(f"{name}_1FB",   (0, 2.1 + (d - 2.1) * 0.5, 1.8), (w, d - 2.1, 3.6), M[wall_mat_key], col, uv_tile=2.6))
    parts.append(K.make_arch_box(f"{name}_1FL",   (-w * 0.5 + 0.60, 1.05, 1.8), (1.20, 2.1, 3.6), M[wall_mat_key], col, uv_tile=2.4))
    parts.append(K.make_arch_box(f"{name}_1FR",   ( w * 0.5 - 0.60, 1.05, 1.8), (1.20, 2.1, 3.6), M[wall_mat_key], col, uv_tile=2.4))
    parts.append(K.make_arch_box(f"{name}_Flr",   (0, 1.05, 0.16), (open_w + 0.2, 2.1, 0.08), M["PS2_SIDEWALK"], col))
    parts.append(K.make_arch_box(f"{name}_Ceil",  (0, 1.05, 3.35), (open_w + 0.2, 2.1, 0.08), M["PS2_CONC"], col))
    fmat = M["TK_FLUOR_WARM"] if shop_type in ("ramen", "cafe") else M["TK_FLUOR_WHT"]
    parts.append(K.make_arch_box(f"{name}_Fluor", (0, 1.05, 3.24), (open_w * 0.78, 0.16, 0.06), fmat, col, vcol_ao=False))

    if shop_type == "ramen":
        parts.append(TK.make_quad_front(f"{name}_Back", open_w, 2.95, M["KISSA_WIN"], col, loc=(0, 2.02, 1.72)))
        parts.append(K.make_arch_box(f"{name}_Counter", (0, 1.42, 0.68), (open_w * 0.76, 0.52, 0.90), M["WOOD_WARM"], col))
        for si in range(-2, 3):
            parts.append(K.make_cyl(f"{name}_Stool_{si}", (si * open_w * 0.14, 0.84, 0.48), 0.16, 0.52, M["TK_CRATE_RED"], col, segs=8))
        for ni in range(4):
            nx = -open_w * 0.34 + ni * (open_w * 0.225)
            parts.append(K.make_arch_box(f"{name}_Noren_{ni}", (nx, 0.06, 2.45), (open_w * 0.19, 0.03, 0.72), M["TK_NOREN_BLU"], col, vcol_ao=False))
        for lx in (-open_w * 0.42, open_w * 0.42):
            parts.append(K.make_cyl(f"{name}_Lant_{lx:.1f}", (lx, -0.25, 2.55), 0.16, 0.42, M["LANTERN"], col, segs=10))
        parts.append(K.make_arch_box(f"{name}_Awning", (0, -0.52, 3.38), (w - 0.4, 1.15, 0.12), M["PS2_STEEL"], col, rot=(0.22, 0, 0)))
    elif shop_type == "konbini":
        parts.append(TK.make_quad_front(f"{name}_Back", open_w, 2.95, M["KONBINI_SHOP"], col, loc=(0, 2.02, 1.72)))
        parts.append(K.make_arch_box(f"{name}_MagStand", (-open_w * 0.22, 0.52, 0.64), (open_w * 0.44, 0.42, 0.84), M["TK_AC_BODY"], col))
        parts.append(K.make_arch_box(f"{name}_Checkout", ( open_w * 0.28, 1.38, 0.68), (open_w * 0.32, 0.72, 0.88), M["TK_SHOP_INT_W"], col))
        parts.append(K.make_arch_box(f"{name}_Canopy", (0, -0.42, 3.45), (w, 0.92, 0.86), M["PS2_CONC"], col))
        parts.append(TK.make_quad_front(f"{name}_Fascia", w - 0.2, 0.80, M["TK_KONBINI_FS"], col, loc=(0, -0.90, 3.45)))
        parts.append(TK.make_quad_front(f"{name}_Glass", open_w, 2.95, M["TK_SHOP_GLASS"], col, loc=(0, 0.08, 1.72)))
    else:
        parts.append(TK.make_quad_front(f"{name}_Back", open_w, 2.95, M["KISSA_WIN"], col, loc=(0, 2.02, 1.72)))
        for sx in (-open_w * 0.25, open_w * 0.25):
            parts.append(K.make_arch_box(f"{name}_Shelf_{sx:.1f}", (sx, 1.32, 0.96), (open_w * 0.32, 0.48, 1.45), M["WOOD_WARM"], col))
        for mx in (-open_w * 0.48, -open_w * 0.16, open_w * 0.16, open_w * 0.48):
            parts.append(K.make_arch_box(f"{name}_Mull_{mx:.1f}", (mx, 0.08, 1.72), (0.09, 0.14, 3.05), M["PS2_STEEL"], col))
        parts.append(TK.make_quad_front(f"{name}_Glass", open_w, 2.95, M["TK_SHOP_GLASS"], col, loc=(0, 0.08, 1.72)))
        parts.append(K.make_arch_box(f"{name}_Awning", (0, -0.48, 3.38), (open_w + 0.6, 1.02, 0.14), M["AWNING"], col, rot=(0.24, 0, 0)))

    # Projecting 2F..top Shenmue balconies w/ dark steel railings, recessed windows, stacked A/Cs & vertical drainpipe!
    n_fl = max(1, int((h - 3.6) // 3.4))
    for fl in range(n_fl):
        wz = 5.3 + fl * 3.4
        if wz + 1.1 > h:
            break
        parts.append(K.make_arch_box(f"{name}_Balc_{fl}", (0, -0.45, wz - 0.96), (w - 0.6, 0.95, 0.16), M["PS2_CONC"], col))
        # Steel balcony rail + vertical balusters
        parts.append(K.make_tube(f"{name}_BRail_{fl}", (-w * 0.46, -0.88, wz - 0.06), (w * 0.46, -0.88, wz - 0.06), 0.028, M["PS2_STEEL"], col, segs=5))
        for bi in range(6):
            bx = -w * 0.44 + bi * (w * 0.88 / 5.0)
            parts.append(K.make_cyl(f"{name}_BPost_{fl}_{bi}", (bx, -0.88, wz - 0.50), 0.022, 0.88, M["PS2_STEEL"], col, segs=5))
        # Non-occluding windows behind balcony
        for ci, wx in enumerate((-w * 0.28, 0.0, w * 0.28)):
            wmat = M["WIN_2F"] if (fl + ci) % 2 == 0 else M["OFFICE_GL"]
            parts.append(TK.make_quad_front(f"{name}_W_{fl}_{ci}", w * 0.22, 1.56, wmat, col, loc=(wx, -0.04, wz)))
            parts.append(K.make_arch_box(f"{name}_WSill_{fl}_{ci}", (wx, -0.10, wz - 0.84), (w * 0.24, 0.16, 0.09), M["PS2_STEEL"], col))
        # Stacked weathered A/C outdoor unit on right balcony end!
        parts.append(K.make_arch_box(f"{name}_AC_{fl}", (w * 0.36, -0.58, wz - 0.56), (0.82, 0.34, 0.58), M["TK_AC_BODY"], col))
        parts.append(TK.make_quad_front(f"{name}_ACF_{fl}", 0.78, 0.54, M["TK_AC_FRONT"], col, loc=(w * 0.36, -0.76, wz - 0.56)))
    # Vertical weathered drainpipe + Shenmue street-level utility box & blue plastic trash bin!
    parts.append(K.make_tube(f"{name}_Pipe", (w * 0.46, -0.08, 0.15), (w * 0.46, -0.08, h - 0.2), 0.055, M["PS2_STEEL"], col, segs=6))
    parts.append(K.make_arch_box(f"{name}_MeterBox", (-w * 0.45, -0.14, 1.45), (0.42, 0.22, 0.58), M["TK_AC_BODY"], col))
    parts.append(K.make_cyl(f"{name}_TrashBin", (-w * 0.44, -0.42, 0.46), 0.22, 0.64, M["TK_CRATE_BLU"], col, segs=10))

    if blade_mat is not None:
        bx = -w * 0.5 + 0.45
        bz = min(h - 2.6, 8.8)
        parts.append(K.make_arch_box(f"{name}_BBox", (bx, -0.92, bz), (0.28, 1.05, 4.4), M["PS2_STEEL"], col))
        parts.append(TK.make_quad_front(f"{name}_BL", 0.98, 4.25, blade_mat, col, loc=(bx - 0.16, -0.92, bz), rot=(0, 0, -math.pi * 0.5)))
        parts.append(TK.make_quad_front(f"{name}_BR", 0.98, 4.25, blade_mat, col, loc=(bx + 0.16, -0.92, bz), rot=(0, 0,  math.pi * 0.5)))
    for p in parts:
        p.parent = emp
    add_rooftop_clutter(M, col, emp, w - 0.4, d, h, name)
    return emp


# ---------------------------------------------------------------------------
# ARCHETYPES 4-7: SHIBUYA 109, QFRONT, CENTER-GAI, HACHIKO, JR YAMANOTE, SHUTO
# ---------------------------------------------------------------------------

def build_shibuya_109_tower(M, col, loc, rot_z=0.0):
    emp = K.make_parent_empty("LM_Shibuya109", loc, rot_z, col)
    parts = [
        K.make_cyl("S109_Core1F", (0, 0, 2.2), 6.2, 4.4, M["PS2_DARK_SLATE"], col, segs=18),
        K.make_cyl("S109_Glass1F", (0, 0, 2.2), 7.25, 4.1, M["TK_SHOP_GLASS"], col, segs=18),
        K.make_cyl("S109_Canopy", (0, 0, 4.55), 8.2, 0.48, M["PS2_CONC"], col, segs=18),
        K.make_cyl("S109_Fluor1F", (0, 0, 4.18), 6.9, 0.14, M["TK_FLUOR_WARM"], col, segs=16),
    ]
    for fl in range(6):
        zc = 6.4 + fl * 3.45
        parts.append(K.make_cyl(f"S109_Glass_{fl}", (0, 0, zc), 7.22, 2.25, M["PS2_CURTAIN"], col, segs=18))
        parts.append(K.make_cyl(f"S109_Band_{fl}",  (0, 0, zc + 1.68), 7.52, 1.25, M["PS2_CONC"], col, segs=18))
    for k in range(12):
        ang = (k / 12.0) * 2.0 * math.pi
        parts.append(K.make_arch_box(f"S109_Fin_{k}", (math.sin(ang) * 7.56, -math.cos(ang) * 7.56, 15.2), (0.28, 0.38, 21.0), M["PS2_STEEL"], col, rot=(0, 0, ang)))
    parts.append(K.make_cyl("S109_CrownDrum", (0, 0, 28.4), 7.15, 4.4, M["PS2_CONC"], col, segs=20))
    parts.append(make_cyl_uv_band("S109_CrownLogo", (0, 0, 28.4), 7.28, 4.1, 14, M["SB_109_CROWN"], col, rot_z=0.52, arc_start=-0.95, arc_end=0.95))
    parts.append(K.make_cyl("S109_CrownCap", (0, 0, 30.85), 7.45, 0.55, M["PS2_STEEL"], col, segs=20))
    parts.append(K.make_arch_box("S109_WingL", (-8.8, 6.2, 13.5), (10.5, 11.0, 27.0), M["PS2_RIBBED_OFF"], col, rot=(0, 0,  0.34), uv_tile=13.6))
    parts.append(K.make_arch_box("S109_WingR", ( 8.8, 6.2, 13.5), (10.5, 11.0, 27.0), M["PS2_STONE_GRID"], col, rot=(0, 0, -0.34), uv_tile=12.0))
    for p in parts:
        p.parent = emp
    return emp


def build_qfront_building(M, col, loc, rot_z=0.0):
    emp = K.make_parent_empty("LM_QFront", loc, rot_z, col)
    parts = [
        K.make_arch_box("QF_UpperBody", (0, 5.2, 14.8), (19.6, 11.2, 22.4), M["PS2_CURTAIN"], col, uv_tile=14.0),
        K.make_arch_box("QF_BaseBack",  (0, 7.6, 1.9),  (19.6, 6.4,  3.8),  M["PS2_DARK_SLATE"], col, uv_tile=2.4),
        K.make_arch_box("QF_BaseL",     (-8.4, 2.2, 1.9), (2.8, 4.4, 3.8),  M["PS2_DARK_SLATE"], col),
        K.make_arch_box("QF_BaseR",     ( 8.4, 2.2, 1.9), (2.8, 4.4, 3.8),  M["PS2_DARK_SLATE"], col),
        K.make_arch_box("QF_IntFloor",  (0, 2.2, 0.22), (14.2, 4.4, 0.10), M["PS2_SIDEWALK"], col),
        K.make_arch_box("QF_IntCeil",   (0, 2.2, 3.68), (14.2, 4.4, 0.10), M["PS2_CONC"], col),
    ]
    for ly in (0.9, 2.2, 3.4):
        parts.append(K.make_arch_box(f"QF_Fluor_{ly:.1f}", (0, ly, 3.56), (12.2, 0.18, 0.06), M["TK_FLUOR_WHT"], col, vcol_ao=False))
    for rx in (-4.8, -1.8, 1.2, 4.2):
        parts.append(K.make_arch_box(f"QF_BookRack_{rx:.1f}", (rx, 2.6, 1.15), (1.8, 0.65, 1.65), M["WOOD_WARM"], col))
    for mx in (-6.8, -3.4, 0.0, 3.4, 6.8):
        parts.append(K.make_arch_box(f"QF_Mull_{mx:.1f}", (mx, -0.05, 1.9), (0.14, 0.18, 3.6), M["PS2_STEEL"], col))
    parts.append(TK.make_quad_front("QF_Glass1F", 14.0, 3.5, M["TK_SHOP_GLASS"], col, loc=(0, -0.05, 1.9)))
    parts.append(K.make_arch_box("QF_TsutayaBox", (0, -0.42, 4.25), (17.2, 0.72, 1.38), M["PS2_STEEL"], col))
    parts.append(TK.make_quad_front("QF_TsutayaSign", 16.8, 1.28, M["SB_TSUTAYA"], col, loc=(0, -0.80, 4.25)))
    parts.append(TK.make_quad_front("QF_Cafe2F", 15.6, 2.65, M["KISSA_WIN"], col, loc=(0, -0.44, 6.65)))
    parts.append(K.make_arch_box("QF_CafeMullTop", (0, -0.52, 8.05), (16.4, 0.35, 0.24), M["PS2_STEEL"], col))
    parts.append(K.make_arch_box("QF_ScreenFrame", (0, -0.25, 13.8), (15.8, 0.55, 9.6), M["PS2_STEEL"], col, bevel=0.05))
    parts.append(make_cyl_uv_band("QF_Jumbotron", (0, 25.4, 13.8), 26.55, 8.9, 14, M["SB_QFRONT_SCR"], col, arc_start=-0.275, arc_end=0.275))
    parts.append(K.make_arch_box("QF_CrownFrame", (0, 5.2, 26.6), (20.2, 11.8, 1.15), M["PS2_STEEL"], col))
    parts.append(K.make_arch_box("QF_RoofSign", (0, -0.45, 22.8), (14.8, 0.55, 3.8), M["PS2_STEEL"], col))
    parts.append(TK.make_quad_front("QF_RoofAd", 14.4, 3.55, M["SB_ROOF_AD_A"], col, loc=(0, -0.75, 22.8)))
    for p in parts:
        p.parent = emp
    return emp


def build_center_gai_arch_and_tower(M, col, loc, rot_z=0.0):
    emp = K.make_parent_empty("LM_CenterGai", loc, rot_z, col)
    parts = []
    for sx in (-4.3, 4.3):
        parts.append(K.make_cyl(f"CG_Pillar_{sx:.1f}", (sx, 0, 3.4), 0.22, 6.8, M["PS2_STEEL"], col, segs=10))
        parts.append(K.make_cyl(f"CG_Base_{sx:.1f}",   (sx, 0, 0.45), 0.34, 0.90, M["PS2_CONC"], col, segs=10))
    parts.append(K.make_arch_box("CG_ArchBox", (0, 0, 6.25), (9.2, 0.55, 1.65), M["PS2_STEEL"], col, bevel=0.03))
    parts.append(TK.make_quad_front("CG_ArchSignF", 8.8, 1.52, M["SB_CENTERGAI"], col, loc=(0, -0.29, 6.25)))
    parts.append(TK.make_quad_front("CG_ArchSignB", 8.8, 1.52, M["SB_CENTERGAI"], col, loc=(0,  0.29, 6.25), flip=True))
    # Sculpted weathered Shibuya towers flanking Center-Gai w/ projecting floor ledges & vertical neon blades!
    parts.append(K.make_arch_box("CG_TowerL", (-9.4, 4.2, 10.5), (9.6, 10.4, 21.0), M["PS2_SHOWA_TILE"], col, uv_tile=4.5))
    parts.append(K.make_arch_box("CG_TowerR", ( 9.4, 4.2, 12.2), (9.6, 10.4, 24.4), M["PS2_STONE_GRID"], col, uv_tile=12.0))
    for lz in (4.2, 11.0, 17.8):
        parts.append(K.make_arch_box(f"CG_LedgeL_{lz:.0f}", (-9.4, -1.18, lz), (9.9, 0.38, 0.24), M["PS2_CONC"], col))
        parts.append(K.make_arch_box(f"CG_LedgeR_{lz:.0f}", ( 9.4, -1.18, lz), (9.9, 0.38, 0.24), M["PS2_CONC"], col))
    for bname, bx, bz, bmat in [("Karaoke", -4.7, 11.2, M["SB_KARAOKE"]), ("Disc", 4.7, 13.0, M["SB_DISC"]), ("Camera", -14.1, 12.5, M["SB_CAMERA"])]:
        parts.append(K.make_arch_box(f"CG_BladeBox_{bname}", (bx, -1.5, bz), (0.34, 1.25, 5.4), M["PS2_STEEL"], col))
        parts.append(TK.make_quad_front(f"CG_BladeF_{bname}", 1.18, 5.2, bmat, col, loc=(bx - 0.19, -1.5, bz), rot=(0, 0, -math.pi * 0.5)))
        parts.append(TK.make_quad_front(f"CG_BladeB_{bname}", 1.18, 5.2, bmat, col, loc=(bx + 0.19, -1.5, bz), rot=(0, 0,  math.pi * 0.5)))
    for fl in range(2, 6):
        wz = 2.2 + fl * 3.4
        parts.append(TK.make_quad_front(f"CG_WinL_{fl}", 5.4, 1.65, M["OFFICE_GL"] if fl % 2 == 0 else M["WIN_2F"], col, loc=(-9.4, -1.04, wz)))
    for p in parts:
        p.parent = emp
    return emp


def build_hachiko_plaza_and_aogaeru(M, col, loc):
    emp = K.make_parent_empty("LM_HachikoPlaza", loc, 0.0, col)
    parts = [K.make_arch_box("HP_Deck", (0, 0, 0.14), (24.0, 14.0, 0.28), M["PS2_SIDEWALK"], col, uv_tile=2.6)]
    hx, hy = -5.8, 3.6
    parts.append(K.make_arch_box("HP_HachiBase1", (hx, hy, 0.42), (1.85, 1.85, 0.28), M["PS2_CONC"], col, bevel=0.02))
    parts.append(K.make_arch_box("HP_HachiBase2", (hx, hy, 1.18), (0.95, 0.95, 1.24), M["PS2_CONC"], col, bevel=0.02))
    parts.append(K.make_arch_box("HP_HachiBody", (hx, hy, 2.15), (0.42, 0.62, 0.72), M["BRONZE"], col, bevel=0.06))
    parts.append(K.make_arch_box("HP_HachiHead", (hx, hy + 0.18, 2.66), (0.34, 0.36, 0.34), M["BRONZE"], col, bevel=0.06))
    for ex in (-0.11, 0.11):
        parts.append(K.make_cyl(f"HP_HachiEar_{ex:.2f}", (hx + ex, hy + 0.20, 2.90), 0.055, 0.14, M["BRONZE"], col, segs=6, r2=0.01))
    ax, ay, arot = 3.2, -1.2, 0.18
    a_emp = K.make_parent_empty("HP_Aogaeru5000", (ax, ay, 0.28), arot, col)
    a_emp.parent = emp
    ap = [
        K.make_arch_box("AG_Rails", (0, 0, 0.08), (11.6, 1.65, 0.16), M["PS2_STEEL"], col),
        K.make_arch_box("AG_Bogie1", (-3.2, 0, 0.42), (2.2, 1.8, 0.56), M["PS2_STEEL"], col),
        K.make_arch_box("AG_Bogie2", ( 3.2, 0, 0.42), (2.2, 1.8, 0.56), M["PS2_STEEL"], col),
        K.make_arch_box("AG_Body",   (0, 0, 1.98), (11.2, 2.65, 2.55), M["TK_TOEI_GRN"], col, bevel=0.14),
        TK.make_quad_front("AG_SideF", 10.6, 2.32, M["SB_AOGAERU"], col, loc=(0, -1.35, 1.98)),
        TK.make_quad_front("AG_SideB", 10.6, 2.32, M["SB_AOGAERU"], col, loc=(0,  1.35, 1.98), flip=True),
        TK.make_quad_front("AG_FrontWinL", 0.92, 0.98, M["OFFICE_GL"], col, loc=(-5.63, -0.56, 2.30), rot=(0, 0, -math.pi * 0.5)),
        TK.make_quad_front("AG_FrontWinR", 0.92, 0.98, M["OFFICE_GL"], col, loc=(-5.63,  0.56, 2.30), rot=(0, 0, -math.pi * 0.5)),
        K.make_arch_box("AG_Roof",   (0, 0, 3.36), (10.8, 2.35, 0.28), M["PS2_CONC"], col, bevel=0.08),
        K.make_cyl("AG_Headlamp", (-5.65, 0, 3.22), 0.16, 0.26, M["LANTERN"], col, segs=12, rot=(0, math.pi * 0.5, 0)),
    ]
    for p in ap:
        p.parent = a_emp
    for p in parts:
        p.parent = emp
    return emp


def build_jr_yamanote_viaduct_and_train(M, col, x_center, z_base=0.0):
    emp = K.make_parent_empty("LM_JRYamanoteViaduct", (x_center, 0.0, z_base), 0.0, col)
    parts = []
    for gx in (-5.4, 0.0, 5.4):
        parts.append(K.make_arch_box(f"JR_Girder_{gx:.1f}", (gx, 0.0, 6.45), (0.85, 38.0, 1.85), M["PS2_STEEL"], col, bevel=0.04))
    parts.append(K.make_arch_box("JR_TrackDeck", (0.0, 0.0, 6.20), (11.8, 52.0, 0.85), M["PS2_STEEL"], col))
    for sy in (-13.6, 13.6):
        parts.append(K.make_arch_box(f"JR_Abut_{sy:.1f}", (0.0, sy, 3.10), (12.2, 4.2, 6.2), M["PS2_CONC"], col, uv_tile=2.2))
    for py in (-12.0, 0.0, 12.0):
        parts.append(K.make_arch_box(f"JR_CatColL_{py:.0f}", (-5.6, py, 9.8), (0.32, 0.32, 5.6), M["PS2_STEEL"], col))
        parts.append(K.make_arch_box(f"JR_CatColR_{py:.0f}", ( 5.6, py, 9.8), (0.32, 0.32, 5.6), M["PS2_STEEL"], col))
        parts.append(K.make_arch_box(f"JR_CatBeam_{py:.0f}", ( 0.0, py, 12.4), (11.8, 0.36, 0.42), M["PS2_STEEL"], col))
    for uy in (-7.2, 0.0, 7.2):
        parts.append(K.make_arch_box(f"JR_UnderLight_{uy:.1f}", (0.0, uy, 5.72), (8.5, 0.24, 0.08), M["TK_FLUOR_WHT"], col, vcol_ao=False))
    for ci, cy in enumerate((-15.0, 0.0, 15.0)):
        parts.append(K.make_arch_box(f"JR_CarBody_{ci}", (-2.3, cy, 8.55), (2.92, 14.2, 3.05), M["SILVER_ALU"], col, bevel=0.10))
        parts.append(TK.make_quad_front(f"JR_CarSideW_{ci}", 13.8, 2.72, M["SB_YAMANOTE"], col, loc=(-3.78, cy, 8.55), rot=(0, 0, -math.pi * 0.5)))
        parts.append(TK.make_quad_front(f"JR_CarSideE_{ci}", 13.8, 2.72, M["SB_YAMANOTE"], col, loc=(-0.82, cy, 8.55), rot=(0, 0,  math.pi * 0.5)))
        parts.append(K.make_arch_box(f"JR_CarAC_{ci}", (-2.3, cy, 10.22), (1.75, 4.2, 0.32), M["TK_AC_BODY"], col))
    for p in parts:
        p.parent = emp
    return emp


def build_shuto_expressway_viaduct(M, col, x_center, z_base):
    emp = K.make_parent_empty("LM_ShutoExpwy3", (x_center, 0.0, z_base), 0.0, col)
    parts = [
        K.make_arch_box("SH_Deck",  (0, 0, 10.4), (15.5, 96.0, 1.45), M["PS2_CONC"], col, uv_tile=4.0),
        K.make_arch_box("SH_WallW", (-7.45, 0, 11.75), (0.55, 96.0, 1.35), M["PS2_CONC"], col, uv_tile=4.0),
        K.make_arch_box("SH_WallE", ( 7.45, 0, 11.75), (0.55, 96.0, 1.35), M["PS2_CONC"], col, uv_tile=4.0),
    ]
    for py in (-24.0, -11.8, 11.8, 24.0):
        parts.append(K.make_arch_box(f"SH_Pier_{py:.1f}", (0, py, 5.0), (2.4, 2.4, 10.2), M["PS2_CONC"], col, bevel=0.06))
        parts.append(K.make_arch_box(f"SH_Cap_{py:.1f}",  (0, py, 9.4), (12.8, 2.6, 1.2), M["PS2_CONC"], col, bevel=0.06))
    for p in parts:
        p.parent = emp
    return emp
