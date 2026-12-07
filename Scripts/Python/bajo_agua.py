"""Material de la vista bajo el agua (/Game/Materiales/M_BajoAgua). Lo usa VistaBajoAgua.cpp, en todas las aguas del juego.

Para cada punto de la pantalla calcula cuanta agua hay entre la camara y lo que se ve: cuanta mas, mas azul, mas borroso y
menos rojo. Ademas: la imagen ondula, en el fondo bailan los reflejos del sol, hacia arriba se ve la superficie desde dentro
y, con la camara justo a ras, la linea del agua corta la pantalla.
El parametro Superficie (altura del agua, cm) lo pone el juego en cada fotograma.
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/bajo_agua.py
"""

import os
import sys

import unreal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import historia_comun as hc  # noqa: E402

CARPETA, NOMBRE = "/Game/Materiales", "M_BajoAgua"
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary

ONDA = """
float2 q = UV * float2(1.78, 1.0);
float2 o = float2(sin(q.y * 9.0 + T * 1.3) + 0.6 * sin(q.x * 13.0 - T * 1.9 + q.y * 5.0), cos(q.x * 8.0 + T * 1.1) + 0.6 * cos(q.y * 15.0 + T * 1.7));
float2 uv = UV + o * 0.0022;
return clamp(uv + float2(DX, DY) * 0.0016, 0.002, 0.998);
"""

VISTA = """
float3 dir = -V;
float dist = D / max(dot(dir, ResolvedView.ViewForward.xyz), 0.1);
float3 orig = S0;
// Linea del agua: que parte de la pantalla esta dentro
float ola = 1.2 * sin(T * 1.7 + dir.x * 9.0) + 0.8 * sin(T * 2.6 + dir.y * 14.0);
float borde = C.z + dir.z * 22.0 - (S + ola);
float dentro = saturate(0.5 - borde / 1.2);
if (dentro <= 0.0) { return orig; }
float hondo = max(S - C.z, 0.0);
// Agua entre la camara y lo que se ve (hacia arriba se acaba en la superficie)
float sale = dir.z > 0.002 ? hondo / dir.z : 1e7;
float agua = clamp(min(dist, sale), 0.0, 20000.0);
float ver = exp(-agua * 0.00060);
float3 borroso = (S1 + S2 + S3 + S4 + S0) * 0.2;
float3 c = lerp(S0, borroso, saturate(0.45 + agua * 0.0015));
float expo = ResolvedView.PreExposure;
// Reflejos del sol en el fondo
float3 p = C + dir * dist;
if (dist < sale && dist < 6000.0)
{
    float2 q = fmod(p.xy, 50000.0) * 0.021 + p.z * 0.006;
    float2 w = q;
    float k = 0.0;
    for (int i = 0; i < 3; i++)
    {
        float t = T * (0.9 - 0.12 * i);
        w = q + float2(cos(t - w.x) + sin(t + w.y), sin(t - w.y) + cos(t + w.x));
        k += pow(saturate(1.0 - abs(sin(w.x * 1.3) * cos(w.y * 1.1)) * 1.5), 4.0);
        q = q * 1.35 + 1.7;
    }
    c *= 0.80 + 1.5 * saturate(k * 0.45) * exp(-max(S - p.z, 0.0) * 0.0016) * exp(-dist * 0.0006);
}
// El agua se come primero el rojo
c *= exp(-agua * float3(0.0017, 0.00040, 0.00020)) * float3(0.50, 0.84, 1.12);
// Color del agua: mas claro hacia arriba y mas oscuro cuanto mas hondo
float3 luz = exp(-hondo * float3(0.0011, 0.00045, 0.00030));
float3 azul = float3(0.020, 0.125, 0.205) * luz * lerp(0.45, 1.45, saturate(dir.z * 0.6 + 0.45)) * expo;
// Superficie vista desde abajo: solo se ve el cielo en un circulo; alrededor, espejo de agua
if (sale < dist)
{
    float2 h = fmod(C.xy + dir.xy * sale, 50000.0) * 0.012;
    float r = sin(h.x * 1.1 + T * 1.4) * 0.5 + sin(h.y * 1.4 - T * 1.1 + h.x * 0.6) * 0.5 + 0.5 * sin((h.x + h.y) * 2.3 + T * 2.2);
    float ventana = smoothstep(0.50, 0.74, dir.z + r * 0.06);
    c = lerp(azul * (1.05 + 0.22 * r * exp(-sale * 0.0012)), c * 0.85 + azul * 0.35, ventana);
}
c = lerp(azul, c, ver);
// Raya de la superficie
float raya = exp(-abs(borde) / 0.9);
c = lerp(c, orig * 0.55 + azul * 0.4, raya * 0.7);
return lerp(orig, c, dentro);
"""


def main():
    ruta = "%s/%s" % (CARPETA, NOMBRE)
    m = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        NOMBRE, CARPETA, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    sitios = [x for x in dir(unreal.BlendableLocation) if x.startswith("BL_")]
    # Antes del desenfoque y del suavizado: la profundidad y la imagen casan y cuesta menos
    sitio = next(x for x in ("BL_SCENE_COLOR_BEFORE_DOF", "BL_BEFORE_TRANSLUCENCY", "BL_BEFORE_TONEMAPPING") if x in sitios)
    m.set_editor_property("blendable_location", getattr(unreal.BlendableLocation, sitio))
    hc.informar("Sitio del efecto: %s (de %s)" % (sitio, sitios))
    y = [0]

    def e(clase, **props):
        y[0] += 150
        n = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + clase), -800, y[0])
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def codigo(texto, salida, **entradas):
        ent = []
        for k in entradas:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", k)
            ent.append(ci)
        n = e("Custom", inputs=ent, output_type=getattr(unreal.CustomMaterialOutputType, "CMOT_FLOAT%d" % salida), code=texto)
        for k, (nodo, pin) in entradas.items():
            if not MEL.connect_material_expressions(nodo, pin, n, k):
                raise RuntimeError("No se pudo conectar %s" % k)
        return n

    tiempo, uv = e("Time"), e("ScreenPosition")

    def escena(dx, dy, que):
        c = codigo(ONDA, 2, UV=(uv, "ViewportUV"), T=(tiempo, ""), DX=(e("Constant", r=dx), ""), DY=(e("Constant", r=dy), ""))
        s = e("SceneTexture", scene_texture_id=getattr(unreal.SceneTextureId, que))
        if not MEL.connect_material_expressions(c, "", s, "UVs") and not MEL.connect_material_expressions(c, "", s, ""):
            raise RuntimeError("No se pudo conectar la imagen")
        return s
    ent = {"S%d" % i: (codigo("return X.rgb;", 3, X=(escena(dx, dy, "PPI_POST_PROCESS_INPUT0"), "Color")), "")
           for i, (dx, dy) in enumerate(((0, 0), (0.6, 1.0), (-0.6, -1.0), (0.6, -1.0), (-0.6, 1.0)))}
    ent.update(D=(codigo("return X.r;", 1, X=(escena(0, 0, "PPI_SCENE_DEPTH"), "Color")), ""), V=(e("CameraVectorWS"), ""), C=(e("CameraPositionWS"), ""),
               T=(tiempo, ""), S=(e("ScalarParameter", parameter_name="Superficie", default_value=-1.0e6), ""))
    MEL.connect_material_property(codigo(VISTA, 3, **ent), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, only_if_is_dirty=False)
    hc.informar("Material listo: %s" % ruta)


try:
    main()
except Exception as e:  # noqa: BLE001
    import traceback
    hc.error("Fallo: %s\n%s" % (e, traceback.format_exc()))
hc.terminar()
