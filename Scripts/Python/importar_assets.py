"""Importa a Unreal los modelos descargados en SourceAssets/.

Por defecto importa cada carpeta SourceAssets/PolyHaven/<id>/ en /Game/Assets/PolyHaven/<id>/.
Argumentos opcionales (JSON en EjecutarPython.ps1 -Argumentos):
  {"origen": "SourceAssets/PolyHaven", "destino": "/Game/Assets/PolyHaven", "solo": ["fern_02"]}
Se puede repetir: reemplaza lo importado antes.
"""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

EXTENSIONES = (".fbx", ".gltf", ".glb", ".obj")


def importar_carpeta(carpeta_disco, destino_ue):
    tareas = []
    for nombre in sorted(os.listdir(carpeta_disco)):
        if nombre.lower().endswith(EXTENSIONES):
            tarea = unreal.AssetImportTask()
            tarea.filename = os.path.join(carpeta_disco, nombre)
            tarea.destination_path = destino_ue
            tarea.automated = True          # sin ventanas de dialogo
            tarea.replace_existing = True
            tarea.save = True
            tareas.append(tarea)
    if not tareas:
        hc.informar("Sin modelos en %s" % carpeta_disco)
        return 0
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tareas)
    total = 0
    for t in tareas:
        rutas = list(t.imported_object_paths or [])
        total += len(rutas)
        hc.informar("%s -> %d assets en %s" % (os.path.basename(t.filename), len(rutas), destino_ue))
    return total


def main():
    args = hc.argumentos()
    origen = os.path.join(RAIZ, args.get("origen", "SourceAssets/PolyHaven"))
    destino = args.get("destino", hc.CARPETA_ASSETS + "/PolyHaven")
    solo = set(args.get("solo", []))

    if not os.path.isdir(origen):
        hc.error("No existe %s. Descarga antes los modelos (Tools/descargar_polyhaven.py)." % origen)
        return
    total = 0
    for ident in sorted(os.listdir(origen)):
        carpeta = os.path.join(origen, ident)
        if os.path.isdir(carpeta) and (not solo or ident in solo):
            total += importar_carpeta(carpeta, "%s/%s" % (destino, ident))
    hc.informar("Importacion terminada: %d assets." % total)
    mallas = hc.mallas_en_carpeta(destino)
    hc.informar("Mallas estaticas disponibles en %s: %d" % (destino, len(mallas)))
    nanite = args.get("nanite", True)  # arboles de millones de triangulos: sin Nanite el juego va muy lento
    for m in mallas:
        if solo and not any("/%s/" % s in m.get_path_name() for s in solo):
            continue
        tris = m.get_num_triangles(0) if hasattr(m, "get_num_triangles") else 0
        if nanite and tris > 20000:
            ajustes = m.get_editor_property("nanite_settings")
            if not ajustes.enabled:
                ajustes.enabled = True
                m.set_editor_property("nanite_settings", ajustes)
                unreal.EditorAssetLibrary.save_loaded_asset(m)
        hc.informar("  - %s (%d triangulos)" % (m.get_path_name(), tris))


main()
hc.terminar()
