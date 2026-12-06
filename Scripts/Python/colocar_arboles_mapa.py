"""Planta los arboles de todo el Gran Continente en L_GranContinente.

Lee SourceAssets/GranContinente/generado/arboles/arboles.json (lo crea Tools/arboles_mapa.py) y crea un
actor AArbolesCelda por trozo de 2 x 2 km, con todas sus copias como instancias (C++: Source/Historia/ArbolesCelda).
Se puede repetir: borra antes los actores con la etiqueta ArbolesMapa.

Argumentos (JSON, opcionales): {"solo_celdas": ["12_9"], "colision": true}
"""

import json
import math
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
ETIQUETA = "ArbolesMapa"
DATOS = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado", "arboles", "arboles.json")

# especie -> (carpeta en Unreal, filtro de nombre o None, es_arbol)
# es_arbol: con colision y visible de lejos; si no, arbusto (sin colision, desaparece antes).
PH = "/Game/Assets/PolyHaven/"
ESPECIES = {
    "fir_tree_01": (PH + "fir_tree_01", None, True),
    "fir_sapling_medium": (PH + "fir_sapling_medium", None, True),
    "pine_sapling_medium": (PH + "pine_sapling_medium", None, True),
    "jacaranda_tree": (PH + "jacaranda_tree", None, True),
    "tree_small_02": (PH + "tree_small_02", None, True),
    "island_tree_01": (PH + "island_tree_01", None, True),
    "island_tree_02": (PH + "island_tree_02", None, True),
    "island_tree_03": (PH + "island_tree_03", None, True),
    "searsia_burchellii": (PH + "searsia_burchellii", None, True),
    "searsia_lucida": (PH + "searsia_lucida", None, False),
    "dead_tree_trunk": (PH + "dead_tree_trunk", None, True),
    "dead_tree_trunk_02": (PH + "dead_tree_trunk_02", None, True),
    "quiver_tree_01": (PH + "quiver_tree_01", None, True),
    "quiver_tree_02": (PH + "quiver_tree_02", None, True),
    "shrub_01": (PH + "shrub_01", None, False),
    "shrub_02": (PH + "shrub_02", None, False),
    "pine_tree_01": (PH + "pine_tree_01", None, True),
    "fir_sapling": (PH + "fir_sapling", None, False),
    "pine_sapling_small": (PH + "pine_sapling_small", None, False),
    "othonna_cerarioides": (PH + "othonna_cerarioides", None, False),
    "wild_rooibos_bush": (PH + "wild_rooibos_bush", None, False),
    "shrub_03": (PH + "shrub_03", None, False),
    "shrub_04": (PH + "shrub_04", None, False),
    "dead_quiver_trunk": (PH + "dead_quiver_trunk", None, False),
    "tree_stump_01": (PH + "tree_stump_01", None, False),
    "BlackAlder": ("/Game/Assets/Fab/BlackAlder", "Forest_", True),
    "EuropeanBeech": ("/Game/EuropeanBeech/Geometry/SimpleWind", "Forest_", True),
}
# Arboles Megaplant de Fab (2026-12-05): mallas con esqueleto cuyas hojas son un ensamblado Nanite. Se plantan con
# AArbolesCelda.AnadirInstanciasEsqueleto (necesita r.Nanite.Foliage=1). Se usan las variantes A, B, C... de cada uno.
MP = "/Game/Megaplant_Library/"
MEGAPLANT = {
    "Yoshino_Cherry": MP + "Tree_Yoshino_Cherry", "Norway_Maple": MP + "Tree_Norway_Maple",
    "Silver_Birch": MP + "Tree_Silver_Birch", "Norway_Spruce": MP + "Tree_Norway_Spruce",
    "Baltic_Pine": MP + "Tree_Baltic_Pine", "Japanese_Cypress": MP + "Tree_Japanese_Cypress",
    "Goat_Willow": MP + "Tree_Goat_Willow", "European_Aspen": MP + "Tree_European_Aspen",
    "Aleppo_Pine": MP + "Tree_Aleppo_Pine", "Hornbeam": MP + "Tree_Hornbeam",
}
MEGAPLANT_QUITAR = {"European_Aspen": ("_D",)}  # variantes que no valen (el chopo D es una ramita de 1 m)
for _e, _c in MEGAPLANT.items():
    ESPECIES[_e] = (_c, None, _e != "European_Aspen")
# Rocas sueltas (Tools/arboles_mapa.py, tabla ROCAS): con colision y Nanite
ROCAS = ["rock_09", "rock_07", "rock_moss_set_01", "rock_moss_set_02", "boulder_01", "namaqualand_boulder_02",
         "namaqualand_boulder_04", "stone_01"]
for _r in ROCAS:
    ESPECIES[_r] = (PH + _r, None, True)
DIST_ROCA = (60000.0, 80000.0)
# Distancias (cm) a las que empiezan a desvanecerse y desaparecen (tambien cuentan desde el aire, al planear)
DIST_ARBOL = (130000.0, 150000.0)  # igual que REALES_M de arboles_lejanos.py
DIST_ARBUSTO = (35000.0, 45000.0)
# Tamano extra por especie, para alturas reales (medidas de los modelos con Scripts/Python/_medir_arboles.py):
# pino y abeto adultos 18-25 m, pinos y abetos jovenes 10-15 m, cerezo (jacaranda) ~10 m, jungla 10-20 m,
# acacias de sabana 4-6 m, arboles del desierto 3-5 m, arbustos ~1 m (los modelos de matas miden 20-40 cm).
TAMANO = {"fir_tree_01": 1.35, "fir_sapling_medium": 1.6, "pine_sapling_medium": 1.4, "jacaranda_tree": 0.5,
          "tree_small_02": 2.0, "island_tree_01": 3.0, "island_tree_02": 3.8, "island_tree_03": 4.5,
          "searsia_burchellii": 1.9, "searsia_lucida": 1.4, "dead_tree_trunk": 1.4, "dead_tree_trunk_02": 1.4,
          "quiver_tree_01": 1.7, "quiver_tree_02": 2.4, "shrub_01": 3.0, "shrub_02": 1.1, "BlackAlder": 1.0,
          "pine_tree_01": 1.2, "fir_sapling": 1.6, "pine_sapling_small": 1.6, "othonna_cerarioides": 1.2,
          "wild_rooibos_bush": 2.5, "shrub_03": 3.0, "shrub_04": 3.5, "dead_quiver_trunk": 1.0, "tree_stump_01": 1.0}

# En cuestas (2026-12-04): cada arbol se inclina una parte de la pendiente (0 = recto, 1 = pegado al suelo)
# y se baja lo que sube el suelo en el radio de su base, para que el lado de abajo no quede en el aire.
INCLINA_ARBOL = 0.12
INCLINA_ARBUSTO = 0.5
INCLINA_ROCA = 0.8
INCLINA = {"island_tree_01": 0.45, "island_tree_02": 0.45, "island_tree_03": 0.45, "searsia_burchellii": 0.35, "tree_small_02": 0.2, "dead_tree_trunk": 0.6, "dead_tree_trunk_02": 0.6,
           "dead_quiver_trunk": 0.6, "tree_stump_01": 0.7}
RADIO_BASE_CM = {"searsia_burchellii": 60.0, "BlackAlder": 45.0, "EuropeanBeech": 45.0, "Hornbeam": 35.0,
                 "Japanese_Cypress": 40.0, "Goat_Willow": 35.0, "island_tree_01": 75.0, "island_tree_02": 75.0,
                 "island_tree_03": 75.0}
RADIO_BASE_DEF = 25.0  # cm, radio del tronco con tamano 1
RADIO_ROCA = 50.0      # cm, para hundir algo las rocas en cuesta (antes se quedaban con un lado en el aire)
# Lo maximo que se hunde un arbol en cuesta (cm). Los de raices anchas (island_tree) necesitan mas.
BAJADA_MAX = {"island_tree_01": 450.0, "island_tree_02": 450.0, "island_tree_03": 450.0}
BAJADA_MAX_DEF = 150.0


def rotacion_cuesta(sx, sy, inclina, giro):
    """Rotacion con giro (grados) e inclinada 'inclina' veces la pendiente (sx, sy = subida en m/m)."""
    if inclina <= 0.0 or (sx == 0.0 and sy == 0.0):
        return unreal.Rotator(roll=0.0, pitch=0.0, yaw=giro)
    nx, ny, nz = -sx * inclina, -sy * inclina, 1.0
    largo = math.sqrt(nx * nx + ny * ny + nz * nz)
    eje_z = unreal.Vector(nx / largo, ny / largo, nz / largo)
    adelante = unreal.Vector(math.cos(math.radians(giro)), math.sin(math.radians(giro)), 0.0)
    return unreal.MathLibrary.make_rot_from_zx(eje_z, adelante)


def mallas_megaplant(esp, carpeta):
    """Las variantes con esqueleto (Tree_X_01_A, _B...) de un Megaplant, sin las piezas de /Instances/."""
    eal = unreal.EditorAssetLibrary
    quitar = MEGAPLANT_QUITAR.get(esp, ())
    mallas = []
    for ruta in sorted(eal.list_assets(carpeta, recursive=True, include_folder=False)):
        if "/Instances/" in ruta or any(ruta.endswith(q + "." + ruta.split(".")[-1].split("/")[-1]) for q in quitar):
            continue
        if str(eal.find_asset_data(ruta).asset_class_path.asset_name) == "SkeletalMesh":
            nombre = ruta.split(".")[-1]
            if not any(nombre.endswith(q) for q in quitar):
                mallas.append(eal.load_asset(ruta))
    return mallas


def mallas_especie(carpeta, filtro):
    mallas = hc.mallas_en_carpeta(carpeta)
    # Algunos modelos traen sus niveles de detalle como mallas sueltas (_LOD1, _LOD2): solo vale la LOD0
    mallas = [m for m in mallas if not any(s in m.get_name() for s in ("_LOD1", "_LOD2", "_LOD3"))]
    if filtro:
        mallas = [m for m in mallas if filtro in m.get_name()]
        pp = [m for m in mallas if m.get_name().endswith("_PP")]  # con viento (Pivot Painter) si existe
        mallas = pp or mallas
    return mallas


def main():
    args = hc.argumentos()
    if not os.path.exists(DATOS):
        hc.error("Falta %s. Ejecuta antes: python Tools/arboles_mapa.py" % DATOS)
        return
    clase = hc.clase_cpp("ArbolesCelda")
    if not clase:
        hc.error("Falta la clase C++ ArbolesCelda: compila el proyecto (Tools/Compilar.ps1).")
        return
    with open(DATOS, encoding="utf-8") as f:
        datos = json.load(f)
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    land = None
    for a in hc.actores().get_all_level_actors():
        if isinstance(a, unreal.Landscape):
            land = a
            break
    if not land:
        hc.error("No hay landscape en el nivel. Ejecuta antes gran_continente.py")
        return
    esq = land.get_actor_location()

    mallas = {}
    for esp, (carpeta, filtro, _) in ESPECIES.items():
        mallas[esp] = mallas_megaplant(esp, carpeta) if esp in MEGAPLANT else mallas_especie(carpeta, filtro)
        if esp in ROCAS:
            for m in mallas[esp]:
                ajustes = m.get_editor_property("nanite_settings")
                if not ajustes.enabled:
                    ajustes.enabled = True
                    m.set_editor_property("nanite_settings", ajustes)
                    unreal.EditorAssetLibrary.save_loaded_asset(m)
        if not mallas[esp]:
            hc.informar("Aviso: sin mallas para %s en %s (esa especie se salta)" % (esp, carpeta))

    choques_mp = {}
    for esp in MEGAPLANT:
        for m in mallas.get(esp) or []:
            ruta = "/Game/Assets/Fab/MegaplantChoque/SM_Choque_" + m.get_name()
            if unreal.EditorAssetLibrary.does_asset_exist(ruta):
                choques_mp[m.get_name()] = unreal.EditorAssetLibrary.load_asset(ruta)
    hc.informar("Mallas de choque de Megaplant: %d" % len(choques_mp))

    solo = set(args.get("solo_celdas", []))
    if solo:
        # Solo se rehacen esas celdas: se borran sus actores y el resto del mapa no se toca
        nombres = set("Arboles_%s" % c for c in solo)
        for a in hc.actores().get_all_level_actors():
            if ETIQUETA in [str(t) for t in a.tags] and a.get_actor_label() in nombres:
                hc.actores().destroy_actor(a)
    else:
        hc.borrar_por_etiqueta(ETIQUETA)
    colision = bool(args.get("colision", True))
    total = 0
    n_celdas = 0
    celda_cm = datos["celda_cm"]
    for clave, especies in sorted(datos["celdas"].items()):
        if solo and clave not in solo:
            continue
        cx, cy = (int(v) for v in clave.split("_"))
        centro = unreal.Vector(esq.x + (cx + 0.5) * celda_cm, esq.y + (cy + 0.5) * celda_cm, 0.0)
        actor = hc.crear_actor(clase, centro, None, ETIQUETA, "GranContinente/Arboles", "Arboles_%s" % clave)
        if not actor:
            continue
        try:
            actor.set_editor_property("is_spatially_loaded", False)
        except Exception:  # noqa: BLE001
            pass
        for esp, puntos in especies.items():
            lista = mallas.get(esp) or []
            if not lista:
                continue
            es_arbol = ESPECIES[esp][2]
            dist = DIST_ROCA if esp in ROCAS else (DIST_ARBOL if es_arbol else DIST_ARBUSTO)
            por_malla = [[] for _ in lista]
            k = TAMANO.get(esp, 1.0)
            roca = esp in ROCAS
            f_incl = INCLINA_ROCA if roca else INCLINA.get(esp, INCLINA_ARBOL if es_arbol else INCLINA_ARBUSTO)
            radio = RADIO_ROCA if roca else RADIO_BASE_CM.get(esp, RADIO_BASE_DEF)
            bajada_max = BAJADA_MAX.get(esp, BAJADA_MAX_DEF)
            for i, p in enumerate(puntos):
                sx, sy = (p[5] / 1000.0, p[6] / 1000.0) if len(p) > 6 else (0.0, 0.0)
                rot = rotacion_cuesta(sx, sy, f_incl, float(p[3]))
                if roca:  # rocas algo ladeadas ademas de seguir la cuesta
                    ladeo = (i * 37) % 21 - 10.0
                    rot = unreal.MathLibrary.compose_rotators(unreal.Rotator(roll=ladeo, pitch=-ladeo * 0.6, yaw=0.0), rot)
                # Lo que el suelo baja en el radio de la base, menos lo que ya compensa la inclinacion
                bajada = math.hypot(sx, sy) * (1.0 - f_incl) * min(radio * p[4] * k, bajada_max)
                t = unreal.Transform(unreal.Vector(esq.x + p[0], esq.y + p[1], p[2] - 15.0 * k - bajada),
                                     rot, unreal.Vector(p[4] * k, p[4] * k, p[4] * k))
                por_malla[i % len(lista)].append(t)
            for malla, ts in zip(lista, por_malla):
                if not ts:
                    continue
                if esp in MEGAPLANT:
                    choque = radio if (colision and es_arbol and not roca) else 0.0
                    # Choque preciso del tronco (Scripts/Python/choques_arboles.py); si no existe, un cilindro
                    malla_choque = choques_mp.get(malla.get_name()) if choque > 0 else None
                    actor.anadir_instancias_esqueleto(malla, ts, dist[0], dist[1], choque, 400.0, malla_choque)
                else:
                    actor.anadir_instancias(malla, ts, dist[0], dist[1], colision and es_arbol)
                total += len(ts)
        n_celdas += 1
        if n_celdas % 25 == 0:
            hc.informar("  %d trozos, %d arboles..." % (n_celdas, total))
    hc.informar("Arboles colocados: %d en %d trozos de %.0f km" % (total, n_celdas, celda_cm / 100000.0))
    hc.guardar_todo()


main()
hc.terminar()
