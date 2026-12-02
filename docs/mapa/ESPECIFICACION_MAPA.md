# Especificación del mapa: el Gran Continente

> **Escala decidida el 2026-12-02: 50 × 37,5 km**, la misma que el generador 3D (`docs/GranContinente.md`, que sigue `docs/Encargo_Mapa3D_GranContinente.md`).
> **Reparto:** el **relieve, el suelo y los asentamientos** los fija el generador y su encargo (manda en caso de duda). Este documento añade la **rejilla de referencia**, los **límites de cada zona** y **qué árboles y assets van en cada región**.

Este documento dice qué hay que construir en el mapa del juego para que sea una recreación fiel de la imagen de referencia: zonas, límites, alturas, suelo y árboles de cada región.

| Archivo | Para qué |
|---|---|
| `SourceAssets/GranContinente/Mapa_Gran_Continente.jpg` | Imagen original (compartida con el generador 3D) |
| `docs/mapa/mapa_rejilla.jpg` | Imagen con rejilla de 1 km y 5 km, coordenadas y escala |
| `docs/mapa/mapa_zonas.jpg` | Lo mismo + contorno numerado de cada zona y los lugares (puntos amarillos) |
| `docs/mapa/zonas.json` | **Los datos**: costa, polígono de cada zona, alturas, árboles y lugares, para scripts (por ejemplo, PCG de árboles) |
| `Tools/mapa_rejilla.py` | Vuelve a dibujar las dos imágenes a partir de `zonas.json` |

---

## 1. Escala y coordenadas

- El mapa mide **50 km de este a oeste y 37,5 km de norte a sur**. La escala es uniforme: el dibujo se respeta tal cual, sin achatarlo. El continente ocupa unos **1.300 km²**.
- Rejilla gruesa de 5 km con celdas **A–J** (oeste → este) y **1–8** (norte → sur); la fila 8 mide solo 2,5 km. Ejemplo: el portal está en **F4/F5**.
- En la imagen de referencia (2000 × 1500), cada píxel son **25 m**.
- En Unreal, **X+ es el este** y **Y+ es el sur**. El landscape lo crea el generador: mide 50 × 38 km (los últimos 500 m del sur son mar). La esquina del mapa se lee **siempre del actor Landscape real** (ver `docs/GranContinente.md`). 1 km = 100.000 unidades.
- El nivel del mar es Z = 0. Alturas desde −238 m (fondo del mar exterior) hasta 2.610 m (cumbres del norte).

> ⚠️ **Tamaño.** 1.300 km² es enorme: unas 15 veces el mapa de *Zelda: Breath of the Wild*. Cruzarlo corriendo de punta a punta lleva casi 2 horas. Es lo que pide el encargo (ciudades a tamaño real y mucho espacio para escenas). Todo se genera por script (relieve, materiales y árboles con PCG, el sistema de generación procedural de Unreal), pero conviene pensar en monturas, planeo largo o viaje rápido.

---

## 2. Zonas

Prioridad cuando dos zonas se pisan: **agua > zonas pequeñas (pantano, costas, isla) > zonas grandes**. Entre zonas de tierra, la transición se mezcla en 300–800 m (suelo y árboles), salvo en acantilados y bordes de volcán, que son cortes bruscos.

Las alturas copian las del encargo del generador (sección 4).

| # | Zona | Celdas | km² | Altura (m) | Relieve | Suelo | Árboles y vegetación |
|---|---|---|---|---|---|---|---|
| 1 | Glaciar helado | B1–D2 | 66 | 60–300 | Cúpula de hielo con lago helado y grietas | Hielo, nieve compacta, caminos de hielo | Ninguno |
| 2 | Cordillera nevada del norte | D1–I2 | 145 | 300–**2.610** | Cadena de picos este-oeste; cumbres de 2.000–2.610 m en la franja norte; faldas hacia el sur | Roca y nieve | Pinar nevado denso en las faldas |
| 3 | Llanura nevada | C2–H3 | 63 | 140–350 | Llano ondulado | Nieve | Coníferas nevadas muy dispersas |
| 4 | Región volcánica | B2–E4 | 56 | 100–**2.250** | 6 conos de 900–2.250 m con cráter; coladas de lava al sur | Roca volcánica, lava, ceniza | Ninguno (árboles quemados en el borde) |
| 5 | Montañas rocosas del oeste | A3–C4 | 39 | 200–**1.500** | Macizo de picos afilados con un valle interior | Arenisca clara, hierba en valles | Palmeras dispersas en los valles |
| 6 | Gran pinar central | D2–G4 | 108 | 110–250 | Colinas suaves con claros | Hierba verde oliva | **Coníferas, muy denso** |
| 7 | Bosque de cerezos | F3–J5 | 94 | 30–350 | Meseta que acaba en un acantilado con cascada (sureste) | Hierba intensa con pétalos | **Cerezos rosas y arces rojos**, densos; algún árbol amarillo |
| 8 | Pradera del este | H3–J4 | 42 | 30–150 | Colinas suaves | Hierba clara | Caducifolios muy dispersos, flores |
| 9 | Mar interior | D4–G6 | 77 | −60–0 | Agua poco profunda, orillas suaves | Agua azul clara | Juncos en la orilla |
| 10 | Isla del portal | E4–F5 | 21 | 0–15 | 5 islotes llanos dentro de un anillo de energía | Un islote por región (nieve, bosque, pradera, desierto y centro) | Según el islote |
| 11 | Selva del oeste | A3–E6 | 186 | 55–200 | Llano con ríos que bajan al oeste | Tierra húmeda, hierba oscura | **Árboles tropicales muy densos** + palmeras, helechos |
| 12 | Pantano | B5–C5 | 17 | 1–3 | Encharcado | Agua turbia, barro | Árboles de pantano, juncos |
| 13 | Bosque frondoso del este | F4–J7 | 138 | 30–150 | Colinas suaves, claros cultivados | Hierba de bosque | **Caducifolios muy densos** (aliso, carpe, haya) |
| 14 | Ciudades de la costa este | J4–J6 | 23 | 2–40 | Costa baja con muelles | Empedrado | Ninguno |
| 15 | Sabana otoñal | C5–E8 | 106 | 30–150 | Llano con lomas | Tierra naranja, hierba seca | Árboles otoñales/acacias en hileras y bosquetes |
| 16 | Cañón rojo | E5–G6 | 37 | 140–330 | Meseta de ~330 m con gargantas de hasta 190 m y terrazas | Roca roja estratificada | Árboles muertos en el borde norte |
| 17 | Bosque muerto | F5–H7 | 30 | 20–120 | Lomas suaves | Tierra seca agrietada | Árboles muertos, densidad media |
| 18 | Desierto | E6–H8 | 117 | 25–110 | Dunas de 25–110 m; oasis hundido | Arena clara | Palmeras solo en el oasis; cactus dispersos |
| 19 | Pueblos de la costa sur | D7–F8 | 19 | 2–30 | Costa baja | Arena y madera | Ninguno |

Las coordenadas exactas de cada zona y de cada lugar están en `zonas.json`.

---

## 3. Montañas y relieve

El detalle (forma de cada pico, erosión, cráteres, terrazas del cañón, cascada) lo define el encargo del generador, en sus secciones 3 y 4, y lo produce `Tools/generador_mapa/`. Resumen para orientarse en la rejilla:

- **Cordillera nevada (2):** cresta oeste-este por la franja norte (filas 1–2), con cumbres de 2.000–2.610 m. Castillo en **I1**, cueva en **D1**, aldea minera en **F2**.
- **Volcanes (4):** 6 conos de 900–2.250 m en **B2–D3**, con coladas de lava hacia el sur.
- **Montañas del oeste (5):** macizo de 200–1.500 m con el templo en el valle interior (**B3**).
- **Acantilado de los cerezos (7):** la meseta cae hacia el bosque del este, con la cascada en **I4**.
- **Cañón rojo (16):** meseta de unos 330 m cortada por gargantas de hasta 190 m, con terrazas.
- **Mar:** hasta −238 m en el exterior y −60 m en el mar interior.

---

## 4. Desierto y cañón: heightmaps de Fab

Para el **desierto (18)**, el **cañón rojo (16)** y, si encaja, el **bosque muerto (17)**, se usa el pack **"20 Heightmaps 4K + Auto-landscape materials"** (ya aprobado en `ASSETS.md`, pendiente de añadir desde Fab):

- dunas: se elige el heightmap de dunas, se escala a 25–110 m y se repite (*tile*) dentro del polígono del desierto, mezclándolo con el terreno base en los bordes;
- cañón: un heightmap de mesetas/cañón escalado a 140–330 m dentro del polígono del cañón;
- el generador 3D ya hace dunas y cañón por su cuenta: el pack de Fab sirve para **añadir detalle** encima, no para sustituirlo;
- el **oasis** (F6) se hunde unos 10 m, con agua en el centro;
- su material automático (*auto-landscape*) pinta arena o roca según la pendiente en esas zonas.

---

## 5. Árboles por zona: qué tenemos y qué falta

| Tipo de árbol | Zonas | ¿Lo tenemos? |
|---|---|---|
| Caducifolio (aliso, carpe, haya) | 13, 8 | **Sí**: Black Alder (`/Game/Assets/Fab/BlackAlder`) y Hornbeam (`/Game/Megaplant_Library`). Falta el Beech (aprobado) |
| Flores, helechos, hierba | 13, 8, 6, 11 | **Sí**: Poly Haven (`/Game/Assets/PolyHaven`) |
| Coníferas (pino, abeto) normales y nevadas | 6, 2, 3 | **No.** Buscar en Fab (Megascans): "spruce", "pine", "fir" |
| Cerezo rosa, arce rojo | 7 | **No.** Buscar en Fab: "cherry blossom", "japanese maple" |
| Tropicales y palmeras | 11, 5, 18 (oasis) | **No.** Buscar en Fab: "palm", "tropical tree", "jungle" |
| Árboles de pantano | 12 | **No.** Fab: "swamp tree", "mangrove", "cypress" |
| Otoñales / acacias | 15 | **No.** Fab: "acacia", "autumn tree" |
| Árboles muertos y cactus | 16, 17, 18 | **No.** Fab: "dead tree", "cactus" |

Notas:
- Los assets de Megascans son **realistas** y el juego es **estilo anime**. Si queréis el estilo del dibujo, conviene buscar packs *stylized* (por ejemplo el *Stylized Forest Sample*, pendiente de aprobar). Es mejor decidirlo antes de añadir muchos.
- Cada asset nuevo se apunta en `ASSETS.md` antes de usarlo.
- Densidades orientativas por hectárea: "muy alta" 150–300, "alta" 80–150, "media" 30–80, "baja" 5–30, "muy baja" < 5.

---

## 6. Cómo se va a generar (orden de trabajo)

1. **Relieve:** lo hace el generador 3D (`Tools/generador_mapa/`), que crea el *heightmap* (imagen de alturas en 16 bits, 6351 × 4827, un punto cada 7,87 m) según su encargo. Los heightmaps de Fab de la sección 4 añaden detalle después.
2. **Landscape:** `Scripts/Python/gran_continente.py` lo importa en el nivel `L_GranContinente` con World Partition (ver `docs/GranContinente.md`).
3. **Materiales:** una máscara por zona (*weightmap*) pinta el suelo de cada región (nieve, hielo, roca volcánica, arena, hierba…). El generador ya produce las de suelo.
4. **Agua:** el mar exterior, el mar interior, el pantano, los ríos de la selva y el oasis, con el plugin *Water* de Unreal.
5. **Árboles y vegetación:** un grafo PCG por zona, que usa la máscara de esa zona, la densidad de la sección 5 y reglas de pendiente (nada en pendientes > 35°; en montaña, solo en las faldas).
6. **Lugares:** un `LugarDescubrible` en cada punto amarillo de `mapa_zonas.jpg` (están en `zonas.json`, campo `lugares`). Los pueblos y edificios se construyen después.
7. **Revisión:** captura cenital de cada celda de 5 km, comparada con la misma celda de `mapa_rejilla.jpg`.

Los pasos 1–3 ya los cubre el generador. El paso 5 (árboles) necesita los árboles que faltan de la sección 5 y usará los polígonos de `zonas.json`.

---

## 7. Decisiones pendientes

- [x] Escala: **50 × 37,5 km** (decidido el 2026-12-02).
- [ ] ¿Estilo realista (Megascans) o *stylized* (anime) para los árboles y el suelo?
- [ ] Añadir desde Fab el pack de heightmaps y los árboles que faltan (sección 5).
