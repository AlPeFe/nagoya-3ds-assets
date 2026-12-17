# Nagoya 3DS Assets — Escena Urbana y Bus Municipal (`NS-355 栄`)

Assets 3D, texturas optimizadas y pipeline en **Blender 5.3** diseñados para un proyecto de
estilo **Nintendo 3DS (GPU PICA200)** con dirección artística **urbana japonesa seria y
realista-estilizada** (PSX / Dreamcast / PS2 × 3DS), pensados para ejecutarse en hardware
real sin sobrecarga de geometría ni shaders pesados.

> **Dirección vigente — reboot de *Tokyo Bus Annai 2* (東京バス案内2, PS2 2005).**
> El proyecto evoluciona hacia un reboot de la saga de autobuses de Tokio: bus **Hino Blue
> Ribbon** con librea **Toei Bus**, tres arcos de ruta (shitamachi/patrimonio, oeste
> joven/estación, avenida/oficinas-agua), paradas con nombre y una ciudad densa de 2005.
> El canon técnico y artístico está en
> [`.agents/skills/3d-environment`](.agents/skills/3d-environment/SKILL.md) y
> [`.agents/skills/3d-character`](.agents/skills/3d-character/SKILL.md); la evaluación del
> repo y los cambios de skills están en [`docs/SKILL_POST_EVALUATION.md`](docs/SKILL_POST_EVALUATION.md).
>
> **Personajes:** canon vigente = punto 5 (PSX / Tokyo Bus Guide × 3DS, rostro esculpido
> semi-chibi, `DIFFUSE_BURLEY`). El antiguo bloque **6. Otros Personajes 3DS (Cel-Shading +
> Contorno de Tinta)** queda **retirado** por obsoleto: el punto 5 es superior y coherente
> con la dirección seria. Sus capturas ya no se publican.

---

## Galería vigente

### Distrito urbano actual (últimos PRs)

![Distrito Urbano Denso de Nagoya — Izakaya Tematizado de Sakae (餃子のかっちゃん), Banderas Nobori y Asfalto Limpio](renders/render_nagoya_sakae_themed.png)
![Distrito Urbano Denso de Nagoya — Edificio Zakkyo-Biru Blanco con Escalera Exterior y Aparcabicis 駐輪場](renders/render_nagoya_zakkyo_bikerack.png)
![Distrito Urbano Denso de Nagoya — Oficinas Terracota/Plata, Edificio en Obras (工事中) y Comercio Shōwa](renders/render_nagoya_construction_offices.png)
![Distrito Urbano Denso de Nagoya — Coin Parking 24h, Parada Municipal 3 大宮町 y Línea Naranja](renders/render_nagoya_coinpark_busstop.png)
![Distrito Urbano Denso de Nagoya — Vista Cabina Bus estilo Tokyo Bus Guide (東京バス案内)](renders/render_nagoya_driver_cab.png)
![Distrito Urbano Denso de Nagoya — Circuito Urbano Cerrado de 355 m (Vista Aérea)](renders/render_nagoya_loop_aerial.png)
![Distrito Urbano Denso de Nagoya — Bulevar Sur Osu y Paso a Nivel Ferroviario Fumikiri (踏切)](renders/render_nagoya_south_fumikiri.png)
![Distrito Urbano Denso de Nagoya — Avenida 4 Carriles, Puente Peatonal Hodōkyō, Bus NS-355 y 3 NPCs](renders/render_nagoya_street_overpass.png)
![Distrito Urbano Denso de Nagoya — Vista 3/4 Completa (Mansions, Oficinas, Machiya, Kissa, Parque y Puente)](renders/render_nagoya_34_district.png)
![Distrito Urbano Denso de Nagoya — Callejón Residencial Sin Acera (路側帯) con Muros de Bloques y Portones](renders/render_nagoya_side_lane_walls.png)
![Distrito Urbano Denso de Nagoya — Konbini con Parking Frontal, Parque Infantil y Templo/Santuario](renders/render_nagoya_konbini_temple.png)
![Distrito Urbano Denso de Nagoya — Avenida de 4 Carriles de Noche](renders/render_nagoya_night_avenue.png)

### Vehículos y personajes (canon punto 5)

![Vehículos Japoneses Esculpidos Low-Poly 3DS — Suzuki Lapin, Taxi Crown Comfort y Crown Sedán](renders/render_jp_vehicles_lineup.png)
![Ciudadanos Caminando PSX/3DS (Walk_Loop) — Estudiante Kōkōsei, Vecina de Compras y Senior Ojīsan](renders/render_jp_citizens_lineup.png)
![NPC Adulto PSX / Tokyo Bus Guide × 3DS — Primer plano facial](renders/render_psx3ds_adult_closeup.png)
![NPC Pasajera PSX/3DS — Primer plano facial](renders/render_psx3ds_woman_closeup.png)
![NPC Conductor de Bus PSX/3DS — Primer plano facial](renders/render_psx3ds_driver_closeup.png)

### Prototipo Dreamcast / Shenmue (PR más reciente)

![Prototipo Dreamcast / Shenmue — Diorama 3/4 de tienda Shōwa y parada](renders/render_dc_34_diorama.png)
![Prototipo Dreamcast / Shenmue — Parada de bus a pie de calle](renders/render_dc_closeup_busstop.png)
![Prototipo Dreamcast / Shenmue — Fachada comercial con luz diurna brillante](renders/render_dc_street_shenmue.png)

---

## Contenido del Repositorio

### 1. Vehículos Japoneses Esculpidos Low-Poly 3DS (`NS-355` + Tráfico Urbano)
- **Nagoya City Bus (`NS-355 栄 Sakae`)** — `assets/bus_nagoya_ns355/`:
  - **Optimización para 3DS:** reducido de **4.080 → 1.142 triángulos** (`-72%`, preservando costuras UV y silueta), **1 único *draw call***, centrado en el origen con ruedas en `Y = 0`.
  - **Texturas:** convertidas de tres mapas `4096×4096` (~192 MB VRAM) a variantes potencia de dos:
    - `nagoya_bus_3ds_512.glb` + `nagoya_3ds_512.png` (`512×512`, 75 KB — *3DS HD / vehículo protagonista*).
    - `nagoya_bus_3ds_256.glb` + `nagoya_3ds_256.png` (`256×256`, 35 KB — *presupuesto VRAM PICA200 estricto*).
    - `nagoya_3ds_emissive_512.png` (`512×512`, 4 KB — letrero LED `栄 Sakae`, faros y pilotos).
  - **Nota de reboot:** el `NS-355` azul de Nagoya se conserva como base técnica y autobús de otra ciudad; el bus objetivo de Tokyo Bus Annai 2 es un **Hino Blue Ribbon con librea Toei** (crema + franja verde *knuckle*), definido en [`tokyo-bus-annai-2.md`](.agents/skills/3d-environment/references/tokyo-bus-annai-2.md).
- **Flota de Tráfico Urbano Esculpida** — `assets/vehicles_jp_3ds/` (`scripts/build_jp_vehicles_3ds.py`, misma factura Dreamcast/PS2/3DS que el bus, sin placeholders cúbicos, orientación unificada `-X` y ruedas en `Z = 0`):
  - `veh_jp_lapin_3ds.glb` — Kei-car retro inspirado en *Suzuki Alto Lapin* (carrocería verde salvia, techo abombado crema, faros redondos con aro cromado, matrícula kei amarilla).
  - `veh_jp_taxi_crown_3ds.glb` — Taxi japonés clásico *Crown Comfort* (azul marino, franja ajedrezada amarillo/blanco, **espejos cromados sobre aleta**, farolillo de techo *andon* luminoso, cartel rojo `空車` y matrícula comercial verde).
  - `veh_jp_crown_sedan_3ds.glb` — Sedán ejecutivo civil *Toyota Crown* (plata perlado metálico, parrilla cromada de lamas, llantas de 5 radios y matrícula privada blanca).
  - **Ruedas funcionales:** desde `152b12a`, los 4 pivotes `Wheel_FL/FR/RL/RR` giran y las ruedas delanteras dirigen en Godot 4 (`EULER_ORDER_YXZ`).

### 2. Distrito Urbano Actual (`scene_nagoya_district`)
Ubicado en `assets/scene_nagoya_district/` y ensamblado con `scripts/nagoya_arch_kit.py`, `scripts/nagoya_authentic_pack.py`, `scripts/paint_nagoya_authentic_textures.py`, `scripts/paint_nagoya_weathered_facades.py`, `scripts/nagoya_loop_extension.py`, `scripts/harmonize_nagoya_art_direction.py`, `scripts/clean_nagoya_asphalt.py` y `scripts/build_nagoya_dense_district.py`:

- **Circuito de 355 m** con avenida norte de 4 carriles y mediana, puente peatonal (*hodōkyō*), bulevar sur Osu con paso a nivel (*fumikiri*, `踏切`), comisaría *kōban*, 2 *konbinis* con parking frontal, parque de barrio, templo/santuario, anillo exterior de skyline y 4 paradas municipales (`1 栄`, `2 太閤通`, `3 大宮町`, `4 桜通東`).
- **Variedad real de edificios (13 tipologías) y rutas de bus de Nagoya (*Taikō-dōri / Ōmiyachō / Sakae*):** oficinas de ladrillo terracota y muro cortina plateado, clínicas *Shōwa*, *mansions* de baldosa rosa y bicolor, viviendas modernas *Shōwa*, adosados 3F, **izakaya tematizado de Sakae (`大衆酒場 餃子のかっちゃん`)**, **zakkyo-biru blanco** con escalera exterior y rótulos apilados, **edificio en obras (*kōji-chū*)** con malla *yōjō-shīto*, viseras azules *asagao*, valla *karikakoi* y grúa naranja, **Coin Parking 24h**.
- **Últimos PRs integrados:** 9 sets PBR de fachada desgastada con juntas, cocción de baldosa variada y suciedad *amadare* (`3d8706f`); corrección de oclusión de puertas/escaparates en las 13 tipologías + puertas automáticas de lobby y escaparate de konbini (`bbeaa38`); ruedas giratorias/direccionales, asfalto limpio sin grietas, izakaya de Sakae, zakkyo-biru, aparcabicis, cubos, nobori y flechas azules de carril bici (`152b12a`).
- **Mobiliario y detalle:** asfalto municipal japonés limpio (`plain` / `2lane` / `sidelane`), bloques táctiles *tenji*, alcantarillas, señales japonesas nítidas, postes *denchū* con transformadores y red aérea, espejo convexo *kābu mirā*, buzón `〒`, expendedoras, aparcabicis (`駐輪場`), cubos con cajas rojas, banderas *nobori*, vallas y pasos de cebra.
- **Iluminación y materiales:** Vertex Color AO (`COLOR_0`), follaje *alpha-cutout*, mapas PBR armonizados con filtrado bilateral, 3 cielos HDRI CC0 2K (`sunflowers_puresky`, `kloppenheim_06`, `kloppenheim_07`) y `DIFFUSE_BURLEY` unificado con el bus y los NPCs.
- **Vida en tiempo real:** 2 autobuses `NS-355` en sentidos opuestos, 6 vehículos esculpidos con ruedas físicas y control de distancia, y 6 peatones patrullando con `Walk_Loop`, además de los 3 NPCs en la parada de Sakae.

QA de oclusión de puertas/escaparates (evidencia de `bbeaa38`):

![QA puertas konbini](renders/render_qa_doors_konbini.png)
![QA puertas mansion](renders/render_qa_doors_mansion.png)
![QA puertas office/clinic](renders/render_qa_doors_office_clinic.png)

### 3. Personajes Vigentes — PSX / Tokyo Bus Guide × Nintendo 3DS (canon punto 5)

Construidos con el skill reutilizable [`.agents/skills/3d-character`](.agents/skills/3d-character/SKILL.md) (**rostro humano semipoligonal** con cuencas oculares, nariz 3D, labios, mandíbula y orejas esculpidas, UV continua y texturas pintadas a mano, sobre **cuerpos semi-chibi 3DS de ~4.6–4.9 cabezas** continuos, sin bolas de unión, riggeados y sombreados con `DIFFUSE_BURLEY` en Godot 4):

- **Parada de Bus (`Idle_Stand`):**
  - **`assets/npc_nagoya_adult_psx3ds/npc_nagoya_adult_psx3ds.glb`** (`1.68 m`) — Adulto urbano con americana azul pizarra, camisa, corbata, pantalón de lana carbón y derby.
  - **`assets/npc_nagoya_woman_psx3ds/npc_nagoya_woman_psx3ds.glb`** (`1.60 m`) — Pasajera con melena bob castaña, abrigo camel de solapas, jersey crema con colgante, pantalón carbón y mocasines.
  - **`assets/npc_nagoya_driver_psx3ds/npc_nagoya_driver_psx3ds.glb`** (`1.70 m`) — Conductor municipal estilo *Tokyo Bus Guide* con gorra de visera (banda jade, ribetes dorados y emblema), uniforme azul marino, tarjeta identificativa, brazalete `TOKYO BUS バス案内`, galones en puños y guantes blancos.
- **Ciudadanos caminando (`Walk_Loop` de 32 fotogramas, `scripts/build_psx3ds_city_citizens.py`):**
  - **`assets/npc_jp_student_psx3ds/npc_jp_student_psx3ds.glb`** (`1.57 m`) — Estudiante *kōkōsei* con americana azul marino, escudo y botones dorados, corbata a rayas, pantalón carbón y maletín.
  - **`assets/npc_jp_shopper_psx3ds/npc_jp_shopper_psx3ds.glb`** (`1.59 m`) — Vecina de compras con cárdigan verde oliva, blusa marfil, pantalón índigo y bolsa de lona.
  - **`assets/npc_jp_elder_psx3ds/npc_jp_elder_psx3ds.glb`** (`1.63 m`) — Señor mayor *ojīsan* con pelo canoso a capas, chaqueta de tweed avena, polo verde azulado y pantalón topo.
- **Reparto y multitud para Tokyo Bus Annai 2:** arquetipos, uniformes Toei, props de 2005, LOD/billboards y reglas anti-clon en [`tokyo-bus-annai-2-cast.md`](.agents/skills/3d-character/references/tokyo-bus-annai-2-cast.md).
- Scripts reproducibles: `scripts/build_psx3ds_adult_npc.py`, `scripts/build_psx3ds_new_cast.py` y `scripts/build_psx3ds_city_citizens.py`.

Turnarounds de QA:

![Adulto PSX/3DS — turnaround](renders/render_psx3ds_adult_turnaround.png)
![Pasajera PSX/3DS — turnaround](renders/render_psx3ds_woman_turnaround.png)
![Conductor PSX/3DS — turnaround](renders/render_psx3ds_driver_turnaround.png)

### 4. Prototipo Dreamcast / Shenmue (último PR)
Añadido en `3ed8d5e`: diorama de luz diurna brillante con una casa-tienda Shōwa de dos
plantas y esquina, parada de bus, farola, buzón, expendedora y los 3 vehículos low-poly
(`5.170 tris`), con visor Godot 4.8 a `640×480`.
- `assets/scene_dreamcast_test/scene_dreamcast_test.glb` / `.blend` + 13 texturas pintadas.
- `godot/dreamcast_bus_stop_test.tscn` + `godot/dreamcast_bus_stop_controller.gd`.
- Scripts: `scripts/paint_dreamcast_test_textures.py` y `scripts/build_dreamcast_bus_stop_test.py`.
- Se usa como referencia de **día luminoso** y de densidad a ras de suelo; la dirección Tokio
  Bus Annai 2 sigue siendo la norte (ver skill `3d-environment`).

### 5. Audio del Bus (`NS-355`)
Añadido en `0e4b831`, `33e97b6` y `61bfe9f` — `assets/audio/bus_nagoya/`:
- `bus_diesel_idle_loop.wav`, `bus_diesel_load_loop.wav`, `bus_turbo_trans_loop.wav` —
  motor diésel inline-6 modelado físicamente, sincronizado con RPM, marchas y aceleración
  (rango 520–1380 RPM, golpe de hierro fundido, sin clics de ventilador).
- `bus_air_brake_stop.wav`, `bus_door_air_open.wav`, `bus_door_close_depart.wav`,
  `bus_tire_road_loop.wav` y `bus_nagoya_drive_preview.wav`.
- Integración: `godot/bus_engine_audio.gd`.

### 6. Escenas jugables en Godot 4 (GL Compatibility / 3DS)
- `project.godot` — proyecto **Godot 4.3+ / 4.8** con `gl_compatibility`, sombras
  direccionales `4096×4096` suaves y escena principal **`res://godot/nagoya_district.tscn`**.
- `godot/nagoya_district.tscn` + `godot/nagoya_district_controller.gd` — circuito urbano:
  - `WASD` mover cámara; arrastrar/clic para orbitar; `1/2/3` día/ocaso/noche; `B` pausar bus.
  - `C` alternar 8 cámaras (avenida, cabina, aéreo, puente, callejón, konbini/templo,
    fumikiri, seguir bus); `R` resoluciones (1080p/720p/400×240); `F11` pantalla completa.
  - `G` **Godmode** 6-DOF 360° (`WASD` volar, `E`/`Espacio` subir, `Q` bajar, `M` bloquear
    ratón, `T` teletransportar al bus, `H` ocultar HUD).
- `godot/dreamcast_bus_stop_test.tscn` + `dreamcast_bus_stop_controller.gd` — visor 640×480
  del diorama Dreamcast.
- `godot/nagoya_street.tscn`, `godot/pokemon_main_street.tscn`, `godot/pokemon_jp_street.tscn`,
  `godot/sakae_pilot_block.tscn` — escenas históricas conservadas como referencia; ver
  sección Legacy.

### 7. Documentación, skills y pipeline
- **[Guía de Estilo y Hardware 3DS (PICA200)](docs/3DS_STYLE_GUIDE.md)** — dirección
  artística, presupuestos de polígonos/VRAM, lightmapping y flujo de adaptación.
- **[Post-evaluación de skills](docs/SKILL_POST_EVALUATION.md)** — diagnóstico del repo,
  qué se limpió y qué reglas nuevas tienen los skills.
- **Skills canónicos:**
  - [`.agents/skills/3d-environment`](.agents/skills/3d-environment/SKILL.md) — ciudad densa,
    rutas, paradas, variedad anti-repetición, patrimonio, PBR y Godot. Referencias:
    - [`references/tokyo-bus-annai-2.md`](.agents/skills/3d-environment/references/tokyo-bus-annai-2.md) — north star: saga, 3 rutas reales, Hino Blue Ribbon/Toei, Minkuru, objetos y reglas del decomp `tbg-decomp`.
    - [`references/tokyo-city-districts.md`](.agents/skills/3d-environment/references/tokyo-city-districts.md) — barrios de Tokio y otras ciudades, tipologías, edificios históricos, rótulos.
    - [`references/city-density-and-variety.md`](.agents/skills/3d-environment/references/city-density-and-variety.md) — métricas, fachada, puertas/ventanas, anti-repetición y QA.
    - [`references/world-art-and-lighting.md`](.agents/skills/3d-environment/references/world-art-and-lighting.md) — recetas técnicas Blender/Godot.
  - [`.agents/skills/3d-character`](.agents/skills/3d-character/SKILL.md) — personajes
    punto 5 y reparto Tokyo Bus Annai 2 (incluye
    [`references/tokyo-bus-annai-2-cast.md`](.agents/skills/3d-character/references/tokyo-bus-annai-2-cast.md)).
- `scripts/` — scripts reproducibles en Python/Blender (catálogo completo en el repo;
  los principales del distrito actual están listados en la sección 2).

### 8. Legacy / deprecado (sin capturas)
Se conservan los assets y scripts por valor de referencia, pero **no** son canon ni se
muestran en la galería:
- **Personajes cel-shading Pokémon 3DS** (`assets/characters_bus_wait/`,
  `assets/npc_bus_driver/`, `scripts/sm3ds_char_lib.py`, `scripts/paint_sm3ds_textures.py`,
  `scripts/build_sm3ds_characters.py`, `scripts/build_bus_waiting_characters.py`,
  `scripts/build_npc_bus_driver.py`, `scripts/paint_bus_driver_textures.py`) — **retirados**;
  sustituidos por el canon punto 5. Sus renders antiguos fueron eliminados.
- **Arquetipos base "monigotes"** (`assets/characters_base/`, `scripts/build_character_archetypes_3ds.py`) — calibración de escala; renders retirados.
- **Calle Pokémon 3DS** (`assets/scene_pokemon_jp_3ds/`, `scripts/build_pokemon_jp_3ds_street.py`, `scripts/paint_pokemon_jp_3ds_atlas.py`) — ejercicio de estilo cartoon; retirado de la vitrina.
- **Sakae-machi Main Street x3** y **Sakae Hero Block Pilot** (`assets/scene_pokemon_main_street/`, `assets/scene_sakae_pilot/`, `scripts/street_3x_expansion.py`, `scripts/build_sakae_pilot_block.py`, etc.) — iteraciones previas al distrito nagoya actual; renders retirados.
- **Escena residencial inicial** (`assets/scene_nagoya_street/`) — primera iteración; renders retirados.

---

## Cómo regenerar la escena con Blender

```bash
# 1. Generar el atlas desgastado 512x512 (requiere Python 3 + Pillow)
python3 scripts/paint_nagoya_serious_atlas.py

# 2. Construir los módulos .glb, el archivo .blend y los renders Cycles
blender --background --python scripts/build_nagoya_serious_3ds.py
```

Para el distrito actual, la secuencia completa (texturas PBR → kit → ensamblado → renders)
está en `scripts/paint_nagoya_weathered_facades.py`, `scripts/nagoya_arch_kit.py`,
`scripts/nagoya_authentic_pack.py`, `scripts/nagoya_loop_extension.py`,
`scripts/harmonize_nagoya_art_direction.py` y `scripts/build_nagoya_dense_district.py`.

---

## Créditos y Licencias

- **Nagoya City Bus (`NS-355`):**
  > This work is based on *"Japanese bus 'Nagoya City Bus' (Aichi)"* (https://sketchfab.com/3d-models/japanese-bus-nagoya-city-bus-aichi-37c0a04a7aef4139b6aa037d17e768e5) by **VRC-IW** (https://sketchfab.com/VRC-IW), licensed under **CC-BY-NC-4.0** (http://creativecommons.org/licenses/by-nc/4.0/).
  > Ver `assets/bus_nagoya_ns355/LICENSE_MODEL.txt`. Uso no comercial con atribución obligatoria.
- **Edificios de Nagoya, props urbanos, atlas procedural y scripts:** generados para este proyecto.
- **Referencias de diseño Tokyo Bus Annai 2:** *Tokyo Bus Annai 2* (Success / Voltex, 2005),
  *Tokyo Bus Guide* (Forty Five, 1999) y la decompilación pública
  [`lhsazevedo/tbg-decomp`](https://github.com/lhsazevedo/tbg-decomp) para fines educativos
  y de investigación; no se distribuye código ni assets originales del juego.
