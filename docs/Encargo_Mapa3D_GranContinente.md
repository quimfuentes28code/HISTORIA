# Encargo para Claude Code: recrear en Unreal Engine 5 el mapa 3D del gran continente

**Autor de la obra:** Eric. **Idioma de trabajo:** español.
**Adjunto obligatorio:** `Mapa_Gran_Continente.jpg`, el mapa 2D del autor (2576 × 1932 px). Todas las coordenadas «px» de este documento son píxeles de esa imagen, con el origen arriba a la izquierda.

Este documento basta por sí solo para reconstruir el mapa. Recoge:
- lo que pidió el autor;
- las decisiones tomadas;
- los parámetros exactos de la versión 1 ya generada en Claude.ai;
- un plan de trabajo con comprobaciones.

Si además tienes el kit `Historia_ClaudeCode` (generador en Python y paquete ya generado), úsalo: reproduce exactamente estos datos. Si no lo tienes, sigue la sección 9.

---

## 0. Reglas para Claude Code
1. Responde siempre en español.
2. **Lo que dice el autor es dato firme. Lo que propone Claude es propuesta** y se presenta como tal. Este documento marca cada cosa.
3. No inventes lore ni nombres definitivos. Los nombres de los asentamientos son **provisionales** (sección 6).
4. Unreal: guarda antes y después de cambios masivos, comprueba el resultado de cada llamada y no hagas cambios destructivos sin confirmar.
5. Antes de cerrar cada fase, enseña el resultado al autor (capturas desde las cámaras) y pide confirmación.

---

## 1. Lo que pidió el autor (requisitos)
| # | Requisito (palabras del autor, resumidas) | Cómo se resuelve |
| --- | --- | --- |
| R1 | Quiere pasar su mapa 2D a un mapa 3D en Unreal Engine 5. | Landscape generado a partir de la imagen. |
| R2 | Las ciudades del mapa 2D **no están a escala**: las dibujó grandes para que se vea su estilo. | La escala elegida hace que la huella dibujada coincida con una ciudad real (1,5–5 km). |
| R3 | El continente es gigante: ocupa **más o menos un cuarto de la superficie del planeta**, y las distancias son mucho mayores de lo que parecen. | No se modela a escala real (serían unos 16 000 km de ancho). Se usa una escala narrativa comprimida. |
| R4 | Las islas centrales tienen **más o menos el tamaño de Mallorca**. | Es un dato de escala de la historia. En este mapa las islas solo están como referencia. |
| R5 | No quiere el mapa a tamaño real, sino **lo bastante grande para construir las ciudades a tamaño real** y que entre las zonas principales haya **escenarios atractivos para rodar escenas**. | Mundo de unos 50 km de ancho. |
| R6 | **Unos 50 km de ancho.** | 50,0 × 37,5 km (más 0,5 km de mar al sur por ajuste técnico). |
| R7 | **Las islas Cardinales serán otro mapa distinto.** En este no se detallan. | Islas bajas de relleno, sin detalle. |
| R8 | El fin es un **anime completo**, no un videojuego. | Solo se construye en detalle lo que ve la cámara. Las zonas lejanas pueden quedar simples. |

**Conflicto abierto:** la biblia de la obra dice que el continente ocupa **la mitad** del planeta, y el autor ha dicho después que **un cuarto**. No afecta al mapa 3D, pero no hay que darlo por resuelto.

---

## 2. Especificación técnica
### 2.1 Escala y landscape
- **Mundo:** 50 000 × 38 000 m. El mapa 2D ocupa 50 000 × 37 500 m y la franja sur restante es mar.
- **Equivalencia:** 1 px del mapa 2D = **19,4099 m**.
- **Landscape:** **6351 × 4827 vértices**. Son 25 × 19 componentes, cada uno de 2 × 2 secciones de 127 quads (254 quads por componente).
- **Separación entre vértices:** **7,87402 m** (escala X/Y = 787,402).
- **De píxel del mapa 2D a vértice:** `v = px × 6350 / 2576` (≈ 2,4651), el mismo factor en X e Y. El mapa ocupa las filas 0–4763 y las filas 4764–4826 son mar.
- **Orientación:** las columnas de la imagen van a +X y las filas a +Y. **El norte del mapa está en -Y.**
- **Posición en Unreal (cm):**
  - `X = esquina.x + vx × 787,402`
  - `Y = esquina.y + vy × 787,402`
  - Con el landscape centrado, la esquina es (-2 500 000, -1 900 000). **Léela siempre del actor Landscape real.**

### 2.2 Alturas (PNG de 16 bits)
- **Escala Z = 570**, lo que da un rango de ±1459,2 m alrededor de la posición Z.
- **Posición Z = 115 920 cm.** Así:
  - el valor 0 son -300 m;
  - el 65535 son +2618 m;
  - **el nivel del mar está en Z = 0**.
- **Fórmula:** `valor = round((altura_m - 1159,2) / 1459,2 × 32768 + 32768)`.
- **Alturas de la v1:** mínimo -237,9 m, máximo 2610 m. El 64,7 % de la superficie es tierra.

### 2.3 Importación
| Campo | Valor |
| --- | --- |
| Nivel | *Empty Open World* (World Partition) |
| Location | 0, 0, 115920 (Unreal centra el landscape en ese punto) |
| Rotation | 0, 0, 0 |
| Scale | 787.402, 787.402, 570 |
| Section Size | 127 × 127 quads |
| Sections Per Component | 2 × 2 |
| Number of Components | 25 × 19 |

---

## 3. Lectura del mapa 2D
### 3.1 Agua y tierra
- **Detección del agua por color**, con la imagen suavizada (gauss σ = 1,5) y en HSV de OpenCV. Un píxel es agua si cumple una de estas dos condiciones:
  - tono 80–104 y saturación ≥ 30;
  - B > R+25, G > R+15, |B-G| < 45 y V > 150.
- **Limpieza:** mediana de 7 px y después cierre y apertura con una elipse de 9 px.
- **Correcciones a mano:**
  - **El glaciar es tierra.** Es el hielo azul saturado del noroeste (caja x 470–1060, y 0–420; saturación > 75, tono 94–110), con el componente más grande relleno.
  - La franja nevada x 520–1045, y 370–480 es tierra.
  - Dentro de la cordillera y la taiga se eliminan las intrusiones estrechas de «agua»: son sombras azuladas.
  - **Las filas y < 14 son mar helado**, para que no haya acantilados en el borde del mundo.
  - **La barrera de las islas es agua:** el anillo entre r = 118 y r = 150 px alrededor de (1340, 1005).
- **Componentes:**
  - Solo cuentan como mar o lago las masas de agua de más de 20 000 px.
  - Las islitas de tierra de menos de 600 px se convierten en agua: son marcas de remolino en el dibujo.
- **Lago central:** es la masa de agua que contiene la barrera.
- **Mar helado:** mar con V suavizado > 165 en y < 460.
- **Charcas y ríos del oeste:** el agua fina dentro del pantano y de la selva (caja x 150–820, y 1040–1520).
- **Oasis:** agua pequeña en la caja x 1330–1570, y 1580–1760.

### 3.2 Biomas
Se asignan con **polígonos trazados sobre el mapa 2D** (apéndice A). Se aplican en el orden de `ORDEN`, y cada uno pisa a los anteriores. La tierra que no cae en ningún polígono toma el bioma más cercano, y dentro del círculo de la barrera el bioma es «islas».

| Bioma | Zona del mapa 2D |
| --- | --- |
| Mar helado | Borde norte (textura clara) |
| Glaciar | Noroeste: hielo azul con grietas y el campamento nómada |
| Cordillera nevada | Franja norte, con la fortaleza al noreste |
| Taiga | Bosque nevado al pie de la cordillera |
| Llanura nevada / tundra | Norte, incluida la franja de tormentas con la valla (noreste) |
| Gran pinar | Centro norte, con la aldea élfica |
| Volcánico | Noroeste, con la forja |
| Montañas del oeste | Ciudad de las brujas |
| Selva del oeste | Templo y ciudad colgante |
| Pantano | Casas sobre el agua y ríos |
| Llanura del oeste | Orilla del lago, granja |
| Sabana | Suroeste, fuerte |
| Cañón rojo | Centro sur |
| Bosque muerto | Transición entre el cañón, el bosque del este y el desierto |
| Desierto | Sur: oasis, pirámide y puertos |
| Cerezos | Noreste: pagoda, torres de roca y cascada |
| Pradera del este | Costa este |
| Bosque frondoso del este | Aldea agrícola y campamento |
| Islas | Dentro de la barrera |

**Bordes orgánicos:** el mapa de biomas se deforma con ruido (±14 px en baja frecuencia y ±5 px en alta) antes de calcular alturas y colores.

---

## 4. Relieve
### 4.1 Base por bioma
Para cada bioma: `altura = base + sube × smoothstep(0, D, distancia_al_borde_del_bioma_en_px)`.
- Los pesos de cada bioma se suavizan (gauss de 7 px) y se mezclan.
- Después: `base = 0,55·base + 0,45·gauss(base, 18 px)`.
- `col` es la amplitud de las colinas y `cre` la de las crestas (en metros).
- `R` es el ancho de la rampa costera en px: un valor pequeño da acantilados.

Los valores están en el apéndice B. En resumen:

| Bioma | Altura y forma |
| --- | --- |
| Cordillera nevada del norte | Faldas a unos 300 m, cumbres de 2000–2610 m |
| Volcanes | 6 conos de 900–2250 m (tabla 4.3) |
| Montañas del oeste | 200–1500 m |
| Glaciar | Cúpula de 60–300 m |
| Taiga y llanura nevada | 140–350 m |
| Gran pinar | 110–250 m |
| Cerezos | 120–450 m, más torres kársticas al este |
| Cañón rojo | Meseta de unos 330 m, gargantas de hasta 190 m, terrazas de 38 m |
| Desierto | Dunas de 25–110 m |
| Sabana, bosques del este y pradera | 30–150 m |
| Selva | 55–200 m |
| Pantano | 1–3 m |
| Mar | Hasta -238 m |
| Lago | Hasta -60 m |

### 4.2 Detalle
- **Colinas:** `2,4 × col × (0,6·fBm(≈5 km) + 0,4·fBm(≈1,5 km))`.
- **Crestas de montaña:**
  - Multifractal de crestas de Musgrave sobre ruido de Perlin, con longitud de onda base de 7 km, 9 octavas, coordenadas deformadas con fBm, calculado a media resolución.
  - Se multiplica por `cre` y por un **perfil de macizo**: 0,2 en el borde de la montaña y 1 en el interior, a 55, 40 y 30 px para cordillera, oeste y volcánico.
  - Se suma una pista de los picos dibujados: el paso alto de la luminancia del mapa (gauss 5 menos gauss 30, /40), con un peso de 0,18.
- **Erosión hidráulica por gotas**, a media resolución (15,7 m):
  - 520 000 gotas de 50 pasos, nacidas sobre todo en las montañas;
  - inercia 0,06, capacidad 3, erosión 0,07, depósito 0,12, evaporación 0,03, gravedad 6, brocha gauss 2;
  - el cambio se limita a entre -130 y +45 m y se aplica al 80 %.
- **Dunas:** seno anisótropo de unos 460 m de longitud de onda a 35°, deformado con ruido (amplitud 26 m) más una segunda familia de unos 180 m (5 m).
- **Cañón:**
  - meseta de 330 ± 40 m;
  - dos redes de canales a partir de `|fBm|` pequeño, que se hunden 190 m;
  - terrazas cada 38 m, con una mezcla de 0,75.
- **Torres kársticas:** en el bosque de cerezos con x > 2020–2120 px. Umbral de fBm de alta frecuencia (unos 200 m) y alturas de 150–240 m.
- **Colinas del noreste dentro de los cerezos:** (2120, 720) de 420 m con radio 55 px, y (2190, 745) de 330 m con radio 40 px.

### 4.3 Volcanes
| Volcán | px x | px y | Cumbre (m) | Radio (px) |
| --- | --- | --- | --- | --- |
| 1 | 600 | 470 | 2250 | 75 |
| 2 | 720 | 500 | 1650 | 55 |
| 3 | 680 | 600 | 1950 | 70 |
| 4 | 830 | 650 | 1500 | 55 |
| 5 | 540 | 560 | 1250 | 45 |
| 6 | 960 | 720 | 900 | 40 |

- **Forma del cono:** `(1 - r/2R)^1,7`, con un borde irregular (senos de 5 y 11 lóbulos).
- **Detalle:** barrancos radiales del 10 % y un cráter del 10 % de la altura en r < 0,24R.

### 4.4 Costa, agua y lugares especiales
- **Rampa costera:** `altura = 1,2 + (h - 1,2) × smoothstep(0, R, distancia_a_la_costa)`, con un mínimo de 0,6–1,4 m en la orilla.
- **Fondo del mar:** `-(2,5 + 230 × (1 - e^(-d/45 px)))`.
- **Fondo del lago:** `-(2 + 58 × (1 - e^(-d/22 px)))`.
- **Mar helado:** placa a +0,5 m.
- **Ríos, charcas y oasis:**
  - Lecho a -1,8 m en ríos y charcas y a -4 m en el oasis.
  - Orillas suaves: el terreno se limita a `lecho + 0,4 + pendiente × d^1,15`, con d en vértices y una pendiente de 0,55 (0,35 en el oasis). Así quedan valles y cuencas en lugar de zanjas.
- **Garganta y poza de la cascada (este):**
  - Elipse centrada en (2200, 955) px con radios de 38 × 55 px, con el fondo a 62 m.
  - Poza en (2200, 965) con radios de 26 × 22 px: lecho a 50 m y **agua a +55 m**.
  - La cascada cae al sur, hacia la bahía, en torno a (2205, 995).
- **Islote del faro:** en (2212, 1122), con radio de 9 px y 14–24 m de altura.
- **Explanadas de los asentamientos:**
  - Dentro de 0,8 × radio, la altura se acerca a la mediana local con una fuerza de 0,5–0,9 y se conserva el 12 % del relieve.
  - La transición termina a 1,5 × radio.
  - No se aplanan: el pantano, el oasis, el faro y los puntos de interés.

---

## 5. Agua y cielo
- **Mar a Z = 0:** un plano de 120 × 120 km que cubre también el lago, los ríos, las charcas y el oasis (todos a nivel 0).
- **Poza de la cascada:** plano propio a +55 m, una elipse de unos 790 × 660 m.
- **Cascada:** plano vertical de 300 m de ancho y 55 m de caída.
- **Cielo:** si faltan, se añaden sol (con *atmosphere sun light*), Sky Atmosphere, Sky Light en tiempo real, niebla de altura (densidad 0,004) y nubes volumétricas.
- **Siguiente versión:** pasar el agua al plugin Water (océano, lago, ríos, cascada).

---

## 6. Asentamientos y puntos de interés
- **«biblia»:** el lugar está descrito por el autor.
- **«dibujo»:** solo aparece en el mapa 2D. Su función es una suposición de Claude.
- **Todos los nombres son provisionales**, propuestos por Claude.
- El tamaño es la huella del bloque en metros; la altura del bloque es de 40 m.

| ID | Nombre provisional | Región | Origen | px (x, y) | Radio de explanada (px) | X, Y Unreal (m) | Suelo (m) | Tamaño (m) | Nota |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N1 | Fortaleza de los caballeros | Norte | biblia | 2070, 215 | 40 | 15179, -14827 | 2018 | 900×700 | Gran fortaleza en las montañas, llena de caballeros (biblia). |
| N2 | Aldea élfica de las runas | Norte | biblia | 1440, 640 | 60 | 2950, -6578 | 165 | 1300×1100 | Bosque con una aldea de elfos centrada en las runas mágicas. |
| N3 | Campamento nómada del hielo | Norte | biblia | 820, 268 | 45 | -9084, -13798 | 294 | 700×600 | Asentamiento de nómadas esquimales en la región helada (sobre el glaciar). |
| N4 | Forja del volcán | Norte | biblia | 910, 565 | 70 | -7337, -8033 | 458 | 2000×1600 | A los pies de la cordillera volcánica: extraen materiales y forjan armas y tecnología mágica. |
| N5 | Refugio de viajeros y perros | Norte | biblia | 1420, 310 | 40 | 2562, -12983 | 347 | 600×400 | Zona de descanso para viajeros y sus perros que rodean el bosque de este a oeste. |
| N6 | Coto de caza (franja de tormentas) | Norte | biblia | 1860, 535 | 120 | 11102, -8616 | 185 | 5000×4500 | Franja de tormentas de nieve con valla para trineos y zona de caza de animales peligrosos. |
| O1 | Ciudad de las brujas | Oeste | biblia | 330, 690 | 55 | -18595, -5607 | 788 | 1600×1100 | En lo más profundo del bosque, en la montaña. |
| O2 | Ciudad colgante de los árboles | Oeste | biblia | 830, 960 | 90 | -8890, -366 | 156 | 3500×3500 | Bosque con casas en los árboles y una ciudad colgante. |
| O3 | Aldea de los cazadores de dragones | Oeste | biblia | 925, 785 | 50 | -7046, -3763 | 508 | 1500×900 | A los pies de un volcán, para luchar contra los dragones que lo habitan. |
| O4 | Aldea del pantano | Oeste | biblia | 640, 1215 | 70 | -12578, 4583 | 2 | 3200×2200 | Gran pantano con casas sobre el agua. |
| O5 | Templo de la selva | Oeste | dibujo | 540, 862 | 25 | -14519, -2269 | 380 | 350×350 | Templo dibujado en la selva; uso sin decidir. |
| O6 | Granja y posada del lago | Oeste | dibujo | 935, 1225 | 60 | -6852, 4777 | 33 | 2500×1600 | Granja y molino junto al lago. Posible candidato al hueco sin decidir del oeste. |
| S1 | Fuerte de la sabana | Sur | dibujo | 975, 1530 | 45 | -6075, 10697 | 74 | 1100×900 |  |
| S2 | Poblado del cañón | Sur | dibujo | 1405, 1418 | 50 | 2271, 8523 | 319 | 1400×600 | Poblado dentro del cañón rojo. |
| S3 | Ciudad del oasis | Sur | dibujo | 1450, 1665 | 75 | 3144, 13318 | 6 | 3000×2400 | Ciudad amurallada en una isla dentro del oasis, rodeada de casas en la orilla. |
| S4 | Gran pirámide | Sur | dibujo | 1882, 1712 | 40 | 11530, 14230 | 101 | 500×500 |  |
| S5 | Barrio portuario del sur | Sur | dibujo | 1090, 1800 | 65 | -3843, 15938 | 45 | 2800×1800 | Ciudad costera de casas apiñadas. |
| S6 | Embarcadero del desierto | Sur | dibujo | 1325, 1835 | 30 | 718, 16617 | 50 | 600×900 |  |
| E1 | Ciudad de la pagoda | Este | dibujo | 1785, 830 | 65 | 9647, -2890 | 250 | 2600×1400 | Ciudad con pagoda en el bosque de cerezos. |
| E2 | Aldea de la garganta de la cascada | Este | dibujo | 2200, 905 | 22 | 17702, -1434 | 192 | 800×500 | Aldea entre torres de roca, sobre una poza que cae en cascada a la bahía. |
| E3 | Ciudad gemela norte | Este | biblia | 2455, 1105 | 70 | 22651, 2448 | 71 | 3000×2300 | Antes una sola ciudad con la del sur; se separaron por ideologías. Unidas por un puente. |
| E4 | Ciudad gemela sur | Este | biblia | 2465, 1290 | 70 | 22845, 6039 | 66 | 3000×2200 | Mitad sur del asentamiento dividido de la costa este. |
| E5 | Aldea agrícola del bosque | Este | dibujo | 1720, 1305 | 85 | 8385, 6330 | 127 | 4200×3500 |  |
| E6 | Campamento del bosque | Este | dibujo | 2210, 1275 | 35 | 17896, 5748 | 109 | 1200×700 |  |
| E7 | Faro de la bahía | Este | dibujo | 2212, 1122 | 6 | 17935, 2778 | 24 | 60×60 |  |
| E8 | Casa de la pradera | Este | dibujo | 2440, 935 | 12 | 22360, -852 | 75 | 120×80 |  |
| P1 | Cueva helada | Norte | dibujo | 1020, 215 | 0 | -5202, -14827 | 1230 | 200×200 |  |
| P2 | Islas Cardinales (barrera) | Centro | biblia | 1340, 1005 | 0 | 1009, 507 | 16 | 5800×5800 | Se detallan en un mapa aparte. Aquí solo de referencia. |

**Lo que dice la biblia sobre los asentamientos:**
- Cada región tiene 4 grandes asentamientos, salvo el este, cuyos asentamientos de la costa eran uno solo que se dividió en dos por ideologías.
- **Norte:** fortaleza de caballeros en las montañas, aldea de elfos de las runas en un bosque, nómadas esquimales en la región helada, forja a los pies de la cordillera volcánica y refugio central para viajeros y perros. Además, la franja de tormentas de nieve con valla y una zona de caza, cerca de la fortaleza.
- **Oeste:** pantano con casas sobre el agua, bosque con casas en los árboles y ciudad colgante, asentamiento a los pies de un volcán para luchar contra dragones, y ciudad de brujas en lo más profundo del bosque, en la montaña. **Queda un hueco sin decidir.**
- **Mundo:** los asentamientos están unidos por **una única ruta segura**. Fuera de las ciudades y de la ruta hay bosques mutados, bandidos, animales y vestigios. **La ruta aún no está trazada:** su recorrido lo decide el autor.

---

## 7. Color del terreno y capas
- **Textura de color** de 8192 × 8192 estirada sobre todo el landscape. El material la proyecta con WorldPosition: `UV = (WorldPos.xy - esquina) / (6350 × 787,402 ; 4826 × 787,402)`.
- **Paleta base por bioma** en el apéndice C, con estas variaciones encima:
  - tono ±18 % / ±10 % / ±6 % en tres escalas;
  - **roca** en pendientes de 28–42°: gris, ocre en el oeste, casi negra en los volcanes y roja en el cañón;
  - **estratos** en el cañón: seno de la altura cada unos 70 m;
  - **nieve** por encima de 1450 ± 250 m, y en el suelo de los biomas del norte hasta 30–45° de pendiente. Nada en el cañón ni en el desierto, el 10 % en los volcanes y el 55 % en la taiga;
  - **arena de playa** en los 15–70 m junto a la costa y por debajo de 2–9 m (salvo en el norte y en el pantano);
  - **barro** en el pantano;
  - **fondo del agua** de arena a oscuro según la profundidad.
- **Mapa pintado:** textura alternativa con el mapa 2D ajustado a la huella. El material tiene el parámetro `MezclaMapaPintado` (0–1).
- **Capas de pintura**, que suman 255 en cada punto: Hierba, SueloBosque, Roca, RocaRoja, Ceniza, Arena, Barro, Nieve y Hielo. Más 18 máscaras de bioma para PCG.

---

## 8. Montaje del nivel (lo que hace la v1)
- **Assets** en `/Game/GranContinente/` (`Materiales`, `Texturas`, `Mascaras`, `Mapas`). Actores en la carpeta del Outliner `GranContinente/…` con la etiqueta `GranContinente`. Al rehacer, se borran primero los actores con esa etiqueta.
- **Materiales:**
  - `M_TerrenoMapa`: proyección de la textura, con los parámetros `ColorBiomas`, `MapaPintado`, `MezclaMapaPintado` y `Rugosidad` (0,85).
  - `M_Bloque` con instancias por región: Norte azul, Oeste verde, Sur naranja, Este rosa, Centro amarillo.
  - `M_Agua`, `M_AguaDulce` y `M_Cascada`, translúcidos.
  - `M_ReferenciaMapa`, sin iluminación.
- **Bloques:** un cubo por asentamiento, del tamaño de la tabla, apoyado en la altura del suelo. Las islas Cardinales llevan un aro plano de 5,8 km.
- **Letreros:** un TextRender con el nombre por asentamiento, a 250 m sobre el suelo, de 90 m de alto y girado 90° de yaw.
- **Plano de referencia:** el mapa 2D a 3 km de altura, oculto.
- **Cámaras de cine** (px x, px y, altura en m → objetivo; focal en mm):

| Cámara | Desde | Hacia | Focal |
| --- | --- | --- | --- |
| Cam_VistaGeneral | 1290, 2900, 24000 m | 1290, 900, 0 m | 24 |
| Cam_VolcanesDesdeLago | 1080, 960, 350 m | 680, 560, 1200 m | 35 |
| Cam_CordilleraNorte | 1550, 600, 450 m | 1600, 150, 1600 m | 28 |
| Cam_Fortaleza | 1900, 520, 900 m | 2070, 215, 2000 m | 50 |
| Cam_CanonRojo | 1380, 1600, 420 m | 1380, 1380, 250 m | 24 |
| Cam_Oasis | 1250, 1800, 300 m | 1450, 1665, 80 m | 35 |
| Cam_Cascada | 2230, 1120, 80 m | 2200, 990, 60 m | 28 |
| Cam_CiudadesGemelas | 2250, 1200, 250 m | 2460, 1200, 50 m | 35 |
| Cam_BarreraIslas | 1180, 1150, 250 m | 1340, 1005, 0 m | 28 |
| Cam_PantanoYSelva | 760, 1330, 120 m | 560, 1160, 30 m | 24 |

---

## 9. Plan de trabajo para Claude Code
**Requisito previo:** conectar el editor por MCP.
1. Activa los plugins **ModelContextProtocol**, **AllToolsets** y **Python Editor Script Plugin**.
2. Pon `bAutoStartServer=True` en `[/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]` dentro de `Saved/Config/WindowsEditor/EditorPerProjectUserSettings.ini`.
3. Ejecuta en la consola del editor `ModelContextProtocol.GenerateClientConfig ClaudeCode`.
4. Abre Claude Code en la carpeta del `.uproject`.

**Uso de las herramientas:** `list_toolsets` → `describe_toolset` → `call_tool`.

**Fase 1: datos.**
- Si existe el kit (`herramientas/generador_mapa/`), ejecuta `python generar_todo.py` (numpy + opencv) y usa `salida/`.
- Si no existe, implementa un generador en Python (numpy + OpenCV) que siga las secciones 3, 4 y 7 y los apéndices.
- **Comprobaciones:**
  - PNG de 16 bits de 6351 × 4827;
  - mínimo de unos -238 m y máximo de unos 2610 m;
  - alrededor del 65 % de tierra;
  - el agua coincide con el mapa 2D al superponerla;
  - las explanadas tienen las alturas de la tabla 6 (±10 m).
- Enseña al autor una vista sombreada con los asentamientos encima.

**Fase 2: nivel y landscape.**
- Crea el nivel *Empty Open World* `/Game/GranContinente/Mapas/L_GranContinente` y guárdalo.
- Importa el landscape con la tabla 2.3. Si no hay herramienta MCP para importar mapas de alturas, guía al autor para que lo haga a mano.
- **Comprobación:** el actor Landscape mide unos 50 × 38 km, y una traza vertical en N4 (Forja del volcán) da unos 458 m.

**Fase 3: materiales, agua y referencia.**
- Crea los materiales y el agua de las secciones 5, 7 y 8. Si existe, puedes ejecutar `salida/unreal/crear_mundo.py`, que hace todo esto y la fase 4.
- **Comprobaciones:**
  - la costa de la textura coincide con el agua a Z = 0;
  - con `MezclaMapaPintado = 1`, tu mapa coincide con el relieve.

**Fase 4: asentamientos, cámaras y cielo.**
- Coloca los bloques, letreros y cámaras de la sección 8 y el cielo de la sección 5.
- **Comprobación:** captura de cada cámara para el autor.

**Fase 5: revisión con el autor.**
- Ajusta alturas, biomas, tamaños y nombres según lo que diga. Registra cada decisión.

**Fases siguientes (propuesta, a confirmar):**
1. Ruta segura con landscape splines.
2. Material con capas (Landscape Layer Blend con las 9 capas).
3. Vegetación con PCG por bioma.
4. Plugin Water.
5. Versión de 4 m (12447 × 9399).
6. Bloqueo de la primera ciudad a escala real en una zona con escena.
7. Mapa aparte de las islas Cardinales.

---

## 10. Pendiente de decidir por el autor (no lo resuelvas tú)
- [ ] Nombres y función de los asentamientos con origen «dibujo»: sur S1–S6, este E1, E2 y E5–E8, y O5 y O6.
- [ ] El hueco sin decidir del oeste: ¿es O6 u otra cosa?
- [ ] El recorrido de la ruta segura.
- [ ] Los tamaños reales de las ciudades.
- [ ] Mitad o cuarto del planeta (no afecta al 3D).

---

## Apéndice A: polígonos de bioma (px del mapa 2D)
```python
P = {
 'llanura_nevada': [(480, 0), (2576, 0), (2576, 720), (1700, 720), (1600, 700), (1000, 480), (480, 480)],
 'taiga': [(990, 240), (1100, 300), (1200, 320), (1300, 250), (1450, 240), (1600, 255), (1750, 235), (1900, 265), (2000, 300), (2060, 340), (2120, 400), (2230, 380), (2160, 450), (1980, 445), (1900, 405), (1700, 365), (1500, 375), (1300, 375), (1100, 345), (990, 330)],
 'cordillera': [(895, 185), (930, 70), (1000, 20), (1100, 10), (1300, 25), (1500, 30), (1700, 40), (1900, 30), (2050, 10), (2150, 45), (2260, 120), (2290, 220), (2260, 330), (2230, 380), (2150, 395), (2070, 330), (2000, 295), (1900, 255), (1750, 225), (1600, 245), (1450, 225), (1300, 235), (1200, 300), (1100, 285), (1000, 235)],
 'glaciar': [(505, 25), (690, 25), (780, 140), (900, 185), (1000, 215), (1010, 380), (900, 400), (700, 395), (540, 392), (515, 300), (505, 150)],
 'pinar': [(1030, 460), (1100, 420), (1300, 400), (1500, 410), (1640, 420), (1700, 470), (1720, 560), (1700, 690), (1680, 760), (1560, 790), (1450, 870), (1320, 840), (1250, 730), (1190, 770), (1160, 850), (1090, 830), (1050, 700), (1030, 560)],
 'volcanico': [(425, 520), (520, 445), (600, 455), (700, 475), (780, 462), (1025, 470), (1040, 690), (1010, 800), (900, 770), (800, 745), (700, 725), (600, 695), (520, 645), (450, 595)],
 'montana_oeste': [(165, 620), (230, 555), (330, 525), (420, 555), (480, 620), (560, 700), (625, 780), (600, 850), (520, 900), (450, 835), (400, 805), (300, 865), (210, 845), (175, 760)],
 'jungla': [(150, 850), (300, 865), (450, 835), (560, 905), (700, 830), (900, 825), (1000, 880), (985, 1000), (900, 1100), (800, 1220), (760, 1350), (700, 1420), (600, 1480), (450, 1510), (330, 1490), (190, 1480), (185, 1300), (150, 1150)],
 'llanura_oeste': [(900, 825), (1010, 815), (1065, 860), (1020, 1000), (960, 1100), (1050, 1190), (1090, 1240), (990, 1310), (870, 1355), (770, 1360), (790, 1220), (900, 1100), (975, 1000), (960, 900)],
 'pantano': [(470, 1120), (540, 1105), (765, 1120), (775, 1200), (705, 1300), (625, 1350), (565, 1420), (455, 1485), (380, 1480), (400, 1380), (430, 1250), (470, 1180)],
 'sabana': [(590, 1500), (700, 1400), (860, 1360), (1000, 1300), (1100, 1240), (1230, 1215), (1240, 1350), (1200, 1500), (1150, 1560), (1000, 1620), (920, 1700), (860, 1790), (700, 1770), (610, 1650)],
 'desierto': [(880, 1720), (1000, 1630), (1150, 1565), (1225, 1525), (1350, 1545), (1500, 1545), (1600, 1585), (1800, 1605), (2040, 1575), (2060, 1700), (1990, 1810), (1900, 1870), (1600, 1900), (1400, 1932), (1200, 1910), (1040, 1870), (940, 1810)],
 'canon': [(1185, 1300), (1250, 1250), (1350, 1230), (1500, 1260), (1565, 1330), (1565, 1450), (1505, 1525), (1350, 1545), (1225, 1525), (1180, 1420)],
 'bosque_muerto': [(1565, 1300), (1625, 1380), (1800, 1465), (2010, 1535), (2030, 1585), (1800, 1605), (1600, 1585), (1505, 1545), (1565, 1450)],
 'cerezos': [(1475, 885), (1560, 780), (1680, 700), (1800, 690), (2000, 690), (2100, 655), (2200, 685), (2285, 760), (2335, 860), (2325, 1005), (2200, 1000), (2100, 985), (1950, 1005), (1800, 985), (1650, 1005), (1515, 965)],
 'pradera_este': [(2285, 680), (2380, 635), (2500, 650), (2576, 700), (2576, 1400), (2380, 1400), (2400, 1250), (2380, 1180), (2330, 1060), (2335, 860)],
 'bosque_este': [(1475, 1000), (1650, 1005), (1800, 985), (1950, 1005), (2100, 985), (2200, 1000), (2300, 1100), (2380, 1180), (2400, 1250), (2380, 1350), (2300, 1420), (2100, 1460), (2010, 1535), (1800, 1465), (1625, 1380), (1565, 1300), (1500, 1260), (1465, 1150)]
}
ORDEN = ["llanura_nevada", "taiga", "cordillera", "glaciar", "pinar", "volcanico", "montana_oeste", "jungla", "llanura_oeste", "pantano", "sabana", "desierto", "canon", "bosque_muerto", "cerezos", "pradera_este", "bosque_este"]
```
Círculo de la barrera: centro (1340, 1005), r = 150 px. El anillo de agua va de r = 118 a r = 150.

## Apéndice B: parámetros del relieve
```python
PAR = {
 'glaciar':        dict(base=60,  sube=240, D=70, col=12,  cre=0,    R=4),
 'cordillera':     dict(base=320, sube=900, D=70, col=60,  cre=1250, R=6),
 'taiga':          dict(base=230, sube=120, D=25, col=70,  cre=60,   R=10),
 'llanura_nevada': dict(base=140, sube=40,  D=40, col=18,  cre=0,    R=12),
 'pinar':          dict(base=110, sube=70,  D=50, col=55,  cre=0,    R=12),
 'volcanico':      dict(base=220, sube=180, D=45, col=60,  cre=260,  R=6),
 'montana_oeste':  dict(base=200, sube=450, D=50, col=50,  cre=900,  R=6),
 'jungla':         dict(base=55,  sube=60,  D=50, col=75,  cre=40,   R=12),
 'pantano':        dict(base=2.5, sube=0,   D=10, col=1.5, cre=0,    R=20),
 'llanura_oeste':  dict(base=18,  sube=20,  D=40, col=10,  cre=0,    R=16),
 'sabana':         dict(base=45,  sube=50,  D=60, col=22,  cre=0,    R=16),
 'canon':          dict(base=300, sube=60,  D=30, col=0,   cre=0,    R=8),
 'bosque_muerto':  dict(base=110, sube=40,  D=40, col=25,  cre=0,    R=14),
 'desierto':       dict(base=25,  sube=60,  D=80, col=10,  cre=0,    R=18),
 'cerezos':        dict(base=120, sube=80,  D=40, col=60,  cre=0,    R=5),
 'pradera_este':   dict(base=35,  sube=40,  D=40, col=18,  cre=0,    R=14),
 'bosque_este':    dict(base=45,  sube=60,  D=60, col=35,  cre=0,    R=12),
 'islas':          dict(base=8,   sube=25,  D=12, col=8,   cre=0,    R=6),
}
# base y sube en m; D y R en px del mapa 2D; col y cre: amplitudes en m (colinas x2,4; crestas x perfil de macizo)
VOLC = [(600, 470, 2250, 75), (720, 500, 1650, 55), (680, 600, 1950, 70), (830, 650, 1500, 55), (540, 560, 1250, 45), (960, 720, 900, 40)]  # (px x, px y, cumbre m, radio px)
```

## Apéndice C: paleta base (RGB)
```python
PAL = {
 'mar': (95, 110, 95), 'mar_helado': (222, 232, 240), 'lago': (120, 118, 95), 'glaciar': (196, 220, 238),
 'cordillera': (112, 108, 104), 'taiga': (150, 158, 156), 'llanura_nevada': (226, 231, 234), 'pinar': (72, 86, 52),
 'volcanico': (58, 50, 46), 'montana_oeste': (138, 122, 96), 'jungla': (56, 86, 32), 'pantano': (62, 70, 46),
 'llanura_oeste': (118, 116, 62), 'sabana': (176, 142, 84), 'canon': (172, 92, 62), 'bosque_muerto': (128, 104, 76),
 'desierto': (222, 196, 150), 'cerezos': (150, 112, 112), 'pradera_este': (128, 158, 72), 'bosque_este': (60, 90, 36),
 'islas': (140, 140, 100),
}
```
