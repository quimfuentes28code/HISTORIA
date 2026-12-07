"""Construye la Ciudad de la pagoda (E1) en el Gran Continente, desde el centro hasta los primeros arboles.

El plano lo calcula Tools/ciudad_pagoda_plano.py y los edificios salen de Scripts/Python/pagoda_edificios.py
(pack gratuito de Fab "Stylized Eastern Village"). Tools/PrepararCiudades.ps1 lo hace todo en orden.
Crea en /Game/Ciudades/Pagoda el suelo (sigue el terreno y tapa el descampado), las terrazas y los colores de tejados y
cerezos. Coloca actores CiudadSector. Se puede repetir: borra antes los actores con la etiqueta CiudadPagoda.
Nada de esto va en Git (sale de un pack de Fab): cada PC construye la ciudad y sale igual.
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/ciudad_pagoda.py
"""

import json
import math
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402
import puente_geometria as PG  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
CARPETA = "/Game/Ciudades/Pagoda"
PACK = "/Game/Asian_Village"
DATOS = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado", "ciudades")
ETIQUETA = "CiudadPagoda"
SECTOR = 350.0      # m
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
TEX = PACK + "/textures"

# Adornos: hasta donde se ven (m, 0 = siempre), si chocan y si dan sombra
ADORNOS = {"SM_lamppost": (450, False, True), "SM_flag": (450, False, True), "SM_market": (900, True, True),
           "SM_statue": (1200, True, True), "SM_stone": (450, True, True), "SM_bench": (250, True, False),
           "SM_box": (250, True, False), "SM_bamboo_box": (250, True, False), "SM_flower_box": (250, True, False),
           "SM_bush": (350, False, False), "SM_tree_bush": (500, False, False), "SM_bamboo_low": (450, False, False),
           "SM_bamboo_0": (0, False, True), "SM_tree_0": (0, True, True)}


def activo(nombre, clase, fabrica):
    ruta = "%s/%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        return EAL.load_asset(ruta)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(nombre, CARPETA, clase, fabrica)


def instancia(nombre, padre, vectores=None, escalares=None):
    mi = activo(nombre, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, padre)
    for k, v in (vectores or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    for k, v in (escalares or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def material_suelo(centro, radio):
    """Calles, plazas y patios segun la mascara. Las texturas van por posicion en el mundo."""
    t = unreal.AssetImportTask()
    t.filename = os.path.join(DATOS, "T_PagodaSuelo.png")
    t.destination_path, t.destination_name = CARPETA, "T_PagodaSuelo"
    t.automated, t.replace_existing, t.save = True, True, False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    masc = EAL.load_asset(CARPETA + "/T_PagodaSuelo")
    for k, v in (("srgb", False), ("compression_settings", unreal.TextureCompressionSettings.TC_MASKS),
                 ("address_x", unreal.TextureAddress.TA_CLAMP), ("address_y", unreal.TextureAddress.TA_CLAMP)):
        masc.set_editor_property(k, v)
    EAL.save_loaded_asset(masc)
    m = activo("M_PagodaSuelo", unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)

    def e(clase, **props):
        n = MEL.create_material_expression(m, clase, -600, 0)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def custom(codigo, salida, **entradas):
        ent = []
        for k in entradas:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", k)
            ent.append(ci)
        n = e(unreal.MaterialExpressionCustom, inputs=ent, output_type=getattr(unreal.CustomMaterialOutputType, salida), code=codigo)
        for k, (nodo, pin) in entradas.items():
            MEL.connect_material_expressions(nodo, pin, n, k)
        return n
    # UV del plano: 0-1 en toda la ciudad (uv0 de la malla). Metros = uv * diametro
    uv = e(unreal.MaterialExpressionTextureCoordinate)
    D = 2.0 * radio
    S = unreal.MaterialSamplerType
    ms = e(unreal.MaterialExpressionTextureSample, texture=masc, sampler_type=S.SAMPLERTYPE_MASKS)
    MEL.connect_material_expressions(uv, "", ms, "UVs")
    col, nor = {}, {}
    for k, (ruta, tam) in {"Calle": ("building_textures/base_textures/paving_tiles/T_paving_tiles_01", 3.5),
                           "Plaza": ("building_textures/base_textures/stone_tiles/T_stone_tiles_03", 4.0),
                           "Tierra": ("landscape_textures/soil/T_soil", 5.0),
                           "Hierba": ("landscape_textures/grass/T_grass", 4.0)}.items():
        esc = custom("return UV * %.3f;" % (D / tam), "CMOT_FLOAT2", UV=(uv, ""))
        col[k] = e(unreal.MaterialExpressionTextureSample, texture=EAL.load_asset("%s/%s_BaseColor" % (TEX, ruta)),
                   sampler_type=S.SAMPLERTYPE_COLOR, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        nor[k] = e(unreal.MaterialExpressionTextureSample, texture=EAL.load_asset("%s/%s_Normal" % (TEX, ruta)),
                   sampler_type=S.SAMPLERTYPE_NORMAL, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        for n in (col[k], nor[k]):
            MEL.connect_material_expressions(esc, "", n, "UVs")
    pesos = custom("""
float2 p = UV * %.1f;
float n = sin(p.x * 0.21 + 1.3 * sin(p.y * 0.13)) * sin(p.y * 0.17 + 1.7 * sin(p.x * 0.09));
float n2 = sin(p.x * 1.3 + 2.0 * sin(p.y * 0.7)) * sin(p.y * 1.1 + 2.0 * sin(p.x * 0.8));
float calle = smoothstep(0.3, 0.7, M.r + 0.08 * n2);
float plaza = smoothstep(0.35, 0.65, M.g);
float hierba = saturate(max(smoothstep(0.4, 0.6, M.b), smoothstep(-0.15, 0.45, 0.7 * n + 0.45 * n2)));
return float4(calle, plaza, hierba, 0.92 + 0.10 * n + 0.05 * n2);
""" % D, "CMOT_FLOAT4", UV=(uv, ""), M=(ms, "RGB"))
    mezcla = "float3 c = lerp(T, H, W.z); c = lerp(c, C, W.x); c = lerp(c, P, W.y); "
    entra = lambda d: dict(T=(d["Tierra"], "RGB"), H=(d["Hierba"], "RGB"), C=(d["Calle"], "RGB"), P=(d["Plaza"], "RGB"), W=(pesos, ""))  # noqa: E731
    claro = ("T *= 1.5; C = lerp(dot(C, 0.333), C, 0.55) * 2.5; P = lerp(dot(P, 0.333), P, 0.7) * float3(2.9, 2.75, 2.5); ")    # el pack las trae muy oscuras
    MEL.connect_material_property(custom(claro + mezcla + "return saturate(c * W.w);", "CMOT_FLOAT3", **entra(col)), "", MP.MP_BASE_COLOR)
    MEL.connect_material_property(custom(mezcla + "return normalize(c);", "CMOT_FLOAT3", **entra(nor)), "", MP.MP_NORMAL)
    MEL.connect_material_property(e(unreal.MaterialExpressionConstant, r=0.88), "", MP.MP_ROUGHNESS)
    MEL.connect_material_property(e(unreal.MaterialExpressionConstant, r=0.2), "", MP.MP_SPECULAR)
    # Borde irregular, para que la ciudad se funda con el bosque
    borde = custom("""
float2 p = (UV - 0.5) * %.1f;
float n = sin(p.x * 0.9 + 2.0 * sin(p.y * 0.5)) * sin(p.y * 0.8 + 2.0 * sin(p.x * 0.6)) + 0.6 * sin(p.x * 0.17) * sin(p.y * 0.23);
return length(p) + n * 4.0 < %.1f ? 1.0 : 0.0;
""" % (D, radio - 8.0), "CMOT_FLOAT1", UV=(uv, ""))
    MEL.connect_material_property(borde, "", MP.MP_OPACITY_MASK)
    # De lejos Unreal dibuja el terreno con menos detalle y asomaria por encima: el suelo sube un poco con la distancia
    sube = custom("""
float d = length(P - C);
float r = length((UV - 0.5) * %.1f);
return float3(0, 0, clamp((d - 12000.0) * 0.0022, 0.0, 700.0) * saturate((%.1f - r) / 60.0));
""" % (D, radio - 4.0), "CMOT_FLOAT3", UV=(uv, ""), P=(e(unreal.MaterialExpressionWorldPosition), ""),
                  C=(e(unreal.MaterialExpressionCameraPositionWS), ""))
    MEL.connect_material_property(sube, "", MP.MP_WORLD_POSITION_OFFSET)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    return m


def crear_malla(nombre, v, uv, tri, mat, nanite, planas):
    dm = unreal.DynamicMesh()
    buf = unreal.GeometryScriptSimpleMeshBuffers()
    buf.set_editor_property("vertices", [unreal.Vector(x * 100.0, y * 100.0, z * 100.0) for x, y, z in v])
    buf.set_editor_property("uv0", [unreal.Vector2D(a, b) for a, b in uv])
    buf.set_editor_property("triangles", [unreal.IntVector(*t) for t in tri])
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, buf, 0, False)
    if planas:
        unreal.GeometryScript_Normals.set_per_face_normals(dm)
    else:
        unreal.GeometryScript_Normals.set_per_vertex_normals(dm)
    ruta = "%s/%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        sm = EAL.load_asset(ruta)
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            dm, sm, unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
    else:
        op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        op.set_editor_property("enable_nanite", nanite)
        op.set_editor_property("enable_collision", True)
        r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op)
        sm = r[0] if isinstance(r, tuple) else r
    sm.set_material(0, mat)
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    aj = sme.get_lod_build_settings(sm, 0)
    for k, val in (("use_full_precision_u_vs", True), ("recompute_normals", False), ("recompute_tangents", True), ("generate_lightmap_u_vs", False)):
        aj.set_editor_property(k, val)
    sme.set_lod_build_settings(sm, 0, aj)
    sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    return sm


class Suelo:
    """Malla del suelo en trozos: los mismos vertices que el terreno, con huecos donde hay cesped (alli se ve el terreno)."""

    def __init__(self, d):
        s = d["suelo"]
        self.n, self.paso, self.alt, self.R, self.alza = s["n"], s["paso"], s["z"], d["radio_suelo"], d["alza"]
        self.x0 = s["i0"] * self.paso - d["centro_rel_cm"][0] / 100.0
        self.y0 = s["j0"] * self.paso - d["centro_rel_cm"][1] / 100.0
        self.cesped = d["cesped"]

    def z(self, x, y):
        u, v = (x - self.x0) / self.paso, (y - self.y0) / self.paso
        i, j = min(max(int(u + 1e-6), 0), self.n - 2), min(max(int(v + 1e-6), 0), self.n - 2)
        a, b = u - i, v - j
        h, k = self.alt, j * self.n + i
        z = h[k] * (1 - a) * (1 - b) + h[k + 1] * a * (1 - b) + h[k + self.n] * (1 - a) * b + h[k + self.n + 1] * a * b
        r = math.hypot(x, y)
        return z + (self.alza if r < self.R - 12 else self.alza - 0.4 * min((r - self.R + 12) / 12, 1.0))

    def trozo(self, i0, i1, j0, j1):
        v, uv, tri, idx = [], [], [], {}

        def vert(x, y):
            c = (round(x, 3), round(y, 3))
            if c not in idx:
                idx[c] = len(v)
                v.append((x, y, self.z(x, y)))
                uv.append((x / (2 * self.R) + 0.5, y / (2 * self.R) + 0.5))
            return idx[c]
        X0, X1 = self.x0 + i0 * self.paso, self.x0 + i1 * self.paso
        Y0, Y1 = self.y0 + j0 * self.paso, self.y0 + j1 * self.paso
        cerca = [q for q in self.cesped if q[0] < X1 and q[2] > X0 and q[1] < Y1 and q[3] > Y0]
        for j in range(j0, j1):
            for i in range(i0, i1):
                xa, ya = self.x0 + i * self.paso, self.y0 + j * self.paso
                xb, yb = xa + self.paso, ya + self.paso
                if math.hypot((xa + xb) / 2, (ya + yb) / 2) > self.R:
                    continue
                q = [w for w in cerca if w[0] < xb and w[2] > xa and w[1] < yb and w[3] > ya]
                xs = sorted({xa, xb} | {t for w in q for t in (w[0], w[2]) if xa + 0.01 < t < xb - 0.01})
                ys = sorted({ya, yb} | {t for w in q for t in (w[1], w[3]) if ya + 0.01 < t < yb - 0.01})
                for a, b in zip(xs, xs[1:]):
                    for c, e in zip(ys, ys[1:]):
                        mx, my = (a + b) / 2, (c + e) / 2
                        if any(w[0] < mx < w[2] and w[1] < my < w[3] for w in q):
                            continue
                        p = [vert(a, c), vert(b, c), vert(b, e), vert(a, e)]
                        tri += [(p[0], p[2], p[1]), (p[0], p[3], p[2])]
        return v, uv, tri


def terrazas(t):
    """Tres terrazas con pretil y escalinatas en los cuatro lados; dentro van macizas."""
    pz = PG.Pieza()
    z = t["base"]
    an = t["ancho_escalera"] / 2
    for n, h in enumerate(t["medias"]):
        z1 = z + t["alto"]
        pz.caja(-h, h, -h, h, z - (8.0 if n == 0 else 0.1), z1)
        for s in (-1, 1):
            for a, b in ((-h, -an), (an, h)):           # pretil, con hueco para la escalera
                q0, q1 = sorted((s * (h - 0.7), s * (h - 0.1)))
                pz.caja(a, b, q0, q1, z1, z1 + 1.0)
                pz.caja(q0, q1, a, b, z1, z1 + 1.0)
            pasos = 14
            for k in range(pasos):                      # peldanos de 0,29 m de alto y 0,5 m de fondo
                alto = z1 - (k + 1) * t["alto"] / (pasos + 1)
                q0, q1 = sorted((s * (h + k * 0.5), s * (h + (k + 1) * 0.5)))
                pz.caja(-an, an, q0, q1, z - (3.0 if n == 0 else 0.05), alto)
                pz.caja(q0, q1, -an, an, z - (3.0 if n == 0 else 0.05), alto)
        z = z1
    return pz


def preparar_pack(mallas):
    """Arboles y adornos con Nanite (miles de copias) y materiales listos para copias."""
    vistos = set()
    for m in mallas:
        ns = m.get_editor_property("nanite_settings")
        if not ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", True)
            if "tree" in m.get_name() or "bamboo" in m.get_name() or "bush" in m.get_name():
                ns.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
            m.set_editor_property("nanite_settings", ns)
            EAL.save_loaded_asset(m, only_if_is_dirty=False)
        for s in m.static_materials:
            b = s.material_interface.get_base_material() if s.material_interface else None
            if b and b.get_name() not in vistos and b.get_path_name().startswith("/Game/"):
                vistos.add(b.get_name())
                if not (b.get_editor_property("used_with_nanite") and b.get_editor_property("used_with_instanced_static_meshes")):
                    b.set_editor_property("used_with_nanite", True)
                    b.set_editor_property("used_with_instanced_static_meshes", True)
                    MEL.recompile_material(b)
                    EAL.save_loaded_asset(b, only_if_is_dirty=False)


def cristal_opaco(mallas):
    """Con un solo cristal transparente, Unreal dibuja la casa entera sin Nanite (en miles de casas, la mitad de los fps).
    Se cambia por uno opaco, oscuro y brillante."""
    m = activo("M_PagodaCristal", unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", unreal.LinearColor(0.10, 0.085, 0.06, 1))
    MEL.connect_material_property(c, "", MP.MP_BASE_COLOR)
    r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200)
    r.set_editor_property("r", 0.18)
    MEL.connect_material_property(r, "", MP.MP_ROUGHNESS)
    for uso in ("used_with_nanite", "used_with_instanced_static_meshes"):
        m.set_editor_property(uso, True)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    for sm in mallas:
        for i, s in enumerate(sm.static_materials):
            mi = s.material_interface
            if mi and mi.get_blend_mode() not in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED):
                hc.informar("  %s: %s -> opaco" % (sm.get_name(), mi.get_name()))
                sm.set_material(i, m)
                EAL.save_loaded_asset(sm, only_if_is_dirty=False)
        if sm.get_num_nanite_triangles() == 0:
            hc.informar("  AVISO: %s sin Nanite" % sm.get_name())


def material_hojas(original, nombre):
    """Copia de un material de hojas del pack con dos cambios: puede ser rosa (parametros Cerezo y Rosa; los de color del
    pack no sirven, multiplican y el verde no tiene azul) y de lejos la hoja no se vuelve transparente (si no, desde el
    aire los parques parecen vacios)."""
    ruta = "%s/%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        return EAL.load_asset(ruta)
    m = EAL.duplicate_asset("%s/materials/trees_materials/%s" % (PACK, original), ruta)

    def param(nom, clase, valor):
        n = MEL.create_material_expression(m, clase, -400, -200)
        n.set_editor_property("parameter_name", nom)
        n.set_editor_property("default_value", valor)
        return n, ""

    def custom(codigo, salida, **entradas):
        ent = []
        for k in entradas:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", k)
            ent.append(ci)
        n = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -200, -300)
        n.set_editor_property("inputs", ent)
        n.set_editor_property("output_type", getattr(unreal.CustomMaterialOutputType, salida))
        n.set_editor_property("code", codigo)
        for k, (nodo, pin) in entradas.items():
            if not MEL.connect_material_expressions(nodo, pin, n, k):
                raise RuntimeError("No se pudo conectar %s en %s" % (k, nombre))
        return n

    def entrada(prop):
        return MEL.get_material_property_input_node(m, prop), MEL.get_material_property_input_node_output_name(m, prop)
    rosa = "float l = saturate(dot(C, float3(0.35, 0.6, 0.05)) * 1.8); return lerp(C, lerp(R * R * 0.75, lerp(R, 1.0, 0.25), l) * F, K);"
    r = param("Rosa", unreal.MaterialExpressionVectorParameter, unreal.LinearColor(0.86, 0.36, 0.48, 1))
    k = param("Cerezo", unreal.MaterialExpressionScalarParameter, 0.0)
    for prop, f in ((MP.MP_BASE_COLOR, "1.0"), (MP.MP_SUBSURFACE_COLOR, "0.45")):
        e = entrada(prop)
        if e[0]:
            MEL.connect_material_property(custom(rosa.replace("* F", "* " + f), "CMOT_FLOAT3", C=e, R=r, K=k), "", prop)
    e = entrada(MP.MP_OPACITY_MASK)
    pos = MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -600, 300)
    cam = MEL.create_material_expression(m, unreal.MaterialExpressionCameraPositionWS, -600, 400)
    lejos = custom("return saturate(A * (1.0 + 8.0 * saturate((length(P - C) - 25000.0) / 80000.0)));", "CMOT_FLOAT1", A=e, P=(pos, ""), C=(cam, ""))
    MEL.connect_material_property(lejos, "", MP.MP_OPACITY_MASK)
    for uso in ("used_with_nanite", "used_with_instanced_static_meshes"):
        m.set_editor_property(uso, True)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    return m


def cambios_de_color():
    """Colores: {numero: {material original: material nuevo}} para tejados y para arboles."""
    base = PACK + "/materials/building_materials/base_materials/MI_roof_0%d_Inst"
    r1, r2, r3 = [EAL.load_asset(base % i) for i in (1, 2, 3)]
    # r1 = teja verde, r2 = teja gris azulada, r3 = teja roja. El color 0 es el del pack, algo mas claro
    gris = instancia("MI_TejadoGris", r2, {"hue_color": (0.72, 0.66, 0.54, 1)})
    azul = instancia("MI_TejadoAzul", r2, {"hue_color": (0.50, 0.62, 0.80, 1)})
    jade = instancia("MI_TejadoJade", r1, {"hue_color": (0.62, 0.68, 0.56, 1)})
    teja = instancia("MI_TejadoTeja", r3, {"hue_color": (0.62, 0.50, 0.46, 1)})
    rojo = instancia("MI_TejadoRojo", r3, {"hue_color": (0.70, 0.42, 0.34, 1)})
    tejados = {0: {r2: gris, r3: teja}, 1: {r2: azul, r3: azul}, 2: {r2: jade, r3: jade}, 3: {r2: rojo, r3: rojo}}
    # Hojas: en copias de los materiales del pack, rosas (cerezos) o con su color
    mh = material_hojas("M_foliage", "M_PagodaHojas")
    mb = material_hojas("M_foliage_bamboo", "M_PagodaBambu")
    rosas = {1: (0.86, 0.36, 0.48, 1), 2: (0.90, 0.50, 0.60, 1), 3: (0.84, 0.36, 0.48, 1), 4: (0.88, 0.42, 0.54, 1), 5: (0.86, 0.36, 0.48, 1)}
    verde, cerezo = {}, {}
    for ruta in EAL.list_assets(PACK + "/materials/trees_materials", False, False):
        f = EAL.load_asset(ruta)
        if not isinstance(f, unreal.MaterialInstanceConstant) or not f.get_name().startswith("MI_foliage"):
            continue
        padre = {"M_foliage": mh, "M_foliage_bamboo": mb}.get(f.get_base_material().get_name())
        if not padre:
            continue
        esc = {str(p): MEL.get_material_instance_scalar_parameter_value(f, p) for p in MEL.get_scalar_parameter_names(f)}
        vec = {}
        for p in MEL.get_vector_parameter_names(f):
            c = MEL.get_material_instance_vector_parameter_value(f, p)
            vec[str(p)] = (c.r, c.g, c.b, c.a)
        corto = f.get_name()[3:].replace("_Inst", "")
        verde[f] = cerezo[f] = instancia("MI_Pagoda_" + corto, padre, vec, dict(esc, Cerezo=0.0))
        if padre == mh:
            cerezo[f] = instancia("MI_Cerezo_" + corto, padre, dict(vec, Rosa=rosas.get(int(corto[-2:]), rosas[1])), dict(esc, Cerezo=1.0))
    return tejados, {0: verde, 1: cerezo}


def main():
    with open(os.path.join(DATOS, "pagoda.json"), encoding="utf-8") as f:
        d = json.load(f)
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    hc.borrar_por_etiqueta(ETIQUETA)
    tierra = [a for a in hc.actores().get_all_level_actors() if type(a) is unreal.Landscape]
    esq = tierra[0].get_actor_location()
    cen = unreal.Vector(esq.x + d["centro_rel_cm"][0], esq.y + d["centro_rel_cm"][1], 0.0)
    suelo = Suelo(d)
    # El terreno del mapa tiene que ser el mismo que el del plano
    peor = 0.0
    for k in range(40):
        a, r = k * 2.4, 34.0 * k
        x, y = r * math.cos(a), r * math.sin(a)
        ignorar = []
        for _ in range(20):
            g = hc.trazar_suelo(cen.x + x * 100, cen.y + y * 100, 90000.0, -20000.0, ignorar)
            if not g or isinstance(g[2], unreal.LandscapeProxy):
                break
            ignorar.append(g[2])
        if not g:
            raise RuntimeError("No hay terreno en %.0f, %.0f" % (x, y))
        peor = max(peor, abs(g[0].z / 100.0 + suelo.alza - suelo.z(x, y)))
    hc.informar("Diferencia maxima entre el plano y el terreno: %.2f m" % peor)
    if peor > 0.3:
        raise RuntimeError("El terreno ha cambiado: repite Tools/ciudad_pagoda_plano.py")

    # Suelo
    mat = material_suelo(cen, suelo.R)
    LADO = 44       # vertices por trozo (unos 350 m)
    total = 0
    for j in range(0, suelo.n - 1, LADO):
        for i in range(0, suelo.n - 1, LADO):
            v, uv, tri = suelo.trozo(i, min(i + LADO, suelo.n - 1), j, min(j + LADO, suelo.n - 1))
            if not tri:
                continue
            # Cada trozo con su propio centro
            px, py = sum(p[0] for p in v) / len(v), sum(p[1] for p in v) / len(v)
            pzz = v[0][2]
            nombre = "SM_PagodaSuelo_%d_%d" % (i // LADO, j // LADO)
            sm = crear_malla(nombre, [(p[0] - px, p[1] - py, p[2] - pzz) for p in v], uv, tri, mat, False, False)
            # Margen hacia arriba: el suelo sube con la distancia y, sin esto, Unreal cree que lo tapa el terreno y no lo dibuja
            sm.set_editor_property("positive_bounds_extension", unreal.Vector(0.0, 0.0, 800.0))
            EAL.save_loaded_asset(sm, only_if_is_dirty=False)
            a = hc.crear_actor(sm, unreal.Vector(cen.x + px * 100, cen.y + py * 100, pzz * 100), None, ETIQUETA, "GranContinente/Ciudades/Pagoda", nombre[3:])
            c = a.static_mesh_component
            c.set_mobility(unreal.ComponentMobility.STATIC)
            c.set_collision_profile_name("BlockAll")
            c.set_cast_shadow(False)
            a.set_editor_property("is_spatially_loaded", False)
            total += len(tri)
    hc.informar("Suelo: %d triangulos" % total)
    pz = terrazas(d["terrazas"])
    sm = crear_malla("SM_PagodaTerrazas", pz.v, pz.uv, pz.tri, EAL.load_asset("/Game/GranContinente/Puente/MI_Puente_Piedra"), True, True)
    a = hc.crear_actor(sm, cen, None, ETIQUETA, "GranContinente/Ciudades/Pagoda", "Pagoda_Terrazas")
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    a.static_mesh_component.set_collision_profile_name("BlockAll")
    a.set_editor_property("is_spatially_loaded", False)

    # Copias
    indice = {r.split(".")[0].rsplit("/", 1)[1]: r.split(".")[0] for r in EAL.list_assets(PACK + "/meshes", True, False)}
    mallas, sectores = {}, {}
    for clave, lista in d["copias"].items():
        nombre, color = clave.split("|")
        if nombre not in mallas:
            m = EAL.load_asset(indice[nombre] if nombre.startswith("SM_") else "%s/SM_Pagoda_%s" % (CARPETA, nombre))
            if not m:
                raise RuntimeError("Falta la malla %s" % nombre)
            mallas[nombre] = m
        for c in lista:
            s = (int(math.floor(c[0] / SECTOR)), int(math.floor(c[1] / SECTOR)))
            sectores.setdefault(s, {}).setdefault((nombre, int(color)), []).append(c)
    preparar_pack([m for n, m in mallas.items() if n.startswith("SM_")])
    cristal_opaco([m for n, m in mallas.items() if not n.startswith("SM_")])
    for n, m in mallas.items():
        raros = [s.material_interface.get_name() for s in m.static_materials if s.material_interface and s.material_interface.get_blend_mode()
                 not in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED)]
        if raros or m.get_num_nanite_triangles() == 0:
            hc.informar("  AVISO: %s se dibuja sin Nanite %s" % (n, raros))
    tejados, cerezos = cambios_de_color()
    clase = hc.clase_cpp("CiudadSector")
    copias = 0
    for (sx, sy), grupos in sorted(sectores.items()):
        ox, oy = cen.x + (sx + 0.5) * SECTOR * 100, cen.y + (sy + 0.5) * SECTOR * 100
        act = hc.crear_actor(clase, unreal.Vector(ox, oy, 25000.0), None, ETIQUETA, "GranContinente/Ciudades/Pagoda", "Pagoda_%d_%d" % (sx, sy))
        act.set_editor_property("is_spatially_loaded", False)
        for (nombre, color), lista in sorted(grupos.items()):
            tr = [unreal.Transform(unreal.Vector(cen.x + c[0] * 100, cen.y + c[1] * 100, c[2] * 100),
                                   unreal.Rotator(roll=0.0, pitch=0.0, yaw=c[3]), unreal.Vector(c[4], c[4], c[5])) for c in lista]
            if nombre.startswith("SM_"):
                ver, choca, sombra = next(v for k, v in ADORNOS.items() if nombre.startswith(k))
                cambios = cerezos[color]
            else:
                ver, choca, sombra, cambios = 0, True, True, tejados[color]
            act.anadir_copias(mallas[nombre], tr, ver * 100.0, choca, sombra, cambios)
        copias += act.total_copias()
    hc.informar("Ciudad: %d copias en %d sectores" % (copias, len(sectores)))

    # El lugar descubrible estaba en el centro exacto (ahora dentro de la pagoda): pasa a la plaza, delante de la escalinata
    for a in hc.actores().get_all_level_actors():
        if a.get_actor_label() == "Lugar_E1":
            x, y = 125.0, 0.0
            p = unreal.Vector(cen.x + x * 100, cen.y + y * 100, suelo.z(x, y) * 100 + 300.0)
            if (a.get_actor_location() - p).length() > 50.0:
                a.modify(True)
                a.set_actor_location(p, False, False)
                EAL.save_loaded_asset(a, only_if_is_dirty=False)
                hc.informar("Lugar_E1 movido a la plaza (archivo: %s)" % a.get_package().get_name())
    hc.guardar_todo()


try:
    main()
except Exception as e:  # noqa: BLE001
    import traceback
    hc.error("Fallo: %s\n%s" % (e, traceback.format_exc()))
hc.terminar()
