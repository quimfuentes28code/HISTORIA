"""Suelo nevado en el pinar del norte (el bosque grande con la aldea nevada, entre el volcan y la llanura nevada).

Por que (2026-12-05): en el mapa del autor ese bosque es zona de nieve (suelo blanco y tejados nevados), pero el
generador lo hizo de hierba y tierra de bosque. Este script, solo dentro del bioma pinar:
  - pasa casi todo el peso del suelo a la capa Nieve (con algun claro de tierra de bosque bajo los arboles);
    la roca de las pendientes fuertes se queda;
  - aclara el color de zona (T_GranContinente_ColorBiomas.jpg) hacia el blanco de la llanura nevada.
La primera vez guarda copias (*_sin_nieve_pinar.*, no van a Git) y siempre parte de ellas.
Despues: python Tools/generador_mapa/capas_material.py y, en Unreal, Scripts/Python/material_terreno.py.
OJO: si se vuelve a pasar Tools/generador_mapa/generar_todo.py, hay que volver a pasar este script.
Uso: python Tools/nieve_pinar.py [--nieve 0.85]
"""

import argparse
import os
import shutil

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
CAPAS = ("Hierba", "SueloBosque", "Arena", "Roca", "RocaRoja", "Nieve", "Barro", "Ceniza", "Hielo")
BIOMAS_NIEVE = ("pinar",)
COLOR = os.path.join(GEN, "T_GranContinente_ColorBiomas.jpg")


def original(ruta):
    base, ext = os.path.splitext(ruta)
    copia = base + "_sin_nieve_pinar" + ext
    if not os.path.exists(copia):
        shutil.copyfile(ruta, copia)
    return copia


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nieve", type=float, default=0.85)
    a = ap.parse_args()
    capas = {}
    for c in CAPAS:
        ruta = os.path.join(GEN, "capas", "Capa_%s.png" % c)
        capas[c] = cv2.imread(original(ruta), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    forma = capas["Nieve"].shape
    zona = np.zeros(forma, np.float32)
    for b in BIOMAS_NIEVE:
        m = cv2.imread(os.path.join(GEN, "mascaras_bioma", "Mascara_%s.png" % b), cv2.IMREAD_UNCHANGED)
        zona = np.maximum(zona, cv2.resize(m, (forma[1], forma[0]), interpolation=cv2.INTER_LINEAR) / 255.0)
    zona = cv2.GaussianBlur(zona, (0, 0), 12.0)
    # Claros de tierra bajo los arboles: manchas suaves (~150 m)
    rng = np.random.default_rng(31)
    peq = rng.random((forma[0] // 20 + 2, forma[1] // 20 + 2)).astype(np.float32)
    manchas = cv2.resize(peq, (forma[1], forma[0]), interpolation=cv2.INTER_CUBIC)
    nieve_obj = np.clip(a.nieve + (manchas - 0.5) * 0.4, 0.5, 1.0)
    roca = capas["Roca"] + capas["RocaRoja"]
    libre = np.clip(1.0 - roca, 0.0, 1.0)            # lo que no es roca se reparte de nuevo
    nueva_nieve = libre * nieve_obj
    resto = libre - nueva_nieve                       # el resto, tierra de bosque
    for c in CAPAS:
        if c in ("Roca", "RocaRoja"):
            continue
        if c == "Nieve":
            nuevo = nueva_nieve
        elif c == "SueloBosque":
            nuevo = resto
        else:
            nuevo = np.zeros_like(resto)
        capas[c] = capas[c] * (1 - zona) + nuevo * zona
    for c in CAPAS:
        cv2.imwrite(os.path.join(GEN, "capas", "Capa_%s.png" % c), (np.clip(capas[c], 0, 1) * 255 + 0.5).astype(np.uint8))
    print("Capas: nieve en %.1f km2 del pinar" % ((zona > 0.5).sum() * 7.874 ** 2 / 1e6))

    # Color de zona: hacia el blanco azulado de la nieve
    col = cv2.imread(original(COLOR), cv2.IMREAD_COLOR).astype(np.float32)
    z = cv2.resize(zona, (col.shape[1], col.shape[0]), interpolation=cv2.INTER_LINEAR)[..., None]
    blanco = np.array([236, 230, 224], np.float32)   # BGR
    col = col * (1 - z * 0.9) + blanco * (z * 0.9)
    cv2.imwrite(COLOR, col.astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("Color de zona aclarado: " + COLOR)


if __name__ == "__main__":
    main()
