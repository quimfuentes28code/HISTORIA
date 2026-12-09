"""Mapa de naturaleza para el juego: que bioma hay en cada sitio, donde hay agua cerca y que zonas estan PROTEGIDAS.

Lo leen (C++) ADispersorSuelo (plantas), AFaunaSalvaje (animales), AClimaMundo (tiempo) y UAmbienteSonoro (sonidos).
Content/DatosJuego/naturaleza.bin:
  "HNA1", ancho, alto y canales (int32), y despues ancho x alto x 5 bytes, fila 0 = norte:
    0 bioma principal (indice de BIOMAS + 1; 0 = mar o nada)   1 segundo bioma
    2 peso del principal (255 = solo ese)                      3 cercania al agua (255 = en la orilla, 0 = a mas de 250 m)
    4 proteccion (255 = ciudad, aldea, casa o camino: ni plantas nuevas ni animales; baja a 0 en un borde suave)
Las zonas protegidas salen de datos_unreal.json (asentamientos), de los planos (SourceAssets/Planos) y de la pagoda.

Uso: python Tools/mapa_naturaleza.py [--vista]
"""

import json
import os
import struct
import sys

import cv2
import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
sys.path.insert(0, os.path.join(RAIZ, "Tools"))
import parametros as PR  # noqa: E402

GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
DESTINO = os.path.join(RAIZ, "Content", "DatosJuego", "naturaleza.bin")

# El orden manda: es el mismo de EBioma en Source/Historia/Public/MapaNaturaleza.h
BIOMAS = ["bosque_este", "bosque_muerto", "canon", "cerezos", "colgante", "cordillera", "desierto", "glaciar", "islas",
          "jungla", "llanura_nevada", "llanura_oeste", "montana_oeste", "pantano", "pinar", "pradera_este", "sabana",
          "taiga", "volcanico"]

ANCHO = 1588
MARGEN_M = 60.0       # borde suave de las zonas protegidas
AGUA_M = 250.0
# Coto de caza (N6): es monte con animales peligrosos, no un pueblo. P2 es la barrera magica de las islas, no un sitio
# construido. Ciudad colgante (O2): aun no existe, pero su centro se guarda.
RADIO_M = {"N6": 250.0, "P2": 0.0, "O2": 900.0, "O4": 1100.0}


def alturas():
    u16 = cv2.imread(os.path.join(GEN, "GranContinente_Alturas_6351x4827.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    return (u16 - 32768.0) / 32768.0 * PR.RANGO_M + PR.ALTURA_CENTRO_M


def proteccion(ancho, alto, m_px):
    """0..1: 1 dentro de un asentamiento, casa o camino."""
    with open(os.path.join(GEN, "datos_unreal.json"), encoding="utf-8") as f:
        datos = json.load(f)
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    xm, ym = (xx + 0.5) * m_px, (yy + 0.5) * m_px
    prot = np.zeros((alto, ancho), np.float32)
    for e in datos["asentamientos"]:
        r = RADIO_M.get(e["id"], max(e["tamano_m"]) * 0.5 + 40.0)
        if r <= 0:
            continue
        d = np.hypot(xm - e["rel_cm"][0] / 100.0, ym - e["rel_cm"][1] / 100.0)
        prot = np.maximum(prot, np.clip(1.0 - (d - r) / MARGEN_M, 0, 1))
    import planos_sin_arboles as PSA
    for mk in PSA.mascaras():
        prot = np.maximum(prot, mk.dentro((xx + 0.5) * m_px, (yy + 0.5) * m_px).astype(np.float32))
    # Puente de las ciudades gemelas y sus accesos
    g = {e["id"]: e for e in datos["asentamientos"]}
    a, b = (np.array(g[k]["rel_cm"]) / 100.0 for k in ("E3", "E4"))
    t = np.clip(((xm - a[0]) * (b[0] - a[0]) + (ym - a[1]) * (b[1] - a[1])) / np.sum((b - a) ** 2), 0, 1)
    d = np.hypot(xm - a[0] - t * (b[0] - a[0]), ym - a[1] - t * (b[1] - a[1]))
    return np.maximum(prot, np.clip(1.0 - (d - 80.0) / MARGEN_M, 0, 1))


def pantano_balsa(forma, m_px):
    """La balsa del pantano es agua en el mapa pintado: sus islitas tambien son pantano."""
    import agua_mapa as AG
    m = np.zeros(forma, np.uint8)
    cv2.fillPoly(m, [(np.array(AG.BALSA, np.float64) * PR.PX_A_VERT * PR.ESPACIADO_M / m_px).round().astype(np.int32)], 1)
    r = int(round(AG.ORILLA_IRREGULAR_M / m_px)) + 2
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(np.float32)


def calcular():
    alt = alturas()
    vy, vx = alt.shape
    ancho, alto = ANCHO, int(round(ANCHO * vy / vx))
    m_px = vx * PR.ESPACIADO_M / ancho
    h = cv2.resize(alt, (ancho, alto), interpolation=cv2.INTER_AREA)
    pesos = []
    for b in BIOMAS:
        m = cv2.imread(os.path.join(GEN, "mascaras_bioma", "Mascara_%s.png" % b), cv2.IMREAD_GRAYSCALE)
        m = cv2.resize(m, (ancho, alto), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        if b == "pantano":
            m = np.maximum(m, pantano_balsa((alto, ancho), m_px))
        if b == "volcanico":      # la cordillera volcanica nueva (diseno de Eric)
            c = cv2.imread(os.path.join(GEN, "T_Volcan.png"), cv2.IMREAD_GRAYSCALE)
            c = cv2.resize(c, (ancho, alto), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
            m = np.maximum(m * 0.5, c * 1.5)
        pesos.append(cv2.GaussianBlur(m, (0, 0), 120.0 / m_px))   # transicion de unos 250 m entre biomas
    pesos = np.stack(pesos, -1)
    orden = np.argsort(-pesos, axis=-1)
    a, b = orden[..., 0], orden[..., 1]
    pa = np.take_along_axis(pesos, a[..., None], -1)[..., 0]
    pb = np.take_along_axis(pesos, b[..., None], -1)[..., 0]
    nada = (pa < 0.12) | (h < -3.0)
    mezcla = np.where(pa + pb > 0, pa / np.maximum(pa + pb, 1e-6), 1.0)
    agua = (h < 0.3).astype(np.uint8)
    with open(os.path.join(GEN, "datos_unreal.json"), encoding="utf-8") as f:
        poza = json.load(f)["poza"]
    cv2.ellipse(agua, (int(poza["centro_rel_cm"][0] / 100 / m_px), int(poza["centro_rel_cm"][1] / 100 / m_px)),
                tuple(int(d / 2 / m_px) for d in poza["diametros_m"]), 0, 0, 360, 1, -1)
    dist = cv2.distanceTransform(1 - agua, cv2.DIST_L2, 5) * m_px
    cerca = np.clip(1.0 - dist / AGUA_M, 0, 1)
    prot = proteccion(ancho, alto, m_px)
    sal = np.zeros((alto, ancho, 5), np.uint8)
    sal[..., 0] = np.where(nada, 0, a + 1)
    sal[..., 1] = np.where(nada | (pb < 0.05), 0, b + 1)
    sal[..., 2] = np.round(np.where(pb < 0.05, 1.0, mezcla) * 255)
    sal[..., 3] = np.round(cerca * 255)
    sal[..., 4] = np.round(prot * 255)
    return sal, h, m_px


def main():
    sal, h, m_px = calcular()
    alto, ancho, _ = sal.shape
    with open(DESTINO, "wb") as f:
        f.write(b"HNA1" + struct.pack("<iii", ancho, alto, 5) + sal.tobytes())
    print("naturaleza.bin: %d x %d (%.0f m por punto), %.1f MB; protegido %.1f %% del mapa"
          % (ancho, alto, m_px, os.path.getsize(DESTINO) / 1e6, (sal[..., 4] > 127).mean() * 100))
    for i, b in enumerate(BIOMAS):
        print("  %-15s %5.1f km2" % (b, (sal[..., 0] == i + 1).sum() * m_px * m_px / 1e6))
    if "--vista" in sys.argv:
        rng = np.random.default_rng(3)
        color = np.vstack([[[70, 50, 30]], rng.integers(60, 235, (len(BIOMAS), 3))]).astype(np.float32)
        v = color[sal[..., 0]] * (sal[..., 2:3] / 255.0) + color[sal[..., 1]] * (1 - sal[..., 2:3] / 255.0)
        v = v * (1 - 0.7 * sal[..., 4:5] / 255.0) + np.array([0, 0, 255.0]) * 0.7 * sal[..., 4:5] / 255.0
        v = v.clip(0, 255).astype(np.uint8)
        for i, b in enumerate(BIOMAS):
            m = (sal[..., 0] == i + 1).astype(np.uint8)
            d = cv2.distanceTransform(m, cv2.DIST_L2, 5)
            y, x = np.unravel_index(d.argmax(), d.shape)
            cv2.putText(v, b, (int(x) - 40, int(y)), 0, 0.5, (0, 0, 0), 3)
            cv2.putText(v, b, (int(x) - 40, int(y)), 0, 0.5, (255, 255, 255), 1)
        ruta = os.path.join(GEN, "vistas", "naturaleza.jpg")
        cv2.imwrite(ruta, v, [cv2.IMWRITE_JPEG_QUALITY, 85])
        print("Vista:", ruta)


if __name__ == "__main__":
    main()
