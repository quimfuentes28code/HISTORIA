"""Ayudantes de los scripts de la naturaleza viva (naturaleza_*.py): materiales escritos por codigo, mallas sencillas y biomas."""

import os
import sys

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
HERR = unreal.AssetToolsHelpers.get_asset_tools()
BASE = "/Game/Naturaleza"
MATERIALES, MALLAS, DATOS, SONIDOS = (BASE + x for x in ("/Materiales", "/Mallas", "/Datos", "/Sonidos"))
COLECCION = MATERIALES + "/MPC_Naturaleza"

# Mismo orden que EBioma (MapaNaturaleza.h) y que Tools/mapa_naturaleza.py
BIOMAS = ["bosque_este", "bosque_muerto", "canon", "cerezos", "colgante", "cordillera", "desierto", "glaciar", "islas", "jungla",
          "llanura_nevada", "llanura_oeste", "montana_oeste", "pantano", "pinar", "pradera_este", "sabana", "taiga", "volcanico"]


def biomas(**pesos):
    malos = set(pesos) - set(BIOMAS)
    if malos:
        raise ValueError("Biomas desconocidos: %s" % malos)
    return [float(pesos.get(b, 0.0)) for b in BIOMAS]


def activo(ruta, clase, fabrica):
    carpeta, nombre = ruta.rsplit("/", 1)
    if EAL.does_asset_exist(ruta):
        return EAL.load_asset(ruta)
    EAL.make_directory(carpeta)
    return HERR.create_asset(nombre, carpeta, clase, fabrica)


class Grafo:
    """Un material escrito desde cero: casi todo en trozos de HLSL."""

    def __init__(self, nombre):
        self.m = activo("%s/%s" % (MATERIALES, nombre), unreal.Material, unreal.MaterialFactoryNew())
        MEL.delete_all_material_expressions(self.m)
        self.y = 0
        self.col = EAL.load_asset(COLECCION)

    def pon(self, **props):
        for k, v in props.items():
            self.m.set_editor_property(k, v)
        return self

    def e(self, clase, **props):
        self.y += 130
        n = MEL.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + clase), -900, self.y)
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def num(self, nombre, v):
        return self.e("ScalarParameter", parameter_name=nombre, default_value=float(v))

    def color(self, nombre, v):
        v = tuple(v) + (1.0,) * (4 - len(v))
        return (self.e("VectorParameter", parameter_name=nombre, default_value=unreal.LinearColor(*v)), "RGB")

    def textura(self, nombre, ruta, lineal=False):
        return self.e("TextureSampleParameter2D", parameter_name=nombre, texture=EAL.load_asset(ruta),
                      sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR if lineal else unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)

    def mundo(self, nombre):
        """Un valor de MPC_Naturaleza (lo mueve AClimaMundo)."""
        return self.e("CollectionParameter", collection=self.col, parameter_name=nombre)

    def tres(self, nodo):
        """Solo XYZ de un valor de cuatro numeros."""
        m = self.e("ComponentMask", r=True, g=True, b=True, a=False)
        MEL.connect_material_expressions(nodo, "", m, "")
        return m

    def codigo(self, texto, salida, **entradas):
        lista = []
        for k in entradas:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", k)
            lista.append(ci)
        n = self.e("Custom", inputs=lista, output_type=getattr(unreal.CustomMaterialOutputType, "CMOT_FLOAT%d" % salida), code=texto)
        for k, v in entradas.items():
            nodo, pin = v if isinstance(v, tuple) else (v, "")
            if not MEL.connect_material_expressions(nodo, pin, n, k):
                raise RuntimeError("%s: no se pudo conectar %s" % (self.m.get_name(), k))
        return n

    def a(self, nodo, prop, pin=""):
        if isinstance(nodo, tuple):
            nodo, pin = nodo
        if not MEL.connect_material_property(nodo, pin, prop):
            raise RuntimeError("%s: no se pudo conectar la salida %s" % (self.m.get_name(), prop))

    def local_a_mundo(self, nodo):
        """Pasa un desplazamiento de la propia copia (instancia) al mundo."""
        t = self.e("Transform", transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,
                   transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        MEL.connect_material_expressions(nodo, "", t, "")
        return t

    def fin(self, copias=True):
        self.m.set_editor_property("used_with_instanced_static_meshes", copias)
        self.m.set_editor_property("used_with_nanite", copias)
        MEL.recompile_material(self.m)
        EAL.save_loaded_asset(self.m, only_if_is_dirty=False)
        hc.informar("Material %s" % self.m.get_name())
        return self.m


def instancia(nombre, padre, numeros=None, colores=None, texturas=None, carpeta=MATERIALES):
    mi = activo("%s/%s" % (carpeta, nombre), unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, padre)
    for k, v in (numeros or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in (colores or {}).items():
        v = tuple(v) + (1.0,) * (4 - len(v))
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    for k, v in (texturas or {}).items():
        MEL.set_material_instance_texture_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def malla(nombre, vertices, uvs, triangulos, material, uv1=None, normales=None):
    """Malla estatica sin Nanite ni choques. Medidas en cm."""
    dm = unreal.DynamicMesh()
    b = unreal.GeometryScriptSimpleMeshBuffers()
    b.set_editor_property("vertices", [unreal.Vector(*v) for v in vertices])
    b.set_editor_property("normals", [unreal.Vector(*n) for n in (normales or [(0, 0, 1)] * len(vertices))])
    b.set_editor_property("uv0", [unreal.Vector2D(*u) for u in uvs])
    if uv1:
        b.set_editor_property("uv1", [unreal.Vector2D(*u) for u in uv1])
    b.set_editor_property("triangles", [unreal.IntVector(*t) for t in triangulos])
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, b, 0, False)
    ruta = "%s/%s" % (MALLAS, nombre)
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    EAL.make_directory(MALLAS)
    op = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    op.set_editor_property("enable_recompute_normals", False)
    op.set_editor_property("enable_recompute_tangents", True)
    op.set_editor_property("enable_nanite", False)
    op.set_editor_property("enable_collision", False)
    r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, ruta, op)
    sm = r[0] if isinstance(r, tuple) else r
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) or unreal.EditorStaticMeshLibrary
    aj = sme.get_lod_build_settings(sm, 0)
    for k, val in (("use_full_precision_u_vs", True), ("recompute_normals", False), ("recompute_tangents", True),
                   ("generate_lightmap_u_vs", False), ("remove_degenerates", False)):
        aj.set_editor_property(k, val)
    sme.set_lod_build_settings(sm, 0, aj)
    if material:
        sm.set_material(0, material)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)
    hc.informar("Malla %s: %d triangulos" % (nombre, len(triangulos)))
    return sm
