"""Revisión del guion antes de renderizar (``tpi revisar``).

Aplica reglas de guion para video corto (gancho en los primeros segundos, frases cortas, una
idea por frase, duración ideal 45–100 s, un solo llamado a la acción) y de pedagogía (ejemplo
resuelto paso a paso, unidades en el resultado, práctica de recuperación con un "reto" final).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from .acompanar import PasoParaRevisar, faltas_de_acompanamiento
from .guion import SEGUNDOS_ZOOM, Guion, Visual
from .pausas import segundos_de_pausa, sin_pausas
from .visuales import (
    SEGUNDOS_INTENTO,
    analizar_circuito,
    analizar_oscilador,
    analizar_pendulo,
    analizar_pendulo_doble,
    analizar_proyectil,
)

# Calibrado con la voz es-CL de edge-tts a +5 % de velocidad (~15 caracteres por segundo,
# contando espacios y signos) más una pequeña pausa al final de cada bloque.
CARACTERES_POR_SEGUNDO = 15.0
PAUSA_POR_BLOQUE = 0.35
SEGUNDOS_ANIMACION_EXTRA = 2.0  # transiciones que ocurren fuera de la voz

# La voz nombra el agujero de dos maneras distintas: lo pide («el agujero pesa negativo») o lo niega
# («sin agujero cae en el centro»). Solo la primera merece un dibujo perforado.
_PERFORACION_NOMBRADA = re.compile(r"\b(sin\s+un\s+|sin\s+|no\s+hay\s+)?(agujero|perfor\w*)", re.IGNORECASE)

# Cuánto queda una fórmula completa y quieta con la voz que tenemos. Los tres números salen del render:
# escena.py escribe la fórmula durante ~45 % del bloque (entre 0,8 y 1,6 s) y saca la línea anterior con
# un fundido de 0,45 s. Verificado contra la línea de tiempo real de «El error al despejar x al cuadrado».
FRACCION_DE_ESCRITURA = 0.45
ESCRITURA_MIN = 0.8
ESCRITURA_MAX = 1.6
SALIDA_DE_LA_LINEA = 0.45
PISO_LECTURA = 2.5  # s que toda fórmula debe quedar quieta para poder leerse en el celular

_INICIOS_DEBILES = ("hola", "en este video", "hoy vamos", "hoy veremos", "bienvenid", "en el video de hoy")
_SIMBOLOS_PROBLEMATICOS = {
    "\\": "una barra invertida (LaTeX)",
    "^": "el símbolo ^",
    "_": "el símbolo _",
    "/": "una barra /",
    "*": "un asterisco",
    "=": "el signo =",
    "²": "el símbolo ²",
    "³": "el símbolo ³",
    "√": "el símbolo √",
    "—": "un guion largo",
    "–": "un guion medio",
}
_TERMINOS_SHADOWBAN = ("whatsapp", "link en bio", "link en la bio", "enlace en bio", "enlace en la bio")
# Lo que no se narra: comentar, dar like, seguir, suscribirse o compartir. Se excluyen los usos
# narrativos («el resorte sigue sano», «el eje comparte la escala») para no llenar la revisión de
# falsos positivos. El llamado vive en el pie y en el primer comentario fijado, no en la voz.
_PATRON_LLAMADO_NARRADO = re.compile(
    r"\bcoment(?:a|ar|ario|arios|en)\b"
    r"|\bdeja(?:lo|la|tu|me)?\s+(?:tu\s+)?(?:respuesta|comentario)\b"
    r"|\blike\b"
    r"|\b(?:dale|deja|dame)\s+(?:tu\s+|un\s+)?(?:like|me gusta)\b"
    r"|\bs[ií]gueme\b|\bs[ií]ganme\b"
    r"|suscr[ií]b"
    r"|compártelo|compártela|compártanlo|compártanla"
    r"|\bcomparte(?:lo|la)\b"
    r"|\bcomparte\s+(?:esto|este\s+(?:video|ejercicio|dato|post)|"
    r"esta\s+(?:publicaci[oó]n|clase|gu[ií]a|serie)|el\s+(?:video|ejercicio|dato|post|enlace))\b"
    r"|\bcompartir\b|\bcompartamos\b",
    re.IGNORECASE,
)


def llamados_narrados(texto: str) -> list[str]:
    """Los llamados vetados que aparecen en una voz, sin repetir."""
    return list(dict.fromkeys(match.group(0) for match in _PATRON_LLAMADO_NARRADO.finditer(texto)))


_HASHTAGS_PROHIBIDOS_2026 = {"fyp", "parati", "viral", "foryou", "paratii", "lentejas", "foryoupage"}
_PATRON_TARIFA = re.compile(r"\$\s*\d{1,3}(?:\.\d{3}|k\b)|valor\s*:", re.IGNORECASE)
_PATRON_TELEFONO = re.compile(r"\+56\s*\d")
_PATRON_ARROBA_EXTERNA = re.compile(r"(?<!\w)@(?!tuprofeindustrial\b)[a-zA-Z0-9_.]{3,}", re.IGNORECASE)
_PATRON_MENCION_TIKTOK = re.compile(r"\btiktok\b", re.IGNORECASE)
_PATRON_MENCION_IG = re.compile(r"\b(?:instagram|reels?)\b", re.IGNORECASE)
_PATRON_DECIMALES_LARGOS = re.compile(
    r"(?:\bcoma\s+(?:(?:cero|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve)\b\s*){4,}|\b\d+[,\.]\d{4,}\b)",
    re.IGNORECASE,
)
_TERMINOS_MARCA_PROHIBIDOS = (
    "clases particulares",
    "clases 1 a 1",
    "tutorías 1 a 1",
    "tutorias 1 a 1",
    "civil industrial",
)


def _textos_publicos(guion: Guion) -> list[tuple[str, str]]:
    """Textos visibles (no LaTeX) donde precios, teléfonos o términos prohibidos violan las reglas de marca."""
    pares: list[tuple[str, str]] = [
        ("título", guion.titulo),
        ("gancho", guion.gancho.texto),
        ("enunciado", guion.enunciado.texto),
    ]
    for i, paso in enumerate(guion.pasos, start=1):
        sec = f"paso {i}"
        if paso.nota:
            pares.append((sec, paso.nota))
        for d in paso.destacar:
            pares.append((sec, d))
    if guion.resultado.texto:
        pares.append(("resultado", guion.resultado.texto))
    if guion.verificacion and guion.verificacion.texto:
        pares.append(("verificación", guion.verificacion.texto))
    if guion.reto and guion.reto.texto:
        pares.append(("reto", guion.reto.texto))
        if guion.reto.pista:
            pares.append(("pista del reto", guion.reto.pista))
        if guion.reto.mito:
            pares.append(("mito del reto", guion.reto.mito.texto))
        if guion.reto.respuesta:
            pares.append(("respuesta del reto", guion.reto.respuesta.texto))
    if guion.cierre and guion.cierre.texto:
        pares.append(("cierre", guion.cierre.texto))
    if guion.llamado:
        pares.append(("llamado", guion.llamado))
    if guion.portada:
        for campo in ("badge", "titular", "pregunta", "alerta", "detalle", "pie"):
            val = getattr(guion.portada, campo, None)
            if val:
                pares.append((f"portada.{campo}", val))
    if guion.historias and guion.historias.encuesta:
        enc = guion.historias.encuesta
        for campo in ("badge", "titulo", "pregunta", "opcion_a", "opcion_b"):
            val = getattr(enc, campo, None)
            if val:
                pares.append((f"historias.{campo}", val))
    return pares


def estimar_segundos(texto: str) -> float:
    """Duración aproximada de un texto hablado por la voz sintética, más sus pausas ``<break/>``."""
    silencio = segundos_de_pausa(texto)
    texto = sin_pausas(texto)
    return max(1.0, len(texto) / CARACTERES_POR_SEGUNDO + PAUSA_POR_BLOQUE) + silencio


@dataclass
class Aviso:
    nivel: str  # "advertencia" o "sugerencia"
    donde: str
    mensaje: str


@dataclass
class Revision:
    segundos: float
    palabras: int
    bloques: int
    avisos: list[Aviso]
    estirados: list[tuple[str, float]] = field(default_factory=list)  # (sección, segundos que le faltan)


def _frases(texto: str) -> list[str]:
    return [f.strip() for f in re.split(r"(?<=[.!?¿¡])\s+", texto) if f.strip()]


def _duracion_de_movimiento(visual: Visual) -> float | None:
    """Los segundos de física que pide el dibujo, o ``None`` si el dibujo es quieto."""
    if visual.tipo == "proyectil":
        return analizar_proyectil(visual.velocidad, visual.angulo or 0.0).tiempo
    if visual.tipo == "pendulo":
        return analizar_pendulo(visual.longitud or "", visual.angulo or 0.0).periodo
    if visual.tipo == "resorte":
        return visual.resorte().duracion
    if visual.tipo == "oscilador":
        return analizar_oscilador(
            visual.masa or "",
            visual.constante or "",
            visual.amplitud or "",
            visual.amortiguamiento or "",
            visual.duracion,
        ).hasta
    if visual.tipo == "pendulo_doble":
        figura = analizar_pendulo_doble(
            visual.masa_1 or "",
            visual.masa_2 or "",
            visual.longitud_1 or "",
            visual.longitud_2 or "",
            visual.angulo_1 or 0.0,
            visual.angulo_2 or 0.0,
            visual.duracion,
        )
        return figura.t[-1] - figura.t[0]
    if visual.tipo == "optimizacion_en_vivo":
        # Un intento cada medio segundo: la búsqueda dura lo que duran sus ángulos, no un número suelto.
        return len(visual.busqueda().intentos) * SEGUNDOS_INTENTO
    if visual.tipo == "carrera_ab":
        # La caída corre a su ritmo real (√(2h/g)): la voz del paso tiene que darle esos segundos.
        return visual.carrera().tiempo
    return None


def _avisos_de_visuales(guion: Guion) -> list[Aviso]:
    """Que el dibujo se pueda trazar: el gráfico dice qué representa cada eje y la figura se ve en el celular."""
    avisos: list[Aviso] = []
    for i, paso in enumerate(guion.pasos, 1):
        v = paso.visual
        if v is None:
            continue
        donde = f"paso {i} (visual)"
        fisica = _duracion_de_movimiento(v)
        if fisica is not None:
            voz = estimar_segundos(paso.voz)
            if fisica > voz:
                segundos = f"{fisica:.1f}".replace(".", ",")
                hablado = f"{voz:.1f}".replace(".", ",")
                if v.tipo == "optimizacion_en_vivo":
                    detalle = (
                        "la búsqueda se reparte en la voz de este paso: con una voz más corta los intentos "
                        "pasan más rápido de medio segundo. Alarga la voz del paso."
                    )
                else:
                    detalle = (
                        "el motor no comprime la física, así que el recorrido se corta antes de terminar. "
                        "Alarga la voz del paso o baja la duración del visual."
                    )
                avisos.append(
                    Aviso(
                        "advertencia",
                        donde,
                        f"el movimiento dura {segundos} s y la voz de este paso dura unos {hablado} s: "
                        + detalle,
                    )
                )
        if v.tipo == "circuito":
            # Un rótulo sin número («cuatro ohmios») no revienta hasta el render: lo avisamos aquí.
            try:
                analizar_circuito(v.fuente, v.resistencias)
            except ValueError as e:
                avisos.append(Aviso("advertencia", donde, str(e)))
            continue
        if v.tipo == "poligono_regular":
            if not 3 <= (v.lados or 0) <= 8:
                avisos.append(
                    Aviso(
                        "advertencia",
                        donde,
                        f"con {v.lados} lados la figura ya se ve como una pelota en la pantalla del "
                        "celular; de 3 a 8 lados se dibuja bien (triángulo, cuadrado, pentágono, hexágono).",
                    )
                )
            if len(v.anotar) > 2:
                avisos.append(
                    Aviso(
                        "sugerencia",
                        donde,
                        f"{len(v.anotar)} marcas encima de una figura que apenas mide 3,3 de alta se "
                        "aprietan; deja 2 y lo demás lo dice la voz.",
                    )
                )
            # Un paso que habla del agujero sin declararlo sale con la placa entera: el círculo que la
            # voz señala no se dibujó nunca y la lupa no tiene a dónde ir.
            if not (v.agujero or "").strip():
                pedido = next(
                    (m for m in _PERFORACION_NOMBRADA.finditer(paso.voz) if not m.group(1)), None
                )
                if pedido:
                    avisos.append(
                        Aviso(
                            "advertencia",
                            donde,
                            f"la voz habla del «{pedido.group(2).lower()}» pero la figura no está perforada; "
                            "escribí agujero con su diámetro y, si no va al centro, agujero_en con sus "
                            "dos coordenadas.",
                        )
                    )
            continue
        if v.tipo == "proyectil":
            if len(v.anotar) > 2:
                avisos.append(
                    Aviso(
                        "sugerencia",
                        donde,
                        f"{len(v.anotar)} marcas encima de una parábola que apenas mide 3,3 de alta se "
                        "aprietan; deja 2 y lo demás lo dice la voz.",
                    )
                )
            continue
        if v.tipo == "circulo_trig":
            if len(v.anotar) > 2:
                avisos.append(
                    Aviso(
                        "sugerencia",
                        donde,
                        f"{len(v.anotar)} marcas dentro de un círculo que apenas mide 3,3 de alto se "
                        "aprietan; deja 2 y lo demás lo dice la voz.",
                    )
                )
            continue
        if v.tipo in ("solido", "solido_3d"):
            if len(v.anotar) > 2:
                avisos.append(
                    Aviso(
                        "sugerencia",
                        donde,
                        f"{len(v.anotar)} marcas al lado de un cuerpo que apenas mide 3,3 de alto se "
                        "aprietan; deja 2 y lo demás lo dice la voz.",
                    )
                )
            continue
        if v.tipo != "grafico_funcion":
            continue
        try:
            f = v.funcion_analizada()
        except ValueError as e:
            avisos.append(Aviso("advertencia", donde, str(e)))
            continue
        if not (v.eje_x and v.eje_y):
            avisos.append(
                Aviso(
                    "sugerencia",
                    donde,
                    f"los ejes salen como «{f.variable}» y «y»; escribe eje_x y eje_y "
                    "(ej. 'tiempo (s)' y 'altura (m)').",
                )
            )
    return avisos


def _avisos_de_zoom(guion: Guion) -> list[Aviso]:
    """La lupa de ``zoom_continuo`` solo tiene permiso donde la bandera la enciende (Lección 42).

    Sin la bandera el cuadro sigue teniendo que quedar quieto: la regla es la excepción, no el default.
    Con ella, el paso necesita voz de sobra, porque la lupa ocupa ``SEGUNDOS_ZOOM`` del bloque entero y
    el alumno tiene que poder leer la fórmula ya agrandada.
    """
    if not guion.zoom_continuo:
        return []
    avisos: list[Aviso] = []
    if guion.camara != "quieta":
        avisos.append(
            Aviso(
                "advertencia",
                "zoom_continuo",
                f"`camara: {guion.camara}` ya acerca la cámara en los pasos: la lupa es la excepción de "
                "la cámara quieta, las dos juntas marean.",
            )
        )
    con_dibujo = [(i, p) for i, p in enumerate(guion.pasos, 1) if p.visual is not None]
    if not con_dibujo:
        avisos.append(
            Aviso(
                "advertencia",
                "zoom_continuo",
                "no hay ningún dibujo que acercar: la bandera va en guiones con `visual:` en algún paso.",
            )
        )
    for i, paso in con_dibujo:
        hablado = coma(estimar_segundos(paso.voz))
        falta = PISO_LECTURA + SEGUNDOS_ZOOM - estimar_segundos(paso.voz)
        if falta > 0:
            avisos.append(
                Aviso(
                    "advertencia",
                    f"paso {i} (zoom)",
                    f"la lupa se toma {int(SEGUNDOS_ZOOM)} s y la voz del paso dura {hablado} s: "
                    f"alárgala {coma(falta)} s más o quítale el `visual:` a ese paso.",
                )
            )
    return avisos


_PATRON_ZONAS_SIGNO = re.compile(
    r"\b(?:positiv[oa]s?|negativ[oa]s?|bajo el eje|sobre el eje|arriba del eje|abajo del eje|tramos?|áreas? bajo)\b",
    re.IGNORECASE,
)

# En monotonía el signo es de la pendiente, no de f(x): pintar el área bajo la curva enseñaría
# lo contrario de lo que dice la voz, así que la tangente en vivo es el dibujo correcto.
_PATRON_PENDIENTE = re.compile(r"\b(?:pendiente|tangente|derivada)\b", re.IGNORECASE)


def _avisos_leccion73(guion: Guion) -> list[Aviso]:
    """Continuidad visual entre pasos y áreas/escáner en gráfico de función (Lección 73)."""
    avisos: list[Aviso] = []
    pasos = guion.pasos
    ultimo_grafico: int | None = None
    for i, paso in enumerate(pasos, 1):
        tipo_actual = paso.visual.tipo if paso.visual else None
        if tipo_actual == "grafico_funcion":
            ultimo_grafico = i
            voz_limpia = sin_pausas(paso.voz or "")
            movimiento = getattr(paso.visual, "movimiento", "") or ""
            if (
                movimiento != "area"
                and _PATRON_ZONAS_SIGNO.search(voz_limpia)
                and not _PATRON_PENDIENTE.search(voz_limpia)
            ):
                avisos.append(
                    Aviso(
                        "sugerencia",
                        f"paso {i}",
                        "Lección 73 (Áreas marcadas): la voz habla de signos, tramos o regiones; "
                        "usa `movimiento: area` con `desde:` y `hasta:` para pintarlo en vivo.",
                    )
                )
        elif tipo_actual is None and ultimo_grafico is not None and not (paso.halo or paso.resaltar_cambio):
            avisos.append(
                Aviso(
                    "sugerencia",
                    f"paso {i}",
                    "Lección 73 (Continuidad visual): el gráfico del paso anterior desaparece aquí "
                    "porque este paso no declara `visual:`.",
                )
            )
        if i > 1 and tipo_actual in ("recta", "grafico_funcion"):
            tipo_prev = pasos[i - 2].visual.tipo if pasos[i - 2].visual else None
            if tipo_prev in ("recta", "grafico_funcion") and tipo_prev != tipo_actual:
                avisos.append(
                    Aviso(
                        "sugerencia",
                        f"paso {i}",
                        "Lección 73 (Continuidad visual): evita cambiar entre `recta` y `grafico_funcion` "
                        "en pasos seguidos; mantén `grafico_funcion` continuo.",
                    )
                )
    return avisos


def _avisos_pareja_y_color(guion: Guion) -> list[Aviso]:
    """Coherencia de pareja dual (TikTok en pizarra_acrilica + cuenta_atras en reto)."""
    avisos: list[Aviso] = []
    if guion.red == "tiktok":
        if guion.tema and guion.tema not in ("pizarra_acrilica", "cuaderno_del_profe"):
            avisos.append(
                Aviso(
                    "sugerencia",
                    "tema",
                    "Parejas IG/TikTok: en TikTok usa `tema: cuaderno_del_profe` o `pizarra_acrilica` con `portada: estilo:` de la pareja para mantener fondo claro y acento nítido.",
                )
            )
        if guion.molde == "reto" and guion.cuenta_atras is None:
            avisos.append(
                Aviso(
                    "sugerencia",
                    "cuenta_atras",
                    "Pareja 4 (Verde TikTok): el molde `reto` en TikTok suele usar `cuenta_atras: 5` antes de revelar la respuesta.",
                )
            )
    return avisos


def _avisos_de_glifos(guion: Guion) -> list[Aviso]:
    """Lo que la tipografía de las láminas no puede imprimir: el carácter desaparece al dibujar."""
    from .carrusel import glifos_perdidos
    from .emojis import PATRON_EMOJI

    avisos: list[Aviso] = []
    for donde, texto in _textos_publicos(guion):
        # El emoji ya tiene su propio aviso más arriba, con la solución (el campo «emoji»): no lo duplicamos.
        perdidos = [c for c in glifos_perdidos(str(texto)) if not PATRON_EMOJI.fullmatch(c)]
        if perdidos:
            avisos.append(
                Aviso(
                    "advertencia",
                    donde,
                    f"«{' '.join(perdidos)}» no está en la tipografía de las láminas y el motor no la puede "
                    "sustituir: desaparece al dibujar. Escríbela en palabras o cámbiala por un símbolo que "
                    "sí se imprime (→, ↔, ×, ·, °, ²).",
                )
            )
    return avisos


# --- Inventario de cifras: lo que se oye contra lo que se ve --------------------------------------------
#
# La voz afirma cantidades y el dibujo es donde el espectador las comprueba. «componentes» tiene el
# escritor de números a palabras, pero ese módulo levanta Manim y la revisión corre sin él (el panel la
# importa igual), así que la tabla va acá invertida. La regla es informativa: nunca «advertencia».
_HASTA_VEINTINUEVE = (
    "cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once",
    "doce", "trece", "catorce", "quince", "dieciseis", "diecisiete", "dieciocho", "diecinueve", "veinte",
    "veintiuno", "veintidos", "veintitres", "veinticuatro", "veinticinco", "veintiseis", "veintisiete",
    "veintiocho", "veintinueve",
)  # fmt: skip
_DECENAS = {"treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80,
            "noventa": 90}  # fmt: skip
_CENTENAS = {"ciento": 100, "doscientos": 200, "trescientos": 300, "cuatrocientos": 400, "quinientos": 500,
             "seiscientos": 600, "setecientos": 700, "ochocientos": 800, "novecientos": 900}  # fmt: skip

_TABLA_HABLADA: dict[str, float] = {}
for _i, _palabra in enumerate(_HASTA_VEINTINUEVE):
    _TABLA_HABLADA[_palabra] = float(_i)
_TABLA_HABLADA.update(_DECENAS)
_TABLA_HABLADA.update(_CENTENAS)
_TABLA_HABLADA["mil"] = 1000.0
_TABLA_HABLADA["cien"] = 100.0
# «veintiún milímetros» se escribe apocopado delante del sustantivo; la tabla base dice «veintiuno».
for _palabra in [k for k in _TABLA_HABLADA if k.endswith("uno") and k != "uno"]:
    _TABLA_HABLADA[_palabra[: -len("uno")] + "un"] = _TABLA_HABLADA[_palabra] - 1

# «un milímetro» es una cantidad; «un agujero» es una cosa. Solo se cuenta delante de una unidad.
_UNIDADES_HABLADAS = (
    "milimetr", "centimetr", "decimetr", "kilometr", "metr", "grad", "segund", "minut", "hor", "newton",
    "kilogram", "gram", "tonelad", "litr", "mililitr", "volt", "amperi", "ohmi", "juli", "vati", "watt",
    "pascal", "hertz", "vez",
)  # fmt: skip
_PALABRAS_ORDENADAS = sorted(_TABLA_HABLADA, key=len, reverse=True)
_PATRON_HABLADO = re.compile(
    r"\b(?:" + "|".join(_PALABRAS_ORDENADAS) + r")(?:\s+(?:y\s+)?(?:" + "|".join(_PALABRAS_ORDENADAS) + r"))*\b"
)
_PATRON_ARTICULO = re.compile(
    r"\b(?:un|una)\s+(?:" + "|".join(_UNIDADES_HABLADAS) + r")\w*\b", re.IGNORECASE
)
_PATRON_CIFRA = re.compile(r"\d+(?:[.,]\d+)?")
_PATRON_COMA_HABLADA = re.compile(r"(\d+)\s+coma\s+(\d+)")


def _normalizado(texto: str) -> str:
    """Minúsculas y sin tildes: «dieciséis» y «dieciseis» son la misma cifra para esta regla."""
    descompuesto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def _numero_hablado(span: str) -> float:
    """«ciento veinte», «treinta y uno», «dos mil cuatrocientos»: la suma de sus palabras."""
    total, actual = 0.0, 0.0
    for palabra in span.replace(" y ", " ").split():
        valor = _TABLA_HABLADA.get(palabra)
        if valor is None:
            continue
        if valor in (100.0, 1000.0):
            actual = (actual or 1.0) * valor
        else:
            actual += valor
        if valor == 1000.0:
            total, actual = total + actual, 0.0
    return total + actual


def cantidades_de_la_voz(texto: str) -> list[float]:
    """Las cantidades que se oyen en una voz, escritas en cifra («17,32») o en palabra («veinte»)."""
    plano = _normalizado(texto)
    cifras = [1.0] if _PATRON_ARTICULO.search(plano) else []
    plano = _PATRON_HABLADO.sub(lambda m: f" {_entero_o_decimal(_numero_hablado(m.group()))} ", plano)
    plano = _PATRON_COMA_HABLADA.sub(r"\1.\2", plano)
    for cifra in _PATRON_CIFRA.findall(plano):
        cifras.append(float(cifra.replace(",", ".")))
    salida: list[float] = []
    for valor in cifras:
        if not any(_misma_cifra(valor, visto) for visto in salida):
            salida.append(valor)
    return salida


def _entero_o_decimal(valor: float) -> str:
    """«nueve coma ocho» tiene que quedar «9 coma 8», no «9.0 coma 8.0»: el decimal se arma después."""
    return str(int(valor)) if float(valor).is_integer() else f"{valor:g}"


def _cifra_de(texto: str | None) -> float | None:
    """El primer número de un campo del guion: «20 mm» → 20, «» → None."""
    if not texto:
        return None
    encontrada = _PATRON_CIFRA.search(_normalizado(str(texto)))
    return float(encontrada.group().replace(",", ".")) if encontrada else None


def _cifras_de_formula(tex: str | None) -> list[float]:
    """Los números que se leen en la fórmula del bloque; los índices (A_1, x_2) no son cantidades."""
    if not tex:
        return []
    limpio = re.sub(r"[_^]\{?[a-zA-Z0-9]+\}?", " ", tex).replace("{,}", ".")
    return [float(c.replace(",", ".")) for c in _PATRON_CIFRA.findall(limpio)]


def _cifras_del_poligono(visual: Visual) -> tuple[list[float], list[float]]:
    """(lo que el papel muestra, lo que el motor calcula y estampa) para un polígono regular."""
    from .visuales import analizar_poligono

    try:
        figura = analizar_poligono(visual.lados or 0, visual.lado or "")
    except (ValueError, ZeroDivisionError):
        return [], []
    # Lo que el guion declara ya está en el papel: el lado se lee, los lados se cuentan, el agujero se ve.
    entradas = [figura.lado, float(figura.lados)]
    calculadas: list[float] = []
    diametro = _cifra_de(visual.agujero)
    boca = (diametro / 2.0) if diametro else None
    coords = list(visual.agujero_en or [])
    x, y = (float(coords[0]), float(coords[1])) if len(coords) == 2 else (0.0, 0.0)
    if diametro:
        entradas += [diametro, boca or 0.0]
    entradas += [c for c in (x, y) if c]
    if visual.angulo:
        # La rampa también se estampa: el arco del ángulo lleva su grado escrito junto al suelo.
        entradas.append(float(visual.angulo))
    for marca in visual.anotar:
        if marca == "apotema":
            calculadas.append(figura.apotema)
        elif marca == "radio":
            calculadas.append(figura.radio)
        elif marca == "angulo_central":
            calculadas.append(figura.angulo_central)
        elif marca == "angulo_interior":
            calculadas.append(figura.angulo_interior)
        elif marca == "perimetro":
            calculadas.append(figura.lados * figura.lado)
        elif marca == "area":
            calculadas.append(figura.area())
        elif marca in ("altura", "entre_caras"):
            calculadas.append(2 * figura.apotema)
        elif marca == "entre_esquinas":
            calculadas.append(2 * figura.radio)
        elif marca == "centroide" and diametro:
            try:
                baricentro = figura.baricentro(diametro, x, y)
            except ValueError:
                baricentro = (0.0, 0.0)
            calculadas += [abs(c) for c in baricentro if c]
    # Una marca que repite un dato de entrada (el radio circunscrito de un hexágono es su lado) no aporta
    # un número nuevo: no se le puede exigir a la voz que lo nombre dos veces.
    nuevas = [c for c in calculadas if not any(_misma_cifra(c, e) for e in entradas)]
    return entradas + calculadas, nuevas


# Los tipos cuyo dibujo se puede inventariar sin abrir Manim. Añadir uno aquí obliga a enseñarle sus marcas.
_TIPOS_LEGIBLES = {"poligono_regular"}


def cantidades_del_dibujo(visual: Visual) -> list[float]:
    """Los números que van a quedar escritos sobre la figura, incluidos los que el motor deduce."""
    if visual.tipo == "poligono_regular":
        return _cifras_del_poligono(visual)[0]
    return []


def figura_legible(visual: Visual) -> bool:
    """Si la revisión puede decir qué números quedan estampados sobre esa figura. Si no, calla."""
    return visual.tipo in _TIPOS_LEGIBLES


def formula_repetida_en_el_dibujo(tex: str | None, visual: Visual | None) -> bool:
    """Si cada cifra de la fórmula la estampa también la figura: la letra no aporta un número nuevo.

    Lo usa el gancho para soltar su fórmula y devolverle esa franja al dibujo, que es justo donde el número se
    ve con la mirada. Una fórmula con una cifra que la figura no anota (un área, un ángulo) se queda: ahí la
    letra sí dice algo que el cuadro no dice.
    """
    if visual is None or not tex or not figura_legible(visual):
        return False
    visibles = cantidades_del_dibujo(visual)
    cifras = _cifras_de_formula(tex)
    return bool(cifras) and bool(visibles) and all(
        any(_misma_cifra(c, v) for v in visibles) for c in cifras
    )


def _misma_cifra(a: float, b: float) -> bool:
    """«un milímetro» dicho por la voz y «0,98» anotado por el motor: la misma cifra redondeada."""
    return abs(a - b) <= max(0.02 * max(abs(a), abs(b)), 0.01)


def _cifras_escritas(valores: list[float]) -> str:
    """Como se escriben en el informe: «0,98», no «0,981042» — el aviso se lee en voz alta."""
    return ", ".join(f"{round(v, 2):g}".replace(".", ",") for v in valores[:4])


def _avisos_de_cantidades(guion: Guion) -> list[Aviso]:
    """Qué nombra la voz y qué estampa el cuadro, bloque por bloque. Informativo, no bloquea un render.

    Dos huecos: la cifra que se oye y no está en la figura ni en la fórmula (el espectador la tiene que
    creer de memoria) y el valor que el dibujo calcula y nadie nombra (la marca es adorno). Los datos que
    el guion declara y no se recalculan —el lado de la placa— no se cuentan en el segundo hueco: la cifra
    de entrada se repite en varios bloques y la voz no tiene por qué decirla dos veces.

    Solo se juzgan las figuras que la revisión sabe leer. Un proyectil estampa su ángulo y su alcance sin
    que nadie se los haya contado acá: acusar a ese cuadro de no mostrar la cifra sería mentirle al guion.
    """
    bloques: list[tuple[str, Any]] = [("gancho", guion.gancho)]
    bloques += [(f"paso {i}", p) for i, p in enumerate(guion.pasos, 1)]
    bloques.append(("resultado", guion.resultado))
    if guion.reto is not None:
        bloques.append(("reto", guion.reto))
    avisos: list[Aviso] = []
    for donde, bloque in bloques:
        visual = getattr(bloque, "visual", None)
        if visual is None or not figura_legible(visual):
            continue
        habladas = cantidades_de_la_voz(getattr(bloque, "voz", "") or "")
        mostradas, calculadas = (
            _cifras_del_poligono(visual) if visual.tipo == "poligono_regular" else ([], [])
        )
        formula = _cifras_de_formula(getattr(bloque, "tex", None) or "")
        visibles = mostradas + formula
        sin_cuadro = [c for c in habladas if not any(_misma_cifra(c, v) for v in visibles)]
        # Una marca que la fórmula ya estampa no es adorno: el valor se ve dos veces, no cero.
        sin_voz = [
            c
            for c in calculadas
            if not any(_misma_cifra(c, h) for h in habladas) and not any(_misma_cifra(c, f) for f in formula)
        ]
        if not sin_cuadro and not sin_voz:
            continue
        partes = []
        if sin_cuadro:
            partes.append(f"la voz dice {_cifras_escritas(sin_cuadro)} y ni la figura ni la fórmula lo muestran")
        if sin_voz:
            partes.append(f"la figura anota {_cifras_escritas(sin_voz)} y la voz no lo nombra")
        avisos.append(
            Aviso(
                "sugerencia",
                f"{donde} (visual)",
                "inventario de cifras: " + "; ".join(partes) + ". No bloquea nada: una cifra que se ve se "
                "cree, una que solo se oye hay que memorizarla.",
            )  # fmt: skip
        )
    return avisos


def revisar(guion: Guion, cierre_por_defecto: str) -> Revision:
    avisos: list[Aviso] = []
    voces = guion.textos_de_voz(cierre_por_defecto)
    segundos = sum(estimar_segundos(t) for _, t in voces) + SEGUNDOS_ANIMACION_EXTRA
    if guion.red == "tiktok" and guion.reto and guion.cuenta_atras:
        # La cuenta solo cuenta en el QC si el guion la declaró: sin perilla no hay barra en escena.
        segundos += guion.cuenta_atras
    dibujos = [guion.gancho.visual, *(p.visual for p in guion.pasos), guion.resultado.visual]
    segundos += sum(v.segundos for v in dibujos if v)  # el dibujo se mira un rato más
    palabras = sum(len(sin_pausas(t).split()) for _, t in voces)

    # Duración total por perfil (si se declara) o por red:
    # - corto: 18–36 s (válido para publicar el mismo clip en las 4 redes)
    # - medio: 37–65 s
    # - desarrollo: 72–108 s
    # - Sin perfil: TikTok / Shorts 18–36 s (objetivo 30 s); Instagram / FB Reels 40–108 s (objetivo 90 s).
    perfiles_duracion = {
        "corto": (18, 27, 36),
        "medio": (37, 50, 65),
        "desarrollo": (72, 90, 108),
    }
    if guion.perfil_duracion in perfiles_duracion:
        min_seg, objetivo, max_seg = perfiles_duracion[guion.perfil_duracion]
        nombre_red = f"el perfil «{guion.perfil_duracion}»"
    else:
        objetivo = 30 if guion.red == "tiktok" else 90
        min_seg = 18 if guion.red == "tiktok" else 40
        max_seg = round(objetivo * 1.2)  # 36 s en TikTok, 108 s en Instagram
        tiene_vivo_largo = any(v and v.tipo == "optimizacion_en_vivo" for v in dibujos)
        if guion.red == "tiktok" and tiene_vivo_largo:
            max_seg = 80
        nombre_red = "TikTok" if guion.red == "tiktok" else "Instagram"
    if segundos > 120:
        avisos.append(
            Aviso(
                "advertencia",
                "duración",
                f"~{segundos:.0f} s supera la tolerancia de {nombre_red} (~{objetivo} s ±20 %, máximo {max_seg} s); "
                "recorta o divide el ejercicio.",
            )
        )
    elif segundos > max_seg:
        avisos.append(
            Aviso(
                "sugerencia",
                "duración",
                f"~{segundos:.0f} s supera la tolerancia de {nombre_red} (~{objetivo} s ±20 %, máximo {max_seg} s); "
                "recorta o divide el ejercicio.",
            )
        )
    elif segundos < min_seg:
        avisos.append(
            Aviso(
                "sugerencia",
                "duración",
                f"~{segundos:.0f} s es muy corto para {nombre_red} (~{objetivo} s ±20 %, mínimo {min_seg} s); "
                "¿falta algún paso?",
            )
        )

    # El dibujo acompaña la explicación: en un ejercicio, el mismo dibujo en cada paso que se puede ver.
    tiene_visual = (
        any(p.visual is not None or p.halo or p.resaltar_cambio for p in guion.pasos)
        or (guion.gancho.visual is not None)
    )
    if not tiene_visual:
        avisos.append(
            Aviso(
                "advertencia",
                "visual",
                "Regla #6 (Cero Fórmulas Desnudas): El guion no incluye ningún bloque 'visual:' en sus pasos. "
                "Todo video oficial requiere apoyo gráfico animado (barras, función, geometría, etc.) para no dejar la pantalla vacía.",
            )
        )

    intenciones = guion.contenido.intenciones if guion.contenido else ["ejercicio"]
    pasos_a_revisar = [
        PasoParaRevisar(
            tex=p.tex or "",
            error=bool(p.error),
            visual=p.visual.model_dump(exclude_none=True, exclude_defaults=True) | {"tipo": p.visual.tipo}
            if p.visual
            else None,
        )
        for p in guion.pasos
    ]
    for falta in faltas_de_acompanamiento(pasos_a_revisar, ejercicio="ejercicio" in intenciones):
        avisos.append(Aviso(falta.nivel, falta.donde, falta.mensaje))

    # Gancho (primeros 3 segundos)
    gancho = sin_pausas(guion.gancho.voz_final)
    if gancho.lower().startswith(_INICIOS_DEBILES):
        avisos.append(
            Aviso(
                "advertencia",
                "gancho",
                "no empieces saludando ni con 'en este video…': "
                "abre con una pregunta o un dato sorprendente.",
            )
        )
    if len(gancho.split()) > 14:
        avisos.append(
            Aviso(
                "sugerencia",
                "gancho",
                f"tiene {len(gancho.split())} palabras; un gancho de 8–12 palabras se dice en ~3 segundos.",
            )
        )

    # Frases y símbolos en lo que se dice
    for seccion, con_pausas in voces:
        texto = sin_pausas(con_pausas)  # la etiqueta de pausa no es una barra ni un signo igual
        for frase in _frases(texto):
            n = len(frase.split())
            if n > 22:
                avisos.append(Aviso("advertencia", seccion, f"frase de {n} palabras: divídela (ideal ≤ 15)."))
            elif n > 16:
                avisos.append(
                    Aviso("sugerencia", seccion, f"frase de {n} palabras; más corta se entiende mejor.")
                )
        if seccion == "enunciado" or seccion.startswith("paso ") or seccion in {"resultado", "reto"}:
            seg_bloque = estimar_segundos(con_pausas)
            if seg_bloque < 2.0:
                avisos.append(
                    Aviso(
                        "sugerencia",
                        seccion,
                        f"~{seg_bloque:.1f} s estimados (< 2,0 s); explica con más calma para que no pase muy rápido (Lección 70).",
                    )
                )
        if _PATRON_DECIMALES_LARGOS.search(texto):
            avisos.append(
                Aviso(
                    "sugerencia",
                    seccion,
                    "decimales largos en la voz; redondea al hablar (ej. 'cero coma noventa y cuatro') para evitar cortes en Whisper.",
                )
            )
        for simbolo, nombre in _SIMBOLOS_PROBLEMATICOS.items():
            if simbolo in texto:
                avisos.append(
                    Aviso(
                        "advertencia",
                        seccion,
                        f"la voz contiene {nombre}; escríbelo en palabras "
                        "(ej.: 'metros por segundo', 'al cuadrado', 'igual a').",
                    )
                )
        texto_bajo = texto.lower()
        for term in _TERMINOS_SHADOWBAN:
            if term in texto_bajo:
                avisos.append(
                    Aviso(
                        "advertencia",
                        seccion,
                        f"Anti-Shadowban (Regla #20): la voz contiene «{term}». "
                        "Las plataformas detectan desvío de tráfico y restringen el alcance. Toda conversión debe ser inbound.",
                    )
                )
        for llamado in llamados_narrados(texto):
            avisos.append(
                Aviso(
                    "advertencia",
                    seccion,
                    f"Optimización Algorítmica (Regla #22): la voz pide «{llamado}». "
                    "Ese llamado va en el pie o en el primer comentario fijado, no en la locución. "
                    "En la voz, usa «Guarda este ejercicio…» o deja la pregunta abierta.",
                )
            )

    # Guardián de marca y precios (Lección 41 y Regla #6): revisa voz + textos públicos (nunca tex LaTeX)
    vistos_marca: set[tuple[str, str, str]] = set()
    fuentes_marca = [(sec, sin_pausas(v)) for sec, v in voces] + _textos_publicos(guion)
    for seccion, texto in fuentes_marca:
        if not texto:
            continue
        m_tarifa = _PATRON_TARIFA.search(texto)
        if m_tarifa:
            clave = (seccion, "tarifa", m_tarifa.group(0).lower())
            if clave not in vistos_marca:
                vistos_marca.add(clave)
                avisos.append(
                    Aviso(
                        "advertencia",
                        seccion,
                        f"Lección 41 (Cero precios públicos): detectado «{m_tarifa.group(0)}». "
                        "Mueve tarifas exclusivamente a Capa 2 privada (DM/WhatsApp).",
                    )
                )
        texto_bajo = texto.lower()
        for term in _TERMINOS_MARCA_PROHIBIDOS:
            if term in texto_bajo:
                clave = (seccion, "marca", term)
                if clave not in vistos_marca:
                    vistos_marca.add(clave)
                    avisos.append(
                        Aviso(
                            "advertencia",
                            seccion,
                            f"Regla de Marca: término prohibido «{term}». "
                            "Usa únicamente «Tutorías personalizadas» e «Ingeniero Industrial».",
                        )
                    )
        m_tel = _PATRON_TELEFONO.search(texto)
        if m_tel:
            clave = (seccion, "telefono", m_tel.group(0))
            if clave not in vistos_marca:
                vistos_marca.add(clave)
                avisos.append(
                    Aviso(
                        "advertencia",
                        seccion,
                        "Anti-Shadowban: detectado teléfono '+56...' en contenido público. "
                        "Evita derivar tráfico fuera de la plataforma.",
                    )
                )
        m_arroba = _PATRON_ARROBA_EXTERNA.search(texto)
        if m_arroba:
            clave = (seccion, "arroba", m_arroba.group(0).lower())
            if clave not in vistos_marca:
                vistos_marca.add(clave)
                avisos.append(
                    Aviso(
                        "advertencia",
                        seccion,
                        f"Anti-Shadowban: mención externa «{m_arroba.group(0)}» distinta a @tuprofeindustrial.",
                    )
                )
        patron_cruce = _PATRON_MENCION_IG if guion.red == "tiktok" else _PATRON_MENCION_TIKTOK
        m_cruce = patron_cruce.search(texto)
        if m_cruce:
            clave = (seccion, "cruce_red", m_cruce.group(0).lower())
            if clave not in vistos_marca:
                vistos_marca.add(clave)
                avisos.append(
                    Aviso(
                        "advertencia",
                        seccion,
                        f"Lección 70 (Cero cruces de red): guion de {guion.red or 'IG'} menciona «{m_cruce.group(0)}».",
                    )
                )

    # Fracciones completas: nunca '/' en fórmulas LaTeX (fuera de unidades en \mathrm/\text).
    formulas_tex: list[tuple[str, str | None]] = [
        ("gancho", guion.gancho.tex),
        ("enunciado", getattr(guion.enunciado, "tex", None)),
        *((f"paso {i}", p.tex) for i, p in enumerate(guion.pasos, start=1)),
        ("resultado", guion.resultado.tex),
    ]
    for seccion, tex in formulas_tex:
        if not tex:
            continue
        limpio = re.sub(r"\\(?:mathrm|text)\{[^{}]*\}", "", tex)
        if re.search(r"(?<![\\a-zA-Z])eq\b", limpio):
            avisos.append(
                Aviso(
                    "advertencia",
                    seccion,
                    "posible '\\neq' roto ('eq' suelto en LaTeX): verifica que no haya un salto de línea partiendo '\\neq'.",
                )
            )
        if "/" in limpio:
            avisos.append(
                Aviso(
                    "advertencia",
                    seccion,
                    "fracción con '/': usa \\frac{a}{b} para que la fracción se muestre completa (no inclinada).",
                )
            )

    # Expresiones matemáticas, físicas o de ingeniería en texto plano sin campo tex:
    # (ej. "Calcula lim (3x² + 5) / (2x² - 1) cuando x → ∞" en enunciado.texto sin enunciado.tex).
    _patron_expr_plana = re.compile(
        r"(?:\blim\s*[\(\[]|∫|∑|∏|∂|√\s*\(|\)\s*/\s*\(|[a-zA-Z]\([a-zA-Zθ]\)\s*=|→\s*[+−\-]?∞)"
    )
    if not getattr(guion.enunciado, "tex", None) and _patron_expr_plana.search(guion.enunciado.texto):
        avisos.append(
            Aviso(
                "advertencia",
                "enunciado",
                "expresión matemática/física en texto plano: mueve la fórmula a 'enunciado.tex' en LaTeX (sin $) "
                "y deja solo la consigna en 'enunciado.texto'.",
            )
        )
    if not guion.gancho.tex and _patron_expr_plana.search(guion.gancho.texto):
        avisos.append(
            Aviso(
                "advertencia",
                "gancho",
                "expresión matemática/física en texto plano: mueve la fórmula a 'gancho.tex' en LaTeX (sin $).",
            )
        )

    # Regla estricta del gancho visual (3–7 palabras, nunca > 10)
    from .regla_gancho import contar_palabras_gancho, validar_gancho_visual

    check_gancho = validar_gancho_visual(guion.gancho.texto)
    if not check_gancho.ok:
        detalle = check_gancho.motivo
        if check_gancho.propuesta:
            detalle += f" Propuesta ({contar_palabras_gancho(check_gancho.propuesta)} palabras): «{check_gancho.propuesta}»"
        avisos.append(Aviso("error", "gancho", detalle))

    # Asesor visual local: gráficas de función en gancho/pasos algebraicos donde la voz no las nombra.
    from .asesor_visual import depurar_visuales_por_relato

    for dec in depurar_visuales_por_relato(guion.model_dump(mode="python")):
        if dec.accion in ("quitar_visual", "cambiar_visual"):
            avisos.append(Aviso("sugerencia", dec.escena, f"Asesor visual: {dec.motivo}"))

    # Chequeos preventivos de encuadre y cámara (Lecciones 3 y 36)
    if guion.camara == "fuerte" and any(tex and len(tex) > 38 for _, tex in formulas_tex):
        avisos.append(
            Aviso(
                "sugerencia",
                "cámara",
                "camara: fuerte con ecuaciones largas puede recortar en 9:16; prefiere camara: quieta + resalte magnético.",
            )
        )
    # Solo el gráfico de función es alto: una tarjeta ancha (mecánica en vivo, proyectil) convive
    # con la misma pregunta y fórmula, como se ve en la pareja 1 entregada.
    if (
        guion.gancho.visual is not None
        and guion.gancho.visual.tipo == "grafico_funcion"
        and guion.gancho.tex
        and len(guion.gancho.texto) > 28
    ):
        avisos.append(
            Aviso(
                "sugerencia",
                "gancho",
                "gancho con texto largo + tex + visual puede dejar sin espacio al gráfico; acorta el texto o mueve tex al enunciado.",
            )
        )

    # Pedagogía
    if len(guion.pasos) > 7:
        avisos.append(
            Aviso(
                "advertencia",
                "pasos",
                f"{len(guion.pasos)} pasos es mucha carga para un video "
                "corto; agrupa pasos o divide el ejercicio.",
            )
        )
    if len(guion.enunciado.texto) > 260:
        avisos.append(
            Aviso(
                "sugerencia",
                "enunciado",
                "el enunciado es largo para leerlo en un celular; "
                "deja solo lo esencial (los datos se muestran aparte).",
            )
        )
    if guion.resultado.texto and len(guion.resultado.texto) > 160:
        avisos.append(
            Aviso(
                "sugerencia",
                "resultado",
                "la conclusión es larga para leerla en un celular: déjala en una o dos frases.",
            )
        )
    tiene_unidad_angular = any(
        u in guion.resultado.tex for u in ("^\\circ", "°", "\\text{rad}", "\\mathrm{rad}")
    )
    if (
        guion.materia in ("fisica", "ingenieria")
        and guion.resultado.tex.strip()  # una conclusión en palabras no lleva unidades
        and "\\text" not in guion.resultado.tex
        and "\\mathrm" not in guion.resultado.tex
        and not tiene_unidad_angular
    ):
        avisos.append(Aviso("sugerencia", "resultado", "¿faltan las unidades? Ej.: '2{,}02\\ \\text{s}'."))
    if guion.reto is None:
        avisos.append(
            Aviso(
                "sugerencia",
                "reto",
                "agrega un 'reto' final: practicar recordando fija lo aprendido y genera comentarios.",
            )
        )
    for i, paso in enumerate(guion.pasos, 1):
        for parte in paso.destacar:
            if paso.tex and parte not in paso.tex:
                avisos.append(
                    Aviso("advertencia", f"paso {i}", f"destacar «{parte}» no aparece en la fórmula.")
                )

    # Estilo, emojis y error típico
    con_formula = _bloques_con_formula(guion)
    estirados = _estirados_de_lectura(voces, con_formula, PISO_LECTURA, _mapa_formulas(guion))
    if estirados:
        avisos.append(
            Aviso(
                "sugerencia",
                "lectura",
                f"{len(estirados)} bloques necesitan más tiempo de lectura "
                f"(piso {coma(PISO_LECTURA)} s): +{coma(sum(f for _, f in estirados))} s. "
                "El render los estira solo; se cambia con --piso-lectura.",
            )
        )

    from .emojis import PATRON_EMOJI, es_valido
    from .guion import emojis_del_guion
    from .temas import existe_tema

    if guion.tema and not existe_tema(guion.tema):
        avisos.append(Aviso("advertencia", "tema", f"el tema «{guion.tema}» no existe: mira las opciones con "
                            "./tpi temas."))  # fmt: skip

    for donde, valor in emojis_del_guion(guion):
        if not es_valido(valor):
            avisos.append(Aviso("advertencia", donde, f"el emoji «{valor}» no existe: usa uno de ./tpi emojis "
                                "o guarda tu imagen en mis_ajustes/stickers/."))  # fmt: skip
    en_voz = [seccion for seccion, texto in voces if PATRON_EMOJI.search(texto)]
    for seccion in dict.fromkeys(en_voz):
        avisos.append(Aviso("advertencia", seccion, "la voz contiene un emoji o símbolo que se leería en "
                            "voz alta: ponlo en el campo «emoji»."))  # fmt: skip
    for seccion, texto in _textos_visibles(guion):
        if seccion not in en_voz and PATRON_EMOJI.search(texto):
            avisos.append(Aviso("advertencia", seccion, "hay un emoji dentro del texto y ahí no se dibuja "
                                "bien: ponlo en el campo «emoji»."))  # fmt: skip
    avisos.extend(_avisos_de_glifos(guion))
    avisos.extend(_avisos_leccion73(guion))
    avisos.extend(_avisos_pareja_y_color(guion))
    avisos.extend(_avisos_de_cantidades(guion))
    errores = [i for i, p in enumerate(guion.pasos, 1) if p.error]
    if errores and errores[-1] == len(guion.pasos):
        avisos.append(Aviso("advertencia", f"paso {errores[-1]}", "el último paso es un error típico: agrega "
                            "después la forma correcta."))  # fmt: skip
    if len(errores) > 1 and guion.molde != "tres_errores":
        avisos.append(Aviso("sugerencia", "pasos", f"hay {len(errores)} errores típicos; con uno basta para "
                            "llamar la atención."))  # fmt: skip

    from .guion import problemas_de_molde

    for problema in problemas_de_molde(guion):
        avisos.append(Aviso("advertencia", "molde", problema))

    if guion.metadatos and guion.metadatos.hashtags:
        etiquetas_limpias = [h.lstrip("#").lower() for h in guion.metadatos.hashtags]
        prohibidos = [h for h in etiquetas_limpias if h in _HASHTAGS_PROHIBIDOS_2026]
        if prohibidos:
            avisos.append(
                Aviso(
                    "advertencia",
                    "metadatos",
                    f"Hashtags prohibidos (Regla #22): #{', #'.join(prohibidos)}. "
                    "TikTok e Instagram diluyen la categorización con etiquetas genéricas; usa 3 a 5 temáticas específicas.",
                )
            )
        if len(guion.metadatos.hashtags) > 6:
            avisos.append(
                Aviso(
                    "sugerencia",
                    "metadatos",
                    f"Estrategia 2026 (Regla #22): el guion tiene {len(guion.metadatos.hashtags)} hashtags. "
                    "En Instagram el exceso reduce vistas (-31%) y TikTok premia 1 a 5 temáticos precisos.",
                )
            )

    if guion.redes and guion.redes.instagram and guion.redes.instagram.caption:
        caption = guion.redes.instagram.caption
        if len(caption) > 125:
            avisos.append(
                Aviso(
                    "sugerencia",
                    "redes.instagram",
                    f"el caption tiene {len(caption)} caracteres; para SEO en Instagram conviene "
                    "dejar los primeros 125 con la idea y la búsqueda principal.",
                )
            )

    return Revision(
        segundos=segundos,
        palabras=palabras,
        bloques=len(voces),
        avisos=avisos + _avisos_de_visuales(guion) + _avisos_de_zoom(guion),
        estirados=estirados,
    )


@dataclass
class Ritmo:
    """Lo que dura el video con la voz sola, y lo que necesita para que sus fórmulas se puedan leer."""

    base: float
    segundos: float
    piso: float
    estirados: list[tuple[str, float]]  # (sección, segundos que le faltan a esa fórmula)

    @property
    def motivo(self) -> str:
        """La línea que el panel muestra bajo el número: de dónde sale y qué se puede cambiar."""
        if not self.estirados:
            return f"la voz sola ya deja cada fórmula quieta {coma(self.piso)} s."
        return (
            f"{len(self.estirados)} bloques necesitan más tiempo de lectura "
            f"(piso {coma(self.piso)} s): +{coma(self.segundos - self.base)} s."
        )


def coma(valor: float) -> str:
    return f"{valor:.1f}".replace(".", ",")


def _quieto_estimado(segundos_de_voz: float) -> float:
    """Cuánto queda la fórmula ya escrita y sin moverse, con la voz que tiene ese bloque."""
    escritura = min(ESCRITURA_MAX, max(ESCRITURA_MIN, segundos_de_voz * FRACCION_DE_ESCRITURA))
    return max(0.0, segundos_de_voz - escritura - SALIDA_DE_LA_LINEA)


def segundos_a_esperar(piso: float, quieto: float) -> float:
    """Cuánto hay que estirar un bloque para que su fórmula lleve ``piso`` segundos completa y quieta."""
    return max(0.0, piso - quieto)


def espera_de_lectura(piso: float, *, completa_desde: float, fin_de_bloque: float) -> float:
    """Lo que falta esperar: la fórmula ya sumó lectura desde que quedó completa hasta el fin del
    bloque, incluida la voz que sigue hablando y los énfasis dibujados sobre ella."""
    return segundos_a_esperar(piso, fin_de_bloque - completa_desde)


def piso_adaptativo(tex: str | None, piso_base: float = PISO_LECTURA) -> float:
    """Calcula el tiempo de lectura que requiere una fórmula según su complejidad visual.

    - Fórmulas simples/cortas (ej: x = 2, a = 5): piso ágil (~1.8 s) para mantener dinamismo.
    - Fórmulas intermedias: piso estándar (~2.4 - 2.5 s).
    - Fórmulas complejas (fracciones \\frac, raíces \\sqrt, trinomios): piso extendido (~2.8 - 3.2 s).
    """
    if not tex or piso_base <= 0:
        return piso_base
    t = tex.strip()
    tiene_fraccion = r"\frac" in t or "/" in t
    tiene_raiz = r"\sqrt" in t
    tiene_matrices_o_sistemas = r"\begin" in t or r"\cases" in t
    tiene_potencias_o_subindices = "^" in t or "_" in t

    puntos = 0
    if tiene_fraccion:
        puntos += 2
    if tiene_raiz:
        puntos += 2
    if tiene_matrices_o_sistemas:
        puntos += 3
    if tiene_potencias_o_subindices:
        puntos += 1
    if len(t) > 25:
        puntos += 2
    elif len(t) > 15:
        puntos += 1

    if puntos == 0 and len(t) <= 12:
        return max(1.6, round(piso_base * 0.72, 2))
    elif puntos >= 3:
        return round(piso_base * 1.24, 2)
    return piso_base


def _mapa_formulas(guion: Guion) -> dict[str, str]:
    """Mapea cada bloque con su expresión LaTeX para calibrar el piso de lectura."""
    m: dict[str, str] = {}
    if guion.gancho.tex:
        m["gancho"] = guion.gancho.tex
    for i, d in enumerate(guion.datos, 1):
        if d.tex:
            m[f"dato {i}"] = d.tex
    for i, p in enumerate(guion.pasos, 1):
        if p.tex:
            m[f"paso {i}"] = p.tex
    if guion.resultado.tex:
        m["resultado"] = guion.resultado.tex
    return m


def _bloques_con_formula(guion: Guion) -> set[str]:
    """Las secciones que muestran una fórmula en pantalla; ahí es donde hay que leer, no oír."""
    secciones = {"gancho"} if guion.gancho.tex else set()
    secciones |= {f"dato {i}" for i, d in enumerate(guion.datos, 1) if d.tex}
    secciones |= {f"paso {i}" for i, p in enumerate(guion.pasos, 1) if p.tex}
    return secciones | {"resultado"}


def _estirados_de_lectura(
    voces: list[tuple[str, str]],
    con_formula: set[str],
    piso: float,
    formulas: dict[str, str] | None = None,
) -> list[tuple[str, float]]:
    """(sección, segundos que faltan) por cada bloque con fórmula que no llega al piso de lectura."""
    estirados = []
    for seccion, voz in voces:
        if seccion not in con_formula:
            continue
        tex = formulas.get(seccion) if formulas is not None else None
        piso_efectivo = piso_adaptativo(tex, piso)
        falta = round(segundos_a_esperar(piso_efectivo, _quieto_estimado(estimar_segundos(voz))), 2)
        if falta > 0:
            estirados.append((seccion, falta))
    return estirados


def necesita_segundos(guion: Guion, cierre_por_defecto: str, piso: float = PISO_LECTURA) -> Ritmo:
    """El objetivo de duración que pide el guion: la voz, más lo que falta para leer cada fórmula.

    No es una promesa escrita a mano: se deduce de los pasos que hay. Si el piso es 0 sale el video tal
    como se graba hoy, que es lo que muestra el «cambiar» cuando lo baja.
    """
    base = revisar(guion, cierre_por_defecto).segundos
    estirados = _estirados_de_lectura(
        guion.textos_de_voz(cierre_por_defecto), _bloques_con_formula(guion), piso, _mapa_formulas(guion)
    )
    return Ritmo(base=base, segundos=base + sum(f for _, f in estirados), piso=piso, estirados=estirados)


def _textos_visibles(guion: Guion) -> list[tuple[str, str]]:
    """(sección, texto) de lo que se escribe en pantalla con letras."""
    textos = [("título", guion.titulo), ("gancho", guion.gancho.texto), ("enunciado", guion.enunciado.texto)]
    textos += [(f"paso {i}", p.nota) for i, p in enumerate(guion.pasos, 1) if p.nota]
    if guion.resultado.texto:
        textos.append(("resultado", guion.resultado.texto))
    for campo, seccion in (("verificacion", "verificación"), ("reto", "reto"), ("cierre", "cierre")):
        bloque = getattr(guion, campo)
        if bloque is not None:
            textos.append((seccion, bloque.texto))
    if guion.reto and guion.reto.mito:
        textos.append(("mito del reto", guion.reto.mito.texto))
    if guion.reto and guion.reto.respuesta:
        textos.append(("respuesta del reto", guion.reto.respuesta.texto))
    return textos
