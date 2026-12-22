"""Sistema acoplado en vivo: círculo unitario trigonométrico + curvas neón sin, cos y tan."""

from __future__ import annotations

from typing import Any

import numpy as np
from manim import (
    Axes,
    Circle,
    Dot,
    Line,
    Sector,
    VGroup,
    ValueTracker,
    always_redraw,
)

from ..componentes import CAPA_TEXTO

COLOR_CIAN = "#38BDF8"
COLOR_ORO = "#FBBF24"
COLOR_SIN = "#FB7185"
COLOR_COS = "#34D399"
COLOR_TAN = "#C084FC"


def _trazo_neon(puntos: list[np.ndarray], color: str, grosor: float = 3.8) -> VGroup:
    """Dibuja una curva con halo neón translúcido detrás del trazo principal."""
    g = VGroup()
    if len(puntos) < 2:
        return g
    halo = VGroup()
    linea = VGroup()
    for a, b in zip(puntos[:-1], puntos[1:]):
        halo.add(Line(a, b, color=color, stroke_width=grosor * 2.6, stroke_opacity=0.22))
        linea.add(Line(a, b, color=color, stroke_width=grosor, stroke_opacity=0.98))
    g.add(halo, linea)
    return g


def construir(params: dict[str, Any], col: Any, ancho: float, alto: float, papel: Any):
    from ..dibujos import Dibujo

    theta_ini = float(params.get("theta_inicio", 0.35))
    theta_fin = float(params.get("theta_fin", 2.0 * np.pi - 0.15))
    tracker = ValueTracker(theta_ini)

    # --- Mitad superior: Círculo unitario con sector dorado y proyecciones sin/cos ---
    radio = min(ancho * 0.34, alto * 0.24, 1.75)
    centro_c = np.array([0.0, alto * 0.23, 0.0])

    circ_halo = Circle(radius=radio, color=COLOR_CIAN, stroke_width=10.0, stroke_opacity=0.18).move_to(centro_c)
    circ_base = Circle(radius=radio, color=COLOR_CIAN, stroke_width=3.2).move_to(centro_c)
    eje_c_h = Line(centro_c + [-radio * 1.18, 0, 0], centro_c + [radio * 1.18, 0, 0], color=col.tenue, stroke_width=1.4, stroke_opacity=0.45)
    eje_c_v = Line(centro_c + [0, -radio * 1.18, 0], centro_c + [0, radio * 1.18, 0], color=col.tenue, stroke_width=1.4, stroke_opacity=0.45)

    def _sector_y_radio():
        th = tracker.get_value()
        c_act = circ_base.get_center()
        r_act = circ_base.width * 0.5
        sector = Sector(
            radius=r_act,
            start_angle=0.0,
            angle=th,
            color=COLOR_ORO,
            fill_opacity=0.18,
            stroke_width=0.0,
        ).move_arc_center_to(c_act)
        punta = c_act + np.array([np.cos(th), np.sin(th), 0.0]) * r_act
        proy_x = c_act + np.array([np.cos(th), 0.0, 0.0]) * r_act
        linea_cos = Line(c_act, proy_x, color=COLOR_COS, stroke_width=3.4)
        linea_sin = Line(proy_x, punta, color=COLOR_SIN, stroke_width=3.4)
        radio_vec = Line(c_act, punta, color=COLOR_ORO, stroke_width=4.0)
        punto = Dot(punta, radius=0.065, color=COLOR_ORO).set_z_index(CAPA_TEXTO)
        return VGroup(sector, linea_cos, linea_sin, radio_vec, punto)

    circulo_vivo = always_redraw(_sector_y_radio)

    # --- Mitad inferior: Curvas acopladas sin(θ), cos(θ) y tan(θ) ---
    x_len = min(ancho * 0.94, 7.2)
    y_len = min(alto * 0.44, 3.0)
    ejes = Axes(
        x_range=[0.0, 2.0 * np.pi, np.pi / 2.0],
        y_range=[-2.1, 2.1, 1.0],
        x_length=x_len,
        y_length=y_len,
        axis_config={"color": col.tenue, "stroke_width": 2.0, "include_tip": False, "stroke_opacity": 0.7},
    ).move_to([0.0, -alto * 0.23, 0.0])

    def _curvas_neon():
        th_max = max(0.05, tracker.get_value())
        n_pts = 48
        ts = np.linspace(0.0, th_max, n_pts)
        pts_sin = [ejes.c2p(t, np.sin(t)) for t in ts]
        pts_cos = [ejes.c2p(t, np.cos(t)) for t in ts]

        g_sin = _trazo_neon(pts_sin, COLOR_SIN, grosor=3.4)
        g_cos = _trazo_neon(pts_cos, COLOR_COS, grosor=3.4)

        # tan(θ) segmentada para no unir saltos de asíntotas en π/2 y 3π/2
        g_tan = VGroup()
        seg: list[np.ndarray] = []
        for t in ts:
            c = np.cos(t)
            if abs(c) < 0.22:
                if len(seg) >= 2:
                    g_tan.add(_trazo_neon(seg, COLOR_TAN, grosor=2.8))
                seg = []
                continue
            val = np.tan(t)
            if -2.05 <= val <= 2.05:
                seg.append(ejes.c2p(t, val))
            elif len(seg) >= 2:
                g_tan.add(_trazo_neon(seg, COLOR_TAN, grosor=2.8))
                seg = []
        if len(seg) >= 2:
            g_tan.add(_trazo_neon(seg, COLOR_TAN, grosor=2.8))

        p_sin = Dot(pts_sin[-1], radius=0.06, color=COLOR_SIN).set_z_index(CAPA_TEXTO)
        p_cos = Dot(pts_cos[-1], radius=0.06, color=COLOR_COS).set_z_index(CAPA_TEXTO)
        return VGroup(g_tan, g_cos, g_sin, p_sin, p_cos)

    curvas_vivas = always_redraw(_curvas_neon)

    grupo = VGroup(eje_c_h, eje_c_v, circ_halo, circ_base, ejes, circulo_vivo, curvas_vivas)
    if grupo.width > ancho:
        grupo.scale_to_fit_width(ancho * 0.94)
    if grupo.height > alto:
        grupo.scale_to_fit_height(alto * 0.94)

    def _vivo(p: float) -> None:
        tracker.set_value(theta_ini + (theta_fin - theta_ini) * float(p))
        circulo_vivo.update()
        curvas_vivas.update()

    return Dibujo(
        mobs=grupo,
        aparece=[grupo],
        vivo=_vivo,
        duracion=float(params.get("duracion", 2.8)),
        fisico=False,
        partes={"circulo": circ_base, "ejes": ejes},
    )
