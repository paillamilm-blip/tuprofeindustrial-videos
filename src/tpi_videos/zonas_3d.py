"""Zonificación fija y componentes reutilizables para videos híbridos 3D (1080×1920 @ 30 fps).

Basado en la referencia visual oficial ``referencia/trompeta_gabriel_ref.jpg``:
  - Zona superior   (0 % – 22 %):  etiqueta «Tu Profe Industrial» + tarjeta título y subtítulo.
  - Zona central    (22 % – 58 %): escenario libre para el objeto 3D de Blender + etiquetas laterales.
  - Zona media-baja (58 % – 78 %): tarjetas de fórmulas LaTeX y/o gráfico 2D de apoyo.
  - Zona inferior   (78 % – 100 %): subtítulos Whisper (blanco + amarillo) en zona segura.

Coordenadas Manim (``frame_height = 16.0``, ``y ∈ [-8.0, +8.0]``, ``0 %`` arriba -> ``100 %`` abajo).
"""

from __future__ import annotations

from dataclasses import dataclass

FRAME_H = 16.0
FRAME_W = 9.0
ANCHO_TARJETA_3D = 7.8

# Límites verticales en porcentaje (0 arriba, 1 abajo)
PCT_SUPERIOR = (0.00, 0.22)
PCT_CENTRAL_3D = (0.22, 0.58)
PCT_MEDIA_BAJA = (0.58, 0.78)
PCT_SUBTITULOS = (0.78, 1.00)


def pct_a_manim_y(pct: float) -> float:
    """Convierte porcentaje vertical (0 = borde superior, 1 = borde inferior) a coordenada Y de Manim."""
    return (FRAME_H * 0.5) - (pct * FRAME_H)


# Límites exactos en unidades Manim
Y_SUP_TOP = pct_a_manim_y(PCT_SUPERIOR[0])       # +8.00
Y_SUP_BOT = pct_a_manim_y(PCT_SUPERIOR[1])       # +4.48
Y_3D_TOP = pct_a_manim_y(PCT_CENTRAL_3D[0])      # +4.48
Y_3D_BOT = pct_a_manim_y(PCT_CENTRAL_3D[1])      # -1.28
Y_FORM_TOP = pct_a_manim_y(PCT_MEDIA_BAJA[0])    # -1.28
Y_FORM_BOT = pct_a_manim_y(PCT_MEDIA_BAJA[1])    # -4.48
Y_SUB_TOP = pct_a_manim_y(PCT_SUBTITULOS[0])     # -4.48
Y_SUB_BOT = pct_a_manim_y(PCT_SUBTITULOS[1])     # -8.00

CENTRO_SUPERIOR = (Y_SUP_TOP + Y_SUP_BOT) * 0.5  # +6.24
CENTRO_3D = (Y_3D_TOP + Y_3D_BOT) * 0.5          # +1.60
CENTRO_FORMULAS = (Y_FORM_TOP + Y_FORM_BOT) * 0.5  # -2.88
SUBTITULO_POS_Y_3D = 0.80                        # dentro de 78–100 %, sobre los botones de TikTok/Reels


@dataclass(frozen=True)
class PaletaReferencia3D:
    fondo: str = "#0B1119"
    relleno_tarjeta: str = "#0E1A26"
    opacidad_tarjeta: float = 0.85
    cian: str = "#00E5FF"
    verde: str = "#22C55E"
    amarillo: str = "#FFD600"
    blanco: str = "#F8FAFC"
    tenue: str = "#94A3B8"


PALETA_REF = PaletaReferencia3D()

BORDES_SEMANTICOS = {
    "cian": PALETA_REF.cian,
    "verde": PALETA_REF.verde,
    "amarillo": PALETA_REF.amarillo,
}


def color_borde_3d(nombre_o_hex: str = "cian") -> str:
    """Devuelve el hex del borde (cian, verde, amarillo o un hex explícito)."""
    return BORDES_SEMANTICOS.get(nombre_o_hex.lower(), nombre_o_hex)


def tarjeta_oscura_borde(
    contenido,
    color_borde: str = "cian",
    *,
    opacidad: float = PALETA_REF.opacidad_tarjeta,
    relleno: str = PALETA_REF.relleno_tarjeta,
    radio: float = 0.22,
    pad_x: float = 0.36,
    pad_y: float = 0.22,
    grosor: float = 2.4,
    ancho_fijo: float | None = None,
    alto_fijo: float | None = None,
):
    """Tarjeta redondeada oscura semitransparente (~0.85) con borde fino cian/verde/amarillo y padding uniforme."""
    from manim import Group, RoundedRectangle  # type: ignore[import-not-found]

    borde_hex = color_borde_3d(color_borde)
    ancho = ancho_fijo if ancho_fijo is not None else (contenido.width + 2 * pad_x)
    alto = alto_fijo if alto_fijo is not None else (contenido.height + 2 * pad_y)
    if ancho_fijo is not None and contenido.width > ancho_fijo - 2 * pad_x:
        contenido.scale_to_fit_width(ancho_fijo - 2 * pad_x)
    if alto_fijo is not None and contenido.height > alto_fijo - 2 * pad_y:
        contenido.scale_to_fit_height(alto_fijo - 2 * pad_y)
    caja = RoundedRectangle(
        width=ancho,
        height=alto,
        corner_radius=radio,
        stroke_color=borde_hex,
        stroke_width=grosor,
        fill_color=relleno,
        fill_opacity=opacidad,
    ).set_z_index(0)
    contenido.move_to(caja.get_center()).set_z_index(10)
    return Group(caja, contenido)


def tarjeta_titulo_superior(titulo: str, subtitulo: str = "", etiqueta: str = "TU PROFE INDUSTRIAL"):
    """Construye el bloque oficial de la Zona Superior (0 % – 22 %): pastilla de marca + tarjeta de título."""
    from manim import DOWN, LEFT, Group, RoundedRectangle, Text  # type: ignore[import-not-found]

    t_etiq = Text(etiqueta, font="Montserrat", weight="BOLD", font_size=22, color=PALETA_REF.fondo).set_z_index(11)
    pill = RoundedRectangle(
        width=t_etiq.width + 0.55,
        height=0.48,
        corner_radius=0.14,
        stroke_width=0,
        fill_color="#CBD5E1",
        fill_opacity=0.92,
    ).set_z_index(1)
    t_etiq.move_to(pill.get_center())
    marca = Group(pill, t_etiq)

    t_tit = Text(titulo.upper(), font="Montserrat", weight="HEAVY", font_size=40, color=PALETA_REF.blanco).set_z_index(11)
    if subtitulo:
        t_sub = Text(subtitulo, font="Montserrat", weight="MEDIUM", font_size=26, color=PALETA_REF.cian).set_z_index(11)
        interior = Group(t_tit, t_sub).arrange(DOWN, buff=0.14)
    else:
        interior = Group(t_tit)

    tarjeta = tarjeta_oscura_borde(
        interior,
        color_borde="cian",
        ancho_fijo=ANCHO_TARJETA_3D,
        pad_x=0.34,
        pad_y=0.22,
        radio=0.20,
        grosor=2.6,
    )
    marca.next_to(tarjeta, direction=DOWN, buff=-0.02)
    marca.move_to([tarjeta.get_left()[0] + marca.width * 0.5 + 0.12, tarjeta.get_top()[1] + marca.height * 0.42, 0])
    marca.align_to(tarjeta, LEFT).shift([0.14, 0, 0])
    bloque = Group(tarjeta, marca)
    # Posicionar con margen superior seguro dentro de la banda 0–22 %
    bloque.move_to([0, Y_SUP_TOP - 1.55, 0])
    return bloque
