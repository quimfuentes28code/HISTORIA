---
name: guardar-cambios
description: Sube a GitHub un cambio de HISTORIA ya probado y aprobado por el usuario - commit con mensaje claro, push y liberación de los bloqueos de Git LFS. Úsala cuando el usuario diga "funciona", "súbelo", "guárdalo" o "vale, está bien", y al terminar la sesión.
---

# Guardar y compartir cambios

Solo después de que el usuario haya probado el cambio en Unreal y diga que está bien.

1. `git status`. Revisa que solo se suben archivos de este cambio. Nunca `Binaries/`, `Intermediate/`, `Saved/`, `DerivedDataCache/` ni `Builds/`.
2. **Tamaño**: si algún archivo nuevo pesa más de 50 MB, o el total pasa de 200 MB, avisa al usuario antes de subir y propón una versión más ligera (texturas de 1k o 2k).
3. **Bloqueos**: comprueba con `git lfs locks` que ningún `.uasset`/`.umap` modificado está bloqueado por el compañero. Si lo está, NO subas ese archivo: avisa y propón otra forma de hacerlo.
4. `git pull` antes de subir (con merge). Si cambia código, vuelve a compilar.
5. **Historial**: añade arriba del todo en `HISTORIAL.md` una versión nueva (número siguiente, fecha y lista corta de lo que cambia para el jugador, en español sencillo). El código del commit se pone en la siguiente subida, o con un segundo commit pequeño si se quiere al momento.
6. `git add <archivos concretos>` y `git commit` con un mensaje en español que diga qué cambia para el jugador. Por ejemplo: "Salto más alto y planeo más lento".
7. `git push`. Si falla por cambios nuevos del compañero: `git pull` y repite.
8. **Desbloquear** lo que bloqueaste para este cambio: `git lfs unlock <archivo>` (`git lfs locks --verify` lista los tuyos).
9. Dile al usuario en una línea que ya está subido y que su compañero lo verá al empezar su próxima sesión.

Al terminar la sesión no puede quedar ningún bloqueo tuyo: `git lfs locks --verify` debe salir vacío en la sección "ours".
