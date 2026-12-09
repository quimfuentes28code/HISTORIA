"""Junta las 9 capas de suelo del generador en 3 texturas RGB para el material del terreno de Unreal,
calcula el color medio de cada textura de suelo (para mezclarla con el color de cada zona) y guarda
una version "aplanada" de cada una (<id>_diffplano_2k.jpg), sin manchas grandes de luz, que es la que usa el material.

Lee  generado/capas/Capa_*.png y SourceAssets/GranContinente/texturas_terreno.json
Deja generado/T_Capas_A.png (Hierba, SueloBosque, Arena), T_Capas_B.png (Roca, RocaRoja, Nieve),
     T_Capas_C.png (Barro, Ceniza, Hielo) a media resolucion, y anade "color_medio" al json.

Variantes por bioma (json "variantes"): deja T_Capas_D.png y T_Capas_E.png, cada canal = cuanto de su capa
se cambia por la textura de la variante (0 = textura normal, 255 = la de la variante), sacado de las mascaras de bioma.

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


ROCAS_ID = ("rock", "boulder", "stone", "namaqualand")
ARBOL_HA_LLENO = 45.0      # arboles por hectarea a partir de los cuales el suelo es todo hojarasca


def densidad_arboles(forma):
    """Arboles por hectarea en cada pixel de T_Capas (de generado/arboles/arboles.json), suavizado (~40 m).
    None si aun no se han calculado los arboles (Tools/arboles_mapa.py)."""
    ruta = os.path.join(GEN, "arboles", "arboles.json")
    if not os.path.exists(ruta):
        return None
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    alto, ancho = forma
    m_px = 7.87402 * 6351 / ancho          # metros por pixel de T_Capas (~15,7 m)
    cuenta = np.zeros(forma, np.float32)
    for especies in datos["celdas"].values():
        for esp, lista in especies.items():
            if esp.lower().startswith(ROCAS_ID):
                continue
            if not lista:
                continue
            arr = np.asarray(lista, np.float64)
            px = np.clip((arr[:, 0] / 100.0 / m_px).astype(int), 0, ancho - 1)
            py = np.clip((arr[:, 1] / 100.0 / m_px).astype(int), 0, alto - 1)
            np.add.at(cuenta, (py, px), 1.0)
    cuenta = cv2.GaussianBlur(cuenta, (0, 0), 2.5)
    return cuenta / (m_px * m_px / 10000.0)


def hojas_solo_con_arboles(rgb):
    """El suelo de hojarasca (canal SueloBosque) solo donde hay arboles: lo que sobra pasa a Hierba
    (que en cada zona es su hierba, tierra seca o tierra con piedras)."""
    dens = densidad_arboles(rgb.shape[:2])
    if dens is None:
        print("  (sin arboles.json: el suelo de bosque se queda como estaba)")
        return rgb
    f = np.clip(dens / ARBOL_HA_LLENO, 0.0, 1.0) ** 0.7
    hierba = rgb[..., 0].astype(np.float32)
    bosque = rgb[..., 1].astype(np.float32)
    nuevo = bosque * f
    rgb = rgb.copy()
    rgb[..., 0] = np.clip(hierba + bosque - nuevo, 0, 255).round().astype(np.uint8)
    rgb[..., 1] = nuevo.round().astype(np.uint8)
    print("  Hojarasca solo bajo los arboles: queda el %.0f %% del suelo de bosque" % (100.0 * nuevo.sum() / max(1.0, bosque.sum())))
    return rgb


def mascaras_variantes(cfg, forma):
    """T_Capas_D/E: fraccion de cada variante (por orden del json, 3 por textura)."""
    variantes = list(cfg.get("variantes", {}).items())
    for i in range(0, len(variantes), 3):
        letra = "DEFGH"[i // 3]
        canales = []
        for nombre, v in variantes[i:i + 3]:
            k = np.zeros(forma, np.float32)
            for b in v["biomas"]:
                quitar = b.startswith("-")
                m = cv2.imread(os.path.join(GEN, "mascaras_bioma", "Mascara_%s.png" % b.lstrip("-")), cv2.IMREAD_GRAYSCALE)
                if m is None:
                    print("  Aviso: falta la mascara del bioma", b)
                    continue
                m = cv2.resize(m, (forma[1], forma[0]), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
                k = np.maximum(k, 1.0 - m) if quitar else np.maximum(k, m)
            # Borde suave entre biomas (~300 m) para que el cambio de textura no se vea como una linea
            k = cv2.GaussianBlur(k, (0, 0), 9.0)
            canales.append((np.clip(k, 0, 1) * 255.0 + 0.5).astype(np.uint8))
        while len(canales) < 3:
            canales.append(np.zeros(forma, np.uint8))
        # Canal libre de la ultima textura: la lava de los volcanes (Tools/lava_mapa.py)
        lava = cv2.imread(os.path.join(GEN, "T_Lava.png"), cv2.IMREAD_GRAYSCALE)
        if lava is not None and len(variantes[i:i + 3]) < 3:
            canales[len(variantes[i:i + 3])] = cv2.resize(lava, (forma[1], forma[0]), interpolation=cv2.INTER_AREA)
            print("  + lava en el canal %d de T_Capas_%s" % (len(variantes[i:i + 3]), letra))
            # Y en el siguiente, la mascara de la cordillera volcanica (Tools/suelo_cordillera.py)
            volcan = cv2.imread(os.path.join(GEN, "T_Volcan.png"), cv2.IMREAD_GRAYSCALE)
            if volcan is not None and len(variantes[i:i + 3]) < 2:
                canales[len(variantes[i:i + 3]) + 1] = cv2.resize(volcan, (forma[1], forma[0]), interpolation=cv2.INTER_AREA)
                print("  + cordillera volcanica en el canal %d de T_Capas_%s" % (len(variantes[i:i + 3]) + 1, letra))
        cv2.imwrite(os.path.join(GEN, "T_Capas_%s.png" % letra), np.stack(canales, -1)[..., ::-1])
        print("T_Capas_%s: %s" % (letra, ", ".join(n for n, _ in variantes[i:i + 3])))


def main():
    forma = None
    for letra, capas in GRUPOS.items():
        canales = []
        for c in capas:
            m = cv2.imread(os.path.join(GEN, "capas", "Capa_%s.png" % c), cv2.IMREAD_GRAYSCALE)
            m = cv2.resize(m, ((m.shape[1] + 1) // 2, (m.shape[0] + 1) // 2), interpolation=cv2.INTER_AREA)
            canales.append(m)
        rgb = np.stack(canales, -1)
        forma = rgb.shape[:2]
        if letra == "A":
            rgb = hojas_solo_con_arboles(rgb)
        cv2.imwrite(os.path.join(GEN, "T_Capas_%s.png" % letra), rgb[..., ::-1])  # OpenCV guarda en BGR
        print("T_Capas_%s: %s" % (letra, ", ".join(capas)))
    ruta = os.path.join(RAIZ, "SourceAssets", "GranContinente", "texturas_terreno.json")
    with open(ruta, encoding="utf-8") as f:
        cfg = json.load(f)
    mascaras_variantes(cfg, forma)
    for capa, d in list(cfg["capas"].items()) + list(cfg.get("variantes", {}).items()):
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
