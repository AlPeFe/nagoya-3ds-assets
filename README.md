# Nagoya 3DS Assets — Escena Urbana y Bus Municipal (`NS-355 栄`)

Assets 3D, texturas optimizadas y pipeline en **Blender 5.3** diseñados para un proyecto de estilo **Nintendo 3DS (GPU PICA200)** con dirección artística **seria y realista-estilizada** (inspirada en *Shin Megami Tensei IV*, *Tetsudou Nippon! Rosen Tabi*, *A-Train 3D* y *Shenmue*), pensados para ejecutarse en hardware real sin sobrecarga de geometría ni shaders pesados.

![Sakae-machi Main Street — Iluminación Urbana Seria (Tarde)](renders/render_main_street_serious_afternoon.png)
![Sakae-machi Main Street — Iluminación Urbana Seria (Noche con faros y comercios)](renders/render_main_street_serious_night.png)
![Sakae-machi Main Street — Vista 3/4 Avenida Día](renders/render_main_street_overworld_day.png)
![Sakae-machi Main Street — Bulevar Atardecer con Torre Sakae y Bus](renders/render_main_street_boulevard_sunset.png)
![Sakae-machi Main Street — Plaza de la Fuente y Konbini](renders/render_main_street_plaza_day.png)

![Calle Japonesa estilo Pokémon 3DS — Vista 3/4 Día](renders/render_pokemon_jp_day.png)
![Calle Japonesa estilo Pokémon 3DS — Atardecer a pie de calle](renders/render_pokemon_jp_sunset.png)
![Vista Nativa Nintendo 3DS 400x240](renders/render_pokemon_jp_3ds_400x240.png)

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

### 3. Escena Calle Japonesa estilo Pokémon 3DS (`Malie / Hau'oli × Luminalia`)
Ubicada en `assets/scene_pokemon_jp_3ds/`:
- `scene_pokemon_jp_3ds.glb` / `scene_pokemon_jp_3ds.blend` — Calle urbana japonesa con **7.378 triángulos en total** (incluyendo el bus municipal de Nagoya `NS-355`), tejados *kawara* verde esmaltado, tienda tradicional *machiya* con *noren* índigo y paneles *shoji*, cafetería urbana *kissa* con toldo rayado y jardineras, farolas japonesas de doble linterna, parada de bus `市バス 栄`, expendedora, buzón rojo (`〒`), árboles low-poly pintados a mano y sombras de contacto AO.
- `atlas_pokemon_jp_3ds_512.png` + `atlas_pokemon_jp_3ds_emissive.png` + `props_pokemon_jp_3ds_512.png` — Atlas pintados a mano con degradados cálidos y mapa emisivo para ventanas.
- Scripts reproducibles: `scripts/paint_pokemon_jp_3ds_atlas.py` y `scripts/build_pokemon_jp_3ds_street.py`.

### 4. Librería de Arquetipos Base de Personajes ("Monigotes" Canvas)
Ubicada en `assets/characters_base/` (todos con topología simétrica limpia en quads, UVs desplegadas, **2.432 triángulos** y esqueleto humanoide `Armature` listo para animar en Blender y Godot 4):
- `base_child_male.glb` (`1.13 m`) y `base_child_female.glb` (`1.09 m`) — Arquetipos **Niño / Niña**.
- `base_teen_male.glb` (`1.55 m`) y `base_teen_female.glb` (`1.49 m`) — Arquetipos **Adolescente M / F** (escala protagonista Pokémon Sol y Luna).
- `base_adult_male.glb` (`1.80 m`) y `base_adult_female.glb` (`1.69 m`) — Arquetipos **Adulto / Adulta**.
- `pokemon_3ds_base_archetypes.blend` — Librería maestra editable en Blender 5.3 (incluye los 6 modelos riggeados + colección `Editable_Cages` con modificadores `Mirror` + `Subsurf` no destructivos).
- `base_archetypes_lineup.glb` — Los 6 arquetipos en fila para referencia de escala.
- Script reproducible: `scripts/build_character_archetypes_3ds.py`.

![Arquetipos Base 3DS — Vista Frontal](renders/render_archetypes_front.png)
![Prueba de Escala en Sakae-machi Main Street](renders/render_archetypes_street_scale.png)

### 5. Personajes Vestidos Estilo Pokémon 3DS (Esperando el Bus)
Construidos directamente sobre los arquetipos `base_adult_male.glb` y `base_child_male.glb` en `assets/characters_bus_wait/`, con rostros anime pintados a mano, ropa 3D con transferencia automática de pesos del esqueleto, pose esperando el bus, animación `Idle_Wait` en bucle e integrados ya en la parada `市バス 栄` de Godot:
- `char_kid_bus_wait.glb` / `.blend` — Niño entrenador con gorra roja y blanca, pelo con flequillo 3D, camiseta a rayas azul/blanco, chaleco ámbar, pantalón corto azul marino, mochila roja/crema y zapatillas deportivas.
- `char_adult_bus_wait.glb` / `.blend` — Adulto urbano con pelo azul marino a capas, chaqueta casual verde oliva sobre camisa crema con corbata, pantalones chinos oscuros con cinturón, bandolera de cuero cruzada y zapatos urbanos.
- Scripts reproducibles: `scripts/paint_pokemon_char_textures.py` y `scripts/build_bus_waiting_characters.py`.

![Personajes Pokémon 3DS — Estudio](renders/render_bus_chars_studio.png)
![Adulto y Niño esperando el Bus de Nagoya en Sakae-machi](renders/render_bus_chars_waiting.png)

### 6. NPC Guía / Conductor de Bus (`NPC_BUS_DRIVER_BASE_01` — Tokyo Bus Annai × Pokémon 3DS)
Ubicado en `assets/npc_bus_driver/`, modelado pieza a pieza en **Blender 5.3** con paleta exacta (`#1E293B` Navy, `#15803D` Jade Green, `#93C5FD` Sky Blue, `#EAB308` Gold, guantes blancos y bandolera de cuero marrón), cabeza anime esculpida con barbilla y orejas 3D, gorra de plato con emblema dorado del bus, brazalete `TOKYO BUS バス案内`, acreditación en el pecho, esqueleto humanoide `Armature` completo e integrado en la parada de Godot:
- `npc_bus_driver_base_01.glb` / `.blend` — Modelo base riggeado en pose A (Frente / Perfil / Espalda).
- `npc_bus_driver_salute.glb` / `.blend` — Variante saludando a la visera con portapapeles verde jade y animación `Idle_Salute` en bucle.
- Scripts reproducibles: `scripts/paint_bus_driver_textures.py` y `scripts/build_npc_bus_driver.py`.

![NPC_BUS_DRIVER_BASE_01 — Turnaround 4 vistas](renders/render_bus_driver_turnaround.png)
![NPC_BUS_DRIVER_BASE_01 — Detalle cabeza y uniforme](renders/render_bus_driver_closeup.png)
![NPC_BUS_DRIVER_BASE_01 en Sakae-machi](renders/render_bus_driver_street.png)

### 7. Escenas jugables en Godot 4 (GL Compatibility / 3DS)
- `project.godot` — Proyecto **Godot 4.3+ / 4.8** con renderizador `gl_compatibility`, sombras direccionales `4096×4096` suaves y relación de aspecto 5:3 de Nintendo 3DS (`800×480` con conmutador a `400×240`).
- `godot/pokemon_main_street.tscn` (escena principal **Sakae-machi Main Street**) + `godot/main_street_controller.gd`:
  - Iluminación urbana cinematográfica y sobria con **tone mapping AgX**, etalonaje desaturado con contraste fílmico, sombras PSSM de 4 cascadas, luz ambiental azul fría, bruma aérea, 4 focos de derrame cálido desde los comercios (`ShopSpills`) y **2 faros `SpotLight3D` dinámicos en el bus en movimiento**.
  - `WASD` / `Flechas`: mover la cámara por la avenida. `Arrastrar clic izquierdo` / `Rueda`: orbitar y zoom.
  - `1` / `2` / `3` / `4`: **Tarde Urbana** (por defecto), **Nublado**, **Ocaso** y **Noche**.
  - `C`: alternar entre **Vista 3/4**, **Avenida a pie de calle** y **Plaza de la fuente**.
  - `B`: pausar o reanudar la circulación del autobús `NS-355`.
  - `R`: alternar entre resolución nativa de 3DS (**`400×240`**) y `2x` (**`800×480`**).
- `godot/pokemon_jp_street.tscn` + `godot/pokemon_jp_camera.gd` — Tramo de calle japonesa compacta.
- `godot/nagoya_street.tscn` + `godot/orbit_camera.gd` — Escena urbana seria alternativa.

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
