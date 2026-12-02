"""Dibuja la rejilla con medidas (y las zonas) sobre la imagen del Gran Continente.

Lee docs/mapa/zonas.json y genera:
  docs/mapa/mapa_rejilla.jpg  -> imagen con rejilla de 1 km y 5 km, coordenadas y escala
  docs/mapa/mapa_zonas.jpg    -> lo mismo + contorno numerado de cada zona y leyenda

Uso:  python Tools/mapa_rejilla.py
Requiere Pillow (python -m pip install --user pillow).
Si cambia la escala (ancho_km / alto_km en zonas.json), basta con volver a ejecutarlo.
"""

import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Image.MAX_IMAGE_PIXELS = None

COLORES = ["#ffffff", "#e6f2ff", "#f2f2f2", "#ff5a1f", "#d9c08c", "#7fa35a", "#ff6fb5", "#b6e36b", "#4fc3f7",
           "#2979ff", "#2e7d32", "#26a69a", "#1b5e20", "#9e9e9e", "#ff9800", "#c62828", "#8d6e63", "#ffe082", "#ffcc80"]


def fuente(tam, negrita=False):
    for nombre in (["arialbd.ttf", "segoeuib.ttf"] if negrita else ["arial.ttf", "segoeui.ttf"]):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def texto_con_borde(d, xy, texto, f, relleno="white", borde="black", grosor=3, anchor="la"):
    d.text(xy, texto, font=f, fill=relleno, stroke_width=grosor, stroke_fill=borde, anchor=anchor)


def main():
    with open(os.path.join(RAIZ, "docs", "mapa", "zonas.json"), encoding="utf-8") as fh:
        cfg = json.load(fh)
    img = Image.open(os.path.join(RAIZ, cfg["imagen"])).convert("RGB")
    W, H = img.size
    rx, ry = cfg["ref_px"]
    sx, sy = W / rx, H / ry                       # ref_px -> pixeles reales
    ancho_km, alto_km, paso = cfg["ancho_km"], cfg["alto_km"], cfg["rejilla_km"]
    km_x, km_y = W / ancho_km, H / alto_km        # pixeles por km en cada eje

    margen = int(W * 0.045)
    pie = int(H * 0.17)
    f_eje, f_celda, f_titulo, f_nota = fuente(int(W / 70), True), fuente(int(W / 85), True), fuente(int(W / 45), True), fuente(int(W / 95))

    def lienzo():
        c = Image.new("RGB", (W + 2 * margen, H + 2 * margen + pie), (24, 32, 40))
        c.paste(img, (margen, margen))
        return c

    def rejilla(c):
        capa = Image.new("RGBA", c.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        # 1 km
        for k in range(1, ancho_km):
            x = margen + k * km_x
            d.line([(x, margen), (x, margen + H)], fill=(255, 255, 255, 45), width=1)
        for k in range(1, int(math.ceil(alto_km))):
            y = margen + k * km_y
            d.line([(margen, y), (margen + W, y)], fill=(255, 255, 255, 45), width=1)
        # 5 km
        for k in range(0, ancho_km + 1, paso):
            x = margen + k * km_x
            d.line([(x, margen), (x, margen + H)], fill=(255, 255, 255, 170), width=3)
        for k in range(0, int(alto_km) + 1, paso):
            y = margen + k * km_y
            d.line([(margen, y), (margen + W, y)], fill=(255, 255, 255, 170), width=3)
        c.paste(Image.alpha_composite(c.convert("RGBA"), capa).convert("RGB"))
        d = ImageDraw.Draw(c)
        # Numeros de km en los bordes
        for k in range(0, ancho_km + 1, paso):
            x = margen + k * km_x
            d.text((x, margen / 2), "%d km" % k, font=f_eje, fill="white", anchor="mm")
            d.text((x, margen + H + margen / 2), "%d km" % k, font=f_eje, fill="white", anchor="mm")
        marcas_y = list(range(0, int(alto_km) + 1, paso)) + ([alto_km] if alto_km % paso else [])
        for k in marcas_y:
            y = margen + k * km_y
            d.text((margen / 2, y), "%g" % k, font=f_eje, fill="white", anchor="mm")
            d.text((margen + W + margen / 2, y), "%g" % k, font=f_eje, fill="white", anchor="mm")
        # Nombre de cada celda de 5 km: columnas A, B, C... y filas 1, 2, 3...
        for i in range(ancho_km // paso):
            for j in range(int(math.ceil(alto_km / paso))):
                x = margen + i * paso * km_x + 12
                y = margen + j * paso * km_y + 8
                texto_con_borde(d, (x, y), "%s%d" % (chr(65 + i), j + 1), f_celda, grosor=4)
        # Brujula
        bx, by, r = margen + W - int(W * 0.04), margen + int(H * 0.06), int(W * 0.018)
        d.polygon([(bx, by - r * 2), (bx - r, by + r), (bx, by + r // 2), (bx + r, by + r)], fill="white", outline="black")
        texto_con_borde(d, (bx, by - r * 2 - 10), "N", f_eje, anchor="ms", grosor=4)
        return d

    def pie_de_imagen(c, d, extra=""):
        y0 = margen * 2 + H + 10
        d.text((margen, y0), "GRAN CONTINENTE - %g x %g km" % (ancho_km, alto_km),
               font=f_titulo, fill="white")
        # Barra de escala de 10 km
        bx0, by0 = margen, y0 + int(W / 45) + 30
        largo = 10 * km_x
        for k in range(10):
            d.rectangle([bx0 + k * km_x, by0, bx0 + (k + 1) * km_x, by0 + 18], fill="white" if k % 2 == 0 else "black", outline="white")
        d.text((bx0, by0 + 26), "0", font=f_nota, fill="white")
        d.text((bx0 + largo, by0 + 26), "10 km", font=f_nota, fill="white", anchor="ma")
        lineas = ["Rejilla fina: 1 km. Rejilla gruesa: 5 km (celdas A1 ... %s%d). %s" % (chr(64 + ancho_km // paso), int(math.ceil(alto_km / paso)), extra),
                  "Escala: %.1f m por pixel de esta imagen%s." % (1000 / km_x, "" if abs(km_x - km_y) < 0.01 * km_x else " (no uniforme: %.1f m en vertical)" % (1000 / km_y)),
                  "Unreal: el landscape lo crea el generador 3D (docs/GranContinente.md); X+ este, Y+ sur."]
        x_nota = margen + int(W * 0.40)
        for k, linea in enumerate(lineas):
            d.text((x_nota, y0 + 6 + k * int(W / 85)), linea, font=f_nota, fill="#cfd8dc")

    os.makedirs(os.path.join(RAIZ, "docs", "mapa"), exist_ok=True)

    # 1) Solo rejilla
    c = lienzo()
    d = rejilla(c)
    pie_de_imagen(c, d)
    salida1 = os.path.join(RAIZ, "docs", "mapa", "mapa_rejilla.jpg")
    c.save(salida1, quality=88)

    # 2) Rejilla + zonas
    c = lienzo()
    capa = Image.new("RGBA", c.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)

    def a_lienzo(p):
        return (margen + p[0] * sx, margen + p[1] * sy)

    dc.line([a_lienzo(p) for p in cfg["costa"] + [cfg["costa"][0]]], fill=(0, 230, 255, 230), width=5)
    centros = []
    for n, z in enumerate(cfg["zonas"]):
        col = COLORES[n % len(COLORES)]
        rgb = tuple(int(col[i:i + 2], 16) for i in (1, 3, 5))
        polis = z.get("poligonos", [])
        if "circulo" in z:
            cx, cy = z["circulo"]["centro"]
            rr = z["circulo"]["radio"]
            polis = [[[cx + rr * math.cos(t / 24 * 2 * math.pi), cy + rr * math.sin(t / 24 * 2 * math.pi)] for t in range(24)]]
        for poli in polis:
            pts = [a_lienzo(p) for p in poli]
            dc.polygon(pts, fill=rgb + (40,))
            dc.line(pts + [pts[0]], fill=rgb + (255,), width=6)
        if "etiqueta_px" in z:
            centros.append((n + 1, z, z["etiqueta_px"][0], z["etiqueta_px"][1]))
        else:
            poli = max(polis, key=len)
            centros.append((n + 1, z, sum(p[0] for p in poli) / len(poli), sum(p[1] for p in poli) / len(poli)))
    c = Image.alpha_composite(c.convert("RGBA"), capa).convert("RGB")
    d = rejilla(c)
    f_num = fuente(int(W / 55), True)
    for num, z, cx, cy in centros:
        x, y = a_lienzo((cx, cy))
        d.ellipse([x - 34, y - 34, x + 34, y + 34], fill="black", outline="white", width=4)
        d.text((x, y), str(num), font=f_num, fill="white", anchor="mm")
        for lugar in z.get("lugares", []):
            lx, ly = a_lienzo(lugar["px"])
            d.ellipse([lx - 10, ly - 10, lx + 10, ly + 10], fill="#ffeb3b", outline="black", width=3)
    leyenda = "  ".join("%d %s" % (num, z["nombre"]) for num, z, _, _ in centros)
    pie_de_imagen(c, d, "Puntos amarillos: lugares a descubrir.")
    # Leyenda en dos lineas bajo el pie
    yl = c.size[1] - int(pie * 0.42)
    tercio = (len(centros) + 2) // 3
    for k, trozo in enumerate([centros[:tercio], centros[tercio:2 * tercio], centros[2 * tercio:]]):
        d.text((margen, yl + k * int(W / 75)), "   ".join("%d %s" % (num, z["nombre"]) for num, z, _, _ in trozo),
               font=f_nota, fill="white")
    salida2 = os.path.join(RAIZ, "docs", "mapa", "mapa_zonas.jpg")
    c.save(salida2, quality=88)
    print("Generadas:\n  %s\n  %s" % (salida1, salida2))
    print("Escala: %.1f m por pixel (este-oeste), %.1f m por pixel (norte-sur)" % (1000 / km_x, 1000 / km_y))
    _ = leyenda


if __name__ == "__main__":
    main()
