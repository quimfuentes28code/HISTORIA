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


def crateres_llenos(h):
    """Crateres con el borde redondeado y llenos de lava casi hasta arriba (los usa --cauces).

    En vez de recortar el terreno (dejaba un escalon en sierra), se modela entero: fondo plano 6 m bajo la lava,
    pared en S, borde redondo con un relieve suave y fundido con la ladera. Cambia h.
    Devuelve [(x, y, radio del crater, nivel de la lava en m)] (x, y y radio en vertices)."""
    lagos = []
    for cx, cy, cumbre, rad in PR.VOLC:
        X, Y, rc = cx * PR.PX_A_VERT, cy * PR.PX_A_VERT, RADIO_CRATER * rad * PR.PX_A_VERT
        x0, x1 = int(X - 2.4 * rc), int(X + 2.4 * rc) + 2
        y0, y1 = int(Y - 2.4 * rc), int(Y + 2.4 * rc) + 2
        sub = h[y0:y1, x0:x1]
        yy, xx = np.mgrid[y0:y1, x0:x1]
        q = np.hypot(xx - X, yy - Y) / rc
        ang = np.arctan2(yy - Y, xx - X)
        # Altura del borde segun la direccion, muy suavizada (el borde ondula, sin dientes)
        n = 72
        k = ((ang + np.pi) / (2 * np.pi) * n).astype(int) % n
        anillo = (q > 1.08) & (q < 1.35)
        media = float(sub[anillo].mean())
        z = np.array([sub[anillo & (k == i)].mean() if (anillo & (k == i)).any() else media for i in range(n)])
        g = np.exp(-0.5 * ((np.arange(n) - n // 2) / 5.0) ** 2)
        z = np.real(np.fft.ifft(np.fft.fft(z) * np.fft.fft(np.fft.ifftshift(g / g.sum()))))
        z = media + 0.5 * (z - media)
        borde = np.interp((ang + np.pi) / (2 * np.pi) * n - 0.5, np.arange(-1, n + 1), np.r_[z[-1], z, z[0]])
        nivel = float(z.min()) - 11.0
        cae = max(0.0, media - float(sub[(q > 1.85) & (q < 2.0)].mean())) / 0.72
        t = np.clip((q - 0.80) / 0.32, 0, 1)
        t = t * t * (3 - 2 * t)
        perfil = (nivel - 6.0) * (1 - t) + borde * t - cae * np.maximum(q - 1.16, 0.0)
        w = np.clip((q - 1.12) / 0.9, 0, 1)
        w = w * w * (3 - 2 * w)
        nuevo = (perfil * (1 - w) + sub * w).astype(np.float32)
        liso = cv2.GaussianBlur(nuevo, (0, 0), 1.2)
        wl = np.clip((1.9 - q) / 0.4, 0, 1)
        sub[:] = nuevo * (1 - wl) + liso * wl
        lagos.append((X, Y, rc, nivel))
        print("  crater en (%d, %d): borde %.0f a %.0f m, lava a %.0f m, radio %.0f m" % (
            cx, cy, z.min(), z.max(), nivel, rc * PR.ESPACIADO_M))
    return lagos


def trazar_coladas(h, lagos, mapa_v, rng):
    """Camino de cada colada: nace dentro del lago, sale por una muesca del borde y baja por la maxima pendiente.
    Se para al llegar al llano o a una hondonada (antes seguia dando vueltas y la malla se plegaba)."""
    suave = cv2.GaussianBlur(h, (0, 0), 2.5)
    gy, gx = np.gradient(suave)
    trazos = []
    for (X, Y, rc, nivel), (cx, cy, cumbre, rad) in zip(lagos, PR.VOLC):
        R = rad * PR.PX_A_VERT
        x0, y0 = int(max(0, X - 2 * R)), int(max(0, Y - 2 * R))
        ys, xs = np.nonzero(mapa_v[y0:int(Y + 2 * R), x0:int(X + 2 * R)] > 0.3)
        hist, bordes = np.histogram(np.arctan2(ys + y0 - Y, xs + x0 - X), bins=12, range=(-np.pi, np.pi))
        candidatos = [(bordes[i] + bordes[i + 1]) / 2 for i in np.argsort(-hist) if hist[i] > 0]
        candidatos += list(rng.uniform(-np.pi, np.pi, 60))
        angulos = []
        for a in candidatos:                       # tres direcciones bien separadas (80 grados o mas)
            if len(angulos) < 3 and all(abs((a - b + np.pi) % (2 * np.pi) - np.pi) > 1.4 for b in angulos):
                angulos.append(a)
        for ang in angulos:
            vx, vy = np.cos(ang), np.sin(ang)
            puntos = [(X + vx * d, Y + vy * d) for d in np.arange(0.45 * rc, 1.5 * rc, 1.0)]
            x, y = puntos[-1]
            zmin, imin = 1e9, len(puntos)
            for _ in range(int(R * rng.uniform(1.0, 1.5))):
                ix, iy = int(round(x)), int(round(y))
                if not (3 <= ix < h.shape[1] - 3 and 3 <= iy < h.shape[0] - 3):
                    break
                z = float(suave[iy, ix])
                if z < zmin - 1.0:
                    zmin, imin = z, len(puntos)
                if len(puntos) - imin > 10 or z > zmin + 3.0 or z < 4.0:
                    break                          # ya no baja: aqui acaba la colada
                bx, by = -gx[iy, ix], -gy[iy, ix]
                n = max(1e-6, np.hypot(bx, by))
                vx, vy = 0.8 * vx + 0.2 * bx / n, 0.8 * vy + 0.2 * by / n
                k = max(1e-6, np.hypot(vx, vy))
                vx, vy = vx / k, vy / k
                x, y = x + vx, y + vy
                puntos.append((x, y))
            puntos = puntos[:imin + 3]
            anchos = [(3.2 - 2.2 * i / len(puntos)) * (R / 150.0) + 0.5 for i in range(len(puntos))]
            trazos.append((puntos, anchos))
    return trazos


def radio_curva(X, Y):
    """Radio de la curva en cada punto de un trazo."""
    dx, dy = np.gradient(X), np.gradient(Y)
    ddx, ddy = np.gradient(dx), np.gradient(dy)
    return (dx * dx + dy * dy) ** 1.5 / np.maximum(np.abs(dx * ddy - dy * ddx), 1e-9)


def suavizar(v, k):
    """Media movil que deja fijos los extremos."""
    r = np.concatenate([2 * v[0] - v[k:0:-1], v, 2 * v[-1] - v[-2:-k - 2:-1]])
    return np.convolve(r, np.ones(2 * k + 1) / (2 * k + 1), "valid")


def cauces(h, trazos, lagos):
    """La lava va DENTRO del terreno, como un rio: su superficie baja siempre y es plana de lado a lado; el lecho
    se excava por debajo, a los lados hay diques de lava enfriada y, donde corta un monte (el borde del crater),
    las paredes son laderas y no cortes verticales. Ninguna curva es mas cerrada que el ancho de la malla.
    Cambia h (metros) y devuelve las cintas para lava.json (malla densa, cada ~2 m) y la zona de roca."""
    s, E = PR.ESPACIADO_M * 100.0, PR.ESPACIADO_M
    H, W = h.shape
    base = h.copy()                      # el terreno, con la lava en lugar del fondo de los lagos
    en_lago = np.zeros(h.shape, bool)
    for X0, Y0, rc, nivel in lagos:
        a, b, r = int(X0 - 2 * rc), int(Y0 - 2 * rc), int(4 * rc)
        yy, xx = np.mgrid[b:b + r, a:a + r]
        q = np.hypot(xx - X0, yy - Y0) / rc
        sub = base[b:b + r, a:a + r]
        sub[q < 1.15] = nivel + 0.3
        en_lago[b:b + r, a:a + r] |= q < 1.0
    zona = np.zeros(h.shape, bool)
    ocupado = np.zeros(h.shape, bool)
    hechas = []
    for puntos, anchos in trazos:
        if len(puntos) < 45:
            continue
        P = np.array(puntos, np.float64)
        acum = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1])))])
        t = np.arange(0.0, acum[-1], 0.25)            # filas cada 0,25 vertices (~2 m)
        X, Y = np.interp(t, acum, P[:, 0]), np.interp(t, acum, P[:, 1])
        medio = np.clip(np.interp(t, acum, anchos) * 0.7, 2.2, 3.5)
        for _ in range(60):                           # curvas siempre mas abiertas que la malla
            X, Y = suavizar(X, 12), suavizar(Y, 12)
            if (radio_curva(X, Y)[4:-4] > 2.6 * medio[4:-4]).all():
                break
        corte = len(t)
        for i in range(60, len(t)):                   # si llega a otra colada, acaba antes de tocarla
            ix, iy = int(round(X[i])), int(round(Y[i]))
            r = int(np.ceil(2.6 * medio[i]))
            if ocupado[max(0, iy - r):iy + r + 1, max(0, ix - r):ix + r + 1].any():
                corte = i
                break
        if corte < 160:
            continue
        X, Y, medio = X[:corte], Y[:corte], medio[:corte]
        d = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))])
        zr = np.array([altura(base, x, y) for x, y in zip(X, Y)])
        z1 = np.minimum.accumulate(np.minimum(suavizar(zr, 25), zr))
        zs = np.minimum.accumulate(suavizar(z1, 14)) - 0.4
        n_f = len(X)
        i = np.arange(n_f)
        fin_k = np.clip(np.minimum(i / 20.0, (n_f - 1 - i) / 40.0), 0.0, 1.0)
        medio = medio * (0.55 + 0.45 * fin_k)
        zs = zs - 1.5 * (1.0 - fin_k)
        # Para cada vertice del terreno cercano: distancia al eje y datos del punto del eje mas proximo
        r = 22
        x0, x1 = max(0, int(X.min()) - r), min(W, int(X.max()) + r + 2)
        y0, y1 = max(0, int(Y.min()) - r), min(H, int(Y.max()) + r + 2)
        dist = np.full((y1 - y0, x1 - x0), 1e6, np.float32)
        cual = np.zeros(dist.shape, np.int32)
        for j in range(n_f):
            a0, a1 = max(x0, int(X[j]) - r), min(x1, int(X[j]) + r + 1)
            b0, b1 = max(y0, int(Y[j]) - r), min(y1, int(Y[j]) + r + 1)
            yy, xx = np.ogrid[b0:b1, a0:a1]
            dd = np.hypot(xx - X[j], yy - Y[j])
            c = (slice(b0 - y0, b1 - y0), slice(a0 - x0, a1 - x0))
            m = dd < dist[c]
            dist[c][m] = dd[m]
            cual[c][m] = j
        cerca = dist < r
        cd = np.where(cerca, dist / medio[cual], 99.0)
        hechas.append(dict(X=X, Y=Y, d=d, zs=zs, medio=medio, fin=fin_k, caja=(y0, y1, x0, x1), cd=cd, dist=dist,
                           cz=zs[cual], cm=medio[cual], cf=fin_k[cual]))
        ocupado[y0:y1, x0:x1] |= cd < 2.0
    # 1) Laderas y diques
    for c in hechas:
        y0, y1, x0, x1 = c["caja"]
        sub, cd = h[y0:y1, x0:x1], c["cd"]
        # Lo que sobresale se rebaja: del todo junto a la lava y cada vez menos al alejarse (sin corte al final)
        tope = c["cz"] + 1.2 + np.maximum(cd - 1.7, 0.0) * c["cm"] * E * 0.9
        u = np.clip((c["dist"] - 1.7 * c["cm"]) / (20.0 - 1.7 * c["cm"]), 0, 1)
        u = 1.0 - u * u * (3 - 2 * u)
        sub -= np.where(cd < 90, np.maximum(sub - tope, 0.0) * u, 0.0).astype(np.float32)
        w = np.where(cd < 1.9, 1.0, 0.5 + 0.5 * np.cos(np.pi * np.clip((cd - 1.9) / 1.3, 0, 1)))
        dique = (cd < 3.2) & ~en_lago[y0:y1, x0:x1]
        sub[dique] += (w * np.maximum(c["cz"] + 1.2 - sub, 0.0))[dique]
        zona[y0:y1, x0:x1] |= cd < 2.4
    # 2) Aristas redondeadas alrededor de los cauces, y despues el lecho
    peso = cv2.GaussianBlur(cv2.dilate(zona.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 2.0)
    h[:] = h * (1 - peso) + cv2.GaussianBlur(h, (0, 0), 1.0) * peso
    for c in hechas:
        y0, y1, x0, x1 = c["caja"]
        sub, cd = h[y0:y1, x0:x1], c["cd"]
        hondo = (0.8 + 1.4 * (1.0 - np.clip(cd / 1.2, 0, 1) ** 2)) * c["cf"] - 1.0 * (1.0 - c["cf"])
        np.minimum(sub, np.where(cd < 1.2, c["cz"] - hondo, np.inf), out=sub)
    # 3) Ajuste fino: se corrige solo lo que falte (suelo bajo la lava por dentro, dique por encima en el borde)
    cols = 13
    f = np.linspace(-1.0, 1.0, cols)
    for c in hechas:
        nx, ny = np.gradient(c["Y"]), -np.gradient(c["X"])
        n = np.maximum(np.hypot(nx, ny), 1e-6)
        o = f[None, :] * 1.7 * c["medio"][:, None]
        c["o"] = o
        c["VX"], c["VY"] = c["X"][:, None] + (nx / n)[:, None] * o, c["Y"][:, None] + (ny / n)[:, None] * o
        c["VZ"] = c["zs"][:, None] + 0.25 * np.maximum(0.0, 1.0 - (f[None, :] / 0.6) ** 2)

    def suelo_en(x, y):
        ix, iy = np.clip(x.astype(int), 0, W - 2), np.clip(y.astype(int), 0, H - 2)
        fx, fy = x - ix, y - iy
        return ix, iy, ((h[iy, ix] * (1 - fx) + h[iy, ix + 1] * fx) * (1 - fy)
                        + (h[iy + 1, ix] * (1 - fx) + h[iy + 1, ix + 1] * fx) * fy)

    def corregir(ix, iy, falta, signo):
        for a in (0, 1):
            for b in (0, 1):
                acum_ = np.zeros_like(h)
                np.maximum.at(acum_, (iy + a, ix + b), falta)
                h[:] = h + signo * acum_
    for vuelta in range(6):
        for c in hechas:
            vivo = c["fin"] > 0.5
            fuera = ~en_lago[np.clip(c["VY"].astype(int), 0, H - 1), np.clip(c["VX"].astype(int), 0, W - 1)]
            k = [0, 1, cols - 2, cols - 1]
            ix, iy, z = suelo_en(c["VX"][:, k], c["VY"][:, k])
            falta = np.where(fuera[:, k] & vivo[:, None], np.maximum(c["VZ"][:, k] + 0.2 - z, 0.0), 0.0)
            corregir(ix, iy, falta.astype(np.float32), 0.6)
        for c in hechas:
            vivo = c["fin"] > 0.5
            k = slice(3, cols - 3)
            ix, iy, z = suelo_en(c["VX"][:, k], c["VY"][:, k])
            falta = np.where(vivo[:, None], np.maximum(z - (c["VZ"][:, k] - 0.45), 0.0), 0.0)
            corregir(ix, iy, falta.astype(np.float32), -1.0)
    cintas = []
    for c in hechas:
        # El borde de la malla, siempre metido bajo el suelo (como mucho 3 m: nunca una cortina)
        fuera = ~en_lago[np.clip(c["VY"].astype(int), 0, H - 1), np.clip(c["VX"].astype(int), 0, W - 1)]
        for k, margen in ((0, 0.6), (1, 0.3), (2, 0.1), (cols - 3, 0.1), (cols - 2, 0.3), (cols - 1, 0.6)):
            z = suelo_en(c["VX"][:, k], c["VY"][:, k])[2]
            bajo = np.clip(z - margen, c["VZ"][:, k] - 3.0, c["VZ"][:, k])
            c["VZ"][:, k] = np.where(fuera[:, k], bajo, c["VZ"][:, k] - margen)
        n_f = len(c["X"])
        verts = np.stack([c["VX"] * s, c["VY"] * s, c["VZ"] * 100.0], -1).reshape(-1, 3).round(1).tolist()
        # UV0 en metros (a lo largo, a lo ancho); UV1 = (cuanto al borde 0..1, 1 lejos de los extremos)
        uv = np.stack([np.repeat(c["d"][:, None] * E, cols, 1), c["o"] * E], -1).reshape(-1, 2).round(3).tolist()
        uv2 = np.stack([np.repeat(np.abs(f)[None, :], n_f, 0), np.repeat(c["fin"][:, None], cols, 1)], -1)
        cintas.append({"vertices": verts, "uv": uv, "uv2": uv2.reshape(-1, 2).round(3).tolist(), "filas": n_f,
                       "columnas": cols, "pegar": False})
    print("Cauces de lava: %d coladas" % len(cintas))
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
        lagos = crateres_llenos(h)
        trazos = trazar_coladas(h, lagos, coladas(h.shape), np.random.default_rng(11))
        cintas, zona = cauces(h, trazos, lagos)
        cv2.imwrite(A.ALTURAS, A.a_valor(h))
        # El disco llega hasta dentro de la pared del crater (que lo tapa)
        discos = [{"centro": [round(X * PR.ESPACIADO_M * 100.0, 1), round(Y * PR.ESPACIADO_M * 100.0, 1)],
                   "radio_cm": round(1.03 * rc * PR.ESPACIADO_M * 100.0, 1), "z_cm": round(nivel * 100.0, 1)}
                  for X, Y, rc, nivel in lagos]
        with open(os.path.join(A.GEN, "lava.json"), "w", encoding="utf-8") as f:
            json.dump({"cintas": cintas, "lagos": discos}, f)
        # Mascara del suelo: el cauce y los diques son roca volcanica oscura (lava enfriada, valor 0,33 = costra
        # sin brillo en material_terreno.py) que se funde poco a poco con la ladera; asi el borde de la lava no
        # contrasta. La lava que brilla es siempre la malla: el interior de los crateres tambien es solo roca.
        forma = ((h.shape[0] + 1) // 2, (h.shape[1] + 1) // 2)
        roca = cv2.GaussianBlur(zona.astype(np.float32), (0, 0), 3.0)
        roca = np.clip(roca * 2.2, 0.0, 1.0)
        ruido = cv2.GaussianBlur(np.random.default_rng(5).random(h.shape).astype(np.float32), (0, 0), 2.0)
        roca = np.clip(roca * (0.75 + 0.5 * (ruido - ruido.mean()) / max(ruido.std() * 3, 1e-6) + 0.25), 0, 1)
        lava = cv2.resize(roca, (forma[1], forma[0]), interpolation=cv2.INTER_AREA) * 0.33
        yy, xx = np.mgrid[0:forma[0], 0:forma[1]]
        for X, Y, rc, _ in lagos:
            q = np.hypot(xx - X / 2.0, yy - Y / 2.0) / (rc / 2.0)
            lava = np.maximum(lava, 0.33 * np.clip((1.35 - q) / 0.3, 0, 1))
        lava = cv2.GaussianBlur(lava, (0, 0), 0.8)
        cv2.imwrite(LAVA_PNG, (np.clip(lava, 0, 1) * 255 + 0.5).astype(np.uint8))
        print("Alturas con cauces -> %s; lava.json con %d coladas y %d lagos" % (A.ALTURAS, len(cintas), len(discos)))
        # La cordillera volcanica (Tools/cordillera_volcanica.py) va encima: sustituye los volcanes de su zona
        import subprocess
        subprocess.run([sys.executable, os.path.join(RAIZ, "Tools", "cordillera_volcanica.py"), "--desde_actual"], check=True)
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
