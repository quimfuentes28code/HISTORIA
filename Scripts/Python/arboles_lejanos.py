"""Arboles lejanos: que el bosque se siga viendo hasta el horizonte sin perder fluidez.

Los arboles de verdad desaparecen a ~1 km (son muy pesados). A partir de ahi cada arbol se sustituye por una version
muy simple: un cono (pinos, abetos, cipreses) o una copa redonda sobre un tronco (el resto), con el color de su copa
(verde, rosa de los cerezos, rojo de los arces, amarillo de los abedules...). Cada copia toma el tamano y la posicion
del arbol real. De cerca se encogen hasta desaparecer (el material las encoge segun la distancia a la camara), asi
que no se ven a la vez que el arbol de verdad.

Crea (se puede repetir; no va en Git, cada PC lo crea con Tools/PrepararArboles.ps1):
  /Game/Assets/Fab/ArbolesLejanos/M_ArbolLejano y SM_Lejano_<forma>_<color>
y anade los lejanos a todos los trozos de arboles de L_GranContinente (AArbolesCelda::CrearLejanos).
Argumentos (JSON, opcionales): {"uno_de_cada": 2, "fin_m": 30000, "solo_assets": false}
"""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
CARPETA = "/Game/Assets/Fab/ArbolesLejanos"
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary

CERCA_CM = 85000.0      # a esta distancia de la camara el lejano ya no se ve (encogido del todo)
TRANSICION_CM = 15000.0  # y aqui ya tiene su tamano entero (los arboles reales se desvanecen de 950 a 1150 m)

COLORES = {
    "verde": (0.045, 0.085, 0.03),
    "oscuro": (0.025, 0.05, 0.025),     # coniferas
    "nevado": (0.55, 0.6, 0.62),        # coniferas con nieve (zona norte)
    "rosa": (0.6, 0.33, 0.42),
    "rojo": (0.33, 0.045, 0.03),
    "amarillo": (0.45, 0.33, 0.05),
    "claro": (0.08, 0.12, 0.035),
}
# trozo de la ruta del modelo -> (forma, color). La primera que coincida.
TABLA = [
    ("Tree_Norway_Spruce", "cono", "oscuro"), ("Tree_Baltic_Pine", "cono", "oscuro"),
    ("Tree_Japanese_Cypress", "cono", "oscuro"), ("Tree_Aleppo_Pine", "copa", "oscuro"),
    ("fir_tree_01", "cono", "oscuro"), ("pine_tree_01", "cono", "oscuro"),
    ("fir_sapling_medium", "cono", "oscuro"), ("pine_sapling_medium", "cono", "oscuro"),
    ("Tree_Yoshino_Cherry", "copa", "rosa"), ("Tree_Norway_Maple", "copa", "rojo"),
    ("Tree_Silver_Birch", "copa", "amarillo"), ("Tree_Hornbeam", "copa", "verde"),
    ("Tree_Goat_Willow", "copa", "claro"), ("Tree_European_Aspen", "copa", "claro"),
    ("BlackAlder", "copa", "verde"), ("EuropeanBeech", "copa", "verde"),
    ("tree_small_02", "copa", "claro"), ("island_tree_0", "copa", "verde"),
    ("jacaranda_tree", "copa", "verde"), ("searsia_burchellii", "copa", "claro"),
]


def expr(m, clase, x, y):
    return MEL.create_material_expression(m, clase, x, y)


def crear_material():
    ruta = CARPETA + "/M_ArbolLejano"
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_ArbolLejano", CARPETA, unreal.Material,
                                                                 unreal.MaterialFactoryNew())
    color = expr(m, unreal.MaterialExpressionVectorParameter, -600, -200)
    color.set_editor_property("parameter_name", "Color")
    color.set_editor_property("default_value", unreal.LinearColor(0.05, 0.09, 0.03, 1))
    # Algo mas claro arriba (luz del cielo) y algo de variacion por copia
    normal_z = expr(m, unreal.MaterialExpressionVertexNormalWS, -900, 0)
    z = expr(m, unreal.MaterialExpressionComponentMask, -750, 0)
    z.set_editor_property("r", False)
    z.set_editor_property("g", False)
    z.set_editor_property("b", True)
    MEL.connect_material_expressions(normal_z, "", z, "")
    luz = expr(m, unreal.MaterialExpressionLinearInterpolate, -600, 0)
    luz.set_editor_property("const_a", 0.75)
    luz.set_editor_property("const_b", 1.15)
    MEL.connect_material_expressions(z, "", luz, "Alpha")
    var = expr(m, unreal.MaterialExpressionPerInstanceRandom, -750, 150)
    var2 = expr(m, unreal.MaterialExpressionLinearInterpolate, -600, 150)
    var2.set_editor_property("const_a", 0.8)
    var2.set_editor_property("const_b", 1.2)
    MEL.connect_material_expressions(var, "", var2, "Alpha")
    mul1 = expr(m, unreal.MaterialExpressionMultiply, -400, -100)
    MEL.connect_material_expressions(color, "", mul1, "A")
    MEL.connect_material_expressions(luz, "", mul1, "B")
    mul2 = expr(m, unreal.MaterialExpressionMultiply, -250, -50)
    MEL.connect_material_expressions(mul1, "", mul2, "A")
    MEL.connect_material_expressions(var2, "", mul2, "B")
    MEL.connect_material_property(mul2, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rug = expr(m, unreal.MaterialExpressionConstant, -250, 100)
    rug.set_editor_property("r", 0.95)
    MEL.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # Encogerse de cerca: desplazamiento = (centro de la copia - vertice) * (1 - k),
    # k = saturar((distancia a la camara - CERCA) / TRANSICION)
    cam = expr(m, unreal.MaterialExpressionCameraPositionWS, -1100, 400)
    # Pie de cada copia: el origen local pasado al mundo (con instancias es el de cada copia; "Object Position"
    # daria el centro de todo el trozo y las copias se encogian hacia alli, flotando)
    origen = expr(m, unreal.MaterialExpressionConstant3Vector, -1300, 500)
    origen.set_editor_property("constant", unreal.LinearColor(0, 0, 0, 0))
    obj = expr(m, unreal.MaterialExpressionTransformPosition, -1100, 500)
    obj.set_editor_property("transform_source_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    obj.set_editor_property("transform_type", unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    MEL.connect_material_expressions(origen, "", obj, "")
    dist = expr(m, unreal.MaterialExpressionDistance, -950, 450)
    MEL.connect_material_expressions(cam, "", dist, "A")
    MEL.connect_material_expressions(obj, "", dist, "B")
    resta = expr(m, unreal.MaterialExpressionSubtract, -800, 450)
    resta.set_editor_property("const_b", CERCA_CM)
    MEL.connect_material_expressions(dist, "", resta, "A")
    div = expr(m, unreal.MaterialExpressionDivide, -650, 450)
    div.set_editor_property("const_b", TRANSICION_CM)
    MEL.connect_material_expressions(resta, "", div, "A")
    sat = expr(m, unreal.MaterialExpressionSaturate, -500, 450)
    MEL.connect_material_expressions(div, "", sat, "")
    inv = expr(m, unreal.MaterialExpressionOneMinus, -380, 450)
    MEL.connect_material_expressions(sat, "", inv, "")
    pos = expr(m, unreal.MaterialExpressionWorldPosition, -800, 600)
    try:
        pos.set_editor_property("world_position_shader_offset",
                                unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    except Exception:  # noqa: BLE001
        pass
    hacia = expr(m, unreal.MaterialExpressionSubtract, -600, 600)
    MEL.connect_material_expressions(obj, "", hacia, "A")
    MEL.connect_material_expressions(pos, "", hacia, "B")
    wpo = expr(m, unreal.MaterialExpressionMultiply, -250, 500)
    MEL.connect_material_expressions(hacia, "", wpo, "A")
    MEL.connect_material_expressions(inv, "", wpo, "B")
    MEL.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    # Seguro extra: de cerca el pixel se recorta (mascara) aunque el encogido no llegue a cero.
    # Sin esto se veian copias rosas y aplastadas junto al jugador en la zona de los cerezos.
    prof = expr(m, unreal.MaterialExpressionPixelDepth, -800, 800)
    r2 = expr(m, unreal.MaterialExpressionSubtract, -650, 800)
    r2.set_editor_property("const_b", CERCA_CM)
    MEL.connect_material_expressions(prof, "", r2, "A")
    d2 = expr(m, unreal.MaterialExpressionDivide, -500, 800)
    d2.set_editor_property("const_b", TRANSICION_CM)
    MEL.connect_material_expressions(r2, "", d2, "A")
    s2 = expr(m, unreal.MaterialExpressionSaturate, -380, 800)
    MEL.connect_material_expressions(d2, "", s2, "")
    MEL.connect_material_property(s2, "", unreal.MaterialProperty.MP_OPACITY_MASK)  # corte a mitad de transicion
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    try:
        m.set_editor_property("used_with_instanced_static_meshes", True)
        m.set_editor_property("used_with_nanite", True)
    except Exception:  # noqa: BLE001
        pass
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def crear_mi(m, nombre, rgb):
    ruta = "%s/MI_Lejano_%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        mi = unreal.load_asset(ruta)
    else:
        mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "MI_Lejano_" + nombre, CARPETA, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, m)
    MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def forma(tipo):
    """Malla dinamica de 1 m de ancho y 1 m de alto con la base en Z = 0."""
    dm = unreal.DynamicMesh()
    P = unreal.GeometryScript_Primitives
    op = unreal.GeometryScriptPrimitiveOptions()
    def t(z, sx=1.0, sy=1.0, sz=1.0):
        return unreal.Transform(unreal.Vector(0, 0, z), unreal.Rotator(0, 0, 0), unreal.Vector(sx, sy, sz))
    if tipo == "cono":
        P.append_cylinder(dm, op, t(0), 4.0, 12.0, 8, 0, True)                       # tronco
        P.append_cone(dm, op, t(8.0), 50.0, 2.0, 92.0, 10, 1, True)
    else:
        P.append_cylinder(dm, op, t(0), 5.0, 40.0, 8, 0, True)
        P.append_sphere_lat_long(dm, op, t(65.0, 1.0, 1.0, 0.72), 50.0, 8, 12)     # copa (35 cm de alta abajo y arriba)
    return dm


def crear_malla(nombre, dm, mi):
    ruta = "%s/SM_Lejano_%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        sm = unreal.load_asset(ruta)
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            dm, sm, unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
    else:
        op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        for k, v in (("enable_nanite", True), ("enable_collision", False)):
            try:
                op.set_editor_property(k, v)
            except Exception:  # noqa: BLE001
                pass
        r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op)
        sm = r[0] if isinstance(r, tuple) else r
    sm.set_material(0, mi)
    try:
        ns = sm.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        sm.set_editor_property("nanite_settings", ns)
    except Exception:  # noqa: BLE001
        pass
    bs = sm.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    return sm


def crear_assets():
    if not EAL.does_directory_exist(CARPETA):
        EAL.make_directory(CARPETA)
    m = crear_material()
    mis = {c: crear_mi(m, c, rgb) for c, rgb in COLORES.items()}
    mallas = {}
    for _, f, c in TABLA:
        clave = "%s_%s" % (f, c)
        if clave not in mallas:
            mallas[clave] = crear_malla(clave, forma(f), mis[c])
    return {k: mallas["%s_%s" % (f, c)] for k, f, c in TABLA}


def aplicar(tabla, uno_de_cada, fin_cm):
    total = 0
    trozos = 0
    for a in hc.actores().get_all_level_actors():
        if not isinstance(a, unreal.ArbolesCelda):
            continue
        n = a.crear_lejanos(tabla, CERCA_CM, fin_cm, uno_de_cada)
        total += n
        trozos += 1
    hc.informar("Arboles lejanos: %d en %d trozos (1 de cada %d, hasta %.0f km)" % (
        total, trozos, uno_de_cada, fin_cm / 100000.0))


def main():
    a = hc.argumentos()
    tabla = crear_assets()
    hc.informar("Formas lejanas: %d modelos de arbol" % len(tabla))
    if a.get("solo_assets"):
        return
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    aplicar(tabla, int(a.get("uno_de_cada", 2)), float(a.get("fin_m", 30000)) * 100.0)
    hc.guardar_todo()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        hc.error("Fallo: %s" % e)
    hc.terminar()
