"""Regla estricta para el gancho visual de apertura (9:16, 1080×1920, 30 fps).

1. Límite de texto: entre 3 y 7 palabras en pantalla (nunca más de 10).
2. Tiempo de lectura: entre 1.0 y 2.0 s antes de la primera transición.
3. Validación previa: detiene el render si falla y entrega una propuesta ya recortada.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MIN_PALABRAS_GANCHO = 3
MAX_PALABRAS_GANCHO = 7
LIMITE_ABSOLUTO_GANCHO = 10
MIN_LECTURA_GANCHO_S = 1.2  # dentro de 1–2 s antes de la primera transición
MAX_LECTURA_GANCHO_S = 2.0

_ESPACIOS_RE = re.compile(r"\s+")
_PALABRA_RE = re.compile(r"[^\s]+")
# Rellenos seguros de quitar sin alterar el sentido matemático ni el signo/negación.
_RELLENOS = frozenset({
    "realmente",
    "simplemente",
    "exactamente",
    "totalmente",
    "literalmente",
    "básicamente",
    "basica",
    "completamente",
    "prácticamente",
    "muy",
    "bastante",
    "algo",
    "entonces",
    "además",
    "ademas",
    "bueno",
    "pues",
    "verdad",
    "fácilmente",
    "facilmente",
    "acá",
    "aca",
    "aquí",
    "aqui",
    "ahora",
    "mismo",
})


@dataclass(frozen=True)
class ResultadoValidacionGancho:
    ok: bool
    palabras: int
    nivel: str  # "ok" | "error"
    motivo: str
    propuesta: str | None = None


def contar_palabras_gancho(texto: str) -> int:
    """Cuenta palabras visibles en el gancho (separadas por espacios, ignorando vacíos)."""
    limpio = (texto or "").strip()
    if not limpio:
        return 0
    return len(_PALABRA_RE.findall(limpio))


def _balancear_signos(texto: str, abria_pregunta: bool, abria_excl: bool) -> str:
    s = texto.strip(" ,;:-–—")
    if not s:
        return ""
    if abria_pregunta:
        if not s.startswith("¿"):
            s = "¿" + s
        if not s.endswith("?"):
            s = s.rstrip("!.") + "?"
    elif abria_excl:
        if not s.startswith("¡"):
            s = "¡" + s
        if not s.endswith("!"):
            s = s.rstrip("?.") + "!"
    return s


def recortar_gancho(texto: str, max_palabras: int = MAX_PALABRAS_GANCHO) -> str:
    """Resume/recorta automáticamente un gancho a ``3..max_palabras`` preservando el núcleo."""
    limpio = _ESPACIOS_RE.sub(" ", (texto or "").strip())
    if contar_palabras_gancho(limpio) <= max_palabras:
        return limpio

    abria_pregunta = "¿" in limpio or limpio.endswith("?")
    abria_excl = (not abria_pregunta) and ("¡" in limpio or limpio.endswith("!"))

    # 1. Si hay varias frases separadas por signos fuertes, prioriza la pregunta o la cláusula más rica.
    partes = [p.strip() for p in re.split(r"(?<=[?!])\s+|\s*[;:]\s*", limpio) if p.strip()]
    if len(partes) > 1:
        candidatas_preg = [p for p in partes if "?" in p or p.startswith("¿")]
        pool = candidatas_preg or partes
        for cand in pool:
            n = contar_palabras_gancho(cand)
            if MIN_PALABRAS_GANCHO <= n <= max_palabras:
                return _balancear_signos(cand, "¿" in cand or cand.endswith("?"), "¡" in cand or cand.endswith("!"))
        # Si ninguna entra exacta, trabaja sobre la primera candidata de la lista.
        limpio = pool[0]

    # 2. Quita palabras de relleno seguras (sin tocar negaciones ni números).
    tokens = limpio.split()
    filtrados = []
    for tok in tokens:
        clave = re.sub(r"^[¿¡\"'(]+|[?!\"'),.;:]+$", "", tok).lower()
        if clave in _RELLENOS and len(tokens) > max_palabras:
            continue
        filtrados.append(tok)
    if len(filtrados) <= max_palabras and len(filtrados) >= MIN_PALABRAS_GANCHO:
        return _balancear_signos(" ".join(filtrados), abria_pregunta, abria_excl)

    # 3. Recorte final limpio a max_palabras preservando cierre de puntuación si corresponde.
    recortados = filtrados[:max_palabras]
    while len(recortados) > MIN_PALABRAS_GANCHO and recortados[-1].rstrip("?!,;.").lower() in {
        "de",
        "del",
        "la",
        "el",
        "los",
        "las",
        "en",
        "y",
        "o",
        "a",
        "un",
        "una",
        "por",
        "con",
        "sin",
        "al",
        "es",
    }:
        recortados.pop()
    return _balancear_signos(" ".join(recortados), abria_pregunta, abria_excl)


def validar_gancho_visual(texto: str) -> ResultadoValidacionGancho:
    """Valida el rango estricto de 3–7 palabras (nunca > 10) y propone recorte si falla."""
    n = contar_palabras_gancho(texto)
    if n < MIN_PALABRAS_GANCHO:
        return ResultadoValidacionGancho(
            ok=False,
            palabras=n,
            nivel="error",
            motivo=f"El gancho visual tiene {n} palabra(s); debe tener entre {MIN_PALABRAS_GANCHO} y {MAX_PALABRAS_GANCHO}.",
            propuesta=None,
        )
    if n > LIMITE_ABSOLUTO_GANCHO:
        propuesta = recortar_gancho(texto, MAX_PALABRAS_GANCHO)
        return ResultadoValidacionGancho(
            ok=False,
            palabras=n,
            nivel="error",
            motivo=(
                f"El gancho visual tiene {n} palabras (supera el límite absoluto de {LIMITE_ABSOLUTO_GANCHO}); "
                f"debe tener entre {MIN_PALABRAS_GANCHO} y {MAX_PALABRAS_GANCHO}."
            ),
            propuesta=propuesta,
        )
    if n > MAX_PALABRAS_GANCHO:
        propuesta = recortar_gancho(texto, MAX_PALABRAS_GANCHO)
        return ResultadoValidacionGancho(
            ok=False,
            palabras=n,
            nivel="error",
            motivo=f"El gancho visual tiene {n} palabras; debe tener entre {MIN_PALABRAS_GANCHO} y {MAX_PALABRAS_GANCHO}.",
            propuesta=propuesta,
        )
    return ResultadoValidacionGancho(
        ok=True,
        palabras=n,
        nivel="ok",
        motivo="",
        propuesta=None,
    )
