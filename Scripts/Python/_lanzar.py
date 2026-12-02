"""Lanzador usado por Tools/EjecutarPython.ps1 (no se ejecuta a mano).

En UE 5.8, -ExecutePythonScript cierra el editor en cuanto acaba el script, sin respetar esperas
(capturas, shaders...). Por eso el editor se abre con -ExecCmds="py _lanzar.py" y este lanzador
ejecuta el script real (variable HISTORIA_SCRIPT). Si el script falla o no llama a terminar(),
se llama aqui para que el editor no se quede abierto.
"""

import os
import runpy
import sys
import traceback

import unreal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402

script = os.environ.get("HISTORIA_SCRIPT", "")
try:
    runpy.run_path(script, run_name="__main__")
except SystemExit:
    pass
except Exception:  # noqa: BLE001
    for linea in traceback.format_exc().splitlines():
        unreal.log_error(linea)
    hc.error("El script fallo: %s" % traceback.format_exc().splitlines()[-1])
finally:
    if not hc.terminado():
        hc.terminar()
