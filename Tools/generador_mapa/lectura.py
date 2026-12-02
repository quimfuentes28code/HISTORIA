"""Seccion 3: lectura del mapa 2D -> agua/tierra y biomas (a resolucion de pixel del mapa, 2576 x 1932)."""

import cv2
import numpy as np
from scipy import ndimage

import parametros as PR


def cargar_mapa(ruta):
    img = cv2.imread(ruta, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(ruta)
    if img.shape[1] != PR.MAPA_ANCHO or img.shape[0] != PR.MAPA_ALTO:
        img = cv2.resize(img, (PR.MAPA_ANCHO, PR.MAPA_ALTO), interpolation=cv2.INTER_CUBIC)
    return img  # BGR uint8


def _caja(mask, x0, x1, y0, y1):
    m = np.zeros_like(mask, bool)
    m[y0:y1, x0:x1] = True
    return m


def _elipse(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))


def poligono(nombre, shape):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.array(PR.P[nombre], np.int32)], 1)
    return m.astype(bool)


def disco(shape, c, r):
    yy, xx = np.ogrid[0:shape[0], 0:shape[1]]
    return (xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= r * r


def detectar_agua(img):
    """Devuelve un dict con las mascaras: tierra, mar, lago, mar_helado, charcas (rios del oeste), oasis."""
    h, w = img.shape[:2]
    suave = cv2.GaussianBlur(img, (0, 0), 1.5)
    hsv = cv2.cvtColor(suave, cv2.COLOR_BGR2HSV)
    H, S, V = [hsv[..., i].astype(np.int16) for i in range(3)]
    B, G, R = [suave[..., i].astype(np.int16) for i in range(3)]
    agua = ((H >= 80) & (H <= 104) & (S >= 30)) | ((B > R + 25) & (G > R + 15) & (np.abs(B - G) < 45) & (V > 150))
    agua = cv2.medianBlur(agua.astype(np.uint8) * 255, 7) > 127
    k = _elipse(9)
    agua = cv2.morphologyEx(agua.astype(np.uint8), cv2.MORPH_CLOSE, k)
    agua = cv2.morphologyEx(agua, cv2.MORPH_OPEN, k).astype(bool)

    # Glaciar: hielo azul saturado del noroeste -> tierra (componente mas grande relleno)
    caja = _caja(agua, 470, 1060, 0, 420)
    hielo = caja & (S > 75) & (H >= 94) & (H <= 110)
    hielo = cv2.morphologyEx(hielo.astype(np.uint8), cv2.MORPH_CLOSE, _elipse(15))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hielo)
    if n > 1:
        mayor = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        glaciar = ndimage.binary_fill_holes(lab == mayor)
        agua[glaciar] = False
    # Franja nevada
    agua[370:480, 520:1045] = False
    # Cordillera y taiga: quitar intrusiones estrechas de "agua" (sombras azuladas)
    zona = poligono('cordillera', agua.shape) | poligono('taiga', agua.shape)
    abierta = cv2.morphologyEx(agua.astype(np.uint8), cv2.MORPH_OPEN, _elipse(31)).astype(bool)
    agua[zona & ~abierta] = False
    # Borde norte: mar helado
    agua[:14, :] = True
    # Barrera de las islas: anillo de agua
    yy, xx = np.ogrid[0:h, 0:w]
    r = np.sqrt((xx - PR.BARRERA_CENTRO[0]) ** 2 + (yy - PR.BARRERA_CENTRO[1]) ** 2)
    agua[(r >= PR.BARRERA_ANILLO[0]) & (r <= PR.BARRERA_ANILLO[1])] = True

    # Componentes de agua
    n, lab, stats, _ = cv2.connectedComponentsWithStats(agua.astype(np.uint8), connectivity=4)
    grandes = np.zeros(n, bool)
    grandes[1:] = stats[1:, cv2.CC_STAT_AREA] > 20000
    agua_grande = grandes[lab]
    # Lago central: la masa que contiene la barrera
    lab_lago = lab[PR.BARRERA_CENTRO[1] + 134, PR.BARRERA_CENTRO[0]]
    lago = (lab == lab_lago) & agua_grande
    mar = agua_grande & ~lago

    # Agua pequena: rios y charcas del oeste, oasis; el resto pasa a tierra
    pequena = agua & ~agua_grande
    charcas = pequena & _caja(agua, 150, 820, 1040, 1520)
    oasis = pequena & _caja(agua, 1330, 1570, 1580, 1760)

    tierra = ~(mar | lago)
    # Islitas de tierra < 600 px -> agua (marcas de remolino)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(tierra.astype(np.uint8), connectivity=4)
    peq = np.zeros(n, bool)
    peq[1:] = stats[1:, cv2.CC_STAT_AREA] < 600
    islita = peq[lab]
    clase = np.where(lago, 2, np.where(mar, 1, 0)).astype(np.uint8)
    _, (iy, ix) = ndimage.distance_transform_edt(clase == 0, return_indices=True)
    cercana = clase[iy, ix]
    lago |= islita & (cercana == 2)
    mar |= islita & (cercana == 1)
    tierra = ~(mar | lago)
    charcas &= tierra
    oasis &= tierra

    # Mar helado: mar claro al norte
    vs = cv2.GaussianBlur(V.astype(np.float32), (0, 0), 6)
    helado = mar & (vs > 165) & (np.arange(h)[:, None] < 460)
    helado[:14, :] |= mar[:14, :]
    return dict(tierra=tierra, mar=mar, lago=lago, mar_helado=helado, charcas=charcas, oasis=oasis)


def mapa_biomas(tierra, rng):
    """Mapa de indices de bioma (PR.IDX) sobre la tierra, con bordes organicos."""
    shape = tierra.shape
    bio = np.zeros(shape, np.uint8)
    for nombre in PR.ORDEN:
        bio[poligono(nombre, shape)] = PR.IDX[nombre]
    yy, xx = np.ogrid[0:shape[0], 0:shape[1]]
    dentro_barrera = (xx - PR.BARRERA_CENTRO[0]) ** 2 + (yy - PR.BARRERA_CENTRO[1]) ** 2 <= PR.BARRERA_R ** 2
    bio[dentro_barrera] = PR.IDX['islas']

    # Bordes organicos: deformar con ruido (+-14 px baja frecuencia, +-5 px alta)
    from ruido import fbm
    h, w = shape
    dx = fbm(h, w, 160, 3, rng) * 2 * 14 + fbm(h, w, 25, 2, rng) * 2 * 5
    dy = fbm(h, w, 160, 3, rng) * 2 * 14 + fbm(h, w, 25, 2, rng) * 2 * 5
    mx = (np.arange(w, dtype=np.float32)[None, :] + dx).astype(np.float32)
    my = (np.arange(h, dtype=np.float32)[:, None] + dy).astype(np.float32)
    bio_def = cv2.remap(bio, mx, my, interpolation=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
    bio_def[dentro_barrera] = PR.IDX['islas']

    # Tierra sin bioma -> el bioma mas cercano
    sin = bio_def == 0
    if sin.any():
        _, (iy, ix) = ndimage.distance_transform_edt(sin, return_indices=True)
        bio_def = bio_def[iy, ix]
    bio_def[~tierra] = 0
    return bio_def
