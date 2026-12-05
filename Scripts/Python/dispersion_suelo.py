"""Configura el dispersor de cesped y piedras del Gran Continente (DA_SueloCercano, clase C++ UDatosDispersion).

El dispersor (ADispersorSuelo) pone estas plantas y piedras alrededor de la camara, apoyadas en el suelo con un rayo,
segun el mapa de capas Content/DatosJuego/suelo_capas.bin (Tools/generador_mapa/datos_suelo.py).
Capas = cuanto le gusta cada suelo: (hierba, suelo de bosque, arena, roca).

Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/dispersion_suelo.py -Modo Commandlet
"""

import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402

EAL = unreal.EditorAssetLibrary
HERR = unreal.AssetToolsHelpers.get_asset_tools()
CARPETA = "/Game/GranContinente/Datos"
NOMBRE = "DA_SueloCercano"

# (origen, trozos del nombre, grupo 0 cerca / 1 lejos, densidad por m2, capas, escala, hundir cm, inclinar,
#  normal minima, distancia cm, sombra)
# origen "fab:<texto>" = mallas de Fab/Megascans cuya ruta contiene el texto; si no, carpeta de Poly Haven.
VARIEDADES = [
    # Cesped realista (Quixel Megascans, Fab): denso hasta 50 m...
    ("fab:grass_clump", ("",), 0, 4.0, (1.0, 0.35, 0.08, 0.3), (0.8, 1.3), 2.0, 0.6, 0.72, 5000.0, False),
    ("fab:wild_grass", ("",), 0, 2.5, (1.0, 0.3, 0.05, 0.2), (0.8, 1.2), 2.0, 0.6, 0.72, 5000.0, False),
    # ...y mas claro y algo mas grande hasta 90 m (de lejos no se distingue y gasta mucho menos)
    ("fab:grass_clump", ("",), 0, 1.2, (1.0, 0.35, 0.08, 0.3), (1.1, 1.6), 2.0, 0.6, 0.72, 9000.0, False),
    ("fab:wild_grass", ("",), 0, 0.7, (1.0, 0.3, 0.05, 0.2), (1.0, 1.4), 2.0, 0.6, 0.72, 9000.0, False),
    # Flores y hierbajos sueltos (Poly Haven)
    ("weed_plant_02", ("",), 0, 0.04, (1.0, 0.2, 0.0, 0.0), (0.8, 1.3), 0.0, 0.5, 0.8, 7000.0, False),
    ("dandelion_01", ("_LOD0",), 0, 0.06, (1.0, 0.0, 0.0, 0.0), (0.9, 1.3), 0.0, 0.5, 0.8, 6000.0, False),
    ("flower_ursinia", ("",), 0, 0.05, (1.0, 0.0, 0.0, 0.0), (0.9, 1.3), 0.0, 0.5, 0.8, 6000.0, False),
    # Piedras de verdad solo donde el suelo es roca (2026-12-04: antes salian tambien en hierba y bosque, y habia
    # piedras por todo el mapa): se ven hasta 400 m
    ("rock_moss_set_01", ("_rock0",), 1, 0.07, (0.0, 0.0, 0.0, 1.0), (0.25, 0.9), 8.0, 0.85, 0.45, 38000.0, True),
    ("rock_moss_set_02", ("",), 1, 0.05, (0.0, 0.0, 0.0, 1.0), (0.25, 0.9), 8.0, 0.85, 0.45, 38000.0, True),
    ("rock_09", ("_LOD0",), 1, 0.02, (0.0, 0.0, 0.03, 1.0), (0.12, 0.45), 10.0, 0.85, 0.45, 40000.0, True),
    ("rock_07", ("_LOD0",), 1, 0.02, (0.0, 0.0, 0.03, 1.0), (0.12, 0.45), 10.0, 0.85, 0.45, 40000.0, True),
    ("namaqualand_boulder_02", ("",), 1, 0.006, (0.0, 0.0, 0.3, 1.0), (0.15, 0.4), 12.0, 0.85, 0.45, 40000.0, True),
]


def mallas_fab(texto):
    encontradas = []
    for carpeta in ("/Game/Fab", "/Game/Megascans", "/Game/Assets/Fab"):
        if not EAL.does_directory_exist(carpeta):
            continue
        for ruta in EAL.list_assets(carpeta, recursive=True, include_folder=False):
            if texto not in ruta.lower().replace(" ", "_"):
                continue
            if str(EAL.find_asset_data(ruta).asset_class_path.asset_name) == "StaticMesh":
                encontradas.append(EAL.load_asset(ruta))
    return encontradas


def mallas(origen, trozos):
    if origen.startswith("fab:"):
        return mallas_fab(origen[4:])
    return [m for m in hc.mallas_en_carpeta("/Game/Assets/PolyHaven/" + origen)
            if not any(x in m.get_name() for x in ("_LOD1", "_LOD2", "_LOD3"))
            and m.get_name() != origen and any(t in m.get_name() for t in trozos)]


def main():
    ruta = "%s/%s" % (CARPETA, NOMBRE)
    EAL.make_directory(CARPETA)
    if EAL.does_asset_exist(ruta):
        da = EAL.load_asset(ruta)
    else:
        fabrica = unreal.DataAssetFactory()
        fabrica.set_editor_property("data_asset_class", unreal.DatosDispersion)
        da = HERR.create_asset(NOMBRE, CARPETA, unreal.DatosDispersion, fabrica)
    if not da:
        hc.error("No se pudo crear %s (has compilado el C++?)" % ruta)
        return
    lista = []
    for origen, trozos, grupo, densidad, capas, escala, hundir, inclinar, normal, distancia, sombra in VARIEDADES:
        encontradas = mallas(origen, trozos)
        if not encontradas:
            hc.informar("Aviso: sin mallas de %s (se salta)" % origen)
            continue
        for m in encontradas:
            v = unreal.VariedadDispersa()
            v.set_editor_property("malla", m)
            v.set_editor_property("grupo", grupo)
            v.set_editor_property("densidad", densidad / len(encontradas))
            v.set_editor_property("capas", unreal.Vector4(*capas))
            v.set_editor_property("escala_min", escala[0])
            v.set_editor_property("escala_max", escala[1])
            v.set_editor_property("hundir", hundir)
            v.set_editor_property("inclinar", inclinar)
            v.set_editor_property("normal_minima", normal)
            v.set_editor_property("distancia", distancia)
            v.set_editor_property("sombra", sombra)
            lista.append(v)
        hc.informar("  %-24s %d mallas" % (origen, len(encontradas)))
    da.set_editor_property("variedades", lista)
    # Radio un poco mayor que la distancia a la que se ven: los trozos se crean antes de entrar en la vista
    da.set_editor_property("tamano_trozo", unreal.Vector2D(3000.0, 6000.0))
    da.set_editor_property("radio", unreal.Vector2D(10500.0, 42000.0))
    EAL.save_loaded_asset(da)
    hc.informar("%s: %d variedades" % (NOMBRE, len(lista)))


main()
hc.terminar()
