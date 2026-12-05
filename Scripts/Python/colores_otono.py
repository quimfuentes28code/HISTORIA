"""Tine de otono las hojas de algunos arboles Megaplant de Fab.

Por que: el mapa pintado tiene en la zona de cerezos manchas rojas y amarillas, y la sabana es otonal. Los Megaplant
vienen verdes; su material de hojas (MA_Foliage_Trees) tiene el parametro "BaseColor Tint Leaves" (0,5 = sin cambio).
  arce (Norway Maple)  -> rojo      (manchas rojas de los cerezos)
  abedul (Silver Birch) -> amarillo (manchas amarillas de los cerezos)
  chopo (European Aspen) -> naranja (sabana)
Cambia las instancias de material de /Game/Megaplant_Library (no van a Git: cada PC lo hace; lo llama PrepararArboles.ps1).
Se puede repetir.
"""

import os
import sys

import unreal

sys.path.append(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

MP = "/Game/Megaplant_Library/"
# material -> (tinte de las hojas, tinte de la luz que las atraviesa)
COLORES = {
    MP + "Tree_Norway_Maple/Materials/MI_Norway_Maple_Foliage_01": ((0.95, 0.16, 0.05), (0.9, 0.2, 0.05)),
    MP + "Tree_Norway_Maple/Materials/MI_Norway_Maple_Saplings_Foliage_01": ((0.95, 0.16, 0.05), (0.9, 0.2, 0.05)),
    MP + "Tree_Silver_Birch/Materials/MI_Silver_Birch_01_Foliage": ((0.85, 0.7, 0.08), (0.8, 0.7, 0.1)),
    MP + "Tree_European_Aspen/Materials/MI_European_Aspen_Sapling_Foliage": ((0.95, 0.45, 0.05), (0.9, 0.5, 0.1)),
    MP + "Tree_European_Aspen/Materials/MI_European_Aspen_Foliage_01": ((0.95, 0.45, 0.05), (0.9, 0.5, 0.1)),
}

mel = unreal.MaterialEditingLibrary
hechos = 0
for ruta, (hoja, luz) in COLORES.items():
    mi = unreal.EditorAssetLibrary.load_asset(ruta)
    if not mi:
        hc.informar("Aviso: falta %s (anade el arbol desde Fab)" % ruta)
        continue
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor Tint Leaves", unreal.LinearColor(*hoja, 1.0))
    mel.set_material_instance_vector_parameter_value(mi, "Translucency Tint", unreal.LinearColor(*luz, 1.0))
    mel.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    hechos += 1
hc.informar("Hojas de otono: %d materiales" % hechos)
hc.terminar()
