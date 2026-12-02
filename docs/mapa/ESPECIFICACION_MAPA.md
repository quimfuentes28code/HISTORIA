# Especificación del mapa: el Gran Continente

> ⚠️ **Hay dos trabajos sobre este mapa (2026-12-02).** Este documento (rejilla y zonas, escala **50 × 30 km**, pedida por el usuario en el PC) y el generador 3D de `docs/GranContinente.md`, que sigue `docs/Encargo_Mapa3D_GranContinente.md` con escala **50 × 37,5 km** (sin achatar el dibujo).
> **Hasta que el equipo elija una escala, manda el encargo y el generador** (`Tools/generador_mapa/`). Este documento sirve como guía de zonas, árboles y assets por región.

Este documento dice **qué hay que construir** en `L_Mundo` para que el mapa del juego sea una recreación fiel de la imagen de referencia: zonas, límites, alturas, suelo y árboles de cada región.

| Archivo | Para qué |
|---|---|
| `SourceAssets/GranContinente/Mapa_Gran_Continente.jpg` | Imagen original (compartida con el generador 3D) |
| `docs/mapa/mapa_rejilla.jpg` | Imagen con rejilla de 1 km y 5 km, coordenadas y escala |
| `docs/mapa/mapa_zonas.jpg` | Lo mismo + contorno numerado de cada zona y los lugares (puntos amarillos) |
| `docs/mapa/zonas.json` | **Los datos**: costa, polígono de cada zona, alturas, árboles y lugares. Los scripts de generación leen este archivo |
| `Tools/mapa_rejilla.py` | Vuelve a dibujar las dos imágenes a partir de `zonas.json` |

Regla: **`zonas.json` manda.** Si se corrige un límite o una altura, se cambia ahí y se regeneran imágenes y terreno.

---

## 1. Escala y coordenadas

- La imagen completa mide **50 km de este a oeste y 30 km de norte a sur**. El continente ocupa unos **1.050 km²**.
- Rejilla gruesa de 5 km con celdas **A–J** (oeste → este) y **1–6** (norte → sur). Ejemplo: el portal está en **F4**.
- La escala no es uniforme: 12,2 m por píxel en horizontal y 9,8 m en vertical. Para encajar en 50 × 30 km, el dibujo se comprime un ~20 % de norte a sur.
- En Unreal, el **centro de la imagen es (0, 0)**, **X+ es el este** y **Y+ es el sur** (igual que la imagen). Así, la esquina noroeste es (−25 km, −15 km) y la sureste es (+25 km, +15 km). 1 km = 100.000 unidades.
- El nivel del mar es Z = 0. Alturas desde −40 m (fondo del mar interior) hasta 2.800 m (cumbres del norte).

> ⚠️ **Tamaño.** 1.050 km² es enorme: unas 12 veces el mapa de *Zelda: Breath of the Wild*. Cruzarlo corriendo de punta a punta lleva más de 1,5 horas. Se puede hacer porque todo se genera por script (relieve, materiales y árboles con PCG, el sistema de generación procedural de Unreal), pero se recomienda:
> - empezar con un terreno de **8 m entre vértices** (≈ 6.300 × 3.800) para iterar rápido, y pasar a **4 m** al final;
> - pensar en monturas, planeo largo o viaje rápido.
>
> Si preferís un mapa más pequeño, basta con cambiar `ancho_km` y `alto_km` en `zonas.json`: todo lo demás se recalcula.

---

## 2. Zonas

Prioridad cuando dos zonas se pisan: **agua > zonas pequeñas (pantano, costas, isla) > zonas grandes**. Entre zonas de tierra, la transición se mezcla en 300–800 m (suelo y árboles), salvo en acantilados y bordes de volcán, que son cortes bruscos.

| # | Zona | Celdas | km² | Altura (m) | Relieve | Suelo | Árboles y vegetación |
|---|---|---|---|---|---|---|---|
| 1 | Glaciar helado | C1–D2 | 53 | 5–60 | Llano, lago helado con grietas | Hielo, nieve compacta, caminos de hielo | Ninguno |
| 2 | Cordillera nevada del norte | D1–I2 | 116 | 300–**2.800** | Cadena de picos este-oeste; cumbres de 2.200–2.800 m en la franja norte; faldas hacia el sur | Roca y nieve | Pinar nevado denso en las faldas |
| 3 | Llanura nevada | C2–H3 | 51 | 20–120 | Llano ondulado | Nieve | Coníferas nevadas muy dispersas |
| 4 | Región volcánica | B2–E3 | 45 | 100–**1.800** | Volcán principal de 1.800 m con cráter + 3–4 conos de 600–1.000 m; coladas de lava al sur | Roca volcánica, lava, ceniza | Ninguno (árboles quemados en el borde) |
| 5 | Montañas rocosas del oeste | A2–C3 | 31 | 150–**1.400** | Macizo de picos afilados con un valle interior | Arenisca clara, hierba en valles | Palmeras dispersas en los valles |
| 6 | Gran pinar central | E2–G3 | 86 | 20–250 | Colinas suaves con claros | Hierba verde oliva | **Coníferas, muy denso** |
| 7 | Bosque de cerezos | F3–I4 | 75 | 30–350 | Meseta que acaba en un acantilado con cascada (sureste) | Hierba intensa con pétalos | **Cerezos rosas y arces rojos**, densos; algún árbol amarillo |
| 8 | Pradera del este | H2–J4 | 34 | 10–200 | Colinas suaves | Hierba clara | Caducifolios muy dispersos, flores |
| 9 | Mar interior | E3–G4 | 61 | −40–0 | Agua poco profunda, orillas suaves | Agua azul clara | Juncos en la orilla |
| 10 | Isla del portal | F4 | 17 | 0–15 | 5 islotes llanos dentro de un anillo de energía | Un islote por región (nieve, bosque, pradera, desierto y centro) | Según el islote |
| 11 | Selva del oeste | A3–E5 | 149 | 5–150 | Llano con ríos que bajan al oeste | Tierra húmeda, hierba oscura | **Árboles tropicales muy densos** + palmeras, helechos |
| 12 | Pantano | B4–C4 | 13 | −2–10 | Encharcado | Agua turbia, barro | Árboles de pantano, juncos |
| 13 | Bosque frondoso del este | F4–J5 | 111 | 20–220 | Colinas suaves, claros cultivados | Hierba de bosque | **Caducifolios muy densos** (aliso, carpe, haya) |
| 14 | Ciudades de la costa este | J4–J5 | 18 | 2–40 | Costa baja con muelles | Empedrado | Ninguno |
| 15 | Sabana otoñal | C4–E6 | 85 | 10–120 | Llano con lomas | Tierra naranja, hierba seca | Árboles otoñales/acacias en hileras y bosquetes |
| 16 | Cañón rojo | E4–G5 | 29 | 60–320 | Mesetas y torres de roca, paredes verticales, desfiladeros | Roca roja estratificada | Árboles muertos en el borde norte |
| 17 | Bosque muerto | F4–H5 | 24 | 20–120 | Lomas suaves | Tierra seca agrietada | Árboles muertos, densidad media |
| 18 | Desierto | E5–H6 | 94 | 5–90 | Dunas de 20–80 m; oasis hundido | Arena clara | Palmeras solo en el oasis; cactus dispersos |
| 19 | Pueblos de la costa sur | D6–F6 | 15 | 2–30 | Costa baja | Arena y madera | Ninguno |

Las coordenadas exactas de cada zona y de cada lugar están en `zonas.json`.

---

## 3. Montañas y relieve

- **Cordillera nevada (2):** la cresta va de oeste a este por la franja norte (y < 5 km). Los picos son agudos, con separación de 1–2 km. Las cumbres miden 2.200–2.800 m, y el castillo está sobre un pico en **I1**. La ladera sur baja hasta unos 300 m al llegar a la llanura nevada, con una cueva en **D1** y una aldea minera en **F2**.
- **Volcán (4):** cono principal en **C2/D2** (≈ 14 km, 9 km) de 1.800 m, con un cráter de unos 600 m de diámetro y 150 m de profundidad. Los conos secundarios alrededor miden 600–1.000 m. Las coladas de lava bajan hacia el sur y se quedan a nivel del suelo.
- **Montañas del oeste (5):** macizo compacto de 1.000–1.400 m con un valle interior a unos 300 m, donde está el templo (**B3**).
- **Acantilado de los cerezos (7):** la meseta está a ~300 m y cae casi en vertical hacia el bosque del este, con la cascada en **I4**.
- **Cañón rojo (16):** mesetas de cima plana a 250–320 m, separadas por desfiladeros de 30–80 m de ancho que bajan a ~60 m. Las paredes son verticales.
- **Resto:** suelo ondulado con ruido suave, de 20–250 m según la tabla. Las costas bajan a 0 en 200–500 m.
- **Mar exterior:** bajo la costa, el fondo desciende hasta −50 m. El agua cubre todo lo que queda fuera de la línea de costa.

---

## 4. Desierto y cañón: heightmaps de Fab

Para el **desierto (18)**, el **cañón rojo (16)** y, si encaja, el **bosque muerto (17)**, se usa el pack **"20 Heightmaps 4K + Auto-landscape materials"** (ya aprobado en `ASSETS.md`, pendiente de añadir desde Fab):

- dunas: se elige el heightmap de dunas, se escala a 20–80 m y se repite (*tile*) dentro del polígono del desierto, mezclándolo con el terreno base en los bordes;
- cañón: un heightmap de mesetas/cañón escalado a 60–320 m dentro del polígono del cañón;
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

1. **Relieve:** un script lee `zonas.json` y crea el *heightmap* (imagen de alturas en 16 bits). Para cada zona usa su altura base y su ruido, las formas de montaña de la sección 3 y los heightmaps de Fab de la sección 4, con transiciones suaves entre zonas.
2. **Landscape:** se importa en `L_Mundo` con World Partition. Rango de alturas de −50 a 2.900 m.
3. **Materiales:** una máscara por zona (*weightmap*) pinta el suelo de cada región (nieve, hielo, roca volcánica, arena, hierba…).
4. **Agua:** el mar exterior, el mar interior, el pantano, los ríos de la selva y el oasis, con el plugin *Water* de Unreal.
5. **Árboles y vegetación:** un grafo PCG por zona, que usa la máscara de esa zona, la densidad de la sección 5 y reglas de pendiente (nada en pendientes > 35°; en montaña, solo en las faldas).
6. **Lugares:** un `LugarDescubrible` en cada punto amarillo de `mapa_zonas.jpg` (están en `zonas.json`, campo `lugares`). Los pueblos y edificios se construyen después.
7. **Revisión:** captura cenital de cada celda de 5 km, comparada con la misma celda de `mapa_rejilla.jpg`.

Los pasos 1–3 se pueden hacer ya con lo que hay. El paso 5 necesita los árboles que faltan.

---

## 7. Decisiones pendientes

- [ ] ¿Se mantiene la escala de 50 × 30 km o se reduce?
- [ ] ¿Estilo realista (Megascans) o *stylized* (anime) para los árboles y el suelo?
- [ ] Añadir desde Fab el pack de heightmaps y los árboles que faltan (sección 5).
