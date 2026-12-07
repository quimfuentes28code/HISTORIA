---
name: instalar-addons
description: Instala en este PC todos los add-ons que necesita HISTORIA y que no van en GitHub - los packs de Fab, el césped, los árboles y la Ciudad de la pagoda. Úsala al actualizar el juego si el aviso de inicio dice que faltan add-ons, o cuando el usuario pida "instala los add-ons", "instala los packs" o "actualiza los archivos del juego".
---

# Instalar todos los add-ons

Lo hace Claude. El usuario no tiene que buscar packs: solo inicia sesión en su cuenta de Epic y da permiso una vez.

## 1. Qué falta

`powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/InstalarAddons.ps1`

Da la lista ordenada (primero lo que el mapa ya usa), con autor, tamaño, enlace y forma de instalarlo.
El juego completo ocupa unos 140 GB en add-ons. Si no cabe todo, instala los IMPRESCINDIBLES y pregunta por el resto.

## 2. Permiso (una sola pregunta)

Di cuántos packs faltan, cuánto ocupan y cuánto espacio queda. Pregunta dos cosas:
- si puedes descargarlos todos;
- si tienen un disco externo o una carpeta de red con la copia `HISTORIA_Addons` del otro PC.

## 3a. Con la copia del otro PC (lo más rápido)

- En el PC que ya los tiene: `Tools/InstalarAddons.ps1 -ExportarA E:\` (disco con 145 GB libres, en formato NTFS o exFAT).
- En este: `Tools/InstalarAddons.ps1 -CopiarDesde E:\HISTORIA_Addons`. No pisa nada que ya exista.
- La copia es solo para los dos miembros del equipo. Cada uno debe añadir también los packs a su biblioteca de Fab (son gratis), para tener la licencia a su nombre.

## 3b. Desde Fab

Fab no se puede descargar por comando: se usa la ventana de Fab dentro de Unreal, con el control del ordenador.
- Pide acceso a **Unreal Editor** y **Epic Games Launcher**. Si no tienes control del ordenador, pide al usuario que lo active en los ajustes de la app de Claude. Si no quiere, dale los enlaces en orden y que pulse él "Add to project".
- El usuario inicia sesión en Epic. Tú nunca escribes contraseñas.
- Mientras instalas no se puede usar el ratón. Avísale y elegid un buen momento.

Packs con `via fab`, de uno en uno:
1. Abre HISTORIA en Unreal con un nivel vacío (con el Gran Continente cargado va muy lento) y abre la ventana de Fab.
2. Busca el nombre. Comprueba el **autor**: hay packs con nombres casi iguales (Old West VOL. 5 y 6, Dragon PBR y pintado a mano).
3. Comprueba que pone **Gratis**. Si pide licencia, la **Personal**. Si cuesta dinero, no lo añadas: apúntalo y díselo al usuario. Si Fab pide aceptar condiciones, que las acepte él.
4. Pulsa "Add to project" y elige la versión 5.8 o, si no hay, la más alta. En los Megascans, calidad **Medium** en el césped.
5. No lances muchas descargas grandes a la vez: se cancelan solas.
6. Cada pocos packs, repite el paso 1 de esta skill para confirmar que están completos.

Packs con `via proyecto` (Epic Games Launcher):
1. Añádelo a la biblioteca en la sección Fab del Launcher. Si no sale en Unreal Engine → Biblioteca, actualiza la lista.
2. "Crear proyecto", en una carpeta temporal fuera de HISTORIA. Mientras tanto ocupa el doble.
3. Con Unreal cerrado: `Tools/InstalarAddons.ps1 -PasarProyecto "<carpeta del proyecto>"`.
4. Goddess Temple va **antes** que Dark Ruins y hay que renombrar cuatro texturas entre medias: `docs/PacksFab.md`.
5. Comprueba que el pack está completo y borra solo el proyecto temporal que creaste tú.

Si Unreal pregunta si quieres importar cambios detectados en archivos: "No importar". Si pregunta si guardas el nivel vacío: no.

## 4. Preparar y construir

Con todos los imprescindibles instalados y Unreal **cerrado** (en segundo plano, tarda entre 1 y 2 horas la primera vez):

`powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/InstalarAddons.ps1 -Preparar`

Compila antes (`Tools/Compilar.ps1`). El script ordena los packs, prepara las texturas, descarga de Poly Haven lo que falte, planta los árboles y construye la Ciudad de la pagoda.
No repite los árboles ni la ciudad si ya están al día. No hace falta esperar a los packs que el mapa aún no usa.

## 5. Comprobar

- Repite el paso 1: no debe quedar nada en [FALTA].
- `git status` no debe mostrar archivos de packs. Si sale alguno, añádelo a `.gitignore`; no lo subas.
- Di al usuario que abra `Jugar HISTORIA.cmd` y vuele hasta la Ciudad de la pagoda y la Aldea agrícola.

## Al añadir un pack nuevo al juego

Apúntalo en `Tools/assets_fab.json` (nombre, enlace, autor, `carpeta`, `mb`, `via`, `instalar`, `obligatorio`), en `.gitignore` y en `ASSETS.md`. Así el otro PC lo instala solo al actualizar.
