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
           "pine_tree_01", "fir_sapling", "pine_sapling_small", "othonna_cerarioides", "wild_rooibos_bush", "shrub_03",
           "shrub_04", "dead_quiver_trunk", "tree_stump_01",
           "grass_bermuda_01", "weed_plant_02", "dandelion_01", "flower_ursinia"]
# Cesped (LandscapeGrass): sin Nanite. Con Nanite en modo voxel las plantas pequenas salian como manchas negras.
CESPED = ("grass_bermuda_01", "weed_plant_02", "dandelion_01", "flower_ursinia")


VERSION_MAESTRO = 11  # subir al cambiar el grafo: el material se reconstruye en su sitio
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


# Nanite de la vegetacion: "Preserve Area" en todas. En modo voxel los arboles se quedaban en ramas peladas
# desde unos 50 m; con "Preserve Area" conservan la copa hasta 400 m (comprobado con capturas, 2026-12-04).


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

    # Viento propio y suave: las puntas (lo alto de cada planta) se mecen unos centimetros; la base queda quieta.
    # (El SimpleGrassWind del motor, con coordenadas de un mapa tan grande, lanzaba las hojas al cielo.)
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
    # sin(tiempo * velocidad + fase de cada arbol) * amplitud * peso, en X e Y
    tiempo = nodo(unreal.MaterialExpressionTime, -900, 1250)
    vel = nodo(unreal.MaterialExpressionScalarParameter, -900, 1320)
    vel.set_editor_property("parameter_name", "VelocidadViento")
    vel.set_editor_property("default_value", 1.3)
    t_vel = nodo(unreal.MaterialExpressionMultiply, -760, 1280)
    MEL.connect_material_expressions(tiempo, "", t_vel, "A")
    MEL.connect_material_expressions(vel, "", t_vel, "B")
    azar = nodo(unreal.MaterialExpressionPerInstanceRandom, -900, 1400)
    fase = nodo(unreal.MaterialExpressionMultiply, -760, 1400)
    MEL.connect_material_expressions(azar, "", fase, "A")
    seis = nodo(unreal.MaterialExpressionConstant, -900, 1460)
    seis.set_editor_property("r", 6.28)
    MEL.connect_material_expressions(seis, "", fase, "B")
    arg = nodo(unreal.MaterialExpressionAdd, -620, 1320)
    MEL.connect_material_expressions(t_vel, "", arg, "A")
    MEL.connect_material_expressions(fase, "", arg, "B")
    seno = nodo(unreal.MaterialExpressionSine, -500, 1320)
    seno.set_editor_property("period", 6.28)
    MEL.connect_material_expressions(arg, "", seno, "")
    amp = nodo(unreal.MaterialExpressionScalarParameter, -620, 1500)
    amp.set_editor_property("parameter_name", "FuerzaViento")
    amp.set_editor_property("default_value", 18.0)  # centimetros en la punta
    m1 = nodo(unreal.MaterialExpressionMultiply, -380, 1320)
    MEL.connect_material_expressions(seno, "", m1, "A")
    MEL.connect_material_expressions(peso, "", m1, "B")
    m2 = nodo(unreal.MaterialExpressionMultiply, -260, 1320)
    MEL.connect_material_expressions(m1, "", m2, "A")
    MEL.connect_material_expressions(amp, "", m2, "B")
    direccion = nodo(unreal.MaterialExpressionConstant3Vector, -380, 1450)
    direccion.set_editor_property("constant", unreal.LinearColor(0.8, 0.6, 0.0, 0.0))
    wpo = nodo(unreal.MaterialExpressionMultiply, -150, 1350)
    MEL.connect_material_expressions(m2, "", wpo, "A")
    MEL.connect_material_expressions(direccion, "", wpo, "B")
    MEL.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    try:
        mat.set_editor_property("max_world_position_offset_displacement", 30.0)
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


# Arboles con tronco: su choque es solo una capsula en el tronco (Poly Haven trae una forma que envuelve
# todo el arbol, copa incluida, y el personaje no podia pasar entre dos arboles aunque hubiera hueco).
CON_TRONCO = ("fir_tree_01", "fir_sapling_medium", "pine_sapling_medium", "jacaranda_tree", "tree_small_02",
              "island_tree_01", "island_tree_02", "island_tree_03", "searsia_burchellii", "quiver_tree_01",
              "quiver_tree_02", "pine_tree_01")


def capsula_tronco(malla):
    """Cambia el choque de la malla por una capsula vertical en la base del tronco. Devuelve True si cambio."""
    bs = malla.get_editor_property("body_setup")
    if not bs:
        return False
    caja = malla.get_bounding_box()
    alto = caja.max.z - caja.min.z
    # Grosor del tronco aproximado por la altura del arbol (sin la escala con que se planta)
    radio = min(max(alto * 0.012, 10.0), 40.0)
    largo = min(alto * 0.35, 450.0)
    centro = unreal.Vector((caja.min.x + caja.max.x) * 0.5, (caja.min.y + caja.max.y) * 0.5, caja.min.z + largo * 0.5)
    try:
        if malla.get_editor_property("complex_collision_mesh"):
            return False  # ya choca con su corteza (choques_arboles.py): no se toca
    except Exception:  # noqa: BLE001
        pass
    ag = bs.get_editor_property("agg_geom")
    sph = ag.get_editor_property("sphyl_elems")
    if len(sph) >= 2:
        return False  # ya tiene el choque preciso por rodajas (choques_arboles.py): no se toca
    if (len(sph) == 1 and not ag.get_editor_property("convex_elems") and not ag.get_editor_property("box_elems")
            and abs(sph[0].get_editor_property("radius") - radio) < 0.5
            and bs.get_editor_property("collision_trace_flag") == unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX):
        return False
    # Choque complejo = el simple: si no, Unreal prepara un choque con los millones de triangulos del arbol
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    # (sin ventana el subsistema no existe: entonces se usa la biblioteca antigua, que hace lo mismo)
    smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) or unreal.EditorStaticMeshLibrary
    smes.remove_collisions_with_notification(malla, False)
    smes.add_simple_collisions_with_notification(malla, unreal.ScriptCollisionShapeType.CAPSULE, False)
    bs = malla.get_editor_property("body_setup")
    ag = bs.get_editor_property("agg_geom")
    e = unreal.KSphylElem()
    e.set_editor_property("center", centro)
    e.set_editor_property("radius", radio)
    e.set_editor_property("length", max(largo - 2 * radio, 1.0))
    ag.set_editor_property("sphyl_elems", [e])
    ag.set_editor_property("convex_elems", [])
    ag.set_editor_property("box_elems", [])
    ag.set_editor_property("sphere_elems", [])
    bs.set_editor_property("agg_geom", ag)
    return True


def arreglar(ident, maestro):
    carpeta_ue = "/Game/Assets/PolyHaven/" + ident
    carpeta_disco = os.path.join(RAIZ, "SourceAssets", "PolyHaven", ident)
    dir_tex = os.path.join(carpeta_disco, "textures")
    if not EAL.does_directory_exist(carpeta_ue) or not os.path.isdir(dir_tex):
        return
    alfas = [f[:-4] for f in os.listdir(dir_tex) if "_alpha_" in f and f.endswith(".png")]
    # Si hay varias resoluciones de la misma hoja (1k y 2k, Tools/hojas_2k.py), se usa la mas alta
    mejor = {}
    for nombre_alfa in alfas:
        base, res = nombre_alfa.split("_alpha_")
        if base not in mejor or int(res.rstrip("k")) > int(mejor[base].split("_alpha_")[1].rstrip("k")):
            mejor[base] = nombre_alfa
    alfas = sorted(mejor.values())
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
            # Algunos modelos (searsia) tienen la hoja en un hueco "<base>_leaves" aparte: tambien lleva el material nuevo
            if nombre not in nuevos and nombre.endswith("_leaves") and nombre[:-7] in nuevos:
                nombre = nombre[:-7]
            if nombre in nuevos:
                malla.set_material(i, nuevos[nombre][1])
                cambiada = True
        if ident in CON_TRONCO and capsula_tronco(malla):
            cambiada = True
        ajustes = malla.get_editor_property("nanite_settings")
        forma = unreal.NaniteShapePreservation.PRESERVE_AREA  # de lejos conserva la copa (en voxel se pelaba)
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
