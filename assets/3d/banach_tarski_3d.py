"""Escena 3D sincronizada con la locución para Blender headless: Paradoja de Banach-Tarski.

Lee automáticamente ``linea_de_tiempo.json`` (si existe junto a ``--salida``) para clavar cada
transformación visual en el segundo exacto en que habla la voz:

  1. Gancho    (0.00 – 4.40 s): 1 esfera sólida entera girando limpia bajo el titular.
  2. Enunciado (4.40 – 7.83 s): Se iluminan las 5 costuras fractales dividiendo la esfera en 5 colores.
  3. Paso 1    (7.83 – 13.50 s): «Cortas la esfera en solo cinco piezas…» → se abre en 5 piezas 3D
                                sólidas con paredes fractales claramente contables (1..5).
  4. Paso 2    (13.50 – 19.63 s): «Con el Axioma de Elección las rearmas y obtienes dos esferas…» →
                                 3 piezas viajan a la izquierda y 2 a la derecha, rotan desdoblando
                                 las regiones complementarias y encajan en 2 esferas completas iguales.
  5. Resultado + Reto + Cierre (19.63 – 30.60 s): Las 2 esferas sólidas idénticas (cian #00E5FF y
                                 amarillo #FFD600) giran limpias en la franja despejada sin tapar texto.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def _parsear_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", default="banach_tarski_3d.mp4")
    parser.add_argument("--ancho", type=int, default=1080)
    parser.add_argument("--alto", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--duracion", type=float, default=30.6)
    return parser.parse_args(argv)


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _cargar_tiempos(carpeta_salida: Path) -> dict[str, float]:
    """Obtiene los segundos exactos de inicio de cada bloque desde linea_de_tiempo.json."""
    tiempos = {
        "gancho": 0.0,
        "enunciado": 4.40,
        "paso 1": 7.833,
        "paso 2": 13.50,
        "resultado": 19.633,
        "reto": 25.567,
        "cierre": 28.033,
        "duracion_total": 30.60,
    }
    ruta = carpeta_salida / "linea_de_tiempo.json"
    if not ruta.exists():
        return tiempos
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if datos.get("duracion_total"):
            tiempos["duracion_total"] = max(float(datos["duracion_total"]) + 0.3, 30.6)
        for b in datos.get("bloques", []):
            sec = str(b.get("seccion", "")).strip().lower()
            if sec in tiempos and "inicio" in b:
                tiempos[sec] = float(b["inicio"])
    except Exception:
        pass
    return tiempos


def _region_de_cara(nx: float, ny: float, nz: float) -> int:
    """Particiona la esfera unidad en 5 regiones con costuras onduladas tipo rompecabezas fractal."""
    ang = math.atan2(ny, nx)
    z_corona = 0.42 + 0.14 * math.sin(3.0 * ang) + 0.06 * math.cos(7.0 * ang)
    if nz > z_corona:
        return 0
    ang_twist = (ang + 0.85 * nz + 0.15 * math.sin(6.0 * nz * math.pi) + 0.08 * math.cos(5.0 * ang)) % math.tau
    cuadrante = int(ang_twist / (math.tau / 4.0)) % 4
    return 1 + cuadrante


def _construir_mallas_5_piezas(radio_ext: float = 0.62, radio_int: float = 0.30):
    """Construye 5 mallas 3D sólidas cerradas (cáscara exterior + núcleo interior + paredes fractales).

    Devuelve lista de ``(mesh_pieza, vector_direccion_unitario)`` para ``k = 0..4``.
    Cuando todas están en ``(0, 0, 0)``, encajan formando 1 esfera continua sin huecos.
    """
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    bm_src = bmesh.new()
    bmesh.ops.create_icosphere(bm_src, subdivisions=5, radius=1.0)
    bm_src.verts.ensure_lookup_table()
    bm_src.faces.ensure_lookup_table()

    verts_unit = [(v.co.x, v.co.y, v.co.z) for v in bm_src.verts]
    caras_por_pieza: list[list[tuple[int, int, int]]] = [[] for _ in range(5)]

    for f in bm_src.faces:
        c = f.calc_center_median()
        largo = max(1e-8, c.length)
        reg = _region_de_cara(c.x / largo, c.y / largo, c.z / largo)
        idxs = [v.index for v in f.verts]
        if len(idxs) == 3:
            caras_por_pieza[reg].append((idxs[0], idxs[1], idxs[2]))

    bm_src.free()

    resultado = []
    for k in range(5):
        tris = caras_por_pieza[k]
        usados = sorted({i for tri in tris for i in tri})
        mapa_ext: dict[int, int] = {}
        mapa_int: dict[int, int] = {}
        co_lista: list[tuple[float, float, float]] = []

        sx = sy = sz = 0.0
        for orig_i in usados:
            ux, uy, uz = verts_unit[orig_i]
            sx += ux
            sy += uy
            sz += uz
            mapa_ext[orig_i] = len(co_lista)
            co_lista.append((ux * radio_ext, uy * radio_ext, uz * radio_ext))
            mapa_int[orig_i] = len(co_lista)
            co_lista.append((ux * radio_int, uy * radio_int, uz * radio_int))

        norm_d = math.sqrt(sx * sx + sy * sy + sz * sz) or 1.0
        dir_unit = (sx / norm_d, sy / norm_d, sz / norm_d)

        # Detectar aristas de borde (las que pertenecen a 1 solo triángulo de la pieza)
        conteo_aristas: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for a, b, c in tris:
            for u, v in ((a, b), (b, c), (c, a)):
                clave = (u, v) if u < v else (v, u)
                conteo_aristas.setdefault(clave, []).append((u, v))

        caras_finales: list[tuple[int, ...]] = []
        mat_indices: list[int] = []

        # Superficie exterior (material 0: Fresnel principal) y núcleo interior (material 1: pared brillante)
        for a, b, c in tris:
            caras_finales.append((mapa_ext[a], mapa_ext[b], mapa_ext[c]))
            mat_indices.append(0)
            caras_finales.append((mapa_int[a], mapa_int[c], mapa_int[b]))
            mat_indices.append(1)

        # Paredes laterales fractales donde se cortó la pieza (material 1: borde luminoso)
        for orientadas in conteo_aristas.values():
            if len(orientadas) == 1:
                u, v = orientadas[0]
                caras_finales.append((mapa_ext[u], mapa_int[u], mapa_int[v], mapa_ext[v]))
                mat_indices.append(1)

        mesh = bpy.data.meshes.new(f"MeshPieza_{k}")
        mesh.from_pydata(co_lista, [], caras_finales)
        for poly, m_idx in zip(mesh.polygons, mat_indices):
            poly.material_index = m_idx
            poly.use_smooth = m_idx == 0
        mesh.update()
        resultado.append((mesh, dir_unit))

    return resultado


def _crear_material_fresnel_dinamico(nombre: str, color_pieza, color_final):
    """Material Fresnel que mezcla dinámicamente:
    - modo_pieza (Value node 'ModoPieza' 0..1): 0 = cian unificado inicial, 1 = color propio de las 5 piezas
    - modo_final (Value node 'ModoFinal' 0..1): 1 = color unificado de la esfera final (izq cian / der oro)
    """
    import bpy  # type: ignore[import-not-found]

    cian_base = (0.0, 0.898, 1.0, 1.0)
    mat = bpy.data.materials.new(nombre)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.44
    pow_n = nt.nodes.new("ShaderNodeMath")
    pow_n.operation = "POWER"
    pow_n.inputs[1].default_value = 2.35

    val_pieza = nt.nodes.new("ShaderNodeValue")
    val_pieza.name = "ModoPieza"
    val_pieza.outputs[0].default_value = 0.0

    val_final = nt.nodes.new("ShaderNodeValue")
    val_final.name = "ModoFinal"
    val_final.outputs[0].default_value = 0.0

    # Mezcla de color de borde: cian_base -> color_pieza -> color_final
    mix_borde_1 = nt.nodes.new("ShaderNodeMix")
    mix_borde_1.data_type = "RGBA"
    mix_borde_1.inputs[6].default_value = cian_base
    mix_borde_1.inputs[7].default_value = color_pieza

    mix_borde_2 = nt.nodes.new("ShaderNodeMix")
    mix_borde_2.data_type = "RGBA"
    mix_borde_2.inputs[7].default_value = color_final

    # Núcleo oscuro teñido al 8 % del color activo para volumen limpio
    mul_core = nt.nodes.new("ShaderNodeMix")
    mul_core.data_type = "RGBA"
    mul_core.inputs[0].default_value = 0.11
    mul_core.inputs[6].default_value = (0.004, 0.006, 0.010, 1.0)

    em_core = nt.nodes.new("ShaderNodeEmission")
    em_core.inputs["Strength"].default_value = 1.0

    em_rim = nt.nodes.new("ShaderNodeEmission")
    em_rim.inputs["Strength"].default_value = 2.15

    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(val_pieza.outputs[0], mix_borde_1.inputs[0])
    nt.links.new(val_final.outputs[0], mix_borde_2.inputs[0])
    nt.links.new(mix_borde_1.outputs[2], mix_borde_2.inputs[6])
    nt.links.new(mix_borde_2.outputs[2], em_rim.inputs["Color"])
    nt.links.new(mix_borde_2.outputs[2], mul_core.inputs[7])
    nt.links.new(mul_core.outputs[2], em_core.inputs["Color"])

    nt.links.new(lw.outputs["Facing"], pow_n.inputs[0])
    nt.links.new(pow_n.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(em_core.outputs["Emission"], mix_sh.inputs[1])
    nt.links.new(em_rim.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat, val_pieza, val_final


def _crear_material_pared(nombre: str, color):
    """Material Fresnel oscuro cristalino para las paredes internas del corte (evita mancha plana)."""
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new(nombre)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    pow_n = nt.nodes.new("ShaderNodeMath")
    pow_n.operation = "POWER"
    pow_n.inputs[1].default_value = 1.8
    em_core = nt.nodes.new("ShaderNodeEmission")
    em_core.inputs["Color"].default_value = (color[0] * 0.22, color[1] * 0.22, color[2] * 0.22, 1.0)
    em_core.inputs["Strength"].default_value = 1.0
    em_rim = nt.nodes.new("ShaderNodeEmission")
    em_rim.inputs["Color"].default_value = color
    em_rim.inputs["Strength"].default_value = 1.85
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], pow_n.inputs[0])
    nt.links.new(pow_n.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(em_core.outputs["Emission"], mix_sh.inputs[1])
    nt.links.new(em_rim.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def construir_escena() -> None:
    import bpy  # type: ignore[import-not-found]

    args = _parsear_args()
    salida_path = Path(args.salida).resolve()
    tiempos = _cargar_tiempos(salida_path.parent)

    t_enun = tiempos["enunciado"]       # ~4.40 s
    t_p1 = tiempos["paso 1"]            # ~7.83 s ("Cortas la esfera en solo cinco piezas...")
    t_p2 = tiempos["paso 2"]            # ~13.50 s ("Con el Axioma de Elección las rearmas...")
    t_res = tiempos["resultado"]        # ~19.63 s ("Tu intuición solo sirve para lo finito...")
    dur_total = max(args.duracion, tiempos["duracion_total"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    motores = set(bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys())
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in motores else "CYCLES"
    if hasattr(scene, "eevee"):
        for attr, val in (("taa_render_samples", 24), ("use_bloom", True)):
            if hasattr(scene.eevee, attr):
                setattr(scene.eevee, attr, val)

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    scene.render.resolution_x = args.ancho
    scene.render.resolution_y = args.alto
    scene.render.fps = args.fps
    scene.frame_start = 1
    total_frames = max(60, int(round(dur_total * args.fps)))
    scene.frame_end = total_frames

    frames_dir = salida_path.parent / "frames_3d"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_file_extension = True
    scene.render.filepath = str(frames_dir / "frame_")

    # Fondo negro carbón puro #0B0D12
    world = bpy.data.worlds.new("StudioPuro")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.0033, 0.0040, 0.0060, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    # 5 colores contrastantes nítidos (Standard sRGB) para las 5 piezas no medibles
    colores_5 = [
        (0.0, 0.898, 1.0, 1.0),    # Pieza 1: Cian eléctrico #00E5FF
        (1.0, 0.839, 0.0, 1.0),    # Pieza 2: Amarillo solar #FFD600
        (0.96, 0.98, 1.0, 1.0),    # Pieza 3: Blanco puro #F5FAFF
        (1.0, 0.30, 0.43, 1.0),    # Pieza 4: Coral intenso #FF4D6D
        (0.06, 0.82, 0.54, 1.0),   # Pieza 5: Verde esmeralda #10D18A
    ]
    cian_final = (0.0, 0.898, 1.0, 1.0)
    oro_final = (1.0, 0.839, 0.0, 1.0)

    mallas = _construir_mallas_5_piezas(radio_ext=0.50, radio_int=0.24)

    # Abanico horizontal con aire limpio entre las 5 piezas dentro de la banda segura
    pentagono_xz = [
        (0.0, 0.34),
        (-0.98, 0.22),
        (0.98, 0.22),
        (-0.56, -0.34),
        (0.56, -0.34),
    ]

    # Dos padres vacíos para rotar cada esfera completa como unidad
    raiz_izq = bpy.data.objects.new("RaizEsferaIzq", None)
    raiz_der = bpy.data.objects.new("RaizEsferaDer", None)
    scene.collection.objects.link(raiz_izq)
    scene.collection.objects.link(raiz_der)

    # Reparto real tipo Banach-Tarski: piezas {0, 1, 2} van a la esfera izquierda;
    # piezas {3, 4} van a la esfera derecha, y las faltantes se desdoblan por rotación.
    primarias_izq = {0, 1, 2}
    primarias_der = {3, 4}

    piezas_izq = []
    piezas_der = []
    controles_color = []

    for k, (mesh_base, dir_u) in enumerate(mallas):
        mat_p = _crear_material_pared(f"Pared_{k}", colores_5[k])

        # Copia para Esfera Izquierda
        m_izq = mesh_base.copy()
        mat_f_izq, vp_i, vf_i = _crear_material_fresnel_dinamico(f"FresnelIzq_{k}", colores_5[k], cian_final)
        m_izq.materials.append(mat_f_izq)
        m_izq.materials.append(mat_p)
        obj_i = bpy.data.objects.new(f"Izq_Pieza_{k}", m_izq)
        obj_i.parent = raiz_izq
        scene.collection.objects.link(obj_i)
        piezas_izq.append((k, obj_i, dir_u))
        controles_color.append((vp_i, vf_i))

        # Copia para Esfera Derecha
        m_der = mesh_base.copy()
        mat_f_der, vp_d, vf_d = _crear_material_fresnel_dinamico(f"FresnelDer_{k}", colores_5[k], oro_final)
        m_der.materials.append(mat_f_der)
        m_der.materials.append(mat_p)
        obj_d = bpy.data.objects.new(f"Der_Pieza_{k}", m_der)
        obj_d.parent = raiz_der
        scene.collection.objects.link(obj_d)
        piezas_der.append((k, obj_d, dir_u))
        controles_color.append((vp_d, vf_d))

    # Puntos clave densos alrededor de cada transición de voz
    hitos_frames = [
        1,
        int(t_enun * args.fps),
        int((t_enun + 0.9) * args.fps),
        int(t_p1 * args.fps),
        int((t_p1 + 1.4) * args.fps),
        int((t_p2 - 0.15) * args.fps),
        int(t_p2 * args.fps),
        int((t_p2 + 2.0) * args.fps),
        int((t_p2 + 4.4) * args.fps),
        int((t_p2 + 5.5) * args.fps),
        int(t_res * args.fps),
        total_frames,
    ]
    pasos = sorted(set(list(range(1, total_frames + 1, 4)) + [max(1, min(total_frames, h)) for h in hitos_frames]))

    # Banda vertical exacta entre las tarjetas centrales (z ≈ -0.15) y los subtítulos a y=0.74 (z ≈ -1.32)
    z_gancho = -0.68
    z_cuerpo = -0.76
    x_sep_final = 0.82

    for f in pasos:
        t = (f - 1) / args.fps

        # 1. Control de color de las piezas:
        #    0..t_enun: 0 (1 esfera cian uniforme)
        #    t_enun..t_p2+4.5: 1 (5 colores distintos claramente identificables)
        #    t_p2+4.5..t_res: pasa a ModoFinal=1 (esfera izq cian #00E5FF, esfera der amarillo #FFD600)
        if t < t_enun:
            modo_pieza = 0.0
            modo_final = 0.0
        elif t < t_p2 + 4.2:
            modo_pieza = _ease((t - t_enun) / 0.85)
            modo_final = 0.0
        else:
            modo_pieza = 1.0
            modo_final = _ease((t - (t_p2 + 4.2)) / 1.2)

        for vp, vf in controles_color:
            vp.outputs[0].default_value = modo_pieza
            vf.outputs[0].default_value = modo_final
            vp.outputs[0].keyframe_insert(data_path="default_value", frame=f)
            vf.outputs[0].keyframe_insert(data_path="default_value", frame=f)

        # 2. Posición y rotación de los dos centros de esfera (RaizEsferaIzq y RaizEsferaDer)
        if t < t_enun:
            # Gancho: 1 esfera sólida más grande en la zona media-baja despejada
            z_base = z_gancho
            x_centro = 0.0
            esc_raiz = 1.15
            rot_z = t * 0.85
            rot_x = 0.28
        elif t < t_p1:
            # Enunciado ("Paradoja de Banach-Tarski"): baja suavemente a z_cuerpo mientras muestra las 5 costuras
            u = _ease((t - t_enun) / 0.9)
            z_base = z_gancho + (z_cuerpo - z_gancho) * u
            x_centro = 0.0
            esc_raiz = 1.15 - 0.15 * u
            rot_z = t * 0.80
            rot_x = 0.28 + 0.12 * u
        elif t < t_p2:
            # Paso 1 ("Cortas la esfera en solo cinco piezas..."): centro quieto de frente para contar las 5 piezas
            u = _ease((t - t_p1) / 1.1)
            z_base = z_cuerpo
            x_centro = 0.0
            esc_raiz = 1.0 - 0.16 * u
            rot_base = t_p1 * 0.80
            rot_z = rot_base * (1.0 - u) + 0.16 * math.sin((t - t_p1) * 0.8) * u
            rot_x = 0.40 * (1.0 - u) + 0.15 * u
        else:
            # Paso 2 en adelante ("las rearmas y obtienes dos esferas idénticas"): se abren a izq y der
            u_sep = _ease((t - t_p2) / 2.0)
            z_base = z_cuerpo
            x_centro = x_sep_final * u_sep
            esc_raiz = 0.84 + 0.12 * u_sep
            rot_z = (t - t_p2) * 0.75
            rot_x = 0.25

        raiz_izq.location = (-x_centro, 0.0, z_base)
        raiz_der.location = (x_centro, 0.0, z_base)
        raiz_izq.scale = (esc_raiz, esc_raiz, esc_raiz)
        raiz_der.scale = (esc_raiz, esc_raiz, esc_raiz)
        raiz_izq.rotation_euler = (rot_x, 0.0, rot_z)
        raiz_der.rotation_euler = (rot_x, 0.0, -rot_z if t >= t_p2 else rot_z)

        for r_obj in (raiz_izq, raiz_der):
            r_obj.keyframe_insert(data_path="location", frame=f)
            r_obj.keyframe_insert(data_path="scale", frame=f)
            r_obj.keyframe_insert(data_path="rotation_euler", frame=f)

        # 3. Coreografía individual de las 5 piezas en cada grupo
        for es_izq, lista_piezas, primarias in (
            (True, piezas_izq, primarias_izq),
            (False, piezas_der, primarias_der),
        ):
            for k, obj, (dx, dy, dz) in lista_piezas:
                es_primaria = k in primarias
                px, pz = pentagono_xz[k]

                if t < t_enun:
                    # 1 esfera cerrada perfecta; las secundarias ocultas para evitar doble geometría
                    loc = (0.0, 0.0, 0.0)
                    rot_p = (0.0, 0.0, 0.0)
                    sc = 1.0 if es_primaria else 0.0001
                elif t < t_p1:
                    # Se abren apenas una rendija (0.055) para que brillen las 5 costuras fractales
                    u = _ease((t - t_enun) / 0.85)
                    rendija = 0.055 * u
                    loc = (dx * rendija, dy * rendija, dz * rendija)
                    rot_p = (0.0, 0.0, 0.0)
                    sc = 1.0 if es_primaria else 0.0001
                elif t < t_p2:
                    # Paso 1: ¡SE CORTA EN 5 PIEZAS SÓLIDAS CONTABLES!
                    u = _ease((t - t_p1) / 1.25)
                    flote = 0.04 * math.sin((t - t_p1) * 2.1 + k * 1.2) * u
                    ox = dx * 0.055 * (1.0 - u) + px * u
                    oy = dy * 0.055 * (1.0 - u) - 0.15 * u
                    oz = dz * 0.055 * (1.0 - u) + (pz + flote) * u
                    loc = (ox, oy, oz)
                    # Leve giro individual para mostrar el espesor 3D y las paredes fractales del corte
                    giro = u * 0.42
                    rot_p = (giro * (0.6 if k % 2 == 0 else -0.5), giro * 0.35, giro * (0.5 if k < 3 else -0.6))
                    sc = 1.0 if es_primaria else 0.0001
                elif t < t_p2 + 2.0:
                    # Inicio Paso 2 (13.5..15.5 s): 3 piezas viajan a la izquierda y 2 a la derecha
                    u = _ease((t - t_p2) / 1.9)
                    loc = (px * (1.0 - 0.55 * u), -0.15 * (1.0 - u), pz * (1.0 - 0.55 * u))
                    giro = 0.42 * (1.0 - 0.4 * u)
                    rot_p = (giro * 0.5, giro * 0.3, giro * 0.5)
                    sc = 1.0 if es_primaria else 0.0001
                elif t < t_p2 + 4.6:
                    # Rearmado por Axioma de Elección (15.5..18.1 s):
                    # Las piezas rotan y desdoblan las regiones complementarias hasta cerrar las 2 esferas
                    u = _ease((t - (t_p2 + 2.0)) / 2.4)
                    rem = 1.0 - u
                    loc = (px * 0.45 * rem, 0.0, pz * 0.45 * rem)
                    if es_primaria:
                        rot_p = (0.25 * rem, 0.18 * rem, 0.25 * rem)
                        sc = 1.0
                    else:
                        # Nace girando 180° desde las piezas presentes y encaja exacto en su hueco
                        ang_desdoble = math.pi * (1.0 - u) * (1.0 if es_izq else -1.0)
                        rot_p = (0.35 * rem, ang_desdoble, 0.0)
                        sc = max(0.001, _ease((t - (t_p2 + 2.0)) / 1.4))
                else:
                    # Desde t ≈ 18.1 s ("dos esferas idénticas a la original") hasta el final:
                    # LAS 10 PIEZAS (5 izq + 5 der) ENCAJADAS AL 100 % FORMANDO 2 ESFERAS SÓLIDAS COMPLETAS
                    loc = (0.0, 0.0, 0.0)
                    rot_p = (0.0, 0.0, 0.0)
                    sc = 1.0

                obj.location = loc
                obj.rotation_euler = rot_p
                obj.scale = (sc, sc, sc)
                obj.keyframe_insert(data_path="location", frame=f)
                obj.keyframe_insert(data_path="rotation_euler", frame=f)
                obj.keyframe_insert(data_path="scale", frame=f)

    # Cámara vertical 9:16 nítida (sin DOF)
    bpy.ops.object.camera_add(location=(0.0, -7.2, 0.0), rotation=(math.radians(90.0), 0.0, 0.0))
    cam = bpy.context.active_object
    cam.data.lens = 42
    cam.data.dof.use_dof = False
    scene.camera = cam


if __name__ == "__main__":
    construir_escena()
