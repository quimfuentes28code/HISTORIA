"""Ruido para el relieve: fBm y multifractal de crestas (Musgrave), vectorizado con numpy + OpenCV.

Cada octava es una reticula aleatoria interpolada con splines cubicos (rapido con cv2.resize).
Las coordenadas deformadas se resuelven con cv2.remap.
"""

import cv2
import numpy as np


def octava(alto, ancho, lam, rng, margen=0):
    """Campo de ruido suave en [-1, 1] aprox., con longitud de onda 'lam' en celdas.

    Devuelve un campo de (alto + 2*margen) x (ancho + 2*margen).
    """
    lam = max(float(lam), 1.0)
    h, w = alto + 2 * margen, ancho + 2 * margen
    gh, gw = int(np.ceil(h / lam)) + 4, int(np.ceil(w / lam)) + 4
    g = rng.uniform(-1.0, 1.0, (gh, gw)).astype(np.float32)
    grande = cv2.resize(g, (int(round(gw * lam)), int(round(gh * lam))), interpolation=cv2.INTER_CUBIC)
    oy = rng.integers(int(lam), max(int(lam) + 1, grande.shape[0] - h - int(lam)))
    ox = rng.integers(int(lam), max(int(lam) + 1, grande.shape[1] - w - int(lam)))
    campo = grande[oy:oy + h, ox:ox + w]
    # normalizar a desviacion ~0,5 (como un Perlin)
    return campo * (0.5 / (campo.std() + 1e-6))


def fbm(alto, ancho, lam, octavas, rng, persistencia=0.5, lacunaridad=2.0):
    total = np.zeros((alto, ancho), np.float32)
    amp, norma, l = 1.0, 0.0, float(lam)
    for _ in range(octavas):
        if l < 1.5:
            break
        total += amp * octava(alto, ancho, l, rng)
        norma += amp
        amp *= persistencia
        l /= lacunaridad
    return total / max(norma, 1e-6)


def fbm_reducido(alto, ancho, lam, octavas, rng, factor):
    """fBm calculado a 1/factor de resolucion y ampliado (para frecuencias bajas en mapas grandes)."""
    if factor <= 1:
        return fbm(alto, ancho, lam, octavas, rng)
    a, b = int(np.ceil(alto / factor)) + 1, int(np.ceil(ancho / factor)) + 1
    peq = fbm(a, b, lam / factor, octavas, rng)
    return cv2.resize(peq, (int(round(b * factor)), int(round(a * factor))), interpolation=cv2.INTER_CUBIC)[:alto, :ancho]


def muestrear(campo, mx, my, margen):
    return cv2.remap(campo, mx + margen, my + margen, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def crestas_musgrave(alto, ancho, lam, octavas, rng, deformacion=0.0, offset=1.0, ganancia=2.0, H=1.0, lacunaridad=2.0):
    """Multifractal de crestas de Musgrave con coordenadas deformadas por fBm. Resultado normalizado ~[0, 1]."""
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    if deformacion > 0:
        dx = fbm_reducido(alto, ancho, lam * 0.8, 4, rng, 4) * deformacion
        dy = fbm_reducido(alto, ancho, lam * 0.8, 4, rng, 4) * deformacion
        xx += dx
        yy += dy
    margen = int(deformacion * 2.5) + 4
    resultado = np.zeros((alto, ancho), np.float32)
    peso = np.ones((alto, ancho), np.float32)
    l, freq = float(lam), 1.0
    norma = 0.0
    for i in range(octavas):
        if l < 1.2:
            break
        # la octava i se muestrea en coordenadas escaladas: usamos un campo de longitud de onda l
        campo = octava(alto, ancho, l, rng, margen)
        n = muestrear(campo, xx, yy, margen)
        senal = offset - np.abs(n)
        senal = senal * senal
        if i > 0:
            senal *= peso
        peso = np.clip(senal * ganancia, 0.0, 1.0)
        exp = freq ** (-H)
        resultado += senal * exp
        norma += exp
        l /= lacunaridad
        freq *= lacunaridad
    resultado /= norma
    return resultado
