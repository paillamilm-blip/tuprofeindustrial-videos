"""Las herramientas de la explicación (contador de pasos, resumen, colores, énfasis), por guion.

El contenido decide qué herramientas ayudan; el estilo (la variante de Consola u otro tema) decide
cómo se ve. Este módulo solo toma decisiones y devuelve una COPIA del tema con esas decisiones:
no escribe archivos, no cambia preferencias y no importa Manim ni NiceGUI.

Cascada por herramienta: lo elegido en el guion (``recursos:``) > lo sugerido por su contenido
(``contenido:``) > lo que trae el tema. Sin ``contenido`` ni ``recursos``, se conservan sus decisiones;
si hay panel se reserva su zona segura en la copia de trabajo.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import floor
from typing import Any

from .guion import Guion
from .temas import BANDA_PANEL_POR_DEFECTO, Tema

RECURSOS: tuple[str, ...] = ("tabs", "panel", "mapa_color", "micro")

NOMBRES: dict[str, str] = {
    "tabs": "Contador de pasos",
    "panel": "Resumen de fórmulas",
    "mapa_color": "Relaciones por color",
    "micro": "Énfasis continuo",
}

# Pisos del marco (los mismos de componentes._ZONAS) y el piso que deja aire al resumen fijo.
_PISO_DEL_MARCO = {"pizarra": -2.4, "hoja": -3.55}
_PISO_CON_PANEL = -2.2
# Aire mínimo (unidades de pantalla) entre lo escrito, el subtítulo y el resumen.
SEPARACION = 0.3
# Área común conservadora para fijos en Reels/TikTok (cuadro 9 × 16).
# Respeta 15 % arriba, ~23 % abajo (descripción/controles) y ~20 % a la derecha para interacción.
PISO_PANEL = -4.35
BANDA_SOLO_TABS = 0.65
ANCHO_FIJOS = 6.2
CENTRO_X_FIJOS = -0.45


@dataclass(frozen=True)
class RecursoDidactico:
    clave: str
    activo: bool
    sugerido: bool
    razon: str
    origen: str  # "guion" (elegido), "contenido" (sugerido por lo que enseña) o "tema" (heredado)

    @property
    def nombre(self) -> str:
        return NOMBRES[self.clave]

    def a_dict(self) -> dict[str, Any]:
        return asdict(self)


def _formulas_correctas(guion: Guion) -> int:
    return sum(1 for p in guion.pasos if p.tex and not p.error)


def _con_mapa(guion: Guion) -> bool:
    return any(p.mapa for p in guion.pasos)


def _recomendaciones(guion: Guion) -> dict[str, tuple[bool, str]]:
    """Lo que el contenido sugiere, con su motivo: nace de la estructura real del guion."""
    n = len(guion.pasos)
    formulas = _formulas_correctas(guion)
    return {
        "tabs": (n >= 3, f"{n} pasos: permite seguir el avance." if n >= 3 else "Pocos pasos: el contador no aporta."),
        "panel": (
            formulas >= 2,
            "Conserva las fórmulas correctas para comparar."
            if formulas >= 2
            else "No hay suficientes fórmulas que resumir.",
        ),
        "mapa_color": (
            _con_mapa(guion),
            "Relaciona las partes ya indicadas en el guion."
            if _con_mapa(guion)
            else "El guion no trae relaciones por color.",
        ),
        "micro": (False, "El énfasis continuo queda apagado; puedes activarlo."),
    }


def _sin_datos(clave: str, guion: Guion) -> bool:
    """Herramientas que, encendidas, no tendrían qué mostrar en este guion."""
    if clave == "panel":
        return _formulas_correctas(guion) == 0
    if clave == "mapa_color":
        return not _con_mapa(guion)
    return False


def recursos_del_guion(guion: Guion, tema: Tema) -> list[RecursoDidactico]:
    """Las cuatro decisiones, en orden fijo, con su estado, sugerencia, motivo y origen."""
    recomendaciones = _recomendaciones(guion) if guion.contenido else {}
    decisiones: list[RecursoDidactico] = []
    for clave in RECURSOS:
        base = bool(getattr(tema.gramatica, clave))
        if guion.contenido:
            sugerido, razon = recomendaciones[clave]
        else:
            sugerido = base
            razon = (
                f"Lo trae el estilo «{tema.nombre}»." if base else f"El estilo «{tema.nombre}» no lo usa."
            )
        manual = getattr(guion.recursos, clave) if guion.recursos else None
        activo = sugerido if manual is None else manual
        origen = "guion" if manual is not None else ("contenido" if guion.contenido else "tema")
        if activo and _sin_datos(clave, guion):
            razon = f"{razon.rstrip('.')}: encendido, no tendrá contenido."
        decisiones.append(RecursoDidactico(clave, activo, sugerido, razon, origen))
    return decisiones


def es_explicito(guion: Guion) -> bool:
    """¿El guion decide algo propio (contenido o al menos una herramienta elegida)?"""
    if guion.contenido is not None:
        return True
    return guion.recursos is not None and any(getattr(guion.recursos, c) is not None for c in RECURSOS)


def decisiones_para_registro(guion: Guion, tema: Tema) -> list[dict[str, Any]] | None:
    """Las cuatro decisiones para la línea de tiempo; None si el guion no decide nada propio."""
    if not es_explicito(guion):
        return None
    return [d.a_dict() for d in recursos_del_guion(guion, tema)]


def componer_tema(tema: Tema, guion: Guion) -> Tema:
    """Una copia del tema con las herramientas de este guion; la apariencia no cambia."""
    copia = tema.model_copy(deep=True)
    if es_explicito(guion):
        finales = {d.clave: d.activo for d in recursos_del_guion(guion, tema)}
        copia.gramatica = copia.gramatica.model_copy(update=finales)
    if copia.gramatica.panel or copia.gramatica.tabs:
        # Los fijos comparten una franja inferior segura, sin tapar el título.
        # Sólo se recompone esta copia, nunca el estilo guardado.
        _reservar_fijos(tema, copia)
    return copia


def piso_de_lectura(tema: Tema) -> float:
    """Lo más bajo (en pantalla, de -8 a 8) donde puede terminar lo escrito sin tocar el subtítulo.

    Toma el subtítulo efectivo (el mismo de ``render.subtitulos_de``), de dos líneas, más el aire.
    """
    from .render import subtitulos_de

    estilo = subtitulos_de(tema)
    return 8.0 - estilo.posicion_y * 16.0 + alto_subtitulo(estilo.tamano) / 2 + SEPARACION


def alto_subtitulo(tamano: int, lineas: int = 2) -> float:
    """Alto (unidades del cuadro de 16) de un subtítulo de ``lineas`` líneas con letra ``tamano`` px."""
    return lineas * 1.25 * tamano / 1920 * 16.0


def banda_de_fijos(tema: Tema) -> float:
    """Resumen con contador integrado, o una fila de números sin resumen."""
    if tema.gramatica.panel:
        return tema.layout.banda_panel or BANDA_PANEL_POR_DEFECTO
    return BANDA_SOLO_TABS if tema.gramatica.tabs else 0.0


def _reservar_fijos(tema: Tema, copia: Tema) -> None:
    """Panel en zona segura, subtítulo encima con aire y pasos por encima de ambos.

    Conserva una posición ya válida y es idempotente: al recomponer un panel
    heredado se parte del subtítulo efectivo, no se le descuenta otra banda.
    """
    from .render import subtitulos_de

    banda = banda_de_fijos(copia)
    techo_resumen = PISO_PANEL + banda
    medio = alto_subtitulo(tema.subtitulos.tamano) / 2
    anterior = subtitulos_de(tema)
    centro = max(8.0 - anterior.posicion_y * 16.0, techo_resumen + SEPARACION + medio)
    offset = banda / 16.0 if copia.gramatica.panel else 0.0
    posicion = min(0.9, (8.0 - centro) / 16.0 + offset)  # subtitulos_de descontará el panel
    # Redondear hacia arriba en pantalla conserva el aire mínimo y evita deriva al recomponer.
    posicion = floor(posicion * 10000 + 1e-9) / 10000
    centro = 8.0 - (posicion - offset) * 16.0
    techo_subtitulo = centro + medio + SEPARACION
    y_actual = tema.layout.y_zona_pasos
    if y_actual is None:
        y_actual = _PISO_DEL_MARCO[tema.marco]
    copia.subtitulos = copia.subtitulos.model_copy(update={"posicion_y": round(posicion, 4)})
    copia.layout = copia.layout.model_copy(
        update={
            "banda_panel": banda if copia.gramatica.panel else tema.layout.banda_panel,
            "y_zona_pasos": max(y_actual, _PISO_CON_PANEL, techo_subtitulo),
            # la cámara deja lo escrito por encima del subtítulo (fracción del alto, desde abajo)
            "banda_subtitulo": max(tema.layout.banda_subtitulo, round((techo_subtitulo + 8.0) / 16.0, 4)),
        }
    )
