---
name: inicio-sesion
description: Rutina obligatoria al empezar a trabajar en HISTORIA - baja los cambios del compañero, revisa sus bloqueos de Git LFS, compila y resume en 2-3 líneas qué ha cambiado. Úsala al comienzo de cada sesión o cuando el usuario diga "empezamos", "¿qué hay nuevo?" o "actualiza".
---

# Inicio de sesión

1. **Estado local**: `git status`. Si hay cambios sin subir de una sesión anterior, cuéntaselo al usuario antes de seguir. Si son suyos y están aprobados, súbelos con la skill `guardar-cambios`.
2. **Bajar cambios**: `git pull` (con merge, nunca rebase) y después `git lfs pull`.
   - Si hay conflicto en código o texto, resuélvelo tú conservando el trabajo de ambos y explícalo en una frase.
   - Si hay conflicto en un binario (`.uasset`/`.umap`), NO elijas tú: pregunta al usuario qué versión conservar, y avisa de que la otra se perderá.
3. **Bloqueos**: `git lfs locks`. Apunta qué archivos tiene bloqueados el compañero. Esos archivos **no se tocan** en esta sesión.
   Avisa también de bloqueos *tuyos* que se quedaron de otra sesión: libéralos si ya no hacen falta.
4. **Compilar** (solo en Windows): `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/Compilar.ps1`.
   - Código 3 = el editor está abierto: pide al usuario que lo cierre y repite.
   - Si falla, arréglalo antes de hacer nada más.
5. **Assets de Fab** (no están en Git): `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/ComprobarPC.ps1 -Hook`, que los compara con `Tools/assets_fab.json`.
   - Si falta alguno obligatorio: dale al usuario el nombre y el enlace, y dile que pulse "Add to project" → HISTORIA. Solo hace falta una vez por PC.
   - Cuando lo haya añadido: `Scripts/Python/organizar_fab.py` y después `Scripts/Python/preparar_texturas.py` (con `Tools/EjecutarPython.ps1`).
   - **Flora nueva del compañero**: si la bajada cambió `Tools/assets_fab.json` o algo de los árboles (`Tools/arboles_mapa.py`, `Tools/PrepararArboles.ps1`, `Scripts/Python/colocar_arboles_mapa.py`, `choques_arboles.py`, `colores_otono.py`, `arreglar_follaje.py`), mira `git diff --stat ORIG_HEAD HEAD -- Tools Scripts/Python`. Luego recuérdale al usuario **toda** la lista de add-ons de flora de `Tools/assets_fab.json`, aunque ya tenga algunos:
     - nombre y enlace de cada uno;
     - si es obligatorio;
     - si ya lo tiene en su PC.
     Los que falten se añaden en Fab con "Add to project" → HISTORIA. Los Megaplant (`/Game/Megaplant_Library`) no se mueven de carpeta.
   - Cuando los tenga todos: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/PrepararArboles.ps1 -Plantar`, con el editor cerrado. Tarda un buen rato. Prepara los modelos, crea el choque de los troncos y planta los árboles por biomas igual que en el otro PC. Los árboles plantados no van en Git.
6. **Resumen al usuario (2-3 líneas, sin jerga)**: qué ha cambiado desde la última vez (`git log --oneline` desde el commit anterior a la bajada), qué está bloqueando el compañero, si falta algún asset de Fab y si todo compila.
