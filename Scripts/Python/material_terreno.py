"""Crea el material del terreno del Gran Continente con texturas reales de suelo (Poly Haven, CC0).

- Importa las texturas de SourceAssets/PolyHaven/<id>/textures (lista en SourceAssets/GranContinente/texturas_terreno.json,
  la crea Tools/descargar_texturas_terreno.py) y los pesos de las capas generado/T_Capas_{A,B,C}.png
  (Tools/generador_mapa/capas_material.py).
- Material /Game/GranContinente/Materiales/M_TerrenoCapas:
    * 9 capas de suelo mezcladas con los pesos del generador (hierba, bosque, roca, roca roja, ceniza, arena, barro, nieve, hielo);
    * roca en las pendientes fuertes;
    * cada textura se repite en coordenadas del mundo y, de lejos, se mezcla con una version 4 veces mas grande
      (para que no se vea la repeticion) y con el color de cada zona (T_GranContinente_ColorBiomas).
- Variantes por bioma (json "variantes"): dentro de una capa, en ciertos biomas se usa otra textura
  (hierba seca en la sabana, agujas de pino en el pinar...). Cuanto, lo dicen T_Capas_D/E/F.png.
- Ciudad de la pagoda (E1): losas, caminos de tierra y petalos caidos pintados en el propio terreno, segun la mascara
  generado/ciudades/T_PagodaSuelo.png (Tools/ciudad_pagoda_plano.py). {"solo_mascara": true} solo reimporta esa mascara.
- Asentamientos de los planos (aldea E5...): calles empedradas, caminos de tierra y patios pintados en el terreno, segun
  generado/ciudades/T_SueloPlano_<ID>.png (Tools/terreno_plano.py).
- Instancia MI_TerrenoCapas con la esquina real del landscape, asignada al landscape si hay uno abierto.

Argumentos (JSON, opcionales): {"asignar": false} no toca el landscape; {"reimportar": true} vuelve a importar las texturas.
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/material_terreno.py
"""

import glob
import json
import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
HERR = unreal.AssetToolsHelpers.get_asset_tools()
BASE = "/Game/GranContinente"
CARPETA_SUELOS = "/Game/Assets/PolyHaven/Suelos"
GEN = os.path.join(RAIZ, "SourceAssets", "GranContinente", "generado")
RUTA_MAPA = BASE + "/Mapas/L_GranContinente"
GRUPOS = {"A": ("Hierba", "SueloBosque", "Arena"), "B": ("Roca", "RocaRoja", "Nieve"), "C": ("Barro", "Ceniza", "Hielo")}
CANALES = ("R", "G", "B")
# Tamano (m) al que se repite cada textura: el real, pero sin pasar de estos limites
TAM_MIN, TAM_MAX = 6.0, 24.0
SHARED = unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS


def importar(origen, carpeta, nombre, srgb, normal=False, clamp=False, forzar=False):
    ruta = carpeta + "/" + nombre
    if forzar or not EAL.does_asset_exist(ruta):
        t = unreal.AssetImportTask()
        t.filename = origen
        t.destination_path = carpeta
        t.destination_name = nombre
        t.automated = True
        t.replace_existing = True
        t.save = False
        HERR.import_asset_tasks([t])
    tex = EAL.load_asset(ruta)
    if not tex:
        hc.error("No se pudo importar " + origen)
        return None
    tex.set_editor_property("srgb", srgb)
    if normal:
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    if clamp:
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    EAL.save_loaded_asset(tex)
    return tex


class Grafo:
    def __init__(self, mat):
        self.mat = mat
        self.y = 0

    def nodo(self, clase, x=-1500, y=None):
        if y is None:
            self.y += 120
            y = self.y
        return MEL.create_material_expression(self.mat, clase, x, y)

    def con(self, a, pin_a, b, pin_b):
        MEL.connect_material_expressions(a, pin_a, b, pin_b)

    def constante(self, v):
        e = self.nodo(unreal.MaterialExpressionConstant)
        e.set_editor_property("r", float(v))
        return e

    def constante3(self, v):
        e = self.nodo(unreal.MaterialExpressionConstant3Vector)
        e.set_editor_property("constant", unreal.LinearColor(v[0], v[1], v[2], 1.0))
        return e

    def constante2(self, v):
        e = self.nodo(unreal.MaterialExpressionConstant2Vector)
        e.set_editor_property("r", float(v[0]))
        e.set_editor_property("g", float(v[1]))
        return e

    def codigo(self, texto, salida, **entradas):
        ent = []
        for k in entradas:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", k)
            ent.append(ci)
        e = self.nodo(unreal.MaterialExpressionCustom)
        e.set_editor_property("inputs", ent)
        e.set_editor_property("output_type", getattr(unreal.CustomMaterialOutputType, "CMOT_FLOAT%d" % salida))
        e.set_editor_property("code", texto)
        for k, (n, pin) in entradas.items():
            if not MEL.connect_material_expressions(n, pin, e, k):
                raise RuntimeError("No se pudo conectar " + k)
        return e

    def escalar(self, nombre, v):
        e = self.nodo(unreal.MaterialExpressionScalarParameter)
        e.set_editor_property("parameter_name", nombre)
        e.set_editor_property("default_value", float(v))
        return e

    def vector(self, nombre, v):
        e = self.nodo(unreal.MaterialExpressionVectorParameter)
        e.set_editor_property("parameter_name", nombre)
        e.set_editor_property("default_value", unreal.LinearColor(*v))
        return e

    def op(self, clase, a, b, pin_a="", pin_b=""):
        e = self.nodo(clase)
        self.con(a, pin_a, e, "A")
        self.con(b, pin_b, e, "B")
        return e

    def mul(self, a, b, pin_a="", pin_b=""):
        return self.op(unreal.MaterialExpressionMultiply, a, b, pin_a, pin_b)

    def suma(self, a, b, pin_a="", pin_b=""):
        return self.op(unreal.MaterialExpressionAdd, a, b, pin_a, pin_b)

    def div(self, a, b, pin_a="", pin_b=""):
        return self.op(unreal.MaterialExpressionDivide, a, b, pin_a, pin_b)

    def resta(self, a, b, pin_a="", pin_b=""):
        return self.op(unreal.MaterialExpressionSubtract, a, b, pin_a, pin_b)

    def lerp(self, a, b, alfa, pin_a="", pin_b="", pin_alfa=""):
        e = self.nodo(unreal.MaterialExpressionLinearInterpolate)
        self.con(a, pin_a, e, "A")
        self.con(b, pin_b, e, "B")
        self.con(alfa, pin_alfa, e, "Alpha")
        return e

    def saturar(self, a, pin=""):
        e = self.nodo(unreal.MaterialExpressionSaturate)
        self.con(a, pin, e, "")
        return e

    def mascara(self, a, canales, pin=""):
        e = self.nodo(unreal.MaterialExpressionComponentMask)
        for c in "rgba":
            e.set_editor_property(c, c in canales)
        self.con(a, pin, e, "")
        return e

    def textura(self, tex, uv, tipo):
        e = self.nodo(unreal.MaterialExpressionTextureSample)
        e.set_editor_property("texture", tex)
        e.set_editor_property("sampler_type", tipo)
        e.set_editor_property("sampler_source", SHARED)
        self.con(uv, "", e, "UVs")
        return e

    def rampa(self, x, a, b, pin=""):
        """saturate((x - a) / (b - a))"""
        return self.saturar(self.div(self.resta(x, self.constante(a), pin), self.constante(b - a)))


def crear_material(cfg, texturas, pesos, color_biomas, tam_cm, lg=None, variantes=None, lava=None, pueblo=None, volcan=None):
    ruta = BASE + "/Materiales/M_TerrenoCapas"
    # Se borra y se crea de nuevo: delete_all_material_expressions deja el nodo del cesped
    # y con dos nodos de cesped el material no compila (el suelo sale a cuadros).
    if EAL.does_asset_exist(ruta) and not EAL.delete_asset(ruta):
        hc.error("No se pudo borrar %s para rehacerlo" % ruta)
    if EAL.does_asset_exist(ruta):
        mat = EAL.load_asset(ruta)
        MEL.delete_all_material_expressions(mat)
    else:
        mat = HERR.create_asset("M_TerrenoCapas", BASE + "/Materiales", unreal.Material, unreal.MaterialFactoryNew())
    g = Grafo(mat)
    COLOR = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
    LINEAL = unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    NORMAL = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL

    pos = g.nodo(unreal.MaterialExpressionWorldPosition)
    pos_xy = g.mascara(pos, "rg")
    # UV de todo el mapa (pesos de las capas y color de zona)
    esq = g.mascara(g.vector("Esquina", (-2500000.0, -1900000.0, 0.0, 0.0)), "rg")
    tam = g.mascara(g.vector("Tamano", (tam_cm[0], tam_cm[1], 0.0, 0.0)), "rg")
    uv_mapa = g.div(g.resta(pos_xy, esq), tam)
    # Distancia a la camara: cerca (detalle) / lejos (color de zona)
    prof = g.nodo(unreal.MaterialExpressionPixelDepth)
    lejos = g.rampa(prof, 30000.0, 300000.0)        # 300 m .. 3 km
    medio = g.rampa(prof, 1500.0, 8000.0)          # 15 m .. 80 m: entra la version grande de la textura
    cerca_normal = g.resta(g.constante(1.0), g.rampa(prof, 5000.0, 60000.0))

    # Pesos de las 9 capas
    t_pesos = {letra: g.textura(pesos[letra], uv_mapa, LINEAL) for letra in GRUPOS}
    peso = {}
    for letra, capas in GRUPOS.items():
        for c, canal in zip(capas, CANALES):
            peso[c] = (t_pesos[letra], canal)

    escala_grande = g.constante(1.0 / 4.3)
    # Manchas grandes (~90 m) para mezclar las dos escalas de cada textura: rompe la repeticion en rayas
    t_ruido = texturas["Roca"][0]
    ruido = g.mascara(g.textura(t_ruido, g.div(pos_xy, g.constante(9000.0)), COLOR), "g")
    manchas = g.rampa(ruido, 0.08, 0.22)
    mezcla_escalas = g.op(unreal.MaterialExpressionMax, medio, g.mul(manchas, g.constante(0.7)))
    color = normal = medio_color = None
    muestras_frac = {}
    for capa, (diff, nor) in texturas.items():
        if capa == "Pendiente":
            continue
        d = cfg["capas"][capa]
        tam_m = min(max(d["tamano_m"], TAM_MIN), TAM_MAX)
        uv = g.div(pos_xy, g.constante(tam_m * 100.0))
        c1 = g.textura(diff, uv, COLOR)
        c2 = g.textura(diff, g.mul(uv, escala_grande), COLOR)
        c = g.lerp(c1, c2, mezcla_escalas, "RGB", "RGB")
        n = g.textura(nor, uv, NORMAL)
        pin_n = "RGB"
        cm = g.constante3(d["color_medio"])
        # Variantes de esta capa: en sus biomas se cambia la textura (fraccion en T_Capas_D/E/F)
        for v_diff, v_nor, v_cfg, (tex_frac, canal_frac) in (variantes or {}).get(capa, []):
            nombre_frac = tex_frac.get_name()
            if nombre_frac not in muestras_frac:
                muestras_frac[nombre_frac] = g.textura(tex_frac, uv_mapa, LINEAL)
            t_frac = muestras_frac[nombre_frac]
            tam_v = min(max(v_cfg["tamano_m"], TAM_MIN), TAM_MAX)
            uv_v = g.div(pos_xy, g.constante(tam_v * 100.0))
            cv = g.lerp(g.textura(v_diff, uv_v, COLOR), g.textura(v_diff, g.mul(uv_v, escala_grande), COLOR),
                        mezcla_escalas, "RGB", "RGB")
            c = g.lerp(c, cv, t_frac, "", "", canal_frac)
            n = g.lerp(n, g.textura(v_nor, uv_v, NORMAL), t_frac, pin_n, "RGB", canal_frac)
            pin_n = ""
            cm = g.lerp(cm, g.constante3(v_cfg["color_medio"]), t_frac, "", "", canal_frac)
        if capa == "Nieve":
            # La nieve gris (0,47) con el sol calido del mapa se veia beige, como arena: mas blanca y algo azul.
            # Tambien su color medio, para que el color de zona no la vuelva a oscurecer.
            tono = g.vector("TonoNieve", (1.65, 1.85, 2.3, 1.0))
            c = g.mul(c, tono, "", "RGB")
            cm = g.mul(cm, tono, "", "RGB")
        nodo_peso, canal = peso[capa]
        wc = g.mul(c, nodo_peso, "", canal)
        wn = g.mul(n, nodo_peso, pin_n, canal)
        wm = g.mul(cm, nodo_peso, "", canal)
        color = wc if color is None else g.suma(color, wc)
        normal = wn if normal is None else g.suma(normal, wn)
        medio_color = wm if medio_color is None else g.suma(medio_color, wm)

    # Roca en las pendientes fuertes (desde ~32 grados, del todo a ~50)
    d = cfg["capas"]["Pendiente"]
    diff, nor = texturas["Pendiente"]
    nz = g.mascara(g.nodo(unreal.MaterialExpressionVertexNormalWS), "b")
    inclinacion = g.resta(g.constante(1.0), nz)
    w_pend = g.rampa(inclinacion, g_val("InicioPendiente", 0.15), g_val("FinPendiente", 0.36))
    tam_m = min(max(d["tamano_m"], TAM_MIN), TAM_MAX) * 2.0
    uv_p = g.div(pos_xy, g.constante(tam_m * 100.0))
    cp = g.lerp(g.textura(diff, uv_p, COLOR), g.textura(diff, g.mul(uv_p, escala_grande), COLOR), mezcla_escalas, "RGB", "RGB")
    vetas = g.textura(diff, g.div(pos_xy, g.constante(6000.0)), COLOR)  # la misma roca a 60 m: vetas grandes
    cp = g.mul(cp, g.mul(g.mascara(vetas, "g"), g.constante(1.0 / max(0.03, d["color_medio"][1]))))
    np_ = g.textura(nor, uv_p, NORMAL)
    # En las paredes casi verticales la textura vista desde arriba se estira en rayas: alli se proyecta
    # desde los lados (planos XZ e YZ), mezclando segun hacia donde mire la pared.
    normal_ws = g.nodo(unreal.MaterialExpressionVertexNormalWS)
    ax = g.nodo(unreal.MaterialExpressionAbs)
    g.con(g.mascara(normal_ws, "r"), "", ax, "")
    ay = g.nodo(unreal.MaterialExpressionAbs)
    g.con(g.mascara(normal_ws, "g"), "", ay, "")
    peso_y = g.rampa(g.div(ay, g.suma(g.suma(ax, ay), g.constante(0.001))), 0.3, 0.7)
    lado_m = tam_m * 100.0
    uv_xz = g.div(g.mascara(pos, "rb"), g.constante(lado_m))
    uv_yz = g.div(g.mascara(pos, "gb"), g.constante(lado_m))
    c_yz = g.textura(diff, uv_yz, COLOR)  # pared que mira hacia X
    c_xz = g.textura(diff, uv_xz, COLOR)  # pared que mira hacia Y
    c_lado = g.lerp(c_yz, c_xz, peso_y, "RGB", "RGB")
    c_lado = g.lerp(c_lado, g.textura(diff, g.mul(uv_xz, escala_grande), COLOR), g.mul(manchas, g.constante(0.4)), "", "RGB")
    vertical = g.rampa(inclinacion, 0.3, 0.6)
    cp = g.lerp(cp, c_lado, vertical)
    np_ = g.lerp(np_, g.constante3((0.0, 0.0, 1.0)), g.mul(vertical, g.constante(0.6)), "RGB", "")
    color = g.lerp(color, cp, w_pend)
    normal = g.lerp(normal, np_, w_pend, "", "RGB")
    medio_color = g.lerp(medio_color, g.constante3(d["color_medio"]), w_pend)

    # Color de la zona: detalle normalizado (media 1) x color del mapa, mas fuerte cuanto mas lejos
    zona = g.textura(color_biomas, uv_mapa, COLOR)
    tenido = g.mul(g.div(color, g.op(unreal.MaterialExpressionMax, medio_color, g.constante(0.02))), zona, "", "RGB")
    mezcla_cerca = g.escalar("ColorZonaCerca", 0.2)
    mezcla_lejos = g.escalar("ColorZonaLejos", 0.6)
    k = g.lerp(mezcla_cerca, mezcla_lejos, lejos)
    # En las paredes de roca manda el color de la propia roca (si no, las montanas parecen de plastico)
    k = g.mul(k, g.resta(g.constante(1.0), g.mul(w_pend, g.constante(0.85))))
    # Cordillera volcanica (mascara en un canal de T_Capas_F, Tools/suelo_cordillera.py): alli el suelo y la roca de las
    # laderas toman sobre todo el color de zona (basalto oscuro, oxido, azufre), con el relieve de su textura, en vez del
    # pardo de la tierra quemada y de la roca. Sin muestras de textura nuevas:
    # T_Capas_F ya se lee para las variantes y la lava.
    m_volcan = None
    if volcan:
        tex_v, canal_v = volcan
        if tex_v.get_name() not in muestras_frac:
            muestras_frac[tex_v.get_name()] = g.textura(tex_v, uv_mapa, LINEAL)
        m_volcan = g.mascara(muestras_frac[tex_v.get_name()], canal_v.lower())
        k_volcan = g.lerp(g.escalar("ColorZonaVolcanCerca", 0.92), g.escalar("ColorZonaVolcanLejos", 1.0), lejos)
        k = g.lerp(k, k_volcan, m_volcan)
    final = g.mul(g.lerp(color, tenido, k), g.escalar("Brillo", 1.0))
    rugosidad = g.escalar("Rugosidad", 0.9)

    # Cesped visto de lejos: el cesped de verdad (ADispersorSuelo) solo llega a ~90 m; mas alla el suelo toma su
    # color donde lo hay, para que las laderas lejanas se vean cubiertas (como en los juegos grandes).
    # Mismo peso que usa el dispersor para el cesped (Scripts/Python/dispersion_suelo.py): hierba 1, bosque 0,35,
    # arena 0,08, roca 0,3; sin pendientes fuertes.
    w_cesped = g.suma(g.suma(g.mascara(t_pesos["A"], "r"), g.mul(g.mascara(t_pesos["A"], "g"), g.constante(0.35))),
                      g.suma(g.mul(g.mascara(t_pesos["A"], "b"), g.constante(0.08)), g.mul(g.mascara(t_pesos["B"], "r"), g.constante(0.3))))
    w_cesped = g.mul(g.saturar(g.mul(w_cesped, g.constante(1.4))), g.resta(g.constante(1.0), w_pend))
    if m_volcan is not None:
        # En la cordillera solo hay cesped donde hay hierba de verdad (meseta de la aldea y faldas bajas)
        sin_hierba = g.resta(g.constante(1.0), g.saturar(g.mul(g.mascara(t_pesos["A"], "r"), g.constante(2.0))))
        w_cesped = g.mul(w_cesped, g.resta(g.constante(1.0), g.mul(m_volcan, sin_hierba)))
    # De cerca un poco (entre las matas se ve algo de suelo verdoso) y del todo desde ~90 m
    dist_cesped = g.lerp(g.escalar("CespedCerca", 0.3), g.escalar("CespedLejos", 0.85), g.rampa(prof, 3000.0, 9000.0))
    luz = g.mascara(g.div(color, g.op(unreal.MaterialExpressionMax, medio_color, g.constante(0.02))), "g")
    luz = g.lerp(g.constante(1.0), luz, g.constante(0.45))              # conserva algo de la textura (variacion)
    color_cesped = g.mul(g.vector("ColorCesped", (0.30, 0.36, 0.05, 1.0)), luz, "RGB", "")
    final = g.lerp(final, color_cesped, g.mul(w_cesped, dist_cesped))

    # Lava de los volcanes (mascara en un canal de T_Capas_F, Tools/lava_mapa.py): costra negra agrietada que
    # se mueve despacio cuesta abajo y lava fundida que brilla (y alumbra alrededor con Lumen).
    if lava:
        tex_lava, canal_lava = lava
        nombre_l = tex_lava.get_name()
        if nombre_l not in muestras_frac:
            muestras_frac[nombre_l] = g.textura(tex_lava, uv_mapa, LINEAL)
        m_lava = g.mascara(muestras_frac[nombre_l], canal_lava.lower())
        tiempo = g.nodo(unreal.MaterialExpressionTime)
        t_ruido_l = texturas["Roca"][0]
        mov1 = g.suma(g.div(pos_xy, g.constante(900.0)), g.mul(tiempo, g.constante(0.012)))
        mov2 = g.resta(g.div(pos_xy, g.constante(2300.0)), g.mul(tiempo, g.constante(0.007)))
        r1 = g.mascara(g.textura(t_ruido_l, mov1, COLOR), "g")
        r2 = g.mascara(g.textura(t_ruido_l, mov2, COLOR), "g")
        grietas = g.saturar(g.mul(g.resta(g.mul(r1, r2), g.constante(0.04)), g.constante(9.0)))
        grietas = g.resta(g.constante(1.0), grietas)                      # brilla entre las placas de costra
        fundida = g.rampa(m_lava, 0.9, 0.98)                              # lago del crater: todo fundido
        brillo_l = g.saturar(g.suma(g.mul(grietas, g.rampa(m_lava, 0.4, 0.75)), fundida))   # < 0,4: roca volcanica sin brillo
        pulso = g.suma(g.constante(0.85), g.mul(r2, g.constante(0.3)))
        emisivo = g.mul(g.mul(g.vector("ColorLava", (1.0, 0.22, 0.02, 1.0)), g.escalar("BrilloLava", 0.6), "RGB", ""),
                        g.mul(brillo_l, pulso))
        MEL.connect_material_property(emisivo, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        costra = g.constante3((0.025, 0.02, 0.018))
        final = g.lerp(final, costra, g.rampa(m_lava, 0.08, 0.3))
        rugosidad = g.lerp(rugosidad, g.constante(0.55), g.rampa(m_lava, 0.08, 0.3))
    # Ciudad de la pagoda: losas en el centro, caminos de tierra y petalos caidos bajo los cerezos
    if pueblo:
        uv_l = g.div(g.resta(pos_xy, g.suma(esq, g.constante2(pueblo["esquina_cm"]))), g.constante(pueblo["lado_cm"]))
        t_m = g.textura(pueblo["mascara"], uv_l, LINEAL)
        t_m.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS)
        # Las losas van alineadas con la calle principal (30 grados)
        giro = g.codigo("float2 q = P * %.3f; return float2(q.x * 0.866 + q.y * 0.5, -q.x * 0.5 + q.y * 0.866);" % (pueblo["lado_cm"] / 300.0), 2, P=(uv_l, ""))
        uv_t = g.div(pos_xy, g.constante(700.0))
        l_c, l_n = g.textura(pueblo["losa"][0], giro, COLOR), g.textura(pueblo["losa"][1], giro, NORMAL)
        t_c, t_n = g.textura(pueblo["tierra"][0], uv_t, COLOR), g.textura(pueblo["tierra"][1], uv_t, NORMAL)
        t_p = g.textura(pueblo["petalos"], g.div(pos_xy, g.constante(240.0)), COLOR)
        pesos_p = g.codigo("""
float l = dot(C, 0.333);
float losa = smoothstep(0.38, 0.62, M.r + (l - 0.28) * 0.5);
float tierra = smoothstep(0.25, 0.75, M.g + (0.18 - dot(T, 0.333)) * 1.2);
return float3(losa, tierra, saturate(A * smoothstep(0.1, 0.9, M.b) * 0.9));
""", 3, C=(l_c, "RGB"), T=(t_c, "RGB"), M=(t_m, "RGB"), A=(t_p, "A"))
        final = g.codigo("""
float3 c = lerp(F, T * float3(1.02, 0.90, 0.95), W.y);
c = lerp(c, lerp(dot(L, 0.333), L, 0.7) * 0.78, W.x);
return lerp(c, P * P * 0.9, W.z);
""", 3, F=(final, ""), T=(t_c, "RGB"), L=(l_c, "RGB"), P=(t_p, "RGB"), W=(pesos_p, ""))
        normal = g.codigo("float3 n = lerp(N, T, W.y); return lerp(n, L, W.x);", 3, N=(normal, ""), T=(t_n, "RGB"), L=(l_n, "RGB"), W=(pesos_p, ""))
    # Asentamientos de los planos (Tools/terreno_plano.py): calles empedradas, caminos de tierra y patios pintados
    for sp in suelos_planos():
        final, normal, rugosidad = pintar_plano(g, sp, pos_xy, esq, t_ruido, final, normal, rugosidad)
    MEL.connect_material_property(final, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Flores y piedras: flores en la hierba; piedras donde la textura tiene roca (hierba rocosa, roca, roca roja)
    if lg:
        plano_suelo = g.resta(g.constante(1.0), w_pend)
        pesos_tipo = {
            "Cesped": g.mul(g.mascara(t_pesos["A"], "r"), plano_suelo),
            "Piedras": g.saturar(g.suma(g.suma(g.mul(g.mascara(t_pesos["A"], "r"), g.constante(0.7)),
                                              g.mul(g.mascara(t_pesos["B"], "r"), g.constante(1.2))),
                                       g.suma(g.mul(g.mascara(t_pesos["B"], "g"), g.constante(0.8)),
                                              g.mul(w_pend, g.constante(0.5))))),
        }
        salida = g.nodo(unreal.MaterialExpressionLandscapeGrassOutput)
        entradas = []
        for nombre_tipo, tipo in lg.items():
            entrada = unreal.GrassInput()
            entrada.set_editor_property("name", nombre_tipo)
            entrada.set_editor_property("grass_type", tipo)
            entradas.append(entrada)
        salida.set_editor_property("grass_types", entradas)
        for nombre_tipo in lg:
            g.con(pesos_tipo[nombre_tipo], "", salida, nombre_tipo)

    plano = g.constante3((0.0, 0.0, 1.0))
    MEL.connect_material_property(g.lerp(plano, normal, cerca_normal), "", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(rugosidad, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    hc.informar("Material %s creado (%d nodos)" % (ruta, g.y // 120))
    return mat


# Plantas y piedras que Unreal pone solas cerca de la camara, segun el suelo (Poly Haven, CC0).
# (carpeta, trozos del nombre de las mallas, densidad por 10 x 10 m, empieza a desaparecer, desaparece (cm), escala, sombra)
# El cesped de matas (grass_bermuda_01) se quito: de cerca parecian trozos de poligono y de lejos puntos negros.
USAR_HIERBA_DEL_LANDSCAPE = False
TIPOS_SUELO = {
    "Cesped": [
        # Cesped realista de Quixel Megascans (Fab, gratis; cada PC lo anade una vez: Tools/assets_fab.json).
        # "fab:<texto>" busca las mallas de Fab cuya ruta contiene ese texto; si no estan, se salta.
        ("fab:wild_grass", ("",), 700.0, 2500, 5000, 0.9, 1.3, False),
        ("fab:grass_clump", ("",), 250.0, 3000, 6000, 0.9, 1.3, False),
        ("weed_plant_02", ("",), 10.0, 3000, 5000, 0.8, 1.3, False),
        ("dandelion_01", ("_LOD0",), 14.0, 2000, 4000, 0.9, 1.3, False),
        ("flower_ursinia", ("",), 12.0, 2000, 4000, 0.9, 1.3, False),
    ],
    # Piedras de verdad donde la textura tiene roca: pequenas, medio enterradas
    "Piedras": [
        ("rock_moss_set_01", ("_rock0",), 9.0, 5000, 8000, 0.25, 0.9, True),
        ("rock_moss_set_02", ("",), 6.0, 5000, 8000, 0.25, 0.9, True),
        ("rock_09", ("_LOD0",), 2.5, 7000, 11000, 0.12, 0.45, True),
        ("rock_07", ("_LOD0",), 2.5, 7000, 11000, 0.12, 0.45, True),
        ("namaqualand_boulder_02", ("",), 0.6, 9000, 14000, 0.15, 0.4, True),
    ],
}


def mallas_fab(texto):
    """Mallas de Fab/Megascans cuya ruta contiene el texto (Fab las deja en /Game/Fab, /Game/Megascans o,
    tras organizar_fab.py, en /Game/Assets/Fab)."""
    encontradas = []
    for carpeta in ("/Game/Fab", "/Game/Megascans", "/Game/Assets/Fab"):
        if not EAL.does_directory_exist(carpeta):
            continue
        for ruta in EAL.list_assets(carpeta, recursive=True, include_folder=False):
            if texto not in ruta.lower().replace(" ", "_"):
                continue
            datos = EAL.find_asset_data(ruta)
            if str(datos.asset_class_path.asset_name) == "StaticMesh":
                encontradas.append(EAL.load_asset(ruta))
    return encontradas


def crear_tipos_suelo():
    """Un LandscapeGrassType por tipo (LG_Cesped, LG_Piedras): Unreal los planta solo cerca de la camara."""
    tipos = {}
    for nombre_tipo, lista in TIPOS_SUELO.items():
        ruta = BASE + "/Materiales/LG_" + nombre_tipo
        lg = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else HERR.create_asset(
            "LG_" + nombre_tipo, BASE + "/Materiales", unreal.LandscapeGrassType, None)
        if not lg:
            hc.error("No se pudo crear LG_" + nombre_tipo)
            continue
        variedades = []
        for ident, trozos, densidad, ini, fin, esc0, esc1, sombra in lista:
            if ident.startswith("fab:"):
                mallas = mallas_fab(ident[4:])
            else:
                mallas = [m for m in hc.mallas_en_carpeta("/Game/Assets/PolyHaven/" + ident)
                          if not any(x in m.get_name() for x in ("_LOD1", "_LOD2", "_LOD3"))
                          and m.get_name() != ident  # la malla con todas las piezas juntas no
                          and any(t in m.get_name() for t in trozos)]
            if not mallas:
                hc.informar("Aviso: sin malla de %s (ejecuta Tools/PrepararArboles.ps1)" % ident)
                continue
            for m in mallas:
                v = unreal.GrassVariety()
                v.set_editor_property("grass_mesh", m)
                v.set_editor_property("grass_density", unreal.PerPlatformFloat(densidad / len(mallas)))
                v.set_editor_property("start_cull_distance", unreal.PerPlatformInt(ini))
                v.set_editor_property("end_cull_distance", unreal.PerPlatformInt(fin))
                v.set_editor_property("scale_x", unreal.FloatInterval(esc0, esc1))
                v.set_editor_property("random_rotation", True)
                v.set_editor_property("align_to_surface", True)
                v.set_editor_property("use_grid", False)
                for prop, valor in (("cast_dynamic_shadow", sombra),
                                    ("z_offset", unreal.FloatInterval(-12.0, -2.0) if nombre_tipo == "Piedras" else None)):
                    if valor is None:
                        continue
                    try:
                        v.set_editor_property(prop, valor)
                    except Exception:  # noqa: BLE001
                        pass
                variedades.append(v)
        lg.set_editor_property("grass_varieties", variedades)
        EAL.save_loaded_asset(lg)
        hc.informar("LG_%s: %d variedades" % (nombre_tipo, len(variedades)))
        tipos[nombre_tipo] = lg
    return tipos


def losas():
    ph = os.path.join(RAIZ, "SourceAssets", "PolyHaven", "rock_tile_floor", "textures", "rock_tile_floor")
    return (importar(ph + "_diff_2k.jpg", CARPETA_SUELOS, "T_rock_tile_floor_diff", True),
            importar(ph + "_nor_gl_2k.jpg", CARPETA_SUELOS, "T_rock_tile_floor_nor", False, normal=True))


def suelo_pueblo():
    """Mascara y texturas de la Ciudad de la pagoda (None si falta la mascara y tampoco esta importada)."""
    carpeta, nombre = BASE + "/Texturas", "T_PagodaSuelo"
    png = os.path.join(GEN, "ciudades", nombre + ".png")
    if not os.path.exists(png) and not EAL.does_asset_exist(carpeta + "/" + nombre):
        hc.informar("Aviso: sin suelo de la Ciudad de la pagoda (falta python Tools/ciudad_pagoda_plano.py)")
        return None
    masc = importar(png, carpeta, nombre, False, clamp=True, forzar=os.path.exists(png))
    with open(os.path.join(GEN, "pagoda_terreno.json"), encoding="utf-8") as f:
        c = json.load(f)["centro_m"]
    medio = 720.0                                              # MEDIO de Tools/ciudad_pagoda_plano.py
    r = dict(mascara=masc, esquina_cm=[(v - medio) * 100.0 for v in c], lado_cm=medio * 200.0)
    r["losa"] = losas()
    r["tierra"] = tuple(EAL.load_asset(CARPETA_SUELOS + "/T_coast_sand_01_" + s) for s in ("diff", "nor"))
    r["petalos"] = importar(os.path.join(RAIZ, "SourceAssets", "Pagoda", "T_PetalosSuelo.png"), carpeta, "T_PetalosSuelo", True)
    return r


def suelos_planos():
    """Suelo de los asentamientos hechos con planos (Tools/terreno_plano.py): mascara y texturas de cada uno.
    El empedrado es el del puente de las ciudades gemelas (va en Git) y la tierra, la del suelo del mapa."""
    res = []
    for ruta in sorted(glob.glob(os.path.join(GEN, "ciudades", "suelo_plano_*.json"))):
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
        nombre = "T_SueloPlano_%s" % d["plano"]
        png = os.path.join(GEN, "ciudades", nombre + ".png")
        if os.path.exists(png):
            masc = importar(png, BASE + "/Texturas", nombre, False, clamp=True, forzar=True)
        else:
            masc = EAL.load_asset(BASE + "/Texturas/" + nombre) if EAL.does_asset_exist(BASE + "/Texturas/" + nombre) else None
        texturas = [EAL.load_asset(r) for r in ("/Game/GranContinente/Puente/T_cobblestone_floor_08_diff",
                                                "/Game/GranContinente/Puente/T_cobblestone_floor_08_nor_gl",
                                                CARPETA_SUELOS + "/T_dry_ground_rocks_diff", CARPETA_SUELOS + "/T_dry_ground_rocks_nor",
                                                CARPETA_SUELOS + "/T_brown_mud_leaves_01_diff", CARPETA_SUELOS + "/T_brown_mud_leaves_01_nor")]
        if not masc or not all(texturas):
            hc.informar("Aviso: sin suelo pintado del plano %s (falta la mascara o alguna textura)" % d["plano"])
            continue
        res.append(dict(mascara=masc, esquina_cm=d["esquina_cm"], lado_cm=d["lado_cm"], texturas=texturas))
    return res


def pintar_plano(g, sp, pos_xy, esq, t_ruido, final, normal, rugosidad):
    """Mezcla en el suelo el empedrado (R de la mascara), la tierra de los caminos (G) y la tierra pisada (B).
    Los bordes se rompen con ruido para que no queden rectos, y las piedras asoman por los bordes del empedrado."""
    COLOR = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
    LINEAL = unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    NORMAL = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
    uv = g.div(g.resta(pos_xy, g.suma(esq, g.constante2(sp["esquina_cm"]))), g.constante(sp["lado_cm"]))
    m = g.textura(sp["mascara"], uv, LINEAL)
    m.set_editor_property("sampler_source", unreal.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS)
    p_c, p_n, t_c, t_n, b_c, b_n = sp["texturas"]
    uv_p, uv_t, uv_b = g.div(pos_xy, g.constante(220.0)), g.div(pos_xy, g.constante(450.0)), g.div(pos_xy, g.constante(300.0))
    c_p, n_p = g.textura(p_c, uv_p, COLOR), g.textura(p_n, uv_p, NORMAL)
    c_t, n_t = g.textura(t_c, uv_t, COLOR), g.textura(t_n, uv_t, NORMAL)
    c_b, n_b = g.textura(b_c, uv_b, COLOR), g.textura(b_n, uv_b, NORMAL)
    r1 = g.textura(t_ruido, g.div(pos_xy, g.constante(700.0)), COLOR)     # manchas de unos 7 m
    r2 = g.textura(t_ruido, g.div(pos_xy, g.constante(180.0)), COLOR)     # y de unos 2 m
    w = g.codigo("""
// La textura de ruido es la roca del mapa leida como color: su verde va de ~0.04 a ~0.24 (media 0.11).
// Se lleva a -0.5..0.5 para que el ruido no se coma la mascara.
float n1 = saturate((R1.g - 0.04) / 0.20) - 0.5, n2 = saturate((R2.g - 0.04) / 0.20) - 0.5;
float lp = dot(P, 0.333);
float piedra = smoothstep(0.40, 0.60, M.r + n2 * 0.30 + (lp - 0.15) * 0.8);
float tierra = smoothstep(0.25, 0.65, M.g + n1 * 0.35 + n2 * 0.25);
float pisada = smoothstep(0.10, 0.80, M.b + n1 * 0.7 + n2 * 0.3) * 0.9;
return float3(piedra, tierra, pisada);
""", 3, M=(m, "RGB"), P=(c_p, "RGB"), R1=(r1, "RGB"), R2=(r2, "RGB"))
    final = g.codigo("""
// Tierra: mezcla de las dos tierras del mapa, parda y poco saturada
float n1 = saturate((R1.g - 0.04) / 0.20);
float3 tierra = lerp(T, B, 0.35 + 0.3 * n1) * float3(0.92, 0.84, 0.74);
float3 c = lerp(F, B * float3(0.90, 0.84, 0.76), W.z);
c = lerp(c, tierra, W.y);
// Empedrado gastado: piedras de tono desigual y tierra metida entre ellas
float lp = dot(P, 0.333);
float3 p = P * lerp(0.72, 1.0, n1) * float3(0.97, 0.95, 0.92);
p = lerp(p, tierra * 0.8, saturate((0.12 - lp) * 6.0) * 0.55);
return lerp(c, p, W.x);
""", 3, F=(final, ""), B=(c_b, "RGB"), T=(c_t, "RGB"), P=(c_p, "RGB"), W=(w, ""), R1=(r1, "RGB"))
    normal = g.codigo("float3 n = lerp(N, B, W.z); n = lerp(n, T, W.y); return lerp(n, P, W.x);", 3,
                      N=(normal, ""), B=(n_b, "RGB"), T=(n_t, "RGB"), P=(n_p, "RGB"), W=(w, ""))
    rugosidad = g.codigo("float r = lerp(R, 0.92, max(W.y, W.z)); return lerp(r, 0.78, W.x);", 1, R=(rugosidad, ""), W=(w, ""))
    return final, normal, rugosidad


def g_val(nombre, v):
    return v


def main():
    if hc.argumentos().get("solo_losas"):          # no van en Git: cada PC las importa (PrepararCiudades.ps1)
        losas()
        return
    if hc.argumentos().get("solo_mascara"):
        suelo_pueblo()
        hc.informar("Mascara del suelo de la Ciudad de la pagoda actualizada")
        return
    with open(os.path.join(RAIZ, "SourceAssets", "GranContinente", "texturas_terreno.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    with open(os.path.join(GEN, "datos_unreal.json"), encoding="utf-8") as f:
        datos = json.load(f)
    EAL.make_directory(CARPETA_SUELOS)
    res = cfg["resolucion"]
    texturas = {}
    for capa, d in cfg["capas"].items():
        ident = d["id"]
        dir_t = os.path.join(RAIZ, "SourceAssets", "PolyHaven", ident, "textures")
        diff = importar(os.path.join(dir_t, "%s_diffplano_%s.jpg" % (ident, res)), CARPETA_SUELOS, "T_%s_diff" % ident, True,
                        forzar=hc.argumentos().get("reimportar", False))
        nor = importar(os.path.join(dir_t, "%s_nor_gl_%s.jpg" % (ident, res)), CARPETA_SUELOS, "T_%s_nor" % ident, False, normal=True,
                       forzar=hc.argumentos().get("reimportar", False))
        if not diff or not nor:
            return
        texturas[capa] = (diff, nor)
    # Variantes por bioma: textura + fraccion (canal de T_Capas_D/E/F, 3 por textura, en el orden del json)
    variantes = {}
    t_frac = {}
    for i, (nombre, v) in enumerate(cfg.get("variantes", {}).items()):
        letra = "DEFGH"[i // 3]
        if letra not in t_frac:
            t_frac[letra] = importar(os.path.join(GEN, "T_Capas_%s.png" % letra), BASE + "/Texturas", "T_Capas_%s" % letra,
                                     False, clamp=True, forzar=True)
        ident = v["id"]
        dir_t = os.path.join(RAIZ, "SourceAssets", "PolyHaven", ident, "textures")
        vd = importar(os.path.join(dir_t, "%s_diffplano_%s.jpg" % (ident, res)), CARPETA_SUELOS, "T_%s_diff" % ident, True,
                      forzar=hc.argumentos().get("reimportar", False))
        vn = importar(os.path.join(dir_t, "%s_nor_gl_%s.jpg" % (ident, res)), CARPETA_SUELOS, "T_%s_nor" % ident, False,
                      normal=True, forzar=hc.argumentos().get("reimportar", False))
        if not vd or not vn or not t_frac[letra]:
            return
        variantes.setdefault(v["capa"], []).append((vd, vn, v, (t_frac[letra], CANALES[i % 3])))
    hc.informar("Texturas de suelo importadas: %d (+%d variantes por bioma)" % (len(texturas), len(cfg.get("variantes", {}))))
    pesos = {}
    for letra in GRUPOS:
        pesos[letra] = importar(os.path.join(GEN, "T_Capas_%s.png" % letra), BASE + "/Texturas", "T_Capas_%s" % letra, False, clamp=True,
                                forzar=True)
        if not pesos[letra]:
            return
    # Se vuelve a importar siempre: la retocan otros scripts (Tools/nieve_pinar.py aclara el pinar nevado)
    color_biomas = importar(os.path.join(GEN, "T_GranContinente_ColorBiomas.jpg"), BASE + "/Texturas",
                            "T_GranContinente_ColorBiomas", True, clamp=True, forzar=True)
    if not color_biomas:
        return
    # La hierba del landscape dejaba el cesped y las piedras flotando en este mapa: ahora los pone el
    # dispersor C++ (ADispersorSuelo, Scripts/Python/dispersion_suelo.py). Poner True para volver a probarla.
    lg = crear_tipos_suelo() if USAR_HIERBA_DEL_LANDSCAPE else {}
    # Lava: canal libre de la ultima textura de variantes (3 por textura)
    n_var = len(cfg.get("variantes", {}))
    lava = volcan = None
    if n_var % 3 and os.path.exists(os.path.join(GEN, "T_Lava.png")):
        letra = "DEFGH"[n_var // 3]
        if letra in t_frac:
            lava = (t_frac[letra], CANALES[n_var % 3])
            # y en el canal siguiente, la cordillera volcanica (Tools/generador_mapa/capas_material.py)
            if n_var % 3 == 1 and os.path.exists(os.path.join(GEN, "T_Volcan.png")):
                volcan = (t_frac[letra], CANALES[n_var % 3 + 1])
    mat = crear_material(cfg, texturas, pesos, color_biomas, datos["landscape"]["tamano_cm"], lg, variantes, lava, suelo_pueblo(), volcan)

    ruta_mi = BASE + "/Materiales/MI_TerrenoCapas"
    mi = EAL.load_asset(ruta_mi) if EAL.does_asset_exist(ruta_mi) else HERR.create_asset(
        "MI_TerrenoCapas", BASE + "/Materiales", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, mat)
    if hc.argumentos().get("asignar", True) and hc.abrir_mapa(RUTA_MAPA):
        for a in hc.actores().get_all_level_actors():
            if isinstance(a, unreal.Landscape):
                esq = a.get_actor_location()
                MEL.set_material_instance_vector_parameter_value(mi, "Esquina", unreal.LinearColor(esq.x, esq.y, 0.0, 0.0))
                EAL.save_loaded_asset(mi)
                a.set_editor_property("landscape_material", mi)
                hc.informar("MI_TerrenoCapas asignado al landscape")
        hc.guardar_todo()
    else:
        EAL.save_loaded_asset(mi)


main()
hc.terminar()
