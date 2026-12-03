"""Importa un avatar de VRoid (.vrm) con el plugin VRM4U, sin ventanas.

Argumentos opcionales (JSON en EjecutarPython.ps1 -Argumentos):
  {"archivo": "SourceAssets/VRoid/el_creador_mk/el_creador_mk.vrm",
   "destino": "/Game/Personajes/ElCreadorMK"}
Se puede repetir: borra la carpeta de destino antes de importar.
"""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

SKEL_VROID = "/VRM4U/Util/BaseCharacter/Mesh/SKEL_VRoidSimple"


def main():
    args = hc.argumentos()
    archivo = os.path.join(RAIZ, args.get("archivo", "SourceAssets/VRoid/el_creador_mk/el_creador_mk.vrm"))
    destino = args.get("destino", "/Game/Personajes/ElCreadorMK")
    if not os.path.isfile(archivo):
        hc.error("No existe %s" % archivo)
        return

    if unreal.EditorAssetLibrary.does_directory_exist(destino):
        unreal.EditorAssetLibrary.delete_directory(destino)

    opciones = unreal.ImportOptionData()
    nombre = os.path.splitext(os.path.basename(archivo))[0]
    lista = unreal.VrmImporterBPFunctionLibrary.import_vrm_file_with_options(
        archivo, "%s/%s" % (destino, nombre), opciones)
    if not lista:
        hc.error("VRM4U no pudo importar %s" % archivo)
        return

    # Para que el avatar pueda usar el AnimBlueprint de VRM4U que copia las animaciones
    # del maniqui (ABP_VRoidSimpleMannequinRetarget), su esqueleto debe declarar
    # compatible el esqueleto de ejemplo de VRoid (mismos nombres de huesos).
    malla = unreal.load_asset("%s/SK_%s" % (destino, nombre))
    if malla:
        esqueleto = malla.get_editor_property("skeleton")
        vroid = unreal.load_asset(SKEL_VROID)
        if esqueleto and vroid:
            esqueleto.add_compatible_skeleton(vroid)
            hc.informar("Esqueleto compatible con %s" % SKEL_VROID)

    unreal.EditorAssetLibrary.save_directory(destino, only_if_is_dirty=False, recursive=True)
    for ruta in sorted(unreal.EditorAssetLibrary.list_assets(destino, recursive=True)):
        datos = unreal.EditorAssetLibrary.find_asset_data(ruta)
        hc.informar("  %s  [%s]" % (ruta, datos.asset_class_path.asset_name))
    hc.informar("Importado %s en %s" % (nombre, destino))


main()
hc.terminar()
