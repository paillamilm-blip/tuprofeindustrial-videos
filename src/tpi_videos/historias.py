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
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from .entorno import raiz_proyecto
from .guion import Guion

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
    ruta = _emojis_dir() / nombre
    if ruta.exists():
        im = Image.open(ruta).convert("RGBA")
        return im.resize((tamano, tamano), Image.Resampling.LANCZOS)
    return Image.new("RGBA", (tamano, tamano), (0, 0, 0, 0))


def _pegar_emoji(base_img: Image.Image, emoji_img: Image.Image, x: int | float, y: int | float) -> None:
    base_img.paste(emoji_img, (int(x), int(y)), emoji_img)


def _fondo_base() -> Image.Image:
    fondos = raiz_proyecto() / "src" / "tpi_videos" / "assets" / "fondos"
    bg = Image.open(fondos / "plano_noche.png").convert("RGBA")
    vineta = Image.open(fondos / "vineta_cine.png").convert("RGBA")
    return Image.blend(bg, vineta, 0.45)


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


def crear_historia_encuesta(guion: Guion, destino: Path) -> Path:
    """Genera la historia 1: Reto / Encuesta respetando la zona segura 2026 (Y: 280 a 1250 px)."""
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)

    # 1. Fondo base y resplandor
    img = _fondo_base()
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([180, 480, 900, 1100], fill=(56, 189, 248, 30))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(80)))

    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    cfg = guion.historias.encuesta if guion.historias and guion.historias.encuesta else None
    es_paes = "paes" in guion.titulo.lower() or (guion.nivel and "paes" in guion.nivel.lower())

    # 2. Badge superior e indicador de secuencia (dentro de zona segura Y >= 280)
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
        fill=(245, 158, 11, 245),
        shadow_color=(0, 0, 0, 100),
    )
    d.text((bx0 + 36, 315), badge_txt, font=f_b, fill=(15, 23, 42), anchor="lm")

    # Indicador de avance de historia (disminuye abandono en marco 1)
    d.text((980, 315), "1 / 2", font=f_extra(24), fill=(148, 163, 184), anchor="rm")

    # 3. Titular Gancho
    if cfg and cfg.titulo:
        t_l1, t_l2 = (cfg.titulo.split("\n") + [""])[:2]
    elif "20%" in guion.gancho.texto or "porcentaje" in guion.titulo.lower():
        t_l1 = "¿CAERÍAS EN LA TRAMPA"
        t_l2 = "DE LOS PORCENTAJES?"
    else:
        t_l1 = "¿SABRÍAS RESOLVER"
        t_l2 = "ESTE PROBLEMA?"

    d.text((540, 400), t_l1, font=f_black(50), fill=(255, 255, 255), anchor="mm")
    if t_l2:
        d.text((540, 465), t_l2, font=f_black(50), fill=(250, 204, 21), anchor="mm")

    # 4. Tarjeta del Problema (Y: 515 a 785)
    _rect_con_sombra(
        d,
        [80, 515, 1000, 785],
        radius=24,
        fill=(15, 23, 42, 240),
        outline=(56, 189, 248, 180),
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
        d.text((540, 750), "¿Cuál es su precio final?", font=f_extra(36), fill=(56, 189, 248), anchor="mm")
        has_steps_icons = True
    else:
        enunc = guion.enunciado.texto
        if len(enunc) > 85:
            enunc = enunc[:82] + "…"
        d.text((540, 600), "Enunciado oficial DEMRE:", font=f_extra(32), fill=(148, 163, 184), anchor="mm")
        d.text((540, 675), enunc, font=f_semi(32), fill=(241, 245, 249), anchor="mm")
        has_steps_icons = False

    # 5. Opciones A y B (Zona del Pulgar Y: 820 a 1040)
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

    _rect_con_sombra(
        d,
        [80, 825, 1000, 925],
        radius=20,
        fill=(30, 41, 59, 235),
        outline=(245, 158, 11, 200),
        width=2,
    )
    d.text((150, 875), "A)", font=f_black(40), fill=(245, 158, 11), anchor="mm")
    d.text((540, 875), op_a, font=f_extra(34), fill=(255, 255, 255), anchor="mm")

    _rect_con_sombra(
        d,
        [80, 945, 1000, 1045],
        radius=20,
        fill=(30, 41, 59, 235),
        outline=(56, 189, 248, 200),
        width=2,
    )
    d.text((150, 995), "B)", font=f_black(40), fill=(56, 189, 248), anchor="mm")
    d.text((540, 995), op_b, font=f_extra(34), fill=(255, 255, 255), anchor="mm")

    # 6. Guía para el sticker interactivo (Y: 1085 a 1150)
    d.text((540, 1090), ">> VOTA EN EL STICKER CON TU PULGAR <<", font=f_black(30), fill=(250, 204, 21), anchor="mm")
    d.text((540, 1135), "Más del 80% responde mal... ¿y tú?", font=f_semi(27), fill=(148, 163, 184), anchor="mm")

    # 7. Footer dentro de zona segura (Y <= 1220)
    d.text((540, 1205), "@tuprofeindustrial · Solución completa en el Reel de hoy", font=f_extra(24), fill=(100, 116, 139), anchor="mm")

    # Margen inferior Y > 1250 se mantiene 100% libre para la barra de DM de Instagram
    img_comp = Image.alpha_composite(img, ov)
    _pegar_emoji(img_comp, _cargar_emoji("cerebro.png", 38), bx0 - 5, 295)
    if has_steps_icons:
        _pegar_emoji(img_comp, _cargar_emoji("baja.png", 36), 310, 625)
        _pegar_emoji(img_comp, _cargar_emoji("sube.png", 36), 310, 680)

    destino.parent.mkdir(parents=True, exist_ok=True)
    img_comp.convert("RGB").save(destino, quality=95)
    return destino


def crear_historia_clases(guion: Guion, destino: Path) -> Path:
    """Genera la historia 2: Llamado a la acción para clases particulares PAES 2026."""
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)

    # 1. Fondo base y resplandor
    img = _fondo_base()
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([180, 480, 900, 1100], fill=(245, 158, 11, 25))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(80)))

    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # 2. Badge e indicador de secuencia (Y >= 280)
    badge_txt = "ADMISIÓN PAES 2026"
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
        fill=(56, 189, 248, 245),
        shadow_color=(0, 0, 0, 100),
    )
    d.text((bx0 + 36, 315), badge_txt, font=f_b, fill=(15, 23, 42), anchor="lm")
    d.text((980, 315), "2 / 2", font=f_extra(24), fill=(148, 163, 184), anchor="rm")

    # 3. Titular
    d.text((540, 400), "¿BUSCAS 800+ EN", font=f_black(54), fill=(255, 255, 255), anchor="mm")
    d.text((540, 465), "MATEMÁTICA PAES?", font=f_black(54), fill=(250, 204, 21), anchor="mm")

    # 4. Tarjeta de Beneficios compacta (Y: 515 a 890)
    _rect_con_sombra(
        d,
        [80, 515, 1000, 890],
        radius=24,
        fill=(15, 23, 42, 240),
        outline=(245, 158, 11, 180),
        width=2,
    )

    items = [
        ("objetivo.png", "Método enfocado en trampas PAES", "Aprende los atajos y patrones que el DEMRE repite."),
        ("idea.png", "Modalidad Online en vivo (Todo Chile)", "Pizarra digital interactiva y clases grabadas."),
        ("alerta.png", "Presencial en toda la RM", "A domicilio o lugar a convenir con horarios a tu ritmo."),
        ("cien.png", "Ensayos reales y resolución guiada", "Resolución paso a paso y diagnóstico continuo."),
    ]

    y_pos = 575
    for _, tit, sub in items:
        d.text((200, y_pos - 12), tit, font=f_extra(29), fill=(241, 245, 249), anchor="lm")
        d.text((200, y_pos + 22), sub, font=f_semi(23), fill=(148, 163, 184), anchor="lm")
        y_pos += 85

    # 5. Botón de Acción tipo Sticker DM en zona del pulgar (Y: 925 a 1085)
    btn_txt = "RESPONDE «PAES» A ESTA HISTORIA"
    f_btn = f_black(32)
    bbox_btn = f_btn.getbbox(btn_txt)
    w_btn = bbox_btn[2] - bbox_btn[0]
    total_btn = w_btn + 40 + 16
    btn_x0 = 540 - total_btn // 2

    _rect_con_sombra(
        d,
        [80, 930, 1000, 1090],
        radius=24,
        fill=(245, 158, 11, 255),
        shadow_color=(0, 0, 0, 140),
    )
    d.text((btn_x0 + 36, 985), btn_txt, font=f_btn, fill=(15, 23, 42), anchor="lm")
    d.text((540, 1045), "y coordinamos tu primera clase y diagnóstico", font=f_extra(27), fill=(15, 23, 42), anchor="mm")

    # 6. Footer institucional dentro de zona segura (Y <= 1220)
    d.text((540, 1150), "@tuprofeindustrial · Cupos limitados para este mes", font=f_extra(25), fill=(100, 116, 139), anchor="mm")
    d.text((540, 1195), "Clases personalizadas 1 a 1 · $18.000 / hora", font=f_semi(23), fill=(148, 163, 184), anchor="mm")

    # Margen inferior Y > 1250 libre para barra de DM
    img_comp = Image.alpha_composite(img, ov)
    _pegar_emoji(img_comp, _cargar_emoji("cohete.png", 38), bx0 - 5, 295)

    y_ico = 555
    for ico_name, _, _ in items:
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
