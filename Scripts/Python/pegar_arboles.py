"""Vuelve a plantar todos los arboles y rocas del Gran Continente en el suelo real.

Por que (2026-12-06): la altura de cada arbol se calcula fuera de Unreal (Tools/arboles_mapa.py, con el PNG de
alturas) y despues el terreno ha cambiado varias veces (torres, orillas, repaso, cauces de lava); ademas Unreal
dibuja el terreno con triangulos, que no coinciden al centimetro con el PNG. Resultado: arboles flotando.
Este script, con el mapa entero cargado, llama a AArbolesCelda::PegarAlSuelo en cada trozo: rayos contra el
Landscape en el tronco y alrededor de su base; si el arbol flota, baja hasta el punto mas bajo (y se hunde un
poco); si quedo muy enterrado, sube. Los troncos invisibles de choque se mueven igual.
Hay que pasarlo despues de cualquier cambio del terreno (lo llama Tools/PrepararArboles.ps1).
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/pegar_arboles.py [-Argumentos '{"hundir": 15}']
"""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"


def main():
    a = hc.argumentos()
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    hundir = float(a.get("hundir", 15.0))
    enterrado = float(a.get("enterrado_max", 600.0))
    celdas = [c for c in hc.actores().get_all_level_actors() if isinstance(c, unreal.ArbolesCelda)]
    total = 0
    for i, c in enumerate(celdas):
        total += c.pegar_al_suelo(hundir, enterrado)
        if (i + 1) % 50 == 0:
            hc.informar("  %d de %d trozos, %d movidos" % (i + 1, len(celdas), total))
    hc.informar("Arboles y rocas replantados en el suelo: %d movidos en %d trozos" % (total, len(celdas)))
    hc.guardar_todo()


try:
    main()
except Exception as e:  # noqa: BLE001
    hc.error("Fallo: %s" % e)
hc.terminar()
