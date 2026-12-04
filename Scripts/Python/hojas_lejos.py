"""Que las hojas de los arboles no desaparezcan de lejos.

De lejos Unreal usa versiones pequenas (mipmaps) de la textura de transparencia de las hojas; en hojas finas
(jacaranda, acacias) la media sale casi transparente y la hoja deja de dibujarse: se quedaban las ramas peladas.
Con "Scale Mips for Alpha Coverage" Unreal ajusta cada version pequena para que tape lo mismo que la grande.

Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/hojas_lejos.py -Modo Commandlet
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402

EAL = unreal.EditorAssetLibrary
CORTE = 0.33
# La misma lista que AREA en arreglar_follaje.py
AREA = ("tree_small_02", "jacaranda_tree")  # el mismo que opacity_mask_clip_value del material de hojas (arreglar_follaje.py)


def main():
    n = 0
    for ruta in EAL.list_assets("/Game/Assets/PolyHaven", recursive=True, include_folder=False):
        nombre = ruta.rsplit("/", 1)[-1].lower()
        if "alpha" not in nombre or "Suelos" in ruta:
            continue
        if str(EAL.find_asset_data(ruta).asset_class_path.asset_name) != "Texture2D":
            continue
        t = EAL.load_asset(ruta)
        try:
            if t.get_editor_property("do_scale_mips_for_alpha_coverage"):
                continue
            t.set_editor_property("do_scale_mips_for_alpha_coverage", True)
            t.set_editor_property("alpha_coverage_thresholds", unreal.Vector4(CORTE, CORTE, CORTE, CORTE))
        except Exception as exc:  # noqa: BLE001
            hc.informar("  %s: no se pudo (%s)" % (ruta, exc))
            continue
        EAL.save_loaded_asset(t)
        n += 1
    hc.informar("Texturas de hojas con cobertura de lejos: %d" % n)

    # Nanite: estos arboles en modo voxel se quedaban pelados de lejos; "Preserve Area" conserva la copa
    m_n = 0
    for ident in AREA:
        for m in hc.mallas_en_carpeta("/Game/Assets/PolyHaven/" + ident):
            ajustes = m.get_editor_property("nanite_settings")
            if ajustes.get_editor_property("shape_preservation") == unreal.NaniteShapePreservation.PRESERVE_AREA:
                continue
            ajustes.set_editor_property("enabled", True)
            ajustes.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
            m.set_editor_property("nanite_settings", ajustes)
            EAL.save_loaded_asset(m)
            m_n += 1
    hc.informar("Arboles con copa que no se pierde de lejos (Nanite Preserve Area): %d" % m_n)



main()
hc.terminar()
