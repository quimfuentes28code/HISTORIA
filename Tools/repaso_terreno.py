#!/usr/bin/env python3
"""Repaso de todo el relieve del Gran Continente: quita los "pinchos" y las aristas en dientes de sierra.

El terreno tiene un vertice cada 7,9 m. Los detalles mas pequenos que unos pocos vertices (crestas en V de las
laderas de los volcanes, escalones de orillas y canones...) no se pueden dibujar bien con esa rejilla: salen como
triangulos y sierras. Este repaso separa el relieve en dos partes:
  - la forma grande (media suave de unos 16 m), que no se toca;
  - el detalle fino: se deja tal cual lo suave (menos de ~1,2 m) y se comprime lo brusco (crestas y pozos
    afilados), como haria la erosion. Despues se redondean un poco las aristas que queden.
Las montanas torre de los cerezos (que tienen paredes a proposito) llevan su propio alisado: cima, borde y pared se
redondean a una escala que la rejilla si sabe dibujar (ver alisar_torres).

Se puede repetir: siempre parte de la copia generado/..._sin_repaso (se crea la primera vez; no va a Git: si falta,
sacala del commit e04ad08 con `git show e04ad08:<ruta del PNG de alturas> | git lfs smudge > <copia>`).
Deja tambien generado/..._sin_cauces (para Tools/lava_mapa.py --cauces, que va despues).
Despues: python Tools/lava_mapa.py --cauces, capas_material.py, datos_suelo.py y en Unreal las alturas
(agua_mapa.py con {"alturas_todo": true, "solo_alturas": true}) y pegar_arboles.py.

Uso: python Tools/repaso_terreno.py [--vista]
"""

import argparse
import json
import os
import shutil
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "Tools"))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
import agua_mapa as A  # noqa: E402
import parametros as PR  # noqa: E402

SIN_REPASO = A.ALTURAS.replace("_Alturas_", "_Alturas_sin_repaso_")
SIN_CAUCES = A.ALTURAS.replace("_Alturas_", "_Alturas_sin_cauces_")
TORRES_PX = (1985, 640, 2400, 1060)   # la zona de suavizar_torres.py (px del mapa 2D)

SIGMA_FORMA = 2.0      # vertices: lo que es "forma grande"
LIMITE_M = 1.2         # detalle fino que se deja tal cual; lo que pasa de aqui se comprime
REDONDEO = 0.7         # vertices: redondeo final de aristas
CAMBIO_MAX_M = 8.0     # el repaso nunca sube ni baja un punto mas de esto (y nada en costas y mar)


def repasar(h):
    forma = cv2.GaussianBlur(h, (0, 0), SIGMA_FORMA)
    fino = h - forma
    # compresion suave: lo pequeno igual, lo grande tiende a LIMITE_M * 1.6 como mucho
    L = LIMITE_M
    fino_c = np.where(np.abs(fino) <= L, fino, np.sign(fino) * (L + 0.6 * L * np.tanh((np.abs(fino) - L) / (0.6 * L))))
    r = forma + fino_c
    r = cv2.GaussianBlur(r, (0, 0), REDONDEO)
    # Las costas y acantilados del mar son caidas grandes y legitimas: alli no se toca (si no, el desenfoque
    # "derrama" la caida del mar sobre la playa). Peso 0 en el mar y cerca de el, 1 tierra adentro.
    tierra = (h > 1.0).astype(np.uint8)
    tierra = cv2.erode(tierra, np.ones((9, 9), np.uint8))
    peso = cv2.GaussianBlur(tierra.astype(np.float32), (0, 0), 3.0)
    # Y el cambio nunca pasa de unos metros (compresion suave): quita pinchos, no montanas
    d = r - h
    d = CAMBIO_MAX_M * np.tanh(d / CAMBIO_MAX_M)
    return (h + d * peso).astype(np.float32)

REDONDEO_TORRES = 2.4  # vertices (~19 m): radio del borde de las torres. Con menos vuelven los triangulos


def alisar_torres(h, rect, poza):
    """Torres con el borde liso (2026-12-07). Sus paredes cambian de llano a 70 grados en un solo vertice y llevaban
    surcos de 1-2 vertices: la rejilla los dibuja como triangulos. Se redondea todo lo empinado y su entorno. El
    redondeo se come un poco la cima, asi que se devuelve despues la altura perdida, tambien en suave."""
    x0, y0, x1, y1 = rect
    b = 40
    X0, Y0 = max(0, x0 - b), max(0, y0 - b)
    X1, Y1 = min(h.shape[1], x1 + b), min(h.shape[0], y1 + b)
    t = h[Y0:Y1, X0:X1]
    gy, gx = np.gradient(t, PR.ESPACIADO_M)
    empinado = (np.hypot(gx, gy) > 0.8).astype(np.uint8)          # mas de ~39 grados
    disco = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    peso = cv2.dilate(empinado, disco).astype(np.float32)
    seco = cv2.erode((t > 1.0).astype(np.uint8), np.ones((13, 13), np.uint8))   # ni costa ni mar
    yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
    px, py, rx, ry = poza
    seco[((xx - px) / (rx * 1.35)) ** 2 + ((yy - py) / (ry * 1.35)) ** 2 < 1.0] = 0   # ni la poza
    marco = np.zeros_like(peso)
    marco[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = 1.0
    peso = cv2.GaussianBlur(peso * seco * marco, (0, 0), 3.0)
    peso *= cv2.GaussianBlur(seco.astype(np.float32), (0, 0), 1.5)
    s = cv2.GaussianBlur(t, (0, 0), REDONDEO_TORRES)
    s += 0.5 * cv2.GaussianBlur(t - s, (0, 0), REDONDEO_TORRES * 1.6)
    r = h.copy()
    r[Y0:Y1, X0:X1] = t + (s - t) * peso
    return r


# Estrecho entre las Ciudades Gemelas (2026-12-07): en el mapa dibujado las separa el mar y las une un puente, pero el
# relieve generado las dejaba unidas por una lengua de tierra de 350 m. Eje del canal en vertices del landscape.
ESTRECHO = [(6040, 2892), (6082, 2884), (6108, 2880), (6134, 2876), (6162, 2866), (6200, 2868)]
ESTRECHO_FONDO_M = -16.0
ESTRECHO_MEDIO = 13.0     # vertices del centro al pie de la orilla (7,9 m cada uno)
ESTRECHO_TALUD = 0.80     # subida de la orilla: metros por metro


def abrir_estrecho(h):
    """Abre el canal de mar: fondo llano, orillas en cuesta y borde de arriba redondeado. Solo baja el terreno."""
    xs, ys = [p[0] for p in ESTRECHO], [p[1] for p in ESTRECHO]
    x0, x1, y0, y1 = min(xs) - 60, max(xs) + 60, min(ys) - 60, max(ys) + 60
    eje = np.full((y1 - y0, x1 - x0), 255, np.uint8)
    cv2.polylines(eje, [np.array([(x - x0, y - y0) for x, y in ESTRECHO], np.int32)], False, 0, 1)
    d = cv2.GaussianBlur(cv2.distanceTransform(eje, cv2.DIST_L2, cv2.DIST_MASK_PRECISE), (0, 0), 2.0)
    d += (A.ruido_suave(d.shape, 14, np.random.default_rng(28)) - 0.5) * 5.0     # orilla irregular, sin sierras
    canal = ESTRECHO_FONDO_M + np.maximum(0.0, d - ESTRECHO_MEDIO) * PR.ESPACIADO_M * ESTRECHO_TALUD
    z = h[y0:y1, x0:x1]
    k = 10.0                                                                      # minimo suave: sin arista arriba
    t = np.clip(0.5 + 0.5 * (canal - z) / k, 0.0, 1.0)
    h[y0:y1, x0:x1] = np.minimum(z, canal * (1 - t) + z * t - k * t * (1 - t) * (t < 1.0))
    return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vista", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(SIN_REPASO):
        shutil.copyfile(A.ALTURAS, SIN_REPASO)
        print("Copia sin repaso:", SIN_REPASO)
    v = cv2.imread(SIN_REPASO, cv2.IMREAD_UNCHANGED)
    h = A.a_metros(v.astype(np.float32))
    nuevo = repasar(h)
    # Zona de las torres: su propio alisado en vez del general (con transicion suave en el borde)
    k = PR.PX_A_VERT
    x0, y0, x1, y1 = (int(c * k) for c in TORRES_PX)
    peso = np.zeros(h.shape, np.float32)
    peso[max(0, y0):y1, max(0, x0):x1] = 1.0
    peso = cv2.GaussianBlur(peso, (0, 0), 12.0)
    with open(os.path.join(A.GEN, "datos_unreal.json"), encoding="utf-8") as f:
        pz = json.load(f)["poza"]
    e = PR.ESPACIADO_M
    poza = (pz["centro_rel_cm"][0] / 100 / e, pz["centro_rel_cm"][1] / 100 / e,
            pz["diametros_m"][0] / 2 / e, pz["diametros_m"][1] / 2 / e)
    torres = alisar_torres(h, (max(0, x0), max(0, y0), min(x1, h.shape[1]), min(y1, h.shape[0])), poza)
    nuevo = nuevo * (1.0 - peso) + torres * peso
    nuevo = abrir_estrecho(nuevo)
    dif = nuevo - h
    print("Repaso: cambio medio %.2f m, 99%% de los puntos < %.2f m, maximo %.1f m" % (
        float(np.abs(dif).mean()), float(np.percentile(np.abs(dif), 99)), float(np.abs(dif).max())))
    salida = A.a_valor(nuevo)
    cv2.imwrite(A.ALTURAS, salida)
    cv2.imwrite(SIN_CAUCES, salida)
    print("->", A.ALTURAS)
    if a.vista:
        d = os.path.join(A.GEN, "vistas")
        os.makedirs(d, exist_ok=True)
        for nombre, m in (("repaso_antes", h), ("repaso_despues", nuevo)):
            gy, gx = np.gradient(m, PR.ESPACIADO_M)
            s = np.clip(128 + 90 * (-gx - gy) * 0.7 / np.sqrt(1 + gx * gx + gy * gy), 0, 255).astype(np.uint8)
            cv2.imwrite(os.path.join(d, nombre + ".png"), s)


if __name__ == "__main__":
    main()
