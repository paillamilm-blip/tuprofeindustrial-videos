"""Orquestador completo para 'Los Bronces: 3 Escenas de la Falla' en Blender 2.5D + motor TPI.

Flujo:
1. Sintetiza y cachea la locucion oficial con Charon (voz_gemini).
2. Genera SFX (efectos_sfx) y cama musical (musica) con ducking (-20 dB) + -14 LUFS.
3. Genera las capas PNG transparentes en alta resolucion (Pillow + Montserrat).
4. Ejecuta Blender headless (scripts/blender_escena_los_bronces_blender.py).
5. Une video + audio mezclado y quema subtitulos Whisper (y=0.74, consola_noche).
6. Genera hoja-contactos.jpg para verificacion visual.
"""

from __future__ import annotations

import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from tpi_videos import efectos_sfx, entorno, musica, render, voz_gemini  # noqa: E402

WORK_DIR = RAIZ / "salida" / "_cache" / "los_bronces_blender"
LAYERS_DIR = WORK_DIR / "capas"
OUT_DIR = RAIZ / "salida" / "los-bronces-3-escenas-blender"
FUENTES = RAIZ / "src" / "tpi_videos" / "assets" / "fuentes"
ILUS = RAIZ / "assets" / "ilustraciones" / "los_bronces"
BLENDER_SCRIPT = RAIZ / "scripts" / "blender_escena_los_bronces_blender.py"

LOCUCIONES = [
    (
        "gancho",
        "Así colapsó el sistema hidráulico de minera Los Bronces, explicado en tres escenas y con los números oficiales.",
    ),
    (
        "escena1",
        "Escena uno: la sobrecarga. La planta de neutralización se diseñó para 1.500 metros cúbicos por hora, "
        "pero con los deshielos extremos el flujo total llegó a 2.800. Eso supera en 86,7 por ciento el diseño "
        "nominal y genera un déficit de 1.300 metros cúbicos por hora —unos 361 litros por segundo—.",
    ),
    (
        "escena2",
        "Escena dos: la química. Con el clarificador superado por la sobrecarga, la descarga sin tratar cayó de "
        "pH 5,2 a 3,6. En escala logarítmica, diez elevado a 1,6 equivale a 39,8 veces más concentración de iones "
        "hidrógeno. Frente al agua neutralizada de la propia mina, eso significó 215 veces más hierro, 32 veces "
        "más cobre y 16 veces más arsénico.",
    ),
    (
        "escena3",
        "Escena tres: la consecuencia. La descarga de metales pesados en El Arrayán obligó a cerrar captaciones "
        "preventivas en el Mapocho mientras el Maipo sostuvo el agua potable. Hoy la causa S-87-2026 del Segundo "
        "Tribunal Ambiental mantiene paralizada la extracción y metalurgia hasta el 15 de enero de 2027, dejando "
        "solo las labores de control y seguridad.",
    ),
]


def fnt(nombre: str, tam: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FUENTES / nombre), tam)


def duracion_wav(ruta: Path) -> float:
    with wave.open(str(ruta), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def leer_wav_mono(ruta: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(ruta), "rb") as wf:
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767.0
    return arr, sr


def escribir_wav_mono(ruta: Path, arr: np.ndarray, sr: int) -> None:
    arr = np.clip(arr, -0.98, 0.98)
    pcm = (arr * 32767.0).astype(np.int16)
    with wave.open(str(ruta), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def preparar_audio() -> dict[str, object]:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    estilo = voz_gemini.estilo_con_ritmo(None, None, molde="dato_nocturno", red="instagram")
    cliente = None

    partes: list[np.ndarray] = []
    sr_base = 24_000
    tiempos: dict[str, list[float]] = {}
    cursor = 0.0
    pausa_entre = 0.45

    for clave, texto in LOCUCIONES:
        wav_path = WORK_DIR / f"voz_{clave}.wav"
        if not wav_path.exists():
            if cliente is None:
                cliente = voz_gemini.cliente_tts()
            print(f"🎙️ Sintetizando {clave} con Charon…")
            audio_bytes = voz_gemini.sintetizar(texto, voz="Charon", estilo=estilo, cliente=cliente)
            wav_path.write_bytes(audio_bytes)
        arr, sr = leer_wav_mono(wav_path)
        sr_base = sr
        dur = len(arr) / float(sr)
        tiempos[clave] = [round(cursor, 3), round(cursor + dur, 3)]
        partes.append(arr)
        partes.append(np.zeros(int(round(pausa_entre * sr)), dtype=np.float32))
        cursor += dur + pausa_entre

    # Retencion final de 1.5 s
    partes.append(np.zeros(int(round(1.5 * sr_base)), dtype=np.float32))
    total_seg = round(cursor + 1.5, 3)

    voz_full = np.concatenate(partes)
    voz_path = WORK_DIR / "voz_completa.wav"
    escribir_wav_mono(voz_path, voz_full, sr_base)

    # Eventos SFX sincronizados
    t10, t11 = tiempos["escena1"]
    t20, t21 = tiempos["escena2"]
    t30, t31 = tiempos["escena3"]
    t_def = t10 + (t11 - t10) * 0.58
    t_met = t20 + (t21 - t20) * 0.64
    t_par = t30 + (t31 - t30) * 0.48
    eventos_sfx = [
        {"tipo": "cambio_paso", "tiempo": 0.15},
        {"tipo": "alerta_error", "tiempo": t_def},
        {"tipo": "cambio_paso", "tiempo": t20 + 0.35},
        {"tipo": "revelacion_resultado", "tiempo": t_met},
        {"tipo": "revelacion_resultado", "tiempo": t_met + 0.45},
        {"tipo": "revelacion_resultado", "tiempo": t_met + 0.90},
        {"tipo": "error_fatal", "tiempo": t_par},
    ]
    sfx_path = WORK_DIR / "sfx.wav"
    efectos_sfx.generar_pista_sfx(eventos_sfx, total_seg, sfx_path)

    # Cama musical
    mus_path = WORK_DIR / "musica.wav"
    bucle = musica.componer(segundos=musica.SEGUNDOS_POR_DEFECTO, estilo="tenso")
    reps = int(np.ceil(total_seg * musica.FRECUENCIA / len(bucle))) + 1
    mus_full = np.tile(bucle, reps)[: int(round(total_seg * musica.FRECUENCIA))]
    escribir_wav_mono(mus_path, mus_full, musica.FRECUENCIA)

    timeline = {
        **tiempos,
        "total": total_seg,
        "texto_completo": " ".join(t for _, t in LOCUCIONES),
    }
    (WORK_DIR / "timeline.json").write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")
    return timeline


def generar_capas() -> None:
    LAYERS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Fondo cuadriculado blueprint
    bg = Image.new("RGBA", (1200, 2100), (11, 15, 23, 255))
    d = ImageDraw.Draw(bg)
    for x in range(0, 1200, 60):
        d.line([(x, 0), (x, 2100)], fill=(24, 38, 56, 150), width=1)
    for y in range(0, 2100, 60):
        d.line([(0, y), (1200, y)], fill=(24, 38, 56, 150), width=1)
    bg.save(LAYERS_DIR / "fondo_grid.png")

    # 2. Titulo Header (Capa 1)
    hdr = Image.new("RGBA", (1600, 420), (0, 0, 0, 0))
    dh = ImageDraw.Draw(hdr)
    dh.text((70, 24), "@TUPROFEINDUSTRIAL", font=fnt("Montserrat-SemiBold.ttf", 34), fill=(155, 178, 205, 255))
    dh.text((70, 82), "LOS BRONCES:", font=fnt("Montserrat-Black.ttf", 86), fill=(255, 255, 255, 255))
    dh.text((70, 182), "3 ESCENAS DE LA FALLA", font=fnt("Montserrat-Black.ttf", 86), fill=(255, 255, 255, 255))
    dh.line([(70, 294), (1530, 294)], fill=(245, 158, 11, 255), width=5)
    dh.text((70, 314), "CÓMO COLAPSÓ EL SISTEMA HIDRÁULICO · ANÁLISIS OFICIAL", font=fnt("Montserrat-SemiBold.ttf", 34), fill=(226, 232, 240, 255))
    hdr.save(LAYERS_DIR / "titulo_header.png")

    # 3. Chip DATO (Capa 3)
    chip = Image.new("RGBA", (340, 120), (0, 0, 0, 0))
    dc = ImageDraw.Draw(chip)
    dc.rounded_rectangle([10, 10, 330, 110], radius=24, fill=(245, 158, 11, 255))
    dc.text((92, 32), "DATO", font=fnt("Montserrat-Black.ttf", 48), fill=(15, 23, 42, 255))
    chip.save(LAYERS_DIR / "chip_dato.png")

    # 4. Tarjetas base con ilustraciones limpias (Capa 2)
    def hacer_tarjeta(titulo: str, sub: str, img_path: Path, out_name: str, badge: str) -> None:
        w, h = 1560, 710
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.rounded_rectangle([4, 4, w - 4, h - 4], radius=28, fill=(15, 23, 36, 240), outline=(51, 78, 104, 255), width=4)
        # Badge escena
        dr.rounded_rectangle([28, 22, 240, 72], radius=12, fill=(245, 158, 11, 255))
        dr.text((46, 30), badge, font=fnt("Montserrat-Black.ttf", 28), fill=(15, 23, 42, 255))
        dr.text((260, 28), titulo, font=fnt("Montserrat-ExtraBold.ttf", 34), fill=(255, 255, 255, 255))
        # Ilustracion
        art = Image.open(img_path).convert("RGBA").resize((980, 550), Image.Resampling.LANCZOS)
        im.paste(art, (28, 96))
        dr.rounded_rectangle([28, 96, 1008, 646], radius=16, outline=(56, 189, 248, 140), width=3)
        dr.text((1038, 600), sub, font=fnt("Montserrat-SemiBold.ttf", 24), fill=(148, 163, 184, 255))
        im.save(LAYERS_DIR / out_name)

    hacer_tarjeta("EL DESHIELO Y LA SOBRECARGA", "Diseño nominal: 1.500 m³/h", ILUS / "escena1_planta.jpg", "tarjeta_1.png", "ESCENA 1")
    hacer_tarjeta("EL COLAPSO DEL pH (39,8× MÁS ÁCIDO)", "Clarificador superado · pH 3,6", ILUS / "escena2_clarificador.jpg", "tarjeta_2.png", "ESCENA 2")
    hacer_tarjeta("IMPACTO Y CLAUSURA LEGAL", "Río Mapocho vs Río Maipo", ILUS / "escena3_rios.jpg", "tarjeta_3.png", "ESCENA 3")

    # 5. Overlays Capa 3
    # Warn amarillo
    wrn = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    dw = ImageDraw.Draw(wrn)
    dw.polygon([(90, 14), (168, 158), (12, 158)], fill=(245, 158, 11, 255), outline=(255, 255, 255, 220))
    dw.text((78, 56), "!", font=fnt("Montserrat-Black.ttf", 84), fill=(15, 23, 42, 255))
    wrn.save(LAYERS_DIR / "e1_warn.png")

    # Deficit rojo
    dfd = Image.new("RGBA", (760, 220), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dfd)
    dd.rounded_rectangle([6, 6, 754, 214], radius=22, fill=(69, 10, 10, 240), outline=(239, 68, 68, 255), width=5)
    dd.text((34, 26), "ΔQ = 2.800 − 1.500", font=fnt("Montserrat-ExtraBold.ttf", 40), fill=(254, 202, 202, 255))
    dd.text((34, 84), "+1.300 m³/h ≈ 361 L/s", font=fnt("Montserrat-Black.ttf", 48), fill=(255, 255, 255, 255))
    dd.text((34, 150), "DÉFICIT OPERACIONAL", font=fnt("Montserrat-Black.ttf", 30), fill=(248, 113, 113, 255))
    dfd.save(LAYERS_DIR / "e1_deficit.png")

    # Badge +86,7%
    b86 = Image.new("RGBA", (600, 140), (0, 0, 0, 0))
    db86 = ImageDraw.Draw(b86)
    db86.rounded_rectangle([4, 4, 596, 136], radius=18, fill=(23, 37, 54, 235), outline=(245, 158, 11, 255), width=4)
    db86.text((32, 40), "+86,7% sobre diseño", font=fnt("Montserrat-Black.ttf", 42), fill=(251, 191, 36, 255))
    b86.save(LAYERS_DIR / "e1_badge_86.png")

    # Ecuacion pH
    eq = Image.new("RGBA", (740, 220), (0, 0, 0, 0))
    deq = ImageDraw.Draw(eq)
    deq.rounded_rectangle([6, 6, 734, 214], radius=22, fill=(17, 24, 39, 240), outline=(245, 158, 11, 255), width=5)
    deq.text((34, 30), "10^(5,2 − 3,6) = 10^1,6", font=fnt("Montserrat-Black.ttf", 46), fill=(255, 255, 255, 255))
    deq.text((34, 114), "≈ 39,8× [H⁺]  (pH 3,6)", font=fnt("Montserrat-Black.ttf", 44), fill=(251, 191, 36, 255))
    eq.save(LAYERS_DIR / "e2_ecuacion.png")

    # Badges Fe, Cu, As
    for nombre_b, txt_b, col_b in [
        ("e2_fe.png", "Fe: 215×", (248, 113, 113, 255)),
        ("e2_cu.png", "Cu: 32×", (251, 191, 36, 255)),
        ("e2_as.png", "As: 16×", (56, 189, 248, 255)),
    ]:
        bm = Image.new("RGBA", (400, 120), (0, 0, 0, 0))
        dbm = ImageDraw.Draw(bm)
        dbm.rounded_rectangle([4, 4, 396, 116], radius=18, fill=(15, 23, 42, 240), outline=col_b, width=4)
        dbm.text((48, 30), txt_b, font=fnt("Montserrat-Black.ttf", 46), fill=col_b)
        bm.save(LAYERS_DIR / nombre_b)

    # X roja Mapocho
    xm = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    dxm = ImageDraw.Draw(xm)
    dxm.ellipse([12, 12, 168, 168], fill=(127, 29, 29, 220), outline=(239, 68, 68, 255), width=8)
    dxm.line([(50, 50), (130, 130)], fill=(255, 255, 255, 255), width=14)
    dxm.line([(130, 50), (50, 130)], fill=(255, 255, 255, 255), width=14)
    xm.save(LAYERS_DIR / "e3_x_mapocho.png")

    # Paralizacion total
    par = Image.new("RGBA", (760, 260), (0, 0, 0, 0))
    dpar = ImageDraw.Draw(par)
    dpar.rounded_rectangle([6, 6, 754, 254], radius=22, fill=(30, 27, 20, 245), outline=(245, 158, 11, 255), width=5)
    dpar.text((34, 26), "PARALIZACIÓN TOTAL", font=fnt("Montserrat-Black.ttf", 46), fill=(251, 191, 36, 255))
    dpar.text((34, 92), "HASTA 15-ENE-2027", font=fnt("Montserrat-Black.ttf", 46), fill=(255, 255, 255, 255))
    dpar.text((34, 174), "Causa S-87-2026 · 2° Tribunal Ambiental", font=fnt("Montserrat-SemiBold.ttf", 30), fill=(203, 213, 225, 255))
    par.save(LAYERS_DIR / "e3_paralizacion.png")

    # Footer fuente + linea base
    ftr = Image.new("RGBA", (1600, 260), (0, 0, 0, 0))
    df = ImageDraw.Draw(ftr)
    df.rounded_rectangle([10, 10, 1590, 250], radius=20, fill=(15, 23, 36, 230), outline=(71, 85, 105, 200), width=3)
    df.text((40, 42), "FUENTE: MinMinería, 2° Tribunal Ambiental (S-87-2026), SMA, U. de Chile", font=fnt("Montserrat-SemiBold.ttf", 30), fill=(226, 232, 240, 255))
    df.text((40, 102), "LÍNEA BASE: Diseño 1.500 m³/h vs Operada 2.200 m³/h · Agua neutralizada pH 5,2", font=fnt("Montserrat-SemiBold.ttf", 30), fill=(251, 191, 36, 255))
    df.text((40, 166), "3 ESCENAS DE LA FALLA EN LOS BRONCES · @TUPROFEINDUSTRIAL", font=fnt("Montserrat-Black.ttf", 30), fill=(148, 163, 184, 255))
    ftr.save(LAYERS_DIR / "footer_fuente.png")

    # 6. Capa 4: Flujos repetibles para UV scroll
    fl1 = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    df1 = ImageDraw.Draw(fl1)
    for x in range(24, 512, 128):
        df1.polygon([(x, 96), (x + 56, 128), (x, 160), (x + 18, 128)], fill=(56, 189, 248, 220))
    fl1.save(LAYERS_DIR / "e1_flujo_particulas.png")

    dr2 = Image.new("RGBA", (256, 512), (0, 0, 0, 0))
    ddr2 = ImageDraw.Draw(dr2)
    for y in range(20, 512, 96):
        ddr2.ellipse([96, y, 160, y + 54], fill=(217, 119, 6, 210), outline=(251, 191, 36, 220), width=3)
    dr2.save(LAYERS_DIR / "e2_derrame_uv.png")


def mezclar_audio(total_seg: float) -> Path:
    voz = WORK_DIR / "voz_completa.wav"
    mus = WORK_DIR / "musica.wav"
    sfx = WORK_DIR / "sfx.wav"
    out_wav = WORK_DIR / "audio_final.wav"

    # Ducking -20 dB en musica mientras suena voz + mezcla SFX + -14 LUFS
    filtro = (
        "[1:a]volume=0.14,aresample=48000[m];"
        "[0:a]aresample=48000,asplit=2[v1][v2];"
        "[m][v1]sidechaincompress=threshold=0.015:ratio=10:attack=40:release=350:level_sc=1[m_duck];"
        "[2:a]aresample=48000,volume=0.65[sx];"
        "[v2][m_duck][sx]amix=inputs=3:duration=first:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(voz),
        "-i", str(mus),
        "-i", str(sfx),
        "-filter_complex", filtro,
        "-map", "[aout]",
        "-t", f"{total_seg:.3f}",
        str(out_wav),
    ]
    subprocess.run(cmd, check=True)
    return out_wav


def main() -> None:
    entorno.preparar()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    timeline = preparar_audio()
    generar_capas()

    print("🎬 Renderizando escena 2.5D en Blender…")
    subprocess.run(
        ["blender", "--background", "--python-exit-code", "1", "--python", str(BLENDER_SCRIPT), "--", str(WORK_DIR)],
        check=True,
    )

    audio_final = mezclar_audio(float(timeline["total"]))
    video_silencioso = WORK_DIR / "blender_silencioso.mp4"
    frames_pat = WORK_DIR / "frames" / "frame_%04d.jpg"
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-framerate", "30",
            "-i", str(frames_pat),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            str(video_silencioso),
        ],
        check=True,
    )
    video_con_audio = WORK_DIR / "blender_con_audio.mp4"

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(video_silencioso),
            "-i", str(audio_final),
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(video_con_audio),
        ],
        check=True,
    )

    print("💬 Agregando subtitulos Whisper (consola_noche)…")
    subtitulado = render.subtitular_video(
        video_con_audio,
        texto=str(timeline["texto_completo"]),
        modelo="base",
        carpeta_salida=OUT_DIR,
        tema="consola_noche",
    )

    destino = OUT_DIR / "los-bronces-3-escenas-blender.mp4"
    if subtitulado != destino:
        destino.write_bytes(subtitulado.read_bytes())

    # Hoja de contactos 3x3
    hoja = OUT_DIR / "hoja-contactos.jpg"
    dur = float(timeline["total"])
    paso = max(1.0, dur / 9.0)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(destino),
            "-vf", f"fps=1/{paso:.2f},scale=360:-1,tile=3x3",
            "-frames:v", "1",
            str(hoja),
        ],
        check=True,
    )
    print(f"✅ Video Blender listo: {destino}")
    print(f"🖼️ Hoja de contactos: {hoja}")


if __name__ == "__main__":
    main()
