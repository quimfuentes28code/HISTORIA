"""Edificios de la Ciudad de la pagoda (E1): recorta los edificios de la aldea de muestra de "Stylized Eastern
Village" (Fab, /Game/Asian_Village) y guarda cada uno como UNA malla Nanite con choque exacto en /Game/Ciudades/Pagoda.

Cada edificio queda con la fachada mirando a +X, el centro en el origen y el suelo en Z = 0, y con un zocalo de piedra
que baja 3 m (en cuesta no queda ningun lado en el aire). Salen de un pack de Fab: no van a Git, cada PC los crea con
Tools/PrepararCiudades.ps1. No guarda nada en el mapa de muestra.
Argumentos (JSON, opcionales): {"solo": ["CasaRoja1"]}
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/pagoda_edificios.py
"""

import json
import os
import re
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

MUESTRA = "/Game/Asian_Village/maps/Asian_Village_Demo"
CARPETA = "/Game/Ciudades/Pagoda"
MEDIDAS = os.path.join(RAIZ, "Saved", "Historia", "pagoda", "medidas.json")
EAL = unreal.EditorAssetLibrary
# Nunca forman parte de un edificio: terreno, plantas y adornos sueltos de la calle
FUERA = r"cliff|water|sky|_tree_|bush|flowers|grass|bamboo_\d|bamboo_low|wall_foundation|tower_foundation|SM_box|bench|lamppost" \
        r"|stone_flower|bridge_base"
# nombre: (x0, x1, y0, y1 de la muestra (cm), giro para que la fachada mire a +X (entre comillas: ademas se endereza), suelo Z, zocalo (cm alrededor; None = sin),
#          piezas fuera ademas de FUERA, altura minima del centro de cada pieza)
EDIFICIOS = {
    "GranPagoda": (26700, 30400, 3300, 7200, 180.0, 2610, 250, r"stairs_06|stairs_05|column_06", 2600),
    "PagodaLado": (25600, 28300, 400, 2600, 180.0, 2470, 60, r"wall_stairs|stairs_01|wall_fence|column_05", 2465),
    "Templete": (22500, 24350, 1750, 3600, 180.0, 2070, 40, r"border_03", 2072),
    "Puerta": (21850, 22900, 4300, 6200, 180.0, 2070, None, r"wall_stairs|stairs_01|foundation|border|wall_01|wall_fence", 2080),
    "PuertaPueblo": (17400, 18550, 4000, 6600, 180.0, 1480, None, r"wall_stairs|stairs_01|foundation|border|column_02|column_06"
                     r"|wall_bottom|floor_02|canopy_05|lantern", 1500),
    "CasaRoja1": (20580, 22000, 2500, 4320, -90.0, 1490, 40, r"border_03", 1478),
    "CasaRoja2": (20600, 22000, 5980, 7720, 180.0, 1490, 40, r"border_03", 1478),
    "CasaGris1": (20400, 22000, 750, 2560, "180", 1490, 40, "", 1478),
    "CasaGris2": (18150, 19800, 2300, 4100, -90.0, 1490, 40, r"column_02|column_06|wall_bottom|floor_02|border", 1478),
    "CasaGris3": (18150, 19850, 6450, 8300, 0.0, 1490, 40, r"column_06|border_03", 1478),
    "CasaGrande": (19050, 21550, 8300, 10400, 90.0, 1490, 40, r"border_03", 1478),
    "Torre": (18900, 20150, -500, 750, 0.0, 1000, None, r"column_06|wall_stairs", 1000),
    "Paja1": (14500, 16550, 6350, 7950, "180", 1000, 30, r"bridge|fence|flower_box|beam_01", 1000),
    "Paja2": (12600, 13450, -2500, -1500, "180", 1000, None, r"fence", 900),
    "TorreMuralla": (29000, 29800, -650, 150, 0.0, 2080, None, "", 2090),
    "Muralla": (27900, 29100, -650, 150, 0.0, 2080, None, "", 2090),
}


def giro_de(piezas):
    """Edificios girados en la muestra: el giro mas repetido de sus paredes."""
    c = {}
    for a in piezas:
        if "SM_wall" in a.static_mesh_component.static_mesh.get_name():
            g = round(a.get_actor_rotation().yaw % 90.0, 1)
            c[g] = c.get(g, 0) + 1
    return -max(c, key=c.get) if c else 0.0


def preparar_materiales(mats):
    MEL = unreal.MaterialEditingLibrary
    for m in mats:
        b = m
        while isinstance(b, unreal.MaterialInstance):
            b = b.get_editor_property("parent")
        if not isinstance(b, unreal.Material):
            continue
        for p in ("used_with_nanite", "used_with_instanced_static_meshes"):
            if not b.get_editor_property(p):
                b.set_editor_property(p, True)
                MEL.recompile_material(b)
                EAL.save_loaded_asset(b, only_if_is_dirty=False)


def main():
    args = hc.argumentos()
    if not EAL.does_asset_exist(MUESTRA):
        hc.error("Falta el pack Stylized Eastern Village (mira docs/PacksFab.md)")
        return
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MUESTRA)
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    todos = [a for a in hc.actores().get_all_level_actors()
             if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh]
    centros = {a: a.get_actor_bounds(False) for a in todos}
    medidas, mats = {}, set()
    if os.path.exists(MEDIDAS):
        with open(MEDIDAS) as f:
            medidas = json.load(f)
    piedra = EAL.load_asset("/Game/Asian_Village/materials/building_materials/MI_brick_01_Inst")
    if not piedra:
        piedra = next(m for a in todos for m in a.static_mesh_component.get_materials() if m and m.get_name() == "MI_brick_01_Inst")
    cubo = EAL.load_asset("/Engine/BasicShapes/Cube")
    for nombre, (x0, x1, y0, y1, giro, suelo, zoc, quitar, zmin) in EDIFICIOS.items():
        if args.get("solo") and nombre not in args["solo"]:
            continue
        piezas = []
        for a in todos:
            c, e = centros[a]
            if c.x - e.x < x0 - 150 or c.x + e.x > x1 + 150 or c.y - e.y < y0 - 150 or c.y + e.y > y1 + 150:
                if not nombre.startswith("Muralla"):
                    continue    # suelos enormes de la plaza que solo tocan el edificio
            n = a.static_mesh_component.static_mesh.get_name()
            if x0 < c.x < x1 and y0 < c.y < y1 and c.z >= zmin and not re.search(FUERA, n) and not (quitar and re.search(quitar, n)):
                piezas.append(a)
        g = giro_de(piezas) + float(giro) if isinstance(giro, str) else giro
        rot = unreal.Transform(unreal.Vector(0, 0, 0), unreal.Rotator(roll=0, pitch=0, yaw=g), unreal.Vector(1, 1, 1))
        copias = []
        for a in piezas:
            t = unreal.MathLibrary.compose_transforms(a.static_mesh_component.get_world_transform(), rot)
            c = hc.actores().spawn_actor_from_class(unreal.StaticMeshActor, t.translation)
            comp = c.static_mesh_component
            comp.set_mobility(unreal.ComponentMobility.MOVABLE)
            comp.set_static_mesh(a.static_mesh_component.static_mesh)
            for i, m in enumerate(a.static_mesh_component.get_materials()):
                comp.set_material(i, m)
                if m:
                    mats.add(m)
            c.set_actor_transform(t, False, False)
            copias.append(c)
        # Centro y medidas con el giro ya puesto
        lo, hi = [1e9] * 3, [-1e9] * 3
        for c in copias:
            o, e = c.get_actor_bounds(False)
            for i, k in enumerate("xyz"):
                lo[i] = min(lo[i], getattr(o, k) - getattr(e, k))
                hi[i] = max(hi[i], getattr(o, k) + getattr(e, k))
        # Planta de las paredes (sin aleros), para el zocalo
        pl, ph = [1e9] * 2, [-1e9] * 2
        for c in copias:
            if re.search(r"SM_(wall|foundation|wooden_beam_01)", c.static_mesh_component.static_mesh.get_name()):
                o, e = c.get_actor_bounds(False)
                if o.z - e.z < suelo + 250:
                    for i, k in enumerate("xy"):
                        pl[i] = min(pl[i], getattr(o, k) - getattr(e, k))
                        ph[i] = max(ph[i], getattr(o, k) + getattr(e, k))
        if pl[0] > ph[0]:
            pl, ph = lo[:2], hi[:2]
        cx, cy = (pl[0] + ph[0]) / 2, (pl[1] + ph[1]) / 2
        for c in copias:
            p = c.get_actor_location()
            c.set_actor_location(unreal.Vector(p.x - cx, p.y - cy, p.z - suelo), False, False)
        if zoc is not None:
            z = hc.actores().spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, -151))
            z.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            z.static_mesh_component.set_static_mesh(cubo)
            z.static_mesh_component.set_material(0, piedra)
            z.set_actor_scale3d(unreal.Vector((ph[0] - pl[0] + 2 * zoc) / 100, (ph[1] - pl[1] + 2 * zoc) / 100, 3.0))
            copias.append(z)
        ruta = "%s/SM_Pagoda_%s" % (CARPETA, nombre)
        if EAL.does_asset_exist(ruta):
            EAL.delete_asset(ruta)
        op = unreal.MergeStaticMeshActorsOptions()
        op.destroy_source_actors, op.spawn_merged_actor, op.base_package_name = True, False, ruta.replace("/SM_", "/")  # Unreal anade "SM_"
        aj = op.mesh_merging_settings
        aj.set_editor_property("pivot_type", unreal.MeshMergePivotType.WORLD_ORIGIN)
        aj.set_editor_property("merge_physics_data", False)
        aj.set_editor_property("merge_materials", False)
        aj.set_editor_property("lod_selection_type", unreal.MeshLODSelectionType.SPECIFIC_LOD)
        aj.set_editor_property("specific_lod", 0)
        aj.set_editor_property("generate_light_map_uv", False)
        op.mesh_merging_settings = aj
        sme.merge_static_mesh_actors(copias, op)
        for c in copias:
            try:
                hc.actores().destroy_actor(c)
            except Exception:  # noqa: BLE001 - ya borrado al unir
                pass
        sm = EAL.load_asset(ruta)
        if not sm:
            hc.error("No se pudo crear " + ruta)
            continue
        na = sm.get_editor_property("nanite_settings")
        na.enabled = True
        sm.set_editor_property("nanite_settings", na)
        sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_loaded_asset(sm, only_if_is_dirty=False)
        b = sm.get_bounding_box()
        medidas[nombre] = dict(min=[b.min.x, b.min.y, b.min.z], max=[b.max.x, b.max.y, b.max.z],
                               planta=[pl[0] - cx, pl[1] - cy, ph[0] - cx, ph[1] - cy])
        hc.informar("%s: %d piezas, %d triangulos, %d materiales, %.0f x %.0f x %.0f m" % (
            nombre, len(piezas), sm.get_num_triangles(0), len(sm.static_materials), (b.max.x - b.min.x) / 100,
            (b.max.y - b.min.y) / 100, b.max.z / 100))
    preparar_materiales(mats | {piedra})
    os.makedirs(os.path.dirname(MEDIDAS), exist_ok=True)
    with open(MEDIDAS, "w") as f:
        json.dump(medidas, f, indent=1)


main()
hc.terminar()
