# Packs gratis de Fab para el mapa, por biomas

Revisado el **7 de diciembre de 2026** en la ficha de cada pack en fab.com: todos salían a **0 €** ese día.
**Ya añadidos en el PC de Quim** (7 de diciembre, los 48). En el otro PC los instala su Claude al actualizar el juego (skill `instalar-addons`): no van en GitHub.

- FANTASTIC - Village Pack, Stylized Eastern Village, Stylized Egypt, Animal Variety Pack, Toy Maker's Workshop, Modular Rural Cabins;
- Stylized Japanese Street, African Animals Pack, Stylized Farm House Kitbash, Medieval Farm Barn, Viking Village, POLY - Medieval Camp;
- Stylized Fantasy Provencal, Wild West Town, Old West VOL. 6 - Town and Industrial, Quadruped Fantasy Creatures, Dragon for Boss Monster: PBR, Wizard for Battle: PBR;
- FREE Animal Enclosures Pack, FREE Farm Paths and Stone Walls Kit, Low Poly Cow, German Shepherd 3D Dog, Arapaima Gigas, Egypt Statues (muestra);
- Fantasy Desert Ruins (muestra), Dark Fantasy Gothic (muestra), EnchantedPotionRoom Free, Medieval Blacksmith Set, Old Mine, Soul: Cave;
- [18] Free Spells Niagara, EDO_CITIZEN_X, Megaplants: Giant Bamboo, Megaplants: Common Bulrush, Desert Castle, Medieval Log Cabins;
- los dos faros: Lighthouse (DylanHayes) y Lighthouse #SketchfabWeeklyChallenge;
- ElderBoom Hollow, Faymere River Village, Medieval Banquet, Bazaar, Goddess Temple, Dark Ruins, Factory Environment Collection, Modular Fantasy Castle, Smuggler's Cove, Yun Seon-do Garden.

Ya se usan en el mapa Stylized Eastern Village (Ciudad de la pagoda) y Modular Rural Cabins (granjas). Los demás están sin probar. Los que no son para Unreal 5.8 hay que mirarlos antes de usarlos.

**Proyectos completos**: Stylized Japanese Street, FREE Farm Paths, Factory Environment Collection, Goddess Temple, Dark Ruins,
Faymere River Village y ElderBoom Hollow no tienen "Add to project". Se crean como proyecto desde el Epic Games Launcher
y después Claude mueve su contenido a HISTORIA, en las mismas carpetas. Mientras se instalan ocupan el doble.

Notas para Claude al repetirlo en otro PC:
- Goddess Temple y Dark Ruins traen 4 texturas de velas con la misma ruta y distinto contenido. Mueve primero Goddess Temple,
  renombra las suyas en Unreal a `T_CandlesGoddess_01_N`, `_01_R`, `_02_N` y `_02_R`, guarda también `MI_Candles_01` y `MI_Candles_02`, y después mueve Dark Ruins.
- No copies `Content/Splash/Splash.png` ni `EdSplash.png` de Dark Ruins: cambiarían la portada de arranque de HISTORIA.
- Los sonidos de la fábrica caen en `Content/Audio`, que también es la carpeta de nuestros sonidos. Git ignora solo los de la fábrica, uno a uno.
- No guardes trabajo propio en `Content/Materials`, `Meshes`, `Textures`, `Maps`, `Blueprints` ni `FX`: son de los packs y Git los ignora.

## Por cuáles empezar

1. [FANTASTIC - Village Pack](https://www.fab.com/listings/52529a12-e88e-41a0-8834-b87306f20c24): sirve para tres lugares (más de 400 piezas).
2. [Stylized Japanese Street](https://www.fab.com/listings/8c77296d-9bd5-4c15-b4b5-402a89a81352) y [Stylized Eastern Village](https://www.fab.com/listings/9841fee2-683f-4e68-adb8-bafec270a251): la Ciudad de la pagoda.
3. [Stylized Egypt](https://www.fab.com/listings/c935ca3e-dbb1-4b7d-a080-65de129c60bd): el sur.
4. [Animal Variety Pack](https://www.fab.com/listings/2dd7964c-a601-4264-a53d-465dcae1644c): los animales.

Son los que mejor pegan con un mundo anime y, menos el de animales, dicen ser compatibles con Unreal 5.8.

**Con prisa:** [Toy Maker's Workshop Environment](https://www.fab.com/listings/c8189b81-15f5-466a-b70d-e0958b0f6209) cuesta 36,95 € y está gratis solo hasta el 15 de diciembre de 2026. No es imprescindible, pero si lo
añadís a vuestra biblioteca antes, os lo quedáis.

## Cómo añadir uno

1. Abre el enlace e inicia sesión con tu cuenta de Epic.
2. Pulsa **Añadir a Mi biblioteca**. Comprueba que pone **Gratis** y elige la licencia **Personal**.
3. En Unreal, abre la ventana de Fab, busca el pack en "My Library" y pulsa **Add to project**.
4. Dime cuál has añadido. Yo lo ordeno, lo registro en `ASSETS.md` y lo coloco en el mapa.

Añadid pocos cada vez: ocupan mucho disco y la tarjeta gráfica (8 GB) ya va bastante llena.

## Norte: nieve, cordillera y volcanes

| Lugar | Packs | Para qué |
|---|---|---|
| **Fortaleza de los caballeros** | [Modular Fantasy Castle](https://www.fab.com/listings/6c8fd8d8-9295-4844-8466-0a9096e8872c)<br>[Medieval Banquet](https://www.fab.com/listings/d422ac6c-ce50-4273-8d4a-2ac594a3a2b2) | Murallas, torres y puertas por piezas. El banquete es para el salón. |
| **Aldea élfica de las runas** | [FANTASTIC - Village Pack](https://www.fab.com/listings/52529a12-e88e-41a0-8834-b87306f20c24)<br>[[18] Free Spells Niagara](https://www.fab.com/listings/967b7892-d46c-4d75-8121-33418a6899ce)<br>[Wizard for Battle](https://www.fab.com/listings/a42813d8-92bd-4ee4-a3de-fd12f568ded2) | Casas de fantasía entre los abetos, con runas y hechizos que brillan. No hay ninguna aldea élfica gratis que valga. |
| **Campamento nómada del hielo** | [POLY - Medieval Camp](https://www.fab.com/listings/436d467a-6955-4aac-be0d-a05c99966ea2) | Tiendas y hogueras. No hay iglús gratis buenos: los puedo modelar yo. |
| **Forja del volcán** | [Medieval Blacksmith Set](https://www.fab.com/listings/4962b847-825e-4be8-8ab4-f61e9f88ac57)<br>[Old Mine](https://www.fab.com/listings/dc4dc139-f3a3-4375-875f-d1831506953e)<br>[Factory Environment Collection](https://www.fab.com/listings/2ee66462-8c2b-4303-892c-83f7fc0d9b3e) | Yunques y fragua, túneles de mina y naves de fábrica. La fábrica es moderna (camiones): solo sirven vigas, pasarelas y tuberías. |
| **Refugio de viajeros y perros** | [Medieval Log Cabins](https://www.fab.com/listings/3c94b681-6cdb-4fd7-9366-4731c46ed1bd)<br>[German Shepherd 3D Dog](https://www.fab.com/listings/5ffcabde-3356-4d75-b98e-580825f15e47) | Cuatro cabañas de troncos con interior y un perro. |
| **Coto de caza** | [Quadruped Fantasy Creatures](https://www.fab.com/listings/52d686b6-1180-4f26-901f-ce3c69a14767)<br>[Animal Variety Pack](https://www.fab.com/listings/2dd7964c-a601-4264-a53d-465dcae1644c) | Bestias de cuatro patas y animales salvajes. |
| **Cueva helada** | [Soul: Cave](https://www.fab.com/listings/75f42402-40bb-4a1b-b557-18e2c9604273) | Paredes y rocas de cueva, a las que pondría material de hielo. |

## Oeste: jungla, pantano y montaña

| Lugar | Packs | Para qué |
|---|---|---|
| **Ciudad de las brujas** | [Dark Fantasy Gothic (muestra)](https://www.fab.com/listings/338af1ae-80da-4d94-b3ef-38368e287678)<br>[EnchantedPotionRoom Free](https://www.fab.com/listings/6bee477a-f8a8-42d5-b987-c6937305ab58)<br>[Dark Ruins Megascans Sample](https://www.fab.com/listings/836ed2f8-e2d6-49be-98d3-59d104bd351e) | Un edificio gótico, una sala de pociones y ruinas oscuras. |
| **Ciudad colgante de los árboles** | [Modular Rural Cabins](https://www.fab.com/listings/508fe84a-4976-4cfe-9a40-c2b9533da601)<br>[FANTASTIC - Village Pack](https://www.fab.com/listings/52529a12-e88e-41a0-8834-b87306f20c24) | Cabañas de madera para subir a los árboles. **No hay gratis** árboles gigantes con casas ni puentes colgantes: los árboles gigantes ya los tenemos, y las plataformas y los puentes de cuerda los haría yo. |
| **Aldea de los cazadores de dragones** | [Viking Village](https://www.fab.com/listings/5b4988ac-d86c-482b-91bb-39a093412851)<br>[Dragon for Boss Monster](https://www.fab.com/listings/6c4bd321-0263-44fe-a3d9-82599eeee12c) | Aldea vikinga y un dragón animado. |
| **Aldea del pantano** | [Modular Rural Cabins](https://www.fab.com/listings/508fe84a-4976-4cfe-9a40-c2b9533da601)<br>[Megaplants: Common Bulrush](https://www.fab.com/listings/764be2a2-72e0-4fb8-8108-532a4a3dc046) | Cabañas sobre pilotes (los pilotes los pongo yo) y juncos. |
| **Templo de la selva** | [Goddess Temple Megascans Sample](https://www.fab.com/listings/471eaad7-3c05-45bd-ac37-02dddb17780f) | Templo de piedra. Iría cubierto de vegetación. |
| **Granja y posada del lago** | [Stylized Farm House Kitbash](https://www.fab.com/listings/81c9e5de-57e7-4b11-b96b-48941fa35f1e)<br>[Medieval Farm Barn (molino y silo)](https://www.fab.com/listings/3d4cf892-0971-49a8-b910-20b08e080816)<br>[FREE Animal Enclosures Pack](https://www.fab.com/listings/3380ef1b-0b55-41b4-adf5-59c771e82d90)<br>[Low Poly Cow (animada)](https://www.fab.com/listings/01a64d14-45b2-461c-ad7e-f35f8199406c) | Casa de campo por piezas, granero con molino, corrales y vacas. |

## Sur: desierto, sabana y cañón

| Lugar | Packs | Para qué |
|---|---|---|
| **Gran pirámide** | [Stylized Egypt](https://www.fab.com/listings/c935ca3e-dbb1-4b7d-a080-65de129c60bd)<br>[Egypt Statues (muestra)](https://www.fab.com/listings/9f45bb98-5b6a-4013-9a3f-6d69ab3e0f81) | Templo, columnas y estatuas. La pirámide, a tamaño gigante, la construyo yo como el puente. |
| **Ciudad del oasis** | [Desert Castle](https://www.fab.com/listings/178c1ed7-b5e8-4768-8a86-da3af516778b)<br>[Bazaar](https://www.fab.com/listings/ccde8d34-48fc-4876-b1cd-1658af34ffbb) | Murallas y torres de fortaleza del desierto, con puestos de mercado. |
| **Poblado del cañón** | [Wild West Town](https://www.fab.com/listings/25d8d2df-3c68-4642-adc9-53169e12ad12)<br>[Old West VOL. 6 - Town and Industrial](https://www.fab.com/listings/cde1beac-3971-47ce-86d2-73d6dc9b042d) | Pueblo del oeste con saloon y tienda. |
| **Fuerte de la sabana** | [Desert Castle](https://www.fab.com/listings/178c1ed7-b5e8-4768-8a86-da3af516778b)<br>[African Animals Pack](https://www.fab.com/listings/9d73ed2e-7917-4afe-9f89-e68420e6b1b7) | Murallas del fuerte. Fuera, los animales africanos (entre ellos cocodrilo, elefante, hipopótamo, león, rinoceronte y cebra). |
| **Barrio portuario del sur** | [Stylized Fantasy Provencal](https://www.fab.com/listings/ced19ea1-31ed-437f-ae64-2b6b1561fede)<br>[Smuggler's Cove Asset Pack](https://www.fab.com/listings/a0935013-5959-47c2-97d9-75478ded0e6b) | Casas de estilo provenzal y piezas de una cala de contrabandistas del siglo XVII. |
| **Embarcadero del desierto** | [Fantasy Desert Ruins (muestra)](https://www.fab.com/listings/e1224238-fca3-42fd-b6e8-8b88ec47bcaa)<br>[Smuggler's Cove Asset Pack](https://www.fab.com/listings/a0935013-5959-47c2-97d9-75478ded0e6b) | Ruinas en la arena. El muelle lo hago yo si el pack no lo trae. |

## Este: cerezos, bosque y costa

| Lugar | Packs | Para qué |
|---|---|---|
| **Ciudad de la pagoda** | [Stylized Japanese Street](https://www.fab.com/listings/8c77296d-9bd5-4c15-b4b5-402a89a81352)<br>[Stylized Eastern Village](https://www.fab.com/listings/9841fee2-683f-4e68-adb8-bafec270a251)<br>[EDO_CITIZEN_X](https://www.fab.com/listings/fc0f38e7-3b6e-4b77-8ce9-fa53a076e7c7)<br>[Megaplants: Giant Bamboo](https://www.fab.com/listings/73f94dc9-9642-4c44-9f8e-c37eebe3205c) | Casas japonesas tradicionales (machiya), aldea oriental, un vecino de la época samurái y bambú gigante. No hay una gran pagoda japonesa gratis en formato Unreal: la construyo yo con piezas de estos packs. |
| **Aldea de la garganta de la cascada** | [Stylized Eastern Village](https://www.fab.com/listings/9841fee2-683f-4e68-adb8-bafec270a251)<br>[Yun Seon-do Garden: Seyeonjeong](https://www.fab.com/listings/1b218798-b574-4353-82a7-0ae8bc253ff9) | Aldea oriental pequeña y un pabellón junto al agua. |
| **Ciudad gemela norte** | [ElderBoom Hollow (aldea medieval)](https://www.fab.com/listings/e12de9d5-be28-40df-a387-42ae6f84e05c)<br>[Medieval Banquet](https://www.fab.com/listings/d422ac6c-ce50-4273-8d4a-2ac594a3a2b2) | Ciudad medieval. El puente ya está hecho. |
| **Ciudad gemela sur** | [Faymere River Village](https://www.fab.com/listings/6e579cff-a28f-499b-a0ad-30649d40774a) | Del mismo autor que la norte, pero distinta: son hermanas separadas. |
| **Aldea agrícola y ganadera del bosque (E5)** | [Medieval Village Megascans Sample (realista)](https://www.fab.com/listings/2e11a225-a6ea-4781-a3e1-fe975b461894)<br>[Medieval Farm Barn (molino y silo)](https://www.fab.com/listings/3d4cf892-0971-49a8-b910-20b08e080816)<br>[FREE Animal Enclosures Pack](https://www.fab.com/listings/3380ef1b-0b55-41b4-adf5-59c771e82d90)<br>[FREE Farm Paths and Stone Walls Kit](https://www.fab.com/listings/ccd7c525-fa69-4585-8799-74e6f4785c87)<br>[Training Yard Pack](https://www.fab.com/listings/6a383a88-5acd-4ffa-b92e-790307fc4dd3)<br>[Medieval Burlap Sack Pack](https://www.fab.com/listings/9cbc5e08-eb36-4c0c-b96c-90b03e46a73a)<br>[Medieval Wooden Pottery Props Pack](https://www.fab.com/listings/072f3d98-e7aa-4aaf-a206-bb7b0802150a) | Elegidos por Eric (10-12-2026), todos realistas como el bosque: casas y objetos de aldea, granero y molino, corrales, caminos y muros, picadero, sacos y cacharros. Cerdos: Animal Variety Pack. Faltan vacas, ovejas, caballos y gallinas realistas gratis. |
| **Campamento del bosque** | [POLY - Medieval Camp](https://www.fab.com/listings/436d467a-6955-4aac-be0d-a05c99966ea2) | Tiendas, hoguera y cajas. |
| **Faro de la bahía** | [Lighthouse (DylanHayes, animado)](https://www.fab.com/listings/42454f1c-67a2-4460-bd41-741aeb6ecf3f)<br>[Lighthouse #SketchfabWeeklyChallenge](https://www.fab.com/listings/d5d8f718-b714-47c4-b56d-3f5c249b9032) | Modelos pequeños y sencillos. Para un faro **inmenso** recomiendo que lo construya yo en piedra, a juego con el puente, con luz que gira. |
| **Casa de la pradera** | [Stylized Farm House Kitbash](https://www.fab.com/listings/81c9e5de-57e7-4b11-b96b-48941fa35f1e) | Una sola casa con huerto. |
| **Animales por la laguna** | [Animal Variety Pack](https://www.fab.com/listings/2dd7964c-a601-4264-a53d-465dcae1644c)<br>[Arapaima Gigas (pez animado)](https://www.fab.com/listings/48c33417-d251-4eab-8881-571e63e96b81)<br>[African Animals Pack](https://www.fab.com/listings/9d73ed2e-7917-4afe-9f89-e68420e6b1b7) | Animales animados. Que paseen, huyan y beban solos lo programo yo en C++. |

Las **Islas Cardinales** (centro) van en un mapa aparte, así que no tienen packs todavía.

## Licencia y versión de cada pack

- **Estándar**: la licencia normal de Fab. La "Personal" es para quien ingresa poco dinero al año (el límite está en las
  condiciones de Fab). Donde pone "solo la personal", la versión profesional es de pago.
- **CC-BY**: gratis también para vender el juego, pero hay que **nombrar al autor en los créditos**.
  Aceptada el 7 de diciembre: los autores se apuntan en [CREDITOS.md](../CREDITOS.md).
- **Versión**: "5.8 ✔" es que el autor dice que funciona con nuestro Unreal. En los demás hay que elegir la versión más
  alta al añadirlos. Suelen funcionar, pero no está probado.
- Muchos autores prohíben usar sus modelos para alimentar IA generativa. No los subáis a Meshy ni a programas parecidos.

| Pack | Licencia | Versión de Unreal |
|---|---|---|
| [[18] Free Spells Niagara](https://www.fab.com/listings/967b7892-d46c-4d75-8121-33418a6899ce) | Estándar (solo la personal) | 5.8 ✔ |
| [African Animals Pack](https://www.fab.com/listings/9d73ed2e-7917-4afe-9f89-e68420e6b1b7) | Estándar | hasta 5.5 |
| [Animal Variety Pack](https://www.fab.com/listings/2dd7964c-a601-4264-a53d-465dcae1644c) | Estándar | hasta 5.5 |
| [Arapaima Gigas (pez animado)](https://www.fab.com/listings/48c33417-d251-4eab-8881-571e63e96b81) | Estándar | 5.8 ✔ |
| [Bazaar](https://www.fab.com/listings/ccde8d34-48fc-4876-b1cd-1658af34ffbb) | Estándar | 5.8 ✔ |
| [Dark Fantasy Gothic (muestra)](https://www.fab.com/listings/338af1ae-80da-4d94-b3ef-38368e287678) | Estándar | hasta 5.7 |
| [Dark Ruins Megascans Sample](https://www.fab.com/listings/836ed2f8-e2d6-49be-98d3-59d104bd351e) | Estándar | 5.8 ✔ |
| [Desert Castle](https://www.fab.com/listings/178c1ed7-b5e8-4768-8a86-da3af516778b) | CC-BY | 5.5 |
| [Dragon for Boss Monster](https://www.fab.com/listings/6c4bd321-0263-44fe-a3d9-82599eeee12c) | Estándar | 5.8 ✔ |
| [EDO_CITIZEN_X](https://www.fab.com/listings/fc0f38e7-3b6e-4b77-8ce9-fa53a076e7c7) | Estándar | 5.8 ✔ |
| [Egypt Statues (muestra)](https://www.fab.com/listings/9f45bb98-5b6a-4013-9a3f-6d69ab3e0f81) | Estándar | 5.8 ✔ |
| [ElderBoom Hollow (aldea medieval)](https://www.fab.com/listings/e12de9d5-be28-40df-a387-42ae6f84e05c) | Estándar | hasta 5.7 |
| [EnchantedPotionRoom Free](https://www.fab.com/listings/6bee477a-f8a8-42d5-b987-c6937305ab58) | Estándar | hasta 5.5 |
| [Factory Environment Collection](https://www.fab.com/listings/2ee66462-8c2b-4303-892c-83f7fc0d9b3e) | Estándar | hasta 5.5 |
| [FANTASTIC - Village Pack](https://www.fab.com/listings/52529a12-e88e-41a0-8834-b87306f20c24) | Estándar | 5.8 ✔ |
| [Fantasy Desert Ruins (muestra)](https://www.fab.com/listings/e1224238-fca3-42fd-b6e8-8b88ec47bcaa) | Estándar | 5.8 ✔ |
| [Faymere River Village](https://www.fab.com/listings/6e579cff-a28f-499b-a0ad-30649d40774a) | Estándar | hasta 5.7 |
| [FREE Animal Enclosures Pack](https://www.fab.com/listings/3380ef1b-0b55-41b4-adf5-59c771e82d90) | Estándar | 5.8 ✔ |
| [FREE Farm Paths and Stone Walls Kit](https://www.fab.com/listings/ccd7c525-fa69-4585-8799-74e6f4785c87) | Estándar | 5.8 ✔ |
| [German Shepherd 3D Dog](https://www.fab.com/listings/5ffcabde-3356-4d75-b98e-580825f15e47) | Estándar | 5.7 |
| [Goddess Temple Megascans Sample](https://www.fab.com/listings/471eaad7-3c05-45bd-ac37-02dddb17780f) | Estándar | 5.8 ✔ |
| [Lighthouse #SketchfabWeeklyChallenge](https://www.fab.com/listings/d5d8f718-b714-47c4-b56d-3f5c249b9032) | CC-BY | modelo FBX |
| [Lighthouse (DylanHayes, animado)](https://www.fab.com/listings/42454f1c-67a2-4460-bd41-741aeb6ecf3f) | CC-BY | modelo FBX |
| [Low Poly Cow (animada)](https://www.fab.com/listings/01a64d14-45b2-461c-ad7e-f35f8199406c) | Estándar | 5.7 |
| [Medieval Banquet](https://www.fab.com/listings/d422ac6c-ce50-4273-8d4a-2ac594a3a2b2) | Estándar | 5.8 ✔ |
| [Medieval Blacksmith Set](https://www.fab.com/listings/4962b847-825e-4be8-8ab4-f61e9f88ac57) | Estándar | 5.8 ✔ |
| [Medieval Farm Barn (molino y silo)](https://www.fab.com/listings/3d4cf892-0971-49a8-b910-20b08e080816) | Estándar (solo la personal) | hasta 5.4 |
| [Medieval Log Cabins](https://www.fab.com/listings/3c94b681-6cdb-4fd7-9366-4731c46ed1bd) | CC-BY | hasta 5.7 |
| [Megaplants: Common Bulrush](https://www.fab.com/listings/764be2a2-72e0-4fb8-8108-532a4a3dc046) | Estándar | 5.8 ✔ |
| [Megaplants: Giant Bamboo](https://www.fab.com/listings/73f94dc9-9642-4c44-9f8e-c37eebe3205c) | Estándar | 5.8 ✔ |
| [Modular Fantasy Castle](https://www.fab.com/listings/6c8fd8d8-9295-4844-8466-0a9096e8872c) | CC-BY | hasta 5.4 |
| [Modular Rural Cabins](https://www.fab.com/listings/508fe84a-4976-4cfe-9a40-c2b9533da601) | Estándar | 5.8 ✔ |
| [Old Mine](https://www.fab.com/listings/dc4dc139-f3a3-4375-875f-d1831506953e) | Estándar | 5.8 ✔ |
| [Old West VOL. 6 - Town and Industrial](https://www.fab.com/listings/cde1beac-3971-47ce-86d2-73d6dc9b042d) | Estándar | 5.8 ✔ |
| [POLY - Medieval Camp](https://www.fab.com/listings/436d467a-6955-4aac-be0d-a05c99966ea2) | Estándar | hasta 5.6 |
| [Quadruped Fantasy Creatures](https://www.fab.com/listings/52d686b6-1180-4f26-901f-ce3c69a14767) | Estándar | hasta 5.5 |
| [Smuggler's Cove Asset Pack](https://www.fab.com/listings/a0935013-5959-47c2-97d9-75478ded0e6b) | CC-BY | hasta 5.5 |
| [Soul: Cave](https://www.fab.com/listings/75f42402-40bb-4a1b-b557-18e2c9604273) | Estándar | 5.8 ✔ |
| [Stylized Eastern Village](https://www.fab.com/listings/9841fee2-683f-4e68-adb8-bafec270a251) | Estándar | 5.8 ✔ |
| [Stylized Egypt](https://www.fab.com/listings/c935ca3e-dbb1-4b7d-a080-65de129c60bd) | Estándar | 5.8 ✔ |
| [Stylized Fantasy Provencal](https://www.fab.com/listings/ced19ea1-31ed-437f-ae64-2b6b1561fede) | Estándar | 5.8 ✔ |
| [Stylized Farm House Kitbash](https://www.fab.com/listings/81c9e5de-57e7-4b11-b96b-48941fa35f1e) | Estándar | 5.6 |
| [Stylized Japanese Street](https://www.fab.com/listings/8c77296d-9bd5-4c15-b4b5-402a89a81352) | Estándar | 5.8 ✔ |
| [Toy Maker's Workshop Environment](https://www.fab.com/listings/c8189b81-15f5-466a-b70d-e0958b0f6209) | Estándar | 5.8 ✔ |
| [Viking Village](https://www.fab.com/listings/5b4988ac-d86c-482b-91bb-39a093412851) | Estándar | hasta 5.0 |
| [Wild West Town](https://www.fab.com/listings/25d8d2df-3c68-4642-adc9-53169e12ad12) | Estándar (solo la personal) | 5.8 ✔ |
| [Wizard for Battle](https://www.fab.com/listings/a42813d8-92bd-4ee4-a3de-fd12f568ded2) | Estándar | 5.8 ✔ |
| [Yun Seon-do Garden: Seyeonjeong](https://www.fab.com/listings/1b218798-b574-4353-82a7-0ae8bc253ff9) | CC-BY | 5.8 ✔ |
