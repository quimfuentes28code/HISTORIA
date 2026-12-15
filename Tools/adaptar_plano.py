"""Adapta un plano de Unreal Map Builder al juego: lo agranda y lo mueve, sin cambiar su distribucion.

Por que: con casas del tamano del personaje (puertas de unos 2,5 m) las del plano no caben en sus huecos, y el sitio
elegido puede estar en una ladera. Aqui todo el plano (casas, calles, campos...) se escala desde su centro y se
desplaza; los anchos de las calles y caminos no cambian.
Los ajustes van en SourceAssets/Planos/adaptar_<ID>.json:
  {"plano": "plano_E5.json", "escala": 1.25, "centro_m": [x, y], "mover_m": [dx, dy]}
  (centro_m: punto fijo del escalado, en metros del plano; mover_m: cuanto se mueve despues, X este, Y sur)
El resultado va en SourceAssets/Planos/adaptados/plano_<ID>.json y es el que usan construir_plano.py,
Tools/terreno_plano.py y Tools/planos_sin_arboles.py. El plano original de Eric no se toca.
Uso: python Tools/adaptar_plano.py [E5]
"""

import glob
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANOS = os.path.join(RAIZ, "SourceAssets", "Planos")
ADAPTADOS = os.path.join(PLANOS, "adaptados")


def adaptar(ruta_ajustes):
    with open(ruta_ajustes, encoding="utf-8") as f:
        aj = json.load(f)
    with open(os.path.join(PLANOS, aj["plano"]), encoding="utf-8") as f:
        plano = json.load(f)
    k = float(aj.get("escala", 1.0))
    cx, cy = aj.get("centro_m", (0.0, 0.0))
    dx, dy = aj.get("mover_m", (0.0, 0.0))

    def t(x, y):
        return round(cx + (x - cx) * k + dx, 2), round(cy + (y - cy) * k + dy, 2)

    for e in plano["elementos"]:
        if "x" in e and "y" in e:
            e["x"], e["y"] = t(e["x"], e["y"])
        if e.get("puntos"):
            e["puntos"] = [list(t(p[0], p[1])) for p in e["puntos"]]
    plano["adaptado"] = {"desde": aj["plano"], "escala": k, "centro_m": [cx, cy], "mover_m": [dx, dy],
                         "nota": "Generado por Tools/adaptar_plano.py: no editar a mano"}
    os.makedirs(ADAPTADOS, exist_ok=True)
    salida = os.path.join(ADAPTADOS, aj["plano"])
    with open(salida, "w", encoding="utf-8", newline="\n") as f:
        json.dump(plano, f, ensure_ascii=False, indent=1)
    print("%s -> %s (escala %.2f, movido %.0f, %.0f m)" % (aj["plano"], os.path.relpath(salida, RAIZ), k, dx, dy))


def main():
    ids = sys.argv[1:]
    rutas = [os.path.join(PLANOS, "adaptar_%s.json" % i) for i in ids] if ids else sorted(glob.glob(os.path.join(PLANOS, "adaptar_*.json")))
    for r in rutas:
        adaptar(r)


if __name__ == "__main__":
    main()
