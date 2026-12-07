"""Cerezos gigantes de la Ciudad de la pagoda: la forma (sin Unreal) y el dibujo de las flores.

La copa empieza por encima de los tejados de las casas (unos 9-10 m) y llega a 22-27 m. Todo es propio, sin packs.
Uso suelto: python Scripts/Python/pagoda_cerezos.py <carpeta>   guarda T_Sakura.png (flores, con transparencia) y T_Petalo.png
"""

import math
import os
import sys

import numpy as np


def cerezo(alto, radio, semilla, tronco=0.95, limpio=0.40, matas=32, cartas=62, carta=2.7):
    """Tronco retorcido con raices, ramas abiertas y copa de nubes de flores. 'limpio' = parte del alto sin copa."""
    rng = np.random.default_rng(semilla)
    cor = ([], [], [], [])

    def rama(pts, radios, n):
        """Tubo liso por una lista de puntos (normales suaves)."""
        pts = np.asarray(pts, float)
        k0, largo = len(cor[0]), 0.0
        u = np.array((1.0, 0.13, 0.05))
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            d /= np.linalg.norm(d)
            u = u - d * np.dot(u, d)
            u /= np.linalg.norm(u)
            w = np.cross(d, u)
            if i:
                largo += np.linalg.norm(p - pts[i - 1])
            for j in range(n + 1):
                a = 2 * math.pi * j / n
                e = u * math.cos(a) + w * math.sin(a)
                r = radios[i](a) if callable(radios[i]) else radios[i]
                cor[0].append(tuple(p + e * r))
                cor[1].append((3.0 * j / n, largo / 2.2))
                cor[3].append(tuple(e))
        for i in range(len(pts) - 1):
            for j in range(n):
                a = k0 + i * (n + 1) + j
                b, c, d = a + 1, a + n + 1, a + n + 2
                cor[2].extend([(a, c, b), (b, c, d)])
    # Tronco, con raices anchas en la base
    zc = alto * limpio
    lad = rng.uniform(0, 2 * math.pi)
    cv = alto * 0.05

    def eje(t):
        return np.array((cv * math.sin(2.6 * t) * math.cos(lad) + 0.35 * math.sin(5 * t), cv * math.sin(2.2 * t) * math.sin(lad), zc * t))
    nr, fase = int(rng.integers(5, 8)), rng.uniform(0, 6)
    pts, rad = [], []
    for t in (-0.2, -0.05, 0.01, 0.05, 0.11, 0.2, 0.35, 0.55, 0.78, 1.0):
        pts.append(eje(t))
        g, r = math.exp(-max(t, 0) * 13), tronco * (1.0 - 0.28 * max(t, 0))
        rad.append(lambda a, r=r, g=g: r * (1 + 0.95 * g * (0.55 + 0.45 * math.cos(nr * a + fase)) + 0.07 * math.sin(3 * a + fase)))
    rama(pts, rad, 18)
    cima = pts[-1]
    # Ramas principales y secundarias
    puntas = []
    n1 = int(rng.integers(5, 7))
    centro = np.array((cima[0], cima[1], alto * (limpio + 1) / 2))
    for i in range(n1 + 1):
        a = 2 * math.pi * i / n1 + rng.uniform(-0.3, 0.3)
        fuera = radio * (rng.uniform(0.55, 0.72) if i < n1 else 0.08)
        sube = rng.uniform(0.34, 0.58) if i < n1 else 0.8
        fin = np.array((cima[0] + fuera * math.cos(a), cima[1] + fuera * math.sin(a), zc + (alto - zc) * sube))
        ini = eje(rng.uniform(0.82, 1.0))
        med = (ini + fin) / 2 + np.array((0, 0, -(alto - zc) * 0.04)) + rng.normal(0, 0.04 * radio, 3)
        ts = np.linspace(0, 1, 7)
        q = [(1 - t) ** 2 * ini + 2 * t * (1 - t) * med + t * t * fin + rng.normal(0, 0.009 * radio, 3) * (t > 0) for t in ts]
        r0 = tronco * 0.50
        rama(q, [r0 * (1 - 0.72 * t) for t in ts], 9)
        puntas.append(fin)
        for _ in range(4):
            k = int(rng.integers(2, 6))
            b, L = a + rng.uniform(-1.1, 1.1), radio * rng.uniform(0.28, 0.46)
            f = q[k] + np.array((L * math.cos(b), L * math.sin(b), L * rng.uniform(0.15, 0.75)))
            rama([q[k], (q[k] + f) / 2 + rng.normal(0, 0.025 * radio, 3), f], [r0 * (1 - 0.72 * ts[k]) * 0.6, r0 * 0.2, 0.04], 6)
            puntas.append(f)
    # Nubes de flores: en las puntas y repartidas por la copa, en forma de sombrilla
    nubes = [(p, rng.uniform(0.19, 0.27) * radio) for p in puntas]
    for _ in range(max(0, matas + 14 - len(nubes))):
        a, r = rng.uniform(0, 2 * math.pi), radio * math.sqrt(rng.uniform(0.0, 0.86))
        techo = zc + (alto - zc) * (0.93 - 0.48 * (r / radio) ** 2)
        nubes.append((np.array((cima[0] + r * math.cos(a), cima[1] + r * math.sin(a), techo - rng.uniform(0.0, 0.16) * (alto - zc))),
                      rng.uniform(0.18, 0.26) * radio))
    V, T, F, N = [], [], [], []
    for c, R in nubes:
        for _ in range(int(cartas * rng.uniform(0.8, 1.2))):
            d = rng.normal(0, 1, 3)
            d /= np.linalg.norm(d)
            p = c + d * R * np.array((1.0, 1.0, 0.62)) * rng.uniform(0.45, 1.0)
            if p[2] < zc * 0.96:
                p[2] = zc * 0.96 + rng.uniform(0, 1.2)
            nn = d + rng.normal(0, 0.55, 3)
            nn /= np.linalg.norm(nn)
            u = np.cross(nn, rng.normal(0, 1, 3))
            u /= np.linalg.norm(u)
            w = np.cross(nn, u)
            e = carta * rng.uniform(0.7, 1.15) / 2
            sv = d * 0.6 + (p - centro) / radio * 0.9 + np.array((0, 0, 0.35))      # luz suave, como una nube
            sv /= np.linalg.norm(sv)
            k = len(V)
            q0, q1 = int(rng.integers(2)) / 2, int(rng.integers(2)) / 2              # una de las 4 ramas del dibujo
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                V.append(tuple(p + u * e * a + w * e * b - nn * 0.16 * e))
                T.append((q0 + (a + 1) / 4, q1 + (b + 1) / 4))
                N.append(tuple(sv))
            V.append(tuple(p + nn * 0.18 * e))                                      # algo abombada
            T.append((q0 + 0.25, q1 + 0.25))
            N.append(tuple(sv))
            F.extend([(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)])
    arr = lambda x: (np.array(x[0]), np.array(x[1]), np.array(x[2], int), np.array(x[3]))  # noqa: E731
    return {"Corteza": arr(cor), "Flor": arr((V, T, F, N))}


def petalos(n=5000, lado=44.0, alto=20.0, semilla=4):
    """Petalos sueltos en una caja: el material los hace caer y los lleva siempre alrededor de la camara.
    uv0 = dibujo del petalo. La posicion de cada vertice es el centro del petalo; la esquina sale de uv0."""
    rng = np.random.default_rng(semilla)
    c = np.stack([rng.uniform(-lado / 2, lado / 2, n), rng.uniform(-lado / 2, lado / 2, n), rng.uniform(-alto / 2, alto / 2, n)], 1)
    V, T, F = [], [], []
    for i, p in enumerate(c):
        for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
            V.append((p[0] + (a - 0.5) * 0.02, p[1] + (b - 0.5) * 0.02, p[2]))
            T.append((a, b))
        F.extend([(4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3)])
    return {"Petalo": (np.array(V), np.array(T, float), np.array(F, int), np.tile((0.0, 0.0, 1.0), (len(V), 1)))}


def todos():
    return {
        "Cerezo1": cerezo(24.0, 11.5, 1),
        "Cerezo2": cerezo(27.0, 12.5, 2, tronco=1.15, limpio=0.43, matas=36),
        "Cerezo3": cerezo(21.5, 10.0, 3, tronco=0.8, limpio=0.46, matas=28),
        "Cerezo4": cerezo(25.5, 10.0, 9, tronco=0.9, limpio=0.48, matas=30),
        "CerezoJoven": cerezo(10.5, 4.8, 5, tronco=0.32, limpio=0.3, matas=22, cartas=32, carta=1.7),
        "Petalos": petalos(),
    }


# --- Dibujos -------------------------------------------------------------------------------------------------------
def flor(cv2, im, alfa, x, y, r, giro, tono, aplasta, esc):
    """Una flor de cinco petalos con la punta partida. Se pinta en coordenadas x 16 para bordes finos."""
    ca, sa = math.cos(giro * 1.7), math.sin(giro * 1.7)
    for k in range(5):
        a = giro + 2 * math.pi * k / 5
        pts = []
        for t, w in ((0.08, -0.05), (0.45, -0.34), (0.82, -0.36), (1.0, -0.17), (0.9, 0.0), (1.0, 0.17), (0.82, 0.36), (0.45, 0.34), (0.08, 0.05)):
            px, py = r * (t * math.cos(a) - w * math.sin(a)), r * (t * math.sin(a) + w * math.cos(a))
            u, v = px * ca + py * sa, (-px * sa + py * ca) * aplasta
            pts.append((x + u * ca - v * sa, y + u * sa + v * ca))
        p = np.round(np.array(pts) * 16).astype(np.int32)
        luz = 0.93 + 0.07 * math.cos(a + 0.9)
        cv2.fillPoly(im, [p], tuple(float(c * luz) for c in tono), cv2.LINE_AA, 4)
        cv2.fillPoly(alfa, [p], 255, cv2.LINE_AA, 4)
    c = (int(x * 16), int(y * 16))
    cv2.circle(im, c, int(r * 0.17 * 16), tuple(float(v) for v in np.array(tono) * np.array((0.80, 0.58, 0.88))), -1, cv2.LINE_AA, 4)


def dibujos(carpeta, lado=2048):
    import cv2
    rng = np.random.default_rng(11)
    im = np.full((lado, lado, 3), (205, 165, 240), np.uint8)      # BGR; el fondo rosa evita bordes oscuros
    alfa = np.zeros((lado, lado), np.uint8)
    q = lado // 2
    for j in range(2):
        for i in range(2):
            cx, cy = q * (i + 0.5), q * (j + 0.5)
            for _ in range(7):                                     # ramitas
                a, L = rng.uniform(0, 2 * math.pi), q * rng.uniform(0.2, 0.4)
                p = (int(cx + L * math.cos(a)), int(cy + L * math.sin(a)))
                cv2.line(im, (int(cx), int(cy)), p, (62, 58, 92), 5, cv2.LINE_AA)
                cv2.line(alfa, (int(cx), int(cy)), p, 255, 5, cv2.LINE_AA)
            n = 210
            for k in range(n):
                f = k / n                                          # primero las de detras (oscuras), al final las claras
                a, d = rng.uniform(0, 2 * math.pi), q * 0.43 * math.sqrt(rng.uniform(0, 1)) * (0.86 + 0.14 * math.sin(5 * f * 9 + i))
                r = q * rng.uniform(0.036, 0.056)
                osc, cla = np.array((172, 118, 222.0)), np.array((246, 226, 255.0))
                t = np.clip(0.15 + 0.75 * f + rng.normal(0, 0.12), 0, 1)
                flor(cv2, im, alfa, cx + d * math.cos(a), cy + d * math.sin(a), r, rng.uniform(0, 6.28), osc + (cla - osc) * t, rng.uniform(0.55, 1.0), lado)
    os.makedirs(carpeta, exist_ok=True)
    # El color se extiende fuera de las flores: de lejos no salen halos
    lleno = cv2.inpaint(cv2.resize(im, (512, 512), interpolation=cv2.INTER_AREA), cv2.resize((alfa < 128).astype(np.uint8), (512, 512), interpolation=cv2.INTER_NEAREST), 3, cv2.INPAINT_TELEA)
    lleno = cv2.resize(lleno, (lado, lado), interpolation=cv2.INTER_CUBIC)
    a = alfa[..., None] / 255.0
    cv2.imwrite(os.path.join(carpeta, "T_Sakura.png"), np.dstack([(im * a + lleno * (1 - a)).astype(np.uint8), alfa]))
    pe, al = np.full((128, 128, 3), (225, 190, 252), np.uint8), np.zeros((128, 128), np.uint8)
    pts = np.array([(64, 120), (28, 82), (22, 40), (44, 10), (64, 26), (84, 10), (106, 40), (100, 82)], np.int32)
    cv2.fillPoly(al, [pts], 255, cv2.LINE_AA)
    for y in range(128):
        pe[y] = (np.array((236, 214, 255.0)) * (1 - y / 160) + np.array((190, 130, 240.0)) * (y / 160)).astype(np.uint8)
    cv2.imwrite(os.path.join(carpeta, "T_Petalo.png"), np.dstack([pe, al]))
    # Petalos caidos en el suelo (se repite sin costuras, unos 2,4 m de lado)
    L = 1024
    su, al = np.full((L, L, 3), (205, 165, 240), np.uint8), np.zeros((L, L), np.uint8)
    for _ in range(950):
        x, y, a, r = rng.uniform(0, L), rng.uniform(0, L), rng.uniform(0, 6.28), rng.uniform(8, 13)
        forma = (pts - 64) / 56.0 * r * np.array((rng.uniform(0.45, 1.0), 1.0))
        g = forma @ np.array(((math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))))
        tono = np.array((196, 150, 236.0)) + np.array((44, 70, 19.0)) * rng.uniform(0, 1)
        for i in (-L, 0, L):
            for j in (-L, 0, L):
                if -20 < x + i < L + 20 and -20 < y + j < L + 20:
                    q = np.round((g + (x + i, y + j)) * 16).astype(np.int32)
                    cv2.fillPoly(su, [q], tuple(float(c) for c in tono), cv2.LINE_AA, 4)
                    cv2.fillPoly(al, [q], 255, cv2.LINE_AA, 4)
    cv2.imwrite(os.path.join(carpeta, "T_PetalosSuelo.png"), np.dstack([su, al]))


if __name__ == "__main__":
    dibujos(sys.argv[1])
