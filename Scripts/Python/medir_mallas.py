"""Escribe la altura (en metros) de cada malla de una carpeta, para revisar la escala de lo importado.

Argumentos (JSON): {"carpetas": ["/Game/Assets/PolyHaven"]}
"""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

for carpeta in hc.argumentos().get("carpetas", ["/Game/Assets/PolyHaven"]):
    for m in hc.mallas_en_carpeta(carpeta):
        caja = m.get_bounding_box()
        alto = (caja.max.z - caja.min.z) / 100.0
        ancho = max(caja.max.x - caja.min.x, caja.max.y - caja.min.y) / 100.0
        hc.informar("%-70s alto %7.2f m  ancho %7.2f m" % (m.get_path_name().split(".")[0], alto, ancho))
hc.terminar()
