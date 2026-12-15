"""Construye en el Gran Continente un asentamiento dibujado con Unreal Map Builder (plano_XX.json).

Se copia en HISTORIA/Scripts/Python/ y el plano en HISTORIA/SourceAssets/Planos/.
Uso: Tools/EjecutarPython.ps1 -Script Scripts/Python/construir_plano.py -Argumentos '{"plano": "SourceAssets/Planos/plano_O6.json"}'
Argumentos opcionales:
  "catalogo": "ruta/a/granja.json"  -> usa las mallas de ese catalogo en vez de las que lleva el plano dentro
  "solo_cajas": true                -> todo como cajas, aunque haya mallas (para revisar tamanos y sitios)
El catalogo puede usar "kits": edificios ya montados pieza a pieza (los saca extraer_kits.py de los mapas de muestra
de los packs). Su archivo va en "kits_archivo" del catalogo. Cada elemento usa uno de la lista, por turnos.

Que hace:
  - edificios y objetos: un actor por elemento, apoyado en el punto mas bajo del terreno bajo su planta y hundido 20 cm;
  - vallas, muros y caminos: tramos a lo largo de la linea, que siguen la pendiente;
  - zonas: las rellena con filas (cultivos, frutales) o al azar (animales, arboles), siempre igual (semilla fija);
  - las copias repetidas van en actores ACiudadSector (copias de pocas mallas: miles cuestan casi lo mismo que unas pocas);
  - sin malla en el catalogo, pone una caja blanca del tamano del elemento.
Se puede repetir: borra antes todo lo que tenga la etiqueta Plano_<ID>.
Coordenadas del plano: metros desde el centro del asentamiento, X hacia el este, Y hacia el sur, giro = yaw de Unreal.
"""

import json
import math
import os
import random
import sys
import zlib

import unreal

RAIZ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
sys.path.append(os.path.join(RAIZ, "Scripts", "Python"))
import historia_comun as hc  # noqa: E402
import plano_comun as PC  # noqa: E402

RUTA_MAPA = "/Game/GranContinente/Mapas/L_GranContinente"
CUBO = "/Engine/BasicShapes/Cube"
SECTOR_M = 350.0           # lado de cada trozo de copias
HUNDIR_M = 0.2             # los edificios se hunden un poco para que no se vea hueco debajo
TRAMO_CAMINO_M = 4.0
MAX_COPIAS_ZONA = 200000
FORMATO = "unreal-map-builder/plano"
EAL = unreal.EditorAssetLibrary


class Constructor:
    def __init__(self, plano, cat, solo_cajas, kits=None):
        a = plano["asentamiento"]
        self.id = a["id"]
        self.etiqueta = "Plano_" + self.id
        self.carpeta = "GranContinente/Planos/" + self.id
        self.cat = cat
        self.solo_cajas = solo_cajas
        self.mallas = {}
        self.limites = {}
        self.copias = {}          # (ruta, colision, sombra, distancia_cm, materiales) -> [unreal.Transform]
        self.kits = kits or {}
        self.turno = {}           # ref -> cuantos elementos de ese tipo llevamos (para repartir los kits)
        self.actores = 0
        self.avisos = []
        self.huellas = []         # (x, y, ancho, fondo, giro, ref) de cada edificio puesto (para el ambiente)
        self.chimeneas = []       # punta de cada chimenea (unreal.Vector), para el humo
        self.materiales = {}      # ruta de malla -> [material por hueco] (sustituye al del pack)
        self.busquedas = {}       # carpeta de pack -> malla encontrada (catalogo "buscar_en")
        self.animaciones = {}     # malla con esqueleto -> animaciones en bucle
        self.sin_malla = set()
        self.azar = random.Random(11)
        tierra = [x for x in hc.actores().get_all_level_actors() if type(x) is unreal.Landscape]
        if not tierra:
            raise RuntimeError("No hay Landscape en el mapa")
        esq = tierra[0].get_actor_location()
        self.cx = esq.x + a["centro_rel_cm"][0]
        self.cy = esq.y + a["centro_rel_cm"][1]
        hc.informar("Esquina del landscape: (%.0f, %.0f). Centro de %s: (%.0f, %.0f)" % (esq.x, esq.y, self.id, self.cx, self.cy))

    # --- utilidades -------------------------------------------------------------------------------------------
    def aviso(self, texto):
        if texto not in self.avisos:
            self.avisos.append(texto)
            hc.informar("AVISO: " + texto)

    def mundo(self, x, y):
        return self.cx + x * 100.0, self.cy + y * 100.0

    def suelo(self, x, y):
        """Altura (cm) del terreno en un punto local; salta todo lo que no sea el landscape (arboles, agua, cajas...)."""
        wx, wy = self.mundo(x, y)
        ignorar = []
        for _ in range(12):
            g = hc.trazar_suelo(wx, wy, 400000.0, -60000.0, ignorar)
            if not g:
                return None
            if g[2] is None or isinstance(g[2], unreal.LandscapeProxy):
                return g[0].z
            ignorar.append(g[2])
        return None

    def asset(self, entrada):
        """(malla, es_caja) de una entrada del catalogo."""
        ruta = None if self.solo_cajas else entrada.get("malla")
        if not ruta and entrada.get("buscar_en") and not self.solo_cajas:
            ruta = self.buscar_malla(entrada)
            if not ruta and entrada.get("sin_caja"):
                if entrada["id"] not in self.sin_malla:
                    self.sin_malla.add(entrada["id"])
                    self.aviso("Falta el pack de %s (%s, Fab): no se ponen (ni cajas)" % (entrada["nombre"], entrada["buscar_en"]))
                return None, False
        if ruta:
            if ruta not in self.mallas:
                m = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else None
                if not m:
                    self.aviso("Falta la malla %s (%s): pongo una caja. Pack de Fab sin anadir en este PC?" % (ruta, entrada["id"]))
                self.mallas[ruta] = m
            if self.mallas[ruta]:
                return self.mallas[ruta], False
        if CUBO not in self.mallas:
            self.mallas[CUBO] = EAL.load_asset(CUBO)
        return self.mallas[CUBO], True

    def buscar_malla(self, entrada):
        """Primera malla (mejor con esqueleto) de la carpeta del pack, con sus animaciones de estar quieto o comer.
        Deja en la entrada la escala que la lleva a la altura del catalogo (medidas[2], en m)."""
        carpeta = entrada["buscar_en"]
        if carpeta in self.busquedas:
            return self.busquedas[carpeta]
        ruta = None
        if EAL.does_directory_exist(carpeta):
            datos = [EAL.find_asset_data(r) for r in EAL.list_assets(carpeta, recursive=True, include_folder=False)]
            clase = lambda d: str(d.asset_class_path.asset_name)
            esq = sorted(str(d.package_name) for d in datos if clase(d) == "SkeletalMesh")
            est = sorted(str(d.package_name) for d in datos if clase(d) == "StaticMesh")
            ruta = (esq or est or [None])[0]
            if ruta:
                m = EAL.load_asset(ruta)
                b = m.get_bounding_box() if isinstance(m, unreal.StaticMesh) else m.get_bounds().box_extent
                alto = (b.max.z - b.min.z) if isinstance(m, unreal.StaticMesh) else b.z * 2.0
                entrada["_k"] = entrada["medidas"][2] * 100.0 / max(1.0, alto)
                if isinstance(m, unreal.SkeletalMesh):
                    anims = [str(d.package_name) for d in datos if clase(d) == "AnimSequence"]
                    buenas = [a for a in anims if any(w in a.lower() for w in ("idle", "eat", "graz", "chew", "stand"))]
                    self.animaciones[ruta] = [EAL.load_asset(a) for a in (buenas or anims)]
                hc.informar("  %s: malla %s (escala %.2f, %d animaciones)" % (entrada["nombre"], ruta, entrada["_k"],
                                                                          len(self.animaciones.get(ruta, []))))
        self.busquedas[carpeta] = ruta
        return ruta

    def animar(self, act, malla):
        anims = [a for a in self.animaciones.get(malla.get_path_name().split(".")[0], []) if a]
        if not anims:
            return
        comp = act.get_editor_property("skeletal_mesh_component")
        comp.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        datos = unreal.SingleAnimationPlayData()
        datos.set_editor_property("anim_to_play", self.azar.choice(anims))
        datos.set_editor_property("saved_looping", True)
        datos.set_editor_property("saved_playing", True)
        datos.set_editor_property("saved_position", self.azar.uniform(0.0, 3.0))
        comp.set_editor_property("animation_data", datos)
        comp.set_editor_property("ld_max_draw_distance", 15000.0)

    def caja_de(self, malla):
        """(centro_x, centro_y, base_z) en cm de la caja que envuelve la malla (sin escalar)."""
        ruta = malla.get_path_name()
        if ruta not in self.limites:
            if isinstance(malla, unreal.StaticMesh):
                b = malla.get_bounding_box()
                mn, mx = b.min, b.max
            else:
                b = malla.get_bounds()
                mn, mx = b.origin - b.box_extent, b.origin + b.box_extent
            self.limites[ruta] = ((mn.x + mx.x) / 2.0, (mn.y + mx.y) / 2.0, mn.z)
        return self.limites[ruta]

    def transformacion(self, malla, caja, x, y, z_cm, giro, inclinacion, escala):
        """Transformacion para que el centro de la planta quede en (x, y) y la base a la altura z_cm.
        Caja: escala = medidas en m (el cubo mide 1 m y tiene el centro en medio). Malla: escala = factor por eje.
        Devuelve (posicion, rotacion, escala)."""
        wx, wy = self.mundo(x, y)
        rot = unreal.Rotator(roll=0.0, pitch=inclinacion, yaw=giro)
        if caja:
            return unreal.Vector(wx, wy, z_cm + escala[2] * 50.0), rot, unreal.Vector(*escala)
        cx, cy, bz = self.caja_de(malla)
        cx, cy = cx * escala[0], cy * escala[1]
        a = math.radians(giro)
        ox, oy = cx * math.cos(a) - cy * math.sin(a), cx * math.sin(a) + cy * math.cos(a)
        return unreal.Vector(wx - ox, wy - oy, z_cm - bz * escala[2]), rot, unreal.Vector(*escala)

    def copia(self, malla, transformacion, colision, sombra, distancia_cm, materiales=()):
        pos, rot, esc = transformacion
        if isinstance(malla, unreal.SkeletalMesh):
            # Las mallas con esqueleto (animales) no admiten copias: un actor por animal
            a = hc.crear_actor(malla, pos, rot, self.etiqueta, self.carpeta + "/Animales")
            if a:
                a.set_actor_scale3d(esc)
                self.animar(a, malla)
                self.actores += 1
            return
        # Materiales retocados por mallas (catalogo -> "ambiente" -> "materiales"), donde la pieza no trae los suyos
        cambio = self.materiales.get(malla.get_path_name().split(".")[0])
        if cambio:
            mats = list(materiales) + [""] * max(0, len(cambio) - len(materiales))
            materiales = [m or c for m, c in zip(mats, cambio + [""] * len(mats))]
        clave = (malla.get_path_name(), colision, sombra, distancia_cm, tuple(materiales))
        self.copias.setdefault(clave, []).append(transformacion)

    # --- elementos --------------------------------------------------------------------------------------------
    def edificio(self, e):
        c = self.cat.get(e["ref"])
        if not c:
            self.aviso("El catalogo no tiene '%s': me salto %s" % (e["ref"], e["id"]))
            return
        if c.get("kits") and not self.solo_cajas:
            if self.edificio_kit(e, c):
                return
        esc = float(e.get("escala", 1.0))
        malla, caja = self.asset(c)
        if malla is None:
            return
        w, d, h = [v * esc for v in c["medidas"]]
        esc *= float(c.get("_k", 1.0))
        giro = float(e.get("giro", 0.0))
        a = math.radians(giro)
        zs = []
        for fx, fy in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5), (0.0, 0.0)):
            lx, ly = fx * w, fy * d
            z = self.suelo(e["x"] + lx * math.cos(a) - ly * math.sin(a), e["y"] + lx * math.sin(a) + ly * math.cos(a))
            if z is not None:
                zs.append(z)
        if not zs:
            self.aviso("Sin terreno debajo de %s: no se coloca" % e["id"])
            return
        hundir = HUNDIR_M * 100.0 if c["categoria"] == "edificio" else 2.0
        pos, rot, escala = self.transformacion(malla, caja, e["x"], e["y"], min(zs) - hundir, giro, 0.0, (w, d, h) if caja else (esc, esc, esc))
        nombre = "%s_%s" % (self.id, e.get("nombre") or e["id"])
        if caja:
            nombre = "Caja_" + nombre
        if c["categoria"] == "edificio" or max(w, d) > 2.0:
            self.huellas.append((e["x"], e["y"], w, d, giro, e["ref"]))
        act = hc.crear_actor(malla, pos, rot, self.etiqueta, self.carpeta + ("/Edificios" if c["categoria"] == "edificio" else "/Objetos"), nombre)
        if act:
            act.set_actor_scale3d(escala)
            if isinstance(malla, unreal.SkeletalMesh):
                self.animar(act, malla)
            self.actores += 1
        if max(zs) - min(zs) > 250.0:
            self.aviso("%s esta en una pendiente de %.1f m: queda hundido por un lado (aplanar el terreno lo arreglaria)" % (nombre, (max(zs) - min(zs)) / 100.0))

    def malla_ruta(self, ruta):
        if ruta not in self.mallas:
            self.mallas[ruta] = EAL.load_asset(ruta) if EAL.does_asset_exist(ruta) else None
        return self.mallas[ruta]

    def edificio_kit(self, e, c):
        """Coloca un edificio montado pieza a pieza (kit). Las piezas van como copias en los sectores."""
        n = self.turno.get(e["ref"], 0)
        self.turno[e["ref"]] = n + 1
        kid = c["kits"][n % len(c["kits"])]
        kit = self.kits.get(kid)
        if not kit:
            self.aviso("Falta el kit %s (ejecuta extraer_kits.py): pongo una caja" % kid)
            return False
        # El lado largo del kit va con el lado largo del plano; la mitad de las veces, dado la vuelta (variedad).
        # Mismo calculo que Tools/terreno_plano.py, que aplana el terreno debajo (plano_comun.py)
        giro, s, ancho, fondo = PC.colocacion_kit(e, c, kit)
        zs = []
        for px, py in PC.esquinas(e["x"], e["y"], ancho, fondo, giro) + [(e["x"], e["y"])]:
            z = self.suelo(px, py)
            if z is not None:
                zs.append(z)
        if not zs:
            self.aviso("Sin terreno debajo de %s: no se coloca" % e["id"])
            return True
        self.huellas.append((e["x"], e["y"], ancho, fondo, giro, e["ref"]))
        wx, wy = self.mundo(e["x"], e["y"])
        base = unreal.Transform(unreal.Vector(wx, wy, min(zs) - c.get("hundir_m", 0.05) * 100.0),
                                unreal.Rotator(roll=0.0, pitch=0.0, yaw=giro), unreal.Vector(s, s, s))
        for ruta, p, r, sc, mats in kit["piezas"]:
            m = self.malla_ruta(ruta)
            if not m:
                self.aviso("Falta la malla %s del kit %s (pack de Fab sin anadir?)" % (ruta, kid))
                continue
            t = unreal.MathLibrary.compose_transforms(
                unreal.Transform(unreal.Vector(*p), unreal.Rotator(roll=r[0], pitch=r[1], yaw=r[2]), unreal.Vector(*sc)), base)
            b = m.get_bounding_box()
            tam = max(b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z) * max(sc) * s / 100.0
            if "Chimney" in ruta:
                self.chimeneas.append(unreal.MathLibrary.transform_location(
                    t, unreal.Vector((b.min.x + b.max.x) / 2.0, (b.min.y + b.max.y) / 2.0, b.max.z)))
            # Piezas grandes: chocan y se ven siempre. Detalles pequenos: sin choque y solo de cerca
            self.copia(m, (t.translation, t.rotation.rotator(), t.scale3d), tam > 1.0 and "Thatch" not in ruta, True,
                       0 if tam > 0.6 else 15000, mats)
        for clase, p, r, sc in kit.get("actores", []):
            t = unreal.MathLibrary.compose_transforms(
                unreal.Transform(unreal.Vector(*p), unreal.Rotator(roll=r[0], pitch=r[1], yaw=r[2]), unreal.Vector(*sc)), base)
            cl = unreal.load_class(None, clase)
            act = hc.crear_actor(cl, t.translation, t.rotation.rotator(), self.etiqueta, self.carpeta + "/Edificios",
                                 "%s_%s_%s" % (self.id, e.get("nombre") or e["id"], clase.split(".")[-1])) if cl else None
            if act:
                act.set_actor_scale3d(t.scale3d)
                self.actores += 1
        self.kits_puestos = getattr(self, "kits_puestos", 0) + 1
        if max(zs) - min(zs) > 60.0:
            self.aviso("%s (%s) esta en una pendiente de %.1f m: queda hundido por un lado (repite Tools/terreno_plano.py)" % (
                e["id"], kid, (max(zs) - min(zs)) / 100.0))
        return True

    def a_lo_largo(self, puntos, largo_pieza, medidas, malla, caja, medidas_malla, colision, sombra, distancia_cm, hundir_cm, ancho=None):
        """Reparte piezas a lo largo de una polilinea, estiradas para que cada tramo quede justo, siguiendo la pendiente.
        ancho: si se da, la pieza tambien se estira de lado hasta ese ancho (caminos)."""
        n_total = 0
        for (ax, ay), (bx, by) in zip(puntos[:-1], puntos[1:]):
            largo = math.hypot(bx - ax, by - ay)
            if largo < 0.05:
                continue
            n = max(1, int(round(largo / largo_pieza)))
            paso = largo / n
            giro = math.degrees(math.atan2(by - ay, bx - ax))
            for k in range(n):
                t0, t1, tm = k / n, (k + 1) / n, (k + 0.5) / n
                x, y = ax + (bx - ax) * tm, ay + (by - ay) * tm
                z0 = self.suelo(ax + (bx - ax) * t0, ay + (by - ay) * t0)
                z1 = self.suelo(ax + (bx - ax) * t1, ay + (by - ay) * t1)
                if z0 is None or z1 is None:
                    continue
                incl = math.degrees(math.atan2(z1 - z0, paso * 100.0))
                if caja:
                    escala = (paso + 0.02, medidas[1], medidas[2])
                else:
                    escala = (paso / max(0.01, medidas_malla[0]), (ancho / max(0.01, medidas_malla[1])) if ancho else 1.0, 1.0)
                tr = self.transformacion(malla, caja, x, y, (z0 + z1) / 2.0 - hundir_cm, giro, incl, escala)
                self.copia(malla, tr, colision, sombra, distancia_cm)
                n_total += 1
        return n_total

    def linea(self, e):
        c = self.cat.get(e["ref"])
        if not c or len(e.get("puntos", [])) < 2:
            return
        puntos = [tuple(p) for p in e["puntos"]]
        if e.get("cerrada"):
            puntos.append(puntos[0])
        if c.get("modo") == "camino":
            if c.get("pintado"):
                # Pintado en el propio terreno (Tools/terreno_plano.py + material_terreno.py): sin piezas encima
                return
            ancho = float(e.get("ancho") or c.get("ancho") or 3.0)
            malla, caja = self.asset(c)
            med = c.get("medidas") or [TRAMO_CAMINO_M, ancho, 0.06]
            if caja:
                med = [TRAMO_CAMINO_M, ancho, 0.06]
            n = self.a_lo_largo(puntos, med[0], med, malla, caja, med, False, False, 0, float(c.get("hundir_cm", 1.0)), ancho)
            if caja:
                self.aviso("Los caminos sin malla salen como losas blancas planas (provisional)")
        else:
            p = self.cat.get(c.get("pieza"))
            if not p:
                self.aviso("La valla '%s' no tiene pieza en el catalogo" % c["id"])
                return
            malla, caja = self.asset(p)
            n = self.a_lo_largo(puntos, p["medidas"][0], p["medidas"], malla, caja, p["medidas"], True, True, 40000, 5.0)
        hc.informar("  %s (%s): %d tramos" % (e.get("nombre") or e["id"], c["nombre"], n))

    def zona(self, e):
        c = self.cat.get(e["ref"])
        rel = c.get("relleno") if c else None
        dens = float(e.get("densidad", 1.0))
        if not rel or dens <= 0:
            return
        p = self.cat.get(rel["ref"])
        if not p:
            self.aviso("La zona '%s' usa '%s', que no esta en el catalogo" % (c["id"], rel["ref"]))
            return
        malla, caja = self.asset(p)
        if malla is None:
            return
        pol = [tuple(q) for q in e["puntos"]]
        rng = random.Random(zlib.crc32(e["id"].encode("utf-8")))
        puntos = []
        if rel["modo"] == "filas":
            ef = rel["entre_filas"] / math.sqrt(dens)
            paso = rel["paso"] / math.sqrt(dens)
            g = math.radians(float(e.get("giro", 0.0)))
            u, v = (math.cos(g), math.sin(g)), (-math.sin(g), math.cos(g))
            pv = [q[0] * v[0] + q[1] * v[1] for q in pol]
            off = min(pv) + ef / 2.0
            while off < max(pv):
                # Cortes de la fila con el borde de la zona
                cortes = []
                for i in range(len(pol)):
                    a, b = pol[i], pol[(i + 1) % len(pol)]
                    va, vb = a[0] * v[0] + a[1] * v[1], b[0] * v[0] + b[1] * v[1]
                    if (va <= off) != (vb <= off):
                        t = (off - va) / (vb - va)
                        cortes.append((a[0] + (b[0] - a[0]) * t) * u[0] + (a[1] + (b[1] - a[1]) * t) * u[1])
                cortes.sort()
                for s0, s1 in zip(cortes[0::2], cortes[1::2]):
                    s = s0 + paso / 2.0
                    while s < s1:
                        j = 0.12 * paso
                        puntos.append((u[0] * s + v[0] * off + rng.uniform(-j, j), u[1] * s + v[1] * off + rng.uniform(-j, j)))
                        s += paso
                if len(puntos) > MAX_COPIAS_ZONA:
                    break
                off += ef
        else:
            area = abs(sum(pol[i - 1][0] * pol[i][1] - pol[i][0] * pol[i - 1][1] for i in range(len(pol)))) / 2.0
            n = int(round(area / 10000.0 * rel["por_hectarea"] * dens))
            sep = 0.5 * math.sqrt(area / max(1, n))
            x0, x1 = min(q[0] for q in pol), max(q[0] for q in pol)
            y0, y1 = min(q[1] for q in pol), max(q[1] for q in pol)
            intentos = 0
            while len(puntos) < n and intentos < n * 40:
                intentos += 1
                q = (rng.uniform(x0, x1), rng.uniform(y0, y1))
                if dentro(q, pol) and all((q[0] - o[0]) ** 2 + (q[1] - o[1]) ** 2 >= sep * sep for o in puntos[-200:]):
                    puntos.append(q)
        if len(puntos) > MAX_COPIAS_ZONA:
            self.aviso("La zona %s saldria con mas de %d copias: no se rellena (baja la densidad)" % (e["id"], MAX_COPIAS_ZONA))
            return
        alto = p["medidas"][2]
        colision = bool(p.get("colision", alto > 3.0))
        distancia = int(p.get("distancia_m", 0 if alto > 3.0 else 400) * 100)
        hechas = 0
        for (x, y) in puntos:
            z = self.suelo(x, y)
            if z is None:
                continue
            k = rng.uniform(0.85, 1.15)
            giro = rng.uniform(0.0, 360.0)
            em = [v * float(p.get("_k", 1.0)) for v in p.get("escala_malla", (1.0, 1.0, 1.0))]
            escala = tuple(m * k for m in p["medidas"]) if caja else (k * em[0], k * em[1], k * em[2])
            self.copia(malla, self.transformacion(malla, caja, x, y, z - 3.0, giro, 0.0, escala), colision,
                       bool(p.get("sombra", alto >= 1.5)), distancia)
            hechas += 1
        hc.informar("  %s (%s): %d copias de %s" % (e.get("nombre") or e["id"], c["nombre"], hechas, p["nombre"]))

    # --- ambiente: farolas, objetos junto a las casas y la granja, flores, humo y animales ----------------------
    def poner(self, ruta, x, y, giro, escala=(1.0, 1.0, 1.0), roll=0.0, pitch=0.0, z_extra=0.0, z=None, colision=None, distancia=None):
        """Pone una copia de la malla con su centro en (x, y) (m del plano) y apoyada en el suelo (o a la altura z en cm).
        Devuelve la altura de su parte de arriba (cm) o None."""
        m = self.malla_ruta(ruta)
        if not m:
            self.aviso("Falta la malla %s (ambiente): pack de Fab sin anadir?" % ruta)
            return None
        if z is None:
            z = self.suelo(x, y)
            if z is None:
                return None
        rot = unreal.Rotator(roll=roll, pitch=pitch, yaw=giro)
        b = m.get_bounding_box()
        pts = [unreal.MathLibrary.greater_greater_vector_rotator(unreal.Vector(px * escala[0], py * escala[1], pz * escala[2]), rot)
               for px in (b.min.x, b.max.x) for py in (b.min.y, b.max.y) for pz in (b.min.z, b.max.z)]
        x0, x1 = min(q.x for q in pts), max(q.x for q in pts)
        y0, y1 = min(q.y for q in pts), max(q.y for q in pts)
        z0, z1 = min(q.z for q in pts), max(q.z for q in pts)
        wx, wy = self.mundo(x, y)
        pos = unreal.Vector(wx - (x0 + x1) / 2.0, wy - (y0 + y1) / 2.0, z - z0 + z_extra)
        tam = max(x1 - x0, y1 - y0, z1 - z0) / 100.0
        if colision is None:
            colision = tam > 0.6
        if distancia is None:
            distancia = 0 if tam > 2.5 else (12000 if tam > 0.8 else 7000)
        self.copia(m, (pos, rot, unreal.Vector(*escala)), colision, tam > 0.3, distancia)
        return pos.z + z1

    def libre(self, x, y, radio, calles_tambien=True):
        """True si el punto (m del plano) no cae en un edificio ni (si se pide) en una calle o camino."""
        for (hx, hy, a, f, g, _) in self.huellas:
            if abs(hx - x) > 30 or abs(hy - y) > 30:
                continue
            ga = math.radians(g)
            lx = (x - hx) * math.cos(ga) + (y - hy) * math.sin(ga)
            ly = -(x - hx) * math.sin(ga) + (y - hy) * math.cos(ga)
            if abs(lx) < a / 2.0 + radio and abs(ly) < f / 2.0 + radio:
                return False
        if calles_tambien:
            for (_, w, pts) in self.calles:
                if distancia_linea(x, y, pts) < w / 2.0 + radio + 0.4:
                    return False
        return True

    def ambientar(self, amb):
        rng = random.Random(amb.get("semilla", 5))
        n0 = sum(len(v) for v in self.copias.values())
        # Farolas a lo largo de las calles empedradas, a un lado y al otro
        fa = amb.get("farolas")
        farolas = 0
        if fa:
            for (ref, w, pts) in self.calles:
                if ref not in fa["calles"]:
                    continue
                lado = 1
                for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
                    largo = math.hypot(bx - ax, by - ay)
                    if largo < 1.0:
                        continue
                    ux, uy = (bx - ax) / largo, (by - ay) / largo
                    t = fa["cada_m"] / 2.0
                    while t < largo - 3.0:
                        lado = -lado
                        off = w / 2.0 + fa["lado_m"]
                        x, y = ax + ux * t - uy * off * lado, ay + uy * t + ux * off * lado
                        t += fa["cada_m"]
                        if not self.libre(x, y, 0.8, calles_tambien=False) or any(
                                distancia_linea(x, y, p) < w2 / 2.0 + 0.5 for (_, w2, p) in self.calles):
                            continue
                        giro_brazo = math.degrees(math.atan2(-ux * lado, uy * lado))          # el brazo mira hacia la calle
                        alto = fa["alto_m"] * 100.0
                        # Poste: la viga del pack (tumbada a lo largo de Y) puesta de pie
                        larga = self.malla_ruta(fa["poste"]).get_bounding_box()
                        k = alto / max(1.0, larga.max.y - larga.min.y)
                        top = self.poner(fa["poste"], x, y, rng.uniform(0, 360), (1.4, k, 1.4), roll=90.0, colision=True, distancia=20000)
                        if top is None:
                            continue
                        bx_, by_ = x + math.cos(math.radians(giro_brazo)) * 0.45, y + math.sin(math.radians(giro_brazo)) * 0.45
                        kb = 95.0 / max(1.0, larga.max.y - larga.min.y)
                        self.poner(fa["poste"], bx_, by_, giro_brazo + 90.0, (0.9, kb, 0.9), z=top - 14.0, colision=False, distancia=15000)
                        lx, ly = x + math.cos(math.radians(giro_brazo)) * 0.85, y + math.sin(math.radians(giro_brazo)) * 0.85
                        lb = self.malla_ruta(fa["farol"]).get_bounding_box()
                        self.poner(fa["farol"], lx, ly, giro_brazo, (1.5, 1.5, 1.5), z=top - 14.0 - (lb.max.z - lb.min.z) * 1.5 - 4.0,
                                   colision=False, distancia=15000)
                        farolas += 1
        # Objetos junto a las paredes: casas (barriles, cajas, sacos, lena, bancos, flores...) y granja (aperos, paja...)
        grupos = 0
        for clave in ("junto_casas", "granja"):
            cfg = amb.get(clave)
            if not cfg:
                continue
            objetos = cfg["objetos"]
            pesos = [o.get("peso", 1.0) for o in objetos]
            for (hx, hy, a, f, g, ref) in list(self.huellas):
                if ref not in cfg["tipos"]:
                    continue
                for _ in range(rng.randint(*cfg["por_edificio"])):
                    o = rng.choices(objetos, pesos)[0]
                    ga = math.radians(g)
                    lado = rng.randrange(4)
                    sep = rng.uniform(*cfg.get("separacion_m", (0.5, 1.5)))
                    if lado < 2:
                        lx, ly = rng.uniform(-0.42, 0.42) * a, (f / 2.0 + sep) * (1 if lado == 0 else -1)
                        pared = g + (0 if lado == 0 else 180)
                    else:
                        lx, ly = (a / 2.0 + sep) * (1 if lado == 2 else -1), rng.uniform(-0.42, 0.42) * f
                        pared = g + (90 if lado == 2 else -90)
                    cx, cy = hx + lx * math.cos(ga) - ly * math.sin(ga), hy + lx * math.sin(ga) + ly * math.cos(ga)
                    n = rng.randint(*o.get("grupo", (1, 1)))
                    for k in range(n):
                        x, y = cx + rng.uniform(-0.6, 0.6) * (n > 1), cy + rng.uniform(-0.6, 0.6) * (n > 1)
                        if not self.libre(x, y, o.get("radio_m", 0.4)):
                            continue
                        esc = rng.uniform(*o.get("escala", (0.9, 1.1)))
                        giro = pared + (rng.uniform(-12, 12) if o.get("alinear") else rng.uniform(0, 360))
                        self.poner(rng.choice(o["mallas"]), x, y, giro, (esc, esc, esc), roll=o.get("roll", 0.0))
                    grupos += 1
        # Humo en algunas chimeneas
        humo = amb.get("humo")
        humos = 0
        if humo and self.chimeneas:
            sistema = EAL.load_asset(humo["sistema"]) if EAL.does_asset_exist(humo["sistema"]) else None
            for p in self.chimeneas:
                if sistema and rng.random() < humo["fraccion"]:
                    act = hc.crear_actor(sistema, p, None, self.etiqueta, self.carpeta + "/Humo", "%s_Humo_%d" % (self.id, humos))
                    if act:
                        act.set_actor_scale3d(unreal.Vector(*humo.get("escala", (1.0, 1.0, 1.0))))
                        self.actores += 1
                        humos += 1
        # Animales sueltos alrededor de sus corrales (con su animacion en bucle)
        animales = 0
        for an in amb.get("animales", []):
            malla = EAL.load_asset(an["malla"]) if EAL.does_asset_exist(an["malla"]) else None
            anims = [EAL.load_asset(r) for r in an["animaciones"] if EAL.does_asset_exist(r)]
            if not malla or not anims:
                self.aviso("Faltan la malla o las animaciones de %s (pack de Fab sin anadir?)" % an["malla"])
                continue
            for (hx, hy, a, f, g, ref) in self.huellas:
                if ref not in an["tipos"]:
                    continue
                for _ in range(rng.randint(*an["por_edificio"])):
                    for _intento in range(12):
                        r = 0.5 * math.hypot(a, f) + rng.uniform(1.5, an.get("lejos_m", 8.0))
                        ang = rng.uniform(0, 2 * math.pi)
                        x, y = hx + r * math.cos(ang), hy + r * math.sin(ang)
                        if self.libre(x, y, 1.0):
                            break
                    else:
                        continue
                    z = self.suelo(x, y)
                    if z is None:
                        continue
                    wx, wy = self.mundo(x, y)
                    act = hc.crear_actor(malla, unreal.Vector(wx, wy, z + an.get("alto_cm", 0.0)),
                                         unreal.Rotator(roll=0.0, pitch=0.0, yaw=rng.uniform(0, 360)), self.etiqueta, self.carpeta + "/Animales")
                    if not act:
                        continue
                    k = rng.uniform(*an.get("escala", (0.9, 1.1)))
                    act.set_actor_scale3d(unreal.Vector(k, k, k))
                    comp = act.get_editor_property("skeletal_mesh_component")
                    comp.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
                    datos = unreal.SingleAnimationPlayData()
                    datos.set_editor_property("anim_to_play", rng.choice(anims))
                    datos.set_editor_property("saved_looping", True)
                    datos.set_editor_property("saved_playing", True)
                    datos.set_editor_property("saved_position", rng.uniform(0.0, 3.0))
                    comp.set_editor_property("animation_data", datos)
                    comp.set_editor_property("cast_shadow", True)
                    comp.set_editor_property("ld_max_draw_distance", an.get("distancia_m", 120) * 100.0)
                    self.actores += 1
                    animales += 1
        hc.informar("  Ambiente: %d farolas, %d grupos de objetos, %d copias, %d humos, %d animales" % (
            farolas, grupos, sum(len(v) for v in self.copias.values()) - n0, humos, animales))

    # --- copias en sectores -----------------------------------------------------------------------------------
    def crear_sectores(self, z_cm):
        if not self.copias:
            return 0
        clase = hc.clase_cpp("CiudadSector")
        if not clase:
            raise RuntimeError("Falta la clase CiudadSector: compila el proyecto")
        lado = SECTOR_M * 100.0
        sectores = {}
        for clave, lista in self.copias.items():
            for t in lista:
                s = (int(math.floor((t[0].x - self.cx) / lado)), int(math.floor((t[0].y - self.cy) / lado)))
                sectores.setdefault(s, {}).setdefault(clave, []).append(t)
        total = 0
        for (sx, sy), grupos in sorted(sectores.items()):
            act = hc.crear_actor(clase, unreal.Vector(self.cx + (sx + 0.5) * lado, self.cy + (sy + 0.5) * lado, z_cm), None,
                                 self.etiqueta, self.carpeta + "/Copias", "%s_Copias_%d_%d" % (self.id, sx, sy))
            act.set_editor_property("is_spatially_loaded", False)
            for (ruta, colision, sombra, distancia, mats), lista in sorted(grupos.items()):
                tr = [unreal.Transform(pos, rot, esc) for pos, rot, esc in lista]
                act.anadir_copias(EAL.load_asset(ruta), tr, float(distancia), colision, sombra, False)
                if any(mats):
                    # Materiales cambiados por el autor del pack en esa pieza (la misma malla con otra madera, paja...)
                    ism = act.get_editor_property("grupos")[-1]
                    for i, mr in enumerate(mats):
                        if mr:
                            ism.set_material(i, EAL.load_asset(mr.split(".")[0]))
            total += act.total_copias()
            self.actores += 1
        return total


def distancia_linea(x, y, pts):
    d = 1e9
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L))
        d = min(d, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return d


def dentro(q, pol):
    d = False
    j = len(pol) - 1
    for i in range(len(pol)):
        (xi, yi), (xj, yj) = pol[i], pol[j]
        if (yi > q[1]) != (yj > q[1]) and q[0] < (xj - xi) * (q[1] - yi) / (yj - yi) + xi:
            d = not d
        j = i
    return d


def ruta_absoluta(r):
    return r if os.path.isabs(r) else os.path.join(RAIZ, r)


def main():
    args = hc.argumentos()
    if "plano" not in args:
        raise RuntimeError('Falta el argumento "plano", por ejemplo {"plano": "SourceAssets/Planos/plano_O6.json"}')
    # Si hay version adaptada al juego (Tools/adaptar_plano.py: agrandada o movida), se usa esa
    with open(PC.ruta_plano(args["plano"]), encoding="utf-8") as f:
        plano = json.load(f)
    if plano.get("formato") != FORMATO:
        raise RuntimeError("%s no es un plano de Unreal Map Builder" % args["plano"])
    cat = {c["id"]: c for c in plano["catalogo"]["elementos"]}
    kits = {}
    ambiente = None
    if args.get("catalogo"):
        with open(ruta_absoluta(args["catalogo"]), encoding="utf-8") as f:
            extra = json.load(f)
        for c in extra["elementos"]:
            cat[c["id"]] = c
        ambiente = extra.get("ambiente")
        if extra.get("kits_archivo"):
            ruta_kits = ruta_absoluta(extra["kits_archivo"])
            if os.path.exists(ruta_kits):
                with open(ruta_kits, encoding="utf-8") as f:
                    kits = json.load(f)["kits"]
            else:
                hc.informar("AVISO: no existe %s: ejecuta antes extraer_kits.py" % extra["kits_archivo"])
    if not hc.abrir_mapa(RUTA_MAPA):
        return
    b = Constructor(plano, cat, bool(args.get("solo_cajas")), kits)
    b.calles = []
    if ambiente:
        b.materiales = {k: [m for m in v] for k, v in ambiente.get("materiales", {}).items()
                        if all(EAL.does_asset_exist(m) for m in v if m)}
    for e in plano["elementos"]:
        c = cat.get(e["ref"], {})
        if e["tipo"] == "linea" and c.get("modo") == "camino" and len(e.get("puntos", [])) >= 2:
            b.calles.append((e["ref"], float(e.get("ancho") or c.get("ancho") or 3.0), [tuple(p) for p in e["puntos"]]))
    hc.borrar_por_etiqueta(b.etiqueta)
    elementos = plano["elementos"]
    hc.informar("Plano de %s (%s): %d elementos" % (b.id, plano["asentamiento"]["nombre"], len(elementos)))
    aplanar = [e for e in elementos if e["tipo"] == "terreno"]
    if aplanar:
        b.aviso("Hay %d zonas para aplanar el terreno: esta version todavia no cambia el terreno" % len(aplanar))
    for e in elementos:
        if e["tipo"] == "zona":
            b.zona(e)
    for e in elementos:
        if e["tipo"] == "linea":
            b.linea(e)
    for e in elementos:
        if e["tipo"] in ("edificio", "objeto"):
            b.edificio(e)
    if ambiente and not b.solo_cajas:
        b.ambientar(ambiente)
    copias = b.crear_sectores(plano["asentamiento"].get("suelo_m", 0.0) * 100.0)
    hc.informar("Hecho: %d actores, %d edificios con kit y %d copias. Avisos: %d" % (
        b.actores, getattr(b, "kits_puestos", 0), copias, len(b.avisos)))
    hc.guardar_todo()


try:
    main()
except Exception as e:  # noqa: BLE001
    import traceback
    hc.error("Fallo: %s\n%s" % (e, traceback.format_exc()))
hc.terminar()
