"""Ajusta la fisica del pelo y de la capa (abrigo) del avatar de VRoid.

Por que: VRoid exporto la capa casi rigida (rigidez 0,99 y sin gravedad), asi que no se movia, y el pelo
sin rozamiento, asi que se balanceaba como un muelle y volvia siempre a la misma postura.
VRM4U simula estos "huesos muelle" (spring bones) en el AnimBlueprint "Post" del avatar leyendo los
valores del asset VM_<nombre>_VrmMeta. Este script cambia esos valores por grupo:
  - capa:  menos rigida, con gravedad y rozamiento (cae y ondea al andar, sin rebotar);
  - pelo:  algo de gravedad y bastante rozamiento (sigue al cuerpo con retraso, sin muelle);
  - pecho: casi rigido;
  - todas las cadenas chocan con las esferas del cuerpo (antes ninguna: la capa atravesaba las piernas).
Argumentos (JSON, opcionales): {"carpeta": "/Game/Personajes/ElCreadorMK", "nombre": "el_creador_mk"}
Se puede repetir.
"""

import os
import sys

import unreal

sys.path.append(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

# grupo: (rigidez, gravedad, rozamiento). Rigidez 0-1+ (vuelta a la postura), gravedad 0-1, rozamiento 0-1.
VALORES = {
    "coat": (0.35, 0.55, 0.45),
    "hair": (0.70, 0.12, 0.55),
    "bust": (0.90, 0.0, 0.6),
}


def grupo(nombre):
    n = nombre.lower()
    for g in VALORES:
        if g in n:
            return g
    return None


def main():
    a = hc.argumentos()
    carpeta = a.get("carpeta", "/Game/Personajes/ElCreadorMK")
    nombre = a.get("nombre", "el_creador_mk")
    ruta = "%s/VM_%s_VrmMeta" % (carpeta, nombre)
    vm = unreal.load_asset(ruta)
    if not vm:
        hc.error("No encuentro " + ruta)
        return
    meta = vm.get_editor_property("vrm1_spring_bone_meta")
    muelles = list(meta.get_editor_property("springs"))
    if muelles:
        j0 = list(muelles[0].get_editor_property("joints"))[0]
        hc.informar("Ejemplo de hueso muelle: %s" % j0)
    # VRoid trae las esferas de choque del cuerpo (pecho, caderas, piernas, brazos...) pero ninguna cadena
    # las usa: la capa atravesaba las piernas. Cada cadena choca con todos los grupos.
    grupos_choque = list(range(len(meta.get_editor_property("collider_groups"))))
    hc.informar("Grupos de choque del cuerpo: %d" % len(grupos_choque))
    cuenta = {}
    nuevos = []
    for m in muelles:
        juntas = list(m.get_editor_property("joints"))
        nuevas = []
        for j in juntas:
            g = grupo(str(j.get_editor_property("bone_name")))
            if g and j.get_editor_property("hit_radius") > 0:
                rig, grav, roz = VALORES[g]
                j.set_editor_property("stiffness", rig)
                j.set_editor_property("gravity_power", grav)
                j.set_editor_property("drag_force", roz)
                cuenta[g] = cuenta.get(g, 0) + 1
            nuevas.append(j)
        m.set_editor_property("joints", nuevas)
        m.set_editor_property("collider_groups", grupos_choque)
        nuevos.append(m)
    meta.set_editor_property("springs", nuevos)
    vm.set_editor_property("vrm1_spring_bone_meta", meta)
    unreal.EditorAssetLibrary.save_loaded_asset(vm, only_if_is_dirty=False)
    hc.informar("Huesos muelle ajustados: %s (de %d cadenas)" % (cuenta, len(muelles)))


main()
hc.terminar()
