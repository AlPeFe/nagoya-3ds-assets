---
name: nagoya-3ds-world-builder
description: >-
  Build or refine grounded, playable 3D Japanese urban towns and streets in the serious
  PSX / Dreamcast (Shenmue, Tokyo Bus Guide, SMT IV) x Nintendo 3DS style using Blender 5.3
  and Godot 4 (gl_compatibility). Use whenever creating or upgrading Japanese neighborhoods,
  street lighting, foliage, human-scale props, walkable cameras, or playable world slices
  while preserving existing PSX/3DS NPCs.
---

# Nagoya PSX/3DS Urban World Builder (Blender 5.3 + Godot 4)

Creates atmospheric, lived-in Japanese city streets and neighborhoods designed for real
low-poly hardware budgets (Nintendo 3DS / PICA200 discipline) with a grounded, serious urban
aesthetic — avoiding plastic "model railway" dioramas, neon cartoon palettes, and heavy
post-processing.

> **Companion skill:** For human NPCs inside these worlds, always use `psx-3ds-human-character`
> and preserve existing `PSX3DS_*` character assets and `DIFFUSE_BURLEY` shading untouched.

## References
- **Art direction, lighting, props & Godot 4 setup:**
  [world-art-and-lighting.md](./references/world-art-and-lighting.md)
- **Workspace reference scripts:**
  `scripts/build_pokemon_main_street.py`, `scripts/render_serious_lighting_previews.py`,
  `godot/pokemon_main_street.tscn`, `godot/main_street_controller.gd`.

---

## Step 1 — Start From One Playable Shot & Diagnose Weaknesses

Before adding blocks or new streets, inspect the real project, its launch/validation command,
its existing characters, and render/view the current street from **both**:
1. **3/4 Overworld / Avenue Angle** (macro readability, landmarks, shadows).
2. **Shoulder-Height Walkable Street Shot (`Y ≈ 1.65 m`, `FOV 35–38°`)** (human scale,
   horizon framing, curb height, overhead wires).

Diagnose the largest visible mismatch first:
- **Looks like a model railway?** Lower the camera to shoulder height, verify curb height
  (`~0.18 m`), and anchor walking height with familiar human-scale props (parked *mamachari*
  bicycles, doors, utility poles with waist warning bands, tactile *tenji* blocks).
- **Looks empty or staged?** Add quiet evidence of one interrupted local routine (e.g., a
  folded umbrella and bakery parcel on a bus-stop bench, a café A-frame chalkboard) before
  flooding the street with extra NPCs.
- **Characters or props look pasted on?** Check dark contact shadow AO pads under feet/wheels
  and verify cast-shadow direction before touching saturation.
- **Looks yellow-washed or neon cartoon?** Fix global sun/sky balance and desaturate foliage
  instead of painting over individual buildings.

---

## Step 2 — Modular Architecture, Natural Foliage & Lived-In Japanese Props (Blender 5.3)

Build reusable, hardware-disciplined modules in Blender 5.3 (`--background --python`):
1. **Compose in Motion (Depth & Sightlines):**
   - Frame the foreground edge with a darker architectural plane (wooden *machiya* eave or
     corner pole) leading the eye past the active sidewalk toward a distant landmark
     (e.g., Sakae TV Tower) and an open sky gap.
   - Keep **3/4 Overworld sightlines unobstructed** — never place a tall foreground utility
     pole directly across key NPCs or bus stops from the primary overworld angle.
2. **Asymmetric Natural Foliage (Never Clone Spheres):**
   - Build street trees with organic tapering trunks + 2–3 diverging primary limbs.
   - Arrange 5–7 flattened, asymmetric canopy clusters per tree with **deliberate daylight
     sky-gaps** and deterministic per-coordinate rotation so no two trees repeat.
   - Split canopy shading into sunlit muted olive tops (`M_LEAF_SUN`) and cool blue-olive
     undersides (`M_LEAF_SHADE`) using `Image Texture -> Mix(MULTIPLY) -> Principled BSDF`
     (exports cleanly as `baseColorTexture` + `baseColorFactor` in glTF 2.0).
3. **Walking-Height Human-Scale Props:**
   - **Parked *mamachari* bicycles** leaned slightly on kickstands near storefronts.
   - **Concrete utility poles (*denchū*)** with waist-height yellow/black warning bands,
     ceramic insulators, pole transformers, and **slack parabolic overhead catenary cables
     at `Z = 6.4–7.2 m`** (always high above character faces in street-level cameras).
   - **Japanese street furniture:** yellow tactile paving (*tenji*) along bus stops and
     crosswalks, orange-hooded convex corner mirror (*kābu mirā*), metal gutter drain grates
     (*mizo*), café A-frame chalkboard sign, and outdoor AC condensers (*shitsugaiki*) tucked
     into narrow building alleys.
   - **Grounded Contact AO:** place subtle transparent contact-AO quads (`Z + 0.012 m`) under
     every parked bike, bench, pole, vehicle (parented so it moves with the bus), and NPC.
4. **Export:** Export clean `.glb` (`export_apply=True`) and keep editable `.blend`, tracking
   total triangle budget and draw calls.

---

## Step 3 — Neutral-Object Lighting & Grounded Atmosphere (Cycles + Godot 4)

Follow the **"light a neutral object first"** rule so sunlit whites stay clean white and
shadows hold rich cool depth:
1. **Late Afternoon (Default Serious Mood):**
   - Near-neutral warm-white direct sun (`RGB (1.0, 0.94, 0.86)`) — never heavy yellow wash.
   - Distinct **cool Japanese sky-blue shadow fill** (`ambient_light_color ≈ (0.32, 0.46, 0.68)`,
     sky zenith blue) so shadows read cool slate-blue while warmth stays localized in cedar wood,
     terracotta tiles, glowing *shoji* windows, and sodium streetlamps.
   - Tone mapping: **AgX**, subtle filmic contrast (`1.10`) and restrained saturation (`0.84–0.88`).
2. **Urban Night & Alternate Moods:**
   - Support crisp time presets (`[1-4]` Afternoon / Overcast / Golden Dusk / Urban Night)
     with localized warm shop-spill `OmniLight3D`s, sodium lamps, and moving vehicle
     `SpotLight3D` headlights.
3. **Desynchronized Living Motion (Godot 4):**
   - Drive subtle ambient movements at different frequencies/phases (e.g., hanging *noren*
     curtains swaying out of phase, moving transit bus with gentle idle bob, traffic lights)
     while keeping main scene landmarks and clues legible.
4. **Preserve `PSX3DS_*` Characters:**
   - Keep `DIFFUSE_BURLEY` on all `PSX3DS_*` NPC materials and preserve `metallic` on brass/badge
     accents; never overwrite realistic-face NPCs with flat `DIFFUSE_TOON`.

---

## Step 4 — Mandatory Visual QA & Headless Playtest Loop

Run both engines before declaring any world edit done:
1. **Godot 4 Headless Validation (zero errors, zero warnings):**
   ```bash
   godot --headless --import --path "<project_root>"
   godot --headless --quit-after 2 --path "<project_root>"
   ```
2. **Multi-Angle Visual Capture (Cycles AgX or Godot viewport):**
   Inspect every required shot with `read_file`:
   - **3/4 Overworld Avenue** (Afternoon + Night): unobstructed hero bus stop & NPCs, clean
     neutral whites, cool shadows, asymmetric foliage.
   - **Shoulder-Height Walkable Street (`Y ≈ 1.65 m`)**: dark foreground frame → human-scale
     props → NPCs → bus → overhead wires high above faces → distant landmark.
   - **Bus-Stop / Pedestrian Close-Up**: grounded contact AO under shoes, readable signage &
     local routine props, zero floating/clipping geometry.
3. **Iterate One Variable at a Time:**
   For any flaw (e.g., pole blocking 3/4 view, clipped prop, yellow cast, bright lime bush),
   describe the exact visible mismatch, fix that single cause, re-validate Godot 4, and
   recapture the same camera frame until clean.
