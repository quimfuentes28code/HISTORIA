# World Alive — informe final

Rama: `feature/world-alive-ecosystem` (no se ha tocado `main`). Fecha: 2026-12-09. Coste: 0 €.

## Qué cambia para el jugador

- **Plantas por bioma**: 156 variedades (flores, helechos, matas, setas, troncos caídos, raíces, palmeras, suculentas…) que crecen en corros naturales según el bioma, el suelo, la pendiente y la cercanía del agua. Se mueven con el viento, se apartan al pasar y se mojan con la lluvia. No crecen en pueblos, casas, caminos ni en la ciudad de la pagoda.
- **77 rincones naturales** sin construcciones humanas: árboles ancianos enormes, troncos gigantes caídos, corros de menhires, agujas de hielo y de arenisca, columnas de basalto y rocas grandes en las orillas. Colocados en claros, sin tocar ningún actor que ya existía.
- **Fauna salvaje** (17 especies): ciervos y ciervas, zorros, jabalíes, lobos, cebras, elefantes, rinocerontes, hipopótamos, leones y leonas, cocodrilos, cuervos, palomas, gaviotas, águilas y arapaimas en ríos y lagos. Cada especie vive en su bioma, tiene su horario (de día, de noche o al atardecer), va en grupo, pasta, descansa y huye del jugador. Aparecen lejos y fuera de la vista, nunca de golpe delante de la cámara. No hay combate ni cambios en el combate.
- **Insectos y partículas**: mariposas, abejas, libélulas y luciérnagas de noche; polen, pétalos, hojas, ceniza y polvo según la zona.
- **Día, noche y tiempo**: ciclo de día y noche con cielo estrellado, y tiempo que cambia (despejado, nublado, niebla, lluvia, aguacero, tormenta con rayos, nieve en zonas frías). Con mal tiempo el cielo se cubre, el sol se apaga, las sombras se suavizan y el suelo se oscurece y forma charcos.
- **Sonido**: ambiente propio de cada bioma y de cada hora (pájaros al amanecer, grillos y búhos de noche, ranas en el pantano), lluvia, viento, mar, llamadas de los animales y pisadas según el suelo.

## Cómo se ha hecho (arquitectura modular)

| Pieza | Qué hace |
|---|---|
| `Tools/mapa_naturaleza.py` → `Content/DatosJuego/naturaleza.bin` | Mapa de biomas, agua y zonas protegidas (pueblos, casas, caminos) |
| `UMapaNaturaleza` | Lee ese mapa en el juego: bioma, humedad y zona protegida de cada punto |
| `ADispersorSuelo` + `DA_Naturaleza` | Planta y quita las plantas alrededor de la cámara, por trozos, con un presupuesto de tiempo por fotograma |
| `AFaunaSalvaje` + `DA_Fauna`, `UAnimFauna` | Grupos de animales simulados también lejos (sin dibujarlos), comportamiento y animaciones |
| `AClimaMundo` | Hora, tiempo, viento, luz, nubes, niebla, lluvia y nieve; publica todo en `MPC_Naturaleza` para los materiales |
| `AAmbienteNatural` | Sonidos de ambiente, insectos y pisadas |
| `Scripts/Python/naturaleza_*.py`, `material_terreno.py` | Crean de forma repetible materiales, plantas, fauna, sonidos, rincones y el suelo mojado |
| `Config/DefaultScalability.ini` | Densidad de plantas, partículas y número de animales por nivel de calidad |

Cada sistema se puede apagar por separado para comparar: `-SinNaturaleza`, `-SinPlantas`, `-SinFauna`, `-SinClima`. Para revisar: `-HistoriaHora=`, `-HistoriaClima=`, `historia.FaunaVer=1`, `historia.ClimaVer=1`.

## Rendimiento: antes y después

Mismas condiciones en las dos medidas: este PC (Ryzen 7 5800X, RTX 4060 8 GB), 1080p, mismo plan de energía de Windows ("Economizador"), mismos programas de fondo, mismo recorrido de 23 sitios (`Tools/medir_recorrido.py`, `Tools/recorrido.json`), 20 s de espera y 20 s de medida en cada sitio. Antes: 2026-12-09 04:26. Después: 2026-12-09 06:30, con hora fija y cielo despejado (`-HistoriaFijo -HistoriaClima=Despejado`), porque antes no había tiempo cambiante.

**Resultado: la media baja de 52 a 51 FPS (−2 %). El sitio que más pierde, `z_inicio`, pierde un 5 %.** El objetivo era no perder más de un 10 %. No se ha bajado la resolución ni la escala, no se usa generación de fotogramas y no se ha quitado contenido.

Memoria gráfica máxima (con Windows): antes 7534 MB, después 7670 MB.

| Sitio | FPS antes | FPS despues | Cambio | 1 % peor antes | 1 % peor despues | GPU ms antes | GPU ms despues | Llamadas antes | Llamadas despues | RAM GB antes | RAM GB despues |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 52 | 51 | -2 % | 18 | 17 | 18.5 | 18.9 | 1297 | 1589 | 19.3 | 20.5 |
| bosque_este | 49 | 47 | -3 % | 28 | 27 | 19.8 | 20.4 | 1451 | 2203 | 19.3 | 20.4 |
| bosque_muerto | 44 | 44 | -2 % | 20 | 20 | 21.7 | 22.1 | 1692 | 2142 | 18.5 | 20.4 |
| canon | 54 | 53 | -1 % | 25 | 26 | 17.8 | 18.1 | 1193 | 1536 | 18.6 | 20.4 |
| cerezos | 49 | 48 | -2 % | 23 | 22 | 19.7 | 20.1 | 1923 | 2549 | 18.7 | 19.4 |
| colgante | 42 | 41 | -2 % | 19 | 18 | 23.2 | 23.7 | 2060 | 2858 | 18.8 | 19.6 |
| cordillera | 73 | 72 | -1 % | 43 | 43 | 13.0 | 13.2 | 874 | 865 | 18.7 | 19.5 |
| desierto | 65 | 64 | -2 % | 52 | 52 | 14.5 | 14.8 | 843 | 1007 | 18.7 | 19.5 |
| glaciar | 70 | 69 | -1 % | 61 | 60 | 13.6 | 13.8 | 528 | 530 | 18.7 | 19.4 |
| islas | 41 | 40 | -2 % | 18 | 17 | 23.8 | 24.3 | 1674 | 2120 | 18.7 | 19.4 |
| jungla | 49 | 47 | -3 % | 23 | 22 | 19.7 | 20.4 | 1605 | 2599 | 18.5 | 19.4 |
| llanura_nevada | 65 | 65 | -1 % | 57 | 56 | 14.6 | 14.8 | 873 | 873 | 18.5 | 19.2 |
| llanura_oeste | 38 | 38 | -2 % | 19 | 18 | 25.2 | 25.8 | 1888 | 2390 | 18.5 | 19.2 |
| montana_oeste | 64 | 63 | -1 % | 28 | 29 | 14.9 | 15.2 | 888 | 930 | 18.5 | 19.2 |
| pantano | 53 | 53 | -1 % | 30 | 28 | 18.1 | 18.2 | 1416 | 1753 | 18.6 | 19.3 |
| pinar | 56 | 55 | -1 % | 18 | 18 | 16.9 | 17.1 | 909 | 990 | 18.6 | 19.2 |
| pradera_este | 42 | 42 | -2 % | 19 | 19 | 22.8 | 23.2 | 2183 | 2698 | 18.6 | 19.2 |
| sabana | 20 | 20 | -2 % | 13 | 9 | 48.3 | 48.9 | 2023 | 2592 | 18.6 | 20.5 |
| taiga | 53 | 53 | -1 % | 34 | 34 | 17.9 | 18.1 | 1369 | 1430 | 18.6 | 19.8 |
| volcanico | 70 | 69 | -1 % | 55 | 55 | 13.7 | 13.7 | 517 | 557 | 18.6 | 19.6 |
| z_inicio | 32 | 30 | -5 % | 26 | 24 | 30.9 | 32.4 | 2167 | 2633 | 18.6 | 19.7 |
| z_limite | 50 | 48 | -3 % | 29 | 27 | 19.2 | 19.9 | 1955 | 2738 | 18.8 | 20.0 |
| z_pagoda | 62 | 62 | -0 % | 55 | 54 | 15.4 | 15.5 | 1127 | 1123 | 18.6 | 19.6 |
| z_vuelo | 50 | 50 | -0 % | 20 | 31 | 19.0 | 19.4 | 1210 | 1222 | 18.8 | 19.9 |

"1 % peor" son los FPS del 1 % de fotogramas más lentos: mide los tirones. "Llamadas" son las órdenes de dibujo por fotograma.

### Optimizaciones aplicadas

- Las plantas se agrupan en trozos con copias instanciadas jerárquicas (cada trozo usa el nivel de detalle que toca por distancia) y desaparecen suavemente a su distancia propia.
- Las plantas pequeñas no dan sombra ni afectan a la luz indirecta. Solo dan sombra las grandes (palmeras, espinos, troncos, raíces).
- Modelos nuevos con niveles de detalle: como máximo 6000 triángulos de cerca, después 1800 y 500.
- El viento de las plantas solo se calcula de cerca (hasta 35 m), y sus sombras no se rehacen cada fotograma por el viento.
- **Vuelo y planeo**: si la cámara está más alta que la distancia a la que se ven las plantas, no se crean plantas nuevas debajo. En `z_vuelo` el tiempo de juego por fotograma bajó de 18 ms a 5 ms: de 44 a 50 FPS y el 1 % peor de 19 a 31.
- La fauna lejana se simula sin dibujarla ni animarla, y los animales cercanos se animan a menos ritmo cuanto más lejos están.

### Niveles de calidad

`Config/DefaultScalability.ini` enlaza los niveles de Unreal con lo nuevo: densidad de plantas 35 / 60 / 80 / 100 % (Baja / Media / Alta / Ultra), partículas 40 / 60 / 85 / 100 % y como máximo 16 / 24 / 32 / 40 animales. Probado en Baja y Ultra en `bosque_este`, `jungla` y `sabana`: en Baja hay unas 10 % menos llamadas de dibujo, pero en este PC los FPS casi no cambian, porque el límite está en la tarjeta gráfica por cosas que ya estaban antes (árboles, césped e iluminación), no por World Alive. Media y Alta no se han medido.

## Segunda revisión (fotos en el juego)

- Fotos a la altura del jugador en los 23 sitios, de día, de noche (23:00), al amanecer con niebla, nublado, con aguacero y con tormenta, más vistas desde el aire (`z_vuelo`).
- **Ciudades**: la ciudad de la pagoda (`z_pagoda`) y el pueblo del inicio (`z_inicio`) se ven igual que antes, sin plantas nuevas dentro. El resto de asentamientos (por ejemplo la aldea E5) no está en el recorrido de fotos: están protegidos en el mapa de naturaleza, pero no se han fotografiado uno a uno.
- Corregido en la revisión: las columnas de piedra de los rincones se veían como marcos oscuros (modelo abierto por detrás) y se cambiaron por rocas cerradas estiradas; los árboles ancianos no aparecían (se buscaban en la carpeta equivocada) y ahora se ven; las flores salían diminutas y el musgo como manchas; las plantas de Megascans salían sin recortar (usaban la transparencia equivocada); en la tormenta el sol seguía brillando y no nevaba en zonas frías; la nieve era casi invisible.
- No se han visto objetos flotando ni enterrados en las fotos. Cada planta y roca se apoya con un rayo vertical, se inclina según la pendiente y se hunde un poco.

## Aviso: un descuido corregido

Durante el trabajo, `naturaleza_plantas.py` modificó por error assets que ya existían: las texturas de transparencia de `fern_02` y `flower_empodium` y las 9 mallas de `shrub_01` (les quitó Nanite). Se restauraron las dos texturas desde Git y se volvió a activar Nanite en `shrub_01` con sus triángulos originales (comprobado). El script ahora solo toca los 15 modelos nuevos.

## Lo que queda pendiente o no se ha hecho

- **Pull request**: en este PC no está instalada la herramienta de GitHub (`gh`), así que no se ha abierto. La rama está subida; se puede abrir desde la web de GitHub (mensaje sugerido: `feat(world): implement living ecosystems with performance optimization`). No se ha juntado nada con `main`: eso lo decidís vosotros tras probarlo.
- **Sabana**: ya iba a 20 FPS antes de World Alive (la tarjeta gráfica tarda unos 48 ms por fotograma). Merece una revisión aparte de sus árboles y su césped.
- **Más animales** (conejos, osos, cabras, caballos): necesitan otros packs gratuitos de Fab y que el usuario inicie sesión en Fab. No se ha hecho.
- **El compañero (Eric)** necesita los packs gratuitos de Fab de `THIRD_PARTY_ASSETS.md` para ver todos los animales y las rocas de los rincones. Sin ellos el juego funciona igual, pero sin esas piezas.
- `SourceAssets/PolyHaven/pine_roots` (36 MB) no se usa y no se ha subido. Se puede borrar a mano.
- `Config/DefaultEngine.ini` tiene un bloque local con una clave de seguridad (AndroidFileServer) que no se ha subido a propósito.

## Recursos de terceros

Ver [`THIRD_PARTY_ASSETS.md`](THIRD_PARTY_ASSETS.md): modelos CC0 de Poly Haven, sonidos de dominio público del National Park Service y packs gratuitos de Fab (que no van en GitHub).
