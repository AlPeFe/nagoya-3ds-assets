# 3D Environment Reference: Japanese Architectural Relief, PBR, Alpha Foliage & Godot 4

Distilled from the **Sakae-machi Hero Block Pilot** (`scripts/prep_pilot_env_textures.py`,
`scripts/build_sakae_pilot_block.py`, `godot/sakae_pilot_block.tscn`) and **3× Curved Avenue**
(`scripts/street_3x_expansion.py`, `godot/main_street_controller.gd`).

---

## 1. Anti-Cube Architectural Relief Standards

| Architectural Element | Flat/Cubical Mistake (Avoid) | Real Low-Poly Japanese Craft (Do This) |
| :--- | :--- | :--- |
| **Windows & Storefronts** | Flat sticker quad on wall face | `16–28 cm` 3D recess, reveal jambs, lintel, beveled sill, 3D mullions, *kōshi* lattice slats, *tobukuro* shutter box |
| **Japanese Roofs** | Flat pyramid (`make_hip_roof`) | Concave *sori* curved *kawara* slopes, exposed *taruki* rafters, *noki-doi* gutter, ridge *mune*, flush triangular gable, corner *amadōi* downspouts |
| **Road & Sidewalk** | Flat plane + sharp right-angle box | Crowned asphalt (`+3.5 cm` camber), recessed concrete *mizo* gutters + iron grates, individual beveled granite curbs (`1.6 m` chamfered blocks) |
| **Trees & Foliage** | Solid icospheres (`make_foliage_puff`) | Gnarled bark trunk + 4 limbs + ~30 arched `ALPHA_SCISSOR` branch cards (1 draw call per tree) with RGB edge dilation |
| **Base & Eave Grounding** | Uniform wall brightness top-to-bottom | Baked `COLOR_0` Vertex-Color AO darkening wall base (`0.56`), undersides (`0.76`) & eaves + transparent contact AO quads |
| **Sky & Horizon** | Bare flat gradient or blank blue slabs | `2K` partly-cloudy HDRI panorama + distant landmark silhouette (e.g., Sakae TV Tower) |

---

## 2. Blender 5.3 → glTF 2.0 → Godot 4 Technical Recipes

### A. Vertex-Color Baked AO (`COLOR_0`)
Blender 5.3 `BMLayerItem.name` is read-only after `.verify()`. Always create/fetch `"Col"` directly:
```python
col_layer = bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")
```
Wire `Diffuse * VertexColor("Col")` into `Principled BSDF Base Color` (using `ShaderNodeMix`, `RGBA`,
`MULTIPLY`, `Factor = 1.0`). In Godot 4, enable `smat.vertex_color_use_as_albedo = true` on environment
materials so the baked grime/AO renders identically at zero extra shader cost.

### B. Zero-Halo Alpha-Cutout Foliage Cards
1. Generate isolated Japanese tree branch clusters on pure `#000000` background.
2. Extract smooth alpha from max-channel luminance (`clip((mx - 14) / 26, 0, 1)`), clean JPEG dust with
   `MedianFilter(3)`, and run **6 passes of `MaxFilter(5)` RGB color dilation** into transparent pixels
   so mipmapping never bleeds dark fringes.
3. In Blender: `Alpha -> BSDF Alpha`, `blend_method = "CLIP"`, `alpha_threshold = 0.42`, double-sided.
4. In Godot 4:
   ```gdscript
   smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
   smat.alpha_scissor_threshold = 0.42
   smat.cull_mode = BaseMaterial3D.CULL_DISABLED
   ```

### C. Neutral-Object Lighting & Moods
| Mood | Sun Color | Sky / Ambient Fill | Local Warmth |
| :--- | :---: | :---: | :--- |
| **Partly Cloudy Afternoon (Default)** | `(1.00, 0.93, 0.84)` | Cloudy HDRI (`0.85`) + cool blue-grey ambient | *Shoji* paper, *kissaten* amber lamps, cedar wood |
| **Golden Dusk** | `(1.00, 0.58, 0.32)` | Dimmed HDRI (`0.55`) | Shop spill `OmniLight3D`s (`1.65`) & streetlamps |
| **Urban Night** | `(0.45, 0.58, 0.88)` (moon) | Deep navy night (`0.14`) | Streetlamps (`2.9`), spills (`2.6`), bus `SpotLight3D`s (`5.2`) |

### D. Multi-District Curves & Shared Parametric Centerlines
When scaling a Hero Block into a multi-district avenue (`150–180 m`) with a gentle curve:
- Share one exact parametric `road_frame(s)` (`s <= s0` straight; `s > s0` circular arc `R = 135 m`,
  `theta = (s - s0) / R`) between Blender and Godot 4 (`Z_godot = -Y_blender`, `rotation.y = theta`)
  so vehicles follow curves seamlessly.
- Split curved sidewalks into `3.5–4.2 m` lateral UV rings so paving slabs remain square around bends.

---

## 3. Visual QA & Repository Hygiene Checklist
- [ ] **No flat boxes:** Windows/storefronts recessed, roof eaves curved w/ rafters & downspouts, curbs beveled.
- [ ] **Authentic Japanese details:** *Kōshi*, *shoji*, *noren*, *tenji*, *denchū* poles with cables `Z > 6.2 m`, crisp signage (never blank white discs/boards), no repeated identical window interiors.
- [ ] **Clean Alpha Foliage:** Crisp leaf silhouettes, dappled shadows on pavement, zero black fringes.
- [ ] **Characters Preserved:** `PSX3DS_*` NPCs keep `DIFFUSE_BURLEY` (and brass metallic) with grounded contact AO.
- [ ] **Godot 4 Clean Boot:** `godot --headless --import` + `--quit-after 2` exits with code `0`, 0 errors.
- [ ] **Git Hygiene:** Never commit `.import` caches, `.blend1` backups, or Godot-extracted `.glb` PNG duplicates.
