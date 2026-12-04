"""Agua del Gran Continente para el plugin Water de Unreal.

1. Con --tallar: excava en el mapa de alturas la balsa del pantano (con sus islitas) y los riachuelos que
   bajan hasta el mar, tal como estan dibujados en el mapa 2D del autor (cuadros B5, C5, B6 y C6).
   Reescribe GranContinente_Alturas_6351x4827.png (se puede repetir: el resultado es el mismo) y guarda el
   rectangulo cambiado. OJO: Tools/generador_mapa/detalle_relieve.py rehace ese PNG desde el _base: si se
   vuelve a pasar, hay que volver a pasar tambien este script con --tallar.
2. Siempre: calcula el contorno de cada masa de agua interior (lago central, oasis, pantano y charcas) y lo
   guarda en SourceAssets/GranContinente/generado/agua.json, en cm relativos a la esquina noroeste del
   landscape. Todo el agua queda al nivel del mar (Z = 0): el oceano del plugin Water la cubre entera, y
   cada masa interior es un lago del plugin con su propio color.

Despues, en Unreal: Tools/EjecutarPython.ps1 -Script Scripts/Python/agua_mapa.py

Uso:  python Tools/agua_mapa.py [--tallar] [--vista]   (--vista guarda vistas/agua.png para revisarlo)
Necesita numpy, scipy y opencv-python-headless.
"""

import argparse
import json
import os
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
import parametros as PR  # noqa: E402
import lectura as LE  # noqa: E402

GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
ALTURAS = os.path.join(GEN, "GranContinente_Alturas_6351x4827.png")
# Copia sin tallar (se crea la primera vez; no va en Git). --tallar parte siempre de ella.
SIN_AGUA = os.path.join(GEN, "GranContinente_Alturas_sin_agua_6351x4827.png")
MAPA = os.path.join(RAIZ, "SourceAssets", "GranContinente", "Mapa_Gran_Continente.jpg")

REDUCCION = 2                      # los contornos se calculan a 1 de cada 2 vertices (~15,7 m por celda)
CM_CELDA = PR.ESCALA_XY * REDUCCION
# Tipos de agua interior leidos del mapa 2D: mascara, cuanto se ensancha (px del mapa) y area minima (m2)
TIPOS = [
    ("lago", 6, 20000.0),
    ("oasis", 6, 5000.0),
]

# --- Pantano (px del mapa 2D, 2576 x 1932) ---------------------------------------------------------
# Balsa de agua de C5, con islitas, y riachuelos hasta la costa sur de B6 y C6.
BALSA = [(485, 1095), (560, 1088), (700, 1095), (745, 1100), (757, 1130), (752, 1170), (735, 1200), (718, 1230),
         (712, 1270), (690, 1290), (620, 1292), (590, 1300), (550, 1300), (525, 1290), (505, 1250), (490, 1200),
         (483, 1140)]
RIOS = [
    [(485, 1230), (470, 1187), (440, 1180), (400, 1187), (392, 1210), (390, 1245), (372, 1267), (352, 1292),
     (342, 1315), (345, 1350), (350, 1390), (342, 1430), (330, 1470)],
    [(522, 1290), (520, 1320), (522, 1352), (510, 1370), (485, 1380), (450, 1380), (430, 1400), (426, 1425),
     (445, 1440), (460, 1470)],
    [(572, 1295), (575, 1330), (580, 1352), (570, 1380), (550, 1405), (530, 1425), (510, 1436), (490, 1450),
     (485, 1475)],
]
FONDO_BALSA_M = -1.6      # profundidad de la balsa
FONDO_RIO_M = -1.2        # profundidad de los riachuelos
ANCHO_RIO_M = 45.0
ISLITAS = 0.22            # parte de la balsa que queda como islitas (con arboles)
ALTURA_ISLITA_M = (1.0, 2.2)
TALUD = 0.22              # subida de la orilla: metros de altura por metro de distancia (aprox.)
ORILLA_IRREGULAR_M = 320.0  # cuanto entra o sale la orilla de la balsa respecto al dibujo (calas y salientes)


def alturas_m(reduccion=REDUCCION):
    v = cv2.imread(ALTURAS, cv2.IMREAD_UNCHANGED)
    if v is None:
        raise FileNotFoundError(ALTURAS)
    v = v[::reduccion, ::reduccion].astype(np.float32)
    return a_metros(v)


def a_metros(v):
    return ((v - 32768.0) * PR.ESCALA_Z / 128.0 + PR.POS_Z_CM) / 100.0


def a_valor(m):
    return np.clip((m * 100.0 - PR.POS_Z_CM) * 128.0 / PR.ESCALA_Z + 32768.0, 0, 65535).round().astype(np.uint16)


def a_celdas(mascara_px, forma, ensanchar):
    """Pasa una mascara en px del mapa 2D a una rejilla de vertices (reducida o no)."""
    m = mascara_px.astype(np.uint8)
    if ensanchar:
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * ensanchar + 1,) * 2))
    lienzo = np.zeros((PR.LIENZO_ALTO, PR.LIENZO_ANCHO), np.uint8)
    lienzo[:m.shape[0]] = m[:PR.LIENZO_ALTO]
    return cv2.resize(lienzo, (forma[1], forma[0]), interpolation=cv2.INTER_NEAREST) > 0


def ruido_suave(forma, celda, rng):
    peq = rng.random((forma[0] // celda + 3, forma[1] // celda + 3)).astype(np.float32)
    return cv2.resize(peq, (forma[1], forma[0]), interpolation=cv2.INTER_CUBIC)


HONDO_POZA_M = 3.5        # profundidad de la poza de la cascada en el centro (con menos, el agua clara no se ve)


def tallar_poza(v):
    """Hace mas honda la poza de la cascada (en el array v, resolucion completa). Devuelve su rectangulo."""
    with open(os.path.join(GEN, "datos_unreal.json"), encoding="utf-8") as f:
        pz = json.load(f)["poza"]
    s = PR.ESPACIADO_M * 100.0
    cx, cy = pz["centro_rel_cm"][0] / s, pz["centro_rel_cm"][1] / s
    rx, ry = pz["diametros_m"][0] * 50.0 / s, pz["diametros_m"][1] * 50.0 / s
    x0, y0, x1, y1 = int(cx - rx) - 4, int(cy - ry) - 4, int(cx + rx) + 4, int(cy + ry) + 4
    yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    r2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    h = a_metros(v[y0:y1 + 1, x0:x1 + 1].astype(np.float32))
    cuenco = pz["agua_m"] - 0.3 - (HONDO_POZA_M - 0.3) * np.clip(1.0 - r2, 0.0, 1.0)
    nuevo = np.where(r2 <= 1.0, np.minimum(h, cuenco), h)
    v[y0:y1 + 1, x0:x1 + 1] = a_valor(nuevo)
    return [x0, y0, x1, y1]


def tallar():
    """Excava la balsa y los riachuelos en el PNG de alturas (resolucion completa)."""
    if not os.path.exists(SIN_AGUA):
        import shutil
        shutil.copyfile(ALTURAS, SIN_AGUA)
    v = cv2.imread(SIN_AGUA, cv2.IMREAD_UNCHANGED)
    alto, ancho = v.shape
    k = PR.PX_A_VERT
    puntos = np.array(BALSA + [p for r in RIOS for p in r], np.float64) * k
    marg = 260
    x0, y0 = int(max(0, puntos[:, 0].min() - marg)), int(max(0, puntos[:, 1].min() - marg))
    x1, y1 = int(min(ancho - 1, puntos[:, 0].max() + marg)), int(min(alto - 1, puntos[:, 1].max() + marg))
    h = a_metros(v[y0:y1 + 1, x0:x1 + 1].astype(np.float32))
    forma = h.shape
    m_vert = PR.ESPACIADO_M

    # Riachuelos: se alargan hasta tocar el mar si no llegan
    mar = h < -0.3
    rios = np.zeros(forma, np.uint8)
    grosor = max(3, int(round(ANCHO_RIO_M / m_vert)))
    for r in RIOS:
        p = (np.array(r, np.float64) * k - [x0, y0]).round().astype(np.int32)
        cv2.polylines(rios, [p], False, 1, grosor, cv2.LINE_AA)
        fin = p[-1]
        if not mar[min(fin[1], forma[0] - 1), min(fin[0], forma[1] - 1)]:
            dist, idx = cv2.distanceTransformWithLabels((~mar).astype(np.uint8), cv2.DIST_L2, 5,
                                                        labelType=cv2.DIST_LABEL_PIXEL)
            ys, xs = np.nonzero(mar)
            etiqueta = idx[fin[1], fin[0]]
            sel = np.nonzero(idx[ys, xs] == etiqueta)[0]
            if sel.size:
                cv2.line(rios, tuple(int(c) for c in fin), (int(xs[sel[0]]), int(ys[sel[0]])), 1, grosor, cv2.LINE_AA)
                print("  riachuelo alargado %.0f m hasta el mar" % (dist[fin[1], fin[0]] * m_vert))
    rios = rios > 0

    balsa = np.zeros(forma, np.uint8)
    cv2.fillPoly(balsa, [(np.array(BALSA, np.float64) * k - [x0, y0]).round().astype(np.int32)], 1)
    balsa = balsa > 0
    # Orilla irregular: se mueve la linea del dibujo hacia dentro o hacia fuera con un ruido suave
    rng_o = np.random.default_rng(77)
    dist_dentro = cv2.distanceTransform(balsa.astype(np.uint8), cv2.DIST_L2, 5) * m_vert
    dist_fuera = cv2.distanceTransform((~balsa).astype(np.uint8), cv2.DIST_L2, 5) * m_vert
    ruido_o = 0.65 * ruido_suave(forma, 110, rng_o) + 0.35 * ruido_suave(forma, 30, rng_o)
    ruido_o = (ruido_o - ruido_o.mean()) / (ruido_o.std() * 2.0 + 1e-6)   # aprox. entre -1 y 1
    balsa = (dist_dentro - dist_fuera + ORILLA_IRREGULAR_M * ruido_o) > 0
    balsa = cv2.morphologyEx(balsa.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
    # Islitas: manchas de ruido dentro de la balsa, lejos de la orilla
    rng = np.random.default_rng(2026)
    dentro = cv2.distanceTransform(balsa.astype(np.uint8), cv2.DIST_L2, 5) * m_vert
    n = 0.65 * ruido_suave(forma, 18, rng) + 0.35 * ruido_suave(forma, 7, rng)
    umbral = np.quantile(n[balsa], 1.0 - ISLITAS)
    islita = balsa & (n > umbral) & (dentro > 60.0)
    islita = cv2.morphologyEx(islita.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0

    agua = (balsa & ~islita) | rios
    fuera = cv2.distanceTransform((~agua).astype(np.uint8), cv2.DIST_L2, 5) * m_vert   # m hasta el agua
    orilla = FONDO_RIO_M + 0.9 + TALUD * fuera ** 1.1
    # Donde se rebaja el terreno se conservan sus irregularidades (si no, quedan laderas lisas)
    rugoso = np.clip(h - cv2.GaussianBlur(h, (0, 0), 6.0), -4.0, 4.0)
    rugoso *= np.clip((fuera - 25.0) / 60.0, 0, 1)
    nuevo = np.minimum(h, orilla + rugoso)
    nuevo[agua] = np.where(rios[agua] & ~balsa[agua], FONDO_RIO_M, FONDO_BALSA_M)
    # Las islitas: meseta bajita, con orilla suave
    alt_isl = ALTURA_ISLITA_M[0] + (ALTURA_ISLITA_M[1] - ALTURA_ISLITA_M[0]) * np.clip((n - umbral) / 0.15, 0, 1)
    # (subida corta desde el agua: a unos 5 m de la orilla ya tienen su altura, para que quepan arboles)
    dist_isl = cv2.distanceTransform(islita.astype(np.uint8), cv2.DIST_L2, 5) * m_vert
    nuevo[islita] = np.minimum(alt_isl, -0.3 + 0.35 * dist_isl)[islita]
    nuevo = cv2.GaussianBlur(nuevo, (0, 0), 1.0)
    nuevo[agua] = np.minimum(nuevo[agua], -0.4)
    v[y0:y1 + 1, x0:x1 + 1] = a_valor(nuevo)
    tallar_poza(v)
    cv2.imwrite(ALTURAS, v)
    print("Tallado: balsa %.2f km2 (%d %% islitas), riachuelos %.2f km2; rectangulo de vertices %d,%d - %d,%d" % (
        balsa.sum() * m_vert ** 2 / 1e6, round(100 * islita.sum() / max(1, balsa.sum())),
        (rios & ~balsa).sum() * m_vert ** 2 / 1e6, x0, y0, x1, y1))
    return [x0, y0, x1, y1]


def contornos(mascara, area_min_m2, tolerancia_celdas=1.2):
    """Contornos exteriores simplificados, en cm relativos a la esquina del landscape."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mascara.astype(np.uint8), connectivity=8)
    salida = []
    for i in range(1, n):
        area = stats[i, cv2.CC_STAT_AREA] * (CM_CELDA / 100.0) ** 2
        if area < area_min_m2:
            continue
        trozo = (lab == i).astype(np.uint8)
        cs, _ = cv2.findContours(trozo, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c = max(cs, key=cv2.contourArea)
        c = cv2.approxPolyDP(c, tolerancia_celdas, True)[:, 0, :]
        if len(c) < 3:
            continue
        puntos = [[round(float(x) * CM_CELDA, 1), round(float(y) * CM_CELDA, 1)] for x, y in c]
        salida.append(dict(area_m2=round(area), puntos_rel_cm=puntos))
    salida.sort(key=lambda d: -d["area_m2"])
    return salida


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tallar", action="store_true", help="excava la balsa y los riachuelos del pantano")
    ap.add_argument("--poza", action="store_true", help="solo hace mas honda la poza de la cascada")
    ap.add_argument("--vista", action="store_true")
    a = ap.parse_args()

    destino = os.path.join(GEN, "agua.json")
    rect = None
    if os.path.exists(destino):
        with open(destino, encoding="utf-8") as f:
            rect = json.load(f).get("rectangulo_tallado")
    if a.tallar:
        rect = tallar()
        # Las orillas se vuelven a suavizar sobre el terreno recien tallado (Tools/suavizar_orillas.py)
        import suavizar_orillas as SO
        if os.path.exists(SO.SIN_ORILLAS):
            os.remove(SO.SIN_ORILLAS)
        sys.argv = [sys.argv[0]]
        SO.main()
    if a.poza:
        v = cv2.imread(ALTURAS, cv2.IMREAD_UNCHANGED)
        tallar_poza(v)
        cv2.imwrite(ALTURAS, v)
    v = cv2.imread(ALTURAS, cv2.IMREAD_UNCHANGED)
    rect_poza = tallar_poza(v.copy())  # solo para saber su rectangulo

    h = alturas_m()
    agua = h < -0.05
    print("Rejilla %d x %d, agua %.1f %%" % (h.shape[1], h.shape[0], agua.mean() * 100))

    img = LE.cargar_mapa(MAPA)
    m2d = LE.detectar_agua(img)
    masc = {"lago": m2d["lago"], "oasis": m2d["oasis"]}

    cuerpos = []
    usada = np.zeros_like(agua)
    for tipo, ensanchar, area_min in TIPOS:
        zona = a_celdas(masc[tipo], agua.shape, ensanchar) & agua & ~usada
        usada |= zona
        lista = contornos(zona, area_min)
        for d in lista:
            d["tipo"] = tipo
            d["nivel_cm"] = 0.0
        cuerpos += lista
        print("%-8s %3d masas, %.2f km2" % (tipo, len(lista), sum(d["area_m2"] for d in lista) / 1e6))

    # Mar: el agua unida al borde del mapa
    n, lab, _, _ = cv2.connectedComponentsWithStats(agua.astype(np.uint8), connectivity=4)
    marco = np.zeros_like(agua)
    marco[[0, -1], :] = True
    marco[:, [0, -1]] = True
    mar = np.isin(lab, np.unique(lab[marco & agua])) & agua

    # Pantano: el agua de la balsa y los riachuelos (los riachuelos tocan el mar; se cortan en la costa)
    dibujo = np.zeros((PR.LIENZO_ALTO, PR.LIENZO_ANCHO), np.uint8)
    cv2.fillPoly(dibujo, [np.array(BALSA, np.int32)], 1)
    for r in RIOS:
        cv2.polylines(dibujo, [np.array(r, np.int32)], False, 1, 5)
    zona_p = a_celdas(dibujo, agua.shape, 25)   # la orilla irregular sale hasta ~320 m del dibujo
    pantano = agua & zona_p & ~usada
    pantano &= ~(cv2.dilate((mar & ~zona_p).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    usada |= pantano
    lista = contornos(pantano, 3000.0)
    for d in lista:
        d["tipo"] = "pantano"
        d["nivel_cm"] = 0.0
    cuerpos += lista
    print("pantano  %3d masas, %.2f km2" % (len(lista), sum(d["area_m2"] for d in lista) / 1e6))

    # Resto de agua interior (charcas sueltas bajo el nivel del mar, no unidas al mar)
    sueltas = agua & ~usada & ~mar
    k = 0
    for d in contornos(sueltas, 3000.0):
        d["tipo"] = "lago"
        d["nivel_cm"] = 0.0
        cuerpos.append(d)
        k += 1
    print("sueltas  %3d masas" % k)

    with open(destino, "w", encoding="utf-8") as f:
        json.dump(dict(version=2, nivel_mar_cm=0.0, rectangulo_tallado=rect, rectangulo_poza=rect_poza,
                       tamano_cm=[agua.shape[1] * CM_CELDA, agua.shape[0] * CM_CELDA], cuerpos=cuerpos),
                  f, ensure_ascii=False)
    print("Guardado %s (%d masas de agua interior)" % (destino, len(cuerpos)))

    if a.vista:
        vista = np.zeros(agua.shape + (3,), np.uint8)
        vista[h >= 0] = (90, 140, 110)
        vista[agua] = (120, 70, 20)
        colores = {"lago": (230, 170, 60), "pantano": (40, 220, 255), "oasis": (220, 230, 40)}
        for d in cuerpos:
            p = (np.array(d["puntos_rel_cm"]) / CM_CELDA).astype(np.int32)
            cv2.polylines(vista, [p], True, colores[d["tipo"]], 2)
        os.makedirs(os.path.join(GEN, "vistas"), exist_ok=True)
        cv2.imwrite(os.path.join(GEN, "vistas", "agua.png"), cv2.resize(vista, (1588, 1207), interpolation=cv2.INTER_AREA))
        print("Vista: vistas/agua.png")


if __name__ == "__main__":
    main()
