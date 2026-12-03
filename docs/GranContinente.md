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
- coloca el mar a Z = 0 (120 × 120 km), la poza de la cascada a +55 m y la cascada;
- añade el cielo (sol, atmósfera, luz del cielo, niebla 0,004 y nubes);
- pone un bloque, un letrero y un **lugar descubrible** por asentamiento (27 lugares para el contador);
- el aro de 5,8 km de las islas Cardinales, las 10 cámaras de cine y el plano de referencia oculto;
- un PlayerStart junto a la granja del lago (O6), mirando a las islas.

Los bloques no tienen colisión: el personaje los atraviesa (son solo referencias de tamaño).

### Paso 4: árboles por zona

| Qué | Cómo |
|---|---|
| Modelos | 16 árboles y arbustos CC0 de Poly Haven (abetos, pinos, jacarandá para los cerezos, palmeras, acacias, árboles muertos, árboles del desierto) + Black Alder de Fab. Ocupan 1 GB y **no van en Git**: cada PC los baja e importa con `Tools/PrepararArboles.ps1` (una vez, unos 20 min). |
| Dónde | `python Tools/arboles_mapa.py` calcula cada árbol con las máscaras de bioma, la altura y la pendiente (nada en el agua, en pendientes > 32° ni en los asentamientos). La tabla de especies y densidades por zona está al principio del script. |
| Plantar | `Tools/EjecutarPython.ps1 -Script Scripts/Python/colocar_arboles_mapa.py`: un actor `AArbolesCelda` por trozo de 2 × 2 km con todas las copias como instancias (carpeta del Outliner `GranContinente/Arboles`). Los árboles plantados **sí** van en Git. |
| Todo junto | `Tools/PrepararArboles.ps1 -Plantar [-Densidad 2.0]` |

Los árboles se desvanecen a 700–900 m y los arbustos a 150–200 m, para que el juego vaya fluido.

### Paso 5: relieve de detalle, suelo real y rocas (2026-12-02, versión 2)

| Qué | Cómo |
|---|---|
| Relieve de detalle | `python Tools/generador_mapa/detalle_relieve.py` suma lomas de 900 m, 220 m y 55 m al mapa de alturas, con más fuerza en montañas y bosques y casi nada en el pantano y el desierto. No toca la costa, el agua, las explanadas de los asentamientos ni la garganta de la cascada. Guarda el original como `GranContinente_Alturas_base_…png` y siempre parte de él. La tabla `DETALLE` está al principio del script. Después hay que rehacer el landscape: `gran_continente.py` con `{"rehacer_landscape": true}`. |
| Suelo real | 10 texturas CC0 de Poly Haven, una por capa del generador (hierba, hojarasca, roca con musgo, tierra roja, ceniza, arena, barro, nieve, hielo) más la roca de las pendientes: `python Tools/descargar_texturas_terreno.py`. Después, `python Tools/generador_mapa/capas_material.py` junta las 9 capas en 3 texturas, y `material_terreno.py` crea `M_TerrenoCapas`: las capas siguen las zonas del generador, hay roca en las pendientes de más de unos 32°, y de lejos se ve el color de cada zona. **No van en Git**: `PrepararArboles.ps1` las prepara en cada PC. |
| Rocas | 10 modelos CC0 de Poly Haven: rocas de montaña, rocas con musgo para los bosques y peñascos secos para el sur. Las reparte `arboles_mapa.py` (tabla `ROCAS`) en grupos, también en pendientes. Tienen colisión. |
| Bosques más naturales | Los árboles salen en grupos de la misma especie, con edades y tamaños distintos, separados al menos 3 m. Hay manchas de bosque de 1 km con claros, menos árboles en las pendientes y un límite del bosque irregular. |
| Sin bloques | Ya no hay cajas de color en los asentamientos. Los letreros solo se ven en el editor. |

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
