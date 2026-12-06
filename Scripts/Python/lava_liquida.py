"""Lava liquida en los volcanes: coladas que fluyen cuesta abajo y lagos de lava en los crateres.

Antes la lava solo estaba pintada en el suelo. Unreal no trae un "plugin de lava" como el de agua (el plugin Water
no dibuja bien superficies en cuestas ni a esa altura), asi que la lava es una superficie propia:
  - una cinta por colada, dentro de su cauce (generado/lava.json, lo crea Tools/lava_mapa.py --cauces): plana de
    lado a lado, siempre cuesta abajo y metida bajo el suelo en los bordes y en los extremos;
  - un disco por crater, que el borde del crater recorta;
  - material M_LavaLiquida, sin texturas (codigo HLSL en nodos Custom): placas de costra (Voronoi deformado) con
    grietas que brillan segun la temperatura (cuerpo negro), que bajan por la colada mas rapido en el centro;
    bordes y frente mas frios, normales y relieve real de las placas (WPO). Alumbra alrededor (Lumen).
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
    // Temperatura (0..1) de la superficie: grietas y chorro central calientes, bordes y frente enfriados
    float temperatura(float2 c, float2 P, float e, float fin, float T, float vel)
    {
        float frio = saturate(smoothstep(0.32, 0.6, e) + (1.0 - fin) * 0.7);
        float chorro = saturate(1.0 - e / 0.14) * (0.55 + 0.45 * ruido(float2(P.x / 9.0 - T * vel / 9.0, P.y / 4.0)));
        return saturate(max(c.y * (1.0 - 0.8 * frio), chorro * 0.55 * (1.0 - frio)));
    }
};
Lava L;
"""

# Nodo 1: x = temperatura, y = altura de la costra (0..1), z = grieta
CODIGO_SUPERFICIE = HLSL_LAVA + r"""
float2 c = L.flujo(P, E.x, T, Vel, Esc);
float t = L.temperatura(c, P, E.x, E.y, T, Vel);
float lejos = saturate(Depth / DistLejos);
t = lerp(t, LejosCalor * (1.0 - saturate(smoothstep(0.32, 0.6, E.x))), lejos);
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
    con(e(unreal.MaterialExpressionConstant3Vector, -1200, 200, constant=unreal.LinearColor(0.022, 0.019, 0.017, 1)), "", base, "A")
    con(e(unreal.MaterialExpressionConstant3Vector, -1200, 300, constant=unreal.LinearColor(0.25, 0.04, 0.01, 1)), "", base, "B")
    con(temp, "", base, "Alpha")
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rug = e(unreal.MaterialExpressionLinearInterpolate, -1000, 400, const_a=0.88, const_b=0.45)
    con(temp, "", rug, "Alpha")
    MEL.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(nor, "", unreal.MaterialProperty.MP_NORMAL)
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
    # Coladas: rejilla densa (filas cada 2 m) por colada, ya ajustada al cauce (Tools/lava_mapa.py --cauces)
    V, U, U2, T = [], [], [], []
    for c in datos["cintas"]:
        base = len(V)
        verts = c["vertices"] if not c.get("pegar", True) else pegar_al_suelo(c["vertices"], c["columnas"], esq)
        V.extend(verts)
        U.extend(c["uv"])
        U2.extend(c.get("uv2") or [[0.0, 1.0]] * len(verts))
        cols = c["columnas"]
        for f in range(c["filas"] - 1):
            for k in range(cols - 1):
                a = base + f * cols + k
                b, cc, d = a + 1, a + cols, a + cols + 1
                T.append((a, cc, b))
                T.append((b, cc, d))
    coladas = construir(V, U, T, U2)
    # Lagos de los crateres: discos con anillos (UV en metros; UV1.x = cuanto al borde, para la costra fria)
    V, U, U2, T = [], [], [], []
    for l in datos["lagos"]:
        cx, cy = l["centro"]
        r, z = l["radio_cm"], l["z_cm"]
        n, anillos = 64, 12
        base = len(V)
        V.append((cx, cy, z))
        U.append((cx / 100.0, cy / 100.0))
        U2.append((0.0, 1.0))
        for k in range(1, anillos + 1):
            rr = r * k / anillos
            for i in range(n):
                a = 2 * math.pi * i / n
                x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
                V.append((x, y, z))
                U.append((x / 100.0, y / 100.0))
                U2.append((0.62 * k / anillos, 1.0))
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
    # En el crater la lava casi no corre (gira despacio) y tiene placas mas grandes
    mi_lago = crear_mi(m, "Lago", {"Velocidad": 0.06, "TamanoPlaca": 5.0})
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
