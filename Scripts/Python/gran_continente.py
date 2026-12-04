"""Monta el nivel del gran continente (/Game/GranContinente/Mapas/L_GranContinente) a partir de
SourceAssets/GranContinente/generado/ (lo crea Tools/generador_mapa/generar_todo.py).

Se ejecuta DOS veces:
  1. Sin landscape en el nivel: crea el nivel (World Partition), importa las texturas y crea los materiales.
     Despues hay que importar el landscape a mano (docs/GranContinente.md, paso 2).
  2. Con el landscape ya importado: le pone el material y coloca agua, cielo, letreros de los asentamientos
     (solo en el editor), lugares descubribles, camaras de cine, PlayerStart y el plano de referencia.
Se puede repetir: borra antes los actores con la etiqueta GranContinente.

Argumentos (JSON, opcionales): {"rehacer_landscape": true} borra el landscape y lo crea otra vez desde el PNG.

Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/gran_continente.py
     o en el Output Log (Python):  py "Scripts/Python/gran_continente.py"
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
BASE = "/Game/GranContinente"
ETIQUETA = "GranContinente"
GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
HERR = unreal.AssetToolsHelpers.get_asset_tools()

COLOR_REGION = {"Norte": (0.15, 0.35, 0.95), "Oeste": (0.15, 0.75, 0.2), "Sur": (1.0, 0.45, 0.05),
                "Este": (1.0, 0.35, 0.7), "Centro": (1.0, 0.9, 0.1)}


# ---------------------------------------------------------------------------
# Nivel
# ---------------------------------------------------------------------------
def abrir_o_crear_nivel():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if EAL.does_asset_exist(RUTA_MAPA):
        if hc.nivel_actual() != RUTA_MAPA and not les.load_level(RUTA_MAPA):
            hc.error("No se pudo abrir " + RUTA_MAPA)
            return False
        hc.cargar_todo_el_mapa()
        return True
    EAL.make_directory(BASE + "/Mapas")
    ok = les.new_level(RUTA_MAPA, True)  # True = World Partition (y un archivo por actor)
    hc.informar("Nivel nuevo %s: %s" % (RUTA_MAPA, "creado" if ok else "FALLO"))
    return ok


# ---------------------------------------------------------------------------
# Texturas
# ---------------------------------------------------------------------------
def importar_textura(archivo, nombre, carpeta, srgb=True):
    ruta = carpeta + "/" + nombre
    origen = os.path.join(GEN, archivo)
    if not os.path.exists(origen):
        hc.error("Falta %s. Ejecuta antes: python Tools/generador_mapa/generar_todo.py" % origen)
        return None
    tarea = unreal.AssetImportTask()
    tarea.set_editor_property("filename", origen)
    tarea.set_editor_property("destination_path", carpeta)
    tarea.set_editor_property("destination_name", nombre)
    tarea.set_editor_property("automated", True)
    tarea.set_editor_property("replace_existing", True)
    tarea.set_editor_property("save", False)
    HERR.import_asset_tasks([tarea])
    tex = EAL.load_asset(ruta)
    if not tex:
        hc.error("No se pudo importar " + archivo)
        return None
    tex.set_editor_property("srgb", srgb)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    EAL.save_asset(ruta)
    hc.informar("Textura importada: " + ruta)
    return tex


# ---------------------------------------------------------------------------
# Materiales
# ---------------------------------------------------------------------------
def material_nuevo(nombre, carpeta=BASE + "/Materiales"):
    ruta = carpeta + "/" + nombre
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    return HERR.create_asset(nombre, carpeta, unreal.Material, unreal.MaterialFactoryNew())


def expr(mat, clase, x, y):
    return MEL.create_material_expression(mat, clase, x, y)


def escalar(mat, nombre, valor, x, y):
    e = expr(mat, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", nombre)
    e.set_editor_property("default_value", valor)
    return e


def vector(mat, nombre, valor, x, y):
    e = expr(mat, unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property("parameter_name", nombre)
    e.set_editor_property("default_value", unreal.LinearColor(*valor))
    return e


def mascara_rg(mat, origen, x, y):
    m = expr(mat, unreal.MaterialExpressionComponentMask, x, y)
    m.set_editor_property("r", True)
    m.set_editor_property("g", True)
    m.set_editor_property("b", False)
    m.set_editor_property("a", False)
    MEL.connect_material_expressions(origen, "", m, "")
    return m


def crear_material_terreno(tex_color, tex_mapa, tam_cm):
    mat = material_nuevo("M_TerrenoMapa")
    pos = expr(mat, unreal.MaterialExpressionWorldPosition, -1400, 0)
    pos_rg = mascara_rg(mat, pos, -1200, 0)
    esq = vector(mat, "Esquina", (-2500000.0, -1900000.0, 0.0, 0.0), -1400, 200)
    esq_rg = mascara_rg(mat, esq, -1200, 200)
    tam = vector(mat, "Tamano", (tam_cm[0], tam_cm[1], 0.0, 0.0), -1400, 400)
    tam_rg = mascara_rg(mat, tam, -1200, 400)
    resta = expr(mat, unreal.MaterialExpressionSubtract, -1000, 100)
    MEL.connect_material_expressions(pos_rg, "", resta, "A")
    MEL.connect_material_expressions(esq_rg, "", resta, "B")
    div = expr(mat, unreal.MaterialExpressionDivide, -850, 200)
    MEL.connect_material_expressions(resta, "", div, "A")
    MEL.connect_material_expressions(tam_rg, "", div, "B")
    t1 = expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, -600, 0)
    t1.set_editor_property("parameter_name", "ColorBiomas")
    t1.set_editor_property("texture", tex_color)
    MEL.connect_material_expressions(div, "", t1, "UVs")
    t2 = expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, -600, 300)
    t2.set_editor_property("parameter_name", "MapaPintado")
    t2.set_editor_property("texture", tex_mapa)
    MEL.connect_material_expressions(div, "", t2, "UVs")
    mezcla = escalar(mat, "MezclaMapaPintado", 0.0, -600, 550)
    lerp = expr(mat, unreal.MaterialExpressionLinearInterpolate, -300, 100)
    MEL.connect_material_expressions(t1, "RGB", lerp, "A")
    MEL.connect_material_expressions(t2, "RGB", lerp, "B")
    MEL.connect_material_expressions(mezcla, "", lerp, "Alpha")
    MEL.connect_material_property(lerp, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rug = escalar(mat, "Rugosidad", 0.85, -300, 400)
    MEL.connect_material_property(rug, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    hc.informar("Material M_TerrenoMapa creado")
    return mat


def crear_material_color(nombre, color, rug=0.7):
    mat = material_nuevo(nombre)
    c = vector(mat, "Color", color + (1.0,), -400, 0)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = escalar(mat, "Rugosidad", rug, -400, 200)
    MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    return mat


def crear_material_agua(nombre, color, opacidad, desvanecer_cm=600.0, emisivo=0.0, dos_caras=False):
    mat = material_nuevo(nombre)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    try:
        mat.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
    except Exception as e:  # noqa: BLE001
        hc.informar("Aviso: modo de luz translucida no disponible (%s)" % e)
    mat.set_editor_property("two_sided", dos_caras)
    c = vector(mat, "Color", color + (1.0,), -600, 0)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    if emisivo > 0:
        em = expr(mat, unreal.MaterialExpressionMultiply, -300, 100)
        MEL.connect_material_expressions(c, "", em, "A")
        k = escalar(mat, "Emisivo", emisivo, -600, 150)
        MEL.connect_material_expressions(k, "", em, "B")
        MEL.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    op = escalar(mat, "Opacidad", opacidad, -600, 300)
    fade = expr(mat, unreal.MaterialExpressionDepthFade, -300, 300)
    MEL.connect_material_expressions(op, "", fade, "Opacity")
    dist = escalar(mat, "DistanciaOrilla", desvanecer_cm, -600, 450)
    MEL.connect_material_expressions(dist, "", fade, "FadeDistance")
    MEL.connect_material_property(fade, "", unreal.MaterialProperty.MP_OPACITY)
    r = escalar(mat, "Rugosidad", 0.04, -600, 600)
    MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    return mat


def crear_material_referencia(tex_mapa):
    mat = material_nuevo("M_ReferenciaMapa")
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    t = expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, -500, 0)
    t.set_editor_property("parameter_name", "MapaPintado")
    t.set_editor_property("texture", tex_mapa)
    MEL.connect_material_property(t, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    return mat


def instancia(nombre, padre, vectores=None, escalares=None, carpeta=BASE + "/Materiales"):
    ruta = carpeta + "/" + nombre
    if EAL.does_asset_exist(ruta):
        mi = EAL.load_asset(ruta)  # se reutiliza: puede estar en uso (p. ej. en el landscape)
    else:
        mi = HERR.create_asset(nombre, carpeta, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, padre)
    for k, v in (vectores or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    for k, v in (escalares or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    EAL.save_loaded_asset(mi)
    return mi


def preparar_assets(datos):
    for sub in ("Materiales", "Texturas", "Mascaras", "Mapas"):
        EAL.make_directory(BASE + "/" + sub)
    tex_color = importar_textura("T_GranContinente_ColorBiomas.jpg", "T_GranContinente_ColorBiomas", BASE + "/Texturas")
    tex_mapa = importar_textura("T_GranContinente_MapaPintado.jpg", "T_GranContinente_MapaPintado", BASE + "/Texturas")
    if not tex_color or not tex_mapa:
        return False
    crear_material_terreno(tex_color, tex_mapa, datos["landscape"]["tamano_cm"])
    bloque = crear_material_color("M_Bloque", (0.8, 0.8, 0.8))
    for region, c in COLOR_REGION.items():
        instancia("MI_Bloque_" + region, bloque, vectores={"Color": c + (1.0,)})
    crear_material_agua("M_Agua", (0.015, 0.09, 0.12), 0.82, 900.0)
    crear_material_agua("M_AguaDulce", (0.03, 0.14, 0.12), 0.7, 300.0)
    crear_material_agua("M_Cascada", (0.85, 0.92, 1.0), 0.75, 50.0, emisivo=0.6, dos_caras=True)
    crear_material_referencia(tex_mapa)
    hc.informar("Materiales creados en %s/Materiales" % BASE)
    return True


# ---------------------------------------------------------------------------
# Colocacion
# ---------------------------------------------------------------------------
def buscar_landscape():
    for a in hc.actores().get_all_level_actors():
        if isinstance(a, unreal.Landscape):
            return a
    return None


def crear_landscape(datos):
    """Importa el PNG de alturas sin clics, con la funcion C++ UHerramientasEditor (Source/Historia)."""
    herr = getattr(unreal, "HerramientasEditor", None)
    if herr is None:
        hc.informar("Aviso: falta la funcion C++ HerramientasEditor (compila el proyecto); el landscape se importa a mano.")
        return None
    ls = datos["landscape"]
    png = os.path.join(GEN, "GranContinente_Alturas_%dx%d.png" % tuple(ls["vertices"]))
    esq = ls["esquina_cm_si_centrado"]
    esc = ls["escala"]
    mat = EAL.load_asset(BASE + "/Materiales/M_TerrenoMapa")
    hc.informar("Creando el landscape desde %s (puede tardar unos minutos)..." % os.path.basename(png))
    land = herr.crear_landscape_desde_png(png, unreal.Vector(esq[0], esq[1], ls["posicion_cm"][2]),
                                          unreal.Vector(esc[0], esc[1], esc[2]), ls["secciones_componente"],
                                          ls["quads_seccion"], mat, 2)
    if not land:
        hc.error("No se pudo crear el landscape (mira el Output Log)")
        return None
    hc.informar("Landscape creado")
    return land


def no_streaming(actor):
    """Siempre cargado (sin World Partition streaming): el mundo debe verse entero en el anime."""
    try:
        actor.set_editor_property("is_spatially_loaded", False)
    except Exception:  # noqa: BLE001
        pass


def nuevo(clase_u_obj, pos, rot=None, carpeta="", nombre=None, siempre=True):
    a = hc.crear_actor(clase_u_obj, pos, rot, ETIQUETA, "GranContinente/" + carpeta, nombre)
    if a and siempre:
        no_streaming(a)
    return a


def malla(nombre):
    return EAL.load_asset("/Engine/BasicShapes/%s.%s" % (nombre, nombre))


def poner_material(actor, mat):
    comp = actor.get_component_by_class(unreal.StaticMeshComponent)
    if comp and mat:
        comp.set_material(0, mat)
    return comp


def colocar_todo(datos, landscape):
    esq = landscape.get_actor_location()
    escala = landscape.get_actor_scale3d()
    origen, extension = landscape.get_actor_bounds(False)
    hc.informar("Landscape: esquina (%.0f, %.0f, %.0f) cm, escala %.3f x %.3f x %.1f, tamano %.1f x %.1f km" % (
        esq.x, esq.y, esq.z, escala.x, escala.y, escala.z, extension.x * 2 / 100000.0, extension.y * 2 / 100000.0))
    if abs(escala.x - 787.402) > 1 or abs(escala.z - 570) > 1:
        hc.error("La escala del landscape no es 787.402 x 787.402 x 570. Revisa la importacion (docs/GranContinente.md).")

    def P(rel, z_cm=0.0):
        return unreal.Vector(esq.x + rel[0], esq.y + rel[1], z_cm)

    # Material del terreno: el de texturas reales (material_terreno.py) si existe; si no, el de color plano
    if EAL.does_asset_exist(BASE + "/Materiales/M_TerrenoCapas"):
        mt, nombre_mi = EAL.load_asset(BASE + "/Materiales/M_TerrenoCapas"), "MI_TerrenoCapas"
    else:
        mt, nombre_mi = EAL.load_asset(BASE + "/Materiales/M_TerrenoMapa"), "MI_TerrenoMapa"
    mi = instancia(nombre_mi, mt, vectores={"Esquina": (esq.x, esq.y, 0.0, 0.0)})
    landscape.set_editor_property("landscape_material", mi)
    hc.informar("Material %s asignado al landscape" % nombre_mi)
    # Landscape siempre cargado (proxies de World Partition)
    n = 0
    for a in hc.actores().get_all_level_actors():
        if isinstance(a, unreal.LandscapeProxy):
            no_streaming(a)
            n += 1
    hc.informar("Landscape y %d trozos marcados como siempre cargados" % (n - 1))

    hc.borrar_por_etiqueta(ETIQUETA)
    tam = datos["landscape"]["tamano_cm"]
    centro = P((tam[0] / 2, tam[1] / 2))

    # ----- Agua -----
    # Con el plugin Water, el mar, los lagos, el pantano y la poza los pone Scripts/Python/agua_mapa.py
    # (aqui solo la cascada). Sin el plugin, un plano de mar y un cilindro de poza como antes.
    poza = datos["poza"]
    con_plugin = getattr(unreal, "WaterBodyLake", None) is not None
    if not con_plugin:
        mar = nuevo(malla("Plane"), unreal.Vector(centro.x, centro.y, 0.0), carpeta="Agua", nombre="Mar")
        mar.set_actor_scale3d(unreal.Vector(1200.0, 1200.0, 1.0))
        c = poner_material(mar, EAL.load_asset(BASE + "/Materiales/M_Agua"))
        if c:
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        pz = nuevo(malla("Cylinder"), P(poza["centro_rel_cm"], poza["agua_m"] * 100.0 - 0.5), carpeta="Agua", nombre="Poza_Cascada")
        pz.set_actor_scale3d(unreal.Vector(poza["diametros_m"][0], poza["diametros_m"][1], 0.01))
        c = poner_material(pz, EAL.load_asset(BASE + "/Materiales/M_AguaDulce"))
        if c:
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    cas = datos["cascada"]
    cs = nuevo(malla("Plane"), P(cas["centro_rel_cm"], cas["caida_m"] * 50.0), unreal.Rotator(roll=90.0, pitch=0.0, yaw=0.0),
               carpeta="Agua", nombre="Cascada")
    cs.set_actor_scale3d(unreal.Vector(cas["ancho_m"], cas["caida_m"], 1.0))
    c = poner_material(cs, EAL.load_asset(BASE + "/Materiales/M_Cascada"))
    if c:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    hc.informar("Agua: cascada%s" % (" (mar, lagos y poza: ejecuta agua_mapa.py)" if con_plugin else
                                      ", mar a Z=0 y poza a +%.0f m" % poza["agua_m"]))

    # ----- Cielo (si falta) -----
    clases = [type(a) for a in hc.actores().get_all_level_actors()]
    if unreal.DirectionalLight not in clases:
        sol = nuevo(unreal.DirectionalLight, unreal.Vector(0, 0, 500000), unreal.Rotator(roll=0.0, pitch=-35.0, yaw=-40.0), "Cielo", "Sol")
        luz = sol.get_component_by_class(unreal.DirectionalLightComponent)
        luz.set_editor_property("intensity", 10.0)
        luz.set_editor_property("atmosphere_sun_light", True)
        luz.set_mobility(unreal.ComponentMobility.MOVABLE)
    if unreal.SkyAtmosphere not in clases:
        nuevo(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), carpeta="Cielo", nombre="Atmosfera")
    if unreal.SkyLight not in clases:
        cielo = nuevo(unreal.SkyLight, unreal.Vector(0, 0, 100000), carpeta="Cielo", nombre="LuzCielo")
        comp = cielo.get_component_by_class(unreal.SkyLightComponent)
        comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        comp.set_editor_property("real_time_capture", True)
    if unreal.ExponentialHeightFog not in clases:
        niebla = nuevo(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0), carpeta="Cielo", nombre="Niebla")
        niebla.get_component_by_class(unreal.ExponentialHeightFogComponent).set_editor_property("fog_density", 0.004)
    if unreal.VolumetricCloud not in clases:
        nuevo(unreal.VolumetricCloud, unreal.Vector(0, 0, 0), carpeta="Cielo", nombre="Nubes")

    # ----- Asentamientos: bloque, letrero y lugar descubrible -----
    clase_lugar = hc.clase_cpp("LugarDescubrible")
    for e in datos["asentamientos"]:
        suelo_cm = e["suelo_m"] * 100.0
        # Sin bloques de color: el tamano de cada asentamiento esta en datos_unreal.json (tamano_m)
        letrero = nuevo(unreal.TextRenderActor, P(e["rel_cm"], suelo_cm + 25000.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0),
                        "Letreros", "Letrero_%s" % e["id"])
        tr = letrero.get_component_by_class(unreal.TextRenderComponent)
        tr.set_text(unreal.Text("%s  %s" % (e["id"], e["nombre"])))
        tr.set_world_size(9000.0)
        tr.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
        tr.set_text_render_color(unreal.Color(255, 255, 255, 255))
        letrero.set_actor_hidden_in_game(True)  # solo de guia en el editor
        if clase_lugar and e["id"] != "P2":
            lugar = nuevo(clase_lugar, P(e["rel_cm"], suelo_cm + 300.0), carpeta="Lugares", nombre="Lugar_%s" % e["id"])
            if lugar:
                lugar.set_editor_property("id", unreal.Name(e["id"].lower()))
                lugar.set_editor_property("nombre", unreal.Text(e["nombre"]))
                radio_cm = max(e["tamano_m"]) * 50.0 + 5000.0
                lugar.set_editor_property("radio_descubrir", radio_cm)
                rot = lugar.get_component_by_class(unreal.TextRenderComponent)
                if rot:
                    rot.set_text(unreal.Text(e["nombre"]))
    hc.informar("Asentamientos colocados: %d (bloques, letreros y lugares descubribles)" % len(datos["asentamientos"]))

    # ----- Plano de referencia con el mapa 2D (oculto) -----
    ref = nuevo(malla("Plane"), unreal.Vector(centro.x, centro.y, 300000.0), carpeta="Referencia", nombre="Referencia_Mapa2D")
    ref.set_actor_scale3d(unreal.Vector(tam[0] / 100.0, tam[1] / 100.0, 1.0))
    poner_material(ref, EAL.load_asset(BASE + "/Materiales/M_ReferenciaMapa"))
    ref.set_actor_enable_collision(False)
    ref.set_actor_hidden_in_game(True)
    try:
        ref.set_is_temporarily_hidden_in_editor(True)
        ref.set_editor_property("hidden", True)
    except Exception:  # noqa: BLE001
        pass

    # ----- Camaras de cine -----
    for cam in datos["camaras"]:
        desde = P(cam["desde_rel_cm"][:2], cam["desde_rel_cm"][2])
        hacia = P(cam["hacia_rel_cm"][:2], cam["hacia_rel_cm"][2])
        rot = unreal.MathLibrary.find_look_at_rotation(desde, hacia)
        a = nuevo(unreal.CineCameraActor, desde, rot, "Camaras", cam["nombre"])
        cc = a.get_cine_camera_component()
        cc.set_editor_property("current_focal_length", float(cam["focal_mm"]))
    hc.informar("Camaras de cine: %d" % len(datos["camaras"]))

    # ----- Punto de salida del jugador: junto a la granja del lago (O6), mirando a las islas -----
    ini = datos.get("inicio_jugador")
    if ini:
        nuevo(unreal.PlayerStart, P(ini["rel_cm"], ini["suelo_m"] * 100.0 + 200.0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=ini["yaw"]),
              "", "PlayerStart")


def main():
    ruta_datos = os.path.join(GEN, "datos_unreal.json")
    if not os.path.exists(ruta_datos):
        hc.error("Falta %s. Ejecuta antes: python Tools/generador_mapa/generar_todo.py" % ruta_datos)
        return
    with open(ruta_datos, encoding="utf-8") as f:
        datos = json.load(f)
    if not abrir_o_crear_nivel():
        return
    landscape = buscar_landscape()
    if not EAL.does_asset_exist(BASE + "/Materiales/M_TerrenoMapa") or not landscape or hc.argumentos().get("rehacer_materiales"):
        if not preparar_assets(datos):
            return
    if landscape and hc.argumentos().get("rehacer_landscape"):
        # Borra el landscape y sus trozos para crearlo de nuevo con el PNG de alturas actual
        n = 0
        for a in list(hc.actores().get_all_level_actors()):
            if isinstance(a, unreal.LandscapeProxy) and not isinstance(a, unreal.Landscape):
                hc.actores().destroy_actor(a)
                n += 1
        hc.actores().destroy_actor(landscape)
        hc.informar("Landscape anterior borrado (%d trozos)" % n)
        landscape = None
    if not landscape:
        landscape = crear_landscape(datos)
    if not landscape:
        hc.guardar_todo()
        hc.informar("FALTA EL LANDSCAPE. Importalo a mano en L_GranContinente siguiendo docs/GranContinente.md (paso 2) "
                    "y vuelve a ejecutar este script.")
        return
    colocar_todo(datos, landscape)
    hc.guardar_todo()
    hc.informar("Nivel del gran continente montado.")


main()
hc.terminar()
