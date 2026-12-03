"""Ambiente del Gran Continente: luz de sol calida y baja, bruma en la distancia, niebla volumetrica
y un "color de cine" (postproceso). Se puede repetir: ajusta los actores del cielo que ya existen
y rehace el volumen de postproceso (etiqueta HISTORIA_Ambiente).

Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/ambiente.py
"""

import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402

MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
ETIQUETA = "HISTORIA_Ambiente"


def poner(obj, **valores):
    for k, v in valores.items():
        try:
            obj.set_editor_property(k, v)
        except Exception as e:  # noqa: BLE001
            hc.informar("  (sin %s: %s)" % (k, e))


def buscar(clase):
    return [a for a in hc.actores().get_all_level_actors() if isinstance(a, clase)]


def main():
    if not hc.abrir_mapa(MAPA):
        return
    # Sol: mas bajo (sombras largas) y algo calido
    for sol in buscar(unreal.DirectionalLight):
        sol.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-24.0, yaw=-55.0), False)
        luz = sol.get_component_by_class(unreal.DirectionalLightComponent)
        poner(luz, intensity=8.5, light_color=unreal.Color(r=255, g=236, b=210, a=255),
              cast_cloud_shadows=True, enable_light_shaft_bloom=True, bloom_scale=0.15)
    # Atmosfera: mas bruma (las montanas lejanas se ven azuladas y lejanas de verdad)
    for at in buscar(unreal.SkyAtmosphere):
        comp = at.get_component_by_class(unreal.SkyAtmosphereComponent)
        poner(comp, mie_scattering_scale=0.0065, aerial_pespective_view_distance_scale=1.6)
    for cielo in buscar(unreal.SkyLight):
        poner(cielo.get_component_by_class(unreal.SkyLightComponent), intensity=1.1)
    # Niebla: densa en los valles, bruma suave en lo alto, y niebla volumetrica (rayos de luz entre los arboles)
    for n in buscar(unreal.ExponentialHeightFog):
        comp = n.get_component_by_class(unreal.ExponentialHeightFogComponent)
        segunda = unreal.ExponentialHeightFogData()
        poner(segunda, fog_density=0.006, fog_height_falloff=0.02, fog_height_offset=0.0)
        poner(comp, fog_density=0.02, fog_height_falloff=0.12, start_distance=2500.0, second_fog_data=segunda,
              enable_volumetric_fog=True, volumetric_fog_scattering_distribution=0.6, volumetric_fog_extinction_scale=0.6,
              volumetric_fog_distance=8000.0)
    # Postproceso: un solo volumen que vale para todo el mapa
    hc.borrar_por_etiqueta(ETIQUETA)
    pp = hc.crear_actor(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), None, ETIQUETA, "Cielo", "ColorDeCine")
    pp.set_editor_property("unbound", True)
    try:
        pp.set_editor_property("is_spatially_loaded", False)
    except Exception:  # noqa: BLE001
        pass
    s = pp.get_editor_property("settings")
    ajustes = dict(
        bloom_intensity=0.5,
        auto_exposure_bias=0.3,
        vignette_intensity=0.35,
        film_grain_intensity=0.06,
        white_temp=6000.0,
        color_saturation=unreal.Vector4(1.0, 1.0, 1.0, 1.05),
        color_contrast=unreal.Vector4(1.0, 1.0, 1.0, 1.06),
        ambient_occlusion_intensity=0.65,
    )
    for k, v in ajustes.items():
        try:
            s.set_editor_property("override_" + k, True)
            s.set_editor_property(k, v)
        except Exception as e:  # noqa: BLE001
            hc.informar("  (postproceso sin %s: %s)" % (k, e))
    pp.set_editor_property("settings", s)
    hc.informar("Ambiente listo: sol, bruma, niebla volumetrica y color de cine")
    hc.guardar_todo()


main()
hc.terminar()
