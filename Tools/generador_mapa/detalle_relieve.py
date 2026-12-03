"""Anade relieve de detalle al mapa de alturas del Gran Continente (subidas, bajadas, lomas y rocas).

El relieve grande (montanas, costa, lagos, zonas) sigue siendo el del mapa 2D: este paso solo suma
ondulaciones de 900 m, 220 m y 55 m, con una fuerza distinta en cada bioma, y respeta:
  - la costa y el agua (el detalle se apaga en los ultimos ~250 m antes del agua);
  - las explanadas de los asentamientos (alli casi no se toca);
  - la garganta de la cascada, la poza y el faro.

La primera vez guarda el original como GranContinente_Alturas_base_6351x4827.png y siempre parte de el,
asi que se puede repetir con otros valores. Tambien actualiza el suelo de los asentamientos en datos_unreal.json.

Uso: python Tools/generador_mapa/detalle_relieve.py [--fuerza 1.0] [--semilla 11]
"""

import argparse
import json
import os
import shutil
import sys

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import parametros as PR  # noqa: E402
from ruido import fbm, octava  # noqa: E402

RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
ALTURAS = os.path.join(GEN, "GranContinente_Alturas_6351x4827.png")
BASE = os.path.join(GEN, "GranContinente_Alturas_base_6351x4827.png")

# bioma: (metros a 900 m, metros a 220 m, metros a 55 m, parte de crestas 0..1)
DETALLE = {
    "llanura_nevada": (28, 7, 1.2, 0.1),
    "taiga":          (40, 10, 1.8, 0.25),
    "cordillera":     (80, 25, 5.0, 0.85),
    "glaciar":        (30, 8, 1.5, 0.3),
    "pinar":          (42, 11, 2.0, 0.25),
    "volcanico":      (50, 14, 3.0, 0.65),
    "montana_oeste":  (70, 20, 4.0, 0.75),
    "jungla":         (38, 10, 2.0, 0.2),
    "llanura_oeste":  (30, 8, 1.2, 0.05),
    "pantano":        (1.2, 0.5, 0.25, 0.0),
    "sabana":         (26, 7, 1.2, 0.1),
    "desierto":       (6, 1.5, 0.4, 0.0),
    "canon":          (6, 3, 1.5, 0.5),
    "bosque_muerto":  (30, 8, 1.6, 0.3),
    "cerezos":        (38, 10, 1.6, 0.15),
    "pradera_este":   (30, 8, 1.2, 0.05),
    "bosque_este":    (38, 9, 1.5, 0.15),
    "islas":          (4, 1.5, 0.5, 0.0),
}


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def u16_a_altura(v):
    return (v.astype(np.float64) - 32768.0) / 32768.0 * PR.RANGO_M + PR.ALTURA_CENTRO_M


def altura_a_u16(h):
    v = np.round((h - PR.ALTURA_CENTRO_M) / PR.RANGO_M * 32768.0 + 32768.0)
    return np.clip(v, 0, 65535).astype(np.uint16)


def crestas(alto, ancho, lam, rng):
    """Crestas afiladas 0..1 (para montanas): 1 - |ruido|, al cuadrado."""
    n = 0.65 * octava(alto, ancho, lam, rng) + 0.35 * octava(alto, ancho, lam / 2.1, rng)
    return (1.0 - np.clip(np.abs(n) * 1.6, 0, 1)) ** 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fuerza", type=float, default=1.0)
    ap.add_argument("--semilla", type=int, default=11)
    a = ap.parse_args()
    rng = np.random.default_rng(a.semilla)

    if not os.path.exists(BASE):
        shutil.copyfile(ALTURAS, BASE)
        print("Original guardado en", os.path.basename(BASE))
    h0 = u16_a_altura(cv2.imread(BASE, cv2.IMREAD_UNCHANGED)).astype(np.float32)
    H, W = h0.shape
    print("Alturas base %d x %d, %.0f..%.0f m" % (W, H, h0.min(), h0.max()), flush=True)

    # Amplitudes por vertice, mezclando los biomas con sus mascaras
    amp = np.zeros((4, H, W), np.float32)
    peso_total = np.zeros((H, W), np.float32)
    for bioma, valores in DETALLE.items():
        m = cv2.imread(os.path.join(GEN, "mascaras_bioma", "Mascara_%s.png" % bioma), cv2.IMREAD_GRAYSCALE)
        if m is None:
            continue
        w = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
        w = cv2.GaussianBlur(w, (0, 0), 12)  # transiciones suaves entre zonas (~100 m)
        for k in range(4):
            amp[k] += w * valores[k]
        peso_total += w
    sin_bioma = peso_total < 1e-3
    amp /= np.maximum(peso_total, 1e-3)
    amp[:, sin_bioma] = 0.0
    del peso_total
    print("Amplitudes listas", flush=True)

    # Ruido en tres escalas (longitudes de onda en vertices)
    esp = PR.ESPACIADO_M
    n900 = fbm(H, W, 900 / esp, 2, rng)
    n220 = fbm(H, W, 220 / esp, 2, rng)
    n55 = fbm(H, W, 55 / esp, 2, rng)
    c400 = crestas(H, W, 400 / esp, rng) - 0.35
    c120 = crestas(H, W, 120 / esp, rng) - 0.35
    print("Ruido listo", flush=True)
    r = amp[3]
    d = (amp[0] * ((1 - r) * n900 * 2.0 + r * (0.6 * n900 + 1.4 * c400))
         + amp[1] * ((1 - r) * n220 * 2.0 + r * (0.5 * n220 + 1.5 * c120))
         + amp[2] * n55 * 2.0)
    del n900, n220, n55, c400, c120, amp, r
    d *= a.fuerza

    # Respetar costa, agua y orillas de rios y lagos
    agua = (h0 <= 0.6).astype(np.uint8)
    dist = cv2.distanceTransform(1 - agua, cv2.DIST_L2, 5)  # vertices hasta el agua
    d *= smoothstep(2.0, 32.0, dist)
    del dist

    # Explanadas de los asentamientos y lugares especiales
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xx /= PR.PX_A_VERT
    yy /= PR.PX_A_VERT
    zonas = [(px, py, rp) for (ident, _n, _r, _o, px, py, rp, _s, _t, _no) in PR.ASENT
             if ident not in PR.SIN_EXPLANADA and rp > 0]
    zonas += [(PR.GARGANTA["centro"][0], PR.GARGANTA["centro"][1], 60), (PR.FARO["centro"][0], PR.FARO["centro"][1], 14)]
    for (px, py, rp) in zonas:
        y0, y1 = max(0, int((py - 1.8 * rp) * PR.PX_A_VERT)), min(H, int((py + 1.8 * rp) * PR.PX_A_VERT) + 1)
        x0, x1 = max(0, int((px - 1.8 * rp) * PR.PX_A_VERT)), min(W, int((px + 1.8 * rp) * PR.PX_A_VERT) + 1)
        rr = np.sqrt((xx[y0:y1, x0:x1] - px) ** 2 + (yy[y0:y1, x0:x1] - py) ** 2) / rp
        d[y0:y1, x0:x1] *= 0.12 + 0.88 * smoothstep(0.9, 1.7, rr)
    del xx, yy

    tierra = h0 > 0.6
    h = np.where(tierra, np.maximum(h0 + d, 0.8), h0).astype(np.float32)
    cv2.imwrite(ALTURAS, altura_a_u16(h))
    gy, gx = np.gradient(h, esp)
    pend = np.degrees(np.arctan(np.hypot(gx, gy)))
    print("Detalle sumado: desnivel medio %.1f m, max %.1f m; pendiente media en tierra %.1f grados (antes %.1f)" % (
        float(np.abs(d[tierra]).mean()), float(np.abs(d).max()), float(pend[tierra].mean()),
        float(np.degrees(np.arctan(np.hypot(*np.gradient(h0, esp))))[tierra].mean())), flush=True)

    # Suelo de los asentamientos con las alturas nuevas
    ruta = os.path.join(GEN, "datos_unreal.json")
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    hq = u16_a_altura(altura_a_u16(h))
    for e in datos["asentamientos"]:
        vx, vy = e["px"][0] * PR.PX_A_VERT, e["px"][1] * PR.PX_A_VERT
        e["suelo_m"] = round(float(hq[int(round(vy)), int(round(vx))]), 1)
    ini = datos.get("inicio_jugador")
    if ini:
        ini["suelo_m"] = round(float(hq[int(round(ini["px"][1] * PR.PX_A_VERT)), int(round(ini["px"][0] * PR.PX_A_VERT))]), 1)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    print("Guardado %s y datos_unreal.json" % os.path.basename(ALTURAS))


if __name__ == "__main__":
    main()
