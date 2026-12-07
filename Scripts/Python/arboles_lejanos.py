"""Arboles lejanos: que el bosque se siga viendo hasta el horizonte sin perder fluidez.

Los arboles de verdad desaparecen a ~1 km (son muy pesados). A partir de ahi cada arbol se sustituye por una version
muy simple: un cono (pinos, abetos, cipreses) o una copa redonda sobre un tronco (el resto), con el color de su copa
(verde, rosa de los cerezos, rojo de los arces, amarillo de los abedules...). Cada copia toma el tamano y la posicion
del arbol real. De cerca se encogen hasta desaparecer (el material las encoge segun la distancia a la camara), asi
que no se ven a la vez que el arbol de verdad.

Crea (se puede repetir; no va en Git, cada PC lo crea con Tools/PrepararArboles.ps1):
  /Game/Assets/Fab/ArbolesLejanos/M_ArbolLejano y SM_Lejano_<forma>_<color>
y anade los lejanos a todos los trozos de arboles de L_GranContinente (AArbolesCelda::CrearLejanos).
Argumentos (JSON, opcionales): {"uno_de_cada": 1, "fin_m": 30000, "solo_assets": false}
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



# Impostor: una sola lamina por arbol que gira hacia la camara. El tamano y el giro salen de la matriz de CADA COPIA
# (espacio "Instance"); hasta la 0.15 se usaba el espacio "Local", que en el pixel es el del trozo entero de bosque:
# cada arbol ensenaba la foto de otro lado y se veian laminas de canto (bloques), sobre todo en las copas anchas.
# D = camara - pie del arbol; X, Z = ejes de la copia; UV = esquina; V = vertice - pie
HLSL_LAMINA = """
float H = length(Z) * 100.0; float W = length(X) * 100.0;
float3 c = float3(0.0, 0.0, H * 0.5);
float3 d = D - c;
float lejos = length(d);
float3 dir = d / max(lejos, 1.0);
float lh = max(length(dir.xy), 0.0001);
float2 dh = dir.xy / lh;
"""
HLSL_GIRAR = HLSL_LAMINA + """
if (lejos < Cerca) return -V;
float3 der = float3(dh.y, -dh.x, 0.0);
float3 arr = float3(-dir.z * dh, lh);
float mh = 0.5 * (H * lh + W * abs(dir.z));
return c + der * (UV.x - 0.5) * W + arr * (0.5 - UV.y) * 2.0 * mh - V;
"""
# Sale: x = lado desde el que se mira (0..6, fotos cada 60 grados), y = cuanto se ve desde arriba, zw = giro del arbol
HLSL_VISTA = HLSL_LAMINA + """
float2 gx = normalize(X.xy + float2(0.00001, 0.0));
float2 loc = float2(dot(dh, gx), dot(dh, float2(-gx.y, gx.x)));
return float4(frac(atan2(loc.y, loc.x) / 6.2831853 + 1.0) * 6.0, smoothstep(0.55, 0.85, dir.z), gx);
"""
# Nivel de la textura segun el tamano en pantalla (en Nanite no hay derivadas para UV calculadas asi)
HLSL_NIVEL = """
float px = Depth * 2.0 / (ResolvedView.ViewToClip[0][0] * ResolvedView.ViewSizeAndInvSize.x);
return clamp(log2(256.0 * px / max(H, 100.0)) - 0.5, 0.0, 3.0);
"""
HLSL_CASILLA = """
float k = CUAL;
float2 q = UV;
float m = 0.5 * exp2(ceil(Nivel)) / 256.0;
q = clamp(q, m, 1.0 - m);
return (float2(fmod(k, 4.0), floor(k / 4.0)) + q) / float2(4.0, 2.0);
"""
LADO_A = HLSL_CASILLA.replace("CUAL", "fmod(floor(Vista.x), 6.0)")
LADO_B = HLSL_CASILLA.replace("CUAL", "fmod(floor(Vista.x) + 1.0, 6.0)")
# En la foto de arriba, derecha = +Y y arriba = +X del arbol: se gira con la camara
ARRIBA = HLSL_CASILLA.replace("CUAL", "6.0").replace("float2 q = UV;", """float az = Vista.x / 6.0 * 6.2831853;
float2 dh = float2(cos(az), sin(az));
float2 pl = float2(dh.y, -dh.x) * (UV.x - 0.5) - dh * (0.5 - UV.y);
float2 q = float2(pl.y + 0.5, 0.5 - pl.x);""")
HLSL_PESOS = """
float f = smoothstep(0.3, 0.7, frac(Vista.x));
float3 w = float3((1.0 - f) * (1.0 - Vista.y), f * (1.0 - Vista.y), Vista.y) * float3(Aa, Ab, Ac);
float a = w.x + w.y + w.z;
"""
HLSL_MASCARA = """
// En las versiones pequenas de la foto las ramas finas quedan medio transparentes: se refuerzan para que no se pierdan
return saturate(A * (1.0 + 0.3 * Nivel)) * saturate((Depth - Cerca) / Trans);
"""
HLSL_COLOR = HLSL_PESOS + "return float4((A * w.x + B * w.y + C * w.z) / max(a, 0.001), a);"
HLSL_NORMAL = HLSL_PESOS + """
float3 n = (A * w.x + B * w.y + C * w.z) / max(a, 0.001) * 2.0 - 1.0;
return normalize(float3(n.x * Vista.z - n.y * Vista.w, n.x * Vista.w + n.y * Vista.z, n.z) + float3(0.0, 0.0, 0.001));
"""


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
# Impostores: en vez de conos y bolas, una lamina con fotos del propio arbol que gira hacia la camara.
# Fotos: Scripts/Python/fotos_impostores.py; atlas: Tools/componer_impostores.py (en Saved/Historia/impostores).
# El material mezcla las dos fotos de los lados mas cercanos (hay 6) y, mirando desde arriba, la foto de arriba.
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
    # Siempre cargada entera (son pequenas): Unreal no sabe cuanto detalle pide este material y dejaba solo las
    # versiones minusculas; unas especies se veian como bloques y otras (pinos y abetos) desaparecian.
    tex.set_editor_property("never_stream", True)
    # La copa no se adelgaza de lejos: lo compensa el material (HLSL_PESOS)
    tex.set_editor_property("do_scale_mips_for_alpha_coverage", False)
    EAL.save_loaded_asset(tex)
    return tex


def material_impostor(tex_c, tex_n):
    """tex_c / tex_n: texturas por defecto (la de normales tiene que ser lineal, si no el material no compila)."""
    ruta = CARPETA + "/M_Impostor"
    if EAL.does_asset_exist(ruta):
        m = EAL.load_asset(ruta)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Impostor", CARPETA, unreal.Material,
                                                                     unreal.MaterialFactoryNew())
    F = unreal.CustomMaterialOutputType
    fila = [0]

    def e(clase, **props):
        fila[0] += 110
        n = expr(m, clase, -1600 + (fila[0] % 5) * 60, fila[0])
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def une(a, sa, b, sb):
        if not MEL.connect_material_expressions(a, sa, b, sb):
            hc.error("M_Impostor: no se pudo conectar %s" % sb)

    def custom(codigo, tipo, nombre, **entradas):
        n = e(unreal.MaterialExpressionCustom, code=codigo, output_type=tipo, description=nombre,
              inputs=[entrada(k) for k in entradas])
        for k, v in entradas.items():
            src, sal = v if isinstance(v, tuple) else (v, "")
            une(src, sal, n, k)
        return n

    def eje(x, y, z):
        v = e(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(x, y, z, 0))
        t = e(unreal.MaterialExpressionTransform,
              transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,
              transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        une(v, "", t, "")
        return t

    def al_pixel(n):
        v = e(unreal.MaterialExpressionVertexInterpolator)
        une(n, "", v, "")
        return v

    def resta(a, b):
        n = e(unreal.MaterialExpressionSubtract)
        une(a, "", n, "A")
        une(b, "", n, "B")
        return n

    uv = e(unreal.MaterialExpressionTextureCoordinate)
    pie = e(unreal.MaterialExpressionTransformPosition,
            transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE,
            transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    une(e(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0, 0, 0, 0)), "", pie, "")
    pos = e(unreal.MaterialExpressionWorldPosition,
            world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    d = resta(e(unreal.MaterialExpressionCameraPositionWS), pie)
    x, z = eje(1, 0, 0), eje(0, 0, 1)
    girar = custom(HLSL_GIRAR, F.CMOT_FLOAT3, "LaminaHaciaLaCamara", D=d, X=x, Z=z, UV=uv, V=resta(pos, pie),
                   Cerca=e(unreal.MaterialExpressionConstant, r=CERCA_CM))
    MEL.connect_material_property(girar, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    vista = al_pixel(custom(HLSL_VISTA, F.CMOT_FLOAT4, "Vista", D=d, X=x, Z=z))
    alto = al_pixel(custom("return length(Z) * 100.0;", F.CMOT_FLOAT1, "Alto", Z=z))
    prof = e(unreal.MaterialExpressionPixelDepth)
    nivel = custom(HLSL_NIVEL, F.CMOT_FLOAT1, "Nivel", Depth=prof, H=alto)

    uvs = [custom(cod, F.CMOT_FLOAT2, nom, UV=uv, Vista=vista, Nivel=nivel)
           for cod, nom in ((LADO_A, "LadoA"), (LADO_B, "LadoB"), (ARRIBA, "Arriba"))]

    def muestras(nombre, tex, tipo):
        sal = []
        for q in uvs:
            t = e(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name=nombre, sampler_type=tipo, texture=tex,
                  mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_LEVEL)
            une(q, "", t, "UVs")
            une(nivel, "", t, "Level")
            sal.append(t)
        return sal
    tc = muestras("Color", tex_c, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    tn = muestras("Normal", tex_n, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    alfas = dict(Aa=(tc[0], "A"), Ab=(tc[1], "A"), Ac=(tc[2], "A"))
    color = custom(HLSL_COLOR, F.CMOT_FLOAT4, "Color", Vista=vista, A=(tc[0], "RGB"), B=(tc[1], "RGB"), C=(tc[2], "RGB"), **alfas)
    rgb = e(unreal.MaterialExpressionComponentMask, r=True, g=True, b=True, a=False)
    une(color, "", rgb, "")
    alfa = e(unreal.MaterialExpressionComponentMask, r=False, g=False, b=False, a=True)
    une(color, "", alfa, "")
    var = custom("return lerp(0.85, 1.1, R);", F.CMOT_FLOAT1, "Variacion",
                 R=al_pixel(e(unreal.MaterialExpressionPerInstanceRandom)))
    base = e(unreal.MaterialExpressionMultiply)
    une(rgb, "", base, "A")
    une(var, "", base, "B")
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    normal = custom(HLSL_NORMAL, F.CMOT_FLOAT3, "Normal", Vista=vista, A=(tn[0], "RGB"), B=(tn[1], "RGB"), C=(tn[2], "RGB"), **alfas)
    MEL.connect_material_property(normal, "", unreal.MaterialProperty.MP_NORMAL)
    m.set_editor_property("tangent_space_normal", False)
    MEL.connect_material_property(e(unreal.MaterialExpressionConstant, r=0.85), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(e(unreal.MaterialExpressionConstant, r=0.25), "", unreal.MaterialProperty.MP_SPECULAR)
    # de cerca se recorta (ahi ya esta el arbol de verdad)
    masc = custom(HLSL_MASCARA, F.CMOT_FLOAT1, "Mascara", A=alfa, Depth=prof, Nivel=nivel,
                  Cerca=e(unreal.MaterialExpressionConstant, r=CERCA_CM),
                  Trans=e(unreal.MaterialExpressionConstant, r=TRANSICION_CM))
    MEL.connect_material_property(masc, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("opacity_mask_clip_value", 0.45)
    m.set_editor_property("two_sided", True)
    for prop in ("used_with_instanced_static_meshes", "used_with_nanite"):
        m.set_editor_property(prop, True)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    return m


def malla_impostor():
    """Una lamina de 1 m de ancho y 1 m de alto, base en Z = 0 (la copia se escala al tamano del arbol)."""
    dm = unreal.DynamicMesh()
    buf = unreal.GeometryScriptSimpleMeshBuffers()
    buf.set_editor_property("vertices", [unreal.Vector(x, 0.0, zz) for x, zz in ((-50, 100), (50, 100), (50, 0), (-50, 0))])
    buf.set_editor_property("uv0", [unreal.Vector2D(u, v) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))])
    buf.set_editor_property("triangles", [unreal.IntVector(0, 1, 2), unreal.IntVector(0, 2, 3)])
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
        sm = crear_malla("Imp_" + clave, dm, mi)
        # La lamina gira en la tarjeta grafica: se agranda su caja para que no desaparezca en el borde de la pantalla
        for prop in ("positive_bounds_extension", "negative_bounds_extension"):
            sm.set_editor_property(prop, unreal.Vector(60.0, 60.0, 60.0))
        EAL.save_loaded_asset(sm, only_if_is_dirty=False)
        salida[clave] = sm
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
    aplicar(tabla, int(a.get("uno_de_cada", 1)), float(a.get("fin_m", 30000)) * 100.0)
    hc.guardar_todo()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        hc.error("Fallo: %s" % e)
    hc.terminar()
