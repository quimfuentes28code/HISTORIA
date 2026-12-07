"""Lava liquida en los volcanes: coladas que fluyen cuesta abajo y lagos de lava en los crateres.

Antes la lava solo estaba pintada en el suelo. Unreal no trae un "plugin de lava" como el de agua (el plugin Water
no dibuja bien superficies en cuestas ni a esa altura), asi que la lava es una superficie propia:
  - una cinta por colada, dentro de su cauce (generado/lava.json, lo crea Tools/lava_mapa.py --cauces): plana de
    lado a lado, siempre cuesta abajo y metida bajo el suelo en los bordes y en los extremos;
  - un lago por crater, que lo llena casi entero (el borde del crater lo recorta), con M_LavaLago: lava fundida que
    gira y se pliega, con oleaje lento y burbujas que crecen, revientan y dejan un anillo al rojo;
  - se puede andar por encima (choca solo con el personaje y la camara). El fuego de los pies y las burbujas
    grandes de cerca los pone UEfectosLava (C++), con los materiales M_FuegoPies y M_LavaBurbuja de aqui;
  - material M_LavaLiquida, sin texturas (codigo HLSL en nodos Custom): placas de costra (Voronoi deformado) con
    grietas que brillan segun la temperatura (cuerpo negro), que bajan por la colada mas rapido en el centro;
    bordes y frente mas frios, normales y relieve real de las placas (WPO). Alumbra alrededor (Lumen).
Crea /Game/GranContinente/Lava/... y los actores "Lava_Coladas" y "Lava_Lagos" en L_GranContinente
(etiqueta LavaLiquida; se puede repetir: borra los anteriores). Con {"solo_materiales": true} no toca el mapa.
"""

import json
import math
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402
import lava_hlsl as LH  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
CARPETA = "/Game/GranContinente/Lava"
GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
ETIQUETA = "LavaLiquida"
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary


# Funciones HLSL comunes de la lava (van dentro de cada nodo Custom: un "struct" con funciones)
HLSL_LAVA = r"""
struct Lava
{
    float h1(float2 p) { return frac(sin(dot(p, float2(12.9898, 78.233))) * 43758.5453); }
    float2 h2(float2 p) { p = float2(dot(p, float2(127.1, 311.7)), dot(p, float2(269.5, 183.3))); return frac(sin(p) * 43758.5453); }
    float ruido(float2 p)
    {
        float2 i = floor(p); float2 f = frac(p); float2 u = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(h1(i), h1(i + float2(1, 0)), u.x), lerp(h1(i + float2(0, 1)), h1(i + float2(1, 1)), u.x), u.y);
    }
    float2 voronoi(float2 p)
    {
        float2 n = floor(p); float2 f = frac(p); float d1 = 8.0; float d2 = 8.0;
        for (int j = -1; j <= 1; j++)
        for (int i = -1; i <= 1; i++)
        {
            float2 g = float2(i, j); float2 r = g + h2(n + g) - f; float d = dot(r, r);
            if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; }
        }
        return float2(sqrt(d1), sqrt(d2));
    }
    // Costra en el punto q (metros): x = altura de la placa (0..1), y = grieta (1 = lava al rojo)
    float2 costra(float2 q, float esc)
    {
        float2 w = q / esc;
        w += (float2(ruido(w * 0.35), ruido(w * 0.35 + 17.3)) - 0.5) * 1.3;
        float2 v = voronoi(w);
        float borde = v.y - v.x;
        float grieta = 1.0 - smoothstep(0.012, 0.085, borde);
        float2 v2 = voronoi(w * 3.1 + 5.7);
        float fina = 1.0 - smoothstep(0.006, 0.035, v2.y - v2.x);
        float alto = smoothstep(0.0, 0.3, borde) * (0.7 + 0.3 * ruido(w * 2.3));
        // Grano de la roca: de cerca la costra es aspera, no lisa
        alto += (ruido(w * 11.0) - 0.5) * 0.10 + (ruido(w * 25.0 + 3.0) - 0.5) * 0.05;
        return float2(alto - fina * 0.15, saturate(grieta + fina * 0.3));
    }
    // Costra que fluye cuesta abajo (+P.x): mas rapida en el centro que en los bordes. Dos fases que se
    // relevan (tecnica de "flow map"): asi la textura nunca se estira.
    float2 flujo(float2 P, float e, float T, float vel, float esc)
    {
        float s = vel * (saturate(1.0 - pow(e / 0.62, 2.0)) + 0.04);
        float ciclo = 7.0;
        float f0 = frac(T / ciclo); float f1 = frac(T / ciclo + 0.5);
        float2 a = costra(P - float2(s * f0 * ciclo, 0.0) + float2(0.0, floor(T / ciclo) * 4.7), esc);
        float2 b = costra(P - float2(s * f1 * ciclo, 0.0) + float2(0.0, floor(T / ciclo + 0.5) * 4.7 + 13.1), esc);
        float wa = 1.0 - abs(1.0 - 2.0 * f0);
        return lerp(b, a, wa);
    }
    // Al salir del crater aun es lava fundida, como la del lago: la costra se va formando en los primeros 250 m
    float recien(float2 P, float e, float T, float vel)
    {
        float k = 1.0 - smoothstep(90.0, 330.0, P.x);
        float2 q = float2(P.x / 14.0 - T * vel / 14.0, P.y / 5.0);
        q += (float2(ruido(q * 0.7 + 3.1), ruido(q * 0.7 + 9.4)) - 0.5) * 2.4;
        float n = ruido(q) * 0.6 + ruido(q * 2.3 + 5.0) * 0.4;
        return k * saturate(0.22 + 0.72 * n) * (1.0 - smoothstep(0.42, 0.66, e));
    }
    // Temperatura (0..1) de la superficie: grietas y chorro central calientes, bordes y frente enfriados
    float temperatura(float2 c, float2 P, float e, float fin, float T, float vel)
    {
        float frio = saturate(smoothstep(0.32, 0.6, e) + (1.0 - fin) * 0.7);
        float fuente = recien(P, e, T, vel);
        float chorro = saturate(1.0 - e / 0.14) * (0.55 + 0.45 * ruido(float2(P.x / 9.0 - T * vel / 9.0, P.y / 4.0)));
        return saturate(max(max(c.y * (1.0 - 0.8 * frio), chorro * 0.55 * (1.0 - frio)), fuente));
    }
};
Lava L;
"""

# Nodo 1: x = temperatura, y = altura de la costra (0..1), z = grieta
CODIGO_SUPERFICIE = HLSL_LAVA + r"""
float2 c = L.flujo(P, E.x, T, Vel, Esc);
float t = L.temperatura(c, P, E.x, E.y, T, Vel);
float lejos = saturate(Depth / DistLejos);
float calor = lerp(LejosCalor, 0.56, 1.0 - smoothstep(90.0, 330.0, P.x));
t = lerp(t, calor * (1.0 - saturate(smoothstep(0.32, 0.6, E.x))), lejos);
return float3(t, c.x, c.y);
"""

# Nodo 2: normal (espacio tangente) a partir de la altura de la costra
CODIGO_NORMAL = HLSL_LAVA + r"""
float d = 0.12;
float h0 = L.flujo(P, E.x, T, Vel, Esc).x;
float hx = L.flujo(P + float2(d, 0), E.x, T, Vel, Esc).x;
float hy = L.flujo(P + float2(0, d), E.x, T, Vel, Esc).x;
float k = Relieve * (1.0 - saturate(Depth / 8000.0));
return normalize(float3(-(hx - h0) / d * k, -(hy - h0) / d * k, 1.0));
"""

# Nodo 3: color de la luz de la lava segun la temperatura (de rojo oscuro a amarillo, como un cuerpo al rojo)
CODIGO_BRILLO = r"""
float3 c1 = float3(0.35, 0.015, 0.0);
float3 c2 = float3(1.0, 0.22, 0.015);
float3 c3 = float3(1.0, 0.62, 0.18);
float3 col = t < 0.6 ? lerp(c1, c2, t / 0.6) : lerp(c2, c3, (t - 0.6) / 0.4);
return col * Brillo * pow(saturate(t), 2.2);
"""



def entrada(nombre):
    """Entrada con nombre de un nodo Custom (HLSL)."""
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", nombre)
    return ci

def crear_material():
    ruta = CARPETA + "/M_LavaLiquida"
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_LavaLiquida", CARPETA, unreal.Material,
                                                                 unreal.MaterialFactoryNew())

    def e(clase, x, y, **props):
        n = MEL.create_material_expression(m, clase, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def con(a, sa, b, sb):
        MEL.connect_material_expressions(a, sa, b, sb)

    def escalar(nombre, valor, x, y):
        return e(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=nombre, default_value=valor)

    def custom(codigo, entradas, tipo, x, y, desc):
        n = e(unreal.MaterialExpressionCustom, x, y, code=codigo, output_type=tipo, description=desc,
              inputs=[entrada(k) for k, _ in entradas])
        for k, src in entradas:
            con(src, "", n, k)
        return n

    def mascara(src, canales, x, y):
        n = e(unreal.MaterialExpressionComponentMask, x, y, r="r" in canales, g="g" in canales, b="b" in canales,
              a="a" in canales)
        con(src, "", n, "")
        return n

    uv0 = e(unreal.MaterialExpressionTextureCoordinate, -2200, 0, coordinate_index=0)   # metros
    uv1 = e(unreal.MaterialExpressionTextureCoordinate, -2200, 150, coordinate_index=1)  # borde, extremos
    tiempo = e(unreal.MaterialExpressionTime, -2200, 300)
    prof = e(unreal.MaterialExpressionPixelDepth, -2200, 400)
    vel = escalar("Velocidad", 0.35, -2200, 500)        # m/s en el centro de la colada
    esc = escalar("TamanoPlaca", 3.2, -2200, 600)       # m
    comunes = [("P", uv0), ("E", uv1), ("T", tiempo), ("Vel", vel), ("Esc", esc), ("Depth", prof)]
    sup = custom(CODIGO_SUPERFICIE, comunes + [("DistLejos", escalar("DistanciaLejos", 40000.0, -2200, 700)),
                                               ("LejosCalor", escalar("LejosCalor", 0.3, -2200, 800))],
                 unreal.CustomMaterialOutputType.CMOT_FLOAT3, -1700, 0, "LavaSuperficie")
    nor = custom(CODIGO_NORMAL, comunes + [("Relieve", escalar("Relieve", 0.9, -2200, 900))],
                 unreal.CustomMaterialOutputType.CMOT_FLOAT3, -1700, 400, "LavaNormal")
    temp = mascara(sup, "r", -1400, 0)
    alto = mascara(sup, "g", -1400, 120)
    brillo = custom(CODIGO_BRILLO, [("t", temp), ("Brillo", escalar("Brillo", 4.0, -1700, 250))],
                    unreal.CustomMaterialOutputType.CMOT_FLOAT3, -1200, 0, "LavaBrillo")
    MEL.connect_material_property(brillo, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    # Color base: basalto casi negro (algo mas claro en lo alto de las placas); lo caliente, rojo oscuro
    base = e(unreal.MaterialExpressionLinearInterpolate, -1000, 200)
    con(e(unreal.MaterialExpressionConstant3Vector, -1200, 200, constant=unreal.LinearColor(0.009, 0.008, 0.0075, 1)), "", base, "A")
    con(e(unreal.MaterialExpressionConstant3Vector, -1200, 300, constant=unreal.LinearColor(0.25, 0.04, 0.01, 1)), "", base, "B")
    con(temp, "", base, "Alpha")
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rug = e(unreal.MaterialExpressionLinearInterpolate, -1000, 400, const_a=0.97, const_b=0.45)
    con(temp, "", rug, "Alpha")
    MEL.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(nor, "", unreal.MaterialProperty.MP_NORMAL)
    # El basalto apenas refleja: con el brillo normal, a pleno sol las placas se veian de color arena
    esp = e(unreal.MaterialExpressionLinearInterpolate, -1000, 500, const_a=0.08, const_b=0.5)
    con(temp, "", esp, "Alpha")
    MEL.connect_material_property(esp, "", unreal.MaterialProperty.MP_SPECULAR)
    # Relieve de verdad: las placas suben y las grietas bajan (en los bordes no, que siguen bajo el dique)
    wpo = custom(r"""
float borde = 1.0 - smoothstep(0.45, 0.6, E.x);
return float3(0.0, 0.0, (H - 0.45) * Alto * borde * saturate(E.y * 3.0));
""", [("H", alto), ("E", uv1), ("Alto", escalar("AltoPlaca", 30.0, -1400, 600))],
        unreal.CustomMaterialOutputType.CMOT_FLOAT3, -1000, 600, "LavaRelieve")
    MEL.connect_material_property(wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    m.set_editor_property("two_sided", False)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3
F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT4
MP = unreal.MaterialProperty


# NO_REHACER: M_LavaBurbuja y M_FuegoPies los carga el C++ (UEfectosLava) al arrancar y Unreal se cierra si se vacian.
# Para cambiarlos: borra el .uasset de Content/GranContinente/Lava con el editor cerrado y vuelve a pasar este script.
class Taller:
    """Crea un material (o lo vacia y lo rehace, sin cambiar de asset) y ayuda a poner nodos."""

    def __init__(self, nombre):
        ruta = "%s/%s" % (CARPETA, nombre)
        if EAL.does_asset_exist(ruta):
            self.m = unreal.load_asset(ruta)
            MEL.delete_all_material_expressions(self.m)
        else:
            self.m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                nombre, CARPETA, unreal.Material, unreal.MaterialFactoryNew())
        self.y = 0

    def e(self, clase, **props):
        self.y += 120
        n = MEL.create_material_expression(self.m, clase, -1400, self.y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def une(self, a, b, pin):
        if not MEL.connect_material_expressions(a, "", b, pin):
            hc.error("%s: no se pudo conectar %s" % (self.m.get_name(), pin))

    def sale(self, n, prop):
        if not MEL.connect_material_property(n, "", prop):
            hc.error("%s: no se pudo conectar la salida %s" % (self.m.get_name(), prop))

    def custom(self, codigo, entradas, tipo, desc):
        n = self.e(unreal.MaterialExpressionCustom, code=codigo, output_type=tipo, description=desc,
                   inputs=[entrada(k) for k, _ in entradas])
        for k, src in entradas:
            self.une(src, n, k)
        return n

    def mascara(self, src, canales):
        n = self.e(unreal.MaterialExpressionComponentMask, r="r" in canales, g="g" in canales, b="b" in canales,
                   a="a" in canales)
        self.une(src, n, "")
        return n

    def datos_instancia(self, cuantos):
        """Numeros que manda el C++ con cada pieza (solo se leen en el vertice: pasan al pixel interpolados)."""
        previo = self.e(unreal.MaterialExpressionPerInstanceCustomData, data_index=0)
        for i in range(1, cuantos):
            u = self.e(unreal.MaterialExpressionAppendVector)
            self.une(previo, u, "A")
            self.une(self.e(unreal.MaterialExpressionPerInstanceCustomData, data_index=i), u, "B")
            previo = u
        v = self.e(unreal.MaterialExpressionVertexInterpolator)
        self.une(previo, v, "")
        return v

    def lava(self, t):
        """Color, rugosidad y brillo de la lava segun su temperatura."""
        self.sale(self.custom(CODIGO_BRILLO, [("t", t), ("Brillo", self.e(
            unreal.MaterialExpressionScalarParameter, parameter_name="Brillo", default_value=3.4))], F3, "LavaBrillo"),
            MP.MP_EMISSIVE_COLOR)
        self.sale(self.custom("return lerp(float3(0.03, 0.018, 0.014), float3(0.30, 0.05, 0.01), saturate(t * 1.4));",
                              [("t", t)], F3, "LavaBase"), MP.MP_BASE_COLOR)
        self.sale(self.custom("return lerp(0.55, 0.28, saturate(t * 1.3));", [("t", t)], F1, "LavaRugosidad"),
                  MP.MP_ROUGHNESS)

    def guardar(self):
        MEL.recompile_material(self.m)
        EAL.save_loaded_asset(self.m, only_if_is_dirty=False)
        return self.m


def material_lago():
    w = Taller("M_LavaLago")
    com = [("P", w.e(unreal.MaterialExpressionTextureCoordinate, coordinate_index=0)),
           ("T", w.e(unreal.MaterialExpressionTime))]
    borde = ("E", w.e(unreal.MaterialExpressionTextureCoordinate, coordinate_index=1))
    prof = ("Depth", w.e(unreal.MaterialExpressionPixelDepth))
    w.lava(w.mascara(w.custom(LH.LAGO, com + [borde, prof], F3, "LagoSuperficie"), "r"))
    w.sale(w.custom(LH.LAGO_NORMAL, com + [prof], F3, "LagoNormal"), MP.MP_NORMAL)
    w.sale(w.custom(LH.LAGO_OLAS, com + [borde], F3, "LagoOlas"), MP.MP_WORLD_POSITION_OFFSET)
    return w.guardar()


def material_burbuja():
    if EAL.does_asset_exist(CARPETA + "/M_LavaBurbuja"):
        return unreal.load_asset(CARPETA + "/M_LavaBurbuja")     # ver NO_REHACER
    w = Taller("M_LavaBurbuja")
    w.m.set_editor_property("used_with_instanced_static_meshes", True)
    w.lava(w.custom(LH.BURBUJA, [("UV", w.e(unreal.MaterialExpressionTextureCoordinate)),
                                 ("T", w.e(unreal.MaterialExpressionTime)), ("D", w.datos_instancia(2)),
                                 ("N", w.e(unreal.MaterialExpressionVertexNormalWS)),
                                 ("C", w.e(unreal.MaterialExpressionCameraVectorWS))], F1, "Burbuja"))
    return w.guardar()


def material_fuego():
    if EAL.does_asset_exist(CARPETA + "/M_FuegoPies"):
        return unreal.load_asset(CARPETA + "/M_FuegoPies")     # ver NO_REHACER
    w = Taller("M_FuegoPies")
    for k, v in (("used_with_instanced_static_meshes", True), ("two_sided", True),
                 ("blend_mode", unreal.BlendMode.BLEND_ALPHA_COMPOSITE),
                 ("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)):
        w.m.set_editor_property(k, v)
    f = w.custom(LH.FUEGO, [("UV", w.e(unreal.MaterialExpressionTextureCoordinate)),
                            ("T", w.e(unreal.MaterialExpressionTime)), ("D", w.datos_instancia(3))], F4, "Fuego")
    w.sale(w.mascara(f, "rgb"), MP.MP_EMISSIVE_COLOR)
    w.sale(w.mascara(f, "a"), MP.MP_OPACITY)
    return w.guardar()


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


def construir(vertices, uvs, triangulos, uvs2=None):
    """Malla dinamica a partir de listas de Python (cm, UV y triangulos)."""
    dm = unreal.DynamicMesh()
    buf = unreal.GeometryScriptSimpleMeshBuffers()
    buf.set_editor_property("vertices", [unreal.Vector(*p) for p in vertices])
    buf.set_editor_property("uv0", [unreal.Vector2D(*u) for u in uvs])
    if uvs2:
        buf.set_editor_property("uv1", [unreal.Vector2D(*u) for u in uvs2])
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
    # UV en metros: con la precision normal (16 bits) el dibujo sale deformado lejos del origen
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    aj = sme.get_lod_build_settings(sm, 0)
    for k, v in (("use_full_precision_u_vs", True), ("recompute_normals", False), ("recompute_tangents", True),
                 ("generate_lightmap_u_vs", False)):
        aj.set_editor_property(k, v)
    sme.set_lod_build_settings(sm, 0, aj)
    # Choque con la forma exacta, para andar por encima
    sm.get_editor_property("body_setup").set_editor_property(
        "collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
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


def suelo_z(x, y):
    """Altura del terreno (cm), sin contar rocas ni arboles."""
    fuera = []
    for _ in range(6):
        h = hc.trazar_suelo(x, y, ignorar=fuera)
        if not h:
            return None
        if h[2] is None or "Landscape" in h[2].get_class().get_name():
            return h[0].z
        fuera.append(h[2])
    return None


def hundir_en_lagos(verts, lagos):
    """Dentro del crater la colada va por debajo del lago y asoma justo en la orilla. A la misma altura se
    mezclaban las dos superficies y la union salia en dientes de sierra."""
    for i, (x, y, z) in enumerate(verts):
        for l in lagos:
            q = math.hypot(x - l["centro"][0], y - l["centro"][1]) / l["radio_cm"]
            if q < 0.985:
                k = min(1.0, (0.985 - q) / 0.045)
                verts[i] = (x, y, z + (min(z, l["z_cm"] - 250.0) - z) * k * k * (3 - 2 * k))
                break
    return verts


FRENTE = 45          # filas del final de la colada que se rehacen con mas detalle
VISIBLE = 0.62       # parte de la malla (del centro al borde) que asoma del suelo


def frente(c, verts, esq, V, U, U2, T):
    """El final de la colada: un lobulo redondeado de mas de un metro de grueso, de contorno irregular, apoyado en el
    terreno. (Antes la lava se metia en el suelo poco a poco y parecia una lamina recortada.)"""
    cols, ini, sub_f, sub_c = c["columnas"], c["filas"] - 1 - FRENTE, 2, 4
    nf, nc = FRENTE * sub_f + 1, (cols - 1) * sub_c + 1
    fase = verts[0][0] * 0.001 + c["filas"]

    def mezcla(lista, f, k):
        f0, k0 = min(int(f), c["filas"] - 2), min(int(k), cols - 2)
        a, b = f - f0, k - k0
        p = [lista[(f0 + i) * cols + k0 + j] for i in (0, 1) for j in (0, 1)]
        return [(p[0][n] * (1 - b) + p[1][n] * b) * (1 - a) + (p[2][n] * (1 - b) + p[3][n] * b) * a
                for n in range(len(p[0]))]

    base = len(V)
    for i in range(nf):
        f = ini + i / sub_f
        u = max(0.0, (f - (c["filas"] - 1 - 18)) / 14.0)     # 0 hasta empezar la punta, 1 en la punta
        for j in range(nc):
            k = j / sub_c
            x, y, z = mezcla(verts, f, k)
            uv, uv2 = mezcla(c["uv"], f, k), mezcla(c["uv2"], f, k)
            rho = math.hypot(uv2[0] / VISIBLE, u)
            m = (uv[0] / 100.0, uv[1] / 100.0)
            rho *= 1.0 + 0.07 * math.sin(m[0] * 19 + fase) * math.cos(m[1] * 23 + fase * 1.7) \
                + 0.03 * math.sin(m[0] * 37 + m[1] * 31 + fase)
            suelo = suelo_z(esq.x + x, esq.y + y) if i else None
            if suelo is not None:
                grueso = 140.0 * math.sqrt(1.0 - rho ** 4) if rho < 1.0 else -min(120.0, (rho - 1.0) * 500.0)
                # Entra poco a poco al principio: la primera fila coincide con la de la colada
                w = min(1.0, i / 24.0)
                lob = suelo + grueso
                # Donde la colada ya se hunde en el suelo manda el lobulo; en el cauce, la superficie de la colada
                alto = max(z, lob) if rho < 1.0 else (lob if u > 0 else min(z, lob))
                z = z + (alto - z) * w
            V.append((x, y, z))
            U.append(uv)
            U2.append((min(1.0, max(uv2[0], VISIBLE * rho * min(1.0, u * 2))), max(uv2[1], 0.45)))
    for i in range(nf - 1):
        for j in range(nc - 1):
            a = base + i * nc + j
            T.append((a, a + nc, a + 1))
            T.append((a + 1, a + nc, a + nc + 1))


def mallas(datos, esq):
    # Coladas: rejilla densa (filas cada 2 m) por colada, ya ajustada al cauce (Tools/lava_mapa.py --cauces)
    V, U, U2, T = [], [], [], []
    for c in datos["cintas"]:
        base = len(V)
        verts = c["vertices"] if not c.get("pegar", True) else pegar_al_suelo(c["vertices"], c["columnas"], esq)
        verts = hundir_en_lagos([tuple(p) for p in verts], datos["lagos"])
        V.extend(verts)
        U.extend(c["uv"])
        U2.extend(c.get("uv2") or [[0.0, 1.0]] * len(verts))
        cols = c["columnas"]
        for f in range(c["filas"] - 1 - FRENTE):
            for k in range(cols - 1):
                a = base + f * cols + k
                b, cc, d = a + 1, a + cols, a + cols + 1
                T.append((a, cc, b))
                T.append((b, cc, d))
        frente(c, verts, esq, V, U, U2, T)
    coladas = construir(V, U, T, U2)
    # Lagos de los crateres: discos con anillos (UV en metros; UV1.x = 0 centro, 1 orilla)
    V, U, U2, T = [], [], [], []
    for l in datos["lagos"]:
        cx, cy = l["centro"]
        r, z = l["radio_cm"], l["z_cm"]
        n, anillos = 160, 48
        base = len(V)
        V.append((cx, cy, z))
        U.append((0.0, 0.0))
        U2.append((0.0, 1.0))
        for k in range(1, anillos + 1):
            rr = r * k / anillos
            # Los dos ultimos anillos se hunden: donde el crater se abre, el lago se mete bajo la colada que sale
            zz = z - {anillos - 1: 50.0, anillos: 120.0}.get(k, 0.0)
            for i in range(n):
                a = 2 * math.pi * i / n
                x, y = rr * math.cos(a), rr * math.sin(a)
                V.append((cx + x, cy + y, zz))
                U.append((x / 100.0, y / 100.0))      # metros desde el centro del lago
                U2.append((k / anillos, 1.0))
        for i in range(n):
            T.append((base, base + 1 + (i + 1) % n, base + 1 + i))
        for k in range(1, anillos):
            a0 = base + 1 + (k - 1) * n
            a1 = base + 1 + k * n
            for i in range(n):
                j = (i + 1) % n
                T.append((a0 + i, a1 + j, a1 + i))
                T.append((a0 + i, a0 + j, a1 + j))
    lagos = construir(V, U, T, U2)
    return coladas, lagos


def main():
    with open(os.path.join(GEN, "lava.json"), encoding="utf-8") as f:
        datos = json.load(f)
    if not EAL.does_directory_exist(CARPETA):
        EAL.make_directory(CARPETA)
    m = crear_material()
    mi_rio = crear_mi(m, "Colada", {})
    mi_lago = crear_mi(material_lago(), "Lago", {})
    material_burbuja()
    material_fuego()
    if hc.argumentos().get("solo_materiales"):
        return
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
        # Solida solo para el personaje y la camara. De tipo "dinamico": los rayos que buscan el suelo para plantar
        # arboles, cesped y piedras solo miran lo estatico y la atraviesan.
        comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
        comp.set_collision_object_type(unreal.CollisionChannel.ECC_WORLD_DYNAMIC)
        comp.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
        for canal in (unreal.CollisionChannel.ECC_PAWN, unreal.CollisionChannel.ECC_CAMERA):
            comp.set_collision_response_to_channel(canal, unreal.CollisionResponseType.ECR_BLOCK)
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
