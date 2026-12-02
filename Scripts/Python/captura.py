"""Saca una captura del mapa desde una camara dada, para revisar el resultado sin abrir el editor a mano.

Argumentos (JSON, opcionales):
  {"posicion": [-1500, -1500, 900], "mirar_a": [0, 0, 0], "ancho": 1920, "alto": 1080, "nombre": "vegetacion",
   "espera_segundos": 0}
  espera_segundos: deja el editor abierto ese tiempo antes de la foto (util con assets recien anadidos,
  cuyos materiales tardan en prepararse).
La imagen queda en Saved/Capturas/<nombre>.png (no se sube a Git). Claude puede abrirla para revisarla.
"""

import os
import sys
import time

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402


def main():
    a = hc.argumentos()
    pos = unreal.Vector(*a.get("posicion", [-1500.0, -1500.0, 900.0]))
    objetivo = unreal.Vector(*a.get("mirar_a", [0.0, 0.0, 0.0]))
    ancho, alto = int(a.get("ancho", 1920)), int(a.get("alto", 1080))
    nombre = a.get("nombre", "captura")

    if not hc.abrir_mapa():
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
