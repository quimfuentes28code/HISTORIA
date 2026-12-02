---
name: preparar-pc
description: Comprueba e instala en el PC con Windows todo lo necesario para desarrollar HISTORIA (Git, Git LFS, GitHub CLI, Visual Studio con C++ para juegos, Unreal Engine 5.8, Node.js y Meshy) y deja el repositorio configurado. Úsala la primera vez que alguien abre el proyecto, cuando el aviso de inicio dice que falta algo, o cuando el usuario pida "prepara mi PC" o "instala lo necesario".
---

# Preparar el PC para HISTORIA

El usuario NO es programador. Habla en español sencillo, un paso cada vez, y pide permiso antes de instalar nada.

## 1. Comprobar

Ejecuta:

```
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/ComprobarPC.ps1
```

Resume el resultado en una lista corta: qué hay y qué falta.

## 2. Instalar lo que falte (con permiso del usuario)

Explica para qué sirve cada cosa en una frase y pregunta si lo instalas. Después ejecuta, solo con lo que falte:

```
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/ComprobarPC.ps1 -Instalar Git,GitHubCLI,VisualStudio,EpicLauncher,NodeJS,MeshyCLI
```

| Nombre | Para qué | Notas |
|---|---|---|
| `Git` | Guardar y compartir el proyecto (incluye Git LFS) | Imprescindible |
| `GitHubCLI` | Hablar con GitHub (invitaciones, repositorio) | Imprescindible |
| `VisualStudio` | Compilar el código C++ del juego | 20-30 GB, tarda 20-60 min. Windows pedirá permiso de administrador |
| `EpicLauncher` | Instalar Unreal Engine | Solo si no está el Epic Games Launcher |
| `NodeJS` | Lo necesita Meshy | Opcional, solo si vais a generar modelos con Meshy |
| `MeshyCLI` | Generar modelos 3D con IA | Opcional. Requiere plan de pago de Meshy (Pro o superior) |

Avisa: Windows puede mostrar ventanas de "¿Permitir cambios?". Hay que pulsar **Sí**.

## 3. Pasos que el usuario hace a mano (dale estos textos tal cual)

- **Unreal Engine 5.8**: "Abre el Epic Games Launcher, inicia sesión con tu cuenta de Epic, ve a *Unreal Engine* → *Biblioteca*, pulsa el **+** amarillo junto a *Versiones del motor*, elige **5.8** y pulsa *Instalar*. Ocupa unos 60 GB."
- **Sesión de GitHub** (si falta): "Escribe aquí en Claude, tal cual: `! gh auth login --web -h github.com -p https`. Se abrirá el navegador: copia el código que aparece, pégalo en la web y acepta."
- **Meshy** (opcional): "Escribe: `! meshy auth login` y entra con tu cuenta de Meshy en el navegador."
- **Identidad de Git** (si falta): pregunta nombre y correo y ejecuta tú `git config --global user.name "..."` y `git config --global user.email "..."`.

## 4. Configurar el repositorio

```
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/ComprobarPC.ps1 -ConfigurarRepo
```

## 5. Plugins de Claude

Este proyecto activa dos plugins en `.claude/settings.json`: **Unreal Engine Skills** (Epic, controla el editor por MCP) y **Meshy**. Si Claude Code preguntó al abrir la carpeta si instalarlos, el usuario debe decir que sí. Si no aparecen en `/plugin`, indica:
- `/plugin marketplace add anthropics/claude-plugins-official` y `/plugin install unreal-engine-skills-for-claude-code@claude-plugins-official`
- `/plugin marketplace add meshy-dev/meshy-3d-agent` y `/plugin install meshy-3d-generation@meshy-3d-agent`

## 6. Primera compilación y comprobación final

1. Vuelve a ejecutar la comprobación del paso 1: debe salir todo en verde (salvo lo opcional).
2. Si Unreal y Visual Studio están: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/Compilar.ps1`.
3. Si compila, dile al usuario: "Ya está todo listo. Haz doble clic en `HISTORIA.uproject` para abrir el juego en Unreal. Para probar, pulsa el botón ▶ (Play) arriba."
