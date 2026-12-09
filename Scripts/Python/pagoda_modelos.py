"""Formas de la Ciudad de la pagoda (sin Unreal: las usa pagoda_edificios.py y se pueden probar aparte).

Casas japonesas de madera (machiya), posada, almacen, templo, pagoda de cinco pisos, torii, farol de piedra, farolas y
puentes. Los cerezos gigantes estan en pagoda_cerezos.py. Medidas en metros; la fachada mira a +X, el suelo es Z = 0 y el
zocalo de piedra baja 3 m (en cuesta no queda ningun lado en el aire).
Todo esta hecho de piezas sueltas, como de verdad: cada teja, tabla, viga y piedra es una pieza con los cantos gastados, un
pelin torcida y con su propio trozo de textura (Nanite permite esa cantidad de detalle).
Cada modelo es {material: (vertices, uv, triangulos, normales, uv1, uv2)}:
  uv  = metros; la segunda coordenada va a lo largo de la veta de la madera
  uv1 = (numero al azar de la pieza, 0 o 1 en los cantos)     uv2 = (altura sobre el suelo, cuanto la mueve el viento)
  En los materiales con letras (LETRAS): uv = sitio en el dibujo T_PagodaLetras, uv1 = metros.
El plano del pueblo usa las medidas de SourceAssets/Pagoda/medidas_plano.json: asi retocar un modelo no mueve las calles.
"""

import json
import math
import os
import sys

import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
Z = np.array((0.0, 0.0, 1.0))
# Canto gastado de cada material (m)
CANTO = {"Piedra": 0.025, "PiedraMuro": 0.01, "Enlucido": 0.006, "Papel": 0.002, "Teja": 0.012, "Tablon": 0.014, "Oro": 0.008}


# Dibujo de las letras: cuadricula de 8 x 4 (lo pinta pagoda_objetos.py). El ultimo hueco esta vacio
LETRAS = "祭酒桜茶湯福御麺呉服陶器宿食処菓子薬花火寿司魚米油紙春風月山川"


def casilla(letra):
    i = LETRAS.index(letra) if letra else 31
    return np.array((i % 8 / 8, i // 8 / 4))


def derecha(f):
    """Hacia la derecha de quien mira un cartel que da a f (en Unreal, mirando a +X la derecha es +Y)."""
    return np.array((f[1], -f[0], 0.0))


def uno(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def plantilla_pieza():
    """Triangulos de una caja con los cantos matados: 24 vertices, la luz resbala por los cantos."""
    lado = lambda f, s, l: (f % 4) * 4 + s * 2 + l  # noqa: E731
    fin = lambda c, l: 16 + l * 4 + c % 4  # noqa: E731
    q, t = [], []
    for f in range(4):
        q.append((lado(f, 0, 0), lado(f, 1, 0), lado(f, 1, 1), lado(f, 0, 1)))
        q.append((lado(f, 1, 0), lado(f + 1, 0, 0), lado(f + 1, 0, 1), lado(f, 1, 1)))
        for l in (0, 1):
            q.append((lado(f, 0, l), lado(f, 1, l), fin(f, l), fin(f + 3, l)))
            t.append((lado(f, 1, l), lado(f + 1, 0, l), fin(f, l)))
    for l in (0, 1):
        q.append(tuple(fin(c, l) for c in range(4)))
    for a, b, c, d in q:
        t += [(a, b, c), (a, c, d)]
    return np.array(t)


def plantilla_roca(n=4):
    """Cubo con cada cara en cuadricula: puntos en [-1, 1], uv y triangulos."""
    P, UV, T = [], [], []
    g = np.linspace(-1, 1, n + 1)
    for eje in range(3):
        for s in (-1, 1):
            k = len(P)
            for a in g:
                for b in g:
                    p = [0, 0, 0]
                    p[eje], p[(eje + 1) % 3], p[(eje + 2) % 3] = s, a, b
                    P.append(p)
                    UV.append((eje, (eje + 1) % 3, (eje + 2) % 3))
            for i in range(n):
                for j in range(n):
                    a = k + i * (n + 1) + j
                    T += [(a, a + 1, a + n + 2), (a, a + n + 2, a + n + 1)]
    return np.array(P, float), np.array(UV), np.array(T)


T_PIEZA = plantilla_pieza()
P_ROCA, E_ROCA, T_ROCA = plantilla_roca()


class Modelo:
    def __init__(self, semilla=1):
        self.p = {}
        self.noren = ("Tela", None)                              # cortina de los vanos abiertos: tela y letras
        self.rng = np.random.default_rng(semilla)

    # --- Base ---------------------------------------------------------------------------------------------------
    def mete(self, mat, v, uv, tri, nor, azar=None, canto=None, peso=0.0):
        """Anade un trozo. El sentido de los triangulos se arregla solo con las normales."""
        v, uv, nor, tri = np.asarray(v, float), np.asarray(uv, float), uno(nor), np.asarray(tri, int)
        a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
        n = np.cross(b - a, c - a)
        bien = np.linalg.norm(n, axis=1) > 1e-9
        tri, n = tri[bien], n[bien]
        mal = np.einsum("ij,ij->i", n, nor[tri].sum(1)) > 0      # Unreal: triangulos al reves que cross(b-a, c-a)
        tri[mal] = tri[mal][:, [0, 2, 1]]
        azar = self.rng.random() if azar is None else azar
        extra = np.stack([np.broadcast_to(azar, len(v)), np.broadcast_to(0.5 if canto is None else canto, len(v)), np.broadcast_to(peso, len(v))], 1)
        self.p.setdefault(mat, []).append((v, uv, tri, nor, extra))

    def cara(self, mat, pts, fuera):
        """Una cara plana de 3 o 4 puntos (muros y tapas)."""
        pts = np.asarray(pts, float)
        n = np.cross(pts[2] - pts[0], pts[3] - pts[1]) if len(pts) == 4 else np.cross(pts[1] - pts[0], pts[2] - pts[0])
        if np.linalg.norm(n) < 1e-9:
            return
        n = uno(n) * (1 if np.dot(n, fuera) > 0 else -1)
        e = int(np.argmax(np.abs(n)))
        uv = pts[:, [1, 2]] if e == 0 else pts[:, [0, 2]] if e == 1 else pts[:, :2]
        self.mete(mat, pts, uv * (1, -1), [(0, i, i + 1) for i in range(1, len(pts) - 1)], np.tile(n, (len(pts), 1)))

    def piezas(self, mat, C, E, H, canto=None):
        """k cajas con los cantos matados. C = centros (k,3), E = ejes (k,3,3), H = medias medidas (k,3). Veta: el lado largo."""
        C = np.atleast_2d(np.asarray(C, float))
        k = len(C)
        E = np.broadcast_to(np.asarray(E, float), (k, 3, 3))
        H = np.broadcast_to(np.abs(np.asarray(H, float)), (k, 3))
        g = np.argmax(H, 1)
        orden = np.stack([(g + 1) % 3, (g + 2) % 3, g], 1)
        fil = np.arange(k)[:, None]
        E, H = E[fil, orden], H[fil, orden]
        b = np.minimum(CANTO.get(mat, 0.009) if canto is None else canto, 0.3 * H.min(1))[:, None]
        A, B, G = E[:, 0], E[:, 1], E[:, 2]
        ha, hb, hg = H[:, :1], H[:, 1:2], H[:, 2:3]
        dirs, med = [A, B, -A, -B], [ha, hb, ha, hb]
        V, N, U, K = [], [], [], []
        s0 = self.rng.random((k, 1)) * 7
        v0 = self.rng.random((k, 1)) * 7
        per = s0.copy()
        for f in range(4):
            d, t, hd, ht = dirs[f], dirs[(f + 1) % 4], med[f], med[(f + 1) % 4]
            for s in (-1, 1):
                for l in (-1, 1):
                    V.append(C + d * hd + t * s * (ht - b) + G * l * (hg - b))
                    N.append(d)
                    U.append(np.hstack([per + (s + 1) * ht, v0 + l * hg]))
                    K.append(np.full(k, float((s > 0) != (f % 2 == 1))))
            per = per + 2 * ht
        for l in (-1, 1):
            for c in range(4):
                sa, sb = ((1, 1), (-1, 1), (-1, -1), (1, -1))[c]
                V.append(C + A * sa * (ha - b) + B * sb * (hb - b) + G * l * hg)
                N.append(G * l)
                U.append(np.hstack([s0 + sa * ha, v0 + sb * hb]))
                K.append(np.full(k, 0.5))
        V, N, U, K = (np.stack(q, 1) for q in (V, N, U, K))
        T = (T_PIEZA[None] + (np.arange(k) * 24)[:, None, None]).reshape(-1, 3)
        self.mete(mat, V.reshape(-1, 3), U.reshape(-1, 2), T, N.reshape(-1, 3), np.repeat(self.rng.random(k), 24), K.reshape(-1))

    def caja(self, mat, x0, x1, y0, y1, z0, z1, canto=None):
        self.piezas(mat, [((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)], np.eye(3), ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), canto)

    def palo(self, mat, a, b, ancho, alto, arr=Z, canto=None):
        """Viga recta de a a b (puntos, o listas de puntos)."""
        a, b = np.atleast_2d(np.asarray(a, float)), np.atleast_2d(np.asarray(b, float))
        d = uno(b - a)
        lado = uno(np.cross(d, np.broadcast_to(arr, d.shape)))
        E = np.stack([lado, np.cross(lado, d), d], 1)
        H = np.stack([np.full(len(a), ancho / 2), np.full(len(a), alto / 2), np.linalg.norm(b - a, axis=1) / 2], 1)
        self.piezas(mat, (a + b) / 2, E, H, canto)

    def rocas(self, mat, C, E, H, cuadrada=6.0, ruido=0.10):
        """k piedras: cajas de esquinas redondeadas y cara irregular."""
        C = np.atleast_2d(np.asarray(C, float))
        k, m = len(C), len(P_ROCA)
        E, H = np.broadcast_to(np.asarray(E, float), (k, 3, 3)), np.broadcast_to(np.asarray(H, float), (k, 3))
        r = (np.abs(P_ROCA) ** cuadrada).sum(1) ** (-1 / cuadrada)
        Q = np.repeat((P_ROCA * r[:, None])[None], k, 0)
        for fr in (1.6, 3.4):
            w, f = self.rng.normal(0, fr, (k, 3, 3)), self.rng.random((k, 1, 3)) * 6.3
            Q = Q + ruido / fr * 1.6 * np.sin(np.einsum("kmi,kij->kmj", Q, w) + f)
        Q = Q * H[:, None]
        # Normales suaves: media de las caras que tocan cada punto (los puntos repetidos en las aristas comparten normal)
        a, b, c = (Q[:, T_ROCA[:, i]] for i in range(3))
        cen = (a + b + c) / 3
        n = np.cross(b - a, c - a)
        n *= np.sign(np.einsum("kmi,kmi->km", n, cen))[..., None]
        _, junto = np.unique(np.round(P_ROCA, 4), axis=0, return_inverse=True)
        junto = junto.reshape(-1)
        N = np.zeros((k, junto.max() + 1, 3))
        for i in range(3):
            np.add.at(N, (slice(None), junto[T_ROCA[:, i]]), n)
        N = uno(N[:, junto])
        U = np.stack([np.take_along_axis(Q, np.broadcast_to(E_ROCA[None, :, j:j + 1], (k, m, 1)), 2)[..., 0] for j in (1, 2)], -1)
        U = U + self.rng.random((k, 1, 2)) * 7
        V = C[:, None] + np.einsum("kmi,kij->kmj", Q, E)
        N = np.einsum("kmi,kij->kmj", N, E)
        T = (T_ROCA[None] + (np.arange(k) * m)[:, None, None]).reshape(-1, 3)
        self.mete(mat, V.reshape(-1, 3), U.reshape(-1, 2), T, N.reshape(-1, 3), np.repeat(self.rng.random(k), m))

    def torno(self, mat, centro, perfil, n=20, eje=Z, liso=True, azar=None):
        """Pieza de revolucion: perfil = [(radio, altura)]. Con liso=False y n pequeno sale facetada (faroles de seis lados)."""
        centro, eje = np.asarray(centro, float), uno(eje)
        u = uno(np.cross(eje, (0, 0, 1) if abs(eje[2]) < 0.9 else (1, 0, 0)))
        w = np.cross(eje, u)
        pf = np.asarray(perfil, float)
        d = np.diff(pf, axis=0)
        largo = np.concatenate([[0], np.cumsum(np.linalg.norm(d, axis=1))])
        ns = uno(np.stack([d[:, 1], -d[:, 0]], 1))                # normal (radial, eje) de cada tramo
        u0 = self.rng.random(2) * 5
        azar = self.rng.random() if azar is None else azar
        V, U, N, T = [], [], [], []
        for i in range(len(pf) - 1):
            def media(j, o):
                if 0 <= j < len(ns) and np.dot(ns[j], ns[o]) > 0.55:
                    return uno(ns[j] + ns[o])
                return ns[o]
            n0, n1 = media(i - 1, i), media(i + 1, i)
            for j in range(n):
                k = len(V)
                for q, (r, h), nn, l in ((j, pf[i], n0, largo[i]), (j + 1, pf[i], n0, largo[i]), (j + 1, pf[i + 1], n1, largo[i + 1]), (j, pf[i + 1], n1, largo[i + 1])):
                    a, an = 2 * math.pi * q / n, 2 * math.pi * (q if liso else j + 0.5) / n
                    V.append(centro + (u * math.cos(a) + w * math.sin(a)) * r + eje * h)
                    N.append((u * math.cos(an) + w * math.sin(an)) * nn[0] + eje * nn[1])
                    U.append((u0[0] + 2 * math.pi * q / n * max(pf[:, 0].max() * 0.8, 0.02), u0[1] + l))
                T += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        self.mete(mat, V, U, T, N, azar)

    def tubo(self, mat, a, b, ra, rb, n=12, tapas=True, azar=None):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        c = min(0.012, ra * 0.2, rb * 0.2, L * 0.2) if tapas else 0
        pf = [(0, 0), (ra - c, 0), (ra, c), (rb, L - c), (rb - c, L), (0, L)] if tapas else [(ra, 0), (rb, L)]
        self.torno(mat, a, pf, n, b - a, azar=azar)

    def barrido(self, mat, pts, ancho, alto, arr=Z, canto=0.012, tapas=True):
        """Viga curva de una pieza, con los cantos matados, a lo largo de una lista de puntos."""
        pts = np.asarray(pts, float)
        d = uno(np.gradient(pts, axis=0))
        lado = uno(np.cross(d, np.broadcast_to(arr, d.shape)))
        up = np.cross(lado, d)
        largo = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        a, b = ancho / 2, alto / 2
        c = min(canto, a * 0.4, b * 0.4)
        sec = [(a, -b + c, 1, 0), (a, b - c, 1, 0), (a - c, b, 0, 1), (-a + c, b, 0, 1), (-a, b - c, -1, 0), (-a, -b + c, -1, 0), (-a + c, -b, 0, -1), (a - c, -b, 0, -1)]
        per = np.concatenate([[0], np.cumsum([math.dist(sec[i][:2], sec[(i + 1) % 8][:2]) for i in range(8)])]) + self.rng.random() * 5
        v0 = self.rng.random() * 5
        V, U, N, T, K = [], [], [], [], []
        for j in range(9):
            x, y, nx, ny = sec[j % 8]
            V.append(pts + lado * x + up * y)
            N.append(lado * nx + up * ny)
            U.append(np.stack([np.full(len(pts), per[j]), v0 + largo], 1))
            K.append(np.full(len(pts), (0, 1, 1, 0, 0, 1, 1, 0, 0)[j], float))
        m = len(pts)
        for j in range(8):
            for i in range(m - 1):
                p, q = j * m + i, (j + 1) * m + i
                T += [(p, p + 1, q + 1), (p, q + 1, q)]
        az = self.rng.random()
        self.mete(mat, np.vstack(V), np.vstack(U), T, np.vstack(N), az, np.concatenate(K))
        if tapas:
            for i, s in ((0, -1), (m - 1, 1)):
                P = np.array([V[j][i] for j in range(8)])
                self.mete(mat, P, np.array([sec[j][:2] for j in range(8)]) + v0, [(0, j, j + 1) for j in range(1, 7)], np.tile(d[i] * s, (8, 1)), az)

    def lamina(self, mat, P, uv, fuera, azar=None, canto=None, peso=0.0):
        """Superficie de una cuadricula de puntos (n, m, 3), con luz suave."""
        P = np.asarray(P, float)
        n, m = P.shape[:2]
        N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
        N = uno(np.where((N @ np.asarray(fuera, float))[..., None] < 0, -N, N))
        T = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
        T += [(i * m + j, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
        self.mete(mat, P.reshape(-1, 3), np.asarray(uv).reshape(-1, 2), T, N.reshape(-1, 3), azar, canto, np.asarray(peso, float).reshape(-1) if np.ndim(peso) else peso)

    def tela(self, mat, P, uv, fuera, azar=None, canto=None, peso=0.0, grueso=0.004):
        """Lamina que se ve por los dos lados. peso = cuanto la mueve el viento (0 sujeta, 1 suelta)."""
        azar = self.rng.random() if azar is None else azar
        f = np.asarray(fuera, float)
        self.lamina(mat, np.asarray(P) + f * grueso, uv, f, azar, canto, peso)
        self.lamina(mat, np.asarray(P) - f * grueso, uv, -f, azar, canto, peso)

    def rotulo(self, mat, o, ancho, alto, letras, u, fuera, peso=None, filas=1):
        """Cartel o tela con letras de arriba abajo. o = centro de arriba, u = hacia la derecha de quien lo lee."""
        o, u, fuera = np.asarray(o, float), uno(u), uno(fuera)
        n = len(letras)
        for i, l in enumerate(letras):
            a, t = np.linspace(-0.5, 0.5, 2 if peso is None else 5), np.linspace(0, 1, 2 if peso is None else 5)
            P = o + u * (a * ancho)[None, :, None] - Z * ((i + t) / n * alto)[:, None, None]
            # La letra guarda su proporcion: lo que sobra del hueco queda vacio
            k = alto / n / ancho
            du, dv = (a * max(1.0, 1 / k) if k < 1 else a), ((t - 0.5) * max(1.0, k) if k > 1 else t - 0.5)
            uv = casilla(l) + (np.stack(np.broadcast_arrays(np.clip(du, -0.49, 0.49)[None], np.clip(dv, -0.49, 0.49)[:, None]), -1) + 0.5) / (8, 4)
            met = np.broadcast_arrays((a * ancho)[None], ((i + t) / n * alto)[:, None])
            w = 0.0 if peso is None else np.broadcast_to(peso(np.stack(np.broadcast_arrays(a[None], ((i + t) / n)[:, None]), -1)), (len(t), len(a)))
            self.lamina(mat, P + fuera * 0.004, uv, fuera, met[0].reshape(-1), met[1].reshape(-1), w)

    # --- Tejados de teja japonesa -------------------------------------------------------------------------------
    def faldon(self, pto, medio, ancho=0.30, paso=0.27, grueso=0.22, viga="Viga", cabio=0.45, puntas=None, vuelo=0.45):
        """Un lado del tejado, teja a teja. pto(u, v) -> (x, y, z) con listas (u de -1 a 1 a lo largo, v de 0 alero a 1 cumbrera);
        medio(v) = media longitud a esa altura: las columnas de tejas son rectas y se cortan en las esquinas, como de verdad."""
        def P(y, v):
            v = np.clip(v, 0, 1)
            u = np.clip(y / medio(v), -1, 1)
            return np.stack([np.asarray(q, float) for q in np.broadcast_arrays(*pto(u, v))], -1)
        m0 = float(medio(np.array(0.0)))
        eje = P(np.zeros(25), np.linspace(0, 1, 25))
        L = np.linalg.norm(np.diff(eje, axis=0), axis=1).sum()
        nf, nc = max(2, int(round(L / paso))), max(4, int(round(2 * m0 / ancho)))
        w, dv = 2 * m0 / nc, 1.0 / nf
        fila, col = (q.ravel() for q in np.meshgrid(np.arange(nf), np.arange(nc), indexing="ij"))
        yc, v0 = -m0 + col * w, fila * dv
        dentro = np.minimum(np.abs(yc), np.abs(yc + w)) < medio(v0) - 0.02
        yc, v0, fila = yc[dentro], v0[dentro], fila[dentro]
        k = len(yc)
        ce, e = yc + w / 2, 0.02
        lim = np.maximum(medio(v0 + dv * 0.5) - 0.05, 0.02)
        cy = np.clip(ce, -lim, lim)
        ty = uno(P(cy + e, v0 + dv * 0.5) - P(cy - e, v0 + dv * 0.5))
        tv = uno(P(cy, np.minimum(v0 + dv, 1)) - P(cy, v0))
        n = uno(np.cross(ty, tv))
        n *= np.sign(n[:, 2:3])
        # Perfil de una teja: canal ancho y lomo
        a = np.array((0, 0.11, 0.24, 0.38, 0.52, 0.64, 0.72, 0.80, 0.88, 0.95, 1.0))
        f = lambda s: np.where(s < 0.64, -0.030 * np.sin(np.pi * s / 0.64), 0.052 * np.sin(np.pi * (s - 0.64) / 0.36)) * ancho / 0.30  # noqa: E731
        h, dh = f(a), (f(np.minimum(a + 0.01, 1)) - f(np.maximum(a - 0.01, 0))) / (0.02 * w)
        na = len(a)
        giro = self.rng.normal(0, 0.006, (k, 1))
        sube = self.rng.normal(0, 0.004, (k, 1))
        baja = self.rng.normal(0, 0.035, (k, 1)) * dv * (fila > 0)[:, None]
        Y = yc[:, None] + a[None] * w
        V, N, U = [], [], []
        for b, alza, tipo in ((0.0, 0.045, 0), (1.18, 0.0, 0), (0.0, 0.045, 1), (0.0, 0.008, 1)):
            vv = v0[:, None] + b * dv + baja + giro * (a[None] - 0.5)
            q = P(Y, vv) + n[:, None] * (h[None] + alza + sube + giro * 2 * (a[None] - 0.5))[..., None]
            V.append(q)
            N.append(np.broadcast_to(-tv[:, None] + n[:, None] * 0.25, q.shape) if tipo else n[:, None] - ty[:, None] * dh[None, :, None])
            U.append(np.stack(np.broadcast_arrays(a[None] * w, np.full((k, 1), b * paso + (0.05 if tipo and alza < 0.02 else 0))), -1))
        V, N, U = np.stack(V, 1), np.stack(N, 1), np.stack(U, 1) + self.rng.random((k, 1, 1, 2)) * 7
        t = []
        for r in (0, 2):
            for i in range(na - 1):
                p, q = r * na + i, (r + 1) * na + i
                t += [(p, p + 1, q + 1), (p, q + 1, q)]
        T = (np.array(t)[None] + (np.arange(k) * 4 * na)[:, None, None]).reshape(-1, 3)
        self.mete("Teja", V.reshape(-1, 3), U.reshape(-1, 2), T, N.reshape(-1, 3), np.repeat(self.rng.random(k), 4 * na))
        # Remate redondo de cada lomo en el alero
        for i in range(nc):
            y = -m0 + (i + 0.82) * w
            if abs(y) < m0 - 0.05:
                p, q = P(np.array(y), np.array(0.0)), P(np.array(y), np.array(0.1))
                d = uno((p - q) * (1, 1, 0.4))
                self.torno("Teja", p + Z * 0.065 - d * 0.02, [(0.066, 0), (0.066, 0.045), (0.054, 0.05), (0.05, 0.04), (0, 0.04)], 10, d)
        # Debajo: tablero, tabla del alero y cabios a la vista
        us, vs = np.linspace(-1, 1, 25), np.linspace(0, 1, 8)
        S = np.stack([np.stack([np.asarray(q, float) for q in np.broadcast_arrays(*pto(us, v))], -1) for v in vs])
        uvs = np.stack(np.broadcast_arrays(us[None] * m0, vs[:, None] * L), -1)
        self.lamina("Teja", S - Z * 0.035, uvs, Z)
        self.lamina(viga, S - Z * grueso, uvs, -Z)
        fuera = uno((S[0, 12] - S[2, 12]) * (1, 1, 0))
        self.barrido(viga, S[0] - Z * (grueso * 0.5 + 0.02) - fuera * 0.03, 0.05, grueso, tapas=False)
        ys = np.arange(-m0 + cabio * 0.5, m0, cabio)
        hasta = np.full(len(ys), vuelo)
        prueba = np.linspace(0, vuelo, 40)
        for i, y in enumerate(ys):
            vale = prueba[medio(prueba) > abs(y) + 0.05]
            hasta[i] = vale[-1] if len(vale) else 0
        ys, hasta = ys[hasta > 0.03], hasta[hasta > 0.03]
        for c0, c1 in ((0.0, 0.5), (0.5, 1.0)):
            A, B = P(ys, hasta * c0), P(ys, hasta * c1)
            if c0 == 0:
                A = A - fuera * 0.10
            self.palo(viga, A - Z * (grueso + 0.055), B - Z * (grueso + 0.055), 0.085, 0.12)
            if c0 == 0 and puntas:
                self.piezas(puntas, A - Z * (grueso + 0.055), np.stack([uno(np.cross(Z, B - A)), uno(np.cross(B - A, np.cross(Z, B - A))), uno(B - A)], 1), (0.047, 0.065, 0.008))

    def lomo(self, pts, capas=3, ancho=0.36, r=0.085, paso=0.31):
        """Cumbrera o arista: hiladas de tejas planas y una fila de tejas redondas encima."""
        pts = np.asarray(pts, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        n = max(1, int(round(s[-1] / paso)))
        corta = lambda t: np.stack([np.interp(t, s, pts[:, i]) for i in range(3)], -1)  # noqa: E731
        q = corta(np.linspace(0, s[-1], n + 1))
        d = uno(np.diff(q, axis=0))
        lado = uno(np.cross(d, Z))
        up = np.cross(lado, d)
        E = np.stack([lado, up, d], 1)
        for c in range(capas):
            j = self.rng.normal(0, 0.003, (n, 1))
            H = np.stack([np.full(n, ancho / 2 - 0.022 * c), np.full(n, 0.024), np.linalg.norm(np.diff(q, axis=0), axis=1) / 2 - 0.002], 1)
            self.piezas("Teja", (q[1:] + q[:-1]) / 2 + up * (0.03 + 0.062 * c) + lado * j, E, H, 0.008)
        z = 0.062 * capas + 0.05
        for i in range(n):
            u = up[i] * (z + self.rng.normal(0, 0.003))
            self.tubo("Teja", q[i] + u, q[i + 1] + u + d[i] * 0.03, r * 1.08, r * 0.95, 12)
        return up[0] * z, up[-1] * z

    def onigawara(self, p, d, e=1.0):
        """Teja de remate de la cumbrera, mirando a d."""
        p, d = np.asarray(p, float), uno(d)
        l = np.cross(Z, d)
        E = np.stack([l, Z, d])
        self.piezas("Teja", [p + Z * 0.20 * e], E, (0.27 * e, 0.24 * e, 0.06 * e), 0.04)
        self.piezas("Teja", [p + Z * 0.50 * e], E, (0.17 * e, 0.10 * e, 0.055 * e), 0.05)
        for s in (-1, 1):
            self.torno("Teja", p + l * s * 0.27 * e + Z * 0.06 * e - d * 0.06 * e, [(0, 0), (0.12 * e, 0), (0.13 * e, 0.06 * e), (0.10 * e, 0.14 * e), (0, 0.15 * e)], 14, d)
        self.torno("Teja", p + Z * 0.24 * e + d * 0.05 * e, [(0.14 * e, 0), (0.14 * e, 0.03 * e), (0.10 * e, 0.035 * e), (0.07 * e, 0.06 * e), (0, 0.075 * e)], 16, d)

    def dos_aguas(self, z, hx, hy, alto, px, py, pared, alza=0.18, viga="Viga", **teja):
        """Tejado a dos aguas con la cumbrera a lo largo de Y. hx, hy = medias medidas con aleros; px, py = las paredes."""
        def pto(s):
            return lambda u, v: (s * hx * (1 - v), u * hy * (1 + 0.01 * (1 - v)), z + alto * v * (0.72 + 0.28 * v) + alza * np.abs(u) ** 4)
        vs = np.linspace(0, 1, 14)
        for s in (-1, 1):
            self.faldon(pto(s), lambda v: hy + 0 * v, viga=viga, **teja)
            for e in (-1, 1):                                 # tabla curva del hastial y su fila de tejas
                q = np.stack(np.broadcast_arrays(*pto(s)(float(e), vs)), -1)
                self.barrido(viga, q + (0, -e * 0.03, -0.17), 0.07, 0.34, canto=0.015)
                self.barrido(viga, q + (0, e * 0.03, -0.07), 0.05, 0.10)
                self.lomo(q[1:-1] + (0, -e * 0.08, 0.02), 0, r=0.075)
        ys = np.linspace(-hy, hy, 15)
        arriba, _ = self.lomo(np.stack([0 * ys, ys, z + alto + 0.02 + alza * np.abs(ys / hy) ** 4], 1), 4, 0.42, 0.10)
        for e in (-1, 1):
            self.onigawara((0, e * (hy + 0.03), z + alto + alza - 0.02), (0, e, 0))
            y, zt = e * py, z + alto * 0.93                   # triangulo del hastial
            borde = z + alto * (1 - px / hx) * 0.72
            self.cara(pared, [(-px, y, z - 0.6), (px, y, z - 0.6), (px, y, borde), (-px, y, borde)], (0, e, 0))
            self.cara(pared, [(-px, y, borde), (px, y, borde), (0, y, zt)], (0, e, 0))
            yy = y + e * 0.04
            self.caja(viga, -0.1, 0.1, yy - 0.07, yy + 0.07, z - 0.3, zt)
            self.caja(viga, -px, px, yy - 0.08, yy + 0.08, borde - 0.24, borde)
            for s in (-1, 1):
                self.caja(viga, s * px * 0.5 - 0.06, s * px * 0.5 + 0.06, yy - 0.05, yy + 0.05, borde, borde + (zt - borde) * 0.5)
            self.caja(viga, -px * 0.55, px * 0.55, yy - 0.06, yy + 0.06, borde + (zt - borde) * 0.42, borde + (zt - borde) * 0.42 + 0.14)
            self.caja(viga, -0.12, 0.12, e * hy - 0.10, e * hy + 0.06, z + alto - 0.62, z + alto - 0.05, 0.05)      # gegyo: colgante del hastial

    def cuatro_aguas(self, z, ax, ay, bx, by, alto, alza=0.6, viga="Viga", **teja):
        """Tejado a cuatro aguas con las esquinas levantadas, de (ax, ay) en el alero a (bx, by) arriba."""
        def lado(k):
            def f(u, v):
                hx, hy = ax + (bx - ax) * v, ay + (by - ay) * v
                x, y = (hx, u * hy) if k == 0 else (-hx, u * hy) if k == 1 else (u * hx, hy) if k == 2 else (u * hx, -hy)
                ext = 1 + 0.05 * np.abs(u) ** 4 * (1 - v)
                return (x * ext, y * ext, z + alto * v ** 1.35 + alza * np.abs(u) ** 3.5 * (1 - v) ** 2)
            return f
        for k in range(4):
            a, b = (ay, by) if k < 2 else (ax, bx)
            self.faldon(lado(k), lambda v, a=a, b=b: a + (b - a) * v, viga=viga, **teja)
        vs = np.linspace(0, 1, 12)
        for k in (0, 1):                                      # limas (aristas de las esquinas)
            for u in (-1.0, 1.0):
                q = np.stack(np.broadcast_arrays(*lado(k)(u, vs)), -1)
                self.lomo(q + Z * 0.03, 2, 0.36, 0.095)
                d = uno((q[0] - q[1]) * (1, 1, 0))
                self.onigawara(q[0] + Z * 0.06, d, 0.75)
                self.barrido(viga, q[:6] - Z * 0.36, 0.18, 0.24)

    def datos(self):
        r = {}
        for mat, trozos in self.p.items():
            ini = np.cumsum([0] + [len(t[0]) for t in trozos])
            v = np.vstack([t[0] for t in trozos])
            r[mat] = (v, np.vstack([t[1] for t in trozos]), np.vstack([t[2] + k for t, k in zip(trozos, ini)]), np.vstack([t[3] for t in trozos]),
                      np.vstack([t[4][:, :2] for t in trozos]), np.stack([v[:, 2], np.concatenate([t[4][:, 2] for t in trozos])], 1))
        return r


# --- Piezas de fachada ---------------------------------------------------------------------------------------------
def panel(m, tipo, eje, s, y0, y1, z0, z1, madera):
    """Un vano entre postes. eje 'x': en el plano x = s mirando hacia fuera (segun el signo de s); eje 'y': igual en y."""
    fuera = 1 if s > 0 else -1
    L, H = y1 - y0, z1 - z0
    rng = m.rng

    def varias(mat, filas, canto=None):
        """filas = [(d0, d1, a0, a1, z0, z1)]: d hacia fuera, a a lo largo de la fachada."""
        f = np.asarray(filas, float)
        d, a, z = s + fuera * (f[:, 0] + f[:, 1]) / 2, (f[:, 2] + f[:, 3]) / 2, (f[:, 4] + f[:, 5]) / 2
        hd, ha, hz = (f[:, 1] - f[:, 0]) / 2, (f[:, 3] - f[:, 2]) / 2, (f[:, 5] - f[:, 4]) / 2
        o = ((d, a, z), (hd, ha, hz)) if eje == "x" else ((a, d, z), (ha, hd, hz))
        m.piezas(mat, np.stack(o[0], 1), np.eye(3), np.stack(o[1], 1), canto)

    def c(mat, d0, d1, a, b, za, zb):
        varias(mat, [(d0, d1, a, b, za, zb)])

    def punto(d, a, z):
        return np.stack(np.broadcast_arrays(s + fuera * d, a, z) if eje == "x" else np.broadcast_arrays(a, s + fuera * d, z), -1)
    normal = np.array((fuera, 0, 0) if eje == "x" else (0, fuera, 0), float)

    def tablas_h(za, zb, alto=0.19):
        """Tablas tumbadas montadas una sobre otra, con listones (shitami)."""
        n = max(1, int(round((zb - za) / alto)))
        h = (zb - za) / n
        for i in range(n):
            j = rng.normal(0, 0.002)
            p0, p1 = punto(0.045 + j, y0, za + h * i), punto(0.016 + j, y0, za + h * (i + 1) + 0.02)
            o = punto(0, y1, 0) - punto(0, y0, 0)
            m.piezas(madera, [(p0 + p1 + o) / 2], np.stack([uno(o), uno(p1 - p0), np.cross(uno(o), uno(p1 - p0))]), (L / 2, np.linalg.norm(p1 - p0) / 2, 0.008), 0.004)
        k = max(2, int(round(L / 0.5)))
        varias(madera, [(0.03, 0.068, y0 + L * i / k - 0.016, y0 + L * i / k + 0.016, za, zb) for i in range(1, k)])

    def tablas_v(za, zb, d=0.02, ancho=0.22):
        """Tablas de pie, de anchos distintos."""
        n = max(2, int(round(L / ancho)))
        a = np.concatenate([[0], np.cumsum(rng.uniform(0.75, 1.25, n))])
        a = y0 + L * a / a[-1]
        j = rng.normal(0, 0.004, n)
        varias(madera, [(d - 0.02 + q, d + 0.03 + q, p + 0.003, r - 0.003, za, zb) for p, r, q in zip(a, a[1:], j)])

    def estera(a, b, za, zb, d):
        """Persiana de canas (sudare), a medio bajar, con el rollo debajo."""
        n = int((zb - za) / 0.022)
        varias("Bambu", [(d + 0.004 * math.sin(i * 0.4), d + 0.011 + 0.004 * math.sin(i * 0.4), a, b, zb - 0.022 * (i + 1) + 0.001, zb - 0.022 * i) for i in range(n)], 0.003)
        varias("Tela", [(d + 0.012, d + 0.018, a + (b - a) * q - 0.006, a + (b - a) * q + 0.006, za, zb) for q in (0.15, 0.5, 0.85)])
        m.tubo("Bambu", punto(d + 0.02, a, za - 0.03), punto(d + 0.02, b, za - 0.03), 0.045, 0.045, 10)

    reja = "CelosiaRoja" if madera in ("MaderaRoja", "Bermellon") else "Celosia"
    if tipo == "abierto":                                      # sin puerta: se ve (y se entra en) la habitacion
        c(madera, -0.02, 0.06, y0, y1, z1 - 0.30, z1)
        cortina(m, punto, normal, y0, y1, z1 - 0.24, 0.52, 0.24, *m.noren)
    elif tipo == "shoji":                                      # papel con reticula: puertas y ventanas con luz
        zb = z0 + min(0.6, H * 0.25)
        tablas_v(z0, zb, 0.01, 0.3)
        c(madera, 0.0, 0.07, y0, y1, zb - 0.05, zb + 0.03)
        c("Papel", -0.02, 0.0, y0, y1, zb, z1)
        n = max(2, int(round(L / 0.3)))
        f, marco = [], []
        for i in range(n + 1):
            a = y0 + L * i / n
            g, d = (0.032, 0.055) if i in (0, n, n // 2) else (0.012, 0.016)
            (marco if d > 0.05 else f).append((0.0, d, a - g, a + g, zb, z1))
        k = max(2, int(round((z1 - zb) / 0.27)))
        for i in range(k + 1):
            a, g = zb + (z1 - zb) * i / k, 0.03 if i in (0, k) else 0.010
            (marco if i in (0, k) else f).append((0.0, 0.05 if i in (0, k) else 0.014, y0, y1, a - g, a + g))
        varias(madera, marco, 0.004)
        varias("Reja", f, 0.003)
        if z0 > 3 and L > 1.2 and rng.random() < 0.45:
            estera(y0 + 0.12, y1 - 0.12, z1 - H * rng.uniform(0.3, 0.6), z1 - 0.1, 0.11)
    elif tipo == "celosia":                                    # listones verticales delante del papel
        tablas_v(z0, z0 + 0.45, 0.03, 0.25)
        c("PapelCelosia", -0.02, 0.0, y0, y1, z0 + 0.45, z1)
        n = max(4, int(round(L / 0.155)))
        j = rng.normal(0, 0.0025, (n, 2))
        varias(reja, [(0.005 + p, 0.045 + p, y0 + L * (i + 0.5) / n - 0.030 + q, y0 + L * (i + 0.5) / n + 0.030 + q, z0 + 0.4, z1) for i, (p, q) in enumerate(j)], 0.006)
        varias(madera, [(0.0, 0.075, y0, y1, a - 0.035, a + 0.035) for a in (z0 + 0.45, z0 + 0.45 + (H - 0.45) * 0.62, z1 - 0.05)])
    elif tipo == "tablas":
        tablas_v(z0, z1)
        varias(madera, [(0.04, 0.085, y0, y1, a - 0.045, a + 0.045) for a in (z0 + H * 0.2, z0 + H * 0.8)])
    elif tipo == "muro":                                       # tablas abajo y enlucido arriba
        c("Enlucido", -0.03, 0.0, y0, y1, z0 + H * 0.42, z1)
        c(madera, -0.03, 0.0, y0, y1, z0, z0 + H * 0.42)
        tablas_h(z0 + 0.1, z0 + H * 0.42 - 0.04)
        c("Viga", 0.0, 0.09, y0, y1, z0 + H * 0.42 - 0.07, z0 + H * 0.42 + 0.06)
        if L > 1.5:
            c("Viga", 0.0, 0.035, y0, y1, z0 + H * 0.74, z0 + H * 0.74 + 0.1)
    elif tipo == "ventana":                                    # enlucido con ventana de celosia
        c("Enlucido", -0.03, 0.0, y0, y1, z0, z1)
        a, b, za, zb = y0 + L * 0.16, y1 - L * 0.16, z0 + H * 0.3, z0 + H * 0.82
        c("PapelCelosia", 0.0, 0.012, a, b, za, zb)
        n = max(3, int((b - a) / 0.17))
        varias(reja, [(0.012, 0.05, a + (b - a) * i / n - 0.02, a + (b - a) * i / n + 0.02, za, zb) for i in range(n + 1)], 0.006)
        varias(madera, [(0.0, 0.12, a - 0.1, b + 0.1, za - 0.07, za + 0.03), (0.0, 0.10, a - 0.1, b + 0.1, zb - 0.03, zb + 0.06),
                        (0.0, 0.10, a - 0.06, a, za, zb), (0.0, 0.10, b, b + 0.06, za, zb), (0.02, 0.06, a, b, (za + zb) / 2 - 0.02, (za + zb) / 2 + 0.02)])
        p, q = punto(0.0, (a + b) / 2, zb + 0.2), punto(0.42, (a + b) / 2, zb + 0.08)     # tejadillo de tablas
        o = uno(punto(0, 1, 0) - punto(0, 0, 0))
        m.piezas(madera, [(p + q) / 2], np.stack([o, uno(q - p), np.cross(o, uno(q - p))]), ((b - a) / 2 + 0.18, np.linalg.norm(q - p) / 2, 0.014))
        for t in (a - 0.02, b + 0.02):
            m.palo(madera, punto(0.0, t, zb + 0.0), punto(0.34, t, zb + 0.07), 0.04, 0.05)
    elif tipo == "puerta":                                     # puerta corredera con cortina de tela (noren)
        panel(m, "shoji", eje, s, y0, y1, z0, z1 - 0.35, madera)
        c(madera, -0.02, 0.08, y0, y1, z1 - 0.4, z1)
        cortina(m, punto, normal, y0, y1, z1 - 0.29, 0.82)


def cortina(m, punto, normal, y0, y1, z, cae, d=0.24, mat="Tela", letras=None):
    """Cortina corta de la entrada (noren), en tres panos colgados de una cana. letras = la de cada pano (None, vacio)."""
    L, rng = y1 - y0, m.rng
    m.tubo("Bambu", punto(d, y0 - 0.02, z), punto(d, y1 + 0.02, z), 0.022, 0.022, 10)
    az = rng.random()
    r = derecha(normal)
    s = 1 if np.dot(punto(0, 1, 0) - punto(0, 0, 0), r) > 0 else -1
    for i in range(3):
        a = np.linspace(y0 + L * i / 3 + 0.015, y0 + L * (i + 1) / 3 - 0.015, 15)
        t = np.linspace(0, 1, 9)[:, None]
        fase = rng.uniform(0, 6, 2)
        onda = (0.012 + 0.03 * t) * np.sin(a[None] * 17 + fase[0]) + 0.05 * t * t * math.sin(fase[1])
        zz = z - t * (cae + 0.012 * np.sin(a[None] * 9 + fase[0]))
        P = punto(d + onda, a[None], zz)
        met = np.broadcast_arrays(a[None], -zz)
        if letras is None:
            m.tela(mat, P, np.stack(met, -1), normal, az)
        else:
            w = min(L / 3, cae)
            uv = [np.clip(q, -0.49, 0.49) for q in (s * (a[None] - a.mean()) / w, (t - 0.5) * cae / w)]
            l = letras[i if s > 0 else 2 - i]
            m.tela(mat, P, casilla(l) + (np.stack(np.broadcast_arrays(*uv), -1) + 0.5) / (8, 4), normal, met[0].reshape(-1), met[1].reshape(-1))


def cartel(m, c, letras, lado, fuera, mat="Rotulo", tumbado=True, marco=0.05, doble=False):
    """Tabla con letras. c = centro, lado = tamano de cada letra."""
    c, f = np.asarray(c, float), uno(fuera)
    n = len(letras)
    an, al = (lado * n, lado) if tumbado else (lado, lado * n)
    m.piezas("Viga", [c], np.stack([f, derecha(f), Z]), (0.022, an / 2 + marco, al / 2 + marco), 0.012)
    for g in ((f, -f) if doble else (f,)):
        d = derecha(g)
        if tumbado:
            for i, l in enumerate(letras):
                m.rotulo(mat, c + g * 0.022 + d * (lado * (i + 0.5) - an / 2) + Z * lado / 2, lado, lado, l, d, g)
        else:
            m.rotulo(mat, c + g * 0.022 + Z * al / 2, an, al, letras, d, g)


def planta(m, hx, hy, z0, z1, frente, lados, detras, madera, poste=0.09, viga="Viga", fondo=3.4):
    """Las cuatro fachadas de un piso. frente = lista de vanos; lados y detras = tipos que se repiten.
    Con vanos "abierto" deja detras una habitacion hueca de 'fondo' metros; devuelve su caja (x0, x1, y0, y1)."""
    X, Y, sala = hx - 0.03, hy - 0.03, None
    ab = [i for i, t in enumerate(frente) if t == "abierto"]
    if not ab:
        m.caja("Viga", -X, X, -Y, Y, z0, z1)
    else:
        w = 2 * hy / len(frente)
        x0, y0, y1 = hx - fondo, max(-hy + w * ab[0] - 0.5 * w, -hy + 0.2), min(-hy + w * (ab[-1] + 1) + 0.5 * w, hy - 0.2)
        sala = (x0, hx, y0, y1)
        m.caja("Viga", -X, x0, -Y, Y, z0, z1)
        m.caja("Viga", x0, X, -Y, y0, z0, z1)
        m.caja("Viga", x0, X, y1, Y, z0, z1)
        e, zs, zt = 0.02, z0 + 0.10, z1 - 0.02
        m.cara("Enlucido", [(x0 + e, y0, zs), (x0 + e, y1, zs), (x0 + e, y1, zt), (x0 + e, y0, zt)], (1, 0, 0))
        for y, f in ((y0 + e, 1), (y1 - e, -1)):
            m.cara("Enlucido", [(x0, y, zs), (hx - 0.03, y, zs), (hx - 0.03, y, zt), (x0, y, zt)], (0, f, 0))
        n = int((y1 - y0) / 0.24)                              # suelo de tablas y techo con vigas
        a = y0 + (np.arange(n) + 0.5) * (y1 - y0) / n
        m.piezas("Tablon", np.column_stack([0 * a + (x0 + hx) / 2, a, 0 * a + zs - 0.03]), np.eye(3), (fondo / 2, (y1 - y0) / n / 2 - 0.002, 0.03), 0.004)
        m.cara("Madera", [(x0, y0, zt), (hx, y0, zt), (hx, y1, zt), (x0, y1, zt)], (0, 0, -1))
        for x in np.linspace(x0 + 0.3, hx - 0.5, 4):
            m.caja("Viga", x - 0.06, x + 0.06, y0, y1, zt - 0.16, zt)
        for y in (y0 + 0.05, y1 - 0.05):
            m.caja("Viga", x0, x0 + 0.1, y - 0.05, y + 0.05, zs, zt)

    def tira(eje, s, medio, tipos):
        n = len(tipos)
        pon = lambda mat, p, q, a, b, za, zb: m.caja(mat, *((p, q, a, b) if eje == "x" else (a, b, p, q)), za, zb)  # noqa: E731
        for i, t in enumerate(tipos):
            panel(m, t, eje, s, -medio + 2 * medio * i / n, -medio + 2 * medio * (i + 1) / n, z0, z1, madera)
        for i in range(n + 1):
            a, g = -medio + 2 * medio * i / n, poste * (1.25 if i in (0, n) else m.rng.uniform(0.92, 1.05))
            pon(viga, s - poste - 0.06, s + poste + 0.06, a - g, a + g, z0, z1)
        for z, g in ((z0 + 0.06, 0.08), (z1 - 0.08, 0.10)):
            o = m.rng.uniform(0.10, 0.16)                      # las vigas asoman en las esquinas
            pon(viga, s - 0.135, s + 0.135, -medio - o, medio + o, z - g, z + g)
    tira("x", hx, hy, frente)
    tira("x", -hx, hy, [detras] * max(2, round(hy * 2 / 2.2)))
    for s in (-1, 1):
        tira("y", s * hy, hx, [lados[i % len(lados)] for i in range(max(2, round(hx * 2 / 2.2)))])
    return sala


def farolillo(m, x, y, z, r=0.24, alto=0.62, letra="祭", mat="FarolRojo", giro=0.0):
    """Farolillo de papel (chochin) colgado en (x, y, z = enganche): papel tensado sobre aros de bambu, bocas lacadas con su
    aro dorado, asa de alambre, la letra pintada por delante y por detras, y una borla."""
    c = np.array((x, y, z - 0.24 - alto))
    n, aros = 24, max(9, int(alto / 0.045))
    t = np.linspace(0, 1, 2 * aros + 1)
    rr = r * (0.60 + 0.40 * np.sin(np.pi * t) ** 0.62) * np.where(np.arange(len(t)) % 2, 0.972, 1.0)
    a = np.linspace(0, 2 * math.pi, n + 1)
    d = np.stack([np.cos(a + giro), np.sin(a + giro), 0 * a], 1)
    P = c + d[None] * rr[:, None, None] + Z * (t * alto)[:, None, None]
    # La letra ocupa un tercio de vuelta, dos veces; el resto del papel cae en el margen vacio de su casilla
    an = min(0.62 * alto, 1.5 * r)
    s = ((a + math.pi / 2) % math.pi - math.pi / 2) * r
    u = np.clip(-s / an, -0.49, 0.49)                            # hacia la derecha de quien la mira
    v = np.clip((0.5 - t) * alto / an, -0.49, 0.49)
    uv = casilla(letra) + (np.stack(np.broadcast_arrays(u[None], v[:, None]), -1) + 0.5) / (8, 4)
    salto = np.nonzero(np.abs(np.diff(u)) > 0.5)[0]              # donde empieza la segunda cara no puede haber un triangulo que cruce la casilla
    cortes = [0, *(int(i) for i in salto), n]
    N = uno(d[None] - Z * (np.gradient(rr) / np.gradient(t * alto))[:, None, None])
    m_ = len(a)
    for i0, i1 in zip(cortes, cortes[1:]):
        for j0, j1 in ((i0, i0 + 1), (i0 + 1, i1)) if i0 else ((i0, i1),):
            q = slice(j0, j1 + 1)
            k = j1 - j0 + 1
            if k < 2:
                continue
            uq = uv[:, q].copy()
            if j1 == j0 + 1 and i0:
                uq[..., 0] = uv[:, j1:j1 + 1, 0]
            T = [(e * k + f, e * k + f + 1, (e + 1) * k + f + 1) for e in range(len(t) - 1) for f in range(k - 1)]
            T += [(e * k + f, (e + 1) * k + f + 1, (e + 1) * k + f) for e in range(len(t) - 1) for f in range(k - 1)]
            met = np.broadcast_arrays((a[q] * r)[None], (t * alto)[:, None])
            m.mete(mat, P[:, q].reshape(-1, 3), uq.reshape(-1, 2), T, N[:, q].reshape(-1, 3), met[0].reshape(-1), met[1].reshape(-1))
    b = r * 0.62
    for z0, s in ((alto, 1), (0.0, -1)):                         # bocas
        o = c + Z * z0
        m.torno("Laca", o, [(b * 0.80, 0), (b * 1.04, -0.012 * s), (b * 1.06, 0.035 * s), (b * 0.98, 0.065 * s), (b * 0.80, 0.065 * s), (b * 0.78, 0.0)][::s], 20)
        m.torno("Oro", o + Z * 0.018 * s, [(b * 1.05, -0.007), (b * 1.085, 0), (b * 1.05, 0.007)], 20)
    m.torno("Laca", c, [(0, -0.01), (b * 0.82, -0.01)], 12)
    # Asa de alambre y cuerda
    q = np.linspace(0, math.pi, 9)
    e = np.array((-math.sin(giro), math.cos(giro), 0))
    asa = c + Z * (alto + 0.05) + e * (np.cos(q) * b)[:, None] + Z * (np.sin(q) * 0.11)[:, None]
    for i in range(8):
        m.tubo("Laca", asa[i], asa[i + 1], 0.005, 0.005, 5, False)
    m.tubo("Paja", c + Z * (alto + 0.16), (x, y, z), 0.007, 0.007, 6, False)
    # Borla
    o = c - Z * 0.06
    m.tubo("Oro", o, o - Z * 0.05, 0.010, 0.016, 8)
    for i in range(9):
        w = np.array((math.cos(i * 0.698), math.sin(i * 0.698), 0)) * 0.016
        m.tubo("TelaRoja", o - Z * 0.045 + w * 0.5, o - Z * (0.05 + 0.17 * alto / 0.62) + w * 1.5, 0.006, 0.004, 5)


def tejadillo(m, x, hy, z, sale, alto):
    """Tejado bajo sobre la planta baja (hisashi), a lo largo de la fachada."""
    m.faldon(lambda u, v: (x + sale * (1 - v), u * hy, z + alto * v + 0.06 * np.abs(u) ** 4), lambda v: hy + 0 * v, grueso=0.10, vuelo=0.95, cabio=0.4)
    for e in (-1, 1):
        q = np.stack([np.linspace(x + sale, x, 4), np.full(4, e * hy), np.linspace(z, z + alto, 4) + 0.06], 1)
        m.barrido("Viga", q - Z * 0.10, 0.05, 0.22)
        m.lomo(q + (0, -e * 0.07, -0.02), 0, r=0.065)
    m.lomo([(x + 0.08, -hy, z + alto), (x + 0.08, hy, z + alto)], 2, 0.26, 0.07)
    n = max(2, int(hy * 2 / 2.7))
    for i in range(n + 1):                                     # mensulas
        y = -hy * 0.94 + 2 * hy * 0.94 * i / n
        m.palo("Viga", (x, y, z - 0.22), (x + sale * 0.80, y, z - 0.22), 0.11, 0.14)
        m.palo("Viga", (x + 0.05, y, z - 0.62), (x + sale * 0.62, y, z - 0.26), 0.08, 0.09)
    m.caja("Viga", x + sale * 0.72, x + sale * 0.72 + 0.1, -hy * 0.97, hy * 0.97, z - 0.17, z - 0.06)


def barandilla(m, x0, x1, hy, z):
    """Balcon a lo largo de la fachada."""
    n = max(2, int((x1 - x0) / 0.14))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        m.caja("Madera", a + 0.004, b - 0.004, -hy, hy, z - 0.04 + m.rng.normal(0, 0.002), z)
    m.caja("Viga", x1 - 0.12, x1, -hy - 0.05, hy + 0.05, z - 0.18, z - 0.04)
    for zz, g in ((0.85, 0.05), (0.5, 0.03), (0.12, 0.03)):
        m.caja("Viga", x1 - 0.1, x1 - 0.02, -hy - 0.16, hy + 0.16, z + zz - g, z + zz + g)
        for e in (-1, 1):
            m.caja("Viga", x0, x1 + 0.1, e * hy - 0.04, e * hy + 0.04, z + zz - g, z + zz + g)
    n = int(hy * 2 / 0.95)
    for i in range(n + 1):
        y = -hy + 2 * hy * i / n
        m.caja("Viga", x1 - 0.105, x1 - 0.015, y - 0.045, y + 0.045, z - 0.1, z + 0.95)
        m.caja("Viga", x0 - 0.1, x1 + 0.12, y - 0.05, y + 0.05, z - 0.16, z - 0.045)
        if i < n:
            k = np.linspace(y, y + 2 * hy / n, 7)[1:-1]
            m.piezas("Viga", np.stack([np.full(5, x1 - 0.06), k, np.full(5, z + 0.31)], 1), np.eye(3), (0.014, 0.02, 0.19), 0.004)


# --- Piedra --------------------------------------------------------------------------------------------------------
def hilada(m, a, b, z0, z1, fondo, largo=0.9, mat="Piedra"):
    """Fila de sillares de a a b (x, y), con la cara de fuera en la linea a-b y hacia la izquierda de a-b el fondo."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = math.dist(a, b)
    n = max(1, int(round(L / largo)))
    c = np.concatenate([[0], np.cumsum(m.rng.uniform(0.75, 1.25, n))])
    c = L * c / c[-1]
    d = (b - a) / L
    izq = np.array((-d[1], d[0]))
    j = m.rng.normal(0, 0.006, n)
    P = a + d * ((c[1:] + c[:-1]) / 2)[:, None] + izq * (fondo / 2 + j)[:, None]
    C = np.column_stack([P, (z0 + z1) / 2 + m.rng.normal(0, 0.003, n)])
    E = np.array([(d[0], d[1], 0), (izq[0], izq[1], 0), (0, 0, 1)])
    m.piezas(mat, C, E, np.column_stack([np.diff(c) / 2 - 0.004, np.full(n, fondo / 2), np.full(n, (z1 - z0) / 2)]), 0.022)


def basamento(m, hx, hy, z0, z1, suelo=True, talud=0.04, borde=0.45, alto=0.2, cx=0.0, cy=0.0):
    """Base de piedra: muro de mamposteria algo inclinado, remate de sillares y suelo de losas."""
    zt = z1 - alto
    ab = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    t = talud * (zt - z0)
    for i in range(4):
        (p, q), (r, s) = ab[i], ab[(i + 1) % 4]
        fu = np.array((p + r, q + s, 0)) / 2
        m.cara("PiedraMuro", [(cx + p * (hx + t), cy + q * (hy + t), z0), (cx + r * (hx + t), cy + s * (hy + t), z0), (cx + r * (hx - 0.03), cy + s * (hy - 0.03), zt), (cx + p * (hx - 0.03), cy + q * (hy - 0.03), zt)], fu)
        a, b = np.array((cx + p * hx, cy + q * hy)), np.array((cx + r * hx, cy + s * hy))
        d = (b - a) / math.dist(a, b)
        hilada(m, a, b - d * borde, zt, z1, borde)
    if suelo:
        x, y = hx - borde, hy - borde
        nx, ny = max(1, int(x * 2 / 1.1)), max(1, int(y * 2 / 0.8))
        I, J = (q.ravel() for q in np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij"))
        C = np.column_stack([cx - x + (I + 0.5) * 2 * x / nx, cy - y + (J + 0.5) * 2 * y / ny, np.full(len(I), z1 - 0.06) + m.rng.normal(0, 0.003, len(I))])
        m.piezas("Piedra", C, np.eye(3), (x / nx - 0.004, y / ny - 0.004, 0.055), 0.015)


def zocalo(m, hx, hy, alto=0.32, mas=0.35):
    basamento(m, hx + mas, hy + mas, -3.0, alto - 0.12, False, 0.03, mas + 0.1, 0.22)
    basamento(m, hx + mas * 0.5, hy + mas * 0.5, alto - 0.14, alto, False, 0, mas * 0.5 + 0.1, 0.13)


def peldanos(m, dx, dy, cx, cy, ancho, n, huella, alto, z0):
    """n peldanos de sillares que suben hacia el edificio. (dx, dy) = hacia donde bajan; (cx, cy) = borde de arriba."""
    l = np.array((-dy, dx), float)
    for i in range(n):
        a = np.array((cx, cy), float) + np.array((dx, dy)) * huella * (n - i)
        hilada(m, a - l * ancho / 2, a + l * ancho / 2, z0 + alto * i - 0.25, z0 + alto * (i + 1), huella + 0.15, 1.3)


def losa_entrada(m, x, y, z=0.0, ancho=1.5):
    m.rocas("Piedra", [(x, y, z - 0.18)], np.eye(3), (0.34, ancho / 2, 0.30), 7, 0.05)


# --- Edificios -----------------------------------------------------------------------------------------------------
def machiya(ancho, fondo, bajo, alto, madera, balcon=False, pend=0.56, semilla=1, abierta=None):
    """Casa de calle. bajo y alto = vanos de la fachada en cada piso, de izquierda a derecha (alto vacio = un solo piso).
    abierta = una de ABIERTAS: los vanos "abierto" dan a una habitacion en la que se entra."""
    m = Modelo(semilla)
    if abierta:
        m.noren = (abierta["noren"], abierta["letras"])
    hx, hy = fondo / 2, ancho / 2
    zocalo(m, hx, hy)
    z = 0.32
    sala = planta(m, hx, hy, z, z + 2.75, bajo, ["muro", "ventana", "muro"], "muro", madera)
    if sala:
        from pagoda_objetos import surtido
        surtido(m, abierta["tipo"], sala, z + 0.10)
    for i, t in enumerate(bajo):
        if t in ("puerta", "abierto"):
            losa_entrada(m, hx + 0.55, -hy + ancho * (i + 0.5) / len(bajo), 0.10)
    z += 2.75
    if alto:
        tejadillo(m, hx, hy + 0.35, z - 0.12, 1.35, 0.62)
        for i, t in enumerate(bajo):
            if t == "puerta":
                for e in (0, 1):
                    farolillo(m, hx + 1.0, -hy + ancho * (i + e) / len(bajo), z - 0.22)
        if sala and abierta.get("cartel"):
            ab = [i for i, t in enumerate(bajo) if t == "abierto"]
            a, b = (-hy + ancho * q / len(bajo) for q in (ab[0], ab[-1] + 1))
            letra, farol = abierta["cartel"][0], abierta["farol"]
            for y in (a, b):                                      # dos faroles grandes a los lados y otro, mas pequeno, en medio
                farolillo(m, hx + 0.98, y, z - 0.22, 0.27, 0.74, letra, farol)
            farolillo(m, hx + 0.98, (a + b) / 2, z - 0.22, 0.17, 0.42, letra, farol)
            cx, cz = (1.08, 0.37) if balcon else (0.62, 0.64)     # con balcon, mas bajo y hacia la calle: si no, lo tapa
            cartel(m, (hx + cx, (a + b) / 2, z + cz), abierta["cartel"], 0.58, uno((1, 0, 0)))
            for y in (a + 0.5, b - 0.5):
                m.palo("Viga", (hx + cx - 0.52, y, z + cz + 0.16), (hx + cx - 0.02, y, z + cz + 0.06), 0.05, 0.05)
                m.caja("Viga", hx + cx - 0.04, hx + cx + 0.03, y - 0.035, y + 0.035, z + cz - 0.52 + (0.14 if balcon else 0), z + cz - 0.28)
            y = b + 0.55 if b < -a else a - 0.55                  # y uno que cuelga, para quien viene por la calle
            cartel(m, (hx + 0.62, y, z - 0.80), abierta["cartel"][:2], 0.34, (0, 1, 0), "RotuloClaro", False, 0.03, True)
            for q in (-0.12, 0.12):
                m.tubo("Cuerda", (hx + 0.62 + q, y, z - 0.45), (hx + 0.62 + q, y, z - 0.2), 0.006, 0.006, 5, False)
            if abierta["tipo"] == "sake":                         # bola de cedro de las bodegas
                m.rocas("Hoja", [(hx + 0.95, (a * 3 + b) / 4, z - 0.50)], np.eye(3), (0.24, 0.24, 0.24), 2, 0.05)
                m.tubo("Cuerda", (hx + 0.95, (a * 3 + b) / 4, z - 0.3), (hx + 0.95, (a * 3 + b) / 4, z - 0.2), 0.01, 0.01, 6, False)
        z += 0.12
        planta(m, hx - 0.25, hy, z, z + 2.5, alto, ["ventana", "muro"], "muro", madera)
        if balcon:
            barandilla(m, hx - 0.25, hx + 0.75, hy - 0.1, z + 0.75)
        z += 2.5
    else:
        farolillo(m, hx + 0.8, -hy * 0.35, z - 0.1)
    v = 1.15
    m.dos_aguas(z - v * pend * 0.6, hx + v, hy + 0.75, (hx + v) * pend, hx - (0.25 if alto else 0), hy, "Enlucido")
    return m


def posada():
    """Posada de tres pisos con balcones: el edificio grande de las calles del centro."""
    m = Modelo(11)
    hx, hy = 6.0, 8.5
    zocalo(m, hx, hy, 0.5, 0.5)
    z = 0.5
    planta(m, hx, hy, z, z + 3.1, ["celosia", "celosia", "shoji", "puerta", "puerta", "shoji", "celosia", "celosia"], ["muro", "ventana"], "muro", "MaderaRoja")
    losa_entrada(m, hx + 0.75, 0, 0.14, 4.0)
    z += 3.1
    m.cuatro_aguas(z - 0.15, hx + 1.7, hy + 1.7, hx - 0.6, hy - 0.6, 1.0, 0.25, vuelo=0.7)
    for y in (-6.4, -2.1, 2.1, 6.4):
        farolillo(m, hx + 1.25, y, z - 0.3, 0.3, 0.75)
    z += 0.45
    for k, q in enumerate((0.5, 1.1)):
        planta(m, hx - q, hy - q, z, z + 2.8, ["shoji"] * 7, ["ventana", "shoji"], "ventana", "MaderaRoja")
        barandilla(m, hx - q, hx - q + 1.15, hy - q + 0.2, z + 0.5)
        z += 2.8
        if k == 0:
            m.cuatro_aguas(z - 0.15, hx + 1.1, hy + 1.1, hx - 1.2, hy - 1.2, 0.95, 0.25, vuelo=0.7)
            z += 0.4
    m.cuatro_aguas(z - 0.2, hx + 0.6, hy + 0.6, 3.2, 5.0, 1.5, 0.4)
    m.dos_aguas(z + 1.2, 3.7, 5.6, 2.2, 3.0, 4.8, "Enlucido", 0.1)
    return m


def almacen():
    """Kura: almacen de muros blancos gruesos, con tablas oscuras abajo."""
    m = Modelo(12)
    hx, hy = 3.0, 3.6
    zocalo(m, hx, hy, 0.5)
    m.caja("Enlucido", -hx, hx, -hy, hy, 0.5, 5.4, 0.03)
    for eje, s, medio in (("x", hx, hy), ("x", -hx, hy), ("y", hy, hx), ("y", -hy, hx)):
        panel(m, "tablas", eje, s, -medio, medio, 0.5, 1.7, "Viga")
    m.caja("Enlucido", -hx - 0.07, hx + 0.07, -hy - 0.07, hy + 0.07, 4.55, 4.75, 0.02)
    m.caja("Viga", hx, hx + 0.14, -0.95, 0.95, 0.5, 2.9)
    panel(m, "tablas", "x", hx + 0.13, -0.8, 0.8, 0.55, 2.75, "Madera")
    panel(m, "ventana", "x", hx + 0.01, -0.8, 0.8, 3.5, 4.6, "Madera")
    losa_entrada(m, hx + 0.6, 0, 0.12, 1.8)
    tejadillo(m, hx, 1.5, 3.0, 0.9, 0.4)
    m.dos_aguas(5.1, hx + 0.8, hy + 0.6, 2.4, hx, hy, "Enlucido")
    return m


def mensula(m, x, y, dx, dy, z, mat, e=1.0):
    """Mensula de templo (tokyo): dados y brazos que sacan el alero. (x, y) = cara del muro, (dx, dy) = hacia fuera; z = arriba."""
    d, l = np.array((dx, dy, 0.0)), np.array((-dy, dx, 0.0))
    E = np.stack([d, l, Z])
    p = np.array((x, y, z), float)
    C, H = [], []

    def pon(a, b, c, h):
        C.append(p + (d * a + l * b + Z * c) * e)
        H.append(np.array(h) * e)
    pon(0.05, 0, -1.25, (0.22, 0.22, 0.14))
    for sale, zz in ((0.0, -1.0), (0.75, -0.68), (1.5, -0.36)):
        pon(sale + 0.05, 0, zz, (0.075, 0.62, 0.09))             # brazo a lo largo
        for b in (-0.52, 0, 0.52):
            pon(sale + 0.05, b, zz + 0.17, (0.12, 0.12, 0.07))
        if sale < 1.4:
            pon(sale + 0.45, 0, zz + 0.16, (0.62, 0.085, 0.10))   # brazo hacia fuera
    m.piezas(mat, np.array(C), E, np.array(H), 0.02)


def templo():
    """Pabellon principal del santuario: gran tejado curvo sobre columnas rojas."""
    m = Modelo(13)
    hx, hy = 8.0, 11.5
    R = "Bermellon"
    basamento(m, hx + 3, hy + 3, -3.0, 0.9, False, 0.05, 0.6)
    basamento(m, hx + 2.6, hy + 2.6, 0.9, 1.1)
    peldanos(m, 1, 0, hx + 3, 0, 6.4, 6, 0.38, 0.18, 0.0)
    z = 1.1
    planta(m, hx - 2, hy - 2, z, z + 5.0, ["celosia", "shoji", "puerta", "puerta", "puerta", "shoji", "celosia"], ["ventana", "muro"], "muro", "MaderaRoja", 0.14, R)
    for x in np.linspace(-hx, hx, 5):
        for y in np.linspace(-hy, hy, 8):
            if abs(x) > hx - 0.1 or abs(y) > hy - 0.1:
                m.rocas("Piedra", [(x, y, z + 0.05)], np.eye(3), (0.44, 0.44, 0.2), 3.0, 0.04)
                m.torno(R, (x, y, z + 0.2), [(0.24, 0), (0.255, 0.8), (0.25, 2.6), (0.225, 4.8)], 24)
                m.tubo("Metal", (x, y, z + 0.2), (x, y, z + 0.38), 0.27, 0.27, 24)
                for dx, dy in ((np.sign(x) * (abs(x) > hx - 0.1), 0), (0, np.sign(y) * (abs(y) > hy - 0.1))):
                    if dx or dy:
                        mensula(m, x, y, dx, dy, z + 5.35, R, 0.75)
    for s in (-1, 1):
        for a, b, g in ((3.35, 3.65, 0.12), (4.3, 4.65, 0.16)):
            m.caja(R, s * hx - g, s * hx + g, -hy - 0.5, hy + 0.5, z + a, z + b)
            m.caja(R, -hx - 0.5, hx + 0.5, s * hy - g, s * hy + g, z + a, z + b)
    for y in (-6.6, -3.3, 3.3, 6.6):
        farolillo(m, hx + 0.1, y, z + 3.35, 0.42, 1.1)
    G = dict(ancho=0.36, paso=0.32, viga=R, puntas="Oro")
    m.cuatro_aguas(z + 4.7, hx + 3.2, hy + 3.2, 5.0, 8.4, 3.4, 1.0, **G)
    m.dos_aguas(z + 7.7, 5.4, 9.0, 4.2, 4.6, 8.0, "Enlucido", 0.25, **G)
    cuerda(m, (hx + 0.35, -1.9, z + 3.3), (hx + 0.35, 1.9, z + 3.3), 0.16, 0.35)
    return m


def cuerda(m, a, b, r, cae):
    """Cuerda sagrada de paja (shimenawa), con sus papeles en zigzag."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n, c11 = 60, 11
    t = np.linspace(0, 1, n)
    eje = a + (b - a) * t[:, None] - Z * (cae * 4 * t * (1 - t))[:, None]
    g = r * (0.55 + 0.45 * np.sin(np.pi * t))
    d = uno(np.gradient(eje, axis=0))
    u = uno(np.cross(d, Z))
    w = np.cross(u, d)
    q = np.linspace(0, 2 * math.pi, c11)
    T = [(i * c11 + j, i * c11 + j + 1, (i + 1) * c11 + j + 1) for i in range(n - 1) for j in range(c11 - 1)]
    T += [(i * c11 + j, (i + 1) * c11 + j + 1, (i + 1) * c11 + j) for i in range(n - 1) for j in range(c11 - 1)]
    uv = np.stack(np.broadcast_arrays(q[None] * r, t[:, None] * np.linalg.norm(b - a)), -1)
    for k in range(3):
        f = t * np.linalg.norm(b - a) / (r * 5) * 2 * math.pi + k * 2 * math.pi / 3
        c = eje + (u * np.cos(f)[:, None] + w * np.sin(f)[:, None]) * (g * 0.5)[:, None]
        P = c[:, None] + (u[:, None] * np.cos(q)[None, :, None] + w[:, None] * np.sin(q)[None, :, None]) * (g * 0.62)[:, None, None]
        m.mete("Paja", P.reshape(-1, 3), uv.reshape(-1, 2), T, (P - c[:, None]).reshape(-1, 3))
    l, fu = uno(b - a), uno(np.cross(b - a, Z))
    for s in (0.2, 0.4, 0.6, 0.8):
        p, h = eje[int(s * (n - 1))] - Z * r * 0.9, r * 1.5
        for i in range(4):
            o = p + l * h * 0.5 * (i % 2 - 0.5) - Z * h * 0.8 * i
            P = np.array([[o - l * h / 2, o + l * h / 2], [o - l * h / 2 - Z * h + fu * 0.03, o + l * h / 2 - Z * h + fu * 0.03]])
            m.tela("TelaClara", P, np.array([[(0, 0), (h, 0)], [(0, h), (h, h)]]), fu)


def giboshi(m, p, r):
    """Remate de bronce en forma de cebolla, para los postes."""
    m.torno("Metal", p, [(r * 1.1, 0), (r * 1.1, r * 0.5), (r * 0.8, r * 0.6), (r * 0.72, r * 1.0), (r * 1.0, r * 1.15), (r * 1.15, r * 1.7), (r * 1.1, r * 2.2),
                         (r * 0.75, r * 2.8), (r * 0.3, r * 3.2), (0, r * 3.6)], 18)


def pagoda():
    """Pagoda de cinco pisos con aguja dorada: unos 50 m, lo mas alto del pueblo."""
    m = Modelo(14)
    basamento(m, 11.5, 11.5, -4.0, 1.2, True, 0.05, 0.6, 0.25)
    basamento(m, 10.0, 10.0, 1.2, 2.4, True, 0.0, 0.6, 0.25)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):            # peldanos en los cuatro lados
        for h, b in ((11.5, 0.0), (10.0, 1.2)):
            peldanos(m, dx, dy, dx * h, dy * h, 4.8, 7, 0.2, 1.2 / 7, b)
    z, h, alto = 2.4, 6.6, 5.2
    R = "Bermellon"
    for p in range(5):
        vano = ["celosia", "shoji", "puerta", "shoji", "celosia"] if p < 3 else ["celosia", "puerta", "celosia"]
        planta(m, h, h, z, z + alto - 1.0, vano, ["ventana", "shoji", "ventana"], "ventana", R, 0.17, R)
        m.caja("Enlucido", -h + 0.02, h - 0.02, -h + 0.02, h - 0.02, z + alto - 1.02, z + alto + 0.2)
        n = 5 if p < 3 else 4
        for s in (-1, 1):                                        # mensulas bajo el alero
            for k in range(n):
                q = -h + 2 * h * k / (n - 1)
                mensula(m, s * h, q, s, 0, z + alto + 0.2, R, 1.05)
                mensula(m, q, s * h, 0, s, z + alto + 0.2, R, 1.05)
            for a, b, g in ((h + 1.6, 0.02, 0.1), (h + 0.83, -0.28, 0.08)):
                m.caja(R, s * a - g, s * a + g, -a - 0.4, a + 0.4, z + alto + b - 0.1, z + alto + b + 0.1)
                m.caja(R, -a - 0.4, a + 0.4, s * a - g, s * a + g, z + alto + b - 0.1, z + alto + b + 0.1)
        if p:
            o = h + 0.95
            for s in (-1, 1):
                for zz in (0.12, 0.55, 1.05):
                    m.caja(R, s * o - 0.055, s * o + 0.055, -o - 0.3, o + 0.3, z + zz, z + zz + 0.11)
                    m.caja(R, -o - 0.3, o + 0.3, s * o - 0.055, s * o + 0.055, z + zz, z + zz + 0.11)
                for k in range(9):
                    q = -o + 2 * o * k / 8
                    m.caja(R, s * o - 0.07, s * o + 0.07, q - 0.07, q + 0.07, z, z + 1.2)
                    m.caja(R, q - 0.07, q + 0.07, s * o - 0.07, s * o + 0.07, z, z + 1.2)
                    if k in (0, 8):
                        giboshi(m, (s * o, q, z + 1.2), 0.09)
            n = int(2 * (o + 0.1) / 0.24)
            a = -o - 0.1 + (np.arange(n) + 0.5) * 2 * (o + 0.1) / n
            m.piezas("Madera", np.column_stack([a, 0 * a, 0 * a + z - 0.04]), np.eye(3), ((o + 0.1) / n - 0.004, o + 0.1, 0.04))
        sig = h - 0.75
        ar = 0.35 if p == 4 else sig + 0.6
        m.cuatro_aguas(z + alto - 0.25, h + 4.0, h + 4.0, ar, ar, 4.6 if p == 4 else 2.2, 1.05, viga=R, puntas="Oro", ancho=0.36, paso=0.33, cabio=0.42, vuelo=0.62)
        for sx in (-1, 1):
            for sy in (-1, 1):                                   # campanas de bronce en las esquinas
                x, y, zc = sx * (h + 4.0), sy * (h + 4.0), z + alto + 0.45
                m.tubo("Metal", (x, y, zc), (x, y, zc - 0.5), 0.012, 0.012, 6, False)
                m.torno("Metal", (x, y, zc - 1.0), [(0.15, 0), (0.17, 0.0), (0.155, 0.08), (0.135, 0.3), (0.09, 0.45), (0, 0.5)], 16)
        z += alto + (4.2 if p == 4 else 1.95)
        h, alto = sig, alto - 0.3
    m.caja("Oro", -0.8, 0.8, -0.8, 0.8, z - 0.5, z + 0.4, 0.05)   # aguja (sorin)
    m.torno("Oro", (0, 0, z + 0.4), [(0.75, 0), (0.7, 0.3), (0.5, 0.55), (0.2, 0.7)], 24)
    m.tubo("Oro", (0, 0, z), (0, 0, z + 11.5), 0.16, 0.07, 12)
    for k in range(9):
        r, zz = 0.95 - 0.06 * k, z + 1.6 + 0.78 * k
        m.torno("Oro", (0, 0, zz), [(r - 0.14, 0), (r, 0.02), (r + 0.02, 0.08), (r, 0.14), (r - 0.14, 0.15), (r - 0.14, 0)], 28)
        for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            m.palo("Oro", (0, 0, zz + 0.08), (c * (r - 0.1), s * (r - 0.1), zz + 0.08), 0.07, 0.05)
    m.torno("Oro", (0, 0, z + 9.5), [(0.1, 0), (0.28, 0.12), (0.4, 0.38), (0.42, 0.6), (0.3, 0.9), (0.12, 1.2), (0.02, 1.6)], 20)
    return m


def torii(alto=8.5):
    """Puerta de santuario; se cruza a lo largo de X."""
    m = Modelo(15)
    w, k = alto * 0.42, alto / 8.5
    R = "Bermellon"
    for s in (-1, 1):
        m.torno("Piedra", (0, s * w, -2.0), [(0.66 * k, 0), (0.66 * k, 2.0 + 0.25 * k), (0.62 * k, 2.0 + 0.32 * k), (0.54 * k, 2.0 + 0.50 * k), (0, 2.0 + 0.55 * k)], 28)
        a, b = np.array((0, s * w, 0.45 * k)), np.array((0, s * w * 0.93, alto * 0.93))
        m.tubo(R, a, b, 0.40 * k, 0.335 * k, 32, False)
        m.tubo("Viga", a, a + (b - a) * 0.10, 0.425 * k, 0.42 * k, 32)
        m.tubo("Viga", b - (b - a) * 0.035, b, 0.44 * k, 0.46 * k, 32)
    L = w * 1.62
    y = np.linspace(-1, 1, 41)
    for z, hx, g, mat, cur in ((alto * 0.90, 0.34, 0.62, R, 0.45), (alto * 0.965 + 0.02, 0.50, 0.26, "Viga", 0.55)):
        m.barrido(mat, np.stack([0 * y, y * L, z + g * k / 2 + cur * k * y ** 4], 1), 2 * hx * k, g * k, canto=0.03 * k)
    m.barrido("Teja", np.stack([0 * y, y * L * 1.01, alto * 0.965 + 0.02 + 0.29 * k + 0.55 * k * y ** 4], 1), 1.16 * k, 0.07 * k)
    m.caja(R, -0.2 * k, 0.2 * k, -w * 1.22, w * 1.22, alto * 0.70, alto * 0.70 + 0.55 * k, 0.025 * k)
    for s in (-1, 1):
        for e in (-1, 1):                                        # cunas
            c = s * w * 0.955 + e * 0.46 * k
            m.caja(R, -0.14 * k, 0.14 * k, c - 0.09 * k, c + 0.09 * k, alto * 0.70 + 0.5 * k, alto * 0.70 + 0.72 * k)
    m.caja(R, -0.16 * k, 0.16 * k, -0.45 * k, 0.45 * k, alto * 0.75, alto * 0.91)
    for s in (-1, 1):
        m.caja("Oro", *sorted((s * 0.16 * k, s * 0.23 * k)), -0.40 * k, 0.40 * k, alto * 0.772, alto * 0.888)
        m.caja("Viga", *sorted((s * 0.2 * k, s * 0.245 * k)), -0.32 * k, 0.32 * k, alto * 0.785, alto * 0.875)
    cuerda(m, (0.0, -w * 0.9, alto * 0.685), (0.0, w * 0.9, alto * 0.685), 0.17 * k, 0.55 * k)
    return m


def farol_piedra():
    m = Modelo(16)
    P = "Piedra"
    m.rocas(P, [(0, 0, -0.25)], np.eye(3), (0.50, 0.50, 0.42), 4, 0.06)
    m.torno(P, (0, 0, 0.1), [(0.40, 0), (0.40, 0.08), (0.30, 0.15), (0.2, 0.2)], 6, liso=False)
    m.torno(P, (0, 0, 0.28), [(0.17, 0), (0.175, 0.05), (0.145, 0.1), (0.14, 0.38), (0.165, 0.42), (0.165, 0.48), (0.14, 0.52), (0.135, 0.8), (0.17, 0.87)], 24)
    m.torno(P, (0, 0, 1.12), [(0.18, 0), (0.30, 0.08), (0.42, 0.14), (0.42, 0.21), (0.0, 0.215)], 6, liso=False)
    m.caja("Papel", -0.17, 0.17, -0.17, 0.17, 1.32, 1.72)
    for a in (-0.2, 0.2):
        for b in (-0.2, 0.2):
            m.caja(P, a - 0.055, a + 0.055, b - 0.055, b + 0.055, 1.3, 1.74)
    for z in (1.33, 1.69):
        for s in (-1, 1):
            m.caja(P, s * 0.2 - 0.04, s * 0.2 + 0.04, -0.2, 0.2, z - 0.035, z + 0.035)
            m.caja(P, -0.2, 0.2, s * 0.2 - 0.04, s * 0.2 + 0.04, z - 0.035, z + 0.035)
    m.torno(P, (0, 0, 1.72), [(0.0, 0.0), (0.52, 0), (0.62, 0.05), (0.63, 0.11), (0.48, 0.15), (0.33, 0.22), (0.2, 0.33), (0.13, 0.42)], 6, liso=False)
    m.torno(P, (0, 0, 2.1), [(0.12, 0), (0.15, 0.03), (0.09, 0.06), (0.135, 0.11), (0.13, 0.17), (0.06, 0.24), (0, 0.30)], 18)
    return m


def farola():
    """Farola de madera con caja de papel, como las de las calles antiguas."""
    m = Modelo(17)
    m.rocas("Piedra", [(0, 0, -0.25)], np.eye(3), (0.26, 0.26, 0.5), 8, 0.05)
    m.caja("Viga", -0.08, 0.08, -0.08, 0.08, 0.1, 3.5)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        m.palo("Viga", (dx * 0.06, dy * 0.06, 3.15), (dx * 0.22, dy * 0.22, 3.45), 0.05, 0.05, (dy, dx, 0))
    m.caja("Viga", -0.26, 0.26, -0.26, 0.26, 3.46, 3.54)
    m.caja("Papel", -0.2, 0.2, -0.2, 0.2, 3.54, 4.15)
    for a in (-0.21, 0.21):
        for b in (-0.21, 0.21):
            m.caja("Viga", a - 0.025, a + 0.025, b - 0.025, b + 0.025, 3.5, 4.2)
        for z in (3.75, 3.95):
            m.caja("Viga", a - 0.008, a + 0.008, -0.2, 0.2, z - 0.008, z + 0.008)
            m.caja("Viga", -0.2, 0.2, a - 0.008, a + 0.008, z - 0.008, z + 0.008)
        m.caja("Viga", a - 0.008, a + 0.008, -0.01, 0.01, 3.54, 4.15)
        m.caja("Viga", -0.01, 0.01, a - 0.008, a + 0.008, 3.54, 4.15)
    m.torno("Viga", (0, 0, 4.16), [(0, 0), (0.56, 0), (0.58, 0.03), (0.34, 0.16), (0.1, 0.34), (0.06, 0.36), (0.06, 0.42), (0, 0.44)], 4, liso=False)
    return m


def puesto(franja):
    """Puesto de mercado: mostrador, cajas y toldo a rayas."""
    m = Modelo(18)
    for x, h in ((-1.1, 2.75), (1.1, 2.25)):
        for y in (-1.7, 1.7):
            m.tubo("Bambu", (x, y, -0.4), (x, y, h), 0.045, 0.04, 12)
        m.tubo("Bambu", (x, -1.95, h - 0.04), (x, 1.95, h - 0.04), 0.035, 0.035, 12)
    for y in (-1.7, 0, 1.7):
        m.tubo("Bambu", (-1.3, y, 2.80), (1.5, y, 2.16), 0.028, 0.028, 10)
    n = 9
    for i in range(n):                                         # toldo: cae hacia la calle y acaba en un faldon con ondas
        y = np.linspace(-1.95 + 3.9 * i / n, -1.95 + 3.9 * (i + 1) / n, 6)[None]
        t = np.linspace(0, 1, 12)[:, None]
        q, f = np.minimum(t / 0.82, 1), np.maximum(t - 0.82, 0) / 0.18
        x = -1.35 + 2.9 * q + 0.02 * np.sin(y * 7) * f
        z = 2.88 - 0.65 * q - f * (0.24 + 0.04 * np.abs(np.sin(y * 8))) - 0.03 * np.sin(np.pi * q) * (1 - np.cos(y / 0.85 * np.pi))
        m.tela(franja if i % 2 else "TelaClara", np.stack(np.broadcast_arrays(x, y, z), -1), np.stack(np.broadcast_arrays(y, t * 3.2), -1), uno((0.5, 0, 1)), 0.5)
    for k in range(4):
        m.caja("Madera", 0.42 + 0.165 * k, 0.58 + 0.165 * k, -1.62, 1.62, 0.85, 0.89)
    for s in (-1.5, -0.5, 0.5, 1.5):
        m.caja("Viga", 0.48, 0.56, s - 0.04, s + 0.04, -0.3, 0.85)
        m.caja("Viga", 0.94, 1.02, s - 0.04, s + 0.04, -0.3, 0.85)
    panel(m, "tablas", "x", 0.97, -1.5, 1.5, -0.3, 0.80, "MaderaRoja")
    for i, y in enumerate((-1.2, -0.42, 0.36, 1.14)):          # cajas con fruta
        for a in (0.5, 1.0):
            m.caja("Madera", a - 0.012, a + 0.012, y - 0.3, y + 0.3, 0.89, 1.05)
        for b in (-0.3, 0.3):
            m.caja("Madera", 0.5, 1.0, y + b - 0.012, y + b + 0.012, 0.89, 1.05)
        C = np.array([(0.57 + 0.12 * a, y - 0.24 + 0.12 * b, 1.02) for a in range(4) for b in range(5)]) + m.rng.normal(0, 0.01, (20, 3))
        m.rocas(("Caqui", "Manzana", "Col", "Caqui")[i], C, np.eye(3), (0.06, 0.06, 0.054), 2.0, 0.03)
    for x0, y0, g, h in ((-0.95, -1.5, 0.7, 0.6), (-0.95, 0.5, 0.8, 0.45)):
        for a in range(4):
            z0, z1 = -0.1 + h / 4 * a, -0.1 + h / 4 * (a + 1) - 0.015
            for s in (0, g):
                m.caja("Madera", x0 + s - 0.012, x0 + s + 0.012, y0, y0 + g, z0, z1)
                m.caja("Madera", x0, x0 + g, y0 + s - 0.012, y0 + s + 0.012, z0, z1)
        m.caja("Paja", x0 + 0.02, x0 + g - 0.02, y0 + 0.02, y0 + g - 0.02, -0.1, h - 0.18, 0.04)
    farolillo(m, 1.35, -1.75, 1.98)
    farolillo(m, 1.35, 1.75, 1.98)
    return m


def farol_calle():
    """Palo con travesano y dos farolillos rojos."""
    m = Modelo(19)
    m.rocas("Piedra", [(0, 0, -0.1)], np.eye(3), (0.2, 0.2, 0.22), 3, 0.08)
    m.caja("Viga", -0.07, 0.07, -0.07, 0.07, -0.8, 3.3)
    m.torno("Viga", (0, 0, 3.3), [(0, 0), (0.13, 0), (0.13, 0.03), (0, 0.11)], 4, liso=False)
    m.caja("Viga", -0.045, 0.045, -0.78, 0.78, 3.0, 3.1)
    for s in (-1, 1):
        m.palo("Viga", (0, s * 0.05, 2.65), (0, s * 0.42, 3.0), 0.05, 0.05, (1, 0, 0))
        farolillo(m, 0, s * 0.6, 3.02, 0.22, 0.58)
    return m


def puente(luz=21.0, ancho=5.0, flecha=1.5, semilla=20):
    """Puente rojo en arco, a lo largo de X, tabla a tabla. El suelo (Z = 0) es el de las dos puntas."""
    m = Modelo(semilla)
    h, R = ancho / 2, "Bermellon"
    zf = lambda x: flecha * (1 - (2 * np.asarray(x) / luz) ** 2)  # noqa: E731
    punto = lambda x, y, dz: np.stack(np.broadcast_arrays(x, y, zf(x) + dz), -1)  # noqa: E731
    # Tablones gastados, cada uno con su largo y su torcedura
    n = int(luz / 0.23)
    x = np.linspace(-luz / 2, luz / 2, n + 1)
    c, g = (x[1:] + x[:-1]) / 2, np.diff(x) / 2
    d = uno(punto(x[1:], 0, 0) - punto(x[:-1], 0, 0))
    lat = uno(np.stack([m.rng.normal(0, 0.004, n), np.ones(n), m.rng.normal(0, 0.0015, n)], 1))
    d = uno(d - lat * np.einsum("ij,ij->i", d, lat)[:, None])
    C = punto(c, m.rng.normal(0, 0.02, n), -0.035 + m.rng.normal(0, 0.004, n))
    m.piezas("Tablon", C, np.stack([d, lat, np.cross(d, lat)], 1), np.stack([g - 0.006, h - 0.03 + m.rng.normal(0, 0.015, n), np.full(n, 0.035)], 1), 0.014)
    # Vigas en arco debajo, la de fuera pintada; y traveseros que asoman, con la punta forrada de bronce
    xs = np.linspace(-luz / 2, luz / 2, 41)
    for y in (-h * 0.45, 0, h * 0.45):
        m.barrido("Viga", punto(xs, y, -0.40), 0.24, 0.40, canto=0.02)
    for s in (-1, 1):
        m.barrido(R, punto(xs, s * (h - 0.10), -0.34), 0.20, 0.46, canto=0.02)
        m.barrido(R, punto(xs, s * (h - 0.06), 0.045), 0.16, 0.09, canto=0.02)
    for q in np.linspace(-luz / 2 + 1.0, luz / 2 - 1.0, int(luz / 1.5)):
        z = float(zf(q))
        m.caja(R, q - 0.08, q + 0.08, -h - 0.22, h + 0.22, z - 0.60, z - 0.40, 0.015)
        for s in (-1, 1):
            m.caja("Metal", q - 0.09, q + 0.09, *sorted((s * (h + 0.16), s * (h + 0.235))), z - 0.61, z - 0.39)
    # Barandas: pasamanos curvo, dos largueros, balaustres y postes con remate de bronce
    for s in (-1, 1):
        y = s * (h - 0.12)
        m.barrido(R, punto(xs, y, 1.06), 0.15, 0.11, canto=0.035)
        m.barrido(R, punto(xs, y, 0.66), 0.075, 0.10)
        m.barrido(R, punto(xs, y, 0.24), 0.075, 0.10)
        k = 2 * int(round(luz / 2 / 2.3))
        for i, q in enumerate(np.linspace(-luz / 2, luz / 2, k + 1)):
            z, gr = float(zf(q)), 0.135 if i in (0, k) else 0.10
            m.caja(R, q - gr, q + gr, y - gr, y + gr, z - 0.5, z + 1.28, 0.02)
            giboshi(m, (q, y, z + 1.28), gr)
            for zz in (0.12, 1.16):
                m.caja("Metal", q - gr - 0.008, q + gr + 0.008, y - gr - 0.008, y + gr + 0.008, z + zz, z + zz + 0.07, 0.006)
            if i < k:
                for t in (1 / 3, 2 / 3):
                    a = q + luz / k * t
                    m.caja(R, a - 0.035, a + 0.035, y - 0.03, y + 0.03, float(zf(a)) + 0.06, float(zf(a)) + 1.02)
    # Pilares en el agua: troncos con riostras
    for q in (-luz / 4, luz / 4):
        z = float(zf(q))
        ys = (-(h - 0.4), 0.0, h - 0.4) if ancho > 4 else (-(h - 0.4), h - 0.4)
        for y in ys:
            m.tubo("Viga", (q, y * 1.10, -4.5), (q, y, z - 0.80), 0.21, 0.18, 20)
            for s in (-1, 1):
                m.palo("Viga", (q + s * 0.1, y, z - 1.35), (q + s * 0.85, y, float(zf(q + s * 0.85)) - 0.62), 0.12, 0.14)
        m.caja("Viga", q - 0.17, q + 0.17, -h - 0.15, h + 0.15, z - 0.92, z - 0.60, 0.02)
        for zz in (-0.1, -1.1):
            m.caja("Viga", q - 0.06, q + 0.06, -h - 0.05, h + 0.05, zz, zz + 0.2)
        for s in (-1, 1):
            m.palo("Viga", (q + s * 0.09, ys[0] * s, -1.0), (q + s * 0.09, ys[-1] * s, z - 0.95), 0.14, 0.05, (1, 0, 0))
    # Estribos de piedra
    for s in (-1, 1):
        basamento(m, 1.1, h + 0.4, -3.5, 0.04, True, 0.04, 0.4, 0.28, s * (luz / 2 + 1.1))
        for e in (-1, 1):
            k = 5
            C = np.column_stack([s * (luz / 2 + m.rng.uniform(-0.6, 2.2, k)), e * (h + m.rng.uniform(0.55, 1.1, k)), m.rng.uniform(-0.9, -0.35, k)])
            m.rocas("Piedra", C, np.eye(3), m.rng.uniform(0.3, 0.6, (k, 1)) * (1.2, 1.0, 0.8), 2.8, 0.16)
    return m


def escalera(largo, sube, ancho=9.0):
    """Escalinata de piedra: sube hacia +X desde (0, 0, 0), con rellanos y muretes."""
    m = Modelo(21)
    tramos = max(1, round(sube / 4.5))
    rell = 2.6
    corre, alto = (largo - rell * (tramos - 1)) / tramos, sube / tramos
    x, z, h = 0.0, 0.0, ancho / 2
    n = int(math.ceil(alto / 0.17))
    g = corre / n

    def rellano(x0, x1, zz):
        basamento(m, (x1 - x0) / 2, h + 0.6, zz - 2.5, zz, True, 0.0, 0.4, 0.2, (x0 + x1) / 2)
    for t in range(tramos):
        for i in range(n):
            zz = z + (i + 1) * alto / n
            hilada(m, (x + i * g, h), (x + i * g, -h), zz - alto / n - 0.12, zz, g + 0.12, 1.5)
        for s in (-1, 1):
            a, b = np.array((x, s * (h + 0.3), z)), np.array((x + corre, s * (h + 0.3), z + alto))
            for lado in (-1, 1):
                q = np.array((0, lado * 0.27, 0))
                m.cara("PiedraMuro", [a + q - Z * 2.2, b + q - Z * 2.2, b + q + Z * 0.4, a + q + Z * 0.4], (0, lado, 0))
            for p, f in ((a, -1), (b, 1)):
                m.cara("PiedraMuro", [p + (0, -0.27, -2.2), p + (0, 0.27, -2.2), p + (0, 0.27, 0.4), p + (0, -0.27, 0.4)], (f, 0, 0))
            k = int(math.dist(a, b) / 1.2)                       # albardilla
            p = a + (b - a) * np.linspace(0, 1, k + 1)[:, None] + Z * 0.44
            e = uno(b - a) * 0.004
            m.palo("Piedra", p[:-1] + e, p[1:] - e, 0.66, 0.22)
        x, z = x + corre, z + alto
        if t < tramos - 1:
            rellano(x, x + rell + 0.04, z)
            x += rell
    rellano(x, x + 5.0, z + 0.02)
    return m


# Escalinata de la plaza a la colina de la pagoda (la coloca ciudad_pagoda_plano.py): largo y lo que sube
ESCALERA = (68.0, 18.0)


S, C, P, B, V, A = "shoji", "celosia", "puerta", "tablas", "ventana", "abierto"
# Casas de calle: (ancho, fondo, vanos de abajo, vanos de arriba, madera, otros datos)
CASAS = {
    "Machiya1": (7.6, 8.6, [C, P, C, C], [C, S, S, C], "Madera", dict(semilla=1)),
    "Machiya2": (10.4, 9.4, [C, C, P, S, C], [S, S, S, S, S], "MaderaRoja", dict(balcon=True, semilla=2)),
    "Machiya3": (6.4, 8.4, [P, C, C], [C, C, C], "MaderaRoja", dict(semilla=3)),
    "Machiya4": (9.2, 8.8, [S, S, P, C, C], [V, C, C, V], "Madera", dict(semilla=4)),
    "Machiya5": (12.2, 9.8, [C, C, P, P, C, C], [C, S, S, S, S, C], "Madera", dict(balcon=True, semilla=5)),
    "Casita1": (8.6, 6.6, [B, P, S, C], [], "Madera", dict(pend=0.72, semilla=6)),
    "Casita2": (10.6, 7.2, [V, S, P, S, B], [], "MaderaRoja", dict(pend=0.72, semilla=7)),
    "Casita3": (6.8, 6.0, [P, C, B], [], "Madera", dict(pend=0.74, semilla=8)),
}
# Las mismas casas, abiertas: se entra y cada una es una cosa. Ocupan lo mismo, asi que el plano puede cambiar una por otra
ABIERTAS = {
    "Tienda1": dict(casa="Machiya1", bajo=[C, A, A, C], tipo="te", noren="NorenVerde", letras=(None, "茶", None), cartel="御茶処", farol="FarolBlanco"),
    "Tienda2": dict(casa="Machiya2", bajo=[C, A, A, S, C], tipo="telas", noren="NorenAzul", letras=("呉", "桜", "服"), cartel="呉服", farol="FarolBlanco"),
    "Tienda3": dict(casa="Machiya3", bajo=[A, A, C], tipo="sake", noren="NorenOcre", letras=(None, "酒", None), cartel="酒処", farol="FarolRojo"),
    "Tienda4": dict(casa="Machiya4", bajo=[S, A, A, C, C], tipo="ceramica", noren="NorenClaro", letras=("陶", None, "器"), cartel="陶器", farol="FarolBlanco"),
    "Tienda5": dict(casa="Machiya5", bajo=[C, C, A, A, C, C], tipo="comida", noren="NorenRojo", letras=("麺", None, "処"), cartel="御食処", farol="FarolRojo"),
    "Hogar1": dict(casa="Casita1", bajo=[B, A, S, C], tipo="hogar", noren="NorenAzul", letras=(None, "花", None)),
    "Hogar2": dict(casa="Casita2", bajo=[V, S, A, S, B], tipo="hogar", noren="NorenRojo", letras=(None, "福", None)),
}


def casa(nombre):
    d = ABIERTAS.get(nombre)
    ancho, fondo, bajo, alto, madera, mas = CASAS[d["casa"] if d else nombre]
    return machiya(ancho, fondo, d["bajo"] if d else bajo, alto, madera, abierta=d, **mas)


def vanos(nombre):
    """(x de la fachada, [(tipo, y0, y1)]) de la planta baja: para poner cosas delante sin tapar la entrada."""
    d = ABIERTAS.get(nombre)
    ancho, fondo, bajo = CASAS[d["casa"] if d else nombre][:3]
    bajo = d["bajo"] if d else bajo
    w = ancho / len(bajo)
    return fondo / 2, [(t, -ancho / 2 + w * i, -ancho / 2 + w * (i + 1)) for i, t in enumerate(bajo)]


def todos(solo=None):
    modelos = {
        "Posada": posada, "Almacen": almacen, "Templo": templo, "Pagoda5": pagoda,
        "Torii": torii, "ToriiChico": lambda: torii(5.2), "FarolPiedra": farol_piedra, "Farola": farola, "FarolCalle": farol_calle,
        "Puesto1": lambda: puesto("TelaRoja"), "Puesto2": lambda: puesto("Tela"),
        "Puente": puente, "PuenteChico": lambda: puente(19.0, 3.2, 1.1, 22), "Escalera": lambda: escalera(*ESCALERA),
    }
    modelos.update({n: lambda n=n: casa(n) for n in (*CASAS, *ABIERTAS)})
    return {n: f().datos() for n, f in modelos.items() if not solo or n in solo}


def main():
    """Con --guardar deja las formas para pagoda_edificios.py (Unreal no trae numpy) y las medidas para el plano.
    Nombres sueltos (Machiya1 Puente...) calculan solo esos modelos."""
    import pagoda_cerezos
    import pagoda_objetos
    sal = os.path.join(RAIZ, "Saved", "Historia", "pagoda")
    solo = [a for a in sys.argv[1:] if not a.startswith("--")]
    with open(os.path.join(RAIZ, "SourceAssets", "Pagoda", "medidas_plano.json")) as f:
        medidas = json.load(f)
    indice, pos = {}, 0
    os.makedirs(sal, exist_ok=True)
    bruto = open(os.path.join(sal, "formas.bin"), "wb") if "--guardar" in sys.argv else None
    nodos = {}
    for n, partes in dict(todos(solo), **pagoda_objetos.todos(solo), **{k: v for k, v in pagoda_cerezos.todos().items() if not solo or k in solo}).items():
        if "nodos" in partes:                                    # cerezos: sitios de las ramitas
            nodos[n] = partes.pop("nodos")
        v = np.vstack([p[0] for p in partes.values()])
        medidas.setdefault(n, dict(min=v.min(0).round(3).tolist(), max=v.max(0).round(3).tolist()))
        print("%-12s %8d tri  %s .. %s  %s" % (n, sum(len(p[2]) for p in partes.values()), v.min(0).round(1), v.max(0).round(1), list(partes)))
        indice[n] = {}
        for mat, p in partes.items():
            if len(p) == 4:                                      # cerezos y petalos: sin datos de pieza
                p = (*p, np.full((len(p[0]), 2), 0.5))
            if len(p) == 5:
                p = (*p, np.stack([p[0][:, 2], 0 * p[0][:, 2]], 1))
            q = []
            for a, tipo in zip(p, "ffifff"):                      # vertices, uv, triangulos, normales, uv1, uv2
                b = np.asarray(a).astype("<f4" if tipo == "f" else "<i4").tobytes()
                q.append([pos, len(b)])
                pos += len(b)
                if bruto:
                    bruto.write(b)
            indice[n][mat] = q
    if bruto:
        bruto.close()
        for nombre, d in (("medidas.json", medidas), ("formas.json", indice), ("ramitas.json", nodos)):
            with open(os.path.join(sal, nombre), "w") as f:
                json.dump(d, f, separators=(",", ":"))
        print("Guardado: %.0f MB" % (pos / 1e6))


if __name__ == "__main__":
    main()
