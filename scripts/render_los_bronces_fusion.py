"""Orquestador 'Fusion A + B' para Los Bronces:
- Estructura escena-por-escena de Opcion A
- Camara 2.5D + medidores animados + badges escalonados de Opcion B
- Flujo liquido / derrame realista UV + particulas
- Reutiliza la voz Charon y mezcla -20 dB / -14 LUFS ya cacheadas
- Quema subtitulos Whisper (consola_noche, y=0.74) y genera hoja-contactos.jpg
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from tpi_videos import entorno, render  # noqa: E402

WORK_DIR = RAIZ / "salida" / "_cache" / "los_bronces_blender"
LAYERS_DIR = WORK_DIR / "capas_fusion"
OUT_DIR = RAIZ / "salida" / "los-bronces-fusion-ab"
FUENTES = RAIZ / "src" / "tpi_videos" / "assets" / "fuentes"
ILUS = RAIZ / "assets" / "ilustraciones" / "los_bronces"
BLENDER_SCRIPT = RAIZ / "scripts" / "blender_fusion_los_bronces.py"


def fnt(nombre: str, tam: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FUENTES / nombre), tam)


def generar_capas_fusion() -> None:
    LAYERS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Fondo cuadriculado blueprint
    bg = Image.new("RGBA", (1200, 2100), (11, 15, 23, 255))
    d = ImageDraw.Draw(bg)
    for x in range(0, 1200, 60):
        d.line([(x, 0), (x, 2100)], fill=(24, 38, 56, 145), width=1)
    for y in range(0, 2100, 60):
        d.line([(0, y), (1200, y)], fill=(24, 38, 56, 145), width=1)
    bg.save(LAYERS_DIR / "fondo_grid.png")

    # 2. Cabecera fija estilo Opcion A
    hdr = Image.new("RGBA", (1400, 260), (0, 0, 0, 0))
    dh = ImageDraw.Draw(hdr)
    dh.text((40, 20), "@TUPROFEINDUSTRIAL", font=fnt("Montserrat-SemiBold.ttf", 32), fill=(155, 178, 205, 255))
    dh.rounded_rectangle([1140, 12, 1360, 82], radius=20, fill=(245, 158, 11, 255))
    dh.text((1190, 26), "DATO", font=fnt("Montserrat-Black.ttf", 34), fill=(15, 23, 42, 255))
    dh.text((40, 84), "LOS BRONCES: 3 ESCENAS DE LA FALLA", font=fnt("Montserrat-Black.ttf", 58), fill=(255, 255, 255, 255))
    dh.line([(40, 168), (1360, 168)], fill=(245, 158, 11, 220), width=4)
    hdr.save(LAYERS_DIR / "cabecera_fija.png")

    # 3. Pie de fuente discreto
    pie = Image.new("RGBA", (1400, 140), (0, 0, 0, 0))
    dp = ImageDraw.Draw(pie)
    dp.text((40, 18), "FUENTE: MinMinería · 2.º Tribunal Ambiental (S-87-2026) · SMA · U. de Chile", font=fnt("Montserrat-SemiBold.ttf", 26), fill=(148, 163, 184, 240))
    dp.text((40, 62), "LÍNEA BASE: diseño 1.500 m³/h vs operada 2.200 m³/h · agua neutralizada pH 5,2", font=fnt("Montserrat-SemiBold.ttf", 26), fill=(251, 191, 36, 235))
    pie.save(LAYERS_DIR / "pie_fuente.png")

    # 4. Gancho
    gt = Image.new("RGBA", (1400, 520), (0, 0, 0, 0))
    dgt = ImageDraw.Draw(gt)
    dgt.text((80, 30), "LOS BRONCES", font=fnt("Montserrat-Black.ttf", 122), fill=(255, 255, 255, 255))
    dgt.text((80, 180), "EN 3 ESCENAS", font=fnt("Montserrat-Black.ttf", 122), fill=(245, 158, 11, 255))
    dgt.text((80, 350), "CÓMO COLAPSÓ EL SISTEMA HIDRÁULICO", font=fnt("Montserrat-SemiBold.ttf", 44), fill=(203, 213, 225, 255))
    gt.save(LAYERS_DIR / "gancho_titulo.png")

    ga = Image.new("RGBA", (1260, 140), (0, 0, 0, 0))
    dga = ImageDraw.Draw(ga)
    dga.rounded_rectangle([6, 6, 1254, 134], radius=24, fill=(69, 10, 10, 235), outline=(239, 68, 68, 255), width=5)
    dga.text((130, 42), "PARALIZACIÓN TOTAL · CAUSA S-87-2026", font=fnt("Montserrat-Black.ttf", 44), fill=(254, 202, 202, 255))
    ga.save(LAYERS_DIR / "gancho_alerta.png")

    # 5. Tarjetas superiores de cada escena + ilustraciones limpias
    def hacer_cabecera_escena(badge: str, titulo: str, sub: str, out_name: str) -> None:
        im = Image.new("RGBA", (1400, 220), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.rounded_rectangle([6, 6, 1394, 214], radius=24, fill=(15, 23, 36, 235), outline=(51, 78, 104, 255), width=4)
        dr.rounded_rectangle([32, 26, 260, 82], radius=14, fill=(245, 158, 11, 255))
        dr.text((54, 34), badge, font=fnt("Montserrat-Black.ttf", 32), fill=(15, 23, 42, 255))
        dr.text((285, 32), titulo, font=fnt("Montserrat-Black.ttf", 42), fill=(255, 255, 255, 255))
        dr.text((32, 118), sub, font=fnt("Montserrat-SemiBold.ttf", 34), fill=(203, 213, 225, 255))
        im.save(LAYERS_DIR / out_name)

    def preparar_arte(img_path: Path, out_name: str) -> None:
        art = Image.open(img_path).convert("RGBA").resize((1344, 756), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (1344, 756), (0, 0, 0, 0))
        canvas.paste(art, (0, 0))
        dr = ImageDraw.Draw(canvas)
        dr.rounded_rectangle([3, 3, 1340, 752], radius=24, outline=(56, 189, 248, 170), width=5)
        canvas.save(LAYERS_DIR / out_name)

    hacer_cabecera_escena("ESCENA 1", "EL DESHIELO Y LA SOBRECARGA", "Diseño: 1.500 m³/h  ·  Deshielo real: 2.800 m³/h", "e1_card.png")
    preparar_arte(ILUS / "escena1_planta.jpg", "e1_art.png")

    hacer_cabecera_escena("ESCENA 3", "IMPACTO Y CLAUSURA LEGAL", "Descarga de metales pesados en cauce El Arrayán", "e3_card.png")
    preparar_arte(ILUS / "escena3_rios.jpg", "e3_art.png")
    preparar_arte(ILUS / "escena2_clarificador.jpg", "e2_art.png")

    # Ecuacion Escena 2
    eq = Image.new("RGBA", (1400, 240), (0, 0, 0, 0))
    deq = ImageDraw.Draw(eq)
    deq.rounded_rectangle([6, 6, 1394, 234], radius=24, fill=(17, 24, 39, 240), outline=(245, 158, 11, 255), width=5)
    deq.text((40, 26), "ESCENA 2 · pH 5,2 → 3,6", font=fnt("Montserrat-Black.ttf", 34), fill=(251, 191, 36, 255))
    deq.text((40, 86), "10^(5,2 − 3,6) = 10^1,6 ≈ 39,8× [H⁺]", font=fnt("Montserrat-Black.ttf", 58), fill=(255, 255, 255, 255))
    eq.save(LAYERS_DIR / "e2_ecuacion.png")

    # 6. Medidores animados
    # Escena 1: barra 100% -> 147% (+86,7%)
    mb = Image.new("RGBA", (1400, 140), (0, 0, 0, 0))
    dmb = ImageDraw.Draw(mb)
    dmb.rounded_rectangle([6, 6, 1394, 134], radius=18, fill=(15, 23, 36, 230), outline=(71, 85, 105, 255), width=3)
    dmb.text((30, 18), "CARGA DE PLANTA: 100% → 147% (+86,7% SOBRE DISEÑO)", font=fnt("Montserrat-Black.ttf", 30), fill=(251, 191, 36, 255))
    dmb.rounded_rectangle([30, 68, 1360, 114], radius=12, fill=(30, 41, 59, 255), outline=(100, 116, 139, 255), width=2)
    mb.save(LAYERS_DIR / "e1_medidor_base.png")

    mf = Image.new("RGBA", (800, 60), (0, 0, 0, 0))
    dmf = ImageDraw.Draw(mf)
    dmf.rounded_rectangle([0, 0, 800, 60], radius=12, fill=(239, 68, 68, 255))
    mf.save(LAYERS_DIR / "e1_medidor_fill.png")

    # Warn & Deficit
    wrn = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    dw = ImageDraw.Draw(wrn)
    dw.polygon([(90, 14), (168, 158), (12, 158)], fill=(245, 158, 11, 255), outline=(255, 255, 255, 230))
    dw.text((78, 56), "!", font=fnt("Montserrat-Black.ttf", 84), fill=(15, 23, 42, 255))
    wrn.save(LAYERS_DIR / "e1_warn.png")

    dfd = Image.new("RGBA", (1300, 190), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dfd)
    dd.rounded_rectangle([6, 6, 1294, 184], radius=22, fill=(69, 10, 10, 240), outline=(239, 68, 68, 255), width=5)
    dd.text((48, 26), "DÉFICIT OPERACIONAL: ΔQ = 2.800 − 1.500", font=fnt("Montserrat-ExtraBold.ttf", 36), fill=(254, 202, 202, 255))
    dd.text((48, 88), "+1.300 m³/h ≈ 361 L/s", font=fnt("Montserrat-Black.ttf", 56), fill=(255, 255, 255, 255))
    dfd.save(LAYERS_DIR / "e1_deficit.png")

    # Escena 2: Medidor de pH 5.2 -> 3.6 + badges Fe, Cu, As
    mph = Image.new("RGBA", (1400, 130), (0, 0, 0, 0))
    dmph = ImageDraw.Draw(mph)
    dmph.rounded_rectangle([6, 6, 1394, 124], radius=18, fill=(15, 23, 36, 235), outline=(245, 158, 11, 210), width=3)
    dmph.text((34, 24), "NIVEL DE ACIDEZ:", font=fnt("Montserrat-Black.ttf", 32), fill=(203, 213, 225, 255))
    dmph.text((380, 22), "pH 5,2 (Tratada)", font=fnt("Montserrat-Black.ttf", 34), fill=(56, 189, 248, 255))
    dmph.text((730, 22), "→", font=fnt("Montserrat-Black.ttf", 38), fill=(255, 255, 255, 255))
    dmph.text((800, 22), "pH 3,6 (Derrame ácido)", font=fnt("Montserrat-Black.ttf", 34), fill=(239, 68, 68, 255))
    dmph.text((34, 74), "Comparación vs solución neutralizada interna de la mina", font=fnt("Montserrat-SemiBold.ttf", 26), fill=(148, 163, 184, 255))
    mph.save(LAYERS_DIR / "e2_medidor_ph.png")

    for nb, tb, cb in [
        ("e2_fe.png", "Fe: 215×", (248, 113, 113, 255)),
        ("e2_cu.png", "Cu: 32×", (251, 191, 36, 255)),
        ("e2_as.png", "As: 16×", (56, 189, 248, 255)),
    ]:
        bm = Image.new("RGBA", (420, 140), (0, 0, 0, 0))
        dbm = ImageDraw.Draw(bm)
        dbm.rounded_rectangle([6, 6, 414, 134], radius=20, fill=(15, 23, 42, 240), outline=cb, width=5)
        dbm.text((48, 36), tb, font=fnt("Montserrat-Black.ttf", 52), fill=cb)
        bm.save(LAYERS_DIR / nb)

    # Escena 3: X roja Mapocho + Paralizacion Total
    xm = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
    dxm = ImageDraw.Draw(xm)
    dxm.ellipse([12, 12, 168, 168], fill=(127, 29, 29, 220), outline=(239, 68, 68, 255), width=8)
    dxm.line([(50, 50), (130, 130)], fill=(255, 255, 255, 255), width=14)
    dxm.line([(130, 50), (50, 130)], fill=(255, 255, 255, 255), width=14)
    xm.save(LAYERS_DIR / "e3_x_mapocho.png")

    par = Image.new("RGBA", (1360, 300), (0, 0, 0, 0))
    dpar = ImageDraw.Draw(par)
    dpar.rounded_rectangle([6, 6, 1354, 294], radius=24, fill=(30, 27, 20, 245), outline=(245, 158, 11, 255), width=5)
    dpar.text((44, 28), "PARALIZACIÓN TOTAL HASTA 15-ENE-2027", font=fnt("Montserrat-Black.ttf", 48), fill=(251, 191, 36, 255))
    dpar.text((44, 110), "Causa S-87-2026 · 2.º Tribunal Ambiental", font=fnt("Montserrat-ExtraBold.ttf", 38), fill=(255, 255, 255, 255))
    dpar.text((44, 186), "Mapocho cerrado preventivamente · Maipo sostiene agua potable", font=fnt("Montserrat-SemiBold.ttf", 32), fill=(203, 213, 225, 255))
    par.save(LAYERS_DIR / "e3_paralizacion.png")

    # 7. Texturas fluidas realistas para UV scroll (suavizadas con GaussianBlur para parecer liquido/espuma)
    # Flujo de agua azul con espuma
    fa = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    dfa = ImageDraw.Draw(fa)
    for x in range(16, 512, 96):
        dfa.rounded_rectangle([x, 86, x + 64, 112], radius=14, fill=(56, 189, 248, 210))
        dfa.rounded_rectangle([x + 28, 128, x + 84, 152], radius=12, fill=(224, 242, 254, 220))
        dfa.ellipse([x + 10, 160, x + 30, 178], fill=(125, 211, 252, 200))
    fa = fa.filter(ImageFilter.GaussianBlur(radius=3.0))
    fa.save(LAYERS_DIR / "flujo_agua_uv.png")

    # Derrame acido viscoso ambar/oxido con gotas y espuma
    da = Image.new("RGBA", (256, 512), (0, 0, 0, 0))
    dda = ImageDraw.Draw(da)
    for y in range(12, 512, 72):
        dda.rounded_rectangle([92, y, 164, y + 58], radius=24, fill=(217, 119, 6, 215))
        dda.rounded_rectangle([106, y + 10, 146, y + 48], radius=16, fill=(251, 191, 36, 190))
        dda.ellipse([76, y + 36, 98, y + 58], fill=(245, 158, 11, 210))
        dda.ellipse([158, y + 18, 182, y + 42], fill=(239, 68, 68, 185))
    da = da.filter(ImageFilter.GaussianBlur(radius=3.5))
    da.save(LAYERS_DIR / "derrame_acido_uv.png")

    # Pluma en rios (bifurcacion: contaminante ambar + agua limpia azul)
    pr = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    dpr = ImageDraw.Draw(pr)
    for x in range(16, 512, 88):
        dpr.ellipse([x, 56, x + 52, 96], fill=(217, 119, 6, 190))
        dpr.ellipse([x + 24, 156, x + 76, 192], fill=(56, 189, 248, 200))
    pr = pr.filter(ImageFilter.GaussianBlur(radius=4.0))
    pr.save(LAYERS_DIR / "pluma_rios_uv.png")


def main() -> None:
    entorno.preparar()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    timeline = json.loads((WORK_DIR / "timeline.json").read_text(encoding="utf-8"))
    generar_capas_fusion()

    print("🎬 Renderizando Fusion A + B en Blender…")
    subprocess.run(
        ["blender", "--background", "--python-exit-code", "1", "--python", str(BLENDER_SCRIPT), "--", str(WORK_DIR)],
        check=True,
    )

    frames_pat = WORK_DIR / "frames_fusion" / "frame_%04d.jpg"
    audio_final = WORK_DIR / "audio_final.wav"
    video_con_audio = WORK_DIR / "fusion_con_audio.mp4"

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

    destino = OUT_DIR / "los-bronces-fusion-ab.mp4"
    # Re-empaquetar ligero para que quede bajo 50 MB y listo para web grilla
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
    print(f"✅ Video Fusion A+B listo: {destino}")
    print(f"🖼️ Hoja de contactos: {hoja}")


if __name__ == "__main__":
    main()
