#!/usr/bin/env python3
"""Cordillera volcanica: muralla de volcanes entre el Oeste y el Norte, del mar exterior al mar interior.

Idea del autor (Eric, 2026-12-07):
- Una cordillera continua desde el mar exterior (oeste) hasta el mar interior (lago central). No se puede rodear por
  tierra: todo su pie es un acantilado (mas empinado de lo que el personaje sube, 52 grados) y sus dos puntas caen al mar.
- Volcanes grandes y profundos (calderas de 1.000-1.500 m de hondo) donde anidan los dragones: repisas-nido en las
  paredes interiores y brechas en el borde por donde los dragones entran y salen volando.
- Caminos mineros que cruzan la cordillera por dentro de los volcanes: desde la Forja del volcan (N4, Norte) hasta la
  Aldea de los cazadores de dragones (O3), y otro mas al oeste.
- La aldea O3 esta en una meseta de la cordillera, a unos 1.000 m, muy por encima de la Forja (unos 460 m).

Se puede repetir: dentro de su zona siempre parte de la copia generado/..._sin_cordillera (se crea la primera vez y no
va a Git); fuera de su zona no toca nada. Si otro script rehace el terreno de la zona desde su propia copia (por ejemplo
lava_mapa.py --cauces, que ya lo hace solo al terminar), hay que pasar este con --desde_actual.
Ademas de las alturas, quita la lava antigua de la zona (lava.json y T_Lava.png) y pone los lagos de lava del fondo
de cada caldera. Guarda los datos de la cordillera (volcanes, nidos, brechas, caminos) en generado/cordillera.json.

Despues: python Tools/suelo_cordillera.py (suelo volcanico; pasa capas_material.py y datos_suelo.py) y, en Unreal,
agua_mapa.py con {"alturas_todo": true, "solo_alturas": true}, lava_liquida.py y material_terreno.py; y replantar.

Uso: python Tools/cordillera_volcanica.py [--desde_actual] [--sin_erosion]
"""

import argparse
import json
import math
import os
import shutil
import sys

import cv2
import numpy as np
from scipy.spatial import cKDTree

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "Tools"))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
import agua_mapa as A  # noqa: E402
import parametros as PR  # noqa: E402
import ruido as RU  # noqa: E402
from erosion import erosionar  # noqa: E402

SIN_CORDILLERA = A.ALTURAS.replace("_Alturas_", "_Alturas_sin_cordillera_")
DATOS = os.path.join(A.GEN, "cordillera.json")
MASCARA = os.path.join(A.GEN, "cordillera_mascara.png")
ESP = PR.ESPACIADO_M                     # metros entre vertices
KM = 1000.0 / ESP                        # vertices por km

# Zona de trabajo (km desde la esquina del landscape)
ZX0, ZX1, ZY0, ZY1 = 6.5, 23.5, 6.0, 18.5

# Eje de la cordillera, de oeste (dentro del mar exterior) a este (dentro del mar interior). km
EJE = [(8.6, 9.5), (10.2, 9.85), (11.0, 10.1), (12.4, 10.6), (13.7, 11.1), (15.0, 11.7), (16.1, 12.3),
       (17.5, 12.95), (19.0, 13.45), (20.6, 13.9)]
# Ancho a cada lado del eje (km) segun la X: (x, norte, sur)
ANCHO = [(8.6, 2.0, 1.6), (11.0, 2.5, 1.9), (13.7, 2.4, 2.1), (15.5, 2.0, 2.4), (16.8, 1.6, 3.3), (18.0, 1.5, 3.5),
         (19.0, 1.5, 2.6), (20.6, 1.6, 1.6)]
# Altura de la cresta (m) segun la X
CRESTA = [(8.6, 700), (9.6, 1150), (11.0, 1500), (13.7, 1700), (16.1, 1550), (18.0, 1450), (19.5, 1150), (20.6, 650)]
ACANTILADO_M = 120.0                     # muro del pie de la cordillera

# Volcanes: centro (km), altura del borde (m), radio del borde (km), fondo de la caldera (m), cono exterior (km)
VOLCANES = [
    {"id": "V1", "nombre": "Volcan del Mar", "c": (11.0, 10.1), "borde": 1950, "r": 0.75, "fondo": 800, "cono": 1.5},
    {"id": "V2", "nombre": "Gran Nido", "c": (13.7, 11.1), "borde": 2450, "r": 1.10, "fondo": 900, "cono": 1.9},
    {"id": "V3", "nombre": "Volcan de la Mina", "c": (16.1, 12.3), "borde": 2050, "r": 0.85, "fondo": 760, "cono": 1.5},
    {"id": "V4", "nombre": "Volcan del Lago", "c": (19.0, 13.45), "borde": 1650, "r": 0.55, "fondo": 650, "cono": 1.1},
]
SUELO_CALDERA = 0.78                     # parte del radio que es suelo llano
POZO = 0.30                              # pozo de lava del centro (parte del radio)
# Repisas-nido en las paredes interiores: (volcan, angulo en grados (0 = este, 90 = sur), alto sobre el fondo (m))
NIDOS = [("V1", 200, 380), ("V1", 320, 620), ("V1", 60, 850),
         ("V2", 20, 300), ("V2", 110, 560), ("V2", 170, 820), ("V2", 250, 1050), ("V2", 310, 1300),
         ("V3", 150, 450), ("V3", 330, 800),
         ("V4", 30, 350), ("V4", 190, 600), ("V4", 280, 820)]
# Brechas del borde por donde vuelan los dragones: (volcan, angulo, ancho en grados, fondo sobre el fondo de la caldera)
BRECHAS = [("V1", 205, 16, 520), ("V2", 60, 14, 600), ("V2", 245, 14, 700), ("V3", 200, 12, 650), ("V4", 120, 18, 450)]

# Explanadas que no se tocan (la Forja queda a los pies de la cordillera, rodeada de acantilado)
RESPETAR = {"N4": 1.05}
# Meseta de la Aldea de los cazadores de dragones (O3): centro (km), radios (km), altura (m)
MESETA = {"c": (18.0, 15.2), "rx": 0.95, "ry": 0.72, "z": 1000.0}

# Caminos mineros por desfiladeros: salen del suelo de la caldera y atraviesan el cono hasta el pie de la cordillera.
# (volcan, nombre, punto final (km) o "meseta", altura final (m) o None = la del terreno de alli)
CANONES = [("V3", "forja_mina", (17.25, 11.38), None),         # Forja del volcan (N4) -> Volcan de la Mina
           ("V3", "mina_aldea", (17.45, 14.62), 1000.0),         # Volcan de la Mina -> meseta de la aldea (O3)
           ("V1", "paso_oeste_norte", (11.3, 7.5), None),        # llanura del norte -> Volcan del Mar
           ("V1", "paso_oeste_sur", (11.7, 12.35), None)]        # Volcan del Mar -> selva del oeste
ANCHO_CANON = 70.0                       # suelo del desfiladero (m)
PARED_CANON = 64.0                       # grados de las paredes
# Ladera de la aldea: la meseta baja hacia el suroeste en una ladera de 28 grados, con un camino en zigzag
LADERA = {"angulo": 140.0, "abertura": 26.0, "grados": 28.0}
ZIGZAG = {"tramo_km": 0.9, "pendiente": 0.12, "ancho_m": 14.0}


def interp_x(tabla, x, col):
    xs = [t[0] for t in tabla]
    return np.interp(x, xs, [t[col] for t in tabla])


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def densificar(pts, paso_km):
    out = []
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / paso_km))
        for i in range(n):
            f = i / n
            out.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
    out.append(pts[-1])
    return np.array(out)


def zigzag(p0, p1, tramos, anchura):
    """Camino en zigzag de p0 a p1 (km): tramos que cruzan de un lado al otro del pasillo."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    pts = [p0]
    for i in range(1, tramos):
        f = i / tramos
        lado = anchura * (1 if i % 2 else -1)
        pts.append((p0[0] + dx * f + nx * lado, p0[1] + dy * f + ny * lado))
    pts.append(p1)
    return pts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vista", action="store_true")
    ap.add_argument("--sin_erosion", action="store_true", help="mas rapido, para pruebas")
    ap.add_argument("--desde_actual", action="store_true",
                    help="el terreno actual aun no tiene la cordillera (lo acaba de rehacer otro script): se toma como base")
    a = ap.parse_args()

    if a.desde_actual or not os.path.exists(SIN_CORDILLERA):
        shutil.copyfile(A.ALTURAS, SIN_CORDILLERA)
        print("Copia del terreno sin cordillera ->", SIN_CORDILLERA)
    v = cv2.imread(SIN_CORDILLERA, cv2.IMREAD_UNCHANGED)
    H = A.a_metros(v.astype(np.float32))

    x0, x1, y0, y1 = int(ZX0 * KM), int(ZX1 * KM), int(ZY0 * KM), int(ZY1 * KM)
    orig = H[y0:y1, x0:x1].copy()
    alto, ancho = orig.shape
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    X = ZX0 + xx / KM                                    # km
    Y = ZY0 + yy / KM
    rng = np.random.default_rng(20261207)

    # --- Distancia al eje, lado (norte/sur) y posicion a lo largo -------------------------------------------
    eje = densificar(EJE, 0.01)
    arbol = cKDTree(eje)
    d, idx = arbol.query(np.stack([X.ravel(), Y.ravel()], 1), workers=-1)
    d = d.reshape(X.shape).astype(np.float32)
    idx = idx.reshape(X.shape)
    sig = np.clip(idx + 1, 0, len(eje) - 1)
    ant = np.clip(idx - 1, 0, len(eje) - 1)
    tx, ty = eje[sig, 0] - eje[ant, 0], eje[sig, 1] - eje[ant, 1]
    cruz = tx * (Y - eje[idx, 1]) - ty * (X - eje[idx, 0])   # >0: al sur del eje (Y crece hacia el sur)
    xe = eje[idx, 0]
    # en las puntas, la distancia sigue el radio (cabos redondeados)
    w_n = interp_x(ANCHO, xe, 1)
    w_s = interp_x(ANCHO, xe, 2)
    W = np.where(cruz > 0, w_s, w_n).astype(np.float32)
    W = cv2.GaussianBlur(W, (0, 0), 60)
    borde_ruido = RU.fbm(alto, ancho, 0.7 * KM, 4, rng) * 0.22 + RU.fbm(alto, ancho, 0.18 * KM, 3, rng) * 0.07
    t = d / np.maximum(W * (1.0 + borde_ruido), 0.2)

    dentro = t < 1.0
    # la meseta de la aldea siempre dentro
    mx, my = MESETA["c"]
    q_meseta = np.hypot((X - mx) / MESETA["rx"], (Y - my) / MESETA["ry"])
    dentro |= q_meseta < 1.0
    # la Forja queda fuera
    from_json = json.load(open(os.path.join(A.GEN, "datos_unreal.json"), encoding="utf-8"))
    asent = {e["id"]: e for e in from_json["asentamientos"]}
    lejos = np.ones_like(t)
    for ide, radio in RESPETAR.items():
        ex, ey = asent[ide]["rel_cm"][0] / 1e5, asent[ide]["rel_cm"][1] / 1e5
        r = np.hypot(X - ex, Y - ey)
        dentro &= r > radio
        lejos = np.minimum(lejos, np.clip((r - radio) / 0.35, 0, 1))
    dentro = cv2.morphologyEx(dentro.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)

    # --- Macizo: base (llano suavizado) + perfil de montana con crestas -----------------------------------
    base = cv2.GaussianBlur(orig, (0, 0), 0.35 * KM)
    base = np.where(orig < 0, np.minimum(orig, base), np.maximum(base, 0.0))
    cresta = interp_x(CRESTA, xe, 1).astype(np.float32)
    cresta = cv2.GaussianBlur(cresta, (0, 0), 40) + RU.fbm(alto, ancho, 2.0 * KM, 3, rng) * 220.0
    tt = np.clip(t, 0, 1)
    perfil = (1.0 - tt ** 1.7) ** 1.25
    crestas = RU.crestas_musgrave(alto, ancho, 1.1 * KM, 7, rng, deformacion=0.25 * KM)
    crestas = (crestas - crestas.mean()) / (crestas.std() + 1e-6)
    detalle = crestas * 170.0 * np.sqrt(perfil) * (0.45 + 0.55 * (1 - tt))
    macizo = base + (cresta - base) * perfil + detalle

    # Conos de los volcanes (por fuera de la caldera)
    for vo in VOLCANES:
        cx, cy = vo["c"]
        r = np.hypot(X - cx, Y - cy)
        R, L = vo["r"], vo["cono"]
        f = np.clip((r - R) / L, 0, 1)
        cono = vo["borde"] - (vo["borde"] - 400.0) * f ** 0.75
        cono = np.where(r < R, vo["borde"], cono)
        macizo = np.where(r < R + L, np.maximum(macizo, cono + detalle * 0.6 * (1 - f)), macizo)

    # Meseta: el macizo alrededor nunca baja de la meseta por el lado de la cresta
    detras = (q_meseta < 1.6) & ((q_meseta < 1.0) | (Y < my))
    macizo = np.where(detras, np.maximum(macizo, MESETA["z"] + 120.0 * np.clip(q_meseta - 1.0, 0, None)), macizo)

    # Junto a la Forja la montana baja hasta el llano (y luego el muro del pie la rodea)
    for ide, radio in RESPETAR.items():
        ex, ey = asent[ide]["rel_cm"][0] / 1e5, asent[ide]["rel_cm"][1] / 1e5
        bajada = smooth((np.hypot(X - ex, Y - ey) - radio) / 0.8)
        macizo = base + (macizo - base) * bajada

    # Erosion (barrancos naturales en las laderas)
    if not a.sin_erosion:
        print("Erosionando la cordillera...")
        prob = (dentro & (macizo > 300)).astype(np.float32) + 1e-6
        dh = erosionar(macizo.astype(np.float32), prob, 900000, np.random.default_rng(3), pasos=70, celda_m=ESP,
                       mascara_valida=dentro)
        macizo = macizo + np.clip(dh, -60.0, 25.0) * (perfil > 0.03)

    # --- Calderas: paredes casi verticales, suelo llano, pozo de lava, repisas-nido y brechas --------------
    angulo = {}
    datos_volc = []
    ruido_brecha = RU.fbm(alto, ancho, 0.1 * KM, 4, rng) * 45.0
    for vo in VOLCANES:
        cx, cy = vo["c"]
        r = np.hypot(X - cx, Y - cy)
        R = vo["r"]
        ang = (np.degrees(np.arctan2(Y - cy, X - cx)) + 360.0) % 360.0
        angulo[vo["id"]] = ang
        borde = vo["borde"] + RU.fbm(alto, ancho, 0.25 * KM, 3, rng) * 70.0
        fondo = vo["fondo"]
        q = r / R
        pared = smooth((q - SUELO_CALDERA) / (1.0 - SUELO_CALDERA)) ** 0.8
        caldera = fondo + (borde - fondo) * pared + RU.fbm(alto, ancho, 0.08 * KM, 3, rng) * 6.0 * (q < SUELO_CALDERA)
        # pozo de lava
        p = smooth((q - POZO * 0.75) / (POZO * 0.25))
        caldera = np.where(q < POZO, fondo - 30.0 + 30.0 * p, caldera)
        macizo = np.where(q < 1.0, caldera, macizo)
        # repisas-nido (cortadas en la pared)
        for vid, a_deg, sobre in NIDOS:
            if vid != vo["id"]:
                continue
            z = fondo + sobre
            r_z = R * (SUELO_CALDERA + (1 - SUELO_CALDERA) * (((z - fondo) / (vo["borde"] - fondo)) ** (1 / 0.8)) ** 0.5)
            da = np.abs(((ang - a_deg) + 180) % 360 - 180)
            arco = np.degrees(0.09 / max(r_z, 0.1))       # unos 90 m de ancho
            zona = (da < arco) & (r > r_z - 0.02) & (r < r_z + 0.065) & (macizo > z)
            macizo = np.where(zona, z, macizo)
        # brechas
        for vid, a_deg, anch, sobre in BRECHAS:
            if vid != vo["id"]:
                continue
            da = np.abs(((ang - a_deg) + 180) % 360 - 180)
            zb = fondo + sobre - np.clip((r - R) * 1000.0, 0, None) * math.tan(math.radians(38))
            lado = np.radians(np.maximum(da - anch / 2, 0)) * r * 1000.0
            corte = zb + lado * math.tan(math.radians(60)) + ruido_brecha * np.clip(lado / 40.0, 0.2, 1)
            zona = (r > R * 0.7) & (r < R + 0.45)
            macizo = np.where(zona, np.minimum(macizo, corte), macizo)
        datos_volc.append({"id": vo["id"], "nombre": vo["nombre"],
                           "centro_cm": [round(cx * 1e5, 1), round(cy * 1e5, 1)], "radio_cm": R * 1e5,
                           "borde_m": vo["borde"], "fondo_m": fondo, "lava_m": fondo - 18.0,
                           "radio_lava_cm": round(POZO * 0.9 * R * 1e5, 1)})

    # --- Meseta de la aldea y su ladera (la unica subida desde el Oeste) -----------------------------------
    llano = MESETA["z"] + RU.fbm(alto, ancho, 0.15 * KM, 3, rng) * 1.5
    w = smooth((1.0 - q_meseta) / 0.12)
    macizo = np.where(q_meseta < 1.0, macizo * (1 - w) + llano * w, macizo)
    am = np.degrees(np.arctan2(Y - my, X - mx))
    da_l = np.abs(((am - LADERA["angulo"]) + 180) % 360 - 180)
    ca, sa = np.cos(np.radians(am)), np.sin(np.radians(am))
    r_ef = 1.0 / np.sqrt((ca / MESETA["rx"]) ** 2 + (sa / MESETA["ry"]) ** 2)
    u = np.clip(q_meseta - 1.0, 0, None) * r_ef                           # km mas alla del borde de la meseta
    tan_l = math.tan(math.radians(LADERA["grados"]))
    z_ladera = MESETA["z"] - u * 1000.0 * tan_l
    w_l = smooth((LADERA["abertura"] - da_l + RU.fbm(alto, ancho, 0.3 * KM, 3, rng) * 10.0) / 14.0) * (q_meseta >= 1.0)
    ladera = (w_l > 0) & (z_ladera > base - 5)
    macizo = np.where(ladera, macizo * (1 - w_l) + np.maximum(z_ladera, base) * w_l, macizo)
    dentro |= ladera & (z_ladera > base + 5)

    # --- Muro del pie: todo lo de dentro sube ACANTILADO_M (rampa de 2 vertices en el borde) ---------------
    distb = cv2.distanceTransform(dentro.astype(np.uint8), cv2.DIST_L2, 5)   # vertices hasta el borde
    muro = ACANTILADO_M + RU.fbm(alto, ancho, 0.3 * KM, 3, rng) * 35.0
    sin_muro = cv2.dilate((ladera & (w_l > 0.05)).astype(np.uint8), np.ones((31, 31), np.uint8)).astype(np.float32)
    sin_muro = cv2.GaussianBlur(sin_muro, (0, 0), 6)
    muro = muro * (1.0 - np.clip(sin_muro * 1.5, 0, 1))
    # el muro solo levanta lo que esta cerca del llano (las cumbres, calderas y la meseta no cambian)
    sobre_base = np.maximum(macizo, base) - base
    alza = muro * np.clip(distb / 2.5, 0, 1) * (1.0 - smooth(sobre_base / (1.5 * np.maximum(muro, 1.0))))
    nuevo = np.where(dentro, np.maximum(macizo, base) + alza, orig)

    # --- Caminos mineros ------------------------------------------------------------------------------------
    ruido_pared = RU.fbm(alto, ancho, 0.12 * KM, 4, rng) * 55.0
    caminos_json = {}

    def tallar(nombre, xyz, ancho_m, pared, relleno_max, solo_corte=False):
        xyz = np.array(xyz, np.float64)
        densos = []
        for (ax, ay, az), (bx, by, bz) in zip(xyz[:-1], xyz[1:]):
            n = max(1, int(math.hypot(bx - ax, by - ay) / 0.004))
            for k in range(n):
                f = k / n
                densos.append((ax + (bx - ax) * f, ay + (by - ay) * f, az + (bz - az) * f))
        densos.append(tuple(xyz[-1]))
        densos = np.array(densos)
        zs = np.convolve(np.pad(densos[:, 2], 12, mode="edge"), np.ones(25) / 25, mode="valid")
        densos[:, 2] = zs
        arbol_c = cKDTree(densos[:, :2])
        m = 0.6
        bx0, bx1 = int((densos[:, 0].min() - ZX0 - m) * KM), int((densos[:, 0].max() - ZX0 + m) * KM)
        by0, by1 = int((densos[:, 1].min() - ZY0 - m) * KM), int((densos[:, 1].max() - ZY0 + m) * KM)
        sx, sy = slice(max(by0, 0), min(by1, alto)), slice(max(bx0, 0), min(bx1, ancho))
        dd, ii = arbol_c.query(np.stack([X[sx, sy].ravel(), Y[sx, sy].ravel()], 1), workers=-1)
        dd = dd.reshape(X[sx, sy].shape) * 1000.0
        zc = densos[ii.reshape(dd.shape), 2]
        fuera = np.maximum(dd - ancho_m / 2, 0.0)
        corte = zc + fuera * math.tan(math.radians(pared)) + ruido_pared[sx, sy] * np.clip(fuera / 50.0, 0, 1)
        sub = np.minimum(nuevo[sx, sy], corte)
        if not solo_corte:
            relleno = zc - fuera * math.tan(math.radians(40))
            sub = np.where(fuera < relleno_max, np.maximum(sub, relleno), sub)
        nuevo[sx, sy] = sub
        caminos_json[nombre] = [[round(p[0] * 1e5, 1), round(p[1] * 1e5, 1), round(p[2] * 100.0, 1)] for p in densos[::25]]
        pend = np.degrees(np.arctan(np.abs(np.diff(densos[:, 2])) /
                                    (np.hypot(np.diff(densos[:, 0]), np.diff(densos[:, 1])) * 1000 + 1e-6)))
        largo = np.hypot(np.diff(densos[:, 0]), np.diff(densos[:, 1])).sum()
        print("  camino %s: %.1f km, de %.0f a %.0f m, pendiente maxima %.0f grados" % (
            nombre, largo, densos[0, 2], densos[-1, 2], pend.max()))

    def suelo_orig(px, py):
        return float(orig[int((py - ZY0) * KM), int((px - ZX0) * KM)])

    for vid, nombre, fin, z_fin in CANONES:
        vo = next(o for o in VOLCANES if o["id"] == vid)
        cx, cy = vo["c"]
        dx, dy = fin[0] - cx, fin[1] - cy
        L = math.hypot(dx, dy)
        ini = (cx + dx / L * 0.62 * vo["r"], cy + dy / L * 0.62 * vo["r"])
        z1 = suelo_orig(*fin) if z_fin is None else z_fin
        tallar(nombre, [(ini[0], ini[1], vo["fondo"] + 3.0), (fin[0], fin[1], z1)], ANCHO_CANON, PARED_CANON, 60.0)

    # Zigzag de la ladera de la aldea
    ang = math.radians(LADERA["angulo"])
    dxl, dyl = math.cos(ang), math.sin(ang)
    lx, ly = -dyl, dxl
    r0 = 1.0 / math.sqrt((dxl / MESETA["rx"]) ** 2 + (dyl / MESETA["ry"]) ** 2)
    ex, ey = mx + dxl * r0, my + dyl * r0
    du = ZIGZAG["tramo_km"] * ZIGZAG["pendiente"] / tan_l
    pts, u_act, lado = [(mx + dxl * r0 * 0.7, my + dyl * r0 * 0.7, MESETA["z"]), (ex, ey, MESETA["z"])], 0.0, -1
    while True:
        u_sig = u_act + du * (0.5 if len(pts) == 2 else 1.0)
        px, py = ex + dxl * u_sig + lx * lado * ZIGZAG["tramo_km"] / 2, ey + dyl * u_sig + ly * lado * ZIGZAG["tramo_km"] / 2
        z = MESETA["z"] - u_sig * 1000.0 * tan_l
        b = float(base[int((py - ZY0) * KM), int((px - ZX0) * KM)])
        if z <= b + 15:
            pts.append((px, py, b))
            break
        pts.append((px, py, z))
        u_act, lado = u_sig, -lado
    tallar("aldea_ladera", pts, ZIGZAG["ancho_m"], 55.0, 30.0)

    # Que nada quede bajo el agua dentro (salvo lo que ya era mar al pie): suelo minimo
    nuevo = np.where(dentro & (orig > 0), np.maximum(nuevo, 2.0), nuevo)

    # --- Guardar -------------------------------------------------------------------------------------------
    H[y0:y1, x0:x1] = nuevo
    cambiado = np.zeros(v.shape, bool)
    cambiado[y0:y1, x0:x1] = np.abs(nuevo - orig) > 0.01
    # Fuera de la zona se respeta el terreno actual (otros scripts pueden haberlo cambiado despues)
    salida = cv2.imread(A.ALTURAS, cv2.IMREAD_UNCHANGED)
    salida[y0:y1, x0:x1] = v[y0:y1, x0:x1]
    salida[cambiado] = A.a_valor(H)[cambiado]
    cv2.imwrite(A.ALTURAS, salida)
    # Mascara de la cordillera (lo que ha cambiado, en la zona): la usa Tools/suelo_cordillera.py para pintar el suelo
    mascara = cv2.morphologyEx((cambiado[y0:y1, x0:x1] | dentro).astype(np.uint8) * 255, cv2.MORPH_CLOSE,
                               np.ones((5, 5), np.uint8))
    cv2.imwrite(MASCARA, mascara)

    # Pendiente del pie (comprobacion: debe superar los 52 grados que sube el personaje)
    gy, gx = np.gradient(nuevo, ESP)
    pend = np.degrees(np.arctan(np.hypot(gx, gy)))
    anillo = dentro & (distb <= 2.5) & (distb > 0)
    anillo &= ~cv2.dilate((np.zeros_like(dentro)).astype(np.uint8), np.ones((3, 3))).astype(bool)
    print("Pie de la cordillera: %.0f %% del borde con mas de 52 grados (mediana %.0f grados)" % (
        100.0 * (pend[anillo] > 52).mean(), np.median(pend[anillo])))
    print("Alturas: cresta max %.0f m; zona cambiada %.1f km2 -> %s" % (
        nuevo[dentro].max(), cambiado.sum() * ESP * ESP / 1e6, A.ALTURAS))

    mx_c, my_c = int((mx - ZX0) * KM), int((my - ZY0) * KM)
    datos = {"volcanes": datos_volc, "nidos": [], "brechas": [], "caminos": caminos_json,
             "meseta_aldea": {"centro_cm": [mx * 1e5, my * 1e5], "z_m": float(nuevo[my_c, mx_c])},
             "zona_km": [ZX0, ZX1, ZY0, ZY1]}
    for vid, a_deg, sobre in NIDOS:
        vo = next(o for o in VOLCANES if o["id"] == vid)
        z = vo["fondo"] + sobre
        r_z = vo["r"] * (SUELO_CALDERA + (1 - SUELO_CALDERA) * (((z - vo["fondo"]) / (vo["borde"] - vo["fondo"])) ** (1 / 0.8)) ** 0.5) + 0.02
        datos["nidos"].append({"volcan": vid, "centro_cm": [round((vo["c"][0] + r_z * math.cos(math.radians(a_deg))) * 1e5, 1),
                                                            round((vo["c"][1] + r_z * math.sin(math.radians(a_deg))) * 1e5, 1)],
                               "z_m": z})
    for vid, a_deg, anch, sobre in BRECHAS:
        vo = next(o for o in VOLCANES if o["id"] == vid)
        datos["brechas"].append({"volcan": vid, "angulo": a_deg, "ancho_grados": anch, "fondo_m": vo["fondo"] + sobre})
    with open(DATOS, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=1)

    lava_nueva(datos_volc)
    print("Datos ->", DATOS)


def lava_nueva(volcanes):
    """Quita la lava antigua de la zona (lava.json y T_Lava.png) y pone un lago en el pozo de cada caldera."""
    ruta = os.path.join(A.GEN, "lava.json")
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            lj = json.load(f)
    else:
        lj = {"cintas": [], "lagos": []}

    def en_zona(xcm, ycm):
        return ZX0 * 1e5 < xcm < ZX1 * 1e5 and ZY0 * 1e5 < ycm < ZY1 * 1e5

    antes = (len(lj.get("cintas", [])), len(lj.get("lagos", [])))
    lj["cintas"] = [c for c in lj.get("cintas", []) if not any(en_zona(p[0], p[1]) for p in c["vertices"][:1])]
    lj["lagos"] = [l for l in lj.get("lagos", []) if not en_zona(*l["centro"])]
    for vo in volcanes:
        lj["lagos"].append({"centro": vo["centro_cm"], "radio_cm": vo["radio_lava_cm"] * 1.15, "z_cm": vo["lava_m"] * 100.0,
                            "cordillera": vo["id"]})
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(lj, f)
    print("lava.json: %d -> %d coladas, %d -> %d lagos" % (antes[0], len(lj["cintas"]), antes[1], len(lj["lagos"])))

    png = os.path.join(A.GEN, "T_Lava.png")
    lava = cv2.imread(png, cv2.IMREAD_GRAYSCALE)
    if lava is None:
        return
    f = lava.shape[1] / (PR.VERT_X if hasattr(PR, "VERT_X") else 6351)
    km2px = KM * f
    lava[int(ZY0 * km2px):int(ZY1 * km2px), int(ZX0 * km2px):int(ZX1 * km2px)] = 0
    yy, xx = np.mgrid[0:lava.shape[0], 0:lava.shape[1]]
    for vo in volcanes:
        cx, cy = vo["centro_cm"][0] / 1e5 * km2px, vo["centro_cm"][1] / 1e5 * km2px
        rl = vo["radio_lava_cm"] / 1e5 * km2px
        q = np.hypot(xx - cx, yy - cy) / rl
        lava = np.maximum(lava, (0.33 * np.clip((1.35 - q) / 0.3, 0, 1) * 255).astype(np.uint8))
    cv2.imwrite(png, lava)


if __name__ == "__main__":
    main()
