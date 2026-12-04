#!/usr/bin/env python3
"""Descarga de Poly Haven (CC0) las texturas del suelo del Gran Continente, una por capa del terreno.

Deja SourceAssets/PolyHaven/<id>/textures/<id>_{diff,nor_gl,rough}_2k.jpg y un fuente.json.
Despues: Tools/EjecutarPython.ps1 -Script Scripts/Python/material_terreno.py (importa y crea el material).

Tambien baja las "variantes por bioma" (VARIANTES): otra textura para una capa solo en ciertos biomas
(hierba seca en la sabana, agujas de pino en el pinar y la taiga, arena de playa fuera del desierto...).

Uso: python Tools/descargar_texturas_terreno.py [--resolucion 4k]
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
    "Hierba": "aerial_grass_rock",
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
# Variantes por bioma: dentro de una capa, en esos biomas se usa otra textura (la mezcla la hace
# Tools/generador_mapa/capas_material.py con las mascaras de bioma -> T_Capas_D/E.png).
# nombre -> (textura de Poly Haven, capa a la que sustituye, biomas)
VARIANTES = {
    "HierbaSeca": ("dry_ground_rocks", "Hierba", ["sabana", "bosque_muerto", "canon"]),
    "HierbaRocosa": ("rocky_terrain_02", "Hierba", ["montana_oeste", "cordillera", "llanura_nevada"]),
    "Agujas": ("forest_leaves_04", "SueloBosque", ["pinar", "taiga"]),
    "SueloJungla": ("forest_leaves_03", "SueloBosque", ["jungla", "islas"]),
    "HojasSecas": ("dry_decay_leaves", "SueloBosque", ["bosque_muerto"]),
    "SueloCerezos": ("forest_floor", "SueloBosque", ["cerezos"]),
    "ArenaPlaya": ("coast_sand_01", "Arena", ["-desierto"]),  # "-x": en todas partes menos en x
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
    ap.add_argument("--resolucion", default="4k")
    a = ap.parse_args()
    total = 0
    resumen = {}
    variantes = {}
    lista = list(CAPAS.items()) + [(v, d[0]) for v, d in VARIANTES.items()]
    for capa, ident in lista:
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
        if capa in VARIANTES:
            variantes[capa] = dict(id=ident, tamano_m=dim[0] / 1000.0, capa=VARIANTES[capa][1], biomas=VARIANTES[capa][2])
        else:
            resumen[capa] = dict(id=ident, tamano_m=dim[0] / 1000.0)
        with open(os.path.join(carpeta, "fuente.json"), "w", encoding="utf-8") as f:
            json.dump(dict(origen="Poly Haven", url="https://polyhaven.com/a/" + ident, licencia="CC0",
                           autor=", ".join((info.get("authors") or {}).keys()), nombre=info.get("name", ident),
                           fecha=datetime.date.today().isoformat(), resolucion=a.resolucion, tamano_real_m=dim[0] / 1000.0),
                      f, ensure_ascii=False, indent=1)
        print("  %-12s %-26s %.1f m" % (capa, ident, dim[0] / 1000.0))
    with open(os.path.join(RAIZ, "SourceAssets", "GranContinente", "texturas_terreno.json"), "w", encoding="utf-8") as f:
        json.dump(dict(resolucion=a.resolucion, capas=resumen, variantes=variantes), f, ensure_ascii=False, indent=1)
    print("Texturas del terreno listas: %.1f MB" % (total / 1e6))


if __name__ == "__main__":
    main()
