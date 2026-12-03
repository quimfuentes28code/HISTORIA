"""Dibuja las imagenes de la brujula de fantasia del HUD (SourceAssets/UI/Brujula/*.png).

  - T_Brujula_Rosa.png:    esfera de pergamino con la rosa de los vientos y las letras (gira con la camara).
  - T_Brujula_Bisel.png:   aro de laton con remaches, gema-indicador arriba y brillo de cristal (fijo).
  - T_Brujula_Cartela.png: cartela de pergamino para escribir la direccion debajo.
  - T_Brujula_Letra_N/E/S/O.png: letras con remates (O = oeste). El HUD las pone derechas alrededor
    de la esfera y tambien en la cartela (NE = N + E).

Se dibuja a 4x y se reduce, para que los bordes salgan suaves. Necesita numpy y opencv (cv2).
Despues: Tools/EjecutarPython.ps1 -Script Scripts/Python/importar_brujula.py -Modo Commandlet

Uso: python Tools/generar_brujula.py [--tam 256]
"""

import argparse
import math
import os

import cv2
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "SourceAssets", "UI", "Brujula")
AA = cv2.LINE_AA

# Colores (RGB)
TINTA = (62, 38, 18)
MARRON = (92, 58, 28)
ORO_CLARO = (226, 194, 112)
ORO = (196, 152, 66)
ROJO_CLARO = (214, 62, 48)
ROJO_OSCURO = (128, 22, 20)


def lienzo(ancho, alto):
    return np.zeros((alto, ancho, 4), np.float32)


def capa(img, dibujar):
    """Dibuja con cv2 en una capa aparte (RGB + mascara) y la pega encima de img con su transparencia."""
    alto, ancho = img.shape[:2]
    color = np.zeros((alto, ancho, 3), np.uint8)
    mascara = np.zeros((alto, ancho), np.uint8)
    dibujar(color, mascara)
    a = mascara.astype(np.float32)[..., None] / 255.0
    img[..., :3] = img[..., :3] * (1 - a) + color.astype(np.float32) * a
    img[..., 3:] = img[..., 3:] * (1 - a) + 255.0 * a


def poligono(img, puntos, relleno, borde=None, grosor=0):
    pts = np.array([[int(round(x * 16)), int(round(y * 16))] for x, y in puntos], np.int32)

    def d(c, m):
        cv2.fillPoly(c, [pts], relleno, AA, 4)
        cv2.fillPoly(m, [pts], 255, AA, 4)
        if borde is not None:
            cv2.polylines(c, [pts], True, borde, grosor, AA, 4)
            cv2.polylines(m, [pts], True, 255, grosor, AA, 4)
    capa(img, d)


def circulo(img, c, r, color, grosor=-1):
    cc = (int(round(c[0] * 16)), int(round(c[1] * 16)))

    def d(col, m):
        cv2.circle(col, cc, int(round(r * 16)), color, grosor, AA, 4)
        cv2.circle(m, cc, int(round(r * 16)), 255, grosor, AA, 4)
    capa(img, d)


def linea(img, a, b, color, grosor):
    pa = (int(round(a[0] * 16)), int(round(a[1] * 16)))
    pb = (int(round(b[0] * 16)), int(round(b[1] * 16)))

    def d(col, m):
        cv2.line(col, pa, pb, color, grosor, AA, 4)
        cv2.line(m, pa, pb, 255, grosor, AA, 4)
    capa(img, d)


def polar(c, r, grados):
    """Punto a distancia r del centro; 0 grados = arriba, crece en el sentido de las agujas del reloj."""
    a = math.radians(grados)
    return (c[0] + r * math.sin(a), c[1] - r * math.cos(a))


def ruido(alto, ancho, tam, semilla):
    rng = np.random.default_rng(semilla)
    peq = rng.random((max(2, alto // tam), max(2, ancho // tam))).astype(np.float32)
    return cv2.resize(peq, (ancho, alto), interpolation=cv2.INTER_CUBIC)


def pergamino(alto, ancho, semilla):
    """Textura de papel viejo (RGB float)."""
    n = 0.6 * ruido(alto, ancho, 48, semilla) + 0.4 * ruido(alto, ancho, 12, semilla + 1)
    base = np.array([234, 218, 172], np.float32)
    sucio = np.array([198, 168, 108], np.float32)
    t = np.clip((n - 0.25) * 1.2, 0, 1)[..., None]
    return base * (1 - t) + sucio * t


def punta(img, c, grados, largo, ancho, claro, oscuro):
    """Punta de estrella en dos mitades (una clara y otra oscura), como en las rosas de los vientos antiguas."""
    tip = polar(c, largo, grados)
    izq = polar(c, ancho, grados - 45)
    der = polar(c, ancho, grados + 45)
    poligono(img, [c, tip, izq], claro, TINTA, 2 * 4)
    poligono(img, [c, tip, der], oscuro, TINTA, 2 * 4)


def rosa(S):
    img = lienzo(S, S)
    c = (S / 2, S / 2)
    R = S * 0.44  # el aro de laton tapa desde 0.43 S hacia fuera

    # Esfera de pergamino con el borde oscurecido.
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    dist = np.sqrt((xx - c[0]) ** 2 + (yy - c[1]) ** 2) / R
    papel = pergamino(S, S, 7)
    papel *= (1.0 - 0.28 * np.clip(dist - 0.55, 0, 1) ** 1.5 / 0.45 ** 1.5)[..., None]
    dentro = np.clip((1.0 - dist) * R / 1.5, 0, 1)
    img[..., :3] = papel
    img[..., 3] = 255.0 * dentro

    # Aros finos y marcas de grados.
    for r, g in ((0.97, 5), (0.84, 3), (0.81, 2)):
        circulo(img, c, R * r, TINTA, g * 4)
    for k in range(72):
        g = k * 5
        largo = 0.13 if g % 45 == 0 else (0.085 if g % 15 == 0 else 0.05)
        linea(img, polar(c, R * 0.84, g), polar(c, R * (0.84 + largo), g), TINTA, (5 if g % 45 == 0 else 3) * 4 // 2)

    # Estrella fina de 16 puntas, luego diagonales y por ultimo las cuatro principales.
    # Las puntas no pasan de 0.6 R: entre ellas y el aro van las letras, que dibuja el HUD derechas.
    for k in range(8):
        punta(img, c, 22.5 + 45 * k, R * 0.36, R * 0.04, (214, 196, 150), (150, 118, 72))
    for k in range(4):
        punta(img, c, 45 + 90 * k, R * 0.44, R * 0.08, (206, 176, 104), (84, 54, 26))
    for k in range(4):
        if k == 0:
            punta(img, c, 0, R * 0.60, R * 0.12, ROJO_CLARO, ROJO_OSCURO)
        else:
            punta(img, c, 90 * k, R * 0.56, R * 0.12, ORO_CLARO, MARRON)

    # Centro de laton.
    circulo(img, c, R * 0.075, ORO)
    circulo(img, c, R * 0.075, TINTA, 3 * 4)
    circulo(img, c, R * 0.026, TINTA)
    return img


def letra(texto, color, lado):
    """Letra con remates, derecha, con un halo de pergamino para que se lea encima de cualquier cosa."""
    img = lienzo(lado, lado)
    fuente = cv2.FONT_HERSHEY_TRIPLEX
    escala = lado * 0.62 / 22.0
    grosor = max(2, int(lado / 26))
    (tw, th), _b = cv2.getTextSize(texto, fuente, escala, grosor)
    org = (int((lado - tw) / 2), int((lado + th) / 2))
    for g, col in ((grosor * 4, (240, 226, 186)), (grosor, color)):
        capa(img, lambda c, m, g=g, col=col: (cv2.putText(c, texto, org, fuente, escala, col, g, AA),
                                              cv2.putText(m, texto, org, fuente, escala, 255, g, AA)))
    return img


def bisel(S):
    img = lienzo(S, S)
    c = (S / 2, S / 2)
    r_in, r_out = S * 0.43, S * 0.485
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    dx, dy = xx - c[0], yy - c[1]
    dist = np.sqrt(dx ** 2 + dy ** 2)

    # Sombra alrededor.
    sombra = np.clip(1.0 - (dist - r_out) / (S * 0.02), 0, 1) * (dist > r_in)
    sombra = cv2.GaussianBlur(sombra.astype(np.float32), (0, 0), S * 0.008)
    img[..., 3] = 150.0 * sombra

    # Aro de laton: brillo en el centro del aro y luz desde arriba a la izquierda.
    t = np.clip((dist - r_in) / (r_out - r_in), 0, 1)
    perfil = 0.55 + 0.45 * np.sin(np.pi * t)
    angulo = np.arctan2(dy, dx)
    luz = 0.78 + 0.32 * np.cos(angulo - math.radians(-135))
    metal = np.array([206, 160, 72], np.float32)[None, None, :] * (perfil * luz)[..., None]
    metal += 30.0 * (ruido(S, S, 6, 3)[..., None] - 0.5)
    en_aro = np.clip((dist - r_in) / 1.5, 0, 1) * np.clip((r_out - dist) / 1.5, 0, 1)
    a = en_aro[..., None]
    img[..., :3] = img[..., :3] * (1 - a) + np.clip(metal, 0, 255) * a
    img[..., 3] = np.maximum(img[..., 3], 255.0 * en_aro)

    circulo(img, c, r_out, TINTA, 4 * 4)
    circulo(img, c, r_in, TINTA, 4 * 4)
    circulo(img, c, r_in + (r_out - r_in) * 0.18, (120, 86, 36), 2 * 4)
    circulo(img, c, r_out - (r_out - r_in) * 0.18, (120, 86, 36), 2 * 4)

    # Grabados y remaches.
    r_mid = (r_in + r_out) / 2
    for k in range(24):
        if k % 3 == 0:
            continue
        g = k * 15
        linea(img, polar(c, r_mid - S * 0.007, g), polar(c, r_mid + S * 0.007, g), (110, 78, 32), 3 * 4 // 2)
    for k in range(1, 8):
        p = polar(c, r_mid, 45 * k)
        circulo(img, p, S * 0.011, (150, 110, 44))
        circulo(img, p, S * 0.011, TINTA, 2 * 4)
        circulo(img, (p[0] - S * 0.003, p[1] - S * 0.003), S * 0.004, (250, 230, 170))

    # Indicador fijo arriba: gema roja engastada y una punta dorada hacia dentro.
    arriba = (c[0], c[1] - r_mid)
    poligono(img, [(c[0] - S * 0.035, c[1] - r_in + S * 0.002), (c[0] + S * 0.035, c[1] - r_in + S * 0.002),
                   (c[0], c[1] - r_in + S * 0.075)], ORO, TINTA, 3 * 4)
    circulo(img, arriba, S * 0.032, ORO)
    circulo(img, arriba, S * 0.032, TINTA, 3 * 4)
    circulo(img, arriba, S * 0.022, (170, 24, 30))
    circulo(img, (arriba[0] - S * 0.007, arriba[1] - S * 0.008), S * 0.007, (255, 190, 180))

    # Brillo de cristal sobre la esfera (arriba a la izquierda), muy suave.
    brillo = np.zeros((S, S), np.float32)
    cv2.ellipse(brillo, (int(c[0] - S * 0.09), int(c[1] - S * 0.12)), (int(S * 0.24), int(S * 0.13)), -35, 0, 360, 1.0, -1)
    brillo = cv2.GaussianBlur(brillo, (0, 0), S * 0.03) * (dist < r_in) * 0.22
    a = brillo[..., None]
    img[..., :3] = img[..., :3] * (1 - a) + 255.0 * a
    img[..., 3] = np.maximum(img[..., 3], 255.0 * brillo)
    return img


def cartela(W, H):
    img = lienzo(W, H)
    papel = pergamino(H, W, 11)
    x0, x1 = W * 0.12, W * 0.88
    y0, y1 = H * 0.18, H * 0.82
    # Cuerpo con los bordes de arriba y abajo un poco ondulados.
    puntos_arriba = [(x0 + (x1 - x0) * i / 20, y0 + H * 0.025 * math.sin(i * 0.9)) for i in range(21)]
    puntos_abajo = [(x1 - (x1 - x0) * i / 20, y1 + H * 0.025 * math.sin(i * 0.9 + 1.0)) for i in range(21)]
    mascara = np.zeros((H, W), np.uint8)
    pts = np.array([[int(x * 16), int(y * 16)] for x, y in puntos_arriba + puntos_abajo], np.int32)
    cv2.fillPoly(mascara, [pts], 255, AA, 4)
    a = mascara.astype(np.float32)[..., None] / 255.0
    img[..., :3] = papel * a[..., :1] + img[..., :3] * (1 - a)
    img[..., 3:] = np.maximum(img[..., 3:], 255.0 * a)
    capa(img, lambda col, m: (cv2.polylines(col, [pts], True, TINTA, 4 * 4, AA, 4),
                              cv2.polylines(m, [pts], True, 255, 4 * 4, AA, 4)))
    # Rollos de los extremos.
    for x, lado in ((x0, -1), (x1, 1)):
        cx = x + lado * W * 0.035
        poligono(img, [(x, y0 - H * 0.06), (cx + lado * W * 0.03, y0 - H * 0.02),
                       (cx + lado * W * 0.03, y1 + H * 0.06), (x, y1 + H * 0.02)], (176, 142, 86), TINTA, 3 * 4)
        circulo(img, (cx + lado * W * 0.012, y0 - H * 0.02), H * 0.07, (150, 116, 64))
        circulo(img, (cx + lado * W * 0.012, y0 - H * 0.02), H * 0.07, TINTA, 3 * 4)
        circulo(img, (cx + lado * W * 0.012, y1 + H * 0.02), H * 0.07, (150, 116, 64))
        circulo(img, (cx + lado * W * 0.012, y1 + H * 0.02), H * 0.07, TINTA, 3 * 4)
    return img


def guardar(img, nombre, ancho, alto):
    peq = cv2.resize(np.clip(img, 0, 255), (ancho, alto), interpolation=cv2.INTER_AREA)
    rgba = peq.astype(np.uint8)
    bgra = rgba[..., [2, 1, 0, 3]]
    ruta = os.path.join(SALIDA, nombre + ".png")
    cv2.imwrite(ruta, bgra)
    print("Escrita", os.path.relpath(ruta, RAIZ), "%dx%d" % (ancho, alto))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tam", type=int, default=256, help="lado de la brujula en pixeles")
    a = ap.parse_args()
    os.makedirs(SALIDA, exist_ok=True)
    S = a.tam * 4
    guardar(rosa(S), "T_Brujula_Rosa", a.tam, a.tam)
    guardar(bisel(S), "T_Brujula_Bisel", a.tam, a.tam)
    guardar(cartela(S, S // 4), "T_Brujula_Cartela", a.tam, a.tam // 4)
    lado = a.tam // 4
    for nombre, color in (("N", ROJO_OSCURO), ("E", TINTA), ("S", TINTA), ("O", TINTA)):
        guardar(letra(nombre, color, lado * 4), "T_Brujula_Letra_" + nombre, lado, lado)


if __name__ == "__main__":
    main()
