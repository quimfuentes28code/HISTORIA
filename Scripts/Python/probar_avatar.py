"""Prueba el avatar del personaje sin clics: arranca Play en el editor, comprueba que el avatar
copia las animaciones del maniqui (quieto y corriendo) y saca capturas del juego.

Argumentos (JSON, opcionales): {"mapa": "/Game/Mapas/L_Mundo", "espera_segundos": 25}
Capturas en Saved/Capturas/avatar_quieto.png y avatar_corriendo.png.
"""

import os
import sys
import time

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

CARPETA = os.path.join(RAIZ, "Saved", "Capturas")


def _jugador():
    mundo = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if not mundo:
        return None, None
    return mundo, unreal.GameplayStatics.get_player_pawn(mundo, 0)


def _avatar(pawn):
    return pawn.mesh


def _hueso_mano(comp):
    nombres = [str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]
    for n in nombres:
        if "hand" in n.lower() and ("_l_" in n.lower() or "left" in n.lower()):
            return n
    return nombres[min(10, len(nombres) - 1)] if nombres else None


def main():
    a = hc.argumentos()
    if not hc.abrir_mapa(a.get("mapa", hc.RUTA_MAPA)):
        return
    os.makedirs(CARPETA, exist_ok=True)
    for n in ("avatar_quieto", "avatar_corriendo"):
        f = os.path.join(CARPETA, n + ".png")
        if os.path.exists(f):
            os.remove(f)

    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
    espera = float(a.get("espera_segundos", 25))
    est = {"fase": "arrancar", "t": time.time() + espera, "muestras": [], "handle": None, "archivo": None}

    def _foto(nombre):
        archivo = os.path.join(CARPETA, nombre + ".png")
        mundo, _ = _jugador()
        unreal.SystemLibrary.execute_console_command(mundo, "HighResShot 1280x720 filename=%s" % archivo)
        est["archivo"] = archivo
        hc.informar("Captura: " + archivo)

    def _tick(_delta):
        try:
            _paso(_delta)
        except Exception as exc:  # noqa: BLE001
            hc.error("Fallo en la prueba: %s" % exc)
            unreal.unregister_slate_post_tick_callback(est["handle"])
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
            hc.terminar()

    def _paso(_delta):
        ahora = time.time()
        mundo, pawn = _jugador()
        if est["fase"] == "arrancar":
            if ahora < est["t"]:
                return
            if not pawn:
                hc.error("No hay jugador en Play")
                est["fase"] = "fin"
                return
            av = _avatar(pawn)
            if not av:
                hc.error("El personaje no tiene malla")
                est["fase"] = "fin"
                return
            anim = av.get_anim_instance()
            malla = av.get_skeletal_mesh_asset() if hasattr(av, "get_skeletal_mesh_asset") else None
            hc.informar("Avatar: malla=%s anim=%s visible=%s" % (
                malla.get_name() if malla else None, anim.get_class().get_name() if anim else None, av.is_visible()))
            est["hueso"] = _hueso_mano(av)
            hc.informar("Hueso de prueba: %s" % est["hueso"])
            est["fase"], est["t"] = "quieto", ahora + 2.0
            _foto("avatar_quieto")
            return
        av = _avatar(pawn) if pawn else None
        if est["fase"] in ("quieto", "correr") and av:
            loc = av.get_socket_transform(est["hueso"], unreal.RelativeTransformSpace.RTS_COMPONENT).translation
            est["muestras"].append((est["fase"], loc))
        if est["fase"] == "quieto":
            if ahora >= est["t"]:
                est["fase"], est["t"] = "correr", ahora + 2.5
                pawn.get_movement_component().set_editor_property("max_walk_speed", 900.0)
            return
        if est["fase"] == "correr":
            pawn.add_movement_input(pawn.get_actor_forward_vector(), 1.0, True)
            if ahora >= est["t"] and not est.get("foto_corriendo"):
                est["foto_corriendo"] = True
                _foto("avatar_corriendo")
                est["t"] = ahora + 1.0
                return
            if est.get("foto_corriendo") and ahora >= est["t"]:
                est["fase"] = "fin"
            return
        if est["fase"] == "fin":
            for fase in ("quieto", "correr"):
                locs = [l for f, l in est["muestras"] if f == fase]
                if len(locs) > 1:
                    rango = max((l - locs[0]).length() for l in locs)
                    hc.informar("Movimiento de la mano (%s): %.1f cm en %d muestras" % (fase, rango, len(locs)))
            if pawn:
                hc.informar("Velocidad final: %.0f" % pawn.get_velocity().length())
            est["fase"] = "cerrar"
            est["t"] = ahora + 3.0
            return
        if est["fase"] == "cerrar" and ahora >= est["t"]:
            unreal.unregister_slate_post_tick_callback(est["handle"])
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
            hc.terminar(esperar_fotogramas=60, esperar_archivo=est["archivo"])

    est["handle"] = unreal.register_slate_post_tick_callback(_tick)
    hc.terminar_mas_tarde()
    hc.informar("Play pedido; esperando %.0f s..." % espera)


main()






