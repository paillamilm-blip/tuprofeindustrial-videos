"""Escena principal de Manim: arma el video completo a partir del guion y del tema.

Estructura (pensada para retener en video corto y para aprender):
1. Gancho: pregunta o dato sorprendente en los primeros 3 segundos (con emoji y fórmula opcionales).
2. Enunciado: lo concreto antes que lo abstracto; se subraya cada dato cuando la voz lo dice.
3. Datos: lista breve que luego queda fija arriba como referencia.
4. Pasos: cada paso es una idea; los términos se mueven de una ecuación a la siguiente
   (``TransformMatchingTex``) para MOSTRAR el cambio en vez de solo narrarlo. Un paso "error típico"
   muestra la forma equivocada y la tacha con una ✗ roja.
5. Resultado destacado, verificación opcional ("¿tiene sentido?") y un reto final para
   practicar recordando (y generar comentarios).
6. Cierre con la marca y un solo llamado a la acción.

Las transiciones se hacen mientras la voz habla, para que no haya silencios muertos.
El tema (``temas.Tema``) decide el marco, los colores, las letras y si los títulos "aparecen" o se
escriben como con plumón.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from manim import (
    DOWN,
    HEAVY,
    LEFT,
    MEDIUM,
    PI,
    RIGHT,
    SEMIBOLD,
    TAU,
    ULTRABOLD,
    UP,
    UR,
    Animation,
    Arrow,
    Circle,
    Circumscribe,
    Create,
    Dot,
    FadeIn,
    FadeOut,
    Flash,
    Group,
    ImageMobject,
    Indicate,
    LaggedStart,
    Mobject,
    MovingCameraScene,
    Polygon,
    Rotate,
    Paragraph,
    Rectangle,
    RoundedRectangle,
    SurroundingRectangle,
    Transform,
    TransformMatchingTex,
    UpdateFromAlphaFunc,
    VGroup,
    VMobject,
    Wiggle,
    Write,
    config,
    rate_functions,
)
from manim.animation.transform import FadeTransformPieces

# Parche de seguridad para Manim en Python 3.10+: zip(..., strict=True) en FadeTransformPieces
# falla si la fórmula fuente y destino tienen cantidad distinta de glifos o partes hijas.
def _safe_ghost_to(self, source, target):
    for sm0, sm1 in zip(source.get_family(), target.get_family()):
        super(FadeTransformPieces, self).ghost_to(sm0, sm1)

FadeTransformPieces.ghost_to = _safe_ghost_to

from manim_voiceover import VoiceoverScene
from manim_voiceover.helper import remove_bookmarks

from . import componentes as c
from . import dibujos as d
from .config import Marca
from .continuidad import cambia_de_tipo, campos_del_visual, emparejar, repartir_salida, sigue
from .didactica import ANCHO_FIJOS, CENTRO_X_FIJOS, PISO_PANEL, banda_de_fijos
from .errores import ErrorMotor
from .guion import SEGUNDOS_ZOOM, Bloque, Guion, Reto
from .pausas import sin_pausas
from .rodaje import rodaje_de_guion
from .revision import (
    PISO_LECTURA,
    espera_de_lectura,
    formula_repetida_en_el_dibujo,
    piso_adaptativo,
)
from .temas import BANDA_PANEL_POR_DEFECTO
from .pilares import mecanica_tiktok
from .voces import RESOLUCION, crear_servicio, precargar_voz


def dibuja_el_sticker(elegido: str | None, de_la_marca: bool, tema_emojis: bool) -> bool:
    """El logo de la marca va también en los temas sobrios; los stickers cómicos siguen apagados."""
    return bool(elegido) and (tema_emojis or de_la_marca)


# Cuánto acerca la cámara en cada paso y en el resultado (multiplica lo ya acercado).
# "base" es el encuadre al que vuelve antes de cada golpe: sin ese aire, el golpe no se nota.
ESCALAS: dict[str, dict[str, float]] = {
    "suave": {"paso": 0.88, "resultado": 0.78, "minima": 0.62, "base": 0.92},
    "fuerte": {"paso": 0.80, "resultado": 0.68, "minima": 0.50, "base": 0.86},
}

# La salida del bloque anterior se apura dentro del mismo play de la entrada: si el dibujo viejo y el
# nuevo se desvanecen a la vez, el cuadro queda con dos ejes y dos títulos pisándose. Es la fracción
# del run_time en la que la salida ya terminó; no roba cuadros a la voz, solo reacomoda el fundido.
SALIDA_ADELANTADA = 0.4


HOLGURA_ANCHO = 0.12  # aire entre lo dibujado y el borde del cuadro cuando la cámara se acerca


# El golpe: la cámara entra rápido, se pasa un poco del encuadre quieto y vuelve a él.
# El margen es lo que entra de más que el borde seguro: dura un instante, no se queda.
GOLPE = {"suave": 0.035, "fuerte": 0.06}
SOBREPASO_MAX = 6.0  # más que esto y el golpe deja de parecer una cámara y parece un error

# El primer plano de un término. El aire es el fondo que queda alrededor de lo destacado; la mínima
# es el freno: más adentro que eso una letra de 84 puntos ocupa todo el cuadro y deja de leerse.
AIRE_PRIMER_PLANO = 3.3
MINIMA_PRIMER_PLANO = 0.46

# El gancho que llena el cuadro («nadie te enseñó», POV): la pregunta sola, sin la marca arriba, y
# con letra un tercio más grande. El centro elegido deja arriba el aire donde todavía no hay cabecera
# y abajo, la banda de los subtítulos.
ESCALA_GANCHO_LLENO = 1.35
Y_GANCHO_LLENO = 2.3
ALTO_GANCHO_LLENO = 6.4  # el techo del bloque: desde aquí la letra cede antes que el encuadre
# Y con figura declarada, la banda del dibujo tampoco baja de esto: la pregunta cede letra antes.
ALTO_MINIMO_BANDA = 1.2

# Cámara en mano. La pausa del video no se congela: el cuadro se desliza despacio sobre su encuadre
# de reposo. El alcance es la separación máxima del reposo y la mínima, la pausa más corta que vale
# la pena mover (una más corta ni se vería).
ALCANCE_DERIVA = 0.34
PAUSA_MINIMA_DERIVA = 0.6
# El respiradero: una cámara sostenida también abre y cierra un poco. En la hoja el papel es casi del
# ancho del cuadro y el paneo no tiene adónde ir; el acercamiento es lo único que se ve siempre.
# Solo acerca (nunca descubre más fondo del que pidió la toma), así que el reposo sigue siendo el techo.
RESPIRO_DERIVA = 0.05


def deriva_desplazamiento(segundos: float) -> tuple[float, float, float]:
    """Cuánto se separa el cuadro de su reposo a los ``segundos`` acumulados de cámara en mano.

    Arranca en cero para que la primera pausa no parezca un salto, y usa periodos distintos por eje
    que no coinciden dentro de un video: el cuadro nunca vuelve al mismo punto en el mismo momento.
    El tercero es el respiradero, siempre entre 0 y ``RESPIRO_DERIVA``: la toma nunca se abre más de
    lo que pidió el golpe.
    """
    return (
        ALCANCE_DERIVA * math.sin(0.79 * segundos) * math.cos(0.21 * segundos),
        ALCANCE_DERIVA * 0.62 * math.sin(0.53 * segundos),
        RESPIRO_DERIVA * (0.5 - 0.5 * math.cos(0.41 * segundos)),
    )


def avance_de_movimiento(duracion: float, ventana: float) -> tuple[float, bool]:
    """Cuánto de la simulación cabe en la voz, y si hubo que cortarla.

    La física manda: el reloj de la simulación corre a su ritmo real y la escena no lo estira
    ni lo apura. Si la voz se queda corta, se ve el principio y se avisa en la revisión.
    """
    if duracion <= 0 or ventana >= duracion:
        return 1.0, False
    return max(ventana / duracion, 0.0), True


def piezas_de(grupo: Mobject) -> list[Mobject]:
    """Lo que se ve de un dibujo, pieza por pieza (trazos, letras, imágenes): lo que se compara entre pasos.

    No solo las hojas: una flecha tiene su propia línea Y una punta hija, y la línea también cuenta.
    """
    return [
        m
        for m in grupo.get_family()
        if isinstance(m, ImageMobject) or (isinstance(m, VMobject) and len(m.points) > 0)
    ]


def clave_de_pieza(m: Mobject) -> tuple:
    """Cómo se reconoce una pieza idéntica en el paso siguiente: forma, sitio y color, redondeados.

    ``+ 0.0`` convierte -0.0 en 0.0, que si no tendrían bytes distintos y no se reconocerían.
    """
    if isinstance(m, ImageMobject):
        sitio = np.round(m.get_center(), 2) + 0.0
        return ("imagen", m.pixel_array.shape, hash(m.pixel_array.tobytes()), sitio.tobytes(),
                round(m.width, 2), round(m.height, 2))
    puntos = np.round(np.asarray(m.points, dtype=float), 2) + 0.0
    if not isinstance(m, VMobject):
        return (type(m).__name__, puntos.shape, hash(puntos.tobytes()))
    return (
        type(m).__name__, puntos.shape, hash(puntos.tobytes()),
        str(m.get_stroke_color()), str(m.get_fill_color()),
        round(float(m.get_stroke_width()), 2), round(float(m.get_stroke_opacity()), 2),
        round(float(m.get_fill_opacity()), 2),
    )


def movimiento_de(dibujo: d.Dibujo, avance: float) -> Animation:
    """La animación que recorre la pose del dibujo de 0 a ``avance`` sobre su propio grupo.

    El grupo del dibujo tiene que ser el objeto animado: así Manim lo vuelve a pintar en cada cuadro.
    """
    return UpdateFromAlphaFunc(dibujo.mobs, lambda _m, alfa: dibujo.vivo(alfa * avance))


def recorrido_sin_fisica(ventana: float) -> tuple[float, float]:
    """``(segundos, avance)`` de un recorrido sin reloj físico: ocupa la ventana entera y llega al final.

    Una tangente que barre la curva o una órbita de cámara no tienen velocidad «real» que mentir:
    se reparten en la voz del paso y siempre terminan en su pose final.
    """
    return max(ventana, 0.35), 1.0


def plan_de_movimiento(duracion: float, restante: float) -> tuple[float, float, float, bool]:
    """Reparte lo que queda de voz: un cuarto para que el dibujo entre y el resto para la física.

    Devuelve ``(entrada, ventana, avance, se_corta)``. ``entrada + ventana == restante``, así el
    paso nunca se pasa de la voz; cuando la física no cabe, ``avance`` dice dónde se corta.
    """
    entrada = max(restante * 0.25, 0.35)
    ventana = max(restante - entrada, 0.35)
    avance, se_corta = avance_de_movimiento(duracion, ventana)
    return entrada, ventana, avance, se_corta


# El tablero partido (``partida: mitades``): arriba el error con su rótulo MITO, abajo la forma
# correcta con REALIDAD. Ninguna de las dos se achica ni sube de sitio; cada línea se escribe en su
# casillero y la cámara se inclina hacia la que está hablando. El casillero es más angosto que la
# hoja entera a propósito: es lo único que le deja a la cámara papel libre para bajar de una mitad
# a la otra, y como además entra, la letra sale del mismo tamaño que en el plano general de siempre.
ANCHO_CASILLERO = 3.9

# Lo mínimo que el dibujo terminado queda a la vista antes del paso siguiente (s): el proyectil que
# cae, los cubos llenos o la traza del péndulo se tienen que poder mirar, no solo ver pasar.
PISO_DIBUJO = 2.0

# Las partes de un dibujo que se miran de cerca: cuando la voz nombra una de estas claves, la escena
# hace la lupa de objeto (Indicate + Circumscribe) en vez del resaltado común. Un agujero, un hueco de
# rosca o un punto clave son todos lo mismo: un sitio pequeño que hay que señalar con zoom.
CLAVES_DE_ZOOM = (
    "hueco",
    "discontinuidad",
    "enfocar",
    "foco",
    "punto clave",
    "agujero",
    "perforación",
    "centroide",
)

# Los dibujos que son la prueba de la idea (no su ilustración): se trazan antes que la fórmula del paso.
DIBUJOS_QUE_DEMUESTRAN = frozenset({"escala"})
AIRE_CASILLERO = 0.5

# Los subtítulos se queman después, centrados en el 72 % del alto (y ≈ -1,76). Lo que se escribe
# en pantalla tiene que quedar por encima de esa banda o el subtítulo le pasa por encima.
Y_SOBRE_SUBTITULOS = -1.22


def banda_subtitulo() -> float:
    """El tramo de abajo que se lleva el subtítulo quemado, según el tema activo."""
    return c.estilo_activo().banda_subtitulo


def aire_dibujo() -> float:
    """El respiro entre el techo del dibujo y la línea más baja de los pasos, según el tema activo."""
    return c.estilo_activo().aire_dibujo


def __getattr__(nombre: str) -> float:
    # Los nombres de siempre (los tests los importan así) resuelven contra el tema activo.
    if nombre == "BANDA_SUBTITULO":
        return banda_subtitulo()
    if nombre == "AIRE_DIBUJO":
        return aire_dibujo()
    raise AttributeError(f"module {__name__!r} has no attribute {nombre!r}")


def franja_del_dibujo(
    paisaje: Paisaje,
    alto_cuadro: float,
    escala_reposo: float,
    fondo_papel: float,
    tope: float,
    techo: float | None = None,
    borde_papel: float | None = None,
) -> tuple[float, float, float]:
    """(piso de los pasos, centro del dibujo, alto del dibujo) en el plano de reposo.

    El dibujo se apoya en el filo de abajo que le deja el subtítulo quemado y llena la banda que
    le queda por arriba: sin tope de catálogo, porque recortaba el dibujo aunque sobrase hueco.
    Los pasos se detienen en la reserva de siempre, que es lo que mantiene grande la letra.

    ``techo`` es ese filo de arriba puesto a mano: en el gancho no hay pizarra de pasos que
    respetar, así que la banda sube hasta el piso de la pregunta en vez de hasta la reserva.
    ``borde_papel`` es el fondo real del papel (no la reserva de la zona): en la hoja cuadriculada
    la grilla sigue bajando bajo la zona de pasos, y ahí el dibujo también puede bajar.
    """
    aire = aire_dibujo()
    fondo = fondo_papel + d.ALTO_DIBUJO + aire
    filo = borde_papel if borde_papel is not None else fondo_papel
    piso = max(filo, paisaje.centro_y - (0.5 - banda_subtitulo()) * alto_cuadro * escala_reposo)
    arriba = min(tope, fondo if techo is None else techo)
    return fondo, piso + (arriba - aire - piso) / 2, arriba - aire - piso  # fmt: skip


def reparto_del_resultado(
    paisaje: Paisaje,
    alto_cuadro: float,
    escala: float,
    *,
    alto_caja: float,
    techo_zona: float,
    piso_zona: float,
    aire: float,
) -> tuple[float, tuple[float, float]]:
    """(centro de la caja, (centro y alto del dibujo)) cuando el resultado trae su figura.

    La caja se apoya en el techo de la zona y el dibujo se queda con lo que queda debajo, hasta el filo
    del subtítulo. Ese filo se mide con la escala a la que la cámara va a quedar en el resultado, no con
    la de reposo: acercada, el subtítulo cubre más mundo y la banda calculada en reposo se tapaba.
    """
    centro_caja = techo_zona - alto_caja / 2
    _, centro_dibujo, alto_dibujo = franja_del_dibujo(
        paisaje,
        alto_cuadro,
        escala,
        piso_zona,
        techo_zona,
        techo=centro_caja - alto_caja / 2,
        borde_papel=paisaje.centro_y - paisaje.medio_alto,
    )
    return centro_caja, (centro_dibujo, alto_dibujo)


def piso_del_gancho(
    alto_bloque: float, *, techo_zona: float, piso_zona: float, aire: float, banda: float
) -> float:
    """Hasta dónde puede bajar la pregunta del gancho sin dejar a su figura sin banda donde caer.

    Si la zona sobra sale el fondo natural (el techo menos su alto) y el gancho no cede nada de letra; si la
    pregunta es larga sale el mínimo garantizado, porque una banda de menos de un mundo no es un dibujo: son
    cuarenta píxeles de hexágono aplastado debajo de la pregunta.
    """
    return max(piso_zona + aire + banda, techo_zona - 0.15 - alto_bloque)


@dataclass(frozen=True)
class Paisaje:
    """Hasta dónde llega lo dibujado: si la cámara mira más allá, aparece el escritorio vacío."""

    medio_alto: float
    centro_y: float
    ancho_util: float  # lo más ancho que se dibuja: acercarse más lo corta por los lados
    # Lo que llega de izquierda a derecha el fondo (no la letra): el techo del paneo horizontal.
    medio_ancho: float = 4.5  # la pizarra y su cuadrícula ocupan el cuadro entero (9 / 2)


def paisaje_del_tema(tema: Any) -> Paisaje:
    if tema.marco == "hoja":
        return Paisaje(c.HOJA_ALTO / 2, c.HOJA_CENTRO_Y, c.ancho_util_de(tema), c.HOJA_ANCHO / 2)
    return Paisaje(7.9, 0.0, c.ancho_util_de(tema))  # la cuadrícula de la pizarra llega hasta ±8


def escala_del_paso(actual: float, modo: str) -> float:
    ajuste = ESCALAS.get(modo, ESCALAS["suave"])
    return max(ajuste["minima"], actual * ajuste["paso"])


def escala_del_resultado(actual: float, modo: str) -> float:
    ajuste = ESCALAS.get(modo, ESCALAS["suave"])
    return max(ajuste["minima"], actual * ajuste["resultado"])


def escala_base(modo: str) -> float:
    """El encuadre del que sale cada golpe: al volver a él, la cámara se toma aire para entrar."""
    return ESCALAS.get(modo, ESCALAS["suave"])["base"]


# Cuánto agranda la lupa como mucho. Con 1,34 el trazo se nota más grueso sin despegarse del papel.
ZOOM_MAX = 1.34


def escala_de_zoom(centro: float, alto: float, piso: float, techo: float, maximo: float = ZOOM_MAX) -> float:
    """Cuánto se puede agrandar un dibujo sobre su centro sin salirse de la banda de lectura.

    La banda va de ``piso`` (el ``piso_de_lectura`` del tema: ahí empiezan los subtítulos) a ``techo``.
    Si el dibujo ya la llena, devuelve ``1.0``: la lupa no se paga con letras cortadas ni invadiendo el
    subtítulo, que es exactamente lo que Lección 42 le prohibió a la cámara.
    """
    if alto <= 0:
        return 1.0
    libre = min(techo - centro, centro - piso) * 2.0
    return max(1.0, min(maximo, libre / alto))


# Qué fracción de la mitad del barrido se gasta entrando y saliendo; el resto se sostiene en el detalle.
LUPA_FLOTA = 0.7


def escala_de_lupa(segundos: float, escala_max: float) -> float:
    """Dónde está la lupa en el segundo ``segundos`` del barrido de ``SEGUNDOS_ZOOM``.

    Entra, se sostiene sobre el detalle y sale sola: el dibujo vuelve a su escala exacta, así el paso
    siguiente puede heredarlo sin salto (Lección 42: el cuadro no se queda acercado).
    """
    if segundos <= 0 or segundos >= SEGUNDOS_ZOOM or escala_max <= 1.0:
        return 1.0
    mitad = SEGUNDOS_ZOOM / 2
    tramo = min(segundos, SEGUNDOS_ZOOM - segundos) / (mitad * LUPA_FLOTA)
    return 1.0 + (escala_max - 1.0) * rate_functions.smooth(min(1.0, tramo))


def _lupa_de(foco: Mobject | None, factor: float, duracion: float) -> list[Animation]:
    """Un tramo de la lupa sobre el dibujo del paso.

    Se agranda el grupo sobre su propio centro: ``camera.frame`` no se toca, y por eso los subtítulos,
    el rótulo y el panel quedan quietos sin tener que pegarlos a nada.
    """
    if foco is None or abs(factor - 1.0) <= 1e-4 or duracion <= 0:
        return []
    return [foco.animate.scale(factor, about_point=foco.get_center()).build()]


def pico_del_golpe(paisaje: Paisaje, ancho_cuadro: float, modo: str) -> float:
    """Hasta dónde llega la cámara en el pico: un poco más adentro que el borde seguro."""
    ajuste = ESCALAS.get(modo, ESCALAS["suave"])
    seguro = (paisaje.ancho_util + HOLGURA_ANCHO) / ancho_cuadro
    return max(ajuste["minima"], seguro - GOLPE.get(modo, GOLPE["suave"]))


def ritmo_de_golpe(sobrepaso: float) -> Callable[[float], float]:
    """Entra rápido, se pasa del destino (``sobrepaso`` veces el camino) y frena hasta él."""

    def ritmo(t: float) -> float:
        if t < 0.35:
            return sobrepaso * rate_functions.ease_out_cubic(t / 0.35)
        return sobrepaso + (1.0 - sobrepaso) * rate_functions.smooth((t - 0.35) / 0.65)

    return ritmo


def encuadre(
    objetivo_y: float,
    escala: float,
    paisaje: Paisaje,
    alto_cuadro: float,
    ancho_cuadro: float,
    minima: float,
    objetivo_x: float = 0.0,
) -> tuple[float, float, float]:
    """Escala efectiva y centro (x, y) a los que puede ir la cámara sin salirse de lo dibujado.

    Nunca se aleja más allá del cuadro completo (escala máxima 1), no recorta lo dibujado por los
    lados y se detiene en el borde del fondo en los dos ejes.
    """
    por_ancho = (paisaje.ancho_util + HOLGURA_ANCHO) / ancho_cuadro
    acercada = min(1.0, max(minima, por_ancho, escala))
    return (
        acercada,
        _centro_x(objetivo_x, acercada, ancho_cuadro, paisaje),
        _centro_y(objetivo_y, acercada, alto_cuadro, paisaje),
    )


def encuadre_primer_plano(
    centro_x: float,
    centro_y: float,
    ancho: float,
    alto: float,
    paisaje: Paisaje,
    alto_cuadro: float,
    ancho_cuadro: float,
) -> tuple[float, float, float]:
    """La toma más cerrada de un bulto: escala y centro (x, y), en unidades de la pizarra.

    A diferencia del plano general, el límite lo pone lo ancho del propio bulto con su aire alrededor
    —no lo más ancho de la hoja—, así que aquí la cámara sí puede entrar de verdad. Se frena en la
    legibilidad (``MINIMA_PRIMER_PLANO``) y en el borde del fondo dibujado, que es lo que corta.
    """
    # Un bulto alto y angosto (una raíz, una fracción) se encuadra por su alto, no por su ancho.
    base = max(ancho, alto * ancho_cuadro / alto_cuadro) + AIRE_PRIMER_PLANO
    acercada = min(1.0, max(MINIMA_PRIMER_PLANO, (base + HOLGURA_ANCHO) / ancho_cuadro))
    return (
        acercada,
        _centro_x(centro_x, acercada, ancho_cuadro, paisaje),
        _centro_y(centro_y, acercada, alto_cuadro, paisaje),
    )


def encuadre_con_deriva(
    base_x: float,
    base_y: float,
    escala: float,
    fase: float,
    paisaje: Paisaje,
    alto_cuadro: float,
    ancho_cuadro: float,
) -> tuple[float, float, float]:
    """El encuadre que pidió la toma, corrido y respirando como una cámara sostenida en la mano.

    Devuelve ``(escala, x, y)`` del cuadro real. Se mide siempre desde el reposo de la toma (no desde
    donde terminó el último deslizamiento) y se frena en el borde del fondo, así que el cuadro se mueve
    sin descubrir nunca el escritorio.
    """
    dx, dy, dz = deriva_desplazamiento(fase)
    e = escala * (1.0 - dz)
    return (
        e,
        _centro_x(base_x + dx, e, ancho_cuadro, paisaje),
        _centro_y(base_y + dy, e, alto_cuadro, paisaje),
    )


def _centro_x(objetivo_x: float, escala: float, ancho_cuadro: float, paisaje: Paisaje) -> float:
    libre = max(0.0, paisaje.medio_ancho - ancho_cuadro * escala / 2)
    return min(libre, max(-libre, objetivo_x))


def _centro_y(objetivo_y: float, escala: float, alto_cuadro: float, paisaje: Paisaje) -> float:
    libre = max(0.0, paisaje.medio_alto - alto_cuadro * escala / 2)
    return min(paisaje.centro_y + libre, max(paisaje.centro_y - libre, objetivo_y))


def encuadre_de_casillero(
    ancho: float,
    alto: float,
    objetivo_y: float,
    paisaje: Paisaje,
    alto_cuadro: float,
    ancho_cuadro: float,
) -> tuple[float, float, float]:
    """La toma que mira una sola mitad del tablero partido.

    El límite lo pone el ancho del casillero, no el de la hoja entera: por eso la cámara puede entrar
    de verdad y, al entrar, le queda papel de sobra arriba y abajo para inclinarse de una mitad a la
    otra sin descubrir el escritorio.

    Lo dibujado adentro no puede bajar a la banda del subtítulo, así que la toma se inclina hacia
    abajo hasta dejarle el filo del bulto justo encima; y como el papel tiene un fondo, si con la
    cámara al ras no alcanza la toma se cierra un poco más (el ``techo``).
    """
    base = max(ancho, alto * ancho_cuadro / alto_cuadro) + AIRE_CASILLERO
    e = min(1.0, max(MINIMA_PRIMER_PLANO, (base + HOLGURA_ANCHO) / ancho_cuadro))
    fondo = objetivo_y - alto / 2
    borde_papel = paisaje.centro_y - paisaje.medio_alto
    banda = banda_subtitulo()
    e = min(e, max(MINIMA_PRIMER_PLANO, (fondo - borde_papel) / (banda * alto_cuadro)))
    objetivo_y = min(objetivo_y, fondo + (0.5 - banda) * alto_cuadro * e)
    return e, _centro_x(0.0, e, ancho_cuadro, paisaje), _centro_y(objetivo_y, e, alto_cuadro, paisaje)


def casilleros_de_mitades(tope: float, fondo: float) -> dict[str, tuple[float, float, float]]:
    """``(etiqueta, línea, alto máximo)`` de cada una de las dos mitades del tablero partido.

    El casillero de abajo no se corre a mitad de video: si algún paso trae dibujo, su franja ya está
    reservada en ``fondo``, así que las dos mitades quedan fijadas desde el primer paso.
    """
    alto = (tope - fondo) / 2.0
    mitad = tope - alto
    return {
        "arriba": (tope - 0.32, (mitad + tope - 0.62) / 2, alto - 0.62),
        "abajo": (mitad - 0.32, (fondo + mitad - 0.62) / 2, alto - 0.62),
    }


CAIDA_CAJA = 1.4  # lo que tardan la fórmula y su caja en armarse (0,9 del paso + 0,5 del golpe)
AIRE_TAPA = 0.35  # el número se queda tapado, como mínimo, este rato
COLA_DE_VOZ = 0.4  # la tapa se levanta con la frase todavía sonando


def momento_del_destape(duracion_voz: float) -> float:
    """Segundo del bloque de voz en que se levanta la tapa del resultado.

    El número debe asomarse cuando la voz lo dice, no antes. Como no sabemos en qué palabra cae,
    hay dos anclas: nunca se levanta antes de que la caja esté armada (si no, la tapa dura un
    parpadeo) ni, cuando la frase alcanza, después de que la voz terminó (si no, el número llega
    en silencio).
    """
    destape = max(CAIDA_CAJA + AIRE_TAPA, duracion_voz * 0.55)
    return min(destape, max(CAIDA_CAJA, duracion_voz - COLA_DE_VOZ))


PROPORCION_TONO_TAPA = 0.14  # apenas un punto de acento: lo justo para que la tapa se vea pegada
PROPORCION_PLIEGUE = 0.2  # el pliegue y el borde son la misma nota, más sombra
ALTO_PLEGUE = 0.42  # el lado del triángulo de la esquina doblada


def tono_de_tapa(papel: str, mezcla: str, proporcion: float) -> str:
    """El color de la tapa del resultado: el fondo tirado un punto hacia ``mezcla``.

    Soltar el color exacto del fondo dejaba en la hoja un hueco blanco que borraba la rejilla; un
    tono apenas apartado, con borde fino y esquina doblada, se lee nota pegada encima del papel.
    Mezclando hacia el negro sale el pliegue y el filo de esa misma nota.
    """

    def canales(hex_color: str) -> list[int]:
        return [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]

    mezclado = [round(a + (b - a) * proporcion) for a, b in zip(canales(papel), canales(mezcla))]
    return "#{:02X}{:02X}{:02X}".format(*mezclado)


@dataclass
class OpcionesEscena:
    proveedor: str
    voz: str
    velocidad: str
    linea_de_tiempo: Path
    # progreso(bloque_actual, total_bloques, seccion): para barras de progreso (panel)
    progreso: Callable[[int, int, str], None] | None = None
    solo_gancho: bool = False  # laboratorio de ganchos: cabecera + gancho, nada más
    # Segundos que toda fórmula debe llevar completa y quieta antes de que entre el paso siguiente.
    piso_lectura: float = PISO_LECTURA
    tono: str = "+0Hz"  # pitch de la voz (edge-tts): acerca o aleja el timbre sin cambiar de voz
    # Las decisiones de herramientas (didactica.recursos_del_guion) para el registro; None = guion
    # heredado sin contenido ni recursos propios (el registro no cambia).
    didactica: list[dict] | None = None
    tema_clave: str | None = None  # efectivo, incluida la elección --tema; no se infiere del nombre


ALTO_MAX_CONCLUSION = 4.4  # fórmula + párrafo dentro de la caja de la conclusión


def _partes_resultado(r: Any, tema: Any) -> tuple[VGroup, RoundedRectangle, Mobject | None, Mobject, VGroup]:
    """Cabeza «CONCLUSIÓN», caja, fórmula (o None) y párrafo de una conclusión con texto.

    La fórmula, si la hay, es la pieza principal; el texto la interpreta debajo. Usa el estilo
    activo (``c.usar_estilo``): quien llama lo fija y lo restablece.
    """
    col = tema.colores
    ancho = c.ANCHO_UTIL - 1.0
    eq = c.ecuacion(r.tex, c.TAM_RESULTADO, col.formulas, ancho_max=ancho) if r.tex.strip() else None
    tam = c.TAM_CUERPO if eq is not None else c.TAM_CUERPO + 5
    parrafo = c.parrafo(r.texto, tam, SEMIBOLD, col.texto, ancho_max=ancho - 0.3, max_lineas=4)
    cuerpo = VGroup(*([eq] if eq is not None else []), parrafo).arrange(DOWN, buff=0.35)
    # Alto máximo fijo: la letra mide un poco distinto en Mac, Linux y Windows, y una conclusión
    # larga no debe depender de eso para caber (la revisión ya sugiere acortarla).
    if cuerpo.height > ALTO_MAX_CONCLUSION:
        cuerpo.scale_to_fit_height(ALTO_MAX_CONCLUSION)
    cuerpo.set_z_index(1)
    caja = RoundedRectangle(corner_radius=0.22, width=cuerpo.width + 0.9, height=cuerpo.height + 0.7)
    caja.set_fill(col.acento, 0.12).set_stroke(col.acento, 5)
    cuerpo.move_to(caja)
    cabeza = VGroup(c.visto(col.exito), c.texto("CONCLUSIÓN", c.TAM_ETIQUETA + 2, ULTRABOLD, col.exito))
    cabeza.arrange(RIGHT, buff=0.2)
    VGroup(cabeza, VGroup(caja, cuerpo)).arrange(DOWN, buff=0.32)
    return cabeza, caja, eq, parrafo, cuerpo


def componente_resultado(guion: Guion, tema: Any) -> VGroup:
    """La conclusión en texto tal como se dibuja (para medirla sin renderizar el video)."""
    token = c.usar_estilo(tema)
    try:
        cabeza, caja, _, _, cuerpo = _partes_resultado(guion.resultado, tema)
        return VGroup(cabeza, caja, cuerpo)
    finally:
        c.restablecer_estilo(token)


@dataclass
class Linea:
    """Una línea de la pizarra de pasos: [nota?, ecuación, tachado?] (los emojis no pasan al historial)."""

    mobs: list[Mobject]
    eq: Mobject


def olvida_en_ancla(pila: list[Linea], ultima: Any) -> list[Linea]:
    """Las líneas que salen de pantalla al entrar el paso siguiente, en el modo ancla.

    Se queda solo la última correcta: es la que dice de dónde viene la transformación. Un paso
    hablado o tachado no deja ancla, así que si ``ultima`` es None la pizarra queda vacía.
    """
    return [linea for linea in pila if linea.eq is not ultima]


def _color_cancelacion(col: Any) -> str:
    """Color para rayas de simplificación (`/`): distinto del rojo `col.error` reservado para la `✗`."""
    acento = str(getattr(col, "acento", "#F59E0B") or "#F59E0B")
    error = str(getattr(col, "error", "#EF4444") or "#EF4444")
    return "#F59E0B" if acento.lower() == error.lower() else acento


def _tachas_de_cancelacion(
    eq: Mobject, color: str, cancelar: list[str] | None = None
) -> list[tuple[str | None, VGroup]]:
    """Devuelve pares ``(palabra_clave_opcional, VGroup_de_rayas)`` para cancelar términos con `/`.

    - Si ``cancelar`` trae términos explícitos (ej. ``['x^2']``), traza `/` sobre cada aparición.
    - Si detecta ``\\sqrt{...^2}``, separa en dos piezas: primero la raíz (``'raíz'``) y luego el
      exponente ``²`` (``'cuadrado'``) para animarlas al milisegundo en que se pronuncia cada una.
    """
    if cancelar:
        piezas_buscadas: list[Mobject] = []
        for term in cancelar:
            if not term:
                continue
            for p in c.partes_por_tex(eq, term):
                if p not in piezas_buscadas:
                    piezas_buscadas.append(p)
        if piezas_buscadas:
            return [(None, VGroup(*[c.tacha_de(p, color) for p in piezas_buscadas]))]

    for sub in eq.submobjects:
        tex_sub = getattr(sub, "tex_string", "")
        if "\\sqrt" in tex_sub and "^2" in tex_sub and len(sub.submobjects) >= 4:
            return [
                ("raíz", VGroup(c.tacha_de(sub.submobjects[0], color))),
                ("cuadrado", VGroup(c.tacha_de(sub.submobjects[-1], color))),
            ]
    if len(eq.submobjects):
        return [(None, VGroup(c.tacha_de(eq.submobjects[0], color)))]
    return []


def _primer_momento(escena: Any, tr: Any, claves: tuple[str, ...]) -> float | None:
    tiempos = [t for k in claves if (t := escena.momento(tr, k)) is not None]
    return min(tiempos) if tiempos else None


def _animar_cancelacion_en_voz(
    escena: Any,
    tr: Any,
    eq: Mobject,
    color: str,
    cancelar: list[str] | None = None,
    *,
    t_fallback: float | None = None,
) -> list[VGroup]:
    """Anima rayas diagonales `/` sobre términos cancelados, sincronizadas palabra a palabra."""
    grupos = _tachas_de_cancelacion(eq, color, cancelar)
    if not grupos:
        return []
    creados: list[VGroup] = []
    if len(grupos) == 2 and grupos[0][0] == "raíz" and grupos[1][0] == "cuadrado":
        t_raiz = _primer_momento(escena, tr, ("raíz", "raiz"))
        t_cuad = _primer_momento(escena, tr, ("cuadrado", "elevado al cuadrado"))
        if t_raiz is not None and t_cuad is not None:
            pares = sorted([(t_raiz, grupos[0][1]), (t_cuad, grupos[1][1])], key=lambda x: x[0])
            for t_p, grp in pares:
                escena.hasta(tr, t_p)
                escena.play(Create(grp), run_time=0.32)
                creados.append(grp)
            return creados
    t_base = t_fallback if t_fallback is not None else _primer_momento(
        escena,
        tr,
        ("tachan", "tachas", "tacha", "cancelan", "cancelas", "cancela", "simplifican", "simplificas", "simplifica", "eliminas", "elimina"),
    )
    if t_base is not None:
        escena.hasta(tr, t_base)
        juntos = VGroup(*[g for _, g in grupos])
        escena.play(Create(juntos), run_time=0.4)
        creados.append(juntos)
    return creados
def ancla_del_enunciado(pasos: Any, gancho: Any, enunciado: Any = None) -> Any:
    """El objeto visual que ancla la intro: el dibujo del enunciado, el primer dibujo del desarrollo
    o el de la promesa.

    Es el cuerpo que se va a estudiar (un sólido 3D, un circuito, un gráfico), no la matemática:
    aparece junto al enunciado, antes de los datos y los pasos. Si el ejercicio no tiene ningún
    dibujo no se inventa un ancla: el enunciado queda solo con su texto, como siempre.
    """
    propio = getattr(enunciado, "visual", None)
    if propio is not None:
        return propio
    pasos_lista = list(pasos)
    if pasos_lista and getattr(pasos_lista[0], "visual", None) is not None:
        return pasos_lista[0].visual
    for paso in pasos_lista[1:]:
        visual = getattr(paso, "visual", None)
        if visual is not None:
            # Si el primer paso omitió a propósito una gráfica analítica o barras para introducirla
            # recién cuando la voz la nombra, no la adelantamos en la tarjeta PROBLEMA.
            if getattr(visual, "tipo", None) in ("grafico_funcion", "barras", "torta"):
                return getattr(gancho, "visual", None)
            return visual
    return getattr(gancho, "visual", None)


def ancla_en_arranque(dibujo) -> None:
    """La miniatura del panel se ve terminada; el ancla de la intro se ve planteada.

    ``dibujar_visual`` deja la pose final a propósito, así la tarjeta del panel muestra el resultado.
    En el enunciado eso es un spoiler: una carrera aparecería con las dos bolas abajo y el veredicto
    escrito antes de que alguien la corra. Los dibujos con reloj vuelven al instante cero; los que no lo
    tienen (un gráfico de barras, un sólido con su área) traen su propio ``arranque``, que es lo único que
    sabe qué parte es la respuesta. Un circuito no tiene nada que esconder: ``arranque`` es None y no se mueve.
    """
    if dibujo.arranque is not None:
        dibujo.arranque()
    # Un recorrido sin reloj físico (la tangente que barre, el área que se pinta) también es un recorrido
    # que acá no corrió: ``pose_final`` en 1.0 haría que el paso 1 lo diera por terminado y lo plantara en
    # el borde final sin barrerlo nunca.
    reloj_plantado = dibujo.vivo is not None
    if reloj_plantado:
        dibujo.vivo(0.0)
    if dibujo.arranque is not None or reloj_plantado:
        # El recorrido del ancla no corrió. Si ``pose_final`` se queda en 1.0, el primer paso —que toma el
        # dibujo del enunciado como anterior— cree que la física ya está hecha: la planta y nunca la anima.
        dibujo.pose_final = 0.0


def hereda_el_recorrido(previo, dibujo) -> bool:
    """El dibujo nuevo es el mismo que sigue en pantalla y su física ya recorrió: no se vuelve a correr.

    Repetir el recorrido haría volver la bola al suelo o vaciar los cubos en cada paso. El ancla de la intro
    es la excepción: llega planteada (``pose_final`` 0.0), así que el paso 1 no hereda nada —cae la bola
    recién ahí, con la voz del paso. Un 0,6 es una voz cortada a mitad: se sigue desde ese instante. Un
    cuerpo 3D sí se mueve aunque haya terminado: va a su vista nueva.

    Con un ``grafico_funcion`` no basta: la identidad del dibujo ignora ``desde``/``hasta`` porque describen
    lo que se muestra, no lo que el dibujo es. La curva del paso 2 es la misma curva, pero el tramo narrado
    es otro y su barrido nunca corrió; por eso se compara ``recorrido``.
    """
    return (
        dibujo.vivo is not None
        and bool(dibujo.duracion)
        and dibujo.vista_final is None
        and previo is not None
        and previo.vivo is not None
        and previo.pose_final > 0.0
        and (previo.recorrido is None or previo.recorrido == dibujo.recorrido)
    )


def gramatica_de(tema, n_pasos: int) -> tuple[VGroup | None, VGroup | None]:
    g = tema.gramatica
    if not c.gramatica_activa(tema) or not n_pasos:
        return None, None
    token = c.usar_estilo(tema)
    try:
        paleta = g.paleta(tema.colores)
        tabs = c.tabs_de_pasos(n_pasos, 1, paleta) if g.tabs else None
        if tabs is not None and tabs.width > c.ancho_util_de(tema):
            tabs.scale_to_fit_width(c.ancho_util_de(tema))
        panel = (
            c.panel_persistente(
                n_pasos, [], paleta, c.ancho_util_de(tema), tema.colores.panel, tema.colores.borde,
                alto_max=tema.layout.banda_panel or BANDA_PANEL_POR_DEFECTO,
            )
            if g.panel else None
        )
        return tabs, panel
    finally:
        c.restablecer_estilo(token)


class VideoEjercicio(VoiceoverScene, MovingCameraScene):
    def __init__(
        self, guion: Guion, marca: Marca, tema: Any, opciones: OpcionesEscena, **kwargs: Any
    ) -> None:
        self.guion = guion
        self.marca = marca
        self.tema = tema
        self.op = opciones
        self.mecanica = mecanica_tiktok(guion, opciones.tema_clave)
        self.col = tema.colores
        self.color_materia = getattr(tema.materias, guion.materia)
        self.plumon = tema.animacion.titulos == "plumon"
        self.mayus = tema.tipografia.titulos.mayusculas
        self.bloques_voz: list[dict[str, Any]] = []
        self.clips_3d: list[dict[str, Any]] = []
        # Cuántos segundos esperó el piso de lectura en total: lo que el panel perdona de la promesa.
        self.silencio_de_lectura = 0.0
        self._dibujo_listo_en: float | None = None  # cuándo quedó completo el dibujo del paso en curso
        # La lupa de ``zoom_continuo``: el grupo del dibujo, hasta dónde llega, dónde está y cuánto va.
        self._lupa_foco: Mobject | None = None
        self._lupa_max = 1.0
        self._lupa_k = 1.0
        self._lupa_t = 0.0
        self._titulo_oculto = False  # las dos mitades apagan el título mientras la cámara está en un casillero
        self._pendientes: list[Animation] = []  # transiciones para el próximo bloque de voz
        self._total_bloques = len(guion.textos_de_voz(marca.cierre.voz))
        # El molde decide las palabras; la receta de rodaje, cómo se filman esos pasos.
        self.receta = rodaje_de_guion(guion)
        self._chip_vivo: VGroup | None = None  # el «✗ 1 de 3» del rincón, si la receta lo pide
        # Cámara: el tema dice hasta dónde puede mirar; el guion, cuánto se acerca.
        self.modo_camara = guion.camara
        self.paisaje = paisaje_del_tema(tema)
        self.alto_cuadro = float(config.frame_height)
        self.ancho_cuadro = float(config.frame_width)
        self._camara_escala = 1.0
        self._con_conclusion = False  # el resultado cerró con una conclusión en texto
        self.dibujo_resultado: d.Dibujo | None = None  # la figura del bloque de respuesta, si el guion la pidió
        self.dibujo_gancho: d.Dibujo | None = None  # la figura del gancho, que se va con la pregunta
        self.formula_gancho = None  # la línea de letra del gancho, nula si su figura ya estampa lo mismo
        self._camara_ancho = 1.0  # la escala que realmente está en pantalla (la deriva la respira)
        self._camara_centro = 0.0
        self._camara_centro_x = 0.0
        # El encuadre de reposo sobre el que se mide la deriva, y el tiempo ya deslizado.
        self._deriva_base_x = 0.0
        self._deriva_base_y = 0.0
        self._deriva_t = 0.0
        self._camara_cerca = 1.0  # lo más cerca que estuvo la cámara: la cabecera no vuelve hasta el plano
        self._cabecera_fija: Mobject | None = None
        self._cabecera_opacidades: list[tuple[VMobject, float, float]] = []
        self._cabecera_imagenes: list[Mobject] = []
        self._cabecera_visible = True
        super().__init__(**kwargs)

    # --------------------------------------------------------------------------------------
    # Voz y tiempos
    # --------------------------------------------------------------------------------------

    @contextmanager
    def hablar(self, texto: str, seccion: str):
        with self.voiceover(text=texto) as tracker:
            self._registrar(tracker, seccion)
            if self.op.progreso:
                self.op.progreso(len(self.bloques_voz), self._total_bloques, seccion)
            yield tracker

    def _registrar(self, tracker: Any, seccion: str) -> None:
        datos = tracker.data
        servicio = (datos.get("input_data") or {}).get("service")
        marcas = datos.get("word_boundaries") or []
        palabras = [
            {
                "texto": m["text"],
                "inicio": m["audio_offset"] / RESOLUCION,
                "fin": m["audio_offset"] / RESOLUCION + m.get("duration_milliseconds", 0) / 1000,
            }
            for m in marcas
        ]
        self.bloques_voz.append(
            {
                "seccion": seccion,
                "inicio": round(float(tracker.start_t), 3),
                "duracion": round(float(tracker.duration), 3),
                "texto": sin_pausas(" ".join(remove_bookmarks(datos["input_text"]).split())),
                "audio": str(Path(self.speech_service.cache_dir) / datos["final_audio"]),
                "servicio": servicio,
                # "exactas": vienen del sintetizador; "estimadas": reparto proporcional (sin voz)
                "marcas": "exactas"
                if servicio == "edge-tts" and palabras
                else ("estimadas" if palabras else None),
                "palabras": palabras or None,
            }
        )

    def _da_lectura(
        self, tracker: Any, completa_desde: float, sale_a: float | None = None, tex: str | None = None
    ) -> None:
        """Estira el bloque hasta que la fórmula lleve su piso de segundos completa y a la vista.

        El reloj llega hasta el fin del audio, no hasta el último movimiento: los énfasis dibujados
        sobre la fórmula ya escrita y los segundos que la voz todavía tarda en terminarse también
        son lectura. El piso adaptativo permite que las fórmulas simples no frenen el video y las
        complejas tengan su tiempo de asimilación.

        No hay un tope fijo por bloque: si la fórmula necesita más tiempo para leerse, se espera.
        El costo se paga en duración, no en comprensión; ``tpi revisar`` muestra el total de segundos
        que se estirarán antes de renderizar.
        """
        fin = tracker.start_t + tracker.duration
        if sale_a is not None:
            fin = min(fin, sale_a)
        pausa_yaml = float(getattr(self.guion, "pausa_lectura", 0.0) or 0.0)
        piso = max(piso_adaptativo(tex, self.op.piso_lectura), pausa_yaml)
        espera = espera_de_lectura(
            piso, completa_desde=completa_desde, fin_de_bloque=max(fin, self.renderer.time)
        )
        if espera > 1 / config.frame_rate:
            self.silencio_de_lectura += espera
            self.wait(espera)

    def _registrar_sfx(self, tipo: str, tiempo: float | None = None) -> None:
        if not hasattr(self, "eventos_sfx"):
            self.eventos_sfx: list[dict[str, Any]] = []
        t = round(float(self.renderer.time if tiempo is None else tiempo), 3)
        self.eventos_sfx.append({"tiempo": max(0.0, t), "tipo": tipo})

    def _pie_auditoria_2d(self) -> Mobject | None:
        from manim import DOWN, Text, VGroup

        fuente = str(getattr(self.guion, "fuente", "") or "").strip()
        base = str(getattr(self.guion, "linea_base", "") or "").strip()
        partes = ([f"Fuente: {fuente}"] if fuente else []) + ([f"Base: {base}"] if base else [])
        if not partes:
            return None
        es_cuaderno = getattr(self.op, "tema_clave", "") == "cuaderno_del_profe"
        col = "#000000" if es_cuaderno else self.col.tenue
        unido = " · ".join(partes)
        if len(unido) > 55 and len(partes) == 2:
            t1 = Text(partes[0], font="Montserrat", font_size=13, color=col)
            t2 = Text(partes[1], font="Montserrat", font_size=13, color=col)
            mob: Mobject = VGroup(t1, t2).arrange(DOWN, buff=0.05).set_z_index(28)
        else:
            mob = Text(unido, font="Montserrat", font_size=14, color=col).set_z_index(28)
        ancho_max = c.ANCHO_UTIL - 0.3
        if mob.width > ancho_max:
            mob.scale_to_fit_width(ancho_max)
        # Estrictamente sobre y=0.74 (-3.84): al pie de la hoja (-3.45) o en la banda de tarjetas (-3.46)
        y_pie = -3.45 if self.tema.marco == "hoja" else -3.46
        mob.move_to([0.0, y_pie, 0.0])
        return mob

    def hasta(self, tracker: Any, segundos: float) -> None:
        """Espera hasta ``segundos`` contados desde que empezó a hablar el bloque."""
        restante = tracker.start_t + segundos - self.renderer.time
        if restante > 1 / config.frame_rate:
            self.wait(restante)

    def wait(
        self,
        duration: float = 1.0,
        stop_condition: Callable[[], bool] | None = None,
        frozen_frame: bool | None = None,
    ) -> None:
        """La espera no congela el cuadro: con la receta «en_mano» se desliza, y con la quieta respira.

        El deslizamiento dura lo mismo que duraba la pausa, así la cadena de tiempos de la voz queda
        intacta; solo cuesta el redondeo al cuadro siguiente (un frame por pausa). Con la cámara en
        «quieta» no hay cuadro que mover y se espera como siempre. Con ``zoom_continuo`` la pausa se va
        en la lupa sobre el dibujo del paso, que manda sobre la deriva y tampoco agrega silencio.
        """
        # La lupa también consume pausas cortas: con voz real P6 sólo deja tramos
        # menores de 0,6 s. Ese umbral pertenece a la deriva, no al detalle del dibujo.
        if stop_condition is None and frozen_frame is None and duration >= 1 / config.frame_rate:
            lupa = self._lupa_espera(duration)
            if lupa:
                self.play(*lupa, run_time=self.validate_run_time(duration, self.wait, "duration"))
                return
        if stop_condition is None and frozen_frame is None and duration >= PAUSA_MINIMA_DERIVA:
            desliza = self._mover_camara(
                self._camara_escala, self._deriva_base_x, self._deriva_base_y, duration, pausa=True
            )
            if desliza:
                self.play(*desliza, run_time=self.validate_run_time(duration, self.wait, "duration"))
                return
        super().wait(duration, stop_condition, frozen_frame)

    def momento(self, tracker: Any, frase: str) -> float | None:
        """Segundo (dentro del bloque) en que la voz dice ``frase``, dicha en letras o en dígitos."""
        texto = " ".join(remove_bookmarks(tracker.data["input_text"]).split())
        idx = c.busca_en_la_voz(texto, frase)
        if idx < 0:
            return None
        marcas = tracker.data.get("word_boundaries") or []
        if len(marcas) >= 2:
            xs = [m["text_offset"] for m in marcas]
            ys = [m["audio_offset"] / RESOLUCION for m in marcas]
            return float(np.interp(idx, xs, ys))
        return tracker.duration * idx / max(len(texto), 1)

    def _con_pendientes(self, *animaciones: Animation, run_time: float) -> None:
        saliendo = [a for a in self._pendientes if isinstance(a, FadeOut)]
        for a in saliendo:
            a.set_rate_func(lambda t: rate_functions.smooth(min(1.0, t / SALIDA_ADELANTADA)))
        todas = [*self._pendientes, *animaciones]
        self._pendientes = []
        if todas:
            self.play(*todas, run_time=run_time)

    def _restante(self, tracker: Any) -> float:
        return tracker.get_remaining_duration()

    # --------------------------------------------------------------------------------------
    # Cámara
    # --------------------------------------------------------------------------------------

    def _fijar_cabecera(self) -> None:
        """La fila de arriba (marca o "Notas/Fecha"): se disuelve cuando la cámara se acerca."""
        cinta = getattr(self.fondo, "cinta", None)  # en la hoja, "Notas" y "Fecha" viven en el fondo
        cabeza = cinta if cinta is not None and len(cinta) else self.cabecera
        if cinta is not None and len(cinta) and len(self.cabecera):
            cabeza = Group(cinta, self.cabecera)  # el logo de la hoja se disuelve junto con la cinta
        if len(cabeza):
            self._cabecera_fija = cabeza
            # Opacidad de cada pieza: al volver de un golpe hay que devolver la suya (el chip
            # tiene relleno suave y set_opacity(1) lo dejaba como un bloque opaco sin texto).
            self._cabecera_opacidades = [
                (m, m.get_fill_opacity(), m.get_stroke_opacity())
                for m in cabeza.get_family()
                if isinstance(m, VMobject)
            ]
            # El logo es imagen: no tiene relleno ni borde, se apaga con su propia opacidad.
            self._cabecera_imagenes = [m for m in cabeza.get_family() if isinstance(m, ImageMobject)]

    def _disolver_cabecera(self, visible: bool, run_time: float) -> Animation:
        """Muestra u oculta la cabecera respetando la opacidad propia de cada pieza."""
        registros = self._cabecera_opacidades
        imagenes = self._cabecera_imagenes

        def paso(_mob: Mobject, alpha: float) -> None:
            k = alpha if visible else 1.0 - alpha
            for pieza, relleno, borde in registros:
                pieza.set_fill(opacity=relleno * k)
                pieza.set_stroke(opacity=borde * k)
            for imagen in imagenes:
                imagen.set_opacity(k)

        return UpdateFromAlphaFunc(self._cabecera_fija, paso, run_time=run_time)

    def _animaciones_camara(
        self,
        objetivo_y: float,
        escala: float,
        run_time: float = 0.5,
        pico: float | None = None,
        objetivo_x: float = 0.0,
    ) -> list[Animation]:
        """Acerca la cámara al destino que pide la cadena de pasos, sin tocar los subtítulos.

        Con ``pico`` la cámara se pasa un poco del encuadre y vuelve: es el golpe que se nota.
        """
        if self.modo_camara == "quieta":
            return []
        ajuste = ESCALAS.get(self.modo_camara, ESCALAS["suave"])
        s, centro_x, centro_y = encuadre(
            objetivo_y,
            escala,
            self.paisaje,
            self.alto_cuadro,
            self.ancho_cuadro,
            ajuste["minima"],
            objetivo_x,
        )
        return self._mover_camara(s, centro_x, centro_y, run_time, pico)

    def _primer_plano(self, bulto: Mobject, run_time: float = 0.5) -> list[Animation]:
        """Encima del término destacado, tan cerca como el fondo y la lectura aguanten."""
        if self.modo_camara == "quieta":
            return []
        s, centro_x, centro_y = encuadre_primer_plano(
            bulto.get_center()[0],
            bulto.get_center()[1],
            bulto.width,
            bulto.height,
            self.paisaje,
            self.alto_cuadro,
            self.ancho_cuadro,
        )
        return self._mover_camara(s, centro_x, centro_y, run_time)

    def _mover_camara(
        self,
        escala: float,
        centro_x: float,
        centro_y: float,
        run_time: float,
        pico: float | None = None,
        pausa: bool = False,
    ) -> list[Animation]:
        """Lleva el cuadro al destino ya calculado; es el único sitio que mueve la cámara.

        Con la receta «en_mano» el destino se traslada el vaivén de la onda: la toma queda un poco
        corrida y un poco más adentro del encuadre que pidió el golpe, que es lo que hace una cámara
        sostenida en la mano. El reposo (``_deriva_base`` y la escala pedida) no se arrastra de una toma
        a la siguiente: si no, el corrimiento se acumularía hasta chocar con el borde del fondo.

        En la receta quieta, ``pausa`` agrega el respiradero sin paneo: esperar no tiene por qué verse
        como una foto trabada.
        """
        self._deriva_base_x, self._deriva_base_y = centro_x, centro_y
        ancho = escala
        en_mano = self.receta.deriva == "en_mano" and self.modo_camara != "quieta"
        if en_mano or (pausa and self.modo_camara != "quieta"):
            self._deriva_t += run_time
            if en_mano:
                ancho, centro_x, centro_y = encuadre_con_deriva(
                    centro_x,
                    centro_y,
                    escala,
                    self._deriva_t,
                    self.paisaje,
                    self.alto_cuadro,
                    self.ancho_cuadro,
                )
            else:
                ancho = escala * (1.0 - deriva_desplazamiento(self._deriva_t)[2])
        if (
            abs(ancho - self._camara_ancho) < 0.004
            and abs(centro_y - self._camara_centro) < 0.05
            and abs(centro_x - self._camara_centro_x) < 0.05
        ):
            return []
        camino = self._camara_escala - escala
        cercano = min(escala, pico) if pico is not None else escala
        ritmo: Callable[[float], float] = rate_functions.smooth
        if pico is not None and camino > 0.01 and pico < escala:
            sobrepaso = (self._camara_escala - pico) / camino
            # El pico también arrastra el encuadre hacia el objetivo: no puede irse de lo dibujado.
            salto = abs(centro_y - self._camara_centro)
            if salto > 1e-6:
                colchon = max(0.0, self.paisaje.medio_alto - self.alto_cuadro * cercano / 2 - abs(centro_y))
                sobrepaso = min(sobrepaso, 1.0 + colchon / salto)
            sobrepaso = min(sobrepaso, SOBREPASO_MAX)
            if sobrepaso > 1.02:
                ritmo = ritmo_de_golpe(sobrepaso)
        animaciones: list[Animation] = [
            self.camera.frame.animate(run_time=run_time, rate_func=ritmo)
            .set(width=config.frame_width * ancho)
            .move_to([centro_x, centro_y, 0])
        ]
        # Al acercarse, el papel tapa la cabecera y quedaría cortada por el borde: se disuelve.
        # No vuelve hasta que la cámara regresa al plano, aunque el golpe haya sido un instante.
        self._camara_cerca = 1.0 if escala >= 0.995 else min(self._camara_cerca, cercano)
        visible = self._camara_cerca >= 0.95
        if self._cabecera_fija is not None and visible != self._cabecera_visible:
            self._cabecera_visible = visible
            animaciones.append(self._disolver_cabecera(visible, run_time))
        self._camara_escala = escala  # el encuadre pedido, no el que terminó en pantalla
        self._camara_ancho, self._camara_centro, self._camara_centro_x = ancho, centro_y, centro_x
        return animaciones

    def _acercar_al_paso(self, eq: Mobject) -> list[Animation]:
        # L40: la escena permanece estable; los movimientos viven sutilmente en los componentes (solo "fuerte" acerca la escena)
        if self.modo_camara in ("quieta", "suave"):
            return []
        con_dibujo = self.guion.gancho.visual is not None or any(p.visual is not None for p in self.guion.pasos)
        if con_dibujo:
            escala = max(0.95, self._camara_escala * 0.99)
            centro_y = float(np.clip(eq.get_center()[1] * 0.25, -0.2, 0.8))
            return self._animaciones_camara(centro_y, escala, run_time=0.45)
        escala = max(0.86, escala_del_paso(self._camara_escala, self.modo_camara))
        pico = max(0.86, pico_del_golpe(self.paisaje, self.ancho_cuadro, self.modo_camara))
        return self._animaciones_camara(eq.get_center()[1] + 0.3, escala, run_time=0.45, pico=pico)

    def _toma_de_casillero(self, bulto: Mobject, aire: float = 0.25) -> list[Animation]:
        """Inclina el cuadro hacia la mitad que está hablando solo en modo fuerte; en quieta/suave la escena queda fija."""
        if self.modo_camara in ("quieta", "suave"):
            return []
        s, centro_x, centro_y = encuadre_de_casillero(
            bulto.width,
            bulto.height,
            bulto.get_center()[1] + aire,
            self.paisaje,
            self.alto_cuadro,
            self.ancho_cuadro,
        )
        return self._mover_camara(s, centro_x, centro_y, 0.5)

    def _primer_plano_de(self, marcos: Mobject, tiempo_sostener: float = 0.55) -> None:
        """Entra al término recuadrado solo en modo fuerte; en quieta/suave resalta suavemente el componente."""
        if self.modo_camara in ("quieta", "suave"):
            self.play(
                Indicate(marcos, color=self.col.acento, scale_factor=1.06, rate_func=rate_functions.there_and_back),
                run_time=0.5,
            )
            return
        # Se anota el encuadre de reposo, no la posición del cuadro: con la cámara en mano la posición
        # real está corrida por el vaivén y devolver a ella sumaría deriva sobre deriva.
        antes = (self._camara_escala, self._deriva_base_x, self._deriva_base_y)
        entra = self._primer_plano(marcos, run_time=0.38)
        if not entra:
            return
        self.play(*entra, run_time=0.38)
        self.wait(tiempo_sostener)
        self.play(*self._mover_camara(*antes, run_time=0.38), run_time=0.38)

    def _destello(self, caja: Mobject) -> list[Animation]:
        """La confirmación: un aro del recuadro que se expande y se apaga, y rayos cortos alrededor."""
        aro = caja.copy().set_fill(opacity=0).set_stroke(self.col.acento, 6, 1.0).set_z_index(2)
        return [
            aro.animate(rate_func=rate_functions.ease_out_cubic).scale(1.16).set_stroke(opacity=0.0),
            Flash(
                caja.get_center(),
                color=self.col.acento,
                flash_radius=max(caja.width, caja.height) / 2 + 0.25,
                line_length=0.32,
                num_lines=16,
                line_stroke_width=5,
            ),
        ]

    def _halos_del_paso(self, paso: Any, eq: Mobject, fuente: Mobject | None) -> VGroup | None:
        """El resplandor del paso: los términos que el guion sigue (``halo``) y los que llegan nuevos.

        Va detrás de la fórmula y sale con el paso siguiente, como los recuadros de ``destacar``.
        """
        partes: list[Mobject] = []
        for buscado in paso.halo:
            partes += [m for m in c.partes_por_tex(eq, buscado) if m not in partes]
        if paso.resaltar_cambio and fuente is not None:
            partes += [m for m in c.terminos_nuevos(fuente, eq) if m not in partes]
        if not partes:
            return None
        return VGroup(*[c.halo_de(m, self.col.acento) for m in partes])

    def _tomar_aire(self) -> list[Animation]:
        """Vuelve al encuadre base antes del próximo golpe: sin ese retroceso, no hay golpe."""
        return self._animaciones_camara(0.0, escala_base(self.modo_camara), run_time=0.45)

    def _volver_al_plano(self) -> list[Animation]:
        return self._animaciones_camara(0.0, 1.0, run_time=0.45)

    def _indicar_partes_del_dibujo(
        self,
        dibujo: d.Dibujo | None,
        tr: Any,
        texto_voz: str,
        ya_indicadas: set[str] | None = None,
        eq: Mobject | None = None,
        paso: Any = None,
    ) -> set[str]:
        """Resalta sincronizadamente las partes del dibujo y el giro dinámico de desigualdades cuando la voz las menciona.

        Universal para cualquier dibujo con ``dibujo.partes`` (triángulos, polígonos,
        circuitos, gráficos, sólidos 3D...). Si la cámara no está quieta, acompaña con
        un encuadre sutil hacia la pieza activa. Además, ejecuta el movimiento de giro 3D
        cuando un paso invierte el signo de una desigualdad.
        """
        tiene_dibujo = dibujo is not None and bool(getattr(dibujo, "partes", None))
        tiene_eq_giro = eq is not None and paso is not None
        if not tiene_dibujo and not tiene_eq_giro:
            return ya_indicadas or set()

        indicadas = set(ya_indicadas or ())
        candidatos: list[tuple[float, str, Mobject]] = []
        mobs_usados: set[int] = set()

        if tiene_dibujo:
            claves = sorted(dibujo.partes.keys(), key=lambda k: (-len(k), k))
            for clave in claves:
                mob = dibujo.partes[clave]
                if id(mob) in mobs_usados:
                    continue
                t = self.momento(tr, clave)
                if t is not None and 0.0 <= t <= tr.duration:
                    candidatos.append((t, clave, mob))
                    mobs_usados.add(id(mob))

        if tiene_eq_giro:
            texto_eval = ((getattr(paso, "voz", None) or "") + " " + (getattr(paso, "nota", None) or "")).lower()
            es_giro = any(k in texto_eval for k in ("invierte", "voltea", "inversión", "inversion", "trampa", "signo"))
            if es_giro:
                signo_piezas = []
                for sym in (r"\leq", r"\geq", r"\le", r"\ge", "<", ">"):
                    found = c.partes_por_tex(eq, sym)
                    if found:
                        signo_piezas = found
                        break
                if signo_piezas:
                    t_giro = (
                        self.momento(tr, "invierte")
                        or self.momento(tr, "voltea")
                        or self.momento(tr, "signo")
                        or self.momento(tr, "desigualdad")
                        or self.momento(tr, "trampa")
                    )
                    if t_giro is None:
                        t_giro = tr.duration * 0.45
                    if 0.0 <= t_giro <= tr.duration:
                        candidatos.append((t_giro, "__giro_signo__", VGroup(*signo_piezas)))

        if not candidatos:
            return indicadas

        candidatos.sort(key=lambda item: item[0])

        eventos_filtrados: list[tuple[float, str, Mobject]] = []
        ultimo_t = -1.0
        for t, clave, mob in candidatos:
            if t >= ultimo_t + 0.40:
                eventos_filtrados.append((t, clave, mob))
                ultimo_t = t

        for t, clave, mob in eventos_filtrados:
            momento_actual = self.renderer.time - tr.start_t
            if t < momento_actual - 0.1:
                continue

            self.hasta(tr, t)
            indicadas.add(clave)

            if clave == "__giro_signo__":
                duracion_giro = min(0.60, max(0.40, tr.duration - t))
                self.play(
                    Rotate(mob, angle=2 * PI, axis=UP),
                    mob.animate.set_color(self.col.acento).scale(1.4),
                    run_time=duracion_giro,
                )
                self.play(
                    Flash(mob.get_center(), color=self.col.acento, line_length=0.25, num_lines=10, flash_radius=0.35),
                    mob.animate.set_color(self.col.formulas).scale(1.0 / 1.4),
                    run_time=0.35,
                )
                continue

            # Si mob tiene un parche/caja de fondo como primer elemento, resaltamos el rótulo/contenido
            # para no teñir de azul el parche de fondo.
            target = mob
            if isinstance(mob, (VGroup, Group)) and len(mob) >= 2:
                if isinstance(mob[0], (Rectangle, RoundedRectangle)):
                    target = mob[1]

            if clave in CLAVES_DE_ZOOM and dibujo is not None:
                duracion_zoom = min(1.1, max(0.65, tr.duration - t))
                factor = min(1.38, max(1.0, (c.ANCHO_UTIL + 0.1) / max(float(dibujo.mobs.width), 1e-6)))
                anims_hueco: list[Animation] = [
                    Indicate(
                        target,
                        color=self.col.acento,
                        scale_factor=1.35,
                        rate_func=rate_functions.there_and_back,
                        run_time=duracion_zoom,
                    ),
                    Circumscribe(
                        target,
                        color=self.col.acento,
                        shape=Circle,
                        buff=0.08,
                        run_time=duracion_zoom,
                    ),
                ]
                if factor > 1.04:
                    anims_hueco.append(
                        dibujo.mobs.animate.scale(factor, about_point=target.get_center())
                    )
                self.play(*anims_hueco, run_time=duracion_zoom)
                continue

            duracion_resalte = min(0.55, max(0.32, tr.duration - t))
            # L40: resalte sutil y suave exclusivamente sobre el componente, sin mover la cámara de la escena
            animaciones: list[Animation] = [
                Indicate(
                    target,
                    color=self.col.acento,
                    scale_factor=1.08,
                    rate_func=rate_functions.there_and_back,
                    run_time=duracion_resalte,
                )
            ]

            self.play(*animaciones, run_time=duracion_resalte)

        return indicadas

    # --------------------------------------------------------------------------------------
    # Ayudas de estilo
    # --------------------------------------------------------------------------------------

    def _emoji(self, valor: str | None, alto: float, forzar: bool = False) -> Mobject | None:
        if not valor:
            return None
        if not forzar and (not self.tema.emojis or getattr(self.guion, "modo_tecnico", False)):
            return None
        return c.imagen_emoji(valor, alto)

    @staticmethod
    def _rebote(img: Mobject, run_time: float = 0.55) -> Animation:
        """Aparece con un salto (se pasa un poco de tamaño y vuelve)."""
        return FadeIn(img, scale=0.3, rate_func=rate_functions.ease_out_back, run_time=run_time)

    def _aparecer_titulo(self, mob: Mobject, **kw: Any) -> Animation:
        """Escritura con plumón (tema) o la aparición suave original."""
        return Write(mob) if self.plumon else FadeIn(mob, **kw)

    @staticmethod
    def _pegar_en_esquina(sticker: Mobject, caja: Mobject, giro: float) -> None:
        """Pega el sticker en la esquina superior derecha de ``caja``, montado sobre el borde pero
        sin tapar lo que hay adentro (el contenido tiene ~0,35 de margen), y sin salirse de la hoja."""
        sticker.rotate(giro).move_to(caja.get_corner(UR) + RIGHT * 0.15 + UP * 0.22)
        # Montado en la esquina, no colgando afuera: cuando la cámara se acerca al recuadro, lo que
        # sobresale de él es lo primero que corta el borde del cuadro.
        tope = min(c.ANCHO_UTIL / 2 + 0.35, caja.get_right()[0] + 0.1)
        exceso = sticker.get_right()[0] - tope
        if exceso > 0:
            sticker.shift(LEFT * exceso)

    # --------------------------------------------------------------------------------------
    # Construcción
    # --------------------------------------------------------------------------------------

    def construct(self) -> None:
        c.usar_estilo(self.tema)
        servicio = crear_servicio(
            self.op.proveedor,
            self.op.voz,
            self.op.velocidad,
            self.op.tono,
            molde=getattr(self.guion, "molde", None),
            red=getattr(self.guion, "red", None),
        )
        self.set_speech_service(servicio, create_subcaption=False)
        # Toda la voz del video en un solo pedido (si la voz lo permite): una frase que se traba ya no
        # traba el video. Si no se puede, cada bloque la pide como siempre.
        if self.op.solo_gancho:
            voces = [self.guion.gancho.voz_final]
        else:
            voces = [v for _, v in self.guion.textos_de_voz(self.marca.cierre.voz)]
        precargar_voz(servicio, voces)
        self.fondo = c.fondo_tema(self.tema)
        if not config.transparent:
            self.add(self.fondo)

        self.eventos_sfx = []
        if getattr(self.guion, "motor", "manim") == "blender":
            self._construir_zonas_3d()
            return

        if self.op.solo_gancho:
            self._gancho()
            # El clip es más corto que el video entero: se rellena hasta 4 s para que la vista previa
            # alcance a leerse. El bloque ya dura lo que la voz (también la de silencio, estimada).
            self.wait(max(0.2, 4.0 - self.renderer.time))
            self._guardar_linea_de_tiempo()
            return

        self.tabs_gram, self.panel_gram = None, None
        self.cerrados_gram = []
        self._gancho()
        self._iniciar_gramatica()
        if self.tabs_gram is not None:
            # Limpiar el gancho 0-3 s: las tabs nacen recién al pasar al enunciado/desarrollo.
            self.remove(self.tabs_gram)
            self._pendientes.append(FadeIn(self.tabs_gram))
        pie_aud = self._pie_auditoria_2d()
        if pie_aud is not None:
            self._fijar_gramatica(pie_aud)
            self.remove(pie_aud)
            self._pendientes.append(FadeIn(pie_aud))
        self._enunciado()
        if self.guion.datos:
            self._datos()
        self._pasos()
        self._resultado()
        if self.guion.verificacion:
            self.wait(0.35)
            self._verificacion()
        if self.guion.resumen:
            self.wait(0.35)
            self._resumen()
        if self.guion.reto:
            self.wait(0.35)
            self._reto()
        self._cierre()
        self._guardar_linea_de_tiempo()

    def _fijar_gramatica(self, objeto: Mobject) -> None:
        frame = self.camera.frame
        ancho, centro = frame.width, frame.get_center().copy()

        def seguir_cuadro(mob: Mobject) -> None:
            nonlocal ancho, centro
            nuevo_ancho, nuevo_centro = frame.width, frame.get_center().copy()
            mob.scale(nuevo_ancho / ancho, about_point=centro).shift(nuevo_centro - centro)
            ancho, centro = nuevo_ancho, nuevo_centro

        objeto.set_z_index(30).add_updater(seguir_cuadro)
        self.add(objeto)

    def _colocar_panel_gramatica(self, panel: VGroup) -> VGroup:
        banda = self.tema.layout.banda_panel or BANDA_PANEL_POR_DEFECTO
        if panel.height > banda:
            panel.scale_to_fit_height(banda)
        if panel.width > ANCHO_FIJOS:
            panel.scale_to_fit_width(ANCHO_FIJOS)
        # La cabecera no cambia de altura al acumular fórmulas. A su derecha
        # caben los números de paso; la tinta es la del tema, no blanco fijo.
        panel[1][2].set_color(self.col.texto)
        panel.move_to([CENTRO_X_FIJOS, PISO_PANEL + banda - panel.height / 2, 0])
        return panel.scale(self.camera.frame.width / self.ancho_cuadro, about_point=np.zeros(3)).shift(
            self.camera.frame.get_center()
        ).set_z_index(30)

    def _iniciar_gramatica(self) -> None:
        self.tabs_gram, self.panel_gram = gramatica_de(self.tema, len(self.guion.pasos))
        self.cerrados_gram: list[str] = []
        if self.tabs_gram is not None:
            if self.tabs_gram.height > 0.36:
                self.tabs_gram.scale_to_fit_height(0.36)
            if self.tabs_gram.width > 3.0:
                self.tabs_gram.scale_to_fit_width(3.0)
            techo = PISO_PANEL + banda_de_fijos(self.tema) - 0.15
            self.tabs_gram.move_to([CENTRO_X_FIJOS, techo - self.tabs_gram.height / 2, 0])
            self._fijar_gramatica(self.tabs_gram)
            self.tabs_gram.set_z_index(31)
        if self.panel_gram is not None:
            self._colocar_panel_gramatica(self.panel_gram)
            self._fijar_gramatica(self.panel_gram)

    def _cerrar_paso_gramatica(self, i: int, paso: Any) -> None:
        animaciones: list[Animation] = []
        nuevo: VGroup | None = None
        if self.tema.gramatica.panel:
            if paso.tex:
                self.cerrados_gram.append(
                    paso.tex if not paso.error else rf"\times\ {paso.tex}"
                )
            nuevo = c.panel_persistente(
                len(self.guion.pasos), self.cerrados_gram, self.tema.gramatica.paleta(self.col),
                min(c.ancho_util_de(self.tema), ANCHO_FIJOS), self.col.panel, self.col.borde, completados=i,
                alto_max=self.tema.layout.banda_panel or BANDA_PANEL_POR_DEFECTO,
            )
            if nuevo is not None:
                self._colocar_panel_gramatica(nuevo)
                if self.panel_gram is None:
                    # Primera fórmula cerrada: el panel nace ahora, no en el gancho vacío.
                    self.panel_gram = nuevo
                    self._fijar_gramatica(nuevo)
                    animaciones.append(FadeIn(nuevo))
                else:
                    animaciones.append(Transform(self.panel_gram, nuevo))
        if self.tabs_gram is not None and self.tema.gramatica.micro:
            self._registrar_sfx("tab_click" if getattr(self.op, "tema_clave", "") == "consola_pasos" else "cambio_paso")
            animacion = c.micro_movimiento("tick", self.tabs_gram[i - 1])
            marca = animacion.mobject.set_z_index(31)
            self.tabs_gram[i - 1].add(marca)
            animaciones.append(animacion)
        if animaciones:
            self.play(*animaciones, run_time=0.3)
        if nuevo is not None and nuevo is not self.panel_gram:
            # Transform conserva los tipos de origen: el panel vacío deja puntos en vez de MathTex.
            self.panel_gram.remove(*list(self.panel_gram))
            self.panel_gram.add(*nuevo)
        formulas = self.panel_gram[1][2] if self.panel_gram is not None else None
        escribe = self.tema.gramatica.micro and paso.tex and not paso.error
        if formulas is not None and len(formulas) and escribe:
            self.play(c.micro_movimiento("cursor", formulas[-1]), run_time=0.2)

    def _construir_zonas_3d(self) -> None:
        """Layout híbrido universal de 4 bandas (zonas_3d.py) para guiones con ``motor: blender``.

        Funciona en cualquiera de los 7 temas oficiales (oscuros o claros), dejando libre la banda
        central (22 % – 56 %) para Blender, adaptando tarjetas con opacidad 0.85 y mostrando
        ``fuente:`` y ``linea_base:`` encima de los subtítulos en ``y = 0.74``.
        """
        from manim import BOLD, RoundedRectangle, Text

        from .temas import ROTULO_POR_MOLDE
        from .zonas_3d import (
            ANCHO_TARJETA_3D,
            CENTRO_FORMULAS,
            callout_3d,
            paleta_3d_de_tema,
            pie_auditoria_3d,
            tarjeta_oscura_borde,
            tarjeta_titulo_superior,
        )

        pal = paleta_3d_de_tema(self.tema)
        pausa_min = float(getattr(self.guion, "pausa_lectura", 1.5) or 1.5)
        molde_g = str(getattr(self.guion, "molde", "") or "").strip()
        rotulo_3d = str(
            getattr(self.guion, "rotulo", "")
            or ROTULO_POR_MOLDE.get(molde_g, "")
            or getattr(self.tema, "rotulo", "")
            or self.guion.etiqueta_materia
        ).strip()

        def _card_3d(
            tex_str: str | None,
            texto_str: str | None,
            borde: str = "acento",
            y_pos: float = CENTRO_FORMULAS,
            metricas: list[str] | None = None,
            alerta: str | None = None,
        ):
            piezas: list[Mobject] = []
            if texto_str:
                t_mob = Text(
                    texto_str,
                    font="Montserrat",
                    weight=BOLD,
                    font_size=24,
                    color=pal.tinta,
                    line_spacing=1.05,
                )
                if t_mob.width > ANCHO_TARJETA_3D - 0.8:
                    t_mob.scale_to_fit_width(ANCHO_TARJETA_3D - 0.8)
                piezas.append(t_mob)
            if tex_str:
                eq_mob = c.ecuacion(tex_str, 32, pal.tinta)
                if eq_mob.width > ANCHO_TARJETA_3D - 0.8:
                    eq_mob.scale_to_fit_width(ANCHO_TARJETA_3D - 0.8)
                piezas.append(eq_mob)
            if metricas:
                badges = []
                for met in metricas[:4]:
                    tm = Text(str(met), font="Montserrat", weight=BOLD, font_size=18, color=pal.tinta)
                    bm = RoundedRectangle(
                        width=tm.width + 0.30, height=0.38, corner_radius=0.09,
                        stroke_color=pal.acento, stroke_width=1.6, fill_color=pal.relleno_tarjeta, fill_opacity=0.90,
                    )
                    tm.move_to(bm.get_center())
                    badges.append(Group(bm, tm))
                fila_m = Group(*badges).arrange(RIGHT, buff=0.12)
                if fila_m.width > ANCHO_TARJETA_3D - 0.8:
                    fila_m.scale_to_fit_width(ANCHO_TARJETA_3D - 0.8)
                piezas.append(fila_m)
            if alerta:
                ta = Text(str(alerta), font="Montserrat", weight=BOLD, font_size=19, color="#FFFFFF" if not pal.es_claro else "#000000")
                if ta.width > ANCHO_TARJETA_3D - 1.0:
                    ta.scale_to_fit_width(ANCHO_TARJETA_3D - 1.0)
                ba = RoundedRectangle(
                    width=min(ANCHO_TARJETA_3D - 0.6, ta.width + 0.40), height=ta.height + 0.18, corner_radius=0.10,
                    stroke_color="#EF4444", stroke_width=2.0, fill_color="#EF4444", fill_opacity=0.20,
                )
                ta.move_to(ba.get_center())
                piezas.append(Group(ba, ta))
            if not piezas:
                return None
            interior = piezas[0] if len(piezas) == 1 else Group(*piezas).arrange(DOWN, buff=0.12)
            card = tarjeta_oscura_borde(
                interior,
                color_borde=borde,
                tema=self.tema,
                ancho_fijo=ANCHO_TARJETA_3D - 0.2,
                pad_x=0.30,
                pad_y=0.15,
                radio=0.20,
                grosor=2.4,
            )
            card.move_to([0.0, y_pos, 0.0])
            return card

        def _callouts_de(bloque: Any) -> Group | None:
            items = list(getattr(bloque, "callouts", []) or [])
            if not items:
                return None
            mobs = []
            for it in items[:3]:
                ox, oy = (it.get("origen") or [0.0, 0.5])[:2]
                dx, dy = (it.get("destino") or [0.0, 2.0])[:2]
                mobs.append(
                    callout_3d(
                        str(it.get("texto", "")),
                        (float(ox), float(oy), 0.0),
                        (float(dx), float(dy), 0.0),
                        color=str(it.get("color", "cian")),
                        tema=self.tema,
                    )
                )
            return Group(*mobs)

        g = self.guion.gancho
        header = tarjeta_titulo_superior(
            titulo=self.guion.titulo,
            subtitulo=g.texto,
            etiqueta=self.marca.nombre.upper(),
            tema=self.tema,
            rotulo=rotulo_3d,
        )
        pie_aud = pie_auditoria_3d(self.guion.fuente, self.guion.linea_base, tema=self.tema)
        pill_sup = None
        e = self.guion.enunciado
        if getattr(e, "tex", None):
            eq_top = c.ecuacion(e.tex, 34, pal.tinta)
            if eq_top.width > 6.6:
                eq_top.scale_to_fit_width(6.6)
            pill_sup = tarjeta_oscura_borde(
                eq_top, color_borde="acento", tema=self.tema, pad_x=0.32, pad_y=0.15, radio=0.18, grosor=2.0
            )
            pill_sup.move_to([0.0, 4.35, 0.0])

        card_activa = _card_3d(
            getattr(g, "tex", None), None, borde="acento",
            metricas=getattr(g, "metricas", None), alerta=getattr(g, "alerta", None),
        )
        callouts_activos = _callouts_de(g)
        with self.hablar(g.voz_final, "gancho") as tr:
            anims: list[Animation] = [FadeIn(header, shift=DOWN * 0.2)]
            if card_activa is not None:
                anims.append(FadeIn(card_activa, shift=UP * 0.18))
            if callouts_activos is not None:
                anims.append(FadeIn(callouts_activos))
            self.play(*anims, run_time=0.55)
            self.wait(max(0.05, self._restante(tr)))

        if self.op.solo_gancho:
            self.wait(max(0.2, 4.0 - self.renderer.time))
            self._guardar_linea_de_tiempo()
            return

        # Enunciado + pie de auditoría si existe
        nueva = _card_3d(
            None if pill_sup is not None else getattr(e, "tex", None), e.texto, borde="acento",
            metricas=getattr(e, "metricas", None), alerta=getattr(e, "alerta", None),
        )
        nuevos_callouts = _callouts_de(e)
        with self.hablar(e.voz_final, "enunciado") as tr:
            anims = []
            if pill_sup is not None:
                anims.append(FadeIn(pill_sup, shift=DOWN * 0.12))
            if pie_aud is not None:
                anims.append(FadeIn(pie_aud))
            if card_activa is not None:
                anims.append(FadeOut(card_activa))
            if callouts_activos is not None:
                anims.append(FadeOut(callouts_activos))
            if nueva is not None:
                anims.append(FadeIn(nueva, shift=UP * 0.18))
            if nuevos_callouts is not None:
                anims.append(FadeIn(nuevos_callouts))
            card_activa = nueva
            callouts_activos = nuevos_callouts
            if anims:
                self.play(*anims, run_time=0.5)
            self.wait(max(pausa_min if getattr(e, "tex", None) else 0.05, self._restante(tr)))

        # Pasos
        colores_paso = ("verde", "amarillo", "acento")
        for idx, paso in enumerate(self.guion.pasos, 1):
            borde_p = "#EF4444" if paso.error else colores_paso[(idx - 1) % len(colores_paso)]
            nueva = _card_3d(
                paso.tex, paso.nota, borde=borde_p,
                metricas=getattr(paso, "metricas", None), alerta=getattr(paso, "alerta", None),
            )
            nuevos_callouts = _callouts_de(paso)
            self._registrar_sfx("alerta_error" if paso.error else "cambio_paso")
            with self.hablar(paso.voz, f"paso {idx}") as tr:
                anims = []
                if pill_sup is not None and idx == 1:
                    anims.append(FadeOut(pill_sup))
                    pill_sup = None
                if card_activa is not None:
                    anims.append(FadeOut(card_activa))
                if callouts_activos is not None:
                    anims.append(FadeOut(callouts_activos))
                if nueva is not None:
                    anims.append(FadeIn(nueva, shift=UP * 0.18))
                if nuevos_callouts is not None:
                    anims.append(FadeIn(nuevos_callouts))
                card_activa = nueva
                callouts_activos = nuevos_callouts
                if anims:
                    self.play(*anims, run_time=0.45)
                if paso.error and nueva is not None:
                    tacha = c.tachado(nueva[1], "#EF4444")
                    self.play(Create(tacha), run_time=0.28)
                    nueva.add(tacha)
                self.wait(max(pausa_min, self._restante(tr)))

        # Resultado
        res = self.guion.resultado
        nueva = _card_3d(
            res.tex, getattr(res, "texto", None), borde="amarillo",
            metricas=getattr(res, "metricas", None), alerta=getattr(res, "alerta", None),
        )
        nuevos_callouts = _callouts_de(res)
        if callouts_activos is not None:
            self._pendientes.append(FadeOut(callouts_activos))
            callouts_activos = nuevos_callouts
        self._registrar_sfx("revelacion_resultado")
        with self.hablar(res.voz, "resultado") as tr:
            anims = []
            if card_activa is not None:
                anims.append(FadeOut(card_activa))
            if nueva is not None:
                anims.append(FadeIn(nueva, scale=0.96))
            card_activa = nueva
            if anims:
                self.play(*anims, run_time=0.5)
            retencion_extra = 2.0 if getattr(self.op, "tema_clave", "") == "consola_pasos" else pausa_min
            self.wait(max(retencion_extra, self._restante(tr)))

        # Bloques opcionales finales (verificación, reto y cierre)
        if self.guion.verificacion:
            v = self.guion.verificacion
            nueva = _card_3d(getattr(v, "tex", None), v.texto, borde="verde")
            with self.hablar(v.voz_final, "verificacion") as tr:
                anims = ([FadeOut(card_activa)] if card_activa is not None else []) + (
                    [FadeIn(nueva, shift=UP * 0.15)] if nueva is not None else []
                )
                card_activa = nueva
                if anims:
                    self.play(*anims, run_time=0.45)
                retencion_verif = 2.0 if getattr(self.op, "tema_clave", "") == "pizarra_acrilica" else 0.05
                self.wait(max(retencion_verif, self._restante(tr)))

        if self.guion.reto:
            rt = self.guion.reto
            nueva = _card_3d(None, rt.texto, borde="acento")
            with self.hablar(rt.voz_final, "reto") as tr:
                anims = ([FadeOut(card_activa)] if card_activa is not None else []) + (
                    [FadeIn(nueva, shift=UP * 0.15)] if nueva is not None else []
                )
                card_activa = nueva
                if anims:
                    self.play(*anims, run_time=0.45)
                self.wait(max(0.05, self._restante(tr)))
            if self.guion.cuenta_atras or getattr(self.op, "tema_clave", "") == "consola_reto":
                self._registrar_sfx("cuenta_atras")
                self._barra_de_cuenta()

        voz_cierre = (self.guion.cierre.voz if self.guion.cierre and self.guion.cierre.voz else self.marca.cierre.voz)
        txt_cierre = (self.guion.cierre.texto if self.guion.cierre and self.guion.cierre.texto else self.marca.usuario)
        if voz_cierre:
            nueva = _card_3d(None, txt_cierre, borde="amarillo")
            with self.hablar(voz_cierre, "cierre") as tr:
                anims = ([FadeOut(card_activa)] if card_activa is not None else []) + (
                    [FadeIn(nueva, shift=UP * 0.15)] if nueva is not None else []
                )
                card_activa = nueva
                if anims:
                    self.play(*anims, run_time=0.4)
                self.wait(max(0.05, self._restante(tr)))

        self._guardar_linea_de_tiempo()

    def _cabecera(self) -> Group:
        if self.tema.marco == "hoja":
            if not hasattr(self.tema, "hoja"):
                # Stub mínimo de pruebas unitarias sin hoja completa.
                logo = self._emoji(self.marca.cierre.emoji, 0.7, forzar=True)
                return VGroup() if logo is None else Group(logo.move_to([0, c.Y_CABECERA, 0]))
            from manim import Text

            from .temas import ACENTO_OSCURO, COLOR_PILAR, ROTULO_POR_MOLDE, TEMA_POR_MOLDE, familia_de_nombre

            h = self.tema.hoja
            es_cuaderno = getattr(getattr(self, "op", None), "tema_clave", "") == "cuaderno_del_profe"
            molde_g = str(getattr(self.guion, "molde", "") or "").strip()
            rotulo = str(
                getattr(self.guion, "rotulo", "")
                or ROTULO_POR_MOLDE.get(molde_g, "")
                or getattr(self.tema, "rotulo", "")
                or ""
            ).strip()
            estilo_portada = getattr(getattr(self.guion, "portada", None), "estilo", None)
            fam = (
                familia_de_nombre(estilo_portada)
                or familia_de_nombre(TEMA_POR_MOLDE.get(molde_g))
                or familia_de_nombre(getattr(getattr(self, "op", None), "tema_clave", None))
            )
            fondo_oscuro = c._luminancia(self.col.fondo) < 0.25
            if es_cuaderno:
                color_chip = COLOR_PILAR.get(fam or "azul", self.col.acento)
            else:
                color_chip = ACENTO_OSCURO.get(fam or "", "#60A5FA") if fondo_oscuro else self.color_materia
            color_nombre = c._legible_sobre(self.col.fondo, h.color, self.col.titulos)

            logo = self._emoji(self.marca.cierre.emoji, 0.38, forzar=True)
            icono = logo if logo is not None else c.engranaje(0.17, color_chip, self.col.fondo)
            piezas_cab: list[Mobject] = []
            if h.etiqueta.strip():
                # Temas archivados con etiqueta propia a la izquierda: el icono queda al centro.
                piezas_cab.append(icono.move_to([0, c.Y_CABECERA, 0]))
            else:
                nombre_h = Text(self.marca.nombre.upper(), font="Montserrat", weight=ULTRABOLD, font_size=19, color=color_nombre)
                if es_cuaderno:
                    nombre_h.set_stroke("#000000", width=1.8, background=True)
                izquierda = Group(icono, nombre_h).arrange(RIGHT, buff=0.16)
                izquierda.move_to([0, c.Y_CABECERA, 0]).to_edge(LEFT, buff=0.6)
                piezas_cab.append(izquierda)

            if not h.fecha.strip():
                if es_cuaderno:
                    # Elemento grueso en cuaderno_del_profe: color exacto del pilar con contorno negro #000000
                    etiq_chip = Text(rotulo or self.guion.etiqueta_materia, font="Montserrat", weight=ULTRABOLD, font_size=19, color="#FFFFFF")
                    etiq_chip.set_stroke("#000000", width=1.6, background=True)
                    caja_chip = RoundedRectangle(corner_radius=0.18, width=etiq_chip.width + 0.44, height=etiq_chip.height + 0.28)
                    caja_chip.set_fill(color_chip, 0.96).set_stroke("#000000", 3.0, 1.0).set_z_index(c.CAPA_CAJA)
                else:
                    etiq_chip = Text(rotulo or self.guion.etiqueta_materia, font="Montserrat", weight=ULTRABOLD, font_size=19, color=color_chip)
                    caja_chip = RoundedRectangle(corner_radius=0.18, width=etiq_chip.width + 0.42, height=etiq_chip.height + 0.26)
                    caja_chip.set_fill(color_chip, 0.16).set_stroke(color_chip, 2, 0.92).set_z_index(c.CAPA_CAJA)
                etiq_chip.move_to(caja_chip).set_z_index(c.CAPA_TEXTO)
                chip_der = VGroup(caja_chip, etiq_chip).move_to([0, c.Y_CABECERA, 0]).to_edge(RIGHT, buff=0.6)
                piezas_cab.append(chip_der)
            return Group(*piezas_cab)
        # El logo subido en Ajustes manda también arriba; el engranaje dibujado queda de respaldo.
        logo = self._emoji(self.marca.cierre.emoji, 0.36, forzar=True)
        icono = logo if logo is not None else c.engranaje(0.17, self.col.acento, self.col.fondo)
        nombre = c.texto(self.marca.nombre.upper(), 19, ULTRABOLD, self.col.titulos)
        # Group, no VGroup: el logo es una imagen y un VGroup solo admite trazos.
        izquierda = Group(icono, nombre).arrange(RIGHT, buff=0.16)
        izquierda.move_to([0, c.Y_CABECERA, 0]).to_edge(LEFT, buff=0.6)
        # El rótulo del guion o tema («GEOMETRÍA», «DATO», «MITO»…) dice qué tipo de video es; sin rótulo, la materia.
        rotulo = str(getattr(self.guion, "rotulo", "") or getattr(self.tema, "rotulo", "") or "").strip()
        materia = c.chip(rotulo or self.guion.etiqueta_materia, self.color_materia)
        materia.move_to([0, c.Y_CABECERA, 0]).to_edge(RIGHT, buff=0.6)
        return Group(izquierda, materia)

    def _gancho(self) -> None:
        g = self.guion.gancho
        arranque = getattr(self.guion, "arranque", None)
        inmediato = self.mecanica is not None or arranque in ("golpe_tachado", "pantalla_dividida", "accion_inmediata")
        tipo_inicial = {"cian": "optimizacion_en_vivo", "morado": "carrera_ab"}.get(self.mecanica)
        if tipo_inicial:
            visual = next((p.visual for p in self.guion.pasos if p.visual and p.visual.tipo == tipo_inicial), None)
            if visual is not None:
                g = g.model_copy(update={"visual": visual})  # no reescribe voz ni YAML
        lleno = self.receta.gancho == "lleno"
        k = ESCALA_GANCHO_LLENO if lleno else 1.0
        destacar = g.destacar or c.numeros_en(g.texto)
        p = c.parrafo(
            g.texto,
            c.TAM_GANCHO * k * (1.10 if g.visual is None and not lleno else 1.0),
            HEAVY,
            self.col.titulos,
            destacar=destacar,
            color_destacado=self.col.acento,
            interlineado=0.3,
            max_lineas=4,
            mayus=self.mayus,
        )
        emoji = None if g.visual is not None else self._emoji(g.emoji, 1.7 * k)
        # Con figura declarada, la fórmula que estampa el mismo número le roba banda al dibujo: se suelta.
        formula = None
        if g.tex and not formula_repetida_en_el_dibujo(g.tex, g.visual):
            tam_eq_gancho = c.TAM_ECUACION * (1.44 if g.visual is None else 1.0)
            formula = c.ecuacion(
                g.tex, tam_eq_gancho, self.col.formulas, aislar=list(g.cancelar)
            ).set_z_index(1)
        self.formula_gancho = formula
        if p.width > c.ANCHO_UTIL - 0.3:
            p.scale_to_fit_width(c.ANCHO_UTIL - 0.3)
        if formula is not None and formula.width > c.ANCHO_UTIL - 0.4:
            formula.scale_to_fit_width(c.ANCHO_UTIL - 0.4)
        suelto = emoji is None and formula is None
        despl_centro = (0.45 if suelto else 0.25) if g.visual is None else (0.9 if suelto else 0.6)
        y = Y_GANCHO_LLENO if lleno else c.CENTRO_ZONA + despl_centro
        if suelto:
            bloque = p
            p.move_to([0, y, 0])
        else:
            bloque = Group(*[m for m in (emoji, p, formula) if m is not None])
            bloque.arrange(DOWN, buff=0.62 if g.visual is None else 0.5).move_to([0, y, 0])
        # Garantizar zona segura central (sin invadir cabecera ni botones/subtítulos inferiores)
        techo_seguro = c.Y_ZONA_SUPERIOR - 0.15
        piso_seguro = c.Y_ZONA_INFERIOR + 0.15
        if g.visual is None and not lleno:
            if bloque.height > (techo_seguro - piso_seguro):
                bloque.scale_to_fit_height(techo_seguro - piso_seguro)
            if bloque.get_top()[1] > techo_seguro:
                bloque.shift(DOWN * (bloque.get_top()[1] - techo_seguro))
            if bloque.get_bottom()[1] < piso_seguro:
                bloque.shift(UP * (piso_seguro - bloque.get_bottom()[1]))
        if lleno and bloque.height > ALTO_GANCHO_LLENO:
            # Una pregunta larga con emoji y fórmula no puede bajar de la banda de los subtítulos:
            # si no entra, cede la letra, nunca el encuadre.
            bloque.scale_to_fit_height(ALTO_GANCHO_LLENO)
        if g.visual is not None:
            # El dibujo manda: la pregunta se sube al techo de la zona y, si es tan larga que se come la
            # banda, cede letra antes que dejar la figura sin dónde caer.
            tope = c.Y_ZONA_SUPERIOR - 0.15
            fondo = piso_del_gancho(
                bloque.height,
                techo_zona=c.Y_ZONA_SUPERIOR,
                piso_zona=c.Y_ZONA_INFERIOR,
                aire=aire_dibujo(),
                banda=ALTO_MINIMO_BANDA,
            )
            if tope - bloque.height < fondo:
                bloque.scale_to_fit_height(tope - fondo)
            bloque.move_to([0, tope - bloque.height / 2, 0])
            piso_pregunta = bloque.get_bottom()[1]
            _, centro_dibujo, alto_dibujo = self._franja_del_dibujo(g, piso_pregunta, techo=piso_pregunta)
        else:
            piso_pregunta = bloque.get_bottom()[1]
            _, centro_dibujo, alto_dibujo = self._franja_del_dibujo(g, piso_pregunta)
        dibujo = None
        self.cabecera = self._cabecera()
        self._fijar_cabecera()
        with self.hablar(g.voz_final, "gancho") as tr:
            inicio_gancho_visible = self.renderer.time
            tacha_gancho: VGroup | None = None
            divisor_gancho: Mobject | None = None
            rayas_gancho: list[VGroup] = []
            if inmediato:
                # Scene.add antes del primer play: pregunta y mecánica ya existen en el fotograma 0.
                self.add(self.cabecera, p)
                if emoji is not None:
                    self.add(emoji)
                if formula is not None:
                    self.add(formula)
                    completa_desde = self.renderer.time
                if g.visual is not None and alto_dibujo > 0:
                    dibujo = self._trazar_dibujo(g, centro_dibujo, alto_dibujo, tr, mover_camara=False, inmediato=True)
                if arranque == "golpe_tachado":
                    objetivo_tacha = formula if formula is not None else p
                    tacha_gancho = c.tachado(objetivo_tacha, self.col.error)
                    self.play(Create(tacha_gancho), run_time=0.65)
                elif arranque == "pantalla_dividida":
                    divisor_gancho = c.Line(
                        [0, c.Y_ZONA_INFERIOR + 0.3, 0],
                        [0, piso_pregunta - 0.1, 0],
                        color=self.col.tenue,
                        stroke_width=2.5,
                    ).set_z_index(1)
                    self.add(divisor_gancho)
            elif lleno and len(self.cabecera):
                # La marca no acompaña: la pregunta sola ocupa el cuadro y la cabecera llega con el
                # enunciado, en el mismo movimiento que se lleva el gancho fuera.
                self._pendientes.append(FadeIn(self.cabecera, shift=DOWN * 0.15))
                self.play(
                    LaggedStart(*[FadeIn(linea, scale=0.6) for linea in p], lag_ratio=0.15), run_time=0.7
                )
            elif self.plumon:
                self.play(FadeIn(self.cabecera), Write(p), run_time=0.9)
            else:
                self.play(
                    FadeIn(self.cabecera, shift=DOWN * 0.15),
                    LaggedStart(*[FadeIn(linea, scale=0.6) for linea in p], lag_ratio=0.15),
                    run_time=0.7,
                )
            if emoji is not None and not inmediato:
                self.play(self._rebote(emoji))
            if formula is not None and not inmediato:
                self.play(Write(formula), run_time=0.8)
                completa_desde = self.renderer.time
                t_cancela = _primer_momento(
                    self,
                    tr,
                    ("simplificas", "simplifica", "tachas", "tacha", "cancelas", "cancela", "eliminas", "elimina"),
                )
                t_mal = _primer_momento(
                    self,
                    tr,
                    ("trampas", "trampa", "falso", "mito", "error", "incorrecto", "no está bien"),
                )
                if (t_cancela is not None or g.cancelar) and (t_mal is None or (t_cancela or 0.0) <= t_mal):
                    rayas_gancho = _animar_cancelacion_en_voz(
                        self,
                        tr,
                        formula,
                        _color_cancelacion(self.col),
                        g.cancelar or None,
                        t_fallback=t_cancela,
                    )
                if t_mal is not None:
                    self.hasta(tr, t_mal)
                    tacha_gancho = c.tachado(formula, self.col.error)
                    self.play(Create(tacha_gancho), run_time=0.45)
                    self.play(
                        Wiggle(formula, scale_value=1.025, rotation_angle=0.006 * TAU),
                        Wiggle(tacha_gancho, scale_value=1.025, rotation_angle=0.006 * TAU),
                        run_time=0.55,
                    )
            for frase in destacar:
                letras = c.frase_en_parrafo(p, frase)
                t = self.momento(tr, frase)
                if len(letras) and t is not None:
                    self.hasta(tr, t)
                    self.play(Indicate(letras, color=self.col.acento, scale_factor=1.18), run_time=0.5)
            if g.visual is not None and alto_dibujo > 0:
                if not inmediato:
                    dibujo = self._trazar_dibujo(g, centro_dibujo, alto_dibujo, tr, mover_camara=False)
                if dibujo is not None:
                    self.dibujo_gancho = dibujo
                    self._indicar_partes_del_dibujo(dibujo, tr, g.voz_final)
                # El gancho no sostiene su dibujo (se va con la pregunta): que su «listo» no lo herede
                # el primer paso, que esperaría en silencio por un dibujo que ya no está.
                self._dibujo_listo_en = None
                self._soltar_lupa()  # y tampoco la lupa: se iría con la pregunta a mitad de barrido
            if emoji is not None and self._restante(tr) > 1.0:
                self.play(Wiggle(emoji, scale_value=1.08, rotation_angle=0.05 * TAU), run_time=0.8)
            if formula is not None:
                self._da_lectura(tr, completa_desde, tex=self.guion.gancho.tex)
            # Permanencia mínima de lectura del gancho (1.2 s, dentro de 1–2 s antes de la primera transición)
            from .regla_gancho import MIN_LECTURA_GANCHO_S

            if self.renderer.time - inicio_gancho_visible < MIN_LECTURA_GANCHO_S:
                self.wait(round(MIN_LECTURA_GANCHO_S - (self.renderer.time - inicio_gancho_visible), 3))
        salen = [m for m in (p, emoji, formula, *rayas_gancho, tacha_gancho, divisor_gancho) if m is not None]
        if dibujo is not None:
            salen.append(dibujo.mobs)
        self._pendientes.append(FadeOut(salen[0] if len(salen) == 1 else Group(*salen), shift=UP * 0.5))

    def _enunciado(self) -> None:
        e = self.guion.enunciado
        self.titulo = c.parrafo(
            self.guion.titulo,
            c.TAM_TITULO,
            ULTRABOLD,
            self.col.titulos,
            interlineado=0.3,
            max_lineas=2,
            mayus=self.mayus,
        )
        if self.titulo.width > c.ANCHO_UTIL - 0.4:
            self.titulo.scale_to_fit_width(c.ANCHO_UTIL - 0.4)
        if self.titulo.height > 0.95:
            self.titulo.scale_to_fit_height(0.95)
        self.titulo.move_to([0, c.Y_TITULO, 0])

        etiqueta = c.texto(e.etiqueta.upper(), c.TAM_ETIQUETA, ULTRABOLD, self.color_materia)
        cuerpo = c.parrafo(
            e.texto,
            c.TAM_CUERPO,
            SEMIBOLD,
            self.col.texto,
            ancho_max=c.ANCHO_UTIL - 0.55,
            alineacion="center",
            destacar=e.destacar,
            color_destacado=self.col.acento,
        )
        eq_enun = None
        partes_enun: list[Mobject] = [etiqueta, cuerpo]
        if getattr(e, "tex", None):
            eq_enun = c.ecuacion(e.tex, c.TAM_ECUACION * 0.85, self.col.formulas)
            if eq_enun.width > c.ANCHO_UTIL - 0.6:
                eq_enun.scale_to_fit_width(c.ANCHO_UTIL - 0.6)
            partes_enun.append(eq_enun)
        contenido = VGroup(*partes_enun).arrange(DOWN, buff=0.22)
        # Ancla visual de la intro: el objeto del ejercicio (sólido 3D, circuito, gráfico…) aparece
        # junto al enunciado, antes de la matemática. Si no hay dibujo, el texto usa toda la zona.
        ancla = ancla_del_enunciado(self.guion.pasos, self.guion.gancho, self.guion.enunciado)
        ancla_mobs = None
        if ancla is not None:
            es_ilustracion = getattr(ancla, "tipo", None) == "ilustracion"
            if es_ilustracion:
                tarjeta = c.tarjeta(contenido, c.ANCHO_UTIL, self.col.panel, self.col.borde, margen=0.20)
                contenido.move_to(tarjeta[0][1].get_center())
                tarjeta.move_to([0, c.Y_ZONA_SUPERIOR - tarjeta.height / 2, 0])
                alto_a = max(2.0, (tarjeta.get_bottom()[1] - c.AIRE_DIBUJO) - c.Y_ZONA_INFERIOR)
                centro_a = c.Y_ZONA_INFERIOR + alto_a / 2
            else:
                (centro_t, alto_t), (centro_a, alto_a) = c.reparto_de_intro(
                    y_superior=c.Y_ZONA_SUPERIOR, y_inferior=c.Y_ZONA_INFERIOR,
                    con_ancla=True, aire=c.AIRE_DIBUJO,
                )
                margen_v = 0.28
                alto_disp = alto_t - 2 * margen_v
                tam_actual = c.TAM_CUERPO

                def _armar_cuerpo(tam_fuente: float) -> Paragraph:
                    return c.parrafo(
                        e.texto,
                        tam_fuente,
                        SEMIBOLD,
                        self.col.texto,
                        ancho_max=c.ANCHO_UTIL - 0.55,
                        alineacion="center",
                        destacar=e.destacar,
                        color_destacado=self.col.acento,
                    )

                def _armar_contenido(c_mob: Paragraph) -> VGroup:
                    items: list[Mobject] = [etiqueta, c_mob]
                    if eq_enun is not None:
                        items.append(eq_enun)
                    return VGroup(*items).arrange(DOWN, buff=0.22)

                while contenido.height > alto_disp and tam_actual * 0.93 >= c.TAM_CUERPO * 0.65:
                    tam_actual *= 0.93
                    cuerpo = _armar_cuerpo(tam_actual)
                    contenido = _armar_contenido(cuerpo)
                while contenido.height < alto_disp * 0.80 and tam_actual * 1.07 <= c.TAM_CUERPO * 1.28:
                    cand_tam = tam_actual * 1.07
                    cand_cuerpo = _armar_cuerpo(cand_tam)
                    cand_cont = _armar_contenido(cand_cuerpo)
                    if cand_cont.height <= alto_disp and cand_cuerpo.width <= c.ANCHO_UTIL - 0.55:
                        tam_actual, cuerpo, contenido = cand_tam, cand_cuerpo, cand_cont
                    else:
                        break
                if contenido.height > alto_disp:
                    contenido.scale_to_fit_height(alto_disp)
                tarjeta = c.tarjeta(contenido, c.ANCHO_UTIL, self.col.panel, self.col.borde, margen=0.28, alto_fijo=alto_t)
                contenido.move_to(tarjeta[0][1].get_center())
                tarjeta.move_to([0, centro_t, 0])
            hoja = self.tema.marco == "hoja"
            papel = self.tema.hoja.color if hoja else self.col.panel
            dibujo = d.dibujar_visual(ancla, self.col, c.ANCHO_UTIL, alto_a, papel)
            ancla_en_arranque(dibujo)
            dibujo.place(0, centro_a)
            c.ajustar_a_zona(dibujo.mobs, alto=alto_a, ancho=c.ANCHO_UTIL, centro_y=centro_a)
            ancla_mobs = dibujo.mobs
            if not hoja:
                caja = (
                    RoundedRectangle(corner_radius=0.28, width=c.ANCHO_UTIL, height=alto_a)
                    .set_fill(papel, 0.94)
                    .set_stroke(self.col.borde, 2.5)
                    .set_z_index(c.CAPA_CAJA)
                    .move_to([0, centro_a, 0])
                )
                ancla_mobs.add_to_back(caja)
        else:
            ancho_max_enun = c.ANCHO_UTIL - 0.55
            if contenido.width > 0 and contenido.height < c.ALTO_ZONA * 0.44:
                escala_enun = min(
                    1.36,
                    (ancho_max_enun * 0.88) / contenido.width,
                    (c.ALTO_ZONA * 0.54) / max(contenido.height, 1e-3),
                )
                if escala_enun > 1.03:
                    contenido.scale(escala_enun)
            tarjeta = c.tarjeta(contenido, c.ANCHO_UTIL, self.col.panel, self.col.borde, margen=0.42)
            contenido.move_to(tarjeta[0][1].get_center())
            if tarjeta.height > c.ALTO_ZONA - 0.4:
                tarjeta.scale_to_fit_height(c.ALTO_ZONA - 0.4)
            tarjeta.move_to([0, c.CENTRO_ZONA + 0.15, 0])
        subrayados = VGroup()

        with self.hablar(e.voz_final, "enunciado") as tr:
            entrada = [
                self._aparecer_titulo(self.titulo, shift=DOWN * 0.15),
                FadeIn(tarjeta[0], scale=0.97),
                FadeIn(etiqueta),
            ]
            if ancla_mobs is not None:
                entrada.append(FadeIn(ancla_mobs, scale=0.97))
            self._con_pendientes(*entrada, run_time=0.5)
            self.play(
                LaggedStart(*[FadeIn(linea, shift=RIGHT * 0.12) for linea in cuerpo], lag_ratio=0.25),
                run_time=min(1.6, 0.3 * len(cuerpo) + 0.4),
            )
            if eq_enun is not None:
                self.play(Write(eq_enun), run_time=0.65)
            eventos_texto = [
                (t, "texto", frase, c.frase_en_parrafo(cuerpo, frase), None)
                for frase in e.destacar
                if (t := self.momento(tr, frase)) is not None
            ]
            eventos_dibujo = []
            if ancla is not None and dibujo is not None and getattr(dibujo, "partes", None):
                mobs_usados = set()
                claves = sorted(dibujo.partes.keys(), key=lambda k: (-len(k), k))
                for clave in claves:
                    mob = dibujo.partes[clave]
                    if id(mob) in mobs_usados:
                        continue
                    t = self.momento(tr, clave)
                    if t is not None and 0.0 <= t <= tr.duration:
                        eventos_dibujo.append((t, "dibujo", clave, None, mob))
                        mobs_usados.add(id(mob))

            todos = sorted(
                [ev for ev in eventos_texto if len(ev[3])] + eventos_dibujo,
                key=lambda x: x[0],
            )
            agrupados: list[list] = []
            for ev in todos:
                if agrupados and abs(ev[0] - agrupados[-1][0][0]) < 0.35:
                    agrupados[-1].append(ev)
                else:
                    agrupados.append([ev])

            for grupo in agrupados:
                t_grupo = min(ev[0] for ev in grupo)
                momento_actual = self.renderer.time - tr.start_t
                if t_grupo < momento_actual - 0.1:
                    continue
                self.hasta(tr, t_grupo)

                anim_grupo: list[Animation] = []
                for _, tipo, frase, letras, mob in grupo:
                    if tipo == "texto" and letras is not None:
                        lineas = VGroup(*[c.subrayado(m, self.col.acento, 5, 0.08) for m in letras])
                        subrayados.add(lineas)
                        anim_grupo.extend([Create(lineas), Indicate(letras, color=self.col.acento, scale_factor=1.06)])
                    elif tipo == "dibujo" and mob is not None:
                        target = mob
                        if isinstance(mob, (VGroup, Group)) and len(mob) >= 2:
                            if isinstance(mob[0], (Rectangle, RoundedRectangle)):
                                target = mob[1]
                        anim_grupo.append(Indicate(target, color=self.col.acento, scale_factor=1.22))
                        if self.modo_camara != "quieta":
                            anim_grupo.extend(
                                self._animaciones_camara(
                                    float(target.get_center()[1]),
                                    max(escala_base(self.modo_camara), self._camara_escala * 0.94),
                                    run_time=0.45,
                                    objetivo_x=float(target.get_center()[0]) * 0.35,
                                )
                            )

                if anim_grupo:
                    self.play(*anim_grupo, run_time=0.45)
        salida = VGroup(tarjeta, subrayados)
        primer_paso_visual = getattr(self.guion.pasos[0], "visual", None) if self.guion.pasos else None
        pasa_a_pasos = (
            ancla is not None
            and not self.guion.datos
            and primer_paso_visual is not None
            and sigue(campos_del_visual(ancla), campos_del_visual(primer_paso_visual))
        )
        if ancla_mobs is not None:
            if pasa_a_pasos:
                self.ancla_dibujo = dibujo
                self.ancla_visual = ancla
                self.ancla_franja = (round(centro_a, 3), round(alto_a, 3))
            else:
                if not isinstance(ancla_mobs, VMobject):
                    salida = Group(*salida, ancla_mobs)
                else:
                    salida.add(ancla_mobs)
        self._pendientes.append(FadeOut(salida, shift=UP * 0.3))

    def _datos(self) -> None:
        etiqueta = c.texto("DATOS", c.TAM_ETIQUETA, ULTRABOLD, self.color_materia)
        items = [
            c.ecuacion(d.tex, c.TAM_DATO, self.col.formulas, ancho_max=c.ANCHO_UTIL - 1.5).set_z_index(1)
            for d in self.guion.datos
        ]
        vinetas = [Dot(radius=0.07, color=self.color_materia) for _ in items]
        filas = [VGroup(v, it).arrange(RIGHT, buff=0.3) for v, it in zip(vinetas, items, strict=True)]
        lista = VGroup(*filas).arrange(DOWN, aligned_edge=LEFT, buff=0.4)
        contenido = VGroup(etiqueta, lista).arrange(DOWN, aligned_edge=LEFT, buff=0.34)
        tarjeta = c.tarjeta(contenido, c.ANCHO_UTIL, self.col.panel, self.col.borde)
        if tarjeta.height > c.ALTO_ZONA - 0.4:
            tarjeta.scale_to_fit_height(c.ALTO_ZONA - 0.4)
        tarjeta.move_to([0, c.CENTRO_ZONA + 0.5, 0])

        for i, (dato, fila) in enumerate(zip(self.guion.datos, filas, strict=True), 1):
            with self.hablar(dato.voz, f"dato {i}"):
                if i == 1:
                    self._con_pendientes(FadeIn(tarjeta[0], scale=0.97), FadeIn(etiqueta), run_time=0.4)
                # L36: la cámara acompaña cada dato igual que un paso (encuadre panorámico, sin ahogo)
                eq = fila[1] if len(fila) > 1 else fila
                anim_cam = self._acercar_al_paso(eq)
                if anim_cam:
                    self.play(*anim_cam, FadeIn(fila, shift=RIGHT * 0.2), run_time=0.45)
                else:
                    self.play(FadeIn(fila, shift=RIGHT * 0.2), run_time=0.45)

        # Los datos quedan fijos arriba, en pequeño, como referencia durante la solución.
        ancho_franja = c.ANCHO_UTIL - 0.5
        compactos = VGroup(*[it.copy() for it in items]).scale(0.72).arrange(RIGHT, buff=0.5)
        if compactos.width > ancho_franja:
            compactos.arrange_in_grid(cols=2, buff=(0.5, 0.2))
        if compactos.width > ancho_franja:
            compactos.scale_to_fit_width(ancho_franja)
        compactos.next_to(self.titulo, DOWN, buff=0.4)
        marco = RoundedRectangle(corner_radius=0.2, width=c.ANCHO_UTIL, height=compactos.height + 0.36)
        marco.set_fill(self.col.panel, 0.9).set_stroke(self.col.borde, 2).move_to(compactos)
        self._pendientes += [
            FadeOut(VGroup(tarjeta[0], etiqueta, *vinetas)),
            FadeIn(marco),
            *[
                it.animate.move_to(comp).scale(comp.height / it.height)
                for it, comp in zip(items, compactos, strict=True)
            ],
        ]
        self.datos_fijos = VGroup(marco, *items)
        self.y_inicio_pasos = marco.get_bottom()[1] - 0.4

    def _nota(self, paso: Any) -> Mobject | None:
        nota = self.tema.nota
        texto = paso.nota or ("¡ERROR TÍPICO!" if paso.error else None)
        if not texto:
            return None
        if paso.error:
            color = self.col.error
        else:
            color = {"materia": self.color_materia, "titulos": self.col.titulos, "acento": self.col.acento}[
                nota.color
            ]
        peso = SEMIBOLD if nota.rol == "texto" else HEAVY
        tam_base = 29 if self.modo_camara == "quieta" else 24
        return c.texto(texto, tam_base * nota.escala, peso, color)

    def _decorar_mitad(
        self, arriba: bool, y_centro_caja: float, alto_caja: float
    ) -> tuple[RoundedRectangle, VGroup]:
        """Tarjeta tintada + pastilla superior ('✗ MITO' en rojo / '✓ REALIDAD' en verde) para distinguir
        de un vistazo qué es trampa y qué es verdadero, con jerarquía proporcional al espacio de la escena."""
        color_rol = self.col.error if arriba else self.col.exito
        base_panel = self.tema.hoja.color if self.tema.marco == "hoja" else self.col.panel
        relleno_caja = tono_de_tapa(base_panel, color_rol, 0.12)
        relleno_pill = tono_de_tapa(base_panel, color_rol, 0.26)
        ancho_caja = c.ANCHO_UTIL - 0.14
        caja = (
            RoundedRectangle(corner_radius=0.24, width=ancho_caja, height=max(0.92, alto_caja))
            .set_fill(relleno_caja, 0.94)
            .set_stroke(color_rol, 2.8, opacity=0.88)
            .set_z_index(c.CAPA_CAJA)
            .move_to([0, y_centro_caja, 0])
        )
        txt = c.texto("✗  MITO" if arriba else "✓  REALIDAD", 24, ULTRABOLD, color_rol).set_z_index(c.CAPA_TEXTO)
        fondo_pill = (
            RoundedRectangle(corner_radius=0.20, width=txt.width + 0.50, height=0.44)
            .set_fill(relleno_pill, 1.0)
            .set_stroke(color_rol, 2.3)
            .set_z_index(c.CAPA_TEXTO - 1)
        )
        pastilla = VGroup(fondo_pill, txt)
        pastilla.move_to([0, caja.get_top()[1], 0])
        return caja, pastilla

    def _decorar_paso_seguido(
        self, contenido: Mobject, *, rol: str, etiqueta: str | None = None, compacto: bool = False
    ) -> VGroup:
        """Marco visual para pasos en ``partida: seguida`` en las otras 5 familias (IG y TikTok):
        - ``rol == 'error'``: tarjeta roja + pastilla ``✗ ERROR``
        - ``rol == 'correcto'``: tarjeta verde + pastilla ``✓ CORRECTO``
        - ``rol == 'foco'``: tarjeta limpia con el acento de la familia cuando el paso no lleva dibujo."""
        color_rol = (
            self.col.error if rol == "error" else self.col.exito if rol == "correcto" else self.col.acento
        )
        base_panel = self.tema.hoja.color if self.tema.marco == "hoja" else self.col.panel
        peso_tinte = 0.12 if rol in ("error", "correcto") else 0.08
        relleno_caja = tono_de_tapa(base_panel, color_rol, peso_tinte)
        pad_h = 0.50 if compacto else 0.82
        alto_min = 1.15 if compacto else 1.65
        alto_caja = max(alto_min, contenido.height + pad_h)
        ancho_caja = c.ANCHO_UTIL - 0.14
        y_centro = float(contenido.get_center()[1]) + (0.06 if etiqueta else 0.0)
        caja = (
            RoundedRectangle(corner_radius=0.24, width=ancho_caja, height=alto_caja)
            .set_fill(relleno_caja, 0.94)
            .set_stroke(color_rol, 2.7 if etiqueta else 2.2, opacity=0.86 if etiqueta else 0.68)
            .set_z_index(c.CAPA_CAJA)
            .move_to([0, y_centro, 0])
        )
        piezas: list[Mobject] = [caja]
        if etiqueta:
            relleno_pill = tono_de_tapa(base_panel, color_rol, 0.26)
            txt = c.texto(etiqueta, 23, ULTRABOLD, color_rol).set_z_index(c.CAPA_TEXTO)
            fondo_pill = (
                RoundedRectangle(corner_radius=0.20, width=txt.width + 0.48, height=0.42)
                .set_fill(relleno_pill, 1.0)
                .set_stroke(color_rol, 2.2)
                .set_z_index(c.CAPA_TEXTO - 1)
            )
            pastilla = VGroup(fondo_pill, txt).move_to([0, caja.get_top()[1], 0])
            piezas.append(pastilla)
        return VGroup(*piezas)

    def _chip_de_errores(self, numero: int | None, total: int) -> None:
        """El «✗ 2 de 3» del rincón superior derecho, que le cede el lugar al chip de la materia.

        Con ``numero`` en None se apaga: la racha de errores terminó y el rincón vuelve a su dueño.
        """
        materia = self.cabecera[1] if len(self.cabecera) > 1 else None
        if numero is None:
            if self._chip_vivo is None:
                return
            sale, self._chip_vivo = self._chip_vivo, None
            self.play(FadeOut(sale), *([FadeIn(materia)] if materia is not None else []))
            return
        semaforo = {
            (1, 3): ("✗ 1/3 · Leve", "#D97706"),
            (2, 3): ("✗ 2/3 · Frecuente", "#EA580C"),
            (3, 3): ("✗ 3/3 · Fatal", self.col.error),
        }
        texto_chip, color_chip = semaforo.get((numero, total), (f"✗ {numero} de {total}", self.col.error))
        chip = c.chip(texto_chip, color_chip, tam=21)
        chip.move_to([0, c.Y_CABECERA, 0]).to_edge(RIGHT, buff=0.6)
        sale = self._chip_vivo if self._chip_vivo is not None else materia
        self._chip_vivo = chip
        self.play(*([FadeOut(sale)] if sale is not None else []), FadeIn(chip, shift=DOWN * 0.1))

    def _franja_del_dibujo(
        self, paso: Any, tope: float, techo: float | None = None
    ) -> tuple[float, float, float]:
        """Hasta dónde baja la pizarra de pasos, y el centro y el alto con los que entra el dibujo."""
        if paso.visual is None:
            return c.Y_ZONA_INFERIOR, 0.0, 0.0
        fondo, centro, alto = franja_del_dibujo(
            self.paisaje,
            self.alto_cuadro,
            escala_base(self.modo_camara),
            c.Y_ZONA_INFERIOR,
            tope,
            techo=techo,
            borde_papel=self.paisaje.centro_y - self.paisaje.medio_alto,
        )
        # Una pregunta larga con dibujo puede dejar la banda al revés: sin banda no se dibuja
        # (más abajo el dibujo se salta), en vez de achatar la imagen por debajo de cero.
        return fondo, centro, max(alto, 0.0)

    def _mover_dibujo(
        self,
        dibujo: d.Dibujo,
        duracion: float,
        restante: float,
        camara: list[Animation],
        previo: d.Dibujo | None = None,
        sale: list[Animation] | None = None,
        inmediato: bool = False,
    ) -> None:
        """Entra el dibujo con lo justo y después corre su física en el tiempo real.

        El reloj avanza lineal: la simulación dura lo que dura en el papel. Si la voz se queda
        corta, se recorre sólo el trozo que cabe y la revisión ya avisó del corte.
        """
        entrada, ventana, avance, _ = plan_de_movimiento(duracion, restante)
        if inmediato:
            entrada, ventana, avance = 0.0, restante, min(1.0, restante / duracion)
        recorrido = min(ventana, duracion)
        if not dibujo.fisico:
            # Sin física que respetar (tangente, área, órbita 3D): el recorrido llena la voz entera.
            recorrido, avance = recorrido_sin_fisica(ventana)
        # La pose de partida antes de entrar: un dibujo puede construirse en su pose final (la que ve
        # la miniatura) y la escena siempre arranca el movimiento desde el principio.
        dibujo.vivo(0.0)
        salida = list(sale or [])
        if inmediato:
            self.add(dibujo.mobs)
        elif previo is not None:
            # El mismo dibujo del paso anterior: no se vuelve a trazar, cambian solo sus piezas.
            self._reemplazar_dibujo(previo, dibujo, camara, run_time=entrada)
        else:
            animaciones: list[Animation] = [Create(m) for m in dibujo.trazo]
            if dibujo.aparece:
                animaciones.append(
                    LaggedStart(*[FadeIn(m, shift=UP * 0.1) for m in dibujo.aparece], lag_ratio=0.12)
                )
            if animaciones:
                self.play(*animaciones, *camara, *salida, run_time=entrada)
                salida = []
            elif camara or salida:
                self.play(*camara, *salida, run_time=entrada)
                salida = []
        if dibujo.estela is not None:
            self.add(dibujo.estela)
        # El dibujo entero es el que se anima: Manim congela en una imagen fija todo lo que no sea
        # el objeto de la animación (ni tenga updater), así que un reloj aparte movía la pose sin
        # que se volviera a pintar. Agregarlo también trae las piezas que nacen invisibles (halos,
        # relleno del área) y que no pasan por la entrada.
        self.add(dibujo.mobs)
        self.play(
            movimiento_de(dibujo, avance),
            run_time=recorrido,
            rate_func=rate_functions.linear,
        )
        dibujo.vivo(avance)
        dibujo.pose_final = avance  # si el paso siguiente es el mismo dibujo, sigue desde acá

    def _trazar_dibujo(
        self,
        paso: Any,
        centro_y: float,
        alto: float,
        tr: Any,
        mover_camara: bool = True,
        previo: d.Dibujo | None = None,
        sale: list[Animation] | None = None,
        escala: float | None = None,
        inmediato: bool = False,
    ) -> d.Dibujo:
        """Dibuja el visual del paso con lo que queda de su voz: primero el trazo, luego lo escrito.

        Con ``previo`` (el mismo dibujo del paso anterior, que sigue en pantalla) no se traza de nuevo:
        se alinea sobre el anterior y solo cambia lo que muestra (``_reemplazar_dibujo``). ``sale`` es el
        dibujo anterior de otro tipo: se desvanece junto con la entrada del nuevo (fundido cruzado).
        ``escala`` es el porte que comparte la serie 3D del paso (``_portes_de_las_series``): entra fijo
        desde el primer paso, aunque todavía no haya dibujo anterior del cual heredarlo.
        """
        hoja = self.tema.marco == "hoja"
        # El color del papel es el de la hoja cuadriculada, o el de la tarjeta en la pizarra oscura.
        papel = self.tema.hoja.color if hoja else self.col.panel
        # Con el tablero partido el dibujo vive dentro de un casillero: si ocupara el ancho de la hoja,
        # la toma de la mitad lo cortaría por los lados.
        sin_marco = bool(
            paso.visual is not None
            and (
                getattr(paso.visual, "sin_marco", False)
                or getattr(paso.visual, "tipo", "") in ("escena_custom", "simulacion_fisica")
            )
        )
        ancho = c.ANCHO_UTIL - 0.6 if self.receta.partida == "mitades" else (c.ANCHO_UTIL + 0.4 if (sin_marco and not hoja) else c.ANCHO_UTIL)
        desde = (
            (*previo.vista_final, previo.separado_final)
            if previo is not None and previo.vista_final is not None
            else None
        )
        if paso.visual is not None:
            nota_txt = getattr(paso, 'nota', '') or ''
            voz_txt = getattr(paso, 'voz', '') or ''
            dest_txt = ' '.join(getattr(paso, 'destacar', []) or [])
            tex_txt = getattr(paso, 'tex', '') or ''
            texto_contexto = f"{nota_txt} {voz_txt} {dest_txt} {tex_txt}".lower()
            setattr(paso.visual, "_contexto_paso", texto_contexto)
            setattr(paso.visual, "_es_error", getattr(paso, "error", False))
            setattr(paso.visual, "_molde", getattr(self.guion, "molde", ""))
        porte = escala if escala is not None else (previo.escala_3d if previo is not None else None)
        encuadre = (porte, previo.luz_3d if previo is not None else None) if porte is not None else None
        marca = d.desde_vista.set(desde) if desde is not None else None
        marca_encuadre = d.desde_encuadre.set(encuadre) if encuadre is not None else None
        try:
            dibujo = d.dibujar_visual(paso.visual, self.col, ancho, alto, papel, mecanica=self.mecanica)
        finally:
            if marca is not None:
                d.desde_vista.reset(marca)
            if marca_encuadre is not None:
                d.desde_encuadre.reset(marca_encuadre)
        dibujo.place(0, centro_y)
        if previo is not None and dibujo.trazo and previo.trazo:
            # Una marca nueva (un rótulo abajo) corre el centro del grupo: se alinea por la base de la
            # estructura (el suelo, el eje, el contorno, la caja G), que es la primera pieza del trazo y
            # está siempre; las marcas pueden sumar trazos (la bajada de la altura máxima) detrás.
            delta = previo.trazo[0].get_center() - dibujo.trazo[0].get_center()
            destino = dibujo.mobs.get_center() + delta
            dibujo.place(float(destino[0]), float(destino[1]))
        # Zona segura: el bulto completo (trazo + rótulos + chips) queda dentro de la banda del
        # dibujo, aunque el visual interno venga más alto o más ancho de la cuenta.
        c.ajustar_a_zona(
            dibujo.mobs, alto=alto, ancho=ancho, centro_y=centro_y,
            centro_x=float(dibujo.mobs.get_center()[0]),
        )
        if self.mecanica == "azul" and self.guion.zoom_continuo:
            dibujo.foco_zoom = Group(*dibujo.mobs)  # tarjeta, cabecera y subtítulos quedan fuera de la lupa
        if getattr(paso.visual, "tipo", "") == "clip_3d" and "clip_3d" in dibujo.partes_fijas:
            ph = dibujo.partes_fijas["clip_3d"]
            fw, fh = float(config.frame_width), float(config.frame_height)
            pw, ph_px = int(config.pixel_width), int(config.pixel_height)
            cx, cy = float(ph.get_center()[0]), float(ph.get_center()[1])
            w_px = max(16, int(round((ph.width / fw) * pw)) & ~1)
            h_px = max(16, int(round((ph.height / fh) * ph_px)) & ~1)
            x_px = max(0, int(round(((cx - ph.width / 2.0 + fw / 2.0) / fw) * pw)))
            y_px = max(0, int(round(((fh / 2.0 - (cy + ph.height / 2.0)) / fh) * ph_px)))
            t_ini = round(float(self.renderer.time), 3)
            if self.bloques_voz:
                ult = self.bloques_voz[-1]
                t_fin = round(float(ult["inicio"] + ult["duracion"]), 3)
            else:
                t_fin = round(t_ini + 4.0, 3)
            if t_fin > t_ini:
                self.clips_3d.append({
                    "x": x_px,
                    "y": y_px,
                    "w": w_px,
                    "h": h_px,
                    "inicio": t_ini,
                    "fin": t_fin,
                    "escena_3d": getattr(paso.visual, "escena_3d", None),
                    "modelo_glb": getattr(paso.visual, "modelo_glb", None),
                    "modelo_blend": getattr(paso.visual, "modelo_blend", None),
                    "video_3d": getattr(paso.visual, "video_3d", None),
                })
        sin_marco = bool(
            paso.visual is not None
            and (
                getattr(paso.visual, "sin_marco", False)
                or getattr(paso.visual, "tipo", "") in ("escena_custom", "simulacion_fisica")
            )
        )
        if not hoja and not sin_marco:  # en la pizarra el dibujo lleva tarjeta salvo que sea libre/custom
            caja = (
                RoundedRectangle(corner_radius=0.28, width=ancho, height=alto)
                .set_fill(papel, 0.94)
                .set_stroke(self.col.borde, 2.5)
                .move_to([0, centro_y, 0])
            )
            # Al fondo del grupo: los dibujos que se mueven se agregan enteros a la escena (self.add de
            # dibujo.mobs) y una tarjeta al final del grupo se pintaba ENCIMA, tapándolos al 94 %.
            dibujo.mobs.add_to_back(caja)
            if previo is None:  # si el dibujo sigue, la tarjeta de antes ya está (la nueva lo taparía)
                if sale:
                    # Fundido cruzado de otro tipo de dibujo: la tarjeta entra con el nuevo y el viejo
                    # se desvanece encima, sin dejar la hoja en blanco entre los dos.
                    sale.append(FadeIn(caja))
                else:
                    self.add(caja)
        restante = max(self._restante(tr) - 0.5, 1.0)
        if self.receta.partida == "mitades":
            camara = self._toma_de_casillero(dibujo.mobs, aire=0.0)
        elif mover_camara and self.modo_camara == "fuerte":
            escala_vis = max(escala_base(self.modo_camara), self._camara_escala * 0.96)
            camara = self._animaciones_camara(centro_y, escala_vis, run_time=0.55)
        else:
            camara = []  # L40: la escena permanece fija y limpia; se anima el dibujo por dentro
        if inmediato and not (dibujo.vivo is not None and dibujo.duracion):
            self.add(dibujo.mobs)
            self._dibujo_terminado(dibujo)
            return dibujo
        if hereda_el_recorrido(previo, dibujo):
            # Su recorrido ya corrió en el paso anterior (la bola cayó, los cubos entraron, la tangente
            # llegó): se queda en ese mismo instante y solo cambia lo escrito. Repetirlo haría volver la
            # bola al suelo o vaciar los cubos en cada paso. (Un cuerpo 3D sí se mueve: va a su vista nueva.)
            # El ancla de la intro es la excepción que corta el bug: llega con el reloj en cero, así que
            # el paso 1 no hereda nada —cae la bola recién ahí, con la voz del paso.
            dibujo.pose_final = previo.pose_final
            dibujo.vivo(dibujo.pose_final)
            if dibujo.estela is not None and previo.estela is not None:
                # La estela se dibuja cuadro a cuadro mientras se mueve: la nueva nacería vacía.
                dibujo.mobs.remove(dibujo.estela)
                dibujo.mobs.add(previo.estela)
                dibujo.estela = previo.estela
            self._reemplazar_dibujo(previo, dibujo, camara, run_time=float(np.clip(restante * 0.3, 0.5, 0.9)))
            self._dibujo_terminado(dibujo)
            return dibujo
        if dibujo.vivo is not None and dibujo.duracion:
            self._mover_dibujo(dibujo, dibujo.duracion, restante, camara, previo=previo, sale=sale, inmediato=inmediato)
            self._dibujo_terminado(dibujo)  # desde acá se ve completo (el proyectil ya cayó)
            return dibujo
        if previo is not None:
            self._reemplazar_dibujo(previo, dibujo, camara, run_time=float(np.clip(restante * 0.3, 0.5, 0.9)))
            self._dibujo_terminado(dibujo)
            return dibujo
        # El dibujo termina antes que la voz: lo que queda es el rato que se mira ya completo.
        salida = list(sale or [])
        if dibujo.trazo:
            self.play(
                LaggedStart(*[Create(m) for m in dibujo.trazo], lag_ratio=0.1),
                *camara,
                *salida,
                run_time=restante * 0.5,
            )
            camara, salida = [], []
        if dibujo.aparece:
            self.play(
                LaggedStart(*[FadeIn(m, shift=UP * 0.1) for m in dibujo.aparece], lag_ratio=0.12),
                *camara,
                *salida,
                run_time=restante * 0.32,
            )
            salida = []
        if salida:
            self.play(*salida, run_time=0.5)
        if getattr(paso, "preentrenar", False) or getattr(self.guion, "preentrenar", False):
            self._preentrenar_dibujo(dibujo)
        self._dibujo_terminado(dibujo)
        return dibujo

    def _preentrenar_dibujo(self, dibujo: d.Dibujo) -> None:
        """Etapa 4 (opt-in): breve señalización visual sobre etiquetas o ejes clave."""
        piezas = d.elementos_senalizables(dibujo)
        if not piezas:
            return
        self.play(
            LaggedStart(*[Indicate(p, color=self.col.acento, scale_factor=1.12) for p in piezas], lag_ratio=0.15),
            run_time=0.45,
        )

    def _reemplazar_dibujo(
        self, previo: d.Dibujo, dibujo: d.Dibujo, camara: list[Animation], run_time: float
    ) -> None:
        """Del dibujo del paso anterior al de este: lo idéntico se queda quieto y solo cambia lo demás.

        Lo que ya no va se desvanece y lo nuevo aparece en el mismo instante (un fundido cruzado solo de
        las piezas distintas, así lo que no cambia no parpadea). Al final se cambia el grupo viejo por el
        nuevo entre dos cuadros: las piezas que se quedan son idénticas, así que no se nota.
        """
        _, salen, entran = emparejar(
            piezas_de(previo.mobs), piezas_de(dibujo.mobs), clave_de_pieza, clave_de_pieza
        )
        cambios: list[Animation] = [FadeOut(m) for m in salen] + [FadeIn(m) for m in entran]
        if cambios or camara:
            self.play(*cambios, *camara, run_time=run_time)
        # Toda la familia, no solo el grupo: al desvanecer una pieza, Manim parte el grupo viejo en la
        # escena y un ``remove(previo.mobs)`` dejaría pegados los pedazos que quedaron.
        self.remove(*previo.mobs.get_family(), *entran)
        self.add(dibujo.mobs)

    def _sostener_dibujo(self, tr: Any) -> None:
        """Deja el dibujo terminado a la vista al menos ``PISO_DIBUJO`` segundos antes de seguir.

        El movimiento llena la voz del paso, así que el cuadro final (el proyectil que cae, los ocho
        cubos llenos) duraba medio segundo y el paso siguiente lo borraba: «llegó y desapareció».
        Si la voz ya da ese rato, no se agrega nada; si no, se espera en silencio, como el piso de
        lectura de las fórmulas (con el piso en 0 el ritmo queda como antes).
        """
        listo = getattr(self, "_dibujo_listo_en", None)
        self._dibujo_listo_en = None
        if listo is None or self.op.piso_lectura <= 0:
            return
        fin = tr.start_t + tr.duration
        objetivo = listo + PISO_DIBUJO
        if objetivo <= max(fin, self.renderer.time) + 1 / config.frame_rate:
            return
        self.hasta(tr, tr.duration)  # la voz termina primero; el silencio va después
        espera = objetivo - self.renderer.time
        if espera > 1 / config.frame_rate:
            self.silencio_de_lectura += espera
            self.wait(espera)

    def _dibujo_terminado(self, dibujo: d.Dibujo) -> None:
        """Anota que el dibujo ya se ve completo: desde acá se mide el rato y la lupa apunta a él."""
        self._dibujo_listo_en = self.renderer.time
        self._armar_lupa(dibujo)

    def _armar_lupa(self, dibujo: d.Dibujo) -> None:
        """Apunta la lupa al dibujo recién terminado; solo existe en el formato con ``zoom_continuo``.

        Cuánto agranda lo decide la banda de lectura del tema (Lección 64) medida en pantalla: si el
        dibujo ya la llena, la lupa se apaga antes de recortar un trazo o invadir el subtítulo, que es lo
        que Lección 42 le prohibió a la cámara. Cuando el mismo dibujo pasa al paso siguiente no se
        reinicia el barrido: se le traspasa la escala al grupo nuevo, que aparece entre dos cuadros y con
        la lupa encima daría un salto.
        """
        if getattr(self, "mecanica", None) != "azul" or not self.guion.zoom_continuo or self._con_conclusion:
            return  # la lupa es del ejercicio: el cierre se escribe sobre la hoja quieta
        from .didactica import SEPARACION, piso_de_lectura

        foco = getattr(dibujo, "foco_zoom", dibujo.mobs)
        margen = 0.1  # el mismo aire de ``_encajar_en_el_cuadro``: nada roza el borde de la banda
        quadro = self.camera.frame.width / self.ancho_cuadro
        camara = 1.0 / max(quadro, 1e-6)  # lo que ve el celular, no lo que mide el lienzo
        centro = float(foco.get_center()[1]) * camara
        piso = piso_de_lectura(self.tema) + margen
        techo = 8.0 - SEPARACION - margen
        self._lupa_max = escala_de_zoom(centro, float(foco.height) * camara, piso, techo)
        # La banda vertical no protege los laterales. Se mide también el ancho y el descentramiento.
        libre_x = c.ancho_util_de(self.tema) - 2 * abs(float(foco.get_center()[0]) * camara)
        self._lupa_max = min(self._lupa_max, max(1.0, libre_x / max(float(foco.width) * camara, 1e-6)))
        if foco is self._lupa_foco:
            return
        if self._lupa_k > 1.0 + 1e-4:
            foco.scale(self._lupa_k, about_point=foco.get_center())
        else:
            self._lupa_k = 1.0
            self._lupa_t = 0.0
        self._lupa_foco = foco

    def _lupa_espera(self, duracion: float) -> list[Animation]:
        """La pausa del dibujo no congela el cuadro: se acerca al detalle lo que dure la pausa.

        Dura lo que duraba la espera, así la cadena de tiempos de la voz queda intacta (el mismo trato de
        la deriva: el barrido se financia con el silencio que ya había, no con aire nuevo). Cada tramo
        avanza como mucho media vuelta, para que una pausa larga no se gaste el ida y vuelta entero y no
        deje el dibujo acercado hacia el paso siguiente.
        """
        foco = self._lupa_foco
        if foco is None:
            return []
        if self._lupa_t < SEGUNDOS_ZOOM:
            self._lupa_t = min(SEGUNDOS_ZOOM, self._lupa_t + min(duracion, SEGUNDOS_ZOOM / 2))
        objetivo = escala_de_lupa(self._lupa_t, self._lupa_max)
        anims = _lupa_de(foco, objetivo / self._lupa_k, duracion)
        self._lupa_k = objetivo
        return anims

    def _soltar_lupa(self) -> None:
        """Apaga la lupa sin devolver nada a su medida: se usa cuando el dibujo ya no está en pantalla.

        No es lo mismo que ``_desarmar_lupa``: ahí la hoja se queda quieta para el cierre y hay que
        desagrande la para que el rótulo no salga encima de un detalle acercado. Aquí el grupo se va con
        su paso, y encogerlo un instante antes de fundirse sería un salto a la vista.
        """
        self._lupa_foco = None
        self._lupa_k = 1.0
        self._lupa_t = 0.0
        self._lupa_max = 1.0

    def _desarmar_lupa(self) -> None:
        """Devuelve el dibujo a su medida y apaga la lupa: el cierre se escribe sobre la hoja quieta."""
        foco = self._lupa_foco
        if foco is not None and self._lupa_k > 1.0 + 1e-4:
            foco.scale(1.0 / self._lupa_k, about_point=foco.get_center())
        self._soltar_lupa()

    def _portes_de_las_series(self, tope: float) -> dict[int, float]:
        """El porte que comparten los pasos de una serie 3D: el de la vista que deja menos hueco.

        Se mide armando cada dibujo una vez, antes de dibujar el primero: así el cuerpo entra ya con el
        porte que va a conservar y no se reencuadra al pasar a otra vista ni al despiezar. Un cuerpo que
        aparece en un solo paso no se toca. Devuelve ``{paso: escala}`` (el paso empieza en 1).
        """
        if self.receta.partida == "mitades":
            return {}  # en el tablero partido cada dibujo vive en su casillero: no hay serie
        hoja = self.tema.marco == "hoja"
        papel = self.tema.hoja.color if hoja else self.col.panel
        ancho = c.ANCHO_UTIL
        grupos: list[list[tuple[int, Any, float]]] = []
        actual: list[tuple[int, Any, float]] = []
        previo, franja_previa = None, None
        for i, paso in enumerate(self.guion.pasos, 1):
            visual = paso.visual
            if visual is None or getattr(visual, "tipo", None) not in d.TIPOS_DE_CUERPO_3D:
                if len(actual) > 1:
                    grupos.append(actual)
                actual, previo, franja_previa = [], None, None
                continue
            _, centro, alto = self._franja_del_dibujo(paso, tope)
            campos = campos_del_visual(visual)
            franja = (round(centro, 3), round(alto, 3))
            if alto <= 0 or franja != franja_previa or not sigue(previo, campos):
                if len(actual) > 1:
                    grupos.append(actual)
                actual = []
            previo, franja_previa = campos, franja
            if alto <= 0:
                continue
            actual.append((i, visual, alto))
        if len(actual) > 1:
            grupos.append(actual)
        portes: dict[int, float] = {}
        for grupo in grupos:
            escalas = [d.dibujar_visual(v, self.col, ancho, alto, papel).escala_3d for _, v, alto in grupo]
            fija = min(escala for escala in escalas if escala is not None)
            for i, _, _ in grupo:
                portes[i] = fija
        return portes

    def _pasos(self) -> None:
        """La cadena de pasos, como diga la receta de rodaje del molde.

        ``ancla`` deja una sola línea de recuerdo arriba, chica y tenue, y el paso nuevo entra
        grande: se ve de dónde se viene y qué fue lo que cambió. ``pila`` es lo de siempre: cada
        paso se apila bajo el anterior y solo salen por arriba si ya no caben. Un paso "error
        típico" se tacha y no sirve de origen para la transformación siguiente.

        Con ``partida: mitades`` el tablero se parte en dos casilleros fijos y manda ella: el error
        se escribe arriba con su rótulo MITO y la forma correcta abajo con REALIDAD, cada uno en su
        sitio y sin achicarse. El tachado ya no se expulsa: el mito queda a la vista mientras se
        mira la realidad, que es justamente la comparación."""
        receta = self.receta
        # El «✗ 2 de 3» solo tiene sentido si hay racha que contar: un error suelto no es un marcador.
        errores_total = sum(1 for p in self.guion.pasos if p.error) if receta.contador == "errores" else 0
        errores_vistos = 0
        mitades = receta.partida == "mitades"
        tope = getattr(self, "y_inicio_pasos", c.Y_ZONA_SUPERIOR - 0.2)
        if mitades and getattr(self, "datos_fijos", None) is None:
            tope = max(tope, c.Y_ZONA_SUPERIOR + 0.45)
        self.tope_pasos = tope
        portes = self._portes_de_las_series(tope)
        con_dibujo = any(p.visual is not None for p in self.guion.pasos)
        reserva = d.ALTO_DIBUJO + aire_dibujo() if con_dibujo else 0.0
        casilleros = casilleros_de_mitades(tope, c.Y_ZONA_INFERIOR + (reserva if mitades else 0.0))
        vivos: dict[str, Linea | None] = {"arriba": None, "abajo": None}
        rotulos: dict[str, Mobject] = {}
        cajas_mitad: dict[str, RoundedRectangle] = {}
        hubo_error_previo = False
        datos_vivos: Mobject | None = getattr(self, "datos_fijos", None) if mitades else None
        pila: list[Linea] = []
        en_historial: set[int] = set()  # líneas ya achicadas (por id de la ecuación)
        resaltes: list[VGroup] = []
        halos_vivos: list[VGroup] = []  # el resplandor del paso anterior: se va de golpe, no se desvanece
        extras_vivos: list[Mobject] = []  # emojis del paso anterior (salen en el siguiente)
        dibujo_vivo: d.Dibujo | None = getattr(self, "ancla_dibujo", None)  # el dibujo del paso anterior (o del ancla)
        campos_vivos: dict[str, Any] | None = (
            campos_del_visual(getattr(self, "ancla_visual", None)) if dibujo_vivo is not None else None
        )
        franja_viva: tuple[float, float] | None = getattr(self, "ancla_franja", None)
        ultima: Any = None  # última ecuación CORRECTA (origen de la transformación)

        for i, paso in enumerate(self.guion.pasos, 1):
            with self.hablar(paso.voz, f"paso {i}") as tr:
                if self.tabs_gram is not None:
                    c.activar_tab(self.tabs_gram, i)
                if i == 1 and self.panel_gram is not None and self.tema.gramatica.micro:
                    self.play(
                        c.micro_movimiento("contador", self.panel_gram[1][0]),
                        c.micro_movimiento("barra", self.panel_gram[1][1][1]), run_time=0.3,
                    )
                fondo, centro_dibujo, alto_dibujo = self._franja_del_dibujo(paso, tope)
                # El mismo dibujo que el paso anterior, en la misma franja: se queda y cambia lo que muestra.
                campos = campos_del_visual(paso.visual)
                franja = (round(centro_dibujo, 3), round(alto_dibujo, 3))
                misma_franja = franja == franja_viva or (
                    franja_viva is not None
                    and abs(centro_dibujo - franja_viva[0]) < 0.6
                    and abs(alto_dibujo - franja_viva[1]) < 0.6
                )
                continua = (
                    dibujo_vivo is not None
                    and not mitades
                    and alto_dibujo > 0
                    and misma_franja
                    and sigue(campos_vivos, campos)
                )
                previo = dibujo_vivo if continua else None
                # Si el paso trae un dibujo de otro tipo, el anterior se va junto con su entrada (fundido
                # cruzado); si es el mismo tipo con otros números, sale antes para no verse doble.
                salida_antes, salida_con_dibujo = repartir_salida(
                    [FadeOut(dibujo_vivo.mobs)] if dibujo_vivo and not continua else [],
                    cambia_de_tipo(campos_vivos, campos) and alto_dibujo > 0,
                )
                dibujo_vivo = None
                if previo is None:
                    self._soltar_lupa()  # el dibujo se va con su paso: la lupa no se queda apuntando a la nada
                campos_vivos, franja_viva = campos, franja
                if paso.tex is None:  # paso solo hablado
                    self._con_pendientes(*[FadeOut(x) for x in extras_vivos], *salida_antes, run_time=0.5)
                    extras_vivos = []
                    if paso.visual is not None and alto_dibujo > 0:
                        dibujo_vivo = self._trazar_dibujo(
                            paso,
                            centro_dibujo,
                            alto_dibujo,
                            tr,
                            previo=previo,
                            sale=salida_con_dibujo,
                            escala=portes.get(i),
                        )
                    elif ultima is not None:
                        self.play(Indicate(ultima, color=self.col.acento, scale_factor=1.04), run_time=0.6)
                    if dibujo_vivo is not None:
                        self._indicar_partes_del_dibujo(dibujo_vivo, tr, paso.voz, paso=paso)
                    if c.gramatica_activa(self.tema):
                        self.hasta(tr, max(0.0, tr.duration - 0.6))
                        self._cerrar_paso_gramatica(i, paso)
                    self._sostener_dibujo(tr)
                    continue

                terminos_mapa = [m.termino for m in paso.mapa] if self.tema.gramatica.mapa_color else []
                terminos_aislar = list(
                    dict.fromkeys(terminos_mapa + [d for d in paso.destacar if d] + [x for x in paso.cancelar if x])
                )
                eq = c.ecuacion(paso.tex, c.TAM_ECUACION, self.col.formulas,
                                aislar=terminos_aislar).set_z_index(1)
                if eq.height > c.ALTO_MAX_ECUACION:
                    eq.scale_to_fit_height(c.ALTO_MAX_ECUACION)
                nota = self._nota(paso)
                # El emoji va a la derecha de la fila entera (nota + fórmula), centrado en su alto: junto a
                # la nota sola, un emoji más alto que ella se montaba sobre la fórmula de abajo y tapaba
                # sus números («30·000», «= 15000 pesos»). Se le hace espacio a las dos líneas.
                emoji = self._emoji(
                    paso.emoji
                    or ("alerta" if paso.error and not mitades and self.modo_camara != "quieta" else None),
                    0.78,
                )
                ancho_emoji = emoji.width if emoji is not None else 0.0
                hueco = ancho_emoji + c.BUFF_EMOJI if emoji is not None else 0.0
                # El halo (+0.26/lado) y el recuadro van por fuera de la fórmula: se descuentan del
                # ancho útil para que no asomen por el borde (y el emoji quede fuera del resplandor).
                ancho_fila = c.ancho_para_fila(c.ANCHO_UTIL, ancho_emoji)
                for linea_de_texto in (nota, eq):
                    if linea_de_texto is not None and linea_de_texto.width > ancho_fila + 1e-6:
                        linea_de_texto.scale_to_fit_width(ancho_fila)  # nada se sale de la hoja
                nueva = VGroup(*[m for m in (nota, eq) if m is not None]).arrange(DOWN, buff=0.16)

                # —— Dónde cae cada línea ——————————————————————————————————————————
                # En el modo de siempre las anteriores se achican y se tienuen, y si no caben todas
                # salen las más antiguas. Con las dos mitades cada una tiene su casillero fijo: no se
                # achica nada, la que estaba en ese casillero sale y entra la nueva en su mismo sitio.
                salen: list[Linea] = []
                reacomodos_mitades: list[Animation] = []
                caja_mitad_nueva: RoundedRectangle | None = None
                pastilla_mitad_nueva: VGroup | None = None
                marco_seguido_nuevo: VGroup | None = None
                if mitades:
                    mitad = "arriba" if paso.error else "abajo"
                    otra_mitad = "abajo" if mitad == "arriba" else "arriba"
                    dinamico_quieto = self.modo_camara == "quieta"
                    base_casillero = (c.ANCHO_UTIL - 0.72) if dinamico_quieto else ANCHO_CASILLERO
                    ancho_casillero = c.ancho_para_fila(base_casillero, ancho_emoji)
                    paso_con_dibujo = paso.visual is not None and alto_dibujo > 0
                    if dinamico_quieto:
                        if not paso_con_dibujo and vivos[otra_mitad] is None:
                            # 1 sola tarjeta en escena y sin gráfica: grande, proporcional y centrada.
                            alto_pleno = tope - c.Y_ZONA_INFERIOR
                            alto_int_max = alto_pleno * 0.40
                            if nueva.width > 0 and nueva.height > 0:
                                factor_solo = min(
                                    1.48,
                                    (ancho_casillero * 0.90) / nueva.width,
                                    alto_int_max / nueva.height,
                                )
                                if factor_solo > 1.02:
                                    nueva.scale(factor_solo)
                            if nueva.width > ancho_casillero:
                                nueva.scale_to_fit_width(ancho_casillero)
                            if nueva.height > alto_int_max:
                                nueva.scale_to_fit_height(alto_int_max)
                            alto_caja_act = max(1.75, nueva.height + 0.92)
                            y_caja_act = (tope + c.Y_ZONA_INFERIOR) / 2
                            y_linea = y_caja_act - 0.08
                            y_rotulo = y_caja_act + alto_caja_act / 2
                            caja_mitad_nueva, pastilla_mitad_nueva = self._decorar_mitad(
                                mitad == "arriba", y_caja_act, alto_caja_act
                            )
                        else:
                            # 2 tarjetas (MITO rojo arriba vs REALIDAD verde abajo):
                            # - Sin gráfica: ocupan el 100 % del alto vertical útil con tipografía grande.
                            # - Con gráfica: se compactan con proporción armónica sobre el panel del dibujo.
                            tope_u = tope - 0.24
                            if not paso_con_dibujo:
                                piso_u = c.Y_ZONA_INFERIOR + 0.12
                                brecha = 0.50
                            else:
                                techo_dib = centro_dibujo + alto_dibujo / 2
                                piso_u = max(c.Y_ZONA_INFERIOR + reserva, techo_dib + 0.20)
                                brecha = 0.34
                            alto_util = max(2.3, tope_u - piso_u)
                            alto_cajas = max(1.9, alto_util - brecha)
                            h_arr = alto_cajas * 0.44
                            h_aba = alto_cajas * 0.56
                            y_c_arr = tope_u - h_arr / 2
                            y_c_aba = piso_u + h_aba / 2
                            geometrias = {
                                "arriba": (y_c_arr, h_arr, 1.32 if not paso_con_dibujo else 1.12),
                                "abajo": (y_c_aba, h_aba, 1.46 if not paso_con_dibujo else 1.24),
                            }

                            y_caja_act, alto_caja_act, tope_esc = geometrias[mitad]
                            pad_v = 0.64 if not paso_con_dibujo else 0.46
                            alto_int = max(0.62, alto_caja_act - pad_v)
                            if nueva.width > 0 and nueva.height > 0:
                                factor_p = min(
                                    tope_esc,
                                    (ancho_casillero * 0.88) / nueva.width,
                                    alto_int / nueva.height,
                                )
                                if factor_p > 1.02:
                                    nueva.scale(factor_p)
                            if nueva.width > ancho_casillero:
                                nueva.scale_to_fit_width(ancho_casillero)
                            if nueva.height > alto_int:
                                nueva.scale_to_fit_height(alto_int)
                            y_linea = y_caja_act - 0.07
                            y_rotulo = y_caja_act + alto_caja_act / 2
                            caja_mitad_nueva, pastilla_mitad_nueva = self._decorar_mitad(
                                mitad == "arriba", y_caja_act, alto_caja_act
                            )

                            otra_viva = vivos[otra_mitad]
                            if otra_viva is not None:
                                y_c_otra, h_otra, _ = geometrias[otra_mitad]
                                alto_int_otra = max(0.58, h_otra - pad_v)
                                destino_otra = VGroup(*[m.copy() for m in otra_viva.mobs])
                                if destino_otra.width > 0 and destino_otra.height > 0:
                                    f_otra = min(
                                        ancho_casillero / destino_otra.width,
                                        alto_int_otra / destino_otra.height,
                                    )
                                    if f_otra < 0.995 or (not paso_con_dibujo and f_otra > 1.03):
                                        destino_otra.scale(min(f_otra, 1.25))
                                destino_otra.move_to([0, y_c_otra - 0.07, 0])
                                reacomodos_mitades += [
                                    m.animate.become(dm) for m, dm in zip(otra_viva.mobs, destino_otra, strict=True)
                                ]
                                caja_otra_dest, pill_otra_dest = self._decorar_mitad(
                                    otra_mitad == "arriba", y_c_otra, h_otra
                                )
                                if otra_mitad in cajas_mitad:
                                    reacomodos_mitades.append(cajas_mitad[otra_mitad].animate.become(caja_otra_dest))
                                if otra_mitad in rotulos:
                                    reacomodos_mitades.append(rotulos[otra_mitad].animate.become(pill_otra_dest))

                        if mitad in cajas_mitad and caja_mitad_nueva is not None:
                            reacomodos_mitades.append(cajas_mitad[mitad].animate.become(caja_mitad_nueva))
                        if mitad in rotulos and pastilla_mitad_nueva is not None:
                            reacomodos_mitades.append(rotulos[mitad].animate.become(pastilla_mitad_nueva))
                    else:
                        y_rotulo, y_linea, alto_max = casilleros[mitad]
                        if nueva.width > ancho_casillero:
                            nueva.scale_to_fit_width(ancho_casillero)
                        if nueva.height > alto_max:
                            nueva.scale_to_fit_height(alto_max)
                    nueva.move_to([0, y_linea, 0])
                    vieja = vivos[mitad]
                    if vieja is not None:
                        vivos[mitad] = None
                        pila.remove(vieja)
                        salen.append(vieja)
                else:
                    if receta.pasos == "ancla":
                        # Una sola línea de recuerdo (de dónde viene la transformación); el resto fuera.
                        for vieja in olvida_en_ancla(pila, ultima):
                            pila.remove(vieja)
                            salen.append(vieja)
                    alto_zona = tope - fondo
                    quieta_seguida = self.modo_camara == "quieta"
                    paso_con_dibujo_seg = paso.visual is not None and alto_dibujo > 0
                    rol_seguido = (
                        "error"
                        if paso.error
                        else "correcto"
                        if hubo_error_previo
                        else "foco"
                        if not paso_con_dibujo_seg
                        else ""
                    )
                    lleva_marco_seg = bool(quieta_seguida and rol_seguido)
                    ancho_util_seg = min(ancho_fila, c.ANCHO_UTIL - 0.72) if lleva_marco_seg else ancho_fila
                    if nueva.width > ancho_util_seg:
                        nueva.scale_to_fit_width(ancho_util_seg)
                    if nueva.width > 0 and nueva.height > 0:
                        if not paso_con_dibujo_seg and len(pila) <= 2:
                            tope_escala = (1.46, 1.28, 1.16)[len(pila)]
                            factor_libre = min(
                                tope_escala,
                                (ancho_util_seg * 0.88) / nueva.width,
                                (alto_zona * 0.44) / nueva.height,
                            )
                            if factor_libre > 1.02:
                                nueva.scale(factor_libre)
                        elif paso_con_dibujo_seg and len(pila) <= 1:
                            factor_con_dib = min(
                                1.22,
                                (ancho_util_seg * 0.82) / nueva.width,
                                (alto_zona * 0.48) / nueva.height,
                            )
                            if factor_con_dib > 1.03:
                                nueva.scale(factor_con_dib)
                    buff_col = 0.56 if (lleva_marco_seg and rol_seguido in ("error", "correcto")) else 0.42 if lleva_marco_seg else 0.34
                    margen_marco_v = 0.95 if lleva_marco_seg and not paso_con_dibujo_seg else 0.58 if lleva_marco_seg else 0.0
                    alto_disp_col = max(1.1, alto_zona - margen_marco_v)
                    while True:
                        destinos = []
                        for linea in pila:
                            destinos.append(
                                c.linea_de_historial(linea.mobs, ya_reducida=id(linea.eq) in en_historial)
                            )
                        columna = VGroup(*destinos, nueva).arrange(DOWN, buff=buff_col)
                        if columna.height <= alto_disp_col or not pila:
                            break
                        salen.append(pila.pop(0))
                    if columna.height > alto_disp_col:
                        columna.scale_to_fit_height(alto_disp_col)
                    columna.move_to([0, (tope + fondo) / 2, 0])  # pizarra centrada
                    if lleva_marco_seg:
                        etiq_seg = (
                            (f"✗  ERROR {errores_vistos + 1}/{errores_total}" if errores_total else "✗  ERROR")
                            if rol_seguido == "error"
                            else "✓  CORRECTO"
                            if rol_seguido == "correcto"
                            else None
                        )
                        marco_seguido_nuevo = self._decorar_paso_seguido(
                            nueva, rol=rol_seguido, etiqueta=etiq_seg, compacto=paso_con_dibujo_seg
                        )
                if emoji is not None:  # la fila [nota o fórmula + emoji] queda centrada
                    nueva.shift(LEFT * hueco / 2)
                    emoji.next_to(nueva, RIGHT, buff=c.BUFF_EMOJI)  # fuera del resplandor, no encima

                # El halo se apaga de golpe: la línea a la que pertenece sube y se achica en esta misma
                # animación, y un halo que se desvanece se quedaría flotando en el sitio viejo.
                if halos_vivos:
                    self.remove(*halos_vivos)
                    halos_vivos = []
                previas: list[Animation] = (
                    [FadeOut(r) for r in resaltes]
                    + [FadeOut(x) for x in extras_vivos]
                    + salida_antes
                    + reacomodos_mitades
                )
                resaltes, extras_vivos = [], []
                if mitades and datos_vivos is not None:
                    # La cámara vive encima de un casillero: los datos fijos asomarían cortados por
                    # el borde, y cada casillero ya trae su nota con lo que se usa.
                    previas.append(FadeOut(datos_vivos))
                    datos_vivos = None
                titulo = getattr(self, "titulo", None)
                if mitades and titulo is not None and not self._titulo_oculto and titulo in self.mobjects:
                    # Lo mismo el título: la toma del casillero de arriba lo dejaba gigante y cortado
                    # por los dos lados («O DEL DOBLE DESC»). Vuelve con el resultado, en el plano.
                    previas.append(FadeOut(titulo))
                    self._titulo_oculto = True
                for linea in salen:
                    previas += [FadeOut(m, shift=UP * 0.5) for m in linea.mobs]
                if not mitades:
                    for linea, destino in zip(pila, destinos, strict=True):
                        previas += [m.animate.become(d) for m, d in zip(linea.mobs, destino, strict=True)]
                        en_historial.add(id(linea.eq))
                    previas += self._tomar_aire()
                self._con_pendientes(*previas, run_time=0.45)

                # Si comparte términos con la última ecuación correcta, esos términos "viajan".
                fuente = None
                if ultima is not None and paso.transformar and not paso.error:
                    if mitades:
                        fuente = ultima.copy().set_fill(opacity=1)  # viaja dentro del mismo casillero
                    else:
                        pos = next((k for k, ln in enumerate(pila) if ln.eq is ultima), None)
                        if pos is not None:
                            fuente = destinos[pos][pila[pos].mobs.index(ultima)].copy().set_fill(opacity=1)
                        else:
                            fuente = ultima.copy().set_fill(opacity=1)
                mapa = c.coincidencias(fuente, eq) if fuente is not None else None
                aparecer: list[Animation] = []
                if nota is not None:
                    aparecer.append(Write(nota) if self.plumon else FadeIn(nota, shift=DOWN * 0.1))
                if mapa is not None:
                    aparecer.append(TransformMatchingTex(fuente, eq, key_map=mapa))
                else:
                    aparecer.append(Write(eq))
                if mitades:
                    if mitad not in cajas_mitad and caja_mitad_nueva is not None:
                        cajas_mitad[mitad] = caja_mitad_nueva
                        aparecer.insert(0, FadeIn(caja_mitad_nueva, scale=0.98))
                    rotulo = rotulos.get(mitad)
                    if rotulo is None:  # el rótulo/pastilla del casillero llega con su primera línea
                        if pastilla_mitad_nueva is not None:
                            rotulo = pastilla_mitad_nueva
                        else:
                            arriba = mitad == "arriba"
                            rotulo = c.texto(
                                "MITO" if arriba else "REALIDAD",
                                c.TAM_ETIQUETA + 2,
                                ULTRABOLD,
                                self.col.error if arriba else self.col.exito,
                            ).move_to([0, y_rotulo, 0])
                        rotulos[mitad] = rotulo
                        aparecer.append(FadeIn(rotulo, shift=DOWN * 0.08))
                    aparecer += self._toma_de_casillero(eq)
                else:
                    if marco_seguido_nuevo is not None:
                        aparecer.insert(0, FadeIn(marco_seguido_nuevo, scale=0.98))
                    aparecer += self._acercar_al_paso(eq)  # el golpe de cámara entra con la fórmula
                if paso.resaltar_cambio and fuente is not None and mapa is not None:
                    # Lo que se cancela o se va se tacha sobre la fórmula anterior antes de viajar.
                    tachas = VGroup(*[c.tacha_de(m, self.col.error) for m in c.terminos_nuevos(eq, fuente)])
                    if len(tachas):
                        self.add(fuente)
                        self.play(LaggedStart(*[Create(t) for t in tachas], lag_ratio=0.2), run_time=0.4)
                        aparecer.append(FadeOut(tachas))
                # El dibujo que demuestra va ANTES que su fórmula: primero se ve (caben 8 cubos) y la
                # fórmula llega como resumen de lo que ya se vio. El rótulo del paso sí entra primero.
                demuestra_primero = (
                    paso.visual is not None and paso.visual.tipo in DIBUJOS_QUE_DEMUESTRAN and alto_dibujo > 0
                )
                if demuestra_primero:
                    if nota is not None:
                        self.play(aparecer.pop(0), run_time=0.6)
                    dibujo_vivo = self._trazar_dibujo(
                        paso,
                        centro_dibujo,
                        alto_dibujo,
                        tr,
                        previo=previo,
                        sale=salida_con_dibujo,
                        escala=portes.get(i),
                    )
                self.play(*aparecer, run_time=float(np.clip(tr.duration * 0.45, 0.8, 1.6)))
                completa_desde = self.renderer.time  # desde acá la fórmula ya está completa en pantalla
                if self.tema.gramatica.mapa_color and paso.mapa:
                    conceptos = c.mapa_de_color(eq, paso.mapa, self.tema.gramatica.paleta(self.col))
                    self.play(FadeIn(conceptos), run_time=0.4)
                    extras_vivos.append(conceptos)
                halos = self._halos_del_paso(paso, eq, fuente if mapa is not None else None)
                if halos is not None:
                    self.play(FadeIn(halos, scale=1.08), run_time=0.4)
                    halos_vivos.append(halos)
                if paso.visual is not None and alto_dibujo > 0 and not demuestra_primero:
                    dibujo_vivo = self._trazar_dibujo(
                        paso,
                        centro_dibujo,
                        alto_dibujo,
                        tr,
                        previo=previo,
                        sale=salida_con_dibujo,
                        escala=portes.get(i),
                    )

                linea_nueva = Linea(mobs=list(nueva), eq=eq)
                if emoji is not None:
                    extras_vivos.append(emoji)
                if marco_seguido_nuevo is not None:
                    extras_vivos.append(marco_seguido_nuevo)

                es_cuaderno = getattr(self.op, "tema_clave", "") == "cuaderno_del_profe"
                if es_cuaderno:
                    # Resaltador de baja opacidad detrás del dato clave sin alterar el trazo negro #000000
                    marcos = VGroup(
                        *[
                            SurroundingRectangle(
                                VGroup(*ps),
                                color=self.col.acento,
                                buff=0.09,
                                corner_radius=0.08,
                                stroke_width=0,
                                fill_color=self.col.acento,
                                fill_opacity=0.22,
                            ).set_z_index(-0.5)
                            for ps in (c.partes_por_tex(eq, d) for d in paso.destacar)
                            if ps
                        ]
                    )
                else:
                    marcos = VGroup(
                        *[
                            SurroundingRectangle(
                                VGroup(*ps), color=self.col.acento, buff=0.09, corner_radius=0.1, stroke_width=5
                            )
                            for ps in (c.partes_por_tex(eq, d) for d in paso.destacar)
                            if ps
                        ]
                    )
                hizo_toma = False
                if len(marcos):
                    self.play(FadeIn(marcos) if es_cuaderno else Create(marcos), run_time=0.4)
                    # Un paso con dibujo ya se gasta la voz dibujando: ahí no cabe una toma más.
                    if (
                        receta.primer_plano == "destacar"
                        and paso.visual is None
                    ):
                        self._primer_plano_de(marcos)
                        hizo_toma = True

                if not paso.error and i > 1 and not (self.tabs_gram is not None and self.tema.gramatica.micro):
                    self._registrar_sfx("cambio_paso")

                if paso.error or (i == 1 and getattr(self.guion, "tachado_error", False)):
                    es_mito_pizarra = getattr(self.op, "tema_clave", "") == "pizarra_cuadriculada"
                    rayas_paso = _animar_cancelacion_en_voz(
                        self, tr, eq, _color_cancelacion(self.col), paso.cancelar or None
                    )
                    linea_nueva.mobs.extend(rayas_paso)
                    t_x = max(tr.duration * 0.45, (self.renderer.time - tr.start_t) + 0.35)
                    t_neg = _primer_momento(self, tr, ("incorrecto", "falso", "jamás", "nunca", "no está bien", "error"))
                    if t_neg is not None and t_neg > (self.renderer.time - tr.start_t):
                        t_x = max(t_x, t_neg)
                    self.hasta(tr, min(t_x, max(0.0, tr.duration - 0.8)))
                    es_fatal = bool(errores_total >= 3 and (errores_vistos + 1) == errores_total)
                    self._registrar_sfx("error_fatal" if es_fatal else "alerta_error")
                    cruz = c.tachado(eq, "#EF4444" if es_mito_pizarra else self.col.error)
                    self.play(Create(cruz), run_time=0.26 if es_mito_pizarra else 0.45)
                    if not hizo_toma and receta.primer_plano == "destacar" and paso.visual is None:
                        self._primer_plano_de(cruz, tiempo_sostener=0.45)
                        hizo_toma = True
                    if not hizo_toma and not es_mito_pizarra:
                        # L40: vibración muy sutil solo en el componente tachado, sin sacudir la escena
                        temblor = {"scale_value": 1.025, "rotation_angle": 0.006 * TAU}
                        animaciones: list[Animation] = [Wiggle(eq, **temblor), Wiggle(cruz, **temblor)]
                        if emoji is not None:
                            animaciones.append(self._rebote(emoji))
                        self.play(*animaciones, run_time=0.7)
                    linea_nueva.mobs.append(cruz)
                    if errores_total:
                        errores_vistos += 1
                        self._chip_de_errores(errores_vistos, errores_total)
                    hubo_error_previo = True
                else:
                    if paso.cancelar:
                        rayas_paso = _animar_cancelacion_en_voz(
                            self,
                            tr,
                            eq,
                            _color_cancelacion(self.col),
                            paso.cancelar,
                            t_fallback=tr.duration * 0.4,
                        )
                        linea_nueva.mobs.extend(rayas_paso)
                    self._chip_de_errores(None, 0)  # se cortó la racha: el rincón vuelve a la materia
                    if emoji is not None:
                        self.play(self._rebote(emoji))

                if dibujo_vivo is not None or (eq is not None and paso is not None):
                    self._indicar_partes_del_dibujo(dibujo_vivo, tr, paso.voz, eq=eq, paso=paso)

                error_sale = bool(paso.error and receta.error == "sale" and not mitades)
                # El recuadro, la ✗ y el temblor se dibujan sobre la fórmula ya escrita: no reinician
                # la lectura. Si además la línea tachada sale antes de que termine la voz, leer termina ahí.
                sale_antes = tr.start_t + max(0.0, tr.duration - 0.7) if error_sale else None
                if paso.tex:
                    self._da_lectura(tr, completa_desde, sale_antes, tex=paso.tex)
                if error_sale:
                    # Un error ya mostrado y tachado no tiene por qué seguir estorbando el video. En
                    # las dos mitades el mito se queda: sin él a la vista no hay con qué comparar.
                    self.hasta(tr, max(0.0, tr.duration - 0.7))
                    bolsa = list(linea_nueva.mobs) + ([marcos] if len(marcos) else [])
                    if marco_seguido_nuevo is not None and marco_seguido_nuevo in extras_vivos:
                        extras_vivos.remove(marco_seguido_nuevo)
                        bolsa.append(marco_seguido_nuevo)
                    self.play(*[FadeOut(m, shift=DOWN * 0.35) for m in bolsa], run_time=0.5)
                else:
                    pila.append(linea_nueva)
                    if mitades:
                        vivos[mitad] = linea_nueva
                    if len(marcos):
                        resaltes.append(marcos)
                    if not paso.error:
                        ultima = eq
                if c.gramatica_activa(self.tema):
                    self.hasta(tr, max(0.0, tr.duration - 0.6))
                    self._cerrar_paso_gramatica(i, paso)
                self._sostener_dibujo(tr)

        self.pila, self.resaltes, self.ultima = pila, resaltes + halos_vivos, ultima
        if self._chip_vivo is not None:
            self._pendientes.append(FadeOut(self._chip_vivo))
            self._chip_vivo = None
            materia = self.cabecera[1] if len(self.cabecera) > 1 else None
            if materia is not None:
                self._pendientes.append(FadeIn(materia))
        self._pendientes += [FadeOut(x) for x in extras_vivos]
        self._pendientes += [FadeOut(cj) for cj in cajas_mitad.values()]
        self._pendientes += [FadeOut(r) for r in rotulos.values()]  # el tablero se despeja entero
        if dibujo_vivo is not None:
            self._pendientes.append(FadeOut(dibujo_vivo.mobs))

    def _nota_tapa(self, ancho: float, alto: float, papel: str, centro: np.ndarray) -> VGroup:
        """La tapa como nota adherida: un punto más de color que el fondo, borde fino y esquina doblada.

        Del color exacto del fondo no sirve: en la hoja era un hueco blanco que borraba la rejilla y
        en la pizarra una tabla sin filo. El pliegue se dibujó encima, no recortado: la nota sigue
        tapando el número hasta que la voz llega a él.
        """
        cuerpo = tono_de_tapa(papel, self.col.acento, PROPORCION_TONO_TAPA)
        filo = tono_de_tapa(cuerpo, "#000000", PROPORCION_PLIEGUE)
        nota = RoundedRectangle(corner_radius=0.12, width=ancho, height=alto)
        nota.set_fill(cuerpo, 1.0).set_stroke(filo, 2)
        plegue = (
            Polygon(
                [ancho / 2 - ALTO_PLEGUE, -alto / 2 + 0.07, 0],
                [ancho / 2 - 0.07, -alto / 2 + ALTO_PLEGUE, 0],
                [ancho / 2 - ALTO_PLEGUE, -alto / 2 + ALTO_PLEGUE, 0],
            )
            .set_fill(filo, 1.0)
            .set_stroke(filo, 0)
        )
        return VGroup(nota, plegue).move_to(centro).set_z_index(2)

    def _conclusion(self) -> None:
        """Resultado con conclusión en texto (dato, mito, error): la fórmula, si la hay, va arriba."""
        self._desarmar_lupa()  # el cierre se escribe sobre la hoja quieta, no sobre un detalle acercado
        self._con_conclusion = True
        r = self.guion.resultado
        cabeza, caja, eq, parrafo, cuerpo = _partes_resultado(r, self.tema)
        grupo = VGroup(cabeza, VGroup(caja, cuerpo))
        grupo.move_to([0, (self.tope_pasos + c.Y_ZONA_INFERIOR) / 2 + 0.3, 0])
        emoji = self._emoji(r.emoji, 1.0)
        if emoji is not None:
            self._pegar_en_esquina(emoji, caja, giro=-0.2)
        salen: list[Mobject] = [*self.resaltes]
        if hasattr(self, "datos_fijos") and self.datos_fijos is not None:
            salen.append(self.datos_fijos)
        for linea in self.pila:
            salen += [m for m in linea.mobs if m is not self.ultima]
        with self.hablar(r.voz, "resultado") as tr:
            mapa = c.coincidencias(self.ultima, eq) if (self.ultima is not None and eq is not None) else None
            if mapa is not None:
                aparecer = [TransformMatchingTex(self.ultima, eq, key_map=mapa)]
            else:
                aparecer = ([Write(eq)] if eq is not None else []) + (
                    [FadeOut(self.ultima)] if self.ultima is not None else []
                )
            if aparecer or salen:
                self._con_pendientes(*[FadeOut(m) for m in salen], *self._tomar_aire(), *aparecer, run_time=0.9)
            visible = Group(caja, *([emoji] if emoji is not None else []))
            entero = 2 * max(abs(visible.get_left()[0]), abs(visible.get_right()[0])) + 2 * HOLGURA_ANCHO
            entero = min(1.0, entero / self.ancho_cuadro)
            escala = max(entero, escala_del_resultado(self._camara_escala, self.modo_camara))
            objetivo = self._encajar_en_el_cuadro(Group(grupo, *([emoji] if emoji is not None else [])), escala)
            golpe = self._animaciones_camara(
                objetivo,
                escala,
                run_time=0.55,
                pico=max(entero, pico_del_golpe(self.paisaje, self.ancho_cuadro, self.modo_camara)),
            )
            self.play(
                FadeIn(caja),
                Create(cabeza[0]),
                FadeIn(cabeza[1], shift=UP * 0.1),
                FadeIn(parrafo, shift=UP * 0.1),
                *golpe,
                run_time=0.6,
            )
            completa_desde = self.renderer.time
            self.play(
                Circumscribe(VGroup(caja, cuerpo), color=self.col.acento, fade_out=True, time_width=0.5),
                run_time=1.0,
            )
            if r.destello:
                self.play(*self._destello(caja), run_time=0.7)
            if emoji is not None:
                self.play(self._rebote(emoji))
            self._da_lectura(tr, completa_desde, tex=r.tex)
            if getattr(self.op, "tema_clave", "") == "consola_pasos" and not self.guion.resumen:
                # Retención estática de 2 segundos en la regla de oro / resultado final
                self.wait(2.0)
        self.bloque_resultado = (
            VGroup(cabeza, caja, cuerpo) if emoji is None else Group(cabeza, caja, cuerpo, emoji)
        )

    def _encajar_en_el_cuadro(self, bloque: Mobject, escala: float) -> float:
        """Deja el bloque entero entre el subtítulo y el techo, ya con la cámara acercada.

        Mide en pantalla (lo que ve el celular): si no cabe se achica; si la cámara no puede ir más
        allá del fondo, se corre el bloque. Devuelve el ``objetivo_y`` para la cámara.
        """
        from .didactica import SEPARACION, piso_de_lectura

        margen = 0.1  # el pico del golpe y la deriva «en mano» se mueven un poco
        piso = piso_de_lectura(self.tema) + margen
        techo = 8.0 - SEPARACION - margen
        quieta = self.modo_camara == "quieta"
        if quieta:
            s, cy = self.camera.frame.width / self.ancho_cuadro, float(self.camera.frame.get_center()[1])
        else:
            minima = ESCALAS.get(self.modo_camara, ESCALAS["suave"])["minima"]
            s, _, _ = encuadre(0.0, escala, self.paisaje, self.alto_cuadro, self.ancho_cuadro, minima)
        k = 1.0 / s
        if bloque.height * k > techo - piso:
            bloque.scale((techo - piso) / (bloque.height * k))
        if not quieta:
            arriba, abajo = bloque.get_top()[1], bloque.get_bottom()[1]
            deseado = min(max(bloque.get_center()[1], arriba - techo / k), abajo - piso / k)
            s, _, cy = encuadre(deseado, escala, self.paisaje, self.alto_cuadro, self.ancho_cuadro, minima)
            k = 1.0 / s
        abajo_pantalla = (bloque.get_bottom()[1] - cy) * k
        arriba_pantalla = (bloque.get_top()[1] - cy) * k
        if abajo_pantalla < piso:
            bloque.shift(UP * (piso - abajo_pantalla) / k)
        elif arriba_pantalla > techo:
            bloque.shift(DOWN * (arriba_pantalla - techo) / k)
        return cy

    def _dibujo_del_resultado(self, r: Any, grupo: VGroup, papel: str) -> d.Dibujo | None:
        """La figura del resultado, en la banda que queda bajo su caja; None si no hay sitio.

        La caja sube para dejársela: plantar el dibujo sobre la zona sin correrla lo montaría encima de
        la fórmula, y dejarla centrada lo cortaría contra el subtítulo.
        """
        if r.visual is None:
            return None
        # La banda se calcula con la cámara más cerrada que el resultado puede alcanzar. Si al final
        # queda más abierta, abajo sobra papel; al revés, el subtítulo se comería el dibujo.
        escala = escala_del_resultado(self._camara_escala, self.modo_camara)
        centro_caja, (centro, alto) = reparto_del_resultado(
            self.paisaje,
            self.alto_cuadro,
            escala,
            alto_caja=grupo.height,
            techo_zona=self.tope_pasos + 0.3,
            piso_zona=c.Y_ZONA_INFERIOR,
            aire=aire_dibujo(),
        )
        if alto <= 0:
            return None
        grupo.move_to([0, centro_caja, 0])
        ancho = c.ANCHO_UTIL
        dibujo = d.dibujar_visual(r.visual, self.col, ancho, alto, papel, mecanica=self.mecanica)
        dibujo.place(0, centro)
        c.ajustar_a_zona(dibujo.mobs, alto=alto, ancho=ancho, centro_y=centro)
        if self.tema.marco != "hoja":  # en la pizarra el dibujo entra con su tarjeta, como los pasos
            tarjeta = (
                RoundedRectangle(corner_radius=0.28, width=ancho, height=alto)
                .set_fill(papel, 0.94)
                .set_stroke(self.col.borde, 2.5)
                .set_z_index(c.CAPA_CAJA)
                .move_to([0, centro, 0])
            )
            # Al fondo del grupo: el dibujo se agrega entero a la escena y una tarjeta puesta al final
            # quedaría pintada encima, tapándolo al 94 %.
            dibujo.mobs.add_to_back(tarjeta)
        return dibujo

    def _resultado(self) -> None:
        r = self.guion.resultado
        if r.texto:
            self._conclusion()
            return
        eq = c.ecuacion(r.tex, c.TAM_RESULTADO, self.col.formulas, ancho_max=c.ANCHO_UTIL - 1.0).set_z_index(
            1
        )
        es_cuaderno = getattr(self.op, "tema_clave", "") == "cuaderno_del_profe"
        caja = RoundedRectangle(corner_radius=0.22, width=eq.width + 0.9, height=eq.height + 0.7)
        if es_cuaderno:
            # Resaltador de fondo de baja opacidad detrás del resultado clave sin alterar el trazo negro #000000
            caja.set_fill(self.col.acento, 0.22).set_stroke(width=0).set_z_index(0)
        else:
            caja.set_fill(self.col.acento, 0.12).set_stroke(self.col.acento, 5)
        eq.move_to(caja)
        cabeza = VGroup(
            c.visto(self.col.exito), c.texto("RESULTADO", c.TAM_ETIQUETA + 2, ULTRABOLD, self.col.exito)
        )
        cabeza.arrange(RIGHT, buff=0.2)
        grupo = VGroup(cabeza, VGroup(caja, eq)).arrange(DOWN, buff=0.32)
        grupo.move_to([0, (self.tope_pasos + c.Y_ZONA_INFERIOR) / 2 + 0.3, 0])
        papel = self.tema.hoja.color if self.tema.marco == "hoja" else self.col.panel
        self.dibujo_resultado = self._dibujo_del_resultado(r, grupo, papel)
        emoji = self._emoji(r.emoji, 1.0)
        if emoji is not None:  # como sticker pegado en la esquina del recuadro
            self._pegar_en_esquina(emoji, caja, giro=-0.2)
        # La tapa (``tapar_resultado: tapada``): una nota pegada baja sobre la caja y se levanta cuando
        # la voz llega al número. En la hoja es papel sobre papel (se ve la letra desaparecer); en la
        # pizarra es una tarjeta del color del panel.
        barra = (
            self._nota_tapa(caja.width + 0.34, caja.height + 0.34, papel, caja.get_center() + UP * 1.15)
            if self.receta.tapar_resultado == "tapada"
            else None
        )

        salen: list[Mobject] = [*self.resaltes]
        if hasattr(self, "datos_fijos") and self.datos_fijos is not None:
            salen.append(self.datos_fijos)
        for linea in self.pila:
            salen += [m for m in linea.mobs]
        if self.ultima is not None and self.ultima not in salen:
            salen.append(self.ultima)
        with self.hablar(r.voz, "resultado") as tr:
            if salen:
                self._con_pendientes(*[FadeOut(m) for m in salen], *self._tomar_aire(), run_time=0.35)
            aparecer = [FadeIn(caja), Write(eq)]
            if self.dibujo_resultado is not None:
                # La figura llega con la respuesta: la voz afirma sobre ella, no sobre la fórmula suelta.
                aparecer.append(FadeIn(self.dibujo_resultado.mobs, shift=UP * 0.1))
            if barra is not None:
                self.add(barra)
                aparecer.append(barra.animate.move_to(caja))
            if self._titulo_oculto:  # las mitades lo apagaron: el resultado se lee con su título
                aparecer.append(FadeIn(self.titulo))
                self._titulo_oculto = False
            self._registrar_sfx("revelacion_resultado")
            self.play(*aparecer, run_time=0.6)
            # La cámara entra al resultado, pero nunca tanto como para cortar el recuadro ni su sticker.
            visible = Group(caja, *([emoji] if emoji is not None else []))
            if self.dibujo_resultado is not None:
                visible.add(self.dibujo_resultado.mobs)
            entero = (2 * max(abs(visible.get_left()[0]), abs(visible.get_right()[0])) + 2 * HOLGURA_ANCHO)
            entero = min(1.0, entero / self.ancho_cuadro)
            escala = max(entero, escala_del_resultado(self._camara_escala, self.modo_camara))
            objetivo = float(grupo.get_center()[1])
            if self.dibujo_resultado is not None:
                # Con dibujo el bloque es alto: se encaja entero entre el subtítulo y el techo, y la cámara
                # va al centro de ese bloque, no al de la caja (si no, la figura se queda colgando abajo).
                bloque = Group(grupo, self.dibujo_resultado.mobs, *([barra] if barra is not None else []))
                objetivo = self._encajar_en_el_cuadro(bloque, escala)
            golpe = self._animaciones_camara(
                objetivo,
                escala,
                run_time=0.55,
                pico=max(entero, pico_del_golpe(self.paisaje, self.ancho_cuadro, self.modo_camara)),
            )
            self.play(
                Create(cabeza[0]),
                FadeIn(cabeza[1], shift=UP * 0.1),
                *golpe,
                run_time=0.45,
            )
            if barra is not None:
                self.hasta(tr, momento_del_destape(tr.duration))
                self.play(FadeOut(barra, shift=UP * 0.55), run_time=0.45)
            completa_desde = self.renderer.time  # destapado y sin movimiento: acá empieza a leerse
            self.play(
                Circumscribe(VGroup(caja, eq), color=self.col.acento, fade_out=True, time_width=0.5),
                run_time=1.0,
            )
            if r.destello:
                self.play(*self._destello(caja), run_time=0.7)
            if emoji is not None:
                self.play(self._rebote(emoji))
            self._da_lectura(tr, completa_desde, tex=r.tex)
            if getattr(self.op, "tema_clave", "") == "consola_pasos" and not self.guion.resumen:
                # Retención estática de 2 segundos en la regla de oro / resultado final
                self.wait(2.0)
        # Sin emoji, el mismo grupo vectorial de siempre (idéntico al estilo original)
        base = VGroup(cabeza, caja, eq) if emoji is None else Group(cabeza, caja, eq, emoji)
        # El dibujo es parte del bloque: lo que se ancle debajo (la verificación) tiene que caer bajo él.
        self.bloque_resultado = base if self.dibujo_resultado is None else Group(base, self.dibujo_resultado.mobs)

    def _verificacion(self) -> None:
        v = self.guion.verificacion
        etiqueta = c.texto("¿TIENE SENTIDO?", c.TAM_ETIQUETA, ULTRABOLD, self.color_materia)
        cuerpo = c.parrafo(v.texto, 30, MEDIUM, self.col.texto, ancho_max=c.ANCHO_UTIL - 0.3)
        bloque = VGroup(etiqueta, cuerpo).arrange(DOWN, buff=0.2)
        bloque.next_to(self.bloque_resultado, DOWN, buff=0.55)
        # Bajo una conclusión larga o un resultado con su figura no cabe la toma de siempre: se achican
        # las dos juntas.
        if self._con_conclusion or self.dibujo_resultado is not None:
            self._verificacion_bajo_resultado_grande(v, etiqueta, bloque)
            return
        subir = max(0.0, Y_SOBRE_SUBTITULOS - bloque.get_bottom()[1])
        emoji = self._emoji(v.emoji, 0.6)
        with self.hablar(v.voz_final, "verificación"):
            animaciones = [FadeIn(bloque.shift(UP * subir), shift=UP * 0.15)]
            if subir:
                animaciones.append(self.bloque_resultado.animate.shift(UP * subir))
            self.play(*animaciones, run_time=0.5)
            if emoji is not None:
                emoji.next_to(etiqueta, RIGHT, buff=0.15)
                self.play(self._rebote(emoji))
            if getattr(self.op, "tema_clave", "") == "pizarra_acrilica":
                self.wait(2.0)

    def _verificacion_bajo_resultado_grande(self, v: Bloque, etiqueta: Mobject, bloque: Mobject) -> None:
        """La verificación bajo un resultado que ocupa media hoja (conclusión en texto o con su figura):
        las dos caben entre el techo de la zona de trabajo (bajo el título y los datos) y el subtítulo;
        si no caben, se achican juntas."""
        from .didactica import piso_de_lectura

        juntos = Group(self.bloque_resultado, bloque)
        # El resumen puede subir los subtítulos: llevar su piso real de pantalla
        # al lienzo evita que la comprobación vuelva a la altura fija antigua.
        frame = self.camera.frame
        piso = max(
            Y_SOBRE_SUBTITULOS,
            frame.get_center()[1] + piso_de_lectura(self.tema) * frame.width / self.ancho_cuadro,
        )
        hueco = self.tope_pasos - piso
        factor = min(1.0, hueco / juntos.height)
        arriba = juntos.get_top()
        fondo = arriba[1] - juntos.height * factor  # el piso de las dos, ya achicadas
        # lo justo para despegar del subtítulo, sin pasar el techo (si ya lo pasaba, baja)
        subir = min(max(0.0, piso - fondo), self.tope_pasos - arriba[1])
        bloque.scale(factor, about_point=arriba).shift(UP * subir)
        emoji = self._emoji(v.emoji, 0.6)
        with self.hablar(v.voz_final, "verificación"):
            animaciones = [FadeIn(bloque, shift=UP * 0.15)]
            if factor < 1.0 or subir:
                animaciones.append(self.bloque_resultado.animate.scale(factor, about_point=arriba).shift(UP * subir))
            self.play(*animaciones, run_time=0.5)
            if emoji is not None:
                emoji.next_to(etiqueta, RIGHT, buff=0.15)
                self.play(self._rebote(emoji))
            if getattr(self.op, "tema_clave", "") == "pizarra_acrilica":
                self.wait(2.0)

    def _resumen(self) -> None:
        """Pantalla limpia de resumen final (1–3 tarjetas con fórmulas clave para guardar/pantallazo)."""
        res = self.guion.resumen
        salen = self._limpiar_tablero()
        cam_reset = [self.camera.frame.animate.move_to([0, 0, 0]).set(width=self.ancho_cuadro)]
        if salen:
            self.play(*salen, *cam_reset, run_time=0.4)
        else:
            self.play(*cam_reset, run_time=0.35)

        items_tarjetas = res.tarjetas or [
            type("T", (), {"titulo": None, "tex": res.tex, "texto": res.texto})()
        ]
        cabeza = c.texto(res.titulo.upper(), c.TAM_TITULO - 4, ULTRABOLD, self.col.acento)
        tarjetas_vg: list[Mobject] = []

        for tj in items_tarjetas:
            contenido: list[Mobject] = []
            if tj.titulo:
                pill_txt = c.texto(tj.titulo.upper(), c.TAM_ETIQUETA - 4, ULTRABOLD, self.col.fondo)
                pill_bg = RoundedRectangle(
                    corner_radius=0.14,
                    width=min(c.ANCHO_UTIL - 0.8, pill_txt.width + 0.45),
                    height=pill_txt.height + 0.22,
                ).set_fill(self.col.acento, 1.0).set_stroke(width=0)
                pill_txt.move_to(pill_bg)
                contenido.append(VGroup(pill_bg, pill_txt))
            if tj.tex:
                contenido.append(c.ecuacion(tj.tex, c.TAM_RESULTADO - 4, self.col.formulas, ancho_max=c.ANCHO_UTIL - 0.9))
            if tj.texto:
                contenido.append(c.parrafo(tj.texto, 26, MEDIUM, self.col.tenue, ancho_max=c.ANCHO_UTIL - 0.9))

            cuerpo = VGroup(*contenido).arrange(DOWN, buff=0.22)
            caja = RoundedRectangle(
                corner_radius=0.24,
                width=c.ANCHO_UTIL,
                height=max(1.5, cuerpo.height + 0.55),
            ).set_fill(self.col.panel, 0.96).set_stroke(self.col.borde, 2.5)
            cuerpo.move_to(caja)
            tarjetas_vg.append(VGroup(caja, cuerpo))

        grupo = VGroup(cabeza, *tarjetas_vg).arrange(DOWN, buff=0.32)
        techo = self.tope_pasos if hasattr(self, "tope_pasos") else 4.2
        hueco = max(2.0, techo - Y_SOBRE_SUBTITULOS)
        if grupo.height > hueco:
            grupo.scale(hueco / grupo.height)
        grupo.move_to([0, (techo + Y_SOBRE_SUBTITULOS) / 2, 0])

        if res.voz:
            with self.hablar(res.voz, "resumen") as tr:
                self.play(FadeIn(cabeza, shift=UP * 0.12), run_time=0.35)
                for card in tarjetas_vg:
                    self.play(FadeIn(card, shift=UP * 0.15), run_time=0.4)
                restante = max(0.0, res.duracion - tr.duration)
                if restante > 0.1:
                    self.wait(restante)
        else:
            self.play(FadeIn(cabeza, shift=UP * 0.12), run_time=0.35)
            for card in tarjetas_vg:
                self.play(FadeIn(card, shift=UP * 0.15), run_time=0.4)
            self.wait(res.duracion)

    def _limpiar_tablero(self) -> list[Animation]:
        """FadeOut de todo menos el fondo y la cabecera.

        Un solo FadeOut sobre un grupo: en Manim, agregar un grupo a la escena "absorbe" a
        sus hijos, así todo sale junto aunque haya objetos anidados (con varios FadeOut
        sueltos, un objeto podía reaparecer al terminar la animación)."""
        quedan = {id(self.fondo), id(self.cabecera)}
        salen = [m for m in self.mobjects if id(m) not in quedan]
        return [FadeOut(Group(*salen))] if salen else []  # Group: la escena puede tener no-vectoriales

    def _reto_tiktok(self) -> None:
        reto = self.guion.reto
        if reto.mito is not None:
            self._reto_con_mito(reto)
            return
        etiqueta = c.texto("AHORA TÚ", 22, HEAVY, self.col.acento)
        pregunta = c.parrafo(reto.texto, 34, SEMIBOLD, self.col.acento, ancho_max=c.ANCHO_UTIL - 0.8)
        contenido = VGroup(etiqueta, pregunta).arrange(DOWN, buff=0.18)
        c.ajustar_a_zona(contenido, alto=0.95, ancho=c.ANCHO_UTIL - 0.8, centro_y=0)
        tarjeta = c.tarjeta(contenido, c.ANCHO_UTIL, self.col.panel, self.col.acento, alto_fijo=1.6)
        tarjeta.move_to([0, c.Y_TITULO - tarjeta.height / 2, 0])

        signo = c.texto("?", 90, HEAVY, self.col.acento)
        flecha = Arrow(LEFT * 1.3, RIGHT * 0.1, color=self.col.acento, buff=0)
        tapa = VGroup(flecha, signo).arrange(RIGHT, buff=0.3)
        c.ajustar_a_zona(tapa, alto=0.8, ancho=c.ANCHO_UTIL - 0.8, centro_y=0)
        caja = c.tarjeta(tapa, c.ANCHO_UTIL, self.col.panel, self.col.acento, alto_fijo=1.1)
        caja.move_to([0, 0.25, 0])
        tapa.move_to(caja[0][1].get_center())

        dibujo = None
        if reto.visual is not None:
            techo = tarjeta.get_bottom()[1] - 0.2
            piso = caja.get_top()[1] + 0.2
            alto = techo - piso
            papel = self.tema.hoja.color if self.tema.marco == "hoja" else self.col.panel
            dibujo = d.dibujar_visual(reto.visual, self.col, c.ANCHO_UTIL, alto, papel)
            dibujo.place(0, (techo + piso) / 2)
            c.ajustar_a_zona(dibujo.mobs, alto=alto, ancho=c.ANCHO_UTIL, centro_y=(techo + piso) / 2)

        with self.hablar(reto.voz_final, "reto"):
            self.play(*self._limpiar_tablero(), *self._volver_al_plano(), run_time=0.35)
            self.play(FadeIn(tarjeta), FadeIn(caja[0]), FadeIn(tapa),
                      *([FadeIn(dibujo.mobs)] if dibujo else []), run_time=0.45)

        cuenta = self._barra_de_cuenta()

        respuesta = c.parrafo(reto.respuesta.texto, 36, HEAVY, self.col.acento, ancho_max=c.ANCHO_UTIL - 0.8)
        c.ajustar_a_zona(respuesta, alto=0.8, ancho=c.ANCHO_UTIL - 0.8, centro_y=caja[0][1].get_y())
        self.reto_simple = {"signo": signo, "tapa": tapa, "respuesta": respuesta}
        if cuenta:
            self.reto_simple.update({"barra": cuenta[0], "reloj": cuenta[1]})
        with self.hablar(reto.respuesta.voz_final, "respuesta del reto"):
            self.play(FadeOut(tapa), run_time=0.25)
            self.play(*(self._despedir_cuenta(cuenta) + [FadeIn(respuesta)]), run_time=0.35)
        if self.cuenta_atras:  # el aire de recompensa solo cubre lo que la barra quitó a la voz
            espera = 2.5 - (self.renderer.time - self.cuenta_atras["fin"])
            if espera > 0:
                self.wait(espera)

    def _despedir_cuenta(self, cuenta: tuple[Rectangle, VGroup] | None) -> list:
        """Qué se apaga al revelar: la pista y su contador, si el guion declaró la cuenta atrás."""
        return [] if cuenta is None else [FadeOut(cuenta[0]), FadeOut(cuenta[1])]

    def _barra_de_cuenta(self) -> tuple[Rectangle, VGroup] | None:
        """Barra visual de cuenta regresiva (activable en cualquiera de los 7 temas; 5 s por defecto en consola_reto)."""
        es_consola_reto = getattr(getattr(self, "op", None), "tema_clave", "") == "consola_reto"
        segundos = self.guion.cuenta_atras or (5 if es_consola_reto else None)
        self.cuenta_atras = None
        if not segundos:
            return None
        self._registrar_sfx("cuenta_atras")
        ancho = c.ANCHO_UTIL - 1.3
        base = Rectangle(width=ancho, height=0.16).set_fill(self.col.acento, 0.2).set_stroke(width=0)
        base.move_to([-0.65, Y_SOBRE_SUBTITULOS + 0.38, 0])
        barra = base.copy().set_fill(self.col.acento, 1)
        numeros = [c.texto(f"{i} s", 28, HEAVY, self.col.acento) for i in range(segundos + 1)]
        for numero in numeros:
            numero.move_to([c.ANCHO_UTIL / 2 - 0.4, base.get_y(), 0])
        numero = numeros[segundos].copy()
        reloj = VGroup(barra, numero)
        self.add(base, reloj)

        def contar(mob: VGroup, alpha: float) -> None:
            restante = max(0.0, 1.0 - alpha)
            color_vivo = (
                self.col.acento
                if restante > 0.45
                else "#F59E0B"
                if restante > 0.25
                else "#EF4444"
            )
            mob[0].become(base.copy().set_fill(color_vivo, 1 if restante else 0)
                          .stretch_to_fit_width(max(0.0001, ancho * restante)).align_to(base, LEFT))
            mob[1].become(numeros[math.ceil(segundos * restante)].copy().set_color(color_vivo))

        inicio = self.renderer.time
        self.play(UpdateFromAlphaFunc(reloj, contar), run_time=segundos,
                  rate_func=rate_functions.linear)
        self.cuenta_atras = {"inicio": round(inicio, 3), "fin": round(self.renderer.time, 3)}
        return base, reloj

    def _casillero_del_reto(self, rotulo: str, color: str, cuerpo: Paragraph) -> VGroup:
        """Un casillero del tablero MITO/REALIDAD: su rótulo arriba y la fórmula escrita debajo.

        Va quieto en el plano: el acertijo de TikTok no acerca la cámara, la gente tiene que ver
        el dibujo entero mientras cuenta."""
        etiqueta = c.texto(rotulo, c.TAM_ETIQUETA + 2, ULTRABOLD, color)
        c.ajustar_a_zona(cuerpo, alto=0.62, ancho=c.ANCHO_UTIL - 1.2, centro_y=0)
        contenido = VGroup(etiqueta, cuerpo).arrange(DOWN, buff=0.14)
        return c.tarjeta(contenido, c.ANCHO_UTIL, self.col.panel, color, alto_fijo=1.2)

    def _reto_con_mito(self, reto: Reto) -> None:
        """El acertijo de TikTok con su trampa delante: MITO tachado arriba, REALIDAD revelada abajo.

        Es el mismo tablero de «Mito vs realidad», pero quieto en el plano: la cuenta atrás ya mueve
        la pantalla. Todo se ancla desde la barra del reloj hacia arriba (lo que no se puede tapar),
        y el dibujo se come lo que queda entre la pregunta y el casillero del mito."""
        pregunta = c.parrafo(reto.texto, 34, HEAVY, self.col.acento, ancho_max=c.ANCHO_UTIL - 0.6)
        c.ajustar_a_zona(pregunta, alto=1.15, ancho=c.ANCHO_UTIL - 0.6, centro_y=0)
        pregunta.move_to([0, c.Y_TITULO - pregunta.height / 2 - 0.05, 0])

        trampa = c.parrafo(reto.mito.texto, 34, HEAVY, self.col.error, ancho_max=c.ANCHO_UTIL - 1.2)
        respuesta = c.parrafo(reto.respuesta.texto, 34, HEAVY, self.col.exito, ancho_max=c.ANCHO_UTIL - 1.2)
        casillero_mito = self._casillero_del_reto("MITO", self.col.error, trampa)
        casillero_real = self._casillero_del_reto("REALIDAD", self.col.exito, respuesta)
        etiqueta_mito = casillero_mito[1][0]
        etiqueta_real = casillero_real[1][0]
        pila = VGroup(casillero_mito, casillero_real).arrange(DOWN, buff=0.18)
        piso_pila = Y_SOBRE_SUBTITULOS + 0.38 + 0.08 + 0.14  # encima de la barra, con su aire
        pila.move_to([0, piso_pila + pila.height / 2, 0])

        # El hueco de la realidad aguanta con su interrogante hasta que la cuenta llega a cero.
        signo = c.texto("?", 72, HEAVY, self.col.exito)
        c.ajustar_a_zona(signo, alto=0.52, ancho=c.ANCHO_UTIL - 1.0, centro_y=respuesta.get_y())
        casillero_real[1].remove(respuesta)  # no se agrega a la escena todavía
        casillero_real[1].add(signo)

        techo = pregunta.get_bottom()[1] - 0.2
        dibujo = None
        if reto.visual is not None:
            piso = casillero_mito.get_top()[1] + 0.15
            alto = techo - piso
            papel = self.tema.hoja.color if self.tema.marco == "hoja" else self.col.panel
            dibujo = d.dibujar_visual(reto.visual, self.col, c.ANCHO_UTIL, alto, papel)
            dibujo.place(0, (techo + piso) / 2)
            c.ajustar_a_zona(dibujo.mobs, alto=alto, ancho=c.ANCHO_UTIL, centro_y=(techo + piso) / 2)

        with self.hablar(reto.voz_final, "reto"):
            self.play(*self._limpiar_tablero(), *self._volver_al_plano(), run_time=0.35)
            self.play(FadeIn(pregunta), FadeIn(casillero_mito[0]), FadeIn(etiqueta_mito),
                      FadeIn(casillero_real), *([FadeIn(dibujo.mobs)] if dibujo else []), run_time=0.45)

        with self.hablar(reto.mito.voz_final, "mito del reto"):
            self.play(FadeIn(trampa, shift=DOWN * 0.08), run_time=0.4)

        cuenta = self._barra_de_cuenta()
        base, reloj = cuenta if cuenta else (None, None)
        tacha = c.tacha_de(trampa, self.col.error)
        self.mito_realidad = {
            "pregunta": pregunta, "mito": casillero_mito, "realidad": casillero_real,
            "barra": base, "reloj": reloj, "tacha": tacha, "etiqueta_mito": etiqueta_mito,
            "etiqueta_real": etiqueta_real, "respuesta": respuesta, "signo": signo,
        }
        # La cuenta ya se cumplió: la pista y su «0 s» estorban abajo, y el ? se apaga antes de que
        # entre la respuesta para que el casillero de la realidad muestre un solo texto a la vez.
        self.play(*(self._despedir_cuenta(cuenta) + [FadeOut(signo)]), run_time=0.3)
        with self.hablar(reto.respuesta.voz_final, "respuesta del reto"):
            self.play(Create(tacha), FadeIn(respuesta), run_time=0.4)
        if self.cuenta_atras:
            espera = 2.5 - (self.renderer.time - self.cuenta_atras["fin"])
            if espera > 0:
                self.wait(espera)

    def _reto(self) -> None:
        reto = self.guion.reto
        if self.guion.red == "tiktok" or reto.respuesta is not None or reto.mito is not None:
            self._reto_tiktok()
            return
        if reto.visual is not None:
            self._reto_con_diagrama(reto)
            if getattr(self.op, "tema_clave", "") == "consola_reto" or self.guion.cuenta_atras:
                cuenta = self._barra_de_cuenta()
                if cuenta:
                    self.play(*self._despedir_cuenta(cuenta), run_time=0.25)
            return
        etiqueta = c.texto("AHORA TÚ", 26, HEAVY, self.col.acento)
        cuerpo = c.parrafo(
            reto.texto,
            c.TAM_CUERPO,
            SEMIBOLD,
            self.col.texto,
            ancho_max=c.ANCHO_UTIL - 0.55,
            alineacion="center",
        )
        contenido = VGroup(etiqueta, cuerpo).arrange(DOWN, buff=0.3)
        tarjeta = c.tarjeta(contenido, c.ANCHO_UTIL, self.col.panel, self.color_materia, margen=0.28)
        contenido.move_to(tarjeta[0][1].get_center())
        es_consola_reto = getattr(self.op, "tema_clave", "") == "consola_reto"
        opciones_raw = list(getattr(reto, "opciones", None) or ([] if not es_consola_reto else ["A", "B", "C"]))
        tarjeta.move_to([0, c.CENTRO_ZONA + (1.25 if opciones_raw else 0.8), 0])
        emoji = self._emoji(reto.emoji, 1.0)
        if emoji is not None:  # sticker en la esquina de la tarjeta
            emoji.move_to(tarjeta.get_corner(UR) + LEFT * 0.3 + DOWN * 0.1).rotate(0.18)

        bloque_opciones = None
        if opciones_raw:
            pills = []
            for idx_op, op_txt in enumerate(opciones_raw[:3]):
                letra = ("A", "B", "C")[idx_op]
                txt_completo = op_txt if op_txt.upper().startswith(f"{letra})") or op_txt.upper() == letra else f"{letra}) {op_txt}"
                lbl_op = c.texto(txt_completo, 24, ULTRABOLD, self.col.titulos)
                box_op = RoundedRectangle(
                    corner_radius=0.16,
                    width=max(1.8, lbl_op.width + 0.55),
                    height=0.68,
                ).set_fill(self.col.panel, 0.96).set_stroke(self.col.acento, 2.5)
                lbl_op.move_to(box_op)
                pills.append(VGroup(box_op, lbl_op))
            bloque_opciones = VGroup(*pills).arrange(
                RIGHT if sum(p.width for p in pills) + 0.6 <= c.ANCHO_UTIL else DOWN,
                buff=0.24,
            )
            if bloque_opciones.width > c.ANCHO_UTIL - 0.3:
                bloque_opciones.scale_to_fit_width(c.ANCHO_UTIL - 0.3)
            bloque_opciones.next_to(tarjeta, DOWN, buff=0.38)

        with self.hablar(reto.voz_final, "reto"):
            self.play(
                *self._limpiar_tablero(), *self._volver_al_plano(), run_time=0.35
            )  # despejar sin superponer
            self.play(FadeIn(tarjeta, shift=UP * 0.2), run_time=0.45)
            if bloque_opciones is not None:
                self.play(FadeIn(bloque_opciones, shift=UP * 0.15), run_time=0.35)
            if emoji is not None:
                self.play(self._rebote(emoji))
            if getattr(self, "modo_camara", "suave") != "quieta" and not es_consola_reto:
                acercamiento = self._animaciones_camara(tarjeta.get_center()[1], 0.82, run_time=0.55)
                if acercamiento:
                    self.play(*acercamiento)
        if es_consola_reto or self.guion.cuenta_atras:
            cuenta = self._barra_de_cuenta()
            if cuenta:
                self.play(*self._despedir_cuenta(cuenta), run_time=0.25)
            if bloque_opciones is not None:
                # Opciones A/B/C estáticas los últimos 2 segundos en la zona segura central
                self.wait(2.0)

    def _reto_con_diagrama(self, reto: Reto) -> None:
        """El reto del reel: primero el planteamiento (pregunta + diagrama) y la tarjeta al cierre.

        Es el orden de una pizarra real: el profe escribe el ejercicio, señala el dibujo y recién
        dice «ahora tú». La banda baja hasta el piso de lectura del tema —lo que el subtítulo quemado
        ocupa en este video—, no hasta la constante genérica: con la constante quedaba un franja muerta
        de más de un unidad sobre los subtítulos y el diagrama chico. Cámara quieta: el diagrama tiene
        que leerse entero sin que nadie tenga que acercar."""
        from .didactica import piso_de_lectura

        pregunta = c.parrafo(reto.texto, 34, HEAVY, self.col.acento, ancho_max=c.ANCHO_UTIL - 0.6)
        c.ajustar_a_zona(pregunta, alto=1.15, ancho=c.ANCHO_UTIL - 0.6, centro_y=0)
        pregunta.move_to([0, c.Y_TITULO - pregunta.height / 2 - 0.05, 0])

        lectura = piso_de_lectura(self.tema)
        etiqueta = c.texto("AHORA TÚ", 26, HEAVY, self.col.acento)
        tarjeta = c.tarjeta(etiqueta, c.ANCHO_UTIL, self.col.panel, self.color_materia, alto_fijo=0.9)
        # Entra subiendo 0,2 al aparecer: por eso el aire extra, si no la tarjeta pisa el subtítulo.
        tarjeta.move_to([0, lectura + 0.25 + tarjeta.height / 2, 0])
        emoji = self._emoji(reto.emoji, 0.72)
        if emoji is not None:  # dentro de la tarjeta, a la derecha del rótulo: el diagrama ocupa lo demás
            emoji.move_to([tarjeta.get_right()[0] - 0.6, tarjeta.get_center()[1], 0]).rotate(0.18)

        techo = pregunta.get_bottom()[1] - 0.2
        bajo = tarjeta.get_top()[1] + 0.15
        papel = self.tema.hoja.color if self.tema.marco == "hoja" else self.col.panel
        dibujo = d.dibujar_visual(reto.visual, self.col, c.ANCHO_UTIL, techo - bajo, papel)
        dibujo.place(0, (techo + bajo) / 2)  # registra el desplazamiento para las partes del dibujo
        c.ajustar_a_zona(dibujo.mobs, alto=techo - bajo, ancho=c.ANCHO_UTIL, centro_y=(techo + bajo) / 2)
        # Anclaje para las pruebas: sin saber dónde cayó cada pieza no se puede medir la banda.
        self.reto_ig = {"pregunta": pregunta, "dibujo": dibujo.mobs, "tarjeta": tarjeta, "sticker": emoji}

        with self.hablar(reto.voz_final, "reto"):
            self.play(*self._limpiar_tablero(), *self._volver_al_plano(), run_time=0.35)
            self.play(FadeIn(pregunta), FadeIn(dibujo.mobs), run_time=0.45)
            self.play(FadeIn(tarjeta, shift=UP * 0.2), run_time=0.45)
            if emoji is not None:
                self.play(self._rebote(emoji))

    def _cierre(self) -> None:
        cierre = self.guion.cierre or Bloque(texto=self.marca.cierre.texto, voz=self.marca.cierre.voz)
        # El guion manda (ej. la mascota de un ejercicio); si no pide sticker, va el de la marca (tu logo).
        elegido = self.marca.sticker_del_cierre(cierre.emoji)
        # En los temas sobrios se apagan los emojis, pero el logo de la marca es identidad: va igual.
        de_la_marca = not cierre.emoji
        sticker = self._emoji(elegido, 1.8, forzar=de_la_marca)
        if dibuja_el_sticker(elegido, de_la_marca, self.tema.emojis) and sticker is None:
            raise ErrorMotor(
                f"El cierre usa el sticker «{elegido}», pero no está en mis_ajustes/stickers/{elegido}.png. "
                "Súbelo en Ajustes → Tus stickers o cambia el nombre en tu marca."
            )
        icono = (
            sticker if sticker is not None else c.engranaje(0.85, self.col.acento, self.col.fondo, dientes=12)
        )
        # El cierre se escribe encima de la hoja, no de la página oscura que asoma alrededor: medir ahí
        # evita el blanco que desaparecía en los temas de papel claro.
        superficie = self.tema.hoja.color if self.tema.marco == "hoja" else self.col.fondo
        fondo_oscuro = c._luminancia(superficie) < 0.25
        color_nombre = "#F8FAFC" if (fondo_oscuro and c._luminancia(self.col.titulos) < 0.45) else self.col.titulos
        color_llamado = "#E2E8F0" if (fondo_oscuro and c._luminancia(self.col.texto) < 0.45) else self.col.texto
        nombre = c.texto(self.marca.nombre.upper(), 40, HEAVY, color_nombre)
        usuario = c.texto(self.marca.usuario, 28, SEMIBOLD, self.col.acento)
        llamado = c.parrafo(cierre.texto, 30, SEMIBOLD, color_llamado)
        Group(icono, nombre, usuario, llamado).arrange(DOWN, buff=0.38).move_to([0, c.CENTRO_ZONA + 0.7, 0])
        with self.hablar(cierre.voz_final, "cierre") as tr:
            self.play(*self._limpiar_tablero(), *self._volver_al_plano(), run_time=0.35)
            if sticker is not None:
                self.play(self._rebote(sticker, run_time=0.5))
                self.play(
                    FadeIn(nombre, shift=UP * 0.2),
                    FadeIn(usuario),
                    FadeIn(llamado, shift=UP * 0.1),
                    run_time=0.8,
                )
                resto = self._restante(tr)
                if resto > 0.1:
                    self.wait(resto)
            else:
                self.play(FadeIn(icono, scale=0.5), run_time=0.4)
                self.play(
                    Rotate(icono, angle=PI / 3),
                    FadeIn(nombre, shift=UP * 0.2),
                    FadeIn(usuario),
                    FadeIn(llamado, shift=UP * 0.1),
                    run_time=0.8,
                )
                resto = self._restante(tr)
                if resto > 0.1:
                    self.play(Rotate(icono, angle=PI / 2, rate_func=lambda t: t), run_time=resto)
        if getattr(self.guion, "bucle", False):
            puente = c.parrafo(self.guion.gancho.texto, 26, SEMIBOLD, self.col.acento)
            puente.next_to(llamado, DOWN, buff=0.45)
            self.play(FadeIn(puente, shift=UP * 0.12), run_time=0.35)
        self.wait(0.6)

    def _guardar_linea_de_tiempo(self) -> None:
        datos = {
            "titulo": self.guion.titulo,
            "tema": self.tema.nombre,
            "duracion_total": round(float(self.renderer.time), 3),
            "ancho": config.pixel_width,
            "alto": config.pixel_height,
            "fps": config.frame_rate,
            "bloques": self.bloques_voz,
            "silencio_de_lectura": round(float(self.silencio_de_lectura), 2),
        }
        # Solo para guiones que deciden algo propio: los renders heredados no reciben campos vacíos.
        if getattr(self, "cuenta_atras", None) is not None:
            datos["cuenta_atras"] = self.cuenta_atras
        if getattr(self, "eventos_sfx", None):
            datos["eventos_sfx"] = self.eventos_sfx
        if getattr(self, "clips_3d", None):
            datos["clips_3d"] = self.clips_3d
        if getattr(self.guion, "bucle", False):
            datos["bucle"] = True
        if self.guion.contenido is not None:
            datos["contenido"] = self.guion.contenido.model_dump()
        if self.op.didactica is not None:
            datos["recursos_didacticos"] = self.op.didactica
        from .entorno import escribir_atomico

        escribir_atomico(self.op.linea_de_tiempo, json.dumps(datos, ensure_ascii=False, indent=2))
