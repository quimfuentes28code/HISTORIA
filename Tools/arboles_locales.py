#!/usr/bin/env python3
"""Los arboles plantados del Gran Continente (actores ArbolesCelda) NO se suben a GitHub: pesan unos 400 MB.
Cada PC los planta con Tools/PrepararArboles.ps1 (salen iguales en los dos PCs: la colocacion usa siempre la misma semilla).

Este script busca los archivos de esos actores (con One File Per Actor cada uno es un .uasset en
Content/__ExternalActors__/...) y los apunta en .git/info/exclude, que es una lista de "no subir" que solo vale
para este PC. Asi `git status` no los muestra y nadie los sube por error.

Uso: python Tools/arboles_locales.py [--contar]
  --contar  solo dice cuantos trozos de arboles hay en este PC (0 = hay que plantarlos)
"""

import os
import subprocess
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CARPETA = os.path.join(RAIZ, "Content", "__ExternalActors__", "GranContinente", "Mapas", "L_GranContinente")
MARCA_INICIO = "# >>> HISTORIA: arboles plantados en este PC (Tools/arboles_locales.py)"
MARCA_FIN = "# <<< HISTORIA"


def buscar(marcas=(b"ArbolesCelda", b"CiudadPagoda")):
    """Arboles (ArbolesCelda) y ciudades hechas con packs de Fab (etiqueta CiudadPagoda, Tools/PrepararCiudades.ps1)."""
    rutas = []
    for base, _, archivos in os.walk(CARPETA):
        for nombre in archivos:
            if not nombre.endswith(".uasset"):
                continue
            ruta = os.path.join(base, nombre)
            with open(ruta, "rb") as f:
                datos = f.read()
                if any(m in datos for m in marcas):
                    rutas.append(os.path.relpath(ruta, RAIZ).replace("\\", "/"))
    return sorted(rutas)


def main():
    if "--contar" in sys.argv:
        print(len(buscar((b"ArbolesCelda",))))
        return
    rutas = buscar()
    git_dir = subprocess.run(["git", "rev-parse", "--git-dir"], cwd=RAIZ, capture_output=True, text=True).stdout.strip()
    exclude = os.path.join(RAIZ, git_dir, "info", "exclude")
    os.makedirs(os.path.dirname(exclude), exist_ok=True)
    texto = open(exclude, encoding="utf-8").read() if os.path.exists(exclude) else ""
    if MARCA_INICIO in texto:  # quita la lista anterior
        antes, _, resto = texto.partition(MARCA_INICIO)
        _, _, despues = resto.partition(MARCA_FIN)
        texto = antes.rstrip("\n") + "\n" + despues.lstrip("\n")
    texto = texto.rstrip("\n") + "\n" + MARCA_INICIO + "\n" + "\n".join("/" + r for r in rutas) + "\n" + MARCA_FIN + "\n"
    with open(exclude, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    # Si alguno estaba ya en Git (version antigua), avisa: hay que borrarlo de Git (git rm --cached)
    en_git = set(subprocess.run(["git", "ls-files", "--", CARPETA], cwd=RAIZ, capture_output=True, text=True).stdout.split())
    seguidos = [r for r in rutas if r in en_git]
    print("Trozos de arboles y ciudades en este PC: %d (apuntados para no subirlos)" % len(rutas))
    if seguidos:
        print("AVISO: %d siguen en Git; quitalos con: git rm --cached <archivo>" % len(seguidos))


if __name__ == "__main__":
    main()
