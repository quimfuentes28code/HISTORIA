"""Materiales y mallas propias de la naturaleza viva (World Alive), todo escrito por codigo, sin assets externos:

- MPC_Naturaleza: viento, noche, lluvia, suelo mojado y sitio del jugador (lo mueve AClimaMundo);
- M_PlantaViva: plantas pequenas que se mecen con el viento, se apartan al pasar y se mojan;
- lo que flota o cae alrededor de la camara: lluvia, nieve, hojas, petalos, polen, ceniza y polvo;
- insectos (mariposas, libelulas, abejas, luciernagas), cielo de noche con estrellas, rayos y huellas.

Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/naturaleza_materiales.py
"""

import math
import os
import random
import sys

import unreal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402
from naturaleza_comun import COLECCION, MP, Grafo, activo, instancia, malla  # noqa: E402

EAL = unreal.EditorAssetLibrary
SM = unreal.MaterialShadingModel
BM = unreal.BlendMode
CAJA = (4400.0, 4400.0, 2000.0)


def coleccion():
    c = activo(COLECCION, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    tengo = {str(p.get_editor_property("parameter_name")) for p in c.get_editor_property("scalar_parameters")}
    if tengo:
        return c                                                      # rehacerla cambiaria los identificadores
    esc, vec = [], []
    for n, v in (("Viento", 0.25), ("Noche", 0.0), ("Mojado", 0.0), ("Lluvia", 0.0), ("Cubierto", 0.0)):
        p = unreal.CollectionScalarParameter()
        p.set_editor_property("parameter_name", n)
        p.set_editor_property("default_value", v)
        esc.append(p)
    for n, v in (("Jugador", (0, 0, -1e6, 0)), ("VientoDir", (0.82, 0.57, 0, 0))):
        p = unreal.CollectionVectorParameter()
        p.set_editor_property("parameter_name", n)
        p.set_editor_property("default_value", unreal.LinearColor(*v))
        vec.append(p)
    c.set_editor_property("scalar_parameters", esc)
    c.set_editor_property("vector_parameters", vec)
    EAL.save_loaded_asset(c, only_if_is_dirty=False)
    return c


def planta(nombre, recorte_lineal):
    """Recorte en una textura aparte: en color (Poly Haven, se pasa a sRGB) o lineal (Megascans, su _O tal cual)."""
    g = Grafo(nombre).pon(blend_mode=BM.BLEND_MASKED, shading_model=SM.MSM_TWO_SIDED_FOLIAGE, two_sided=True,
                                  opacity_mask_clip_value=0.35)
    t = g.textura("Color", "/Engine/EngineResources/DefaultTexture")
    corte = (g.textura("Recorte", "/Engine/EngineResources/WhiteSquareTexture" if not recorte_lineal else "/Engine/EngineMaterials/BaseFlattenLinearColor",
                       recorte_lineal), "R")
    azar, moj = g.e("PerInstanceRandom"), g.mundo("Mojado")
    c = g.codigo("""
float3 c = lerp(dot(C, float3(0.3, 0.59, 0.11)).xxx, C, VIVO) * T;
c *= 0.85 + 0.3 * A;                                        // cada planta, un poco distinta
c = lerp(c, c * float3(1.12, 1.0, 0.75), frac(A * 7.3) * 0.5);
return saturate(c * lerp(1.0, 0.72, M));
""", 3, C=(t, "RGB"), T=g.color("Tinte", (1, 1, 1)), VIVO=g.num("Viveza", 1.0), A=azar, M=moj)
    g.a(c, MP.MP_BASE_COLOR)
    g.a(g.codigo("return C * K;", 3, C=c, K=g.num("LuzAtraves", 0.45)), MP.MP_SUBSURFACE_COLOR)
    g.a(g.codigo("return A * lerp(1.0, 2.2, saturate(D / 4000.0));", 1, A=corte, D=g.e("PixelDepth")), MP.MP_OPACITY_MASK)
    g.a(g.codigo("return lerp(R, 0.35, M * 0.8);", 1, R=g.num("Rugosidad", 0.75), M=moj), MP.MP_ROUGHNESS)
    g.a(g.e("Constant", r=0.25), MP.MP_SPECULAR)
    pos = g.e("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    rel = g.e("Subtract")
    unreal.MaterialEditingLibrary.connect_material_expressions(pos, "", rel, "A")
    unreal.MaterialEditingLibrary.connect_material_expressions(g.tres(g.mundo("Jugador")), "", rel, "B")
    g.a(g.codigo("""
float h = saturate(L.z / ALTO);
float k = h * h;
// Rachas que recorren el campo en la direccion del viento, mas el temblor propio de cada planta
float fase = dot(P.xy, D.xy) * 0.0035;
float racha = 0.5 + 0.5 * sin(T * 1.1 - fase) * sin(T * 0.37 - fase * 0.41 + 1.7);
float temblor = sin(T * (2.6 + 2.0 * A) + A * 6.28 + L.x * 0.05);
float v = V * (0.35 + racha);
float3 o = float3(D.xy, 0.0) * k * F * ALTO * (0.28 * v + 0.07 * (0.3 + v) * temblor);
o.xy += float2(-D.y, D.x) * k * F * ALTO * 0.05 * (0.3 + v) * sin(T * 3.1 + A * 9.0);
// Se apartan del jugador
float d = length(R.xy);
float cerca = saturate(1.0 - d / 75.0) * saturate(1.0 - abs(R.z - 40.0) / 160.0);
o.xy += R.xy / max(d, 1.0) * cerca * cerca * k * min(ALTO, 70.0) * 0.8;
o.z -= length(o.xy) * 0.35 * h;
return o;
""", 3, L=g.e("PreSkinnedPosition"), P=pos, R=rel, T=g.e("Time"), A=azar, D=g.mundo("VientoDir"), V=g.mundo("Viento"),
                 ALTO=g.num("Alto", 40.0), F=g.num("Flexible", 1.0)), MP.MP_WORLD_POSITION_OFFSET)
    return g.fin()


# Motas alrededor de la camara: cada cuadradito vive en una caja que se repite (4400 x 4400 x 2000 cm por "Caja")
MOVER = """
float3 caja = float3(%.1f, %.1f, %.1f) * K;
float2 q = UV - 0.5;
float3 c = (L - float3(q * 2.0, 0.0)) * K;
float3 s = float3(S.x, S.y, frac(S.x * 91.7 + S.y * 47.3));
float3 v = V + VA * (s - 0.5);
float3 p = c + v * T;
p.xy += ONDA * float2(sin(T * (0.7 + s.y) + s.x * 6.28), cos(T * (0.6 + s.z) + s.y * 6.28));
p.z += ONDA * 0.3 * sin(T * (0.9 + s.x) + s.z * 6.28);
float3 rel = p - fmod(C, caja);
rel = (frac(rel / caja + 0.5) - 0.5) * caja;
float borde = saturate((caja.x * 0.5 - length(rel.xy)) / (caja.x * 0.12)) * saturate((length(rel) - 50.0) / 80.0);
float tam = TAM * (0.6 + 0.8 * s.y) * borde * step(s.z, CANT) * step(2.0, C.z + rel.z);
""" % CAJA


def entradas_aire(g):
    cam = g.e("CameraPositionWS")
    pos = g.e("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    cp = g.e("Subtract")
    unreal.MaterialEditingLibrary.connect_material_expressions(cam, "", cp, "A")
    unreal.MaterialEditingLibrary.connect_material_expressions(pos, "", cp, "B")
    return dict(UV=g.e("TextureCoordinate"), S=g.e("TextureCoordinate", coordinate_index=1), L=g.e("PreSkinnedPosition"), T=g.e("Time"), C=cam, CP=cp,
                K=g.num("Caja", 1.0), V=g.color("Velocidad", (60, 35, -70)), VA=g.color("VelocidadAzar", (50, 50, 40)), ONDA=g.num("Onda", 45.0),
                TAM=g.num("Tam", 6.0), CANT=g.num("Cantidad", 1.0))


def aire_solido():
    """Hojas, petalos, copos, ceniza y polen: trocitos recortados con luz normal."""
    g = Grafo("M_Aire").pon(blend_mode=BM.BLEND_MASKED, shading_model=SM.MSM_TWO_SIDED_FOLIAGE, two_sided=True, opacity_mask_clip_value=0.5)
    ent = entradas_aire(g)
    uv, s = ent["UV"], ent["S"]
    col = g.codigo("return lerp(A, B, S.x) * (0.75 + 0.5 * S.y);", 3, A=g.color("Color", (1, 1, 1)), B=g.color("Color2", (1, 1, 1)), S=s)
    g.a(col, MP.MP_BASE_COLOR)
    g.a(g.codigo("return C * 0.6;", 3, C=col), MP.MP_SUBSURFACE_COLOR)
    g.a(g.codigo("return C * E * (1.0 - 0.97 * N);", 3, C=col, E=g.num("Brillo", 0.0), N=g.mundo("Noche")), MP.MP_EMISSIVE_COLOR)
    g.a(g.codigo("""
float2 p = UV * 2.0 - 1.0;
float redondo = 1.0 - length(p);
float ancho = 0.52 * sin(3.1416 * saturate(UV.y)) * (1.15 - 0.45 * UV.y);      // hoja: ancha abajo y con punta
float hoja = ancho - abs(p.x) + 0.0;
return lerp(redondo, hoja, H) * 4.0 + 0.5;
""", 1, UV=uv, H=g.num("Hoja", 0.0)), MP.MP_OPACITY_MASK)
    g.a(g.e("Constant", r=0.8), MP.MP_ROUGHNESS)
    g.a(g.codigo(MOVER + """
float a = T * (1.2 + 2.0 * s.x) * GIRO + s.z * 6.28, b = T * (0.9 + 1.6 * s.y) * GIRO + s.x * 6.28;
float3 e1 = float3(cos(a), sin(a) * cos(b), sin(a) * sin(b));
float3 e2 = float3(-sin(a), cos(a) * cos(b), cos(a) * sin(b));
return CP + rel + (e1 * q.x + e2 * q.y) * tam;
""", 3, GIRO=g.num("Giro", 1.0), **ent), MP.MP_WORLD_POSITION_OFFSET)
    return g.fin(False)


def aire_suave():
    """Gotas de lluvia (rayas finas) y bocanadas de polvo: transparentes."""
    g = Grafo("M_AireSuave").pon(blend_mode=BM.BLEND_TRANSLUCENT, shading_model=SM.MSM_UNLIT, two_sided=True)
    ent = entradas_aire(g)
    g.a(g.codigo("return C * lerp(1.0, 0.035, N) * lerp(1.0, 0.45, K);", 3, C=g.color("Color", (0.6, 0.68, 0.78)), N=g.mundo("Noche"),
                 K=g.mundo("Cubierto")), MP.MP_EMISSIVE_COLOR)
    g.a(g.codigo("""
float2 p = UV * 2.0 - 1.0;
float raya = (1.0 - p.x * p.x) * (1.0 - p.y * p.y);
float nube = pow(saturate(1.0 - length(p)), 1.5);
return lerp(nube, raya, R) * O * saturate(D / 150.0);
""", 1, UV=ent["UV"], R=g.num("Raya", 1.0), O=g.num("Opacidad", 0.28), D=g.e("PixelDepth")), MP.MP_OPACITY)
    g.a(g.codigo(MOVER + """
float3 largo = normalize(v);
float3 ojo = normalize(rel);
float3 lado = normalize(cross(largo, ojo) + 1e-4);
float3 arriba = normalize(cross(ojo, lado));
float3 raya = lado * q.x * tam + largo * q.y * tam * LARGO;
float3 bola = (lado * q.x + arriba * q.y) * tam;
return CP + rel + lerp(bola, raya, RAYA);
""", 3, LARGO=g.num("Largo", 60.0), RAYA=g.num("Raya", 1.0), **ent), MP.MP_WORLD_POSITION_OFFSET)
    return g.fin(False)


def mallas_aire(mat, mat2):
    azar = random.Random(7)
    for nombre, cuantas, m in (("SM_Motas", 2600, mat), ("SM_Gotas", 5200, mat2)):
        v, uv, uv1, tri = [], [], [], []
        for i in range(cuantas):
            c = [azar.uniform(-0.5, 0.5) * x for x in CAJA]
            s = (azar.random(), azar.random())
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                v.append((c[0] + (a - 0.5) * 2, c[1] + (b - 0.5) * 2, c[2]))
                uv.append((a, b))
                uv1.append(s)
            tri += [(4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3)]
        malla(nombre, v, uv, tri, m, uv1)


def aire():
    m, s = aire_solido(), aire_suave()
    mallas_aire(m, s)
    instancia("MI_Aire_Nieve", m, dict(Tam=2.6, Onda=40, Giro=0.4, Hoja=0, Caja=0.75, Brillo=0.05),
              dict(Color=(0.9, 0.93, 1), Color2=(0.85, 0.9, 1), Velocidad=(90, 50, -150), VelocidadAzar=(70, 70, 80)))
    instancia("MI_Aire_Hojas", m, dict(Tam=8, Onda=60, Giro=1.3, Hoja=1),
              dict(Color=(0.17, 0.20, 0.035), Color2=(0.42, 0.19, 0.03), Velocidad=(95, 60, -75), VelocidadAzar=(70, 70, 60)))
    instancia("MI_Aire_Petalos", m, dict(Tam=5, Onda=55, Giro=1.1, Hoja=1),
              dict(Color=(0.85, 0.42, 0.52), Color2=(0.9, 0.62, 0.68), Velocidad=(70, 45, -60), VelocidadAzar=(60, 60, 45)))
    instancia("MI_Aire_Polen", m, dict(Tam=0.9, Onda=35, Giro=0.2, Hoja=0, Caja=0.45, Brillo=0.5),
              dict(Color=(0.95, 0.86, 0.55), Color2=(0.95, 0.93, 0.8), Velocidad=(10, 6, -2), VelocidadAzar=(16, 16, 10)))
    instancia("MI_Aire_Ceniza", m, dict(Tam=3, Onda=45, Giro=0.8, Hoja=0.6, Caja=0.85),
              dict(Color=(0.09, 0.085, 0.085), Color2=(0.26, 0.25, 0.25), Velocidad=(40, 25, -45), VelocidadAzar=(50, 50, 40)))
    instancia("MI_Aire_Lluvia", s, dict(Tam=0.75, Onda=0, Largo=85, Raya=1, Opacidad=0.30, Caja=0.6),
              dict(Color=(0.62, 0.69, 0.78), Velocidad=(180, 110, -1500), VelocidadAzar=(40, 40, 260)))
    instancia("MI_Aire_Polvo", s, dict(Tam=420, Onda=30, Largo=1, Raya=0, Opacidad=0.055, Caja=1.0),
              dict(Color=(0.62, 0.45, 0.28), Velocidad=(620, 400, 5), VelocidadAzar=(200, 200, 30)))


def insectos():
    """Alas que baten y un vuelo en vueltas alrededor de su sitio. Las luciernagas solo brillan de noche."""
    g = Grafo("M_Insecto").pon(blend_mode=BM.BLEND_MASKED, shading_model=SM.MSM_TWO_SIDED_FOLIAGE, two_sided=True, opacity_mask_clip_value=0.5)
    uv, uv1, azar, t, noche, lluvia = (g.e("TextureCoordinate"), g.e("TextureCoordinate", coordinate_index=1), g.e("PerInstanceRandom"),
                                       g.e("Time"), g.mundo("Noche"), g.mundo("Lluvia"))
    nocturno = g.num("Nocturno", 0.0)
    col = g.codigo("""
float3 c = A < 0.34 ? C1 : (A < 0.67 ? C2 : C3);
float borde = smoothstep(0.62, 0.9, length(UV - float2(0.0, 0.5)));
float punto = smoothstep(0.1, 0.07, length(UV - float2(0.72, 0.62)));
c = lerp(c, float3(0.02, 0.015, 0.01), max(borde, punto) * DIBUJO);
return P.x > 0.5 ? c : OSCURO;
""", 3, A=azar, UV=uv, P=uv1, C1=g.color("Color", (0.9, 0.38, 0.03)), C2=g.color("Color2", (0.75, 0.75, 0.7)), C3=g.color("Color3", (0.12, 0.28, 0.75)),
                  DIBUJO=g.num("Dibujo", 1.0), OSCURO=g.color("Cuerpo", (0.02, 0.016, 0.012)))
    g.a(col, MP.MP_BASE_COLOR)
    g.a(g.codigo("return C * 0.6;", 3, C=col), MP.MP_SUBSURFACE_COLOR)
    g.a(g.codigo("""
float pulso = pow(saturate(0.5 + 0.5 * sin(T * (1.3 + A) + A * 40.0)), 4.0);
return E * pulso * N * NOC;
""", 3, T=t, A=azar, N=noche, NOC=nocturno, E=g.color("Luz", (9.0, 14.0, 1.2))), MP.MP_EMISSIVE_COLOR)
    # Ala redondeada; el cuerpo, entero
    g.a(g.codigo("float2 p = (UV - float2(0.42, 0.5)) / float2(0.58, 0.48); return P.x > 0.5 ? (1.0 - dot(p, p)) * 3.0 + 0.5 : 1.0;", 1, UV=uv, P=uv1),
        MP.MP_OPACITY_MASK)
    g.a(g.e("Constant", r=0.6), MP.MP_ROUGHNESS)
    g.a(g.local_a_mundo(g.codigo("""
float w = VEL * (0.7 + 0.6 * A), f = A * 6.283;
// Camino: vueltas irregulares; las libelulas, a tirones (PAUSA)
float tt = T * w + PAUSA * sin(T * w * 1.7 + f) ;
float3 c = float3(sin(tt + f) + 0.5 * sin(tt * 2.3 + f * 3.0), cos(tt * 0.9 + f * 2.0) + 0.5 * cos(tt * 1.9 + f), 0.0) * RADIO;
float3 d = float3(cos(tt + f) + 1.15 * cos(tt * 2.3 + f * 3.0), -0.9 * sin(tt * 0.9 + f * 2.0) - 0.95 * sin(tt * 1.9 + f), 0.0);
c.z = RADIO * (0.30 * sin(tt * 1.3 + f * 5.0) + 0.10 * sin(T * 7.0 + f));
float2 h = normalize(d.xy + 1e-3);
// Ala: gira alrededor del cuerpo
float lado = P.y > 0.5 ? 1.0 : -1.0;
float ang = P.x > 0.5 ? (0.45 + 0.95 * sin(T * BATIR + f * 9.0)) : 0.0;
float3 q = L;
if (P.x > 0.5) { float r = abs(L.y); q.y = lado * r * cos(ang); q.z = L.z + r * sin(ang); }
q = float3(q.x * h.x - q.y * h.y, q.x * h.y + q.y * h.x, q.z);
float activo = lerp(1.0 - N, N, NOC) > 0.4 && AGUA < 0.12 ? 1.0 : 0.0;
return c + q * activo - L;
""", 3, L=g.e("PreSkinnedPosition"), P=uv1, A=azar, T=t, N=noche, NOC=nocturno, AGUA=lluvia, VEL=g.num("VelVuelo", 0.8), RADIO=g.num("Radio", 120.0),
                             BATIR=g.num("Batir", 18.0), PAUSA=g.num("Pausa", 0.0))), MP.MP_WORLD_POSITION_OFFSET)
    m = g.fin()
    def bicho(nombre, mi, ala, cuerpo):
        """ala = [(largo hacia el lado, ancho, adelante)], cuerpo = (largo, grosor)"""
        v, uv0, uv1_, tri = [], [], [], []
        def quad(ps, us, p):
            n = len(v)
            v.extend(ps); uv0.extend(us); uv1_.extend([p] * 4)
            tri.extend([(n, n + 1, n + 2), (n, n + 2, n + 3)])
        for largo, ancho, adelante in ala:
            for lado in (0, 1):
                y = largo if lado else -largo
                quad([(adelante - ancho / 2, 0, 0), (adelante - ancho / 2, y, 0), (adelante + ancho / 2, y, 0), (adelante + ancho / 2, 0, 0)],
                     [(0, 0), (1, 0), (1, 1), (0, 1)], (1, lado))
        l, g_ = cuerpo
        quad([(-l, -g_, 0), (-l, g_, 0), (l * 0.5, g_, 0), (l * 0.5, -g_, 0)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0))
        quad([(-l, 0, -g_), (-l, 0, g_), (l * 0.5, 0, g_), (l * 0.5, 0, -g_)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0, 0))
        malla(nombre, v, uv0, tri, mi, uv1_)
    bicho("SM_Mariposa", instancia("MI_Mariposa", m), [(4.2, 4.6, 1.6), (3.2, 3.6, -1.8)], (2.6, 0.22))
    bicho("SM_Libelula", instancia("MI_Libelula", m, dict(Batir=70, VelVuelo=0.9, Radio=170, Pausa=0.9, Dibujo=0),
                                   dict(Color=(0.35, 0.45, 0.5), Color2=(0.3, 0.45, 0.4), Color3=(0.4, 0.42, 0.5), Cuerpo=(0.02, 0.22, 0.33))),
          [(4.6, 1.2, 0.8), (4.3, 1.4, -0.7)], (5.0, 0.28))
    bicho("SM_Abeja", instancia("MI_Abeja", m, dict(Batir=90, VelVuelo=1.7, Radio=55, Pausa=0.5, Dibujo=0),
                                dict(Color=(0.4, 0.4, 0.4), Color2=(0.4, 0.4, 0.4), Color3=(0.4, 0.4, 0.4), Cuerpo=(0.28, 0.14, 0.01))),
          [(1.1, 0.7, 0.2)], (0.9, 0.4))
    bicho("SM_Luciernaga", instancia("MI_Luciernaga", m, dict(Batir=40, VelVuelo=0.45, Radio=130, Nocturno=1, Dibujo=0)), [], (1.1, 0.55))


def cielo_noche():
    """Cupula que sustituye al fondo del cielo cuando oscurece: el mismo cielo del motor mas estrellas. Las nubes van por delante."""
    g = Grafo("M_CieloNoche").pon(blend_mode=BM.BLEND_OPAQUE, shading_model=SM.MSM_UNLIT, two_sided=True, is_sky=True)
    # Hacia donde mira cada pixel, visto desde la cupula (que gira con la hora)
    vista = direccion_vista(g)
    local = g.e("Transform", transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD,
                transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    unreal.MaterialEditingLibrary.connect_material_expressions(vista, "", local, "")
    g.a(g.codigo("""
float3 n = normalize(L);
float3 luz = 0.0;
float3 a = abs(n);                                           // cara de un cubo: celdas casi iguales por todo el cielo
float2 uv = a.x > a.y && a.x > a.z ? n.yz / a.x : (a.y > a.z ? n.xz / a.y : n.xy / a.z);
float cara = a.x > a.y && a.x > a.z ? sign(n.x) : (a.y > a.z ? 2.0 + sign(n.y) * 0.5 : 4.0 + sign(n.z) * 0.5);
for (int i = 0; i < 2; i++)
{
    float k = i == 0 ? 42.0 : 95.0;
    float2 c = floor(uv * k), f = frac(uv * k);
    float3 r = frac(sin(dot(float3(c, cara + i * 7.0), float3(127.1, 311.7, 74.7)) * float3(1.0, 1.37, 1.91)) * 43758.5453);
    float d = length(f - (0.2 + 0.6 * r.xy));
    float brillo = pow(r.z, i == 0 ? 7.0 : 5.0) * (i == 0 ? 1.0 : 0.35);
    float parpadeo = 0.8 + 0.2 * sin(T * (2.0 + 3.0 * r.x) + r.y * 30.0);
    luz += smoothstep(0.075, 0.0, d) * brillo * parpadeo * lerp(float3(1.0, 0.82, 0.65), float3(0.7, 0.83, 1.0), r.x);
}
// Via Lactea: una banda suave y rota
float banda = exp(-pow(dot(n, normalize(float3(0.5, 0.3, 0.81))) * 4.2, 2.0));
float g1 = sin(n.x * 9.0 + 2.0 * sin(n.y * 7.0)) * sin(n.y * 11.0 + 2.0 * sin(n.z * 8.0)) * 0.5 + 0.5;
luz += banda * (0.25 + 0.75 * g1) * float3(0.010, 0.012, 0.019);
return S + D + luz * ESTRELLAS * N * N * saturate(W.z * 6.0);
""", 3, L=local, T=g.e("Time"), S=g.e("SkyAtmosphereViewLuminance"), D=g.e("SkyAtmosphereLightDiskLuminance"), N=g.mundo("Noche"),
                 ESTRELLAS=g.num("Estrellas", 0.5), W=vista), MP.MP_EMISSIVE_COLOR)
    m = g.fin(False)
    # Esfera por dentro
    R, A, H = 1.5e7, 48, 24
    v = [(R * math.sin(math.pi * j / H) * math.cos(2 * math.pi * i / A), R * math.sin(math.pi * j / H) * math.sin(2 * math.pi * i / A),
          R * math.cos(math.pi * j / H)) for j in range(H + 1) for i in range(A + 1)]
    tri = []
    for j in range(H):
        for i in range(A):
            p = j * (A + 1) + i
            tri += [(p, p + A + 1, p + 1), (p + 1, p + A + 1, p + A + 2)]
    malla("SM_Boveda", v, [(0, 0)] * len(v), tri, m)


def direccion_vista(g):
    """Direccion de la camara al pixel."""
    n = g.e("CameraVectorWS")
    return g.codigo("return -V;", 3, V=n)


def rayo():
    g = Grafo("M_Rayo").pon(blend_mode=BM.BLEND_ADDITIVE, shading_model=SM.MSM_UNLIT, two_sided=True)
    g.a(g.codigo("float x = abs(UV.x * 2.0 - 1.0); return (exp(-x * x * 60.0) * 60.0 + exp(-x * 5.0) * 2.5) * float3(0.72, 0.8, 1.0) * (1.0 - x);", 3,
                 UV=g.e("TextureCoordinate")), MP.MP_EMISSIVE_COLOR)
    m = g.fin(False)
    azar = random.Random(21)
    v, uv, tri = [], [], []

    def rama(x, z, hasta, ancho, desvio, nivel):
        antes = None
        while z > hasta:
            n = len(v)
            v.extend([(x - ancho, 0, z), (x + ancho, 0, z)])
            uv.extend([(0, 0), (1, 0)])
            if antes is not None:
                tri.extend([(antes, antes + 1, n + 1), (antes, n + 1, n)])
            antes = n
            paso = azar.uniform(3500, 9000)
            if nivel < 2 and azar.random() < 0.28:
                rama(x, z, max(hasta, z - azar.uniform(30000, 70000)), ancho * 0.45, azar.choice((-1, 1)) * azar.uniform(3500, 7500), nivel + 1)
            x += azar.uniform(-1, 1) * 5500 + desvio
            z -= paso
    rama(0, 190000, -20000, 2600, 0, 0)
    malla("SM_Rayo", v, uv, tri, m)


def huella():
    g = Grafo("M_Huella").pon(material_domain=unreal.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=BM.BLEND_TRANSLUCENT)
    uv = g.e("TextureCoordinate")
    forma = """
float2 p = UV * 2.0 - 1.0; p.y = -p.y;
float planta = 1.0 - length((p - float2(0.0, 0.30)) / float2(0.72, 0.60));
float talon = 1.0 - length((p - float2(0.0, -0.62)) / float2(0.52, 0.34));
float m = saturate(max(planta, talon) * 4.0);
"""
    g.a(g.codigo("return float3(0.16, 0.15, 0.15);", 3, UV=uv), MP.MP_BASE_COLOR)
    g.a(g.codigo(forma + "return m * 0.42;", 1, UV=uv), MP.MP_OPACITY)
    g.a(g.e("Constant", r=0.95), MP.MP_ROUGHNESS)
    g.fin(False)


def pelaje():
    """Animales con otro color que el del pack: la textura original en gris, tenida."""
    g = Grafo("M_Pelaje").pon(used_with_skeletal_mesh=True)
    t = g.textura("Color", "/Engine/EngineResources/DefaultTexture")
    g.a(g.codigo("""
float l = dot(C, float3(0.3, 0.59, 0.11));
return lerp(T * (0.65 + 0.35 * saturate(l * 4.0)), C, K);
""", 3, C=(t, "RGB"), T=g.color("Tinte", (0.5, 0.5, 0.5)), K=g.num("Conserva", 0.0)), MP.MP_BASE_COLOR)
    g.a(g.codigo("return lerp(0.85, 0.45, M);", 1, M=g.mundo("Mojado")), MP.MP_ROUGHNESS)
    g.fin(False)


coleccion()
planta("M_PlantaViva", False)
planta("M_PlantaVivaA", True)
pelaje()
aire()
insectos()
cielo_noche()
rayo()
huella()
hc.terminar()
