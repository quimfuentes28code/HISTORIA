"""Calcula donde va cada arbol del Gran Continente, zona por zona (docs/mapa/ESPECIFICACION_MAPA.md, seccion 5).

Lee lo que deja el generador 3D (SourceAssets/GranContinente/generado/):
  - GranContinente_Alturas_6351x4827.png  (altura y pendiente de cada punto)
  - mascaras_bioma/Mascara_<bioma>.png     (donde esta cada zona)
  - datos_unreal.json                      (asentamientos: alli no se plantan arboles)
Escribe generado/arboles/arboles.json: por trozo de 2 x 2 km, por especie, una lista [x, y, z, giro, escala]
(x, y en cm desde la esquina del landscape; z en cm sobre el nivel del mar).

Despues, en Unreal: Tools/EjecutarPython.ps1 -Script Scripts/Python/colocar_arboles_mapa.py

Uso:  python Tools/arboles_mapa.py [--densidad 0.5] [--semilla 7]
Necesita numpy y opencv-python-headless (pip install numpy opencv-python-headless).
"""

import argparse
import json
import math
import os
import sys

import cv2
import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(RAIZ, "Tools", "generador_mapa"))
sys.path.insert(0, os.path.join(RAIZ, "Tools"))  # agua_mapa (balsa del pantano)
import parametros as PR  # noqa: E402

GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
CELDA_CM = 200000.0  # trozos de 2 x 2 km

# Por bioma: arboles por hectarea (con densidad 1), especies con su peso, y limites.
# Las especies son carpetas de /Game/Assets/... (ver ESPECIES en Scripts/Python/colocar_arboles_mapa.py).
BIOMAS = {
    # (2026-12-07) Bosques del este, cerezos, jungla y bosque gigante: tan tupidos como el pinar (unos 30 arboles/ha)
    # Pinar: pinos adultos grandes, con abetos, pinos jovenes y algun tocon o tronco caido
    "pinar":          dict(ha=26, esp={"Baltic_Pine": 4, "Norway_Spruce": 2, "pine_tree_01": 1, "pine_sapling_medium": 2,
                                       "pine_sapling_small": 1.5,
                                       "tree_stump_01": 0.3, "dead_tree_trunk": 0.3}),
    "taiga":          dict(ha=18, esp={"Norway_Spruce": 5, "fir_tree_01": 1, "fir_sapling_medium": 2, "fir_sapling": 2,
                                       "Baltic_Pine": 1,
                                       "tree_stump_01": 0.3}, alt_max=1700),
    "cordillera":     dict(ha=2.5, esp={"Norway_Spruce": 4, "fir_sapling_medium": 3, "fir_sapling": 3}, alt_max=1400, pend_max=28),
    "llanura_nevada": dict(ha=0.8, esp={"fir_sapling": 4, "fir_sapling_medium": 3, "Norway_Spruce": 3}),
    "cerezos":        dict(ha=30, esp={"Yoshino_Cherry": 8, "shrub_03": 2}),
    "pradera_este":   dict(ha=5, esp={"EuropeanBeech": 2, "Hornbeam": 2, "tree_small_02": 2, "BlackAlder": 1, "shrub_02": 3, "shrub_03": 2, "shrub_04": 2}),
    "bosque_este":    dict(ha=44, esp={"EuropeanBeech": 4, "Hornbeam": 3, "BlackAlder": 2, "tree_small_02": 1, "shrub_04": 2, "shrub_02": 1,
                                       "dead_tree_trunk_02": 0.3, "tree_stump_01": 0.3}),
    "jungla":         dict(ha=50, esp={"island_tree_01": 3, "island_tree_02": 3, "island_tree_03": 3, "tree_small_02": 2,
                                       "shrub_01": 2, "shrub_04": 1}),
    "llanura_oeste":  dict(ha=9, esp={"searsia_burchellii": 4, "Aleppo_Pine": 1, "tree_small_02": 3, "shrub_01": 2, "wild_rooibos_bush": 2}),
    "sabana":         dict(ha=4, esp={"searsia_burchellii": 5, "European_Aspen": 2, "searsia_lucida": 3, "wild_rooibos_bush": 3,
                                      "othonna_cerarioides": 1}, grupos=True),
    # Ciudad colgante de los arboles (zona sacada del mapa pintado por Tools/zonas_mapa.py): arboles gigantes
    "colgante":       dict(ha=24, esp={"Hornbeam": 4, "island_tree_01": 2, "island_tree_02": 2, "island_tree_03": 3}, tam=2.3,
                           grupo=4.0, radio_grupo=18.0),
    "montana_oeste":  dict(ha=1.5, esp={"Aleppo_Pine": 5, "island_tree_02": 1, "searsia_lucida": 3, "shrub_03": 2}, pend_max=30),
    # Pantano estilo Florida: islitas tupidas de alisos (arbol de pantano, frondoso) con arbustos debajo; nunca en el agua
    "pantano":        dict(ha=140, esp={"Japanese_Cypress": 3, "Goat_Willow": 3, "BlackAlder": 2, "shrub_04": 2, "shrub_01": 2, "shrub_02": 2,
                                       "island_tree_02": 1, "dead_tree_trunk": 1}, alt_min=0.5, grupo=4.0, radio_grupo=6.0),
    "bosque_muerto":  dict(ha=6, esp={"dead_tree_trunk": 4, "dead_tree_trunk_02": 4, "quiver_tree_02": 1,
                                      "dead_quiver_trunk": 2, "tree_stump_01": 1}),
    "canon":          dict(ha=0.3, esp={"dead_tree_trunk_02": 1, "othonna_cerarioides": 1, "wild_rooibos_bush": 1}),
    "desierto":       dict(ha=0.3, esp={"quiver_tree_01": 4, "quiver_tree_02": 4, "othonna_cerarioides": 2,
                                        "dead_quiver_trunk": 1}),
    # glaciar, volcanico e islas: sin arboles
}
# Rocas sueltas por bioma (rocas por hectarea; no les afecta --densidad). Se guardan como una especie mas.
# (rock_face_01/02 fuera, 2026-12-05: son lajas finas de pared que en el suelo se veian como trozos rotos flotando)
MONTANA = {"rock_09": 3, "rock_07": 3, "boulder_01": 2, "stone_01": 2}
MUSGO = {"rock_moss_set_01": 3, "rock_moss_set_02": 3, "stone_01": 1, "boulder_01": 1}
SECO = {"namaqualand_boulder_02": 3, "namaqualand_boulder_04": 3, "rock_07": 1}
ROCAS = {
    # Solo donde hay roca de verdad (2026-12-04): nada en praderas, llanuras, bosques, cerezos, pantano ni sabana
    "cordillera": dict(ha=8, esp=MONTANA), "montana_oeste": dict(ha=7, esp=MONTANA),
    "volcanico": dict(ha=5, esp={"rock_09": 2, "rock_07": 2, "boulder_01": 2}), "glaciar": dict(ha=1.5, esp=MONTANA),
    "taiga": dict(ha=0.8, esp=MONTANA), "canon": dict(ha=4, esp=SECO), "desierto": dict(ha=0.3, esp=SECO),
    "bosque_muerto": dict(ha=0.8, esp=SECO),
}
for _c in ROCAS.values():
    _c.update(roca=True, pend_max=75.0, grupo=5.0, radio_grupo=8.0)

PEND_MAX = 32.0       # grados: nada en pendientes mas fuertes
ALT_MIN = 1.5         # m: nada en el agua ni en la orilla
SEPARACION_ASENT = 80.0  # m extra alrededor de cada asentamiento
# Radio sin arboles (m) de algunos asentamientos: la aldea del pantano (O4) esta en medio de la balsa, entre islitas
RADIO_ASENT_M = {"O4": 350.0}
SIN_HUECO = ("P2", "O2")  # O2 = Ciudad colgante: de momento sin ciudad, con su bosque gigante
# Densidad pintada (Tools/zonas_mapa.py): estos biomas siguen donde el mapa pinta arboles y donde deja claros.
# Los demas no (en dunas y rocas la textura del dibujo engana).
SIN_DENSIDAD = ("desierto", "glaciar", "canon", "llanura_nevada", "volcanico")
DENS_MIN = 0.06          # en los claros pintados aun sale algun arbol suelto
# Cerezos: cada arbol segun el color pintado en su sitio (1 rosa, 2 rojo, 3 amarillo)
COLOR_CEREZOS = {1: "Yoshino_Cherry", 2: "Norway_Maple", 3: "Silver_Birch"}  # rosa, rojo (arce), amarillo (abedul)


def ruido_suave(forma, celda_px, rng):
    """Manchas suaves 0..1 para que el bosque tenga claros y grupos."""
    h, w = forma
    peq = rng.random((max(2, h // celda_px + 2), max(2, w // celda_px + 2))).astype(np.float32)
    return cv2.resize(peq, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--densidad", type=float, default=3.5, help="multiplica todas las densidades (1 = la tabla)")
    ap.add_argument("--semilla", type=int, default=7)
    a = ap.parse_args()
    rng = np.random.default_rng(a.semilla)

    u16 = cv2.imread(os.path.join(GEN, "GranContinente_Alturas_6351x4827.png"), cv2.IMREAD_UNCHANGED)
    if u16 is None:
        sys.exit("Falta el mapa de alturas. Ejecuta antes Tools/generador_mapa/generar_todo.py")
    alt = (u16.astype(np.float32) - 32768.0) / 32768.0 * PR.RANGO_M + PR.ALTURA_CENTRO_M
    gy, gx = np.gradient(alt, PR.ESPACIADO_M)
    pend = np.degrees(np.arctan(np.hypot(gx, gy))).astype(np.float32)
    gx, gy = gx.astype(np.float32), gy.astype(np.float32)  # se guardan con cada arbol (inclinacion del suelo)
    vy_n, vx_n = alt.shape

    with open(os.path.join(GEN, "datos_unreal.json"), encoding="utf-8") as f:
        datos = json.load(f)
    asent = [(e["rel_cm"][0] / 100.0, e["rel_cm"][1] / 100.0,
              RADIO_ASENT_M.get(e["id"], max(e["tamano_m"]) * 0.5 + SEPARACION_ASENT))
             for e in datos["asentamientos"] if e["id"] not in SIN_HUECO]

    import planos_sin_arboles as PSA   # casas, caminos y campos de los planos (SourceAssets/Planos): sin arboles
    planos = PSA.mascaras()

    zonas = os.path.join(GEN, "zonas")
    dens_px = cv2.imread(os.path.join(zonas, "densidad_arboles.png"), cv2.IMREAD_GRAYSCALE)
    color_px = cv2.imread(os.path.join(zonas, "color_cerezos.png"), cv2.IMREAD_GRAYSCALE)
    if dens_px is None:
        sys.exit("Faltan las zonas del mapa pintado. Ejecuta antes: python Tools/zonas_mapa.py")

    celdas = {}
    resumen = {}
    pasadas = [(b, c) for b, c in BIOMAS.items()] + [(b, c) for b, c in ROCAS.items()]
    for bioma, cfg in pasadas:
        roca = cfg.get("roca", False)
        mult = 1.0 if roca else a.densidad
        ruta = os.path.join(GEN, "mascaras_bioma", "Mascara_%s.png" % bioma)
        m = cv2.imread(ruta, cv2.IMREAD_GRAYSCALE)
        if m is None:
            print("  (sin mascara para %s)" % bioma)
            continue
        mh, mw = m.shape
        esc = vx_n / float(mw)            # vertices por pixel de mascara
        m_px = esc * PR.ESPACIADO_M       # metros por pixel de mascara
        ha_px = (m_px * m_px) / 10000.0
        peso = m.astype(np.float32) / 255.0
        if not roca and bioma not in SIN_DENSIDAD:
            d = cv2.resize(dens_px, (mw, mh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
            peso = peso * (DENS_MIN + (1.0 - DENS_MIN) * d)
        if bioma == "pantano":
            # La balsa del pantano es agua en el mapa 2D (mascara vacia): sus islitas tambien son pantano
            import agua_mapa as AG
            balsa = np.zeros(m.shape, np.uint8)
            cv2.fillPoly(balsa, [(np.array(AG.BALSA, np.float64) * PR.PX_A_VERT / esc).round().astype(np.int32)], 1)
            r = int(round(AG.ORILLA_IRREGULAR_M / m_px)) + 2
            balsa = cv2.dilate(balsa, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
            peso = np.maximum(peso, balsa.astype(np.float32))
        # Densidad con manchas a dos escalas: masas de bosque (~1,2 km) y claros pequenos (~200 m)
        grande = ruido_suave(m.shape, 80, rng)
        pequeno = ruido_suave(m.shape, 6 if cfg.get("grupos") else 13, rng)
        if cfg.get("grupos"):
            ruido = np.clip((pequeno - 0.45) * 3.0, 0, 1) * (0.5 + grande)       # bosquetes separados
        elif cfg["ha"] >= 10:
            ruido = np.clip((pequeno - 0.15) * 1.8, 0, 1.3) * np.clip((grande - 0.05) * 1.6, 0.35, 1.5)
        else:
            ruido = (0.25 + 0.9 * pequeno) * (0.3 + 1.2 * grande)
        esperado = peso * ruido * cfg["ha"] * mult * ha_px
        # Grupos naturales (proceso de Thomas): "madres" que reparten hijos alrededor, casi todos de la misma especie
        tam_grupo = cfg.get("grupo", 7.0 if cfg["ha"] >= 10 else 4.0)
        radio_m = cfg.get("radio_grupo", 11.0 if cfg["ha"] >= 10 else 14.0)
        n = rng.poisson(esperado / tam_grupo)
        iy, ix = np.nonzero(n)
        rep = n[iy, ix]
        iy = np.repeat(iy, rep).astype(np.float64)
        ix = np.repeat(ix, rep).astype(np.float64)
        mvx = (ix + rng.random(ix.size)) * esc
        mvy = (iy + rng.random(iy.size)) * esc
        especies = list(cfg["esp"].keys())
        pesos = np.array(list(cfg["esp"].values()), dtype=np.float64)
        esp_madre = rng.choice(len(especies), size=mvx.size, p=pesos / pesos.sum())
        hijos = rng.poisson(tam_grupo, mvx.size)
        hijos[hijos == 0] = 1
        madre = np.repeat(np.arange(mvx.size), hijos)
        r_v = radio_m / PR.ESPACIADO_M
        dx, dy = rng.normal(0, r_v, madre.size), rng.normal(0, r_v, madre.size)
        vx, vy = mvx[madre] + dx, mvy[madre] + dy
        dist_rel = np.hypot(dx, dy) / r_v
        elegida = np.where(rng.random(madre.size) < 0.8, esp_madre[madre], rng.choice(len(especies), size=madre.size, p=pesos / pesos.sum()))
        # Separacion minima: se descarta uno de cada dos arboles demasiado juntos (rejilla de 3 m)
        celda3 = np.floor(vx * PR.ESPACIADO_M / 3.0).astype(np.int64) * 100000 + np.floor(vy * PR.ESPACIADO_M / 3.0).astype(np.int64)
        _, primero = np.unique(celda3, return_index=True)
        unico = np.zeros(madre.size, bool)
        unico[primero] = True
        dentro = unico & (vx > 0) & (vy > 0) & (vx < vx_n - 1.01) & (vy < vy_n - 1.01)
        vx, vy, elegida, dist_rel = vx[dentro], vy[dentro], elegida[dentro], dist_rel[dentro]
        x0, y0 = vx.astype(np.int64), vy.astype(np.int64)
        fx, fy = vx - x0, vy - y0
        z = (alt[y0, x0] * (1 - fx) * (1 - fy) + alt[y0, x0 + 1] * fx * (1 - fy) +
             alt[y0 + 1, x0] * (1 - fx) * fy + alt[y0 + 1, x0 + 1] * fx * fy)
        p = pend[y0, x0]
        sx = gx[y0, x0] * (1 - fx) + gx[y0, x0 + 1] * fx   # subida del suelo (m por m) en X y en Y
        sy = gy[y0, x0] * (1 - fy) + gy[y0 + 1, x0] * fy
        ok = (z > cfg.get("alt_min", ALT_MIN)) & (p < cfg.get("pend_max", PEND_MAX))
        if not roca:
            ok &= rng.random(z.size) < np.clip(1.2 - p / cfg.get("pend_max", PEND_MAX), 0, 1)  # menos arboles cuanto mas pendiente
        if "alt_max" in cfg:
            ok &= z < cfg["alt_max"] - rng.random(z.size) * 150.0  # limite del bosque irregular
        xm, ym = vx * PR.ESPACIADO_M, vy * PR.ESPACIADO_M
        for (ax, ay, r) in asent:
            ok &= (xm - ax) ** 2 + (ym - ay) ** 2 > r * r
        xm, ym, z, elegida, dist_rel = xm[ok], ym[ok], z[ok], elegida[ok], dist_rel[ok]
        sx, sy = sx[ok], sy[ok]
        nombres_esp = list(especies)
        if bioma == "cerezos":
            ch, cw = color_px.shape
            col = color_px[np.clip((ym / PR.ESPACIADO_M / vy_n * ch).astype(int), 0, ch - 1),
                           np.clip((xm / PR.ESPACIADO_M / vx_n * cw).astype(int), 0, cw - 1)]
            for c, esp_c in COLOR_CEREZOS.items():
                if esp_c not in nombres_esp:
                    nombres_esp.append(esp_c)
                elegida = np.where(col == c, nombres_esp.index(esp_c), elegida)
        giro = rng.uniform(0, 360, xm.size)
        # Edades distintas: tamano log-normal; los del centro del grupo, algo mayores
        escala = np.exp(rng.normal(0.0, 0.22, xm.size)) * (1.12 - 0.12 * np.clip(dist_rel, 0, 2))
        escala = np.clip(escala, 0.55, 1.6) * cfg.get("tam", 1.0)
        if roca:
            escala = np.clip(np.exp(rng.normal(np.log(1.3), 0.55, xm.size)), 0.3, 5.0)
            z = z - escala * 0.25  # algo enterradas
        # Planos: al final, para no cambiar los numeros al azar de los demas arboles (salen igual que sin planos)
        libre = np.ones(xm.size, bool)
        for mk in planos:
            libre &= ~mk.dentro(xm, ym)
        xm, ym, z, elegida, giro, escala, sx, sy = (v[libre] for v in (xm, ym, z, elegida, giro, escala, sx, sy))
        cx = (xm * 100.0 // CELDA_CM).astype(int)
        cy = (ym * 100.0 // CELDA_CM).astype(int)
        for i in range(xm.size):
            clave = "%d_%d" % (cx[i], cy[i])
            esp = nombres_esp[elegida[i]]
            celdas.setdefault(clave, {}).setdefault(esp, []).append(
                [round(xm[i] * 100.0), round(ym[i] * 100.0), round(z[i] * 100.0), round(giro[i]), round(escala[i], 2),
                 int(round(sx[i] * 1000.0)), int(round(sy[i] * 1000.0))])
        clave_res = ("rocas_" if roca else "") + bioma
        resumen[clave_res] = int(xm.size)
        print("  %-22s %8d %s" % (clave_res, xm.size, "rocas" if roca else "arboles"), flush=True)

    total = sum(resumen.values())
    sal = os.path.join(GEN, "arboles")
    os.makedirs(sal, exist_ok=True)
    with open(os.path.join(sal, "arboles.json"), "w", encoding="utf-8") as f:
        json.dump(dict(densidad=a.densidad, celda_cm=CELDA_CM, resumen=resumen, total=total, celdas=celdas), f,
                  separators=(",", ":"))
    print("Total: %d arboles en %d trozos de 2 km -> %s" % (total, len(celdas), os.path.join(sal, "arboles.json")))


if __name__ == "__main__":
    main()
