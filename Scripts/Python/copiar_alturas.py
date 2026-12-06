"""Copia al landscape de L_GranContinente las alturas de un rectangulo del PNG de alturas.

Argumentos (JSON): {"json": "torres.json"}  (archivo de SourceAssets/GranContinente/generado con "rectangulo")
                o  {"rectangulo": [x0, y0, x1, y1]}  (en vertices)
Lo usa, por ejemplo, Tools/suavizar_torres.py (acantilados de la zona de los cerezos).
"""

import json
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
PNG = os.path.join(GEN, "GranContinente_Alturas_6351x4827.png")


def main():
    a = hc.argumentos()
    r = a.get("rectangulo")
    if not r and a.get("json"):
        with open(os.path.join(GEN, a["json"]), encoding="utf-8") as f:
            r = json.load(f)["rectangulo"]
    if not r:
        hc.error("Falta el rectangulo")
        return
    if not hc.abrir_mapa("/Game/GranContinente/Mapas/L_GranContinente"):
        return
    land = next((x for x in hc.actores().get_all_level_actors() if isinstance(x, unreal.Landscape)), None)
    ok = unreal.HerramientasEditor.copiar_alturas_desde_png(land, PNG, r[0], r[1], r[2], r[3])
    hc.informar("Alturas copiadas %s: %s" % (r, ok))
    hc.guardar_todo()


try:
    main()
except Exception as e:  # noqa: BLE001
    hc.error("Fallo: %s" % e)
hc.terminar()
