# Recursos de terceros — World Alive

Todos los recursos de World Alive son **gratuitos** (0 €). No hay pruebas de pago, suscripciones ni recursos con restricciones "NoAI" que impidan este uso.
El registro completo de todo el proyecto, con fecha, archivo fuente y tamaño, está en [`ASSETS.md`](ASSETS.md). Los packs de Fab están en [`Tools/assets_fab.json`](Tools/assets_fab.json).

## Van en GitHub

| Recurso | Cantidad | Fuente | Licencia | Autor | Dónde |
|---|---|---|---|---|---|
| Plantas, raíces, tocones y musgo (anthurium, calathea, iceplant, ramas secas, gazania, stinkkruid, heliophila, ortiga, vinca, acedera, tocón, raíces, corteza, musgo, suculenta) | 15 modelos | [Poly Haven](https://polyhaven.com/models) | CC0 1.0 (dominio público) | Rob Tuytel, Rico Cilliers, James Ray Cock, Jenelle van Heerden, Greg Zaal, Amal Kumar | `SourceAssets/PolyHaven/<id>/`, `/Game/Assets/PolyHaven/<id>` |
| Sonidos de ambiente y de animales (pradera, bosque, amanecer, humedal, montaña, viento, arroyo, grillos, ranas, búho, lobo, ciervo, zorro, cuervo, águila, aves…) | 31 grabaciones (recortadas en varios archivos) | [National Park Service (EE. UU.)](https://www.nps.gov) | Dominio público (obra del Gobierno de EE. UU.) | National Park Service | `SourceAssets/Sonidos/Naturaleza/` (enlaces en `fuente.json`), `/Game/Naturaleza/Sonidos` |
| Sonidos generados por script (mar, lluvia, lluvia fuerte, vendaval, hojas, pisadas, aleteo) | el resto de los 95 archivos de sonido | Propios: `Tools/descargar_sonidos.py` | Propios del proyecto | HISTORIA | igual que arriba |
| Materiales, mallas de insectos, partículas, cielo nocturno, huellas | — | Propios: `Scripts/Python/naturaleza_*.py` | Propios del proyecto | HISTORIA | `/Game/Naturaleza/` |

Atribución recomendada en los créditos del juego: "Sonidos: National Park Service. Modelos de plantas: Poly Haven (CC0)".

## No van en GitHub (cada PC los añade una vez desde Fab, gratis)

Licencia de todos: **Fab Standard License** (permite usarlos en juegos; no permite redistribuir los archivos sueltos, por eso no se suben).

| Pack | Para qué lo usa World Alive | Autor | Enlace | ¿Imprescindible? |
|---|---|---|---|---|
| Animal Variety Pack | Ciervos, lobos, zorros, aves (fauna salvaje) | PROTOFACTOR INC | [Fab](https://www.fab.com/listings/2dd7964c-a601-4264-a53d-465dcae1644c) | No: sin él, esas especies no aparecen y el juego avisa en el registro |
| African Animals Pack | Cebras, leonas y otros animales de la sabana | PROTOFACTOR INC | [Fab](https://www.fab.com/listings/9d73ed2e-7917-4afe-9f89-e68420e6b1b7) | No (igual que arriba) |
| Arapaima Gigas | Peces grandes de ríos y lagos | AndryV | [Fab](https://www.fab.com/listings/48c33417-d251-4eab-8881-571e63e96b81) | No |
| Dark Ruins Megascans Sample | Rocas grandes de los rincones naturales (`/Game/Megascans/3D_Assets`) | Quixel Megascans | [Fab](https://www.fab.com/listings/836ed2f8-e2d6-49be-98d3-59d104bd351e) | No: sin él, los rincones salen sin esas rocas |
| Megaplant (árboles con esqueleto) | Árboles ancianos de los rincones naturales | Quixel Megascans | ver `Tools/assets_fab.json` | Ya lo eran para el Gran Continente |
| Wild Grass y Grass Clumps (Megascans) | Hierbas y matas del suelo | Quixel Megascans | ver `Tools/assets_fab.json` | Ya lo eran para el Gran Continente |

No se ha comprado nada ni se ha iniciado ninguna prueba gratuita. Meshy no se ha usado.
