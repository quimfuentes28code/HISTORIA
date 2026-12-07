"""Forma del puente de las Ciudades Gemelas (sin Unreal: la usa puente_gemelas.py y se puede probar aparte).

Puente de piedra de dos pisos de arcos, como un acueducto romano: arriba la calzada y abajo una fila de arcos que sale
del mar. Con tajamares (la proa de los pilares contra el agua), cornisa, pretil con pilares y una puerta con dos torres
en cada punta. Medidas en metros: s = a lo largo (0 = norte), t = a lo ancho, z = altura sobre el mar.
"""

import math

ANCHO = 13.0
GRUESO_PILAR = 8.0
CLAVE = 3.2            # piedra entre lo alto del arco y la calzada
PISO_BAJO = 21.0       # altura del piso de abajo
MODULO = 45.0          # distancia entre pilares (se ajusta para que quepan justos)


class Pieza:
    """Triangulos sueltos con UV en metros segun hacia donde mira cada cara."""

    def __init__(self):
        self.v, self.uv, self.tri = [], [], []

    def cara(self, puntos, fuera):
        a, b, c = puntos[0], puntos[1], puntos[2]
        u = [b[i] - a[i] for i in range(3)]
        w = [c[i] - a[i] for i in range(3)]
        n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        if sum(x * x for x in n) < 1e-10:
            if len(puntos) == 4:
                self.cara([puntos[0], puntos[2], puntos[3]], fuera)
            return
        if sum(n[i] * fuera[i] for i in range(3)) > 0:      # Unreal: las caras miran al reves que cross(b-a, c-a)
            puntos = list(reversed(puntos))
        eje = max(range(3), key=lambda i: abs(n[i]))
        k = len(self.v)
        for p in puntos:
            self.v.append(p)
            self.uv.append((p[1], -p[2]) if eje == 0 else (p[0], -p[2]) if eje == 1 else (p[0], p[1]))
        for i in range(1, len(puntos) - 1):
            self.tri.append((k, k + i, k + i + 1))

    def caja(self, s0, s1, t0, t1, z0a, z1a, z0b=None, z1b=None, tapa=True):
        """Caja de s0 a s1; las alturas pueden cambiar de una punta (a) a la otra (b)."""
        z0b = z0a if z0b is None else z0b
        z1b = z1a if z1b is None else z1b
        P = lambda s, t, z: (t, s, z)  # noqa: E731
        self.cara([P(s0, t0, z0a), P(s1, t0, z0b), P(s1, t0, z1b), P(s0, t0, z1a)], (-1, 0, 0))
        self.cara([P(s0, t1, z0a), P(s1, t1, z0b), P(s1, t1, z1b), P(s0, t1, z1a)], (1, 0, 0))
        self.cara([P(s0, t0, z0a), P(s0, t1, z0a), P(s0, t1, z1a), P(s0, t0, z1a)], (0, -1, 0))
        self.cara([P(s1, t0, z0b), P(s1, t1, z0b), P(s1, t1, z1b), P(s1, t0, z1b)], (0, 1, 0))
        self.cara([P(s0, t0, z0a), P(s1, t0, z0b), P(s1, t1, z0b), P(s0, t1, z0a)], (0, 0, -1))
        if tapa:
            self.cara([P(s0, t0, z1a), P(s1, t0, z1b), P(s1, t1, z1b), P(s0, t1, z1a)], (0, 0, 1))

    def remate(self, s, t, lado, z, alto):
        """Piramide baja encima de un pilar cuadrado."""
        h = lado / 2.0
        e = [(t - h, s - h, z), (t + h, s - h, z), (t + h, s + h, z), (t - h, s + h, z)]
        for i, f in enumerate(((0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1))):
            self.cara([e[i], e[(i + 1) % 4], (t, s, z + alto)], f)


def arcada(pz, pilares, gp, ancho, techo, suelo, radio, clave, tapa, n=22):
    """Muro con arcos entre pilares. techo(s) y suelo(s) dan alturas; con rosca de dovelas que sobresale."""
    m = ancho / 2.0
    P = lambda s, t, z: (t, s, z)  # noqa: E731

    def tramo(s0, s1, b0, b1):
        z0, z1 = techo(s0), techo(s1)
        for t, f in ((-m, (-1, 0, 0)), (m, (1, 0, 0))):
            pz.cara([P(s0, t, b0), P(s1, t, b1), P(s1, t, z1), P(s0, t, z0)], f)
        tapa.cara([P(s0, -m, z0), P(s1, -m, z1), P(s1, m, z1), P(s0, m, z0)], (0, 0, 1))

    for i, c in enumerate(pilares):
        a, b = c - gp / 2.0, c + gp / 2.0
        pie = min(suelo(a), suelo(c), suelo(b)) - 8.0
        for k in range(2):
            tramo(a + k * gp / 2.0, a + (k + 1) * gp / 2.0, pie, pie)
        if i == 0:
            pz.cara([P(a, -m, pie), P(a, m, pie), P(a, m, techo(a)), P(a, -m, techo(a))], (0, -1, 0))
        if i == len(pilares) - 1:
            pz.cara([P(b, -m, pie), P(b, m, pie), P(b, m, techo(b)), P(b, -m, techo(b))], (0, 1, 0))
            break
        s0, s1 = b, pilares[i + 1] - gp / 2.0
        mid, r = (s0 + s1) / 2.0, (s1 - s0) / 2.0
        arranque = min(techo(s0), techo(mid), techo(s1)) - clave - r * radio
        pts = [(mid - r * math.cos(math.pi * k / n), arranque + r * radio * math.sin(math.pi * k / n)) for k in range(n + 1)]
        pie2 = min(suelo(s1), suelo(s1 + gp / 2.0), suelo(s1 + gp)) - 8.0
        pz.cara([P(s0, -m, pie), P(s0, m, pie), P(s0, m, arranque), P(s0, -m, arranque)], (0, 1, 0))
        pz.cara([P(s1, -m, pie2), P(s1, m, pie2), P(s1, m, arranque), P(s1, -m, arranque)], (0, -1, 0))
        sal, gr = 0.28, min(1.3, clave * 0.6)
        for k in range(n):
            (sa, za), (sb, zb) = pts[k], pts[k + 1]
            tramo(sa, sb, za, zb)
            hacia = (0, mid - (sa + sb) / 2.0, arranque - (za + zb) / 2.0)
            pz.cara([P(sa, -m - sal, za), P(sb, -m - sal, zb), P(sb, m + sal, zb), P(sa, m + sal, za)], hacia)
            ea = (sa + (sa - mid) / r * gr, za + (za - arranque) / r * gr)
            eb = (sb + (sb - mid) / r * gr, zb + (zb - arranque) / r * gr)
            for t, x in ((-m - sal, -1), (m + sal, 1)):
                pz.cara([P(sa, t, za), P(sb, t, zb), P(eb[0], t, eb[1]), P(ea[0], t, ea[1])], (x, 0, 0))
                pz.cara([P(ea[0], t, ea[1]), P(eb[0], t, eb[1]), P(eb[0], t - x * sal, eb[1]), P(ea[0], t - x * sal, ea[1])],
                        tuple(-q for q in hacia))


def puerta(pz, s, z, suelo_z, alto=15.0):
    """Puerta con arco entre dos torres con almenas; s = centro, z = altura de la calzada alli."""
    lado, hueco = 6.0, ANCHO - 1.0
    for x in (-1, 1):
        t = x * (hueco / 2.0 + lado / 2.0)
        pz.caja(s - lado / 2, s + lado / 2, t - lado / 2, t + lado / 2, suelo_z - 8.0, z + alto)
        pz.caja(s - lado / 2 - 0.4, s + lado / 2 + 0.4, t - lado / 2 - 0.4, t + lado / 2 + 0.4, z + alto, z + alto + 0.8)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if a or b:
                    cs, ct = s + a * 2.75, t + b * 2.75
                    pz.caja(cs - 0.65, cs + 0.65, ct - 0.65, ct + 0.65, z + alto + 0.8, z + alto + 2.2)
    # Muro con arco entre las torres
    r, arr, g, sup, n = hueco / 2.0, z + 3.2, 1.4, z + 11.5, 20
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        t0, t1 = -r * math.cos(a0), -r * math.cos(a1)
        z0, z1 = arr + r * math.sin(a0), arr + r * math.sin(a1)
        for ss, f in ((s - g, (0, -1, 0)), (s + g, (0, 1, 0))):
            pz.cara([(t0, ss, z0), (t1, ss, z1), (t1, ss, sup), (t0, ss, sup)], f)
        pz.cara([(t0, s - g, z0), (t1, s - g, z1), (t1, s + g, z1), (t0, s + g, z0)], (-(t0 + t1) / 2, 0, arr - (z0 + z1) / 2))
    pz.cara([(-r, s - g, sup), (r, s - g, sup), (r, s + g, sup), (-r, s + g, sup)], (0, 0, 1))
    for k in range(5):
        t = -r + (k + 0.5) * 2 * r / 5
        for q in (s - g + 0.3, s + g - 0.3):
            pz.caja(q - 0.3, q + 0.3, t - 0.65, t + 0.65, sup, sup + 1.3)


def construir(largo, suelo):
    """suelo(s) = altura del terreno en el eje (m). Devuelve (piedra, calzada)."""
    piedra, calzada = Pieza(), Pieza()
    za, zb = suelo(0.0), suelo(largo)

    def techo(s):
        s = min(max(s, 0.0), largo)
        u = s / largo
        # 25 cm por encima del suelo en las puntas, con una rampa corta que se mete en la tierra; algo arqueado en medio
        rampa = -0.6 * (max(0.0, 1.0 - s / 6.0) + max(0.0, 1.0 - (largo - s) / 6.0))
        return za + (zb - za) * u * u * (3 - 2 * u) + 4.0 * math.sin(math.pi * u) ** 2 + 0.25 + rampa

    n = max(2, int(round((largo - GRUESO_PILAR) / MODULO)))
    paso = (largo - GRUESO_PILAR) / n
    pilares = [GRUESO_PILAR / 2.0 + i * paso for i in range(n + 1)]
    arcada(piedra, pilares, GRUESO_PILAR, ANCHO, techo, suelo, 1.0, CLAVE, calzada)
    # Piso de abajo: solo entre los pilares que bajan de su altura
    abajo = [i for i, c in enumerate(pilares) if suelo(c) < PISO_BAJO - 2.0]
    if len(abajo) >= 2:
        ini, fin = max(0, abajo[0] - 1), min(n, abajo[-1] + 1)
        arcada(piedra, pilares[ini:fin + 1], GRUESO_PILAR + 1.2, ANCHO + 2.4, lambda s: PISO_BAJO, suelo, 1.0, 2.4, piedra)
    # Tajamares
    for c in pilares:
        pie = suelo(c)
        if pie > 8.0:
            continue
        h, m = GRUESO_PILAR / 2.0 + 0.6, ANCHO / 2.0 + 1.2
        z0, z1, z2 = pie - 8.0, 9.0, 13.5
        for x in (-1, 1):
            a, b, p = (x * m, c - h), (x * m, c + h), (x * (m + 5.5), c)
            piedra.cara([a + (z0,), p + (z0,), p + (z1,), a + (z1,)], (x, -1, 0))
            piedra.cara([b + (z0,), p + (z0,), p + (z1,), b + (z1,)], (x, 1, 0))
            piedra.cara([a + (z1,), p + (z1,), (x * m, c, z2)], (x, -1, 1))
            piedra.cara([b + (z1,), p + (z1,), (x * m, c, z2)], (x, 1, 1))
    # Cornisa y pretil, siguiendo la calzada
    trozos = int(largo / 5.0)
    m = ANCHO / 2.0
    for i in range(trozos):
        s0, s1 = largo * i / trozos, largo * (i + 1) / trozos
        a, b = techo(s0), techo(s1)
        for x in (-1, 1):
            t = sorted((x * (m - 0.3), x * (m + 0.75)))
            piedra.caja(s0, s1, t[0], t[1], a - 1.0, a + 0.02, b - 1.0, b + 0.02)
            t = sorted((x * (m - 0.25), x * (m + 0.35)))
            piedra.caja(s0, s1, t[0], t[1], a, a + 1.05, b, b + 1.05)
    cada = paso / 4.0
    k = int(largo / cada)
    for i in range(k + 1):
        s = min(pilares[0] + i * cada, largo - 1.0)
        z = techo(s)
        for x in (-1, 1):
            t = x * (m + 0.05)
            piedra.caja(s - 0.55, s + 0.55, t - 0.55, t + 0.55, z - 0.1, z + 1.55)
            piedra.remate(s, t, 1.3, z + 1.55, 0.6)
    for s in (14.0, largo - 14.0):
        puerta(piedra, s, techo(s), min(suelo(s - 3), suelo(s + 3)))
    return piedra, calzada
