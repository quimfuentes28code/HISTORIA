# Registro de assets externos

Todo asset que no hayamos creado nosotros debe estar aquí, con su fuente y su licencia.
Claude añade una fila cada vez que importa algo. `Tools/descargar_polyhaven.py --registrar` lo hace solo.

Licencias permitidas:
- **CC0** (Poly Haven, ambientCG, Kenney);
- **Fab Standard License** (Fab / Quixel, con la cuenta de Epic del equipo);
- **contenido generado con Meshy**, según sus condiciones de uso.

No se admiten assets sin licencia clara ni de fuentes dudosas.

| Fecha | Asset | Fuente | Licencia | Autor(es) | Archivo fuente | Carpeta en Unreal | Tamaño |
|---|---|---|---|---|---|---|---|
| 2026-12-02 | Flower Empodium | [Poly Haven](https://polyhaven.com/a/flower_empodium) | CC0 1.0 | Jenelle van Heerden, Rico Cilliers | `SourceAssets/PolyHaven/flower_empodium/flower_empodium_1k.fbx` | `/Game/Assets/PolyHaven/flower_empodium` | 1.1 MB |
| 2026-12-02 | Grass Medium 02 | [Poly Haven](https://polyhaven.com/a/grass_medium_02) | CC0 1.0 | Rico Cilliers | `SourceAssets/PolyHaven/grass_medium_02/grass_medium_02_1k.fbx` | `/Game/Assets/PolyHaven/grass_medium_02` | 1.2 MB |
| 2026-12-02 | Fern 02 | [Poly Haven](https://polyhaven.com/a/fern_02) | CC0 1.0 | Rob Tuytel, Rico Cilliers | `SourceAssets/PolyHaven/fern_02/fern_02_1k.fbx` | `/Game/Assets/PolyHaven/fern_02` | 1.7 MB |

## Pendientes de añadir (aprobados, todavía no están en el proyecto)

Lista aprobada el 2026-12-02. Cuando cada uno esté importado, se pasa a la tabla de arriba con su carpeta y su tamaño reales.
Se añaden desde Fab con la cuenta de Epic del usuario. **Antes de añadir, comprobad en la ficha que pone "Free".**

| Asset | Para qué | Fuente | Licencia | Carpeta prevista en Unreal | Notas |
|---|---|---|---|---|---|
| European Black Alder (22 árboles) | Bosques realistas | [Fab](https://www.fab.com/listings/9de7ce19-5813-42d2-a5f0-5e6447006f72) | Fab Standard License (Quixel Megascans, gratis) | `/Game/Assets/Fab/BlackAlder` | Solo Unreal. Listos para pintar con la herramienta Foliage |
| European Hornbeam | Variedad de árboles | [Fab](https://www.fab.com/listings/c6f917b6-ffcb-4b86-9d9f-5274ba7f6a8e) | Fab Standard License (Quixel Megascans, gratis) | `/Game/Assets/Fab/Hornbeam` | Solo Unreal |
| European Beech | Variedad de árboles | [Fab](https://www.fab.com/listings/d11cc01d-9422-41b7-950f-416c9ce79caf) | Fab Standard License (Quixel Megascans, gratis) | `/Game/Assets/Fab/Beech` | Solo Unreal |
| Rocas, acantilados y suelos de Megascans (selección) | Relieve, caminos y suelo realista | [Quixel en Fab](https://www.fab.com/sellers/Quixel) | Fab Standard License (Quixel Megascans, gratis) | `/Game/Assets/Fab/Megascans/<nombre>` | Elegir pocos y buenos: 3-4 rocas, 1-2 acantilados, 3-4 texturas de suelo (hierba, tierra, roca, arena). Calidad "Medium" (2K) |
| 20 Heightmaps 4K + Auto-landscape materials | Terreno de las zonas de **roca y desierto** únicamente | [Fab](https://www.fab.com/listings/2b1c66b2-1f60-4a14-b1da-af08daa72177) | Fab Standard License | `/Game/Assets/Fab/Heightmaps` | No se aplica a todo el mapa: solo a la región desierto/roca cuando exista el Landscape grande |
| [Free] Dynamic Sky & Light Manager | Cielo e iluminación con ciclo de día y noche | [Fab](https://www.fab.com/listings/83f525a4-4220-4e15-9382-0b45ddab9947) | Fab Standard License (el autor indica uso comercial permitido) | `/Game/Assets/Fab/DynamicSky` | Comprobar que funciona en UE 5.8. Si no, ciclo de día y noche propio en C++ con el cielo de Unreal |

Más adelante (no aprobados todavía): edificios, agua y estilo cartoon (Stylized Forest Sample).
