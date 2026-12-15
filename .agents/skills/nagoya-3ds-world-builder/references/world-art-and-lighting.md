# World Art Direction, Lighting, Props & Godot 4 Reference

Distilled from Sakae-machi Main Street (`scripts/build_pokemon_main_street.py`,
`godot/pokemon_main_street.tscn`, `godot/main_street_controller.gd`) — adapting world-craft
principles from *Shiosaka* (`anime-game-builder`) to a **serious PSX / Dreamcast × Nintendo 3DS**
Japanese urban setting.

---

## 1. Hardware & Budget Discipline (Nintendo 3DS / PICA200 Target)

| Category | Target Budget | Notes |
| :--- | :--- | :--- |
| Full playable street block (`60×34 m`) | `12,000–22,000 tris` | Modular buildings, foliage, props & 1 hero vehicle |
| Hero vehicle (Nagoya City Bus) | `~1,100–1,500 tris`, `1 draw call` | Parent contact AO quad to vehicle root for movement |
| Architecture & shop atlases | `512×512` power-of-two PNG | Separate small emissive mask for windows/signs |
| Contact AO decal | `128×128` radial soft alpha PNG | Reusable quad (`Z + 0.012 m`) under props & NPCs |
| Overhead catenary wires | `5-sided` tube, `8` length segs | `r = 0.014 m`, slack parabolic sag `0.24–0.36 m` |

---

## 2. Neutral-Object Lighting & Value Hierarchy

Never grade away a lighting bug with heavy saturation or yellow global tints. Test a white wall
or civic facade in sun and shade first:

| Lighting Mood | Sun Color (Linear/Godot) | Ambient Sky Fill | AgX Saturation | Local Warmth Sources |
| :--- | :---: | :---: | :---: | :--- |
| **Late Afternoon (Default)** | `(1.00, 0.94, 0.86)` | `(0.32, 0.46, 0.68)` | `0.86` | Cedar wood, terracotta *kawara*, *shoji* glow |
| **Overcast Tokyo** | `(0.86, 0.90, 0.96)` | `(0.48, 0.54, 0.62)` | `0.80` | Soft storefront windows & lanterns |
| **Golden Dusk** | `(1.00, 0.52, 0.28)` | `(0.30, 0.26, 0.38)` | `0.90` | Sodium streetlamps, *chochin*, shop spills |
| **Urban Night** | `(0.42, 0.56, 0.86)` (moon) | `(0.10, 0.15, 0.26)` | `0.88` | Lamps (`2.9`), spills (`2.1`), bus headlights (`5.2`) |

- **Shadows:** Keep 4-split PSSM directional shadows (`4096×4096`, `shadow_opacity = 0.72` in sun)
  plus baked/quad contact AO under every stationary prop and standing NPC.
- **No cel-shading override on realistic NPCs:** Always guard `if smat.resource_name.begins_with("PSX3DS_"):`
  in Godot controllers so NPCs stay on `DIFFUSE_BURLEY` (preserving `metallic` on `Brass`/`Badge`).

---

## 3. Anti-"Model Railway" Street Dressing Checklist

When a street feels like a miniature diorama instead of a real Japanese neighborhood, add:
1. **Shoulder-Height Camera (`Y = 1.65 m`, `FOV 35–38°`):** Step back before widening FOV;
   frame a darker near eave on one edge leading toward a landmark at the vanishing point.
2. **Human-Scale Anchors at Sidewalk Height:**
   - Curb height `0.18 m` with metal gutter drain grates (`mizo`) spaced every `6–7 m`.
   - Parked *mamachari* bicycles (`wheel r = 0.32 m`, slight `7°` kickstand lean, wire basket).
   - Concrete utility poles (*denchū*) with waist-height yellow/black warning bands (`Z = 1.38 m`)
     and overhead cables kept strictly above `Z = 6.2 m` so they never slash across faces.
   - Yellow tactile paving (*tenji*) strips along bus stops and crosswalk ramps.
   - Orange-hooded convex corner traffic mirror (*kābu mirā*) at cross-street corners.
   - Outdoor AC condenser units (*shitsugaiki*) tucked into narrow gaps between shops.
3. **Evidence of One Interrupted Routine:**
   - Stage 1–2 small storytelling objects (e.g., folded navy umbrella + twine-tied bakery parcel
     on the bus-stop bench, chalk menu board outside the café) that invite a second look.

---

## 4. Natural Low-Poly Foliage in Blender 5.3 → glTF 2.0

To eliminate bright neon "lollipop" trees without multiplying draw calls or alpha-shimmering
cutout cards:
- **Forked trunk:** Main tapering cylinder + 3 angled primary limbs reaching into distinct lobes.
- **Asymmetric layered masses with sky gaps:** 3 lower cool-shaded clusters (`M_LEAF_SHADE`) +
  4 upper sunlit outer clusters (`M_LEAF_SUN`), rotated deterministically per `(x, y)` position.
- **glTF-safe muted atlas tinting (`Mix` RGBA `MULTIPLY`):**
  ```python
  mix = nt.nodes.new("ShaderNodeMix")
  mix.data_type = "RGBA"
  mix.blend_type = "MULTIPLY"
  mix.inputs["Factor"].default_value = 1.0
  mix.inputs[7].default_value = (*tint, 1.0)  # Sun: (0.72, 0.78, 0.65), Shade: (0.40, 0.54, 0.52)
  nt.links.new(tx.outputs["Color"], mix.inputs[6])
  nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
  ```
  Blender's glTF 2.0 exporter translates this natively into `baseColorTexture` + `baseColorFactor`
  with zero extra texture files.

---

## 5. Playtest & Visual Verification Protocol

| Check | What to Inspect | Pass Condition |
| :--- | :--- | :--- |
| **3-Second First Look** | 3/4 Overworld & Shoulder-Height Walk frames | Landmark, bus stop, and sidewalk destination read instantly; zero poles blocking hero NPCs. |
| **Neutral Light Check** | Sunlit white walls/bus roof vs. shaded asphalt | Sunlit whites are neutral (no yellow wash); shadows carry cool sky-blue fill. |
| **Scale & Grounding** | Shoes, bicycle tires, bench legs, curb & *tenji* | Zero floating objects; contact AO visible under every standing NPC and prop. |
| **Living Motion (Godot)** | `[B]` bus stop/drive, *noren* sway, `[1-4]` lights, `[C]` cams, `[R]` 3DS `400×240` | Desynchronized subtle motion; bus AO moves cleanly with bus; zero script/import errors. |
| **Clean Repository** | `git status` after Godot headless `--import` | Never commit `.import` caches, `.blend1` backups, or Godot-extracted `.glb` PNG duplicates. |

---

## 6. Multi-District Curves & Shared Parametric Centerlines (Blender ↔ Godot 4)

When expanding a street into a multi-district avenue (`~150–180 m`) with a gentle boulevard curve:
- **Share one exact parametric `road_frame(s)` formula** between Blender (`s <= s0` straight, `s > s0` circular arc `R ≈ 120–150 m`, `theta = (s - s0) / R`) and Godot 4 (`Z_godot = -Y_blender`, `rotation.y = theta`) so vehicles like buses drive smoothly around the bend and stop cleanly at curbs.
- **Split curved sidewalks into `3.5–4.2 m` lateral UV rings** (`make_curved_strip` per ring) so stone paving slabs stay square around the bend instead of stretching sideways across a wide sidewalk strip.
- **Anchor each district with one unmistakable Japanese landmark/pause:** e.g., twin-track *fumikiri* railway crossing (alternating red `Town_Fumikiri_A/B` lamps) + *kōban* + *torii* shrine on one end, central transit stop + shops in the middle, and curved boulevard + *keitora* truck + distant TV tower on the other end.

