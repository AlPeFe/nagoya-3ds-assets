# Nagoya 3DS Assets — Escena Urbana y Bus Municipal (`NS-355 栄`)

Assets 3D, texturas optimizadas y pipeline en **Blender 5.3** diseñados para un proyecto de estilo **Nintendo 3DS (GPU PICA200)** con dirección artística **seria y realista-estilizada** (inspirada en *Shin Megami Tensei IV*, *Tetsudou Nippon! Rosen Tabi*, *A-Train 3D* y *Shenmue*), pensados para ejecutarse en hardware real sin sobrecarga de geometría ni shaders pesados.

![Tarde en Nagoya — Render Cycles](renders/render_nagoya_afternoon.png)
![Anochecer en Nagoya — Farolas y LEDs del Bus](renders/render_nagoya_dusk.png)

---

## Contenido del Repositorio

### 1. Vehículo — Nagoya City Bus (`NS-355 栄 Sakae`)
Ubicado en `assets/bus_nagoya_ns355/`:
- **Optimización para 3DS:** reducido de **4.080 → 1.142 triángulos** (`-72%`, preservando costuras UV y silueta), **1 único *draw call***, centrado en el origen con ruedas en `Y = 0`.
- **Texturas:** convertidas de tres mapas `4096×4096` (~192 MB VRAM) a variantes potencia de dos:
  - `nagoya_bus_3ds_512.glb` + `nagoya_3ds_512.png` (`512×512`, 75 KB — *3DS HD / vehículo protagonista*).
  - `nagoya_bus_3ds_256.glb` + `nagoya_3ds_256.png` (`256×256`, 35 KB — *presupuesto VRAM PICA200 estricto*).
  - `nagoya_3ds_emissive_512.png` (`512×512`, 4 KB — letrero LED `栄 Sakae`, faros y pilotos).

### 2. Escena Urbana Residencial de Nagoya
Ubicada en `assets/scene_nagoya_street/`:
- `scene_nagoya_serious_3ds.glb` / `scene_nagoya_serious_3ds.blend` — Escena completa ensamblada con iluminación Cycles (tarde y anochecer) lista para *bake* a *lightmap* o *Vertex Colors*.
- `mod_nagoya_ikkodate_3ds.glb` — Casa residencial japonesa (*ikkodate*, 2 plantas) con tejado *kawara* carbón, bajantes de lluvia (*amadōi*), alero *hisashi*, balcón 3D, muro de bloques y unidad exterior de aire acondicionado.
- `mod_nagoya_mansion_3ds.glb` — Edificio residencial (*mansion*, 4 plantas) con cerámica arenisca desgastada, balcones profundos, escalera exterior metálica, cafetería en planta baja con toldo marino y depósito elevado en azotea.
- `mod_nagoya_street_props_3ds.glb` — Parada `市バス 栄`, marquesina con cristal ahumado, espejo convexo de esquina (*kābu mirā*), expendedoras, buzón postal (`〒`), semáforo, postes de hormigón con transformadores y cables con catenaria, árboles de follaje oliva natural.
- `atlas_nagoya_serious_512.png` — Atlas único `512×512` con desgaste por lluvia, grano de asfalto, rodadas y ventanas oscuras con persianas.

### 3. Escena jugable en Godot 4 (GL Compatibility / 3DS)
- `project.godot` — Proyecto **Godot 4.3+** configurado con el renderizador `gl_compatibility` (cercano al pipeline de gama baja/portátil) y relación de aspecto 5:3 de Nintendo 3DS (`800×480` por defecto).
- `godot/nagoya_street.tscn` + `godot/orbit_camera.gd` — Escena interactiva que carga `scene_nagoya_serious_3ds.glb` con sol dinámico, farolas urbanas, niebla atmosférica y HUD ligero.
  - **Abrir:** importa `project.godot` en Godot 4.3+ (por ejemplo desde **Godots**) y pulsa **F5**.
  - **Controles:**
    - `Arrastrar clic izquierdo`: orbitar la cámara alrededor de la calle y el bus.
    - `Rueda del ratón`: acercar / alejar zoom.
    - `1` / `2` / `3`: cambiar iluminación entre **Tarde**, **Anochecer** y **Noche**.
    - `R`: alternar entre resolución nativa de 3DS (`400×240`) y `2x` (`800×480`).

### 4. Documentación y Pipeline
- **[Guía de Estilo y Hardware 3DS (PICA200)](docs/3DS_STYLE_GUIDE.md)** — Reglas de dirección artística, presupuestos de polígonos/VRAM, estrategia de *lightmapping* y flujo de adaptación de modelos.
- `scripts/` — Scripts reproducibles en Python/Blender (`paint_nagoya_serious_atlas.py`, `build_nagoya_serious_3ds.py`, `adapt_bus_3ds.py`).

---

## Cómo regenerar la escena con Blender

```bash
# 1. Generar el atlas desgastado 512x512 (requiere Python 3 + Pillow)
python3 scripts/paint_nagoya_serious_atlas.py

# 2. Construir los módulos .glb, el archivo .blend y los renders Cycles
blender --background --python scripts/build_nagoya_serious_3ds.py
```

---

## Créditos y Licencias

- **Nagoya City Bus (`NS-355`):**
  > This work is based on *"Japanese bus 'Nagoya City Bus' (Aichi)"* (https://sketchfab.com/3d-models/japanese-bus-nagoya-city-bus-aichi-37c0a04a7aef4139b6aa037d17e768e5) by **VRC-IW** (https://sketchfab.com/VRC-IW), licensed under **CC-BY-NC-4.0** (http://creativecommons.org/licenses/by-nc/4.0/).
  > Ver `assets/bus_nagoya_ns355/LICENSE_MODEL.txt`. Uso no comercial con atribución obligatoria.
- **Edificios de Nagoya, props urbanos, atlas procedural y scripts:** generados para este proyecto.
