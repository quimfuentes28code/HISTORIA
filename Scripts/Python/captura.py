"""Saca una captura del mapa desde una camara dada, para revisar el resultado sin abrir el editor a mano.

Argumentos (JSON, opcionales):
  {"posicion": [-1500, -1500, 900], "mirar_a": [0, 0, 0], "ancho": 1920, "alto": 1080, "nombre": "vegetacion",
   "espera_segundos": 0, "mapa": "/Game/Mapas/L_Mundo"}
  espera_segundos: deja el editor abierto ese tiempo antes de la foto (util con assets recien anadidos,
  cuyos materiales tardan en prepararse).
  Varias fotos en una sola apertura del editor: {"tomas": [{"posicion": [...], "mirar_a": [...], "nombre": "a"}, ...],
  "espera_segundos": 40, "espera_entre": 8}
La imagen queda en Saved/Capturas/<nombre>.png (no se sube a Git). Claude puede abrirla para revisarla.
"""

import os
import sys
import time

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402


def no_dormir():
    """Sin esto el editor deja de dibujar cuando su ventana no esta delante: las fotos se quedan
    esperando para siempre y el cesped (que se crea fotograma a fotograma) no llega a salir."""
    try:
        clase = unreal.load_class(None, "/Script/UnrealEd.EditorPerformanceSettings")
        ajustes = unreal.get_default_object(clase)
        ajustes.set_editor_property("throttle_cpu_when_not_foreground", False)
    except Exception as e:  # noqa: BLE001
        hc.informar("Aviso: no se pudo quitar el modo ahorro del editor (%s)" % e)
    unreal.SystemLibrary.execute_console_command(None, "t.IdleWhenNotForeground 0")


no_dormir()


def varias(a):
    """Varias tomas seguidas: espera inicial, y entre toma y toma deja tiempo para cargar texturas."""
    tomas = a["tomas"]
    ancho, alto = int(a.get("ancho", 1920)), int(a.get("alto", 1080))
    if not hc.abrir_mapa(a.get("mapa", hc.RUTA_MAPA)):
        return
    carpeta = os.path.join(RAIZ, "Saved", "Capturas")
    os.makedirs(carpeta, exist_ok=True)
    espera, entre = float(a.get("espera_segundos", 30)), float(a.get("espera_entre", 8))
    est = {"i": 0, "fase": "mover", "t": time.time() + espera - entre, "handle": None, "archivo": None}
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

    def _tick(_delta):
        ahora = time.time()
        try:  # que el visor se vuelva a dibujar en cada fotograma, aunque la ventana este detras
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_invalidate_viewports()
        except Exception:  # noqa: BLE001
            pass
        if est.get("ocupado") or ahora < est["t"]:
            return  # la captura vuelve a llamar al tick mientras trabaja: no repetir
        if est["i"] >= len(tomas):
            unreal.unregister_slate_post_tick_callback(est["handle"])
            hc.terminar(esperar_fotogramas=60, esperar_archivo=est["archivo"])
            return
        t = tomas[est["i"]]
        if est["fase"] == "mover":
            if est["archivo"] and not os.path.exists(est["archivo"]):
                return  # la foto anterior aun no se ha guardado: no mover la camara todavia
            pos, obj = unreal.Vector(*t["posicion"]), unreal.Vector(*t["mirar_a"])
            ues.set_level_viewport_camera_info(pos, unreal.MathLibrary.find_look_at_rotation(pos, obj))
            est["fase"], est["t"] = "disparar", ahora + entre
        else:
            archivo = os.path.join(carpeta, t["nombre"] + ".png")
            if os.path.exists(archivo):
                os.remove(archivo)
            est["archivo"] = archivo
            est["i"] += 1
            est["fase"], est["t"] = "mover", ahora + 3.0
            est["ocupado"] = True
            try:
                _disparar(ancho, alto, archivo)
            finally:
                est["ocupado"] = False

    est["handle"] = unreal.register_slate_post_tick_callback(_tick)
    hc.terminar_mas_tarde()
    hc.informar("%d tomas; esperando %.0f s antes de la primera..." % (len(tomas), espera))


def main():
    a = hc.argumentos()
    if a.get("tomas"):
        varias(a)
        return None
    pos = unreal.Vector(*a.get("posicion", [-1500.0, -1500.0, 900.0]))
    objetivo = unreal.Vector(*a.get("mirar_a", [0.0, 0.0, 0.0]))
    ancho, alto = int(a.get("ancho", 1920)), int(a.get("alto", 1080))
    nombre = a.get("nombre", "captura")

    if not hc.abrir_mapa(a.get("mapa", hc.RUTA_MAPA)):
        return None
    rot = unreal.MathLibrary.find_look_at_rotation(pos, objetivo)
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(pos, rot)

    carpeta = os.path.join(RAIZ, "Saved", "Capturas")
    os.makedirs(carpeta, exist_ok=True)
    archivo = os.path.join(carpeta, nombre + ".png")
    if os.path.exists(archivo):
        os.remove(archivo)

    espera = float(a.get("espera_segundos", 0))
    if espera <= 0:
        _disparar(ancho, alto, archivo)
        return archivo

    # Espera con el editor abierto (para que acabe de preparar shaders y texturas) y luego dispara.
    inicio = time.time()
    estado = {"handle": None}

    def _tick(_delta):
        if time.time() - inicio >= espera:
            unreal.unregister_slate_post_tick_callback(estado["handle"])
            _disparar(ancho, alto, archivo)
            hc.terminar(esperar_fotogramas=60, esperar_archivo=archivo)

    estado["handle"] = unreal.register_slate_post_tick_callback(_tick)
    hc.terminar_mas_tarde()
    hc.informar("Esperando %.0f s antes de la captura..." % espera)
    return None


def _disparar(ancho, alto, archivo):
    # Captura desde la camara del visor del editor (no se crea ningun actor: el mapa no queda modificado).
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(ancho, alto, archivo)
    except Exception as exc:  # noqa: BLE001
        hc.informar("AutomationLibrary fallo (%s); uso el comando HighResShot." % exc)
        unreal.SystemLibrary.execute_console_command(hc.mundo_editor(), "HighResShot %dx%d filename=%s" % (ancho, alto, archivo))
    hc.informar("Captura solicitada: " + archivo)


archivo = main()
if archivo:
    hc.terminar(esperar_fotogramas=60, esperar_archivo=archivo)
