"""Casas, templo, pagoda, torii, faroles, puentes y cerezos gigantes de la Ciudad de la pagoda (E1): materiales y mallas
Nanite con choque exacto en /Game/Ciudades/Pagoda.

Las formas son propias: las calcula "python Scripts/Python/pagoda_modelos.py --guardar" (fuera de Unreal, que no trae numpy)
y las deja en Saved/Historia/pagoda/formas.json. Las texturas de madera, piedra y corteza son del pack gratuito de Fab
"Stylized Eastern Village"; por eso el resultado no va a Git: cada PC lo crea con Tools/PrepararCiudades.ps1.
El viento de las flores NO usa el centro del objeto: con miles de copias ese centro no es el de cada arbol y los arboles del
pack flotaban y giraban (fallo de la primera version).
Argumentos (JSON, opcionales): {"solo": ["Machiya1"]}, {"materiales": true} solo rehace los materiales
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/pagoda_edificios.py
"""

import json
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

CARPETA = "/Game/Ciudades/Pagoda"
TEX = "/Game/Asian_Village/textures"
FORMAS = os.path.join(RAIZ, "Saved", "Historia", "pagoda", "formas.json")
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
B = TEX + "/building_textures/base_textures/"
# material: (textura, tamano en m, color, contraste de la textura, rugosidad, brillo propio, variacion entre copias)
PIEZAS = {
    "Piedra": (B + "stone_tiles/T_stone_tiles_02", 2.4, (0.30, 0.29, 0.27), 0.8, 0.9, 0.0, 0.06),
    "Viga": (B + "wood/T_wood_01", 1.6, (0.060, 0.036, 0.024), 0.8, 0.75, 0.0, 0.25),
    "Madera": (B + "wooden_board/T_wooden_board_01", 2.0, (0.125, 0.068, 0.040), 0.9, 0.75, 0.0, 0.30),
    "MaderaRoja": (B + "wooden_board/T_wooden_board_01", 2.0, (0.20, 0.052, 0.034), 0.9, 0.7, 0.0, 0.25),
    "Papel": (B + "concrete/T_concrete_01", 3.0, (0.82, 0.68, 0.47), 0.15, 0.85, 0.30, 0.15),
    "Tela": (B + "concrete/T_concrete_01", 1.0, (0.045, 0.075, 0.19), 0.3, 0.95, 0.0, 0.30),
    "Enlucido": (B + "concrete/T_concrete_01", 3.0, (0.66, 0.59, 0.48), 0.6, 0.9, 0.0, 0.12),
    "Teja": (B + "concrete/T_concrete_02", 2.2, (0.072, 0.084, 0.105), 0.9, 0.55, 0.0, 0.30),
    "Farol": (B + "concrete/T_concrete_01", 1.0, (0.85, 0.09, 0.04), 0.1, 0.7, 1.6, 0.05),
    "Bermellon": (B + "wood/T_wood_01", 2.0, (0.56, 0.060, 0.028), 0.35, 0.55, 0.0, 0.05),
    "Oro": (B + "concrete/T_concrete_01", 1.0, (0.80, 0.50, 0.14), 0.3, 0.35, 0.0, 0.0),
    "Corteza": ("bark_brown_02", 1.0, (0.095, 0.062, 0.052), 1.0, 0.9, 0.0, 0.25),
}


def activo(nombre, clase, fabrica):
    ruta = "%s/%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        return EAL.load_asset(ruta)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(nombre, CARPETA, clase, fabrica)


class Grafo:
    """Ayudante para escribir un material desde cero."""

    def __init__(self, nombre):
        self.m = activo(nombre, unreal.Material, unreal.MaterialFactoryNew())
        MEL.delete_all_material_expressions(self.m)
        self.y = 0

    def e(self, clase, **props):
        self.y += 130
        n = MEL.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + clase), -900, self.y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def num(self, nombre, v):
        return self.e("ScalarParameter", parameter_name=nombre, default_value=v)

    def col(self, nombre, v):
        return self.e("VectorParameter", parameter_name=nombre, default_value=unreal.LinearColor(v[0], v[1], v[2], 1))

    def une(self, a, pin_a, b, pin_b):
        if not MEL.connect_material_expressions(a, pin_a, b, pin_b):
            raise RuntimeError("%s: no se pudo conectar %s" % (self.m.get_name(), pin_b))

    def codigo(self, texto, salida, **entradas):
        ent = []
        for k in entradas:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", k)
            ent.append(ci)
        n = self.e("Custom", inputs=ent, output_type=getattr(unreal.CustomMaterialOutputType, "CMOT_FLOAT%d" % salida), code=texto)
        for k, v in entradas.items():
            nodo, pin = v if isinstance(v, tuple) else (v, "")
            self.une(nodo, pin, n, k)
        return n

    def a(self, nodo, prop, pin=""):
        MEL.connect_material_property(nodo, pin, prop)

    def fin(self, nanite=True):
        self.m.set_editor_property("used_with_instanced_static_meshes", True)
        if nanite:
            self.m.set_editor_property("used_with_nanite", True)
        MEL.recompile_material(self.m)
        EAL.save_loaded_asset(self.m, only_if_is_dirty=False)
        return self.m


def importar(nombre, archivo=None, normal=False):
    t = unreal.AssetImportTask()
    t.filename = archivo or os.path.join(RAIZ, "SourceAssets", "Pagoda", nombre + ".png")
    t.destination_path, t.destination_name = CARPETA, nombre
    t.automated, t.replace_existing, t.save = True, True, False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    x = EAL.load_asset("%s/%s" % (CARPETA, nombre))
    x.set_editor_property("srgb", not normal)
    if normal:
        x.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    EAL.save_loaded_asset(x, only_if_is_dirty=False)
    return x


def material_piezas():
    """Padre de todas las piezas. El color lo pone el parametro y la textura solo aporta el dibujo (asi combinan todas)."""
    g = Grafo("M_PagodaPieza")
    S = unreal.MaterialSamplerType
    uv0 = g.e("TextureCoordinate")
    uv = g.codigo("return UV / T;", 2, UV=uv0, T=g.num("Tamano", 2.0))
    base = EAL.load_asset(B + "concrete/T_concrete_01_BaseColor")
    nor = EAL.load_asset(B + "concrete/T_concrete_01_Normal")
    c = g.e("TextureSampleParameter2D", parameter_name="Textura", texture=base, sampler_type=S.SAMPLERTYPE_COLOR)
    g.une(uv, "", c, "UVs")
    # La media de la textura: su version mas pequena
    med = g.e("TextureSampleParameter2D", parameter_name="Textura", texture=base, sampler_type=S.SAMPLERTYPE_COLOR,
              mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_LEVEL, const_mip_value=12)
    g.une(uv, "", med, "UVs")
    n = g.e("TextureSampleParameter2D", parameter_name="Relieve", texture=nor, sampler_type=S.SAMPLERTYPE_NORMAL)
    g.une(uv, "", n, "UVs")
    color = g.codigo("""
float l = dot(C, float3(0.3, 0.59, 0.11)) / max(dot(M, float3(0.3, 0.59, 0.11)), 0.01);
float3 c = K * lerp(1.0, l, F) * (1.0 + V * (R - 0.5) * 2.0);
float calido = frac(R * 7.31) - 0.5;
return saturate(c * (1.0 + V * calido * float3(0.6, 0.0, -0.6)));
""", 3, C=(c, "RGB"), M=(med, "RGB"), K=(g.col("Color", (0.5, 0.5, 0.5)), "RGB"), F=g.num("Contraste", 0.8), V=g.num("Variacion", 0.1),
                     R=g.e("PerInstanceRandom"))
    g.a(color, MP.MP_BASE_COLOR)
    g.a(n, MP.MP_NORMAL, "RGB")
    g.a(g.num("Rugosidad", 0.8), MP.MP_ROUGHNESS)
    g.a(g.e("Constant", r=0.3), MP.MP_SPECULAR)
    g.a(g.codigo("return C * B;", 3, C=color, B=g.num("Brillo", 0.0)), MP.MP_EMISSIVE_COLOR)
    padre = g.fin()
    mats = {}
    for nombre, (tex, tam, col, con, rug, bri, var) in PIEZAS.items():
        mi = activo("MI_Pagoda_" + nombre, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, padre)
        for p, suf in (("Textura", "_BaseColor"), ("Relieve", "_Normal")):
            if tex.startswith("/"):
                t = EAL.load_asset(tex + suf)
            else:                                              # Poly Haven (CC0)
                corto = "_nor_gl_2k.jpg" if suf == "_Normal" else "_diff_2k.jpg"
                t = importar("T_" + tex + suf, os.path.join(RAIZ, "SourceAssets", "PolyHaven", tex, "textures", tex + corto), suf == "_Normal")
            if not t:
                raise RuntimeError("Falta la textura %s (pack Stylized Eastern Village, docs/PacksFab.md)" % (tex + suf))
            MEL.set_material_instance_texture_parameter_value(mi, p, t)
        MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(col[0], col[1], col[2], 1))
        for p, v in (("Tamano", tam), ("Contraste", con), ("Rugosidad", rug), ("Brillo", bri), ("Variacion", var)):
            MEL.set_material_instance_scalar_parameter_value(mi, p, v)
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)
        mats[nombre] = mi
    return mats


def material_flor():
    g = Grafo("M_PagodaFlor")
    m = g.m
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("opacity_mask_clip_value", 0.33)
    t = g.e("TextureSample", texture=importar("T_Sakura"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    r = g.e("PerInstanceRandom")
    color = g.codigo("""
float3 claro = float3(1.0, 0.95, 0.94), vivo = float3(1.0, 0.78, 0.81);
C = lerp(C, float3(0.95, 0.80, 0.86), 0.35);
return saturate(C * lerp(vivo, claro, R) * K);
""", 3, C=(t, "RGB"), R=r, K=g.num("Luz", 0.95))
    g.a(color, MP.MP_BASE_COLOR)
    g.a(g.codigo("return C * float3(0.60, 0.46, 0.52);", 3, C=color), MP.MP_SUBSURFACE_COLOR)
    g.a(g.e("Constant", r=0.85), MP.MP_ROUGHNESS)
    g.a(g.e("Constant", r=0.1), MP.MP_SPECULAR)
    pos, cam = g.e("WorldPosition"), g.e("CameraPositionWS")
    # De lejos la flor no se vuelve transparente
    g.a(g.codigo("return saturate(A * (1.0 + 4.0 * saturate((length(D) - 4000.0) / 40000.0)));", 1, A=(t, "A"),
                 D=resta(g, pos, cam)), MP.MP_OPACITY_MASK)
    # Viento: unos centimetros, segun el sitio y el tiempo. Nunca segun el centro del objeto
    g.a(g.codigo("""
float3 p = fmod(P, 100000.0) / 100.0;
float racha = 0.6 + 0.4 * sin(T * 0.35 + p.x * 0.03 + p.y * 0.02);
float a = sin(T * 1.1 + p.x * 0.35 + p.y * 0.22) + 0.5 * sin(T * 2.3 + p.y * 0.8 + p.z * 0.6);
float b = sin(T * 1.7 + p.z * 0.7 + p.x * 0.5);
return float3(a * 3.0, a * 1.5 + b * 1.5, b * 1.4) * racha * V;
""", 3, P=g.e("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS),
                 T=g.e("Time"), V=g.num("Viento", 1.0)), MP.MP_WORLD_POSITION_OFFSET)
    return g.fin()


def resta(g, a, b):
    n = g.e("Subtract")
    g.une(a, "", n, "A")
    g.une(b, "", n, "B")
    return n


def material_petalo():
    """Petalos que caen siempre alrededor de la camara, solo dentro del pueblo y su bosque."""
    g = Grafo("M_PagodaPetalo")
    m = g.m
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property("two_sided", True)
    t = g.e("TextureSample", texture=importar("T_Petalo"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    g.a(t, MP.MP_BASE_COLOR, "RGB")
    g.a(g.codigo("return C * float3(0.7, 0.45, 0.55);", 3, C=(t, "RGB")), MP.MP_SUBSURFACE_COLOR)
    g.a(t, MP.MP_OPACITY_MASK, "A")
    g.a(g.e("Constant", r=0.8), MP.MP_ROUGHNESS)
    pos = g.e("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    cam, act = g.e("CameraPositionWS"), g.e("ActorPositionWS")
    g.a(g.codigo("""
float3 caja = float3(4400.0, 4400.0, 2000.0);
float2 q = UV - 0.5;
float3 c = L - float3(q * 2.0, 0.0);                       // centro del petalo, en la caja
float3 s = frac(sin(floor(c.x * 0.31 + c.y * 1.7 + c.z * 3.1) * float3(12.9, 78.2, 37.7)) * 4375.5);
float3 v = float3(55.0 + 45.0 * s.x, 25.0 + 40.0 * s.y, -(55.0 + 45.0 * s.z));
float3 p = c + v * T;
p.x += 45.0 * sin(T * (0.7 + s.y) + s.x * 6.28);
p.y += 45.0 * cos(T * (0.6 + s.z) + s.y * 6.28);
float3 rel = p - fmod(C, caja);
rel = (frac(rel / caja + 0.5) - 0.5) * caja;               // siempre alrededor de la camara
float a = T * (1.2 + 2.0 * s.x) + s.z * 6.28, b = T * (0.9 + 1.6 * s.y) + s.x * 6.28;
float3 e1 = float3(cos(a), sin(a) * cos(b), sin(a) * sin(b));
float3 e2 = float3(-sin(a), cos(a) * cos(b), cos(a) * sin(b));
float borde = saturate((2200.0 - length(rel.xy)) / 500.0) * saturate((length(rel) - 60.0) / 60.0);
float zona = saturate((RADIO - length(A.xy)) / 8000.0);
float tam = (6.0 + 4.0 * s.y) * borde * step(s.z, zona);
return CP + rel + (e1 * q.x + e2 * q.y) * tam;
""", 3, UV=g.e("TextureCoordinate"), L=g.e("PreSkinnedPosition"), T=g.e("Time"), C=cam, CP=resta(g, cam, pos), A=resta(g, cam, act),
                 RADIO=g.num("Radio", 130000.0)), MP.MP_WORLD_POSITION_OFFSET)
    return g.fin(False)


def malla(nombre, partes, mats, nanite):
    dm = unreal.DynamicMesh()
    orden = list(partes)
    for i, mat in enumerate(orden):
        v, uv, tri, nor = partes[mat]
        b = unreal.GeometryScriptSimpleMeshBuffers()
        b.set_editor_property("vertices", [unreal.Vector(p[0] * 100.0, p[1] * 100.0, p[2] * 100.0) for p in v])
        b.set_editor_property("normals", [unreal.Vector(*p) for p in nor])
        b.set_editor_property("uv0", [unreal.Vector2D(*p) for p in uv])
        b.set_editor_property("triangles", [unreal.IntVector(*t) for t in tri])
        unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, b, i, False)
    ruta = "%s/SM_Pagoda_%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    op.set_editor_property("enable_recompute_normals", False)
    op.set_editor_property("enable_recompute_tangents", True)
    op.set_editor_property("enable_nanite", nanite)
    op.set_editor_property("enable_collision", True)
    r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op)
    sm = r[0] if isinstance(r, tuple) else r
    lista = []
    for mat in orden:
        s = unreal.StaticMaterial()
        s.set_editor_property("material_interface", mats[mat])
        s.set_editor_property("material_slot_name", mat)
        lista.append(s)
    sm.set_editor_property("static_materials", lista)
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    aj = sme.get_lod_build_settings(sm, 0)
    for k, val in (("use_full_precision_u_vs", True), ("recompute_normals", False), ("recompute_tangents", True), ("generate_lightmap_u_vs", False)):
        aj.set_editor_property(k, val)
    sme.set_lod_build_settings(sm, 0, aj)
    if nanite:
        ns = sm.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        if "Flor" in partes:
            ns.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
        sme.set_nanite_settings(sm, ns, True)
    if "Flor" in partes:
        sme.enable_section_collision(sm, False, 0, orden.index("Flor"))       # las flores no chocan; el tronco y las ramas, si
    sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    hc.informar("%s: %d triangulos, Nanite %d, materiales %s" % (nombre, sum(len(p[2]) for p in partes.values()), sm.get_num_nanite_triangles(),
                                                              [s.material_interface.get_name() for s in sm.static_materials]))


def main():
    a = hc.argumentos()
    if not os.path.exists(FORMAS):
        hc.error("Faltan las formas: python Scripts/Python/pagoda_modelos.py --guardar")
        return
    EAL.make_directory(CARPETA)
    mats = material_piezas()
    mats["Flor"], mats["Petalo"] = material_flor(), material_petalo()
    hc.informar("Materiales: %d" % len(mats))
    if a.get("materiales"):
        return
    with open(FORMAS) as f:
        formas = json.load(f)
    for nombre, partes in formas.items():
        if not a.get("solo") or nombre in a["solo"]:
            malla(nombre, partes, mats, nombre != "Petalos")


try:
    main()
except Exception as e:  # noqa: BLE001
    import traceback
    hc.error("Fallo: %s\n%s" % (e, traceback.format_exc()))
hc.terminar()
