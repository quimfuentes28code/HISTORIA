# Mapa 3D del gran continente (versión 1)

Encargo completo del autor: [Encargo_Mapa3D_GranContinente.md](Encargo_Mapa3D_GranContinente.md).
Aquí está **cómo se monta** y **en qué punto está**.

## Qué hay ya hecho (fase 1, generado en la nube)

| Archivo | Qué es |
|---|---|
| `SourceAssets/GranContinente/Mapa_Gran_Continente.jpg` | El mapa 2D del autor (llegó a 2000 × 1500; el generador lo amplía a 2576 × 1932) |
| `Tools/generador_mapa/` | Generador en Python (numpy + scipy + OpenCV) que sigue las secciones 3, 4 y 7 del encargo |
| `SourceAssets/GranContinente/generado/GranContinente_Alturas_6351x4827.png` | Mapa de alturas de 16 bits para el landscape |
| `.../generado/T_GranContinente_ColorBiomas.jpg` | Color del terreno, 8192 × 8192, estirado sobre todo el landscape |
| `.../generado/T_GranContinente_MapaPintado.jpg` | El mapa 2D ajustado a la huella (parámetro `MezclaMapaPintado`) |
| `.../generado/capas/` | 9 capas de pintura (suman 255): Hierba, SueloBosque, Roca, RocaRoja, Ceniza, Arena, Barro, Nieve, Hielo |
| `.../generado/mascaras_bioma/` | 18 máscaras de bioma (para PCG más adelante), a media resolución |
| `.../generado/datos_unreal.json` | Asentamientos, cámaras, poza, cascada y punto de salida, en cm relativos a la esquina del landscape |
| `.../generado/comprobaciones.md` | Comprobaciones de la fase 1 (alturas, % de tierra, suelo de cada asentamiento frente a la v1) |
| `.../generado/vistas/` | Vistas previas: color sombreado, asentamientos encima y costa del 3D sobre el mapa 2D |
| `Scripts/Python/gran_continente.py` | Script de Unreal que crea el nivel, los materiales y coloca todo |

Para regenerar los datos (por ejemplo tras cambiar parámetros en `Tools/generador_mapa/parametros.py`):

```bash
pip install numpy scipy opencv-python-headless
```

```bash
python Tools/generador_mapa/generar_todo.py
```

Tarda unos 3 minutos y necesita unos 6 GB de RAM.

## Montaje en Unreal (lo hace el Claude del PC con el usuario)

### Paso 1: nivel, texturas y materiales (automático)

Con el editor **cerrado**:

```bash
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/EjecutarPython.ps1 -Script Scripts/Python/gran_continente.py
```

Crea `/Game/GranContinente/Mapas/L_GranContinente` (World Partition), importa las dos texturas y crea
`M_TerrenoMapa`, `M_Bloque` (+ instancias por región), `M_Agua`, `M_AguaDulce`, `M_Cascada` y `M_ReferenciaMapa`.
Termina diciendo "FALTA EL LANDSCAPE": es lo esperado.

### Paso 2: importar el landscape (automático desde el 2026-12-02)

El mismo script del paso 1 crea el landscape sin clics con la función C++ `UHerramientasEditor::CrearLandscapeDesdePng`
(`Source/Historia/.../HerramientasEditor.*`): esquina (−2.500.000, −1.900.000, 115.920) cm, escala 787,402 × 787,402 × 570,
componentes de 2 × 2 secciones de 127 quads y trozos de World Partition de 2 × 2 componentes. Así que los pasos 1, 2 y 3
son **una sola ejecución** del script.

Si algún día esa función fallara, este es el método a mano de antes:

1. Abre el proyecto y el nivel `Content/GranContinente/Mapas/L_GranContinente`.
2. Modo **Landscape** (arriba a la izquierda, selector de modos, o `Shift+2`) → pestaña **Manage** → **New**.
3. Elige **Import from File** y en *Heightmap File* busca
   `SourceAssets/GranContinente/generado/GranContinente_Alturas_6351x4827.png`.
4. Rellena exactamente:

| Campo | Valor |
|---|---|
| Material | `MI_TerrenoMapa` si existe; si no, `M_TerrenoMapa` (el script lo corrige después) |
| Location | 0 · 0 · 115920 |
| Rotation | 0 · 0 · 0 |
| Scale | 787.402 · 787.402 · 570 |
| Section Size | 127 × 127 Quads |
| Sections Per Component | 2 × 2 Sections |
| Number of Components | 25 × 19 |
| Overall Resolution (debe salir solo) | 6351 × 4827 |

5. Pulsa **Import** y espera (puede tardar uno o dos minutos).
6. **File → Save All** (`Ctrl+Shift+S`) y cierra el editor.

### Paso 3: colocar todo (automático)

Vuelve a lanzar el mismo comando del paso 1. Ahora:
- pone al landscape la instancia `MI_TerrenoMapa` con la esquina real leída del actor;
- marca el landscape como "siempre cargado", para que se vea entero a lo lejos;
- coloca la cascada (el mar, los lagos y la poza los pone el paso 6 con el plugin Water; sin el plugin, un plano de mar a Z = 0 y la poza a +55 m);
- añade el cielo (sol, atmósfera, luz del cielo, niebla 0,004 y nubes);
- pone un bloque, un letrero y un **lugar descubrible** por asentamiento (27 lugares para el contador);
- el aro de 5,8 km de las islas Cardinales, las 10 cámaras de cine y el plano de referencia oculto;
- un PlayerStart junto a la granja del lago (O6), mirando a las islas.

Los bloques no tienen colisión: el personaje los atraviesa (son solo referencias de tamaño).

### Paso 4: árboles por zona

| Qué | Cómo |
|---|---|
| Modelos | 26 árboles y arbustos CC0 de Poly Haven (pino adulto grande, abetos y pinos jóvenes, jacarandá para los cerezos, árboles de jungla y *pachira*, acacias, arbustos de rooibos y *othonna*, árboles muertos, tocones, árboles del desierto) + Black Alder de Fab. Las hojas van en 2k (`Tools/hojas_2k.py`): a 1k se veían borrosas de cerca. Ocupan unos 2 GB y **no van en Git**: cada PC los baja e importa con `Tools/PrepararArboles.ps1` (una vez, unos 30 min). Los Megaplants de Fab (Hornbeam) no sirven aquí: son mallas con esqueleto y no se pueden plantar por millones. |
| Dónde | `python Tools/arboles_mapa.py` calcula cada árbol con las máscaras de bioma, la altura y la pendiente (nada en el agua, en pendientes > 32° ni en los asentamientos). La tabla de especies y densidades por zona está al principio del script. |
| Plantar | `Tools/EjecutarPython.ps1 -Script Scripts/Python/colocar_arboles_mapa.py`: un actor `AArbolesCelda` por trozo de 2 × 2 km con todas las copias como instancias (carpeta del Outliner `GranContinente/Arboles`). Los árboles plantados **sí** van en Git. |
| Todo junto | `Tools/PrepararArboles.ps1 [-Plantar] [-Densidad 3.5]`: descarga, importa y, si en el PC no hay árboles plantados (o con `-Plantar`), los planta |
| No van en Git | Los actores `AArbolesCelda` plantados pesan ~400 MB y **no se suben**: cada PC los planta (salen iguales, semilla fija). `python Tools/arboles_locales.py` los apunta en `.git/info/exclude`; el aviso de inicio avisa si faltan |

Los árboles se desvanecen a 700–900 m y los arbustos a 150–200 m, para que el juego vaya fluido.

### Paso 5: relieve de detalle, suelo real y rocas (2026-12-02, versión 2)

| Qué | Cómo |
|---|---|
| Relieve de detalle | `python Tools/generador_mapa/detalle_relieve.py` suma lomas de 900 m, 220 m y 55 m al mapa de alturas, con más fuerza en montañas y bosques y casi nada en el pantano y el desierto. No toca la costa, el agua, las explanadas de los asentamientos ni la garganta de la cascada. Guarda el original como `GranContinente_Alturas_base_…png` y siempre parte de él. La tabla `DETALLE` está al principio del script. Después hay que rehacer el landscape: `gran_continente.py` con `{"rehacer_landscape": true}`. |
| Suelo real | 10 texturas CC0 de Poly Haven, una por capa del generador (hierba, hojarasca, roca con musgo, tierra roja, ceniza, arena, barro, nieve, hielo) más la roca de las pendientes: `python Tools/descargar_texturas_terreno.py`. Después, `python Tools/generador_mapa/capas_material.py` junta las 9 capas en 3 texturas, y `material_terreno.py` crea `M_TerrenoCapas`: las capas siguen las zonas del generador, hay roca en las pendientes de más de unos 32°, y de lejos se ve el color de cada zona. **No van en Git**: `PrepararArboles.ps1` las prepara en cada PC. |
| Suelo por bioma (2026-12-03) | 7 texturas más ("variantes"): dentro de una capa, en ciertos biomas se usa otra textura. Hierba seca en la sabana, hierba con roca en montañas, agujas de pino en el pinar y la taiga, hojarasca de jungla, hojas secas en el bosque muerto, suelo con hojas de colores en los cerezos y arena de playa fuera del desierto. La hierba normal pasa a ser `aerial_grass_rock`. Lista en `VARIANTES` de `Tools/descargar_texturas_terreno.py`; `capas_material.py` saca de las máscaras de bioma `T_Capas_D/E/F.png` (cuánto de cada variante, con un borde suave de unos 300 m). |
| Rocas | 10 modelos CC0 de Poly Haven: rocas de montaña, rocas con musgo para los bosques y peñascos secos para el sur. Las reparte `arboles_mapa.py` (tabla `ROCAS`) en grupos, también en pendientes. Tienen colisión. |
| Bosques más naturales | Los árboles salen en grupos de la misma especie, con edades y tamaños distintos, separados al menos 3 m. Hay manchas de bosque de 1 km con claros, menos árboles en las pendientes y un límite del bosque irregular. |
| Sin bloques | Ya no hay cajas de color en los asentamientos. Los letreros solo se ven en el editor. |

### Paso 6: agua con el plugin Water de Epic (2026-12-03)

| Qué | Cómo |
|---|---|
| Pantano | `python Tools/agua_mapa.py --tallar` excava en el mapa de alturas la balsa del pantano de C5 (orilla irregular, profundidad 1,6 m, un 20 % de islitas de 1–2 m) y tres riachuelos de 45 m de ancho que bajan hasta la costa sur de B6/C6. La forma está al principio del script (`BALSA`, `RIOS`). Guarda el original como `GranContinente_Alturas_sin_agua_…png` (no va en Git) y siempre parte de él. |
| Contornos | El mismo script (sin `--tallar` basta) calcula el borde de cada masa de agua (lago central, oasis, pantano y charcas) y lo guarda en `generado/agua.json`; `--vista` dibuja `vistas/agua.png` para revisarlo. |
| En Unreal | `Tools/EjecutarPython.ps1 -Script Scripts/Python/agua_mapa.py -Argumentos '{"alturas": true}'`: copia al landscape solo la zona excavada (función C++ `CopiarAlturasDesdePng`), crea una zona de agua para todo el mapa, el océano a Z = 0 y un lago del plugin por masa de agua, con su color (`MI_Agua_<Tipo>` en `/Game/GranContinente/Materiales/Agua`). El pantano es verde azulado oscuro y turbio, como agua estancada. Sin `alturas` solo rehace el agua. |
| Árboles del pantano | Alisos (Black Alder) con arbustos en las islitas (tabla `pantano` de `arboles_mapa.py`). La aldea del pantano (O4) solo deja 350 m sin árboles (`RADIO_ASENT_M`). Para replantar solo unas celdas: `colocar_arboles_mapa.py` con `{"solo_celdas": ["6_11", ...]}` (ya no borra el resto del mapa). |
| Poza de la cascada | Está a +55 m. La malla de agua común del plugin no la dibujaba a esa altura, así que es un lago del plugin con su propia superficie (un óvalo fino con `Water_Material_CustomMesh`). `Tools/agua_mapa.py --poza` la hace 3,5 m más honda en el mapa de alturas (`--tallar` también lo hace). En Unreal: `agua_mapa.py` con `{"solo_alturas": true}` copia esas alturas y `{"solo_poza": true}` rehace solo la poza. |
| Arreglo del plugin | En UE 5.8, si un trozo de agua se carga antes que su zona, no se dibuja. `UAguaSubsystem` (C++) lo engancha al empezar la partida y cada 2 s en el editor. |
| Fotos | `captura.py` con `"radio_carga": 200000` carga solo los alrededores de cada toma, como en el juego. |

El mar helado y el lago glaciar del norte siguen siendo hielo (tierra), no agua.

### Paso 7: retoques de zonas, lava líquida y árboles lejanos (2026-12-06)

Van **después** de `generar_todo.py` / `detalle_relieve.py`: si se vuelven a pasar esos, hay que repetir estos (en este orden).

| Qué | Cómo |
|---|---|
| Montañas torre de los cerezos (sin caras triangulares) | `python Tools/suavizar_torres.py` y en Unreal `Scripts/Python/copiar_alturas.py` con `{"json": "torres.json"}` |
| Pinar del norte nevado (suelo de nieve) | `python Tools/nieve_pinar.py` |
| Roca en las paredes de las torres (sin césped encima) | `python Tools/roca_torres.py` |
| Capas y material del suelo | `python Tools/generador_mapa/capas_material.py` y en Unreal `Scripts/Python/material_terreno.py` (reimporta también el color de zona). La nieve se aclara con el parámetro `TonoNieve` |
| Repaso del relieve (sin "pinchos" ni crestas en sierra) | `python Tools/repaso_terreno.py [--vista]`: comprime el detalle afilado más pequeño que unos pocos vértices y redondea aristas. Nunca cambia un punto más de 8 m, y no toca costas, mar ni las torres. Parte siempre de la copia `..._sin_repaso` y deja `..._sin_cauces` |
| Cauces de lava | `python Tools/lava_mapa.py --cauces`: excava un cauce por colada (lecho bajo la superficie de la lava y diques de basalto a los lados), siempre cuesta abajo. Después `capas_material.py`, `datos_suelo.py` y en Unreal `agua_mapa.py` con `{"alturas_todo": true, "solo_alturas": true}` |
| Lava líquida (cintas en los cauces y lagos de cráter) | En Unreal `Scripts/Python/lava_liquida.py`. Material `M_LavaLiquida` hecho a mano (HLSL): placas de costra con grietas que brillan según la temperatura, que bajan por la colada (más rápido en el centro), bordes fríos y relieve real de las placas |
| Árboles bien plantados | `Scripts/Python/pegar_arboles.py` (C++ `AArbolesCelda::PegarAlSuelo`): rayos contra el terreno en el tronco y alrededor; baja el árbol al punto más bajo. Hay que pasarlo después de cualquier cambio del terreno (lo llama `PrepararArboles.ps1`) |
| Sombras del agua sin escalones | `r.Water.SingleLayer.ShadersSupportVSMFiltering=1` y `r.Water.SingleLayer.VSMFiltering=1` en `Config/DefaultEngine.ini` |
| Pantano oscuro | `Scripts/Python/agua_mapa.py` con `{"solo_pantano": true}`. En UE 5.8 el océano del plugin Water se dibuja encima de los lagos a nivel del mar, así que el pantano es una malla propia (opaca) 45 cm por encima |
| Árboles lejanos (bosque visible hasta el horizonte) | `Scripts/Python/arboles_lejanos.py` (lo llama `Tools/PrepararArboles.ps1`). Formas sencillas por especie desde 850 m hasta 30 km. De cerca se recortan por distancia (máscara), no basta con encogerlas |
| Árboles lejanos con fotos (impostores, como SpeedTree o Fortnite) | `Scripts/Python/fotos_impostores.py` (editor: fotografía cada especie desde 6 lados y desde arriba, en `Saved/Historia/impostores/`), `python Tools/componer_impostores.py` (arma un atlas de 4 × 2 fotos por especie, con sombreado según la profundidad) y `arboles_lejanos.py` (crea el material `M_Impostor` y unas láminas cruzadas por especie). El material elige la foto según el lado desde el que se mira. Las especies sin modelo en el PC usan la foto de una parecida (`SUSTITUTOS`). Los árboles de verdad se ven hasta 1,5 km (`REALES_M`); más allá, las fotos. Todo lo hace `PrepararArboles.ps1`; no va a Git |
| Choque de troncos (corteza real) y escarcha en coníferas | `choques_arboles.py` y `nieve_arboles.py` (los llama `PrepararArboles.ps1`) |

### Paso 8: estrecho y puente, cráteres llenos y bosques densos (2026-12-07)

| Qué | Cómo |
|---|---|
| Torres de los cerezos lisas y estrecho entre las ciudades gemelas | Los hace `Tools/repaso_terreno.py` (`alisar_torres` y `abrir_estrecho`), en la misma cadena del paso 7 |
| Puente de las ciudades gemelas | `Scripts/Python/puente_gemelas.py` (forma en `puente_geometria.py`, texturas con `Tools/descargar_texturas_puente.py`). 543 m de largo y 13 m de ancho, con choque exacto. Si cambia el terreno de las orillas, se vuelve a pasar |
| Cráteres llenos de lava líquida | `Tools/lava_mapa.py --cauces` redondea el borde y `lava_liquida.py` llena el cráter (`M_LavaLago`, código en `lava_hlsl.py`). Los materiales de burbujas y fuego no se rehacen si ya existen: el C++ los tiene cargados y Unreal se cierra |
| Andar sobre la lava | C++ `UEfectosLava`: fuego en los pies, chispas, luz y burbujas cerca. Quemarse solo se ve: el juego aún no tiene vida |
| Poza de la cascada | Malla propia con `M_AguaPoza`; el lago del plugin queda oculto y solo sirve para nadar (`agua_mapa.py` con `{"solo_poza": true}`). Como lago del plugin tapaba unos 16 km: de ahí salían los charcos en tierra y el escalón del mar junto al faro |
| Bosques | Densidades en `Tools/arboles_mapa.py`. Los árboles lejanos (`arboles_lejanos.py`) son una lámina por árbol que gira hacia la cámara y mezcla las fotos más cercanas. `pegar_arboles.py` quita los árboles que quedan bajo el mar del estrecho |

Al cambiar el terreno o las densidades, **cada PC tiene que replantar**: `Tools/PrepararArboles.ps1 -Plantar`.

Packs gratuitos de Fab por zona: `docs/PacksFab.md`.

Fotos dentro del juego, sin ventana: `Tools/FotoJuego.ps1 -Puntos "x,y,z,giro,cabeceo,volando;..." -Espera 40` → `Saved/Capturas/juego_ir_N.png`.

### Paso 9: Ciudad de la pagoda (2026-12-07, segunda versión; detalles y cerezos nuevos el 2026-12-08)

Un pueblo japonés dentro de un bosque de cerezos gigantes. `Tools/PrepararCiudades.ps1` lo construye (editor cerrado, unos 45 minutos; la mitad son los cerezos). Necesita el pack gratuito de Fab «Stylized Eastern Village» (texturas, vallas y matas). El pueblo no va en Git: cada PC lo construye y sale igual.

- **Relieve** (`Tools/pagoda_terreno.py`, sí va en Git): las montañas del este bajan poco a poco hacia el pueblo y la tundra. Talla el río, el estanque, la plaza y la colina de la pagoda. Parte de una copia `_sin_pagoda_` que no va en Git. Después, en Unreal: `copiar_alturas.py` con `{"json": "pagoda_terreno.json"}`.
- **Modelos** (`Scripts/Python/pagoda_modelos.py` y `pagoda_cerezos.py`): casas, posada, templo, pagoda, torii, faroles, puentes, puestos y cerezos de 21 a 27 m, propios y hechos con código. Unreal no trae numpy: se calculan fuera con `--guardar` y `pagoda_edificios.py` los importa.
  - Cada teja, tabla, viga y piedra es una pieza aparte, con los cantos gastados (Nanite). El material `M_PagodaPieza` usa fotos de Poly Haven y añade tono distinto por pieza, pintura desconchada, barro y musgo.
  - El plano usa las medidas fijas de `SourceAssets/Pagoda/medidas_plano.json`: cambiar un modelo no mueve las calles.
  - Para rehacer solo algunos modelos o los materiales: `pagoda_edificios.py` con `{"solo": ["Puente"]}` o `{"materiales": true}`.
- **Cerezos** (`pagoda_cerezos.py`): cada flor tiene cinco pétalos de verdad, de unos 5 cm. Las flores van en 5 ramitas de un metro y cada árbol monta unas 3.000 copias sobre su madera: árbol más grande = más flores, no flores más grandes. Es un ensamblado Nanite (plugin `NaniteAssemblyEditorUtils`) y de lejos pasa a volumen, así no se queda calvo.
- **Pétalos que caen** (`material_petalo`): solo se ven bajo las ramas y con la cámara también por debajo de ellas: volando entre las copas o por encima no cae ninguno. Tampoco bajo un tejado. El plano pinta la altura de las ramas bajas y tejados en `T_PagodaCopas` y `T_PagodaTejados`; por eso va antes que `pagoda_edificios.py`.
- **Casas abiertas** (`ABIERTAS` en `pagoda_modelos.py`): 98 casas con la puerta abierta y habitación por dentro (té, telas, sake, cerámica, comida y dos hogares), con luz propia (`ACiudadSector::AnadirLuces`, sin sombras y apagada a 90 m). Cortinas y farolillos no chocan (`SIN_CHOQUE`): si chocaran, no se podría entrar.
- **Detalles** (`pagoda_objetos.py`): 25 objetos (barriles, carros, pozos, colada, guirnaldas, banderas, barcas…), unas 1.150 copias. Los reparte `detalles()` en el plano con su propio azar: tocarlos no mueve calles ni árboles.
- **Celosías**: entre 12 y 35 m los listones se funden con su color medio; si no, de lejos parpadean.
- **Plano** (`Tools/ciudad_pagoda_plano.py`): los caminos (`CAMINOS`) son curvas que vienen del bosque, y las casas se ponen a su vera. Juntas y con losas en el centro; sueltas y con caminos de tierra hacia fuera.
- **Suelo**: losas, tierra y pétalos caídos van pintados en el material del terreno (`material_terreno.py`, máscara `T_PagodaSuelo`). Si cambia el plano: `material_terreno.py` con `{"solo_mascara": true}`. `Content/DatosJuego/suelo_pagoda.bin` le dice a `ADispersorSuelo` dónde no poner césped.
- **Agua** (`ciudad_pagoda.py`): río y estanque con superficie propia; en el estanque se puede nadar (lago del plugin sin material, como la poza de la cascada).
- **Peces** (C++ `ARioVivo`, lo coloca `ciudad_pagoda.py`): 13 peces a menos de 45 m del jugador, en el río y el estanque, sueltos o en grupos de 2 o 3. Nadan a puntos al azar, descansan y huyen si te acercas. El modelo es el pack gratuito «Arapaima Gigas» con colores de carpa koi; si falta el pack, el río queda sin peces.
- **Vista bajo el agua** (C++ `UVistaBajoAgua`, material `M_BajoAgua` de `bajo_agua.py`): vale para todas las aguas del juego. `AguaSubsystem` apaga el efecto propio del plugin Water, porque sumado al nuestro el mar quedaba casi negro.
- **Trampas resueltas**:
  - las plantas del pack flotaban y giraban: su viento usa el centro del objeto, que en las copias no es el de cada planta. Las plantas del pack van sin viento (`bViento` en `ACiudadSector::AnadirCopias`) y los cerezos llevan uno propio de pocos centímetros;
  - volver a asignar el material al terreno guarda todos sus trozos (170 MB) sin cambios reales: no subirlos (`git restore`);
  - un solo cristal transparente saca la casa entera de Nanite: todos los materiales son opacos o recortados.
  - los materiales de los cerezos necesitan `used_with_voxels`; sin eso, en el juego salen grises;
  - UE 5.8 calcula mal la velocidad del viento en los ensamblados Nanite y las flores salen borrosas, como peinadas. Los cerezos llevan `bWorldPositionOffsetWritesVelocity = false`;
  - las ramas de una nube de flores no pueden nacer todas del mismo punto: desde abajo se ve una estrella;
  - un material de agua no se puede rehacer vaciando sus nodos (queda el del agua repetido y sale gris): se borra y se crea otra vez.
- **Rendimiento** a 1080p, de pie en el suelo: unos 71 fps en la calle, 67 en la plaza, 75 ante la pagoda, 70 entre las casas de las afueras y de 61 a 63 junto al río (medido el 2026-12-08, con los cerezos nuevos y todos los detalles). Los 86 fps de la versión anterior no sirven para comparar: aquel punto de medida puede caer dentro de una casa (hacer siempre una foto del punto).

### Paso 10: Cordillera volcánica entre el Oeste y el Norte (2026-12-07)

Diseño de Eric:
- una muralla de volcanes del mar exterior al mar interior que no se puede rodear por tierra;
- dragones que anidan dentro de los volcanes;
- mineros del Norte que cruzan la cordillera por dentro de los volcanes;
- la aldea de los cazadores de dragones (O3), en una meseta muy por encima de la Forja (N4).

| Qué | Cómo |
|---|---|
| Relieve | `python Tools/cordillera_volcanica.py` (sí va en Git). Solo toca su zona (x 6,5-23,5 km, y 6-18,5 km). Dentro de ella parte siempre de la copia `_sin_cordillera_`, que no va en Git. Tarda 1,5 min. Las tablas del principio (`EJE`, `ANCHO`, `CRESTA`, `VOLCANES`, `NIDOS`, `BRECHAS`, `CANONES`, `MESETA`, `LADERA`) definen la forma. Guarda los datos en `generado/cordillera.json` |
| Muralla | Todo el pie es un acantilado de unos 120 m (78° de mediana; el personaje sube hasta 52°) y las dos puntas caen al mar. Por tierra solo se cruza por los desfiladeros mineros |
| Volcanes | Volcán del Mar (1.950 m), Gran Nido (2.450 m), Volcán de la Mina (2.050 m) y Volcán del Lago (1.650 m). Son calderas de 1.000 a 1.550 m de hondo, con paredes casi verticales, suelo llano y un pozo de lava en el centro |
| Dragones | 13 repisas-nido en las paredes interiores y 5 brechas en los bordes por donde entran y salen volando (`nidos` y `brechas` en `cordillera.json`). Aún no hay dragones |
| Caminos mineros | Desfiladeros de 70 m de ancho que atraviesan el cono hasta el suelo de la caldera: Forja (N4) → Volcán de la Mina → meseta de la aldea, y llanura del norte → Volcán del Mar → selva del oeste |
| Aldea O3 | Meseta a 1.000 m (la Forja está a 460 m). Se sube desde el Oeste por una ladera de 28° con un camino en zigzag de 8 km. `Scripts/Python/cordillera_actores.py` sube a la meseta el lugar descubrible y el letrero de O3 |
| Lava | Quita las coladas y lagos antiguos de la zona en `lava.json` y `T_Lava.png` y pone un lago en el pozo de cada caldera. Después, en Unreal: `lava_liquida.py` |
| En Unreal | `copiar_alturas.py` con `{"rectangulo": [825, 762, 2984, 2349]}`, luego `lava_liquida.py` y `cordillera_actores.py`. Cada PC replanta con `PrepararArboles.ps1 -Plantar` |
| Orden con otros scripts | Si otro script rehace el terreno de la zona desde su propia copia, después hay que pasar `cordillera_volcanica.py --desde_actual`. `lava_mapa.py --cauces` ya lo hace solo al terminar |

#### Suelo volcánico (2026-12-08)

| Qué | Cómo |
|---|---|
| Script | `python Tools/suelo_cordillera.py [--vista]` (sí va en Git). Repinta solo la cordillera (`generado/cordillera_mascara.png`, la escribe `cordillera_volcanica.py`) con un borde suave de unos 150 m. Parte siempre de las copias `*_sin_suelo_cordillera*`, que no van en Git; con `--desde_actual` las rehace (si `generar_todo.py`, `nieve_pinar.py`... han rehecho las capas). Al final pasa `capas_material.py` y `datos_suelo.py` |
| Capas | Ceniza (basalto) en las laderas, regueros rojizos por los barrancos de los conos, costra negra junto a la lava, tierra roja en los desfiladeros, barro en el zigzag y hierba seca en la meseta y en las faldas bajas. La capa Roca se cambia por Ceniza: la roca lleva césped (30 %) |
| Color de zona | Basalto oscuro, crestas algo más claras, fondo de las calderas casi negro, óxido y azufre alrededor de los pozos de lava. El rectángulo del bioma volcánico viejo se borra: debajo se rellena con lo de alrededor y encima cae una "lluvia de ceniza" que se aclara a unos 1,6 km |
| Material | La máscara de la cordillera va en el canal B de `T_Capas_F` (`T_Volcan.png`). Allí el suelo y la roca de las pendientes toman el color de zona (`ColorZonaVolcanCerca` 0,92, `ColorZonaVolcanLejos` 1,0) conservando el relieve de su textura, y el césped visto de lejos solo sale donde hay hierba |
| Rendimiento | Coste cero: ninguna textura nueva ni muestra nueva en el material (`T_Capas_F` ya se leía para las variantes y la lava); solo unas pocas operaciones. Medido: 109 fps de media en el arranque |
| En Unreal | `material_terreno.py` con `{"asignar": false}` (con `true` vuelve a guardar los 131 trozos del landscape sin cambios reales) |

Pendiente:
- las paredes verticales (acantilados, desfiladeros e interior de los cráteres) se ven lisas: hay que cubrirlas con mallas de roca;
- los dragones.

### Qué debe probar el usuario

1. Abre `L_GranContinente` y mira desde arriba: el continente debe tener la forma del mapa 2D, con la cordillera nevada al norte, los volcanes al noroeste y el cañón rojo al sur.
2. Baja al suelo en varias zonas: debe verse hierba, hojarasca, arena, nieve o roca según la zona, y roca en las pendientes fuertes.
3. Pulsa Play: sales junto al lago, mirando a las islas. Corre y planea hasta la granja (O6); debe salir el aviso de lugar descubierto.
4. En el Outliner, carpeta `GranContinente/Camaras`: pilota cada cámara (clic derecho → Pilot) y revisa las vistas.

## Comprobaciones pendientes en el PC (fase 2)

- El actor Landscape mide unos 50 × 38 km (el script lo escribe en el resultado).
- Una traza vertical en N4 (Forja del volcán) da unos 458 m.
- Capturas desde cada cámara para el autor.

## Decisiones y diferencias con la v1 de Claude.ai

- No teníamos el kit original de la v1: el generador se ha reescrito desde el encargo, así que el relieve se parece, pero no es idéntico.
- Las explanadas de los asentamientos se ajustan a las alturas de la tabla 6. Si el terreno nuevo está a más de 150 m de esa altura, la explanada queda a 150 m del terreno, para no crear pozos ni torres. Las diferencias están en `comprobaciones.md`.
- La cordillera se calibra para que la cumbre más alta quede en unos 2610 m.
- El aro de las islas Cardinales se hace con 48 tramos de bloque (no hay un aro entre las formas básicas del motor).
- Cada asentamiento cuenta como lugar descubrible: propuesta de Claude, a confirmar.

## Pendiente de decidir por el autor (no lo decide Claude)

- Nombres y función de los asentamientos con origen «dibujo» (S1–S6, E1, E2, E5–E8, O5, O6).
- El hueco sin decidir del oeste: ¿es O6 u otra cosa?
- El recorrido de la ruta segura.
- Los tamaños reales de las ciudades.
- Mitad o cuarto del planeta (no afecta al 3D).

## Siguientes fases (propuesta, a confirmar)

1. Ruta segura con landscape splines.
2. Material con capas (Landscape Layer Blend con las 9 capas ya generadas).
3. Vegetación con PCG por bioma (máscaras ya generadas).
4. Plugin Water.
5. Versión de 4 m (12447 × 9399).
6. Primera ciudad a escala real.
7. Mapa aparte de las islas Cardinales.
