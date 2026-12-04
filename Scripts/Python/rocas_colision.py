"""Choques de las rocas y piedras de Poly Haven (para no atravesarlas y poder empujar las pequenas).

Pone a cada malla de roca una forma de choque simple (envolvente convexa) si no tiene ninguna.
Hace falta para chocar con ellas y para que las piedras sueltas del dispersor (ADispersorSuelo) tengan fisica.
Cesped de Fab (Quixel): su ultimo nivel de detalle es un "billboard" (un carton plano) que sale mas oscuro;
al cambiar a el de lejos, parecia que el cesped oscuro desaparecia y volvia a salir. Se quita ese nivel.
(Ejecutar SIN -Modo Commandlet: en modo commandlet no se pueden contar ni quitar los niveles de detalle.)

Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/rocas_colision.py -Modo Commandlet
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402

EAL = unreal.EditorAssetLibrary
ROCAS = ["rock_09", "rock_07", "rock_moss_set_01", "rock_moss_set_02", "boulder_01", "namaqualand_boulder_02",
         "namaqualand_boulder_04", "rock_face_01", "rock_face_02", "stone_01"]


def libreria():
    return unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) or unreal.EditorStaticMeshLibrary


def main():
    smes = libreria()
    hechas = 0
    for ident in ROCAS:
        for malla in hc.mallas_en_carpeta("/Game/Assets/PolyHaven/" + ident):
            cuerpo = malla.get_editor_property("body_setup")
            geo = cuerpo.get_editor_property("agg_geom") if cuerpo else None
            n = 0
            if geo:
                n = (len(geo.get_editor_property("convex_elems")) + len(geo.get_editor_property("box_elems"))
                     + len(geo.get_editor_property("sphere_elems")) + len(geo.get_editor_property("sphyl_elems")))
            if n == 0:
                ok = smes.set_convex_decomposition_collisions(malla, 1, 32, 100000)
                if cuerpo:
                    cuerpo.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
                EAL.save_loaded_asset(malla)
                hechas += 1
                hc.informar("  %-34s choque convexo anadido (%s)" % (malla.get_name(), ok))
            else:
                hc.informar("  %-34s ya tenia %d formas de choque" % (malla.get_name(), n))
    hc.informar("Rocas con choque nuevo: %d" % hechas)

    # Informe del cesped de Fab
    for carpeta in ("/Game/Fab", "/Game/Megascans", "/Game/Assets/Fab"):
        if not EAL.does_directory_exist(carpeta):
            continue
        for ruta in EAL.list_assets(carpeta, recursive=True, include_folder=False):
            r = ruta.lower()
            if "grass" not in r or str(EAL.find_asset_data(ruta).asset_class_path.asset_name) != "StaticMesh":
                continue
            m = EAL.load_asset(ruta)
            nan = m.get_editor_property("nanite_settings").enabled
            lods = smes.get_lod_count(m)
            nombres_mat = [str(s.get_editor_property("material_interface").get_name()) for s in m.get_editor_property("static_materials")
                           if s.get_editor_property("material_interface")]
            # El ultimo nivel de detalle es un carton plano (billboard) de otro color: se cambia por una copia
            # del nivel anterior (de lejos lo esconde igualmente la distancia maxima del cesped)
            if (lods > 2 and any("billboard" in n.lower() for n in nombres_mat)
                    and smes.get_number_verts(m, lods - 1) != smes.get_number_verts(m, lods - 2)):
                r = smes.set_lod_from_static_mesh(m, lods - 1, m, lods - 2, True)
                EAL.save_loaded_asset(m)
                hc.informar("  %s: carton plano (billboard) cambiado por el nivel %d (%s)" % (m.get_name(), lods - 2, r))
            tris = [smes.get_number_verts(m, i) for i in range(lods)]
            mats = [str(s.get_editor_property("material_interface").get_name()) if s.get_editor_property("material_interface") else "-"
                    for s in m.get_editor_property("static_materials")]
            hc.informar("  CESPED %s nanite=%s lods=%d verts=%s mats=%s" % (m.get_name(), nan, lods, tris, mats))


main()
hc.terminar()
