# CLAUDE.md — HISTORIA

Instrucciones para el Claude Code de los dos desarrolladores. Léelo entero al empezar cada sesión.

## Quiénes somos y cómo trabajamos

- Dos personas, cada una desde su casa en su propio PC (Windows 11, RTX 4060, Unreal Engine **5.8.4**). Cada una tiene su Claude Code.
  Comparten este repositorio de GitHub: `quimfuentes28code/HISTORIA`, privado.
- **Los usuarios no programan ni usan Git.** Claude hace todo el desarrollo y todo Git:
  - código C++, scripts y assets;
  - pull, commit y push;
  - bloqueos de Git LFS y conflictos.
- Los usuarios solo abren Unreal para jugar y probar.
- Habla siempre en **español sencillo**, sin jerga. Si hace falta un término técnico, explícalo en media frase.
- Antes de pedirles que abran Unreal:
  - si hay que compilar C++, recuérdales que **cierren el editor** primero;
  - diles **qué deben probar**, en 2-4 puntos concretos. Ejemplo: "pulsa Play, corre con Shift y comprueba que el salto llega a la roca".

## El juego

**Aventura de exploración en tercera persona.** El jugador recorre un mundo de estilo anime: corre, salta y planea.
La mecánica principal es **descubrir lugares**: al acercarse a cada uno sale un aviso y el contador "Lugares descubiertos X / N" sube.
Más adelante: un mapa grande con regiones (nieve, volcán, bosque, desierto…), enemigos sencillos, objetos y misiones.

Controles actuales:
- WASD o stick izquierdo para moverse;
- ratón o stick derecho para mirar;
- Espacio o botón A para saltar (si se mantiene en el aire, planea);
- Shift o gatillo izquierdo para correr;
- Ctrl para agacharse (en el agua, bucear).

## Arquitectura

| Ruta | Qué es |
|---|---|
| `HISTORIA.uproject` | Proyecto UE 5.8. Plugins: EnhancedInput, PythonScriptPlugin, EditorScriptingUtilities, Water, ModelContextProtocol y AllToolsets (MCP de Epic) |
| `Source/Historia/` | Módulo C++ `Historia`: toda la lógica del juego |
| `Source/Historia/Public|Private/HistoriaCharacter.*` | Personaje en tercera persona. Controles de Enhanced Input **creados en C++** (sin assets IA_/IMC_) |
| `.../LugarDescubrible.*` | Actor "lugar": zona esférica, marcador que gira y rótulo. `bIsSpatiallyLoaded = false` |
| `.../HistoriaGameState.*` | Progreso: lugares registrados y descubiertos |
| `.../HistoriaHUD.*` | HUD dibujado en C++ (contador y aviso) |
| `.../HistoriaGameMode.*` | Une personaje, HUD y GameState. Es el GameMode por defecto (`Config/DefaultEngine.ini`) |
| `.../EfectosLava.*` | Al pisar la lava: fuego en los pies, chispas y luz. También las burbujas cercanas. Solo visual (aún no hay vida) |
| `.../CiudadSector.*` | Trozo de ciudad: miles de casas y adornos como copias de pocas mallas. Lo rellena `ciudad_pagoda.py` |
| `.../RioVivo.*` | Peces vivos del río y el estanque de la pagoda. Lo coloca `ciudad_pagoda.py` |
| `.../VistaBajoAgua.*` | Vista azulada y algo borrosa con la cámara bajo el agua, en todas las aguas. Material de `bajo_agua.py` |
| `.../AguaSubsystem.*` | Arreglo del plugin Water: engancha cada trozo de agua a su zona (si no, en UE 5.8 a veces no se dibuja) |
| `Config/` | Ajustes. Mapa por defecto `/Game/Mapas/L_Mundo` |
| `Scripts/Python/` | Scripts del editor para crear mapas, importar assets, colocar objetos y sacar capturas. Ayudantes en `historia_comun.py` |
| `Tools/*.ps1` | `ComprobarPC`, `Compilar`, `EjecutarPython`, `Empaquetar`, con funciones comunes en `Comun.ps1` |
| `Tools/InstalarAddons.ps1` | Add-ons que no van en Git: qué falta, copia entre PCs y construcción de árboles y ciudades (skill `instalar-addons`) |
| `Tools/descargar_polyhaven.py` | Descarga modelos CC0 de Poly Haven a `SourceAssets/PolyHaven/<id>/` |
| `SourceAssets/` | Archivos fuente de los assets (FBX y texturas), en LFS. Cada carpeta tiene un `fuente.json` con origen y licencia |
| `Content/` | Assets de Unreal (`.uasset`/`.umap`, en LFS). Con OFPA, cada actor del mapa está en `Content/__ExternalActors__/…` |
| `.claude/` | Plugins del proyecto, aviso de inicio (hook) y skills: `preparar-pc`, `inicio-sesion`, `instalar-addons`, `guardar-cambios`, `empaquetar` |
| `.mcp.json` | Conexión al servidor MCP del editor: `http://127.0.0.1:8000/mcp` |

Principio: **la lógica va en C++; los Blueprints, si hacen falta, son una capa fina** (subclases para asignar mallas, sonidos o valores).
Todo asset que se pueda generar con un script se genera con un script reproducible.

## Al empezar cada sesión (obligatorio) → skill `inicio-sesion`

1. `git pull` y `git lfs pull`.
2. `git lfs locks`: qué tiene bloqueado el compañero.
3. Compilar con `Tools/Compilar.ps1`.
4. Instalar los add-ons que falten → skill `instalar-addons`.
5. Contar al usuario en 2-3 líneas qué ha cambiado desde la última vez.

Si el aviso de inicio (hook `Tools/ComprobarPC.ps1 -Hook`) dice que falta algo, usa la skill `preparar-pc`.

## En cada cambio (obligatorio)

1. **Bloquear** con `git lfs lock <ruta>` los binarios existentes que vayas a modificar (`.uasset`, `.umap`, texturas, modelos).
   - Los archivos nuevos no hace falta bloquearlos.
   - Con OFPA, bloquea solo los archivos de los actores que cambies, no el mapa entero.
2. **Implementar.**
3. **Compilar** si has tocado C++ y corregir todos los errores.
4. **Avisar al usuario** para que lo pruebe en Unreal: cerrar o abrir el editor y qué probar.
5. **Cuando lo apruebe** → skill `guardar-cambios`:
   - nueva versión arriba del todo en `HISTORIAL.md` (qué cambia para el jugador);
   - commit con un mensaje claro en español;
   - `git push`;
   - `git lfs unlock`.

**Prohibido** modificar, mover o borrar archivos bloqueados por el otro usuario. Si hace falta, avisa y propón otra forma.
Por ejemplo: un actor nuevo en vez de editar el bloqueado, o esperar a que lo libere.

**No dejes ningún bloqueo tuyo** al terminar la sesión. `git lfs locks --verify` no debe mostrar nada en "ours".

Nota técnica:
- el repositorio usa `lfs.setlockablereadonly=false` (lo configura `ComprobarPC.ps1 -ConfigurarRepo`);
- así los archivos no quedan en solo lectura y Unreal no da errores;
- por eso Claude comprueba los bloqueos a mano antes de tocar o subir nada.

Si el usuario cambia algo a mano en el editor, `git status` mostrará `.uasset` modificados.
Comprueba que nadie los tiene bloqueados y súbelos con su aprobación.

## Reparto de zonas de trabajo (plantilla: rellenadla vosotros)

Para no pisarse, cada uno trabaja en "su" zona. Claude debe respetarlo y avisar si una petición invade la zona del otro.

| Zona | Responsable | Carpetas o archivos | Notas |
|---|---|---|---|
| Personaje y controles | _(nombre)_ | `Source/Historia/*Character*`, `Content/Personajes/` | |
| Mapa: región norte | _(nombre)_ | actores de `L_Mundo` con X/Y en … | |
| Mapa: región sur | _(nombre)_ | | |
| Enemigos e IA | _(nombre)_ | `Source/Historia/Enemigos/`, `Content/Enemigos/` | |
| Interfaz (HUD, menús) | _(nombre)_ | `Source/Historia/*HUD*`, `Content/UI/` | |
| Sonido y música | _(nombre)_ | `Content/Sonidos/` | `Content/Audio/` es del pack Medieval Village Megascans y Git la ignora |

## Convenciones de código y nombres

C++:
- clases sin macro de exportación (todo vive en el módulo `Historia`);
- `TObjectPtr<>` en los `UPROPERTY`;
- comentarios en español;
- **no escribas acentos ni ñ dentro del código C++**: usa `á`… o evítalos. En los `.md` sí van acentos;
- en los `.ps1`, sin acentos (Windows PowerShell 5.1 los lee mal).

Prefijos de C++ en Unreal:
- `A` para actores (`AHistoriaCharacter`);
- `U` para UObjects y componentes;
- `F` para structs;
- `E` para enums;
- `I` para interfaces;
- `T` para plantillas.

En UE5, `FVector` y `FRotator` usan `double`: cuidado al mezclar con `float` en `FMath::Clamp`/`Min`/`Max`.

Prefijos de assets:

| Prefijo | Tipo |
|---|---|
| `BP_` | Blueprint |
| `WBP_` | Widget |
| `M_` | Material |
| `MI_` | Instancia de material |
| `T_` | Textura |
| `SM_` | Malla estática |
| `SK_` | Malla esquelética |
| `ABP_` | Animation Blueprint |
| `AM_` | Montaje |
| `NS_` | Niagara |
| `S_` / `SC_` | Sonido / Sound Cue |
| `L_` | Nivel |
| `DA_` | Data Asset |
| `IA_` / `IMC_` | Input Action / Mapping Context (si algún día se usan como assets) |

Carpetas de contenido:
- `/Game/Mapas`;
- `/Game/Assets/<Origen>/<id>`, por ejemplo `/Game/Assets/PolyHaven/fern_02`;
- `/Game/Personajes`, `/Game/Enemigos`, `/Game/UI`, `/Game/Sonidos`, `/Game/Materiales` (no uses `/Game/Audio`: es de un pack de Fab y no va en Git).

Al añadir clases C++ nuevas, el editor debe estar **cerrado** al compilar. Live Coding (Ctrl+Alt+F11) solo sirve para cambios dentro de funciones.

## Mapas: World Partition + OFPA

- El mapa principal es `/Game/Mapas/L_Mundo`.
  - Lo crea `Scripts/Python/crear_mapa_inicial.py` con `LevelEditorSubsystem.new_level(ruta, True)`, que activa World Partition.
  - En mapas con World Partition, **One File Per Actor** viene activado: cada actor es un archivo propio.
  - Así los dos podéis añadir cosas al mismo mapa sin conflictos.
- Coloca los actores siempre con scripts o por MCP, con etiqueta y carpeta del Outliner, para poder rehacerlos.
- Los actores que deben estar siempre cargados, como los lugares del contador, usan `bIsSpatiallyLoaded = false`.

## Cómo automatizar el editor

Por orden de preferencia:

1. **MCP de Epic (plugin "Unreal Engine Skills")**, con el editor abierto. Es la vía más directa: crear o mover actores, propiedades, materiales, Blueprints, capturas del visor y Python dentro del editor.
   - El servidor arranca solo al abrir el editor (`Config/DefaultEditorPerProjectUserSettings.ini`). Si no responde, en la consola del editor: `ModelContextProtocol.StartServer`.
   - Es experimental en 5.8. Si falla, usa la vía 2.
   - Antes de una tanda larga de cambios por MCP, comprueba que no hay cambios sin guardar ni subir.
2. **Scripts de Python sin clics**:
   - comando: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/EjecutarPython.ps1 -Script Scripts/Python/<x>.py [-Argumentos '{json}']`;
   - abre el editor, ejecuta el script y lo cierra; el resultado queda en `Saved/Historia/ultimo_resultado.txt`;
   - en UE 5.8 se lanza con `-ExecCmds="py Scripts/Python/_lanzar.py"` (con `-ExecutePythonScript` el editor se cierra nada más acabar y no respeta esperas). El editor se cierra cuando el script llama a `historia_comun.terminar()`; si va a esperar (ticks), llama antes a `historia_comun.terminar_mas_tarde()`;
   - con World Partition, `historia_comun.abrir_mapa()` carga todos los actores del mapa (si no, no hay suelo para los rayos y quedan duplicados);
   - con `-Modo Commandlet` no abre ventana (vale para importar, no para colocar actores ni capturas).
3. Con el editor abierto, sin MCP: el usuario pega `py "Scripts/Python/<x>.py"` en el Output Log (selector "Python").

Reglas para los scripts:
- que se puedan repetir: borran lo que crearon antes, por etiqueta;
- guardan con `historia_comun.guardar_todo()`;
- terminan con `historia_comun.terminar()`.

## Assets: importar, colocar y registrar

**Regla: todo asset externo se registra en `ASSETS.md`** con fecha, nombre, fuente (URL), licencia, autor, archivo fuente, carpeta de Unreal y tamaño.

Por origen:
- **CC0 (Poly Haven, ambientCG, Kenney…)**: Claude los descarga e importa.
  1. `python Tools/descargar_polyhaven.py --buscar plants --max 3 --registrar` (o con ids concretos).
  2. `Tools/EjecutarPython.ps1 -Script Scripts/Python/importar_assets.py` → `/Game/Assets/PolyHaven/<id>`.
  3. `Tools/EjecutarPython.ps1 -Script Scripts/Python/colocar_vegetacion.py -Argumentos '{"centro":[0,0],"radio":3000,"cantidad":40}'`.
  4. Revisa el resultado con una captura: `Scripts/Python/captura.py` o una captura por MCP. Abre la imagen y mírala antes de darlo por bueno.
- **Fab (Quixel Megascans incluido)**: va con la cuenta de Epic del usuario.
  - Dile exactamente qué añadir: nombre del asset, enlace y botón "Add to project" → HISTORIA.
  - **No se sube a GitHub** (pesan demasiado: Black Alder = 8 GB). Cada persona lo añade **una sola vez** en su PC; Git ignora `Content/Assets/Fab/`, `Content/MSPresets/` y `Content/Megaplant_Library/`.
  - Al añadir uno nuevo: apúntalo en `Tools/assets_fab.json` (enlace, autor, carpeta, `mb`, `via`, `instalar`, `obligatorio`). El aviso de inicio (`ComprobarPC.ps1 -Hook`) avisa al compañero si le falta.
  - Después: `Scripts/Python/organizar_fab.py` (lo mueve a `/Game/Assets/Fab/<nombre>`) y `Scripts/Python/preparar_texturas.py` (prepara las texturas una vez por PC; si no, se ven negras o grises).
  - Los árboles **Megaplant** (`/Game/Megaplant_Library`) no se mueven: se rompen.
  - Los Megaplant tienen esqueleto y sus hojas son un ensamblado Nanite: necesitan `r.Nanite.Foliage=1` (ya en `Config/DefaultEngine.ini`) y se plantan con `AArbolesCelda::AnadirInstanciasEsqueleto`. Convertirlos a malla estática pierde las hojas.
  - Choque de los troncos: `Scripts/Python/choques_arboles.py` pone cápsulas por rodajas que siguen el tronco real. Los Megaplant usan mallas invisibles en `/Game/Assets/Fab/MegaplantChoque`. Lo lanza `PrepararArboles.ps1`.
  - Los grupos de Megaplant no deben "tickear" (ya apagado en `ArbolesCelda.cpp`): si tickean, el juego cae a 15 fps.
  - Regístralo en `ASSETS.md` con la licencia de Fab ("Fab Standard License").
- **Meshy (IA)**: plugin Meshy. Requiere plan Pro o superior y gasta créditos: **pregunta siempre antes de generar**.
  - Exporta en FBX o GLB a `SourceAssets/Meshy/<nombre>/` e importa igual.
  - Regístralo como "Generado con Meshy" (revisa las condiciones de uso de Meshy).
- **Nunca** descargues de fuentes dudosas ni con licencias que no permitan usarlo en un juego.

Colocación natural:
- cada objeto se apoya en el suelo con un rayo vertical y se inclina parcialmente según la pendiente;
- giro y escala aleatorios, separación mínima entre objetos y sin pendientes fuertes;
- todo esto ya lo hace `colocar_vegetacion.py` (ver `historia_comun.trazar_suelo` y `rotacion_natural`).

Tamaño del repositorio:
- usa texturas de 1k o 2k salvo que se pida otra cosa;
- **avisa antes de subir** un archivo de más de 50 MB o una tanda de más de 200 MB;
- GitHub LFS gratuito tiene una cuota limitada de almacenamiento y descarga.

## Jugar sin el editor

`Jugar HISTORIA.cmd` (doble clic, en la carpeta del proyecto) abre el juego sin el editor (`Tools/Jugar.ps1`, `-Ventana` para ventana).
Con el Gran Continente, "Play" dentro del editor carga el mapa dos veces y la tarjeta gráfica (8 GB) se queda sin memoria.
Para probar rendimiento, usa siempre esto con el editor cerrado. Medido: unos 86 fps a 1080p (`Tools/MedirRendimiento.ps1`).

## Build jugable → skill `empaquetar`

`powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/Empaquetar.ps1 [-Configuracion Shipping]`

El resultado queda en `Builds/<fecha>/Windows/HISTORIA.exe` y no se sube a Git.

## Si esta sesión corre en la nube (Linux)

No hay Unreal ni Visual Studio: no se puede compilar ni ejecutar scripts del editor.
- Escribe el código con mucho cuidado.
- Sube los cambios a una rama y explica al usuario qué hacer en su PC: abrir Claude Code en la carpeta del proyecto y pedir "compila y prueba lo último".

## Pendiente

1. Primera prueba en el PC: compilar, `crear_mapa_inicial.py`, plantas de Poly Haven y captura (README, sección "Primera prueba").
2. Personaje real: malla esquelética y animaciones (Meshy con rigging, o un personaje de Fab), y cámara pulida.
3. Mapa grande: **hecho en versión 1** (2026-12-02): terreno, agua, cielo, asentamientos y ~1 millón de árboles por zona en `/Game/GranContinente/Mapas/L_GranContinente` (ver `docs/GranContinente.md`; los modelos de árboles se bajan y los árboles se plantan con `Tools/PrepararArboles.ps1`: los árboles plantados **no van en Git**, cada PC los planta). Agua con el plugin Water (mar, lago central, oasis, pantano con islitas y riachuelos, poza): **hecho** (2026-12-03, paso 6 de `docs/GranContinente.md`). Retoques de 2026-12-06 (lava líquida, pinar nevado, torres, pantano, árboles lejanos): paso 7 de `docs/GranContinente.md`. Puente de las ciudades gemelas, cráteres y bosques densos (2026-12-07): paso 8. Packs gratuitos de Fab por zona, para empezar las ciudades: `docs/PacksFab.md`. Ciudad de la pagoda, la primera construida (pueblo en un bosque de cerezos gigantes, con río y estanque) (2026-12-07, `Tools/PrepararCiudades.ps1`, no va en Git): paso 9. Falta: heightmaps de Fab en el desierto. Landscape del **Gran Continente** según `docs/mapa/ESPECIFICACION_MAPA.md` y `docs/mapa/zonas.json` (19 zonas, 50 × 30 km). Faltan decisiones de escala y estilo (sección 7 del documento).
4. Más lugares, minimapa y guardado de partida.
