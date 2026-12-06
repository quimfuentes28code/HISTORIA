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

import math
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

REALES_M = 1500.0       # hasta aqui se ven los arboles de verdad (se desvanecen en los ultimos 200 m)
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



# Borra las laminas vistas de canto; la de arriba solo se ve mirando desde arriba (N = frente de la lamina)
CODIGO_CANTO = """float arriba = 1.0 - saturate(length(N) * 4.0);
float lado = saturate((abs(dot(CamL.xy, N)) - 0.3) / 0.3);
float techo = saturate((abs(CamL.z) - 0.55) / 0.25);
return lerp(lado, techo, arriba);"""


def entrada(nombre):
    """Entrada con nombre de un nodo Custom (HLSL)."""
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", nombre)
    return ci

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


# ---------------------------------------------------------------------------------------------------------------
# Impostores (2026-12-06): en vez de conos y bolas, laminas cruzadas con fotos del propio arbol (como SpeedTree).
# Fotos: Scripts/Python/fotos_impostores.py; atlas: Tools/componer_impostores.py (en Saved/Historia/impostores).
# Malla: 3 laminas verticales (0, 60 y 120 grados; cada cara muestra la foto de su lado) y una horizontal con la
# foto desde arriba. El material elige la foto segun desde que lado se mire la lamina.
# ---------------------------------------------------------------------------------------------------------------
IMPOSTORES = os.path.join(RAIZ, "Saved", "Historia", "impostores")


def importar_textura(png, nombre, srgb):
    ruta = CARPETA + "/" + nombre
    t = unreal.AssetImportTask()
    t.filename = png
    t.destination_path = CARPETA
    t.destination_name = nombre
    t.automated = True
    t.replace_existing = True
    t.save = False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    tex = EAL.load_asset(ruta)
    if not tex:
        return None
    tex.set_editor_property("srgb", srgb)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    # Que de lejos (texturas pequenas) la copa no se adelgace ni se vuelva un borron
    try:
        tex.set_editor_property("do_scale_mips_for_alpha_coverage", True)
        tex.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0.0, 0.0, 0.0, 0.45))
    except Exception:  # noqa: BLE001
        pass
    EAL.save_loaded_asset(tex)
    return tex


def material_impostor(tex_c, tex_n):
    """tex_c / tex_n: texturas por defecto (la de normales tiene que ser lineal, si no el material no compila)."""
    ruta = CARPETA + "/M_Impostor"
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Impostor", CARPETA, unreal.Material,
                                                                 unreal.MaterialFactoryNew())

    def e(clase, x, y, **props):
        n = expr(m, clase, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def c(a, sa, b, sb):
        MEL.connect_material_expressions(a, sa, b, sb)

    def op(clase, a, b, x, y, sa="", sb=""):
        n = e(clase, x, y)
        c(a, sa, n, "A")
        c(b, sb, n, "B")
        return n

    def k(v, x, y):
        return e(unreal.MaterialExpressionConstant, x, y, r=v)

    def mascara(n, canales, x, y):
        r = e(unreal.MaterialExpressionComponentMask, x, y, r="r" in canales, g="g" in canales, b="b" in canales,
              a="a" in canales)
        c(n, "", r, "")
        return r

    uv0 = e(unreal.MaterialExpressionTextureCoordinate, -2200, 0, coordinate_index=0)
    uv1 = e(unreal.MaterialExpressionTextureCoordinate, -2200, 200, coordinate_index=1)  # foto de cada cara
    uv2 = e(unreal.MaterialExpressionTextureCoordinate, -2200, 400, coordinate_index=2)  # hacia donde mira la lamina
    u, v = mascara(uv0, "r", -2000, 0), mascara(uv0, "g", -2000, 80)
    delante, detras = mascara(uv1, "r", -2000, 200), mascara(uv1, "g", -2000, 280)
    # Lado desde el que se mira: direccion a la camara (en el espacio del arbol) contra el frente de la lamina
    cam = e(unreal.MaterialExpressionCameraVectorWS, -2200, 600)
    cam_l = e(unreal.MaterialExpressionTransform, -2000, 600,
              transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
              transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    c(cam, "", cam_l, "")
    frente = op(unreal.MaterialExpressionDotProduct, mascara(cam_l, "rg", -1850, 600), uv2, -1700, 500)
    lado = e(unreal.MaterialExpressionSaturate, -1450, 500)
    c(op(unreal.MaterialExpressionMultiply, frente, k(10000.0, -1700, 650), -1550, 500), "", lado, "")
    foto = e(unreal.MaterialExpressionLinearInterpolate, -1300, 200)
    c(detras, "", foto, "A")
    c(delante, "", foto, "B")
    c(lado, "", foto, "Alpha")
    u_inv = e(unreal.MaterialExpressionOneMinus, -1800, -60)
    c(u, "", u_inv, "")
    u2 = e(unreal.MaterialExpressionLinearInterpolate, -1300, 0)
    c(u_inv, "", u2, "A")
    c(u, "", u2, "B")
    c(lado, "", u2, "Alpha")
    col = op(unreal.MaterialExpressionFmod, foto, k(4.0, -1300, 320), -1150, 200)
    fila = e(unreal.MaterialExpressionFloor, -1000, 300)
    c(op(unreal.MaterialExpressionDivide, foto, k(4.0, -1150, 420), -1150, 350), "", fila, "")
    au = op(unreal.MaterialExpressionDivide, op(unreal.MaterialExpressionAdd, col, u2, -1000, 100), k(4.0, -1000, 0), -850, 100)
    av = op(unreal.MaterialExpressionDivide, op(unreal.MaterialExpressionAdd, fila, v, -850, 300), k(2.0, -850, 400), -700, 300)
    uv = op(unreal.MaterialExpressionAppendVector, au, av, -550, 200)
    tc = e(unreal.MaterialExpressionTextureSampleParameter2D, -400, 0, parameter_name="Color",
           sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, texture=tex_c)
    c(uv, "", tc, "UVs")
    tn = e(unreal.MaterialExpressionTextureSampleParameter2D, -400, 300, parameter_name="Normal",
           sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, texture=tex_n)
    c(uv, "", tn, "UVs")
    var = e(unreal.MaterialExpressionLinearInterpolate, -250, -150, const_a=0.85, const_b=1.1)
    c(e(unreal.MaterialExpressionPerInstanceRandom, -400, -150), "", var, "Alpha")
    base = op(unreal.MaterialExpressionMultiply, tc, var, -100, 0, "RGB", "")
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    # normales de la foto (del arbol, de 0..1 a -1..1) pasadas al mundo segun el giro de cada copia
    n = op(unreal.MaterialExpressionSubtract, op(unreal.MaterialExpressionMultiply, tn, k(2.0, -250, 400), -150, 300, "RGB", ""),
           k(1.0, -150, 420), -50, 300)
    n_w = e(unreal.MaterialExpressionTransform, 100, 300,
            transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
            transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    c(n, "", n_w, "")
    MEL.connect_material_property(n_w, "", unreal.MaterialProperty.MP_NORMAL)
    m.set_editor_property("tangent_space_normal", False)
    MEL.connect_material_property(k(0.85, 100, 500), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(k(0.25, 100, 560), "", unreal.MaterialProperty.MP_SPECULAR)
    # de cerca se recorta (ahi ya esta el arbol de verdad)
    prof = e(unreal.MaterialExpressionPixelDepth, -400, 700)
    r2 = e(unreal.MaterialExpressionSubtract, -250, 700, const_b=CERCA_CM)
    c(prof, "", r2, "A")
    d2 = e(unreal.MaterialExpressionDivide, -100, 700, const_b=TRANSICION_CM)
    c(r2, "", d2, "A")
    s2 = e(unreal.MaterialExpressionSaturate, 50, 700)
    c(d2, "", s2, "")
    # Laminas de canto (se verian como rayas o bloques): se borran; la de arriba solo se ve mirando desde arriba
    canto = e(unreal.MaterialExpressionCustom, -100, 850, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1,
              description="CantoLaminas",
              code=CODIGO_CANTO,
              inputs=[entrada("CamL"), entrada("N")])
    c(cam_l, "", canto, "CamL")
    c(uv2, "", canto, "N")
    vis = op(unreal.MaterialExpressionMultiply, s2, canto, 100, 800)
    MEL.connect_material_property(op(unreal.MaterialExpressionMultiply, tc, vis, 200, 650, "A", ""), "",
                                  unreal.MaterialProperty.MP_OPACITY_MASK)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("opacity_mask_clip_value", 0.45)
    m.set_editor_property("two_sided", True)
    for prop in ("used_with_instanced_static_meshes", "used_with_nanite"):
        try:
            m.set_editor_property(prop, True)
        except Exception:  # noqa: BLE001
            pass
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def malla_impostor():
    """Laminas de 1 m de ancho y 1 m de alto, base en Z = 0 (la copia se escala al tamano del arbol)."""
    V, U0, U1, U2, T = [], [], [], [], []

    def lamina(esquinas, uvs, fotos, normal):
        b = len(V)
        V.extend(esquinas)
        U0.extend(uvs)
        U1.extend([fotos] * 4)
        U2.extend([normal] * 4)
        T.extend([(b, b + 1, b + 2), (b, b + 2, b + 3)])

    for i in range(3):
        a = math.radians(i * 60.0)
        rx, ry = math.sin(a) * 50.0, -math.cos(a) * 50.0     # derecha en la foto de este lado
        lamina([(-rx, -ry, 100.0), (rx, ry, 100.0), (rx, ry, 0.0), (-rx, -ry, 0.0)],
               [(0, 0), (1, 0), (1, 1), (0, 1)], (float(i), float(i + 3)), (math.cos(a), math.sin(a)))
    # desde arriba: en la foto, derecha = +Y y arriba = +X
    z = 55.0
    lamina([(50.0, -50.0, z), (50.0, 50.0, z), (-50.0, 50.0, z), (-50.0, -50.0, z)],
           [(0, 0), (1, 0), (1, 1), (0, 1)], (6.0, 6.0), (0.0, 0.0))
    dm = unreal.DynamicMesh()
    buf = unreal.GeometryScriptSimpleMeshBuffers()
    buf.set_editor_property("vertices", [unreal.Vector(*p) for p in V])
    buf.set_editor_property("uv0", [unreal.Vector2D(*p) for p in U0])
    buf.set_editor_property("uv1", [unreal.Vector2D(*p) for p in U1])
    buf.set_editor_property("uv2", [unreal.Vector2D(*p) for p in U2])
    buf.set_editor_property("triangles", [unreal.IntVector(*t) for t in T])
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, buf, 0, False)
    unreal.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())
    return dm


SUSTITUTOS = {
    "fir_tree_01": ["Tree_Norway_Spruce"], "pine_tree_01": ["Tree_Baltic_Pine", "Tree_Norway_Spruce"],
    "fir_sapling_medium": ["Tree_Norway_Spruce"], "pine_sapling_medium": ["Tree_Baltic_Pine", "Tree_Norway_Spruce"],
    "EuropeanBeech": ["Tree_Hornbeam", "BlackAlder"], "searsia_burchellii": ["tree_small_02", "island_tree_0"],
    "BlackAlder": ["Tree_Hornbeam"], "Tree_Hornbeam": ["BlackAlder"],
}


def crear_impostores():
    """Clave de especie -> malla impostor, para las especies que tengan atlas en este PC."""
    if not os.path.isdir(IMPOSTORES):
        return {}
    m = None
    dm = None
    salida = {}
    for clave, _, _ in TABLA:
        png_c = os.path.join(IMPOSTORES, "T_Imp_%s_C.png" % clave)
        png_n = os.path.join(IMPOSTORES, "T_Imp_%s_N.png" % clave)
        if not (os.path.exists(png_c) and os.path.exists(png_n)):
            continue
        tc = importar_textura(png_c, "T_Imp_%s_C" % clave, True)
        tn = importar_textura(png_n, "T_Imp_%s_N" % clave, False)
        if m is None:
            m = material_impostor(tc, tn)
            dm = malla_impostor()
        ruta_mi = "%s/MI_Imp_%s" % (CARPETA, clave)
        mi = EAL.load_asset(ruta_mi) if EAL.does_asset_exist(ruta_mi) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "MI_Imp_" + clave, CARPETA, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, m)
        MEL.set_material_instance_texture_parameter_value(mi, "Color", tc)
        MEL.set_material_instance_texture_parameter_value(mi, "Normal", tn)
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
        salida[clave] = crear_malla("Imp_" + clave, dm, mi)
    # Especies sin modelo en este PC: la foto de otra parecida (mejor que una forma redonda)
    for clave, otras in SUSTITUTOS.items():
        if clave not in salida:
            for o in otras:
                if o in salida:
                    salida[clave] = salida[o]
                    break
    return salida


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
    global CERCA_CM
    a = hc.argumentos()
    reales_cm = float(a.get("arboles_reales_m", REALES_M)) * 100.0
    CERCA_CM = reales_cm - 30000.0   # el lejano aparece mientras el de verdad se desvanece
    tabla = crear_assets()
    hc.informar("Formas lejanas: %d modelos de arbol" % len(tabla))
    if not a.get("sin_impostores"):
        imp = crear_impostores()
        tabla.update(imp)
        hc.informar("Con fotos (impostores): %d especies; el resto, formas sencillas" % len(imp))
    if a.get("solo_assets"):
        return
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    grupos = sum(c.cambiar_distancia_arboles(reales_cm - 20000.0, reales_cm, 50000.0)
                 for c in hc.actores().get_all_level_actors() if isinstance(c, unreal.ArbolesCelda))
    hc.informar("Arboles de verdad hasta %.0f m (%d grupos)" % (reales_cm / 100.0, grupos))
    aplicar(tabla, int(a.get("uno_de_cada", 2)), float(a.get("fin_m", 30000)) * 100.0)
    hc.guardar_todo()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        hc.error("Fallo: %s" % e)
    hc.terminar()
