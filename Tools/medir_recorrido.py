"""Mide la velocidad del juego en un recorrido fijo por todos los biomas (antes y despues de un cambio, iguales).

Tools/recorrido.json guarda los puntos (no se cambian, para poder comparar). Con --crear se calculan de nuevo: uno por
bioma, lejos de los pueblos, mas la pagoda, la orilla del lago, un limite entre biomas y un vuelo rapido.
En cada punto el juego espera a cargar, saca una foto y avanza (C++ UPruebaRecorrido). Resultado en
Saved/Medidas/<nombre>/: fotos, fotogramas.csv, resumen.json y resumen.md.

Uso: python Tools/medir_recorrido.py <nombre> [--espera 20] [--medida 20] [--solo pinar,sabana] [--extra "-dpcvars=r.X=0"]
     python Tools/medir_recorrido.py --comparar <antes> <despues>
     python Tools/medir_recorrido.py --crear
"""

import argparse
import csv
import json
import os
import subprocess
import sys
import threading
import time

import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PUNTOS = os.path.join(RAIZ, "Tools", "recorrido.json")
MEDIDAS = os.path.join(RAIZ, "Saved", "Medidas")
ESQUINA = (-2500000.0, -1900000.0)


def crear():
    import cv2
    sys.path.insert(0, os.path.join(RAIZ, "Tools"))
    import mapa_naturaleza as MN
    sal, h, m_px = MN.calcular()
    alt = MN.alturas()
    e_m = MN.PR.ESPACIADO_M
    gy, gx = np.gradient(h, m_px)
    llano = np.hypot(gx, gy) < 0.25

    def punto(nombre, x, y, giro, cabeceo=-6.0, vel=600.0, aire=False, z=None):
        s = float(alt[int(y / e_m), int(x / e_m)])
        return dict(nombre=nombre, x=round(ESQUINA[0] + x * 100), y=round(ESQUINA[1] + y * 100),
                    z=round((s if z is None else z) * 100 + 200), giro=giro, cabeceo=cabeceo, velocidad=vel, aire=aire)

    lista = []
    for i, b in enumerate(MN.BIOMAS):
        m = ((sal[..., 0] == i + 1) & (sal[..., 4] == 0) & (h > 3)).astype(np.uint8)
        d = cv2.distanceTransform(cv2.copyMakeBorder(m, 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 5)[1:-1, 1:-1]
        d = np.where(llano, d, d * 0.3)
        y, x = np.unravel_index(d.argmax(), d.shape)
        lista.append(punto(b, (x + 0.5) * m_px, (y + 0.5) * m_px, (i * 67) % 360))
    # Pagoda: calle principal, quieto (dentro del pueblo no se puede avanzar en linea recta)
    lista.append(dict(nombre="z_pagoda", x=964676, y=-284974, z=26200, giro=-90, cabeceo=2.0, velocidad=0.0, aire=False))
    ini = json.load(open(os.path.join(MN.GEN, "datos_unreal.json"), encoding="utf-8"))["inicio_jugador"]
    lista.append(punto("z_inicio", ini["rel_cm"][0] / 100, ini["rel_cm"][1] / 100, ini["yaw"], vel=0.0))
    # Limite bosque del este / cerezos, andando de uno a otro, y un vuelo rapido sobre el bosque (carga de trozos)
    a, b = MN.BIOMAS.index("bosque_este") + 1, MN.BIOMAS.index("cerezos") + 1
    col = int(34000 / m_px)
    fila = [y for y in range(1, sal.shape[0]) if sal[y, col, 0] == a and sal[y - 1, col, 0] == b][0]
    lista.append(punto("z_limite", 34000, fila * m_px + 60, -90))
    lista.append(punto("z_vuelo", 38000, 27000, 180, -15.0, 6000.0, True, 260.0))
    json.dump(lista, open(PUNTOS, "w", encoding="utf-8"), indent=1)
    print("%d puntos -> %s" % (len(lista), PUNTOS))


def resumir(carpeta):
    filas = list(csv.DictReader(open(os.path.join(carpeta, "fotogramas.csv"))))
    nombres = list(dict.fromkeys(f["punto"] for f in filas))
    res = {}
    for n in nombres + ["TOTAL"]:
        f = [x for x in filas if n == "TOTAL" or x["punto"] == n]
        c = {k: np.array([float(x[k]) for x in f]) for k in f[0] if k != "punto"}
        ms = c["ms"]
        peor = np.sort(ms)[-max(1, len(ms) // 100):]
        res[n] = dict(fps=1000 / ms.mean(), fps_min=1000 / ms.max(), bajo1=1000 / peor.mean(), ms=ms.mean(),
                      p99=float(np.percentile(ms, 99)), juego=c["juego"].mean(), dibujo=c["dibujo"].mean(),
                      gpu=c["gpu"].mean(), llamadas=c["llamadas"].mean(), ram=c["ram_mb"].max(), actores=c["actores"].max(),
                      n=len(ms))
    return res


def tabla(res):
    s = ["| Sitio | FPS medios | Minimo | 1 % peor | ms | Juego ms | Dibujo ms | GPU ms | Llamadas | RAM GB | Actores |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in res.items():
        s.append("| %s | %.0f | %.0f | %.0f | %.1f | %.1f | %.1f | %.1f | %.0f | %.1f | %.0f |" % (
            n, r["fps"], r["fps_min"], r["bajo1"], r["ms"], r["juego"], r["dibujo"], r["gpu"], r["llamadas"], r["ram"] / 1024,
            r["actores"]))
    return "\n".join(s)


def medir(a):
    carpeta = os.path.join(MEDIDAS, a.nombre)
    os.makedirs(carpeta, exist_ok=True)
    puntos = json.load(open(a.puntos or PUNTOS, encoding="utf-8"))
    if a.solo:
        puntos = [p for p in puntos if p["nombre"] in a.solo.split(",")]
    cfg = os.path.join(carpeta, "recorrido.json")
    json.dump(dict(espera=a.espera, medida=a.medida, salida=carpeta.replace("\\", "/"), puntos=puntos), open(cfg, "w"))
    ue = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                         ". ./Tools/Comun.ps1; Get-RutaUnreal"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    orden = [os.path.join(ue, "Engine/Binaries/Win64/UnrealEditor.exe"), os.path.join(RAIZ, "HISTORIA.uproject"),
             "/Game/GranContinente/Mapas/L_GranContinente", "-game", "-RenderOffScreen", "-windowed", "-ResX=1920",
             "-ResY=1080", "-ForceRes", "-unattended", "-nosplash", "-HistoriaRecorrido=" + cfg.replace("\\", "/")]
    if not a.sonido:
        orden.append("-nosound")
    orden += a.extra.split()
    vram = []
    p = subprocess.Popen(orden, cwd=RAIZ)
    limite = time.time() + 240 + len(puntos) * (a.espera + a.medida + 6)

    def gpu():
        while p.poll() is None:
            t = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                               capture_output=True, text=True).stdout.split()
            if t:
                vram.append(int(t[0]))
            time.sleep(2)
    threading.Thread(target=gpu, daemon=True).start()
    while p.poll() is None and time.time() < limite:
        time.sleep(1)
    if p.poll() is None:
        p.kill()
        print("AVISO: tiempo agotado")
    res = resumir(carpeta)
    json.dump(dict(fecha=time.strftime("%Y-%m-%d %H:%M"), espera=a.espera, medida=a.medida, extra=a.extra,
                   vram_max=max(vram or [0]), puntos=res), open(os.path.join(carpeta, "resumen.json"), "w"), indent=1)
    txt = tabla(res) + "\n\nMemoria grafica maxima (con Windows): %d MB\n" % max(vram or [0])
    open(os.path.join(carpeta, "resumen.md"), "w", encoding="utf-8").write(txt)
    print(txt)


def comparar(x, y):
    a, b = (json.load(open(os.path.join(MEDIDAS, n, "resumen.json"))) for n in (x, y))
    print("| Sitio | FPS antes | FPS despues | Cambio | 1 % peor antes | despues | GPU ms antes | despues | Juego ms antes | despues |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for n, r in a["puntos"].items():
        s = b["puntos"].get(n)
        if s:
            print("| %s | %.0f | %.0f | %+.0f %% | %.0f | %.0f | %.1f | %.1f | %.1f | %.1f |" % (
                n, r["fps"], s["fps"], (s["fps"] / r["fps"] - 1) * 100, r["bajo1"], s["bajo1"], r["gpu"], s["gpu"],
                r["juego"], s["juego"]))
    print("\nMemoria grafica maxima: %d -> %d MB" % (a["vram_max"], b["vram_max"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("nombre", nargs="?")
    ap.add_argument("--espera", type=float, default=20)
    ap.add_argument("--medida", type=float, default=20)
    ap.add_argument("--solo", default="")
    ap.add_argument("--extra", default="")
    ap.add_argument("--puntos", default="", help="otro archivo de puntos (por defecto Tools/recorrido.json)")
    ap.add_argument("--sonido", action="store_true")
    ap.add_argument("--crear", action="store_true")
    ap.add_argument("--comparar", nargs=2)
    args = ap.parse_args()
    if args.crear:
        crear()
    elif args.comparar:
        comparar(*args.comparar)
    elif args.nombre:
        medir(args)
    else:
        ap.print_help()
