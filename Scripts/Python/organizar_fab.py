"""Mueve los assets que Fab deja en la raiz de Content a /Game/Assets/Fab/<nombre>.

Fab (Quixel Megascans) importa en carpetas como /Game/BlackAlder o /Game/Megaplant_Library/Tree_X.
Este script las mueve con las herramientas de Unreal (se actualizan las referencias) y limpia los
"redirectores" que quedan. Se puede repetir: lo que ya se movio se salta.

/Game/MSPresets NO se mueve: lo comparten todos los assets de Megascans y Fab lo busca ahi.

Argumentos (JSON, opcional): {"mover": {"/Game/Origen": "/Game/Assets/Fab/Destino", ...}}
"""

import json
import os
import sys

import unreal

sys.path.append(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

# Que mover sale de Tools/assets_fab.json (campos ruta_fab -> ruta_unreal).
# OJO: /Game/Megaplant_Library (arboles "Megaplant" de vegetacion procedural, p. ej. Hornbeam y Beech)
# NO se mueve: sus archivos se referencian entre especies por ruta y al moverlos no se pueden guardar.
def _leer_lista():
    raiz = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    with open(os.path.join(raiz, "Tools", "assets_fab.json"), encoding="utf-8") as fh:
        lista = json.load(fh)["assets"]
    return {a["ruta_fab"]: a["ruta_unreal"] for a in lista if a.get("ruta_fab") and a.get("ruta_unreal")}


MOVER = _leer_lista()

eal = unreal.EditorAssetLibrary


def limpiar_redirectores(carpeta):
    rutas = eal.list_assets(carpeta, recursive=True, include_folder=False) if eal.does_directory_exist(carpeta) else []
    redirectores = []
    for ruta in rutas:
        datos = eal.find_asset_data(ruta)
        if str(datos.asset_class_path.asset_name) == "ObjectRedirector":
            redirectores.append(eal.load_asset(ruta))
    if redirectores:
        unreal.AssetToolsHelpers.get_asset_tools().fixup_referencers(redirectores)
        hc.informar("Redirectores arreglados en %s: %d" % (carpeta, len(redirectores)))


def main():
    mover = hc.argumentos().get("mover", MOVER)
    for origen, destino in mover.items():
        if not eal.does_directory_exist(origen) or not eal.list_assets(origen, recursive=True, include_folder=False):
            if eal.does_directory_exist(destino):
                hc.informar("%s ya esta en %s" % (origen, destino))
            continue
        n = len(eal.list_assets(origen, recursive=True, include_folder=False))
        eal.make_directory(os.path.dirname(destino))
        ok = eal.rename_directory(origen, destino)
        hc.informar("%s -> %s (%d assets): %s" % (origen, destino, n, "movido" if ok else "FALLO"))
        limpiar_redirectores(origen)
        if ok and not eal.list_assets(origen, recursive=True, include_folder=False):
            eal.delete_directory(origen)
    hc.guardar_todo()


main()
hc.terminar()
