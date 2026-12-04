"""Abre el juego de verdad (modo -game) en L_GranContinente, espera, saca fotos y lo cierra.
Sirve para revisar cosas que solo existen al jugar (p. ej. el cesped y las piedras del dispersor).

Lo lanza Tools/FotoJuego.ps1. Fotos en Saved/Capturas/juego_<n>.png
"""
import os
import time

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
CARPETA = os.path.join(RAIZ, "Saved", "Capturas")
os.makedirs(CARPETA, exist_ok=True)
ESPERAS = [float(x) for x in os.environ.get("HISTORIA_ESPERAS", "45,75").split(",")]
inicio = time.time()
est = {"i": 0, "fin": False}


def mundo():
    return None  # en modo -game no hay subsistemas del editor; el comando va al motor directamente


def _tick(_delta):
    if est["fin"]:
        return
    t = time.time() - inicio
    if est["i"] < len(ESPERAS) and t >= ESPERAS[est["i"]]:
        archivo = os.path.join(CARPETA, "juego_%d.png" % est["i"]).replace("\\", "/")
        if os.path.exists(archivo):
            os.remove(archivo)
        est["i"] += 1
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, archivo)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning("[HISTORIA] take_high_res_screenshot fallo: %s" % e)
            unreal.SystemLibrary.execute_console_command(mundo(), "Shot")
        unreal.log("[HISTORIA] Foto del juego: " + archivo)
    elif est["i"] >= len(ESPERAS) and t >= ESPERAS[-1] + 8:
        est["fin"] = True
        unreal.SystemLibrary.execute_console_command(mundo(), "quit")


unreal.register_slate_post_tick_callback(_tick)
