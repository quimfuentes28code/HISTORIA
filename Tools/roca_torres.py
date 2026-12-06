"""Roca en las paredes de las montanas torre (zona de los cerezos, al noreste, junto a la cascada).

Por que (2026-12-06): despues de suavizar_torres.py las paredes ya no eran triangulos, pero se pintaban de hierba
y parecian conos de cesped. Aqui, dentro de la zona de las torres, donde la pendiente pasa de ~34 grados el suelo
pasa a la capa Roca (con una transicion suave hasta ~46 grados). Las cimas y las faldas se quedan como estaban.
Se puede repetir: la roca nueva es el maximo entre la que habia y la de la pendiente.
Despues: python Tools/generador_mapa/capas_material.py y, en Unreal, Scripts/Python/material_terreno.py.
OJO: si se vuelve a pasar generar_todo.py o nieve_pinar.py, hay que volver a pasar este script.
Uso: python Tools/roca_torres.py [--desde 34] [--hasta 46]
"""

import argparse
import os
import shutil
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
import parametros as PR  # noqa: E402

GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
ALTURAS = os.path.join(GEN, "GranContinente_Alturas_6351x4827.png")
CAPAS = ("Hierba", "SueloBosque", "Arena", "Roca", "RocaRoja", "Nieve", "Barro", "Ceniza", "Hielo")
ZONA_PX = (1985, 640, 2400, 1060)   # la misma zona que suavizar_torres.py (px del mapa 2D)


def a_metros(v):
    return ((v.astype(np.float32) - 32768.0) * PR.ESCALA_Z / 128.0 + PR.POS_Z_CM) / 100.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", type=float, default=34.0)
    ap.add_argument("--hasta", type=float, default=46.0)
    a = ap.parse_args()
    k = PR.PX_A_VERT
    x0, y0, x1, y1 = (int(c * k) for c in ZONA_PX)
    h = a_metros(cv2.imread(ALTURAS, cv2.IMREAD_UNCHANGED)[y0:y1 + 1, x0:x1 + 1])
    gy, gx = np.gradient(cv2.GaussianBlur(h, (0, 0), 1.0), PR.ESPACIADO_M)
    pend = np.degrees(np.arctan(np.hypot(gx, gy)))
    roca_nueva = np.clip((pend - a.desde) / (a.hasta - a.desde), 0.0, 1.0)
    roca_nueva = cv2.GaussianBlur(roca_nueva, (0, 0), 1.5)
    # borde suave del rectangulo
    alto, ancho = roca_nueva.shape
    yy, xx = np.mgrid[0:alto, 0:ancho]
    borde = np.minimum.reduce([xx, yy, ancho - 1 - xx, alto - 1 - yy]).astype(np.float32)
    roca_nueva *= np.clip(borde / 40.0, 0.0, 1.0)

    capas = {}
    for c in CAPAS:
        ruta = os.path.join(GEN, "capas", "Capa_%s.png" % c)
        copia = ruta.replace(".png", "_sin_roca_torres.png")
        if not os.path.exists(copia):
            shutil.copyfile(ruta, copia)
        capas[c] = cv2.imread(ruta, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    trozo = {c: capas[c][y0:y1 + 1, x0:x1 + 1] for c in CAPAS}
    roca = np.maximum(trozo["Roca"], roca_nueva)
    otras = sum(trozo[c] for c in CAPAS if c != "Roca")
    libre = np.clip(1.0 - roca, 0.0, 1.0)
    factor = np.where(otras > 1e-4, libre / np.maximum(otras, 1e-4), 0.0)
    for c in CAPAS:
        capas[c][y0:y1 + 1, x0:x1 + 1] = roca if c == "Roca" else trozo[c] * factor
    for c in CAPAS:
        cv2.imwrite(os.path.join(GEN, "capas", "Capa_%s.png" % c), (np.clip(capas[c], 0, 1) * 255 + 0.5).astype(np.uint8))
    print("Roca en las torres: %.2f km2 de pared" % ((roca_nueva > 0.5).sum() * PR.ESPACIADO_M ** 2 / 1e6))


if __name__ == "__main__":
    main()
