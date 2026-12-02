"""Seccion 4: relieve. Campos base a resolucion de pixel del mapa; detalle a resolucion de vertice."""

import math

import cv2
import numpy as np
from scipy import ndimage

import parametros as PR
from ruido import crestas_musgrave, fbm, fbm_reducido, octava
from erosion import erosionar


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Rejilla:
    """Conversiones entre el lienzo en px (2576 x 1960) y la rejilla de vertices (6351 x 4827)."""

    def __init__(self):
        self.vx = np.arange(PR.VERT_X, dtype=np.float32)
        self.vy = np.arange(PR.VERT_Y, dtype=np.float32)
        self.mx = np.broadcast_to((self.vx / PR.PX_A_VERT)[None, :], (PR.VERT_Y, PR.VERT_X)).astype(np.float32)
        self.my = np.broadcast_to((self.vy / PR.PX_A_VERT)[:, None], (PR.VERT_Y, PR.VERT_X)).astype(np.float32)

    def subir(self, campo_px, interp=cv2.INTER_LINEAR):
        return cv2.remap(campo_px.astype(np.float32), self.mx, self.my, interpolation=interp, borderMode=cv2.BORDER_REPLICATE)

    @staticmethod
    def subir_medio(campo_medio):
        """Media resolucion (celda = 2 vertices) -> vertices."""
        h, w = PR.VERT_Y, PR.VERT_X
        mx = np.broadcast_to((np.arange(w, dtype=np.float32) / 2.0)[None, :], (h, w))
        my = np.broadcast_to((np.arange(h, dtype=np.float32) / 2.0)[:, None], (h, w))
        return cv2.remap(campo_medio.astype(np.float32), np.ascontiguousarray(mx), np.ascontiguousarray(my),
                         interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def extender_lienzo(m, valor):
    """Anade filas al sur hasta el alto del lienzo (mar)."""
    extra = PR.LIENZO_ALTO - m.shape[0]
    if extra <= 0:
        return m[:PR.LIENZO_ALTO]
    relleno = np.full((extra,) + m.shape[1:], valor, m.dtype)
    return np.concatenate([m, relleno], axis=0)


def rellenar_agua(campo, tierra):
    """Copia en el agua el valor de la tierra mas cercana (para difuminar sin arrastrar ceros)."""
    _, (iy, ix) = ndimage.distance_transform_edt(~tierra, return_indices=True)
    return campo[iy, ix]


def campos_base(bio, tierra, img_gris, informe):
    """Altura base, amplitudes (col, cre * perfil), rampa costera R y pista de picos. Todo en px."""
    shape = bio.shape
    num = {k: np.zeros(shape, np.float32) for k in ('h', 'col', 'cre', 'R')}
    den = np.zeros(shape, np.float32)
    pesos = {}
    for nombre in PR.BIOMAS:
        m = bio == PR.IDX[nombre]
        if not m.any():
            continue
        par = PR.PAR[nombre]
        d = ndimage.distance_transform_edt(m).astype(np.float32)
        hb = par['base'] + par['sube'] * smoothstep(0, par['D'], d)
        L = PR.PERFIL_MACIZO.get(nombre)
        perfil = (0.2 + 0.8 * smoothstep(0, L, d)) if L else np.ones(shape, np.float32)
        w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 7)
        pesos[nombre] = w
        num['h'] += w * np.where(m, hb, par['base'])
        num['col'] += w * par['col']
        num['cre'] += w * par['cre'] * np.where(m, perfil, 0.2 if L else 1.0)
        num['R'] += w * par['R']
        den += w
    den = np.maximum(den, 1e-6)
    out = {k: v / den for k, v in num.items()}
    for k in out:
        out[k] = rellenar_agua(out[k], tierra)
    out['h'] = 0.55 * out['h'] + 0.45 * cv2.GaussianBlur(out['h'], (0, 0), 18)
    # Pista de los picos dibujados: paso alto de la luminancia
    g = img_gris.astype(np.float32)
    pista = (cv2.GaussianBlur(g, (0, 0), 5) - cv2.GaussianBlur(g, (0, 0), 30)) / 40.0
    out['pista'] = np.clip(pista, -1.5, 1.5)
    # pesos normalizados por bioma (para dunas, canon, karst, color)
    for k in pesos:
        pesos[k] = pesos[k] / den
    informe("  campos base listos")
    return out, pesos


def distancia_con_signo(tierra):
    """>0 en tierra (px hasta el agua), <0 en el agua (px hasta la tierra)."""
    dt = ndimage.distance_transform_edt(tierra).astype(np.float32)
    da = ndimage.distance_transform_edt(~tierra).astype(np.float32)
    return dt - da


def generar(datos, rng, informe, gotas=520000):
    """datos: dict con bio, tierra, mar, lago, mar_helado, charcas, oasis (lienzo en px) e img (BGR)."""
    R = Rejilla()
    bio = datos['bio']
    tierra = datos['tierra']
    gris = cv2.cvtColor(datos['img'], cv2.COLOR_BGR2GRAY)
    gris = extender_lienzo(gris, int(gris[-1].mean()))

    base, pesos = campos_base(bio, tierra, gris, informe)
    H, W = PR.VERT_Y, PR.VERT_X

    # ----- Base y amplitudes a resolucion de vertice -----
    h = R.subir(base['h'], cv2.INTER_CUBIC)
    col = R.subir(base['col'])
    informe("  base subida a vertices")

    # Colinas: 2,4 x col x (0,6 fBm(5 km) + 0,4 fBm(1,5 km))
    lam5 = 5000.0 / PR.ESPACIADO_M
    lam15 = 1500.0 / PR.ESPACIADO_M
    colinas = 0.6 * fbm_reducido(H, W, lam5, 7, rng, 4) + 0.4 * fbm_reducido(H, W, lam15, 7, rng, 2)
    h += 2.4 * col * colinas
    del colinas, col
    informe("  colinas")

    # ----- Crestas a media resolucion -----
    hm, wm = (H + 1) // 2, (W + 1) // 2
    cre_m = cv2.resize(R.subir(base['cre']), (wm, hm), interpolation=cv2.INTER_AREA)
    pista_m = cv2.resize(R.subir(base['pista']), (wm, hm), interpolation=cv2.INTER_AREA)
    lam7 = 7000.0 / (2 * PR.ESPACIADO_M)
    cr = crestas_musgrave(hm, wm, lam7, 9, rng, deformacion=lam7 * 0.25)
    zona = cre_m > 300
    lo, hi = np.percentile(cr[zona], 3), np.percentile(cr[zona], 99.7)
    cr = np.clip((cr - lo) / (hi - lo), 0.0, 1.15)
    crestas_m = cre_m * (cr + 0.18 * pista_m)
    crestas_m = np.maximum(crestas_m, -0.1 * cre_m)
    h += R.subir_medio(crestas_m)
    del cr, crestas_m, pista_m
    informe("  crestas")

    # ----- Volcanes -----
    yy = R.vy[:, None] / PR.PX_A_VERT
    xx = R.vx[None, :] / PR.PX_A_VERT
    for i, (cx, cy, cumbre, rad) in enumerate(PR.VOLC):
        x0, x1 = int(max(0, (cx - 2.3 * rad) * PR.PX_A_VERT)), int(min(W, (cx + 2.3 * rad) * PR.PX_A_VERT))
        y0, y1 = int(max(0, (cy - 2.3 * rad) * PR.PX_A_VERT)), int(min(H, (cy + 2.3 * rad) * PR.PX_A_VERT))
        sx = xx[:, x0:x1] - cx
        sy = yy[y0:y1, :] - cy
        r = np.sqrt(sx * sx + sy * sy)
        th = np.arctan2(sy, sx)
        f1, f2 = rng.uniform(0, 2 * math.pi, 2)
        borde = 1.0 + 0.08 * np.sin(5 * th + f1) + 0.04 * np.sin(11 * th + f2)
        re = r / borde
        cono = np.clip(1.0 - re / (2 * rad), 0.0, 1.0) ** 1.7
        # barrancos radiales (10 %)
        ruido_ang = octava(y1 - y0, x1 - x0, 40, rng) * 1.5
        barr = np.abs(np.sin(14 * th + f1 + ruido_ang))
        cono *= 1.0 - 0.10 * (1.0 - barr) * smoothstep(0.1 * rad, 1.2 * rad, re)
        # crater (10 % de la altura en r < 0,24 R)
        crater = 0.10 * (1.0 - smoothstep(0.0, 0.24 * rad, re)) ** 0.7
        hv = cumbre * (cono - crater)
        trozo = h[y0:y1, x0:x1]
        # union suave con el terreno (max suave)
        k = 40.0
        hv_m = 0.5 * (trozo + hv + np.sqrt((trozo - hv) ** 2 + k * k))
        mezcla = smoothstep(2.0 * rad, 1.6 * rad, re)
        h[y0:y1, x0:x1] = trozo + (hv_m - trozo) * mezcla
    informe("  volcanes")

    # ----- Dunas (desierto) -----
    w_des = R.subir(pesos.get('desierto', np.zeros_like(base['h'])))
    if w_des.max() > 0:
        ys, xs = np.nonzero(w_des > 0.01)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        Y = (np.arange(y0, y1, dtype=np.float32)[:, None]) * PR.ESPACIADO_M
        X = (np.arange(x0, x1, dtype=np.float32)[None, :]) * PR.ESPACIADO_M
        a = math.radians(35)
        u = X * math.cos(a) + Y * math.sin(a)
        v = -X * math.sin(a) + Y * math.cos(a)
        warp = fbm_reducido(y1 - y0, x1 - x0, 1200 / PR.ESPACIADO_M, 3, rng, 4) * 260.0
        fase = (u + warp) / 460.0 * 2 * math.pi + 0.15 * v / 460.0
        duna = (0.5 + 0.5 * np.sin(fase))
        duna = duna ** 1.6  # crestas mas agudas
        fase2 = (u * 0.7 + v * 0.7 + warp * 0.5) / 180.0 * 2 * math.pi
        dunas = 26.0 * duna + 5.0 * (0.5 + 0.5 * np.sin(fase2))
        h[y0:y1, x0:x1] += dunas * w_des[y0:y1, x0:x1]
        del u, v, warp, fase, duna, fase2, dunas
    del w_des
    informe("  dunas")

    # ----- Canon -----
    w_can = R.subir(pesos.get('canon', np.zeros_like(base['h'])))
    if w_can.max() > 0:
        ys, xs = np.nonzero(w_can > 0.01)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        hh, ww = y1 - y0, x1 - x0
        meseta = 330.0 + 40.0 * fbm_reducido(hh, ww, 3000 / PR.ESPACIADO_M, 3, rng, 4)
        c1 = np.abs(fbm_reducido(hh, ww, 2500 / PR.ESPACIADO_M, 4, rng, 2))
        c2 = np.abs(fbm_reducido(hh, ww, 1100 / PR.ESPACIADO_M, 3, rng, 2))
        canal = np.maximum(1.0 - smoothstep(0.03, 0.13, c1), 0.7 * (1.0 - smoothstep(0.02, 0.08, c2)))
        hc = meseta - 190.0 * canal
        terr = np.floor(hc / 38.0) * 38.0 + 38.0 * smoothstep(0.75, 1.0, (hc / 38.0) % 1.0)
        hc = hc * 0.25 + terr * 0.75
        wc = w_can[y0:y1, x0:x1]
        h[y0:y1, x0:x1] = h[y0:y1, x0:x1] * (1 - wc) + hc * wc
        del meseta, c1, c2, canal, hc, terr
    del w_can
    informe("  canon")

    # ----- Cerezos: torres karsticas y colinas del noreste -----
    w_cer = R.subir(pesos.get('cerezos', np.zeros_like(base['h'])))
    x_px0 = int(2000 * PR.PX_A_VERT)
    ys, xs = np.nonzero(w_cer[:, x_px0:] > 0.05)
    if ys.size:
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min() + x_px0, xs.max() + 1 + x_px0
        hh, ww = y1 - y0, x1 - x0
        umbral_x = (2070 + 50 * fbm(hh, 1, 60, 2, rng)[:, 0:1] * 2) * PR.PX_A_VERT
        Xv = np.arange(x0, x1, dtype=np.float32)[None, :]
        zona = smoothstep(umbral_x - 25, umbral_x + 25, Xv)
        n = fbm(hh, ww, 200 / PR.ESPACIADO_M, 2, rng)
        alturas = 150 + 90 * (0.5 + 0.5 * octava(hh, ww, 60, rng))
        torres = smoothstep(0.30, 0.40, n) * alturas
        h[y0:y1, x0:x1] += torres * zona * w_cer[y0:y1, x0:x1]
    for (cx, cy), alto_m, rad in PR.COLINAS_NE:
        y0, y1 = int((cy - rad) * PR.PX_A_VERT), int((cy + rad) * PR.PX_A_VERT) + 1
        x0, x1 = int((cx - rad) * PR.PX_A_VERT), int((cx + rad) * PR.PX_A_VERT) + 1
        rr = np.sqrt((xx[:, x0:x1] - cx) ** 2 + (yy[y0:y1, :] - cy) ** 2) / rad
        perfil = alto_m * (1 - smoothstep(0, 1, rr)) ** 1.3
        h[y0:y1, x0:x1] = np.maximum(h[y0:y1, x0:x1], perfil + 0.3 * (h[y0:y1, x0:x1] - 120) * (rr < 1))
    del w_cer
    informe("  cerezos")

    # ----- Calibrar la cordillera: cumbre maxima ~2650 m antes de la erosion -----
    sd_px = distancia_con_signo(tierra)
    tierra_v = R.subir(sd_px) > 0
    w_cord = R.subir(pesos.get('cordillera', np.zeros_like(base['h'])))
    maxc = float(h[(w_cord > 0.5) & tierra_v].max())
    objetivo = 2612.0
    if maxc > 400:
        k = (objetivo - 320.0) / (maxc - 320.0)
        sel = w_cord > 0.0
        h[sel] = np.where(h[sel] > 320.0, 320.0 + (h[sel] - 320.0) * (1 + (k - 1) * w_cord[sel]), h[sel])
        informe("  cordillera calibrada: max %.0f -> %.0f (k=%.3f)" % (maxc, objetivo, k))
    del w_cord

    # ----- Erosion hidraulica a media resolucion -----
    if gotas > 0:
        hm_h = cv2.resize(h, (wm, hm), interpolation=cv2.INTER_AREA)
        informe("  NaN antes de erosion: %d" % int(np.isnan(hm_h).sum()))
        tierra_m = cv2.resize(tierra_v.astype(np.uint8), (wm, hm), interpolation=cv2.INTER_NEAREST).astype(bool)
        prob = np.where(tierra_m, (np.clip(hm_h, 0, None) / 1000.0) ** 1.5 + 0.02, 0.0)
        dh = erosionar(hm_h, prob, gotas, rng, celda_m=2 * PR.ESPACIADO_M, lote=65000,
                       mascara_valida=tierra_m, informe=informe)
        dh = np.clip(dh, -130.0, 45.0) * 0.8
        dh = cv2.GaussianBlur(dh, (0, 0), 0.7)
        h += R.subir_medio(dh)
        del hm_h, dh
    informe("  erosion")

    # ----- Costa, mar y lago -----
    sd = R.subir(sd_px, cv2.INTER_LINEAR)
    Rr = R.subir(base['R'])
    minimo = 1.0 + 0.4 * fbm_reducido(H, W, 60, 2, rng, 4) * 2
    tierra_v = sd > 0
    h_tierra = minimo + (np.maximum(h, minimo) - minimo) * smoothstep(0, Rr, sd)
    lago_v = R.subir(rellenar_agua_clase(datos), cv2.INTER_NEAREST) > 0.5
    d_agua = np.maximum(-sd, 0)
    fondo_mar = -(2.5 + 230.0 * (1 - np.exp(-d_agua / 45.0)))
    fondo_lago = -(2.0 + 58.0 * (1 - np.exp(-d_agua / 22.0)))
    h = np.where(tierra_v, h_tierra, np.where(lago_v, fondo_lago, fondo_mar)).astype(np.float32)
    del h_tierra, fondo_mar, fondo_lago, Rr, minimo
    helado_v = R.subir(datos['mar_helado'].astype(np.float32)) > 0.5
    h[helado_v & ~tierra_v] = 0.5
    informe("  costa")

    # ----- Rios, charcas y oasis: lechos y orillas suaves -----
    for clave, lecho, pend in (('charcas', -1.8, 0.55), ('oasis', -4.0, 0.35)):
        m = datos[clave]
        if not m.any():
            continue
        ys, xs = np.nonzero(m)
        marg = 140
        y0, y1 = max(0, ys.min() - marg), min(m.shape[0], ys.max() + marg)
        x0, x1 = max(0, xs.min() - marg), min(m.shape[1], xs.max() + marg)
        sdp = distancia_con_signo(~m[y0:y1, x0:x1])  # >0 fuera del agua
        sd_full = np.full(m.shape, 1e4, np.float32)
        sd_full[y0:y1, x0:x1] = sdp
        v0, v1 = int(y0 * PR.PX_A_VERT), min(H, int(y1 * PR.PX_A_VERT) + 1)
        u0, u1 = int(x0 * PR.PX_A_VERT), min(W, int(x1 * PR.PX_A_VERT) + 1)
        sdv = cv2.remap(sd_full, R.mx[v0:v1, u0:u1], R.my[v0:v1, u0:u1], cv2.INTER_LINEAR)
        d_v = np.maximum(sdv, 0) * PR.PX_A_VERT
        limite = lecho + 0.4 + pend * d_v ** 1.15
        dentro = sdv <= 0
        trozo = h[v0:v1, u0:u1]
        trozo = np.where(dentro, lecho, np.minimum(trozo, limite))
        tv = tierra_v[v0:v1, u0:u1]
        h[v0:v1, u0:u1] = np.where(tv, trozo, h[v0:v1, u0:u1])
    informe("  rios y oasis")

    # ----- Garganta, poza y faro -----
    def elipse(c, radios, y0, y1, x0, x1):
        ex = (xx[:, x0:x1] - c[0]) / radios[0]
        ey = (yy[y0:y1, :] - c[1]) / radios[1]
        return np.sqrt(ex * ex + ey * ey)

    g = PR.GARGANTA
    cx, cy = g['centro']
    rx, ry = g['radios']
    y0, y1 = int((cy - ry * 1.4) * PR.PX_A_VERT), int((cy + ry * 1.4) * PR.PX_A_VERT)
    x0, x1 = int((cx - rx * 1.4) * PR.PX_A_VERT), int((cx + rx * 1.4) * PR.PX_A_VERT)
    e = elipse(g['centro'], g['radios'], y0, y1, x0, x1)
    f = 1.0 - smoothstep(0.82, 1.0, e)
    trozo = h[y0:y1, x0:x1]
    h[y0:y1, x0:x1] = np.where(tierra_v[y0:y1, x0:x1], trozo + (np.minimum(trozo, g['fondo']) - trozo) * f, trozo)
    p = PR.POZA
    e = elipse(p['centro'], p['radios'], y0, y1, x0, x1)
    f = 1.0 - smoothstep(0.85, 1.0, e)
    trozo = h[y0:y1, x0:x1]
    h[y0:y1, x0:x1] = np.where(tierra_v[y0:y1, x0:x1], trozo + (p['lecho'] - trozo) * f, trozo)

    fa = PR.FARO
    cx, cy = fa['centro']
    rad = fa['radio']
    y0, y1 = int((cy - rad * 1.6) * PR.PX_A_VERT), int((cy + rad * 1.6) * PR.PX_A_VERT)
    x0, x1 = int((cx - rad * 1.6) * PR.PX_A_VERT), int((cx + rad * 1.6) * PR.PX_A_VERT)
    r = np.sqrt((xx[:, x0:x1] - cx) ** 2 + (yy[y0:y1, :] - cy) ** 2) / rad
    islote = fa['alto'][0] + (fa['alto'][1] - fa['alto'][0]) * (1 - smoothstep(0, 0.8, r))
    islote = np.where(r < 1.0, islote * smoothstep(1.0, 0.85, r) + h[y0:y1, x0:x1] * (1 - smoothstep(1.0, 0.85, r)), h[y0:y1, x0:x1])
    h[y0:y1, x0:x1] = np.maximum(h[y0:y1, x0:x1], islote)
    informe("  garganta, poza y faro")

    # ----- Explanadas de los asentamientos -----
    informe_expl = []
    for (ident, nombre, _reg, _org, px, py, rp, suelo_v1, _tam, _nota) in PR.ASENT:
        if ident in PR.SIN_EXPLANADA or rp <= 0:
            continue
        y0, y1 = max(0, int((py - 1.6 * rp) * PR.PX_A_VERT)), min(H, int((py + 1.6 * rp) * PR.PX_A_VERT) + 1)
        x0, x1 = max(0, int((px - 1.6 * rp) * PR.PX_A_VERT)), min(W, int((px + 1.6 * rp) * PR.PX_A_VERT) + 1)
        r = np.sqrt((xx[:, x0:x1] - px) ** 2 + (yy[y0:y1, :] - py) ** 2) / rp
        trozo = h[y0:y1, x0:x1]
        dentro = (r < 0.8) & (trozo > 0.5)
        if not dentro.any():
            continue
        mediana = float(np.median(trozo[dentro]))
        objetivo = float(suelo_v1)
        # Si el terreno local no se parece al de la v1, mandan las alturas aprobadas (tabla 6),
        # salvo que el cambio sea enorme: entonces se usa un punto medio para no crear pozos.
        if abs(mediana - objetivo) > 150:
            objetivo = mediana + math.copysign(150, objetivo - mediana)
        fuerza = 0.88
        plano = objetivo + (trozo - mediana) * (1 - fuerza)
        mezcla = smoothstep(1.5, 0.8, r)
        nuevo = trozo + (plano - trozo) * mezcla
        h[y0:y1, x0:x1] = np.where(trozo > 0.5, nuevo, trozo)
        informe_expl.append((ident, mediana, objetivo))
    informe("  explanadas")
    return h, sd, informe_expl, pesos


def rellenar_agua_clase(datos):
    """1 en el lago (y su entorno de agua mas cercana), 0 en el resto."""
    lago = datos['lago']
    mar = datos['mar']
    clase = np.where(lago, 1.0, np.where(mar, 0.0, -1.0)).astype(np.float32)
    agua = clase >= 0
    _, (iy, ix) = ndimage.distance_transform_edt(~agua, return_indices=True)
    return clase[iy, ix]
