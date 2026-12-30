"""Escena 3D nítida (EEVEE + Standard) para el motor tpi_videos: Trompeta de Gabriel (y = 1/x, x >= 1).

Se integra con `motor: blender` (`render_3d.py`). Lee `linea_de_tiempo.json` si existe para
sincronizar la longitud de la trompeta, el llenado de volumen (finito) y la pintura exterior
(infinita) exactamente con la narración.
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


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _cargar_tiempos(carpeta_salida: Path, defecto_dur: float) -> dict[str, float]:
    tiempos = {
        "gancho": 0.0,
        "enunciado": 4.0,
        "paso 1": 8.0,
        "paso 2": 14.5,
        "resultado": 21.0,
        "duracion_total": defecto_dur,
    }
    ruta = carpeta_salida / "linea_de_tiempo.json"
    if not ruta.exists():
        return tiempos
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if datos.get("duracion_total"):
            tiempos["duracion_total"] = max(float(datos["duracion_total"]) + 0.3, 18.0)
        for b in datos.get("bloques", []):
            sec = str(b.get("seccion", "")).strip().lower()
            if sec in tiempos and "inicio" in b:
                tiempos[sec] = float(b["inicio"])
    except Exception:
        pass
    return tiempos


def _crear_malla_trompeta(x_min: float = 1.0, x_max: float = 12.0, nx: int = 110, ntheta: int = 64, r_scale: float = 0.72):
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    bm = bmesh.new()
    rings = []
    for i in range(nx + 1):
        t = i / nx
        x = x_min + (x_max - x_min) * (t ** 1.35)
        r = r_scale / x
        # Escala X compacta para lucir campana + cola infinita dentro de 9:16 vertical
        x_world = (x - x_min) * 0.34 - 1.55
        ring = []
        for j in range(ntheta):
            ang = (j / ntheta) * math.tau
            v = bm.verts.new((x_world, r * math.cos(ang), r * math.sin(ang)))
            ring.append(v)
        rings.append(ring)

    for i in range(nx):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(ntheta):
            jn = (j + 1) % ntheta
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("TrompetaGabrielMesh")
    bm.to_mesh(mesh)
    bm.free()
    if hasattr(mesh, "shade_smooth"):
        mesh.shade_smooth()
    else:
        for poly in mesh.polygons:
            poly.use_smooth = True
    mesh.update()
    return mesh


def _crear_material_trompeta():
    """Shader Fresnel cian (#00E5FF) -> amarillo oro (#FFD600) con desvanecimiento infinito en X."""
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new("TrompetaInfinitaMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.clamp = True
    map_r.inputs["From Min"].default_value = -1.55
    map_r.inputs["From Max"].default_value = 2.05
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.0, 0.898, 1.0, 1.0)    # #00E5FF
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (1.0, 0.839, 0.0, 1.0)    # #FFD600

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    pow_n = nt.nodes.new("ShaderNodeMath")
    pow_n.operation = "POWER"
    pow_n.inputs[1].default_value = 2.1

    em_core = nt.nodes.new("ShaderNodeEmission")
    em_core.inputs["Strength"].default_value = 0.32

    em_rim = nt.nodes.new("ShaderNodeEmission")
    em_rim.inputs["Strength"].default_value = 2.15

    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em_core.inputs["Color"])
    nt.links.new(ramp.outputs["Color"], em_rim.inputs["Color"])
    nt.links.new(lw.outputs["Facing"], pow_n.inputs[0])
    nt.links.new(pow_n.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(em_core.outputs["Emission"], mix_sh.inputs[1])
    nt.links.new(em_rim.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _crear_material_emision(nombre: str, color, fuerza: float = 2.2):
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
        for attr, val in (("taa_render_samples", 16), ("use_bloom", True)):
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
    world = bpy.data.worlds.new("GabrielStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.0033, 0.0040, 0.0060, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    # Trompeta de Gabriel en la franja media-baja despejada (debajo de tarjetas Manim y sobre subtítulos)
    mesh = _crear_malla_trompeta()
    horn = bpy.data.objects.new("TrompetaGabriel", mesh)
    horn.data.materials.append(_crear_material_trompeta())
    scene.collection.objects.link(horn)

    # Anillo boca en x = 1 para remarcar la apertura finita
    bpy.ops.mesh.primitive_torus_add(
        major_segments=80, minor_segments=16, major_radius=0.72, minor_radius=0.018,
        location=(-1.55, 0.0, 0.0), rotation=(0.0, math.radians(90), 0.0),
    )
    anillo = bpy.context.active_object
    anillo.data.materials.append(_crear_material_emision("AnilloBoca", (0.0, 0.898, 1.0, 1.0), fuerza=2.6))
    anillo.parent = horn

    # 84 partículas en espiral flotando anti-gravedad alrededor de la trompeta
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.025, location=(0, 0, -40))
    proto = bpy.context.active_object
    proto_mesh = proto.data
    bpy.data.objects.remove(proto, do_unlink=True)

    mat_p_cian = _crear_material_emision("PartCian", (0.0, 0.898, 1.0, 1.0), fuerza=2.2)
    mat_p_oro = _crear_material_emision("PartOro", (1.0, 0.839, 0.0, 1.0), fuerza=2.2)

    particulas = []
    n_part = 84
    for i in range(n_part):
        arm = i % 2
        obj = bpy.data.objects.new(f"GP_{i:03d}", proto_mesh.copy())
        obj.data.materials.append(mat_p_cian if arm == 0 else mat_p_oro)
        obj.parent = horn
        scene.collection.objects.link(obj)
        particulas.append((obj, i / n_part, arm))

    t_enun = tiempos["enunciado"]
    t_p1 = tiempos["paso 1"]
    t_p2 = tiempos["paso 2"]
    z_base = 0.62  # banda central 22%–58% vertical (referencia/trompeta_gabriel_ref.jpg)

    pasos = sorted(set(list(range(1, total_frames + 1, 5)) + [total_frames]))
    for f in pasos:
        t = (f - 1) / args.fps
        t_norm = t / max(dur_total, 1.0)

        # Levitación sinusoidal anti-gravedad + suave rotación axial + ligera inclinación en 3D
        lev = 0.08 * math.sin(t * 1.15)
        rot_x = t * 0.55
        rot_y = math.radians(-10.0) + math.radians(3.5) * math.cos(t * 0.9)
        rot_z = math.radians(18.0) + math.radians(6.0) * math.sin(t * 0.55)

        if t < t_enun:
            esc = 0.86
        elif t < t_p1:
            u = _ease((t - t_enun) / 1.0)
            esc = 0.86 + 0.08 * u
        elif t < t_p2:
            esc = 0.94
        else:
            esc = 0.90

        horn.location = (-0.05, 0.0, z_base + lev)
        horn.rotation_euler = (rot_x, rot_y, rot_z)
        horn.scale = (esc, esc, esc)
        horn.keyframe_insert(data_path="location", frame=f)
        horn.keyframe_insert(data_path="rotation_euler", frame=f)
        horn.keyframe_insert(data_path="scale", frame=f)

        for obj, base_u, arm in particulas:
            u = (base_u + t_norm * 1.5) % 1.0
            x_val = 1.0 + 11.0 * (u ** 1.35)
            x_local = (x_val - 1.0) * 0.34 - 1.55
            r_orb = (0.72 / x_val) * 1.38 + 0.12
            theta = u * math.tau * 3.0 + arm * math.pi + t * 0.9
            obj.location = (x_local, r_orb * math.cos(theta), r_orb * math.sin(theta))
            sc = max(0.05, 0.35 + 0.85 * math.sin(u * math.pi))
            obj.scale = (sc, sc, sc)
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="scale", frame=f)

    # Cámara vertical 9:16 (50 mm más atrás para encuadrar la campana completa con margen lateral)
    bpy.ops.object.camera_add(location=(0.0, -9.8, 0.2), rotation=(math.radians(88.5), 0.0, 0.0))
    cam = bpy.context.active_object
    cam.data.lens = 50.0
    cam.data.dof.use_dof = False
    scene.camera = cam


if __name__ == "__main__":
    construir_escena()
