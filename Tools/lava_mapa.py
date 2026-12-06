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


def cauces(h, trazos):
    """Version profesional de las coladas (2026-12-06): la lava va DENTRO del terreno, como un rio.

    Para cada colada: la superficie de la lava baja siempre (nunca sube una cuesta) y es plana de lado a lado.
    El terreno se excava por debajo de ella (lecho de 0,6 a 2 m) y a los lados se levantan diques de lava
    enfriada (como en las coladas de verdad), que tapan el borde de la lava. Los dos extremos de cada colada se
    estrechan y se hunden en el suelo (el frente de la colada). Asi la lava nunca queda en el aire ni se ve como
    una lamina. Cambia h (metros) y devuelve las cintas para lava.json (malla densa, cada ~2 m)."""
    s = PR.ESPACIADO_M * 100.0
    H, W = h.shape
    original = h.copy()
    excavar = []   # (y0, y1, x0, x1, lecho) de cada colada: se aplican despues de todos los diques
    cintas = []
    zona = np.zeros(h.shape, bool)
    ocupado = np.zeros(h.shape, bool)   # cauces de las coladas ya hechas
    for puntos, anchos in trazos:
        if len(puntos) < 8:
            continue
        P = np.array(puntos, np.float64)
        for e in (0, 1):   # trazo suave
            P[:, e] = np.convolve(np.pad(P[:, e], 6, mode="edge"), np.ones(13) / 13, "valid")
        seg = np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1]))
        acum = np.concatenate([[0.0], np.cumsum(seg)])
        paso = 0.25                                   # vertices (~2 m)
        t = np.arange(0.0, acum[-1], paso)
        X = np.interp(t, acum, P[:, 0])
        Y = np.interp(t, acum, P[:, 1])
        A0 = np.interp(t, np.arange(len(anchos)) * (acum[-1] / max(1, len(anchos) - 1)), np.array(anchos, np.float64))
        # Si llega al cauce de otra colada, se une a ella y acaba ahi (como en la realidad)
        gx_, gy_ = np.gradient(Y), -np.gradient(X)
        gn = np.maximum(np.hypot(gx_, gy_), 1e-6)
        med0 = np.clip(A0 * 0.7, 2.2, 3.5)
        for i in range(30, len(t)):
            toca = False
            for f in (-2.0, -1.0, 0.0, 1.0, 2.0):     # el eje y los bordes con su dique
                ix = int(round(X[i] + gx_[i] / gn[i] * f * med0[i]))
                iy = int(round(Y[i] + gy_[i] / gn[i] * f * med0[i]))
                if 0 <= iy < H and 0 <= ix < W and ocupado[iy, ix]:
                    toca = True
                    break
            if toca:
                corte = min(len(t), i + 4)
                t, X, Y, A0 = t[:corte], X[:corte], Y[:corte], A0[:corte]
                break
        if len(t) < 30:
            continue
        medio = np.clip(A0 * 0.7, 2.2, 3.5)           # medio ancho en vertices (35 a 55 m de ancho)
        zr = np.array([altura(original, x, y) for x, y in zip(X, Y)])
        k = 25
        zt = np.convolve(np.pad(zr, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")
        # Siempre cuesta abajo y nunca por encima del suelo del eje (si el suelo baja de golpe, la lava tambien)
        z1 = np.minimum.accumulate(np.minimum(zt, zr))
        k2 = 8
        z2 = np.convolve(np.pad(z1, k2, mode="edge"), np.ones(2 * k2 + 1) / (2 * k2 + 1), "valid")
        zs = np.minimum.accumulate(np.minimum(z2, z1 + 0.3)) - 0.4
        # Extremos: se estrecha y se hunde (inicio: 12 filas, frente: 40 filas)
        n_f = len(t)
        fin_k = np.ones(n_f)
        for i in range(n_f):
            fin_k[i] = min(1.0, i / 20.0, (n_f - 1 - i) / 40.0)
        fin_k = np.clip(fin_k, 0.0, 1.0)
        medio = medio * (0.55 + 0.45 * fin_k)
        hund = 3.0 * (1.0 - fin_k)                    # m bajo la superficie en los extremos
        # Distancia (en medios anchos) al eje y superficie del punto mas cercano, en la zona de esta colada
        r = float(medio.max()) * 2.7 + 3
        x0, x1 = max(0, int(X.min() - r)), min(W, int(X.max() + r) + 2)
        y0, y1 = max(0, int(Y.min() - r)), min(H, int(Y.max() + r) + 2)
        cd = np.full((y1 - y0, x1 - x0), 9.0, np.float32)
        cz = np.zeros((y1 - y0, x1 - x0), np.float32)
        ch = np.zeros((y1 - y0, x1 - x0), np.float32)
        for i in range(0, n_f, 2):
            ri = medio[i] * 2.7 + 2
            a0, a1 = max(x0, int(X[i] - ri)), min(x1, int(X[i] + ri) + 2)
            b0, b1 = max(y0, int(Y[i] - ri)), min(y1, int(Y[i] + ri) + 2)
            if a0 >= a1 or b0 >= b1:
                continue
            yy, xx = np.mgrid[b0:b1, a0:a1]
            d = (np.hypot(xx - X[i], yy - Y[i]) / medio[i]).astype(np.float32)
            caja = cd[b0 - y0:b1 - y0, a0 - x0:a1 - x0]
            m = d < caja
            caja[m] = d[m]
            cz[b0 - y0:b1 - y0, a0 - x0:a1 - x0][m] = zs[i]
            ch[b0 - y0:b1 - y0, a0 - x0:a1 - x0][m] = hund[i]
        # Diques de esta colada (se suben ya: el maximo de todos)
        sub = h[y0:y1, x0:x1]
        # Dique: meseta 1 m por encima de la lava hasta 1,85 medios anchos y bajada suave hasta 2,6 (en el lado
        # bajo de una ladera puede ser alto, como los diques de las coladas de verdad)
        dique = (cd >= 1.15) & (cd < 2.6)
        meseta = cz + 1.0 - ch
        w = np.where(cd < 1.85, 1.0, 0.5 + 0.5 * np.cos(np.pi * np.clip((cd - 1.85) / 0.75, 0.0, 1.0)))
        alto = sub + w * np.maximum(meseta - sub, 0.0)
        sub[dique] = np.maximum(sub[dique], alto[dique])
        dentro = cd < 1.15
        lecho = np.where(dentro, cz - ch - (0.6 + 1.4 * (1.0 - np.clip(cd / 1.15, 0, 1) ** 2)), np.inf)
        excavar.append((y0, y1, x0, x1, lecho.astype(np.float32)))
        zona[y0:y1, x0:x1] |= dentro | dique
        ocupado[y0:y1, x0:x1] |= cd < 2.0
        # Malla densa: filas cada 2 m, 13 columnas hasta 1,7 medios anchos (el borde queda bajo el dique)
        nx, ny = np.gradient(Y), -np.gradient(X)
        n = np.maximum(np.hypot(nx, ny), 1e-6)
        nx, ny = nx / n, ny / n
        verts, uvs, uvs2 = [], [], []
        cols = 13
        for i in range(n_f):
            for c in range(cols):
                f = (c / (cols - 1) - 0.5) * 2.0          # -1..1
                o = f * 1.7 * medio[i]
                z = zs[i] - hund[i] + 0.25 * max(0.0, 1.0 - (f / 0.6) ** 2)   # el centro algo abombado
                verts.append([round((X[i] + nx[i] * o) * s, 1), round((Y[i] + ny[i] * o) * s, 1), round(z * 100.0, 1)])
                # UV0 en metros (a lo largo, a lo ancho); UV1 = (cuanto al borde 0..1, 1 lejos de los extremos)
                uvs.append([round(t[i] * PR.ESPACIADO_M, 3), round(o * PR.ESPACIADO_M, 3)])
                uvs2.append([round(abs(f), 3), round(float(fin_k[i]), 3)])
        cintas.append({"vertices": verts, "uv": uvs, "uv2": uvs2, "filas": n_f, "columnas": cols, "pegar": False,
                       "ancho_m": round(float(np.mean(medio)) * 3.4 * PR.ESPACIADO_M, 1)})
    # Despues de todos los diques, los cauces (asi un dique nunca tapa la lava de otra colada)
    for y0, y1, x0, x1, lecho in excavar:
        sub = h[y0:y1, x0:x1]
        np.minimum(sub, lecho, out=sub)
    # Repaso final (garantia): 1) dentro del cauce el suelo queda siempre bajo la lava; 2) el borde de la lava
    # que aun quede por encima del suelo se dobla hacia abajo y se mete bajo tierra
    for c in cintas:
        v = np.array(c["vertices"], np.float64).reshape(c["filas"], c["columnas"], 3)
        nc = c["columnas"]
        for fila in v:
            for k in range(3, nc - 3):
                gx, gy = fila[k, 0] / s, fila[k, 1] / s
                ix, iy = int(gx), int(gy)
                if 0 <= ix < W - 1 and 0 <= iy < H - 1:
                    lim = fila[k, 2] / 100.0 - 0.5
                    np.minimum(h[iy:iy + 2, ix:ix + 2], lim, out=h[iy:iy + 2, ix:ix + 2])
    for c in cintas:
        v = np.array(c["vertices"], np.float64).reshape(c["filas"], c["columnas"], 3)
        nc = c["columnas"]
        for fila in v:
            for lado in (range(0, 4), range(nc - 1, nc - 5, -1)):
                for k in lado:
                    suelo = altura(h, fila[k, 0] / s, fila[k, 1] / s)
                    # cuanto mas al borde, mas hundido bajo el suelo
                    margen = {0: 0.6, 1: 0.3, 2: 0.1, 3: 0.0}[k if k < 4 else nc - 1 - k]
                    fila[k, 2] = min(fila[k, 2], (suelo - margen) * 100.0) if margen > 0 else fila[k, 2]
        c["vertices"] = [[round(p[0], 1), round(p[1], 1), round(p[2], 1)] for p in v.reshape(-1, 3)]
    dif = h - original
    print("Cauces de lava: %d coladas, %.2f km2 excavados, %.2f km2 de diques" % (
        len(cintas), (dif < -0.01).sum() * PR.ESPACIADO_M ** 2 / 1e6, (dif > 0.01).sum() * PR.ESPACIADO_M ** 2 / 1e6))
    return cintas, zona


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vista", action="store_true")
    ap.add_argument("--solo_liquida", action="store_true",
                    help="solo genera lava.json (lava liquida), sin tocar alturas ni T_Lava.png")
    ap.add_argument("--cauces", action="store_true",
                    help="version profesional: parte del terreno repasado (Tools/repaso_terreno.py), excava los cauces "
                         "con diques y genera la malla densa de la lava")
    a = ap.parse_args()
    if a.cauces:
        import repaso_terreno as RT
        if not os.path.exists(RT.SIN_CAUCES):
            raise SystemExit("Falta %s: antes python Tools/repaso_terreno.py" % RT.SIN_CAUCES)
        v = cv2.imread(RT.SIN_CAUCES, cv2.IMREAD_UNCHANGED)
        h = A.a_metros(v.astype(np.float32))
        lagos = craters(h)
        trazos = []
        rios = rios_de_lava(h, lagos, coladas(h.shape), np.random.default_rng(11), trazos)
        cintas, zona = cauces(h, trazos)
        cv2.imwrite(A.ALTURAS, A.a_valor(h))
        discos = [{"centro": [round(X * PR.ESPACIADO_M * 100.0, 1), round(Y * PR.ESPACIADO_M * 100.0, 1)],
                   "radio_cm": round(rl * PR.ESPACIADO_M * 100.0, 1), "z_cm": round((fondo + 1.5) * 100.0, 1)}
                  for X, Y, rl, fondo in lagos]
        with open(os.path.join(A.GEN, "lava.json"), "w", encoding="utf-8") as f:
            json.dump({"cintas": cintas, "lagos": discos}, f)
        # Mascara del suelo: el cauce y los diques son roca volcanica oscura (lava enfriada, valor 0,33 = costra
        # sin brillo en material_terreno.py) que se funde poco a poco con la ladera; asi el borde de la lava no
        # contrasta. La lava que brilla es la malla. Los lagos de los crateres siguen pintados (fundidos).
        forma = ((h.shape[0] + 1) // 2, (h.shape[1] + 1) // 2)
        roca = cv2.GaussianBlur(zona.astype(np.float32), (0, 0), 3.0)
        roca = np.clip(roca * 2.2, 0.0, 1.0)
        ruido = cv2.GaussianBlur(np.random.default_rng(5).random(h.shape).astype(np.float32), (0, 0), 2.0)
        roca = np.clip(roca * (0.75 + 0.5 * (ruido - ruido.mean()) / max(ruido.std() * 3, 1e-6) + 0.25), 0, 1)
        lava = cv2.resize(roca, (forma[1], forma[0]), interpolation=cv2.INTER_AREA) * 0.33
        yy, xx = np.mgrid[0:forma[0], 0:forma[1]]
        for X, Y, rl, _ in lagos:
            r = np.hypot(xx - X / 2.0, yy - Y / 2.0)
            lava = np.maximum(lava, np.clip((rl / 2.0 - r) / 1.5 + 1.0, 0, 1))
        lava = cv2.GaussianBlur(lava, (0, 0), 0.8)
        cv2.imwrite(LAVA_PNG, (np.clip(lava, 0, 1) * 255 + 0.5).astype(np.uint8))
        print("Alturas con cauces -> %s; lava.json con %d coladas y %d lagos" % (A.ALTURAS, len(cintas), len(discos)))
        return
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
