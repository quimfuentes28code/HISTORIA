"""Marca los materiales de plantas y piedras como validos para instancias y Nanite.

Si a un material le falta el uso "Instanced Static Meshes", en el juego sale el material gris por defecto
(asi salia el cesped de Megascans del dispersor). En el editor no se nota porque lo arregla al vuelo.
Cambia el material padre de cada instancia (MI_) que encuentra en las carpetas de plantas.
Fab y MSPresets no estan en Git: cada PC lo ejecuta una vez (lo hace Tools/PrepararArboles.ps1).

Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/usos_materiales.py -Modo Commandlet
"""

import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
CARPETAS = ("/Game/Fab", "/Game/Megascans", "/Game/Assets", "/Game/Megaplant_Library", "/Game/Materiales")
USOS = (
    ("used_with_instanced_static_meshes", "MATUSAGE_INSTANCED_STATIC_MESHES"),
    ("used_with_nanite", "MATUSAGE_NANITE"),
)


def material_base(m):
    vistos = 0
    while isinstance(m, unreal.MaterialInstance) and vistos < 20:
        m = m.get_editor_property("parent")
        vistos += 1
    return m if isinstance(m, unreal.Material) else None


def marcar(mat):
    cambiado = False
    for propiedad, uso in USOS:
        try:
            if mat.get_editor_property(propiedad):
                continue
        except Exception:
            continue
        hecho = False
        if hasattr(MEL, "set_material_usage") and hasattr(unreal.MaterialUsage, uso):
            try:
                MEL.set_material_usage(mat, getattr(unreal.MaterialUsage, uso))
                hecho = bool(mat.get_editor_property(propiedad))
            except Exception:
                hecho = False
        if not hecho:
            mat.set_editor_property(propiedad, True)
        cambiado = True
    return cambiado


def main():
    bases = {}
    for carpeta in CARPETAS:
        if not EAL.does_directory_exist(carpeta):
            continue
        for ruta in EAL.list_assets(carpeta, recursive=True, include_folder=False):
            clase = str(EAL.find_asset_data(ruta).asset_class_path.asset_name)
            if clase not in ("MaterialInstanceConstant", "Material"):
                continue
            base = material_base(EAL.load_asset(ruta))
            if base:
                bases[base.get_path_name()] = base
    n = 0
    for ruta, mat in sorted(bases.items()):
        if marcar(mat):
            MEL.recompile_material(mat)
            EAL.save_loaded_asset(mat, False)
            hc.informar("  marcado: %s" % ruta)
            n += 1
    hc.informar("Materiales revisados: %d, marcados ahora: %d" % (len(bases), n))


main()
hc.terminar()
