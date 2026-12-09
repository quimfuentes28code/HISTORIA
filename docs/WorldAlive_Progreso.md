# World Alive: registro de progreso

Sirve para retomar el trabajo si se corta una sesión. Rama: `feature/world-alive-ecosystem`.

## Hecho
- Copia de seguridad local: `Saved/Respaldos/antes_world_alive_20261209.tar` (comprobada).
- Rama creada, con los cambios de Eric incorporados (aldea E5 y suelo volcánico).
- Medición inicial en 23 sitios (`Saved/Medidas/antes/`), repetida en tres sitios para comprobar que es estable (±1 FPS).
- Mapa de biomas, agua y zonas protegidas: `Tools/mapa_naturaleza.py` → `Content/DatosJuego/naturaleza.bin`.
- Código compilado: clima (`ClimaMundo`), fauna (`FaunaSalvaje`, `AnimFauna`), ambiente y sonidos (`AmbienteNatural`), mapa de naturaleza y dispersor por biomas.
- 156 variedades de plantas en `DA_Naturaleza` (`naturaleza_plantas.py`), materiales (`naturaleza_materiales.py`), 95 sonidos, `DA_Fauna` con 17 especies.
- 77 rincones naturales construidos en el mapa (`naturaleza_lugares.py`), sin tocar ningún actor existente.
- Tormenta con cielo cubierto, nieve en zonas frías y suelo mojado con charcos (`material_terreno.py`).
- Probado en el juego: plantas, fauna (cebras, leonas, ciervas, lobos, zorros, aves), noche, lluvia, tormenta, niebla y suelo mojado.
- Commits en la rama: `04d1c1d` (plantas, rincones y sistemas) y `31e0ff4` (tormentas y suelo mojado).
- `THIRD_PARTY_ASSETS.md` con todas las licencias.

## Condiciones de medida
1080p, plan de energía de Windows "Economizador" y programas de fondo abiertos. La medición final se hace igual, con `-HistoriaFijo -HistoriaClima=Despejado`.

## Pendiente del usuario (no bloquea)
- Iniciar sesión en Fab si se quieren más animales (conejos, osos, cabras, caballos).
- `SourceAssets/PolyHaven/pine_roots` (36 MB) sobra y no se sube; Claude no tenía permiso para borrarla.
