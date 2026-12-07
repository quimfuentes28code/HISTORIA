"""Despues de Tools/cordillera_volcanica.py: sube a la meseta los actores de la Aldea de los cazadores de dragones (O3).

El lugar descubrible y el letrero de O3 estaban a la altura del llano antiguo (unos 444 m); la aldea ahora esta en
la meseta de la cordillera (unos 1.000 m). Mueve en Z cada actor cuya etiqueta acabe en "_O3" con un rayo al suelo.
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/cordillera_actores.py
"""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

SUFIJOS = ("_O3",)
ALTO_SOBRE_SUELO = {"LugarDescubrible": 300.0}
# Los letreros (solo se ven en el editor) flotan 250 m sobre su asentamiento, como en gran_continente.py
ALTO_POR_PREFIJO = {"Letrero_": 25000.0}


def main():
    if not hc.abrir_mapa("/Game/GranContinente/Mapas/L_GranContinente"):
        return
    n = 0
    paquetes = []
    for a in hc.actores().get_all_level_actors():
        etiqueta = a.get_actor_label()
        if not etiqueta.endswith(SUFIJOS):
            continue
        p = a.get_actor_location()
        r = hc.trazar_suelo(p.x, p.y)
        if not r:
            hc.informar("Sin suelo bajo %s" % etiqueta)
            continue
        alto = ALTO_SOBRE_SUELO.get(a.get_class().get_name(), 0.0)
        for pre, v in ALTO_POR_PREFIJO.items():
            if etiqueta.startswith(pre):
                alto = v
        z = r[0].z + alto
        a.modify()
        a.set_actor_location(unreal.Vector(p.x, p.y, z), False, False)
        paquetes.append(a.get_package())
        hc.informar("%s: Z %.0f -> %.0f m" % (etiqueta, p.z / 100.0, z / 100.0))
        n += 1
    hc.informar("Actores movidos: %d" % n)
    if n:
        # Con World Partition el actor vive en su propio paquete: se guarda a mano por si no queda marcado
        ok = unreal.EditorLoadingAndSavingUtils.save_packages(paquetes, False)
        hc.informar("Paquetes guardados: %s (%s)" % (ok, ", ".join(str(p.get_name()) for p in paquetes)))
        hc.guardar_todo()


try:
    main()
finally:
    hc.terminar()
