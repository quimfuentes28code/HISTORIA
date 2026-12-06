"""Fotos de cada especie de arbol para los "impostores" (los arboles lejanos dibujados con fotos).

Asi lo hacen los juegos grandes (SpeedTree, Fortnite...): de lejos el arbol de verdad se cambia por unas laminas
cruzadas con fotos del propio arbol, hechas desde varios lados. Se ve casi igual y cuesta muy poco.
Este script (con el editor abierto, no en commandlet) pone cada arbol lejos de todo y lo fotografia con una camara
ortografica desde 6 lados (cada 60 grados) y desde arriba: color (base color), normales y profundidad (para saber
que es arbol y que es fondo). Deja las fotos en Saved/Historia/impostores/<clave>/ (no van a Git: los arboles de
Fab tampoco; cada PC lo hace con Tools/PrepararArboles.ps1). Despues Tools/componer_impostores.py arma los atlas.
Argumentos (JSON, opcionales): {"tam": 512, "claves": ["Tree_Hornbeam"], "espera_segundos": 25}
"""

import json
import os
import sys
import time

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402
import arboles_lejanos as AL  # noqa: E402  (TABLA de especies)

SALIDA = os.path.join(RAIZ, "Saved", "Historia", "impostores")
LUGAR = unreal.Vector(0.0, 0.0, 3000000.0)   # 30 km por encima del mapa: nada alrededor
VISTAS = [("lado%d" % k, k * 60.0) for k in range(6)] + [("arriba", None)]
FUENTES = [("color", unreal.SceneCaptureSource.SCS_BASE_COLOR), ("normal", unreal.SceneCaptureSource.SCS_NORMAL),
           ("prof", unreal.SceneCaptureSource.SCS_SCENE_DEPTH)]


def modelo_de(clave):
    """Un modelo (malla estatica o esqueletica) cuya ruta contenga la clave: el mas grande de los que haya."""
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    mejor, tam = None, -1.0
    for clase in ("StaticMesh", "SkeletalMesh"):
        filtro = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/Engine", clase)],
                                 package_paths=["/Game/Megaplant_Library", "/Game/Assets"], recursive_paths=True)
        for d in reg.get_assets(filtro):
            ruta = str(d.package_name)
            n = ruta.lower()
            if clave.lower() not in n or "choque" in n or "corteza" in n or "lejano" in n or "_lod" in n.split("/")[-1][-6:]:
                continue
            m = d.get_asset()
            b = caja(m)
            if b and b[1].z > tam:
                mejor, tam = m, b[1].z
    return mejor


def caja(m):
    if isinstance(m, unreal.StaticMesh):
        bb = m.get_bounding_box()
        return bb.min, bb.max
    if isinstance(m, unreal.SkeletalMesh):
        b = m.get_bounds()
        o, e = b.origin, b.box_extent
        return o - e, o + e
    return None


def main():
    a = hc.argumentos()
    tam = int(a.get("tam", 512))
    claves = a.get("claves") or [c for c, _, _ in AL.TABLA]
    os.makedirs(SALIDA, exist_ok=True)
    unreal.SystemLibrary.execute_console_command(None, "t.IdleWhenNotForeground 0")
    unreal.SystemLibrary.execute_console_command(None, "r.Streaming.FullyLoadUsedTextures 1")
    # Un mapa pequeno: con el Gran Continente cargado la tarjeta grafica se queda sin memoria
    hc.abrir_mapa(a.get("mapa", "/Game/Mapas/L_Mundo"))
    mundo = hc.mundo_editor()
    act = hc.actores()
    trabajos = []
    for clave in claves:
        m = modelo_de(clave)
        if not m:
            hc.informar("Sin modelo para %s (falta en este PC)" % clave)
            continue
        mn, mx = caja(m)
        c = (mn + mx) * 0.5
        e = (mx - mn) * 0.5
        ancho = max(e.x, e.y) * 2.0
        z0 = max(mn.z, 0.0)
        alto = mx.z - z0
        clase = unreal.StaticMeshActor if isinstance(m, unreal.StaticMesh) else unreal.SkeletalMeshActor
        arbol = act.spawn_actor_from_class(clase, LUGAR, unreal.Rotator(0, 0, 0))
        if isinstance(m, unreal.StaticMesh):
            arbol.static_mesh_component.set_static_mesh(m)
        else:
            arbol.skeletal_mesh_component.set_skeletal_mesh_asset(m) if hasattr(arbol.skeletal_mesh_component, "set_skeletal_mesh_asset") \
                else arbol.skeletal_mesh_component.set_editor_property("skeletal_mesh_asset", m)
        trabajos.append({"clave": clave, "modelo": m.get_path_name(), "arbol": arbol, "centro": [c.x, c.y], "z0": z0,
                         "ancho": ancho, "alto": alto})
        hc.informar("%s: %s (%.0f x %.0f m)" % (clave, m.get_name(), ancho / 100, alto / 100))
    if not trabajos:
        hc.error("No hay arboles que fotografiar")
        return
    camara = act.spawn_actor_from_class(unreal.SceneCapture2D, LUGAR, unreal.Rotator(0, 0, 0))
    cc = camara.capture_component2d
    # Camara normal con zoom muy cerrado (5 grados) y muy lejos: casi como una ortografica, que en UE 5.8 no
    # llegaba a ver el arbol (recorta mal los planos)
    FOV = 5.0
    cc.set_editor_property("fov_angle", FOV)
    cc.set_editor_property("capture_every_frame", False)
    cc.set_editor_property("capture_on_movement", False)
    cc.set_editor_property("primitive_render_mode", unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
    rts = {n: unreal.RenderingLibrary.create_render_target2d(mundo, tam, tam, unreal.TextureRenderTargetFormat.RTF_RGBA16F)
           for n, _ in FUENTES}
    # Todos los arboles se ponen en el mismo sitio, pero cada foto solo ve el suyo (lista de "solo estos")
    inicio = time.time()
    estado = {"h": None}
    espera = float(a.get("espera_segundos", 25))

    def fotos():
        info = {}
        for t in trabajos:
            carpeta = os.path.join(SALIDA, t["clave"])
            os.makedirs(carpeta, exist_ok=True)
            cc.clear_show_only_components()
            cc.show_only_actor_components(t["arbol"])
            lado = max(t["ancho"], t["alto"]) * 1.02
            cx, cy = LUGAR.x + t["centro"][0], LUGAR.y + t["centro"][1]
            cz = LUGAR.z + t["z0"] + t["alto"] * 0.5
            import math
            lejos = (lado * 0.5) / math.tan(math.radians(FOV * 0.5))
            # lado0 se repite al final: la primera foto a veces sale antes de que carguen las hojas
            for n_vista, (nombre, ang) in enumerate(VISTAS + VISTAS[:1]):
                if ang is None:
                    pos = unreal.Vector(cx, cy, LUGAR.z + t["z0"] + t["alto"] + lejos)
                    rot = unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0)   # mirando abajo, con +X arriba en la foto
                else:
                    rad = unreal.MathLibrary.degrees_to_radians(ang)
                    import math
                    pos = unreal.Vector(cx + math.cos(rad) * lejos, cy + math.sin(rad) * lejos, cz)
                    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=ang + 180.0)  # mirando hacia el arbol
                camara.set_actor_location_and_rotation(pos, rot, False, False)
                # La camara nueva no llega al dibujo hasta el fotograma siguiente, y las hojas (Nanite) tardan
                # unos fotogramas en cargar su detalle: esperar antes de disparar (mas en la primera vista)
                for _ in range(90 if n_vista == 0 else 15):
                    cc.capture_scene()
                    yield
                for fuente, src in FUENTES:
                    cc.set_editor_property("capture_source", src)
                    cc.set_editor_property("texture_target", rts[fuente])
                    cc.capture_scene()
                    unreal.RenderingLibrary.export_render_target(mundo, rts[fuente], carpeta, "%s_%s" % (nombre, fuente))
            info[t["clave"]] = {k: t[k] for k in ("modelo", "centro", "z0", "ancho", "alto")}
            info[t["clave"]]["lado"] = lado
            info[t["clave"]]["lejos"] = lejos
        with open(os.path.join(SALIDA, "info.json"), "w", encoding="utf-8") as f:
            json.dump(info, f, indent=1)
        hc.informar("Fotos de impostores: %d especies -> %s" % (len(info), SALIDA))
        for t in trabajos:
            t["arbol"].destroy_actor()
        camara.destroy_actor()

    def tick(_d):
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_invalidate_viewports()
        except Exception:  # noqa: BLE001
            pass
        if time.time() - inicio < espera:
            return
        if estado.get("gen") is None:
            estado["gen"] = fotos()
        try:
            next(estado["gen"])
            return
        except StopIteration:
            pass
        except Exception as e:  # noqa: BLE001
            hc.error("Fallo en las fotos: %s" % e)
        unreal.unregister_slate_post_tick_callback(estado["h"])
        hc.terminar(esperar_fotogramas=30)

    estado["h"] = unreal.register_slate_post_tick_callback(tick)
    hc.terminar_mas_tarde()
    hc.informar("Esperando %.0f s a que carguen materiales y texturas..." % espera)


main()
