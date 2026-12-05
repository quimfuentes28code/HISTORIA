"""Prueba sin clics el giro y los pies del personaje.

Arranca Play en el mapa pequeno, hace andar al personaje en varias direcciones (como si pulsara W
con la camara girada) y apunta, para cada direccion:
  - hacia donde se mueve, hacia donde mira el actor y hacia donde apuntan de verdad los pies de la malla;
  - si los pies estan planos (altura del talon y de la punta respecto al suelo).
Resultado en Saved/Historia/ultimo_resultado.txt y capturas en Saved/Capturas/giro_*.png.
Argumentos (JSON, opcionales): {"mapa": "/Game/Mapas/L_Mundo", "espera_segundos": 20}
"""

import math
import os
import sys
import time

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

CARPETA = os.path.join(RAIZ, "Saved", "Capturas")
# direcciones de prueba (grados en el mundo) y nombre
DIRECCIONES = [(0.0, "adelante"), (90.0, "derecha"), (180.0, "atras"), (-90.0, "izquierda")]


def _jugador():
    mundo = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if not mundo:
        return None, None
    return mundo, unreal.GameplayStatics.get_player_pawn(mundo, 0)


def _hueso(comp, trozo, lado):
    for i in range(comp.get_num_bones()):
        n = str(comp.get_bone_name(i))
        nl = n.lower()
        if trozo in nl and ("_%s_" % lado) in nl:
            return n
    return None


def _pos(comp, hueso):
    return comp.get_socket_location(hueso)


def _angulo(x, y):
    return math.degrees(math.atan2(y, x))


def _dif(a, b):
    d = (a - b + 180.0) % 360.0 - 180.0
    return abs(d)


def main():
    a = hc.argumentos()
    if not hc.abrir_mapa(a.get("mapa", hc.RUTA_MAPA)):
        return
    os.makedirs(CARPETA, exist_ok=True)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
    espera = float(a.get("espera_segundos", 20))
    est = {"fase": "arrancar", "t": time.time() + espera, "i": 0, "handle": None, "archivo": None}

    def _foto(nombre):
        archivo = os.path.join(CARPETA, nombre + ".png")
        if os.path.exists(archivo):
            os.remove(archivo)
        mundo, _ = _jugador()
        unreal.SystemLibrary.execute_console_command(mundo, "HighResShot 960x540 filename=%s" % archivo)
        est["archivo"] = archivo

    def _medir(pawn, etiqueta):
        av = pawn.mesh
        pies = {}
        for lado in ("l", "r"):
            pie = est["huesos"][lado]["foot"]
            punta = est["huesos"][lado]["toe"]
            if pie and punta:
                pies[lado] = (_pos(av, pie), _pos(av, punta))
        if not pies:
            hc.informar("%s: no encuentro los huesos de los pies" % etiqueta)
            return
        talon = sum((p[0] for p in pies.values()), unreal.Vector(0, 0, 0)) * (1.0 / len(pies))
        punta = sum((p[1] for p in pies.values()), unreal.Vector(0, 0, 0)) * (1.0 / len(pies))
        mira_pies = _angulo(punta.x - talon.x, punta.y - talon.y)
        v = pawn.get_velocity()
        mueve = _angulo(v.x, v.y) if v.length() > 20 else float("nan")
        actor = pawn.get_actor_rotation().yaw
        suelo = pawn.get_actor_location().z - pawn.capsule_component.get_scaled_capsule_half_height()
        largo = math.hypot(punta.x - talon.x, punta.y - talon.y)
        inclinacion = math.degrees(math.atan2(talon.z - punta.z, max(largo, 0.01)))
        hc.informar("%-10s vel=%4.0f mueve=%6.1f actor=%6.1f pies=%6.1f (pies-mueve=%5.1f)  tobillo=%.1f punta=%.1f cm sobre el suelo, pie inclinado %.0f grados"
                    % (etiqueta, v.length(), mueve, actor, mira_pies,
                       _dif(mira_pies, mueve) if v.length() > 20 else float("nan"),
                       talon.z - suelo, punta.z - suelo, inclinacion))

    def _tick(_delta):
        try:
            _paso()
        except Exception as exc:  # noqa: BLE001
            hc.error("Fallo en la prueba: %s" % exc)
            unreal.unregister_slate_post_tick_callback(est["handle"])
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
            hc.terminar()

    def _paso():
        ahora = time.time()
        mundo, pawn = _jugador()
        if est["fase"] == "arrancar":
            if ahora < est["t"]:
                return
            if not pawn:
                hc.error("No hay jugador en Play")
                est["fase"], est["t"] = "cerrar", ahora
                return
            av = pawn.mesh
            hc.informar("Malla: %s  giro relativo de la malla: %s" % (
                av.get_skeletal_mesh_asset().get_name(), av.get_editor_property("relative_rotation")))
            est["huesos"] = {lado: {"foot": _hueso(av, "foot", lado), "toe": _hueso(av, "toe", lado)} for lado in ("l", "r")}
            hc.informar("Huesos: %s" % est["huesos"])
            _medir(pawn, "quieto")
            _foto("giro_quieto")
            est["fase"], est["t"] = "andar", ahora + 2.5
            return
        if est["fase"] == "andar":
            ang, nombre = DIRECCIONES[est["i"]]
            r = math.radians(ang)
            pawn.add_movement_input(unreal.Vector(math.cos(r), math.sin(r), 0.0), 1.0, True)
            if ahora >= est["t"]:
                _medir(pawn, nombre)
                _foto("giro_" + nombre)
                est["i"] += 1
                if est["i"] >= len(DIRECCIONES):
                    est["fase"], est["t"] = "cerrar", ahora + 3.0
                else:
                    est["t"] = ahora + 2.5
            return
        if est["fase"] == "cerrar" and ahora >= est["t"]:
            unreal.unregister_slate_post_tick_callback(est["handle"])
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
            hc.terminar(esperar_fotogramas=60, esperar_archivo=est["archivo"])

    est["handle"] = unreal.register_slate_post_tick_callback(_tick)
    hc.terminar_mas_tarde()
    hc.informar("Play pedido; esperando %.0f s..." % espera)


main()
