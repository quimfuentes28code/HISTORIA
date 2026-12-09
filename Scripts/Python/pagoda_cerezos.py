"""Cerezos gigantes de la Ciudad de la pagoda: la forma (sin Unreal) y el dibujo de los petalos.

La copa empieza por encima de los tejados de las casas (unos 9-10 m) y llega a 22-27 m. Todo es propio, sin packs.
Cada flor es de verdad: cinco petalos curvados, de unos 5 cm, sin transparencias (salen nitidas y cuestan menos que las laminas
recortadas). Las flores van en unas pocas ramitas de un metro, y cada arbol son unas 3.000 copias de esas ramitas montadas sobre
el tronco y las ramas (un "ensamblado" Nanite, lo arma pagoda_edificios.py): arbol mas grande = mas flores, no flores mas grandes.
Uso suelto: python Scripts/Python/pagoda_cerezos.py <carpeta>   guarda T_Petalo.png y T_PetalosSuelo.png
"""

import math
import os
import sys

import numpy as np

RAMITAS = 5


def uno(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Tubos:
    """Ramas: tubos lisos por listas de puntos, todos en una malla."""

    def __init__(self):
        self.v, self.uv, self.t, self.n, self.k = [], [], [], [], 0

    def rama(self, pts, radios, n, vuelta=3.0):
        """radios: numeros, o funciones del angulo (tronco con raices)."""
        pts = np.asarray(pts, float)
        m = len(pts)
        d = uno(np.gradient(pts, axis=0))
        a = 2 * math.pi * np.arange(n + 1) / n
        largo = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        u = np.array((1.0, 0.13, 0.05))
        for i in range(m):
            u = uno(u - d[i] * np.dot(u, d[i]))
            w = np.cross(d[i], u)
            e = u * np.cos(a)[:, None] + w * np.sin(a)[:, None]
            r = np.array([radios[i](q) for q in a]) if callable(radios[i]) else np.full(n + 1, radios[i])
            self.v.append(pts[i] + e * r[:, None])
            self.uv.append(np.stack([vuelta * np.arange(n + 1) / n, np.full(n + 1, largo[i] / 2.2)], 1))
            self.n.append(e)
        i, j = (q.ravel() for q in np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij"))
        p = self.k + i * (n + 1) + j
        self.t.append(np.stack([p, p + n + 1, p + 1], 1))
        self.t.append(np.stack([p + 1, p + n + 1, p + n + 2], 1))
        self.k += m * (n + 1)

    def datos(self):
        return np.vstack(self.v), np.vstack(self.uv), np.vstack(self.t), np.vstack(self.n)


# --- Flores --------------------------------------------------------------------------------------------------------
# Petalo: (a lo largo, a lo ancho, altura), en radios de la flor. La punta esta partida, como en el cerezo de verdad
PETALO = np.array([(0.06, 0.0, 0.0), (0.56, -0.37, 0.15), (0.56, 0.37, 0.15), (0.97, -0.20, 0.27), (0.97, 0.20, 0.27), (0.86, 0.0, 0.17), (0.50, 0.0, 0.05)])
T_PETALO = np.array([(0, 6, 1), (0, 2, 6), (1, 6, 3), (6, 5, 3), (2, 4, 6), (6, 4, 5)])


def flores(C, N, R, rng, suave):
    """Flores con centro C, mirando a N y radio R. suave = hacia fuera de la rama, para que la luz resbale por el conjunto.
    uv = (distancia al centro, 0 petalo o 1 estambres), uv1 = (numero al azar de la flor, 0.5)."""
    k = len(C)
    u = uno(np.cross(N, rng.normal(0, 1, (k, 3))))
    w = np.cross(N, u)
    abre = rng.uniform(0.55, 1.5, k)                             # unas mas abiertas que otras
    V, UV, NO, T = [], [], [], []
    for p in range(5):
        a = 2 * math.pi * p / 5 + rng.normal(0, 0.07, k)
        e = u * np.cos(a)[:, None] + w * np.sin(a)[:, None]
        l = np.cross(N, e)
        g = rng.normal(0, 0.12, k)                                # cada petalo, un poco girado
        q = C[:, None] + R[:, None, None] * (e[:, None] * PETALO[None, :, :1] + l[:, None] * PETALO[None, :, 1:2]
                                             + N[:, None] * (PETALO[None, :, 2] * abre[:, None] + PETALO[None, :, 1] * g[:, None])[..., None])
        n = uno(N[:, None] - e[:, None] * (0.45 * PETALO[None, :, :1] * abre[:, None, None]) - l[:, None] * PETALO[None, :, 1:2] * 0.5)
        V.append(q)
        NO.append(n)
        UV.append(np.broadcast_to(np.stack([PETALO[:, 0], 0 * PETALO[:, 0]], 1), (k, 7, 2)))
        T.append(T_PETALO + 7 * p)
    a = 2 * math.pi * np.arange(5) / 5                            # estambres: una estrellita levantada
    q = C[:, None] + R[:, None, None] * ((u[:, None] * np.cos(a)[None, :, None] + w[:, None] * np.sin(a)[None, :, None]) * 0.24 + N[:, None] * 0.26)
    V += [q, C[:, None] + N[:, None] * R[:, None, None] * 0.06]
    NO += [np.broadcast_to(N[:, None], (k, 5, 3)), N[:, None]]
    UV += [np.broadcast_to((1.0, 1.0), (k, 5, 2)), np.broadcast_to((0.0, 1.0), (k, 1, 2))]
    T.append(np.array([(40, 35 + i, 35 + (i + 1) % 5) for i in range(5)]))
    V, UV, NO, T = np.concatenate(V, 1), np.concatenate(UV, 1), np.concatenate(NO, 1), np.vstack(T)
    NO = uno(NO * 0.6 + suave[:, None] * 0.55)
    m = V.shape[1]
    return (V.reshape(-1, 3), UV.reshape(-1, 2), (T[None] + (np.arange(k) * m)[:, None, None]).reshape(-1, 3), NO.reshape(-1, 3),
            np.stack([np.repeat(rng.random(k), m), np.full(k * m, 0.5)], 1))


def ramita(semilla, largo=1.05, brotes=4, por_metro=150):
    """Ramita en plena flor: crece hacia +X desde el origen. Las flores forran la madera en pomitos de cuatro a seis."""
    rng = np.random.default_rng(100 + semilla)
    cor, ejes = Tubos(), []

    def vara(ini, d, L, r):
        t = np.linspace(0, 1, 6)[:, None]
        cae = np.array((0, 0, -0.10)) * L * t * t
        q = ini + uno(d) * L * t + cae + np.cumsum(rng.normal(0, 0.012 * L, (6, 3)), 0) * (t > 0)
        cor.rama(q, list(r * (1 - 0.75 * t[:, 0])), 5, 0.3)
        ejes.append((q, L))
        return q
    q = vara(np.zeros(3), (1, 0, 0.10), largo, 0.013)
    for i in range(brotes):
        s = (-1) ** i
        o = q[1 + i % 4]
        vara(o, (0.75, s * rng.uniform(0.55, 0.95), rng.uniform(-0.25, 0.5)), largo * rng.uniform(0.36, 0.58), 0.007)
    C, N, F = [], [], []
    for q, L in ejes:
        pom = max(3, int(L * por_metro / 5))
        t = np.linspace(0.10, 1.0, pom) + rng.normal(0, 0.01, pom)
        s = np.linspace(0, 1, len(q))
        o = np.stack([np.interp(t, s, q[:, i]) for i in range(3)], 1)
        d = uno(q[-1] - q[0])
        f = uno(np.cross(d, rng.normal(0, 1, (pom, 3))) + (0, 0, 0.15) + d * rng.uniform(-0.1, 0.35, (pom, 1)))
        for i in range(pom):
            n = int(rng.integers(4, 7))
            e = uno(f[i] + rng.normal(0, 0.52, (n, 3)))
            C.append(o[i] + e * rng.uniform(0.034, 0.072, (n, 1)))
            N.append(uno(e + rng.normal(0, 0.28, (n, 3))))
            F.append(np.broadcast_to(f[i], (n, 3)))
    C, N, F = np.vstack(C), np.vstack(N), np.vstack(F)
    return {"Rama": cor.datos(), "Flor": flores(C, N, rng.uniform(0.021, 0.030, len(C)), rng, F)}


def giro(x, arriba):
    """Cuaternion (x, y, z, w) que lleva el eje X a 'x' y el Z hacia 'arriba'."""
    x = uno(x)
    y = uno(np.cross(arriba, x))
    m = np.stack([x, y, np.cross(x, y)], 1)
    w = math.sqrt(max(0.0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2
    if w > 0.05:
        return ((m[2, 1] - m[1, 2]) / (4 * w), (m[0, 2] - m[2, 0]) / (4 * w), (m[1, 0] - m[0, 1]) / (4 * w), w)
    i = int(np.argmax(np.diag(m)))
    j, k = (i + 1) % 3, (i + 2) % 3
    q = [0.0] * 4
    r = math.sqrt(max(0.0, 1 + m[i, i] - m[j, j] - m[k, k]))
    q[i], q[j], q[k], q[3] = r / 2, (m[j, i] + m[i, j]) / (2 * r), (m[k, i] + m[i, k]) / (2 * r), (m[k, j] - m[j, k]) / (2 * r)
    return tuple(q)


def cerezo(alto, radio, semilla, tronco=0.95, limpio=0.40, matas=32, brazos=13, ramitas=6):
    """Tronco retorcido con raices, ramas abiertas y copa de nubes de flores. 'limpio' = parte del alto sin copa.
    Devuelve la madera y los sitios de las ramitas: (cual, x, y, z, giro en 4 numeros, escala)."""
    rng = np.random.default_rng(semilla)
    cor = Tubos()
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
    cor.rama(pts, rad, 24)
    cima = pts[-1]
    # Ramas principales y secundarias
    puntas, sitios = [], []                                      # sitios: puntos de las ramas donde pueden nacer otras, con su grosor
    n1 = int(rng.integers(5, 7))
    centro = np.array((cima[0], cima[1], zc + (alto - zc) * 0.30))
    for i in range(n1 + 1):
        a = 2 * math.pi * i / n1 + rng.uniform(-0.3, 0.3)
        fuera = radio * (rng.uniform(0.55, 0.72) if i < n1 else 0.08)
        sube = rng.uniform(0.34, 0.58) if i < n1 else 0.8
        fin = np.array((cima[0] + fuera * math.cos(a), cima[1] + fuera * math.sin(a), zc + (alto - zc) * sube))
        ini = eje(rng.uniform(0.82, 1.0))
        med = (ini + fin) / 2 + np.array((0, 0, -(alto - zc) * 0.04)) + rng.normal(0, 0.04 * radio, 3)
        ts = np.linspace(0, 1, 9)
        q = [(1 - t) ** 2 * ini + 2 * t * (1 - t) * med + t * t * fin + rng.normal(0, 0.009 * radio, 3) * (t > 0) for t in ts]
        r0 = tronco * 0.50
        cor.rama(q, [r0 * (1 - 0.78 * t) for t in ts], 12)
        sitios += [(p, r0 * (1 - 0.78 * t)) for p, t in zip(q[3:], ts[3:])]
        puntas.append(fin)
        for _ in range(4):
            k = int(rng.integers(3, 8))
            b, L = a + rng.uniform(-1.1, 1.1), radio * rng.uniform(0.28, 0.46)
            f = q[k] + np.array((L * math.cos(b), L * math.sin(b), L * rng.uniform(0.15, 0.75)))
            m, rr = (q[k] + f) / 2 + rng.normal(0, 0.03 * radio, 3), r0 * (1 - 0.78 * ts[k]) * 0.62
            c = [(1 - t) ** 2 * q[k] + 2 * t * (1 - t) * m + t * t * f for t in np.linspace(0, 1, 6)]
            cor.rama(c, list(np.linspace(rr, 0.045, 6)), 8)
            sitios += [(p, g) for p, g in zip(c[2:], np.linspace(rr, 0.045, 6)[2:])]
            puntas.append(f)
    # Nubes de flores: en las puntas y repartidas por la copa, en forma de sombrilla
    nubes = [(p, rng.uniform(0.19, 0.27) * radio) for p in puntas]
    for _ in range(max(0, matas + 14 - len(nubes))):
        a, r = rng.uniform(0, 2 * math.pi), radio * math.sqrt(rng.uniform(0.0, 0.86))
        techo = zc + (alto - zc) * (0.93 - 0.48 * (r / radio) ** 2)
        nubes.append((np.array((cima[0] + r * math.cos(a), cima[1] + r * math.sin(a), techo - rng.uniform(0.0, 0.16) * (alto - zc))),
                      rng.uniform(0.18, 0.26) * radio))
    P = np.array([p for p, _ in sitios])
    nodos = []
    for c, R in nubes:
        # De la rama mas cercana sale un tallo que cruza la nube. Los brazos nacen a distintas alturas del tallo o de otro brazo,
        # nunca todos del mismo punto (desde abajo se veia una estrella)
        d = np.linalg.norm(P - c, axis=1) + 1.5 * np.maximum(P[:, 2] - c[2], 0)
        j = int(np.argmin(d))
        o = c - (0, 0, R * 0.30)
        if d[j] > 0.35:
            m = (P[j] + o) / 2 + rng.normal(0, 0.06 * d[j], 3) - (0, 0, 0.05 * d[j])
            g = min(sitios[j][1] * 0.8, 0.09)
            llega = [(1 - t) ** 2 * P[j] + 2 * t * (1 - t) * m + t * t * o for t in np.linspace(0, 1, 5)]
            va = uno(o - m)
        else:
            g, llega, va = 0.05, [o], uno(c - P.mean(0))
        va = uno(va + (0, 0, 0.45) + rng.normal(0, 0.25, 3))
        tallo = [o + va * R * 0.75 * t + rng.normal(0, 0.035 * R, 3) for t in (0.25, 0.5, 0.75, 1.0)]
        todo = np.array(llega + tallo)
        cor.rama(todo, list(np.linspace(g, 0.014, len(todo))), 7)
        nace = todo[-6:]                                          # tramo del que salen brazos
        hechos = []
        n = int(brazos * rng.uniform(0.85, 1.15))
        fi = math.pi * (3 - math.sqrt(5))
        gira = rng.uniform(0, 6.28)
        for i in range(n):                                        # direcciones repartidas por igual, pocas hacia abajo
            z = 1 - (i + 0.5) / n * 1.55
            h = math.sqrt(max(0.0, 1 - z * z))
            e = uno(np.array((h * math.cos(fi * i + gira), h * math.sin(fi * i + gira), z * 0.72)) + rng.normal(0, 0.13, 3))
            L = R * rng.uniform(0.62, 0.95)
            f = o + e * L * np.array((1, 1, 0.85))
            if f[2] < zc * 0.97:
                f[2] = zc * 0.97 + rng.uniform(0, 0.8)
            t = rng.uniform(0, len(nace) - 1.2)
            b, va_b, gr = nace[int(t)] + (nace[int(t) + 1] - nace[int(t)]) * (t % 1), va, 0.030
            cerca = min(hechos, key=lambda h: np.linalg.norm(h[2] - f), default=None)
            if cerca is not None and i % 5 > 1 and np.linalg.norm(cerca[2] - f) < np.linalg.norm(b - f):
                b, va_b, gr = cerca[2], uno(cerca[4] - cerca[1]), 0.017
            m = b + (f - b) * 0.45 + va_b * 0.22 * np.linalg.norm(f - b) + rng.normal(0, 0.06 * L, 3)
            q = np.array([(1 - t) ** 2 * b + 2 * t * (1 - t) * m + t * t * f for t in np.linspace(0, 1, 5)])
            cor.rama(q, list(np.linspace(gr, 0.009, 5)), 5)
            hechos.append(q)
            for k in range(ramitas):
                t = 1.0 if k == 0 else rng.uniform(0.30, 0.98)
                p = np.array([np.interp(t, np.linspace(0, 1, 5), q[:, x]) for x in range(3)])
                eje_b = uno(q[-1] - q[-2])
                fu = uno(p - centro)
                x = eje_b + rng.normal(0, 0.25, 3) if k == 0 else uno(eje_b * 0.55 + rng.normal(0, 0.62, 3) + fu * 0.55 + (0, 0, 0.12))
                nodos.append([int(rng.integers(RAMITAS)), *p.round(4).tolist(), *(round(v, 5) for v in giro(x, uno(fu + rng.normal(0, 0.4, 3)))),
                              round(float(rng.uniform(0.88, 1.18)), 3)])
    return {"Corteza": cor.datos(), "nodos": nodos}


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
    d = {
        "Cerezo1": cerezo(24.0, 11.5, 1),
        "Cerezo2": cerezo(27.0, 12.5, 2, tronco=1.15, limpio=0.43, matas=36),
        "Cerezo3": cerezo(21.5, 10.0, 3, tronco=0.8, limpio=0.46, matas=28, brazos=12),
        "Cerezo4": cerezo(25.5, 10.0, 9, tronco=0.9, limpio=0.48, matas=30, brazos=12),
        "CerezoJoven": cerezo(10.5, 4.8, 5, tronco=0.32, limpio=0.3, matas=12, brazos=7, ramitas=4),
        "Petalos": petalos(),
    }
    d.update({"Ramita%d" % i: ramita(i) for i in range(RAMITAS)})
    return d


# --- Dibujos -------------------------------------------------------------------------------------------------------
def dibujos(carpeta):
    import cv2
    rng = np.random.default_rng(11)
    os.makedirs(carpeta, exist_ok=True)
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
