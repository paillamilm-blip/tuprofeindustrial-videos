"""Escena 3D nítida (1080x1920, color Standard) para Blender headless: Paradoja de Banach-Tarski.

Coreografía (Dato visual limpio, sin suelo turbio ni reflejos cuadrados):
  - 0–2 s   (f 1–60):    1 esfera nítida oscura con borde cian brillante + anillo blanco girando (abajo del titular).
  - 2–3.2 s (f 60–96):   División elástica en 2 esferas idénticas (cian #00E5FF y amarillo puro #FFD600).
  - 3.2–10s (f 96–300):  Estallido en 360 partículas finas y nítidas cian y amarillo sobre negro limpio #0B0D12.
  - 10–22 s (f 300–660): Dos vórtices ordenados que forman las 2 esferas sólidas de alta nitidez.
  - 22–30 s (f 660–900): Esferas limpias y nítidas arriba/al fondo para destacar el cierre.
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path


def _parsear_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", default="banach_tarski_3d.mp4")
    parser.add_argument("--ancho", type=int, default=1080)
    parser.add_argument("--alto", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--duracion", type=float, default=30.0)
    return parser.parse_args(argv)


def _crear_material_fresnel(nombre: str, color_nucleo, color_borde, fuerza_borde: float = 2.6, potencia: float = 3.2):
    """Shader Fresnel nítido estilo 3Blue1Brown: centro oscuro limpio + contorno neón eléctrico."""
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new(nombre)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    pow_n = nt.nodes.new("ShaderNodeMath")
    pow_n.operation = "POWER"
    pow_n.inputs[1].default_value = potencia
    mix = nt.nodes.new("ShaderNodeMixShader")
    em_core = nt.nodes.new("ShaderNodeEmission")
    em_core.inputs["Color"].default_value = color_nucleo
    em_core.inputs["Strength"].default_value = 1.0
    em_rim = nt.nodes.new("ShaderNodeEmission")
    em_rim.inputs["Color"].default_value = color_borde
    em_rim.inputs["Strength"].default_value = fuerza_borde

    nt.links.new(lw.outputs["Facing"], pow_n.inputs[0])
    nt.links.new(pow_n.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(em_core.outputs["Emission"], mix.inputs[1])
    nt.links.new(em_rim.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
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


def _ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _punto_en_esfera(rng: random.Random, radio: float) -> tuple[float, float, float]:
    u = rng.random()
    v = rng.random()
    theta = math.tau * u
    phi = math.acos(2.0 * v - 1.0)
    r = radio * (0.45 + 0.55 * (rng.random() ** 0.5))
    return (
        r * math.sin(phi) * math.cos(theta),
        r * math.sin(phi) * math.sin(theta),
        r * math.cos(phi),
    )


def construir_escena() -> None:
    import bpy  # type: ignore[import-not-found]

    args = _parsear_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    motores = set(bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys())
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in motores else "CYCLES"
    if hasattr(scene, "eevee"):
        for attr, val in (("taa_render_samples", 24), ("use_bloom", True)):
            if hasattr(scene.eevee, attr):
                setattr(scene.eevee, attr, val)

    # Color exacto y saturado (Standard en vez de AgX que lava los neones a verde/mostaza)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    scene.render.resolution_x = args.ancho
    scene.render.resolution_y = args.alto
    scene.render.fps = args.fps
    scene.frame_start = 1
    total_frames = max(60, int(round(args.duracion * args.fps)))
    scene.frame_end = total_frames

    salida_path = Path(args.salida).resolve()
    frames_dir = salida_path.parent / "frames_3d"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_file_extension = True
    scene.render.filepath = str(frames_dir / "frame_")

    # Fondo negro carbón puro y limpio #0B0D12 (sin suelo ni línea de horizonte)
    world = bpy.data.worlds.new("StudioPuro")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.0033, 0.0040, 0.0060, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    # Shaders Fresnel ultra-nítidos (sRGB exacto: cian #00E5FF, amarillo #FFD600, blanco puro)
    mat_cian = _crear_material_fresnel(
        "CianFresnel",
        color_nucleo=(0.004, 0.045, 0.085, 1.0),
        color_borde=(0.0, 0.898, 1.0, 1.0),
        fuerza_borde=2.1,
        potencia=2.6,
    )
    mat_amarillo = _crear_material_fresnel(
        "AmarilloFresnel",
        color_nucleo=(0.085, 0.055, 0.004, 1.0),
        color_borde=(1.0, 0.839, 0.0, 1.0),
        fuerza_borde=2.1,
        potencia=2.6,
    )
    mat_anillo_cian = _crear_material_emision("AnilloCian", (0.0, 0.898, 1.0, 1.0), fuerza=1.6)
    mat_anillo_amarillo = _crear_material_emision("AnilloAmarillo", (1.0, 0.839, 0.0, 1.0), fuerza=1.6)
    mat_part_cian = _crear_material_emision("ParticulaCian", (0.0, 0.898, 1.0, 1.0), fuerza=1.8)
    mat_part_amarillo = _crear_material_emision("ParticulaAmarillo", (1.0, 0.839, 0.0, 1.0), fuerza=1.8)

    # Dos esferas hero ligeramente más compactas y ubicadas bajo el titular del gancho
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=36, radius=0.80, location=(0.0, 0.0, -0.55))
    esfera_izq = bpy.context.active_object
    esfera_izq.name = "EsferaIzq"
    bpy.ops.object.shade_smooth()
    esfera_izq.data.materials.append(mat_cian)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=36, radius=0.80, location=(0.0, 0.0, -0.55))
    esfera_der = bpy.context.active_object
    esfera_der.name = "EsferaDer"
    bpy.ops.object.shade_smooth()
    esfera_der.data.materials.append(mat_amarillo)

    # Anillos orbitales ultra-finos centrados exactamente en cada esfera
    bpy.ops.mesh.primitive_torus_add(
        major_segments=96, minor_segments=16, major_radius=0.94, minor_radius=0.011, location=(0.0, 0.0, 0.0)
    )
    anillo_izq = bpy.context.active_object
    anillo_izq.name = "AnilloIzq"
    bpy.ops.object.shade_smooth()
    anillo_izq.data.materials.append(mat_anillo_cian)
    anillo_izq.parent = esfera_izq
    anillo_izq.location = (0.0, 0.0, 0.0)

    bpy.ops.mesh.primitive_torus_add(
        major_segments=96, minor_segments=16, major_radius=0.94, minor_radius=0.011, location=(0.0, 0.0, 0.0)
    )
    anillo_der = bpy.context.active_object
    anillo_der.name = "AnilloDer"
    bpy.ops.object.shade_smooth()
    anillo_der.data.materials.append(mat_anillo_amarillo)
    anillo_der.parent = esfera_der
    anillo_der.location = (0.0, 0.0, 0.0)

    # 360 partículas esféricas finas y nítidas (180 cian, 180 amarillo)
    rng = random.Random(42)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.024, location=(0.0, 0.0, -20.0))
    proto = bpy.context.active_object
    proto_mesh = proto.data
    bpy.data.objects.remove(proto, do_unlink=True)

    particulas = []
    n_part = 360
    for i in range(n_part):
        es_cian = i < n_part // 2
        obj = bpy.data.objects.new(f"P_{i:03d}", proto_mesh.copy())
        obj.data.materials.append(mat_part_cian if es_cian else mat_part_amarillo)
        scene.collection.objects.link(obj)
        p_inicio = _punto_en_esfera(rng, 0.78)
        p_exp = (
            p_inicio[0] * rng.uniform(2.3, 4.2),
            p_inicio[1] * rng.uniform(1.6, 3.0),
            p_inicio[2] * rng.uniform(2.1, 3.8) - 0.15,
        )
        p_fin_local = _punto_en_esfera(rng, 0.76)
        centro_x = -1.08 if es_cian else 1.08
        p_fin = (centro_x + p_fin_local[0], p_fin_local[1], p_fin_local[2] - 0.10)
        tam = rng.uniform(0.55, 1.30)
        particulas.append((obj, es_cian, p_inicio, p_exp, p_fin, tam, rng.uniform(0.0, math.tau)))

    pasos = sorted(set(list(range(1, total_frames + 1, 6)) + [60, 72, 90, 96, 150, 290, 300, 480, 650, 660, total_frames]))
    for f in pasos:
        t = (f - 1) / args.fps

        if t < 1.9:
            pos_x = 0.0
            s_izq = 1.0
            s_der = 0.992
            z_hero = -0.75  # deja despejado el titular superior en el gancho
        elif t < 3.2:
            u = _ease_in_out((t - 1.9) / 1.3)
            pulso = 0.90 + 0.08 * math.sin(u * math.pi)
            pos_x = 0.88 * u
            s_izq = pulso
            s_der = pulso
            z_hero = -0.75 + 0.25 * u
        elif t < 9.5:
            u = _ease_in_out((t - 3.2) / 0.9)
            pos_x = 0.88
            s_izq = max(0.001, 0.90 * (1.0 - u))
            s_der = max(0.001, 0.90 * (1.0 - u))
            z_hero = -0.50
        elif t < 22.0:
            u = _ease_in_out((t - 14.5) / 6.5)
            pos_x = 0.88
            s_izq = max(0.001, 0.82 * u)
            s_der = max(0.001, 0.82 * u)
            z_hero = -0.25
        else:
            u = _ease_in_out((t - 22.0) / 2.5)
            pos_x = 0.86
            s_izq = 0.74
            s_der = 0.74
            z_hero = -0.25 + 1.05 * u  # suben limpias arriba del cierre, dentro de márgenes

        esfera_izq.location = (-pos_x, 0.0, z_hero)
        esfera_der.location = (pos_x, 0.0, z_hero)
        esfera_izq.scale = (s_izq, s_izq, s_izq)
        esfera_der.scale = (s_der, s_der, s_der)
        esfera_izq.rotation_euler = (0.35 + t * 0.45, t * 0.22, t * 0.80)
        esfera_der.rotation_euler = (-0.35 + t * 0.45, -t * 0.22, -t * 0.80)
        anillo_izq.rotation_euler = (math.radians(52), t * 1.3, 0.0)
        anillo_der.rotation_euler = (math.radians(-52), -t * 1.3, 0.0)

        for obj in (esfera_izq, esfera_der):
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="scale", frame=f)
            obj.keyframe_insert(data_path="rotation_euler", frame=f)
        anillo_izq.keyframe_insert(data_path="rotation_euler", frame=f)
        anillo_der.keyframe_insert(data_path="rotation_euler", frame=f)

        for obj, es_cian, p0, p_exp, p_fin, tam, fase in particulas:
            if t < 3.0:
                obj.location = (p0[0], p0[1], p0[2] - 0.50)
                sc = 0.001
            elif t < 10.0:
                u = _ease_in_out((t - 3.0) / 3.8)
                ang = (t - 3.0) * 0.55 + fase
                rx = p0[0] + (p_exp[0] - p0[0]) * u
                ry = p0[1] + (p_exp[1] - p0[1]) * u
                rz = (p0[2] - 0.50) + (p_exp[2] - (p0[2] - 0.50)) * u
                obj.location = (rx + 0.16 * math.cos(ang), ry + 0.10 * math.sin(ang), rz + 0.14 * math.sin(ang))
                sc = tam * min(1.0, (t - 3.0) / 0.40)
            elif t < 21.8:
                u = _ease_in_out((t - 10.0) / 10.5)
                remolino = (1.0 - u) * 2.1 * math.sin(u * math.pi)
                sentido = 1.0 if es_cian else -1.0
                ang = fase + u * math.tau * 1.3 * sentido
                x = p_exp[0] + (p_fin[0] - p_exp[0]) * u + remolino * math.cos(ang) * 0.35
                y = p_exp[1] + (p_fin[1] - p_exp[1]) * u + remolino * math.sin(ang) * 0.25
                z = p_exp[2] + (p_fin[2] - p_exp[2]) * u + remolino * math.sin(ang * 0.7) * 0.30
                obj.location = (x, y, z)
                sc = tam * (1.0 - 0.99 * max(0.0, (u - 0.78) / 0.22))
            else:
                obj.location = p_fin
                sc = 0.001

            obj.scale = (sc, sc, sc)
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="scale", frame=f)

    # Cámara vertical 9:16 sin DOF para máxima nitidez
    bpy.ops.object.camera_add(location=(0.0, -7.2, 0.25), rotation=(math.radians(88.0), 0.0, 0.0))
    cam = bpy.context.active_object
    cam.data.lens = 42
    cam.data.dof.use_dof = False
    scene.camera = cam


if __name__ == "__main__":
    construir_escena()
