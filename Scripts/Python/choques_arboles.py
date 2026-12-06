"""Choque exacto de los arboles: la propia corteza del modelo (tronco, ramas y troncos caidos), sin las hojas.

Version 2 (2026-12-05). Antes eran capsulas por rodajas siguiendo un solo tronco: los arboles de varios troncos
se atravesaban y sobre los troncos caidos el personaje quedaba flotando encima de la capsula.
Ahora, para cada modelo de arbol:
  - copia su malla, borra los triangulos de las hojas (por el nombre del material) y la simplifica a unos pocos
    miles de triangulos;
  - la guarda como malla de choque: /Game/Assets/Fab/ChoqueArboles/SM_Corteza_<modelo>
    (arboles normales: Poly Haven, Black Alder, European Beech). La malla del arbol la usa como "choque
    complejo" (Complex Collision Mesh) y choca con ella tal cual (Use Complex As Simple);
  - arboles Megaplant (con esqueleto, no admiten choque por copia): /Game/Assets/Fab/MegaplantChoque/SM_Choque_<variante>
    es esa misma corteza; colocar_arboles_mapa.py la planta invisible junto a cada arbol.
El personaje toca la madera de verdad, se apoya justo encima de ella y pasa entre las hojas.
Esas carpetas no van a Git: cada PC las crea (lo llama Tools/PrepararArboles.ps1).
Se puede repetir. Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/choques_arboles.py -Modo Commandlet
"""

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
    "quiver_tree_01", "quiver_tree_02", "pine_tree_01", "dead_quiver_trunk", "tree_stump_01")}
NORMALES["BlackAlder"] = ("/Game/Assets/Fab/BlackAlder", "Forest_")
NORMALES["EuropeanBeech"] = ("/Game/EuropeanBeech/Geometry/SimpleWind", "Forest_")
MP = "/Game/Megaplant_Library/"
MEGAPLANT = ["Yoshino_Cherry", "Norway_Maple", "Silver_Birch", "Norway_Spruce", "Baltic_Pine", "Japanese_Cypress",
             "Goat_Willow", "Aleppo_Pine", "Hornbeam", "European_Aspen"]
CARPETA_CHOQUE = "/Game/Assets/Fab/MegaplantChoque"
CARPETA_CORTEZA = "/Game/Assets/Fab/ChoqueArboles"

CORTEZA = ("bark", "trunk", "wood", "corteza", "tronco", "stem", "log")
HOJAS = ("leaf", "leaves", "foliage", "needle", "twig", "frond", "flower", "blossom", "billboard", "card", "atlas")
TRIANGULOS = 3000          # triangulos de la corteza simplificada (choque)
TRIANGULOS_MIN = 400
# Arboles que se plantan muy grandes (x3 a x4,5) y tienen ramas bajas por las que se pasa por debajo: con 3000
# triangulos la corteza simplificada engordaba decimetros y tapaba los huecos. Estos casi sin simplificar.
TRIANGULOS_GRANDES = {"island_tree": 20000, "jacaranda_tree": 12000, "dead_tree_trunk": 8000}


def _q(lib, *nombres):
    for n in nombres:
        f = getattr(lib, n, None)
        if f:
            return f
    raise AttributeError("%s: no tiene %s" % (getattr(lib, "__name__", lib), nombres))


def _lod(skeletal):
    """Un nivel de detalle algo reducido: basta para el choque y gasta mucha menos memoria."""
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
    lista = malla.get_editor_property("static_materials" if isinstance(malla, unreal.StaticMesh) else "materials")
    for m in lista:
        mi = m.get_editor_property("material_interface")
        salida.append(("%s %s" % (m.get_editor_property("material_slot_name"), mi.get_name() if mi else "")).lower())
    return salida


def corteza(malla):
    """Malla dinamica con solo la corteza del modelo, simplificada. Devuelve (malla, info)."""
    dm = unreal.DynamicMesh()
    au = unreal.GeometryScript_AssetUtils
    opciones = unreal.GeometryScriptCopyMeshFromAssetOptions()
    esq = not isinstance(malla, unreal.StaticMesh)
    copiar = au.copy_mesh_from_skeletal_mesh if esq else au.copy_mesh_from_static_mesh
    dm = _resultado(copiar(malla, dm, opciones, _lod(esq))) or dm
    if dm.get_triangle_count() == 0:  # ese nivel no existe: el normal
        dm = _resultado(copiar(malla, dm, opciones, unreal.GeometryScriptMeshReadLOD())) or dm
    mats = nombres_materiales(malla)
    madera = [i for i, n in enumerate(mats) if any(c in n for c in CORTEZA)]
    quitar = [i for i in range(len(mats)) if i not in madera] if madera else \
        [i for i, n in enumerate(mats) if any(h in n for h in HOJAS)]
    if len(quitar) >= len(mats):
        quitar = []
    for i in quitar:
        unreal.GeometryScript_Materials.delete_triangles_by_material_id(dm, i)
    try:
        _q(unreal.GeometryScript_MeshRepair, "remove_unused_vertices")(dm)
    except Exception:  # noqa: BLE001
        pass
    antes = dm.get_triangle_count()
    tope = next((v for k, v in TRIANGULOS_GRANDES.items() if k in malla.get_name()), TRIANGULOS)
    objetivo = max(TRIANGULOS_MIN, min(tope, antes))
    if antes > objetivo:
        op = unreal.GeometryScriptSimplifyMeshOptions()
        try:
            op.set_editor_property("auto_compact", True)
        except Exception:  # noqa: BLE001
            pass
        _q(unreal.GeometryScript_MeshSimplification, "apply_simplify_to_triangle_count")(dm, objetivo, op)
    info = "%d -> %d triangulos, madera=%s" % (antes, dm.get_triangle_count(),
                                              [mats[i] for i in madera] if madera else "(sin material de corteza; sin hojas)")
    return dm, info


def guardar_malla(dm, ruta):
    """Crea o rehace un asset de malla estatica con la malla dinamica: choque = sus triangulos."""
    eal = unreal.EditorAssetLibrary
    if eal.does_asset_exist(ruta):
        sm = eal.load_asset(ruta)
        op = unreal.GeometryScriptCopyMeshToAssetOptions()
        try:
            op.set_editor_property("enable_recompute_normals", False)
            op.set_editor_property("enable_remove_degenerates", True)
        except Exception:  # noqa: BLE001
            pass
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, sm, op, unreal.GeometryScriptMeshWriteLOD())
    else:
        op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        for k, v in (("enable_nanite", False), ("enable_collision", True), ("enable_recompute_normals", False)):
            try:
                op.set_editor_property(k, v)
            except Exception:  # noqa: BLE001
                pass
        sm = _resultado(unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op))
    if not sm:
        return None
    try:
        ns = sm.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", False)
        sm.set_editor_property("nanite_settings", ns)
    except Exception:  # noqa: BLE001
        pass
    choque_complejo(sm, None)
    eal.save_loaded_asset(sm, only_if_is_dirty=False)
    return sm


def choque_complejo(malla, malla_choque):
    """La malla choca con sus triangulos (o con los de malla_choque), sin formas simples."""
    if malla_choque is not None:
        malla.set_editor_property("complex_collision_mesh", malla_choque)
    bs = malla.get_editor_property("body_setup")
    if not bs:
        return False
    ag = bs.get_editor_property("agg_geom")
    for k in ("sphyl_elems", "convex_elems", "box_elems", "sphere_elems"):
        ag.set_editor_property(k, [])
    bs.set_editor_property("agg_geom", ag)
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    malla.set_editor_property("body_setup", bs)
    try:
        malla.set_editor_property("enable_collision", True)  # no existe en todas las versiones
    except Exception:  # noqa: BLE001
        pass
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
                dm, info = corteza(m)
                if dm.get_triangle_count() < 8:
                    hc.informar("  %s: sin corteza (%s)" % (m.get_name(), info))
                    continue
                sm = guardar_malla(dm, "%s/SM_Corteza_%s" % (CARPETA_CORTEZA, m.get_name()))
                if not sm:
                    raise RuntimeError("no se pudo guardar la malla de choque")
                choque_complejo(m, sm)
                eal.save_loaded_asset(m, only_if_is_dirty=False)
            except Exception as exc:  # noqa: BLE001
                hc.informar("  %s: fallo (%s)" % (m.get_name(), exc))
                continue
            unreal.SystemLibrary.collect_garbage()
            hechas += 1
            hc.informar("  %-34s %s" % (m.get_name(), info))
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
                dm, info = corteza(skm)
                ok = dm.get_triangle_count() >= 8 and guardar_malla(dm, "%s/SM_Choque_%s" % (CARPETA_CHOQUE, skm.get_name()))
            except Exception as exc:  # noqa: BLE001
                hc.informar("  %s: fallo (%s)" % (skm.get_name(), exc))
                continue
            unreal.SystemLibrary.collect_garbage()
            if ok:
                hechas += 1
                hc.informar("  %-34s %s" % (skm.get_name(), info))
            else:
                hc.informar("  %s: sin choque (%s)" % (skm.get_name(), info))
    hc.informar("Modelos con choque de corteza: %d" % hechas)


main()
hc.terminar()
