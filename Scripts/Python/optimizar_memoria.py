"""Baja la memoria de la tarjeta grafica que gastan las texturas mas grandes ("Video memory has been exhausted").

- Arboles de Fab (8K) y Megaplant: maximo 2048 px (se ven de lejos; no se nota).
- Suelos de Poly Haven: color y relieve (normales) a 2048.
Solo cambia el tamano maximo con el que Unreal usa la textura: el archivo original no se toca.
Fab, Megaplant y Suelos no estan en Git: cada PC lo ejecuta una vez (lo hace Tools/PrepararArboles.ps1).

Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/optimizar_memoria.py -Modo Commandlet [-Argumentos '{"maximo":2048}']
"""

import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402

EAL = unreal.EditorAssetLibrary


def limitar(carpeta, maximo, solo_normales=False):
    if not EAL.does_directory_exist(carpeta):
        return 0
    n = 0
    for ruta in EAL.list_assets(carpeta, recursive=True, include_folder=False):
        datos = EAL.find_asset_data(ruta)
        if str(datos.asset_class_path.asset_name) != "Texture2D":
            continue
        tex = EAL.load_asset(ruta)
        if solo_normales and tex.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_NORMALMAP:
            continue
        if max(tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) <= maximo:
            continue
        if tex.get_editor_property("max_texture_size") == maximo:
            continue
        tex.set_editor_property("max_texture_size", maximo)
        EAL.save_loaded_asset(tex)
        n += 1
    hc.informar("  %s: %d texturas limitadas a %d px" % (carpeta, n, maximo))
    return n


def main():
    maximo = int(hc.argumentos().get("maximo", 2048))
    limitar("/Game/Assets/Fab", maximo)
    limitar("/Game/Megaplant_Library", maximo)
    # Suelos: 2048 tambien en el color (con 17 texturas de suelo en 4K la tarjeta se quedaba sin memoria;
    # de cerca apenas se nota porque cada textura se repite cada pocos metros)
    limitar("/Game/Assets/PolyHaven/Suelos", 2048)
    hc.informar("Memoria grafica optimizada.")


main()
hc.terminar()
