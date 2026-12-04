"""Importa las imagenes de la brujula del HUD (SourceAssets/UI/Brujula/*.png, las dibuja Tools/generar_brujula.py)
en /Game/UI/Brujula, con los ajustes de interfaz: sin mipmaps, sin compresion con perdida y siempre cargadas.

Se puede repetir: reemplaza las texturas que ya existan.
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/importar_brujula.py -Modo Commandlet
"""

import glob
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

ORIGEN = os.path.join(RAIZ, "SourceAssets", "UI", "Brujula")
DESTINO = "/Game/UI/Brujula"


def main():
    archivos = sorted(glob.glob(os.path.join(ORIGEN, "*.png")))
    if not archivos:
        hc.error("No hay imagenes en %s. Ejecuta antes: python Tools/generar_brujula.py" % ORIGEN)
        return
    tareas = []
    for archivo in archivos:
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", archivo)
        t.set_editor_property("destination_path", DESTINO)
        t.set_editor_property("destination_name", os.path.splitext(os.path.basename(archivo))[0])
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("automated", True)
        t.set_editor_property("save", False)
        tareas.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tareas)

    for archivo in archivos:
        ruta = DESTINO + "/" + os.path.splitext(os.path.basename(archivo))[0]
        tex = unreal.EditorAssetLibrary.load_asset(ruta)
        if not tex:
            hc.error("No se importo %s" % ruta)
            continue
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
        tex.set_editor_property("srgb", True)
        tex.set_editor_property("never_stream", True)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
        hc.informar("Importada %s (%dx%d)" % (ruta, tex.blueprint_get_size_x(), tex.blueprint_get_size_y()))


main()
hc.terminar()
