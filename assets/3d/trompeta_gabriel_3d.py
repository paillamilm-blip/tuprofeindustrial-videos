"""Trompeta de Gabriel 3D fiel a ``referencia/trompeta_gabriel_ref.jpg`` (Blender 4.x / 5.x EEVEE).

Incluye los elementos matemáticos clave de la referencia:
  1. Grilla cartesiana 3D en perspectiva (plano de referencia con profundidad real).
  2. Ejes 3D (X, Y, Z) con flechas atravesando la figura.
  3. Trompeta de vidrio translúcido + malla wireframe fina (anillos + meridianos blanco/celeste).
  4. Líquido / pintura cian brillante llenando el interior (V = π finito).
  5. Sin partículas decorativas: cada elemento explica la paradoja.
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
    parser.add_argument("--salida", default="trompeta_gabriel_3d.mp4")
    parser.add_argument("--ancho", type=int, default=1080)
    parser.add_argument("--alto", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--duracion", type=float, default=30.0)
    return parser.parse_args(argv)


def _look_at(obj, target: tuple[float, float, float]) -> None:
    from mathutils import Vector  # type: ignore[import-not-found]

    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _cargar_tiempos(carpeta_salida: Path, defecto_dur: float) -> dict[str, float]:
    tiempos = {
        "duracion_total": defecto_dur,
        "paso1_ini": 10.333,
        "paso1_fin": 13.367,
        "paso2_ini": 13.367,
        "paso2_fin": 17.800,
    }
    ruta = carpeta_salida / "linea_de_tiempo.json"
    if ruta.exists():
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
            if datos.get("duracion_total"):
                tiempos["duracion_total"] = max(float(datos["duracion_total"]), 18.0)
            for b in datos.get("bloques", []):
                sec = str(b.get("seccion", "")).lower()
                ini = float(b.get("inicio", 0.0))
                dur = float(b.get("duracion", 0.0))
                if "paso 1" in sec:
                    tiempos["paso1_ini"] = ini
                    tiempos["paso1_fin"] = ini + dur
                elif "paso 2" in sec:
                    tiempos["paso2_ini"] = ini
                    tiempos["paso2_fin"] = ini + dur
        except Exception:
            pass
    return tiempos


def _crear_material_wireframe_animado():
    """Wireframe blanco/celeste con onda luminosa viajera hacia +X (enfatiza área infinita)."""
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new("WireMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")

    # Fase de la onda viajera (se anima con keyframes en frame loop)
    sub = nt.nodes.new("ShaderNodeMath")
    sub.name = "OndaFase"
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = -2.5

    abs_n = nt.nodes.new("ShaderNodeMath")
    abs_n.operation = "ABSOLUTE"

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.clamp = True
    map_r.inputs["From Min"].default_value = 0.0
    map_r.inputs["From Max"].default_value = 1.20
    map_r.inputs["To Min"].default_value = 1.0
    map_r.inputs["To Max"].default_value = 0.0

    # Multiplicador de intensidad del pulso (alto durante paso 2 "superficie crece sin límite")
    mult = nt.nodes.new("ShaderNodeMath")
    mult.name = "OndaIntensidad"
    mult.operation = "MULTIPLY"
    mult.inputs[1].default_value = 0.25

    em_base = nt.nodes.new("ShaderNodeEmission")
    em_base.inputs["Color"].default_value = (0.68, 0.86, 0.98, 1.0)
    em_base.inputs["Strength"].default_value = 1.05

    em_pulso = nt.nodes.new("ShaderNodeEmission")
    em_pulso.inputs["Color"].default_value = (1.0, 0.82, 0.0, 1.0)
    em_pulso.inputs["Strength"].default_value = 1.65

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], sub.inputs[0])
    nt.links.new(sub.outputs["Value"], abs_n.inputs[0])
    nt.links.new(abs_n.outputs["Value"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], mult.inputs[0])
    nt.links.new(mult.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(em_base.outputs["Emission"], mix.inputs[1])
    nt.links.new(em_pulso.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat, sub, mult


def _crear_etiqueta_3d(nombre: str, texto: str, loc: tuple[float, float, float], mat, tam: float = 0.28):
    """Texto 3D minimalista para ejes X, Y, Z y marca 1."""
    import bpy  # type: ignore[import-not-found]

    bpy.ops.object.text_add(location=loc)
    obj = bpy.context.active_object
    obj.name = nombre
    obj.data.body = texto
    obj.data.size = tam
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    obj.data.extrude = 0.008
    obj.data.materials.append(mat)
    return obj


def _crear_emision(nombre: str, color, fuerza: float = 1.0):
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new(nombre)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = fuerza
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _crear_vidrio_translucido(nombre: str):
    """Vidrio fino translúcido azulado para ver el líquido interior con nitidez en EEVEE Standard."""
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new(nombre)
    mat.use_nodes = True
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    em_base = nt.nodes.new("ShaderNodeEmission")
    em_base.inputs["Color"].default_value = (0.35, 0.72, 0.96, 1.0)
    em_base.inputs["Strength"].default_value = 0.55

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    pow_n = nt.nodes.new("ShaderNodeMath")
    pow_n.operation = "POWER"
    pow_n.inputs[1].default_value = 1.9

    # Transparencia controlada: centro muy claro (~0.10), borde brillante (~0.52)
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.clamp = True
    map_r.inputs["From Min"].default_value = 0.0
    map_r.inputs["From Max"].default_value = 1.0
    map_r.inputs["To Min"].default_value = 0.08
    map_r.inputs["To Max"].default_value = 0.52

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], pow_n.inputs[0])
    nt.links.new(pow_n.outputs["Value"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em_base.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _crear_material_liquido():
    """Pintura/líquido cian luminoso con gradiente suave desde el fondo al borde superficial."""
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new("LiquidoCianMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    pow_n = nt.nodes.new("ShaderNodeMath")
    pow_n.operation = "POWER"
    pow_n.inputs[1].default_value = 1.7

    em_core = nt.nodes.new("ShaderNodeEmission")
    em_core.inputs["Color"].default_value = (0.02, 0.52, 0.88, 1.0)
    em_core.inputs["Strength"].default_value = 0.95

    em_rim = nt.nodes.new("ShaderNodeEmission")
    em_rim.inputs["Color"].default_value = (0.18, 0.94, 1.0, 1.0)
    em_rim.inputs["Strength"].default_value = 1.85

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], pow_n.inputs[0])
    nt.links.new(pow_n.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(em_core.outputs["Emission"], mix.inputs[1])
    nt.links.new(em_rim.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _x_world(x: float, x_min: float = 1.0) -> float:
    return (x - x_min) * 0.46 - 1.55


def _crear_malla_trompeta(x_min=1.0, x_max=13.0, nx=28, ntheta=36, r_scale=0.86):
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    bm = bmesh.new()
    rings = []
    for i in range(nx + 1):
        t = i / nx
        x = x_min + (x_max - x_min) * (t ** 1.45)
        r = r_scale / x
        xw = _x_world(x, x_min)
        ring = []
        for j in range(ntheta):
            ang = (j / ntheta) * math.tau
            ring.append(bm.verts.new((xw, r * math.cos(ang), r * math.sin(ang))))
        rings.append(ring)

    for i in range(nx):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(ntheta):
            jn = (j + 1) % ntheta
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("TrompetaVidrioMesh")
    bm.to_mesh(mesh)
    bm.free()
    if hasattr(mesh, "shade_smooth"):
        mesh.shade_smooth()
    mesh.update()
    return mesh


def _crear_malla_liquido(x_min=1.0, x_max=4.8, nx=48, ntheta=32, r_scale=0.81, z_nivel=-0.10):
    """Volumen interior de pintura cian llenando la parte inferior de la campana con tapa suave."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    bm = bmesh.new()
    rings_liq = []
    for i in range(nx + 1):
        t = i / nx
        x = x_min + (x_max - x_min) * (t ** 1.25)
        r = r_scale / x
        xw = _x_world(x, x_min)
        ola = 0.028 * math.sin(t * math.pi * 3.0) * (1.0 - t)
        nivel = max(-r * 0.65, min(z_nivel + ola, r * 0.72))
        sin_lim = max(-0.98, min(0.98, nivel / max(r, 1e-5)))
        ang_max = math.asin(sin_lim)
        # Arco inferior desde pi - ang_max hasta 2*pi + ang_max
        a_ini = math.pi - ang_max
        a_fin = math.tau + ang_max
        ring = []
        for j in range(ntheta + 1):
            ang = a_ini + (a_fin - a_ini) * (j / ntheta)
            ring.append(bm.verts.new((xw, r * math.cos(ang), r * math.sin(ang))))
        rings_liq.append(ring)

    # Superficie curva inferior
    for i in range(nx):
        r0, r1 = rings_liq[i], rings_liq[i + 1]
        for j in range(ntheta):
            bm.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1]))

    # Superficie libre superior (tapa de pintura ondulada)
    for i in range(nx):
        bm.faces.new((rings_liq[i][0], rings_liq[i][-1], rings_liq[i + 1][-1], rings_liq[i + 1][0]))

    # Tapa frontal en x = 1 (menisco visible en la boca)
    bm.faces.new(list(rings_liq[0]))
    bm.faces.new(list(reversed(rings_liq[-1])))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("LiquidoInteriorMesh")
    bm.to_mesh(mesh)
    bm.free()
    if hasattr(mesh, "shade_smooth"):
        mesh.shade_smooth()
    mesh.update()
    return mesh


def _crear_grilla_3d(z_plano: float = -1.15, x_min=-4.2, x_max=5.8, y_min=-4.2, y_max=4.2, paso=0.75):
    """Plano cartesiano 3D fino debajo de la trompeta para dar suelo y profundidad real."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    bm = bmesh.new()
    x = x_min
    while x <= x_max + 1e-4:
        v0 = bm.verts.new((x, y_min, z_plano))
        v1 = bm.verts.new((x, y_max, z_plano))
        bm.edges.new((v0, v1))
        x += paso
    y = y_min
    while y <= y_max + 1e-4:
        v0 = bm.verts.new((x_min, y, z_plano))
        v1 = bm.verts.new((x_max, y, z_plano))
        bm.edges.new((v0, v1))
        y += paso

    mesh = bpy.data.meshes.new("Grilla3DMesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Grilla3D", mesh)
    bpy.context.scene.collection.objects.link(obj)
    # Grosor visible en EEVEE mediante Skin/Convert a curva
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="CURVE")
    obj.data.bevel_depth = 0.008
    obj.data.bevel_resolution = 1
    obj.data.materials.append(_crear_emision("GrillaMat", (0.20, 0.34, 0.48, 1.0), fuerza=0.65))
    return obj


def _crear_eje_flecha(nombre: str, p0: tuple[float, float, float], p1: tuple[float, float, float], mat):
    """Línea fina de eje 3D con punta de cono en p1."""
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]

    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    largo = d.length
    mid = (v0 + v1) * 0.5

    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.011, depth=largo, location=mid)
    cil = bpy.context.active_object
    cil.name = nombre
    cil.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    cil.data.materials.append(mat)

    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.045, radius2=0.0, depth=0.14, location=v1)
    cono = bpy.context.active_object
    cono.name = f"{nombre}_Punta"
    cono.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    cono.data.materials.append(mat)
    return cil, cono


def construir_escena() -> None:
    import bpy  # type: ignore[import-not-found]

    args = _parsear_args()
    salida_path = Path(args.salida).resolve()
    tiempos = _cargar_tiempos(salida_path.parent, args.duracion)
    dur_total = max(args.duracion, tiempos["duracion_total"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    motores = set(bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys())
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in motores else "CYCLES"
    if hasattr(scene, "eevee"):
        for attr, val in (("taa_render_samples", 12), ("use_bloom", True)):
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

    # Fondo azul pizarra oscuro muy limpio (igual que referencia/trompeta_gabriel_ref.jpg)
    world = bpy.data.worlds.new("GabrielRefWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.008, 0.014, 0.022, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    # Contenedor raíz posicionado en la banda central 22%–58% vertical
    raiz = bpy.data.objects.new("SistemaGabriel", None)
    raiz.location = (0.0, 0.0, 0.72)
    scene.collection.objects.link(raiz)

    # 1. Grilla cartesiana 3D en perspectiva
    grilla = _crear_grilla_3d(z_plano=-1.05)
    grilla.parent = raiz

    # 2. Ejes 3D (X, Y, Z) con flechas — Y acortado para no rozar la tarjeta y = 1/x
    mat_eje = _crear_emision("EjeMat", (0.76, 0.85, 0.94, 1.0), fuerza=1.15)
    for nom, p0, p1 in (
        ("EjeX", (-2.6, 0.0, 0.0), (4.6, 0.0, 0.0)),
        ("EjeY", (0.0, 0.0, -1.05), (0.0, 0.0, 1.12)),
        ("EjeZ", (-1.55, -1.8, 0.0), (-1.55, 1.8, 0.0)),
    ):
        cil, cono = _crear_eje_flecha(nom, p0, p1, mat_eje)
        cil.parent = raiz
        cono.parent = raiz

    # Etiquetas 3D limpias (X, Y, Z, 1) orientadas a cámara en cada fotograma
    mat_lbl = _crear_emision("LabelMat", (0.90, 0.96, 1.0, 1.0), fuerza=1.45)
    etiquetas_3d = [
        _crear_etiqueta_3d("LblX", "X", (2.38, 0.0, -0.26), mat_lbl, tam=0.28),
        _crear_etiqueta_3d("LblY", "Y", (0.28, 0.0, 1.12), mat_lbl, tam=0.28),
        _crear_etiqueta_3d("LblZ", "Z", (-1.82, 1.92, 0.22), mat_lbl, tam=0.26),
        _crear_etiqueta_3d("Lbl1", "1", (-1.55, 0.0, -1.08), mat_lbl, tam=0.24),
    ]
    for lbl in etiquetas_3d:
        lbl.parent = raiz

    # 3. Trompeta de vidrio translúcido + malla wireframe fina blanco/celeste con onda viajera
    mesh_horn = _crear_malla_trompeta()
    horn_glass = bpy.data.objects.new("TrompetaVidrio", mesh_horn)
    horn_glass.data.materials.append(_crear_vidrio_translucido("VidrioHorn"))
    horn_glass.parent = raiz
    scene.collection.objects.link(horn_glass)

    wire_mat, onda_fase, onda_intensidad = _crear_material_wireframe_animado()
    horn_wire = bpy.data.objects.new("TrompetaWireframe", mesh_horn.copy())
    mod_w = horn_wire.modifiers.new(name="Wireframe", type="WIREFRAME")
    mod_w.thickness = 0.012
    mod_w.use_replace = True
    mod_w.use_even_offset = False
    horn_wire.data.materials.append(wire_mat)
    horn_wire.parent = raiz
    scene.collection.objects.link(horn_wire)

    # Anillo frontal limpio en x = 1
    bpy.ops.mesh.primitive_torus_add(
        major_segments=72, minor_segments=14, major_radius=0.86, minor_radius=0.016,
        location=(-1.55, 0.0, 0.0), rotation=(0.0, math.radians(90), 0.0),
    )
    boca = bpy.context.active_object
    boca.data.materials.append(_crear_emision("BocaMat", (0.72, 0.90, 1.0, 1.0), fuerza=1.35))
    boca.parent = raiz

    # Anillo luminoso amarillo que recorre la trompeta en paso 2 ("superficie crece sin límite")
    bpy.ops.mesh.primitive_torus_add(
        major_segments=64, minor_segments=12, major_radius=1.0, minor_radius=0.026,
        location=(-1.55, 0.0, 0.0), rotation=(0.0, math.radians(90), 0.0),
    )
    pulso_ring = bpy.context.active_object
    pulso_ring.name = "AnilloPulso"
    pulso_ring.data.materials.append(_crear_emision("PulsoRingMat", (1.0, 0.84, 0.0, 1.0), fuerza=1.75))
    pulso_ring.parent = raiz

    # 4. Líquido / pintura cian brillante adentro de la trompeta (pivote en la boca x = 1)
    mesh_liq = _crear_malla_liquido()
    for v in mesh_liq.vertices:
        v.co.x += 1.55
    mesh_liq.update()
    liquido = bpy.data.objects.new("LiquidoInterior", mesh_liq)
    liquido.location = (-1.55, 0.0, 0.0)
    liquido.data.materials.append(_crear_material_liquido())
    liquido.parent = raiz
    scene.collection.objects.link(liquido)

    # Cámara 3D con órbita suave pero claramente perceptible
    bpy.ops.object.camera_add(location=(-3.6, -10.8, 2.55))
    cam = bpy.context.active_object
    cam.data.lens = 46.0
    cam.data.dof.use_dof = False
    scene.camera = cam

    t_p1_ini = tiempos["paso1_ini"]
    t_p1_fin = tiempos["paso1_fin"]
    t_p2_ini = tiempos["paso2_ini"]
    t_p2_fin = tiempos["paso2_fin"]

    def _smoothstep(u: float) -> float:
        u = max(0.0, min(1.0, u))
        return u * u * (3.0 - 2.0 * u)

    pasos = sorted(set(list(range(1, total_frames + 1, 5)) + [total_frames]))
    for f in pasos:
        t = (f - 1) / args.fps
        fase = math.sin(t * 0.55)
        cos_f = math.cos(t * 0.55)
        cam.location = (
            -3.6 + 0.72 * fase,
            -10.7 + 0.45 * cos_f,
            2.55 + 0.28 * math.sin(t * 0.42),
        )
        _look_at(cam, (0.32, 0.0, 0.46))
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

        # Orientar etiquetas 3D hacia la cámara
        for lbl in etiquetas_3d:
            loc_w = lbl.location + raiz.location
            dx = cam.location.x - loc_w.x
            dy = cam.location.y - loc_w.y
            dz = cam.location.z - loc_w.z
            from mathutils import Vector  # type: ignore[import-not-found]
            lbl.rotation_euler = Vector((dx, dy, dz)).to_track_quat("Z", "Y").to_euler()
            lbl.keyframe_insert(data_path="rotation_euler", frame=f)

        # Animación del líquido: empieza lleno ~42% (hook visual potente), se llena al 100% en paso 1
        if t < t_p1_ini:
            s_liq = 0.42 + 0.04 * math.sin(t * 1.4)
        elif t <= t_p1_fin:
            u = _smoothstep((t - t_p1_ini) / max(0.2, t_p1_fin - t_p1_ini))
            s_liq = 0.42 + 0.58 * u
        else:
            s_liq = 1.0 + 0.015 * math.sin((t - t_p1_fin) * 2.2)
        liquido.scale = (s_liq, 1.0 + 0.012 * math.sin(t * 2.0), 1.0 + 0.018 * math.sin(t * 2.6))
        liquido.keyframe_insert(data_path="scale", frame=f)

        # Onda luminosa amarilla recorriendo el wireframe + anillo guía (activa en paso 2)
        if t_p2_ini <= t <= t_p2_fin + 0.6:
            ciclo = ((t - t_p2_ini) * 0.72) % 1.0
            x_param = 1.0 + (7.5 * (ciclo ** 1.3))
            xw_p = _x_world(x_param, 1.0)
            r_p = (0.87 / x_param)
            onda_fase.inputs[1].default_value = xw_p
            onda_intensidad.inputs[1].default_value = 1.0
            pulso_ring.location = (xw_p, 0.0, 0.0)
            pulso_ring.scale = (r_p, r_p, 1.0)
        else:
            ciclo = (t * 0.25) % 1.0
            x_param = 1.0 + (7.5 * (ciclo ** 1.3))
            xw_p = _x_world(x_param, 1.0)
            onda_fase.inputs[1].default_value = xw_p
            onda_intensidad.inputs[1].default_value = 0.20
            pulso_ring.location = (xw_p, 0.0, 0.0)
            pulso_ring.scale = (0.001, 0.001, 0.001)
        onda_fase.inputs[1].keyframe_insert(data_path="default_value", frame=f)
        onda_intensidad.inputs[1].keyframe_insert(data_path="default_value", frame=f)
        pulso_ring.keyframe_insert(data_path="location", frame=f)
        pulso_ring.keyframe_insert(data_path="scale", frame=f)


if __name__ == "__main__":
    construir_escena()
