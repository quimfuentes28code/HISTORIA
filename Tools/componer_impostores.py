"""Arma los atlas de los impostores con las fotos de Scripts/Python/fotos_impostores.py.

Por cada especie: Saved/Historia/impostores/T_Imp_<clave>_C.png (color en sRGB + alfa = arbol) y _N.png
(normales del arbol, de -1..1 a 0..1). Atlas de 4 x 2 casillas: 0-5 = los 6 lados (cada 60 grados), 6 = desde arriba.
Cada casilla es el rectangulo del arbol (ancho x alto) estirado a un cuadrado: la malla del impostor tiene esas
mismas proporciones, asi que en el juego se ve con su forma real.
Uso: python Tools/componer_impostores.py [--casilla 256]
"""

import argparse
import json
import os

os.environ.setdefault("OPENCV_IO_ENABLE_OPENEXR", "1")
import cv2  # noqa: E402
import numpy as np  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = os.path.join(RAIZ, "Saved", "Historia", "impostores")
VISTAS = ["lado%d" % k for k in range(6)] + ["arriba"]


def leer_exr(ruta):
    """Lector minimo de EXR (el que guarda Unreal: lineas, compresion ZIP, canales half). Devuelve RGBA float."""
    import struct
    import zlib
    with open(ruta, "rb") as f:
        datos = f.read()
    if datos[:4] != b"v/1\x01":
        return None
    pos = 8
    canales, comp, ventana = [], None, None
    while datos[pos] != 0:
        fin = datos.index(b"\0", pos)
        nombre = datos[pos:fin].decode()
        pos = fin + 1
        fin = datos.index(b"\0", pos)
        tipo = datos[pos:fin].decode()
        pos = fin + 1
        tam = struct.unpack_from("<i", datos, pos)[0]
        pos += 4
        valor = datos[pos:pos + tam]
        pos += tam
        if nombre == "channels":
            q = 0
            while valor[q] != 0:
                e = valor.index(b"\0", q)
                cn = valor[q:e].decode()
                pt = struct.unpack_from("<i", valor, e + 1)[0]
                canales.append((cn, pt))
                q = e + 1 + 16
        elif nombre == "compression":
            comp = valor[0]
        elif nombre == "dataWindow":
            ventana = struct.unpack("<iiii", valor)
    pos += 1
    x0, y0, x1, y1 = ventana
    ancho, alto = x1 - x0 + 1, y1 - y0 + 1
    lineas_bloque = {0: 1, 2: 1, 3: 16}.get(comp)
    if lineas_bloque is None or any(pt != 1 for _, pt in canales):
        raise RuntimeError("EXR no soportado (compresion %s)" % comp)
    n_bloques = (alto + lineas_bloque - 1) // lineas_bloque
    offs = struct.unpack_from("<%dQ" % n_bloques, datos, pos)
    nc = len(canales)
    img = np.zeros((alto, nc, ancho), np.float16)
    for o in offs:
        y, tam = struct.unpack_from("<ii", datos, o)
        bloque = datos[o + 8:o + 8 + tam]
        n_lin = min(lineas_bloque, alto - (y - y0))
        esperado = n_lin * nc * ancho * 2
        if comp != 0 and len(bloque) < esperado:
            z = np.frombuffer(zlib.decompress(bloque), np.uint8).astype(np.int32)
            # deshacer el "predictor": cada byte guarda la diferencia con el anterior (+128)
            z[1:] -= 128
            raw = (np.cumsum(z) & 255).astype(np.uint8)
            mitad = (raw.size + 1) // 2
            inter = np.empty(raw.size, np.uint8)
            inter[0::2] = raw[:mitad]
            inter[1::2] = raw[mitad:]
            raw = inter
        else:
            raw = np.frombuffer(bloque, np.uint8)
        v = np.frombuffer(raw.tobytes(), np.float16).reshape(n_lin, nc, ancho)
        img[y - y0:y - y0 + n_lin] = v
    orden = {cn: i for i, (cn, _) in enumerate(canales)}
    salida = np.zeros((alto, ancho, 4), np.float32)
    for k, cn in enumerate("RGBA"):
        if cn in orden:
            salida[..., k] = img[:, orden[cn], :].astype(np.float32)
        elif cn == "A":
            salida[..., k] = 1.0
    return salida


def leer(carpeta, nombre):
    for ext in ("", ".hdr", ".exr", ".png"):  # Unreal la guarda sin extension
        r = os.path.join(carpeta, nombre + ext)
        if os.path.exists(r):
            exr = leer_exr(r)
            if exr is not None:
                return exr[..., :3]
            img = cv2.imread(r, cv2.IMREAD_UNCHANGED)
            if img is None:
                raise RuntimeError("No se puede leer " + r)
            entero = img.dtype == np.uint8
            img = img.astype(np.float32)
            if entero:
                img /= 255.0
            if img.ndim == 2:
                img = img[..., None].repeat(3, 2)
            return img[..., 2::-1].copy() if img.shape[2] >= 3 else img  # BGR -> RGB
    raise FileNotFoundError(os.path.join(carpeta, nombre))


def rellenar(color, mascara, vueltas=12):
    """Extiende el color del arbol hacia el fondo (si no, de lejos sale un borde oscuro alrededor)."""
    c = color * mascara[..., None]
    m = mascara.copy()
    for _ in range(vueltas):
        cb = cv2.blur(c, (5, 5))
        mb = cv2.blur(m, (5, 5))
        nuevo = mb > 1e-3
        c = np.where((m < 0.5)[..., None] & nuevo[..., None], cb / np.maximum(mb, 1e-3)[..., None], c)
        m = np.where(nuevo, 1.0, m).astype(np.float32)
    return c


def a_srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--casilla", type=int, default=256)
    a = ap.parse_args()
    C = a.casilla
    with open(os.path.join(CARPETA, "info.json"), encoding="utf-8") as f:
        info = json.load(f)
    for clave, d in info.items():
        carpeta = os.path.join(CARPETA, clave)
        atlas_c = np.zeros((2 * C, 4 * C, 4), np.float32)
        atlas_n = np.zeros((2 * C, 4 * C, 4), np.float32)
        cubierto = []
        for i, vista in enumerate(VISTAS):
            col = leer(carpeta, vista + "_color")
            nor = leer(carpeta, vista + "_normal")
            prof = leer(carpeta, vista + "_prof")[..., 0]
            tam = col.shape[0]
            L = d["lado"]
            mascara = (prof < 60000.0).astype(np.float32)  # el fondo sale a 65504 (lo maximo)
            W = d["ancho"]
            H = W if vista == "arriba" else d["alto"]
            x0 = int(round((L - W) / 2 / L * tam))
            x1 = int(round((L + W) / 2 / L * tam))
            y0 = int(round((L - H) / 2 / L * tam))
            y1 = int(round((L + H) / 2 / L * tam))
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(tam, max(x1, x0 + 2)), min(tam, max(y1, y0 + 2))
            # Sombra interior (como la que tiene el arbol de verdad): las hojas mas hundidas en la copa, mas oscuras.
            # Sale de la profundidad: lo que queda por delante del centro del arbol, claro; lo de detras, oscuro.
            if vista == "arriba":
                hundido = np.clip((prof - d["lejos"]) / max(d["alto"] * 0.6, 1.0), 0.0, 1.0)
                sombra = 1.0 - 0.45 * hundido
            else:
                delante = np.clip((d["lejos"] - prof) / max(W * 0.5, 1.0), -1.0, 1.0)
                sombra = 0.72 + 0.28 * delante          # 1 por fuera, 0.72 en el centro, 0.44 al fondo
                alto_rel = np.linspace(1.0, 0.0, tam)[:, None]   # 1 arriba de la foto, 0 abajo
                sombra = sombra * (0.82 + 0.18 * alto_rel)        # la parte baja de la copa, algo mas oscura
            col = col.copy()
            col[..., :3] *= np.clip(sombra, 0.3, 1.0)[..., None]
            col_r = rellenar(col[..., :3], mascara)
            nor_r = rellenar(nor[..., :3], mascara)
            trozo = lambda img: cv2.resize(img[y0:y1, x0:x1], (C, C), interpolation=cv2.INTER_AREA)  # noqa: E731
            m = trozo(mascara)
            cx, cy = (i % 4) * C, (i // 4) * C
            atlas_c[cy:cy + C, cx:cx + C, :3] = a_srgb(trozo(col_r))
            atlas_c[cy:cy + C, cx:cx + C, 3] = m
            n = trozo(nor_r)
            # El "normal" de la foto puede venir en -1..1 o ya en 0..1
            if n.min() < -0.05:
                n = n * 0.5 + 0.5
            atlas_n[cy:cy + C, cx:cx + C, :3] = np.clip(n, 0, 1)
            atlas_n[cy:cy + C, cx:cx + C, 3] = m
            cubierto.append(float(m.mean()))
        for suf, img in (("C", atlas_c), ("N", atlas_n)):
            out = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
            cv2.imwrite(os.path.join(CARPETA, "T_Imp_%s_%s.png" % (clave, suf)), cv2.cvtColor(out, cv2.COLOR_RGBA2BGRA))
        print("%-24s arbol en %s de cada foto" % (clave, ", ".join("%.0f%%" % (c * 100) for c in cubierto)))


if __name__ == "__main__":
    main()
