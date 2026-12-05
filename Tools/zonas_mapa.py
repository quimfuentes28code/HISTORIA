#!/usr/bin/env python3
"""Zonas de bioma sacadas del mapa pintado (SourceAssets/GranContinente/Mapa_Gran_Continente.jpg), pixel a pixel.

Por que: las mascaras de bioma de la version 1 venian de poligonos aproximados (docs/mapa/zonas.json) y sus bordes
no seguian lo pintado (p. ej. el bosque de la Ciudad colgante caia en la llanura pelada).

Que hace (2026-12-04):
  1. Aprende el aspecto de cada bioma (color y textura) en el centro de su zona v1 y reclasifica cada pixel del
     mapa por su aspecto (con algo de peso a la posicion, para no confundir zonas lejanas parecidas). Luego limpia
     con un voto en ventana: los bordes siguen lo pintado (donde acaba el bosque, la mancha de cerezos, etc.).
  2. Zona nueva "colgante": el bosque verde claro de la Ciudad colgante de los arboles (arboles gigantes).
  3. Densidad de arboles pintada: la textura de copas con sombras (bosque = alta, claro / campo / nieve = baja).
  4. Color de los cerezos en cada punto: rosa (cerezo), rojo (arce) o amarillo.
Deja (en SourceAssets/GranContinente/generado/):
  mascaras_bioma/Mascara_<bioma>.png  (las mismas que antes, ahora fieles al mapa; la v1 queda en mascaras_bioma_v1/)
  mascaras_bioma/Mascara_colgante.png
  zonas/densidad_arboles.png  (0-255)
  zonas/color_cerezos.png     (0 = nada, 1 = rosa, 2 = rojo, 3 = amarillo)
  vistas/zonas_mapa.jpg       (los bordes encima del mapa, para revisarlo)
Uso: python Tools/zonas_mapa.py
Despues: python Tools/arboles_mapa.py, y lo que use las mascaras (capas del material: generador_mapa/capas_material.py).
"""

import glob
import os
import shutil

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
MAPA = os.path.join(RAIZ, "SourceAssets", "GranContinente", "Mapa_Gran_Continente.jpg")
MASC = os.path.join(GEN, "mascaras_bioma")
MASC_V1 = os.path.join(GEN, "mascaras_bioma_v1")
ZONAS = os.path.join(GEN, "zonas")

PESO_POSICION = 0.06      # cuanto cuenta la posicion frente al color al clasificar
VENTANA_VOTO = 31         # px del mapa (~25 m por px): limpieza de manchas sueltas
PROTOTIPOS = 24           # colores tipicos por bioma
# Contorno punteado de la Ciudad colgante en el mapa pintado (px del mapa de 2000 x 1500)
COLGANTE = [(557, 677), (563, 743), (590, 780), (640, 810), (687, 818), (717, 790), (735, 753), (725, 700),
            (693, 682), (653, 662), (620, 657), (573, 662)]
TEX_BOSQUE = (0.030, 0.070)  # textura de copas: por debajo, claro; por encima, bosque cerrado


def main():
    if not os.path.isdir(MASC_V1):
        shutil.copytree(MASC, MASC_V1)
    os.makedirs(ZONAS, exist_ok=True)
    im = cv2.imread(MAPA)
    alto, ancho = im.shape[:2]
    nombres = sorted(os.path.basename(f)[8:-4] for f in glob.glob(os.path.join(MASC_V1, "Mascara_*.png")))
    v1 = [cv2.imread(os.path.join(MASC_V1, "Mascara_%s.png" % n), cv2.IMREAD_GRAYSCALE) for n in nombres]
    tam_masc = v1[0].shape[::-1]
    mas = np.stack([cv2.resize(m, (ancho, alto)) > 127 for m in v1])
    tierra = mas.any(0)

    # Rasgos: color (Lab suavizado), textura fina (copas) y posicion
    gris = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    fino = gris - cv2.GaussianBlur(gris, (0, 0), 2.0)
    tex = cv2.GaussianBlur(fino * fino, (0, 0), 6) ** 0.5
    lab = cv2.cvtColor(cv2.GaussianBlur(im, (0, 0), 5), cv2.COLOR_BGR2LAB).astype(np.float32)
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    rasgos = np.dstack([lab[..., 0], lab[..., 1] * 1.5, lab[..., 2] * 1.5, tex * 600,
                        xx * PESO_POSICION, yy * PESO_POSICION]).astype(np.float32)

    rng = np.random.default_rng(0)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    protos, etiq = [], []
    for i in range(len(nombres)):
        centro = np.argwhere(cv2.erode(mas[i].astype(np.uint8), np.ones((61, 61), np.uint8)) > 0)
        if len(centro) < 50:
            centro = np.argwhere(mas[i])
        if len(centro) < 50:
            continue
        centro = centro[rng.choice(len(centro), min(6000, len(centro)), replace=False)]
        x = rasgos[centro[:, 0], centro[:, 1]]
        k = max(1, min(PROTOTIPOS, len(x) // 20))
        _, _, c = cv2.kmeans(x, k, None, crit, 2, cv2.KMEANS_PP_CENTERS)
        protos.append(c)
        etiq += [i] * k
    protos = np.vstack(protos)
    etiq = np.array(etiq)
    pts = np.argwhere(tierra)
    clase = np.full((alto, ancho), 255, np.uint8)
    p2 = (protos ** 2).sum(1)[None]
    for s in range(0, len(pts), 200000):
        x = rasgos[pts[s:s + 200000, 0], pts[s:s + 200000, 1]]
        d = (x ** 2).sum(1)[:, None] - 2 * x @ protos.T + p2
        clase[pts[s:s + 200000, 0], pts[s:s + 200000, 1]] = etiq[d.argmin(1)]
    votos = np.stack([cv2.blur((clase == i).astype(np.float32), (VENTANA_VOTO, VENTANA_VOTO)) for i in range(len(nombres))])
    final = np.where(tierra, votos.argmax(0), 255).astype(np.uint8)

    # Ciudad colgante: el bosque verde claro alrededor de su contorno punteado
    lab8 = cv2.cvtColor(cv2.GaussianBlur(im, (0, 0), 8), cv2.COLOR_BGR2LAB).astype(np.float32)
    verde = ((lab8[..., 2] < 153.5) & (lab8[..., 2] > 138) & (lab8[..., 1] < 128) & (lab8[..., 0] > 68) & tierra).astype(np.uint8)
    verde = cv2.morphologyEx(verde, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    punteado = np.zeros((alto, ancho), np.uint8)
    cv2.fillPoly(punteado, [np.array(COLGANTE, np.int32)], 1)
    _, comp = cv2.connectedComponents(verde)
    ids = [c for c in np.unique(comp[punteado > 0]) if c]
    colgante = (np.isin(comp, ids).astype(np.uint8) | punteado)
    colgante = cv2.morphologyEx(colgante, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)) & tierra
    # Solo donde hay arboles pintados (si no, se escapa por la orilla) y el trozo unido al contorno punteado
    con_arboles = cv2.GaussianBlur((tex > TEX_BOSQUE[0]).astype(np.float32), (0, 0), 6) > 0.6
    colgante = (colgante.astype(bool) & con_arboles).astype(np.uint8) | punteado
    _, comp = cv2.connectedComponents(colgante)
    colgante = np.isin(comp, [c for c in np.unique(comp[punteado > 0]) if c]).astype(np.uint8)
    colgante = cv2.morphologyEx(colgante, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)) & tierra

    # Guardar mascaras al tamano de la v1, con el borde algo suave (2 px)
    def guardar(nombre, m):
        g = cv2.resize(m.astype(np.float32), tam_masc, interpolation=cv2.INTER_LINEAR)
        g = cv2.GaussianBlur(g, (0, 0), 1.5)
        cv2.imwrite(os.path.join(MASC, "Mascara_%s.png" % nombre), (np.clip(g, 0, 1) * 255).astype(np.uint8))

    for i, n in enumerate(nombres):
        m = final == i
        if n == "jungla":
            m &= colgante == 0
        guardar(n, m)
    guardar("colgante", colgante > 0)

    # Densidad de arboles pintada y color de los cerezos
    dens = np.clip((tex - TEX_BOSQUE[0]) / (TEX_BOSQUE[1] - TEX_BOSQUE[0]), 0, 1)
    dens = cv2.GaussianBlur(dens, (0, 0), 2)
    cv2.imwrite(os.path.join(ZONAS, "densidad_arboles.png"),
                (cv2.resize(dens, tam_masc, interpolation=cv2.INTER_LINEAR) * 255).astype(np.uint8))
    hsv = cv2.cvtColor(cv2.GaussianBlur(im, (0, 0), 2), cv2.COLOR_BGR2HSV).astype(np.int32)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    rojo = ((h < 8) | (h > 172)) & (s > 140) & (v > 70)
    rosa = (((h >= 140) & (h <= 172)) | (((h < 8) | (h > 172)) & (s <= 140))) & (s > 50) & (v > 110)
    amarillo = (h >= 18) & (h <= 38) & (s > 90) & (v > 130)
    color = np.zeros((alto, ancho), np.uint8)
    color[amarillo] = 3
    color[rosa] = 1
    color[rojo] = 2
    color[final != nombres.index("cerezos")] = 0
    cv2.imwrite(os.path.join(ZONAS, "color_cerezos.png"), cv2.resize(color, tam_masc, interpolation=cv2.INTER_NEAREST))

    # Vista para revisar
    vista = im.copy()
    for i, n in enumerate(nombres + ["colgante"]):
        m = (colgante if n == "colgante" else (final == i)).astype(np.uint8)
        borde = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
        vista[borde > 0] = (0, 0, 255) if n == "colgante" else (255, 255, 255)
        ys, xs = np.nonzero(m)
        if len(xs):
            p = (int(np.median(xs)) - 40, int(np.median(ys)))
            cv2.putText(vista, n, p, 0, 0.7, (0, 0, 0), 4)
            cv2.putText(vista, n, p, 0, 0.7, (255, 255, 255), 1)
    os.makedirs(os.path.join(GEN, "vistas"), exist_ok=True)
    cv2.imwrite(os.path.join(GEN, "vistas", "zonas_mapa.jpg"), vista)
    for i, n in enumerate(nombres):
        print("  %-16s %6.0f km2" % (n, (final == i).sum() * 625 / 1e6))
    print("  %-16s %6.0f km2" % ("colgante", colgante.sum() * 625 / 1e6))


if __name__ == "__main__":
    main()
