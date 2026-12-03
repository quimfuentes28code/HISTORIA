"""Saca la transparencia de las texturas de hojas que la traen dentro del PNG de color (p. ej. pine_sapling_medium)
a un archivo <nombre>_alpha_<res>.png aparte, que es lo que busca Scripts/Python/arreglar_follaje.py.

Uso: python Tools/extraer_alfa.py   (revisa todas las carpetas de SourceAssets/PolyHaven)
"""
import glob
import os

import cv2

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for png in glob.glob(os.path.join(RAIZ, "SourceAssets", "PolyHaven", "*", "textures", "*_diff_*.png")):
    destino = png.replace("_diff_", "_alpha_")
    if os.path.exists(destino) or any(x in os.path.basename(png) for x in ("bark", "trunk", "branch")):
        continue
    img = cv2.imread(png, cv2.IMREAD_UNCHANGED)
    if img is not None and img.ndim == 3 and img.shape[2] == 4 and img[..., 3].min() < img[..., 3].max():
        cv2.imwrite(destino, img[..., 3])
        print("Transparencia sacada:", os.path.relpath(destino, RAIZ))
