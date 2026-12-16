# Post-evaluación del repo y de los skills (limpieza + Tokyo Bus Annai 2)

Fecha: 2026-12-16. Alcance: revisión de `AlPeFe/nagoya-3ds-assets` tras los últimos PRs
(`3d8706f`, `152b12a`, `bbeaa38`, `78df58a`, `0e4b831`, `33e97b6`, `61bfe9f`, `3ed8d5e`)
y de las skills `.agents/skills/3d-environment` y `.agents/skills/3d-character`.
Este PR **no toca código de juego**: limpia documentación/capturas y mejora las skills con
investigación de Tokyo Bus Annai 2 y del decomp `lhsazevedo/tbg-decomp`.

---

## 1. Diagnóstico del repo

### 1.1 Lo que funciona muy bien (se conserva)
- **Pipeline técnico sólido y reproducible:** Blender 5.3 → glTF → Godot 4 `gl_compatibility`,
  texturas PBR `512×512`, Vertex Color AO `COLOR_0`, follaje alpha-cutout, HDRI 2K CC0, AgX.
- **Distrito Nagoya actual:** 13 tipologías, fachadas PBR desgastadas, puertas/escaparates
  sin oclusión, ruedas giratorias/direccionales, asfalto limpio, mobiliario japonés
  reconocible y renders actualizados por los últimos PRs.
- **Canon de personajes punto 5:** 6 NPCs con rostro esculpido semi-chibi, cuerpo continuo,
  `DIFFUSE_BURLEY`, `Walk_Loop`/`Idle_Stand`; calidad y coherencia muy superiores al bloque 6.
- **Documentación técnica:** `docs/3DS_STYLE_GUIDE.md` y la referencia de entorno ya
  recogen presupuesto PICA200, baking, reglas de oclusión y fuentes CJK.
- **Audio del bus:** modelado físico y sincronizado con RPM/marchas (no estaba reflejado en
  el README; se añadió).

### 1.2 Problemas encontrados
1. **Doble canon artístico en el README.** El bloque **6. Otros Personajes 3DS (Cel-Shading +
   Contorno de Tinta)** contradecía la dirección seria del proyecto y la guía de estilo
   (`docs/3DS_STYLE_GUIDE.md` prohíbe contornos y shaders toon). Además, el propio punto 5
   es superior y ya lo sustituye.
2. **Galería con capturas viejas mezcladas:** la pared de imágenes del README incluía
   renders de la escena residencial inicial, el piloto Sakae, Sakae-machi x3, la calle
   Pokémon, los arquetipos base y personajes cel-shading retirados, presentados como si
   fueran el estado actual. Faltaban, en cambio, renders del último PR (Dreamcast/Shenmue)
   y de los QA de puertas.
3. **README desordenado:** numeración duplicada (`### 4. Documentación` tras `### 7`),
   secciones que ya no aplican y assets de iteraciones pasadas sin marcar como legacy.
4. **Faltaba la identidad Tokyo Bus Annai 2:** el repo nace como assets de Nagoya, pero el
   objetivo declarado es un reboot de la saga. Las skills no describían las 3 rutas reales,
   el bus Hino Blue Ribbon/Toei, la librea knuckle, Minkuru, las reglas de juego, los
   objetos/landmarks del decomp ni la circulación por la izquierda.
5. **Skills fuertes en ejecución técnica, débiles en dirección de ciudad:**
   - No había **catálogo de tipologías** ni **edificios históricos japoneses** (machiya,
     kura, kanban-kenchiku, estaciones Meiji/Taishō, sentō, etc.).
   - No había **métricas de calle/bloque** ni **reglas anti-repetición** para puertas,
     ventanas y fachadas; se mencionaba variedad de pasada, sin regla pass/fail.
   - No había **referencias de barrios** de Tokio (u otras ciudades) ni guía de rótulos de
     época.
   - `3d-character` no prohibía explícitamente el cel-shading retirado, no definía un
     **reparto Tokyo Bus Annai 2** ni una matriz anti-clon, ni una escalera de LOD
     (hero/mid/billboard/pasajero interior) pese a que el decomp demuestra que el original
     usa billboards para multitud e interiores.
6. **Riesgo de repetición visual:** los renders actuales ya muestran mejoras, pero el skill
   no obligaba a auditar puertas/ventanas repetidas ni a variar altura/material/tipología
   entre parcelas vecinas.

---

## 2. Cambios realizados en este PR

### 2.1 Limpieza de capturas y README
- Eliminados **27 renders obsoletos** (escena residencial inicial, piloto Sakae, Sakae-machi
  main street, calle Pokémon, arquetipos base, personajes cel-shading del bloque 6 y
  `render_bus_driver_street` previo al reemplazo de NPCs). Quedan **26 renders vigentes**:
  distrito Nagoya actual, flota, personajes punto 5 (closeups + turnarounds), prototipo
  Dreamcast y QA de puertas.
- README reescrito y ordenado: dirección vigente, galería curada, secciones actualizadas
  (incluye audio y prototipo Dreamcast), documentación/skills, bloque **Legacy/deprecado**
  sin capturas y créditos.
- Retirada total del apartado 6 (cel-shading + contorno de tinta) de la vitrina.

### 2.2 Mejora de `3d-environment`
- `SKILL.md` reescrito: canon Tokyo Bus Annai 2, circulación por la izquierda, variedad
  anti-repetición, patrimonio, métricas, presupuesto y QA de 3 ángulos + cabina.
- Nueva referencia **`references/tokyo-bus-annai-2.md`**: saga Dreamcast/PS2, las 3 rutas
  reales con paradas y carácter, buses y libreas Toei, Minkuru, estructura de curso/paradas,
  flechas de ruta, inventario de objetos/landmarks del decomp (hodōkyō, fumikiri, noria,
  tren, rótulos animados, flota), penalizaciones, cámaras, checklist de aceptación.
- Nueva referencia **`references/tokyo-city-districts.md`**: 16 barrios de Tokio con paleta,
  calle, materiales e hitos; otras 7 ciudades japonesas; catálogo de 27 tipologías con
  dimensiones; catálogo de edificios históricos Edo/Meiji-Taishō/Shōwa con receta 3DS;
  vocabulario de rótulos de 2005; errores prohibidos.
- Nueva referencia **`references/city-density-and-variety.md`**: jerarquía viaria, bloques,
  gramática de fachada, librerías de 14 ventanas y 12 puertas, reglas duras anti-repetición,
  algoritmo determinista, kit de módulos, densidad de vida, luz/época y checklist QA medible.
- `references/world-art-and-lighting.md` enlazado a las nuevas referencias.

### 2.3 Mejora de `3d-character`
- `SKILL.md`: canon explícito punto 5 y **prohibición** del estilo cel-shading/outline;
  nueva **Step 0** de cast brief y matriz anti-clon (3 caras × 3 peinados × 3 colores ×
  props × 2 proporciones, `npc_id` determinista); escalera LOD hero/mid/billboard/pasajero
  interior; QA de reparto; enlaces actualizados (sin `pokemon_main_street` como escena
  canónica).
- Nueva referencia **`references/tokyo-bus-annai-2-cast.md`**: 15 arquetipos de 2005 Tokio
  con uniforme/paleta/props (incluye conductor y guía Toei), reglas anti-clon, presupuesto
  de multitud, escala de bus/interior, set mínimo de animaciones y checklist QA.

### 2.4 Documentación
- Nuevo `docs/SKILL_POST_EVALUATION.md` (este documento).
- `docs/3DS_STYLE_GUIDE.md` actualizado con la dirección Tokyo Bus Annai 2, la librea Toei
  y la nota de estilo de personajes (cel-shading retirado).

---

## 3. Cómo debe usar esto otro agente

1. Leer `README.md` para saber qué existe y qué es legacy.
2. Para construir una zona/ruta: cargar `3d-environment` y leer sus 4 referencias; escribir
   el brief (paso 0) antes de modelar.
3. Para personajes: cargar `3d-character` y su referencia de cast; elegir arquetipos y LOD.
4. Antes de commitear: pasar los checklists de `city-density-and-variety.md` §6,
   `tokyo-bus-annai-2.md` §5.3 y `tokyo-bus-annai-2-cast.md` §6.
5. No volver a introducir personajes cel-shading, capturas de iteraciones viejas ni
   modernidad post-2005.

---

## 4. Verificación de este PR

- [x] Todos los enlaces de imagen del README apuntan a archivos existentes (26/26).
- [x] No quedan renders de personajes cel-shading ni de escenas legacy en `renders/`.
- [x] Las skills referencian los documentos nuevos con rutas relativas válidas.
- [x] No se modifica código de juego, scripts, escenas ni assets 3D; solo documentación,
      skills y capturas obsoletas.
- [x] Referencias externas citadas: `tbg-decomp` (docs/gameplay.md, src), fichas de Tokyo Bus
      Guide 2, listados de paradas Toei, historia oficial de libreas de 都営バス y ficha de
      Minkuru.
