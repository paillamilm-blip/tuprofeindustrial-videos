"""Generador de Carruseles Educativos (4:5, 1080×1350) y Formularios de Bolsillo (PDF).

Diseñado para Instagram (formato 4:5 deslizable) y TikTok (Modo Foto):
1. Estilo Minimalista de Ingeniería Real (inspiración Apple / 3Blue1Brown).
2. Conexión de marca con toques sutiles del logo oficial:
   - Teal Petróleo Industrial: #087675 (rgb: 8, 118, 117)
   - Carbón Petróleo Profundo: #172228 (rgb: 23, 34, 40)
   - Blanco Técnico Satinado: #FCFDFE (rgb: 252, 253, 254)
3. Espacios generosos, diagramas vectoriales limpios y cero saturación tipo Canva.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from PIL import Image, ImageDraw, ImageFont

from .entorno import raiz_proyecto
from .guion import Guion

ANCHO = 1080
ALTO = 1350  # 4:5 Instagram Feed

# Paleta de Marca Oficial @tuprofeindustrial
COLOR_TEAL = (8, 118, 117, 255)         # #087675 (Teal Petróleo Oficial)
COLOR_TEAL_LIGHT = (10, 150, 149, 255)   # #0A9695 (Teal brillante para acentos)
COLOR_TEAL_TINT = (232, 244, 244, 255)   # Tinte pastel suave y luminoso
COLOR_DARK = (23, 34, 40, 255)          # #172228 (Carbón Petróleo Profundo de contornos)
COLOR_MUTED = (100, 116, 139, 255)      # #64748B (Gris Slate Técnico)
COLOR_MUTED_LIGHT = (148, 163, 184, 255)# #94A3B8 (Ejes y cotas)
COLOR_LINE = (230, 235, 238, 255)       # #E6EBEE (Separador arquitectónico)
COLOR_BG = (252, 253, 254, 255)         # #FCFDFE (Blanco técnico satinado)
COLOR_ERROR = (220, 38, 38, 255)        # #DC2626 (Rojo advertencia cazabobos)
COLOR_ERROR_TINT = (254, 242, 242, 255)  # Fondo suave error


def _limpiar_tex(tex: str) -> str:
    """Convierte notación LaTeX a texto limpio y legible para tipografía estándar."""
    if not tex:
        return ""
    t = tex
    t = t.replace(r"\quad", " ").replace(r"\text{y}", " y ").replace(r"\text{ y }", " y ")
    t = t.replace(r"\implies", " ➔ ").replace(r"\to", " ➔ ")
    t = t.replace(r"\sqrt", "√")
    t = t.replace(r"\pm", "±")
    t = t.replace(r"\pi", "π")
    t = t.replace(r"\infty", "∞")
    t = t.replace(r"\cdot", "·")
    t = t.replace(r"\approx", "≈")
    t = t.replace(r"\frac", "")
    t = t.replace("{", "").replace("}", "")
    t = t.replace(r"\_", "_").replace(r"\ ", " ")
    t = t.replace(r"\text", "")
    t = t.replace("\\", "")
    return " ".join(t.split())


def _fuentes() -> dict[str, str]:
    carpeta = raiz_proyecto() / "src" / "tpi_videos" / "assets" / "fuentes"
    return {
        "black": str(carpeta / "Montserrat-Black.ttf"),
        "extra": str(carpeta / "Montserrat-ExtraBold.ttf"),
        "semi": str(carpeta / "Montserrat-SemiBold.ttf"),
        "med": str(carpeta / "Montserrat-Medium.ttf"),
        "caveat": str(carpeta / "Caveat-Bold.ttf"),
    }


def _logo_oficial(tamano: int = 56) -> Image.Image:
    ruta = raiz_proyecto() / "mis_ajustes" / "stickers" / "logo.png"
    if not ruta.exists():
        ruta = Path("/Users/documentos/Desktop/logo.svg")
    if ruta.exists() and ruta.suffix.lower() == ".png":
        im = Image.open(ruta).convert("RGBA")
        return im.resize((tamano, tamano), Image.Resampling.LANCZOS)
    return Image.new("RGBA", (tamano, tamano), (0, 0, 0, 0))


def _crear_lienzo_base() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """Crea el fondo minimalista limpio, sin cuadrícula para evitar sobrecarga visual."""
    im = Image.new("RGBA", (ANCHO, ALTO), COLOR_BG)
    d = ImageDraw.Draw(im)
    return im, d


def _dibujar_cabecera(
    im: Image.Image,
    d: ImageDraw.ImageDraw,
    f_extra: Any,
    f_semi: Any,
    subtitulo_cabecera: str,
    etiqueta_pill: str,
) -> None:
    """Dibuja el encabezado sobrio de ingeniería con el logo oficial de la marca."""
    logo = _logo_oficial(56)
    im.paste(logo, (75, 52), logo)

    d.text((145, 68), "TU PROFE INDUSTRIAL", font=f_extra(20), fill=COLOR_DARK, anchor="lm")
    d.text((145, 92), subtitulo_cabecera, font=f_semi(13), fill=COLOR_MUTED, anchor="lm")

    # Pill badge en esquina superior derecha
    pill_w = 230
    px0, py0 = ANCHO - 75 - pill_w, 62
    d.rounded_rectangle(
        [px0, py0, px0 + pill_w, py0 + 36],
        radius=18,
        fill=COLOR_TEAL_TINT,
        outline=(8, 118, 117, 80),
        width=1,
    )
    d.text((px0 + pill_w // 2, py0 + 18), etiqueta_pill, font=f_extra(13), fill=COLOR_TEAL, anchor="mm")

    # Separador fino con micro-puntos en extremos
    d.line([(75, 125), (ANCHO - 75, 125)], fill=COLOR_LINE, width=1)
    d.ellipse([73, 123, 77, 127], fill=COLOR_TEAL)
    d.ellipse([ANCHO - 77, 123, ANCHO - 73, 127], fill=COLOR_TEAL)


def _dibujar_pie(
    d: ImageDraw.ImageDraw,
    f_extra: Any,
    f_semi: Any,
    indice_slide: int,
    total_slides: int = 6,
) -> None:
    """Dibuja la barra de pie con navegación y llamado a deslizar."""
    d.line([(75, 1225), (ANCHO - 75, 1225)], fill=COLOR_LINE, width=1)
    d.text((75, 1270), "@tuprofeindustrial", font=f_semi(19), fill=COLOR_MUTED, anchor="lm")
    d.text((ANCHO // 2, 1270), f"LÁMINA {indice_slide} DE {total_slides}", font=f_semi(15), fill=COLOR_MUTED_LIGHT, anchor="mm")

    if indice_slide < total_slides:
        d.rounded_rectangle([ANCHO - 235, 1248, ANCHO - 75, 1292], radius=22, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 90), width=1)
        d.text((ANCHO - 155, 1270), "DESLIZA  ➔", font=f_extra(16), fill=COLOR_TEAL, anchor="mm")
    else:
        d.rounded_rectangle([ANCHO - 235, 1248, ANCHO - 75, 1292], radius=22, fill=COLOR_TEAL, outline=COLOR_TEAL, width=1)
        d.text((ANCHO - 155, 1270), "COMENTA  ★", font=f_extra(15), fill=(255, 255, 255), anchor="mm")


def crear_carrusel(carpeta: Path, guion: Guion) -> list[Path]:
    """Genera las 6 láminas 4:5 del carrusel educativo para Instagram y TikTok."""
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)
    f_med = lambda sz: ImageFont.truetype(f["med"], sz)
    f_caveat = lambda sz: ImageFont.truetype(f["caveat"], sz)

    salida_carrusel = carpeta / "carrusel"
    salida_carrusel.mkdir(parents=True, exist_ok=True)
    rutas: list[Path] = []

    materia_tag = "PAES M1 · DEMRE" if "paes" in guion.titulo.lower() else f"CERTAMEN · {guion.materia.upper()}"

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 1: PORTADA // HOJA DE DESARROLLO
    # ──────────────────────────────────────────────────────────────────────────
    im1, d1 = _crear_lienzo_base()
    _dibujar_cabecera(im1, d1, f_extra, f_semi, "INGENIERÍA APLICADA · PAES Y CÁLCULO", materia_tag)

    # Título y Sección
    d1.text((75, 185), "01 // HOJA DE DESARROLLO", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    tit_clean = guion.titulo.replace("\n", " ").strip().upper()
    if len(tit_clean) > 32:
        palabras = tit_clean.split()
        mitad = len(palabras) // 2
        l1 = " ".join(palabras[:mitad])
        l2 = " ".join(palabras[mitad:])
        d1.text((75, 230), l1, font=f_black(38), fill=COLOR_DARK, anchor="lm")
        d1.text((75, 275), l2, font=f_black(38), fill=COLOR_DARK, anchor="lm")
    else:
        d1.text((75, 245), tit_clean, font=f_black(44), fill=COLOR_DARK, anchor="lm")
    d1.text((75, 325), f"«{guion.gancho.texto[:50]}»", font=f_med(24), fill=COLOR_MUTED, anchor="lm")

    # Fórmula Central Destacada (Con barra de acento Teal de 4px)
    eq_y = 410
    d1.rounded_rectangle([75, eq_y - 28, 80, eq_y + 28], radius=2, fill=COLOR_TEAL)
    formula_clean = _limpiar_tex(guion.resultado.tex or guion.resultado.texto or "Ecuación Fundamental")
    if len(formula_clean) > 22:
        d1.text((100, eq_y), formula_clean[:32], font=f_black(32), fill=COLOR_DARK, anchor="lm")
    else:
        d1.text((100, eq_y), formula_clean, font=f_black(38), fill=COLOR_DARK, anchor="lm")
    d1.text((ANCHO - 75, eq_y), "MÉTODO DIRECTO", font=f_extra(18), fill=COLOR_TEAL, anchor="rm")

    # Marco técnico de diagrama
    d1.rounded_rectangle([75, 485, ANCHO - 75, 915], radius=16, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
    
    # Ejes coordenados técnicos
    d1.line([(180, 840), (900, 840)], fill=COLOR_MUTED_LIGHT, width=2)
    d1.text((920, 840), "X", font=f_semi(18), fill=COLOR_MUTED, anchor="lm")
    d1.line([(320, 880), (320, 530)], fill=COLOR_MUTED_LIGHT, width=2)
    d1.text((320, 510), "Y", font=f_semi(18), fill=COLOR_MUTED, anchor="mm")

    # Curva matemática de precisión
    pts = []
    for i in range(50):
        xv = 200 + i * 14
        # Curva suave de parábola
        t = (xv - 540) / 180.0
        yv = int(600 + t * t * 140)
        if 530 <= yv <= 850:
            pts.append((xv, yv))
    
    if len(pts) > 1:
        for i in range(len(pts) - 1):
            d1.line([pts[i], pts[i+1]], fill=(8, 118, 117, 40), width=10)
        for i in range(len(pts) - 1):
            d1.line([pts[i], pts[i+1]], fill=COLOR_TEAL, width=4)

    # Punto Vértice
    vx, vy = 540, 600
    d1.ellipse([vx - 7, vy - 7, vx + 7, vy + 7], fill=COLOR_TEAL)
    d1.ellipse([vx - 14, vy - 14, vx + 14, vy + 14], outline=COLOR_TEAL, width=2)
    d1.text((vx + 20, vy - 10), "Punto Crítico V(x, y)", font=f_extra(20), fill=COLOR_DARK, anchor="lm")
    d1.text((vx + 20, vy + 15), "VÉRTICE / SOLUCIÓN", font=f_semi(14), fill=COLOR_TEAL, anchor="lm")

    # Criterio Rápido
    d1.line([(75, 960), (ANCHO - 75, 960)], fill=COLOR_LINE, width=1)
    d1.text((75, 995), "EL CRITERIO DE RESOLUCIÓN INMEDIATA", font=f_extra(17), fill=COLOR_TEAL, anchor="lm")

    d1.rounded_rectangle([75, 1035, 115, 1065], radius=6, fill=COLOR_TEAL_TINT)
    d1.text((95, 1050), "01", font=f_extra(14), fill=COLOR_TEAL, anchor="mm")
    d1.text((130, 1050), "Pauta Oficial:", font=f_extra(20), fill=COLOR_DARK, anchor="lm")
    d1.text((290, 1050), "Identifica variables clave y descarta opciones trampa.", font=f_med(20), fill=COLOR_DARK, anchor="lm")

    d1.rounded_rectangle([75, 1090, 115, 1120], radius=6, fill=COLOR_TEAL_TINT)
    d1.text((95, 1105), "02", font=f_extra(14), fill=COLOR_TEAL, anchor="mm")
    d1.text((130, 1105), "Algoritmo:", font=f_extra(20), fill=COLOR_DARK, anchor="lm")
    d1.text((290, 1105), "Aplica la propiedad directa en 3 pasos ordenados.", font=f_med(20), fill=COLOR_DARK, anchor="lm")

    d1.rounded_rectangle([75, 1145, 115, 1175], radius=6, fill=COLOR_TEAL_TINT)
    d1.text((95, 1160), "03", font=f_extra(14), fill=COLOR_TEAL, anchor="mm")
    d1.text((130, 1160), "Garantía:", font=f_extra(20), fill=COLOR_DARK, anchor="lm")
    d1.text((290, 1160), "Comprueba el resultado sin perder tiempo en la prueba.", font=f_med(20), fill=COLOR_DARK, anchor="lm")

    _dibujar_pie(d1, f_extra, f_semi, 1, 6)
    p1 = salida_carrusel / "slide_01_portada.png"
    im1.convert("RGB").save(p1, quality=95)
    rutas.append(p1)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 2: EL ENUNCIADO OFICIAL (CONSOLA EXAMEN)
    # ──────────────────────────────────────────────────────────────────────────
    im2, d2 = _crear_lienzo_base()
    _dibujar_cabecera(im2, d2, f_extra, f_semi, "SIMULADOR DE EXAMEN · DEMRE M1/M2", "ENUNCIADO REAL")

    d2.text((75, 185), "02 // EL ENUNCIADO DE PRUEBA", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d2.text((75, 240), "PREGUNTA OFICIAL", font=f_black(48), fill=COLOR_DARK, anchor="lm")

    # Tarjeta de enunciado
    d2.rounded_rectangle([75, 300, ANCHO - 75, 620], radius=16, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
    d2.rounded_rectangle([75, 300, 82, 620], radius=4, fill=COLOR_TEAL)

    d2.text((105, 335), "TEXTO DEL PROBLEMA", font=f_extra(16), fill=COLOR_TEAL, anchor="lm")
    
    # Texto de enunciado con saltos de línea suaves
    palabras = guion.enunciado.texto.split(" ")
    lineas = []
    curr = []
    for w in palabras:
        curr.append(w)
        if len(" ".join(curr)) > 36:
            lineas.append(" ".join(curr))
            curr = []
    if curr:
        lineas.append(" ".join(curr))

    y_t = 385
    for l in lineas[:4]:
        d2.text((105, y_t), l, font=f_semi(24), fill=COLOR_DARK, anchor="lm")
        y_t += 40

    if hasattr(guion.enunciado, "tex") and guion.enunciado.tex:
        tex_c = guion.enunciado.tex.replace("\\", "").replace("{", "").replace("}", "")
        d2.text((105, y_t + 20), tex_c, font=f_black(30), fill=COLOR_TEAL, anchor="lm")

    # Cazabobos / Trampa advertencia
    d2.rounded_rectangle([75, 660, ANCHO - 75, 880], radius=16, fill=(254, 242, 242, 255), outline=(252, 165, 165, 200), width=1)
    d2.rounded_rectangle([75, 660, 82, 880], radius=4, fill=COLOR_ERROR)
    d2.text((105, 700), "⚠️  EL CAZABOBOS TÍPICO (DÓNDE CAE EL 85%)", font=f_extra(17), fill=COLOR_ERROR, anchor="lm")
    d2.text((105, 750), "Muchos estudiantes intentan resolver esto aplicando fórmulas largas,", font=f_med(22), fill=COLOR_DARK, anchor="lm")
    d2.text((105, 790), "olvidando las propiedades simétricas o cometiendo errores con el signo menos.", font=f_med(22), fill=COLOR_DARK, anchor="lm")
    d2.text((105, 835), "Regla de Oro: Siempre verifica la concavidad y el signo del término principal.", font=f_semi(20), fill=COLOR_ERROR, anchor="lm")

    # Descarte rápido de tiempo
    d2.rounded_rectangle([75, 920, ANCHO - 75, 1140], radius=16, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 80), width=1)
    d2.text((105, 960), "★  OBJETIVO DE TIEMPO EN LA PAES", font=f_extra(17), fill=COLOR_TEAL, anchor="lm")
    d2.text((105, 1010), "Tiempo promedio asignado por el DEMRE: 2 minutos con 15 segundos.", font=f_semi(22), fill=COLOR_DARK, anchor="lm")
    d2.text((105, 1055), "Con la pauta de @tuprofeindustrial: Resuélvelo en MENOS DE 45 SEGUNDOS.", font=f_extra(22), fill=COLOR_DARK, anchor="lm")
    d2.text((105, 1095), "Desliza para ver el desarrollo paso a paso sin rodeos ➔", font=f_med(20), fill=COLOR_TEAL, anchor="lm")

    _dibujar_pie(d2, f_extra, f_semi, 2, 6)
    p2 = salida_carrusel / "slide_02_enunciado.png"
    im2.convert("RGB").save(p2, quality=95)
    rutas.append(p2)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 3: DESARROLLO FORMAL PASO A PASO
    # ──────────────────────────────────────────────────────────────────────────
    im3, d3 = _crear_lienzo_base()
    _dibujar_cabecera(im3, d3, f_extra, f_semi, "DESARROLLO FORMAL · PASO A PASO", "PAUTA COMPLETA")

    d3.text((75, 185), "03 // PROCEDIMIENTO RIGUROSO", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d3.text((75, 240), "RESOLUCIÓN EN 3 PASOS", font=f_black(48), fill=COLOR_DARK, anchor="lm")

    # Bloques de pasos limpios
    pasos_datos = guion.pasos[:3] if guion.pasos else []
    y_paso = 305
    for i, p in enumerate(pasos_datos, 1):
        d3.rounded_rectangle([75, y_paso, ANCHO - 75, y_paso + 210], radius=14, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
        d3.rounded_rectangle([75, y_paso, 82, y_paso + 210], radius=4, fill=COLOR_TEAL)

        titulo_paso = (p.nota or f"OPERACIÓN {i}").upper()[:40]
        d3.text((105, y_paso + 32), f"PASO {i} · {titulo_paso}", font=f_extra(16), fill=COLOR_TEAL, anchor="lm")
        tex_clean = _limpiar_tex(p.tex or "")
        d3.text((105, y_paso + 85), tex_clean[:38], font=f_extra(30), fill=COLOR_DARK, anchor="lm")
        voz_clean = p.voz[:65] if p.voz else "Aplica la propiedad con máxima prolijidad sin saltarte signos."
        d3.text((105, y_paso + 145), f"• {voz_clean}", font=f_med(18), fill=COLOR_MUTED, anchor="lm")

        y_paso += 235

    # Conclusión
    d3.rounded_rectangle([75, 1025, ANCHO - 75, 1175], radius=14, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 80), width=1)
    d3.text((105, 1060), "★  SOLUCIÓN VERIFICADA", font=f_extra(17), fill=COLOR_TEAL, anchor="lm")
    res_final = _limpiar_tex(guion.resultado.texto or guion.resultado.tex or "Resultado Oficial")
    d3.text((105, 1110), f"Resultado: {res_final[:48]}", font=f_black(28), fill=COLOR_DARK, anchor="lm")

    _dibujar_pie(d3, f_extra, f_semi, 3, 6)
    p3 = salida_carrusel / "slide_03_desarrollo.png"
    im3.convert("RGB").save(p3, quality=95)
    rutas.append(p3)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 4: MÉTODO DE DESCARTE DE ALTERNATIVAS (DEMRE)
    # ──────────────────────────────────────────────────────────────────────────
    im4, d4 = _crear_lienzo_base()
    _dibujar_cabecera(im4, d4, f_extra, f_semi, "TÉCNICAS DE MARCADO RÁPIDO · DEMRE", "DESCARTE")

    d4.text((75, 185), "04 // ANÁLISIS DE OPCIONES", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d4.text((75, 240), "CÓMO DESCARTAR EN 15s", font=f_black(48), fill=COLOR_DARK, anchor="lm")

    opciones = [
        ("A", "Opción Trampa 1", "Error común al sumar en vez de restar.", False),
        ("B", "Opción Trampa 2", "Inversión de signos en el denominador.", False),
        ("C", "OPCIÓN CORRECTA", "Resultado que cumple con la definición formal.", True),
        ("D", "Opción Distractora", "Resultado obtenido si olvidas el factor cuadrático.", False),
    ]

    y_op = 310
    for letra, titulo_op, desc_op, es_correcta in opciones:
        if es_correcta:
            d4.rounded_rectangle([75, y_op, ANCHO - 75, y_op + 140], radius=14, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 120), width=2)
            d4.rounded_rectangle([75, y_op, 82, y_op + 140], radius=4, fill=COLOR_TEAL)
            d4.rounded_rectangle([105, y_op + 30, 155, y_op + 80], radius=8, fill=COLOR_TEAL)
            d4.text((130, y_op + 55), letra, font=f_black(26), fill=(255, 255, 255), anchor="mm")
            d4.text((175, y_op + 45), f"{titulo_op}  (CORRECTA)", font=f_black(22), fill=COLOR_TEAL, anchor="lm")
            d4.text((175, y_op + 85), desc_op, font=f_semi(20), fill=COLOR_DARK, anchor="lm")
        else:
            d4.rounded_rectangle([75, y_op, ANCHO - 75, y_op + 120], radius=14, fill=(255, 255, 255, 200), outline=COLOR_LINE, width=1)
            d4.rounded_rectangle([105, y_op + 25, 155, y_op + 75], radius=8, fill=(241, 245, 249))
            d4.text((130, y_op + 50), letra, font=f_black(24), fill=COLOR_MUTED, anchor="mm")
            d4.text((175, y_op + 40), f"{titulo_op}  [DESCARTADA]", font=f_extra(20), fill=(220, 38, 38), anchor="lm")
            d4.text((175, y_op + 75), desc_op, font=f_med(18), fill=COLOR_MUTED, anchor="lm")
            y_op -= 15

        y_op += 150

    # Tip de descarte
    d4.rounded_rectangle([75, 960, ANCHO - 75, 1150], radius=16, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
    d4.text((105, 1000), "💡  REGLA DE ESTRATEGIA DE PRUEBA", font=f_extra(17), fill=COLOR_TEAL, anchor="lm")
    d4.text((105, 1045), "Si tienes dudas entre dos opciones, evalúa con un caso particular (x = 0 o x = 1).", font=f_med(20), fill=COLOR_DARK, anchor="lm")
    d4.text((105, 1085), "Esto descarta las alternativas falsas en segundos sin rehacer el cálculo.", font=f_semi(20), fill=COLOR_DARK, anchor="lm")

    _dibujar_pie(d4, f_extra, f_semi, 4, 6)
    p4 = salida_carrusel / "slide_04_descarte.png"
    im4.convert("RGB").save(p4, quality=95)
    rutas.append(p4)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 5: EL FORMULARIO RESUMEN DE LA UNIDAD
    # ──────────────────────────────────────────────────────────────────────────
    im5, d5 = _crear_lienzo_base()
    _dibujar_cabecera(im5, d5, f_extra, f_semi, "FORMULARIO OFICIAL · DE UN VISTAZO", "FÓRMULAS CLAVE")

    d5.text((75, 185), "05 // RESUMEN DE BOLSILLO", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d5.text((75, 240), "TEOREMAS Y FÓRMULAS", font=f_black(48), fill=COLOR_DARK, anchor="lm")

    formulas_grid = [
        ("Vértice de la Parábola", "V = ( -b / 2a , f(-b / 2a) )", "Eje de simetría en x = -b/2a"),
        ("Discriminante Cuadrático", "Δ = b² - 4ac", "Δ > 0: 2 cortes | Δ = 0: 1 corte | Δ < 0: 0 cortes"),
        ("Propiedades de Viète", "x₁ + x₂ = -b/a   ·   x₁ · x₂ = c/a", "Ahorra 3 minutos en despejes de parámetros"),
        ("Escalamiento de Medidas", "Lados × k  |  Área × k²  |  Vol × k³", "En 3D el volumen siempre escala al cubo"),
    ]

    coords = [
        (75, 305, 520, 570),
        (560, 305, ANCHO - 75, 570),
        (75, 605, 520, 870),
        (560, 605, ANCHO - 75, 870),
    ]

    for (titulo_f, cuerpo_f, nota_f), (bx0, by0, bx1, by1) in zip(formulas_grid, coords):
        d5.rounded_rectangle([bx0, by0, bx1, by1], radius=14, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
        d5.rounded_rectangle([bx0, by0, bx0 + 6, by1], radius=2, fill=COLOR_TEAL)
        d5.text((bx0 + 20, by0 + 35), titulo_f, font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
        
        # Fórmula
        d5.text((bx0 + 20, by0 + 100), cuerpo_f[:26], font=f_black(22), fill=COLOR_DARK, anchor="lm")
        if len(cuerpo_f) > 26:
            d5.text((bx0 + 20, by0 + 135), cuerpo_f[26:52], font=f_black(20), fill=COLOR_DARK, anchor="lm")
            
        d5.line([(bx0 + 20, by1 - 50), (bx1 - 20, by1 - 50)], fill=COLOR_LINE, width=1)
        d5.text((bx0 + 20, by1 - 25), f"• {nota_f[:32]}", font=f_semi(14), fill=COLOR_MUTED, anchor="lm")

    # Banner inferior
    d5.rounded_rectangle([75, 930, ANCHO - 75, 1160], radius=16, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 90), width=1)
    d5.text((105, 970), "📥  PDF IMPRIMIBLE EN ALTA RESOLUCIÓN", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d5.text((105, 1020), "Este formulario completo está formateado en hoja A4 listo para imprimir.", font=f_semi(22), fill=COLOR_DARK, anchor="lm")
    d5.text((105, 1065), "Desliza a la última lámina para recibirlo en tus mensajes de Instagram.", font=f_med(20), fill=COLOR_DARK, anchor="lm")

    _dibujar_pie(d5, f_extra, f_semi, 5, 6)
    p5 = salida_carrusel / "slide_05_formulario.png"
    im5.convert("RGB").save(p5, quality=95)
    rutas.append(p5)

    # ──────────────────────────────────────────────────────────────────────────
    # LÁMINA 6: LLAMADO A LA ACCIÓN / LEAD MAGNET POR DM (CONVERSIÓN DIRECTA)
    # ──────────────────────────────────────────────────────────────────────────
    im6, d6 = _crear_lienzo_base()
    _dibujar_cabecera(im6, d6, f_extra, f_semi, "TU PROFE PARTICULAR DE INGENIERÍA", "DESCARGA GRATIS")

    d6.text((75, 185), "06 // LLAMADO A LA ACCIÓN", font=f_extra(18), fill=COLOR_TEAL, anchor="lm")
    d6.text((75, 240), "¿QUIERES EL PDF IMPRIMIBLE?", font=f_black(46), fill=COLOR_DARK, anchor="lm")

    # Gran tarjeta blanca minimalista con acentos Teal
    d6.rounded_rectangle([75, 305, ANCHO - 75, 780], radius=20, fill=(255, 255, 255, 250), outline=COLOR_LINE, width=1)
    d6.rounded_rectangle([75, 305, 84, 780], radius=4, fill=COLOR_TEAL)

    d6.text((ANCHO // 2, 360), "PASO ÚNICO PARA RECIBIRLO EN TU MENSAJERÍA:", font=f_extra(20), fill=COLOR_MUTED, anchor="mm")

    # Caja interactiva para DM
    d6.rounded_rectangle([200, 410, ANCHO - 200, 520], radius=18, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 140), width=2)
    d6.text((ANCHO // 2, 450), "Escribe por mensaje interno la palabra clave:", font=f_semi(20), fill=COLOR_DARK, anchor="mm")
    d6.text((ANCHO // 2, 485), "«FORMULARIO»", font=f_black(38), fill=COLOR_TEAL, anchor="mm")

    d6.text((ANCHO // 2, 570), "📥 Te lo envío automáticamente a tus mensajes privados de Instagram.", font=f_semi(22), fill=COLOR_DARK, anchor="mm")
    d6.text((ANCHO // 2, 615), "🎯 Incluye los 15 ejercicios más repetidos del DEMRE explicados paso a paso.", font=f_med(20), fill=COLOR_MUTED, anchor="mm")
    d6.text((ANCHO // 2, 660), "📄 Formato vectorizado de alta resolución optimizado para hoja A4.", font=f_med(20), fill=COLOR_MUTED, anchor="mm")

    # Tarjeta de Clases Particulares 1 a 1 ($18.000 / hr)
    d6.rounded_rectangle([75, 820, ANCHO - 75, 1150], radius=20, fill=(23, 34, 40, 255))
    d6.rounded_rectangle([110, 855, 410, 895], radius=12, fill=COLOR_TEAL)
    d6.text((260, 875), "CLASES 1 A 1 · PAES 2026", font=f_extra(15), fill=(255, 255, 255), anchor="mm")

    d6.text((110, 935), "PREPARA TU PAES M1/M2 CON MATÍAS", font=f_black(28), fill=(255, 255, 255), anchor="lm")
    d6.text((110, 980), "Clases personalizadas online para todo Chile y presencial en RM.", font=f_semi(21), fill=(203, 213, 225), anchor="lm")
    d6.text((110, 1025), "Valor: $18.000 / hora · Método de ingeniería para asegurar sobre 850 puntos.", font=f_extra(21), fill=(45, 212, 191), anchor="lm")
    d6.text((110, 1080), "Escribe «CLASES» por mensaje interno para evaluar tu nivel y coordinar horario.", font=f_med(19), fill=(148, 163, 184), anchor="lm")

    _dibujar_pie(d6, f_extra, f_semi, 6, 6)
    p6 = salida_carrusel / "slide_06_cta_dm.png"
    im6.convert("RGB").save(p6, quality=95)
    rutas.append(p6)

    return rutas


def crear_formulario_pdf(carpeta: Path, guion: Guion) -> Path:
    """Genera el PDF imprimible (A4 / Carta) con estética de ingeniería y logo de marca."""
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)
    f_med = lambda sz: ImageFont.truetype(f["med"], sz)
    f_caveat = lambda sz: ImageFont.truetype(f["caveat"], sz)

    # A4 a 150 DPI: 1240 x 1754
    W_A4, H_A4 = 1240, 1754
    im = Image.new("RGBA", (W_A4, H_A4), COLOR_BG)
    d = ImageDraw.Draw(im)

    # Borde exterior de plano de ingeniería
    d.rectangle([35, 35, W_A4 - 35, H_A4 - 35], outline=COLOR_TEAL, width=2)
    d.rectangle([42, 42, W_A4 - 42, H_A4 - 42], outline=COLOR_LINE, width=1)

    # Cabecera con Logo
    logo = _logo_oficial(68)
    im.paste(logo, (65, 55), logo)

    d.text((150, 75), "TU PROFE INDUSTRIAL", font=f_extra(24), fill=COLOR_DARK, anchor="lm")
    d.text((150, 105), "HOJA MAESTRA DE BOLSILLO · PAES M1/M2 Y ÁLGEBRA UNIVERSITARIA", font=f_semi(15), fill=COLOR_MUTED, anchor="lm")

    # Pill
    d.rounded_rectangle([W_A4 - 320, 68, W_A4 - 65, 110], radius=18, fill=COLOR_TEAL_TINT, outline=(8, 118, 117, 100), width=1)
    d.text((W_A4 - 192, 89), "PAUTA DEMRE OFICIAL", font=f_extra(15), fill=COLOR_TEAL, anchor="mm")

    d.line([(65, 140), (W_A4 - 65, 140)], fill=COLOR_LINE, width=2)

    # Título Principal
    d.text((W_A4 // 2, 185), "FORMULARIO MAESTRO DE INGENIERÍA", font=f_black(38), fill=COLOR_DARK, anchor="mm")
    d.text((W_A4 // 2, 230), "Eje de Álgebra, Funciones y Geometría · Guía Oficial Imprimible", font=f_semi(21), fill=COLOR_MUTED, anchor="mm")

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
        d.rounded_rectangle([65, y_top, W_A4 - 65, y_top + 265], radius=14, fill=(255, 255, 255, 240), outline=COLOR_LINE, width=1)
        # Barra lateral izquierda Teal
        d.rounded_rectangle([65, y_top, 72, y_top + 265], radius=3, fill=COLOR_TEAL)
        
        # Título de sección
        d.text((95, y_top + 32), titulo, font=f_extra(20), fill=COLOR_TEAL, anchor="lm")
        d.line([(95, y_top + 55), (W_A4 - 95, y_top + 55)], fill=COLOR_LINE, width=1)

        y_it = y_top + 80
        for etiqueta, formula in items:
            d.text((95, y_it), etiqueta, font=f_med(18), fill=COLOR_MUTED, anchor="lm")
            d.text((450, y_it), formula, font=f_black(20), fill=COLOR_DARK, anchor="lm")
            y_it += 35

        # Nota al pie
        d.line([(95, y_top + 225), (W_A4 - 95, y_top + 225)], fill=COLOR_LINE, width=1)
        d.text((95, y_top + 245), f"✍️ {nota_pie}", font=f_semi(16), fill=COLOR_TEAL, anchor="lm")

        y_top += 295

    # Footer Box (Clases y Conversión)
    f_box_y = y_top + 10
    d.rounded_rectangle([65, f_box_y, W_A4 - 65, H_A4 - 65], radius=16, fill=COLOR_DARK)
    d.text((W_A4 // 2, f_box_y + 40), "🎓 PREPARA TU PAES M1/M2 CON TU PROFE PARTICULAR", font=f_black(22), fill=(255, 255, 255), anchor="mm")
    d.text((W_A4 // 2, f_box_y + 80), "Clases personalizadas 1 a 1 online para todo Chile y presencial en RM · $18.000 / hora", font=f_semi(19), fill=(45, 212, 191), anchor="mm")
    d.text((W_A4 // 2, f_box_y + 120), "Contacto directo: Escríbeme «CLASES» por Instagram @tuprofeindustrial", font=f_extra(18), fill=(203, 213, 225), anchor="mm")

    pdf_destino = carpeta / "formulario_oficial_paes_m1.pdf"
    png_destino = carpeta / "formulario_oficial_paes_m1.png"

    rgb_im = im.convert("RGB")
    rgb_im.save(pdf_destino, "PDF", resolution=150.0)
    rgb_im.save(png_destino, quality=95)

    return pdf_destino
