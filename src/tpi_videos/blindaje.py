"""Blindaje pre-exportación del motor @tuprofeindustrial.

Revisa uno o más guiones YAML antes de renderizar o publicar:
1. Esquema YAML válido (``cargar_guion``).
2. Regla de lenguaje matemático (``tex:`` en gancho, enunciado y resultado; cero LaTeX crudo en ``texto``).
3. Asesor visual local (``depurar_visuales_por_relato``).
4. Sincronización de tachado/cancelación (``cancelar:`` cuando la voz dice tachar/cancelar/simplificar/eliminar).
5. Frescura de MP4 en ``salida/<slug>/<slug>.mp4`` respecto al ``.yaml``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .asesor_visual import depurar_visuales_por_relato
from .guion import cargar_guion

_MATH_RE = re.compile(
    r"(=|√|\\lim|\\frac|\^|²|³|sen\(|cos\(|tan\(|f\(x\)|ln\(|log\(|\\leq|\\geq|\\infty)"
)
_RAW_LATEX_RE = re.compile(r"\\(leq|geq|infty|frac|lim|cdot|times|sqrt)\b")
_CANCEL_RE = re.compile(r"\b(tacha\w*|cancela\w*|simplifica\w*|elimina\w*)\b", re.I)


@dataclass
class ResultadoGuion:
    ruta: Path
    errores: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    mp4_desactualizado: bool = False

    @property
    def ok(self) -> bool:
        return not self.errores


def _slug_de_yaml(ruta: Path) -> str:
    return ruta.stem.replace("_", "-")


def auditar_guion_blindaje(ruta: Path, *, salida_dir: Path | None = None) -> ResultadoGuion:
    """Audita un guion YAML contra todas las reglas obligatorias del motor."""
    res = ResultadoGuion(ruta=ruta)
    try:
        cargar_guion(ruta)
    except Exception as exc:
        primera = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
        res.errores.append(f"YAML inválido: {primera}")
        return res

    datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    if not isinstance(datos, dict):
        res.errores.append("YAML inválido: la raíz no es un diccionario.")
        return res

    # 0. Regla estricta del gancho visual (3–7 palabras, nunca > 10)
    from .regla_gancho import contar_palabras_gancho, validar_gancho_visual

    gancho_obj = datos.get("gancho")
    if isinstance(gancho_obj, dict):
        check_g = validar_gancho_visual(str(gancho_obj.get("texto", "") or ""))
        if not check_g.ok:
            if check_g.propuesta:
                res.errores.append(
                    f"gancho: {check_g.motivo} Propuesta ({contar_palabras_gancho(check_g.propuesta)} palabras): «{check_g.propuesta}»"
                )
            else:
                res.errores.append(f"gancho: {check_g.motivo}")

    # 1. Regla tex: y cero LaTeX crudo en texto plano (GEMINI.md §5)
    for sec in ("gancho", "enunciado", "resultado"):
        obj = datos.get(sec)
        if not isinstance(obj, dict):
            continue
        txt = str(obj.get("texto", "") or "")
        tex = str(obj.get("tex", "") or "")
        if _RAW_LATEX_RE.search(txt):
            res.errores.append(f"{sec}.texto contiene LaTeX crudo: {txt[:50]!r}")
        if txt and not tex and _MATH_RE.search(txt):
            res.avisos.append(f"{sec}: fórmula en texto sin campo tex: ({txt[:45]})")

    # 2. Asesor visual local (sin gráficas de relleno ni desalineadas)
    try:
        decisiones = depurar_visuales_por_relato(datos)
        for d in decisiones:
            res.avisos.append(f"asesor_visual [{d.escena}]: {d.accion}")
    except Exception as exc:
        res.avisos.append(f"asesor_visual no pudo evaluar: {exc}")

    # 3. Voz menciona tachar/cancelar/simplificar/eliminar sin campo cancelar:
    pasos = datos.get("pasos") or datos.get("errores") or []
    bloques_voz: list[str] = []
    if isinstance(datos.get("gancho"), dict):
        bloques_voz.append(str(datos["gancho"].get("voz", "") or ""))
    for p in pasos:
        if isinstance(p, dict):
            bloques_voz.append(str(p.get("voz", "") or ""))
    voz_all = " ".join(bloques_voz)
    has_cancel = any(isinstance(p, dict) and p.get("cancelar") for p in pasos) or (
        isinstance(datos.get("gancho"), dict) and bool(datos["gancho"].get("cancelar"))
    )
    if _CANCEL_RE.search(voz_all) and not has_cancel:
        verbos = sorted(set(v.lower() for v in _CANCEL_RE.findall(voz_all)))
        res.avisos.append(f"voz dice {verbos} sin campo cancelar: en pasos/gancho")

    # 4. Frescura del MP4 si ya existe en salida/<slug>/<slug>.mp4
    if salida_dir is not None:
        slug = _slug_de_yaml(ruta)
        mp4 = salida_dir / slug / f"{slug}.mp4"
        if mp4.exists() and ruta.stat().st_mtime > mp4.stat().st_mtime:
            res.mp4_desactualizado = True
            res.avisos.append(f"MP4 desactualizado respecto al YAML: {mp4.name}")

    return res


def validar_lote_guiones(
    guiones_dir: Path,
    *,
    salida_dir: Path | None = None,
    patron: str | None = None,
) -> list[ResultadoGuion]:
    """Audita todos los YAMLs de ``guiones_dir`` (opcionalmente filtrando por subcadena)."""
    rutas = sorted(guiones_dir.glob("*.yaml"))
    if patron:
        p_low = patron.lower()
        rutas = [r for r in rutas if p_low in r.name.lower()]
    return [auditar_guion_blindaje(r, salida_dir=salida_dir) for r in rutas]
