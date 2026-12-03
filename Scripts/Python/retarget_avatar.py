"""Pasa las animaciones del maniqui de Epic (Quinn) al avatar de VRoid con el IK Retargeter de Unreal.

Crea en la carpeta del avatar:
  - IK_Maniqui y IK_<nombre>: definen las "cadenas" de huesos (columna, brazos, piernas, dedos...);
  - RTG_Maniqui_a_<nombre>: dice que cadena del maniqui mueve cada cadena del avatar;
  - Anims/: copia de ABP_Unarmed y sus animaciones, ya adaptadas al esqueleto del avatar.
Argumentos (JSON, opcionales): {"carpeta": "/Game/Personajes/ElCreadorMK", "nombre": "el_creador_mk"}
Se puede repetir: borra y rehace todo lo anterior.
"""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

MANIQUI = "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple"
ABP_MANIQUI = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"

# Cadenas de un avatar de VRoid (huesos J_Bip_*), con los mismos nombres que usa Unreal para el maniqui.
CADENAS_VROID = [
    ("Spine", "J_Bip_C_Spine", "J_Bip_C_UpperChest"),
    ("Neck", "J_Bip_C_Neck", "J_Bip_C_Neck"),
    ("Head", "J_Bip_C_Head", "J_Bip_C_Head"),
]
for lado, L in (("Left", "L"), ("Right", "R")):
    CADENAS_VROID += [
        (lado + "Clavicle", "J_Bip_%s_Shoulder" % L, "J_Bip_%s_Shoulder" % L),
        (lado + "Arm", "J_Bip_%s_UpperArm" % L, "J_Bip_%s_Hand" % L),
        (lado + "Leg", "J_Bip_%s_UpperLeg" % L, "J_Bip_%s_ToeBase" % L),
        (lado + "Thumb", "J_Bip_%s_Thumb1" % L, "J_Bip_%s_Thumb3" % L),
        (lado + "Index", "J_Bip_%s_Index1" % L, "J_Bip_%s_Index3" % L),
        (lado + "Middle", "J_Bip_%s_Middle1" % L, "J_Bip_%s_Middle3" % L),
        (lado + "Ring", "J_Bip_%s_Ring1" % L, "J_Bip_%s_Ring3" % L),
        (lado + "Pinky", "J_Bip_%s_Little1" % L, "J_Bip_%s_Little3" % L),
    ]


def borrar(ruta):
    if unreal.EditorAssetLibrary.does_asset_exist(ruta):
        unreal.EditorAssetLibrary.delete_asset(ruta)


def crear_rig(carpeta, nombre, malla, cadenas_manual=None):
    borrar("%s/%s" % (carpeta, nombre))
    rig = unreal.IKRigDefinitionFactory.create_new_ik_rig_asset(carpeta, nombre)
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(malla)
    if cadenas_manual is None:
        if not c.apply_auto_generated_retarget_definition():
            hc.error("%s: Unreal no reconoce el esqueleto" % nombre)
    else:
        c.set_retarget_root("J_Bip_C_Hips")
        for cadena, inicio, fin in cadenas_manual:
            c.add_retarget_chain(cadena, inicio, fin, "")
    nombres = [str(ch.chain_name) for ch in c.get_retarget_chains()]
    hc.informar("%s: raiz=%s cadenas=%s" % (nombre, c.get_retarget_root(), nombres))
    unreal.EditorAssetLibrary.save_loaded_asset(rig, only_if_is_dirty=False)
    return rig


def main():
    a = hc.argumentos()
    carpeta = a.get("carpeta", "/Game/Personajes/ElCreadorMK")
    nombre = a.get("nombre", "el_creador_mk")
    maniqui = unreal.load_asset(MANIQUI)
    avatar = unreal.load_asset("%s/SK_%s" % (carpeta, nombre))
    if not maniqui or not avatar:
        hc.error("Falta el maniqui o el avatar")
        return

    rig_maniqui = crear_rig(carpeta, "IK_Maniqui", maniqui)
    rig_avatar = crear_rig(carpeta, "IK_" + nombre, avatar, CADENAS_VROID)

    ruta_rtg = "%s/RTG_Maniqui_a_%s" % (carpeta, nombre)
    borrar(ruta_rtg)
    herramientas = unreal.AssetToolsHelpers.get_asset_tools()
    rtg = herramientas.create_asset("RTG_Maniqui_a_" + nombre, carpeta, unreal.IKRetargeter, unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, rig_maniqui)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, rig_avatar)
    rc.add_default_ops()
    rc.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.SOURCE, rig_maniqui)
    rc.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, rig_avatar)
    rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    # El avatar de VRoid esta en pose de T y el maniqui en pose de A: se alinea el avatar al maniqui.
    rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET, unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN)
    for i in range(rc.get_num_retarget_ops()):
        hc.informar("  op %d: %s" % (i, rc.get_op_name(i)))
    unreal.EditorAssetLibrary.save_loaded_asset(rtg, only_if_is_dirty=False)
    hc.informar("Retargeter: %s" % ruta_rtg)

    # Copia ABP_Unarmed y sus animaciones al esqueleto del avatar.
    destino_anims = "%s/Anims" % carpeta
    if unreal.EditorAssetLibrary.does_directory_exist(destino_anims):
        unreal.EditorAssetLibrary.delete_directory(destino_anims)
    datos = [unreal.EditorAssetLibrary.find_asset_data(ABP_MANIQUI)]
    nuevos = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        datos, maniqui, avatar, rtg, "", "", "", "", destino_anims, False, True, True)
    for d in nuevos:
        hc.informar("  copiado: %s" % d.package_name)
    unreal.EditorAssetLibrary.save_directory(destino_anims, only_if_is_dirty=False, recursive=True)
    hc.informar("Animaciones del avatar en %s (%d assets)" % (destino_anims, len(nuevos)))


main()
hc.terminar()
