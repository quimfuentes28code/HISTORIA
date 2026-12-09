"""Elige donde van los rincones naturales memorables (arboles ancianos, formaciones de rocas, troncos gigantes...).

Siempre los mismos (semilla fija), lejos de pueblos y caminos, en suelo bastante llano, separados entre si y cada tipo en sus
biomas. Salida: SourceAssets/GranContinente/lugares_naturales.json; los construye Scripts/Python/naturaleza_lugares.py.
Uso: python Tools/lugares_naturales.py
"""

import json
import os
import sys

import cv2
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapa_naturaleza as MN  # noqa: E402

SALIDA = os.path.join(MN.RAIZ, "SourceAssets", "GranContinente", "lugares_naturales.json")
SEPARACION_M = 900.0
# tipo: (cuantos, biomas)
TIPOS = {
    "arbol_anciano": (12, ["bosque_este", "pradera_este", "cerezos", "llanura_oeste", "montana_oeste"]),
    "tronco_gigante": (12, ["bosque_este", "jungla", "colgante", "pantano", "pinar", "bosque_muerto"]),
    "corro_rocas": (14, ["pradera_este", "bosque_este", "cerezos", "llanura_oeste", "montana_oeste", "pinar"]),
    "agujas_hielo": (9, ["llanura_nevada", "taiga", "glaciar", "pinar"]),
    "agujas_arenisca": (10, ["desierto", "canon", "sabana"]),
    "basalto": (6, ["volcanico", "bosque_muerto", "cordillera"]),
    "rocas_orilla": (14, None),                                          # cualquiera, junto al agua
}


def huecos(lista):
    """Mueve cada lugar (hasta 130 m) al claro mas grande que haya entre los arboles plantados, para no meter rocas en troncos."""
    with open(os.path.join(MN.GEN, "arboles", "arboles.json"), encoding="utf-8") as f:
        celdas = json.load(f)["celdas"]
    pts = np.array([(q[0] / 100.0, q[1] / 100.0) for c in celdas.values() for e in c.values() for q in e])
    arbol = cKDTree(pts)
    alt, e_m = MN.alturas(), MN.PR.ESPACIADO_M
    d = np.arange(-130, 131, 5.0)
    for q in lista:
        xx, yy = np.meshgrid(q["x"] + d, q["y"] + d)
        libre = np.minimum(arbol.query(np.stack([xx.ravel(), yy.ravel()], 1))[0].reshape(xx.shape), 25.0)
        z = alt[np.clip((yy / e_m).astype(int), 0, alt.shape[0] - 1), np.clip((xx / e_m).astype(int), 0, alt.shape[1] - 1)]
        libre = libre - np.hypot(xx - q["x"], yy - q["y"]) * 0.01 - np.where(z < (0.3 if q["tipo"] == "rocas_orilla" else 2.0), 100, 0)
        i = np.unravel_index(libre.argmax(), libre.shape)
        q["x"], q["y"] = round(float(xx[i]), 1), round(float(yy[i]), 1)
        q["claro"] = round(float(arbol.query((q["x"], q["y"]))[0]), 1)


def main():
    sal, h, m_px = MN.calcular()
    gy, gx = np.gradient(h, m_px)
    llano = cv2.blur(np.hypot(gx, gy).astype(np.float32), (3, 3)) < 0.16
    libre = cv2.dilate((sal[..., 4] > 0).astype(np.uint8), np.ones((13, 13), np.uint8)) == 0      # a mas de ~190 m de lo protegido
    azar = np.random.default_rng(20261209)
    lista = []
    for tipo, (n, zonas) in TIPOS.items():
        puestos = 0
        por_zona = zonas or [None]
        for k in range(n * 40):
            if puestos >= n:
                break
            z = por_zona[k % len(por_zona)]
            if z:
                m = (sal[..., 0] == MN.BIOMAS.index(z) + 1) & (sal[..., 2] > 200) & llano & (h > 4) & (sal[..., 3] < 200)
            else:
                m = (sal[..., 0] > 0) & (sal[..., 3] > 185) & (h > 0.6) & (h < 14)
            m &= libre
            for q in lista:
                yy, xx = int(q["y"] / m_px), int(q["x"] / m_px)
                r = int(SEPARACION_M / m_px)
                m[max(0, yy - r):yy + r, max(0, xx - r):xx + r] = False
            ys, xs = np.nonzero(m)
            if not len(ys):
                continue
            i = azar.integers(len(ys))
            lista.append(dict(tipo=tipo, x=round(float((xs[i] + 0.5) * m_px), 1), y=round(float((ys[i] + 0.5) * m_px), 1), semilla=int(azar.integers(1 << 30)),
                              bioma=MN.BIOMAS[sal[ys[i], xs[i], 0] - 1]))
            puestos += 1
        print("%-16s %d de %d" % (tipo, puestos, n))
    huecos(lista)
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(lista, f, indent=1)
    print("%d lugares -> %s" % (len(lista), SALIDA))


if __name__ == "__main__":
    main()
