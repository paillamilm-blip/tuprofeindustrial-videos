"""Generador de historias para Instagram y TikTok en formato vertical (1080×1920).

Calibrado con el Estándar Algorítmico 2026:
- Zonas seguras oficiales de Meta: 14% superior (270 px) libre, 35% inferior (670 px) libre de botones/texto.
- Margen lateral del 6% (~65 px).
- Ventana activa de contenido: Y de 280 px a 1250 px.
- Ergonomía del pulgar para stickers y botones: Y de 900 px a 1180 px.
- Secuencia de conversión de 2 marcos:
  1. ``historia_01_encuesta.png``: Reto interactivo con opciones A y B para el sticker de encuesta.
  2. ``historia_02_clases.png``: Tarjeta moderna de llamado a la acción para clases particulares PAES.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from .entorno import raiz_proyecto
from .guion import Guion
from .portada import inferir_paleta, PALETAS

ANCHO = 1080
ALTO = 1920


def _fuentes() -> dict[str, str]:
    carpeta = raiz_proyecto() / "src" / "tpi_videos" / "assets" / "fuentes"
    return {
        "black": str(carpeta / "Montserrat-Black.ttf"),
        "extra": str(carpeta / "Montserrat-ExtraBold.ttf"),
        "semi": str(carpeta / "Montserrat-SemiBold.ttf"),
        "med": str(carpeta / "Montserrat-Medium.ttf"),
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


def _pegar_emoji(base_img: Image.Image, emoji_img: Image.Image, x: int | float, y: int | float) -> None:
    base_img.paste(emoji_img, (int(x), int(y)), emoji_img)


def _fondo_base(paleta: dict[str, Any]) -> Image.Image:
    fondos = raiz_proyecto() / "src" / "tpi_videos" / "assets" / "fondos"
    nombre_bg = paleta.get("fondo", "plano_noche.png")
    ruta_bg = fondos / (nombre_bg if nombre_bg.endswith(".png") else nombre_bg + ".png")
    if not ruta_bg.exists():
        ruta_bg = fondos / "plano_noche.png"
    bg = Image.open(ruta_bg).convert("RGBA")

    nombre_vin = paleta.get("vineta", "vineta_cine.png")
    ruta_vin = fondos / (nombre_vin if nombre_vin.endswith(".png") else nombre_vin + ".png")
    if ruta_vin.exists():
        vineta = Image.open(ruta_vin).convert("RGBA")
        return Image.blend(bg, vineta, paleta.get("blend", 0.45))
    return bg


def _rect_con_sombra(
    draw: ImageDraw.ImageDraw,
    box: list[int | float],
    radius: int,
    fill: tuple[int, ...],
    outline: tuple[int, ...] | None = None,
    width: int = 1,
    shadow_offset: tuple[int, int] = (0, 8),
    shadow_color: tuple[int, int, int, int] = (0, 0, 0, 140),
) -> None:
    x0, y0, x1, y1 = box
    sx, sy = shadow_offset
    draw.rounded_rectangle([x0 + sx, y0 + sy, x1 + sx, y1 + sy], radius=radius, fill=shadow_color)
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _contexto_clases(guion: Guion) -> dict[str, Any]:
    """Genera titular y argumentos de conversión adaptados a la materia y tema del video."""
    texto_total = f"{guion.titulo} {guion.gancho.texto} {guion.enunciado.texto}".lower()
    es_nocturno = "noche" in (guion.tema or "").lower() or "nocturno" in guion.titulo.lower() or "fractal" in texto_total

    if "tiempo" in texto_total or "45" in texto_total or "estrategia" in texto_total or "trampas" in texto_total:
        return {
            "t1": "¿TE FALTA TIEMPO",
            "t2": "EN LOS ENSAYOS?",
            "items": [
                ("objetivo.png", "Ingeniería de Tiempos PAES", "Regla de los 45s y técnica de descarte en 15 segundos."),
                ("idea.png", "Modalidad Online en vivo (Todo Chile)", "Pizarra digital interactiva y clases grabadas."),
                ("alerta.png", "Presencial en toda la RM", "A domicilio o lugar a convenir con horarios a tu ritmo."),
                ("cien.png", "Control de ansiedad y estrategia", "Llega con seguridad total al día de la prueba."),
            ]
        }
    if any(k in texto_total for k in ["geometría", "geometria", "volumen", "cono", "cilindro", "arista", "cubo", "triángulo", "pitágoras"]):
        return {
            "t1": "¿GEOMETRÍA Y VOLUMEN",
            "t2": "TE QUITAN PUNTOS?",
            "items": [
                ("objetivo.png", "Geometría sin fórmulas de memoria", "Visualización espacial 3D y deducción lógica inmediata."),
                ("idea.png", "Modalidad Online en vivo (Todo Chile)", "Pizarra digital interactiva y clases grabadas."),
                ("alerta.png", "Presencial en toda la RM", "A domicilio o lugar a convenir con horarios a tu ritmo."),
                ("cien.png", "Ensayos reales y resolución guiada", "Aprende los patrones que el DEMRE repite siempre."),
            ]
        }
    if any(k in texto_total for k in ["función", "funcion", "parábola", "parabola", "vértice", "vertice", "álgebra", "algebra", "inecuación", "viète"]):
        return {
            "t1": "¿TE CUESTA ÁLGEBRA",
            "t2": "Y FUNCIONES PAES?",
            "items": [
                ("objetivo.png", "Asegura Álgebra y Funciones M1", "Domina cuadráticas, inecuaciones y modelamiento."),
                ("idea.png", "Modalidad Online en vivo (Todo Chile)", "Pizarra digital interactiva y clases grabadas."),
                ("alerta.png", "Presencial en toda la RM", "A domicilio o lugar a convenir con horarios a tu ritmo."),
                ("cien.png", "Ensayos reales y resolución guiada", "Descartes rápidos para no perder tiempo DEMRE."),
            ]
        }
    if any(k in texto_total for k in ["porcentaje", "fracción", "fracciones", "potencia", "raíz", "raices"]):
        return {
            "t1": "¿CAES EN TRAMPAS",
            "t2": "DE NÚMEROS Y BASES?",
            "items": [
                ("objetivo.png", "Bases sólidas para 800+ puntos", "Porcentajes inversos, potencias y raíces sin caer."),
                ("idea.png", "Modalidad Online en vivo (Todo Chile)", "Pizarra digital interactiva y clases grabadas."),
                ("alerta.png", "Presencial en toda la RM", "A domicilio o lugar a convenir con horarios a tu ritmo."),
                ("cien.png", "Ensayos reales y resolución guiada", "Resolución paso a paso y diagnóstico continuo."),
            ]
        }
    if es_nocturno:
        return {
            "t1": "¿PREPARAS PAES M2",
            "t2": "PARA INGENIERÍA?",
            "items": [
                ("objetivo.png", "Especialización PAES M1 y M2", "Profundidad analítica y rigor matemático real."),
                ("idea.png", "Modalidad Online en vivo (Todo Chile)", "Pizarra digital interactiva y clases grabadas."),
                ("alerta.png", "Presencial en toda la RM", "A domicilio o lugar a convenir con horarios a tu ritmo."),
                ("cien.png", "Tutoría de alto rendimiento", "Enfocado en carreras STEM e Ingeniería."),
            ]
        }
    return {
        "t1": "¿BUSCAS 800+ EN",
        "t2": "MATEMÁTICA PAES?",
        "items": [
            ("objetivo.png", "Método enfocado en trampas PAES", "Aprende los atajos y patrones que el DEMRE repite."),
            ("idea.png", "Modalidad Online en vivo (Todo Chile)", "Pizarra digital interactiva y clases grabadas."),
            ("alerta.png", "Presencial en toda la RM", "A domicilio o lugar a convenir con horarios a tu ritmo."),
            ("cien.png", "Ensayos reales y resolución guiada", "Resolución paso a paso y diagnóstico continuo."),
        ]
    }


def crear_historia_encuesta(guion: Guion, destino: Path) -> Path:
    """Genera la historia 1: Reto / Encuesta sincronizada con la paleta de color del video."""
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)

    # 1. Determinar paleta del diseño del contenido
    nombre_paleta = inferir_paleta(guion)
    paleta = PALETAS.get(nombre_paleta, PALETAS["cian"])

    # 2. Fondo base y resplandor
    img = _fondo_base(paleta)
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    glow_color = paleta.get("glow", (56, 189, 248, 50))
    ImageDraw.Draw(glow).ellipse([180, 480, 900, 1100], fill=glow_color)
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(80)))

    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    cfg = guion.historias.encuesta if guion.historias and guion.historias.encuesta else None
    es_paes = "paes" in guion.titulo.lower() or (guion.nivel and "paes" in guion.nivel.lower())

    # 3. Badge superior e indicador de secuencia (dentro de zona segura Y >= 280)
    badge_txt = cfg.badge if cfg and cfg.badge else ("RETO PAES M1" if es_paes else f"RETO {guion.materia.upper()}")
    f_b = f_extra(30)
    bbox = f_b.getbbox(badge_txt)
    tw = bbox[2] - bbox[0]
    total_w = tw + 40 + 16
    bx0 = 540 - total_w // 2
    bx1 = 540 + total_w // 2

    _rect_con_sombra(
        d,
        [bx0 - 20, 285, bx1 + 20, 345],
        radius=25,
        fill=paleta.get("badge_fill", (245, 158, 11, 245)),
        shadow_color=(0, 0, 0, 100),
    )
    d.text((bx0 + 36, 315), badge_txt, font=f_b, fill=(15, 23, 42), anchor="lm")
    d.text((980, 315), "1 / 2", font=f_extra(24), fill=(148, 163, 184), anchor="rm")

    # 4. Titular Gancho
    if cfg and cfg.titulo:
        t_l1, t_l2 = (cfg.titulo.split("\n") + [""])[:2]
    elif "20%" in guion.gancho.texto or "porcentaje" in guion.titulo.lower():
        t_l1 = "¿CAERÍAS EN LA TRAMPA"
        t_l2 = "DE LOS PORCENTAJES?"
    else:
        t_l1 = "¿SABRÍAS RESOLVER"
        t_l2 = "ESTE PROBLEMA?"

    tit_color_l2 = paleta.get("titular_l2_fill", (250, 204, 21))
    d.text((540, 400), t_l1, font=f_black(50), fill=(255, 255, 255), anchor="mm")
    if t_l2:
        d.text((540, 465), t_l2, font=f_black(50), fill=tit_color_l2, anchor="mm")

    # 5. Tarjeta del Problema (Y: 515 a 785)
    box_border = paleta.get("box_border", (56, 189, 248, 180))
    box_fill = paleta.get("box_fill", (15, 23, 42, 240))
    _rect_con_sombra(
        d,
        [80, 515, 1000, 785],
        radius=24,
        fill=box_fill,
        outline=box_border,
        width=2,
    )
    if cfg and cfg.pregunta:
        lineas_p = [lp.strip() for lp in cfg.pregunta.split("\n") if lp.strip()]
        y_p = 575 if len(lineas_p) >= 3 else 620
        for lp in lineas_p:
            d.text((540, y_p), lp, font=f_extra(38 if len(lp) < 28 else 32), fill=(241, 245, 249), anchor="mm")
            y_p += 55
        has_steps_icons = False
    elif "20%" in guion.gancho.texto or "porcentaje" in guion.titulo.lower():
        d.text((540, 575), "Un producto cuesta $100:", font=f_extra(38), fill=(241, 245, 249), anchor="mm")
        d.text((370, 640), "1. Baja un 20%", font=f_semi(34), fill=(203, 213, 225), anchor="lm")
        d.text((370, 695), "2. Luego sube un 20%", font=f_semi(34), fill=(203, 213, 225), anchor="lm")
        d.text((540, 750), "¿Cuál es su precio final?", font=f_extra(36), fill=tit_color_l2, anchor="mm")
        has_steps_icons = True
    else:
        enunc = guion.enunciado.texto
        if len(enunc) > 85:
            enunc = enunc[:82] + "…"
        d.text((540, 600), "Enunciado oficial DEMRE:", font=f_extra(32), fill=(148, 163, 184), anchor="mm")
        d.text((540, 675), enunc, font=f_semi(32), fill=(241, 245, 249), anchor="mm")
        has_steps_icons = False

    # 6. Opciones A y B armonizadas con el tema (Y: 820 a 1040)
    if cfg and cfg.opcion_a and cfg.opcion_b:
        op_a = cfg.opcion_a
        op_b = cfg.opcion_b
    elif any(p.error for p in guion.pasos):
        paso_err = next(p for p in guion.pasos if p.error)
        err_tex = re.sub(r"\\[a-zA-Z]+", "", paso_err.tex or "").replace("{", "").replace("}", "").strip()
        if "=" in err_tex:
            err_tex = err_tex.split("=")[-1].strip()
        res_tex = re.sub(r"\\[a-zA-Z]+", "", guion.resultado.tex or "").replace("{", "").replace("}", "").strip()
        if "=" in res_tex:
            res_tex = res_tex.split("=")[-1].strip()
        op_a = f"{err_tex}  («La trampa clásica»)"
        op_b = f"{res_tex}  («Resultado correcto»)"
    elif "20%" in guion.gancho.texto or "porcentaje" in guion.titulo.lower():
        op_a = "$100  («Vuelve al inicio»)"
        op_b = "$96  («Pierde 4 pesos»)"
    else:
        op_a = "Opción A (Resultado 1)"
        op_b = "Opción B (Resultado 2)"

    # Bordes temáticos para las opciones:
    es_error = nombre_paleta == "rojo" or "error" in (guion.tema or "").lower()
    borde_a = (239, 68, 68, 220) if es_error else box_border
    borde_b = (16, 185, 129, 220) if es_error else paleta.get("flecha_color", (56, 189, 248, 200))
    color_letra_a = (239, 68, 68) if es_error else tit_color_l2
    color_letra_b = (16, 185, 129) if es_error else (56, 189, 248)

    op_a = re.sub(r"[\U00010000-\U0010ffff]", "", op_a).strip()
    op_b = re.sub(r"[\U00010000-\U0010ffff]", "", op_b).strip()

    _rect_con_sombra(
        d,
        [80, 825, 1000, 925],
        radius=20,
        fill=(30, 41, 59, 235),
        outline=borde_a,
        width=2,
    )
    d.text((150, 875), "A)", font=f_black(40), fill=color_letra_a, anchor="mm")
    d.text((540, 875), op_a, font=f_extra(34), fill=(255, 255, 255), anchor="mm")

    _rect_con_sombra(
        d,
        [80, 945, 1000, 1045],
        radius=20,
        fill=(30, 41, 59, 235),
        outline=borde_b,
        width=2,
    )
    d.text((150, 995), "B)", font=f_black(40), fill=color_letra_b, anchor="mm")
    d.text((540, 995), op_b, font=f_extra(34), fill=(255, 255, 255), anchor="mm")

    # 7. Guía para el sticker interactivo (Y: 1085 a 1150)
    es_motivacional = any(k in guion.titulo.lower() for k in ("mensaje", "ritual", "calma", "confía", "confia"))
    sub_poll = (
        "Tu esfuerzo de todo el año ya está hecho"
        if es_motivacional
        else "Más del 80% responde mal... ¿y tú?"
    )
    pie_poll = (
        "@tuprofeindustrial · Mensaje completo en el Reel de hoy"
        if es_motivacional
        else "@tuprofeindustrial · Solución completa en el Reel de hoy"
    )
    d.text((540, 1090), ">> VOTA EN EL STICKER CON TU PULGAR <<", font=f_black(30), fill=tit_color_l2, anchor="mm")
    d.text((540, 1135), sub_poll, font=f_semi(27), fill=(148, 163, 184), anchor="mm")

    # 8. Footer dentro de zona segura (Y <= 1220)
    d.text((540, 1205), pie_poll, font=f_extra(24), fill=(100, 116, 139), anchor="mm")

    img_comp = Image.alpha_composite(img, ov)
    emoji_badge_nombre = paleta.get("badge_emoji", "cerebro.png")
    _pegar_emoji(img_comp, _cargar_emoji(emoji_badge_nombre, 38), bx0 - 5, 295)
    if has_steps_icons:
        _pegar_emoji(img_comp, _cargar_emoji("baja.png", 36), 310, 625)
        _pegar_emoji(img_comp, _cargar_emoji("sube.png", 36), 310, 680)

    destino.parent.mkdir(parents=True, exist_ok=True)
    img_comp.convert("RGB").save(destino, quality=95)
    return destino


def crear_historia_clases(guion: Guion, destino: Path) -> Path:
    """Genera la historia 2: Tarjeta de llamado a clases contextualizada al tema del video y con paleta armónica."""
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)

    # 1. Determinar paleta del diseño del contenido
    nombre_paleta = inferir_paleta(guion)
    paleta = PALETAS.get(nombre_paleta, PALETAS["cian"])
    ctx = _contexto_clases(guion)

    # 2. Fondo base y resplandor
    img = _fondo_base(paleta)
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    glow_color = paleta.get("glow", (245, 158, 11, 40))
    ImageDraw.Draw(glow).ellipse([180, 480, 900, 1100], fill=glow_color)
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(80)))

    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # 3. Badge e indicador de secuencia (Y >= 280)
    badge_txt = "ADMISIÓN PAES 2027"
    f_b = f_extra(30)
    bbox = f_b.getbbox(badge_txt)
    tw = bbox[2] - bbox[0]
    total_w = tw + 40 + 16
    bx0 = 540 - total_w // 2
    bx1 = 540 + total_w // 2

    badge_fill = paleta.get("badge_fill", (56, 189, 248, 245))
    _rect_con_sombra(
        d,
        [bx0 - 20, 285, bx1 + 20, 345],
        radius=25,
        fill=badge_fill,
        shadow_color=(0, 0, 0, 100),
    )
    d.text((bx0 + 36, 315), badge_txt, font=f_b, fill=(15, 23, 42), anchor="lm")
    d.text((980, 315), "2 / 2", font=f_extra(24), fill=(148, 163, 184), anchor="rm")

    # 4. Titular Contextualizado
    tit_color_l2 = paleta.get("titular_l2_fill", (250, 204, 21))
    d.text((540, 400), ctx["t1"], font=f_black(52), fill=(255, 255, 255), anchor="mm")
    d.text((540, 465), ctx["t2"], font=f_black(52), fill=tit_color_l2, anchor="mm")

    # 5. Tarjeta de Beneficios contextualizada (Y: 515 a 890)
    box_border = paleta.get("box_border", (245, 158, 11, 180))
    box_fill = paleta.get("box_fill", (15, 23, 42, 240))
    _rect_con_sombra(
        d,
        [80, 515, 1000, 890],
        radius=24,
        fill=box_fill,
        outline=box_border,
        width=2,
    )

    y_pos = 575
    for _, tit, sub in ctx["items"]:
        d.text((200, y_pos - 12), tit, font=f_extra(29), fill=(241, 245, 249), anchor="lm")
        d.text((200, y_pos + 22), sub, font=f_semi(23), fill=(148, 163, 184), anchor="lm")
        y_pos += 85

    # 6. Botón de Acción tipo Sticker DM en zona del pulgar (Y: 925 a 1085)
    btn_txt = "RESPONDE «PAES» A ESTA HISTORIA"
    f_btn = f_black(32)
    bbox_btn = f_btn.getbbox(btn_txt)
    w_btn = bbox_btn[2] - bbox_btn[0]
    total_btn = w_btn + 40 + 16
    btn_x0 = 540 - total_btn // 2

    btn_color = paleta.get("badge_fill", (245, 158, 11, 255))
    _rect_con_sombra(
        d,
        [80, 930, 1000, 1090],
        radius=24,
        fill=btn_color,
        shadow_color=(0, 0, 0, 140),
    )
    d.text((btn_x0 + 36, 985), btn_txt, font=f_btn, fill=(15, 23, 42), anchor="lm")
    d.text((540, 1045), "y coordinamos tu primera tutoría y diagnóstico", font=f_extra(27), fill=(15, 23, 42), anchor="mm")

    # 7. Footer institucional dentro de zona segura (Y <= 1220)
    d.text((540, 1150), "@tuprofeindustrial · Cupos limitados para este mes", font=f_extra(25), fill=(100, 116, 139), anchor="mm")
    d.text((540, 1195), "Tutorías personalizadas 1 a 1 · $20.000 / hora", font=f_semi(23), fill=(148, 163, 184), anchor="mm")

    img_comp = Image.alpha_composite(img, ov)
    _pegar_emoji(img_comp, _cargar_emoji("cohete.png", 38), bx0 - 5, 295)

    y_ico = 555
    for ico_name, _, _ in ctx["items"]:
        _pegar_emoji(img_comp, _cargar_emoji(ico_name, 40), 130, y_ico)
        y_ico += 85

    _pegar_emoji(img_comp, _cargar_emoji("rayo.png", 38), btn_x0 - 5, 965)

    destino.parent.mkdir(parents=True, exist_ok=True)
    img_comp.convert("RGB").save(destino, quality=95)
    return destino


def crear_historias(carpeta: Path, guion: Guion) -> dict[str, Path]:
    """Crea ambas historias para el video y devuelve sus rutas."""
    encuesta = carpeta / "historia_01_encuesta.png"
    clases = carpeta / "historia_02_clases.png"
    crear_historia_encuesta(guion, encuesta)
    crear_historia_clases(guion, clases)
    return {"encuesta": encuesta, "clases": clases}


def crear_hoja_completa_historias(carpeta_historias: Path, salida_jpg: Path) -> Path | None:
    """Genera una hoja de contactos con todas las historias (9:16) en un mosaico horizontal."""
    archivos = sorted(list(carpeta_historias.glob("*.png")))
    if not archivos:
        return None

    cant = len(archivos)
    cols = cant
    filas = 1

    scale = 0.25  # 270 x 480 px por historia
    w_thumb = int(ANCHO * scale)
    h_thumb = int(ALTO * scale)
    gap = 24
    margen = 40

    total_w = cols * w_thumb + (cols - 1) * gap + 2 * margen
    total_h = h_thumb + 2 * margen + 70

    canvas = Image.new("RGB", (total_w, total_h), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f = _fuentes()
    f_tit = ImageFont.truetype(f["extra"], 28)
    f_sub = ImageFont.truetype(f["semi"], 20)

    for i, path_img in enumerate(archivos):
        im = Image.open(path_img).convert("RGB")
        im_thumb = im.resize((w_thumb, h_thumb), Image.Resampling.LANCZOS)
        x = margen + i * (w_thumb + gap)
        y = margen + 60
        canvas.paste(im_thumb, (x, y))

        draw.rounded_rectangle([x, y, x + w_thumb, y + h_thumb], radius=8, outline=(71, 85, 105), width=2)
        nombre_limpio = path_img.stem.replace("jueves-", "").replace("historia-", "")
        draw.text((x + w_thumb // 2, y + h_thumb + 25), nombre_limpio, font=f_sub, fill=(203, 213, 225), anchor="mm")

    draw.text((total_w // 2, 35), "HISTORIAS INTERACTIVAS PAES 2027 · SECUENCIA DE CONVERSIÓN", font=f_tit, fill=(255, 255, 255), anchor="mm")
    salida_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(salida_jpg, quality=92)
    return salida_jpg

    """Genera una hoja de contactos con todas las historias (9:16) en un mosaico horizontal."""
    archivos = sorted(list(carpeta_historias.glob("*.png")))
    if not archivos:
        return None

    n = len(archivos)
    w_orig, h_orig = 1080, 1920
    # Redimensionar cada historia para la hoja de contactos
    scale = 0.25  # 270 x 480 px por historia
    w_thumb = int(w_orig * scale)
    h_thumb = int(h_orig * scale)
    pad = 20

    ancho_total = n * w_thumb + (n + 1) * pad
    alto_total = h_thumb + pad * 2 + 50

    mosaico = Image.new("RGB", (ancho_total, alto_total), (15, 23, 42))
    d = ImageDraw.Draw(mosaico)
    f = _fuentes()
    f_extra = ImageFont.truetype(f["extra"], 20)

    for idx, path_img in enumerate(archivos):
        im = Image.open(path_img).convert("RGB")
        im_thumb = im.resize((w_thumb, h_thumb), Image.Resampling.LANCZOS)
        x = pad + idx * (w_thumb + pad)
        y = pad
        mosaico.paste(im_thumb, (x, y))
        # Etiqueta
        nombre_limpio = path_img.stem.replace("jueves-", "").replace("historia-", "")
        d.text((x + w_thumb // 2, y + h_thumb + 25), nombre_limpio, font=f_extra, fill=(148, 163, 184), anchor="mm")

    salida_jpg.parent.mkdir(parents=True, exist_ok=True)
    mosaico.save(salida_jpg, quality=90)
    return salida_jpg
