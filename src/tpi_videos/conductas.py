"""La guarda de conducta: comprueba que el video nuevo haga lo que promete su pilar.

No escribe ni reescribe guiones y no bloquea: mira el guion ya redactado y devuelve una frase visible
para el control de calidad. La pista que se le da al redactor antes de escribir sale de la misma tabla,
así que lo que se pide y lo que se comprueba no se separan.

Las conductas son las que el pilar declara en ``plantillas/pilares.yaml``: optimización en vivo,
carrera A/B, cuenta atrás del reto, zoom continuo y el dato nocturno. El horario de ámbar es un dato
editorial; la guarda lo recuerda y no programa nada.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .guion import Guion, Visual, cuenta_atras_por_defecto

Estado = Literal["activada", "parcial", "recomendada", "no_activada", "revisar", "dato"]

# El nombre corto de lo que se comprueba, por pilar y red.
_CONDUCTA: dict[tuple[str, str], str] = {
    ("cian", "instagram"): "paso a paso validado",
    ("cian", "tiktok"): "optimización en vivo",
    ("rojo", "instagram"): "tres errores marcados",
    ("rojo", "tiktok"): "tres errores marcados",
    ("morado", "instagram"): "mito vs realidad",
    ("morado", "tiktok"): "carrera A/B",
    ("verde", "instagram"): "reto para comentarios",
    ("verde", "tiktok"): "reto con cuenta atrás",
    ("ambar", "instagram"): "dato nocturno",
    ("ambar", "tiktok"): "¿Sabías qué?",
    ("azul", "instagram"): "ficha guardable",
    ("azul", "tiktok"): "zoom continuo",
}

# Lo que se le pide al redactor antes de escribir. Lleva la condición de no inventar cuando la
# conducta depende de datos del contenido; el video se produce igual si no calza.
_PISTA: dict[tuple[str, str], str] = {
    ("cian", "instagram"): (
        "Ordena el desarrollo paso a paso con barra de avance (Paso 1/N), validando cada línea hasta el "
        "resultado, sin marcar errores, y cierra con regla de oro en 1 línea para guardar."
    ),
    ("cian", "tiktok"): (
        "Si el contenido lo permite, incluye un paso con visual «optimizacion_en_vivo» (velocidad, "
        "blanco y primer_angulo): muestra el método largo, táchalo rápido y pasa al atajo ahorrando "
        "pasos. No inventes el cálculo; si no calza, no lo fuerces."
    ),
    ("rojo", "instagram"): (
        "Marca exactamente tres pasos con «error: true» en escala progresiva (leve → frecuente → fatal), "
        "cada uno con su versión corregida y un resumen final Mal/Bien. No inventes errores si no existen."
    ),
    ("rojo", "tiktok"): (
        "Marca los pasos con «error: true» mostrando en simulación visual qué se rompe en la gráfica o "
        "en la física al aplicar mal la fórmula, junto con su corrección."
    ),
    ("morado", "instagram"): (
        "Abre con un contraejemplo numérico mínimo en 1 s, contrasta el mito con la realidad en pasos "
        "separados y declara intención «mito» en «contenido» sin inventar el mito."
    ),
    ("morado", "tiktok"): (
        "Si hay dos creencias comparables, usa «carrera_ab» en duelo simultáneo (camino A vs camino B) "
        "mostrando cuál llega directo al resultado; si no, no lo fuerces."
    ),
    ("verde", "instagram"): (
        "Cierra con un reto práctico (con 2 o 3 opciones A/B/C si calza) para comentarios, sin revelar "
        "la respuesta en el video."
    ),
    ("verde", "tiktok"): (
        "Cierra con un acertijo visual y barra de cuenta atrás con «cuenta_atras: "
        f"{cuenta_atras_por_defecto()}» en el guion, revelando la respuesta solo al final."
    ),
    ("ambar", "instagram"): (
        "Datos nocturnos: abre conectando el concepto con una escena cotidiana o industrial real antes "
        "de mostrar la fórmula, con duración flexible según el tema (IG o TikTok). Las 21:00 son sugerencia de publicación; no las digas en la voz."
    ),
    ("ambar", "tiktok"): (
        "Datos del día: formato «¿Sabías qué?» con duración flexible según el tema (IG o TikTok), "
        "destacando un dato numérico grande en naranja vivo (#C2410C) y curva limpia sin texto denso."
    ),
    ("azul", "instagram"): (
        "Cierra con una ficha/formulario guardable («resumen») estilo hoja de referencia lista para "
        "captura antes del certamen."
    ),
    ("azul", "tiktok"): (
        "Deja el mapa completo visible desde el inicio con un dibujo claro y activa «zoom_continuo» si "
        "el dibujo permite acercarse por partes."
    ),
}


@dataclass(frozen=True)
class Evaluacion:
    """El resultado de mirar un guion: qué se esperaba, qué se encontró y qué hacer si falta."""

    pilar: str
    pilar_nombre: str
    red: str
    conducta: str
    estado: Estado
    evidencia: str = ""
    siguiente: str = ""

    @property
    def activada(self) -> bool:
        return self.estado in ("activada", "dato")

    def mensaje(self) -> str:
        """Una línea para el control de calidad, con la evidencia a la vista."""
        base = f"{self.pilar_nombre} · {self.red}: {self.conducta}"
        if self.estado == "activada":
            texto = f"✓ {base} activada"
        elif self.estado == "dato":
            texto = f"· {base}"
        elif self.estado == "parcial":
            texto = f"⚠ {base} a medias"
        elif self.estado == "recomendada":
            texto = f"⚠ {base} no está activada"
        elif self.estado == "no_activada":
            texto = f"⚠ {base} no quedó en el guion"
        else:
            texto = f"⚠ {base} sin comprobar"
        if self.evidencia:
            texto += f" ({self.evidencia})"
        if self.siguiente:
            texto += f". {self.siguiente.strip()}"
        return texto if texto.endswith((".", "!", "?")) else texto + "."


def _visuales(guion: Guion) -> list[tuple[str, Visual]]:
    """Todos los dibujos del guion, con su ubicación: el gancho, un paso o el reto."""
    ubicaciones: list[tuple[str, Visual]] = []
    if guion.gancho.visual is not None:
        ubicaciones.append(("gancho", guion.gancho.visual))
    ubicaciones.extend(
        (f"paso {numero}", paso.visual)
        for numero, paso in enumerate(guion.pasos, start=1)
        if paso.visual is not None
    )
    if guion.reto is not None and guion.reto.visual is not None:
        ubicaciones.append(("reto", guion.reto.visual))
    return ubicaciones


def _de_tipo(guion: Guion, tipo: str) -> list[tuple[str, Visual]]:
    return [(ubicacion, visual) for ubicacion, visual in _visuales(guion) if visual.tipo == tipo]


def _numeros(numeros: list[int]) -> str:
    if not numeros:
        return "sin pasos"
    if len(numeros) == 1:
        return f"paso {numeros[0]}"
    return "pasos " + ", ".join(str(n) for n in numeros[:-1]) + f" y {numeros[-1]}"


def _intenciones(guion: Guion) -> list[str]:
    return list(guion.contenido.intenciones) if guion.contenido is not None else []


def _evidencia_optimizacion(ubicacion: str, visual: Visual) -> str:
    partes = [ubicacion]
    if visual.velocidad:
        partes.append(f"velocidad {visual.velocidad}")
    if visual.primer_angulo is not None:
        partes.append(f"desde {visual.primer_angulo:g}°")
    if visual.blanco is not None:
        partes.append(f"blanco {visual.blanco:g} m")
    return ", ".join(partes)


def _cian(guion: Guion, red: str, pilar: str) -> Evaluacion:
    if red == "instagram":
        errores = [i for i, paso in enumerate(guion.pasos, start=1) if paso.error]
        pasos_ok = [i for i, paso in enumerate(guion.pasos, start=1) if not paso.error]
        if errores:
            return Evaluacion(
                pilar, "Cian", red, _CONDUCTA[(pilar, red)], "parcial",
                f"hay pasos marcados como error en {_numeros(errores)}",
                "El paso a paso de Instagram va sin errores; deja los errores para la mitad roja.",
            )
        if len(pasos_ok) >= 2:
            return Evaluacion(
                pilar, "Cian", red, _CONDUCTA[(pilar, red)], "activada",
                f"{_numeros(pasos_ok)} sin errores",
            )
        return Evaluacion(
            pilar, "Cian", red, _CONDUCTA[(pilar, red)], "no_activada",
            "menos de dos pasos",
            "El video se produce igual; si querías el formato cian, pide un desarrollo con al menos dos pasos.",
        )

    optimizaciones = _de_tipo(guion, "optimizacion_en_vivo")
    if optimizaciones:
        ubicacion, visual = optimizaciones[0]
        return Evaluacion(
            pilar, "Cian", red, _CONDUCTA[(pilar, red)], "activada", _evidencia_optimizacion(ubicacion, visual)
        )
    return Evaluacion(
        pilar, "Cian", red, _CONDUCTA[(pilar, red)], "no_activada",
        "no hay visual de optimización",
        "El video se produce igual; si querías ese formato, pide un cálculo que se depure en vivo.",
    )


def _rojo(guion: Guion, red: str, pilar: str) -> Evaluacion:
    errores = [i for i, paso in enumerate(guion.pasos, start=1) if paso.error]
    if len(errores) >= 3:
        return Evaluacion(
            pilar, "Rojo", red, _CONDUCTA[(pilar, red)], "activada",
            f"{_numeros(errores[:3])} marcados como error",
        )
    if errores:
        return Evaluacion(
            pilar, "Rojo", red, _CONDUCTA[(pilar, red)], "parcial",
            f"{_numeros(errores)} marcados como error",
            "Para el formato rojo se esperan tres; si el contenido no los trae, no los inventes.",
        )
    return Evaluacion(
        pilar, "Rojo", red, _CONDUCTA[(pilar, red)], "no_activada",
        "sin pasos marcados como error",
        "El video se produce igual; si querías el formato rojo, marca las fallas con «error: true».",
    )


def _morado(guion: Guion, red: str, pilar: str) -> Evaluacion:
    intenciones = _intenciones(guion)
    if red == "instagram":
        if "mito" in intenciones:
            return Evaluacion(pilar, "Morado", red, _CONDUCTA[(pilar, red)], "activada", "intención «mito» declarada")
        return Evaluacion(
            pilar, "Morado", red, _CONDUCTA[(pilar, red)], "revisar",
            "el guion no declara la intención «mito»",
            "Revisa que el contraste se vea en los pasos; el video se produce igual.",
        )

    carreras = _de_tipo(guion, "carrera_ab")
    if carreras:
        ubicacion, visual = carreras[0]
        rivales = " y ".join(r for r in visual.rivales if r.strip()) or "dos rivales"
        altura = f" desde {visual.altura}" if visual.altura else ""
        return Evaluacion(
            pilar, "Morado", red, _CONDUCTA[(pilar, red)], "activada",
            f"{ubicacion}: carrera de {rivales}{altura}",
        )
    if "mito" in intenciones:
        return Evaluacion(
            pilar, "Morado", red, _CONDUCTA[(pilar, red)], "parcial",
            "hay mito, pero no carrera A/B",
            "El video se produce igual; si querías la comparación visual, pide el visual «carrera_ab».",
        )
    return Evaluacion(
        pilar, "Morado", red, _CONDUCTA[(pilar, red)], "no_activada",
        "sin carrera A/B ni intención «mito»",
        "El video se produce igual; si querías el formato morado, pide el contraste de dos creencias.",
    )


def _verde(guion: Guion, red: str, pilar: str) -> Evaluacion:
    reto = guion.reto
    if red == "instagram":
        if reto is not None and reto.respuesta is None:
            return Evaluacion(pilar, "Verde", red, _CONDUCTA[(pilar, red)], "activada", "reto sin respuesta revelada")
        if reto is not None:
            return Evaluacion(
                pilar, "Verde", red, _CONDUCTA[(pilar, red)], "revisar",
                "el reto trae respuesta",
                "En Instagram la respuesta no se revela en el video; el video se produce igual.",
            )
        return Evaluacion(
            pilar, "Verde", red, _CONDUCTA[(pilar, red)], "no_activada",
            "sin bloque de reto",
            "El video se produce igual; si querías el formato verde, pide un reto para comentarios.",
        )

    if reto is not None and reto.respuesta is not None:
        if guion.cuenta_atras:
            return Evaluacion(
                pilar, "Verde", red, _CONDUCTA[(pilar, red)], "activada",
                f"reto con respuesta; cuenta atrás de {guion.cuenta_atras} s",
            )
        return Evaluacion(
            pilar, "Verde", red, _CONDUCTA[(pilar, red)], "revisar",
            "reto con respuesta sin cuenta atrás declarada",
            f"La barra no corre: escribe «cuenta_atras: {cuenta_atras_por_defecto()}» en el guion "
            "(el pilar verde la declara) o acepta que la respuesta entra sin cuenta.",
        )
    if reto is not None:
        return Evaluacion(
            pilar, "Verde", red, _CONDUCTA[(pilar, red)], "parcial",
            "reto sin respuesta",
            "TikTok necesita la respuesta para revelarla tras la cuenta atrás.",
        )
    return Evaluacion(
        pilar, "Verde", red, _CONDUCTA[(pilar, red)], "no_activada",
        "sin bloque de reto",
        "El video se produce igual; si querías el formato verde, pide un acertijo con su respuesta.",
    )


def _ambar(guion: Guion, red: str, pilar: str) -> Evaluacion:
    if red == "instagram":
        evidencia = "las 21:00 son horario sugerido de publicación, no automatización"
        return Evaluacion(pilar, "Ámbar", red, _CONDUCTA[(pilar, red)], "dato", evidencia)
    evidencia = "dato ligero" if "dato" in _intenciones(guion) else "sin intención «dato» declarada"
    return Evaluacion(pilar, "Ámbar", red, _CONDUCTA[(pilar, red)], "dato", evidencia)


def _azul(guion: Guion, red: str, pilar: str) -> Evaluacion:
    if red == "instagram":
        if guion.resumen is not None:
            tarjetas = len(guion.resumen.tarjetas)
            detalle = f"{tarjetas} tarjeta{'s' if tarjetas != 1 else ''}" if tarjetas else "resumen final"
            return Evaluacion(pilar, "Azul", red, _CONDUCTA[(pilar, red)], "activada", detalle)
        return Evaluacion(
            pilar, "Azul", red, _CONDUCTA[(pilar, red)], "revisar",
            "no hay resumen ni ficha guardable",
            "El video se produce igual; si querías el formato azul, pide un resumen final para guardar.",
        )

    dibujos = _visuales(guion)
    if guion.zoom_continuo and dibujos:
        ubicacion = dibujos[0][0]
        return Evaluacion(pilar, "Azul", red, _CONDUCTA[(pilar, red)], "activada", f"zoom sobre el dibujo ({ubicacion})")
    if guion.zoom_continuo and not dibujos:
        return Evaluacion(
            pilar, "Azul", red, _CONDUCTA[(pilar, red)], "no_activada",
            "zoom_continuo encendido, pero ningún paso tiene dibujo",
            "El video se produce igual; el zoom necesita un dibujo que acercar.",
        )
    if dibujos:
        ubicacion = dibujos[0][0]
        return Evaluacion(
            pilar, "Azul", red, _CONDUCTA[(pilar, red)], "recomendada",
            f"hay dibujo ({ubicacion}) y «zoom_continuo» está apagado",
            "Puedes activarlo en el guion; el video se produce igual.",
        )
    return Evaluacion(
        pilar, "Azul", red, _CONDUCTA[(pilar, red)], "no_activada",
        "ningún paso tiene dibujo",
        "El video se produce igual; el zoom necesita un dibujo que acercar.",
    )


_EVALUADORES = {
    "cian": _cian,
    "rojo": _rojo,
    "morado": _morado,
    "verde": _verde,
    "ambar": _ambar,
    "azul": _azul,
}


def pista_de_conducta(pilar_id: str, red: Literal["instagram", "tiktok"]) -> str:
    """Lo que se le pide al redactor para que intente la conducta del pilar. Vacío si no hay pilar."""
    return _PISTA.get((pilar_id, red), "")


def evaluar_conducta(
    guion: Guion,
    pilar_id: str,
    red: Literal["instagram", "tiktok"],
) -> Evaluacion | None:
    """Mira un guion ya escrito y devuelve la evaluación; None si no hay pilar que comprobar."""
    evaluador = _EVALUADORES.get(pilar_id)
    if evaluador is None or not pilar_id or not isinstance(guion, Guion):
        return None
    return evaluador(guion, red, pilar_id)


def avisos_de_conducta(
    guion: Guion,
    pilar_id: str,
    red: Literal["instagram", "tiktok"],
) -> list[str]:
    """La frase (o nada) que se muestra al terminar una pareja. Nunca lanza ni bloquea."""
    evaluacion = evaluar_conducta(guion, pilar_id, red)
    return [evaluacion.mensaje()] if evaluacion is not None else []
