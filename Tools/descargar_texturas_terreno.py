#!/usr/bin/env python3
"""Descarga de Poly Haven (CC0) las texturas del suelo del Gran Continente, una por capa del terreno.

Deja SourceAssets/PolyHaven/<id>/textures/<id>_{diff,nor_gl,rough}_2k.jpg y un fuente.json.
Despues: Tools/EjecutarPython.ps1 -Script Scripts/Python/material_terreno.py (importa y crea el material).

Uso: python Tools/descargar_texturas_terreno.py [--resolucion 2k]
"""

import argparse
import datetime
import json
import os
import urllib.request

API = "https://api.polyhaven.com"
CABECERAS = {"User-Agent": "HISTORIA-UE5-asset-script/1.0"}
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Capa del terreno (las 9 del generador + la roca de las pendientes) -> textura de Poly Haven
CAPAS = {
    "Hierba": "rocky_terrain_02",
    "SueloBosque": "forest_leaves_02",
    "Roca": "aerial_rocks_02",
    "RocaRoja": "red_laterite_soil_stones",
    "Ceniza": "burned_ground_01",
    "Arena": "aerial_sand",
    "Barro": "brown_mud_leaves_01",
    "Nieve": "snow_02",
    "Hielo": "snow_field_aerial",
    "Pendiente": "rock_wall_02",
}
MAPAS = {"Diffuse": "diff", "nor_gl": "nor_gl", "Rough": "rough"}


def pedir_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=CABECERAS), timeout=60) as r:
        return json.load(r)


def descargar(url, destino):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=CABECERAS), timeout=300) as r, open(destino, "wb") as f:
        f.write(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resolucion", default="2k")
    a = ap.parse_args()
    total = 0
    resumen = {}
    for capa, ident in CAPAS.items():
        carpeta = os.path.join(RAIZ, "SourceAssets", "PolyHaven", ident)
        info = pedir_json("%s/info/%s" % (API, ident))
        archivos = pedir_json("%s/files/%s" % (API, ident))
        for clave, sufijo in MAPAS.items():
            entrada = archivos[clave][a.resolucion]["jpg"]
            destino = os.path.join(carpeta, "textures", "%s_%s_%s.jpg" % (ident, sufijo, a.resolucion))
            if not os.path.exists(destino):
                descargar(entrada["url"], destino)
            total += os.path.getsize(destino)
        dim = info.get("dimensions") or [2000, 2000]  # en mm: tamano real de la textura
        resumen[capa] = dict(id=ident, tamano_m=dim[0] / 1000.0)
        with open(os.path.join(carpeta, "fuente.json"), "w", encoding="utf-8") as f:
            json.dump(dict(origen="Poly Haven", url="https://polyhaven.com/a/" + ident, licencia="CC0",
                           autor=", ".join((info.get("authors") or {}).keys()), nombre=info.get("name", ident),
                           fecha=datetime.date.today().isoformat(), resolucion=a.resolucion, tamano_real_m=dim[0] / 1000.0),
                      f, ensure_ascii=False, indent=1)
        print("  %-12s %-26s %.1f m" % (capa, ident, dim[0] / 1000.0))
    with open(os.path.join(RAIZ, "SourceAssets", "GranContinente", "texturas_terreno.json"), "w", encoding="utf-8") as f:
        json.dump(dict(resolucion=a.resolucion, capas=resumen), f, ensure_ascii=False, indent=1)
    print("Texturas del terreno listas: %.1f MB" % (total / 1e6))


if __name__ == "__main__":
    main()
