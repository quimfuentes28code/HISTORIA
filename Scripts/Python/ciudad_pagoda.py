"""Construye la Ciudad de la pagoda (E1) en el Gran Continente: un pueblo dentro de un bosque de cerezos gigantes.

El plano (que va en cada sitio) lo calcula Tools/ciudad_pagoda_plano.py y las mallas, Scripts/Python/pagoda_edificios.py.
El relieve es de Tools/pagoda_terreno.py y las losas y caminos van pintados en el terreno (material_terreno.py).
Aqui se colocan las copias (actores CiudadSector), el rio, el estanque (se puede nadar), sus peces (RioVivo) y los petalos que caen.
Tools/PrepararCiudades.ps1 lo hace todo en orden. Se puede repetir: borra antes los actores con la etiqueta CiudadPagoda.
Nada de esto va en Git: cada PC construye el pueblo y sale igual.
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

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
CARPETA = "/Game/Ciudades/Pagoda"
PACK = "/Game/Asian_Village"
DATOS = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado", "ciudades")
ETIQUETA = "CiudadPagoda"
OUTLINER = "GranContinente/Ciudades/Pagoda"
SECTOR = 350.0      # m
MEDIO_RIO = 6.5     # media anchura de la superficie del rio (m); las orillas del terreno la recortan
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty

# Objetos pequenos: hasta donde se ven (m, 0 = siempre), si chocan y si dan sombra
ADORNOS = {"SM_flag": (350, False, True), "Puesto": (700, True, True), "SM_wooden_fence": (350, True, True),
           "SM_bench": (200, True, False), "SM_box": (200, True, False), "SM_bamboo_box": (200, True, False),
           "SM_flower_box": (200, True, False), "SM_bush": (260, False, False), "SM_tree_bush": (320, False, False),
           "Farol": (450, True, True), "ROCA": (500, True, True), "Sombrilla": (260, True, True), "Barriles": (220, True, True), "Tinajas": (130, True, False),
           "Lena": (220, True, True), "Carro": (260, True, True), "Pozo": (400, True, True), "Colada": (260, False, True), "Carpas": (600, False, True),
           "Bandera": (320, False, True), "Guirnalda": (420, True, True), "Jizo": (160, True, True), "Pila": (160, True, True), "Tiestos": (150, True, False),
           "Cestas": (130, True, False), "Tablon": (300, True, True), "Barca": (500, True, True), "Fardos": (180, True, True), "Cubos": (200, True, True),
           "Deseos": (250, True, True), "Aperos": (130, False, False), "Nenufar": (260, False, False)}
# Lo que mueve el viento
VIENTO = ("Cerezo", "Colada", "Carpas", "Bandera")


def preparar_pack(mallas):
    """Adornos del pack con Nanite y materiales listos para copias."""
    vistos = set()
    for m in mallas:
        ns = m.get_editor_property("nanite_settings")
        if not ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", True)
            if "bush" in m.get_name():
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


def material_agua(nombre, rio):
    """Agua propia (Single Layer Water), como la de la poza de la cascada. La del rio corre."""
    ruta = "%s/%s" % (CARPETA, nombre)
    # Siempre desde cero: delete_all_material_expressions deja el nodo del agua y, con dos, no compila (sale gris)
    if EAL.does_asset_exist(ruta) and not EAL.delete_asset(ruta):
        raise RuntimeError("No se pudo borrar %s para rehacerlo" % ruta)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(nombre, CARPETA, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)

    def e(clase, **props):
        n = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + clase), -600, 0)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def codigo(texto, salida, **entradas):
        ent = []
        for k in entradas:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", k)
            ent.append(ci)
        n = e("Custom", inputs=ent, output_type=getattr(unreal.CustomMaterialOutputType, "CMOT_FLOAT%d" % salida), code=texto)
        for k, v in entradas.items():
            if not MEL.connect_material_expressions(v, "", n, k):
                raise RuntimeError("%s: no se pudo conectar %s" % (nombre, k))
        return n
    pos, t, prof, uv = e("WorldPosition"), e("Time"), e("PixelDepth"), e("TextureCoordinate")
    sal = e("SingleLayerWaterMaterialOutput")
    for pin, col in (("ScatteringCoefficients", (0.00010, 0.00022, 0.00030)), ("AbsorptionCoefficients", (0.0050, 0.0017, 0.0012))):
        MEL.connect_material_expressions(e("Constant3Vector", constant=unreal.LinearColor(col[0], col[1], col[2], 1)), "", sal, pin)
    MEL.connect_material_property(e("Constant3Vector", constant=unreal.LinearColor(0.75, 0.8, 0.82, 1)), "", MP.MP_BASE_COLOR)
    MEL.connect_material_property(e("Constant", r=0.255), "", MP.MP_SPECULAR)
    MEL.connect_material_property(e("Constant", r=0.07), "", MP.MP_ROUGHNESS)
    if rio:
        # uv: x = metros a lo ancho, y = metros rio abajo
        ondas = "float2 p = float2(UV.x * 1.6, UV.y * 0.9 - T * 1.5); float amp = 0.045; float f = 1.5;"
    else:
        ondas = "float2 p = fmod(P.xy, 100000.0) / 100.0; float amp = 0.022; float f = 0.9;"
    MEL.connect_material_property(e("Constant", r=0.0), "", MP.MP_OPACITY)
    n = codigo(ondas + """
float2 g = 0; float a = 1.0; float ang = 0.4;
for (int i = 0; i < 6; i++)
{
    float2 d = float2(cos(ang), sin(ang));
    g += d * cos(dot(p, d) * f + T * sqrt(9.8 * f) * 0.4 + 1.3 * sin(dot(p, d.yx) * f * 0.37 + i)) * a * amp;
    f *= 1.71; a *= 0.82; ang += 2.4;
}
g /= 1.0 + D / 5000.0;
return normalize(float3(-g, 1.0));
""", 3, P=pos, T=t, D=prof, UV=uv)
    MEL.connect_material_property(n, "", MP.MP_NORMAL)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    return m


def superficie(nombre, v, uv, tri, mat, lugar):
    """Malla de agua (metros respecto a 'lugar') y su actor, sin choque ni sombra."""
    dm = unreal.DynamicMesh()
    b = unreal.GeometryScriptSimpleMeshBuffers()
    b.set_editor_property("vertices", [unreal.Vector(p[0] * 100, p[1] * 100, p[2] * 100) for p in v])
    b.set_editor_property("uv0", [unreal.Vector2D(*p) for p in uv])
    b.set_editor_property("triangles", [unreal.IntVector(*t) for t in tri])
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, b, 0, False)
    unreal.GeometryScript_Normals.set_per_vertex_normals(dm)
    ruta = "%s/%s" % (CARPETA, nombre)
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    op.set_editor_property("enable_nanite", False)
    op.set_editor_property("enable_collision", False)
    r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op)
    sm = r[0] if isinstance(r, tuple) else r
    sm.set_material(0, mat)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    a = hc.crear_actor(sm, lugar, None, ETIQUETA, OUTLINER, nombre[3:])
    c = a.static_mesh_component
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("cast_shadow", False)
    a.set_editor_property("is_spatially_loaded", False)


def agua(d, cen):
    rio, es = d["rio"], d["estanque"]
    for n in ("SM_PagodaRio", "SM_PagodaEstanque"):            # usan los materiales que se van a rehacer
        if EAL.does_asset_exist("%s/%s" % (CARPETA, n)):
            EAL.delete_asset("%s/%s" % (CARPETA, n))
    v, uv, tri = [], [], []
    largo = 0.0
    for i, (x, y, z) in enumerate(rio):
        a, b = rio[max(i - 1, 0)], rio[min(i + 1, len(rio) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        n = math.hypot(tx, ty)
        tx, ty = tx / n, ty / n
        if i:
            largo += math.hypot(x - rio[i - 1][0], y - rio[i - 1][1])
        for k in (-1.0, -0.5, 0.0, 0.5, 1.0):
            w = k * MEDIO_RIO
            v.append((x - ty * w, y + tx * w, z))
            uv.append((w, largo))
        if i:
            f = 5 * i
            for k in range(4):
                tri += [(f - 5 + k, f - 4 + k, f + k), (f - 4 + k, f + 1 + k, f + k)]
    # Que mire hacia arriba (en Unreal, al reves que el producto vectorial)
    p, q, r = (v[j] for j in tri[0])
    if (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) > 0:
        tri = [(a, c, b) for a, b, c in tri]
    superficie("SM_PagodaRio", v, uv, tri, material_agua("M_PagodaRio", True), cen)
    N = 64
    borde = [(es["rx"] * 1.15 * math.cos(2 * math.pi * i / N), es["ry"] * 1.15 * math.sin(2 * math.pi * i / N)) for i in range(N)]
    lugar = unreal.Vector(cen.x + es["x"] * 100, cen.y + es["y"] * 100, es["nivel"] * 100)
    superficie("SM_PagodaEstanque", [(0, 0, 0)] + [(x, y, 0) for x, y in borde], [(0, 0)] + borde,
               [(0, (i + 1) % N + 1, i + 1) for i in range(N)], material_agua("M_PagodaEstanque", False), lugar)
    # Para nadar: un lago del plugin Water sin dibujo, como la poza de la cascada (agua_mapa.py explica por que sin material)
    a = hc.crear_actor(unreal.WaterBodyLake, lugar, None, ETIQUETA, OUTLINER, "Agua_estanque_pagoda")
    comp = a.get_water_body_component()
    comp.set_editor_property("affects_landscape", False)
    comp.set_editor_property("water_material", None)
    comp.set_editor_property("shape_dilation", 0.0)
    a.set_editor_property("is_spatially_loaded", False)
    sp = a.get_water_spline()
    sp.clear_spline_points(False)
    for x, y in borde[::2]:
        sp.add_spline_point(unreal.Vector(lugar.x + x * 100, lugar.y + y * 100, lugar.z), unreal.SplineCoordinateSpace.WORLD, False)
    for i in range(N // 2):
        sp.set_spline_point_type(i, unreal.SplinePointType.LINEAR, False)
    sp.set_closed_loop(True, False)
    sp.update_spline()
    comp.set_visibility(False)
    comp.set_hidden_in_game(True)
    comp.on_water_body_changed(True)
    for k in a.get_components_by_class(unreal.StaticMeshComponent):
        k.set_visibility(False)
        k.set_hidden_in_game(True)
    if comp.get_editor_property("water_material"):
        raise RuntimeError("El estanque sigue con material del plugin (levantaria el mar, ver agua_mapa.py)")


def buscar_pez(nombre):
    return next((EAL.load_asset(r) for r in EAL.list_assets("/Game/Arapaima_Gigas", True, False) if r.split(".")[-1] == nombre), None)


def material_pez(largo):
    """Colores de carpa koi sobre el pez del pack: manchas distintas en cada uno (las elige RioVivo.cpp)."""
    nombre = "M_PagodaKoi"
    ruta = "%s/%s" % (CARPETA, nombre)
    m = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        nombre, CARPETA, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("used_with_skeletal_mesh", True)

    def e(clase, **props):
        n = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + clase), -600, 0)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n
    S = unreal.MaterialSamplerType
    tex = {}
    for t, tipo in (("BaseColor", None), ("Normal", S.SAMPLERTYPE_NORMAL), ("ORM", None)):
        a = buscar_pez("T_Arapaima_" + t)
        if not a:
            raise RuntimeError("Falta T_Arapaima_" + t)
        if not tipo:
            tipo = S.SAMPLERTYPE_COLOR if a.get_editor_property("srgb") else (
                S.SAMPLERTYPE_MASKS if a.get_editor_property("compression_settings") == unreal.TextureCompressionSettings.TC_MASKS else S.SAMPLERTYPE_LINEAR_COLOR)
        tex[t] = e("TextureSample", texture=a, sampler_type=tipo)
    pos = e("VertexInterpolator")
    MEL.connect_material_expressions(e("PreSkinnedPosition"), "", pos, "")
    ent = []
    nodos = dict(C=(tex["BaseColor"], "RGB"), P=(pos, ""), S=(e("ScalarParameter", parameter_name="Semilla", default_value=3.0), ""),
                 K=(e("ScalarParameter", parameter_name="Tipo", default_value=0.0), ""), L=(e("ScalarParameter", parameter_name="Largo", default_value=largo), ""))
    for k in nodos:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", k)
        ent.append(ci)
    c = e("Custom", inputs=ent, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float3 q = P / L * 7.0 + S * float3(1.0, 0.37, 0.71);
float a = sin(q.x * 1.3 + 1.7 * sin(q.y * 1.1 + q.z * 0.9)) + sin(q.y * 1.9 + 1.3 * sin(q.x * 1.7 + S)) + 0.6 * sin(q.z * 2.9 + q.x * 2.3);
float3 r = q * 1.9 + 11.3;
float b = sin(r.x * 1.5 + 1.9 * sin(r.y * 1.2)) + sin(r.y * 1.6 + r.z + 1.2 * sin(r.x * 1.4 + S * 2.0));
float l = dot(C, float3(0.3, 0.59, 0.11));
float3 blanco = float3(0.82, 0.78, 0.70), rojo = float3(0.80, 0.13, 0.015), oro = float3(0.80, 0.42, 0.04), negro = float3(0.018, 0.017, 0.02);
float m1 = smoothstep(0.05, 0.22, a), m2 = smoothstep(0.75, 0.92, b);
float3 c = lerp(blanco, rojo, m1);
if (K > 0.5 && K < 1.5) { c = lerp(c, negro, m2); }
else if (K < 2.5 && K > 1.5) { c = lerp(rojo, float3(0.9, 0.30, 0.05), saturate(a * 0.4 + 0.4)); }
else if (K < 3.5 && K > 2.5) { c = lerp(oro, float3(0.85, 0.62, 0.25), saturate(b * 0.4 + 0.3)); }
else if (K > 3.5) { c = lerp(negro * 1.6, float3(0.10, 0.085, 0.06), saturate(a * 0.4 + 0.3)); }
// Escamas y ojos: el dibujo de la foto
return c * lerp(0.62, 1.15, saturate(l * 3.0)) * smoothstep(0.0, 0.012, l);
""")
    for k, (n, pin) in nodos.items():
        if not MEL.connect_material_expressions(n, pin, c, k):
            raise RuntimeError("Koi: no se pudo conectar %s" % k)
    MEL.connect_material_property(c, "", MP.MP_BASE_COLOR)
    MEL.connect_material_property(tex["Normal"], "RGB", MP.MP_NORMAL)
    MEL.connect_material_property(e("Constant", r=0.32), "", MP.MP_ROUGHNESS)
    MEL.connect_material_property(e("Constant", r=0.6), "", MP.MP_SPECULAR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    return m


def peces(d, cen):
    """Peces vivos en el rio y el estanque. Sin el pack (Tools/assets_fab.json) el rio queda vacio, sin mas."""
    malla, nadar, raiz = (buscar_pez(n) for n in ("SK_Arapaima", "A_Arapaima_Swim_Slow", "A_Arapaima_Swim_Root"))
    if not (malla and nadar):
        hc.informar("  AVISO: sin peces (falta el pack Arapaima, ver Tools/assets_fab.json)")
        return
    b = malla.get_bounds()
    ext, cm = b.box_extent, b.origin
    # Hacia donde mira el modelo: hacia donde avanza en la animacion que se desplaza
    giro = -90.0 if ext.y > ext.x else 0.0
    if raiz:
        hueso = unreal.AnimationLibrary.get_animation_track_names(raiz)[0]
        p0, p1 = (unreal.AnimationLibrary.get_bone_pose_for_time(raiz, hueso, t, False).translation for t in (0.0, raiz.get_play_length() * 0.95))
        av = p1 - p0
        hc.informar("Pez: %.0f x %.0f x %.0f cm, avanza hacia (%.0f, %.0f, %.0f)" % (ext.x * 2, ext.y * 2, ext.z * 2, av.x, av.y, av.z))
        if math.hypot(av.x, av.y) > 5.0:
            giro = -math.degrees(math.atan2(av.y, av.x))
    largo = 2 * max(ext.x, ext.y)
    mat = material_pez(largo)
    es = d["estanque"]
    a = hc.crear_actor(hc.clase_cpp("RioVivo"), unreal.Vector(cen.x, cen.y, 25000.0), None, ETIQUETA, OUTLINER, "Pagoda_Peces")
    k = 100.0 / largo
    # Algo mas alto y ancho que el del pack: mas parecido a una carpa
    for p, v in dict(recorrido=[unreal.Vector(cen.x + x * 100, cen.y + y * 100, z * 100) for x, y, z in d["rio"]],
                     estanque=unreal.Vector(cen.x + es["x"] * 100, cen.y + es["y"] * 100, es["nivel"] * 100),
                     radios_estanque=unreal.Vector2D(es["rx"] * 100, es["ry"] * 100), malla=malla, nadar=nadar, material=mat,
                     escala_un_metro=unreal.Vector(k, k * 1.25, k * 1.3) if ext.x > ext.y else unreal.Vector(k * 1.25, k, k * 1.3),
                     giro_malla=giro, centro_malla=cm, is_spatially_loaded=False).items():
        a.set_editor_property(p, v)
    hc.informar("Peces en %d tramos de rio y en el estanque" % len(d["rio"]))


def petalos(cen):
    sm = EAL.load_asset(CARPETA + "/SM_Pagoda_Petalos")
    # El material lleva los petalos alrededor de la camara: la caja de la malla tiene que cubrir todo el pueblo
    for p in ("positive_bounds_extension", "negative_bounds_extension"):
        sm.set_editor_property(p, unreal.Vector(150000.0, 150000.0, 60000.0))
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    a = hc.crear_actor(sm, unreal.Vector(cen.x, cen.y, 25400.0), None, ETIQUETA, OUTLINER, "Pagoda_Petalos")
    c = a.static_mesh_component
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("cast_shadow", False)
    c.set_editor_property("affect_distance_field_lighting", False)
    c.set_editor_property("affect_dynamic_indirect_lighting", False)
    a.set_editor_property("is_spatially_loaded", False)


def main():
    with open(os.path.join(DATOS, "pagoda.json"), encoding="utf-8") as f:
        d = json.load(f)
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    hc.borrar_por_etiqueta(ETIQUETA)
    tierra = next(a for a in hc.actores().get_all_level_actors() if type(a) is unreal.Landscape)
    esq = tierra.get_actor_location()
    cen = unreal.Vector(esq.x + d["centro_rel_cm"][0], esq.y + d["centro_rel_cm"][1], 0.0)
    # El terreno del mapa tiene que ser el mismo que el del plano
    dif = []
    for x, y, z in d["comprobar"]:
        ignorar = []
        for _ in range(20):
            g = hc.trazar_suelo(cen.x + x * 100, cen.y + y * 100, 90000.0, -20000.0, ignorar)
            if not g or isinstance(g[2], unreal.LandscapeProxy):
                break
            ignorar.append(g[2])
        if g:
            dif.append(abs(g[0].z / 100.0 - z))
    dif.sort()
    hc.informar("Diferencia entre el plano y el terreno: normal %.2f m, maxima %.2f m (%d puntos)" % (dif[len(dif) // 2], dif[-1], len(dif)))
    if dif[len(dif) // 2] > 0.3:
        raise RuntimeError("El terreno no es el del plano: copiar_alturas.py con {\"json\": \"pagoda_terreno.json\"}")

    indice = {r.split(".")[0].rsplit("/", 1)[1]: r.split(".")[0] for r in EAL.list_assets(PACK + "/meshes", True, False)}
    rocas = sorted((m for c in ("rock_moss_set_01", "rock_moss_set_02") for m in hc.mallas_en_carpeta("/Game/Assets/PolyHaven/" + c)
                    if not any(x in m.get_name() for x in ("_LOD1", "_LOD2", "_LOD3")) and m.get_name() != c), key=lambda m: m.get_name())
    mallas, sectores, ajuste = {}, {}, {}
    for nombre, lista in d["copias"].items():
        if nombre.startswith("ROCA"):
            m = rocas[int(nombre[4:]) * len(rocas) // 6]
            b = m.get_bounds()
            ajuste[nombre] = 75.0 / max(b.box_extent.x, b.box_extent.y, b.box_extent.z)      # cm: roca de metro y medio
        else:
            m = EAL.load_asset(indice[nombre]) if nombre.startswith("SM_") and nombre in indice else EAL.load_asset("%s/SM_Pagoda_%s" % (CARPETA, nombre))
        if not m:
            raise RuntimeError("Falta la malla %s" % nombre)
        mallas[nombre] = m
        for c in lista:
            sectores.setdefault((math.floor(c[0] / SECTOR), math.floor(c[1] / SECTOR)), {}).setdefault(nombre, []).append(c)
    preparar_pack([m for n, m in mallas.items() if n.startswith("SM_")])
    for n, m in mallas.items():
        if m.get_num_nanite_triangles() == 0:
            hc.informar("  AVISO: %s se dibuja sin Nanite" % n)
    clase = hc.clase_cpp("CiudadSector")
    copias = 0
    for (sx, sy), grupos in sorted(sectores.items()):
        act = hc.crear_actor(clase, unreal.Vector(cen.x + (sx + 0.5) * SECTOR * 100, cen.y + (sy + 0.5) * SECTOR * 100, 25000.0), None,
                             ETIQUETA, OUTLINER, "Pagoda_%d_%d" % (sx, sy))
        act.set_editor_property("is_spatially_loaded", False)
        for nombre, lista in sorted(grupos.items()):
            f = ajuste.get(nombre, 1.0)
            tr = [unreal.Transform(unreal.Vector(cen.x + c[0] * 100, cen.y + c[1] * 100, c[2] * 100),
                                   unreal.Rotator(roll=0.0, pitch=0.0, yaw=c[3]), unreal.Vector(c[4] * f, c[4] * f, c[4] * f)) for c in lista]
            ver, choca, sombra = next((v for k, v in ADORNOS.items() if nombre.startswith(k)), (0, True, True))
            act.anadir_copias(mallas[nombre], tr, ver * 100.0, choca, sombra, nombre.startswith(VIENTO))
        dentro = [unreal.Vector(cen.x + x * 100, cen.y + y * 100, z * 100) for x, y, z in d["luces"] if (math.floor(x / SECTOR), math.floor(y / SECTOR)) == (sx, sy)]
        act.anadir_luces(dentro, unreal.LinearColor(1.0, 0.62, 0.30, 1.0), 22.0, 650.0, 9000.0)
        copias += act.total_copias()
    hc.informar("Pueblo: %d copias en %d sectores" % (copias, len(sectores)))
    agua(d, cen)
    peces(d, cen)
    petalos(cen)

    # El lugar descubrible, en la plaza
    for a in hc.actores().get_all_level_actors():
        if a.get_actor_label() == "Lugar_E1":
            p = unreal.Vector(cen.x + 800, cen.y - 600, 25400.0 + 300.0)
            if (a.get_actor_location() - p).length() > 50.0:
                a.modify(True)
                a.set_actor_location(p, False, False)
                EAL.save_loaded_asset(a, only_if_is_dirty=False)
                hc.informar("Lugar_E1 movido a la plaza (archivo: %s)" % a.get_package().get_name())
    hc.guardar_todo()
    hc.informar("Centro del pueblo en el mundo: %.0f, %.0f" % (cen.x, cen.y))


try:
    main()
except Exception as e:  # noqa: BLE001
    import traceback
    hc.error("Fallo: %s\n%s" % (e, traceback.format_exc()))
hc.terminar()
