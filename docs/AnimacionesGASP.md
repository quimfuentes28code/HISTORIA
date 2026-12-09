# Animaciones del Game Animation Sample (GASP) en el avatar

Aprobado por Quim el 2026-12-09. **Aún no está instalado.** Este documento es el plan para que el Claude del PC lo integre
bien: el avatar debe ganar los movimientos nuevos **sin perder nada de lo que ya funciona**.

## Qué es

- **Game Animation Sample Project** de Epic: más de 500 animaciones (andar, correr, frenar, girar, saltar, caer, trepar,
  deslizarse…). Elige en cada momento la animación que mejor encaja con el movimiento real ("motion matching").
- Gratis, de Epic, actualizado para **Unreal 5.8**. Epic permite usar las animaciones en juegos propios y pasarlas a otros personajes.
- Fab: <https://www.fab.com/listings/880e319a-a59e-4ed2-b268-b32dac7fa016> · Documentación: <https://dev.epicgames.com/documentation/unreal-engine/game-animation-sample-project-in-unreal-engine>
- Es un **proyecto completo** (no tiene "Add to project"): `via: proyecto` en `Tools/assets_fab.json`.

## Lo que NO se puede romper (comprobar antes y después)

El personaje es C++ (`Source/Historia/Private/HistoriaCharacter.cpp`). Hoy hace:

1. **Avatar de VRoid** con las animaciones del maniquí pasadas a su esqueleto (`Scripts/Python/retarget_avatar.py`,
   `/Game/Personajes/ElCreadorMK/Animaciones/ABP_Unarmed`).
2. **Físicas del pelo y la capa**: las pone el AnimBlueprint "Post" que VRM4U asigna a la malla del avatar.
3. **Planear** (Espacio en el aire), **nadar y bucear** (sin animación propia: el cuerpo se tumba), **agacharse**
   (montajes `AM_Agachado_*`).
4. Si falta el avatar, usa el maniquí Quinn. **Si falta GASP en un PC, todo debe seguir igual que ahora** (mismo patrón de `FClassFinder`).

## Plan

### 1. Traerlo al juego en UNA carpeta propia (para que no choque con nada)

GASP trae carpetas con nombres que ya usamos o que usan los packs (`Characters/Mannequins`, `Blueprints`, `Audio`…).
Copiarlas tal cual mezclaría versiones distintas del maniquí. Por eso:

1. El usuario: Epic Games Launcher → Fab → Game Animation Sample → **Crear proyecto**, versión **5.8**, en una carpeta temporal
   (por ejemplo `C:\Temp\GASP58`). Pesa varios GB.
2. Claude, **en ese proyecto temporal** y con Unreal: mover todo su contenido a `/Game/GASP/` con el propio Unreal
   (mover desde el editor o por Python con `EditorAssetLibrary.rename_directory`, que arregla las referencias) y después
   "Fix Up Redirectors". Comprobar que su mapa de ejemplo sigue funcionando.
3. Copiar al juego solo `Content/GASP/` con `Tools/InstalarAddons.ps1 -PasarProyecto C:\Temp\GASP58` (no pisa nada existente).
4. **Plugins**: copiar a `HISTORIA.uproject` los plugins que activa el `.uproject` de GASP y que no tengamos
   (motion matching, Chooser, warping…). Copiar la lista exacta de su `.uproject`, no de memoria.
5. Añadir `Content/GASP/` a `.gitignore` y actualizar la entrada de `Tools/assets_fab.json` (`carpeta`, `mb` reales, `instalar: true`).
6. Borrar el proyecto temporal.

### 2. Conectarlo al personaje (sin cambiar de clase de personaje)

No se usa el personaje de ejemplo de GASP (su Blueprint con su propio movimiento): se queda nuestro `AHistoriaCharacter` en C++.

1. Abrir el AnimBlueprint principal de GASP y apuntar **qué datos lee del personaje** (nodos Cast, interfaces, variables:
   tipo de paso andar/correr/esprintar, agachado, trayectoria…). Darle esos datos desde `AHistoriaCharacter`
   (propiedades `BlueprintReadOnly` o una interfaz pequeña) o con una subclase fina del AnimBlueprint.
   Ajustar la velocidad de andar y correr de GASP a la nuestra (Shift = correr).
2. **Pasarlo al avatar en tiempo real**: una malla de maniquí invisible ejecuta el AnimBlueprint de GASP y la malla del avatar
   copia la pose con "Retarget Pose From Mesh" usando un retargeter del maniquí de GASP al avatar (rehacerlo con
   `retarget_avatar.py`, con las mismas cadenas VRoid). Así el motion matching trabaja con su esqueleto original.
3. **Las físicas siguen en el avatar**: el AnimBlueprint "Post" de VRM4U debe seguir activo en la malla del avatar. Comprobar
   que el pelo y la capa se mueven igual que antes.
4. **Planear, nadar, bucear y agacharse** no vienen en GASP (o no como los nuestros): cuando el personaje planea o nada,
   usar las poses actuales (por ejemplo, un estado del AnimBlueprint que cambia a nuestra pose, o el AnimBlueprint actual
   para esos modos). Agacharse: usar el de GASP si lo trae y queda bien; si no, los montajes actuales.
5. **Respaldo**: si `/Game/GASP` no existe en un PC, el C++ carga lo de siempre. Compilar con el editor cerrado.

### 3. Comprobar

- Rendimiento: `Tools/MedirRendimiento.ps1` antes y después (hoy unos 86 fps a 1080p). El motion matching gasta CPU:
  solo para el jugador. Los NPC siguen con animaciones sencillas.
- Capturas o vídeo corto del avatar andando, corriendo, girando, frenando, saltando y planeando.

## Qué debe probar el usuario (con `Jugar HISTORIA.cmd`, editor cerrado)

1. Andar y correr con Shift en círculos y en zigzag: los giros y las frenadas se ven naturales, sin patinar.
2. Saltar desde una roca y planear manteniendo Espacio: salta, planea y aterriza bien.
3. Meterse en el agua y bucear con Ctrl; agacharse bajo un tronco: todo sigue funcionando.
4. El pelo y la capa del avatar se mueven como antes.

## Después (no aprobado todavía)

Para NPC (vecinos, mercaderes): personajes de Paragon (Epic, gratis, solo juegos de Unreal y sin usar el nombre "Paragon")
o Anima (chica anime con físicas de pelo, esqueleto de Epic, probado hasta 5.5), con estas mismas animaciones.
