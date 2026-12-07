"""Funciones comunes para los scripts de Python del editor (HISTORIA).

Los scripts se pueden ejecutar de tres formas:
  1. Desde fuera, sin clics:  powershell -ExecutionPolicy Bypass -File Tools/EjecutarPython.ps1 -Script Scripts/Python/<script>.py
  2. Con el editor abierto, en el Output Log (modo Python):  py "Scripts/Python/<script>.py"
  3. Por MCP (plugin Unreal Engine Skills), pidiendoselo a Claude.
Todos se pueden repetir: borran lo que crearon la vez anterior (por etiqueta) antes de volver a crearlo.
"""

import json
import math
import os
import random

import unreal

RUTA_MAPA = "/Game/Mapas/L_Mundo"
CARPETA_ASSETS = "/Game/Assets"


# ---------------------------------------------------------------------------
# Resultado y cierre
# ---------------------------------------------------------------------------
_lineas_resultado = []


def informar(texto):
    """Escribe en el log y guarda la linea para el resultado final."""
    unreal.log("[HISTORIA] " + str(texto))
    _lineas_resultado.append(str(texto))


def error(texto):
    unreal.log_error("[HISTORIA] " + str(texto))
    _lineas_resultado.append("ERROR: " + str(texto))


def argumentos():
    """Argumentos pasados con EjecutarPython.ps1 -Argumentos '{"clave": valor}' (JSON)."""
    crudo = os.environ.get("HISTORIA_ARGUMENTOS", "").strip()
    if not crudo:
        return {}
    try:
        return json.loads(crudo)
    except ValueError:
        # Parar: sin argumentos muchos scripts rehacen TODO el mapa (paso el 2026-12-07 por unas comillas mal puestas)
        error("HISTORIA_ARGUMENTOS no es JSON valido, no se hace nada: " + crudo)
        raise


_estado_terminar = {"llamado": False}


def terminado():
    """True si el script ya llamo a terminar() (lo usa _lanzar.py)."""
    return _estado_terminar["llamado"]


def terminar_mas_tarde():
    """El script llamara a terminar() el mismo, mas tarde (p. ej. desde un tick tras una espera)."""
    _estado_terminar["llamado"] = True


def terminar(esperar_fotogramas=30, esperar_archivo=None):
    """Guarda el resultado y, si el script se lanzo desde EjecutarPython.ps1, cierra el editor.

    Espera unos fotogramas (o a que exista 'esperar_archivo', p. ej. una captura) antes de cerrar.
    """
    _estado_terminar["llamado"] = True
    ruta = os.environ.get("HISTORIA_RESULTADO")
    cerrar = os.environ.get("HISTORIA_CERRAR_AL_TERMINAR") == "1"

    def _escribir():
        if ruta:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write("\n".join(_lineas_resultado) + "\n")

    # Se escribe ya el resultado por si el editor se cierra antes de llegar al tick.
    _escribir()
    if not cerrar:
        return

    estado = {"fotogramas": 0, "handle": None}

    def _tick(_delta):
        estado["fotogramas"] += 1
        listo = estado["fotogramas"] >= esperar_fotogramas
        if esperar_archivo and not os.path.exists(esperar_archivo):
            listo = estado["fotogramas"] >= 600  # maximo ~10 s esperando el archivo
            if listo:
                error("No se genero el archivo esperado: " + esperar_archivo)
        if listo:
            unreal.unregister_slate_post_tick_callback(estado["handle"])
            _escribir()
            unreal.SystemLibrary.quit_editor()

    estado["handle"] = unreal.register_slate_post_tick_callback(_tick)


# ---------------------------------------------------------------------------
# Editor y nivel
# ---------------------------------------------------------------------------
def mundo_editor():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def actores():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def nivel_actual():
    mundo = mundo_editor()
    return mundo.get_path_name().split(".")[0] if mundo else ""


def abrir_mapa(ruta=RUTA_MAPA):
    if nivel_actual() != ruta:
        if not unreal.EditorAssetLibrary.does_asset_exist(ruta):
            error("No existe el mapa %s. Ejecuta antes crear_mapa_inicial.py" % ruta)
            return False
        if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(ruta):
            return False
    cargar_todo_el_mapa()
    return True


def cargar_todo_el_mapa():
    """Con World Partition, al abrir un mapa desde un script no se carga ningun actor "espacial"
    (suelo, colinas, plantas...). Sin esto no hay suelo para los rayos y borrar_por_etiqueta
    no ve los actores viejos (quedarian duplicados). Para mapas grandes habra que cargar solo una zona."""
    try:
        wp = unreal.WorldPartitionBlueprintLibrary
        guids = [d.get_editor_property("guid") for d in wp.get_actor_descs()]
        if guids:
            wp.load_actors(guids)
        return True
    except Exception as e:  # noqa: BLE001
        error("No se pudieron cargar los actores de World Partition: %s" % e)
        return False


def guardar_todo():
    ok = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    informar("Guardado: %s" % ("correcto" if ok else "con problemas"))
    return ok


def clase_cpp(nombre):
    """Carga una clase C++ del modulo Historia, p. ej. clase_cpp('LugarDescubrible')."""
    clase = unreal.load_class(None, "/Script/Historia." + nombre)
    if not clase:
        error("No encuentro la clase C++ %s. Has compilado el proyecto?" % nombre)
    return clase


def borrar_por_etiqueta(etiqueta):
    borrados = 0
    for actor in actores().get_all_level_actors():
        if etiqueta in [str(t) for t in actor.tags]:
            actores().destroy_actor(actor)
            borrados += 1
    if borrados:
        informar("Borrados %d actores anteriores con la etiqueta %s" % (borrados, etiqueta))
    return borrados


def crear_actor(clase_u_objeto, posicion, rotacion=None, etiqueta=None, carpeta=None, nombre=None):
    rotacion = rotacion or unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0)
    if isinstance(clase_u_objeto, unreal.Object) and not isinstance(clase_u_objeto, unreal.Class):
        actor = actores().spawn_actor_from_object(clase_u_objeto, posicion, rotacion)
    else:
        actor = actores().spawn_actor_from_class(clase_u_objeto, posicion, rotacion)
    if not actor:
        error("No se pudo crear el actor en %s" % posicion)
        return None
    if etiqueta:
        actor.tags = list(actor.tags) + [unreal.Name(etiqueta)]
    if carpeta:
        actor.set_folder_path(carpeta)
    if nombre:
        actor.set_actor_label(nombre)
    return actor


# ---------------------------------------------------------------------------
# Colocacion sobre el terreno
# ---------------------------------------------------------------------------
def trazar_suelo(x, y, z_desde=200000.0, z_hasta=-200000.0, ignorar=None):
    """Lanza un rayo vertical y devuelve (posicion, normal, actor) del suelo, o None."""
    inicio = unreal.Vector(x, y, z_desde)
    fin = unreal.Vector(x, y, z_hasta)
    impacto = unreal.SystemLibrary.line_trace_single(
        mundo_editor(), inicio, fin, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True,
        ignorar or [], unreal.DrawDebugTrace.NONE, True)
    if impacto is None:
        return None
    # Orden (igual que el nodo "Break Hit Result"): blocking_hit, initial_overlap, time, distance, location,
    # impact_point, normal, impact_normal, phys_mat, hit_actor, hit_component, ...
    try:
        datos = unreal.GameplayStatics.break_hit_result(impacto)
    except Exception:  # noqa: BLE001 - segun la version, solo existe una de las dos formas
        datos = impacto.to_tuple()
    if not datos[0]:
        return None
    return datos[5], datos[7], datos[9]


def rotacion_natural(normal, inclinacion=0.6, giro=None):
    """Rotacion con giro aleatorio, inclinada parcialmente segun la pendiente (0 = recto, 1 = perpendicular al suelo)."""
    giro = random.uniform(0.0, 360.0) if giro is None else giro
    arriba = unreal.Vector(0.0, 0.0, 1.0)
    # (MathLibrary.vector_normal no existe en Python en UE 5.8: normalizamos a mano)
    mezcla = arriba * (1.0 - inclinacion) + normal * inclinacion
    largo = math.sqrt(mezcla.x ** 2 + mezcla.y ** 2 + mezcla.z ** 2) or 1.0
    eje_z = unreal.Vector(mezcla.x / largo, mezcla.y / largo, mezcla.z / largo)
    adelante = unreal.Vector(math.cos(math.radians(giro)), math.sin(math.radians(giro)), 0.0)
    return unreal.MathLibrary.make_rot_from_zx(eje_z, adelante)


def pendiente_grados(normal):
    return math.degrees(math.acos(max(-1.0, min(1.0, normal.z))))


def mallas_en_carpeta(carpeta):
    mallas = []
    for ruta in unreal.EditorAssetLibrary.list_assets(carpeta, recursive=True, include_folder=False):
        datos = unreal.EditorAssetLibrary.find_asset_data(ruta)
        if str(datos.asset_class_path.asset_name) == "StaticMesh":
            mallas.append(unreal.EditorAssetLibrary.load_asset(ruta))
    return mallas
