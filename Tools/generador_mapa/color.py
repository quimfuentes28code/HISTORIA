"""Seccion 7: textura de color, capas de pintura (9) y mascaras de bioma (PCG)."""

import cv2
import numpy as np

import parametros as PR
from relieve import smoothstep
from ruido import fbm_reducido

NORTE = {'llanura_nevada', 'taiga', 'cordillera', 'glaciar'}
# Fraccion de nieve en el suelo por bioma (el resto de biomas del norte: 1)
NIEVE_SUELO = {'llanura_nevada': 1.0, 'cordillera': 1.0, 'glaciar': 1.0, 'taiga': 0.55, 'volcanico': 0.10}
SIN_NIEVE = {'canon', 'desierto'}
ROCA = {  # color de roca por bioma (por defecto gris)
    'montana_oeste': (150, 124, 88), 'jungla': (126, 110, 84), 'volcanico': (34, 30, 30),
    'canon': (160, 72, 46), 'bosque_muerto': (120, 96, 74), 'desierto': (190, 150, 110),
}
ROCA_GRIS = (118, 114, 110)
NIEVE = (238, 243, 248)
HIELO = (196, 220, 238)
ARENA = (214, 198, 156)
BARRO = (72, 62, 44)
BOSQUE = {'pinar', 'jungla', 'bosque_este', 'taiga', 'cerezos', 'bosque_muerto'}


def _campo_bioma(pesos, valores, por_defecto, shape):
    """Mezcla un valor (escalar o RGB) por bioma con los pesos normalizados."""
    dim = len(por_defecto) if isinstance(por_defecto, tuple) else 1
    out = np.zeros(shape + (dim,), np.float32)
    total = np.zeros(shape, np.float32)
    for b, w in pesos.items():
        v = valores.get(b, por_defecto)
        v = np.array(v if isinstance(v, tuple) else (v,), np.float32)
        out += w[..., None] * v
        total += w
    total = np.maximum(total, 1e-6)
    out /= total[..., None]
    return out if dim > 1 else out[..., 0]


def generar(h, sd, datos, pesos, rejilla, rng, informe):
    H, W = h.shape
    esp = PR.ESPACIADO_M
    tierra = sd > 0
    lago = rejilla.subir(datos['lago_clase'], cv2.INTER_NEAREST) > 0.5
    helado = (rejilla.subir(datos['mar_helado'].astype(np.float32)) > 0.5) & ~tierra

    # Pendiente (grados)
    gy, gx = np.gradient(h, esp)
    pend = np.degrees(np.arctan(np.hypot(gx, gy))).astype(np.float32)
    del gx, gy
    informe("  pendiente")

    # Campos por bioma a resolucion de pixel -> vertices
    shape_px = next(iter(pesos.values())).shape
    pal = {b: PR.PAL[b] for b in pesos}
    base = rejilla.subir(_campo_bioma(pesos, pal, (128, 128, 100), shape_px)[..., 0]), \
        rejilla.subir(_campo_bioma(pesos, pal, (128, 128, 100), shape_px)[..., 1]), \
        rejilla.subir(_campo_bioma(pesos, pal, (128, 128, 100), shape_px)[..., 2])
    col = np.stack(base, -1)
    roca_c = _campo_bioma(pesos, ROCA, ROCA_GRIS, shape_px)
    roca_c = np.stack([rejilla.subir(roca_c[..., i]) for i in range(3)], -1)
    nieve_suelo = rejilla.subir(_campo_bioma(pesos, NIEVE_SUELO, 0.0, shape_px))
    sin_nieve = rejilla.subir(_campo_bioma(pesos, {b: 1.0 for b in SIN_NIEVE}, 0.0, shape_px))
    norte = rejilla.subir(_campo_bioma(pesos, {b: 1.0 for b in NORTE}, 0.0, shape_px))
    # Solo los pesos que hacen falta (cada campo a resolucion de vertice ocupa ~120 MB)
    w = {b: rejilla.subir(pesos[b]) for b in ('canon', 'pantano', 'glaciar', 'volcanico', 'desierto') if b in pesos}
    w['_bosque'] = rejilla.subir(sum(pesos[b] for b in BOSQUE if b in pesos and b != 'taiga') + 0.45 * pesos.get('taiga', 0))
    w['_hierba'] = rejilla.subir(sum(pesos[b] for b in ('sabana', 'pradera_este', 'llanura_oeste', 'islas') if b in pesos)
                                 + 0.2 * pesos.get('llanura_nevada', 0))
    informe("  campos por bioma")

    # Variacion de tono en tres escalas (+-18 %, +-10 %, +-6 %)
    n1 = fbm_reducido(H, W, 3000 / esp, 3, rng, 8)
    n2 = fbm_reducido(H, W, 600 / esp, 3, rng, 4)
    n3 = fbm_reducido(H, W, 90 / esp, 2, rng, 1)
    tono = 1.0 + 0.18 * n1 + 0.10 * n2 + 0.06 * n3
    col *= tono[..., None]
    # Variacion de matiz leve (verdes mas amarillos o mas azules)
    col[..., 0] *= 1.0 + 0.05 * n2
    informe("  variacion de tono")

    # Roca en pendientes de 28-42 grados
    k_roca = smoothstep(28.0, 42.0, pend + 4.0 * n3)
    k_roca = np.maximum(k_roca, w.get('canon', 0) * 0.35)
    # Estratos en el canon
    estratos = 1.0 + 0.13 * np.sin(h * (2 * np.pi / 70.0)) * w.get('canon', 0)
    roca_final = roca_c * estratos[..., None] * (1.0 + 0.08 * n2)[..., None]
    col = col * (1 - k_roca[..., None]) + roca_final * k_roca[..., None]

    # Nieve por altura (1450 +- 250) y en el suelo del norte hasta 30-45 grados
    umbral = 1450.0 + 250.0 * n1 * 2
    k_alt = smoothstep(umbral - 120, umbral + 120, h)
    k_suelo = nieve_suelo * (1.0 - smoothstep(30.0, 45.0, pend))
    k_nieve = np.clip(np.maximum(k_alt * (1 - smoothstep(38, 55, pend)), k_suelo), 0, 1) * (1 - sin_nieve)
    k_nieve *= smoothstep(-0.35, 0.05, n3 * 0.6 + (k_nieve - 0.5))  # bordes con ruido
    glac = w.get('glaciar', np.zeros_like(h))
    col = col * (1 - k_nieve[..., None]) + np.array(NIEVE, np.float32) * k_nieve[..., None]
    hielo_k = np.clip(glac * (1 - k_roca), 0, 1) * 0.65
    col = col * (1 - hielo_k[..., None]) + np.array(HIELO, np.float32) * hielo_k[..., None]
    informe("  roca y nieve")

    # Arena de playa: 15-70 m junto a la costa y por debajo de 2-9 m (salvo norte y pantano)
    dist_m = np.maximum(sd, 0) * PR.M_POR_PX
    ancho_playa = 15 + 55 * (0.5 + 0.5 * n2)
    alto_playa = 2 + 7 * (0.5 + 0.5 * n1)
    k_playa = (1 - smoothstep(ancho_playa * 0.7, ancho_playa, dist_m)) * (1 - smoothstep(alto_playa * 0.7, alto_playa, h))
    k_playa *= (1 - norte) * (1 - w.get('pantano', 0)) * (1 - k_roca) * tierra
    col = col * (1 - k_playa[..., None]) + np.array(ARENA, np.float32) * k_playa[..., None]
    # Barro en el pantano (zonas bajas)
    k_barro = w.get('pantano', 0) * (0.35 + 0.45 * smoothstep(0.0, 0.5, n2 + 0.2))
    col = col * (1 - k_barro[..., None]) + np.array(BARRO, np.float32) * k_barro[..., None]
    informe("  playa y barro")

    # Fondo del agua: de arena a oscuro segun la profundidad
    prof = np.maximum(-h, 0)
    k_prof = smoothstep(0, 60, prof)
    fondo_mar = np.array(ARENA, np.float32) * (1 - k_prof[..., None]) + np.array(PR.PAL['mar'], np.float32) * 0.55 * k_prof[..., None]
    k_prof_l = smoothstep(0, 25, prof)
    fondo_lago = np.array(ARENA, np.float32) * (1 - k_prof_l[..., None]) + np.array(PR.PAL['lago'], np.float32) * 0.6 * k_prof_l[..., None]
    agua = ~tierra
    col = np.where((agua & lago)[..., None], fondo_lago, col)
    col = np.where((agua & ~lago)[..., None], fondo_mar, col)
    col = np.where(helado[..., None], np.array(PR.PAL['mar_helado'], np.float32) * (0.95 + 0.05 * tono[..., None]), col)
    # Lecho de rios, charcas y oasis (dentro de tierra pero bajo el nivel del mar)
    lecho = tierra & (h < 0)
    col = np.where(lecho[..., None], np.array(ARENA, np.float32) * 0.7, col)
    col = np.clip(col, 0, 255).astype(np.uint8)
    del roca_c, roca_final, fondo_mar, fondo_lago, estratos
    informe("  color terminado")

    # ----- 9 capas de pintura (suman 255) -----
    def g(b):
        return w.get(b, 0)
    bosque = g('_bosque')
    capas = {
        'Nieve': k_nieve,
        'Hielo': np.maximum(hielo_k / 0.65, helado.astype(np.float32)) * (1 - k_nieve * 0.5),
        'Roca': k_roca * (1 - g('canon')) * (1 - g('volcanico')),
        'RocaRoja': np.maximum(k_roca, 0.6) * g('canon'),
        'Ceniza': g('volcanico') * (1 - k_nieve),
        'Arena': np.maximum(k_playa, g('desierto')) + (agua & ~helado) * 1.0 + lecho * 1.0,
        'Barro': k_barro,
        'SueloBosque': bosque,
        'Hierba': g('_hierba') + 0.02,
    }
    orden_capas = ['Hierba', 'SueloBosque', 'Roca', 'RocaRoja', 'Ceniza', 'Arena', 'Barro', 'Nieve', 'Hielo']
    # Las capas "de encima" (roca, nieve, arena, barro, hielo) quitan espacio a las de suelo
    encima = ['Nieve', 'Hielo', 'Roca', 'RocaRoja', 'Arena', 'Barro']
    resto = np.ones_like(h)
    finales = {}
    for c in encima:
        v = np.clip(np.asarray(capas[c], np.float32), 0, 1) * resto
        finales[c] = v
        resto = resto - v
    suelo = ['Ceniza', 'SueloBosque', 'Hierba']
    tot = sum(np.clip(np.asarray(capas[c], np.float32), 0, None) for c in suelo) + 1e-6
    for c in suelo:
        finales[c] = np.clip(np.asarray(capas[c], np.float32), 0, None) / tot * resto
    # Cuantizar a 255 exactos (por trozos de filas, para no gastar mucha memoria)
    capas_u8 = {c: np.zeros(h.shape, np.uint8) for c in orden_capas}
    for f0 in range(0, H, 400):
        f1 = min(H, f0 + 400)
        pila = np.stack([np.asarray(finales[c][f0:f1], np.float32) for c in orden_capas], -1) * 255.0
        ent = np.floor(pila).astype(np.int16)
        falta = 255 - ent.sum(-1)
        mayor = np.argmax(pila - ent + (pila > 0) * 0.01, -1)
        np.put_along_axis(ent, mayor[..., None], np.take_along_axis(ent, mayor[..., None], -1) + falta[..., None], -1)
        for k, c in enumerate(orden_capas):
            capas_u8[c][f0:f1] = np.clip(ent[..., k], 0, 255)
    informe("  capas de pintura")
    return col, capas_u8
