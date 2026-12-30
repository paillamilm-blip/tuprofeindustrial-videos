"""Escena 3D de Minera Los Bronces (Blender 4.x / 5.x EEVEE) mejorada y sincronizada.

Construye 3 zonas 3D detalladas dentro de los márgenes seguros de la banda central (22%-58%):
  - Zona 1 (x = -9): Cordillera multi-pico con deshielo -> tubería con bridas -> planta translúcida.
  - Zona 2 (x =  0): Clarificador cilíndrico translúcido con líquido + descarga ácida en cascada.
  - Zona 3 (x = +9): Bifurcación curva de ríos (Curve + bevel) + pulso contaminante + aro de clausura.
Sincroniza la cámara (42 mm) con las secciones del guion para no volver a la montaña al final.
"""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path


def _parsear_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", default="los_bronces_3d.mp4")
    parser.add_argument("--ancho", type=int, default=1080)
    parser.add_argument("--alto", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--duracion", type=float, default=96.0)
    return parser.parse_args(argv)


def _mat(nombre: str, color: tuple[float, float, float], fuerza: float = 1.2, alpha: float = 1.0, rough: float = 0.25):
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
            bsdf.inputs["Roughness"].default_value = rough
    if alpha < 1.0 and hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def _limpiar() -> None:
    import bpy  # type: ignore[import-not-found]

    bpy.ops.wm.read_factory_settings(use_empty=True)


def _crear_curva(nombre: str, puntos: list[tuple[float, float, float]], radio: float, mat) -> object:
    import bpy  # type: ignore[import-not-found]

    curva = bpy.data.curves.new(name=nombre, type="CURVE")
    curva.dimensions = "3D"
    curva.bevel_depth = radio
    curva.bevel_resolution = 4
    spline = curva.splines.new("NURBS")
    spline.points.add(len(puntos) - 1)
    for idx, pt in enumerate(puntos):
        spline.points[idx].co = (pt[0], pt[1], pt[2], 1.0)
    spline.use_endpoint_u = True
    obj = bpy.data.objects.new(nombre, curva)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def _construir_grilla(mat_linea) -> None:
    import bpy  # type: ignore[import-not-found]

    # Grilla contenida por zona para no invadir bordes laterales en las transiciones
    for cx in (-9.0, 0.0, 9.0):
        for dx in (-2.4, -1.2, 0.0, 1.2, 2.4):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx + dx, 0.0, -0.02))
            lx = bpy.context.active_object
            lx.scale = (0.018, 4.8, 0.008)
            lx.data.materials.append(mat_linea)
        for dy in (-2.4, -1.2, 0.0, 1.2, 2.4):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, dy, -0.02))
            ly = bpy.context.active_object
            ly.scale = (4.8, 0.018, 0.008)
            ly.data.materials.append(mat_linea)


def _construir_zona_1(m_azul, m_vidrio, m_blanco, m_cian, m_ambar) -> list:
    """Cordillera multi-pico + tubería con bridas -> planta translúcida en x = -9."""
    import bpy  # type: ignore[import-not-found]

    picos = [(-10.8, 0.6, 1.0, 1.9, 0.9), (-10.1, 0.2, 1.35, 2.5, 1.25), (-9.4, 0.7, 0.9, 1.7, 0.8)]
    for px, py, rad, alt, zn in picos:
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=rad, depth=alt, location=(px, py, alt / 2.0))
        mtn = bpy.context.active_object
        mtn.data.materials.append(m_azul)
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=rad * 0.44, depth=alt * 0.42, location=(px, py, zn + alt * 0.22))
        nieve = bpy.context.active_object
        nieve.data.materials.append(m_blanco)

    # Tubería curva con bridas hacia la planta
    _crear_curva("TuberiaZ1", [(-9.8, 0.1, 1.05), (-8.9, 0.0, 0.85), (-8.1, 0.0, 0.75), (-7.5, 0.0, 0.75)], 0.11, m_cian)
    for bx in (-9.1, -8.3, -7.7):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.035, location=(bx, 0.0, 0.80), rotation=(0.0, math.radians(90), 0.0))
        bpy.context.active_object.data.materials.append(m_ambar)

    # Planta de neutralización: tanque exterior translúcido + líquido interno + aro superior
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.92, depth=1.35, location=(-6.9, 0.0, 0.68))
    bpy.context.active_object.data.materials.append(m_vidrio)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.82, depth=0.95, location=(-6.9, 0.0, 0.48))
    bpy.context.active_object.data.materials.append(m_cian)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.94, minor_radius=0.045, location=(-6.9, 0.0, 1.35))
    bpy.context.active_object.data.materials.append(m_ambar)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.19, location=(-9.7, 0.1, 1.05))
    pulso = bpy.context.active_object
    pulso.data.materials.append(m_ambar)
    return [pulso]


def _construir_zona_2(m_vidrio, m_cian, m_ambar, m_rojo) -> list:
    """Clarificador translúcido + líquido + descarga ácida en cascada en x = 0."""
    import bpy  # type: ignore[import-not-found]

    _crear_curva("EntradaClar", [(-1.9, 0.0, 1.15), (-1.2, 0.0, 1.15), (-0.9, 0.0, 1.05)], 0.11, m_cian)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.035, location=(-1.4, 0.0, 1.15), rotation=(0.0, math.radians(90), 0.0))
    bpy.context.active_object.data.materials.append(m_ambar)

    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.05, depth=1.45, location=(0.0, 0.0, 0.75))
    bpy.context.active_object.data.materials.append(m_vidrio)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.94, depth=1.05, location=(0.0, 0.0, 0.54))
    bpy.context.active_object.data.materials.append(m_ambar)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.06, minor_radius=0.05, location=(0.0, 0.0, 1.48))
    bpy.context.active_object.data.materials.append(m_ambar)

    # Descarga ácida curva + gotas animadas + charco en el piso
    _crear_curva("RebalseAcido", [(0.92, -0.2, 1.25), (1.15, -0.45, 0.80), (1.10, -0.65, 0.15)], 0.12, m_rojo)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(1.12, -0.50, 0.90))
    gota = bpy.context.active_object
    gota.data.materials.append(m_rojo)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(1.10, -0.65, 0.06))
    charco = bpy.context.active_object
    charco.scale = (1.4, 1.2, 0.15)
    charco.data.materials.append(m_rojo)
    return [gota, charco]


def _construir_zona_3(m_cian, m_rojo, m_ambar) -> list:
    """Bifurcación curva de ríos + pulso contaminante + marcador de clausura en x = +9."""
    import bpy  # type: ignore[import-not-found]

    _crear_curva("RioPrincipal", [(6.8, 0.45, 0.10), (7.8, 0.25, 0.10), (8.7, 0.05, 0.10)], 0.15, m_cian)
    _crear_curva("BrazoMapocho", [(8.7, 0.05, 0.10), (9.8, 0.45, 0.10), (10.9, 0.70, 0.10)], 0.13, m_cian)
    _crear_curva("BrazoMaipo", [(8.7, 0.05, 0.10), (9.8, -0.45, 0.10), (10.9, -0.75, 0.10)], 0.13, m_cian)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.06, location=(8.3, 0.18, 0.95), rotation=(math.radians(90), 0.0, 0.0))
    cierre_aro = bpy.context.active_object
    cierre_aro.data.materials.append(m_rojo)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.19, location=(7.0, 0.42, 0.22))
    flujo_rio = bpy.context.active_object
    flujo_rio.data.materials.append(m_ambar)
    return [cierre_aro, flujo_rio]


def _animar(pulsos_z1, derrame_z2, zona3, cam, target_empty, n_frames: int) -> None:
    import bpy  # type: ignore[import-not-found]

    def ease_out(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return 1.0 - (1.0 - t) ** 3

    pulso_z1 = pulsos_z1[0]
    gota, charco = derrame_z2
    cierre_aro, flujo_rio = zona3

    for f in range(1, n_frames + 1):
        bpy.context.scene.frame_set(f)
        p = (f - 1) / max(1, n_frames - 1)

        # Sincronizado con los 5 bloques del guion:
        # 0.00-0.16 (Gancho): Zona 3 ríos/clausura -> 0.16-0.44 (Enunciado): Zona 1 montaña/planta
        # 0.44-0.68 (Paso 1): Zona 2 clarificador pH -> 0.68-1.00 (Paso 2 + Resultado + Cierre): Zona 3 ríos (fijo al final)
        if p < 0.16:
            cx = 9.0
        elif p < 0.24:
            u = ease_out((p - 0.16) / 0.08)
            cx = 9.0 + (-9.0 - 9.0) * u
        elif p < 0.44:
            cx = -9.0
        elif p < 0.52:
            u = ease_out((p - 0.44) / 0.08)
            cx = -9.0 + 9.0 * u
        elif p < 0.68:
            cx = 0.0
        elif p < 0.76:
            u = ease_out((p - 0.68) / 0.08)
            cx = 0.0 + 9.0 * u
        else:
            cx = 9.0

        target_empty.location = (cx, 0.0, 0.70)
        cam.location = (cx, -13.6, 4.95)
        target_empty.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="location", frame=f)

        # Flujo Zona 1
        c1 = (p * 6.0) % 1.0
        pulso_z1.location = (-9.8 + 2.3 * c1, 0.05, 1.05 - 0.30 * c1)
        pulso_z1.keyframe_insert(data_path="location", frame=f)

        # Gota y charco Zona 2
        c2 = (p * 7.0) % 1.0
        gota.location = (1.02 + 0.12 * c2, -0.35 - 0.30 * c2, 1.15 - 0.95 * c2)
        gota.keyframe_insert(data_path="location", frame=f)
        osc = 0.9 + 0.2 * math.sin(p * math.pi * 10.0)
        charco.scale = (1.3 * osc, 1.1 * osc, 0.15)
        charco.keyframe_insert(data_path="scale", frame=f)

        # Aro y flujo Zona 3
        cierre_aro.rotation_euler = (math.radians(90), 0.0, p * math.pi * 5.0)
        cierre_aro.keyframe_insert(data_path="rotation_euler", frame=f)
        c3 = (p * 5.0) % 1.0
        flujo_rio.location = (6.8 + 3.8 * c3, 0.45 - 0.40 * c3, 0.22)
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
    scn.frame_step = 2

    world = bpy.data.worlds.new("Blueprint")
    scn.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.015, 0.022, 0.038, 1.0)
        bg.inputs[1].default_value = 1.0

    for loc, ener in [((-9.0, -7.0, 8.0), 500.0), ((0.0, -7.0, 8.0), 500.0), ((9.0, -7.0, 8.0), 500.0)]:
        bpy.ops.object.light_add(type="AREA", location=loc)
        lgt = bpy.context.active_object
        lgt.data.energy = ener
        lgt.data.size = 4.5

    m_linea = _mat("Linea", (0.08, 0.16, 0.28), fuerza=0.8)
    m_azul = _mat("Azul", (0.09, 0.18, 0.34), fuerza=0.4)
    m_vidrio = _mat("Vidrio", (0.20, 0.65, 0.90), fuerza=0.5, alpha=0.35, rough=0.1)
    m_blanco = _mat("Blanco", (0.90, 0.94, 1.00), fuerza=1.1)
    m_cian = _mat("Cian", (0.22, 0.74, 0.97), fuerza=1.9)
    m_ambar = _mat("Ambar", (0.96, 0.62, 0.04), fuerza=2.6)
    m_rojo = _mat("Rojo", (0.94, 0.27, 0.27), fuerza=2.8)

    _construir_grilla(m_linea)
    z1 = _construir_zona_1(m_azul, m_vidrio, m_blanco, m_cian, m_ambar)
    z2 = _construir_zona_2(m_vidrio, m_cian, m_ambar, m_rojo)
    z3 = _construir_zona_3(m_cian, m_rojo, m_ambar)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(9.0, 0.0, 0.70))
    target_empty = bpy.context.active_object

    bpy.ops.object.camera_add(location=(9.0, -13.6, 4.95))
    cam = bpy.context.active_object
    cam.data.lens = 42.0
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
