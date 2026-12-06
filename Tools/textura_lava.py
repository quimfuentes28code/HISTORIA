"""Textura de la lava liquida (se repite sin costuras): generado/T_LavaLiquida.png, 1024 x 1024.

  R = costra: placas de lava enfriada separadas por grietas (0 en la grieta, 1 en el centro de la placa);
  G = remolinos de la lava fundida (ruido suave);
  B = detalle fino.
La usa el material M_LavaLiquida (Scripts/Python/lava_liquida.py), que la desplaza cuesta abajo para que fluya.
Uso: python Tools/textura_lava.py
"""

import os

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado", "T_LavaLiquida.png")
N = 1024


def ruido_periodico(rng, beta):
    """Ruido que se repite en los bordes (filtrado en frecuencias): beta alto = manchas grandes."""
    f = np.fft.fftfreq(N)
    fx, fy = np.meshgrid(f, f)
    r = np.hypot(fx, fy)
    r[0, 0] = 1.0
    espectro = np.fft.fft2(rng.standard_normal((N, N))) / r ** beta
    espectro[0, 0] = 0
    v = np.real(np.fft.ifft2(espectro))
    return (v - v.min()) / (v.max() - v.min())


def placas(rng, n_puntos):
    """Distancia F2 - F1 a puntos al azar en un toro (se repite): grietas entre placas."""
    pts = rng.random((n_puntos, 2)) * N
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    # Deformacion suave de las coordenadas: grietas irregulares, no rectas
    w = (ruido_periodico(rng, 1.6) - 0.5) * 60.0
    xx = (xx + w) % N
    yy = (yy + np.roll(w, N // 3, axis=0)) % N
    f1 = np.full((N, N), 1e9, np.float32)
    f2 = np.full((N, N), 1e9, np.float32)
    for px, py in pts:
        dx = np.abs(xx - px)
        dx = np.minimum(dx, N - dx)
        dy = np.abs(yy - py)
        dy = np.minimum(dy, N - dy)
        d = np.sqrt(dx * dx + dy * dy)
        f2 = np.where(d < f1, f1, np.minimum(f2, d))
        f1 = np.minimum(f1, d)
    borde = f2 - f1
    return np.clip(borde / np.percentile(borde, 90), 0, 1)


def main():
    rng = np.random.default_rng(5)
    r = placas(rng, 70)
    g = ruido_periodico(rng, 1.8)
    b = ruido_periodico(rng, 1.1)
    img = np.dstack([b, g, r])  # OpenCV guarda en BGR
    cv2.imwrite(SALIDA, (img * 255 + 0.5).astype(np.uint8))
    print("Textura de lava: " + SALIDA)


if __name__ == "__main__":
    main()
