"""Casas, templo, pagoda, torii, faroles, puentes y cerezos gigantes de la Ciudad de la pagoda (E1): materiales y mallas
Nanite con choque exacto en /Game/Ciudades/Pagoda.

Las formas son propias: las calcula "python Scripts/Python/pagoda_modelos.py --guardar" (fuera de Unreal, que no trae numpy)
y las deja en Saved/Historia/pagoda/formas.bin. Las texturas son fotos de Poly Haven (CC0): madera vieja, pintura descascarillada,
yeso, roca, muro japones y tela; estan en SourceAssets/PolyHaven. Las mallas pesan mucho y no van a Git: cada PC las crea con
Tools/PrepararCiudades.ps1.
El viento de las flores NO usa el centro del objeto: con miles de copias ese centro no es el de cada arbol y los arboles del
pack flotaban y giraban (fallo de la primera version).
Argumentos (JSON, opcionales): {"solo": ["Machiya1"]}, {"materiales": true} solo rehace los materiales
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/pagoda_edificios.py
"""

import array
import json
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

CARPETA = "/Game/Ciudades/Pagoda"
FORMAS = os.path.join(RAIZ, "Saved", "Historia", "pagoda", "formas.json")
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
# Valores de fabrica de cada pieza y lo que cambia en cada material:
#   tam = metros que ocupa la textura (a lo ancho, a lo largo de la veta)   gira = la veta de la foto va tumbada
#   foto = cuanto color propio de la foto se conserva    pieza / copia = diferencia entre piezas / entre edificios
#   gasto = cantos comidos y, con pintura, trozos pelados    sucio = barro cerca del suelo    musgo = verde en lo que mira arriba
BASE = dict(tam=(1.0, 1.0), gira=0, color=(0.5, 0.5, 0.5), foto=0.6, contraste=1.0, rugosidad=1.0, relieve=1.0, brillo=0.0, pieza=0.15, copia=0.10,
            gasto=0.0, sucio=0.5, musgo=0.0, metal=0.0, pintura=0.0)
VIEJA = dict(tex="rough_wood", tam=(0.8, 1.7), gasto=0.5, pieza=0.28)
PIEZAS = {
    "Viga": dict(VIEJA, color=(0.066, 0.043, 0.030), copia=0.15),
    "Madera": dict(VIEJA, color=(0.150, 0.088, 0.052), copia=0.22),
    "MaderaRoja": dict(VIEJA, color=(0.165, 0.062, 0.040), copia=0.18),
    "Tablon": dict(VIEJA, color=(0.21, 0.165, 0.125), foto=0.9, gasto=0.7, sucio=0.0, musgo=0.12),
    "Bambu": dict(VIEJA, tam=(0.5, 2.2), color=(0.36, 0.25, 0.115), contraste=0.6, pieza=0.35, sucio=0.2),
    "Bermellon": dict(tex="wood_peeling_paint_weathered", tam=(1.3, 1.9), gira=1, color=(0.43, 0.052, 0.022), pintura=1.0, gasto=0.28, pieza=0.12, rugosidad=0.85),
    "Piedra": dict(tex="rock_face_03", tam=(1.5, 1.5), color=(0.215, 0.205, 0.185), foto=0.25, pieza=0.30, gasto=0.35, musgo=0.55, copia=0.05),
    "PiedraMuro": dict(tex="japanese_stone_wall", tam=(1.9, 1.9), color=(0.175, 0.17, 0.155), foto=0.6, musgo=0.6, pieza=0.0, sucio=0.7, relieve=1.3),
    "Enlucido": dict(tex="plastered_wall_03", tam=(2.6, 2.6), color=(0.60, 0.53, 0.42), foto=0.7, contraste=0.9, pieza=0.05, sucio=0.8, copia=0.10),
    "Teja": dict(tex="plaster_grey_04", tam=(1.1, 1.1), color=(0.088, 0.096, 0.108), foto=0.5, contraste=1.1, rugosidad=0.72, pieza=0.34, musgo=0.30, sucio=0.0, copia=0.12),
    "Papel": dict(tex="plastered_wall_03", tam=(1.6, 1.6), color=(0.60, 0.50, 0.35), foto=0.3, contraste=0.6, relieve=0.3, brillo=0.06, pieza=0.10, sucio=0.2),
    "Farol": dict(tex="hessian_230", tam=(0.5, 0.5), color=(0.62, 0.040, 0.018), foto=0.1, contraste=0.6, relieve=0.5, brillo=0.45, pieza=0.08, sucio=0.0),
    "Tela": dict(tex="hessian_230", tam=(0.27, 0.27), color=(0.030, 0.052, 0.135), foto=0.15, contraste=0.8, copia=0.25, sucio=0.0),
    "TelaRoja": dict(tex="hessian_230", tam=(0.27, 0.27), color=(0.36, 0.035, 0.025), foto=0.15, contraste=0.8, sucio=0.0),
    "TelaClara": dict(tex="hessian_230", tam=(0.27, 0.27), color=(0.64, 0.58, 0.47), foto=0.2, contraste=0.7, sucio=0.0),
    "Paja": dict(VIEJA, tam=(0.35, 1.0), color=(0.46, 0.34, 0.16), gasto=0.0, sucio=0.0),
    "Metal": dict(tex="plaster_grey_04", tam=(0.6, 0.6), color=(0.17, 0.20, 0.145), foto=0.6, contraste=1.4, rugosidad=0.65, metal=0.65, sucio=0.0, pieza=0.1),
    "Oro": dict(tex="plaster_grey_04", tam=(0.8, 0.8), color=(0.80, 0.50, 0.16), foto=0.1, contraste=0.6, rugosidad=0.5, metal=0.9, sucio=0.0, pieza=0.08),
    "Caqui": dict(tex="plaster_grey_04", color=(0.72, 0.20, 0.025), foto=0.1, contraste=0.5, rugosidad=0.5, sucio=0.0),
    "Manzana": dict(tex="plaster_grey_04", color=(0.45, 0.035, 0.025), foto=0.1, contraste=0.5, rugosidad=0.45, sucio=0.0),
    "Col": dict(tex="plaster_grey_04", color=(0.16, 0.27, 0.06), foto=0.1, contraste=0.8, rugosidad=0.7, sucio=0.0),
    "Corteza": dict(tex="bark_brown_02", tam=(1.0, 1.0), color=(0.095, 0.062, 0.052), foto=0.2, copia=0.25, pieza=0.0, musgo=0.0, sucio=0.0),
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


def importar(nombre, archivo=None, tipo="color"):
    t = unreal.AssetImportTask()
    t.filename = archivo or os.path.join(RAIZ, "SourceAssets", "Pagoda", nombre + ".png")
    t.destination_path, t.destination_name = CARPETA, nombre
    t.automated, t.replace_existing, t.save = True, True, False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    x = EAL.load_asset("%s/%s" % (CARPETA, nombre))
    if not x:
        raise RuntimeError("No se pudo importar %s" % t.filename)
    x.set_editor_property("srgb", tipo == "color")
    if tipo == "normal":
        x.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        x.set_editor_property("flip_green_channel", True)         # las de Poly Haven vienen en formato OpenGL
    elif tipo == "gris":
        x.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
    EAL.save_loaded_asset(x, only_if_is_dirty=False)
    return x


def poly(ident):
    """Color, relieve y rugosidad de una textura de Poly Haven."""
    d = os.path.join(RAIZ, "SourceAssets", "PolyHaven", ident, "textures", ident)
    return [importar("T_%s_%s" % (ident, n), "%s_%s_2k.jpg" % (d, corto), tipo)
            for n, corto, tipo in (("BaseColor", "diff", "color"), ("Normal", "nor_gl", "normal"), ("Rugosidad", "rough", "gris"))]


def material_piezas():
    """Padre de todas las piezas. El parametro Color es el tono medio; la foto aporta dibujo, manchas, relieve y brillo.
    Encima: cada pieza con su tono, cantos gastados, pintura pelada, barro abajo y musgo arriba."""
    texturas = {t: poly(t) for t in sorted({d["tex"] for d in PIEZAS.values()})}
    g = Grafo("M_PagodaPieza")
    S = unreal.MaterialSamplerType
    uv = g.codigo("return (G > 0.5 ? UV.yx : UV) / (G > 0.5 ? float2(TV, TU) : float2(TU, TV));", 2, UV=g.e("TextureCoordinate"),
                  G=g.num("Gira", 0), TU=g.num("TamanoU", 1), TV=g.num("TamanoV", 1))
    mundo = g.codigo("P = fmod(P, 100000.0); return float2(P.x + P.y * 0.83, P.z * 0.9 + P.x * 0.21) / 430.0;", 2, P=g.e("WorldPosition"))
    base, nor, rug = texturas["rough_wood"]

    def foto(nombre, tex, tipo, coord, **k):
        n = g.e("TextureSampleParameter2D", parameter_name=nombre, texture=tex, sampler_type=tipo, **k)
        g.une(coord, "", n, "UVs")
        return n
    c = foto("Textura", base, S.SAMPLERTYPE_COLOR, uv)
    # La media de la textura: su version mas pequena. Las manchas grandes: otra textura, estirada y fija en el mundo
    med = foto("Textura", base, S.SAMPLERTYPE_COLOR, uv, mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_LEVEL, const_mip_value=12)
    man = foto("Manchas", texturas["plaster_grey_04"][2], S.SAMPLERTYPE_LINEAR_GRAYSCALE, mundo)
    n = foto("Relieve", nor, S.SAMPLERTYPE_NORMAL, uv)
    r = foto("TexRugosidad", rug, S.SAMPLERTYPE_LINEAR_GRAYSCALE, uv)
    uv1, uv2 = g.e("TextureCoordinate", coordinate_index=1), g.e("TextureCoordinate", coordinate_index=2)
    # Mascaras: x = canto o madera al aire, y = musgo, z = barro
    masc = g.codigo("""
float l = dot(C, float3(0.3, 0.59, 0.11)) / max(dot(M, float3(0.3, 0.59, 0.11)), 0.01);
float m = saturate((N - 0.62) * 3.2 + 0.5);
float canto = smoothstep(0.84, 1.0, abs(A.y * 2.0 - 1.0)) * saturate(0.35 + m * 0.9);
float pelado = smoothstep(0.015, 0.09, C.r - C.b) * smoothstep(0.55 - G * 0.5, 1.05 - G * 0.5, m * 0.8 + frac(A.x * 5.3) * 0.35);
float x = P > 0.5 ? saturate(pelado + canto * 0.45 * smoothstep(0.7, 1.2, l + m * 0.3)) : canto * G;
float bajo = saturate(1.0 - H.x / 1.6);
float y = V * saturate(saturate(W.z * 1.6 - 0.25) + bajo * 0.6) * smoothstep(0.55, 0.95, m * 0.75 + (1.0 - saturate(l * 0.7)) * 0.6 + bajo * 0.15);
float z = B * saturate(1.0 - (H.x - 0.15) / (0.5 + m * 1.3)) * (0.5 + 0.5 * m);
return saturate(float3(x, y, z));
""", 3, C=(c, "RGB"), M=(med, "RGB"), N=(man, "R"), A=uv1, H=uv2, W=g.e("VertexNormalWS"), G=g.num("Gasto", 0), P=g.num("Pintura", 0),
                    V=g.num("Musgo", 0), B=g.num("Sucio", 0))
    color = g.codigo("""
float3 peso = float3(0.3, 0.59, 0.11);
float l = dot(C, peso) / max(dot(M, peso), 0.01);
float3 dibujo = lerp(l.xxx, C / max(M, 0.01), F * (1.0 - P));
dibujo = max(lerp(1.0, dibujo, T), 0.04);
float tono = 1.0 + VP * (frac(A.x * 13.7) - 0.5) * 2.0 + VC * (R - 0.5) * 2.0;
float calido = (frac(A.x * 37.1) - 0.5) * VP + (frac(R * 7.31) - 0.5) * VC;
float3 c = K * dibujo * tono * (1.0 + calido * float3(0.5, 0.0, -0.5));
c *= lerp(0.78, 1.16, saturate((N - 0.62) * 3.2 + 0.5));
float3 gastado = P > 0.5 ? float3(0.125, 0.078, 0.048) * l : c * 1.7 + 0.015;
c = lerp(c, gastado, Q.x);
c = lerp(c, c * float3(0.46, 0.40, 0.33) + float3(0.012, 0.009, 0.005), Q.z);
c = lerp(c, float3(0.060, 0.075, 0.022) * (0.6 + 0.6 * l), Q.y);
return saturate(c);
""", 3, C=(c, "RGB"), M=(med, "RGB"), N=(man, "R"), A=uv1, Q=masc, K=(g.col("Color", (0.5, 0.5, 0.5)), "RGB"), F=g.num("Foto", 0.6), T=g.num("Contraste", 1),
                     P=g.num("Pintura", 0), VP=g.num("Pieza", 0.1), VC=g.num("Copia", 0.1), R=g.e("PerInstanceRandom"))
    g.a(color, MP.MP_BASE_COLOR)
    g.a(g.codigo("return normalize(float3(N.xy * F * (1.0 - 0.4 * Q.y), N.z));", 3, N=(n, "RGB"), F=g.num("FuerzaRelieve", 1), Q=masc), MP.MP_NORMAL)
    g.a(g.codigo("return clamp(lerp(R * K, 0.95, max(Q.y, Q.z * 0.7)), 0.18, 1.0);", 1, R=(r, "R"), K=g.num("Rugosidad", 1), Q=masc), MP.MP_ROUGHNESS)
    g.a(g.e("Constant", r=0.4), MP.MP_SPECULAR)
    g.a(g.codigo("return K * (1.0 - max(Q.y, Q.z));", 1, K=g.num("Metalico", 0), Q=masc), MP.MP_METALLIC)
    g.a(g.codigo("return C * B;", 3, C=color, B=g.num("Brillo", 0.0)), MP.MP_EMISSIVE_COLOR)
    padre = g.fin()
    mats = {}
    for nombre, dif in PIEZAS.items():
        d = dict(BASE, **dif)
        mi = activo("MI_Pagoda_" + nombre, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.clear_all_material_instance_parameters(mi)
        MEL.set_material_instance_parent(mi, padre)
        for p, t in zip(("Textura", "Relieve", "TexRugosidad"), texturas[d["tex"]]):
            MEL.set_material_instance_texture_parameter_value(mi, p, t)
        MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*d["color"], 1))
        for p, v in (("TamanoU", d["tam"][0]), ("TamanoV", d["tam"][1]), ("Gira", d["gira"]), ("Foto", d["foto"]), ("Contraste", d["contraste"]), ("Rugosidad", d["rugosidad"]),
                     ("FuerzaRelieve", d["relieve"]), ("Brillo", d["brillo"]), ("Pieza", d["pieza"]), ("Copia", d["copia"]), ("Gasto", d["gasto"]), ("Sucio", d["sucio"]),
                     ("Musgo", d["musgo"]), ("Metalico", d["metal"]), ("Pintura", d["pintura"])):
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
    with open(os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado", "pagoda_terreno.json")) as f:
        es = json.load(f)["estanque"]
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
float2 est = (A.xy + rel.xy - E.xy) / RE.xy;
float seco = dot(est, est) < 1.0 && CC.z + rel.z < E.z + 8.0 ? 0.0 : 1.0;          // ninguno dentro del estanque
float tam = (6.0 + 4.0 * s.y) * borde * step(s.z, zona) * seco;
return CP + rel + (e1 * q.x + e2 * q.y) * tam;
""", 3, UV=g.e("TextureCoordinate"), L=g.e("PreSkinnedPosition"), T=g.e("Time"), C=cam, CP=resta(g, cam, pos), A=resta(g, cam, act),
                 CC=cam, E=(g.col("Estanque", (es["x"] * 100, es["y"] * 100, es["nivel"] * 100)), "RGB"),
                 RE=(g.col("RadiosEstanque", (es["rx"] * 115, es["ry"] * 115, 1)), "RGB"), RADIO=g.num("Radio", 130000.0)), MP.MP_WORLD_POSITION_OFFSET)
    return g.fin(False)


def leer(f, sitio, tipo, grupo):
    """Una lista de numeros de formas.bin, en grupos de 2 o 3."""
    f.seek(sitio[0])
    a = array.array(tipo)
    a.frombytes(f.read(sitio[1]))
    it = iter(a)
    return zip(*[it] * grupo)


def malla(nombre, partes, mats, nanite, f):
    dm = unreal.DynamicMesh()
    orden, total = list(partes), 0
    for i, mat in enumerate(orden):
        v, uv, tri, nor, uv1, uv2 = partes[mat]
        b = unreal.GeometryScriptSimpleMeshBuffers()
        b.set_editor_property("vertices", [unreal.Vector(x * 100.0, y * 100.0, z * 100.0) for x, y, z in leer(f, v, "f", 3)])
        b.set_editor_property("normals", [unreal.Vector(*p) for p in leer(f, nor, "f", 3)])
        for campo, sitio in (("uv0", uv), ("uv1", uv1), ("uv2", uv2)):
            b.set_editor_property(campo, [unreal.Vector2D(*p) for p in leer(f, sitio, "f", 2)])
        b.set_editor_property("triangles", [unreal.IntVector(*t) for t in leer(f, tri, "i", 3)])
        total += tri[1] // 12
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
    hc.informar("%s: %d triangulos, Nanite %d, materiales %s" % (nombre, total, sm.get_num_nanite_triangles(),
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
    with open(FORMAS[:-4] + "bin", "rb") as f:
        for nombre, partes in formas.items():
            if not a.get("solo") or nombre in a["solo"]:
                malla(nombre, partes, mats, nombre != "Petalos", f)


try:
    main()
except Exception as e:  # noqa: BLE001
    import traceback
    hc.error("Fallo: %s\n%s" % (e, traceback.format_exc()))
hc.terminar()
