---
name: 3d-environment
description: >-
  Build or refine grounded, non-cubical 3D Japanese urban environments and streets in the
  serious PSX / Dreamcast (Shenmue, Tokyo Bus Guide, SMT IV) x Nintendo 3DS style using
  Blender 5.3, CC0 PBR / orthographic textures, recessed 3D architectural relief,
  alpha-cutout foliage cards, Vertex-Color AO, and Godot 4 (gl_compatibility).
---

# 3D Environment Pipeline (PSX / Dreamcast × Nintendo 3DS — Blender 5.3 + Godot 4)

Creates atmospheric, authentically Japanese urban neighborhoods and streets with genuine
architectural relief, weathered surfaces, and dappled organic foliage — strictly avoiding
flat "Lego" boxes, Pillow-drawn rectangle wall textures, solid sphere trees, and cartoon palettes.

> **Companion skill:** For human NPCs inside these environments, always use `3d-character`
> and preserve existing `PSX3DS_*` character assets (`DIFFUSE_BURLEY` shading) untouched.

## References
- **Detailed art, PBR, Vertex-Color AO, alpha foliage & Godot 4 guide:**
  [world-art-and-lighting.md](./references/world-art-and-lighting.md)
- **Hero Block Pilot reference scripts:**
  `scripts/prep_pilot_env_textures.py`, `scripts/build_sakae_pilot_block.py`,
  `godot/sakae_pilot_block.tscn`, `godot/pilot_controller.gd`.

---

## Step 1 — Start With One Hero Block Pilot Before Expanding

Never build a full multi-block street out of untextured/flat boxes first. Always nail **one
Hero Block** (2–3 signature Japanese buildings, bus stop/curb, road, alpha trees, sky, and
existing `3d-character` NPCs) and verify it from **3 camera angles**:
1. **Shoulder-Height Street Walk (`Y ≈ 1.66 m`, `FOV 34–36°`)** — real human scale & sky depth.
2. **3/4 Overworld Hero Angle** — silhouette variation, roofs, curb bevels, foliage transparency.
3. **Facade & Pedestrian Relief Close-Up** — recessed windows, signage, contact AO, material grain.

---

## Step 2 — Source Authentic Weathered Textures (NEVER Pillow Flat Rectangles!)

Run `scripts/prep_pilot_env_textures.py` (system `python3` + Pillow/NumPy) to build crisp
`512×512` power-of-two textures with real surface grain and weathering:
- **Real PBR Architecture & Ground (`Diffuse + Normal GL + Roughness`):** Prefer **CC0
  photogrammetry textures** (e.g., Poly Haven `asphalt_02`, `precast_stone_paving`,
  `grey_roof_tiles`, `concrete_tile_facade`, `grey_plaster_02`, `wood_planks`,
  `chinese_cedar_bark`, `denim_fabric`) graded and weathered to muted Japanese urban tones
  (plus subtle rain streaks & base-damp patina), or flat orthographic `image-generator` maps.
- **Alpha-Cutout Foliage Sheet (`1024×1024` RGBA):** Generate isolated Japanese tree branch
  clusters (e.g., *Zelkova / Keyaki*) on pure `#000000` background, extract a crisp alpha mask,
  and apply **6-pass RGB edge dilation** so mipmapping in Godot 4 never creates black leaf fringes.
- **Cloudy Panorama Sky (`2K HDR`):** Use a calm partly-cloudy afternoon sky panorama
  (`kloofendal_48d_partly_cloudy_puresky`) instead of a flat bare gradient.
- **Distinct Signage & Window Depth:** Never reuse the same interior lamp texture on every 2F
  window; separate warm glowing *washi* shoji, recessed ground-floor café interiors, and softly
  curtained 2F glass, plus crisp Japanese signs (`市バス`, vintage *kissaten* coffee sign).

---

## Step 3 — Model Real 3D Architectural Relief, Organic Trees & Vertex-Color AO (Blender 5.3)

Eliminate the "cubical / model railway" look with genuine low-poly structural depth:
1. **Recessed Openings (`16–28 cm` deep!):** Every window, doorway, and storefront sits inside
   a 3D reveal surround with protruding lintel, beveled sill, 3D mullions, exterior wooden
   *kōshi* vertical lattice slats (casting real diagonal shadows onto glowing *shoji*),
   rain-shutter boxes (*tobukuro*), or wrought-iron Juliet railings.
2. **Authentic Japanese Roofs & Corner Details:**
   - Gently concave curved *kawara* eaves (*sori* curve) with **exposed wooden rafters
     (*taruki*)**, half-round rain gutters (*noki-doi*), raised ridge beams (*mune*),
     *onigawara* caps, flush triangular gables, and **corner rainwater downspouts (*amadōi*)**
     with wall brackets.
   - Vary building setbacks (`±0.3 m`), heights, scalloped curved awnings, curved hanging
     *noren* fabric panels, and projecting perpendicular wrought-iron signs.
3. **Non-Flat Streets & Lived-In Japanese Scale Anchors:**
   - **Crowned asphalt road** (`+3.5 cm` center camber) sloping into recessed side concrete
     gutters (*mizo*) with iron drain grates and **individual beveled granite curb stones**.
   - Human-scale anchors: parked *mamachari* bicycles, concrete utility poles (*denchū*) with
     waist warning bands & high catenary cables (`Z = 6.5–7.2 m`), tactile *tenji* strips,
     outdoor AC condensers (*shitsugaiki*) in alleys, café A-frame signs, and quiet evidence of
     an interrupted routine (folded umbrella & bakery parcel on a slatted cedar bench).
4. **Alpha-Cutout Trees (ZERO Solid Sphere Blobs):**
   - Gnarled bark-textured trunks + 4 diverging limbs + ~30 arched **alpha-cutout branch cards**
     combined into 1 canopy mesh per tree (1 draw call) with cooler vertex-color shading on lower
     cards so real sunlight filters through individual twigs and leaves.
5. **Baked Vertex-Color AO (`COLOR_0`):**
   - Create layer via `bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")`
     (never assign `.name` after `.verify()` in Blender 5.3), darken wall bases (`~0.56`) and
     undersides (`0.76`), and multiply `Diffuse * VertexColor("Col")` so glTF 2.0 exports
     `COLOR_0` natively.

---

## Step 4 — Godot 4 Integration (`gl_compatibility`), Visual QA & Scaling

1. **Godot 4 Material Setup (Runtime / Import):**
   - Enable `vertex_color_use_as_albedo = true` on all `Pilot_*` / environment PBR materials
     (except unshaded emissive glass/signage/AO decals).
   - Configure alpha foliage cards with `TRANSPARENCY_ALPHA_SCISSOR` (`threshold = 0.42`) and
     `CULL_DISABLED` so leaves cast crisp real shadows without alpha-sorting glitches.
   - Use `PanoramaSkyMaterial` for the cloudy sky HDRI, AgX tone mapping, 4-split PSSM shadows,
     and preserve `DIFFUSE_BURLEY` (plus brass metallic) on all `PSX3DS_*` NPCs.
   - Drive subtle desynchronized ambient motion (swaying *noren*, curved parametric bus path
     `road_frame(s)`, alternating *fumikiri* warning lamps).
2. **Mandatory Headless Validation & Multi-Angle QA:**
   ```bash
   godot --headless --import --path "<project_root>"
   godot --headless --quit-after 2 --path "<project_root>" res://godot/<scene>.tscn
   ```
   Inspect all 3 Cycles renders via `read_file`. Fix any protruding gables, blank signs, flat
   horizon monoliths, or stretched curved sidewalk UVs before expanding to full multi-district streets.
