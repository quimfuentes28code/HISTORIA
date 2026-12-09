"""Vida de la Ciudad de la pagoda: lo que hay dentro de las tiendas abiertas y los objetos de las calles (formas, sin Unreal).

Todo es propio: barriles de sake, tinajas, lena, carro, pozo, colada, carpas de tela, banderas, guirnaldas de farolillos,
estatuillas, pila de agua, macetas, cestas, tablon de anuncios, barcas, fardos de arroz, cubos, tablillas de deseos y nenufares.
Medidas en metros; el frente mira a +X y el suelo es Z = 0. Los nombres de los materiales son los de pagoda_edificios.py.
Los coloca Tools/ciudad_pagoda_plano.py (funcion detalles).
Uso suelto: python Scripts/Python/pagoda_objetos.py <carpeta>   pinta T_PagodaLetras.png y T_PagodaCarpa.png
"""

import math
import os
import sys

import numpy as np

from pagoda_cerezos import flores
from pagoda_modelos import LETRAS, Z, Modelo, casilla, derecha, farolillo, uno

X, Y = np.array((1.0, 0, 0)), np.array((0, 1.0, 0))


# --- Piezas sueltas ------------------------------------------------------------------------------------------------
def jarra(m, x, y, z, r, h, mat="Barro", tipo=0):
    """Vasija: 0 tinaja, 1 jarron, 2 botella de sake, 3 cuenco, 4 vaso."""
    pf = [[(0.55, 0), (0.62, 0.02), (0.92, 0.35), (1.0, 0.60), (0.88, 0.82), (0.66, 0.92), (0.72, 1.0), (0.62, 1.0), (0.55, 0.90), (0.0, 0.86)],
          [(0.5, 0), (0.6, 0.03), (1.0, 0.42), (0.85, 0.64), (0.42, 0.80), (0.40, 0.90), (0.62, 1.0), (0.52, 1.0), (0.30, 0.90), (0.0, 0.86)],
          [(0.75, 0), (0.95, 0.05), (1.0, 0.45), (0.70, 0.64), (0.36, 0.78), (0.34, 0.90), (0.50, 1.0), (0.38, 1.0), (0.24, 0.93), (0.0, 0.92)],
          [(0.38, 0), (0.40, 0.14), (0.75, 0.42), (1.0, 1.0), (0.94, 1.0), (0.68, 0.48), (0.0, 0.26)],
          [(0.72, 0), (0.90, 0.08), (1.0, 1.0), (0.90, 1.0), (0.78, 0.2), (0.0, 0.16)]][tipo]
    m.torno(mat, (x, y, z), [(a * r, b * h) for a, b in pf], 18 if r < 0.12 else 26)


def tetera(m, x, y, z, mat="Metal", e=1.0):
    r = 0.085 * e
    m.torno(mat, (x, y, z), [(r * 0.7, 0), (r, r * 0.5), (r, r * 0.9), (r * 0.55, r * 1.3), (r * 0.2, r * 1.35), (r * 0.18, r * 1.6), (0, r * 1.7)], 18)
    m.tubo(mat, (x, y + r * 0.8, z + r * 0.6), (x, y + r * 1.6, z + r * 1.25), r * 0.22, r * 0.12, 8)
    q = np.linspace(0.15, math.pi - 0.15, 8)
    p = np.array((x, y, z + r * 0.95)) + Y * (np.cos(q) * r * 0.95)[:, None] + Z * (np.sin(q) * r * 1.35)[:, None]
    m.barrido(mat, p, 0.012 * e, 0.008 * e, X, 0.002)


def barril(m, x, y, z, r=0.30, h=0.56, letra="酒"):
    """Barril de sake forrado de paja, con cuerdas y un papel con su letra pegado delante."""
    c = np.array((x, y, z), float)
    m.torno("Paja", c, [(r * 0.86, 0.02), (r * 0.97, 0.05), (r * 1.02, h * 0.5), (r * 0.97, h - 0.05), (r * 0.88, h - 0.01)], 26)
    m.torno("Madera", c, [(r * 0.90, h - 0.045), (0.0, h - 0.045)], 26)
    m.torno("Madera", c, [(0.0, 0.0), (r * 0.88, 0.0), (r * 0.88, 0.04)], 26)
    an = min(r * 1.35, h * 0.8)
    a, t = np.linspace(-an / 2 / r, an / 2 / r, 12), np.linspace(0, 1, 5)
    f = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    P = c + f[None] * r * 1.032 + Z * (h / 2 + (0.5 - t) * an)[:, None, None]
    uv = casilla(letra) + (np.stack(np.broadcast_arrays((-a * r / an)[None] * 0.98, (t - 0.5)[:, None] * 0.98), -1) + 0.5) / (8, 4)
    met = np.broadcast_arrays((a * r)[None], (t * an)[:, None])
    m.lamina("RotuloPapel", P, uv, X, met[0].reshape(-1), met[1].reshape(-1))
    for q in (0.07, 0.93):
        m.torno("Cuerda", c + Z * h * q, [(r * 0.98, -0.018), (r * 1.045, 0), (r * 0.98, 0.018)], 24)


def cubo(m, x, y, z, r=0.17, h=0.24, asa=True, mat="Madera"):
    """Cubo de duelas con aros."""
    n = 16
    a = 2 * math.pi * np.arange(n) / n
    d, l = np.stack([np.cos(a), np.sin(a), 0 * a], 1), np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
    m.piezas(mat, np.array((x, y, z + h / 2)) + d * r, np.stack([d, l, np.broadcast_to(Z, d.shape)], 1), (0.010, math.pi * r / n - 0.0008, h / 2), 0.004)
    m.torno(mat, (x, y, z + 0.03), [(r, 0), (0.0, 0.0)], n)
    for q in (0.2, 0.75):
        m.torno("Bambu", (x, y, z + h * q), [(r + 0.008, -0.012), (r + 0.016, 0), (r + 0.008, 0.012)], 20)
    if asa:
        for s in (-1, 1):
            m.caja(mat, x - 0.02, x + 0.02, y + s * r - 0.010, y + s * r + 0.010, z + h * 0.6, z + h * 1.5)
        m.tubo(mat, (x, y - r - 0.02, z + h * 1.42), (x, y + r + 0.02, z + h * 1.42), 0.012, 0.012, 8)


def fruta(m, mat, c, r, n, ancho):
    """Monton redondo de fruta o verdura."""
    k = m.rng
    a, d = k.uniform(0, 2 * math.pi, n), ancho * np.sqrt(k.random(n))
    C = np.column_stack([d * np.cos(a), d * np.sin(a), r * (0.8 + 1.5 * (1 - d / ancho) * k.random(n))])
    m.rocas(mat, np.asarray(c) + C, np.eye(3), (r, r, r * 0.9), 2.0, 0.03)


def cesta(m, x, y, z, r=0.24, h=0.17, lleno=None):
    m.torno("Paja", (x, y, z), [(0, 0.012), (r * 0.72, 0.0), (r * 0.9, h * 0.5), (r, h), (r * 0.93, h), (r * 0.82, h * 0.5), (r * 0.66, 0.03), (0, 0.03)], 22)
    for q in np.linspace(0.15, 1.0, 5):
        m.torno("Bambu", (x, y, z + h * q), [(r * (0.72 + 0.28 * q), -0.009), (r * (0.72 + 0.28 * q) + 0.012, 0), (r * (0.72 + 0.28 * q), 0.009)], 22)
    if lleno:
        fruta(m, lleno, (x, y, z + h * 0.5), 0.052, 34, r * 0.78)


def hoja(m, o, d, largo, ancho, mat="Hoja"):
    """Hoja doblada por el nervio, se ve por las dos caras."""
    d = uno(d)
    l = uno(np.cross(d, Z + 0.01 * X))
    n = np.cross(l, d)
    n = n if n[2] >= 0 else -n
    s = np.array((0, 0.35, 0.7, 1.0))
    w = np.array((0.15, 1.0, 0.75, 0.05)) * ancho
    eje = np.asarray(o) + d * (s * largo)[:, None] - Z * (0.35 * largo * s * s)[:, None]
    P = np.stack([eje - l * w[:, None] + n * 0.3 * w[:, None], eje, eje + l * w[:, None] + n * 0.3 * w[:, None]], 1)
    m.tela(mat, P, np.stack(np.broadcast_arrays(np.array((-1, 0, 1))[None] * ancho, (s * largo)[:, None]), -1), n, grueso=0.0006)


def rabanos(m, x, y, z, n=7):
    """Nabos largos con sus hojas."""
    for i in range(n):
        o = np.array((x, y + (i - n / 2) * 0.072, z + 0.04 + 0.05 * (i % 2)))
        d = uno((1, m.rng.normal(0, 0.06), 0.02))
        m.torno("Esmalte", o, [(0, -0.20), (0.018, -0.15), (0.036, 0.0), (0.040, 0.12), (0.02, 0.15), (0, 0.15)], 10, d)
        for _ in range(4):
            hoja(m, o + d * 0.14, uno(d + m.rng.normal(0, 0.35, 3)), 0.22, 0.035)


def mata(m, x, y, z, r, alto, flor=0, hojas=34):
    """Mata redonda; flor = cuantas flores."""
    c, k = np.array((x, y, z + alto * 0.55)), m.rng
    for _ in range(hojas):
        e = uno(k.normal(0, 1, 3) + (0, 0, 0.5))
        hoja(m, c + e * (r * 0.35, r * 0.35, alto * 0.16), e + (0, 0, 0.35), r * k.uniform(0.6, 1.0), r * 0.16)
    if flor:
        e = uno(k.normal(0, 1, (flor, 3)) + (0, 0, 0.7))
        C = c + e * np.array((r, r, alto * 0.5)) * k.uniform(0.85, 1.1, (flor, 1))
        v, uv, t, n, u1 = flores(C, uno(e + k.normal(0, 0.2, (flor, 3))), k.uniform(0.022, 0.034, flor), k, e)
        m.p.setdefault("Flor", []).append((v, uv, t, n, np.column_stack([u1, 0 * u1[:, 0]])))


def maceta(m, x, y, z, r=0.13, h=0.16, mat="Barro", alto=0.3, flor=16):
    m.torno(mat, (x, y, z), [(0, 0.0), (r * 0.7, 0), (r * 0.95, h * 0.8), (r * 1.06, h * 0.82), (r * 1.06, h), (r * 0.92, h), (r * 0.88, h * 0.85), (0, h * 0.85)], 20)
    mata(m, x, y, z + h * 0.85, r * 1.35, alto, flor)


def bonsai(m, x, y, z, e=1.0):
    k = m.rng
    m.caja("EsmalteAzul", x - 0.11 * e, x + 0.11 * e, y - 0.19 * e, y + 0.19 * e, z + 0.01, z + 0.10 * e, 0.015)
    q = np.array([(0, 0, 0.09), (0.01, 0.06, 0.18), (0, 0.0, 0.28), (0.0, -0.09, 0.36), (0, -0.04, 0.47)]) * e + (x, y, z)
    for i in range(4):
        m.tubo("Corteza", q[i], q[i + 1], (0.030 - 0.005 * i) * e, (0.025 - 0.005 * i) * e, 8, False)
    for o, r in ((q[2] + Y * 0.11 * e, 0.10), (q[3] - Y * 0.10 * e, 0.11), (q[4], 0.12)):
        for _ in range(36):
            d = uno(k.normal(0, 1, 3) * (1, 1, 0.5) + (0, 0, 0.25))
            hoja(m, o + d * r * e * (0.5, 0.8, 0.25), d + (0, 0, 0.3), 0.055 * e, 0.013 * e)


def estante(m, x, y0, y1, z0, baldas, paso, fondo=0.34):
    """Estanteria contra la pared del fondo (la pared en x). Devuelve la altura de cada balda."""
    zs = [z0 + 0.12 + paso * i for i in range(baldas)]
    for z in zs:
        m.caja("Madera", x, x + fondo, y0, y1, z - 0.03, z)
    for y in np.linspace(y0, y1, max(2, int((y1 - y0) / 1.3) + 1)):
        m.caja("Viga", x, x + fondo, y - 0.022, y + 0.022, z0, zs[-1] + paso * 0.85)
    m.caja("Viga", x, x + fondo, y0 - 0.03, y1 + 0.03, zs[-1] + paso * 0.85, zs[-1] + paso * 0.85 + 0.04)
    return zs


def andon(m, x, y, z, e=1.0):
    """Lampara de papel de suelo, con su luz."""
    g, h = 0.13 * e, 0.46 * e
    m.caja("PapelLuz", x - g + 0.012, x + g - 0.012, y - g + 0.012, y + g - 0.012, z + 0.08 * e, z + h)
    for a in (-g, g):
        for b in (-g, g):
            m.caja("Laca", x + a - 0.011, x + a + 0.011, y + b - 0.011, y + b + 0.011, z, z + h + 0.03)
        for q in (0.07 * e, h * 0.55, h):
            m.caja("Laca", x + a - 0.007, x + a + 0.007, y - g, y + g, z + q - 0.007, z + q + 0.007)
            m.caja("Laca", x - g, x + g, y + a - 0.007, y + a + 0.007, z + q - 0.007, z + q + 0.007)


def banco(m, x, y, z, largo=1.5, ancho=0.72, alto=0.40):
    """Tarima de te con su pano rojo."""
    m.caja("Madera", x - ancho / 2, x + ancho / 2, y - largo / 2, y + largo / 2, z + alto - 0.05, z + alto)
    for a in (-1, 1):
        for b in (-1, 1):
            p, q = x + a * (ancho / 2 - 0.06), y + b * (largo / 2 - 0.12)
            m.caja("Viga", p - 0.03, p + 0.03, q - 0.03, q + 0.03, z - (0.2 if z == 0 else 0), z + alto - 0.05)
    s = np.array((-1.32, -1.0, -0.9, 0, 0.9, 1.0, 1.32))
    u, v = np.clip(s, -1, 1) * (ancho / 2 + 0.008), np.linspace(-0.36, 0.36, 9) * largo
    baja = np.maximum(np.abs(s) - 1, 0) * 0.75
    P = np.stack(np.broadcast_arrays(x + u[:, None] + (np.sign(s) * baja)[:, None] * 0.04 * np.sin(v * 14)[None], y + v[None], z + alto + 0.010 - baja[:, None]), -1)
    m.tela("TelaRoja", P, np.stack(np.broadcast_arrays(v[None], (s * ancho / 2)[:, None]), -1), Z, 0.4)


def sombrilla_sola(m, x, y, z, r=1.25, alto=2.35):
    """Gran sombrilla de papel rojo con varillas de bambu."""
    n = 40
    m.tubo("Bambu", (x, y, z - 0.3), (x, y, z + alto + 0.12), 0.026, 0.022, 12)
    a, t = 2 * math.pi * np.arange(n + 1) / n, np.linspace(0.02, 1, 7)
    sube = lambda q: alto - 0.50 * q ** 1.25  # noqa: E731
    P = np.stack([x + r * t[:, None] * np.cos(a)[None], y + r * t[:, None] * np.sin(a)[None],
                  z + sube(t)[:, None] + 0.012 * t[:, None] * np.where(np.arange(n + 1) % 2, -1, 1)[None]], -1)
    m.tela("PapelRojo", P, np.stack(np.broadcast_arrays(a[None] * r * 0.6, (t * r)[:, None]), -1), Z, 0.5)
    for i in range(0, n, 2):
        d = np.array((math.cos(a[i]), math.sin(a[i]), 0))
        q = np.array([np.array((x, y, z + sube(w) - 0.022)) + d * r * w for w in (0.03, 0.4, 0.75, 1.02)])
        for p0, p1 in zip(q, q[1:]):
            m.tubo("Bambu", p0, p1, 0.008, 0.007, 5, False)
        m.tubo("Bambu", (x, y, z + alto - 0.72), np.array((x, y, z + sube(0.5) - 0.03)) + d * r * 0.5, 0.006, 0.006, 5, False)
    m.torno("Laca", (x, y, z + alto - 0.02), [(0.07, 0), (0.06, 0.05), (0.03, 0.10), (0.03, 0.15), (0, 0.16)], 14)
    m.torno("Laca", (x, y, z + alto - 0.76), [(0.0, 0), (0.05, 0), (0.05, 0.08), (0.0, 0.08)], 12)


def kimono(m, o, mat):
    """Kimono extendido en su percha, mirando a +X."""
    o = np.asarray(o, float)
    for s in (-1, 1):
        m.caja("Laca", o[0] - 0.02, o[0] + 0.02, o[1] + s * 0.66 - 0.02, o[1] + s * 0.66 + 0.02, o[2], o[2] + 1.62)
        m.caja("Laca", o[0] - 0.18, o[0] + 0.18, o[1] + s * 0.66 - 0.03, o[1] + s * 0.66 + 0.03, o[2], o[2] + 0.05)
    m.tubo("Laca", o + (0, -0.74, 1.6), o + (0, 0.74, 1.6), 0.018, 0.018, 10)

    def pano(y0, y1, z0, z1, d, c):
        a, t = np.linspace(y0, y1, 9), np.linspace(z1, z0, 10)
        P = np.stack(np.broadcast_arrays(o[0] + d + 0.016 * np.sin(a * 22)[None] * np.linspace(0.2, 1, 10)[:, None], o[1] + a[None], o[2] + t[:, None]), -1)
        m.tela(c, P, np.stack(np.broadcast_arrays(a[None], -t[:, None]), -1), X, 0.3)
    pano(-0.30, 0.30, 0.22, 1.58, 0.03, mat)
    for s in (-1, 1):
        pano(*sorted((s * 0.30, s * 0.63)), 0.92, 1.58, 0.028, mat)
        e = uno((0, 1, s * 2.2))
        m.piezas("TelaClara", [o + (0.056, s * 0.075, 1.42)], np.stack([X, e, np.cross(X, e)]), (0.006, 0.19, 0.022), 0.003)
    pano(-0.31, 0.31, 0.86, 1.10, 0.052, "TelaOcre")


# --- Interior de las casas abiertas ----------------------------------------------------------------------------------
def surtido(m, tipo, sala, z):
    """Llena la habitacion abierta de una casa. sala = (x del fondo, x de la fachada, y0, y1); z = suelo de tablas."""
    x0, x1, y0, y1 = sala
    ym, an = (y0 + y1) / 2, y1 - y0
    k = m.rng
    xf = x0 + 0.03
    loza = ("Barro", "Esmalte", "EsmalteVerde", "EsmalteAzul")

    def colgante(x, y, letra, mat="FarolBlanco", r=0.17):
        farolillo(m, x, y, z + 2.48, r, r * 2.5, letra, mat)
    if tipo == "hogar":                                          # tatami, mesa baja con te, cojines, pergamino y lamparas
        w, h, t = (x1 - x0 - 0.9) / 2, (an - 0.12) / 3, z + 0.05
        for i in range(3):
            for j in range(2):
                a, b = x0 + 0.1 + w * j, y0 + 0.06 + h * i
                m.caja("Tatami", a + 0.004, a + w - 0.004, b + 0.004, b + h - 0.004, z, t, 0.008)
                for q in (b + 0.003, b + h - 0.031):
                    m.caja("Tela", a + 0.003, a + w - 0.003, q, q + 0.028, z + 0.002, t + 0.003, 0.002)
        x = (x0 + x1) / 2 - 0.35
        m.caja("Laca", x - 0.36, x + 0.36, ym - 0.52, ym + 0.52, t + 0.29, t + 0.33)
        for a in (-0.3, 0.3):
            for b in (-0.45, 0.45):
                m.caja("Laca", x + a - 0.025, x + a + 0.025, ym + b - 0.025, ym + b + 0.025, t, t + 0.29)
        for a, b, mat in ((-0.68, 0, "TelaRoja"), (0.66, 0.1, "Tela"), (0, -0.85, "Tela"), (0, 0.85, "TelaRoja")):
            m.rocas(mat, [(x + a, ym + b, t + 0.04)], np.eye(3), (0.26, 0.26, 0.055), 5, 0.03)
        tetera(m, x, ym, t + 0.33)
        for a, b in ((-0.2, 0.22), (0.2, -0.2), (0.15, 0.25), (-0.2, -0.25)):
            jarra(m, x + a, ym + b, t + 0.33, 0.034, 0.06, "Esmalte", 4)
        m.caja("Madera", xf, xf + 0.5, ym - 0.9, ym + 0.9, z, z + 0.16)
        m.rotulo("RotuloPapel", (xf, ym, z + 2.15), 0.52, 1.30, "花月", derecha(X), X)
        for q in (2.17, 0.83):
            m.tubo("Laca", (xf + 0.01, ym - 0.31, z + q), (xf + 0.01, ym + 0.31, z + q), 0.016, 0.016, 8)
        jarra(m, xf + 0.25, ym + 0.55, z + 0.16, 0.09, 0.26, "EsmalteAzul", 1)
        mata(m, xf + 0.25, ym + 0.55, z + 0.40, 0.16, 0.34, 30, 10)
        bonsai(m, xf + 0.25, ym - 0.55, z + 0.16, 0.9)
        andon(m, x1 - 0.9, y0 + 0.35, t)
        andon(m, x0 + 0.8, y1 - 0.35, t)
    elif tipo == "te":
        for i, h in enumerate(estante(m, xf, y0 + 0.1, y1 - 0.1, z + 0.7, 3, 0.42, 0.28)):
            for y in np.arange(y0 + 0.25, y1 - 0.2, 0.19):
                if i == 1:
                    jarra(m, xf + 0.14, y, h, 0.055, 0.075, loza[k.integers(4)], int(k.integers(3, 5)))
                else:
                    m.torno(("Laca", "EsmalteVerde", "Barro")[k.integers(3)], (xf + 0.14, y, h),
                            [(0, 0), (0.068, 0), (0.07, 0.15), (0.072, 0.155), (0.072, 0.20), (0.06, 0.215), (0, 0.22)], 16)
        for s in (-1, 1):
            b = ym + s * an * 0.24
            banco(m, x0 + 1.45, b, z, min(1.5, an * 0.42))
            tetera(m, x0 + 1.45, b, z + 0.415)
            for a in (-0.18, 0.2):
                jarra(m, x0 + 1.45 + a, b + 0.22, z + 0.415, 0.036, 0.062, "Esmalte", 4)
            colgante(x0 + 2.0, b, "茶")
        m.caja("Barro", xf + 0.3, xf + 0.85, y1 - 0.85, y1 - 0.2, z, z + 0.42, 0.04)   # fogon con la tetera grande
        tetera(m, xf + 0.58, y1 - 0.52, z + 0.42, "Metal", 2.0)
        andon(m, x1 - 0.7, y0 + 0.3, z)
    elif tipo == "sake":
        n = int((an - 0.2) / 0.66)
        for i in range(3):
            for j in range(n):
                barril(m, xf + 0.36, ym + (j - (n - 1) / 2) * 0.66, z + 0.58 * i, letra="酒福桜山春"[(i + 2 * j) % 5])
        m.caja("Madera", x0 + 1.75, x0 + 2.25, y0 + 0.15, y1 - 1.15, z + 0.82, z + 0.88)       # mostrador con botellas
        m.caja("MaderaRoja", x0 + 1.82, x0 + 2.18, y0 + 0.2, y1 - 1.2, z, z + 0.82)
        for y in np.arange(y0 + 0.3, y1 - 1.25, 0.16):
            jarra(m, x0 + 1.98 + k.uniform(-0.08, 0.08), y, z + 0.88, 0.045, 0.19, loza[k.integers(4)], 2)
        for s in (-1, 1):
            colgante(x0 + 2.3, ym + s * an * 0.25, "酒", "FarolRojo")
    elif tipo == "ceramica":
        for i, h in enumerate(estante(m, xf, y0 + 0.1, y1 - 0.1, z + 0.1, 4, 0.50, 0.36)):
            y = y0 + 0.28
            while y < y1 - 0.25:
                t, r, mat = int(k.integers(0, 4)) if i < 3 else 3, k.uniform(0.07, 0.13), loza[k.integers(4)]
                if t == 3:
                    for q in range(int(k.integers(2, 5))):
                        jarra(m, xf + 0.18, y, h + 0.028 * q, r, 0.085, mat, 3)
                else:
                    jarra(m, xf + 0.18, y, h, r * (0.7 if t == 2 else 1), r * (2.6 if t else 2.1), mat, t)
                y += 2 * r + 0.06
        m.caja("Madera", x0 + 1.5, x0 + 2.3, ym - an * 0.32, ym + an * 0.32, z + 0.45, z + 0.50)
        for s in (-1, 1):
            m.caja("Viga", x0 + 1.55, x0 + 2.25, ym + s * an * 0.28 - 0.03, ym + s * an * 0.28 + 0.03, z, z + 0.45)
        for i, y in enumerate(np.linspace(ym - an * 0.27, ym + an * 0.27, 7)):
            jarra(m, x0 + 1.7, y, z + 0.5, 0.085, 0.09, loza[1 + i % 3], 3)
            jarra(m, x0 + 2.05, y, z + 0.5, 0.06, 0.2, loza[(i + 2) % 4], 1 + i % 2)
        for y in (y0 + 0.4, y1 - 0.4):
            jarra(m, x0 + 2.75, y, z, 0.27, 0.62, "Barro", 0)
        colgante(x0 + 2.2, ym, "陶")
    elif tipo == "telas":
        col = ("Tela", "TelaRoja", "TelaClara", "TelaOcre", "TelaVerde", "TelaMalva")
        for h in estante(m, xf, y0 + 0.1, y1 - 0.1, z + 0.1, 5, 0.40, 0.40):                    # rollos de tela, de punta
            for q in range(2):
                for y in np.arange(y0 + 0.24 + 0.07 * q, y1 - 0.2, 0.145):
                    r, c = k.uniform(0.055, 0.068), col[k.integers(6)]
                    if k.random() < 0.92:
                        m.tubo(c, (xf + 0.02, y, h + r + 0.12 * q), (xf + k.uniform(0.36, 0.42), y, h + r + 0.12 * q), r, r, 14)
        for y, c in ((y0 + 0.75, "TelaRoja"), (y1 - 0.75, "TelaMalva")):
            kimono(m, (x0 + 1.5, y, z), c)
        m.caja("Madera", x0 + 2.0, x0 + 2.6, ym - 0.5, ym + 0.5, z + 0.30, z + 0.35)
        m.caja("Viga", x0 + 2.05, x0 + 2.55, ym - 0.45, ym + 0.45, z, z + 0.30)
        for i in range(4):
            m.caja(col[i], x0 + 2.08, x0 + 2.5, ym - 0.36 + 0.01 * i, ym + 0.30 - 0.02 * i, z + 0.35 + 0.05 * i, z + 0.395 + 0.05 * i, 0.018)
        for y in (y0 + 0.5, y1 - 0.5):
            colgante(x0 + 2.3, y, "服")
    elif tipo == "comida":
        m.caja("Madera", x0 + 2.0, x0 + 2.55, y0 + 0.2, y1 - 1.2, z + 0.82, z + 0.88)           # barra con cuencos y taburetes
        m.caja("MaderaRoja", x0 + 2.12, x0 + 2.45, y0 + 0.25, y1 - 1.25, z, z + 0.82)
        for y in np.arange(y0 + 0.5, y1 - 1.3, 0.62):
            jarra(m, x0 + 2.3, y, z + 0.88, 0.095, 0.085, "Laca", 3)
            m.torno("TelaClara", (x0 + 2.3, y, z + 0.93), [(0.075, 0), (0.05, 0.02), (0, 0.025)], 14)
            for d in (0, 0.015):
                m.palo("Bambu", (x0 + 2.2, y + 0.07 + d, z + 0.972), (x0 + 2.42, y + 0.11 + d, z + 0.972), 0.006, 0.006)
            m.torno("Madera", (x0 + 2.95, y, z), [(0.11, 0), (0.12, 0.04), (0.05, 0.1), (0.05, 0.36), (0.16, 0.40), (0.16, 0.45), (0, 0.45)], 16)
        m.caja("Barro", xf + 0.05, xf + 0.85, y0 + 0.2, y0 + 1.7, z, z + 0.68, 0.05)            # cocina: dos ollas
        for y in (y0 + 0.58, y0 + 1.30):
            m.torno("Metal", (xf + 0.45, y, z + 0.60), [(0.26, 0), (0.30, 0.1), (0.30, 0.2), (0.33, 0.21), (0.33, 0.23), (0.0, 0.17)], 22)
            m.torno("Madera", (xf + 0.45, y, z + 0.83), [(0.31, 0), (0.31, 0.025), (0, 0.03)], 20)
            m.caja("Madera", xf + 0.43, xf + 0.47, y - 0.16, y + 0.16, z + 0.855, z + 0.90)
        for h in estante(m, xf, y0 + 0.1, y1 - 0.1, z + 1.25, 2, 0.40, 0.28):
            for y in np.arange(y0 + 0.3, y1 - 0.25, 0.24):
                mat = ("Laca", "Esmalte", "EsmalteAzul")[k.integers(3)]
                for q in range(int(k.integers(1, 5))):
                    jarra(m, xf + 0.15, y, h + 0.028 * q, 0.09, 0.08, mat, 3)
        cesta(m, xf + 0.4, y1 - 0.45, z, lleno="Col")
        for y in np.linspace(y0 + 0.4, y1 - 0.4, 4):
            colgante(x0 + 2.35, y, "麺", "FarolRojo", 0.15)
    else:
        raise ValueError(tipo)


# --- Objetos de la calle -------------------------------------------------------------------------------------------
def sombrilla():
    m = Modelo(51)
    sombrilla_sola(m, -0.15, 0.85, 0)
    banco(m, 0.25, 0, 0, 1.7, 0.75)
    tetera(m, 0.22, 0.22, 0.415)
    m.caja("Laca", 0.02, 0.42, -0.35, 0.02, 0.412, 0.432)
    for a, b in ((0.12, -0.25), (0.3, -0.1)):
        jarra(m, a, b, 0.432, 0.036, 0.062, "Esmalte", 4)
    return m


def barriles():
    """Pared de barriles de sake en su armazon, como a la entrada de los santuarios."""
    m = Modelo(52)
    for s in (-1, 1):
        for x in (-0.33, 0.33):
            m.caja("Viga", x - 0.04, x + 0.04, s * 1.08 - 0.04, s * 1.08 + 0.04, -0.4, 2.2)
    for i in range(3):
        m.caja("Madera", -0.36, 0.36, -1.12, 1.12, 0.10 + 0.64 * i, 0.15 + 0.64 * i)
        for j in range(3):
            barril(m, 0.02, (j - 1) * 0.67, 0.15 + 0.64 * i, letra="酒福桜山花月春風川"[3 * i + j])
    m.piezas("Madera", [(0.0, 0, 2.28)], np.stack([uno((1, 0, -0.2)), Y, uno((0.2, 0, 1))]), (0.58, 1.3, 0.02))
    return m


def tinajas():
    m = Modelo(53)
    for x, y, r, h, mat in ((-0.15, -0.45, 0.30, 0.72, "Barro"), (-0.1, 0.2, 0.26, 0.58, "Barro"), (0.28, -0.12, 0.17, 0.34, "EsmalteVerde"),
                            (0.2, 0.58, 0.20, 0.40, "Barro"), (0.36, 0.27, 0.11, 0.2, "EsmalteAzul")):
        jarra(m, x, y, -0.02, r, h, mat, 0)
    m.torno("Madera", (-0.15, -0.45, 0.70), [(0.0, 0), (0.24, 0), (0.24, 0.025), (0, 0.025)], 20)
    m.rocas("Piedra", [(-0.15, -0.45, 0.76)], np.eye(3), (0.09, 0.12, 0.05), 2.5, 0.1)
    return m


def lena():
    """Lena partida, apilada bajo un tejadillo."""
    m = Modelo(54)
    for s in (-1, 1):
        for x, h in ((-0.3, 1.5), (0.3, 1.28)):
            m.caja("Viga", x - 0.04, x + 0.04, s * 0.95 - 0.04, s * 0.95 + 0.04, -0.4, h)
    n = 13
    for i in range(8):
        for j in range(n):
            r, e = m.rng.uniform(0.055, 0.075), m.rng.normal(0, 0.02)
            y, z = -0.84 + 1.68 * (j + 0.5 * (i % 2)) / n, 0.07 + 0.125 * i
            m.torno("Corteza", (-0.26 + e, y, z), [(r, 0), (r, 0.52)], 8, X)
            for x, s in ((-0.26 + e, -1), (0.26 + e, 1)):
                m.torno("Tablon", (x, y, z), [(r, 0), (0, 0.004)], 8, X * s)
    for j in range(9):
        y = -1.12 + 2.24 * (j + 0.5) / 9
        m.piezas("Tablon", [(0, y, 1.42 + 0.012 * (j % 2))], np.stack([uno((1, 0, -0.36)), Y, uno((0.36, 0, 1))]), (0.52, 0.135, 0.011))
    return m


def rueda(m, c, r, lado):
    c, e = np.asarray(c, float), Y * lado
    m.torno("Madera", c - e * 0.03, [(r - 0.06, 0), (r, 0.0), (r, 0.06), (r - 0.06, 0.06), (r - 0.06, 0.0)], 30, e)
    m.torno("Metal", c - e * 0.03, [(r + 0.004, 0.004), (r + 0.010, 0.006), (r + 0.010, 0.054), (r + 0.004, 0.056)], 30, e)
    m.torno("Viga", c - e * 0.08, [(0, 0), (0.06, 0), (0.07, 0.05), (0.07, 0.11), (0.05, 0.16), (0, 0.16)], 14, e)
    for i in range(12):
        a = math.pi * i / 6 + 0.1
        d = np.array((math.cos(a), 0, math.sin(a)))
        m.palo("Madera", c + d * 0.06, c + d * (r - 0.05), 0.035, 0.028, Y)


def fardo(m, c, d, r=0.20, largo=0.66):
    """Fardo de arroz (tawara)."""
    d = uno(d)
    c = np.asarray(c, float) - d * largo / 2
    m.torno("Paja", c, [(0, 0.03), (r * 0.7, 0.0), (r * 0.98, 0.03), (r, largo * 0.5), (r * 0.98, largo - 0.03), (r * 0.7, largo), (0, largo - 0.03)], 22, d)
    for q in (0.12, 0.37, 0.63, 0.88):
        m.torno("Cuerda", c + d * largo * q, [(r * 0.97, -0.02), (r * 1.05, 0), (r * 0.97, 0.02)], 20, d)


def carro():
    """Carro de mano cargado de fardos y cestas. Las varas, hacia +X y apoyadas en el suelo."""
    m = Modelo(55)
    i = 0.10
    f = lambda x: 0.62 - i * x  # noqa: E731
    for s in (-1, 1):
        rueda(m, (0, s * 0.66, 0.52), 0.52, s)
        m.palo("Viga", (-1.1, s * 0.48, f(-1.1)), (2.35, s * 0.40, 0.24), 0.07, 0.09)
    m.tubo("Viga", (0, -0.72, 0.52), (0, 0.72, 0.52), 0.035, 0.035, 12)
    m.tubo("Viga", (2.25, -0.46, 0.27), (2.25, 0.46, 0.27), 0.028, 0.028, 12)
    for k in range(9):
        x = -1.02 + 0.235 * k
        m.piezas("Tablon", [(x, 0, f(x) + 0.062)], np.stack([uno((1, 0, -i)), Y, uno((i, 0, 1))]), (0.113, 0.56, 0.014))
    for x in (-0.72, -0.3, 0.12):
        fardo(m, (x, 0, f(x) + 0.28), Y, 0.20, 0.9)
    for x in (-0.51, -0.09):
        fardo(m, (x, 0, f(x) + 0.62), Y, 0.20, 0.86)
    cesta(m, 0.62, 0.22, f(0.62) + 0.08, 0.23, 0.18, "Caqui")
    cesta(m, 0.62, -0.27, f(0.62) + 0.08, 0.22, 0.18, "Col")
    return m


def pozo():
    """Pozo de piedra con tejadillo, polea y cubo."""
    m = Modelo(56)
    n = 12
    for h in range(3):
        a = 2 * math.pi * (np.arange(n) + 0.5 * (h % 2)) / n
        d, l = np.stack([np.cos(a), np.sin(a), 0 * a], 1), np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
        m.piezas("Piedra", d * 0.72 + Z * (0.12 + 0.27 * h), np.stack([d, l, np.broadcast_to(Z, d.shape)], 1), (0.14, math.pi * 0.72 / n + 0.02, 0.134), 0.03)
    m.torno("Laca", (0, 0, 0.35), [(0.62, 0), (0, 0)], 20)
    for s in (-1, 1):
        m.caja("Viga", -0.07, 0.07, s * 1.0 - 0.07, s * 1.0 + 0.07, -0.5, 2.35)
        m.rocas("Piedra", [(0, s * 1.0, 0)], np.eye(3), (0.2, 0.2, 0.14), 3, 0.06)
    m.caja("Viga", -0.07, 0.07, -1.25, 1.25, 2.2, 2.36)
    m.torno("Madera", (0, -0.035, 1.93), [(0, 0), (0.15, 0), (0.12, 0.035), (0.15, 0.07), (0, 0.07)], 20, Y)
    for y in (-0.05, 0.05):
        m.caja("Viga", -0.02, 0.02, y - 0.008, y + 0.008, 1.9, 2.2)
    m.tubo("Cuerda", (0.13, 0, 1.93), (0.13, 0, 1.42), 0.011, 0.011, 7, False)
    m.tubo("Cuerda", (-0.13, 0, 1.93), (-0.60, 0.1, 0.92), 0.011, 0.011, 7, False)
    cubo(m, 0.13, 0, 1.08, 0.15, 0.22)
    m.dos_aguas(2.36, 1.0, 1.5, 0.62, 0.05, 1.15, "Madera", 0.06, grueso=0.10, cabio=0.4)
    cubo(m, 0.95, 0.75, 0.0)
    return m


def colada():
    """Ropa tendida en una cana de bambu: la mueve el viento."""
    m = Modelo(57)
    for s in (-1, 1):
        for d in (-1, 1):
            m.tubo("Bambu", (d * 0.35, s * 1.7, -0.3), (-d * 0.06, s * 1.7, 2.1), 0.028, 0.022, 9)
    m.tubo("Bambu", (0, -2.1, 2.0), (0, 2.1, 2.0), 0.024, 0.020, 10)
    y = -1.5
    for an, al, mat in ((0.62, 1.15, "NorenAzul"), (0.42, 0.55, "NorenClaro"), (0.75, 1.30, "NorenRojo"), (0.36, 0.50, "NorenClaro"), (0.60, 1.05, "NorenOcre")):
        for g in (X, -X):
            m.rotulo(mat, (0.026 * g[0], y + an / 2, 2.02), an, al, [None], derecha(g), g, peso=lambda q: 0.8 * q[..., 1] ** 1.3)
        y += an + 0.07
    cesta(m, 0.6, 0.3, 0, 0.28, 0.22)
    m.rocas("TelaClara", [(0.6, 0.3, 0.2)], np.eye(3), (0.2, 0.2, 0.1), 2.2, 0.16)
    return m


def carpas():
    """Koinobori: mastil con carpas de tela que ondean."""
    m = Modelo(58)
    m.tubo("Bambu", (0, 0, -0.6), (0, 0, 8.6), 0.065, 0.035, 14)
    m.torno("Oro", (0, 0, 8.6), [(0, 0), (0.05, 0.02), (0.14, 0.14), (0.05, 0.26), (0, 0.28)], 16)
    for i in range(8):                                           # molinete
        d = np.array((0, math.cos(math.pi * i / 4), math.sin(math.pi * i / 4)))
        m.piezas("Oro" if i % 2 else "TelaRoja", [np.array((0.1, 0, 8.35)) + d * 0.16], np.stack([X, d, np.cross(X, d)]), (0.004, 0.14, 0.035), 0.002)
    z, n, k = 7.6, 20, 16
    T = [(i * (k + 1) + j, i * (k + 1) + j + 1, (i + 1) * (k + 1) + j + 1) for i in range(n - 1) for j in range(k)]
    T += [(i * (k + 1) + j, (i + 1) * (k + 1) + j + 1, (i + 1) * (k + 1) + j) for i in range(n - 1) for j in range(k)]
    t, a = np.linspace(0, 1, n), np.linspace(0, 2 * math.pi, k + 1)
    for L, mat in ((3.1, "KoiNegra"), (2.6, "KoiRoja"), (2.1, "KoiAzul")):
        r = L * 0.115 * np.interp(t, (0, 0.06, 0.3, 0.72, 0.84, 1.0), (0.80, 1.0, 1.06, 0.62, 0.55, 1.0))
        plano = np.interp(t, (0, 0.65, 0.85, 1), (1, 0.8, 0.25, 0.08))         # la cola se aplasta
        c = np.stack([0.16 + L * t, 0 * t, z - 0.10 * L * t ** 2], 1)
        N = np.stack(np.broadcast_arrays(0.0, np.cos(a)[None], (plano[:, None] + 0.05) * np.sin(a)[None]), -1)
        P = c[:, None] + np.stack(np.broadcast_arrays(0.0, (r * plano)[:, None] * np.cos(a)[None], r[:, None] * np.sin(a)[None]), -1)
        uv = np.stack(np.broadcast_arrays(t[:, None], 0.5 - 0.5 * np.sin(a)[None]), -1)
        w = np.broadcast_to((2.2 * t ** 1.4)[:, None], (n, k + 1)).reshape(-1)
        for s in (1, -1):
            m.mete(mat, (P - uno(N) * (0.0 if s > 0 else 0.006)).reshape(-1, 3), uv.reshape(-1, 2), list(T), (N * s).reshape(-1, 3), 0.5, 0.5, w)
        m.torno("Bambu", (0.16, 0, z), [(r[0] - 0.008, -0.008), (r[0] + 0.008, 0), (r[0] - 0.008, 0.008)], 20, X)
        for s in (-1, 1):
            m.tubo("Cuerda", (0.16, 0, z + s * r[0]), (0.03, 0, z), 0.005, 0.005, 5, False)
        z -= L * 0.36
    return m


def bandera(mat, letras):
    """Estandarte alto de tela con letras (nobori)."""
    m = Modelo(59)
    m.rocas("Piedra", [(0, 0, 0.02)], np.eye(3), (0.2, 0.2, 0.13), 3, 0.06)
    m.tubo("Bambu", (0, 0, -0.3), (0, 0, 3.55), 0.022, 0.016, 10)
    m.tubo("Bambu", (0, -0.04, 3.42), (0, 0.66, 3.42), 0.012, 0.012, 8)
    al = 2.35
    for g in (X, -X):                                            # sujeta arriba y por el lado del palo
        u = derecha(g)
        m.rotulo(mat, (0, 0.33, 3.41), 0.58, al, list(letras), u, g,
                 peso=lambda q, s=u[1]: np.clip(q[..., 0] * s + 0.5, 0, 1) * (0.15 + 0.85 * q[..., 1]) * 0.9)
    for q in np.linspace(0.03, 0.97, 7):
        m.caja("TelaClara", -0.026, 0.026, -0.026, 0.05, 3.41 - al * q - 0.02, 3.41 - al * q + 0.02)
    return m


def guirnalda(luz):
    """Cuerda con farolillos de lado a lado de la calle, entre dos postes. luz = distancia entre postes."""
    m = Modelo(60)
    h = luz / 2
    for s in (-1, 1):
        m.rocas("Piedra", [(0, s * h, -0.05)], np.eye(3), (0.2, 0.2, 0.2), 4, 0.05)
        m.torno("Viga", (0, s * h, -0.5), [(0.085, 0), (0.07, 5.3), (0.085, 5.31), (0.085, 5.36), (0, 5.44)], 14)
        m.palo("Viga", (0, s * (h - 0.04), 4.2), (0, s * (h - 0.42), 4.62), 0.04, 0.05, X)
        m.caja("Viga", -0.03, 0.03, min(s * h, s * (h - 0.6)), max(s * h, s * (h - 0.6)), 4.62, 4.69)
    n = int(round(luz / 1.15))
    f = lambda y: 4.62 - 0.42 * (1 - (y / (h - 0.5)) ** 2)  # noqa: E731
    ys = np.linspace(-(h - 0.5), h - 0.5, 25)
    for a, b in zip(ys, ys[1:]):
        m.tubo("Cuerda", (0, a, f(a)), (0, b, f(b)), 0.012, 0.012, 6, False)
    for i in range(n):
        y = -(h - 0.5) + (2 * h - 1) * (i + 0.5) / n
        farolillo(m, 0, y, f(y), 0.17, 0.44, "祭桜春花福"[i % 5], "FarolBlanco" if i % 2 else "FarolRojo")
    return m


def jizo():
    """Tres estatuillas de piedra con gorro y babero rojos."""
    m = Modelo(61)
    m.rocas("Piedra", [(0, 0, 0.02)], np.eye(3), (0.34, 0.85, 0.14), 5, 0.04)
    for y, e in ((-0.5, 0.9), (0.0, 1.08), (0.5, 0.82)):
        c = np.array((0, y, 0.14))
        m.torno("Piedra", c, [(0.17 * e, 0), (0.18 * e, 0.05 * e), (0.13 * e, 0.07 * e), (0.14 * e, 0.12 * e), (0.155 * e, 0.28 * e), (0.14 * e, 0.45 * e),
                              (0.07 * e, 0.54 * e), (0.05 * e, 0.56 * e)], 22)
        h = c + Z * 0.66 * e
        m.rocas("Piedra", [h], np.eye(3), (0.105 * e, 0.10 * e, 0.12 * e), 2.0, 0.015)
        m.rocas("Piedra", [c + (0.14 * e, 0, 0.36 * e)], np.eye(3), (0.035 * e, 0.045 * e, 0.06 * e), 2.2, 0.02)   # manos juntas
        for s in (-1, 1):
            m.rocas("Piedra", [h + (0, s * 0.10 * e, -0.01)], np.eye(3), (0.018 * e, 0.014 * e, 0.045 * e), 2, 0.02)
            q = h + (0.099 * e, s * 0.037 * e, 0.004)
            m.caja("Viga", q[0] - 0.004, q[0] + 0.004, q[1] - 0.016 * e, q[1] + 0.016 * e, q[2] - 0.003, q[2] + 0.003)
        m.torno("TelaRoja", h + Z * 0.03 * e, [(0.114 * e, 0), (0.118 * e, 0.02 * e), (0.10 * e, 0.07 * e), (0.05 * e, 0.105 * e), (0, 0.115 * e)], 18)
        a, t = np.linspace(-1.15, 1.15, 11), np.linspace(0, 1, 6)                     # babero
        r, an = np.interp(t, (0, 0.3, 1), (0.085, 0.145, 0.178)) * e, np.interp(t, (0, 1), (1.0, 0.78))
        P = np.stack([c[0] + r[:, None] * np.cos(a * an[:, None]), c[1] + r[:, None] * np.sin(a * an[:, None]), c[2] + (0.535 - 0.24 * t[:, None] * np.cos(a * 0.6)[None]) * e], -1)
        m.tela("TelaRoja", P, np.stack(np.broadcast_arrays(a[None] * 0.15, t[:, None] * 0.25), -1), X)
    for y in (-0.76, 0.76):
        jarra(m, 0.15, y, 0.14, 0.04, 0.12, "Bambu", 4)
        mata(m, 0.15, y, 0.22, 0.10, 0.2, 9, 8)
    return m


def pila():
    """Pila de piedra con cano de bambu y cazo."""
    m = Modelo(62)
    k = m.rng
    m.rocas("Piedra", [(0, 0, 0.18)], np.eye(3), (0.42, 0.50, 0.34), 3.2, 0.07)
    m.torno("Piedra", (0, 0, 0.47), [(0.36, 0.0), (0.36, 0.06), (0.29, 0.07), (0.27, 0.0)], 24)
    m.torno("Laca", (0, 0, 0.505), [(0.28, 0), (0, 0)], 22)
    m.tubo("Bambu", (-0.55, 0, -0.2), (-0.55, 0, 1.05), 0.045, 0.045, 12)
    m.tubo("Bambu", (-0.66, 0, 0.98), (-0.05, 0, 0.80), 0.028, 0.026, 12)
    m.tubo("Bambu", (-0.2, -0.45, 0.555), (0.05, 0.45, 0.555), 0.012, 0.012, 8)
    m.tubo("Bambu", (-0.12, -0.5, 0.575), (0.02, 0.18, 0.575), 0.009, 0.009, 8)
    m.torno("Bambu", (0.03, 0.22, 0.54), [(0, 0), (0.045, 0), (0.048, 0.07), (0.042, 0.07), (0.04, 0.01)], 14)
    a = np.linspace(0, 2 * math.pi, 10)[:-1] + k.normal(0, 0.15, 9)
    m.rocas("Piedra", np.stack([0.85 * np.cos(a), 0.9 * np.sin(a), 0 * a + 0.02], 1), np.eye(3), k.uniform(0.12, 0.24, (9, 1)) * (1, 1.1, 0.7), 2.6, 0.12)
    for x, y in ((-0.75, 0.55), (-0.7, -0.6)):
        mata(m, x, y, 0.0, 0.30, 0.5, 0, 26)
    return m


def tiestos():
    """Grada con macetas en flor y un bonsai."""
    m = Modelo(63)
    gradas = ((-0.24, 0.62), (0.0, 0.36), (0.24, 0.12))
    for x, h in gradas:
        m.caja("Tablon", x - 0.12, x + 0.12, -0.8, 0.8, h - 0.03, h)
        for y in (-0.68, 0.68):
            m.caja("Viga", x - 0.10, x + 0.10, y - 0.022, y + 0.022, -0.1, h - 0.03)
    col = ("Barro", "EsmalteAzul", "EsmalteVerde", "Barro", "Esmalte")
    for i, y in enumerate((-0.6, -0.2, 0.2, 0.6)):
        maceta(m, 0.24, y, 0.12, 0.10, 0.13, col[i], 0.20, 14)
    for i, y in enumerate((-0.5, 0.0, 0.5)):
        maceta(m, 0.0, y, 0.36, 0.12, 0.15, col[i + 1], 0.28, 0 if i == 1 else 22)
    bonsai(m, -0.24, -0.4, 0.62)
    maceta(m, -0.24, 0.4, 0.62, 0.12, 0.15, "Barro", 0.34, 26)
    return m


def cestas():
    m = Modelo(64)
    for x, y, r, f in ((0, -0.5, 0.27, "Caqui"), (0.1, 0.05, 0.25, "Manzana"), (-0.02, 0.58, 0.26, "Col"), (-0.42, -0.2, 0.24, "Col")):
        cesta(m, x, y, 0, r, 0.2, f)
    m.caja("Madera", -0.62, -0.2, 0.15, 0.85, 0, 0.05)
    rabanos(m, -0.42, 0.5, 0.05, 8)
    return m


def tablon():
    """Tablon de anuncios con tejadillo (kosatsu)."""
    m = Modelo(65)
    for y in (-0.95, 0.95):
        m.caja("Viga", -0.05, 0.05, y - 0.05, y + 0.05, -0.5, 2.15)
        m.palo("Viga", (-0.5, y, -0.1), (-0.02, y, 1.0), 0.05, 0.06, Y)
    for i in range(5):
        m.caja("Tablon", -0.02, 0.01, -0.92, 0.92, 0.85 + 0.2 * i, 1.045 + 0.2 * i)
    m.dos_aguas(2.08, 0.42, 1.25, 0.30, 0.03, 1.0, "Madera", 0.03, grueso=0.07, cabio=0.4, ancho=0.2, paso=0.18)
    for y, z, an, al, t in ((-0.62, 1.78, 0.40, 0.80, "御祭"), (-0.10, 1.75, 0.46, 0.46, "桜"), (0.40, 1.80, 0.32, 0.64, "花火"), (0.74, 1.6, 0.22, 0.44, "寿司"), (-0.10, 1.22, 0.34, 0.34, "湯")):
        m.rotulo("RotuloPapel", (0.012, y, z), an, al, t, derecha(X), X)
    return m


def barca():
    """Barca de madera de fondo plano, con pertiga y farolillo. La linea de agua es Z = 0."""
    m = Modelo(66)
    L, n = 5.2, 22
    t = np.linspace(0, 1, n)
    x = (t - 0.5) * L
    med = 0.62 * np.interp(t, (0, 0.12, 0.45, 0.85, 1), (0.60, 0.82, 1.0, 0.72, 0.24))
    fo = -0.16 + 0.88 * np.maximum(t - 0.72, 0) ** 1.6 + 0.7 * np.maximum(0.14 - t, 0)
    bo = 0.30 + 1.1 * np.maximum(t - 0.6, 0) ** 1.8 + 0.4 * np.maximum(0.15 - t, 0)
    for s in (-1, 1):
        a, b = np.stack([x, s * med * 0.78, fo], 1), np.stack([x, s * med, bo], 1)
        for p, q in ((0.0, 0.5), (0.48, 1.0)):                    # dos tablas por banda
            A, B = a + (b - a) * p, a + (b - a) * q
            for d, f in ((0.0, s), (-0.03, -s)):
                m.lamina("Tablon", np.stack([A, B], 1) + (0, s * (d + 0.006 * (p > 0)), 0), np.stack(np.broadcast_arrays(np.array((p, q))[None] * 0.5, x[:, None]), -1), (0, f, 0))
        m.barrido("Viga", b + Z * 0.01, 0.06, 0.045)
    for d, f in ((0.0, -1), (0.025, 1)):
        P = np.stack([np.stack([x, -med * 0.79, fo + d], 1), np.stack([x, med * 0.79, fo + d], 1)], 1)
        m.lamina("Tablon", P, np.stack(np.broadcast_arrays(np.array((-0.5, 0.5))[None], x[:, None]), -1), (0, 0, f))
    for i, g in ((0, -1), (n - 1, 1)):
        for d, f in ((0.0, g), (-0.03 * g, -g)):
            m.cara("Tablon", [(x[i] + d, -med[i] * 0.78, fo[i]), (x[i] + d, med[i] * 0.78, fo[i]), (x[i] + d, med[i], bo[i]), (x[i] + d, -med[i], bo[i])], (f, 0, 0))
    for q in (0.2, 0.5, 0.74):
        j = int(q * (n - 1))
        m.caja("Madera", x[j] - 0.14, x[j] + 0.14, -med[j] * 0.95, med[j] * 0.95, bo[j] - 0.12, bo[j] - 0.08)
    m.tubo("Bambu", (-2.3, 0.35, 0.42), (2.5, -0.25, 0.66), 0.022, 0.018, 9)
    cesta(m, -0.6, 0, -0.12, 0.22, 0.18)
    m.tubo("Bambu", (2.42, 0, 0.4), (2.42, 0, 1.75), 0.014, 0.014, 8)
    m.tubo("Bambu", (2.45, 0, 1.73), (2.02, 0, 1.77), 0.011, 0.011, 8)
    farolillo(m, 2.1, 0, 1.75, 0.14, 0.36, "川", "FarolRojo")
    return m


def fardos():
    m = Modelo(67)
    for s in (-1, 1):
        m.caja("Viga", -0.04 + s * 0.2, 0.04 + s * 0.2, -0.85, 0.85, 0.0, 0.07)
    for i, n in enumerate((4, 3, 2)):
        for j in range(n):
            fardo(m, (0, (j - (n - 1) / 2) * 0.42, 0.27 + 0.36 * i), (1, m.rng.normal(0, 0.03), 0), 0.21, 0.72)
    return m


def cubos():
    """Cuba de agua contra incendios con su piramide de cubos, tipica de las calles antiguas."""
    m = Modelo(68)
    m.caja("Viga", -0.36, 0.36, -0.42, 0.42, 0.0, 0.08)
    cubo(m, 0, 0, 0.08, 0.34, 0.62, False)
    m.caja("Viga", 0.35, 0.37, -0.2, 0.2, 0.20, 0.62)
    m.rotulo("Rotulo", (0.37, 0, 0.59), 0.36, 0.36, "火", derecha(X), X)
    for a in np.arange(-0.3, 0.31, 0.15):
        m.caja("Madera", a - 0.07, a + 0.07, -0.42, 0.42, 0.70, 0.725)
    for i, n in enumerate((3, 2, 1)):
        for j in range(n):
            cubo(m, 0, (j - (n - 1) / 2) * 0.27, 0.725 + 0.215 * i, 0.12, 0.2, False)
    m.piezas("Madera", [(0, 0, 1.55)], np.stack([uno((1, 0, -0.25)), Y, uno((0.25, 0, 1))]), (0.34, 0.55, 0.015))
    for y in (-0.48, 0.48):
        m.caja("Viga", -0.3, -0.25, y - 0.025, y + 0.025, 0, 1.6)
        m.caja("Viga", 0.25, 0.30, y - 0.025, y + 0.025, 0, 1.46)
    return m


def deseos():
    """Panel de tablillas de madera con deseos (ema), de los santuarios."""
    m = Modelo(69)
    k = m.rng
    for y in (-1.3, 0, 1.3):
        m.caja("Bermellon", -0.06, 0.06, y - 0.06, y + 0.06, -0.5, 2.1)
    for z in (0.75, 1.2, 1.65):
        m.caja("Bermellon", -0.03, 0.03, -1.4, 1.4, z + 0.12, z + 0.18)
        for s in (-1, 1):
            for y in np.arange(-1.2, 1.21, 0.115):
                for c in range(int(k.integers(1, 4))):
                    e = uno((s, k.normal(0, 0.12), k.normal(0.1, 0.05)))
                    l = uno(np.cross(Z, e))
                    p = np.array((s * (0.05 + 0.022 * c), y + k.normal(0, 0.02), z + 0.02 + k.normal(0, 0.02)))
                    m.piezas("MaderaClara", [p], np.stack([e, l, np.cross(e, l)]), (0.004, 0.065, 0.045), 0.002)
                    m.tubo("TelaRoja", p + Z * 0.045, (s * 0.03, p[1], z + 0.15), 0.003, 0.003, 4, False)
    m.dos_aguas(2.02, 0.55, 1.65, 0.38, 0.04, 1.35, "Madera", 0.05, grueso=0.08, cabio=0.4, ancho=0.22, paso=0.2)
    return m


def aperos():
    """Escalera, escoba, rastrillo y sombrero apoyados en la pared (la pared, en x = -0.3)."""
    m = Modelo(70)
    for y in (-0.55, -0.15):
        m.tubo("Bambu", (0.25, y, 0), (-0.26, y, 2.5), 0.026, 0.022, 10)
    for q in np.linspace(0.12, 0.92, 8):
        p = np.array((0.25 - 0.51 * q, -0.35, 2.5 * q))
        m.tubo("Bambu", p - Y * 0.24, p + Y * 0.24, 0.016, 0.016, 8)
    a, b = np.array((0.12, 0.25, 0.42)), np.array((-0.26, 0.2, 1.62))
    m.tubo("Bambu", a, b, 0.014, 0.012, 8)
    for _ in range(60):
        d = uno(uno(a - b) + m.rng.normal(0, 0.09, 3))
        m.tubo("Paja", a, a + d * m.rng.uniform(0.36, 0.43), 0.004, 0.002, 4, False)
    m.torno("Cuerda", a, [(0.02, -0.03), (0.032, 0), (0.02, 0.05)], 10, uno(b - a))
    a, b = np.array((0.15, 0.55, 0.05)), np.array((-0.26, 0.6, 1.75))
    m.tubo("Madera", a, b, 0.016, 0.014, 8)
    m.caja("Madera", a[0] - 0.02, a[0] + 0.02, 0.33, 0.77, 0.03, 0.07)
    for y in np.arange(0.35, 0.78, 0.055):
        m.tubo("Bambu", (a[0], y, 0.05), (a[0] + 0.07, y, 0.0), 0.006, 0.004, 5)
    m.torno("Paja", (-0.22, 0.95, 1.35), [(0.24, 0.0), (0.16, 0.06), (0.07, 0.13), (0, 0.16)], 22, uno((1, 0, 0.25)))
    return m


def nenufar():
    """Corro de nenufares: hojas redondas con su corte y alguna flor. La superficie es Z = 0."""
    m = Modelo(71)
    k, P, n = m.rng, [], 20
    while len(P) < 22:
        p = np.append(k.normal(0, 0.85, 2), k.uniform(0.14, 0.30))
        if all(math.dist(p[:2], q[:2]) > 0.88 * (p[2] + q[2]) for q in P):
            P.append(p)
    T = [(0, i + 1, i + 2) for i in range(n - 1)]
    for i in range(n - 1):
        T += [(i + 1, i + 1 + n, i + 2 + n), (i + 1, i + 2 + n, i + 2)]
    for x, y, r in P:
        a = np.linspace(0.16, 2 * math.pi - 0.16, n) + k.uniform(0, 6.3)
        V = np.vstack([[(x, y, 0.010)], np.stack([x + r * 0.6 * np.cos(a), y + r * 0.6 * np.sin(a), np.full(n, 0.010)], 1),
                       np.stack([x + r * np.cos(a), y + r * np.sin(a), 0.014 + 0.012 * np.abs(np.sin(a * 2.5 + x * 9))], 1)])
        m.mete("Hoja", V, V[:, :2], list(T), np.tile(Z, (len(V), 1)))
    s, w = np.array((0, 0.45, 1.0)), np.array((0.008, 0.024, 0.003))
    for x, y, r in P[:3]:
        o = np.array((x + r * 0.5, y, 0.035))
        for c, (nn, rr, ab) in enumerate(((9, 0.10, 0.45), (8, 0.085, 0.95), (6, 0.06, 1.7))):
            for i in range(nn):
                q = 2 * math.pi * (i + 0.5 * c) / nn
                d, l = uno((math.cos(q), math.sin(q), ab)), np.array((-math.sin(q), math.cos(q), 0))
                A = o + d * (s * rr)[:, None]
                S = np.stack([A - l * w[:, None] + Z * 0.006, A, A + l * w[:, None] + Z * 0.006], 1)
                m.tela("TelaRosa" if c < 2 else "TelaClara", S, np.zeros((3, 3, 2)), uno(Z - d * (1, 1, 0)), grueso=0.0005)
        m.torno("Oro", o + Z * 0.015, [(0, 0), (0.016, 0.01), (0.012, 0.03), (0, 0.035)], 10)
    return m


def todos(solo=None):
    modelos = {
        "Sombrilla": sombrilla, "Barriles": barriles, "Tinajas": tinajas, "Lena": lena, "Carro": carro, "Pozo": pozo, "Colada": colada, "Carpas": carpas,
        "Bandera1": lambda: bandera("NorenRojo", "桜祭"), "Bandera2": lambda: bandera("NorenAzul", "御茶処"), "Bandera3": lambda: bandera("NorenClaro", "寿司処"),
        "Bandera4": lambda: bandera("NorenVerde", "菓子処"),
        "Guirnalda": lambda: guirnalda(9.3), "GuirnaldaChica": lambda: guirnalda(5.5), "Jizo": jizo, "Pila": pila, "Tiestos": tiestos, "Cestas": cestas, "Tablon": tablon,
        "Barca": barca, "Fardos": fardos, "Cubos": cubos, "Deseos": deseos, "Aperos": aperos, "Nenufar": nenufar,
    }
    return {n: f().datos() for n, f in modelos.items() if not solo or n in solo}


# --- Dibujos -------------------------------------------------------------------------------------------------------
def dibujos(carpeta):
    """Letras a pincel (blanco = tinta) y carpa de tela. Se guardan en el proyecto: los demas PC no necesitan la letra de Windows."""
    import cv2
    from PIL import Image, ImageDraw, ImageFont
    rng = np.random.default_rng(5)
    L = 512
    fuente = ImageFont.truetype("C:/Windows/Fonts/YuGothB.ttc", int(L * 0.74))
    im = np.zeros((4 * L, 8 * L), np.float32)
    yy, xx = np.mgrid[0:L, 0:L].astype(np.float32)
    ruido = lambda s: cv2.resize(rng.normal(0, 1, (s, s)).astype(np.float32), (L, L), interpolation=cv2.INTER_CUBIC)  # noqa: E731
    for i, l in enumerate(LETRAS):
        c = Image.new("L", (L, L), 0)
        ImageDraw.Draw(c).text((L / 2, L / 2), l, font=fuente, fill=255, anchor="mm")
        a = np.asarray(c, np.float32) / 255
        # A pincel: trazo mas gordo y desigual, bordes movidos y algo de brocha seca
        a = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        n1, n2, n3 = ruido(7), ruido(7), ruido(40)
        a = cv2.remap(a, xx + n1 * 7 + (yy - L / 2) * 0.05, yy + n2 * 7 + (xx - L / 2) * 0.07, cv2.INTER_LINEAR)
        a = np.clip((cv2.GaussianBlur(a, (0, 0), 5) - 0.47 + 0.07 * n3 + 0.05 * n1) * 9 + 0.5, 0, 1)
        seca = cv2.resize(rng.random((L // 3, 24)).astype(np.float32), (L, L), interpolation=cv2.INTER_LINEAR)
        a *= np.clip(1.25 - 2.7 * np.maximum(seca - 0.72, 0) * (n2 > 0.4), 0, 1)
        im[i // 8 * L:(i // 8 + 1) * L, i % 8 * L:(i % 8 + 1) * L] = a
    os.makedirs(carpeta, exist_ok=True)
    cv2.imwrite(os.path.join(carpeta, "T_PagodaLetras.png"), (cv2.resize(im, (2048, 1024), interpolation=cv2.INTER_AREA) * 255).astype(np.uint8))
    # Carpa: x = de la boca a la cola, y = del lomo a la panza. Verde = tela tenida (0 blanco), rojo = negro del ojo, azul = dorado
    W, H = 1024, 512
    t = np.zeros((H, W, 3), np.float32)
    v, u = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = u / W, v / H
    fila = np.floor(u * 22)
    arco = np.hypot((u * 22 - fila - 0.05) * 0.95, (v * 11 + 0.5 * (fila % 2)) % 1.0 - 0.5)
    escama = np.where((u > 0.21) & (u < 0.80), np.clip(1 - np.abs(arco - 0.52) * 14, 0, 1), 0)
    t[..., 1] = np.clip((0.86 - v + 0.05 * np.sin(u * 20)) * 14, 0, 1) * (1 - 0.75 * escama)
    t[..., 1] = np.where(u > 0.83, np.where(np.sin(v * 60) > 0.2, 1.0, 0.15), t[..., 1])
    ojo = np.hypot((u - 0.095) * 2, v - 0.40)
    t[..., 1][(np.abs(u - 0.195 - 0.03 * np.cos((v - 0.4) * 5)) < 0.010) | (u < 0.025) | (ojo < 0.115)] = 0
    t[..., 2][ojo < 0.085] = 1
    t[..., 0][ojo < 0.055] = 1
    aleta = (np.hypot((u - 0.33) * 1.5, (v - 0.72) * 1.2) < 0.12) & (np.sin(np.arctan2(v - 0.72, u - 0.25) * 22) > 0)
    t[..., 1][aleta] = 0
    t[..., 2][aleta] = 1
    cv2.imwrite(os.path.join(carpeta, "T_PagodaCarpa.png"), (cv2.GaussianBlur(t, (0, 0), 1.0)[..., ::-1] * 255).astype(np.uint8))


if __name__ == "__main__":
    dibujos(sys.argv[1])
