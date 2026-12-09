"""Rellena DA_Fauna: que animales viven en cada bioma, en que grupos y a que hora (los mueve AFaunaSalvaje).

Los modelos son de packs gratuitos de Fab que ya usa el proyecto (Animal Variety Pack, African Animals Pack, Arapaima Gigas).
No van en Git: si en un PC falta alguno, esas especies no salen y el juego sigue igual.
La velocidad propia de cada animacion se mide en su version "_RM" (la que avanza), para que las patas no patinen.

Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/naturaleza_fauna.py -Modo Commandlet
"""

import os
import re
import sys

import unreal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402
from naturaleza_comun import DATOS, EAL, activo, biomas, instancia  # noqa: E402

AVP, AAP = "/Game/AnimalVarietyPack", "/Game/AfricanAnimalsPack"
T, H = unreal.TipoAnimal, unreal.Habito

# Como se llama cada accion en los packs (la primera que encaje; en quieto y comer, todas)
BUSCAR = dict(quieto=r"Idle(Breathe|LookAround|Chew|Scratch\w*|StretchWings)?\d?$", comer=r"(IdleGraze|GrazeOnce|LookAroundAndEat|LookAroundEat|EatSomething|IdleEat\w*|IdleLookForFood|Sniff\w*)$",
              andar=r"_Walk$", correr=r"_(Run|Gallop)$", tumbarse=r"_GoToRest$", tumbado=r"_(Idle)?Rest(ing)?\d?$", dormido=r"_(Idle)?Sleep(ing)?$",
              levantarse=r"_(Rest(ing)?To)?GoBackUp$", llamada=r"_(Idle)?(Howl|Roar)\w*$")

# grupos por km2 en cada bioma
ESPECIES = [
    dict(n="ciervo", malla=AVP + "/DeerStagAndDoe/Meshes/SK_DeerStag", pre="DeerStag", tipo=T.HERBIVORO, habito=H.CREPUSCULAR, grupo=(1, 1), alerta=5000,
         huida=2400, cuerpo=42, vel=(125, 1050), sonido="ciervo", b={}),
    dict(n="cierva", malla=AVP + "/DeerStagAndDoe/Meshes/SK_DeerDoe", pre="DeerDoe", tipo=T.HERBIVORO, habito=H.CREPUSCULAR, grupo=(3, 6), jefe="ciervo",
         alerta=5000, huida=2400, cuerpo=38, vel=(120, 1000), orilla=0,
         b=dict(bosque_este=5, pradera_este=4, cerezos=4, pinar=4, taiga=3, llanura_oeste=3, montana_oeste=2.5, llanura_nevada=1.2, colgante=2, islas=1.5)),
    dict(n="zorro", malla=AVP + "/Fox/Meshes/SK_Fox", pre="Fox", tipo=T.DEPREDADOR, habito=H.CREPUSCULAR, grupo=(1, 2), alerta=3500, huida=1600, cuerpo=20,
         vel=(95, 750), sonido="zorro",
         b=dict(bosque_este=3, pradera_este=2.5, cerezos=2.5, pinar=2, taiga=2, llanura_nevada=2, llanura_oeste=2, montana_oeste=1.5, desierto=0.8, canon=0.8, colgante=1)),
    dict(n="jabali", malla=AVP + "/Pig/Meshes/SK_Pig", pre="Pig", tipo=T.HERBIVORO, habito=H.CREPUSCULAR, grupo=(3, 6), alerta=3000, huida=1500, cuerpo=34,
         vel=(90, 620), tinte=((0.16, 0.12, 0.09), 0.15),
         b=dict(bosque_este=3.5, cerezos=2, colgante=2.5, jungla=3, pantano=2, pradera_este=1, bosque_muerto=1)),
    dict(n="lobo", malla=AVP + "/Wolf/Meshes/SK_Wolf", pre="Wolf", tipo=T.DEPREDADOR, habito=H.NOCTURNO, grupo=(3, 5), alerta=4500, huida=1500, cuerpo=30,
         vel=(130, 950), sonido="lobo",
         b=dict(pinar=2.2, taiga=2.4, llanura_nevada=2, cordillera=1, bosque_este=0.8, montana_oeste=1, glaciar=0.5, bosque_muerto=1.2)),
    dict(n="cebra", malla=AAP + "/Zebra/Meshes/SK_Zebra", pre="Zebra", tipo=T.HERBIVORO, habito=H.DIURNO, grupo=(4, 9), alerta=5500, huida=2600, cuerpo=45,
         vel=(130, 1100), b=dict(sabana=6)),
    dict(n="elefante", malla=AAP + "/Elephant/Meshes/SK_ElephantTusksMedium", pre="Elephant", tipo=T.GIGANTE, habito=H.SIEMPRE, grupo=(2, 4), alerta=0, huida=1300,
         cuerpo=130, vel=(130, 420), b=dict(sabana=2.5, jungla=0.8)),
    dict(n="rinoceronte", malla=AAP + "/Rhinoceros/Meshes/SK_Rhinoceros", pre="Rhinoceros", tipo=T.GIGANTE, habito=H.DIURNO, grupo=(1, 2), alerta=0, huida=1100,
         cuerpo=85, vel=(110, 600), b=dict(sabana=2)),
    dict(n="hipopotamo", malla=AAP + "/Hippopotamus/Meshes/SK_Hippopotamus", pre="Hippopotamus", tipo=T.GIGANTE, habito=H.SIEMPRE, grupo=(2, 4), alerta=0, huida=900,
         cuerpo=80, vel=(90, 450), orilla=1, b=dict(sabana=6, pantano=2.5, jungla=2)),
    dict(n="leon", malla=AAP + "/LionAndLioness/Meshes/SK_Lion_LOD0", pre="Lion", tipo=T.DEPREDADOR, habito=H.SIEMPRE, grupo=(1, 1), alerta=3500, huida=900, cuerpo=42,
         vel=(120, 900), b={}),
    dict(n="leona", malla=AAP + "/LionAndLioness/Meshes/SK_Lioness_LOD0", pre="Lion", tipo=T.DEPREDADOR, habito=H.SIEMPRE, grupo=(3, 5), jefe="leon", alerta=3500, huida=900,
         cuerpo=38, vel=(120, 1000), b=dict(sabana=1.8)),
    dict(n="cocodrilo", malla=AAP + "/Crocodile/Meshes/SK_Crocodile", pre="Crocodile", tipo=T.REPTIL, habito=H.SIEMPRE, grupo=(1, 3), alerta=0, huida=0, cuerpo=45,
         vel=(60, 120), orilla=1, sonido="caiman", b=dict(pantano=9, jungla=4, sabana=4)),
    # Aves: todas con el cuervo del pack, con su color y su tamano
    dict(n="cuervo", malla=AVP + "/Crow/Meshes/SK_Crow", pre="Crow", tipo=T.AVE, habito=H.DIURNO, grupo=(3, 7), alerta=0, huida=1100, cuerpo=12, vel=(35, 850), sonido="cuervo",
         b=dict(bosque_muerto=8, pinar=4, taiga=4, llanura_nevada=3, canon=3, volcanico=2, llanura_oeste=3, montana_oeste=3, cordillera=1.5)),
    dict(n="paloma", malla=AVP + "/Crow/Meshes/SK_Crow", pre="Crow", tipo=T.AVE, habito=H.DIURNO, grupo=(5, 10), alerta=0, huida=1000, cuerpo=10, vel=(30, 800), escala=0.72,
         tinte=((0.42, 0.42, 0.46), 0.0), sonido="gorrion",
         b=dict(bosque_este=7, pradera_este=8, cerezos=7, llanura_oeste=6, sabana=5, colgante=5, jungla=4, islas=5)),
    dict(n="gaviota", malla=AVP + "/Crow/Meshes/SK_Crow", pre="Crow", tipo=T.AVE, habito=H.DIURNO, grupo=(4, 9), alerta=0, huida=1200, cuerpo=12, vel=(35, 850), escala=1.05,
         tinte=((0.82, 0.83, 0.85), 0.0), orilla=0.9, sonido="aguila_pescadora",
         b=dict(islas=18, pradera_este=12, llanura_oeste=12, bosque_este=10, sabana=8, llanura_nevada=6, taiga=6, desierto=6, montana_oeste=8, pantano=5, cerezos=8)),
    dict(n="aguila", malla=AVP + "/Crow/Meshes/SK_Crow", pre="Crow", tipo=T.RAPAZ, habito=H.DIURNO, grupo=(1, 2), alerta=0, huida=0, cuerpo=30, vel=(100, 1300), escala=2.5,
         tinte=((0.17, 0.10, 0.05), 0.0), sonido="aguila",
         b=dict(montana_oeste=3, cordillera=2.5, canon=3, desierto=1.5, taiga=1.5, llanura_nevada=1, pradera_este=1.2, llanura_oeste=1.5, sabana=2.5, glaciar=1, islas=1)),
    dict(n="arapaima", malla="/Game/Arapaima_Gigas/Arapaima/SK_Arapaima", pre="Arapaima", tipo=T.PEZ, habito=H.SIEMPRE, grupo=(4, 9), alerta=0, huida=350, cuerpo=15,
         vel=(70, 420), escala=0.42, var=0.35, anims=dict(andar="/Game/Arapaima_Gigas/Arapaima/Animations/A_Arapaima_Swim"), b=dict(pantano=25, islas=10, jungla=15)),
]


def velocidad(ruta):
    """cm/s a los que avanza la version con movimiento propio (_RM) de una animacion; 0 si no la hay."""
    rm = ruta + "_RM"
    if not EAL.does_asset_exist(rm):
        return 0.0
    s = EAL.load_asset(rm)
    dur = s.get_play_length()
    mejor = 0.0
    for hueso in list(unreal.AnimationLibrary.get_animation_track_names(s))[:3]:
        a = unreal.AnimationLibrary.get_bone_pose_for_time(s, hueso, 0.0, False).translation
        b = unreal.AnimationLibrary.get_bone_pose_for_time(s, hueso, dur, False).translation
        mejor = max(mejor, ((b.x - a.x) ** 2 + (b.y - a.y) ** 2 + (b.z - a.z) ** 2) ** 0.5 / max(dur, 0.01))
    return mejor


def animaciones(e):
    if "anims" in e:
        return {k: [v] for k, v in e["anims"].items()}
    carpeta = e["malla"].rsplit("/", 2)[0] + "/Animations"
    nombres = sorted({r.split(".")[0] for r in EAL.list_assets(carpeta, recursive=False)})
    nombres = [r for r in nombres if re.search(r"_%s_" % e["pre"], r) and not r.endswith("_RM")]
    sal = {}
    for k, patron in BUSCAR.items():
        sal[k] = [r for r in nombres if re.search(patron, r)]
    if e["pre"] == "Crow":
        sal.update(volar=[carpeta + "/ANIM_Crow_Fly"], planear=[carpeta + "/ANIM_Crow_Glide"], tumbado=[], correr=[])
    if e["pre"] == "Crocodile":
        sal["quieto"] = [r for r in nombres if re.search(r"Idle(Rest\d)?$", r)]
        sal["tumbado"] = []
    return sal


def material(e):
    """Color propio (jabali, paloma, gaviota, aguila): una instancia del material del pack, si lo permite, o un material liso."""
    if "tinte" not in e:
        return None
    color, conserva = e["tinte"]
    sk = EAL.load_asset(e["malla"])
    if not sk:
        return None
    original = sk.get_editor_property("materials")[0].get_editor_property("material_interface")
    tex = None
    for d in unreal.MaterialEditingLibrary.get_texture_parameter_names(original):
        t = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(original, d) if isinstance(original, unreal.MaterialInstanceConstant) else None
        if t and re.search(r"(BaseColor|Albedo|Diffuse|_D$|_BC|Color)", t.get_name(), re.I):
            tex = t
    padre = EAL.load_asset("/Game/Naturaleza/Materiales/M_Pelaje")
    return instancia("MI_Animal_" + e["n"], padre, dict(Conserva=conserva), dict(Tinte=color), dict(Color=tex) if tex else None)


def main():
    da = activo(DATOS + "/DA_Fauna", unreal.DatosFauna, None) if EAL.does_asset_exist(DATOS + "/DA_Fauna") else None
    if not da:
        f = unreal.DataAssetFactory()
        f.set_editor_property("data_asset_class", unreal.DatosFauna)
        da = activo(DATOS + "/DA_Fauna", unreal.DatosFauna, f)
    lista = []
    for e in ESPECIES:
        if not EAL.does_asset_exist(e["malla"]):
            hc.error("Falta %s: no se puede medir %s" % (e["malla"], e["n"]))
            continue
        a = animaciones(e)
        s = unreal.EspecieAnimal()
        pon = s.set_editor_property
        pon("nombre", e["n"])
        pon("tipo", e["tipo"])
        pon("habito", e["habito"])
        pon("jefe", e.get("jefe", "None"))
        pon("malla", EAL.load_asset(e["malla"]))
        m = material(e)
        if m:
            pon("material", m)
        for k in ("quieto", "comer"):
            pon(k, [EAL.load_asset(r) for r in a.get(k, [])])
        for k in ("andar", "correr", "tumbarse", "tumbado", "dormido", "levantarse", "llamada", "volar", "planear"):
            if a.get(k):
                pon(k, EAL.load_asset(a[k][0]))
        va = velocidad(a["andar"][0]) if a.get("andar") else 0
        vc = velocidad(a["correr"][0]) if a.get("correr") else 0
        esc = e.get("escala", 1.0)
        pon("escala", esc)
        pon("variacion", e.get("var", 0.08))
        pon("vel_andar", float(va * esc if va > 20 else e["vel"][0]))
        pon("vel_correr", float(vc * esc if vc > 100 else e["vel"][1]))
        pon("anim_andar", float(va if va > 20 else e["vel"][0] / esc))
        pon("anim_correr", float(vc if vc > 100 else e["vel"][1] / esc))
        pon("grupo_min", e["grupo"][0])
        pon("grupo_max", e["grupo"][1])
        pon("alerta", float(e["alerta"]))
        pon("huida", float(e["huida"]))
        pon("cuerpo", float(e["cuerpo"]))
        pon("biomas", biomas(**e["b"]) if e["b"] else [])
        pon("orilla", float(e.get("orilla", 0)))
        pon("sonido", e.get("sonido", ""))
        lista.append(s)
        caja = EAL.load_asset(e["malla"]).get_bounds().box_extent
        hc.informar("%-12s andar %.0f correr %.0f  medidas %.0f x %.0f x %.0f  %s" % (
            e["n"], va, vc, caja.x * 2, caja.y * 2, caja.z * 2, {k: [x.rsplit("_", 1)[1] for x in v] for k, v in a.items() if v}))
    da.set_editor_property("especies", lista)
    EAL.save_loaded_asset(da, only_if_is_dirty=False)
    hc.informar("DA_Fauna: %d especies" % len(lista))


main()
hc.terminar()
