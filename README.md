# Nagoya 3DS Assets — Escena Urbana y Bus Municipal (`NS-355 栄`)

Assets 3D, texturas optimizadas y pipeline en **Blender 5.3** diseñados para un proyecto de estilo **Nintendo 3DS (GPU PICA200)** con dirección artística **seria y realista-estilizada** (inspirada en *Shin Megami Tensei IV*, *Tetsudou Nippon! Rosen Tabi*, *A-Train 3D* y *Shenmue*), pensados para ejecutarse en hardware real sin sobrecarga de geometría ni shaders pesados.

![Distrito Urbano Denso de Nagoya — Izakaya Tematizado de Sakae (餃子のかっちゃん), Banderas Nobori y Asfalto Limpio](renders/render_nagoya_sakae_themed.png)
![Distrito Urbano Denso de Nagoya — Edificio Zakkyo-Biru Blanco con Escalera Exterior y Aparcabicis 駐輪場](renders/render_nagoya_zakkyo_bikerack.png)
![Distrito Urbano Denso de Nagoya — Oficinas Terracota/Plata, Edificio en Obras (工事中) y Comercio Shōwa](renders/render_nagoya_construction_offices.png)
![Distrito Urbano Denso de Nagoya — Coin Parking 24h, Parada Municipal 3 大宮町 y Línea Naranja](renders/render_nagoya_coinpark_busstop.png)
![Distrito Urbano Denso de Nagoya — Vista Cabina Bus estilo Tokyo Bus Guide (東京バス案内)](renders/render_nagoya_driver_cab.png)
![Distrito Urbano Denso de Nagoya — Circuito Urbano Cerrado de 355 m (Vista Aérea)](renders/render_nagoya_loop_aerial.png)
![Distrito Urbano Denso de Nagoya — Bulevar Sur Osu y Paso a Nivel Ferroviario Fumikiri (踏切)](renders/render_nagoya_south_fumikiri.png)
![Vehículos Japoneses Esculpidos Low-Poly 3DS — Suzuki Lapin, Taxi Crown Comfort y Crown Sedán](renders/render_jp_vehicles_lineup.png)
![Ciudadanos Caminando PSX/3DS (Walk_Loop) — Estudiante Kōkōsei, Vecina de Compras y Senior Ojīsan](renders/render_jp_citizens_lineup.png)
![Distrito Urbano Denso de Nagoya — Avenida 4 Carriles, Puente Peatonal Hodōkyō, Bus NS-355 y 3 NPCs](renders/render_nagoya_street_overpass.png)
![Distrito Urbano Denso de Nagoya — Vista 3/4 Completa (Mansions, Oficinas, Machiya, Kissa, Parque y Puente)](renders/render_nagoya_34_district.png)
![Distrito Urbano Denso de Nagoya — Callejón Residencial Sin Acera (路側帯) con Muros de Bloques y Portones](renders/render_nagoya_side_lane_walls.png)
![Distrito Urbano Denso de Nagoya — Konbini con Parking Frontal, Parque Infantil y Templo/Santuario](renders/render_nagoya_konbini_temple.png)
![Distrito Urbano Denso de Nagoya — Avenida de 4 Carriles de Noche](renders/render_nagoya_night_avenue.png)
![Sakae-machi Hero Block Pilot — Relieve Arquitectónico Real, Árboles Alpha-Cutout y Cielo Nublado](renders/render_pilot_34_hero.png)
![Sakae-machi Hero Block Pilot — Paseo a Pie de Calle con los 3 NPCs PSX/3DS y Bus NS-355](renders/render_pilot_street_walk.png)
![Sakae-machi Hero Block Pilot — Detalle de Machiya, Kōshi 3D, Rótulos y Parada](renders/render_pilot_facade_detail.png)
![Sakae-machi Main Street x3 — Curva Este hacia la Torre Sakae](renders/render_sakae_east_curve.png)
![Sakae-machi Main Street x3 — Paso a Nivel Fumikiri, Coin Laundry, Koban y Torii](renders/render_sakae_west_fumikiri.png)
![Sakae-machi Main Street — Paseo a Altura de Hombro (PSX/3DS)](renders/render_sakae_street_level_walk.png)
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

### 1. Vehículos Japoneses Esculpidos Low-Poly 3DS (`NS-355` + Tráfico Urbano)
- **Nagoya City Bus (`NS-355 栄 Sakae`)** — `assets/bus_nagoya_ns355/`:
  - **Optimización para 3DS:** reducido de **4.080 → 1.142 triángulos** (`-72%`, preservando costuras UV y silueta), **1 único *draw call***, centrado en el origen con ruedas en `Y = 0`.
  - **Texturas:** convertidas de tres mapas `4096×4096` (~192 MB VRAM) a variantes potencia de dos:
    - `nagoya_bus_3ds_512.glb` + `nagoya_3ds_512.png` (`512×512`, 75 KB — *3DS HD / vehículo protagonista*).
    - `nagoya_bus_3ds_256.glb` + `nagoya_3ds_256.png` (`256×256`, 35 KB — *presupuesto VRAM PICA200 estricto*).
    - `nagoya_3ds_emissive_512.png` (`512×512`, 4 KB — letrero LED `栄 Sakae`, faros y pilotos).
- **Flota de Tráfico Urbano Esculpida** — `assets/vehicles_jp_3ds/` (`scripts/build_jp_vehicles_3ds.py`, misma factura Dreamcast/PS2/3DS que el bus, cero placeholders cúbicos, orientación unificada `-X` y ruedas en `Z = 0`):
  - `veh_jp_lapin_3ds.glb` — Kei-car retro inspirado en *Suzuki Alto Lapin* (carrocería verde salvia, techo abombado crema, faros redondos con aro cromado, matrícula kei amarilla).
  - `veh_jp_taxi_crown_3ds.glb` — Taxi japonés clásico *Crown Comfort* (azul marino, franja ajedrezada amarillo/blanco, **espejos cromados sobre aleta**, farolillo de techo *andon* luminoso, cartel rojo `空車` y matrícula comercial verde).
  - `veh_jp_crown_sedan_3ds.glb` — Sedán ejecutivo civil *Toyota Crown* (plata perlado metálico, parrilla cromada de lamas, llantas de 5 radios y matrícula privada blanca).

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

### 5. Reparto Completo de NPCs Estilo PSX / Tokyo Bus Guide × Nintendo 3DS (6 Personajes)
Todos construidos con el skill reutilizable `.agents/skills/3d-character` (**rostro humano semipoligonal realista** con cuencas oculares, nariz 3D, labios, mandíbula y orejas esculpidas proyectadas con UV continua sobre texturas pintadas a mano, sobre **cuerpos semi-chibi 3DS de ~4.7–4.8 cabezas** continuos, riggeados y sombreados con `DIFFUSE_BURLEY` en Godot 4):
- **Parada de Bus (`Idle_Stand`):**
  - **`assets/npc_nagoya_adult_psx3ds/npc_nagoya_adult_psx3ds.glb`** (`1.68 m`) — Adulto urbano de Nagoya con americana azul pizarra (frontal y espalda independientes), camisa, corbata, pantalones de lana carbón y calzado derby.
  - **`assets/npc_nagoya_woman_psx3ds/npc_nagoya_woman_psx3ds.glb`** (`1.60 m`) — Pasajera japonesa con melena bob castaña oscura, abrigo camel de solapas (con canesú trasero independiente), jersey crema con colgante, pantalón carbón y mocasines.
  - **`assets/npc_nagoya_driver_psx3ds/npc_nagoya_driver_psx3ds.glb`** (`1.70 m`) — Conductor municipal de autobús estilo *Tokyo Bus Guide* con gorra de visera (banda jade, ribetes dorados y emblema de bus centrado), uniforme azul marino, tarjeta identificativa, brazalete `TOKYO BUS バス案内`, galones en puños y guantes blancos.
- **Ciudadanos Caminando por la Ciudad (`Walk_Loop` continuo de 32 fotogramas, `scripts/build_psx3ds_city_citizens.py`):**
  - **`assets/npc_jp_student_psx3ds/npc_jp_student_psx3ds.glb`** (`1.57 m`) — Estudiante de instituto japonés (*kōkōsei*) con americana azul marino, escudo y botones dorados, corbata a rayas, pantalón carbón y maletín escolar.
  - **`assets/npc_jp_shopper_psx3ds/npc_jp_shopper_psx3ds.glb`** (`1.59 m`) — Vecina de compras con cárdigan verde oliva sobre blusa marfil, pantalón índigo, melena oscura y bolsa de lona crema (*tote bag*).
  - **`assets/npc_jp_elder_psx3ds/npc_jp_elder_psx3ds.glb`** (`1.63 m`) — Señor mayor japonés (*ojīsan*) con pelo esculpido canoso a capas, chaqueta de tweed avena con cremallera, polo verde azulado y pantalón topo.
- Scripts reproducibles: `scripts/build_psx3ds_adult_npc.py`, `scripts/build_psx3ds_new_cast.py` y `scripts/build_psx3ds_city_citizens.py`.

![Los 3 NPCs PSX / Tokyo Bus Guide × 3DS en la parada de Sakae-machi](renders/render_bus_driver_street.png)
![NPC Pasajera PSX/3DS — Primer plano facial](renders/render_psx3ds_woman_closeup.png)
![NPC Conductor de Bus PSX/3DS — Primer plano facial](renders/render_psx3ds_driver_closeup.png)
![NPC Adulto PSX / Tokyo Bus Guide × 3DS — Primer plano facial](renders/render_psx3ds_adult_closeup.png)

### 6. Otros Personajes 3DS (Cel-Shading + Contorno de Tinta)
Reconstruidos con proporciones **4.4–5.1 cabezas**, rostros anime esculpidos con ojos verticales expresivos, mechones gráficos de pelo, ropa unificada con costuras pintadas en tinta (`1024×1024`), contorno oscuro (*inverted-hull outline*) y cel-shading nativo (`DIFFUSE_TOON`) en Godot 4:
- `assets/characters_bus_wait/char_kid_bus_wait.glb` / `.blend` — Estudiante japonés estilo Elio 3DS (gorra urbana con emblema, camiseta a rayas azul/blanco, mochila escolar, bermudas cargo con puños rojos, piernas limpias sin bolas de unión y zapatillas).
- `assets/characters_bus_wait/char_adult_bus_wait.glb` / `.blend` — Adulto urbano joven (flequillo asimétrico, chaqueta abierta verde pizarra con bolsillos en tinta, corbata, cinturón de cuero con hebilla dorada, bandolera y botas).
- `assets/npc_bus_driver/npc_bus_driver_base_01.glb` y `npc_bus_driver_salute.glb` — Guía de autobús (`TOKYO BUS バス案内 × Pokémon 3DS`), uniforme azul marino con bolsillos ribeteados en verde jade, botones dorados, gorra de plato con emblema dorado centrado, guantes blancos saludando a la visera y portapapeles de horarios.
- Scripts reproducibles: `scripts/sm3ds_char_lib.py`, `scripts/paint_sm3ds_textures.py` y `scripts/build_sm3ds_characters.py`.

![Personajes Pokémon Sol y Luna 3DS — Lineup completo](renders/render_sm3ds_chars_lineup.png)
![Personajes Pokémon Sol y Luna 3DS — Primeros planos](renders/render_sm3ds_chars_closeups.png)
![NPC Guía de Bus — Turnaround 4 vistas](renders/render_bus_driver_turnaround.png)
![NPC Guía de Bus — Retrato 3/4](renders/render_bus_driver_closeup.png)
![Los 3 personajes en la parada de Sakae-machi](renders/render_bus_driver_street.png)

### 7. Escenas jugables en Godot 4 (GL Compatibility / 3DS)
- `project.godot` — Proyecto **Godot 4.3+ / 4.8** con renderizador `gl_compatibility`, sombras direccionales `4096×4096` suaves y escena principal **`res://godot/nagoya_district.tscn`**.
- `godot/nagoya_district.tscn` (escena principal **Circuito Urbano Cerrado de Nagoya — 355 m**) + `godot/nagoya_district_controller.gd`:
  - Ensamblada con `scripts/nagoya_arch_kit.py`, `scripts/nagoya_authentic_pack.py`, `scripts/paint_nagoya_authentic_textures.py`, `scripts/nagoya_loop_extension.py`, `scripts/harmonize_nagoya_art_direction.py` y `scripts/build_nagoya_dense_district.py` (`assets/scene_nagoya_district/scene_nagoya_district.glb` / `.blend`), texturas PBR CC0 armonizadas con filtrado bilateral, Vertex Color AO horneado (`COLOR_0`), follaje *alpha-cutout* (`ALPHA_SCISSOR`), sombreado unificado `DIFFUSE_BURLEY` y **3 cielos reales fotografiados CC0 `2K` HDRI** (`sunflowers_puresky`, `kloppenheim_06_puresky`, `kloppenheim_07_puresky`).
  - **Variedad real de rutas de bus de Nagoya (*Taikō-dōri / Ōmiyachō / Sakae*):** oficinas de ladrillo terracota y muro cortina plateado, clínicas *Shōwa* con banda azul y entradas acristaladas profundas visibles, *mansions* de baldosa rosa y bicolor blanco/pizarra, **izakaya tematizado de Sakae (`大衆酒場 餃子のかっちゃん`)** con doble fila de farolillos *chōchin*, *noren* blanco y cartel de azotea, **edificio blanco *zakkyo-biru* (`雑居ビル`)** con escalera exterior de hormigón, 5 rótulos apilados y taberna de esquina (`大黒`), **edificio en obras (*kōji-chū*)** con malla blanca *yōjō-shīto*, viseras azules *asagao* a 45° y grúa naranja, solar **Coin Parking 24h**, viviendas modernas *Shōwa* y adosados 3F, **4 paradas municipales auténticas (`1 栄`, `2 太閤通`, `3 大宮町`, `4 桜通東`)**, asfalto municipal japonés limpio sin grietas repetitivas, flechas azules puntuales de carril bici (*自転車ナビライン*), vallas oscuras de acera, aparcabicis (`駐輪場`), contenedores de basura con cajas de cerveza rojas, banderas *nobori* (`のぼり旗`), postes con bandas reflectantes y red aérea densa de cableado.
  - Circuito completo de **355 m** con anillo exterior de horizonte urbano de Nagoya, prolongaciones de calzada en cruces, 4 intersecciones semaforizadas (*shingōki*), **4 paradas de bus** (`1 栄・広小路`, `2 太閤通`, `3 大宮町`, `4 桜通東`), avenida norte de 4 carriles con mediana y **puente peatonal (*hodōkyō*)**, **bulevar sur Osu con paso a nivel ferroviario (*fumikiri*, `踏切`)**, comisaría *kōban*, 2 *konbinis* con parking frontal, parque de barrio y templo/santuario.
  - **Ciudad viva en tiempo real:** tráfico bidireccional continuo (**2 autobuses municipales `NS-355`** en sentidos opuestos + **6 vehículos esculpidos** — Taxi Crown, Suzuki Lapin y Crown Sedán — con **giro físico real de las 4 ruedas y dirección en las ruedas delanteras al tomar curvas** más control de distancia de seguridad) y **6 peatones patrullando** con animación `Walk_Loop`, además de los 3 NPCs en la parada de Sakae.
  - `G`: activar/salir de **Godmode (cámara libre 6-DOF 360°)** (`WASD` volar en la dirección de mira, `E`/`Espacio` subir, `Q` bajar, arrastrar clic izq./der. o `M` bloqueo de ratón para rotar 360°, `Shift`/`Ctrl` y rueda para velocidad, `T` teletransportar al Bus, `H` ocultar HUD).
  - `C`: alternar entre **8 cámaras** (`Avenida 4 Carriles`, `Cabina Bus (Loop)`, `Circuito Aéreo`, `Puente Peatonal`, `Callejón Sin Acera`, `Konbini y Templo`, `Fumikiri Sur`, `Seguir Bus`).
  - `1` / `2` / `3`: **Día Natural**, **Ocaso Japonés** y **Noche Urbana**. `B`: pausar/reanudar bus. `R`: `1080p` / `720p` / `400×240` (3DS). `F11`: pantalla completa.
- `godot/sakae_pilot_block.tscn` + `godot/pilot_controller.gd` — Manzana Piloto Hero Block (`Machiya` + `Kissa`).
- `godot/pokemon_main_street.tscn` (**Sakae-machi Main Street x3**) + `godot/main_street_controller.gd`:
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
