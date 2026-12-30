"""Validador estricto previo al renderizado (2D Manim y 3D Blender).

Bloquea la compilación lanzando ``ErrorMotor`` si detecta cualquiera de estas faltas:
1. Gancho visual fuera del rango de 3 a 7 palabras (máximo absoluto 10).
2. Subtítulos con más de 3 palabras por línea (configuración o agrupación real).
3. Ausencia de ``pausa_lectura: 1.5`` en el guion.
4. Falta de ``fuente:`` o ``linea_base:`` cuando ``molde == "dato_nocturno"``.
5. Elementos críticos o subtítulos posicionados por debajo de ``y = 0.74``.
"""

from __future__ import annotations

from typing import Any

from .errores import ErrorMotor
from .regla_gancho import contar_palabras_gancho, validar_gancho_visual

PAUSA_LECTURA_OBLIGATORIA = 1.5
MAX_PALABRAS_SUBTITULO = 3
MAX_POSICION_Y_SEGURA = 0.74
# Equivalente en coordenadas Manim (frame_height = 16.0: y = 8 - 16 * 0.74 = -3.84; piso con margen -4.05)
MIN_Y_CRITICO_MANIM = -4.05


def detectar_faltas_pre_render(
    guion: Any,
    tema: Any | None = None,
    estilo_subtitulos: Any | None = None,
    grupos_subtitulos: list[list[Any]] | None = None,
) -> list[tuple[str, str]]:
    """Devuelve lista de ``(motivo, ayuda)`` con todas las violaciones pre-render."""
    faltas: list[tuple[str, str]] = []

    # 1. Gancho visual: 3 a 7 palabras (máximo absoluto 10)
    texto_gancho = str(getattr(getattr(guion, "gancho", None), "texto", "") or "")
    check_g = validar_gancho_visual(texto_gancho)
    if not check_g.ok:
        ayuda_g = (
            f"Propuesta recortada ({contar_palabras_gancho(check_g.propuesta)} palabras): «{check_g.propuesta}»"
            if check_g.propuesta
            else "Escribe un gancho visual de entre 3 y 7 palabras."
        )
        faltas.append((check_g.motivo, ayuda_g))

    # 2. Ausencia de pausa_lectura: 1.5
    pausa = getattr(guion, "pausa_lectura", None)
    if pausa is None or abs(float(pausa) - PAUSA_LECTURA_OBLIGATORIA) > 1e-6:
        faltas.append((
            f"El guion debe declarar «pausa_lectura: {PAUSA_LECTURA_OBLIGATORIA}» (actual: {pausa!r}).",
            "Agrega «pausa_lectura: 1.5» en la raíz del archivo YAML.",
        ))

    # 3. Campos de auditoría obligatorios en dato_nocturno
    molde = str(getattr(guion, "molde", "") or "").strip()
    if molde == "dato_nocturno":
        fuente = str(getattr(guion, "fuente", "") or "").strip()
        linea_base = str(getattr(guion, "linea_base", "") or "").strip()
        if not fuente or not linea_base:
            faltas_campos = [c for c, v in (("fuente", fuente), ("linea_base", linea_base)) if not v]
            faltas.append((
                f"El molde «dato_nocturno» exige {', '.join(f'«{c}:»' for c in faltas_campos)} en el YAML.",
                'Declara ambos campos en el guion (ej. fuente: "Torricelli, 1641" y linea_base: "y = 1/x, x >= 1").',
            ))

    # 4. Subtítulos: máximo 3 palabras por línea y altura <= 0.74
    subs = estilo_subtitulos or (getattr(tema, "subtitulos", None) if tema is not None else None)
    if subs is not None:
        max_p = int(getattr(subs, "max_palabras", MAX_PALABRAS_SUBTITULO))
        if max_p > MAX_PALABRAS_SUBTITULO:
            faltas.append((
                f"Los subtítulos permiten {max_p} palabras por línea (máximo permitido: {MAX_PALABRAS_SUBTITULO}).",
                "Ajusta «subtitulos.max_palabras: 3» en el tema.",
            ))
        pos_y = float(getattr(subs, "posicion_y", MAX_POSICION_Y_SEGURA))
        if pos_y > MAX_POSICION_Y_SEGURA + 1e-6:
            faltas.append((
                f"Los subtítulos están en y={pos_y:.2f}, por debajo del límite seguro y={MAX_POSICION_Y_SEGURA:.2f}.",
                "Unifica «subtitulos.posicion_y: 0.74» en el tema.",
            ))

    if tema is not None and getattr(tema, "subtitulos", None) is not None:
        pos_tema = float(tema.subtitulos.posicion_y)
        if pos_tema > MAX_POSICION_Y_SEGURA + 1e-6:
            faltas.append((
                f"El tema define subtitulos.posicion_y={pos_tema:.2f} (> {MAX_POSICION_Y_SEGURA:.2f}).",
                "Unifica «posicion_y: 0.74» en todos los temas.",
            ))
        layout = getattr(tema, "layout", None)
        y_pasos = getattr(layout, "y_zona_pasos", None) if layout is not None else None
        if y_pasos is not None and float(y_pasos) < MIN_Y_CRITICO_MANIM:
            faltas.append((
                f"La zona crítica de pasos baja hasta y={float(y_pasos):.2f} (invade la zona inferior y>0.74).",
                "Sube «layout.y_zona_pasos» por encima de -3.84.",
            ))
        gram = getattr(tema, "gramatica", None)
        if gram is not None and (getattr(gram, "panel", False) or getattr(gram, "tabs", False)):
            from .didactica import PISO_PANEL

            if float(PISO_PANEL) < -3.84:
                faltas.append((
                    f"La barra/panel de progreso baja hasta y={float(PISO_PANEL):.2f} (debajo de y=0.74 = -3.84).",
                    "Sube PISO_PANEL por encima de -3.84 para respetar la zona segura y<=0.74.",
                ))

    from .zonas_3d import SUBTITULO_POS_Y_3D

    if float(SUBTITULO_POS_Y_3D) > MAX_POSICION_Y_SEGURA + 1e-6:
        faltas.append((
            f"SUBTITULO_POS_Y_3D={SUBTITULO_POS_Y_3D:.2f} excede y={MAX_POSICION_Y_SEGURA:.2f}.",
            "Fija SUBTITULO_POS_Y_3D = 0.74.",
        ))

    if grupos_subtitulos is not None:
        for idx, grupo in enumerate(grupos_subtitulos, 1):
            if len(grupo) > MAX_PALABRAS_SUBTITULO:
                muestra = " ".join(str(getattr(p, "texto", p)) for p in grupo)
                faltas.append((
                    f"La línea de subtítulo #{idx} tiene {len(grupo)} palabras («{muestra}»); máximo {MAX_PALABRAS_SUBTITULO}.",
                    "Reduce max_palabras a 3 al agrupar subtítulos.",
                ))
                break

    return faltas


def validar_pre_render(
    guion: Any,
    tema: Any | None = None,
    estilo_subtitulos: Any | None = None,
    grupos_subtitulos: list[list[Any]] | None = None,
) -> None:
    """Lanza ``ErrorMotor`` bloqueando el render si hay cualquier incumplimiento pre-render."""
    faltas = detectar_faltas_pre_render(
        guion,
        tema=tema,
        estilo_subtitulos=estilo_subtitulos,
        grupos_subtitulos=grupos_subtitulos,
    )
    if faltas:
        motivo, ayuda = faltas[0]
        if len(faltas) > 1:
            extras = "; ".join(m for m, _ in faltas[1:])
            motivo = f"{motivo} (Además: {extras})"
        raise ErrorMotor(motivo, ayuda=ayuda)
