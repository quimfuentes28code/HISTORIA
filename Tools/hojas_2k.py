#!/usr/bin/env python3
"""Baja de Poly Haven (CC0) las texturas de HOJAS de los arboles en mas resolucion (2k por defecto).

Los modelos se bajaron a 1k (Tools/PrepararArboles.ps1) y de cerca las hojas se veian borrosas.
Solo baja color, normal y transparencia de las hojas (no la corteza ni el modelo): pocos MB por arbol.
Despues Scripts/Python/arreglar_follaje.py usa la resolucion mas alta que encuentre para las hojas.

Uso: python Tools/hojas_2k.py [ids...] [--resolucion 2k]
"""

import argparse
import json
import os
import urllib.request

API = "https://api.polyhaven.com"
CABECERAS = {"User-Agent": "HISTORIA-UE5-asset-script/1.0"}
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ARBOLES = ["fir_tree_01", "fir_sapling_medium", "pine_sapling_medium", "jacaranda_tree", "island_tree_01", "island_tree_02",
           "island_tree_03", "searsia_burchellii", "searsia_lucida", "quiver_tree_01", "quiver_tree_02", "tree_small_02",
           "shrub_01", "shrub_02", "fir_sapling", "pine_sapling_small", "othonna_cerarioides", "wild_rooibos_bush",
           "shrub_03", "shrub_04"]
SALTAR = ("bark", "trunk", "branch", "disp", "rough", "arm", "dead")


def pedir_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=CABECERAS), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--resolucion", default="2k")
    a = ap.parse_args()
    total = 0
    for ident in a.ids or ARBOLES:
        carpeta = os.path.join(RAIZ, "SourceAssets", "PolyHaven", ident, "textures")
        if not os.path.isdir(carpeta):
            print("  %s: no esta bajado (se salta)" % ident)
            continue
        fbx = pedir_json("%s/files/%s" % (API, ident)).get("fbx", {})
        entrada = (fbx.get(a.resolucion) or {}).get("fbx")
        if not entrada:
            print("  %s: sin %s" % (ident, a.resolucion))
            continue
        n = 0
        for ruta, inc in (entrada.get("include") or {}).items():
            nombre = os.path.basename(ruta)
            if not nombre.lower().endswith((".png", ".jpg")) or any(s in nombre.lower() for s in SALTAR):
                continue
            destino = os.path.join(carpeta, nombre)
            if not os.path.exists(destino):
                with urllib.request.urlopen(urllib.request.Request(inc["url"], headers=CABECERAS), timeout=300) as r:
                    datos = r.read()
                with open(destino, "wb") as f:
                    f.write(datos)
            total += os.path.getsize(destino)
            n += 1
        print("  %-22s %d texturas de hojas a %s" % (ident, n, a.resolucion))
    print("Hojas listas: %.1f MB" % (total / 1e6))


if __name__ == "__main__":
    main()
