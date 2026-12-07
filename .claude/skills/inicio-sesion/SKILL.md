---
name: inicio-sesion
description: Rutina obligatoria al empezar a trabajar en HISTORIA - baja los cambios del compañero, revisa sus bloqueos de Git LFS, compila, instala los add-ons que falten y resume en 2-3 líneas qué ha cambiado. Úsala al comienzo de cada sesión o cuando el usuario diga "empezamos", "¿qué hay nuevo?" "actualiza" o "actualiza los archivos del juego".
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
5. **Add-ons** (packs de Fab, césped, árboles y ciudades; no están en Git): `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/ComprobarPC.ps1 -Hook`. Ejecútalo siempre **después** de bajar los cambios: la lista puede haber crecido.
   - Si falta algo, sigue con la skill `instalar-addons`, que los instala todos. No le des al usuario una lista de enlaces para que lo haga él, salvo que no haya otra forma.
6. **Resumen al usuario (2-3 líneas, sin jerga)**: qué ha cambiado desde la última vez (`git log --oneline` desde el commit anterior a la bajada), qué está bloqueando el compañero, si falta algún add-on y si todo compila.
