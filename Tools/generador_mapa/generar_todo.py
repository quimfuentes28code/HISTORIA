"""Generador del mapa 3D del gran continente (fase 1 del encargo docs/Encargo_Mapa3D_GranContinente.md).

Uso (desde la raiz del proyecto):
    python Tools/generador_mapa/generar_todo.py
    python Tools/generador_mapa/generar_todo.py --gotas 0          (rapido, sin erosion, para pruebas)

Necesita Python 3.10+ con numpy, scipy y opencv-python-headless.
Lee  SourceAssets/GranContinente/Mapa_Gran_Continente.jpg
Deja SourceAssets/GranContinente/generado/  (alturas PNG 16 bits, texturas, capas, mascaras, datos JSON y vistas previas)
"""

import argparse
import json
import math
import os
import sys
import time

import cv2
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import color as CO  # noqa: E402
import lectura as LE  # noqa: E402
import parametros as PR  # noqa: E402
import relieve as RV  # noqa: E402

RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
T0 = time.time()
LINEAS = []


def informe(texto):
    linea = "%7.1f s  %s" % (time.time() - T0, texto)
    print(linea, flush=True)
    LINEAS.append(texto)


def altura_a_u16(h):
    v = np.round((h - PR.ALTURA_CENTRO_M) / PR.RANGO_M * 32768.0 + 32768.0)
    return np.clip(v, 0, 65535).astype(np.uint16)


def u16_a_altura(v):
    return (v.astype(np.float64) - 32768.0) / 32768.0 * PR.RANGO_M + PR.ALTURA_CENTRO_M


def px_a_vert(px, py):
    return px * PR.PX_A_VERT, py * PR.PX_A_VERT


def vert_a_rel_cm(vx, vy):
    """Posicion relativa a la esquina del landscape, en cm."""
    return vx * PR.ESCALA_XY, vy * PR.ESCALA_XY


def muestrear(h, vx, vy):
    vx = min(max(vx, 0), h.shape[1] - 1.001)
    vy = min(max(vy, 0), h.shape[0] - 1.001)
    x0, y0 = int(vx), int(vy)
    fx, fy = vx - x0, vy - y0
    return float(h[y0, x0] * (1 - fx) * (1 - fy) + h[y0, x0 + 1] * fx * (1 - fy) +
                 h[y0 + 1, x0] * (1 - fx) * fy + h[y0 + 1, x0 + 1] * fx * fy)


def sombreado(h, esp):
    gy, gx = np.gradient(h, esp)
    az, alt = np.radians(315), np.radians(42)
    sl = np.arctan(np.hypot(gx, gy))
    asp = np.arctan2(-gx, gy)
    s = np.sin(alt) * np.cos(sl) + np.cos(alt) * np.sin(sl) * np.cos(az - asp)
    return np.clip(s, 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mapa", default=os.path.join(RAIZ, "SourceAssets", "GranContinente", "Mapa_Gran_Continente.jpg"))
    ap.add_argument("--salida", default=os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado"))
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--gotas", type=int, default=520000)
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    for sub in ("capas", "mascaras_bioma", "vistas"):
        os.makedirs(os.path.join(a.salida, sub), exist_ok=True)
    rng = np.random.default_rng(a.semilla)

    # ---------------- Lectura del mapa 2D ----------------
    informe("Leyendo el mapa 2D: %s" % a.mapa)
    img = LE.cargar_mapa(a.mapa)
    agua = LE.detectar_agua(img)
    bio = LE.mapa_biomas(agua['tierra'], rng)
    informe("Agua y biomas: tierra %.1f %% del mapa 2D" % (agua['tierra'].mean() * 100))

    datos = {k: RV.extender_lienzo(v, False) for k, v in agua.items()}
    datos['mar'] = RV.extender_lienzo(agua['mar'], True)
    datos['tierra'] = ~(datos['mar'] | datos['lago'])
    datos['bio'] = RV.extender_lienzo(bio, 0)
    datos['img'] = img
    datos['lago_clase'] = RV.rellenar_agua_clase(datos)

    # ---------------- Relieve ----------------
    informe("Relieve")
    h, sd, explanadas, pesos = RV.generar(datos, rng, informe, gotas=a.gotas)
    u16 = altura_a_u16(h)
    ruta_h = os.path.join(a.salida, "GranContinente_Alturas_6351x4827.png")
    cv2.imwrite(ruta_h, u16)
    hq = u16_a_altura(u16).astype(np.float32)  # alturas tal como las vera Unreal
    informe("Alturas: %s  min %.1f m  max %.1f m  tierra %.1f %%" % (
        os.path.basename(ruta_h), hq.min(), hq.max(), (hq > 0).mean() * 100))

    # ---------------- Color y capas ----------------
    informe("Color del terreno")
    rej = RV.Rejilla()
    col, capas = CO.generar(h.astype(np.float32), sd, datos, pesos, rej, rng, informe)
    col_tex = cv2.resize(col[..., ::-1], (PR.TEXTURA_COLOR, PR.TEXTURA_COLOR), interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(os.path.join(a.salida, "T_GranContinente_ColorBiomas.jpg"), col_tex, [cv2.IMWRITE_JPEG_QUALITY, 92])
    del col_tex
    for nombre, capa in capas.items():
        cv2.imwrite(os.path.join(a.salida, "capas", "Capa_%s.png" % nombre), capa)
    del capas
    informe("Textura de color 8192 y 9 capas de pintura guardadas")

    # Mapa pintado ajustado a la huella (las filas de mas al sur son mar)
    alto_lienzo = (PR.VERT_Y - 1) / PR.PX_A_VERT
    extra = int(round(alto_lienzo)) - img.shape[0]
    mar_color = img[-6:].reshape(-1, 3).mean(0).astype(np.uint8)
    pintado = np.concatenate([img, np.broadcast_to(mar_color, (extra, img.shape[1], 3))], 0)
    pintado = cv2.resize(pintado, (PR.TEXTURA_COLOR, PR.TEXTURA_COLOR), interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(os.path.join(a.salida, "T_GranContinente_MapaPintado.jpg"), pintado, [cv2.IMWRITE_JPEG_QUALITY, 90])
    del pintado

    # Mascaras de bioma (para PCG), a media resolucion del landscape
    mw, mh = (PR.VERT_X + 1) // 2, (PR.VERT_Y + 1) // 2
    for b in PR.BIOMAS:
        wv = pesos.get(b)
        if wv is None:
            continue
        m = (np.clip(rej.subir(wv), 0, 1) * 255).astype(np.uint8)
        m[sd <= 0] = 0
        cv2.imwrite(os.path.join(a.salida, "mascaras_bioma", "Mascara_%s.png" % b), cv2.resize(m, (mw, mh), interpolation=cv2.INTER_AREA))
    informe("Mascaras de bioma guardadas (%d)" % len(pesos))

    # ---------------- Asentamientos, camaras y datos para Unreal ----------------
    asent = []
    comprobaciones = []
    for (ident, nombre, reg, org, px, py, rp, suelo_v1, tam, nota) in PR.ASENT:
        vx, vy = px_a_vert(px, py)
        rx, ry = vert_a_rel_cm(vx, vy)
        suelo = muestrear(hq, vx, vy)
        asent.append(dict(id=ident, nombre=nombre, region=reg, origen=org, px=[px, py], radio_px=rp,
                          radio_m=round(rp * PR.M_POR_PX, 1), rel_cm=[round(rx, 1), round(ry, 1)],
                          suelo_m=round(suelo, 1), suelo_v1_m=suelo_v1, tamano_m=list(tam), nota=nota))
        comprobaciones.append((ident, nombre, suelo, suelo_v1))

    camaras = []
    for (nombre, desde, hacia, focal) in PR.CAMARAS:
        d = list(desde)
        vx, vy = px_a_vert(d[0], d[1])
        suelo = muestrear(hq, vx, vy) if 0 <= vy < PR.VERT_Y else 0.0
        if d[2] < suelo + 25:
            informe("  camara %s bajo el suelo (%.0f m): se sube a %.0f m" % (nombre, d[2], suelo + 40))
            d[2] = suelo + 40
        tx, ty = px_a_vert(hacia[0], hacia[1])
        camaras.append(dict(nombre=nombre, focal_mm=focal,
                            desde_rel_cm=[round(vx * PR.ESCALA_XY, 1), round(vy * PR.ESCALA_XY, 1), d[2] * 100.0],
                            hacia_rel_cm=[round(tx * PR.ESCALA_XY, 1), round(ty * PR.ESCALA_XY, 1), hacia[2] * 100.0]))

    def rel(px, py):
        vx, vy = px_a_vert(px, py)
        return [round(vx * PR.ESCALA_XY, 1), round(vy * PR.ESCALA_XY, 1)]

    # Punto de salida del jugador: desde la granja del lago (O6) hacia las islas, hasta poco antes de la orilla
    ox, oy = 935.0, 1225.0
    bx, by = PR.BARRERA_CENTRO
    ang = math.atan2(by - oy, bx - ox)
    paso = 0.0
    while paso < 300 and muestrear(hq, *px_a_vert(ox + math.cos(ang) * (paso + 1), oy + math.sin(ang) * (paso + 1))) > 3.0:
        paso += 1.0
    paso = max(0.0, paso - 6.0)
    ix, iy = ox + math.cos(ang) * paso, oy + math.sin(ang) * paso
    inicio = dict(px=[round(ix, 1), round(iy, 1)], rel_cm=rel(ix, iy), suelo_m=round(muestrear(hq, *px_a_vert(ix, iy)), 1),
                  yaw=round(math.degrees(ang), 1))

    datos_ue = dict(
        inicio_jugador=inicio,
        version=1,
        landscape=dict(vertices=[PR.VERT_X, PR.VERT_Y], componentes=[25, 19], quads_seccion=127, secciones_componente=2,
                       escala=[PR.ESCALA_XY, PR.ESCALA_XY, PR.ESCALA_Z], posicion_cm=[0, 0, PR.POS_Z_CM],
                       esquina_cm_si_centrado=list(PR.ESQUINA_CM),
                       tamano_cm=[(PR.VERT_X - 1) * PR.ESCALA_XY, (PR.VERT_Y - 1) * PR.ESCALA_XY]),
        asentamientos=asent,
        camaras=camaras,
        poza=dict(centro_rel_cm=rel(*PR.POZA['centro']), agua_m=PR.POZA['agua'],
                  diametros_m=[PR.POZA['radios'][0] * PR.M_POR_PX * 2 * 0.785, PR.POZA['radios'][1] * PR.M_POR_PX * 2 * 0.785]),
        cascada=dict(centro_rel_cm=rel(*PR.CASCADA['centro']), ancho_m=PR.CASCADA['ancho_m'], caida_m=PR.CASCADA['caida_m']),
        barrera=dict(centro_rel_cm=rel(*PR.BARRERA_CENTRO), radio_m=PR.BARRERA_R * PR.M_POR_PX),
    )
    with open(os.path.join(a.salida, "datos_unreal.json"), "w", encoding="utf-8") as f:
        json.dump(datos_ue, f, ensure_ascii=False, indent=1)

    # ---------------- Vistas previas ----------------
    ancho = 2400
    esc = ancho / PR.VERT_X
    tam_v = (ancho, int(PR.VERT_Y * esc))
    h_peq = cv2.resize(h, tam_v, interpolation=cv2.INTER_AREA)
    s = sombreado(h_peq, PR.ESPACIADO_M / esc)
    col_peq = cv2.resize(col, tam_v, interpolation=cv2.INTER_AREA)
    vista = (col_peq.astype(np.float32) * (0.45 + 0.75 * s[..., None])).clip(0, 255).astype(np.uint8)[..., ::-1]
    cv2.imwrite(os.path.join(a.salida, "vistas", "vista_color_sombreada.jpg"), vista, [cv2.IMWRITE_JPEG_QUALITY, 90])
    colores_region = {"Norte": (235, 160, 60), "Oeste": (80, 200, 80), "Sur": (40, 150, 255), "Este": (200, 110, 240), "Centro": (60, 230, 240)}
    etiquetada = vista.copy()
    for e in asent:
        x = int(e['px'][0] * PR.PX_A_VERT * esc)
        y = int(e['px'][1] * PR.PX_A_VERT * esc)
        c = colores_region[e['region']]
        r = max(5, int(e['radio_px'] * PR.PX_A_VERT * esc))
        cv2.circle(etiquetada, (x, y), r, c, 2, cv2.LINE_AA)
        texto = "%s %s (%.0f m)" % (e['id'], e['nombre'], e['suelo_m'])
        texto = texto.encode('ascii', 'ignore').decode()
        cv2.putText(etiquetada, texto, (x + 8, y - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(etiquetada, texto, (x + 8, y - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(os.path.join(a.salida, "vistas", "vista_asentamientos.jpg"), etiquetada, [cv2.IMWRITE_JPEG_QUALITY, 90])
    # Comparacion con el mapa 2D: costa del 3D dibujada sobre el mapa
    sup = img.copy()
    costa = (cv2.resize((sd > 0).astype(np.uint8), (img.shape[1], int(round(PR.VERT_Y / PR.PX_A_VERT))), interpolation=cv2.INTER_NEAREST))[:img.shape[0]]
    borde = cv2.morphologyEx(costa, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    sup[borde] = (0, 0, 255)
    cv2.imwrite(os.path.join(a.salida, "vistas", "comprobacion_costa.jpg"), cv2.resize(sup, (1600, 1200)), [cv2.IMWRITE_JPEG_QUALITY, 88])
    informe("Vistas previas guardadas")

    # ---------------- Comprobaciones (fase 1) ----------------
    lineas = ["# Comprobaciones del generador", ""]
    lineas.append("- Alturas: PNG 16 bits de %d x %d" % (u16.shape[1], u16.shape[0]))
    lineas.append("- Minimo %.1f m (v1: -237,9) y maximo %.1f m (v1: 2610)" % (hq.min(), hq.max()))
    lineas.append("- Tierra (incluye el mar helado, que es una placa a +0,5 m): %.1f %% (v1: 64,7 %%)" % ((hq > 0).mean() * 100))
    lineas.append("")
    lineas.append("| ID | Nombre | Suelo ahora (m) | Suelo v1 (m) | Diferencia |")
    lineas.append("| --- | --- | --- | --- | --- |")
    for ident, nombre, suelo, v1 in comprobaciones:
        dif = suelo - v1
        marca = "" if abs(dif) <= 10 else (" (aviso)" if abs(dif) <= 60 else " (revisar)")
        lineas.append("| %s | %s | %.0f | %d | %+.0f%s |" % (ident, nombre, suelo, v1, dif, marca))
    lineas.append("")
    lineas.append("Pasos del generador:")
    lineas += ["- " + l.strip() for l in LINEAS]
    with open(os.path.join(a.salida, "comprobaciones.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    informe("Terminado. Resultado en %s" % a.salida)


if __name__ == "__main__":
    main()
