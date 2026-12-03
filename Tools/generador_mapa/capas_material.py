"""Junta las 9 capas de suelo del generador en 3 texturas RGB para el material del terreno de Unreal,
calcula el color medio de cada textura de suelo (para mezclarla con el color de cada zona) y guarda
una version "aplanada" de cada una (<id>_diffplano_2k.jpg), sin manchas grandes de luz, que es la que usa el material.

Lee  generado/capas/Capa_*.png y SourceAssets/GranContinente/texturas_terreno.json
Deja generado/T_Capas_A.png (Hierba, SueloBosque, Arena), T_Capas_B.png (Roca, RocaRoja, Nieve),
     T_Capas_C.png (Barro, Ceniza, Hielo) a media resolucion, y anade "color_medio" al json.

Uso: python Tools/generador_mapa/capas_material.py
"""

import json
import os

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
GRUPOS = {"A": ("Hierba", "SueloBosque", "Arena"), "B": ("Roca", "RocaRoja", "Nieve"), "C": ("Barro", "Ceniza", "Hielo")}


def aplanar(img):
    """Quita las manchas grandes de luz (degradados de la foto): al repetirse la textura no salen rayas.
    Divide por una version muy difuminada (con la textura repetida en 3 x 3 para que case en los bordes)."""
    lin = (img.astype(np.float32) / 255.0) ** 2.2
    h, w = lin.shape[:2]
    peq = cv2.resize(lin, (256, 256), interpolation=cv2.INTER_AREA)  # el difuminado se calcula en pequeno (rapido)
    rep = np.tile(peq, (3, 3, 1))
    bajo = cv2.GaussianBlur(rep, (0, 0), 256 / 10.0)[256:512, 256:512]
    bajo = cv2.resize(bajo, (w, h), interpolation=cv2.INTER_CUBIC)
    media = lin.reshape(-1, 3).mean(0)
    plano = lin / np.maximum(bajo, 1e-3) * media
    return (np.clip(plano, 0, 1) ** (1 / 2.2) * 255.0 + 0.5).astype(np.uint8)


def main():
    for letra, capas in GRUPOS.items():
        canales = []
        for c in capas:
            m = cv2.imread(os.path.join(GEN, "capas", "Capa_%s.png" % c), cv2.IMREAD_GRAYSCALE)
            m = cv2.resize(m, ((m.shape[1] + 1) // 2, (m.shape[0] + 1) // 2), interpolation=cv2.INTER_AREA)
            canales.append(m)
        rgb = np.stack(canales, -1)
        cv2.imwrite(os.path.join(GEN, "T_Capas_%s.png" % letra), rgb[..., ::-1])  # OpenCV guarda en BGR
        print("T_Capas_%s: %s" % (letra, ", ".join(capas)))
    ruta = os.path.join(RAIZ, "SourceAssets", "GranContinente", "texturas_terreno.json")
    with open(ruta, encoding="utf-8") as f:
        cfg = json.load(f)
    for capa, d in cfg["capas"].items():
        carpeta = os.path.join(RAIZ, "SourceAssets", "PolyHaven", d["id"], "textures")
        img = cv2.imread(os.path.join(carpeta, "%s_diff_%s.jpg" % (d["id"], cfg["resolucion"])))
        img = aplanar(img)
        cv2.imwrite(os.path.join(carpeta, "%s_diffplano_%s.jpg" % (d["id"], cfg["resolucion"])), img, [cv2.IMWRITE_JPEG_QUALITY, 93])
        lin = (img[..., ::-1].astype(np.float32) / 255.0) ** 2.2  # a lineal, como lo lee el material
        d["color_medio"] = [round(float(v), 4) for v in lin.reshape(-1, 3).mean(0)]
        print("  %-12s color medio %s" % (capa, d["color_medio"]))
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
