"""Resume un CSV del CsvProfiler de Unreal (fps, tiempos y memoria). Uso: python Tools/analizar_csv.py <archivo.csv>"""
import csv
import statistics as st
import sys

filas = list(csv.reader(open(sys.argv[1], encoding="utf-8", errors="ignore")))
# Si aparecen columnas nuevas a mitad, la cabecera completa va al final: las filas de antes son mas cortas
cab = max((f for f in filas if "FrameTime" in f), key=len)
datos = [f for f in filas[1:] if len(f) > cab.index("FrameTime") and f[1].replace(".", "", 1).isdigit()]
# Solo la segunda mitad: la primera es la carga del mapa
datos = datos[len(datos) // 2:]
i = {c: k for k, c in enumerate(cab)}


def media(c):
    vals = []
    for f in datos:
        try:
            vals.append(float(f[i[c]]))
        except (ValueError, IndexError):
            pass
    return st.mean(vals) if vals else None


print("%d fotogramas" % len(datos))
ft = sorted(float(f[i["FrameTime"]]) for f in datos)
if ft:
    print("FPS medios: %.0f  (fotograma %.1f ms, 5%% peores %.1f ms)" % (1000 / st.mean(ft), st.mean(ft), ft[int(len(ft) * 0.95)]))
for c in ("GPUTime", "RenderThreadTime", "GameThreadTime", "RHIThreadTime"):
    if c in i:
        print("%s: %.1f ms" % (c, media(c)))
for c in cab:
    cl = c.lower()
    if any(k in cl for k in ("memory", "texturestreaming", "rhi/", "nanite", "gpumem", "localvideo", "physicalused")):
        v = media(c)
        if v:
            print("  %s: %.1f" % (c, v))
