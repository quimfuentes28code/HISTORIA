# Cómo unirte al proyecto HISTORIA

Guía para el segundo desarrollador. **No hace falta saber programar ni usar Git**: lo hace todo Claude Code.
Tú le pides cosas en lenguaje normal y pruebas el juego en Unreal.

---

## 1. Aceptar la invitación de GitHub (2 minutos)

1. Te llegará un correo de GitHub: "quimfuentes28code invited you to collaborate on HISTORIA".
2. Pulsa **View invitation** → **Accept invitation**.
   - Si no ves el correo, entra en <https://github.com/quimfuentes28code/HISTORIA> con tu cuenta (**Misco23**) y acepta allí.

## 2. Lo mínimo para empezar (5 minutos)

Necesitas **Claude Code** en tu PC. Ya lo tienes.

Abre Claude Code en cualquier carpeta, por ejemplo en `Documentos`, y pega este mensaje tal cual:

> Instala Git y GitHub CLI con winget si no los tengo. Luego ayúdame a iniciar sesión en GitHub con mi cuenta Misco23
> y clona el repositorio privado https://github.com/quimfuentes28code/HISTORIA en `Documentos\Unreal Projects\HISTORIA`.
> Cuando termine, dime cómo abrir Claude Code dentro de esa carpeta.

Claude te guiará. Cuando te pida iniciar sesión en GitHub, se abrirá el navegador: copia el código, pégalo y acepta.

## 3. Instalar todo lo demás (Claude lo hace por ti)

1. Cierra Claude Code y ábrelo **dentro de la carpeta `HISTORIA`**.
   - En la app de escritorio, elige esa carpeta como proyecto.
   - En una terminal, escribe `cd "Documentos\Unreal Projects\HISTORIA"` y después `claude`.
2. Claude Code te preguntará si confías en la carpeta: di que **sí**.
3. Te ofrecerá instalar los **plugins del proyecto**, *Unreal Engine Skills* y *Meshy*: di que **sí**.
4. Al arrancar, el proyecto revisa tu PC solo y Claude te dirá qué falta. Escribe:

   > /preparar-pc

   Claude instalará, con tu permiso, lo que falte:

   | Programa | Para qué | Cómo se instala |
   |---|---|---|
   | Git + Git LFS | Compartir el proyecto | Claude, automático |
   | GitHub CLI | Hablar con GitHub | Claude, automático |
   | **Visual Studio 2022** (C++ para juegos) | Compilar el juego | Claude, automático. Ocupa 20-30 GB y tarda un rato |
   | Epic Games Launcher | Instalar Unreal | Claude, automático |
   | **Unreal Engine 5.8** | El motor | **Tú**: Epic Games Launcher → Unreal Engine → Biblioteca → **+** → 5.8 → Instalar (unos 60 GB) |
   | Node.js + Meshy | Generar modelos 3D con IA (opcional, de pago) | Claude, si lo quieres |

   Windows te pedirá varias veces "¿Permitir que esta aplicación haga cambios?": pulsa **Sí**.

5. Cuando todo esté instalado, Claude compilará el proyecto y te dirá que ya puedes abrirlo.

> ⚠️ Los dos tenemos que usar **exactamente la misma versión de Unreal (5.8)**.

## 4. El día a día

1. **Abre Claude Code en la carpeta `HISTORIA`.** Al empezar, Claude:
   - baja los cambios de tu compañero;
   - mira qué archivos tiene "bloqueados" (los que está tocando él);
   - compila;
   - te cuenta en 2-3 líneas qué hay de nuevo.
2. **Pide lo que quieras**, en lenguaje normal. Ejemplos:
   - "Busca plantas gratis y ponlas alrededor del punto de inicio".
   - "El salto es muy bajo, súbelo un poco".
   - "Añade un enemigo que persiga al jugador".
3. **Claude te avisa cuándo probar.** Si te pide cerrar Unreal, ciérralo, porque tiene que compilar.
   Luego abre `HISTORIA.uproject` con doble clic y pulsa ▶ **Play**.
4. **Dile si te gusta.** Si dices "perfecto, súbelo", Claude lo guarda en GitHub y tu compañero lo verá en su próxima sesión.
   Si no, dile qué cambiar.
5. **Antes de irte**, dile "terminamos por hoy". Claude subirá lo pendiente y liberará los archivos que tenía bloqueados.

### Reglas de oro

- **No toques Git ni muevas archivos del proyecto a mano.** Pídeselo a Claude.
- Si cambias algo directamente en el editor de Unreal, díselo a Claude para que lo guarde y lo suba.
- Antes de empezar algo grande, poneos de acuerdo en **quién toca qué**: rellenad la sección "Reparto de zonas de trabajo" de `CLAUDE.md`.
  Claude te avisará si lo que pides choca con lo que está haciendo tu compañero.
- Si algo va mal, cuéntaselo a Claude con tus palabras: "al pulsar Play sale un error rojo que dice…". Una captura de pantalla también ayuda.

## 5. Probar el juego

- WASD para moverse, ratón para mirar.
- Espacio para saltar; si lo mantienes en el aire, planeas.
- Shift para correr.
- Acércate a los conos flotantes para **descubrir lugares**. El contador está arriba a la izquierda.
- Esc para salir del modo Play.
