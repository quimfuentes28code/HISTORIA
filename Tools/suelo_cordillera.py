#!/usr/bin/env python3
"""Suelo volcanico de la cordillera entre el Oeste y el Norte (Tools/cordillera_volcanica.py).

Por que (2026-12-08): la cordillera nueva seguia pintada con el suelo de antes (sabana beige, nieve en la cresta y
manchas de los volcanes viejos en el color de zona). Aqui se repinta, solo dentro de la cordillera
(generado/cordillera_mascara.png) y con un borde suave de ~150 m:
  - laderas de roca oscura (basalto) y cenizas, mas claras en las crestas;
  - conos de ceniza alrededor de cada volcan, con regueros rojizos (oxido) por los barrancos;
  - fondo de las calderas negro, tierra quemada roja y azufre amarillo alrededor de los pozos de lava;
  - costra negra junto a la lava; caminos mineros y desfiladeros de tierra roja pisada;
  - la meseta de la aldea con hierba seca sobre tierra volcanica, y algo de hierba en las faldas bajas.

Optimizacion: no anade NADA al material ni a la memoria. Solo cambia los pesos de las capas que ya existen
(Ceniza, Roca, RocaRoja, Hierba, Barro) y el color de zona, que son texturas que el juego ya carga.

Despues: en Unreal, Scripts/Python/material_terreno.py (reimporta T_Capas y el color de zona).
Se puede repetir: parte siempre de la copia capas/*_sin_suelo_cordillera.png y ..._sin_suelo_cordillera.jpg
(se crean la primera vez, no van a Git). --desde_actual las vuelve a crear desde lo actual (si otro script, como
generar_todo.py o nieve_pinar.py, ha rehecho las capas).
Uso: python Tools/suelo_cordillera.py [--desde_actual] [--vista]
"""

import argparse
import json
import os
import shutil
import subprocess
import sys

import cv2
import numpy as np
from scipy.spatial import cKDTree

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "Tools"))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
import agua_mapa as A  # noqa: E402
import cordillera_volcanica as CV  # noqa: E402
import ruido as RU  # noqa: E402

GEN = A.GEN
MASCARA = os.path.join(GEN, "cordillera_mascara.png")
COLOR = os.path.join(GEN, "T_GranContinente_ColorBiomas.jpg")
CAPAS = ("Hierba", "SueloBosque", "Arena", "Roca", "RocaRoja", "Nieve", "Barro", "Ceniza", "Hielo")
SUFIJO = "_sin_suelo_cordillera"
KM = CV.KM

# Colores de zona (sRGB 0-255): es lo que se ve de lejos; de cerca manda la textura de cada capa
C_CENIZA = (44, 41, 42)       # basalto y ceniza
C_ROCA = (84, 78, 76)         # crestas de roca mas clara
C_ROJO = (114, 68, 50)       # tierra quemada / oxido / caminos mineros
C_HIERBA = (86, 92, 50)       # hierba seca de la meseta y faldas
C_BARRO = (92, 72, 52)        # caminos pisados
C_AZUFRE = (168, 146, 64)     # azufre junto a los pozos de lava
C_FONDO = (27, 24, 25)        # fondo de las calderas


def suave(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def distancia_caminos(caminos, X, Y):
    """Distancia (m) de cada vertice al camino mas cercano y su ancho (m)."""
    pts, anchos = [], []
    for nombre, lista in caminos.items():
        p = np.array(lista, np.float64)[:, :2] / 1e5          # km
        ancho = CV.ZIGZAG["ancho_m"] if nombre == "aldea_ladera" else CV.ANCHO_CANON
        for a, b in zip(p[:-1], p[1:]):
            n = max(1, int(np.hypot(*(b - a)) / 0.004))
            for k in range(n):
                pts.append(a + (b - a) * k / n)
                anchos.append(ancho)
        pts.append(p[-1])
        anchos.append(ancho)
    arbol = cKDTree(np.array(pts))
    d, i = arbol.query(np.stack([X.ravel(), Y.ravel()], 1), workers=-1)
    return d.reshape(X.shape).astype(np.float32) * 1000.0, np.array(anchos, np.float32)[i].reshape(X.shape)


def copia(ruta, desde_actual):
    base, ext = os.path.splitext(ruta)
    c = base + SUFIJO + ext
    if desde_actual or not os.path.exists(c):
        shutil.copyfile(ruta, c)
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde_actual", action="store_true")
    ap.add_argument("--vista", action="store_true", help="guarda una vista desde arriba en Saved/Historia")
    ap.add_argument("--sin_unreal", action="store_true", help="no pasa capas_material.py ni datos_suelo.py")
    a = ap.parse_args()

    masc = cv2.imread(MASCARA, cv2.IMREAD_GRAYSCALE)
    if masc is None:
        raise SystemExit("Falta %s (python Tools/cordillera_volcanica.py la crea)" % MASCARA)
    x0, y0 = int(CV.ZX0 * KM), int(CV.ZY0 * KM)
    alto, ancho = masc.shape
    x1, y1 = x0 + ancho, y0 + alto
    H = A.a_metros(cv2.imread(A.ALTURAS, cv2.IMREAD_UNCHANGED)[y0:y1, x0:x1].astype(np.float32))
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    X, Y = CV.ZX0 + xx / KM, CV.ZY0 + yy / KM
    rng = np.random.default_rng(20261208)
    datos = json.load(open(CV.DATOS, encoding="utf-8"))

    # --- Rasgos del relieve -----------------------------------------------------------------------------------
    Hs = cv2.GaussianBlur(H, (0, 0), 1.2)
    gy, gx = np.gradient(Hs, CV.ESP)
    pend = np.degrees(np.arctan(np.hypot(gx, gy)))
    relieve = Hs - cv2.GaussianBlur(Hs, (0, 0), 9.0)                       # >0 cresta, <0 barranco (~70 m)
    cresta = suave(relieve / 14.0)
    barranco = suave(-relieve / 10.0)
    n1 = RU.fbm(alto, ancho, 0.35 * KM, 4, rng)                            # manchas de ~350 m
    n2 = RU.fbm(alto, ancho, 0.06 * KM, 3, rng)                            # manchas de ~60 m
    alto_rel = suave((H - 900.0) / 900.0)                                  # cuanto mas alto, mas roca desnuda

    # --- Volcanes ---------------------------------------------------------------------------------------------
    cono = np.zeros_like(H)
    caldera = np.zeros_like(H)
    pozo_borde = np.zeros_like(H)
    for vo in CV.VOLCANES:
        cx, cy = vo["c"]
        r = np.hypot(X - cx, Y - cy)
        R = vo["r"]
        q = r / R
        cono = np.maximum(cono, (1.0 - suave((r - R) / vo["cono"])) * (r >= R * 0.95))
        caldera = np.maximum(caldera, 1.0 - suave((q - CV.SUELO_CALDERA) / 0.12))
        pozo_borde = np.maximum(pozo_borde, np.exp(-((q - CV.POZO * 1.35) / (CV.POZO * 0.35)) ** 2))

    lava = cv2.imread(os.path.join(GEN, "T_Lava.png"), cv2.IMREAD_GRAYSCALE)
    lava = cv2.resize(lava, (lava.shape[1] * 2, lava.shape[0] * 2), interpolation=cv2.INTER_LINEAR)
    lava = lava[y0:y1, x0:x1].astype(np.float32) / 255.0
    cerca_lava = cv2.GaussianBlur((lava > 0.1).astype(np.float32), (0, 0), 14.0)   # ~110 m alrededor

    d_cam, a_cam = distancia_caminos(datos["caminos"], X, Y)
    camino = 1.0 - suave((d_cam - a_cam * 0.5) / 12.0)                     # suelo del camino y 12 m de orilla
    zigzag = camino * (a_cam < 30)

    mx, my = CV.MESETA["c"]
    meseta = 1.0 - suave((np.hypot((X - mx) / CV.MESETA["rx"], (Y - my) / CV.MESETA["ry"]) - 0.92) / 0.15)

    # --- Pesos de las capas -----------------------------------------------------------------------------------
    w = {c: np.zeros_like(H) for c in CAPAS}
    w["Ceniza"] = 0.55 + 0.25 * n1 + 0.9 * cono * (1.0 - cresta * 0.5) + 1.2 * caldera
    w["Roca"] = np.clip(0.25 + 0.8 * cresta + 0.6 * alto_rel + 0.2 * n2, 0.0, None) * (1.0 - caldera * 0.8)
    w["RocaRoja"] = (np.clip(0.55 * barranco * cono + 0.25 * suave((n1 - 0.25) / 0.3) * cono, 0, None)
                     + 0.8 * pozo_borde * caldera)
    # Hierba: faldas bajas, poco empinadas y lejos de los conos; y la meseta de la aldea
    falda = suave((650.0 - H) / 350.0) * (1.0 - suave((pend - 22.0) / 12.0)) * (1.0 - cono)
    w["Hierba"] = np.clip(falda * (0.6 + 0.6 * n1 + 0.3 * n2), 0.0, None)
    w["Hierba"] = w["Hierba"] * (1 - meseta) + meseta * np.clip(0.75 + 0.35 * n1 + 0.25 * n2, 0.2, None)
    w["Ceniza"] = w["Ceniza"] * (1 - meseta * 0.75)
    w["Roca"] = w["Roca"] * (1 - meseta * 0.8)
    # Costra negra junto a la lava
    w["Ceniza"] += 2.5 * cerca_lava
    # Caminos: tierra roja pisada (los desfiladeros) y barro en el zigzag de la aldea
    for c in CAPAS:
        w[c] *= (1.0 - camino * 0.85)
    w["RocaRoja"] += camino * (1.0 - zigzag) * (0.9 + 0.2 * n2)
    w["Ceniza"] += camino * (1.0 - zigzag) * 0.25
    w["Barro"] += zigzag * 0.7
    w["RocaRoja"] += zigzag * 0.4
    suma = sum(w.values()) + 1e-6
    for c in CAPAS:
        w[c] /= suma

    # --- Color de zona (lo que se ve de lejos) ----------------------------------------------------------------
    col = np.zeros(H.shape + (3,), np.float32)
    for c, rgb in (("Ceniza", C_CENIZA), ("Roca", C_ROCA), ("RocaRoja", C_ROJO), ("Hierba", C_HIERBA), ("Barro", C_BARRO)):
        col += w[c][..., None] * np.array(rgb, np.float32)
    fondo = caldera * (1.0 - pozo_borde) * (1.0 - camino)
    col = col * (1 - fondo[..., None] * 0.6) + np.array(C_FONDO, np.float32) * fondo[..., None] * 0.6
    azufre = (pozo_borde * caldera * suave((n2 + 0.1) / 0.4) * 0.55)[..., None]
    col = col * (1 - azufre) + np.array(C_AZUFRE, np.float32) * azufre
    col *= (1.0 + 0.14 * n1 + 0.06 * n2 + meseta * (0.22 * n1 + 0.12 * n2))[..., None]   # variacion de tono
    col = np.clip(col, 0, 255)
    # La capa Roca lleva cesped (el dispersor y el material ponen hierba en un 30 % de la roca): en la cordillera su
    # sitio lo ocupa la ceniza. El color de zona de las crestas (mas claro) ya esta calculado arriba y se conserva.
    w["Ceniza"] += w["Roca"]
    w["Roca"] = np.zeros_like(H)

    # --- Mezcla con lo de alrededor (borde suave) -------------------------------------------------------------
    dentro = masc > 127
    m = cv2.GaussianBlur(dentro.astype(np.float32), (0, 0), 7.0)
    m = suave(m * 1.6 - 0.1)

    # El bioma volcanico viejo (un rectangulo de ceniza alrededor de los volcanes antiguos) se borra fuera de la
    # cordillera: debajo se pone lo que hay alrededor (rellenado desde sus bordes) y encima una lluvia de ceniza
    # que se va aclarando con la distancia a la cordillera (~1,6 km, con bordes irregulares).
    viejo = cv2.imread(os.path.join(GEN, "mascaras_bioma", "Mascara_volcanico.png"), cv2.IMREAD_GRAYSCALE)
    viejo = cv2.resize(viejo, (viejo.shape[1] * 2, viejo.shape[0] * 2), interpolation=cv2.INTER_LINEAR)[y0:y1, x0:x1]
    viejo = cv2.GaussianBlur((viejo > 60).astype(np.float32), (0, 0), 3.0)
    hueco = cv2.dilate((viejo > 0.02).astype(np.uint8), np.ones((25, 25), np.uint8))   # lo que se rellena
    v2 = suave(cv2.GaussianBlur((hueco > 0).astype(np.float32), (0, 0), 6.0) * 1.5)
    d_cord = cv2.distanceTransform((~dentro).astype(np.uint8), cv2.DIST_L2, 5) * CV.ESP        # m
    lluvia = suave(1.0 - d_cord / 1600.0 + 0.45 * n1 + 0.15 * n2) * 0.85
    RED = 4

    def rellenar(img8):
        """Rellena el hueco desde sus bordes (a 1/4 de resolucion) y lo devuelve a tamano completo, en 0..1."""
        peq = cv2.resize(img8, (ancho // RED, alto // RED), interpolation=cv2.INTER_AREA)
        h = cv2.resize(hueco, (ancho // RED, alto // RED), interpolation=cv2.INTER_NEAREST)
        r = cv2.inpaint(peq, h, 12, cv2.INPAINT_TELEA)
        return cv2.resize(r, (ancho, alto), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0

    LLUVIA_PESOS = {"Ceniza": 0.75, "Roca": 0.25}
    for c in CAPAS:
        ruta = os.path.join(GEN, "capas", "Capa_%s.png" % c)
        orig = cv2.imread(copia(ruta, a.desde_actual), cv2.IMREAD_GRAYSCALE)
        img = orig.copy()
        trozo = orig[y0:y1, x0:x1].astype(np.float32) / 255.0
        fuera = rellenar(orig[y0:y1, x0:x1].copy()) * (1 - lluvia) + LLUVIA_PESOS.get(c, 0.0) * lluvia
        trozo = trozo * (1 - v2) + fuera * v2
        img[y0:y1, x0:x1] = (np.clip(trozo * (1 - m) + w[c] * m, 0, 1) * 255.0 + 0.5).astype(np.uint8)
        cv2.imwrite(ruta, img)

    cb = cv2.imread(copia(COLOR, a.desde_actual))
    alto_h, ancho_h = cv2.imread(A.ALTURAS, cv2.IMREAD_UNCHANGED).shape[:2]
    sx, sy = cb.shape[1] / ancho_h, cb.shape[0] / alto_h
    cx0, cx1, cy0, cy1 = int(round(x0 * sx)), int(round(x1 * sx)), int(round(y0 * sy)), int(round(y1 * sy))
    tam = (cx1 - cx0, cy1 - cy0)
    trozo = cb[cy0:cy1, cx0:cx1].astype(np.float32)
    # Rellenar el hueco del color a la resolucion de los vertices y conservar el grano fino del color original
    base_v = cv2.resize(cb[cy0:cy1, cx0:cx1], (ancho, alto), interpolation=cv2.INTER_AREA)
    relleno = np.stack([rellenar(base_v[..., k].copy()) for k in range(3)], -1) * 255.0
    ceniza_lluvia = np.array(C_CENIZA[::-1], np.float32) * 1.25 * (1.0 + 0.1 * n2)[..., None]
    fuera = relleno * (1 - lluvia[..., None]) + ceniza_lluvia * lluvia[..., None]
    v2_c = cv2.resize(v2, tam, interpolation=cv2.INTER_LINEAR)[..., None]
    grano = trozo - cv2.GaussianBlur(trozo, (0, 0), 4.0)                           # detalle fino de la textura
    fuera_c = cv2.resize(fuera, tam, interpolation=cv2.INTER_LINEAR) + grano * 0.5
    trozo = trozo * (1 - v2_c) + fuera_c * v2_c
    col_c = cv2.resize(col, tam, interpolation=cv2.INTER_LINEAR)[..., ::-1]     # a BGR
    m_c = cv2.resize(m, tam, interpolation=cv2.INTER_LINEAR)[..., None]
    cb[cy0:cy1, cx0:cx1] = np.clip(trozo * (1 - m_c) + col_c * m_c, 0, 255).astype(np.uint8)
    cv2.imwrite(COLOR, cb, [cv2.IMWRITE_JPEG_QUALITY, 92])

    # Mascara de la cordillera para el material (a la resolucion de T_Capas, la mitad que los vertices): en sus
    # laderas la roca toma el color de zona (basalto oscuro) en vez del color propio de la roca.
    # Va en un canal libre de T_Capas_F (Tools/generador_mapa/capas_material.py): el material ya lee esa textura.
    volcan = np.zeros((alto_h, ancho_h), np.float32)
    volcan[y0:y1, x0:x1] = m
    volcan = cv2.resize(volcan, ((ancho_h + 1) // 2, (alto_h + 1) // 2), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(GEN, "T_Volcan.png"), (np.clip(volcan, 0, 1) * 255.0 + 0.5).astype(np.uint8))

    km2 = (m > 0.5).sum() * CV.ESP ** 2 / 1e6
    print("Suelo volcanico: %.1f km2 repintados" % km2)
    for c in ("Ceniza", "Roca", "RocaRoja", "Hierba", "Barro"):
        print("  %-9s %4.1f %%" % (c, 100.0 * (w[c] * m).sum() / max(m.sum(), 1)))

    if a.vista:
        v = cv2.resize(cb[cy0:cy1, cx0:cx1], (tam[0] // 3, tam[1] // 3), interpolation=cv2.INTER_AREA)
        sombra = cv2.resize(np.clip(1.0 + (gx - gy) * 0.9, 0.35, 1.6), (v.shape[1], v.shape[0]))
        os.makedirs(os.path.join(RAIZ, "Saved", "Historia"), exist_ok=True)
        cv2.imwrite(os.path.join(RAIZ, "Saved", "Historia", "suelo_cordillera.png"),
                    np.clip(v * sombra[..., None], 0, 255).astype(np.uint8))

    if not a.sin_unreal:
        for s in ("capas_material.py", "datos_suelo.py"):
            subprocess.run([sys.executable, os.path.join(RAIZ, "Tools", "generador_mapa", s)], check=True)


if __name__ == "__main__":
    main()
