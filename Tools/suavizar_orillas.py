#!/usr/bin/env python3
"""Suaviza las orillas del Gran Continente (donde la tierra se junta con el agua, a Z = 0).

Problema: muchas playas estaban planas a 0,5 m y caian de golpe al agua en un solo cuadro del terreno (~8 m),
siguiendo la rejilla de pixeles en escalera: en el juego la orilla salia llena de "dientes" o triangulos.
Arreglo:
  1. Se calcula la distancia de cada punto a la orilla (positiva en tierra, negativa en el agua) y se suaviza:
     asi el contorno de la orilla es una curva y no una escalera.
  2. Cerca de la orilla el terreno sigue una playa con pendiente suave (sube en tierra y baja en el agua),
     y se mezcla poco a poco con el terreno original.
Reescribe GranContinente_Alturas_6351x4827.png. Se puede repetir (parte de una copia _sin_orillas la primera vez).
Lo llama tambien Tools/agua_mapa.py --tallar. Despues: python Tools/agua_mapa.py (contornos del agua) y en Unreal
Tools/EjecutarPython.ps1 -Script Scripts/Python/agua_mapa.py -Argumentos '{"alturas_todo": true}'

Uso: python Tools/suavizar_orillas.py [--vista]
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

SIN_ORILLAS = os.path.join(A.GEN, "GranContinente_Alturas_sin_orillas_6351x4827.png")
PENDIENTE_PLAYA = 0.12     # metros de subida por metro en los primeros metros de playa
ANCHO_PLAYA_M = 16.0
ANCHO_M = 20.0             # hasta donde se suaviza el terreno (luego se mezcla con el original)
MEZCLA_M = 25.0
RAMPA_M = 10.0             # a cada lado de la orilla el terreno es una rampa exacta...
RAMPA_MEZCLA_M = 10.0      # ...que se mezcla con el resto en estos metros
SUAVIZADO_PX = 2.2         # cuanto se redondea el contorno de la orilla


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vista", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(SIN_ORILLAS):
        shutil.copyfile(A.ALTURAS, SIN_ORILLAS)
    v = cv2.imread(SIN_ORILLAS, cv2.IMREAD_UNCHANGED)
    h = A.a_metros(v.astype(np.float32))
    m_px = PR.ESCALA_XY / 100.0

    tierra = (h > 0.0).astype(np.uint8)
    dist = (cv2.distanceTransform(tierra, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - tierra, cv2.DIST_L2, 5)) * m_px
    dist = cv2.GaussianBlur(dist, (0, 0), SUAVIZADO_PX)    # contorno redondeado (sin escalones)

    # Cerca de la orilla, el terreno se suaviza (asi la orilla es una curva y no sigue la rejilla en escalera);
    # lejos se queda como estaba. Los acantilados se conservan: solo se redondea su pie.
    suave = cv2.GaussianBlur(h, (0, 0), SUAVIZADO_PX)
    w = np.clip(1.0 - (np.abs(dist) - ANCHO_M) / MEZCLA_M, 0.0, 1.0)
    nuevo = h * (1 - w) + suave * w
    # Playa: en los primeros metros la tierra sube poco a poco desde el agua (sin escalon)
    cerca = (dist > 0) & (dist < ANCHO_PLAYA_M)
    nuevo = np.where(cerca, np.minimum(nuevo, dist * PENDIENTE_PLAYA + np.maximum(nuevo - 3.0, 0) * dist / ANCHO_PLAYA_M), nuevo)
    # Rampa continua que cruza el nivel del agua (2026-12-04): la altura es proporcional a la distancia a la orilla
    # redondeada, en tierra y en el agua. Antes todos los puntos de la franja quedaban casi iguales (+3 / -5 cm) y el
    # borde del agua caia a mitad de cada cuadro de 8 m: se veia la rejilla en dientes de sierra.
    rampa = dist * PENDIENTE_PLAYA
    w_r = np.clip(1.0 - (np.abs(dist) - RAMPA_M) / RAMPA_MEZCLA_M, 0.0, 1.0)
    w_r = np.where(dist > 0, w_r * (nuevo < rampa + 1.5), w_r)  # en tierra no se rellenan los pies de acantilado
    nuevo = nuevo * (1 - w_r) + rampa * w_r
    # El lado (tierra / agua) lo manda la orilla redondeada (lejos de la linea; junto a ella ya lo hace la rampa)
    lejos = np.abs(dist) > 1.0
    nuevo = np.where(lejos & (dist > 0), np.maximum(nuevo, 0.03), np.where(lejos & (dist < 0), np.minimum(nuevo, -0.05), nuevo))

    cambiado = np.abs(nuevo - h) > 0.01
    ys, xs = np.where(cambiado)
    v2 = v.copy()
    v2[cambiado] = A.a_valor(nuevo)[cambiado]
    cv2.imwrite(A.ALTURAS, v2)
    print("Orillas suavizadas: %.1f km2 cambiados (de media %.2f m)" % (
        cambiado.sum() * m_px ** 2 / 1e6, np.abs(nuevo - h)[cambiado].mean()))
    if a.vista:
        os.makedirs(os.path.join(A.GEN, "vistas"), exist_ok=True)
        # Recorte de una costa cualquiera, antes y despues (relieve sombreado)
        y, x = ys[len(ys) // 3], xs[len(xs) // 3]
        def sombra(hh):
            r = hh[max(0, y - 150):y + 150, max(0, x - 150):x + 150]
            gy, gx = np.gradient(r)
            s = np.clip(128 + 400 * (gx - gy) / m_px, 0, 255).astype(np.uint8)
            s = cv2.cvtColor(s, cv2.COLOR_GRAY2BGR)
            s[r <= 0] = (s[r <= 0] * np.array([1.0, 0.6, 0.3])).astype(np.uint8)
            return cv2.resize(s, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
        cv2.imwrite(os.path.join(A.GEN, "vistas", "orillas.png"), np.hstack([sombra(h), sombra(nuevo)]))


if __name__ == "__main__":
    main()
