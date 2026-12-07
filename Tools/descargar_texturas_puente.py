#!/usr/bin/env python3
"""Descarga de Poly Haven (CC0) las texturas del puente de las Ciudades Gemelas (puente_gemelas.py) y,
de la Ciudad de la pagoda, las losas (material_terreno.py) y la corteza de los cerezos (pagoda_edificios.py)."""

import datetime
import json
import os

import descargar_texturas_terreno as T

IDS = ("large_sandstone_blocks_01", "cobblestone_floor_08", "rock_tile_floor", "bark_brown_02")

if __name__ == "__main__":
    for ident in IDS:
        carpeta = os.path.join(T.RAIZ, "SourceAssets", "PolyHaven", ident)
        info = T.pedir_json("%s/info/%s" % (T.API, ident))
        archivos = T.pedir_json("%s/files/%s" % (T.API, ident))
        for clave, sufijo in T.MAPAS.items():
            destino = os.path.join(carpeta, "textures", "%s_%s_2k.jpg" % (ident, sufijo))
            if not os.path.exists(destino):
                T.descargar(archivos[clave]["2k"]["jpg"]["url"], destino)
            print(ident, sufijo, "%.1f MB" % (os.path.getsize(destino) / 1e6))
        with open(os.path.join(carpeta, "fuente.json"), "w", encoding="utf-8") as f:
            json.dump(dict(origen="Poly Haven", url="https://polyhaven.com/a/" + ident, licencia="CC0",
                           autor=", ".join((info.get("authors") or {}).keys()), nombre=info.get("name", ident),
                           fecha=datetime.date.today().isoformat(), resolucion="2k"), f, ensure_ascii=False, indent=1)
            print(info.get("name"), list((info.get("authors") or {}).keys()), info.get("dimensions"))
