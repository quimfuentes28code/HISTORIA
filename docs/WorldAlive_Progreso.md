# World Alive: registro de progreso

Sirve para retomar el trabajo si se corta una sesión. Rama: `feature/world-alive-ecosystem`.

## Hecho
- Copia de seguridad local: `Saved/Respaldos/antes_world_alive_20261209.tar` (comprobada).
- Rama creada, con los cambios de Eric incorporados (aldea E5 y suelo volcánico).
- Mapa de biomas, agua y zonas protegidas: `Tools/mapa_naturaleza.py` → `Content/DatosJuego/naturaleza.bin`.
- Sonidos libres (National Park Service y sintetizados): `Tools/descargar_sonidos.py`.
- Recorrido de medición con 23 puntos: `Tools/medir_recorrido.py` y `Tools/recorrido.json`.
- Plantas, raíces y troncos CC0 de Poly Haven descargados (15).
- Árboles replantados en este PC: 1.870.491 en 347 trozos.
- `PruebaRecorrido` compilado y probado.
- Escritos, sin ejecutar: `naturaleza_plantas.py` (plantas por bioma), `naturaleza_lugares.py` (77 rincones naturales), suelo mojado en `material_terreno.py` y `Config/DefaultScalability.ini`.

## En marcha
- Medición inicial: `python Tools/medir_recorrido.py antes`. Durante `bosque_muerto`, `canon` y `cerezos` hubo cálculos en el PC: hay que repetir esos tres.
- Condiciones: 1080p, plan de energía de Windows "Economizador" y programas de fondo abiertos. Repetir igual en la medición final.
- Código nuevo en `Saved/Historia/wa/`, sin compilar: clima, fauna, sonidos y dispersor por biomas.

## Siguiente
1. Pasar el código a `Source/Historia` y compilar.
2. Ejecutar `naturaleza_materiales.py`, `naturaleza_sonidos.py`, `importar_assets.py`, `naturaleza_plantas.py` y `naturaleza_fauna.py`.
3. Validar una zona de 500 × 500 m, y después todo el mapa (`naturaleza_lugares.py`, `material_terreno.py`).

## Pendiente del usuario (no bloquea)
- Iniciar sesión en Fab si se quieren más animales (conejos, osos, cabras, caballos).
- `SourceAssets/PolyHaven/pine_roots` (36 MB) sobra y no se sube; Claude no tenía permiso para borrarla.
