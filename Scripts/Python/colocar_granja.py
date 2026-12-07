"""Granjas de la Aldea agricola del bosque (asentamiento E5, este de L_GranContinente).

Cada granja: casa, cobertizo, cercado con valla y objetos de granja (lena, barriles, cajas, carretilla, mesa...).
Se reparten alrededor del centro del asentamiento, cada una en el sitio mas llano de su zona.
Usa paquetes de Fab (no van en Git): Modular Rural Cabin, Free Medieval German Half-Timbered House y Wooden House.
Se puede repetir: borra lo anterior por la etiqueta Granja_Este.
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/colocar_granja.py [-Argumentos '{"px":[1720,1305]}']
"""

import math
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
ETIQUETA = "Granja_Este"
CARPETA = "Granja/AldeaAgricola"
CM_POR_PX = 1941.0
EAL = unreal.EditorAssetLibrary

# Granjas: desplazamiento desde el centro del asentamiento (m) y giro
GRANJAS = [((0, 0), 0.0), ((-450, 280), 35.0), ((420, -260), -20.0)]

PROPS = "/Game/Modular_Rural_Cabin/Meshes/Props/"
M = {
    "casa": "/Game/Fab/Free_Medieval_German_Half-Timbered_House___Low_Poly/sm_historic_house_14/StaticMeshes/sm_historic_house_14",
    "cobertizo": "/Game/Fab/Wooden_House_3D_Asset/realistic_wooden_cottage_garden_house_3d_model/StaticMeshes/realistic_wooden_cottage_garden_house_3d_model",
    "valla": [PROPS + "Fence_Old_1_2m", PROPS + "Fence_Old_2_2m", PROPS + "Fence_Old_3_2m"],
    "poste": PROPS + "Fence_Old_Pole",
    "lena": [PROPS + "Log_Pile_1", PROPS + "Log_Pile_2", PROPS + "Log_Pile_3"],
    "troncos": [PROPS + "Log_%d" % i for i in range(1, 7)],
    "barril": PROPS + "Metal_Barrel",
    "cubo": PROPS + "Metal_Bucket",
    "cajas": [PROPS + "Wooden_Crate", PROPS + "Wooden_Crate_1", PROPS + "Wooden_Crate_2"],
    "carretilla": PROPS + "Wheel_Barrow",
    "mesa": PROPS + "Picnic_Table",
    "mesita": PROPS + "Wooden_Table_Small",
    "tablas": [PROPS + "Old_Planks_Plywood_1", PROPS + "Old_Planks_Plywood_2"],
}

_cache = {}
_ignorar = []


def malla(ruta):
    if ruta not in _cache:
        m = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else None
        if not m:
            hc.error("Falta la malla %s (paquete de Fab sin anadir en este PC?)" % ruta)
        _cache[ruta] = m
    return _cache[ruta]


def tam(m):
    b = m.get_bounding_box()
    return (b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z), b.min.z


def suelo(x, y):
    return hc.trazar_suelo(x, y, ignorar=_ignorar)


def poner(ruta, x, y, yaw, inclinar=0.0):
    m = malla(ruta)
    if not m:
        return None
    r = suelo(x, y)
    if not r:
        return None
    pos, normal, _ = r
    _, zmin = tam(m)
    rot = hc.rotacion_natural(normal, inclinar, giro=yaw) if inclinar > 0 else unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)
    return hc.crear_actor(m, unreal.Vector(pos.x, pos.y, pos.z - zmin), rot, etiqueta=ETIQUETA, carpeta=CARPETA)


def poner_edificio(ruta, cx, cy, yaw, nombre):
    """Edificio: se apoya en el punto mas bajo de sus esquinas y se hunde un poco (sin huecos debajo)."""
    m = malla(ruta)
    if not m:
        return None
    (sx, sy, _), zmin = tam(m)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    alturas = []
    for fx, fy in ((-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5), (0, 0)):
        lx, ly = fx * sx, fy * sy
        r = suelo(cx + lx * c - ly * s, cy + lx * s + ly * c)
        if r:
            alturas.append(r[0].z)
    if not alturas:
        return None
    a = hc.crear_actor(m, unreal.Vector(cx, cy, min(alturas) - 20.0 - zmin), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw),
                       etiqueta=ETIQUETA, carpeta=CARPETA, nombre=nombre)
    return a, sx, sy


def buscar_sitio_llano(cx, cy, radio_pasos=4, paso=6000.0):
    """El punto mas llano (cuadrado de 80 m) cerca, en tierra y sin agua."""
    mejor, mejor_v = (cx, cy), 1e18
    for i in range(-radio_pasos, radio_pasos + 1):
        for j in range(-radio_pasos, radio_pasos + 1):
            x, y = cx + i * paso, cy + j * paso
            zs = []
            for dx, dy in ((0, 0), (-4000, -4000), (4000, -4000), (-4000, 4000), (4000, 4000), (0, 4000), (4000, 0)):
                r = suelo(x + dx, y + dy)
                if not r:
                    break
                n = r[2].get_class().get_name() if r[2] else ""
                if "Water" in n or "Agua" in n:
                    break
                zs.append(r[0].z)
            if len(zs) < 7:
                continue
            v = max(zs) - min(zs) + 0.002 * math.hypot(i, j) * paso
            if v < mejor_v:
                mejor, mejor_v = (x, y), v
    return mejor, mejor_v


def granja(cx, cy, yaw, k):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def L(lx, ly):  # metros locales de la granja -> cm del mundo
        return cx + (lx * c - ly * s) * 100.0, cy + (lx * s + ly * c) * 100.0

    n = 0
    r = poner_edificio(M["casa"], *L(0, 0), yaw, "Granja%d_Casa" % k)
    casa_x, casa_y = (r[1] / 200.0, r[2] / 200.0) if r else (6.0, 5.0)
    n += 1 if r else 0
    n += 1 if poner_edificio(M["cobertizo"], *L(casa_x + 14, -casa_y - 8), yaw + 90.0, "Granja%d_Cobertizo" % k) else 0

    # Cercado para animales: 30 x 20 m, con entrada en el lado de la casa
    vm = malla(M["valla"][0])
    largo = (tam(vm)[0][0] / 100.0) if vm else 2.0
    x0, y0, ancho, fondo = casa_x + 10.0, -2.0, 30.0, 20.0
    lados = [((x0, y0), (x0 + ancho, y0)), ((x0 + ancho, y0), (x0 + ancho, y0 + fondo)),
             ((x0 + ancho, y0 + fondo), (x0, y0 + fondo)), ((x0, y0 + fondo), (x0, y0))]
    for i, ((ax, ay), (bx, by)) in enumerate(lados):
        tramos = max(1, int(round(math.hypot(bx - ax, by - ay) / largo)))
        giro = math.degrees(math.atan2(by - ay, bx - ax))
        for t in range(tramos):
            f = (t + 0.5) / tramos
            if i == 3 and abs(f - 0.5) < 0.1:
                continue  # entrada
            n += 1 if poner(random.choice(M["valla"]), *L(ax + (bx - ax) * f, ay + (by - ay) * f), yaw + giro, inclinar=0.3) else 0
        n += 1 if poner(M["poste"], *L(ax, ay), yaw) else 0
    for lx, ly in ((x0 + 4, y0 + 3), (x0 + 5.2, y0 + 3.4)):
        n += 1 if poner(M["barril"], *L(lx, ly), random.uniform(0, 360)) else 0
    n += 1 if poner(M["cubo"], *L(x0 + 6, y0 + 2.5), random.uniform(0, 360)) else 0

    # Lena contra la pared de la casa y troncos sueltos
    for i, ly in enumerate((-3.0, 0.5, 4.0)):
        n += 1 if poner(M["lena"][i % 3], *L(-casa_x - 2.5, ly), yaw + 90.0 + random.uniform(-6, 6)) else 0
    for _ in range(6):
        n += 1 if poner(random.choice(M["troncos"]), *L(-casa_x - 6 + random.uniform(-2, 2), random.uniform(-6, 6)),
                        random.uniform(0, 360), inclinar=0.8) else 0

    # Patio: mesa, cajas, barriles, carretilla, tablas
    sur = casa_y + 4.0
    n += 1 if poner(M["mesa"], *L(-3, sur + 2), yaw + random.uniform(-10, 10)) else 0
    n += 1 if poner(M["mesita"], *L(3.5, sur + 1), yaw + random.uniform(-20, 20)) else 0
    n += 1 if poner(M["carretilla"], *L(6, sur + 4), yaw + 35.0, inclinar=0.6) else 0
    for i in range(5):
        n += 1 if poner(random.choice(M["cajas"]), *L(casa_x + 1.5 + (i % 3) * 1.1, -casa_y + 1.0 + (i // 3) * 1.2),
                        yaw + random.uniform(-15, 15)) else 0
    for i in range(3):
        n += 1 if poner(M["barril"], *L(casa_x + 1.5 + i * 0.9, casa_y + 1.5), random.uniform(0, 360)) else 0
    for i in range(2):
        n += 1 if poner(M["tablas"][i], *L(-casa_x - 1.0, -casa_y - 3 - i * 1.5), yaw + 90.0, inclinar=0.5) else 0
    return n


def main():
    random.seed(17201305)
    args = hc.argumentos()
    px = args.get("px", [1720, 1305])
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    hc.borrar_por_etiqueta(ETIQUETA)
    esq = None
    for a in hc.actores().get_all_level_actors():
        n = a.get_class().get_name()
        if n == "Landscape" and esq is None:
            l = a.get_actor_location()
            esq = (l.x, l.y)
        # Los rayos solo deben chocar con el terreno y el agua (no con arboles ni piedras sueltas)
        if "Landscape" not in n and "Water" not in n:
            _ignorar.append(a)
    esq = esq or (-2500000.0, -1900000.0)
    centro = (esq[0] + px[0] * CM_POR_PX, esq[1] + px[1] * CM_POR_PX)
    total = 0
    for k, ((dx, dy), yaw) in enumerate(GRANJAS, 1):
        (x, y), desnivel = buscar_sitio_llano(centro[0] + dx * 100.0, centro[1] + dy * 100.0)
        n = granja(x, y, yaw, k)
        r = suelo(x, y)
        hc.informar("Granja %d: %d objetos en (%.0f, %.0f, %.0f), desnivel %.1f m" % (k, n, x, y, r[0].z if r else 0, desnivel / 100.0))
        total += n
    hc.informar("Granjas colocadas: %d objetos" % total)
    hc.guardar_todo()


main()
hc.terminar()
