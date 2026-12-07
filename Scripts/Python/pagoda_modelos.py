"""Formas de la Ciudad de la pagoda (sin Unreal: las usa pagoda_edificios.py y se pueden probar aparte).

Casas japonesas de madera (machiya), posada, almacen, templo, pagoda de cinco pisos, torii, farol de piedra, farolas y
puentes. Los cerezos gigantes estan en pagoda_cerezos.py. Medidas en metros; la fachada mira a +X, el suelo es Z = 0 y el
zocalo de piedra baja 3 m (en cuesta no queda ningun lado en el aire).
Cada modelo es {material: (vertices, uv, triangulos, normales)}.
"""

import json
import math
import os
import sys

import numpy as np


class Modelo:
    def __init__(self):
        self.p = {}

    def cara(self, mat, pts, fuera):
        pts = [np.asarray(q, float) for q in pts]
        n = np.cross(pts[2] - pts[0], pts[3] - pts[1]) if len(pts) == 4 else np.cross(pts[1] - pts[0], pts[2] - pts[0])
        largo = np.linalg.norm(n)
        if largo < 1e-9:
            return
        n /= largo
        if np.dot(n, fuera) > 0:           # Unreal: triangulos al reves que cross(b-a, c-a)
            pts = pts[::-1]
        else:
            n = -n
        v, t, f, nn = self.p.setdefault(mat, ([], [], [], []))
        k = len(v)
        eje = int(np.argmax(np.abs(n)))
        for q in pts:
            v.append(tuple(q))
            t.append((q[1], -q[2]) if eje == 0 else (q[0], -q[2]) if eje == 1 else (q[0], q[1]))
            nn.append(tuple(n))
        for i in range(1, len(pts) - 1):
            f.append((k, k + i, k + i + 1))

    def caja(self, mat, x0, x1, y0, y1, z0, z1):
        P = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        for ind, f in (((0, 1, 3, 2), (-1, 0, 0)), ((4, 5, 7, 6), (1, 0, 0)), ((0, 1, 5, 4), (0, -1, 0)),
                       ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 3, 7, 5), (0, 0, 1))):
            self.cara(mat, [P[i] for i in ind], f)

    def tubo(self, mat, a, b, ra, rb, n=8, tapas=True):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        c = [u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n) for i in range(n)]
        for i in range(n):
            p, q = c[i], c[(i + 1) % n]
            self.cara(mat, [a + p * ra, a + q * ra, b + q * rb, b + p * rb], p + q + d * (ra - rb) / max(np.linalg.norm(b - a), 0.01))
            if tapas:
                self.cara(mat, [a, a + p * ra, a + q * ra], -d)
                self.cara(mat, [b, b + p * rb, b + q * rb], d)

    # --- Tejados de teja japonesa -----------------------------------------------------------------------------
    def faldon(self, pto, largo, canal=0.36, nv=5, mat="Teja", grueso=0.22):
        """Un lado del tejado. pto(u, v) -> punto (u de -1 a 1 a lo largo, v de 0 alero a 1 cumbrera)."""
        n = max(4, int(round(largo / canal)))
        arriba = np.array((0, 0, 1.0))
        P = lambda u, v: np.asarray(pto(u, v), float)  # noqa: E731
        rej = [[P(-1 + i / n, j / nv) + arriba * (0.10 if i % 2 else 0.0) for i in range(2 * n + 1)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(2 * n):
                self.cara(mat, [rej[j][i], rej[j][i + 1], rej[j + 1][i + 1], rej[j + 1][i]], arriba)
        # Por debajo, madera; y el canto del alero
        m = max(4, n // 4)
        for i in range(m):
            a, b = -1 + 2 * i / m, -1 + 2 * (i + 1) / m
            for v0, v1 in ((0, 0.5), (0.5, 1)):
                self.cara("Viga", [P(s, t) - arriba * grueso for s, t in ((a, v0), (b, v0), (b, v1), (a, v1))], -arriba)
            p0, p1 = P(a, 0), P(b, 0)
            f = p0 - P(a, 0.2)
            f[2] = 0
            self.cara("Viga", [p0 - arriba * grueso, p1 - arriba * grueso, p1 + arriba * 0.02, p0 + arriba * 0.02], f)
        # Cabios a la vista bajo el alero
        nc = max(2, int(largo / 0.6))
        for i in range(nc):
            u = (-1 + (i + 0.5) * 2 / nc) * 0.98
            p0, p1 = P(u, 0.02), P(u, 0.35)
            lado = np.cross(p1 - p0, arriba)
            lado = lado / np.linalg.norm(lado) * 0.05
            z0, z1 = arriba * grueso, arriba * (grueso + 0.12)
            self.cara("Viga", [p0 - z1 - lado, p0 - z1 + lado, p1 - z1 + lado, p1 - z1 - lado], -arriba)
            for s in (-1, 1):
                self.cara("Viga", [p0 - z0 + lado * s, p0 - z1 + lado * s, p1 - z1 + lado * s, p1 - z0 + lado * s], lado * s)

    def dos_aguas(self, z, hx, hy, alto, px, py, pared, alza=0.18):
        """Tejado a dos aguas con la cumbrera a lo largo de Y. hx, hy = medias medidas con aleros; px, py = las paredes."""
        def pto(s):
            return lambda u, v: (s * hx * (1 - v), u * hy * (1 + 0.01 * (1 - v)), z + alto * v * (0.72 + 0.28 * v) + alza * abs(u) ** 4)
        for s in (-1, 1):
            self.faldon(pto(s), 2 * hy)
            for e in (-1, 1):                                 # canto de los hastiales
                for j in range(5):
                    a, b = np.asarray(pto(s)(e, j / 5)), np.asarray(pto(s)(e, (j + 1) / 5))
                    self.cara("Viga", [a + (0, 0, 0.06), b + (0, 0, 0.06), b - (0, 0, 0.34), a - (0, 0, 0.34)], (0, e, 0))
        zc = z + alto
        self.caja("Teja", -0.2, 0.2, -hy, hy, zc - 0.05, zc + 0.38)                 # cumbrera
        self.tubo("Teja", (0, -hy - 0.05, zc + 0.42), (0, hy + 0.05, zc + 0.42), 0.15, 0.15, 6)
        for e in (-1, 1):
            self.caja("Teja", -0.34, 0.34, e * hy - 0.12, e * hy + 0.12, zc - 0.1, zc + 0.78)
            y, zt = e * py, z + alto * 0.93                   # triangulo del hastial
            borde = z + alto * (1 - px / hx) * 0.72
            self.cara(pared, [(-px, y, z - 0.6), (px, y, z - 0.6), (px, y, borde)], (0, e, 0))
            self.cara(pared, [(-px, y, z - 0.6), (px, y, borde), (-px, y, borde)], (0, e, 0))
            self.cara(pared, [(-px, y, borde), (px, y, borde), (0, y, zt)], (0, e, 0))
            self.caja("Viga", -0.1, 0.1, y - 0.07 + e * 0.04, y + 0.07 + e * 0.04, z - 0.3, zt)
            self.caja("Viga", -px, px, y - 0.07 + e * 0.04, y + 0.07 + e * 0.04, borde - 0.22, borde)

    def cuatro_aguas(self, z, ax, ay, bx, by, alto, alza=0.6, nv=6):
        """Tejado a cuatro aguas con las esquinas levantadas, de (ax, ay) en el alero a (bx, by) arriba."""
        def lado(k):
            def f(u, v):
                hx, hy = ax + (bx - ax) * v, ay + (by - ay) * v
                x, y = (hx, u * hy) if k == 0 else (-hx, u * hy) if k == 1 else (u * hx, hy) if k == 2 else (u * hx, -hy)
                ext = 1 + 0.05 * abs(u) ** 4 * (1 - v)
                return (x * ext, y * ext, z + alto * v ** 1.35 + alza * abs(u) ** 3.5 * (1 - v) ** 2)
            return f
        for k in range(4):
            self.faldon(lado(k), 2 * (ay if k < 2 else ax), nv=nv)
        for k in (0, 1):                                      # limas (aristas de las esquinas)
            for u in (-1, 1):
                q = [np.asarray(lado(k)(u, j / 6), float) + (0, 0, 0.14) for j in range(7)]
                for a, b in zip(q, q[1:]):
                    self.tubo("Teja", a, b, 0.2, 0.2, 6)
                d = q[0] - q[1]
                self.tubo("Teja", q[0], q[0] + d / np.linalg.norm(d) * 0.35 + (0, 0, 0.28), 0.22, 0.1, 6)

    def datos(self):
        return {m: (np.array(v), np.array(t), np.array(f, int), np.array(n)) for m, (v, t, f, n) in self.p.items()}


# --- Piezas de fachada ---------------------------------------------------------------------------------------------
def panel(m, tipo, eje, s, y0, y1, z0, z1, madera):
    """Un vano entre postes. eje 'x': en el plano x = s mirando hacia fuera (segun el signo de s); eje 'y': igual en y."""
    fuera = 1 if s > 0 else -1

    def c(mat, d0, d1, a, b, za, zb):
        p, q = sorted((s + fuera * d0, s + fuera * d1))
        m.caja(mat, *((p, q, a, b) if eje == "x" else (a, b, p, q)), za, zb)
    L, H = y1 - y0, z1 - z0
    if tipo == "shoji":                                        # papel con reticula: puertas y ventanas con luz
        zb = z0 + min(0.6, H * 0.25)
        c(madera, -0.02, 0.07, y0, y1, z0, zb)
        c("Papel", -0.02, 0.0, y0, y1, zb, z1)
        n = max(2, int(round(L / 0.36)))
        for i in range(n + 1):
            a = y0 + L * i / n
            g = 0.035 if i in (0, n, n // 2) else 0.014
            c(madera, 0.0, 0.05, a - g, a + g, zb, z1)
        k = max(2, int(round((z1 - zb) / 0.34)))
        for i in range(k + 1):
            a = zb + (z1 - zb) * i / k
            c(madera, 0.0, 0.04, y0, y1, a - 0.014, a + 0.014)
    elif tipo == "celosia":                                    # listones verticales delante del papel
        c(madera, -0.02, 0.10, y0, y1, z0, z0 + 0.45)
        c("Papel", -0.02, 0.0, y0, y1, z0 + 0.45, z1)
        n = max(5, int(round(L / 0.13)))
        for i in range(n):
            a = y0 + L * (i + 0.5) / n
            c(madera, 0.04, 0.11, a - 0.032, a + 0.032, z0 + 0.4, z1)
        for a in (z0 + 0.45, (z0 + 0.45 + z1) / 2, z1 - 0.05):
            c(madera, 0.02, 0.13, y0, y1, a - 0.04, a + 0.04)
    elif tipo == "tablas":
        c(madera, -0.02, 0.02, y0, y1, z0, z1)
        n = max(2, int(round(L / 0.3)))
        for i in range(n):
            a = y0 + L * (i + 0.5) / n
            c(madera, 0.02, 0.05, a - 0.13, a + 0.13, z0, z1)
    elif tipo == "muro":                                       # tablas abajo y enlucido arriba
        c(madera, -0.02, 0.05, y0, y1, z0, z0 + H * 0.42)
        c("Enlucido", -0.02, 0.0, y0, y1, z0 + H * 0.42, z1)
        c("Viga", 0.0, 0.08, y0, y1, z0 + H * 0.42 - 0.06, z0 + H * 0.42 + 0.06)
    elif tipo == "ventana":                                    # enlucido con ventana de celosia
        c("Enlucido", -0.02, 0.0, y0, y1, z0, z1)
        a, b, za, zb = y0 + L * 0.16, y1 - L * 0.16, z0 + H * 0.3, z0 + H * 0.82
        c("Papel", 0.0, 0.015, a, b, za, zb)
        n = max(4, int((b - a) / 0.14))
        for i in range(n + 1):
            q = a + (b - a) * i / n
            c(madera, 0.015, 0.07, q - 0.025, q + 0.025, za, zb)
        for q in (za, zb):
            c(madera, 0.0, 0.12, a - 0.08, b + 0.08, q - 0.05, q + 0.05)
    elif tipo == "puerta":                                     # puerta corredera con cortina de tela (noren)
        panel(m, "shoji", eje, s, y0, y1, z0, z1 - 0.35, madera)
        c(madera, -0.02, 0.08, y0, y1, z1 - 0.4, z1)
        for i in range(3):
            a = y0 + L * i / 3
            c("Tela", 0.22, 0.235, a + 0.03, a + L / 3 - 0.03, z1 - 1.15, z1 - 0.3)
        c("Viga", 0.2, 0.26, y0, y1, z1 - 0.32, z1 - 0.26)


def planta(m, hx, hy, z0, z1, frente, lados, detras, madera, poste=0.09):
    """Las cuatro fachadas de un piso. frente = lista de vanos; lados y detras = tipos que se repiten."""
    m.caja("Viga", -hx + 0.03, hx - 0.03, -hy + 0.03, hy - 0.03, z0, z1)

    def tira(eje, s, medio, tipos):
        n = len(tipos)
        pon = lambda p, q, a, b, za, zb: m.caja("Viga", *((p, q, a, b) if eje == "x" else (a, b, p, q)), za, zb)  # noqa: E731
        for i, t in enumerate(tipos):
            panel(m, t, eje, s, -medio + 2 * medio * i / n, -medio + 2 * medio * (i + 1) / n, z0, z1, madera)
        for i in range(n + 1):
            a = -medio + 2 * medio * i / n
            pon(s - poste - 0.06, s + poste + 0.06, a - poste, a + poste, z0, z1)
        for z in (z0 + 0.06, z1 - 0.08):
            pon(s - 0.13, s + 0.13, -medio, medio, z - 0.07, z + 0.07)
    tira("x", hx, hy, frente)
    tira("x", -hx, hy, [detras] * max(2, round(hy * 2 / 2.2)))
    for s in (-1, 1):
        tira("y", s * hy, hx, [lados[i % len(lados)] for i in range(max(2, round(hx * 2 / 2.2)))])


def farolillo(m, x, y, z, r=0.24, alto=0.62):
    """Farolillo rojo de papel colgado en (x, y, z = enganche)."""
    m.tubo("Viga", (x, y, z), (x, y, z - 0.18), 0.012, 0.012, 4, False)
    z -= 0.18
    m.tubo("Viga", (x, y, z), (x, y, z - 0.07), r * 0.55, r * 0.55, 10)
    q = [(0.55, 0.0), (0.92, 0.18), (1.0, 0.5), (0.92, 0.82), (0.55, 1.0)]
    for (a, b), (c, d) in zip(q, q[1:]):
        m.tubo("Farol", (x, y, z - 0.07 - alto * b), (x, y, z - 0.07 - alto * d), r * a, r * c, 10, False)
    m.tubo("Viga", (x, y, z - 0.07 - alto), (x, y, z - 0.14 - alto), r * 0.55, r * 0.55, 10)


def tejadillo(m, x, hy, z, sale, alto):
    """Tejado bajo sobre la planta baja (hisashi), a lo largo de la fachada."""
    m.faldon(lambda u, v: (x + sale * (1 - v), u * hy, z + alto * v + 0.06 * abs(u) ** 4), 2 * hy, nv=2, grueso=0.12)
    for e in (-1, 1):
        m.cara("Viga", [(x + sale, e * hy, z - 0.14), (x + sale, e * hy, z + 0.1), (x, e * hy, z + alto + 0.1), (x, e * hy, z + alto - 0.14)], (0, e, 0))
    m.caja("Teja", x - 0.1, x + 0.12, -hy, hy, z + alto - 0.05, z + alto + 0.2)
    n = max(2, int(hy * 2 / 2.7))
    for i in range(n + 1):                                     # mensulas
        y = -hy * 0.94 + 2 * hy * 0.94 * i / n
        m.caja("Viga", x, x + sale * 0.72, y - 0.06, y + 0.06, z - 0.06, z + 0.08)


def barandilla(m, x0, x1, hy, z):
    """Balcon a lo largo de la fachada."""
    m.caja("Viga", x0, x1, -hy, hy, z - 0.14, z)
    for zz, g in ((0.85, 0.05), (0.5, 0.03), (0.12, 0.03)):
        m.caja("Viga", x1 - 0.1, x1 - 0.02, -hy - 0.1, hy + 0.1, z + zz - g, z + zz + g)
        for e in (-1, 1):
            m.caja("Viga", x0, x1, e * hy - 0.04, e * hy + 0.04, z + zz - g, z + zz + g)
    n = int(hy * 2 / 0.95)
    for i in range(n + 1):
        y = -hy + 2 * hy * i / n
        m.caja("Viga", x1 - 0.1, x1 - 0.02, y - 0.04, y + 0.04, z, z + 0.95)


def zocalo(m, hx, hy, alto=0.32, mas=0.35):
    m.caja("Piedra", -hx - mas, hx + mas, -hy - mas, hy + mas, -3.0, alto - 0.12)
    m.caja("Piedra", -hx - mas * 0.5, hx + mas * 0.5, -hy - mas * 0.5, hy + mas * 0.5, alto - 0.12, alto)


def machiya(ancho, fondo, bajo, alto, madera, balcon=False, pend=0.56):
    """Casa de calle. bajo y alto = vanos de la fachada en cada piso, de izquierda a derecha (alto vacio = un solo piso)."""
    m = Modelo()
    hx, hy = fondo / 2, ancho / 2
    zocalo(m, hx, hy)
    z = 0.32
    planta(m, hx, hy, z, z + 2.75, bajo, ["muro", "ventana", "muro"], "muro", madera)
    z += 2.75
    if alto:
        tejadillo(m, hx, hy + 0.35, z - 0.12, 1.35, 0.62)
        for i, t in enumerate(bajo):
            if t == "puerta":
                for e in (0, 1):
                    farolillo(m, hx + 1.0, -hy + ancho * (i + e) / len(bajo), z - 0.16)
        z += 0.12
        planta(m, hx - 0.25, hy, z, z + 2.5, alto, ["ventana", "muro"], "muro", madera)
        if balcon:
            barandilla(m, hx - 0.25, hx + 0.75, hy - 0.1, z + 0.75)
        z += 2.5
    else:
        farolillo(m, hx + 0.8, -hy * 0.35, z - 0.1)
    v = 1.15
    m.dos_aguas(z - v * pend * 0.6, hx + v, hy + 0.75, (hx + v) * pend, hx - (0.25 if alto else 0), hy, "Enlucido")
    return m


def posada():
    """Posada de tres pisos con balcones: el edificio grande de las calles del centro."""
    m = Modelo()
    hx, hy = 6.0, 8.5
    zocalo(m, hx, hy, 0.5, 0.5)
    z = 0.5
    planta(m, hx, hy, z, z + 3.1, ["celosia", "celosia", "shoji", "puerta", "puerta", "shoji", "celosia", "celosia"], ["muro", "ventana"], "muro", "MaderaRoja")
    z += 3.1
    m.cuatro_aguas(z - 0.15, hx + 1.7, hy + 1.7, hx - 0.6, hy - 0.6, 1.0, 0.25, 3)
    for y in (-6.4, -2.1, 2.1, 6.4):
        farolillo(m, hx + 1.25, y, z - 0.2, 0.3, 0.75)
    z += 0.45
    for k, q in enumerate((0.5, 1.1)):
        planta(m, hx - q, hy - q, z, z + 2.8, ["shoji"] * 7, ["ventana", "shoji"], "ventana", "MaderaRoja")
        barandilla(m, hx - q, hx - q + 1.15, hy - q + 0.2, z + 0.5)
        z += 2.8
        if k == 0:
            m.cuatro_aguas(z - 0.15, hx + 1.1, hy + 1.1, hx - 1.2, hy - 1.2, 0.95, 0.25, 3)
            z += 0.4
    m.cuatro_aguas(z - 0.2, hx + 0.6, hy + 0.6, 3.2, 5.0, 1.5, 0.4, 4)
    m.dos_aguas(z + 1.2, 3.7, 5.6, 2.2, 3.0, 4.8, "Enlucido", 0.1)
    return m


def almacen():
    """Kura: almacen de muros blancos gruesos."""
    m = Modelo()
    hx, hy = 3.0, 3.6
    zocalo(m, hx, hy, 0.5)
    m.caja("Enlucido", -hx, hx, -hy, hy, 0.5, 5.4)
    m.caja("Madera", -hx - 0.05, hx + 0.05, -hy - 0.05, hy + 0.05, 0.5, 1.7)
    m.caja("Viga", hx, hx + 0.14, -0.95, 0.95, 0.5, 2.9)
    panel(m, "tablas", "x", hx + 0.13, -0.8, 0.8, 0.55, 2.75, "Madera")
    panel(m, "ventana", "x", hx + 0.01, -0.8, 0.8, 3.5, 5.1, "Madera")
    tejadillo(m, hx, 1.5, 3.0, 0.9, 0.4)
    m.dos_aguas(5.1, hx + 0.8, hy + 0.6, 2.4, hx, hy, "Enlucido")
    return m


def templo():
    """Pabellon principal del santuario: gran tejado curvo sobre columnas rojas."""
    m = Modelo()
    hx, hy = 8.0, 11.5
    m.caja("Piedra", -hx - 3, hx + 3, -hy - 3, hy + 3, -3.0, 0.9)
    m.caja("Piedra", -hx - 2.6, hx + 2.6, -hy - 2.6, hy + 2.6, 0.9, 1.1)
    for i in range(6):
        m.caja("Piedra", hx + 3, hx + 3 + 0.38 * (6 - i), -3.2, 3.2, -1.0, 0.18 * (i + 1))
    z = 1.1
    planta(m, hx - 2, hy - 2, z, z + 5.0, ["celosia", "shoji", "puerta", "puerta", "puerta", "shoji", "celosia"], ["ventana", "muro"], "muro", "MaderaRoja", 0.14)
    for x in np.linspace(-hx, hx, 5):
        for y in np.linspace(-hy, hy, 8):
            if abs(x) > hx - 0.1 or abs(y) > hy - 0.1:
                m.tubo("Piedra", (x, y, z), (x, y, z + 0.25), 0.42, 0.36, 8)
                m.tubo("Bermellon", (x, y, z + 0.2), (x, y, z + 5.0), 0.25, 0.23, 10, False)
    for s in (-1, 1):
        m.caja("Bermellon", s * hx - 0.16, s * hx + 0.16, -hy, hy, z + 4.3, z + 4.75)
        m.caja("Bermellon", -hx, hx, s * hy - 0.16, s * hy + 0.16, z + 4.3, z + 4.75)
    for y in (-6.6, -3.3, 3.3, 6.6):
        farolillo(m, hx + 0.1, y, z + 4.3, 0.42, 1.1)
    m.cuatro_aguas(z + 4.7, hx + 3.2, hy + 3.2, 5.0, 8.4, 3.4, 1.0)
    m.dos_aguas(z + 7.7, 5.4, 9.0, 4.2, 4.6, 8.0, "MaderaRoja", 0.25)
    return m


def pagoda():
    """Pagoda de cinco pisos con aguja dorada: unos 50 m, lo mas alto del pueblo."""
    m = Modelo()
    m.caja("Piedra", -11.5, 11.5, -11.5, 11.5, -4.0, 1.2)
    m.caja("Piedra", -10.0, 10.0, -10.0, 10.0, 1.2, 2.4)
    for k in range(7):                                           # peldanos en los cuatro lados
        for h, b in ((11.5, 0.0), (10.0, 1.2)):
            a, z = h + 0.2 * (7 - k), b + 1.2 * (k + 1) / 7
            m.caja("Piedra", -a, a, -2.4, 2.4, b - 0.5, z)
            m.caja("Piedra", -2.4, 2.4, -a, a, b - 0.5, z)
    z, h, alto = 2.4, 6.6, 5.2
    R = "Bermellon"
    for p in range(5):
        vano = ["celosia", "shoji", "puerta", "shoji", "celosia"] if p < 3 else ["celosia", "puerta", "celosia"]
        planta(m, h, h, z, z + alto, vano, ["ventana", "shoji", "ventana"], "ventana", R, 0.17)
        for s in (-1, 1):                                        # vigas en voladizo bajo el alero
            for k in range(5):
                q = -h + 2 * h * k / 4
                for d, zz in ((0.9, 0.75), (1.7, 0.35)):
                    a, b = sorted((s * h, s * (h + d)))
                    m.caja(R, a, b, q - 0.14, q + 0.14, z + alto - zz - 0.2, z + alto - zz + 0.1)
                    m.caja(R, q - 0.14, q + 0.14, a, b, z + alto - zz - 0.2, z + alto - zz + 0.1)
        if p:
            o = h + 0.95
            for s in (-1, 1):
                for zz in (0.55, 1.05):
                    m.caja(R, s * o - 0.06, s * o + 0.06, -o, o, z + zz, z + zz + 0.11)
                    m.caja(R, -o, o, s * o - 0.06, s * o + 0.06, z + zz, z + zz + 0.11)
                for k in range(9):
                    q = -o + 2 * o * k / 8
                    m.caja(R, s * o - 0.07, s * o + 0.07, q - 0.07, q + 0.07, z, z + 1.2)
                    m.caja(R, q - 0.07, q + 0.07, s * o - 0.07, s * o + 0.07, z, z + 1.2)
            m.caja("Viga", -o - 0.1, o + 0.1, -o - 0.1, o + 0.1, z - 0.2, z)
        sig = h - 0.75
        ar = 0.35 if p == 4 else sig + 0.6
        m.cuatro_aguas(z + alto - 0.25, h + 4.0, h + 4.0, ar, ar, 4.6 if p == 4 else 2.2, 1.05)
        for sx in (-1, 1):
            for sy in (-1, 1):
                farolillo(m, sx * (h + 3.6), sy * (h + 3.6), z + alto + 0.35, 0.3, 0.8)
        z += alto + (4.2 if p == 4 else 1.95)
        h, alto = sig, alto - 0.3
    m.caja("Oro", -0.8, 0.8, -0.8, 0.8, z - 0.5, z + 0.4)        # aguja (sorin)
    m.tubo("Oro", (0, 0, z), (0, 0, z + 11.5), 0.16, 0.07, 8)
    for k in range(9):
        r = 0.95 - 0.06 * k
        m.tubo("Oro", (0, 0, z + 1.6 + 0.78 * k), (0, 0, z + 1.75 + 0.78 * k), r, r, 14)
    m.tubo("Oro", (0, 0, z + 9.6), (0, 0, z + 10.2), 0.12, 0.42, 10)
    m.tubo("Oro", (0, 0, z + 10.2), (0, 0, z + 10.9), 0.42, 0.04, 10)
    return m


def torii(alto=8.5):
    """Puerta de santuario; se cruza a lo largo de X."""
    m = Modelo()
    w, k, n = alto * 0.42, alto / 8.5, 12
    for s in (-1, 1):
        m.tubo("Piedra", (0, s * w, -2.0), (0, s * w, 0.55 * k), 0.62 * k, 0.52 * k, 12)
        m.tubo("Bermellon", (0, s * w, 0.5 * k), (0, s * w * 0.93, alto * 0.93), 0.40 * k, 0.34 * k, 14)
    L = w * 1.62
    for z, hx, g, mat, cur in ((alto * 0.90, 0.34, 0.62, "Bermellon", 0.45), (alto * 0.965, 0.50, 0.30, "Viga", 0.55)):
        for i in range(n):
            a, b = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
            za, zb = z + cur * k * a ** 4, z + cur * k * b ** 4
            p = [(x * hx * k, y * L, zz) for x in (-1, 1) for y, zz in ((a, za), (b, zb), (b, zb + g * k), (a, za + g * k))]
            m.cara(mat, p[:4], (-1, 0, 0))
            m.cara(mat, p[4:], (1, 0, 0))
            m.cara(mat, [p[0], p[1], p[5], p[4]], (0, 0, -1))
            m.cara(mat, [p[3], p[2], p[6], p[7]], (0, 0, 1))
            if i in (0, n - 1):
                m.cara(mat, [p[q] for q in ((0, 3, 7, 4) if i == 0 else (1, 2, 6, 5))], (0, -1 if i == 0 else 1, 0))
    m.caja("Bermellon", -0.2 * k, 0.2 * k, -w * 1.22, w * 1.22, alto * 0.70, alto * 0.70 + 0.55 * k)
    m.caja("Bermellon", -0.16 * k, 0.16 * k, -0.45 * k, 0.45 * k, alto * 0.75, alto * 0.91)
    m.caja("Oro", -0.22 * k, 0.22 * k, -0.36 * k, 0.36 * k, alto * 0.775, alto * 0.885)
    return m


def farol_piedra():
    m = Modelo()
    m.tubo("Piedra", (0, 0, -0.6), (0, 0, 0.22), 0.48, 0.44, 6)
    m.tubo("Piedra", (0, 0, 0.2), (0, 0, 1.15), 0.17, 0.14, 8)
    m.tubo("Piedra", (0, 0, 1.12), (0, 0, 1.32), 0.2, 0.42, 6)
    m.caja("Papel", -0.17, 0.17, -0.17, 0.17, 1.32, 1.72)
    for a in (-0.2, 0.2):
        for b in (-0.2, 0.2):
            m.caja("Piedra", a - 0.05, a + 0.05, b - 0.05, b + 0.05, 1.3, 1.74)
    m.tubo("Piedra", (0, 0, 1.72), (0, 0, 1.82), 0.62, 0.58, 6)
    m.tubo("Piedra", (0, 0, 1.82), (0, 0, 2.12), 0.56, 0.12, 6)
    m.tubo("Piedra", (0, 0, 2.1), (0, 0, 2.36), 0.13, 0.02, 8)
    return m


def farola():
    """Farola de madera con caja de papel, como las de las calles antiguas."""
    m = Modelo()
    m.caja("Piedra", -0.22, 0.22, -0.22, 0.22, -0.8, 0.25)
    m.caja("Viga", -0.08, 0.08, -0.08, 0.08, 0.2, 3.5)
    m.caja("Viga", -0.2, 0.2, -0.2, 0.2, 3.45, 3.55)
    m.caja("Papel", -0.2, 0.2, -0.2, 0.2, 3.55, 4.15)
    for a in (-0.21, 0.21):
        for b in (-0.21, 0.21):
            m.caja("Viga", a - 0.03, a + 0.03, b - 0.03, b + 0.03, 3.5, 4.2)
    e = [(-0.4, -0.4, 4.18), (0.4, -0.4, 4.18), (0.4, 0.4, 4.18), (-0.4, 0.4, 4.18)]
    for i, f in enumerate(((0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1))):
        m.cara("Teja", [e[i], e[(i + 1) % 4], (0, 0, 4.55)], f)
    m.cara("Viga", e, (0, 0, -1))
    return m


def puesto(franja):
    """Puesto de mercado: mostrador, cajas y toldo a rayas."""
    m = Modelo()
    for x, h in ((-1.1, 2.75), (1.1, 2.25)):
        for y in (-1.7, 1.7):
            m.caja("Viga", x - 0.05, x + 0.05, y - 0.05, y + 0.05, -0.4, h)
        m.caja("Viga", x - 0.04, x + 0.04, -1.8, 1.8, h - 0.08, h)
    n = 9
    for i in range(n):                                         # toldo: cae hacia la calle y acaba en un faldon
        a, b = -1.95 + 3.9 * i / n, -1.95 + 3.9 * (i + 1) / n
        mat = franja if i % 2 else "Enlucido"
        q = [(-1.35, a, 2.82), (-1.35, b, 2.82), (1.55, b, 2.17), (1.55, a, 2.17)]
        m.cara(mat, q, (0.2, 0, 1))
        m.cara(mat, [(x, y, z - 0.02) for x, y, z in q], (-0.2, 0, -1))
        for s in (-1, 1):
            m.cara(mat, [(1.55 + 0.005 * s, a, 2.17), (1.55 + 0.005 * s, b, 2.17), (1.55 + 0.005 * s, b, 1.9), (1.55 + 0.005 * s, a, 1.9)], (s, 0, 0))
    m.caja("Madera", 0.45, 1.05, -1.6, 1.6, 0.82, 0.9)
    m.caja("MaderaRoja", 0.52, 0.98, -1.5, 1.5, -0.3, 0.82)
    for i, y in enumerate((-1.2, -0.45, 0.35, 1.15)):          # cajas con fruta
        m.caja("Madera", 0.5, 1.0, y - 0.3, y + 0.3, 0.9, 1.04)
        for a in (0.62, 0.75, 0.88):
            for b in (-0.18, 0.0, 0.18):
                m.tubo(("Farol", "Oro", "Bermellon", "Tela")[i], (a, y + b, 1.02), (a, y + b, 1.12), 0.07, 0.045, 6)
    m.caja("Madera", -0.95, -0.35, -1.5, -0.7, -0.2, 0.6)
    m.caja("Madera", -0.95, -0.25, 0.5, 1.4, -0.2, 0.45)
    farolillo(m, 1.35, -1.75, 1.95)
    farolillo(m, 1.35, 1.75, 1.95)
    return m


def farol_calle():
    """Palo con travesano y dos farolillos rojos."""
    m = Modelo()
    m.caja("Viga", -0.07, 0.07, -0.07, 0.07, -0.8, 3.3)
    m.caja("Viga", -0.05, 0.05, -0.75, 0.75, 3.0, 3.1)
    for s in (-0.6, 0.6):
        farolillo(m, 0, s, 3.02, 0.22, 0.58)
    return m


def puente(luz=21.0, ancho=5.0, flecha=1.5):
    """Puente rojo en arco, a lo largo de X. El suelo (Z = 0) es el de las dos puntas."""
    m = Modelo()
    n, h = 27, ancho / 2
    zf = lambda x: flecha * (1 - (2 * x / luz) ** 2)  # noqa: E731
    xs = np.linspace(-luz / 2, luz / 2, n + 1)
    for a, b in zip(xs, xs[1:]):
        za, zb = zf(a), zf(b)
        m.cara("Madera", [(a, -h, za), (b, -h, zb), (b, h, zb), (a, h, za)], (0, 0, 1))
        m.cara("Viga", [(a, -h, za - 0.3), (b, -h, zb - 0.3), (b, h, zb - 0.3), (a, h, za - 0.3)], (0, 0, -1))
        for s in (-1, 1):
            y = s * h
            m.cara("Bermellon", [(a, y, za - 0.45), (b, y, zb - 0.45), (b, y, zb + 0.06), (a, y, za + 0.06)], (0, s, 0))
            for d, g in ((1.05, 0.08), (0.62, 0.05), (0.25, 0.05)):
                yy = y - s * 0.12
                p = [(x, yy + q * g, z + d + r * g) for x, z in ((a, za), (b, zb)) for q, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                for i, f in enumerate(((0, 0, -1), (0, 1, 0), (0, 0, 1), (0, -1, 0))):
                    m.cara("Bermellon", [p[i], p[(i + 1) % 4], p[4 + (i + 1) % 4], p[4 + i]], f)
    for x in xs[::3]:
        for s in (-1, 1):
            y = s * (h - 0.12)
            m.caja("Bermellon", x - 0.1, x + 0.1, y - 0.1, y + 0.1, zf(x) - 0.4, zf(x) + 1.25)
            m.tubo("Oro", (x, y, zf(x) + 1.25), (x, y, zf(x) + 1.5), 0.11, 0.03, 8)
    for x in (-luz / 4, luz / 4):
        for s in (-1, 1):
            m.tubo("Bermellon", (x, s * (h - 0.4), -4.5), (x, s * (h - 0.4), zf(x) - 0.3), 0.2, 0.2, 8, False)
        m.caja("Bermellon", x - 0.15, x + 0.15, -h, h, zf(x) - 0.65, zf(x) - 0.3)
    for s in (-1, 1):
        a, b = sorted((s * luz / 2, s * (luz / 2 + 2.2)))
        m.caja("Piedra", a, b, -h - 0.4, h + 0.4, -3.5, 0.04)
    return m


def escalera(largo, sube, ancho=9.0):
    """Escalinata de piedra: sube hacia +X desde (0, 0, 0), con rellanos y muretes."""
    m = Modelo()
    tramos = max(1, round(sube / 4.5))
    rell = 2.6
    corre, alto = (largo - rell * (tramos - 1)) / tramos, sube / tramos
    x, z, h = 0.0, 0.0, ancho / 2
    n = int(math.ceil(alto / 0.17))
    for t in range(tramos):
        for i in range(n):
            m.caja("Piedra", x + i * corre / n, x + (i + 1) * corre / n + 0.04, -h, h, z + i * alto / n - 1.6, z + (i + 1) * alto / n)
        for s in (-1, 1):
            y0, y1 = sorted((s * h, s * (h + 0.6)))
            P = [(a, y, zz) for a, zz in ((x, z), (x + corre, z + alto)) for y in (y0, y1)]
            arr = [(p[0], p[1], p[2] + 0.55) for p in P]
            aba = [(p[0], p[1], p[2] - 2.2) for p in P]
            for q, f in (([arr[0], arr[1], arr[3], arr[2]], (0, 0, 1)), ([aba[0], aba[2], arr[2], arr[0]], (0, -1, 0)),
                         ([aba[1], aba[3], arr[3], arr[1]], (0, 1, 0)), ([aba[0], aba[1], arr[1], arr[0]], (-1, 0, 0)),
                         ([aba[2], aba[3], arr[3], arr[2]], (1, 0, 0))):
                m.cara("Piedra", q, f)
        x, z = x + corre, z + alto
        if t < tramos - 1:
            m.caja("Piedra", x, x + rell + 0.04, -h - 0.6, h + 0.6, z - 2.0, z)
            x += rell
    m.caja("Piedra", x, x + 5.0, -h - 0.6, h + 0.6, z - 2.5, z + 0.02)
    return m


# Escalinata de la plaza a la colina de la pagoda (la coloca ciudad_pagoda_plano.py): largo y lo que sube
ESCALERA = (68.0, 18.0)


def todos():
    S, C, P, B, V = "shoji", "celosia", "puerta", "tablas", "ventana"
    modelos = {
        "Machiya1": machiya(7.6, 8.6, [C, P, C, C], [C, S, S, C], "Madera"),
        "Machiya2": machiya(10.4, 9.4, [C, C, P, S, C], [S, S, S, S, S], "MaderaRoja", balcon=True),
        "Machiya3": machiya(6.4, 8.4, [P, C, C], [C, C, C], "MaderaRoja"),
        "Machiya4": machiya(9.2, 8.8, [S, S, P, C, C], [V, C, C, V], "Madera"),
        "Machiya5": machiya(12.2, 9.8, [C, C, P, P, C, C], [C, S, S, S, S, C], "Madera", balcon=True),
        "Casita1": machiya(8.6, 6.6, [B, P, S, C], [], "Madera", pend=0.72),
        "Casita2": machiya(10.6, 7.2, [V, S, P, S, B], [], "MaderaRoja", pend=0.72),
        "Casita3": machiya(6.8, 6.0, [P, C, B], [], "Madera", pend=0.74),
        "Posada": posada(), "Almacen": almacen(), "Templo": templo(), "Pagoda5": pagoda(),
        "Torii": torii(), "ToriiChico": torii(5.2), "FarolPiedra": farol_piedra(), "Farola": farola(), "FarolCalle": farol_calle(),
        "Puesto1": puesto("Bermellon"), "Puesto2": puesto("Tela"),
        "Puente": puente(), "PuenteChico": puente(19.0, 3.2, 1.1), "Escalera": escalera(*ESCALERA),
    }
    return {n: m.datos() for n, m in modelos.items()}


def main():
    """Con --guardar deja las formas para pagoda_edificios.py (Unreal no trae numpy) y las medidas para el plano."""
    import pagoda_cerezos
    sal = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Saved", "Historia", "pagoda")
    medidas, formas = {}, {}
    for n, partes in dict(todos(), **pagoda_cerezos.todos()).items():
        v = np.vstack([p[0] for p in partes.values()])
        medidas[n] = dict(min=v.min(0).round(3).tolist(), max=v.max(0).round(3).tolist())
        formas[n] = {m: [p[0].round(4).tolist(), p[1].round(4).tolist(), p[2].tolist(), p[3].round(3).tolist()] for m, p in partes.items()}
        print("%-12s %7d tri  %s .. %s  %s" % (n, sum(len(p[2]) for p in partes.values()), v.min(0).round(1), v.max(0).round(1), list(partes)))
    if "--guardar" in sys.argv:
        os.makedirs(sal, exist_ok=True)
        for nombre, d in (("medidas.json", medidas), ("formas.json", formas)):
            with open(os.path.join(sal, nombre), "w") as f:
                json.dump(d, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
