---
name: empaquetar
description: Crea una versión jugable de HISTORIA para Windows (un .exe que se puede pasar a otras personas) con RunUAT BuildCookRun. Úsala cuando el usuario pida "haz una build", "empaqueta el juego", "quiero una versión para pasar" o similar.
---

# Empaquetar una versión jugable

1. Pide al usuario que cierre el editor de Unreal.
2. Compila: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/Compilar.ps1`.
3. Empaqueta: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/Empaquetar.ps1 -Configuracion Development`.
   Para una versión final, sin consola de depuración, usa `-Configuracion Shipping`. La primera vez puede tardar 30-60 minutos.
4. Si falla, busca en la salida la primera línea con `Error:` y corrígela. Si es de contenido, por ejemplo un asset roto, dilo con claridad.
5. Cuando termine, dile al usuario dónde está el juego: `Builds\<fecha>\Windows\HISTORIA.exe`. Para compartirlo, hay que comprimir la carpeta `Windows` entera en un .zip.
   Las builds **no se suben a GitHub** (`Builds/` está en `.gitignore`).
