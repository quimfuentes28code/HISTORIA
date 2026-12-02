"""Crea (o rehace) el mapa principal /Game/Mapas/L_Mundo con World Partition y "un archivo por actor" (OFPA).

Contenido de prueba: suelo, cielo, luz, niebla, PlayerStart y 3 lugares descubribles.
Se puede repetir: si el mapa ya existe, lo abre y solo rehace los actores con la etiqueta HISTORIA_Base.
Requiere haber compilado el C++ (usa la clase LugarDescubrible).
"""

import os
import sys

import unreal

sys.path.append(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

ETIQUETA = "HISTORIA_Base"


def crear_o_abrir_mapa():
    editor_niveles = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(hc.RUTA_MAPA):
        hc.informar("El mapa ya existe; lo abro.")
        return hc.abrir_mapa()
    unreal.EditorAssetLibrary.make_directory("/Game/Mapas")
    # is_partitioned_world=True -> World Partition. En mapas con World Partition, OFPA viene activado.
    ok = editor_niveles.new_level(hc.RUTA_MAPA, True)
    hc.informar("Mapa nuevo con World Partition: %s" % ("creado" if ok else "FALLO"))
    return ok


def comprobar_ofpa():
    mundo = hc.mundo_editor()
    try:
        # En UE 5.8 "persistent_level" no esta expuesto a Python: si falla, se mira la carpeta.
        nivel = mundo.get_editor_property("persistent_level") if mundo else None
        ofpa = nivel.get_editor_property("use_external_actors") if nivel else None
    except Exception:  # noqa: BLE001 - la propiedad puede no estar expuesta a Python
        ofpa = None
    if ofpa is None:
        hc.informar("OFPA: no se puede leer desde Python; se comprueba por la carpeta Content/__ExternalActors__.")
    else:
        hc.informar("OFPA (un archivo por actor): %s" % ("ACTIVADO" if ofpa else "DESACTIVADO"))


def crear_base():
    hc.borrar_por_etiqueta(ETIQUETA)

    # Suelo provisional: 400 x 400 m, cara superior en Z = 0.
    cubo = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube.Cube")
    suelo = hc.crear_actor(cubo, unreal.Vector(0.0, 0.0, -50.0), etiqueta=ETIQUETA, carpeta="Base", nombre="Suelo")
    if suelo:
        suelo.set_actor_scale3d(unreal.Vector(400.0, 400.0, 1.0))

    # Unas colinas para probar el salto y el planeo.
    esfera = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Sphere.Sphere")
    for i, (x, y, escala) in enumerate([(4000.0, 2000.0, 30.0), (-5000.0, -3000.0, 45.0), (1500.0, -6000.0, 20.0)]):
        colina = hc.crear_actor(esfera, unreal.Vector(x, y, -escala * 20.0), etiqueta=ETIQUETA, carpeta="Base/Colinas",
                                nombre="Colina_%d" % (i + 1))
        if colina:
            colina.set_actor_scale3d(unreal.Vector(escala, escala, escala * 0.6))

    # Iluminacion y cielo.
    sol = hc.crear_actor(unreal.DirectionalLight, unreal.Vector(0.0, 0.0, 1000.0),
                         unreal.Rotator(roll=0.0, pitch=-40.0, yaw=-30.0), ETIQUETA, "Base/Cielo", "Sol")
    if sol:
        luz = sol.get_component_by_class(unreal.DirectionalLightComponent)
        luz.set_editor_property("intensity", 10.0)
        luz.set_editor_property("atmosphere_sun_light", True)
        luz.set_mobility(unreal.ComponentMobility.MOVABLE)

    hc.crear_actor(unreal.SkyAtmosphere, unreal.Vector(0.0, 0.0, 0.0), etiqueta=ETIQUETA, carpeta="Base/Cielo", nombre="Atmosfera")

    cielo = hc.crear_actor(unreal.SkyLight, unreal.Vector(0.0, 0.0, 500.0), etiqueta=ETIQUETA, carpeta="Base/Cielo", nombre="LuzCielo")
    if cielo:
        comp = cielo.get_component_by_class(unreal.SkyLightComponent)
        comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        comp.set_editor_property("real_time_capture", True)

    hc.crear_actor(unreal.ExponentialHeightFog, unreal.Vector(0.0, 0.0, 0.0), etiqueta=ETIQUETA, carpeta="Base/Cielo", nombre="Niebla")
    hc.crear_actor(unreal.VolumetricCloud, unreal.Vector(0.0, 0.0, 0.0), etiqueta=ETIQUETA, carpeta="Base/Cielo", nombre="Nubes")

    # Punto de salida del jugador.
    hc.crear_actor(unreal.PlayerStart, unreal.Vector(0.0, 0.0, 120.0), etiqueta=ETIQUETA, carpeta="Base", nombre="PlayerStart")

    # Lugares de prueba (nombres provisionales).
    clase_lugar = hc.clase_cpp("LugarDescubrible")
    if clase_lugar:
        for ident, nombre, x, y in [("piedra_antigua", "Piedra Antigua", 4000.0, 2000.0),
                                    ("mirador_sur", "Mirador del Sur", -5000.0, -3000.0),
                                    ("claro_bosque", "Claro del Bosque", 1500.0, 6000.0)]:
            suelo_xy = hc.trazar_suelo(x, y)
            z = suelo_xy[0].z if suelo_xy else 0.0
            lugar = hc.crear_actor(clase_lugar, unreal.Vector(x, y, z + 100.0), etiqueta=ETIQUETA, carpeta="Lugares", nombre="Lugar_" + ident)
            if lugar:
                lugar.set_editor_property("id", unreal.Name(ident))
                lugar.set_editor_property("nombre", unreal.Text(nombre))
                # rerun_construction_scripts no existe en Python para actores C++:
                # ponemos el rotulo a mano (BeginPlay lo vuelve a poner al jugar).
                rotulo = lugar.get_component_by_class(unreal.TextRenderComponent)
                if rotulo:
                    rotulo.set_text(unreal.Text(nombre))
    hc.informar("Actores base creados.")


def main():
    if not crear_o_abrir_mapa():
        hc.error("No se pudo crear ni abrir el mapa.")
        return
    crear_base()
    comprobar_ofpa()
    hc.guardar_todo()
    ruta_externos = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), "__ExternalActors__")
    hc.informar("Carpeta de actores externos (OFPA): %s" % ("existe" if os.path.isdir(ruta_externos) else "NO existe"))


main()
hc.terminar()
