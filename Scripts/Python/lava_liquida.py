"""Lava liquida en los volcanes: coladas que fluyen cuesta abajo y lagos de lava en los crateres.

Antes la lava solo estaba pintada en el suelo. Unreal no trae un "plugin de lava" como el de agua (el plugin Water
no dibuja bien superficies en cuestas ni a esa altura), asi que la lava es una superficie propia:
  - una cinta por colada, pegada al terreno (generado/lava.json, lo crea Tools/lava_mapa.py --solo_liquida);
  - un disco por crater, que el borde del crater recorta;
  - material M_LavaLiquida: placas de costra negra con grietas que brillan, que se mueven cuesta abajo sobre
    la lava fundida (textura generado/T_LavaLiquida.png, Tools/textura_lava.py). Alumbra alrededor (Lumen).
Crea /Game/GranContinente/Lava/... y los actores "Lava_Coladas" y "Lava_Lagos" en L_GranContinente
(etiqueta LavaLiquida; se puede repetir: borra los anteriores).
"""

import json
import math
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
CARPETA = "/Game/GranContinente/Lava"
GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
ETIQUETA = "LavaLiquida"
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary


def importar_textura():
    ruta = CARPETA + "/T_LavaLiquida"
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(GEN, "T_LavaLiquida.png"))
    t.set_editor_property("destination_path", CARPETA)
    t.set_editor_property("destination_name", "T_LavaLiquida")
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    tex = unreal.load_asset(ruta)
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    EAL.save_loaded_asset(tex)
    return tex


def crear_material(tex):
    ruta = CARPETA + "/M_LavaLiquida"
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_LavaLiquida", CARPETA, unreal.Material,
                                                                 unreal.MaterialFactoryNew())

    def e(clase, x, y):
        return MEL.create_material_expression(m, clase, x, y)

    def con(a, sa, b, sb):
        MEL.connect_material_expressions(a, sa, b, sb)

    def escalar(nombre, valor, x, y):
        n = e(unreal.MaterialExpressionScalarParameter, x, y)
        n.set_editor_property("parameter_name", nombre)
        n.set_editor_property("default_value", valor)
        return n

    def vector(nombre, v, x, y):
        n = e(unreal.MaterialExpressionVectorParameter, x, y)
        n.set_editor_property("parameter_name", nombre)
        n.set_editor_property("default_value", unreal.LinearColor(*v))
        return n

    def op(clase, a, b, x, y, sa="", sb=""):
        n = e(clase, x, y)
        con(a, sa, n, "A")
        con(b, sb, n, "B")
        return n

    def muestra(uv, x, y):
        s = e(unreal.MaterialExpressionTextureSample, x, y)
        s.set_editor_property("texture", tex)
        s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        con(uv, "", s, "UVs")
        return s

    uv = e(unreal.MaterialExpressionTextureCoordinate, -2000, 0)
    escala = escalar("Escala", 0.35, -2000, 100)
    uv_e = op(unreal.MaterialExpressionMultiply, uv, escala, -1850, 0)
    tiempo = e(unreal.MaterialExpressionTime, -2000, 250)
    vel = vector("Flujo", (0.045, 0.0, 0.0, 0.0), -2000, 350)   # cuanto avanza por segundo (en U = cuesta abajo)
    mov3 = op(unreal.MaterialExpressionMultiply, tiempo, vel, -1850, 250)
    mov = e(unreal.MaterialExpressionComponentMask, -1750, 250)  # solo X e Y: las UV son de 2 componentes
    mov.set_editor_property("r", True)
    mov.set_editor_property("g", True)
    mov.set_editor_property("b", False)
    mov.set_editor_property("a", False)
    con(mov3, "", mov, "")
    # segunda capa: mas lenta y mas grande (la lava de debajo avanza a otro ritmo)
    c07 = e(unreal.MaterialExpressionConstant, -1850, 450)
    c07.set_editor_property("r", 0.6)
    mov2 = op(unreal.MaterialExpressionMultiply, mov, c07, -1700, 350)
    uv1 = op(unreal.MaterialExpressionAdd, uv_e, mov, -1650, 0)
    uv_g = op(unreal.MaterialExpressionMultiply, uv_e, c07, -1650, 150)
    uv2 = op(unreal.MaterialExpressionAdd, uv_g, mov2, -1500, 150)
    t1 = muestra(uv1, -1350, 0)
    t2 = muestra(uv2, -1350, 250)
    # costra: placas (R) de las dos capas; grieta = donde la placa vale poco
    placa = op(unreal.MaterialExpressionMin, t1, t2, -1100, 0, "R", "R")
    remolino = op(unreal.MaterialExpressionMultiply, t1, t2, -1100, 200, "G", "G")
    # bordes de la colada (V cerca de 0 o 1): mas costra, la lava se enfria en los lados
    v = e(unreal.MaterialExpressionComponentMask, -1850, 600)
    v.set_editor_property("r", False)
    v.set_editor_property("g", True)
    con(uv, "", v, "")
    medio = e(unreal.MaterialExpressionSubtract, -1700, 600)
    medio.set_editor_property("const_b", 0.5)
    con(v, "", medio, "A")
    absv = e(unreal.MaterialExpressionAbs, -1550, 600)
    con(medio, "", absv, "")
    lados = e(unreal.MaterialExpressionMultiply, -1400, 600)
    lados.set_editor_property("const_b", 2.0)
    con(absv, "", lados, "A")
    enfriado = op(unreal.MaterialExpressionMultiply, lados, escalar("CostraLados", 0.5, -1400, 700), -1250, 600)
    # calor = grieta (1 - placa / ancho de grieta) + remolinos, menos el enfriado de los lados
    ancho = escalar("AnchoGrieta", 0.32, -1100, 350)
    div = op(unreal.MaterialExpressionDivide, placa, ancho, -950, 0)
    sat = e(unreal.MaterialExpressionSaturate, -820, 0)
    con(div, "", sat, "")
    grieta = e(unreal.MaterialExpressionOneMinus, -700, 0)
    con(sat, "", grieta, "")
    rem = op(unreal.MaterialExpressionMultiply, remolino, escalar("Fundida", 0.55, -950, 300), -820, 200)
    calor0 = op(unreal.MaterialExpressionAdd, grieta, rem, -580, 100)
    calor1 = op(unreal.MaterialExpressionSubtract, calor0, enfriado, -460, 100)
    calor_c = e(unreal.MaterialExpressionSaturate, -340, 100)
    con(calor1, "", calor_c, "")
    # De lejos las grietas finas se pierden (la textura se promedia) y la colada se veia negra: a partir de
    # unos cientos de metros el calor se acerca a "LejosCalor" y la lava brilla entera.
    prof = e(unreal.MaterialExpressionPixelDepth, -460, -350)
    dist = op(unreal.MaterialExpressionDivide, prof, escalar("DistanciaBrillo", 60000.0, -460, -280), -340, -350)
    lejos = e(unreal.MaterialExpressionSaturate, -240, -350)
    con(dist, "", lejos, "")
    calor = e(unreal.MaterialExpressionLinearInterpolate, -240, 100)
    con(calor_c, "", calor, "A")
    con(escalar("LejosCalor", 0.8, -340, 200), "", calor, "B")
    con(lejos, "", calor, "Alpha")
    calor2 = op(unreal.MaterialExpressionMultiply, calor, calor, -220, 100)
    costra = vector("ColorCostra", (0.025, 0.02, 0.018, 1), -460, -200)
    fundida = vector("ColorFundida", (0.9, 0.25, 0.03, 1), -460, -100)
    base = e(unreal.MaterialExpressionLinearInterpolate, -100, -150)
    con(costra, "", base, "A")
    con(fundida, "", base, "B")
    con(calor, "", base, "Alpha")
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    brillo = op(unreal.MaterialExpressionMultiply, vector("ColorBrillo", (1.0, 0.28, 0.04, 1), -340, 300),
                escalar("Brillo", 22.0, -340, 400), -200, 300)
    emis = op(unreal.MaterialExpressionMultiply, brillo, calor2, -60, 250)
    MEL.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    rug = e(unreal.MaterialExpressionLinearInterpolate, -100, 450)
    rug.set_editor_property("const_a", 0.85)
    rug.set_editor_property("const_b", 0.35)
    con(calor, "", rug, "Alpha")
    MEL.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)
    m.set_editor_property("two_sided", True)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def crear_mi(m, nombre, valores):
    ruta = "%s/MI_Lava_%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        mi = unreal.load_asset(ruta)
    else:
        mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "MI_Lava_" + nombre, CARPETA, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, m)
    MEL.clear_all_material_instance_parameters(mi)  # que no queden valores de pruebas anteriores
    for k, v in valores.items():
        if isinstance(v, tuple):
            MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
        else:
            MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def construir(vertices, uvs, triangulos):
    """Malla dinamica a partir de listas de Python (cm, UV y triangulos)."""
    dm = unreal.DynamicMesh()
    buf = unreal.GeometryScriptSimpleMeshBuffers()
    buf.set_editor_property("vertices", [unreal.Vector(*p) for p in vertices])
    buf.set_editor_property("uv0", [unreal.Vector2D(*u) for u in uvs])
    buf.set_editor_property("triangles", [unreal.IntVector(*t) for t in triangulos])
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, buf, 0, False)
    unreal.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())
    return dm


def guardar(dm, nombre, mi):
    ruta = "%s/%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        sm = unreal.load_asset(ruta)
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            dm, sm, unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
    else:
        op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        for k, v in (("enable_nanite", False), ("enable_collision", False), ("enable_recompute_normals", False)):
            try:
                op.set_editor_property(k, v)
            except Exception:  # noqa: BLE001
                pass
        r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op)
        sm = r[0] if isinstance(r, tuple) else r
    sm.set_material(0, mi)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    return sm


def pegar_al_suelo(vertices, cols, esq):
    """El PNG de alturas no coincide al centimetro con el terreno de Unreal (y en cuestas la diferencia es de
    decimetros): cada vertice se sube, si hace falta, hasta quedar justo encima del suelo real (rayo vertical)."""
    salida = []
    for i, (x, y, z) in enumerate(vertices):
        k = i % cols
        sobre = 90.0 if 0 < k < cols - 1 else 25.0  # el centro de la colada abombado, los bordes casi a ras
        # el punto y cuatro vecinos a 5 m: entre vertice y vertice el suelo puede abombarse
        for dx, dy in ((0, 0), (500, 0), (-500, 0), (0, 500), (0, -500)):
            h = hc.trazar_suelo(esq.x + x + dx, esq.y + y + dy)
            if h:
                z = max(z, h[0].z + sobre)
        salida.append((x, y, z))
    return salida


def mallas(datos, esq):
    # Coladas: rejilla filas x 5 por cinta
    V, U, T = [], [], []
    for c in datos["cintas"]:
        base = len(V)
        V.extend(pegar_al_suelo(c["vertices"], c["columnas"], esq))
        U.extend(c["uv"])
        cols = c["columnas"]
        for f in range(c["filas"] - 1):
            for k in range(cols - 1):
                a = base + f * cols + k
                b, cc, d = a + 1, a + cols, a + cols + 1
                T.append((a, cc, b))
                T.append((b, cc, d))
    coladas = construir(V, U, T)
    # Lagos: discos (UV = posicion / 30 m: la lava gira despacio)
    V, U, T = [], [], []
    for l in datos["lagos"]:
        cx, cy = l["centro"]
        r, z = l["radio_cm"], l["z_cm"]
        base = len(V)
        V.append((cx, cy, z))
        U.append((cx / 3000.0, cy / 3000.0))
        n = 48
        for i in range(n):
            a = 2 * math.pi * i / n
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            V.append((x, y, z))
            U.append((x / 3000.0, y / 3000.0))
        for i in range(n):
            T.append((base, base + 1 + (i + 1) % n, base + 1 + i))
    lagos = construir(V, U, T)
    return coladas, lagos


def main():
    with open(os.path.join(GEN, "lava.json"), encoding="utf-8") as f:
        datos = json.load(f)
    if not EAL.does_directory_exist(CARPETA):
        EAL.make_directory(CARPETA)
    tex = importar_textura()
    m = crear_material(tex)
    # Escala: V va de 0 a 1 de lado a lado de la colada (30-60 m): con 2,5 cada placa de costra mide unos metros.
    # Brillo bajo: con mas, la camara se deslumbra y la colada se ve como una mancha amarilla sin placas.
    mi_rio = crear_mi(m, "Colada", {"Brillo": 2.2, "Escala": 2.5, "AnchoGrieta": 0.2})
    mi_lago = crear_mi(m, "Lago", {"Flujo": (0.012, 0.008, 0, 0), "CostraLados": 0.0, "Escala": 1.5, "Brillo": 3.0,
                                   "AnchoGrieta": 0.22})
    # La lava pintada en el suelo (alrededor de la liquida) brillaba tanto que se veia amarilla y plana: ahora es
    # costra con un brillo tenue; la que brilla y se mueve es la liquida.
    mt = unreal.load_asset("/Game/GranContinente/Materiales/MI_TerrenoCapas")
    if mt:
        MEL.set_material_instance_scalar_parameter_value(mt, "BrilloLava", 0.6)
        MEL.update_material_instance(mt)
        EAL.save_loaded_asset(mt)
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    land = next((a for a in hc.actores().get_all_level_actors() if isinstance(a, unreal.Landscape)), None)
    if not land:
        hc.error("No hay landscape")
        return
    esq = land.get_actor_location()
    hc.borrar_por_etiqueta(ETIQUETA)  # antes de trazar rayos: que no choquen con la lava vieja
    coladas, lagos = mallas(datos, esq)
    sm_c = guardar(coladas, "SM_Lava_Coladas", mi_rio)
    sm_l = guardar(lagos, "SM_Lava_Lagos", mi_lago)
    hc.informar("Mallas de lava: %d + %d triangulos" % (coladas.get_triangle_count(), lagos.get_triangle_count()))
    for nombre, sm in (("Lava_Coladas", sm_c), ("Lava_Lagos", sm_l)):
        a = hc.crear_actor(unreal.StaticMeshActor, unreal.Vector(esq.x, esq.y, 0.0), None, ETIQUETA,
                           "GranContinente/Lava", nombre)
        comp = a.static_mesh_component
        comp.set_static_mesh(sm)
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        comp.set_editor_property("cast_shadow", False)
        try:
            a.set_editor_property("is_spatially_loaded", False)
        except Exception:  # noqa: BLE001
            pass
    hc.guardar_todo()


try:
    main()
except Exception as e:  # noqa: BLE001
    hc.error("Fallo: %s" % e)
hc.terminar()
