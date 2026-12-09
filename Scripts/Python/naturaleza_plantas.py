"""Plantas, setas, raices, troncos e insectos de cada bioma: rellena DA_Naturaleza (lo usa un segundo ADispersorSuelo).

Cada linea de VARIEDADES dice donde vive (biomas con su peso), en que suelo, si crece en corros, si necesita agua y cuanto se ve.
Modelos: Poly Haven (CC0, en Git) y Megascans ya instalados desde Fab (no van en Git: si faltan, esa planta no sale).
Las plantas usan M_PlantaViva (viento, se apartan al pasar, se mojan) sin tocar los modelos originales.

Antes: naturaleza_materiales.py e importar_assets.py con las carpetas nuevas de Poly Haven.
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/naturaleza_plantas.py
"""

import os
import re
import sys

import unreal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402
from naturaleza_comun import DATOS, EAL, HERR, MALLAS, MATERIALES, RAIZ, activo, biomas, instancia  # noqa: E402

MS = "/Game/Megascans/3D_Plants/"
PH = "/Game/Assets/PolyHaven/"
# Solo se preparan (LOD, texturas) los modelos bajados para esto. Los demas los usan tambien los arboles o van con bloqueo: no se tocan.
PROPIOS = {"anthurium_botany_01", "bark_debris_01", "calathea_orbifolia_01", "cheiridopsis_succulent", "crystalline_iceplant", "dry_branches_medium_01",
           "flower_gazania", "flower_heliophila", "flower_stinkkruid", "moss_01", "nettle_plant", "periwinkle_plant", "root_cluster_01", "shrub_sorrel_01",
           "tree_stump_02"}
HIERBA, BOSQUE, CAMPO, TODO, ARENA, ROCA = (1, 0.2, 0, 0), (0.35, 1, 0, 0), (1, 1, 0, 0), (-1, 0, 0, 0), (0.1, 0.1, 1, 0.5), (0.3, 0.2, 0.3, 1)
TEMPLADO = dict(bosque_este=1, cerezos=1, pradera_este=0.6, colgante=0.8)
HUMEDO = dict(jungla=1, pantano=0.8, colgante=0.6)

# mide = alto en cm del modelo mas alto de la especie (los demas, en proporcion); si no, esc = escala tal cual
# nombre: origen, densidad por m2, suelo, biomas y lo demas (valores por defecto en DEFECTO)
DEFECTO = dict(grupo=0, esc=(0.8, 1.3), corro=0, ocupa=0.4, agua=0, altura=(60, 1e6), dist=4500, sombra=False, solido=False, elevar=(0, 0), hundir=1.0,
               inclinar=0.5, normal=0.78, filtro="", planta=True, tinte=None, vivo=1.0, flexible=1.0, max=99, rugosidad=0.75, altos=False, mide=None)
VARIEDADES = {
    # --- Bosques: helechos, sotobosque y suelo ---
    "helecho": dict(de=MS + "PricklyShieldFern", dens=0.35, suelo=BOSQUE, b=dict(bosque_este=1, cerezos=0.7, colgante=1, pinar=0.35, jungla=0.8, pantano=0.4),
                    corro=1400, ocupa=0.45, esc=(0.7, 1.4), dist=5500),
    "helecho_cuero": dict(de=MS + "LeatherleafFern", dens=0.22, suelo=BOSQUE, b=dict(bosque_este=0.8, colgante=1, jungla=1), corro=1100, ocupa=0.35, dist=5000),
    "helecho_claro": dict(de=PH + "fern_02", dens=0.14, suelo=BOSQUE, b=dict(bosque_este=0.6, pinar=0.5, taiga=0.3, cerezos=0.5), corro=1800, ocupa=0.4, dist=5000),
    "lirio_valle": dict(de=MS + "LilyOfTheValley", dens=1.0, suelo=BOSQUE, b=dict(bosque_este=1, cerezos=1, colgante=0.5), corro=700, ocupa=0.22, dist=3200),
    "hiedra_suelo": dict(de=MS + "CreeperIvy", dens=0.25, suelo=BOSQUE, b=dict(bosque_este=0.8, colgante=1, jungla=0.6), corro=900, ocupa=0.3, dist=3500, inclinar=1, max=4),
    "vincapervinca": dict(mide=(22, 38), de=PH + "periwinkle_plant", dens=0.5, suelo=BOSQUE, b=dict(bosque_este=0.8, cerezos=1, colgante=0.4), corro=800, ocupa=0.25, dist=3500),
    "ortiga": dict(mide=(60, 100), de=PH + "nettle_plant", dens=0.5, suelo=CAMPO, b=dict(bosque_este=0.8, pradera_este=0.4, cerezos=0.4, pantano=0.6), corro=600, ocupa=0.2, dist=3500, esc=(1.5, 2.8)),
    "acedera": dict(mide=(18, 32), de=PH + "shrub_sorrel_01", dens=1.6, suelo=CAMPO, b=TEMPLADO, corro=500, ocupa=0.3, dist=2500, esc=(1.0, 1.8)),
    "trebol": dict(de=MS + "KidneyWeed", dens=0.9, suelo=CAMPO, b=dict(bosque_este=0.8, pradera_este=0.8, cerezos=0.8, llanura_oeste=0.4, islas=0.5), corro=600, ocupa=0.35, dist=2800,
                   inclinar=1, max=5),
    "seta": dict(mide=(8, 18), de="/Game/MS/3D/White_Button_Mushroom_pdww2", dens=0.5, suelo=BOSQUE, b=dict(bosque_este=1, pinar=0.8, cerezos=0.6, colgante=0.6, bosque_muerto=0.6, pantano=0.5), corro=350,
                 ocupa=0.14, dist=2200, planta=False, esc=(1.0, 2.2)),
    "ramas_secas": dict(de=PH + "dry_branches_medium_01", dens=0.025, suelo=(0.15, 1, 0.1, 0), b=dict(bosque_este=1, pinar=1, taiga=0.6, cerezos=0.5, colgante=0.6, bosque_muerto=1.6, jungla=0.6),
                        dist=5500, planta=False, inclinar=1, hundir=0),
    "corteza": dict(de=PH + "bark_debris_01", dens=0.06, suelo=(0.05, 1, 0, 0), b=dict(bosque_este=1, pinar=1, taiga=0.5, colgante=0.6, bosque_muerto=1), dist=2500, planta=False, inclinar=1, max=3),
    # --- Praderas: flores en corros de un solo color ---
    "gazania": dict(mide=(18, 30), de=PH + "flower_gazania", dens=1.65, suelo=HIERBA, b=dict(pradera_este=1, sabana=0.5, islas=1, llanura_oeste=0.6), corro=1500, ocupa=0.2, dist=5000),
    "flor_blanca": dict(mide=(25, 42), de=PH + "flower_stinkkruid", dens=1.96, suelo=HIERBA, b=dict(pradera_este=1, llanura_oeste=1, cerezos=0.8, islas=0.7, montana_oeste=0.6), corro=1700, ocupa=0.22, dist=5000,
                        esc=(1.1, 1.9)),
    "flor_azul": dict(de=PH + "flower_heliophila", dens=0.8, suelo=HIERBA, b=dict(pradera_este=0.9, llanura_oeste=0.8, cerezos=1, montana_oeste=0.8, islas=0.5), corro=1600, ocupa=0.2, dist=5000),
    "flor_amarilla": dict(mide=(25, 40), de=PH + "flower_empodium", dens=1.28, suelo=HIERBA, b=dict(pradera_este=0.8, llanura_oeste=0.8, sabana=0.6, islas=0.8, bosque_este=0.5), corro=1200, ocupa=0.2, dist=4200,
                          filtro="_LOD0"),
    # --- Sabana, desierto y canon ---
    "paja": dict(mide=(60, 110), de=MS + "ThatchingGrass", dens=0.35, suelo=(1, 0.6, 0.15, 0.1), b=dict(sabana=1, llanura_oeste=0.35, canon=0.35, bosque_muerto=0.4), corro=2200, ocupa=0.5, dist=7000, max=5, altos=True,
                 esc=(0.8, 1.3)),
    "mata_seca": dict(de=MS + "DryPlant", dens=0.07, suelo=TODO, b=dict(desierto=0.35, canon=1, sabana=0.5, bosque_muerto=1.3, volcanico=0.3), corro=1800, ocupa=0.4, dist=5500, max=5, altos=True),
    "espino": dict(de=MS + "DeadFinish", dens=0.02, suelo=TODO, b=dict(desierto=0.4, canon=1, sabana=0.8, bosque_muerto=1), corro=2500, ocupa=0.4, grupo=1, dist=11000, max=5, altos=True, sombra=True),
    "suculenta": dict(de=PH + "cheiridopsis_succulent", dens=0.08, suelo=TODO, b=dict(desierto=0.6, canon=1), corro=900, ocupa=0.22, dist=3500, flexible=0.05, max=4),
    "planta_hielo": dict(mide=(10, 18), de=PH + "crystalline_iceplant", dens=0.22, suelo=TODO, b=dict(desierto=0.5, canon=0.7, islas=0.4), corro=900, ocupa=0.2, dist=3500, flexible=0.05, inclinar=1),
    # --- Jungla y pantano ---
    "palma_areca": dict(de=MS + "ArecaPalm", dens=0.012, suelo=BOSQUE, b=dict(jungla=1, islas=0.3, colgante=0.3), grupo=1, corro=2500, ocupa=0.5, dist=13000, sombra=True, esc=(0.9, 1.7)),
    "palma_gato": dict(de=MS + "CatPalm", dens=0.016, suelo=BOSQUE, b=dict(jungla=1, pantano=0.5, colgante=0.4), grupo=1, corro=2000, ocupa=0.5, dist=12000, sombra=True, esc=(0.9, 1.6)),
    "palma_tropical": dict(de=MS + "TropicalPalm", dens=0.006, suelo=BOSQUE, b=dict(jungla=1, islas=0.5), grupo=1, corro=3000, ocupa=0.5, dist=14000, sombra=True, esc=(1.0, 1.8)),
    "hoja_grande": dict(de=MS + "Diefenbachia", dens=0.14, suelo=BOSQUE, b=dict(jungla=1, colgante=0.5, pantano=0.4), corro=900, ocupa=0.4, dist=4500),
    "calatea": dict(de=PH + "calathea_orbifolia_01", dens=0.16, suelo=BOSQUE, b=dict(jungla=1, colgante=0.4), corro=800, ocupa=0.35, dist=4000, esc=(1.0, 1.8)),
    "anturio": dict(de=PH + "anthurium_botany_01", dens=0.10, suelo=BOSQUE, b=dict(jungla=1, colgante=0.4, pantano=0.3), corro=900, ocupa=0.35, dist=4500, esc=(1.0, 1.7)),
    "begonia": dict(de=MS + "AngelWingBegonia", dens=0.12, suelo=BOSQUE, b=dict(jungla=1, colgante=0.7), corro=700, ocupa=0.3, dist=3800, max=4),
    "coleo": dict(mide=(30, 50), de=MS + "CommonColeus", dens=0.10, suelo=BOSQUE, b=dict(jungla=0.8, colgante=1), corro=600, ocupa=0.22, dist=3800),
    # --- Orillas: juncos altos dentro y al lado del agua ---
    "junco": dict(mide=(90, 160), de=MS + "ThatchingGrass", dens=1.5, suelo=TODO, b=dict(pantano=1, bosque_este=1, pradera_este=1, cerezos=1, llanura_oeste=1, sabana=0.9, islas=0.6, jungla=0.9, montana_oeste=0.6),
                  agua=0.75, altura=(-55, 70), corro=1500, ocupa=0.36, dist=7000, esc=(1.1, 1.8), tinte=(0.75, 1.0, 0.6), max=5, altos=True),
    # --- Troncos, tocones y raices ---
    "tronco": dict(de=PH + "dead_tree_trunk_02", dens=0.0011, suelo=(0.12, 1, 0, 0), b=dict(bosque_este=1, cerezos=0.5, colgante=0.8, jungla=0.8, pantano=1, pinar=0.8, bosque_muerto=1.3), grupo=1,
                   filtro="_LOD0", dist=16000, planta=False, solido=True, sombra=True, inclinar=1, hundir=12, esc=(0.9, 1.6)),
    "tocon": dict(de=PH + "tree_stump_02", dens=0.0009, suelo=(0.12, 1, 0, 0), b=dict(bosque_este=1, pinar=1, taiga=0.7, cerezos=0.4, bosque_muerto=1.2), grupo=1, dist=12000, planta=False,
                  solido=True, sombra=True, hundir=5, esc=(0.8, 1.3)),
    "raices": dict(de=PH + "root_cluster_01", dens=0.0008, suelo=BOSQUE, b=dict(pantano=2, jungla=1, colgante=0.8, bosque_este=0.5), grupo=1, dist=12000, planta=False, solido=True, sombra=True,
                   hundir=20, inclinar=0.9),
    # --- Insectos (M_Insecto): vuelan alrededor de su sitio; de dia o de noche ---
    "mariposa": dict(de=MALLAS + "/SM_Mariposa", dens=0.006, suelo=CAMPO, b=dict(pradera_este=1, cerezos=1, bosque_este=0.6, llanura_oeste=0.8, islas=1, colgante=0.7, jungla=0.8, sabana=0.3), corro=1800,
                     ocupa=0.45, elevar=(50, 150), dist=2800, planta=False, esc=(0.9, 1.5)),
    "abeja": dict(de=MALLAS + "/SM_Abeja", dens=0.010, suelo=HIERBA, b=dict(pradera_este=1, cerezos=1, llanura_oeste=0.8, islas=0.6), corro=1500, ocupa=0.3, elevar=(25, 90), dist=1200, planta=False),
    "libelula": dict(de=MALLAS + "/SM_Libelula", dens=0.012, suelo=TODO, b=dict(pantano=1, bosque_este=1, pradera_este=1, cerezos=1, llanura_oeste=0.7, jungla=1, islas=0.5), agua=0.8,
                     altura=(-200, 120), elevar=(45, 160), dist=2800, planta=False),
    "luciernaga": dict(de=MALLAS + "/SM_Luciernaga", dens=0.035, suelo=TODO, b=dict(bosque_este=1, cerezos=1, pantano=1.2, colgante=1, jungla=0.8, pradera_este=0.4), corro=2000, ocupa=0.5,
                       elevar=(40, 220), dist=6000, planta=False),
}


def mallas(v):
    if EAL.does_asset_exist(v["de"]):
        return [EAL.load_asset(v["de"])]
    ident = v["de"].rsplit("/", 1)[1]
    sal = []
    for m in hc.mallas_en_carpeta(v["de"]):
        n = m.get_name()
        if re.search(r"_LOD[1-9]", n) or (n == ident and len(hc.mallas_en_carpeta(v["de"])) > 1) or v["filtro"] not in n:
            continue
        sal.append(m)
    sal.sort(key=lambda m: m.get_name())
    if v["altos"]:                                                  # solo los mas altos (los packs traen tambien trocitos sueltos)
        return sorted(sal, key=lambda m: -m.get_bounding_box().max.z)[:v["max"]]
    paso = max(1.0, len(sal) / float(v["max"]))                     # si hay muchas, se eligen repartidas
    return [sal[int(i * paso)] for i in range(min(len(sal), v["max"]))]


def tex(ruta, disco=None):
    if not EAL.does_asset_exist(ruta) and disco and os.path.exists(disco):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.automated, t.replace_existing, t.save = disco, ruta.rsplit("/", 1)[0], True, True, True
        HERR.import_asset_tasks([t])
    return EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else None


def material(nombre, v, lista):
    """M_PlantaViva con las texturas de la planta. Poly Haven: color + recorte aparte; Megascans: el que traigan."""
    ident = v["de"].rsplit("/", 1)[1]
    recorte_lineal = False
    if v["de"].startswith(PH):
        disco = os.path.join(RAIZ, "SourceAssets", "PolyHaven", ident, "textures")
        color = tex("%s/%s_diff_1k" % (v["de"], ident), os.path.join(disco, ident + "_diff_1k.jpg"))
        corte = None
        for x in ("alpha", "opacity"):
            corte = corte or tex("%s/%s_%s_1k" % (v["de"], ident, x), os.path.join(disco, "%s_%s_1k.png" % (ident, x)))
        if corte and ident not in PROPIOS:
            copia = MATERIALES + "/T_" + corte.get_name()
            corte = EAL.load_asset(copia) if EAL.does_asset_exist(copia) else EAL.duplicate_asset(corte.get_path_name(), copia)
        if corte and not corte.get_editor_property("srgb"):
            corte.set_editor_property("srgb", True)
            EAL.save_loaded_asset(corte)
    else:
        color, corte = (tex("%s/T_%s_%s" % (v["de"], ident, x)) for x in "AO")
        recorte_lineal = True
    if not color:
        hc.informar("  (%s sin texturas sueltas: se queda con su material)" % nombre)
        return None
    alto = max(max(m.get_bounding_box().max.z for m in lista), 5.0)
    padre = EAL.load_asset(MATERIALES + ("/M_PlantaVivaA" if recorte_lineal else "/M_PlantaViva"))
    texturas = dict(Color=color)
    if corte:
        texturas["Recorte"] = corte
    return instancia("MI_Planta_" + nombre, padre, dict(Alto=alto, Flexible=v["flexible"], Viveza=v["vivo"], Rugosidad=v["rugosidad"]),
                     dict(Tinte=v["tinte"] or (1, 1, 1)), texturas)


def niveles(m):
    """Versiones mas ligeras para lejos, solo en los modelos de Poly Haven (los de Megascans ya las traen)."""
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) or unreal.EditorStaticMeshLibrary
    ns = m.get_editor_property("nanite_settings")
    cambia = False
    if ns.enabled:
        ns.enabled = False
        m.set_editor_property("nanite_settings", ns)
        cambia = True
    if sme.get_lod_count(m) < 3:
        tris = max(1, m.get_num_triangles(0))
        op = unreal.StaticMeshReductionOptions() if hasattr(unreal, "StaticMeshReductionOptions") else unreal.EditorScriptingMeshReductionOptions()
        op.set_editor_property("auto_compute_lod_screen_size", False)
        aj = []
        # El primer nivel tambien se aligera si el modelo es muy pesado para una planta repetida miles de veces
        for parte, pantalla in ((min(1.0, 6000.0 / tris), 1.0), (min(0.5, 1800.0 / tris), 0.16), (min(0.2, 500.0 / tris), 0.06)):
            r = unreal.StaticMeshReductionSettings() if hasattr(unreal, "StaticMeshReductionSettings") else unreal.EditorScriptingMeshReductionSettings()
            r.set_editor_property("percent_triangles", parte)
            r.set_editor_property("screen_size", pantalla)
            aj.append(r)
        op.set_editor_property("reduction_settings", aj)
        (sme.set_lods if hasattr(sme, "set_lods") else sme.set_lods_with_notification)(m, op)
        cambia = True
    if cambia:
        EAL.save_loaded_asset(m, only_if_is_dirty=False)


def main():
    ruta = DATOS + "/DA_Naturaleza"
    f = unreal.DataAssetFactory()
    f.set_editor_property("data_asset_class", unreal.DatosDispersion)
    da = activo(ruta, unreal.DatosDispersion, f)
    sal = []
    for nombre, propio in VARIEDADES.items():
        v = dict(DEFECTO, **propio)
        lista = mallas(v)
        if not lista:
            hc.informar("Aviso: sin modelos de %s (%s)" % (nombre, v["de"]))
            continue
        mi = material(nombre, v, lista) if v["planta"] else None
        tris = []
        alto_max = max(m.get_bounding_box().max.z - m.get_bounding_box().min.z for m in lista)
        for m in lista:
            esc = v["esc"] if not v["mide"] else (v["mide"][0] / alto_max, v["mide"][1] / alto_max)
            if v["de"].startswith(PH) and v["de"][len(PH):] in PROPIOS and not v["solido"]:
                niveles(m)
            tris.append(m.get_num_triangles(0))
            d = unreal.VariedadDispersa()
            for k, x in dict(malla=m, grupo=v["grupo"], densidad=v["dens"] / len(lista), capas=unreal.Vector4(*v["suelo"]), escala_min=esc[0], escala_max=esc[1],
                             hundir=v["hundir"], inclinar=v["inclinar"], normal_minima=v["normal"], distancia=float(v["dist"]), sombra=v["sombra"], natural=True,
                             biomas=biomas(**v["b"]), corro=float(v["corro"]), ocupa=v["ocupa"], agua=v["agua"], altura=unreal.Vector2D(*v["altura"]),
                             elevar=unreal.Vector2D(*v["elevar"]), solido=v["solido"]).items():
                d.set_editor_property(k, x)
            if mi:
                d.set_editor_property("material", mi)
            sal.append(d)
        caja = lista[0].get_bounding_box()
        hc.informar("%-15s %2d modelos, triangulos %s, alto %.0f cm, ancho %.0f cm" % (nombre, len(lista), tris, caja.max.z - caja.min.z, caja.max.x - caja.min.x))
    da.set_editor_property("variedades", sal)
    da.set_editor_property("tamano_trozo", unreal.Vector2D(2500.0, 4500.0))
    da.set_editor_property("radio", unreal.Vector2D(7500.0, 16500.0))
    da.set_editor_property("piedras", False)
    EAL.save_loaded_asset(da, only_if_is_dirty=False)
    hc.informar("DA_Naturaleza: %d variedades" % len(sal))


main()
hc.terminar()
