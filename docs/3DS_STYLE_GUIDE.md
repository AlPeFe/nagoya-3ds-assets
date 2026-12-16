# Guía de Estilo y Pipeline Técnico — Nintendo 3DS (PICA200)

Este documento define las normas artísticas y técnicas para los assets 3D de este proyecto, enfocados a ejecutarse en **hardware real de Nintendo 3DS** (ej. `citro3d` / `devkitARM` o motores ligeros compatibles) con una estética **urbana japonesa seria, atmosférica y creíble**.

---

## 1. Dirección Artística (Seria y Realista-Estilizada)

### Referencias clave
- ***Tokyo Bus Annai 2* (PS2, 2005) — referencia principal del reboot.** Tokio de 2005, rutas
  reales de Toei Bus (反96, 早81, 上23), Hino Blue Ribbon con librea crema/verde *knuckle*,
  paradas con nombre, tráfico y peatones densos, circulación por la izquierda. Ver
  [`.agents/skills/3d-environment/references/tokyo-bus-annai-2.md`](../.agents/skills/3d-environment/references/tokyo-bus-annai-2.md).
- *Tokyo Bus Guide* (Dreamcast, 1999) y su decomp pública
  [`lhsazevedo/tbg-decomp`](https://github.com/lhsazevedo/tbg-decomp) — estructura de rutas,
  paradas, objetos, penalizaciones y cámaras.
- *Shin Megami Tensei IV* (3DS) — arquitectura urbana japonesa sobria, paletas desaturadas y atmósfera realista con bajo poligonaje.
- *Tetsudou Nippon! Rosen Tabi* / *A-Train 3D* (3DS) — transporte público japonés reconocible, limpio y bien proporcionado.
- *Shenmue* / *Yakuza* (era clásica) — barrios residenciales con detalle cotidiano (cables, bajantes, suciedad de lluvia, máquinas expendedoras, espejos de esquina).
- **Personajes:** canon único punto 5 (`3d-character`): semi-chibi 4.6–4.9 cabezas, rostro
  esculpido, cuerpo continuo, `DIFFUSE_BURLEY`. **Cel-shading y contornos de tinta
  retirados** (antiguo bloque 6); no usar.

### Qué SÍ hacemos
- **Paletas realistas y desaturadas:** grises cálidos, areniscas, madera envejecida, asfalto con rodadas, teja carbón, follaje verde oliva oscuro. El color saturado se reserva **solo** a elementos reales que destacan en una calle japonesa (buzón rojo `〒`, franja azul del bus de Nagoya, pavimento táctil amarillo gastado, espejo naranja).
- **Desgaste sutil en textura:** chorretones verticales de lluvia bajo aleros y balcones, oscurecimiento en la base de muros (*ground grime*), juntas de dilatación en aceras y grano en el asfalto.
- **Ventanas creíbles:** vidrio oscuro con sugerencia de persianas/cortinas interiores y reflejo suave del cielo; nunca rectángulos amarillos planos.
- **Iluminación atmosférica real:** sol bajo de tarde o luz de anochecer con farolas cálidas, proyectando sombras claras sobre la calzada, balcones y fachadas.

### Qué EVITAMOS
- **Sin contornos *cartoon* (`Solidify` / *inverted-hull*):** duplican el número de triángulos en hardware real y dan aspecto infantil/cómic.
- **Sin cel-shading (`DIFFUSE_TOON`) ni personajes cartoon/chibi:** el único canon es el
  punto 5 semi-chibi realista; el estilo Pokémon cel-shading quedó retirado.
- **Sin colores "pop" ni proporciones *chibi*:** nada de árboles fucsia/neón ni bloques planos sin textura.
- **Sin repetición de puertas/ventanas/fachadas:** aplicar las reglas pass/fail de
  [`.agents/skills/3d-environment/references/city-density-and-variety.md`](../.agents/skills/3d-environment/references/city-density-and-variety.md).
- **Sin anacronismos:** el reboot es Tokio 2005 (sin smartphones, QR, logos o pantallas de la era Reiwa).
- **Sin mapas PBR costosos en tiempo real:** en PICA200 no usamos mapas *metallic/roughness/normal* 4K; toda la riqueza visual vive en **albedo bien pintado + *lightmap/Vertex AO* horneado + emisivo puntual**.

---

## 2. Presupuesto de Hardware Real (PICA200 / Citro3D)

La GPU **DMP PICA200** de Nintendo 3DS dispone de **6 MB de VRAM** y trabaja a **400×240 px** (por ojo en modo 3D estereoscópico). Para mantener 30–60 FPS estables:

| Categoría | Triángulos recomendados | Textura (PoT) | Draw Calls | Formato 3DS (`tex3ds`) |
| :--- | :--- | :--- | :--- | :--- |
| Vehículo héroe (Bus / Tren) | 800 – 1.400 tris | `256×256` o `512×512` | 1 – 2 | `ETC1` (opaco) / `ETC1A4` |
| Edificio residencial (2–4F) | 300 – 800 tris | Compartido en atlas `512×512` | 1 | `ETC1` |
| Props callejeros (agrupados) | 400 – 1.000 tris | Compartido en atlas `512×512` | 1 | `ETC1` |
| Escena de barrio completa | 3.000 – 8.000 tris | 2 – 3 atlas `512×512` máx. | < 15 | `ETC1` + Lightmap `256×256` |

### Reglas de exportación
1. **Unidades y ejes:** escala real en metros, eje **Y arriba** (estándar glTF 2.0), base apoyada en `Y = 0` y centrado en `X/Z` para módulos reutilizables.
2. **Texturas siempre potencia de dos (PoT):** `128`, `256` o `512`. Nunca `4096×4096` (un solo mapa 4K RGBA ocupa 64 MB, más de 10× toda la VRAM de la 3DS).
3. **Caras ocultas eliminadas:** borrar caras inferiores de edificios/bajos no visibles para ahorrar *fill-rate*.

---

## 3. Estrategia de Iluminación para Hardware Real (Baking en Blender)

El secreto para que un juego de 3DS parezca una escena real sin sombras dinámicas pesadas es **hornear (*bake*) la iluminación de Cycles**:

1. **Iluminar la escena en Blender Cycles** (como en `scene_nagoya_serious_3ds.blend`):
   - Sol direccional bajo + cielo urbano + farolas puntuales.
2. **Horneado (*Baking*) para PICA200:**
   - **Opción A — Lightmap (`256×256` o `512×512`, UV2):** hornear *Diffuse Indirect + Direct + AO* a una segunda capa UV y multiplicarla en una etapa **TEV** del PICA200 (`TEX0 * TEX1`). Ideal para arquitectura y asfalto (conserva las sombras exactas de aleros, balcones y cables).
   - **Opción B — Vertex Colors (`COLOR_0`):** hornear *Ambient Occlusion* e iluminación por vértice para vehículos móviles (como el bus) que se desplazan por la calle y no pueden usar un *lightmap* estático del suelo.
3. **Elementos emisivos (noche/atardecer):** separar o usar un canal/textura emisiva pequeña (`nagoya_3ds_emissive_512.png`) para faros, letreros LED (`栄 Sakae`), farolas y escaparates, sumada en la última etapa TEV.

---

## 4. Pipeline de Adaptación de Modelos Externos

Para adaptar cualquier modelo `.gltf`/`.glb` de alta densidad (ej. Sketchfab) a nuestro presupuesto 3DS:

1. **Limpieza y centrado:** eliminar nodos vacíos heredados manteniendo transformaciones (`CLEAR_KEEP_TRANSFORM`), centrar en `X/Y` y apoyar la base en `Z = 0` (Blender).
2. **Reducción de geometría preservando UVs:** `Remove Doubles` (`0.002 m`) + modificador `Decimate (COLLAPSE)` con `delimit = {'UV'}` hasta alcanzar el presupuesto (~1.000–1.200 tris para vehículos).
3. **Reducción de texturas:** reescalar a `512×512` / `256×256` con filtro Lanczos, eliminar mapas PBR innecesarios (`metallicRoughness`, `normal`) y conservar solo `albedo` + `emissive` si aplica.
4. **Verificación visual:** renderizar en Blender en proporción **5:3** (pantalla superior de 3DS: `400×240` o `960×576`) antes de dar el asset por válido.

Ver implementación de referencia en `scripts/adapt_bus_3ds.py`.
