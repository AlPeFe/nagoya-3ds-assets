#!/usr/bin/env python3
"""
Rig Nagoya City Bus (NS-355) With 4 Individually Centered Spinning Wheel Meshes
===============================================================================
Cleanly separates the 4 circular wheels (Wheel_FL, Wheel_FR, Wheel_RL, Wheel_RR)
from assets/bus_nagoya_ns355/nagoya_bus_3ds_512.glb (preserving 100% identical UVs,
512x512 diffuse & emissive textures, scale, and -X forward convention!) with each
wheel's local origin placed at its exact geometric axle center so Godot 4 spins all
4 bus wheels smoothly with zero wobble!
"""

import math
import os
import bmesh
import bpy
from mathutils import Vector

REPO = "/home/polaper/.t3/scratch/2026-12-12-crea-un-low-poly-3d-a9f016b4/nagoya-3ds-assets"
BUS_GLB = os.path.join(REPO, "assets", "bus_nagoya_ns355", "nagoya_bus_3ds_512.glb")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=BUS_GLB)

# If already split into wheels, re-join first so the script is 100% idempotent!
existing_wheels = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("Wheel_")]
bus_obj = next((o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("NagoyaBus")), None)
if bus_obj is None:
    raise RuntimeError("Could not find NagoyaBus mesh in GLB!")

if existing_wheels:
    bpy.ops.object.select_all(action="DESELECT")
    bus_obj.select_set(True)
    for w in existing_wheels:
        w.select_set(True)
    bpy.context.view_layer.objects.active = bus_obj
    bpy.ops.object.join()

# Exact measured wheel cylinder specs for NagoyaBus_3DS (front -X, rear +X, radius ~0.492m)
WHEEL_SPECS = [
    ("Wheel_FL", -2.763, -1.178, 0.4915, -1.35, -0.70),
    ("Wheel_FR", -2.763,  1.079, 0.4915,  0.60,  1.26),
    ("Wheel_RL",  2.611, -1.028, 0.4915, -1.35, -0.70),
    ("Wheel_RR",  2.611,  0.928, 0.4915,  0.60,  1.26),
]

src_mesh = bus_obj.data
src_mats = list(src_mesh.materials)
bm_full = bmesh.new()
bm_full.from_mesh(src_mesh)
bm_full.faces.ensure_lookup_table()
uv_src = bm_full.loops.layers.uv.active

wheel_face_sets = {}
all_wheel_faces = set()
for wname, cx, cy, cz, y0, y1 in WHEEL_SPECS:
    wfs = []
    for f in bm_full.faces:
        if all((y0 <= v.co.y <= y1) and (math.hypot(v.co.x - cx, v.co.z - cz) <= 0.56) for v in f.verts):
            wfs.append(f)
            all_wheel_faces.add(f)
    wheel_face_sets[wname] = (wfs, cx, cy, cz)
    print(f"Bus {wname}: isolated {len(wfs)} faces")


def build_submesh_from_faces(name, faces, origin_offset):
    bm_out = bmesh.new()
    uv_dst = bm_out.loops.layers.uv.verify()
    vmap = {}
    for f in faces:
        nvs = []
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = bm_out.verts.new(v.co - origin_offset)
            nvs.append(vmap[v.index])
        try:
            nf = bm_out.faces.new(nvs)
            nf.smooth = f.smooth
            nf.material_index = f.material_index
            if uv_src is not None:
                for lp_s, lp_d in zip(f.loops, nf.loops):
                    lp_d[uv_dst].uv = lp_s[uv_src].uv.copy()
        except ValueError:
            pass
    me = bpy.data.meshes.new(name + "_Mesh")
    bm_out.to_mesh(me)
    bm_out.free()
    for m in src_mats:
        me.materials.append(m)
    return me


# 1. Rebuild body mesh without wheel faces
body_faces = [f for f in bm_full.faces if f not in all_wheel_faces]
body_mesh = build_submesh_from_faces("NagoyaBus_3DS_Body", body_faces, Vector((0, 0, 0)))
bus_obj.data = body_mesh
bus_obj.name = "NagoyaBus_3DS"

# 2. Create 4 wheel child objects centered at their exact measured geometric wheel centers!
col = bpy.context.scene.collection
for wname, (wfs, cx, cy, cz) in wheel_face_sets.items():
    xs = [v.co.x for f in wfs for v in f.verts]
    ys = [v.co.y for f in wfs for v in f.verts]
    zs = [v.co.z for f in wfs for v in f.verts]
    exact_center = Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5))
    w_mesh = build_submesh_from_faces(wname, wfs, exact_center)
    w_obj = bpy.data.objects.new(wname, w_mesh)
    col.objects.link(w_obj)
    w_obj.parent = bus_obj
    w_obj.location = exact_center
    print(f"  Created {wname} at {exact_center} (r={(max(zs)-min(zs))*0.5:.3f}m)")

bm_full.free()

# Re-export updated GLB preserving embedded textures & exact materials!
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=BUS_GLB, export_format="GLB", export_apply=False)
print(f"EXPORTED RIGGED SPINNING-WHEEL BUS -> {BUS_GLB} ({os.path.getsize(BUS_GLB)/1024:.1f} KB)")
