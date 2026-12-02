#!/usr/bin/env python3
"""Descarga modelos CC0 de Poly Haven (https://polyhaven.com) a SourceAssets/PolyHaven/<id>/.

Se ejecuta con el Python normal (no el de Unreal). Solo usa la biblioteca estandar.

Ejemplos:
  python Tools/descargar_polyhaven.py --buscar plants --max 3          # las 3 plantas mas ligeras
  python Tools/descargar_polyhaven.py fern_02 shrub_01 --resolucion 1k
  python Tools/descargar_polyhaven.py --listar plants                  # solo lista, no descarga

Despues:
  - Importar en Unreal: Tools/EjecutarPython.ps1 -Script Scripts/Python/importar_assets.py
  - Registrar en ASSETS.md (este script anade la fila con --registrar).
Todo lo de Poly Haven es CC0 (dominio publico): se puede usar en un juego comercial sin atribucion.
"""

import argparse
import datetime
import json
import os
import sys
import urllib.request

API = "https://api.polyhaven.com"
# Poly Haven pide un User-Agent que identifique la aplicacion (sin datos personales).
CABECERAS = {"User-Agent": "HISTORIA-UE5-asset-script/1.0"}
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
AVISO_MB = 50


def pedir_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=CABECERAS), timeout=60) as r:
        return json.load(r)


def descargar(url, destino):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=CABECERAS), timeout=300) as r, open(destino, "wb") as f:
        while True:
            trozo = r.read(1 << 20)
            if not trozo:
                break
            f.write(trozo)


def elegir_archivo(archivos, formato, resolucion):
    """Devuelve el dict {url, size, include} del formato/resolucion pedidos (o la resolucion mas cercana)."""
    por_res = archivos.get(formato) or {}
    if not por_res:
        return None, None
    orden = [resolucion, "1k", "2k", "4k", "8k"]
    for res in orden + sorted(por_res.keys()):
        if res in por_res and formato in por_res[res]:
            return res, por_res[res][formato]
    return None, None


def tamano_total(entrada):
    total = entrada.get("size", 0)
    for inc in (entrada.get("include") or {}).values():
        total += inc.get("size", 0)
    return total


def buscar(categoria, formato, resolucion, maximo):
    assets = pedir_json("%s/assets?t=models&c=%s" % (API, categoria))
    candidatos = []
    for ident in assets:
        archivos = pedir_json("%s/files/%s" % (API, ident))
        res, entrada = elegir_archivo(archivos, formato, resolucion)
        if entrada:
            candidatos.append((tamano_total(entrada), ident, assets[ident].get("name", ident)))
    candidatos.sort()
    return candidatos[:maximo] if maximo else candidatos


def descargar_asset(ident, formato, resolucion):
    info = pedir_json("%s/info/%s" % (API, ident))
    archivos = pedir_json("%s/files/%s" % (API, ident))
    res, entrada = elegir_archivo(archivos, formato, resolucion)
    if not entrada:
        print("  [!] %s no tiene formato %s" % (ident, formato))
        return None

    carpeta = os.path.join(RAIZ, "SourceAssets", "PolyHaven", ident)
    principal = os.path.join(carpeta, os.path.basename(entrada["url"].split("?")[0]))
    print("  Descargando %s (%s, %s) ..." % (ident, formato, res))
    descargar(entrada["url"], principal)
    for ruta_rel, inc in (entrada.get("include") or {}).items():
        descargar(inc["url"], os.path.join(carpeta, ruta_rel))

    autores = ", ".join((info.get("authors") or {}).keys()) or "Poly Haven"
    meta = {
        "id": ident,
        "nombre": info.get("name", ident),
        "fuente": "https://polyhaven.com/a/%s" % ident,
        "licencia": "CC0 1.0 (dominio publico)",
        "autores": autores,
        "formato": formato,
        "resolucion": res,
        "archivo": os.path.relpath(principal, RAIZ).replace("\\", "/"),
        "tamano_mb": round(tamano_total(entrada) / 1e6, 2),
        "fecha": datetime.date.today().isoformat(),
    }
    with open(os.path.join(carpeta, "fuente.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return meta


def registrar(meta, carpeta_ue):
    ruta = os.path.join(RAIZ, "ASSETS.md")
    fila = "| %s | %s | [Poly Haven](%s) | CC0 1.0 | %s | `%s` | `%s/%s` | %.1f MB |\n" % (
        meta["fecha"], meta["nombre"], meta["fuente"], meta["autores"], meta["archivo"], carpeta_ue, meta["id"], meta["tamano_mb"])
    contenido = open(ruta, encoding="utf-8").read() if os.path.exists(ruta) else ""
    if meta["fuente"] in contenido:
        return
    with open(ruta, "a", encoding="utf-8") as f:
        f.write(fila)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ids", nargs="*", help="Identificadores de Poly Haven (la parte final de la URL)")
    p.add_argument("--buscar", metavar="CATEGORIA", help="Categoria de modelos, p. ej. plants, rocks, furniture")
    p.add_argument("--listar", metavar="CATEGORIA", help="Solo lista los modelos de la categoria, ordenados por tamano")
    p.add_argument("--max", type=int, default=3, help="Cuantos coger con --buscar (por defecto 3)")
    p.add_argument("--formato", default="fbx", choices=["fbx", "gltf"])
    p.add_argument("--resolucion", default="1k", help="Resolucion de texturas: 1k, 2k, 4k (por defecto 1k)")
    p.add_argument("--registrar", action="store_true", help="Anade cada asset a ASSETS.md")
    p.add_argument("--carpeta-ue", default="/Game/Assets/PolyHaven", help="Carpeta de Unreal donde se importara")
    a = p.parse_args()

    if a.listar:
        for tam, ident, nombre in buscar(a.listar, a.formato, a.resolucion, 0):
            print("%8.1f MB  %-30s %s" % (tam / 1e6, ident, nombre))
        return 0

    ids = list(a.ids)
    if a.buscar:
        ids += [ident for _, ident, _ in buscar(a.buscar, a.formato, a.resolucion, a.max)]
    if not ids:
        p.error("Indica ids o --buscar CATEGORIA")

    total = 0.0
    for ident in ids:
        meta = descargar_asset(ident, a.formato, a.resolucion)
        if meta:
            total += meta["tamano_mb"]
            print("  OK %s: %.1f MB -> %s" % (ident, meta["tamano_mb"], meta["archivo"]))
            if a.registrar:
                registrar(meta, a.carpeta_ue)
    print("Total descargado: %.1f MB" % total)
    if total > AVISO_MB:
        print("AVISO: mas de %d MB. Pregunta al usuario antes de subirlo a GitHub." % AVISO_MB)
    return 0


if __name__ == "__main__":
    sys.exit(main())
