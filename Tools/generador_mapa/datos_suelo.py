"""Mapa de capas del suelo para el juego: el dispersor de cesped y piedras (C++, ADispersorSuelo) lo lee
para saber que poner en cada sitio (hierba, suelo de bosque, arena o roca).

Lee  SourceAssets/GranContinente/generado/T_Capas_A.png y T_Capas_B.png (los mismos pesos que el material)
Deja Content/DatosJuego/suelo_capas.bin:
     cabecera "HSC1" + ancho (int32) + alto (int32) + canales (int32), y despues ancho x alto x 4 bytes
     (hierba, bosque, arena, roca), fila 0 = borde norte del mapa (igual que las texturas).

Uso: python Tools/generador_mapa/datos_suelo.py
"""

import os
import struct

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
DESTINO = os.path.join(RAIZ, "Content", "DatosJuego", "suelo_capas.bin")


def main():
    a = cv2.imread(os.path.join(GEN, "T_Capas_A.png"))[..., ::-1]  # RGB: Hierba, SueloBosque, Arena
    b = cv2.imread(os.path.join(GEN, "T_Capas_B.png"))[..., ::-1]  # RGB: Roca, RocaRoja, Nieve
    alto, ancho = a.shape[0] // 2, a.shape[1] // 2
    a = cv2.resize(a, (ancho, alto), interpolation=cv2.INTER_AREA).astype(np.float32)
    b = cv2.resize(b, (ancho, alto), interpolation=cv2.INTER_AREA).astype(np.float32)
    roca = np.clip(b[..., 0] + 0.8 * b[..., 1], 0, 255)
    datos = np.stack([a[..., 0], a[..., 1], a[..., 2], roca], -1).astype(np.uint8)
    os.makedirs(os.path.dirname(DESTINO), exist_ok=True)
    with open(DESTINO, "wb") as f:
        f.write(b"HSC1" + struct.pack("<iii", ancho, alto, 4))
        f.write(datos.tobytes())
    print("Capas del suelo: %d x %d (%.0f m por pixel), %.1f MB -> %s" % (
        ancho, alto, 50000.0 / ancho, os.path.getsize(DESTINO) / 1e6, os.path.relpath(DESTINO, RAIZ)))


if __name__ == "__main__":
    main()
