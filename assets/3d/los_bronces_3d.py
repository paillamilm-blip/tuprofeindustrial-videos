"""Escena 3D PBR realista de Minera Los Bronces (Blender 4.x / 5.x EEVEE).

Reconstruye las 3 zonas con materiales PBR reales (sin emisión plana en sólidos), sombras,
geometría orgánica/industrial y animaciones fluidas dentro de la banda central (22%-58%):
  - Zona 1 (x = -9): Cordillera rocosa orgánica + nieve + arroyo + tubería con bridas + nave/planta + 6 pulsos de caudal.
  - Zona 2 (x =  0): Clarificador industrial con puente raspador giratorio + líquido turbio + cascada de 8 gotas.
  - Zona 3 (x = +9): Cuenca de ríos curva + pluma contaminante avanzando + señal física 3D de cierre (X).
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


def _mat_pbr(
    nombre: str,
    color: tuple[float, float, float],
    *,
    metallic: float = 0.0,
    roughness: float = 0.5,
    alpha: float = 1.0,
    emision: float = 0.0,
):
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new(name=nombre)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emision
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
    curva.bevel_resolution = 5
    spline = curva.splines.new("NURBS")
    spline.points.add(len(puntos) - 1)
    for idx, pt in enumerate(puntos):
        spline.points[idx].co = (pt[0], pt[1], pt[2], 1.0)
    spline.use_endpoint_u = True
    obj = bpy.data.objects.new(nombre, curva)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def _suelo_blueprint(m_suelo, m_linea) -> None:
    import bpy  # type: ignore[import-not-found]

    # Suelo continuo oscuro mate para recibir sombras reales
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.0))
    piso = bpy.context.active_object
    piso.scale = (36.0, 14.0, 1.0)
    piso.data.materials.append(m_suelo)

    # Grilla sutil por zona contenida dentro de los márgenes
    for cx in (-9.0, 0.0, 9.0):
        for dx in (-2.2, -1.1, 0.0, 1.1, 2.2):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx + dx, 0.0, 0.005))
            lx = bpy.context.active_object
            lx.scale = (0.015, 4.4, 0.004)
            lx.data.materials.append(m_linea)
        for dy in (-2.2, -1.1, 0.0, 1.1, 2.2):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, dy, 0.005))
            ly = bpy.context.active_object
            ly.scale = (4.4, 0.015, 0.004)
            ly.data.materials.append(m_linea)


def _construir_cordillera_y_planta(m_roca, m_nieve, m_metal, m_vidrio, m_agua, m_ambar) -> list:
    """Zona 1 (x = -9): Cordillera orgánica bmesh + nieve + arroyo + tubería industrial + planta."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    # Malla de cordillera orgánica (22 x 16)
    bm = bmesh.new()
    nx, ny = 22, 16
    verts = []
    for i in range(nx):
        fila = []
        u = i / (nx - 1)
        x = -11.4 + u * 2.8
        for j in range(ny):
            v = j / (ny - 1)
            y = -1.7 + v * 3.4
            # Tres cumbres orgánicas + rugosidad
            h1 = 2.15 * math.exp(-((x + 10.5) ** 2 / 0.55 + (y - 0.35) ** 2 / 0.70))
            h2 = 1.65 * math.exp(-((x + 9.6) ** 2 / 0.45 + (y + 0.55) ** 2 / 0.60))
            h3 = 1.35 * math.exp(-((x + 10.8) ** 2 / 0.40 + (y + 0.70) ** 2 / 0.50))
            ruido = 0.14 * math.sin(x * 4.7) * math.cos(y * 5.3)
            borde = min(1.0, min(u, 1 - u, v, 1 - v) * 4.5)
            z = max(0.0, (h1 + h2 + h3 + ruido) * borde)
            fila.append(bm.verts.new((x, y, z)))
        verts.append(fila)
    for i in range(nx - 1):
        for j in range(ny - 1):
            bm.faces.new((verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]))
    mesh = bpy.data.meshes.new("CordilleraMesh")
    bm.to_mesh(mesh)
    bm.free()
    cord = bpy.data.objects.new("Cordillera", mesh)
    bpy.context.collection.objects.link(cord)
    cord.data.materials.append(m_roca)
    for poly in cord.data.polygons:
        poly.use_smooth = True

    # Casquetes de nieve sobre las 2 cumbres principales
    for sx, sy, sz, sr in [(-10.5, 0.35, 1.85, 0.58), (-9.6, -0.55, 1.42, 0.42)]:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=sr, location=(sx, sy, sz))
        sn = bpy.context.active_object
        sn.scale = (1.1, 1.0, 0.52)
        sn.data.materials.append(m_nieve)

    # Arroyo de deshielo + tubería industrial con codos y bridas hacia planta
    _crear_curva("ArroyoDeshielo", [(-10.3, 0.25, 1.25), (-9.6, 0.10, 0.75), (-9.0, 0.0, 0.45)], 0.075, m_agua)
    _crear_curva("TuberiaPlanta", [(-9.0, 0.0, 0.45), (-8.4, 0.0, 0.45), (-7.9, 0.0, 0.72), (-7.5, 0.0, 0.72)], 0.11, m_metal)
    for bx, bz in [(-8.65, 0.45), (-8.15, 0.58), (-7.65, 0.72)]:
        bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.032, location=(bx, 0.0, bz), rotation=(0.0, math.radians(90), 0.0))
        bpy.context.active_object.data.materials.append(m_ambar)

    # Nave industrial + 2 tanques de neutralización
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-6.85, 0.2, 0.55))
    nave = bpy.context.active_object
    nave.scale = (1.35, 1.75, 1.10)
    nave.data.materials.append(m_metal)
    # Techo inclinado / detalle estructural
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-6.85, 0.2, 1.16))
    techo = bpy.context.active_object
    techo.scale = (1.45, 1.85, 0.12)
    techo.data.materials.append(m_ambar)
    # Tanque frontal translúcido con líquido
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.52, depth=1.05, location=(-7.15, -0.75, 0.54))
    bpy.context.active_object.data.materials.append(m_vidrio)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.46, depth=0.78, location=(-7.15, -0.75, 0.40))
    bpy.context.active_object.data.materials.append(m_agua)

    # 6 pulsos de caudal fluyendo continuamente por la tubería
    pulsos = []
    for k in range(6):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=(-9.0, 0.0, 0.45))
        p = bpy.context.active_object
        p.data.materials.append(m_ambar if k % 2 == 0 else m_agua)
        pulsos.append(p)
    return pulsos


def _construir_clarificador(m_metal, m_vidrio, m_turbio, m_agua, m_ambar, m_rojo) -> tuple[object, list]:
    """Zona 2 (x = 0): Clarificador industrial con puente raspador giratorio y cascada de 8 gotas."""
    import bpy  # type: ignore[import-not-found]

    _crear_curva("EntradaClarificador", [(-2.1, 0.0, 0.95), (-1.4, 0.0, 0.95), (-1.05, 0.0, 0.95)], 0.11, m_metal)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.032, location=(-1.55, 0.0, 0.95), rotation=(0.0, math.radians(90), 0.0))
    bpy.context.active_object.data.materials.append(m_ambar)

    # Muro metálico + aro superior + líquido turbio interior
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.18, depth=1.22, location=(0.0, 0.0, 0.61))
    bpy.context.active_object.data.materials.append(m_vidrio)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.08, depth=0.92, location=(0.0, 0.0, 0.47))
    bpy.context.active_object.data.materials.append(m_turbio)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.18, minor_radius=0.06, location=(0.0, 0.0, 1.24))
    bpy.context.active_object.data.materials.append(m_metal)

    # Puente raspador giratorio sobre el clarificador
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 1.33))
    puente = bpy.context.active_object
    puente.scale = (2.25, 0.22, 0.10)
    puente.data.materials.append(m_ambar)

    # Rebalse lateral + 8 gotas animadas + poza turbia
    _crear_curva("ChorroRebalse", [(1.10, -0.18, 1.05), (1.38, -0.45, 0.65), (1.42, -0.65, 0.08)], 0.10, m_turbio)
    gotas = []
    for _ in range(8):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.10, location=(1.25, -0.35, 0.90))
        g = bpy.context.active_object
        g.data.materials.append(m_rojo)
        gotas.append(g)

    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.62, depth=0.05, location=(1.42, -0.65, 0.03))
    poza = bpy.context.active_object
    poza.data.materials.append(m_turbio)
    return puente, [*gotas, poza]


def _construir_rios_y_cierre(m_agua, m_turbio, m_metal, m_rojo) -> list:
    """Zona 3 (x = +9): Cauce bifurcado + pluma contaminante avanzando + señal física 3D de cierre (X)."""
    import bpy  # type: ignore[import-not-found]

    _crear_curva("RioSanFrancisco", [(6.8, 0.55, 0.04), (7.8, 0.30, 0.04), (8.8, 0.05, 0.04)], 0.18, m_agua)
    _crear_curva("RioMapocho", [(8.8, 0.05, 0.04), (9.9, 0.52, 0.04), (11.1, 0.80, 0.04)], 0.16, m_agua)
    _crear_curva("RioMaipo", [(8.8, 0.05, 0.04), (9.9, -0.50, 0.04), (11.1, -0.82, 0.04)], 0.16, m_agua)

    # Pluma contaminante avanzando por el cauce
    plumas = []
    for _ in range(5):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, location=(7.0, 0.50, 0.12))
        pl = bpy.context.active_object
        pl.scale = (1.3, 0.9, 0.35)
        pl.data.materials.append(m_turbio)
        plumas.append(pl)

    # Señal física 3D de captación cerrada: poste metálico + disco rojo + X cruzada
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.05, depth=0.95, location=(8.3, -0.55, 0.48))
    bpy.context.active_object.data.materials.append(m_metal)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.40, minor_radius=0.055, location=(8.3, -0.55, 1.05), rotation=(math.radians(90), 0.0, 0.0))
    aro = bpy.context.active_object
    aro.data.materials.append(m_rojo)
    for ang in (45.0, -45.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(8.3, -0.55, 1.05), rotation=(0.0, math.radians(ang), 0.0))
        barra = bpy.context.active_object
        barra.scale = (0.64, 0.06, 0.06)
        barra.data.materials.append(m_rojo)

    return [aro, *plumas]


def _animar(pulsos_z1, puente_z2, gotas_poza_z2, zona3, cam, target_empty, n_frames: int) -> None:
    import bpy  # type: ignore[import-not-found]

    def ease_out(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return 1.0 - (1.0 - t) ** 3

    gotas_z2 = gotas_poza_z2[:-1]
    poza_z2 = gotas_poza_z2[-1]
    aro_z3 = zona3[0]
    plumas_z3 = zona3[1:]

    for f in range(1, n_frames + 1):
        bpy.context.scene.frame_set(f)
        p = (f - 1) / max(1, n_frames - 1)

        if p < 0.16:
            cx = 9.0
        elif p < 0.24:
            cx = 9.0 + (-18.0) * ease_out((p - 0.16) / 0.08)
        elif p < 0.44:
            cx = -9.0
        elif p < 0.52:
            cx = -9.0 + 9.0 * ease_out((p - 0.44) / 0.08)
        elif p < 0.68:
            cx = 0.0
        elif p < 0.76:
            cx = 0.0 + 9.0 * ease_out((p - 0.68) / 0.08)
        else:
            cx = 9.0

        target_empty.location = (cx, 0.0, 0.65)
        cam.location = (cx, -13.2, 4.85)
        target_empty.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="location", frame=f)

        # 6 pulsos de caudal recorriendo Zona 1
        for k, pulso in enumerate(pulsos_z1):
            c1 = ((p * 7.0) + k / len(pulsos_z1)) % 1.0
            px = -9.0 + 1.5 * c1
            pz = 0.45 if c1 < 0.4 else (0.45 + (c1 - 0.4) * 0.45)
            pulso.location = (px, 0.0, min(0.72, pz))
            pulso.keyframe_insert(data_path="location", frame=f)

        # Puente raspador girando + 8 gotas cayendo en cascada en Zona 2
        puente_z2.rotation_euler = (0.0, 0.0, p * math.pi * 6.0)
        puente_z2.keyframe_insert(data_path="rotation_euler", frame=f)
        for k, g in enumerate(gotas_z2):
            c2 = ((p * 9.0) + k / len(gotas_z2)) % 1.0
            g.location = (1.12 + 0.30 * c2, -0.20 - 0.45 * c2, 1.05 - 0.98 * (c2 ** 1.4))
            g.keyframe_insert(data_path="location", frame=f)
        osc = 0.92 + 0.14 * math.sin(p * math.pi * 12.0)
        poza_z2.scale = (osc, osc, 1.0)
        poza_z2.keyframe_insert(data_path="scale", frame=f)

        # Pluma contaminante avanzando por el cauce + pulso en señal de cierre Zona 3
        for k, pl in enumerate(plumas_z3):
            c3 = ((p * 4.5) + k / len(plumas_z3)) % 1.0
            pl.location = (6.8 + 4.1 * c3, 0.52 - 0.55 * c3, 0.12)
            pl.keyframe_insert(data_path="location", frame=f)
        s_aro = 1.0 + 0.08 * math.sin(p * math.pi * 10.0)
        aro_z3.scale = (s_aro, s_aro, s_aro)
        aro_z3.keyframe_insert(data_path="scale", frame=f)


def main() -> None:
    import bpy  # type: ignore[import-not-found]

    args = _parsear_args()
    _limpiar()
    scn = bpy.context.scene
    motores = set(scn.render.bl_rna.properties["engine"].enum_items.keys())
    scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in motores else ("BLENDER_EEVEE" if "BLENDER_EEVEE" in motores else "CYCLES")
    if hasattr(scn, "eevee"):
        for attr, val in (("taa_render_samples", 8), ("use_bloom", True)):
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

    world = bpy.data.worlds.new("BlueprintPBR")
    scn.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.012, 0.018, 0.032, 1.0)
        bg.inputs[1].default_value = 0.9

    # Iluminación PBR real (Sol + Key cálida + Rim celeste por zona)
    bpy.ops.object.light_add(type="SUN", location=(0.0, -5.0, 10.0), rotation=(math.radians(48), math.radians(-18), math.radians(20)))
    sun = bpy.context.active_object
    sun.data.energy = 2.8

    for zx in (-9.0, 0.0, 9.0):
        bpy.ops.object.light_add(type="AREA", location=(zx - 2.5, -5.5, 6.0))
        l1 = bpy.context.active_object
        l1.data.energy = 420.0
        l1.data.size = 4.0
        bpy.ops.object.light_add(type="AREA", location=(zx + 3.0, 4.0, 4.5))
        l2 = bpy.context.active_object
        l2.data.energy = 260.0
        l2.data.color = (0.45, 0.78, 1.0)
        l2.data.size = 3.5

    m_suelo = _mat_pbr("Suelo", (0.02, 0.03, 0.05), roughness=0.92)
    m_linea = _mat_pbr("Linea", (0.07, 0.14, 0.25), roughness=0.5, emision=0.45)
    m_roca = _mat_pbr("Roca", (0.10, 0.15, 0.22), metallic=0.05, roughness=0.88)
    m_nieve = _mat_pbr("Nieve", (0.90, 0.94, 0.99), roughness=0.45)
    m_metal = _mat_pbr("Metal", (0.22, 0.30, 0.42), metallic=0.82, roughness=0.28)
    m_vidrio = _mat_pbr("Vidrio", (0.25, 0.72, 0.95), metallic=0.05, roughness=0.08, alpha=0.32)
    m_agua = _mat_pbr("Agua", (0.10, 0.65, 0.95), metallic=0.05, roughness=0.06, emision=0.75)
    m_turbio = _mat_pbr("Turbio", (0.58, 0.32, 0.12), metallic=0.05, roughness=0.18, emision=0.55)
    m_ambar = _mat_pbr("Ambar", (0.96, 0.62, 0.04), metallic=0.35, roughness=0.22, emision=1.25)
    m_rojo = _mat_pbr("Rojo", (0.94, 0.24, 0.24), metallic=0.20, roughness=0.22, emision=1.65)

    _suelo_blueprint(m_suelo, m_linea)
    pulsos_z1 = _construir_cordillera_y_planta(m_roca, m_nieve, m_metal, m_vidrio, m_agua, m_ambar)
    puente_z2, gotas_poza_z2 = _construir_clarificador(m_metal, m_vidrio, m_turbio, m_agua, m_ambar, m_rojo)
    zona3 = _construir_rios_y_cierre(m_agua, m_turbio, m_metal, m_rojo)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(9.0, 0.0, 0.65))
    target_empty = bpy.context.active_object

    bpy.ops.object.camera_add(location=(9.0, -13.2, 4.85))
    cam = bpy.context.active_object
    cam.data.lens = 42.0
    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = target_empty
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    scn.camera = cam

    _animar(pulsos_z1, puente_z2, gotas_poza_z2, zona3, cam, target_empty, n_frames)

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
    print("BLENDER_3D_PBR_OK:", salida)


if __name__ == "__main__":
    main()
