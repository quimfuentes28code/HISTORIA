# Historial de versiones de HISTORIA

Cada vez que se sube un cambio a GitHub se añade aquí una versión nueva, arriba del todo, con lo que cambia para quien juega.
La más reciente va primero. Entre paréntesis, el código del commit en GitHub.

## Versión 0.26 · 15 de diciembre de 2026
**Aldea E5 rehecha: casas a tamaño de persona, en terreno llano, con caminos pintados en el suelo y mucha más vida**
- La aldea se ha movido a una llanura cercana (unos 800 m al oeste y 1,6 km al sur): antes estaba en una cuesta y varias casas quedaban enterradas. El suelo se allana debajo de cada edificio (`Tools/terreno_plano.py`).
- Todo es un 25 % más grande, con calles y separaciones también más anchas, y se conserva la forma del plano (`Tools/adaptar_plano.py`, `SourceAssets/Planos/adaptar_E5.json`). Las puertas miden unos 2,5 m.
- Las calles empedradas, los caminos de tierra y la tierra pisada de patios y alrededores de las casas van pintados en el propio suelo, con bordes irregulares y sin hierba encima. Ya no son losas puestas encima.
- Ambiente: 92 farolas, barriles, cajas, sacos, bancos, carretillas, cubos y flores junto a las casas, paja y herramientas junto a la granja, humo en algunas chimeneas y cerdos animados junto a las pocilgas.
- Las pacas de paja tienen color de paja (antes parecían cajas blancas): `Scripts/Python/materiales_granja.py`.
- Ya no queda ninguna caja blanca. Las vacas no salen hasta instalar el pack gratuito "Low Poly Cow" de Fab; entonces aparecen solas, con su animación, al reconstruir la aldea.
- **En el otro PC**: al actualizar se replantan solos los árboles de la zona (vuelve el bosque donde estaba la aldea y se quitan los que caen en la nueva). Hay que compilar (cambia el césped de C++).

## Versión 0.25.1 · 11 de diciembre de 2026
**Aldea E5 con el plano nuevo de Eric: más casas, pasto con vacas, establo y huerto de frutales**
- Plano nuevo de Unreal Map Builder (243 elementos): 130 casas pequeñas, 9 casas de granja, establo, abrevadero, pasto vallado, muro de piedra y un huerto de frutales en filas.
- Vallas de madera de Medieval Village, muro de piedra de Farm Paths, establo con el modelo del granero rojo y abrevadero de madera (añadidos a `catalogo_granja.json`).
- Las vacas aún son cajas blancas: falta un pack de vacas realistas.
- Se quitan 368 árboles del bosque que caían encima de lo nuevo. Los árboles no van en Git: en el otro PC se quitan al actualizar.

## Versión 0.25 · 10 de diciembre de 2026
**La aldea agrícola del bosque (E5) con edificios de verdad, sin cajas blancas**
- Casas de madera con tejado de paja (9 modelos que se van alternando), casas de granja, posada y herrería.
- Granero rojo, 3 silos, 4 molinos con aspas, corrales (cabras, cerdos, gallinas y conejos), pozos de piedra y almiares de pacas.
- Caminos de tierra y empedrados de verdad, árboles frutales, espantapájaros, y campos de trigo y maíz con huerto.
- Cada edificio se copia pieza a pieza de los pueblos de muestra de los packs (`Scripts/Python/extraer_kits.py` → `SourceAssets/Planos/kits_granja.json`). `construir_plano.py` los coloca con el catálogo `SourceAssets/Planos/catalogo_granja.json`.
- Para que la tarjeta gráfica no sufra, los cultivos solo se ven de cerca (90-220 m) y sin sombra. Todo va como copias de pocas mallas.
- **Hace falta tener los 7 packs de la versión 0.24.2** (skill `instalar-addons`). Sin ellos, la aldea sale vacía.
- Pendiente: un pack de cultivos para un trigal más tupido; pacas de paja con mejor color; la casa `edi_2` y la posada `edi_9` se hunden un poco porque están en cuesta.

## Versión 0.24.2 · 10 de diciembre de 2026
**Packs de Fab para ambientar la aldea agrícola y ganadera (E5)**
- Eric ha elegido 7 packs gratuitos y realistas para la aldea: Medieval Village Megascans Sample, Medieval Farm Barn, FREE Animal Enclosures, FREE Farm Paths and Stone Walls, Training Yard, Medieval Burlap Sack y Medieval Wooden Pottery Props.
- Aún no se ven en el mapa: de momento solo están apuntados para instalarlos en cada PC (`Tools/assets_fab.json`, `docs/PacksFab.md`, `ASSETS.md` y `CREDITOS.md`). Git ignora sus carpetas.
- **En el otro PC** (Claude lo hace con la skill `instalar-addons`): Medieval Village Megascans y Farm Paths se bajan como proyecto desde el Launcher. Si avisan de archivos repetidos (rocas de Goddess Temple o los materiales `M_PK_*`), se deja la versión que ya hay. Medieval Village Megascans ocupa unos 16 GB.

## Versión 0.24.1 · 10 de diciembre de 2026
**Aldea E5 con el plano nuevo de Eric: calles más anchas y casas más grandes**
- La aldea E5 se ha vuelto a construir con el plano actualizado (`SourceAssets/Planos/plano_E5.json`): 165 piezas y 115.375 copias (trigo, maíz, huerto y 1.430 tramos de camino).
- Los caminos siguen siendo losas planas provisionales. La casa `Caja_E5_edi_9` queda algo hundida por un lado (pendiente de 3,4 m): falta aplanar ahí el terreno.
- En este PC se han quitado otros 711 árboles que tapaban las calles y casas nuevas.
- **En el otro PC** (Claude lo hace al actualizar): `python Tools/planos_sin_arboles.py` y después `Tools/EjecutarPython.ps1 -Script Scripts/Python/quitar_arboles_planos.py`.

## Versión 0.24 · 8 de diciembre de 2026
**Aldea agrícola del bosque (E5), construida desde el plano de Eric (provisional, pendiente de revisar)**
- La aldea E5 sale del plano dibujado en el Unreal Map Builder (`SourceAssets/Planos/plano_E5.json`, construido con `Scripts/Python/construir_plano.py`): 117 casas y edificios, 27 objetos (pozos, almiares…), 8 caminos y campos de trigo, maíz y huerto.
- De momento todo son formas provisionales: las casas son cajas blancas, los caminos losas planas y los cultivos bloques marrones. Los campos solo se dibujan a menos de 400 m.
- Se ha quitado la granja de prueba anterior (237 piezas con la etiqueta Granja_Este).
- Los árboles ya no salen encima de las casas, caminos y campos de los planos (`Tools/planos_sin_arboles.py`, que también usa `Tools/arboles_mapa.py`). En este PC se han quitado 2.979 árboles.
- Para ir: tecla º, `EnableCheats` y `BugItGo 986000 457000 13000`.
- **En el otro PC** (Claude lo hace al actualizar), como los árboles no van en Git: `python Tools/planos_sin_arboles.py` y después `Tools/EjecutarPython.ps1 -Script Scripts/Python/quitar_arboles_planos.py`.

## Versión 0.23 · 8 de diciembre de 2026
**Suelo volcánico en la cordillera (diseño de Eric)**
- La cordillera ya no tiene el suelo beige de la sabana ni nieve en la cresta: laderas de roca oscura y ceniza, crestas algo más claras y regueros rojizos de óxido por los barrancos de los volcanes.
- Dentro de los cráteres, el suelo es casi negro, con tierra quemada roja y azufre amarillo alrededor de los pozos de lava, que ahora brillan.
- Los desfiladeros mineros son de tierra roja pisada, el zigzag de la aldea es de barro y la meseta tiene hierba seca. En las laderas ya no salen hierba ni piedras con musgo.
- Alrededor de la cordillera, el rectángulo de ceniza de los volcanes antiguos se ha cambiado por una lluvia de ceniza que se aclara poco a poco hasta la nieve y los prados.
- Rendimiento: no gasta nada más, porque usa las mismas texturas que ya cargaba el juego. Medido: 109 fps de media.
- Falta: cubrir las paredes verticales con roca de verdad, y los dragones.

## Versión 0.22 · 7 de diciembre de 2026
**Ciudad de la pagoda más realista, peces vivos y vista bajo el agua**
- Casas, posada, templo, pagoda, torii, faroles y puentes rehechos: cada teja, tabla y piedra es una pieza, con madera, yeso y piedra de fotos reales, cantos gastados y pintura desconchada. Las calles no cambian.
- Peces vivos con colores de carpa en el río y el estanque: nadan al azar, descansan, van en grupitos y huyen si te acercas.
- Al meter la cabeza bajo el agua todo se ve azulado y algo borroso, también en el mar y los lagos.
- Rendimiento: unos 71 fps en la calle, 65 en la plaza y de 54 a 59 junto al río. Lo próximo es optimizar.
- **En el otro PC:** hay que volver a construir la ciudad una vez con `Tools/PrepararCiudades.ps1` (Claude lo hace al actualizar el juego).

## Versión 0.21 · 7 de diciembre de 2026
**Cordillera volcánica entre el Oeste y el Norte (diseño de Eric)**
- Los volcanes sueltos del noroeste son ahora una sola cordillera, del mar exterior al mar interior. No se puede rodear por tierra: todo su pie es un acantilado y sus dos puntas caen al mar.
- Cuatro volcanes grandes y profundos: Volcán del Mar, Gran Nido (el más alto, 2.450 m), Volcán de la Mina y Volcán del Lago. Por dentro tienen paredes de más de 1.000 m, suelo llano y un pozo de lava.
- Nidos de dragón: repisas en las paredes de dentro de los volcanes y brechas en los bordes por donde entrarán volando. Los dragones vendrán más adelante.
- Caminos mineros: desfiladeros que entran en los volcanes. Desde la Forja del volcán (Norte) se cruza por el Volcán de la Mina hasta la aldea, y más al oeste por el Volcán del Mar.
- La Aldea de los cazadores de dragones está en una meseta a 1.000 m, muy por encima de la Forja (460 m). Desde el Oeste se sube por un camino en zigzag.
- Para ir rápido: tecla º, `EnableCheats`, y luego `BugItGo -680000 -330000 105000` (meseta de la aldea).
- Falta: cubrir las paredes verticales con roca de verdad, los colores volcánicos del suelo y los dragones.
- **En el otro PC:** hay que volver a plantar los árboles una vez con `Tools/PrepararArboles.ps1 -Plantar` (pídeselo a Claude).

## Versión 0.20 · 7 de diciembre de 2026
**La Ciudad de la pagoda, rehecha dentro de un bosque de cerezos gigantes**
- Arreglado: los árboles y plantas de la ciudad flotaban y giraban sin parar.
- La ciudad es ahora un pueblo japonés integrado en el bosque: unas 440 casas de madera junto a caminos curvos, en vez de 13.400 edificios en cuadrícula. Ya no hay muralla y en las casas no se puede entrar.
- El centro tiene calles de losas, farolillos, torii y una plaza con mercado. Hacia las afueras, caminos de tierra y casas sueltas.
- Unos 18.000 cerezos de más de 20 m, con las copas por encima de las casas, y pétalos cayendo.
- La pagoda (64 m) y el templo están en una colina, al final de una escalinata.
- El terreno ya no es plano: las montañas del este bajan poco a poco hasta el pueblo y la tundra. De ellas baja un río con puentes que acaba en un estanque donde se puede nadar.
- Rendimiento: unos 86 fps en la calle principal, 73 en el bosque y 65 junto al río y volando.
- **En el otro PC:** pide a Claude "actualiza los archivos del juego" con Unreal cerrado. Vuelve a construir el pueblo (unos 20 minutos).

## Versión 0.19 · 7 de diciembre de 2026
**Ciudad de la pagoda e instalación de todos los add-ons**
- Primera ciudad construida: la Ciudad de la pagoda llena todo el claro, hasta los primeros árboles. Desde el aire ya no se ve descampado.
- En el centro hay una pagoda de unos 90 m sobre terrazas, con jardines de cerezos y muralla. Alrededor, barrios con tejados de colores, plazas con mercado, parques, una muralla con cuatro puertas y casas de paja en las afueras. Son unos 13.400 edificios, y en varios se puede entrar.
- El lugar descubrible de la ciudad está ahora en la plaza, delante de la pagoda.
- Rendimiento en la ciudad: unos 67 fps volando y unos 80 en la calle.
- Al actualizar el juego, Claude detecta qué add-ons faltan en ese PC (packs de Fab, césped, árboles y ciudad) y los instala él. También se pueden copiar de un PC a otro con un disco externo.
- **En el otro PC:** pide a Claude "actualiza los archivos del juego". Hay que iniciar sesión en Epic, dar permiso una vez y tener unos 180 GB libres para instalarlo todo.

## Versión 0.18 · 7 de diciembre de 2026
**Primeras granjas en la Aldea agrícola del bosque (este)**
- Prueba para empezar a colocar estructuras: 3 granjas en la Aldea agrícola del bosque (asentamiento E5, unos 13 km al este del inicio). Más adelante aquí se hará el pueblo de verdad.
- Cada granja tiene casa, cobertizo, cercado con valla y puerta, leña, troncos, barriles, cubo, cajas, carretilla, mesas y tablas. Todo apoyado en el suelo, sin nada flotando ni enterrado (probado por Eric).
- Para ir rápido en el juego: tecla º, `EnableCheats`, y luego `BugItGo 838520 627005 16500`.
- Se coloca y se puede rehacer con `Scripts/Python/colocar_granja.py` (etiqueta `Granja_Este`, carpeta `Granja/AldeaAgricola` del Outliner).
- **En el otro PC:** usa 3 packs de Fab que ahora son obligatorios: Modular Rural Cabins, Free Medieval German Half-Timbered House (Low Poly) y Wooden House 3D Asset (ver `Tools/assets_fab.json`). Sin ellos, las granjas no se ven.

## Versión 0.17 · 7 de diciembre de 2026
**Los 48 packs de Fab, listos para empezar las ciudades**
- En el juego todavía no cambia nada: los packs están instalados en el PC de Quim, pero aún no se ha colocado ni probado ninguno en el mapa.
- Cada pack queda registrado con su enlace, autor, licencia y tamaño en `ASSETS.md` y `Tools/assets_fab.json`.
- Nuevo `CREDITOS.md` con los autores que hay que nombrar por su licencia. Falta hacer la pantalla de créditos del juego.
- **En el otro PC:** los packs no van en GitHub. Hay que añadirlos desde Fab siguiendo `docs/PacksFab.md` (pídeselo a Claude).

## Versión 0.16 · 7 de diciembre de 2026 (`c8def94`)
**Puente entre las ciudades gemelas, cráteres de lava líquida, bosques tupidos y agua nivelada**
- Puente de piedra de 543 m entre la Ciudad gemela norte y la Ciudad gemela sur, con arcos, pretil y una puerta con torres en cada extremo. Cruza un brazo de mar nuevo: antes las dos ciudades estaban unidas por tierra.
- Cráteres: la lava llena casi toda la cima. Es un líquido que gira y se pliega, con burbujas que crecen y revientan, y el borde es redondeado.
- Se puede andar sobre la lava: sale fuego de los pies mientras se pisa y se apaga al salir. Por ahora quemarse solo se ve, no quita vida.
- Las coladas acaban al pie del volcán en un frente de roca redondeado, sin formas rotas.
- Bosques del este, cerezos, jungla y ciudad colgante tan tupidos como el pinar nevado. A lo lejos se ve cada árbol, sin bloques, en todas las zonas.
- Mar nivelado: ya no hay "tsunami" junto al Faro de la bahía ni charcos en tierra. Los dos fallos venían de la poza de la cascada, que ahora tiene su propia agua transparente.
- Las montañas torre del norte del faro tienen los bordes lisos.
- Lista de packs gratuitos de Fab por zona del mapa, para empezar las ciudades: `docs/PacksFab.md`.
- Rendimiento: unos 45 fps (antes, unos 50), porque hay un 25 % más de árboles.
- **En el otro PC:** hay que volver a plantar los árboles una vez con `Tools/PrepararArboles.ps1 -Plantar` (pídeselo a Claude).

## Versión 0.15 · 6 de diciembre de 2026 (`31711c9`)
**Lava de verdad, terreno repasado y árboles bien plantados**
- La lava baja por cauces excavados en la montaña, siempre cuesta abajo, entre orillas de roca volcánica oscura. Ya no es una lámina flotando: es una corriente espesa con placas de costra que se mueven (más rápido por el centro), grietas que brillan más o menos según lo caliente que está y bordes más fríos y oscuros.
- Repaso de todo el mapa: se han redondeado las crestas en "dientes de sierra" y los pinchos de las laderas. Las costas, el mar y las montañas torre no se tocan.
- La sombra de las montañas sobre el agua ya tiene el borde suave, sin escalones.
- Todos los árboles y rocas se han vuelto a plantar en el suelo real: ya no flota ninguno.
- Los pies del personaje se apoyan de verdad en troncos y cuestas (ya no se queda flotando encima), y su cuerpo choca algo más ajustado.
- Árboles lejanos mejores: los árboles de verdad se ven hasta 1,5 km, y las fotos de los más lejanos tienen luz y sombra, así que ya no parecen recortes planos.

## Versión 0.14 · 6 de diciembre de 2026 (`54966a8`)
**Agacharse y árboles lejanos de verdad**
- Agacharse con Ctrl: el personaje se encoge, anda despacio agachado y cabe por debajo de troncos y ramas bajas.
- Los árboles grandes chocan con su forma real, también los arcos y troncos retorcidos: se puede pasar por debajo de las partes altas.
- Los árboles lejanos ya no son bolas: se dibujan con fotos del propio árbol hechas desde 6 lados y desde arriba (la técnica de los juegos grandes). De lejos se ven casi como los de cerca, con los mismos fps (56).

## Versión 0.13 · 6 de diciembre de 2026 (`eef6c52`)
**Lava líquida, pinar nevado y árboles hasta el horizonte**
- La lava de los volcanes ya es líquida: costra negra que avanza despacio, grietas que brillan y lagos de lava en los cráteres.
- El bosque del norte (el de la aldea nevada) tiene el suelo nevado, y las coníferas, escarcha.
- El pantano tiene agua oscura de verdad (el mar del plugin de agua ya no la tapa).
- El bosque se ve hasta unos 30 km. De lejos son formas sencillas, que de cerca desaparecen.
- Las montañas torre de los cerezos ya no tienen caras triangulares y sus paredes son de roca.
- Los árboles chocan con la forma real de su corteza, también los de varios troncos y los troncos caídos.
- Arreglo: ya no salen hojas aplastadas que parecían charcos verdes.
- Más fluido: unos 56 fps (antes 43).

## Versión 0.12 · 5 de diciembre de 2026 (`5bfe1a3`)
**Juego mucho más fluido y personaje corregido**
- Rendimiento: de 15 a 43 fps (los árboles de Fab ya no se recalculan en cada fotograma).
- El personaje ya no anda de puntillas ni con los pies hacia atrás. La capa y el pelo caen, ondean y chocan con el cuerpo.
- Sube cuestas de hasta 52 grados. Si resbala, frena y se puede dirigir y saltar.
- Choque de los troncos más preciso.
- Los árboles de raíces anchas quedan bien apoyados en las cuestas y ya no flotan lajas de roca.
- El pantano tiene agua marrón verdosa.
- Árboles con hojas de verdad (Nanite) y colores de otoño.

## Versión 0.11 · 4 de diciembre de 2026 (`36fee41`)
**Orillas, lava, nadar y rocas sólidas**
- Orillas suaves entre tierra y agua, sin dientes de sierra.
- Cráteres y ríos de lava en los volcanes (pintados en el suelo).
- Césped de verdad hasta 90 m, y color de césped en el suelo más allá.
- Nadar: Ctrl bucea, mantener Espacio sube, Shift va más rápido y Espacio en la superficie salta fuera.
- Rocas sólidas. Las pequeñas se pueden empujar.

## Versión 0.10 · 4 de diciembre de 2026 (`080c530`)
**Agua, suelo por zonas y jugar sin el editor**
- Agua: mar, lago central, oasis, pantano con islitas y riachuelos.
- El suelo cambia según la zona (sabana, pinar, jungla, cerezos, playa…).
- Más especies de árboles, con su tamaño real.
- Se puede pasar entre los árboles: solo choca el tronco.
- `Jugar HISTORIA.cmd` abre el juego sin el editor, mucho más fluido.

## Versión 0.9 · 3 de diciembre de 2026 (`2cb87b0`)
**Brújula**
- Brújula de fantasía arriba a la derecha, con la dirección escrita debajo (N, NE, E…). Se oculta al abrir el mapa.

## Versión 0.8 · 3 de diciembre de 2026 (`3a5e2ca`)
**Árboles más grandes y césped con viento**
- Árboles entre 1,4 y 2 veces más grandes según la especie.
- Césped más denso, con flores y hierbajos, y viento en hojas y hierba.
- El suelo ya no sale a cuadros.

## Versión 0.7 · 3 de diciembre de 2026 (`0b16889`)
**El Gran Continente**
- Mapa grande nuevo con terreno, agua, césped y árboles por zonas. Es el mapa del juego.
- Mapa del mundo con la tecla M y modo vuelo con la V para recorrerlo.

## Versión 0.6 · 3 de diciembre de 2026 (`eee1706`)
**Personaje propio**
- El jugador es el avatar "el creador MK" hecho en VRoid, con animaciones de andar, correr y saltar, y física del pelo y la capa.

## Versión 0.5 · 2 de diciembre de 2026 (`4ba00af`)
**Primeros árboles de Fab**
- 30 alisos negros de Fab alrededor del inicio, con choque.
- Los assets de Fab no se suben a GitHub: cada uno los añade una vez en su PC.

## Versión 0.4 · 2 de diciembre de 2026 (`ef708f3`)
**Generador del mapa grande**
- El mapa 2D del autor se convierte en relieve 3D, zonas y datos para montarlo en Unreal.

## Versión 0.3 · 2 de diciembre de 2026 (`80ae9cf`)
**Primer mapa jugable**
- Mapa de prueba con suelo, cielo, colinas, 3 lugares para descubrir y plantas.

## Versión 0.2 · 2 de diciembre de 2026 (`ba62bfc`)
- Ajustes gráficos: sombras virtuales (SM6).

## Versión 0.1 · 2 de diciembre de 2026 (`d754285`)
**Proyecto inicial**
- Personaje en tercera persona que corre, salta y planea.
- Lugares para descubrir, con contador y aviso en pantalla.
