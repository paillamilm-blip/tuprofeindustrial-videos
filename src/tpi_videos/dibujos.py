"""Los cuatro dibujos que el motor sabe hacer en Manim: función, fuerzas, circuito y polígono regular.

Cada constructor devuelve un ``Dibujo`` centrado en el origen y ajustado a una caja (ancho × alto),
con las piezas separadas entre lo que se **traza** (``Create``) y lo que **aparece** (``FadeIn``).
La matemática ya viene analizada en ``visuales.py``; aquí sólo se dibuja.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from manim import (
    BOLD,
    DOWN,
    LEFT,
    MEDIUM,
    PI,
    RIGHT,
    SEMIBOLD,
    TAU,
    UP,
    Arc,
    Arrow,
    CapStyleType,
    Circle,
    CurvedArrow,
    DashedLine,
    DashedVMobject,
    Dot,
    Ellipse,
    Line,
    ManimColor,
    MathTex,
    Mobject,
    Polygon,
    Rectangle,
    RoundedRectangle,
    Sector,
    TracedPath,
    VGroup,
    VMobject,
)

from . import componentes as c
from .errores import ErrorMotor
from .simulacion import BusquedaAngulo, Intento, Oscilador, PenduloDoble
from .visuales import (
    SEGUNDOS_INTENTO,
    AnguloTrig,
    Barras,
    Bloques,
    Carrera,
    Cercha,
    Energia,
    Engranaje,
    Escala,
    Funcion,
    Mohr,
    Onda,
    Optica,
    Pendulo,
    Polea,
    Poligono,
    TrianguloRectangulo,
    Probabilidad,
    Proyectil,
    Recta,
    Resorte,
    Solido,
    Tanque,
    Torta,
    Venn,
    Viga,
    analizar_circuito,
)

ALTO_DIBUJO = 3.3  # franja del pie de la pizarra que ocupa un dibujo
GROSOR_MINIMO = 3.2  # en un teléfono el trazo de 1-2 px desaparece: se lee como marcador

# Hacia dónde apunta cada flecha que el motor conoce (VER VECTORES en visuales.py).
# «plano» = siguiendo la superficie; «normal» = perpendicular a ella; con plano inclinado
# el bloque baja por el plano, y sobre una mesa «plano» es simplemente la derecha.
_DIRECCIONES = {
    "P": "abajo",
    "N": "normal",
    "f": "contra_plano",
    "v": "plano",
    "a": "plano",
    "T": "cuerda",
}


@dataclass
class Dibujo:
    """Un dibujo listo para la escena: su grupo, cómo sale cada parte y, si se mueve, su pose."""

    mobs: VGroup
    trazo: list[Mobject] = field(default_factory=list)  # se dibujan con Create
    aparece: list[Mobject] = field(default_factory=list)  # aparecen con FadeIn
    vivo: Callable[[float], None] | None = None  # pinta la pose p ∈ [0, 1]
    duracion: float | None = None  # segundos de física que pide la pose
    estela: Mobject | None = None  # la traza que crece; la escena la agrega sola
    # True: la pose corre a tiempo físico real (A). False: no hay reloj físico que respetar (una
    # tangente, un área, una órbita de cámara) y el recorrido se reparte entero en la voz del paso.
    fisico: bool = True
    # Lo que ``place`` corre el dibujo: la pose lo consulta para no volver al origen.
    desplazamiento: list[np.ndarray] = field(default_factory=lambda: [np.zeros(3)], repr=False)
    # Un cuerpo 3D: la vista (phi, theta) en la que termina y si queda con las piezas separadas. El paso
    # siguiente, si es el mismo dibujo, parte de ahí (``desde_vista``) en vez de dar la vuelta de nuevo.
    vista_final: tuple[float, float] | None = None  # None en los dibujos 2D
    separado_final: bool = False
    # Con qué porte (unidades de pantalla por unidad 3D, encaje incluido) y con qué luz quedó el cuerpo.
    # La serie de pasos del mismo cuerpo los comparte: la cámara gira, el cuerpo no se reencuadra.
    escala_3d: float | None = None
    luz_3d: tuple[float, float, float] | None = None
    # Hasta dónde llegó su recorrido (0..1): si la voz cortó la física, el paso siguiente sigue desde ahí.
    pose_final: float = 1.0
    # Qué recorrido es (movimiento, desde, hasta): el mismo dibujo con otro tramo es un barrido nuevo, no
    # uno ya hecho. Se compara en ``hereda_el_recorrido``; None = el recorrido no depende del tramo.
    recorrido: tuple[str, float, float] | None = None
    partes: dict[str, Mobject] = field(default_factory=dict)  # clave/palabra en minúsculas -> Mobject para indicar
    # Las partes que el dibujante autoró y que quieren convivir con las palabras de los rótulos. El repaso
    # léxico de ``dibujar_visual`` solo corre cuando el dibujo no trajo ninguna, así que una parte obligada
    # —la boca de una tuerca, que la voz nombra pero ningún rótulo escribe— entra por acá y no borra las otras.
    partes_fijas: dict[str, Mobject] = field(default_factory=dict)
    # Cómo se plantea el dibujo bajo el enunciado, antes de que el paso lo desarrolle. Un gráfico de barras
    # no tiene reloj, pero su pose final sí adelanta la respuesta: el dibujo es el único que sabe qué parte
    # es spoiler, así que lo dice él. None = no hay nada que esconder (un circuito, una máquina térmica).
    arranque: Callable[[], None] | None = None

    def registrar_parte(self, clave: str, mob: Mobject) -> None:
        """Asocia una palabra o frase en minúsculas a una pieza del dibujo para indicarla mientras se habla."""
        k = clave.strip().lower()
        if k and mob is not None:
            self.partes[k] = mob

    def place(self, x: float, y: float) -> Dibujo:
        delta = np.array([x, y, 0.0]) - self.mobs.get_center()
        self.mobs.shift(delta)
        self.desplazamiento[0] = self.desplazamiento[0] + delta
        return self


_PALABRAS_ENTERO = {
    0: "cero", 1: "uno", 2: "dos", 3: "tres", 4: "cuatro", 5: "cinco",
    6: "seis", 7: "siete", 8: "ocho", 9: "nueve", 10: "diez",
    11: "once", 12: "doce", 13: "trece", 14: "catorce", 15: "quince",
    16: "dieciseis", 17: "diecisiete", 18: "dieciocho", 19: "diecinueve", 20: "veinte",
}


def _registrar_numero(dib: Dibujo, valor: float, mob: Mobject | None) -> None:
    """Registra el número en dígito y en palabras para sincronía automática con la voz (Lección 36)."""
    if mob is None:
        return
    txt = _numero_latex(valor).strip()
    dib.registrar_parte(txt, mob)
    entero = int(round(valor))
    if abs(valor - entero) < 0.05:
        base = _PALABRAS_ENTERO.get(abs(entero))
        if base:
            if entero < 0:
                dib.registrar_parte(f"menos {base}", mob)
            dib.registrar_parte(base, mob)


def _numero_latex(valor: float) -> str:
    """4 → «4»; 2.5 → «2,5». En Chile el decimal lleva coma (``ecuacion()`` la escribe en LaTeX)."""
    n = round(float(valor), 2)
    n = 0.0 if n == 0 else n
    return str(int(n)) if n == int(n) else str(n).replace(".", ",")


def _numero_firmado(valor: float) -> str:
    """−0,98 y no -0,98: en la placa el signo es un menos, no el guion de un rango."""
    return _numero_latex(valor).replace("-", "−")


def _numero_firmado_a_voz(valor: float) -> str:
    """−1,0 y no −0,98: el rótulo se escribe como la voz lo dice, para que el cuadro no la desmienta.

    Un salto de unas decimas no se puede escribir «0»: ahí la placa se corrió y el número lo niega, así que
    baja a dos decimales. Cero exacto (la placa sin agujero) sigue diciendo «0», no «0,0».
    """
    v = float(valor)
    if v == 0:
        return "0"
    redondeado = round(v, 1)
    escrito = f"{redondeado:.1f}" if redondeado != 0 else f"{v:.2f}"
    return escrito.replace(".", ",").replace("-", "−")


def _numero_de_a_voz(valor: float) -> str:
    """55,2 y no 55,23: en pantalla se escribe lo que un profesor diría en voz alta."""
    return f"{float(valor):.1f}".replace(".", ",")


def _sufijo_proyectil(figura: Proyectil) -> str:
    """El hueco que sigue al número del vuelo: ' m', ' km/h', o nada si el guion no dijo la unidad."""
    return " " + figura.unidad if figura.unidad else ""


def _sufijo(figura: Poligono) -> str:
    """El hueco que sigue al número: ' cm', ' m', o nada si el guion no dijo la unidad."""
    return " " + figura.unidad if figura.unidad else ""


def afinar_trazo(mobs: VGroup, minimo: float = GROSOR_MINIMO) -> None:
    """Sube el trazo fino al grosor mínimo y redondea las puntas; los rellenos sin borde no se tocan."""
    for m in mobs.get_family():
        # solo las piezas que dibujan su propio trazo: un grupo o un texto no tienen borde que engrosar
        if isinstance(m, VMobject) and not m.submobjects and m.get_stroke_width() > 0:
            m.set_stroke(width=max(m.get_stroke_width(), minimo))
            m.set_cap_style(CapStyleType.ROUND)


# El tamaño que pidió el guion (``visual.tamano``): la fracción de la tarjeta que ocupa el dibujo.
# None = «auto»: solo se achica lo que no cabe. Se fija en ``dibujar_visual`` mientras se construye.
RELLENO = {"chico": 0.6, "mediano": 0.8, "grande": 1.0}
# Los dibujos que proyectan un cuerpo 3D y por eso comparten porte entre pasos (``Dibujo.escala_3d``).
TIPOS_DE_CUERPO_3D = frozenset({"solido_3d", "tolva_3d", "tuberia_3d", "eje_3d"})
_relleno: ContextVar[float | None] = ContextVar("relleno_del_dibujo", default=None)
# Si el cuerpo 3D sigue del paso anterior: (phi, theta, ya separado) de donde quedó, y la órbita parte de ahí.
# None = la órbita de siempre (75° antes de la vista pedida). La fija la escena mientras construye.
desde_vista: ContextVar[tuple[float, float, bool] | None] = ContextVar("desde_vista", default=None)
# Con qué porte y con qué luz dibujar el cuerpo: (escala, vector de luz en ejes de cámara). El porte lo
# fija la serie entera (el paso que deja menos hueco); la luz, la del paso anterior. None en la luz =
# se calcula con la vista de este paso; None todo = se calcula todo como siempre. La fija la escena.
desde_encuadre: ContextVar[tuple[float | None, tuple[float, float, float] | None] | None] = ContextVar(
    "desde_encuadre", default=None
)



def factor_de_encaje(ancho_dibujo: float, alto_dibujo: float, ancho: float, alto: float) -> float:
    """Cuánto se escala un dibujo de ese tamaño para su franja: achica lo que no cabe y, si el guion
    pidió un tamaño, lo lleva justo a esa fracción (agrandándolo si hace falta)."""
    excedido = max(ancho_dibujo / ancho, alto_dibujo / alto, 1e-9)
    relleno = _relleno.get()
    if relleno is None:
        return 1.0 / excedido if excedido > 1.0 else 1.0
    return relleno / excedido


def _encajar(todo: VGroup, ancho: float, alto: float) -> VGroup:
    """Si el dibujo se sale de la franja del pie, se encoge entero (o toma el tamaño que pidió el guion)."""
    factor = factor_de_encaje(todo.width, todo.height, ancho, alto)
    return todo if factor == 1.0 else todo.scale(factor)


def _encaje(
    todo: VGroup, ancho: float, alto: float
) -> tuple[Callable[[np.ndarray], np.ndarray], list[np.ndarray]]:
    """Encaja el grupo y devuelve cómo llevar un punto suyo al encuadre final.

    ``fijo`` deja un punto de la figura donde quedó dibujado: incluye el encogido y lo que después
    lo mueva ``place``. La caja de desplazamiento es la misma que guarda el ``Dibujo``, así la pose
    nunca vuelve al origen cuando el dibujo ya cambió de sitio.
    """
    centro = todo.get_center().copy()
    factor = factor_de_encaje(todo.width, todo.height, ancho, alto)
    if factor != 1.0:
        todo.scale(factor)
    desplazamiento = [np.zeros(3)]

    def fijo(p: np.ndarray) -> np.ndarray:
        return centro + (np.asarray(p, dtype=float) - centro) * factor + desplazamiento[0]

    return fijo, desplazamiento


def _color_de_magnitud(col: Any, fraccion: float) -> ManimColor:
    """Del tenue al acento y, sólo al tope, al error: la magnitud también se lee en el color."""
    f = min(max(fraccion, 0.0), 1.0)
    if f <= 0.5:
        return ManimColor(col.tenue).interpolate(ManimColor(col.acento), f * 2.0)
    return ManimColor(col.acento).interpolate(ManimColor(col.error), (f - 0.5) * 2.0)


def _apuntar(
    vector: Arrow, origen: np.ndarray, direccion: np.ndarray, largo: float, color: ManimColor
) -> None:
    """Reapunta una flecha en su sitio: la punta queda a ``largo`` del origen y el relleno sigue al color."""
    norma = float(np.linalg.norm(direccion))
    unitaria = direccion / norma if norma > 1e-9 else np.array([1.0, 0.0, 0.0])
    vector.put_start_and_end_on(origen, origen + unitaria * max(largo, 0.04))
    vector.set_color(color)


def _estela(punto: Mobject, color: str, grosor: float) -> TracedPath:
    """La traza que crece con el punto; se siembra en su posición para no nacer en el origen."""
    traza = TracedPath(punto.get_center, stroke_color=color, stroke_width=grosor)
    traza.set_points_as_corners([punto.get_center(), punto.get_center()])
    return traza


def _parche(m: Mobject, papel: str, holgura: float = 0.14) -> VGroup:
    """Un texto con su trozo de papel detrás: así una curva o un cable nunca lo tapa."""
    fondo = (
        Rectangle(width=m.width + holgura, height=m.height + holgura * 0.6)
        .set_fill(papel, 1)
        .set_stroke(width=0)
        .move_to(m.get_center())
    )
    return VGroup(fondo, m)


def _planteo_tapando(derivadas: list[Mobject]) -> Callable[[], None]:
    """El ``arranque`` de un dibujo cuyo número es la respuesta: la etiqueta llega tapada.

    Bajo el enunciado se quedan los datos que dio el guion y se oculta lo que el paso calcula (un área, un
    total, un porcentaje). El parche de papel se tapa junto con su rótulo: si no, queda la pastilla vacía.
    """

    def arranque() -> None:
        for mob in derivadas:
            mob.set_opacity(0.0)

    return arranque


def _cartela(
    col: Any,
    papel: str,
    parches: VGroup,
    rótulos: VGroup,
    texto: str,
    donde: np.ndarray,
    tam: int = 17,
    ancla: np.ndarray | None = None,
) -> None:
    """Una medida escrita sobre su trozo de papel, guardada en las dos pilas del dibujo.

    ``ancla`` pega el borde del rótulo que mira hacia el dibujo (LEFT/RIGHT), para que la cota
    no quede tapada por la propia letra.
    """
    lab = c.texto(texto, tam, SEMIBOLD, col.texto).move_to(donde)
    if ancla is not None:
        lab.shift(ancla * (lab.width / 2))
    fondo, lab = _parche(lab, papel, 0.1)
    parches.add(fondo)
    rótulos.add(lab)


def _graduacion(x0: float, x1: float, maximo: int = 5) -> list[float]:
    """Posiciones de los números del eje: pasos de 1, 2, 2.5 o 5 veces una potencia de 10."""
    ancho = x1 - x0
    if ancho <= 0:
        return []
    crudo = ancho / maximo
    potencia = 10.0 ** np.floor(np.log10(crudo))
    paso = next((m * potencia for m in (1, 2, 2.5, 5, 10) if crudo <= m * potencia), 10 * potencia)
    salida: list[float] = []
    v = float(np.ceil(x0 / paso) * paso)
    while v <= x1 + 1e-9:
        salida.append(round(v, 6))
        v += paso
    return salida


def _trazos_de_curva(f: Funcion, p, col: Any, y0: float, y1: float) -> list[VMobject]:
    """La curva, partida donde no existe (una asíntota no se une con el otro brazo).

    Se deja pasar apenas un dedo por encima de la caja y se recorta ahí: la rama sale del cuadro
    por arriba, en vez de quedarse estirada en una línea plana pegada al borde.
    """
    recorte = (y1 - y0) * 0.1
    trazos: list[VMobject] = []
    puntos: list[np.ndarray] = []

    def cerrar() -> None:
        if len(puntos) > 1:
            trazos.append(VMobject().set_points_as_corners(list(puntos)))
        puntos.clear()

    for x in f._muestras():
        y = f.y(x)
        if y is None or y < y0 - recorte or y > y1 + recorte:
            cerrar()
            continue
        puntos.append(p(x, max(y0, min(y1, y))))
    cerrar()
    return [t.set_stroke(col.acento, 7) for t in trazos]


# ------------------------------------------------------------------------------------------
# 1 · Gráfico de función
# ------------------------------------------------------------------------------------------


def grafico_funcion(
    f: Funcion,
    col: Any,
    ancho: float,
    alto: float,
    eje_x: str | None = None,
    eje_y: str | None = None,
    papel: str = "#FFFFFF",
    movimiento: str = "",
    desde: float | None = None,
    hasta: float | None = None,
    anotar: list[str] | None = None,
    hueco: list[float] | tuple[float, float] | None = None,
    enfocar: list[float] | tuple[float, float] | None = None,
) -> Dibujo:
    """Ejes con numeración, la curva trazada y un punto en cada raíz y en el vértice.

    Con ``movimiento`` el gráfico además vive: una tangente recorre la curva (y su pendiente se lee
    al instante) o el área bajo ella se llena con su partición. Sin él, es el gráfico de siempre.
    """
    x0, x1 = f.rango_x
    y0, y1 = f.rango_y()
    # Los números de los ejes necesitan su propio margen: a la izquierda y abajo.
    izquierda, abajo = -ancho / 2 + 0.62, -alto / 2 + 0.5
    derecha, arriba = ancho / 2 - 0.3, alto / 2 - 0.45

    def p(x: float, y: float) -> np.ndarray:
        return np.array(
            [
                izquierda + (x - x0) / (x1 - x0) * (derecha - izquierda),
                abajo + (y - y0) / (y1 - y0) * (arriba - abajo),
                0,
            ]
        )

    vertical = p(0, y0)[0] if x0 <= 0 <= x1 else izquierda
    horizontal = p(x0, 0)[1] if y0 <= 0 <= y1 else abajo

    def punta_eje(a: np.ndarray, b: np.ndarray) -> Arrow:
        # Sin estos topes Manim hace la punta proporcional al grosor del trazo y sale una flechota.
        return Arrow(a, b, buff=0, stroke_width=4, tip_length=0.3, max_tip_length_to_length_ratio=0.07)

    ejes = (
        VGroup(
            punta_eje([izquierda - 0.12, horizontal, 0], [derecha + 0.12, horizontal, 0]),
            punta_eje([vertical, abajo - 0.12, 0], [vertical, arriba + 0.12, 0]),
        )
        .set_stroke(col.tenue, 4)
        .set_fill(col.tenue, 1)
    )

    curva = _trazos_de_curva(f, p, col, y0, y1)

    # 1) Los rótulos de las marcas, y con ellos la fila que ocupan bajo el eje.
    marcas, fila = VGroup(), []
    partes_puntos: list[dict[str, Any]] = []
    for x in f.puntos:
        y = f.y(x)
        if y is None:
            continue
        # Una raíz se marca con su número en el eje; un vértice, con V(x; y).
        if abs(y) < 0.05:
            contenido = _numero_latex(x)
        elif f.vertice is not None and abs(f.vertice[0] - x) < 1e-6 and abs(f.vertice[1] - y) < 1e-6:
            contenido = f"V({_numero_latex(x)};\\,{_numero_latex(y)})"
        else:  # un punto marcado no es un vértice: se lee su coordenada, no una V falsa
            contenido = f"({_numero_latex(x)};\\,{_numero_latex(y)})"
        punto = p(x, y)
        rotulo = c.ecuacion(contenido, 22, col.formulas)
        hacia_arriba = abs(y) >= 0.05 and punto[1] + rotulo.height + 0.2 < arriba + 0.5
        # Una raíz se aparta hacia la banda libre: por donde la curva sube no la tapamos.
        lado = 0.0 if abs(y) >= 0.05 else (0.42 if f.y(x + 0.05) and f.y(x + 0.05) > y else -0.42)
        rotulo.move_to(
            [punto[0] + lado, punto[1] + (rotulo.height / 2 + 0.16) * (1 if hacia_arriba else -1), 0]
        )
        rotulo.set_x(
            np.clip(rotulo.get_x(), -ancho / 2 + rotulo.width / 2 + 0.05, ancho / 2 - rotulo.width / 2 - 0.05)
        )
        if not hacia_arriba:
            fila.append((rotulo.get_x(), rotulo.width))
        guia_v = None
        guia_h = None
        halo_v = None
        if abs(y) >= 0.05:
            # Líneas guía de proyección desde los ejes hacia el punto en la curva
            guia_v = DashedLine(
                [punto[0], horizontal, 0],
                punto,
                dash_length=0.08,
                buff=0,
            ).set_stroke(col.acento, 2.5, 0.75)
            guia_h = DashedLine(
                [vertical, punto[1], 0],
                punto,
                dash_length=0.08,
                buff=0,
            ).set_stroke(col.acento, 2.5, 0.75)
            halo_v = (
                Circle(radius=0.18, color=col.acento)
                .set_stroke(col.acento, 2.5, opacity=0.75)
                .move_to(punto)
            )
            marcas.add(guia_v, guia_h, halo_v)
        dot = Dot(punto, radius=0.07).set_fill(col.acento, 1).set_stroke(col.formulas, 2)
        rotulo_p = _parche(rotulo, papel, 0.18)
        marcas.add(dot, rotulo_p)
        partes_puntos.append({"x": x, "y": y, "dot": dot, "rotulo": rotulo_p, "guia_v": guia_v, "guia_h": guia_h, "halo": halo_v})

    # 2) Los números de los ejes: los de abajo ceden ante un rótulo que pise su misma fila.
    numeros = VGroup()
    for tx in _graduacion(x0, x1):
        if abs(tx) < 1e-9:
            continue
        x = p(tx, y0)[0]
        numeros.add(Line([x, horizontal + 0.06, 0], [x, horizontal - 0.06, 0]).set_stroke(col.tenue, 3))
        # El último número quedaría bajo la punta del eje: ese también se salta.
        if x < derecha - 0.4 and not any(abs(x - mx) < (mw + 0.5) / 2 + 0.12 for mx, mw in fila):
            numeros.add(c.texto(_numero_latex(tx), 16, MEDIUM, col.tenue).move_to([x, horizontal - 0.3, 0]))
    for ty in _graduacion(y0, y1, 4):
        if abs(ty) < 1e-9:
            continue
        y = p(x0, ty)[1]
        numeros.add(
            Line([vertical - 0.06, y, 0], [vertical + 0.06, y, 0]).set_stroke(col.tenue, 3),
            c.texto(_numero_latex(ty), 16, MEDIUM, col.tenue).move_to([vertical - 0.36, y, 0]),
        )

    nombres = VGroup(
        _parche(
            c.texto(eje_x or f.variable, 17, SEMIBOLD, col.tenue).move_to(
                [derecha + 0.05, horizontal - 0.62, 0]
            ),
            papel,
        ),
        _parche(
            c.texto(eje_y or "y", 17, SEMIBOLD, col.tenue).move_to([vertical + 0.18, arriba + 0.42, 0]), papel
        ),
    )

    hueco_grupo: VGroup | None = None
    hueco_foco: VGroup | None = None
    if hueco is not None and len(hueco) >= 2:
        hx, hy = float(hueco[0]), float(hueco[1])
        punto_h = p(hx, hy)
        guia_hv = DashedLine([punto_h[0], horizontal, 0], punto_h, dash_length=0.08, buff=0).set_stroke(
            col.tenue, 2.5, 0.7
        )
        guia_hh = DashedLine([vertical, punto_h[1], 0], punto_h, dash_length=0.08, buff=0).set_stroke(
            col.tenue, 2.5, 0.7
        )
        aro_h = Circle(radius=0.14).set_fill(papel, 1).set_stroke(col.acento, 5).move_to(punto_h).set_z_index(2)
        halo_h = Circle(radius=0.26).set_stroke(col.acento, 2.8, opacity=0.75).move_to(punto_h).set_z_index(2)
        hueco_foco = VGroup(halo_h, aro_h)
        hueco_grupo = VGroup(guia_hv, guia_hh, hueco_foco)

    enfocar_foco: VGroup | None = None
    enfocar_grupo: VGroup | None = None
    if enfocar is not None and len(enfocar) >= 2:
        ex, ey = float(enfocar[0]), float(enfocar[1])
        punto_e = p(ex, ey)
        dot_e = Dot(punto_e, radius=0.09).set_fill(col.acento, 1).set_stroke(col.formulas, 2).set_z_index(2)
        halo_e = Circle(radius=0.22).set_stroke(col.acento, 2.5, opacity=0.75).move_to(punto_e).set_z_index(2)
        enfocar_foco = VGroup(halo_e, dot_e)
        enfocar_grupo = VGroup(enfocar_foco)

    def _registrar_partes(dib: Dibujo) -> Dibujo:
        dib.registrar_parte("eje", ejes)
        dib.registrar_parte("ejes", ejes)
        dib.registrar_parte("eje x", ejes)
        dib.registrar_parte("eje equis", ejes)
        dib.registrar_parte("curva", VGroup(*curva))
        dib.registrar_parte("parabola", VGroup(*curva))
        dib.registrar_parte("parábola", VGroup(*curva))
        for pinfo in partes_puntos:
            x_val, y_val = pinfo["x"], pinfo["y"]
            punto_mob = pinfo["dot"]
            rotulo_mob = pinfo["rotulo"]
            guia_v = pinfo["guia_v"]
            guia_h = pinfo["guia_h"]
            halo_v = pinfo["halo"]

            # Raíz / Corte con eje X (y ≈ 0)
            if abs(y_val) < 0.05:
                grupo_corte_x = VGroup(*[m for m in (punto_mob, rotulo_mob) if m is not None])
                dib.registrar_parte("corte x", grupo_corte_x)
                dib.registrar_parte("corte_x", grupo_corte_x)
                dib.registrar_parte("raiz", grupo_corte_x)
                dib.registrar_parte("raíz", grupo_corte_x)
                dib.registrar_parte("raíces", grupo_corte_x)
                dib.registrar_parte("cero", grupo_corte_x)
                dib.registrar_parte("ceros", grupo_corte_x)
                _registrar_numero(dib, x_val, grupo_corte_x)

            # Corte con eje Y (x ≈ 0)
            if abs(x_val) < 0.05:
                grupo_corte_y = VGroup(*[m for m in (punto_mob, rotulo_mob, guia_h, halo_v) if m is not None])
                dib.registrar_parte("corte y", grupo_corte_y)
                dib.registrar_parte("corte_y", grupo_corte_y)
                dib.registrar_parte("eje y", grupo_corte_y)
                dib.registrar_parte("eje y griega", grupo_corte_y)
                dib.registrar_parte("termino independiente", grupo_corte_y)
                _registrar_numero(dib, x_val, punto_mob)
                _registrar_numero(dib, y_val, grupo_corte_y)

            # Rótulos de puntos generales y vértices
            dib.registrar_parte("corte", punto_mob)
            dib.registrar_parte("cortes", punto_mob)
            dib.registrar_parte("punto", punto_mob)
            if abs(y_val) >= 0.05:
                dib.registrar_parte("vertice", punto_mob)
                dib.registrar_parte("vértice", punto_mob)
                dib.registrar_parte("maximo", rotulo_mob)
                dib.registrar_parte("máximo", rotulo_mob)
                dib.registrar_parte("optimo", punto_mob)
                dib.registrar_parte("óptimo", punto_mob)
                _registrar_numero(dib, x_val, punto_mob)
                _registrar_numero(dib, y_val, rotulo_mob)
                if abs(y_val - 850.0) < 1.0:
                    dib.registrar_parte("ochocientos cincuenta", rotulo_mob)
                    dib.registrar_parte("calma activa", punto_mob)
                if abs(y_val - 96.0) < 1.0:
                    dib.registrar_parte("noventa y seis", rotulo_mob)
                if abs(x_val - 8.0) < 0.2 and guia_v is not None:
                    dib.registrar_parte("ocho horas", guia_v)
                    dib.registrar_parte("ocho", punto_mob)
                if halo_v is not None:
                    dib.registrar_parte("halo", halo_v)
                if guia_v is not None:
                    dib.registrar_parte("precio", guia_v)
                    dib.registrar_parte("simetria", guia_v)
                if guia_h is not None:
                    dib.registrar_parte("ganancia", guia_h)
                    dib.registrar_parte("retencion", guia_h)
                    dib.registrar_parte("retención", guia_h)
        if hueco_foco is not None:
            dib.registrar_parte("hueco", hueco_foco)
            dib.registrar_parte("discontinuidad", hueco_foco)
        if enfocar_foco is not None:
            dib.registrar_parte("enfocar", enfocar_foco)
            dib.registrar_parte("foco", enfocar_foco)
            dib.registrar_parte("punto clave", enfocar_foco)
        return dib

    todo = VGroup(ejes, VGroup(*curva), numeros, nombres, marcas)
    if hueco_grupo is not None:
        todo.add(hueco_grupo)
    if enfocar_grupo is not None:
        todo.add(enfocar_grupo)
    if not movimiento:
        _encajar(todo, ancho, alto)

        def arranque() -> None:
            """El planteo: ejes, graduación y curva. Lo que hay que descubrir (el punto y su número) se
            tapa: bajo el enunciado todavía no se sabe dónde corta ni cuánto vale el vértice.
            """
            marcas.set_opacity(0)

        aparece_lista: list[Mobject] = [numeros, nombres, marcas]
        if hueco_grupo is not None:
            aparece_lista.append(hueco_grupo)
        if enfocar_grupo is not None:
            aparece_lista.append(enfocar_grupo)
        dib = Dibujo(
            mobs=todo, trazo=[*ejes, *curva], aparece=aparece_lista, arranque=arranque
        )
        return _registrar_partes(dib)
    fijo, desplazamiento = _encaje(todo, ancho, alto)
    caja = (izquierda, derecha, abajo, arriba)
    a = x0 if desde is None else float(desde)
    b = x1 if hasta is None else float(hasta)
    criticos = [x for x in f.puntos if a - 1e-9 <= x <= b + 1e-9]
    vivas = _curva_viva(
        f, p, fijo, caja, (y0, y1), horizontal, a, b, criticos, movimiento, anotar or [], col, papel
    )
    todo.add(*vivas.piezas)
    vivas.vivo(0.0)
    aparece_vivo = [numeros, nombres, marcas, *vivas.aparece]
    if enfocar_grupo is not None:
        aparece_vivo.append(enfocar_grupo)
    return _registrar_partes(
        Dibujo(
            mobs=todo,
            trazo=[*ejes, *curva],
            aparece=aparece_vivo,
            vivo=vivas.vivo,
            duracion=SEGUNDOS_RECORRIDO,
            recorrido=(movimiento, round(a, 3), round(b, 3)),
            desplazamiento=desplazamiento,
            fisico=False,
        )
    )


# Lo que dura, como referencia, un recorrido sin física (tangente, área, órbita). La escena no lo
# respeta al pie de la letra: con ``fisico=False`` estira o comprime el recorrido a la voz del paso.
SEGUNDOS_RECORRIDO = 4.0


@dataclass
class _Viva:
    piezas: list[Mobject]  # todo lo que se agrega al dibujo
    aparece: list[Mobject]  # lo que entra con FadeIn antes de empezar a moverse
    vivo: Callable[[float], None]


def _suave(t: float) -> float:
    """Arranque y frenada suaves (smoothstep): el recorrido no da tirones al empezar ni al terminar."""
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def _recortar(
    centro: np.ndarray, direccion: np.ndarray, largo: float, caja: tuple[float, float, float, float]
) -> tuple[np.ndarray, np.ndarray]:
    """El segmento de ``largo`` centrado en ``centro``, recortado a la caja de la gráfica (Liang–Barsky)."""
    izq, der, aba, arr = caja
    t0, t1 = -largo / 2, largo / 2
    for p_, q_ in (
        (-direccion[0], centro[0] - izq),
        (direccion[0], der - centro[0]),
        (-direccion[1], centro[1] - aba),
        (direccion[1], arr - centro[1]),
    ):
        if abs(p_) < 1e-12:
            continue
        r = q_ / p_
        if p_ < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
    if t1 < t0:
        t0 = t1 = 0.0
    return centro + direccion * t0, centro + direccion * t1


def _curva_viva(
    f: Funcion,
    p: Callable[[float, float], np.ndarray],
    fijo: Callable[[np.ndarray], np.ndarray],
    caja: tuple[float, float, float, float],
    rango_y: tuple[float, float],
    eje: float,
    a: float,
    b: float,
    criticos: list[float],
    movimiento: str,
    marcas: list[str],
    col: Any,
    papel: str,
) -> _Viva:
    """Las piezas móviles del gráfico vivo y su pose: todo se recalcula de la curva real.

    La pose es pura: recibe 0..1 y deja el punto, la recta o el relleno donde dice la función. No crea
    mobjects nuevos salvo el rótulo del valor, que se rehace solo cuando cambia el número escrito.
    """
    izq, der, aba, arr = caja
    y0, y1 = rango_y
    escala_x = (der - izq) / (f.rango_x[1] - f.rango_x[0])  # unidades de pantalla por unidad de x
    escala_y = (arr - aba) / (y1 - y0)

    def en_caja(x: float, y: float) -> np.ndarray:
        return p(x, min(max(y, y0), y1))

    # Los puntos críticos (raíces y vértice) se encienden cuando el recorrido pasa por ellos.
    halos = [
        Circle(radius=0.2)
        .set_stroke(col.acento, 6, 0.0)
        .set_fill(col.acento, 0.0)
        .move_to(fijo(en_caja(x, f.y(x) or 0.0)))
        for x in criticos
        if f.y(x) is not None
    ]
    ancho_halo = max((b - a) * 0.09, 1e-6)

    def encender(x_actual: float) -> None:
        for halo, xc in zip(halos, [x for x in criticos if f.y(x) is not None], strict=True):
            cerca = max(0.0, 1.0 - abs(x_actual - xc) / ancho_halo)
            halo.set_stroke(opacity=0.85 * cerca).set_fill(opacity=0.18 * cerca)
            halo.scale_to_fit_width(0.4 + 0.35 * cerca)

    rotulo_caja = VGroup()  # el valor en vivo, con su papel detrás para que la curva no lo tape
    escrito = [""]

    def escribir(texto: str) -> None:
        if texto == escrito[0]:
            return
        escrito[0] = texto
        # Si la recta horizontal evalúa una curva que sube hacia la derecha (ej. [0, 4] o √x),
        # el cielo despejado está arriba a la izquierda; en el resto, arriba a la derecha.
        arriba_izq = (
            movimiento == "horizontal"
            and (f.y(f.rango_x[1]) or 0.0) > (f.y(f.rango_x[0]) or 0.0) + 1e-6
            and f.rango_x[0] >= -1e-6
        )
        nuevo = c.texto(texto, 22, SEMIBOLD, col.texto)
        if arriba_izq:
            esquina = fijo(np.array([izq + 0.42, arr - 0.05, 0.0]))
            nuevo.move_to(esquina + RIGHT * nuevo.width / 2 + DOWN * nuevo.height / 2)
        else:
            esquina = fijo(np.array([der - 0.1, arr - 0.05, 0.0]))
            nuevo.move_to(esquina + LEFT * nuevo.width / 2 + DOWN * nuevo.height / 2)
        # Se cambian los hijos, no se usa become(): con otro número de letras become() rellena con
        # copias y quedan letras fantasma. Los hijos viejos además se apagan: Manim arma la lista de
        # lo que pinta al empezar cada animación y los seguiría dibujando encima del valor nuevo.
        for viejo in rotulo_caja.submobjects:
            viejo.set_opacity(0.0)
        rotulo_caja.submobjects = list(_parche(nuevo, papel, 0.16).submobjects)

    if movimiento == "tangente":
        punto = Dot(radius=0.085).set_fill(col.error, 1).set_stroke(col.formulas, 2)
        recta = Line(LEFT, RIGHT).set_stroke(col.tenue, 6)
        largo = (der - izq) * 0.42
        lee = "pendiente" in marcas

        def vivo(t: float) -> None:
            x = a + _suave(t) * (b - a)
            y, m = f.y(x), f.derivada(x)
            if y is None or m is None or not (y0 <= y <= y1):
                punto.set_opacity(0.0)
                recta.set_stroke(opacity=0.0)
                encender(x)
                return
            centro = p(x, y)
            # La pendiente en pantalla no es la de los datos: cada eje tiene su propia escala.
            direccion = np.array([escala_x, m * escala_y, 0.0])
            direccion /= float(np.linalg.norm(direccion))
            ini, fin = _recortar(centro, direccion, largo, caja)
            if float(np.linalg.norm(fin - ini)) < 1e-6:
                fin = ini + direccion * 1e-3
            recta.put_start_and_end_on(fijo(ini), fijo(fin))
            # Plana se ve tenue; subiendo va al acento y bajando al rojo: el signo de m también se ve.
            inclinacion = min(abs(m) * escala_y / escala_x / 1.5, 1.0)
            destino = col.acento if m >= 0 else col.error
            recta.set_stroke(ManimColor(col.tenue).interpolate(ManimColor(destino), inclinacion), opacity=1.0)
            punto.move_to(fijo(centro)).set_opacity(1.0)
            encender(x)
            if lee:
                escribir(f"m = {_numero_latex(m)}")

        piezas: list[Mobject] = [*halos, recta, punto]
        if lee:
            piezas.append(rotulo_caja)
        return _Viva(piezas=piezas, aparece=[recta, punto, *([rotulo_caja] if lee else [])], vivo=vivo)

    if movimiento == "horizontal":
        recta_h = Line(LEFT, RIGHT).set_stroke(col.acento, 5.5)
        max_cortes = 4
        puntos_corte = [
            Dot(radius=0.085).set_fill(col.acento, 1).set_stroke(col.formulas, 2).set_opacity(0.0)
            for _ in range(max_cortes)
        ]
        guias_corte = [
            DashedLine(UP * 0.1, DOWN * 0.1, dash_length=0.08, buff=0).set_stroke(col.acento, 2.8, 0.0)
            for _ in range(max_cortes)
        ]
        lee = "cortes" in marcas
        base_y = min(max(eje, aba), arr)
        x_tol = (f.rango_x[1] - f.rango_x[0]) * 0.035

        def cortes_en_y(y_obj: float) -> list[float]:
            rx0, rx1 = f.rango_x
            n_m = 240
            dx = (rx1 - rx0) / n_m
            candidatos: list[float] = []
            for i in range(n_m):
                xa = rx0 + i * dx
                xb = xa + dx
                ya = f.y(xa)
                yb = f.y(xb)
                if ya is not None and abs(ya - y_obj) < 1e-5:
                    candidatos.append(xa)
                if ya is not None and yb is not None and (ya - y_obj) * (yb - y_obj) <= 0:
                    if abs(yb - ya) > 1e-9:
                        xc = xa + (y_obj - ya) / (yb - ya) * (xb - xa)
                        candidatos.append(xc)
                    elif i == n_m - 1 and abs(yb - y_obj) < 1e-5:
                        candidatos.append(xb)
            agrupados: list[float] = []
            for xc in sorted(candidatos):
                if not agrupados or abs(xc - agrupados[-1]) >= x_tol:
                    agrupados.append(xc)
                else:
                    err_prev = abs((f.y(agrupados[-1]) or 0.0) - y_obj)
                    err_curr = abs((f.y(xc) or 0.0) - y_obj)
                    if err_curr < err_prev:
                        agrupados[-1] = xc
            return agrupados[:max_cortes]

        def vivo(t: float) -> None:
            x_guia = a + _suave(t) * (b - a)
            y_obj = f.y(x_guia)
            if y_obj is None or not (y0 <= y_obj <= y1):
                recta_h.set_stroke(opacity=0.0)
                for idx in range(max_cortes):
                    puntos_corte[idx].set_opacity(0.0)
                    guias_corte[idx].set_stroke(opacity=0.0)
                encender(x_guia)
                return
            xs_c = cortes_en_y(y_obj)
            es_multiple = len(xs_c) >= 2
            color_h = col.error if es_multiple else col.exito
            y_pantalla = p(f.rango_x[0], y_obj)[1]
            recta_h.put_start_and_end_on(
                fijo(np.array([izq, y_pantalla, 0.0])),
                fijo(np.array([der, y_pantalla, 0.0])),
            ).set_stroke(color_h, 5.5, opacity=0.95)
            for idx in range(max_cortes):
                if idx < len(xs_c):
                    xk = xs_c[idx]
                    pk = fijo(en_caja(xk, y_obj))
                    pk_eje = fijo(np.array([p(xk, 0.0)[0], base_y, 0.0]))
                    puntos_corte[idx].move_to(pk).set_fill(color_h, 1.0).set_opacity(1.0)
                    if float(np.linalg.norm(pk - pk_eje)) > 0.06:
                        guias_corte[idx].put_start_and_end_on(pk_eje, pk).set_stroke(
                            color_h, 2.8, opacity=0.8
                        )
                    else:
                        guias_corte[idx].set_stroke(opacity=0.0)
                else:
                    puntos_corte[idx].set_opacity(0.0)
                    guias_corte[idx].set_stroke(opacity=0.0)
            encender(x_guia)
            if lee:
                n_c = len(xs_c)
                if n_c >= 2:
                    escribir(f"{n_c} cortes (NO 1 a 1)")
                elif n_c == 1:
                    escribir("1 corte (SÍ 1 a 1)")
                else:
                    escribir("0 cortes")

        piezas_h: list[Mobject] = [*halos, *guias_corte, recta_h, *puntos_corte]
        if lee:
            piezas_h.append(rotulo_caja)
        return _Viva(
            piezas=piezas_h,
            aparece=[recta_h, *([rotulo_caja] if lee else [])],
            vivo=vivo,
        )

    # —— El área: se llena de izquierda a derecha, con la partición marcando los tramos ——————
    base = min(max(eje, aba), arr)
    positivo = VMobject().set_fill(col.acento, 0.38).set_stroke(width=0)
    negativo = VMobject().set_fill(col.error, 0.32).set_stroke(width=0)
    barrido = Line(UP, DOWN).set_stroke(col.acento, 4)
    tramos = 8
    particion = [Line(UP, DOWN).set_stroke(col.formulas, 2.5, 0.0) for _ in range(tramos - 1)]
    cortes = [a + (b - a) * k / tramos for k in range(1, tramos)]
    lee = "area" in marcas
    muestras = 64

    def relleno(x_fin: float, signo: float) -> list[np.ndarray]:
        xs = [a + (x_fin - a) * i / muestras for i in range(muestras + 1)]
        arriba_ = []
        for x in xs:
            y = f.y(x) or 0.0
            y = max(y, 0.0) if signo > 0 else min(y, 0.0)
            arriba_.append(fijo(en_caja(x, y)))
        return [
            fijo(np.array([p(a, 0.0)[0], base, 0.0])),
            *arriba_,
            fijo(np.array([p(x_fin, 0.0)[0], base, 0.0])),
        ]

    def vivo(t: float) -> None:
        x = a + _suave(t) * (b - a)
        x = max(x, a + (b - a) * 1e-3)
        positivo.set_points_as_corners(relleno(x, 1.0))
        negativo.set_points_as_corners(relleno(x, -1.0))
        y = f.y(x) or 0.0
        barrido.set_stroke(col.error if y < -1e-6 else col.acento, 4)
        barrido.put_start_and_end_on(
            fijo(np.array([p(x, 0.0)[0], base, 0.0])), fijo(en_caja(x, y)) + np.array([0.0, 1e-4, 0.0])
        )
        for linea, xc in zip(particion, cortes, strict=True):
            yc = f.y(xc) or 0.0
            linea.put_start_and_end_on(
                fijo(np.array([p(xc, 0.0)[0], base, 0.0])), fijo(en_caja(xc, yc)) + np.array([0.0, 1e-4, 0.0])
            )
            linea.set_stroke(opacity=0.55 if xc <= x else 0.0)
        encender(x)
        if lee:
            escribir(f"A ≈ {_numero_latex(f.area(a, x))}")

    piezas = [negativo, positivo, *particion, *halos, barrido]
    if lee:
        piezas.append(rotulo_caja)
    return _Viva(piezas=piezas, aparece=[barrido, *([rotulo_caja] if lee else [])], vivo=vivo)


# ------------------------------------------------------------------------------------------
# 2 · Diagrama de fuerzas
# ------------------------------------------------------------------------------------------


def diagrama_fuerzas(
    vectores: list[str],
    col: Any,
    ancho: float,
    alto: float,
    cuerpo: str = "bloque",
    angulo: float | None = None,
    descomponer: bool = False,
    papel: str = "#FFFFFF",
) -> Dibujo:
    """El cuerpo en el centro y una flecha por fuerza, con su símbolo en la punta."""
    inclinacion = PI * (angulo or 0) / 180
    # «plano» es la dirección en la que el cuerpo se desliza; «normal», perpendicular a él.
    plano = np.array([np.cos(inclinacion), -np.sin(inclinacion), 0.0])
    normal = np.array([-plano[1], plano[0], 0.0])
    cuelga = cuerpo == "bola"
    apoyo = np.array([0.0, -0.2, 0.0])  # el centro de la bola; el bloque recalcula su apoyo abajo

    if cuelga:
        cuerpo_m = Circle(radius=0.48).set_fill(col.panel, 1).set_stroke(col.formulas, 4).move_to(apoyo)
        soporte = VGroup()
    else:
        alto_b, ancho_b = 0.82, 1.15
        # La rampa se corta donde lo pide la franja: a 45° dos metros de plano no caben en 3,3 de alto.
        largo = min(ancho * 0.42, (alto / 2 - 0.3) / max(float(np.sin(inclinacion)), 0.3))
        base = np.array([0.0, -0.42 if angulo else -0.41, 0.0])  # el punto medio de la superficie
        # El bloque se sube por el plano: si queda a mitad de rampa, su peso cae encima del ángulo.
        contacto = base - plano * (0.35 * largo if angulo else 0.0)
        apoyo = contacto + normal * (alto_b / 2)  # el bloque apoya: su centro queda más arriba
        cuerpo_m = (
            Rectangle(width=ancho_b, height=alto_b)
            .set_fill(col.panel, 1)
            .set_stroke(col.formulas, 4)
            .rotate(-inclinacion)
            .move_to(apoyo)
        )
        ribera = base + plano * largo
        soporte = VGroup(
            Line(ribera, base - plano * largo, buff=0).set_stroke(col.tenue, 5),
        )
        if angulo:  # el ángulo se mide contra el horizontal, como en el cuaderno
            horizontal = DashedLine(ribera, ribera + LEFT * (1.2 + 0.7 * np.tan(inclinacion)))
            horizontal.set_stroke(col.tenue, 3)
            arco = Arc(radius=0.7, start_angle=PI - inclinacion, angle=inclinacion, arc_center=ribera)
            arco.set_stroke(col.tenue, 3)
            rincon = c.texto(f"{_numero_latex(angulo)}°", 20, SEMIBOLD, col.texto)
            rincon.move_to(
                ribera + np.array([np.cos(PI - inclinacion / 2), np.sin(PI - inclinacion / 2), 0]) * 1.05
            )
            soporte += VGroup(horizontal, arco, _parche(rincon, papel, 0.15))

    flechas, etiquetas = VGroup(), VGroup()
    for simbolo in vectores:
        modo = _DIRECCIONES[simbolo]
        if cuelga:
            d = {"abajo": DOWN, "cuerda": UP, "normal": UP}.get(modo, RIGHT)
        elif modo == "abajo":
            d = DOWN
        elif modo == "normal":
            d = normal
        elif modo == "contra_plano":
            d = -plano
        elif modo == "cuerda":
            d = -plano if angulo else RIGHT
        else:
            d = plano
        d = np.array([float(v) for v in d])
        inicio = apoyo + d * (0.55 if cuelga else 0.18)
        # El peso va en rojo (es la fuerza que todos olvidan); las demás, en el color de los títulos.
        tinta = col.error if simbolo == "P" else col.titulos
        flecha = Arrow(inicio, inicio + d * 1.05, buff=0, stroke_width=7, max_tip_length_to_length_ratio=0.25)
        flecha.set_stroke(tinta, 7).set_fill(tinta, 1)
        etiqueta = c.ecuacion(simbolo, 30, col.formulas).move_to(flecha.get_end() + d * 0.3)
        flechas.add(flecha)
        etiquetas.add(_parche(etiqueta, papel, 0.2))

    if descomponer and angulo and not cuelga:
        # El peso partido en dos, como en el cuaderno: una a lo largo del plano y otra clavada en él.
        # Nacen del mismo punto que el P para que se vea que son el mismo peso mirado de otro lado.
        sen, cos = float(np.sin(inclinacion)), float(np.cos(inclinacion))
        inicio_p = apoyo + DOWN * 0.18
        partes = [
            (plano, sen, r"P\,\mathrm{sen}\,\theta"),
            (-normal, cos, r"P\,\mathrm{cos}\,\theta"),
        ]
        for d, factor, tex in partes:
            punta = inicio_p + d * (1.05 * factor)
            componente = Arrow(inicio_p, punta, buff=0, stroke_width=5, max_tip_length_to_length_ratio=0.22)
            componente.set_stroke(col.tenue, 5).set_fill(col.tenue, 1)
            rotulo = c.ecuacion(tex, 24, col.texto).move_to(punta + d * 0.32)
            flechas.add(componente)
            etiquetas.add(_parche(rotulo, papel, 0.2))

    todo = VGroup(*soporte, cuerpo_m, flechas, etiquetas).set_z_index(1)
    _encajar(todo, ancho, alto)
    return Dibujo(
        mobs=todo,
        trazo=[*flechas, soporte[0]] if len(soporte) else [*flechas],
        aparece=[cuerpo_m, *etiquetas, *soporte[1:]],
    )


# ------------------------------------------------------------------------------------------
# 3 · Circuito
# ------------------------------------------------------------------------------------------


def circuito(
    fuente: float,
    resistencias: list[float],
    col: Any,
    ancho: float,
    alto: float,
    arreglo: str = "serie",
    papel: str = "#FFFFFF",
) -> Dibujo:
    """La malla, la batería y cada resistencia con su valor escrito al lado.

    En **serie** las resistencias se reparten por el cable de arriba y la pila corta el de la
    izquierda; en **paralelo** cada resistencia va en su propia rama entre las dos barras
    verticales, y la pila cuelga del cable de abajo (si fuera una sola malla, las ramas de arriba
    y de abajo se unirían con un cable limpio y sería un cortocircuito dibujado).
    """
    n = len(resistencias)
    w, h = ancho * 0.68, min(alto * 0.62, 2.2)
    izq, der, arriba, abajo = -w / 2, w / 2, h / 2, -h / 2

    cables, cajas, rotulos = VGroup(), VGroup(), VGroup()

    def linea(p, q) -> None:
        cables.add(Line(p, q, buff=0).set_stroke(col.formulas, 5))

    def resistencia(x: float, y: float, largo: float, alto_caja: float, i: int, rotulo_en) -> None:
        cajas.add(
            Rectangle(width=largo, height=alto_caja)
            .set_fill(papel, 1)
            .set_stroke(col.formulas, 4)
            .move_to([x, y, 0])
        )
        rotulo = c.ecuacion(f"R_{i} = {_numero_latex(resistencias[i - 1])}\\,\\Omega", 22, col.formulas)
        rotulo.move_to([*rotulo_en, 0])
        # El rótulo va sobre el papel, no sobre un cable: lleva su propio parche detrás.
        fondo, rotulo = _parche(rotulo, papel, 0.18)
        cajas.add(fondo)
        rotulos.add(rotulo)

    def pila(x: float, y: float, cable_vertical: bool) -> VGroup:
        """Las dos placas —una larga y una corta— perpendiculares al cable, y el hueco que lo corta."""
        largo, corto = 0.52, 0.26
        if cable_vertical:
            placas = VGroup(
                Line([x - largo / 2, y + 0.18, 0], [x + largo / 2, y + 0.18, 0]),
                Line([x - corto / 2, y - 0.18, 0], [x + corto / 2, y - 0.18, 0]),
            )
            corte = Rectangle(width=0.85, height=0.62)
        else:
            placas = VGroup(
                Line([x - 0.18, y - largo / 2, 0], [x - 0.18, y + largo / 2, 0]),
                Line([x + 0.18, y - corto / 2, 0], [x + 0.18, y + corto / 2, 0]),
            )
            corte = Rectangle(width=0.62, height=0.85)
        corte.set_fill(papel, 1).set_stroke(width=0).move_to([x, y, 0])
        return VGroup(corte, placas.set_stroke(col.formulas, 6))

    if arreglo == "serie":
        marco = Rectangle(width=w, height=h).set_stroke(col.formulas, 5).set_fill(opacity=0)
        cables.add(marco)
        pila_grupo = pila(izq, 0, cable_vertical=True)
        paso = w / (n + 1)
        for i in range(1, n + 1):
            x = izq + i * paso
            # con 4 resistencias no caben los rótulos uno al lado del otro: se alternan arriba/abajo
            arriba_rotulo = arriba + 0.5 if (n > 3 and i % 2 == 0) else arriba - 0.5
            resistencia(x, arriba, min(0.8, paso * 0.7), 0.34, i, [x, arriba_rotulo])
        rotulo_fuente = c.ecuacion(f"V = {_numero_latex(fuente)}\\,\\text{{V}}", 24, col.tenue)
        rotulo_fuente.move_to([izq + rotulo_fuente.width / 2 + 0.15, abajo - 0.42, 0])
    else:
        ramas = list(np.linspace(arriba, abajo + 0.62, n))
        paso = ramas[0] - ramas[1] if n > 1 else h
        linea([izq, abajo, 0], [izq, arriba, 0])
        linea([der, abajo, 0], [der, arriba, 0])
        for y in ramas:
            linea([izq, y, 0], [der, y, 0])
        linea([izq, abajo, 0], [der, abajo, 0])
        pila_grupo = pila(0, abajo, cable_vertical=False)
        for i, y in enumerate(ramas, 1):
            caja = min(0.8, w * 0.16)
            # El rótulo se escribe por encima de su rama, no encima del cable.
            resistencia(0, y, caja, min(0.34, paso * 0.5), i, [caja / 2 + 0.75, y + 0.28])
        rotulo_fuente = c.ecuacion(f"V = {_numero_latex(fuente)}\\,\\text{{V}}", 24, col.tenue)
        rotulo_fuente.move_to([0, abajo - 0.45, 0])

    todo = VGroup(cables, cajas, pila_grupo, rotulos, rotulo_fuente)
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=[*cables], aparece=[*cajas, *pila_grupo, *rotulos, rotulo_fuente])


# ------------------------------------------------------------------------------------------
# 4 · Polígono regular
# ------------------------------------------------------------------------------------------


# Cuántas veces se estira el salto del centroide al dibujarlo: la lupa entra después sobre el mismo
# punto, pero en el plano general el corrimiento real desaparece. El dibujo escribe el factor.
SALTO_AMPLIFICADO = 5


def poligono_regular(
    figura: Poligono,
    marcas: list[str],
    col: Any,
    ancho: float,
    alto: float,
    papel: str = "#FFFFFF",
    agujero: tuple[float, float, float] | None = None,
    angulo: float | None = None,
) -> Dibujo:
    """La figura cerrada de un solo trazo, con la medida del lado escrita y las marcas del guion.

    Se dibuja con circunradio 1 y se agranda hasta la franja, así el tamaño en pantalla no depende
    de si el lado del guion mide 4 cm o 4 km. Cada medida va encima de su línea con su parche de
    papel (el mismo truco de las resistencias): en el cuaderno el número se escribe pegado a la raya.

    `agujero` es el (diámetro, x, y) que devolvió `Visual.perforacion()`, en las unidades del lado:
    lo que sale es una placa perforada, con el círculo abierto para que el centro se vea vacío.

    `angulo` inclina la placa sobre una rampa, en grados: la lámina gira sobre su arista de apoyo y el
    plano y la vertical del peso (`vertical` en `marcas`) se dibujan derechos, porque el vuelco se decide
    contra el suelo y no contra la placa.
    """
    puntas = [np.array([x / figura.radio, y / figura.radio, 0.0]) for x, y in figura.vertices]
    xs, ys = [p[0] for p in puntas], [p[1] for p in puntas]
    escala = min(ancho * 0.58 / (max(xs) - min(xs)), alto * 0.66 / (max(ys) - min(ys)))
    esquinas = [p * escala for p in puntas]
    centro = np.zeros(3)

    abajo = min(p[1] for p in esquinas)
    de_base = [p for p in esquinas if abs(p[1] - abajo) < 1e-6]
    izq_base, der_base = min(de_base, key=lambda p: p[0]), max(de_base, key=lambda p: p[0])
    arriba = max(p[1] for p in esquinas)
    i_punta = max(
        (i for i, p in enumerate(esquinas) if abs(p[1] - arriba) < 1e-6), key=lambda i: esquinas[i][0]
    )
    punta, vecino = esquinas[i_punta], esquinas[i_punta - 1]  # el vecino gira hacia la derecha

    # El giro de la rampa se declara acá y se aplica al final: las marcas se calculan en el marco de la
    # placa, derechas como siempre, y después la lámina y sus números viajan juntos. Con `angulo` en cero
    # todo esto es la identidad y el dibujo plano sale exacto como salía.
    apoyo = (izq_base + der_base) / 2.0  # la arista que pisa: sobre ella rueda la placa
    raso = PI * float(angulo or 0.0) / 180.0
    cos_r, sin_r = float(np.cos(raso)), float(np.sin(raso))
    cuesta = np.array([cos_r, -sin_r, 0.0])  # por acá se baja: la rampa cae a la derecha, como en fuerzas

    def ladea(p: np.ndarray) -> np.ndarray:
        """Un punto del dibujo plano, ya con la placa girada (su identidad si la rampa está en cero)."""
        v = np.asarray(p, dtype=float) - apoyo
        return apoyo + np.array([cos_r * v[0] + sin_r * v[1], -sin_r * v[0] + cos_r * v[1], 0.0])

    contorno = Polygon(*esquinas, color=col.formulas, stroke_width=6).set_fill(col.formulas, 0.07)
    rayas, parches, rótulos = [contorno], VGroup(), VGroup()
    puntos = [Dot(p, radius=0.045, color=col.formulas) for p in esquinas]

    # La boca se calcula una sola vez: las marcas del agujero la necesitan antes de que el trazo la dibuje.
    centro_h = radio_h = None
    diametro = x_h = y_h = 0.0
    if agujero is not None:
        diametro, x_h, y_h = agujero
        centro_h = np.array([x_h / figura.radio, y_h / figura.radio, 0.0]) * escala
        radio_h = max((diametro / 2.0) / figura.radio * escala, 0.05)

    pares: list[VGroup] = []  # cada número con su parche, para moverlos juntos si la placa se ladea

    def _poner(rotulo) -> None:
        fondo, rotulo = _parche(rotulo, papel, 0.16)
        parches.add(fondo)
        rótulos.add(rotulo)
        pares.append(VGroup(fondo, rotulo))

    def medida(texto: str, donde: np.ndarray, tam: float = 24) -> None:
        _poner(c.texto(texto, tam, SEMIBOLD, col.texto).move_to(donde))

    banda: list[dict[str, Any]] = []

    def medida_banda(texto: str, x_deseada: float, tam: float = 21, guía=None) -> None:
        """Encarga un número para la banda sobre la placa; la fila se asienta al final, centrada.

        Los guiones piden varias marcas en el mismo cuadro y todas quieren esa franja: ancladas a su x
        natural se escriben unas encima de otras, y corridas siempre a la derecha se salen del panel.
        Guardando el pedido y repartiendo la fila al cerrar, los números quedan centrados y cada guía
        se dibuja hacia el sitio donde terminó su número.
        """
        banda.append({"texto": texto, "x": x_deseada, "tam": tam, "guía": guía})

    def _asentar_banda() -> None:
        if not banda:
            return
        pedidos = [(p, c.texto(p["texto"], p["tam"], SEMIBOLD, col.texto)) for p in banda]
        aire = 0.24
        filas: list[list] = []
        for pedido, rotulo in pedidos:
            if filas:
                lleno = sum(r.width for _, r in filas[-1]) + aire * len(filas[-1])
                if lleno + rotulo.width > ancho * 0.94:
                    filas.append([])
            if not filas:
                filas.append([])
            filas[-1].append((pedido, rotulo))
        for n, fila in enumerate(filas):
            total = sum(r.width for _, r in fila) + aire * (len(fila) - 1)
            x = -total / 2.0
            for pedido, rotulo in fila:
                centro = x + rotulo.width / 2.0
                _poner(rotulo.move_to([centro, arriba + 0.42 + 0.53 * n, 0.0]))
                if pedido["guía"] is not None:
                    pedido["guía"](centro, n)
                x += rotulo.width + aire

    def medida_afuera(texto: str, ancla: np.ndarray, rumbo: np.ndarray, tam: float = 24) -> None:
        """La etiqueta arranca apenas pasada una ancla, con su borde mirando hacia la figura.

        Se alinea por el borde y no por el centro porque el rumbo puede ser diagonal: centrada, la
        mitad del número vuelve a caer sobre las aristas que quería dejar libres.
        """
        rotulo = c.texto(texto, tam, SEMIBOLD, col.texto)
        # El aire no es un número fijo: contra más diagonal el rumbo, menos avanza por eje, y el
        # parche de papel mide 0,16 por lado. Con 0,23 sobre el eje dominante el borde del parche
        # siempre queda más allá de la ancla.
        paso = 0.23 / max(abs(float(rumbo[0])), abs(float(rumbo[1])), 1e-6)
        rotulo.move_to(np.asarray(ancla, dtype=float) + rumbo * paso, aligned_edge=-rumbo)
        _poner(rotulo)

    def raya(tinta: str, p, q) -> None:
        linea = DashedLine(p, q, buff=0).set_stroke(tinta, 4)
        rayas.append(linea)

    # La medida del lado, colgada de la base: es el dato que el guion trajo de casa.
    if raso:
        # Con rampa, debajo de la placa vive el plano con su arco y su grado: el lado sube a la banda.
        medida_banda(f"{_numero_latex(figura.lado)}{_sufijo(figura)}", 0.0, 26)
    else:
        medida(
            f"{_numero_latex(figura.lado)}{_sufijo(figura)}",
            [(izq_base[0] + der_base[0]) / 2, abajo - 0.36, 0.0],
            26,
        )

    if figura.lados == 4 or "altura" in marcas:
        # En el cuadrado o cuando se pide altura: muestra el lado vertical izquierdo bien afuera para no topar con el centro.
        # Se mide contra el punto más ancho de la placa, no contra la base: en el hexágono la esquina izquierda
        # avanza más que el pie y el parche se comería las dos aristas que llegan a ella.
        medida(
            f"{_numero_latex(figura.lado)}{_sufijo(figura)}",
            [min(p[0] for p in esquinas) - 0.85, (abajo + arriba) / 2, 0.0],
            22,
        )

    if "perimetro" in marcas:
        # Arriba, donde no hay nada: n lados iguales dan la vuelta entera.
        total = figura.lados * figura.lado
        medida_banda(
            f"P = {figura.lados} · {_numero_latex(figura.lado)} = {_numero_latex(total)}{_sufijo(figura)}",
            0.0,
            24,
        )

    if "area" in marcas:
        # El área no cabe adentro de un hexágono: «A = 1039,23 mm²» mide casi lo que la placa de lado a
        # lado, y el parche se comería las dos esquinas. Vive en la banda, como el perímetro.
        medida_banda(f"A = {_numero_latex(figura.area())}{_sufijo(figura)}²", 0.0)
    if "apotema" in marcas:
        pie = (izq_base + der_base) / 2  # la apotema baja recta desde el centro hasta el medio de la base
        raya(col.acento, centro, pie)
        # El número, colgado del pie y no encima de la raya: adentro de la figura no hay papel limpio
        # para un «a ≈ 17,32 mm» en un pentágono, y el parche se comería las dos aristas vecinas.
        if raso:
            medida_banda(f"a ≈ {_numero_latex(figura.apotema)}{_sufijo(figura)}", 0.0)
        else:
            medida(f"a ≈ {_numero_latex(figura.apotema)}{_sufijo(figura)}", [pie[0], abajo - 0.78, 0.0])
        # La escuadra del pie dice, sin palabras, que la apotema cae a plomo sobre el lado.
        canto = min(0.15, float(np.linalg.norm(pie - centro)) * 0.3)
        escuadra = VMobject(color=col.acento, stroke_width=3)
        escuadra.set_points_as_corners(
            [pie + RIGHT * canto, pie + RIGHT * canto + UP * canto, pie + UP * canto]
        )
        rayas.append(escuadra)
    if "radio" in marcas:
        raya(col.acento, centro, punta)
        # Más allá de la punta, sobre la misma raya: adentro de la figura no hay papel limpio para el
        # número en ningún polígono de menos de seis lados, y el parche se comería dos aristas.
        afuera = punta / float(np.linalg.norm(punta))
        medida_afuera(f"R ≈ {_numero_latex(figura.radio)}{_sufijo(figura)}", punta, afuera)
    if "apotema" in marcas or "radio" in marcas:
        # En un triángulo el radio a la punta y la apotema caen en la misma raya: el punto marca el corte.
        puntos.append(Dot(centro, radius=0.06, color=col.acento))
    radio_arco = min(0.42, escala * 0.35)
    if "angulo_central" in marcas:
        # Se abre hacia arriba, entre dos radios vecinos: abajo ya están la base y la apotema.
        raya(col.tenue, centro, vecino)
        raya(col.tenue, centro, punta)
        arranque = float(np.arctan2(vecino[1], vecino[0]))
        giro = 2 * PI / figura.lados
        rayas.append(Arc(radius=radio_arco, start_angle=arranque, angle=giro).set_stroke(col.tenue, 4))
        bisección = arranque + giro / 2
        # Pegado al arco y no 0,3 más allá: el número vive dentro de la cuña, y si se aleja termina
        # apoyando el parche sobre la arista que une las dos puntas del ángulo.
        medida(
            f"{_numero_latex(figura.angulo_central)}°",
            centro + np.array([np.cos(bisección), np.sin(bisección), 0.0]) * (radio_arco + 0.13),
        )
    if "angulo_interior" in marcas:
        giro = PI * (figura.lados - 2) / figura.lados
        rayas.append(
            Arc(radius=radio_arco, start_angle=0, angle=giro, arc_center=izq_base).set_stroke(col.tenue, 4)
        )
        rincon = izq_base + np.array([np.cos(giro / 2), np.sin(giro / 2), 0.0]) * (radio_arco + 0.3)
        medida(f"{_numero_latex(figura.angulo_interior)}°", rincon)

    partes: dict[str, Any] = {}

    # El agujero entra primero, antes que las marcas: el círculo va relleno de papel, y si viniera después
    # se comería la raya de la distancia y el radio de la boca que tienen que verse atravesándolo.
    if agujero is not None:
        aro = Circle(radius=radio_h).set_fill(papel, 1).set_stroke(col.acento, 5).move_to(centro_h)
        halo = (
            Circle(radius=radio_h + 0.13)
            .set_fill(papel, 0)
            .set_stroke(col.acento, 2.8, opacity=0.75)
            .move_to(centro_h)
        )
        rayas.extend([aro, halo])
        partes["agujero"] = VGroup(aro, halo)

    def exige_boca(marca: str) -> np.ndarray:
        """Las marcas del agujero no tienen qué medir en una placa sana: el guion tiene que perforarla."""
        if centro_h is None:
            raise ValueError(
                f"«{marca}» le mide al agujero y la placa del guion no está perforada: "
                'escribe agujero: "10 mm" con su agujero_en'
            )
        return centro_h

    if "distancia_agujero" in marcas:
        # Del medio de la placa a la boca: es el brazo que la voz va a multiplicar por el área del hueco.
        boca = exige_boca("distancia_agujero")
        raya(col.tenue, centro, boca)
        # Adentro no hay papel limpio: entre el medio y la boca caben 12 mm y el número mide 16, así que
        # se escribe arriba de la placa, sobre la misma banda que usa el perímetro.
        medida_banda(
            f"d = {_numero_latex(x_h)}{_sufijo(figura)}",
            boca[0] / 2,
            # El testigo sube del brazo a su número: la fila puede correrlo y el brazo queda lejos del borde.
            guía=lambda x, n: raya(col.tenue, np.array([x, 0.0, 0.0]), np.array([x, arriba + 0.20 + 0.53 * n, 0.0])),
        )

    if "radio_boca" in marcas:
        # Se anota la boca con su «r» para que la «R» de la placa quede sola: dos radios en el mismo
        # cuadro es exactamente la frase que este video no puede decir.
        boca = exige_boca("radio_boca")
        borde = boca + np.array([0.0, radio_h, 0.0])
        raya(col.tenue, boca, borde)  # el radio, de la boca a su centro
        medida_banda(
            f"r = {_numero_latex(diametro / 2.0)}{_sufijo(figura)}",
            borde[0],
            # La fila puede correr el número a la derecha: la guía dobla y lo va a buscar, si no flota.
            guía=lambda x, n: raya(col.tenue, borde, np.array([x, arriba + 0.20 + 0.53 * n, 0.0])),
        )

    if "centroide" in marcas:
        x_bar, y_bar = figura.baricentro(diametro, x_h, y_h) if agujero is not None else (0.0, 0.0)
        salto = np.array([x_bar / figura.radio, y_bar / figura.radio, 0.0]) * escala
        if agujero is None:
            corrida = centro
        else:
            # Un milímetro en una placa de cuarenta son nueve píxeles: el punto se corre amplificado y
            # el dibujo lo declara, porque si no la lámina miente sobre cuánto se corrió de verdad.
            corrida = centro + salto * SALTO_AMPLIFICADO
        bloques: list[Any] = []
        if agujero is not None:
            # El anillo tenue es el centro de antes: sin él, «se corrió» no se puede ver contra nada.
            fantasma = Circle(radius=0.085).set_stroke(col.tenue, 3).set_fill(opacity=0).move_to(centro)
            rayas.append(fantasma)
            bloques.append(fantasma)
            # La flecha se detiene antes del punto: si le llega encima, la punta se come el punto de después.
            flecha = Arrow(
                centro, corrida - (corrida - centro) * 0.30, buff=0.02, max_tip_length_to_length_ratio=0.35
            )
            rayas.append(flecha.set_stroke(col.acento, 4))
            bloques.append(flecha)
            medida(f"×{SALTO_AMPLIFICADO}", corrida + np.array([0.0, -0.42, 0.0]), 17)
        señal = Dot(corrida, radius=0.075, color=col.acento)
        puntos.append(señal)  # va en los puntos, no solo en la parte: si no, nunca se pinta
        bloques.append(señal)
        partes["centroide"] = VGroup(*bloques)
        # El número sale por el lado contrario al agujero, afuera de la placa: la flecha ya apunta hacia
        # allá y adentro no hay banda limpia entre el medio y la boca.
        borde_izq = min(p[0] for p in esquinas)
        medida(
            f"x̄ = {_numero_firmado_a_voz(x_bar)}{_sufijo(figura)}",
            [borde_izq - 1.12, corrida[1], 0.0],
            21,
        )

    if "entre_caras" in marcas:
        if figura.lados % 2:
            raise ValueError(
                f"un polígono de {figura.lados} lados no tiene caras paralelas: anota la apotema y "
                "duplica ese número a mano, o usa una placa de lados pares"
            )
        pie = (izq_base + der_base) / 2
        raya(col.acento, pie, -pie)  # por simetría, el opuesto del pie es el centro de la cara de arriba
        medida(f"2a = {_numero_latex(2 * figura.apotema)}{_sufijo(figura)}", [0.0, arriba + 0.42, 0.0], 21)

    if "entre_esquinas" in marcas:
        if figura.lados % 2:
            raise ValueError(
                f"un polígono de {figura.lados} lados no tiene esquinas opuestas: anota el radio y "
                "duplica ese número a mano, o usa una placa de lados pares"
            )
        raya(col.acento, punta, -punta)
        medida(
            f"2R = {_numero_latex(2 * figura.radio)}{_sufijo(figura)}",
            [punta[0] + 0.45, arriba + 0.42, 0.0],
            21,
        )

    # La rampa: la lámina gira sobre su arista de apoyo. El giro vale cero sin `angulo`, así que el resto
    # del dibujo —incluida la plomada— se calcula una sola vez y la placa plana sale exacta como siempre.
    if raso:
        VGroup(contorno, *rayas[1:], *puntos).rotate(-raso, about_point=apoyo)
        for par in pares:
            # Dos giros que se anulan en el glifo y se suman en el sitio: el número acompaña a su arista
            # sin chuecarse, que es lo que un «20 mm» torcido a veinte grados no puede hacer.
            par.rotate(-raso, about_point=apoyo)
            par.rotate(raso, about_point=par.get_center())
        izq_r, der_r = ladea(izq_base), ladea(der_base)
        canto = float(np.linalg.norm(der_r - izq_r))
        ribera = der_r + cuesta * canto * 0.9  # el extremo bajo, donde se abre el ángulo
        rayas.append(Line(izq_r - cuesta * canto * 0.3, ribera, buff=0).set_stroke(col.tenue, 5))
        rayas.append(DashedLine(ribera, ribera + LEFT * canto, buff=0).set_stroke(col.tenue, 3))
        radio_rampa = min(0.42, escala * 0.30)
        rayas.append(
            Arc(radius=radio_rampa, start_angle=PI - raso, angle=raso, arc_center=ribera).set_stroke(col.tenue, 3)
        )
        # El grado no se estampa en la cuña entre el plano y su horizontal: a la escala del cuadro ese hueco
        # mide menos que el papel del número y la raya sale cortada. Va en la banda, en la misma fila del lado.
        medida_banda(f"rampa {_numero_latex(angulo)}°", 0.0, 21)
        arriba = max(ladea(p)[1] for p in esquinas)  # la banda de números sube sobre la placa ladeada

    if "vertical" in marcas:
        # La plomada del peso: baja a plomo desde el centro de la placa hasta el plano. Si su pie cae
        # entre las dos esquinas de apoyo la lámina se sostiene; si se pasa, vuelca. Eso es lo que se ve.
        colgante = ladea(centro)
        pie = apoyo + cuesta * ((colgante[0] - apoyo[0]) / cos_r)
        plomo = DashedLine(colgante, pie, buff=0).set_stroke(col.error, 5)
        señal = Dot(pie, radius=0.055, color=col.error)
        rayas.append(plomo)
        puntos.append(señal)
        partes["vertical"] = VGroup(plomo, señal)

    _asentar_banda()
    # Las guías se pintan sobre los parches: un número que roza una raya no puede borrarla, y el trazo que
    # pasa por detrás del glifo se lee como la línea cortada de un plano. El contorno de la placa no: ese
    # queda bajo el papel, y por eso las etiquetas se colocan aparte de las aristas.
    todo = VGroup(contorno, parches, *rayas[1:], *puntos, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=rayas, aparece=[*puntos, *rótulos], partes=partes)


def _puntos_copo_koch(radio: float = 1.6, iteraciones: int = 3) -> list[np.ndarray]:
    iteraciones = max(0, min(3, iteraciones))
    angulos = [np.pi / 2, np.pi / 2 - 2 * np.pi / 3, np.pi / 2 - 4 * np.pi / 3]
    puntos = [np.array([radio * np.cos(a), radio * np.sin(a), 0.0]) for a in angulos]
    cos60 = 0.5
    sin60 = np.sqrt(3) / 2.0
    for _ in range(iteraciones):
        nuevos = []
        n = len(puntos)
        for i in range(n):
            p0 = puntos[i]
            p3 = puntos[(i + 1) % n]
            v = p3 - p0
            p1 = p0 + v / 3.0
            p2 = p0 + 2.0 * v / 3.0
            v_pico = np.array([
                v[0] / 3.0 * cos60 - v[1] / 3.0 * sin60,
                v[0] / 3.0 * sin60 + v[1] / 3.0 * cos60,
                0.0,
            ])
            pico = p1 + v_pico
            nuevos.extend([p0, p1, pico, p2])
        puntos = nuevos
    return puntos


def copo_koch(
    iteracion: int,
    col: Any,
    ancho: float,
    alto: float,
    anotar: list[str] | None = None,
    papel: str = "#05070B",
) -> Dibujo:
    """Fractal del Copo de Nieve de Helge von Koch (1904).

    Demuestra la paradoja geométrica: perímetro divergente P → ∞ dentro de un área finita acotada A < (8/5) A₀.
    """
    iteracion = max(0, min(3, int(iteracion if iteracion is not None else 3)))
    radio_base = 1.55
    pts = _puntos_copo_koch(radio=radio_base, iteraciones=iteracion)
    copo = Polygon(*pts).set_stroke(col.acento, 3.0).set_fill(col.acento, 0.22)

    # 1. Borde acotado envolvente: círculo circunscrito punteado
    circulo_circ = Circle(radius=radio_base + 0.05, color=col.cuadricula)
    circulo = DashedVMobject(circulo_circ, num_dashes=36).set_stroke(col.cuadricula, 1.8, opacity=0.45)
    rotulo_circulo = c.texto("Área Acotada Finita", 14, MEDIUM, col.tenue).move_to([0, -radio_base - 0.35, 0])

    # 2. Triángulo base original de referencia (si iteracion > 0)
    tri_base = None
    if iteracion > 0:
        pts_base = _puntos_copo_koch(radio=radio_base, iteraciones=0)
        tri_base = Polygon(*pts_base).set_stroke(col.tenue, 1.6, opacity=0.35)

    # 3. Telemetría y badges técnicos (Consola Blackprint / Noche)
    badge_iter = c.texto(f"ITERACIÓN n = {iteracion}", 18, c.ULTRABOLD, col.acento).move_to([0, radio_base + 0.45, 0])
    lados_n = 3 * (4**iteracion)
    badge_lados = c.texto(f"N = {lados_n} lados", 15, SEMIBOLD, col.titulos).move_to([-1.85, radio_base + 0.1, 0])
    badge_perim = c.texto("P → ∞", 16, c.ULTRABOLD, col.acento).move_to([1.85, radio_base + 0.1, 0])

    piezas = [copo, circulo, rotulo_circulo, badge_iter, badge_lados, badge_perim]
    if tri_base is not None:
        piezas.insert(0, tri_base)

    todo = VGroup(*piezas)
    _encajar(todo, ancho, alto)

    dib = Dibujo(
        mobs=todo,
        trazo=[copo],
        aparece=[circulo, rotulo_circulo, badge_iter, badge_lados, badge_perim] + ([tri_base] if tri_base is not None else []),
    )
    dib.registrar_parte("copo", copo)
    dib.registrar_parte("fractal", copo)
    dib.registrar_parte("perimetro", badge_perim)
    dib.registrar_parte("infinito", badge_perim)
    dib.registrar_parte("area", copo)
    dib.registrar_parte("lados", badge_lados)
    dib.registrar_parte("frontera", copo)
    if tri_base is not None:
        dib.registrar_parte("triangulo", tri_base)
    return dib


def triangulo_rectangulo(
    figura: TrianguloRectangulo,
    marcas: list[str],
    col: Any,
    ancho: float,
    alto: float,
    papel: str = "#FFFFFF",
) -> Dibujo:
    """Un triángulo rectángulo con su ángulo recto destacado y las medidas de catetos e hipotenusa.

    Ideal para explicar el Teorema de Pitágoras, relaciones métricas y trigonometría básica.
    """
    a = max(float(figura.cateto_a), 0.1)
    b = max(float(figura.cateto_b), 0.1)

    escala = min((ancho * 0.50) / a, (alto * 0.60) / b)
    w = a * escala
    h = b * escala

    # Vértices centrados en la franja
    P0 = np.array([-w / 2, -h / 2, 0.0])  # Esquina recta (inferior izquierda)
    P1 = np.array([w / 2, -h / 2, 0.0])   # Extremo base (inferior derecha)
    P2 = np.array([-w / 2, h / 2, 0.0])   # Vértice superior (superior izquierda)

    contorno = Polygon(P0, P1, P2, color=col.formulas, stroke_width=6).set_fill(col.formulas, 0.08)
    rayas: list[Mobject] = [contorno]
    parches, rótulos = VGroup(), VGroup()
    puntos = [Dot(p, radius=0.045, color=col.formulas) for p in (P0, P1, P2)]

    partes_tri: dict[str, Mobject] = {}

    def medida(texto: str, donde: np.ndarray, tam: float = 24, color_texto: Any = None) -> VGroup:
        if not texto:
            return VGroup()
        rotulo = c.texto(texto, tam, SEMIBOLD, color_texto or col.texto).move_to(donde)
        fondo, rotulo = _parche(rotulo, papel, 0.16)
        parches.add(fondo)
        rótulos.add(rotulo)
        return VGroup(fondo, rotulo)

    # 1. Ángulo recto en P0
    canto = min(0.32, w * 0.22, h * 0.22)
    escuadra = VMobject(color=col.acento, stroke_width=4)
    escuadra.set_points_as_corners([
        P0 + RIGHT * canto,
        P0 + RIGHT * canto + UP * canto,
        P0 + UP * canto,
    ])
    rayas.append(escuadra)
    punto_recto = Dot(P0 + (RIGHT + UP) * (canto / 2), radius=0.04, color=col.acento)
    puntos.append(punto_recto)
    partes_tri["angulo_recto"] = VGroup(escuadra, punto_recto)
    partes_tri["recto"] = partes_tri["angulo_recto"]
    partes_tri["angulo"] = partes_tri["angulo_recto"]
    partes_tri["rectangulo"] = partes_tri["angulo_recto"]

    # 2. Cateto a (horizontal, abajo)
    rot_a = medida(figura.rotulo_a, (P0 + P1) / 2 + DOWN * 0.40, 22)
    if len(rot_a):
        partes_tri["cateto a"] = rot_a
        partes_tri["cateto_a"] = rot_a
        partes_tri["base"] = rot_a
        partes_tri["a"] = rot_a
        if "3" in figura.rotulo_a:
            partes_tri["tres"] = rot_a
            partes_tri["3"] = rot_a
        if "6" in figura.rotulo_a:
            partes_tri["seis"] = rot_a
            partes_tri["6"] = rot_a
        for w_a in figura.rotulo_a.lower().replace("=", " ").replace("cm", "").split():
            if len(w_a) >= 1:
                partes_tri[w_a] = rot_a

    # 3. Cateto b (vertical, izquierda)
    es_incognita_b = "?" in figura.rotulo_b or "¿" in figura.rotulo_b
    color_b = col.error if es_incognita_b else col.exito
    rot_b = medida(figura.rotulo_b, (P0 + P2) / 2 + LEFT * 0.52, 22, color_texto=color_b)
    if len(rot_b):
        partes_tri["cateto b"] = rot_b
        partes_tri["cateto_b"] = rot_b
        partes_tri["altura"] = rot_b
        partes_tri["b"] = rot_b
        if es_incognita_b:
            partes_tri["incognita"] = rot_b
            partes_tri["falta"] = rot_b
            partes_tri["hallar"] = rot_b
            partes_tri["otro cateto"] = rot_b
        if "6" in figura.rotulo_b:
            partes_tri["seis"] = rot_b
            partes_tri["6"] = rot_b
        if "8" in figura.rotulo_b:
            partes_tri["ocho"] = rot_b
            partes_tri["8"] = rot_b
        for w_b in figura.rotulo_b.lower().replace("=", " ").replace("cm", "").replace("¿", "").replace("?", "").split():
            if len(w_b) >= 1:
                partes_tri[w_b] = rot_b

    # 4. Hipotenusa c (diagonal, normal hacia afuera)
    norma = float(np.hypot(w, h))
    normal_afuera = np.array([h / norma, w / norma, 0.0])
    rot_c = medida(figura.rotulo_c, (P1 + P2) / 2 + normal_afuera * 0.46, 22)
    if len(rot_c):
        partes_tri["hipotenusa"] = rot_c
        partes_tri["c"] = rot_c
        if "10" in figura.rotulo_c:
            partes_tri["diez"] = rot_c
            partes_tri["10"] = rot_c
        for w_c in figura.rotulo_c.lower().replace("=", " ").replace("cm", "").split():
            if len(w_c) >= 1:
                partes_tri[w_c] = rot_c

    todo = VGroup(contorno, *rayas[1:], parches, *puntos, rótulos)
    partes_tri["triangulo"] = todo
    partes_tri["area"] = todo
    partes_tri["área"] = todo
    partes_tri["nueve"] = todo
    partes_tri["9"] = todo
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=rayas, aparece=[*puntos, *rótulos], partes=partes_tri)


# ------------------------------------------------------------------------------------------
# 5 · Tiro parabólico
# ------------------------------------------------------------------------------------------


LARGO_COMPONENTE = 0.7  # el largo máximo de vx y vy dentro del dibujo


def proyectil(
    figura: Proyectil, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """El vuelo completo: la bola recorre la parábola en el tiempo real y la estela queda.

    La guía tenue deja ver hacia dónde va; las componentes de la velocidad crecen y cambian de color
    con la bola: ``vx`` no cambia nunca y ``vy`` se apaga hasta invertirse en la bajada.
    """
    # El 0,55 deja aire bajo el suelo para que la flecha de vy quepa cuando apunta hacia abajo.
    escala = min(ancho * 0.9 / figura.alcance, alto * 0.55 / figura.altura)
    gravedad = 2 * figura.vertical / figura.tiempo
    mitad = figura.alcance * escala / 2

    def posicion(t: float) -> np.ndarray:
        return np.array(
            [
                figura.horizontal * t * escala - mitad,
                (figura.vertical * t - gravedad * t * t / 2) * escala,
                0.0,
            ]
        )

    izquierda, derecha = posicion(0.0), posicion(figura.tiempo)
    cima = posicion(figura.tiempo / 2)

    suelo = Line(izquierda + LEFT * 0.3, derecha + RIGHT * 0.3, buff=0).set_stroke(col.tenue, 5)
    curva = VMobject().set_points_smoothly([posicion(figura.tiempo * i / 48) for i in range(49)])
    curva.set_stroke(col.tenue, 3)
    rayas: list = [suelo, curva]
    parches, rótulos = VGroup(), VGroup()
    # Lo que el motor resolvió a partir de la velocidad y el ángulo, no lo que el guion dio.
    derivadas: list[Mobject] = []

    def medida(texto: str, donde: np.ndarray, tam: float = 22) -> list[Mobject]:
        rotulo = c.texto(texto, tam, SEMIBOLD, col.texto).move_to(donde)
        fondo, rotulo = _parche(rotulo, papel, 0.16)
        parches.add(fondo)
        rótulos.add(rotulo)
        return [fondo, rotulo]

    # La flecha del lanzamiento sale del punto de partida, con su ángulo contra el suelo.
    rad = float(np.arctan2(figura.vertical, figura.horizontal))
    direccion = np.array([np.cos(rad), np.sin(rad), 0.0])
    lanzamiento = Arrow(
        izquierda, izquierda + direccion * 1.1, buff=0, stroke_width=7, max_tip_length_to_length_ratio=0.25
    )
    lanzamiento.set_stroke(col.error, 7).set_fill(col.error, 1)
    rayas.append(lanzamiento)
    arco = Arc(radius=0.55, start_angle=0, angle=rad, arc_center=izquierda).set_stroke(col.tenue, 3)
    rayas.append(arco)
    medida(f"{_numero_latex(figura.angulo)}°", izquierda + np.array([0.95, 0.16, 0.0]))
    if "alcance" in marcas:
        derivadas += medida(f"d ≈ {_numero_latex(figura.alcance)}{_sufijo_proyectil(figura)}", derecha + DOWN * 0.36, 24)
    if "tiempo" in marcas:
        # Bajo el suelo, al centro: el alcance va en la punta derecha.
        derivadas += medida(f"t ≈ {_numero_latex(figura.tiempo)} s", np.array([0.0, izquierda[1] - 0.36, 0.0]), 24)
    if "altura_maxima" in marcas:
        bajada = DashedLine(cima, cima * np.array([1.0, 0.0, 1.0]), buff=0).set_stroke(col.acento, 4)
        rayas.append(bajada)
        derivadas += medida(
            f"h ≈ {_numero_latex(figura.altura)}{_sufijo_proyectil(figura)}",
            cima + np.array([0.95, -0.3, 0.0]),
            24,
        )

    bola = Dot(radius=0.075).set_fill(col.acento, 1).set_stroke(width=0)
    aparece: list[Mobject] = [bola]
    vectores: list[Arrow] = []
    etiquetas = VGroup()
    if "componentes" in marcas:
        vx = Arrow(
            izquierda,
            izquierda + RIGHT * LARGO_COMPONENTE,
            buff=0,
            stroke_width=5,
            max_tip_length_to_length_ratio=0.22,
        )
        vy = Arrow(
            izquierda,
            izquierda + UP * LARGO_COMPONENTE,
            buff=0,
            stroke_width=5,
            max_tip_length_to_length_ratio=0.22,
        )
        vectores = [vx, vy]
        etiquetas = VGroup(
            c.texto("vx", 20, SEMIBOLD, col.texto),
            c.texto("vy", 20, SEMIBOLD, col.texto),
        )
        aparece.extend([*vectores, etiquetas])
    aparece.extend(rótulos)

    todo = VGroup(suelo, curva, *rayas[2:], *vectores, parches, rótulos, etiquetas, bola)
    fijo, desplazamiento = _encaje(todo, ancho, alto)

    def vivo(p: float) -> None:
        t = p * figura.tiempo
        centro = fijo(posicion(t))
        bola.move_to(centro)
        if not vectores:
            return
        vx, vy = vectores
        vy_actual = figura.vertical - gravedad * t
        rapidez_x = abs(figura.horizontal) / figura.velocidad
        rapidez_y = abs(vy_actual) / figura.velocidad
        _apuntar(
            vx,
            centro,
            RIGHT * figura.horizontal,
            LARGO_COMPONENTE * rapidez_x,
            _color_de_magnitud(col, rapidez_x),
        )
        _apuntar(
            vy,
            centro,
            UP * (vy_actual if abs(vy_actual) > 1e-9 else 1.0),
            LARGO_COMPONENTE * rapidez_y,
            _color_de_magnitud(col, rapidez_y),
        )
        rotulo_vx, rotulo_vy = etiquetas
        rotulo_vx.move_to(centro + RIGHT * (LARGO_COMPONENTE * rapidez_x + 0.18))
        rotulo_vy.move_to(centro + UP * np.sign(vy_actual or 1.0) * (LARGO_COMPONENTE * rapidez_y + 0.18))

    vivo(0.0)
    estela = _estela(bola, col.acento, 5)
    todo.add(estela)
    return Dibujo(
        mobs=todo,
        trazo=rayas,
        aparece=aparece,
        vivo=vivo,
        arranque=_planteo_tapando(derivadas),
        duracion=figura.tiempo,
        estela=estela,
        desplazamiento=desplazamiento,
    )


# ------------------------------------------------------------------------------------------
# 5 bis · Optimización en vivo: los ángulos que se prueban hasta dar en el blanco
# ------------------------------------------------------------------------------------------
#
# El dibujo ES la búsqueda: un tiro por intento, el anterior quedando tenue, y el número que falta
# escribiéndose solo. Dos cosas lo sostienen:
#   · La escala la fija el BLANCO, nunca el último intento. Si cada arco encuadrara el suyo, la cámara
#     se movería 24 veces seguidas (Lección 42: ``camara: quieta``).
#   · Los rótulos que cambian se reescriben con la guarda de ``leer()``: un número por frame dejaría
#     letras fantasma encima del arco.

PUNTOS_ARCO = 24  # con 24 arcos superpuestos, más puntos es peso de más


def optimizacion_en_vivo(
    figura: BusquedaAngulo, col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """Los tiros de a un grado, contados, hasta que la bola alcanza el blanco.

    Cada arco sale de la misma cuenta que el reel de la pareja: ``alcance`` y ``altura`` son los números
    de ``analizar_proyectil``, así que lo que se ve en el TikTok es lo que el reel resuelve en la fórmula.
    """
    intentos = figura.intentos
    n = len(intentos)
    unidad = f" {figura.unidad}" if figura.unidad else ""

    x_sale = -3.35
    # La escala la fija la distancia MAYOR (blanco o tiro más largo), nunca el último intento: si cada
    # arco encuadrara el suyo la cámara saltaría 24 veces (Lección 42). Con un blanco corto y un tiro que
    # se pasa, mirar sólo el blanco encogía todo cuatro veces y los rótulos quedaban bajo el piso.
    alcance_max = max(figura.blanco, max(intento.alcance for intento in intentos))
    escala = (2.75 - x_sale) / alcance_max
    x_blanco = x_sale + figura.blanco * escala
    tope = max(intento.altura for intento in intentos) * escala  # el arco más alto manda la hilera de arriba

    def x_de(metros: float) -> float:
        return x_sale + metros * escala

    def punto_arco(intento: Intento, r: float) -> np.ndarray:
        return np.array([x_de(intento.alcance * r), 4 * intento.altura * r * (1.0 - r) * escala, 0.0])

    suelo = Line([x_sale - 0.10, 0.0, 0], [x_blanco + 0.55, 0.0, 0]).set_stroke(col.texto, 4)
    blanco = DashedLine(
        [x_blanco, 0.0, 0], [x_blanco, max(tope, 0.95), 0], dash_length=0.09
    ).set_stroke(col.acento, 4)
    rotulo_blanco = c.texto(f"BLANCO {_numero_latex(figura.blanco)}{unidad}", 20, SEMIBOLD, col.acento)
    rotulo_blanco.move_to([x_blanco, max(tope, 0.95) + 0.30, 0.0])

    arcos: list[VMobject] = []
    marcas: list[Line] = []
    for intento in intentos:
        arco = VMobject().set_points_smoothly([punto_arco(intento, i / PUNTOS_ARCO) for i in range(PUNTOS_ARCO + 1)])
        arco.set_stroke(col.tenue, 3, 0.0)
        arcos.append(arco)
        marca = Line([x_de(intento.alcance), -0.09, 0], [x_de(intento.alcance), 0.09, 0])
        marca.set_stroke(col.tenue, 3, 0.0)
        marcas.append(marca)

    bola = Dot(radius=0.075).set_fill(col.acento, 1).set_stroke(width=0)
    aro = Circle(radius=0.19).set_stroke(col.exito, 5)
    corchete = Line([0.0, -0.30, 0], [0.0, -0.30, 0]).set_stroke(col.error, 5)

    # Las dos hileras de arriba van ancladas a los bordes de la franja: en el estilo de letra grande
    # el conteo y el error se pisaban si se centraban con números de distinto largo. El remate entra
    # debajo del eje, en el hueco que deja el «le falta» al apagarse: nunca los dos a la vez.
    y_fila, y_linea = tope + 1.05, tope + 0.45
    remate = c.texto("¡EN EL BLANCO!", 24, BOLD, col.exito)
    remate.move_to([1.90, -0.62, 0.0])
    parche_remate = VGroup(*_parche(remate, papel, 0.14))
    parche_remate.set_opacity(0.0)

    # Los cuatro grupos que se reescriben van a la escena vacíos: ``escribe`` los va llenando.
    etiquetas: dict[str, VGroup] = {clave: VGroup() for clave in ("contador", "error", "lectura", "falta")}
    escritos: dict[str, tuple[str, str] | None] = dict.fromkeys(etiquetas)
    BORDE = 3.62  # el filo de la franja: los rótulos largos se anclan acá, no se centran

    def escribe(
        clave: str,
        texto: str | None,
        tam: int,
        peso: str,
        color: str,
        donde: np.ndarray,
        mapa: Callable[[np.ndarray], np.ndarray],
        ancla: str = "c",
    ) -> None:
        """Un rótulo que se reescribe sólo si cambia el número o el color: nada de letras fantasma."""
        grupo = etiquetas.setdefault(clave, VGroup())
        pos = np.asarray(donde, dtype=float)
        if texto is None:
            if escritos.get(clave) is not None:
                escritos[clave] = None
                grupo.set_opacity(0.0)
            return
        if escritos.get(clave) == (texto, color, round(float(pos[0]), 4), round(float(pos[1]), 4)):
            return
        escritos[clave] = (texto, color, round(float(pos[0]), 4), round(float(pos[1]), 4))
        nuevo = c.texto(texto, tam, peso, color)
        nuevo.scale(_escala(mapa))
        centro = mapa(np.asarray(donde, dtype=float))
        if ancla == "l":
            centro = centro + np.array([nuevo.width / 2.0, 0.0, 0.0])
        elif ancla == "r":
            centro = centro - np.array([nuevo.width / 2.0, 0.0, 0.0])
        nuevo.move_to(centro)
        # Se cambian los hijos, no se usa become(): con otro número de letras become() rellena con
        # copias y quedan letras fantasma. Los hijos viejos además se apagan: Manim arma la lista de
        # lo que pinta al empezar cada animación y los seguiría dibujando encima del valor nuevo.
        for viejo in grupo.submobjects:
            viejo.set_opacity(0.0)
        # La holgura del papel va en la escala final: escrita a tamaño de diseño, cada reescritura
        # pasaba el borde que midió ``_encaje`` (en Ubuntu, cuaderno_del_profe se pasaba por 0,0003).
        grupo.submobjects = list(_parche(nuevo, papel, 0.14 * _escala(mapa)).submobjects)

    todo = VGroup(
        suelo,
        blanco,
        parche_remate,
        *arcos,
        *marcas,
        corchete,
        *etiquetas.values(),
        bola,
        aro,
    )
    parche_blanco = VGroup(*_parche(rotulo_blanco, papel, 0.14))
    todo.add(parche_blanco)

    def pintar(p: float, mapa: Callable[[np.ndarray], np.ndarray]) -> None:
        k = min(int(p * n), n - 1)
        dentro = min(max(p * n - k, 0.0), 1.0)
        intento = intentos[k]
        gano = k == n - 1 and intento.alcance >= figura.blanco
        for i, (arco, marca) in enumerate(zip(arcos, marcas, strict=True)):
            if i < k:  # el rastro de lo descartado: se ve la secuencia, no una bolita saltando
                arco.set_stroke(col.tenue, 3, 0.40)
                marca.set_stroke(col.tenue, 3, 0.60)
            elif i == k:
                arco.set_stroke(col.exito if gano else col.acento, 5, 1.0)
                marca.set_stroke(col.exito if gano else col.acento, 4, 1.0)
            else:
                arco.set_stroke(col.tenue, 3, 0.0)
                marca.set_stroke(col.tenue, 3, 0.0)
        bola.move_to(mapa(punto_arco(intento, dentro)))
        falta = figura.blanco - intento.alcance
        if falta > 0:
            corchete.set_stroke(opacity=1.0)
            corchete.set_points_as_corners([mapa([x_de(intento.alcance), -0.30, 0.0]), mapa([x_blanco, -0.30, 0.0])])
            escribe(
                "falta",
                f"le falta {_numero_de_a_voz(falta)}{unidad}",
                20,
                SEMIBOLD,
                col.error,
                np.array([(x_de(intento.alcance) + x_blanco) / 2.0, -0.62, 0.0]),
                mapa,
            )
        else:
            corchete.set_stroke(opacity=0.0)  # colapsado con trazo vivo dejaba un punto rojo bajo el eje
            corchete.set_points_as_corners([mapa([0.0, -0.30, 0.0]), mapa([0.0, -0.30, 0.0])])
            escribe("falta", None, 20, SEMIBOLD, col.error, np.array([0.0, -0.62, 0.0]), mapa)
        a = min(max((dentro - 0.75) / 0.2, 0.0), 1.0) if gano else 0.0
        aro.set_stroke(opacity=a)
        parche_remate.set_opacity(a)
        escribe(
            "contador",
            f"INTENTO {k + 1} DE {n}",
            22,
            BOLD,
            col.acento,
            np.array([-BORDE, y_fila, 0.0]),
            mapa,
            ancla="l",
        )
        escribe(
            "error",
            f"ERROR {_numero_de_a_voz(intento.desvio)}%",
            22,
            BOLD,
            col.exito if gano else col.texto,
            np.array([BORDE, y_fila, 0.0]),
            mapa,
            ancla="r",
        )
        escribe(
            "lectura",
            f"ÁNGULO {_numero_latex(intento.angulo)}° · ALCANCE {_numero_de_a_voz(intento.alcance)}{unidad}",
            20,
            SEMIBOLD,
            col.tenue,
            np.array([-BORDE, y_linea, 0.0]),
            mapa,
            ancla="l",
        )

    # El encaje mira los rótulos ya escritos: si se miden después, se salen de la franja y el encaje
    # nunca los cuenta (el verde de la prueba mentía). Con el mapa crudo quedan en su sitio de diseño.
    crudo: Callable[[np.ndarray], np.ndarray] = lambda punto: np.asarray(punto, dtype=float)
    pintar(0.0, crudo)
    fijo, desplazamiento = _encaje(todo, ancho, alto)
    aro.move_to(fijo([x_blanco, 0.0, 0.0]))

    def vivo(p: float) -> None:
        pintar(p, fijo)

    vivo(1.0)  # la miniatura del panel muestra la búsqueda resuelta

    def arranque() -> None:
        """El planteo: el primer intento fallido, con el blanco sin tocar. La búsqueda la corre el paso.

        Su reloj no es «físico» (se estira a la voz del paso), así que el dibujo es quien tiene que pedir
        el planteo: él sabe que la última prueba entrando al blanco es la respuesta y hay que taparla.
        """
        vivo(0.0)

    dib = Dibujo(
        mobs=todo,
        trazo=[suelo, blanco],
        aparece=[parche_blanco, bola],
        vivo=vivo,
        arranque=arranque,
        duracion=n * SEGUNDOS_INTENTO,
        fisico=False,
        desplazamiento=desplazamiento,
    )
    dib.registrar_parte("blanco", blanco)
    for clave, grupo in etiquetas.items():
        dib.registrar_parte(clave, grupo)
    dib.registrar_parte("remate", parche_remate)
    dib.registrar_parte("corchete", corchete)
    dib.registrar_parte("rotulo_blanco", parche_blanco)
    _registrar_numero(dib, figura.blanco, parche_blanco)
    for angulo, arco in zip([i.angulo for i in intentos], arcos, strict=True):
        _registrar_numero(dib, angulo, arco)
    return dib


# ------------------------------------------------------------------------------------------
# 5 ter · Carrera A/B: dos cuerpos sueltos desde la misma altura
# ------------------------------------------------------------------------------------------


def carrera_ab(
    figura: Carrera, col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """Dos carriles unidos por una regla: mientras caen, la regla se mantiene horizontal.

    La pose no interpola entre dos dibujos, pregunta ``figura.altura_en`` cuadro a cuadro. Así la
    igualdad de alturas no depende de que la animación dure lo justo: aunque la voz sea más corta y
    el recorrido se corte, ningún cuadro muestra a una bola adelantada. Los dos radios son iguales a
    propósito — si uno fuera más gordo, «tocan el suelo» dependería del tamaño y no de la caída.
    """
    x_a, x_b = -1.25, 1.25
    y_suelo, y_tope = 0.0, 2.55
    radio = 0.11
    lado = 2.45
    x_medida = -2.15
    ancho_barra = 0.34
    unidad = f" {figura.unidad}" if figura.unidad else ""

    def centro_en(restante: float) -> float:
        """Altura en pantalla de un cuerpo al que le quedan ``restante`` metros por caer."""
        frac = min(max(restante / figura.altura, 0.0), 1.0)
        return (y_suelo + radio) + (y_tope - y_suelo - radio) * frac

    suelo = Line([-lado, y_suelo, 0.0], [lado, y_suelo, 0.0]).set_stroke(col.texto, 4)
    salida = DashedLine([-lado, y_tope, 0.0], [lado, y_tope, 0.0], dash_length=0.10).set_stroke(col.tenue, 3)
    carril_a, carril_b = [
        Line([x, y_tope, 0.0], [x, y_suelo, 0.0]).set_stroke(col.tenue, 3.4, 0.45) for x in (x_a, x_b)
    ]
    # Lo caído, no la pista: cada barra nace arriba del todo y mide cero en el cuadro 0, así el tramo
    # que falta por caer queda como la parte clara del carril.
    barra_a = Rectangle(width=ancho_barra, height=0.02).set_fill(col.acento, 0.20).set_stroke(col.acento, 2.2, 0.45)
    barra_b = barra_a.copy()
    medida = DashedLine([x_medida, y_suelo, 0.0], [x_medida, y_tope, 0.0], dash_length=0.10).set_stroke(
        col.acento, 3
    )

    rotulo_altura = _parche(c.texto(f"{_numero_latex(figura.altura)}{unidad}", 24, BOLD, col.acento), papel, 0.12)
    rotulo_altura.move_to([x_medida, (y_suelo + y_tope) / 2.0, 0.0])
    rotulo_meta = _parche(c.texto("META", 19, SEMIBOLD, col.tenue), papel, 0.10)
    rotulo_meta.move_to([lado - 0.42, y_suelo + 0.34, 0.0])

    fichas: list[tuple[Any, VGroup]] = []
    for rival, x in zip(figura.rivales, (x_a, x_b), strict=True):
        ficha = _parche(c.texto(rival.etiqueta, 25, BOLD, col.texto), papel, 0.14)
        ficha.move_to([x, y_tope + 0.44, 0.0])
        fichas.append((rival, ficha))

    cuerpo_a = Dot(radius=radio).set_fill(col.acento, 1).set_stroke(width=0)
    cuerpo_b = Dot(radius=radio).set_fill(col.acento, 1).set_stroke(width=0)
    empate = Line([x_a, y_tope, 0.0], [x_b, y_tope, 0.0]).set_stroke(col.acento, 3.5, 0.9)

    # El reloj se reescribe solo cuando cambia el número: Manim congela al empezar cada animación la
    # lista de lo que pinta, así que un tiempo viejo sin apagar quedaría dibujado encima del nuevo.
    # Va bajo su propia regla de altura, en el borde del pie: el resto de esa fila es de la creencia.
    reloj = VGroup()
    escrito: list[str] = [""]

    def pinta_reloj(t: float, mapa: Callable[[np.ndarray], np.ndarray]) -> None:
        texto = f"t = {_numero_de_a_voz(t)} s"
        if texto == escrito[0]:
            return
        escrito[0] = texto
        for viejo in reloj.submobjects:
            viejo.set_opacity(0.0)
        nuevo = c.texto(texto, 24, BOLD, col.texto)
        nuevo.scale(_escala(mapa))
        nuevo.move_to(mapa(np.array([x_medida, y_suelo - 0.45, 0.0])))
        # La holgura del papel también va en la escala final: escrita a tamaño de diseño, cada
        # reescritura asomaba el rótulo unos milímetros fuera de la franja que midió ``_encaje``.
        reloj.submobjects = list(_parche(nuevo, papel, 0.14 * _escala(mapa)).submobjects)

    remate = _parche(
        c.texto(f"JUNTOS · {_numero_latex(figura.tiempo)} s", 26, BOLD, col.exito), papel, 0.16
    )
    remate.move_to([0.0, 1.25, 0.0])

    # Lo que se desmiente es la creencia, no uno de los cuerpos: los dos llegan juntos y se quedan
    # igual de visibles. El letrero del mito sí se apaga, y sólo al tocar el suelo.
    chip_mito: VGroup | None = None
    if figura.mito:
        chip_mito = _parche(c.texto(f"✗ {figura.mito}", 22, BOLD, col.error, mayus=True), papel, 0.12)

    todo = VGroup(
        suelo,
        salida,
        carril_a,
        carril_b,
        medida,
        rotulo_altura,
        rotulo_meta,
        *[ficha for _, ficha in fichas],
        empate,
        reloj,
        remate,
        barra_a,
        barra_b,
        cuerpo_a,
        cuerpo_b,
    )
    if chip_mito is not None:
        todo.add(chip_mito)

    def pintar(p: float, mapa: Callable[[np.ndarray], np.ndarray]) -> None:
        fraccion = min(max(p, 0.0), 1.0)
        t = figura.tiempo * fraccion
        y = centro_en(figura.altura_en(t))
        llegaron = fraccion >= 1.0
        pa = mapa(np.array([x_a, y, 0.0]))
        pb = mapa(np.array([x_b, y, 0.0]))
        cuerpo_a.move_to(pa)
        cuerpo_b.move_to(pb)
        # Las barras se redibujan con los puntos ya encajados, igual que la regla: un rectángulo
        # estirado a altura cero se sale de su propio encuadre y mentiría sobre lo caído.
        for barra, x in ((barra_a, x_a), (barra_b, x_b)):
            cantos = [
                mapa(np.array([x + dx, y_tope, 0.0]))
                for dx in (-ancho_barra / 2.0, ancho_barra / 2.0)
            ]
            bases = [
                mapa(np.array([x + dx, y, 0.0]))
                for dx in (-ancho_barra / 2.0, ancho_barra / 2.0)
            ]
            barra.set_points_as_corners([cantos[0], bases[0], bases[1], cantos[1], cantos[0]])
        # La regla se traza con los puntos ya encajados: una línea punteada re-posicionada dejaría
        # sus guiones en el cuadro anterior, y el verde entra sólo al tocar, como en el resto del canal.
        empate.set_points_as_corners([pa, pb])
        color = col.exito if llegaron else col.acento
        for cuerpo in (cuerpo_a, cuerpo_b):
            cuerpo.set_fill(color, 1)
        empate.set_stroke(color, 4.2 if llegaron else 3.5, 0.9)
        pinta_reloj(t, mapa)
        remate.set_opacity(1.0 if llegaron else 0.0)
        if chip_mito is not None:
            chip_mito.set_opacity(0.35 if llegaron else 1.0)

    # El encaje mira los rótulos ya escritos: medidos después se salen de la franja y nunca se cuentan.
    crudo: Callable[[np.ndarray], np.ndarray] = lambda punto: np.asarray(punto, dtype=float)
    pintar(0.0, crudo)
    if chip_mito is not None:
        # El pie de la carrera se lee de izquierda a derecha: el reloj, bajo su propia regla de altura,
        # y la creencia a su lado. El reloj se mide en su cuadro más ancho («t = 2,02 s», no «t = 0 s»)
        # y el letrero se acomoda por su borde izquierdo: lo largo que sea lo decide el guion.
        pintar(1.0, crudo)
        borde = float(reloj.get_right()[0]) + 0.22
        pintar(0.0, crudo)
        chip_mito.move_to([borde + chip_mito.width / 2.0, y_suelo - 0.45, 0.0])
    fijo, desplazamiento = _encaje(todo, ancho, alto)

    def vivo(p: float) -> None:
        pintar(p, fijo)

    vivo(1.0)  # la miniatura del panel muestra el final de la carrera, no el arranque
    dib = Dibujo(
        mobs=todo,
        trazo=[suelo, salida, medida],
        aparece=[rotulo_altura, rotulo_meta, empate, carril_a, carril_b, *[ficha for _, ficha in fichas]],
        vivo=vivo,
        duracion=figura.tiempo,
        fisico=True,
        desplazamiento=desplazamiento,
    )
    if chip_mito is not None:
        dib.aparece.append(chip_mito)
        dib.registrar_parte("mito", chip_mito)
    dib.registrar_parte("cuerpo_a", cuerpo_a)
    dib.registrar_parte("cuerpo_b", cuerpo_b)
    dib.registrar_parte("suelo", suelo)
    dib.registrar_parte("salida", salida)
    dib.registrar_parte("carril_a", carril_a)
    dib.registrar_parte("carril_b", carril_b)
    dib.registrar_parte("barra_a", barra_a)
    dib.registrar_parte("barra_b", barra_b)
    dib.registrar_parte("empate", empate)
    dib.registrar_parte("reloj", reloj)
    dib.registrar_parte("remate", remate)
    dib.registrar_parte("altura", rotulo_altura)
    _registrar_numero(dib, figura.altura, rotulo_altura)
    for rival, ficha in fichas:
        dib.registrar_parte(rival.etiqueta, ficha)
        if rival.masa is not None:
            _registrar_numero(dib, rival.masa, ficha)
    return dib


# ------------------------------------------------------------------------------------------
# 6 · Círculo trigonométrico
# ------------------------------------------------------------------------------------------


def circulo_trig(
    figura: AnguloTrig, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """El radio girado hasta el ángulo: el seno es su sombra vertical y el coseno la horizontal.

    Los tres segmentos se dibujan sobre el mismo círculo, así «sen 30° = 0,5» deja de ser un
    número suelto y pasa a ser un alto que se ve.
    """
    radio = min(alto * 0.4, ancho * 0.2)
    rad = float(np.radians(figura.grados))
    punto = np.array([radio * float(np.cos(rad)), radio * float(np.sin(rad)), 0.0])

    if "complejo" in marcas:
        # Plano Complejo de Argand auto-explicativo (La Prueba del Mudo):
        eje_h = Arrow([-radio - 0.5, 0, 0], [radio + 0.8, 0, 0], buff=0, stroke_width=3, max_tip_length_to_length_ratio=0.15).set_color(col.tenue)
        eje_v = Arrow([0, -radio - 0.4, 0], [0, radio + 0.7, 0], buff=0, stroke_width=3, max_tip_length_to_length_ratio=0.15).set_color(col.tenue)
        circulo = Circle(radius=radio).set_stroke(col.cuadricula, 2.5, opacity=0.7)
        rayas_c: list = [eje_h, eje_v, circulo]
        parches, rótulos, puntos_vivos = VGroup(), VGroup(), []

        def medida_c(texto: str, donde: np.ndarray, tam: float = 22, color_t: Any = None) -> None:
            c_txt = color_t if color_t is not None else col.texto
            rotulo = c.texto(texto, tam, BOLD if color_t is not None else SEMIBOLD, c_txt).move_to(donde)
            fondo, rotulo = _parche(rotulo, papel, 0.16)
            parches.add(fondo)
            rótulos.add(rotulo)

        # Rótulos de ejes: Re e Im
        medida_c("Re", np.array([radio + 0.95, 0.28, 0.0]), tam=24, color_t=col.acento)
        medida_c("Im", np.array([0.38, radio + 0.75, 0.0]), tam=24, color_t=col.acento)

        p_uno = np.array([radio, 0.0, 0.0])
        p_menos_uno = np.array([-radio, 0.0, 0.0])
        p_i = np.array([0.0, radio, 0.0])

        medida_c("+1", p_uno + np.array([0.15, -0.32, 0.0]), tam=22)
        puntos_vivos.append(Dot(p_uno, radius=0.06, color=col.texto))

        if figura.grados >= 90:
            medida_c("+i", p_i + np.array([-0.30, 0.22, 0.0]), tam=24, color_t=col.acento)
            puntos_vivos.append(Dot(p_i, radius=0.07, color=col.acento))

        if figura.grados >= 180:
            medida_c("-1", p_menos_uno + np.array([-0.25, -0.32, 0.0]), tam=24, color_t=col.acento)
            puntos_vivos.append(Dot(p_menos_uno, radius=0.07, color=col.acento))

        # Vector activo: flecha hacia el punto del ángulo actual
        vector = Arrow(np.zeros(3), punto, buff=0, stroke_width=6, max_tip_length_to_length_ratio=0.22).set_color(col.acento)
        rayas_c.append(vector)
        puntos_vivos.append(Dot(punto, radius=0.08, color=col.acento))

        # Arcos de rotación didácticos
        if figura.grados == 90:
            arco1 = Arc(radius=radio * 0.48, start_angle=0, angle=np.pi / 2).set_stroke(col.acento, 3.5)
            rayas_c.append(arco1)
            medida_c("× i  (90°)", np.array([radio * 0.52, radio * 0.52, 0.0]), tam=20, color_t=col.acento)
            medida_c("1 · i = i", punto + np.array([0.82, -0.18, 0.0]), tam=22, color_t=col.acento)
        elif figura.grados == 180:
            arco1 = Arc(radius=radio * 0.48, start_angle=0, angle=np.pi / 2).set_stroke(col.tenue, 2.5)
            arco2 = Arc(radius=radio * 0.48, start_angle=np.pi / 2, angle=np.pi / 2).set_stroke(col.acento, 3.5)
            rayas_c.extend([arco1, arco2])
            medida_c("× i", np.array([radio * 0.42, radio * 0.42, 0.0]), tam=18)
            medida_c("× i", np.array([-radio * 0.42, radio * 0.42, 0.0]), tam=18, color_t=col.acento)
            medida_c("i · i = i² = -1", np.array([0.0, -radio * 0.62, 0.0]), tam=24, color_t=col.acento)
        else:
            arco = Arc(radius=radio * 0.48, start_angle=0, angle=rad).set_stroke(col.acento, 3.5)
            rayas_c.append(arco)
            medida_c(f"{_numero_latex(figura.grados)}°", np.array([np.cos(rad / 2), np.sin(rad / 2), 0.0]) * radio * 0.55, tam=20)

        todo_c = VGroup(*rayas_c, parches, *puntos_vivos, rótulos)
        _encajar(todo_c, ancho, alto)
        return Dibujo(mobs=todo_c, trazo=rayas_c, aparece=[*puntos_vivos, *rótulos])

    eje_h = Line([-radio - 0.35, 0, 0], [radio + 0.8, 0, 0], buff=0).set_stroke(col.tenue, 3)
    eje_v = Line([0, -radio - 0.25, 0], [0, radio + 0.25, 0], buff=0).set_stroke(col.tenue, 3)
    circulo = Circle(radius=radio).set_stroke(col.tenue, 4)
    rayas: list = [eje_h, eje_v, circulo]
    parches, rótulos, puntos_vivos = VGroup(), VGroup(), []
    derivadas: list[Mobject] = []  # el valor de la función es la respuesta; el ángulo es el dato

    def medida(texto: str, donde: np.ndarray, tam: float = 22, derivada: bool = False) -> None:
        rotulo = c.texto(texto, tam, SEMIBOLD, col.texto).move_to(donde)
        fondo, rotulo = _parche(rotulo, papel, 0.16)
        parches.add(fondo)
        rótulos.add(rotulo)
        if derivada:
            derivadas.extend([fondo, rotulo])

    radio_linea = Line(np.zeros(3), punto, buff=0).set_stroke(col.formulas, 5)
    rayas.append(radio_linea)
    arco = Arc(radius=radio * 0.38, start_angle=0, angle=rad).set_stroke(col.tenue, 3)
    rayas.append(arco)
    mitad_arco = np.array([np.cos(rad / 2), np.sin(rad / 2), 0.0]) * radio * 0.45
    medida(f"{_numero_latex(figura.grados)}°", mitad_arco, 18)
    puntos_vivos.append(Dot(punto, radius=0.05, color=col.formulas))

    base = np.array([punto[0], 0.0, 0.0])
    if "seno" in marcas:
        seno = Line(base, punto, buff=0).set_stroke(col.error, 6)
        rayas.append(seno)
        lado = RIGHT if figura.coseno >= 0 else LEFT
        medida(f"sen = {_numero_latex(figura.seno)}", (base + punto) / 2 + lado * 0.85, derivada=True)
    if "coseno" in marcas:
        coseno = Line(np.zeros(3), base, buff=0).set_stroke(col.cuadricula, 6)
        rayas.append(coseno)
        arriba = DOWN if figura.seno >= 0 else UP
        medida(f"cos = {_numero_latex(figura.coseno)}", base / 2 + arriba * 0.3, derivada=True)
    if "tangente" in marcas and figura.tangente is not None:
        toque = np.array([radio, radio * figura.tangente, 0.0])
        pie = np.array([radio, 0.0, 0.0])
        segmento = Line(pie, toque, buff=0).set_stroke(col.acento, 6)
        alargo = DashedLine(punto, toque, buff=0).set_stroke(col.tenue, 3)
        rayas.extend([segmento, alargo])
        medida(f"tan = {_numero_latex(figura.tangente)}", (pie + toque) / 2 + RIGHT * 0.85, derivada=True)

    todo = VGroup(*rayas, parches, *puntos_vivos, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(
        mobs=todo, trazo=rayas, aparece=[*puntos_vivos, *rótulos], arranque=_planteo_tapando(derivadas)
    )


# ------------------------------------------------------------------------------------------
# 7 · Sólidos (lámina de libro)
# ------------------------------------------------------------------------------------------


def _sufijo_solido(figura: Solido, potencia: int) -> str:
    """El hueco del número: ' cm³' para el volumen, ' cm²' para el área, nada sin unidad."""
    return f" {figura.unidad}{'³' if potencia == 3 else '²'}" if figura.unidad else ""


def solido(
    figura: Solido, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """El cuerpo como en la lámina del libro: perspectiva chica, medidas acotadas y V y A escritas.

    No es un 3D de verdad: es el dibujo que el alumno reconoce del cuaderno, con el radio, la
    altura o la arista acotados y el volumen y el área que calculó ``visuales.py``.
    """
    r, h, a = figura.radio or 0.0, figura.altura or 0.0, figura.lado or 0.0
    if figura.figura == "cubo":
        alto_cuerpo, ancho_cuerpo = a, a
    else:
        alto_cuerpo = 2 * r if figura.figura == "esfera" else h
        ancho_cuerpo = 2 * r
    escala = min(alto * 0.62 / alto_cuerpo, ancho * 0.34 / ancho_cuerpo)
    R, H, A = r * escala, h * escala, a * escala
    E = R * 0.32  # la mitad del alto de las elipses: la "profundidad" que ve el ojo

    rayas: list = []
    parches, rótulos = VGroup(), VGroup()
    derivadas: list[Mobject] = []  # el área y el volumen los saca el paso, no son el planteo

    def medida(
        texto: str, donde: np.ndarray, tam: float = 22, destacada: bool = False, derivada: bool = False
    ) -> None:
        color_txt = col.acento if destacada else col.texto
        peso_txt = BOLD if destacada else SEMIBOLD
        rotulo = c.texto(texto, tam + (2 if destacada else 0), peso_txt, color_txt).move_to(donde)
        fondo, rotulo = _parche(rotulo, papel, 0.16)
        if destacada:
            fondo.set_stroke(col.acento, 2.5)
        parches.add(fondo)
        rótulos.add(rotulo)
        if derivada:
            derivadas.extend([fondo, rotulo])  # la caja resaltada se va con su número

    def acotada(p: np.ndarray, q: np.ndarray, texto: str, donde: np.ndarray, clave: str = "") -> None:
        destacada = (
            clave in marcas
            or (clave == "h" and any(m in marcas for m in ("altura", "h")))
            or (clave == "r" and any(m in marcas for m in ("radio", "r")))
            or (clave == "a" and any(m in marcas for m in ("lado", "arista", "a")))
            or (clave == "g" and any(m in marcas for m in ("generatriz", "g")))
        )
        color_linea = col.acento if destacada else col.tenue
        ancho_linea = 4.5 if destacada else 3.0
        rayas.append(DashedLine(p, q, buff=0).set_stroke(color_linea, ancho_linea))
        medida(texto, donde, 20, destacada=destacada)

    if figura.figura == "cilindro":
        tapa = Ellipse(width=2 * R, height=2 * E).move_to(UP * H / 2).set_stroke(col.formulas, 4)
        base = Ellipse(width=2 * R, height=2 * E).move_to(DOWN * H / 2).set_stroke(col.tenue, 4)
        rayas.extend([tapa, base])
        for x in (-R, R):
            rayas.append(Line([x, -H / 2, 0], [x, H / 2, 0], buff=0).set_stroke(col.formulas, 4))
        acotada(
            [0, H / 2, 0],
            [R, H / 2, 0],
            f"r = {_numero_latex(r)} {figura.unidad}".strip(),
            np.array([R / 2, H / 2 + 0.3, 0.0]),
            clave="r",
        )
        acotada(
            [-R - 0.3, -H / 2, 0],
            [-R - 0.3, H / 2, 0],
            f"h = {_numero_latex(h)} {figura.unidad}".strip(),
            np.array([-R - 0.8, 0.0, 0.0]),
            clave="h",
        )
    elif figura.figura == "cono":
        base = Ellipse(width=2 * R, height=2 * E).move_to(DOWN * H / 2).set_stroke(col.tenue, 4)
        rayas.append(base)
        for x in (-R, R):
            rayas.append(Line([0, H / 2, 0], [x, -H / 2, 0], buff=0).set_stroke(col.formulas, 4))
        acotada(
            [0, H / 2, 0],
            [0, -H / 2, 0],
            f"h = {_numero_latex(h)} {figura.unidad}".strip(),
            np.array([0.4, 0.0, 0.0]),
            clave="h",
        )
        acotada(
            [0, -H / 2, 0],
            [R, -H / 2, 0],
            f"r = {_numero_latex(r)} {figura.unidad}".strip(),
            np.array([R / 2, -H / 2 - 0.32, 0.0]),
            clave="r",
        )
        if any(m in marcas for m in ("generatriz", "g")):
            g_val = math.hypot(r, h)
            acotada(
                [0, H / 2, 0],
                [R, -H / 2, 0],
                f"g = {_numero_latex(round(g_val, 2))} {figura.unidad}".strip(),
                np.array([R / 2 + 0.45, 0.0, 0.0]),
                clave="g",
            )
    elif figura.figura == "esfera":
        rayas.append(Circle(radius=R).set_stroke(col.formulas, 4))
        rayas.append(Ellipse(width=2 * R, height=2 * E).set_stroke(col.tenue, 3))
        acotada(
            [0, 0, 0],
            [R, 0, 0],
            f"r = {_numero_latex(r)} {figura.unidad}".strip(),
            np.array([R / 2, 0.3, 0.0]),
            clave="r",
        )
    else:
        d = A * 0.38  # el desplazamiento oblicuo de la cara de atrás
        frente = [
            np.array([x - d / 2, y - d / 2, 0.0])
            for x, y in ((-A / 2, -A / 2), (A / 2, -A / 2), (A / 2, A / 2), (-A / 2, A / 2))
        ]
        atras = [p + np.array([d, d, 0.0]) for p in frente]
        rayas.append(Polygon(*frente, color=col.formulas, stroke_width=4))
        rayas.append(Polygon(*atras, color=col.tenue, stroke_width=3))
        for p, q in zip(frente, atras, strict=True):
            rayas.append(Line(p, q, buff=0).set_stroke(col.tenue, 3))
        medida(
            f"a = {_numero_latex(a)} {figura.unidad}".strip(),
            (frente[0] + frente[1]) / 2 + DOWN * 0.3,
            20,
            destacada=any(m in marcas for m in ("lado", "arista", "a")),
        )

    cuerpo = VGroup(*rayas, parches)
    columna = cuerpo.width / 2 + 1.1
    if "volumen" in marcas:
        medida(
            f"V ≈ {_numero_latex(figura.volumen)}{_sufijo_solido(figura, 3)}",
            np.array([columna, 0.32, 0.0]),
            24,
            destacada=True,
            derivada=True,
        )
    if "area" in marcas:
        medida(
            f"A ≈ {_numero_latex(figura.area)}{_sufijo_solido(figura, 2)}",
            np.array([columna, -0.32, 0.0]),
            24,
            destacada=True,
            derivada=True,
        )
    if "area_base" in marcas or "base" in marcas:
        medida(
            f"A base ≈ {_numero_latex(figura.area_base)}{_sufijo_solido(figura, 2)}",
            np.array([columna, 0.0, 0.0]),
            24,
            destacada=True,
            derivada=True,
        )

    todo = VGroup(*rayas, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(
        mobs=todo, trazo=rayas, aparece=[*rótulos], arranque=_planteo_tapando(derivadas)
    )


# ------------------------------------------------------------------------------------------
# 8 · Venn, recta numérica y probabilidad
# ------------------------------------------------------------------------------------------


def venn(
    figura: Venn, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """Los dos círculos que se cruzan con su número en cada región: el total lo saca el motor."""
    r = min(alto * 0.33, ancho * 0.15)
    d = r * 0.62
    ca, cb = np.array([-d, 0.0, 0.0]), np.array([d, 0.0, 0.0])
    circ_a = Circle(radius=r).move_to(ca).set_stroke(col.formulas, 4)
    circ_b = Circle(radius=r).move_to(cb).set_stroke(col.formulas, 4)
    rayas: list = [circ_a, circ_b]
    parches, rótulos = VGroup(), VGroup()
    derivadas: list[Mobject] = []  # el total lo saca el paso: bajo el enunciado llega tapado

    def rotulo(texto: str, donde: np.ndarray, color: str, tam: float = 24, derivada: bool = False) -> None:
        m = c.texto(texto, tam, SEMIBOLD, color).move_to(donde)
        fondo, m = _parche(m, papel, 0.16)
        parches.add(fondo)
        rótulos.add(m)
        if derivada:
            derivadas.extend([fondo, m])

    rotulo(_numero_latex(figura.solo_a), ca + LEFT * r * 0.55, col.texto, 26)
    rotulo(_numero_latex(figura.ambos), np.zeros(3), col.acento, 26)
    rotulo(_numero_latex(figura.solo_b), cb + RIGHT * r * 0.55, col.texto, 26)
    rotulo(_numero_latex(figura.fuera), np.array([d + r + 0.5, r * 0.7, 0.0]), col.tenue, 22)
    rotulo("A", ca + UP * (r + 0.28), col.tenue, 20)
    rotulo("B", cb + UP * (r + 0.28), col.tenue, 20)
    if "total" in marcas:
        rotulo(
            f"total = {_numero_latex(figura.total)}",
            np.array([0.0, -r - 0.45, 0.0]),
            col.texto,
            24,
            derivada=True,
        )

    todo = VGroup(*rayas, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(
        mobs=todo, trazo=rayas, aparece=[*rótulos], arranque=_planteo_tapando(derivadas)
    )


def recta(
    figura: Recta, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La recta con flechas de infinito, graduación, intervalo con rayado, flecha direccional y rótulos."""
    x0, x1 = figura.x0, figura.x1
    span = max(x1 - x0, 1e-6)
    w_eje = min(ancho * 0.36, 2.35)

    def px(val: float) -> float:
        return -w_eje + ((val - x0) / span) * (2.0 * w_eje)

    sx0, sx1 = -w_eje, w_eje
    eje = Line([sx0 - 0.22, 0, 0], [sx1 + 0.22, 0, 0], buff=0).set_stroke(col.tenue, 3.5)
    rayas: list = [eje]
    parches, rótulos, puntos = VGroup(), VGroup(), []

    # 1. Flechas en los extremos del eje hacia -infinito y +infinito
    flecha_eje_izq = Arrow(
        [sx0 + 0.18, 0, 0], [sx0 - 0.42, 0, 0],
        buff=0, stroke_width=3.5, color=col.tenue, max_tip_length_to_length_ratio=0.35
    )
    flecha_eje_der = Arrow(
        [sx1 - 0.18, 0, 0], [sx1 + 0.42, 0, 0],
        buff=0, stroke_width=3.5, color=col.tenue, max_tip_length_to_length_ratio=0.35
    )
    rayas.extend([flecha_eje_izq, flecha_eje_der])

    m_inf_izq = c.texto("−∞", 15, SEMIBOLD, col.tenue).move_to([sx0 - 0.52, -0.34, 0])
    f_izq, m_inf_izq = _parche(m_inf_izq, papel, 0.10)
    parches.add(f_izq)
    rótulos.add(m_inf_izq)

    m_inf_der = c.texto("+∞", 15, SEMIBOLD, col.tenue).move_to([sx1 + 0.52, -0.34, 0])
    f_der, m_inf_der = _parche(m_inf_der, papel, 0.10)
    parches.add(f_der)
    rótulos.add(m_inf_der)

    # 2. Graduación numérica y marcas del eje
    for t in _graduacion(x0, x1, maximo=6):
        xt = px(t)
        rayas.append(Line([xt, -0.09, 0], [xt, 0.09, 0], buff=0).set_stroke(col.tenue, 2.5))
        m = c.texto(_numero_latex(t), 16, SEMIBOLD, col.tenue).move_to([xt, -0.36, 0])
        fondo, m = _parche(m, papel, 0.10)
        parches.add(fondo)
        rótulos.add(m)

    # 3. Determinación del intervalo / rayo en coordenadas normalizadas de pantalla
    sa = px(figura.a)
    if figura.es_rayo:
        fin = sx1 if figura.derecha else sx0
        inicio_sol = min(sa, fin)
        fin_sol = max(sa, fin)
        trazo_base = Line([sa, 0, 0], [fin, 0, 0], buff=0).set_stroke(col.acento, 6.5)
    else:
        sb = px(figura.b) if figura.b is not None else sa
        inicio_sol = min(sa, sb)
        fin_sol = max(sa, sb)
        trazo_base = Line([inicio_sol, 0, 0], [fin_sol, 0, 0], buff=0).set_stroke(col.acento, 6.5)
    rayas.append(trazo_base)

    # 4. Franja sombreada con rayado diagonal (hatching) para el conjunto solución
    alto_franja = 0.44
    ancho_franja = max(0.12, fin_sol - inicio_sol)
    franja_sombra = (
        Rectangle(width=ancho_franja, height=alto_franja)
        .move_to([(inicio_sol + fin_sol) / 2, alto_franja / 2, 0])
        .set_fill(col.acento, 0.24)
        .set_stroke(width=0)
    )
    rayas.append(franja_sombra)

    # Rayado diagonal dentro de la franja
    rayado = VGroup()
    paso_r = 0.28
    for rx in np.arange(inicio_sol, fin_sol, paso_r):
        p1 = np.array([rx, 0.02, 0])
        p2 = np.array([min(rx + 0.22, fin_sol), alto_franja - 0.02, 0])
        rayado.add(Line(p1, p2, buff=0).set_stroke(col.acento, 2.2, opacity=0.60))
    rayas.append(rayado)

    # 5. Flecha direccional del conjunto solución si es un rayo
    flecha_dir = None
    if figura.es_rayo:
        cx = (inicio_sol + fin_sol) / 2
        cy = alto_franja * 0.52
        if figura.derecha:
            flecha_dir = Arrow(
                [cx - 0.4, cy, 0], [min(fin_sol - 0.1, cx + 0.5), cy, 0],
                buff=0, stroke_width=4.5, color=col.acento, max_tip_length_to_length_ratio=0.35
            )
        else:
            flecha_dir = Arrow(
                [cx + 0.4, cy, 0], [max(inicio_sol + 0.1, cx - 0.5), cy, 0],
                buff=0, stroke_width=4.5, color=col.acento, max_tip_length_to_length_ratio=0.35
            )
        rayas.append(flecha_dir)

    # 6. Puntos críticos destacados (abierto vs cerrado)
    def extremo(sx: float, cerrado: bool, desplazar_y: float = 0.68) -> tuple[Mobject, Mobject]:
        grp = VGroup()
        if cerrado:
            pt = Dot([sx, 0, 0], radius=0.12, color=col.acento)
            halo = Circle(radius=0.21).move_to([sx, 0, 0]).set_stroke(col.acento, 3).set_fill(opacity=0)
            grp.add(halo, pt)
            tag = c.texto("cerrado [", 13, BOLD, col.acento).move_to([sx, desplazar_y, 0])
        else:
            pt = Circle(radius=0.15).move_to([sx, 0, 0]).set_stroke(col.acento, 3.5).set_fill(papel, 1)
            grp.add(pt)
            tag = c.texto("] abierto", 13, BOLD, col.tenue).move_to([sx, desplazar_y, 0])
        f_tag, tag = _parche(tag, papel, 0.08)
        return grp, VGroup(f_tag, tag)

    mob_a, tag_a = extremo(sa, figura.incluye_a, 0.68)
    punto_a_mob = VGroup(mob_a, tag_a)
    puntos.append(mob_a)
    parches.add(tag_a[0])
    rótulos.add(tag_a[1])

    punto_b_mob = None
    if not figura.es_rayo and figura.b is not None:
        sb = px(figura.b)
        y_b = 0.68 if abs(sb - sa) > 1.15 else 1.05
        mob_b, tag_b = extremo(sb, figura.incluye_b, y_b)
        punto_b_mob = VGroup(mob_b, tag_b)
        puntos.append(mob_b)
        parches.add(tag_b[0])
        rótulos.add(tag_b[1])

    # 7. Rótulo flotante de la solución
    if figura.es_rayo:
        simbolo = "≤" if (not figura.derecha and figura.incluye_a) else (
            "≥" if (figura.derecha and figura.incluye_a) else (
                "<" if not figura.derecha else ">"
            )
        )
        texto_sol = f"x {simbolo} {_numero_latex(figura.a)}"
    else:
        texto_sol = f"[{_numero_latex(figura.a)}, {_numero_latex(figura.b)}]"

    rotulo_sol = c.texto(texto_sol, 16, BOLD, col.texto)
    pos_sol_x = (inicio_sol + fin_sol) / 2
    rotulo_sol.move_to([pos_sol_x, alto_franja + 0.32, 0])
    f_sol, rotulo_sol = _parche(rotulo_sol, papel, 0.12)
    parches.add(f_sol)
    rótulos.add(rotulo_sol)
    rotulo_sol_grupo = VGroup(f_sol, rotulo_sol)

    todo = VGroup(*rayas, *puntos, parches, rótulos)
    _encajar(todo, ancho, alto)

    dib = Dibujo(mobs=todo, trazo=rayas, aparece=[*puntos, *rótulos])

    # 8. Registro de partes para sincronización en tiempo real con la voz
    dib.registrar_parte("infinito", m_inf_izq)
    dib.registrar_parte("menos infinito", m_inf_izq)
    dib.registrar_parte("más infinito", m_inf_der)
    dib.registrar_parte("mas infinito", m_inf_der)
    dib.registrar_parte("menos tres", punto_a_mob)
    dib.registrar_parte("tres", punto_a_mob)
    dib.registrar_parte("cero", punto_a_mob)
    dib.registrar_parte(_numero_latex(figura.a).strip(), punto_a_mob)
    if punto_b_mob is not None and figura.b is not None:
        dib.registrar_parte(_numero_latex(figura.b).strip(), punto_b_mob)
        if abs(figura.b - 45.0) < 0.1:
            dib.registrar_parte("cuarenta y cinco", punto_b_mob)
            dib.registrar_parte("segundos", rotulo_sol_grupo)
    dib.registrar_parte("cerrado", punto_a_mob)
    dib.registrar_parte("abierto", punto_a_mob)
    if flecha_dir is not None:
        dib.registrar_parte("menor", flecha_dir)
        dib.registrar_parte("mayor", flecha_dir)
        dib.registrar_parte("invierte", flecha_dir)
    dib.registrar_parte("solución", rotulo_sol_grupo)
    dib.registrar_parte("solucion", rotulo_sol_grupo)
    dib.registrar_parte("conjunto", rotulo_sol_grupo)
    dib.registrar_parte("intervalo", franja_sombra)
    dib.registrar_parte("primera pasada", franja_sombra)
    dib.registrar_parte("desigualdad", franja_sombra)
    dib.registrar_parte("recta", eje)

    return dib


def probabilidad(
    figura: Probabilidad, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La urna dibujada: casos favorables con halo de acento, el resto tenue, marco y cociente vivo."""
    paso = 1.15 if figura.totales <= 4 else 0.48
    columnas = min(10, figura.totales)
    filas = -(-figura.totales // columnas)
    puntos = []
    favorables_grp = VGroup()
    descartados_grp = VGroup()
    radio_pt = 0.28 if figura.totales <= 4 else 0.14
    for i in range(figura.totales):
        x = (i % columnas - (columnas - 1) / 2) * paso
        y = ((filas - 1) / 2 - i // columnas) * paso + 0.20
        es_fav = i < figura.favorables
        color = col.exito if es_fav else col.tenue
        pt = Dot([x, y, 0], radius=radio_pt, color=color)
        if es_fav:
            halo = Circle(radius=radio_pt + 0.11).move_to([x, y, 0]).set_stroke(col.acento, 3.5)
            grp_item = VGroup(halo, pt)
            puntos.extend([halo, pt])
            favorables_grp.add(grp_item)
        else:
            puntos.append(pt)
            descartados_grp.add(pt)

    marco = Rectangle(
        width=columnas * paso + 0.95,
        height=filas * paso + 0.85,
    ).move_to([0.0, 0.20, 0.0]).set_stroke(col.acento, 2.5, 0.65)

    parches, rótulos = VGroup(), VGroup()
    dec_str = _numero_latex(round(figura.p, 2))
    pct_str = _porcentaje(figura.p)
    m = c.texto(
        f"P = {_numero_latex(figura.favorables)}/{_numero_latex(figura.totales)} = {dec_str} ({pct_str})",
        23,
        BOLD,
        col.acento,
    ).move_to([0.0, -((filas - 1) / 2) * paso - 0.62, 0.0])
    fondo, m = _parche(m, papel, 0.14)
    parches.add(fondo)
    rótulos.add(m)
    rotulo_p_grp = VGroup(fondo, m)

    todo = VGroup(marco, *puntos, parches, rótulos)
    _encajar(todo, ancho, alto)
    dib = Dibujo(mobs=todo, trazo=[marco, *puntos], aparece=[*rótulos])
    dib.registrar_parte("probabilidad", rotulo_p_grp)
    dib.registrar_parte("cincuenta por ciento", rotulo_p_grp)
    dib.registrar_parte("cincuenta", rotulo_p_grp)
    dib.registrar_parte("50%", rotulo_p_grp)
    if len(favorables_grp) > 0:
        dib.registrar_parte("acierto", favorables_grp)
        dib.registrar_parte("favorable", favorables_grp)
    if len(descartados_grp) > 0:
        dib.registrar_parte("distractores", descartados_grp)
        dib.registrar_parte("eliminas", descartados_grp)
    return dib


# ------------------------------------------------------------------------------------------
# 8b · La escala: el dibujo que demuestra (caben factor² cuadrados o factor³ cubos)
# ------------------------------------------------------------------------------------------


def _con_opacidad(pieza: VGroup, bases: list[float], a: float) -> None:
    """Enciende una pieza (sus caras o su cuadrado) a la fracción ``a`` de su opacidad propia."""
    for cara, base in zip(pieza, bases, strict=True):
        cara.set_fill(opacity=base * a).set_stroke(opacity=a)


def escala(
    figura: Escala, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """Agrandar el lado: las piezas del original entran de a una hasta llenar la figura grande.

    No es una ilustración de la fórmula: es la prueba. Primero se ve que caben 8 cubos (o 4
    cuadrados) y recién después la fórmula lo dice. La primera pieza es el original, con su medida.
    """
    k, n = figura.factor, figura.piezas
    acento = ManimColor(col.acento)
    oscuro = ManimColor(col.fondo)
    piezas: list[VGroup] = []  # en el orden en que entran: la primera es el original
    bases: list[list[float]] = []
    contorno: list[Mobject] = []
    parches, rótulos = VGroup(), VGroup()

    if figura.dimension == 3:
        s = 0.9 if k == 2 else 0.62
        cx, cy = 0.866 * s, 0.5 * s

        def iso(i: float, j: float, h: float) -> np.ndarray:
            return np.array([(i - j) * cx, h * s - (i + j) * cy, 0.0])

        celdas = [(i, j, h) for h in range(k) for i in range(k) for j in range(k)]
        original = (k - 1, k - 1, 0)  # el de adelante y abajo: se ve entero desde el primer segundo
        resto = sorted((x for x in celdas if x != original), key=lambda t: (t[2], t[0] + t[1]))
        entrada = [original, *resto]
        cubo: dict[tuple[int, int, int], VGroup] = {}
        for i, j, h in celdas:
            a1, b1 = i + 1, j + 1
            arriba = Polygon(iso(i, j, h + 1), iso(a1, j, h + 1), iso(a1, b1, h + 1), iso(i, b1, h + 1))
            derecha = Polygon(iso(a1, j, h), iso(a1, b1, h), iso(a1, b1, h + 1), iso(a1, j, h + 1))
            izquierda = Polygon(iso(i, b1, h), iso(a1, b1, h), iso(a1, b1, h + 1), iso(i, b1, h + 1))
            caras = VGroup(arriba, derecha, izquierda)
            for cara, tono in zip(caras, (0.0, 0.35, 0.55), strict=True):
                cara.set_fill(acento.interpolate(oscuro, tono), 1.0).set_stroke(papel, 2)
            cubo[(i, j, h)] = caras
        for celda in entrada:
            piezas.append(cubo[celda])
            bases.append([0.97, 0.97, 0.97])
        tapa = [iso(*e) for e in ((0, 0, k), (k, 0, k), (k, k, k), (0, k, k))]
        for p, q in zip(tapa, tapa[1:] + tapa[:1], strict=True):
            contorno.append(DashedLine(p, q, dash_length=0.12).set_stroke(col.tenue, 2.5))
        aristas = (
            ((k, 0, k), (k, 0, 0)), ((k, k, k), (k, k, 0)), ((0, k, k), (0, k, 0)),  # las verticales
            ((k, 0, 0), (k, k, 0)), ((0, k, 0), (k, k, 0)),  # el pie
        )  # fmt: skip
        for p, q in aristas:
            contorno.append(DashedLine(iso(*p), iso(*q), dash_length=0.12).set_stroke(col.tenue, 2.5))
        # orden de pintado: lo de atrás primero, así cada cubo tapa al que tiene detrás
        pintado = [cubo[t] for t in sorted(celdas, key=lambda t: (t[0] + t[1] + t[2], t[2]))]
        donde_a = (iso(k, k - 1, 0) + iso(k, k, 0)) / 2 + np.array([0.55, -0.3, 0.0])
        donde_ka = (iso(0, k, 0) + iso(k, k, 0)) / 2 + np.array([-0.7, -0.3, 0.0])
        borde_derecho = iso(k, 0, k)[0]
        techo = iso(0, 0, k)[1]
    else:
        s = 1.0 if k == 2 else 0.75
        base = -(k * s) / 2

        def esquina(i: float, j: float) -> np.ndarray:
            return np.array([base + i * s, base + j * s, 0.0])

        celdas2 = [(i, j) for j in range(k) for i in range(k)]
        cuadro: dict[tuple[int, int], VGroup] = {}
        for i, j in celdas2:
            q = Polygon(esquina(i, j), esquina(i + 1, j), esquina(i + 1, j + 1), esquina(i, j + 1))
            q.set_fill(acento, 0.9).set_stroke(papel, 3)
            cuadro[(i, j)] = VGroup(q)
        for celda in celdas2:  # el original es el de abajo a la izquierda; después, fila por fila
            piezas.append(cuadro[celda])
            bases.append([0.9])
        borde = [esquina(0, 0), esquina(k, 0), esquina(k, k), esquina(0, k)]
        for p, q in zip(borde, borde[1:] + borde[:1], strict=True):
            contorno.append(DashedLine(p, q, dash_length=0.12).set_stroke(col.tenue, 2.5))
        pintado = [cuadro[c2] for c2 in celdas2]
        donde_a = (esquina(0, 0) + esquina(1, 0)) / 2 + np.array([0.0, -0.32, 0.0])
        donde_ka = (esquina(0, 0) + esquina(0, k)) / 2 + np.array([-0.95, 0.0, 0.0])
        borde_derecho = esquina(k, k)[0]
        techo = esquina(k, k)[1]

    unidad = f" {figura.unidad}" if figura.unidad else ""
    _cartela(col, papel, parches, rótulos, f"a = {_numero_latex(figura.lado)}{unidad}", donde_a, 18)
    grande = f"{k}a = {_numero_latex(figura.lado_grande)}{unidad}"
    _cartela(col, papel, parches, rótulos, grande, donde_ka, 18)

    # El contador y la razón los enciende ``vivo``: no entran con el resto de los rótulos.
    contadores: list[VGroup] = []
    x_lado = borde_derecho + 1.05
    if "contador" in marcas:
        for numero in range(1, n + 1):
            texto = c.texto(f"{numero} de {n}", 22, SEMIBOLD, col.texto)
            texto.move_to([x_lado, techo - 0.2, 0.0])
            contadores.append(VGroup(*_parche(texto, papel, 0.12)))
    razon: VGroup | None = None
    if "razon" in marcas:
        signo = c.texto(f"×{n}", 44, SEMIBOLD, col.acento).move_to([x_lado, techo - 1.0, 0.0])
        razon = VGroup(*_parche(signo, papel, 0.14))

    todo = VGroup(*contorno, *pintado, parches, rótulos, *contadores, *([razon] if razon is not None else []))
    _fijo, desplazamiento = _encaje(todo, ancho, alto)

    inicio, fin = 0.08, 0.86  # la primera pieza ya está; las demás entran repartidas en este tramo
    tramo = (fin - inicio) / max(n - 1, 1)

    def vivo(p: float) -> None:
        encendidas = 1
        for indice, (pieza, opacidades) in enumerate(zip(piezas, bases, strict=True)):
            if indice == 0:
                a = 1.0
            else:
                a = min(max((p - inicio - (indice - 1) * tramo) / (tramo * 0.8), 0.0), 1.0)
                encendidas += a >= 0.5
            _con_opacidad(pieza, opacidades, a)
        for numero, rotulo in enumerate(contadores, 1):
            visible = 1.0 if numero == encendidas else 0.0
            rotulo[0].set_fill(opacity=visible)
            rotulo[1].set_fill(opacity=visible)
        if razon is not None:
            a = min(max((p - 0.9) / 0.08, 0.0), 1.0)
            razon[0].set_fill(opacity=a)
            razon[1].set_fill(opacity=a)

    vivo(1.0)  # la miniatura del panel muestra la figura llena
    return Dibujo(
        mobs=todo, trazo=contorno, aparece=[*rótulos], vivo=vivo, duracion=SEGUNDOS_RECORRIDO,
        fisico=False, desplazamiento=desplazamiento,
    )  # fmt: skip


# ------------------------------------------------------------------------------------------
# 9 · Estadística: torta y barras
# ------------------------------------------------------------------------------------------


def _paleta(col: Any) -> list[str]:
    """Colores vibrantes de alto contraste sobre pizarra oscura o clara."""
    from .temas import colores_distintos

    return colores_distintos(
        [col.acento, col.exito, "#38BDF8", "#F59E0B", col.error, col.formulas],
        getattr(col, "panel", None),
    )


def _porcentaje(fraccion: float) -> str:
    return f"{_numero_latex(fraccion * 100)}%"


def _palabras_numero_es(valor: float) -> list[str]:
    """Palabras habladas en español para sincronizar números frecuentes con la locución."""
    mapa = {
        5: ["cinco", "5"],
        8: ["ocho", "8"],
        20: ["veinte", "20"],
        30: ["treinta", "30"],
        40: ["cuarenta", "40"],
        45: ["cuarenta y cinco", "45"],
        50: ["cincuenta", "50"],
        60: ["sesenta", "60"],
        65: ["sesenta y cinco", "65"],
        140: ["ciento cuarenta", "140"],
        550: ["quinientos cincuenta", "550"],
        690: ["seiscientos noventa", "690"],
        820: ["ochocientos veinte", "820"],
        850: ["ochocientos cincuenta", "850"],
    }
    redondeado = int(round(valor))
    if abs(valor - redondeado) < 0.05 and redondeado in mapa:
        return mapa[redondeado]
    return [_numero_latex(valor).strip()]


def torta(datos: Torta, col: Any, ancho: float, alto: float, papel: str = "#FFFFFF") -> Dibujo:
    """La torta de porcentajes con borde activo, núcleo central y sincronización léxica."""
    r = min(alto * 0.38, ancho * 0.19)
    colores = _paleta(col)
    sectores: list = []
    parches, rótulos = VGroup(), VGroup()
    derivadas: list[Mobject] = []  # lo que el paso calcula: se tapa bajo el enunciado
    partes_torta: list[tuple[Any, Mobject]] = []
    angulo = PI / 2
    max_frac = max((cat.fraccion for cat in datos.categorias), default=0.0)
    for i, cat in enumerate(datos.categorias):
        barrido = cat.fraccion * 2 * PI
        es_mayor = abs(cat.fraccion - max_frac) < 1e-6
        sector = Sector(radius=r, start_angle=angulo, angle=barrido, fill_opacity=0.86)
        sector.set_color(colores[i % len(colores)]).set_stroke(
            col.acento if es_mayor else col.tenue, 3.2 if es_mayor else 2.0
        )
        sectores.append(sector)

        mitad = angulo + barrido / 2
        u = np.array([np.cos(mitad), np.sin(mitad), 0.0])
        pos = u * (r + 0.14)
        # Nombre y porcentaje van separados: el porcentaje lo calcula el paso, el nombre es el dato que
        # el guion dio. Juntos en un solo texto no se puede tapar mitad sin borrar la categoría.
        lab = VGroup(
            c.texto(cat.nombre, 16, SEMIBOLD, col.texto),
            c.texto(_porcentaje(cat.fraccion), 16, SEMIBOLD, col.texto),
        ).arrange(RIGHT, buff=0.075, aligned_edge=DOWN)
        lab.move_to(pos + (RIGHT if u[0] >= 0 else LEFT) * (lab.width / 2))
        fondo, lab = _parche(lab, papel, 0.12)
        parches.add(fondo)
        rótulos.add(lab)
        derivadas.append(lab[1])  # el parche se queda: detrás sigue estando el nombre
        partes_torta.append((cat, VGroup(sector, lab)))
        angulo += barrido

    nucleo = Circle(radius=r * 0.28).set_fill(papel, 0.95).set_stroke(col.acento, 2.5)
    lbl_100 = c.texto("100%", 14, BOLD, col.acento).move_to(np.zeros(3))
    todo = VGroup(*sectores, nucleo, lbl_100, parches, rótulos)
    _encajar(todo, ancho, alto)
    dib = Dibujo(
        mobs=todo, trazo=[*sectores, nucleo], aparece=[lbl_100, *rótulos], arranque=_planteo_tapando(derivadas)
    )
    for cat, grp in partes_torta:
        dib.registrar_parte(cat.nombre.lower(), grp)
        for palabra in cat.nombre.lower().split():
            if len(palabra) >= 4:
                dib.registrar_parte(palabra, grp)
        for p_num in _palabras_numero_es(cat.valor):
            dib.registrar_parte(p_num, grp)
    dib.registrar_parte("tranquilidad", lbl_100)
    dib.registrar_parte("cédula", sectores[0] if sectores else nucleo)
    return dib


def barras(datos: Barras, col: Any, ancho: float, alto: float, papel: str = "#FFFFFF") -> Dibujo:
    """Gráfico de barras de ingeniería: ejes X-Y con flecha, guías de escala, barra activa con rayado y sync léxica."""
    n = len(datos.categorias)
    colores = _paleta(col)
    base = -alto * 0.22
    max_h = alto * 0.50
    paso = min(ancho * 0.78 / n, 1.32)
    ancho_barra = paso * 0.54

    x_izq = -(n - 1) / 2 * paso - paso * 0.52
    x_der = (n - 1) / 2 * paso + paso * 0.46

    # 1. Marco de referencia X-Y y guías de escala punteadas (Lección 29)
    eje_x = Arrow([x_izq - 0.08, base, 0], [x_der + 0.16, base, 0], buff=0, stroke_width=3.2, tip_length=0.2, max_tip_length_to_length_ratio=0.08)
    eje_x.set_stroke(col.tenue, 3.2).set_fill(col.tenue, 1)
    eje_y = Arrow([x_izq, base - 0.06, 0], [x_izq, base + max_h + 0.34, 0], buff=0, stroke_width=3.2, tip_length=0.2, max_tip_length_to_length_ratio=0.08)
    eje_y.set_stroke(col.tenue, 3.2).set_fill(col.tenue, 1)

    guias = VGroup()
    parches, rótulos = VGroup(), VGroup()
    for frac in (0.5, 1.0):
        yg = base + max_h * frac
        guias.add(DashedLine([x_izq, yg, 0], [x_der, yg, 0], dash_length=0.09).set_stroke(col.tenue, 1.6, 0.45))
        t_escala = c.texto(_numero_latex(datos.maximo * frac), 12, MEDIUM, col.tenue).move_to([x_izq - 0.28, yg, 0])
        f_esc, t_escala = _parche(t_escala, papel, 0.06)
        parches.add(f_esc)
        rótulos.add(t_escala)

    barras_grp = []
    partes_barras: list[tuple[Any, Mobject, Mobject]] = []
    for i, cat in enumerate(datos.categorias):
        x = (i - (n - 1) / 2) * paso
        h = max((cat.valor / datos.maximo) * max_h, 0.08)
        es_max = abs(cat.valor - datos.maximo) < 1e-6
        color_b = colores[i % len(colores)]
        barra = Rectangle(width=ancho_barra, height=h).move_to([x, base + h / 2, 0])
        barra.set_fill(color_b, 0.85).set_stroke(col.acento if es_max else col.tenue, 3.2 if es_max else 2.0)

        # Rayado diagonal sutil y nodo superior en la barra dominante
        extras_b = VGroup()
        if es_max and h > 0.25:
            for dy in np.arange(base + 0.12, base + h - 0.08, 0.22):
                p1 = np.array([x - ancho_barra * 0.42, dy, 0])
                p2 = np.array([x + ancho_barra * 0.42, min(dy + 0.16, base + h - 0.03), 0])
                extras_b.add(Line(p1, p2, buff=0).set_stroke(papel, 1.8, opacity=0.35))
            pto_cima = Dot([x, base + h, 0], radius=0.06, color=col.acento)
            extras_b.add(pto_cima)

        grp_barra = VGroup(barra, extras_b)
        barras_grp.append(grp_barra)

        lab_val = c.texto(_numero_latex(cat.valor), 18, BOLD if es_max else SEMIBOLD, col.acento if es_max else col.texto).move_to([x, base + h + 0.23, 0.0])
        f_val, lab_val = _parche(lab_val, papel, 0.1)
        parches.add(f_val)
        rótulos.add(lab_val)

        lab_nom = c.texto(cat.nombre, 14, SEMIBOLD, col.texto).move_to([x, base - 0.26, 0.0])
        f_nom, lab_nom = _parche(lab_nom, papel, 0.09)
        parches.add(f_nom)
        rótulos.add(lab_nom)

        partes_barras.append((cat, grp_barra, lab_val))

    todo = VGroup(guias, eje_x, eje_y, *barras_grp, parches, rótulos)
    _encajar(todo, ancho, alto)

    def arranque() -> None:
        """El planteo: tres muñones sin número. La barra crece y su valor se escribe con el paso."""
        for _, grp_b, lab_v in partes_barras:
            barra, rayado = grp_b[0], grp_b[1]
            suelo = float(barra.get_bottom()[1])
            alto = max(float(barra.height) * 0.12, 0.04)
            barra.stretch_to_fit_height(alto)
            barra.move_to([float(barra.get_center()[0]), suelo + alto / 2, 0.0])  # crece desde el eje X
            rayado.set_opacity(0)
            lab_v.set_opacity(0)

    dib = Dibujo(mobs=todo, trazo=[eje_x, eje_y, guias, *barras_grp], aparece=[*rótulos], arranque=arranque)
    dib.registrar_parte("ejes", VGroup(eje_x, eje_y))
    for cat, grp_b, lab_v in partes_barras:
        conjunto_cat = VGroup(grp_b, lab_v)
        dib.registrar_parte(cat.nombre.lower(), conjunto_cat)
        for w in cat.nombre.lower().split():
            if len(w) >= 4:
                dib.registrar_parte(w, conjunto_cat)
        for p_num in _palabras_numero_es(cat.valor):
            dib.registrar_parte(p_num, lab_v)
    return dib


# ------------------------------------------------------------------------------------------
# 9b · Tarjeta de movimientos: el truco escrito en el orden en que lo dice la voz
# ------------------------------------------------------------------------------------------


_OPERADORES_DE_FICHA = frozenset(
    {"=", "+", "-", "\\times", "\\cdot", "\\div", "\\rightarrow", "\\to", "×", "·", "→", ":"}
)


def _ficha_de_movimiento(texto: str, color: str, tinta: str) -> VGroup:
    """Una ficha: su contenido en LaTeX dentro de una caja redondeada del color de la tarjeta."""
    contenido = MathTex(texto).set_color(tinta)
    caja = RoundedRectangle(corner_radius=0.18, width=contenido.width + 0.44, height=contenido.height + 0.30)
    caja.set_fill(color, 0.14).set_stroke(color, 2, 0.9).set_z_index(1)
    contenido.move_to(caja).set_z_index(2)
    return VGroup(caja, contenido)


def tarjeta_de_movimientos(visual: Any, col: Any, ancho: float, alto: float, papel: str = "#FFFFFF") -> Dibujo:
    """Tarjeta de fichas en fila: lo que la voz dice queda escrito en el orden en que lo dice.

    Dos fichas seguidas sin operador entre medianas quedan pegadas: ese pegue es el truco
    («12» junto a «25» da «1225») y se lee antes de que la voz lo nombre.
    """
    filas: list[VGroup] = []
    for fila in visual.fichas:
        fichas = [
            _ficha_de_movimiento(
                t, col.tenue if t.strip() in _OPERADORES_DE_FICHA else col.acento, col.formulas
            )
            for t in fila
        ]
        cursor = 0.0
        for j, ficha in enumerate(fichas):
            ficha.shift(RIGHT * cursor)
            if j + 1 < len(fichas):
                pega = (
                    fila[j].strip() not in _OPERADORES_DE_FICHA
                    and fila[j + 1].strip() not in _OPERADORES_DE_FICHA
                )
                cursor += float(ficha.width) + (0.10 if pega else 0.32)
        filas.append(VGroup(*fichas))
    todo = VGroup(*filas).arrange(DOWN, buff=0.45)
    todo.shift(-todo.get_center())
    objetivo = ancho * 0.82  # la tarjeta del paso mide «ancho»: la fila necesita aire dentro de su borde
    if todo.width > objetivo:
        todo.scale(objetivo / todo.width)
    _encajar(todo, ancho, alto)
    cajas = [ficha[0] for fila in filas for ficha in fila]
    numeros = [ficha[1] for fila in filas for ficha in fila]
    dib = Dibujo(mobs=todo, trazo=cajas, aparece=numeros)
    for fila, grupo in zip(visual.fichas, filas, strict=True):
        for texto, ficha in zip(fila, grupo, strict=True):
            for token in re.findall(r"\d+", texto):
                if token not in dib.partes:
                    _registrar_numero(dib, float(token), ficha)
    return dib


# ------------------------------------------------------------------------------------------
# 10 · Física: onda transversal y barra de energía
# ------------------------------------------------------------------------------------------


def onda(
    figura: Onda, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La onda dibujada a escala con sus dos cotas de siempre: la amplitud y lambda."""
    k = min(ancho * 0.85 / (2 * figura.longitud), alto * 0.34 / figura.amplitud)
    lam_px = figura.longitud * k
    a_px = figura.amplitud * k
    uni = f" {figura.unidad}" if figura.unidad else ""

    pts = [np.array([x, a_px * np.sin(2 * PI * x / lam_px), 0.0]) for x in np.linspace(-lam_px, lam_px, 121)]
    curva = VMobject().set_points_smoothly(pts)
    curva.set_stroke(col.acento, 5)
    eje = DashedLine([-lam_px - 0.3, 0, 0], [lam_px + 0.3, 0, 0]).set_stroke(col.tenue, 3)

    cresta = lam_px / 4  # la primera cresta, midiendo desde el centro
    flecha_a = Arrow(
        [cresta, 0, 0], [cresta, a_px, 0], buff=0, stroke_width=4, max_tip_length_to_length_ratio=0.25
    )
    flecha_a.set_stroke(col.error)
    flecha_l = Arrow(
        [cresta, a_px + 0.3, 0],
        [cresta + lam_px, a_px + 0.3, 0],
        buff=0,
        stroke_width=4,
        max_tip_length_to_length_ratio=0.12,
    )
    flecha_l.set_stroke(col.cuadricula)

    rayas: list = [eje, curva]
    parches, rótulos = VGroup(), VGroup()

    def etiqueta(texto: str, donde: np.ndarray, tam: float, ancla: np.ndarray | None = None) -> None:
        lab = c.texto(texto, tam, SEMIBOLD, col.texto).move_to(donde)
        if ancla is not None:  # arrima el borde que mira al dibujo, para no tapar la cota
            lab.shift(ancla * (lab.width / 2))
        fondo, lab = _parche(lab, papel, 0.1)
        parches.add(fondo)
        rótulos.add(lab)

    etiqueta(f"A = {_numero_latex(figura.amplitud)}{uni}", np.array([cresta - 0.15, a_px / 2, 0.0]), 17, LEFT)
    etiqueta(
        f"λ = {_numero_latex(figura.longitud)}{uni}", np.array([cresta + lam_px / 2, a_px + 0.55, 0.0]), 17
    )
    # Lo que se deduce del período va bajo la onda, de a una línea: con solo la velocidad queda donde estaba.
    abajo = [
        f"f = 1/T ≈ {_numero_latex(figura.frecuencia)} Hz"
        if "frecuencia" in marcas and figura.frecuencia is not None
        else None,
        f"v = λ/T ≈ {_numero_latex(figura.velocidad)}{uni}/s"
        if "velocidad" in marcas and figura.velocidad is not None
        else None,
    ]
    for i, texto in enumerate(t for t in abajo if t):
        etiqueta(texto, np.array([0.0, -a_px - 0.55 - 0.5 * i, 0.0]), 18)

    todo = VGroup(*rayas, flecha_a, flecha_l, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=rayas, aparece=[flecha_a, flecha_l, *rótulos])


def energia(datos: Energia, col: Any, ancho: float, alto: float, papel: str = "#FFFFFF") -> Dibujo:
    """La energía total en una sola barra repartida en sus formas: cada tramo, su porcentaje."""
    w, h = ancho * 0.78, alto * 0.30
    colores = _paleta(col)
    tramos, parches, rótulos = [], VGroup(), VGroup()
    x = -w / 2
    for i, tramo in enumerate(datos.tramos):
        seg = tramo.fraccion * w
        barra = Rectangle(width=seg, height=h).move_to([x + seg / 2, 0, 0])
        barra.set_fill(colores[i % len(colores)], 0.82).set_stroke(col.tenue, 3)
        tramos.append(barra)

        lab = c.texto(f"{tramo.nombre} {_porcentaje(tramo.fraccion)}", 16, SEMIBOLD, col.texto)
        lab.move_to([x + seg / 2, h / 2 + 0.32, 0])
        fondo, lab = _parche(lab, papel, 0.1)
        parches.add(fondo)
        rótulos.add(lab)
        x += seg

    total = c.texto(f"total = {_numero_latex(datos.total)}", 18, SEMIBOLD, col.texto).move_to(
        [0.0, -h / 2 - 0.38, 0.0]
    )
    fondo, total = _parche(total, papel, 0.1)
    parches.add(fondo)
    rótulos.add(total)

    todo = VGroup(*tramos, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=tramos, aparece=[*rótulos])


# ------------------------------------------------------------------------------------------
# 11 · Óptica y máquinas simples
# ------------------------------------------------------------------------------------------


def optica(
    figura: Optica, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La refracción de Snell: el raye entra por un lado y al cambiar de medio dobla hacia la normal."""
    t1 = np.radians(figura.incidencia)
    L = min(ancho * 0.24, alto * 0.40)
    r = L * 0.32
    origen = np.array([0.0, 0.0, 0.0])
    largo = min(ancho * 0.30, 2.6)

    superficie = Line([-largo, 0, 0], [largo, 0, 0]).set_stroke(col.tenue, 4)
    normal = DashedLine([0, L + 0.15, 0], [0, -L - 0.15, 0]).set_stroke(col.formulas, 3)

    def raye(a: np.ndarray, b: np.ndarray, tinta: str) -> Arrow:
        saeta = Arrow(a, b, buff=0, stroke_width=5, max_tip_length_to_length_ratio=0.15)
        saeta.set_stroke(tinta, 5).set_fill(tinta, 1)
        return saeta

    incidente = raye(np.array([-L * np.sin(t1), L * np.cos(t1), 0.0]), origen, col.acento)
    arcos = [Arc(radius=r, start_angle=PI / 2, angle=t1, arc_center=origen).set_stroke(col.acento, 3)]

    if figura.refraccion is None:
        # Reflexión total: el raye rebota y no pisa el segundo medio.
        saliente = raye(origen, np.array([L * np.sin(t1), L * np.cos(t1), 0.0]), col.error)
        arcos.append(Arc(radius=r, start_angle=PI / 2, angle=-t1, arc_center=origen).set_stroke(col.error, 3))
    else:
        t2 = np.radians(figura.refraccion)
        saliente = raye(origen, np.array([L * np.sin(t2), -L * np.cos(t2), 0.0]), col.cuadricula)
        arcos.append(
            Arc(radius=r, start_angle=-PI / 2, angle=t2, arc_center=origen).set_stroke(col.cuadricula, 3)
        )

    parches, rótulos = VGroup(), VGroup()
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"θ₁ = {_numero_latex(figura.incidencia)}°",
        np.array([(r + 0.45) * np.cos(PI / 2 + t1 / 2), (r + 0.45) * np.sin(PI / 2 + t1 / 2), 0.0]),
        17,
        LEFT,
    )
    if figura.refraccion is None:
        _cartela(col, papel, parches, rótulos, "no pasa al otro lado", np.array([0.0, -L - 0.50, 0.0]), 18)
        angulo_2 = PI / 2 - t1 / 2
        texto_2 = f"θᵣ = {_numero_latex(figura.incidencia)}°"
    else:
        angulo_2 = -PI / 2 + np.radians(figura.refraccion) / 2
        texto_2 = f"θ₂ = {_numero_latex(figura.refraccion)}°"
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        texto_2,
        np.array([(r + 0.45) * np.cos(angulo_2), (r + 0.45) * np.sin(angulo_2), 0.0]),
        17,
        RIGHT,
    )
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"n₁ = {_numero_latex(figura.n1)}",
        np.array([-largo, L * 1.05, 0.0]),
        17,
        RIGHT,
    )
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"n₂ = {_numero_latex(figura.n2)}",
        np.array([largo, -L * 1.05, 0.0]),
        17,
        LEFT,
    )
    if figura.critico is not None:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"θ crítico ≈ {_numero_latex(figura.critico)}°",
            np.array([-largo, -L * 1.05, 0.0]),
            17,
            RIGHT,
        )

    rayas = [superficie, normal, *arcos]
    todo = VGroup(*rayas, incidente, saliente, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=rayas, aparece=[incidente, saliente, *rótulos])


def pendulo(
    figura: Pendulo, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """El hilo que va y vuelve en su período real; la estela queda y, si se pide, la velocidad.

    La posición sale de ``θ(t) = θ₀·cos(2πt/T)``: el ángulo de la oscilación armónica, no una
    interpolación a ojo. La velocidad es tangente al arco y se apaga en los extremos, donde vale cero.
    """
    s = alto * 0.52
    uni = f" {figura.unidad}" if figura.unidad else ""
    t0 = np.radians(figura.angulo)
    pivote = np.array([0.0, s / 2, 0.0])

    apoyo = Line(pivote + [-0.4, 0, 0], pivote + [0.4, 0, 0]).set_stroke(col.formulas, 5)
    vertical = DashedLine(pivote, pivote + [0.0, -s, 0.0]).set_stroke(col.tenue, 3)
    vuelo = Arc(radius=s, start_angle=-PI / 2 - t0, angle=2 * t0, arc_center=pivote)
    vuelo.set_stroke(col.formulas, 2)
    hilo = Line(pivote, pivote + np.array([-s * np.sin(t0), -s * np.cos(t0), 0.0])).set_stroke(
        col.formulas, 4
    )
    angulo = Arc(radius=s * 0.30, start_angle=-PI / 2, angle=-t0, arc_center=pivote)
    angulo.set_stroke(col.acento, 3)
    bola = Dot(radius=0.15).set_fill(col.acento, 0.95).set_stroke(col.acento, 2)

    parches, rótulos = VGroup(), VGroup()
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"{_numero_latex(figura.angulo)}°",
        pivote
        + np.array(
            [(s * 0.30 + 0.38) * np.cos(-PI / 2 - t0 / 2), (s * 0.30 + 0.38) * np.sin(-PI / 2 - t0 / 2), 0.0]
        ),
    )
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"L = {_numero_latex(figura.longitud)}{uni}",
        pivote + np.array([0.25, -s * 0.55, 0.0]),
        17,
        RIGHT,
    )
    if "periodo" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"T ≈ {_numero_latex(figura.periodo)} s",
            np.array([0.0, -s / 2 - 0.42, 0.0]),
            18,
        )

    velocidad = None
    if "velocidad" in marcas:
        velocidad = Arrow(
            pivote, pivote + RIGHT * 0.4, buff=0, stroke_width=5, max_tip_length_to_length_ratio=0.25
        )

    rayas = [apoyo, vertical, vuelo, hilo, angulo, *([velocidad] if velocidad else [])]
    todo = VGroup(*rayas, bola, parches, rótulos)
    fijo, desplazamiento = _encaje(todo, ancho, alto)

    def vivo(p: float) -> None:
        # Una vuelta completa: θ pasa de θ₀ a -θ₀ y vuelve. La pausa nunca congela la física.
        t = t0 * np.cos(TAU * p)
        centro = fijo(pivote + np.array([-s * np.sin(t), -s * np.cos(t), 0.0]))
        bola.move_to(centro)
        hilo.put_start_and_end_on(fijo(pivote), centro)
        if velocidad is None:
            return
        rapidez = abs(np.sin(TAU * p))
        sentido = 1.0 if np.sin(TAU * p) >= 0 else -1.0
        direccion = np.array([np.cos(t), -np.sin(t), 0.0]) * sentido
        _apuntar(velocidad, centro, direccion, s * 0.30 * rapidez, _color_de_magnitud(col, rapidez))
        velocidad.set_opacity(min(1.0, rapidez / 0.20))

    vivo(0.0)
    estela = _estela(bola, col.acento, 4)
    todo.add(estela)
    return Dibujo(
        mobs=todo,
        trazo=rayas,
        aparece=[bola, *rótulos],
        vivo=vivo,
        duracion=figura.periodo,
        estela=estela,
        desplazamiento=desplazamiento,
    )


def _puntos_espira(x_pared: float, x_fin: float, n: int) -> list[np.ndarray]:
    """La espira entre la pared y el extremo libre, con siempre las mismas vueltas."""
    largo = x_fin - x_pared
    paso = (largo - 0.30) / n
    pts = [np.array([x_pared, 0.0, 0.0]), np.array([x_pared + 0.15, 0.0, 0.0])]
    for i in range(n):
        x0 = x_pared + 0.15 + paso * i
        pts.append(np.array([x0 + paso / 2, 0.24 if i % 2 == 0 else -0.24, 0.0]))
        pts.append(np.array([x0 + paso, 0.0, 0.0]))
    pts.append(np.array([x_fin, 0.0, 0.0]))
    return pts


def resorte(
    figura: Resorte, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La ley de Hooke en movimiento: la espira se estira y la fuerza crece con ella.

    La cota mide la extensión final que pide el guion y no se mueve; lo que se mueve es el extremo
    libre, el bloque y la flecha de la fuerza. El estiramiento es suave, como el de una mano.
    """
    if figura.limite_elastico is not None:
        return _resorte_con_limite(figura, col, ancho, alto, papel)

    x_pared = -ancho * 0.32
    largo = ancho * 0.38
    lado = min(alto * 0.30, ancho * 0.13)
    x_fin = x_pared + largo
    x_reposo = x_fin - min(largo * 0.26, 0.65)

    pared = Line([x_pared, -alto * 0.28, 0], [x_pared, alto * 0.28, 0]).set_stroke(col.formulas, 5)
    rayado = VGroup(
        *[
            Line([x_pared, y + alto * 0.28, 0], [x_pared - 0.22, y + alto * 0.28 - 0.22, 0])
            for y in np.arange(-0.20, alto * 0.56, 0.32)
        ]
    ).set_stroke(col.tenue, 3)

    espira = VMobject().set_points_as_corners(_puntos_espira(x_pared, x_reposo, 7))
    espira.set_stroke(col.acento, 5)

    bloque = Rectangle(width=lado, height=lado).move_to([x_reposo + lado / 2, 0.0, 0.0])
    bloque.set_fill(col.acento, 0.22).set_stroke(col.formulas, 4)

    # La flecha arranca con su largo final: así entra en la caja del dibujo y después sólo se acorta.
    estira = Arrow(
        [x_fin + lado, 0.0, 0.0],
        [x_fin + lado + ancho * 0.12, 0.0, 0.0],
        buff=0,
        stroke_width=5,
        max_tip_length_to_length_ratio=0.30,
    )
    estira.set_stroke(col.error, 5).set_fill(col.error, 1)

    guias = VGroup(
        DashedLine([x_reposo, 0.30, 0], [x_reposo, 0.60, 0]),
        DashedLine([x_fin, 0.30, 0], [x_fin, 0.60, 0]),
    ).set_stroke(col.tenue, 2)
    cota = Arrow(
        [x_reposo, 0.46, 0], [x_fin, 0.46, 0], buff=0, stroke_width=3, max_tip_length_to_length_ratio=0.35
    )
    cota.set_stroke(col.cuadricula, 4).set_fill(col.cuadricula, 1)

    parches, rótulos = VGroup(), VGroup()
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"x = {_numero_latex(figura.extension)} m",
        np.array([(x_reposo + x_fin) / 2, 0.78, 0.0]),
    )
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"k = {_numero_latex(figura.constante)} N/m",
        np.array([x_pared + 0.2, alto * 0.34, 0.0]),
        17,
        RIGHT,
    )
    if "fuerza" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"F = k·x ≈ {_numero_latex(figura.fuerza)} N",
            np.array([x_fin + lado + ancho * 0.06, -0.80, 0.0]),
            18,
        )

    rayas = [pared, rayado, espira, guias, bloque]
    todo = VGroup(*rayas, cota, estira, parches, rótulos)
    fijo, desplazamiento = _encaje(todo, ancho, alto)

    def vivo(p: float) -> None:
        suave = p * p * (3.0 - 2.0 * p)  # la mano no arranca ni frena de golpe
        x_t = x_reposo + (x_fin - x_reposo) * suave
        espira.set_points_as_corners([fijo(q) for q in _puntos_espira(x_pared, x_t, 7)])
        bloque.move_to(fijo(np.array([x_t + lado / 2, 0.0, 0.0])))
        largo_fuerza = max(ancho * 0.12 * suave, 0.04)
        estira.put_start_and_end_on(
            fijo(np.array([x_t + lado, 0.0, 0.0])),
            fijo(np.array([x_t + lado + largo_fuerza, 0.0, 0.0])),
        )
        estira.set_color(_color_de_magnitud(col, suave))

    vivo(0.0)
    estela = _estela(bloque, col.acento, 4)
    todo.add(estela)
    return Dibujo(
        mobs=todo,
        trazo=rayas,
        aparece=[cota, estira, *rótulos],
        vivo=vivo,
        duracion=figura.duracion,
        estela=estela,
        desplazamiento=desplazamiento,
    )


def _resorte_con_limite(
    figura: Resorte, col: Any, ancho: float, alto: float, papel: str, *, marcar_fallo: bool = False,
) -> Dibujo:
    limite = figura.limite_elastico
    maximo = max(figura.extension, limite * 1.5)
    x_pared, x_reposo, recorrido = -3.15, -1.65, 3.75
    y_resorte, y_medidor, lado = -0.25, 0.85, 0.44
    x_limite = x_reposo + recorrido * limite / maximo
    pared = Line([x_pared, -0.7, 0], [x_pared, 0.2, 0]).set_stroke(col.formulas, 5)
    espira = VMobject().set_stroke(col.exito, 5)
    bloque = Rectangle(width=lado, height=lado).set_stroke(col.formulas, 4)
    escala = Line([x_reposo, y_medidor, 0], [x_reposo + recorrido, y_medidor, 0]).set_stroke(col.tenue, 8)
    medidor = Line([x_reposo, y_medidor, 0], [x_reposo + recorrido, y_medidor, 0]).set_stroke(col.exito, 8)
    cursor = Dot(radius=0.065).set_fill(col.exito, 1).set_stroke(width=0)
    umbral = DashedLine([x_limite, -0.65, 0], [x_limite, 1.02, 0], dash_length=0.09).set_stroke(col.error, 3.5)
    estira = Arrow([0, 0, 0], [0.55, 0, 0], buff=0, stroke_width=4, max_tip_length_to_length_ratio=0.25)
    etiquetas = {k: VGroup() for k in ("extension", "fuerza", "estado")}
    escritos = {}

    def escribe(clave, texto, color, mapa):
        if escritos.get(clave) == (texto, color):
            return
        escritos[clave] = (texto, color)
        # El estado lleva su propia fila: compartirla con «k = … N/m» dejaba 0,17 de holgura y en
        # Ubuntu (otras métricas de Pango) el texto largo se montaba encima del parámetro.
        x, y, ancla = {
            "extension": (-3.15, 1.36, 1),
            "fuerza": (3.15, 1.36, -1),
            "estado": (3.15, -0.68, -1),
        }[clave]
        nuevo = c.texto(texto, 21, SEMIBOLD, color).scale(_escala(mapa))
        nuevo.move_to(mapa([x, y, 0]) + np.array([ancla * nuevo.width / 2, 0, 0]))
        grupo = etiquetas[clave]
        # Manim conserva referencias a los hijos durante la animación: hay que apagarlos antes de sustituirlos.
        for viejo in grupo.submobjects:
            viejo.set_opacity(0.0)
        grupo.submobjects = list(_parche(nuevo, papel, 0.10).submobjects)

    rotulo_limite = c.texto(f"LÍMITE {_numero_latex(limite * 100)} cm", 19, SEMIBOLD, col.error)
    rotulo_limite.move_to([x_limite, 0.48, 0])
    constante = c.texto(f"k = {_numero_latex(figura.constante)} N/m", 19, SEMIBOLD, col.texto)
    constante.move_to([-3.15 + constante.width / 2, -0.96, 0])
    modelo = c.texto("MODELO ELASTOPLÁSTICO IDEAL", 18, MEDIUM, col.tenue).move_to([0, -1.42, 0])
    cero = c.texto("0", 18, MEDIUM, col.tenue).move_to([x_reposo, 0.48, 0])
    fijos = VGroup(*[_parche(m, papel, 0.10) for m in (rotulo_limite, constante, modelo, cero)])
    todo = VGroup(pared, umbral, escala, medidor, cursor, espira, bloque, estira, fijos, *etiquetas.values())
    cruz = c.texto("✗", 28, BOLD, col.error).move_to([-2.7, 0.35, 0]) if marcar_fallo else None
    if cruz is not None:
        todo.add(cruz)

    def pintar(p, mapa):
        x, fuerza, plastica = figura.estado(p)
        fallo = plastica > 1e-10
        if cruz is not None:
            cruz.set_opacity(1.0 if fallo else 0.0)
        color = col.error if fallo else col.exito
        x_t = x_reposo + recorrido * x / maximo
        temblor = 0.0
        if figura.permanente > 0:
            desde_limite = (p - 0.5 * limite / figura.extension) * figura.duracion
            if 0 < desde_limite < 0.6:
                temblor = 0.055 * np.sin(TAU * 8 * desde_limite) * (1 - desde_limite / 0.6)
        puntos = _puntos_espira(x_pared, x_t, 7)
        espira.set_points_as_corners([
            mapa(q + np.array([0, y_resorte + temblor * (q[0] - x_pared) / (x_t - x_pared), 0]))
            for q in puntos
        ])
        espira.set_color(color)
        bloque.move_to(mapa([x_t + lado / 2, y_resorte + temblor, 0]))
        bloque.set_fill(color, 0.22).set_stroke(color, 4)
        medidor.set_points_as_corners([mapa([x_reposo, y_medidor, 0]), mapa([x_t, y_medidor, 0])])
        medidor.set_color(color)
        cursor.move_to(mapa([x_t, y_medidor, 0])).set_color(color)
        largo_fuerza = max(0.04, 0.55 * fuerza / (figura.constante * limite))
        estira.put_start_and_end_on(
            mapa([x_t + lado, y_resorte + temblor, 0]),
            mapa([x_t + lado + largo_fuerza, y_resorte + temblor, 0]),
        )
        estira.set_color(color).set_opacity(1.0 if fuerza > 1e-8 else 0.0)
        if p >= 0.85:
            estado = f"QUEDAN {_numero_latex(plastica * 100)} cm" if fallo else "RECUPERA SU FORMA"
        elif fallo:
            estado = "DEFORMACIÓN PERMANENTE"
        elif p > 0.5:
            estado = "DESCARGANDO"
        else:
            estado = "DENTRO DEL LÍMITE"
        escribe("extension", f"x = {_numero_latex(x * 100)} cm", color, mapa)
        escribe("fuerza", f"F = {_numero_latex(fuerza)} N", color, mapa)
        escribe("estado", estado, color, mapa)

    pintar(0.5, lambda punto: np.asarray(punto, dtype=float))
    fijo, desplazamiento = _encaje(todo, ancho, alto)

    def vivo(p):
        pintar(p, fijo)

    vivo(0.0)
    estela = _estela(bloque, col.acento, 4)
    todo.add(estela)
    dib = Dibujo(
        mobs=todo, trazo=[pared, escala, espira, umbral],
        aparece=[bloque, estira, medidor, cursor, fijos, *etiquetas.values()],
        vivo=vivo, duracion=figura.duracion, estela=estela, desplazamiento=desplazamiento,
    )
    if cruz is not None:
        dib.registrar_parte("fallo", cruz)
    for clave, mob in {
        "pared": pared, "espira": espira, "bloque": bloque, "medidor": medidor,
        "limite": umbral, "límite": umbral, "constante": constante, **etiquetas,
    }.items():
        dib.registrar_parte(clave, mob)
    return dib


def polea(
    figura: Polea, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La máquina de Atwood: la masa más pesada gana y arrastra al conjunto entero."""
    r = min(alto * 0.15, ancho * 0.09)
    centro = np.array([0.0, alto * 0.34, 0.0])
    pesada_izq = figura.m1 >= figura.m2
    abajo, arriba = -alto * 0.34, -alto * 0.10
    uni = f" {figura.unidad}" if figura.unidad else ""
    mayor = max(figura.m1, figura.m2)

    def bloque(masa: float, x: float, y: float) -> Rectangle:
        lado = 0.30 + 0.28 * masa / mayor
        b = Rectangle(width=lado, height=lado).move_to([x, y + lado / 2, 0.0])
        b.set_fill(col.acento, 0.24).set_stroke(col.formulas, 4)
        return b

    bloque_a = bloque(figura.m1, -r, abajo if pesada_izq else arriba)
    bloque_b = bloque(figura.m2, r, arriba if pesada_izq else abajo)

    rueda = Circle(radius=r).move_to(centro)
    rueda.set_fill(col.acento, 0.10).set_stroke(col.formulas, 4)
    # La cuerda va por fuera del borde: si coincidiera con la circunferencia, desaparecería detrás.
    x_izq, x_der = -(r + 0.05), r + 0.05
    cuerda = Arc(radius=r + 0.05, start_angle=0, angle=PI, arc_center=centro).set_stroke(col.formulas, 5)
    izq = Line([x_izq, centro[1], 0], [x_izq, bloque_a.get_top()[1], 0]).set_stroke(col.formulas, 5)
    der = Line([x_der, centro[1], 0], [x_der, bloque_b.get_top()[1], 0]).set_stroke(col.formulas, 5)

    def flecha(b: Rectangle, baja: bool) -> Arrow:
        punta = DOWN if baja else UP
        inicio = b.get_center() + 0.35 * -punta
        saeta = Arrow(
            inicio, inicio + 0.65 * punta, buff=0, stroke_width=5, max_tip_length_to_length_ratio=0.3
        )
        saeta.set_stroke(col.error, 5).set_fill(col.error, 1)
        return saeta

    mov_a = flecha(bloque_a, pesada_izq)
    mov_b = flecha(bloque_b, not pesada_izq)

    parches, rótulos = VGroup(), VGroup()
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"m₁ = {_numero_latex(figura.m1)}{uni}",
        np.array([bloque_a.get_left()[0] - 0.14, bloque_a.get_center()[1], 0.0]),
        17,
        LEFT,
    )
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"m₂ = {_numero_latex(figura.m2)}{uni}",
        np.array([bloque_b.get_right()[0] + 0.14, bloque_b.get_center()[1], 0.0]),
        17,
        RIGHT,
    )
    if "tension" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"T ≈ {_numero_latex(figura.tension)} N",
            np.array([x_izq - 0.12, centro[1] - r - 0.30, 0.0]),
            18,
            LEFT,
        )
    if "aceleracion" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"a ≈ {_numero_latex(figura.aceleracion)} m/s²",
            np.array([0.0, abajo - 0.26, 0.0]),
            18,
        )

    rayas = [rueda, cuerda, izq, der, bloque_a, bloque_b]
    todo = VGroup(*rayas, mov_a, mov_b, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=rayas, aparece=[mov_a, mov_b, *rótulos])


# ------------------------------------------------------------------------------------------
# 12) Ingeniería: el tanque que pierde, la viga apoyada y la cercha triangular
# ------------------------------------------------------------------------------------------


def tanque(
    figura: Tanque, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """El tanque con su llave arriba y su válvula abajo: entra, se escapa y aun así se llena."""
    w, h = ancho * 0.30, alto * 0.52
    x_cuba = ancho * 0.03
    arriba, bajo = alto * 0.20, alto * 0.20 - h
    x_izq, x_der = x_cuba - w / 2, x_cuba + w / 2
    cuba = Rectangle(width=w, height=h).move_to([x_cuba, (arriba + bajo) / 2, 0.0])
    cuba.set_stroke(col.formulas, 5).set_fill(papel, 0)

    # El agua llega hasta su nivel y se corta en recto: sin la superficie parece un cartel, no un tanque.
    nivel = bajo + h * 0.45
    agua = (
        Rectangle(width=w - 0.08, height=nivel - bajo - 0.04)
        .move_to([x_cuba, (nivel + bajo) / 2, 0.0])
        .set_fill(col.cuadricula, 0.45)
        .set_stroke(width=0)
    )
    superficie = Line([x_izq + 0.04, nivel, 0], [x_der - 0.04, nivel, 0]).set_stroke(col.cuadricula, 5)

    x_llave = x_cuba - w * 0.22
    llave = Arrow(
        [x_llave, arriba + alto * 0.20, 0],
        [x_llave, arriba + alto * 0.02, 0],
        buff=0,
        stroke_width=5,
        max_tip_length_to_length_ratio=0.22,
    )
    llave.set_stroke(col.cuadricula, 5).set_fill(col.cuadricula, 1)

    # La salida es un tubo con su válvula: dos triángulos que se tocan de frente, el símbolo de siempre.
    y_tubo = bajo + h * 0.22
    tubo = Line([x_der, y_tubo, 0], [x_der + ancho * 0.17, y_tubo, 0]).set_stroke(col.formulas, 5)
    vx = x_der + ancho * 0.085
    valvula = VGroup(
        Polygon([vx, y_tubo, 0], [vx - 0.17, y_tubo + 0.17, 0], [vx - 0.17, y_tubo - 0.17, 0]),
        Polygon([vx, y_tubo, 0], [vx + 0.17, y_tubo + 0.17, 0], [vx + 0.17, y_tubo - 0.17, 0]),
    )
    valvula.set_stroke(col.formulas, 4).set_fill(papel, 1)
    fuga = Arrow(
        [x_der + ancho * 0.18, y_tubo, 0],
        [x_der + ancho * 0.26, y_tubo, 0],
        buff=0,
        stroke_width=5,
        max_tip_length_to_length_ratio=0.40,
    )
    fuga.set_stroke(col.error, 5).set_fill(col.error, 1)

    uni_v, uni_t = figura.unidad or "L", figura.unidad_tiempo or "min"
    ambos = "llenado" in marcas and "vaciado" in marcas and figura.vaciado is not None
    parches, rótulos = VGroup(), VGroup()
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"{_numero_latex(figura.capacidad)} {uni_v}",
        np.array([x_cuba, arriba - h * 0.16, 0.0]),
        20,
    )
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"entran {_numero_latex(figura.entrada)} {uni_v}/{uni_t}",
        np.array([x_llave - 0.10, arriba + alto * 0.26, 0.0]),
        16,
        LEFT,
    )
    if figura.salida:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"se escapan {_numero_latex(figura.salida)} {uni_v}/{uni_t}",
            np.array([x_der + ancho * 0.155, y_tubo + 0.40, 0.0]),
            16,
        )
    if "llenado" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"se llena en ≈ {_numero_latex(figura.llenado)} {uni_t}",
            np.array([x_cuba - (ancho * 0.20 if ambos else 0.0), -alto * 0.42, 0.0]),
            17,
        )
    if "vaciado" in marcas and figura.vaciado is not None:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"se vacía en ≈ {_numero_latex(figura.vaciado)} {uni_t}",
            np.array([x_cuba + (ancho * 0.20 if ambos else 0.0), -alto * 0.42, 0.0]),
            17,
        )

    rayas = [cuba, agua, superficie, llave, tubo, valvula]
    todo = VGroup(*rayas, fuga, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=[cuba, tubo, valvula], aparece=[agua, superficie, llave, fuga, *rótulos])


def viga(
    figura: Viga, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La viga apoyada: los dos pies se reparten la carga y el vano se dobla en el centro."""
    vano = ancho * 0.60
    y_viga = alto * 0.17
    peralte = alto * 0.10
    canto = y_viga + peralte / 2
    x_izq, x_der = -vano / 2, vano / 2
    lomo = Rectangle(width=vano, height=peralte).move_to([0.0, y_viga, 0.0])
    lomo.set_stroke(col.formulas, 5).set_fill(col.formulas, 0.16)
    piso = y_viga - peralte / 2 - 0.34

    def pie(x: float, rodillos: bool) -> VGroup:
        pata = Polygon([x, y_viga - peralte / 2, 0], [x - 0.24, piso, 0], [x + 0.24, piso, 0])
        pata.set_stroke(col.formulas, 4).set_fill(col.acento, 0.18)
        grupo = VGroup(pata)
        if rodillos:
            ruedas = [Circle(radius=0.06).move_to([x + dx, piso - 0.11, 0.0]) for dx in (-0.13, 0.0, 0.13)]
            VGroup(*ruedas).set_stroke(col.formulas, 3).set_fill(papel, 1)
            grupo.add(*ruedas)
            grupo.add(
                Line([x - 0.32, piso - 0.20, 0], [x + 0.32, piso - 0.20, 0]).set_stroke(col.formulas, 5)
            )
        else:
            grupo.add(Line([x - 0.32, piso, 0], [x + 0.32, piso, 0]).set_stroke(col.formulas, 5))
        return grupo

    apoyo_izq, apoyo_der = pie(x_izq, False), pie(x_der, True)

    if figura.repartida:
        techo = Line([x_izq, canto + 0.42, 0], [x_der, canto + 0.42, 0]).set_stroke(col.error, 4)
        cargas = VGroup()
        for i in range(7):
            x = x_izq + vano * (i + 0.5) / 7
            saeta = Arrow(
                [x, canto + 0.40, 0],
                [x, canto + 0.03, 0],
                buff=0,
                stroke_width=4,
                max_tip_length_to_length_ratio=0.35,
            )
            saeta.set_stroke(col.error, 4).set_fill(col.error, 1)
            cargas.add(saeta)
        peso: list[Mobject] = [techo, cargas]
    else:
        saeta = Arrow(
            [0.0, canto + 0.72, 0],
            [0.0, canto + 0.03, 0],
            buff=0,
            stroke_width=6,
            max_tip_length_to_length_ratio=0.18,
        )
        saeta.set_stroke(col.error, 6).set_fill(col.error, 1)
        peso = [saeta]

    empuja = VGroup()
    if "reacciones" in marcas:
        for x in (x_izq, x_der):
            flecha = Arrow(
                [x, piso - 0.74, 0],
                [x, piso - 0.26, 0],
                buff=0,
                stroke_width=5,
                max_tip_length_to_length_ratio=0.35,
            )
            flecha.set_stroke(col.exito, 5).set_fill(col.exito, 1)
            empuja.add(flecha)

    y_cota = -alto * 0.38
    cota = VGroup(
        DashedLine([x_izq, piso - 0.98, 0], [x_izq, y_cota - 0.08, 0]),
        DashedLine([x_der, piso - 0.98, 0], [x_der, y_cota - 0.08, 0]),
        Line([x_izq, y_cota, 0], [x_der, y_cota, 0]),
    ).set_stroke(col.tenue, 3)

    uni_fuerza = figura.unidad_carga.split("/")[0].strip()
    parches, rótulos = VGroup(), VGroup()
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"{_numero_latex(figura.carga)} {figura.unidad_carga}",
        np.array([0.0 if figura.repartida else 0.14, canto + (0.58 if figura.repartida else 0.66), 0.0]),
        17,
        None if figura.repartida else RIGHT,
    )
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"{_numero_latex(figura.longitud)} {figura.unidad}",
        np.array([0.0, y_cota, 0.0]),
        16,
    )
    if "reacciones" in marcas:
        for x, nombre in ((x_izq, "R₁"), (x_der, "R₂")):
            _cartela(
                col,
                papel,
                parches,
                rótulos,
                f"{nombre} ≈ {_numero_latex(figura.reaccion)} {uni_fuerza}",
                np.array([x, piso - 1.00, 0.0]),
                15,
            )
    if "momento" in marcas:
        centro = Dot([0.0, y_viga - peralte / 2, 0.0], radius=0.06).set_fill(col.cuadricula, 1)
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"M ≈ {_numero_latex(figura.momento)} {uni_fuerza}·{figura.unidad}",
            np.array([0.0, y_viga - peralte / 2 - 0.32, 0.0]),
            16,
        )
    else:
        centro = VGroup()

    rayas = [lomo, apoyo_izq, apoyo_der, *peso, cota]
    todo = VGroup(*rayas, centro, empuja, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(
        mobs=todo,
        trazo=[lomo, apoyo_izq, apoyo_der, cota],
        aparece=[*peso, *empuja, centro, *rótulos],
    )


def cercha(
    figura: Cercha, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La cercha triangular: la carga del vértice baja inclinada por los dos paños hasta los apoyos."""
    altura = min(alto * 0.48, ancho * 0.46 * figura.altura / max(figura.base, 1e-6))
    base = min(altura * figura.base / max(figura.altura, 1e-6), ancho * 0.46)
    altura = base * figura.altura / max(figura.base, 1e-6)
    y_suelo = -alto * 0.14
    izq = np.array([-base / 2, y_suelo, 0.0])
    der = np.array([base / 2, y_suelo, 0.0])
    cima = np.array([0.0, y_suelo + altura, 0.0])

    paños = VGroup(Line(izq, cima), Line(der, cima), Line(izq, der)).set_stroke(col.formulas, 7)
    nudos = VGroup(
        *[Dot(p, radius=0.07).set_fill(col.acento, 1).set_stroke(col.formulas, 2) for p in (izq, der, cima)]
    )

    def pie(p: np.ndarray) -> VGroup:
        pata = Polygon([p[0], p[1] - 0.05, 0], [p[0] - 0.22, p[1] - 0.36, 0], [p[0] + 0.22, p[1] - 0.36, 0])
        pata.set_stroke(col.formulas, 4).set_fill(col.acento, 0.18)
        piso = Line([p[0] - 0.30, p[1] - 0.36, 0], [p[0] + 0.30, p[1] - 0.36, 0]).set_stroke(col.formulas, 5)
        return VGroup(pata, piso)

    apoyos = VGroup(pie(izq), pie(der))

    peso = Arrow(
        [cima[0], cima[1] + alto * 0.24, 0],
        [cima[0], cima[1] + 0.08, 0],
        buff=0,
        stroke_width=6,
        max_tip_length_to_length_ratio=0.22,
    )
    peso.set_stroke(col.error, 6).set_fill(col.error, 1)

    empuja = VGroup()
    for p in (izq, der):
        flecha = Arrow(
            [p[0], p[1] - 0.90, 0],
            [p[0], p[1] - 0.46, 0],
            buff=0,
            stroke_width=5,
            max_tip_length_to_length_ratio=0.35,
        )
        flecha.set_stroke(col.exito, 5).set_fill(col.exito, 1)
        empuja.add(flecha)

    radio = min(0.50, base * 0.24)
    giro = Arc(
        radius=radio,
        start_angle=0,
        angle=np.radians(figura.angulo),
        arc_center=izq,
    ).set_stroke(col.cuadricula, 4)

    uni = figura.unidad_carga
    parches, rótulos = VGroup(), VGroup()
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"{_numero_latex(figura.carga)} {uni}",
        np.array([cima[0] + 0.12, cima[1] + alto * 0.24, 0.0]),
        17,
        LEFT,
    )
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"{_numero_latex(figura.base)} {figura.unidad}",
        np.array([0.0, y_suelo - 0.24, 0.0]),
        16,
    )
    for p, nombre in ((izq, "R₁"), (der, "R₂")):
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"{nombre} = {_numero_latex(figura.reaccion)} {uni}",
            np.array([p[0], p[1] - 1.12, 0.0]),
            15,
        )
    if "angulo" in marcas:
        bis = np.radians(figura.angulo / 2)
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"θ ≈ {_numero_latex(figura.angulo)}°",
            izq + radio * 1.9 * np.array([np.cos(bis), np.sin(bis), 0.0]),
            15,
        )
    if "esfuerzo" in marcas:
        medio = (izq + cima) / 2
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"F ≈ {_numero_latex(figura.esfuerzo)} {uni}",
            np.array([medio[0] - 0.14, medio[1] + 0.14, 0.0]),
            16,
            LEFT,
        )

    rayas = [paños, apoyos, nudos, giro, *empuja]
    todo = VGroup(*rayas, peso, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=[paños, apoyos], aparece=[nudos, giro, peso, *rótulos])


# ------------------------------------------------------------------------------------------
# 13) El taller: el lazo de control, la pareja de engranajes y el círculo de Mohr
# ------------------------------------------------------------------------------------------


def bloques(
    figura: Bloques, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """El diagrama de bloques: la realimentación vuelve con signo menos y le come ganancia al lazo."""
    y_lazo = alto * 0.16
    caja_g = Rectangle(width=ancho * 0.22, height=alto * 0.30).move_to([ancho * 0.06, y_lazo, 0.0])
    caja_g.set_stroke(col.formulas, 5).set_fill(papel, 1)
    x_in, x_out = caja_g.get_left()[0], caja_g.get_right()[0]

    sumidero = Circle(radius=alto * 0.10).move_to([x_in - ancho * 0.14, y_lazo, 0.0])
    sumidero.set_stroke(col.formulas, 4).set_fill(papel, 1)
    x_sum = sumidero.get_center()[0]

    señal = [
        Arrow([-ancho * 0.46, y_lazo, 0], [x_sum - alto * 0.10, y_lazo, 0], buff=0, stroke_width=5),
        Arrow([x_sum + alto * 0.10, y_lazo, 0], [x_in, y_lazo, 0], buff=0, stroke_width=5),
        Arrow([x_out, y_lazo, 0], [ancho * 0.46, y_lazo, 0], buff=0, stroke_width=5),
    ]
    for saeta in señal:
        saeta.set_stroke(col.formulas, 5).set_fill(col.formulas, 1)

    # La realimentación sale de la propia señal, baja, cruza por debajo y vuelve al comparador.
    x_toma = ancho * 0.36
    y_retro = -alto * 0.22
    puntos = [
        Line([x_toma, y_lazo, 0], [x_toma, y_retro, 0]),
        Line([x_toma, y_retro, 0], [x_sum, y_retro, 0]),
        Arrow([x_sum, y_retro, 0], [x_sum, y_lazo - alto * 0.10, 0], buff=0, stroke_width=5),
    ]
    puntos[2].set_stroke(col.acento, 5).set_fill(col.acento, 1)
    for tramo in puntos[:2]:
        tramo.set_stroke(col.acento, 5)
    toma = Dot([x_toma, y_lazo, 0.0], radius=0.06).set_fill(col.formulas, 1)

    caja_h = Rectangle(width=ancho * 0.17, height=alto * 0.24).move_to(
        [(x_sum + x_toma) / 2 + ancho * 0.04, y_retro, 0.0]
    )
    caja_h.set_stroke(col.acento, 5).set_fill(papel, 1)

    parches, rótulos = VGroup(), VGroup()
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"G = {_numero_latex(figura.adelante)}",
        np.array([caja_g.get_center()[0], y_lazo, 0.0]),
        18,
    )
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"H = {_numero_latex(figura.retro)}",
        np.array([caja_h.get_center()[0], y_retro, 0.0]),
        17,
    )
    _cartela(col, papel, parches, rótulos, "entrada", np.array([-ancho * 0.40, y_lazo + 0.34, 0.0]), 14)
    _cartela(col, papel, parches, rótulos, "salida", np.array([ancho * 0.40, y_lazo + 0.34, 0.0]), 14)
    # El signo del comparador: ahí se decide si el lazo se calma o se descontrola.
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        "−" if figura.negativa else "+",
        np.array([x_sum - 0.10, y_lazo - 0.16, 0.0]),
        16,
    )
    if "malla" in marcas:
        # Lo que da la vuelta entera: la ganancia directa por la de vuelta, rotulada sobre la realimentación.
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"GH = {_numero_latex(figura.adelante * figura.retro)}",
            np.array([(x_sum + x_toma) / 2 + ancho * 0.04, y_retro - alto * 0.20, 0.0]),
            17,
        )
    if "lazo_cerrado" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"T = G/(1{'+' if figura.negativa else '-'}GH) ≈ {_numero_latex(figura.lazo_cerrado)}",
            np.array([0.0, -alto * 0.44, 0.0]),
            17,
        )

    rayas = [caja_g, sumidero, *señal, *puntos, caja_h, toma]
    todo = VGroup(*rayas, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=[caja_g, caja_h, sumidero], aparece=[*señal, *puntos, toma, *rótulos])


def _rueda(col: Any, centro: np.ndarray, radio: float, dientes: int, tinta: str, papel: str) -> VGroup:
    """La lámina de un engranaje: su circunferencia con los dientes marcados y su chumquera al centro."""
    paso = 2 * PI / dientes
    punta = radio * 1.09
    bordes = []
    for i in range(dientes):
        base = paso * i
        for fr, r in ((0.0, punta), (0.42, punta), (0.58, radio), (1.0, radio)):
            a = base + paso * fr
            bordes.append(centro + np.array([r * np.cos(a), r * np.sin(a), 0.0]))
    cuerpo = Polygon(*bordes)
    cuerpo.set_stroke(tinta, 4).set_fill(papel, 0)
    chumbrera = Circle(radius=radio * 0.22).move_to(centro)
    chumbrera.set_stroke(tinta, 4).set_fill(papel, 1)
    eje = Dot(centro, radius=0.05).set_fill(tinta, 1)
    return VGroup(cuerpo, chumbrera, eje)


def engranaje(
    figura: Engranaje, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La pareja que se muerde: el chico da más vueltas y el grande sale al revés y más lento."""
    mayor, menor = max(figura.z1, figura.z2), min(figura.z1, figura.z2)
    r_grande = min(alto * 0.28, ancho * 0.20)
    r_chica = r_grande * menor / mayor
    r1 = r_chica if figura.z1 <= figura.z2 else r_grande
    r2 = r_grande if figura.z1 <= figura.z2 else r_chica
    y = alto * 0.10
    c1 = np.array([-r2, y, 0.0])  # la conductora empuja desde la izquierda
    c2 = np.array([r1, y, 0.0])

    rueda_1 = _rueda(col, c1, r1, figura.z1, col.formulas, papel)
    rueda_2 = _rueda(col, c2, r2, figura.z2, col.formulas, papel)

    def giro(centro: np.ndarray, radio: float, horario: bool) -> CurvedArrow:
        r = radio * 1.30
        a0, a1 = (np.radians(58), np.radians(122)) if horario else (np.radians(122), np.radians(58))
        p0 = centro + np.array([r * np.cos(a0), r * np.sin(a0), 0.0])
        p1 = centro + np.array([r * np.cos(a1), r * np.sin(a1), 0.0])
        saeta = CurvedArrow(p0, p1, angle=(62 if horario else -62) * PI / 180)
        saeta.set_stroke(col.acento, 5).set_fill(col.acento, 1)
        return saeta

    da_vuelta_1 = giro(c1, r1, True)
    da_vuelta_2 = giro(c2, r2, False)

    uni = figura.unidad
    parches, rótulos = VGroup(), VGroup()
    # El z₁ crece hacia afuera: si queda centrado bajo su rueda, le pisa los dientes a la grande.
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"z₁ = {figura.z1}",
        np.array([c1[0] - r1, y - r1 - 0.26, 0.0]),
        16,
        RIGHT,
    )
    _cartela(col, papel, parches, rótulos, f"z₂ = {figura.z2}", np.array([c2[0], y - r2 - 0.26, 0.0]), 16)
    # Las vueltas van a los costados, a la altura de su eje: arriba están las flechas del giro.
    if "velocidad" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"{_numero_latex(figura.entrada)} {uni}",
            np.array([c1[0] - r1 - 0.20, y, 0.0]),
            16,
            LEFT,
        )
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"{_numero_latex(figura.salida)} {uni}",
            np.array([c2[0] + r2 + 0.20, y, 0.0]),
            16,
            RIGHT,
        )
    if "relacion" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"i = z₂/z₁ ≈ {_numero_latex(figura.relacion)}",
            np.array([0.0, -alto * 0.44, 0.0]),
            16,
        )

    rayas = [rueda_1, rueda_2, da_vuelta_1, da_vuelta_2]
    todo = VGroup(*rayas, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(mobs=todo, trazo=[rueda_1, rueda_2], aparece=[da_vuelta_1, da_vuelta_2, *rótulos])


def mohr(
    figura: Mohr, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """El círculo de Mohr: el diámetro que une los dos puntos conocidos y lo que lee el ingeniero."""
    bajo = min(0.0, figura.centro - figura.radio)
    arriba = max(0.0, figura.centro + figura.radio)
    escala = min(ancho * 0.60 / max(arriba - bajo, 1e-9), alto * 0.70 / max(2 * figura.radio, 1e-9))
    x_cero = -((arriba + bajo) / 2.0) * escala

    def px(sigma: float) -> float:
        return x_cero + sigma * escala

    def py(t: float) -> float:
        return t * escala + alto * 0.02

    centro = np.array([px(figura.centro), py(0.0), 0.0])
    r = figura.radio * escala
    circulo = Circle(radius=max(r, 0.05)).move_to(centro)
    circulo.set_stroke(col.acento, 5).set_fill(col.acento, 0.10)

    eje_sigma = Arrow([px(bajo) - 0.30, py(0.0), 0], [px(arriba) + 0.42, py(0.0), 0], buff=0, stroke_width=4)
    eje_tau = Arrow(
        [px(0.0), py(0.0) - alto * 0.36, 0], [px(0.0), py(0.0) + alto * 0.38, 0], buff=0, stroke_width=4
    )
    for eje in (eje_sigma, eje_tau):
        eje.set_stroke(col.tenue, 4).set_fill(col.tenue, 1)

    # El diámetro de Mohr: (σx, τ) arriba y (σy, −τ) abajo; sus extremos son los principales.
    x_ref = np.array([px(figura.sigma_x), py(figura.cortante), 0.0])
    y_ref = np.array([px(figura.sigma_y), py(-figura.cortante), 0.0])
    diametro = Line(x_ref, y_ref).set_stroke(col.cuadricula, 4)
    puntos_ref = VGroup(
        *[Dot(p, radius=0.07).set_fill(col.cuadricula, 1).set_stroke(col.formulas, 2) for p in (x_ref, y_ref)]
    )
    p1 = np.array([px(figura.principal_1), py(0.0), 0.0])
    p2 = np.array([px(figura.principal_2), py(0.0), 0.0])
    radio_vertical = Line(centro, [centro[0], py(figura.radio), 0.0]).set_stroke(col.error, 4)

    uni = figura.unidad
    parches, rótulos = VGroup(), VGroup()
    _cartela(col, papel, parches, rótulos, "σ", np.array([px(arriba) + 0.42, py(0.0) + 0.26, 0.0]), 16)
    _cartela(col, papel, parches, rótulos, "τ", np.array([px(0.0) + 0.26, py(0.0) + alto * 0.36, 0.0]), 16)
    # El centro se escribe a la izquierda del radio vertical: a la derecha está el punto X.
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"C = {_numero_latex(figura.centro)} {uni}",
        np.array([centro[0] - 0.14, py(0.0) + 0.30, 0.0]),
        15,
        RIGHT,
    )
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"X({_numero_latex(figura.sigma_x)}, {_numero_latex(figura.cortante)})",
        np.array([x_ref[0] + 0.12, x_ref[1] + 0.22, 0.0]),
        14,
        LEFT,
    )
    # Los dos principales bajan del eje y se van cada uno a su orilla: en el medio quedaría C.
    if "principales" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"σ₁ ≈ {_numero_latex(figura.principal_1)} {uni}",
            np.array([p1[0] + 0.16, py(0.0) - 0.38, 0.0]),
            15,
            LEFT,
        )
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"σ₂ ≈ {_numero_latex(figura.principal_2)} {uni}",
            np.array([p2[0] - 0.16, py(0.0) - 0.38, 0.0]),
            15,
            RIGHT,
        )
    if "cortante" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"τ máx ≈ {_numero_latex(figura.max_cortante)} {uni}",
            np.array([centro[0] - 0.12, py(figura.radio) + 0.22, 0.0]),
            15,
            RIGHT,
        )

    rayas = [eje_sigma, eje_tau, circulo, diametro, puntos_ref, radio_vertical]
    todo = VGroup(*rayas, parches, rótulos)
    _encajar(todo, ancho, alto)
    return Dibujo(
        mobs=todo,
        trazo=[eje_sigma, eje_tau, circulo],
        aparece=[diametro, puntos_ref, radio_vertical, *rótulos],
    )


# ------------------------------------------------------------------------------------------
# 16 · Física: oscilador amortiguado y péndulo doble (los que salen de una integral)
# ------------------------------------------------------------------------------------------


def _energia_redonda(julios: float) -> str:
    """29 J, no 28,9516: en pantalla se escribe lo que un profesor diría en voz alta."""
    return _numero_latex(round(julios, 0 if abs(julios) >= 10 else 1))


def oscilador(
    figura: Oscilador, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La curva x(t) que sale de la integral, con el sobre que la apaga y lo que el guion anota."""
    t_fin = figura.hasta
    x_tope = max(figura.amplitud, max(abs(v) for v in figura.x)) or 1.0
    e_x = ancho * 0.82  # el ancho que ocupa el eje del tiempo
    e_y = alto * 0.58  # y el alto que ocupa la amplitud, de -A a +A

    def px(t: float) -> float:
        return -e_x / 2.0 + t * (e_x / t_fin)

    def py(x: float) -> float:
        return x * (e_y / (2.0 * x_tope))

    curva = VMobject().set_points_smoothly(
        [np.array([px(t), py(x), 0.0]) for t, x in zip(figura.t, figura.x)]
    )
    curva.set_stroke(col.tenue, 3)  # la guía completa: se ve adónde va antes de llegar

    eje_t = Arrow([px(0.0), 0.0, 0], [px(t_fin) + 0.32, 0.0, 0], buff=0, stroke_width=4)
    eje_x = Arrow([px(0.0), -e_y / 2 - 0.12, 0], [px(0.0), e_y / 2 + 0.22, 0], buff=0, stroke_width=4)
    for eje in (eje_t, eje_x):
        eje.set_stroke(col.tenue, 4).set_fill(col.tenue, 1)

    sobres: list = []
    if figura.decaimiento:
        alfa = 1.0 / figura.decaimiento
        for signo in (1.0, -1.0):
            borde = VMobject().set_points_smoothly(
                [np.array([px(t), py(signo * figura.amplitud * np.exp(-alfa * t)), 0.0]) for t in figura.t]
            )
            sobre = DashedVMobject(borde, num_dashes=48)
            sobre.set_stroke(col.tenue, 3)
            sobres.append(sobre)

    parches, rótulos = VGroup(), VGroup()
    _cartela(
        col,
        papel,
        parches,
        rótulos,
        f"x ({figura.unidad or 'm'})",
        np.array([px(0.0) - 0.14, e_y / 2 + 0.34, 0.0]),
        15,
        LEFT,
    )
    _cartela(col, papel, parches, rótulos, "t (s)", np.array([px(t_fin) + 0.32, -0.26, 0.0]), 15, RIGHT)

    # Los datos van en una sola banda bajo la curva, de izquierda a derecha, para que no se pisen.
    banda = -e_y / 2 - 0.40
    if "regimen" in marcas:
        regimen = (
            figura.regimen if figura.zeta == 0 else f"ζ = {_numero_latex(figura.zeta)} ({figura.regimen})"
        )
        _cartela(col, papel, parches, rótulos, regimen, np.array([px(0.0), banda, 0.0]), 15, RIGHT)
    if "decaimiento" in marcas and figura.decaimiento is not None:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"τ ≈ {_numero_latex(figura.decaimiento)} s",
            np.array([px(t_fin) * 0.32, banda, 0.0]),
            15,
        )
    if "periodo" in marcas and figura.periodo is not None:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"T ≈ {_numero_latex(figura.periodo)} s",
            np.array([px(t_fin), banda, 0.0]),
            15,
            LEFT,
        )

    punto = Dot(radius=0.09).set_fill(col.acento, 1).set_stroke(width=0)
    todo = VGroup(eje_t, eje_x, curva, punto, *sobres, parches, rótulos)
    fijo, desplazamiento = _encaje(todo, ancho, alto)

    def vivo(p: float) -> None:
        t = figura.hasta * p
        punto.move_to(fijo(np.array([px(t), py(figura.sobre(t)), 0.0])))

    vivo(0.0)
    estela = _estela(punto, col.acento, 5)
    todo.add(estela)
    return Dibujo(
        mobs=todo,
        trazo=[eje_t, eje_x, curva],
        aparece=[punto, *sobres, *rótulos],
        vivo=vivo,
        duracion=figura.hasta,
        estela=estela,
        desplazamiento=desplazamiento,
    )


def pendulo_doble(
    figura: PenduloDoble, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """Los dos brazos recorriendo el camino integrado, con la traza de la masa de abajo creciendo.

    La escala sale de la caja que ocupan **todas** las poses y la traza completa: así ningún
    instante del caos se sale de la franja, aunque el dibujo se vea en movimiento.
    """
    xs, ys = [], []
    for i in range(len(figura.t)):
        for x, y in figura.brazos(i):
            xs.append(x)
            ys.append(y)
    xs.extend(p[0] for p in figura.traza)
    ys.extend(p[1] for p in figura.traza)
    caja_x = max(max(xs) - min(xs), 0.2)
    caja_y = max(max(ys) - min(ys), 0.2)
    escala = min(alto * 0.86 / caja_y, ancho * 0.46 / caja_x)
    centro_x = (max(xs) + min(xs)) / 2.0
    centro_y = (max(ys) + min(ys)) / 2.0

    def punto(p: tuple[float, float]) -> np.ndarray:
        return np.array([(p[0] - centro_x) * escala, (p[1] - centro_y) * escala, 0.0])

    paso = max(1, len(figura.traza) // 240)
    camino = VMobject().set_points_as_corners([punto(p) for p in figura.traza[::paso]])
    camino.set_stroke(col.tenue, 3)

    anclaje, masa_1, masa_2 = figura.brazos(0)
    brazo_1 = Line(punto(anclaje), punto(masa_1)).set_stroke(col.formulas, 4)
    brazo_2 = Line(punto(masa_1), punto(masa_2)).set_stroke(col.formulas, 4)
    pivote = Dot(punto(anclaje), radius=0.06).set_fill(col.formulas, 1).set_stroke(width=0)
    bola_1 = Dot(punto(masa_1), radius=0.08).set_fill(col.formulas, 1).set_stroke(width=0)
    bola_2 = Dot(punto(masa_2), radius=0.10).set_fill(col.acento, 1).set_stroke(width=0)

    piezas = VGroup(camino, brazo_1, brazo_2, pivote, bola_1, bola_2)
    # La figura se pega al borde izquierdo y los datos arrancan a su derecha: así ningún rótulo cae
    # encima de la traza, que es lo único que el chico tiene que mirar.
    ancho_figura = caja_x * escala
    corrimiento = np.array([-ancho / 2.0 + ancho_figura / 2.0 + 0.10, 0.0, 0.0])
    piezas.shift(corrimiento)
    x_datos = -ancho / 2.0 + ancho_figura + 0.50

    def punto_final(p: tuple[float, float]) -> np.ndarray:
        return punto(p) + corrimiento

    parches, rótulos = VGroup(), VGroup()
    if "energia" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"E ≈ {_energia_redonda(figura.energia_inicial)} J",
            np.array([x_datos, alto * 0.18, 0.0]),
            17,
            RIGHT,
        )
    if "angulos" in marcas:
        _cartela(
            col,
            papel,
            parches,
            rótulos,
            f"desde {_numero_latex(figura.angulo_1[0])}° y {_numero_latex(figura.angulo_2[0])}°",
            np.array([x_datos, -alto * 0.16, 0.0]),
            16,
            RIGHT,
        )

    todo = VGroup(piezas, parches, rótulos)
    fijo, desplazamiento = _encaje(todo, ancho, alto)
    ultimo = len(figura.t) - 1

    def vivo(p: float) -> None:
        i = min(int(round(p * ultimo)), ultimo)
        a, m1, m2 = figura.brazos(i)
        brazo_1.put_start_and_end_on(fijo(punto_final(a)), fijo(punto_final(m1)))
        brazo_2.put_start_and_end_on(fijo(punto_final(m1)), fijo(punto_final(m2)))
        bola_1.move_to(fijo(punto_final(m1)))
        bola_2.move_to(fijo(punto_final(m2)))

    vivo(0.0)
    estela = _estela(bola_2, col.acento, 5)
    todo.add(estela)
    return Dibujo(
        mobs=todo,
        trazo=[camino],
        aparece=[brazo_1, brazo_2, pivote, bola_1, bola_2, *rótulos],
        vivo=vivo,
        duracion=figura.t[-1] - figura.t[0],
        estela=estela,
        desplazamiento=desplazamiento,
    )


# ------------------------------------------------------------------------------------------
# Elección del dibujo según el guion
# ------------------------------------------------------------------------------------------


# ------------------------------------------------------------------------------------------
# Calor en una placa y flujo entre placas
# ------------------------------------------------------------------------------------------

# Frío a caliente: azul, celeste, crema, naranjo y rojo. Es un código que se lee igual en cualquier
# tema (el azul siempre es frío), por eso no sale de la paleta del tema.
MAPA_TERMICO = ("#2F5BEA", "#5FB6F2", "#F4EBC3", "#F28C38", "#D7263D")


def color_termico(fraccion: float) -> ManimColor:
    """El color de una temperatura, con ``fraccion`` = 0 en la más fría y 1 en la más caliente."""
    f = min(max(float(fraccion), 0.0), 1.0) * (len(MAPA_TERMICO) - 1)
    i = min(int(f), len(MAPA_TERMICO) - 2)
    return ManimColor(MAPA_TERMICO[i]).interpolate(ManimColor(MAPA_TERMICO[i + 1]), f - i)


def _isotermas(campo: np.ndarray, niveles: list[float], punto: Callable[[float, float], np.ndarray]):
    """Los tramos de cada curva de nivel (marching squares): pares de puntos ya en pantalla."""
    ny, nx = campo.shape
    tramos = []
    for nivel in niveles:
        for j in range(ny - 1):
            for i in range(nx - 1):
                esquinas = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                valores = [campo[b, a] for a, b in esquinas]
                cortes = []
                for k in range(4):
                    (a0, b0), (a1, b1) = esquinas[k], esquinas[(k + 1) % 4]
                    v0, v1 = valores[k], valores[(k + 1) % 4]
                    if (v0 - nivel) * (v1 - nivel) < 0:
                        f = (nivel - v0) / (v1 - v0)
                        cortes.append(punto(a0 + f * (a1 - a0), b0 + f * (b1 - b0)))
                for k in range(0, len(cortes) - 1, 2):
                    tramos.append((cortes[k], cortes[k + 1]))
    return tramos


def _escala(fijo: Callable[[np.ndarray], np.ndarray]) -> float:
    """Cuánto encogió ``_encaje`` el dibujo: los largos que se recalculan se miden en la escala final."""
    return float(np.linalg.norm(fijo(np.array([1.0, 0.0, 0.0])) - fijo(np.zeros(3))))


def gradiente_termico(
    placa: Any, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """La placa coloreada por temperatura: el calor entra por los bordes y se asienta.

    Cada celda es un punto de la malla de diferencias finitas y su color sale de la temperatura que
    calculó ``simulacion.conducir_placa``. La última pose es el régimen permanente.
    """
    campo = placa.permanente
    ny, nx = campo.shape
    lado = min(0.62 * ancho / nx, 0.70 * alto / ny)
    ancho_p, alto_p = lado * nx, lado * ny
    izquierda, abajo = -ancho_p / 2 - 0.35, -alto_p / 2

    def punto(i: float, j: float) -> np.ndarray:
        return np.array([izquierda + (i + 0.5) * lado, abajo + (j + 0.5) * lado, 0.0])

    rango = max(placa.maxima - placa.minima, 1e-9)
    celdas = VGroup(
        *[
            Rectangle(width=lado, height=lado).move_to(punto(i, j)).set_stroke(width=0)
            for j in range(ny)
            for i in range(nx)
        ]
    )
    borde = Rectangle(width=ancho_p, height=alto_p).move_to(punto((nx - 1) / 2, (ny - 1) / 2))
    borde.set_stroke(col.formulas, 4)
    centro_x, centro_y = float(borde.get_center()[0]), float(borde.get_center()[1])

    def grados(valor: float) -> str:
        return f"{_numero_latex(round(valor))} °C"

    parches, rótulos = VGroup(), VGroup()

    def rotulo(texto: str, donde: list[float], tam: float = 20) -> Mobject:
        r = c.texto(texto, tam, SEMIBOLD, col.texto).move_to(np.array(donde, dtype=float))
        fondo, r = _parche(r, papel, 0.12)
        parches.add(fondo)
        rótulos.add(r)
        return r

    rotulo(grados(placa.izquierda), [izquierda - 0.55, centro_y, 0])
    rotulo(grados(placa.arriba), [centro_x, abajo + alto_p + 0.24, 0])
    rotulo(grados(placa.abajo), [centro_x, abajo - 0.24, 0])
    derecha = rotulo(grados(placa.derecha), [izquierda + ancho_p + 0.55, centro_y, 0])

    # La escala de colores con sus dos extremos: sin ella el color no dice cuántos grados son.
    x_barra = float(derecha.get_right()[0]) + 0.45
    tramos_barra = 20
    alto_barra = alto_p * 0.9
    barra = VGroup(
        *[
            Rectangle(width=0.22, height=alto_barra / tramos_barra)
            .set_fill(color_termico((k + 0.5) / tramos_barra), 1)
            .set_stroke(width=0)
            .move_to([x_barra, centro_y - alto_barra / 2 + (k + 0.5) * alto_barra / tramos_barra, 0])
            for k in range(tramos_barra)
        ]
    )
    marco_barra = Rectangle(width=0.22, height=alto_barra).move_to([x_barra, centro_y, 0])
    marco_barra.set_stroke(col.tenue, 2)
    rotulo(grados(placa.maxima), [x_barra, centro_y + alto_barra / 2 + 0.2, 0], 17)
    rotulo(grados(placa.minima), [x_barra, centro_y - alto_barra / 2 - 0.2, 0], 17)

    isotermas = VMobject().set_stroke(col.formulas, 2.5, 0.75)
    niveles = [placa.minima + rango * f for f in (0.2, 0.4, 0.6, 0.8)]
    con_isotermas = "isotermas" in marcas
    con_centro = "centro" in marcas
    centro = Dot(punto((nx - 1) / 2, (ny - 1) / 2), radius=0.06).set_fill(col.formulas, 1)
    lectura = VGroup()
    escrito = [""]

    todo = VGroup(celdas, isotermas, borde, barra, marco_barra, parches, rótulos)
    if con_centro:
        todo.add(centro, lectura)
    fijo, desplazamiento = _encaje(todo, ancho, alto)

    def leer(valor: float) -> None:
        texto = f"T centro ≈ {grados(valor)}"
        if texto == escrito[0]:
            return
        escrito[0] = texto
        sitio = fijo(np.array([centro_x, abajo + alto_p + 0.62, 0.0]))
        nuevo = c.texto(texto, 22, SEMIBOLD, col.texto)
        nuevo.scale(_escala(fijo)).move_to(sitio)
        for viejo in lectura.submobjects:  # como en el gráfico vivo: nada de letras fantasma
            viejo.set_opacity(0.0)
        lectura.submobjects = list(_parche(nuevo, papel, 0.14).submobjects)

    def vivo(t: float) -> None:
        valores = placa.en(t)
        for (j, i), celda in zip(np.ndindex(ny, nx), celdas, strict=True):
            tono = color_termico((valores[j, i] - placa.minima) / rango)
            celda.set_fill(tono, 1).set_stroke(tono, 0.6, 1)  # borde del mismo tono: sin rendijas
        if con_isotermas:
            isotermas.clear_points()
            for p0, p1 in _isotermas(valores, niveles, lambda i, j: fijo(punto(i, j))):
                isotermas.start_new_path(p0)
                isotermas.add_line_to(p1)
        if con_centro:
            leer(placa.centro(valores))

    vivo(1.0)
    aparece: list[Mobject] = [celdas, barra, marco_barra, rótulos]
    if con_isotermas:
        aparece.append(isotermas)
    if con_centro:
        aparece += [centro, lectura]
    return Dibujo(
        mobs=todo,
        trazo=[borde],
        aparece=aparece,
        vivo=vivo,
        duracion=SEGUNDOS_RECORRIDO,
        fisico=False,
        desplazamiento=desplazamiento,
    )


FLECHAS_FLUJO = 11


def perfil_flujo(
    figura: Any, marcas: list[str], col: Any, ancho: float, alto: float, papel: str = "#FFFFFF"
) -> Dibujo:
    """El fluido entre dos placas: una flecha por capa, de largo y color según su velocidad.

    Arranca en reposo y llega al perfil desarrollado (recto en Couette, parábola en Poiseuille)
    siguiendo la solución exacta de ``simulacion``. Con la marca ``esfuerzo`` se agrega la columna
    del esfuerzo cortante τ = μ·du/dy, que es máximo en las paredes.
    """
    from .simulacion import TIEMPO_FLUJO, perfil_couette, perfil_poiseuille

    perfil = perfil_couette if figura.flujo == "couette" else perfil_poiseuille
    con_esfuerzo = "esfuerzo" in marcas
    alto_c = 0.62 * alto
    largo_max = (0.34 if con_esfuerzo else 0.5) * ancho
    x0 = -0.42 * ancho + 0.4
    y0, y1 = -alto_c / 2, alto_c / 2

    def y_de(s: float) -> float:
        return y0 + s * (y1 - y0)

    largo_placa = largo_max + 0.9 + (1.6 if con_esfuerzo else 0.0)
    placas = VGroup()
    for y, afuera in ((y0, -1), (y1, 1)):
        placas.add(Line([x0 - 0.3, y, 0], [x0 - 0.3 + largo_placa, y, 0]).set_stroke(col.formulas, 6))
        for k in range(int(largo_placa / 0.28)):
            x = x0 - 0.16 + k * 0.28
            placas.add(Line([x, y, 0], [x - 0.14, y + afuera * 0.16, 0]).set_stroke(col.tenue, 2.5))
    base = DashedLine([x0, y0, 0], [x0, y1, 0], dash_length=0.08).set_stroke(col.tenue, 2.5)

    capas = np.array([(k + 0.5) / FLECHAS_FLUJO for k in range(FLECHAS_FLUJO)])
    flechas = [
        Arrow(
            [x0, y_de(s), 0],
            [x0 + 0.1, y_de(s), 0],
            buff=0,
            stroke_width=5,
            max_tip_length_to_length_ratio=0.25,
        )
        for s in capas
    ]
    envolvente = VMobject().set_stroke(col.acento, 4)

    parches, rótulos = VGroup(), VGroup()

    def rotulo(texto: str, donde: list[float], tam: float = 20) -> Mobject:
        r = c.texto(texto, tam, SEMIBOLD, col.texto).move_to(np.array(donde, dtype=float))
        fondo, r = _parche(r, papel, 0.12)
        parches.add(fondo)
        rótulos.add(r)
        return r

    rotulo(f"h = {figura.texto_separacion}", [x0 - 0.8, 0, 0], 19)
    if figura.flujo == "couette":
        mueve = Arrow([x0 + 0.2, y1 + 0.34, 0], [x0 + 1.3, y1 + 0.34, 0], buff=0, stroke_width=6)
        mueve.set_color(col.error)
        placas.add(mueve)
        rotulo(f"U = {figura.texto_velocidad}", [x0 + 2.25, y1 + 0.34, 0])
        rotulo("placa quieta", [x0 + 1.0, y0 - 0.34, 0], 17)
    else:
        rotulo(f"u máx = {figura.texto_velocidad}", [x0 + largo_max * 0.55, y1 + 0.34, 0])
        rotulo("la presión empuja →", [x0 + 1.4, y0 - 0.34, 0], 17)

    x_tau = x0 + largo_max + 1.0
    tau_flechas: list[Arrow] = []
    tau_base = None
    largo_tau = 0.65
    if con_esfuerzo:
        tau_base = DashedLine([x_tau, y0, 0], [x_tau, y1, 0], dash_length=0.08).set_stroke(col.tenue, 2.5)
        tau_flechas = [
            Arrow(
                [x_tau, y_de(s), 0],
                [x_tau + 0.1, y_de(s), 0],
                buff=0,
                stroke_width=4,
                max_tip_length_to_length_ratio=0.3,
            )
            for s in capas
        ]
        rotulo(f"τ pared = {_numero_latex(figura.esfuerzo_pared)} Pa", [x_tau + 0.3, y1 + 0.34, 0], 19)

    todo = VGroup(placas, base, *flechas, envolvente, parches, rótulos)
    if tau_base is not None:
        todo.add(tau_base, *tau_flechas)
    fijo, desplazamiento = _encaje(todo, ancho, alto)
    muestras = np.linspace(0.0, 1.0, 41)
    referencia = 1.0 if figura.flujo == "couette" else 4.0  # la pendiente del perfil en la pared

    def vivo(t: float) -> None:
        tau = TIEMPO_FLUJO * t**1.5 if t < 1.0 else 50.0  # al final, el perfil desarrollado
        escala = _escala(fijo)
        u = perfil(capas, tau)
        for flecha, s, v in zip(flechas, capas, u, strict=True):
            origen = fijo(np.array([x0, y_de(float(s)), 0.0]))
            v = max(float(v), 0.0)
            _apuntar(flecha, origen, RIGHT, largo_max * v * escala, _color_de_magnitud(col, v))
        envolvente.set_points_as_corners(
            [
                fijo(np.array([x0 + largo_max * max(float(v), 0.0), y_de(float(s)), 0.0]))
                for s, v in zip(muestras, perfil(muestras, tau), strict=True)
            ]
        )
        if con_esfuerzo:
            h = 1e-3
            pendiente = (perfil(capas + h, tau) - perfil(capas - h, tau)) / (2 * h)
            for flecha, s, g in zip(tau_flechas, capas, pendiente, strict=True):
                origen = fijo(np.array([x_tau, y_de(float(s)), 0.0]))
                fraccion = min(abs(float(g)) / referencia, 1.0)
                _apuntar(
                    flecha,
                    origen,
                    RIGHT if g >= 0 else LEFT,
                    largo_tau * fraccion * escala,
                    _color_de_magnitud(col, fraccion),
                )

    vivo(1.0)
    aparece: list[Mobject] = [*flechas, envolvente, rótulos, *tau_flechas]
    trazo: list[Mobject] = [placas, base, *([tau_base] if tau_base is not None else [])]
    return Dibujo(
        mobs=todo,
        trazo=trazo,
        aparece=aparece,
        vivo=vivo,
        duracion=SEGUNDOS_RECORRIDO,
        fisico=False,
        desplazamiento=desplazamiento,
    )


def ilustracion(visual: Any, col: Any, ancho: float, alto: float, papel: bool) -> Dibujo:
    """Renderiza una ilustración (PNG/JPG/SVG) con recorte opcional, badges de métricas y caja de alerta."""
    import tempfile
    from pathlib import Path
    from PIL import Image as PILImage
    from manim import BOLD, DOWN, FadeIn, Group, ImageMobject, RIGHT, RoundedRectangle, SVGMobject

    ruta = Path(str(visual.imagen))
    if not ruta.is_absolute():
        ruta = Path(__file__).resolve().parents[2] / ruta
    if not ruta.exists():
        raise ErrorMotor(f"No encuentro la ilustración «{ruta}».")

    piezas: list[Any] = []
    alto_img = alto - (0.45 if visual.metricas else 0.0) - (0.45 if visual.alerta else 0.0)
    alto_img = max(3.6, alto_img)

    if ruta.suffix.lower() == ".svg":
        img_mob: Any = SVGMobject(str(ruta))
    else:
        if visual.recorte:
            im = PILImage.open(ruta).convert("RGBA")
            rw, rh = im.size
            x1, y1, x2, y2 = [float(v) for v in visual.recorte]
            crop = im.crop((int(x1 * rw), int(y1 * rh), int(x2 * rw), int(y2 * rh)))
            tmp = Path(tempfile.gettempdir()) / f"tpi_recorte_{abs(hash((str(ruta), tuple(visual.recorte))))}.png"
            crop.save(tmp)
            img_mob = ImageMobject(str(tmp))
        else:
            img_mob = ImageMobject(str(ruta))

    if img_mob.width > ancho:
        img_mob.scale_to_fit_width(ancho)
    if img_mob.height > alto_img:
        img_mob.scale_to_fit_height(alto_img)

    marco = RoundedRectangle(
        width=img_mob.width + 0.14,
        height=img_mob.height + 0.14,
        corner_radius=0.14,
        stroke_color=col.acento if not papel else "#000000",
        stroke_width=2.0,
        fill_opacity=0.0,
    ).move_to(img_mob.get_center())
    bloque_img = Group(marco, img_mob)
    piezas.append(bloque_img)

    badges_aparece: list[Any] = []
    if visual.metricas:
        badges = []
        for met in visual.metricas[:4]:
            t_m = c.texto(str(met), 17, BOLD, "#000000" if papel else col.texto)
            b_m = RoundedRectangle(
                width=t_m.width + 0.26,
                height=0.38,
                corner_radius=0.09,
                stroke_color=col.acento,
                stroke_width=1.6,
                fill_color=col.panel,
                fill_opacity=0.90,
            )
            t_m.move_to(b_m.get_center())
            bg_item = Group(b_m, t_m)
            badges.append(bg_item)
            badges_aparece.append(bg_item)
        fila_m = Group(*badges).arrange(RIGHT, buff=0.10)
        if fila_m.width > ancho:
            fila_m.scale_to_fit_width(ancho)
        piezas.append(fila_m)

    alerta_mob: Any = None
    if visual.alerta:
        t_a = c.texto(str(visual.alerta), 18, BOLD, "#FFFFFF" if not papel else "#000000")
        if t_a.width > ancho - 0.5:
            t_a.scale_to_fit_width(ancho - 0.5)
        b_a = RoundedRectangle(
            width=min(ancho, t_a.width + 0.40),
            height=t_a.height + 0.18,
            corner_radius=0.10,
            stroke_color=col.error,
            stroke_width=2.0,
            fill_color=col.error,
            fill_opacity=0.18,
        )
        t_a.move_to(b_a.get_center())
        alerta_mob = Group(b_a, t_a)
        piezas.append(alerta_mob)

    grupo = Group(*piezas).arrange(DOWN, buff=0.09)
    extras = [*badges_aparece, *([alerta_mob] if alerta_mob is not None else [])]
    capas = getattr(visual, "capas_animadas", None) or []
    vivo_fn = None
    if capas:
        capa_mobs, vivo_fn = _construir_capas_animadas(capas, img_mob, col, papel)
        bloque_img.add(*capa_mobs)
    return Dibujo(
        mobs=grupo,
        trazo=[],
        aparece=[bloque_img, *extras],
        vivo=vivo_fn,
        fisico=False,
        partes={"imagen": bloque_img},
    )


def _resolver_color_capa(color: str | None, col: Any, defecto: str) -> str:
    if not color:
        return defecto
    mapa = {
        "acento": col.acento,
        "alerta": col.error,
        "error": col.error,
        "exito": col.exito,
        "agua": "#38BDF8",
        "acido": "#F59E0B",
        "texto": col.texto,
    }
    return mapa.get(color.strip().lower(), color)


def _uv_a_manim(img_mob: Any, u: float, v: float) -> np.ndarray:
    """Convierte coordenadas normalizadas [0..1] (origen arriba-izq) al espacio de ``img_mob``."""
    x = img_mob.get_left()[0] + float(u) * img_mob.width
    y = img_mob.get_top()[1] - float(v) * img_mob.height
    return np.array([x, y, 0.0])


def _punto_en_polilinea(pts: list[np.ndarray], t: float) -> tuple[np.ndarray, np.ndarray]:
    """Interpola posición y tangente unitaria en una polilínea para ``t ∈ [0, 1]``."""
    if len(pts) < 2:
        return pts[0], np.array([1.0, 0.0, 0.0])
    segs = [pts[i + 1] - pts[i] for i in range(len(pts) - 1)]
    largos = [float(np.linalg.norm(s)) for s in segs]
    total = sum(largos)
    if total < 1e-6:
        return pts[0], np.array([1.0, 0.0, 0.0])
    objetivo = max(0.0, min(1.0, t)) * total
    acum = 0.0
    for s, L, p0 in zip(segs, largos, pts[:-1]):
        if acum + L >= objetivo or L == largos[-1]:
            local = (objetivo - acum) / max(L, 1e-6)
            return p0 + s * max(0.0, min(1.0, local)), s / max(L, 1e-6)
        acum += L
    return pts[-1], segs[-1] / max(largos[-1], 1e-6)


def _construir_capas_animadas(
    capas: list[Any], img_mob: Any, col: Any, papel: Any
) -> tuple[list[Any], Callable[[float], None]]:
    """Construye capas vectoriales animadas (flujo, flecha, rebalse, trayectoria, foco) sobre ``img_mob``."""
    from manim import Arrow, Circle, Dot, Line, Polygon, VGroup

    mobs_capa: list[Any] = []
    actualizadores: list[Callable[[float], None]] = []

    for capa in capas:
        tipo = getattr(capa, "tipo", "")
        vel = float(getattr(capa, "velocidad", 1.0) or 1.0)
        etiqueta_txt = getattr(capa, "etiqueta", None)

        if tipo == "flujo":
            color = _resolver_color_capa(getattr(capa, "color", None), col, "#38BDF8")
            uvs = getattr(capa, "puntos", [])
            pts_init = [_uv_a_manim(img_mob, u, v) for u, v in uvs]
            trazo = VMobject().set_points_as_corners(pts_init).set_stroke(color=color, width=3.5, opacity=0.45)
            gotas = VGroup(*[Dot(pts_init[0], radius=0.055, color=color) for _ in range(5)])
            punta = Arrow(pts_init[-2], pts_init[-1], buff=0, stroke_width=4.0, color=color, max_tip_length_to_length_ratio=0.35)
            mobs_capa.extend([trazo, gotas, punta])
            if etiqueta_txt:
                lbl = c.texto(str(etiqueta_txt), 16, BOLD, color)
                lbl.move_to(pts_init[len(pts_init) // 2] + UP * 0.24)
                mobs_capa.append(lbl)
            else:
                lbl = None

            def _upd_flujo(p: float, _uvs=uvs, _tr=trazo, _gt=gotas, _pu=punta, _lb=lbl, _vel=vel) -> None:
                pts = [_uv_a_manim(img_mob, u, v) for u, v in _uvs]
                _tr.set_points_as_corners(pts)
                for idx, g in enumerate(_gt):
                    t = (p * _vel + idx / len(_gt)) % 1.0
                    pos, _ = _punto_en_polilinea(pts, t)
                    g.move_to(pos)
                if len(pts) >= 2:
                    dir_v = pts[-1] - pts[-2]
                    nrm = float(np.linalg.norm(dir_v))
                    if nrm > 1e-4:
                        base = pts[-1] - (dir_v / nrm) * min(0.35, nrm)
                        _pu.put_start_and_end_on(base, pts[-1])
                if _lb is not None:
                    _lb.move_to(pts[len(pts) // 2] + UP * 0.24)

            actualizadores.append(_upd_flujo)

        elif tipo == "flecha":
            color = _resolver_color_capa(getattr(capa, "color", None), col, col.acento)
            u1, v1 = capa.desde
            u2, v2 = capa.hasta
            p1, p2 = _uv_a_manim(img_mob, u1, v1), _uv_a_manim(img_mob, u2, v2)
            fl = Arrow(p1, p2, buff=0, stroke_width=5.0, color=color, max_tip_length_to_length_ratio=0.25)
            mobs_capa.append(fl)
            lbl = None
            if etiqueta_txt:
                lbl = c.texto(str(etiqueta_txt), 16, BOLD, color)
                lbl.move_to((p1 + p2) * 0.5 + UP * 0.24)
                mobs_capa.append(lbl)

            def _upd_flecha(p: float, _u1=u1, _v1=v1, _u2=u2, _v2=v2, _fl=fl, _lb=lbl, _vel=vel) -> None:
                a = _uv_a_manim(img_mob, _u1, _v1)
                b = _uv_a_manim(img_mob, _u2, _v2)
                frac = min(1.0, max(0.08, (p * _vel) % 1.0 if p < 0.99 else 1.0))
                b_cur = a + (b - a) * frac
                if np.linalg.norm(b_cur - a) > 1e-4:
                    _fl.put_start_and_end_on(a, b_cur)
                if _lb is not None:
                    _lb.move_to((a + b) * 0.5 + UP * 0.24)

            actualizadores.append(_upd_flecha)

        elif tipo == "rebalse":
            color = _resolver_color_capa(getattr(capa, "color", None), col, col.error)
            if capa.zona is not None:
                x1, y1, x2, y2 = capa.zona
                cu, cv = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            else:
                cu, cv = capa.centro
            c0 = _uv_a_manim(img_mob, cu, cv)
            ondas = VGroup(*[Circle(radius=0.12, color=color, stroke_width=3.0) for _ in range(3)])
            gotas_reb = VGroup(*[Dot(c0, radius=0.045, color=color) for _ in range(6)])
            mobs_capa.extend([ondas, gotas_reb])
            lbl = None
            if etiqueta_txt:
                lbl = c.texto(str(etiqueta_txt), 16, BOLD, color)
                lbl.move_to(c0 + UP * 0.36)
                mobs_capa.append(lbl)

            def _upd_rebalse(p: float, _cu=cu, _cv=cv, _on=ondas, _gr=gotas_reb, _lb=lbl, _vel=vel) -> None:
                ctr = _uv_a_manim(img_mob, _cu, _cv)
                for idx, circ in enumerate(_on):
                    t = (p * _vel + idx / len(_on)) % 1.0
                    rad = 0.08 + t * 0.42 * img_mob.width * 0.25
                    circ.set(width=max(0.05, 2 * rad))
                    circ.move_to(ctr)
                    circ.set_stroke(opacity=max(0.0, 1.0 - t))
                for idx, gt in enumerate(_gr):
                    t = (p * _vel * 1.2 + idx / len(_gr)) % 1.0
                    lado = -1.0 if idx % 2 == 0 else 1.0
                    dx = lado * (0.12 + 0.38 * t) * img_mob.width * 0.18
                    dy = (0.15 * t - 0.55 * t * t) * img_mob.height * 0.25
                    gt.move_to(ctr + np.array([dx, dy, 0.0]))
                if _lb is not None:
                    _lb.move_to(ctr + UP * 0.36)

            actualizadores.append(_upd_rebalse)

        elif tipo == "trayectoria":
            color = _resolver_color_capa(getattr(capa, "color", None), col, col.acento)
            uvs = getattr(capa, "puntos", [])
            pts_init = [_uv_a_manim(img_mob, u, v) for u, v in uvs]
            curva = VMobject().set_points_smoothly(pts_init).set_stroke(color=color, width=3.2, opacity=0.8)
            movil = Dot(pts_init[0], radius=0.075, color=color)
            mobs_capa.extend([curva, movil])
            lbl = None
            if etiqueta_txt:
                lbl = c.texto(str(etiqueta_txt), 16, BOLD, color)
                lbl.move_to(pts_init[len(pts_init) // 2] + UP * 0.26)
                mobs_capa.append(lbl)

            def _upd_trayectoria(p: float, _uvs=uvs, _cv=curva, _mv=movil, _lb=lbl, _vel=vel) -> None:
                pts = [_uv_a_manim(img_mob, u, v) for u, v in _uvs]
                _cv.set_points_smoothly(pts)
                t = min(1.0, (p * _vel) % 1.0 if p < 0.99 else 1.0)
                pos, _ = _punto_en_polilinea(pts, t)
                _mv.move_to(pos)
                if _lb is not None:
                    _lb.move_to(pts[len(pts) // 2] + UP * 0.26)

            actualizadores.append(_upd_trayectoria)

        elif tipo == "foco":
            color = _resolver_color_capa(getattr(capa, "color", None), col, col.acento)
            cu, cv = capa.centro
            c0 = _uv_a_manim(img_mob, cu, cv)
            anillos = VGroup(*[Circle(radius=0.1, color=color, stroke_width=2.8) for _ in range(2)])
            punto = Dot(c0, radius=0.06, color=color)
            mobs_capa.extend([anillos, punto])
            lbl = None
            if etiqueta_txt:
                lbl = c.texto(str(etiqueta_txt), 16, BOLD, color)
                lbl.move_to(c0 + UP * 0.34)
                mobs_capa.append(lbl)

            def _upd_foco(p: float, _cu=cu, _cv=cv, _an=anillos, _pt=punto, _lb=lbl, _vel=vel) -> None:
                ctr = _uv_a_manim(img_mob, _cu, _cv)
                _pt.move_to(ctr)
                for idx, circ in enumerate(_an):
                    t = (p * _vel + idx * 0.5) % 1.0
                    rad = 0.08 + t * 0.35
                    circ.set(width=max(0.05, 2 * rad)).move_to(ctr).set_stroke(opacity=max(0.0, 1.0 - t))
                if _lb is not None:
                    _lb.move_to(ctr + UP * 0.34)

            actualizadores.append(_upd_foco)

    def _vivo(p: float) -> None:
        for fn in actualizadores:
            fn(p)

    return mobs_capa, _vivo


def dibujar_visual(
    visual: Any, col: Any, ancho: float, alto: float, papel: str | None = None,
    *, mecanica: str | None = None,
) -> Dibujo:
    """El ``visual:`` de un paso convertido en dibujo, centrado en el origen.

    ``papel`` es el color sobre el que se dibuja: sirve para 'cortar' un cable con una caja del
    mismo color (resistencias, batería y las medidas del polígono) sin que se note el truco.
    """
    marca = _relleno.set(RELLENO.get(getattr(visual, "tamano", "auto") or "auto"))
    try:
        if mecanica == "cian" and visual.tipo == "optimizacion_en_vivo":
            colores = col.model_copy(update={"acento": "#0369A1", "exito": "#22C55E"})
            dibujo = optimizacion_en_vivo(visual.busqueda(), colores, ancho, alto, papel or col.fondo)
        elif mecanica == "rojo" and visual.tipo == "resorte" and visual.limite_elastico is not None:
            colores = col.model_copy(update={"acento": "#B91C1C", "error": "#B91C1C"})
            dibujo = _resorte_con_limite(
                visual.resorte(), colores, ancho, alto, papel or col.fondo, marcar_fallo=True,
            )
        else:
            dibujo = _dibujar_visual(visual, col, ancho, alto, papel)
    finally:
        _relleno.reset(marca)
    tecnico = visual.tipo == "tolva_3d" or (visual.tipo == "solido_3d" and visual.figura == "cubo")
    afinar_trazo(dibujo.mobs, minimo=1.5 if tecnico else GROSOR_MINIMO)
    if not dibujo.partes:
        for m in dibujo.mobs.get_family():
            txt = getattr(m, "text", None) or getattr(m, "tex_string", None)
            if txt and isinstance(txt, str):
                limpio = txt.lower().replace("=", " ").replace("¿", "").replace("?", "").replace("\\", " ")
                for palabra in limpio.split():
                    if len(palabra) >= 2 or palabra in ("a", "b", "c", "x", "y", "r", "h"):
                        dibujo.registrar_parte(palabra, m)
    for clave, mob in dibujo.partes_fijas.items():
        dibujo.registrar_parte(clave, mob)
    return dibujo


REGISTRO_DIBUJOS: dict[str, Any] = {}


def registrar_dibujo(tipo: str):
    """Registra un constructor modular de dibujos para ``_dibujar_visual``."""

    def _decorador(fn):
        REGISTRO_DIBUJOS[tipo] = fn
        return fn

    return _decorador


@registrar_dibujo("clip_3d")
def _dibujar_clip_3d(visual: Any, col: Any, ancho: float, alto: float, papel: str) -> Dibujo:
    """Reserva el marco 3D en Manim (badges, alerta y capas animadas); FFmpeg incrusta el .mp4 3D."""
    from manim import BOLD, DOWN, Group, RIGHT, Rectangle, RoundedRectangle

    alto_img = alto - (0.75 if visual.metricas else 0.0) - (0.75 if visual.alerta else 0.0)
    alto_img = max(1.6, alto_img)
    w_box = max(1.5, ancho - 0.2)
    h_box = min(alto_img, w_box * 0.72)

    placeholder = Rectangle(
        width=w_box,
        height=h_box,
        stroke_opacity=0.0,
        fill_opacity=0.0,
    )
    marco = RoundedRectangle(
        width=w_box + 0.14,
        height=h_box + 0.14,
        corner_radius=0.14,
        stroke_color=col.acento,
        stroke_width=2.0,
        fill_opacity=0.0,
    ).move_to(placeholder.get_center())
    bloque_img = Group(marco, placeholder)
    piezas: list[Any] = [bloque_img]

    if visual.metricas:
        badges = []
        for met in visual.metricas[:4]:
            t_m = c.texto(str(met), 19, BOLD, col.texto)
            b_m = RoundedRectangle(
                width=t_m.width + 0.34,
                height=0.46,
                corner_radius=0.10,
                stroke_color=col.acento,
                stroke_width=1.8,
                fill_color=col.panel,
                fill_opacity=0.90,
            )
            t_m.move_to(b_m.get_center())
            badges.append(Group(b_m, t_m))
        fila_m = Group(*badges).arrange(RIGHT, buff=0.14)
        if fila_m.width > ancho:
            fila_m.scale_to_fit_width(ancho)
        piezas.append(fila_m)

    if visual.alerta:
        t_a = c.texto(str(visual.alerta), 20, BOLD, "#FFFFFF")
        if t_a.width > ancho - 0.5:
            t_a.scale_to_fit_width(ancho - 0.5)
        b_a = RoundedRectangle(
            width=min(ancho, t_a.width + 0.45),
            height=t_a.height + 0.24,
            corner_radius=0.12,
            stroke_color=col.error,
            stroke_width=2.2,
            fill_color=col.error,
            fill_opacity=0.18,
        )
        t_a.move_to(b_a.get_center())
        piezas.append(Group(b_a, t_a))

    grupo = Group(*piezas).arrange(DOWN, buff=0.12)
    extras = [p for p in piezas[1:]]
    capas = getattr(visual, "capas_animadas", None) or []
    vivo_fn = None
    if capas:
        capa_mobs, vivo_fn = _construir_capas_animadas(capas, placeholder, col, papel)
        bloque_img.add(*capa_mobs)
    return Dibujo(
        mobs=grupo,
        trazo=[],
        aparece=[bloque_img, *extras],
        vivo=vivo_fn,
        fisico=False,
        partes={"imagen": bloque_img},
        partes_fijas={"clip_3d": placeholder},
    )


@registrar_dibujo("escena_custom")
def _dibujar_escena_custom(visual: Any, col: Any, ancho: float, alto: float, papel: str) -> Dibujo:
    from .dibujos_custom import cargar_custom

    return cargar_custom(visual.modulo or "", visual.params, col, ancho, alto, papel)


@registrar_dibujo("simulacion_fisica")
def _dibujar_simulacion_fisica(visual: Any, col: Any, ancho: float, alto: float, papel: str) -> Dibujo:
    from .fisica import simular_fisica

    sim = simular_fisica(dict(visual.params or {}))
    grupo = VGroup()
    partes: dict[str, Mobject] = {}

    for idx, pl in enumerate(sim.planos):
        linea = Line(
            [pl.p1[0], pl.p1[1], 0.0],
            [pl.p2[0], pl.p2[1], 0.0],
            color=col.tenue,
            stroke_width=4.0,
        )
        grupo.add(linea)
        partes[f"plano_{idx}"] = linea

    mobs_cuerpo: dict[str, tuple[Mobject, float, float]] = {}
    for c_cfg in sim.cuerpos:
        color_c = c_cfg.color or col.acento
        if c_cfg.forma == "circulo":
            mob = Circle(radius=c_cfg.radio, color=color_c, stroke_width=3.5).set_fill(color_c, 0.25)
        elif c_cfg.forma == "poligono" and c_cfg.vertices:
            pts = [[vx, vy, 0.0] for vx, vy in c_cfg.vertices]
            mob = Polygon(*pts, color=color_c, stroke_width=3.5).set_fill(color_c, 0.25)
        else:
            mob = Rectangle(width=c_cfg.ancho, height=c_cfg.alto, color=color_c, stroke_width=3.5).set_fill(
                color_c, 0.25
            )
        mob.move_to([c_cfg.posicion[0], c_cfg.posicion[1], 0.0]).rotate(c_cfg.angulo)
        grupo.add(mob)
        partes[c_cfg.nombre] = mob
        mobs_cuerpo[c_cfg.nombre] = (mob, c_cfg.posicion[0], c_cfg.posicion[1])

    escala = 1.0
    if grupo.width > ancho and grupo.width > 0:
        escala = min(escala, (ancho * 0.92) / grupo.width)
    if grupo.height > alto and grupo.height > 0:
        escala = min(escala, (alto * 0.92) / grupo.height)
    if escala < 1.0:
        grupo.scale(escala)

    centro_grupo = grupo.get_center().copy()
    ang_prev: dict[str, float] = {c.nombre: c.angulo for c in sim.cuerpos}

    def _vivo(p: float) -> None:
        for c_cfg in sim.cuerpos:
            mob, _, _ = mobs_cuerpo[c_cfg.nombre]
            x, y, ang = sim.pose_en(p, c_cfg.nombre)
            delta = ang - ang_prev[c_cfg.nombre]
            if abs(delta) > 1e-6:
                mob.rotate(delta)
                ang_prev[c_cfg.nombre] = ang
            mob.move_to([x * escala, y * escala, 0.0] + (grupo.get_center() - centro_grupo))

    return Dibujo(
        mobs=grupo,
        aparece=[grupo],
        vivo=_vivo,
        duracion=sim.duracion,
        fisico=True,
        partes=partes,
    )


def _dibujar_visual(visual: Any, col: Any, ancho: float, alto: float, papel: str | None = None) -> Dibujo:
    papel = papel or col.fondo
    if visual.tipo in REGISTRO_DIBUJOS:
        return REGISTRO_DIBUJOS[visual.tipo](visual, col, ancho, alto, papel)
    if visual.tipo == "grafico_funcion":
        return grafico_funcion(
            visual.funcion_analizada(),
            col,
            ancho,
            alto,
            visual.eje_x,
            visual.eje_y,
            papel,
            visual.movimiento,
            visual.desde,
            visual.hasta,
            visual.anotar,
            visual.hueco,
            visual.enfocar,
        )
    if visual.tipo == "diagrama_fuerzas":
        return diagrama_fuerzas(
            visual.vectores, col, ancho, alto, visual.cuerpo, visual.angulo, visual.descomponer, papel
        )
    if visual.tipo == "poligono_regular":
        return poligono_regular(
            visual.poligono(),
            visual.anotar,
            col,
            ancho,
            alto,
            papel,
            agujero=visual.perforacion(),
            angulo=visual.angulo,
        )
    if visual.tipo == "triangulo_rectangulo":
        return triangulo_rectangulo(visual.triangulo_rectangulo(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "proyectil":
        return proyectil(visual.proyectil(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "optimizacion_en_vivo":
        return optimizacion_en_vivo(visual.busqueda(), col, ancho, alto, papel)
    if visual.tipo == "carrera_ab":
        return carrera_ab(visual.carrera(), col, ancho, alto, papel)
    if visual.tipo == "circulo_trig":
        return circulo_trig(visual.angulo_trig(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "solido":
        return solido(visual.solido(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "solido_3d":
        from .dibujos_3d import dibujar_solido_3d  # adentro: manim 3D no debe pesar en los dibujos 2D

        return dibujar_solido_3d(visual, col, ancho, alto, papel)
    if visual.tipo == "vector_3d":
        from .dibujos_3d import dibujar_vector_3d  # misma cámara 3D, con sus líneas y su flecha

        return dibujar_vector_3d(visual, col, ancho, alto, papel)
    if visual.tipo == "venn":
        return venn(visual.venn(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "recta":
        return recta(visual.recta(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "probabilidad":
        return probabilidad(visual.probabilidad(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "torta":
        return torta(visual.torta(), col, ancho, alto, papel)
    if visual.tipo == "barras":
        return barras(visual.barras(), col, ancho, alto, papel)
    if visual.tipo == "ilustracion":
        return ilustracion(visual, col, ancho, alto, papel)
    if visual.tipo == "tarjeta_de_movimientos":
        return tarjeta_de_movimientos(visual, col, ancho, alto, papel)
    if visual.tipo == "onda":
        return onda(visual.onda(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "energia":
        return energia(visual.energia(), col, ancho, alto, papel)
    if visual.tipo == "optica":
        return optica(visual.optica(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "pendulo":
        return pendulo(visual.pendulo(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "resorte":
        return resorte(visual.resorte(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "escala":
        return escala(visual.escala(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "copo_koch":
        return copo_koch(getattr(visual, "iteracion", 3), col, ancho, alto, visual.anotar, papel)
    if visual.tipo == "polea":
        return polea(visual.polea(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "tanque":
        return tanque(visual.tanque(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "viga":
        return viga(visual.viga(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "cercha":
        return cercha(visual.cercha(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "bloques":
        return bloques(visual.bloques(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "engranaje":
        return engranaje(visual.engranaje(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "oscilador":
        return oscilador(visual.oscilador(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "pendulo_doble":
        return pendulo_doble(visual.pendulo_doble(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "mohr":
        return mohr(visual.mohr(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo in ("tolva_3d", "tuberia_3d", "eje_3d"):
        from . import dibujos_3d  # adentro, como el sólido: la malla 3D no pesa en los dibujos 2D

        construir = {
            "tolva_3d": dibujos_3d.dibujar_tolva_3d,
            "tuberia_3d": dibujos_3d.dibujar_tuberia_3d,
            "eje_3d": dibujos_3d.dibujar_eje_3d,
        }[visual.tipo]
        return construir(visual, col, ancho, alto, papel)
    if visual.tipo == "gradiente_termico":
        return gradiente_termico(visual.placa(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "perfil_flujo":
        return perfil_flujo(visual.flujo_analizado(), visual.anotar, col, ancho, alto, papel)
    if visual.tipo == "circuito":
        fuente, resistencias = analizar_circuito(visual.fuente, visual.resistencias)
        return circuito(fuente, resistencias, col, ancho, alto, visual.arreglo, papel)
    raise ErrorMotor(f"el motor todavía no sabe dibujar «{visual.tipo}»")


def elementos_senalizables(dibujo: Any) -> list[Any]:
    """Devuelve piezas clave (etiquetas o trazos principales) para preentrenamiento visual."""
    etiquetas = list(getattr(dibujo, "etiquetas", []) or [])
    if etiquetas:
        return etiquetas[:4]
    trazos = list(getattr(dibujo, "trazo", []) or [])
    return trazos[:2]
