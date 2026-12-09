"""Importa los sonidos de la naturaleza (SourceAssets/Sonidos/Naturaleza, Tools/descargar_sonidos.py) en /Game/Naturaleza/Sonidos.

Los fondos (B_*) se repiten y se leen del disco poco a poco; los sueltos (P_*) son cortos. Se puede repetir.
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/naturaleza_sonidos.py -Modo Commandlet
"""

import os
import sys

import unreal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402
from naturaleza_comun import EAL, HERR, RAIZ, SONIDOS  # noqa: E402

ORIGEN = os.path.join(RAIZ, "SourceAssets", "Sonidos", "Naturaleza")


def main():
    archivos = sorted(f for f in os.listdir(ORIGEN) if f.endswith(".wav"))
    tareas = []
    for f in archivos:
        t = unreal.AssetImportTask()
        t.filename = os.path.join(ORIGEN, f)
        t.destination_path = SONIDOS
        t.destination_name = f[:-4]
        t.automated = True
        t.replace_existing = True
        t.save = False
        tareas.append(t)
    HERR.import_asset_tasks(tareas)
    bien = 0
    for f in archivos:
        s = EAL.load_asset("%s/%s" % (SONIDOS, f[:-4]))
        if not s:
            hc.error("No se importo " + f)
            continue
        fondo = f.startswith("B_")
        s.set_editor_property("looping", fondo)
        s.set_editor_property("compression_quality", 45 if fondo else 55)
        if fondo:
            s.set_editor_property("loading_behavior", unreal.SoundWaveLoadingBehavior.LOAD_ON_DEMAND)
        EAL.save_loaded_asset(s, only_if_is_dirty=False)
        bien += 1
    hc.informar("Sonidos importados: %d de %d" % (bien, len(archivos)))


main()
hc.terminar()
