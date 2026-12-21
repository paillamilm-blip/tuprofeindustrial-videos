"""Escena 3D de prueba de concepto para Blender headless: tuerca hexagonal con material PBR acero.

Uso:
    blender --background --python assets/3d/tuerca_hexagonal_3d.py --render-anim -- --salida salida.mp4
"""

from __future__ import annotations

import argparse
import math
import sys


def _parsear_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", default="tuerca_3d.mp4")
    parser.add_argument("--ancho", type=int, default=1080)
    parser.add_argument("--alto", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    return parser.parse_args(argv)


def construir_escena() -> None:
    import bpy  # type: ignore[import-not-found]

    args = _parsear_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES" if "CYCLES" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = args.ancho
    scene.render.resolution_y = args.alto
    scene.render.fps = args.fps
    scene.frame_start = 1
    scene.frame_end = args.fps * 3
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.filepath = args.salida

    # Suelo mate para recibir sombras
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.6))
    suelo = bpy.context.active_object
    mat_suelo = bpy.data.materials.new("ConcretoMate")
    mat_suelo.use_nodes = True
    bsdf_s = mat_suelo.node_tree.nodes["Principled BSDF"]
    bsdf_s.inputs["Base Color"].default_value = (0.04, 0.05, 0.07, 1.0)
    bsdf_s.inputs["Roughness"].default_value = 0.85
    suelo.data.materials.append(mat_suelo)

    # Tuerca hexagonal con material PBR acero cepillado
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=1.2, depth=0.8, location=(0, 0, 0))
    tuerca = bpy.context.active_object
    mat_acero = bpy.data.materials.new("AceroPBR")
    mat_acero.use_nodes = True
    bsdf_a = mat_acero.node_tree.nodes["Principled BSDF"]
    bsdf_a.inputs["Base Color"].default_value = (0.68, 0.72, 0.78, 1.0)
    bsdf_a.inputs["Metallic"].default_value = 0.95
    bsdf_a.inputs["Roughness"].default_value = 0.28
    tuerca.data.materials.append(mat_acero)

    # Animación de rotación 360°
    tuerca.rotation_euler = (0.35, 0.0, 0.0)
    tuerca.keyframe_insert(data_path="rotation_euler", frame=1)
    tuerca.rotation_euler = (0.35, 0.0, math.tau)
    tuerca.keyframe_insert(data_path="rotation_euler", frame=scene.frame_end)

    # Iluminación de estudio + cámara vertical
    bpy.ops.object.light_add(type="AREA", location=(3.0, -3.0, 4.0))
    luz_clave = bpy.context.active_object
    luz_clave.data.energy = 450

    bpy.ops.object.camera_add(location=(0.0, -5.2, 1.6), rotation=(math.radians(74), 0.0, 0.0))
    scene.camera = bpy.context.active_object


if __name__ == "__main__":
    construir_escena()
