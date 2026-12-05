"""Agua del Gran Continente con el plugin Water de Epic (oceano, lago central, oasis, pantano y poza).

Lee SourceAssets/GranContinente/generado/agua.json (lo crea Tools/agua_mapa.py) y en L_GranContinente:
  - (con {"alturas": true}) copia al landscape las alturas de la zona excavada (balsa y riachuelos del
    pantano y poza de la cascada), con la funcion C++ UHerramientasEditor::CopiarAlturasDesdePng;
    con {"solo_alturas": true} solo copia esas alturas y no toca el agua;
    con {"solo_poza": true} solo rehace la poza de la cascada;
    con {"solo_colores": true} solo cambia los materiales (colores) del agua;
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
# La poza esta a +55 m: la malla de agua comun del plugin no la dibuja a esa altura (en UE 5.8 solo sale el agua
# a nivel del mar), asi que lleva su propia superficie: un ovalo fino con el material de agua para mallas propias.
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
    "poza":    dict(padre=MAT_MALLA_PROPIA, Absorption=(12, 190, 320, 8), Scattering=(0.9, 1.1, 1.2, 0.5)),
    # Pantano: agua estancada, oscura, verde oliva y marron, nada transparente (2026-12-05: antes se veia
    # azul como las demas). El rojo y el verde llegan algo mas lejos que el azul -> tono marron verdoso.
    # Ademas mas quieta: menos ondas pequenas en la superficie (escalares que contengan esas palabras).
    "pantano": dict(padre=MAT_LAGO, Absorption=(5, 6, 1.2, 1), Scattering=(0.16, 0.15, 0.05, 0.5),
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


def poza(pz, esq, mi):
    """Poza de la cascada: lago del plugin (para nadar) con su propia superficie ovalada."""
    c = pz["centro_rel_cm"]
    centro = unreal.Vector(esq.x + c[0], esq.y + c[1], pz["agua_m"] * 100.0)
    a = hc.crear_actor(unreal.WaterBodyLake, centro, None, ETIQUETA, CARPETA, "Agua_poza_cascada")
    if not a:
        return
    comp = preparar_cuerpo(a, mi, PRIORIDAD["poza"])
    # El cilindro basico mide 1 m de diametro: escala = diametro en metros; 2 cm de grosor
    a.set_actor_scale3d(unreal.Vector(pz["diametros_m"][0], pz["diametros_m"][1], 0.02))
    rx, ry = pz["diametros_m"][0] * 50.0, pz["diametros_m"][1] * 50.0
    sp = a.get_water_spline()
    sp.clear_spline_points(False)
    for i in range(32):
        t = 2 * math.pi * i / 32
        sp.add_spline_point(unreal.Vector(centro.x + rx * math.cos(t), centro.y + ry * math.sin(t), centro.z),
                            unreal.SplineCoordinateSpace.WORLD, False)
    sp.set_closed_loop(True, False)
    sp.update_spline()
    poner(comp, "water_mesh_override", unreal.load_asset("/Engine/BasicShapes/Cylinder"))
    try:
        comp.on_water_body_changed(True)
    except Exception:  # noqa: BLE001
        pass
    hc.informar("Poza de la cascada a +%.0f m (superficie propia)" % pz["agua_m"])


def main():
    args = hc.argumentos()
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
            if a.get_actor_label() == "Agua_poza_cascada":
                hc.actores().destroy_actor(a)
        poza(mapa["poza"], esq, crear_mi("poza", COLORES["poza"], args.get("colores", {}).get("poza", {})))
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
        lago("Agua_%s_%02d" % (t, n[t]), pts, d.get("nivel_cm", 0.0), mis[t], PRIORIDAD[t])
    hc.informar("Lagos del plugin: %s" % ", ".join("%s %d" % kv for kv in n.items()))

    poza(mapa["poza"], esq, mis["poza"])
    hc.guardar_todo()


try:
    main()
except Exception as e:  # noqa: BLE001
    hc.error("Fallo: %s" % e)
hc.terminar()
