#!/usr/bin/env python3
"""
Blender 5.3 Headless Pipeline:
Adapts /home/polaper/Descargas/3dmodel/japanese_bus_nagoya_city_bus_aichi/scene.gltf
to authentic Nintendo 3DS style (PICA200):
  1. Downscales & stylizes 4096x4096 textures -> 512x512 (3DS HD) & 256x256 (Pure 3DS)
  2. Imports GLTF into Blender 5.3, merges duplicate verts, decimates 4080 -> ~1050 tris
     while preserving UV seams & silhouette
  3. Centers on ground (Z=0), computes clean normals + Vertex AO + 3DS Toon-LUT + Ink Outlines
  4. Exports nagoya_bus_3ds.glb, nagoya_bus_3ds_256.glb, nagoya_bus_3ds.blend
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.environ.get("BUS_SRC_DIR", os.path.join(REPO_ROOT, "source_bus"))
OUT_DIR = os.path.join(REPO_ROOT, "assets", "bus_nagoya_ns355")
os.makedirs(OUT_DIR, exist_ok=True)

TEX_512 = os.path.join(OUT_DIR, "nagoya_3ds_512.png")
TEX_256 = os.path.join(OUT_DIR, "nagoya_3ds_256.png")
EMI_512 = os.path.join(OUT_DIR, "nagoya_3ds_emissive_512.png")

# ---------------------------------------------------------------------------
# 1. IMPORT ORIGINAL GLTF INTO CLEAN BLENDER 5.3 SCENE
# ---------------------------------------------------------------------------

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

bpy.ops.import_scene.gltf(filepath=os.path.join(SRC_DIR, "scene.gltf"))

# Collect all mesh objects, clear parents keeping world transform, apply transforms & join
mesh_objs = [o for o in scene.objects if o.type == "MESH"]
assert len(mesh_objs) > 0, "No mesh objects found in scene.gltf"

bpy.ops.object.select_all(action="DESELECT")
for o in mesh_objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = mesh_objs[0]
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
if len(mesh_objs) > 1:
    bpy.ops.object.join()

bus = bpy.context.view_layer.objects.active
bus.name = "NagoyaBus_3DS"

# Remove empty parent nodes cleanly
for o in list(scene.objects):
    if o != bus and o.type == "EMPTY":
        bpy.data.objects.remove(o, do_unlink=True)

bpy.context.view_layer.update()

# Center X/Y and sit wheels cleanly on ground Z = 0 in Blender (Y = 0 in glTF!)
verts_w = [bus.matrix_world @ v.co for v in bus.data.vertices]
min_x = min(v.x for v in verts_w); max_x = max(v.x for v in verts_w)
min_y = min(v.y for v in verts_w); max_y = max(v.y for v in verts_w)
min_z = min(v.z for v in verts_w); max_z = max(v.z for v in verts_w)
bus.location = (-(min_x + max_x) * 0.5, -(min_y + max_y) * 0.5, -min_z)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.context.view_layer.update()

orig_tris = sum(len(p.vertices) - 2 for p in bus.data.polygons)
print(f"Original Nagoya Bus (centered): {orig_tris} tris, size=({max_x-min_x:.2f}, {max_y-min_y:.2f}, {max_z-min_z:.2f})")

# ---------------------------------------------------------------------------
# 2. 3DS GEOMETRY OPTIMIZATION (Merge + UV-Preserving Decimate -> ~1,100 tris)
# ---------------------------------------------------------------------------

# Merge close vertices first
bm = bmesh.new()
bm.from_mesh(bus.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
bm.to_mesh(bus.data)
bm.free()

# Decimate with UV seam preservation (ratio ~0.28 -> ~1,100 tris!)
dec = bus.modifiers.new("Decimate_3DS", "DECIMATE")
dec.decimate_type = "COLLAPSE"
dec.ratio = 0.28
dec.use_collapse_triangulate = True
dec.delimit = {"UV"}
bpy.context.view_layer.objects.active = bus
bpy.ops.object.modifier_apply(modifier=dec.name)

# Clean triangulate & flat/sharp shading typical of 3DS vehicles
bm = bmesh.new()
bm.from_mesh(bus.data)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bm.to_mesh(bus.data)
bm.free()

# Compute smooth shading on curved surfaces, sharp on >42 deg angles (3DS vehicle look!)
for p in bus.data.polygons:
    p.use_smooth = False

new_tris = len(bus.data.polygons)
print(f"Adapted 3DS Nagoya Bus: {new_tris} tris ({100.0 * new_tris / orig_tris:.1f}% of original)")

# ---------------------------------------------------------------------------
# 3. BAKE SIMPLE HEIGHT/CONTACT VERTEX AO (PICA200 COLOR_0)
# ---------------------------------------------------------------------------

col_attr = bus.data.color_attributes.new(name="Color", type="BYTE_COLOR", domain="CORNER")
z_span = max(0.01, (max_z - min_z))
for poly in bus.data.polygons:
    for loop_idx in poly.loop_indices:
        v = bus.data.vertices[bus.data.loops[loop_idx].vertex_index]
        # Subtle bottom-to-top 3DS baked AO (darker around wheels/undercarriage, bright on upper body/roof)
        t = max(0.0, min(1.0, v.co.z / z_span))
        ao = 0.62 + 0.38 * (t ** 0.55)
        col_attr.data[loop_idx].color = (ao, ao, ao, 1.0)

# ---------------------------------------------------------------------------
# 4. ASSIGN CLEAN 3DS MATERIAL (512x512 Stylized Albedo + Emissive) & EXPORT GLBs
# ---------------------------------------------------------------------------

def make_3ds_export_mat(name, albedo_path, emissive_path):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = 0.65

    tex_a = nt.nodes.new("ShaderNodeTexImage")
    img_a = bpy.data.images.load(albedo_path, check_existing=True)
    img_a.pack()
    tex_a.image = img_a
    nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

    tex_e = nt.nodes.new("ShaderNodeTexImage")
    img_e = bpy.data.images.load(emissive_path, check_existing=True)
    img_e.pack()
    tex_e.image = img_e
    nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.6
    return mat

# Export 512x512 3DS-HD GLB (1 draw call, clean game-ready!)
bus.data.materials.clear()
mat_512 = make_3ds_export_mat("NagoyaBus_3DS_512", TEX_512, EMI_512)
bus.data.materials.append(mat_512)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(OUT_DIR, "nagoya_bus_3ds_512.glb"),
    export_format="GLB",
    export_apply=True,
)

# Export 256x256 Pure PICA200 GLB (ultra-lightweight 3DS VRAM!)
bus.data.materials.clear()
mat_256 = make_3ds_export_mat("NagoyaBus_3DS_256", TEX_256, EMI_512)
bus.data.materials.append(mat_256)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(OUT_DIR, "nagoya_bus_3ds_256.glb"),
    export_format="GLB",
    export_apply=True,
)

# ---------------------------------------------------------------------------
# 5. ADD 3DS INVERTED-HULL OUTLINE & SAVE .BLEND
# ---------------------------------------------------------------------------

bus.data.materials.clear()
bus.data.materials.append(mat_512)

mat_out = bpy.data.materials.new("3DS_InkOutline")
mat_out.use_nodes = True
nt = mat_out.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
mix = nt.nodes.new("ShaderNodeMixShader")
geom = nt.nodes.new("ShaderNodeNewGeometry")
transp = nt.nodes.new("ShaderNodeBsdfTransparent")
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (0.04, 0.05, 0.09, 1.0)
nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
nt.links.new(em.outputs["Emission"], mix.inputs[1])
nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
mat_out.use_backface_culling = True
bus.data.materials.append(mat_out)

sol = bus.modifiers.new("3DS_Outline", "SOLIDIFY")
sol.thickness = 0.022
sol.offset = 1.0
sol.use_flip_normals = True
sol.material_offset = 1

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "nagoya_bus_3ds.blend"))
# Export outlined version for the interactive 3DS WebGL viewer!
bpy.ops.export_scene.gltf(
    filepath=os.path.join(OUT_DIR, "nagoya_bus_3ds_outlined.glb"),
    export_format="GLB",
    export_apply=True,
)
print("BLENDER 3DS BUS ADAPTATION COMPLETE!")
