"""Plano de la Ciudad de la pagoda (E1): donde va cada casa, calle, muralla, farola y arbol.

La ciudad llena TODO el claro sin arboles (radio 1380 m: tamano_m de datos_unreal.json / 2 + 80 m de arboles_mapa.py):
  - recinto central con la gran pagoda sobre terrazas;
  - barrios en cuadricula hasta la muralla (r = 1197 m), con avenidas, plazas con mercado, parques y templos;
  - arrabales en anillos por fuera de la muralla, hasta los primeros arboles.
Al final busca los huecos que quedan y los rellena con casas pequenas, arboles y matas.
Salidas en SourceAssets/GranContinente/generado/ciudades/: pagoda.json (copias y suelo) y T_PagodaSuelo.png (mascara).
Necesita las medidas de los edificios (Saved/Historia/pagoda/medidas.json, de Scripts/Python/pagoda_edificios.py).
Despues: Scripts/Python/ciudad_pagoda.py. Uso: python Tools/ciudad_pagoda_plano.py [--vista Saved/Historia/pagoda/ciudad.png]
"""

import argparse
import json
import math
import os
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
import parametros as PR  # noqa: E402

GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
SAL = os.path.join(GEN, "ciudades")
R_CLARO = 1380.0        # m: aqui empiezan los arboles
R_MURALLA = 1197.0
R_SUELO = 1392.0        # el suelo de la ciudad se mete un poco bajo los primeros arboles
CALLE, AVENIDA, EJE = 8.0, 16.0, 32.0
FONDO, LARGO = 44.0, 112.0          # manzana: dos filas de casas espalda con espalda
MASC = 4096                          # px de la mascara del suelo
ALZA = 0.10                          # m del suelo de la ciudad sobre el terreno
rng = np.random.default_rng(21)


class Ciudad:
    def __init__(self, medidas, alt, cx, cy):
        self.med = medidas
        self.alt, self.cx, self.cy = alt, cx, cy     # centro en metros desde la esquina del landscape
        self.copias = {}
        self.k = MASC / (2 * R_SUELO)                # px por metro
        self.ocupado = np.zeros((MASC, MASC), np.uint8)   # 1 = edificio u objeto grande
        self.suelo = np.zeros((MASC, MASC, 3), np.uint8)  # R calle, G plaza o avenida, B hierba (se ve el terreno)
        self.cesped = []

    # --- utilidades -------------------------------------------------------------------------------------------
    def z(self, x, y):
        u, v = (self.cx + x) / PR.ESPACIADO_M, (self.cy + y) / PR.ESPACIADO_M
        i, j = int(u), int(v)
        a, b = u - i, v - j
        h = self.alt
        return float(h[j, i] * (1 - a) * (1 - b) + h[j, i + 1] * a * (1 - b) + h[j + 1, i] * (1 - a) * b + h[j + 1, i + 1] * a * b)

    def px(self, x, y):
        return ((np.asarray(x) + R_SUELO) * self.k, (np.asarray(y) + R_SUELO) * self.k)

    def caja(self, nombre, x, y, giro, esc, margen=0.0):
        """Esquinas (m) de la caja de una malla ya colocada."""
        m = self.med[nombre]
        a = math.radians(giro)
        x0, y0 = m["min"][0] / 100 * esc - margen, m["min"][1] / 100 * esc - margen
        x1, y1 = m["max"][0] / 100 * esc + margen, m["max"][1] / 100 * esc + margen
        return np.array([(x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a))
                         for px, py in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])

    def _poli(self, p):
        u, v = self.px(p[:, 0], p[:, 1])
        return np.round(np.stack([u, v], 1)).astype(np.int32)

    def libre(self, p):
        q = self._poli(p)
        a, b = np.maximum(q.min(0), 0), np.minimum(q.max(0) + 1, MASC)
        if (b <= a).any():
            return False
        t = np.zeros((b[1] - a[1], b[0] - a[0]), np.uint8)
        cv2.fillConvexPoly(t, q - a, 1)
        return not (self.ocupado[a[1]:b[1], a[0]:b[0]] & t).any()

    def ocupar(self, p):
        cv2.fillConvexPoly(self.ocupado, self._poli(p), 1)

    def pintar(self, canal, p):
        capa = self.suelo[:, :, canal].copy()
        cv2.fillPoly(capa, [np.round(np.stack(self.px(p[:, 0], p[:, 1]), 1) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        self.suelo[:, :, canal] = capa

    def rect(self, canal, x0, y0, x1, y1):
        self.pintar(canal, np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float))

    def poner(self, nombre, x, y, giro=0.0, esc=1.0, z=None, hundir=0.0, color=0, esc_z=None):
        if z is None:
            z = self.z(x, y) + ALZA
        self.copias.setdefault("%s|%d" % (nombre, color), []).append(
            [round(float(v), 3) for v in (x, y, z - hundir, giro % 360, esc, esc_z or esc)])

    def edificio(self, nombre, x, y, giro, esc=1.0, color=0, margen=0.3, comprobar=True):
        p = self.caja(nombre, x, y, giro, esc, margen)
        if comprobar and not self.libre(p):
            return False
        # Suelo: el punto mas alto de su planta (el zocalo de piedra tapa el lado bajo)
        x0, y0, x1, y1 = [v / 100 * esc for v in self.med[nombre]["planta"]]
        a = math.radians(giro)
        w = np.array([(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)) for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
        q = np.vstack([w, w.mean(0)[None], (w + np.roll(w, 1, 0)) / 2])
        self.poner(nombre, x, y, giro, esc, max(self.z(*s) for s in q) + ALZA - 0.04, color=color)
        self.ocupar(p)
        return True


CENTRO = {"CasaRoja1": 2, "CasaRoja2": 4, "CasaGrande": 4, "CasaGris3": 3, "CasaGris2": 1}
MEDIO = {"CasaRoja1": 2, "CasaRoja2": 2, "CasaGrande": 1.5, "CasaGris3": 3, "CasaGris2": 3, "CasaGris1": 3}
FUERA = {"CasaRoja1": 1, "CasaGris1": 3, "CasaGris2": 3, "CasaGris3": 1, "Paja1": 2}
ALDEA = {"Paja1": 5, "Paja2": 2, "CasaGris1": 2, "CasaGris2": 2, "CasaRoja1": 0.7}
# Frente (ancho a lo largo de la calle) y fondo salen de las medidas; la fachada mira a +X


def elegir(tabla):
    n = list(tabla)
    p = np.array([tabla[k] for k in n], float)
    return n[rng.choice(len(n), p=p / p.sum())]


def color_tejado(x, y):
    """0 = el del pack; 1 azul pizarra, 2 verde jade, 3 teja roja. Cada barrio tiene el suyo, con algo de mezcla."""
    i, j = int((x + 5000) // 216), int((y + 5000) // 248)
    barrio = (0, 3, 1, 0, 2, 3, 0)[(i * 5 + j * 3 + (i * j) % 4) % 7]
    return barrio if rng.random() < 0.72 else int(rng.choice(4, p=[0.5, 0.2, 0.1, 0.2]))


def fila(c, x, y, largo, dx, dy, giro, tabla, r_max, hueco=(0.6, 2.2)):
    """Casas pegadas a una calle: empieza en (x, y), avanza en (dx, dy) y miran hacia 'giro'."""
    a = math.radians(giro)
    fx, fy = math.cos(a), math.sin(a)
    s, n, fallos = 0.5, 0, 0
    while s < largo - 8 and fallos < 12:
        nombre = elegir(tabla)
        m = c.med[nombre]
        y0, y1 = m["min"][1] / 100, m["max"][1] / 100
        ancho = y1 - y0
        if s + ancho > largo:
            fallos += 1
            continue
        # Eje Y local en el mundo = (-sin, cos). Si va en contra del avance, se usa el otro borde
        signo = 1.0 if (-fy * dx + fx * dy) > 0 else -1.0
        s0 = s - y0 if signo > 0 else s + y1
        frente = m["max"][0] / 100 + 0.5
        px, py = x + dx * s0 - fx * frente, y + dy * s0 - fy * frente
        if np.hypot(*c.caja(nombre, px, py, giro, 1.0).T).max() < r_max and c.edificio(nombre, px, py, giro, color=color_tejado(px, py), margen=0.0):
            n += 1
            # Adornos junto a la fachada
            if rng.random() < 0.45:
                q = s + rng.uniform(1.5, max(ancho - 1.5, 2))
                obj = elegir({"SM_flower_box_01": 3, "SM_box_01": 1, "SM_box_04": 2, "SM_bench_01": 2, "SM_bamboo_box_01": 1})
                c.poner(obj, x + dx * q + fx * 0.6, y + dy * q + fy * 0.6, giro + 90)
            s += ancho + rng.uniform(*hueco)
        else:
            s += 4.0
    return n


def muro(c, x0, y0, x1, y1, esc, cada_torre, huecos=()):
    """Muralla recta de (x0,y0) a (x1,y1). huecos = [(distancia, ancho)] para las puertas."""
    L = math.hypot(x1 - x0, y1 - y0)
    dx, dy, g = (x1 - x0) / L, (y1 - y0) / L, math.degrees(math.atan2(y1 - y0, x1 - x0))
    tramos, s = [], 0.0
    for d, w in sorted(huecos):
        tramos.append((s, d - w / 2))
        s = d + w / 2
    tramos.append((s, L))
    for a, b in tramos:
        n = max(1, int(round((b - a) / (15.8 * esc))))
        paso = (b - a) / n
        for i in range(n):
            t = a + (i + 0.5) * paso
            x, y = x0 + dx * t, y0 + dy * t
            z = max(c.z(x + dx * u * paso / 2, y + dy * u * paso / 2) for u in (-1, 0, 1)) + ALZA
            c.poner("Muralla", x, y, g, esc, z)
            c.ocupar(c.caja("Muralla", x, y, g, esc, 0.2))
        for i in range(0, n + 1):
            if i % cada_torre == 0 or i == n:
                t = a + i * paso
                c.poner("TorreMuralla", x0 + dx * t, y0 + dy * t, g, esc * 1.05)
                c.ocupar(c.caja("TorreMuralla", x0 + dx * t, y0 + dy * t, g, esc * 1.05))


def farolas(c, x0, y0, x1, y1, cada, lado, r_max, malla="SM_lamppost_01", giro_extra=0.0):
    L = math.hypot(x1 - x0, y1 - y0)
    dx, dy = (x1 - x0) / L, (y1 - y0) / L
    g = math.degrees(math.atan2(dy, dx)) + giro_extra
    for i in range(int(L / cada)):
        s = (i + 0.5) * cada
        x, y = x0 + dx * s - dy * lado, y0 + dy * s + dx * lado
        if math.hypot(x, y) < r_max and c.libre(np.array([(x - .3, y - .3), (x + .3, y - .3), (x + .3, y + .3), (x - .3, y + .3)])):
            c.poner(malla, x, y, g)


def arbol(c, x, y, nombre=None, esc=None, radio=1.2):
    nombre = nombre or elegir({"SM_tree_01": 2, "SM_tree_02": 1, "SM_tree_04": 3, "SM_tree_03": 1})
    p = np.array([(x - radio, y - radio), (x + radio, y - radio), (x + radio, y + radio), (x - radio, y + radio)])
    if not c.libre(p):
        return False
    c.poner(nombre, x, y, rng.uniform(0, 360), esc or rng.uniform(0.75, 1.15), hundir=0.1, color=int(rng.random() < 0.72))
    c.ocupar(p)
    return True


def recinto(c, hx, hy):
    """Centro: terrazas, gran pagoda, pagodas laterales, templetes y muralla interior. hx, hy = media caja (m)."""
    c.rect(1, -hx, -hy, hx, hy)
    mx, my = hx - 14, hy - 14
    puerta = 1.7
    for x0, y0, x1, y1 in ((-mx, -my, mx, -my), (mx, -my, mx, my), (mx, my, -mx, my), (-mx, my, -mx, -my)):
        L = abs(x1 - x0) + abs(y1 - y0)
        muro(c, x0, y0, x1, y1, 1.15, 3, [(L / 2, 20.0)])
    for x, y, g in ((mx, 0, 0), (-mx, 0, 180), (0, my, 90), (0, -my, -90)):
        c.poner("Puerta", x, y, g, puerta)
        c.ocupar(c.caja("Puerta", x, y, g, puerta))
    base = max(c.z(x, y) for x in (-80, 0, 80) for y in (-80, 0, 80)) + ALZA
    c.terrazas = dict(base=round(base, 3), medias=[78.0, 66.0, 55.0], alto=4.0, ancho_escalera=22.0)
    cima = base + 12.0
    c.poner("GranPagoda", 0, 0, 0, 2.6, cima + 0.02)
    c.ocupar(np.array([(-104, -104), (104, -104), (104, 104), (-104, 104)], float) * 0.95)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.edificio("PagodaLado", sx * (mx - 45), sy * (my - 42), 0 if sx < 0 else 180, 1.6, margen=0)
            c.edificio("Templete", sx * (mx - 45), sy * 60, 0, 1.25, margen=0)
            c.edificio("Templete", sx * 62, sy * (my - 42), 0, 1.25, margen=0)
            for x, y in ((sx * 17, sy * (my - 22)), (sx * (mx - 22), sy * 17)):      # estatuas a los lados de las puertas
                g = -90 * sy if abs(y) > abs(x) else (180 if sx > 0 else 0)
                c.poner("SM_statue_platform_01", x, y, 0, 1.0)
                c.poner("SM_statue_01", x, y, g, 1.0, c.z(x, y) + ALZA + 1.08)
                c.ocupar(np.array([(x - 2.5, y - 2.5), (x + 2.5, y - 2.5), (x + 2.5, y + 2.5), (x - 2.5, y + 2.5)]))
    for s in np.arange(-mx + 12, mx - 11, 11.0):
        for sy in (-1, 1):
            if abs(s) > 16:
                arbol(c, s, sy * (my - 9))
    for s in np.arange(-my + 16, my - 15, 11.0):
        for sx in (-1, 1):
            if abs(s) > 16:
                arbol(c, sx * (mx - 9), s)
    # Jardines de cerezos en las cuatro esquinas
    for sx in (-1, 1):
        for sy in (-1, 1):
            for a, b, d, e in ((24, 102, mx - 16, my - 16), (102, 24, mx - 16, 94)):
                x0, x1 = sorted((sx * a, sx * d))
                y0, y1 = sorted((sy * b, sy * e))
                c.rect(2, x0, y0, x1, y1)
                c.cesped.append([x0, y0, x1, y1])
                for _ in range(int((x1 - x0) * (y1 - y0) / 38)):
                    arbol(c, rng.uniform(x0 + 3, x1 - 3), rng.uniform(y0 + 3, y1 - 3), radio=2.3)
    for d in np.arange(108, max(mx, my) - 12, 12.0):
        for lado in (-12, 12):
            for g in range(4):
                a = math.radians(90 * g)
                if d < (mx if g % 2 == 0 else my) - 12:
                    x, y = d * math.cos(a) - lado * math.sin(a), d * math.sin(a) + lado * math.cos(a)
                    c.poner("SM_flag_banner_01" if int(d / 12) % 2 else "SM_lamppost_01", x, y, 90 * g + 90)


def plaza(c, x0, y0, x1, y1, templo):
    """Plaza con templo de barrio o con mercado."""
    c.rect(1, x0, y0, x1, y1)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if templo:
        c.edificio("PagodaLado", mx, my, 90 if rng.random() < .5 else -90, 1.15, margen=1)
    else:
        c.edificio("Templete", mx, my, 0, 1.0, margen=2)
    for x in np.arange(x0 + 5, x1 - 4, 8.0):
        for y in np.arange(y0 + 5, y1 - 4, 8.5):
            borde = min(x - x0, x1 - x, y - y0, y1 - y) < 6
            if borde and rng.random() < 0.55:
                arbol(c, x, y)
            elif not borde and not templo and rng.random() < 0.8:
                g = 90 * rng.integers(4)
                t = elegir({"SM_market_tent_01": 1, "SM_market_tent_02": 1})
                p = np.array([(x - 2.6, y - 2.6), (x + 2.6, y - 2.6), (x + 2.6, y + 2.6), (x - 2.6, y + 2.6)])
                if c.libre(p):
                    c.poner(t, x, y, g)
                    c.poner(elegir({"SM_box_01": 1, "SM_box_02": 1, "SM_bamboo_box_01": 1}), x + 2.2, y + 3.2, g)
                    c.ocupar(p)
            elif templo:
                p = np.array([(x - 1.5, y - 1.5), (x + 1.5, y - 1.5), (x + 1.5, y + 1.5), (x - 1.5, y + 1.5)])
                if c.libre(p):
                    c.poner("SM_stone_flower_bed_02", x, y)
                    c.poner("SM_bush_flower_01", x, y, rng.uniform(0, 360), 0.9, c.z(x, y) + ALZA + 0.8)
                    c.ocupar(p)


def parque(c, x0, y0, x1, y1):
    """Parque: cesped de verdad (sin suelo de ciudad), templete, caminos, cerezos y bambu."""
    c.rect(2, x0 + 2, y0 + 2, x1 - 2, y1 - 2)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    c.cesped += [[a, b, d, e] for a, d in ((x0 + 2, mx - 1.6), (mx + 1.6, x1 - 2)) for b, e in ((y0 + 2, my - 1.6), (my + 1.6, y1 - 2))]
    capa = c.suelo[:, :, 2].copy()
    for p in (np.array([(x0, my - 1.6), (x1, my - 1.6), (x1, my + 1.6), (x0, my + 1.6)]),
              np.array([(mx - 1.6, y0), (mx + 1.6, y0), (mx + 1.6, y1), (mx - 1.6, y1)])):
        cv2.fillPoly(capa, [c._poli(p)], 0)
    c.suelo[:, :, 2] = capa
    c.edificio("Templete", mx, my, 0, 1.0, margen=1)
    n = int((x1 - x0) * (y1 - y0) / 42)
    for _ in range(n):
        x, y = rng.uniform(x0 + 4, x1 - 4), rng.uniform(y0 + 4, y1 - 4)
        if abs(x - mx) < 3 or abs(y - my) < 3:
            continue
        if rng.random() < 0.25:
            arbol(c, x, y, elegir({"SM_bamboo_01": 1, "SM_bamboo_02": 1, "SM_bamboo_03": 1}), radio=0.9)
        else:
            arbol(c, x, y, radio=1.8)
    for s in np.arange(y0 + 8, y1 - 6, 16):
        c.poner("SM_bench_01", mx + 2.2, s, 90)


def barrios(c):
    """Cuadricula entre los ejes, desde el recinto hasta la muralla."""
    def cortes(paso, cada):
        s, v, i = EJE / 2, [], 0
        while s < R_MURALLA:
            v.append((s, s + paso))
            i += 1
            s += paso + (AVENIDA if i % cada == 0 else CALLE)
        return v
    cols, filas = cortes(FONDO, 4), cortes(LARGO, 2)
    hx, hy = cols[3][1] + AVENIDA / 2, filas[1][1] + AVENIDA / 2     # recinto: 4 columnas x 2 filas por cuadrante
    r_in = R_MURALLA - 14
    # Todo lo de dentro es calle por defecto; las manzanas se quitan despues (patios de tierra)
    ang = np.linspace(0, 2 * np.pi, 361)[:-1]
    c.pintar(0, np.stack([np.cos(ang), np.sin(ang)], 1) * (R_MURALLA - 2))
    manz = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i, (a0, a1) in enumerate(cols):
                for j, (b0, b1) in enumerate(filas):
                    if i < 4 and j < 2:
                        continue
                    x0, x1 = sorted((sx * a0, sx * a1))
                    y0, y1 = sorted((sy * b0, sy * b1))
                    cerca = math.hypot(a0, b0)
                    if cerca > r_in - 15:
                        continue
                    manz.append((x0, y0, x1, y1, math.hypot(a1, b1), math.hypot((a0 + a1) / 2, (b0 + b1) / 2), i, j))
    casas = 0
    recinto(c, hx - AVENIDA / 2, hy - AVENIDA / 2)
    patio = np.zeros((MASC, MASC), np.uint8)
    for x0, y0, x1, y1, lejos, r, i, j in manz:
        entero = lejos < r_in
        tipo = rng.random()
        if entero and tipo < 0.065:
            parque(c, x0, y0, x1, y1)
            continue
        if entero and tipo < 0.12:
            plaza(c, x0, y0, x1, y1, tipo < 0.085)
            continue
        cv2.fillPoly(patio, [c._poli(np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))], 255)
        tabla = CENTRO if r < 520 else (MEDIO if r < 900 else FUERA)
        casas += fila(c, x1, y0, y1 - y0, 0, 1, 0, tabla, r_in)
        casas += fila(c, x0, y0, y1 - y0, 0, 1, 180, tabla, r_in)
    dentro = np.zeros_like(patio)
    cv2.circle(dentro, (MASC // 2, MASC // 2), int((r_in - 4) * c.k), 255, -1)
    c.suelo[:, :, 0][(patio > 0) & (dentro > 0)] = 0
    # Ejes y avenidas: losas grandes, arboles y farolas
    R = R_CLARO + 8
    c.rect(1, -EJE / 2, -R, EJE / 2, R)
    c.rect(1, -R, -EJE / 2, R, EJE / 2)
    for g in range(4):
        a = math.radians(90 * g)
        ini = (hx if g % 2 == 0 else hy) + 4
        for d in np.arange(ini, R_MURALLA - 30, 12.0):
            for lado in (-11.5, 11.5):
                x, y = d * math.cos(a) - lado * math.sin(a), d * math.sin(a) + lado * math.cos(a)
                if int(round((d - ini) / 12)) % 3 == 2:
                    c.poner("SM_lamppost_01", x, y, 90 * g + 90)
                else:
                    arbol(c, x, y, "SM_tree_04" if rng.random() < .7 else "SM_tree_01", radio=0.6)
    for sg in (-1, 1):
        for k in range(4, len(cols) + 1, 4):
            if k <= len(cols):
                x = sg * (cols[k - 1][1] + AVENIDA / 2)
                y = math.sqrt(max(r_in ** 2 - x * x, 0))
                if y > 20:
                    c.rect(1, x - AVENIDA / 2, -y, x + AVENIDA / 2, y)
                    for d in np.arange(-y + 10, y - 8, 13.0):
                        if abs(d) > 20:
                            arbol(c, x, d, "SM_tree_04", radio=0.6) if int(d // 13) % 2 else c.poner("SM_lamppost_01", x, d, 0)
        for k in range(2, len(filas) + 1, 2):
            y = sg * (filas[k - 1][1] + AVENIDA / 2)
            x = math.sqrt(max(r_in ** 2 - y * y, 0))
            if x > 20:
                c.rect(1, -x, y - AVENIDA / 2, x, y + AVENIDA / 2)
                for d in np.arange(-x + 10, x - 8, 13.0):
                    if abs(d) > 20:
                        arbol(c, d, y, "SM_tree_04", radio=0.6) if int(d // 13) % 2 else c.poner("SM_lamppost_01", d, y, 90)
    # Farolas de las calles pequenas
    for x0, y0, x1, y1, lejos, r, i, j in manz:
        farolas(c, x1, y0, x1, y1, 28.0, -0.9, r_in, "SM_lamppost_03", 90)
        farolas(c, x0, y0, x0, y1, 28.0, 0.9, r_in, "SM_lamppost_03", -90)
    return casas, hx, hy


def muralla_exterior(c):
    esc, n = 1.6, 288
    hueco = math.degrees(27.0 / R_MURALLA)
    for k in range(4):
        a0, a1 = 90 * k + hueco, 90 * (k + 1) - hueco
        m = n // 4
        L = R_MURALLA * math.radians(a1 - a0) / m
        e = L / 15.85
        for i in range(m):
            a = math.radians(a0 + (i + 0.5) * (a1 - a0) / m)
            x, y, g = R_MURALLA * math.cos(a), R_MURALLA * math.sin(a), math.degrees(a) + 90
            tx, ty = -math.sin(a) * L / 2, math.cos(a) * L / 2
            c.poner("Muralla", x, y, g, e, max(c.z(x + tx * u, y + ty * u) for u in (-1, 0, 1)) + ALZA, esc_z=esc)
            c.ocupar(c.caja("Muralla", x, y, g, e, 0.3))
        for i in range(0, m + 1, 4):
            a = math.radians(a0 + i * (a1 - a0) / m)
            x, y = R_MURALLA * math.cos(a), R_MURALLA * math.sin(a)
            nombre = "Torre" if i % 12 == 0 else "TorreMuralla"
            ee = 1.0 if nombre == "Torre" else 1.75
            c.poner(nombre, x, y, math.degrees(a), ee)
            c.ocupar(c.caja(nombre, x, y, math.degrees(a), ee))
        a = math.radians(90 * k)
        x, y = R_MURALLA * math.cos(a), R_MURALLA * math.sin(a)
        c.poner("PuertaPueblo", x, y, 90 * k, 2.3, min(c.z(x, y), c.z(x - 15 * math.sin(a), y + 15 * math.cos(a)), c.z(x + 15 * math.sin(a), y - 15 * math.cos(a))) + ALZA)


def arrabales(c):
    """Anillos de casas por fuera de la muralla, hasta los arboles."""
    casas = 0
    ang = np.linspace(0, 2 * np.pi, 721)[:-1]
    uni = np.stack([np.cos(ang), np.sin(ang)], 1)
    caminos = [1211.0, 1253.0, 1295.0, 1337.0, 1377.0]
    for i, r in enumerate(caminos):
        capa = c.suelo[:, :, 0].copy()
        pts = np.round(np.stack(c.px(*(uni * r).T), 1) * 16).astype(np.int32)
        cv2.polylines(capa, [pts], True, 255, int(round((7.0 if i < 4 else 4.0) * c.k)), cv2.LINE_AA, 4)
        c.suelo[:, :, 0] = capa
    radiales = []
    for k in range(48):
        a = 2 * math.pi * k / 48
        if k % 12:
            p = np.array([(1205, -2.6), (1384, -2.6), (1384, 2.6), (1205, 2.6)])
            q = np.stack([p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a), p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a)], 1)
            c.pintar(0, q)
            radiales.append(q)
    via = np.zeros_like(c.ocupado)
    for q in radiales:
        cv2.fillPoly(via, [c._poli(q)], 1)
    for g in range(4):
        a = math.radians(90 * g)
        p = np.array([(1190, -17), (1400, -17), (1400, 17), (1190, 17)])
        q = np.stack([p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a), p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a)], 1)
        cv2.fillPoly(via, [c._poli(q)], 1)
    c.ocupado |= via
    for i, r in enumerate(caminos):
        for hacia in (1, -1):           # casas a los dos lados del camino: por fuera miran hacia dentro y al reves
            if (i == 0 and hacia < 0) or (i == len(caminos) - 1 and hacia > 0):
                continue
            a = 0.0
            while a < 2 * math.pi:
                nombre = elegir(ALDEA)
                m = c.med[nombre]
                ancho = (m["max"][1] - m["min"][1]) / 100
                rr = r + hacia * (4.2 + m["max"][0] / 100)
                da = (ancho + rng.uniform(1.0, 5.0)) / r
                am = a + da / 2
                g = math.degrees(am) + (180 if hacia > 0 else 0) + rng.uniform(-4, 4)
                if c.edificio(nombre, rr * math.cos(am), rr * math.sin(am), g, color=color_tejado(rr * math.cos(am), rr * math.sin(am)), margen=0.2):
                    casas += 1
                    a += da
                else:
                    a += 3.0 / r
        for a in np.arange(0, 2 * math.pi, 30.0 / r):
            x, y = (r + 3.8) * math.cos(a), (r + 3.8) * math.sin(a)
            if c.libre(np.array([(x - .3, y - .3), (x + .3, y - .3), (x + .3, y + .3), (x - .3, y + .3)])):
                c.poner("SM_lamppost_03", x, y, math.degrees(a) + 180)
    c.ocupado &= (1 - via)
    c.via = via
    return casas


def rellenar(c):
    """Busca los huecos (ni calle, ni edificio) y los llena: primero casas pequenas, luego arboles, bambu y matas."""
    yy, xx = np.mgrid[0:MASC, 0:MASC].astype(np.float32)
    r = np.hypot(xx - MASC / 2, yy - MASC / 2) / c.k
    del xx, yy
    total = 0

    def huecos(rmax):
        bloque = (c.ocupado > 0) | (c.suelo.max(2) > 100) | (r > rmax)
        return cv2.distanceTransform((~bloque).astype(np.uint8), cv2.DIST_L2, 5) / c.k

    def cima(d):
        """Centros de los huecos: maximos locales de la distancia."""
        m = cv2.dilate(d, np.ones((9, 9), np.uint8))
        v, u = np.nonzero((d >= m) & (d > 1.0))
        o = np.argsort(-d[v, u])
        return u[o], v[o], d[v[o], u[o]]
    for nombre, radio in (("CasaRoja1", 8.2), ("Paja1", 6.4), ("Paja2", 4.6)):
        for _ in range(3):
            d = huecos(R_CLARO - 4)
            u, v, dd = cima(d)
            for a, b, q in zip(u, v, dd):
                if q < radio:
                    break
                x, y = a / c.k - R_SUELO, b / c.k - R_SUELO
                if nombre != "CasaRoja1" and math.hypot(x, y) < 760:     # en el centro no hay chozas: ahi van arboles
                    continue
                if c.edificio(nombre, x, y, 90 * rng.integers(4), color=color_tejado(x, y), margen=0.2):
                    total += 1
    arboles = matas = 0
    for _ in range(3):
        d = huecos(R_CLARO + 6)
        u, v, dd = cima(d)
        for a, b, q in zip(u, v, dd):
            x, y = a / c.k - R_SUELO, b / c.k - R_SUELO
            if q > 2.3:
                arboles += arbol(c, x, y, radio=1.8)
            elif q > 1.5:
                arboles += arbol(c, x, y, elegir({"SM_bamboo_01": 1, "SM_bamboo_02": 1, "SM_tree_03": 1, "SM_bamboo_low_01": 2}), radio=1.2)
    d = huecos(R_CLARO + 6)
    u, v, dd = cima(d)
    for a, b, q in zip(u, v, dd):
        if q > 1.1 and rng.random() < 0.35:
            x, y = a / c.k - R_SUELO, b / c.k - R_SUELO
            c.poner(elegir({"SM_bush_01": 2, "SM_bush_flower_01": 2, "SM_tree_bush_01": 1, "SM_box_04": .6, "SM_bamboo_box_01": .3}), x, y, rng.uniform(0, 360))
            matas += 1
    d = huecos(R_CLARO)
    return total, arboles, matas, float(d.max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vista", default=os.path.join(RAIZ, "Saved", "Historia", "pagoda", "ciudad.png"))
    a = ap.parse_args()
    med = os.path.join(RAIZ, "Saved", "Historia", "pagoda", "medidas.json")
    if not os.path.exists(med):
        sys.exit("Faltan las medidas: ejecuta antes Scripts/Python/pagoda_edificios.py en Unreal")
    with open(med) as f:
        medidas = json.load(f)
    with open(os.path.join(GEN, "datos_unreal.json"), encoding="utf-8") as f:
        e1 = next(e for e in json.load(f)["asentamientos"] if e["id"] == "E1")
    u16 = cv2.imread(os.path.join(GEN, "GranContinente_Alturas_6351x4827.png"), cv2.IMREAD_UNCHANGED)
    alt = (u16.astype(np.float32) - 32768.0) / 32768.0 * PR.RANGO_M + PR.ALTURA_CENTRO_M
    c = Ciudad(medidas, alt, e1["rel_cm"][0] / 100.0, e1["rel_cm"][1] / 100.0)
    casas, hx, hy = barrios(c)
    muralla_exterior(c)
    ext = arrabales(c)
    mas, arboles, matas, hueco = rellenar(c)
    # Suelo: los mismos vertices que el terreno, para que vaya paralelo a el
    n = int(R_SUELO / PR.ESPACIADO_M) + 2
    i0, j0 = int(round(c.cx / PR.ESPACIADO_M)) - n, int(round(c.cy / PR.ESPACIADO_M)) - n
    trozo = alt[j0:j0 + 2 * n + 1, i0:i0 + 2 * n + 1]
    os.makedirs(SAL, exist_ok=True)
    cv2.imwrite(os.path.join(SAL, "T_PagodaSuelo.png"), c.suelo[:, :, ::-1])
    with open(os.path.join(SAL, "pagoda.json"), "w", encoding="utf-8") as f:
        json.dump(dict(centro_rel_cm=e1["rel_cm"], radio_suelo=R_SUELO, alza=ALZA, copias=c.copias, terrazas=c.terrazas, cesped=c.cesped,
                       suelo=dict(i0=i0, j0=j0, n=2 * n + 1, paso=PR.ESPACIADO_M, z=[round(float(z), 3) for z in trozo.ravel()])), f, separators=(",", ":"))
    edif = sum(len(v) for k, v in c.copias.items() if not k.startswith("SM_") and not k.startswith(("Muralla", "TorreMuralla")))
    print("Casas en barrios %d, arrabales %d, en huecos %d. Edificios en total: %d" % (casas, ext, mas, edif))
    print("Arboles %d, matas y cajas %d, copias en total %d" % (arboles, matas, sum(map(len, c.copias.values()))))
    print("Hueco libre mas grande: circulo de %.1f m de radio" % hueco)
    yy, xx = np.mgrid[0:MASC, 0:MASC]
    disco = np.hypot(xx - MASC / 2, yy - MASC / 2) < R_CLARO * c.k
    print("Cubierto: edificios y arboles %.0f %%, calles y plazas %.0f %%" % (100 * (c.ocupado[disco] > 0).mean(), 100 * ((c.suelo[:, :, :2].max(2) > 100) & (c.ocupado == 0))[disco].mean()))
    if a.vista:
        im = np.full((MASC, MASC, 3), (70, 110, 140), np.uint8)
        im[~disco] = (60, 90, 40)
        im[c.suelo[:, :, 0] > 100] = (150, 150, 150)
        im[c.suelo[:, :, 1] > 100] = (190, 200, 205)
        im[c.suelo[:, :, 2] > 100] = (70, 160, 80)
        col = [(120, 110, 60), (130, 70, 40), (90, 140, 50), (50, 70, 190)]
        for k, v in c.copias.items():
            nombre, tono = k.split("|")
            for x, y, z, g, e, ez in v:
                if nombre in c.med:
                    q = c._poli(c.caja(nombre, x, y, g, e))
                    cc = (50, 190, 230) if nombre.startswith("Paja") else (60, 60, 200) if nombre.startswith(("Mur", "Torre", "Puer")) else (60, 170, 60) if nombre in ("GranPagoda", "PagodaLado", "Templete") else col[int(tono)]
                    cv2.fillConvexPoly(im, q, cc)
                    cv2.polylines(im, [q], True, (20, 20, 20), 1)
                elif "tree" in nombre or "bamboo_0" in nombre:
                    u, w = c.px(x, y)
                    cv2.circle(im, (int(u), int(w)), int(2.6 * c.k), (190, 150, 240) if tono == "1" else (60, 130, 60), -1)
        os.makedirs(os.path.dirname(a.vista), exist_ok=True)
        cv2.imwrite(a.vista, im)


if __name__ == "__main__":
    main()
