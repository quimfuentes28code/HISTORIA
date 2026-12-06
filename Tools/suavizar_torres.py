"""Acantilados naturales en las torres de roca de la zona de los cerezos (noreste, junto a la cascada).

Por que (2026-12-05): el generador hace alli "torres karsticas" de 150-240 m con paredes verticales. Con un punto
del terreno cada 7,9 m, una pared vertical se dibuja con triangulos enormes y estirados: se veian caras
triangulares, como de papel doblado, en vez de un acantilado.
Que hace, solo en esa zona:
  1. Limita las paredes a un angulo maximo (~72 grados) rellenando su pie con un talud de roca, como en un
     acantilado de verdad. La cima y el borde no bajan.
  2. Da forma a la pared: vetas horizontales (estratos) y canales verticales, para que tenga relieve.
La primera vez guarda el original (GranContinente_Alturas_sin_torres_*.png, no va a Git) y siempre parte de el.
Guarda el rectangulo cambiado en generado/torres.json para copiarlo al landscape:
  Tools/EjecutarPython.ps1 -Script Scripts/Python/copiar_alturas.py -Argumentos '{"json": "torres.json"}'
Uso: python Tools/suavizar_torres.py [--angulo 62] [--vista]
"""

import argparse
import json
import math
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
ORIGINAL = os.path.join(GEN, "GranContinente_Alturas_sin_torres_6351x4827.png")
# Zona de las torres, en px del mapa 2D (x0, y0, x1, y1): cerezos al este de x = 2000
ZONA_PX = (1985, 640, 2400, 1060)


def a_metros(v):
    return ((v.astype(np.float32) - 32768.0) * PR.ESCALA_Z / 128.0 + PR.POS_Z_CM) / 100.0


def a_valor(m):
    return np.clip((m * 100.0 - PR.POS_Z_CM) * 128.0 / PR.ESCALA_Z + 32768.0, 0, 65535).round().astype(np.uint16)


def pendiente(h):
    gy, gx = np.gradient(h, PR.ESPACIADO_M)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def desmoronar(h, angulo, vueltas, mascara):
    """Limita la pendiente rellenando el pie de la pared (no rebaja la cima): cada punto sube hasta quedar como
    mucho al angulo dado por debajo de sus vecinos. La cima y el borde del acantilado se quedan como estaban."""
    talud = math.tan(math.radians(angulo)) * PR.ESPACIADO_M
    vecinos = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
               (-1, -1, 1.414), (1, 1, 1.414), (-1, 1, 1.414), (1, -1, 1.414)]
    # Saltos de caballo: con solo 8 vecinos el talud sale octogonal, con rayas
    vecinos += [(dy, dx, math.hypot(dy, dx)) for dy, dx in ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1))]
    base = h.copy()
    for v in range(vueltas):
        tope = h.copy()
        for dy, dx, dist in vecinos:
            tope = np.maximum(tope, np.roll(np.roll(h, dy, 0), dx, 1) - talud * dist)
        nuevo = base + (tope - base) * mascara
        cambio = float(np.abs(nuevo - h).max())
        h = nuevo
        if cambio < 0.05:
            break
    print("  %d vueltas; pendiente maxima %.0f grados" % (v + 1, pendiente(h).max()))
    return h


def ruido(forma, celda, rng):
    peq = rng.standard_normal((forma[0] // celda + 3, forma[1] // celda + 3)).astype(np.float32)
    return cv2.resize(peq, (forma[1], forma[0]), interpolation=cv2.INTER_CUBIC)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--angulo", type=float, default=72.0)
    ap.add_argument("--vueltas", type=int, default=60)
    ap.add_argument("--vista", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(ORIGINAL):
        shutil.copyfile(ALTURAS, ORIGINAL)
    v = cv2.imread(ORIGINAL, cv2.IMREAD_UNCHANGED)
    k = PR.PX_A_VERT
    x0, y0 = int(ZONA_PX[0] * k), int(ZONA_PX[1] * k)
    x1, y1 = min(int(ZONA_PX[2] * k), v.shape[1] - 1), min(int(ZONA_PX[3] * k), v.shape[0] - 1)
    h0 = a_metros(v[y0:y1 + 1, x0:x1 + 1])
    h = h0.copy()
    p0 = pendiente(h0)
    print("Zona %s vertices, pendiente maxima antes: %.0f grados, puntos de mas de 65: %d" % (
        (x0, y0, x1, y1), p0.max(), int((p0 > 65).sum())))

    # Solo se toca tierra firme cerca de las paredes (no la costa ni el agua)
    disco = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))
    pared = cv2.dilate((p0 > 50).astype(np.uint8), disco).astype(np.float32)
    pared = cv2.GaussianBlur(pared, (0, 0), 6.0) * (h0 > 3.0)
    # Borde suave del rectangulo para que no haya escalon con lo de fuera
    marco = np.ones_like(h)
    b = 20
    rampa = np.linspace(0, 1, b, dtype=np.float32)
    marco[:b] *= rampa[:, None]
    marco[-b:] *= rampa[::-1, None]
    marco[:, :b] *= rampa[None, :]
    marco[:, -b:] *= rampa[None, ::-1]
    mascara = pared * marco

    rng = np.random.default_rng(23)
    h = desmoronar(h, a.angulo, a.vueltas, mascara)
    # Pie de la pared irregular (salientes y entrantes), sin tocar la cima
    talud_nuevo = np.clip((h - h0) / 20.0, 0.0, 1.0)
    suave = cv2.GaussianBlur(h, (0, 0), 1.5)
    h = h + (suave - h) * talud_nuevo
    h += (ruido(h.shape, 5, rng) * 4.0 + ruido(h.shape, 2, rng) * 1.5) * talud_nuevo * mascara

    # Relieve de la pared: estratos (vetas horizontales cada ~11 m) y canales verticales
    p = pendiente(h)
    en_pared = np.clip((p - 35.0) / 20.0, 0.0, 1.0) * mascara
    estratos = 2.5 * np.sin(h / 12.0 * 2 * math.pi + ruido(h.shape, 30, rng) * 1.5)
    # canales verticales: surcos de ~15-25 m que bajan por la pared (la lluvia y los desprendimientos)
    canales = -np.abs(ruido(h.shape, 2, rng)) * 4.0 - np.abs(ruido(h.shape, 4, rng)) * 5.0
    h += (estratos + canales) * en_pared
    h = cv2.GaussianBlur(h, (0, 0), 0.6) * mascara + h * (1 - mascara)

    p1 = pendiente(h)
    print("Despues: pendiente maxima %.0f grados, puntos de mas de 65: %d" % (p1.max(), int((p1 > 65).sum())))
    v[y0:y1 + 1, x0:x1 + 1] = a_valor(h)
    cv2.imwrite(ALTURAS, v)
    with open(os.path.join(GEN, "torres.json"), "w", encoding="utf-8") as f:
        json.dump({"rectangulo": [x0, y0, x1, y1]}, f)
    print("Guardado %s; rectangulo %s" % (ALTURAS, [x0, y0, x1, y1]))
    if a.vista:
        os.makedirs(os.path.join(GEN, "vistas"), exist_ok=True)
        def sombra(hh):
            gy, gx = np.gradient(hh, PR.ESPACIADO_M)
            s = np.clip((-gx - gy) / np.sqrt(gx * gx + gy * gy + 1.0) * 0.7 + 0.5, 0, 1)
            return (s * 255).astype(np.uint8)
        cv2.imwrite(os.path.join(GEN, "vistas", "torres.png"), np.hstack([sombra(h0), sombra(h)]))


if __name__ == "__main__":
    main()
