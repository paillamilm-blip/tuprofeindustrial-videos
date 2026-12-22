"""Escena física-geométrica: tapa cuadrada (diagonal L√2) girando y cayendo vs. círculo."""

from __future__ import annotations

from typing import Any

import numpy as np
from manim import (
    Circle,
    FadeIn,
    Group,
    Line,
    MathTex,
    Square,
    Text,
    VGroup,
    ValueTracker,
    always_redraw,
)

from ..componentes import CAPA_TEXTO


def construir(params: dict[str, Any], col: Any, ancho: float, alto: float, papel: Any):
    from ..dibujos import Dibujo

    tracker = ValueTracker(0.0)  # 0 -> 1: giro de 45° + caída de la tapa cuadrada
    lado = min(ancho * 0.25, alto * 0.38, 1.55)
    izq_x = -ancho * 0.24
    der_x = ancho * 0.24

    # Abertura izquierda (cuadrada de ancho L) y derecha (circular de diámetro L)
    marco_izq = Line([izq_x - lado * 0.55, 0.35, 0], [izq_x + lado * 0.55, 0.35, 0], color=col.tenue, stroke_width=3.5)
    marco_der = Line([der_x - lado * 0.55, 0.35, 0], [der_x + lado * 0.55, 0.35, 0], color=col.tenue, stroke_width=3.5)

    def _tapa_cuadrada():
        t = tracker.get_value()
        ang = (np.pi / 4.0) * min(1.0, t * 1.4)
        caida = max(0.0, (t - 0.35) / 0.65) * 1.25
        sq = Square(side_length=lado * 0.88, color=col.error, stroke_width=4.0).set_fill(col.error, 0.18)
        diag = Line(sq.get_corner([-1, -1, 0]), sq.get_corner([1, 1, 0]), color=col.acento, stroke_width=3.0)
        g = VGroup(sq, diag).rotate(ang).move_to([izq_x, 0.45 - caida, 0])
        return g

    tapa_sq = always_redraw(_tapa_cuadrada)
    tapa_cir = (
        Circle(radius=lado * 0.46, color=col.exito, stroke_width=4.0)
        .set_fill(col.exito, 0.18)
        .move_to([der_x, 0.45, 0])
    )

    etq_izq = MathTex(r"d = L\sqrt{2} > L", font_size=24, color=col.error).set_z_index(CAPA_TEXTO)
    etq_izq.move_to([izq_x, 0.45 + lado * 0.85, 0])
    etq_der = Text("Diámetro constante", font_size=20, color=col.exito).set_z_index(CAPA_TEXTO)
    etq_der.move_to([der_x, 0.45 + lado * 0.85, 0])

    grupo = Group(marco_izq, marco_der, tapa_sq, tapa_cir, etq_izq, etq_der)
    if grupo.width > ancho:
        grupo.scale_to_fit_width(ancho * 0.94)
    if grupo.height > alto:
        grupo.scale_to_fit_height(alto * 0.94)

    def _vivo(p: float) -> None:
        tracker.set_value(float(p))
        tapa_sq.update()

    return Dibujo(
        mobs=grupo,
        aparece=[grupo],
        vivo=_vivo,
        duracion=float(params.get("duracion", 2.5)),
        fisico=False,
        partes={"cuadrado": tapa_sq, "circulo": tapa_cir},
    )
