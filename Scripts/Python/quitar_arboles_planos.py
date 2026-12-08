"""Quita de los arboles ya plantados los que caen encima de los planos de asentamientos (casas, caminos, campos).

Antes: python Tools/planos_sin_arboles.py (apunta los arboles a quitar en Saved/Historia/arboles_quitados_planos.json).
Asi no hace falta volver a plantar el bosque: se quitan solo esos arboles (y sus troncos de choque) de cada trozo y
se rehacen los arboles lejanos de esos trozos. Se puede repetir (si ya no estan, no quita nada).
"""

import json
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402
import arboles_lejanos as AL  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
QUITADOS = os.path.join(RAIZ, "Saved", "Historia", "arboles_quitados_planos.json")
LADO_CM = 40.0   # caja alrededor de cada arbol a quitar (tras pegarlos al suelo solo cambia su altura)


def tabla_lejanos():
    """La misma tabla que usa arboles_lejanos.py, con los assets que ya hay (sin volver a crearlos)."""
    tabla = {}
    for k, f, c in AL.TABLA:
        ruta = "%s/SM_Lejano_%s_%s" % (AL.CARPETA, f, c)
        if AL.EAL.does_asset_exist(ruta):
            tabla[k] = AL.EAL.load_asset(ruta)
    imp = {}
    for k, _, _ in AL.TABLA:
        ruta = "%s/SM_Lejano_Imp_%s" % (AL.CARPETA, k)
        if AL.EAL.does_asset_exist(ruta):
            imp[k] = AL.EAL.load_asset(ruta)
    for k, otras in AL.SUSTITUTOS.items():
        if k not in imp:
            for o in otras:
                if o in imp:
                    imp[k] = imp[o]
                    break
    tabla.update(imp)
    return tabla


def main():
    if not os.path.exists(QUITADOS):
        hc.error("Falta %s: ejecuta antes python Tools/planos_sin_arboles.py" % QUITADOS)
        return
    with open(QUITADOS, encoding="utf-8") as f:
        por_celda = json.load(f)
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    todos = hc.actores().get_all_level_actors()
    land = next((a for a in todos if type(a) is unreal.Landscape), None)
    if not land:
        hc.error("No hay landscape")
        return
    esq = land.get_actor_location()
    celdas = {a.get_actor_label(): a for a in todos if isinstance(a, unreal.ArbolesCelda)}
    tabla = tabla_lejanos()
    hc.informar("Formas lejanas: %d" % len(tabla))
    total = 0
    for clave, puntos in sorted(por_celda.items()):
        c = celdas.get("Arboles_" + clave)
        if not c:
            hc.informar("Aviso: no hay trozo de arboles %s" % clave)
            continue
        antes = c.total_instancias()
        for x, y in puntos:
            px, py = esq.x + x, esq.y + y
            c.quitar_bajo_altura(unreal.Vector2D(px - LADO_CM, py - LADO_CM), unreal.Vector2D(px + LADO_CM, py + LADO_CM), 1.0e9)
        quitados = antes - c.total_instancias()
        total += quitados
        lejanos = c.crear_lejanos(tabla, AL.REALES_M * 100.0 - 30000.0, 3000000.0, 1)
        hc.informar("Trozo %s: %d arboles a quitar, %d copias quitadas (con choques); %d lejanos" % (
            clave, len(puntos), quitados, lejanos))
    hc.informar("Hecho: %d copias quitadas" % total)
    hc.guardar_todo()


main()
hc.terminar()
