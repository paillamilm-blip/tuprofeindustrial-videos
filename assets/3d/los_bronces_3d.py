"""Escena 3D de Minera Los Bronces (Blender 4.x / 5.x EEVEE) fiel a ``referencia/los_bronces_3_escenas.jpg``.

Construye las 3 zonas en un mismo plano blueprint oscuro (para encuadrar en la banda central 22%-58%):
  1. Zona 1 (x = -8): Montaña con deshielo -> tubería -> planta de neutralización.
  2. Zona 2 (x =  0): Clarificador cilíndrico con rebalse/descarga ácida (pH 3,6).
  3. Zona 3 (x = +8): Bifurcación de ríos (Estero San Francisco / Mapocho / El Arrayán) + marcador de cierre.
La cámara (65 mm) realiza un paneo horizontal ease-out entre las 3 zonas.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path


def _parsear_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", default="los_bronces_3d.mp4")
    parser.add_argument("--ancho", type=int, default=1080)
    parser.add_argument("--alto", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--duracion", type=float, default=60.0)
    return parser.parse_args(argv)


def _mat_emision(nombre: str, color: tuple[float, float, float], fuerza: float = 2.0, alpha: float = 1.0):
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new(name=nombre)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = fuerza
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = 0.25
    return mat


def _limpiar() -> None:
    import bpy  # type: ignore[import-not-found]

    bpy.ops.wm.read_factory_settings(use_empty=True)


def _construir_grilla_blueprint(mat_linea) -> None:
    import bpy  # type: ignore[import-not-found]

    for i in range(-16, 17, 2):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(i, 0.0, -0.02))
        lx = bpy.context.active_object
        lx.scale = (0.02, 16.0, 0.01)
        lx.data.materials.append(mat_linea)
    for j in range(-8, 9, 2):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, j, -0.02))
        ly = bpy.context.active_object
        ly.scale = (32.0, 0.02, 0.01)
        ly.data.materials.append(mat_linea)


def _construir_zona_1(m_azul, m_blanco, m_cian, m_ambar) -> list:
    """Montaña + nieve + tubería + planta de neutralización en x = -8."""
    import bpy  # type: ignore[import-not-found]

    # Montaña
    bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=1.45, depth=2.3, location=(-9.6, 0.4, 1.15))
    mtn = bpy.context.active_object
    mtn.data.materials.append(m_azul)
    # Casquete nevado
    bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=0.62, depth=0.95, location=(-9.6, 0.4, 1.85))
    nieve = bpy.context.active_object
    nieve.data.materials.append(m_blanco)
    # Tubería inclinada hacia planta
    bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=2.4, location=(-7.9, 0.0, 0.72), rotation=(0.0, math.radians(82), 0.0))
    tubo = bpy.context.active_object
    tubo.data.materials.append(m_cian)
    # Planta de neutralización (tanque + techo)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.95, depth=1.35, location=(-6.4, 0.0, 0.68))
    planta = bpy.context.active_object
    planta.data.materials.append(m_azul)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.96, minor_radius=0.05, location=(-6.4, 0.0, 1.35))
    aro = bpy.context.active_object
    aro.data.materials.append(m_ambar)

    # Pulso de caudal animado
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, location=(-8.9, 0.0, 0.86))
    pulso = bpy.context.active_object
    pulso.data.materials.append(m_ambar)
    return [pulso]


def _construir_zona_2(m_azul, m_cian, m_ambar, m_rojo) -> list:
    """Clarificador + descarga ácida en x = 0."""
    import bpy  # type: ignore[import-not-found]

    bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=1.8, location=(-1.8, 0.0, 1.15), rotation=(0.0, math.radians(90), 0.0))
    in_t = bpy.context.active_object
    in_t.data.materials.append(m_cian)

    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.1, depth=1.45, location=(0.0, 0.0, 0.75))
    clar = bpy.context.active_object
    clar.data.materials.append(m_azul)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.12, minor_radius=0.06, location=(0.0, 0.0, 1.48))
    anillo = bpy.context.active_object
    anillo.data.materials.append(m_ambar)

    # Chorro/derrame ácido
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.18, depth=1.15, location=(0.85, -0.55, 0.60), rotation=(math.radians(18), 0.0, 0.0))
    derrame = bpy.context.active_object
    derrame.data.materials.append(m_rojo)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.26, location=(0.85, -0.65, 0.15))
    charco = bpy.context.active_object
    charco.scale = (1.5, 1.5, 0.25)
    charco.data.materials.append(m_ambar)
    return [derrame, charco]


def _construir_zona_3(m_cian, m_rojo, m_ambar) -> list:
    """Bifurcación 3D de ríos + marcador de cierre en x = +8."""
    import bpy  # type: ignore[import-not-found]

    # Brazo principal + bifurcación
    tramos = [
        ((6.3, 0.35, 0.12), (0.0, 0.0, math.radians(-12)), 2.2),
        ((8.2, 0.0, 0.12), (0.0, 0.0, math.radians(16)), 2.3),
        ((8.2, -0.65, 0.12), (0.0, 0.0, math.radians(-22)), 2.3),
    ]
    for loc, rot, largo in tramos:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=largo, location=loc, rotation=(0.0, math.radians(90), rot[2]))
        rio = bpy.context.active_object
        rio.data.materials.append(m_cian)

    # Marcador de cierre / alerta sobre el cauce
    bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.07, location=(7.4, 0.1, 0.95), rotation=(math.radians(90), 0.0, 0.0))
    cierre_aro = bpy.context.active_object
    cierre_aro.data.materials.append(m_rojo)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.20, location=(6.5, 0.35, 0.22))
    flujo_rio = bpy.context.active_object
    flujo_rio.data.materials.append(m_ambar)
    return [cierre_aro, flujo_rio]


def _animar(pulsos_z1, derrame_z2, zona3, cam, target_empty, n_frames: int) -> None:
    import bpy  # type: ignore[import-not-found]

    def ease_out(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return 1.0 - (1.0 - t) ** 3

    pulso_z1 = pulsos_z1[0]
    derrame, charco = derrame_z2
    cierre_aro, flujo_rio = zona3

    for f in range(1, n_frames + 1):
        bpy.context.scene.frame_set(f)
        p = (f - 1) / max(1, n_frames - 1)

        # Paneo suave de cámara entre Zona 1 (-8) -> Zona 2 (0) -> Zona 3 (+8)
        if p < 0.35:
            u = ease_out(p / 0.35)
            cx = -8.0 + 0.4 * u
        elif p < 0.70:
            u = ease_out((p - 0.35) / 0.35)
            cx = -7.6 + 7.6 * u
        else:
            u = ease_out((p - 0.70) / 0.30)
            cx = 0.0 + 8.0 * u

        # Offset Z ligeramente negativo en target para que el 3D quede en la banda central 22%-58%
        target_empty.location = (cx, 0.0, 0.65)
        cam.location = (cx, -12.8, 4.65)
        target_empty.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="location", frame=f)

        # Flujo Zona 1
        ciclo = (p * 4.0) % 1.0
        pulso_z1.location = (-8.9 + 2.3 * ciclo, 0.0, 0.86 - 0.25 * ciclo)
        pulso_z1.keyframe_insert(data_path="location", frame=f)

        # Derrame Zona 2
        osc = 0.85 + 0.25 * math.sin(p * math.pi * 8.0)
        derrame.scale = (1.0, 1.0, osc)
        derrame.keyframe_insert(data_path="scale", frame=f)
        charco.scale = (1.3 + 0.3 * osc, 1.3 + 0.3 * osc, 0.25)
        charco.keyframe_insert(data_path="scale", frame=f)

        # Cierre y flujo Zona 3
        cierre_aro.rotation_euler = (math.radians(90), 0.0, p * math.pi * 4.0)
        cierre_aro.keyframe_insert(data_path="rotation_euler", frame=f)
        c3 = (p * 3.5) % 1.0
        flujo_rio.location = (6.3 + 2.8 * c3, 0.30 - 0.45 * c3, 0.22)
        flujo_rio.keyframe_insert(data_path="location", frame=f)


def main() -> None:
    import bpy  # type: ignore[import-not-found]

    args = _parsear_args()
    _limpiar()
    scn = bpy.context.scene
    motores = set(scn.render.bl_rna.properties["engine"].enum_items.keys())
    scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in motores else ("BLENDER_EEVEE" if "BLENDER_EEVEE" in motores else "CYCLES")
    if hasattr(scn, "eevee"):
        for attr, val in (("taa_render_samples", 6), ("use_bloom", True)):
            if hasattr(scn.eevee, attr):
                setattr(scn.eevee, attr, val)
    scn.render.resolution_x = args.ancho
    scn.render.resolution_y = args.alto
    scn.render.resolution_percentage = 75
    scn.render.fps = args.fps
    n_frames = max(30, int(round(args.duracion * args.fps)))
    scn.frame_start = 1
    scn.frame_end = n_frames
    scn.frame_step = 2  # 15 fps efectivos en Blender -> ffmpeg lo interpola/duplica a 30 fps en 1/2 del tiempo

    # Mundo oscuro blueprint #05070B
    world = bpy.data.worlds.new("Blueprint")
    scn.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.015, 0.022, 0.038, 1.0)
        bg.inputs[1].default_value = 1.0

    # Luces de tres puntos
    for loc, ener in [((-6.0, -6.0, 7.0), 450.0), ((6.0, -5.0, 6.0), 450.0), ((0.0, 5.0, 5.0), 300.0)]:
        bpy.ops.object.light_add(type="AREA", location=loc)
        lgt = bpy.context.active_object
        lgt.data.energy = ener
        lgt.data.size = 4.0

    m_linea = _mat_emision("Linea", (0.08, 0.16, 0.28), fuerza=0.8)
    m_azul = _mat_emision("Azul", (0.09, 0.18, 0.32), fuerza=0.45)
    m_blanco = _mat_emision("Blanco", (0.88, 0.92, 0.98), fuerza=1.1)
    m_cian = _mat_emision("Cian", (0.22, 0.74, 0.97), fuerza=1.8)
    m_ambar = _mat_emision("Ambar", (0.96, 0.62, 0.04), fuerza=2.6)
    m_rojo = _mat_emision("Rojo", (0.94, 0.27, 0.27), fuerza=2.8)

    _construir_grilla_blueprint(m_linea)
    z1 = _construir_zona_1(m_azul, m_blanco, m_cian, m_ambar)
    z2 = _construir_zona_2(m_azul, m_cian, m_ambar, m_rojo)
    z3 = _construir_zona_3(m_cian, m_rojo, m_ambar)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(-8.0, 0.0, 0.65))
    target_empty = bpy.context.active_object

    bpy.ops.object.camera_add(location=(-8.0, -12.8, 4.65))
    cam = bpy.context.active_object
    cam.data.lens = 45.0
    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = target_empty
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    scn.camera = cam

    _animar(z1, z2, z3, cam, target_empty, n_frames)

    salida = Path(args.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    frames_dir = salida.parent / "frames_3d"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scn.render.filepath = str(frames_dir / "frame_")
    scn.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(animation=True)
    import subprocess
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", str(max(1, args.fps // 2)),
            "-pattern_type", "glob", "-i", str(frames_dir / "frame_*.png"),
            "-r", str(args.fps), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            str(salida),
        ],
        check=True,
    )
    print("BLENDER_3D_OK:", salida)


if __name__ == "__main__":
    main()
