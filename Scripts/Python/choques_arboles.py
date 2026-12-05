"""Choque preciso de los troncos: el personaje rodea y toca el tronco, sin atravesarlo y sin cajas enormes.

Para cada modelo de arbol mira su corteza de verdad (los triangulos del material de corteza; sin hojas) en la
parte baja del arbol y la corta en rodajas de abajo arriba. En cada rodaja pone una capsula vertical con el
centro y el grosor del tronco a esa altura. Asi el choque sigue al tronco aunque este torcido o inclinado, y
abajo se ensancha con las raices (arboles de raices anchas).
  - Arboles normales (Poly Haven, Black Alder, European Beech): cambia el choque de la propia malla.
  - Arboles Megaplant (con esqueleto, no admiten choque por copia): crea una malla invisible por variante,
    /Game/Assets/Fab/MegaplantChoque/SM_Choque_<variante>, con esas capsulas. colocar_arboles_mapa.py la usa.
    (Esa carpeta no va a Git: cada PC la crea; lo llama Tools/PrepararArboles.ps1.)
Se puede repetir. Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/choques_arboles.py -Modo Commandlet
"""

import math
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

PH = "/Game/Assets/PolyHaven/"
# Arboles con tronco de malla normal: (carpeta, filtro de nombre)
NORMALES = {e: (PH + e, None) for e in (
    "fir_tree_01", "fir_sapling_medium", "pine_sapling_medium", "jacaranda_tree", "tree_small_02", "island_tree_01",
    "island_tree_02", "island_tree_03", "searsia_burchellii", "dead_tree_trunk", "dead_tree_trunk_02",
    "quiver_tree_01", "quiver_tree_02", "pine_tree_01")}
NORMALES["BlackAlder"] = ("/Game/Assets/Fab/BlackAlder", "Forest_")
NORMALES["EuropeanBeech"] = ("/Game/EuropeanBeech/Geometry/SimpleWind", "Forest_")
MP = "/Game/Megaplant_Library/"
MEGAPLANT = ["Yoshino_Cherry", "Norway_Maple", "Silver_Birch", "Norway_Spruce", "Baltic_Pine", "Japanese_Cypress",
             "Goat_Willow", "Aleppo_Pine", "Hornbeam"]
CARPETA_CHOQUE = "/Game/Assets/Fab/MegaplantChoque"

CORTEZA = ("bark", "trunk", "wood", "corteza", "tronco", "stem", "log")
HOJAS = ("leaf", "leaves", "foliage", "needle", "twig", "frond", "flower", "blossom", "billboard", "card", "atlas")
TROZO_ALTO = 0.33        # parte del arbol (desde abajo) que lleva choque
RODAJAS = (0.0, 0.05, 0.12, 0.2, 0.27, 0.33)  # cortes, en partes de la altura del arbol
MAX_PUNTOS = 250000


def _q(lib, *nombres):
    for n in nombres:
        f = getattr(lib, n, None)
        if f:
            return f
    raise AttributeError("%s: no tiene %s" % (lib.__name__, nombres))


def _lista_a_array():
    """Funcion de GeometryScript que pasa una lista de vectores a un array (su clase cambia de nombre)."""
    for n in dir(unreal):
        if n.startswith("GeometryScript"):
            f = getattr(getattr(unreal, n), "convert_vector_list_to_array", None)
            if f:
                return f
    raise AttributeError("no encuentro convert_vector_list_to_array")


A_ARRAY = None


def _lod(skeletal):
    """Un nivel de detalle algo reducido: basta para el tronco y gasta mucha menos memoria."""
    lod = unreal.GeometryScriptMeshReadLOD()
    try:
        if skeletal:  # los Megaplant son enormes: su segundo nivel de detalle
            lod.set_editor_property("lod_type", unreal.GeometryScriptLODType.RENDER_DATA)
            lod.set_editor_property("lod_index", 1)
    except Exception:  # noqa: BLE001
        pass
    return lod


def _resultado(r):
    """Algunas funciones de GeometryScript devuelven (valor, extra): se queda con el valor."""
    return r[0] if isinstance(r, tuple) else r


def nombres_materiales(malla):
    """Nombre (slot + material) de cada material de la malla, en el orden de sus identificadores."""
    salida = []
    if isinstance(malla, unreal.StaticMesh):
        for m in malla.get_editor_property("static_materials"):
            mi = m.get_editor_property("material_interface")
            salida.append(("%s %s" % (m.get_editor_property("material_slot_name"), mi.get_name() if mi else "")).lower())
    else:
        for m in malla.get_editor_property("materials"):
            mi = m.get_editor_property("material_interface")
            salida.append(("%s %s" % (m.get_editor_property("material_slot_name"), mi.get_name() if mi else "")).lower())
    return salida


def puntos_corteza(malla):
    """Vertices (x, y, z) de la corteza del modelo, en su propio espacio."""
    dm = unreal.DynamicMesh()
    au = unreal.GeometryScript_AssetUtils
    global A_ARRAY
    if A_ARRAY is None:
        A_ARRAY = _lista_a_array()
    opciones = unreal.GeometryScriptCopyMeshFromAssetOptions()
    esq = not isinstance(malla, unreal.StaticMesh)
    copiar = au.copy_mesh_from_skeletal_mesh if esq else au.copy_mesh_from_static_mesh
    r = copiar(malla, dm, opciones, _lod(esq))
    dm = _resultado(r) or dm
    if dm.get_triangle_count() == 0:  # ese nivel no existe: el normal
        r = copiar(malla, dm, opciones, unreal.GeometryScriptMeshReadLOD())
        dm = _resultado(r) or dm
    mats = nombres_materiales(malla)
    corteza = [i for i, n in enumerate(mats) if any(c in n for c in CORTEZA)]
    quitar = [i for i in range(len(mats)) if i not in corteza] if corteza else \
        [i for i, n in enumerate(mats) if any(h in n for h in HOJAS)]
    if len(quitar) >= len(mats):
        quitar = []
    for i in quitar:
        unreal.GeometryScript_Materials.delete_triangles_by_material_id(dm, i)
    try:
        _q(unreal.GeometryScript_MeshRepair, "remove_unused_vertices")(dm)
    except Exception:  # noqa: BLE001
        pass
    r = unreal.GeometryScript_MeshQueries.get_all_vertex_positions(dm, True)
    lista = next(x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, unreal.GeometryScriptVectorList))
    pos = A_ARRAY(lista)
    paso = max(1, len(pos) // MAX_PUNTOS)
    pts = []
    for i in range(0, len(pos), paso):
        p = pos[i]
        pts.append((p.x, p.y, p.z))
    del pos, lista
    try:
        dm.reset()
    except Exception:  # noqa: BLE001
        pass
    return pts, [mats[i] for i in corteza] if corteza else "(sin material de corteza; sin hojas)"


def percentil(valores, p):
    if not valores:
        return 0.0
    v = sorted(valores)
    return v[min(len(v) - 1, int(p * (len(v) - 1)))]


def nucleo(capa, cx, cy, r):
    """Centro y radio del tronco en una rodaja: se encoge hacia el grupo de puntos mas apretado (el tronco),
    dejando fuera las ramas y las hojas, que estan mas sueltas y lejos."""
    for _ in range(8):
        cerca = [(x, y) for x, y in capa if (x - cx) ** 2 + (y - cy) ** 2 <= r * r]
        if len(cerca) < 8:
            return None
        cx = percentil([p[0] for p in cerca], 0.5)
        cy = percentil([p[1] for p in cerca], 0.5)
        nuevo = percentil([math.hypot(x - cx, y - cy) for x, y in cerca], 0.6) * 1.6
        if nuevo >= r * 0.97:
            break
        r = nuevo
    cerca = [(x, y) for x, y in capa if (x - cx) ** 2 + (y - cy) ** 2 <= r * r]
    if len(cerca) < 8:
        return None
    return cx, cy, percentil([math.hypot(x - cx, y - cy) for x, y in cerca], 0.85)


def capsulas(pts, alto_total, z0):
    """Lista de (cx, cy, cz, radio, largo) para las rodajas del tronco, siguiendolo de abajo arriba."""
    rodajas = []
    for k in range(len(RODAJAS) - 1):
        za = z0 + RODAJAS[k] * alto_total
        zb = z0 + RODAJAS[k + 1] * alto_total
        rodajas.append((za, zb, [(x, y) for x, y, z in pts if za <= z < zb]))
    base = rodajas[0][2]
    if len(base) < 8:
        return []
    cx = percentil([p[0] for p in base], 0.5)
    cy = percentil([p[1] for p in base], 0.5)
    r = alto_total * 0.15
    salida = []
    tope = alto_total * 0.04 + 15.0  # ningun tronco mas gordo que esto (arboles de varios troncos juntos)
    for k, (za, zb, capa) in enumerate(rodajas):
        n = nucleo(capa, cx, cy, r)
        if not n:
            if not salida:
                break
            n = (cx, cy, salida[-1][4])  # rodaja con pocos puntos: sigue el tronco de la de abajo
        cx, cy, radio = n
        radio = min(radio, tope)
        salida.append([cx, cy, za, zb, radio, capa])
        r = radio * 2.5 + alto_total * 0.01  # la siguiente rodaja busca cerca de esta
    if not salida:
        return []
    # Raices: la rodaja de abajo se ensancha con lo que haya alrededor (hasta 3 veces el tronco)
    if len(salida) > 1:
        tronco = salida[1][4]
        bx, by, _, _, rb, capa = salida[0]
        lejos = [math.hypot(x - bx, y - by) for x, y in capa if math.hypot(x - bx, y - by) <= tronco * 3.0]
        if lejos:
            salida[0][4] = min(max(rb, min(percentil(lejos, 0.75), tronco * 3.0)), tope * 1.6)
    caps = []
    for cx, cy, za, zb, radio, _ in salida:
        caps.append((cx, cy, (za + zb) * 0.5, max(radio, 3.0), max(zb - za, 1.0)))
    return caps


def poner_capsulas(malla, caps):
    bs = malla.get_editor_property("body_setup")
    if not bs:
        return False
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    ag = bs.get_editor_property("agg_geom")
    elems = []
    for cx, cy, cz, r, largo in caps:
        e = unreal.KSphylElem()
        e.set_editor_property("center", unreal.Vector(cx, cy, cz))
        e.set_editor_property("radius", r)
        e.set_editor_property("length", largo)  # parte recta; las semiesferas solapan con la rodaja vecina
        elems.append(e)
    ag.set_editor_property("sphyl_elems", elems)
    ag.set_editor_property("convex_elems", [])
    ag.set_editor_property("box_elems", [])
    ag.set_editor_property("sphere_elems", [])
    bs.set_editor_property("agg_geom", ag)
    malla.set_editor_property("body_setup", bs)
    return True


def choque_de(malla):
    pts, mats = puntos_corteza(malla)
    if len(pts) < 50:
        return None, "pocos puntos (%d)" % len(pts)
    zs = [p[2] for p in pts]
    z0 = min(zs)
    if isinstance(malla, unreal.StaticMesh):
        arriba = malla.get_bounding_box().max.z
    else:
        b = malla.get_bounds()
        arriba = b.origin.z + b.box_extent.z
    alto = max(arriba - z0, max(zs) - z0)
    caps = capsulas(pts, alto, z0)
    return caps, "%d puntos, alto %.0f, corteza=%s" % (len(pts), alto, mats)


def malla_choque_megaplant(variante, caps):
    nombre = "SM_Choque_" + variante
    ruta = "%s/%s" % (CARPETA_CHOQUE, nombre)
    eal = unreal.EditorAssetLibrary
    if eal.does_asset_exist(ruta):
        sm = eal.load_asset(ruta)
    else:
        dm = unreal.DynamicMesh()
        unreal.GeometryScript_Primitives.append_box(dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(),
                                                    10.0, 10.0, 10.0)
        op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        try:
            op.set_editor_property("enable_nanite", False)
            op.set_editor_property("enable_collision", True)
        except Exception:  # noqa: BLE001
            pass
        sm = _resultado(unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op))
    if not sm:
        return False
    poner_capsulas(sm, caps)
    eal.save_loaded_asset(sm, only_if_is_dirty=False)
    return True


def main():
    eal = unreal.EditorAssetLibrary
    hechas = 0
    for esp, (carpeta, filtro) in NORMALES.items():
        if not eal.does_directory_exist(carpeta):
            hc.informar("  %s: no esta en este PC (se salta)" % esp)
            continue
        mallas = [m for m in hc.mallas_en_carpeta(carpeta)
                  if not any(s in m.get_name() for s in ("_LOD1", "_LOD2", "_LOD3"))
                  and (not filtro or filtro in m.get_name())]
        for m in mallas:
            try:
                caps, info = choque_de(m)
            except Exception as exc:  # noqa: BLE001
                hc.informar("  %s: fallo (%s)" % (m.get_name(), exc))
                continue
            if not caps:
                hc.informar("  %s: sin choque nuevo (%s)" % (m.get_name(), info))
                continue
            poner_capsulas(m, caps)
            eal.save_loaded_asset(m, only_if_is_dirty=False)
            unreal.SystemLibrary.collect_garbage()
            hechas += 1
            hc.informar("  %-34s %d capsulas, radio %.0f-%.0f (%s)" % (
                m.get_name(), len(caps), min(c[3] for c in caps), max(c[3] for c in caps), info))
    for esp in MEGAPLANT:
        carpeta = MP + "Tree_" + esp
        if not eal.does_directory_exist(carpeta):
            hc.informar("  %s: no esta en este PC (se salta)" % esp)
            continue
        for ruta in sorted(eal.list_assets(carpeta, recursive=True, include_folder=False)):
            if "/Instances/" in ruta or str(eal.find_asset_data(ruta).asset_class_path.asset_name) != "SkeletalMesh":
                continue
            skm = eal.load_asset(ruta)
            try:
                caps, info = choque_de(skm)
            except Exception as exc:  # noqa: BLE001
                hc.informar("  %s: fallo (%s)" % (skm.get_name(), exc))
                continue
            ok = caps and malla_choque_megaplant(skm.get_name(), caps)
            unreal.SystemLibrary.collect_garbage()
            if ok:
                hechas += 1
                hc.informar("  %-34s %d capsulas, radio %.0f-%.0f (%s)" % (
                    skm.get_name(), len(caps), min(c[3] for c in caps), max(c[3] for c in caps), info))
            else:
                hc.informar("  %s: sin choque (%s)" % (skm.get_name(), info))
    hc.informar("Modelos con choque preciso: %d" % hechas)


main()
hc.terminar()
