"""Materiales retocados para la granja de los planos (construir_plano.py).

La paja de EnclosKit (pacas de heno) sale casi blanca con el sol del mapa y, de lejos, parecen cajas blancas.
Aqui se hace un material sencillo con las mismas texturas del pack y un tinte (paja dorada, algo mas oscura),
y una instancia por cada malla de paja. construir_plano.py las usa en vez de las del pack
(catalogo_granja.json -> "ambiente" -> "materiales").

Las texturas son del pack de Fab (no van en Git): en un PC sin EnclosKit el material queda sin textura, igual
que las mallas, que tampoco estarian.

Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/materiales_granja.py
"""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
HERR = unreal.AssetToolsHelpers.get_asset_tools()
CARPETA = "/Game/GranContinente/Materiales/Granja"
MAESTRO = CARPETA + "/M_TexturaTenida"
TEX = "/Game/EnclosKit/Textures/"
# nombre de la instancia -> (prefijo de las texturas del pack, tinte lineal)
PAJAS = {
    "MI_Paja_Chevrerie": ("T_Chevrerie_HayBale_Out", (0.60, 0.52, 0.40)),
    "MI_Paja_Porcherie": ("T_Porcherie_HayBale_Out", (0.60, 0.52, 0.40)),
    "MI_Paja_Poulailler": ("T_Poulailler_StrawBale", (0.62, 0.53, 0.40)),
}


def nodo(mat, clase, x, y):
    return MEL.create_material_expression(mat, clase, x, y)


def textura(mat, nombre, tipo, x, y, defecto):
    e = nodo(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    e.set_editor_property("parameter_name", nombre)
    e.set_editor_property("sampler_type", tipo)
    if defecto:
        e.set_editor_property("texture", defecto)
    return e


def maestro():
    if EAL.does_asset_exist(MAESTRO):
        EAL.delete_asset(MAESTRO)
    mat = HERR.create_asset("M_TexturaTenida", CARPETA, unreal.Material, unreal.MaterialFactoryNew())
    S = unreal.MaterialSamplerType
    t0 = EAL.load_asset(TEX + "T_Chevrerie_HayBale_Out_BaseColor")
    n0 = EAL.load_asset(TEX + "T_Chevrerie_HayBale_Out_Normal")
    o0 = EAL.load_asset(TEX + "T_Chevrerie_HayBale_Out_ORM")
    color = textura(mat, "Color", S.SAMPLERTYPE_COLOR, -800, -200, t0)
    normal = textura(mat, "Normal", S.SAMPLERTYPE_NORMAL, -800, 100, n0)
    orm = textura(mat, "ORM", S.SAMPLERTYPE_MASKS, -800, 400, o0)
    tinte = nodo(mat, unreal.MaterialExpressionVectorParameter, -800, -450)
    tinte.set_editor_property("parameter_name", "Tinte")
    tinte.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    mul = nodo(mat, unreal.MaterialExpressionMultiply, -400, -300)
    MEL.connect_material_expressions(color, "RGB", mul, "A")
    MEL.connect_material_expressions(tinte, "", mul, "B")
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    MEL.connect_material_property(orm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(orm, "B", unreal.MaterialProperty.MP_METALLIC)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    mat.set_editor_property("used_with_nanite", True)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    return mat


def main():
    if not EAL.does_asset_exist(TEX + "T_Chevrerie_HayBale_Out_BaseColor"):
        hc.error("Falta el pack EnclosKit (Fab): no hay texturas de paja")
        return
    EAL.make_directory(CARPETA)
    mat = maestro()
    for nombre, (prefijo, tinte) in PAJAS.items():
        ruta = CARPETA + "/" + nombre
        mi = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else HERR.create_asset(
            nombre, CARPETA, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, mat)
        for param, sufijo in (("Color", "_BaseColor"), ("Normal", "_Normal"), ("ORM", "_ORM")):
            MEL.set_material_instance_texture_parameter_value(mi, param, EAL.load_asset(TEX + prefijo + sufijo))
        MEL.set_material_instance_vector_parameter_value(mi, "Tinte", unreal.LinearColor(tinte[0], tinte[1], tinte[2], 1.0))
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
    hc.informar("Materiales de la granja: %s y %d instancias de paja" % (MAESTRO, len(PAJAS)))


try:
    main()
except Exception as ex:  # noqa: BLE001
    hc.error("Fallo: %s" % ex)
hc.terminar()
