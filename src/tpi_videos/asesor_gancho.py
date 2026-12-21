"""Asesor inteligente de ganchos 0-3 s con Test en Mudo (Gemini Vision) y memoria de ganadores."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from pydantic import BaseModel, Field
import yaml

from . import entorno, ia
from .errores import ErrorMotor
from .guion import Guion, a_yaml, cargar_guion


class VarianteGancho(BaseModel):
    angulo: str = Field(description="error | contraste | fenomeno")
    texto: str
    voz: str
    tex: str | None = None
    arranque: str = "golpe_tachado"  # golpe_tachado | pantalla_dividida | accion_inmediata
    visual: dict[str, Any] | None = None
    broll_archivo: str | None = None
    motivo: str = ""


class RespuestaPropuestasIA(BaseModel):
    variantes: list[VarianteGancho]
    resumen: str = ""


class RespuestaTestMudoIA(BaseModel):
    puntaje: int = Field(ge=0, le=100)
    se_entiende_en_mudo: bool
    movimiento_temprano: bool
    cero_spoiler: bool
    observaciones: list[str] = Field(default_factory=list)


@dataclass
class ResultadoTestMudo:
    puntaje: int
    se_entiende_en_mudo: bool
    movimiento_temprano: bool
    cero_spoiler: bool
    observaciones: list[str] = field(default_factory=list)
    usado_ia: bool = False


@dataclass
class ResultadoAsesorGancho:
    ruta_guion: Path
    puntaje_gancho: int
    variantes: list[VarianteGancho]
    test_mudo: ResultadoTestMudo
    ganador: VarianteGancho | None = None
    preview_mp4: Path | None = None
    cuadros: list[Path] = field(default_factory=list)
    resumen: str = ""
    usado_ia: bool = False
    modelo: str = ""


def adn_gancho(guion: Guion) -> dict[str, Any]:
    """Extrae el ADN estructural del gancho (0-3 s) para trazabilidad y aprendizaje."""
    vis = getattr(guion.gancho, "visual", None)
    tipo_vis = getattr(vis, "tipo", None) if vis is not None else None
    palabras = len((guion.gancho.voz or "").split())
    return {
        "molde": guion.molde or "",
        "arranque": guion.arranque or "estandar",
        "palabras_voz": palabras,
        "tiene_tex": bool(guion.gancho.tex),
        "visual_tipo": tipo_vis,
        "tiene_broll": getattr(guion, "broll", None) is not None,
        "tiene_fisica": tipo_vis == "simulacion_fisica",
        "tiene_escena_custom": tipo_vis == "escena_custom",
    }


def _brolls_disponibles() -> list[str]:
    carpeta = entorno.raiz_proyecto() / "assets" / "broll"
    if not carpeta.exists():
        return []
    return sorted(
        p.name for p in carpeta.iterdir() if p.is_file() and p.suffix.lower() in {".mp4", ".mov", ".png", ".jpg"}
    )


def cargar_ganadores_metricas(limite: int = 5) -> list[dict[str, Any]]:
    """Devuelve los ganchos con mejor retención inicial registrados en la bitácora."""
    try:
        from .metricas import leer_metricas

        registros = leer_metricas()
    except Exception:
        return []
    ordenados = sorted(registros, key=lambda r: (r.retencion_inicial, -r.skip_rate), reverse=True)
    return [
        {
            "pareja": r.pareja,
            "tema": r.tema,
            "gancho": r.gancho,
            "retencion_inicial": r.retencion_inicial,
            "skip_rate": r.skip_rate,
        }
        for r in ordenados[:limite]
    ]


def _propuestas_locales(guion: Guion) -> list[VarianteGancho]:
    """Genera 3 variantes deterministas de gancho alineadas al molde y al tema."""
    brolls = _brolls_disponibles()
    broll_sugerido = f"assets/broll/{brolls[0]}" if brolls else None
    tex_base = guion.gancho.tex or (guion.pasos[0].tex if guion.pasos else None)
    tema_corto = guion.titulo.splitlines()[0].strip()

    v_error = VarianteGancho(
        angulo="error",
        texto=guion.gancho.texto or f"¡Cuidado en {tema_corto}!",
        voz="El ochenta por ciento falla esto en el examen por un detalle clave.",
        tex=tex_base,
        arranque="golpe_tachado",
        motivo="Tacha el error o mito falso en 0.5 s para generar choque visual inmediato.",
    )
    v_contraste = VarianteGancho(
        angulo="contraste",
        texto=f"¿Cuál es la correcta en {guion.nivel or guion.materia}?",
        voz="Mira la diferencia entre la trampa típica y el método correcto.",
        tex=tex_base,
        arranque="pantalla_dividida",
        motivo="Contrasta dos opciones lado a lado desde el fotograma 0.",
    )
    v_fenomeno = VarianteGancho(
        angulo="fenomeno",
        texto="Observa lo que pasa en vivo",
        voz="Mira exactamente qué ocurre aquí antes de resolver la ecuación.",
        tex=None,
        arranque="accion_inmediata",
        broll_archivo=broll_sugerido if guion.broll is None else guion.broll.archivo,
        motivo="Arranca en movimiento real o simulación desde t = 0.0 s sin cuadro estático.",
    )
    return [v_error, v_contraste, v_fenomeno]


def _evaluar_mudo_local(guion: Guion) -> ResultadoTestMudo:
    obs: list[str] = []
    palabras = len((guion.gancho.voz or "").split())
    tiene_mov = bool(guion.arranque) or (guion.broll is not None and guion.broll.modo == "gancho")
    tiene_visual = bool(guion.gancho.tex) or guion.gancho.visual is not None or guion.broll is not None

    res_tex = (guion.resultado.tex or "").strip()
    spoiler = bool(res_tex and res_tex in (guion.gancho.tex or ""))

    puntaje = 55
    if tiene_mov:
        puntaje += 20
    else:
        obs.append("Falta `arranque:` (golpe_tachado, pantalla_dividida o accion_inmediata) para mover el cuadro antes de 0.8 s.")
    if tiene_visual:
        puntaje += 15
    else:
        obs.append("El gancho solo tiene texto sin fórmula, gráfico ni B-roll; en mudo pierde impacto.")
    if 6 <= palabras <= 13:
        puntaje += 10
    elif palabras > 13:
        obs.append(f"El gancho tiene {palabras} palabras; idealmente 8-12 palabras para entrar en <= 3.2 s.")
    if spoiler:
        puntaje -= 25
        obs.append("El gancho muestra `resultado.tex` demasiado pronto (spoiler en 0-3 s).")

    return ResultadoTestMudo(
        puntaje=max(0, min(100, puntaje)),
        se_entiende_en_mudo=tiene_visual and not spoiler,
        movimiento_temprano=tiene_mov,
        cero_spoiler=not spoiler,
        observaciones=obs,
        usado_ia=False,
    )


def _extraer_cuadros_preview(video_mp4: Path, carpeta: Path) -> list[Path]:
    from .postproduccion import duracion, extraer_cuadro

    dur = max(0.5, duracion(video_mp4))
    tiempos = [t for t in (0.0, 0.8, 1.6, 2.5) if t < dur - 0.05]
    if not tiempos:
        tiempos = [0.0]
    rutas: list[Path] = []
    for idx, t in enumerate(tiempos):
        dest = carpeta / f"gancho_t{idx}_{t:.1f}s.jpg"
        extraer_cuadro(video_mp4, t, dest, ancho=540)
        rutas.append(dest)
    return rutas


def _llamar_gemini_propuestas(
    guion: Guion,
    modelo: str,
    avisar: Callable[[str, str], None],
) -> tuple[RespuestaPropuestasIA, str]:
    from google.genai import types

    ganadores = cargar_ganadores_metricas()
    brolls = _brolls_disponibles()
    prompt = (
        "Eres el Asesor de Ganchos 0-3 s de @tuprofeindustrial (videos verticales 9:16 de Matemática, Física e Ingeniería).\n"
        "Propón exactamente 3 variantes de gancho (angulos: 'error', 'contraste', 'fenomeno') en español de Chile.\n"
        "Reglas obligatorias:\n"
        "- Cada `voz` debe tener entre 8 y 13 palabras, sin saludos ni rodeos, entrando directo al conflicto.\n"
        "- Elige `arranque` entre: 'golpe_tachado', 'pantalla_dividida', 'accion_inmediata'.\n"
        "- Si hay fórmulas en `tex`, usa SIEMPRE fracciones completas `\\frac{a}{b}` (nunca `/`).\n"
        "- Cero spoilers de la respuesta final en `texto` o `tex`.\n"
        f"B-rolls disponibles en assets/broll/: {brolls}\n"
        f"Histórico de ganchos con mejor retención: {json.dumps(ganadores, ensure_ascii=False)}\n"
        f"Guion actual:\n"
        f"- Título: {guion.titulo}\n"
        f"- Materia/Nivel: {guion.materia} / {guion.nivel or ''}\n"
        f"- Molde: {guion.molde or ''}\n"
        f"- Gancho actual: texto={guion.gancho.texto!r}, voz={guion.gancho.voz!r}, tex={guion.gancho.tex!r}\n"
        f"- Resultado (NO spoilear): {guion.resultado.tex!r}\n"
    )

    cliente = ia.cliente()
    ultimo_error: Exception | None = None
    for cand in ia.cadena_desde(modelo):
        try:
            resp = ia.con_limite(
                lambda c=cand: cliente.models.generate_content(
                    model=c,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=RespuestaPropuestasIA,
                        temperature=0.4,
                    ),
                ),
                35.0,
                f"Asesor de Gancho tardó demasiado en {cand}.",
            )
            parsed = RespuestaPropuestasIA.model_validate_json(resp.text)
            return parsed, cand
        except Exception as e:
            ultimo_error = e
            if ia.vale_probar_otro_modelo(e):
                avisar(f"{cand} saturado, probando respaldo…", cand)
                continue
            raise ia.explicar_error(e, cand) from e
    assert ultimo_error is not None
    raise ia.explicar_error(ultimo_error, modelo)


def _llamar_gemini_test_mudo(
    cuadros: list[Path],
    guion: Guion,
    modelo: str,
) -> RespuestaTestMudoIA:
    from google.genai import types

    partes: list[Any] = [
        "Evalúa estos 4 cuadros (0.0 s, 0.8 s, 1.6 s, 2.5 s) en MODO MUDO (sin audio).\n"
        "Responde estrictamente si:\n"
        "1) `se_entiende_en_mudo`: ¿se entiende el problema o trampa en < 1 s solo mirando la pantalla?\n"
        "2) `movimiento_temprano`: ¿hay cambio visual claro antes de 0.8 s?\n"
        "3) `cero_spoiler`: ¿evita revelar la respuesta final antes de tiempo?\n"
        f"Tema esperado: {guion.titulo}. Respuesta final (no debe spoilearse): {guion.resultado.tex or guion.resultado.texto}."
    ]
    for ruta in cuadros:
        partes.append(types.Part.from_bytes(data=ruta.read_bytes(), mime_type="image/jpeg"))

    cliente = ia.cliente()
    for cand in ia.cadena_desde(modelo):
        try:
            resp = ia.con_limite(
                lambda c=cand: cliente.models.generate_content(
                    model=c,
                    contents=partes,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=RespuestaTestMudoIA,
                        temperature=0.2,
                    ),
                ),
                35.0,
                f"Test en Mudo tardó demasiado en {cand}.",
            )
            return RespuestaTestMudoIA.model_validate_json(resp.text)
        except Exception as e:
            if ia.vale_probar_otro_modelo(e):
                continue
            raise ia.explicar_error(e, cand) from e
    raise ErrorMotor("No se pudo completar el Test en Mudo con Gemini Vision.")


def asesorar_gancho(
    ruta_guion: Path,
    *,
    usar_ia: bool = True,
    renderizar_preview: bool = True,
    modelo: str = ia.MODELO_POR_DEFECTO,
    avisar: Callable[[str, str], None] = lambda _m, _mod: None,
) -> ResultadoAsesorGancho:
    """Analiza y mejora el gancho 0-3 s con 3 ángulos, preview rápido y Test en Mudo."""
    guion = cargar_guion(ruta_guion)
    variantes: list[VarianteGancho]
    usado_ia = False
    modelo_usado = ""
    resumen = ""

    if usar_ia and ia.obtener_clave():
        prop, modelo_usado = _llamar_gemini_propuestas(guion, modelo, avisar)
        variantes = prop.variantes[:3]
        resumen = prop.resumen
        usado_ia = True
    else:
        variantes = _propuestas_locales(guion)
        resumen = "Diagnóstico determinista de 0-3 s (3 ángulos listos para el motor)."

    preview_mp4: Path | None = None
    cuadros: list[Path] = []
    if renderizar_preview:
        from .render import crear_clip_gancho, slug

        carpeta_prev = entorno.raiz_proyecto() / "salida" / slug(ruta_guion.stem) / "preview_gancho"
        carpeta_prev.mkdir(parents=True, exist_ok=True)
        preview_mp4 = carpeta_prev / "gancho_3s.mp4"
        crear_clip_gancho(guion, calidad="borrador", proveedor="silencio", salida=preview_mp4)
        cuadros = _extraer_cuadros_preview(preview_mp4, carpeta_prev)

    if usado_ia and cuadros and ia.obtener_clave():
        mudo_ia = _llamar_gemini_test_mudo(cuadros, guion, modelo_usado or modelo)
        test_mudo = ResultadoTestMudo(
            puntaje=mudo_ia.puntaje,
            se_entiende_en_mudo=mudo_ia.se_entiende_en_mudo,
            movimiento_temprano=mudo_ia.movimiento_temprano,
            cero_spoiler=mudo_ia.cero_spoiler,
            observaciones=mudo_ia.observaciones,
            usado_ia=True,
        )
    else:
        test_mudo = _evaluar_mudo_local(guion)

    ganador = variantes[0] if variantes else None
    return ResultadoAsesorGancho(
        ruta_guion=ruta_guion,
        puntaje_gancho=test_mudo.puntaje,
        variantes=variantes,
        test_mudo=test_mudo,
        ganador=ganador,
        preview_mp4=preview_mp4,
        cuadros=cuadros,
        resumen=resumen,
        usado_ia=usado_ia,
        modelo=modelo_usado,
    )


def aplicar_gancho(ruta_guion: Path, variante: VarianteGancho) -> Path:
    """Aplica la variante de gancho elegida al archivo YAML y valida el esquema completo."""
    datos = yaml.safe_load(ruta_guion.read_text(encoding="utf-8")) or {}
    datos.setdefault("gancho", {})
    datos["gancho"]["texto"] = variante.texto
    datos["gancho"]["voz"] = variante.voz
    if variante.tex:
        datos["gancho"]["tex"] = variante.tex
    if variante.arranque in ("golpe_tachado", "pantalla_dividida", "accion_inmediata"):
        datos["arranque"] = variante.arranque
    if variante.visual is not None:
        datos["gancho"]["visual"] = variante.visual
    if variante.broll_archivo:
        datos["broll"] = {
            "archivo": variante.broll_archivo,
            "modo": "gancho",
            "duracion": 2.0,
            "sintetico": True,
        }
    Guion.model_validate(datos)
    entorno.escribir_atomico(ruta_guion, a_yaml(datos))
    return ruta_guion


def nota_gancho_rapida(guion: Guion) -> list[str]:
    """Chequeo rápido determinista del gancho para integrar en `asesorar_guion`."""
    mudo = _evaluar_mudo_local(guion)
    return mudo.observaciones
