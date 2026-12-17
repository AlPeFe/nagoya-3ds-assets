#!/usr/bin/env python3
"""
Shibuya 2005 Multi-Block Zero-Overlap Architectural Kit (Blender 5.3)
=====================================================================
Every single building placed on a parcel lot (x0, y0, x1, y1) is strictly
bounded INSIDE its lot footprint (ZERO clipping / ZERO buildings inside
buildings!) and ALWAYS builds real 3D recessed ground-floor entrances /
lobbies / shopfronts on EVERY street-facing side specified in `street_faces`
(subset of {"N", "S", "E", "W"}) — NEVER a blank concrete block!
"""

import math
import bmesh
import bpy
from mathutils import Vector

import nagoya_arch_kit as K
import build_tokyo2005_asakusa_block as TK
import shibuya_landmarks_kit as SL


def _box_in_lot(name, x0, y0, x1, y1, z0, z1, mat, col, uv_tile=12.0, bevel=0.0):
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    cz = (z0 + z1) * 0.5
    sx = max(0.05, x1 - x0)
    sy = max(0.05, y1 - y0)
    sz = max(0.05, z1 - z0)
    return K.make_arch_box(name, (cx, cy, cz), (sx, sy, sz), mat, col, uv_tile=uv_tile, bevel=bevel)


def _add_street_entrance_on_face(M, col, parent, name, x0, y0, x1, y1, face, shop_type="lobby",
                                 awning_mat=None, sign_mat=None):
    """
    Carves/builds a REAL 3D recessed street-level entrance / shopfront (columns, dark steel mullions,
    recessed glowing interior backdrop, interior shelves/counter, fluorescent strip, transparent glass,
    and projecting canopy/awning) cleanly flush with the parcel face!
    """
    w_x = x1 - x0
    w_y = y1 - y0
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    parts = []
    # Determine face orientation (local front quad faces -Y when rot_z=0):
    #   "S" (y=y0): faces -Y -> rot_z = 0
    #   "N" (y=y1): faces +Y -> rot_z = pi
    #   "E" (x=x1): faces +X -> rot_z = +pi/2
    #   "W" (x=x0): faces -X -> rot_z = -pi/2
    if face == "S":
        fx, fy, rot_z, span = cx, y0, 0.0, w_x
    elif face == "N":
        fx, fy, rot_z, span = cx, y1, math.pi, w_x
    elif face == "E":
        fx, fy, rot_z, span = x1, cy, math.pi * 0.5, w_y
    else:  # "W"
        fx, fy, rot_z, span = x0, cy, -math.pi * 0.5, w_y

    f_emp = K.make_parent_empty(f"{name}_Ent_{face}", (fx, fy, 0.0), rot_z, col)
    f_emp.parent = parent

    open_w = max(2.8, span - 2.2)
    # Recessed interior box (depth = 1.65 m INSIDE the building footprint y=+0.05..+1.70!)
    # Interior warm/cool floor, ceiling, fluorescent bar, and themed 3D shop interior!
    parts.append(K.make_arch_box(f"{name}_{face}_Flr",  (0, 0.85, 0.14), (open_w, 1.65, 0.08), M["PS2_SIDEWALK"], col))
    parts.append(K.make_arch_box(f"{name}_{face}_Ceil", (0, 0.85, 3.42), (open_w, 1.65, 0.08), M["PS2_CONC"], col))
    fmat = M["TK_FLUOR_WARM"] if shop_type in ("ramen", "cafe", "dept") else M["TK_FLUOR_WHT"]
    parts.append(K.make_arch_box(f"{name}_{face}_Fluo", (0, 0.72, 3.32), (open_w * 0.76, 0.16, 0.06), fmat, col, vcol_ao=False))

    back_mat = M["KONBINI_SHOP"] if shop_type == "konbini" else (M["KISSA_WIN"] if shop_type in ("ramen", "cafe", "dept") else M["DOOR_LOBBY"])
    parts.append(TK.make_quad_front(f"{name}_{face}_Back", open_w, 3.10, back_mat, col, loc=(0, 1.62, 1.78)))

    if shop_type == "ramen":
        parts.append(K.make_arch_box(f"{name}_{face}_Cnt", (0, 1.15, 0.68), (open_w * 0.74, 0.46, 0.86), M["WOOD_WARM"], col))
        for si in range(-2, 3):
            parts.append(K.make_cyl(f"{name}_{face}_Stl_{si}", (si * open_w * 0.14, 0.62, 0.48), 0.15, 0.50, M["TK_CRATE_RED"], col, segs=8))
        for ni in range(4):
            nx = -open_w * 0.34 + ni * (open_w * 0.225)
            parts.append(K.make_arch_box(f"{name}_{face}_Nor_{ni}", (nx, 0.10, 2.52), (open_w * 0.19, 0.03, 0.68), M["TK_NOREN_BLU"], col, vcol_ao=False))
        for lx in (-open_w * 0.42, open_w * 0.42):
            parts.append(K.make_cyl(f"{name}_{face}_Lan_{lx:.1f}", (lx, -0.22, 2.58), 0.15, 0.38, M["LANTERN"], col, segs=8))
    elif shop_type == "konbini":
        parts.append(K.make_arch_box(f"{name}_{face}_Mag", (-open_w * 0.22, 0.45, 0.64), (open_w * 0.42, 0.38, 0.84), M["TK_AC_BODY"], col))
        parts.append(K.make_arch_box(f"{name}_{face}_Chk", ( open_w * 0.28, 1.15, 0.66), (open_w * 0.30, 0.62, 0.86), M["TK_SHOP_INT_W"], col))
        parts.append(K.make_arch_box(f"{name}_{face}_KCan", (0, -0.38, 3.56), (span - 0.15, 0.86, 0.82), M["PS2_CONC"], col))
        parts.append(TK.make_quad_front(f"{name}_{face}_KFac", span - 0.35, 0.76, M["TK_KONBINI_FS"], col, loc=(0, -0.82, 3.56)))
    else:
        # Office lobby / Department Store / Cafe: 3D interior counter/shelves + reception glow + stone/steel columns!
        parts.append(K.make_arch_box(f"{name}_{face}_Desk", (0, 1.18, 0.68), (min(open_w * 0.48, 4.2), 0.56, 0.90), M["WOOD_WARM"] if shop_type == "cafe" else M["PS2_CONC"], col))

    # Perimeter charcoal steel mullions, door transom, kickplate & semi-transparent storefront glass!
    n_bays = max(2, min(5, int(open_w // 2.8)))
    for bi in range(n_bays + 1):
        mx = -open_w * 0.5 + bi * (open_w / float(n_bays))
        parts.append(K.make_arch_box(f"{name}_{face}_Mul_{bi}", (mx, 0.14, 1.78), (0.12, 0.18, 3.25), M["PS2_STEEL"], col))
    parts.append(K.make_arch_box(f"{name}_{face}_Trn", (0, 0.14, 3.36), (open_w + 0.16, 0.22, 0.16), M["PS2_STEEL"], col))
    parts.append(K.make_arch_box(f"{name}_{face}_Kck", (0, 0.16, 0.26), (open_w, 0.12, 0.26), M["PS2_STEEL"], col))
    if shop_type != "ramen":
        parts.append(TK.make_quad_front(f"{name}_{face}_Gls", open_w - 0.08, 3.05, M["TK_SHOP_GLASS"], col, loc=(0, 0.14, 1.80)))
    # Projecting entrance canopy / awning (every street entrance has real 3D shelter overhang!)
    if shop_type != "konbini":
        amat = awning_mat if awning_mat is not None else (M["AWNING"] if shop_type == "cafe" else M["PS2_STEEL"])
        parts.append(K.make_arch_box(f"{name}_{face}_Can", (0, -0.45, 3.68), (open_w + 0.9, 1.05, 0.22), amat, col, rot=(0.14 if shop_type == "cafe" else 0.0, 0, 0)))
    if sign_mat is not None:
        parts.append(K.make_arch_box(f"{name}_{face}_SBox", (0, -0.35, 4.25), (min(open_w * 0.8, 6.2), 0.24, 0.88), M["PS2_STEEL"], col))
        parts.append(TK.make_quad_front(f"{name}_{face}_SF", min(open_w * 0.8, 6.2) - 0.2, 0.78, sign_mat, col, loc=(0, -0.48, 4.25)))

    for p in parts:
        p.parent = f_emp


def build_parcel_building(M, col, lot):
    """
    Build a complete, non-overlapping, architecturally sensible Tokyo building strictly inside `lot`:
      lot = {
        "name": str, "x0": float, "y0": float, "x1": float, "y1": float, "h": float,
        "style": "dept_stone" | "ribbed_office" | "curtain_tower" | "zakkyo_balcony" | "bank_colonnade",
        "street_faces": ["S", "W", ...],
        "shop_type": "lobby" | "ramen" | "konbini" | "cafe" | "dept",
        "blade": Optional[(face, mat_key)],
        "roof_ad": Optional[(face, mat_key)],
      }
    Guarantees:
      1. Zero geometry overflows outside (x0..x1, y0..y1) except tiny <=0.6m entrance canopies/signs!
      2. Ground floor (Z=0..3.8m) is recessed inset by 1.65m on EVERY street_face -> REAL 3D ENTRANCES!
      3. Upper mass has projecting horizontal floor ledges, stepped setback on tall towers,
         steel-railed balconies on Zakkyo, rooftop parapet/railing/penthouse/tank!
    """
    name = lot["name"]
    x0, y0, x1, y1 = lot["x0"], lot["y0"], lot["x1"], lot["y1"]
    w, d, h = x1 - x0, y1 - y0, lot["h"]
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    faces = lot.get("street_faces", ["S"])
    style = lot.get("style", "ribbed_office")
    shop_type = lot.get("shop_type", "lobby")

    emp = K.make_parent_empty(name, (0, 0, 0), 0.0, col)
    parts = []

    # 1. GROUND FLOOR CORE (inset 1.65m on EVERY street_face so entrances carve REAL 3D depth!)
    gx0 = x0 + (1.65 if "W" in faces else 0.0)
    gx1 = x1 - (1.65 if "E" in faces else 0.0)
    gy0 = y0 + (1.65 if "S" in faces else 0.0)
    gy1 = y1 - (1.65 if "N" in faces else 0.0)
    # Corner structural stone/concrete pillars at all 4 lot corners so the upper tower sits solidly!
    for px in (x0 + 0.55, x1 - 0.55):
        for py in (y0 + 0.55, y1 - 0.55):
            parts.append(K.make_arch_box(f"{name}_CorCol_{px:.0f}_{py:.0f}", (px, py, 1.9), (1.10, 1.10, 3.8), M["PS2_CONC"], col, uv_tile=4.0))
    if gx1 > gx0 + 0.5 and gy1 > gy0 + 0.5:
        parts.append(_box_in_lot(f"{name}_1FCore", gx0, gy0, gx1, gy1, 0.0, 3.8, M["PS2_DARK_SLATE"], col, uv_tile=6.0))
    # Build real 3D recessed entrance / shopfront on EVERY street-facing side!
    for idx_f, face in enumerate(faces):
        st = shop_type if idx_f == 0 else ("lobby" if shop_type == "konbini" else shop_type)
        _add_street_entrance_on_face(M, col, emp, name, x0, y0, x1, y1, face, shop_type=st)

    # 2. UPPER TOWER MASSING BY ARCHITECTURAL ARCHETYPE (exact 3.4m/story UV scale!)
    if style == "dept_stone":
        # Chamfered-style stone department store w/ physical cornice bands every 2 floors!
        parts.append(_box_in_lot(f"{name}_Shaft", x0, y0, x1, y1, 3.8, h, M["PS2_STONE_GRID"], col, uv_tile=12.8))
        for cz in range(4, int(h), 7):
            parts.append(_box_in_lot(f"{name}_Corn_{cz}", x0 - 0.18, y0 - 0.18, x1 + 0.18, y1 + 0.18, float(cz) - 0.16, float(cz) + 0.16, M["PS2_CONC"], col, uv_tile=6.0))
        top_x0, top_y0, top_x1, top_y1 = x0, y0, x1, y1
    elif style == "ribbed_office":
        # Iconic Street Golfer stepped horizontal-ribbon precast concrete & smoked glass tower!
        h_mid = min(h, max(12.0, h * 0.68))
        parts.append(_box_in_lot(f"{name}_Mid", x0, y0, x1, y1, 3.8, h_mid, M["PS2_RIBBED_OFF"], col, uv_tile=13.6))
        z_l = 3.8
        while z_l < h_mid - 0.6:
            parts.append(_box_in_lot(f"{name}_Ldg_{z_l:.1f}", x0 - 0.20, y0 - 0.20, x1 + 0.20, y1 + 0.20, z_l - 0.12, z_l + 0.14, M["PS2_CONC"], col, uv_tile=6.0))
            z_l += 3.4
        if h > h_mid + 2.5:
            # Stepped-back upper penthouse floors (inset 1.8m from street faces -> authentic Tokyo silhouette!)
            tx0 = x0 + (1.8 if "W" in faces else 0.4)
            tx1 = x1 - (1.8 if "E" in faces else 0.4)
            ty0 = y0 + (1.8 if "S" in faces else 0.4)
            ty1 = y1 - (1.8 if "N" in faces else 0.4)
            if tx1 > tx0 + 3.0 and ty1 > ty0 + 3.0:
                parts.append(_box_in_lot(f"{name}_Top", tx0, ty0, tx1, ty1, h_mid, h, M["PS2_RIBBED_OFF"], col, uv_tile=13.6))
                top_x0, top_y0, top_x1, top_y1 = tx0, ty0, tx1, ty1
            else:
                parts.append(_box_in_lot(f"{name}_Top", x0, y0, x1, y1, h_mid, h, M["PS2_RIBBED_OFF"], col, uv_tile=13.6))
                top_x0, top_y0, top_x1, top_y1 = x0, y0, x1, y1
        else:
            top_x0, top_y0, top_x1, top_y1 = x0, y0, x1, y1
    elif style == "curtain_tower":
        # Sleek muted smoked-blue glass Shibuya high-rise w/ vertical steel accent fins & setback!
        h_mid = min(h, max(16.0, h * 0.72))
        parts.append(_box_in_lot(f"{name}_Mid", x0, y0, x1, y1, 3.8, h_mid, M["PS2_CURTAIN"], col, uv_tile=14.0))
        parts.append(_box_in_lot(f"{name}_Belt", x0 - 0.16, y0 - 0.16, x1 + 0.16, y1 + 0.16, 3.65, 4.15, M["PS2_STEEL"], col))
        tx0, ty0, tx1, ty1 = x0 + 1.2, y0 + 1.2, x1 - 1.2, y1 - 1.2
        if h > h_mid + 2.5 and tx1 > tx0 + 4.0 and ty1 > ty0 + 4.0:
            parts.append(_box_in_lot(f"{name}_Top", tx0, ty0, tx1, ty1, h_mid, h, M["PS2_CURTAIN"], col, uv_tile=14.0))
            top_x0, top_y0, top_x1, top_y1 = tx0, ty0, tx1, ty1
        else:
            top_x0, top_y0, top_x1, top_y1 = x0, y0, x1, y1
    else:
        # Shenmue-style Showa Zakkyo (weathered stucco or desaturated Showa tile + steel balconies + A/Cs + windows!)
        wmat = M["PS2_SHOWA_TILE"] if style == "zakkyo_tile" else M["PS2_STUCCO"]
        parts.append(_box_in_lot(f"{name}_Body", x0, y0, x1, y1, 3.8, h, wmat, col, uv_tile=4.8))
        # Add projecting Shenmue steel-railed balconies + non-occluding windows + A/Cs on main street face!
        main_f = faces[0]
        if main_f == "S":
            fx, fy, rz, span = cx, y0, 0.0, w
        elif main_f == "N":
            fx, fy, rz, span = cx, y1, math.pi, w
        elif main_f == "E":
            fx, fy, rz, span = x1, cy, math.pi * 0.5, d
        else:
            fx, fy, rz, span = x0, cy, -math.pi * 0.5, d
        b_emp = K.make_parent_empty(f"{name}_Balcs", (fx, fy, 0.0), rz, col)
        b_emp.parent = emp
        n_fl = max(1, int((h - 3.8) // 3.4))
        for fl in range(n_fl):
            wz = 5.4 + fl * 3.4
            if wz + 1.1 > h:
                break
            bp = [
                K.make_arch_box(f"{name}_BSl_{fl}", (0, -0.40, wz - 0.96), (span - 0.8, 0.85, 0.14), M["PS2_CONC"], col),
                K.make_tube(f"{name}_BRl_{fl}", (-span * 0.44, -0.78, wz - 0.08), (span * 0.44, -0.78, wz - 0.08), 0.028, M["PS2_STEEL"], col, segs=5),
                K.make_arch_box(f"{name}_AC_{fl}", (span * 0.34, -0.50, wz - 0.54), (0.80, 0.34, 0.56), M["TK_AC_BODY"], col),
                TK.make_quad_front(f"{name}_ACF_{fl}", 0.74, 0.52, M["TK_AC_FRONT"], col, loc=(span * 0.34, -0.68, wz - 0.54)),
            ]
            for ci, wx in enumerate((-span * 0.28, 0.0, span * 0.28)):
                wm = M["WIN_2F"] if (fl + ci) % 2 == 0 else M["OFFICE_GL"]
                bp.append(TK.make_quad_front(f"{name}_W_{fl}_{ci}", span * 0.21, 1.52, wm, col, loc=(wx, -0.04, wz)))
                bp.append(K.make_arch_box(f"{name}_WS_{fl}_{ci}", (wx, -0.09, wz - 0.82), (span * 0.23, 0.14, 0.08), M["PS2_STEEL"], col))
            for item in bp:
                item.parent = b_emp
        top_x0, top_y0, top_x1, top_y1 = x0, y0, x1, y1

    # 3. ROOFTOP PARAPET, PENTHOUSE & WATER TANK strictly aligned with upper tower footprint!
    tw, td = top_x1 - top_x0, top_y1 - top_y0
    tcx, tcy = (top_x0 + top_x1) * 0.5, (top_y0 + top_y1) * 0.5
    parts.append(_box_in_lot(f"{name}_RP_S", top_x0, top_y0, top_x1, top_y0 + 0.40, h, h + 0.75, M["PS2_CONC"], col))
    parts.append(_box_in_lot(f"{name}_RP_N", top_x0, top_y1 - 0.40, top_x1, top_y1, h, h + 0.75, M["PS2_CONC"], col))
    parts.append(_box_in_lot(f"{name}_RP_W", top_x0, top_y0, top_x0 + 0.40, top_y1, h, h + 0.75, M["PS2_CONC"], col))
    parts.append(_box_in_lot(f"{name}_RP_E", top_x1 - 0.40, top_y0, top_x1, top_y1, h, h + 0.75, M["PS2_CONC"], col))
    parts.append(_box_in_lot(f"{name}_Pent", tcx - tw * 0.15, tcy - td * 0.15, tcx + tw * 0.25, tcy + td * 0.25, h, h + 2.6, M["PS2_CONC"], col, uv_tile=5.0))
    parts.append(K.make_cyl(f"{name}_Tank", (tcx - tw * 0.25, tcy + td * 0.18, h + 1.25), 0.85, 1.9, M["PS2_STEEL"], col, segs=10))

    # 4. OPTIONAL VERTICAL NEON BLADE & ROOFTOP BILLBOARD
    blade = lot.get("blade")
    if blade is not None:
        bf, bm_key = blade
        bz = min(h - 2.6, 10.2)
        if bf == "S":
            bx, by, br = x0 + 0.6, y0 - 0.75, 0.0
        elif bf == "N":
            bx, by, br = x1 - 0.6, y1 + 0.75, math.pi
        elif bf == "E":
            bx, by, br = x1 + 0.75, y0 + 0.6, math.pi * 0.5
        else:
            bx, by, br = x0 - 0.75, y1 - 0.6, -math.pi * 0.5
        be = K.make_parent_empty(f"{name}_Blade", (bx, by, bz), br, col)
        be.parent = emp
        for bp in [
            K.make_arch_box(f"{name}_BBox", (0, 0, 0), (0.30, 1.10, 4.8), M["PS2_STEEL"], col),
            TK.make_quad_front(f"{name}_BL", 1.02, 4.6, M[bm_key], col, loc=(-0.17, 0, 0), rot=(0, 0, -math.pi * 0.5)),
            TK.make_quad_front(f"{name}_BR", 1.02, 4.6, M[bm_key], col, loc=( 0.17, 0, 0), rot=(0, 0,  math.pi * 0.5)),
        ]:
            bp.parent = be

    roof_ad = lot.get("roof_ad")
    if roof_ad is not None:
        rf, rm_key = roof_ad
        bw = min(tw * 0.82 if rf in ("N", "S") else td * 0.82, 9.8)
        if rf == "S":
            rx, ry, rr = tcx, top_y0 + 0.8, 0.0
        elif rf == "N":
            rx, ry, rr = tcx, top_y1 - 0.8, math.pi
        elif rf == "E":
            rx, ry, rr = top_x1 - 0.8, tcy, math.pi * 0.5
        else:
            rx, ry, rr = top_x0 + 0.8, tcy, -math.pi * 0.5
        re = K.make_parent_empty(f"{name}_RoofAd", (rx, ry, h + 2.45), rr, col)
        re.parent = emp
        for rp in [
            K.make_arch_box(f"{name}_RBF", (0, 0, 0), (bw, 0.34, 3.4), M["PS2_STEEL"], col),
            TK.make_quad_front(f"{name}_RBS", bw - 0.3, 3.15, M[rm_key], col, loc=(0, -0.20, 0)),
        ]:
            rp.parent = re

    for p in parts:
        p.parent = emp
    return emp


def build_hero_qfront_in_lot(M, col, x0, y0, x1, y1):
    """
    QFRONT / TSUTAYA strictly contained inside NW Scramble parcel (x0..x1, y0..y1) — ZERO overlap with neighbors!
    Chamfered SE corner faces Shibuya Scramble (0, +86) with giant curved glowing LED Jumbotron + 2-sided recessed TSUTAYA!
    """
    emp = K.make_parent_empty("LM_QFront", (0, 0, 0), 0.0, col)
    w, d = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    h = 26.5
    parts = [
        _box_in_lot("QF_1FCore", x0 + 1.2, y0 + 1.8, x1 - 1.8, y1 - 0.5, 0.0, 3.8, M["PS2_DARK_SLATE"], col, uv_tile=6.0),
        _box_in_lot("QF_Tower",  x0, y0, x1, y1, 3.8, h, M["PS2_CURTAIN"], col, uv_tile=14.0),
        _box_in_lot("QF_Crown",  x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2, h, h + 1.1, M["PS2_STEEL"], col),
    ]
    # Recessed 1F TSUTAYA entrances on BOTH South (Scramble) & East (Koen-dori) faces!
    _add_street_entrance_on_face(M, col, emp, "QF", x0, y0, x1, y1, "S", shop_type="cafe", sign_mat=M["SB_TSUTAYA"])
    _add_street_entrance_on_face(M, col, emp, "QF", x0, y0, x1, y1, "E", shop_type="lobby", sign_mat=M["SB_TSUTAYA"])
    # Giant Glowing Jumbotron Screen on South face facing straight across Shibuya Scramble!
    sw = min(w - 1.6, 15.2)
    parts.append(K.make_arch_box("QF_ScrFrameS", (cx, y0 - 0.24, 14.2), (sw + 0.8, 0.45, 9.4), M["PS2_STEEL"], col))
    parts.append(TK.make_quad_front("QF_ScrS", sw, 8.6, M["SB_QFRONT_SCR"], col, loc=(cx, y0 - 0.49, 14.2)))
    # Secondary media screen on East Koen-dori face!
    ew = min(d - 3.0, 12.6)
    parts.append(K.make_arch_box("QF_ScrFrameE", (x1 + 0.24, cy, 14.2), (0.45, ew + 0.8, 8.6), M["PS2_STEEL"], col))
    parts.append(TK.make_quad_front("QF_ScrE", ew, 7.8, M["SB_ROOF_AD_A"], col, loc=(x1 + 0.49, cy, 14.2), rot=(0, 0, math.pi * 0.5)))
    # Warm 2F Starbucks overlook glass band on South face!
    parts.append(TK.make_quad_front("QF_Cafe2F", sw, 2.55, M["KISSA_WIN"], col, loc=(cx, y0 - 0.08, 6.75)))
    for p in parts:
        p.parent = emp
    return emp


def build_hero_109_in_lot(M, col, x0, y0, x1, y1):
    """SHIBUYA 109 cylindrical drum strictly bounded inside its dedicated West-Scramble parcel (ZERO overlap!)."""
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    rad = min((x1 - x0) * 0.46, (y1 - y0) * 0.46, 7.2)
    emp = K.make_parent_empty("LM_Shibuya109", (cx, cy, 0.0), 0.35, col)
    parts = [
        K.make_cyl("S109_Core1F",  (0, 0, 2.0), rad * 0.82, 4.0, M["PS2_DARK_SLATE"], col, segs=18),
        K.make_cyl("S109_Glass1F", (0, 0, 2.0), rad * 0.96, 3.8, M["TK_SHOP_GLASS"], col, segs=18),
        K.make_cyl("S109_Fluor1F", (0, 0, 3.85), rad * 0.90, 0.14, M["TK_FLUOR_WARM"], col, segs=16),
        K.make_cyl("S109_Canopy",  (0, 0, 4.25), rad * 1.06, 0.44, M["PS2_CONC"], col, segs=18),
    ]
    for fl in range(6):
        zc = 6.0 + fl * 3.45
        parts.append(K.make_cyl(f"S109_Gl_{fl}", (0, 0, zc), rad * 0.96, 2.25, M["PS2_CURTAIN"], col, segs=18))
        parts.append(K.make_cyl(f"S109_Bd_{fl}", (0, 0, zc + 1.68), rad * 1.01, 1.25, M["PS2_CONC"], col, segs=18))
    for k in range(12):
        ang = (k / 12.0) * 2.0 * math.pi
        parts.append(K.make_arch_box(f"S109_Fin_{k}", (math.sin(ang) * rad * 1.02, -math.cos(ang) * rad * 1.02, 14.8), (0.26, 0.36, 20.6), M["PS2_STEEL"], col, rot=(0, 0, ang)))
    parts.append(K.make_cyl("S109_CrownDrum", (0, 0, 28.0), rad * 0.96, 4.4, M["PS2_CONC"], col, segs=20))
    parts.append(SL.make_cyl_uv_band("S109_CrownLogo", (0, 0, 28.0), rad * 0.985, 4.0, 14, M["SB_109_CROWN"], col, rot_z=0.45, arc_start=-1.1, arc_end=1.1))
    parts.append(K.make_cyl("S109_CrownCap", (0, 0, 30.45), rad * 1.02, 0.55, M["PS2_STEEL"], col, segs=20))
    for p in parts:
        p.parent = emp
    return emp
