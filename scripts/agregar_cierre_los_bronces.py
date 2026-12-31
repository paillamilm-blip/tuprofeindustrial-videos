"""Agrega el bloque de cierre CTA (Opcion 2: 'Comparte y siguenos') al video final de Los Bronces
sin re-renderizar los 2496 cuadros anteriores:
1. Sintetiza voz_final_cierre.wav con Charon.
2. Mezcla audio completo (-20 dB ducking + -14 LUFS).
3. Renderiza solo los ~4.5 s del cierre en Blender (fondo negro puro, tarjeta limpia).
4. Une video base + cierre, quema subtitulos Whisper (consola_noche, y=0.74) y genera hoja-contactos.jpg.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from tpi_videos import auditoria, efectos_sfx, entorno, musica, render, voz_gemini  # noqa: E402

WORK_DIR = RAIZ / "salida" / "_cache" / "los_bronces_blender"
LAYERS_DIR = WORK_DIR / "capas_final"
OUT_DIR = RAIZ / "salida" / "los-bronces-impacto-ambiental"
FUENTES = RAIZ / "src" / "tpi_videos" / "assets" / "fuentes"

TEXTO_CIERRE = "Comparte este análisis para que se entienda con cifras reales y síguenos para más ingeniería aplicada."


def fnt(nombre: str, tam: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FUENTES / nombre), tam)


def leer_wav_mono(ruta: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(ruta), "rb") as wf:
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767.0, sr


def escribir_wav_mono(ruta: Path, arr: np.ndarray, sr: int) -> None:
    arr = np.clip(arr, -0.98, 0.98)
    pcm = (arr * 32767.0).astype(np.int16)
    with wave.open(str(ruta), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def main() -> None:
    entorno.preparar()
    tl = json.loads((WORK_DIR / "timeline_final.json").read_text(encoding="utf-8"))

    # 1. Sintetizar voz de cierre con Charon
    wav_cierre = WORK_DIR / "voz_final_cierre.wav"
    if not wav_cierre.exists():
        print("🎙️ Sintetizando cierre CTA con Charon…")
        estilo = voz_gemini.estilo_con_ritmo(None, None, molde="dato_nocturno", red="instagram")
        cli = voz_gemini.cliente_tts()
        wav_cierre.write_bytes(voz_gemini.sintetizar(TEXTO_CIERRE, voz="Charon", estilo=estilo, cliente=cli))

    # 2. Reconstruir audio completo alineado a los 2496 cuadros base (83.20 s) + cierre
    voz_base, sr = leer_wav_mono(WORK_DIR / "voz_final_completa.wav")
    n_base = int(round(83.20 * sr))
    if len(voz_base) < n_base:
        voz_base = np.pad(voz_base, (0, n_base - len(voz_base)))
    else:
        voz_base = voz_base[:n_base]

    arr_cierre, _ = leer_wav_mono(wav_cierre)
    dur_cierre = len(arr_cierre) / float(sr)
    cola_silencio = 0.9
    dur_bloque_cierre = round(dur_cierre + cola_silencio, 3)

    voz_total = np.concatenate([voz_base, arr_cierre, np.zeros(int(round(cola_silencio * sr)), dtype=np.float32)])
    total_seg = round(83.20 + dur_bloque_cierre, 3)
    voz_full_path = WORK_DIR / "voz_final_con_cierre.wav"
    escribir_wav_mono(voz_full_path, voz_total, sr)

    t10, t11 = tl["bloque1"]
    t20, t21 = tl["bloque2"]
    t30, t31 = tl["bloque3"]
    t_def = t10 + (t11 - t10) * 0.62
    t_met = t20 + (t21 - t20) * 0.66
    t_par = t30 + (t31 - t30) * 0.45
    eventos_sfx = [
        {"tipo": "cambio_paso", "tiempo": 0.15},
        {"tipo": "alerta_error", "tiempo": t_def},
        {"tipo": "cambio_paso", "tiempo": t20 + 0.30},
        {"tipo": "revelacion_resultado", "tiempo": t_met},
        {"tipo": "revelacion_resultado", "tiempo": t_met + 0.95},
        {"tipo": "revelacion_resultado", "tiempo": t_met + 1.90},
        {"tipo": "error_fatal", "tiempo": t_par},
        {"tipo": "revelacion_resultado", "tiempo": 83.25},
    ]
    sfx_path = WORK_DIR / "sfx_final_cierre.wav"
    efectos_sfx.generar_pista_sfx(eventos_sfx, total_seg, sfx_path)

    mus_path = WORK_DIR / "musica_final_cierre.wav"
    bucle = musica.componer(segundos=musica.SEGUNDOS_POR_DEFECTO, estilo="tenso")
    reps = int(np.ceil(total_seg * musica.FRECUENCIA / len(bucle))) + 1
    mus_full = np.tile(bucle, reps)[: int(round(total_seg * musica.FRECUENCIA))]
    escribir_wav_mono(mus_path, mus_full, musica.FRECUENCIA)

    audio_mix = WORK_DIR / "audio_final_con_cierre.wav"
    filtro = (
        "[1:a]volume=0.14,aresample=48000[m];"
        "[0:a]aresample=48000,asplit=2[v1][v2];"
        "[m][v1]sidechaincompress=threshold=0.015:ratio=10:attack=40:release=350:level_sc=1[m_duck];"
        "[2:a]aresample=48000,volume=0.65[sx];"
        "[v2][m_duck][sx]amix=inputs=3:duration=first:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(voz_full_path), "-i", str(mus_path), "-i", str(sfx_path),
            "-filter_complex", filtro, "-map", "[aout]", "-t", f"{total_seg:.3f}",
            str(audio_mix),
        ],
        check=True,
    )

    # 3. Tarjeta de cierre CTA (Logo TP FUERA de la tarjeta, centrado arriba)
    cta = Image.new("RGBA", (1400, 1060), (0, 0, 0, 0))
    dc = ImageDraw.Draw(cta)
    logo_path = RAIZ / "mis_ajustes" / "stickers" / "logo.png"
    if logo_path.exists():
        logo = Image.open(logo_path).convert("RGBA")
        logo.thumbnail((250, 250), Image.Resampling.LANCZOS)
        cta.paste(logo, ((1400 - logo.width) // 2, 15), logo)

    dc.rounded_rectangle([20, 310, 1380, 1040], radius=36, fill=(14, 17, 23, 245), outline=(245, 158, 11, 255), width=5)

    def centrar_txt(y: int, txt: str, font_obj: ImageFont.FreeTypeFont, color: tuple[int, int, int, int]) -> None:
        bbox = dc.textbbox((0, 0), txt, font=font_obj)
        w_t = bbox[2] - bbox[0]
        dc.text(((1400 - w_t) // 2, y), txt, font=font_obj, fill=color)

    centrar_txt(365, "@TUPROFEINDUSTRIAL", fnt("Montserrat-Black.ttf", 54), (251, 191, 36, 255))
    dc.line([(180, 452), (1220, 452)], fill=(245, 158, 11, 170), width=4)
    centrar_txt(505, "COMPARTE Y SÍGUENOS", fnt("Montserrat-Black.ttf", 84), (255, 255, 255, 255))
    centrar_txt(645, "Para que se entienda con cifras reales", fnt("Montserrat-SemiBold.ttf", 44), (203, 213, 225, 255))
    centrar_txt(725, "Ingeniería aplicada · Casos oficiales", fnt("Montserrat-SemiBold.ttf", 40), (56, 189, 248, 255))
    cta_path = LAYERS_DIR / "cierre_cta.png"
    cta.save(cta_path)

    # 4. Renderizar solo los cuadros del cierre en Blender (~15 segundos)
    n_cierre = int(math.ceil(dur_bloque_cierre * 30))
    cierre_dir = WORK_DIR / "frames_cierre"
    cierre_dir.mkdir(parents=True, exist_ok=True)
    blender_code = f"""
import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 8
sc.frame_start = 1
sc.frame_end = {n_cierre}
sc.render.fps = 30
sc.render.resolution_x = 1080
sc.render.resolution_y = 1920
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('M')
sc.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.004, 0.005, 0.008, 1.0)
bpy.ops.object.camera_add(location=(0.0, 0.0, 14.5))
cam = bpy.context.active_object
cam.data.lens = 50.0
cam.data.sensor_fit = 'HORIZONTAL'
cam.data.sensor_width = 36.0
sc.camera = cam

bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 1.35, 0.3))
pl = bpy.context.active_object
pl.scale = (8.4, 6.36, 1.0)
mat = bpy.data.materials.new('MC')
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial')
mix = nt.nodes.new('ShaderNodeMixShader')
tr = nt.nodes.new('ShaderNodeBsdfTransparent')
em = nt.nodes.new('ShaderNodeEmission')
tx = nt.nodes.new('ShaderNodeTexImage')
tx.image = bpy.data.images.load({str(cta_path)!r})
nt.links.new(tx.outputs['Color'], em.inputs['Color'])
nt.links.new(tx.outputs['Alpha'], mix.inputs['Fac'])
nt.links.new(tr.outputs['BSDF'], mix.inputs[1])
nt.links.new(em.outputs['Emission'], mix.inputs[2])
nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
pl.data.materials.append(mat)

pl.scale = (7.2, 5.45, 1.0)
pl.keyframe_insert(data_path='scale', frame=1)
pl.scale = (8.4, 6.36, 1.0)
pl.keyframe_insert(data_path='scale', frame=14)
cam.location = Vector((0.0, 0.0, 14.8))
cam.keyframe_insert(data_path='location', frame=1)
cam.location = Vector((0.0, 0.0, 14.0))
cam.keyframe_insert(data_path='location', frame={n_cierre})

sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 94
sc.render.filepath = {str(cierre_dir / 'frame_')!r}
bpy.ops.render.render(animation=True)
"""
    script_tmp = WORK_DIR / "render_cierre_tmp.py"
    script_tmp.write_text(blender_code, encoding="utf-8")
    subprocess.run(["blender", "--background", "--python-exit-code", "1", "--python", str(script_tmp)], check=True)

    # 5. Concatenar video base + cierre + audio_final_con_cierre.wav
    v_base = WORK_DIR / "base_sin_sub.mp4"
    v_cierre = WORK_DIR / "cierre_sin_sub.mp4"
    v_concat = WORK_DIR / "concat_con_audio.mp4"
    subprocess.run(["ffmpeg", "-y", "-framerate", "30", "-i", str(WORK_DIR / "frames_final" / "frame_%04d.jpg"), "-c:v", "libx264", "-b:v", "4500k", "-pix_fmt", "yuv420p", str(v_base)], check=True)
    subprocess.run(["ffmpeg", "-y", "-framerate", "30", "-i", str(cierre_dir / "frame_%04d.jpg"), "-c:v", "libx264", "-b:v", "4500k", "-pix_fmt", "yuv420p", str(v_cierre)], check=True)
    concat_txt = WORK_DIR / "concat_list.txt"
    concat_txt.write_text(f"file '{v_base}'\nfile '{v_cierre}'\n", encoding="utf-8")
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(audio_mix), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            str(v_concat),
        ],
        check=True,
    )

    # 6. Subtitulos Whisper + reempaque final + hoja de contactos + auditoria
    texto_total = f"{tl['texto_completo']} {TEXTO_CIERRE}"
    sub = render.subtitular_video(
        v_concat,
        texto=texto_total,
        modelo="base",
        carpeta_salida=OUT_DIR,
        tema="consola_noche",
    )
    destino = OUT_DIR / "los-bronces-impacto-ambiental.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(sub),
            "-c:v", "libx264", "-b:v", "4500k", "-maxrate", "6000k", "-bufsize", "9000k",
            "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "copy", str(destino),
        ],
        check=True,
    )
    hoja = OUT_DIR / "hoja-contactos.jpg"
    paso = max(1.0, total_seg / 9.0)
    subprocess.run(["ffmpeg", "-y", "-i", str(destino), "-vf", f"fps=1/{paso:.2f},scale=360:-1,tile=3x3", "-frames:v", "1", str(hoja)], check=True)
    print("Auditoria:", auditoria.auditar_video(destino, muestras=9))


if __name__ == "__main__":
    main()
