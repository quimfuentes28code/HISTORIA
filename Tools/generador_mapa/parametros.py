"""Datos fijos del mapa del gran continente (docs/Encargo_Mapa3D_GranContinente.md).

Todas las coordenadas "px" son pixeles del mapa 2D a 2576 x 1932 (origen arriba a la izquierda).
"""

# --- Mapa 2D y landscape (seccion 2) ---------------------------------------------------------
MAPA_ANCHO, MAPA_ALTO = 2576, 1932
VERT_X, VERT_Y = 6351, 4827             # vertices del landscape (25 x 19 componentes de 254 quads)
PX_A_VERT = 6350.0 / 2576.0             # ~2,4651 vertices por pixel
ESPACIADO_M = 7.87402                   # metros entre vertices (escala X/Y = 787,402)
M_POR_PX = ESPACIADO_M * PX_A_VERT      # ~19,41 m por pixel
ESCALA_XY = 787.402
ESCALA_Z = 570.0
POS_Z_CM = 115920.0                     # posicion Z del landscape: el nivel del mar queda en Z = 0
RANGO_M = 1459.2                        # +-1459,2 m alrededor de POS_Z
ALTURA_CENTRO_M = 1159.2
ESQUINA_CM = (-2500000.0, -1900000.0)   # con el landscape centrado (se lee siempre del actor real)
TEXTURA_COLOR = 8192                    # textura de color estirada sobre todo el landscape

# Lienzo en px que cubre todo el landscape (las filas > 1932 son mar al sur)
LIENZO_ANCHO = MAPA_ANCHO
LIENZO_ALTO = int(round((VERT_Y - 1) / PX_A_VERT)) + 2  # 1960

# --- Apendice A: poligonos de bioma ------------------------------------------------------------
P = {
    'llanura_nevada': [(480, 0), (2576, 0), (2576, 720), (1700, 720), (1600, 700), (1000, 480), (480, 480)],
    'taiga': [(990, 240), (1100, 300), (1200, 320), (1300, 250), (1450, 240), (1600, 255), (1750, 235), (1900, 265), (2000, 300), (2060, 340), (2120, 400), (2230, 380), (2160, 450), (1980, 445), (1900, 405), (1700, 365), (1500, 375), (1300, 375), (1100, 345), (990, 330)],
    'cordillera': [(895, 185), (930, 70), (1000, 20), (1100, 10), (1300, 25), (1500, 30), (1700, 40), (1900, 30), (2050, 10), (2150, 45), (2260, 120), (2290, 220), (2260, 330), (2230, 380), (2150, 395), (2070, 330), (2000, 295), (1900, 255), (1750, 225), (1600, 245), (1450, 225), (1300, 235), (1200, 300), (1100, 285), (1000, 235)],
    'glaciar': [(505, 25), (690, 25), (780, 140), (900, 185), (1000, 215), (1010, 380), (900, 400), (700, 395), (540, 392), (515, 300), (505, 150)],
    'pinar': [(1030, 460), (1100, 420), (1300, 400), (1500, 410), (1640, 420), (1700, 470), (1720, 560), (1700, 690), (1680, 760), (1560, 790), (1450, 870), (1320, 840), (1250, 730), (1190, 770), (1160, 850), (1090, 830), (1050, 700), (1030, 560)],
    'volcanico': [(425, 520), (520, 445), (600, 455), (700, 475), (780, 462), (1025, 470), (1040, 690), (1010, 800), (900, 770), (800, 745), (700, 725), (600, 695), (520, 645), (450, 595)],
    'montana_oeste': [(165, 620), (230, 555), (330, 525), (420, 555), (480, 620), (560, 700), (625, 780), (600, 850), (520, 900), (450, 835), (400, 805), (300, 865), (210, 845), (175, 760)],
    'jungla': [(150, 850), (300, 865), (450, 835), (560, 905), (700, 830), (900, 825), (1000, 880), (985, 1000), (900, 1100), (800, 1220), (760, 1350), (700, 1420), (600, 1480), (450, 1510), (330, 1490), (190, 1480), (185, 1300), (150, 1150)],
    'llanura_oeste': [(900, 825), (1010, 815), (1065, 860), (1020, 1000), (960, 1100), (1050, 1190), (1090, 1240), (990, 1310), (870, 1355), (770, 1360), (790, 1220), (900, 1100), (975, 1000), (960, 900)],
    'pantano': [(470, 1120), (540, 1105), (765, 1120), (775, 1200), (705, 1300), (625, 1350), (565, 1420), (455, 1485), (380, 1480), (400, 1380), (430, 1250), (470, 1180)],
    'sabana': [(590, 1500), (700, 1400), (860, 1360), (1000, 1300), (1100, 1240), (1230, 1215), (1240, 1350), (1200, 1500), (1150, 1560), (1000, 1620), (920, 1700), (860, 1790), (700, 1770), (610, 1650)],
    'desierto': [(880, 1720), (1000, 1630), (1150, 1565), (1225, 1525), (1350, 1545), (1500, 1545), (1600, 1585), (1800, 1605), (2040, 1575), (2060, 1700), (1990, 1810), (1900, 1870), (1600, 1900), (1400, 1932), (1200, 1910), (1040, 1870), (940, 1810)],
    'canon': [(1185, 1300), (1250, 1250), (1350, 1230), (1500, 1260), (1565, 1330), (1565, 1450), (1505, 1525), (1350, 1545), (1225, 1525), (1180, 1420)],
    'bosque_muerto': [(1565, 1300), (1625, 1380), (1800, 1465), (2010, 1535), (2030, 1585), (1800, 1605), (1600, 1585), (1505, 1545), (1565, 1450)],
    'cerezos': [(1475, 885), (1560, 780), (1680, 700), (1800, 690), (2000, 690), (2100, 655), (2200, 685), (2285, 760), (2335, 860), (2325, 1005), (2200, 1000), (2100, 985), (1950, 1005), (1800, 985), (1650, 1005), (1515, 965)],
    'pradera_este': [(2285, 680), (2380, 635), (2500, 650), (2576, 700), (2576, 1400), (2380, 1400), (2400, 1250), (2380, 1180), (2330, 1060), (2335, 860)],
    'bosque_este': [(1475, 1000), (1650, 1005), (1800, 985), (1950, 1005), (2100, 985), (2200, 1000), (2300, 1100), (2380, 1180), (2400, 1250), (2380, 1350), (2300, 1420), (2100, 1460), (2010, 1535), (1800, 1465), (1625, 1380), (1565, 1300), (1500, 1260), (1465, 1150)],
}
ORDEN = ["llanura_nevada", "taiga", "cordillera", "glaciar", "pinar", "volcanico", "montana_oeste", "jungla",
         "llanura_oeste", "pantano", "sabana", "desierto", "canon", "bosque_muerto", "cerezos", "pradera_este", "bosque_este"]
BARRERA_CENTRO = (1340, 1005)
BARRERA_R = 150
BARRERA_ANILLO = (118, 150)

# Lista de biomas de tierra (indice = valor en el mapa de biomas). 0 = sin bioma.
BIOMAS = ORDEN + ["islas"]
IDX = {b: i + 1 for i, b in enumerate(BIOMAS)}

# --- Apendice B: relieve -----------------------------------------------------------------------
PAR = {
    'glaciar':        dict(base=60,  sube=240, D=70, col=12,  cre=0,    R=4),
    'cordillera':     dict(base=320, sube=900, D=70, col=60,  cre=1250, R=6),
    'taiga':          dict(base=230, sube=120, D=25, col=70,  cre=60,   R=10),
    'llanura_nevada': dict(base=140, sube=40,  D=40, col=18,  cre=0,    R=12),
    'pinar':          dict(base=110, sube=70,  D=50, col=55,  cre=0,    R=12),
    'volcanico':      dict(base=220, sube=180, D=45, col=60,  cre=260,  R=6),
    'montana_oeste':  dict(base=200, sube=450, D=50, col=50,  cre=900,  R=6),
    'jungla':         dict(base=55,  sube=60,  D=50, col=75,  cre=40,   R=12),
    'pantano':        dict(base=2.5, sube=0,   D=10, col=1.5, cre=0,    R=20),
    'llanura_oeste':  dict(base=18,  sube=20,  D=40, col=10,  cre=0,    R=16),
    'sabana':         dict(base=45,  sube=50,  D=60, col=22,  cre=0,    R=16),
    'canon':          dict(base=300, sube=60,  D=30, col=0,   cre=0,    R=8),
    'bosque_muerto':  dict(base=110, sube=40,  D=40, col=25,  cre=0,    R=14),
    'desierto':       dict(base=25,  sube=60,  D=80, col=10,  cre=0,    R=18),
    'cerezos':        dict(base=120, sube=80,  D=40, col=60,  cre=0,    R=5),
    'pradera_este':   dict(base=35,  sube=40,  D=40, col=18,  cre=0,    R=14),
    'bosque_este':    dict(base=45,  sube=60,  D=60, col=35,  cre=0,    R=12),
    'islas':          dict(base=8,   sube=25,  D=12, col=8,   cre=0,    R=6),
}
VOLC = [(600, 470, 2250, 75), (720, 500, 1650, 55), (680, 600, 1950, 70), (830, 650, 1500, 55), (540, 560, 1250, 45), (960, 720, 900, 40)]
PERFIL_MACIZO = {'cordillera': 55, 'montana_oeste': 40, 'volcanico': 30}

# --- Apendice C: paleta --------------------------------------------------------------------------
PAL = {
    'mar': (95, 110, 95), 'mar_helado': (222, 232, 240), 'lago': (120, 118, 95), 'glaciar': (196, 220, 238),
    'cordillera': (112, 108, 104), 'taiga': (150, 158, 156), 'llanura_nevada': (226, 231, 234), 'pinar': (72, 86, 52),
    'volcanico': (58, 50, 46), 'montana_oeste': (138, 122, 96), 'jungla': (56, 86, 32), 'pantano': (62, 70, 46),
    'llanura_oeste': (118, 116, 62), 'sabana': (176, 142, 84), 'canon': (172, 92, 62), 'bosque_muerto': (128, 104, 76),
    'desierto': (222, 196, 150), 'cerezos': (150, 112, 112), 'pradera_este': (128, 158, 72), 'bosque_este': (60, 90, 36),
    'islas': (140, 140, 100),
}

# --- Seccion 6: asentamientos y puntos de interes -------------------------------------------
# (id, nombre provisional, region, origen, px x, px y, radio explanada px, suelo m (v1), tamano m (x, y), nota)
ASENT = [
    ("N1", "Fortaleza de los caballeros", "Norte", "biblia", 2070, 215, 40, 2018, (900, 700), "Gran fortaleza en las montañas, llena de caballeros (biblia)."),
    ("N2", "Aldea élfica de las runas", "Norte", "biblia", 1440, 640, 60, 165, (1300, 1100), "Bosque con una aldea de elfos centrada en las runas mágicas."),
    ("N3", "Campamento nómada del hielo", "Norte", "biblia", 820, 268, 45, 294, (700, 600), "Asentamiento de nómadas esquimales en la región helada (sobre el glaciar)."),
    ("N4", "Forja del volcán", "Norte", "biblia", 910, 565, 70, 458, (2000, 1600), "A los pies de la cordillera volcánica: extraen materiales y forjan armas y tecnología mágica."),
    ("N5", "Refugio de viajeros y perros", "Norte", "biblia", 1420, 310, 40, 347, (600, 400), "Zona de descanso para viajeros y sus perros que rodean el bosque de este a oeste."),
    ("N6", "Coto de caza (franja de tormentas)", "Norte", "biblia", 1860, 535, 120, 185, (5000, 4500), "Franja de tormentas de nieve con valla para trineos y zona de caza de animales peligrosos."),
    ("O1", "Ciudad de las brujas", "Oeste", "biblia", 330, 690, 55, 788, (1600, 1100), "En lo más profundo del bosque, en la montaña."),
    ("O2", "Ciudad colgante de los árboles", "Oeste", "biblia", 830, 960, 90, 156, (3500, 3500), "Bosque con casas en los árboles y una ciudad colgante."),
    ("O3", "Aldea de los cazadores de dragones", "Oeste", "biblia", 925, 785, 50, 508, (1500, 900), "A los pies de un volcán, para luchar contra los dragones que lo habitan."),
    ("O4", "Aldea del pantano", "Oeste", "biblia", 640, 1215, 70, 2, (3200, 2200), "Gran pantano con casas sobre el agua."),
    ("O5", "Templo de la selva", "Oeste", "dibujo", 540, 862, 25, 380, (350, 350), "Templo dibujado en la selva; uso sin decidir."),
    ("O6", "Granja y posada del lago", "Oeste", "dibujo", 935, 1225, 60, 33, (2500, 1600), "Granja y molino junto al lago. Posible candidato al hueco sin decidir del oeste."),
    ("S1", "Fuerte de la sabana", "Sur", "dibujo", 975, 1530, 45, 74, (1100, 900), ""),
    ("S2", "Poblado del cañón", "Sur", "dibujo", 1405, 1418, 50, 319, (1400, 600), "Poblado dentro del cañón rojo."),
    ("S3", "Ciudad del oasis", "Sur", "dibujo", 1450, 1665, 75, 6, (3000, 2400), "Ciudad amurallada en una isla dentro del oasis, rodeada de casas en la orilla."),
    ("S4", "Gran pirámide", "Sur", "dibujo", 1882, 1712, 40, 101, (500, 500), ""),
    ("S5", "Barrio portuario del sur", "Sur", "dibujo", 1090, 1800, 65, 45, (2800, 1800), "Ciudad costera de casas apiñadas."),
    ("S6", "Embarcadero del desierto", "Sur", "dibujo", 1325, 1835, 30, 50, (600, 900), ""),
    ("E1", "Ciudad de la pagoda", "Este", "dibujo", 1785, 830, 65, 250, (2600, 1400), "Ciudad con pagoda en el bosque de cerezos."),
    ("E2", "Aldea de la garganta de la cascada", "Este", "dibujo", 2200, 905, 22, 192, (800, 500), "Aldea entre torres de roca, sobre una poza que cae en cascada a la bahía."),
    ("E3", "Ciudad gemela norte", "Este", "biblia", 2455, 1105, 70, 71, (3000, 2300), "Antes una sola ciudad con la del sur; se separaron por ideologías. Unidas por un puente."),
    ("E4", "Ciudad gemela sur", "Este", "biblia", 2465, 1290, 70, 66, (3000, 2200), "Mitad sur del asentamiento dividido de la costa este."),
    ("E5", "Aldea agrícola del bosque", "Este", "dibujo", 1720, 1305, 85, 127, (4200, 3500), ""),
    ("E6", "Campamento del bosque", "Este", "dibujo", 2210, 1275, 35, 109, (1200, 700), ""),
    ("E7", "Faro de la bahía", "Este", "dibujo", 2212, 1122, 6, 24, (60, 60), ""),
    ("E8", "Casa de la pradera", "Este", "dibujo", 2440, 935, 12, 75, (120, 80), ""),
    ("P1", "Cueva helada", "Norte", "dibujo", 1020, 215, 0, 1230, (200, 200), ""),
    ("P2", "Islas Cardinales (barrera)", "Centro", "biblia", 1340, 1005, 0, 16, (5800, 5800), "Se detallan en un mapa aparte. Aquí solo de referencia."),
]
# Asentamientos que NO se aplanan (pantano, oasis, faro y puntos de interes)
SIN_EXPLANADA = {"O4", "S3", "E7", "P1", "P2"}

# --- Seccion 8: camaras (px x, px y, altura m) -> (px x, px y, altura m), focal mm ---------------
CAMARAS = [
    ("Cam_VistaGeneral", (1290, 2900, 24000), (1290, 900, 0), 24),
    ("Cam_VolcanesDesdeLago", (1080, 960, 350), (680, 560, 1200), 35),
    ("Cam_CordilleraNorte", (1550, 600, 450), (1600, 150, 1600), 28),
    ("Cam_Fortaleza", (1900, 520, 900), (2070, 215, 2000), 50),
    ("Cam_CanonRojo", (1380, 1600, 420), (1380, 1380, 250), 24),
    ("Cam_Oasis", (1250, 1800, 300), (1450, 1665, 80), 35),
    ("Cam_Cascada", (2230, 1120, 80), (2200, 990, 60), 28),
    ("Cam_CiudadesGemelas", (2250, 1200, 250), (2460, 1200, 50), 35),
    ("Cam_BarreraIslas", (1180, 1150, 250), (1340, 1005, 0), 28),
    ("Cam_PantanoYSelva", (760, 1330, 120), (560, 1160, 30), 24),
]

# --- Lugares especiales (seccion 4.4) ------------------------------------------------------------
GARGANTA = dict(centro=(2200, 955), radios=(38, 55), fondo=62.0)
POZA = dict(centro=(2200, 965), radios=(26, 22), lecho=50.0, agua=55.0)
CASCADA = dict(centro=(2205, 995), ancho_m=300.0, caida_m=55.0)
FARO = dict(centro=(2212, 1122), radio=9, alto=(14.0, 24.0))
COLINAS_NE = [((2120, 720), 420.0, 55), ((2190, 745), 330.0, 40)]
