# Servidor MCP para Unreal: recomendación

*Revisado en diciembre de 2026, con Unreal Engine 5.8.4.*

## Qué es un MCP

Un MCP (Model Context Protocol) es un "enchufe" que permite a Claude **controlar el editor de Unreal mientras está abierto**.
Sin él, Claude solo puede escribir código y lanzar scripts que abren y cierran el editor.
Con él, puede actuar en vivo sobre el proyecto que tienes en pantalla.

## Recomendado: Unreal MCP oficial de Epic + plugin "Unreal Engine Skills"

- **Qué es**: Unreal 5.8 trae de serie un servidor MCP experimental de Epic, formado por dos plugins del motor:
  - `ModelContextProtocol`: el servidor;
  - `AllToolsets`: las herramientas.
  El plugin de Claude Code **Unreal Engine Skills**, de Epic Games, se conecta a ese servidor y enseña a Claude a usarlo.
  Está en el directorio oficial de plugins de Anthropic.
- **Por qué este**:
  - es oficial (Epic) y viene con el motor, así que no hay que descargar nada de terceros;
  - es el que más herramientas tiene (más de 30 grupos);
  - se actualizará junto con el motor.
- **Qué le permite a Claude**:
  - crear, mover, duplicar y borrar actores en el nivel;
  - leer y cambiar propiedades;
  - crear o editar materiales, Blueprints, widgets, Niagara, Sequencer, State Trees y Control Rigs;
  - **sacar capturas del visor del editor** para revisar cómo queda algo;
  - ver el Output Log;
  - ejecutar Python dentro del editor;
  - lanzar Live Coding y tests automáticos.
- **Cómo está configurado en este proyecto**:
  - `HISTORIA.uproject` activa `ModelContextProtocol` y `AllToolsets`, solo en el editor;
  - `Config/DefaultEditorPerProjectUserSettings.ini` hace que el servidor arranque solo al abrir el editor, en `127.0.0.1:8000`;
  - `.mcp.json` le dice a Claude Code dónde conectarse;
  - `.claude/settings.json` activa el plugin para los dos usuarios.
  - Si no arranca solo, en la consola del editor (tecla º): `ModelContextProtocol.StartServer`.

## Riesgos (y cómo los reducimos)

| Riesgo | Qué significa | Cómo lo reducimos |
|---|---|---|
| Acceso amplio al editor | Claude puede cambiar o borrar assets de golpe | Claude pide permiso por herramienta (no uses `--dangerously-skip-permissions`). Antes de tandas grandes se guarda y se sube a Git, así que todo se puede deshacer |
| Ejecuta Python | Una herramienta ejecuta código Python con acceso al disco | Igual que arriba: aprobación por llamada |
| "Localhost" no es una barrera total | Cualquier programa de tu propio PC podría conectarse al puerto 8000 mientras el editor está abierto | No se abre a internet ni a la red local. Úsalo solo en tu PC personal |
| Experimental | En 5.8 hay informes de servidores que no exponen herramientas o cortan la conexión | Si falla, Claude usa los scripts de `Tools/EjecutarPython.ps1`, que no dependen del MCP |

## Alternativas que existen (no recomendadas ahora)

Hay varios servidores MCP de la comunidad: `ue-mcp`, `UnrealMCP`, Jutsu Unreal MCP, "Editor Agent Bridge" en Fab, etc.
Tenían sentido antes de que Epic sacara el suyo. Ahora suponen instalar código de terceros con el mismo nivel de acceso y menos soporte.
Solo los consideraríamos si el oficial no funcionara en vuestros PCs.

## Fuentes

- Epic: [Unreal MCP in Unreal Editor](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor)
- Plugin: [epicgames/unreal-engine-skills-for-claude-code-plugin](https://github.com/epicgames/unreal-engine-skills-for-claude-code-plugin) · [ficha en claude.com](https://claude.com/plugins/unreal-engine-skills-for-claude-code)
- Foros de Epic (problemas conocidos en 5.8): [no expone herramientas](https://forums.unrealengine.com/t/5-8-stable-mcp-is-not-initializing-exposing-tools-was-no-an-issue-in-5-8-preview/2729455) · [corta la conexión](https://forums.unrealengine.com/t/5-8-experimental-modelcontextprotocol-mcp-server-instantly-drops-connections/2729488)
