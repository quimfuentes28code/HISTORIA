"""Vuelve a plantar todos los arboles y rocas del Gran Continente en el suelo real.

Por que (2026-12-06): la altura de cada arbol se calcula fuera de Unreal (Tools/arboles_mapa.py, con el PNG de
alturas) y despues el terreno ha cambiado varias veces (torres, orillas, repaso, cauces de lava); ademas Unreal
dibuja el terreno con triangulos, que no coinciden al centimetro con el PNG. Resultado: arboles flotando.
Este script, con el mapa entero cargado, llama a AArbolesCelda::PegarAlSuelo en cada trozo: rayos contra el
Landscape en el tronco y alrededor de su base; si el arbol flota, baja hasta el punto mas bajo (y se hunde un
poco); si quedo muy enterrado, sube. Los troncos invisibles de choque se mueven igual.
Hay que pasarlo despues de cualquier cambio del terreno (lo llama Tools/PrepararArboles.ps1).
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/pegar_arboles.py [-Argumentos '{"hundir": 15}']
Con {"json": "pagoda_terreno.json"} solo repasa los trozos del rectangulo de ese archivo (tras copiar_alturas.py).
Con {"solo_quitar": true} solo quita los arboles que estan dentro del agua (estrecho y poza).
"""

import json
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
ESTRECHO = ((2236000.0, 330000.0), (2364000.0, 402000.0))   # esquinas X, Y en cm
POZA = ((1730500.0, -60500.0), (1810000.0, 6600.0))            # poza de la cascada (agua a +55 m)


def main():
    a = hc.argumentos()
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    hundir = float(a.get("hundir", 15.0))
    enterrado = float(a.get("enterrado_max", 600.0))
    celdas = [c for c in hc.actores().get_all_level_actors() if isinstance(c, unreal.ArbolesCelda)]
    if a.get("json"):
        with open(os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado", a["json"]), encoding="utf-8") as f:
            r = json.load(f)["rectangulo"]
        land = next(x for x in hc.actores().get_all_level_actors() if type(x) is unreal.Landscape)
        o, e = land.get_actor_location(), land.get_actor_scale3d()
        x0, y0, x1, y1 = o.x + r[0] * e.x, o.y + r[1] * e.y, o.x + r[2] * e.x, o.y + r[3] * e.y
        dentro = []
        for c in celdas:
            p, m = c.get_actor_bounds(False)
            if p.x + m.x > x0 and p.x - m.x < x1 and p.y + m.y > y0 and p.y - m.y < y1:
                dentro.append(c)
        celdas = dentro
        enterrado = float(a.get("enterrado_max", 150.0))
    total = 0
    for i, c in enumerate([] if a.get("solo_quitar") else celdas):
        total += c.pegar_al_suelo(hundir, enterrado)
        if (i + 1) % 50 == 0:
            hc.informar("  %d de %d trozos, %d movidos" % (i + 1, len(celdas), total))
    hc.informar("Arboles y rocas replantados en el suelo: %d movidos en %d trozos" % (total, len(celdas)))
    # Estrecho de las Ciudades Gemelas (Tools/repaso_terreno.py): fuera los arboles que quedan bajo el mar
    quitados = sum(c.quitar_bajo_altura(unreal.Vector2D(*ESTRECHO[0]), unreal.Vector2D(*ESTRECHO[1]), 150.0) for c in celdas)
    hc.informar("Arboles quitados del estrecho: %d" % quitados)
    quitados = sum(c.quitar_bajo_altura(unreal.Vector2D(*POZA[0]), unreal.Vector2D(*POZA[1]), 5520.0) for c in celdas)
    hc.informar("Arboles quitados de la poza: %d" % quitados)
    hc.guardar_todo()


try:
    main()
except Exception as e:  # noqa: BLE001
    hc.error("Fallo: %s" % e)
hc.terminar()
