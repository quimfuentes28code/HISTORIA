"""Sonidos de la naturaleza: baja grabaciones del National Park Service (EE. UU.), de dominio publico, y las prepara.

Fuentes (las tres paginas dicen "public domain"; piden citar "National Park Service"):
  https://www.nps.gov/subjects/sound/gallery.htm
  https://www.nps.gov/yell/learn/photosmultimedia/soundlibrary.htm
  https://www.nps.gov/romo/learn/photosmultimedia/soundlibrary.htm
Originales en Saved/Historia/sonidos_nps (no van en Git). Resultado en SourceAssets/Sonidos/Naturaleza:
  B_<nombre>.wav  fondos que se repiten sin que se note el corte (el final se funde con el principio)
  P_<nombre>_<n>.wav  sonidos sueltos (un canto, un aullido), recortados por los silencios
Los pasos, el mar, el viento fuerte y la lluvia se calculan aqui (sus grabaciones duran 5 s o no existen): son propios del proyecto.

Uso: python Tools/descargar_sonidos.py   (necesita numpy, scipy y ffmpeg)
"""

import json
import os
import shutil
import subprocess
import sys
import urllib.request

import numpy as np
from scipy import signal
from scipy.io import wavfile

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ORIG = os.path.join(RAIZ, "Saved", "Historia", "sonidos_nps")
SAL = os.path.join(RAIZ, "SourceAssets", "Sonidos", "Naturaleza")
IMR = "https://www.nps.gov/nps-audiovideo/legacy/mp3/imr/avElement/"
NRI = "https://www.nps.gov/nps-audiovideo/legacy/mp3/nri/avElement/"
HZ = 32000

# nombre: (archivo, segundo de inicio, duracion, paso alto Hz)
FONDOS = {
    "pradera": (IMR + "romo-MoraineParkAmbient51916Final1.mp3", 12, 40, 180),
    "bosque": (IMR + "romo-ForestAmbientNearLawnLakeROMO52616Final1.mp3", 12, 40, 180),
    "amanecer": (IMR + "romo-DawnAmbientROMO6816BigMeadowsFinal1.mp3", 12, 40, 250),
    "humedal": (IMR + "romo-MoraineWetlandAmbientROMO51816Final1.mp3", 12, 40, 180),
    "montana": (IMR + "romo-TundraAmbientROMO6916MedicineBowTrailFinal1.mp3", 12, 40, 80),
    "viento": (IMR + "romo-WindAmbientGemLakeROMO52516Final1.mp3", 12, 40, 60),
    "arroyo": (IMR + "romo-StreamAmbientROMO52516BlackCanyonTrailFinal1.mp3", 12, 30, 90),
    "grillos": (NRI + "nri-Cricket.mp3", 6, 23, 900),
    "ranas": (IMR + "yell-ChorusFrogs.mp3", 3, 30, 250),
}
# nombre: (archivo, maximo de trozos, paso alto Hz)
SUELTOS = {
    "buho": (NRI + "nri-SpottedOwlYOSE.mp3", 2, 120),
    "chotacabras": (NRI + "nri-CommonPoorwillGRBA.mp3", 2, 500),
    "lobo": (IMR + "yell-YELLWolvesDec252013.mp3", 3, 150),
    "ciervo": (IMR + "yell-ElkBugle1.mp3", 2, 200),
    "zorro": (IMR + "yell-YELLMJ23200837redfox.mp3", 3, 300),
    "cuervo": (IMR + "yell-RavenBlackSandBasin.mp3", 4, 300),
    "ardilla": (IMR + "yell-YELLSGYredsquirrel2004320.mp3", 2, 800),
    "aguila": (NRI + "nri-BaldEagleYELL.mp3", 2, 800),
    "aguila_pescadora": (NRI + "nri-OspreyGRTE.mp3", 2, 800),
    "colimbo": (IMR + "yell-YELLCOLO20160913T18ms.mp3", 2, 250),
    "grulla": (IMR + "yell-YELLFLBCSACR20075171.mp3", 2, 300),
    "zorzal": (NRI + "nri-HermitThrushYOSE.mp3", 4, 1200),
    "petirrojo": (IMR + "yell-YELLAMRO20160506SM3.mp3", 4, 1200),
    "alondra": (IMR + "yell-YELLWEME20150425ms.mp3", 4, 1000),
    "gorrion": (IMR + "yell-YELLSavannahSparrow20150617T22.mp3", 3, 1800),
    "trepador": (NRI + "nri-RedbreastedNuthatchYOSE.mp3", 2, 1000),
    "rana_verde": (NRI + "nri-GreenTreeFrogEvergladesNP.mp3", 2, 300),
    "caiman": (NRI + "nri-AlligatorEVER1.mp3", 2, 40),
    "abeja": (NRI + "nri-BeeYOSE.mp3", 2, 120),
    "saltamontes": (NRI + "nri-GrasshopperYOSE.mp3", 2, 900),
    "trueno": (NRI + "nri-Thunder.mp3", 3, 25),
    "trueno_lejano": (IMR + "romo-ThunderstormAmbientROMO6716SunriseSite2Final.mp3", 3, 25),
}


def ffmpeg():
    exe = shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    return exe


def leer(url):
    ruta = os.path.join(ORIG, url.rsplit("/", 1)[1])
    os.makedirs(ORIG, exist_ok=True)
    if not os.path.exists(ruta):
        r = urllib.request.Request(url, headers={"User-Agent": "HISTORIA-UE5-asset-script/1.0"})
        with urllib.request.urlopen(r, timeout=120) as f, open(ruta + ".tmp", "wb") as g:
            g.write(f.read())
        os.replace(ruta + ".tmp", ruta)
    pcm = subprocess.run([ffmpeg(), "-v", "error", "-i", ruta, "-f", "f32le", "-ac", "2", "-ar", str(HZ), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32).reshape(-1, 2).astype(np.float64)


def paso_alto(x, hz):
    return signal.sosfiltfilt(signal.butter(3, hz, "highpass", fs=HZ, output="sos"), x, axis=0)


def guardar(nombre, x):
    os.makedirs(SAL, exist_ok=True)
    wavfile.write(os.path.join(SAL, nombre + ".wav"), HZ, (np.clip(x, -1, 1) * 32767).astype(np.int16))


def nivelar(x, rms, pico=0.89):
    x = x * rms / max(1e-6, np.sqrt((x ** 2).mean()))
    m = np.abs(x).max()
    return x * min(1.0, pico / m) if m > 0 else x


def bucle(x, s=3.0):
    """El final se funde con el principio (mezcla de igual potencia)."""
    n = int(min(s, len(x) / HZ / 4) * HZ)
    t = np.linspace(0, np.pi / 2, n)[:, None]
    y = x[:-n].copy()
    y[:n] = x[:n] * np.sin(t) + x[-n:] * np.cos(t)
    return y


def golpes(x, p=99.7):
    """Baja los ruidos bruscos de una grabacion (en un fondo que se repite se reconocen)."""
    env = np.abs(x).max(1)
    env = signal.sosfiltfilt(signal.butter(2, 8, fs=HZ, output="sos"), env).clip(1e-5)
    lim = np.percentile(env, p) * 0.75
    return x * np.minimum(1.0, lim / env)[:, None]


def trozos(x, maximo):
    """Corta por los silencios y se queda con los trozos mas claros."""
    mono = x.mean(1)
    n = HZ // 50
    e = np.sqrt((mono[:len(mono) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-12)
    e = np.convolve(e, np.ones(5) / 5, "same")
    suelo = np.percentile(e, 25)
    umbral = max(suelo * 2.2, e.max() * 0.10)
    act = np.convolve((e > umbral).astype(float), np.ones(31), "same") > 0   # junta notas separadas menos de 0,3 s
    b = np.flatnonzero(np.diff(np.r_[0, act.astype(int), 0]))
    cand = []
    for i, j in zip(b[::2], b[1::2]):
        j = min(j, i + 9 * 50)
        if j - i >= 8:
            cand.append((e[i:j].max() / suelo, i * n, min(len(x), j * n)))
    cand.sort(reverse=True)
    res = []
    for _, i, j in cand[:maximo]:
        y = mono[i:j].copy()
        f = min(len(y) // 4, HZ // 12)
        y[:f] *= np.linspace(0, 1, f) ** 2
        g = min(len(y) // 2, HZ // 3)
        y[-g:] *= np.linspace(1, 0, g) ** 2
        res.append(y)
    return res


def ruido(s, rng):
    return rng.normal(0, 1, int(s * HZ))


def banda(x, a, b, orden=2):
    return signal.sosfilt(signal.butter(orden, [a, b], "bandpass", fs=HZ, output="sos"), x)


def lento(s, hz, rng):
    """Variacion suave 0..1 (rachas)."""
    k = rng.random(int(s * hz) + 4)
    return np.interp(np.arange(int(s * HZ)) / HZ * hz, np.arange(len(k)), np.convolve(k, [0.25, 0.5, 0.25], "same"))


def propios():
    rng = np.random.default_rng(11)
    s = 34
    # Vendaval: ruido grave con rachas y silbidos
    canales = []
    for _ in range(2):
        r = lento(s, 0.5, rng)
        x = banda(ruido(s, rng), 60, 420) * (0.5 + 1.1 * r) + banda(ruido(s, rng), 420, 1300) * 0.5 * r ** 2
        canales.append(x + banda(ruido(s, rng), 620, 700, 1) * 0.5 * np.clip(r - 0.5, 0, 1))
    guardar("B_vendaval", bucle(nivelar(np.stack(canales, 1), 0.11)))
    # Lluvia intensa: caida continua y gotas grandes sueltas
    canales = []
    for _ in range(2):
        x = banda(ruido(s, rng), 500, 9000) * 0.5 + banda(ruido(s, rng), 120, 600) * 0.35
        g = np.zeros(int(s * HZ))
        g[rng.integers(0, len(g), 9000)] = rng.exponential(1.0, 9000)
        canales.append(x + signal.lfilter([1], [1, -0.72], banda(g, 900, 7000)) * 3.0)
    guardar("B_lluvia_fuerte", bucle(nivelar(np.stack(canales, 1), 0.11)))
    # Lluvia suave: gotas sueltas sobre hojas
    canales = []
    for _ in range(2):
        g = np.zeros(int(s * HZ))
        g[rng.integers(0, len(g), 5200)] = rng.exponential(1.0, 5200) ** 1.6
        canales.append(signal.lfilter([1], [1, -0.8], banda(g, 1100, 8000)) * 4.0 + banda(ruido(s, rng), 900, 7000) * 0.12)
    guardar("B_lluvia", bucle(nivelar(np.stack(canales, 1), 0.07)))
    # Mar: olas que rompen cada 7-10 s y se retiran
    base = np.zeros((int(60 * HZ), 2))
    t0 = -6.0
    while t0 < 60:
        u = np.arange(len(base)) / HZ - t0
        sube = np.clip(u / 2.6, 0, 1) ** 2.2
        env = np.where(u > 0, sube * np.exp(-np.clip(u - 2.6, 0, None) / 2.1), 0) * rng.uniform(0.6, 1.0)
        resaca = np.where(u > 3.0, np.clip((u - 3.0) / 1.5, 0, 1) * np.exp(-np.clip(u - 4.5, 0, None) / 1.8), 0) * 0.35
        pan = rng.uniform(0.35, 0.65)
        for c, v in enumerate((pan, 1 - pan)):
            x = ruido(60, rng)
            base[:, c] += v * (env * (banda(x, 70, 900) * 1.3 + banda(x, 900, 5000) * 0.8) + resaca * banda(x, 2500, 9000))
        t0 += rng.uniform(6.5, 9.5)
    base += np.stack([banda(ruido(60, rng), 60, 350) for _ in range(2)], 1) * 0.12
    guardar("B_mar", bucle(nivelar(base, 0.09), 6.0))
    # Hojas: susurro de las copas con el viento
    canales = []
    for _ in range(2):
        r = lento(s, 0.8, rng)
        canales.append(banda(ruido(s, rng), 1800, 9000) * (0.15 + r ** 2) + banda(ruido(s, rng), 500, 1800) * 0.25 * r)
    guardar("B_hojas", bucle(nivelar(np.stack(canales, 1), 0.06)))

    # Pasos: (frecuencias, duracion, numero de granos, golpe grave)
    tipos = {"hierba": (900, 7000, 0.20, 260, 0.35), "hojas": (1500, 9500, 0.26, 120, 0.30), "arena": (500, 4200, 0.24, 700, 0.30),
             "nieve": (350, 3800, 0.30, 420, 0.45), "roca": (1200, 6500, 0.09, 30, 0.9), "agua": (350, 3600, 0.34, 60, 0.4)}
    for nombre, (a, b, dur, granos, grave) in tipos.items():
        for k in range(5):
            n = int(dur * HZ)
            t = np.arange(n) / HZ
            g = np.zeros(n)
            pos = (rng.beta(1.6, 3.2, granos) * n * 0.92).astype(int)
            g[pos] = rng.exponential(1.0, granos) * rng.choice([-1, 1], granos)
            x = signal.lfilter([1], [1, -0.6], banda(g, a, min(b, HZ * 0.48)))
            x = x / max(1e-9, np.abs(x).max()) + banda(ruido(dur, rng), a, b) * 0.12 * np.exp(-t * 14)
            f0 = rng.uniform(70, 100)
            x += grave * np.sin(2 * np.pi * f0 * t * np.exp(-t * 4)) * np.exp(-t * 38)
            if nombre == "agua":
                for _ in range(7):   # burbujas
                    t0, f = rng.uniform(0.03, 0.2), rng.uniform(500, 1500)
                    u = np.clip(t - t0, 0, None)
                    x += 0.35 * np.sin(2 * np.pi * (f * u + f * 3 * u * u)) * np.exp(-u * 45) * (t > t0)
            x *= np.minimum(1, t / 0.004) * np.clip((dur - t) / (dur * 0.35), 0, 1)
            guardar("P_paso_%s_%d" % (nombre, k + 1), nivelar(x, 0.09, 0.6))
    # Aleteo de pajaros que levantan el vuelo
    for k in range(3):
        dur = 1.3
        t = np.arange(int(dur * HZ)) / HZ
        x = np.zeros(len(t))
        for _ in range(3):
            f = rng.uniform(9, 13)
            x += banda(ruido(dur, rng), 250, 2600) * np.clip(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)), 0, 1) ** 2
        guardar("P_aleteo_%d" % (k + 1), nivelar(x * np.minimum(1, t / 0.03) * np.exp(-t * 2.4), 0.08, 0.7))


def main():
    for nombre, (url, ini, dur, hz) in FONDOS.items():
        x = leer(url)
        total = len(x) / HZ
        x = x[int(min(ini, total * 0.25) * HZ):]
        x = paso_alto(x[:int(dur * HZ)], hz)
        x = bucle(nivelar(golpes(x), 0.08))
        guardar("B_" + nombre, x)
        print("  B_%-18s %5.1f s de %.0f" % (nombre, len(x) / HZ, total), flush=True)
    for nombre, (url, maximo, hz) in SUELTOS.items():
        t = trozos(paso_alto(leer(url), hz), maximo)
        for k, y in enumerate(t):
            guardar("P_%s_%d" % (nombre, k + 1), nivelar(y, 0.12, 0.8))
        print("  P_%-18s %s" % (nombre, ", ".join("%.1f s" % (len(y) / HZ) for y in t)), flush=True)
    propios()
    with open(os.path.join(SAL, "fuente.json"), "w", encoding="utf-8") as f:
        json.dump(dict(nombre="Sonidos de la naturaleza", autor="National Park Service (EE. UU.)", licencia="Dominio publico",
                       atribucion="Sonidos: National Park Service",
                       fuentes={k: v[0] for k, v in {**FONDOS, **SUELTOS}.items()},
                       propios=["mar", "lluvia", "vendaval", "lluvia_fuerte", "hojas", "paso_*", "aleteo"],
                       script="Tools/descargar_sonidos.py"), f, indent=1)
    print("Total: %.0f MB" % (sum(os.path.getsize(os.path.join(SAL, n)) for n in os.listdir(SAL)) / 1e6))


if __name__ == "__main__":
    sys.exit(main())
