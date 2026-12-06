#!/usr/bin/env python3
"""Repaso de todo el relieve del Gran Continente: quita los "pinchos" y las aristas en dientes de sierra.

El terreno tiene un vertice cada 7,9 m. Los detalles mas pequenos que unos pocos vertices (crestas en V de las
laderas de los volcanes, escalones de orillas y canones...) no se pueden dibujar bien con esa rejilla: salen como
triangulos y sierras. Este repaso separa el relieve en dos partes:
  - la forma grande (media suave de unos 16 m), que no se toca;
  - el detalle fino: se deja tal cual lo suave (menos de ~1,2 m) y se comprime lo brusco (crestas y pozos
    afilados), como haria la erosion. Despues se redondean un poco las aristas que queden.
Las montanas torre de los cerezos (que tienen paredes a proposito) no se tocan.

Se puede repetir: siempre parte de la copia generado/..._sin_repaso (se crea la primera vez; no va a Git: si falta,
sacala del commit e04ad08 con `git show e04ad08:<ruta del PNG de alturas> | git lfs smudge > <copia>`).
Deja tambien generado/..._sin_cauces (para Tools/lava_mapa.py --cauces, que va despues).
Despues: python Tools/lava_mapa.py --cauces, capas_material.py, datos_suelo.py y en Unreal las alturas
(agua_mapa.py con {"alturas_todo": true, "solo_alturas": true}) y pegar_arboles.py.

Uso: python Tools/repaso_terreno.py [--vista]
"""

import argparse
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
    # Zona de las torres: sin tocar (con transicion suave en el borde)
    k = PR.PX_A_VERT
    x0, y0, x1, y1 = (int(c * k) for c in TORRES_PX)
    peso = np.zeros(h.shape, np.float32)
    peso[max(0, y0):y1, max(0, x0):x1] = 1.0
    peso = cv2.GaussianBlur(peso, (0, 0), 12.0)
    nuevo = nuevo * (1.0 - peso) + h * peso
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
