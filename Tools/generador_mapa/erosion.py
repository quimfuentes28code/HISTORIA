"""Erosion hidraulica por gotas (seccion 4.2), vectorizada: muchas gotas avanzan a la vez.

Parametros del encargo: inercia 0,06, capacidad 3, erosion 0,07, deposito 0,12, evaporacion 0,03,
gravedad 6, brocha gauss 2, 50 pasos por gota. Alturas en metros, celda de 'celda_m' metros.
"""

import cv2
import numpy as np


def _bilineal(h, x, y):
    ix = x.astype(np.int32)
    iy = y.astype(np.int32)
    fx = x - ix
    fy = y - iy
    h00 = h[iy, ix]
    h10 = h[iy, ix + 1]
    h01 = h[iy + 1, ix]
    h11 = h[iy + 1, ix + 1]
    gx = (h10 - h00) * (1 - fy) + (h11 - h01) * fy
    gy = (h01 - h00) * (1 - fx) + (h11 - h10) * fx
    alt = h00 * (1 - fx) * (1 - fy) + h10 * fx * (1 - fy) + h01 * (1 - fx) * fy + h11 * fx * fy
    return alt, gx, gy, ix, iy, fx, fy


def erosionar(h, prob_nacer, n_gotas, rng, pasos=50, inercia=0.06, capacidad=3.0, erosion=0.07,
              deposito=0.12, evaporacion=0.03, gravedad=6.0, brocha=2.0, celda_m=15.7, lote=40000,
              cap_min=0.01, mascara_valida=None, informe=None):
    """Devuelve el cambio de altura (m). 'h' no se modifica."""
    alto, ancho = h.shape
    # Trabajamos en "unidades de celda" para que las pendientes sean adimensionales
    hu = (h / celda_m).astype(np.float32).copy()
    original = hu.copy()
    p = prob_nacer.ravel().astype(np.float64)
    p = p / p.sum()
    hechas = 0
    while hechas < n_gotas:
        n = min(lote, n_gotas - hechas)
        idx = rng.choice(p.size, size=n, p=p)
        x = (idx % ancho).astype(np.float32) + rng.random(n, dtype=np.float32)
        y = (idx // ancho).astype(np.float32) + rng.random(n, dtype=np.float32)
        x = np.clip(x, 1, ancho - 2.001)
        y = np.clip(y, 1, alto - 2.001)
        dx = np.zeros(n, np.float32)
        dy = np.zeros(n, np.float32)
        vel = np.ones(n, np.float32)
        agua = np.ones(n, np.float32)
        sed = np.zeros(n, np.float32)
        vivas = np.ones(n, bool)
        for _ in range(pasos):
            ii = np.nonzero(vivas)[0]
            if ii.size == 0:
                break
            alt, gx, gy, ix, iy, fx, fy = _bilineal(hu, x[ii], y[ii])
            ndx = dx[ii] * inercia - gx * (1 - inercia)
            ndy = dy[ii] * inercia - gy * (1 - inercia)
            largo = np.sqrt(ndx * ndx + ndy * ndy)
            parada = largo < 1e-6
            largo[parada] = 1.0
            ndx /= largo
            ndy /= largo
            nx = x[ii] + ndx
            ny = y[ii] + ndy
            fuera = (nx < 1) | (nx >= ancho - 2) | (ny < 1) | (ny >= alto - 2) | parada
            nxc = np.clip(nx, 1, ancho - 2.001)
            nyc = np.clip(ny, 1, alto - 2.001)
            nueva, _, _, _, _, _, _ = _bilineal(hu, nxc, nyc)
            dh = nueva - alt
            c = np.maximum(-dh * vel[ii] * agua[ii] * capacidad, cap_min)
            s = sed[ii]
            depositar = (s > c) | (dh > 0)
            cant_dep = np.where(dh > 0, np.minimum(dh, s), (s - c) * deposito)
            cant_dep = np.where(depositar, cant_dep, 0.0).astype(np.float32)
            cant_ero = np.where(depositar, 0.0, np.minimum((c - s) * erosion, -dh * 0.5)).astype(np.float32)
            cant_ero = np.maximum(cant_ero, 0.0)
            # deposito bilineal en las 4 esquinas
            w00 = (1 - fx) * (1 - fy)
            w10 = fx * (1 - fy)
            w01 = (1 - fx) * fy
            w11 = fx * fy
            delta = np.zeros_like(hu)
            np.add.at(delta, (iy, ix), cant_dep * w00)
            np.add.at(delta, (iy, ix + 1), cant_dep * w10)
            np.add.at(delta, (iy + 1, ix), cant_dep * w01)
            np.add.at(delta, (iy + 1, ix + 1), cant_dep * w11)
            # erosion repartida con brocha gaussiana (se aplica como mapa y se difumina)
            ero = np.zeros_like(hu)
            np.add.at(ero, (iy, ix), cant_ero * w00)
            np.add.at(ero, (iy, ix + 1), cant_ero * w10)
            np.add.at(ero, (iy + 1, ix), cant_ero * w01)
            np.add.at(ero, (iy + 1, ix + 1), cant_ero * w11)
            ero = cv2.GaussianBlur(ero, (0, 0), brocha * 0.5)
            # muchas gotas a la vez en el mismo valle: se limita el cambio por paso para evitar inestabilidades
            hu += np.minimum(delta, 0.25) - np.minimum(ero, 0.25)
            sed[ii] = s - cant_dep + cant_ero
            vel[ii] = np.sqrt(np.maximum(vel[ii] ** 2 - dh * gravedad, 0.0))
            agua[ii] *= (1 - evaporacion)
            dx[ii] = ndx
            dy[ii] = ndy
            x[ii] = nxc
            y[ii] = nyc
            vivas[ii[fuera]] = False
            if mascara_valida is not None:
                vivas[ii] &= mascara_valida[nyc.astype(np.int32), nxc.astype(np.int32)]
        hechas += n
        if informe:
            informe("  erosion: %d / %d gotas" % (hechas, n_gotas))
    return (hu - original) * celda_m
