#!/usr/bin/env python3
"""
Render 2 Serious, Grounded Japanese Urban Lighting previews of Sakae-machi Main Street
with the Nagoya Bus & our 3 characters at the bus stop:
  1. render_main_street_serious_afternoon.png (Low raking sun, long shadows, muted filmic AgX palette)
  2. render_main_street_serious_night.png     (Moody urban night, sodium streetlamps, shop spill & bus headlights)
"""

import bpy
import math
import os
from mathutils import Vector

REPO_ROOT  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STREET_GLB = os.path.join(REPO_ROOT, "assets", "scene_pokemon_main_street", "scene_pokemon_main_street.glb")
ADULT_GLB  = os.path.join(REPO_ROOT, "assets", "npc_nagoya_adult_psx3ds", "npc_nagoya_adult_psx3ds.glb")
WOMAN_GLB  = os.path.join(REPO_ROOT, "assets", "npc_nagoya_woman_psx3ds", "npc_nagoya_woman_psx3ds.glb")
DRIVER_GLB = os.path.join(REPO_ROOT, "assets", "npc_nagoya_driver_psx3ds", "npc_nagoya_driver_psx3ds.glb")
RENDER_DIR = os.path.join(REPO_ROOT, "renders")

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

bpy.ops.import_scene.gltf(filepath=STREET_GLB)

# Place our 3 PSX/3DS characters right at the bus stop (matching Godot placement!)
for path, loc, rz in [
    (ADULT_GLB,  (-5.65, 4.55, 0.18), math.radians(-24)),
    (WOMAN_GLB,  (-4.65, 4.35, 0.18), math.radians(-18)),
    (DRIVER_GLB, (-3.55, 4.35, 0.18), math.radians(-26)),
]:
    if os.path.exists(path):
        before = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        for o in sc.objects:
            if o not in before and o.parent is None:
                o.location = loc
                o.rotation_mode = "XYZ"
                o.rotation_euler = (0, 0, rz)
sc.frame_set(1)

# Make imported SM3DS_InkOutline materials backface-culled & shadow-free in Cycles!
for m in bpy.data.materials:
    if "InkOutline" in m.name and m.use_nodes:
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        lp = nt.nodes.new("ShaderNodeLightPath")
        sub = nt.nodes.new("ShaderNodeMath")
        sub.operation = "SUBTRACT"
        sub.inputs[0].default_value = 1.0
        nt.links.new(geom.outputs["Backfacing"], sub.inputs[1])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(sub.outputs["Value"], mul.inputs[0])
        nt.links.new(lp.outputs["Is Camera Ray"], mul.inputs[1])
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        ink = nt.nodes.new("ShaderNodeEmission")
        ink.inputs["Color"].default_value = (0.04, 0.032, 0.052, 1.0)
        ink.inputs["Strength"].default_value = 1.0
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
        nt.links.new(ink.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

# Subtle desaturation & atmospheric realism on world sky
w = bpy.data.worlds.new("SeriousSky")
sc.world = w
w.use_nodes = True
wt = w.node_tree
bg = wt.nodes.get("Background")
tc = wt.nodes.new("ShaderNodeTexCoord")
sep = wt.nodes.new("ShaderNodeSeparateXYZ")
rmp = wt.nodes.new("ShaderNodeValToRGB")
wt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
wt.links.new(sep.outputs["Z"], rmp.inputs["Fac"])
wt.links.new(rmp.outputs["Color"], bg.inputs["Color"])

# Sun Light
sd = bpy.data.lights.new("SunSerious", type="SUN")
sd.angle = math.radians(1.6)  # crisp grounded architectural shadows
so = bpy.data.objects.new("SunSerious", sd)
sc.collection.objects.link(so)

# Sodium-vapor Streetlamps (West + Central + Curved East Districts!)
lamps = []
for i, (lx, ly) in enumerate([
    (-56.0, 4.15), (-34.0, 4.15), (-19.2, 4.15), (-8.6, 4.15), (-2.2, 4.15),
    (6.4, 4.15), (15.0, 4.15), (32.5, 4.2), (46.2, 5.2), (59.5, 7.8), (74.2, 12.2),
    (-2.4, -4.15), (9.8, -4.15),
]):
    ld = bpy.data.lights.new(f"Lamp_{i}", type="POINT")
    ld.color = (1.0, 0.74, 0.40)
    ld.shadow_soft_size = 0.32
    lo = bpy.data.objects.new(f"Lamp_{i}", ld)
    lo.location = (lx, ly, 3.15)
    sc.collection.objects.link(lo)
    lamps.append(ld)

# Warm Shop Spill Lights (All 3 Districts!)
spills = []
for i, (sx, sy, col) in enumerate([
    (-50.2,  6.5, (0.90, 0.96, 1.0)),
    (-47.6, -6.0, (1.0,  0.34, 0.26)),
    (-23.4,  5.8, (0.82, 0.94, 1.0)),
    ( -5.0,  6.2, (1.0,  0.72, 0.34)),
    (  2.0,  6.2, (1.0,  0.74, 0.38)),
    ( 10.2,  6.1, (1.0,  0.50, 0.26)),
    ( 39.2,  6.6, (1.0,  0.76, 0.42)),
    ( 52.0,  8.2, (1.0,  0.72, 0.36)),
]):
    ld = bpy.data.lights.new(f"Spill_{i}", type="POINT")
    ld.color = col
    ld.shadow_soft_size = 0.55
    lo = bpy.data.objects.new(f"Spill_{i}", ld)
    lo.location = (sx, sy, 1.85)
    sc.collection.objects.link(lo)
    spills.append(ld)

# Bus Headlights (SpotLights sweeping down the asphalt!)
headlights = []
for dy in (-0.72, 0.72):
    hd = bpy.data.lights.new(f"BusHead_{dy}", type="SPOT")
    hd.color = (1.0, 0.94, 0.78)
    hd.spot_size = math.radians(48)
    hd.spot_blend = 0.45
    hd.shadow_soft_size = 0.12
    ho = bpy.data.objects.new(f"BusHead_{dy}", hd)
    ho.location = (-3.75, 1.65 + dy, 0.85)
    ho.rotation_euler = (Vector((-15.0, 1.65 + dy, 0.0)) - ho.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(ho)
    headlights.append(hd)


def set_mat_emissions(win_e, shop_e, lamp_e, chochin_e, bus_e, road_rough):
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if not bsdf:
            continue
        n = m.name
        if "Town_Arch_Atlas" in n:
            bsdf.inputs["Roughness"].default_value = road_rough
        elif "Town_Arch_Windows" in n:
            bsdf.inputs["Emission Strength"].default_value = win_e
        elif "Town_Shops_Glow" in n:
            bsdf.inputs["Emission Strength"].default_value = shop_e
        elif "Town_Lantern_Glow" in n:
            bsdf.inputs["Emission Strength"].default_value = lamp_e
        elif "Town_Chochin_Glow" in n:
            bsdf.inputs["Emission Strength"].default_value = chochin_e
        elif "NagoyaBus" in n:
            bsdf.inputs["Emission Strength"].default_value = bus_e


# Dramatic 3/4 Avenue Camera showing bus, 3 characters, long shadows & distant Sakae Tower
cd = bpy.data.cameras.new("CamSerious")
cd.lens = 32.0
co = bpy.data.objects.new("CamSerious", cd)
co.location = Vector((-16.2, -13.5, 9.6))
co.rotation_euler = (Vector((3.2, 4.4, 2.2)) - co.location).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(co)
sc.camera = co

# Filmic AgX + Subtle Color Grading (grounded serious Japanese film tone)
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 44
sc.cycles.use_denoising = True
sc.render.resolution_x = 1280
sc.render.resolution_y = 720
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - High Contrast"
except Exception:
    pass

# --- RENDER 1: Serious Late Afternoon (Neutral sunlit whites + cool sky-blue shadow fill!) ---
rmp.color_ramp.elements[0].position, rmp.color_ramp.elements[0].color = 0.0, (0.68, 0.72, 0.76, 1.0)
rmp.color_ramp.elements[1].position, rmp.color_ramp.elements[1].color = 0.45, (0.18, 0.36, 0.64, 1.0)
bg.inputs["Strength"].default_value = 0.68
sd.energy = 3.6
sd.color = (1.0, 0.94, 0.86)
so.rotation_euler = (math.radians(64), math.radians(8), math.radians(-40))
for l in lamps: l.energy = 20.0
for s in spills: s.energy = 28.0
for h in headlights: h.energy = 70.0
set_mat_emissions(0.28, 0.36, 0.40, 0.58, 0.85, 0.82)
sc.view_settings.exposure = -0.10
sc.render.filepath = os.path.join(RENDER_DIR, "render_main_street_serious_afternoon.png")
bpy.ops.render.render(write_still=True)

# --- RENDER 1B: Close-up Bus Stop Shot showing all 3 PSX/3DS characters next to Nagoya Bus! ---
co.location = Vector((-7.1, 0.3, 1.95))
co.rotation_euler = (Vector((-4.3, 4.2, 1.18)) - co.location).to_track_quat("-Z", "Y").to_euler()
cd.lens = 44.0
sc.render.filepath = os.path.join(RENDER_DIR, "render_bus_driver_street.png")
bpy.ops.render.render(write_still=True)

# --- RENDER 1C: Shoulder-Height Walkable Street Shot ("Compose in Motion" -> Foregnd Eave + Bike + 3 NPCs + Bus + Cables + Curve + Tower!) ---
co.location = Vector((-12.2, 2.05, 1.66))
co.rotation_euler = (Vector((2.2, 4.35, 1.85)) - co.location).to_track_quat("-Z", "Y").to_euler()
cd.lens = 35.0
sc.render.filepath = os.path.join(RENDER_DIR, "render_sakae_street_level_walk.png")
bpy.ops.render.render(write_still=True)

# --- RENDER 1D: NEW East Gentle Curve Boulevard Shot (Mansion + Tea Shop + Keitora Truck + Canal + Cables + Sakae Tower!) ---
co.location = Vector((23.0, -5.8, 3.85))
co.rotation_euler = (Vector((66.0, 7.6, 3.2)) - co.location).to_track_quat("-Z", "Y").to_euler()
cd.lens = 34.0
sc.render.filepath = os.path.join(RENDER_DIR, "render_sakae_east_curve.png")
bpy.ops.render.render(write_still=True)

# --- RENDER 1E: NEW West District Fumikiri Crossing, Coin Laundry, Ikkodate + Scooter, Koban & Inari Shrine! ---
co.location = Vector((-71.5, -2.8, 3.25))
co.rotation_euler = (Vector((-46.5, 1.8, 2.0)) - co.location).to_track_quat("-Z", "Y").to_euler()
cd.lens = 32.0
sc.render.filepath = os.path.join(RENDER_DIR, "render_sakae_west_fumikiri.png")
bpy.ops.render.render(write_still=True)

# Restore dramatic 3/4 avenue camera for Night render
co.location = Vector((-16.2, -13.5, 9.6))
co.rotation_euler = (Vector((3.2, 4.4, 2.2)) - co.location).to_track_quat("-Z", "Y").to_euler()
cd.lens = 32.0

# --- RENDER 2: Moody Urban Night (Sodium streetlamps, glowing shops & sweeping bus headlights!) ---
rmp.color_ramp.elements[0].position, rmp.color_ramp.elements[0].color = 0.0, (0.05, 0.07, 0.14, 1.0)
rmp.color_ramp.elements[1].position, rmp.color_ramp.elements[1].color = 0.50, (0.015, 0.025, 0.06, 1.0)
bg.inputs["Strength"].default_value = 0.36
sd.energy = 0.22
sd.color = (0.42, 0.56, 0.86)
so.rotation_euler = (math.radians(42), math.radians(10), math.radians(-24))
for l in lamps: l.energy = 260.0
for s in spills: s.energy = 160.0
for h in headlights: h.energy = 950.0
set_mat_emissions(1.85, 1.50, 2.80, 2.40, 2.10, 0.54)
sc.view_settings.exposure = 0.15
sc.render.filepath = os.path.join(RENDER_DIR, "render_main_street_serious_night.png")
bpy.ops.render.render(write_still=True)

print("Done! Serious Late Afternoon & Urban Night previews rendered.")
