"""Orquestador 'Version Definitiva' para Los Bronces: Impacto Ambiental.

Cumple cada ajuste pedido:
- Gancho: 'Los Bronces: impacto ambiental'
- Sin la palabra 'escena' en voz ni en pantalla
- Fondo negro puro (#07080B), sin cuadricula y sin bordes en las ilustraciones (viñeta suave al negro)
- Formulas LaTeX reales via pdflatex + pdftoppm en alta nitidez
- Chips grandes explicativos sincronizados exactamente con la locucion
- Flujo liquido / derrame UV realista + medidores animados
- Voz Charon, SFX, musica con ducking -20 dB + -14 LUFS, subtitulos Whisper (consola_noche, y=0.74)
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from tpi_videos import efectos_sfx, entorno, musica, render, voz_gemini  # noqa: E402

WORK_DIR = RAIZ / "salida" / "_cache" / "los_bronces_blender"
LAYERS_DIR = WORK_DIR / "capas_final"
OUT_DIR = RAIZ / "salida" / "los-bronces-impacto-ambiental"
FUENTES = RAIZ / "src" / "tpi_videos" / "assets" / "fuentes"
ILUS = RAIZ / "assets" / "ilustraciones" / "los_bronces"
BLENDER_SCRIPT = RAIZ / "scripts" / "blender_los_bronces_final.py"

LOCUCIONES = [
    (
        "gancho",
        "Así colapsó el sistema hidráulico de minera Los Bronces y este fue su impacto ambiental, explicado con los números oficiales.",
    ),
    (
        "bloque1",
        "Primero, la sobrecarga. La planta de neutralización se diseñó para 1.500 metros cúbicos por hora, "
        "pero con los deshielos extremos el flujo total llegó a 2.800. Eso supera en 86,7 por ciento el diseño "
        "nominal y genera un déficit de 1.300 metros cúbicos por hora, unos 361 litros por segundo.",
    ),
    (
        "bloque2",
        "Luego, la química. Con el clarificador superado por la sobrecarga, la descarga sin tratar cayó de "
        "pH 5,2 a 3,6. En escala logarítmica, diez elevado a 1,6 equivale a 39,8 veces más concentración de iones "
        "hidrógeno. Frente al agua neutralizada de la propia mina, eso significó 215 veces más hierro, 32 veces "
        "más cobre y 16 veces más arsénico.",
    ),
    (
        "bloque3",
        "Finalmente, la consecuencia. La descarga de metales pesados en El Arrayán obligó a cerrar captaciones "
        "preventivas en el Mapocho mientras el Maipo sostuvo el agua potable. Hoy la causa S-87-2026 del Segundo "
        "Tribunal Ambiental mantiene paralizada la extracción y metalurgia hasta el 15 de enero de 2027, dejando "
        "solo las labores de control y seguridad.",
    ),
]


def fnt(nombre: str, tam: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FUENTES / nombre), tam)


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
        wav_path = WORK_DIR / f"voz_final_{clave}.wav"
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

    partes.append(np.zeros(int(round(1.5 * sr_base)), dtype=np.float32))
    total_seg = round(cursor + 1.5, 3)

    voz_full = np.concatenate(partes)
    voz_path = WORK_DIR / "voz_final_completa.wav"
    escribir_wav_mono(voz_path, voz_full, sr_base)

    t10, t11 = tiempos["bloque1"]
    t20, t21 = tiempos["bloque2"]
    t30, t31 = tiempos["bloque3"]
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
    ]
    sfx_path = WORK_DIR / "sfx_final.wav"
    efectos_sfx.generar_pista_sfx(eventos_sfx, total_seg, sfx_path)

    mus_path = WORK_DIR / "musica_final.wav"
    bucle = musica.componer(segundos=musica.SEGUNDOS_POR_DEFECTO, estilo="tenso")
    reps = int(np.ceil(total_seg * musica.FRECUENCIA / len(bucle))) + 1
    mus_full = np.tile(bucle, reps)[: int(round(total_seg * musica.FRECUENCIA))]
    escribir_wav_mono(mus_path, mus_full, musica.FRECUENCIA)

    # Mezcla con ducking -20 dB + -14 LUFS
    audio_mix = WORK_DIR / "audio_final_def.wav"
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
            "-i", str(voz_path), "-i", str(mus_path), "-i", str(sfx_path),
            "-filter_complex", filtro, "-map", "[aout]", "-t", f"{total_seg:.3f}",
            str(audio_mix),
        ],
        check=True,
    )

    timeline = {
        **tiempos,
        "total": total_seg,
        "texto_completo": " ".join(t for _, t in LOCUCIONES),
    }
    (WORK_DIR / "timeline_final.json").write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")
    return timeline


def render_latex_img(tex_expr: str) -> Image.Image:
    """Renderiza una formula LaTeX blanca sobre fondo transparente via Manim MathTex."""
    from manim import MathTex, WHITE
    from manim.camera.camera import Camera

    mob = MathTex(tex_expr, color=WHITE)
    mob.scale_to_fit_width(11.5)
    cam = Camera(pixel_width=1300, pixel_height=220, frame_width=12.5, frame_height=2.1, background_opacity=0.0)
    cam.capture_mobject(mob)
    return cam.get_image().convert("RGBA")


def preparar_arte_negro(img_path: Path, out_name: str) -> None:
    """Ilustracion sin bordes ni recuadro, fundida suavemente al negro puro (#07080B)."""
    art = Image.open(img_path).convert("RGBA").resize((1344, 756), Image.Resampling.LANCZOS)
    w, h = art.size
    # Mascara radial suave en los bordes para fundir al fondo negro sin corte rectangular
    mask = Image.new("L", (w, h), 0)
    dm = ImageDraw.Draw(mask)
    dm.rounded_rectangle([32, 24, w - 32, h - 24], radius=70, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=28))
    art.putalpha(mask)
    art.save(LAYERS_DIR / out_name)


def generar_capas_final() -> None:
    LAYERS_DIR.mkdir(parents=True, exist_ok=True)

    # Cabecera limpia sobre fondo negro
    hdr = Image.new("RGBA", (1400, 240), (0, 0, 0, 0))
    dh = ImageDraw.Draw(hdr)
    dh.text((40, 20), "@TUPROFEINDUSTRIAL", font=fnt("Montserrat-SemiBold.ttf", 32), fill=(155, 178, 205, 255))
    dh.rounded_rectangle([1140, 12, 1360, 82], radius=20, fill=(245, 158, 11, 255))
    dh.text((1190, 26), "DATO", font=fnt("Montserrat-Black.ttf", 34), fill=(15, 23, 42, 255))
    dh.text((40, 84), "LOS BRONCES: IMPACTO AMBIENTAL", font=fnt("Montserrat-Black.ttf", 56), fill=(255, 255, 255, 255))
    dh.line([(40, 166), (1360, 166)], fill=(245, 158, 11, 220), width=4)
    hdr.save(LAYERS_DIR / "cabecera_fija.png")

    # Pie fuente + linea base
    pie = Image.new("RGBA", (1400, 130), (0, 0, 0, 0))
    dp = ImageDraw.Draw(pie)
    dp.text((40, 14), "FUENTE: MinMinería · 2.º Tribunal Ambiental (S-87-2026) · SMA · U. de Chile", font=fnt("Montserrat-SemiBold.ttf", 26), fill=(148, 163, 184, 240))
    dp.text((40, 56), "LÍNEA BASE: diseño 1.500 m³/h vs operada 2.200 m³/h · agua neutralizada pH 5,2", font=fnt("Montserrat-SemiBold.ttf", 26), fill=(251, 191, 36, 235))
    pie.save(LAYERS_DIR / "pie_fuente.png")

    # Gancho: "LOS BRONCES: IMPACTO AMBIENTAL"
    gt = Image.new("RGBA", (1400, 540), (0, 0, 0, 0))
    dgt = ImageDraw.Draw(gt)
    dgt.text((80, 30), "LOS BRONCES:", font=fnt("Montserrat-Black.ttf", 116), fill=(255, 255, 255, 255))
    dgt.text((80, 175), "IMPACTO AMBIENTAL", font=fnt("Montserrat-Black.ttf", 104), fill=(245, 158, 11, 255))
    dgt.text((80, 340), "EL COLAPSO HIDRÁULICO CON CIFRAS OFICIALES", font=fnt("Montserrat-SemiBold.ttf", 40), fill=(203, 213, 225, 255))
    gt.save(LAYERS_DIR / "gancho_titulo.png")

    ga = Image.new("RGBA", (1260, 140), (0, 0, 0, 0))
    dga = ImageDraw.Draw(ga)
    dga.rounded_rectangle([6, 6, 1254, 134], radius=24, fill=(69, 10, 10, 235), outline=(239, 68, 68, 255), width=5)
    dga.text((130, 42), "PARALIZACIÓN TOTAL · CAUSA S-87-2026", font=fnt("Montserrat-Black.ttf", 44), fill=(254, 202, 202, 255))
    ga.save(LAYERS_DIR / "gancho_alerta.png")

    # Cabeceras de bloque SIN la palabra "ESCENA"
    def hacer_cabecera_bloque(chip_txt: str, titulo: str, sub: str, out_name: str) -> None:
        im = Image.new("RGBA", (1400, 220), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.rounded_rectangle([6, 6, 1394, 214], radius=24, fill=(14, 17, 23, 240), outline=(51, 65, 85, 220), width=3)
        dr.rounded_rectangle([32, 26, 270, 82], radius=14, fill=(245, 158, 11, 255))
        dr.text((52, 34), chip_txt, font=fnt("Montserrat-Black.ttf", 30), fill=(15, 23, 42, 255))
        dr.text((295, 32), titulo, font=fnt("Montserrat-Black.ttf", 42), fill=(255, 255, 255, 255))
        dr.text((32, 118), sub, font=fnt("Montserrat-SemiBold.ttf", 34), fill=(203, 213, 225, 255))
        im.save(LAYERS_DIR / out_name)

    hacer_cabecera_bloque("1 · CAUDAL", "EL DESHIELO Y LA SOBRECARGA", "Diseño: 1.500 m³/h  ·  Deshielo real: 2.800 m³/h", "b1_card.png")
    hacer_cabecera_bloque("3 · CIERRE", "IMPACTO Y CLAUSURA LEGAL", "Descarga de metales pesados en cauce El Arrayán", "b3_card.png")

    preparar_arte_negro(ILUS / "escena1_planta.jpg", "b1_art.png")
    preparar_arte_negro(ILUS / "escena2_clarificador.jpg", "b2_art.png")
    preparar_arte_negro(ILUS / "escena3_rios.jpg", "b3_art.png")

    # Bloque 2: Formula LaTeX real con pdflatex!
    eq_box = Image.new("RGBA", (1400, 250), (0, 0, 0, 0))
    deq = ImageDraw.Draw(eq_box)
    deq.rounded_rectangle([6, 6, 1394, 244], radius=24, fill=(14, 17, 23, 245), outline=(245, 158, 11, 255), width=4)
    deq.rounded_rectangle([32, 24, 340, 74], radius=12, fill=(245, 158, 11, 255))
    deq.text((52, 31), "2 · QUÍMICA pH", font=fnt("Montserrat-Black.ttf", 28), fill=(15, 23, 42, 255))
    deq.text((365, 30), "pH 5,2 → pH 3,6 (escala logarítmica)", font=fnt("Montserrat-SemiBold.ttf", 32), fill=(251, 191, 36, 255))
    tex_img = render_latex_img(r"10^{5{,}2 - 3{,}6} = 10^{1{,}6} \approx 39{,}8\times\ [\text{H}^+]")
    tex_img.thumbnail((1300, 125), Image.Resampling.LANCZOS)
    eq_box.paste(tex_img, ((1400 - tex_img.width) // 2, 100), tex_img)
    eq_box.save(LAYERS_DIR / "b2_ecuacion_latex.png")

    # Medidor semaforo 3 colores: Verde (normal) -> Amarillo (100% diseno) -> Rojo (sobrecarga +86,7%)
    mb = Image.new("RGBA", (1400, 160), (0, 0, 0, 0))
    dmb = ImageDraw.Draw(mb)
    dmb.rounded_rectangle([6, 6, 1394, 154], radius=18, fill=(14, 17, 23, 245), outline=(71, 85, 105, 220), width=3)
    dmb.text((30, 14), "CARGA DE PLANTA:", font=fnt("Montserrat-Black.ttf", 28), fill=(226, 232, 240, 255))
    dmb.text((350, 14), "100% DISEÑO", font=fnt("Montserrat-Black.ttf", 28), fill=(16, 185, 129, 255))
    dmb.text((585, 14), "→", font=fnt("Montserrat-Black.ttf", 28), fill=(255, 255, 255, 255))
    dmb.text((635, 14), "147% REAL (+86,7% SOBRECARGA)", font=fnt("Montserrat-Black.ttf", 28), fill=(239, 68, 68, 255))
    dmb.rounded_rectangle([30, 62, 1360, 112], radius=12, fill=(24, 32, 46, 255), outline=(100, 116, 139, 255), width=2)
    # Etiquetas de escala abajo
    dmb.text((30, 120), "0%", font=fnt("Montserrat-SemiBold.ttf", 22), fill=(148, 163, 184, 255))
    dmb.text((645, 120), "100% LÍMITE (1.500 m³/h)", font=fnt("Montserrat-Black.ttf", 22), fill=(251, 191, 36, 255))
    dmb.text((1175, 120), "2.800 m³/h", font=fnt("Montserrat-Black.ttf", 22), fill=(248, 113, 113, 255))
    mb.save(LAYERS_DIR / "b1_medidor_base.png")

    # Barra semaforo completa (1324 x 44) sin estirar: Verde (0..500) -> Amarillo (500..760) -> Rojo (760..1324)
    mf = Image.new("RGBA", (1324, 44), (0, 0, 0, 0))
    dmf = ImageDraw.Draw(mf)
    for x in range(1324):
        if x < 480:
            col_px = (16, 185, 129, 255)  # Verde semaforo
        elif x < 740:
            t = (x - 480) / 260.0
            r = int(16 + (245 - 16) * t)
            g = int(185 + (158 - 185) * t)
            b = int(129 + (11 - 129) * t)
            col_px = (r, g, b, 255)
        elif x < 900:
            t = (x - 740) / 160.0
            r = int(245 + (239 - 245) * t)
            g = int(158 + (68 - 158) * t)
            b = int(11 + (68 - 11) * t)
            col_px = (r, g, b, 255)
        else:
            col_px = (239, 68, 68, 255)  # Rojo sobrecarga
        dmf.line([(x, 0), (x, 43)], fill=col_px)
    # Marca blanca vertical de 100% diseno en x=740
    dmf.rectangle([736, 0, 744, 43], fill=(255, 255, 255, 240))
    mf.save(LAYERS_DIR / "b1_medidor_fill.png")

    # Tapa oscura para revelar la barra semaforo de izquierda a derecha sin deformarla
    mc = Image.new("RGBA", (1324, 44), (24, 32, 46, 255))
    mc.save(LAYERS_DIR / "b1_medidor_cover.png")

    wrn = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    dw = ImageDraw.Draw(wrn)
    dw.polygon([(90, 14), (168, 158), (12, 158)], fill=(245, 158, 11, 255), outline=(255, 255, 255, 230))
    dw.text((78, 56), "!", font=fnt("Montserrat-Black.ttf", 84), fill=(15, 23, 42, 255))
    wrn.save(LAYERS_DIR / "b1_warn.png")

    dfd = Image.new("RGBA", (1340, 200), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dfd)
    dd.rounded_rectangle([6, 6, 1334, 194], radius=24, fill=(69, 10, 10, 245), outline=(239, 68, 68, 255), width=5)
    dd.text((48, 24), "DÉFICIT OPERACIONAL: ΔQ = 2.800 − 1.500", font=fnt("Montserrat-ExtraBold.ttf", 38), fill=(254, 202, 202, 255))
    dd.text((48, 92), "+1.300 m³/h ≈ 361 L/s sin neutralizar", font=fnt("Montserrat-Black.ttf", 54), fill=(255, 255, 255, 255))
    dfd.save(LAYERS_DIR / "b1_deficit.png")

    mph = Image.new("RGBA", (1400, 130), (0, 0, 0, 0))
    dmph = ImageDraw.Draw(mph)
    dmph.rounded_rectangle([6, 6, 1394, 124], radius=18, fill=(14, 17, 23, 240), outline=(245, 158, 11, 210), width=3)
    dmph.text((34, 22), "ACIDEZ:", font=fnt("Montserrat-Black.ttf", 32), fill=(203, 213, 225, 255))
    dmph.text((220, 20), "pH 5,2 (Tratada interna)", font=fnt("Montserrat-Black.ttf", 34), fill=(56, 189, 248, 255))
    dmph.text((680, 20), "→", font=fnt("Montserrat-Black.ttf", 38), fill=(255, 255, 255, 255))
    dmph.text((740, 20), "pH 3,6 (Derrame ácido)", font=fnt("Montserrat-Black.ttf", 34), fill=(239, 68, 68, 255))
    dmph.text((34, 74), "Comparación contra la solución tratada de la propia mina", font=fnt("Montserrat-SemiBold.ttf", 26), fill=(148, 163, 184, 255))
    mph.save(LAYERS_DIR / "b2_medidor_ph.png")

    # Chips grandes explicativos de metales
    for nb, titulo_m, val_m, cb in [
        ("b2_fe.png", "HIERRO", "Fe: 215×", (248, 113, 113, 255)),
        ("b2_cu.png", "COBRE", "Cu: 32×", (251, 191, 36, 255)),
        ("b2_as.png", "ARSÉNICO", "As: 16×", (56, 189, 248, 255)),
    ]:
        bm = Image.new("RGBA", (440, 160), (0, 0, 0, 0))
        dbm = ImageDraw.Draw(bm)
        dbm.rounded_rectangle([6, 6, 434, 154], radius=22, fill=(14, 17, 23, 245), outline=cb, width=5)
        dbm.text((40, 20), titulo_m, font=fnt("Montserrat-SemiBold.ttf", 26), fill=(203, 213, 225, 255))
        dbm.text((40, 62), val_m, font=fnt("Montserrat-Black.ttf", 56), fill=cb)
        bm.save(LAYERS_DIR / nb)

    xm = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    dxm = ImageDraw.Draw(xm)
    dxm.ellipse([12, 12, 168, 168], fill=(127, 29, 29, 220), outline=(239, 68, 68, 255), width=8)
    dxm.line([(50, 50), (130, 130)], fill=(255, 255, 255, 255), width=14)
    dxm.line([(130, 50), (50, 130)], fill=(255, 255, 255, 255), width=14)
    xm.save(LAYERS_DIR / "b3_x_mapocho.png")

    par = Image.new("RGBA", (1360, 300), (0, 0, 0, 0))
    dpar = ImageDraw.Draw(par)
    dpar.rounded_rectangle([6, 6, 1354, 294], radius=24, fill=(30, 24, 16, 245), outline=(245, 158, 11, 255), width=5)
    dpar.text((44, 28), "PARALIZACIÓN TOTAL HASTA 15-ENE-2027", font=fnt("Montserrat-Black.ttf", 48), fill=(251, 191, 36, 255))
    dpar.text((44, 110), "Causa S-87-2026 · 2.º Tribunal Ambiental", font=fnt("Montserrat-ExtraBold.ttf", 38), fill=(255, 255, 255, 255))
    dpar.text((44, 186), "Mapocho cerrado preventivamente · Maipo sostiene agua potable", font=fnt("Montserrat-SemiBold.ttf", 32), fill=(203, 213, 225, 255))
    par.save(LAYERS_DIR / "b3_paralizacion.png")

    # Texturas liquidas UV
    fa = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    dfa = ImageDraw.Draw(fa)
    for x in range(16, 512, 96):
        dfa.rounded_rectangle([x, 86, x + 64, 112], radius=14, fill=(56, 189, 248, 210))
        dfa.rounded_rectangle([x + 28, 128, x + 84, 152], radius=12, fill=(224, 242, 254, 220))
        dfa.ellipse([x + 10, 160, x + 30, 178], fill=(125, 211, 252, 200))
    fa.filter(ImageFilter.GaussianBlur(radius=3.0)).save(LAYERS_DIR / "flujo_agua_uv.png")

    da = Image.new("RGBA", (256, 512), (0, 0, 0, 0))
    dda = ImageDraw.Draw(da)
    for y in range(12, 512, 72):
        dda.rounded_rectangle([92, y, 164, y + 58], radius=24, fill=(217, 119, 6, 215))
        dda.rounded_rectangle([106, y + 10, 146, y + 48], radius=16, fill=(251, 191, 36, 190))
        dda.ellipse([76, y + 36, 98, y + 58], fill=(245, 158, 11, 210))
        dda.ellipse([158, y + 18, 182, y + 42], fill=(239, 68, 68, 185))
    da.filter(ImageFilter.GaussianBlur(radius=3.5)).save(LAYERS_DIR / "derrame_acido_uv.png")

    pr = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    dpr = ImageDraw.Draw(pr)
    for x in range(16, 512, 88):
        dpr.ellipse([x, 56, x + 52, 96], fill=(217, 119, 6, 190))
        dpr.ellipse([x + 24, 156, x + 76, 192], fill=(56, 189, 248, 200))
    pr.filter(ImageFilter.GaussianBlur(radius=4.0)).save(LAYERS_DIR / "pluma_rios_uv.png")


def main() -> None:
    entorno.preparar()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    timeline = preparar_audio()
    generar_capas_final()

    print("🎬 Renderizando Version Definitiva en Blender…")
    subprocess.run(
        ["blender", "--background", "--python-exit-code", "1", "--python", str(BLENDER_SCRIPT), "--", str(WORK_DIR)],
        check=True,
    )

    frames_pat = WORK_DIR / "frames_final" / "frame_%04d.jpg"
    audio_final = WORK_DIR / "audio_final_def.wav"
    video_con_audio = WORK_DIR / "final_con_audio.mp4"

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-framerate", "30",
            "-i", str(frames_pat),
            "-i", str(audio_final),
            "-c:v", "libx264", "-b:v", "4500k", "-maxrate", "6000k", "-bufsize", "9000k",
            "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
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

    destino = OUT_DIR / "los-bronces-impacto-ambiental.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(subtitulado),
            "-c:v", "libx264", "-b:v", "4500k", "-maxrate", "6000k", "-bufsize", "9000k",
            "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "copy",
            str(destino),
        ],
        check=True,
    )

    hoja = OUT_DIR / "hoja-contactos.jpg"
    paso = max(1.0, float(timeline["total"]) / 9.0)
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
    print(f"✅ Video Final listo: {destino}")
    print(f"🖼️ Hoja de contactos: {hoja}")


if __name__ == "__main__":
    main()
