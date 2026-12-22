"""Sistema acoplado en vivo: curva f(x) + tangente sincronizada a un velocímetro f'(x)."""

from __future__ import annotations

from typing import Any

import numpy as np
from manim import (
    Arc,
    Axes,
    BLACK,
    DOWN,
    Dot,
    FadeIn,
    Group,
    Line,
    MathTex,
    Text,
    UP,
    VGroup,
    ValueTracker,
    always_redraw,
)

from ..componentes import CAPA_TEXTO


def construir(params: dict[str, Any], col: Any, ancho: float, alto: float, papel: Any):
    from ..dibujos import Dibujo

    x_ini = float(params.get("x_inicio", -1.5))
    x_fin = float(params.get("x_fin", 1.8))
    tracker = ValueTracker(x_ini)

    ejes = Axes(
        x_range=[-2.2, 2.2, 1],
        y_range=[-0.5, 4.5, 1],
        x_length=min(ancho * 0.56, 3.8),
        y_length=min(alto * 0.72, 3.4),
        axis_config={"color": col.tenue, "stroke_width": 2.2, "include_tip": True},
    )
    curva = ejes.plot(lambda x: x * x, x_range=[-2.0, 2.0], color=col.acento, stroke_width=4.5)
    etiqueta_fx = MathTex("f(x) = x^2", font_size=26, color=col.formulas).set_z_index(CAPA_TEXTO)
    etiqueta_fx.next_to(ejes, UP, buff=0.12)

    punto = always_redraw(
        lambda: Dot(ejes.c2p(tracker.get_value(), tracker.get_value() ** 2), radius=0.075, color=col.exito).set_z_index(
            CAPA_TEXTO
        )
    )

    def _tangente():
        x0 = tracker.get_value()
        y0 = x0 * x0
        m = 2.0 * x0
        dx = 0.75
        p1 = ejes.c2p(x0 - dx, y0 - m * dx)
        p2 = ejes.c2p(x0 + dx, y0 + m * dx)
        return Line(p1, p2, color=col.exito, stroke_width=3.5).set_z_index(CAPA_TEXTO - 1)

    tangente = always_redraw(_tangente)

    # Velocímetro derecho acoplado en tiempo real a f'(x) = 2x
    radio_v = min(ancho * 0.19, 1.25)
    centro_v = np.array([ancho * 0.27, 0.0, 0.0])
    arco = Arc(radius=radio_v, start_angle=0, angle=np.pi, color=col.tenue, stroke_width=4.0).move_arc_center_to(
        centro_v
    )
    base_v = Line(centro_v + LEFT * radio_v, centro_v + RIGHT * radio_v, color=col.tenue, stroke_width=2.5)

    def _aguja():
        pendiente = 2.0 * tracker.get_value()
        frac = np.clip((pendiente + 4.0) / 8.0, 0.0, 1.0)
        ang = np.pi * (1.0 - frac)
        punta = centro_v + np.array([np.cos(ang), np.sin(ang), 0.0]) * (radio_v * 0.84)
        return Line(centro_v, punta, color=col.error if pendiente < 0 else col.exito, stroke_width=4.5).set_z_index(
            CAPA_TEXTO
        )

    aguja = always_redraw(_aguja)
    pivote = Dot(centro_v, radius=0.06, color=col.titulos).set_z_index(CAPA_TEXTO)
    lectura = always_redraw(
        lambda: Text(
            f"f'(x) = {2.0 * tracker.get_value():.1f}",
            font_size=22,
            color=col.titulos,
        )
        .set_z_index(CAPA_TEXTO)
        .next_to(base_v, DOWN, buff=0.18)
    )

    izquierda = VGroup(ejes, curva, etiqueta_fx).move_to([-ancho * 0.20, 0.0, 0.0])
    # Reajustar centro del velocímetro respecto a la derecha
    grupo = Group(izquierda, arco, base_v, pivote, tangente, punto, aguja, lectura)
    if grupo.width > ancho:
        grupo.scale_to_fit_width(ancho * 0.95)
    if grupo.height > alto:
        grupo.scale_to_fit_height(alto * 0.95)

    def _vivo(p: float) -> None:
        tracker.set_value(x_ini + (x_fin - x_ini) * float(p))
        punto.update()
        tangente.update()
        aguja.update()
        lectura.update()

    return Dibujo(
        mobs=grupo,
        aparece=[grupo],
        vivo=_vivo,
        duracion=float(params.get("duracion", 2.5)),
        fisico=False,
        partes={"ejes": ejes, "curva": curva, "velocimetro": VGroup(arco, base_v)},
    )


LEFT = np.array([-1.0, 0.0, 0.0])
RIGHT = np.array([1.0, 0.0, 0.0])
