"""Zonificación fija y componentes reutilizables para videos híbridos 3D (1080×1920 @ 30 fps).

Soportado de forma universal en los **7 temas oficiales** (tanto oscuros como claros):
  - Zona superior   (0 % – 22 %):  etiqueta «TUPROFEINDUSTRIAL» + chip del pilar + tarjeta título.
  - Zona central    (22 % – 58 %): escenario libre para el objeto 3D de Blender + etiquetas laterales.
  - Zona media-baja (58 % – 74 %): tarjetas de fórmulas LaTeX (opacidad 0.85) + auditoría fuente/línea base.
  - Zona inferior   (74 % – 100 %): subtítulos Whisper en ``y = 0.74`` (máximo 3 palabras por línea).

Coordenadas Manim (``frame_height = 16.0``, ``y ∈ [-8.0, +8.0]``, ``0 %`` arriba -> ``100 %`` abajo).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

FRAME_H = 16.0
FRAME_W = 9.0
ANCHO_TARJETA_3D = 7.8

# Límites verticales en porcentaje (0 arriba, 1 abajo)
PCT_SUPERIOR = (0.00, 0.22)
PCT_CENTRAL_3D = (0.22, 0.56)
PCT_MEDIA_BAJA = (0.56, 0.73)
PCT_SUBTITULOS = (0.74, 1.00)


def pct_a_manim_y(pct: float) -> float:
    """Convierte porcentaje vertical (0 = borde superior, 1 = borde inferior) a coordenada Y de Manim."""
    return (FRAME_H * 0.5) - (pct * FRAME_H)


# Límites exactos en unidades Manim
Y_SUP_TOP = pct_a_manim_y(PCT_SUPERIOR[0])       # +8.00
Y_SUP_BOT = pct_a_manim_y(PCT_SUPERIOR[1])       # +4.48
Y_3D_TOP = pct_a_manim_y(PCT_CENTRAL_3D[0])      # +4.48
Y_3D_BOT = pct_a_manim_y(PCT_CENTRAL_3D[1])      # -0.96
Y_FORM_TOP = pct_a_manim_y(PCT_MEDIA_BAJA[0])    # -0.96
Y_FORM_BOT = pct_a_manim_y(PCT_MEDIA_BAJA[1])    # -3.68
Y_SUB_TOP = pct_a_manim_y(PCT_SUBTITULOS[0])     # -3.84
Y_SUB_BOT = pct_a_manim_y(PCT_SUBTITULOS[1])     # -8.00

CENTRO_SUPERIOR = (Y_SUP_TOP + Y_SUP_BOT) * 0.5  # +6.24
CENTRO_3D = (Y_3D_TOP + Y_3D_BOT) * 0.5          # +1.76
CENTRO_FORMULAS = -2.05                          # holgura segura encima del pie y subtítulos en y=0.74 (-3.84)
SUBTITULO_POS_Y_3D = 0.74                        # estándar global unificado en los 7 temas


@dataclass(frozen=True)
class PaletaReferencia3D:
    fondo: str = "#0B1119"
    relleno_tarjeta: str = "#0E1A26"
    opacidad_tarjeta: float = 0.85
    tinta: str = "#F8FAFC"
    tinta_sub: str = "#00E5FF"
    tenue: str = "#94A3B8"
    acento: str = "#00E5FF"
    cian: str = "#00E5FF"
    verde: str = "#22C55E"
    amarillo: str = "#FFD600"
    blanco: str = "#F8FAFC"
    es_claro: bool = False


PALETA_REF = PaletaReferencia3D()

BORDES_SEMANTICOS = {
    "cian": PALETA_REF.cian,
    "verde": PALETA_REF.verde,
    "amarillo": PALETA_REF.amarillo,
}


def _es_color_claro(hex_col: str) -> bool:
    h = (hex_col or "#000000").lstrip("#")
    if len(h) != 6:
        return False
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) > 0.48


def paleta_3d_de_tema(tema: Any | None = None) -> PaletaReferencia3D:
    """Deriva la paleta 3D adaptada al tema activo (claro u oscuro, opacidad 0.85 y alto contraste)."""
    if tema is None:
        return PALETA_REF
    col = getattr(tema, "colores", None)
    if col is None:
        return PALETA_REF
    es_hoja = getattr(tema, "marco", "pizarra") == "hoja"
    papel = getattr(getattr(tema, "hoja", None), "color", "") if es_hoja else ""
    superficie = papel or getattr(col, "panel", "#0E1A26")
    claro = _es_color_claro(superficie) or _es_color_claro(getattr(col, "fondo", "#0B1119"))
    acento = str(getattr(col, "acento", "#00E5FF"))
    if claro:
        # En cuaderno_del_profe la tinta de fórmulas/texto es negro puro #000000
        tinta = str(getattr(col, "formulas", "#0F172A"))
        relleno = papel or str(getattr(col, "panel", "#FFFFFF"))
        return PaletaReferencia3D(
            fondo=str(getattr(col, "fondo", "#F8FAFC")),
            relleno_tarjeta=relleno,
            opacidad_tarjeta=0.85,
            tinta=tinta,
            tinta_sub=acento,
            tenue=str(getattr(col, "tenue", "#475569")),
            acento=acento,
            cian="#0284C7",
            verde=str(getattr(col, "exito", "#16A34A")),
            amarillo="#D97706",
            blanco="#FFFFFF",
            es_claro=True,
        )
    return PaletaReferencia3D(
        fondo=str(getattr(col, "fondo", "#0B1119")),
        relleno_tarjeta=str(getattr(col, "panel", "#0E1A26")),
        opacidad_tarjeta=0.85,
        tinta=str(getattr(col, "formulas", "#F8FAFC")),
        tinta_sub=acento,
        tenue=str(getattr(col, "tenue", "#94A3B8")),
        acento=acento,
        cian="#00E5FF",
        verde=str(getattr(col, "exito", "#22C55E")),
        amarillo="#FFD600",
        blanco="#F8FAFC",
        es_claro=False,
    )


def color_borde_3d(nombre_o_hex: str = "cian", pal: PaletaReferencia3D = PALETA_REF) -> str:
    """Devuelve el hex del borde (acento, cian, verde, amarillo o un hex explícito)."""
    mapa = {
        "acento": pal.acento,
        "cian": pal.cian,
        "verde": pal.verde,
        "amarillo": pal.amarillo,
        "ambar": pal.amarillo,
        "rojo": "#EF4444",
        "error": "#EF4444",
    }
    return mapa.get(nombre_o_hex.lower(), BORDES_SEMANTICOS.get(nombre_o_hex.lower(), nombre_o_hex))


def tarjeta_oscura_borde(
    contenido,
    color_borde: str = "acento",
    *,
    tema: Any | None = None,
    opacidad: float = 0.85,
    relleno: str | None = None,
    radio: float = 0.22,
    pad_x: float = 0.36,
    pad_y: float = 0.20,
    grosor: float = 2.5,
    ancho_fijo: float | None = None,
    alto_fijo: float | None = None,
):
    """Tarjeta redondeada semitransparente (opacidad 0.85) adaptada a la paleta clara u oscura del tema."""
    from manim import Group, RoundedRectangle  # type: ignore[import-not-found]

    pal = paleta_3d_de_tema(tema)
    borde_hex = color_borde_3d(color_borde, pal)
    relleno_hex = relleno or pal.relleno_tarjeta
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
        fill_color=relleno_hex,
        fill_opacity=opacidad,
    ).set_z_index(0)
    contenido.move_to(caja.get_center()).set_z_index(10)
    return Group(caja, contenido)


def tarjeta_titulo_superior(
    titulo: str,
    subtitulo: str = "",
    etiqueta: str = "TUPROFEINDUSTRIAL",
    *,
    tema: Any | None = None,
    rotulo: str = "",
):
    """Construye el bloque oficial de la Zona Superior (0 % – 22 %) heredando la paleta del tema activo."""
    from manim import DOWN, LEFT, RIGHT, Group, RoundedRectangle, Text  # type: ignore[import-not-found]

    pal = paleta_3d_de_tema(tema)
    es_cuaderno = getattr(tema, "marco", "") == "hoja" and pal.tinta.upper() == "#000000"

    t_etiq = Text(
        etiqueta,
        font="Montserrat",
        weight="BOLD",
        font_size=20,
        color="#FFFFFF" if pal.es_claro else "#0B1119",
    ).set_z_index(11)
    pill = RoundedRectangle(
        width=t_etiq.width + 0.50,
        height=0.44,
        corner_radius=0.14,
        stroke_color="#000000" if es_cuaderno else pal.acento,
        stroke_width=2.2 if es_cuaderno else 0,
        fill_color=pal.acento if pal.es_claro else "#CBD5E1",
        fill_opacity=0.95,
    ).set_z_index(1)
    t_etiq.move_to(pill.get_center())
    marca = Group(pill, t_etiq)

    t_tit = Text(titulo.upper(), font="Montserrat", weight="HEAVY", font_size=38, color=pal.tinta).set_z_index(11)
    if subtitulo:
        col_sub = "#000000" if es_cuaderno else pal.tinta_sub
        t_sub = Text(subtitulo, font="Montserrat", weight="MEDIUM", font_size=25, color=col_sub).set_z_index(11)
        interior = Group(t_tit, t_sub).arrange(DOWN, buff=0.13)
    else:
        interior = Group(t_tit)

    tarjeta = tarjeta_oscura_borde(
        interior,
        color_borde="acento",
        tema=tema,
        ancho_fijo=ANCHO_TARJETA_3D,
        pad_x=0.34,
        pad_y=0.20,
        radio=0.20,
        grosor=2.6,
    )
    marca.move_to([tarjeta.get_left()[0] + marca.width * 0.5 + 0.14, tarjeta.get_top()[1] + marca.height * 0.40, 0])
    marca.align_to(tarjeta, LEFT).shift([0.14, 0, 0])
    piezas = [tarjeta, marca]

    if rotulo.strip():
        t_rot = Text(rotulo.strip().upper(), font="Montserrat", weight="BOLD", font_size=18, color="#FFFFFF").set_z_index(11)
        c_rot = RoundedRectangle(
            width=t_rot.width + 0.42,
            height=0.42,
            corner_radius=0.14,
            stroke_color="#000000" if es_cuaderno else pal.acento,
            stroke_width=2.2 if es_cuaderno else 1.5,
            fill_color=pal.acento,
            fill_opacity=0.95,
        ).set_z_index(1)
        t_rot.move_to(c_rot.get_center())
        chip_r = Group(c_rot, t_rot)
        chip_r.move_to([tarjeta.get_right()[0] - chip_r.width * 0.5 - 0.14, tarjeta.get_top()[1] + chip_r.height * 0.40, 0])
        chip_r.align_to(tarjeta, RIGHT).shift([-0.14, 0, 0])
        piezas.append(chip_r)

    bloque = Group(*piezas)
    bloque.move_to([0, Y_SUP_TOP - 1.55, 0])
    return bloque


def pie_auditoria_3d(fuente: str | None, linea_base: str | None, *, tema: Any | None = None):
    """Imprime ``fuente:`` y ``linea_base:`` en texto pequeño dentro de la banda segura (y < 0.74)."""
    from manim import DOWN, Group, RoundedRectangle, Text  # type: ignore[import-not-found]

    partes = []
    if (fuente or "").strip():
        partes.append(f"Fuente: {fuente.strip()}")
    if (linea_base or "").strip():
        partes.append(f"Base: {linea_base.strip()}")
    if not partes:
        return None
    pal = paleta_3d_de_tema(tema)
    col = "#000000" if (pal.es_claro and pal.tinta.upper() == "#000000") else pal.tinta
    unido = " · ".join(partes)
    if len(unido) > 55 and len(partes) == 2:
        t1 = Text(partes[0], font="Montserrat", font_size=13, color=col).set_z_index(12)
        t2 = Text(partes[1], font="Montserrat", font_size=13, color=col).set_z_index(12)
        contenido = Group(t1, t2).arrange(DOWN, buff=0.04)
    else:
        contenido = Text(unido, font="Montserrat", font_size=14, color=col).set_z_index(12)
    if contenido.width > ANCHO_TARJETA_3D - 0.35:
        contenido.scale_to_fit_width(ANCHO_TARJETA_3D - 0.35)
    fondo_pill = RoundedRectangle(
        width=contenido.width + 0.30,
        height=contenido.height + 0.14,
        corner_radius=0.10,
        stroke_color=pal.tenue,
        stroke_width=1.0,
        fill_color=pal.relleno_tarjeta,
        fill_opacity=0.82,
    ).set_z_index(11)
    contenido.move_to(fondo_pill.get_center())
    bloque = Group(fondo_pill, contenido)
    # y = -3.22 deja aire limpio debajo de CENTRO_FORMULAS (-2.05) y sobre subtítulos y=0.74 (-3.84)
    bloque.move_to([0.0, -3.22, 0.0])
    return bloque


def callout_3d(
    etiqueta: str,
    punto_origen: tuple[float, float, float],
    punto_caja: tuple[float, float, float],
    *,
    color: str = "cian",
    tema: Any | None = None,
):
    """Etiqueta breve con flecha fina apuntando a una parte del sólido 3D dentro de la banda central."""
    from manim import Arrow, Group, Text  # type: ignore[import-not-found]

    pal = paleta_3d_de_tema(tema)
    col_hex = color_borde_3d(color, pal)
    txt = Text(etiqueta, font="Montserrat", weight="BOLD", font_size=19, color=pal.tinta).set_z_index(11)
    caja = tarjeta_oscura_borde(txt, color_borde=col_hex, tema=tema, pad_x=0.22, pad_y=0.11, radio=0.12, grosor=1.8)
    caja.move_to(punto_caja)
    flecha = Arrow(caja.get_edge_center([punto_origen[0] - punto_caja[0], punto_origen[1] - punto_caja[1], 0]), punto_origen, buff=0.08, stroke_width=2.5, tip_length=0.16, color=col_hex).set_z_index(10)
    return Group(flecha, caja)


def tarjeta_minimapa_2d(grafico_2d: Any, *, tema: Any | None = None):
    """Envuelve un gráfico 2D explicativo en una tarjeta semitransparente dentro de la banda media-baja."""
    if grafico_2d.width > ANCHO_TARJETA_3D - 0.8:
        grafico_2d.scale_to_fit_width(ANCHO_TARJETA_3D - 0.8)
    if grafico_2d.height > 2.2:
        grafico_2d.scale_to_fit_height(2.2)
    caja = tarjeta_oscura_borde(grafico_2d, color_borde="cian", tema=tema, ancho_fijo=ANCHO_TARJETA_3D - 0.4, pad_x=0.24, pad_y=0.16, radio=0.18, grosor=2.0)
    caja.move_to([0.0, -2.05, 0.0])
    return caja
