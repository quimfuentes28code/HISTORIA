"""Lista los huecos de material de cada malla de una carpeta (para revisar importaciones).

Argumentos (JSON): {"carpetas": ["/Game/Assets/PolyHaven/fir_tree_01"]}
"""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

for carpeta in hc.argumentos().get("carpetas", []):
    for m in hc.mallas_en_carpeta(carpeta):
        nan = m.get_editor_property("nanite_settings").enabled
        hc.informar("%s  (Nanite %s, LODs %d)" % (m.get_name(), nan, m.get_num_lods()))
        for i, sm in enumerate(m.get_editor_property("static_materials")):
            mi = sm.get_editor_property("material_interface")
            hc.informar("   [%d] %s -> %s" % (i, sm.get_editor_property("material_slot_name"), mi.get_path_name() if mi else "-"))
        try:
            hc.informar("   secciones LOD0: %d" % m.get_num_sections(0))
        except Exception:  # noqa: BLE001
            pass
hc.terminar()
