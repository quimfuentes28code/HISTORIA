"""Saca "kits" (casas, granero, molinos, corrales...) de los mapas de muestra de los packs de Fab.

Un kit es la lista de piezas de un edificio ya montado por el autor del pack (malla, posicion, giro, escala y materiales),
relativas al centro de su planta y a la altura del suelo. construir_plano.py los coloca en los planos (catalogo con "kits").
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/extraer_kits.py
Resultado: SourceAssets/Planos/kits_granja.json (no guarda nada en los mapas de muestra).
Necesita los packs Medieval Village Megascans, Medieval Farm Barn y FREE Animal Enclosures (Tools/assets_fab.json).
"""

import json
import math
import os
import statistics
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

SALIDA = "SourceAssets/Planos/kits_granja.json"
ALDEA = "/Game/Maps/MedievalVillage_P_WP"
GRANERO = "/Game/BarnHouse/Maps/Demo"
CORRALES = "/Game/EnclosKit/Maps/L_Enclos_Showcase"

# Cada kit: piezas de una carpeta del Outliner, o las que quedan cerca de un punto (cm). radio_m: descarta lo que este mas lejos.
KITS = [dict(id="aldea_casa_%02d" % i, mapa=ALDEA, carpeta="House_%02d" % i, radio_m=9.0) for i in range(1, 12)] + [
    dict(id="aldea_molino_a", mapa=ALDEA, carpeta="Windmill_A", radio_m=9.0),
    # Los molinos B y C estan sobre rocas sin choque: su suelo es la base del propio molino
    dict(id="aldea_molino_b", mapa=ALDEA, carpeta="Windmill_B", radio_m=9.0, suelo_z="base"),
    dict(id="aldea_molino_c", mapa=ALDEA, carpeta="Windmill_C", radio_m=9.0, suelo_z="base"),
    dict(id="aldea_herreria", mapa=ALDEA, carpeta="Forge", radio_m=9.0),
    # El pozo del pueblo: sin el pozo hondo (va bajo tierra) ni la plaza de piedra de alrededor
    dict(id="aldea_pozo", mapa=ALDEA, cerca=[456.0, 2848.0], radio_m=2.0, z_min=-100.0, suelo_z=0.0, quitar=["Well_Hole"]),
    dict(id="granja_granero", mapa=GRANERO, cerca=[-198.0, -542.0], radio_m=9.5),
    dict(id="granja_almacen", mapa=GRANERO, cerca=[1980.0, -297.0], radio_m=6.0),
    dict(id="granja_molino", mapa=GRANERO, cerca=[831.0, -195.0], radio_m=4.0),
    dict(id="corral_cabras", mapa=CORRALES, cerca=[-13.0, 3104.0], radio_m=7.5),
    dict(id="corral_cerdos", mapa=CORRALES, cerca=[175.0, 9689.0], radio_m=7.5),
    dict(id="corral_gallinas", mapa=CORRALES, cerca=[12.0, 190.0], radio_m=4.0),
    dict(id="corral_conejos", mapa=CORRALES, cerca=[-7.0, 6792.0], radio_m=3.0),
]
# Nunca forman parte de un kit (cielo y suelo de los mapas de muestra)
QUITAR_SIEMPRE = ["SkySphere", "Template_Map_Floor", "Floor_400", "SM_Plane"]
# Mallas para revisar (Nanite y triangulos) antes de usarlas a miles en los cultivos
REVISAR = [
    "/Game/Megascans/3D_Plants/WheatGrassA/SM_WheatGrass00_V2",
    "/Game/Megascans/3D_Plants/WheatGrassB/SM_WheatGrass01_V1",
    "/Game/Megascans/3D_Plants/ThatchingGrass/SM_ThatchingGrass00_V10",
    "/Game/Megascans/3D_Plants/LeafyDandelions/SM_LeafyDandelions_00",
    "/Game/Assets/PolyHaven/tree_small_02/tree_small_02_1k",
    "/Game/PK_Equestrian/Meshes/FarmPaths/SM_DirtPathStraight_01",
    "/Game/PK_Equestrian/Meshes/FarmPaths/SM_CobblePathStraight_01",
]


def leer_piezas():
    """Todas las mallas visibles del mapa abierto (con las copias ISM), sin la vegetacion pintada."""
    piezas = []
    for a in hc.actores().get_all_level_actors():
        if isinstance(a, unreal.InstancedFoliageActor):
            continue
        clase = a.get_class()
        es_bp = isinstance(clase, unreal.BlueprintGeneratedClass)
        if es_bp and "Windmill" not in clase.get_name():
            continue  # farolas, cuerdas, caminos... (luces y mallas deformadas que no sirven como copias)
        carpeta = str(a.get_folder_path())
        # Las aspas de los molinos (un Blueprint) se copian como pieza fija: el Blueprint no se llega a dibujar en el mapa
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            if isinstance(c, unreal.SplineMeshComponent) or not c.is_visible():
                continue
            m = c.get_editor_property("static_mesh")
            if not m:
                continue
            mats = [x.get_path_name() if x else "" for x in c.get_editor_property("override_materials")]
            mats = mats if any(mats) else []
            if isinstance(c, unreal.InstancedStaticMeshComponent):
                ts = [c.get_instance_transform(i, True) for i in range(c.get_instance_count())]
            else:
                ts = [c.get_world_transform()]
            for t in ts:
                piezas.append(dict(actor=a, carpeta=carpeta, malla=m, mats=mats, t=t, caja=caja_malla(m, t)))
    return piezas


def caja_malla(m, t):
    b = m.get_bounding_box()
    pts = [t.transform_location(unreal.Vector(x, y, z)) for x in (b.min.x, b.max.x) for y in (b.min.y, b.max.y) for z in (b.min.z, b.max.z)]
    return [min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts), max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)]


def caja_actor(a):
    o, e = a.get_actor_bounds(False)
    return [o.x - e.x, o.y - e.y, o.z - e.z, o.x + e.x, o.y + e.y, o.z + e.z]


def suelo_bajo(x, y, ignorar):
    """Altura de lo primero que no sea del kit (terreno, rocas o el suelo del mapa de muestra)."""
    ign = list(ignorar)
    for _ in range(40):
        g = hc.trazar_suelo(x, y, 300000.0, -300000.0, ign)
        if not g:
            return None
        if g[2] is None or not isinstance(g[2], (unreal.BlockingVolume, unreal.InstancedFoliageActor)):
            return g[0].z
        ign.append(g[2])
    return None


def sacar_kit(k, piezas, thatch):
    if "carpeta" in k:
        sel = [p for p in piezas if p["carpeta"] == k["carpeta"]]
        cx = statistics.median(p["t"].translation.x for p in sel)
        cy = statistics.median(p["t"].translation.y for p in sel)
    else:
        cx, cy = k["cerca"]
        sel = list(piezas)
    r = k["radio_m"] * 100.0
    sel = [p for p in sel if math.hypot(p["t"].translation.x - cx, p["t"].translation.y - cy) <= r]
    sel = [p for p in sel if p["t"].translation.z >= k.get("z_min", -1e9)]
    sel = [p for p in sel if not any(q in (p.get("malla") or p["actor"]).get_name() for q in k.get("quitar", []) + QUITAR_SIEMPRE)]
    if not sel:
        hc.error("Kit %s vacio" % k["id"])
        return None
    x0 = min(p["caja"][0] for p in sel)
    y0 = min(p["caja"][1] for p in sel)
    x1 = max(p["caja"][3] for p in sel)
    y1 = max(p["caja"][4] for p in sel)
    # La paja de los tejados del pueblo esta en actores aparte (carpeta Thatches): se anade la que cae sobre la planta
    if "carpeta" in k and thatch:
        sel += [p for p in thatch if x0 - 50 <= p["t"].translation.x <= x1 + 50 and y0 - 50 <= p["t"].translation.y <= y1 + 50
                and p["t"].translation.z > min(q["caja"][2] for q in sel)]
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    if k.get("suelo_z") == "base":
        z0 = min(p["caja"][2] for p in sel)
    elif "suelo_z" in k:
        z0 = k["suelo_z"]
    else:
        propios = list({id(p["actor"]): p["actor"] for p in sel}.values())
        zs = []
        for fx in (-0.3, 0.0, 0.3):
            for fy in (-0.3, 0.0, 0.3):
                z = suelo_bajo(cx + fx * (x1 - x0), cy + fy * (y1 - y0), propios)
                if z is not None:
                    zs.append(z)
        z0 = statistics.median(zs) if zs else min(p["caja"][2] for p in sel)
    origen = unreal.Transform(unreal.Vector(cx, cy, z0), unreal.Rotator(0.0, 0.0, 0.0), unreal.Vector(1.0, 1.0, 1.0))
    inv = origen.inverse()
    lista, actores = [], []
    for p in sel:
        t = unreal.MathLibrary.compose_transforms(p["t"], inv)
        l, rr, s = t.translation, t.rotation.rotator(), t.scale3d
        fila = [[round(l.x, 1), round(l.y, 1), round(l.z, 1)], [round(rr.roll, 3), round(rr.pitch, 3), round(rr.yaw, 3)],
                [round(s.x, 4), round(s.y, 4), round(s.z, 4)]]
        if "clase" in p:
            actores.append([p["clase"]] + fila)
        else:
            lista.append([p["malla"].get_path_name().split(".")[0]] + fila + [p["mats"]])
    alto = max(p["caja"][5] for p in sel) - z0
    hc.informar("  %s: %d piezas, %d actores, %.1f x %.1f x %.1f m (suelo %.0f)" % (
        k["id"], len(lista), len(actores), (x1 - x0) / 100, (y1 - y0) / 100, alto / 100, z0))
    return {"medidas": [round((x1 - x0) / 100, 2), round((y1 - y0) / 100, 2), round(alto / 100, 2)],
            "fuente": "%s %s" % (k["mapa"], k.get("carpeta", "")), "piezas": lista, "actores": actores}


def kit_pajar():
    """Almiar: pacas de paja del pack de corrales apiladas en piramide (4x3, 3x2 y 2x1). Siempre igual."""
    import random
    ruta = "/Game/EnclosKit/Meshes/SM_Chevrerie_HayBale_Out"
    m = unreal.EditorAssetLibrary.load_asset(ruta)
    if not m:
        hc.error("Falta %s (pack FREE Animal Enclosures)" % ruta)
        return None
    b = m.get_bounding_box()
    esc = 2.4
    lx, ly, lz = (b.max.x - b.min.x) * esc, (b.max.y - b.min.y) * esc, (b.max.z - b.min.z) * esc
    ox, oy = (b.min.x + b.max.x) / 2.0 * esc, (b.min.y + b.max.y) / 2.0 * esc
    rng = random.Random(7)
    piezas = []
    for capa, (nx, ny) in enumerate(((4, 3), (3, 2), (2, 1))):
        for i in range(nx):
            for j in range(ny):
                x = (i - (nx - 1) / 2.0) * lx * 1.02 + rng.uniform(-6, 6)
                y = (j - (ny - 1) / 2.0) * ly * 1.02 + rng.uniform(-6, 6)
                g = rng.uniform(-4, 4)
                piezas.append([ruta, [round(x - ox, 1), round(y - oy, 1), round(capa * lz * 0.97 - b.min.z * esc, 1)],
                               [0.0, 0.0, round(g, 2)], [esc, esc, esc], []])
    hc.informar("  granja_pajar: %d pacas, %.1f x %.1f x %.1f m" % (len(piezas), 4 * lx / 100, 3 * ly / 100, 3 * lz / 100))
    return {"medidas": [round(4 * lx / 100, 2), round(3 * ly / 100, 2), round(3 * lz / 100, 2)], "fuente": ruta,
            "piezas": piezas, "actores": []}


def kit_malla(ruta):
    """Kit de una sola malla, con el centro de su planta en el origen y la base en el suelo."""
    m = unreal.EditorAssetLibrary.load_asset(ruta)
    if not m:
        hc.error("Falta %s" % ruta)
        return None
    b = m.get_bounding_box()
    c = [-(b.min.x + b.max.x) / 2.0, -(b.min.y + b.max.y) / 2.0, -b.min.z]
    med = [(b.max.x - b.min.x) / 100.0, (b.max.y - b.min.y) / 100.0, (b.max.z - b.min.z) / 100.0]
    hc.informar("  %s: %.1f x %.1f x %.1f m" % (ruta.split("/")[-1], med[0], med[1], med[2]))
    return {"medidas": [round(v, 2) for v in med], "fuente": ruta,
            "piezas": [[ruta, [round(v, 1) for v in c], [0.0, 0.0, 0.0], [1.0, 1.0, 1.0], []]], "actores": []}


def main():
    sesub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for ruta in REVISAR:
        m = unreal.EditorAssetLibrary.load_asset(ruta)
        if not m:
            hc.informar("REVISAR: falta %s" % ruta)
            continue
        nanite = m.get_editor_property("nanite_settings").enabled
        hc.informar("REVISAR %s: nanite=%s, lods=%d, vertices LOD0=%d" % (
            ruta.split("/")[-1], nanite, sesub.get_lod_count(m), sesub.get_number_verts(m, 0)))
    salida = {"formato": "historia/kits", "kits": {}}
    for mapa in [ALDEA, GRANERO, CORRALES]:
        if not hc.abrir_mapa(mapa):
            hc.error("No se pudo abrir %s (falta el pack?)" % mapa)
            continue
        hc.informar("Mapa %s" % mapa)
        piezas = leer_piezas()
        thatch = [p for p in piezas if p["carpeta"] == "Thatches"]
        for k in [k for k in KITS if k["mapa"] == mapa]:
            kit = sacar_kit(k, piezas, thatch)
            if kit:
                salida["kits"][k["id"]] = kit
    silo = kit_malla("/Game/BarnHouse/Mesh/SM_Silo_Tank")
    if silo:
        salida["kits"]["granja_silo"] = silo
    pajar = kit_pajar()
    if pajar:
        salida["kits"]["granja_pajar"] = pajar
    with open(os.path.join(RAIZ, SALIDA), "w", encoding="utf-8", newline="\n") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    hc.informar("Hecho: %d kits en %s" % (len(salida["kits"]), SALIDA))


try:
    main()
except Exception as e:  # noqa: BLE001
    import traceback
    hc.error("Fallo: %s\n%s" % (e, traceback.format_exc()))
hc.terminar()
