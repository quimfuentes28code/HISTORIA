"""Quita los arboles que caen encima de lo dibujado en los planos de asentamientos (SourceAssets/Planos/plano_*.json).

Cada plano (lo construye Scripts/Python/construir_plano.py) tiene casas, objetos, caminos y campos. Aqui se hace
una mascara "sin arboles" de todo eso, con un pequeno margen, y se quitan de los arboles del mapa:
  - casas y objetos: un circulo que cubre su planta (medidas del catalogo) + MARGEN_EDIFICIO_M;
  - caminos: su ancho + MARGEN_CAMINO_M a cada lado;
  - campos y zonas: su forma + MARGEN_ZONA_M.

Tools/arboles_mapa.py lo usa al calcular los arboles (asi sale igual en cada PC).
Uso suelto, para un PC que ya tiene los arboles plantados:
  python Tools/planos_sin_arboles.py            -> filtra generado/arboles/arboles.json y dice que trozos cambian
y apunta los quitados en Saved/Historia/arboles_quitados_planos.json; despues Scripts/Python/quitar_arboles_planos.py
los quita de los arboles ya plantados (sin replantar) y rehace sus arboles lejanos.
"""

import glob
import json
import math
import os
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANOS = os.path.join(RAIZ, "SourceAssets", "Planos")
ARBOLES = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado", "arboles", "arboles.json")

MARGEN_EDIFICIO_M = 6.0
MARGEN_OBJETO_M = 2.0
MARGEN_CAMINO_M = 3.0
MARGEN_ZONA_M = 4.0
QUITADOS = os.path.join(RAIZ, "Saved", "Historia", "arboles_quitados_planos.json")
RES_M = 1.0   # metros por pixel de la mascara


class Mascara:
    """Mascara sin arboles de un plano, en metros desde la esquina del landscape."""

    def __init__(self, ruta):
        with open(ruta, encoding="utf-8") as f:
            plano = json.load(f)
        self.nombre = plano["asentamiento"]["id"]
        cx, cy = (v / 100.0 for v in plano["asentamiento"]["centro_rel_cm"])
        medidas = {}

        def buscar(o):   # el catalogo puede ser un grupo o una lista de grupos: se buscan las piezas con medidas
            if isinstance(o, dict):
                if "id" in o and o.get("medidas"):
                    medidas[o["id"]] = o["medidas"]
                for v in o.values():
                    buscar(v)
            elif isinstance(o, list):
                for v in o:
                    buscar(v)
        buscar(plano.get("catalogo"))
        formas = []   # (tipo, datos) en metros relativos a la esquina
        for e in plano["elementos"]:
            t = e["tipo"]
            if t in ("edificio", "objeto"):
                m = medidas.get(e.get("ref"), [4, 4, 4])
                esc = float(e.get("escala", 1) or 1)
                r = 0.5 * math.hypot(m[0], m[1]) * esc + (MARGEN_EDIFICIO_M if t == "edificio" else MARGEN_OBJETO_M)
                formas.append(("circulo", (cx + e["x"], cy + e["y"]), r))
            elif t == "linea" and len(e.get("puntos", [])) >= 2:
                pts = [(cx + p[0], cy + p[1]) for p in e["puntos"]]
                formas.append(("linea", pts, float(e.get("ancho", 3)) / 2.0 + MARGEN_CAMINO_M))
            elif t == "zona" and len(e.get("puntos", [])) >= 3:
                pts = [(cx + p[0], cy + p[1]) for p in e["puntos"]]
                formas.append(("zona", pts, MARGEN_ZONA_M))
        xs, ys = [], []
        for tipo, d, r in formas:
            pts = [d] if tipo == "circulo" else d
            xs += [p[0] - r for p in pts] + [p[0] + r for p in pts]
            ys += [p[1] - r for p in pts] + [p[1] + r for p in pts]
        self.vacia = not formas
        if self.vacia:
            return
        self.x0, self.y0 = min(xs) - 2, min(ys) - 2
        w = int(math.ceil((max(xs) + 2 - self.x0) / RES_M)) + 1
        h = int(math.ceil((max(ys) + 2 - self.y0) / RES_M)) + 1
        m = np.zeros((h, w), np.uint8)
        px = lambda p: (int(round((p[0] - self.x0) / RES_M)), int(round((p[1] - self.y0) / RES_M)))  # noqa: E731
        for tipo, d, r in formas:
            g = max(1, int(round(r / RES_M)))
            if tipo == "circulo":
                cv2.circle(m, px(d), g, 1, -1)
            elif tipo == "linea":
                for a, b in zip(d[:-1], d[1:]):
                    cv2.line(m, px(a), px(b), 1, 2 * g + 1)
            else:
                poli = np.array([px(p) for p in d], np.int32)
                cv2.fillPoly(m, [poli], 1)
                cv2.polylines(m, [poli], True, 1, 2 * g + 1)
        self.m = m

    def dentro(self, xm, ym):
        """True donde (xm, ym) (arrays en metros desde la esquina) cae en algo del plano."""
        xm, ym = np.asarray(xm, np.float64), np.asarray(ym, np.float64)
        if self.vacia:
            return np.zeros(xm.shape, bool)
        h, w = self.m.shape
        ix = np.floor((xm - self.x0) / RES_M + 0.5).astype(np.int64)
        iy = np.floor((ym - self.y0) / RES_M + 0.5).astype(np.int64)
        ok = (ix >= 0) & (iy >= 0) & (ix < w) & (iy < h)
        res = np.zeros(xm.shape, bool)
        res[ok] = self.m[iy[ok], ix[ok]] > 0
        return res


def mascaras():
    # Si el plano tiene version adaptada al juego (Tools/adaptar_plano.py: agrandado o movido), se usa esa
    rutas = []
    for r in sorted(glob.glob(os.path.join(PLANOS, "plano_*.json"))):
        a = os.path.join(PLANOS, "adaptados", os.path.basename(r))
        rutas.append(a if os.path.exists(a) else r)
    return [Mascara(r) for r in rutas]


def filtrar_celdas(celdas, lista=None):
    """Quita de 'celdas' (formato de arboles.json: clave -> especie -> [[x_cm, y_cm, ...], ...]) los arboles
    que caen en los planos. Devuelve (quitados, {clave: [[x_cm, y_cm], ...] de los quitados})."""
    lista = mascaras() if lista is None else lista
    total, por_celda = 0, {}
    for clave, especies in celdas.items():
        for esp in list(especies.keys()):
            arr = especies[esp]
            if not arr:
                continue
            a = np.array([[p[0], p[1]] for p in arr], np.float64) / 100.0
            fuera = np.ones(len(arr), bool)
            for mk in lista:
                fuera &= ~mk.dentro(a[:, 0], a[:, 1])
            n = int((~fuera).sum())
            if n:
                por_celda.setdefault(clave, []).extend([p[0], p[1]] for p, f in zip(arr, fuera) if not f)
                especies[esp] = [p for p, f in zip(arr, fuera) if f]
                total += n
    return total, por_celda


def main():
    if not os.path.exists(ARBOLES):
        sys.exit("No hay %s (ejecuta antes Tools/arboles_mapa.py)" % ARBOLES)
    with open(ARBOLES, encoding="utf-8") as f:
        datos = json.load(f)
    lista = mascaras()
    print("Planos: %s" % ", ".join(m.nombre for m in lista))
    total, por_celda = filtrar_celdas(datos["celdas"], lista)
    if total:
        datos["total"] = int(datos.get("total", 0)) - total
        with open(ARBOLES, "w", encoding="utf-8") as f:
            json.dump(datos, f, separators=(",", ":"))
    # Para los PC que ya tienen los arboles plantados: Scripts/Python/quitar_arboles_planos.py quita estos
    # (si ya estaban quitados no se toca, para no perder la lista de la vez anterior)
    if total:
        os.makedirs(os.path.dirname(QUITADOS), exist_ok=True)
        with open(QUITADOS, "w", encoding="utf-8") as f:
            json.dump(por_celda, f, separators=(",", ":"))
    print("Quitados %d arboles en los trozos %s" % (total, ", ".join(sorted(por_celda)) or "-"))


if __name__ == "__main__":
    main()
