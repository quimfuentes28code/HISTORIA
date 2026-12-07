"""Relieve de la Ciudad de la pagoda (E1): colinas que suben hacia las montanas del este, rio y estanque.

El mapa dejaba alli una explanada llana y, al este, una hondonada. Aqui:
  - el terreno sube poco a poco hacia el este (montanas de la garganta de la cascada) y baja hacia la tundra (norte);
  - el pueblo tiene lomas suaves, una colina para la gran pagoda y una plaza casi llana;
  - un rio pequeno baja de las montanas, cruza el pueblo y acaba en un estanque.
Se puede repetir: parte siempre de la copia generado/..._sin_pagoda (se crea la primera vez; no va en Git).
OJO: si se repite Tools/repaso_terreno.py o lava_mapa.py --cauces, hay que borrar esa copia y volver a pasar este.
Deja generado/pagoda_terreno.json (rectangulo cambiado, rio y estanque; x, y en metros desde el centro del pueblo).
Despues, en Unreal: copiar_alturas.py con {"json": "pagoda_terreno.json"}, pegar_arboles.py y PrepararCiudades.ps1.
Uso: python Tools/pagoda_terreno.py [--vista]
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

BASE = A.ALTURAS.replace("_Alturas_", "_Alturas_sin_pagoda_")
E = PR.ESPACIADO_M
ZONA = (-2300.0, -3100.0, 4300.0, 3000.0)       # m desde el centro: x0, y0, x1, y1 (x = este, y = sur)
PLAZA = (0.0, 0.0, 44.0, 254.0)                 # x, y, radio llano, altura
COLINA = (205.0, 10.0, 62.0, 272.0)             # colina de la gran pagoda
ESTANQUE = (-385.0, 105.0, 64.0, 46.0)          # centro y radios
RIO = [(1750, -560), (1560, -420), (1380, -400), (1200, -250), (1010, -190), (860, -40), (690, 20), (560, 130),
       (430, 190), (300, 188), (190, 205), (70, 172), (-30, 185), (-98, 170), (-175, 128), (-250, 135), (-330, 108)]


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def curva(p, paso=3.0):
    """Curva suave (Catmull-Rom) por los puntos, con un punto cada 'paso' metros."""
    p = np.asarray(p, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    s = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        s.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    s = np.vstack(s + [p[-1:]])
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(s, axis=0).T))]
    n = max(2, int(L[-1] / paso))
    u = np.linspace(0, L[-1], n)
    return np.stack([np.interp(u, L, s[:, 0]), np.interp(u, L, s[:, 1])], 1)


def ruido(forma, m, rng):
    return (A.ruido_suave(forma, max(2, int(m / E)), rng)[:forma[0], :forma[1]] - 0.5) * 2.0


def muestrear(z, x0, y0, p):
    return cv2.remap(z, ((p[:, 0] - x0) / E).astype(np.float32)[None], ((p[:, 1] - y0) / E).astype(np.float32)[None],
                     cv2.INTER_LINEAR)[0]


def distancia(X, Y, p):
    """Distancia de cada vertice a la linea p y el indice del punto mas cercano."""
    mejor, ind = np.full(X.shape, 1e9, np.float32), np.zeros(X.shape, np.int32)
    for i, (a, b) in enumerate(p):
        d = np.hypot(X - a, Y - b)
        m = d < mejor
        mejor[m], ind[m] = d[m], i
    return mejor, ind


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vista", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(BASE):
        shutil.copyfile(A.ALTURAS, BASE)
    h = A.a_metros(cv2.imread(BASE, cv2.IMREAD_UNCHANGED).astype(np.float32))
    with open(os.path.join(A.GEN, "datos_unreal.json"), encoding="utf-8") as f:
        e1 = next(e for e in json.load(f)["asentamientos"] if e["id"] == "E1")
    cx, cy = e1["rel_cm"][0] / 100.0, e1["rel_cm"][1] / 100.0
    i0, j0 = int((cx + ZONA[0]) / E), int((cy + ZONA[1]) / E)
    i1, j1 = int((cx + ZONA[2]) / E), int((cy + ZONA[3]) / E)
    z0 = h[j0:j1 + 1, i0:i1 + 1].copy()
    x0, y0 = i0 * E - cx, j0 * E - cy                # metros desde el centro
    Y, X = np.mgrid[0:z0.shape[0], 0:z0.shape[1]].astype(np.float32)
    X, Y = X * E + x0, Y * E + y0
    rng = np.random.default_rng(31)

    # 1. Forma grande: sube hacia el este y se funde con el relieve que ya habia
    sube = np.interp(X, [-1500, -700, -400, 0, 400, 800, 1400, 2100, 2700, 3300, 4300],
                     [-4, -6, -7, 4, 22, 46, 92, 140, 165, 150, 60]).astype(np.float32)
    amp = np.interp(X, [-600, 0, 700, 1500, 2600], [9, 9, 15, 34, 58]).astype(np.float32)
    lomas = 0.62 * ruido(z0.shape, 420, rng) + 0.28 * ruido(z0.shape, 190, rng) + 0.10 * ruido(z0.shape, 80, rng)
    fino = z0 - cv2.GaussianBlur(z0, (0, 0), 300 / E)
    T = 250.0 + sube + amp * lomas * 1.5 + fino * 0.35 * suave(500, 1500, np.hypot(X, Y))
    deriva = 350 * ruido(z0.shape, 900, rng)            # borde irregular
    W = suave(-2100, -700, X) * (1 - suave(2700, 4100, X + 0.5 * deriva))
    W *= suave(-2900, -1050, Y + deriva * 0.6) * (1 - suave(1000, 2700, Y + deriva * 0.6))
    z = z0 * (1 - W) + T * W

    # 2. Plaza y colina de la pagoda
    for (px, py, r, alto), borde in ((PLAZA, 110.0), (COLINA, 78.0)):
        w = 1 - suave(r, r + borde, np.hypot(X - px, Y - py))
        z = z * (1 - w) + alto * w
    r_col = np.hypot(X - COLINA[0], Y - COLINA[1])

    # 3. Rio: baja siempre, desde las montanas hasta el estanque
    rio = curva(RIO)
    liso = cv2.GaussianBlur(z, (0, 0), 2.0)
    agua = muestrear(liso, x0, y0, rio) - 1.1
    agua = np.minimum.accumulate(agua)
    k = np.ones(25) / 25
    agua = np.minimum.accumulate(np.convolve(np.pad(agua, 12, mode="edge"), k, "valid"))
    nivel = float(agua[-1]) - 0.25
    fin = suave(0.0, 1.0, (np.arange(len(agua)) - (len(agua) - 22)) / 22.0)
    agua = agua * (1 - fin) + nivel * fin
    d, ind = distancia(X, Y, rio)
    w_agua = agua[ind]
    cauce = w_agua + np.interp(d, [0, 2, 9, 16, 60, 3000], [-1.25, -1.2, 0.9, 1.5, 14.0, 1800.0])
    z = np.minimum(z, cauce)                                            # ladera hasta el cauce
    orilla = w_agua + np.interp(d, [0, 8.9, 9.0, 18], [-1.25, 0.7, 0.8, 0.9])
    q = 1 - suave(16, 45, d)                                            # si el suelo queda bajo el agua, se levanta la orilla
    z = np.where((d > 7.0) & (z < orilla), z * (1 - q) + orilla * q, z)

    # 4. Estanque
    ex, ey, rx, ry = ESTANQUE
    ang = np.arctan2(Y - ey, X - ex)
    e = np.hypot((X - ex) / rx, (Y - ey) / ry) / (1 + 0.10 * np.sin(2 * ang + 0.6) + 0.06 * np.sin(5 * ang))
    cuenco = nivel + np.interp(e, [0, 0.55, 1.0, 1.25, 1.9], [-2.8, -2.2, 0.0, 0.9, 2.2])
    w = 1 - suave(1.25, 2.3, e)
    z = np.where(d > 11, z * (1 - w) + cuenco * w, np.minimum(z, np.maximum(cuenco, z * (e > 1.0) + cuenco * (e <= 1.0))))

    h[j0:j1 + 1, i0:i1 + 1] = z
    cv2.imwrite(A.ALTURAS, A.a_valor(h))
    datos = dict(rectangulo=[i0, j0, i1, j1], centro_m=[cx, cy], plaza=PLAZA, colina=COLINA,
                 estanque=dict(x=ex, y=ey, rx=rx, ry=ry, nivel=round(nivel, 3)),
                 rio=[[round(float(v), 2) for v in (p[0], p[1], w)] for p, w in zip(rio, agua)])
    with open(os.path.join(A.GEN, "pagoda_terreno.json"), "w", encoding="utf-8") as f:
        json.dump(datos, f, separators=(",", ":"))
    gy, gx = np.gradient(z, E)
    pend = np.degrees(np.arctan(np.hypot(gx, gy)))
    cerca = np.hypot(X, Y) < 600
    print("Altura del pueblo: %.0f a %.0f m; pendiente media %.1f grados, maxima %.0f" % (z[cerca].min(), z[cerca].max(), pend[cerca].mean(), pend[cerca].max()))
    print("Rio: %.0f m de largo, baja de %.0f a %.1f m. Estanque a %.1f m" % (len(rio) * 3, agua[0], agua[-1], nivel))
    print("Cambio: de %.0f a +%.0f m; pendiente maxima en la zona %.0f" % ((z - z0).min(), (z - z0).max(), pend.max()))
    if a.vista:
        s = np.clip(150 + 260 * (-gx - gy) / np.sqrt(1 + gx * gx + gy * gy), 0, 255).astype(np.uint8)
        im = cv2.cvtColor(s, cv2.COLOR_GRAY2BGR)
        tinte = cv2.applyColorMap(np.clip((z - 100) / 350 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_TURBO)
        im = cv2.addWeighted(im, 0.65, tinte, 0.35, 0)
        for m in range(100, 500, 10):
            c, _ = cv2.findContours((z > m).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(im, c, -1, (0, 0, 0) if m % 50 else (0, 0, 220), 1)
        p = np.stack([(rio[:, 0] - x0) / E, (rio[:, 1] - y0) / E], 1).astype(np.int32)
        cv2.polylines(im, [p], False, (255, 120, 0), 2)
        cv2.ellipse(im, (int((ex - x0) / E), int((ey - y0) / E)), (int(rx / E), int(ry / E)), 0, 0, 360, (255, 120, 0), -1)
        cv2.circle(im, (int(-x0 / E), int(-y0 / E)), int(600 / E), (255, 0, 255), 1)
        cv2.imwrite(os.path.join(RAIZ, "Saved", "Historia", "pagoda", "terreno.png"), im)


if __name__ == "__main__":
    main()
