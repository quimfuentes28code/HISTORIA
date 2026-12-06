# HISTORIA

Aventura de exploración en tercera persona hecha con **Unreal Engine 5.8** (C++).
La desarrollan dos personas, cada una con su Claude Code. Todo el código, los assets y Git los gestiona Claude.

- **Qué ha cambiado en cada versión**: [HISTORIAL.md](HISTORIAL.md).
- **¿Eres el segundo desarrollador?** Lee [COLABORACION.md](COLABORACION.md).
- **Instrucciones para Claude**: [CLAUDE.md](CLAUDE.md).
- **Assets externos y licencias**: [ASSETS.md](ASSETS.md).
- **Control del editor por MCP**: [docs/MCP.md](docs/MCP.md).

## Requisitos (Windows 11)

- Unreal Engine 5.8.
- Visual Studio 2022 con "Desarrollo de juegos con C++".
- Git con Git LFS, y GitHub CLI.

Para comprobarlo, abre Claude Code en esta carpeta y escribe `/preparar-pc`. Claude revisa el PC e instala lo que falte.

## Primera prueba completa (la hace Claude en el PC)

1. `Tools/ComprobarPC.ps1 -ConfigurarRepo`: ajustes de Git LFS.
2. `Tools/Compilar.ps1`: compila el C++.
3. `Tools/EjecutarPython.ps1 -Script Scripts/Python/crear_mapa_inicial.py`: crea `L_Mundo` con World Partition y OFPA.
4. `python Tools/descargar_polyhaven.py --buscar plants --max 3 --registrar`: plantas CC0.
5. `Tools/EjecutarPython.ps1 -Script Scripts/Python/importar_assets.py`.
6. `Tools/EjecutarPython.ps1 -Script Scripts/Python/colocar_vegetacion.py`.
7. `Tools/EjecutarPython.ps1 -Script Scripts/Python/captura.py -Argumentos '{"nombre":"prueba"}'`: captura para revisar.
8. El usuario abre `HISTORIA.uproject`, pulsa Play y lo prueba. Si lo aprueba: commit, push y desbloqueo.

Los `.ps1` se lanzan con `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <script>`.
