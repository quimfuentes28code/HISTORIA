#!/usr/bin/env python3
"""Lava de los volcanes del Gran Continente.

1. Excava un crater en la cumbre de cada volcan (Tools/generador_mapa/parametros.py, VOLC) en el mapa de alturas.
   Se puede repetir: el crater sale igual (solo baja el terreno hasta el perfil del crater, nunca sube nada).
2. Mascara de lava (generado/T_Lava.png, a la resolucion de T_Capas): el lago de lava de cada crater y 3 coladas
   por volcan que bajan por la ladera siguiendo la pendiente, hacia donde el mapa 2D del autor dibuja lava.
   Tools/generador_mapa/capas_material.py la mete en el canal G de T_Capas_F y el material del terreno la hace brillar.

Despues: python Tools/generador_mapa/capas_material.py, python Tools/generador_mapa/datos_suelo.py y, en Unreal,
Scripts/Python/material_terreno.py y Scripts/Python/agua_mapa.py con {"alturas_todo": true, "solo_alturas": true}.

Uso: python Tools/lava_mapa.py [--vista]
"""

import argparse
import json
import os
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "Tools"))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
import agua_mapa as A  # noqa: E402
import lectura as LE  # noqa: E402
import parametros as PR  # noqa: E402

LAVA_PNG = os.path.join(A.GEN, "T_Lava.png")
RADIO_CRATER = 0.13        # radio del crater, en partes del radio del volcan
HONDO_CRATER = 0.07        # profundidad del crater, en partes de la altura de la cumbre
LAGO = 0.72                # parte del crater cubierta por el lago de lava
# La base tecnologica dibujada junto a los volcanes tiene depositos naranjas: no es lava (px del mapa 2D)
EXCLUIR_PX = [(930, 455, 1060, 660)]


def craters(h):
    """Excava los crateres. Devuelve [(x, y, radio) en vertices] de cada lago de lava."""
    lagos = []
    yy, xx = np.mgrid[0:h.shape[0], 0:h.shape[1]]
    for cx, cy, cumbre, rad in PR.VOLC:
        X, Y, R = cx * PR.PX_A_VERT, cy * PR.PX_A_VERT, rad * PR.PX_A_VERT
        rc = RADIO_CRATER * R
        x0, x1 = int(X - 2 * rc), int(X + 2 * rc) + 1
        y0, y1 = int(Y - 2 * rc), int(Y + 2 * rc) + 1
        trozo = h[y0:y1, x0:x1]
        r = np.hypot(xx[y0:y1, x0:x1] - X, yy[y0:y1, x0:x1] - Y)
        anillo = trozo[(r > 1.1 * rc) & (r < 1.25 * rc)]          # fuera de la zona excavada: no cambia al repetir
        borde = float(np.percentile(anillo, 90)) + 4.0
        fondo = borde - HONDO_CRATER * cumbre
        t = np.clip(r / rc, 0, 1)
        perfil = fondo + (borde - fondo) * t ** 3.2                # fondo plano y paredes que suben al borde
        perfil = np.where(r < rc, perfil, np.inf)
        trozo[:] = np.minimum(trozo, perfil)
        lagos.append((X, Y, LAGO * rc, fondo))
        print("  crater en (%d, %d): borde %.0f m, fondo %.0f m, radio %.0f m" % (cx, cy, borde, fondo, rc * PR.ESPACIADO_M))
    return lagos


def coladas(forma_v):
    """Trazos naranjas del mapa 2D dentro de la region volcanica, en la rejilla de vertices (0..1)."""
    img = LE.cargar_mapa(A.MAPA)                                   # BGR, en px del lienzo
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = (((h < 25) | (h > 172)) & (s > 140) & (v > 140)).astype(np.uint8)
    for x0, y0, x1, y1 in EXCLUIR_PX:
        m[y0:y1, x0:x1] = 0
    region = np.zeros_like(m)
    poli = (np.array(PR.P["volcanico"], np.float64)).round().astype(np.int32) if hasattr(PR, "P") else None
    if poli is not None:
        cv2.fillPoly(region, [poli], 1)
        m &= cv2.dilate(region, np.ones((25, 25), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    lienzo = np.zeros((PR.MAPA_ALTO, PR.MAPA_ANCHO), np.float32)
    lienzo[:m.shape[0], :m.shape[1]] = m[:PR.MAPA_ALTO, :PR.MAPA_ANCHO]
    return cv2.resize(lienzo, (forma_v[1], forma_v[0]), interpolation=cv2.INTER_LINEAR)


def rios_de_lava(h, lagos, mapa_v, rng, trazos=None):
    """Coladas que salen de cada crater y bajan por la ladera siguiendo la maxima pendiente (por las hondonadas).
    Salen hacia donde el mapa 2D dibuja lava cerca del volcan (si no, en direcciones al azar).
    Devuelve una mascara en la rejilla de vertices (0..1). Si se da la lista trazos, apunta en ella cada colada:
    (puntos [(x, y) en vertices], anchos en vertices)."""
    suave = cv2.GaussianBlur(h, (0, 0), 2.0)
    gy, gx = np.gradient(suave)
    mascara = np.zeros(h.shape, np.float32)
    for (X, Y, rl, _), (cx, cy, cumbre, rad) in zip(lagos, PR.VOLC):
        R = rad * PR.PX_A_VERT
        # Direcciones hacia la lava del mapa en un anillo alrededor del volcan
        ys, xs = np.nonzero(mapa_v[int(max(0, Y - 2 * R)):int(Y + 2 * R), int(max(0, X - 2 * R)):int(X + 2 * R)] > 0.3)
        angulos = []
        if xs.size:
            dx = xs + max(0, X - 2 * R) - X
            dy = ys + max(0, Y - 2 * R) - Y
            ang = np.arctan2(dy, dx)
            hist, bordes = np.histogram(ang, bins=12, range=(-np.pi, np.pi))
            for i in np.argsort(-hist)[:3]:
                if hist[i] > 0:
                    angulos.append((bordes[i] + bordes[i + 1]) / 2)
        while len(angulos) < 3:
            angulos.append(rng.uniform(-np.pi, np.pi))
        largo = int(R * rng.uniform(0.9, 1.4))
        for ang in angulos:
            ang += rng.uniform(-0.25, 0.25)
            x, y = X + np.cos(ang) * rl * 1.6, Y + np.sin(ang) * rl * 1.6   # desde el borde del crater
            puntos = [(x, y)]
            vx, vy = np.cos(ang), np.sin(ang)
            for paso in range(largo):
                ix, iy = int(round(x)), int(round(y))
                if not (1 <= ix < h.shape[1] - 1 and 1 <= iy < h.shape[0] - 1):
                    break
                bx, by = -gx[iy, ix], -gy[iy, ix]
                n = np.hypot(bx, by)
                if n < 1e-3:
                    break
                # cuesta abajo, con algo de inercia para que no zigzaguee
                vx, vy = 0.65 * vx + 0.35 * bx / n, 0.65 * vy + 0.35 * by / n
                k = np.hypot(vx, vy)
                vx, vy = vx / k, vy / k
                x, y = x + vx, y + vy
                puntos.append((x, y))
            if trazos is not None:
                anchos = [max(1, int(round((3.2 - 2.2 * (i / max(1, len(puntos) - 1))) * (R / 150.0) + 0.5)))
                          for i in range(len(puntos))]
                trazos.append((puntos, anchos))
            for i in range(1, len(puntos)):
                t = i / max(1, len(puntos) - 1)
                ancho = max(1, int(round((3.2 - 2.2 * t) * (R / 150.0) + 0.5)))      # se estrecha al bajar
                p0 = tuple(int(round(c)) for c in puntos[i - 1])
                p1 = tuple(int(round(c)) for c in puntos[i])
                cv2.line(mascara, p0, p1, float(1.0 - 0.35 * t), ancho, cv2.LINE_AA)
    return mascara


def altura(h, x, y):
    """Altura (m) del terreno en un punto (en vertices), interpolada."""
    x = min(max(x, 0.0), h.shape[1] - 1.001)
    y = min(max(y, 0.0), h.shape[0] - 1.001)
    ix, iy = int(x), int(y)
    fx, fy = x - ix, y - iy
    a = h[iy, ix] * (1 - fx) + h[iy, ix + 1] * fx
    b = h[iy + 1, ix] * (1 - fx) + h[iy + 1, ix + 1] * fx
    return float(a * (1 - fy) + b * fy)


def malla_liquida(h, lagos, trazos):
    """Superficie de la lava liquida (Scripts/Python/lava_liquida.py la convierte en mallas que fluyen):
    una cinta por colada que se apoya en el terreno, y un disco por lago de crater. Coordenadas en cm, relativas
    a la esquina noroeste del landscape; Z absoluta. U = metros a lo largo / ancho (la lava fluye en U)."""
    s = PR.ESPACIADO_M * 100.0
    sobre = 0.35                       # m por encima del terreno
    cintas = []
    for puntos, anchos in trazos:
        idx = list(range(0, len(puntos), 2))
        if idx[-1] != len(puntos) - 1:
            idx.append(len(puntos) - 1)
        if len(idx) < 3:
            continue
        verts, uvs = [], []
        recorrido = 0.0
        for j, i in enumerate(idx):
            x, y = puntos[i]
            a = idx[max(0, j - 1)]
            b = idx[min(len(idx) - 1, j + 1)]
            dx, dy = puntos[b][0] - puntos[a][0], puntos[b][1] - puntos[a][1]
            n = max(1e-6, (dx * dx + dy * dy) ** 0.5)
            nx, ny = -dy / n, dx / n
            ancho = anchos[i] * 1.4   # algo mas ancha que la lava pintada: la tapa entera
            if j:
                px, py = puntos[idx[j - 1]]
                recorrido += ((x - px) ** 2 + (y - py) ** 2) ** 0.5
            fila = []
            for k in range(5):
                o = (k / 4.0 - 0.5) * ancho
                vx, vy = x + nx * o, y + ny * o
                # el borde de la colada baja un poco: se funde con la costra del terreno
                # En Unreal el terreno sale algo mas alto que el PNG en las cuestas (su triangulacion): cuanto
                # mas empinado, mas se levanta la lava (si no, queda escondida debajo del suelo)
                gx = altura(h, vx + 1, vy) - altura(h, vx - 1, vy)
                gy = altura(h, vx, vy + 1) - altura(h, vx, vy - 1)
                inclin = ((gx * gx + gy * gy) ** 0.5) / (2 * PR.ESPACIADO_M)
                z = altura(h, vx, vy) + (sobre + 0.9 + 2.2 * inclin if 0 < k < 4 else 0.2 + 1.4 * inclin)
                fila.append([round(vx * s, 1), round(vy * s, 1), round(z * 100.0, 1)])
                uvs.append([round(recorrido / max(1.0, anchos[0] * 1.4), 4), k / 4.0])
            verts.extend(fila)
        cintas.append({"vertices": verts, "uv": uvs, "filas": len(idx), "columnas": 5})
    discos = []
    for X, Y, rl, fondo in lagos:
        discos.append({"centro": [round(X * s, 1), round(Y * s, 1)], "radio_cm": round(rl * s, 1),
                       "z_cm": round((fondo + 1.5) * 100.0, 1)})
    with open(os.path.join(A.GEN, "lava.json"), "w", encoding="utf-8") as f:
        json.dump({"cintas": cintas, "lagos": discos}, f)
    print("Lava liquida: %d coladas, %d lagos -> generado/lava.json" % (len(cintas), len(discos)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vista", action="store_true")
    ap.add_argument("--solo_liquida", action="store_true",
                    help="solo genera lava.json (lava liquida), sin tocar alturas ni T_Lava.png")
    a = ap.parse_args()
    if a.solo_liquida:
        h = A.a_metros(cv2.imread(A.ALTURAS, cv2.IMREAD_UNCHANGED).astype(np.float32))
        lagos = craters(h)
        trazos = []
        rios_de_lava(h, lagos, coladas(h.shape), np.random.default_rng(11), trazos)
        malla_liquida(h, lagos, trazos)
        return
    v = cv2.imread(A.ALTURAS, cv2.IMREAD_UNCHANGED)
    h = A.a_metros(v.astype(np.float32))
    antes = h.copy()
    lagos = craters(h)
    cambiado = np.abs(h - antes) > 0.01
    v[cambiado] = A.a_valor(h)[cambiado]
    cv2.imwrite(A.ALTURAS, v)

    # Mascara de lava a la resolucion de T_Capas (mitad de la de vertices)
    forma = ((h.shape[0] + 1) // 2, (h.shape[1] + 1) // 2)
    trazos = []
    rios = rios_de_lava(h, lagos, coladas(h.shape), np.random.default_rng(11), trazos)
    malla_liquida(h, lagos, trazos)
    lava = cv2.resize(rios, (forma[1], forma[0]), interpolation=cv2.INTER_AREA)
    lava = np.clip(lava * 1.2, 0, 1.0) * 0.85                       # coladas: lava con costra
    yy, xx = np.mgrid[0:forma[0], 0:forma[1]]
    for X, Y, rl, _ in lagos:
        r = np.hypot(xx - X / 2.0, yy - Y / 2.0)
        lava = np.maximum(lava, np.clip((rl / 2.0 - r) / 1.5 + 1.0, 0, 1))  # lago: lava fundida (1.0)
    lava = cv2.GaussianBlur(lava, (0, 0), 0.8)
    cv2.imwrite(LAVA_PNG, (np.clip(lava, 0, 1) * 255 + 0.5).astype(np.uint8))
    print("Lava: %.2f km2, %d crateres; alturas cambiadas en %.2f km2 -> %s" % (
        (lava > 0.3).sum() * (2 * PR.ESPACIADO_M) ** 2 / 1e6, len(lagos), cambiado.sum() * PR.ESPACIADO_M ** 2 / 1e6, LAVA_PNG))
    if a.vista:
        X0, Y0 = int(380 * PR.PX_A_VERT / 2), int(380 * PR.PX_A_VERT / 2)
        X1, Y1 = int(1100 * PR.PX_A_VERT / 2), int(850 * PR.PX_A_VERT / 2)
        hh = h[::2, ::2][Y0:Y1, X0:X1]
        gy, gx = np.gradient(hh)
        s = np.clip(128 + 30 * (gx - gy), 0, 255).astype(np.uint8)
        vista = cv2.cvtColor(s, cv2.COLOR_GRAY2BGR).astype(np.float32)
        l = lava[Y0:Y1, X0:X1, None]
        vista = vista * (1 - l) + np.array([0, 120, 255], np.float32) * l
        os.makedirs(os.path.join(A.GEN, "vistas"), exist_ok=True)
        cv2.imwrite(os.path.join(A.GEN, "vistas", "lava.png"), vista.astype(np.uint8))


if __name__ == "__main__":
    main()
