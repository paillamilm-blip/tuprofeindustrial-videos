"""Backend 3D headless con Blender para escenas con luces, sombras y materiales PBR."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .entorno import raiz_proyecto
from .errores import ErrorMotor

RUTA_BLENDER_MAC = Path("/Applications/Blender.app/Contents/MacOS/Blender")


@dataclass
class ResultadoRender3D:
    video: Path
    comando: list[str]
    motor: str = "blender"


def detectar_blender() -> Path | None:
    """Devuelve el ejecutable de Blender si está disponible en macOS o en PATH."""
    if RUTA_BLENDER_MAC.exists():
        return RUTA_BLENDER_MAC
    en_path = shutil.which("blender")
    return Path(en_path) if en_path else None


def exigir_blender() -> Path:
    """Devuelve la ruta de Blender o lanza ErrorMotor claro si no está instalado."""
    ruta = detectar_blender()
    if ruta is None:
        raise ErrorMotor(
            "El guion pide `motor: blender`, pero Blender no está instalado en este equipo.",
            ayuda="Instálalo con `brew install --cask blender` o desde https://www.blender.org/download/.",
        )
    return ruta


def construir_comando_blender(
    blender_bin: Path,
    script_escena: Path,
    salida_video: Path,
    ancho: int = 1080,
    alto: int = 1920,
    fps: int = 30,
    modelo_blend: Path | None = None,
    modelo_glb: Path | None = None,
) -> list[str]:
    """Arma el comando headless de Blender para renderizar animación 1080x1920 a 30 fps."""
    cmd = [str(blender_bin), "--background"]
    if modelo_blend is not None:
        cmd.append(str(modelo_blend))
    cmd.extend([
        "--python",
        str(script_escena),
        "--render-anim",
        "--",
        "--salida",
        str(salida_video),
        "--ancho",
        str(ancho),
        "--alto",
        str(alto),
        "--fps",
        str(fps),
    ])
    if modelo_glb is not None:
        cmd.extend(["--modelo-glb", str(modelo_glb)])
    return cmd


def resolver_ruta_3d(ruta_relativa: str) -> Path:
    """Resuelve un script o .blend dentro de ``assets/3d/`` o como ruta directa."""
    p = Path(ruta_relativa)
    if p.is_absolute() and p.exists():
        return p
    en_assets = raiz_proyecto() / "assets" / "3d" / ruta_relativa
    if en_assets.exists():
        return en_assets
    en_raiz = raiz_proyecto() / ruta_relativa
    return en_raiz


def huella_bloque_3d(
    script_path: Path,
    ancho: int,
    alto: int,
    fps: int,
    blend_path: Path | None = None,
    glb_path: Path | None = None,
    bloque_id: str = "",
) -> str:
    """Identificador determinista del bloque 3D (independiente de subtítulos o textos 2D del YAML)."""
    h = hashlib.sha256()
    h.update(script_path.read_bytes())
    h.update(f"|{ancho}x{alto}@{fps}|{bloque_id}".encode("utf-8"))
    for extra in (blend_path, glb_path):
        if extra is not None and extra.exists():
            st = extra.stat()
            h.update(f"|{extra.name}:{st.st_size}:{int(st.st_mtime)}".encode("utf-8"))
    return h.hexdigest()[:16]


def _script_visor_glb_por_defecto() -> Path:
    """Crea (si no existe) un script Blender genérico para importar y orbitar un archivo ``.glb``."""
    ruta = raiz_proyecto() / "salida" / "_cache" / "3d" / "_visor_glb_auto.py"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    codigo = '''"""Visor automático de modelos .glb en Blender headless (generado por TPI)."""
import argparse
import math
import sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--salida", required=True)
ap.add_argument("--ancho", type=int, default=1080)
ap.add_argument("--alto", type=int, default=1080)
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--modelo-glb", required=True)
args = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=args.modelo_glb)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
scene.render.resolution_x = args.ancho
scene.render.resolution_y = args.alto
scene.render.fps = args.fps
scene.frame_start = 1
scene.frame_end = args.fps * 5

# Encuadre automático del bounding box del .glb
meshes = [o for o in scene.objects if o.type == "MESH"]
if meshes:
    coords = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    centro = sum(coords, Vector()) / len(coords)
    radio = max((c - centro).length for c in coords) or 1.0
else:
    centro = Vector((0, 0, 0))
    radio = 2.0

pivot = bpy.data.objects.new("Pivot", None)
pivot.location = centro
scene.collection.objects.link(pivot)

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam.location = (0, -radio * 2.6, radio * 1.1)
cam.parent = pivot

track = cam.constraints.new(type="TRACK_TO")
track.target = pivot
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"

pivot.rotation_euler = (0, 0, 0)
pivot.keyframe_insert(data_path="rotation_euler", frame=1)
pivot.rotation_euler = (0, 0, math.radians(35))
pivot.keyframe_insert(data_path="rotation_euler", frame=scene.frame_end)

for idx, (loc, energy) in enumerate([((4, -4, 5), 400), ((-4, 3, 3), 200), ((0, 5, 2), 150)]):
    ld = bpy.data.lights.new(f"L{idx}", type="AREA")
    ld.energy = energy
    lo = bpy.data.objects.new(f"L{idx}", ld)
    lo.location = loc
    scene.collection.objects.link(lo)

scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.filepath = args.salida
'''
    if not ruta.exists() or ruta.read_text(encoding="utf-8") != codigo:
        ruta.write_text(codigo, encoding="utf-8")
    return ruta


def renderizar_blender(
    script_escena: Path | str | None,
    salida_video: Path,
    ancho: int = 1080,
    alto: int = 1920,
    fps: int = 30,
    modelo_blend: Path | str | None = None,
    modelo_glb: Path | str | None = None,
    bloque_id: str = "",
    usar_cache: bool = True,
) -> ResultadoRender3D:
    """Ejecuta Blender en modo headless (o reutiliza la caché del bloque 3D si no cambió la escena)."""
    glb_path = resolver_ruta_3d(str(modelo_glb)) if modelo_glb else None
    if glb_path is not None and not glb_path.exists():
        raise ErrorMotor(
            f"No encuentro el modelo .glb «{glb_path}».",
            ayuda="Guarda el archivo .glb en `assets/3d/`.",
        )
    if script_escena:
        script_path = resolver_ruta_3d(str(script_escena))
        if not script_path.exists():
            raise ErrorMotor(
                f"No encuentro el script 3D «{script_path}».",
                ayuda="Guarda el script de escena en `assets/3d/`.",
            )
    elif glb_path is not None:
        script_path = _script_visor_glb_por_defecto()
    else:
        raise ErrorMotor("Falta `escena_3d` o `modelo_glb` para renderizar en Blender.")
    blend_path = resolver_ruta_3d(str(modelo_blend)) if modelo_blend else None
    salida_video.parent.mkdir(parents=True, exist_ok=True)

    cache_dir = raiz_proyecto() / "salida" / "_cache" / "3d"
    cache_dir.mkdir(parents=True, exist_ok=True)
    key_3d = huella_bloque_3d(script_path, ancho, alto, fps, blend_path, glb_path, bloque_id=bloque_id)
    cache_mp4 = cache_dir / f"{script_path.stem}_{key_3d}.mp4"

    if usar_cache and cache_mp4.exists() and cache_mp4.stat().st_size > 1024:
        shutil.copy2(cache_mp4, salida_video)
        return ResultadoRender3D(video=salida_video, comando=["cache_3d", str(cache_mp4)])

    blender_bin = exigir_blender()
    cmd = construir_comando_blender(
        blender_bin=blender_bin,
        script_escena=script_path,
        salida_video=salida_video,
        ancho=ancho,
        alto=alto,
        fps=fps,
        modelo_blend=blend_path,
        modelo_glb=glb_path,
    )
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        detalle = (proc.stderr or proc.stdout or "").strip().splitlines()[-8:]
        raise ErrorMotor(
            "Blender falló al renderizar la escena 3D.",
            ayuda="\n".join(detalle) if detalle else "Revisa el script 3D en assets/3d/.",
        )
    frames_dir = salida_video.parent / "frames_3d"
    if not salida_video.exists() and frames_dir.exists():
        from . import entorno

        ffmpeg = entorno.ffmpeg_cualquiera()
        if ffmpeg is None:
            raise ErrorMotor("FFmpeg es necesario para empaquetar los cuadros 3D de Blender.")
        enc = subprocess.run(
            [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-framerate",
                str(fps),
                "-i",
                str(frames_dir / "frame_%04d.png"),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "18",
                str(salida_video),
            ],
            capture_output=True,
            text=True,
        )
        if enc.returncode != 0:
            raise ErrorMotor("No se pudo empaquetar la secuencia 3D de Blender con FFmpeg.", ayuda=enc.stderr)
    if usar_cache and salida_video.exists() and salida_video.stat().st_size > 1024:
        shutil.copy2(salida_video, cache_mp4)
    return ResultadoRender3D(video=salida_video, comando=cmd)
