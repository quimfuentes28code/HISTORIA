"""Puente de piedra entre la Ciudad gemela norte y la Ciudad gemela sur, por encima del estrecho.

La forma sale de puente_geometria.py (arcos, tajamares, pretil y puertas) y se apoya en el terreno real (rayos).
El estrecho lo abre Tools/repaso_terreno.py (abrir_estrecho). Se puede repetir: borra antes los actores con la
etiqueta PuenteGemelas. Crea en /Game/GranContinente/Puente las mallas (con choque exacto), el material y sus texturas
(Poly Haven, CC0: python Tools/descargar_texturas_puente.py).
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/puente_gemelas.py
"""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402
import puente_geometria as PG  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
CARPETA = "/Game/GranContinente/Puente"
ETIQUETA = "PuenteGemelas"
EJE_X = 2320467.8                      # cm; el puente va recto de norte a sur
Y_NORTE, Y_SUR = 338582.0, 392912.6    # cm
TEXTURAS = {"Piedra": ("large_sandstone_blocks_01", 3.0), "Calzada": ("cobblestone_floor_08", 2.0)}  # tamano real (m)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


def importar(ident, mapa):
    nombre = "T_%s_%s" % (ident, mapa)
    ruta = "%s/%s" % (CARPETA, nombre)
    if not EAL.does_asset_exist(ruta):
        t = unreal.AssetImportTask()
        t.filename = os.path.join(RAIZ, "SourceAssets", "PolyHaven", ident, "textures", "%s_%s_2k.jpg" % (ident, mapa))
        t.destination_path, t.destination_name = CARPETA, nombre
        t.automated, t.replace_existing, t.save = True, True, False
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    tex = EAL.load_asset(ruta)
    if not tex:
        raise RuntimeError("No se pudo importar %s" % nombre)
    if mapa == "nor_gl":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("flip_green_channel", True)     # OpenGL -> DirectX
    if mapa == "rough":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    tex.set_editor_property("srgb", mapa == "diff")
    EAL.save_loaded_asset(tex)
    return tex


def material():
    ruta = CARPETA + "/M_Puente"
    if EAL.does_asset_exist(ruta):
        m = EAL.load_asset(ruta)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Puente", CARPETA, unreal.Material, unreal.MaterialFactoryNew())
    ident, tam = TEXTURAS["Piedra"]

    def e(clase, x, y, **props):
        n = MEL.create_material_expression(m, clase, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n
    uv = e(unreal.MaterialExpressionTextureCoordinate, -1200, 0)
    div = e(unreal.MaterialExpressionDivide, -1000, 0)
    MEL.connect_material_expressions(uv, "", div, "A")
    MEL.connect_material_expressions(e(unreal.MaterialExpressionScalarParameter, -1200, 120, parameter_name="TamanoM",
                                       default_value=tam), "", div, "B")
    S = unreal.MaterialSamplerType
    mu = {}
    for i, (mapa, tipo) in enumerate((("diff", S.SAMPLERTYPE_COLOR), ("nor_gl", S.SAMPLERTYPE_NORMAL), ("rough", S.SAMPLERTYPE_MASKS))):
        mu[mapa] = e(unreal.MaterialExpressionTextureSampleParameter2D, -700, i * 260, parameter_name=mapa, sampler_type=tipo,
                     texture=importar(ident, mapa))
        MEL.connect_material_expressions(div, "", mu[mapa], "UVs")
    # Manchas grandes (que la piedra no se repita igual) y algas y humedad cerca del agua
    entradas = []
    for k in ("C", "P"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", k)
        entradas.append(ci)
    c = e(unreal.MaterialExpressionCustom, -300, 0, inputs=entradas, description="Vejez",
          output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float3 p = fmod(P, 100000.0) / 100.0;
float n = sin(p.x * 0.11 + p.z * 0.23) * sin(p.y * 0.083 + 1.7) + 0.5 * sin(p.y * 0.31 + p.z * 0.41) * sin(p.x * 0.27 + p.z * 0.19);
float3 c = C * (0.92 + 0.14 * n);
float z = P.z / 100.0 + n * 1.2;
return c * lerp(float3(0.30, 0.38, 0.24), 1.0, smoothstep(0.8, 5.5, z));
""")
    MEL.connect_material_expressions(mu["diff"], "RGB", c, "C")
    MEL.connect_material_expressions(e(unreal.MaterialExpressionWorldPosition, -500, 150), "", c, "P")
    MEL.connect_material_property(c, "", MP.MP_BASE_COLOR)
    MEL.connect_material_property(mu["nor_gl"], "RGB", MP.MP_NORMAL)
    MEL.connect_material_property(mu["rough"], "R", MP.MP_ROUGHNESS)
    m.set_editor_property("used_with_nanite", True)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    salida = {}
    for nombre, (ident, tam) in TEXTURAS.items():
        ruta = "%s/MI_Puente_%s" % (CARPETA, nombre)
        mi = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "MI_Puente_" + nombre, CARPETA, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, m)
        for mapa in ("diff", "nor_gl", "rough"):
            MEL.set_material_instance_texture_parameter_value(mi, mapa, importar(ident, mapa))
        MEL.set_material_instance_scalar_parameter_value(mi, "TamanoM", tam)
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)
        salida[nombre] = mi
    return salida


def malla(nombre, pieza, mi):
    dm = unreal.DynamicMesh()
    buf = unreal.GeometryScriptSimpleMeshBuffers()
    buf.set_editor_property("vertices", [unreal.Vector(x * 100.0, y * 100.0, z * 100.0) for x, y, z in pieza.v])
    buf.set_editor_property("uv0", [unreal.Vector2D(u, v) for u, v in pieza.uv])
    buf.set_editor_property("triangles", [unreal.IntVector(*t) for t in pieza.tri])
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, buf, 0, False)
    unreal.GeometryScript_Normals.set_per_face_normals(dm)
    ruta = "%s/SM_Puente_%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        sm = EAL.load_asset(ruta)
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            dm, sm, unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
    else:
        op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        op.set_editor_property("enable_nanite", True)
        op.set_editor_property("enable_collision", True)
        r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op)
        sm = r[0] if isinstance(r, tuple) else r
    sm.set_material(0, mi)
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    aj = sme.get_lod_build_settings(sm, 0)
    for k, v in (("use_full_precision_u_vs", True), ("recompute_normals", False), ("recompute_tangents", True),
                 ("generate_lightmap_u_vs", False)):
        aj.set_editor_property(k, v)
    sme.set_lod_build_settings(sm, 0, aj)
    sm.get_editor_property("body_setup").set_editor_property(
        "collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    return sm


def altura(x, y):
    """Altura del terreno (m): el rayo atraviesa arboles y rocas."""
    ignorar = []
    for _ in range(30):
        g = hc.trazar_suelo(x, y, 60000.0, -20000.0, ignorar)
        if not g:
            break
        if isinstance(g[2], unreal.LandscapeProxy):
            return g[0].z / 100.0
        ignorar.append(g[2])
    raise RuntimeError("Sin terreno en %.0f, %.0f" % (x, y))


def main():
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    hc.borrar_por_etiqueta(ETIQUETA)
    mis = material()
    piedra, calzada = PG.construir((Y_SUR - Y_NORTE) / 100.0, lambda s: altura(EJE_X, Y_NORTE + s * 100.0))
    for nombre, pieza in (("Piedra", piedra), ("Calzada", calzada)):
        sm = malla(nombre, pieza, mis[nombre])
        a = hc.crear_actor(sm, unreal.Vector(EJE_X, Y_NORTE, 0.0), None, ETIQUETA, "GranContinente/Puente", "Puente_%s" % nombre)
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
        a.static_mesh_component.set_collision_profile_name("BlockAll")
        a.set_editor_property("is_spatially_loaded", False)     # se ve desde lejos
        hc.informar("Puente_%s: %d triangulos" % (nombre, len(pieza.tri)))
    hc.guardar_todo()


try:
    main()
except Exception as e:  # noqa: BLE001
    hc.error("Fallo: %s" % e)
hc.terminar()
