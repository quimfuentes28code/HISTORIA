"""Reparte mallas (plantas, rocas...) sobre el terreno de forma natural.

- Cada objeto se apoya en el suelo con un rayo vertical y se inclina un poco segun la pendiente.
- Escala y giro aleatorios; evita pendientes fuertes y el agua (Z < 0 opcional).
- Con World Partition + OFPA, cada objeto se guarda en su propio archivo (no hay conflictos entre usuarios).

Argumentos (JSON, todos opcionales):
  {"carpeta": "/Game/Assets/PolyHaven", "centro": [0, 0], "radio": 3000, "radio_min": 0, "cantidad": 40,
   "escala": [0.8, 1.4], "pendiente_max": 35, "semilla": 7, "etiqueta": "HISTORIA_Vegetacion",
   "separacion": 150, "con_colision": false, "filtro": ["Forest", "Field"], "lejos_de": [[x, y, distancia], ...],
   "carpeta_outliner": "Vegetacion"}
  - filtro: solo mallas cuyo nombre contenga alguno de estos textos.
  - lejos_de: puntos que hay que dejar libres (p. ej. los lugares descubribles).
Ejemplo arboles:
  {"carpeta": "/Game/Assets/Fab/BlackAlder/Geometry/SimpleWind", "filtro": ["Forest", "Field"],
   "radio_min": 1500, "radio": 9000, "cantidad": 30, "separacion": 800, "escala": [0.8, 1.2],
   "con_colision": true, "etiqueta": "HISTORIA_Arboles", "carpeta_outliner": "Vegetacion/Arboles"}
Se puede repetir: borra antes lo que tenga la misma etiqueta.
"""

import math
import os
import random
import sys

import unreal

sys.path.append(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import historia_comun as hc  # noqa: E402


def main():
    a = hc.argumentos()
    carpeta = a.get("carpeta", hc.CARPETA_ASSETS + "/PolyHaven")
    cx, cy = a.get("centro", [0.0, 0.0])
    radio = float(a.get("radio", 3000.0))
    cantidad = int(a.get("cantidad", 40))
    esc_min, esc_max = a.get("escala", [0.8, 1.4])
    pendiente_max = float(a.get("pendiente_max", 35.0))
    etiqueta = a.get("etiqueta", "HISTORIA_Vegetacion")
    separacion = float(a.get("separacion", 150.0))
    con_colision = bool(a.get("con_colision", False))
    radio_min = float(a.get("radio_min", 0.0))
    filtro = a.get("filtro", [])
    lejos_de = a.get("lejos_de", [])
    carpeta_outliner = a.get("carpeta_outliner", "Vegetacion")
    random.seed(a.get("semilla", 7))

    if not hc.abrir_mapa():
        return
    mallas = hc.mallas_en_carpeta(carpeta)
    if filtro:
        mallas = [m for m in mallas if any(f in m.get_name() for f in filtro)]
    if not mallas:
        hc.error("No hay mallas en %s. Importa antes los assets." % carpeta)
        return

    hc.borrar_por_etiqueta(etiqueta)
    colocados = []
    intentos = 0
    while len(colocados) < cantidad and intentos < cantidad * 20:
        intentos += 1
        angulo = random.uniform(0.0, 2.0 * math.pi)
        # reparto uniforme en el anillo radio_min..radio
        distancia = math.sqrt(random.uniform(radio_min ** 2, radio ** 2))
        x = cx + distancia * math.cos(angulo)
        y = cy + distancia * math.sin(angulo)
        if any((x - px) ** 2 + (y - py) ** 2 < separacion ** 2 for px, py in colocados):
            continue
        if any((x - lx) ** 2 + (y - ly) ** 2 < ld ** 2 for lx, ly, ld in lejos_de):
            continue
        suelo = hc.trazar_suelo(x, y)
        if not suelo:
            continue
        punto, normal, _actor = suelo
        if hc.pendiente_grados(normal) > pendiente_max:
            continue

        malla = random.choice(mallas)
        rot = hc.rotacion_natural(normal, inclinacion=0.6)
        # Se hunde un poco para que no se vea flotando en pendientes.
        pos = unreal.Vector(punto.x, punto.y, punto.z - 3.0)
        actor = hc.crear_actor(malla, pos, rot, etiqueta=etiqueta, carpeta=carpeta_outliner,
                               nombre="%s_%03d" % (malla.get_name(), len(colocados) + 1))
        if not actor:
            continue
        e = random.uniform(esc_min, esc_max)
        actor.set_actor_scale3d(unreal.Vector(e, e, e * random.uniform(0.9, 1.1)))
        if not con_colision:
            comp = actor.get_component_by_class(unreal.StaticMeshComponent)
            if comp:
                comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        colocados.append((x, y))

    hc.informar("Colocados %d objetos (%d mallas distintas) alrededor de (%.0f, %.0f), radio %.0f cm."
                % (len(colocados), len(mallas), cx, cy, radio))
    hc.guardar_todo()


main()
hc.terminar()
