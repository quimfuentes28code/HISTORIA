"""Agua del Gran Continente con el plugin Water de Epic (oceano, lago central, oasis, pantano y poza).

Lee SourceAssets/GranContinente/generado/agua.json (lo crea Tools/agua_mapa.py) y en L_GranContinente:
  - (con {"alturas": true}) copia al landscape las alturas de la zona excavada (balsa y riachuelos del
    pantano y poza de la cascada), con la funcion C++ UHerramientasEditor::CopiarAlturasDesdePng;
    con {"solo_alturas": true} solo copia esas alturas y no toca el agua;
    con {"solo_poza": true} solo rehace la poza de la cascada;
    con {"solo_colores": true} solo cambia los materiales (colores) del agua;
    con {"solo_pantano": true} solo rehace la superficie propia del pantano (ver superficie_pantano);
  - crea una zona de agua (WaterZone) que cubre todo el mapa y un oceano a Z = 0 que la llena;
  - crea un lago del plugin por cada masa de agua interior, con su color (el pantano, mas verdoso y turbio);
  - sustituye la poza de la cascada por un lago del plugin;
  - borra el plano "Mar" y el cilindro "Poza_Cascada" que ponia gran_continente.py.
Se puede repetir: borra antes los actores con la etiqueta AguaMapa.

Argumentos (JSON, opcionales): {"alturas": true, "colores": {"pantano": {"Absorption": [r, g, b, a], ...}}}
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
ETIQUETA = "AguaMapa"
CARPETA = "GranContinente/Agua"
CARPETA_MAT = "/Game/GranContinente/Materiales/Agua"
GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
MAT_OCEANO = "/Water/Materials/WaterSurface/Water_Material_Ocean"
MAT_LAGO = "/Water/Materials/WaterSurface/Water_Material_Lake"
# La poza esta a +55 m y no puede mezclarse con el mar del plugin: lleva su propia superficie (ver poza()).
MAT_MALLA_PROPIA = "/Water/Materials/WaterSurface/Water_Material_CustomMesh"
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary

# Color de cada tipo de agua (parametros del material del plugin Water):
#   Absorption = hasta donde llega cada color (R, G, B) dentro del agua, en cm: el canal que llega mas lejos
#                es el color del agua; valores pequenos = agua turbia. El plugin trae (10, 150, 350, 8).
#   Scattering = cuanta luz de cada color devuelve el agua: mas alto = mas opaca y de ese color.
COLORES = {
    "mar":     dict(padre=MAT_OCEANO, Absorption=(8, 130, 330, 8), Scattering=(1.0, 1.0, 1.0, 0.5)),
    "lago":    dict(padre=MAT_LAGO, Absorption=(12, 170, 300, 8), Scattering=(0.9, 1.0, 1.1, 0.5)),
    "oasis":   dict(padre=MAT_LAGO, Absorption=(14, 260, 300, 8), Scattering=(0.8, 1.3, 1.3, 0.5)),
    # Pantano: agua estancada, oscura, verde oliva y marron, nada transparente (2026-12-05: antes se veia
    # azul como las demas). El rojo y el verde llegan algo mas lejos que el azul -> tono marron verdoso.
    # Ademas mas quieta: menos ondas pequenas en la superficie (escalares que contengan esas palabras).
    # (2026-12-05) Con el material de lago no se veia: en UE 5.8 el oceano (que llena todo a Z = 0) se dibuja
    # encima de los lagos a nivel del mar. El pantano lleva su propia superficie (como la poza): material de mallas propias.
    "pantano": dict(padre=MAT_MALLA_PROPIA, Absorption=(5, 6, 1.2, 1), Scattering=(0.16, 0.15, 0.05, 0.5),
                    escalares={"normal strength": 0.35, "foam opacity": 0.0, "foam boost": 0.0}),
}
PRIORIDAD = {"mar": 0, "lago": 10, "oasis": 10, "pantano": 20, "poza": 10}


def crear_mi(nombre, cfg, extra):
    ruta = "%s/MI_Agua_%s" % (CARPETA_MAT, nombre.capitalize())
    padre = unreal.load_asset(cfg["padre"])
    if EAL.does_asset_exist(ruta):
        mi = unreal.load_asset(ruta)
    else:
        herr = unreal.AssetToolsHelpers.get_asset_tools()
        mi = herr.create_asset("MI_Agua_%s" % nombre.capitalize(), CARPETA_MAT, unreal.MaterialInstanceConstant,
                               unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, padre)
    MEL.clear_all_material_instance_parameters(mi)  # empieza de cero (se repite sin arrastrar cambios viejos)
    for p in ("Absorption", "Scattering"):
        base = MEL.get_material_instance_vector_parameter_value(padre, p)
        v = extra.get(p, cfg[p])
        color = unreal.LinearColor(v[0], v[1], v[2], v[3] if len(v) > 3 else base.a)
        MEL.set_material_instance_vector_parameter_value(mi, p, color)
        hc.informar("  %s.%s: base (%.3f, %.3f, %.3f, %.3f) -> (%.3f, %.3f, %.3f)" % (
            nombre, p, base.r, base.g, base.b, base.a, color.r, color.g, color.b))
    if cfg.get("escalares"):
        # Factor sobre el valor del padre para cada parametro numerico cuyo nombre contenga la palabra
        nombres = [str(n) for n in MEL.get_scalar_parameter_names(padre)]
        hc.informar("  %s: parametros numericos del padre: %s" % (nombre, nombres))
        for n in nombres:
            for palabra, factor in cfg["escalares"].items():
                if palabra in n.lower() and "speed" not in n.lower():
                    base = MEL.get_material_instance_scalar_parameter_value(padre, n)
                    MEL.set_material_instance_scalar_parameter_value(mi, n, base * factor)
                    hc.informar("  %s.%s: %.3f -> %.3f" % (nombre, n, base, base * factor))
                    break
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def poner(obj, prop, valor):
    try:
        obj.set_editor_property(prop, valor)
        return True
    except Exception as e:  # noqa: BLE001
        hc.informar("  aviso: %s.%s no se pudo poner (%s)" % (obj.get_class().get_name(), prop, e))
        return False


def preparar_cuerpo(actor, mi, prioridad):
    comp = actor.get_water_body_component()
    poner(comp, "affects_landscape", False)
    poner(comp, "water_material", mi)
    poner(comp, "overlap_material_priority", prioridad)
    try:
        actor.set_editor_property("is_spatially_loaded", False)
    except Exception:  # noqa: BLE001
        pass
    return comp


def lago(nombre, puntos, z, mi, prioridad):
    cx = sum(p.x for p in puntos) / len(puntos)
    cy = sum(p.y for p in puntos) / len(puntos)
    a = hc.crear_actor(unreal.WaterBodyLake, unreal.Vector(cx, cy, z), None, ETIQUETA, CARPETA, nombre)
    if not a:
        return None
    preparar_cuerpo(a, mi, prioridad)
    sp = a.get_water_spline()
    sp.clear_spline_points(False)
    for p in puntos:
        sp.add_spline_point(unreal.Vector(p.x, p.y, z), unreal.SplineCoordinateSpace.WORLD, False)
    for i in range(len(puntos)):
        sp.set_spline_point_type(i, unreal.SplinePointType.LINEAR, False)
    sp.set_closed_loop(True, False)
    sp.update_spline()
    try:
        a.get_water_body_component().on_water_body_changed(True)
    except Exception:  # noqa: BLE001
        pass
    return a


def poza(pz, esq):
    """Poza de la cascada (+55 m): un lago del plugin SIN dibujo (solo para nadar) y su propia superficie ovalada.

    Importante (2026-12-07): la poza no puede entrar en la textura de alturas del agua del plugin. Antes el lago
    llevaba una escala de casi 800 y el plugin ensancha cada lago 20 m EN SU ESCALA: eran 16 km de agua invisible a
    +55 m, que levantaba el mar junto al faro (parecia un tsunami) y dejaba charcos en toda la tierra de alrededor.
    Sin material de agua, el plugin no la dibuja ni la mezcla con el mar; y la escala es 1."""
    c = pz["centro_rel_cm"]
    centro = unreal.Vector(esq.x + c[0], esq.y + c[1], pz["agua_m"] * 100.0)
    rx, ry = pz["diametros_m"][0] * 50.0, pz["diametros_m"][1] * 50.0
    ovalo = [(rx * math.cos(2 * math.pi * i / 64), ry * math.sin(2 * math.pi * i / 64)) for i in range(64)]
    a = lago("Agua_poza_cascada", [unreal.Vector(centro.x + x, centro.y + y, 0.0) for x, y in ovalo[::2]],
             centro.z, None, PRIORIDAD["poza"])
    if not a:
        return
    comp = a.get_water_body_component()
    poner(comp, "shape_dilation", 0.0)
    # Un lago sin material ensena su malla de relleno con el material gris de error: oculto (nadar no depende de esto)
    comp.set_visibility(False)
    comp.set_hidden_in_game(True)
    comp.on_water_body_changed(True)
    for k in a.get_components_by_class(unreal.StaticMeshComponent):
        k.set_visibility(False)
        k.set_hidden_in_game(True)
    if comp.get_editor_property("water_material"):
        hc.error("La poza sigue con material del plugin: volveria el tsunami")

    dm = unreal.DynamicMesh()
    unreal.GeometryScript_Primitives.append_triangulated_polygon(
        dm, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(),
        [unreal.Vector2D(x, y) for x, y in ovalo], True)
    sm = guardar_superficie(dm, "SM_Superficie_Poza", material_poza())
    sup = hc.crear_actor(unreal.StaticMeshActor, centro, None, ETIQUETA, CARPETA, "Superficie_poza_cascada")
    k = sup.static_mesh_component
    k.set_static_mesh(sm)
    k.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    k.set_editor_property("cast_shadow", False)
    sup.set_editor_property("is_spatially_loaded", False)
    hc.informar("Poza de la cascada a +%.0f m (superficie propia, fuera del mar del plugin)" % pz["agua_m"])


def material_poza():
    """Agua de la poza (modelo "Single Layer Water" de Unreal): transparente en la orilla, azul verdosa en lo hondo.
    El material del plugin Water no vale para una malla normal (sale gris)."""
    ruta = CARPETA_MAT + "/M_AguaPoza"
    if EAL.does_asset_exist(ruta):
        m = unreal.load_asset(ruta)
        MEL.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_AguaPoza", CARPETA_MAT, unreal.Material,
                                                                     unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)

    def e(clase, x, y, **props):
        n = MEL.create_material_expression(m, clase, x, y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def valor(v, prop, y):
        n = e(unreal.MaterialExpressionConstant, -300, y, r=v)
        MEL.connect_material_property(n, "", prop)
    negro = e(unreal.MaterialExpressionConstant3Vector, -300, -200, constant=unreal.LinearColor(0, 0, 0, 1))
    MEL.connect_material_property(negro, "", unreal.MaterialProperty.MP_BASE_COLOR)
    valor(0.0, unreal.MaterialProperty.MP_OPACITY, -100)
    valor(0.255, unreal.MaterialProperty.MP_SPECULAR, 0)
    valor(0.06, unreal.MaterialProperty.MP_ROUGHNESS, 100)
    # Cuanta luz se come y cuanta devuelve el agua por cm (rojo, verde, azul)
    sal = e(unreal.MaterialExpressionSingleLayerWaterMaterialOutput, -300, 300)
    for nombre, col, y in (("ScatteringCoefficients", (0.00006, 0.00022, 0.00025), 300),
                           ("AbsorptionCoefficients", (0.0060, 0.0011, 0.0009), 400)):
        c = e(unreal.MaterialExpressionConstant3Vector, -600, y, constant=unreal.LinearColor(col[0], col[1], col[2], 1))
        if not MEL.connect_material_expressions(c, "", sal, nombre):
            hc.error("M_AguaPoza: no se pudo conectar " + nombre)
    # Ondas suaves: tres capas de ruido en movimiento, calculadas (sin texturas)
    pos = e(unreal.MaterialExpressionWorldPosition, -1200, 600)
    t = e(unreal.MaterialExpressionTime, -1200, 700)
    prof = e(unreal.MaterialExpressionPixelDepth, -1200, 800)
    entradas = []
    for k in ("P", "T", "Depth"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", k)
        entradas.append(ci)
    n = e(unreal.MaterialExpressionCustom, -800, 600, description="OndasPoza", inputs=entradas,
          output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, code=r"""
float2 p = fmod(P.xy, 100000.0) / 100.0;
float2 g = 0;
float a = 0.55; float f = 0.9; float ang = 0.4;
for (int i = 0; i < 7; i++)
{
    float2 d = float2(cos(ang), sin(ang));
    float fase = dot(p, d) * f + T * sqrt(9.8 * f) * 0.45 + 1.3 * sin(dot(p, d.yx) * f * 0.37 + i);
    g += d * cos(fase) * a * 0.055;
    f *= 1.71; a *= 0.86; ang += 2.4;
}
g *= 1.0 / (1.0 + Depth / 6000.0);
return normalize(float3(-g, 1.0));
""")
    for src, k in ((pos, "P"), (t, "T"), (prof, "Depth")):
        MEL.connect_material_expressions(src, "", n, k)
    MEL.connect_material_property(n, "", unreal.MaterialProperty.MP_NORMAL)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)     # rehacer los nodos no lo marca como cambiado
    return m


def guardar_superficie(dm, nombre, mi):
    """Guarda una malla plana de agua como asset (o actualiza la que ya hay)."""
    ruta = "%s/%s" % (CARPETA_MAT, nombre)
    if EAL.does_asset_exist(ruta):
        sm = unreal.load_asset(ruta)
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            dm, sm, unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
    else:
        op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        for k, v in (("enable_nanite", False), ("enable_collision", False)):
            try:
                op.set_editor_property(k, v)
            except Exception:  # noqa: BLE001
                pass
        r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op)
        sm = r[0] if isinstance(r, tuple) else r
    sm.set_material(0, mi)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    return sm


def superficie_pantano(actor, mi, n):
    """El pantano con su propia superficie plana (su contorno, 4 cm sobre el mar): asi se dibuja con su color
    oscuro por encima del oceano, que en UE 5.8 tapaba los lagos a nivel del mar."""
    sp = actor.get_water_spline()
    loc = actor.get_actor_location()
    pts = []
    for i in range(sp.get_number_of_spline_points()):
        p = sp.get_location_at_spline_point(i, unreal.SplineCoordinateSpace.WORLD)
        pts.append(unreal.Vector2D(p.x - loc.x, p.y - loc.y))
    dm = unreal.DynamicMesh()
    t = unreal.Transform(unreal.Vector(0, 0, 4.0), unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1))
    unreal.GeometryScript_Primitives.append_triangulated_polygon(dm, unreal.GeometryScriptPrimitiveOptions(), t, pts, True)
    ruta = "%s/SM_Superficie_Pantano_%02d" % (CARPETA_MAT, n)
    if EAL.does_asset_exist(ruta):
        sm = unreal.load_asset(ruta)
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            dm, sm, unreal.GeometryScriptCopyMeshToAssetOptions(), unreal.GeometryScriptMeshWriteLOD())
    else:
        op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        for k, v in (("enable_nanite", False), ("enable_collision", False)):
            try:
                op.set_editor_property(k, v)
            except Exception:  # noqa: BLE001
                pass
        r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op)
        sm = r[0] if isinstance(r, tuple) else r
    sm.set_material(0, mi)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    # 45 cm sobre el mar: las olas del oceano no asoman. Tampoco la superficie propia del plugin se dibuja encima del oceano: es una malla normal, con un
    # material de agua estancada propio (opaca, oscura y lisa como un espejo, refleja el cielo y los arboles).
    poner(actor.get_water_body_component(), "water_mesh_override", None)
    sm.set_material(0, material_pantano())
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    loc = actor.get_actor_location()
    sup = hc.crear_actor(unreal.StaticMeshActor, unreal.Vector(loc.x, loc.y, loc.z + 45.0), None, ETIQUETA, CARPETA,
                         "Superficie_pantano_%02d" % n)
    c = sup.static_mesh_component
    c.set_static_mesh(sm)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("cast_shadow", False)
    try:
        sup.set_editor_property("is_spatially_loaded", False)
    except Exception:  # noqa: BLE001
        pass
    hc.informar("Superficie propia del pantano %d: %d triangulos" % (n, dm.get_triangle_count()))


def material_pantano():
    ruta = CARPETA_MAT + "/M_AguaPantano"
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_AguaPantano", CARPETA_MAT, unreal.Material,
                                                                 unreal.MaterialFactoryNew())

    def e(clase, x, y):
        return MEL.create_material_expression(m, clase, x, y)
    col = e(unreal.MaterialExpressionVectorParameter, -500, -200)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(0.022, 0.034, 0.016, 1))
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rug = e(unreal.MaterialExpressionScalarParameter, -500, 0)
    rug.set_editor_property("parameter_name", "Rugosidad")
    rug.set_editor_property("default_value", 0.07)
    MEL.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)
    esp = e(unreal.MaterialExpressionConstant, -500, 100)
    esp.set_editor_property("r", 0.5)
    MEL.connect_material_property(esp, "", unreal.MaterialProperty.MP_SPECULAR)
    # Ondas muy suaves y lentas (agua casi quieta): normal de ruido que se desplaza despacio
    tex = unreal.load_asset("/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq")
    if tex:
        pos = e(unreal.MaterialExpressionWorldPosition, -1100, 300)
        xy = e(unreal.MaterialExpressionComponentMask, -950, 300)
        xy.set_editor_property("b", False)
        MEL.connect_material_expressions(pos, "", xy, "")
        esc = e(unreal.MaterialExpressionDivide, -800, 300)
        esc.set_editor_property("const_b", 900.0)
        MEL.connect_material_expressions(xy, "", esc, "A")
        pan = e(unreal.MaterialExpressionPanner, -650, 300)
        pan.set_editor_property("speed_x", 0.004)
        pan.set_editor_property("speed_y", 0.002)
        MEL.connect_material_expressions(esc, "", pan, "Coordinate")
        t = e(unreal.MaterialExpressionTextureSample, -500, 300)
        t.set_editor_property("texture", tex)
        MEL.connect_material_expressions(pan, "", t, "UVs")
        # normal casi plana: (r - 0,5, g - 0,5) * 0,08 en X/Y, Z = 1
        menos = e(unreal.MaterialExpressionSubtract, -350, 300)
        menos.set_editor_property("const_b", 0.5)
        MEL.connect_material_expressions(t, "", menos, "A")
        fuerza = e(unreal.MaterialExpressionMultiply, -220, 300)
        fuerza.set_editor_property("const_b", 0.08)
        MEL.connect_material_expressions(menos, "", fuerza, "A")
        rg = e(unreal.MaterialExpressionComponentMask, -100, 300)
        rg.set_editor_property("b", False)
        MEL.connect_material_expressions(fuerza, "", rg, "")
        uno = e(unreal.MaterialExpressionConstant, -100, 420)
        uno.set_editor_property("r", 1.0)
        n = e(unreal.MaterialExpressionAppendVector, 30, 330)
        MEL.connect_material_expressions(rg, "", n, "A")
        MEL.connect_material_expressions(uno, "", n, "B")
        MEL.connect_material_property(n, "", unreal.MaterialProperty.MP_NORMAL)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def main():
    args = hc.argumentos()
    if args.get("solo_pantano"):
        mi = crear_mi("pantano", COLORES["pantano"], args.get("colores", {}).get("pantano", {}))
        if not hc.abrir_mapa(RUTA_MAPA):
            return
        n = 0
        for a in hc.actores().get_all_level_actors():
            if a.get_actor_label().startswith("Superficie_pantano_"):
                hc.actores().destroy_actor(a)
        for a in hc.actores().get_all_level_actors():
            if a.get_actor_label().startswith("Agua_pantano_"):
                n += 1
                superficie_pantano(a, mi, n)
        hc.guardar_todo()
        return
    if args.get("solo_colores"):
        # Solo los materiales (colores) del agua: no toca los actores del mapa
        extra = args.get("colores", {})
        for k, c in COLORES.items():
            crear_mi(k, c, extra.get(k, {}))
        return
    with open(os.path.join(GEN, "agua.json"), encoding="utf-8") as f:
        datos = json.load(f)
    with open(os.path.join(GEN, "datos_unreal.json"), encoding="utf-8") as f:
        mapa = json.load(f)
    if getattr(unreal, "WaterBodyLake", None) is None:
        hc.error("Falta el plugin Water (activalo en HISTORIA.uproject)")
        return
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    land = next((a for a in hc.actores().get_all_level_actors() if isinstance(a, unreal.Landscape)), None)
    if not land:
        hc.error("No hay landscape en %s" % RUTA_MAPA)
        return
    esq = land.get_actor_location()

    if args.get("alturas_todo"):
        # Todo el mapa de alturas (p. ej. tras Tools/suavizar_orillas.py, que toca todas las costas)
        png = os.path.join(GEN, "GranContinente_Alturas_6351x4827.png")
        ok = unreal.HerramientasEditor.copiar_alturas_desde_png(land, png, 0, 0, 100000, 100000)
        hc.informar("Alturas de todo el mapa copiadas al landscape: %s" % ok)

    if args.get("alturas") or args.get("solo_alturas"):
        png = os.path.join(GEN, "GranContinente_Alturas_6351x4827.png")
        for clave, que in (("rectangulo_tallado", "pantano"), ("rectangulo_poza", "poza")):
            r = datos.get(clave)
            if r:
                ok = unreal.HerramientasEditor.copiar_alturas_desde_png(land, png, r[0], r[1], r[2], r[3])
                hc.informar("Alturas de %s copiadas al landscape: %s (vertices %s)" % (que, ok, r))
        if args.get("solo_alturas"):
            hc.guardar_todo()
            return

    if args.get("solo_poza"):
        for a in hc.actores().get_all_level_actors():
            if a.get_actor_label() in ("Agua_poza_cascada", "Superficie_poza_cascada"):
                hc.actores().destroy_actor(a)
        poza(mapa["poza"], esq)
        hc.guardar_todo()
        return

    # Borrar lo anterior
    hc.borrar_por_etiqueta(ETIQUETA)
    for a in hc.actores().get_all_level_actors():
        if a.get_actor_label() in ("Mar", "Poza_Cascada") and "GranContinente" in [str(t) for t in a.tags]:
            hc.informar("Borrado el actor viejo %s" % a.get_actor_label())
            hc.actores().destroy_actor(a)

    hc.informar("Materiales del agua:")
    extra = args.get("colores", {})
    mis = {k: crear_mi(k, c, extra.get(k, {})) for k, c in COLORES.items()}

    tam = datos["tamano_cm"]
    centro = unreal.Vector(esq.x + tam[0] / 2, esq.y + tam[1] / 2, 0.0)
    margen = 1200000.0
    zona = hc.crear_actor(unreal.WaterZone, centro, None, ETIQUETA, CARPETA, "ZonaAgua")
    poner(zona, "zone_extent", unreal.Vector2D(tam[0] + margen, tam[1] + margen))
    poner(zona, "render_target_resolution", unreal.IntPoint(4096, 4096))
    try:
        zona.set_editor_property("is_spatially_loaded", False)
    except Exception:  # noqa: BLE001
        pass

    oc = hc.crear_actor(unreal.WaterBodyOcean, centro, None, ETIQUETA, CARPETA, "Oceano")
    comp = preparar_cuerpo(oc, mis["mar"], PRIORIDAD["mar"])
    poner(comp, "ocean_extents", unreal.Vector2D(tam[0] + margen, tam[1] + margen))
    try:
        comp.fill_water_zone_with_ocean()
        hc.informar("Oceano: llena la zona de agua")
    except Exception as e:  # noqa: BLE001
        hc.informar("  aviso: fill_water_zone_with_ocean: %s" % e)

    n = {}
    for d in datos["cuerpos"]:
        t = d["tipo"]
        n[t] = n.get(t, 0) + 1
        pts = [unreal.Vector(esq.x + p[0], esq.y + p[1], 0.0) for p in d["puntos_rel_cm"]]
        a = lago("Agua_%s_%02d" % (t, n[t]), pts, d.get("nivel_cm", 0.0), mis[t], PRIORIDAD[t])
        if a and t == "pantano":
            superficie_pantano(a, mis[t], n[t])
    hc.informar("Lagos del plugin: %s" % ", ".join("%s %d" % kv for kv in n.items()))

    poza(mapa["poza"], esq)
    hc.guardar_todo()


try:
    main()
except Exception as e:  # noqa: BLE001
    hc.error("Fallo: %s" % e)
hc.terminar()
