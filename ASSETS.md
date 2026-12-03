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
| 2026-12-02 | European Black Alder (22 árboles, viento SimpleWind y PivotPainter) | [Fab](https://www.fab.com/listings/9de7ce19-5813-42d2-a5f0-5e6447006f72) | Fab Standard License (Quixel Megascans, gratis) | Quixel | — (añadido desde Fab) | `/Game/Assets/Fab/BlackAlder` | **8.075 MB** (281 archivos; ~7.700 MB son texturas de 8K) |
| 2026-12-02 | European Hornbeam (Megaplant) | [Fab](https://www.fab.com/listings/c6f917b6-ffcb-4b86-9d9f-5274ba7f6a8e) | Fab Standard License (Quixel Megascans, gratis) | Quixel | — (añadido desde Fab) | `/Game/Megaplant_Library/Tree_Hornbeam` (no se mueve, ver nota) | 423 MB (47 archivos) |
| 2026-12-02 | MS Presets (materiales comunes de Megascans) | Fab (viene con cualquier asset de Quixel) | Fab Standard License | Quixel | — | `/Game/MSPresets` (no se mueve: Fab lo busca ahí) | 11,5 MB |
| 2026-12-03 | Maniquí Quinn y Manny con animaciones sin armas (quieto, andar, correr, saltar, caer) | Plantilla Third Person de Unreal Engine 5.8 (`Templates/TemplateResources/High/Characters`) | Contenido de Epic incluido con Unreal Engine (EULA de Unreal Engine) | Epic Games | — (copiado de la instalación de UE 5.8) | `/Game/Characters/Mannequins` | 98 MB |
| 2026-12-03 | Avatar "el creador MK" | Creado por el equipo con VRoid Studio 2.17 | Propio. Los metadatos del VRM dicen "pixiv VRoid Project", uso personal y sin modificar: hay que volver a exportarlo con nuestro nombre y uso comercial antes de publicar | Equipo HISTORIA | `SourceAssets/VRoid/el_creador_mk/el_creador_mk.vrm` | `/Game/Personajes/ElCreadorMK` | 16 MB (.vrm) + 25 MB |
| 2026-12-03 | Plugin VRM4U (importador de VRM) v1.2026.11.10 | [GitHub ruyo/VRM4U](https://github.com/ruyo/VRM4U/releases/tag/v1.2026.11.10) | MIT | Haruyoshi Yamamoto (ruyo) | `VRM4U_5_8_20261110.zip` | `Plugins/VRM4U` | 169 MB sin compilados |

Notas sobre Fab:
- Los árboles **Megaplant** (Hornbeam, Beech…) van en `/Game/Megaplant_Library` y **no se mueven**: sus archivos se referencian entre especies por ruta y, movidos, Unreal no los puede guardar.
- Los assets de Fab **no se suben a GitHub** (Black Alder: 8 GB). Cada persona los añade **una vez** en su PC desde Fab. La lista de los que hacen falta está en `Tools/assets_fab.json`, y el aviso de inicio de sesión dice si falta alguno.
- Al elegir assets nuevos en Fab, mejor calidad **"Medium" (2K)** si se ofrece: ocupa mucho menos en disco.

## Pendientes de añadir (aprobados, todavía no están en el proyecto)

Lista aprobada el 2026-12-02. Cuando cada uno esté importado, se pasa a la tabla de arriba con su carpeta y su tamaño reales.
Se añaden desde Fab con la cuenta de Epic del usuario. **Antes de añadir, comprobad en la ficha que pone "Free".**

| Asset | Para qué | Fuente | Licencia | Carpeta prevista en Unreal | Notas |
|---|---|---|---|---|---|
| European Beech | Variedad de árboles. **El Hornbeam lo necesita** (usa una textura de la carpeta del Beech) | [Fab](https://www.fab.com/listings/d11cc01d-9422-41b7-950f-416c9ce79caf) | Fab Standard License (Quixel Megascans, gratis) | `/Game/Megaplant_Library/Tree_European_Beech` (donde lo deja Fab) | Solo Unreal |
| Rocas, acantilados y suelos de Megascans (selección) | Relieve, caminos y suelo realista | [Quixel en Fab](https://www.fab.com/sellers/Quixel) | Fab Standard License (Quixel Megascans, gratis) | `/Game/Assets/Fab/Megascans/<nombre>` | Elegir pocos y buenos: 3-4 rocas, 1-2 acantilados, 3-4 texturas de suelo (hierba, tierra, roca, arena). Calidad "Medium" (2K) |
| 20 Heightmaps 4K + Auto-landscape materials | Terreno de las zonas de **roca y desierto** únicamente | [Fab](https://www.fab.com/listings/2b1c66b2-1f60-4a14-b1da-af08daa72177) | Fab Standard License | `/Game/Assets/Fab/Heightmaps` | No se aplica a todo el mapa: solo a la región desierto/roca cuando exista el Landscape grande |
| [Free] Dynamic Sky & Light Manager | Cielo e iluminación con ciclo de día y noche | [Fab](https://www.fab.com/listings/83f525a4-4220-4e15-9382-0b45ddab9947) | Fab Standard License (el autor indica uso comercial permitido) | `/Game/Assets/Fab/DynamicSky` | Comprobar que funciona en UE 5.8. Si no, ciclo de día y noche propio en C++ con el cielo de Unreal |

Más adelante (no aprobados todavía): edificios, agua y estilo cartoon (Stylized Forest Sample).
