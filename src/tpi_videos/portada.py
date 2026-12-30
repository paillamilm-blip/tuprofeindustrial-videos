"""Generador de portadas de alto impacto y curiosidad (CTR) para TikTok, Instagram Reels y YouTube Shorts (1080×1920).

Diseñado con zona segura central (1080×1080) para que nunca se recorte
ni en la grilla del perfil de Instagram (1:1), ni en el feed de Instagram (4:5),
ni en el reproductor vertical (9:16).

Incluye sistema de temas cromáticos, fondos y emojis dinámicos para que
cada video tenga una identidad visual única y destacada en el feed.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from .carrusel import _DibujoConGlifos
from .entorno import raiz_proyecto
from .guion import Guion
from .temas import acento_heredado

ANCHO = 1080
ALTO = 1920

PALETAS: dict[str, dict[str, Any]] = {
    "morado": {
        "fondo": "neon_uva.png",
        "vineta": "vineta_cine.png",
        "blend": 0.22,
        "tint": (55, 16, 95, 70),
        "glow": (168, 85, 247, 115),
        "badge_fill": (147, 51, 234, 245),
        "badge_emoji": "rayo.png",
        "titular_l2_fill": (216, 180, 254),
        "box_fill": (24, 14, 38, 235),
        "box_border": (192, 132, 252, 220),
        "alerta_fill": (255, 255, 255, 255),
        "alerta_border": (147, 51, 234, 255),
        "alerta_text": (126, 34, 206),
        "alerta_emoji": "alerta.png",
        "detalle_fill": (216, 180, 254),
        "flecha_color": (192, 132, 252, 255),
    },
    "ambar": {
        "fondo": "plano_azul.png",
        "vineta": "vineta_dorada.png",
        "blend": 0.30,
        "glow": (245, 158, 11, 100),
        "badge_fill": (217, 119, 6, 245),
        "badge_emoji": "fuego.png",
        "titular_l2_fill": (250, 204, 21),
        "box_fill": (26, 22, 14, 235),
        "box_border": (251, 191, 36, 220),
        "alerta_fill": (255, 255, 255, 255),
        "alerta_border": (217, 119, 6, 255),
        "alerta_text": (180, 83, 9),
        "alerta_emoji": "baja.png",
        "detalle_fill": (250, 204, 21),
        "flecha_color": (251, 191, 36, 255),
    },
    "verde": {
        "fondo": "tiza_verde.png",
        "vineta": "vineta_cine.png",
        "blend": 0.22,
        "tint": (6, 60, 42, 65),
        "glow": (16, 185, 129, 115),
        "badge_fill": (5, 150, 105, 245),
        "badge_emoji": "divide.png",
        "titular_l2_fill": (110, 231, 183),
        "box_fill": (10, 28, 20, 235),
        "box_border": (52, 211, 153, 220),
        "alerta_fill": (255, 255, 255, 255),
        "alerta_border": (5, 150, 105, 255),
        "alerta_text": (4, 120, 87),
        "alerta_emoji": "incorrecto.png",
        "detalle_fill": (110, 231, 183),
        "flecha_color": (52, 211, 153, 255),
    },
    "cian": {
        "fondo": "neon_cian.png",
        "vineta": "vineta_cine.png",
        "blend": 0.22,
        "tint": (8, 45, 80, 65),
        "glow": (6, 182, 212, 115),
        "badge_fill": (2, 132, 199, 245),
        "badge_emoji": "cronometro.png",
        "titular_l2_fill": (56, 189, 248),
        "box_fill": (12, 24, 42, 235),
        "box_border": (56, 189, 248, 220),
        "alerta_fill": (255, 255, 255, 255),
        "alerta_border": (2, 132, 199, 255),
        "alerta_text": (2, 132, 199),
        "alerta_emoji": "objetivo.png",
        "detalle_fill": (125, 211, 252),
        "flecha_color": (56, 189, 248, 255),
    },
    "naranja": {
        "fondo": "papel_kraft.png",
        "vineta": "vineta_dorada.png",
        "blend": 0.25,
        "tint": (75, 30, 8, 90),
        "glow": (249, 115, 22, 110),
        "badge_fill": (234, 88, 12, 245),
        "badge_emoji": "construccion.png",
        "titular_l2_fill": (251, 146, 60),
        "box_fill": (28, 18, 14, 235),
        "box_border": (251, 146, 60, 220),
        "alerta_fill": (255, 255, 255, 255),
        "alerta_border": (234, 88, 12, 255),
        "alerta_text": (194, 65, 12),
        "alerta_emoji": "incorrecto.png",
        "detalle_fill": (253, 186, 116),
        "flecha_color": (251, 146, 60, 255),
    },
    "rojo": {
        "fondo": "neon_reja.png",
        "vineta": "vineta_cine.png",
        "blend": 0.25,
        "tint": (110, 12, 28, 110),
        "glow": (244, 63, 94, 125),
        "badge_fill": (225, 29, 72, 245),
        "badge_emoji": "alerta.png",
        "titular_l2_fill": (253, 164, 175),
        "box_fill": (34, 12, 18, 235),
        "box_border": (251, 113, 133, 225),
        "alerta_fill": (255, 255, 255, 255),
        "alerta_border": (225, 29, 72, 255),
        "alerta_text": (225, 29, 72),
        "alerta_emoji": "cien.png",
        "detalle_fill": (250, 204, 21),
        "flecha_color": (244, 63, 94, 255),
    },
    "noche": {
        "fondo": "plano_noche.png",
        "vineta": "vineta_dorada.png",
        "blend": 0.28,
        "glow": (245, 158, 11, 95),
        "badge_fill": (217, 119, 6, 245),
        "badge_emoji": "escuadra.png",
        "titular_l2_fill": (250, 204, 21),
        "box_fill": (5, 7, 11, 245),
        "box_border": (245, 158, 11, 220),
        "alerta_fill": (255, 255, 255, 255),
        "alerta_border": (245, 158, 11, 255),
        "alerta_text": (180, 83, 9),
        "alerta_emoji": "engranaje.png",
        "detalle_fill": (250, 204, 21),
        "flecha_color": (245, 158, 11, 255),
    },
    "consola_noche": {
        "fondo": "plano_noche.png",
        "vineta": "vineta_dorada.png",
        "blend": 0.28,
        "glow": (245, 158, 11, 95),
        "badge_fill": (217, 119, 6, 245),
        "badge_emoji": "escuadra.png",
        "titular_l2_fill": (250, 204, 21),
        "box_fill": (5, 7, 11, 245),
        "box_border": (245, 158, 11, 220),
        "alerta_fill": (255, 255, 255, 255),
        "alerta_border": (245, 158, 11, 255),
        "alerta_text": (180, 83, 9),
        "alerta_emoji": "engranaje.png",
        "detalle_fill": (250, 204, 21),
        "flecha_color": (245, 158, 11, 255),
    },
    "consola_examen": {
        "fondo": "plano_azul.png",
        "vineta": "vineta_cine.png",
        "blend": 0.25,
        "tint": (6, 65, 65, 80),
        "glow": (20, 184, 166, 105),
        "badge_fill": (8, 118, 117, 245),
        "badge_emoji": "escuadra.png",
        "titular_l2_fill": (45, 212, 191),
        "box_fill": (15, 25, 30, 245),
        "box_border": (20, 184, 166, 220),
        "alerta_fill": (255, 255, 255, 255),
        "alerta_border": (8, 118, 117, 255),
        "alerta_text": (8, 118, 117),
        "alerta_emoji": "objetivo.png",
        "detalle_fill": (94, 234, 212),
        "flecha_color": (20, 184, 166, 255),
    },
    "pizarra_acrilica": {
        "modo_claro": True,
        "fondo_claro": (248, 250, 252, 255),
        "cuadricula": False,
        "glow": (37, 99, 235, 30),
        "badge_fill": (37, 99, 235, 255),
        "badge_emoji": "rayo.png",
        "titular_l1_fill": (15, 23, 42),
        "titular_l2_fill": (37, 99, 235),
        "box_fill": (255, 255, 255, 255),
        "box_border": (203, 213, 225, 255),
        "pregunta_fill": (30, 41, 59),
        "alerta_fill": (239, 246, 255, 255),
        "alerta_border": (37, 99, 235, 255),
        "alerta_text": (29, 78, 216),
        "alerta_emoji": "objetivo.png",
        "detalle_fill": (15, 23, 42),
        "pie_fill": (71, 85, 105),
        "flecha_color": (37, 99, 235, 255),
    },
    "cuaderno_del_profe": {
        "modo_claro": True,
        "es_cuaderno": True,
        "fondo_claro": (251, 246, 234, 255),
        "cuadricula": True,
        "cuadricula_color": (203, 216, 229, 175),
        "glow": (37, 99, 235, 22),
        "badge_fill": (37, 99, 235, 255),
        "badge_emoji": "alerta.png",
        "titular_l1_fill": (0, 0, 0),
        "titular_l2_fill": (37, 99, 235),
        "box_fill": (255, 255, 255, 245),
        "box_border": (203, 216, 229, 255),
        "pregunta_fill": (0, 0, 0),
        "alerta_fill": (254, 242, 242, 255),
        "alerta_border": (0, 0, 0, 255),
        "alerta_text": (0, 0, 0),
        "alerta_emoji": "alerta.png",
        "detalle_fill": (0, 0, 0),
        "pie_fill": (0, 0, 0),
        "flecha_color": (0, 0, 0, 255),
    },
    "pizarra_cuadriculada": {
        "modo_claro": True,
        "fondo_claro": (244, 244, 240, 255),
        "cuadricula": True,
        "cuadricula_color": (223, 223, 230, 190),
        "glow": (126, 34, 206, 28),
        "badge_fill": (126, 34, 206, 255),
        "badge_emoji": "rayo.png",
        "titular_l1_fill": (15, 23, 42),
        "titular_l2_fill": (126, 34, 206),
        "box_fill": (255, 255, 255, 255),
        "box_border": (203, 213, 225, 255),
        "pregunta_fill": (30, 41, 59),
        "alerta_fill": (250, 245, 255, 255),
        "alerta_border": (126, 34, 206, 255),
        "alerta_text": (126, 34, 206),
        "alerta_emoji": "alerta.png",
        "detalle_fill": (15, 23, 42),
        "pie_fill": (71, 85, 105),
        "flecha_color": (126, 34, 206, 255),
    },
}

# Alias de temas oficiales para herencia visual 1 a 1:
PALETAS["consola_error"] = PALETAS["rojo"]
PALETAS["consola_reto"] = PALETAS["verde"]
PALETAS["consola_pasos"] = PALETAS["cian"]


def inferir_paleta(guion: Guion) -> str:
    """Deduce la paleta temática armónica según el tema del video y su diseño visual."""
    from .temas import estilo_del_guion

    try:
        tema_clave = estilo_del_guion(guion).clave
    except Exception:
        tema_clave = (guion.tema or "").lower().strip()

    t = (tema_clave or "").lower()
    if t == "pizarra_cuadriculada":
        return "pizarra_cuadriculada"
    if t == "cuaderno_del_profe":
        return "cuaderno_del_profe"
    if t == "pizarra_acrilica":
        return "pizarra_acrilica"
    if any(k in t for k in ["reto"]):
        return "verde"
    if any(k in t for k in ["error"]):
        return "rojo"
    if any(k in t for k in ["mito"]):
        return "pizarra_cuadriculada"
    if any(k in t for k in ["pasos", "pov"]):
        return "cian"
    if any(k in t for k in ["noche", "nocturno", "blackprint"]):
        return "noche"
    if any(k in t for k in ["acrilica", "pizarra"]):
        return "pizarra_acrilica"
    if any(k in t for k in ["examen"]):
        return "consola_examen"
    if any(k in t for k in ["cuaderno"]):
        return "cuaderno_del_profe"
    if t in PALETAS:
        return t

    texto_total = f"{guion.titulo} {guion.gancho.texto} {guion.enunciado.texto}".lower()
    if any(k in texto_total for k in ["reto", "desafío", "desafio"]):
        return "verde"
    if any(k in texto_total for k in ["error", "trampa", "cazabobos"]):
        return "rojo"
    if any(k in texto_total for k in ["mito", "mentira"]):
        return "morado"
    if any(k in texto_total for k in ["noche", "nocturno"]):
        return "noche"
    return "cian"


def _fuentes() -> dict[str, str]:
    carpeta = raiz_proyecto() / "src" / "tpi_videos" / "assets" / "fuentes"
    return {
        "black": str(carpeta / "Montserrat-Black.ttf"),
        "extra": str(carpeta / "Montserrat-ExtraBold.ttf"),
        "semi": str(carpeta / "Montserrat-SemiBold.ttf"),
        "med": str(carpeta / "Montserrat-Medium.ttf"),
        "cuaderno": str(carpeta / "ShadowsIntoLightTwo-Regular.ttf"),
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


def _fondo_base(paleta: dict[str, Any], fondo_custom: str | None = None) -> Image.Image:
    if paleta.get("modo_claro") and not fondo_custom:
        base_color = paleta.get("fondo_claro", (255, 255, 255, 255))
        bg = Image.new("RGBA", (ANCHO, ALTO), base_color)
        if paleta.get("cuadricula"):
            draw_grid = ImageDraw.Draw(bg)
            g_col = paleta.get("cuadricula_color", (203, 216, 229, 170))
            paso = 48
            for x in range(0, ANCHO, paso):
                draw_grid.line([(x, 0), (x, ALTO)], fill=g_col, width=2)
            for y in range(0, ALTO, paso):
                draw_grid.line([(0, y), (ANCHO, y)], fill=g_col, width=2)
        return bg

    fondos = raiz_proyecto() / "src" / "tpi_videos" / "assets" / "fondos"
    nombre_bg = (fondo_custom + ".png" if fondo_custom and not fondo_custom.endswith(".png") else fondo_custom) or paleta.get("fondo", "plano_noche.png")
    ruta_bg = fondos / nombre_bg
    if not ruta_bg.exists():
        ruta_bg = fondos / "plano_noche.png"
    bg = Image.open(ruta_bg).convert("RGBA")

    if paleta.get("tint"):
        tint_layer = Image.new("RGBA", bg.size, paleta["tint"])
        bg = Image.alpha_composite(bg, tint_layer)

    nombre_vin = paleta.get("vineta", "vineta_cine.png")
    ruta_vin = fondos / nombre_vin
    if ruta_vin.exists():
        vineta = Image.open(ruta_vin).convert("RGBA")
        return Image.blend(bg, vineta, paleta.get("blend", 0.28))
    return bg


def _rect_con_sombra(
    draw: ImageDraw.ImageDraw,
    box: list[int | float],
    radius: int,
    fill: tuple[int, ...],
    outline: tuple[int, ...] | None = None,
    width: int = 1,
    shadow_offset: tuple[int, int] = (0, 10),
    shadow_color: tuple[int, int, int, int] = (0, 0, 0, 140),
) -> None:
    x0, y0, x1, y1 = box
    sx, sy = shadow_offset
    draw.rounded_rectangle([x0 + sx, y0 + sy, x1 + sx, y1 + sy], radius=radius, fill=shadow_color)
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _dibujar_flecha(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y: int,
    largo: int,
    color: tuple[int, int, int, int] = (56, 189, 248, 255),
    width: int = 5,
) -> None:
    x1 = x0 + largo
    draw.line([(x0, y), (x1, y)], fill=color, width=width)
    draw.polygon([(x1, y - 9), (x1 + 14, y), (x1, y + 9)], fill=color)


def _pegar_emoji(base_img: Image.Image, emoji_img: Image.Image, x: int | float, y: int | float) -> None:
    base_img.paste(emoji_img, (int(x), int(y)), emoji_img)


def _fuente_adaptada(
    texto: str,
    creador_fuente: Any,
    tam_inicial: int,
    max_ancho: int,
    min_tam: int = 18,
) -> ImageFont.FreeTypeFont:
    """Reduce progresivamente el tamaño de fuente hasta que el texto quepa en max_ancho."""
    tam = tam_inicial
    f = creador_fuente(tam)
    if not texto:
        return f
    while tam > min_tam:
        bbox = f.getbbox(texto)
        if (bbox[2] - bbox[0]) <= max_ancho:
            return f
        tam -= 2
        f = creador_fuente(tam)
    return f


# La grilla de TikTok recorta la portada en 3:4: de los 1920 px de alto quedan los 1440 del centro.
# Todo lo que tiene que leerse sin abrir el video vive adentro de esa franja; la firma va afuera.
CORTE_3A4 = (240, 1680)
ANCHO_LEIBLE = 920  # ~85% del cuadro: deja >= 80 px de margen limpio por lado (Lección 71)

# La portada oscura de Instagram respira mejor cuando la pila completa se mide y se centra dentro del
# recorte 3:4. Los pilares no son decoración: separan el badge del titular, el titular de la pregunta,
# la pregunta del sello y el sello de la firma sin crear una caja nueva.
MARGEN_LATERAL_IG = 90
ANCHO_IG_LEIBLE = ANCHO - 2 * MARGEN_LATERAL_IG
ANCHO_TITULAR_IG = ANCHO - 144  # el titular respira menos margen: sigue siendo el protagonista.
PILAR_BADGE_TITULAR = 64
PILAR_TITULAR_PREGUNTA = 104
PILAR_PREGUNTA_ALERTA = 80
PILAR_ALERTA_FIRMA = 72
PILAR_MINIMO_IG = 40


def _disponer_ig(
    *,
    badge_h: int,
    titular_h: int,
    pregunta_h: int,
    alerta_h: int,
    firma_h: int,
) -> dict[str, tuple[int, int]]:
    """Devuelve la caja vertical de los cinco bloques de IG, centrada en el recorte 3:4."""
    pilares = [PILAR_BADGE_TITULAR, PILAR_TITULAR_PREGUNTA, PILAR_PREGUNTA_ALERTA, PILAR_ALERTA_FIRMA]
    alturas = [badge_h, titular_h, pregunta_h, alerta_h, firma_h]
    total = sum(alturas) + sum(pilares)
    alto_recorte = CORTE_3A4[1] - CORTE_3A4[0]

    if total > alto_recorte:
        excedente = total - alto_recorte
        reducible = sum(max(0, pilar - PILAR_MINIMO_IG) for pilar in pilares)
        factor = min(1.0, excedente / reducible) if reducible else 0.0
        pilares = [int(pilar - factor * (pilar - PILAR_MINIMO_IG)) for pilar in pilares]
        total = sum(alturas) + sum(pilares)

    y = CORTE_3A4[0] + max(0, (alto_recorte - total) // 2)
    nombres = ["badge", "titular", "pregunta", "alerta", "firma"]
    pila: dict[str, tuple[int, int]] = {}
    for nombre, altura in zip(nombres, alturas):
        pila[nombre] = (y, y + altura)
        if nombre != "firma":
            y += altura + pilares[nombres.index(nombre)]
    return pila


def _paso_de_titular(tam: int) -> int:
    """Interlineado del titular: 1,12× la fuente, con un piso para que tres líneas no se aplasten."""
    return max(126, int(tam * 1.12))


def _glow_ig(y_centro: int, titular_h: int) -> list[int]:
    """El resplandor acompaña al titular medido; no deja un foco fijo detrás de una pila que se mueve."""
    alto = max(520, min(720, titular_h + 320))
    return [180, y_centro - alto // 2, 900, y_centro + alto // 2]


def _altura_de_lineas(
    dibujo: ImageDraw.ImageDraw,
    lineas: list[str],
    fuente: ImageFont.FreeTypeFont,
    paso_y: int,
) -> tuple[int, int]:
    """Altura real de un bloque multilínea y desplazamiento de su primera línea al centro."""
    cajas = [dibujo.textbbox((0, 0), linea, font=fuente, anchor="lm") for linea in lineas]
    tops = [caja[1] + idx * paso_y for idx, caja in enumerate(cajas)]
    bottoms = [caja[3] + idx * paso_y for idx, caja in enumerate(cajas)]
    return max(bottoms) - min(tops), -min(tops)


def _rgb(color: str) -> tuple[int, int, int]:
    """«#B45309» → ``(180, 83, 9)``."""
    return (int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16))


_ESTILOS_LIMPIOS = ("pizarra_acrilica", "cuaderno_del_profe")


def _papel_es_claro(clave: str | None) -> bool:
    """Si el video se dibuja sobre papel claro: la hoja de los marcos «hoja», si no, el fondo del estilo."""
    from .config import cargar_marca
    from .temas import cargar_tema

    try:
        tema = cargar_tema(clave, cargar_marca())
    except Exception:
        return False
    papel = tema.hoja.color if tema.marco == "hoja" else tema.colores.fondo
    rojo, verde, azul = _rgb(papel)
    return 0.2126 * rojo + 0.7152 * verde + 0.0722 * azul > 140


def usa_portada_limpia(tema: str, nombre_paleta: str, paleta: dict[str, Any]) -> bool:
    """La portada sin cajas de §7.A.

    La regla habla del fondo, no del nombre: un estilo que dibuja sobre papel claro —la hoja de
    desarrollo o la pizarra cuadriculada de «mis ajustes»— tiene que salir limpio igual que la pizarra,
    y uno de papel oscuro (la Consola Noche) conserva su volante nocturno.
    """
    if tema in _ESTILOS_LIMPIOS or nombre_paleta in _ESTILOS_LIMPIOS or paleta.get("modo_claro"):
        return True
    return _papel_es_claro(tema or None)


def _fuente_que_cabe(
    texto: str,
    creador_fuente: Any,
    max_ancho: int,
    tam_inicial: int,
    min_tam: int = 30,
    paso: int = 4,
) -> ImageFont.FreeTypeFont:
    """La más grande de las letras que caben en todas las líneas.

    `_fuente_adaptada` parte de un tamaño chico y solo lo baja: un remate de dos palabras se quedaba en
    62 px y la portada se veía diminuta al lado de las otras de la grilla.
    """
    lineas = [linea for linea in texto.splitlines() if linea] or [texto]
    tam = tam_inicial
    fuente = creador_fuente(tam)
    while tam > min_tam:
        if all(fuente.getbbox(linea)[2] - fuente.getbbox(linea)[0] <= max_ancho for linea in lineas):
            return fuente
        tam -= paso
        fuente = creador_fuente(tam)
    return fuente


def _funcion_del_guion(guion: Guion) -> Any:
    """La primera función graficada del guion: el único dibujo que la portada puede mostrar sin inventar."""
    for bloque in (guion.gancho, *guion.pasos):
        visual = bloque.visual
        if visual is not None and visual.tipo == "grafico_funcion":
            return visual.funcion_analizada()
    return None


def _tarjeta_de_funcion(
    d: ImageDraw.ImageDraw,
    funcion: Any,
    caja: list[int],
    color: tuple[int, int, int],
) -> None:
    """La curva tal como la calcula el motor, en grande, con sus raíces y su vértice marcados."""
    x0, y0, x1, y1 = caja
    d.rounded_rectangle(caja, radius=44, fill=(255, 255, 255, 255), outline=(226, 232, 240, 255), width=4)
    rx0, rx1 = funcion.rango_x
    ry0, ry1 = funcion.rango_y()
    span = ry1 - ry0
    if 0 < ry0 <= 1.5 * span:  # la curva nunca baja del eje x: igual se dibuja, como en la pizarra
        ry0 = -0.08 * span
    elif -1.5 * span <= ry1 < 0:
        ry1 = 0.08 * span
    alto_y = ry1 - ry0
    rebose = alto_y * 0.02

    def px(x: float) -> float:
        return x0 + (x - rx0) / (rx1 - rx0) * (x1 - x0)

    def py(y: float) -> float:
        return y1 - (y - ry0) / alto_y * (y1 - y0)

    if ry0 < 0 < ry1:
        d.line([(x0 + 20, py(0)), (x1 - 20, py(0))], fill=(148, 163, 184, 255), width=6)
    if rx0 < 0 < rx1:
        d.line([(px(0), y0 + 24), (px(0), y1 - 24)], fill=(148, 163, 184, 255), width=6)

    # Se corta donde la función no existe (asíntota, raíz de un negativo): un solo trazo mentiría.
    trazo: list[tuple[float, float]] = []
    for i in range(241):
        x = rx0 + (rx1 - rx0) * i / 240
        valor = funcion.y(x)
        if valor is None or not (ry0 - rebose <= valor <= ry1 + rebose):
            if len(trazo) > 1:
                d.line(trazo, fill=(*color, 255), width=18, joint="curve")
            trazo = []
            continue
        trazo.append((px(x), py(valor)))
    if len(trazo) > 1:
        d.line(trazo, fill=(*color, 255), width=18, joint="curve")

    for marca in funcion.puntos:
        valor = funcion.y(marca)
        if valor is None or not (ry0 <= valor <= ry1):
            continue
        mx, my = px(marca), py(valor)
        d.ellipse([mx - 15, my - 15, mx + 15, my + 15], fill=(255, 255, 255, 255), outline=(*color, 255), width=8)


def _crear_portada_tiktok_limpia(
    carpeta: Path,
    guion: Guion,
    paleta: dict[str, Any],
    f_black: Any,
    f_extra: Any,
    f_semi: Any,
) -> Path:
    """Portada de TikTok (GEMINI.md, Regla de los primeros 0.5 s): fondo limpio, cero flyers oscuros.

    Manda el remate: el gancho va en pastilla, la fórmula como referencia y la frase de curiosidad tan
    grande que se lea sin abrir el video. Si el guion trae una función graficada, la curva ocupa el
    tercio inferior; si no, la letra se estira hasta llenar la franja segura.
    """
    cfg = guion.portada
    img = _fondo_base(paleta, cfg.fondo if cfg else None)
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([180, 660, 900, 1180], fill=paleta.get("glow", (37, 99, 235, 24)))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(90)))

    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = _DibujoConGlifos(ImageDraw.Draw(ov))

    def _dos_lineas(texto: str) -> str:
        palabras = texto.split()
        if len(palabras) <= 2 or len(texto) <= 14:
            return texto
        mitad = len(palabras) // 2
        return " ".join(palabras[:mitad]) + "\n" + " ".join(palabras[mitad:])

    # El color de la portada: lee molde y color directamente del YAML único.
    from .temas import COLOR_PILAR, TEMA_POR_MOLDE, familia_de_nombre

    es_cuaderno = bool(paleta.get("es_cuaderno")) or (guion.tema or "").strip().lower() == "cuaderno_del_profe"
    prestado = acento_heredado(guion, (guion.tema or "").strip() or None)
    if es_cuaderno:
        fam_c = (
            familia_de_nombre(cfg.estilo if cfg else None)
            or familia_de_nombre(TEMA_POR_MOLDE.get(guion.molde or ""))
            or "azul"
        )
        acento_color = _rgb(COLOR_PILAR.get(fam_c, "#2563EB"))
    else:
        acento_color = _rgb(prestado) if prestado else paleta.get("badge_fill", (37, 99, 235, 255))[:3]

    rotulos_molde = {
        "mito_realidad": "MITO VS REALIDAD",
        "tres_errores": "3 ERRORES",
        "pov": "PASO A PASO",
        "reto": "RETO",
        "dato_nocturno": "DATO CLAVE",
        "nadie_te_enseno": "SÍNTESIS",
    }
    alerta = (
        cfg.alerta
        if cfg and cfg.alerta
        else rotulos_molde.get(guion.molde or "", "¿SABÍAS QUE...?")
    ).strip().upper()
    foco_txt = (
        cfg.pregunta
        if cfg and cfg.pregunta
        else (guion.gancho.tex or guion.gancho.texto or guion.titulo.replace("\n", " "))
    ).strip()
    titular = (cfg.titular or "").strip() if cfg else ""
    pie = (cfg.pie or "").strip() if cfg else ""
    remate_txt = (titular or pie or guion.gancho.texto or guion.titulo).strip().upper()
    if "\n" not in remate_txt:
        remate_txt = _dos_lineas(remate_txt)

    fuente_al = _fuente_que_cabe(alerta, f_black, 820, 92)
    fuente_foco = _fuente_que_cabe(foco_txt, f_black, ANCHO_LEIBLE, 132)
    fuente_rem = _fuente_que_cabe(remate_txt, f_black, ANCHO_LEIBLE, 190)
    lineas_rem = [linea for linea in remate_txt.splitlines() if linea]

    alto_pil = fuente_al.size + 52
    alto_foco = int(fuente_foco.size * 1.16)
    salto_rem = int(fuente_rem.size * 1.12)
    alto_rem = salto_rem * len(lineas_rem)
    alto_textos = alto_pil + 36 + alto_foco + 46 + alto_rem
    funcion = _funcion_del_guion(guion)
    alto_curva = CORTE_3A4[1] - CORTE_3A4[0] - alto_textos - 54
    if alto_curva < 360:  # una curva aplastada se lee peor que ninguna curva
        funcion = None
        alto_curva = 0
    total = alto_textos + (54 + alto_curva if funcion is not None else 0)
    y = (CORTE_3A4[0] + CORTE_3A4[1]) // 2 - total // 2

    # 1. Gancho en pastilla: en cuaderno_del_profe lleva contorno negro #000000 sobre el color del pilar
    ancho_alerta = d.textlength(alerta, font=fuente_al)
    d.rounded_rectangle(
        [540 - ancho_alerta / 2 - 46, y, 540 + ancho_alerta / 2 + 46, y + alto_pil],
        radius=alto_pil // 2,
        fill=(*acento_color, 255),
        outline=(0, 0, 0, 255) if es_cuaderno else None,
        width=6 if es_cuaderno else 0,
    )
    d.text(
        (540, y + alto_pil / 2),
        alerta,
        font=fuente_al,
        fill=(255, 255, 255),
        anchor="mm",
        stroke_width=3 if es_cuaderno else 0,
        stroke_fill=(0, 0, 0) if es_cuaderno else None,
    )
    y += alto_pil + 36

    # 2. La fórmula/referencia: en cuaderno_del_profe va en tinta negra pura y nítida (#000000) sin contorno
    color_foco = (0, 0, 0) if es_cuaderno else (15, 23, 42)
    d.text((540, y + alto_foco / 2), foco_txt, font=fuente_foco, fill=color_foco, anchor="mm")
    y += alto_foco + 46

    # 3. El remate protagonista: en cuaderno_del_profe hereda el color del pilar con contorno negro #000000
    for linea in lineas_rem:
        d.text(
            (540, y + salto_rem / 2),
            linea,
            font=fuente_rem,
            fill=acento_color,
            anchor="mm",
            stroke_width=6 if es_cuaderno else 0,
            stroke_fill=(0, 0, 0) if es_cuaderno else None,
        )
        y += salto_rem

    # 4. La curva del ejercicio, grande, dentro de la franja segura
    if funcion is not None:
        _tarjeta_de_funcion(d, funcion, [90, y + 54, 990, y + 54 + alto_curva], acento_color)

    # 5. Firma: abajo del recorte 3:4, para no comerle espacio al remate
    d.text((540, 1745), "@tuprofeindustrial", font=f_semi(44), fill=(100, 116, 139), anchor="mm")

    img_comp = Image.alpha_composite(img, ov)
    rgb_final = img_comp.convert("RGB")
    destino_png = carpeta / "portada.png"
    destino_jpg = carpeta / "portada.jpg"
    destino_mini = carpeta / "miniatura.jpg"
    rgb_final.save(destino_png, quality=95)
    rgb_final.save(destino_jpg, quality=95)
    rgb_final.save(destino_mini, quality=95)
    return destino_png


_PALABRAS_IMPACTO = {
    "ERROR", "ERRORES", "HOOKE", "SUBE", "BAJA", "SUMAN", "RESTAS", "RESTA",
    "ROMPE", "HUECO", "TRAMPA", "DERIVAR", "TRASNOCHAR", "HUNDE", "NOTA",
    "CURVA", "INFINITO", "PESADO", "ANTES", "PUNTOS", "ENERGÍA", "GRADO",
    "PASOS", "LOGARITMO", "PAR", "IMPAR", "POSITIVA", "NEGATIVA", "CERO",
    "EXPONENTES", "NEGATIVOS", "SECRETO", "SIEMPRE", "NADA", "MÁS",
}


def _es_clave(palabra: str) -> bool:
    limpia = re.sub(r"[¿?¡!.,:;()\[\]]", "", palabra).upper()
    if any(ch.isdigit() or ch in "=<>≥≤^⁻⁰¹²³" for ch in limpia):
        return True
    return limpia in _PALABRAS_IMPACTO


def _envolver_titular(
    lineas_in: list[str],
    fuente_fn: Any,
    tam_ini: int,
    max_w: int,
    max_l: int = 3,
) -> tuple[list[str], Any]:
    for tam in range(tam_ini, 64, -4):
        f_try = fuente_fn(tam)
        lineas_out: list[str] = []
        for bloque in lineas_in:
            if f_try.getbbox(bloque)[2] - f_try.getbbox(bloque)[0] <= max_w:
                lineas_out.append(bloque)
            else:
                actual = ""
                for p in bloque.split():
                    cand = f"{actual} {p}".strip() if actual else p
                    if f_try.getbbox(cand)[2] - f_try.getbbox(cand)[0] <= max_w:
                        actual = cand
                    else:
                        if actual:
                            lineas_out.append(actual)
                        actual = p
                if actual:
                    lineas_out.append(actual)
        if len(lineas_out) <= max_l and all((f_try.getbbox(l)[2] - f_try.getbbox(l)[0]) <= max_w for l in lineas_out):
            return lineas_out, f_try
    texto_plano = " ".join(lineas_in)
    f_min = _fuente_adaptada(texto_plano, fuente_fn, tam_inicial=72, max_ancho=max_w, min_tam=48)
    return [texto_plano], f_min


def crear_portada(carpeta: Path, linea: dict[str, Any], guion: Guion) -> Path:
    """Genera la portada/miniatura en alta resolución (1080×1920) y la guarda como PNG y JPG."""
    f = _fuentes()
    f_black = lambda sz: ImageFont.truetype(f["black"], sz)
    f_extra = lambda sz: ImageFont.truetype(f["extra"], sz)
    f_semi = lambda sz: ImageFont.truetype(f["semi"], sz)

    cfg = guion.portada
    es_paes = "paes" in guion.titulo.lower() or (guion.nivel and "paes" in guion.nivel.lower())

    # 1. Determinar estilo y paleta temática vinculada al diseño del contenido
    paleta_tema = inferir_paleta(guion)
    nombre_paleta = paleta_tema
    if cfg and cfg.estilo:
        estilo_req = cfg.estilo.lower().strip()
        t = (guion.tema or "").lower().strip()
        # Regla Inquebrantable: El color de la portada debe ser del color del diseño del contenido
        if "reto" in t and estilo_req != "verde":
            nombre_paleta = "verde"
        elif "error" in t and estilo_req != "rojo":
            nombre_paleta = "rojo"
        elif "noche" in t and estilo_req != "noche":
            nombre_paleta = "noche"
        elif "mito" in t and estilo_req not in ("morado", "pizarra_cuadriculada"):
            nombre_paleta = "pizarra_cuadriculada"
        elif "pasos" in t and estilo_req not in ("cian", "consola_pasos"):
            nombre_paleta = "cian"
        elif estilo_req in PALETAS:
            nombre_paleta = estilo_req
    paleta = PALETAS.get(nombre_paleta, PALETAS.get(paleta_tema, PALETAS["cian"]))

    # En TikTok Blanco Limpio (pizarra_acrilica / cuaderno_del_profe) rige la Regla 0,5 s minimalista sin cajas
    # (el color de acento lo toma de cfg.estilo dentro de _crear_portada_tiktok_limpia)
    tema_limpio = (guion.tema or "").lower().strip()
    if usa_portada_limpia(tema_limpio, nombre_paleta, paleta):
        paleta_clara = PALETAS.get(tema_limpio, PALETAS["pizarra_acrilica"]) if not paleta.get("modo_claro") else paleta
        if tema_limpio == "cuaderno_del_profe":
            f_cuaderno = lambda sz: ImageFont.truetype(f["cuaderno"], sz)
            return _crear_portada_tiktok_limpia(carpeta, guion, paleta_clara, f_cuaderno, f_cuaderno, f_semi)
        return _crear_portada_tiktok_limpia(carpeta, guion, paleta_clara, f_black, f_extra, f_semi)

    # 2. Primero se mide la pila; después el fondo y el resplandor se ajustan al titular real.
    ov = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    d = _DibujoConGlifos(ImageDraw.Draw(ov))

    # 3. Badge superior minimalista
    badge_txt = (
        cfg.badge
        if cfg and cfg.badge
        else ("PAES M1 · ADMISIÓN 2027" if es_paes else f"DESAFÍO {guion.materia.upper()}")
    )
    f_b = _fuente_adaptada(badge_txt, f_extra, tam_inicial=38, max_ancho=ANCHO_IG_LEIBLE - 120, min_tam=24)
    bbox = f_b.getbbox(badge_txt)
    tw = bbox[2] - bbox[0]
    total_w = tw + 48 + 18
    bx0 = 540 - total_w // 2
    bx1 = 540 + total_w // 2
    badge_h = max(84, int(f_b.size * 2.1))

    # 4. Titular protagonista: conserva los saltos semánticos y el resaltado de lo clave.
    if cfg and cfg.titular:
        lineas_raw = [l.strip() for l in cfg.titular.strip().splitlines() if l.strip()]
    elif "20%" in guion.gancho.texto or "porcentaje" in guion.titulo.lower():
        lineas_raw = ["¿BAJA UN 20%", "Y SUBE UN 20%?"]
    else:
        lineas_raw = [guion.gancho.texto.strip().upper()]

    lineas_tit, f_tit = _envolver_titular(lineas_raw, f_black, tam_ini=142, max_w=ANCHO_TITULAR_IG, max_l=3)
    es_claro = bool(paleta.get("modo_claro"))
    paso_y = _paso_de_titular(f_tit.size)
    titular_h, desplazamiento_titular = _altura_de_lineas(d, lineas_tit, f_tit, paso_y)
    titular_h += 8  # la sombra inferior del texto también ocupa aire en la pila.

    # 5. Pregunta / subtítulo en una sola línea directa.
    if cfg and cfg.pregunta:
        pregunta_txt = cfg.pregunta
    elif guion.molde == "dato_nocturno":
        pregunta_txt = "¿CUÁL ES EL SECRETO?"
    elif guion.molde in ["mito_realidad", "tres_errores"]:
        pregunta_txt = "¿VERDADERO O FALSO?"
    elif guion.molde == "reto":
        pregunta_txt = "¿LO PUEDES RESOLVER?"
    elif "20%" in guion.gancho.texto:
        pregunta_txt = "¿QUEDA EN EL MISMO PRECIO?"
    else:
        pregunta_txt = "¿CÓMO SE RESUELVE?"
    f_preg = _fuente_adaptada(pregunta_txt, f_extra, tam_inicial=64, max_ancho=ANCHO_IG_LEIBLE, min_tam=36)
    caja_preg = d.textbbox((0, 0), pregunta_txt, font=f_preg, anchor="mm")
    pregunta_h = caja_preg[3] - caja_preg[1]

    # 6. Sello de alerta compacto, sin caja central y sin robarle aire al titular.
    if cfg and cfg.alerta:
        alerta_txt = cfg.alerta
    elif guion.molde == "mito_realidad":
        alerta_txt = "MITO AL DESCUBIERTO"
    elif guion.molde == "tres_errores":
        alerta_txt = "ERROR QUE CUESTA PUNTOS"
    elif guion.molde == "dato_nocturno":
        alerta_txt = "DATO CLAVE"
    elif guion.molde == "reto":
        alerta_txt = "RETO EN 5 SEGUNDOS"
    else:
        alerta_txt = "PASO A PASO"
    f_alerta = _fuente_adaptada(alerta_txt, f_black, tam_inicial=48, max_ancho=780, min_tam=28)
    bbox_al = f_alerta.getbbox(alerta_txt)
    w_al = bbox_al[2] - bbox_al[0]
    emoji_sz = 50
    gap = 14
    content_w = emoji_sz + gap + w_al
    pill_pad = 36
    pill_w = max(min(content_w + pill_pad * 2, ANCHO_IG_LEIBLE), 460)
    alerta_h = max(96, int(f_alerta.size * 2.0))

    # 7. Firma legible pero subordinada, dentro del mismo recorte seguro.
    branding_txt = "@tuprofeindustrial"
    f_brand = _fuente_adaptada(branding_txt, f_extra, tam_inicial=34, max_ancho=ANCHO_IG_LEIBLE - 220, min_tam=24)
    caja_brand = d.textbbox((0, 0), branding_txt, font=f_brand, anchor="mm")
    firma_h = caja_brand[3] - caja_brand[1]

    pila = _disponer_ig(
        badge_h=badge_h,
        titular_h=titular_h,
        pregunta_h=pregunta_h,
        alerta_h=alerta_h,
        firma_h=firma_h,
    )
    badge_top, badge_bottom = pila["badge"]
    titular_top, titular_bottom = pila["titular"]
    pregunta_top, pregunta_bottom = pila["pregunta"]
    alerta_top, alerta_bottom = pila["alerta"]
    firma_top, firma_bottom = pila["firma"]

    badge_y = (badge_top + badge_bottom) // 2
    y_centro_tit = (titular_top + titular_bottom) // 2
    pregunta_y = (pregunta_top + pregunta_bottom) // 2
    alerta_y = (alerta_top + alerta_bottom) // 2
    firma_y = (firma_top + firma_bottom) // 2

    img = _fondo_base(paleta, cfg.fondo if cfg else None)
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(_glow_ig(y_centro_tit, titular_h), fill=paleta["glow"])
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(80)))

    _rect_con_sombra(
        d,
        [bx0 - 36, badge_top, bx1 + 36, badge_bottom],
        radius=42,
        fill=paleta["badge_fill"],
        shadow_color=(0, 0, 0, 80),
    )
    d.text((bx0 + 64, badge_y), badge_txt, font=f_b, fill=(255, 255, 255), anchor="lm")

    y_inicio = titular_top + desplazamiento_titular
    color_base = paleta.get("titular_l1_fill", (255, 255, 255))
    color_acento = paleta["titular_l2_fill"]
    espacio_w = max(f_tit.size * 0.28, d.textlength("A B", font=f_tit) - d.textlength("AB", font=f_tit))

    for idx_l, linea_t in enumerate(lineas_tit):
        yl = y_inicio + idx_l * paso_y
        palabras_l = linea_t.split()
        claves_l = [_es_clave(p) for p in palabras_l]
        if not any(claves_l) and idx_l > 0:
            claves_l = [True] * len(palabras_l)
        anchos_p = [d.textlength(p, font=f_tit) for p in palabras_l]
        ancho_total = sum(anchos_p) + espacio_w * max(0, len(palabras_l) - 1)
        x_cur = 540 - ancho_total / 2
        for p, es_c, wp in zip(palabras_l, claves_l, anchos_p):
            fill_p = color_acento if es_c else color_base
            if not es_claro:
                for dx, dy in [(-4, -4), (4, -4), (-4, 4), (4, 4), (0, 8)]:
                    d.text((x_cur + dx, yl + dy), p, font=f_tit, fill=(0, 0, 0, 180), anchor="lm")
            d.text((x_cur, yl), p, font=f_tit, fill=fill_p, anchor="lm")
            x_cur += wp + espacio_w

    d.text(
        (540, pregunta_y),
        pregunta_txt,
        font=f_preg,
        fill=paleta.get("pregunta_fill", (241, 245, 249)),
        anchor="mm",
    )

    pill_x0 = 540 - pill_w // 2
    pill_x1 = 540 + pill_w // 2
    _rect_con_sombra(
        d,
        [pill_x0, alerta_top, pill_x1, alerta_bottom],
        radius=32,
        fill=paleta["alerta_fill"],
        outline=paleta["alerta_border"],
        width=2,
        shadow_color=(0, 0, 0, 80),
    )
    content_x0 = 540 - content_w // 2
    al_emoji_x = content_x0
    al_text_x = content_x0 + emoji_sz + gap
    d.text((al_text_x, alerta_y), alerta_txt, font=f_alerta, fill=paleta["alerta_text"], anchor="lm")

    brand_text_fill = (51, 65, 85) if es_claro else (186, 198, 212)
    d.text((540, firma_y), branding_txt, font=f_brand, fill=brand_text_fill, anchor="mm")

    # 8. Pegar emojis visuales temáticos
    emoji_badge_nombre = (cfg.emoji_badge if cfg and cfg.emoji_badge else paleta["badge_emoji"])
    emoji_alerta_nombre = (cfg.emoji_alerta if cfg and cfg.emoji_alerta else paleta["alerta_emoji"])

    img_comp = Image.alpha_composite(img, ov)
    _pegar_emoji(img_comp, _cargar_emoji(emoji_badge_nombre, 46), bx0, badge_y - 23)
    _pegar_emoji(img_comp, _cargar_emoji(emoji_alerta_nombre, emoji_sz), al_emoji_x, alerta_y - emoji_sz // 2)

    destino_png = carpeta / "portada.png"
    destino_jpg = carpeta / "portada.jpg"
    destino_mini = carpeta / "miniatura.jpg"

    rgb_final = img_comp.convert("RGB")
    rgb_final.save(destino_png, quality=95)
    rgb_final.save(destino_jpg, quality=95)
    rgb_final.save(destino_mini, quality=95)

    return destino_png
