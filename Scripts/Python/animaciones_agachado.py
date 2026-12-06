"""Animaciones de agacharse para el avatar (Ctrl en el juego): las plantillas de Epic no traen ninguna.

Se fabrican a partir de las que ya hay (MM_Idle y andar hacia delante), doblando las piernas y bajando la cadera:
  - AM_Agachado_Quieto: la respiracion de MM_Idle, en cuclillas;
  - AM_Agachado_Andar:  el paso de MF_Unarmed_Walk_Fwd, con las rodillas dobladas.
Los giros se hacen en el espacio del personaje (no en el de cada hueso, que en VRoid tiene ejes raros):
  hueso_nuevo = padre^-1 * giro * padre * hueso. AHistoriaCharacter las pone en la ranura de montajes (DefaultSlot).
Argumentos (JSON, opcionales): {"muslo": -55, "rodilla": 95, "pie": -40, "espalda": 22, "bajar_cm": 38,
                               "eje": "x"}  (grados; cambiar el signo si se doblan al reves)
"""

import os
import sys

import unreal

sys.path.append(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

CARPETA = "/Game/Personajes/ElCreadorMK/Animaciones"
FUENTES = {"Quieto": CARPETA + "/MM_Idle", "Andar": CARPETA + "/MF_Unarmed_Walk_Fwd"}
EAL = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary


def buscar(huesos, *claves):
    """Primer hueso cuyo nombre contiene todas las claves (sin mayusculas)."""
    for h in huesos:
        n = str(h).lower()
        if all(c in n for c in claves):
            return h
    return None


def quat_eje(eje, grados):
    """Giro de "grados" alrededor del eje X (roll), Y (pitch) o Z (yaw) del personaje."""
    r = {"x": unreal.Rotator(roll=grados, pitch=0.0, yaw=0.0), "y": unreal.Rotator(roll=0.0, pitch=grados, yaw=0.0),
         "z": unreal.Rotator(roll=0.0, pitch=0.0, yaw=grados)}[eje]
    return r.quaternion()


def main():
    a = hc.argumentos()
    eje = a.get("eje", "x")
    giros_cfg = {"muslo": a.get("muslo", -55.0), "rodilla": a.get("rodilla", 95.0), "pie": a.get("pie", -40.0),
                 "espalda": a.get("espalda", 22.0)}
    bajar = float(a.get("bajar_cm", 38.0))
    hechas = []
    for nombre, ruta_fuente in FUENTES.items():
        fuente = unreal.load_asset(ruta_fuente)
        if not fuente:
            hc.error("Falta " + ruta_fuente)
            return
        ruta_seq = "%s/MM_Agachado_%s" % (CARPETA, nombre)
        if EAL.does_asset_exist(ruta_seq):
            EAL.delete_asset(ruta_seq)
        seq = EAL.duplicate_asset(ruta_fuente, ruta_seq)
        huesos = list(AL.get_animation_track_names(seq))
        if nombre == "Quieto":
            hc.informar("Huesos con pista: %d (%s...)" % (len(huesos), ", ".join(str(h) for h in huesos[:12])))
        caderas = buscar(huesos, "hips") or buscar(huesos, "pelvis")
        piernas = []
        for lado in ("_l_", "_r_"):
            muslo = buscar(huesos, lado, "upperleg") or buscar(huesos, "thigh", lado.strip("_"))
            rodilla = buscar(huesos, lado, "lowerleg") or buscar(huesos, "calf", lado.strip("_"))
            pie = buscar(huesos, lado, "foot") or buscar(huesos, "foot", lado.strip("_"))
            piernas.append((muslo, rodilla, pie))
        espalda = buscar(huesos, "spine") or buscar(huesos, "spine_01")
        hc.informar("%s: caderas=%s piernas=%s espalda=%s" % (nombre, caderas, piernas, espalda))
        if not caderas or not all(all(p) for p in piernas):
            hc.error("No encuentro los huesos de las piernas")
            return
        n = AL.get_num_frames(seq)
        objetivo = [(caderas, None)] + [(b, k) for (m, r, p) in piernas for b, k in ((m, "muslo"), (r, "rodilla"), (p, "pie"))]
        if espalda:
            objetivo.append((espalda, "espalda"))
        # Poses locales de todos los huesos implicados (y sus padres) por fotograma
        todos = set(h for h, _ in objetivo)
        cadenas = {}
        for h, _ in objetivo:
            camino = list(AL.find_bone_path_to_root(seq, h))  # [hueso, padre, ..., raiz]
            cadenas[h] = camino
            todos.update(camino)
        todos = list(todos)
        nuevas = {h: [] for h, _ in objetivo}
        for f in range(n):
            poses = AL.get_bone_poses_for_frame(seq, todos, f, False)
            local = dict(zip([str(t) for t in todos], poses))

            def rot_comp(hueso):
                """Giro del hueso en el espacio del personaje: raiz * ... * hueso."""
                q = unreal.Quat(0.0, 0.0, 0.0, 1.0)
                for b in reversed(cadenas[hueso] if hueso in cadenas else list(AL.find_bone_path_to_root(seq, hueso))):
                    q = q * local[str(b)].rotation
                return q

            for h, clave in objetivo:
                t = local[str(h)]
                if clave is None:
                    # caderas: bajarlas en el espacio del personaje
                    padre = cadenas[h][1] if len(cadenas[h]) > 1 else None
                    qp = rot_comp(padre) if padre else unreal.Quat(0.0, 0.0, 0.0, 1.0)
                    abajo = qp.unrotate_vector(unreal.Vector(0, 0, -bajar))
                    nuevas[h].append((t.translation + abajo, t.rotation, t.scale3d))
                    continue
                padre = cadenas[h][1]
                qp = rot_comp(padre)
                giro = quat_eje(eje, giros_cfg[clave])
                # nueva local = padre^-1 * giro * padre * local
                q = qp.inversed() * giro * qp * t.rotation
                nuevas[h].append((t.translation, q, t.scale3d))
        ctrl = seq.get_editor_property("controller")
        ctrl.open_bracket(unreal.Text("Agachado"), False)
        for h, lista in nuevas.items():
            ctrl.set_bone_track_keys(h, [x[0] for x in lista], [x[1] for x in lista], [x[2] for x in lista], False)
        ctrl.close_bracket(False)
        EAL.save_loaded_asset(seq)
        # Montaje en la ranura por defecto
        ruta_m = "%s/AM_Agachado_%s" % (CARPETA, nombre)
        if EAL.does_asset_exist(ruta_m):
            EAL.delete_asset(ruta_m)
        fab = unreal.AnimMontageFactory()
        fab.set_editor_property("source_animation", seq)
        montaje = unreal.AssetToolsHelpers.get_asset_tools().create_asset("AM_Agachado_" + nombre, CARPETA,
                                                                          unreal.AnimMontage, fab)
        EAL.save_loaded_asset(montaje)
        hechas.append(ruta_m)
    hc.informar("Animaciones de agacharse: %s" % hechas)


try:
    main()
except Exception as e:  # noqa: BLE001
    hc.error("Fallo: %s" % e)
hc.terminar()
