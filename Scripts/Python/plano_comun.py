"""Calculos de los planos de Unreal Map Builder que se usan dentro y fuera de Unreal (sin 'import unreal').

Lo usan Scripts/Python/construir_plano.py (coloca los edificios) y Tools/terreno_plano.py (aplana el terreno
debajo de cada edificio). Asi los dos calculan el mismo sitio, giro y tamano para cada edificio montado (kit).
"""

import json
import math
import os
import zlib

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def ruta_absoluta(r):
    return r if os.path.isabs(r) else os.path.join(RAIZ, r)


def ruta_plano(r):
    """El plano adaptado al juego (Tools/adaptar_plano.py) si existe; si no, el original."""
    r = ruta_absoluta(r)
    a = os.path.join(os.path.dirname(r), "adaptados", os.path.basename(r))
    return a if os.path.exists(a) else r


def cargar(ruta_plano_json, ruta_catalogo=None):
    """(plano, catalogo {id: entrada}, kits {id: kit}). El catalogo extra pisa al del plano."""
    with open(ruta_plano(ruta_plano_json), encoding="utf-8") as f:
        plano = json.load(f)
    cat = {c["id"]: c for c in plano["catalogo"]["elementos"]}
    kits = {}
    if ruta_catalogo:
        with open(ruta_absoluta(ruta_catalogo), encoding="utf-8") as f:
            extra = json.load(f)
        for c in extra["elementos"]:
            cat[c["id"]] = c
        if extra.get("kits_archivo") and os.path.exists(ruta_absoluta(extra["kits_archivo"])):
            with open(ruta_absoluta(extra["kits_archivo"]), encoding="utf-8") as f:
                kits = json.load(f)["kits"]
    return plano, cat, kits


def azar(texto, sal=""):
    """Numero entre 0 y 1 fijo para cada texto (sale igual en cada PC)."""
    return (zlib.crc32((texto + sal).encode("utf-8")) % 100000) / 100000.0


def colocacion_kit(e, c, kit):
    """(giro, escala, ancho, fondo) de un edificio montado: el lado largo del kit con el del plano, la mitad de
    las veces dado la vuelta, y la escala del catalogo ("escala_kit": numero o [min, max]) o la que cabe."""
    esc = float(e.get("escala", 1.0))
    w, d = c["medidas"][0] * esc, c["medidas"][1] * esc
    kw, kd = kit["medidas"][0], kit["medidas"][1]
    giro = float(e.get("giro", 0.0))
    if (w >= d) != (kw >= kd):
        giro += 90.0
        kw, kd = kd, kw
    if zlib.crc32(e["id"].encode("utf-8")) % 2:
        giro += 180.0
    ek = c.get("escala_kit")
    if isinstance(ek, (list, tuple)):
        s = ek[0] + (ek[1] - ek[0]) * azar(e["id"], "escala")
    elif ek:
        s = float(ek)
    else:
        s = min(w / max(0.1, kw), d / max(0.1, kd))
        s = max(c.get("escala_min", 0.8), min(c.get("escala_max", 1.3), s))
    return giro, s, kw * s, kd * s


def repartir_kits(plano, cat, kits):
    """{id del elemento: (kit_id, giro, escala, ancho, fondo)} con los kits por turnos, en el orden del plano."""
    turno, res = {}, {}
    for e in plano["elementos"]:
        if e["tipo"] not in ("edificio", "objeto"):
            continue
        c = cat.get(e["ref"])
        if not c or not c.get("kits"):
            continue
        n = turno.get(e["ref"], 0)
        turno[e["ref"]] = n + 1
        kid = c["kits"][n % len(c["kits"])]
        if kid in kits:
            res[e["id"]] = (kid,) + colocacion_kit(e, c, kits[kid])
    return res


def esquinas(x, y, ancho, fondo, giro, margen=0.0):
    a = math.radians(giro)
    ca, sa = math.cos(a), math.sin(a)
    w, d = ancho / 2.0 + margen, fondo / 2.0 + margen
    return [(x + lx * ca - ly * sa, y + lx * sa + ly * ca) for lx, ly in ((-w, -d), (w, -d), (w, d), (-w, d))]
