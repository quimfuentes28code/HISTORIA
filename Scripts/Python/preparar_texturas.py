"""Prepara (compila) las texturas de una carpeta y espera a que terminen.

Los assets recien anadidos desde Fab traen texturas enormes (8K) que Unreal tiene que preparar la
primera vez. Mientras tanto usa una imagen provisional de 32x32, y por eso arboles y rocas se ven
grises o negros en las capturas. El resultado se guarda en la cache (DerivedDataCache): solo hace
falta una vez por PC.

Argumentos (JSON, opcionales): {"carpeta": "/Game/Assets/Fab", "limite_minutos": 40}
"""

import os
import sys
import time

import unreal

sys.path.append(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

PROVISIONAL = 32  # tamano de la textura que Unreal muestra mientras prepara la real


def main():
    a = hc.argumentos()
    carpeta = a.get("carpeta", hc.CARPETA_ASSETS + "/Fab")
    limite = float(a.get("limite_minutos", 40)) * 60.0

    texturas = []
    for ruta in unreal.EditorAssetLibrary.list_assets(carpeta, recursive=True, include_folder=False):
        if str(unreal.EditorAssetLibrary.find_asset_data(ruta).asset_class_path.asset_name) == "Texture2D":
            texturas.append(unreal.EditorAssetLibrary.load_asset(ruta))
    hc.informar("Texturas en %s: %d" % (carpeta, len(texturas)))

    inicio = time.time()
    estado = {"handle": None, "ultimo_aviso": 0.0, "cuenta": -1, "desde": inicio}
    ESTABLE = 60.0  # algunas texturas son pequenas de verdad (viento): se acaba si nada cambia en 60 s

    def pendientes():
        return [t for t in texturas if t.blueprint_get_size_x() <= PROVISIONAL]

    def _tick(_delta):
        ahora = time.time()
        faltan = pendientes()
        if len(faltan) != estado["cuenta"]:
            estado["cuenta"], estado["desde"] = len(faltan), ahora
        if ahora - estado["ultimo_aviso"] > 30.0:
            estado["ultimo_aviso"] = ahora
            unreal.log("[HISTORIA] Texturas pendientes: %d / %d (%.0f s)" % (len(faltan), len(texturas), ahora - inicio))
        estable = ahora - estado["desde"] > ESTABLE
        if not faltan or estable or ahora - inicio > limite:
            unreal.unregister_slate_post_tick_callback(estado["handle"])
            hc.informar("Texturas preparadas en %.0f s. Quedan %d de %d pixeles o menos (son pequenas de verdad%s)."
                        % (ahora - inicio, len(faltan), PROVISIONAL,
                           "" if estable or not faltan else " o se agoto el tiempo: repite el script"))
            hc.terminar()

    estado["handle"] = unreal.register_slate_post_tick_callback(_tick)
    hc.terminar_mas_tarde()


main()
