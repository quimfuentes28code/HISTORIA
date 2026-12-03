"""Arregla los arboles de Poly Haven importados: hojas con transparencia y Nanite.

1. Crea el material /Game/Materiales/M_Follaje (recortado, dos caras) si no existe.
2. Para cada material de la carpeta que tenga una textura *_alpha_* en SourceAssets/PolyHaven/<id>/textures,
   importa las texturas que falten y crea una instancia MI_<material> con color, recorte y normal.
   La pone en las mallas que usaban el material original.
3. Activa Nanite en todas las mallas (son de millones de triangulos).

Argumentos (JSON): {"solo": ["fir_tree_01", ...]}  (por defecto, todas las carpetas de SourceAssets/PolyHaven)
Se puede repetir.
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
MAESTRO = "/Game/Materiales/M_Follaje"
# Los arboles del Gran Continente (Tools/PrepararArboles.ps1). Las plantas antiguas (fern_02...) estan en Git y no se tocan.
ARBOLES = ["fir_tree_01", "fir_sapling_medium", "pine_sapling_medium", "jacaranda_tree", "island_tree_01", "island_tree_02",
           "island_tree_03", "searsia_burchellii", "searsia_lucida", "dead_tree_trunk", "dead_tree_trunk_02", "quiver_tree_01",
           "quiver_tree_02", "tree_small_02", "shrub_01", "shrub_02",
           "grass_bermuda_01", "weed_plant_02", "dandelion_01", "flower_ursinia"]
# Cesped (LandscapeGrass): sin Nanite. Con Nanite en modo voxel las plantas pequenas salian como manchas negras.
CESPED = ("grass_bermuda_01", "weed_plant_02", "dandelion_01", "flower_ursinia")


VERSION_MAESTRO = 10  # subir al cambiar el grafo: el material se reconstruye en su sitio
# Texturas por defecto del material maestro (las del abeto, que siempre se importa el primero).
# Sin textura por defecto el material no compila y TODAS las hojas salen con el material gris del motor.
POR_DEFECTO = "/Game/Assets/PolyHaven/fir_tree_01/fir_tree_01_twig_"

# Tinte por material: (r, g, b, quitar_color 0..1). Primero se quita el color de la hoja y luego se tine.
# Jacaranda en rosa: hace de cerezo (zona 7).
TINTES = {
    "jacaranda_tree_leaves": (7.0, 2.8, 4.4, 1.0),   # la hoja es muy oscura: hace falta un tinte fuerte
    "island_tree_01_leaves": (0.9, 1.6, 0.6, 0.6),
    "island_tree_02_leaves": (0.9, 1.6, 0.6, 0.6),
    "island_tree_03_leaves": (0.9, 1.6, 0.6, 0.6),
    "pine_sapling_medium_twig": (0.75, 1.15, 0.55, 0.6),  # la textura original es casi gris: la pasamos a verde pino
}


def material_maestro():
    if EAL.does_asset_exist(MAESTRO):
        mat = EAL.load_asset(MAESTRO)
        if EAL.get_metadata_tag(mat, "version") == str(VERSION_MAESTRO):
            return mat
        MEL.delete_all_material_expressions(mat)
    else:
        EAL.make_directory("/Game/Materiales")
        mat = HERR.create_asset("M_Follaje", "/Game/Materiales", unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("opacity_mask_clip_value", 0.33)

    def nodo(clase, x, y):
        return MEL.create_material_expression(mat, clase, x, y)

    def tex(nombre, y, tipo, por_defecto=None):
        # La textura por defecto debe encajar con el tipo de muestreo: si no, el material NO compila
        # y todas las instancias se ven con el material gris por defecto (sin tinte ni recorte).
        e = nodo(unreal.MaterialExpressionTextureSampleParameter2D, -900, y)
        e.set_editor_property("parameter_name", nombre)
        e.set_editor_property("sampler_type", tipo)
        if por_defecto:
            t = EAL.load_asset(por_defecto)
            if not t:
                hc.error("Falta la textura por defecto %s (importa antes fir_tree_01)" % por_defecto)
            e.set_editor_property("texture", t)
        return e

    # Color x tinte
    color = tex("Color", -400, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, POR_DEFECTO + "diff_1k")
    tinte = nodo(unreal.MaterialExpressionVectorParameter, -900, -150)
    tinte.set_editor_property("parameter_name", "Tinte")
    tinte.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    desat = nodo(unreal.MaterialExpressionDesaturation, -650, -400)
    MEL.connect_material_expressions(color, "RGB", desat, "")
    frac = nodo(unreal.MaterialExpressionScalarParameter, -900, -50)
    frac.set_editor_property("parameter_name", "QuitarColor")
    frac.set_editor_property("default_value", 0.0)
    MEL.connect_material_expressions(frac, "", desat, "Fraction")
    mul_c = nodo(unreal.MaterialExpressionMultiply, -500, -300)
    MEL.connect_material_expressions(desat, "", mul_c, "A")
    MEL.connect_material_expressions(tinte, "RGB", mul_c, "B")  # RGB: con RGBA la multiplicacion no compila
    MEL.connect_material_property(mul_c, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Recorte que se "engorda" con la distancia: de lejos las hojas finas no desaparecen
    # El recorte se lee como color (la textura alfa se importa en sRGB): asi vale la textura por defecto del motor
    alfa = tex("Recorte", 0, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, POR_DEFECTO + "alpha_1k")
    prof = nodo(unreal.MaterialExpressionPixelDepth, -900, 250)
    dist = nodo(unreal.MaterialExpressionScalarParameter, -900, 350)
    dist.set_editor_property("parameter_name", "DistanciaEngorde")
    dist.set_editor_property("default_value", 6000.0)
    div = nodo(unreal.MaterialExpressionDivide, -700, 300)
    MEL.connect_material_expressions(prof, "", div, "A")
    MEL.connect_material_expressions(dist, "", div, "B")
    sat = nodo(unreal.MaterialExpressionSaturate, -560, 300)
    MEL.connect_material_expressions(div, "", sat, "")
    maxe = nodo(unreal.MaterialExpressionScalarParameter, -700, 450)
    maxe.set_editor_property("parameter_name", "EngordeMaximo")
    maxe.set_editor_property("default_value", 4.0)
    uno = nodo(unreal.MaterialExpressionConstant, -700, 200)
    uno.set_editor_property("r", 1.0)
    lerp = nodo(unreal.MaterialExpressionLinearInterpolate, -420, 300)
    MEL.connect_material_expressions(uno, "", lerp, "A")
    MEL.connect_material_expressions(maxe, "", lerp, "B")
    MEL.connect_material_expressions(sat, "", lerp, "Alpha")
    mul_a = nodo(unreal.MaterialExpressionMultiply, -260, 100)
    MEL.connect_material_expressions(alfa, "R", mul_a, "A")
    MEL.connect_material_expressions(lerp, "", mul_a, "B")
    MEL.connect_material_property(mul_a, "", unreal.MaterialProperty.MP_OPACITY_MASK)

    normal = tex("Normal", 600, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, POR_DEFECTO + "nor_gl_1k")
    MEL.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)
    rug = nodo(unreal.MaterialExpressionScalarParameter, -900, 850)
    rug.set_editor_property("parameter_name", "Rugosidad")
    rug.set_editor_property("default_value", 0.8)
    MEL.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # Viento: las puntas (lo alto de cada planta) se mecen; la base queda quieta
    viento = nodo(unreal.MaterialExpressionMaterialFunctionCall, -300, 1000)
    # load_object y no load_asset: en modo commandlet el registro de assets no conoce el contenido del motor
    funcion = unreal.load_object(None, "/Engine/Functions/Engine_MaterialFunctions01/WorldPositionOffset/"
                                       "SimpleGrassWind.SimpleGrassWind")
    if not funcion:
        hc.error("No encuentro la funcion SimpleGrassWind del motor")
    viento.set_material_function(funcion)
    local = nodo(unreal.MaterialExpressionPreSkinnedPosition, -900, 1000)
    alto = nodo(unreal.MaterialExpressionComponentMask, -760, 1000)
    alto.set_editor_property("r", False)
    alto.set_editor_property("g", False)
    alto.set_editor_property("b", True)
    MEL.connect_material_expressions(local, "", alto, "")
    escala_alto = nodo(unreal.MaterialExpressionScalarParameter, -900, 1100)
    escala_alto.set_editor_property("parameter_name", "AlturaViento")
    escala_alto.set_editor_property("default_value", 1200.0)
    div_v = nodo(unreal.MaterialExpressionDivide, -620, 1050)
    MEL.connect_material_expressions(alto, "", div_v, "A")
    MEL.connect_material_expressions(escala_alto, "", div_v, "B")
    sat_v = nodo(unreal.MaterialExpressionSaturate, -500, 1050)
    MEL.connect_material_expressions(div_v, "", sat_v, "")
    peso = nodo(unreal.MaterialExpressionMultiply, -400, 1050)
    MEL.connect_material_expressions(sat_v, "", peso, "A")
    MEL.connect_material_expressions(sat_v, "", peso, "B")
    fuerza = nodo(unreal.MaterialExpressionScalarParameter, -620, 1200)
    fuerza.set_editor_property("parameter_name", "FuerzaViento")
    fuerza.set_editor_property("default_value", 0.6)
    vel = nodo(unreal.MaterialExpressionScalarParameter, -620, 1300)
    vel.set_editor_property("parameter_name", "VelocidadViento")
    vel.set_editor_property("default_value", 0.4)
    MEL.connect_material_expressions(fuerza, "", viento, "WindIntensity")
    MEL.connect_material_expressions(peso, "", viento, "WindWeight")
    MEL.connect_material_expressions(vel, "", viento, "WindSpeed")
    cero = nodo(unreal.MaterialExpressionConstant3Vector, -620, 1400)  # la funcion exige esta entrada
    MEL.connect_material_expressions(cero, "", viento, "AdditionalWPO")
    MEL.connect_material_property(viento, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    try:
        mat.set_editor_property("max_world_position_offset_displacement", 60.0)
    except Exception:  # noqa: BLE001
        pass
    MEL.recompile_material(mat)
    EAL.set_metadata_tag(mat, "version", str(VERSION_MAESTRO))
    EAL.save_loaded_asset(mat)
    hc.informar("Material maestro (re)creado: %s v%d" % (MAESTRO, VERSION_MAESTRO))
    return mat

def textura(carpeta_ue, carpeta_disco, nombre, srgb):
    """Devuelve la textura <nombre> de la carpeta; si no esta, la importa desde textures/<nombre>.png."""
    ruta = "%s/%s" % (carpeta_ue, nombre)
    if not EAL.does_asset_exist(ruta):
        candidatos = [os.path.join(carpeta_disco, "textures", nombre + ext) for ext in (".png", ".jpg")]
        png = next((c for c in candidatos if os.path.exists(c)), None)
        if not png:
            return None
        t = unreal.AssetImportTask()
        t.filename = png
        t.destination_path = carpeta_ue
        t.automated = True
        t.replace_existing = True
        t.save = True
        HERR.import_asset_tasks([t])
    tex = EAL.load_asset(ruta)
    if tex:
        tex.set_editor_property("srgb", srgb)
        if not srgb and "nor" in nombre:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        EAL.save_loaded_asset(tex)
    return tex


def arreglar(ident, maestro):
    carpeta_ue = "/Game/Assets/PolyHaven/" + ident
    carpeta_disco = os.path.join(RAIZ, "SourceAssets", "PolyHaven", ident)
    dir_tex = os.path.join(carpeta_disco, "textures")
    if not EAL.does_directory_exist(carpeta_ue) or not os.path.isdir(dir_tex):
        return
    alfas = [f[:-4] for f in os.listdir(dir_tex) if "_alpha_" in f and f.endswith(".png")]
    nuevos = {}
    for nombre_alfa in alfas:
        base, res = nombre_alfa.split("_alpha_")
        mat_original = EAL.load_asset("%s/%s" % (carpeta_ue, base))
        t_alfa = textura(carpeta_ue, carpeta_disco, nombre_alfa, True)
        t_color = textura(carpeta_ue, carpeta_disco, "%s_diff_%s" % (base, res), True)
        t_normal = textura(carpeta_ue, carpeta_disco, "%s_nor_gl_%s" % (base, res), False)
        if not t_alfa or not t_color:
            hc.informar("  %s: faltan texturas de %s" % (ident, base))
            continue
        ruta_mi = "%s/MI_%s" % (carpeta_ue, base)
        mi = EAL.load_asset(ruta_mi) if EAL.does_asset_exist(ruta_mi) else HERR.create_asset(
            "MI_" + base, carpeta_ue, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, maestro)
        MEL.set_material_instance_texture_parameter_value(mi, "Color", t_color)
        MEL.set_material_instance_texture_parameter_value(mi, "Recorte", t_alfa)
        if t_normal:
            MEL.set_material_instance_texture_parameter_value(mi, "Normal", t_normal)
        tinte = TINTES.get(base, (1.0, 1.0, 1.0, 0.0))
        MEL.set_material_instance_vector_parameter_value(mi, "Tinte", unreal.LinearColor(tinte[0], tinte[1], tinte[2], 1.0))
        MEL.set_material_instance_scalar_parameter_value(mi, "QuitarColor", tinte[3])
        EAL.save_loaded_asset(mi)
        nuevos[base] = (mat_original, mi)

    for malla in hc.mallas_en_carpeta(carpeta_ue):
        cambiada = False
        mats = malla.get_editor_property("static_materials")
        for i, sm in enumerate(mats):
            actual = sm.get_editor_property("material_interface")
            nombre = actual.get_name() if actual else str(sm.get_editor_property("material_slot_name"))
            nombre = nombre[3:] if nombre.startswith("MI_") else nombre
            if nombre in nuevos:
                malla.set_material(i, nuevos[nombre][1])
                cambiada = True
        ajustes = malla.get_editor_property("nanite_settings")
        forma = unreal.NaniteShapePreservation.VOXELIZE  # vegetacion: de lejos no se queda en palos
        if ident in CESPED:
            if ajustes.enabled:
                ajustes.enabled = False
                malla.set_editor_property("nanite_settings", ajustes)
                cambiada = True
        elif not ajustes.enabled or ajustes.shape_preservation != forma:
            ajustes.enabled = True
            ajustes.shape_preservation = forma
            malla.set_editor_property("nanite_settings", ajustes)
            cambiada = True
        if cambiada:
            EAL.save_loaded_asset(malla)
    hc.informar("  %s: %d materiales de hojas arreglados, Nanite %s" % (ident, len(nuevos), "quitado" if ident in CESPED else "activado"))


def main():
    maestro = material_maestro()
    solo = hc.argumentos().get("solo")
    ids = solo or ARBOLES
    for ident in ids:
        arreglar(ident, maestro)
    hc.informar("Follaje arreglado.")


main()
hc.terminar()
