"""Escarcha en las coniferas del norte: los abetos (Norway Spruce) y pinos (Baltic Pine) de Fab se ven nevados.

Esos dos arboles solo se plantan en zonas frias (pinar del norte, taiga, cordillera y llanura nevada), asi que se
cambian sus materiales de hojas: aguja mucho mas clara y azulada, como cubierta de nieve y escarcha.
El material de Fab (MA_Foliage_Trees) no trae capa de nieve: se usa "BaseColor Tint Leaves" (0,5 = sin cambio).
Cambia instancias de /Game/Megaplant_Library (no van a Git: cada PC lo hace; lo llama PrepararArboles.ps1).
Argumentos (JSON, opcionales): {"tinte": [r, g, b]}. Se puede repetir.
"""

import os
import sys

import unreal

sys.path.append(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

MP = "/Game/Megaplant_Library/"
MATERIALES = [
    MP + "Tree_Norway_Spruce/Materials/MI_Norway_Spruce_Foliage_01",
    MP + "Tree_Baltic_Pine/Materials/MI_Baltic_Pine_01_Foliage",
]

a = hc.argumentos()
tinte = a.get("tinte", [1.0, 1.05, 1.12])
mel = unreal.MaterialEditingLibrary
hechos = 0
for ruta in MATERIALES:
    mi = unreal.EditorAssetLibrary.load_asset(ruta)
    if not mi:
        hc.informar("Aviso: falta %s (anade el arbol desde Fab)" % ruta)
        continue
    color = unreal.LinearColor(tinte[0], tinte[1], tinte[2], 1.0)
    for p in ("BaseColor Tint Leaves", "BaseColor Tint Leaf Backside"):
        mel.set_material_instance_vector_parameter_value(mi, p, color)
    mel.set_material_instance_vector_parameter_value(mi, "Translucency Tint", unreal.LinearColor(0.8, 0.85, 0.9, 1.0))
    mel.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    hechos += 1
hc.informar("Coniferas con escarcha: %d materiales (tinte %s)" % (hechos, tinte))
hc.terminar()
