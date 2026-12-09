"""Construye los rincones naturales de lugares_naturales.json: un solo actor (AArbolesCelda) por lugar con sus rocas, troncos y plantas.

No cambia el terreno ni los caminos. Todo se apoya con rayos en el punto mas bajo de su base, para que nada flote. Se puede repetir.
Modelos: Megascans y Megaplant ya instalados (Fab) y Poly Haven (CC0).
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/naturaleza_lugares.py
"""

import json
import math
import os
import random
import sys

import unreal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402
from naturaleza_comun import EAL, RAIZ  # noqa: E402

MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
ETIQUETA = "HISTORIA_LugaresNaturales"
A3 = "/Game/Megascans/3D_Assets/"
PH = "/Game/Assets/PolyHaven/"


def serie(carpeta, n, formato="_%02d"):
    c = carpeta.rstrip("/").rsplit("/", 1)[1]
    return ["%s/SM_%s%s" % (carpeta, c, formato % i) for i in n]


# Solo rocas que ya son grandes para las piezas grandes (una piedra de 30 cm ampliada a 8 m se ve borrosa)
GRANITO = [A3 + "RockGranite/SM_RockGranite_02", A3 + "RockGranite/SM_RockGranite_03", A3 + "QuarryCliff/SM_QuarryCliff_06"]
PILAR = [A3 + "IcelandicBoulder/SM_IcelandicBoulder", A3 + "IcelandicBoulder/SM_IcelandicBoulder_01"]   # estiradas en alto: menhires
ISLANDIA = [A3 + "IcelandicBoulder/SM_IcelandicBoulder", A3 + "IcelandicBoulder/SM_IcelandicBoulder_01"]
DESIERTO = [PH + "namaqualand_boulder_02/namaqualand_boulder_02_1k", PH + "namaqualand_boulder_04/namaqualand_boulder_04_1k"]
BASALTO = serie(A3 + "VolcanicDolerite", range(1, 7))
TRONCO, TOCON, RAIZ_ = PH + "dead_tree_trunk_02/dead_tree_trunk_02_LOD0", PH + "tree_stump_02/tree_stump_02_1k", PH + "root_cluster_01/root_cluster_01_1k"

# Cada tipo: lista de (modelos, cuantos, distancia al centro en m, medida mayor en m, estirar en altura, inclinar grados, hundir parte de su alto)
RECETAS = {
    "corro_rocas": [(PILAR, (1, 1), (0, 0), (4.5, 5.5), 2.2, 4, 0.12), (PILAR, (5, 7), (6, 9), (2.4, 3.4), 2.0, 6, 0.15), (ISLANDIA, (2, 3), (6, 10), (1.8, 3.0), 1.0, 15, 0.25),
                    (GRANITO, (6, 10), (4, 12), (0.6, 1.5), 1.0, 25, 0.25)],
    "agujas_hielo": [(PILAR, (3, 5), (0, 6), (4.5, 7), 2.4, 7, 0.12), (ISLANDIA, (4, 6), (5, 11), (2.0, 4.0), 1.2, 15, 0.25), (GRANITO, (5, 9), (4, 13), (0.6, 1.6), 1.0, 25, 0.25)],
    "agujas_arenisca": [(DESIERTO, (2, 3), (0, 6), (6, 9), 1.7, 6, 0.16), (DESIERTO, (5, 8), (6, 12), (2.0, 4.0), 1.1, 12, 0.25), (DESIERTO, (6, 10), (4, 14), (0.6, 1.5), 1.0, 25, 0.25)],
    "basalto": [(BASALTO, (3, 4), (0, 6), (6, 10), 2.0, 8, 0.16), (BASALTO, (6, 9), (5, 12), (1.8, 4.0), 1.1, 16, 0.25), (BASALTO, (6, 10), (4, 14), (0.5, 1.4), 1.0, 25, 0.25)],
    "rocas_orilla": [(ISLANDIA, (2, 3), (0, 5), (4.5, 7.0), 0.9, 12, 0.28), (GRANITO + ISLANDIA, (6, 9), (3, 12), (1.0, 2.6), 0.9, 18, 0.3), (GRANITO, (8, 12), (3, 15), (0.4, 1.1), 0.9, 25, 0.3)],
    "tronco_gigante": [([TRONCO], (1, 1), (0, 0), (13, 17), 1.0, 0, 0.16), ([TRONCO], (1, 2), (5, 8), (4, 6), 1.0, 0, 0.18), ([TOCON], (2, 3), (6, 10), (1.6, 2.6), 1.0, 5, 0.08),
                       ([RAIZ_], (1, 2), (4, 8), (3.5, 5.5), 1.0, 5, 0.2)],
    "arbol_anciano": [([RAIZ_], (4, 5), (1.6, 2.6), (4.0, 5.5), 1.0, 6, 0.3), (GRANITO, (3, 5), (5, 10), (0.8, 2.0), 1.0, 20, 0.3)],
}
# Arbol anciano: el modelo mas grande de cada bioma, a mas tamano que ningun otro del bosque
ANCIANOS = {"cerezos": "Tree_Yoshino_Cherry", "montana_oeste": "Tree_Hornbeam"}
_mallas = {}


def malla(ruta):
    if ruta not in _mallas:
        m = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else None
        if not m and ruta.startswith(PH):                          # el nombre cambia segun como importe el FBX
            otras = [x for x in hc.mallas_en_carpeta(ruta.rsplit("/", 1)[0]) if "_LOD1" not in x.get_name() and "_LOD2" not in x.get_name() and "_LOD3" not in x.get_name()]
            m = otras[0] if otras else None
        if not m:
            hc.informar("Aviso: falta " + ruta)
        _mallas[ruta] = m
    return _mallas[ruta]


def anciano(bioma):
    carpeta = "/Game/Megaplant_Library/" + ANCIANOS.get(bioma, "Tree_Hornbeam")
    mejor, alto = None, 0
    for r in EAL.list_assets(carpeta, recursive=True, include_folder=False):
        if "/Instances/" in r or str(EAL.find_asset_data(r).asset_class_path.asset_name) != "SkeletalMesh":
            continue
        a = EAL.load_asset(r)
        if a:
            h = a.get_bounds().box_extent.z
            if h > alto:
                mejor, alto = a, h
    return mejor, alto * 2


def apoyo(x, y, radio):
    """Punto mas bajo del suelo en la huella de la pieza."""
    zs = []
    for k in range(9):
        a = k * math.pi / 4
        r = 0 if k == 8 else radio
        g = hc.trazar_suelo(x + r * math.cos(a), y + r * math.sin(a))
        if g:
            zs.append(g[0].z)
    return min(zs) if len(zs) == 9 else None


def construir(clase, q, esq):
    azar = random.Random(q["semilla"])
    cx, cy = esq.x + q["x"] * 100, esq.y + q["y"] * 100
    z = apoyo(cx, cy, 100)
    if z is None:
        hc.informar("Aviso: sin suelo en %s" % q)
        return 0
    actor = hc.crear_actor(clase, unreal.Vector(cx, cy, z), None, ETIQUETA, "GranContinente/LugaresNaturales", "Natural_%s_%d" % (q["tipo"], q["semilla"] % 10000))
    actor.set_editor_property("is_spatially_loaded", False)
    grupos, n = {}, 0
    if q["tipo"] == "arbol_anciano":
        m, alto = anciano(q["bioma"])
        if m:
            # Mas ancho que alto: tronco grueso y copa enorme, como un arbol de siglos
            esc = azar.uniform(2600, 3000) / alto
            ancho = esc * azar.uniform(1.6, 1.9)
            t = unreal.Transform(unreal.Vector(cx, cy, apoyo(cx, cy, 130) - 40), unreal.Rotator(0, 0, azar.uniform(0, 360)), unreal.Vector(ancho, ancho, esc))
            choque = "/Game/Assets/Fab/MegaplantChoque/SM_Choque_" + m.get_name()
            actor.anadir_instancias_esqueleto(m, [t], 140000.0, 160000.0, 60.0, 800.0, EAL.load_asset(choque) if EAL.does_asset_exist(choque) else None)
            n += 1
    ocupado = []
    for modelos, cuantos, dist, medida, estirar, inclinar, hundir in RECETAS[q["tipo"]]:
        for _ in range(azar.randint(*cuantos)):
            m = malla(azar.choice(modelos))
            if not m:
                continue
            caja = m.get_bounding_box()
            lados = (caja.max.x - caja.min.x, caja.max.y - caja.min.y, caja.max.z - caja.min.z)
            esc = azar.uniform(*medida) * 100 / max(lados)
            radio = max(lados[0], lados[1]) * esc * 0.5
            for _intento in range(12):
                a, r = azar.uniform(0, 2 * math.pi), azar.uniform(*dist) * 100
                x, y = cx + r * math.cos(a), cy + r * math.sin(a)
                if all(math.hypot(x - o[0], y - o[1]) > (radio + o[2]) * 0.62 for o in ocupado):
                    break
            else:
                continue
            base = apoyo(x, y, radio * 0.6)
            if base is None:
                continue
            ocupado.append((x, y, radio))
            e = unreal.Vector(esc, esc, esc * estirar)
            rot = unreal.Rotator(roll=azar.uniform(-inclinar, inclinar), pitch=azar.uniform(-inclinar, inclinar), yaw=azar.uniform(0, 360))
            zc = base - caja.min.z * esc * estirar - hundir * lados[2] * esc * estirar
            grupos.setdefault(m, []).append(unreal.Transform(unreal.Vector(x, y, zc), rot, e))
            n += 1
    for m, lista in grupos.items():
        lejos = 60000.0 if max((t.scale3d.x for t in lista)) * m.get_bounds().sphere_radius > 250 else 20000.0
        actor.anadir_instancias(m, lista, lejos * 0.85, lejos, True)
    return n


def main():
    clase = hc.clase_cpp("ArbolesCelda")
    with open(os.path.join(RAIZ, "SourceAssets", "GranContinente", "lugares_naturales.json"), encoding="utf-8") as f:
        lista = json.load(f)
    if not hc.abrir_mapa(MAPA):
        return
    esq = next(a for a in hc.actores().get_all_level_actors() if isinstance(a, unreal.Landscape)).get_actor_location()
    hc.borrar_por_etiqueta(ETIQUETA)
    cuenta = {}
    for q in lista:
        cuenta[q["tipo"]] = cuenta.get(q["tipo"], 0) + construir(clase, q, esq)
    hc.informar("Lugares naturales: %d, piezas %s" % (len(lista), cuenta))
    hc.guardar_todo()


main()
hc.terminar()
