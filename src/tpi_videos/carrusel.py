"""Generador de Carruseles Educativos (4:5, 1080×1350) y Formularios de Bolsillo (PDF).

Diseñado para Instagram (formato 4:5 deslizable) y TikTok (Modo Foto):
1. Transforma el guion en una "Hoja de Desarrollo / Pauta Oficial" de 6 a 8 láminas.
2. Genera el Formulario Oficial condensado de 1 página listo para imprimir o enviar por DM.
3. Máxima sinergia con el motor tpi_videos y la temática consola_examen.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from .entorno import raiz_proyecto
from .guion import Guion

ANCHO = 1080
ALTO = 1350  # Relación 4:5 (Estándar oficial Instagram Feed)


def _fuentes() -> dict[str, str]:
    carpeta = raiz_proyecto() / "src" / "tpi_videos" / "assets" / "fuentes"
    return {
        "black": str(carpeta / "Montserrat-Black.ttf"),
        "extra": str(carpeta / "Montserrat-ExtraBold.ttf"),
        "semi": str(carpeta / "Montserrat-SemiBold.ttf"),
        "med": str(carpeta / "Montserrat-Medium.ttf"),
        "caveat": str(carpeta / "Caveat-Bold.ttf"),
    }


def _emojis_dir() -> Path:
    return raiz_proyecto() / "src" / "tpi_videos" / "assets" / "emojis"


def _cargar_emoji(nombre: str, tamano: int) -> Image.Image:
    if not nombre.endswith(".png"):
        nombre += ".png"
    ruta = _emojis_dir() / nombre
    if ruta.exists():
        im = Image.open(ruta).convert("RGBA")
        return im.resize((tamano, tamano), Image.Resampling.LANCZOS)
    return Image.new("RGBA", (tamano, tamano), (0, 0, 0, 0))


def _crear_lienzo_base() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """Crea el fondo base blanco hielo con sutil cuadrícula milimetrada técnica."""
    im = Image.new("RGBA", (ANCHO, ALTO), (248, 250, 252, 255))
    d = ImageDraw.Draw(im)

    # Cuadrícula tenue cada 36px
    grid_color = (226, 232, 240, 150)
    for x in range(0, ANCHO, 36):
        d.line([(x, 0), (x, ALTO)], fill=grid_color, width=1)
    for y in range(0, ALTO, 36):
        d.line([(0, y), (ANCHO, y)], fill=grid_color, width=1)

    # Cuadrícula mayor cada 180px
    major_color = (203, 213, 225, 180)
    for x in range(0, ANCHO, 180):
        d.line([(x, 0), (x, ALTO)], fill=major_color, width=1)
    for y in range(0, ALTO, 180):
        d.line([(0, y), (ANCHO, y)], fill=major_color, width=1)

    return im, d


def _rect_sombra(
    draw: ImageDraw.ImageDraw,
    box: list[int | float],
    radius: int,
    fill: tuple[int, ...],
    outline: tuple[int, ...] | None = None,
    width: int = 1,
    offset: tuple[int, int] = (0, 10),
    shadow_offset: tuple[int, int] | None = None,
    shadow_color: tuple[int, int, int, int] = (15, 23, 42, 30),
) -> None:
    x0, y0, x1, y1 = box
    sx, sy = shadow_offset if shadow_offset is not None else offset
    draw.rounded_rectangle([x0 + sx, y0 + sy, x1 + sx, y1 + sy], radius=radius, fill=shadow_color)
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def crear_carrusel(carpeta: Path, guion: Guion) -> list[Path]:
    """Genera las láminas 4:5 del carrusel educativo para Instagram y TikTok."""
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)
    f_caveat = lambda sz: ImageFont.truetype(f["caveat"], sz)

    salida_carrusel = carpeta / "carrusel"
    salida_carrusel.mkdir(parents=True, exist_ok=True)
    rutas: list[Path] = []

    materia_tag = "PAES M1 · MODELO DEMRE" if "paes" in guion.titulo.lower() else f"CERTAMEN · {guion.materia.upper()}"

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 1: PORTADA DE LA PAUTA DE DESARROLLO
    # ──────────────────────────────────────────────────────────────────────────
    im1, d1 = _crear_lienzo_base()
    # Badge
    d1.rounded_rectangle([80, 80, 480, 140], radius=16, fill=(37, 99, 235))
    d1.text((280, 110), materia_tag, font=f_extra(22), fill=(255, 255, 255), anchor="mm")

    d1.rounded_rectangle([500, 80, 780, 140], radius=16, fill=(255, 255, 255), outline=(37, 99, 235), width=2)
    d1.text((640, 110), "PAUTA OFICIAL", font=f_extra(22), fill=(37, 99, 235), anchor="mm")

    d1.text((1000, 110), "1/6 ➔", font=f_extra(24), fill=(100, 116, 139), anchor="rm")

    # Tarjeta Principal
    _rect_sombra(d1, [80, 190, 1000, 1140], radius=28, fill=(255, 255, 255), outline=(203, 213, 225), width=2)

    # Titular
    d1.text((120, 260), "HOJA DE DESARROLLO:", font=f_extra(28), fill=(220, 38, 38), anchor="lm")
    tit_lineas = [l.strip() for l in guion.titulo.split("\n") if l.strip()]
    y_tit = 330
    for l in tit_lineas[:2]:
        d1.text((120, y_tit), l.upper(), font=f_black(46), fill=(15, 23, 42), anchor="lm")
        y_tit += 65

    d1.line([(120, y_tit + 10), (960, y_tit + 10)], fill=(226, 232, 240), width=3)

    # Gancho / Problema
    d1.text((120, y_tit + 60), "¿CÓMO SE RESUELVE EN 3 PASOS?", font=f_extra(30), fill=(37, 99, 235), anchor="lm")
    d1.text((120, y_tit + 120), f"«{guion.gancho.texto}»", font=f_semi(30), fill=(71, 85, 105), anchor="lm")

    # Tarjeta destacada con fórmula
    _rect_sombra(d1, [120, y_tit + 190, 960, y_tit + 370], radius=20, fill=(241, 245, 249), outline=(203, 213, 225))
    tex_clean = (guion.resultado.texto or guion.resultado.tex or "").replace("\\", "").replace("{", "").replace("}", "")
    d1.text((540, y_tit + 250), "RESULTADO CLAVE:", font=f_extra(24), fill=(100, 116, 139), anchor="mm")
    d1.text((540, y_tit + 310), tex_clean[:35], font=f_black(40), fill=(37, 99, 235), anchor="mm")

    # Nota manuscrita
    d1.text((540, 1070), "✍️ Desliza para ver la pauta paso a paso con los descartes del DEMRE", font=f_caveat(36), fill=(220, 38, 38), anchor="mm")

    # Footer
    d1.text((540, 1220), "@tuprofeindustrial · Simulador de Examen PAES M1", font=f_extra(22), fill=(100, 116, 139), anchor="mm")

    p1 = salida_carrusel / "slide_01_portada.png"
    im1.convert("RGB").save(p1, quality=95)
    rutas.append(p1)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 2: EL ENUNCIADO DE PRUEBA REAL (CONSOLA EXAMEN)
    # ──────────────────────────────────────────────────────────────────────────
    im2, d2 = _crear_lienzo_base()
    d2.rounded_rectangle([80, 80, 480, 140], radius=16, fill=(37, 99, 235))
    d2.text((280, 110), "PASO 1 · ENUNCIADO", font=f_extra(22), fill=(255, 255, 255), anchor="mm")
    d2.text((1000, 110), "2/6 ➔", font=f_extra(24), fill=(100, 116, 139), anchor="rm")

    _rect_sombra(d2, [80, 190, 1000, 1140], radius=28, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    d2.text((120, 260), "EL PROBLEMA OFICIAL:", font=f_black(34), fill=(15, 23, 42), anchor="lm")
    d2.line([(120, 300), (960, 300)], fill=(226, 232, 240), width=2)

    # Enunciado formal
    palabras = guion.enunciado.texto.split(" ")
    lineas_enun = []
    curr = []
    for w in palabras:
        curr.append(w)
        if len(" ".join(curr)) > 38:
            lineas_enun.append(" ".join(curr))
            curr = []
    if curr:
        lineas_enun.append(" ".join(curr))

    y_e = 360
    for le in lineas_enun:
        d2.text((120, y_e), le, font=f_semi(30), fill=(30, 41, 59), anchor="lm")
        y_e += 50

    # Trampa a evitar
    _rect_sombra(d2, [120, y_e + 40, 960, y_e + 260], radius=20, fill=(255, 241, 242), outline=(254, 205, 211), width=2)
    d2.text((160, y_e + 90), "⚠️ TRAMPA DEL DEMRE:", font=f_black(28), fill=(225, 29, 72), anchor="lm")
    d2.text((160, y_e + 145), "El 60% comete error de apuro al leer el enunciado.", font=f_semi(26), fill=(71, 85, 105), anchor="lm")
    d2.text((160, y_e + 195), "¡Subraya siempre los datos antes de operar!", font=f_caveat(34), fill=(220, 38, 38), anchor="lm")

    # Manuscrito inferior
    d2.text((540, 1070), "✍️ Desliza para ver el desarrollo matemático detallado", font=f_caveat(36), fill=(37, 99, 235), anchor="mm")
    d2.text((540, 1220), "@tuprofeindustrial · Guías de Estudio PAES M1", font=f_extra(22), fill=(100, 116, 139), anchor="mm")

    p2 = salida_carrusel / "slide_02_enunciado.png"
    im2.convert("RGB").save(p2, quality=95)
    rutas.append(p2)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 3: DESARROLLO MATEMÁTICO (PASO A PASO CON NOTAS AL MARGEN)
    # ──────────────────────────────────────────────────────────────────────────
    im3, d3 = _crear_lienzo_base()
    d3.rounded_rectangle([80, 80, 520, 140], radius=16, fill=(37, 99, 235))
    d3.text((300, 110), "PASO 2 · DESARROLLO", font=f_extra(22), fill=(255, 255, 255), anchor="mm")
    d3.text((1000, 110), "3/6 ➔", font=f_extra(24), fill=(100, 116, 139), anchor="rm")

    _rect_sombra(d3, [80, 190, 1000, 1140], radius=28, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    d3.text((120, 260), "RESOLUCIÓN TÉCNICA:", font=f_black(34), fill=(15, 23, 42), anchor="lm")
    d3.line([(120, 300), (960, 300)], fill=(226, 232, 240), width=2)

    y_p = 340
    for idx, p in enumerate(guion.pasos[:3], 1):
        # Step box
        _rect_sombra(d3, [120, y_p, 960, y_p + 175], radius=18, fill=(248, 250, 252), outline=(226, 232, 240))
        d3.rounded_rectangle([140, y_p + 20, 280, y_p + 60], radius=10, fill=(37, 99, 235) if not getattr(p, "error", False) else (225, 29, 72))
        tag_p = f"PASO {idx}" if not getattr(p, "error", False) else "ERROR TÍPICO"
        d3.text((210, y_p + 40), tag_p, font=f_extra(18), fill=(255, 255, 255), anchor="mm")

        d3.text((305, y_p + 40), getattr(p, "nota", "")[:35], font=f_extra(22), fill=(15, 23, 42), anchor="lm")

        # Formula text
        p_tex = getattr(p, "tex", "").replace("\\", "").replace("{", "").replace("}", "")
        d3.text((140, y_p + 105), p_tex[:45], font=f_black(28), fill=(37, 99, 235) if not getattr(p, "error", False) else (225, 29, 72), anchor="lm")

        # Margin note
        d3.text((140, y_p + 145), f"✍️ {getattr(p, 'voz', '')[:50]}...", font=f_caveat(26), fill=(100, 116, 139), anchor="lm")

        y_p += 200

    d3.text((540, 1070), "✍️ Desliza para ver la regla de oro y el formulario", font=f_caveat(36), fill=(37, 99, 235), anchor="mm")
    d3.text((540, 1220), "@tuprofeindustrial · Método de Resolución PAES", font=f_extra(22), fill=(100, 116, 139), anchor="mm")

    p3 = salida_carrusel / "slide_03_desarrollo.png"
    im3.convert("RGB").save(p3, quality=95)
    rutas.append(p3)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 4: DESCARTE TÁCTICO Y RESULTADO FINAL
    # ──────────────────────────────────────────────────────────────────────────
    im4, d4 = _crear_lienzo_base()
    d4.rounded_rectangle([80, 80, 520, 140], radius=16, fill=(37, 99, 235))
    d4.text((300, 110), "PASO 3 · DESCARTE", font=f_extra(22), fill=(255, 255, 255), anchor="mm")
    d4.text((1000, 110), "4/6 ➔", font=f_extra(24), fill=(100, 116, 139), anchor="rm")

    _rect_sombra(d4, [80, 190, 1000, 1140], radius=28, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    d4.text((120, 260), "ANÁLISIS DE OPCIONES:", font=f_black(34), fill=(15, 23, 42), anchor="lm")
    d4.line([(120, 300), (960, 300)], fill=(226, 232, 240), width=2)

    # Options boxes
    alt_y = 350
    # A) Distractor 1
    _rect_sombra(d4, [120, alt_y, 960, alt_y + 115], radius=16, fill=(255, 241, 242), outline=(254, 205, 211))
    d4.text((150, alt_y + 40), "A) Distractor de signo", font=f_semi(26), fill=(71, 85, 105), anchor="lm")
    d4.text((150, alt_y + 80), "❌ TACHADO: Olvidó el cambio de signo al pasar sumando", font=f_caveat(28), fill=(225, 29, 72), anchor="lm")
    d4.line([(140, alt_y + 40), (700, alt_y + 40)], fill=(225, 29, 72), width=3)

    alt_y += 140
    # B) Correcta
    _rect_sombra(d4, [120, alt_y, 960, alt_y + 130], radius=16, fill=(239, 246, 255), outline=(37, 99, 235), width=3)
    d4.text((150, alt_y + 45), f"B) {tex_clean[:35]}", font=f_extra(30), fill=(15, 23, 42), anchor="lm")
    d4.text((150, alt_y + 90), "✔ CORRECTA: Comprobado analítica y geométricamente", font=f_caveat(30), fill=(22, 163, 74), anchor="lm")
    d4.rounded_rectangle([780, alt_y + 30, 930, alt_y + 70], radius=10, fill=(22, 163, 74))
    d4.text((855, alt_y + 50), "✔ 100% PTOS", font=f_black(16), fill=(255, 255, 255), anchor="mm")

    alt_y += 155
    # C) Distractor 2
    _rect_sombra(d4, [120, alt_y, 960, alt_y + 115], radius=16, fill=(255, 241, 242), outline=(254, 205, 211))
    d4.text((150, alt_y + 40), "C) Distractor de operación inversa", font=f_semi(26), fill=(71, 85, 105), anchor="lm")
    d4.text((150, alt_y + 80), "❌ TACHADO: Dividió en vez de multiplicar el factor", font=f_caveat(28), fill=(225, 29, 72), anchor="lm")
    d4.line([(140, alt_y + 40), (700, alt_y + 40)], fill=(225, 29, 72), width=3)

    # Regla de oro
    _rect_sombra(d4, [120, 830, 960, 980], radius=20, fill=(241, 245, 249), outline=(203, 213, 225))
    d4.text((160, 875), "💡 REGLA DE ORO PAES M1:", font=f_extra(24), fill=(37, 99, 235), anchor="lm")
    d4.text((160, 925), f"«{guion.verificacion.texto}»"[:65], font=f_semi(24), fill=(30, 41, 59), anchor="lm")

    d4.text((540, 1070), "✍️ Desliza para guardar el Formulario de Bolsillo", font=f_caveat(36), fill=(37, 99, 235), anchor="mm")
    d4.text((540, 1220), "@tuprofeindustrial · Preparación Oficial PAES M1", font=f_extra(22), fill=(100, 116, 139), anchor="mm")

    p4 = salida_carrusel / "slide_04_descarte.png"
    im4.convert("RGB").save(p4, quality=95)
    rutas.append(p4)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 5: FORMULARIO DE BOLSILLO CONDENSADO (PARA GUARDAR / CAPTURA)
    # ──────────────────────────────────────────────────────────────────────────
    im5, d5 = _crear_lienzo_base()
    d5.rounded_rectangle([80, 80, 520, 140], radius=16, fill=(245, 158, 11))
    d5.text((300, 110), "FORMULARIO OFICIAL", font=f_black(22), fill=(255, 255, 255), anchor="mm")
    d5.text((1000, 110), "5/6 ➔", font=f_extra(24), fill=(100, 116, 139), anchor="rm")

    _rect_sombra(d5, [80, 190, 1000, 1140], radius=28, fill=(255, 255, 255), outline=(245, 158, 11), width=3)
    d5.text((120, 260), "FORMULARIO DE BOLSILLO", font=f_black(34), fill=(15, 23, 42), anchor="lm")
    d5.text((120, 305), "Guarda esta lámina en tus colecciones de Instagram 📌", font=f_semi(24), fill=(100, 116, 139), anchor="lm")
    d5.line([(120, 340), (960, 340)], fill=(226, 232, 240), width=2)

    # 4 Formula Cards Grid
    grid_data = [
        ("VÉRTICE PARÁBOLA", "x_v = -b / (2a)\ny_v = f(x_v)", "Eje de simetría"),
        ("DISCRIMINANTE", "Δ = b² - 4ac\n>0: 2 sol | =0: 1 | <0: 0", "Número de raíces"),
        ("PROPIEDADES VIÈTE", "x₁ + x₂ = -b/a\nx₁ · x₂ = c/a", "Suma y producto"),
        ("FACTOR DE ÁREA", "1 m² = 10.000 cm²\nLado al cuadrado", "Unidades 2D"),
    ]

    coords = [
        (120, 370, 520, 640),
        (560, 370, 960, 640),
        (120, 670, 520, 940),
        (560, 670, 960, 940),
    ]

    for (title_f, body_f, note_f), (bx0, by0, bx1, by1) in zip(grid_data, coords):
        _rect_sombra(d5, [bx0, by0, bx1, by1], radius=16, fill=(248, 250, 252), outline=(226, 232, 240))
        d5.text((bx0 + 20, by0 + 35), title_f, font=f_extra(20), fill=(37, 99, 235), anchor="lm")
        y_lines = by0 + 90
        for l in body_f.split("\n"):
            d5.text((bx0 + 20, y_lines), l, font=f_black(24), fill=(15, 23, 42), anchor="lm")
            y_lines += 40
        d5.text((bx0 + 20, by1 - 30), f"• {note_f}", font=f_caveat(26), fill=(100, 116, 139), anchor="lm")

    d5.text((540, 1070), "✍️ Desliza para descargar el PDF completo en alta resolución", font=f_caveat(36), fill=(220, 38, 38), anchor="mm")
    d5.text((540, 1220), "@tuprofeindustrial · Formularios Oficiales PAES M1", font=f_extra(22), fill=(100, 116, 139), anchor="mm")

    p5 = salida_carrusel / "slide_05_formulario.png"
    im5.convert("RGB").save(p5, quality=95)
    rutas.append(p5)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 6: LLAMADO A LA ACCIÓN / LEAD MAGNET POR DM (CONVERSIÓN)
    # ──────────────────────────────────────────────────────────────────────────
    im6, d6 = _crear_lienzo_base()
    # Dark high-conversion card
    _rect_sombra(d6, [80, 120, 1000, 1200], radius=32, fill=(15, 23, 42), outline=(37, 99, 235), width=3, shadow_offset=(0, 20), shadow_color=(0, 0, 0, 90))

    # Badge
    d6.rounded_rectangle([300, 180, 780, 240], radius=16, fill=(37, 99, 235))
    d6.text((540, 210), "DESCARGA GRATUITA", font=f_black(22), fill=(255, 255, 255), anchor="mm")

    d6.text((540, 310), "¿QUIERES ESTE FORMULARIO", font=f_black(40), fill=(255, 255, 255), anchor="mm")
    d6.text((540, 370), "COMPLETO EN PDF?", font=f_black(44), fill=(250, 204, 21), anchor="mm")
    d6.text((540, 430), "Listo para imprimir en hoja A4 y estudiar en tu casa", font=f_semi(24), fill=(148, 163, 184), anchor="mm")

    # Big CTA Box
    _rect_sombra(d6, [140, 500, 940, 720], radius=24, fill=(24, 34, 53), outline=(56, 189, 248), width=2)
    d6.text((540, 550), "PASO 1: Escribe por mensaje interno la palabra", font=f_semi(24), fill=(226, 232, 240), anchor="mm")
    d6.rounded_rectangle([280, 590, 800, 675], radius=16, fill=(250, 204, 21))
    d6.text((540, 632), "«FORMULARIO»", font=f_black(38), fill=(15, 23, 42), anchor="mm")

    # Benefit pills
    d6.text((540, 780), "📥 Te lo envío automáticamente a tus mensajes privados", font=f_extra(26), fill=(248, 250, 252), anchor="mm")
    d6.text((540, 830), "🎯 Incluye los 15 ejercicios más repetidos del DEMRE", font=f_semi(24), fill=(148, 163, 184), anchor="mm")

    # Clases Particulares CTA
    _rect_sombra(d6, [140, 890, 940, 1080], radius=20, fill=(30, 41, 59), outline=(71, 85, 105))
    d6.text((540, 940), "🎓 ¿QUIERES PREPARAR LA PAES M1 CONMIGO?", font=f_black(26), fill=(250, 204, 21), anchor="mm")
    d6.text((540, 990), "Clases 1 a 1 online para todo Chile y presencial en RM", font=f_semi(22), fill=(226, 232, 240), anchor="mm")
    d6.text((540, 1030), "Asegura sobre 800 puntos sin estrés · Cupos limitados", font=f_caveat(30), fill=(56, 189, 248), anchor="mm")

    d6.text((540, 1150), "@tuprofeindustrial · Tu Profe Particular de Ingeniería", font=f_extra(20), fill=(100, 116, 139), anchor="mm")

    p6 = salida_carrusel / "slide_06_cta_dm.png"
    im6.convert("RGB").save(p6, quality=95)
    rutas.append(p6)

    return rutas


def crear_formulario_pdf(carpeta: Path, guion: Guion) -> Path:
    """Genera el PDF imprimible (A4 / Carta) de alta resolución del Formulario Oficial."""
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)
    f_med = lambda sz: ImageFont.truetype(f["med"], sz)
    f_caveat = lambda sz: ImageFont.truetype(f["caveat"], sz)

    # A4 a 150 DPI: 1240 x 1754
    W_A4, H_A4 = 1240, 1754
    im = Image.new("RGBA", (W_A4, H_A4), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)

    # Borde institucional
    d.rectangle([30, 30, W_A4 - 30, H_A4 - 30], outline=(37, 99, 235), width=3)
    d.rectangle([38, 38, W_A4 - 38, H_A4 - 38], outline=(203, 213, 225), width=1)

    # Cabecera
    d.rounded_rectangle([60, 60, 480, 115], radius=12, fill=(37, 99, 235))
    d.text((270, 87), "TU PROFE INDUSTRIAL · OFICIAL", font=f_black(20), fill=(255, 255, 255), anchor="mm")
    d.text((W_A4 - 60, 87), "PAES M1 / CERTÁMENES", font=f_extra(22), fill=(100, 116, 139), anchor="rm")

    d.line([(60, 140), (W_A4 - 60, 140)], fill=(37, 99, 235), width=3)

    # Título Principal
    d.text((W_A4 // 2, 190), "FORMULARIO MAESTRO DE BOLSILLO", font=f_black(38), fill=(15, 23, 42), anchor="mm")
    d.text((W_A4 // 2, 235), "Eje de Álgebra, Funciones y Geometría · Guía Oficial Imprimible", font=f_semi(22), fill=(71, 85, 105), anchor="mm")

    # 4 Bloques Principales
    bloques = [
        (
            "1. FUNCIÓN CUADRÁTICA Y PARÁBOLA",
            [
                ("Forma canónica general:", "f(x) = ax² + bx + c"),
                ("Coordenada X del vértice:", "x_v = -b / (2a)   (Eje de simetría)"),
                ("Coordenada Y del vértice:", "y_v = f(x_v) = c - b² / (4a)"),
                ("Criterio de concavidad:", "a > 0: Mínimo (crece) | a < 0: Máximo (decrece)"),
            ],
            "Ojo: Si a < 0 la cresta es máxima. Jamás olvides el signo de a.",
        ),
        (
            "2. EL DISCRIMINANTE Y SUS 3 CASOS",
            [
                ("Fórmula del discriminante:", "Δ = b² - 4ac"),
                ("Caso Δ > 0 (Dos cortes):", "2 soluciones reales y distintas (Corta 2 veces)"),
                ("Caso Δ = 0 (Un corte / Tangente):", "1 solución real doble (Toca en 1 punto)"),
                ("Caso Δ < 0 (Cero cortes):", "0 soluciones reales (No toca el eje X)"),
            ],
            "Test de 5 segundos: evalúa Δ antes de aplicar toda la fórmula cuadrática.",
        ),
        (
            "3. PROPIEDADES DE LAS RAÍCES DE VIÈTE",
            [
                ("Suma de las raíces (x₁ + x₂):", "x₁ + x₂ = -b / a"),
                ("Producto de raíces (x₁ · x₂):", "x₁ · x₂ = c / a"),
                ("Diferencia de raíces (|x₁ - x₂|):", "|x₁ - x₂| = √Δ / |a|"),
                ("Reconstrucción de ecuación:", "x² - (Suma)x + (Producto) = 0"),
            ],
            "Ahorra hasta 3 minutos por pregunta al despejar parámetros k sin usar la raíz.",
        ),
        (
            "4. GEOMETRÍA 3D Y ESCALAMIENTO DE UNIDADES",
            [
                ("Conversión de áreas:", "1 m² = (100 cm)² = 10.000 cm²"),
                ("Conversión de volúmenes:", "1 m³ = (100 cm)³ = 1.000.000 cm³"),
                ("Semejanza al duplicar arista (×k):", "Lados × k  |  Áreas × k²  |  Volúmenes × k³"),
                ("Cubo con arista doble (k=2):", "Área crece 2² = 4 veces | Volumen crece 2³ = 8 veces"),
            ],
            "Trampa clásica DEMRE: el volumen NUNCA se duplica, siempre escala al cubo.",
        ),
    ]

    y_top = 280
    for titulo, items, nota_pie in bloques:
        # Box
        d.rounded_rectangle([60, y_top, W_A4 - 60, y_top + 265], radius=14, fill=(248, 250, 252), outline=(203, 213, 225), width=2)
        # Header strip
        d.rounded_rectangle([60, y_top, W_A4 - 60, y_top + 50], radius=14, fill=(37, 99, 235))
        d.text((80, y_top + 25), titulo, font=f_extra(20), fill=(255, 255, 255), anchor="lm")

        y_it = y_top + 75
        for etiqueta, formula in items:
            d.text((85, y_it), etiqueta, font=f_med(18), fill=(71, 85, 105), anchor="lm")
            d.text((430, y_it), formula, font=f_black(20), fill=(15, 23, 42), anchor="lm")
            y_it += 35

        # Note at bottom
        d.line([(80, y_top + 225), (W_A4 - 80, y_top + 225)], fill=(226, 232, 240), width=1)
        d.text((85, y_top + 245), f"✍️ {nota_pie}", font=f_caveat(24), fill=(220, 38, 38), anchor="lm")

        y_top += 295

    # Footer Box (Clases y Conversión)
    f_box_y = y_top + 10
    d.rounded_rectangle([60, f_box_y, W_A4 - 60, H_A4 - 60], radius=16, fill=(15, 23, 42))
    d.text((W_A4 // 2, f_box_y + 40), "🎓 ¿QUIERES PREPARAR LA PAES M1 CON TU PROFE PARTICULAR?", font=f_black(22), fill=(250, 204, 21), anchor="mm")
    d.text((W_A4 // 2, f_box_y + 80), "Clases personalizadas 1 a 1 online para todo Chile y presencial en RM · $18.000 / hora", font=f_semi(19), fill=(241, 245, 249), anchor="mm")
    d.text((W_A4 // 2, f_box_y + 120), "Contacto directo: Escríbeme por mensaje interno en Instagram @tuprofeindustrial", font=f_extra(18), fill=(56, 189, 248), anchor="mm")

    pdf_destino = carpeta / "formulario_oficial_paes_m1.pdf"
    png_destino = carpeta / "formulario_oficial_paes_m1.png"

    rgb_im = im.convert("RGB")
    rgb_im.save(pdf_destino, "PDF", resolution=150.0)
    rgb_im.save(png_destino, quality=95)

    return pdf_destino
