"""Plano de la Ciudad de la pagoda (E1): un pueblo dentro de un bosque de cerezos gigantes.

Los caminos del bosque mandan: entran curvos desde fuera, se juntan en la plaza y las casas se ponen a su vera.
  - centro (hasta unos 190 m): losas de piedra, casas pegadas, farolillos, plaza, torii y escalinata a la colina de la pagoda;
  - alrededor: caminos de tierra, casas cada vez mas sueltas y pequenas, con huerto y valla;
  - bosque: llena todo el claro (1380 m) y se mezcla con el que ya habia. Las copas quedan por encima de los tejados.
La calle principal apunta a las cumbres nevadas del norte. El relieve, el rio y el estanque son de Tools/pagoda_terreno.py.
  - al final, la vida (detalles): tiendas y casas abiertas, con luz, y objetos por todas partes. Va con su propio azar, asi que
    anadir cosas no mueve ni calles ni arboles.
Salidas en SourceAssets/GranContinente/generado/ciudades/: pagoda.json (copias, luces, agua), T_PagodaSuelo.png (R losas,
G tierra, B petalos caidos), que usa el material del terreno; T_PagodaCopas.png y T_PagodaTejados.png (alturas, para que los
petalos caigan solo bajo los arboles y nunca dentro de las casas); y Content/DatosJuego/suelo_pagoda.bin (donde no crece cesped).
Necesita las medidas de los modelos (python Scripts/Python/pagoda_modelos.py --guardar).
Uso: python Tools/ciudad_pagoda_plano.py
"""

import json
import math
import os
import struct
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "Tools"))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))     # al final: alli hay otro agua_mapa.py, el del editor
import agua_mapa as A  # noqa: E402
import parametros as PR  # noqa: E402
from pagoda_modelos import ABIERTAS, CASAS, ESCALERA, vanos  # noqa: E402
from pagoda_terreno import curva, suave  # noqa: E402

SAL = os.path.join(A.GEN, "ciudades")
VISTA = os.path.join(RAIZ, "Saved", "Historia", "pagoda")
R_CLARO = 1380.0         # m: hasta aqui no hay arboles del mapa (arboles_mapa.py)
MEDIO = 720.0            # media caja de la mascara del suelo (m)
MASC = 4096
K = MASC / (2 * MEDIO)   # px por metro
rng = np.random.default_rng(21)

# Caminos: (puntos, ancho, radio hasta el que es de losas, casas a los lados hasta este radio)
CAMINOS = {
    "norte": ([(0, 0), (30, -52), (60, -104), (95, -165), (122, -214), (148, -300), (112, -410), (165, -540), (120, -700), (190, -900)], 8.5, 205, 560),
    "sur": ([(0, 0), (-30, 52), (-60, 104), (-98, 170), (-130, 226), (-160, 290), (-218, 372), (-236, 480), (-330, 600), (-360, 800), (-470, 960)], 8.5, 175, 600),
    "oeste": ([(0, 0), (-62, -24), (-140, -44), (-240, -26), (-335, -72), (-450, -58), (-590, -132), (-760, -110), (-960, -220)], 7.0, 150, 560),
    "pagoda": ([(0, 0), (40, 2), (84, 6)], 9.0, 205, 84),
    "calleja1": ([(-118, -38), (-100, -96), (-48, -136), (14, -128), (66, -114)], 4.6, 200, 200),
    "calleja2": ([(-62, 108), (-4, 92), (46, 78), (74, 44), (76, 8)], 4.6, 200, 200),
    "rio": ([(-82, 140), (-10, 148), (62, 138), (150, 172), (240, 158), (330, 152), (430, 150), (555, 88), (690, -28), (860, -95), (1010, -260), (1200, -330)], 4.5, 90, 560),
    "noroeste": ([(-235, -27), (-262, -125), (-205, -232), (-95, -272), (20, -262), (118, -208)], 4.5, 0, 560),
    "noreste": ([(95, -165), (190, -172), (305, -158), (402, -72), (410, 50), (430, 150)], 4.2, 0, 560),
    "sureste": ([(-125, 218), (-30, 262), (92, 272), (225, 292), (345, 372), (470, 412), (640, 520), (800, 560)], 4.5, 0, 600),
    "suroeste": ([(-190, 335), (-285, 292), (-392, 258), (-492, 190), (-520, 100), (-470, 20), (-400, 12), (-335, -72)], 4.2, 0, 560),
    "puentecillo": ([(330, 152), (318, 190), (300, 228), (262, 292)], 3.2, 0, 0),
    "ermita": ([(148, -300), (240, -330), (322, -392), (395, -410), (452, -470)], 3.0, 0, 0),
    "bosque1": ([(112, -410), (-20, -430), (-150, -390), (-290, -430), (-450, -380), (-640, -440)], 2.8, 0, 480),
    "bosque2": ([(-236, 480), (-100, 470), (40, 420), (150, 440), (345, 372)], 2.8, 0, 480),
}
CENTRO = {"Machiya1": 3, "Machiya2": 3, "Machiya3": 3, "Machiya4": 3, "Machiya5": 2}
ENTORNO = {"Machiya1": 2, "Machiya3": 2, "Machiya4": 1.5, "Casita1": 2, "Casita2": 2, "Casita3": 1, "Almacen": 0.7}
AFUERAS = {"Casita1": 3, "Casita2": 2.5, "Casita3": 3, "Machiya3": 0.5, "Almacen": 0.6}
GRANDES = ["Cerezo1", "Cerezo2", "Cerezo3", "Cerezo4"]


def elegir(tabla):
    n = list(tabla)
    p = np.array([tabla[k] for k in n], float)
    return n[rng.choice(len(n), p=p / p.sum())]


class Pueblo:
    def __init__(self, medidas, alt, t):
        self.med, self.alt, self.t = medidas, alt, t
        self.cx, self.cy = t["centro_m"]
        self.copias = {}
        self.ocupado = np.zeros((MASC, MASC), np.uint8)          # edificios y objetos
        self.camino = np.zeros((MASC, MASC), np.uint8)
        self.losa, self.tierra = np.zeros((MASC, MASC), np.float32), np.zeros((MASC, MASC), np.float32)
        v, u = np.mgrid[0:MASC, 0:MASC].astype(np.float32)
        self.X, self.Y = (u + 0.5) / K - MEDIO, (v + 0.5) / K - MEDIO
        self.rio = np.array(t["rio"])
        e = t["estanque"]
        agua = np.zeros((MASC, MASC), np.uint8)
        cv2.polylines(agua, [self.px(self.rio[:, :2])], False, 1, int(13 * K))
        cv2.ellipse(agua, tuple(int(q) for q in self.px(np.array([[e["x"], e["y"]]]))[0]), (int(e["rx"] * 1.12 * K), int(e["ry"] * 1.12 * K)), 0, 0, 360, 1, -1)
        self.agua = agua

    def px(self, p):
        return np.round((np.asarray(p, float)[:, :2] + MEDIO) * K).astype(np.int32)

    def z(self, x, y):
        u, v = (self.cx + x) / PR.ESPACIADO_M, (self.cy + y) / PR.ESPACIADO_M
        i, j = int(u), int(v)
        a, b, h = u - i, v - j, self.alt
        return float(h[j, i] * (1 - a) * (1 - b) + h[j, i + 1] * a * (1 - b) + h[j + 1, i] * (1 - a) * b + h[j + 1, i + 1] * a * b)

    def caja(self, nombre, x, y, giro, esc=1.0, margen=0.0):
        m = self.med[nombre]
        a = math.radians(giro)
        x0, y0, x1, y1 = m["min"][0] * esc - margen, m["min"][1] * esc - margen, m["max"][0] * esc + margen, m["max"][1] * esc + margen
        return np.array([(x + p * math.cos(a) - q * math.sin(a), y + p * math.sin(a) + q * math.cos(a)) for p, q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])

    def libre(self, p, *mapas):
        q = self.px(p)
        a, b = q.min(0), q.max(0) + 1
        if (a < 0).any() or (b >= MASC).any():
            return False
        t = np.zeros((b[1] - a[1], b[0] - a[0]), np.uint8)
        cv2.fillConvexPoly(t, q - a, 1)
        return not any((m[a[1]:b[1], a[0]:b[0]] & t).any() for m in (mapas or (self.ocupado, self.camino, self.agua)))

    def ocupar(self, p):
        cv2.fillConvexPoly(self.ocupado, self.px(p), 1)

    def poner(self, nombre, x, y, giro=0.0, esc=1.0, z=None, hundir=0.0):
        z = self.z(x, y) if z is None else z
        self.copias.setdefault(nombre, []).append([round(float(v), 3) for v in (x, y, z - hundir, giro % 360, esc)])

    def edificio(self, nombre, x, y, giro, margen=0.4, desnivel=2.0, comprobar=True, esc=1.0):
        p = self.caja(nombre, x, y, giro, esc, margen)
        if comprobar and not self.libre(p):
            return False
        q = np.vstack([p, p.mean(0)[None], (p + np.roll(p, 1, 0)) / 2])
        h = [self.z(*s) for s in q]
        if comprobar and max(h) - min(h) > desnivel:
            return False
        self.poner(nombre, x, y, giro, esc, max(h) - 0.22)        # el zocalo tapa el lado bajo
        self.ocupar(p)
        return True

    def pequeno(self, nombre, x, y, giro=0.0, esc=1.0, radio=0.5, hundir=0.0, camino=False):
        p = np.array([(x - radio, y - radio), (x + radio, y - radio), (x + radio, y + radio), (x - radio, y + radio)])
        if not self.libre(p, *((self.ocupado, self.agua) if camino else (self.ocupado, self.camino, self.agua))):
            return False
        self.poner(nombre, x, y, giro, esc, None, hundir)
        self.ocupar(p)
        return True


def ruido(m, octava=3):
    r = np.zeros((MASC, MASC), np.float32)
    for k in range(octava):
        n = max(2, int(2 * MEDIO / m * 2 ** k)) + 1
        r += cv2.resize(rng.random((n, n)).astype(np.float32) - 0.5, (MASC, MASC), interpolation=cv2.INTER_CUBIC) * 2 / 2 ** k
    return r / (2 - 2 ** (1 - octava))


def trazar_caminos(c):
    """Curvas suaves con ondas (mas cuanto mas lejos del centro) y la mascara de losas y tierra."""
    lineas = {}
    r = np.hypot(c.X, c.Y)
    mancha = ruido(26.0)
    for nombre, (pts, ancho, r_losa, _) in CAMINOS.items():
        p = curva(pts, 2.0)
        t = np.gradient(p, axis=0)
        t /= np.hypot(*t.T)[:, None]
        s = np.arange(len(p)) * 2.0
        f = rng.uniform(0, 6, 3)
        onda = np.sin(s / 17 + f[0]) * 0.5 + np.sin(s / 41 + f[1])
        extremos = np.minimum(s, s[-1] - s)
        amp = 3.2 * suave(170, 420, np.hypot(*p.T)) * suave(0, 40, extremos)
        p = p + np.stack([-t[:, 1], t[:, 0]], 1) * (onda * amp)[:, None]
        lineas[nombre] = p
        dentro = p[np.abs(p).max(1) < MEDIO + 30]
        linea = np.full((MASC, MASC), 255, np.uint8)
        cv2.polylines(linea, [c.px(dentro)], False, 0, 1)
        d = cv2.distanceTransform(linea, cv2.DIST_L2, 5) / K
        medio = ancho / 2
        w = 1 - suave(medio - 0.35, medio + 0.45, d + 0.55 * mancha * suave(120, 330, r))
        if r_losa:
            q = 1 - suave(r_losa - 28, r_losa + 22, r + 22 * mancha)
            c.losa = np.maximum(c.losa, w * q)
        c.tierra = np.maximum(c.tierra, w)
        c.camino |= (d < medio + 0.5).astype(np.uint8)
    # Plaza, rellano de la pagoda y paseo del estanque
    x, y, radio, _ = c.t["plaza"]
    ang = np.arctan2(c.Y - y, c.X - x)
    plaza = 1 - suave(radio - 7.6, radio - 6.6, np.hypot(c.X - x, c.Y - y) + 1.5 * np.sin(3 * ang + 1))
    hx, hy, hr, _ = c.t["colina"]
    alto = 1 - suave(hr - 13.0, hr - 11.5, np.hypot(c.X - hx, c.Y - hy) + 1.5 * mancha)
    c.losa = np.maximum(c.losa, np.maximum(plaza, alto))
    c.camino |= (plaza > 0.5).astype(np.uint8)
    e = c.t["estanque"]
    a = np.hypot((c.X - e["x"]) / (e["rx"] + 13), (c.Y - e["y"]) / (e["ry"] + 13))
    paseo = 1 - suave(0.022, 0.034, np.abs(a - 1.0) + 0.004 * mancha)
    c.tierra = np.maximum(c.tierra, paseo)
    c.camino |= (paseo > 0.3).astype(np.uint8)
    return lineas


def santuario(c):
    """Escalinata, torii, gran pagoda y templo en la colina."""
    hx, hy, hr, hz = c.t["colina"]
    largo, sube = ESCALERA
    x0 = hx - hr - largo + 2.0
    c.poner("Escalera", x0, hy - 4, 0, 1.0, hz - sube)
    c.ocupar(np.array([(x0 - 2, hy - 10), (hx - hr + 8, hy - 10), (hx - hr + 8, hy + 2), (x0 - 2, hy + 2)]))
    c.poner("Torii", x0 - 5, hy - 4, 0, 1.0)
    c.poner("ToriiChico", hx - hr + 10, hy - 4, 0, 1.25, hz)
    c.edificio("Pagoda5", hx + 2, hy - 29, 180, 1.0, comprobar=False, esc=1.3)      # 64 m: muy por encima de los cerezos
    c.edificio("Templo", hx + 22, hy + 14, 180, 1.0, comprobar=False)
    c.edificio("Almacen", hx - 4, hy + 43, -90, comprobar=False)
    for k in range(6):
        for s in (-1, 1):
            c.pequeno("FarolPiedra", hx - hr + 15 + 7 * k, hy - 4 + s * 4.5, 0, 1.1, camino=True)
    for k in range(8):
        for s in (-1, 1):
            x = x0 + 4 + largo * k / 8
            c.poner("FarolPiedra", x, hy - 4 + s * 6.6, 0, 1.0, c.z(x, hy - 4 + s * 6.6), 0.1)
    # La plaza: un cerezo enorme con su banco de piedra, puestos y farolillos
    c.poner("Cerezo2", -19, -17, 40, 1.12, None, 0.1)
    c.ocupar(np.array([(-23, -21), (-15, -21), (-15, -13), (-23, -13)]))
    for k in range(8):
        a = math.radians(45 * k + 20)
        c.poner("SM_bench_01", -19 + 4.6 * math.cos(a), -17 + 4.6 * math.sin(a), 45 * k + 110)
    for k, a in enumerate((62, 78, 94, 148, 164, 196, 246, 262)):      # puestos del mercado, mirando a la plaza
        q = math.radians(a)
        n = "Puesto%d" % (k % 2 + 1)
        x, y = 31.5 * math.cos(q), 31.5 * math.sin(q)
        if c.libre(c.caja(n, x, y, a + 180, 1.0, 0.3), c.ocupado):
            c.poner(n, x, y, a + 180)
            c.ocupar(c.caja(n, x, y, a + 180, 1.0, 0.3))
    for k in range(12):
        q = math.radians(30 * k + 15)
        c.pequeno("Farola" if k % 2 else "FarolPiedra", 36.5 * math.cos(q), 36.5 * math.sin(q), 30 * k + 15, 1.0, 0.3, 0.05, camino=True)


def puentes(c, lineas):
    """Un puente donde cada camino cruza el rio."""
    for camino, nombre in (("sur", "Puente"), ("puentecillo", "PuenteChico")):
        p = lineas[camino]
        d = np.hypot(p[:, None, 0] - c.rio[None, :, 0], p[:, None, 1] - c.rio[None, :, 1])
        i, j = np.unravel_index(np.argmin(d), d.shape)
        x, y = (p[i] + c.rio[j, :2]) / 2
        t = p[min(i + 4, len(p) - 1)] - p[max(i - 4, 0)]
        g = math.atan2(t[1], t[0])
        L = c.med[nombre]["max"][0] - 1.0
        z = max(c.z(x + s * L * math.cos(g), y + s * L * math.sin(g)) for s in (-1, 1))
        c.poner(nombre, x, y, math.degrees(g), 1.0, max(z, c.rio[j, 2] + 1.0))
        c.ocupar(c.caja(nombre, x, y, math.degrees(g), 1.0, 0.5))
        print("  %s en %.0f, %.0f: suelo %.1f, agua %.1f" % (nombre, x, y, z, c.rio[j, 2]))


def casas_de(c, p, ancho, r_max):
    """Casas a los dos lados de un camino: pegadas en el centro, sueltas hacia fuera."""
    t = np.gradient(p, axis=0)
    t /= np.hypot(*t.T)[:, None]
    L = (len(p) - 1) * 2.0
    total = 0
    for lado in (-1, 1):
        s = rng.uniform(6, 16)
        while s < L - 4:
            i = min(int(s / 2), len(p) - 1)
            r = math.hypot(*p[i])
            if r > r_max:
                s += 8.0
                continue
            tabla, hueco, atras = ((CENTRO, (0.5, 2.2), (0.0, 0.5)) if r < 190 else
                                   (ENTORNO, (4.0, 14.0), (0.6, 3.5)) if r < 330 else (AFUERAS, (16.0, 46.0), (2.0, 9.0)))
            nombre = elegir(tabla)
            m = c.med[nombre]
            an = m["max"][1] - m["min"][1]
            k = min(int((s + an / 2) / 2), len(p) - 1)
            n = np.array((-t[k, 1], t[k, 0])) * lado
            fuera = ancho / 2 + 0.9 + rng.uniform(*atras)
            q = p[k] + n * (fuera + m["max"][0])
            giro = math.degrees(math.atan2(-n[1], -n[0])) + (0 if r < 190 else rng.normal(0, 7))
            if c.edificio(nombre, q[0], q[1], giro, 0.15 if r < 190 else 0.8):
                total += 1
                adornar(c, nombre, q, giro, r)
                s += an + rng.uniform(*hueco)
                if r < 190 and rng.random() < 0.22:
                    s += rng.uniform(5, 8)                        # hueco para un cerezo entre las casas
            else:
                s += 3.0
    return total


def adornar(c, nombre, q, giro, r):
    """Tiestos y bancos junto a la fachada; en las afueras, valla, matas y lena."""
    a = math.radians(giro)
    m = c.med[nombre]
    en = lambda u, v: (q[0] + u * math.cos(a) - v * math.sin(a), q[1] + u * math.sin(a) + v * math.cos(a))  # noqa: E731
    hx, hy = m["max"][0], m["max"][1]
    if rng.random() < 0.6:
        obj = elegir({"SM_flower_box_01": 3, "SM_bench_01": 2, "SM_box_04": 1, "SM_bamboo_box_01": 0.6})
        x, y = en(hx - 0.5, rng.uniform(-0.7, 0.7) * hy)
        c.poner(obj, x, y, giro + 90, 0.8)
    if r > 230:
        for _ in range(int(rng.integers(3, 8))):                  # matas contra las paredes
            u, v = (rng.uniform(-hx, hx * 0.5), rng.choice((-1, 1)) * (hy + 0.3)) if rng.random() < 0.6 else (-hx - 0.2, rng.uniform(-hy, hy))
            c.pequeno(elegir({"SM_bush_01": 3, "SM_bush_flower_01": 2, "SM_tree_bush_01": 1}), *en(u, v), rng.uniform(0, 360), rng.uniform(0.6, 1.1), 0.3, 0.1)
        if rng.random() < 0.7:                                    # valla del huerto, por detras y por un lado
            g, la = -hx - rng.uniform(4, 8), rng.choice((-1, 1))
            for v in np.arange(-hy, hy, 4.0):
                x, y = en(g, v + 2)
                if c.libre(np.array([en(g - 0.3, v), en(g + 0.3, v), en(g + 0.3, v + 4), en(g - 0.3, v + 4)])):
                    c.poner("SM_wooden_fence_01", x, y, giro + 90, 1.0, None, 0.05)
            for u in np.arange(g, -hx + 4, 4.0):
                x, y = en(u + 2, la * (hy + 2))
                if c.libre(np.array([en(u, la * (hy + 1.7)), en(u + 4, la * (hy + 1.7)), en(u + 4, la * (hy + 2.3)), en(u, la * (hy + 2.3))])):
                    c.poner("SM_wooden_fence_01", x, y, giro, 1.0, None, 0.05)


def luces(c, lineas):
    """Farolas en las calles, farolillos en los caminos y faroles de piedra junto al rio y el bosque."""
    for nombre, (pts, ancho, r_losa, r_max) in CAMINOS.items():
        p = lineas[nombre]
        t = np.gradient(p, axis=0)
        t /= np.hypot(*t.T)[:, None]
        s, lado = 9.0, 1
        while s < (len(p) - 1) * 2.0:
            i = int(s / 2)
            r = math.hypot(*p[i])
            if r > 660:
                break
            if r < 47:                                             # la plaza tiene las suyas
                s += 3.0
                continue
            n = np.array((-t[i, 1], t[i, 0])) * lado
            q = p[i] + n * (ancho / 2 - 0.35 if r < 200 else ancho / 2 + 0.5)
            g = math.degrees(math.atan2(t[i, 1], t[i, 0]))
            obj = "FarolPiedra" if nombre in ("rio", "ermita", "puentecillo") or r > 420 else ("Farola" if rng.random() < 0.6 else "FarolCalle")
            c.pequeno(obj, q[0], q[1], g, 1.0, 0.25, 0.05, camino=True)
            if 50 < r < 200 and nombre != "pagoda" and rng.random() < 0.35:
                q = p[i] - n * (ancho / 2 - 0.3)
                c.pequeno("SM_flag_banner_01", q[0], q[1], g + 90, 0.75, 0.25, 0.05, camino=True)
            s += 15 if r < 200 else 24 if r < 420 else 42
            lado = -lado
    # Torii grandes en las calles y fila de torii pequenos en la senda de la ermita
    for nombre, s in (("norte", 58.0), ("sur", 262.0), ("oeste", 168.0)):
        p = lineas[nombre]
        i = int(s / 2)
        t = p[i + 2] - p[i - 2]
        c.poner("Torii", p[i][0], p[i][1], math.degrees(math.atan2(t[1], t[0])), 1.15)
        n = np.array((-t[1], t[0])) / np.hypot(*t) * 4.2
        for e in (-1, 1):
            c.ocupar(np.array([p[i] + n * e + w for w in ((-0.9, -0.9), (0.9, -0.9), (0.9, 0.9), (-0.9, 0.9))]))
    p = lineas["ermita"]
    for s in np.arange(60, 190, 4.2):
        i = int(s / 2)
        t = p[i + 2] - p[i - 2]
        z = c.z(*p[i])
        c.poner("ToriiChico", p[i][0], p[i][1], math.degrees(math.atan2(t[1], t[0])), 0.85, z)
    q = p[-1]
    g = math.degrees(math.atan2(*(p[-6] - p[-1])[::-1]))
    c.edificio("Almacen", q[0] - 9 * math.cos(math.radians(g)), q[1] - 9 * math.sin(math.radians(g)), g, comprobar=False)


def bosque(c, lineas):
    """Cerezos gigantes: separados en el centro, tupidos alrededor. Nunca en caminos, casas, rio ni plaza."""
    bloqueo = cv2.dilate(c.ocupado, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(3.0 * K) | 1,) * 2))
    bloqueo |= cv2.dilate(c.camino, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2.4 * K) | 1,) * 2))
    bloqueo |= cv2.dilate(c.agua, np.ones((int(2 * K) | 1,) * 2, np.uint8))
    for nombre, margen in (("Pagoda5", 11.0), ("Templo", 8.0), ("Posada", 5.0)):         # la copa no toca los edificios altos
        for x, y, z, g, e in c.copias.get(nombre, []):
            cv2.fillConvexPoly(bloqueo, c.px(c.caja(nombre, x, y, g, e, margen)), 1)
    # Vista abierta desde la plaza a la escalinata y la pagoda
    hx, hy, hr, _ = c.t["colina"]
    cv2.fillConvexPoly(bloqueo, c.px(np.array([(20, -24), (hx - hr + 10, hy - 48), (hx - hr + 10, hy + 18), (20, 22)])), 1)
    largos = [(p[(np.hypot(*p.T) > MEDIO - 20)], CAMINOS[n][1] / 2 + 1.6) for n, p in lineas.items()]
    largos.append((c.rio[np.hypot(c.rio[:, 0], c.rio[:, 1]) > MEDIO - 20, :2], 9.0))
    R = 1950.0
    celda = 6.0
    rej = {}
    puestos, n = [], 0
    cand = rng.uniform(-R, R, (420000, 2))
    rr = np.hypot(*cand.T)
    prob = np.where(rr < R_CLARO - 20, 1.0, 0.75 * (1 - suave(R_CLARO - 20, R, rr)) ** 1.5)
    cand = cand[(rr < R) & (rng.random(len(cand)) < prob)]
    n_claros = rng.random((60, 60)).astype(np.float32)
    for x, y in cand:
        r = math.hypot(x, y)
        claro = float(cv2.remap(n_claros, np.array([[(x + R) / 2 / R * 58]], np.float32), np.array([[(y + R) / 2 / R * 58]], np.float32), cv2.INTER_LINEAR)[0, 0])
        sep = 23.0 - 6.5 * float(suave(190, 480, r)) + 9.0 * (claro - 0.4) * float(suave(200, 420, r))   # abierto en el pueblo, con claros en el bosque
        i, j = int(x // celda), int(y // celda)
        k = int(sep // celda) + 1
        if any((x - a) ** 2 + (y - b) ** 2 < sep * sep for u in range(i - k, i + k + 1) for v in range(j - k, j + k + 1) for a, b in rej.get((u, v), ())):
            continue
        if max(abs(x), abs(y)) < MEDIO - 2:
            u, v = c.px(np.array([[x, y]]))[0]
            if bloqueo[v, u]:
                continue
        elif any(len(p) and np.min((p[:, 0] - x) ** 2 + (p[:, 1] - y) ** 2) < m * m for p, m in largos):
            continue
        h = [c.z(x + a, y + b) for a, b in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2))]
        if max(h) - min(h) > 2.6:                                  # ni en paredes
            continue
        rej.setdefault((i, j), []).append((x, y))
        esc = float(np.clip(rng.normal(1.0, 0.09), 0.84, 1.2)) * (1.0 - 0.35 * float(suave(R_CLARO, R, r)))
        c.poner(GRANDES[rng.choice(4, p=(0.3, 0.2, 0.27, 0.23))], x, y, rng.uniform(0, 360), esc, min(h), 0.05)
        puestos.append((x, y))
        n += 1
    # Sotobosque: cerezos jovenes, matas y helechos en grupos, mas junto a los troncos
    matas = jovenes = 0
    puestos = np.array(puestos)
    for x, y in puestos[rng.random(len(puestos)) < 0.6]:
        r = math.hypot(x, y)
        for _ in range(int(rng.integers(1, 5 if r < 700 else 3))):
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(1.6, 6.5)
            u, v = x + d * math.cos(a), y + d * math.sin(a)
            joven = rng.random() < 0.10 and d > 5
            nombre = "CerezoJoven" if joven else elegir({"SM_bush_01": 4, "SM_bush_flower_01": 2, "SM_bush_flower_02": 1, "SM_tree_bush_01": 1.5})
            esc = rng.uniform(0.7, 1.15) if joven else rng.uniform(0.7, 1.5)
            if max(abs(u), abs(v)) < MEDIO - 4:
                if not c.pequeno(nombre, u, v, rng.uniform(0, 360), esc, 0.9 if joven else 0.6, 0.1):
                    continue
            elif any(len(p) and np.min((p[:, 0] - u) ** 2 + (p[:, 1] - v) ** 2) < (m + 1) ** 2 for p, m in largos):
                continue
            else:
                c.poner(nombre, u, v, rng.uniform(0, 360), esc, None, 0.1)
            jovenes, matas = jovenes + joven, matas + (not joven)
    # Rocas en las orillas del rio y del estanque
    rocas = 0
    for x, y, w in c.rio[::2]:
        for _ in range(2):
            a, d = rng.uniform(0, 2 * math.pi), abs(rng.normal(6.2, 1.5))
            u, v = x + d * math.cos(a), y + d * math.sin(a)
            dr = np.hypot(c.rio[:, 0] - u, c.rio[:, 1] - v).min()
            if 4.2 < dr < 9 and (max(abs(u), abs(v)) > MEDIO - 3 or c.libre(np.array([(u - .5, v - .5), (u + .5, v - .5), (u + .5, v + .5), (u - .5, v + .5)]), c.ocupado, c.camino)):
                c.poner("ROCA%d" % rng.integers(6), u, v, rng.uniform(0, 360), float(np.clip(np.exp(rng.normal(0.0, 0.45)), 0.4, 2.4)), None, 0.15)
                rocas += 1
    e = c.t["estanque"]
    for a in np.arange(0, 2 * math.pi, 0.055):
        f = 1.0 + rng.normal(0.02, 0.04)
        x, y = e["x"] + e["rx"] * f * math.cos(a), e["y"] + e["ry"] * f * math.sin(a)
        if np.hypot(c.rio[:, 0] - x, c.rio[:, 1] - y).min() > 7 and rng.random() < 0.75:
            c.poner("ROCA%d" % rng.integers(6), x, y, rng.uniform(0, 360), rng.uniform(0.5, 1.7), None, 0.15)
            rocas += 1
    return n, jovenes, matas, rocas, puestos


def detalles(c, lineas, troncos):
    """Llena de vida el pueblo ya trazado. Devuelve las luces de las casas abiertas: (x, y, z)."""
    azar = np.random.default_rng(77)
    cosas = np.zeros((MASC, MASC), np.uint8)                      # lo que se pone aqui (bajo los aleros cuenta como casa)
    dentro = troncos[np.abs(troncos).max(1) < MEDIO - 5]
    for x, y in dentro:
        cv2.circle(cosas, tuple(int(q) for q in c.px(np.array([[x, y]]))[0]), int(1.5 * K), 1, -1)
    for nombre in ("FarolPiedra", "Farola", "FarolCalle", "SM_bench_01", "SM_flower_box_01", "SM_box_04", "SM_bamboo_box_01", "SM_flag_banner_01", "Puesto1", "Puesto2", "CerezoJoven"):
        for x, y, *_ in c.copias.get(nombre, []):
            if max(abs(x), abs(y)) < MEDIO - 5:
                cv2.circle(cosas, tuple(int(q) for q in c.px(np.array([[x, y]]))[0]), int((2.2 if "Puesto" in nombre else 0.7) * K), 1, -1)
    cuenta = {}

    def sitio(nombre, x, y, giro, margen=0.1, esc=1.0):
        return c.caja(nombre, x, y, giro, esc, margen)

    def pon(nombre, x, y, giro, mapas, z=None, hundir=0.03, esc=1.0, desnivel=0.5, margen=0.1):
        p = sitio(nombre, x, y, giro, margen, esc)
        if max(abs(x), abs(y)) > MEDIO - 12 or not c.libre(p, cosas, *mapas):
            return False
        h = [c.z(*q) for q in p] + [c.z(x, y)]
        if z is None and max(h) - min(h) > desnivel:
            return False
        c.poner(nombre, x, y, giro, esc, (min(h) + h[-1]) / 2 if z is None else z, hundir)
        cv2.fillConvexPoly(cosas, c.px(p), 1)
        cuenta[nombre] = cuenta.get(nombre, 0) + 1
        return True

    def elige(tabla):
        n = list(tabla)
        p = np.array([tabla[k] for k in n], float)
        return n[azar.choice(len(n), p=p / p.sum())]

    # --- Casas abiertas: una de cada tres en el centro, alguna en las afueras
    luces_ = []
    por_casa = {d["casa"]: n for n, d in ABIERTAS.items()}
    casas = [(n, v) for n in CASAS for v in c.copias.get(n, [])]
    azar.shuffle(casas)
    abiertas = []
    for nombre, v in casas:
        r = math.hypot(v[0], v[1])
        if nombre in por_casa and azar.random() < (0.42 if r < 190 else 0.26 if r < 420 else 0.14):
            if all(math.dist(v[:2], q[:2]) > (17 if n == nombre else 9) for n, q in abiertas):
                abiertas.append((nombre, v))
    marca = {id(v) for _, v in abiertas}
    for nombre, v in abiertas:
        c.copias[nombre] = [q for q in c.copias[nombre] if id(q) not in marca]
        c.copias.setdefault(por_casa[nombre], []).append(v)
    for nombre, v in casas:
        ab = id(v) in marca
        n = por_casa[nombre] if ab else nombre
        x, y, z, g, _ = v
        a, r = math.radians(g), math.hypot(x, y)
        en = lambda u, w: (x + u * math.cos(a) - w * math.sin(a), y + u * math.sin(a) + w * math.cos(a))  # noqa: E731, B023
        fx, huecos = vanos(n)
        paso = [(p, q) for t, p, q in huecos if t in ("puerta", "abierto")]
        p0, p1 = min(p for p, _ in paso), max(q for _, q in paso)
        hy = huecos[-1][2]
        if ab:                                                   # fuera los adornos del pack que tapen la entrada, y una luz dentro
            for k in ("SM_bench_01", "SM_flower_box_01", "SM_box_04", "SM_bamboo_box_01"):
                quedan = []
                for q in c.copias.get(k, []):
                    u = (q[0] - x) * math.cos(a) + (q[1] - y) * math.sin(a)
                    w = -(q[0] - x) * math.sin(a) + (q[1] - y) * math.cos(a)
                    if not (fx - 0.8 < u < fx + 2.6 and p0 - 1.0 < w < p1 + 1.0):
                        quedan.append(q)
                c.copias[k] = quedan
            luces_.append([round(float(q), 3) for q in (*en(fx - 1.5, (p0 + p1) / 2), z + 2.35)])
            tipo = ABIERTAS[n]["tipo"]
            fuera = {"te": ("Sombrilla", "Bandera2"), "sake": ("Barriles", "Bandera1"), "ceramica": ("Tinajas", "Tinajas"), "telas": ("Tiestos", "Bandera4"),
                     "comida": ("Cestas", "Bandera3"), "hogar": ("Tiestos", "Aperos")}[tipo]
            for k, obj in enumerate(fuera):
                m = c.med[obj]
                an = max(m["max"][1], -m["min"][1])
                for lado in ((1, -1) if k == 0 else (-1, 1)):
                    w = (p1 + 0.35 + an) if lado > 0 else (p0 - 0.35 - an)
                    u = fx + (1.75 if obj == "Sombrilla" else 1.65 if obj.startswith("Bandera") else 0.35 - m["min"][0])
                    if abs(w) < hy + 1.2 and pon(obj, *en(u, w), g, (c.agua,), desnivel=0.8):
                        break
        # Contra la fachada, en los vanos sin puerta, y en los costados
        for t, p, q in huecos:
            if t in ("puerta", "abierto") or azar.random() > (0.40 if r < 200 else 0.34):
                continue
            obj = elige({"Tiestos": 3, "Cubos": 1.3 if r < 200 else 0.4, "Tinajas": 1.6, "Cestas": 1, "Aperos": 1.1, "Fardos": 1, "Lena": 0.4 if r < 200 else 1.6, "Barriles": 0.5 if r < 200 else 0})
            u = fx + 0.22 - c.med[obj]["min"][0]
            pon(obj, *en(u, (p + q) / 2), g, (c.agua,), desnivel=0.8)
        for lado in (-1, 1):
            if r > 170 and azar.random() < 0.55:
                obj = elige({"Lena": 3, "Aperos": 1.5, "Tinajas": 1.5, "Fardos": 1.5, "Cubos": 0.5})
                d = hy + 0.45 - c.med[obj]["min"][0]
                pon(obj, *en(azar.uniform(-fx * 0.6, fx * 0.5), lado * d), g + 90 * lado, (c.agua, c.camino), desnivel=0.8)
        if r > 150:                                              # patio: colada, carro, pozo o carpas de tela
            for obj, pr in (("Colada", 0.30), ("Carro", 0.16), ("Pozo", 0.09), ("Carpas", 0.10)):
                if azar.random() < pr:
                    for _ in range(8):
                        u, w = azar.uniform(-fx - 7, fx + 5), azar.choice((-1, 1)) * (hy + azar.uniform(2.0, 6.5))
                        if pon(obj, *en(u, w), 25.0 + azar.normal(0, 8) if obj == "Carpas" else g + azar.uniform(-40, 40), (c.ocupado, c.camino, c.agua), desnivel=0.45, margen=0.4):
                            break

    # --- Calles: guirnaldas de farolillos de lado a lado, banderas y carros en el borde
    for nombre, obj, ini, cada in (("norte", "Guirnalda", 54, 26), ("sur", "Guirnalda", 54, 26), ("oeste", "Guirnalda", 56, 30), ("pagoda", "Guirnalda", 50, 17),
                                   ("calleja1", "GuirnaldaChica", 22, 30), ("calleja2", "GuirnaldaChica", 20, 30)):
        p = lineas[nombre]
        medio = {"Guirnalda": 4.65, "GuirnaldaChica": 2.75}[obj]
        s = float(ini)
        while s < min(len(p) * 2 - 12, 215):
            i = int(s / 2)
            t = p[i + 1] - p[i - 1]
            g = math.atan2(t[1], t[0])
            n = np.array((-math.sin(g), math.cos(g)))
            pies = [p[i] + n * medio * e for e in (-1, 1)]
            cuad = [np.array([q + w for w in ((-.25, -.25), (.25, -.25), (.25, .25), (-.25, .25))]) for q in pies]
            h = [c.z(*q) for q in pies]
            if all(c.libre(q, c.ocupado, cosas, c.agua) for q in cuad) and abs(h[0] - h[1]) < 0.5:
                c.poner(obj, *p[i], math.degrees(g), 1.0, sum(h) / 2, 0.05)
                cuenta[obj] = cuenta.get(obj, 0) + 1
                for q in cuad:
                    cv2.fillConvexPoly(cosas, c.px(q), 1)
                s += cada * azar.uniform(0.85, 1.2)
            else:
                s += 2.0
    for nombre in ("norte", "sur", "oeste", "calleja1", "calleja2", "rio"):
        p, ancho = lineas[nombre], CAMINOS[nombre][1]
        for s in np.arange(30, 300, 13.0):
            i = int((s + azar.uniform(-5, 5)) / 2)
            if i + 2 >= len(p) or not 47 < math.hypot(*p[i]) < 260:
                continue
            t = p[i + 1] - p[i - 1]
            g, lado = math.atan2(t[1], t[0]), azar.choice((-1, 1))
            obj = elige({"Bandera1": 2, "Bandera2": 1, "Bandera3": 1, "Bandera4": 1, "Carro": 0.8, "Sombrilla": 0.8})
            fuera = ancho / 2 - (0.5 if obj.startswith("Bandera") else 1.2 if ancho > 6 else -0.6)
            q = p[i] + np.array((-math.sin(g), math.cos(g))) * lado * fuera
            pon(obj, q[0], q[1], math.degrees(g) + (90 * -lado if obj == "Sombrilla" else 0), (c.ocupado, c.agua))
    # --- Plaza: banderas en corro, tarimas de te bajo el gran cerezo y tablon de anuncios
    for k in range(16):
        q = math.radians(22.5 * k + 6)
        pon("Bandera%d" % (k % 4 + 1), 34.2 * math.cos(q), 34.2 * math.sin(q), 22.5 * k + 6, (c.ocupado,))
    for a, d in ((35, 8.2), (100, 8.6), (165, 8.4), (290, 8.2)):
        q = math.radians(a)
        pon("Sombrilla", -19 + d * math.cos(q), -17 + d * math.sin(q), a, (c.ocupado,))
    for x, y, g in ((24, -20, 140), (-30, 12, -20)):
        pon("Tablon", x, y, g, (c.ocupado,))
    # --- Santuario: pilas, tablillas de deseos, barriles de sake y estatuillas
    hx, hy, hr, hz = c.t["colina"]
    for obj, x, y, g in (("Pila", 12 - hr, 5, 0), ("Deseos", 6, 14, 180), ("Deseos", 6, 18.5, 180), ("Barriles", 4, 2.5, 200), ("Barriles", 6.8, 2.5, 200), ("Jizo", 14 - hr, -14, 45)):
        for k in range(12):
            if pon(obj, hx + x + azar.normal(0, 0.35 * k), hy + y + azar.normal(0, 0.35 * k), g, (c.ocupado,)):
                break
    # --- Sendas del bosque: estatuillas, tablones en las entradas y pilas
    for nombre, (pts, ancho, _, _) in CAMINOS.items():
        p = lineas[nombre]
        for s in np.arange(250 if len(p) > 250 else 60, len(p) * 2 - 10, 85.0):
            i = int((s + azar.uniform(-25, 25)) / 2)
            if i + 2 >= len(p) or np.abs(p[i]).max() > MEDIO - 20 or math.hypot(*p[i]) < 230:
                continue
            t = p[i + 1] - p[i - 1]
            g, lado = math.atan2(t[1], t[0]), azar.choice((-1, 1))
            obj = elige({"Jizo": 4, "Pila": 1, "Sombrilla": 1.2, "Tablon": 0.7, "Carro": 0.8})
            for d in (0.9, 1.4, 2.0):
                q = p[i] + np.array((-math.sin(g), math.cos(g))) * lado * (ancho / 2 + d)
                if pon(obj, q[0], q[1], math.degrees(g) - 90 * lado, (c.ocupado, c.agua)):
                    break
    # --- Estanque: barcas, nenufares cerca de la orilla y tarimas en el paseo
    e = c.t["estanque"]
    agua = [(0.10, 0.70, 35), (2.1, 0.80, 120), (3.9, 0.55, 250), (5.2, 0.82, 10)]
    for a, f, g in agua:
        c.poner("Barca", e["x"] + e["rx"] * f * math.cos(a), e["y"] + e["ry"] * f * math.sin(a), g, 1.0, e["nivel"], 0.0)
    puestos = [(e["x"] + e["rx"] * f * math.cos(a), e["y"] + e["ry"] * f * math.sin(a), 4.5) for a, f, _ in agua]
    for _ in range(600):
        a, f = azar.uniform(0, 2 * math.pi), azar.uniform(0.66, 0.90)
        if math.sin(3 * a + 1) < -0.1 or len(puestos) > 42:
            continue
        x, y = e["x"] + e["rx"] * f * math.cos(a), e["y"] + e["ry"] * f * math.sin(a)
        if all(math.dist((x, y), q[:2]) > q[2] for q in puestos) and np.hypot(c.rio[:, 0] - x, c.rio[:, 1] - y).min() > 14 and c.z(x, y) < e["nivel"] - 0.15:
            c.poner("Nenufar", x, y, azar.uniform(0, 360), azar.uniform(0.8, 1.25), e["nivel"], 0.0)
            puestos.append((x, y, 2.9))
    for a in np.arange(0.2, 6.2, 0.55):
        x, y = e["x"] + (e["rx"] + 10.2) * math.cos(a), e["y"] + (e["ry"] + 10.2) * math.sin(a)
        pon(elige({"Sombrilla": 3, "Jizo": 1, "Bandera1": 1}), x, y, math.degrees(math.atan2(e["y"] - y, e["x"] - x)), (c.ocupado, c.agua))
    print("Abiertas: %d %s" % (len(abiertas), {por_casa[n]: sum(1 for m, _ in abiertas if m == n) for n in por_casa}))
    print("Detalles: %d %s, nenufares %d" % (sum(cuenta.values()), cuenta, len(c.copias.get("Nenufar", []))))
    return luces_


def alturas_petalos(c):
    """Parte baja de las copas (todo el bosque) y tejados (el pueblo) como alturas: 0 = nada; si no, metros - 195."""
    n, lado = 2048, 1950.0
    copa = np.zeros((n, n), np.float32)
    forma = {"Cerezo1": (24.0, 11.5, 0.40), "Cerezo2": (27.0, 12.5, 0.43), "Cerezo3": (21.5, 10.0, 0.46), "Cerezo4": (25.5, 10.0, 0.48), "CerezoJoven": (10.5, 4.8, 0.3)}
    k = n / (2 * lado)
    for nombre, (alto, radio, limpio) in forma.items():
        for x, y, z, g, e in c.copias.get(nombre, []):
            r = radio * e
            i0, i1, j0, j1 = (int((q + lado) * k) for q in (x - r, x + r, y - r, y + r))
            i0, j0, i1, j1 = max(i0, 0), max(j0, 0), min(i1 + 1, n - 1), min(j1 + 1, n - 1)
            if i0 >= i1 or j0 >= j1:
                continue
            u, v = (np.arange(i0, i1 + 1) + 0.5) / k - lado - x, (np.arange(j0, j1 + 1) + 0.5) / k - lado - y
            d = np.hypot(u[None], v[:, None]) / r
            h = np.full_like(d, z + e * alto * (limpio + (1 - limpio) * 0.10))
            t = copa[j0:j1 + 1, i0:i1 + 1]
            np.maximum(t, np.where(d < 1, h, 0), out=t)
    m = 2048
    tejado = np.zeros((m, m), np.float32)
    km = m / (2 * MEDIO)
    for nombre, sube in [(q, 0.75) for q in (*CASAS, *ABIERTAS, "Almacen", "Templo")] + [("Posada", 0.85), ("Pagoda5", 0.9), ("Puesto1", 0.85), ("Puesto2", 0.85)]:
        base = ABIERTAS[nombre]["casa"] if nombre in ABIERTAS else nombre
        for x, y, z, g, e in c.copias.get(nombre, []):
            if max(abs(x), abs(y)) < MEDIO - 20:
                q = np.round((c.caja(base, x, y, g, e) + MEDIO) * km).astype(np.int32)
                cv2.fillConvexPoly(tejado, q, float(z + e * c.med[base]["max"][2] * sube))
    for nombre, im in (("T_PagodaCopas", copa), ("T_PagodaTejados", tejado)):
        cv2.imwrite(os.path.join(SAL, nombre + ".png"), np.where(im > 0, np.clip(im - 195, 1, 255), 0).round().astype(np.uint8))


def main():
    ruta = os.path.join(VISTA, "medidas.json")
    if not os.path.exists(ruta):
        sys.exit("Faltan las medidas: python Scripts/Python/pagoda_modelos.py --guardar")
    with open(ruta) as f:
        medidas = json.load(f)
    with open(os.path.join(A.GEN, "pagoda_terreno.json"), encoding="utf-8") as f:
        t = json.load(f)
    c = Pueblo(medidas, A.a_metros(cv2.imread(A.ALTURAS, cv2.IMREAD_UNCHANGED).astype(np.float32)), t)
    lineas = trazar_caminos(c)
    santuario(c)
    puentes(c, lineas)
    # Posadas: en la plaza y junto al puente
    for x, y, g in ((-36, 34, -40), (40, -38, 135), (-124, 128, 30), (30, 44, -120)):
        for k in range(14):
            f = 1 + 0.06 * k
            if c.edificio("Posada", x * f, y * f, g, 0.3, 2.6):
                break
    casas = {n: casas_de(c, lineas[n], CAMINOS[n][1], CAMINOS[n][3]) for n in CAMINOS if CAMINOS[n][3]}
    luces(c, lineas)
    n, jovenes, matas, rocas, troncos = bosque(c, lineas)

    # Suelo: patios de tierra junto a las casas y petalos bajo las copas
    patio = cv2.GaussianBlur(cv2.dilate(c.ocupado, np.ones((int(1.6 * K) | 1,) * 2, np.uint8)).astype(np.float32), (0, 0), 1.3 * K)
    c.tierra = np.clip(np.maximum(c.tierra, patio * 0.85), 0, 1)
    pet = np.zeros((MASC // 4, MASC // 4), np.float32)
    for x, y in troncos[np.abs(troncos).max(1) < MEDIO + 12]:
        cv2.circle(pet, (int((x + MEDIO) * K / 4), int((y + MEDIO) * K / 4)), int(8.5 * K / 4), 1.0, -1)
    pet = cv2.resize(cv2.GaussianBlur(pet, (0, 0), 3.5 * K / 4), (MASC, MASC), interpolation=cv2.INTER_LINEAR)
    borde = 1 - suave(MEDIO - 45, MEDIO - 8, np.maximum(np.abs(c.X), np.abs(c.Y)))       # al borde de la caja, nada
    suelo = np.dstack([c.losa * borde, c.tierra * borde, np.clip(pet, 0, 1) * borde])
    os.makedirs(SAL, exist_ok=True)
    cv2.imwrite(os.path.join(SAL, "T_PagodaSuelo.png"), (suelo[:, :, ::-1] * 255).round().astype(np.uint8))
    # Donde no crece cesped: caminos, plaza y casas (1 byte por celda de 0,7 m; 255 = cesped normal)
    quita = np.clip(1.15 - 1.5 * np.maximum(suelo[:, :, 0], suelo[:, :, 1]), 0, 1)
    quita[c.agua > 0] = 0
    quita = cv2.resize(quita, (MASC // 2, MASC // 2), interpolation=cv2.INTER_AREA)
    with open(os.path.join(RAIZ, "Content", "DatosJuego", "suelo_pagoda.bin"), "wb") as f:
        f.write(b"HSM1" + struct.pack("<iddd", MASC // 2, (c.cx - MEDIO) * 100, (c.cy - MEDIO) * 100, 2 * MEDIO * 100))
        f.write((quita * 255).round().astype(np.uint8).tobytes())
    comprobar = [[x, y, round(c.z(x, y), 3)] for x, y in rng.uniform(-1200, 1200, (40, 2)).round(1).tolist()]
    luz = detalles(c, lineas, troncos)
    alturas_petalos(c)
    with open(os.path.join(SAL, "pagoda.json"), "w", encoding="utf-8") as f:
        json.dump(dict(centro_rel_cm=[c.cx * 100, c.cy * 100], medio=MEDIO, copias=c.copias, rio=t["rio"], estanque=t["estanque"],
                       luces=luz, comprobar=comprobar), f, separators=(",", ":"))
    print("Casas: %d %s, posadas %d" % (sum(casas.values()), casas, len(c.copias.get("Posada", []))))
    print("Cerezos gigantes %d, jovenes %d, matas %d, rocas %d. Copias en total %d" % (n, jovenes, matas, rocas, sum(map(len, c.copias.values()))))

    im = np.full((MASC, MASC, 3), (70, 120, 80), np.float32)
    for w, col in ((suelo[:, :, 1], (95, 140, 175)), (suelo[:, :, 0], (205, 205, 205))):
        im = im * (1 - w[..., None]) + np.array(col, np.float32) * w[..., None]
    im = im.astype(np.uint8)
    im[c.agua > 0] = (190, 130, 60)
    copa = im.copy()
    for x, y in troncos[np.abs(troncos).max(1) < MEDIO]:
        cv2.circle(copa, tuple(int(q) for q in c.px(np.array([[x, y]]))[0]), int(8 * K), (200, 160, 245), -1)
    im = cv2.addWeighted(im, 0.6, copa, 0.4, 0)
    for nombre, v in c.copias.items():
        if nombre in c.med and "Cerezo" not in nombre:
            col = (40, 40, 210) if nombre in ("Pagoda5", "Templo", "Torii", "ToriiChico", "Puente", "PuenteChico") else (60, 60, 90) if nombre.startswith("Mach") else (70, 110, 160)
            for x, y, z, g, e in v:
                if max(abs(x), abs(y)) < MEDIO:
                    cv2.fillConvexPoly(im, c.px(c.caja(nombre, x, y, g, e)), col)
    cv2.imwrite(os.path.join(VISTA, "ciudad.png"), cv2.resize(im, (1600, 1600), interpolation=cv2.INTER_AREA))


if __name__ == "__main__":
    main()
