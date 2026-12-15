"""Terreno y suelo de un asentamiento hecho con un plano de Unreal Map Builder (de momento, la aldea E5).

Hace tres cosas con el plano adaptado (Tools/adaptar_plano.py) y los edificios montados (kits):
  1. Alturas: el pueblo queda casi llano (pendiente suave, sin baches), cada edificio sobre una explanada a su
     medida (asi ninguno queda enterrado por un lado) y los caminos sin inclinacion de lado a lado.
     Parte siempre de la copia generado/..._sin_plano_<ID>_... (se crea la primera vez; no va en Git) y
     deja generado/terreno_plano_<ID>.json con el rectangulo cambiado (para copiar_alturas.py y pegar_arboles.py).
     OJO: si despues se repite otro script que parte de su propia copia (cordillera_volcanica.py, pagoda_terreno.py,
     repaso_terreno.py...), hay que borrar la copia _sin_plano_ y volver a pasar este.
  2. Suelo pintado en el terreno (material_terreno.py): generado/ciudades/T_SueloPlano_<ID>.png con
     R = empedrado, G = camino de tierra, B = tierra pisada (patios, corrales, alrededor de las casas).
  3. Donde no crece el cesped del dispersor (ADispersorSuelo): Content/DatosJuego/suelo_<ID>.bin.
Despues, en Unreal: copiar_alturas.py {"json": "terreno_plano_E5.json"}, material_terreno.py {"asignar": false},
construir_plano.py y pegar_arboles.py {"json": "terreno_plano_E5.json"}.
Uso: python Tools/terreno_plano.py [E5] [--vista]
"""

import argparse
import json
import math
import os
import shutil
import struct
import sys

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "Scripts", "Python"))
import plano_comun as PC  # noqa: E402

GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
ALTURAS = os.path.join(GEN, "GranContinente_Alturas_6351x4827.png")
E = 7.87402                 # metros entre vertices del landscape
Z_UNIDAD = 5.70 / 128.0     # metros por unidad del PNG de 16 bits
MARGEN_M = 600.0            # alrededor del plano: el suavizado necesita sitio
SIGMA_LLANO_M = 150.0       # el pueblo sigue la forma general del terreno, sin baches
RADIO_PUEBLO_M = 35.0       # hasta donde se nota el pueblo alrededor de casas y calles
CAIDA_EXPLANADA_M = 14.0    # de la explanada de cada edificio al terreno de alrededor
SIN_MALLA = ("vaca", "arbol_frutal", "espantapajaros")      # cosas sueltas: no necesitan explanada
CORRALES = ("granero", "establo", "cobertizo", "gallinero", "silo", "almiar", "molino", "abrevadero", "pozo")
LADO_MASCARA = 4096
LADO_CESPED = 2048


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def densificar(puntos, paso):
    p = np.asarray(puntos, np.float64)
    res = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(math.ceil(np.hypot(*(b - a)) / paso)))
        for k in range(1, n + 1):
            res.append(a + (b - a) * k / n)
    return np.array(res)


def dist_rect(X, Y, x, y, ancho, fondo, giro):
    """Distancia (m) de cada punto al rectangulo girado (0 dentro)."""
    a = math.radians(giro)
    lx = (X - x) * math.cos(a) + (Y - y) * math.sin(a)
    ly = -(X - x) * math.sin(a) + (Y - y) * math.cos(a)
    dx = np.maximum(np.abs(lx) - ancho / 2.0, 0)
    dy = np.maximum(np.abs(ly) - fondo / 2.0, 0)
    return np.hypot(dx, dy)


class Plano:
    def __init__(self, ident):
        with open(os.path.join(RAIZ, "SourceAssets", "Planos", "adaptar_%s.json" % ident), encoding="utf-8") as f:
            aj = json.load(f)
        self.id = ident
        self.plano, self.cat, kits = PC.cargar("SourceAssets/Planos/" + aj["plano"], aj.get("catalogo"))
        self.cx, self.cy = (v / 100.0 for v in self.plano["asentamiento"]["centro_rel_cm"])  # m desde la esquina
        reparto = PC.repartir_kits(self.plano, self.cat, kits)
        self.edificios = []      # (id, ref, x, y, ancho, fondo, giro)
        for e in self.plano["elementos"]:
            if e["tipo"] not in ("edificio", "objeto") or e["ref"] in SIN_MALLA:
                continue
            if e["id"] in reparto:
                _, giro, _, ancho, fondo = reparto[e["id"]]
            else:
                c = self.cat.get(e["ref"], {})
                m = c.get("medidas") or [3, 3, 3]
                esc = float(e.get("escala", 1.0))
                ancho, fondo, giro = m[0] * esc, m[1] * esc, float(e.get("giro", 0.0))
            self.edificios.append((e["id"], e["ref"], e["x"], e["y"], ancho, fondo, giro))
        self.calles = []         # (ref, ancho, puntos)
        self.zonas = []          # (ref, puntos)
        for e in self.plano["elementos"]:
            c = self.cat.get(e["ref"], {})
            if e["tipo"] == "linea" and c.get("modo") == "camino" and len(e.get("puntos", [])) >= 2:
                pts = list(e["puntos"]) + ([e["puntos"][0]] if e.get("cerrada") else [])
                self.calles.append((e["ref"], float(e.get("ancho") or c.get("ancho") or 3.0), pts))
            elif e["tipo"] == "zona" and len(e.get("puntos", [])) >= 3:
                self.zonas.append((e["ref"], e["puntos"]))
        todos = [(x, y) for (_, _, x, y, a, f, _) in self.edificios] + [tuple(p) for _, _, ps in self.calles for p in ps] + \
                [tuple(p) for _, ps in self.zonas for p in ps]
        xs, ys = [p[0] for p in todos], [p[1] for p in todos]
        self.caja = (min(xs), min(ys), max(xs), max(ys))     # m del plano


def alturas(pl, vista):
    base = ALTURAS.replace("_Alturas_", "_Alturas_sin_plano_%s_" % pl.id)
    if not os.path.exists(base):
        shutil.copyfile(ALTURAS, base)
        print("Copia sin la aldea: %s" % os.path.basename(base))
    h16 = cv2.imread(base, cv2.IMREAD_UNCHANGED)
    alto, ancho = h16.shape
    x0, y0, x1, y1 = pl.caja
    i0 = max(0, int((pl.cx + x0 - MARGEN_M) / E)); i1 = min(ancho - 1, int((pl.cx + x1 + MARGEN_M) / E) + 1)
    j0 = max(0, int((pl.cy + y0 - MARGEN_M) / E)); j1 = min(alto - 1, int((pl.cy + y1 + MARGEN_M) / E) + 1)
    Z = h16[j0:j1 + 1, i0:i1 + 1].astype(np.float64) * Z_UNIDAD
    jj, ii = np.mgrid[j0:j1 + 1, i0:i1 + 1]
    X, Y = ii * E - pl.cx, jj * E - pl.cy             # m del plano en cada vertice

    def px(p):
        return (int(round((pl.cx + p[0]) / E - i0) * 16), int(round((pl.cy + p[1]) / E - j0) * 16))

    def px_f(p):
        return [int(round(((pl.cx + p[0]) / E - i0) * 16)), int(round(((pl.cy + p[1]) / E - j0) * 16))]

    # 1. Pueblo casi llano: casas y calles (no los campos, que siguen el terreno)
    nucleo = np.zeros(Z.shape, np.uint8)
    for (_, ref, x, y, a, f, g) in pl.edificios:
        q = np.array([px_f(p) for p in PC.esquinas(x, y, a, f, g, 8.0)], np.int32)
        cv2.fillPoly(nucleo, [q], 1, shift=4)
    for ref, w, pts in pl.calles:
        if ref != "camino_piedra":
            continue
        q = np.array([px_f(p) for p in pts], np.int32)
        cv2.polylines(nucleo, [q], False, 1, max(1, int(round((w + 16.0) / E))), shift=4)
    d = cv2.distanceTransform((1 - nucleo).astype(np.uint8), cv2.DIST_L2, 5) * E
    w_pueblo = 1.0 - suave(0.0, RADIO_PUEBLO_M, d)
    llano = cv2.GaussianBlur(Z, (0, 0), SIGMA_LLANO_M / E)
    Z1 = Z + w_pueblo * (llano - Z)

    # 2. Caminos: sin inclinacion de lado a lado y con una pendiente suave a lo largo
    dmin = np.full(Z.shape, 1e9)
    hcam = np.zeros(Z.shape)
    medio = np.zeros(Z.shape)
    for ref, w, pts in pl.calles:
        s = densificar(pts, 2.0)
        si = (pl.cx + s[:, 0]) / E - i0
        sj = (pl.cy + s[:, 1]) / E - j0
        hz = cv2.remap(Z1.astype(np.float32), si.astype(np.float32).reshape(-1, 1), sj.astype(np.float32).reshape(-1, 1),
                       cv2.INTER_LINEAR).ravel().astype(np.float64)
        k = 12   # sigma de 24 m a lo largo
        pad = np.r_[np.full(3 * k, hz[0]), hz, np.full(3 * k, hz[-1])]
        ker = np.exp(-0.5 * (np.arange(-3 * k, 3 * k + 1) / k) ** 2)
        hz = np.convolve(pad, ker / ker.sum(), mode="valid")
        alcance = w / 2.0 + 12.0
        for a in range(0, len(s), 40):
            trozo, ht = s[a:a + 41], hz[a:a + 41]
            bx0, by0 = trozo.min(0) - alcance
            bx1, by1 = trozo.max(0) + alcance
            sel = (X >= bx0) & (X <= bx1) & (Y >= by0) & (Y <= by1)
            if not sel.any():
                continue
            xs, ys = X[sel], Y[sel]
            dd = np.hypot(xs[:, None] - trozo[None, :, 0], ys[:, None] - trozo[None, :, 1])
            kmin = dd.argmin(1)
            dm = dd[np.arange(len(xs)), kmin]
            mejor = dm < dmin[sel]
            idx = np.flatnonzero(sel.ravel())[mejor]
            dmin.ravel()[idx] = dm[mejor]
            hcam.ravel()[idx] = ht[kmin[mejor]]
            medio.ravel()[idx] = w / 2.0
    w_cam = 1.0 - suave(medio + 2.5, medio + 10.0, dmin)
    Z2 = Z1 + w_cam * (hcam - Z1)

    # 3. Explanada de cada edificio (si se tocan, la media de las dos)
    num = np.zeros(Z.shape)
    den = np.zeros(Z.shape)
    for (_, ref, x, y, a, f, g) in pl.edificios:
        r = 0.5 * math.hypot(a, f) + CAIDA_EXPLANADA_M + 8
        sel = (np.abs(X - x) < r) & (np.abs(Y - y) < r)
        dr = dist_rect(X[sel], Y[sel], x, y, a, f, g)
        dentro = dr <= 3.0 + E * 0.75
        if not dentro.any():
            continue
        h = float(np.mean(Z2[sel][dentro]))
        wv = 1.0 - suave(3.0 + E * 0.75, 3.0 + E * 0.75 + CAIDA_EXPLANADA_M, dr)
        num[sel] += wv * h
        den[sel] += wv
    hp = np.where(den > 0, num / np.maximum(den, 1e-6), Z2)
    Z3 = Z2 + np.minimum(den, 1.0) * (hp - Z2)

    cambio = Z3 - Z
    nuevo = h16.copy()
    nuevo[j0:j1 + 1, i0:i1 + 1] = np.clip(np.round(Z3 / Z_UNIDAD), 0, 65535).astype(np.uint16)
    cv2.imwrite(ALTURAS, nuevo)
    mov = np.argwhere(np.abs(cambio) > 0.02)
    rect = [int(i0 + mov[:, 1].min()), int(j0 + mov[:, 0].min()), int(i0 + mov[:, 1].max()) + 1, int(j0 + mov[:, 0].max()) + 1]
    # Comprobacion: desnivel que queda bajo cada edificio
    peor = []
    for (ident, ref, x, y, a, f, g) in pl.edificios:
        zs = []
        for p in PC.esquinas(x, y, a, f, g) + [(x, y)]:
            zs.append(cv2.remap(Z3.astype(np.float32), np.float32([[(pl.cx + p[0]) / E - i0]]), np.float32([[(pl.cy + p[1]) / E - j0]]),
                                cv2.INTER_LINEAR)[0, 0])
        peor.append((max(zs) - min(zs), ident, ref))
    peor.sort(reverse=True)
    print("Alturas: rectangulo %s, cambio maximo %.1f m (sube %.1f, baja %.1f)" % (rect, np.abs(cambio).max(), cambio.max(), -cambio.min()))
    print("Desnivel bajo los edificios: el peor %.2f m (%s, %s), mediana %.2f m" % (peor[0][0], peor[0][1], peor[0][2],
                                                                                     float(np.median([p[0] for p in peor]))))
    with open(os.path.join(GEN, "terreno_plano_%s.json" % pl.id), "w", encoding="utf-8") as f:
        json.dump({"plano": pl.id, "rectangulo": rect, "cambio_max_m": round(float(np.abs(cambio).max()), 2)}, f, indent=1)
    if vista:
        gy, gx = np.gradient(Z3, E)
        hs = np.clip(0.55 - (gx + gy) * 1.5, 0, 1)
        im = (np.dstack([hs] * 3) * 255).astype(np.uint8)
        im[..., 2] = np.clip(im[..., 2] + np.abs(cambio) * 25, 0, 255).astype(np.uint8)
        cv2.imwrite(os.path.join(GEN, "vistas", "terreno_plano_%s.png" % pl.id), cv2.resize(im, None, fx=3, fy=3))


def suelo(pl, vista):
    x0, y0, x1, y1 = pl.caja
    lado = max(x1 - x0, y1 - y0) + 80.0
    ox, oy = (x0 + x1) / 2.0 - lado / 2.0, (y0 + y1) / 2.0 - lado / 2.0    # esquina (m del plano)
    K = LADO_MASCARA / lado                                                # px por m

    def q(pts):
        return np.array([[int(round((p[0] - ox) * K * 16)), int(round((p[1] - oy) * K * 16))] for p in pts], np.int32)

    N = LADO_MASCARA
    piedra = np.zeros((N, N), np.float32)
    tierra = np.zeros((N, N), np.float32)
    pisada = np.zeros((N, N), np.float32)
    ocupado = np.zeros((N, N), np.uint8)
    for ref, pts in pl.zonas:
        if ref == "patio":
            cv2.fillPoly(pisada, [q(pts)], 0.3, shift=4)
    for (_, ref, x, y, a, f, g) in pl.edificios:
        cv2.fillPoly(ocupado, [q(PC.esquinas(x, y, a, f, g))], 1, shift=4)
        m = 9.0 if ref in CORRALES else 4.0
        tmp = np.zeros((N, N), np.uint8)
        cv2.fillPoly(tmp, [q(PC.esquinas(x, y, a, f, g, m))], 1, shift=4)
        pisada = np.maximum(pisada, tmp * 0.85)
    for ref, w, pts in pl.calles:
        if ref == "camino_piedra":
            cv2.polylines(piedra, [q(pts)], False, 1.0, max(1, int(round(w * K))), shift=4, lineType=cv2.LINE_AA)
            cv2.polylines(tierra, [q(pts)], False, 0.7, max(1, int(round((w + 2.4) * K))), shift=4, lineType=cv2.LINE_AA)
        else:
            cv2.polylines(tierra, [q(pts)], False, 1.0, max(1, int(round(w * K))), shift=4, lineType=cv2.LINE_AA)
    for ref, w, pts in pl.calles:   # franja de hierba en medio de los caminos de tierra (las ruedas van por los lados)
        if ref != "camino_piedra":
            cv2.polylines(tierra, [q(pts)], False, 0.62, max(1, int(round(1.0 * K))), shift=4, lineType=cv2.LINE_AA)
    pisada = cv2.GaussianBlur(pisada, (0, 0), 2.5 * K)
    piedra = cv2.GaussianBlur(piedra, (0, 0), 0.35 * K)
    tierra = cv2.GaussianBlur(tierra, (0, 0), 0.6 * K)
    piedra_sola = np.clip(piedra, 0, 1)
    tierra = np.clip(tierra - piedra_sola, 0, 1)
    img = np.dstack([piedra_sola, tierra, np.clip(pisada, 0, 1)])
    os.makedirs(os.path.join(GEN, "ciudades"), exist_ok=True)
    cv2.imwrite(os.path.join(GEN, "ciudades", "T_SueloPlano_%s.png" % pl.id), (img[:, :, ::-1] * 255).round().astype(np.uint8))
    # Cesped del dispersor: nada en calles, caminos, patios ni dentro de los edificios (255 = normal)
    quita = np.clip(1.1 - 1.4 * np.maximum(np.maximum(piedra_sola, tierra), pisada * 0.95), 0, 1)
    quita[cv2.dilate(ocupado, np.ones((3, 3), np.uint8)) > 0] = 0
    quita = cv2.resize(quita, (LADO_CESPED, LADO_CESPED), interpolation=cv2.INTER_AREA)
    esq_cm = ((pl.cx + ox) * 100.0, (pl.cy + oy) * 100.0)
    with open(os.path.join(RAIZ, "Content", "DatosJuego", "suelo_%s.bin" % pl.id), "wb") as f:
        f.write(b"HSM1" + struct.pack("<iddd", LADO_CESPED, esq_cm[0], esq_cm[1], lado * 100.0))
        f.write((quita * 255).round().astype(np.uint8).tobytes())
    with open(os.path.join(GEN, "ciudades", "suelo_plano_%s.json" % pl.id), "w", encoding="utf-8") as f:
        json.dump({"plano": pl.id, "esquina_cm": [round(v, 1) for v in esq_cm], "lado_cm": round(lado * 100.0, 1)}, f, indent=1)
    print("Suelo: mascara %d px para %.0f m (%.2f m por px), cesped %d px" % (N, lado, lado / N, LADO_CESPED))
    if vista:
        v = np.full((N, N, 3), (70, 130, 80), np.float32)
        for w_, col in ((img[:, :, 2], (90, 120, 150)), (img[:, :, 1], (60, 100, 150)), (img[:, :, 0], (190, 190, 190))):
            v = v * (1 - w_[..., None]) + np.array(col, np.float32) * w_[..., None]
        v[ocupado > 0] = (40, 60, 150)
        cv2.imwrite(os.path.join(GEN, "vistas", "suelo_plano_%s.png" % pl.id), cv2.resize(v.astype(np.uint8), (2048, 2048)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plano", nargs="?", default="E5")
    ap.add_argument("--vista", action="store_true")
    ap.add_argument("--solo_suelo", action="store_true")
    a = ap.parse_args()
    pl = Plano(a.plano)
    print("Plano %s: %d edificios, %d calles y caminos, %d zonas" % (pl.id, len(pl.edificios), len(pl.calles), len(pl.zonas)))
    os.makedirs(os.path.join(GEN, "vistas"), exist_ok=True)
    if not a.solo_suelo:
        alturas(pl, a.vista)
    suelo(pl, a.vista)


if __name__ == "__main__":
    main()
