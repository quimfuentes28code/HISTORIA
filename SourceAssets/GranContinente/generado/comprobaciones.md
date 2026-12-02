# Comprobaciones del generador

- Alturas: PNG 16 bits de 6351 x 4827
- Minimo -232.5 m (v1: -237,9) y maximo 2600.8 m (v1: 2610)
- Tierra (incluye el mar helado, que es una placa a +0,5 m): 65.4 % (v1: 64,7 %)

| ID | Nombre | Suelo ahora (m) | Suelo v1 (m) | Diferencia |
| --- | --- | --- | --- | --- |
| N1 | Fortaleza de los caballeros | 2013 | 2018 | -5 |
| N2 | Aldea élfica de las runas | 166 | 165 | +1 |
| N3 | Campamento nómada del hielo | 294 | 294 | -0 |
| N4 | Forja del volcán | 456 | 458 | -2 |
| N5 | Refugio de viajeros y perros | 348 | 347 | +1 |
| N6 | Coto de caza (franja de tormentas) | 185 | 185 | +0 |
| O1 | Ciudad de las brujas | 791 | 788 | +3 |
| O2 | Ciudad colgante de los árboles | 157 | 156 | +1 |
| O3 | Aldea de los cazadores de dragones | 443 | 508 | -65 (revisar) |
| O4 | Aldea del pantano | -2 | 2 | -4 |
| O5 | Templo de la selva | 577 | 380 | +197 (revisar) |
| O6 | Granja y posada del lago | 33 | 33 | -0 |
| S1 | Fuerte de la sabana | 74 | 74 | +0 |
| S2 | Poblado del cañón | 323 | 319 | +4 |
| S3 | Ciudad del oasis | 26 | 6 | +20 (aviso) |
| S4 | Gran pirámide | 101 | 101 | -0 |
| S5 | Barrio portuario del sur | 45 | 45 | -0 |
| S6 | Embarcadero del desierto | 50 | 50 | -0 |
| E1 | Ciudad de la pagoda | 251 | 250 | +1 |
| E2 | Aldea de la garganta de la cascada | 187 | 192 | -5 |
| E3 | Ciudad gemela norte | 72 | 71 | +1 |
| E4 | Ciudad gemela sur | 67 | 66 | +1 |
| E5 | Aldea agrícola del bosque | 126 | 127 | -1 |
| E6 | Campamento del bosque | 109 | 109 | +0 |
| E7 | Faro de la bahía | 24 | 24 | -0 |
| E8 | Casa de la pradera | 75 | 75 | +0 |
| P1 | Cueva helada | 859 | 1230 | -371 (revisar) |
| P2 | Islas Cardinales (barrera) | 13 | 16 | -3 |

Pasos del generador:
- Leyendo el mapa 2D: /home/user/HISTORIA/SourceAssets/GranContinente/Mapa_Gran_Continente.jpg
- Agua y biomas: tierra 61.1 % del mapa 2D
- Relieve
- campos base listos
- base subida a vertices
- colinas
- crestas
- volcanes
- dunas
- canon
- cerezos
- cordillera calibrada: max 2637 -> 2612 (k=0.989)
- NaN antes de erosion: 0
- erosion: 65000 / 520000 gotas
- erosion: 130000 / 520000 gotas
- erosion: 195000 / 520000 gotas
- erosion: 260000 / 520000 gotas
- erosion: 325000 / 520000 gotas
- erosion: 390000 / 520000 gotas
- erosion: 455000 / 520000 gotas
- erosion: 520000 / 520000 gotas
- erosion
- costa
- rios y oasis
- garganta, poza y faro
- explanadas
- Alturas: GranContinente_Alturas_6351x4827.png  min -232.5 m  max 2600.8 m  tierra 65.4 %
- Color del terreno
- pendiente
- campos por bioma
- variacion de tono
- roca y nieve
- playa y barro
- color terminado
- capas de pintura
- Textura de color 8192 y 9 capas de pintura guardadas
- Mascaras de bioma guardadas (18)
- Vistas previas guardadas
