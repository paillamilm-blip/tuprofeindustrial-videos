"""Sistema acoplado en vivo: cuadrícula 2D colapsando a una recta con determinante → 0."""

from __future__ import annotations

from typing import Any

import numpy as np
from manim import (
    DOWN,
    UP,
    FadeIn,
    Group,
    Line,
    Text,
    VGroup,
    ValueTracker,
    always_redraw,
)

from ..componentes import CAPA_TEXTO


def construir(params: dict[str, Any], col: Any, ancho: float, alto: float, papel: Any):
    from ..dibujos import Dibujo

    # t va de 0 (identidad, det = 1.0) a 1 (colapso a recta y = 0.5 x, det = 0.0)
    tracker = ValueTracker(0.0)
    escala = min(ancho * 0.16, alto * 0.15, 0.72)

    def _cuadricula():
        t = tracker.get_value()
        # Matriz M(t) = (1 - t) * I + t * [[1, 1], [0.5, 0.5]] -> det(M(t)) = 1 - t
        m = np.array([[1.0, t], [0.5 * t, 1.0 - 0.5 * t]])
        lineas = VGroup()
        for k in range(-2, 3):
            p1 = m @ np.array([-2.0, float(k)])
            p2 = m @ np.array([2.0, float(k)])
            lineas.add(
                Line(
                    [p1[0] * escala, p1[1] * escala, 0.0],
                    [p2[0] * escala, p2[1] * escala, 0.0],
                    color=col.acento if k == 0 else col.tenue,
                    stroke_width=3.0 if k == 0 else 1.8,
                )
            )
            q1 = m @ np.array([float(k), -2.0])
            q2 = m @ np.array([float(k), 2.0])
            lineas.add(
                Line(
                    [q1[0] * escala, q1[1] * escala, 0.0],
                    [q2[0] * escala, q2[1] * escala, 0.0],
                    color=col.exito if k == 0 else col.tenue,
                    stroke_width=3.0 if k == 0 else 1.8,
                )
            )
        return lineas

    cuadricula = always_redraw(_cuadricula)
    marco_ref = VGroup(Line([-2 * escala, 0, 0], [2 * escala, 0, 0], stroke_opacity=0)).set_z_index(0)

    contador = always_redraw(
        lambda: Text(
            f"det(A) = {max(0.0, 1.0 - tracker.get_value()):.2f}  |  Área = {max(0.0, 1.0 - tracker.get_value()):.2f}",
            font_size=24,
            color=col.error if tracker.get_value() > 0.85 else col.titulos,
        )
        .set_z_index(CAPA_TEXTO)
        .move_to([0.0, -2.2 * escala - 0.35, 0.0])
    )

    titulo_det = Text("Transformación lineal 2D", font_size=22, color=col.tenue).set_z_index(CAPA_TEXTO)
    titulo_det.move_to([0.0, 2.2 * escala + 0.35, 0.0])

    grupo = Group(marco_ref, cuadricula, titulo_det, contador)
    if grupo.width > ancho:
        grupo.scale_to_fit_width(ancho * 0.94)
    if grupo.height > alto:
        grupo.scale_to_fit_height(alto * 0.94)

    def _vivo(p: float) -> None:
        tracker.set_value(float(p))
        cuadricula.update()
        contador.update()

    return Dibujo(
        mobs=grupo,
        aparece=[grupo],
        vivo=_vivo,
        duracion=float(params.get("duracion", 2.5)),
        fisico=False,
        partes={"cuadricula": cuadricula, "contador": contador},
    )
