"""Calcula posiciones de camara para captura.py a partir de pixeles del mapa 2D (2576 x 1932) y alturas sobre el suelo.

Uso: python Tools/tomas_mapa.py  -> imprime el JSON de "tomas" (editar la lista TOMAS)
"""
import json
import os
import sys

import cv2
import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
import parametros as PR  # noqa: E402

GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
H = (cv2.imread(os.path.join(GEN, "GranContinente_Alturas_6351x4827.png"), -1).astype(np.float64) - 32768) / 32768 * PR.RANGO_M + PR.ALTURA_CENTRO_M


def mundo(px, py, sobre_m, absoluta=False):
    vx, vy = px * PR.PX_A_VERT, py * PR.PX_A_VERT
    suelo = float(H[min(int(vy), H.shape[0] - 1), min(int(vx), H.shape[1] - 1)])
    z = sobre_m if absoluta else max(suelo, 0.0) + sobre_m
    return [round(PR.ESQUINA_CM[0] + vx * PR.ESCALA_XY), round(PR.ESQUINA_CM[1] + vy * PR.ESCALA_XY), round(z * 100)]


def toma(nombre, desde, hacia):
    return dict(nombre=nombre, posicion=mundo(*desde), mirar_a=mundo(*hacia))


if __name__ == "__main__":
    TOMAS = [toma(*t) for t in json.loads(sys.argv[1])] if len(sys.argv) > 1 else []
    print(json.dumps(TOMAS))
